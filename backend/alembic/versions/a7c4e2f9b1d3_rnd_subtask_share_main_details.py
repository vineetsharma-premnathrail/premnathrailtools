"""R&D sub-tasks: the person who splits a task decides whether the sub-task's
assignee may see the main task's details (name, description, dates, priority).

Adds `share_main_details` (boolean, default false) to rnd_project_tasks and
rnd_requirement_tasks. Existing sub-tasks keep false (nothing they could not
see before becomes visible). Idempotent.

Revision ID: a7c4e2f9b1d3
Revises: e0014b8d8be4
"""
import sqlalchemy as sa
from alembic import op

revision = "a7c4e2f9b1d3"
down_revision = "e0014b8d8be4"
branch_labels = None
depends_on = None

TABLES = ("rnd_project_tasks", "rnd_requirement_tasks")
COLUMN = "share_main_details"


def _has_column(table: str) -> bool:
    return any(c["name"] == COLUMN for c in sa.inspect(op.get_bind()).get_columns(table))


def upgrade() -> None:
    for table in TABLES:
        if not _has_column(table):
            op.add_column(table, sa.Column(COLUMN, sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    for table in TABLES:
        if _has_column(table):
            op.drop_column(table, COLUMN)
