"""HR: employee profile change requests (owner, 2026-12-09)

Employees no longer edit their own HR record; they request a change and HR approves it.

Revision ID: f4c8a2e6b1d3
Revises: e2b4c6d8f0a1
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f4c8a2e6b1d3"
down_revision = "e2b4c6d8f0a1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "hr_profile_change_requests",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("profile_id", sa.Integer(), sa.ForeignKey("hr_employee_profiles.id"), nullable=False),
        sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("changes", postgresql.JSONB(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("decided_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_hr_profile_change_requests_profile_id", "hr_profile_change_requests", ["profile_id"])
    op.create_index("ix_hr_profile_change_requests_requested_by_id", "hr_profile_change_requests", ["requested_by_id"])
    op.create_index("ix_hr_profile_change_requests_status", "hr_profile_change_requests", ["status"])


def downgrade() -> None:
    op.drop_table("hr_profile_change_requests")
