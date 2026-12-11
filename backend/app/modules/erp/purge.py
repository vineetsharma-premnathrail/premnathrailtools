"""Permanent delete ("purge") of Service records already in the Recycle Bin — admin only.

Owner decision 2026-12-10: a normal user only restores from the Recycle Bin; a portal admin may remove a
soft-deleted service request or machine for good, with a written reason (core/admin_override.py).

A purge never leaves another module pointing at nothing: every table in the schema with a foreign key to
the record (outside the record's own child rows, which go with it) is checked first, and the purge is
refused — naming the documents — while any row still points at it. Audit rows stay (they are history).
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.base import Base

# Child tables that belong to the record and are removed with it.
SR_OWN_TABLES = frozenset({
    "erp_service_materials", "erp_service_material_attachments", "erp_service_request_attachments", "erp_service_visits",
})
MACHINE_OWN_TABLES = frozenset({"erp_project_attachments", "erp_project_attachment_shares", "erp_project_letters"})

# Plain words for the tables most likely to block a purge (others fall back to the table name).
_TABLE_LABELS = {
    "store_material_issues": "Store material issue",
    "store_serial_numbers": "Store serial number",
    "sales_order_service_requests": "sales order",
    "erp_service_requests": "service request",
    "erp_service_contract_machines": "service contract",
    "production_work_orders": "production work order",
    "production_rrv_builds": "RRV build",
}


def _label(table: str) -> str:
    return _TABLE_LABELS.get(table, table.replace("_", " "))


def blocking_references(db: Session, target_table: str, record_id: int, own_tables: frozenset[str]) -> list[str]:
    """Rows in other tables whose foreign key points at `target_table.id == record_id`."""
    hits: list[str] = []
    for table in Base.metadata.tables.values():
        if table.name in own_tables or table.name == target_table:
            continue
        for fk in table.foreign_keys:
            if fk.column.table.name != target_table or fk.column.name != "id":
                continue
            n = db.execute(select(func.count()).select_from(table).where(fk.parent == record_id)).scalar() or 0
            if n:
                hits.append(f"{n} {_label(table.name)} row{'s' if n != 1 else ''}")
    return hits
