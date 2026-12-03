from __future__ import annotations
from datetime import date, datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, Integer, Boolean, Text, Date, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.p2p.models.rfq_attachment import RFQAttachment
    from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
    from app.modules.p2p.models.rfq_item import RFQItem
    from app.modules.p2p.models.rfq_notify_user import RFQNotifyUser
    from app.modules.p2p.models.vendor_quotation import VendorQuotation

# draft: still being filled in, editable by its creator/purchase team.
# locked: submitted — read-only for everyone except an admin override.
RFQ_STATUSES = ("draft", "locked")

RFQ_VENDOR_TIERS = ("L1", "L2", "L3", "L4")

# Where a (new-flow) RFQ stands once the buyer has submitted it. NULL = legacy RFQ (the buyer uploads
# the PO) or Before-PO plumbing. Written only by p2p/rfq_handoff.recompute.
RFQ_STAGES = ("selection", "sent_to_accounts", "po_uploaded", "released", "closed")
RFQ_STAGE_LABELS = {
    "selection": "Vendor selection",
    "sent_to_accounts": "With Accounts",
    "po_uploaded": "PO uploaded",
    "released": "Sent to store",
    "closed": "Closed",
}


class RFQ(Base, TimestampMixin):
    """A Request-for-Quotation raised against an approved P2PRequest. Carries
    up to 4 vendor quotation attachments (L1-L4, see RFQAttachment) plus the
    commercial terms agreed with the selected vendor. Once submitted
    (status='locked') it becomes read-only — see routes/rfq.py — except for
    an admin override edit, matching the rest of P2P's status-gated lock
    pattern (see close_p2p_request in routes/p2p_requests.py)."""

    __tablename__ = "rfqs"
    __table_args__ = (Index("ix_rfqs_p2p_request_id_buyer_id", "p2p_request_id", "buyer_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rfq_number: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    p2p_request_id: Mapped[int] = mapped_column(Integer, ForeignKey("p2p_requests.id"), nullable=False)

    status: Mapped[str] = mapped_column(String(10), default="draft", nullable=False)
    # Where this RFQ came from. NULL = a normal RFQ raised by Purchase; 'before_po' = the internal
    # plumbing behind a PO made from a Before-PO receipt - never shown in RFQ lists or counts.
    source: Mapped[str | None] = mapped_column(String(20), nullable=True)

    is_single_quotation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    single_quotation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)

    # When true, vendor quotations must pass a Technical Evaluation stage
    # before Commercial Evaluation opens; when false, that stage is skipped
    # entirely — see routes/rfq.py start_technical_evaluation /
    # start_commercial_evaluation.
    requires_technical_evaluation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    payment_terms: Mapped[str | None] = mapped_column(Text, nullable=True)
    delivery_lead_time: Mapped[str | None] = mapped_column(String(100), nullable=True)
    late_delivery_clause: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Company standard terms (Procurement → Settings) copied in when the RFQ is created; editable per RFQ.
    terms_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Emailed RFQ (2026-10-22): vendors invited by email (RFQVendorInvite) must
    # reply by this date; invite_message is the buyer's note in that email.
    quote_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    invite_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The vendor email as the purchaser edited it on the RFQ form (2026-12-03): subject (the RFQ number is added
    # when missing) and the opening message. None = the standard wording (rfq_mail.build_rfq_email).
    mail_subject: Mapped[str | None] = mapped_column(String(250), nullable=True)
    mail_intro: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    # One RFQ = one purchase requisition + ONE buyer + an explicit set of lines (rfq_items).
    # Several buyers can each raise their own RFQ on the same requisition. NULL only on RFQs
    # the migration could not attribute (user deleted).
    buyer_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    locked_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Send to Accounts progress, see RFQ_STAGES. NULL = legacy RFQ / Before-PO plumbing.
    stage: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)

    attachments: Mapped[list["RFQAttachment"]] = relationship(
        "RFQAttachment", back_populates="rfq", cascade="all, delete-orphan"
    )
    vendor_quotations: Mapped[list["VendorQuotation"]] = relationship(
        "VendorQuotation", back_populates="rfq", cascade="all, delete-orphan"
    )
    # The PR lines this RFQ asks quotes for (active line = withdrawn_at IS NULL).
    items: Mapped[list["RFQItem"]] = relationship(
        "RFQItem", back_populates="rfq", cascade="all, delete-orphan", order_by="RFQItem.id"
    )
    # People copied on the RFQ ("CC"): told once when it is submitted, may open it read-only.
    notify_users: Mapped[list["RFQNotifyUser"]] = relationship(
        "RFQNotifyUser", back_populates="rfq", cascade="all, delete-orphan", order_by="RFQNotifyUser.id"
    )
    # One row per vendor sent to Accounts (the PO desk's work queue).
    handoffs: Mapped[list["RFQVendorHandoff"]] = relationship(
        "RFQVendorHandoff", back_populates="rfq", cascade="all, delete-orphan", order_by="RFQVendorHandoff.id"
    )
