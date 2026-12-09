"""Accounts makes the PO - Procurement > Purchase Orders (owner, 2026-11-26; merged into Purchase Orders 2026-11-27).
Service of p2p/routes/po_desk.py (URL /p2p/po-desk is internal and unchanged).

A buyer sends each awarded vendor to Accounts (p2p/rfq_handoff.py). The people who make the PO (Create on Purchase Orders) see them
as ONE shared queue (people who make the PO read every entry; anyone else only the entries of requisitions inside their data scope),
make the PO in Tally and upload it (the existing Upload PO build, vendor fixed to the hand-off's quote). The uploaded PO WAITS for its
buyer (owner, 2026-12-02): the buyer adds the two terms pages and saves, and that sends it through the normal PO approval. An
approver who finds the Tally PO itself wrong returns it to Accounts (PO mistake) to upload a corrected one. When it is approved
Since 2026-12-09 a PO Accounts uploaded (store_release_required) goes to the store with its final approval (release_on_approval); the old Move to GRN endpoint is kept only as a fallback. **Close PO** short-closes a PO: the quantity never received is written off (item.closed_short_qty) and the PO
becomes fulfilled; the requisition line is not reopened.
Permissions (Procurement > Purchase Orders): view = the queue, create = papers check + Upload PO, edit = Move to GRN + Close PO.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.modules.p2p.po_ref import po_phrase, tally_no
from app.core.data_scope import ensure_in_scope
from app.modules.accounts.models.vendor import Vendor
from app.modules.accounts.models.vendor_document import VENDOR_DOC_TYPES
from app.modules.accounts.services.po_match import received_by_po_item
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.organization.services import approval_engine as engine
from app.modules.p2p import po_split, rfq_handoff
from app.modules.p2p.access import is_po_maker
from app.modules.p2p.approvals import PO_ENTITY, pending_approvers
from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.po_amendment import P2PPOAmendment
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.models.rfq_reopen_request import RFQReopenRequest
from app.modules.p2p.models.service_entry import P2PServiceEntry
from app.modules.p2p.models.vendor_quotation import VendorQuotation, VendorQuotationItem
from app.modules.p2p.quotation_compare import awarded_qty_of
from app.modules.p2p.schemas.purchase_order import P2PPurchaseOrderResponse
from app.utils.notifications import notify_user

_EPS = 1e-6
SORTS = ("rfq", "sent", "vendor")
MIN_CLOSE_REASON = 10


# ── Queue ────────────────────────────────────────────────────────────────────

def _awarded_totals(db: Session, vq_ids: list[int]) -> dict[int, tuple[int, float]]:
    """quote id -> (awarded line count, awarded value incl. GST) in one query."""
    out: dict[int, tuple[int, float]] = {}
    if not vq_ids:
        return out
    for qi in db.query(VendorQuotationItem).filter(VendorQuotationItem.vendor_quotation_id.in_(vq_ids)).all():
        qty = awarded_qty_of(qi)
        if qty <= _EPS:
            continue
        n, value = out.get(qi.vendor_quotation_id, (0, 0.0))
        net = (qi.unit_price or 0) * (1 - (qi.discount_pct or 0) / 100)
        out[qi.vendor_quotation_id] = (n + 1, value + qty * net * (1 + (qi.gst_rate or 0) / 100))
    return out


def queue(db: Session, *, state: str | None, search: str | None, vendor_id: int | None, buyer_id: int | None,
          sort: str, desc: bool, skip: int, limit: int, pr_scope=None) -> dict:
    """{rows, total, counts}. Live hand-offs of every RFQ the viewer may read (`pr_scope` = the viewer's requisition scope filter from
    p2p/access.py pr_scope_expr, None = no restriction; for the people who make the PO it covers every hand-off). The state is derived
    from the vendor's live POs, so the filtered set is built first, counted, then narrowed by `state` and paged. Default order: RFQ
    number ascending."""
    q = (db.query(RFQVendorHandoff, RFQ, P2PRequest)
         .join(RFQ, RFQ.id == RFQVendorHandoff.rfq_id).join(P2PRequest, P2PRequest.id == RFQ.p2p_request_id)
         .filter(RFQVendorHandoff.withdrawn_at.is_(None)))
    if pr_scope is not None:
        q = q.filter(pr_scope)
    if vendor_id:
        q = q.filter(RFQVendorHandoff.vendor_id == vendor_id)
    if buyer_id:
        q = q.filter(RFQ.buyer_id == buyer_id)
    if search and search.strip():
        from app.core.like import like_escape
        like = f"%{like_escape(search.strip())}%"
        # The PO's own number counts too: the Tally PO number (what people quote) as well as the portal number.
        po_match = (db.query(P2PPurchaseOrder.id)
                    .filter(P2PPurchaseOrder.rfq_id == RFQVendorHandoff.rfq_id,
                            P2PPurchaseOrder.vendor_quotation_id == RFQVendorHandoff.vendor_quotation_id,
                            P2PPurchaseOrder.status != "cancelled",
                            or_(P2PPurchaseOrder.po_number.ilike(like, escape="\\"),
                                P2PPurchaseOrder.external_ref.ilike(like, escape="\\")))
                    .exists())
        q = q.filter(or_(RFQ.rfq_number.ilike(like, escape="\\"), RFQVendorHandoff.vendor_name.ilike(like, escape="\\"),
                         P2PRequest.p2p_number.ilike(like, escape="\\"), po_match))
    found = q.all()
    handoffs = [h for h, _r, _p in found]
    states = rfq_handoff.states_for(db, handoffs)
    pending_reopen_ids = {r.id for r in db.query(RFQReopenRequest.id).filter(
        RFQReopenRequest.status == "pending", RFQReopenRequest.id.in_([h.reopen_request_id for h in handoffs if h.reopen_request_id] or [-1])).all()}
    counts = {k: 0 for k in ("awaiting_po", "reupload", "draft", "buyer_terms", "in_approval", "approved", "released", "closed", "reopen_pending")}
    for h in handoffs:
        counts[states[h.id][0]] += 1
        if h.reopen_request_id in pending_reopen_ids:
            counts["reopen_pending"] += 1
    if state:
        if state not in counts:
            raise HTTPException(status_code=422, detail=f"Unknown state '{state}' - use one of: {', '.join(counts)}.")
        found = [row for row in found if (row[0].reopen_request_id in pending_reopen_ids if state == "reopen_pending"
                                          else states[row[0].id][0] == state)]
    keys = {"rfq": lambda r: (r[1].rfq_number, r[0].id), "sent": lambda r: (r[0].sent_at, r[0].id),
            "vendor": lambda r: ((r[0].vendor_name or "").lower(), r[1].rfq_number)}
    found.sort(key=keys[sort if sort in SORTS else "rfq"], reverse=desc)
    total = len(found)
    page = found[skip:skip + limit]
    user_ids = {h.sent_by_id for h, _r, _p in page} | {r.buyer_id for _h, r, _p in page} | {h.papers_checked_by_id for h, _r, _p in page}
    names = {u.id: (u.name or u.email) for u in db.query(User).filter(User.id.in_([i for i in user_ids if i])).all()} if user_ids else {}
    totals = _awarded_totals(db, [h.vendor_quotation_id for h, _r, _p in page])
    rows = []
    for h, r, p in page:
        state_, pos = states[h.id]
        n, value = totals.get(h.vendor_quotation_id, (0, 0.0))
        rows.append({
            "handoff_id": h.id, "rfq_id": r.id, "rfq_number": r.rfq_number, "p2p_request_id": p.id, "p2p_number": p.p2p_number,
            "project_label": p.project_label, "buyer_id": r.buyer_id, "buyer_name": names.get(r.buyer_id), "vendor_id": h.vendor_id,
            "vendor_name": h.vendor_name, "is_new_vendor": bool(h.is_new_vendor), "sent_at": h.sent_at,
            "sent_by_name": names.get(h.sent_by_id), "line_count": n, "awarded_value": round(value, 2), "state": state_,
            "state_label": rfq_handoff.STATE_LABELS.get(state_, state_), "po_ids": [po.id for po in pos],
            "po_numbers": [po.po_number for po in pos], "tally_po_numbers": [tally_no(po) for po in pos], "reopen_pending": h.reopen_request_id in pending_reopen_ids,
            "papers_checked": h.papers_checked_at is not None, "papers_checked_at": h.papers_checked_at,
            "papers_checked_by_name": names.get(h.papers_checked_by_id),
        })
    return {"rows": rows, "total": total, "counts": counts}


# ── Detail ───────────────────────────────────────────────────────────────────

def get_handoff_or_404(db: Session, handoff_id: int) -> RFQVendorHandoff:
    h = db.get(RFQVendorHandoff, handoff_id)
    if h is None:
        raise HTTPException(status_code=404, detail=(
            "That Accounts entry doesn't exist (the link may be old) - open Procurement > Purchase Orders and pick the vendor from the list."))
    return h


def po_out(db: Session, po: P2PPurchaseOrder, pr: P2PRequest | None = None) -> dict:
    """A PO for the Accounts entry: the PO response plus, per line, the quantity received so far and the approval where it stands."""
    resp = P2PPurchaseOrderResponse.model_validate(po)
    if pr is None and po.p2p_request_id:
        pr = db.get(P2PRequest, po.p2p_request_id)
    resp.p2p_request_number = pr.p2p_number if pr is not None else None
    resp.created_by_name = rfq_handoff.user_label(db, po.created_by_id)
    resp.document_uploaded_by_name = rfq_handoff.user_label(db, po.document_uploaded_by_id)
    data = resp.model_dump(mode="json")
    received = received_by_po_item(db, po)
    for item in data["items"]:
        item["received_qty"] = round(received.get(item["id"], 0.0), 6)
    req = engine.latest_request(db, PO_ENTITY, po.id)
    waiting = pending_approvers(db, req)
    data["approval"] = ({"status": req.status, "stage": waiting[0][1] if waiting else None,
                         "waiting_on": [u.name or u.email for u, _s in waiting]} if req is not None else None)
    return data


def detail(db: Session, h: RFQVendorHandoff) -> dict:
    """The whole Accounts entry in one answer: RFQ terms, requisition, vendor, awarded lines, shared files, POs and any reopen request."""
    rfq = db.get(RFQ, h.rfq_id)
    pr = db.get(P2PRequest, rfq.p2p_request_id)
    vq = db.get(VendorQuotation, h.vendor_quotation_id)
    vendor = db.get(Vendor, h.vendor_id) if h.vendor_id else None
    state, pos = rfq_handoff.states_for(db, [h])[h.id]
    reopen = db.get(RFQReopenRequest, h.reopen_request_id) if h.reopen_request_id else None
    reopen_out = None
    if reopen is not None:
        from app.modules.p2p.rfq_reopen import request_out
        reopen_out = request_out(db, reopen)
    return {
        "id": h.id, "state": state, "state_label": rfq_handoff.STATE_LABELS.get(state, state), "sent_at": h.sent_at,
        "sent_by_name": rfq_handoff.user_label(db, h.sent_by_id), "note": h.note, "is_new_vendor": bool(h.is_new_vendor),
        "delivery_days": h.delivery_days, "papers_required": rfq_handoff.NEW_VENDOR_PAPERS_REQUIRED,
        "mail_status": h.mail_status, "mail_error": h.mail_error, "withdrawn_at": h.withdrawn_at, "withdrawn_reason": h.withdrawn_reason,
        "papers_checked": h.papers_checked_at is not None, "papers_checked_at": h.papers_checked_at,
        "papers_checked_by_id": h.papers_checked_by_id, "papers_checked_by_name": rfq_handoff.user_label(db, h.papers_checked_by_id),
        "papers_check_note": h.papers_check_note,
        "rfq": {"id": rfq.id, "number": rfq.rfq_number, "payment_terms": (vq.payment_terms if vq is not None and vq.payment_terms else None) or rfq.payment_terms,
                "delivery_lead_time": (vq.delivery_time if vq is not None and vq.delivery_time else None) or rfq.delivery_lead_time,
                "late_delivery_clause": rfq.late_delivery_clause, "buyer_id": rfq.buyer_id,
                "buyer_name": rfq_handoff.user_label(db, rfq.buyer_id)},
        "pr": {"id": pr.id, "number": pr.p2p_number, "purpose": pr.purpose, "project_label": pr.project_label,
               "requester_name": rfq_handoff.user_label(db, pr.requested_by_id)},
        "vendor": {"id": h.vendor_id, "name": h.vendor_name, "gstin": vendor.gstin if vendor else None,
                   "status": vendor.status if vendor else None, "is_new": bool(h.is_new_vendor)},
        "vendor_quotation_id": h.vendor_quotation_id,
        "lines": rfq_handoff.awarded_lines(db, rfq, vq) if vq is not None else [],
        "documents": [{"id": d.id, "vendor_document_id": d.vendor_document_id, "doc_type": d.doc_type,
                       "doc_type_label": VENDOR_DOC_TYPES.get(d.doc_type, d.doc_type), "file_name": d.file_name, "file_size": d.file_size}
                      for d in h.shared_documents],
        "purchase_orders": [po_out(db, po, pr) for po in pos],
        "reopen_request": reopen_out,
    }


# ── Upload gate ──────────────────────────────────────────────────────────────

def ensure_can_upload(db: Session, handoff_id: int, rfq: RFQ, user: User) -> RFQVendorHandoff:
    """409 with the reason when this Accounts entry can't take a PO now: taken back, or a request to take it back is waiting.
    Who may upload is the Role & Permissions tick alone (Create on Purchase Orders). Re-read from the database, so it can be run
    again under the lock."""
    h = db.query(RFQVendorHandoff).filter(RFQVendorHandoff.id == handoff_id).populate_existing().first()
    if h is None:
        raise HTTPException(status_code=404, detail="That Accounts entry no longer exists - reload Procurement > Purchase Orders.")
    if h.withdrawn_at is not None:
        raise HTTPException(status_code=409, detail=(
            f"{h.vendor_name} was taken back from Accounts ({h.withdrawn_reason or 'reopened'}), so no PO can be uploaded for it. "
            "If the purchaser sends the vendor to Accounts again it comes back to the queue."))
    if h.reopen_request_id is not None:
        req = db.get(RFQReopenRequest, h.reopen_request_id)
        if req is not None and req.status == "pending":
            raise rfq_handoff.reopen_pending_error(db, req, h.vendor_name)
    if rfq_handoff.NEW_VENDOR_PAPERS_REQUIRED and h.is_new_vendor and h.papers_checked_at is None:
        raise HTTPException(status_code=409, detail=(
            f"{h.vendor_name} is a new vendor. Check the vendor's GST certificate and bank proof against the vendor master, then click "
            "'Papers checked' - the PO can be uploaded after that."))
    return h


def mark_papers_checked(db: Session, handoff_id: int, user: User, note: str | None) -> RFQVendorHandoff:
    """KYC of a NEW vendor: an Accounts user (not the person who chose the vendor) confirms they checked its papers. Flushes."""
    h = db.query(RFQVendorHandoff).filter(RFQVendorHandoff.id == handoff_id).populate_existing().first()
    if h is None:
        raise HTTPException(status_code=404, detail="That Accounts entry no longer exists - reload Procurement > Purchase Orders.")
    rfq = db.get(RFQ, h.rfq_id)
    if h.withdrawn_at is not None:
        raise HTTPException(status_code=409, detail=f"{h.vendor_name} was taken back from Accounts, so there is nothing to check.")
    if not h.is_new_vendor:
        raise HTTPException(status_code=409, detail=f"{h.vendor_name} already has approved POs, so its papers need no check.")
    if h.papers_checked_at is not None:
        who = rfq_handoff.user_label(db, h.papers_checked_by_id) or "an Accounts user"
        raise HTTPException(status_code=409, detail=f"The papers of {h.vendor_name} were already checked by {who} on {h.papers_checked_at:%d-%m-%Y}.")
    h.papers_checked_by_id, h.papers_checked_at = user.id, datetime.now(timezone.utc)
    h.papers_check_note = (note or "").strip() or None
    rfq_handoff.audit(db, rfq, "vendor_papers_checked", user,
                      f"{user.name or user.email} checked the papers of new vendor {h.vendor_name} (RFQ {rfq.rfq_number})"
                      + (f": {h.papers_check_note}" if h.papers_check_note else "."))
    db.flush()
    return h


def ensure_no_reopen_pending(db: Session, po: P2PPurchaseOrder) -> None:
    """409 while a request to take the PO's vendor back is waiting (move / close wait for its decision)."""
    if not po.rfq_id or not po.vendor_quotation_id:
        return
    h = rfq_handoff.live_handoff(db, po.rfq_id, po.vendor_quotation_id)
    if h is not None and h.reopen_request_id is not None:
        req = db.get(RFQReopenRequest, h.reopen_request_id)
        if req is not None and req.status == "pending":
            raise rfq_handoff.reopen_pending_error(db, req, h.vendor_name)


# ── Move to GRN, Close PO ────────────────────────────────────────────────────

def _po_for_action(db: Session, po_id: int, user: User, pr_lock: bool = True, skip_scope: bool = False) -> tuple[P2PPurchaseOrder, P2PRequest]:
    """The PO and its requisition (locked, re-read). A PO Accounts uploaded is shared work of the people who make the PO (Create on
    Purchase Orders): only they skip the data scope for it. Everyone else (e.g. Edit without Create) must have the PO inside their own
    data scope, like any other PO (deny by default, no IDOR)."""
    po = db.get(P2PPurchaseOrder, po_id)
    if po is None or not po.p2p_request_id:
        raise HTTPException(status_code=404, detail="That PO doesn't exist - reload Procurement > Purchase Orders and pick it again.")
    if not skip_scope and not (po.store_release_required and is_po_maker(user)):
        ensure_in_scope(db, user, po)
    pr = po_split.lock_pr(db, po.p2p_request_id) if pr_lock else db.get(P2PRequest, po.p2p_request_id)
    if pr_lock:
        # Lock order: requisition first, then the PO (as the GRN does), and read the PO fresh before any check on its balance.
        po = (db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id == po_id).populate_existing().with_for_update().one())
        db.expire(po, ["items"])
    else:
        db.refresh(po)
    return po, pr


def _approval_waiting_text(db: Session, po: P2PPurchaseOrder) -> str:
    req = engine.latest_request(db, PO_ENTITY, po.id)
    waiting = pending_approvers(db, req)
    if po.status == "draft":
        if getattr(po, "waiting_on", None) == "accounts_reupload":
            return "it was returned as a PO mistake - upload a corrected Tally PO first"
        if getattr(po, "waiting_on", None) == "buyer_terms":
            return "it is waiting for the purchaser to add the terms pages and send it for approval"
        return "it is still a draft - send it for approval first"
    if waiting:
        return f"stage '{waiting[0][1]}', waiting on {', '.join(u.name or u.email for u, _s in waiting)}"
    return "its approval has not finished"


def _handoff_senders(rfq: RFQ, po: P2PPurchaseOrder) -> set[int]:
    return {h.sent_by_id for h in rfq.handoffs if h.vendor_quotation_id == po.vendor_quotation_id and h.withdrawn_at is None and h.sent_by_id}


def tell_buyer_po_uploaded(db: Session, rfq: RFQ, pr: P2PRequest, po: P2PPurchaseOrder, user: User) -> None:
    """Owner, 2026-12-02: when Accounts uploads the Tally PO it WAITS for the buyer - the buyer is asked to add the terms pages and
    send it for approval (bell + email + Teams by default; channels from Role > Notifications). The buyer is the RFQ's buyer, else
    whoever sent the vendor to Accounts (po_terms.po_buyer_id); whoever else sent the vendor is told who will do it. With no buyer
    at all the Purchase head is told instead (type p2p_po_terms_waiting_head). Never the uploader. Call before the commit."""
    from app.modules.p2p import po_terms

    who = user.name or user.email
    value = f", value {po.total_value:,.2f}" if po.total_value else ""
    base = f"{who} (Accounts) uploaded {po_phrase(po)} for {po.vendor_name or 'the vendor'}{value} on RFQ {rfq.rfq_number} ({pr.p2p_number})."
    buyer_id = po_terms.po_buyer_id(db, po)
    if buyer_id is not None:
        if buyer_id != user.id:
            notify_user(db, buyer_id, title=f"{po_phrase(po)} uploaded - add the terms pages and send it for approval",
                        message=(f"{base} It waits for you: open the PO, click 'Add terms pages', check the two terms pages and Save - "
                                 "it then goes for approval."),
                        notification_type="p2p_po_desk_uploaded", entity_type=PO_ENTITY, entity_id=po.id)
        buyer_name = rfq_handoff.user_label(db, buyer_id) or "the purchaser"
        for uid in _handoff_senders(rfq, po) - {None, user.id, buyer_id}:
            notify_user(db, uid, title=f"{po_phrase(po)} uploaded - the purchaser adds the terms pages",
                        message=f"{base} {buyer_name} adds the terms pages and sends it for approval.",
                        notification_type="p2p_po_desk_uploaded", entity_type=PO_ENTITY, entity_id=po.id)
        return
    for head in po_terms.purchase_head_users(db):
        if head.id == user.id:
            continue
        notify_user(db, head.id, title=f"{po_phrase(po)} needs its terms pages - no purchaser on the RFQ",
                    message=(f"{base} RFQ {rfq.rfq_number} has no purchaser on record, so nobody was asked to add the terms pages. "
                             "Open the PO, click 'Add terms pages' and Save to send it for approval."),
                    notification_type="p2p_po_terms_waiting_head", entity_type=PO_ENTITY, entity_id=po.id)


def tell_buyer_po_reuploaded(db: Session, rfq: RFQ, pr: P2PRequest, po: P2PPurchaseOrder, user: User) -> None:
    """Accounts uploaded the corrected Tally PO after a PO-mistake return: the buyer is asked again for the terms pages (same
    notification as the first upload). Call before the commit."""
    who = user.name or user.email
    from app.modules.p2p import po_terms

    buyer_id = po_terms.po_buyer_id(db, po)
    targets = [buyer_id] if buyer_id is not None else [h.id for h in po_terms.purchase_head_users(db)]
    kind = "p2p_po_desk_uploaded" if buyer_id is not None else "p2p_po_terms_waiting_head"
    for uid in set(targets) - {None, user.id}:
        notify_user(db, uid, title=f"{po_phrase(po)} - corrected Tally PO uploaded - check the terms pages and send it for approval",
                    message=(f"{who} (Accounts) uploaded the corrected {po_phrase(po)} "
                             f"({po.vendor_name or 'the vendor'}) of {pr.p2p_number}. Open the PO, check the two terms pages (click 'Add terms pages') "
                             "and Save - it then goes for approval again."),
                    notification_type=kind, entity_type=PO_ENTITY, entity_id=po.id)


def move_to_grn(db: Session, po_id: int, user: User, note: str | None) -> P2PPurchaseOrder:
    """Send an APPROVED PO Accounts uploaded to the store (the store can receive goods only after this). Flushes; the caller commits.
    Done by the PO's purchaser (owner, 2026-12-03), with the Purchase head / admin as stand-ins - not by Accounts."""
    from app.modules.p2p import po_terms
    head = db.get(P2PPurchaseOrder, po_id)
    if head is None or not head.p2p_request_id:
        raise HTTPException(status_code=404, detail="That PO doesn't exist - reload Procurement > Purchase Orders and pick it again.")
    buyer_id = po_terms.po_buyer_id(db, head)
    if not po_terms.may_edit_terms(user, head, buyer_id):
        who = rfq_handoff.user_label(db, buyer_id) if buyer_id else None
        raise HTTPException(status_code=403, detail=(
            f"Move to GRN is done by {who or 'the purchaser of this PO'} (the purchaser of {po_phrase(head)}), or by the Purchase head "
            "when the purchaser is away. Ask them to move it."))
    po, pr = _po_for_action(db, po_id, user, skip_scope=True)
    if po.status == "cancelled":
        raise HTTPException(status_code=409, detail=f"{po_phrase(po)} is cancelled - there is nothing to send to the store.")
    if not po.store_release_required:
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} was not uploaded by Accounts - the store receives it as soon as it is approved, so there is nothing to move."))
    if po.released_to_store_at is not None:
        who = rfq_handoff.user_label(db, po.released_to_store_by_id) or "Accounts"
        raise HTTPException(status_code=409, detail=f"{po_phrase(po)} is already with the store since {po.released_to_store_at:%d-%m-%Y} ({who}).")
    if po.status == "draft" or not po_split.po_is_released(db, po):
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} is still waiting for its approval ({_approval_waiting_text(db, po)}). Move it to GRN once it is approved."))
    ensure_no_reopen_pending(db, po)
    now = datetime.now(timezone.utc)
    po.released_to_store_at, po.released_to_store_by_id = now, user.id
    who = user.name or user.email
    summary = f"{who} sent {po_phrase(po)} ({po.vendor_name or 'vendor'}) to the store (Move to GRN)." + (f" Note: {note.strip()}" if (note or "").strip() else "")
    db.add(AuditLog(entity_type="p2p_request", entity_id=pr.id, action="po_released_to_store", performed_by_id=user.id, summary=summary))
    rfq = db.get(RFQ, po.rfq_id) if po.rfq_id else None
    if rfq is not None:
        db.add(AuditLog(entity_type="rfq", entity_id=rfq.id, action="po_released_to_store", performed_by_id=user.id, summary=summary))
        rfq_handoff.recompute(db, rfq)
    buyer_id = rfq.buyer_id if rfq is not None else None
    for uid in {buyer_id, pr.requested_by_id} - {None, user.id}:
        notify_user(db, uid, title=f"{po_phrase(po)} sent to the store",
                    message=f"{who} sent {po_phrase(po)} ({po.vendor_name or 'vendor'}) of {pr.p2p_number} to the store - goods can now be received against it.",
                    notification_type="p2p_po_released_to_store", entity_type="p2p_request", entity_id=pr.id)
    db.flush()
    return po


def release_on_approval(db: Session, po: P2PPurchaseOrder, pr, approver: User) -> None:
    """Owner, 2026-12-09: "Move to GRN" is gone - a PO Accounts uploaded goes to the store the moment it gets its final
    approval (called from p2p/approvals.py). released_to_store_by_id stays empty: nobody clicked anything, the approval
    released it. The requester is told the goods can now be received. Flushes; the caller commits."""
    if not po.store_release_required or po.released_to_store_at is not None:
        return
    po.released_to_store_at = datetime.now(timezone.utc)
    who = approver.name or approver.email
    summary = (f"{po_phrase(po)} ({po.vendor_name or 'vendor'}) went to the store with its final approval ({who}) - "
               "goods can now be received against it (GRN).")
    db.add(AuditLog(entity_type="p2p_request", entity_id=pr.id, action="po_released_to_store", performed_by_id=approver.id, summary=summary))
    if po.rfq_id:
        db.add(AuditLog(entity_type="rfq", entity_id=po.rfq_id, action="po_released_to_store", performed_by_id=approver.id, summary=summary))
    if pr.requested_by_id and pr.requested_by_id != approver.id:
        notify_user(db, pr.requested_by_id, title=f"{po_phrase(po)} approved - with the store",
                    message=f"{po_phrase(po)} ({po.vendor_name or 'vendor'}) of {pr.p2p_number} got its final approval; the store "
                            "can receive the goods against it.",
                    notification_type="p2p_po_released_to_store", entity_type="p2p_request", entity_id=pr.id)
    db.flush()


def _open_grn(db: Session, po: P2PPurchaseOrder) -> str | None:
    from sqlalchemy.orm import selectinload

    grns = (db.query(P2PGoodsReceipt).options(selectinload(P2PGoodsReceipt.items))
            .filter(P2PGoodsReceipt.purchase_order_id == po.id, P2PGoodsReceipt.status != "reversed").all())
    for g in grns:
        if g.status == "draft" or any(it.quality_status in ("pending", "in_quality") for it in g.items):
            return g.grn_number
    return None


def close_po(db: Session, po_id: int, user: User, reason: str) -> tuple[P2PPurchaseOrder, list[dict]]:
    """Close (short-close) a released PO: the balance (ordered - accepted received) is written off on its lines, the PO becomes
    fulfilled. Returns (PO, written_off lines). Flushes; the caller commits."""
    po, pr = _po_for_action(db, po_id, user)
    if po.status == "cancelled":
        raise HTTPException(status_code=409, detail=f"{po_phrase(po)} is cancelled - there is nothing to close.")
    if not po.store_release_required:
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} was not uploaded by Accounts, so it is not closed here. Its purchaser short-closes the requisition line "
            "(Purchase Requisitions > the line > Short-close) or closes the requisition when the vendor will not supply the balance."))
    if po.closed_at is not None:
        raise HTTPException(status_code=409, detail=f"{po_phrase(po)} was already closed on {po.closed_at:%d-%m-%Y}.")
    if po.status == "draft" or not po_split.po_is_released(db, po):
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} is not approved yet ({_approval_waiting_text(db, po)}), so it can't be closed. Discard it instead if it is not needed."))
    if po.store_release_required and po.released_to_store_at is None:
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} is approved but not yet with the store - it goes there with its final approval; if it stays stuck, ask the Purchase head to check its approval."))
    ensure_no_reopen_pending(db, po)
    open_grn = _open_grn(db, po)
    if open_grn:
        raise HTTPException(status_code=409, detail=(
            f"Goods receipt {open_grn} on {po_phrase(po)} is still awaiting quality check, so the PO can't be closed yet. "
            "Finish the inspection (Store > GRN), then close the PO."))
    amend = db.query(P2PPOAmendment.amendment_no).filter(P2PPOAmendment.purchase_order_id == po.id, P2PPOAmendment.status == "pending_approval").first()
    if amend is not None:
        raise HTTPException(status_code=409, detail=(
            f"Amendment {amend[0]} of {po_phrase(po)} is waiting for approval. Let the approvers decide it (or have it withdrawn), then close the PO."))
    draft_se = db.query(P2PServiceEntry.ses_number).filter(P2PServiceEntry.purchase_order_id == po.id, P2PServiceEntry.status == "draft").first()
    if draft_se is not None:
        raise HTTPException(status_code=409, detail=(
            f"Service entry {draft_se[0]} on {po_phrase(po)} is still a draft. Accept or cancel it (Procurement > Service entries), then close the PO."))
    received = received_by_po_item(db, po)
    balances = [(item, round(max((item.quantity or 0) - received.get(item.id, 0.0), 0.0), 6)) for item in po.items]
    written = [(item, bal) for item, bal in balances if bal > _EPS]
    reason = (reason or "").strip()
    if written and len(reason) < MIN_CLOSE_REASON:
        listing = "; ".join(f"{it.item_name} {bal:g} {it.unit or ''}".strip() for it, bal in written)
        raise HTTPException(status_code=422, detail=(
            f"{len(written)} line(s) of {po_phrase(po)} were not fully received ({listing}). Write why the balance is written off "
            f"(at least {MIN_CLOSE_REASON} characters) - it is kept on the PO and the requisition's history."))
    now = datetime.now(timezone.utc)
    for item, bal in balances:
        item.closed_short_qty = bal
    po.status = "fulfilled"
    po.closed_at, po.closed_by_id, po.close_reason = now, user.id, reason or None
    who = user.name or user.email
    # Value written off = quantity x the PO rate, before GST (what the vendor would have been paid, net of tax).
    value = round(sum(bal * (it.unit_price or 0.0) for it, bal in written), 2)
    off = "; ".join(f"{it.item_name} {bal:g} {it.unit or ''}".strip() for it, bal in written)
    summary = (f"{who} closed {po_phrase(po)} ({po.vendor_name or 'vendor'})"
               + (f" - balance written off: {off}; value {value:,.2f} before GST. Reason: {reason}" if written else " - everything ordered was received.")
               + " The requisition line is not reopened.")
    db.add(AuditLog(entity_type="p2p_request", entity_id=pr.id, action="po_closed", performed_by_id=user.id, summary=summary))
    db.add(AuditLog(entity_type="p2p_purchase_order", entity_id=po.id, action="po_closed", performed_by_id=user.id, summary=summary))
    rfq = db.get(RFQ, po.rfq_id) if po.rfq_id else None
    db.flush()
    if rfq is not None:
        db.add(AuditLog(entity_type="rfq", entity_id=rfq.id, action="po_closed", performed_by_id=user.id, summary=summary))
    po_split.rollup_pr_status(db, pr, user.id, force=True)
    if rfq is not None:
        rfq_handoff.recompute(db, rfq)
    buyer_id = rfq.buyer_id if rfq is not None else None
    for uid in {buyer_id, pr.requested_by_id} - {None, user.id}:
        notify_user(db, uid, title=f"{po_phrase(po)} closed",
                    message=f"{summary}", notification_type="p2p_po_closed", entity_type="p2p_request", entity_id=pr.id)
    db.flush()
    return po, [{"item_name": it.item_name, "qty": bal, "unit": it.unit} for it, bal in written]

