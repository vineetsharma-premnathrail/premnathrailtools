"""CRM documents: R&D files shared with the BD team

Owner, 2026-12-01: a one-click "Share with BD" on R&D › Requirement › Documents. crm_documents gets
shared_with_bd_at / shared_with_bd_by_id (NULL = not shared). A shared file is listed under the
inquiry's / tender's Internal Documents in CRM. Both nullable; existing rows keep NULL.

Idempotent (inspector-guarded). Downgrade drops only these columns, if present.

Revision ID: f3c5e7a9b1d4
Revises: e2b4d6f8a0c3
"""
import sqlalchemy as sa
from alembic import op

revision = "f3c5e7a9b1d4"
down_revision = "e2b4d6f8a0c3"
branch_labels = None
depends_on = None

TABLE = "crm_documents"


def _cols() -> set[str]:
    insp = sa.inspect(op.get_bind())
    return {c["name"] for c in insp.get_columns(TABLE)} if TABLE in insp.get_table_names() else set()


def upgrade() -> None:
    have = _cols()
    if "shared_with_bd_at" not in have:
        op.add_column(TABLE, sa.Column("shared_with_bd_at", sa.DateTime(timezone=True), nullable=True))
    if "shared_with_bd_by_id" not in have:
        op.add_column(TABLE, sa.Column("shared_with_bd_by_id", sa.Integer(), nullable=True))


def downgrade() -> None:
    have = _cols()
    for col in ("shared_with_bd_by_id", "shared_with_bd_at"):
        if col in have:
            op.drop_column(TABLE, col)
