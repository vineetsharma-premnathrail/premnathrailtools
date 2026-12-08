"""Raw time events from biometric terminals (SAP PT_ERL00 / CC1 upload).

Every punch is kept as loaded (one row per employee per timestamp — the
same punch loaded twice is a duplicate and skipped). Evaluation
(services/punches.derive_day) turns a day's punches into the attendance
row: first IN = check-in, last OUT = check-out, inside the shift window
(night shifts span midnight). Exceptions (single punch, IN without OUT,
duplicate within the debounce window) are listed, never guessed.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin

PUNCH_DIRECTIONS = ("in", "out")
# gps = My Attendance check-in / check-out from a phone browser (services/geo_punch.py).
PUNCH_SOURCES = ("biometric", "manual", "gps")
# Only 'verified' punches count in attendance (derive_day). A phone punch
# outside every punch location is 'pending' until the reporting manager
# approves it; 'rejected' never counts.
PUNCH_STATUSES = ("verified", "pending", "rejected")


class HrPunch(Base, TimestampMixin):
    __tablename__ = "hr_punches"
    __table_args__ = (UniqueConstraint("profile_id", "punched_at", name="uq_hr_punch_profile_time"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    # The person (HR record): every read and write keys on this (owner, 2026-12-08: attendance needs no portal login).
    # user_id is the account attached at the time the row was written - informational, empty for no-login people.
    profile_id: Mapped[int | None] = mapped_column(ForeignKey("hr_employee_profiles.id", ondelete="RESTRICT"), index=True, nullable=True)
    punched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    direction: Mapped[str | None] = mapped_column(String(5), nullable=True)
    device_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="biometric", server_default="biometric", nullable=False)
    import_batch: Mapped[str | None] = mapped_column(String(40), index=True, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="verified", server_default="verified", index=True, nullable=False)
    # Phone (GPS) punches: where the phone said it was, how sure it was, the
    # nearest punch location and the distance to it, and the employee's reason
    # when the punch was outside every location.
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 7), nullable=True)
    accuracy_m: Mapped[Decimal | None] = mapped_column(Numeric(8, 1), nullable=True)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("hr_work_sites.id", ondelete="SET NULL"), index=True, nullable=True)
    distance_m: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
