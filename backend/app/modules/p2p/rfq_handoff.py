"""Send to Accounts (owner, 2026-11-26): once the buyer has quotes and awards, each awarded vendor is HANDED OFF to
Accounts, which makes the Tally PO and uploads it (p2p/po_desk.py; Procurement > Purchase Orders). This module is the service of that
hand-off:

  * the derived state of a hand-off (awaiting PO / draft / in approval / approved / sent to store / closed),
    computed from the vendor's live POs, never stored;
  * `recompute` - the ONE writer of rfqs.stage (Vendor selection / With Accounts / PO uploaded / Sent to store /
    Closed); it only runs on RFQs whose stage is not NULL (older RFQs keep the buyer's own upload);
  * the preview of what would be sent, the guards of the send itself, the hand-off rows and the file snapshot;
  * the e-mail to the Accounts users (from the buyer's own mailbox, files attached only while they fit one mail,
    otherwise links), its status kept on the hand-off, never rolling the hand-off back.

Everything that changes the database here flushes and never commits; the route commits. The mail is sent after that
commit (no await sits between lock_pr and commit)."""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from html import escape

from fastapi import HTTPException
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.record_ref import encode_ref
from app.modules.accounts.models.vendor import Vendor
from app.modules.accounts.models.vendor_document import VENDOR_DOC_TYPES, VendorDocument
from app.modules.accounts.services.gst import validate_gstin
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.p2p import po_split
from app.modules.p2p.po_ref import tally_no
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.p2p.models.rfq import RFQ, RFQ_STAGE_LABELS
from app.modules.p2p.models.rfq_handoff import RFQSharedDocument, RFQVendorHandoff
from app.modules.p2p.models.rfq_reopen_request import RFQReopenRequest
from app.modules.p2p.models.vendor_quotation import VendorQuotation, VendorQuotationItem
from app.modules.p2p.pricing import sees_prices
from app.modules.p2p.quotation_compare import awarded_qty_of
from app.utils.email import _send_graph_mail
from app.utils.notifications import notify_user
from app.utils.sharepoint import download_file_content

logger = logging.getLogger(__name__)

PO_ENTITY = "p2p_purchase_order"
_EPS = 1e-6

# Vendor files the mail may carry: Graph's request limit is about 4 MB, so beyond this Accounts gets links only.
MAX_MAIL_FILES_BYTES = 3 * 1024 * 1024

# Sub-state of a hand-off, in the order the work moves.
STATE_ORDER = ("awaiting_po", "reupload", "draft", "buyer_terms", "in_approval", "approved", "released", "closed")
STATE_LABELS = {
    "awaiting_po": "Waiting for the PO",
    "reupload": "Returned - upload a corrected Tally PO",
    "draft": "PO draft",
    "buyer_terms": "Waiting for the purchaser's terms pages",
    "in_approval": "PO in approval",
    "approved": "Approved - not yet sent to store",
    "released": "Sent to store",
    "closed": "Closed",
    "withdrawn": "Taken back",
}
_STAGE_OF_STATE = {
    "awaiting_po": "sent_to_accounts", "reupload": "po_uploaded", "draft": "po_uploaded", "buyer_terms": "po_uploaded",
    "in_approval": "po_uploaded", "approved": "po_uploaded",
    "released": "released", "closed": "closed",
}
# A new vendor's papers: a GST certificate (not for an unregistered / overseas vendor) and proof of the bank account.
GST_EXEMPT_TYPES = ("unregistered", "overseas")
BANK_PROOF_TYPES = ("cancelled_cheque", "bank_proof")
# Identity and bank papers are NEVER put on a mail (a mailbox is not a safe place for them): Accounts opens them in the
# portal, where each opening is by a signed-in desk user. Other files attach under the size rule.
NEVER_ATTACH_TYPES = ("cancelled_cheque", "bank_proof", "pan")
MAX_MAIL_ERROR = 300
# "Delivery (days after PO)" the buyer fills at Send to Accounts (owner, 2026-11-30): 0 = same day, at most about two years.
MAX_DELIVERY_DAYS = 730
# A NEW vendor's papers (GST certificate, bank proof) and the Accounts "Papers checked" step are optional for now (owner,
# 2026-11-30): the buyer may share them, Accounts may confirm them, but nothing waits for them.
# Set True to make "Papers checked" mandatory again before a new vendor's first PO is uploaded.
NEW_VENDOR_PAPERS_REQUIRED = False


# ── Accounts users (the people who make the PO) ──────────────────────────────

ACCOUNTS_DESK_GRANT = "p2p:purchase_orders.accounts_desk:edit"


def po_desk_users(db: Session) -> list[User]:
    """The people the Accounts work goes to: active users whose role (or own extras) has the tick Organization > Role &
    Permissions > Procurement > Purchase Orders > "Accounts: make the PO" (owner, 2026-12-03 - the tick decides; it was a
    list in Procurement > Settings). An explicit grant: an admin is not an Accounts user by being admin."""
    users = db.query(User).filter(User.is_active.is_(True)).order_by(User.name).all()
    return [u for u in users if ACCOUNTS_DESK_GRANT in u.effective_permissions]


def po_desk_user_ids(db: Session) -> list[int]:
    return [u.id for u in po_desk_users(db)]


def no_desk_users_error() -> HTTPException:
    return HTTPException(status_code=409, detail=(
        "Nobody is set up to receive the PO work in Accounts. Ask the admin to tick 'Accounts: make the PO' for the Accounts role in "
        "Organization > Role & Permissions > Procurement > Purchase Orders (they also need Create on Purchase Orders to upload the PO)."))


# ── Awards, new vendors ──────────────────────────────────────────────────────

def user_label(db: Session, user_id: int | None) -> str | None:
    if not user_id:
        return None
    u = db.get(User, user_id)
    return (u.name or u.email) if u else None


def live_po_qty_by_quote_line(db: Session, quote_item_ids: list[int]) -> dict[int, float]:
    """vendor_quotation_item_id -> quantity on live (not cancelled) POs."""
    out: dict[int, float] = {}
    if not quote_item_ids:
        return out
    rows = (db.query(P2PPurchaseOrderItem.vendor_quotation_item_id, func.coalesce(func.sum(P2PPurchaseOrderItem.quantity), 0))
            .join(P2PPurchaseOrder, P2PPurchaseOrder.id == P2PPurchaseOrderItem.purchase_order_id)
            .filter(P2PPurchaseOrderItem.vendor_quotation_item_id.in_(quote_item_ids), P2PPurchaseOrder.status != "cancelled")
            .group_by(P2PPurchaseOrderItem.vendor_quotation_item_id).all())
    for qid, qty in rows:
        out[qid] = float(qty or 0)
    return out


def plant_address(db: Session, branch_id: int | None, location=None) -> str | None:
    """A plant's delivery address: the ship-to store's own address, else the plant's primary address (Organization >
    Branches), else any of its stores' address. None when nothing is saved."""
    from app.modules.organization.models.branch_address import BranchAddress
    from app.modules.store.models.location import StoreLocation

    if location is not None and (location.address or "").strip():
        return location.address.strip()
    if not branch_id:
        return None
    a = (db.query(BranchAddress).filter(BranchAddress.branch_id == branch_id, BranchAddress.is_active.is_(True))
         .order_by(BranchAddress.is_primary.desc(), BranchAddress.id).first())
    if a is not None:
        tail = " ".join(x for x in (a.city, a.state, a.pincode) if x)
        out = ", ".join(x for x in (a.address_line1, a.address_line2, a.landmark, tail) if x and x.strip())
        if out:
            return out
    loc = (db.query(StoreLocation).filter(StoreLocation.branch_id == branch_id, StoreLocation.address.isnot(None),
                                          StoreLocation.address != "").order_by(StoreLocation.id).first())
    return loc.address if loc is not None else None


def ship_to_address(db: Session, label: str | None, cache: dict | None = None) -> str | None:
    """The delivery address of a line's ship-to plant (owner, 2026-12-03), for Accounts to put on the Tally PO.
    The line keeps the plant as "Name (CODE)"; the address is the plant's primary address in Organization > Branches,
    else the address of one of its store locations. None when the plant or its address is not known."""
    from app.modules.organization.models.branch import Branch

    text = (label or "").strip()
    if not text:
        return None
    if cache is not None and text in cache:
        return cache[text]
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", text)
    name, code = (m.group(1).strip(), m.group(2).strip()) if m else (text, text)
    branch = (db.query(Branch).filter(func.lower(Branch.code) == code.lower()).first()
              or db.query(Branch).filter(func.lower(Branch.name) == name.lower()).first())
    out = plant_address(db, branch.id) if branch is not None else None
    if cache is not None:
        cache[text] = out
    return out


def awarded_lines(db: Session, rfq: RFQ, vq: VendorQuotation) -> list[dict]:
    """The awarded lines of one vendor's quote on this RFQ's active lines, with what is already on live POs."""
    active = {i.pr_item_id for i in rfq.items if i.withdrawn_at is None}
    items = [qi for qi in vq.items if qi.pr_item_id in active and awarded_qty_of(qi) > _EPS]
    on_po = live_po_qty_by_quote_line(db, [qi.id for qi in items])
    pr_lines = {i.id: i for i in db.get(P2PRequest, rfq.p2p_request_id).items}
    addr_cache: dict = {}
    out = []
    for qi in sorted(items, key=lambda x: x.id):
        line = pr_lines.get(qi.pr_item_id)
        awarded = awarded_qty_of(qi)
        placed = on_po.get(qi.id, 0.0)
        out.append({
            "pr_item_id": qi.pr_item_id, "store_item_id": qi.store_item_id or (line.store_item_id if line else None),
            "item_code": line.item_code if line else None, "item_name": line.item_name if line else None,
            "unit": line.unit if line else None, "awarded_qty": awarded, "on_po_qty": placed,
            "remaining_qty": round(max(awarded - placed, 0.0), 6),
            "unit_price": round((qi.unit_price or 0) * (1 - (qi.discount_pct or 0) / 100), 4),
            "gst_rate": qi.gst_rate,
            # What the line is bought for (owner, 2026-11-27): the PM project unit, else the line's Project / Inhouse.
            "order_project_display": line.order_project_display if line else None,
            "project_inhouse": line.project_inhouse if line else None,
            # Where the requester wants it delivered (owner, 2026-11-30): Accounts puts it on the Tally PO.
            "ship_to": line.ship_to if line else None,
            "ship_to_address": ship_to_address(db, line.ship_to, addr_cache) if line else None,
        })
    return out


def is_new_vendor(db: Session, vendor_id: int | None) -> bool:
    """True when no PO of this vendor ever reached approval (a draft or cancelled PO does not count) - Accounts then
    checks its papers before it makes the first PO."""
    if not vendor_id:
        return False
    return db.query(P2PPurchaseOrder.id).filter(
        P2PPurchaseOrder.vendor_id == vendor_id, P2PPurchaseOrder.status.notin_(("draft", "cancelled"))).first() is None


# No separation-of-duties block on the Accounts steps (owner, 2026-12-01): the Role & Permissions tick alone decides who
# uploads / checks / releases / closes a PO - the buyer who chose the vendor included.


def short_mail_error(err: str | None) -> str:
    """A mail error for the screen: the status code and a short readable message, never a raw response body."""
    text = (err or "").strip()
    if not text:
        return ""
    code = re.search(r"(?<!\d)([45]\d\d)(?!\d)", text)
    message = ""
    brace = text.find("{")
    if brace >= 0:
        try:
            body = json.loads(text[brace:])
            message = ((body.get("error") or {}).get("message") or body.get("message") or "") if isinstance(body, dict) else ""
        except ValueError:
            message = ""
    if not message:
        message = re.sub(r"^(Graph error \d+:|Request error:|Graph token error:)\s*", "", text[:brace] if brace > 0 else text).strip()
    message = re.sub(r"\s+", " ", message)[:200]
    out = f"Mail error {code.group(1)}: {message}" if code else f"Mail error: {message}"
    return out[:MAX_MAIL_ERROR]


def required_doc_types(vendor: Vendor | None, new: bool) -> list[str]:
    """What a NEW vendor's hand-off must carry: gst_certificate (unless the vendor is unregistered / overseas) and
    one bank proof, written 'cancelled_cheque|bank_proof' (either). An existing vendor needs nothing."""
    if not new or vendor is None:
        return []
    need = [] if (vendor.gst_registration_type or "regular") in GST_EXEMPT_TYPES else ["gst_certificate"]
    return need + ["|".join(BANK_PROOF_TYPES)]


def _doc_row(d: VendorDocument) -> dict:
    return {"id": d.id, "doc_type": d.doc_type, "doc_type_label": VENDOR_DOC_TYPES.get(d.doc_type, d.doc_type),
            "file_name": d.file_name, "file_size": d.file_size, "created_at": d.created_at}


def live_handoff(db: Session, rfq_id: int, vendor_quotation_id: int) -> RFQVendorHandoff | None:
    return (db.query(RFQVendorHandoff)
            .filter(RFQVendorHandoff.rfq_id == rfq_id, RFQVendorHandoff.vendor_quotation_id == vendor_quotation_id,
                    RFQVendorHandoff.withdrawn_at.is_(None)).first())


def live_handoff_error(db: Session, h: RFQVendorHandoff, what: str) -> HTTPException:
    """409 for an action on a vendor that is already with Accounts, pointing at the way back."""
    who = user_label(db, h.sent_by_id) or "the purchaser"
    return HTTPException(status_code=409, detail=(
        f"{h.vendor_name} is already with Accounts (sent {h.sent_at:%d-%m-%Y} by {who}), so you can't {what}. "
        "Use 'Ask to reopen' on the RFQ to take it back - it needs Accounts' and the purchaser's approval."))


def ensure_no_live_handoff(db: Session, rfq_id: int, vendor_quotation_ids, what: str) -> None:
    """409 when any of these quotes is already with Accounts (the award / quote may not move under Accounts)."""
    ids = list(vendor_quotation_ids)
    if not ids:
        return
    h = (db.query(RFQVendorHandoff)
         .filter(RFQVendorHandoff.rfq_id == rfq_id, RFQVendorHandoff.vendor_quotation_id.in_(ids),
                 RFQVendorHandoff.withdrawn_at.is_(None)).order_by(RFQVendorHandoff.id).first())
    if h is not None:
        raise live_handoff_error(db, h, what)


def pending_reopen(db: Session, rfq_id: int) -> RFQReopenRequest | None:
    return db.query(RFQReopenRequest).filter(RFQReopenRequest.rfq_id == rfq_id, RFQReopenRequest.status == "pending").first()


def reopen_pending_error(db: Session, req: RFQReopenRequest, vendor_name: str | None = None) -> HTTPException:
    who = user_label(db, req.requested_by_id) or "someone"
    return HTTPException(status_code=409, detail=(
        f"A request to take {vendor_name or 'a vendor'} back from Accounts is waiting for approval (asked by {who}: "
        f"{req.reason}). Wait for it to be decided, or ask {who} to withdraw it, then try again."))


# ── Derived state of a hand-off ──────────────────────────────────────────────

def _release_flags(db: Session, pos: list[P2PPurchaseOrder]) -> dict[int, bool]:
    """po id -> True once the PO itself has its final approval (po_split.po_is_released, with one query for the
    approval requests of all POs instead of one each)."""
    live = [p for p in pos if p.status not in ("draft", "cancelled") and p.source not in po_split.EXTERNAL_PO_SOURCES]
    latest: dict[int, str] = {}
    if live:
        rows = (db.query(ApprovalRequest.entity_id, ApprovalRequest.status)
                .filter(ApprovalRequest.entity_type == PO_ENTITY, ApprovalRequest.entity_id.in_([p.id for p in live]))
                .order_by(ApprovalRequest.id).all())
        for eid, st in rows:  # ascending id: the latest request wins
            latest[eid] = st
    out: dict[int, bool] = {}
    for po in pos:
        if po.status in ("draft", "cancelled"):
            out[po.id] = False
        elif po.source in po_split.EXTERNAL_PO_SOURCES:
            out[po.id] = True
        elif po.id in latest:
            out[po.id] = latest[po.id] == "approved"
        else:
            out[po.id] = po_split.po_is_released(db, po)  # an old PO from before the approval engine
    return out


def po_state(po: P2PPurchaseOrder, released: bool) -> str:
    """reupload | draft | buyer_terms | in_approval | approved (approval complete, store release not yet recorded) | released | closed.
    A draft that Accounts uploaded waits for the buyer's terms pages (buyer_terms) or, when the Tally PO itself was returned as
    wrong, for a corrected upload (reupload)."""
    if po.status == "draft":
        waiting = getattr(po, "waiting_on", None)
        return "reupload" if waiting == "accounts_reupload" else "buyer_terms" if waiting == "buyer_terms" else "draft"
    if not released:
        return "in_approval"
    if po.closed_at is not None:
        return "closed"
    if po.store_release_required and po.released_to_store_at is None:
        return "approved"
    return "released"


def live_pos_of(db: Session, rfq_ids: list[int]) -> dict[tuple[int, int], list[P2PPurchaseOrder]]:
    """(rfq id, vendor quotation id) -> the live POs made for that vendor on that RFQ, oldest first."""
    out: dict[tuple[int, int], list[P2PPurchaseOrder]] = {}
    if not rfq_ids:
        return out
    pos = (db.query(P2PPurchaseOrder)
           .filter(P2PPurchaseOrder.rfq_id.in_(rfq_ids), P2PPurchaseOrder.vendor_quotation_id.isnot(None),
                   P2PPurchaseOrder.status != "cancelled").order_by(P2PPurchaseOrder.id).all())
    for po in pos:
        out.setdefault((po.rfq_id, po.vendor_quotation_id), []).append(po)
    return out


def state_of(h: RFQVendorHandoff, pos: list[P2PPurchaseOrder], released: dict[int, bool]) -> str:
    """The hand-off's sub-state: withdrawn once taken back, else the EARLIEST state among its live POs
    (awaiting_po when it has none)."""
    if h.withdrawn_at is not None:
        return "withdrawn"
    if not pos:
        return "awaiting_po"
    return min((po_state(p, released.get(p.id, False)) for p in pos), key=STATE_ORDER.index)


def states_for(db: Session, handoffs: list[RFQVendorHandoff]) -> dict[int, tuple[str, list[P2PPurchaseOrder]]]:
    """handoff id -> (state, its live POs), in a fixed number of queries for any number of hand-offs."""
    pos_by = live_pos_of(db, sorted({h.rfq_id for h in handoffs}))
    all_pos = [p for ps in pos_by.values() for p in ps]
    released = _release_flags(db, all_pos)
    return {h.id: (state_of(h, (pos_by.get((h.rfq_id, h.vendor_quotation_id), []) if h.withdrawn_at is None else []), released),
                   pos_by.get((h.rfq_id, h.vendor_quotation_id), []) if h.withdrawn_at is None else [])
            for h in handoffs}


def handoff_views(db: Session, rfqs: list[RFQ]) -> dict[int, dict]:
    """rfq id -> {"handoffs": [...], "reopen_request": {...} | None} for the RFQ responses, batch-loaded."""
    ids = [r.id for r in rfqs]
    out: dict[int, dict] = {i: {"handoffs": [], "reopen_request": None} for i in ids}
    if not ids:
        return out
    handoffs = db.query(RFQVendorHandoff).filter(RFQVendorHandoff.rfq_id.in_(ids)).order_by(RFQVendorHandoff.id).all()
    reqs = db.query(RFQReopenRequest).filter(RFQReopenRequest.rfq_id.in_(ids)).order_by(RFQReopenRequest.id).all()
    if not handoffs and not reqs:
        return out
    states = states_for(db, handoffs)
    user_ids = {h.sent_by_id for h in handoffs} | {r.requested_by_id for r in reqs}
    names = {u.id: (u.name or u.email) for u in db.query(User).filter(User.id.in_([i for i in user_ids if i])).all()} if user_ids else {}
    pending_ids = {r.id for r in reqs if r.status == "pending"}
    for h in handoffs:
        state, pos = states[h.id]
        out[h.rfq_id]["handoffs"].append({
            "id": h.id, "vendor_quotation_id": h.vendor_quotation_id, "vendor_name": h.vendor_name,
            "is_new_vendor": bool(h.is_new_vendor), "state": state, "state_label": STATE_LABELS.get(state, state),
            "sent_at": h.sent_at, "sent_by_name": names.get(h.sent_by_id), "po_numbers": [p.po_number for p in pos], "tally_po_numbers": [tally_no(p) for p in pos],
            "delivery_days": h.delivery_days,
            "mail_status": h.mail_status, "mail_error": h.mail_error, "withdrawn_at": h.withdrawn_at,
            "reopen_pending": h.reopen_request_id in pending_ids,
        })
    last_by_rfq = {}
    for r in reqs:  # ascending id: the latest wins
        last_by_rfq[r.rfq_id] = r
    covered: dict[int, list[str]] = {}
    for h in handoffs:
        if h.reopen_request_id:
            covered.setdefault(h.reopen_request_id, []).append(h.vendor_name)
    for rfq_id, r in last_by_rfq.items():
        out[rfq_id]["reopen_request"] = {
            "id": r.id, "status": r.status, "reason": r.reason, "requested_by_id": r.requested_by_id,
            "requested_by_name": names.get(r.requested_by_id), "created_at": r.created_at, "decided_at": r.decided_at,
            "decided_summary": r.decided_summary, "vendor_names": covered.get(r.id, []),
        }
    return out


# ── The stage of the RFQ ─────────────────────────────────────────────────────

def _awarded_quote_ids(db: Session, rfq_id: int) -> set[int]:
    rows = (db.query(VendorQuotationItem.vendor_quotation_id)
            .join(VendorQuotation, VendorQuotation.id == VendorQuotationItem.vendor_quotation_id)
            .filter(VendorQuotation.rfq_id == rfq_id,
                    or_(VendorQuotationItem.awarded_qty > _EPS,
                        and_(VendorQuotationItem.awarded_qty.is_(None), VendorQuotationItem.is_awarded.is_(True))))
            .distinct().all())
    return {r[0] for r in rows}


def recompute(db: Session, rfq: RFQ) -> str | None:
    """The single writer of rfqs.stage - only when the RFQ already has one (NULL = an older RFQ, or Before-PO plumbing).
    The stage is the EARLIEST across the awarded vendors: a vendor that is awarded but not sent to Accounts, or no award at
    all, is 'selection'; 'closed' only once every sent vendor was closed with Close PO. Flushes; the caller commits."""
    if rfq.stage is None:
        return None
    db.flush()
    handoffs = db.query(RFQVendorHandoff).filter(RFQVendorHandoff.rfq_id == rfq.id, RFQVendorHandoff.withdrawn_at.is_(None)).all()
    awarded = _awarded_quote_ids(db, rfq.id)
    sent = {h.vendor_quotation_id for h in handoffs}
    if not handoffs or (awarded - sent):
        new = "selection"
    else:
        states = states_for(db, handoffs)
        new = _STAGE_OF_STATE[min((states[h.id][0] for h in handoffs), key=STATE_ORDER.index)]
    if new != rfq.stage:
        rfq.stage = new
    return new


def stage_label(stage: str | None) -> str | None:
    return RFQ_STAGE_LABELS.get(stage) if stage else None


# ── Audit ────────────────────────────────────────────────────────────────────

def audit(db: Session, rfq: RFQ, action: str, user: User, summary: str, *, pr_action: str | None = None) -> None:
    """The same line on the RFQ's and the requisition's history (pr_action = a different word on the requisition)."""
    db.add(AuditLog(entity_type="rfq", entity_id=rfq.id, action=action, performed_by_id=user.id, summary=summary))
    db.add(AuditLog(entity_type="p2p_request", entity_id=rfq.p2p_request_id, action=pr_action or action,
                    performed_by_id=user.id, summary=summary))


# ── Preview ──────────────────────────────────────────────────────────────────

def preview(db: Session, rfq: RFQ) -> dict:
    """What 'Send to Accounts' would send: the Accounts users, and for each awarded vendor its lines, its vendor-master
    files, whether it is a new vendor (and so which papers are compulsory) and whether it was already sent."""
    desk = po_desk_users(db)
    vendors = []
    for vq in sorted(rfq.vendor_quotations, key=lambda q: q.id):
        lines = awarded_lines(db, rfq, vq)
        if not lines:
            continue
        vendor = db.get(Vendor, vq.vendor_id) if vq.vendor_id else None
        new = is_new_vendor(db, vq.vendor_id)
        docs = (db.query(VendorDocument).filter(VendorDocument.vendor_id == vq.vendor_id)
                .order_by(VendorDocument.created_at.desc(), VendorDocument.id.desc()).all()) if vq.vendor_id else []
        h = live_handoff(db, rfq.id, vq.id)
        vendors.append({
            "vendor_quotation_id": vq.id, "vendor_id": vq.vendor_id, "vendor_name": vq.vendor_name,
            "vendor_status": vendor.status if vendor else None, "is_new_vendor": new,
            "gst_registration_type": vendor.gst_registration_type if vendor else None,
            "required_doc_types": required_doc_types(vendor, new), "documents": [_doc_row(d) for d in docs], "lines": lines,
            "already_sent": ({"handoff_id": h.id, "sent_at": h.sent_at, "sent_by_name": user_label(db, h.sent_by_id)} if h else None),
        })
    return {"po_desk_users": [{"id": u.id, "name": u.name or u.email} for u in desk], "vendors": vendors}


# ── Send ─────────────────────────────────────────────────────────────────────

def _missing_papers(docs: list[VendorDocument], vendor: Vendor) -> list[str]:
    have = {d.doc_type for d in docs}
    missing = []
    if (vendor.gst_registration_type or "regular") not in GST_EXEMPT_TYPES and "gst_certificate" not in have:
        missing.append(VENDOR_DOC_TYPES["gst_certificate"])
    if not (have & set(BANK_PROOF_TYPES)):
        missing.append(" or ".join(VENDOR_DOC_TYPES[t] for t in BANK_PROOF_TYPES))
    return missing


def create_handoffs(db: Session, rfq: RFQ, pr: P2PRequest, requested: list[dict], note: str | None, user: User) -> list[RFQVendorHandoff]:
    """Validate every requested vendor and create its hand-off + file snapshot (all or nothing). `requested` =
    [{vendor_quotation_id, document_ids, note}]. The caller holds the requisition lock (po_split.lock_pr), has re-read
    the RFQ, and commits. Raises 409 / 422 with the reason and the way to fix it."""
    from app.modules.p2p.routes.rfq import _ensure_vendor_can_get_po  # the same Active-vendor rule the PO itself applies

    if rfq.status == "draft":
        raise HTTPException(status_code=409, detail=(
            f"RFQ {rfq.rfq_number} is still a draft. Submit it, record the vendors' quotes and award the lines first - "
            "then send the awarded vendors to Accounts."))
    if rfq.stage is None:
        raise HTTPException(status_code=409, detail=(
            f"RFQ {rfq.rfq_number} was started before Send to Accounts existed, so its PO is made the earlier way: "
            "finish it from the RFQ - upload the Tally PO there."))
    if not po_split.is_procurement_open(pr):
        raise HTTPException(status_code=409, detail=(
            f"{pr.p2p_number} is {pr.status.replace('_', ' ')} - it is not being bought any more, so nothing can be sent to Accounts."))
    if not requested:
        raise HTTPException(status_code=422, detail=(
            "Pick at least one vendor to send to Accounts - tick a vendor that has awarded lines on the RFQ's Quotations tab."))
    pending = pending_reopen(db, rfq.id)
    if pending is not None:
        raise reopen_pending_error(db, pending)
    if not po_desk_users(db):
        raise no_desk_users_error()
    quotes = {vq.id: vq for vq in rfq.vendor_quotations}
    seen: set[int] = set()
    plan: list[tuple[VendorQuotation, Vendor, list[VendorDocument], dict, bool]] = []
    for req in requested:
        vq = quotes.get(req["vendor_quotation_id"])
        if vq is None:
            raise HTTPException(status_code=422, detail=(
                f"Quotation #{req['vendor_quotation_id']} is not on RFQ {rfq.rfq_number} - reload the page and pick the vendors again."))
        if vq.id in seen:
            raise HTTPException(status_code=422, detail=f"{vq.vendor_name} is listed twice - send each vendor once.")
        seen.add(vq.id)
        lines = awarded_lines(db, rfq, vq)
        if not lines:
            raise HTTPException(status_code=409, detail=(
                f"Nothing is awarded to {vq.vendor_name} on RFQ {rfq.rfq_number}. Award its lines on the Quotations tab first, "
                "or leave this vendor out."))
        if sum(ln["remaining_qty"] for ln in lines) <= _EPS:
            raise HTTPException(status_code=409, detail=(
                f"Everything awarded to {vq.vendor_name} is already on a PO, so there is nothing left to send to Accounts."))
        existing = live_handoff(db, rfq.id, vq.id)
        if existing is not None:
            raise live_handoff_error(db, existing, "send it again")
        # Delivery time comes from the quote record (owner, 2026-12-02: the buyer records it per line there, so Send to
        # Accounts no longer asks): the longest delivery days among this vendor's awarded lines. A value the client
        # still sends wins. None when the quote recorded no delivery time - Accounts then type the date at PO upload.
        days = req.get("delivery_days")
        if days is None:
            awarded_ids = {ln["pr_item_id"] for ln in lines}
            quoted = [qi.delivery_days for qi in vq.items if qi.pr_item_id in awarded_ids and qi.delivery_days is not None]
            days = max(quoted) if quoted else None
            req["delivery_days"] = days
        if days is not None and not 0 <= days <= MAX_DELIVERY_DAYS:
            raise HTTPException(status_code=422, detail=(
                f"The delivery time for {vq.vendor_name} must be between 0 and {MAX_DELIVERY_DAYS} days (the quote says {days}). "
                "Correct the delivery days on its quote (RFQ > Comparison > record quote), then send again."))
        if not vq.vendor_id:
            raise HTTPException(status_code=409, detail=(
                f"{vq.vendor_name}'s quote is not linked to a vendor in the vendor master, so Accounts cannot make a PO to it. "
                "Add the vendor in Procurement > Vendors, then record its quote again from the master."))
        _ensure_vendor_can_get_po(db, vq.vendor_id)
        vendor = db.get(Vendor, vq.vendor_id)
        doc_ids = list(dict.fromkeys(req.get("document_ids") or []))
        docs = db.query(VendorDocument).filter(VendorDocument.id.in_(doc_ids)).all() if doc_ids else []
        by_id = {d.id: d for d in docs}
        for did in doc_ids:
            d = by_id.get(did)
            if d is None or d.vendor_id != vq.vendor_id:
                raise HTTPException(status_code=422, detail=(
                    f"File #{did} is not a file of {vq.vendor_name} in the vendor master, so it can't be shared with Accounts. "
                    f"Tick only the files listed under {vq.vendor_name}, or upload the file to that vendor first."))
        new = is_new_vendor(db, vq.vendor_id)
        if new and (vendor.gst_registration_type or "regular") not in GST_EXEMPT_TYPES:
            try:
                valid = validate_gstin(vendor.gstin)
                problem = None if valid else "the vendor master has no GSTIN for it"
            except ValueError as exc:
                problem = str(exc)
            if problem:
                raise HTTPException(status_code=422, detail=(
                    f"{vq.vendor_name} is a new vendor registered for GST, but {problem}. Accounts checks the GST certificate against the "
                    "GSTIN on the vendor master: fix it in Procurement > Vendors (or set the registration type to Unregistered if it has "
                    "none), then send again."))
        # Papers are optional at Send (owner, 2026-11-27): a new vendor may go without the GST certificate / bank proof;
        # Accounts still confirm the papers ("Papers checked") before they can upload its first PO.
        plan.append((vq, vendor, [by_id[i] for i in doc_ids], req, new))

    now = datetime.now(timezone.utc)
    created: list[RFQVendorHandoff] = []
    for vq, vendor, docs, req, new in plan:
        h = RFQVendorHandoff(
            rfq_id=rfq.id, vendor_quotation_id=vq.id, vendor_id=vq.vendor_id, vendor_name=vq.vendor_name, is_new_vendor=new,
            sent_by_id=user.id, sent_at=now, note=((req.get("note") or note or "").strip() or None),
            delivery_days=req.get("delivery_days"))
        for d in docs:
            h.shared_documents.append(RFQSharedDocument(
                vendor_document_id=d.id, doc_type=d.doc_type, file_name=d.file_name, file_size=d.file_size, shared_by_id=user.id))
        rfq.handoffs.append(h)
        created.append(h)
    db.flush()
    names = ", ".join(h.vendor_name for h in created)
    audit(db, rfq, "sent_to_accounts", user,
          f"{user.name or user.email} sent {names} of RFQ '{rfq.rfq_number}' ({pr.p2p_number}) to Accounts for the PO"
          + (f"; {sum(len(h.shared_documents) for h in created)} vendor file(s) shared." if any(h.shared_documents for h in created) else "."))
    recompute(db, rfq)
    db.flush()
    return created


def tell_desk(db: Session, rfq: RFQ, pr: P2PRequest, handoffs: list[RFQVendorHandoff], user: User) -> None:
    """Bell + Teams (type p2p_po_desk_new, channels from Role > Notifications) to every Accounts user. Never raises."""
    who = user.name or user.email
    names = ", ".join(h.vendor_name for h in handoffs)
    for u in po_desk_users(db):
        try:
            notify_user(db, user_id=u.id, title=f"RFQ {rfq.rfq_number}: make the PO for {names}",
                        message=(f"{who} sent {names} of RFQ {rfq.rfq_number} ({pr.p2p_number}) to Accounts. "
                                 "Open Procurement > Purchase Orders, make the PO in Tally and upload it."),
                        notification_type="p2p_po_desk_new", entity_type="po_desk_handoff", entity_id=handoffs[0].id)
        except Exception:  # noqa: BLE001 - a notice must never undo the send
            logger.exception("Accounts notice failed for user %s", u.id)


# ── Mail to Accounts ─────────────────────────────────────────────────────────

def desk_link(handoff: RFQVendorHandoff) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}/dashboard/p2p/purchase-orders/sent/{encode_ref(handoff.id)}"


def build_desk_email(rfq: RFQ, pr: P2PRequest, h: RFQVendorHandoff, vq: VendorQuotation | None, lines: list[dict], sender: User,
                     attached: list[str], show_rates: bool = True, left_off: list[str] | None = None) -> tuple[str, str]:
    """(subject, html) - every piece of user text is escaped. `attached` = names of the files on this mail; `left_off` = files that
    are only in Procurement > Purchase Orders (bank / identity papers always, others when too large). show_rates=False blanks the rate column for
    a recipient who does not see Purchase Orders prices."""
    e = escape
    td = 'style="padding:7px 10px;border-top:1px solid #e2e8f0"'
    rows = ""
    for n, ln in enumerate(lines, start=1):
        code = f"<div style='color:#64748b;font-size:12px'>{e(ln['item_code'])}</div>" if ln.get("item_code") else ""
        rate = "" if (not show_rates or ln["unit_price"] is None) else format(ln["unit_price"], ",.2f")
        gst = "" if ln["gst_rate"] is None else f"{ln['gst_rate']:g}%"
        rows += (f"<tr><td {td}>{n}</td><td {td}>{e(ln['item_name'] or '')}{code}</td>"
                 f"<td {td} align='right'>{ln['remaining_qty']:g} {e(ln['unit'] or '')}</td>"
                 f"<td {td}>{e(ln.get('ship_to') or '')}</td>"
                 f"<td {td} align='right'>{rate}</td><td {td} align='right'>{gst}</td></tr>")
    head = ("<tr style='background:#0f172a;color:#fff'><th style='padding:8px 10px;text-align:left'>#</th>"
            "<th style='padding:8px 10px;text-align:left'>Item</th><th style='padding:8px 10px;text-align:right'>Quantity</th>"
            "<th style='padding:8px 10px;text-align:left'>Ship to</th>"
            "<th style='padding:8px 10px;text-align:right'>Rate</th><th style='padding:8px 10px;text-align:right'>GST</th></tr>")
    terms = []
    pay = (vq.payment_terms if vq is not None and vq.payment_terms else None) or rfq.payment_terms
    delivery = (vq.delivery_time if vq is not None and vq.delivery_time else None) or rfq.delivery_lead_time
    due = f"{h.delivery_days} day(s) after the PO date" if h.delivery_days is not None else None
    for label, value in (("Delivery (from the purchaser)", due), ("Payment terms", pay), ("Delivery", delivery),
                         ("Late delivery clause", rfq.late_delivery_clause),
                         ("Note from the purchaser", h.note)):
        if value:
            terms.append(f"<p style='margin:10px 0 0;font-size:13px'><strong>{label}:</strong> "
                         f"<span style='white-space:pre-wrap'>{e(value)}</span></p>")
    files = ""
    if attached:
        listed = "".join(f"<li>{e(name)}</li>" for name in attached)
        files += (f"<p style='margin:14px 0 4px;font-size:13px'><strong>Vendor files attached</strong> (also in Purchase Orders):</p>"
                  f"<ul style='margin:0;padding-left:18px;font-size:13px'>{listed}</ul>")
    if left_off:
        listed = "".join(f"<li>{e(name)}</li>" for name in left_off)
        files += (f"<p style='margin:14px 0 4px;font-size:13px'><strong>Open in Purchase Orders</strong> (bank and identity papers, and files "
                  f"too large for a mail, are never attached):</p><ul style='margin:0;padding-left:18px;font-size:13px'>{listed}</ul>")
    new_flag = ("<p style='margin:0 0 12px;font-size:13px;color:#b45309'><strong>New vendor</strong> - no PO has gone to it before; "
                "check its papers in Purchase Orders and click 'Papers checked' before you upload the PO.</p>") if h.is_new_vendor else ""
    buyer = e(sender.name or sender.email)
    link = e(desk_link(h))
    body = (f"<p style='margin:0 0 12px;font-size:14px'>{buyer} sent <strong>{e(h.vendor_name)}</strong> of RFQ "
            f"<strong>{e(rfq.rfq_number)}</strong> (requisition {e(pr.p2p_number)}"
            f"{' - ' + e(pr.project_label) if pr.project_label else ''}) to Accounts. Please make the PO in Tally and upload it.</p>"
            f"{new_flag}<table style='width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0'>{head}{rows}</table>"
            f"{''.join(terms)}{files}"
            f"<p style='margin:18px 0 0'><a href='{link}' style='background:#f97316;color:#fff;padding:10px 18px;border-radius:6px;"
            f"text-decoration:none;font-size:14px'>Open in Purchase Orders</a></p>"
            f"<p style='margin:14px 0 0;font-size:12px;color:#64748b'>Reply to this mail to reach {buyer} directly.</p>")
    html = ("<!DOCTYPE html><html><head><meta charset='UTF-8'></head><body style='margin:0;background:#f1f5f9'>"
            "<div style='font-family:Arial,sans-serif;max-width:680px;margin:28px auto;background:#fff;border-radius:10px;padding:26px'>"
            f"<h2 style='margin:0 0 14px;font-size:18px;color:#0f172a'>Make the PO - {e(h.vendor_name)}</h2>{body}</div></body></html>")
    return f"RFQ {rfq.rfq_number}: make the PO for {h.vendor_name} ({pr.p2p_number})", html


async def _collect_files(db: Session, h: RFQVendorHandoff) -> tuple[list[dict], list[str]]:
    """(attachments for the mail, names of the shared files that stay in Purchase Orders). Bank and identity papers are never attached;
    the other files go on the mail only while all of them together fit MAX_MAIL_FILES_BYTES (the sizes noted when they were shared,
    then the real bytes). `left_off` names every file not attached, whatever the reason."""
    docs = [d for d in h.shared_documents if d.vendor_document_id]
    sensitive = [d.file_name for d in docs if d.doc_type in NEVER_ATTACH_TYPES]
    candidates = [d for d in docs if d.doc_type not in NEVER_ATTACH_TYPES]
    if not candidates:
        return [], sensitive
    if sum(d.file_size or 0 for d in candidates) > MAX_MAIL_FILES_BYTES:
        return [], sensitive + [d.file_name for d in candidates]
    from app.core.file_headers import media_type_for

    out: list[dict] = []
    total = 0
    for d in candidates:
        vd = db.get(VendorDocument, d.vendor_document_id)
        if vd is None or not vd.sharepoint_path:
            continue
        content, _ctype = await download_file_content(settings.SHAREPOINT_SITE_ID, vd.sharepoint_path)
        total += len(content)
        if total > MAX_MAIL_FILES_BYTES:
            return [], sensitive + [x.file_name for x in candidates]
        out.append({"name": d.file_name, "content_type": media_type_for(d.file_name), "content_bytes": content})
    return out, sensitive


async def send_desk_mail(db: Session, rfq: RFQ, pr: P2PRequest, h: RFQVendorHandoff, sender: User) -> tuple[str, str | None]:
    """Mail the hand-off to every Accounts user from the sender's own mailbox (replies go to the sender), and keep the result on the
    hand-off: sent | partial | failed | links_only (sent, but the shared files were too big to attach). The rate column is blank for a
    recipient without the Purchase Orders Prices switch; bank / identity papers are never attached. The audit trail names the recipients and
    the files. Returns (status, short error). Never raises, never rolls anything back. Commits."""
    desk = po_desk_users(db)
    if not desk:
        h.mail_status, h.mail_error = "failed", ("Nobody is set up to receive the PO work in Accounts - the admin picks the Accounts users in "
                                                 "Procurement > Settings (gear) > Accounts users (make the PO), then use Resend mail.")
        db.commit()
        return h.mail_status, h.mail_error
    if not (sender.email or "").strip():
        h.mail_status, h.mail_error = "failed", ("The mail goes from the purchaser's own mailbox, but this user has no email in the portal - "
                                                 "add it under Organization > Users, then use Resend mail.")
        db.commit()
        return h.mail_status, h.mail_error
    vq = db.get(VendorQuotation, h.vendor_quotation_id)
    lines = awarded_lines(db, rfq, vq) if vq is not None else []
    attachments: list[dict] = []
    left_off: list[str] = []
    try:
        attachments, left_off = await _collect_files(db, h)
    except Exception as exc:  # noqa: BLE001 - the mail still goes, with links only
        logger.warning("Could not read the shared files of hand-off %s: %s", h.id, exc)
        attachments, left_off = [], [d.file_name for d in h.shared_documents]
    attached_names = [a["name"] for a in attachments]
    too_big = any(d.file_name in left_off and d.doc_type not in NEVER_ATTACH_TYPES for d in h.shared_documents)
    variants: dict[bool, tuple[str, str]] = {}
    ok_names: list[str] = []
    errors: list[str] = []
    for u in desk:
        if not (u.email or "").strip():
            errors.append(f"{u.name or u.id}: no email in the portal")
            continue
        show = sees_prices(u, "purchase_orders")
        if show not in variants:
            variants[show] = build_desk_email(rfq, pr, h, vq, lines, sender, attached_names, show_rates=show, left_off=left_off)
        subject, html = variants[show]
        ok, err = await _send_graph_mail(sender.email, subject, html, u.email, u.name or u.email, extra_attachments=attachments or None,
                                         sender_name=sender.name or sender.email, reply_to=[(sender.email, sender.name or sender.email)])
        if ok:
            ok_names.append(u.name or u.email)
            continue
        short = short_mail_error(err)
        if "403" in err or "ErrorAccessDenied" in err or "404" in err:
            short = (f"Microsoft 365 didn't let the portal send from {sender.email} ({short}). Ask IT to allow the portal app to send "
                     "mail as this mailbox (Graph Mail.Send for the user), then use Resend mail.")
        errors.append(f"{u.name or u.email}: {short}")
    if not ok_names:
        status = "failed"
    elif errors:
        status = "partial"
    else:
        status = "links_only" if too_big else "sent"
    h.mail_status = status
    h.mail_error = "; ".join(errors)[:MAX_MAIL_ERROR] if errors else None
    audit(db, rfq, "po_desk_mail", sender, (
        f"{sender.name or sender.email} mailed Accounts about {h.vendor_name} (RFQ {rfq.rfq_number}): "
        f"{', '.join(ok_names) or 'nobody could be mailed'}"
        + (f"; failed: {'; '.join(errors)[:MAX_MAIL_ERROR]}" if errors else "")
        + (f". Attached: {', '.join(attached_names)}" if attached_names else ". No file attached")
        + (f"; only in Purchase Orders: {', '.join(left_off)}." if left_off else ".")))
    db.commit()
    return status, h.mail_error


def mail_message(status: str | None, error: str | None) -> str:
    """The sentence the Send to Accounts answer shows about the mail."""
    return {
        "sent": "Accounts was mailed.",
        "links_only": "Accounts was mailed; the vendor files are too large to attach, so they open them in Purchase Orders.",
        "partial": f"Some Accounts users could not be mailed: {error}",
        "failed": f"The mail to Accounts failed - the vendor is still sent and shows in Purchase Orders. {error or ''} Use Resend mail once fixed.".strip(),
    }.get(status or "", "")
