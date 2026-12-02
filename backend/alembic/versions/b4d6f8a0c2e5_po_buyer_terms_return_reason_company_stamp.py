"""PO buyer-terms step, approval return reason, company stamp image

Owner, 2026-12-02:
 - p2p_purchase_orders: waiting_on ('buyer_terms' | 'accounts_reupload' | NULL, indexed), terms_submitted_at,
   terms_submitted_by_id (FK users, SET NULL). Back-fill: draft POs that need a store release (the Accounts/PO-desk
   flow) are parked at 'buyer_terms'; POs already in approval or approved stay NULL.
 - approval_requests: return_reason VARCHAR(30) NULL.
 - New table company_stamps (company_id unique, cleaned PNG bytes, size, who uploaded, when).

Additive only: every new column is nullable, so live rows are untouched except the back-fill above.
Idempotent (inspector-guarded). Downgrade drops what this migration added, if present.

Revision ID: b4d6f8a0c2e5
Revises: a7c9e1b3d5f2
"""
import sqlalchemy as sa
from alembic import op

revision = "b4d6f8a0c2e5"
down_revision = "a7c9e1b3d5f2"
branch_labels = None
depends_on = None

PO = "p2p_purchase_orders"
PO_INDEX = "ix_p2p_purchase_orders_waiting_on"
APPROVAL = "approval_requests"
STAMP = "company_stamps"
STAMP_INDEX = "ix_company_stamps_company_id"


def _insp():
    return sa.inspect(op.get_bind())


def _tables() -> set[str]:
    return set(_insp().get_table_names())


def _cols(table: str) -> set[str]:
    return {c["name"] for c in _insp().get_columns(table)}


def _indexes(table: str) -> set[str]:
    return {i["name"] for i in _insp().get_indexes(table)}


def upgrade() -> None:
    tables = _tables()

    if PO in tables:
        cols = _cols(PO)
        if "waiting_on" not in cols:
            op.add_column(PO, sa.Column("waiting_on", sa.String(20), nullable=True))
        if "terms_submitted_at" not in cols:
            op.add_column(PO, sa.Column("terms_submitted_at", sa.DateTime(timezone=True), nullable=True))
        if "terms_submitted_by_id" not in cols:
            op.add_column(PO, sa.Column(
                "terms_submitted_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
        if PO_INDEX not in _indexes(PO):
            op.create_index(PO_INDEX, PO, ["waiting_on"])
        # Back-fill: only draft POs that Accounts released to the store flow; approved / in-approval POs stay NULL.
        op.execute(
            f"UPDATE {PO} SET waiting_on = 'buyer_terms' "
            "WHERE store_release_required IS TRUE AND status = 'draft' AND waiting_on IS NULL"
        )

    if APPROVAL in tables and "return_reason" not in _cols(APPROVAL):
        op.add_column(APPROVAL, sa.Column("return_reason", sa.String(30), nullable=True))

    if STAMP not in tables:
        op.create_table(
            STAMP,
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
            sa.Column("image_png", sa.LargeBinary(), nullable=False),
            sa.Column("width_px", sa.Integer(), nullable=False),
            sa.Column("height_px", sa.Integer(), nullable=False),
            sa.Column("original_filename", sa.String(255), nullable=True),
            sa.Column("uploaded_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index(STAMP_INDEX, STAMP, ["company_id"], unique=True)


def downgrade() -> None:
    tables = _tables()

    if STAMP in tables:
        if STAMP_INDEX in _indexes(STAMP):
            op.drop_index(STAMP_INDEX, table_name=STAMP)
        op.drop_table(STAMP)

    if APPROVAL in tables and "return_reason" in _cols(APPROVAL):
        op.drop_column(APPROVAL, "return_reason")

    if PO in tables:
        if PO_INDEX in _indexes(PO):
            op.drop_index(PO_INDEX, table_name=PO)
        cols = _cols(PO)
        for name in ("terms_submitted_by_id", "terms_submitted_at", "waiting_on"):
            if name in cols:
                op.drop_column(PO, name)
