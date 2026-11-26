from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.p2p.models.p2p_request import P2PRequest
    from app.modules.main.models.user import User


class P2PRequestNotifyUser(Base, TimestampMixin):
    """A person the requester asked to be told about the requisition (owner,
    2026-11-23: "notify other department person that this PR was created") —
    the "CC" of a requisition. They get one notification when it is submitted
    (notified_at), and may open it read-only whatever their Procurement data
    scope says. They do not approve anything."""

    __tablename__ = "p2p_request_notify_users"
    __table_args__ = (UniqueConstraint("p2p_request_id", "user_id", name="uq_p2p_request_notify_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    p2p_request_id: Mapped[int] = mapped_column(Integer, ForeignKey("p2p_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    added_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # Set when the notification went out; None while the requisition is still a draft.
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    p2p_request: Mapped["P2PRequest"] = relationship("P2PRequest", back_populates="notify_users")
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
