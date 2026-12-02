"""Purchase tracking Excel (Procurement > M.I.S Report): where every requisition line stands, from the
requisition to the goods receipt, in one workbook.

Grain: one row per requisition line x live (not cancelled) PO line. A line with no PO yet is ONE row
(its vendor and quoted rate come from the awarded quotation). Sheets: "Summary" (counts, by line status,
by buyer) and "Purchase tracking" (the rows).

Rules
  - Only the requisitions in the viewer's Procurement data scope (access.scope_prs); drafts are not tracked.
  - Money follows the Prices switches: the quoted rate needs Procurement > R.F.Q prices, the PO rate and PO
    line value need Procurement > Purchase Orders prices (pricing.sees_prices_strict, fail-closed). Without
    them the cell is blank and the heading says so.
  - A fixed number of batch queries (id lists in chunks), never one query per row. Hard limits: a date
    window of at most 366 days and at most 20,000 rows, refused with the reason and what to change.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from io import BytesIO

from fastapi import HTTPException
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.record_ref import encode_ref
from app.core.reporting import dates as rdates
from app.core.reporting.xlsx import safe_cell
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.p2p.access import scope_prs
from app.modules.p2p.approvals import PO_ENTITY, PR_ENTITY
from app.modules.p2p.line_progress import STATE_LABELS, LineProgress, _legacy_line_map, line_progress_many
from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt, P2PGoodsReceiptItem
from app.modules.p2p.models.p2p_request import P2P_PURPOSES, P2P_REQUEST_STATUSES, P2PRequest
from app.modules.p2p.models.p2p_request_item import P2PRequestItem
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.p2p.models.rfq import RFQ, RFQ_STAGE_LABELS
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.models.rfq_item import RFQItem
from app.modules.p2p.models.service_entry import P2PServiceEntry
from app.modules.p2p.models.vendor_quotation import VendorQuotation, VendorQuotationItem
from app.modules.p2p.po_split import EXTERNAL_PO_SOURCES
from app.modules.p2p.po_tracking import STAGES as PO_STAGE_LABELS, PoInfo, load_infos
from app.modules.p2p.pricing import sees_prices_strict

MAX_DAYS = 366
MAX_ROWS = 20_000
# Memory guard before the exact row count is known (buyer / vendor / state filters shrink the rows later).
_MAX_RAW_LINES = 3 * MAX_ROWS
DEFAULT_DAYS = 90
_CHUNK = 1000
_EPS = 1e-6
_HIDDEN = " (hidden - no price access)"

# Line states of a requisition that is not approved yet (line_progress has no state for them).
_REQUISITION_STATES = {
    "requisition_in_approval": "Requisition in approval",
    "requisition_returned": "Requisition returned for changes",
    "requisition_rejected": "Requisition rejected",
    "requisition_cancelled": "Requisition cancelled",
}
_PR_STATUS_TO_STATE = {
    "submitted": "requisition_in_approval", "returned": "requisition_returned",
    "rejected": "requisition_rejected", "cancelled": "requisition_cancelled",
}
LINE_STATES: dict[str, str] = {**_REQUISITION_STATES, **STATE_LABELS}
PR_STATUS_CHOICES = tuple(s for s in P2P_REQUEST_STATUSES if s != "draft")
# Line / PO stages after which "days in stage" means nothing.
_TERMINAL = {"received", "closed", "short_closed", "cancelled", "rejected", "issued_from_stock",
             "requisition_rejected", "requisition_cancelled"}

QUOTED_RATE = "Quoted rate"
PO_RATE = "PO rate"
PO_VALUE = "PO line value (excl. GST)"


def _headers(see_quoted: bool, see_po: bool) -> list[str]:
    return [
        "PR no.", "PR date", "Required by", "Requester", "Department", "Purpose", "Project / charged to", "Line #",
        "Item code", "Item", "Qty", "Unit", "Line status", "Purchaser", "PR approval status", "PR approvers",
        "RFQ", "RFQ no.", "RFQ stage", "Sent to Accounts", "Vendor",
        QUOTED_RATE if see_quoted else QUOTED_RATE + _HIDDEN,
        "PO no.", "Tally PO no.", "PO date", "PO qty",
        PO_RATE if see_po else PO_RATE + _HIDDEN,
        PO_VALUE if see_po else "PO line value" + _HIDDEN,
        "PO uploaded", "PO uploaded by", "PO uploaded on", "PO approval status", "PO approvers", "Sent to store",
        "GRN", "GRN nos.", "Received qty", "Balance", "Closed short qty", "Current stage", "Days in stage", "PR link",
    ]


_DATE_HEADERS = ("PR date", "Required by", "Sent to Accounts", "PO date", "PO uploaded on", "Sent to store")
_WRAP_WIDTHS = {"Item": 34, "PR approvers": 46, "PO approvers": 46, "Project / charged to": 28, "Line status": 30,
                "Current stage": 32, "PR approval status": 32, "PO approval status": 32, "GRN nos.": 26, "Vendor": 28}


# ── parameters ──────────────────────────────────────────────────────────────

def resolve_window(date_from: date | None, date_to: date | None, today: date | None = None) -> tuple[date, date]:
    """The requested PR date window (default: the last 90 days), or 422 with the reason."""
    today = today or rdates.today_ist()
    end = date_to or today
    start = date_from or (end - timedelta(days=DEFAULT_DAYS))
    if start > end:
        raise HTTPException(status_code=422, detail=(
            f"'From' date {start:%d-%m-%Y} is after the 'To' date {end:%d-%m-%Y}. Pick a From date on or before the To date."))
    days = (end - start).days + 1
    if days > MAX_DAYS:
        raise HTTPException(status_code=422, detail=(
            f"The date range is {days} days long - the purchase tracking Excel covers at most {MAX_DAYS} days. "
            "Pick a shorter range (for example one financial year) and download again."))
    return start, end


def validate_filters(pr_status: str | None, line_state: str | None) -> None:
    if pr_status and pr_status not in PR_STATUS_CHOICES:
        raise HTTPException(status_code=422, detail=(
            f"'{pr_status}' is not a requisition status. Use one of: {', '.join(PR_STATUS_CHOICES)}."))
    if line_state and line_state not in LINE_STATES:
        raise HTTPException(status_code=422, detail=(
            f"'{line_state}' is not a line status. Use one of: {', '.join(LINE_STATES)}."))


# ── batch loading ───────────────────────────────────────────────────────────

def _chunks(ids: list[int]):
    for i in range(0, len(ids), _CHUNK):
        yield ids[i:i + _CHUNK]


def _names(db: Session, ids: set[int | None]) -> dict[int, str]:
    wanted = sorted(i for i in ids if i)
    out: dict[int, str] = {}
    for chunk in _chunks(wanted):
        for u in db.query(User).filter(User.id.in_(chunk)).all():
            out[u.id] = u.name or u.email
    return out


def _latest_requests(db: Session, entity_type: str, ids: list[int]) -> dict[int, ApprovalRequest]:
    """Latest approval request (with its steps) per entity id, in batches."""
    out: dict[int, ApprovalRequest] = {}
    for chunk in _chunks(ids):
        for r in (db.query(ApprovalRequest).options(selectinload(ApprovalRequest.steps))
                  .filter(ApprovalRequest.entity_type == entity_type, ApprovalRequest.entity_id.in_(chunk))
                  .order_by(ApprovalRequest.id).all()):
            out[r.entity_id] = r  # ascending id: the latest wins
    return out


@dataclass
class _Data:
    prs: list[P2PRequest]
    progress: dict[int, dict[int, LineProgress]]
    po_lines: dict[int, list[tuple[P2PPurchaseOrderItem, P2PPurchaseOrder]]]
    infos: dict[int, PoInfo]
    pr_req: dict[int, ApprovalRequest]
    po_req: dict[int, ApprovalRequest]
    received: dict[int, float] = field(default_factory=dict)          # po_item_id -> received (accepted kept / on receipt)
    grn_nos: dict[int, list[str]] = field(default_factory=dict)       # po_item_id -> GRN numbers
    last_receipt: dict[int, date] = field(default_factory=dict)       # po_item_id -> latest receipt date
    rfq_of_line: dict[int, RFQ] = field(default_factory=dict)
    rfqs: dict[int, RFQ] = field(default_factory=dict)
    awarded: dict[int, list[tuple[VendorQuotationItem, VendorQuotation]]] = field(default_factory=dict)
    vqi: dict[int, VendorQuotationItem] = field(default_factory=dict)
    handoff: dict[tuple[int, int], RFQVendorHandoff] = field(default_factory=dict)
    names: dict[int, str] = field(default_factory=dict)


def _net_rate(qi: VendorQuotationItem | None) -> float | None:
    if qi is None or qi.unit_price is None:
        return None
    return round((qi.unit_price or 0.0) * (1 - (qi.discount_pct or 0.0) / 100), 4)


def _load(db: Session, prs: list[P2PRequest]) -> _Data:
    pr_ids = [pr.id for pr in prs]
    lines = [i for pr in prs for i in pr.items]
    line_ids = [i.id for i in lines]
    legacy = {pr.id: _legacy_line_map(pr) for pr in prs}

    progress = line_progress_many(db, prs)

    # Live PO lines, placed on their requisition line (pr_item_id; older lines by item id, like line_progress).
    po_lines: dict[int, list[tuple[P2PPurchaseOrderItem, P2PPurchaseOrder]]] = {}
    pos: dict[int, P2PPurchaseOrder] = {}
    for chunk in _chunks(pr_ids):
        for it, po in (db.query(P2PPurchaseOrderItem, P2PPurchaseOrder)
                       .join(P2PPurchaseOrder, P2PPurchaseOrder.id == P2PPurchaseOrderItem.purchase_order_id)
                       .filter(P2PPurchaseOrder.p2p_request_id.in_(chunk), P2PPurchaseOrder.status != "cancelled")
                       .order_by(P2PPurchaseOrder.id, P2PPurchaseOrderItem.id).all()):
            lid = it.pr_item_id or legacy.get(po.p2p_request_id, {}).get(it.store_item_id or 0)
            if lid:
                po_lines.setdefault(lid, []).append((it, po))
                pos[po.id] = po
    infos = load_infos(db, list(pos.values())) if pos else {}
    data = _Data(prs=prs, progress=progress, po_lines=po_lines, infos=infos,
                 pr_req=_latest_requests(db, PR_ENTITY, pr_ids), po_req=_latest_requests(db, PO_ENTITY, list(pos)))

    # Goods received per PO line (same rule as line_progress: kept accepted once decided, else what was received).
    po_item_ids = [it.id for pairs in po_lines.values() for it, _ in pairs]
    for chunk in _chunks(po_item_ids):
        for g, grn in (db.query(P2PGoodsReceiptItem, P2PGoodsReceipt)
                       .join(P2PGoodsReceipt, P2PGoodsReceipt.id == P2PGoodsReceiptItem.goods_receipt_id)
                       .filter(P2PGoodsReceiptItem.po_item_id.in_(chunk), P2PGoodsReceipt.status != "reversed")
                       .order_by(P2PGoodsReceipt.id).all()):
            if g.quality_status in ("passed", "failed", "partial"):
                qty = max((g.accepted_quantity or 0) - (g.returned_quantity or 0), 0.0)
            else:
                qty = g.received_quantity or 0.0
            data.received[g.po_item_id] = data.received.get(g.po_item_id, 0.0) + qty
            nos = data.grn_nos.setdefault(g.po_item_id, [])
            if grn.grn_number not in nos:
                nos.append(grn.grn_number)
            if grn.received_date and (g.po_item_id not in data.last_receipt or grn.received_date > data.last_receipt[g.po_item_id]):
                data.last_receipt[g.po_item_id] = grn.received_date
        for ses_item, qty in (db.query(P2PServiceEntry.po_item_id, P2PServiceEntry.quantity)
                              .filter(P2PServiceEntry.po_item_id.in_(chunk), P2PServiceEntry.status == "accepted").all()):
            data.received[ses_item] = data.received.get(ses_item, 0.0) + (qty or 0.0)

    # RFQs on the lines (Before-PO plumbing is not an RFQ), awarded quote lines, quote lines the POs name.
    for chunk in _chunks(line_ids):
        for line_id, rfq in (db.query(RFQItem.pr_item_id, RFQ).join(RFQ, RFQ.id == RFQItem.rfq_id)
                             .filter(RFQItem.pr_item_id.in_(chunk), RFQItem.withdrawn_at.is_(None),
                                     or_(RFQ.source.is_(None), RFQ.source != "before_po"))
                             .order_by(RFQ.id).all()):
            data.rfq_of_line[line_id] = rfq  # ascending id: the newest RFQ of the line wins
            data.rfqs[rfq.id] = rfq
        for qi, vq in (db.query(VendorQuotationItem, VendorQuotation)
                       .join(VendorQuotation, VendorQuotation.id == VendorQuotationItem.vendor_quotation_id)
                       .filter(VendorQuotationItem.pr_item_id.in_(chunk), VendorQuotationItem.awarded_qty > 0)
                       .order_by(VendorQuotationItem.id).all()):
            data.awarded.setdefault(qi.pr_item_id, []).append((qi, vq))
            data.vqi[qi.id] = qi
    missing_vqi = sorted({it.vendor_quotation_item_id for pairs in po_lines.values() for it, _ in pairs
                          if it.vendor_quotation_item_id and it.vendor_quotation_item_id not in data.vqi})
    for chunk in _chunks(missing_vqi):
        for qi in db.query(VendorQuotationItem).filter(VendorQuotationItem.id.in_(chunk)).all():
            data.vqi[qi.id] = qi
    po_rfq_ids = sorted({po.rfq_id for po in pos.values() if po.rfq_id and po.rfq_id not in data.rfqs})
    for chunk in _chunks(po_rfq_ids):
        for rfq in db.query(RFQ).filter(RFQ.id.in_(chunk)).all():
            data.rfqs[rfq.id] = rfq

    # Send to Accounts: the live handoff of (RFQ, vendor quotation), else the latest withdrawn one.
    rfq_ids = sorted(data.rfqs)
    for chunk in _chunks(rfq_ids):
        for h in (db.query(RFQVendorHandoff).filter(RFQVendorHandoff.rfq_id.in_(chunk))
                  .order_by(RFQVendorHandoff.id).all()):
            key = (h.rfq_id, h.vendor_quotation_id)
            held = data.handoff.get(key)
            if held is None or held.withdrawn_at is not None or h.withdrawn_at is None:
                data.handoff[key] = h

    steps = [s for r in (*data.pr_req.values(), *data.po_req.values()) for s in r.steps]
    people: set[int | None] = {pr.requested_by_id for pr in prs} | {pr.assigned_buyer_id for pr in prs}
    people |= {i.buyer_id for i in lines} | {r.buyer_id for r in data.rfqs.values()}
    people |= {po.created_by_id for po in pos.values()} | {po.document_uploaded_by_id for po in pos.values()}
    people |= {s.approver_id for s in steps} | {s.decided_by_id for s in steps}
    data.names = _names(db, people)
    return data


# ── row building ────────────────────────────────────────────────────────────

def _d(value: datetime | date | None) -> date | None:
    return rdates.ist_date(value)


def _approvers_text(req: ApprovalRequest | None, names: dict[int, str]) -> str:
    if req is None:
        return ""
    parts = []
    for s in req.steps:
        who = names.get(s.decided_by_id or 0) or names.get(s.approver_id or 0) or s.stage_name
        when = _d(s.decided_at)
        if s.status == "approved":
            parts.append(f"{who} - Approved {rdates.fmt(when)}" if when else f"{who} - Approved")
        elif s.status == "rejected":
            parts.append(f"{who} - Rejected {rdates.fmt(when)}" if when else f"{who} - Rejected")
        elif s.status == "returned":
            parts.append(f"{who} - Returned {rdates.fmt(when)}" if when else f"{who} - Returned")
        elif s.status in ("pending", "waiting"):
            parts.append(f"{who} - Pending")
    return "; ".join(parts)


def _waiting_on(req: ApprovalRequest, names: dict[int, str]) -> str:
    who = [names.get(s.approver_id or 0) or s.stage_name for s in req.steps if s.status == "pending"]
    return ", ".join(dict.fromkeys(who))


def _request_status(req: ApprovalRequest | None, names: dict[int, str]) -> str:
    if req is None:
        return ""
    if req.status == "pending":
        waiting = _waiting_on(req, names)
        return f"In approval - waiting on {waiting}" if waiting else "In approval"
    if req.status == "cancelled":
        return "Withdrawn"
    done = _d(req.completed_at)
    label = {"approved": "Approved", "rejected": "Rejected", "returned": "Returned for changes"}.get(req.status, req.status.title())
    return f"{label} {rdates.fmt(done)}" if done else label


def _pr_approval_status(pr: P2PRequest, req: ApprovalRequest | None, names: dict[int, str]) -> str:
    if req is not None:
        return _request_status(req, names)
    if pr.status in ("submitted", "returned", "rejected", "cancelled"):
        return {"submitted": "In approval", "returned": "Returned for changes", "rejected": "Rejected",
                "cancelled": "Cancelled"}[pr.status]
    done = _d(pr.approved_at)
    return f"Approved {rdates.fmt(done)}" if done else "Approved"


def _po_approval_status(po: P2PPurchaseOrder, info: PoInfo, req: ApprovalRequest | None, names: dict[int, str]) -> str:
    if po.status == "draft":
        return "Not sent for approval"
    if req is not None:
        return _request_status(req, names)
    if po.source in EXTERNAL_PO_SOURCES:
        return "Approved outside the portal"
    return "Approved (before approval workflows)" if info.released else "Waiting for approval"


def _rfq_stage_label(rfq: RFQ) -> str:
    if rfq.stage:
        return RFQ_STAGE_LABELS.get(rfq.stage, rfq.stage)
    return "Draft" if rfq.status == "draft" else "Legacy RFQ (purchaser uploads the PO)"


@dataclass
class _Row:
    line_id: int
    line_state: str
    buyer_id: int | None
    vendor_ids: set[int]
    cells: list
    pr_id: int
    buyer_name: str
    state_label: str
    link: str = ""
    flags: set[str] = field(default_factory=set)
    short_closed: bool = False


def _build_rows(data: _Data, user_see_quoted: bool, user_see_po: bool, today: date) -> list[_Row]:
    names = data.names
    rows: list[_Row] = []
    base = settings.FRONTEND_URL.rstrip("/")
    for pr in data.prs:
        pr_req = data.pr_req.get(pr.id)
        pr_status_text = _pr_approval_status(pr, pr_req, names)
        pr_approvers = _approvers_text(pr_req, names)
        link = f"{base}/dashboard/p2p/{encode_ref(pr.id)}"
        purpose = P2P_PURPOSES.get(pr.purpose or "", "") if pr.purpose else ""
        for n, line in enumerate(pr.items, start=1):
            lp = data.progress.get(pr.id, {}).get(line.id)
            state = _PR_STATUS_TO_STATE.get(pr.status) or (lp.state if lp else "awaiting_stock_decision")
            state_label = _REQUISITION_STATES.get(state) or (lp.state_label if lp else STATE_LABELS.get(state, state))
            pairs = data.po_lines.get(line.id, [])
            awarded = data.awarded.get(line.id, [])
            line_rfq = data.rfq_of_line.get(line.id)

            def common(rfq: RFQ | None) -> tuple[list, int | None]:
                buyer = (rfq.buyer_id if rfq else None) or line.buyer_id or pr.assigned_buyer_id
                head = [
                    pr.p2p_number, pr.request_date, pr.required_date, names.get(pr.requested_by_id or 0, ""),
                    pr.department or "", purpose, pr.project_label or "", n, line.item_code or "", line.item_name,
                    line.quantity, line.unit or "", state_label, names.get(buyer or 0, "Not assigned"),
                    pr_status_text, pr_approvers,
                    "Yes" if rfq else "No", rfq.rfq_number if rfq else "", _rfq_stage_label(rfq) if rfq else "",
                ]
                return head, buyer

            if not pairs:
                head, buyer = common(line_rfq)
                handoffs = [h for qi, vq in awarded if (h := data.handoff.get((vq.rfq_id, vq.id))) is not None and h.withdrawn_at is None]
                sent = _d(handoffs[0].sent_at) if handoffs else None
                vendors = list(dict.fromkeys(vq.vendor_name for _, vq in awarded))
                rate = _net_rate(awarded[0][0]) if len(awarded) == 1 else None
                if handoffs:
                    stage_text = "With Accounts - PO not uploaded yet"
                    since = _d(handoffs[0].sent_at)
                elif awarded:
                    stage_text, since = state_label, _d(awarded[0][0].awarded_at)
                else:
                    stage_text = state_label
                    since = _d(line_rfq.locked_at) if (state == "quoting" and line_rfq and line_rfq.locked_at) else (_d(pr.approved_at) or _d(pr.created_at))
                days = None if state in _TERMINAL or since is None else max((today - since).days, 0)
                cells = head + [
                    sent, "; ".join(vendors), rate if (user_see_quoted and rate is not None) else None,
                    "", "", None, None, None, None, "No", "", None, "", "", None,
                    "No", "", None, None, None, stage_text, days, "Open PR",
                ]
                row = _Row(line.id, state, buyer, {vq.vendor_id for _, vq in awarded if vq.vendor_id}, cells, pr.id,
                           names.get(buyer or 0, "Not assigned"), state_label, link)
                if line_rfq:
                    row.flags.add("rfq")
                if handoffs:
                    row.flags.add("accounts")
                row.short_closed = state == "short_closed"
                rows.append(row)
                continue

            for it, po in pairs:
                info = data.infos[po.id]
                rfq = data.rfqs.get(po.rfq_id) if po.rfq_id else None
                if rfq is not None and rfq.source == "before_po":
                    rfq = None
                rfq = rfq or line_rfq
                head, buyer = common(rfq)
                req = data.po_req.get(po.id)
                qi = data.vqi.get(it.vendor_quotation_item_id or 0)
                if qi is None:  # an older PO line that did not name its quote line: the awarded quote of its vendor
                    qi = next((a for a, vq in awarded if vq.id == po.vendor_quotation_id), None)
                quoted = _net_rate(qi)
                handoff = data.handoff.get((po.rfq_id, po.vendor_quotation_id)) if (po.rfq_id and po.vendor_quotation_id) else None
                if handoff is None and rfq is not None and po.vendor_quotation_id:
                    handoff = data.handoff.get((rfq.id, po.vendor_quotation_id))
                sent_accounts = _d(handoff.sent_at) if handoff else None
                uploaded = po.document_uploaded_at is not None
                uploader = names.get(po.document_uploaded_by_id or po.created_by_id or 0, "")
                if po.store_release_required:
                    to_store = _d(po.released_to_store_at)
                elif info.released:
                    to_store = _d(req.completed_at) if req is not None and req.completed_at else po.po_date
                else:
                    to_store = None
                received = round(data.received.get(it.id, 0.0), 6)
                ordered = it.quantity or 0.0
                short = round(it.closed_short_qty or 0.0, 6)
                grn_nos = data.grn_nos.get(it.id, [])
                grn = "Full" if (received + _EPS >= ordered and received > 0) else ("Partial" if (received > 0 or grn_nos) else "No")
                balance = round(max(ordered - received - short, 0.0), 6)
                stage_label = PO_STAGE_LABELS[info.stage]
                if info.stage == "draft":
                    since = _d(po.created_at)
                elif info.stage == "returned":  # sent back by the approvers: the wait is on the buyer / Accounts since then
                    since = _d(po.updated_at)
                elif info.stage == "buyer_terms":  # the buyer has had it since Accounts' upload (the corrected upload after a return)
                    since = _d(po.document_uploaded_at) or _d(po.updated_at)
                elif info.stage == "reupload":  # Accounts have had it since the approver returned it
                    since = _d(req.completed_at) if req is not None and req.completed_at else _d(po.updated_at)
                elif info.stage == "in_approval":
                    since = _d(req.submitted_at) if req is not None else _d(po.updated_at)
                elif info.stage == "approved":
                    since = _d(req.completed_at) if req is not None and req.completed_at else _d(po.updated_at)
                elif info.stage in ("short_closed", "closed") and po.closed_at is not None:
                    since = _d(po.closed_at)
                elif info.stage in ("partly_received", "received") and it.id in data.last_receipt:
                    since = data.last_receipt[it.id]
                else:
                    since = to_store or _d(po.po_date)
                days = None if info.stage in _TERMINAL or since is None else max((today - since).days, 0)
                price = it.unit_price
                cells = head + [
                    sent_accounts, po.vendor_name or "", quoted if (user_see_quoted and quoted is not None) else None,
                    po.po_number, po.external_ref or "", po.po_date, ordered,
                    price if (user_see_po and price is not None) else None,
                    round(ordered * price, 2) if (user_see_po and price is not None) else None,
                    "Yes" if uploaded else "No", uploader if uploaded else "", _d(po.document_uploaded_at),
                    _po_approval_status(po, info, req, names), _approvers_text(req, names), to_store,
                    grn, ", ".join(grn_nos), received if (received or grn_nos) else None, balance, short or None,
                    stage_label, days, "Open PR",
                ]
                row = _Row(line.id, state, buyer, {po.vendor_id} if po.vendor_id else set(), cells, pr.id,
                           names.get(buyer or 0, "Not assigned"), state_label, link)
                row.flags.add("po")
                if rfq:
                    row.flags.add("rfq")
                if handoff is not None and handoff.withdrawn_at is None:
                    row.flags.add("accounts")
                if uploaded:
                    row.flags.add("po_uploaded")
                if info.released:
                    row.flags.add("po_approved")
                if to_store is not None:
                    row.flags.add("store")
                if grn == "Full":
                    row.flags.add("grn")
                row.short_closed = short > _EPS or info.stage == "short_closed" or state == "short_closed"
                rows.append(row)
    return rows


# ── workbook ────────────────────────────────────────────────────────────────

def _summary_tables(ws, start_row: int, by_status: list[tuple[str, int]], by_buyer: list[tuple[str, int]]) -> None:
    """Two small tables under the scorecard: lines by line status (columns A-B) and by buyer (D-E)."""
    from openpyxl.styles import PatternFill

    from app.modules.p2p.routes.mis import _BRAND, _CELL_BORDER, _HEADER_FONT, _argb

    fill = PatternFill(start_color=_argb(_BRAND), end_color=_argb(_BRAND), fill_type="solid")
    for col, (title, label_head), data in ((1, ("By line status", "Line status"), by_status), (4, ("By purchaser", "Purchaser"), by_buyer)):
        ws.cell(row=start_row - 1, column=col, value=title).font = Font(bold=True, size=12)
        for c, label in enumerate((label_head, "Lines"), start=col):
            cell = ws.cell(row=start_row, column=c, value=label)
            cell.fill, cell.font, cell.border = fill, _HEADER_FONT, _CELL_BORDER
            cell.alignment = Alignment(horizontal="center")
        for i, (label, count) in enumerate(data, start=1):
            a = ws.cell(row=start_row + i, column=col, value=safe_cell(label))  # a buyer's name starting with = + - @ stays text
            b = ws.cell(row=start_row + i, column=col + 1, value=count)
            a.border = b.border = _CELL_BORDER
            a.alignment = Alignment(wrap_text=True, vertical="top")


def build_workbook(
    db: Session, user: User, *, date_from: date | None = None, date_to: date | None = None,
    pr_status: str | None = None, line_state: str | None = None, buyer_id: int | None = None,
    vendor_id: int | None = None, today: date | None = None,
) -> tuple[BytesIO, str]:
    """(xlsx bytes, file name) of the purchase tracking Excel for `user`, or HTTPException 422 with the reason."""
    from app.modules.p2p.routes.mis import _write_kpi_sheet, _write_sheet

    validate_filters(pr_status, line_state)
    start, end = resolve_window(date_from, date_to, today)
    today = today or rdates.today_ist()
    start_dt, end_dt = rdates.bounds(start, end)
    see_quoted = sees_prices_strict(user, "rfq")
    see_po = sees_prices_strict(user, "purchase_orders")

    query = (db.query(P2PRequest).options(selectinload(P2PRequest.items).selectinload(P2PRequestItem.store_item))
             .filter(P2PRequest.created_at >= start_dt, P2PRequest.created_at < end_dt, P2PRequest.status != "draft"))
    query = scope_prs(query, db, user)  # only the requisitions in the viewer's data scope
    if pr_status:
        query = query.filter(P2PRequest.status == pr_status)
    prs = query.order_by(P2PRequest.p2p_number.asc()).all()
    raw_lines = sum(len(pr.items) for pr in prs)
    if raw_lines > _MAX_RAW_LINES:
        raise HTTPException(status_code=422, detail=(
            f"{raw_lines:,} requisition lines fall in {rdates.fmt(start)} to {rdates.fmt(end)} - too many for one Excel "
            f"(the limit is {MAX_ROWS:,} rows). Pick a shorter date range or a requisition status and download again."))

    data = _load(db, prs)
    rows = _build_rows(data, see_quoted, see_po, today)
    if line_state:
        rows = [r for r in rows if r.line_state == line_state]
    if buyer_id is not None:
        rows = [r for r in rows if r.buyer_id == buyer_id]
    if vendor_id is not None:
        rows = [r for r in rows if vendor_id in r.vendor_ids]
    if len(rows) > MAX_ROWS:
        raise HTTPException(status_code=422, detail=(
            f"{len(rows):,} rows match - one purchase tracking Excel holds at most {MAX_ROWS:,}. "
            "Pick a shorter date range, or narrow it with a purchaser, vendor, requisition status or line status, and download again."))

    headers = _headers(see_quoted, see_po)
    subtitle = (f"Requisitions raised {rdates.fmt(start)} to {rdates.fmt(end)} - {len(rows):,} rows (one per requisition line x PO) - "
                f"generated {datetime.now(rdates.IST):%d-%m-%Y %H:%M IST}")
    title = "Premnathrail - Purchase tracking"

    # Counts are per requisition line (a line on two POs counts once).
    first_row: dict[int, _Row] = {}
    flags: dict[int, set[str]] = {}
    short_lines: set[int] = set()
    for r in rows:
        first_row.setdefault(r.line_id, r)
        flags.setdefault(r.line_id, set()).update(r.flags)
        if r.short_closed:
            short_lines.add(r.line_id)

    def count(flag: str) -> int:
        return sum(1 for f in flags.values() if flag in f)

    wb = Workbook()
    kpis = [
        ("Requisition lines", len(first_row)), ("With RFQ", count("rfq")), ("Sent to Accounts", count("accounts")),
        ("PO uploaded", count("po_uploaded")), ("PO approved", count("po_approved")), ("Sent to store", count("store")),
        ("Goods received in full", count("grn")), ("Closed short", len(short_lines)),
    ]
    last = _write_kpi_sheet(wb, subtitle, kpis, title=title)
    by_status: dict[str, int] = {}
    by_buyer: dict[str, int] = {}
    for r in first_row.values():
        by_status[r.state_label] = by_status.get(r.state_label, 0) + 1
        by_buyer[r.buyer_name] = by_buyer.get(r.buyer_name, 0) + 1
    _summary_tables(
        wb["Summary"], last + 4,
        sorted(by_status.items(), key=lambda kv: (-kv[1], kv[0])), sorted(by_buyer.items(), key=lambda kv: (-kv[1], kv[0])))

    ws, header_row, _, n_rows = _write_sheet(wb, "Purchase tracking", subtitle, headers, [r.cells for r in rows], title=title)
    for header in _DATE_HEADERS:
        col = headers.index(header) + 1
        for rr in range(header_row + 1, header_row + 1 + n_rows):
            ws.cell(row=rr, column=col).number_format = "DD-MM-YYYY"
    for header, width in _WRAP_WIDTHS.items():
        col = headers.index(header) + 1
        ws.column_dimensions[get_column_letter(col)].width = width
        for rr in range(header_row + 1, header_row + 1 + n_rows):
            ws.cell(row=rr, column=col).alignment = Alignment(wrap_text=True, vertical="top")
    link_col = headers.index("PR link") + 1
    link_font = Font(size=10.5, color="FF2563EB", underline="single")
    for rr, r in enumerate(rows, start=header_row + 1):
        cell = ws.cell(row=rr, column=link_col)
        cell.hyperlink = r.link
        cell.font = link_font

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf, f"purchase-tracking_{start.isoformat()}_{end.isoformat()}.xlsx"
