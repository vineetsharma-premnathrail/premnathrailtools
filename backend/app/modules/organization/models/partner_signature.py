from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, deferred, mapped_column

from app.db.base import Base


class PartnerSignature(Base):
    """A Partner's signature image (owner, 2026-12-01), set in Organization › Info › Partners.

    Stamped on documents a Partner approves - first the uploaded Tally PO (p2p/po_signature.py) - at the
    position set in that module's Settings. The image is cleaned on upload (white background made transparent,
    trimmed, re-encoded as PNG), so only a plain PNG is ever stored. Kept in the database, not SharePoint: it is
    small, and the PDF is stamped on every download. One row per Partner; removed when they stop being a Partner."""

    __tablename__ = "partner_signatures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    image_png: Mapped[bytes] = deferred(mapped_column(LargeBinary, nullable=False))
    width_px: Mapped[int] = mapped_column(Integer, nullable=False)
    height_px: Mapped[int] = mapped_column(Integer, nullable=False)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    uploaded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
