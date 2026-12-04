"""HR employee record: full Aadhaar number and family members (owner, 2026-12-03)

- aadhaar_number: the full 12-digit Aadhaar (owner's decision: stored as text, shown masked on screen).
  aadhaar_last4 stays and is kept in step with it; older records hold only the last 4.
- family_members: JSON list of {relation, name, mobile, date_of_birth, occupation, address,
  is_emergency_contact, is_dependent}.

Both nullable, idempotent.

Revision ID: d5f7b9c1e3a2
Revises: c4e8a1d3f5b7
"""
import sqlalchemy as sa
from alembic import op

revision = "d5f7b9c1e3a2"
down_revision = "c4e8a1d3f5b7"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return table in insp.get_table_names() and column in {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    if not _has_column("hr_employee_profiles", "aadhaar_number"):
        op.add_column("hr_employee_profiles", sa.Column("aadhaar_number", sa.String(12), nullable=True))
    if not _has_column("hr_employee_profiles", "family_members"):
        op.add_column("hr_employee_profiles", sa.Column("family_members", sa.JSON(), nullable=True))


def downgrade() -> None:
    for col in ("family_members", "aadhaar_number"):
        if _has_column("hr_employee_profiles", col):
            op.drop_column("hr_employee_profiles", col)
