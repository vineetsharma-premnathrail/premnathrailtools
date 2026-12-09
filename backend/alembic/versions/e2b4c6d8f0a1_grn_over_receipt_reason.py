"""GRN line: reason for receiving more than the PO had pending (owner, 2026-12-09)

Revision ID: e2b4c6d8f0a1
Revises: d7f1a3c5e9b2
"""
import sqlalchemy as sa
from alembic import op

revision = "e2b4c6d8f0a1"
down_revision = "d7f1a3c5e9b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("p2p_goods_receipt_items", sa.Column("over_receipt_reason", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("p2p_goods_receipt_items", "over_receipt_reason")
