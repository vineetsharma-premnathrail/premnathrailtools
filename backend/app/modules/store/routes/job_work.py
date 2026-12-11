"""Job work / subcontracting — challans out at vendors, stock with vendor
(ME2O), Job Work Receipts (processed item in, components consumed) and the
GST ITC-04 report. See store/services/job_work.py."""
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session, selectinload

from app.core.data_scope import apply_scope
from app.core.permissions import ensure_feature_action, require_feature_action
from app.core.import_limits import read_import_upload
from app.db.session import get_db
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.p2p.po_ref import po_label
from app.modules.store.models.item import StoreItem
from app.modules.store.models.job_work import StoreJobWorkReceipt
from app.modules.store.models.material_issue import StoreMaterialIssue
from app.modules.store.schemas.job_work import StoreJobWorkReceiptCreate
from app.modules.store.services import job_work as jw
from app.modules.store.services.stock_values import mask_for, sees_stock_values
from app.modules.store.services.plant_access import ensure_location_allowed, filter_by_location, visible_location_ids

router = APIRouter(prefix="/store/job-work", tags=["Store"])


def _challans(lines: list[dict]) -> list[dict]:
    out: dict[int, dict] = {}
    for r in lines:
        c = out.setdefault(r["issue_id"], {
            "issue_id": r["issue_id"], "issue_number": r["issue_number"], "challan_number": r["challan_number"],
            "challan_date": r["challan_date"], "expected_return_date": r["expected_return_date"], "vendor_id": r["vendor_id"],
            "vendor_name": r["vendor_name"], "process": r["process"], "location_name": r["location_name"], "lines": [],
            "output_item_id": r.get("output_item_id"), "output_items": r.get("output_items") or [],
            "outstanding_value": 0.0, "days_out": r["days_out"], "return_deadline": r["return_deadline"], "status": "closed",
        })
        c["lines"].append(r)
        c["outstanding_value"] = round(c["outstanding_value"] + (r["outstanding_value"] or 0), 2)
        c["return_deadline"] = min(c["return_deadline"], r["return_deadline"]) if r["quantity_outstanding"] > 0 else c["return_deadline"]
        rank = {"closed": 0, "open": 1, "due_back": 2, "overdue": 3}
        if rank[r["status"]] > rank[c["status"]]:
            c["status"] = r["status"]
    return list(out.values())


@router.get("/challans")
async def list_challans(
    status: str = Query("open"),  # open (anything still at the vendor) | all
    vendor_id: int | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_feature_action("store", "issues", "job_work", "view")),
):
    """Job-work challans with what is still at the vendor, per line, and the
    GST Rule 45 return deadline (1 year inputs / 3 years capital goods)."""
    rows = _challans(jw.challan_lines(db, vendor_id=vendor_id, location_ids=visible_location_ids(db, user)))
    if status == "open":
        rows = [c for c in rows if c["status"] != "closed"]
    rows.sort(key=lambda c: (c["status"] != "overdue", c["return_deadline"], c["challan_date"]))
    return mask_for(user, rows)


@router.get("/challans/{issue_id}")
async def get_challan(issue_id: int, db: Session = Depends(get_db), user: User = Depends(require_feature_action("store", "issues", "job_work", "view"))):
    issue = db.get(StoreMaterialIssue, issue_id)
    if not issue or not jw.is_job_work(issue):
        raise HTTPException(status_code=404, detail="Job-work challan not found — only issues of type Job work are challans.")
    ensure_location_allowed(db, user, issue.location_id)
    rows = _challans(jw.challan_lines(db, issue_ids=[issue_id]))
    challan = rows[0] if rows else None
    receipts = db.query(StoreJobWorkReceipt).options(selectinload(StoreJobWorkReceipt.components), selectinload(StoreJobWorkReceipt.outputs)).filter(
        StoreJobWorkReceipt.issue_id == issue_id).order_by(StoreJobWorkReceipt.id).all()
    from app.core.permission_registry import can_feature
    sees_receipts = can_feature(user, "store", "issues", "job_work_receipts", "view")
    return mask_for(user, {**(challan or {}), "tracks_vendor_stock": jw.posted_to_vendor(db, issue),
                           "receipts": [jw.receipt_dict(db, r) for r in receipts] if sees_receipts else []})


@router.get("/vendor-stock")
async def vendor_stock(vendor_id: int | None = Query(None), db: Session = Depends(get_db),
                       user: User = Depends(require_feature_action("store", "issues", "job_work", "view"))):
    """Stock with vendors (SAP ME2O / special stock O): still ours, still
    valued, physically at the job worker."""
    return mask_for(user, jw.vendor_stock(db, location_ids=visible_location_ids(db, user), vendor_id=vendor_id))


@router.get("/itc04")
async def itc04_report(
    date_from: date = Query(..., alias="from"),
    date_to: date = Query(..., alias="to"),
    format: str = Query("json"),
    db: Session = Depends(get_db),
    user: User = Depends(require_feature_action("store", "issues", "job_work", "view")),
):
    """GST ITC-04: goods sent to job workers (table 4) and received back
    (table 5A) in the period, plus what is still outstanding. format=xlsx
    downloads the workbook."""
    if date_to < date_from:
        raise HTTPException(status_code=422, detail=f"'To' ({date_to:%d-%m-%Y}) is before 'From' ({date_from:%d-%m-%Y}) — pick the quarter / half-year again.")
    data = mask_for(user, jw.itc04(db, date_from=date_from, date_to=date_to, location_ids=visible_location_ids(db, user)))
    if format == "xlsx":
        ensure_feature_action(user, "store", "issues", "job_work", "export")
        return Response(content=jw.itc04_workbook(data),
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="ITC-04_{date_from:%Y%m%d}_{date_to:%Y%m%d}.xlsx"'})
    return data


@router.get("/po-lines")
async def job_work_po_lines(vendor_id: int = Query(...), db: Session = Depends(get_db),
                            user: User = Depends(require_feature_action("store", "issues", "job_work_receipts", "create"))):
    """The vendor's issued PO lines a job charge can be taken from. Only POs inside the caller's Procurement
    data scope are listed, and the rate is returned only to someone who may see PO prices or Store stock values."""
    from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
    from app.modules.p2p.pricing import sees_prices_strict
    import app.modules.p2p.access  # noqa: F401 - registers the Procurement data scopes
    q = db.query(P2PPurchaseOrderItem, P2PPurchaseOrder).join(P2PPurchaseOrder, P2PPurchaseOrderItem.purchase_order_id == P2PPurchaseOrder.id).filter(
        P2PPurchaseOrder.vendor_id == vendor_id, P2PPurchaseOrder.status.notin_(("draft", "cancelled")))
    rows = apply_scope(q, user, P2PPurchaseOrder, db).order_by(P2PPurchaseOrder.id.desc()).limit(200).all()
    show_rate = sees_prices_strict(user, "purchase_orders") or sees_stock_values(user)
    return [{"id": it.id, "label": f"{po_label(po)} — {it.item_name}", "unit": it.unit,
             "unit_price": it.unit_price if show_rate else None, "po_number": po.po_number,
             "tally_po_number": po.external_ref or None} for it, po in rows]


@router.get("/receipts")
async def list_receipts(db: Session = Depends(get_db), user: User = Depends(require_feature_action("store", "issues", "job_work_receipts", "view"))):
    q = filter_by_location(db.query(StoreJobWorkReceipt).options(selectinload(StoreJobWorkReceipt.components), selectinload(StoreJobWorkReceipt.outputs)),
                           StoreJobWorkReceipt.location_id, visible_location_ids(db, user))
    return mask_for(user, [jw.receipt_dict(db, r) for r in q.order_by(StoreJobWorkReceipt.id.desc()).limit(500).all()])


OUTPUT_COLUMNS = ["item_code", "quantity", "job_charge_rate", "cost_share_pct"]


@router.get("/receipts/import-outputs/template")
async def receipt_outputs_template(_user: User = Depends(require_feature_action("store", "issues", "job_work_receipts", "create"))):
    """Excel template for the processed items on a job work receipt."""
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Processed items"
    ws.append(OUTPUT_COLUMNS)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="FDF1E6")
    ws.append(["SF-FLG-0001", 4, 250, ""])
    ws.append(["SF-RNG-0002", 8, 120, ""])
    for col, w in zip("ABCD", (20, 12, 18, 16)):
        ws.column_dimensions[col].width = w
    notes = wb.create_sheet("How to fill")
    for line in ("item_code — the processed item's code from the Item Master (required).",
                 "quantity — how many came back (required, more than 0).",
                 "job_charge_rate — vendor's charge per unit of this item (optional).",
                 "cost_share_pct — share of the sent material's value this item carries. Leave blank on every row to split "
                 "by standard cost × quantity, or fill every row so they total 100.",
                 "One row per item; the same item on two rows is added together."):
        notes.append([line])
    notes.column_dimensions["A"].width = 120
    buf = io.BytesIO()
    wb.save(buf)
    return Response(content=buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="job_work_receipt_items_template.xlsx"'})


@router.post("/receipts/import-outputs")
async def import_receipt_outputs(file: UploadFile = File(...), db: Session = Depends(get_db),
                                 _user: User = Depends(require_feature_action("store", "issues", "job_work_receipts", "create"))):
    """Reads processed-item lines (item_code, quantity, job_charge_rate,
    cost_share_pct) from Excel / CSV into the Receive form — nothing is
    posted. Same item on two rows is added together; bad rows come back
    with the reason so the file can be fixed."""
    from app.modules.store.routes.item_import import _read_rows
    rows = [r for r in _read_rows(file.filename, await read_import_upload(file)) if any(r.values())]
    if not rows:
        raise HTTPException(status_code=422, detail="The file has no item rows — fill in item_code and quantity under the header row (download the template).")
    if len(rows) > 200:
        raise HTTPException(status_code=422, detail=f"The file has {len(rows)} rows — one receipt can hold at most 200 processed items; split the file.")
    missing = [c for c in ("item_code", "quantity") if c not in rows[0]]
    if missing:
        raise HTTPException(status_code=422, detail=f"Missing column(s) {', '.join(missing)} — download the template and keep its header row.")
    codes = {(r.get("item_code") or "").strip().lower() for r in rows}
    items = {i.item_code.strip().lower(): i for i in db.query(StoreItem).filter(StoreItem.item_code.isnot(None)).all()
             if i.item_code and i.item_code.strip().lower() in codes}

    def num(v):
        v = str(v if v is not None else "").replace(",", "").strip()
        return float(v) if v else None

    lines: dict[int, dict] = {}
    errors = []
    for idx, r in enumerate(rows, start=2):
        code = (r.get("item_code") or "").strip()
        item = items.get(code.lower())
        if not code:
            errors.append({"row": idx, "item_code": "", "reason": "Item code is empty."}); continue
        if not item:
            errors.append({"row": idx, "item_code": code, "reason": f"'{code}' isn't in the Item Master — create it there first or check the code."}); continue
        try:
            qty, rate, share = num(r.get("quantity")), num(r.get("job_charge_rate")), num(r.get("cost_share_pct"))
        except ValueError:
            errors.append({"row": idx, "item_code": code, "reason": "quantity, job_charge_rate and cost_share_pct must be numbers."}); continue
        if not qty or qty <= 0:
            errors.append({"row": idx, "item_code": code, "reason": "Quantity must be greater than zero."}); continue
        if (rate is not None and rate < 0) or (share is not None and share < 0):
            errors.append({"row": idx, "item_code": code, "reason": "Job charge and cost share can't be negative."}); continue
        if item.id in lines:
            lines[item.id]["quantity"] += qty
        else:
            lines[item.id] = {"item_id": item.id, "item_code": item.item_code, "item_name": item.item_name, "uom": item.uom,
                              "quantity": qty, "job_charge_rate": rate, "cost_share_pct": share}
    return {"lines": list(lines.values()), "errors": errors}


@router.get("/receipts/{receipt_id}")
async def get_receipt(receipt_id: int, db: Session = Depends(get_db), user: User = Depends(require_feature_action("store", "issues", "job_work_receipts", "view"))):
    rec = db.get(StoreJobWorkReceipt, receipt_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Job work receipt not found")
    ensure_location_allowed(db, user, rec.location_id)
    return mask_for(user, jw.receipt_dict(db, rec))


@router.post("/receipts")
async def create_receipt(payload: StoreJobWorkReceiptCreate, db: Session = Depends(get_db),
                         user: User = Depends(require_feature_action("store", "issues", "job_work_receipts", "create"))):
    """Processed item back from the job worker: the challan material used is
    consumed out of With-vendor stock and the processed item is received at
    component value + job charge (into Quality under a job work lot when the
    item is inspection-controlled)."""
    issue = db.get(StoreMaterialIssue, payload.issue_id)
    if issue:
        ensure_location_allowed(db, user, issue.location_id)
    if payload.location_id:
        ensure_location_allowed(db, user, payload.location_id)
    rec = jw.create_receipt(db, payload, user)
    got = ", ".join(f"{o['quantity']:g} {o['item_name'] or 'item'}" for o in jw.receipt_dict(db, rec)["outputs"])
    db.add(AuditLog(entity_type="store_job_work_receipt", entity_id=rec.id, action="created", performed_by_id=user.id,
                    summary=f"{user.name or user.email} received {got} on {rec.receipt_number} "
                            f"against job-work challan {issue.challan_number or issue.issue_number}."))
    db.commit()
    return mask_for(user, jw.receipt_dict(db, db.get(StoreJobWorkReceipt, rec.id)))


# ── Cancel (reverse) a job work receipt (2026-12-10) ────────────────────────

from pydantic import BaseModel  # noqa: E402


class JobWorkReceiptReversePayload(BaseModel):
    reason: str | None = None


def _receipt_downstream(db: Session, rec: StoreJobWorkReceipt, rows: list) -> str | None:
    """Why the processed item has been used since the receipt (a later movement of it at that store), or None."""
    from app.modules.store.models.stock_transaction import StoreStockTransaction as T
    last_id = max((t.id for t in rows), default=0)
    for o in jw.receipt_outputs(rec):
        q = db.query(T).filter(T.item_id == o.item_id, T.location_id == rec.location_id, T.id > last_id)
        if o.batch_number:
            q = q.filter(T.batch_number == o.batch_number)
        later = q.order_by(T.id).first()
        if later is not None:
            name = db.query(StoreItem.item_name).filter(StoreItem.id == o.item_id).scalar()
            return (f"'{name}' has moved since this receipt ({later.reference_type or later.transaction_type} "
                    f"{later.reference_number or ''}".rstrip() + ").")
    return None


@router.post("/receipts/{receipt_id}/reverse")
async def reverse_receipt(receipt_id: int, payload: JobWorkReceiptReversePayload, db: Session = Depends(get_db),
                          user: User = Depends(require_feature_action("store", "issues", "job_work_receipts", "view"))):
    """Undo a job work receipt entered by mistake: the processed item leaves stock at the cost it came in at and the
    challan material goes back into With-vendor stock at the value it was consumed at. A normal user (Job work receipts ›
    Cancel) may do it while the processed item hasn't moved since; after that only an admin, with a reason."""
    from app.core.admin_override import admin_override, is_admin
    from app.core.permission_registry import can_feature
    from app.modules.store.models.batch import StoreBatch
    from app.modules.store.models.stock_transaction import StoreStockTransaction as T
    from app.modules.store.services.bins import BinError, ensure_pick_possible
    from app.modules.store.services.record_actions import posted_rows
    from app.modules.store.services.stock_ledger import post_stock_transaction
    from app.modules.store.services.valuation import ledger_sort_key

    rec = db.query(StoreJobWorkReceipt).filter(StoreJobWorkReceipt.id == receipt_id).with_for_update().first()
    if not rec:
        raise HTTPException(status_code=404, detail="Job work receipt not found — it may already be cancelled. Reload the page.")
    ensure_location_allowed(db, user, rec.location_id)
    reason = (payload.reason or "").strip()
    if len(reason) < 5:
        raise HTTPException(status_code=422, detail="Say why the job work receipt is being cancelled — it is kept in the audit log.")
    outs = jw.receipt_outputs(rec)
    if any(o.inspection_lot_id for o in outs):
        raise HTTPException(status_code=409, detail=f"{rec.receipt_number} put the processed item into Quality stock under an inspection lot, "
                                                    "so it can't be cancelled here — Quality decides the lot first (Quality › Inspection Lots), then "
                                                    "return or adjust the stock.")
    rows = posted_rows(db, jw.RECEIPT_REFERENCE, rec.receipt_number)
    if any(t.remarks and t.remarks.startswith("Reversal of") for t in rows):
        raise HTTPException(status_code=409, detail=f"{rec.receipt_number} was already reversed.")
    downstream = _receipt_downstream(db, rec, rows)
    allowed = can_feature(user, "store", "issues", "job_work_receipts", "cancel")
    if downstream or not allowed:
        lock = (f"{rec.receipt_number} can't be cancelled: {downstream} Bring the material back first, or return it with a Store return."
                if downstream else "You need 'Cancel' on Store › Issues › Receive processed items (job work receipt) to cancel it.")
        if not is_admin(user):
            raise HTTPException(status_code=409 if downstream else 403, detail=lock + " An admin can still reverse it with a reason.")
        reason = admin_override(db, user, reason=reason, lock=lock, entity_type="store_job_work_receipt", entity_id=rec.id,
                                module_key="store", action="reverse", summary=f"Job work receipt {rec.receipt_number} reversed")
    snapshot = jw.receipt_dict(db, rec)
    note = f"Reversal of job work receipt {rec.receipt_number} by {user.name or user.email}: {reason}"[:1000]
    common = dict(reference_type=jw.RECEIPT_REFERENCE, reference_number=rec.receipt_number, transaction_date=date.today(),
                  created_by_id=user.id, vendor_name=rec.vendor_name, remarks=note)
    try:
        # 1) The processed item(s) leave stock at the cost they came in at.
        for t in sorted([t for t in rows if t.transaction_type == "receipt"], key=lambda r: ledger_sort_key(r.item_id, r.location_id)):
            ensure_pick_possible(db, item=db.get(StoreItem, t.item_id), location_id=t.location_id, qty=float(t.quantity),
                                 bin_id=t.bin_id, batch_number=t.batch_number)
            post_stock_transaction(db, item_id=t.item_id, location_id=t.location_id, transaction_type="return_out", quantity=float(t.quantity),
                                   bin_id=t.bin_id, batch_number=t.batch_number, unit_cost=float(t.unit_cost) if t.unit_cost is not None else None,
                                   cost_source=t.cost_source, **common)
        # 2) The challan material comes back into With-vendor stock at the value it was consumed at
        #    (into Free at that value, then Free -> With vendor, value-neutral).
        for t in sorted([t for t in rows if t.transaction_type == "jobwork_consume"], key=lambda r: ledger_sort_key(r.item_id, r.location_id)):
            cost = {"value": float(t.value), "unit_cost": float(t.unit_cost) if t.unit_cost is not None else None} if t.value is not None else {}
            post_stock_transaction(db, item_id=t.item_id, location_id=t.location_id, transaction_type="return_in", quantity=float(t.quantity),
                                   batch_number=t.batch_number, rate_required=False, **cost, **common)
            post_stock_transaction(db, item_id=t.item_id, location_id=t.location_id, transaction_type="jobwork_out", quantity=float(t.quantity),
                                   batch_number=t.batch_number, **common)
    except (ValueError, BinError) as e:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"{rec.receipt_number} can't be cancelled: {e} Nothing was changed.")
    # Batches made only for this receipt go with it.
    for o in outs:
        if o.batch_number:
            used = db.query(T.id).filter(T.item_id == o.item_id, T.batch_number == o.batch_number,
                                         T.reference_number != rec.receipt_number).first()
            if used is None:
                db.query(StoreBatch).filter(StoreBatch.item_id == o.item_id, StoreBatch.batch_number == o.batch_number).delete()
    issue = db.get(StoreMaterialIssue, rec.issue_id)
    db.add(AuditLog(entity_type="store_job_work_receipt", entity_id=rec.id, action="reversed", performed_by_id=user.id,
                    summary=(f"{user.name or user.email} cancelled job work receipt {rec.receipt_number} (challan "
                             f"{(issue.challan_number or issue.issue_number) if issue else rec.issue_id}); stock reversed. Reason: {reason}. "
                             f"Receipt was: {snapshot.get('outputs')} / components {snapshot.get('components')}")[:4000]))
    # The receipt record goes: the challan's outstanding quantity, ITC-04 and costing read receipts directly.
    db.delete(rec)
    db.commit()
    return {"reversed": True, "receipt_number": snapshot["receipt_number"]}
