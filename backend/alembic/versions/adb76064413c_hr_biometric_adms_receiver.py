"""HR biometric machines - ADMS push receiver, Phase 0 (owner, 2026-12-04)

- hr_biometric_devices: one row per eSSL / ZKTeco machine serial number
  (name, direction in/out/both, active, last seen, last upload pointer).
- hr_adms_requests: every request a machine sends, stored as received and
  never changed (later phases parse it into punches).
- hr_employee_profiles.biometric_code: the person's User ID on the machines,
  unique - machine punches are linked to the employee through it.

Idempotent.

Revision ID: adb76064413c
Revises: e6a8c0d2f4b9
"""
import sqlalchemy as sa
from alembic import op

revision = "adb76064413c"
down_revision = "e6a8c0d2f4b9"
branch_labels = None
depends_on = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    existing = _tables()
    if "hr_biometric_devices" not in existing:
        op.create_table(
            "hr_biometric_devices",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("serial_no", sa.String(40), nullable=False),
            sa.Column("name", sa.String(100), nullable=True),
            sa.Column("direction", sa.String(10), nullable=False, server_default="both"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_ip", sa.String(64), nullable=True),
            sa.Column("last_info", sa.Text(), nullable=True),
            sa.Column("last_attlog_stamp", sa.String(40), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
        op.create_index("ix_hr_biometric_devices_serial_no", "hr_biometric_devices", ["serial_no"], unique=True)

    if "hr_adms_requests" not in existing:
        op.create_table(
            "hr_adms_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("received_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("serial_no", sa.String(40), nullable=True),
            sa.Column("method", sa.String(8), nullable=False),
            sa.Column("endpoint", sa.String(40), nullable=False),
            sa.Column("table_name", sa.String(30), nullable=True),
            sa.Column("query_string", sa.Text(), nullable=True),
            sa.Column("remote_ip", sa.String(64), nullable=True),
            sa.Column("content_type", sa.String(100), nullable=True),
            sa.Column("body", sa.Text(), nullable=True),
            sa.Column("body_bytes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("line_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("reply", sa.Text(), nullable=True),
        )
        op.create_index("ix_hr_adms_requests_received_at", "hr_adms_requests", ["received_at"])
        op.create_index("ix_hr_adms_requests_serial_no", "hr_adms_requests", ["serial_no"])
        op.create_index("ix_hr_adms_requests_table_name", "hr_adms_requests", ["table_name"])

    cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("hr_employee_profiles")}
    if "biometric_code" not in cols:
        op.add_column("hr_employee_profiles", sa.Column("biometric_code", sa.String(20), nullable=True))
        op.create_index("ix_hr_employee_profiles_biometric_code", "hr_employee_profiles", ["biometric_code"], unique=True)


def downgrade() -> None:
    cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("hr_employee_profiles")}
    if "biometric_code" in cols:
        op.drop_index("ix_hr_employee_profiles_biometric_code", table_name="hr_employee_profiles")
        op.drop_column("hr_employee_profiles", "biometric_code")
    existing = _tables()
    if "hr_adms_requests" in existing:
        op.drop_table("hr_adms_requests")
    if "hr_biometric_devices" in existing:
        op.drop_table("hr_biometric_devices")
