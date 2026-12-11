"""PM record actions (2026-12-10): a milestone's task can be cancelled with a reason, and a remark /
comment / chat message records when its author corrected it.

Adds pm_task_subtasks.cancel_reason, pm_task_updates.edited_at, pm_milestone_messages.edited_at.
Defensive: a column that already exists is left alone.

Revision ID: c1d3e5f7a9b2
Revises: b8e2d4f6a0c3
"""
import sqlalchemy as sa
from alembic import op

revision = "c1d3e5f7a9b2"
down_revision = "b8e2d4f6a0c3"
branch_labels = None
depends_on = None

_COLUMNS = (
    ("pm_task_subtasks", sa.Column("cancel_reason", sa.Text(), nullable=True)),
    ("pm_task_updates", sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True)),
    ("pm_milestone_messages", sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True)),
)


def _has(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return table in insp.get_table_names() and column in {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    for table, column in _COLUMNS:
        if not _has(table, column.name):
            op.add_column(table, column)


def downgrade() -> None:
    for table, column in reversed(_COLUMNS):
        if _has(table, column.name):
            op.drop_column(table, column.name)
