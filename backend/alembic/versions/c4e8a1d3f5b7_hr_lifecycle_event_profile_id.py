"""HR lifecycle events target HR employee records (2026-12-03)

HR › Lifecycle now follows the HR employee records, including people with no portal login (factory,
housekeeping, pantry, contract staff). An event names the HR record in `profile_id`; `user_id` stays
for account holders (and for joinings that start before the record exists). user_id was already
nullable. Existing events are back-filled from hr_employee_profiles.user_id. Idempotent.

Revision ID: c4e8a1d3f5b7
Revises: a7c2e4f6b8d1
"""
import sqlalchemy as sa
from alembic import op

revision = "c4e8a1d3f5b7"
down_revision = "a7c2e4f6b8d1"
branch_labels = None
depends_on = None

TABLE = "hr_lifecycle_events"
INDEX = "ix_hr_lifecycle_events_profile_id"
FK = "fk_hr_lifecycle_events_profile_id"


def _insp():
    return sa.inspect(op.get_bind())


def _has_table(table: str) -> bool:
    return table in _insp().get_table_names()


def _has_column(table: str, column: str) -> bool:
    return _has_table(table) and column in {c["name"] for c in _insp().get_columns(table)}


def upgrade() -> None:
    if not _has_table(TABLE):
        return
    if not _has_column(TABLE, "profile_id"):
        op.add_column(TABLE, sa.Column("profile_id", sa.Integer(), nullable=True))
    if FK not in {fk.get("name") for fk in _insp().get_foreign_keys(TABLE)}:
        op.create_foreign_key(FK, TABLE, "hr_employee_profiles", ["profile_id"], ["id"], ondelete="SET NULL")
    if INDEX not in {ix["name"] for ix in _insp().get_indexes(TABLE)}:
        op.create_index(INDEX, TABLE, ["profile_id"])
    # user_id is nullable already (joinings start before the account exists); make sure.
    user_col = next((c for c in _insp().get_columns(TABLE) if c["name"] == "user_id"), None)
    if user_col is not None and not user_col.get("nullable", True):
        op.alter_column(TABLE, "user_id", existing_type=sa.Integer(), nullable=True)
    op.execute(
        "UPDATE hr_lifecycle_events e SET profile_id = p.id FROM hr_employee_profiles p "
        "WHERE e.profile_id IS NULL AND e.user_id IS NOT NULL AND p.user_id = e.user_id"
    )


def downgrade() -> None:
    if not _has_column(TABLE, "profile_id"):
        return
    # Events of people without a login keep their row (candidate_name holds the person's name); no data is deleted.
    if INDEX in {ix["name"] for ix in _insp().get_indexes(TABLE)}:
        op.drop_index(INDEX, table_name=TABLE)
    if FK in {fk.get("name") for fk in _insp().get_foreign_keys(TABLE)}:
        op.drop_constraint(FK, TABLE, type_="foreignkey")
    op.drop_column(TABLE, "profile_id")
