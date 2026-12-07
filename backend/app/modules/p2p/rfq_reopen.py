"""Taking a vendor back from Accounts (owner, 2026-11-26): once a vendor is sent to Accounts (and maybe its PO is made), the buyer
cannot just change the awards - Accounts is working from them. "Ask to reopen" is a request decided on the CENTRAL approval
engine (workflow p2p.rfq_reopen: stage 1 the Accounts users, stage 2 the RFQ's buyer; whoever asks is one of the two parties, so that stage
is skipped as their own agreement).

On approval (under the requisition lock): every live PO of the vendor is cancelled (status first, then its approval request), a
Before-PO receipt behind it waits for a new PO again, the vendor's awards are cleared, the hand-off is withdrawn, the RFQ goes back to
Vendor selection and the requisition's status is rolled up again. A vendor with goods received, a vendor bill, a service entry, a bank
guarantee, a Before-PO receipt, a landed-cost voucher or a pending amendment on its PO cannot be taken back (at the request and again at
approval): Accounts short-closes it with Close PO instead.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.p2p.po_ref import po_label, po_phrase
from app.core.permission_registry import can_feature, can_perform
from app.modules.accounts.models.bank_guarantee import BankGuarantee
from app.modules.accounts.models.payment_transaction import PaymentTransaction
from app.modules.accounts.models.vendor_invoice import VendorInvoice
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.organization.services import approval_engine as engine
from app.modules.organization.services.approval_engine import StageDef, TransactionType, register_transaction
from app.modules.p2p import po_split, rfq_handoff
from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt
from app.modules.p2p.models.landed_cost import P2PLandedCostVoucher
from app.modules.p2p.models.po_amendment import P2PPOAmendment
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.models.rfq_reopen_request import RFQReopenRequest
from app.modules.p2p.models.service_entry import P2PServiceEntry
from app.modules.p2p.models.vendor_quotation import VendorQuotation
from app.modules.store.models.pre_po_receipt import StorePrePoReceipt
from app.utils.notifications import notify_user

REOPEN_KEY = "p2p.rfq_reopen"
REOPEN_ENTITY = "p2p_rfq_reopen"
MIN_REASON = 10
_EPS = 1e-6


# ── What stops a vendor being taken back ─────────────────────────────────────

def reopen_blockers(db: Session, po: P2PPurchaseOrder) -> list[str]:
    """What is booked on this PO, in words ('GRN GRN-2026-0001', 'vendor bill INV-7'); empty = it can be cancelled."""
    parts: list[str] = []
    grns = [g for (g,) in db.query(P2PGoodsReceipt.grn_number).filter(
        P2PGoodsReceipt.purchase_order_id == po.id, P2PGoodsReceipt.status != "reversed").all()]
    if grns:
        parts.append(f"goods received on {', '.join(grns)}")
    bills = [b for (b,) in db.query(VendorInvoice.invoice_number).filter(
        VendorInvoice.purchase_order_id == po.id, VendorInvoice.status != "cancelled").all()]
    if bills:
        parts.append(f"vendor bill {', '.join(bills)}")
    entries = [e for (e,) in db.query(P2PServiceEntry.ses_number).filter(
        P2PServiceEntry.purchase_order_id == po.id, P2PServiceEntry.status != "cancelled").all()]
    if entries:
        parts.append(f"service entry {', '.join(entries)}")
    payments = [n for (n,) in db.query(PaymentTransaction.payment_number).filter(
        PaymentTransaction.purchase_order_id == po.id, PaymentTransaction.status.notin_(("cancelled", "rejected"))).all()]
    if payments:
        parts.append(f"payment {', '.join(payments)} (an advance paid against it - ask Finance to reverse it, or close the PO short)")
    guarantees = [g for (g,) in db.query(BankGuarantee.bg_number).filter(
        BankGuarantee.purchase_order_id == po.id, BankGuarantee.status != "cancelled").all()]
    if guarantees:
        parts.append(f"bank guarantee {', '.join(guarantees)}")
    receipts = [r for (r,) in db.query(StorePrePoReceipt.receipt_number).filter(
        StorePrePoReceipt.purchase_order_id == po.id, StorePrePoReceipt.status == "po_created").all()]
    if receipts:
        parts.append(f"Before-PO receipt {', '.join(receipts)}")
    vouchers = [v for (v,) in db.query(P2PLandedCostVoucher.voucher_number).filter(
        P2PLandedCostVoucher.purchase_order_id == po.id, P2PLandedCostVoucher.status != "cancelled").all()]
    if vouchers:
        parts.append(f"landed-cost voucher {', '.join(vouchers)}")
    pending = [n for (n,) in db.query(P2PPOAmendment.amendment_no).filter(
        P2PPOAmendment.purchase_order_id == po.id, P2PPOAmendment.status == "pending_approval").all()]
    if pending:
        parts.append(f"an amendment waiting for approval (no. {', '.join(str(n) for n in pending)})")
    return parts


def ensure_can_be_taken_back(db: Session, pos: list[P2PPurchaseOrder], *, at_approval: bool = False) -> None:
    """409 naming the first PO with goods, bills or other bookings on it."""
    for po in pos:
        parts = reopen_blockers(db, po)
        if parts:
            when = " (it was booked after the request was made)" if at_approval else ""
            raise HTTPException(status_code=409, detail=(
                f"{po_phrase(po)} has {'; '.join(parts)}{when} - goods or bills are booked on it, so it can't be taken back. "
                "Ask Accounts to close the PO with a short-close (Procurement > Purchase Orders) instead."))


def covered_handoffs(db: Session, request_id: int) -> list[RFQVendorHandoff]:
    return (db.query(RFQVendorHandoff)
            .filter(RFQVendorHandoff.reopen_request_id == request_id, RFQVendorHandoff.withdrawn_at.is_(None))
            .order_by(RFQVendorHandoff.id).all())


def live_pos_of_handoffs(db: Session, handoffs: list[RFQVendorHandoff]) -> list[P2PPurchaseOrder]:
    pos: list[P2PPurchaseOrder] = []
    by = rfq_handoff.live_pos_of(db, sorted({h.rfq_id for h in handoffs}))
    for h in handoffs:
        pos.extend(by.get((h.rfq_id, h.vendor_quotation_id), []))
    return pos


# ── Asking ───────────────────────────────────────────────────────────────────

def can_ask(db: Session, rfq: RFQ, user: User) -> tuple[bool, bool]:
    """(may ask as the RFQ's owner, may ask as Accounts). Owner = its buyer / the Purchase head AND the feature
    'Ask to reopen after Send to Accounts'; Accounts = Edit on Procurement > Purchase Orders (the tick decides)."""
    owner_id = rfq.buyer_id or rfq.created_by_id
    owns = (owner_id is None or owner_id == user.id or po_split.can_work_all_lines(user)) and can_feature(
        user, "p2p", "rfq", "reopen", "create")
    return owns, can_perform(user, "p2p", "purchase_orders", "edit")


def request_reopen(db: Session, rfq: RFQ, user: User, vendor_quotation_ids: list[int], reason: str) -> RFQReopenRequest:
    """Validate and submit a reopen request into the approval engine. The caller holds the requisition lock and has re-read the
    RFQ; flushes, never commits. 4xx with the reason and the way forward."""
    owns, desk = can_ask(db, rfq, user)
    if not (owns or desk):
        raise HTTPException(status_code=403, detail=(
            "Only the RFQ's purchaser (with 'Ask to reopen after Send to Accounts' on R.F.Q), the Purchase head, or Accounts "
            "(Edit on Procurement > Purchase Orders) can ask to take a vendor back from Accounts. "
            "Ask one of them, or ask an admin for the permission."))
    reason = (reason or "").strip()
    if len(reason) < MIN_REASON:
        raise HTTPException(status_code=422, detail=(
            f"Write why the vendor is taken back from Accounts (at least {MIN_REASON} characters) - Accounts and the purchaser read it to decide."))
    ids = list(dict.fromkeys(vendor_quotation_ids or []))
    if not ids:
        raise HTTPException(status_code=422, detail="Pick at least one vendor to take back from Accounts.")
    pending = rfq_handoff.pending_reopen(db, rfq.id)
    if pending is not None:
        raise rfq_handoff.reopen_pending_error(db, pending)
    quotes = {vq.id: vq for vq in rfq.vendor_quotations}
    handoffs: list[RFQVendorHandoff] = []
    for vqid in ids:
        vq = quotes.get(vqid)
        if vq is None:
            raise HTTPException(status_code=422, detail=(
                f"Quotation #{vqid} is not on RFQ {rfq.rfq_number} - reload the page and pick the vendors again."))
        h = rfq_handoff.live_handoff(db, rfq.id, vqid)
        if h is None:
            raise HTTPException(status_code=409, detail=(
                f"{vq.vendor_name} is not with Accounts on RFQ {rfq.rfq_number} (it was never sent, or was already taken back), so there is "
                "nothing to reopen. Before a vendor is sent, use 'Back to quotes' to change its awards."))
        handoffs.append(h)
    pos = live_pos_of_handoffs(db, handoffs)
    ensure_can_be_taken_back(db, pos)

    desk_ids = rfq_handoff.po_desk_user_ids(db)
    if not desk_ids:
        raise rfq_handoff.no_desk_users_error()
    buyer = db.get(User, rfq.buyer_id) if rfq.buyer_id else None
    if buyer is None or not buyer.is_active:
        raise HTTPException(status_code=409, detail=(
            f"The purchaser of RFQ {rfq.rfq_number} is no longer active, so nobody can approve the request for the purchaser. "
            "Ask the Purchase head to move the RFQ's lines to a purchaser who is, then ask again."))
    wf = engine.ensure_workflow(db, REOPEN_KEY)
    if not wf.is_active:
        raise HTTPException(status_code=409, detail=(
            "The approval 'RFQ reopen after Send to Accounts' is switched off, so a request to take a vendor back can't be approved. "
            "Ask an admin to switch it on in Organization > Approval Workflows."))
    in_desk = user.id in desk_ids
    is_buyer = user.id == buyer.id
    # One person never approves both stages: the RFQ's buyer is not an approver of the Accounts stage even when they are an Accounts user.
    desk_approvers = [i for i in desk_ids if i != buyer.id]
    if not in_desk and not desk_approvers:
        raise HTTPException(status_code=409, detail=(
            f"The only Accounts user is {buyer.name or buyer.email}, the purchaser of RFQ {rfq.rfq_number}, and one person can't approve both "
            "stages. Ask the admin to add another Accounts user in Procurement > Settings (gear) > Accounts users (make the PO)."))
    if in_desk and is_buyer:
        raise HTTPException(status_code=409, detail=(
            "You are both the RFQ's purchaser and an Accounts user, so there is nobody left to approve this request. Ask another Accounts user "
            "to ask for it, or ask the Purchase head."))
    names = ", ".join(h.vendor_name for h in handoffs)
    req_row = RFQReopenRequest(rfq_id=rfq.id, reason=reason, status="pending", requested_by_id=user.id)
    db.add(req_row)
    db.flush()
    for h in handoffs:
        h.reopen_request_id = req_row.id
    approval = engine.submit(
        db, REOPEN_KEY, entity_id=rfq.id, requester=user,
        title=f"Take {names} back from Accounts - RFQ {rfq.rfq_number}", reference=rfq.rfq_number,
        context={"po_desk_user_ids": [] if in_desk else desk_approvers, "rfq_buyer_id": None if is_buyer else buyer.id,
                 "vendor_name": names, "has_po": bool(pos)},
        branch_id=getattr(user, "branch_id", None))
    req_row.approval_request_id = approval.id
    if approval.status != "pending":  # no stage applied: never approved without an approver
        raise HTTPException(status_code=409, detail=(
            "Nobody could be found to approve this request (the Accounts and the purchaser stages both skipped). Check the Accounts users in "
            "Procurement > Settings and the workflow 'RFQ reopen after Send to Accounts' in Organization > Approval Workflows."))
    rfq_handoff.audit(db, rfq, "reopen_requested", user,
                      f"{user.name or user.email} asked to take {names} back from Accounts on RFQ '{rfq.rfq_number}': {reason}")
    db.flush()
    return req_row


def withdraw(db: Session, rfq: RFQ, request_id: int, user: User) -> RFQReopenRequest:
    """The person who asked takes the pending request back (the engine request is cancelled, on_decided closes the row)."""
    row = db.query(RFQReopenRequest).filter(RFQReopenRequest.id == request_id, RFQReopenRequest.rfq_id == rfq.id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="That request is not on this RFQ - reload the page.")
    if row.status != "pending":
        raise HTTPException(status_code=409, detail=f"This request is already {row.status} - there is nothing to withdraw.")
    if row.requested_by_id != user.id:
        who = rfq_handoff.user_label(db, row.requested_by_id) or "the person who asked"
        raise HTTPException(status_code=403, detail=f"Only {who} can withdraw this request. Ask them, or reject it as one of its approvers.")
    live = db.get(ApprovalRequest, row.approval_request_id) if row.approval_request_id else engine.latest_request(db, REOPEN_ENTITY, rfq.id)
    if live is None or live.status != "pending":
        raise HTTPException(status_code=409, detail="This request is no longer waiting for approval - reload the page.")
    engine.cancel(db, live.id, user, "Withdrawn by the person who asked")
    db.flush()
    return row


def request_out(db: Session, row: RFQReopenRequest) -> dict:
    handoffs = db.query(RFQVendorHandoff).filter(RFQVendorHandoff.reopen_request_id == row.id).all()
    return {
        "id": row.id, "status": row.status, "reason": row.reason, "requested_by_id": row.requested_by_id,
        "requested_by_name": rfq_handoff.user_label(db, row.requested_by_id), "created_at": row.created_at,
        "decided_at": row.decided_at, "decided_summary": row.decided_summary, "vendor_names": [h.vendor_name for h in handoffs],
    }


# ── The engine hooks ─────────────────────────────────────────────────────────

def _row_of(db: Session, req: ApprovalRequest) -> RFQReopenRequest | None:
    """The reopen request an engine request decides: matched on its approval_request_id (a row made before that column existed
    falls back to the RFQ's pending one)."""
    row = db.query(RFQReopenRequest).filter(RFQReopenRequest.approval_request_id == req.id).first()
    if row is None:
        row = db.query(RFQReopenRequest).filter(
            RFQReopenRequest.rfq_id == req.entity_id, RFQReopenRequest.status == "pending",
            RFQReopenRequest.approval_request_id.is_(None)).first()
    return row if row is not None and row.status == "pending" else None


def _validate_decision(db: Session, req: ApprovalRequest, step, user: User, decision: str) -> None:
    """Approving re-runs the blockers (a GRN or bill may have been booked since the request); rejecting is always open."""
    if decision != "approve":
        return
    row = _row_of(db, req)
    if row is None:
        return
    ensure_can_be_taken_back(db, live_pos_of_handoffs(db, covered_handoffs(db, row.id)), at_approval=True)


def _clear_awards(vq: VendorQuotation) -> None:
    for qi in vq.items:
        qi.awarded_qty = 0.0
        qi.is_awarded = False
        qi.award_reason, qi.awarded_by_id, qi.awarded_at = None, None, None


def _decided(db: Session, req: ApprovalRequest, outcome: str, actor: User) -> None:
    from app.modules.p2p.approvals import _deciding_step

    rfq = db.get(RFQ, req.entity_id)
    row = _row_of(db, req)
    if rfq is None or row is None:
        return
    who = actor.name or actor.email
    step = _deciding_step(req)
    comment = step.comment if step else None
    now = datetime.now(timezone.utc)
    handoffs = covered_handoffs(db, row.id)
    names = ", ".join(h.vendor_name for h in handoffs) or "the vendor"
    if outcome != "approved":
        row.status = {"rejected": "rejected", "returned": "returned"}.get(outcome, "withdrawn")
        row.decided_at = now
        what = {"rejected": "rejected", "returned": "returned for changes"}.get(outcome, "withdrawn")
        row.decided_summary = f"Request to take {names} back was {what} by {who}" + (f": {comment}" if comment else ".")
        for h in handoffs:
            h.reopen_request_id = None
        rfq_handoff.audit(db, rfq, "reopen_" + row.status, actor, row.decided_summary)
        if row.requested_by_id and row.requested_by_id != actor.id:
            notify_user(db, row.requested_by_id, title=f"RFQ {rfq.rfq_number}: request to take {names} back {what}",
                        message=f"{row.decided_summary} {names} stays with Accounts.", notification_type="p2p_rfq_reopen_decided",
                        entity_type="rfq", entity_id=rfq.id)
        return

    # Approved: take every covered vendor back, under the requisition lock.
    pr = po_split.lock_pr(db, rfq.p2p_request_id)
    pos = live_pos_of_handoffs(db, handoffs)
    if pos:
        # Requisition first, then its POs (the GRN takes them in the same order): read them fresh before the blockers look.
        pos = (db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id.in_([p.id for p in pos]), P2PPurchaseOrder.status != "cancelled")
               .order_by(P2PPurchaseOrder.id).populate_existing().with_for_update().all())
    ensure_can_be_taken_back(db, pos, at_approval=True)
    was_approved = [po for po in pos if po.status != "draft" and po_split.po_is_released(db, po)]
    tally: list[str] = []
    quotes = {vq.id: vq for vq in db.query(VendorQuotation).filter(VendorQuotation.rfq_id == rfq.id).all()}
    from app.modules.p2p.pre_po import reopen_receipt_for_cancelled_po

    for po in pos:
        po.status = "cancelled"  # first: the approval request being cancelled below then finds nothing to decide on the PO
        engine.cancel_for_entity(db, rfq_handoff.PO_ENTITY, po.id, actor, f"Vendor taken back from Accounts: {row.reason}")
        reopen_receipt_for_cancelled_po(db, po, actor)
        db.add(AuditLog(entity_type="p2p_request", entity_id=pr.id, action="po_cancelled_reopen", performed_by_id=actor.id,
                        summary=(f"{po_phrase(po)} ({po.vendor_name or 'vendor'}) was cancelled because {names} was taken back from "
                                 f"Accounts on RFQ {rfq.rfq_number}: {row.reason}")))
        if po.external_ref:
            tally.append(po.external_ref)
    for h in handoffs:
        vq = quotes.get(h.vendor_quotation_id)
        if vq is not None:
            _clear_awards(vq)
        h.withdrawn_at = now
        h.withdrawn_reason = f"Taken back (approved by {who}): {row.reason}"
    db.flush()
    row.status = "approved"
    row.decided_at = now
    row.decided_summary = (f"{names} taken back from Accounts (approved by {who}); " + (f"PO(s) {', '.join(po_label(p) for p in pos)} cancelled; " if pos else "")
                           + "its awards are cleared - award and send again.")
    rfq_handoff.recompute(db, rfq)
    po_split.rollup_pr_status(db, pr, actor.id, force=True)
    rfq_handoff.audit(db, rfq, "reopen_approved", actor, row.decided_summary)

    tally_note = f" Cancel Tally PO {', '.join(tally)} in Tally too." if tally else ""
    message = f"{row.decided_summary}{tally_note}"
    recipients = {row.requested_by_id, rfq.buyer_id, pr.requested_by_id, *rfq_handoff.po_desk_user_ids(db)} - {None}
    for uid in recipients:
        notify_user(db, uid, title=f"RFQ {rfq.rfq_number}: {names} taken back from Accounts", message=message,
                    notification_type="p2p_rfq_reopen_decided", entity_type="rfq", entity_id=rfq.id)
    # A PO that had its final approval is cancelled: the Partners (top approval) are told, bell only.
    if was_approved:
        partners = [uid for (uid,) in db.query(User.id).filter(User.is_partner.is_(True), User.is_active.is_(True)).all()]
        listing = "; ".join(
            f"{po_label(p)} ({p.vendor_name or 'vendor'}, {p.total_value:,.2f})" if p.total_value is not None
            else f"{po_label(p)} ({p.vendor_name or 'vendor'})" for p in was_approved)
        for uid in partners:
            notify_user(db, uid, title=f"Approved PO cancelled - RFQ {rfq.rfq_number}",
                        message=(f"{who} approved taking {names} back from Accounts, so the fully approved PO {listing} was cancelled. "
                                 f"Reason given: {row.reason}.{tally_note}"),
                        notification_type="p2p_po_cancelled_after_approval", entity_type="rfq", entity_id=rfq.id)


# ── Admin: revert the awards at any stage (owner, 2026-12-04) ─────────────────

def _live_pos_of_quotes(db: Session, rfq: RFQ, quotes: list[VendorQuotation]) -> list[P2PPurchaseOrder]:
    """Every live PO behind these quotes: the ones Accounts made from a hand-off, and the ones whose lines point at
    the quotes' lines (an older RFQ's PO uploaded by the purchaser)."""
    by_id: dict[int, P2PPurchaseOrder] = {}
    by_quote = rfq_handoff.live_pos_of(db, [rfq.id])
    for vq in quotes:
        for po in by_quote.get((rfq.id, vq.id), []):
            by_id[po.id] = po
    qi_ids = [qi.id for vq in quotes for qi in vq.items]
    if qi_ids:
        from app.modules.p2p.models.purchase_order import P2PPurchaseOrderItem
        # Ids first: Postgres can't DISTINCT a whole PO row (terms_pages is a JSON column).
        ids = {i for (i,) in db.query(P2PPurchaseOrderItem.purchase_order_id)
               .join(P2PPurchaseOrder, P2PPurchaseOrder.id == P2PPurchaseOrderItem.purchase_order_id)
               .filter(P2PPurchaseOrderItem.vendor_quotation_item_id.in_(qi_ids), P2PPurchaseOrder.status != "cancelled").all()}
        for po in (db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id.in_(ids)).all() if ids else []):
            by_id[po.id] = po
    return [by_id[k] for k in sorted(by_id)]


def admin_revert_awards(db: Session, rfq: RFQ, pr, user: User, vendor_quotation_ids: list[int] | None, reason: str) -> str:
    """Admin only, no approval: take the awards of these vendors (None = every awarded vendor) back at ANY stage - also after
    Send to Accounts and after a PO was made. Live POs of the vendors are cancelled (their approval requests with them), the
    hand-offs are withdrawn, a pending 'Ask to reopen' request is cancelled, the awards are cleared and the RFQ goes back to
    Vendor selection, so its purchaser can record quotes, add a new vendor and award again. A PO with goods received, a bill,
    a payment or other bookings still blocks (those can't be undone by clearing an award): Accounts short-close it instead.
    The caller holds the requisition lock and has re-read the RFQ; flushes, never commits. Returns the summary."""
    from app.core.permission_registry import is_admin_user
    from app.modules.p2p.pre_po import reopen_receipt_for_cancelled_po

    if not is_admin_user(user):
        raise HTTPException(status_code=403, detail=(
            "Only a portal admin can revert awards after they are saved or sent to Accounts. Before Send to Accounts the purchaser "
            "can use 'Back to quotes'; after it, use 'Ask to reopen' (Accounts and the purchaser approve), or ask an admin."))
    reason = (reason or "").strip()
    if len(reason) < MIN_REASON:
        raise HTTPException(status_code=422, detail=(
            f"Write why the awards are reverted (at least {MIN_REASON} characters) - the purchaser and Accounts read it, "
            "and it is kept on the RFQ's history."))
    if rfq.status != "locked":
        raise HTTPException(status_code=409, detail=f"RFQ {rfq.rfq_number} is still a draft - nothing is awarded on it yet.")
    quotes = {vq.id: vq for vq in rfq.vendor_quotations}
    if vendor_quotation_ids is not None:
        for vqid in vendor_quotation_ids:
            if vqid not in quotes:
                raise HTTPException(status_code=422, detail=f"Quotation #{vqid} is not on RFQ {rfq.rfq_number} - reload the page and pick again.")
        targets = [quotes[i] for i in dict.fromkeys(vendor_quotation_ids)]
    else:
        targets = list(quotes.values())
    from app.modules.p2p.quotation_compare import awarded_qty_of

    handoffs = [h for vq in targets if (h := rfq_handoff.live_handoff(db, rfq.id, vq.id)) is not None]
    sent_ids = {h.vendor_quotation_id for h in handoffs}
    targets = [vq for vq in targets if vq.id in sent_ids or any(awarded_qty_of(qi) > _EPS for qi in vq.items)]
    if not targets:
        raise HTTPException(status_code=409, detail=(
            f"Nothing is awarded on RFQ {rfq.rfq_number}{'' if vendor_quotation_ids is None else ' to those vendors'} - there is nothing to revert."))

    pos = _live_pos_of_quotes(db, rfq, targets)
    if pos:
        pos = (db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id.in_([p.id for p in pos]), P2PPurchaseOrder.status != "cancelled")
               .order_by(P2PPurchaseOrder.id).populate_existing().with_for_update().all())
    ensure_can_be_taken_back(db, pos)

    who = user.name or user.email
    names = ", ".join(vq.vendor_name for vq in targets)
    # A pending 'Ask to reopen' is overtaken by the admin's decision: cancel it first (its hook frees the hand-offs).
    pending = rfq_handoff.pending_reopen(db, rfq.id)
    if pending is not None:
        live = db.get(ApprovalRequest, pending.approval_request_id) if pending.approval_request_id else engine.latest_request(db, REOPEN_ENTITY, rfq.id)
        if live is not None and live.status == "pending":
            engine.cancel(db, live.id, user, f"Overtaken: an admin reverted the awards - {reason}", force=True)
        if pending.status == "pending":
            pending.status, pending.decided_at = "withdrawn", datetime.now(timezone.utc)
            pending.decided_summary = f"Overtaken: {who} (admin) reverted the awards of {names}."
            for h in db.query(RFQVendorHandoff).filter(RFQVendorHandoff.reopen_request_id == pending.id).all():
                h.reopen_request_id = None

    was_approved = [po for po in pos if po.status != "draft" and po_split.po_is_released(db, po)]
    tally: list[str] = []
    for po in pos:
        po.status = "cancelled"  # first: the approval request cancelled below then finds nothing to decide on the PO
        engine.cancel_for_entity(db, rfq_handoff.PO_ENTITY, po.id, user, f"Awards reverted by an admin: {reason}")
        reopen_receipt_for_cancelled_po(db, po, user)
        db.add(AuditLog(entity_type="p2p_request", entity_id=pr.id, action="po_cancelled_award_reverted", performed_by_id=user.id,
                        summary=(f"{po_phrase(po)} ({po.vendor_name or 'vendor'}) was cancelled because {who} (admin) reverted the "
                                 f"awards of {names} on RFQ {rfq.rfq_number}: {reason}")))
        if po.external_ref:
            tally.append(po.external_ref)
    now = datetime.now(timezone.utc)
    for h in handoffs:
        h.withdrawn_at = now
        h.withdrawn_reason = f"Awards reverted by {who} (admin): {reason}"
    for vq in targets:
        _clear_awards(vq)
    db.flush()
    summary = (f"{who} (admin) reverted the awards of {names} on RFQ {rfq.rfq_number}"
               + (f"; PO(s) {', '.join(po_label(p) for p in pos)} cancelled" if pos else "")
               + ("; taken back from Accounts" if handoffs else "")
               + f". The purchaser can record quotes, add vendors and award again. Reason: {reason}")
    rfq_handoff.recompute(db, rfq)
    po_split.rollup_pr_status(db, pr, user.id, force=True)
    rfq_handoff.audit(db, rfq, "awards_reverted_admin", user, summary)

    tally_note = f" Cancel Tally PO {', '.join(tally)} in Tally too." if tally else ""
    if rfq.buyer_id and rfq.buyer_id != user.id:
        notify_user(db, rfq.buyer_id, title=f"RFQ {rfq.rfq_number}: awards reverted by an admin",
                    message=f"{summary}{tally_note}", notification_type="p2p_rfq_awards_cleared", entity_type="rfq", entity_id=rfq.id)
    if handoffs or pos:
        for uid in ({pr.requested_by_id, *rfq_handoff.po_desk_user_ids(db)} - {None, user.id, rfq.buyer_id}):
            notify_user(db, uid, title=f"RFQ {rfq.rfq_number}: {names} taken back by an admin", message=f"{summary}{tally_note}",
                        notification_type="p2p_rfq_reopen_decided", entity_type="rfq", entity_id=rfq.id)
    if was_approved:
        partners = [uid for (uid,) in db.query(User.id).filter(User.is_partner.is_(True), User.is_active.is_(True)).all()]
        listing = "; ".join(f"{po_label(p)} ({p.vendor_name or 'vendor'})" for p in was_approved)
        for uid in partners:
            notify_user(db, uid, title=f"Approved PO cancelled - RFQ {rfq.rfq_number}",
                        message=f"{who} (admin) reverted the awards of {names}, so the fully approved PO {listing} was cancelled. "
                                f"Reason given: {reason}.{tally_note}",
                        notification_type="p2p_po_cancelled_after_approval", entity_type="rfq", entity_id=rfq.id)
    return summary + tally_note


register_transaction(TransactionType(
    key=REOPEN_KEY, module_key="p2p", subtab_key="rfq", label="RFQ reopen after Send to Accounts",
    entity_type=REOPEN_ENTITY, url="/dashboard/p2p/rfq/{id}",
    description="A request to take an awarded vendor back from Accounts after Send to Accounts (its PO, if any, is cancelled and its "
                "awards cleared). Default: Accounts, then the RFQ's purchaser; the person who asks is one of the two, so that stage is "
                "skipped.",
    context_fields={
        "po_desk_user_ids": {"label": "Accounts users", "type": "user",
                             "missing": "The person asking is an Accounts user, so the Accounts stage is their own agreement."},
        "rfq_buyer_id": {"label": "RFQ purchaser", "type": "user",
                         "missing": "The person asking is the RFQ's purchaser, so the purchaser stage is their own agreement."},
        "vendor_name": {"label": "Vendor(s) taken back", "type": "text"},
        "has_po": {"label": "A PO was already made", "type": "bool"},
    },
    default_stages=[
        StageDef("Accounts", "record_field", {"field": "po_desk_user_ids"}, skip_if_no_approver=True),
        StageDef("RFQ purchaser", "record_field", {"field": "rfq_buyer_id"}, skip_if_no_approver=True),
    ],
    require_permission=False, allow_self_approval=False, distinct_approvers=False,
    comment_required_on_approve=True,
    on_decided=_decided, validate_decision=_validate_decision,
))
