"""Purchase orders: the two terms pages sent behind the Tally PO, and when the PO was mailed to the vendor

Owner, 2026-12-01: p2p_purchase_orders.terms_pages (JSON, this PO's own values of the page-2 fields and page-3 text;
NULL = the Procurement > Settings template), sent_to_vendor_at / sent_to_vendor_by_id (the buyer's last
"Send to vendor"). All nullable; existing POs keep NULL.

Idempotent (inspector-guarded). Downgrade drops only these columns, if present.

Revision ID: e2b4d6f8a0c3
Revises: d1f3a5c7e9b2
"""
import sqlalchemy as sa
from alembic import op

revision = "e2b4d6f8a0c3"
down_revision = "d1f3a5c7e9b2"
branch_labels = None
depends_on = None

TABLE = "p2p_purchase_orders"


def _cols() -> set[str]:
    insp = sa.inspect(op.get_bind())
    return {c["name"] for c in insp.get_columns(TABLE)} if TABLE in insp.get_table_names() else set()


def upgrade() -> None:
    have = _cols()
    if "terms_pages" not in have:
        op.add_column(TABLE, sa.Column("terms_pages", sa.JSON(), nullable=True))
    if "sent_to_vendor_at" not in have:
        op.add_column(TABLE, sa.Column("sent_to_vendor_at", sa.DateTime(timezone=True), nullable=True))
    if "sent_to_vendor_by_id" not in have:
        op.add_column(TABLE, sa.Column("sent_to_vendor_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))


def downgrade() -> None:
    have = _cols()
    for col in ("sent_to_vendor_by_id", "sent_to_vendor_at", "terms_pages"):
        if col in have:
            op.drop_column(TABLE, col)
