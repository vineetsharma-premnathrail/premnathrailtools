"""PM: main project -> sub projects (owner, 2026-12-09)

A main project is an umbrella over sub projects (one level). It carries no
work itself; status, progress, budget and dates roll up from its subs.
Every existing row stays a normal project (project_kind = 'project').

Revision ID: b8e2d4f6a0c3
Revises: f4c8a2e6b1d3
"""
import sqlalchemy as sa
from alembic import op

revision = "b8e2d4f6a0c3"
down_revision = "f4c8a2e6b1d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("pm_projects") as batch:
        batch.add_column(sa.Column("project_kind", sa.String(10), nullable=False, server_default="project"))
        batch.add_column(sa.Column("parent_project_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("held_by_parent", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.create_foreign_key("fk_pm_projects_parent_project_id", "pm_projects", ["parent_project_id"], ["id"], ondelete="RESTRICT")
        batch.create_index("ix_pm_projects_project_kind", ["project_kind"])
        batch.create_index("ix_pm_projects_parent_project_id", ["parent_project_id"])
        batch.create_check_constraint("ck_pm_projects_kind", "project_kind IN ('project', 'main')")
        batch.create_check_constraint("ck_pm_projects_main_no_parent", "NOT (project_kind = 'main' AND parent_project_id IS NOT NULL)")
        batch.create_check_constraint("ck_pm_projects_not_own_parent", "parent_project_id IS NULL OR parent_project_id <> id")


def downgrade() -> None:
    with op.batch_alter_table("pm_projects") as batch:
        batch.drop_constraint("ck_pm_projects_not_own_parent", type_="check")
        batch.drop_constraint("ck_pm_projects_main_no_parent", type_="check")
        batch.drop_constraint("ck_pm_projects_kind", type_="check")
        batch.drop_index("ix_pm_projects_parent_project_id")
        batch.drop_index("ix_pm_projects_project_kind")
        batch.drop_constraint("fk_pm_projects_parent_project_id", type_="foreignkey")
        batch.drop_column("held_by_parent")
        batch.drop_column("parent_project_id")
        batch.drop_column("project_kind")
