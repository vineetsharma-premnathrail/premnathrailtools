"""CRM scope by user id: crm_tenders.bd_owner_id, crm_inquiries.followup_assigned_to_id, crm_activities.assigned_to_id

The CRM "assigned" data scope matched three records by display name, so two employees with the same
name saw each other's records. These nullable user-id columns let scope match by id. The text columns
stay (display and history).

Back-fill: each id is set from users where lower(trim(users.name)) = lower(trim(<text column>)) and
that name belongs to exactly one active user. Ambiguous or unknown names stay NULL (never guessed).

Idempotent (inspector-guarded). Nothing is dropped on upgrade. Downgrade drops only the three new
columns (and their index/FK), if present.

Revision ID: b6d8f0a2c4e7
Revises: a5c7e9b1d3f6
Create Date: 2026-11-27
"""
import sqlalchemy as sa
from alembic import op

revision = "b6d8f0a2c4e7"
down_revision = "a5c7e9b1d3f6"
branch_labels = None
depends_on = None

# (table, new id column, text column it is back-filled from)
_TARGETS = [
    ("crm_tenders", "bd_owner_id", "bd_owner"),
    ("crm_inquiries", "followup_assigned_to_id", "followup_assigned_to"),
    ("crm_activities", "assigned_to_id", "assigned_to"),
]


def _fk_name(table: str, col: str) -> str:
    return f"fk_{table}_{col}_users"


def _ix_name(table: str, col: str) -> str:
    return f"ix_{table}_{col}"


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())
    for table, col, text_col in _TARGETS:
        if table not in tables:
            continue
        cols = {c["name"] for c in insp.get_columns(table)}
        if col not in cols:
            op.add_column(table, sa.Column(col, sa.Integer(), nullable=True))
        insp = sa.inspect(bind)
        if (col,) not in {tuple(fk["constrained_columns"]) for fk in insp.get_foreign_keys(table)}:
            op.create_foreign_key(_fk_name(table, col), table, "users", [col], ["id"], ondelete="SET NULL")
        if not any(ix["name"] == _ix_name(table, col) for ix in insp.get_indexes(table)):
            op.create_index(_ix_name(table, col), table, [col])
        if text_col in {c["name"] for c in insp.get_columns(table)}:
            # Only names held by exactly one active user are matched; the rest stay NULL.
            op.execute(sa.text(
                f"""
                UPDATE {table} AS t
                SET {col} = u.id
                FROM (
                    SELECT min(id) AS id, lower(trim(name)) AS nm
                    FROM users
                    WHERE is_active IS TRUE AND name IS NOT NULL AND trim(name) <> ''
                    GROUP BY lower(trim(name))
                    HAVING count(*) = 1
                ) AS u
                WHERE t.{col} IS NULL
                  AND t.{text_col} IS NOT NULL
                  AND lower(trim(t.{text_col})) = u.nm
                """
            ))


def downgrade() -> None:
    bind = op.get_bind()
    for table, col, _text in reversed(_TARGETS):
        insp = sa.inspect(bind)
        if table not in insp.get_table_names():
            continue
        if col not in {c["name"] for c in insp.get_columns(table)}:
            continue
        for ix in insp.get_indexes(table):
            if ix["name"] == _ix_name(table, col):
                op.drop_index(ix["name"], table_name=table)
        for fk in insp.get_foreign_keys(table):
            if tuple(fk["constrained_columns"]) == (col,) and fk.get("name"):
                op.drop_constraint(fk["name"], table, type_="foreignkey")
        op.drop_column(table, col)
