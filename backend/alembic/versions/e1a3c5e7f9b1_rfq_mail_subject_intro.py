"""RFQ vendor email as edited on the RFQ form: rfqs.mail_subject, rfqs.mail_intro (owner, 2026-12-03)

Both nullable; NULL = the standard wording. Idempotent (skips a column that already exists).

Revision ID: e1a3c5e7f9b1
Revises: d8f0b2c4e6a8
"""
import sqlalchemy as sa
from alembic import op

revision = "e1a3c5e7f9b1"
down_revision = "d8f0b2c4e6a8"
branch_labels = None
depends_on = None


def _cols() -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns("rfqs")}


def upgrade() -> None:
    have = _cols()
    if "mail_subject" not in have:
        op.add_column("rfqs", sa.Column("mail_subject", sa.String(250), nullable=True))
    if "mail_intro" not in have:
        op.add_column("rfqs", sa.Column("mail_intro", sa.Text(), nullable=True))


def downgrade() -> None:
    have = _cols()
    if "mail_intro" in have:
        op.drop_column("rfqs", "mail_intro")
    if "mail_subject" in have:
        op.drop_column("rfqs", "mail_subject")
