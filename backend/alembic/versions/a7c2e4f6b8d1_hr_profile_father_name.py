"""HR employee record: Father's name (owner, 2026-12-03)

Family details on the employee form now ask for the father's name. It is also printed on the statutory
registers (Register of Adult Workers asks for "Father's / husband's name"). Nullable text column, idempotent.

Revision ID: a7c2e4f6b8d1
Revises: f2b4d6f8a0c3
"""
import sqlalchemy as sa
from alembic import op

revision = "a7c2e4f6b8d1"
down_revision = "f2b4d6f8a0c3"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return table in insp.get_table_names() and column in {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    if not _has_column("hr_employee_profiles", "father_name"):
        op.add_column("hr_employee_profiles", sa.Column("father_name", sa.String(150), nullable=True))


def downgrade() -> None:
    if _has_column("hr_employee_profiles", "father_name"):
        op.drop_column("hr_employee_profiles", "father_name")
