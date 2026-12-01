from __future__ import annotations
from typing import TYPE_CHECKING
from datetime import date, datetime
from sqlalchemy import String, Integer, Text, Float, Date, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.mixins import TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.modules.crm.models.organization import Organization
    from app.modules.crm.models.tender import Tender

# Coded inquiry statuses — mirrors INQUIRY_STATUSES in frontend/src/components/crm/constants.ts.
# Lives on the model so the routes AND the visibility catalogue (core/features/crm.py) share one list.
INQ_STATUSES = [
    "Lead", "Requirement Received", "R&D / Technical Review", "Qualified Inquiry", "Quotation Sent",
    "Order Received", "Closed - Ordered", "Closed - Not Ordered",
]


class Inquiry(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "crm_inquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universal_id: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)

    org_id: Mapped[int] = mapped_column(Integer, ForeignKey("crm_organizations.id"), nullable=False, index=True)
    # Nullable at the DB level only for one pre-existing legacy record — new
    # inquiries always require a contact (see InquiryCreate.org_contact_id).
    org_contact_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("crm_org_contacts.id"), nullable=True)

    # The `inquiry_ref` column from a CRM bulk-import CSV (see
    # routes/bulk_import.py), scoped per organization — lets a LATER upload
    # of the same/updated file find this exact inquiry again by (org_id,
    # bulk_import_ref) and update it in place, instead of creating a
    # duplicate every time the file is re-imported. Null for any inquiry
    # created through the normal UI, which has no such concept.
    bulk_import_ref: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)

    # Document date: the day the customer raised it (user-editable, defaults to today).
    # created_at stays the system timestamp of when the record was entered.
    inquiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    railway_zone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    division: Mapped[str | None] = mapped_column(String(150), nullable=True)
    lead_source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bd_owner: Mapped[str | None] = mapped_column(String(150), nullable=True)
    sales_engineer: Mapped[str | None] = mapped_column(String(150), nullable=True)
    # Owners as users (CRM opportunity owner). The text columns above are kept in
    # step with the user's name (legacy rows, MoM, data scope by name).
    bd_owner_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    sales_engineer_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    status: Mapped[str] = mapped_column(String(50), default="Lead", nullable=False)
    current_stage: Mapped[str] = mapped_column(String(50), default="Requirement Received", nullable=False)
    # Free-text running note on where things stand right now — distinct from the
    # fixed `status`/`current_stage` values, edited independently and logged like
    # any other info field (see _write_spec_revision in routes/inquiries.py).
    current_status_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    product: Mapped[str | None] = mapped_column(String(255), nullable=True)
    product_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product_spec: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Product master link (COMMPR01 merge): set by exact code / name+model match or the
    # Product Mapping screen (products/linking.py); the text above stays as typed.
    product_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    required_delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delivery_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    requirement_desc: Mapped[str | None] = mapped_column(Text, nullable=True)
    project_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    inspection_req: Mapped[str | None] = mapped_column(String(255), nullable=True)
    warranty_req: Mapped[str | None] = mapped_column(String(255), nullable=True)

    budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    expected_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    probability: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expected_order_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="standard", nullable=False)  # standard | urgent
    # Win / loss (CRM opportunity) — required when the inquiry closes as not ordered.
    # Codes: crm/services/opportunity.py LOST_REASONS.
    lost_reason_code: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    lost_to_competitor: Mapped[str | None] = mapped_column(String(255), nullable=True)
    lost_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    next_followup_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    followup_priority: Mapped[str | None] = mapped_column(String(20), nullable=True)
    followup_assigned_to: Mapped[str | None] = mapped_column(String(150), nullable=True)
    followup_assigned_to_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    followup_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Technical Offer Request — button is enabled again whenever the inquiry is updated
    # after the last request was sent (technical_offer_sent_at < updated_at).
    technical_offer_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    technical_offer_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="inquiries")
    quotations: Mapped[list["Quotation"]] = relationship(
        "Quotation", back_populates="inquiry", cascade="all, delete-orphan"
    )
    # Extra products beyond the primary product/product_category/quantity/product_spec
    # fields above — an inquiry raised for several different products at once.
    additional_items: Mapped[list["InquiryLineItem"]] = relationship(
        "InquiryLineItem", back_populates="inquiry", cascade="all, delete-orphan", order_by="InquiryLineItem.sort_order"
    )


class InquiryLineItem(Base):
    __tablename__ = "crm_inquiry_line_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inquiry_id: Mapped[int] = mapped_column(Integer, ForeignKey("crm_inquiries.id"), nullable=False, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    product: Mapped[str | None] = mapped_column(String(255), nullable=True)
    product_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product_spec: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Product master link (COMMPR01 merge): set by exact code / name+model match or the
    # Product Mapping screen (products/linking.py); the text above stays as typed.
    product_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    quantity: Mapped[float | None] = mapped_column(Float, nullable=True)

    inquiry: Mapped["Inquiry"] = relationship("Inquiry", back_populates="additional_items")


class Quotation(Base):
    __tablename__ = "crm_quotations"
    # A quotation belongs to exactly one parent: an inquiry OR a tender (price bid).
    __table_args__ = (
        CheckConstraint("(inquiry_id IS NULL) <> (tender_id IS NULL)", name="ck_crm_quotations_one_parent"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inquiry_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("crm_inquiries.id"), nullable=True, index=True)
    tender_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("crm_tenders.id"), nullable=True, index=True)
    quot_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Base number ("QT-<inquiry-suffix>-<seq>") — never changes once assigned. The displayed
    # quot_number appends "-r<revision_number>" on top of this each time the quote is revised.
    quot_number_base: Mapped[str | None] = mapped_column(String(100), nullable=True)
    version: Mapped[str] = mapped_column(String(20), default="V1")
    revision_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quotation_type: Mapped[str] = mapped_column(String(20), default="Domestic", nullable=False)
    gst_type: Mapped[str] = mapped_column(String(20), default="CGST_SGST", nullable=False)
    quote_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    technical_offer_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    technical_offer_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # R&D Technical Offer this quotation quotes against (rnd_technical_offers.id);
    # number/date above are copied from it so the printed quotation never changes.
    technical_offer_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    client_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    client_contact_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    client_contact_email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    client_contact_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    # "itemwise" = qty x unit price + GST per line; "lumpsum" = items are a plain
    # Particulars list and `price` (+ lump_sum_gst_percent) is the whole offer's price.
    pricing_mode: Mapped[str] = mapped_column(String(20), default="itemwise", server_default="itemwise", nullable=False)
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    lump_sum_gst_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    delivery_time: Mapped[str | None] = mapped_column(String(150), nullable=True)
    payment_terms: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    customer_response: Mapped[str] = mapped_column(String(30), default="— Awaiting —")
    # Document status (SAP VA21-VA23) — the source of truth; customer_response is
    # its display mirror. draft → submitted → approved → sent → accepted / lost /
    # expired (crm/services/quotation_status.py). A content revision returns it to draft.
    status: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft", nullable=False, index=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    discount: Mapped[float | None] = mapped_column(Float, nullable=True)
    discount_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    quote_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Terms & Conditions written in the form's rich-text editor (sanitized HTML, 2026-11-18,
    # services/rich_terms.py). When set it is what the quotation prints; payment_terms /
    # quote_conditions / notes stay for older quotations and the mobile app.
    terms_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    inquiry: Mapped["Inquiry | None"] = relationship("Inquiry", back_populates="quotations")
    tender: Mapped["Tender | None"] = relationship("Tender", back_populates="quotations")
    items: Mapped[list["QuotationLineItem"]] = relationship(
        "QuotationLineItem", back_populates="quotation", cascade="all, delete-orphan", order_by="QuotationLineItem.sort_order"
    )


class QuotationLineItem(Base):
    __tablename__ = "crm_quotation_line_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quotation_id: Mapped[int] = mapped_column(Integer, ForeignKey("crm_quotations.id"), nullable=False, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_number: Mapped[str | None] = mapped_column(String(150), nullable=True)
    # Free-text sub-lines printed under the item name (e.g. "Total 1 year warranty").
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    gst_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    subtotal: Mapped[float | None] = mapped_column(Float, nullable=True)
    total: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Product master link (COMMPR01 merge): set by exact code / name+model match or the
    # Product Mapping screen (products/linking.py); the text above stays as typed.
    product_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    # Optional application (add-on) sold with the product on this line — a products row of
    # product_type 'application' (2026-10-28).
    application_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    # Pricing conditions (VK11): the price the conditions gave when the line was saved, and
    # why a different price / higher discount was typed (products/pricing.py).
    list_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    quotation: Mapped["Quotation"] = relationship("Quotation", back_populates="items")
