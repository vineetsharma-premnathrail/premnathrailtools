"""HR employee profile: PF / ESIC applicable flags (owner, 2026-12-04).

Revision ID: 03d6fe4998ba
Revises: d8a4f6b2c0e7
"""
import sqlalchemy as sa
from alembic import op

revision = "03d6fe4998ba"
down_revision = "d8a4f6b2c0e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("hr_employee_profiles", sa.Column("pf_applicable", sa.Boolean(), nullable=True))
    op.add_column("hr_employee_profiles", sa.Column("esic_applicable", sa.Boolean(), nullable=True))
    # Records that already carry a number are clearly covered.
    op.execute("UPDATE hr_employee_profiles SET pf_applicable = TRUE WHERE uan_number IS NOT NULL AND uan_number <> ''")
    op.execute("UPDATE hr_employee_profiles SET esic_applicable = TRUE WHERE esic_number IS NOT NULL AND esic_number <> ''")


def downgrade() -> None:
    op.drop_column("hr_employee_profiles", "esic_applicable")
    op.drop_column("hr_employee_profiles", "pf_applicable")
