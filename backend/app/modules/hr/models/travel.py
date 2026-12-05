from __future__ import annotations
from datetime import date, datetime, time
from decimal import Decimal
from sqlalchemy import String, Integer, Boolean, Text, Date, DateTime, Time, Numeric, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base
from app.db.mixins import TimestampMixin

TRAVEL_MODES = ("cab", "air", "train", "bus", "car", "company_vehicle", "other")
TRAVEL_STATUSES = ("pending", "approved", "rejected", "cancelled", "completed")


class HrTravelRequest(Base, TimestampMixin):
    """TR-YYYY-NNNN business travel request."""

    __tablename__ = "hr_travel_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_no: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    from_city: Mapped[str] = mapped_column(String(100), nullable=False)
    to_city: Mapped[str] = mapped_column(String(100), nullable=False)
    depart_date: Mapped[date] = mapped_column(Date, nullable=False)
    return_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Departure / return time of day (2026-12-04, owner #22). Optional so
    # requests raised before this change stay valid.
    depart_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    return_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    travel_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    accommodation_required: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    advance_required: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0, server_default="0", nullable=False)
    estimated_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    project_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending", index=True, nullable=False)
    approver_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    decided_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)


TRAVEL_DOC_TYPES = ("ticket", "booking", "approval_letter", "itinerary", "visa", "other")


class HrTravelAttachment(Base):
    """A file on a travel request (ticket, hotel booking, approval letter...).
    Stored in SharePoint; opened only through the backend so the request's
    own access rules apply (2026-12-04, owner #23)."""

    __tablename__ = "hr_travel_attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    travel_request_id: Mapped[int] = mapped_column(
        ForeignKey("hr_travel_requests.id", ondelete="CASCADE"), index=True, nullable=False)
    doc_type: Mapped[str] = mapped_column(String(30), default="other", server_default="other", nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    uploaded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=True)
