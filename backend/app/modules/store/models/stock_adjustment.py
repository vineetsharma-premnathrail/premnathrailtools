from __future__ import annotations
from datetime import date, datetime
from sqlalchemy import String, Integer, Float, Date, DateTime, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.mixins import TimestampMixin


# cancelled = the creator withdrew it from approval (central approval engine).
STOCK_ADJUSTMENT_STATUSES = ("pending_approval", "approved", "rejected", "cancelled", "reversed")  # reversed = admin reversal (2026-12-10)


class StoreStockAdjustment(Base, TimestampMixin):
    """A stock-count correction at one warehouse — once approved, posts an
    adjustment_in or adjustment_out transaction per line depending on the
    sign of (actual_quantity - existing_quantity). existing_quantity is read
    from the live balance server-side at creation (count) time, not taken
    from the client, so it can't be spoofed to fabricate a difference.

    Maker-checker on the central approval engine (workflow
    "store.stock_adjustment"): created as `pending_approval` with nothing
    posted; the approver the workflow resolves (by default the Store Manager
    named in `approved_by_id`, never the creator) approves — which posts the
    stored per-line difference — or rejects it. After a decision
    `approved_by_id` holds who actually decided."""

    __tablename__ = "store_stock_adjustments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    adjustment_number: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    location_id: Mapped[int] = mapped_column(ForeignKey("store_locations.id"), nullable=False)

    adjustment_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending_approval", server_default="approved", nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    items: Mapped[list["StoreStockAdjustmentItem"]] = relationship(
        "StoreStockAdjustmentItem", back_populates="adjustment", cascade="all, delete-orphan"
    )


class StoreStockAdjustmentItem(Base, TimestampMixin):
    __tablename__ = "store_stock_adjustment_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    adjustment_id: Mapped[int] = mapped_column(ForeignKey("store_stock_adjustments.id"), nullable=False)
    item_id: Mapped[int] = mapped_column(ForeignKey("store_items.id"), nullable=False)
    existing_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    actual_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    difference: Mapped[float] = mapped_column(Float, nullable=False)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Bin-wise physical count: the bin whose stock this line corrects (WM).
    bin_id: Mapped[int | None] = mapped_column(ForeignKey("store_bins.id"), nullable=True)

    adjustment: Mapped["StoreStockAdjustment"] = relationship("StoreStockAdjustment", back_populates="items")
