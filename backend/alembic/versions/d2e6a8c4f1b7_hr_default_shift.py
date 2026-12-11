"""HR record actions (2026-12-10): one shift can be marked the company default.

Adds hr_shifts.is_default (boolean, default false). Defensive: a column that already exists is left alone.

Revision ID: d2e6a8c4f1b7
Revises: c4f1a7d9e2b6
"""
import sqlalchemy as sa
from alembic import op

revision = "d2e6a8c4f1b7"
down_revision = "c4f1a7d9e2b6"
branch_labels = None
depends_on = None


def _has(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return table in insp.get_table_names() and column in {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    if not _has("hr_shifts", "is_default"):
        op.add_column("hr_shifts", sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.text("false")))


def downgrade() -> None:
    if _has("hr_shifts", "is_default"):
        op.drop_column("hr_shifts", "is_default")
