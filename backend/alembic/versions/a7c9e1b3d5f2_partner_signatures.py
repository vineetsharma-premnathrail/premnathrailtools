"""Partner signatures: one signature image per Partner, stamped on the documents they approve (first: the Tally PO)

Owner, 2026-12-01: Organization > Info > Partners can hold each Partner's signature; Procurement stamps the
approving Partner's signature on the uploaded Tally PO at the position set in Procurement > Settings.
New table partner_signatures (user_id unique, cleaned PNG bytes, size, who uploaded, when).

Idempotent (inspector-guarded). Downgrade drops the table, if present.

Revision ID: a7c9e1b3d5f2
Revises: f3c5e7a9b1d4
"""
import sqlalchemy as sa
from alembic import op

revision = "a7c9e1b3d5f2"
down_revision = "f3c5e7a9b1d4"
branch_labels = None
depends_on = None

TABLE = "partner_signatures"


def _exists() -> bool:
    return TABLE in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if _exists():
        return
    op.create_table(
        TABLE,
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("image_png", sa.LargeBinary(), nullable=False),
        sa.Column("width_px", sa.Integer(), nullable=False),
        sa.Column("height_px", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=True),
        sa.Column("uploaded_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_partner_signatures_user_id", TABLE, ["user_id"], unique=True)


def downgrade() -> None:
    if _exists():
        op.drop_index("ix_partner_signatures_user_id", table_name=TABLE)
        op.drop_table(TABLE)
