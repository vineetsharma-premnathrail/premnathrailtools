"""HR Add Employee form rework (owner, 2026-12-04)

- hr_employee_profiles: first_name / middle_name / last_name (full_name is composed from them),
  worker_type_other / gender_other / marital_status_other (the text typed when 'Other' is picked),
  reporting_profile_id (supervisor picked from HR's own employee records), work_site_id.
- hr_work_sites: sites HR adds from the form's Plant / Site dropdown by name (plant optional).
- Grades Skilled / Semi-Skilled / Unskilled / Trainee added when missing.
- Overtime Eligible is no longer asked (everyone is eligible): stored 'No' values are cleared.
- Backfills: name parts split from full_name; reporting_profile_id from the manager's own HR record.

Idempotent.

Revision ID: e6a8c0d2f4b9
Revises: d5f7b9c1e3a2
"""
import sqlalchemy as sa
from alembic import op

revision = "e6a8c0d2f4b9"
down_revision = "d5f7b9c1e3a2"
branch_labels = None
depends_on = None

T = "hr_employee_profiles"
GRADES = (("SKL", "Skilled", 3), ("SSK", "Semi-Skilled", 2), ("USK", "Unskilled", 1), ("TRN", "Trainee", 0))


def _insp():
    return sa.inspect(op.get_bind())


def _has_table(table: str) -> bool:
    return table in _insp().get_table_names()


def _has_column(table: str, column: str) -> bool:
    return _has_table(table) and column in {c["name"] for c in _insp().get_columns(table)}


def upgrade() -> None:
    if not _has_table("hr_work_sites"):
        op.create_table(
            "hr_work_sites",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("branch_id", sa.Integer(), sa.ForeignKey("branches.id"), nullable=True),
            sa.Column("name", sa.String(150), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index("ix_hr_work_sites_branch_id", "hr_work_sites", ["branch_id"])
        op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_hr_work_sites_branch_name ON hr_work_sites (coalesce(branch_id, 0), lower(name))")

    for name, typ in (("first_name", sa.String(60)), ("middle_name", sa.String(60)), ("last_name", sa.String(60)),
                      ("worker_type_other", sa.String(100)), ("gender_other", sa.String(50)), ("marital_status_other", sa.String(50))):
        if not _has_column(T, name):
            op.add_column(T, sa.Column(name, typ, nullable=True))
    if not _has_column(T, "reporting_profile_id"):
        op.add_column(T, sa.Column("reporting_profile_id", sa.Integer(), sa.ForeignKey(f"{T}.id", ondelete="SET NULL"), nullable=True))
        op.create_index("ix_hr_employee_profiles_reporting_profile_id", T, ["reporting_profile_id"])
    if not _has_column(T, "work_site_id"):
        op.add_column(T, sa.Column("work_site_id", sa.Integer(), sa.ForeignKey("hr_work_sites.id", ondelete="SET NULL"), nullable=True))
        op.create_index("ix_hr_employee_profiles_work_site_id", T, ["work_site_id"])

    # Name parts from the full name: first word, last word, the rest in the middle.
    op.execute(rf"""
        UPDATE {T} SET
          first_name = left(split_part(btrim(full_name), ' ', 1), 60),
          last_name = CASE WHEN position(' ' in btrim(full_name)) > 0
                           THEN left(regexp_replace(btrim(full_name), '^.*\s', ''), 60) END,
          middle_name = NULLIF(left(btrim(regexp_replace(regexp_replace(btrim(full_name), '^\S+', ''), '\S+$', '')), 60), '')
        WHERE full_name IS NOT NULL AND btrim(full_name) <> '' AND first_name IS NULL
    """)
    # Supervisor as an HR record: the manager account's own profile.
    op.execute(f"""
        UPDATE {T} p SET reporting_profile_id = m.id
        FROM {T} m
        WHERE p.reporting_manager_id IS NOT NULL AND p.reporting_profile_id IS NULL AND m.user_id = p.reporting_manager_id
    """)
    # Everyone is eligible for overtime now; NULL already means eligible.
    op.execute(f"UPDATE {T} SET ot_eligible = NULL WHERE ot_eligible IS FALSE")

    for code, name, level in GRADES:
        op.execute(sa.text(
            "INSERT INTO hr_grades (code, name, level, is_active, created_at, updated_at) "
            "SELECT :code, :name, :level, true, now(), now() "
            "WHERE NOT EXISTS (SELECT 1 FROM hr_grades WHERE upper(code) = :code OR lower(name) = lower(:name))"
        ).bindparams(code=code, name=name, level=level))


def downgrade() -> None:
    for col in ("work_site_id", "reporting_profile_id", "marital_status_other", "gender_other", "worker_type_other",
                "last_name", "middle_name", "first_name"):
        if _has_column(T, col):
            op.drop_column(T, col)
    if _has_table("hr_work_sites"):
        op.drop_table("hr_work_sites")
