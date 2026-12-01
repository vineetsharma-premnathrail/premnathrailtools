from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.main.models.user import User
    from app.modules.p2p.models.rfq import RFQ
    from app.modules.p2p.models.rfq_reopen_request import RFQReopenRequest
    from app.modules.p2p.models.vendor_quotation import VendorQuotation

RFQ_HANDOFF_MAIL_STATUSES = ("sent", "partial", "failed", "links_only")


class RFQVendorHandoff(Base, TimestampMixin):
    """One awarded vendor of an RFQ handed to Accounts ("Send to Accounts"): the PO desk's work item.
    A live handoff has withdrawn_at NULL; at most one live handoff per (RFQ, vendor quotation).
    Its sub-state (awaiting PO / draft / in approval / approved / released / closed) is derived from
    the live POs of (rfq_id, vendor_quotation_id), never stored."""

    __tablename__ = "rfq_vendor_handoffs"
    __table_args__ = (
        Index("uq_rfq_vendor_handoffs_live", "rfq_id", "vendor_quotation_id", unique=True,
              postgresql_where=text("withdrawn_at IS NULL"), sqlite_where=text("withdrawn_at IS NULL")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rfq_id: Mapped[int] = mapped_column(Integer, ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False, index=True)
    vendor_quotation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("p2p_vendor_quotations.id", ondelete="RESTRICT"), nullable=False, index=True)
    vendor_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True)
    vendor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    # True when no non-cancelled PO ever went to this vendor before (the PO desk checks its papers).
    is_new_vendor: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    sent_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The buyer's delivery time for this vendor in days after the PO (owner, 2026-11-30); Accounts' Upload PO sets the PO's
    # expected delivery = PO date + these days.
    delivery_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # sent | partial | failed | links_only (files too big to attach). A mail failure never rolls the handoff back.
    mail_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    mail_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Set while a reopen request covering this vendor is pending (cleared when it is decided).
    reopen_request_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rfq_reopen_requests.id", ondelete="SET NULL"), nullable=True, index=True)

    rfq: Mapped["RFQ"] = relationship("RFQ", back_populates="handoffs")
    vendor_quotation: Mapped["VendorQuotation"] = relationship("VendorQuotation")
    sent_by: Mapped["User | None"] = relationship("User", foreign_keys=[sent_by_id])
    # KYC (2026-11-26): a NEW vendor's papers (GST certificate, bank proof) are checked by a PO desk user - not the
    # person who chose the vendor - before the desk may upload its PO.
    papers_checked_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    papers_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    papers_check_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    reopen_request: Mapped["RFQReopenRequest | None"] = relationship("RFQReopenRequest", foreign_keys=[reopen_request_id])
    shared_documents: Mapped[list["RFQSharedDocument"]] = relationship(
        "RFQSharedDocument", back_populates="handoff", cascade="all, delete-orphan", order_by="RFQSharedDocument.id"
    )


class RFQSharedDocument(Base, TimestampMixin):
    """A vendor-master file (GST certificate, cancelled cheque, ...) the buyer shared with the PO
    desk in one handoff. file_name / doc_type / file_size are a snapshot; vendor_document_id turns
    NULL if the vendor file is later deleted."""

    __tablename__ = "rfq_shared_documents"
    __table_args__ = (UniqueConstraint("handoff_id", "vendor_document_id", name="uq_rfq_shared_documents_handoff_doc"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    handoff_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rfq_vendor_handoffs.id", ondelete="CASCADE"), nullable=False, index=True)
    vendor_document_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("vendor_documents.id", ondelete="SET NULL"), nullable=True, index=True)
    doc_type: Mapped[str] = mapped_column(String(30), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    shared_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    handoff: Mapped["RFQVendorHandoff"] = relationship("RFQVendorHandoff", back_populates="shared_documents")
