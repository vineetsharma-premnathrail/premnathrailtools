"""Send to Accounts: the buyer's delivery time in days after the PO on each vendor hand-off (rfq_vendor_handoffs.delivery_days)

Owner, 2026-11-30: the buyer, who agreed the delivery with the vendor, fills "Delivery (days after PO)" when sending a
vendor to Accounts; when Accounts upload the PO, its expected delivery = PO date + these days. Accounts do not fill it.
Nullable: hand-offs sent before this keep NULL (their PO still takes the date typed at upload).

Idempotent (inspector-guarded). Downgrade drops only the new column, if present.

Revision ID: c8e2a4f6b9d1
Revises: b6d8f0a2c4e7
"""
import sqlalchemy as sa
from alembic import op

revision = "c8e2a4f6b9d1"
down_revision = "b6d8f0a2c4e7"
branch_labels = None
depends_on = None

TABLE = "rfq_vendor_handoffs"
COL = "delivery_days"


def _has_column() -> bool:
    insp = sa.inspect(op.get_bind())
    return TABLE in insp.get_table_names() and COL in {c["name"] for c in insp.get_columns(TABLE)}


def upgrade() -> None:
    if not _has_column():
        op.add_column(TABLE, sa.Column(COL, sa.Integer(), nullable=True))


def downgrade() -> None:
    if _has_column():
        op.drop_column(TABLE, COL)
