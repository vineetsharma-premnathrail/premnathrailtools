"""Material issue: typed project and machine (owner, 2026-12-09)

The project on a Production / Project-site issue and the machine on a Maintenance issue are typed by hand for now,
not picked from a list.

Revision ID: d7f1a3c5e9b2
Revises: c6e9f2a4b8d1
"""
import sqlalchemy as sa
from alembic import op

revision = "d7f1a3c5e9b2"
down_revision = "c6e9f2a4b8d1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("store_material_issues", sa.Column("project_text", sa.String(150), nullable=True))
    op.add_column("store_material_issues", sa.Column("asset_text", sa.String(150), nullable=True))


def downgrade() -> None:
    op.drop_column("store_material_issues", "asset_text")
    op.drop_column("store_material_issues", "project_text")
