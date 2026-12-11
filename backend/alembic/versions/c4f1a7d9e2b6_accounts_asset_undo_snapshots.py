"""Finance: undo of asset retirement / disposal keeps the asset's state before the event (2026-12-10)

An asset retirement (sale / scrap) and an asset disposal change the register row (cost, accumulated
depreciation, residual value, quantity, depreciated-up-to date, status). To undo one cleanly (reverse its
journal and put the asset back exactly as it was) the values before the event are stored on the event.
Rows recorded before this migration have no snapshot; their undo is refused with the reason.

Revision ID: c4f1a7d9e2b6
Revises: c3d7e1a9f5b2
"""
import sqlalchemy as sa
from alembic import op

revision = "c4f1a7d9e2b6"
down_revision = "c3d7e1a9f5b2"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    insp = sa.inspect(op.get_bind())
    if table not in insp.get_table_names():
        return True  # table missing: nothing to add (fresh installs create it from the models)
    return column in {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    if not _has_column("accounts_asset_retirements", "undo_snapshot"):
        op.add_column("accounts_asset_retirements", sa.Column("undo_snapshot", sa.JSON(), nullable=True))
    if not _has_column("accounts_fixed_assets", "disposal_snapshot"):
        op.add_column("accounts_fixed_assets", sa.Column("disposal_snapshot", sa.JSON(), nullable=True))


def downgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if "accounts_fixed_assets" in insp.get_table_names() and "disposal_snapshot" in {c["name"] for c in insp.get_columns("accounts_fixed_assets")}:
        op.drop_column("accounts_fixed_assets", "disposal_snapshot")
    if "accounts_asset_retirements" in insp.get_table_names() and "undo_snapshot" in {c["name"] for c in insp.get_columns("accounts_asset_retirements")}:
        op.drop_column("accounts_asset_retirements", "undo_snapshot")
