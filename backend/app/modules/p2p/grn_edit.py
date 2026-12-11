"""Edit a GRN - also a completed one (owner, 2026-12-10).

Who: Store › GRN & Quality check › feature "Edit a GRN" › Edit in Role & Permissions (inherits the tab's Edit until customised),
within the user's Store plant scope. Never a reversed GRN. A reason is required and kept on the GRN's and the requisition's history.

What changes, and how stock follows (always at the PO line's rate, dated today - the day of the correction):
  * Header (received date, vendor invoice / challan / e-way bill / vehicle / transporter / LR / gate entry, remarks): saved as typed,
    with the same checks as a new GRN (vendor invoice no. unique per vendor, dates not after receipt, the received date's period open).
  * A line received straight into Free stock (receipt_posting "free"): received quantity, bin and the GRN's store may change. A
    quantity change posts only the difference (receipt in / return out); a bin or store change takes the line's stock out of the old
    place and puts it into the new one. Stock already issued can't be taken out - the ledger refuses with the reason.
  * An asset line (no stock): received / accepted / rejected may change (accepted + rejected = received).
  * Quantity and bin stay as they are (with the reason on the line) where the quantity came from somewhere else: a Quality inspection
    lot, heats (batches), serial numbers, a Before-PO receipt, or the older Quality-stock path. Use Return to Vendor or Reverse there.
  * Every line: invoice quantity, remarks and the over-receipt reason.
  * The PO rules of a new GRN still hold: not below what went back to the vendor, not above the over-receipt allowance (with a
    reason), and the PO's booked vendor bills must stay covered by what is received.
"""
from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.main.models.user import User
from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt, P2PGoodsReceiptItem
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.po_ref import po_phrase
from app.modules.p2p.schemas.goods_receipt import P2PGoodsReceiptEditPayload
from app.modules.store.models.location import StoreLocation
from app.modules.store.services.stock_ledger import post_stock_transaction
from app.modules.store.services.valuation import ledger_sort_key

EPS = 1e-9
MIN_REASON = 5
_HEADER = ("received_date", "remarks", "gate_entry_number", "gate_entry_at", "vendor_invoice_number", "vendor_invoice_date",
           "delivery_challan_number", "delivery_challan_date", "eway_bill_number", "vehicle_number", "transporter_name", "lr_number")
_LABELS = {"store_location_id": "store", "received_date": "received date", "remarks": "remarks", "gate_entry_number": "gate entry no.",
           "gate_entry_at": "gate entry time", "vendor_invoice_number": "vendor invoice no.", "vendor_invoice_date": "vendor invoice date",
           "delivery_challan_number": "challan no.", "delivery_challan_date": "challan date", "eway_bill_number": "e-way bill no.",
           "vehicle_number": "vehicle no.", "transporter_name": "transporter", "lr_number": "LR no."}


def edit_blocked_reason(grn: P2PGoodsReceipt) -> str | None:
    if grn.status == "reversed":
        return f"GRN {grn.grn_number} was reversed, so it can't be edited. Record a new GRN for the goods instead."
    return None


def qty_locked_reason(line: P2PGoodsReceiptItem, *, has_lot: bool, has_heats: bool) -> str | None:
    """Why an edit can't change this line's quantity or bin (or move it to another store); None = it can."""
    if line.receipt_posting == "none":
        return None  # asset line: no stock
    if has_lot or line.receipt_posting == "lot":
        return ("its quantity went through a Quality inspection lot - the accepted / rejected split comes from the lot. "
                "Use Return to Vendor for goods going back.")
    if has_heats:
        return "it was received in heats (batches) - each heat's quantity stays as received. Use Return to Vendor, or Reverse the GRN."
    if line.serial_numbers:
        return "it has serial numbers - each unit is its own record. Use Return to Vendor, or Reverse the GRN."
    if (line.pre_po_qty or 0) > EPS:
        return "part of it was already in stock from a Before-PO receipt and was settled by this GRN. Reverse the GRN to redo it."
    if line.receipt_posting != "free":
        return "it was received on the older Quality-stock path. Use Return to Vendor, or Reverse the GRN."
    return None


def lock_info(db: Session, grn: P2PGoodsReceipt) -> tuple[dict[int, str | None], str | None]:
    """Per line the quantity-lock reason, and why the GRN's store can't change (the first locked line holding stock)."""
    from app.modules.quality.models.inspection_lot import QualityInspectionLot
    from app.modules.store.services.batches import line_batches

    ids = [i.id for i in grn.items]
    lot_lines = {lid for (lid,) in db.query(QualityInspectionLot.grn_item_id).filter(
        QualityInspectionLot.grn_item_id.in_(ids or [-1]), QualityInspectionLot.status != "cancelled").all()}
    out: dict[int, str | None] = {}
    store_reason = None
    for ln in grn.items:
        reason = qty_locked_reason(ln, has_lot=ln.id in lot_lines, has_heats=bool(line_batches(db, ln.id)))
        out[ln.id] = reason
        if reason and store_reason is None and ln.receipt_posting != "none":
            store_reason = f"The store can't change: '{ln.item_name}' can't be moved by an edit because {reason}"
    return out, store_reason


def _txt(v) -> str:
    if v is None or v == "":
        return "-"
    if isinstance(v, datetime):
        return v.strftime("%d-%m-%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d-%m-%Y")
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def _post(db: Session, grn, line, po, *, ttype: str, qty: float, location_id: int, bin_id: int | None, user: User, note: str) -> None:
    from app.modules.p2p.landed_cost import landed_rate
    rate = landed_rate(line.po_item)
    post_stock_transaction(
        db, item_id=line.store_item_id, location_id=location_id, transaction_type=ttype, quantity=qty, bin_id=bin_id,
        # Stock coming in carries the GRN's reference (the project hold hook holds it for the line's project); stock going out
        # carries 'grn_reversal' so the holds this GRN made are released first (project_stock.before_outbound).
        reference_type="grn" if ttype == "receipt" else "grn_reversal", reference_number=grn.grn_number,
        transaction_date=date.today(), remarks=note[:1000], created_by_id=user.id, vendor_name=po.vendor_name,
        unit_cost=rate, cost_source="po_rate" if rate else None,
    )


def _shrink_released_holds(db: Session, line_id: int, before: dict[int, float]) -> None:
    """A hold released by the edit's stock-out no longer counts towards what the line has held (project_stock caps the holds of a
    line at its received quantity by the holds' original quantities), so a later stock-in by the edit is held again."""
    from app.modules.store.models.stock_reservation import StoreStockReservation
    from app.modules.store.services.project_stock import GRN_SOURCE
    for res in db.query(StoreStockReservation).filter(StoreStockReservation.source_type == GRN_SOURCE,
                                                      StoreStockReservation.source_id == line_id).all():
        was = before.get(res.id)
        if was is None:
            continue
        now = float(res.quantity or 0) if res.status == "active" else 0.0
        freed = max(was - now, 0.0)
        if freed > EPS:
            res.original_qty = max(float(res.original_qty or 0) - freed, 0.0)


def _active_holds(db: Session, line_id: int) -> dict[int, float]:
    from app.modules.store.models.stock_reservation import StoreStockReservation
    from app.modules.store.services.project_stock import GRN_SOURCE
    return {r.id: float(r.quantity or 0) for r in db.query(StoreStockReservation).filter(
        StoreStockReservation.source_type == GRN_SOURCE, StoreStockReservation.source_id == line_id,
        StoreStockReservation.status == "active").all()}


def apply_edit(db: Session, grn: P2PGoodsReceipt, po: P2PPurchaseOrder, payload: P2PGoodsReceiptEditPayload, user: User) -> list[str]:
    """Validate and apply the edit (the caller holds the GRN and PO locks and commits). Returns the list of changes in words;
    raises 4xx with the reason and the way forward. Rolls back on a stock posting the ledger refuses."""
    from app.modules.p2p.grn_documents import validate_grn_documents
    from app.modules.p2p.routes.goods_receipts import (
        _DECIDED_LINE_STATUSES, _over_receipt_pct, _over_receipt_unlimited, _received_by_po_item, net_accepted,
    )
    from app.modules.store.services.bins import BinError, validate_bin
    from app.modules.store.services.plant_access import ensure_location_allowed
    from app.modules.store.services.posting_period import stock_posting_block_reason

    blocked = edit_blocked_reason(grn)
    if blocked:
        raise HTTPException(status_code=409, detail=blocked)
    reason = (payload.reason or "").strip()
    if len(reason) < MIN_REASON:
        raise HTTPException(status_code=422, detail=(
            "Write the reason for the change (at least 5 characters) - it is kept on the GRN's history and the requisition's timeline."))

    # ── Header ────────────────────────────────────────────────────────────
    if payload.received_date > date.today():
        raise HTTPException(status_code=422, detail=f"Received date {payload.received_date.isoformat()} is in the future - enter the day the goods arrived.")
    if po.po_date and payload.received_date < po.po_date:
        raise HTTPException(status_code=422, detail=(
            f"Received date {payload.received_date.isoformat()} is before {po_phrase(po)}'s date ({po.po_date.isoformat()}) - goods can't be "
            "received against a PO before it was raised. Check the date."))
    if payload.received_date != grn.received_date:
        for d in (grn.received_date, payload.received_date):
            block = stock_posting_block_reason(db, d)
            if block:
                raise HTTPException(status_code=409, detail=f"The received date can't move: {block}")
    docs = validate_grn_documents(db, po, payload, exclude_grn_id=grn.id)
    if not (payload.gate_entry_number or "").strip() and grn.gate_entry_number:
        docs["gate_entry_number"] = grn.gate_entry_number  # cleared by mistake: keep the number the gate gave
    if payload.gate_entry_at is None and grn.gate_entry_at is not None:
        docs["gate_entry_at"] = grn.gate_entry_at

    new_store = payload.store_location_id
    store_moves = new_store != grn.store_location_id
    if store_moves:
        loc = db.get(StoreLocation, new_store)
        if loc is None:
            raise HTTPException(status_code=404, detail="The store picked no longer exists - reload the page and pick another store.")
        if loc.is_active is False:
            raise HTTPException(status_code=422, detail=f"Store '{loc.name}' is inactive - reactivate it under Store > Settings > Stores, or pick another store.")
        from app.modules.p2p.routes.goods_receipts import _grn_store_scope
        scope = _grn_store_scope(db, user)
        if scope is not None:
            ensure_location_allowed(db, user, new_store, allowed=scope)

    # ── Lines ─────────────────────────────────────────────────────────────
    lines = {ln.id: ln for ln in grn.items}
    sent = {p.item_id: p for p in payload.items}
    unknown = set(sent) - set(lines)
    if unknown:
        raise HTTPException(status_code=422, detail="A line of the edit is not on this GRN - reload the page and edit again.")
    locks, store_lock = lock_info(db, grn)
    if store_moves and store_lock:
        raise HTTPException(status_code=409, detail=store_lock + " Reverse the GRN and record it again into the right store.")

    already = _received_by_po_item(db, po.id)  # includes this GRN as it is now
    pct, no_limit = _over_receipt_pct(db), _over_receipt_unlimited(db)
    changes: list[str] = []
    plan: list[tuple[P2PGoodsReceiptItem, float, float, int | None, int | None]] = []  # line, old_net, new_net, old_bin, new_bin
    counted_now = {}  # po_item_id -> this GRN's current contribution to `already`

    for ln in grn.items:
        counted_now[ln.po_item_id] = counted_now.get(ln.po_item_id, 0.0) + (
            net_accepted(ln) if ln.quality_status in _DECIDED_LINE_STATUSES else (ln.received_quantity or 0))

    new_contrib: dict[int, float] = {}
    for ln in grn.items:
        p = sent.get(ln.id)
        name, unit = ln.item_name, f" {ln.unit}" if ln.unit else ""
        if p is None:
            new_contrib[ln.po_item_id] = new_contrib.get(ln.po_item_id, 0.0) + (
                net_accepted(ln) if ln.quality_status in _DECIDED_LINE_STATUSES else (ln.received_quantity or 0))
            continue
        lock = locks.get(ln.id)
        qty_changed = abs(p.received_quantity - (ln.received_quantity or 0)) > EPS
        bin_changed = (p.bin_id or None) != (ln.bin_id or None)
        if lock and (qty_changed or bin_changed or p.accepted_quantity is not None and abs(p.accepted_quantity - (ln.accepted_quantity or 0)) > EPS):
            raise HTTPException(status_code=409, detail=f"'{name}': the quantity / bin can't be edited because {lock}")
        if p.received_quantity <= 0:
            raise HTTPException(status_code=422, detail=f"Received quantity for '{name}' must be greater than zero. To take a line off, Reverse the GRN or use Return to Vendor.")
        if p.invoice_quantity is not None and p.invoice_quantity < 0:
            raise HTTPException(status_code=422, detail=f"Invoice quantity for '{name}' can't be negative - enter what the vendor's bill says.")
        gone = (ln.returned_quantity or 0) + (ln.rejected_returned_quantity or 0)
        if p.received_quantity + EPS < gone:
            raise HTTPException(status_code=409, detail=(
                f"'{name}': {gone:g}{unit} of it already went back to the vendor, so the received quantity can't be less than that."))

        # The line's new accepted split.
        if ln.receipt_posting == "none":  # asset: accepted / rejected on the GRN
            acc = p.accepted_quantity if p.accepted_quantity is not None else (ln.accepted_quantity if ln.quality_status in _DECIDED_LINE_STATUSES else None)
            rej = p.rejected_quantity if p.rejected_quantity is not None else (ln.rejected_quantity or 0.0)
            if acc is not None:
                if acc < 0 or rej < 0 or abs(acc + rej - p.received_quantity) > EPS:
                    raise HTTPException(status_code=422, detail=(
                        f"'{name}': accepted ({acc:g}) + rejected ({rej:g}) must equal the {p.received_quantity:g}{unit} received - adjust the split."))
                new_net = max(acc - (ln.returned_quantity or 0), 0.0)
            else:
                new_net = p.received_quantity
        elif lock:
            new_net = net_accepted(ln) if ln.quality_status in _DECIDED_LINE_STATUSES else (ln.received_quantity or 0)
            acc = rej = None
        else:  # free: accepted = received
            acc, rej = p.received_quantity, 0.0
            new_net = max(p.received_quantity - (ln.returned_quantity or 0), 0.0)
        new_contrib[ln.po_item_id] = new_contrib.get(ln.po_item_id, 0.0) + new_net

        if not lock and ln.receipt_posting != "none" and store_moves is False and bin_changed:
            try:
                validate_bin(db, p.bin_id, grn.store_location_id, what=f"'{name}'")
            except BinError as e:
                raise HTTPException(status_code=422, detail=str(e))
        if not lock and ln.receipt_posting != "none" and store_moves:
            try:
                validate_bin(db, p.bin_id, new_store, what=f"'{name}'")
            except BinError as e:
                raise HTTPException(status_code=422, detail=str(e))

        # Over-receipt rule of a new GRN, on the PO line as a whole.
        if qty_changed:
            po_item = ln.po_item
            others = already.get(ln.po_item_id, 0.0) - counted_now.get(ln.po_item_id, 0.0)
            total = others + new_contrib[ln.po_item_id]
            if total > (po_item.quantity or 0) + EPS:
                cap = (po_item.quantity or 0) * (1 + pct / 100.0)
                if not no_limit and total > cap + EPS:
                    raise HTTPException(status_code=409, detail=(
                        f"'{name}': with {p.received_quantity:g}{unit} the PO line would be received {total:g}{unit} in all, more than "
                        f"the ordered {po_item.quantity:g}{unit}" + (f" plus the {pct:g}% allowed" if pct > 0 else "") +
                        ". Enter a smaller quantity, or ask Purchase to raise the PO quantity first."))
                if not no_limit and not ((p.over_receipt_reason or ln.over_receipt_reason or "").strip()):
                    raise HTTPException(status_code=422, detail=(
                        f"'{name}': {total:g}{unit} would be received against the ordered {po_item.quantity:g}{unit} - write the reason "
                        "for the extra quantity on that line."))

        # Record the change and the stock plan.
        if qty_changed:
            changes.append(f"{name}: received {ln.received_quantity:g} -> {p.received_quantity:g}{unit}")
        if bin_changed:
            changes.append(f"{name}: bin changed")
        if p.invoice_quantity != ln.invoice_quantity:
            changes.append(f"{name}: invoice qty {_txt(ln.invoice_quantity)} -> {_txt(p.invoice_quantity)}")
        if (p.remarks or None) != (ln.remarks or None):
            changes.append(f"{name}: remarks changed")
        if ln.receipt_posting == "free" and not lock:
            old_net = max((ln.accepted_quantity or 0) - (ln.returned_quantity or 0), 0.0)
            plan.append((ln, old_net, new_net, ln.bin_id, p.bin_id))
        if ln.receipt_posting == "none" and acc is not None and (abs((ln.accepted_quantity or 0) - acc) > EPS or abs((ln.rejected_quantity or 0) - rej) > EPS):
            changes.append(f"{name}: accepted {_txt(ln.accepted_quantity)} / rejected {_txt(ln.rejected_quantity)} -> {acc:g} / {rej:g}")

        ln.received_quantity = p.received_quantity
        ln.invoice_quantity = p.invoice_quantity
        ln.remarks = (p.remarks or "").strip() or None
        if (p.over_receipt_reason or "").strip():
            ln.over_receipt_reason = p.over_receipt_reason.strip()
        if not lock and ln.receipt_posting != "none":
            ln.bin_id = p.bin_id
            ln.accepted_quantity, ln.rejected_quantity, ln.quality_status = acc, rej, "passed"
        elif ln.receipt_posting == "none" and acc is not None:
            ln.accepted_quantity, ln.rejected_quantity = acc, rej
            ln.quality_status = "passed" if rej <= EPS else "failed" if acc <= EPS else "partial"

    # The PO's booked vendor bills must stay covered by what is received (as the reversal checks).
    if grn.status == "completed":
        from app.modules.accounts.models.vendor_invoice import VendorInvoice
        invoiced = sum(q or 0 for (q,) in db.query(VendorInvoice.qty_invoice).filter(
            VendorInvoice.purchase_order_id == po.id, VendorInvoice.status != "cancelled").all())
        if invoiced > EPS:
            others = sum(already.values()) - sum(counted_now.values())
            after = others + sum(new_contrib.values())
            if invoiced > after + EPS:
                raise HTTPException(status_code=409, detail=(
                    f"The vendor's bills on {po_phrase(po)} already cover {invoiced:g}; after this edit only {after:g} would be received. "
                    "Ask Accounts to correct the bill first, or use Return to Vendor (it raises the debit note)."))

    # ── Stock: post only what changed, at the PO rate, dated today ────────
    moving = [(ln, o, n, ob, nb) for ln, o, n, ob, nb in plan if store_moves or (ob or None) != (nb or None) or abs(n - o) > EPS]
    if moving:
        block = stock_posting_block_reason(db, date.today())
        if block:
            raise HTTPException(status_code=409, detail=f"Stock can't be corrected today: {block}")
    old_store = grn.store_location_id
    note = f"GRN {grn.grn_number} edited by {user.name or user.email} - {reason}"
    try:
        for ln, old_net, new_net, old_bin, new_bin in sorted(moving, key=lambda t: ledger_sort_key(t[0].store_item_id, old_store)):
            whole = store_moves or (old_bin or None) != (new_bin or None)
            out_qty = old_net if whole else max(old_net - new_net, 0.0)
            in_qty = new_net if whole else max(new_net - old_net, 0.0)
            if out_qty > EPS:
                held = _active_holds(db, ln.id)
                from app.modules.store.services.bins import bin_if_covered
                _post(db, grn, ln, po, ttype="return_out", qty=out_qty, location_id=old_store,
                      bin_id=bin_if_covered(db, ln.store_item_id, old_store, old_bin, out_qty), user=user,
                      note=f"{note} (taken out: {'moved' if whole else 'received quantity lowered'})")
                db.flush()
                _shrink_released_holds(db, ln.id, held)
                db.flush()
            if in_qty > EPS:
                _post(db, grn, ln, po, ttype="receipt", qty=in_qty, location_id=new_store if store_moves else old_store,
                      bin_id=new_bin, user=user, note=f"{note} (put in: {'moved' if whole else 'received quantity raised'})")
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=409, detail=(
            f"The stock of GRN {grn.grn_number} can't be corrected, so nothing was changed: {e} If part of it was issued already, "
            "get it returned to store first."))

    # ── Header last (the stock above used the old store) ──────────────────
    before = {f: getattr(grn, f) for f in ("store_location_id", *_HEADER)}
    if store_moves:
        grn.store_location_id = new_store
    grn.received_date = payload.received_date
    grn.remarks = (payload.remarks or "").strip() or None
    for k, v in docs.items():
        setattr(grn, k, v)
    for f, old in before.items():
        new = getattr(grn, f)
        if f == "store_location_id" and old != new:
            names = {loc.id: loc.name for loc in db.query(StoreLocation).filter(StoreLocation.id.in_([x for x in (old, new) if x])).all()}
            changes.insert(0, f"store {names.get(old, '-')} -> {names.get(new, '-')}")
        elif f != "store_location_id" and (old or None) != (new or None) and f != "gate_entry_at":
            changes.insert(0, f"{_LABELS[f]} {_txt(old)} -> {_txt(new)}")
    return changes
