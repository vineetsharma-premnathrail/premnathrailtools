"""HR: Attendance ID per biometric machine (owner, 2026-12-08).

The Employee ID is HR's own number and is not the machine's User ID. Each machine
numbers its users itself, so one employee can have a different code on every
machine: hr_biometric_codes holds (employee record, machine, code).

Back-fill: a code saved earlier in the old single "Biometric code" field was the
person's machine User ID, so it is copied to every machine already registered
(skipped where that machine already has the code for someone else).

Idempotent.

Revision ID: e0014b8d8be4
Revises: d7a3e5b9c1f4
"""
import sqlalchemy as sa
from alembic import op

revision = "e0014b8d8be4"
down_revision = "d7a3e5b9c1f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("hr_biometric_codes"):
        op.create_table(
            "hr_biometric_codes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("profile_id", sa.Integer(), sa.ForeignKey("hr_employee_profiles.id", ondelete="CASCADE"), nullable=False),
            sa.Column("device_id", sa.Integer(), sa.ForeignKey("hr_biometric_devices.id", ondelete="CASCADE"), nullable=False),
            sa.Column("code", sa.String(20), nullable=False),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint("device_id", "code", name="uq_hr_biometric_code_device_code"),
            sa.UniqueConstraint("profile_id", "device_id", name="uq_hr_biometric_code_profile_device"),
        )
        op.create_index("ix_hr_biometric_codes_profile_id", "hr_biometric_codes", ["profile_id"])
        op.create_index("ix_hr_biometric_codes_device_id", "hr_biometric_codes", ["device_id"])

    op.execute(sa.text("""
        INSERT INTO hr_biometric_codes (profile_id, device_id, code, created_at, updated_at)
        SELECT p.id, d.id, UPPER(TRIM(p.biometric_code)), now(), now()
        FROM hr_employee_profiles p CROSS JOIN hr_biometric_devices d
        WHERE p.biometric_code IS NOT NULL AND TRIM(p.biometric_code) <> ''
          AND NOT EXISTS (SELECT 1 FROM hr_biometric_codes c
                          WHERE c.device_id = d.id
                            AND (c.code = UPPER(TRIM(p.biometric_code)) OR c.profile_id = p.id))
    """))


def downgrade() -> None:
    op.drop_table("hr_biometric_codes")
