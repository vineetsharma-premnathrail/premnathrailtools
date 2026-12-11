"""Store > Inward > Before PO: goods that arrived before their purchase order.

Recording one PUTS THE GOODS INTO STOCK at once (2026-11-06): Free stock, or
Quality stock + an inspection lot for an item flagged 'Quality check on
receipt'. Procurement then makes the PO (p2p/routes/pre_po_receipts.py) and the
GRN against that approved PO settles the quantity instead of posting it again.
Cancelling (only while waiting for a PO) takes the stock back out. Receipts made
before that change never posted stock and cancel as before.
Gate: Store tab `grn` (view for reads, create for record/cancel), then the Store
data scope."""
from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.core.data_scope import apply_scope, ensure_in_scope, register_scoped
from app.core.permission_registry import is_admin_user
from app.core.permissions import require_feature_action, require_tab_access, require_tab_action
from app.db.session import get_db
from app.modules.accounts.models.vendor import Vendor
from app.modules.main.models.user import User
from app.modules.p2p.pre_po import (
    attachment_content_response, ensure_attachable, generate_receipt_number, notify_receipt_recorded, post_receipt_stock,
    receipt_to_response, reverse_receipt_stock, save_attachment,
)
from app.modules.store.services.batches import is_batch_managed
from app.modules.store.access import store_plant_column
from app.modules.store.models.item import StoreItem
from app.modules.store.models.location import StoreLocation
from app.modules.store.models.pre_po_receipt import (
    STORE_PRE_PO_STATUSES, StoreItemVendorName, StorePrePoReceipt, StorePrePoReceiptItem, bill_name_key,
)
from app.modules.store.schemas.pre_po_receipt import PrePoReceiptCancel, PrePoReceiptCreate, PrePoReceiptResponse
from app.modules.p2p.pricing import strip_prices
from app.modules.store.services.plant_access import ensure_location_allowed, visible_location_ids
from app.modules.store.services.stock_values import sees_stock_values

router = APIRouter(prefix="/store/pre-po-receipts", tags=["Store"])

# Plant = the holding store's plant (same pattern as goods receipts).
if not hasattr(StorePrePoReceipt, "plant_id"):
    StorePrePoReceipt.plant_id = store_plant_column(StorePrePoReceipt.store_location_id)
register_scoped(StorePrePoReceipt, "store", owner=("created_by_id",), branch="plant_id", label="Before-PO receipt")

_CANCEL_WHY = {
    "po_created": "Procurement has already made a PO for it - ask Procurement to cancel that PO; the receipt then returns to the waiting list and you can cancel it.",
    "closed": "its PO was received in full, so it is closed.",
    "cancelled": "it is already cancelled.",
}


def _out(user: User, resp):
    """The rate typed on a Before-PO line is a stock value: blank it for users without Store > Items > Stock value & rates."""
    return resp if sees_stock_values(user) else strip_prices(resp, frozenset({"unit_rate"}))


def _load(db: Session, receipt_id: int, user: User, lock: bool = False) -> StorePrePoReceipt:
    q = db.query(StorePrePoReceipt).options(selectinload(StorePrePoReceipt.items)).filter(StorePrePoReceipt.id == receipt_id)
    receipt = (q.with_for_update() if lock else q).first()
    if receipt is None:
        raise HTTPException(status_code=404, detail="Before-PO receipt not found - it may have been removed. Go back to the list and reopen it.")
    ensure_in_scope(db, user, receipt)
    if receipt.store_location_id:
        ensure_location_allowed(db, user, receipt.store_location_id)
    return receipt


def _own_store_id(db: Session, user: User, picked: int | None) -> int | None:
    """A store person books goods into their own store only (owner, 2026-10-28).
    Admins pick any store (optional). Everyone else: the active stores they
    manage, else the active stores of their Store data scope; one store is
    used whatever was sent, several must be picked from, none is refused."""
    if is_admin_user(user):
        return picked
    allowed = visible_location_ids(db, user)
    q = db.query(StoreLocation).filter(StoreLocation.is_active.is_(True))
    if allowed is not None:
        q = q.filter(StoreLocation.id.in_(allowed or {-1}))
    stores = q.all()
    own = [s for s in stores if s.manager_user_id == user.id] or stores
    if not own:
        raise HTTPException(status_code=403, detail="No store is linked to you, so goods can't be booked. Ask an admin to make you the manager "
                                                    "of your store in Store > Settings > Stores, or to set your plant in Organization > Branches.")
    if len(own) == 1:
        return own[0].id
    if picked in {s.id for s in own}:
        return picked
    names = ", ".join(sorted(s.name for s in own))
    raise HTTPException(status_code=422, detail=f"Pick the store the goods are held in - one of your stores: {names}.")


def _vendor_by_name(db: Session, user: User, typed: str | None) -> Vendor:
    """Vendor not in the list (owner, 2026-11-13): the store types the name. The same name (any case /
    spacing) reuses the existing master entry; otherwise a vendor is created with just the name, for
    Procurement to complete (GSTIN, address, bank) in Procurement > Vendors."""
    name = " ".join((typed or "").split())
    if not name:
        raise HTTPException(status_code=422, detail="Pick the vendor the goods came from, or type its name as printed on the bill.")
    found = db.query(Vendor).filter(func.lower(func.trim(Vendor.name)) == name.lower()).order_by(Vendor.id.asc()).first()
    if found is not None:
        return found
    from app.modules.p2p.routes.vendors import _next_code
    vendor = Vendor(code=_next_code(db), name=name, status="active", created_by_id=user.id)
    db.add(vendor)
    db.flush()
    # The vendor master audit (core/audit_registry.py) records who added it.
    return vendor


def _remember_bill_names(db: Session, receipt: StorePrePoReceipt, user: User) -> None:
    """Learn vendor + "Name on invoice" -> item from the receipt lines (owner, 2026-11-13). The same
    name picked for another item later moves to that item (the store corrected it)."""
    for line in receipt.items:
        key = bill_name_key(line.invoice_item_name)
        if not key or not receipt.vendor_id:
            continue
        row = db.query(StoreItemVendorName).filter(StoreItemVendorName.vendor_id == receipt.vendor_id,
                                                   StoreItemVendorName.name_key == key).first()
        if row is None:
            db.add(StoreItemVendorName(vendor_id=receipt.vendor_id, store_item_id=line.store_item_id, invoice_name=line.invoice_item_name,
                                       name_key=key, times_used=1, last_used_on=receipt.received_date, created_by_id=user.id))
            continue
        row.times_used = 1 if row.store_item_id != line.store_item_id else (row.times_used or 0) + 1
        row.store_item_id = line.store_item_id
        row.invoice_name = line.invoice_item_name
        row.last_used_on = receipt.received_date


@router.get("/bill-names", response_model=list[dict])
async def list_bill_names(
    vendor_id: int | None = None,
    store_item_id: int | None = None,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_access("store", "grn")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "view")),  # Before PO tab
):
    """Remembered names on vendor bills: for one vendor (fills the item while recording a receipt)
    or for one item (shown on the Item Master item)."""
    if vendor_id is None and store_item_id is None:
        raise HTTPException(status_code=422, detail="Give a vendor or an item to list the names on vendor bills for.")
    q = (db.query(StoreItemVendorName, StoreItem.item_code, StoreItem.item_name, Vendor.name)
         .join(StoreItem, StoreItem.id == StoreItemVendorName.store_item_id)
         .join(Vendor, Vendor.id == StoreItemVendorName.vendor_id))
    if vendor_id is not None:
        q = q.filter(StoreItemVendorName.vendor_id == vendor_id)
    if store_item_id is not None:
        q = q.filter(StoreItemVendorName.store_item_id == store_item_id)
    rows = q.order_by(Vendor.name.asc(), StoreItemVendorName.invoice_name.asc()).limit(2000).all()
    return [{"invoice_name": r.invoice_name, "name_key": r.name_key, "store_item_id": r.store_item_id, "item_code": code,
             "item_name": item_name, "vendor_id": r.vendor_id, "vendor_name": vendor_name, "times_used": r.times_used,
             "last_used_on": r.last_used_on.isoformat() if r.last_used_on else None}
            for r, code, item_name, vendor_name in rows]


@router.get("", response_model=list[PrePoReceiptResponse])
async def list_pre_po_receipts(
    status: str | None = None,
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("store", "grn")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "view")),  # Before PO tab
):
    if status and status not in STORE_PRE_PO_STATUSES:
        raise HTTPException(status_code=400, detail=f"Unknown status '{status}'. Use one of: {', '.join(STORE_PRE_PO_STATUSES)}.")
    q = apply_scope(db.query(StorePrePoReceipt).options(selectinload(StorePrePoReceipt.items)), user, StorePrePoReceipt)
    if status:
        q = q.filter(StorePrePoReceipt.status == status)
    allowed = visible_location_ids(db, user)
    if allowed is not None:
        q = q.filter((StorePrePoReceipt.store_location_id.is_(None)) | (StorePrePoReceipt.store_location_id.in_(allowed or {-1})))
    return [_out(user, receipt_to_response(db, r)) for r in q.order_by(StorePrePoReceipt.receipt_number.asc()).limit(limit).all()]


@router.post("", response_model=PrePoReceiptResponse)
async def create_pre_po_receipt(
    payload: PrePoReceiptCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("store", "grn", "create")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "create")),  # Before PO tab
):
    if payload.received_date > date.today():
        raise HTTPException(status_code=422, detail=f"Received date {payload.received_date:%d-%b-%Y} is in the future - goods can only be booked "
                                                    "once they have arrived. Enter today's date or an earlier one.")
    vendor = db.get(Vendor, payload.vendor_id) if payload.vendor_id else _vendor_by_name(db, user, payload.vendor_name)
    if vendor is None:
        raise HTTPException(status_code=400, detail="That vendor is not in the vendor master - pick the vendor from the list, "
                                                    "or ask Procurement to add it in Procurement > Vendors.")
    if vendor.status != "active":
        raise HTTPException(status_code=409, detail=f"Vendor {vendor.name} is {vendor.status} in the vendor master, so goods can't be booked against it. "
                                                    "Ask Procurement or Finance to set it Active in Procurement > Vendors, or pick another vendor.")
    location_id = _own_store_id(db, user, payload.store_location_id)
    if not location_id:
        raise HTTPException(status_code=422, detail="Pick the store the goods are held in - the receipt puts them into that store's stock, "
                                                    "so it can't be saved without one.")
    location = db.get(StoreLocation, location_id)
    if location is None or not location.is_active:
        raise HTTPException(status_code=400, detail="That store location doesn't exist or is inactive - pick an active store location.")
    ensure_location_allowed(db, user, location_id)

    ids = [i.store_item_id for i in payload.items]
    items = {i.id: i for i in db.query(StoreItem).filter(StoreItem.id.in_(ids)).all()}
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        names = ", ".join(items[d].item_name if d in items else f"#{d}" for d in dupes)
        raise HTTPException(status_code=422, detail=f"{names} is on the receipt more than once - put each item on one line and add the quantities together.")
    missing = [i for i in ids if i not in items]
    if missing:
        raise HTTPException(status_code=400, detail=f"Item(s) {', '.join(map(str, missing))} are not in the Item Master - pick every item from the Item Master list.")
    from app.modules.p2p.purpose import item_type_problem
    for line in payload.items:
        item = items[line.store_item_id]
        if item.status != "active":
            raise HTTPException(status_code=409, detail=f"{item.item_code} {item.item_name} is {item.status} in the Item Master - activate it or pick another item.")
        problem = item_type_problem("stock", "This line", item.item_code, item.item_name, item.item_type, db)
        if problem:
            raise HTTPException(status_code=422, detail=problem)
        if is_batch_managed(item) or item.serial_controlled:
            kind = "batch-tracked" if is_batch_managed(item) else "serial-numbered"
            raise HTTPException(status_code=422, detail=(
                f"{item.item_code} {item.item_name} is {kind}, and a Before-PO receipt can't capture its "
                f"{'heat / batch numbers and mill TC' if kind == 'batch-tracked' else 'serial numbers'}. Leave it off this receipt and record it "
                "with a GRN once its PO exists, or ask the Store manager to receive it."))

    if payload.delivery_challan_date and payload.delivery_challan_date > payload.received_date:
        raise HTTPException(status_code=422, detail="The challan date is after the date the goods were received - check the date printed on the delivery challan, or correct the Received on date.")
    if payload.vendor_invoice_date and payload.vendor_invoice_date > payload.received_date:
        raise HTTPException(status_code=422, detail="The invoice date is after the date the goods were received - check the date printed on the vendor's bill, or correct the Received on date.")
    if payload.manual_po_date and not (payload.manual_po_number or "").strip():
        raise HTTPException(status_code=422, detail="A PO date is filled in but no PO number - type the PO number as printed on the PO, or clear the PO date.")
    receipt = StorePrePoReceipt(
        receipt_number=generate_receipt_number(db), vendor_id=vendor.id, vendor_name=vendor.name,
        received_date=payload.received_date, store_location_id=location_id,
        delivery_challan_number=(payload.delivery_challan_number or "").strip() or None,
        vendor_invoice_number=(payload.vendor_invoice_number or "").strip() or None,
        vendor_invoice_date=payload.vendor_invoice_date,
        delivery_challan_date=payload.delivery_challan_date,
        manual_po_number=(payload.manual_po_number or "").strip() or None,
        manual_po_date=payload.manual_po_date,
        remarks=(payload.remarks or "").strip() or None, status="pending_po", created_by_id=user.id,
    )
    for line in payload.items:
        item = items[line.store_item_id]
        receipt.items.append(StorePrePoReceiptItem(
            store_item_id=item.id, item_name=item.item_name, unit=item.uom, quantity=line.quantity,
            remarks=(line.remarks or "").strip() or None, unit_rate=line.unit_rate,
            invoice_item_name=(line.invoice_item_name or "").strip() or None))
    db.add(receipt)
    db.flush()
    _remember_bill_names(db, receipt, user)
    # Goods go into stock now (Free, or Quality + lot); a refusal rolls the whole receipt back with the reason.
    post_receipt_stock(db, receipt, user)
    notify_receipt_recorded(db, receipt, user)
    db.commit()
    db.refresh(receipt)
    return _out(user, receipt_to_response(db, receipt))


@router.get("/{receipt_id}", response_model=PrePoReceiptResponse)
async def get_pre_po_receipt(
    receipt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("store", "grn")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "view")),  # Before PO tab
):
    return _out(user, receipt_to_response(db, _load(db, receipt_id, user)))


@router.post("/{receipt_id}/cancel", response_model=PrePoReceiptResponse)
async def cancel_pre_po_receipt(
    receipt_id: int,
    payload: PrePoReceiptCancel,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("store", "grn", "create")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "create")),  # Before PO tab
):
    receipt = _load(db, receipt_id, user, lock=True)
    if receipt.status != "pending_po":
        raise HTTPException(status_code=409, detail=f"Receipt {receipt.receipt_number} can only be cancelled while it is waiting for a PO: "
                                                    f"{_CANCEL_WHY.get(receipt.status, 'its status no longer allows it.')}")
    # Goods it put into stock come back out first (refused with the reason when they were issued / are in inspection).
    reverse_receipt_stock(db, receipt, user, payload.reason)
    receipt.status = "cancelled"
    receipt.cancelled_by_id = user.id
    receipt.cancelled_at = datetime.now(timezone.utc).replace(tzinfo=None)
    receipt.cancel_reason = payload.reason
    # Its requisition (if any, and no PO raised yet) has no purpose any more: cancel it with the reason.
    from app.modules.p2p.routes.pre_po_receipts import cancel_requisition_for_receipt
    cancel_requisition_for_receipt(db, receipt, user, payload.reason)
    db.commit()
    db.refresh(receipt)
    return _out(user, receipt_to_response(db, receipt))


@router.post("/{receipt_id}/attachments", response_model=PrePoReceiptResponse)
async def attach_file_to_pre_po_receipt(
    receipt_id: int,
    file: UploadFile = File(...),
    doc_type: str = Form("other"),
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("store", "grn", "create")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "create")),  # Before PO tab
):
    """Attach the vendor invoice / delivery challan (doc_type invoice | challan | other)."""
    receipt = _load(db, receipt_id, user)
    await save_attachment(db, receipt, user, file, doc_type)
    db.commit()
    db.refresh(receipt)
    return _out(user, receipt_to_response(db, receipt))


@router.get("/{receipt_id}/attachments/{attachment_id}/content")
async def get_pre_po_receipt_attachment(
    receipt_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("store", "grn")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "view")),  # Before PO tab
):
    return await attachment_content_response(_load(db, receipt_id, user), attachment_id)


@router.delete("/{receipt_id}/attachments/{attachment_id}", response_model=PrePoReceiptResponse)
async def delete_pre_po_receipt_attachment(
    receipt_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("store", "grn", "create")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "create")),  # Before PO tab
):
    """Only the person who uploaded a file (or an admin) can remove it, and only
    while the receipt is waiting for a PO or has one in progress."""
    receipt = _load(db, receipt_id, user)
    ensure_attachable(receipt)
    if receipt.status not in ("pending_po", "po_created"):
        raise HTTPException(status_code=409, detail=f"Receipt {receipt.receipt_number} is {receipt.status}, so its files are locked.")
    att = next((a for a in receipt.attachments if a.id == attachment_id), None)
    if att is None:
        raise HTTPException(status_code=404, detail="That file is not on this receipt - reload the receipt and try again.")
    if att.uploaded_by_id != user.id and not is_admin_user(user):
        raise HTTPException(status_code=403, detail="You can only remove a file you uploaded yourself. Ask the person who attached it, or an admin.")
    receipt.attachments.remove(att)
    db.commit()
    db.refresh(receipt)
    return _out(user, receipt_to_response(db, receipt))


# ── Edit the paperwork of a receipt waiting for its PO (2026-12-10) ─────────

from pydantic import BaseModel, Field  # noqa: E402


class PrePoReceiptLineEdit(BaseModel):
    id: int
    invoice_item_name: str | None = Field(default=None, max_length=255)
    remarks: str | None = Field(default=None, max_length=2000)


class PrePoReceiptEdit(BaseModel):
    delivery_challan_number: str | None = Field(default=None, max_length=100)
    delivery_challan_date: date | None = None
    vendor_invoice_number: str | None = Field(default=None, max_length=100)
    vendor_invoice_date: date | None = None
    manual_po_number: str | None = Field(default=None, max_length=100)
    manual_po_date: date | None = None
    remarks: str | None = Field(default=None, max_length=2000)
    items: list[PrePoReceiptLineEdit] = Field(default_factory=list)


@router.patch("/{receipt_id}", response_model=PrePoReceiptResponse)
async def update_pre_po_receipt(
    receipt_id: int,
    payload: PrePoReceiptEdit,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("store", "grn", "create")),
    _feat: User = Depends(require_feature_action("store", "grn", "before_po", "create")),  # Before PO tab
):
    """Correct the vendor paperwork (challan / invoice / PO reference, remarks, names on the bill) while the receipt waits
    for its PO. Items and quantities are already in stock: to change them, cancel the receipt and record it again."""
    from app.core.audit import record_audit

    receipt = _load(db, receipt_id, user, lock=True)
    if receipt.status != "pending_po":
        raise HTTPException(status_code=409, detail=f"Receipt {receipt.receipt_number} can only be edited while it is waiting for a PO: "
                                                    f"{_CANCEL_WHY.get(receipt.status, 'its status no longer allows it.')}")
    if payload.delivery_challan_date and payload.delivery_challan_date > receipt.received_date:
        raise HTTPException(status_code=422, detail="The challan date is after the date the goods were received - check the date printed on the delivery challan.")
    if payload.vendor_invoice_date and payload.vendor_invoice_date > receipt.received_date:
        raise HTTPException(status_code=422, detail="The invoice date is after the date the goods were received - check the date printed on the vendor's bill.")
    if payload.manual_po_date and not (payload.manual_po_number or "").strip():
        raise HTTPException(status_code=422, detail="A PO date is filled in but no PO number - type the PO number as printed on the PO, or clear the PO date.")
    lines = {ln.id: ln for ln in receipt.items}
    for e in payload.items:
        if e.id not in lines:
            raise HTTPException(status_code=422, detail=f"Line #{e.id} is not on receipt {receipt.receipt_number} - reload the receipt and try again.")
    receipt.delivery_challan_number = (payload.delivery_challan_number or "").strip() or None
    receipt.delivery_challan_date = payload.delivery_challan_date
    receipt.vendor_invoice_number = (payload.vendor_invoice_number or "").strip() or None
    receipt.vendor_invoice_date = payload.vendor_invoice_date
    receipt.manual_po_number = (payload.manual_po_number or "").strip() or None
    receipt.manual_po_date = payload.manual_po_date
    receipt.remarks = (payload.remarks or "").strip() or None
    for e in payload.items:
        ln = lines[e.id]
        ln.invoice_item_name = (e.invoice_item_name or "").strip() or None
        ln.remarks = (e.remarks or "").strip() or None
    db.flush()
    _remember_bill_names(db, receipt, user)
    record_audit(db, entity_type="store_pre_po_receipt", entity_id=receipt.id, action="edited", module_key="store",
                 summary=f"{receipt.receipt_number}: vendor paperwork / remarks edited", user_id=user.id)
    db.commit()
    db.refresh(receipt)
    return _out(user, receipt_to_response(db, receipt))
