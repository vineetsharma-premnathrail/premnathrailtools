"""Purchase Order tracking: the lifecycle stage of every PO, in batches.

A PO's own `status` is not enough to say where it stands: submitting a PO for
approval already sets it to "issued", the requisition is what gets closed or
short-closed (the PO keeps "partially_fulfilled"), and "released" is decided by
the approval engine. This module turns those facts into ONE stage per PO — only
states the backend really has, never an invented one:

    awaiting_po      a vendor sent to Accounts that has no PO yet (not a PO: a row of its own, kind "awaiting_po")
    draft            being prepared by Purchase / Accounts
    returned         the approvers sent the PO back for changes (it is a draft again)
    buyer_terms      Accounts uploaded the Tally PO; the buyer adds the two terms pages and sends it for approval
    reupload         the approvers found a mistake in the Tally PO itself: Accounts upload a corrected one
    in_approval      sent for approval, final approval not given yet
    approved         Accounts PO with its final approval, not yet sent to the store
                     ("Move to GRN" pending) — nothing can be received yet
    with_vendor      released, nothing delivered yet
    partly_received  released, part of the quantity delivered
    received         released, everything delivered (requisition still open)
    short_closed     requisition closed with a balance, or Accounts closed the PO
                     with a balance — the vendor won't supply it; the balance is written off
    closed           everything delivered and the requisition (or the PO) closed
    rejected         the approvers rejected the PO (it is cancelled and its quantity is free for another PO)
    cancelled        cancelled by the user (or taken back with the vendor)

`stage_of` is the pure rule; `stages_for` / `load_infos` apply it to many POs
with a fixed number of queries (same release rule as po_split.po_is_released).
Only `with_vendor` and `partly_received` are still awaited from the vendor —
only those can be overdue, count in open value, or get a reminder."""
from __future__ import annotations

from app.modules.p2p.po_ref import tally_no
from app.core.like import like_escape
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, aliased, selectinload

from app.core.record_ref import encode_ref
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.p2p.po_split import _LEGACY_RELEASED_PR_STATUSES, EXTERNAL_PO_SOURCES, PO_ENTITY
from app.modules.store.models.item import StoreItem

STAGES: dict[str, str] = {
    "awaiting_po": "Awaiting PO (with Accounts)",
    "draft": "Draft",
    "returned": "Returned for changes",
    "buyer_terms": "Waiting for purchaser's terms",
    "reupload": "Returned - Accounts to upload a corrected Tally PO",
    "in_approval": "In approval",
    "approved": "Approved - not yet sent to store",
    "with_vendor": "With vendor",
    "partly_received": "Partly received",
    "received": "Received",
    "short_closed": "Short-closed",
    "closed": "Closed",
    "rejected": "Rejected",
    "cancelled": "Cancelled",
}
# Stages where the vendor still owes goods. "approved" (an Accounts PO not yet moved to the store) is
# deliberately absent: the order has not gone out yet, so it is never overdue and never chased.
OPEN_STAGES = ("with_vendor", "partly_received")
# Stages of a PO that has its final approval.
RELEASED_STAGES = ("with_vendor", "partly_received", "received", "short_closed", "closed")
# A requisition in these states will never receive more goods.
DEAD_PR_STATUSES = ("closed", "cancelled", "rejected")
DUE_SOON_DAYS = 7
_EPS = 1e-9
_CHUNK = 500


def stage_of(po_status: str, released: bool, pr_status: str | None, *, store_pending: bool = False,
             closed: bool = False, short: bool = False, approval: str | None = None, waiting_on: str | None = None) -> str:
    """The tracking stage from the PO's status, whether it is released and its
    requisition's status.

    store_pending: an Accounts PO (store_release_required) that is approved but not yet moved to the store.
    closed / short: Accounts closed the PO (closed_at set); short = it was closed with a written-off balance.
    approval: status of the PO's latest approval request - a cancelled PO whose approval was rejected is "rejected", a draft PO whose
    approval was returned is "returned"; None / anything else leaves them "cancelled" / "draft".
    waiting_on: a draft PO that Accounts uploaded waits for 'buyer_terms' (the buyer adds the terms pages) or 'accounts_reupload'
    (the Tally PO itself was returned as wrong); it is read before "returned"."""
    if po_status == "cancelled":
        return "rejected" if approval == "rejected" else "cancelled"
    if po_status == "draft":
        if waiting_on == "buyer_terms":
            return "buyer_terms"
        if waiting_on == "accounts_reupload":
            return "reupload"
        return "returned" if approval == "returned" else "draft"
    if not released:
        return "in_approval"
    if closed:
        return "short_closed" if short else "closed"
    if store_pending:
        return "approved"
    pr_closed = pr_status == "closed"
    if po_status == "fulfilled":
        return "closed" if pr_closed else "received"
    if pr_closed:
        return "short_closed"
    if po_status == "partially_fulfilled":
        return "partly_received"
    return "with_vendor"


@dataclass
class PoInfo:
    po: P2PPurchaseOrder
    pr: P2PRequest | None
    released: bool
    stage: str
    approval: str | None = None  # status of the latest approval request (None = the PO never went to approval)


def _chunks(ids: list[int]):
    for i in range(0, len(ids), _CHUNK):
        yield ids[i:i + _CHUNK]


def _approval_status_by_po(db: Session, po_ids: list[int]) -> dict[int, str]:
    """Status of each PO's latest approval request (POs without one are absent)."""
    from app.modules.organization.models.approval import ApprovalRequest

    out: dict[int, str] = {}
    for chunk in _chunks(po_ids):
        rows = (db.query(ApprovalRequest.entity_id, ApprovalRequest.status)
                .filter(ApprovalRequest.entity_type == PO_ENTITY, ApprovalRequest.entity_id.in_(chunk))
                .order_by(ApprovalRequest.id).all())
        for entity_id, status in rows:  # ascending id: the latest request wins
            out[entity_id] = status
    return out


def _short_closed_po_ids(db: Session, po_ids: list[int]) -> set[int]:
    """Of the given POs, the ones that were closed with a written-off balance (a line has closed_short_qty > 0)."""
    out: set[int] = set()
    for chunk in _chunks(po_ids):
        rows = (db.query(P2PPurchaseOrderItem.purchase_order_id)
                .filter(P2PPurchaseOrderItem.purchase_order_id.in_(chunk), P2PPurchaseOrderItem.closed_short_qty > _EPS)
                .distinct().all())
        out.update(pid for (pid,) in rows)
    return out


def load_infos(db: Session, pos: list[P2PPurchaseOrder]) -> dict[int, PoInfo]:
    """PoInfo for every PO — approval requests, requisitions and short-close flags loaded in batches."""
    ids = [po.id for po in pos]
    approvals = _approval_status_by_po(db, ids)
    short_ids = _short_closed_po_ids(db, [po.id for po in pos if po.closed_at is not None])
    pr_ids = list({po.p2p_request_id for po in pos if po.p2p_request_id})
    prs: dict[int, P2PRequest] = {}
    for chunk in _chunks(pr_ids):
        for pr in db.query(P2PRequest).options(selectinload(P2PRequest.po_approvers)).filter(P2PRequest.id.in_(chunk)).all():
            prs[pr.id] = pr
    out: dict[int, PoInfo] = {}
    for po in pos:
        pr = prs.get(po.p2p_request_id) if po.p2p_request_id else None
        if po.status in ("draft", "cancelled"):
            released = False
        elif po.source in EXTERNAL_PO_SOURCES:
            released = True
        elif po.id in approvals:
            released = approvals[po.id] == "approved"
        else:  # approved before the approval engine: the requisition's status tells
            released = bool(pr is not None and pr.status in _LEGACY_RELEASED_PR_STATUSES and not pr.pending_po_approval_roles)
        store_pending = bool(po.store_release_required and po.released_to_store_at is None)
        out[po.id] = PoInfo(po, pr, released, stage_of(
            po.status, released, pr.status if pr else None, store_pending=store_pending,
            closed=po.closed_at is not None, short=po.id in short_ids, approval=approvals.get(po.id),
            waiting_on=getattr(po, "waiting_on", None)),
            approvals.get(po.id))
    return out


def stages_for(db: Session, pos: list[P2PPurchaseOrder]) -> dict[int, str]:
    return {pid: info.stage for pid, info in load_infos(db, pos).items()}


def _natural(code: str | None):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", code or "")]


def _progress(db: Session, pos: list[P2PPurchaseOrder], today: date) -> dict[int, dict]:
    """Per PO: lines, value, delivered share and open value, from its lines' GRNs / service entries."""
    from app.modules.p2p.routes.po_reports import item_lines

    if not pos:
        return {}
    by_id = {po.id: po for po in pos}
    pairs: list = []
    for chunk in _chunks(list(by_id)):
        pairs += (db.query(P2PPurchaseOrderItem).options(selectinload(P2PPurchaseOrderItem.store_item))
                  .filter(P2PPurchaseOrderItem.purchase_order_id.in_(chunk)).order_by(P2PPurchaseOrderItem.id).all())
    lines = item_lines(db, [(it, by_id[it.purchase_order_id]) for it in pairs], today)
    last_receipt = _last_receipt_dates(db, list(by_id))
    out: dict[int, dict] = {}
    for r in lines:
        p = out.setdefault(r["po_id"], {"lines": 0, "lines_complete": 0, "units": set(), "ordered_qty": 0.0, "delivered_qty": 0.0,
                                        "open_qty": 0.0, "open_value": 0.0, "value": 0.0, "share": 0.0, "weight": 0.0,
                                        "invoiced_qty": 0.0, "to_invoice_qty": 0.0, "all_ordered_billed": True,
                                        "all_delivered_billed": True})
        p["lines"] += 1
        p["units"].add((r["unit"] or "").strip())
        ordered, delivered = r["ordered_qty"] or 0.0, r["delivered_qty"]
        if r["open_qty"] <= _EPS:
            p["lines_complete"] += 1
        p["ordered_qty"] += ordered
        p["delivered_qty"] += min(delivered, ordered)
        p["open_qty"] += r["open_qty"]
        p["open_value"] += r["open_value"]
        p["invoiced_qty"] += r["invoiced_qty"]
        p["to_invoice_qty"] += r["to_invoice_qty"]
        p["all_ordered_billed"] = p["all_ordered_billed"] and r["invoiced_qty"] >= ordered - _EPS
        p["all_delivered_billed"] = p["all_delivered_billed"] and r["invoiced_qty"] >= delivered - _EPS
        line_value = ordered * (r["unit_price"] or 0.0)
        p["value"] += line_value
        # Share delivered, weighted by line value (equal weight when nothing is priced).
        weight = line_value if line_value > 0 else 1e-6
        p["share"] += weight * (min(delivered / ordered, 1.0) if ordered > 0 else 1.0)
        p["weight"] += weight
    for pid, p in out.items():
        p["received_pct"] = round(100.0 * p["share"] / p["weight"], 1) if p["weight"] else 0.0
        units = p.pop("units")
        p["unit"] = next(iter(units)) if len(units) == 1 else None
        for k in ("share", "weight"):
            p.pop(k)
        p["open_value"] = round(p["open_value"], 2)
        p["invoiced_qty"] = round(p["invoiced_qty"], 6)
        p["to_invoice_qty"] = round(p["to_invoice_qty"], 6)
        p["last_receipt_date"] = last_receipt.get(pid)
    return out


def _last_receipt_dates(db: Session, po_ids: list[int]) -> dict[int, date]:
    from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt

    out: dict[int, date] = {}
    for chunk in _chunks(po_ids):
        rows = (db.query(P2PGoodsReceipt.purchase_order_id, func.max(P2PGoodsReceipt.received_date))
                .filter(P2PGoodsReceipt.purchase_order_id.in_(chunk), P2PGoodsReceipt.status != "reversed")
                .group_by(P2PGoodsReceipt.purchase_order_id).all())
        out.update({pid: d for pid, d in rows if d})
    return out


def _names(db: Session, user_ids: set[int | None]) -> dict[int, str]:
    from app.modules.main.models.user import User

    ids = [i for i in user_ids if i]
    out: dict[int, str] = {}
    for chunk in _chunks(ids):
        for u in db.query(User).filter(User.id.in_(chunk)).all():
            out[u.id] = u.name or u.email
    return out


def _purpose_label(code: str | None) -> str | None:
    from app.modules.p2p.models.p2p_request import P2P_PURPOSES

    return P2P_PURPOSES.get(code) if code else None


SORTS = ("code", "urgency", "due", "date", "vendor", "stage", "value", "progress")
BILL_STATUSES = ("not_billed", "part_billed", "billed", "received_not_billed")
# Stages where a vendor bill can sensibly exist: the PO has its final approval. Any other PO has bill_status null.
_BILLABLE_STAGES = ("approved",) + RELEASED_STAGES


def bill_status_of(stage: str, p: dict | None) -> str | None:
    """Where Accounts stands on billing a PO, in quantities only (never amounts). `p` is the PO's `_progress` entry.

    Quantities per line (po_reports.item_lines): delivered = accepted minus returned once inspected, or received while
    still in inspection, plus accepted service entries; invoiced = on vendor invoices that are not cancelled;
    to invoice = delivered minus invoiced, never below 0.

      null                 the PO has no final approval yet (draft, in approval, returned, rejected, cancelled, ...) or no lines.
      not_billed           nothing invoiced and nothing delivered yet - there is nothing to bill.
      received_not_billed  goods delivered but NOTHING invoiced against the PO yet (invoiced 0, to invoice above 0).
      part_billed          something is invoiced but the PO is not fully billed: some delivered goods still to invoice, or
                           ordered goods not yet delivered / invoiced.
      billed               every line is invoiced for its full ordered quantity; for a short-closed or closed PO, for what
                           was actually delivered (the written-off balance is never billed).
    """
    if p is None or stage not in _BILLABLE_STAGES:
        return None
    if p["invoiced_qty"] <= _EPS:
        return "received_not_billed" if p["to_invoice_qty"] > _EPS else "not_billed"
    full = p["all_delivered_billed"] if stage in ("short_closed", "closed") else p["all_ordered_billed"]
    return "billed" if full else "part_billed"


def _join_buyer(q):
    """Join the PO's RFQ and return (query, buyer expression). The buyer of a PO is whoever ran its RFQ
    (RFQ.buyer_id via po.rfq_id), else who raised the PO, else the requisition's single assigned buyer —
    with several buyers on one requisition the requisition's buyer says nothing about this PO."""
    rfq = aliased(RFQ)
    q = q.outerjoin(rfq, rfq.id == P2PPurchaseOrder.rfq_id)
    return q, func.coalesce(rfq.buyer_id, P2PPurchaseOrder.created_by_id, P2PRequest.assigned_buyer_id)


def _buyer_ids(db: Session, pos: list[P2PPurchaseOrder], infos: dict[int, PoInfo]) -> dict[int, int | None]:
    """po.id -> buyer user id, same rule as `_join_buyer` for the rows on a page (one query for the RFQs)."""
    rfq_ids = {po.rfq_id for po in pos if po.rfq_id}
    rfq_buyer = {rid: bid for rid, bid in db.query(RFQ.id, RFQ.buyer_id).filter(RFQ.id.in_(rfq_ids)).all()} if rfq_ids else {}
    out: dict[int, int | None] = {}
    for po in pos:
        pr = infos[po.id].pr
        out[po.id] = (rfq_buyer.get(po.rfq_id) if po.rfq_id else None) or po.created_by_id or (pr.assigned_buyer_id if pr else None)
    return out


_SKIP: Any = object()  # pr_scope not given: no "awaiting PO" rows (deny by default - the caller must pass the viewer's scope)


def _handoffs_of_pos(db: Session, pos: list[P2PPurchaseOrder]) -> dict[int, RFQVendorHandoff]:
    """po.id -> the hand-off (vendor sent to Accounts) the PO was made for: the live one, else the latest (a withdrawn one still
    explains where a PO came from). POs that did not come from a hand-off are absent."""
    keyed = [(po.rfq_id, po.vendor_quotation_id) for po in pos if po.rfq_id and po.vendor_quotation_id]
    if not keyed:
        return {}
    by_key: dict[tuple[int, int], RFQVendorHandoff] = {}
    for chunk in _chunks(sorted({k[0] for k in keyed})):
        for h in db.query(RFQVendorHandoff).filter(RFQVendorHandoff.rfq_id.in_(chunk)).order_by(RFQVendorHandoff.id).all():
            cur = by_key.get((h.rfq_id, h.vendor_quotation_id))
            if cur is None or h.withdrawn_at is None or cur.withdrawn_at is not None:  # ascending id: the latest wins, a live one is kept
                by_key[(h.rfq_id, h.vendor_quotation_id)] = h
    return {po.id: by_key[(po.rfq_id, po.vendor_quotation_id)] for po in pos
            if po.rfq_id and po.vendor_quotation_id and (po.rfq_id, po.vendor_quotation_id) in by_key}


def _pending_reopen_ids(db: Session, handoffs) -> set[int]:
    """Ids of the reopen requests (of these hand-offs) that are still waiting for a decision."""
    from app.modules.p2p.models.rfq_reopen_request import RFQReopenRequest

    ids = [h.reopen_request_id for h in handoffs if h.reopen_request_id]
    if not ids:
        return set()
    return {rid for (rid,) in db.query(RFQReopenRequest.id).filter(RFQReopenRequest.id.in_(ids), RFQReopenRequest.status == "pending").all()}


def _awaiting_rows(db: Session, pr_scope, *, vendor_id: int | None, buyer_id: int | None, date_from: date | None, date_to: date | None,
                   order_project_id: int | None, order_project_element_id: int | None, term: str) -> list[dict]:
    """One row per LIVE hand-off (vendor sent to Accounts, not taken back) that still has awarded quantity with no PO - the work
    Accounts has not done yet. Same data scope as the PO rows, through the requisition (`pr_scope` = p2p/access.py pr_scope_expr,
    None = no restriction), and the same filters. The lines are the awarded lines without a PO; the value is theirs, incl. GST."""
    from app.modules.p2p.models.p2p_request_item import P2PRequestItem
    from app.modules.p2p.models.rfq_item import RFQItem
    from app.modules.p2p.models.vendor_quotation import VendorQuotationItem
    from app.modules.p2p.quotation_compare import awarded_qty_of
    from app.modules.p2p.rfq_handoff import live_po_qty_by_quote_line

    q = (db.query(RFQVendorHandoff, RFQ, P2PRequest)
         .join(RFQ, RFQ.id == RFQVendorHandoff.rfq_id).join(P2PRequest, P2PRequest.id == RFQ.p2p_request_id)
         .filter(RFQVendorHandoff.withdrawn_at.is_(None)))
    if pr_scope is not None:
        q = q.filter(pr_scope)
    if vendor_id is not None:
        q = q.filter(RFQVendorHandoff.vendor_id == vendor_id)
    if buyer_id is not None:
        q = q.filter(func.coalesce(RFQ.buyer_id, P2PRequest.assigned_buyer_id) == buyer_id)
    found = q.order_by(RFQVendorHandoff.id).all()
    if date_from or date_to:
        found = [row for row in found if (not date_from or row[0].sent_at.date() >= date_from) and (not date_to or row[0].sent_at.date() <= date_to)]
    if not found:
        return []

    active: dict[int, set[int]] = {}
    for chunk in _chunks(sorted({r.id for _h, r, _p in found})):
        for rfq_id, pr_item_id in db.query(RFQItem.rfq_id, RFQItem.pr_item_id).filter(RFQItem.rfq_id.in_(chunk), RFQItem.withdrawn_at.is_(None)).all():
            active.setdefault(rfq_id, set()).add(pr_item_id)
    quote_items: dict[int, list] = {}
    for chunk in _chunks(sorted({h.vendor_quotation_id for h, _r, _p in found})):
        for qi in db.query(VendorQuotationItem).filter(VendorQuotationItem.vendor_quotation_id.in_(chunk)).order_by(VendorQuotationItem.id).all():
            quote_items.setdefault(qi.vendor_quotation_id, []).append(qi)
    awarded = [qi for h, _r, _p in found for qi in quote_items.get(h.vendor_quotation_id, []) if awarded_qty_of(qi) > _EPS]
    on_po: dict[int, float] = {}
    for chunk in _chunks([qi.id for qi in awarded]):
        on_po.update(live_po_qty_by_quote_line(db, chunk))
    pr_items: dict[int, P2PRequestItem] = {}
    for chunk in _chunks(sorted({qi.pr_item_id for qi in awarded if qi.pr_item_id})):
        for it in db.query(P2PRequestItem).options(selectinload(P2PRequestItem.store_item)).filter(P2PRequestItem.id.in_(chunk)).all():
            pr_items[it.id] = it
    pending = _pending_reopen_ids(db, [h for h, _r, _p in found])
    names = _names(db, {r.buyer_id or p.assigned_buyer_id for _h, r, p in found})
    needle = term.lower()

    out: list[dict] = []
    for h, r, p in found:
        lines = []
        for qi in quote_items.get(h.vendor_quotation_id, []):
            if qi.pr_item_id not in active.get(r.id, set()) or awarded_qty_of(qi) <= _EPS:
                continue
            remaining = max(awarded_qty_of(qi) - on_po.get(qi.id, 0.0), 0.0)
            if remaining > _EPS:
                lines.append((qi, remaining, pr_items.get(qi.pr_item_id)))
        if not lines:
            continue  # every awarded quantity already has a (live) PO - the PO row says where it stands
        if order_project_element_id and not any(it is not None and it.order_project_element_id == order_project_element_id for _q, _n, it in lines):
            continue
        if order_project_id and not order_project_element_id and not any(it is not None and it.order_project_id == order_project_id for _q, _n, it in lines):
            continue
        if needle:
            hay = [h.vendor_name, p.p2p_number, p.project_label, r.rfq_number]
            for _q, _n, it in lines:
                if it is not None:
                    hay += [it.item_name, it.part_code, it.item_code]
            if not any(needle in (x or "").lower() for x in hay):
                continue
        value = sum(rem * (qi.unit_price or 0) * (1 - (qi.discount_pct or 0) / 100) * (1 + (qi.gst_rate or 0) / 100) for qi, rem, _it in lines)
        buyer = r.buyer_id or p.assigned_buyer_id
        sent = h.sent_at.replace(tzinfo=None) if h.sent_at.tzinfo else h.sent_at
        out.append({
            "kind": "awaiting_po", "po_id": None, "po_id_ref": None, "po_number": None, "tally_po_number": None, "po_date": h.sent_at.date(), "po_status": None,
            "stage": "awaiting_po", "stage_label": STAGES["awaiting_po"], "amendment_no": 0,
            "handoff_id": h.id, "handoff_id_ref": encode_ref(h.id), "rfq_number": r.rfq_number,
            "reopen_pending": h.reopen_request_id in pending, "sent_to_store": False,
            "p2p_request_id": p.id, "p2p_number": p.p2p_number, "pr_status": p.status,
            "purpose": p.purpose, "purpose_label": _purpose_label(p.purpose), "charged_to": p.project_label,
            "vendor_id": h.vendor_id, "vendor_name": h.vendor_name, "buyer_id": buyer, "buyer_name": names.get(buyer),
            "expected_delivery": None, "days_to_due": None, "is_overdue": False, "is_due_soon": False,
            "lines": len(lines), "lines_complete": 0, "ordered_qty": None, "delivered_qty": None, "unit": None, "received_pct": 0.0,
            "total_value": round(value, 2), "open_value": 0.0, "last_receipt_date": None, "last_activity": sent,
            "bill_status": None, "invoiced_qty": None, "to_invoice_qty": None,
        })
    return out


def tracking(db: Session, query, *, stage: str | None = None, search: str | None = None, vendor_id: int | None = None,
             buyer_id: int | None = None, overdue_only: bool = False, due_soon_only: bool = False,
             date_from: date | None = None, date_to: date | None = None, order_project_id: int | None = None,
             order_project_element_id: int | None = None, bill_status: str | None = None, sort: str = "code", desc: bool = False,
             skip: int = 0, limit: int = 50, today: date | None = None, pr_scope: Any = _SKIP) -> dict:
    """The PO tracking list ("All POs"). `query` is a P2PPurchaseOrder query already limited to the viewer's data scope.
    `pr_scope` (p2p/access.py pr_scope_expr; None = no restriction) switches on the extra "awaiting PO" rows: one per vendor sent to
    Accounts that still has awarded quantity with no PO, limited to the same viewer through the requisition. Left out, there are none.
    Filters, sorting and paging are applied here on the full matching set, so totals are real; the stage
    counts ignore the stage / overdue / due-soon choice (they are what the filter chips show).
    `bill_status` (one of BILL_STATUSES, see `bill_status_of`) keeps only the POs in that billing state; the vendors still waiting
    for a PO have no billing state, so they are left out while it is set. Each PO row carries bill_status, invoiced_qty and
    to_invoice_qty (quantities only, null for the "awaiting PO" rows)."""
    today = today or date.today()
    q = query.outerjoin(P2PRequest, P2PRequest.id == P2PPurchaseOrder.p2p_request_id)
    if vendor_id is not None:
        q = q.filter(P2PPurchaseOrder.vendor_id == vendor_id)
    if buyer_id is not None:
        q, buyer_expr = _join_buyer(q)
        q = q.filter(buyer_expr == buyer_id)
    if date_from:
        q = q.filter(P2PPurchaseOrder.po_date >= date_from)
    if date_to:
        q = q.filter(P2PPurchaseOrder.po_date <= date_to)
    if order_project_element_id:
        q = q.filter(P2PPurchaseOrder.items.any(P2PPurchaseOrderItem.order_project_element_id == order_project_element_id))
    elif order_project_id:
        q = q.filter(P2PPurchaseOrder.items.any(P2PPurchaseOrderItem.order_project_id == order_project_id))
    term = (search or "").strip()
    if term:
        like = f"%{like_escape(term)}%"
        q = q.filter(or_(
            P2PPurchaseOrder.po_number.ilike(like, escape="\\"), P2PPurchaseOrder.external_ref.ilike(like, escape="\\"),
            P2PPurchaseOrder.vendor_name.ilike(like, escape="\\"),
            P2PRequest.p2p_number.ilike(like, escape="\\"), P2PRequest.project_label.ilike(like, escape="\\"),
            P2PPurchaseOrder.items.any(or_(P2PPurchaseOrderItem.item_name.ilike(like, escape="\\"), P2PPurchaseOrderItem.part_code.ilike(like, escape="\\"),
                                           P2PPurchaseOrderItem.store_item.has(StoreItem.item_code.ilike(like, escape="\\")))),
        ))
    pos = q.all()
    infos = load_infos(db, pos)
    awaiting = (_awaiting_rows(db, pr_scope, vendor_id=vendor_id, buyer_id=buyer_id, date_from=date_from, date_to=date_to,
                               order_project_id=order_project_id, order_project_element_id=order_project_element_id, term=term)
                if pr_scope is not _SKIP else [])

    counts = {k: 0 for k in STAGES}
    for info in infos.values():
        counts[info.stage] += 1
    counts["awaiting_po"] = len(awaiting)
    open_ids = [po.id for po in pos if infos[po.id].stage in OPEN_STAGES]
    need = {po.id: po for po in pos} if (sort == "progress" or bill_status) else {i: infos[i].po for i in open_ids}
    progress = _progress(db, list(need.values()), today)

    def days_to_due(po: P2PPurchaseOrder) -> int | None:
        p = progress.get(po.id)
        if infos[po.id].stage not in OPEN_STAGES or po.expected_delivery is None or not p or p["open_qty"] <= _EPS:
            return None
        return (po.expected_delivery - today).days

    overdue_total = sum(1 for po in pos if (d := days_to_due(po)) is not None and d < 0)
    due_soon_total = sum(1 for po in pos if (d := days_to_due(po)) is not None and 0 <= d <= DUE_SOON_DAYS)
    open_value = round(sum(progress[i]["open_value"] for i in open_ids if i in progress), 2)

    chosen = [po for po in pos if not stage or infos[po.id].stage == stage]
    if overdue_only:
        chosen = [po for po in chosen if (d := days_to_due(po)) is not None and d < 0]
    if due_soon_only:
        chosen = [po for po in chosen if (d := days_to_due(po)) is not None and 0 <= d <= DUE_SOON_DAYS]
    if bill_status:
        chosen = [po for po in chosen if bill_status_of(infos[po.id].stage, progress.get(po.id)) == bill_status]
    # A vendor with no PO yet has no delivery date, so it is never overdue / due soon (nor billed); with a stage chosen only that stage shows.
    chosen_awaiting = [] if (overdue_only or due_soon_only or bill_status or (stage and stage != "awaiting_po")) else awaiting

    def key(entry):
        kind, x = entry
        if kind == "awaiting_po":  # no PO number yet: ordered by the date it was sent, its RFQ as the tie-break
            code = _natural(x["rfq_number"])
            return {"urgency": (1, 0, code), "due": (True, date.max, code), "date": (x["po_date"], code),
                    "vendor": ((x["vendor_name"] or "").lower(), code), "stage": (list(STAGES).index("awaiting_po"), code),
                    "value": (x["total_value"] or 0.0, code), "progress": (0.0, code)}.get(sort, code)
        po = x
        code = _natural(po.po_number)
        if sort == "urgency":
            d = days_to_due(po)
            return (0, d, code) if d is not None else (1, 0, code)
        if sort == "due":
            return (po.expected_delivery is None, po.expected_delivery or date.max, code)
        if sort == "date":
            return (po.po_date, code)
        if sort == "vendor":
            return ((po.vendor_name or "").lower(), code)
        if sort == "stage":
            return (list(STAGES).index(infos[po.id].stage), code)
        if sort == "value":
            return (po.total_value or 0.0, code)
        if sort == "progress":
            return (progress.get(po.id, {}).get("received_pct", 0.0), code)
        return code
    entries = [("po", po) for po in chosen]
    if sort == "code":
        # Rows with a PO number by number (either way); the vendors still waiting for a PO have none, so they always come last.
        entries.sort(key=key, reverse=desc)
        entries += sorted((("awaiting_po", row) for row in chosen_awaiting), key=lambda e: (_natural(e[1]["rfq_number"]), e[1]["handoff_id"]))
    else:
        entries += [("awaiting_po", row) for row in chosen_awaiting]
        entries.sort(key=key, reverse=desc)
    total = len(entries)
    page = entries[skip:skip + limit]
    page_pos = [x for kind, x in page if kind == "po"]

    missing = {po.id: po for po in page_pos if po.id not in progress}
    progress.update(_progress(db, list(missing.values()), today))
    buyers = _buyer_ids(db, page_pos, infos)
    names = _names(db, set(buyers.values()))
    handoffs = _handoffs_of_pos(db, page_pos)
    pending = _pending_reopen_ids(db, list(handoffs.values()))
    rfq_numbers = {rid: num for rid, num in db.query(RFQ.id, RFQ.rfq_number).filter(RFQ.id.in_({h.rfq_id for h in handoffs.values()} or {-1})).all()}
    rows = []
    for kind, x in page:
        if kind == "awaiting_po":
            rows.append(x)
            continue
        po = x
        info, p = infos[po.id], progress.get(po.id)
        pr = info.pr
        buyer_id_ = buyers.get(po.id)
        d = days_to_due(po)
        h = handoffs.get(po.id)
        activity = [t for t in (po.updated_at, datetime.combine(p["last_receipt_date"], datetime.min.time()) if p and p.get("last_receipt_date") else None) if t]
        activity = [a.replace(tzinfo=None) if a.tzinfo else a for a in activity]
        single_unit = bool(p and p["unit"] is not None)
        rows.append({
            "kind": "po", "po_id": po.id, "po_id_ref": encode_ref(po.id), "po_number": po.po_number, "tally_po_number": tally_no(po), "po_date": po.po_date, "po_status": po.status,
            "stage": info.stage, "stage_label": STAGES[info.stage], "amendment_no": po.amendment_no or 0,
            "handoff_id": h.id if h else None, "handoff_id_ref": encode_ref(h.id) if h else None,
            "rfq_number": rfq_numbers.get(h.rfq_id) if h else None, "reopen_pending": bool(h and h.reopen_request_id in pending),
            "sent_to_store": bool(info.released and (not po.store_release_required or po.released_to_store_at is not None)),
            "p2p_request_id": po.p2p_request_id, "p2p_number": pr.p2p_number if pr else None, "pr_status": pr.status if pr else None,
            "purpose": pr.purpose if pr else None, "purpose_label": _purpose_label(pr.purpose if pr else None),
            "charged_to": pr.project_label if pr else None,
            "vendor_id": po.vendor_id, "vendor_name": po.vendor_name,
            "buyer_id": buyer_id_, "buyer_name": names.get(buyer_id_),
            "expected_delivery": po.expected_delivery, "days_to_due": d,
            "is_overdue": d is not None and d < 0, "is_due_soon": d is not None and 0 <= d <= DUE_SOON_DAYS,
            "lines": p["lines"] if p else 0, "lines_complete": p["lines_complete"] if p else 0,
            "ordered_qty": round(p["ordered_qty"], 6) if single_unit else None,
            "delivered_qty": round(p["delivered_qty"], 6) if single_unit else None,
            "unit": p["unit"] if single_unit else None,
            "received_pct": p["received_pct"] if p else 0.0,
            "total_value": po.total_value, "open_value": p["open_value"] if p and info.stage in OPEN_STAGES else 0.0,
            "last_receipt_date": p.get("last_receipt_date") if p else None,
            "last_activity": max(activity) if activity else None,
            "bill_status": bill_status_of(info.stage, p), "invoiced_qty": p["invoiced_qty"] if p else None,
            "to_invoice_qty": p["to_invoice_qty"] if p else None,
        })
    return {"rows": rows, "total": total, "skip": skip, "limit": limit, "counts": counts, "all": len(pos) + len(awaiting),
            "overdue": overdue_total, "due_soon": due_soon_total, "open_value": open_value, "due_soon_days": DUE_SOON_DAYS}


def filter_options(db: Session, query, pr_scope: Any = _SKIP) -> dict:
    """Vendors and buyers that appear on the viewer's POs (and, with `pr_scope`, on the vendors sent to Accounts that have no PO
    yet) - for the filter pickers (sorted by name)."""
    from app.modules.main.models.user import User

    sub = query.outerjoin(P2PRequest, P2PRequest.id == P2PPurchaseOrder.p2p_request_id)
    vendors = sub.with_entities(P2PPurchaseOrder.vendor_id, P2PPurchaseOrder.vendor_name).filter(
        P2PPurchaseOrder.vendor_name.is_not(None)).distinct().all()
    sub, buyer_expr = _join_buyer(sub)
    buyer_ids = [b for (b,) in sub.with_entities(buyer_expr).distinct().all() if b]
    if pr_scope is not _SKIP:
        hq = (db.query(RFQVendorHandoff.vendor_id, RFQVendorHandoff.vendor_name, func.coalesce(RFQ.buyer_id, P2PRequest.assigned_buyer_id))
              .join(RFQ, RFQ.id == RFQVendorHandoff.rfq_id).join(P2PRequest, P2PRequest.id == RFQ.p2p_request_id)
              .filter(RFQVendorHandoff.withdrawn_at.is_(None)))
        if pr_scope is not None:
            hq = hq.filter(pr_scope)
        for vid, vname, bid in hq.all():
            vendors.append((vid, vname))
            if bid:
                buyer_ids.append(bid)
    buyer_ids = sorted(set(buyer_ids))
    users = {u.id: (u.name or u.email) for u in db.query(User).filter(User.id.in_(buyer_ids)).all()} if buyer_ids else {}
    by_vendor: dict = {}
    for vid, name in vendors:
        by_vendor.setdefault(vid if vid is not None else name, {"id": vid, "name": name})
    return {
        "vendors": sorted((v for v in by_vendor.values() if v["id"] is not None), key=lambda v: v["name"].lower()),
        "buyers": sorted(({"id": i, "name": n} for i, n in users.items()), key=lambda b: b["name"].lower()),
    }


def reminder_pos(db: Session, today: date | None = None) -> list[tuple[P2PPurchaseOrder, int]]:
    """POs the daily reminder may chase, with days overdue: released, delivery date passed, goods still
    to come (balance > 0) and a requisition that is still open. In approval, short-closed, closed,
    received and cancelled POs never qualify."""
    today = today or date.today()
    candidates = (db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.p2p_request))
                  .filter(P2PPurchaseOrder.status.in_(("issued", "acknowledged", "partially_fulfilled")),
                          P2PPurchaseOrder.expected_delivery.is_not(None), P2PPurchaseOrder.expected_delivery < today).all())
    infos = load_infos(db, candidates)
    live = [po for po in candidates if infos[po.id].stage in OPEN_STAGES
            and not (infos[po.id].pr is not None and infos[po.id].pr.status in DEAD_PR_STATUSES)]
    progress = _progress(db, live, today)
    return [(po, (today - po.expected_delivery).days) for po in live if progress.get(po.id, {}).get("open_qty", 0.0) > _EPS]
