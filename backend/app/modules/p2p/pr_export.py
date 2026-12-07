"""Purchase Requisitions Excel export with everything about each requisition (owner, 2026-12-01).

One bold row per requisition (purpose, charged to, requester, buyer, dates, approvers with their decision and
comment, attachments, remarks), and under it one row per line (item, quantity, stock, stage, line attachments, RFQ,
PO, vendor, ordered / received / pending quantities and, for a viewer with the Prices switch, rate and value).
A line split over several POs gets one row per PO. Line rows are grouped under their requisition (Excel's +/- at
the left collapses them), and every row carries the PR number so a filter on it keeps the requisition together.
"""
from __future__ import annotations

import io
from collections import defaultdict
from datetime import date, datetime

from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.modules.p2p.po_ref import label_from
from app.core.priority import priority_label
from app.modules.erp.importing import _FORMULA_STARTS
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.p2p.line_progress import line_progress_many
from app.modules.p2p.models.p2p_request import P2P_CATEGORIES, P2P_PURPOSES, P2PRequest
from app.modules.p2p.models.p2p_request_approval import P2PRequestApproval
from app.modules.p2p.models.p2p_request_attachment import P2PRequestAttachment
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.p2p.models.rfq import RFQ

PR_HEADERS = ["PR No.", "Line", "Request Date", "PR Status", "Purpose", "Charged To", "Department", "Requested By", "Priority",
              "Required By", "Requirement Type", "Purchaser", "Approvers", "Approval Comments", "PR Attachments", "Remarks", "PO Value"]
LINE_HEADERS = ["Item Code", "Item", "Make", "Part Code", "Unit", "Quantity", "Project / Inhouse", "Item Category", "Ship To",
                "Stock", "Line Stage", "Issued from Stock", "Line Attachments", "RFQ No.", "PO No.", "PO Status", "Vendor",
                "PO Date", "Delivery By", "PO Qty", "Received Qty", "Pending Qty"]
PRICE_HEADERS = ["Unit Price", "PO Line Value"]

_PR_FILL, _HEAD_FILL = "FFF7ED", "FDF1E6"
_STEP_WORDS = {"approved": "Approved", "rejected": "Rejected", "pending": "Waiting", "waiting": "Not reached yet",
               "skipped": "Skipped", "cancelled": "Cancelled", "returned": "Returned"}


def _words(s: str | None) -> str:
    return (s or "").replace("_", " ").capitalize()


def _dt(v: datetime | None) -> str:
    return v.strftime("%d-%m-%Y %H:%M") if v else ""


def _approvals(db: Session, prs: list[P2PRequest], names: dict[int, str]) -> dict[int, tuple[str, str]]:
    """pr id -> (approvers text, comments text). Central approval engine (latest round), else the older approver rows."""
    out: dict[int, tuple[str, str]] = {}
    ids = [p.id for p in prs]
    if not ids:
        return out
    latest: dict[int, ApprovalRequest] = {}
    for r in db.query(ApprovalRequest).filter(ApprovalRequest.entity_type == "p2p_request", ApprovalRequest.entity_id.in_(ids)).all():
        cur = latest.get(r.entity_id)
        if cur is None or (r.revision, r.id) > (cur.revision, cur.id):
            latest[r.entity_id] = r
    legacy: dict[int, list[P2PRequestApproval]] = defaultdict(list)
    for a in db.query(P2PRequestApproval).filter(P2PRequestApproval.p2p_request_id.in_(ids)).order_by(P2PRequestApproval.id).all():
        legacy[a.p2p_request_id].append(a)
    for p in prs:
        lines, notes = [], []
        req = latest.get(p.id)
        if req is not None:
            for s in sorted(req.steps, key=lambda s: (s.sequence, s.id)):
                who = names.get(s.approver_id or 0, "")
                decided = names.get(s.decided_by_id or 0, "")
                by = f" (decided by {decided})" if decided and decided != who else ""
                when = f" {_dt(s.decided_at)}" if s.decided_at else ""
                lines.append(f"{s.stage_name}: {who or 'not assigned'} - {_STEP_WORDS.get(s.status, _words(s.status))}{when}{by}")
                if s.comment:
                    notes.append(f"{decided or who}: {s.comment}")
        else:
            for a in legacy.get(p.id, []):
                who = a.approver_name or names.get(a.approver_id, "")
                lines.append(f"{_words(a.role)}: {who} - {'Approved ' + _dt(a.approved_at) if a.approved_at else 'Waiting'}")
                if a.comment:
                    notes.append(f"{who}: {a.comment}")
        if p.rejected_reason:
            notes.append(f"Rejected{(' by ' + p.rejected_by_name) if p.rejected_by_name else ''}: {p.rejected_reason}")
        if p.cancelled_reason:
            notes.append(f"Cancelled: {p.cancelled_reason}")
        out[p.id] = ("\n".join(lines), "\n".join(notes))
    return out


def build_requisitions_xlsx(db: Session, prs: list[P2PRequest], show_prices: bool) -> StreamingResponse:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    ids = [p.id for p in prs]
    item_ids = [it.id for p in prs for it in (p.items or [])]
    user_ids = {p.requested_by_id for p in prs} | {p.assigned_buyer_id for p in prs} | {it.buyer_id for p in prs for it in (p.items or [])}
    reqs = db.query(ApprovalRequest).filter(ApprovalRequest.entity_type == "p2p_request", ApprovalRequest.entity_id.in_(ids)).all() if ids else []
    for r in reqs:
        for s in r.steps:
            user_ids |= {s.approver_id, s.decided_by_id}
    user_ids.discard(None)
    names = {u.id: u.name or u.email for u in db.query(User).filter(User.id.in_(user_ids)).all()} if user_ids else {}

    approvals = _approvals(db, prs, names)
    files_pr: dict[int, list[str]] = defaultdict(list)
    files_line: dict[int, list[str]] = defaultdict(list)
    if ids:
        for a in db.query(P2PRequestAttachment).filter(P2PRequestAttachment.p2p_request_id.in_(ids)).order_by(P2PRequestAttachment.id).all():
            (files_line[a.item_id] if a.item_id else files_pr[a.p2p_request_id]).append(a.filename)
    # PO lines per requisition line (cancelled POs left out), with their PO.
    po_lines: dict[int, list[tuple[P2PPurchaseOrderItem, P2PPurchaseOrder]]] = defaultdict(list)
    if item_ids:
        q = (db.query(P2PPurchaseOrderItem, P2PPurchaseOrder).join(P2PPurchaseOrder, P2PPurchaseOrder.id == P2PPurchaseOrderItem.purchase_order_id)
             .filter(P2PPurchaseOrderItem.pr_item_id.in_(item_ids), P2PPurchaseOrder.status != "cancelled").order_by(P2PPurchaseOrder.po_number))
        for li, po in q.all():
            po_lines[li.pr_item_id].append((li, po))
    # RFQs per requisition and buyer (a buyer's lines of one requisition go on that buyer's RFQ).
    rfqs: dict[tuple[int, int | None], list[str]] = defaultdict(list)
    if ids:
        for r in db.query(RFQ).filter(RFQ.p2p_request_id.in_(ids)).order_by(RFQ.rfq_number).all():
            rfqs[(r.p2p_request_id, r.buyer_id)].append(r.rfq_number)
    progress = line_progress_many(db, prs) if prs else {}

    headers = PR_HEADERS + LINE_HEADERS + (PRICE_HEADERS if show_prices else [])
    n_pr = len(PR_HEADERS)
    wb = Workbook()
    ws = wb.active
    ws.title = "Requisitions"
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor=_HEAD_FILL)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.sheet_properties.outlinePr.summaryBelow = False  # the +/- sits on the requisition row above its lines

    pr_fill = PatternFill("solid", fgColor=_PR_FILL)
    for p in prs:
        buyers = sorted({names.get(it.buyer_id, "") for it in (p.items or []) if it.buyer_id} - {""}) or ([names[p.assigned_buyer_id]] if p.assigned_buyer_id in names else [])
        appr, notes = approvals.get(p.id, ("", ""))
        charged = p.project_label or ""
        head = [p.p2p_number, f"{len(p.items or [])} line(s)", p.request_date or "", _words(p.status),
                P2P_PURPOSES.get(p.purpose or "", _words(p.purpose)) if p.purpose else P2P_CATEGORIES.get(p.category_code, p.category_code),
                charged, p.department or "", names.get(p.requested_by_id or 0, ""), priority_label(p.priority), p.required_date or "",
                p.requirement_type or "", ", ".join(buyers), appr, notes, "\n".join(files_pr.get(p.id, [])), p.remarks or "",
                # Money: blank without the Prices switch (the header stays, so the columns never move).
                (p.po_value if p.po_value is not None else "") if show_prices else ""]
        ws.append(head + [""] * (len(headers) - len(head)))
        row = ws.max_row
        for c in ws[row]:
            c.font = Font(bold=True)
            c.fill = pr_fill
        prog = progress.get(p.id, {})
        for n, it in enumerate(p.items or [], start=1):
            lp = prog.get(it.id)
            stage = lp.state_label if lp else _words(it.fulfillment_status)
            issued = f"{it.issued_qty:g} {it.unit or ''}".strip() if it.issued_qty else ""
            base = [it.item_code or "", it.item_name, it.make or "", it.part_code or "", it.unit or "", it.quantity, it.project_inhouse or "",
                    it.category or "", it.ship_to or "", _words(it.stock_status), stage, issued, "\n".join(files_line.get(it.id, [])),
                    ", ".join(rfqs.get((p.id, it.buyer_id), []))]
            pos = po_lines.get(it.id) or [(None, None)]
            for li, po in pos:
                if po is None:
                    tail = ["", "", "", "", "", "", lp.accepted_qty if lp else "", lp.pending_receipt if lp else ""]
                    money = ["", ""]
                else:
                    tail = [label_from(po.po_number, po.external_ref), _words(po.status), po.vendor_name or "", po.po_date or "", li.delivery_date or po.expected_delivery or "",
                            li.quantity, lp.accepted_qty if lp else "", lp.pending_receipt if lp else ""]
                    money = [li.unit_price if li.unit_price is not None else "", li.line_total if li.line_total is not None else ""]
                ws.append([p.p2p_number, n] + [""] * (n_pr - 2) + base + tail + (money if show_prices else []))
                ws.row_dimensions[ws.max_row].outline_level = 1

    widths = [16, 10, 12, 16, 20, 30, 16, 18, 10, 12, 14, 18, 48, 40, 28, 28, 14,
              14, 32, 14, 14, 8, 10, 22, 16, 18, 12, 24, 14, 26, 16, 16, 14, 26, 12, 12, 10, 12, 12, 12, 14]
    for i in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(i)].width = widths[i - 1] if i <= len(widths) else 14
    wrap = Alignment(wrap_text=True, vertical="top")
    for r in ws.iter_rows(min_row=2):
        for c in r:
            if isinstance(c.value, (date, datetime)):
                c.number_format = "DD-MM-YYYY"
            elif isinstance(c.value, str):
                if c.value[:1] in _FORMULA_STARTS:
                    c.data_type = "s"  # formula injection: keep as text
                if "\n" in c.value:
                    c.alignment = wrap
    ws.freeze_panes = ws.cell(row=2, column=3)
    ws.auto_filter.ref = ws.dimensions
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": 'attachment; filename="purchase_requisitions.xlsx"'})
