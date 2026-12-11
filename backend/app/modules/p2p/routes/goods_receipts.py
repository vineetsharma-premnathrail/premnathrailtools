from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from app.modules.p2p.po_ref import po_label, po_phrase, tally_no
from app.core.data_scope import apply_scope, ensure_in_scope
from app.core.permissions import ensure_feature_action, ensure_tab_action, require_any_app_access
import app.modules.p2p.access  # noqa: F401 — registers the data scopes (GRN: Store module scope)
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.models.audit_log import AuditLog
from app.modules.p2p.models.p2p_request import P2PRequest, P2P_PURPOSES, P2P_ROLE_LABELS
from app.modules.p2p.models.p2p_request_item import P2PRequestItem
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.p2p.models.goods_receipt import GRN_ATTACHMENT_TYPES, P2PGoodsReceipt, P2PGoodsReceiptAttachment, P2PGoodsReceiptItem
from app.modules.p2p.schemas.goods_receipt import (
    P2PGoodsReceiptCreate,
    P2PGoodsReceiptEditPayload,
    P2PGoodsReceiptInspectPayload,
    P2PGoodsReceiptResponse,
    P2PGoodsReceiptReversePayload,
)
from app.modules.p2p.service import generate_grn_number
from app.modules.store.models.item import StoreItem
from app.modules.projects.models.project import PmProject
from app.modules.store.models.location import StoreLocation
from app.modules.store.services.plant_access import ensure_location_allowed, filter_by_location, visible_location_ids
from app.modules.store.services.stock_ledger import post_stock_transaction
from app.modules.store.services.posting_period import stock_posting_block_reason
from app.modules.p2p.grn_posting import (
    post_quality_inspection, receive_into_free, release_settlement, reverse_quality_line, settle_fully_received, settle_line,
)
from app.modules.p2p.pre_po import grn_settlement_plan, receipt_for_po, receipts_for_pos, unsettled_for_receipt
from app.modules.store.services.valuation import ledger_sort_key
from app.utils.notifications import notify_user
from app.modules.quality.services.lots import needs_inspection_on_receipt, create_lot_for_grn_line, LotError
from app.modules.store.services.batches import (
    apply_line_inspection, batches_for_lines, create_grn_batches, grn_line_splits, line_batches, validate_grn_line_batches,
)

router = APIRouter(prefix="/p2p/goods-receipts", tags=["P2P"])


def _grn_tab(action: str):
    """GRNs are worked from Store › GRN & Inspection: keep the old Purchase-or-
    Store module gate and add the matching action on store:grn."""
    module_dep = require_any_app_access("purchase", "store")

    def _dependency(user: User = Depends(module_dep)) -> User:
        ensure_tab_action(user, "store", "grn", action)
        return user

    return _dependency

# PO statuses a GRN may still be raised against — not yet fully received,
# not draft (nothing to receive), not cancelled.
_RECEIVABLE_PO_STATUSES = ("issued", "acknowledged", "partially_fulfilled")

# A PO's status alone reaches "issued" as soon as it's raised, before the
# Purchase Head -> Director -> Partner PO approval chain (see p2p_requests.py
# approve-po) has completed. Receiving must also gate on the parent PR
# having cleared that chain, or a PO could be received against before it's
# financially approved.
_PO_APPROVED_PR_STATUSES = ("po_approved", "partially_received")


def _po_purchaser_name(db: Session, po: P2PPurchaseOrder) -> str:
    """The PO's purchaser, who moves it to GRN (owner, 2026-12-03), for the store-release message."""
    from app.modules.p2p import po_terms
    buyer = db.get(User, po_terms.po_buyer_id(db, po)) if po_terms.po_buyer_id(db, po) else None
    return (buyer.name or buyer.email) if buyer is not None else "the purchaser"


def _over_receipt_unlimited(db: Session) -> bool:
    """Procurement settings › Goods receipt: any extra quantity allowed (no % limit, reason optional)."""
    from app.modules.p2p.settings import get_setting
    try:
        return bool(get_setting(db, "grn_extra_no_limit"))
    except Exception:  # noqa: BLE001 — settings unavailable: keep the % rule
        return False


def _over_receipt_pct(db: Session) -> float:
    """Procurement settings › Goods receipt: how far above the ordered quantity a GRN line may be received (with a reason)."""
    from app.modules.p2p.settings import get_setting
    try:
        return max(0.0, min(100.0, float(get_setting(db, "grn_extra_tolerance_pct") or 0)))
    except (TypeError, ValueError):
        return 0.0


def _store_release_block_reason(db: Session, po: P2PPurchaseOrder) -> str | None:
    """A PO uploaded by Accounts is received only once it is with the store - since 2026-12-09 that happens with its final
    approval (po_desk.release_on_approval), so this only bites while the approval is still open."""
    if po.store_release_required and po.released_to_store_at is None:
        return (f"{po_phrase(po)} is not with the store yet - it goes there when its approval is complete. Ask its purchaser "
                f"({_po_purchaser_name(db, po)}) to follow up the approval (Procurement > Purchase Requisitions > the requisition).")
    return None


def _po_approval_block_reason(db: Session, po: P2PPurchaseOrder) -> str | None:
    """Why goods can't be received against this PO yet, or None if they can: its approval first, then
    (POs Accounts uploaded only) whether Accounts has moved it to the store."""
    return _approval_block_reason(db, po) or _store_release_block_reason(db, po)


def _approval_block_reason(db: Session, po: P2PPurchaseOrder) -> str | None:
    """Checks the PO approval (engine status, or the old Purchase Head /
    Director / Partner stamps of POs approved before it),
    not just a status string, and refuses a PO with no parent PR at all —
    such a PO never went through any approval chain."""
    from app.modules.p2p.po_split import EXTERNAL_PO_SOURCES, po_approval_status, po_is_released
    # A closed requisition is finished: what the vendor never supplied was written off when it was closed.
    owner_pr = db.get(P2PRequest, po.p2p_request_id) if po.p2p_request_id else None
    if owner_pr is not None and owner_pr.status == "closed":
        closed_on = owner_pr.closed_at.date().isoformat() if owner_pr.closed_at else "an earlier date"
        return (f"Requisition {owner_pr.p2p_number} was closed on {closed_on} — goods can't be received on it, and a closed "
                "requisition can't be reopened. Raise a new requisition for what is still needed.")
    if po.source in EXTERNAL_PO_SOURCES:
        return None  # approved in Tally and uploaded — no portal approval to wait for
    # A PO with its own approval request is judged on that request alone: one
    # requisition can carry several POs, and a sibling PO still in approval
    # (or the requisition's roll-up status) says nothing about this one.
    approval = po_approval_status(db, po)
    if approval is not None:
        if po_is_released(db, po):
            return None
        state = {"pending": "is still waiting for its approvers", "rejected": "was rejected", "cancelled": "was cancelled"}.get(
            approval, f"is not approved yet (approval status: {approval})")
        return (f"{po_phrase(po)} {state}. Goods can be received against it once its own approval is complete (its approvers "
                "and a Director) — other POs of the same requisition don't matter.")
    pr = db.query(P2PRequest).filter(P2PRequest.id == po.p2p_request_id).first() if po.p2p_request_id else None
    if not pr:
        return f"{po_phrase(po)} isn't linked to a purchase requisition, so it never went through PO approval — goods can't be received against it."
    # ME21N split: a PR with several POs is still 'PO raised' while another of
    # its POs is in approval — this PO's own final approval is what counts.
    from app.modules.p2p.po_split import live_pos, po_is_released
    if pr.status in ("po_drafted", "po_raised", "po_approved", "partially_received", "received") and len(live_pos(db, pr.id)) > 1:
        if po_is_released(db, po):
            return None
        return f"{po_phrase(po)} has not completed its approval yet — goods can be received once its approvers and a Director have signed it."
    if pr.status not in _PO_APPROVED_PR_STATUSES or pr.pending_po_approval_roles:
        pending = ", ".join(P2P_ROLE_LABELS.get(r, r) for r in pr.pending_po_approval_roles)
        pending_note = f" Still waiting on: {pending}." if pending else ""
        return f"{po_phrase(po)} has not completed its approval yet (request status: {pr.status}).{pending_note}"
    return None


def _received_by_po_item(db: Session, po_id: int) -> dict[int, float]:
    """Quantity already received per PO item, i.e. what's no longer pending
    from the vendor. A completed GRN's rejected quantity doesn't count — the
    vendor still owes a replacement for it, so only its accepted quantity is
    "used up". A draft GRN hasn't been inspected yet, so its full
    received_quantity counts until that's resolved."""
    received: dict[int, float] = {}
    grns = db.query(P2PGoodsReceipt).filter(
        P2PGoodsReceipt.purchase_order_id == po_id, P2PGoodsReceipt.status != "reversed",
    ).options(selectinload(P2PGoodsReceipt.items)).all()
    for g in grns:
        for it in g.items:
            # Per line: once a line has its accept/reject split (GRN inspection
            # or a Quality lot decision), only the accepted part is used up —
            # less anything returned to the vendor (a replacement is owed).
            qty = (net_accepted(it) if it.quality_status in _DECIDED_LINE_STATUSES else it.received_quantity)
            received[it.po_item_id] = received.get(it.po_item_id, 0) + (qty or 0)
    return received


_DECIDED_LINE_STATUSES = ("passed", "failed", "partial")


def net_accepted(it: P2PGoodsReceiptItem) -> float:
    """Accepted quantity still with us — accepted minus what went back to
    the vendor on a Return to Vendor."""
    return max((it.accepted_quantity or 0) - (it.returned_quantity or 0), 0.0)


def _po_rate(po_item) -> float | None:
    """Receipts are valued at the PO line's unit price (excl. GST) — the
    price agreed with the vendor — not at whatever the item's average is —
    plus the PO's planned delivery costs per unit (p2p/landed_cost.py)."""
    from app.modules.p2p.landed_cost import landed_rate
    return landed_rate(po_item)


def _fmt_qty(q: float) -> str:
    return f"{q:g}"


def _grn_store_scope(db: Session, user: User) -> set[int] | None:
    """Stores whose GRNs this user may see/record, or None for all.

    Purchase-team users (and admins) work across plants — a central buyer
    receives into any store, so Store → Plant Access does not apply to them.
    Store-only users are held to their plant's stores, the same as every
    other Store document (issues, returns, transfers …)."""
    if "purchase" in user.get_apps():
        return None
    return visible_location_ids(db, user)


def _get_grn_or_404(db: Session, grn_id: int, for_update: bool = False, user: User | None = None) -> P2PGoodsReceipt:
    """The GRN (404 if missing); with `user`, also 403 when it is outside their
    Store data scope (registered in p2p/access.py)."""
    q = db.query(P2PGoodsReceipt).options(
        selectinload(P2PGoodsReceipt.items),
    ).filter(P2PGoodsReceipt.id == grn_id)
    grn = (q.with_for_update() if for_update else q).first()
    if not grn:
        raise HTTPException(status_code=404, detail="Goods receipt not found")
    if user is not None:
        ensure_in_scope(db, user, grn)
    return grn


def _write_audit(db: Session, pr_id: int, action: str, user: User, summary: str) -> None:
    db.add(AuditLog(entity_type="p2p_request", entity_id=pr_id, action=action, performed_by_id=user.id, summary=summary))


def _sync_stock_for_grn(db: Session, grn: P2PGoodsReceipt, user_id: int, items: list | None = None) -> list[str]:
    """Posts each accepted line onto the Store stock ledger at
    grn.store_location_id, against the line's Item Master id (copied PR → PO
    → GRN) and valued at the PO unit price. Returns notes for any line that
    could NOT be posted (no store location on this GRN) so the Store team
    knows exactly what to fix; never raises — a stock-sync gap must not block
    completing the quality inspection itself."""
    notes: list[str] = []
    lines = grn.items if items is None else items
    if not grn.store_location_id:
        return [f"'{it.item_name}': GRN has no store location set — stock was not updated." for it in lines if (it.accepted_quantity or 0) > 0]

    for it in sorted(lines, key=lambda l: ledger_sort_key(l.store_item_id, grn.store_location_id)):
        if it.receipt_posting == "none":
            if (it.accepted_quantity or 0) > 0:
                notes.append(f"'{it.item_name}' is an asset line — it is not taken into store stock; Finance capitalises it "
                             "under Finance › Fixed Assets when the vendor's invoice is booked.")
            continue
        if it.receipt_posting == "free":
            # Went straight into Free stock when the GRN was recorded.
            continue
        if it.receipt_posting == "quality":
            # Already in Quality stock since the GRN was recorded: release / block it.
            post_quality_inspection(db, grn, it, user_id)
            continue
        qty = it.accepted_quantity or 0
        if qty <= 0:
            continue
        if not it.store_item_id:
            notes.append(f"'{it.item_name}': this older GRN line isn't linked to an Item Master item, so stock was not "
                         "updated — post it with a Store stock entry for this GRN.")
            continue
        # Batch-tracked line: one receipt row per heat (Store batches).
        for batch_no, part in grn_line_splits(db, it, qty):
            post_stock_transaction(
                db, item_id=it.store_item_id, location_id=grn.store_location_id, transaction_type="receipt",
                quantity=part, batch_number=batch_no, reference_type="grn", reference_number=grn.grn_number,
                transaction_date=grn.received_date, remarks=f"GRN {grn.grn_number} quality-passed receipt",
                created_by_id=user_id, vendor_name=grn.purchase_order.vendor_name if grn.purchase_order else None,
                unit_cost=_po_rate(it.po_item), cost_source="po_rate" if _po_rate(it.po_item) else None,
            )
    return notes


def _post_grn_stock_or_409(db: Session, grn: P2PGoodsReceipt, user_id: int, items: list) -> list[str]:
    """_sync_stock_for_grn for the inspection endpoint: when the ledger refuses
    the receipt (store made inactive, items frozen by a physical count, a
    receipt needing a rate) the whole inspection is rolled back and the real
    reason returned — never a half-completed GRN or a server error."""
    try:
        return _sync_stock_for_grn(db, grn, user_id, items)
    except ValueError as e:
        number = grn.grn_number
        db.rollback()
        raise HTTPException(status_code=409, detail=f"GRN {number} can't be put into stock, so the inspection was not saved: {e}")


def _to_response(db: Session, grn: P2PGoodsReceipt) -> P2PGoodsReceiptResponse:
    resp = P2PGoodsReceiptResponse.model_validate(grn)
    po = grn.purchase_order
    resp.po_number = po.po_number
    resp.tally_po_number = tally_no(po)
    resp.po_date = po.po_date
    resp.p2p_request_id = po.p2p_request_id
    resp.vendor_name = po.vendor_name
    if po.p2p_request_id:
        pr = db.query(P2PRequest).filter(P2PRequest.id == po.p2p_request_id).first()
        if pr:
            resp.p2p_number = pr.p2p_number
    if grn.store_location_id:
        loc = db.query(StoreLocation).filter(StoreLocation.id == grn.store_location_id).first()
        if loc:
            resp.store_location_name = loc.name
    user_ids = {grn.received_by_id, grn.inspected_by_id, grn.reversed_by_id} - {None}
    if user_ids:
        users = {u.id: u for u in db.query(User).filter(User.id.in_(user_ids)).all()}
        if grn.received_by_id and grn.received_by_id in users:
            resp.received_by_name = users[grn.received_by_id].name or users[grn.received_by_id].email
        if grn.inspected_by_id and grn.inspected_by_id in users:
            resp.inspected_by_name = users[grn.inspected_by_id].name or users[grn.inspected_by_id].email
        if grn.reversed_by_id and grn.reversed_by_id in users:
            resp.reversed_by_name = users[grn.reversed_by_id].name or users[grn.reversed_by_id].email
    batches = batches_for_lines(db, [i.id for i in resp.items])
    from app.modules.store.models.bin import StoreBin
    bin_ids = {it.bin_id for it in resp.items} - {None}
    bin_codes = {b.id: b.code for b in db.query(StoreBin).filter(StoreBin.id.in_(bin_ids)).all()} if bin_ids else {}
    # Quality status per line (read-only for Store): one query for every lot of this GRN's lines.
    from app.modules.quality.models.inspection_lot import QualityInspectionLot
    lots_by_line: dict[int, list] = {}
    for lot in db.query(QualityInspectionLot).filter(
        QualityInspectionLot.grn_item_id.in_([i.id for i in resp.items] or [-1]),
        QualityInspectionLot.status != "cancelled",
    ).order_by(QualityInspectionLot.lot_number.asc()).all():
        lots_by_line.setdefault(lot.grn_item_id, []).append(lot)
    for it in resp.items:
        it.batches = batches.get(it.id, [])
        it.bin_code = bin_codes.get(it.bin_id)
        line_lots = lots_by_line.get(it.id, [])
        if line_lots:
            it.quality_lots = [{"id": l.id, "lot_number": l.lot_number, "status": l.status, "decision": l.decision,
                                "quantity": l.quantity} for l in line_lots]
            it.quality_lot_number = ", ".join(l.lot_number for l in line_lots)
            # An open lot wins: Store should read "in quality check" while any heat is still waiting.
            lead = next((l for l in line_lots if l.status in ("created", "in_inspection", "results_recorded")), line_lots[0])
            it.quality_lot_id, it.quality_lot_status, it.quality_lot_decision = lead.id, lead.status, lead.decision
    # Edit GRN (2026-12-10): what an edit can't change, with the reason.
    from app.modules.p2p import grn_edit
    resp.edit_blocked_reason = grn_edit.edit_blocked_reason(grn)
    if resp.edit_blocked_reason is None:
        locks, resp.store_locked_reason = grn_edit.lock_info(db, grn)
        for it in resp.items:
            it.qty_locked_reason = locks.get(it.id)
    return resp


def _sync_po_and_pr_status(db: Session, po: P2PPurchaseOrder, user_id: int) -> None:
    """Rolls a PO's completed-GRN accepted quantities up into its fulfilment
    status, and mirrors that onto the parent P2PRequest's legacy
    receipt_status/received_quantity/status fields — those are what
    POST /p2p/requests/{id}/close still gates on, so this keeps that
    downstream flow working without duplicating the close logic here."""
    po_items = db.query(P2PPurchaseOrderItem).filter(P2PPurchaseOrderItem.purchase_order_id == po.id).all()
    ordered_total = sum(i.quantity for i in po_items)

    accepted_by_item: dict[int, float] = {}
    completed_grns = (
        db.query(P2PGoodsReceipt)
        .filter(P2PGoodsReceipt.purchase_order_id == po.id, P2PGoodsReceipt.status == "completed")
        .options(selectinload(P2PGoodsReceipt.items))
        .all()
    )
    for g in completed_grns:
        for it in g.items:
            accepted_by_item[it.po_item_id] = accepted_by_item.get(it.po_item_id, 0) + net_accepted(it)
    # Service lines are "received" by accepted service entries, not GRNs.
    from app.modules.p2p.service import accepted_service_qty_by_po_item
    for po_item_id, qty in accepted_service_qty_by_po_item(db, po.id).items():
        accepted_by_item[po_item_id] = accepted_by_item.get(po_item_id, 0) + qty
    accepted_total = sum(accepted_by_item.values())

    if po.closed_at is not None and po.status != "cancelled":
        # Closed by Accounts (balance written off): a reversed GRN or a return never reopens it.
        po.status = "fulfilled"
    elif accepted_total <= 0:
        po.status = "issued" if po.status not in ("draft", "cancelled") else po.status
    elif ordered_total and accepted_total < ordered_total:
        po.status = "partially_fulfilled"
    else:
        po.status = "fulfilled"
    # A Before-PO receipt closes once its PO is received in full.
    from app.modules.p2p.pre_po import close_receipt_if_po_received
    close_receipt_if_po_received(db, po)

    if not po.p2p_request_id:
        return
    pr = db.query(P2PRequest).filter(P2PRequest.id == po.p2p_request_id).first()
    if not pr:
        return
    old_status = pr.status
    pr.ordered_quantity = ordered_total
    pr.received_quantity = accepted_total
    # inspected_at is a naive (timestamp-without-tz) column, but
    # inspect_goods_receipt assigns an aware datetime — and the session's
    # identity map hands the just-inspected GRN back with that aware value
    # while earlier GRNs load naive, so a mixed max() would raise TypeError
    # on the second GRN of a PO. Both represent UTC; strip tzinfo to compare.
    def _grn_ts(g: P2PGoodsReceipt) -> datetime:
        ts = g.inspected_at or g.created_at
        if ts is None:  # saved just now, not inspected: created_at is still the DB default — it is the newest
            return datetime.max
        return ts.replace(tzinfo=None) if ts.tzinfo else ts

    latest_grn = max(completed_grns, key=_grn_ts, default=None)
    if latest_grn:
        pr.grn_number = latest_grn.grn_number
    # The requisition's status is a roll-up of ALL its POs (po_split.rollup_pr_status below) — never set
    # from this one PO, or a second PO's receipt would overwrite what the first one said.
    if accepted_total <= 0:
        pr.receipt_status = "pending"
    elif ordered_total and accepted_total < ordered_total:
        pr.receipt_status = "partial"
    else:
        pr.receipt_status = "received"
    # One requisition can carry several POs from several buyers: its status, PO value and received
    # quantity come from all its POs (forced — also for a single PO).
    from app.modules.p2p.po_split import rollup_pr_status
    rollup_pr_status(db, pr, user_id, force=True)
    if pr.status != old_status:
        db.add(AuditLog(
            entity_type="p2p_request", entity_id=pr.id, action="receipt_updated", performed_by_id=user_id,
            summary=f"Receipt status updated to '{pr.receipt_status}' ({pr.received_quantity or 0:g}/{pr.ordered_quantity or 0:g} accepted across its POs) for {pr.p2p_number}.",
            old_value=old_status, new_value=pr.status,
        ))


def _tell_accounts_grn_invoice(db: Session, grn: P2PGoodsReceipt, actor: User | None, uploaded_now: bool) -> None:
    """Accounts hear about the vendor invoice on a GRN (owner, 2026-12-03): when it is uploaded (saying whether the GRN is
    complete or still in quality check) and, for an invoice uploaded before, when the GRN completes. The Accounts users of
    Procurement > Settings; numbers, vendor and status only - no prices."""
    from app.modules.p2p import rfq_handoff
    po = grn.purchase_order
    if po is None:
        return
    has_invoice = any(a.doc_type == "invoice" for a in (grn.attachments or []))
    if not uploaded_now and not has_invoice:
        return
    done = grn.status == "completed"
    state = ("The GRN is complete - book the bill." if done
             else "The GRN is still in quality check - you will be told when it completes.")
    if uploaded_now:
        title = f"Invoice uploaded - GRN {grn.grn_number} complete" if done else f"Invoice uploaded on GRN {grn.grn_number}"
        by = f" by {actor.name or actor.email}" if actor is not None else ""
        msg = (f"The vendor invoice of {po_phrase(po)}"
               + f", {po.vendor_name or 'vendor'}, was uploaded on GRN {grn.grn_number}{by}. {state}")
    else:
        title = f"GRN {grn.grn_number} complete - invoice is on it"
        msg = (f"GRN {grn.grn_number} of {po_phrase(po)} ({po.vendor_name or 'vendor'}) is complete after the quality check. "
               "The vendor invoice is on the GRN - book the bill.")
    for uid in rfq_handoff.po_desk_user_ids(db):
        if actor is None or uid != actor.id:
            notify_user(db, user_id=uid, title=title, message=msg, notification_type="p2p_grn_invoice_for_accounts",
                        entity_type="p2p_goods_receipt", entity_id=grn.id)


def _notify_requester_grn_completed(db: Session, po: P2PPurchaseOrder, grn: P2PGoodsReceipt) -> None:
    """Bell (never Teams) to the requester once per completed GRN: which PR, which GRN, which PO."""
    if not po.p2p_request_id:
        return
    pr = db.get(P2PRequest, po.p2p_request_id)
    if pr is None or not pr.requested_by_id:
        return
    notify_user(
        db, user_id=pr.requested_by_id,
        title=f"Goods received on {pr.p2p_number}",
        message=f"Goods received on {pr.p2p_number}: {grn.grn_number} on {po_phrase(po)}.",
        notification_type="p2p_grn_completed", entity_type="p2p_request", entity_id=pr.id,
    )


@router.get("", response_model=list[P2PGoodsReceiptResponse])
async def list_goods_receipts(
    purchase_order_id: int | None = Query(None),
    p2p_request_id: int | None = Query(None),
    status: str | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("view")),
):
    q = db.query(P2PGoodsReceipt).options(selectinload(P2PGoodsReceipt.items)).join(
        P2PPurchaseOrder, P2PGoodsReceipt.purchase_order_id == P2PPurchaseOrder.id
    )
    q = filter_by_location(q, P2PGoodsReceipt.store_location_id, _grn_store_scope(db, user))
    q = apply_scope(q, user, P2PGoodsReceipt)
    if purchase_order_id:
        q = q.filter(P2PGoodsReceipt.purchase_order_id == purchase_order_id)
    if p2p_request_id:
        q = q.filter(P2PPurchaseOrder.p2p_request_id == p2p_request_id)
    if status:
        q = q.filter(P2PGoodsReceipt.status == status)
    grns = q.order_by(P2PGoodsReceipt.created_at.desc()).all()
    return [_to_response(db, g) for g in grns]


@router.get("/pending-purchase-orders")
async def list_pending_purchase_orders(
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("view")),
):
    """POs that still have quantity outstanding to receive — feeds the
    "start a new GRN" picker on the frontend. Store-only users see only POs for their plant's stores
    (the PO's ship-to store, on the header or any line, or the store a Before-PO receipt holds its goods in)."""
    pos = db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items).selectinload(P2PPurchaseOrderItem.store_item)).filter(
        P2PPurchaseOrder.status.in_(_RECEIVABLE_PO_STATUSES),
        # A PO Accounts uploaded shows here once it is with the store - that is, from its final approval (2026-12-09).
        or_(P2PPurchaseOrder.store_release_required.is_(False), P2PPurchaseOrder.released_to_store_at.is_not(None)),
        P2PPurchaseOrder.closed_at.is_(None),
    ).order_by(P2PPurchaseOrder.po_date.desc()).all()
    # One query each instead of one per PO: requisitions, their requesters, Before-PO receipts (+ lots), projects.
    extra_pct = _over_receipt_pct(db)
    no_limit = _over_receipt_unlimited(db)
    po_ids = [po.id for po in pos]
    prs = {p.id: p for p in db.query(P2PRequest).filter(P2PRequest.id.in_({po.p2p_request_id for po in pos if po.p2p_request_id} or {-1})).all()}
    requesters = {u.id: u for u in db.query(User).filter(User.id.in_({p.requested_by_id for p in prs.values() if p.requested_by_id} or {-1})).all()}
    # PR lines: the plant unit each line is delivered to, and the project (if any) each line is bought for.
    pr_lines: dict[int, list[P2PRequestItem]] = {}
    for li in db.query(P2PRequestItem).filter(P2PRequestItem.p2p_request_id.in_(set(prs) or {-1})).all():
        pr_lines.setdefault(li.p2p_request_id, []).append(li)
    receipts = receipts_for_pos(db, po_ids)
    scope = _grn_store_scope(db, user)
    projects: dict[int, dict | None] = {
        p.id: {"code": p.project_code, "name": p.name}
        for p in db.query(PmProject).filter(PmProject.id.in_(
            {p.order_project_id for p in prs.values() if p.order_project_id}
            | {i.order_project_id for po in pos for i in po.items if i.order_project_id} or {-1})).all()}

    def _project(pid: int | None) -> dict | None:
        if not pid:
            return None
        if pid not in projects:
            p = db.get(PmProject, pid)
            projects[pid] = {"code": p.project_code, "name": p.name} if p is not None else None
        return projects[pid]

    # Unit (plant) the goods come to (owner, 2026-12-01): the PO's plant, else the plant of its ship-to store.
    from app.modules.organization.models.branch import Branch
    store_ids = {po.ship_to_location_id for po in pos} | {i.ship_to_location_id for po in pos for i in po.items}
    stores = {s_.id: s_ for s_ in db.query(StoreLocation).filter(StoreLocation.id.in_((store_ids - {None}) or {-1})).all()}
    branch_ids = {po.plant_branch_id for po in pos} | {s_.branch_id for s_ in stores.values()}
    branches = dict(db.query(Branch.id, Branch.name).filter(Branch.id.in_((branch_ids - {None}) or {-1})).all())

    # Rate, discount and rate after discount per line (owner, 2026-12-10), for those who may see purchase rates: Store > Items >
    # Stock value & rates, or the Purchase Orders prices. The PO line's rate is the agreed rate (after discount); the awarded
    # quote line gives the rate before the discount and the discount %.
    from app.core.permission_registry import can_feature
    from app.modules.p2p.models.vendor_quotation import VendorQuotationItem
    from app.modules.p2p.pricing import sees_prices_strict
    show_rates = can_feature(user, "store", "items", "stock_values", "view") or sees_prices_strict(user, "purchase_orders")
    quote_lines = {q.id: q for q in db.query(VendorQuotationItem).filter(VendorQuotationItem.id.in_(
        {i.vendor_quotation_item_id for po in pos for i in po.items if i.vendor_quotation_item_id} or {-1})).all()} if show_rates else {}

    def _rates(i) -> dict:
        if not show_rates:
            return {"rate": None, "discount_pct": None, "net_price": None, "gst_rate": None}
        qi = quote_lines.get(i.vendor_quotation_item_id) if i.vendor_quotation_item_id else None
        disc = qi.discount_pct if qi is not None and (qi.discount_pct or 0) > 0 else None
        before = qi.unit_price if disc and qi.unit_price is not None else i.unit_price
        return {"rate": before, "discount_pct": disc, "net_price": i.unit_price, "gst_rate": i.tax_rate}

    result = []
    for po in pos:
        if _po_approval_block_reason(db, po):
            continue
        if all(i.category == "service" for i in po.items):
            continue  # a services-only PO has nothing to receive on a GRN
        bpo = receipts.get(po.id)
        ship_to = po.ship_to_location_id or next((i.ship_to_location_id for i in po.items if i.ship_to_location_id), None)
        if scope is not None:
            po_stores = {po.ship_to_location_id, *(i.ship_to_location_id for i in po.items), bpo.store_location_id if bpo else None} - {None}
            if not po_stores & scope:
                continue  # another plant's PO: Store → Plant Access applies to store-only users
        pr = prs.get(po.p2p_request_id) if po.p2p_request_id else None
        received = _received_by_po_item(db, po.id)
        requester = requesters.get(pr.requested_by_id) if pr and pr.requested_by_id else None
        pr_project = _project(pr.order_project_id) if pr else None
        lines = pr_lines.get(pr.id, []) if pr else []
        # No project on the PR header: the projects its lines are bought for (one PR may serve several).
        line_projects = [] if pr_project else [
            p for p in dict.fromkeys(_project(li.order_project_id)["code"] for li in lines
                                     if li.order_project_id and _project(li.order_project_id)) if p]
        ship_units = list(dict.fromkeys(li.ship_to.strip() for li in lines if li.ship_to and li.ship_to.strip()))
        # Goods a Before-PO receipt already put into stock: receiving them here settles them (no second posting).
        pre_po_number, pre_po_left = unsettled_for_receipt(db, po, bpo)
        result.append({
            "id": po.id,
            "po_number": po.po_number,
            "tally_po_number": tally_no(po),
            "vendor_name": po.vendor_name,
            "p2p_number": pr.p2p_number if pr else None,
            # Who asked for these goods and what for — the store keeper sees it
            # while receiving, so the material goes to the right person / project.
            "pr_purpose": P2P_PURPOSES.get(pr.purpose or "") if pr else None,
            "pr_charged_to": pr.project_label if pr else None,
            "pr_requested_by": (requester.name or requester.email) if requester else None,
            "pr_department": pr.department if pr else None,
            "pr_required_date": pr.required_date if pr else None,
            "pr_priority": pr.priority if pr else None,
            "pr_project": pr_project,
            "pr_line_projects": line_projects,
            # Plant unit(s) the requester asked the goods to be delivered to.
            "pr_delivery_units": ship_units,
            # Every line marked Inhouse and no project anywhere: bought for the company itself.
            "pr_inhouse": bool(lines) and not pr_project and not line_projects
                and all((li.project_inhouse or "").lower() == "inhouse" for li in lines),
            # Store the PO asks the goods to be delivered to — pre-fills the receiving store.
            "ship_to_location_id": ship_to,
            "ship_to_store_name": stores[ship_to].name if ship_to in stores else None,
            "delivery_unit": branches.get(po.plant_branch_id)
                or (branches.get(stores[ship_to].branch_id) if ship_to in stores else None)
                or (", ".join(ship_units) if ship_units else None),
            # The store the Before-PO receipt holds its goods in, while some of them are still to be settled: the GRN
            # must be received into it, so the form pre-fills it.
            "pre_po_store_location_id": bpo.store_location_id if bpo is not None and pre_po_left else None,
            "status": po.status,
            "po_date": po.po_date,
            "expected_delivery": po.expected_delivery,
            # The approved PO file (Tally PO + terms, stamped and signed) can be opened from the GRN form (owner, 2026-12-09).
            "has_po_document": bool(po.document_sharepoint_path),
            # How far above the ordered quantity a line may be received (with a reason), % of the ordered quantity.
            "grn_extra_tolerance_pct": extra_pct,
            "grn_extra_no_limit": no_limit,
            "items": [
                {"id": i.id, "item_name": i.item_name, "unit": i.unit, "quantity": i.quantity,
                 "received_quantity": received.get(i.id, 0), "pending_quantity": max(0.0, i.quantity - received.get(i.id, 0)),
                 "category": i.category,
                 # Batch-tracked items need the vendor's heat(s) + mill TC on the GRN.
                 "store_item_id": i.store_item_id,
                 "batch_controlled": bool(i.store_item is not None and i.store_item.batch_controlled),
                 "expiry_controlled": bool(i.store_item is not None and i.store_item.expiry_controlled),
                 # The Item Master's "Quality check on receipt" - pre-ticks the GRN line's quality check (2026-12-03).
                 "inspection_on_receipt": bool(i.store_item is not None and i.store_item.inspection_on_receipt),
                 # Serialised items need one serial number per unit (IQ01).
                 "serial_controlled": bool(i.store_item is not None and i.store_item.serial_controlled),
                 # Order Project vehicle / lot the line is bought for (Store tags the stock with it).
                 "order_project_id": i.order_project_id, "order_project_element_id": i.order_project_element_id,
                 # A project without units (one project = one machine) has no element —
                 # fall back to the project itself so the line still shows what it is for.
                 "order_project_number": i.order_project_number or (_project(i.order_project_id) or {}).get("code"),
                 "order_project_name": (_project(i.order_project_id) or {}).get("name"),
                 "order_project_element_no": i.order_project_element_no,
                 "order_project_element_label": i.order_project_element_label,
                 "item_code": i.store_item.item_code if i.store_item is not None else None,
                 "make": i.make, "part_code": i.part_code, "specification": i.specification,
                 # No item code yet (typed by hand on the PR): its PR line's Item Master
                 # category, to pre-fill '+ New item code' on the GRN.
                 "pr_item_category": None if i.store_item_id else next(
                     (li.category for li in lines if li.id == i.pr_item_id), None),
                 "pre_po_receipt_number": pre_po_number if pre_po_left.get(i.id) else None,
                 "pre_po_unsettled_qty": pre_po_left.get(i.id, 0.0),
                 "delivery_date": i.delivery_date, **_rates(i)}
                # Service lines are confirmed on a service entry, never on a GRN.
                for i in po.items if i.category != "service"
            ],
        })
    return result


@router.get("/pending-purchase-orders/{po_id}/document")
async def get_pending_po_document(
    po_id: int,
    with_terms: bool = True,
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("view")),
):
    """The approved copy of a PO the store is receiving against (owner, 2026-12-09: "GRN me PO approved copy show kare"):
    the uploaded Tally PO with its terms pages, carrying the company stamp and the approving Director's signature - the same
    file the vendor was sent (po_terms.final_pdf); ?with_terms=false gives the stamped PO alone. Only for a PO this user could pick on the GRN form: approved, released to
    the store, not closed, and (store-only users) shipping to one of their plant's stores. Store staff need no Procurement access."""
    from fastapi.responses import Response
    from app.core.config import settings
    from app.modules.p2p import po_terms
    from app.modules.p2p.po_ref import file_safe
    from app.utils.sharepoint import download_file_content

    po = db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items)).filter(P2PPurchaseOrder.id == po_id).first()
    receivable = (
        po is not None and po.status in _RECEIVABLE_PO_STATUSES and po.closed_at is None
        and (not po.store_release_required or po.released_to_store_at is not None)
    )
    if not receivable:
        raise HTTPException(status_code=404, detail="This PO is not open for receiving, so its copy can't be shown here. Reload the GRN form and pick the PO again.")
    block = _po_approval_block_reason(db, po)
    if block:
        raise HTTPException(status_code=409, detail=block)
    scope = _grn_store_scope(db, user)
    if scope is not None:
        bpo = receipt_for_po(db, po)
        po_stores = {po.ship_to_location_id, *(i.ship_to_location_id for i in po.items), bpo.store_location_id if bpo else None} - {None}
        if not po_stores & scope:
            raise HTTPException(status_code=403, detail=(
                f"{po_phrase(po)} ships to another plant's store. Ask an admin to add that plant in Store › Plant Access for your user."))
    if not po.document_sharepoint_path:
        raise HTTPException(status_code=404, detail=(
            f"{po_phrase(po)} has no uploaded PO file - it was made before PO files were uploaded. Ask the purchaser for a copy."))
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="The PO file is kept in SharePoint, and SharePoint is not set up on this server. Ask the admin to set SHAREPOINT_SITE_ID.")

    content, content_type = await download_file_content(settings.SHAREPOINT_SITE_ID, po.document_sharepoint_path)
    is_pdf = b"%PDF" in content[:1024]
    content = await po_terms.final_pdf(db, po, user, with_terms and is_pdf, tally_bytes=content)
    media_type = "application/pdf" if is_pdf else (po.document_content_type or content_type)
    name = (f"{file_safe(po)} with terms.pdf" if with_terms else f"{file_safe(po)}.pdf") if is_pdf else (po.document_filename or file_safe(po))
    ascii_name = name.encode("ascii", "ignore").decode().replace('"', "").replace("\\", "") or "po.pdf"
    from urllib.parse import quote
    return Response(content=content, media_type=media_type, headers={
        "Content-Disposition": f"inline; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}",
        "X-Content-Type-Options": "nosniff",
    })


@router.get("/print-inward-register")
async def print_gate_inward_register(
    date_from: date = Query(...),
    date_to: date = Query(...),
    location_id: int | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("print")),
):
    """F/STR/02 Gate Inward Register (owner's ISO format) as Excel: one row per
    GRN line and Before-PO receipt line received in the date range
    (store/services/iso_registers.py). Before-PO lines need the Before PO tab."""
    from fastapi.responses import Response
    from app.core.permission_registry import can_feature
    from app.modules.store.services.iso_registers import (
        XLSX_MEDIA_TYPE, RegisterError, build_inward_register, stream_name,
    )
    if location_id is not None:
        if not db.get(StoreLocation, location_id):
            raise HTTPException(status_code=404, detail="Store not found — it may have been removed. Reload the page and pick the store again.")
        ensure_location_allowed(db, user, location_id, _grn_store_scope(db, user))
        stores = {location_id}
    else:
        stores = _grn_store_scope(db, user)
    try:
        content = build_inward_register(db, user, date_from=date_from, date_to=date_to, location_ids=stores,
                                        include_before_po=can_feature(user, "store", "grn", "before_po", "view"))
    except RegisterError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return Response(content=content, media_type=XLSX_MEDIA_TYPE, headers={
        "Content-Disposition": f'attachment; filename="{stream_name("F-STR-02_Gate_Inward_Register", date_from, date_to)}"'})


@router.get("/{grn_id}", response_model=P2PGoodsReceiptResponse)
async def get_goods_receipt(
    grn_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("view")),
):
    grn = _get_grn_or_404(db, grn_id, user=user)
    scope = _grn_store_scope(db, user)
    if scope is not None:
        ensure_location_allowed(db, user, grn.store_location_id, allowed=scope)
    return _to_response(db, grn)


# ── Vendor invoice / delivery challan files (owner, 2026-11-19) ──────────────

def _grn_in_reach(db: Session, grn_id: int, user: User) -> P2PGoodsReceipt:
    grn = _get_grn_or_404(db, grn_id, user=user)
    scope = _grn_store_scope(db, user)
    if scope is not None:
        ensure_location_allowed(db, user, grn.store_location_id, allowed=scope)
    return grn


def _grn_attachment(db: Session, grn_id: int, attachment_id: int, user: User) -> P2PGoodsReceiptAttachment:
    from app.core.config import settings
    grn = _grn_in_reach(db, grn_id, user)
    att = next((a for a in grn.attachments if a.id == attachment_id), None)
    if att is None:
        raise HTTPException(status_code=404, detail=f"That file is not on {grn.grn_number} any more — reload the GRN to see its current files.")
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="File storage (SharePoint) is not configured on the server — ask the administrator to set SHAREPOINT_SITE_ID.")
    return att


@router.post("/{grn_id}/attachments", response_model=P2PGoodsReceiptResponse)
async def attach_file_to_goods_receipt(
    grn_id: int,
    file: UploadFile = File(...),
    doc_type: str = Form("invoice"),
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("create")),
):
    """Store adds the vendor's tax invoice / delivery challan (photo or PDF) that came with the goods —
    while receiving, or later on the GRN. Size / type checks live in utils/sharepoint.py."""
    from app.core.config import settings
    from app.utils.sharepoint import build_sharepoint_folder_path, upload_file_to_sharepoint
    grn = _grn_in_reach(db, grn_id, user)
    if doc_type not in GRN_ATTACHMENT_TYPES:
        raise HTTPException(status_code=400, detail=f"File type '{doc_type}' isn't valid — choose one of: {', '.join(GRN_ATTACHMENT_TYPES)}.")
    if grn.status == "reversed":
        raise HTTPException(status_code=409, detail=f"{grn.grn_number} was reversed, so files can't be added to it — attach them to the GRN that replaced it.")
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="File storage (SharePoint) is not configured on the server, so files can't be stored — ask the administrator to set SHAREPOINT_SITE_ID.")
    folder = build_sharepoint_folder_path(user.name or user.email or "", "grn", grn.grn_number)
    result = await upload_file_to_sharepoint(settings.SHAREPOINT_SITE_ID, folder, file)
    db.add(P2PGoodsReceiptAttachment(
        goods_receipt_id=grn.id, doc_type=doc_type, filename=result["name"], content_type=file.content_type,
        size=result["size"], sharepoint_path=result["path"], sharepoint_url=result.get("webUrl"), uploaded_by_id=user.id))
    if grn.purchase_order and grn.purchase_order.p2p_request_id:
        label = {"invoice": "vendor invoice", "challan": "delivery challan"}.get(doc_type, "file")
        _write_audit(db, grn.purchase_order.p2p_request_id, "grn_file_attached", user,
                     f"{user.name or user.email} attached the {label} '{result['name']}' to {grn.grn_number}.")
    if doc_type == "invoice":
        _tell_accounts_grn_invoice(db, grn, user, uploaded_now=True)
    db.commit()
    db.refresh(grn)
    return _to_response(db, grn)


@router.get("/{grn_id}/attachments/{attachment_id}/content")
async def get_goods_receipt_attachment(
    grn_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("view")),
):
    from fastapi.responses import Response
    from app.core.config import settings
    from app.utils.sharepoint import download_file_content
    att = _grn_attachment(db, grn_id, attachment_id, user)
    content, content_type = await download_file_content(settings.SHAREPOINT_SITE_ID, att.sharepoint_path or "")
    from app.core.file_headers import file_headers, media_type_for  # type and name never come from the uploader
    return Response(content=content, media_type=media_type_for(att.filename), headers=file_headers(att.filename, default="attachment"))


@router.get("/{grn_id}/attachments/{attachment_id}/preview")
async def preview_goods_receipt_attachment(
    grn_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("view")),
):
    """Short-lived Microsoft-viewer link for the in-portal viewer, after the same checks as /content."""
    from app.core.config import settings
    from app.utils.sharepoint import get_preview_url
    att = _grn_attachment(db, grn_id, attachment_id, user)
    return {"getUrl": await get_preview_url(settings.SHAREPOINT_SITE_ID, att.sharepoint_path or "")}


def _link_line_on_grn(db: Session, po: P2PPurchaseOrder, po_item: P2PPurchaseOrderItem, store_item_id: int, user: User) -> None:
    """A PO line with no item code (typed by hand on the PR, 2026-11-18) gets one
    on its first GRN: the Item Master item Store picked or just added. The PO
    line and its PR line are linked for good (the typed name stays as the
    record of what was asked for); stock, valuation and project holds then run
    on that id as for any other line. Rolled back with the GRN if it fails."""
    from app.modules.p2p.item_link import item_category_for, purchasable_item
    item = purchasable_item(db, store_item_id, f"'{po_item.item_name}'")
    po_item.store_item_id = item.id
    po_item.item_category = item_category_for(db, item.id)
    pr_line = db.get(P2PRequestItem, po_item.pr_item_id) if po_item.pr_item_id else None
    if pr_line is not None and not pr_line.store_item_id:
        pr_line.store_item_id = item.id
    db.flush()
    if not po.p2p_request_id:
        return
    db.add(AuditLog(
        entity_type="p2p_request", entity_id=po.p2p_request_id, action="po_line_linked", performed_by_id=user.id,
        summary=f"{user.name or user.email} gave {po_phrase(po)} line '{po_item.item_name}' item code "
                f"{item.item_code} {item.item_name} on the goods receipt.",
    ))


@router.post("", response_model=P2PGoodsReceiptResponse)
async def create_goods_receipt(
    payload: P2PGoodsReceiptCreate,
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("create")),
):
    # Locks the PO row for the rest of this transaction — without it, two
    # concurrent (or double-submitted) requests against the same PO each
    # compute `already_received` from the same pre-commit snapshot and can
    # both pass the "still outstanding" check below, over-receiving the PO
    # with two separate GRN rows. A second request now blocks here until the
    # first commits or rolls back, so its own already_received query is
    # guaranteed to see that first GRN.
    po = db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items)).filter(
        P2PPurchaseOrder.id == payload.purchase_order_id
    ).with_for_update().first()
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if po.closed_at is not None:
        closer = db.get(User, po.closed_by_id) if po.closed_by_id else None
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} was closed by {(closer.name or closer.email) if closer else 'Accounts'} on {po.closed_at:%d-%m-%Y}"
            f"{f' ({po.close_reason})' if po.close_reason else ''} - nothing more can be received on it; "
            "raise a new requisition if the goods are still needed."))
    # Every GRN posts stock at once (SAP 101), so it must name the store the
    # goods physically went into — no store = no stock, which is never right.
    if not payload.store_location_id:
        raise HTTPException(status_code=422, detail="Pick the store the goods were received into — the GRN puts them into that store's stock.")
    # Store keepers record GRNs too (plan §16 #3) — only into their own plant's
    # stores. Purchase-team users are cross-plant and skip the plant check.
    scope = _grn_store_scope(db, user)
    if scope is not None:
        ensure_location_allowed(db, user, payload.store_location_id, allowed=scope)
    if payload.store_location_id:
        loc = db.get(StoreLocation, payload.store_location_id)
        if not loc:
            raise HTTPException(status_code=404, detail="The store picked for this GRN no longer exists — reload the page and pick another store.")
        if loc.is_active is False:
            raise HTTPException(status_code=422, detail=f"Store '{loc.name}' is inactive, so goods can't be received into it — reactivate it under Store → Settings → Stores, or pick another store.")
    if po.status not in _RECEIVABLE_PO_STATUSES:
        raise HTTPException(status_code=409, detail=f"Cannot record a receipt against a PO with status '{po.status}'")
    block_reason = _po_approval_block_reason(db, po)
    if block_reason:
        raise HTTPException(status_code=409, detail=block_reason)
    if not payload.items:
        raise HTTPException(status_code=422, detail="At least one item is required")

    po_items_by_id = {i.id: i for i in po.items}

    # Already-received quantity per PO item, so a new GRN can't push the
    # total past what was actually ordered.
    already_received = _received_by_po_item(db, po.id)

    if payload.received_date and payload.received_date > date.today():
        raise HTTPException(status_code=422, detail=f"Received date {payload.received_date.isoformat()} is in the future — record the GRN on the day the goods arrive (today or earlier).")
    if payload.received_date and po.po_date and payload.received_date < po.po_date:
        raise HTTPException(status_code=422, detail=f"Received date {payload.received_date.isoformat()} is before {po_phrase(po)}'s date ({po.po_date.isoformat()}) — goods can't be received against a PO before it was raised. Check the date.")
    # MM posting period: not into a period Finance has closed.
    period_block = stock_posting_block_reason(db, payload.received_date or date.today())
    if period_block:
        raise HTTPException(status_code=409, detail=period_block)
    # Gate entry + vendor invoice / challan / e-way bill / vehicle (grn_documents.py).
    from app.modules.p2p.grn_documents import validate_grn_documents, validate_grn_line_extras
    grn_docs = validate_grn_documents(db, po, payload)
    line_serials: list[list[str]] = []
    serials_seen: dict[int, set[str]] = {}

    # Same PO line twice on one GRN: count both, or the open-quantity check
    # below sees each half alone and lets the PO be over-received.
    in_this_grn: dict[int, float] = {}
    # Receiving more than the PO has pending (owner, 2026-12-09): allowed up to the Procurement setting's % of the ordered
    # quantity, and only with the store's reason on that line. No Before-PO receipt is made for it.
    extra_pct = _over_receipt_pct(db)
    no_limit = _over_receipt_unlimited(db)
    over_lines: list[str] = []
    for item_payload in payload.items:
        po_item = po_items_by_id.get(item_payload.po_item_id)
        if not po_item:
            raise HTTPException(status_code=422, detail=f"PO item {item_payload.po_item_id} does not belong to this purchase order")
        if not po_item.store_item_id and item_payload.store_item_id:
            _link_line_on_grn(db, po, po_item, item_payload.store_item_id, user)
        if not po_item.store_item_id:
            raise HTTPException(
                status_code=409,
                detail=f"'{po_item.item_name}' has no item code yet (it was typed by hand on the requisition), so it can't go "
                       "into stock. On the GRN line pick its Item Master item, or use '+ New item code' to add it, then save.",
            )
        if item_payload.quality_check:
            # Quality check asked on the GRN (owner, 2026-12-03): the person who checks it is named here.
            inspector = db.get(User, item_payload.quality_inspector_id) if item_payload.quality_inspector_id else None
            if inspector is None or not inspector.is_active:
                raise HTTPException(status_code=422, detail=(
                    f"'{po_item.item_name}' is ticked for a quality check - pick the person who checks it (any department), "
                    "or untick the quality check."))
            if po_item.category == "asset":
                raise HTTPException(status_code=422, detail=(
                    f"'{po_item.item_name}' is an asset line - it is accepted or rejected on the GRN itself, not in a quality "
                    "inspection lot. Untick the quality check for it."))
        if po_item.category == "service":
            raise HTTPException(
                status_code=422,
                detail=f"'{po_item.item_name}' is a service line — a service is not received into stock on a GRN. "
                       f"Confirm it on a service entry under the PO's Service Entries (Procurement › Purchase Orders › {po_label(po)}).",
            )
        if item_payload.received_quantity <= 0:
            raise HTTPException(status_code=422, detail=f"Received quantity for '{po_item.item_name}' must be greater than zero")
        validate_grn_line_batches(db.get(StoreItem, po_item.store_item_id), item_payload.received_quantity, item_payload.batches)
        serials = validate_grn_line_extras(db, db.get(StoreItem, po_item.store_item_id), item_payload, payload.store_location_id)
        twice = serials_seen.setdefault(po_item.store_item_id, set()) & set(serials)
        if twice:
            raise HTTPException(status_code=422, detail=f"Serial number {', '.join(sorted(twice))} of '{po_item.item_name}' is on two lines of this GRN — each unit has its own serial.")
        serials_seen[po_item.store_item_id] |= set(serials)
        line_serials.append(serials)
        prior = already_received.get(po_item.id, 0) + in_this_grn.get(po_item.id, 0)
        in_this_grn[po_item.id] = in_this_grn.get(po_item.id, 0) + item_payload.received_quantity
        if prior + item_payload.received_quantity > po_item.quantity + 1e-9:
            remaining = max(0.0, po_item.quantity - prior)
            cap = po_item.quantity * (1 + extra_pct / 100.0)
            unit = f" {po_item.unit}" if po_item.unit else ""
            if not no_limit and prior + item_payload.received_quantity > cap + 1e-9:
                raise HTTPException(status_code=409, detail=(
                    f"'{po_item.item_name}': {item_payload.received_quantity:g}{unit} is more than this PO allows. {remaining:g}{unit} is "
                    f"still pending, and at most {extra_pct:g}% over the ordered {po_item.quantity:g}{unit} may be received "
                    f"(up to {max(0.0, cap - prior):g}{unit} now). Return the rest to the vendor, or ask Purchase to raise the PO "
                    "quantity first." if extra_pct > 0 else
                    f"'{po_item.item_name}': {item_payload.received_quantity:g}{unit} is more than the {remaining:g}{unit} still pending "
                    "on the PO, and receiving extra is switched off (Procurement settings › Goods receipt). Receive the pending "
                    "quantity and return the rest, or ask Purchase to raise the PO quantity first."))
            if not no_limit and not (item_payload.over_receipt_reason or "").strip():
                raise HTTPException(status_code=422, detail=(
                    f"'{po_item.item_name}': you are receiving {item_payload.received_quantity:g}{unit}, more than the "
                    f"{remaining:g}{unit} pending on the PO - write the reason for the extra quantity on that line."))
            over_lines.append(f"{po_item.item_name}: {item_payload.received_quantity:g}{unit} received, {remaining:g}{unit} was "
                              f"pending - reason: {(item_payload.over_receipt_reason or '').strip() or 'not given'}")

    # A Before-PO receipt that already put its goods into stock: up to its unsettled quantity of each item the
    # GRN only SETTLES it (no stock posted again, no new inspection lot); only the excess posts.
    bpo = receipt_for_po(db, po, lock=True)
    settle_by_idx = grn_settlement_plan(
        db, bpo,
        [(idx, po_items_by_id[p.po_item_id].store_item_id if po_items_by_id[p.po_item_id].category == "stock" else None, p.received_quantity)
         for idx, p in enumerate(payload.items)],
        payload.store_location_id)
    for idx in settle_by_idx:
        if payload.items[idx].batches or line_serials[idx]:
            name = po_items_by_id[payload.items[idx].po_item_id].item_name
            raise HTTPException(status_code=422, detail=(
                f"'{name}' came in on Before-PO receipt {bpo.receipt_number} without heat / batch or serial numbers, so this GRN can't "
                "add them for the same goods. Receive it without batches / serials, or ask the Store manager to correct the item."))

    grn = P2PGoodsReceipt(
        grn_number=generate_grn_number(db),
        purchase_order_id=po.id,
        store_location_id=payload.store_location_id,
        status="draft",
        received_date=payload.received_date or date.today(),
        received_by_id=user.id,
        remarks=payload.remarks,
        **grn_docs,
    )
    db.add(grn)
    db.flush()

    new_lines = []
    for item_payload in payload.items:
        po_item = po_items_by_id[item_payload.po_item_id]
        new_lines.append((item_payload, P2PGoodsReceiptItem(
            goods_receipt_id=grn.id,
            po_item_id=po_item.id,
            store_item_id=po_item.store_item_id,
            item_name=po_item.item_name,
            unit=po_item.unit,
            ordered_quantity=po_item.quantity,
            received_quantity=item_payload.received_quantity,
            over_receipt_reason=(item_payload.over_receipt_reason or "").strip() or None,
            invoice_quantity=item_payload.invoice_quantity,
            bin_id=item_payload.bin_id,
            serial_numbers=line_serials[len(new_lines)] or None,
            quality_status="pending",
        )))
        db.add(new_lines[-1][1])
    db.flush()
    # Batch-tracked items: one batch per vendor heat, with its mill TC number.
    for item_payload, line in new_lines:
        if item_payload.batches:
            create_grn_batches(db, grn=grn, line=line, item=db.get(StoreItem, line.store_item_id), vendor_id=po.vendor_id,
                               vendor_name=po.vendor_name, batches=item_payload.batches, user_id=user.id)
        # Serialised items (IQ01): one serial record per unit, in Quality stock.
        if line.serial_numbers:
            from app.modules.store.services.serials import receive_on_grn
            receive_on_grn(db, grn=grn, line=line, item=db.get(StoreItem, line.store_item_id), serials=line.serial_numbers,
                           vendor_name=po.vendor_name, user_id=user.id, warranty_until=item_payload.vendor_warranty_until)

    # Items flagged "Quality check on receipt" in the Item Master go to QUALITY
    # stock now and get an incoming inspection lot; Quality's usage decision
    # later writes the accepted/rejected split back onto the line
    # (apply_quality_decision below) — the lot is the single source of truth.
    # Every other stock item goes straight into FREE stock and counts as
    # accepted: the Item Master flag alone decides who needs a quality check.
    settle_by_line = {line.id: settle_by_idx[idx] for idx, (_p, line) in enumerate(new_lines) if idx in settle_by_idx}
    payload_by_line = {line.id: p for p, line in new_lines}
    # Valuation locks are taken in (item, store) order, like every multi-line posting.
    for line in sorted(db.query(P2PGoodsReceiptItem).filter(P2PGoodsReceiptItem.goods_receipt_id == grn.id).all(),
                       key=lambda l: ledger_sort_key(l.store_item_id, grn.store_location_id)):
        store_item = db.get(StoreItem, line.store_item_id)
        if po_items_by_id[line.po_item_id].category == "asset":
            # Asset (item category A): received and inspected on the GRN, but
            # capitalised by Finance — never store stock quantity or value.
            line.receipt_posting = "none"
            continue
        settled = settle_by_line.get(line.id, 0.0)
        if settled > 0:
            try:
                settle_line(db, grn, line, bpo, settled, user.id)
            except ValueError as e:
                db.rollback()
                raise HTTPException(status_code=409, detail=f"'{line.item_name}' can't be settled against Before-PO receipt {bpo.receipt_number}, so the GRN was not saved: {e}")
            if settled >= line.received_quantity - 1e-9:
                # All of it is in stock already (Free, or Quality under the receipt's own lot).
                settle_fully_received(line)
                continue
        asked = payload_by_line.get(line.id)
        wants_qc = asked.quality_check if asked is not None and asked.quality_check is not None             else needs_inspection_on_receipt(db, store_item, "incoming")
        inspector_id = asked.quality_inspector_id if asked is not None and wants_qc else None
        if wants_qc:
            line.receipt_posting = "lot"
            try:
                # Batch-tracked: one lot per heat, so each heat's TC and result stay with it.
                heats = line_batches(db, line.id) or [None]
                lots = [create_lot_for_grn_line(db, grn, line, store_item, po.vendor_name, user.id,
                                                unit_cost=_po_rate(po_items_by_id[line.po_item_id]),
                                                quantity=b.received_qty if b else (line.received_quantity - settled if settled else None),
                                                batch_number=b.batch_number if b else None,
                                                tc_reference=b.tc_number if b else None,
                                                assigned_to_id=inspector_id) for b in heats]
            except LotError as e:
                raise HTTPException(status_code=e.status, detail=str(e))
            line.quality_status = "in_quality"
            lot_note = ("Incoming inspection lot " if len(lots) == 1 else "Incoming inspection lots ") + ", ".join(l.lot_number for l in lots)
            line.remarks = f"{line.remarks}; {lot_note}" if settled and line.remarks else lot_note
        else:
            # No quality check for this item: straight into Free stock, line
            # accepted as received (grn_posting.py). Serial units go in stock too.
            try:
                receive_into_free(db, grn, line, user.id, settled=settled)
                if line.serial_numbers:
                    from app.modules.store.services.serials import inspect_grn_line
                    inspect_grn_line(db, grn=grn, line=line, item=store_item, rejected_serials=None, user_id=user.id)
            except ValueError as e:
                db.rollback()
                raise HTTPException(status_code=409, detail=f"'{line.item_name}' can't be received into stock, so the GRN was not saved: {e}")

    if over_lines and po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "grn_over_receipt", user,
                     summary=f"{user.name or user.email} received more than {po_phrase(po)} had pending on GRN '{grn.grn_number}': "
                             + "; ".join(over_lines) + ".")

    # Nothing left to decide (no asset line to accept/reject, no Quality lot):
    # the GRN is complete the moment it is saved — PO / PR receipt status
    # rolls up now and the requester hears that the goods are in stock.
    done_now = not any(i.quality_status in ("pending", "in_quality") for i in grn.items)
    if done_now:
        # Nobody inspected anything: inspected_by stays empty so the record
        # never claims a check that did not happen (the screen says
        # "completed on receipt — no quality check needed").
        grn.status = "completed"
        db.flush()
        _sync_po_and_pr_status(db, po, user.id)
        _notify_requester_grn_completed(db, po, grn)
        if po.p2p_request_id:
            direct = ", ".join(i.item_name for i in grn.items if i.receipt_posting == "free")
            _write_audit(db, po.p2p_request_id, "grn_completed_on_receipt", user,
                         summary=f"Goods receipt '{grn.grn_number}' completed on receipt by {user.name or user.email} — "
                                 f"no quality check needed for these items, taken straight into Free stock: {direct}.")

    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "grn_recorded", user,
                     summary=f"{user.name or user.email} recorded goods receipt '{grn.grn_number}' against {po_phrase(po)}.")
        # Short receipt: tell Purchase what the vendor still owes on this PO,
        # so they can follow up — the PO stays open for the balance.
        db.flush()
        received_now = _received_by_po_item(db, po.id)
        short_lines = [
            f"{i.item_name}: {_fmt_qty(i.quantity - received_now.get(i.id, 0))} {i.unit or ''}".strip()
            for i in po.items if i.category != "service" and i.quantity - received_now.get(i.id, 0) > 1e-9
        ]
        if short_lines:
            _write_audit(db, po.p2p_request_id, "grn_short_receipt", user,
                         summary=f"GRN '{grn.grn_number}' received less than ordered on {po_phrase(po)}. Pending from {po.vendor_name or 'vendor'}: " + "; ".join(short_lines) + ".")
        if po.created_by_id:
            pending_note = (f" Received less than ordered — still pending from {po.vendor_name or 'the vendor'}: " + "; ".join(short_lines) + ".") if short_lines else ""
            notify_user(
                db, user_id=po.created_by_id,
                title="Goods Receipt Recorded — Short Supply" if short_lines else "Goods Receipt Recorded",
                message=f"Goods receipt '{grn.grn_number}' was recorded against {po_phrase(po)} — "
                        + ("the goods are in Free stock." if done_now else "some lines wait for a quality check.") + pending_note,
                notification_type="p2p_grn_recorded", entity_type="p2p_goods_receipt", entity_id=grn.id,
            )

    # Store role event: asset lines waiting for the accept / reject decision on the GRN.
    waiting = [i.item_name for i in grn.items if i.quality_status == "pending"]
    if waiting:
        from app.core.notification_events import notify_event
        from app.modules.store.services.store_events import location_opener
        notify_event(
            db, None, "store", "grn_awaiting_inspection",
            title=f"GRN {grn.grn_number} waiting for a quality check",
            message=f"{user.name or user.email} received goods on GRN {grn.grn_number} ({po_phrase(po)}, {po.vendor_name or 'vendor'}): "
                    f"{', '.join(waiting[:5])}{' …' if len(waiting) > 5 else ''}. Record accepted / rejected for them in "
                    "Store › GRN & Quality check.",
            entity_type="p2p_goods_receipt", entity_id=grn.id, actor=user,
            can_open=location_opener(db, grn.store_location_id), skip_user_ids={po.created_by_id} - {None},
        )

    db.commit()
    db.refresh(grn)
    return _to_response(db, grn)


@router.post("/{grn_id}/inspect", response_model=P2PGoodsReceiptResponse)
async def inspect_goods_receipt(
    grn_id: int,
    payload: P2PGoodsReceiptInspectPayload,
    db: Session = Depends(get_db),
    # Recording the accept/reject inspection is the GRN's approval step —
    # no named approver: Store › GRN & Inspection › Quality inspection
    # decision › Approve decides it (inherits the tab's Approve).
    user: User = Depends(_grn_tab("view")),
):
    """Records the quality-inspection result per line (accepted/rejected
    split) and completes the GRN once every item has been inspected — which
    then rolls up into the PO's fulfilment status and the PR's receipt
    status (see _sync_po_and_pr_status).

    Who may inspect is decided by the Permission Matrix alone ('Approve' on
    Store › GRN & Inspection) — a store keeper given that action completes a
    non-QC receipt himself; items needing a Quality lot are decided in Quality."""
    ensure_feature_action(user, "store", "grn", "inspection", "approve")
    # Locked so a double-submitted inspection can't see 'draft' twice and
    # post the same receipt to stock twice.
    grn = _get_grn_or_404(db, grn_id, for_update=True, user=user)
    # Store keepers inspect only their own plant's receipts (same rule as
    # opening or creating a GRN) — inspecting posts the stock.
    scope = _grn_store_scope(db, user)
    if scope is not None:
        ensure_location_allowed(db, user, grn.store_location_id, allowed=scope)
    if grn.status == "completed":
        raise HTTPException(status_code=409, detail="This goods receipt has already been completed")
    if grn.status == "reversed":
        raise HTTPException(status_code=409, detail=f"GRN {grn.grn_number} was reversed, so it can't be inspected.")
    if not payload.items:
        raise HTTPException(status_code=422, detail="At least one item inspection result is required")

    items_by_id = {i.id: i for i in grn.items}
    inspected_now = []
    for entry in payload.items:
        item = items_by_id.get(entry.item_id)
        if not item:
            raise HTTPException(status_code=422, detail=f"Item {entry.item_id} does not belong to this goods receipt")
        if item.quality_status == "in_quality":
            raise HTTPException(status_code=409, detail=f"'{item.item_name}' is under Quality inspection ({item.remarks or 'inspection lot'}) — its accepted/rejected split comes from the lot's usage decision in Quality → Inspection Lots, not from the GRN.")
        if item.quality_status in _DECIDED_LINE_STATUSES:
            raise HTTPException(status_code=409, detail=f"'{item.item_name}' was already inspected on this GRN — it can't be inspected twice.")
        if entry.quality_status not in _DECIDED_LINE_STATUSES:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid quality_status '{entry.quality_status}' — must be one of {_DECIDED_LINE_STATUSES}",
            )
        if entry.accepted_quantity < 0 or entry.rejected_quantity < 0:
            raise HTTPException(status_code=422, detail=f"Accepted/rejected quantity for '{item.item_name}' cannot be negative")
        # Every received unit must end up accepted or rejected — otherwise the
        # gap disappears from both stock and the vendor's pending balance.
        if abs(entry.accepted_quantity + entry.rejected_quantity - item.received_quantity) > 1e-9:
            raise HTTPException(
                status_code=422,
                detail=f"Accepted ({entry.accepted_quantity:g}) + rejected ({entry.rejected_quantity:g}) for '{item.item_name}' must equal the {item.received_quantity:g} received — adjust the split.",
            )
        if entry.quality_status == "passed" and entry.rejected_quantity > 1e-9:
            raise HTTPException(status_code=422, detail=f"'{item.item_name}' is marked Passed but has {entry.rejected_quantity:g} rejected — choose Partial, or set rejected to 0.")
        if entry.quality_status == "failed" and entry.accepted_quantity > 1e-9:
            raise HTTPException(status_code=422, detail=f"'{item.item_name}' is marked Failed but has {entry.accepted_quantity:g} accepted — choose Partial, or set accepted to 0.")
        if entry.quality_status == "partial" and (entry.accepted_quantity <= 1e-9 or entry.rejected_quantity <= 1e-9):
            raise HTTPException(status_code=422, detail=f"'{item.item_name}' is marked Partial — it needs both an accepted and a rejected quantity. Otherwise choose Passed or Failed.")
        item.accepted_quantity = entry.accepted_quantity
        item.rejected_quantity = entry.rejected_quantity
        item.quality_status = entry.quality_status
        item.rejection_reason = entry.rejection_reason
        item.remarks = entry.remarks
        try:
            apply_line_inspection(db, item, entry.batches)
        except HTTPException:
            db.rollback()  # nothing of this inspection is kept
            raise
        if item.serial_numbers:
            from app.modules.store.services.serials import SerialError, inspect_grn_line
            try:
                inspect_grn_line(db, grn=grn, line=item, item=db.get(StoreItem, item.store_item_id),
                                 rejected_serials=entry.rejected_serials, user_id=user.id)
            except SerialError as e:
                db.rollback()
                raise HTTPException(status_code=422, detail=str(e))
        inspected_now.append(item)

    pending = [i.item_name for i in grn.items if i.quality_status == "pending"]
    if pending:
        raise HTTPException(status_code=422, detail="Every line item must be inspected before the goods receipt can be completed — still pending: " + ", ".join(pending))

    in_quality = [i for i in grn.items if i.quality_status == "in_quality"]
    if in_quality:
        # Lines with a Quality lot complete the GRN later, when their lot
        # gets its usage decision. Post the store-inspected lines now.
        stock_sync_notes = _post_grn_stock_or_409(db, grn, user.id, inspected_now)
        db.commit()
        db.refresh(grn)
        resp = _to_response(db, grn)
        resp.stock_sync_notes = stock_sync_notes + [
            f"'{i.item_name}' is in Quality stock under {i.remarks or 'an inspection lot'} — the GRN completes once Quality decides it."
            for i in in_quality]
        return resp

    grn.status = "completed"
    grn.inspected_by_id = user.id
    grn.inspected_at = datetime.now(timezone.utc)
    # SessionLocal runs with autoflush=False, and _sync_po_and_pr_status
    # re-queries completed GRNs from the DB — without this flush the GRN
    # completed just above is invisible to that rollup, so the PO/PR status
    # would always lag one GRN behind and the PR could never reach
    # 'received' (blocking /close).
    db.flush()

    po = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id == grn.purchase_order_id).first()
    _sync_po_and_pr_status(db, po, user.id)
    _notify_requester_grn_completed(db, po, grn)
    _tell_accounts_grn_invoice(db, grn, None, uploaded_now=False)
    stock_sync_notes = _post_grn_stock_or_409(db, grn, user.id, inspected_now)

    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "grn_inspected", user,
                     summary=f"{user.name or user.email} completed quality inspection for goods receipt '{grn.grn_number}'.")

    # Store role event: inspection done (accepted → Free stock, rejected → Blocked).
    from app.core.notification_events import notify_event
    from app.modules.store.services.store_events import location_opener
    rejected = [i for i in grn.items if (i.rejected_quantity or 0) > 0]
    notify_event(
        db, None, "store", "grn_inspected",
        title=f"GRN {grn.grn_number} inspected" + (f" — {len(rejected)} line(s) rejected" if rejected else " — all accepted"),
        message=f"{user.name or user.email} completed the inspection of GRN {grn.grn_number} ({po_phrase(po) if po else 'no PO'}). "
                + ("Rejected: " + "; ".join(f"{i.rejected_quantity:g} {i.unit or ''} {i.item_name}".replace("  ", " ") for i in rejected[:5])
                   + " — in Blocked stock until it goes back to the vendor (Return to Vendor)." if rejected
                   else "Everything accepted is now in Free stock."),
        entity_type="p2p_goods_receipt", entity_id=grn.id, actor=user,
        can_open=location_opener(db, grn.store_location_id),
    )

    db.commit()
    db.refresh(grn)
    resp = _to_response(db, grn)
    resp.stock_sync_notes = stock_sync_notes
    return resp


def apply_quality_decision(db: Session, *, grn_item_id: int, accepted: float, rejected: float, user_id: int, reason: str) -> None:
    """Hook called by Quality (services/lots.decide) when an incoming
    inspection lot raised from this GRN line gets its usage decision: writes
    the accepted/rejected split onto the line (stock was already moved
    QUALITY->FREE/BLOCKED by the lot) and completes the GRN — rolling up the
    PO / PR receipt status — once no line is waiting any more. Flushes only;
    the caller commits."""
    line = db.query(P2PGoodsReceiptItem).filter(P2PGoodsReceiptItem.id == grn_item_id).first()
    if not line:
        return
    # A batch-tracked line has one lot per heat: the line is decided once
    # every lot is, with the lots' accepted / rejected added up.
    from app.modules.quality.models.inspection_lot import QualityInspectionLot
    lots = db.query(QualityInspectionLot).filter(QualityInspectionLot.grn_item_id == grn_item_id,
                                                 QualityInspectionLot.status != "cancelled").all()
    if len(lots) > 1:
        if any(lt.decision is None for lt in lots):
            return
        accepted = sum(lt.accepted_qty or 0 for lt in lots)
        rejected = sum(lt.rejected_qty or 0 for lt in lots)
        heats = {b.batch_number: b for b in line_batches(db, grn_item_id)}
        for lt in lots:
            if lt.batch_number in heats:
                heats[lt.batch_number].accepted_qty = lt.accepted_qty or 0
    # Part of the line a Before-PO receipt already put into stock was settled, not inspected here: it counts as accepted.
    accepted += line.pre_po_qty or 0.0
    line.accepted_quantity = accepted
    line.rejected_quantity = rejected
    line.quality_status = "passed" if rejected <= 1e-9 else "failed" if accepted <= 1e-9 else "partial"
    line.rejection_reason = reason if rejected > 1e-9 else None
    line.remarks = reason
    if line.serial_numbers:
        from app.modules.store.services.serials import lot_decided
        lot_decided(db, line=line, accepted=accepted, rejected=rejected, user_id=user_id, reason=reason)
    db.flush()
    grn = _get_grn_or_404(db, line.goods_receipt_id)
    if grn.status == "completed" or any(i.quality_status in ("pending", "in_quality") for i in grn.items):
        return
    grn.status = "completed"
    grn.inspected_by_id = user_id
    grn.inspected_at = datetime.now(timezone.utc)
    db.flush()
    po = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id == grn.purchase_order_id).first()
    _sync_po_and_pr_status(db, po, user_id)
    _notify_requester_grn_completed(db, po, grn)
    _tell_accounts_grn_invoice(db, grn, None, uploaded_now=False)
    if po.p2p_request_id:
        db.add(AuditLog(entity_type="p2p_request", entity_id=po.p2p_request_id, action="grn_inspected", performed_by_id=user_id,
                        summary=f"Goods receipt '{grn.grn_number}' completed by Quality inspection lot decisions."))


@router.put("/{grn_id}", response_model=P2PGoodsReceiptResponse)
async def edit_goods_receipt(
    grn_id: int,
    payload: P2PGoodsReceiptEditPayload,
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("view")),
):
    """Edit a GRN - also a completed one (owner, 2026-12-10). Role & Permissions decide who: Store > GRN & Quality check > 'Edit a
    GRN' > Edit (inherits the tab's Edit until customised). See p2p/grn_edit.py for what changes and how stock follows."""
    from app.modules.p2p import grn_edit
    ensure_feature_action(user, "store", "grn", "edit_grn", "edit")
    # Lock order as everywhere: the GRN, then its PO.
    grn = _get_grn_or_404(db, grn_id, for_update=True, user=user)
    scope = _grn_store_scope(db, user)
    if scope is not None:
        ensure_location_allowed(db, user, grn.store_location_id, allowed=scope)
    po = db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items)).filter(
        P2PPurchaseOrder.id == grn.purchase_order_id).with_for_update().first()
    changes = grn_edit.apply_edit(db, grn, po, payload, user)
    if not changes:
        db.rollback()
        raise HTTPException(status_code=422, detail="Nothing was changed - edit a field first, or Cancel.")
    db.flush()
    if grn.status == "completed":
        _sync_po_and_pr_status(db, po, user.id)
    reason = payload.reason.strip()
    summary = f"{user.name or user.email} edited GRN '{grn.grn_number}': " + "; ".join(changes) + f". Reason: {reason}"
    db.add(AuditLog(entity_type="p2p_goods_receipt", entity_id=grn.id, action="grn_edited", performed_by_id=user.id, summary=summary[:4000]))
    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "grn_edited", user, summary=summary[:4000])
    db.commit()
    db.refresh(grn)
    return _to_response(db, grn)


@router.post("/{grn_id}/reverse", response_model=P2PGoodsReceiptResponse)
async def reverse_goods_receipt(
    grn_id: int,
    payload: P2PGoodsReceiptReversePayload,
    db: Session = Depends(get_db),
    user: User = Depends(_grn_tab("view")),
):
    """Cancels a wrongly entered GRN as a whole (SAP movement 102): the
    accepted stock is taken back out at the same PO rate it came in at, and
    the GRN stops counting as received on the PO / PR. Allowed only while the
    receipt is untouched downstream — not invoiced, nothing returned, not in a
    Quality lot. Goods that were genuinely received but must go back use
    Return to Vendor instead."""
    ensure_feature_action(user, "store", "grn", "reverse", "approve")
    from app.modules.accounts.models.vendor_invoice import VendorInvoice
    from app.modules.quality.models.inspection_lot import QualityInspectionLot

    reason = (payload.reason or "").strip()
    if not reason:
        raise HTTPException(status_code=422, detail="Say why this GRN is being reversed (e.g. 'entered against the wrong PO') — it is kept on the GRN and the PO history.")
    grn = _get_grn_or_404(db, grn_id, for_update=True, user=user)
    if grn.status == "reversed":
        raise HTTPException(status_code=409, detail=f"GRN {grn.grn_number} is already reversed.")
    # Lock order (same as recording a GRN): the GRN, then its PO, then the Before-PO receipt - all before any stock posting.
    po = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id == grn.purchase_order_id).with_for_update().first()
    bpo = receipt_for_po(db, po, lock=True)

    line_ids = [i.id for i in grn.items]
    lot_numbers = [n for (n,) in db.query(QualityInspectionLot.lot_number).filter(QualityInspectionLot.grn_item_id.in_(line_ids or [-1])).all()]
    if lot_numbers:
        raise HTTPException(status_code=409, detail=f"GRN {grn.grn_number} went through Quality inspection ({', '.join(lot_numbers)}), so it can't be reversed. "
                                                    "Rejected material is sent back through its NCR; accepted material through Return to Vendor.")
    returned = [i.item_name for i in grn.items if (i.returned_quantity or 0) > 0 or (i.rejected_returned_quantity or 0) > 0]
    if returned:
        raise HTTPException(status_code=409, detail=f"Goods from GRN {grn.grn_number} were already returned to the vendor ({', '.join(returned)}), so it can't be reversed as a whole.")

    # Not if the vendor's invoice already covers these goods: invoiced quantity
    # on the PO must still be covered by what stays received after reversal.
    invoiced_qty = sum(q or 0 for (q,) in db.query(VendorInvoice.qty_invoice).filter(
        VendorInvoice.purchase_order_id == po.id, VendorInvoice.status != "cancelled").all())
    if invoiced_qty > 0 and grn.status == "completed":
        others = db.query(P2PGoodsReceipt).filter(P2PGoodsReceipt.purchase_order_id == po.id, P2PGoodsReceipt.status == "completed",
                                                  P2PGoodsReceipt.id != grn.id).options(selectinload(P2PGoodsReceipt.items)).all()
        remaining = sum(net_accepted(it) for g in others for it in g.items)
        if invoiced_qty > remaining + 1e-9:
            raise HTTPException(status_code=409, detail=(
                f"The vendor's invoice on {po_phrase(po)} already covers these goods ({invoiced_qty:g} invoiced; only {remaining:g} would stay received). "
                "Reversing would leave goods paid for but not received. Use Return to Vendor instead — it raises the debit note for Finance."))

    # Take the accepted stock back out, at the PO rate it was received at.
    if grn.store_location_id:
        # The part settled by a Before-PO receipt (pre_po_qty) was never posted by this GRN, so it is not taken out:
        # it stays in stock under that receipt.
        posted = [i for i in grn.items if i.quality_status in _DECIDED_LINE_STATUSES and (i.accepted_quantity or 0) - (i.pre_po_qty or 0) > 1e-9
                  and i.store_item_id and i.receipt_posting != "none"]
        for it in sorted(posted, key=lambda l: ledger_sort_key(l.store_item_id, grn.store_location_id)):
            rate = _po_rate(it.po_item)
            try:
                for batch_no, part in grn_line_splits(db, it, it.accepted_quantity - (it.pre_po_qty or 0)):
                    from app.modules.store.services.bins import bin_if_covered
                    post_stock_transaction(
                        db, item_id=it.store_item_id, location_id=grn.store_location_id, transaction_type="return_out",
                        bin_id=bin_if_covered(db, it.store_item_id, grn.store_location_id, it.bin_id, part),
                        quantity=part, batch_number=batch_no, reference_type="grn_reversal", reference_number=grn.grn_number,
                        transaction_date=date.today(), remarks=f"GRN {grn.grn_number} reversed — {reason}",
                        created_by_id=user.id, vendor_name=po.vendor_name, unit_cost=rate, cost_source="po_rate" if rate else None,
                    )
            except ValueError as e:
                db.rollback()
                raise HTTPException(status_code=409, detail=(
                    f"Can't take '{it.item_name}' ({it.accepted_quantity:g} {it.unit or ''}) back out of stock: {e} "
                    "Some of it has probably been issued already — get it returned to store first, or use Return to Vendor for what is left."))
        # Lines received into Quality stock: what is still in Quality (not
        # inspected) or Blocked (rejected, not yet returned) comes out too.
        for it in sorted((i for i in grn.items if i.receipt_posting == "quality" and i.store_item_id),
                         key=lambda l: ledger_sort_key(l.store_item_id, grn.store_location_id)):
            try:
                reverse_quality_line(db, grn, it, user.id, date.today(), reason)
            except ValueError as e:
                db.rollback()
                raise HTTPException(status_code=409, detail=f"Can't take '{it.item_name}' back out of Quality / Blocked stock: {e}")

    # Serialised units still in the store are cancelled with the GRN; an
    # issued unit blocks the reversal (it would leave the machine untraced).
    from app.modules.store.services.serials import line_units, reverse_grn_line
    gone = [u.serial_no for it in grn.items if it.serial_numbers for u in line_units(db, it.id, ("issued", "in_transit"))]
    if gone:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"Serial number(s) {', '.join(gone)} from GRN {grn.grn_number} are already issued / in transit — "
                                                    "get them returned to store first, or use Return to Vendor for what is left.")
    for it in grn.items:
        if it.serial_numbers:
            reverse_grn_line(db, grn=grn, line=it, user_id=user.id, reason=reason)
    # Goods a Before-PO receipt had put into stock stay there; the receipt's settled quantity is given back.
    try:
        release_settlement(db, grn, bpo, list(grn.items), user.id)
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"GRN {grn.grn_number} can't be reversed: {e}")
    grn.status = "reversed"
    grn.reversed_by_id = user.id
    grn.reversed_at = datetime.now(timezone.utc)
    grn.reversal_reason = reason
    db.flush()
    _sync_po_and_pr_status(db, po, user.id)
    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "grn_reversed", user,
                     summary=f"{user.name or user.email} reversed goods receipt '{grn.grn_number}' against {po_phrase(po)}. Reason: {reason}")
    db.commit()
    db.refresh(grn)
    return _to_response(db, grn)
