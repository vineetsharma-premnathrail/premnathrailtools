from datetime import date
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.core.permissions import require_feature_action, require_tab_action
from app.core.permission_registry import can_feature, is_admin_user
from app.core.notification_events import notify_event
from app.modules.main.models.user import User
from app.modules.main.models.audit_log import AuditLog
from pydantic import BaseModel
from app.modules.organization.models.company import Company
from app.modules.organization.models.company_address import CompanyAddress
from app.modules.organization.models.company_contact import CompanyContact
from app.modules.organization.models.company_financial_year import CompanyFinancialYear
from app.modules.organization.models.company_document import CompanyDocument
from app.modules.organization.schemas.company import (
    CompanyUpdate, CompanyResponse,
    CompanyAddressCreate, CompanyAddressUpdate, CompanyAddressResponse,
    CompanyContactCreate, CompanyContactUpdate, CompanyContactResponse,
    CompanyFinancialYearCreate, CompanyFinancialYearUpdate, CompanyFinancialYearResponse,
    CompanyDocumentResponse,
)
from app.utils.sharepoint import (
    upload_file_to_sharepoint, sanitize_folder_name, delete_file_from_sharepoint, download_file_content,
)
from app.core.audit import record_audit
from app.modules.organization.services.document_meta import (
    DocumentMetaUpdate, apply_document_meta, describe_changes, masked_for_audit,
)

router = APIRouter(prefix="/organization/company", tags=["Organization - Company Info"])


# Company Info › Legal, registration & tax (core/features/organization.py).
# Booleans (TDS / TCS applicable) stay in the response — the schema needs them
# and they carry no registration data; the tab itself is hidden in the UI.
STATUTORY_FIELDS = (
    "legal_entity_type", "legal_status", "cin", "pan", "tan", "gstin", "udyam_registration_no", "iec",
    "msme_registration_no", "pf_registration_no", "esic_registration_no", "other_registration_type",
    "other_registration_number", "other_registration_date", "issuing_authority", "expiry_date",
    "authorized_capital", "paid_up_capital", "legal_representative",
    "gst_registration_type", "default_tax_region", "tax_deductibility", "tax_registration_status", "tax_effective_date",
)
STATUTORY_EDIT_FIELDS = STATUTORY_FIELDS + ("tds_applicable", "tcs_applicable")


def _company_out(company: Company, user: User) -> CompanyResponse:
    """The company row, with the statutory fields blanked for a role without
    Company Info › Legal, registration & tax › View (nothing changes in the DB)."""
    out = CompanyResponse.model_validate(company)
    if not can_feature(user, "organization", "info", "statutory", "view"):
        out = out.model_copy(update={k: None for k in STATUTORY_FIELDS})
    return out


def _guard_statutory(user: User, changes: dict, company: Company | None) -> None:
    """Drop / refuse statutory changes from a role without its Edit. Values
    left as they are (or the blanks a role without View was shown) are
    simply not saved, so editing the other tabs never wipes them."""
    if can_feature(user, "organization", "info", "statutory", "edit"):
        return
    sees = can_feature(user, "organization", "info", "statutory", "view")
    changed = []
    for k in STATUTORY_EDIT_FIELDS:
        if k not in changes:
            continue
        current = getattr(company, k, None) if company else None
        if changes[k] == current or (not sees and changes[k] is None):
            del changes[k]
        else:
            changed.append(k)
    if changed:
        raise HTTPException(
            status_code=403,
            detail=f"You can't change the legal / registration / tax details ({', '.join(changed[:5])}"
                   f"{'…' if len(changed) > 5 else ''}) — your role lacks Organization › Company Info › Legal, registration & tax › Edit. "
                   "Leave those fields as they are, or ask an admin to add it to one of "
                   "your roles in Organization › Role & Permissions.",
        )


def _get_company(db: Session) -> Company:
    company = db.query(Company).order_by(Company.id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company info has not been set up yet")
    return company


@router.get("", response_model=CompanyResponse)
async def get_company_info(
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "info", "view")),
):
    """Single-tenant deployments keep exactly one companies row — this is the
    org's own master info (used on letterheads, invoices, etc.), not a list
    of external companies."""
    return _company_out(_get_company(db), _user)


@router.post("", response_model=CompanyResponse, status_code=201)
async def create_company_info(
    payload: CompanyUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "info", "edit")),
):
    """One-time setup: creates the single companies row. Nothing else in this
    module can create it (GET/PATCH both 404 until it exists — see
    _get_company), so without this endpoint Company Info is permanently
    unusable on any database that doesn't already have a hand-inserted row."""
    if db.query(Company).first():
        raise HTTPException(status_code=409, detail="Company info already exists")
    if not payload.name or not payload.name.strip():
        raise HTTPException(status_code=422, detail="Company name is required")
    if not payload.code or not payload.code.strip():
        raise HTTPException(status_code=422, detail="Company code is required")
    data = payload.model_dump(exclude_unset=True)
    _guard_statutory(_user, data, None)
    company = Company(**data)
    db.add(company)
    db.commit()
    db.refresh(company)
    return _company_out(company, _user)


@router.patch("", response_model=CompanyResponse)
async def update_company_info(
    payload: CompanyUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "info", "edit")),
):
    company = _get_company(db)
    changes = payload.model_dump(exclude_unset=True)
    _guard_statutory(_user, changes, company)
    # Same rule as create: name and code are mandatory, so a PATCH may change
    # them but never blank them out.
    if "name" in changes and (changes["name"] is None or not str(changes["name"]).strip()):
        raise HTTPException(status_code=422, detail="Company name cannot be blank — enter the registered company name or leave the field unchanged.")
    if "code" in changes and (changes["code"] is None or not str(changes["code"]).strip()):
        raise HTTPException(status_code=422, detail="Company code cannot be blank — enter a short company code or leave the field unchanged.")
    stat_changed = [k for k in STATUTORY_EDIT_FIELDS if k in changes and getattr(company, k, None) != changes[k]]
    for field, value in changes.items():
        setattr(company, field, value)
    if stat_changed:
        names = ", ".join(k.replace("_", " ").upper() if len(k) <= 5 else k.replace("_", " ") for k in stat_changed[:6])
        notify_event(db, background_tasks, "organization", "statutory_changed",
                     title="Company legal / tax details changed",
                     message=f"{_user.name or _user.email} changed {names}{' …' if len(stat_changed) > 6 else ''} in Organization › Company Info. "
                             "Check documents that print them (invoices, POs, letterheads).",
                     entity_type="company", entity_id=company.id, actor=_user)
    db.commit()
    db.refresh(company)
    return _company_out(company, _user)


# ---------------------------------------------------------------------------
# Addresses
# ---------------------------------------------------------------------------

# ── Partners: the company's top approval level ──────────────────────────────
# Partners are portal users (synced from Azure) flagged is_partner. They are
# the last step of the legacy PO approval chain, get management escalations,
# see P2P MIS, and are the default signatory on letters/certificates. Managed
# only here, so there is exactly one place that grants top-level authority.

class PartnersUpdate(BaseModel):
    user_ids: list[int]


def _partner_rows(db: Session) -> list[dict]:
    from app.modules.organization.models.partner_signature import PartnerSignature
    rows = db.query(User).filter(User.is_partner.is_(True)).order_by(User.name).all()
    sigs = {s.user_id: s for s in db.query(PartnerSignature).filter(PartnerSignature.user_id.in_([u.id for u in rows])).all()} if rows else {}
    ids = {u.id for u in rows}
    return [{"id": u.id, "name": u.name, "email": u.email, "designation": u.designation, "is_active": u.is_active,
             # The Director above this one (None = top level). A manager who is not a Director is not shown here.
             "reports_to_id": u.reporting_manager_id if u.reporting_manager_id in ids else None,
             "has_signature": u.id in sigs,
             "signature_uploaded_at": sigs[u.id].uploaded_at.isoformat() if u.id in sigs else None} for u in rows]


@router.get("/partners")
async def list_partners(db: Session = Depends(get_db), _user: User = Depends(require_feature_action("organization", "info", "partners", "view"))):
    return _partner_rows(db)


@router.put("/partners")
async def set_partners(payload: PartnersUpdate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), user: User = Depends(require_feature_action("organization", "info", "partners", "edit"))):
    wanted = set(payload.user_ids)
    users = db.query(User).filter(User.id.in_(wanted)).all() if wanted else []
    missing = wanted - {u.id for u in users}
    if missing:
        raise HTTPException(status_code=404, detail=f"User id(s) {sorted(missing)} not found — refresh the page and pick again.")
    inactive = [u.name or u.email for u in users if not u.is_active]
    if inactive:
        raise HTTPException(status_code=422, detail=f"{', '.join(inactive)} is deactivated (no longer in Azure / exited) and can't be a director. Remove them from the list.")
    current = db.query(User).filter(User.is_partner.is_(True)).all()
    removed = [u for u in current if u.id not in wanted]
    added = [u for u in users if not u.is_partner]
    # Partner = top approval authority: a non-admin holding Company Info 'Edit'
    # may maintain the list, but never add or remove themselves.
    if not is_admin_user(user) and any(u.id == user.id for u in added + removed):
        raise HTTPException(
            status_code=403,
            detail="You can't add or remove yourself as a Director — Director is the top approval level. "
                   "Ask an admin to make this change.",
        )
    if removed:
        # A former Partner's signature is never stamped again: drop it with the Partner flag.
        from app.modules.organization.models.partner_signature import PartnerSignature
        db.query(PartnerSignature).filter(PartnerSignature.user_id.in_([u.id for u in removed])).delete(synchronize_session=False)
    for u in removed:
        u.is_partner = False
    for u in added:
        u.is_partner = True
    if added or removed:
        parts = []
        if added:
            parts.append("added " + ", ".join(u.name or u.email for u in added))
        if removed:
            parts.append("removed " + ", ".join(u.name or u.email for u in removed))
        company = db.query(Company).first()
        db.add(AuditLog(entity_type="company", entity_id=company.id if company else 0, action="partners_updated",
                        performed_by_id=user.id, summary=f"{user.name or user.email} {' and '.join(parts)} as director"))
        notify_event(db, background_tasks, "organization", "partners_changed", title="Company Directors changed",
                     message=f"{user.name or user.email} {' and '.join(parts)} as Director (the top approval level). "
                             "Final approvals, escalations and signatories follow the new list.",
                     entity_type="company", entity_id=company.id if company else None, actor=user)
    db.commit()
    if added or removed:
        # Security alert to the admin and every Partner (the new list), names only.
        from app.core.events.security_alerts import USER_ACCESS, alert_security

        alert_security(db, USER_ACCESS, "Company Directors changed",
                       f"{user.name or user.email} {' and '.join(parts)} as Director (the top approval level).",
                       link="/dashboard/organization/info", actor=user, extra_recipients=removed)
    return _partner_rows(db)


# ── Director hierarchy (owner, 2026-12-04) ──────────────────────────────────
# Which Director reports to which, e.g. two Directors under the Chairman. Stored in the
# Director's own users.reporting_manager_id, so the HR org chart draws it with no extra
# wiring; the Azure sync leaves a Director's line alone (main/services/azure_sync.py).
# Display and reporting line only: final approval stays "any one Director".

class DirectorLine(BaseModel):
    user_id: int
    reports_to_id: int | None = None


class DirectorHierarchyUpdate(BaseModel):
    lines: list[DirectorLine]


@router.put("/partners/hierarchy")
async def set_director_hierarchy(payload: DirectorHierarchyUpdate, db: Session = Depends(get_db),
                                 user: User = Depends(require_feature_action("organization", "info", "partners", "edit"))):
    directors = {u.id: u for u in db.query(User).filter(User.is_partner.is_(True)).all()}
    wanted: dict[int, int | None] = {}
    for line in payload.lines:
        if line.user_id not in directors:
            raise HTTPException(status_code=422, detail="One of the people in the list is no longer a Director. Refresh the page and set the hierarchy again.")
        if line.reports_to_id is not None and line.reports_to_id not in directors:
            raise HTTPException(status_code=422, detail=f"{directors[line.user_id].name} can only report to another Director. Pick a Director or 'Top level'.")
        if line.reports_to_id == line.user_id:
            raise HTTPException(status_code=422, detail=f"{directors[line.user_id].name} can't report to themselves. Pick another Director or 'Top level'.")
        wanted[line.user_id] = line.reports_to_id
    # The resulting line for every Director (unlisted ones keep theirs), then a loop check.
    final = {uid: wanted.get(uid, u.reporting_manager_id if u.reporting_manager_id in directors else None) for uid, u in directors.items()}
    for start in final:
        seen, cur = set(), start
        while cur is not None:
            if cur in seen:
                names = " → ".join(directors[i].name or directors[i].email for i in seen)
                raise HTTPException(status_code=422, detail=f"These Directors report to each other in a circle ({names}). Set at least one of them to 'Top level'.")
            seen.add(cur)
            cur = final.get(cur)
    if not any(v is None for v in final.values()) and final:
        raise HTTPException(status_code=422, detail="At least one Director must be at the top level.")
    changed = []
    for uid, mgr in wanted.items():
        u = directors[uid]
        old = u.reporting_manager_id if u.reporting_manager_id in directors else None
        if old == mgr:
            continue
        if not is_admin_user(user) and uid == user.id:
            raise HTTPException(status_code=403, detail="You can't change your own place in the Director hierarchy. Ask an admin or another person who manages Directors.")
        u.reporting_manager_id = mgr
        changed.append(f"{u.name or u.email} → {directors[mgr].name if mgr else 'Top level'}")
    if changed:
        company = db.query(Company).first()
        db.add(AuditLog(entity_type="company", entity_id=company.id if company else 0, action="director_hierarchy_updated",
                        performed_by_id=user.id, summary=f"{user.name or user.email} set the Director hierarchy: {'; '.join(changed)}"))
    db.commit()
    return _partner_rows(db)


# ── Partner signatures (owner, 2026-12-01) ──────────────────────────────────
# Each Partner's signature image, stamped on documents they approve (first: the
# Tally PO, p2p/po_signature.py). Set by whoever may edit the Partners list; the
# Partner is alerted on every change, since it is their signature. The image is
# shown only to those editors and to the Partner themselves.

def _partner_or_404(db: Session, user_id: int) -> User:
    target = db.get(User, user_id)
    if target is None or not target.is_partner:
        raise HTTPException(status_code=404, detail="That person is not a Director any more - refresh the page.")
    return target


def _signature_changed(db: Session, actor: User, target: User, what: str) -> None:
    company = db.query(Company).first()
    db.add(AuditLog(entity_type="company", entity_id=company.id if company else 0, action="partner_signature_" + what.split()[0],
                    performed_by_id=actor.id, summary=f"{actor.name or actor.email} {what} the signature of Director {target.name or target.email}"))
    db.commit()
    from app.core.events.security_alerts import USER_ACCESS, alert_security
    alert_security(db, USER_ACCESS, "Director signature changed",
                   f"{actor.name or actor.email} {what} the signature of {target.name or target.email}. "
                   "It is printed on purchase orders this Director approves.",
                   link="/dashboard/organization/info", actor=actor, extra_recipients=[target])


@router.get("/partners/{user_id}/signature")
async def get_partner_signature(user_id: int, db: Session = Depends(get_db),
                                user: User = Depends(require_feature_action("organization", "info", "partners", "view"))):
    from app.modules.organization.models.partner_signature import PartnerSignature
    if user.id != user_id and not can_feature(user, "organization", "info", "partners", "edit"):
        raise HTTPException(status_code=403, detail="Only the Director themselves or someone who may edit Directors can see a signature.")
    _partner_or_404(db, user_id)
    sig = db.query(PartnerSignature).filter(PartnerSignature.user_id == user_id).first()
    if sig is None:
        raise HTTPException(status_code=404, detail="No signature is saved for this Director yet - upload one with 'Add signature'.")
    return Response(content=sig.image_png, media_type="image/png",
                    headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": "inline; filename=\"signature.png\""})


@router.put("/partners/{user_id}/signature")
async def set_partner_signature(user_id: int, file: UploadFile = File(...), db: Session = Depends(get_db),
                                user: User = Depends(require_feature_action("organization", "info", "partners", "edit"))):
    from datetime import datetime, timezone
    from app.modules.organization.models.partner_signature import PartnerSignature
    from app.utils.pdf_signature import MAX_UPLOAD_BYTES, clean_signature
    target = _partner_or_404(db, user_id)
    if not target.is_active:
        raise HTTPException(status_code=422, detail=f"{target.name or target.email} is deactivated - their signature can't be added.")
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    png, w, h = clean_signature(raw, file.filename or "")
    sig = db.query(PartnerSignature).filter(PartnerSignature.user_id == user_id).first()
    replaced = sig is not None
    if sig is None:
        sig = PartnerSignature(user_id=user_id)
        db.add(sig)
    sig.image_png, sig.width_px, sig.height_px = png, w, h
    sig.original_filename = (file.filename or "")[:255] or None
    sig.uploaded_by_id = user.id
    sig.uploaded_at = datetime.now(timezone.utc)
    _signature_changed(db, user, target, "replaced" if replaced else "added")
    return _partner_rows(db)


@router.delete("/partners/{user_id}/signature")
async def delete_partner_signature(user_id: int, db: Session = Depends(get_db),
                                   user: User = Depends(require_feature_action("organization", "info", "partners", "edit"))):
    from app.modules.organization.models.partner_signature import PartnerSignature
    target = _partner_or_404(db, user_id)
    gone = db.query(PartnerSignature).filter(PartnerSignature.user_id == user_id).delete(synchronize_session=False)
    if gone:
        _signature_changed(db, user, target, "removed")
    return _partner_rows(db)


# ── Company stamp (owner, 2026-12-02) ───────────────────────────────────────
# The company's "approved" stamp, uploaded once. After a PO's final approval it is printed together with the approving Director's
# signature on every page of the PO (p2p/po_signature.py). Same gate as the Director signatures (Company Info > Directors view / edit),
# same cleaning of the image, and the same audit line + security alert on every change.

def _stamp_info(db: Session) -> dict:
    from app.modules.organization.models.company_stamp import CompanyStamp
    row = (db.query(CompanyStamp.width_px, CompanyStamp.height_px, CompanyStamp.original_filename, CompanyStamp.uploaded_at,
                    CompanyStamp.uploaded_by_id).order_by(CompanyStamp.id).first())
    if row is None:
        return {"has_stamp": False, "width_px": None, "height_px": None, "original_filename": None, "uploaded_at": None,
                "uploaded_by_id": None, "uploaded_by_name": None}
    by = db.get(User, row[4]) if row[4] else None
    return {"has_stamp": True, "width_px": row[0], "height_px": row[1], "original_filename": row[2],
            "uploaded_at": row[3].isoformat() if row[3] else None, "uploaded_by_id": row[4],
            "uploaded_by_name": (by.name or by.email) if by is not None else None}


def _stamp_changed(db: Session, actor: User, what: str) -> None:
    company = db.query(Company).first()
    db.add(AuditLog(entity_type="company", entity_id=company.id if company else 0, action="company_stamp_" + what.split()[0],
                    performed_by_id=actor.id, summary=f"{actor.name or actor.email} {what} the company stamp"))
    db.commit()
    from app.core.events.security_alerts import USER_ACCESS, alert_security
    alert_security(db, USER_ACCESS, "Company stamp changed",
                   f"{actor.name or actor.email} {what} the company stamp. It is printed on every page of the purchase orders "
                   "the Directors approve.", link="/dashboard/organization/info", actor=actor)


@router.get("/stamp/info")
async def get_company_stamp_info(db: Session = Depends(get_db),
                                 _user: User = Depends(require_feature_action("organization", "info", "partners", "view"))):
    """{has_stamp, width_px, height_px, original_filename, uploaded_at, uploaded_by_name} - no image."""
    return _stamp_info(db)


@router.get("/stamp")
async def get_company_stamp(db: Session = Depends(get_db),
                            _user: User = Depends(require_feature_action("organization", "info", "partners", "edit"))):
    """The stamp image (PNG, transparent background) for the preview next to 'Upload stamp'. Only whoever may edit the Directors can
    fetch the picture itself (it is a signing tool); everyone who sees the Directors list gets /stamp/info. 404 with what to do when none is saved."""
    from app.modules.organization.models.company_stamp import CompanyStamp
    stamp = db.query(CompanyStamp).order_by(CompanyStamp.id).first()
    if stamp is None:
        raise HTTPException(status_code=404, detail="No company stamp is saved yet - upload one with 'Upload stamp' in Organization > Info.")
    return Response(content=stamp.image_png, media_type="image/png",
                    headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": "inline; filename=\"stamp.png\""})


@router.put("/stamp")
async def set_company_stamp(file: UploadFile = File(...), db: Session = Depends(get_db),
                            user: User = Depends(require_feature_action("organization", "info", "partners", "edit"))):
    """Upload or replace the company stamp (PNG or JPG up to 2 MB; the white background is made transparent). Returns the stamp's info."""
    from datetime import datetime, timezone
    from app.modules.organization.models.company_stamp import CompanyStamp
    from app.utils.pdf_signature import MAX_UPLOAD_BYTES, clean_signature
    company = db.query(Company).first()
    if company is None:
        raise HTTPException(status_code=404, detail="Set up the company first (Organization > Info > Company), then upload its stamp.")
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    png, w, h = clean_signature(raw, file.filename or "", what="company stamp")
    stamp = db.query(CompanyStamp).filter(CompanyStamp.company_id == company.id).first()
    replaced = stamp is not None
    if stamp is None:
        stamp = CompanyStamp(company_id=company.id)
        db.add(stamp)
    stamp.image_png, stamp.width_px, stamp.height_px = png, w, h
    stamp.original_filename = (file.filename or "")[:255] or None
    stamp.uploaded_by_id = user.id
    stamp.uploaded_at = datetime.now(timezone.utc)
    _stamp_changed(db, user, "replaced" if replaced else "added")
    return _stamp_info(db)


@router.delete("/stamp")
async def delete_company_stamp(db: Session = Depends(get_db),
                               user: User = Depends(require_feature_action("organization", "info", "partners", "edit"))):
    from app.modules.organization.models.company_stamp import CompanyStamp
    gone = db.query(CompanyStamp).delete(synchronize_session=False)
    if gone:
        _stamp_changed(db, user, "removed")
    return _stamp_info(db)


@router.get("/addresses", response_model=list[CompanyAddressResponse])
async def list_addresses(db: Session = Depends(get_db), _user: User = Depends(require_tab_action("organization", "info", "view"))):
    company = _get_company(db)
    return db.query(CompanyAddress).filter(CompanyAddress.company_id == company.id).order_by(CompanyAddress.id).all()


@router.post("/addresses", response_model=CompanyAddressResponse)
async def create_address(payload: CompanyAddressCreate, db: Session = Depends(get_db), _user: User = Depends(require_tab_action("organization", "info", "edit"))):
    company = _get_company(db)
    if payload.is_primary:
        db.query(CompanyAddress).filter(CompanyAddress.company_id == company.id).update({"is_primary": False})
    address = CompanyAddress(company_id=company.id, **payload.model_dump())
    db.add(address)
    db.commit()
    db.refresh(address)
    return address


@router.patch("/addresses/{address_id}", response_model=CompanyAddressResponse)
async def update_address(address_id: int, payload: CompanyAddressUpdate, db: Session = Depends(get_db), _user: User = Depends(require_tab_action("organization", "info", "edit"))):
    company = _get_company(db)
    address = db.query(CompanyAddress).filter(CompanyAddress.id == address_id, CompanyAddress.company_id == company.id).first()
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    data = payload.model_dump(exclude_unset=True)
    if data.get("is_primary"):
        db.query(CompanyAddress).filter(CompanyAddress.company_id == company.id, CompanyAddress.id != address_id).update({"is_primary": False})
    for field, value in data.items():
        setattr(address, field, value)
    db.commit()
    db.refresh(address)
    return address


@router.delete("/addresses/{address_id}")
async def delete_address(address_id: int, db: Session = Depends(get_db), _user: User = Depends(require_tab_action("organization", "info", "edit"))):
    company = _get_company(db)
    address = db.query(CompanyAddress).filter(CompanyAddress.id == address_id, CompanyAddress.company_id == company.id).first()
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    db.delete(address)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Contacts
# ---------------------------------------------------------------------------

@router.get("/contacts", response_model=list[CompanyContactResponse])
async def list_contacts(db: Session = Depends(get_db), _user: User = Depends(require_tab_action("organization", "info", "view"))):
    company = _get_company(db)
    return db.query(CompanyContact).filter(CompanyContact.company_id == company.id).order_by(CompanyContact.id).all()


@router.post("/contacts", response_model=CompanyContactResponse)
async def create_contact(payload: CompanyContactCreate, db: Session = Depends(get_db), _user: User = Depends(require_tab_action("organization", "info", "edit"))):
    company = _get_company(db)
    if payload.is_primary:
        db.query(CompanyContact).filter(CompanyContact.company_id == company.id).update({"is_primary": False})
    contact = CompanyContact(company_id=company.id, **payload.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.patch("/contacts/{contact_id}", response_model=CompanyContactResponse)
async def update_contact(contact_id: int, payload: CompanyContactUpdate, db: Session = Depends(get_db), _user: User = Depends(require_tab_action("organization", "info", "edit"))):
    company = _get_company(db)
    contact = db.query(CompanyContact).filter(CompanyContact.id == contact_id, CompanyContact.company_id == company.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    data = payload.model_dump(exclude_unset=True)
    if data.get("is_primary"):
        db.query(CompanyContact).filter(CompanyContact.company_id == company.id, CompanyContact.id != contact_id).update({"is_primary": False})
    for field, value in data.items():
        setattr(contact, field, value)
    db.commit()
    db.refresh(contact)
    return contact


@router.delete("/contacts/{contact_id}")
async def delete_contact(contact_id: int, db: Session = Depends(get_db), _user: User = Depends(require_tab_action("organization", "info", "edit"))):
    company = _get_company(db)
    contact = db.query(CompanyContact).filter(CompanyContact.id == contact_id, CompanyContact.company_id == company.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    db.delete(contact)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Financial Years
# ---------------------------------------------------------------------------

# "Locked" was offered by the UI but nothing enforced it (accounts only blocks
# 'closed'); freezing books up to a date is what lock_date is for.
FY_STATUSES = ("open", "closed")


def _check_fy_status(status: str | None) -> str:
    value = (status or "open").strip().lower()
    if value not in FY_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Status '{status}' isn't supported — use Open or Closed. "
                "To freeze books up to a date, set the Lock Date instead."
            ),
        )
    return value


def _check_fy_overlap(db: Session, company_id: int, name: str, start: date, end: date, exclude_id: int | None = None) -> None:
    q = db.query(CompanyFinancialYear).filter(
        CompanyFinancialYear.company_id == company_id,
        CompanyFinancialYear.start_date <= end,
        CompanyFinancialYear.end_date >= start,
    )
    if exclude_id is not None:
        q = q.filter(CompanyFinancialYear.id != exclude_id)
    clash = q.order_by(CompanyFinancialYear.start_date).first()
    if clash:
        raise HTTPException(
            status_code=400,
            detail=(
                f"{name} overlaps {clash.name} ({clash.start_date:%d-%b-%Y} → {clash.end_date:%d-%b-%Y}). "
                "Adjust the dates so years don't overlap."
            ),
        )


def _posted_journal_count(db: Session, start: date, end: date) -> int:
    from app.modules.accounts.models.journal_entry import JournalEntry
    return db.query(JournalEntry).filter(
        JournalEntry.status == "posted", JournalEntry.posting_date >= start, JournalEntry.posting_date <= end,
    ).count()


def _check_fy_status_matches_books(db: Session, status: str, start: date, end: date) -> None:
    """Open/Closed set here must agree with Accounts' year-end close, which
    owns the closing JV (accounts/services/closing.py)."""
    from app.modules.accounts.models.journal_entry import JournalEntry
    from app.modules.accounts.services.fiscal import fy_code

    code = fy_code(start, end)
    has_close = db.query(JournalEntry).filter(
        JournalEntry.posting_type == "year_end", JournalEntry.financial_year == code,
        JournalEntry.status == "posted",
    ).first() is not None
    if status == "open" and has_close:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Financial year {code} has a posted year-end closing entry, so it can't be reopened here. "
                "Reopen it from Accounts > Year-end close, which reverses the closing entry."
            ),
        )
    if status == "closed" and not has_close and _posted_journal_count(db, start, end):
        raise HTTPException(
            status_code=409,
            detail=(
                f"Financial year {code} has postings but no year-end closing entry, so it can't be marked closed "
                "here. Close it from Accounts > Year-end close, which posts the closing entry and closes the year."
            ),
        )

@router.get("/financial-years", response_model=list[CompanyFinancialYearResponse])
async def list_financial_years(db: Session = Depends(get_db), _user: User = Depends(require_feature_action("organization", "info", "financial_years", "view"))):
    company = _get_company(db)
    return db.query(CompanyFinancialYear).filter(CompanyFinancialYear.company_id == company.id).order_by(CompanyFinancialYear.start_date.desc()).all()


@router.post("/financial-years", response_model=CompanyFinancialYearResponse)
async def create_financial_year(payload: CompanyFinancialYearCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), _user: User = Depends(require_feature_action("organization", "info", "financial_years", "edit"))):
    company = _get_company(db)
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="End date must be on or after the start date")
    payload.status = _check_fy_status(payload.status)
    _check_fy_overlap(db, company.id, payload.name, payload.start_date, payload.end_date)
    _check_fy_status_matches_books(db, payload.status, payload.start_date, payload.end_date)
    fy = CompanyFinancialYear(company_id=company.id, **payload.model_dump())
    db.add(fy)
    notify_event(db, background_tasks, "organization", "financial_year_changed", title=f"Financial year {fy.name} added",
                 message=f"{_user.name or _user.email} added financial year {fy.name} ({fy.start_date:%d-%b-%Y} → {fy.end_date:%d-%b-%Y}, {fy.status}).",
                 entity_type="company", entity_id=company.id, actor=_user)
    db.commit()
    db.refresh(fy)
    return fy


@router.patch("/financial-years/{fy_id}", response_model=CompanyFinancialYearResponse)
async def update_financial_year(fy_id: int, payload: CompanyFinancialYearUpdate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), _user: User = Depends(require_feature_action("organization", "info", "financial_years", "edit"))):
    company = _get_company(db)
    fy = db.query(CompanyFinancialYear).filter(CompanyFinancialYear.id == fy_id, CompanyFinancialYear.company_id == company.id).first()
    if not fy:
        raise HTTPException(status_code=404, detail="Financial year not found")
    data = payload.model_dump(exclude_unset=True)
    start = data.get("start_date", fy.start_date)
    end = data.get("end_date", fy.end_date)
    if end < start:
        raise HTTPException(status_code=400, detail="End date must be on or after the start date")
    if "status" in data and data["status"] == fy.status:
        # Unchanged (possibly a legacy value like 'locked') — don't reject an
        # edit to the name/dates/lock date over a status nobody touched.
        del data["status"]
    if "status" in data:
        data["status"] = _check_fy_status(data["status"])
    if start != fy.start_date or end != fy.end_date:
        _check_fy_overlap(db, company.id, data.get("name", fy.name), start, end, exclude_id=fy.id)
    if "status" in data and data["status"] != (fy.status or "open").lower():
        _check_fy_status_matches_books(db, data["status"], start, end)
    old_status = fy.status
    for field, value in data.items():
        setattr(fy, field, value)
    if "status" in data and data["status"] != old_status:
        notify_event(db, background_tasks, "organization", "financial_year_changed", title=f"Financial year {fy.name} is now {fy.status}",
                     message=f"{_user.name or _user.email} changed financial year {fy.name} from {old_status or '—'} to {fy.status}.",
                     entity_type="company", entity_id=company.id, actor=_user)
    db.commit()
    db.refresh(fy)
    return fy


@router.delete("/financial-years/{fy_id}")
async def delete_financial_year(fy_id: int, db: Session = Depends(get_db), _user: User = Depends(require_feature_action("organization", "info", "financial_years", "edit"))):
    company = _get_company(db)
    fy = db.query(CompanyFinancialYear).filter(CompanyFinancialYear.id == fy_id, CompanyFinancialYear.company_id == company.id).first()
    if not fy:
        raise HTTPException(status_code=404, detail="Financial year not found")
    if (fy.status or "").lower() == "closed":
        raise HTTPException(
            status_code=409,
            detail=(
                f"Can't delete {fy.name} — it is closed. Deleting it would drop the closed status while its "
                "year-end closing entry stays in the books. Reopen it from Accounts > Year-end close first."
            ),
        )
    posted = _posted_journal_count(db, fy.start_date, fy.end_date)
    if posted:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Can't delete {fy.name} — it has {posted} posted journal entr{'y' if posted == 1 else 'ies'} "
                f"dated {fy.start_date:%d-%b-%Y} → {fy.end_date:%d-%b-%Y}. Postings must always fall inside a "
                "financial year; correct the dates or name instead of deleting it."
            ),
        )
    db.delete(fy)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------

@router.get("/documents", response_model=list[CompanyDocumentResponse])
async def list_documents(db: Session = Depends(get_db), _user: User = Depends(require_feature_action("organization", "info", "documents", "view"))):
    company = _get_company(db)
    return db.query(CompanyDocument).filter(CompanyDocument.company_id == company.id).order_by(CompanyDocument.id.desc()).all()


@router.post("/documents", response_model=CompanyDocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form(...),
    document_name: str = Form(...),
    document_number: str | None = Form(None),
    issue_date: date | None = Form(None),
    expiry_date: date | None = Form(None),
    issuing_authority: str | None = Form(None),
    description: str | None = Form(None),
    confidentiality: str | None = Form(None),
    tags: str | None = Form(None),
    remarks: str | None = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_feature_action("organization", "info", "documents", "create")),
):
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="SharePoint site is not configured")
    company = _get_company(db)

    folder_path = f"{sanitize_folder_name(settings.SHAREPOINT_FOLDER or 'ERP-media')}/company-documents"
    result = await upload_file_to_sharepoint(settings.SHAREPOINT_SITE_ID, folder_path, file)

    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None

    document = CompanyDocument(
        company_id=company.id,
        document_type=document_type,
        document_name=document_name,
        document_number=document_number,
        issue_date=issue_date,
        expiry_date=expiry_date,
        issuing_authority=issuing_authority,
        filename=result["name"],
        content_type=file.content_type,
        size=result["size"],
        sharepoint_path=result["path"],
        sharepoint_url=result.get("webUrl"),
        description=description,
        confidentiality=confidentiality,
        tags=tag_list,
        remarks=remarks,
        created_by_id=user.id,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.get("/documents/{document_id}/content")
async def get_document_content(document_id: int, db: Session = Depends(get_db), _user: User = Depends(require_feature_action("organization", "info", "documents", "export"))):
    company = _get_company(db)
    document = db.query(CompanyDocument).filter(CompanyDocument.id == document_id, CompanyDocument.company_id == company.id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="SharePoint site is not configured")

    content, content_type = await download_file_content(settings.SHAREPOINT_SITE_ID, document.sharepoint_path or "")
    return Response(
        content=content,
        media_type=document.content_type or content_type,
        headers={"Content-Disposition": f'inline; filename="{document.filename}"'},
    )


@router.patch("/documents/{document_id}", response_model=CompanyDocumentResponse)
async def update_document(document_id: int, payload: DocumentMetaUpdate, db: Session = Depends(get_db),
                          _user: User = Depends(require_feature_action("organization", "info", "documents", "edit"))):
    """Correct a company document's details (type, name, number, dates, confidentiality …). The file stays."""
    company = _get_company(db)
    document = db.query(CompanyDocument).filter(CompanyDocument.id == document_id, CompanyDocument.company_id == company.id).first()
    if not document:
        raise HTTPException(status_code=404, detail=f"Document #{document_id} not found - it may have been deleted. Reload the Documents tab.")
    old, new = apply_document_meta(document, payload)
    if new:
        record_audit(db, entity_type="company_document", entity_id=document.id, action="updated", module_key="organization",
                     summary=f"Company document '{document.document_name}' details changed: {describe_changes(new)}",
                     old_value=masked_for_audit(old), new_value=masked_for_audit(new), user_id=_user.id)
    db.commit()
    db.refresh(document)
    return document


@router.delete("/documents/{document_id}")
async def delete_document(document_id: int, db: Session = Depends(get_db), _user: User = Depends(require_feature_action("organization", "info", "documents", "delete"))):
    company = _get_company(db)
    document = db.query(CompanyDocument).filter(CompanyDocument.id == document_id, CompanyDocument.company_id == company.id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if settings.SHAREPOINT_SITE_ID and document.sharepoint_path:
        try:
            await delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, document.sharepoint_path)
        except HTTPException:
            pass
    db.delete(document)
    db.commit()
    return {"ok": True}
