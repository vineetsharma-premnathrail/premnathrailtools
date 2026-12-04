"""HR phone (GPS) attendance + General shift (owner, 2026-12-04)

- hr_work_sites: latitude, longitude, radius_m (default 200 m) - HR sets the
  punch locations in HR > Masters > Punch Locations.
- hr_punches: status ('verified' / 'pending' / 'rejected', existing rows and
  biometric / import punches = 'verified'), latitude, longitude, accuracy_m,
  location_id (nearest punch location), distance_m, reason (outside-location
  punch). Only verified punches count in attendance.
- hr_shifts: a "General" shift (GEN, 09:00-17:30, 10 min grace) is added when
  no shift named General / coded GEN exists, so HR has one to edit.

Idempotent.

Revision ID: c4e8a2f6b1d3
Revises: f2a6c8e0d4b1
"""
import sqlalchemy as sa
from alembic import op

revision = "c4e8a2f6b1d3"
down_revision = "f2a6c8e0d4b1"
branch_labels = None
depends_on = None


def _columns(table: str) -> set[str]:
    insp = sa.inspect(op.get_bind())
    if table not in insp.get_table_names():
        return set()
    return {c["name"] for c in insp.get_columns(table)}


def _indexes(table: str) -> set[str]:
    return {i["name"] for i in sa.inspect(op.get_bind()).get_indexes(table)}


def upgrade() -> None:
    sites = _columns("hr_work_sites")
    if sites:
        if "latitude" not in sites:
            op.add_column("hr_work_sites", sa.Column("latitude", sa.Numeric(10, 7), nullable=True))
        if "longitude" not in sites:
            op.add_column("hr_work_sites", sa.Column("longitude", sa.Numeric(10, 7), nullable=True))
        if "radius_m" not in sites:
            op.add_column("hr_work_sites", sa.Column("radius_m", sa.Integer(), nullable=False, server_default="200"))

    punches = _columns("hr_punches")
    if punches:
        if "status" not in punches:
            op.add_column("hr_punches", sa.Column("status", sa.String(20), nullable=False, server_default="verified"))
        if "latitude" not in punches:
            op.add_column("hr_punches", sa.Column("latitude", sa.Numeric(10, 7), nullable=True))
        if "longitude" not in punches:
            op.add_column("hr_punches", sa.Column("longitude", sa.Numeric(10, 7), nullable=True))
        if "accuracy_m" not in punches:
            op.add_column("hr_punches", sa.Column("accuracy_m", sa.Numeric(8, 1), nullable=True))
        if "location_id" not in punches:
            op.add_column("hr_punches", sa.Column("location_id", sa.Integer(), nullable=True))
            if sites:
                op.create_foreign_key("fk_hr_punches_location_id", "hr_punches", "hr_work_sites", ["location_id"], ["id"],
                                      ondelete="SET NULL")
        if "distance_m" not in punches:
            op.add_column("hr_punches", sa.Column("distance_m", sa.Integer(), nullable=True))
        if "reason" not in punches:
            op.add_column("hr_punches", sa.Column("reason", sa.Text(), nullable=True))
        idx = _indexes("hr_punches")
        if "ix_hr_punches_status" not in idx:
            op.create_index("ix_hr_punches_status", "hr_punches", ["status"])
        if "ix_hr_punches_location_id" not in idx:
            op.create_index("ix_hr_punches_location_id", "hr_punches", ["location_id"])

    if _columns("hr_shifts"):
        bind = op.get_bind()
        exists = bind.execute(sa.text(
            "SELECT 1 FROM hr_shifts WHERE lower(code) = 'gen' OR lower(name) IN ('general', 'general shift') LIMIT 1"
        )).first()
        if exists is None:
            bind.execute(sa.text(
                "INSERT INTO hr_shifts (code, name, start_time, end_time, grace_minutes, working_hours, is_night, is_active, "
                "created_at, updated_at) VALUES ('GEN', 'General', '09:00:00', '17:30:00', 10, 8.50, false, true, "
                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            ))


def downgrade() -> None:
    punches = _columns("hr_punches")
    if punches:
        idx = _indexes("hr_punches")
        for name in ("ix_hr_punches_location_id", "ix_hr_punches_status"):
            if name in idx:
                op.drop_index(name, table_name="hr_punches")
        fks = {f["name"] for f in sa.inspect(op.get_bind()).get_foreign_keys("hr_punches")}
        if "fk_hr_punches_location_id" in fks:
            op.drop_constraint("fk_hr_punches_location_id", "hr_punches", type_="foreignkey")
        for col in ("reason", "distance_m", "location_id", "accuracy_m", "longitude", "latitude", "status"):
            if col in punches:
                op.drop_column("hr_punches", col)
    sites = _columns("hr_work_sites")
    for col in ("radius_m", "longitude", "latitude"):
        if col in sites:
            op.drop_column("hr_work_sites", col)
    # The General shift is left in place: employees may already be on it.
