"""CRM: "Set as default" for payment terms and document categories (owner, 2026-12-10)

One payment term may be the default (a new quotation offers it first) and one document
category may be the default (an upload starts on it). Existing rows are not defaults.

Revision ID: c3d7e1a9f5b2
Revises: c1d3e5f7a9b2
"""
import sqlalchemy as sa
from alembic import op

revision = "c3d7e1a9f5b2"
down_revision = "c1d3e5f7a9b2"
branch_labels = None
depends_on = None

TABLES = ("crm_payment_terms", "crm_document_categories")


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return table in insp.get_table_names() and column in {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    for table in TABLES:
        if not _has_column(table, "is_default"):
            op.add_column(table, sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    for table in TABLES:
        if _has_column(table, "is_default"):
            op.drop_column(table, "is_default")
