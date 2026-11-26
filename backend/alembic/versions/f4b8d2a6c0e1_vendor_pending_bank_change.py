"""Vendor bank-detail change waits for a second person's approval (security finding FIN-11)

Revision ID: f4b8d2a6c0e1
Revises: e3a9c5d7b1f2
Create Date: 2026-11-26
"""
import sqlalchemy as sa
from alembic import op

revision = "f4b8d2a6c0e1"
down_revision = "e3a9c5d7b1f2"
branch_labels = None
depends_on = None

_TABLE = "vendors"
_FK_NAME = "fk_vendors_pending_bank_requested_by_id_users"
_COLUMNS = (
    ("pending_bank_name", sa.String(150)),
    ("pending_bank_account_no", sa.String(50)),
    ("pending_ifsc_code", sa.String(20)),
    ("pending_account_holder_name", sa.String(150)),
    ("pending_bank_requested_by_id", sa.Integer()),
    ("pending_bank_requested_at", sa.DateTime(timezone=True)),
    ("bank_details_changed_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    existing = {c["name"] for c in insp.get_columns(_TABLE)}
    for name, type_ in _COLUMNS:
        if name not in existing:
            op.add_column(_TABLE, sa.Column(name, type_, nullable=True))

    fk_cols = {tuple(fk["constrained_columns"]) for fk in insp.get_foreign_keys(_TABLE)}
    if ("pending_bank_requested_by_id",) not in fk_cols:
        op.create_foreign_key(
            _FK_NAME, _TABLE, "users", ["pending_bank_requested_by_id"], ["id"], ondelete="SET NULL"
        )
    # No back-fill: bank_details_changed_at stays NULL for existing vendors
    # (nothing recent to flag), and no change is pending.


def downgrade() -> None:
    insp = sa.inspect(op.get_bind())
    existing = {c["name"] for c in insp.get_columns(_TABLE)}
    for fk in insp.get_foreign_keys(_TABLE):
        if fk["constrained_columns"] == ["pending_bank_requested_by_id"] and fk.get("name"):
            op.drop_constraint(fk["name"], _TABLE, type_="foreignkey")
    for name, _type in reversed(_COLUMNS):
        if name in existing:
            op.drop_column(_TABLE, name)
