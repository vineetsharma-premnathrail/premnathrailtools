"""Employee profile change requests (owner, 2026-12-09: "user apne profile edit nahi kar sakte, request kar sakte hain").

An employee no longer edits their own HR record. From My HR they send the new values of their personal details
(contact, addresses, emergency contact, blood group, marital status) with a reason; HR approves it on the central
approval engine (hr.profile_change) and only then are the values written on the record. Rejected or cancelled
requests change nothing. One open request per employee at a time.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin

PROFILE_CHANGE_STATUSES = ("pending", "approved", "rejected", "cancelled")


class HrProfileChangeRequest(Base, TimestampMixin):
    __tablename__ = "hr_profile_change_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("hr_employee_profiles.id"), index=True, nullable=False)
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    # {field: {"old": value on the record when asked, "new": requested value}}
    changes: Mapped[dict] = mapped_column(JSONB, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending", index=True, nullable=False)
    decided_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
