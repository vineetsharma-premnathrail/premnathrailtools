"""Rename an item's unit everywhere (1 old unit = 1 new unit).

Many documents copy the unit as text when a line is made (PR, PO, GRN,
quality lot, BOM...). When the Item Master unit is only RENAMED - "NOS" to
"PCS", same quantity - every line of that item that still carries the old
name takes the new one, so the item reads the same on every screen.

Quantities are never touched: a real change of measure (KG to TON) is not a
rename and is refused while the item has stock history.

Lines whose unit text differs from the item's old unit (a vendor catalog line
kept in the vendor's own unit, say) are left alone. Posted finance documents
(vendor bills, sales invoices, notes, valuation snapshots) and customer
sales-order lines are records already issued to a third party, so they keep
the unit they were issued in."""
from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

MIN_REASON = 5


def _linked_lines() -> list[tuple[type, str, str, str]]:
    """(model, item-id column, unit column, words) for every operational line
    that copies the item's unit."""
    from app.modules.accounts.models.vendor_catalog_item import VendorCatalogItem
    from app.modules.design.models.bom import DesignBomLine
    from app.modules.electrical.models.bom import ElectricalBomItem
    from app.modules.erp.models.service_material import ServiceMaterial
    from app.modules.hydraulic.models.spare_part import HydSparePart
    from app.modules.p2p.models.goods_receipt import P2PGoodsReceiptItem
    from app.modules.p2p.models.p2p_request_item import P2PRequestItem
    from app.modules.p2p.models.purchase_order import P2PPurchaseOrderItem
    from app.modules.p2p.models.vendor_return import P2PVendorReturnItem
    from app.modules.production.models.cost_estimate import ProductionCostEstimateLine
    from app.modules.quality.models.inspection_call import QualityInspectionCall
    from app.modules.quality.models.inspection_lot import QualityInspectionLot
    from app.modules.quality.models.ncr import QualityNcr
    from app.modules.store.models.pre_po_receipt import StorePrePoReceiptItem

    return [
        (P2PRequestItem, "store_item_id", "unit", "purchase requisition line"),
        (P2PPurchaseOrderItem, "store_item_id", "unit", "PO line"),
        (P2PGoodsReceiptItem, "store_item_id", "unit", "GRN line"),
        (StorePrePoReceiptItem, "store_item_id", "unit", "Before-PO receipt line"),
        (P2PVendorReturnItem, "store_item_id", "unit", "vendor return line"),
        (VendorCatalogItem, "store_item_id", "unit", "vendor catalog line"),
        (QualityInspectionLot, "item_id", "uom", "quality inspection lot"),
        (QualityInspectionCall, "item_id", "uom", "inspection call"),
        (QualityNcr, "item_id", "uom", "NCR"),
        (DesignBomLine, "store_item_id", "uom", "design BOM line"),
        (ElectricalBomItem, "store_item_id", "uom", "electrical BOM line"),
        (HydSparePart, "store_item_id", "uom", "hydraulic spare part"),
        (ServiceMaterial, "store_item_id", "unit", "service material line"),
        (ProductionCostEstimateLine, "item_id", "uom", "cost estimate line"),
    ]


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def count_lines(db: Session, item_id: int, unit: str | None) -> list[tuple[str, int]]:
    """How many lines of each kind carry this item's current unit name."""
    old = (unit or "").strip().upper()
    out: list[tuple[str, int]] = []
    for model, item_col, unit_col, words in _linked_lines():
        col = getattr(model, unit_col)
        q = db.query(func.count(model.id)).filter(getattr(model, item_col) == item_id)
        q = q.filter(func.upper(func.trim(col)) == old) if old else q.filter(col.is_(None))
        n = q.scalar() or 0
        if n:
            out.append((words, int(n)))
    return out


def rename_everywhere(db: Session, item_id: int, old_unit: str | None, new_unit: str) -> list[str]:
    """Write `new_unit` on every line of the item that still says the old
    unit (or has none). Returns the counts in words, e.g. ["3 PO lines"]."""
    old = (old_unit or "").strip().upper()
    done: list[str] = []
    for model, item_col, unit_col, words in _linked_lines():
        col = getattr(model, unit_col)
        cond = [getattr(model, item_col) == item_id]
        cond.append(func.upper(func.trim(col)) == old if old else col.is_(None))
        n = db.query(model).filter(*cond).update({unit_col: new_unit}, synchronize_session=False)
        if n:
            done.append(_plural(int(n), words))
    return done
