"""HR lifecycle: worker category on a joining (owner, 2026-12-07).

A joining raised for a new joiner's name now records the Worker Category
(office, factory, housekeeping, pantry, other); completing the joining
creates the HR employee record with it. Events of other types leave it null.

Idempotent.

Revision ID: c4f2a8e6d1b9
Revises: b3e9d1f7a5c2
"""
import sqlalchemy as sa
from alembic import op

revision = "c4f2a8e6d1b9"
down_revision = "b3e9d1f7a5c2"
branch_labels = None
depends_on = None


def _cols() -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns("hr_lifecycle_events")}


def upgrade() -> None:
    if "worker_type" not in _cols():
        op.add_column("hr_lifecycle_events", sa.Column("worker_type", sa.String(20), nullable=True))


def downgrade() -> None:
    if "worker_type" in _cols():
        op.drop_column("hr_lifecycle_events", "worker_type")
