from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.main.models.user import User
    from app.modules.p2p.models.rfq import RFQ


class RFQNotifyUser(Base, TimestampMixin):
    """A person the buyer copied on the RFQ ("CC"). They get one notification when the RFQ is
    submitted (notified_at) and may open it read-only whatever their Procurement data scope says.
    They approve nothing. Internal people are never copied on the vendor email."""

    __tablename__ = "rfq_notify_users"
    __table_args__ = (UniqueConstraint("rfq_id", "user_id", name="uq_rfq_notify_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rfq_id: Mapped[int] = mapped_column(Integer, ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    added_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # Set when the notification went out; None while the RFQ is still a draft.
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    rfq: Mapped["RFQ"] = relationship("RFQ", back_populates="notify_users")
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
