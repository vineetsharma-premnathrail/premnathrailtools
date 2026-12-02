from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, LargeBinary, String, func
from sqlalchemy.orm import Mapped, deferred, mapped_column

from app.db.base import Base


class CompanyStamp(Base):
    """The company stamp image (2026-12-02), set in Organization › Info.

    Stamped, together with the approving Partner's signature, on documents the company signs - first the uploaded
    Tally PO. Like the Partner signature it is cleaned on upload (white background made transparent, trimmed,
    re-encoded as PNG), so only a plain PNG is ever stored, in the database (small, stamped on every download).
    One row per company; removing the stamp deletes the row."""

    __tablename__ = "company_stamps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    image_png: Mapped[bytes] = deferred(mapped_column(LargeBinary, nullable=False))
    width_px: Mapped[int] = mapped_column(Integer, nullable=False)
    height_px: Mapped[int] = mapped_column(Integer, nullable=False)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    uploaded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
