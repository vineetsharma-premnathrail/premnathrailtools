"""HR biometric machines: approval + connection test columns (owner, 2026-12-04).

- approved_at / approved_by_id: machines are accepted from any network (no office-IP
  list), so a new machine waits for HR's one-time approval. Machines already
  registered before this change are marked approved.
- test_*: HR's "Check connection" queues an INFO command for the machine; these hold
  the command id, when it was asked, picked up and answered, and the reply.

Idempotent.

Revision ID: b3e9d1f7a5c2
Revises: 03d6fe4998ba
"""
import sqlalchemy as sa
from alembic import op

revision = "b3e9d1f7a5c2"
down_revision = "03d6fe4998ba"
branch_labels = None
depends_on = None

COLUMNS = (
    ("approved_at", sa.DateTime(timezone=True)),
    ("test_cmd_id", sa.Integer()),
    ("test_requested_at", sa.DateTime(timezone=True)),
    ("test_sent_at", sa.DateTime(timezone=True)),
    ("test_answered_at", sa.DateTime(timezone=True)),
    ("test_reply", sa.Text()),
)


def _cols() -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns("hr_biometric_devices")}


def upgrade() -> None:
    have = _cols()
    for name, type_ in COLUMNS:
        if name not in have:
            op.add_column("hr_biometric_devices", sa.Column(name, type_, nullable=True))
            if name == "approved_at":
                op.execute("UPDATE hr_biometric_devices SET approved_at = COALESCE(first_seen_at, now())")
    if "approved_by_id" not in have:
        op.add_column("hr_biometric_devices", sa.Column(
            "approved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))


def downgrade() -> None:
    have = _cols()
    if "approved_by_id" in have:
        op.drop_column("hr_biometric_devices", "approved_by_id")
    for name, _ in reversed(COLUMNS):
        if name in have:
            op.drop_column("hr_biometric_devices", name)
