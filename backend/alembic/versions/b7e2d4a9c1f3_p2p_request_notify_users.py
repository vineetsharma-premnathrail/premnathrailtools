"""PR notify list: people the requester asks to be told that the requisition was raised

Revision ID: b7e2d4a9c1f3
Revises: d4e8b2f6a1c9
Create Date: 2026-11-23
"""
import sqlalchemy as sa
from alembic import op

revision = "b7e2d4a9c1f3"
down_revision = "d4e8b2f6a1c9"  # re-chained 2026-11-23: the lifecycle split was released first
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "p2p_request_notify_users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("p2p_request_id", sa.Integer(), sa.ForeignKey("p2p_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("added_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("notified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.UniqueConstraint("p2p_request_id", "user_id", name="uq_p2p_request_notify_user"),
    )
    op.create_index("ix_p2p_request_notify_users_p2p_request_id", "p2p_request_notify_users", ["p2p_request_id"])
    op.create_index("ix_p2p_request_notify_users_user_id", "p2p_request_notify_users", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_p2p_request_notify_users_user_id", table_name="p2p_request_notify_users")
    op.drop_index("ix_p2p_request_notify_users_p2p_request_id", table_name="p2p_request_notify_users")
    op.drop_table("p2p_request_notify_users")
