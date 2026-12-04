"""Employee documents - previous employment (owner, 2026-12-04)

user_documents gets three optional columns for documents from an employee's
past employers (document type "Previous Employment": experience / relieving
letter, payslips, offer letter, Form 16, service certificate):
- previous_company: the past employer's name
- period_from / period_to: the period the document covers (optional)

Idempotent.

Revision ID: 293359aef091
Revises: adb76064413c
"""
import sqlalchemy as sa
from alembic import op

revision = "293359aef091"
down_revision = "adb76064413c"
branch_labels = None
depends_on = None

TABLE = "user_documents"


def _columns() -> set[str]:
    insp = sa.inspect(op.get_bind())
    if TABLE not in insp.get_table_names():
        return set()
    return {c["name"] for c in insp.get_columns(TABLE)}


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if TABLE not in insp.get_table_names():
        return
    cols = _columns()
    if "previous_company" not in cols:
        op.add_column(TABLE, sa.Column("previous_company", sa.String(200), nullable=True))
    if "period_from" not in cols:
        op.add_column(TABLE, sa.Column("period_from", sa.Date(), nullable=True))
    if "period_to" not in cols:
        op.add_column(TABLE, sa.Column("period_to", sa.Date(), nullable=True))


def downgrade() -> None:
    cols = _columns()
    for name in ("period_to", "period_from", "previous_company"):
        if name in cols:
            op.drop_column(TABLE, name)
