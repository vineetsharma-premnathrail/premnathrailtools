from __future__ import annotations
from datetime import date, datetime
from sqlalchemy import JSON, Date, DateTime, String, Integer, ForeignKey, Text, event, func, select
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.modules.accounts.models._types import Money, Percent

REFERRAL_TYPES = ("employee", "external", "direct")
VENDOR_STATUSES = ("active", "inactive", "blocked")
GST_REGISTRATION_TYPES = ("regular", "composition", "unregistered", "overseas", "sez")


class Vendor(Base, TimestampMixin):
    """Vendor master, owned by Accounts. Not an extension of an existing
    table — no vendor master existed anywhere in this codebase before this
    (P2P only ever stored a vendor as free text; see
    old_docs/product/ACCOUNTS_MODULE_ROADMAP.md Phase 1 for that finding).
    Wiring P2P's free-text vendor fields to this master is a P2P-side
    follow-up, not done here."""

    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    gstin: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pan: Mapped[str | None] = mapped_column(String(15), nullable=True)
    # Drives input-tax eligibility: a composition or unregistered supplier
    # charges no GST, so their bill carries no input credit.
    gst_registration_type: Mapped[str] = mapped_column(String(20), nullable=False, default="regular")
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pin_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    contact_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    # Every contact person of the vendor (owner, 2026-12-01), each with several phones and emails:
    # [{"name", "designation", "phones": [...], "emails": [...]}]. The first one is the main contact and is copied into
    # contact_name / contact_phone / contact_email above, which RFQ / PO mails, exports and Finance keep reading.
    # NULL = a vendor saved before this field (its contact_* columns are its only contact). See services/vendor_contacts.py.
    contacts: Mapped[list | None] = mapped_column(JSON, nullable=True)

    bank_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    bank_account_no: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ifsc_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    account_holder_name: Mapped[str | None] = mapped_column(String(150), nullable=True)

    # A bank-detail change waits here for a second person's approval before it
    # replaces the live columns above (security finding FIN-11). All NULL = no
    # change pending. bank_details_changed_at = when the live details last
    # changed (NULL = never since this field existed); payment runs use it to
    # flag recently changed accounts.
    pending_bank_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    pending_bank_account_no: Mapped[str | None] = mapped_column(String(50), nullable=True)
    pending_ifsc_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pending_account_holder_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    pending_bank_requested_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    pending_bank_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    bank_details_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    credit_limit: Mapped[float | None] = mapped_column(Money, nullable=True)
    payment_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    early_payment_discount_pct: Mapped[float | None] = mapped_column(Percent, nullable=True)
    # Pre-fills the ledger on a direct (non-PO) purchase invoice line.
    default_expense_gl_account_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("gl_accounts.id"), nullable=True)
    gl_reconciliation_account_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("gl_accounts.id"), nullable=True)

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")

    # MSME (MSMED Act 2006 / Udyam registration). Micro and small suppliers
    # must be paid within the agreed days, at most 45 days from acceptance
    # (15 days when nothing is agreed) — sec. 15; unpaid beyond that at year
    # end is disallowed under Income-tax sec. 43B(h) (micro / small only, not
    # traders). See accounts/services/msme.py.
    msme_category: Mapped[str | None] = mapped_column(String(10), nullable=True)  # micro / small / medium
    udyam_number: Mapped[str | None] = mapped_column(String(25), nullable=True)
    msme_activity: Mapped[str | None] = mapped_column(String(15), nullable=True)  # manufacturing / services / trader
    msme_valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Procurement (2026-10-07): the same master is managed from Procurement →
    # Vendors; RFQ vendor slots and POs link here (vendor_id), so a vendor
    # invoice matches the PO's vendor. Documents and catalog items are their
    # own tables (vendor_document.py / vendor_catalog_item.py).
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    terms_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Who brought this vendor to us (2026-10-24). `referral_type` is employee
    # (referred_by_user_id), external (referred_by_name [+ phone]) or direct
    # (nobody referred). NULL = vendors added before this field existed.
    # created_by_id above is the auto-captured creator (never client-supplied).
    referral_type: Mapped[str | None] = mapped_column(String(10), nullable=True)
    referred_by_user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    referred_by_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    referred_by_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)


# ── One GSTIN = one vendor (owner, 2026-11-14) ─────────────────────────────
# Checked on the model, so every path that saves a vendor — Procurement ›
# Vendors, Finance › Vendors, the Excel import — gets the same rule. Only a
# NEW or CHANGED GSTIN is checked: a vendor that already shares its GSTIN with
# another (data from before this rule) can still be edited; Procurement ›
# Vendors › Find duplicates lists those pairs so they can be merged.
def _gstin_key(value: str | None) -> str | None:
    return value.strip().upper() if value and value.strip() else None


def _ensure_gstin_free(connection, target: "Vendor", *, changed: bool) -> None:
    key = _gstin_key(target.gstin)
    if not key or not changed:
        return
    table = Vendor.__table__
    q = select(table.c.id, table.c.name, table.c.code).where(func.upper(func.trim(table.c.gstin)) == key)
    if target.id is not None:
        q = q.where(table.c.id != target.id)
    clash = connection.execute(q.limit(1)).first()
    if clash is not None:
        from fastapi import HTTPException  # local: the model layer stays importable without FastAPI
        raise HTTPException(
            status_code=409,
            detail=f"GSTIN {key} is already on vendor {clash.name} ({clash.code}) — one GSTIN belongs to one vendor. "
                   "Open that vendor instead, or correct the GSTIN if it was typed wrong.")


@event.listens_for(Vendor, "before_insert")
def _gstin_unique_on_insert(_mapper, connection, target: "Vendor") -> None:
    _ensure_gstin_free(connection, target, changed=True)


@event.listens_for(Vendor, "before_update")
def _gstin_unique_on_update(_mapper, connection, target: "Vendor") -> None:
    from sqlalchemy import inspect
    hist = inspect(target).attrs.gstin.history
    old = hist.deleted[0] if hist.deleted else None
    _ensure_gstin_free(connection, target, changed=hist.has_changes() and _gstin_key(old) != _gstin_key(target.gstin))


# Finance › Vendors and the Excel import still write contact_name / contact_phone / contact_email only: keep the first
# entry of `contacts` in step with them so the two never disagree.
@event.listens_for(Vendor, "before_update")
def _contacts_follow_main_contact(_mapper, _connection, target: "Vendor") -> None:
    from sqlalchemy import inspect
    from app.modules.accounts.services.vendor_contacts import main_contact_changed_alone
    state = inspect(target)
    legacy = any(state.attrs[k].history.has_changes() for k in ("contact_name", "contact_phone", "contact_email"))
    if legacy and not state.attrs.contacts.history.has_changes():
        main_contact_changed_alone(target)
