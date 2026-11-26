"""Payment run lines remember the vendor bank details that were approved (security finding FIN-1)

Revision ID: e3a9c5d7b1f2
Revises: b7e2d4a9c1f3
Create Date: 2026-11-25
"""
import sqlalchemy as sa
from alembic import op

revision = "e3a9c5d7b1f2"
down_revision = "b7e2d4a9c1f3"
branch_labels = None
depends_on = None

_TABLE = "accounts_payment_proposal_lines"
_COLUMNS = (
    ("beneficiary_name", sa.String(200)),
    ("beneficiary_account", sa.String(50)),
    ("beneficiary_ifsc", sa.String(20)),
    ("beneficiary_bank", sa.String(200)),
    ("bank_snapshot_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    bind = op.get_bind()
    existing = {c["name"] for c in sa.inspect(bind).get_columns(_TABLE)}
    for name, type_ in _COLUMNS:
        if name not in existing:
            op.add_column(_TABLE, sa.Column(name, type_, nullable=True))

    # Back-fill executed runs only (their bank file needs it), with today's
    # vendor bank details - the best record there is. Submitted / approved runs
    # stay empty on purpose: execute refuses them, so they are rebuilt and
    # approved with the bank account the approver actually saw.
    op.execute(
        """
        UPDATE accounts_payment_proposal_lines AS l
        SET beneficiary_name = COALESCE(NULLIF(TRIM(v.account_holder_name), ''), v.name),
            beneficiary_account = v.bank_account_no,
            beneficiary_ifsc = v.ifsc_code,
            beneficiary_bank = v.bank_name,
            bank_snapshot_at = now()
        FROM accounts_payment_proposals AS p, vendors AS v
        WHERE p.id = l.proposal_id
          AND v.id = l.vendor_id
          AND p.status = 'executed'
          AND l.bank_snapshot_at IS NULL
        """
    )


def downgrade() -> None:
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(_TABLE)}
    for name, _type in reversed(_COLUMNS):
        if name in existing:
            op.drop_column(_TABLE, name)
