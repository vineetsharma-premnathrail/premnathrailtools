import hashlib
import re
from datetime import datetime, timezone

from app.core.like import like_escape
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core import visibility
from app.core.permission_registry import _grants_of, can_feature, feature_id, is_admin_user
from app.core.events.security_alerts import VENDOR_BANK, alert_security
from app.core.permissions import require_any_app_access, require_tab_access, require_tab_action, ensure_feature_action, ensure_can_delete
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.accounts.models.gl_account import GLAccount
from app.modules.accounts.models.vendor import Vendor, GST_REGISTRATION_TYPES
from app.modules.accounts.services.gst import validate_gstin
from app.modules.accounts.routes._common import write_audit
from app.modules.accounts.services.vendor_referral import REFERRAL_FIELDS, clean_referral, vendor_people
from app.modules.accounts.models.payment_transaction import PaymentTransaction
from app.modules.accounts.schemas.vendor import VendorCreate, VendorUpdate, VendorResponse, BankChangeDecisionPayload

router = APIRouter(prefix="/accounts/vendors", tags=["Accounts"])


# Role-wise UI visibility entry of this screen (core/features/accounts.py register_visibility).
VENDORS_VISIBILITY_KEY = "accounts:vendors"


def _clean_tax_fields(data: dict) -> dict:
    """GSTIN is validated (format + check digit) so a typo is caught here, not
    when the vendor's input credit fails to show in GSTR-2B."""
    if "gstin" in data:
        try:
            data["gstin"] = validate_gstin(data["gstin"])
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        if data["gstin"] and not data.get("pan"):
            data["pan"] = data["gstin"][2:12]
    if data.get("pan"):
        pan = re.sub(r"\s", "", data["pan"]).upper()
        if not re.fullmatch(r"[A-Z]{5}[0-9]{4}[A-Z]", pan):
            raise HTTPException(status_code=422, detail=f"PAN '{pan}' is not valid - a PAN is 10 characters: 5 letters, 4 digits, 1 letter (e.g. AAACP1234C).")
        if data.get("gstin") and data["gstin"][2:12] != pan:
            raise HTTPException(status_code=422, detail=f"PAN {pan} does not match GSTIN {data['gstin']} (its characters 3-12 are {data['gstin'][2:12]}). Correct the PAN or the GSTIN.")
        data["pan"] = pan
    if "gst_registration_type" in data:
        reg = data["gst_registration_type"] or "regular"
        if reg not in GST_REGISTRATION_TYPES:
            raise HTTPException(status_code=400, detail=f"GST registration type must be one of: {', '.join(GST_REGISTRATION_TYPES)}.")
        if reg == "regular" and "gstin" in data and not data["gstin"]:
            raise HTTPException(status_code=400, detail="A regular GST-registered vendor needs its GSTIN. If the vendor isn't registered, set the registration type to 'unregistered'.")
        data["gst_registration_type"] = reg
    # MSME / Udyam fields (accounts/services/msme.py).
    from app.modules.accounts.services.msme import clean_msme_fields
    try:
        clean_msme_fields(data)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return data


def check_msme(v: Vendor) -> None:
    from app.modules.accounts.services.msme import check_vendor
    try:
        check_vendor(v)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# Vendors › Bank details (feature accounts:vendors.bank_details).
BANK_FIELDS = ("bank_name", "bank_account_no", "ifsc_code", "account_holder_name")


BANK_FIELD_LABELS = {"bank_name": "bank name", "bank_account_no": "account number", "ifsc_code": "IFSC",
                     "account_holder_name": "account holder"}


def _hide_bank_details(user: User | None) -> bool:
    """Fail closed (FIN-13): the bank fields are blanked for everybody except an
    admin and a user holding Vendors › Bank details › View. Procurement /
    Purchase users reach this shared list too, but only the Finance feature
    decides who may read account numbers; no user (internal caller) = hidden."""
    if user is None:
        return True
    return not (is_admin_user(user) or can_feature(user, "accounts", "vendors", "bank_details", "view"))


def _mask_account(account: str | None) -> str | None:
    """Last 4 digits only: enough to compare with the vendor's letter, never the number itself."""
    a = (account or "").strip()
    if not a:
        return None
    return "••••" + (a[-4:] if len(a) > 4 else "")


def _norm(x) -> str | None:
    return (x or "").strip() or None


def _has_pending_bank_change(v: Vendor) -> bool:
    return v.pending_bank_requested_at is not None or any(
        getattr(v, f"pending_{f}") for f in ("bank_name", "bank_account_no", "ifsc_code", "account_holder_name"))


def _pending_version(v: Vendor) -> str | None:
    """A fingerprint of the pending change (values + when it was asked). The approver's screen carries it back with
    Approve / Reject, so a change edited after they opened it is refused instead of approved unseen (N1)."""
    if not _has_pending_bank_change(v):
        return None
    ts = v.pending_bank_requested_at.replace(tzinfo=None).isoformat() if v.pending_bank_requested_at else ""
    raw = "|".join([str(v.pending_bank_requested_by_id or ""), ts, v.pending_bank_name or "", v.pending_bank_account_no or "",
                    v.pending_ifsc_code or "", v.pending_account_holder_name or ""])
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def _ensure_version_seen(v: Vendor, payload: "BankChangeDecisionPayload | None", what: str) -> None:
    seen = (payload.pending_version if payload else None) or ""
    if not seen:
        raise HTTPException(status_code=409, detail=f"Open {v.name} again and check the pending bank details before you {what} them - "
                                                    "this request did not say which version of the change you reviewed.")
    if seen != _pending_version(v):
        raise HTTPException(status_code=409, detail="The pending bank change was edited after you opened it - reload and check the new "
                                                    f"account before you {what} it.")


def _holds_bank_approval(user: User) -> bool:
    """Approving / rejecting a bank change needs the explicit grant Vendors › Bank details › Edit through a role or
    an extra - being an admin is not enough (owner rule 2026-11-04: admin is not an approver; the feature has no
    separate Approve action yet, so Edit is the nearest grant)."""
    return feature_id("accounts", "vendors", "bank_details", "edit") in _grants_of(user)


def _bank_diff(data: dict, vendor: Vendor | None) -> dict[str, str | None]:
    """The bank fields in `data` whose value differs from the vendor's live value
    (re-sending the unchanged values is not a change)."""
    return {f: _norm(data[f]) for f in BANK_FIELDS
            if f in data and _norm(data[f]) != _norm(getattr(vendor, f, None) if vendor else None)}


def _ensure_bank_change_allowed(user: User, data: dict, vendor: Vendor | None) -> None:
    """Entering or changing a vendor's bank details needs the feature
    (create on a new vendor, edit on an existing one)."""
    if _bank_diff(data, vendor):
        ensure_feature_action(user, "accounts", "vendors", "bank_details", "edit" if vendor else "create")


def _first_entry_applies_directly(db: Session, vendor: Vendor) -> bool:
    """Decision (FIN-11): the FIRST bank entry on a vendor that has no live bank details, no change waiting and no
    payment (posted or held) yet applies at once - nothing can be redirected, and a new vendor must be payable.
    Every later change - and a first entry on a vendor that was already paid another way - waits for a second person."""
    if any(_norm(getattr(vendor, f)) for f in BANK_FIELDS) or _has_pending_bank_change(vendor):
        return False
    paid = (db.query(PaymentTransaction.id)
            .filter(PaymentTransaction.vendor_id == vendor.id, PaymentTransaction.status.in_(("posted", "pending_approval")))
            .first())
    return paid is None


def _bank_field_names(fields) -> str:
    return ", ".join(BANK_FIELD_LABELS[f] for f in BANK_FIELDS if f in fields)


def _request_bank_change(db: Session, vendor: Vendor, diff: dict, user: User) -> None:
    """Hold the new bank details in the vendor's pending_* columns (merged over any pending change by the SAME
    user); the live columns - and so every payment - keep the approved account until a second person approves."""
    if _has_pending_bank_change(vendor) and vendor.pending_bank_requested_by_id not in (None, user.id):
        other = db.get(User, vendor.pending_bank_requested_by_id)
        raise HTTPException(
            status_code=409,
            detail=f"A bank-detail change for {vendor.name} requested by {(other.name or other.email) if other else 'another user'} is "
                   f"already waiting for approval. Approve or reject it first (Finance > Vendors), then enter your change.")
    had_pending = _has_pending_bank_change(vendor)
    base = {f: (getattr(vendor, f"pending_{f}") if had_pending else getattr(vendor, f)) for f in BANK_FIELDS}
    base.update(diff)
    for f in BANK_FIELDS:
        setattr(vendor, f"pending_{f}", base[f])
    vendor.pending_bank_requested_by_id = user.id
    vendor.pending_bank_requested_at = datetime.now(timezone.utc)


def _to_response(v: Vendor, db: Session, user: User | None = None, people: dict | None = None) -> VendorResponse:
    gl = db.query(GLAccount).filter(GLAccount.id == v.gl_reconciliation_account_id).first() if v.gl_reconciliation_account_id else None
    update = {"gl_reconciliation_account_code": gl.code if gl else None}
    update.update(people if people is not None else vendor_people(db, [v])[v.id])
    pending = _has_pending_bank_change(v)
    update.update({"bank_change_pending": pending, "pending_bank_name": None, "pending_bank_account_masked": None,
                   "pending_ifsc_code": None, "pending_account_holder_name": None, "pending_bank_requested_by_id": None,
                   "pending_bank_requested_by_name": None, "pending_bank_requested_at": None, "pending_bank_version": None,
                   "bank_details_changed_at": None})
    if _hide_bank_details(user):
        update.update({f: None for f in BANK_FIELDS})
    else:
        update["bank_details_changed_at"] = v.bank_details_changed_at
        if pending:
            requester = db.get(User, v.pending_bank_requested_by_id) if v.pending_bank_requested_by_id else None
            update.update({"pending_bank_name": v.pending_bank_name,
                           "pending_bank_account_masked": _mask_account(v.pending_bank_account_no),
                           "pending_ifsc_code": v.pending_ifsc_code,
                           "pending_account_holder_name": v.pending_account_holder_name,
                           "pending_bank_requested_by_id": v.pending_bank_requested_by_id,
                           "pending_bank_requested_by_name": (requester.name or requester.email) if requester else None,
                           "pending_bank_requested_at": v.pending_bank_requested_at,
                           "pending_bank_version": _pending_version(v)})
    return VendorResponse.model_validate(v).model_copy(update=update)


@router.get("", response_model=list[VendorResponse])
async def list_vendors(
    status: str | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    # Shared vendor master: Procurement's pickers read this list too, so any of
    # Finance / Procurement / Purchase access is enough to look vendors up.
    user: User = Depends(require_any_app_access("accounts", "p2p", "purchase")),
):
    query = db.query(Vendor)
    if status is not None:
        query = query.filter(Vendor.status == status)
    if search:
        like = f"%{like_escape(search)}%"
        query = query.filter((Vendor.code.ilike(like, escape="\\")) | (Vendor.name.ilike(like, escape="\\")))
    vendors = query.order_by(Vendor.code.asc(), Vendor.id.asc()).all()
    people = vendor_people(db, vendors)
    return [_to_response(v, db, user, people[v.id]) for v in vendors]


@router.post("", response_model=VendorResponse, status_code=201)
async def create_vendor(
    payload: VendorCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("accounts", "vendors", "create")),
):
    if db.query(Vendor).filter(Vendor.code == payload.code).first():
        raise HTTPException(status_code=409, detail=f"Vendor code '{payload.code}' already exists")
    data = payload.model_dump()
    clean_referral(db, data)
    _ensure_bank_change_allowed(user, data, None)
    new_bank_fields = _bank_diff(data, None)
    if new_bank_fields:
        data["bank_details_changed_at"] = datetime.now(timezone.utc)  # a brand-new vendor: nothing to redirect yet
    # Role-wise visibility (core/features/accounts.py): a GST registration type or status the role
    # may not pick is refused; a role that narrows the registration type must send one (no silent default).
    visibility.ensure_option_given(user, VENDORS_VISIBILITY_KEY, "gst_registration_type", data.get("gst_registration_type"))
    visibility.ensure_option_allowed(user, VENDORS_VISIBILITY_KEY, "gst_registration_type", data.get("gst_registration_type"))
    visibility.ensure_option_allowed(user, VENDORS_VISIBILITY_KEY, "status", data.get("status"))
    if not data.get("gst_registration_type"):
        data["gst_registration_type"] = "regular" if data.get("gstin") else "unregistered"
    vendor = Vendor(**_clean_tax_fields(data), created_by_id=user.id)
    check_msme(vendor)
    db.add(vendor)
    db.flush()
    write_audit(db, "vendor", vendor.id, "created", user, f"Vendor {vendor.name} ({vendor.code}) added by {user.name or user.email}.")
    db.commit()
    db.refresh(vendor)
    if new_bank_fields:
        # A new vendor created with bank details is how a fake vendor gets paid. Field names only, never the number.
        alert_security(db, VENDOR_BANK, f"New vendor {vendor.name} added with bank details",
                       f"{user.name or user.email} added vendor {vendor.name} with bank details ({_bank_field_names(new_bank_fields)}). "
                       "New vendors go live with these details, so check that the vendor is real.",
                       link="/dashboard/finance/masters", actor=user)
    return _to_response(vendor, db, user)


@router.patch("/{vendor_id}", response_model=VendorResponse)
async def update_vendor(
    vendor_id: int,
    payload: VendorUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("accounts", "vendors", "edit")),
):
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    if payload.code and payload.code != vendor.code:
        if db.query(Vendor).filter(Vendor.code == payload.code, Vendor.id != vendor_id).first():
            raise HTTPException(status_code=409, detail=f"Vendor code '{payload.code}' already exists")
    changes = payload.model_dump(exclude_unset=True)
    if _hide_bank_details(user):
        # N7: this user was sent blank bank fields; their blanks are not a request to clear the bank details.
        for f in BANK_FIELDS:
            changes.pop(f, None)
    elif any(f in changes for f in BANK_FIELDS):
        vendor = _locked_vendor(db, vendor_id)  # N1: a bank change and an approval of it must not interleave
    _ensure_bank_change_allowed(user, changes, vendor)
    # Bank details never go live in this call (FIN-11), except the very first entry (see _first_entry_applies_directly).
    bank_diff = _bank_diff(changes, vendor)
    for f in BANK_FIELDS:
        changes.pop(f, None)
    bank_applied_now = False
    if bank_diff:
        if _first_entry_applies_directly(db, vendor):
            changes.update(bank_diff)
            changes["bank_details_changed_at"] = datetime.now(timezone.utc)
            bank_applied_now = True
        else:
            _request_bank_change(db, vendor, bank_diff, user)
    # Visibility checks only a value that CHANGES — an older vendor keeps a type / status the role no longer offers.
    for field in ("gst_registration_type", "status"):
        if field in changes and changes[field] != getattr(vendor, field):
            visibility.ensure_option_allowed(user, VENDORS_VISIBILITY_KEY, field, changes[field])
    clean_referral(db, changes, vendor)
    changes = _clean_tax_fields(changes)
    changed = [f for f, value in changes.items() if f != "bank_details_changed_at" and getattr(vendor, f, None) != value]
    for field, value in changes.items():
        setattr(vendor, field, value)
    check_msme(vendor)
    if changed:
        # Field names only — bank account numbers never go into the log.
        shown = [("bank details" if f in BANK_FIELDS else "referred by" if f in REFERRAL_FIELDS else f) for f in changed]
        write_audit(db, "vendor", vendor.id, "updated", user,
                    f"{user.name or user.email} updated vendor {vendor.name}: {', '.join(dict.fromkeys(shown))}.")
    if bank_diff and not bank_applied_now:
        write_audit(db, "vendor", vendor.id, "bank_change_requested", user,
                    f"{user.name or user.email} asked to change {vendor.name}'s bank details ({_bank_field_names(bank_diff)}). "
                    f"The old details stay in use until another user with Vendors > Bank details > Edit approves it.")
    db.commit()
    db.refresh(vendor)
    if bank_diff:
        # Names and field names only - never the account number.
        who = user.name or user.email
        if bank_applied_now:
            alert_security(db, VENDOR_BANK, f"Bank details entered for vendor {vendor.name}",
                           f"{who} entered the first bank details ({_bank_field_names(bank_diff)}) for vendor {vendor.name}.",
                           link="/dashboard/finance/masters", actor=user)
        else:
            alert_security(db, VENDOR_BANK, f"Bank change asked for vendor {vendor.name}",
                           f"{who} asked to change the bank details ({_bank_field_names(bank_diff)}) of vendor {vendor.name}. "
                           "The old details stay in use until a second person approves it.",
                           link="/dashboard/finance/masters", actor=user)
    return _to_response(vendor, db, user)


def _locked_vendor(db: Session, vendor_id: int) -> Vendor:
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).with_for_update().populate_existing().first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found - it may have been removed. Refresh the vendor list.")
    return vendor


@router.post("/{vendor_id}/bank-change/approve", response_model=VendorResponse)
async def approve_bank_change(
    vendor_id: int,
    payload: BankChangeDecisionPayload | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("accounts", "vendors")),
):
    """Second person's approval: the pending bank details replace the live ones. Four-eyes: not the person who
    asked for the change; needs an explicit Vendors > Bank details > Edit grant (admin alone is not enough)."""
    vendor = _locked_vendor(db, vendor_id)
    if not _has_pending_bank_change(vendor):
        raise HTTPException(status_code=409, detail=f"{vendor.name} has no bank-detail change waiting for approval - "
                                                    "it may already have been approved or rejected. Refresh the vendor.")
    if vendor.pending_bank_requested_by_id == user.id:
        raise HTTPException(status_code=403, detail="You asked for this bank-detail change, so you can't approve it yourself - "
                                                    "another user with Vendors > Bank details > Edit must (four-eyes). "
                                                    "You can reject it to withdraw it.")
    if not _holds_bank_approval(user):
        raise HTTPException(status_code=403, detail="Approving a vendor bank-detail change needs Vendors > Bank details > Edit given "
                                                    "to you through a role or extra permission (Organization > Role & Permissions). "
                                                    "Being an admin does not approve it by itself.")
    _ensure_version_seen(vendor, payload, "approve")
    changed = [f for f in BANK_FIELDS if _norm(getattr(vendor, f"pending_{f}")) != _norm(getattr(vendor, f))]
    for f in BANK_FIELDS:
        setattr(vendor, f, getattr(vendor, f"pending_{f}"))
        setattr(vendor, f"pending_{f}", None)
    requester_id = vendor.pending_bank_requested_by_id
    vendor.pending_bank_requested_by_id = None
    vendor.pending_bank_requested_at = None
    vendor.bank_details_changed_at = datetime.now(timezone.utc)
    by = db.get(User, requester_id) if requester_id else None
    write_audit(db, "vendor", vendor.id, "bank_change_approved", user,
                f"{user.name or user.email} approved the change to {vendor.name}'s bank details ({_bank_field_names(changed) or 'no value differed'}), "
                f"asked for by {(by.name or by.email) if by else 'a removed user'}.")
    db.commit()
    db.refresh(vendor)
    alert_security(db, VENDOR_BANK, f"Bank change approved for vendor {vendor.name}",
                   f"{user.name or user.email} approved the change to the bank details ({_bank_field_names(changed) or 'no value differed'}) "
                   f"of vendor {vendor.name}, asked for by {(by.name or by.email) if by else 'a removed user'}. The new details are now in use.",
                   link="/dashboard/finance/masters", actor=user)
    return _to_response(vendor, db, user)


@router.post("/{vendor_id}/bank-change/reject", response_model=VendorResponse)
async def reject_bank_change(
    vendor_id: int,
    payload: BankChangeDecisionPayload | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("accounts", "vendors")),
):
    """Throw the pending bank details away; the live ones stay. The person who asked can withdraw their own request;
    anybody else needs the same explicit grant as an approver and must give a reason."""
    vendor = _locked_vendor(db, vendor_id)
    if not _has_pending_bank_change(vendor):
        raise HTTPException(status_code=409, detail=f"{vendor.name} has no bank-detail change waiting for approval - "
                                                    "it may already have been approved or rejected. Refresh the vendor.")
    own = vendor.pending_bank_requested_by_id == user.id
    reason = ((payload.reason if payload else None) or "").strip()
    if not own:
        if not _holds_bank_approval(user):
            raise HTTPException(status_code=403, detail="Rejecting a vendor bank-detail change needs Vendors > Bank details > Edit given "
                                                        "to you through a role or extra permission (Organization > Role & Permissions). "
                                                        "Being an admin does not reject it by itself.")
        if not reason:
            raise HTTPException(status_code=422, detail="Write the reason you reject this bank-detail change - the person who asked "
                                                        "needs it to correct the details.")
        _ensure_version_seen(vendor, payload, "reject")
    requester_id = vendor.pending_bank_requested_by_id
    for f in BANK_FIELDS:
        setattr(vendor, f"pending_{f}", None)
    vendor.pending_bank_requested_by_id = None
    vendor.pending_bank_requested_at = None
    by = db.get(User, requester_id) if requester_id else None
    write_audit(db, "vendor", vendor.id, "bank_change_withdrawn" if own else "bank_change_rejected", user,
                (f"{user.name or user.email} withdrew their request to change {vendor.name}'s bank details." if own else
                 f"{user.name or user.email} rejected the change to {vendor.name}'s bank details asked for by "
                 f"{(by.name or by.email) if by else 'a removed user'}: {reason}"))
    db.commit()
    db.refresh(vendor)
    alert_security(db, VENDOR_BANK, f"Bank change {'withdrawn' if own else 'rejected'} for vendor {vendor.name}",
                   (f"{user.name or user.email} withdrew their request to change the bank details of vendor {vendor.name}." if own else
                    f"{user.name or user.email} rejected the bank-detail change of vendor {vendor.name} asked for by "
                    f"{(by.name or by.email) if by else 'a removed user'}. The old details stay in use."),
                   link="/dashboard/finance/masters", actor=user)
    return _to_response(vendor, db, user)


@router.delete("/{vendor_id}")
async def delete_vendor(
    vendor_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("accounts", "vendors")),
):
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    ensure_can_delete(user, vendor, "accounts", "vendors", what="vendor")
    # Shared master: any document anywhere (PO, RFQ, invoice, receipt, quality,
    # ledger ...) that names the vendor blocks the delete.
    from app.modules.accounts.services.vendor_usage import vendor_in_use_message, vendor_usage
    used_in = vendor_usage(db, vendor_id)
    if used_in:
        raise HTTPException(status_code=409, detail=vendor_in_use_message(vendor.name, used_in))
    write_audit(db, "vendor", vendor.id, "deleted", user, f"{user.name or user.email} deleted vendor {vendor.code or ''} {vendor.name}.".replace("  ", " "))
    db.delete(vendor)
    db.commit()
    return {"ok": True}
