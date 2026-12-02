"""Stored labels: "buyer" is now called "purchaser" (owner, 2026-12-02)

Only text people read changes; columns, rule keys and flags stay. Seeded labels that still carry the old word:
  * the reopen workflow stage 'RFQ buyer' -> 'RFQ purchaser'
  * the descriptions of the seeded Purchaser and Purchase Head roles (only while they still hold the seeded text).
Past approval request steps keep the names they were recorded with. Admin-renamed rows are not touched. Idempotent.

Revision ID: d8f0b2c4e6a8
Revises: c6e8a0b2d4f7
"""
import sqlalchemy as sa
from alembic import op

revision = "d8f0b2c4e6a8"
down_revision = "c6e8a0b2d4f7"
branch_labels = None
depends_on = None

STAGES = "approval_workflow_stages"
ROLES = "roles"
STAGE_NAMES = (("RFQ buyer", "RFQ purchaser"),)
ROLE_DESCRIPTIONS = (
    ("Purchaser", "Buyers: every requisition, RFQs, vendor quotes, PO upload and vendors.",
     "Purchasers: every requisition, RFQs, vendor quotes, PO upload and vendors."),
    ("Purchase Head", "Purchaser + every buyer's lines: re-assign buyers, award, upload POs and short-close.",
     "Purchaser + every purchaser's lines: re-assign purchasers, award, upload POs and short-close."),
)


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _run(forward: bool) -> None:
    bind = op.get_bind()
    tables = _tables()
    if STAGES in tables:
        for old, new in STAGE_NAMES:
            a, b = (old, new) if forward else (new, old)
            bind.execute(sa.text(f"UPDATE {STAGES} SET name = :b WHERE name = :a"), {"a": a, "b": b})
    if ROLES in tables:
        for name, old, new in ROLE_DESCRIPTIONS:
            a, b = (old, new) if forward else (new, old)
            bind.execute(sa.text(f"UPDATE {ROLES} SET description = :b WHERE name = :n AND description = :a"),
                         {"a": a, "b": b, "n": name})


def upgrade() -> None:
    _run(True)


def downgrade() -> None:
    _run(False)
