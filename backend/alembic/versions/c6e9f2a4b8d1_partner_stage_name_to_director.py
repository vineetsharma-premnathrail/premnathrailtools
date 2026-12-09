"""Approval history: the final stage is "Director (final approval)" (the approver rule picks the company Directors /
partners), but steps saved before the rename still carry the old name "Partner (final approval)" and the approval
timeline showed it (owner, 2026-12-09: "jab Director hai to Partner kyu aata hai"). Renames the stored stage name of
those steps, and of any workflow stage still named that way. Who approved, when and why are not touched. Idempotent;
downgrade changes nothing.

Revision ID: c6e9f2a4b8d1
Revises: b5d8e1f3a7c9
"""
import sqlalchemy as sa
from alembic import op

revision = "c6e9f2a4b8d1"
down_revision = "b5d8e1f3a7c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    steps = bind.execute(sa.text(
        "UPDATE approval_request_steps SET stage_name = 'Director' || substr(stage_name, 8) WHERE stage_name LIKE 'Partner%'"))
    stages = bind.execute(sa.text(
        "UPDATE approval_workflow_stages SET name = 'Director' || substr(name, 8) WHERE name LIKE 'Partner%'"))
    print(f"approval stage names Partner -> Director: {steps.rowcount} step(s), {stages.rowcount} workflow stage(s)")


def downgrade() -> None:
    pass
