from __future__ import annotations
from datetime import datetime
from sqlalchemy import String, Integer, Text, ForeignKey, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.mixins import TimestampMixin, SoftDeleteMixin


class CrmDocument(Base, TimestampMixin, SoftDeleteMixin):
    """A file uploaded against an Inquiry/Tender, stored in SharePoint (only the
    pointer/metadata lives here — the actual bytes live in SharePoint)."""

    __tablename__ = "crm_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    related_module: Mapped[str] = mapped_column(String(30), nullable=False)
    related_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    related_sub_module: Mapped[str | None] = mapped_column(String(30), nullable=True)
    related_sub_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    universal_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    folder_type: Mapped[str] = mapped_column(String(20), nullable=False)
    doc_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    sharepoint_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    sharepoint_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    org_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("crm_organizations.id"), nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # True only for the generated Technical Offer Request PDF itself and the
    # specific reference documents the sender picked (body.document_ids) when
    # sending it — NOT every document under the same inquiry/tender. Lets
    # get_document_content() grant cross-department access to exactly the
    # docs that were actually shared, instead of the whole related_id.
    shared_via_tor: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    # R&D's one-click "Share with BD" (2026-12-01): set = the file is listed under the inquiry's /
    # tender's Internal Documents in CRM for everyone who can see that record. NULL = R&D only.
    shared_with_bd_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    shared_with_bd_by_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
