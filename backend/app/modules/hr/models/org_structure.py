"""HR Org Chart structure: positions, dated position holders, reporting-change
requests, the org change log and org snapshots.

Person-level reporting (User.reporting_manager_id / profile.reporting_profile_id)
stays the company-wide truth that approvals read. Everything here is additive:

- hr_positions              a seat in the structure (not a job title); headcount >= 1
- hr_position_assignments   dated holder history of a seat (profile based, so
                            no-login workers can hold seats)
- hr_reporting_changes      approval document for a manager change
- hr_org_changes            append-only business change log
- hr_org_snapshots          immutable JSON snapshots of the chart
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    JSON, BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index,
    Integer, String, Text, func, text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin

POSITION_STATUSES = ("active", "frozen", "closed")
POSITION_ASSIGNMENT_SOURCES = ("manual", "generate", "exit_close")

REPORTING_CHANGE_STATUSES = ("pending", "approved", "rejected", "returned", "cancelled")
REPORTING_CHANGE_SOURCES = ("drag_drop", "panel")

ORG_CHANGE_TYPES = (
    "manager_changed", "change_proposed", "change_rejected", "change_returned", "change_cancelled",
    "position_created", "position_updated", "position_moved", "position_closed", "position_deleted",
    "holder_assigned", "holder_removed", "snapshot_created",
)
ORG_CHANGE_SOURCES = ("org_chart", "profile_edit", "department", "lifecycle", "import", "sync", "job", "other")

SNAPSHOT_KINDS = ("auto", "manual")


class HrPosition(Base, TimestampMixin):
    __tablename__ = "hr_positions"
    __table_args__ = (
        CheckConstraint("headcount >= 1", name="ck_hr_positions_headcount_min"),
        CheckConstraint(
            "reports_to_position_id IS NULL OR reports_to_position_id <> id",
            name="ck_hr_positions_not_self_parent",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    designation_id: Mapped[int | None] = mapped_column(ForeignKey("hr_designations.id", ondelete="SET NULL"), index=True, nullable=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), index=True, nullable=True)
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id"), index=True, nullable=True)
    grade_id: Mapped[int | None] = mapped_column(ForeignKey("hr_grades.id"), nullable=True)
    reports_to_position_id: Mapped[int | None] = mapped_column(
        ForeignKey("hr_positions.id", ondelete="SET NULL"), index=True, nullable=True,
    )
    headcount: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    status: Mapped[str] = mapped_column(String(20), index=True, nullable=False, default="active", server_default="active")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Optimistic lock, same pattern as HrEmployeeProfile.
    lock_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    lock_changed_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    __mapper_args__ = {"version_id_col": lock_version}

    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class HrPositionAssignment(Base, TimestampMixin):
    __tablename__ = "hr_position_assignments"
    __table_args__ = (
        Index(
            "uq_hr_position_assignment_open_primary", "profile_id", unique=True,
            postgresql_where=text("valid_to IS NULL AND is_primary"), sqlite_where=text("valid_to IS NULL AND is_primary"),
        ),
        Index("ix_hr_position_assignments_position_valid_to", "position_id", "valid_to"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    position_id: Mapped[int] = mapped_column(ForeignKey("hr_positions.id", ondelete="RESTRICT"), index=True, nullable=False)
    profile_id: Mapped[int] = mapped_column(ForeignKey("hr_employee_profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="manual", server_default="manual")
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class HrReportingChange(Base, TimestampMixin):
    __tablename__ = "hr_reporting_changes"
    __table_args__ = (
        Index(
            "uq_hr_reporting_change_one_pending", "subject_profile_id", unique=True,
            postgresql_where=text("status = 'pending'"), sqlite_where=text("status = 'pending'"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    change_no: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), index=True, nullable=False, default="pending", server_default="pending")

    subject_profile_id: Mapped[int] = mapped_column(ForeignKey("hr_employee_profiles.id", ondelete="RESTRICT"), index=True, nullable=False)
    subject_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)

    from_manager_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    from_supervisor_profile_id: Mapped[int | None] = mapped_column(ForeignKey("hr_employee_profiles.id", ondelete="SET NULL"), nullable=True)
    # Both "to" columns NULL = the person ends up with no manager.
    to_manager_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    to_supervisor_profile_id: Mapped[int | None] = mapped_column(ForeignKey("hr_employee_profiles.id", ondelete="SET NULL"), nullable=True)

    move_position: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    from_reports_to_position_id: Mapped[int | None] = mapped_column(ForeignKey("hr_positions.id", ondelete="SET NULL"), nullable=True)
    to_reports_to_position_id: Mapped[int | None] = mapped_column(ForeignKey("hr_positions.id", ondelete="SET NULL"), nullable=True)

    reason: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str | None] = mapped_column(String(20), nullable=True)
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    decided_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class HrOrgChange(Base):
    """Append-only business log; never updated or deleted by the app."""
    __tablename__ = "hr_org_changes"
    __table_args__ = (
        Index("ix_hr_org_changes_subject_occurred", "subject_profile_id", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True, nullable=False)
    change_type: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    subject_profile_id: Mapped[int | None] = mapped_column(ForeignKey("hr_employee_profiles.id", ondelete="SET NULL"), index=True, nullable=True)
    subject_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    position_id: Mapped[int | None] = mapped_column(ForeignKey("hr_positions.id", ondelete="SET NULL"), index=True, nullable=True)
    request_id: Mapped[int | None] = mapped_column(ForeignKey("hr_reporting_changes.id", ondelete="SET NULL"), index=True, nullable=True)
    old_value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    new_value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str | None] = mapped_column(String(30), nullable=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class HrOrgSnapshot(Base, TimestampMixin):
    __tablename__ = "hr_org_snapshots"
    __table_args__ = (
        Index(
            "uq_hr_org_snapshot_auto_period", "period", unique=True,
            postgresql_where=text("kind = 'auto'"), sqlite_where=text("kind = 'auto'"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(10), nullable=False, default="manual", server_default="manual")
    period: Mapped[str | None] = mapped_column(String(7), nullable=True)  # 'YYYY-MM' for auto
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False)
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    node_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    position_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    vacant_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    department_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    level_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
