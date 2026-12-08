"""HR: attendance, punches, corrections, overtime, roster and leave belong to the
HR record, not the portal login (owner, 2026-12-08: "not needed to portal").

Expand phase (docs/agent-runs/2026-12-05-hr-record-employee-master/spec.md DR-6):
- every table gets a nullable, indexed `profile_id` FK to hr_employee_profiles
  (RESTRICT: history keeps its person);
- `user_id` becomes nullable (no-login people have none); it stays as the account
  attached when the row was written;
- back-fill profile_id from the record whose user_id = row.user_id; rows of an
  account with no HR record keep profile_id NULL (never deleted, hidden from HR
  screens; DR-13) and are counted in the log;
- the per-person unique keys move from user_id to profile_id;
- leave requests and corrections get `entered_by_id` (HR entering for a no-login person).

Idempotent: every step checks what already exists.

Revision ID: f3b8c2d6a9e1
Revises: e0014b8d8be4
"""
import logging

import sqlalchemy as sa
from alembic import op

revision = "f3b8c2d6a9e1"
down_revision = "e0014b8d8be4"
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TABLES = (
    "hr_attendance", "hr_attendance_regularizations", "hr_punches", "hr_overtime",
    "hr_shift_roster", "hr_leave_balances", "hr_leave_requests",
)
# table -> (old unique name, new unique name, columns after profile_id)
UNIQUES = {
    "hr_attendance": ("uq_hr_attendance_user_date", "uq_hr_attendance_profile_date", ["attendance_date"]),
    "hr_punches": ("uq_hr_punch_user_time", "uq_hr_punch_profile_time", ["punched_at"]),
    "hr_shift_roster": ("uq_hr_shift_roster_user_date", "uq_hr_shift_roster_profile_date", ["roster_date"]),
    "hr_leave_balances": ("uq_hr_leave_balances_user_type_year", "uq_hr_leave_balances_profile_type_year", ["leave_type_id", "year"]),
}
ENTERED_BY = ("hr_leave_requests", "hr_attendance_regularizations")


def _cols(insp, table):
    return {c["name"] for c in insp.get_columns(table)}


def _uniques(insp, table):
    return {u["name"] for u in insp.get_unique_constraints(table)} | {
        i["name"] for i in insp.get_indexes(table) if i.get("unique")}


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    for t in TABLES:
        if not insp.has_table(t):
            continue
        if "profile_id" not in _cols(insp, t):
            op.add_column(t, sa.Column("profile_id", sa.Integer(), nullable=True))
            op.create_foreign_key(f"fk_{t}_profile_id", t, "hr_employee_profiles", ["profile_id"], ["id"], ondelete="RESTRICT")
            op.create_index(f"ix_{t}_profile_id", t, ["profile_id"])
        op.alter_column(t, "user_id", existing_type=sa.Integer(), nullable=True)
        filled = bind.execute(sa.text(
            f"UPDATE {t} SET profile_id = p.id FROM hr_employee_profiles p "
            f"WHERE {t}.profile_id IS NULL AND {t}.user_id IS NOT NULL AND p.user_id = {t}.user_id")).rowcount
        left = bind.execute(sa.text(f"SELECT count(*) FROM {t} WHERE profile_id IS NULL")).scalar()
        log.info("%s: profile_id filled on %s row(s); %s row(s) have no HR record (kept, hidden from HR screens)", t, filled, left)

    insp = sa.inspect(bind)
    for t, (old, new, rest) in UNIQUES.items():
        if not insp.has_table(t):
            continue
        names = _uniques(insp, t)
        if new not in names:
            op.create_unique_constraint(new, t, ["profile_id", *rest])
        if old in names:
            op.drop_constraint(old, t, type_="unique")

    insp = sa.inspect(bind)
    for t in ENTERED_BY:
        if insp.has_table(t) and "entered_by_id" not in _cols(insp, t):
            op.add_column(t, sa.Column("entered_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True))


def downgrade() -> None:
    # Expand-only change: profile_id is ignored by older code. Restore the user-based
    # unique keys and drop the new columns; user_id stays nullable (rows of no-login
    # people have none and are never deleted).
    bind = op.get_bind()
    insp = sa.inspect(bind)
    for t in ENTERED_BY:
        if insp.has_table(t) and "entered_by_id" in _cols(insp, t):
            op.drop_column(t, "entered_by_id")
    for t, (old, new, rest) in UNIQUES.items():
        if not insp.has_table(t):
            continue
        names = _uniques(insp, t)
        if new in names:
            op.drop_constraint(new, t, type_="unique")
        if old not in names:
            op.create_unique_constraint(old, t, ["user_id", *rest])
    for t in TABLES:
        if insp.has_table(t) and "profile_id" in _cols(insp, t):
            op.drop_index(f"ix_{t}_profile_id", table_name=t)
            op.drop_constraint(f"fk_{t}_profile_id", t, type_="foreignkey")
            op.drop_column(t, "profile_id")
