from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.main.models.user import User
    from app.modules.p2p.models.rfq import RFQ

RFQ_REOPEN_STATUSES = ("pending", "approved", "rejected", "returned", "withdrawn")


class RFQReopenRequest(Base, TimestampMixin):
    """A request to take a vendor back from Accounts after Send to Accounts (or after its PO was
    made). Decided through the central approval engine (workflow key p2p.rfq_reopen: PO desk, then
    the RFQ buyer). The vendors it covers are the handoffs pointing at it (reopen_request_id).
    At most one pending request per RFQ."""

    __tablename__ = "rfq_reopen_requests"
    __table_args__ = (
        Index("uq_rfq_reopen_pending", "rfq_id", unique=True,
              postgresql_where=text("status = 'pending'"), sqlite_where=text("status = 'pending'")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rfq_id: Mapped[int] = mapped_column(Integer, ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    # pending | approved | rejected | returned | withdrawn
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending", nullable=False)
    requested_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The engine approval request that decides this one (matched on it, never on "the pending one of this RFQ").
    approval_request_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("approval_requests.id", ondelete="SET NULL"), nullable=True, index=True)

    rfq: Mapped["RFQ"] = relationship("RFQ")
    requested_by: Mapped["User | None"] = relationship("User", foreign_keys=[requested_by_id])
