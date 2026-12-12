"""HR & Administration — employee directory and profiles.

Owner: Agent A.

- HR-management endpoints (list, detail, create/update profile, employee
  documents) use `Depends(require_hr)`.
- Self-service (`/me`, `/me/documents`) and the PII-free `/directory` and
  `/org-chart` are open to any logged-in user (`get_current_user`).

Fixed paths (`/me`, `/directory`, `/org-chart`) are declared before
`/{user_id}` so they are not swallowed by the path parameter."""
from datetime import date, datetime, timezone

from pydantic import BaseModel

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core import visibility
from app.core.audit import record_audit
from app.core.config import settings
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.models.user_document import UserDocument
from app.modules.main.routes.auth import get_current_user
from app.modules.main.schemas.user import UserDocumentResponse
from app.modules.hr.models.employee_profile import HrEmployeeProfile, EMPLOYMENT_STATUSES, EMPLOYMENT_TYPES, WORKER_TYPES
from app.modules.hr.schemas.employee_profile import (
    HrEmployeeProfileUpdate, HrEmployeeSelfUpdate, HrEmployeeProfileResponse,
    HrEmployeeListResponse, HrDirectoryEntry, HrOrgChartResponse, HrWorkerCreate, HrWorkerUpdate,
)
from app.modules.hr.services import employees as svc
from app.modules.hr.services import induction_certificate as induction_cert  # also registers its Word document
from app.modules.hr.services.approvals import (
    employee_scope_filter, ensure_employee_in_scope, ensure_worker_in_scope, worker_scope_filter,
)
from types import SimpleNamespace

from app.core.permission_registry import can_feature
from app.core.permissions import ensure_can_delete, ensure_feature_action, ensure_tab_action
from app.modules.hr.models.employee_profile import PII_FIELDS
from app.modules.hr.services.access import (
    HR_ONLY_CONFIDENTIALITY, require_hr_tab, require_me_edit, require_me_view,
)
from app.utils.sharepoint import (
    upload_file_to_sharepoint, delete_file_from_sharepoint, download_file_content, sanitize_folder_name,
)

router = APIRouter(prefix="/hr/employees", tags=["HR"])

# HR-team gate for this file: hr app + Permission Matrix › HR › employees.
require_hr = require_hr_tab("employees")
require_hr_edit = require_hr_tab("employees", "edit")  # employee documents are part of the record
# Org chart: its own tab only — tick decides (owner, 2026-12-09).
require_org_chart = require_hr_tab("org_chart")

# Feature gates inside the employee record (core/features/hr.py): the
# statutory IDs are the sensitive switch, the rest of the PII is the
# "personal" section, HR remarks their own section.
STATUTORY_FIELDS = ("pan_number", "aadhaar_number", "aadhaar_last4", "uan_number", "esic_number")
PERSONAL_FIELDS = tuple(f for f in PII_FIELDS if f not in STATUTORY_FIELDS)
_FEATURE_FIELDS = (("personal", PERSONAL_FIELDS), ("statutory_ids", STATUTORY_FIELDS), ("hr_notes", ("notes",)))

# Role-wise UI visibility entry of this screen (core/features/hr.py register_visibility):
# the coded dropdowns a role may narrow. The form only offers the allowed values;
# the server refuses the rest here so a value can't be sent by hand.
EMPLOYEES_VISIBILITY_KEY = "hr:employees"
_VISIBILITY_DROPDOWNS = ("worker_type", "employment_type", "attendance_policy")


def _check_visibility(user: User, payload, current: HrEmployeeProfile | None) -> None:
    """422 for a dropdown value outside what `user`'s roles allow — every value
    on a new record (incl. the Worker Category default the column would take),
    only a CHANGED value on an existing one (an older record keeps its value)."""
    for field in _VISIBILITY_DROPDOWNS:
        value = getattr(payload, field, None)
        if current is None:
            if field == "worker_type":
                value = value or "office"  # hr_employee_profiles.worker_type default when the form sends nothing
            visibility.ensure_option_allowed(user, EMPLOYEES_VISIBILITY_KEY, field, value)
        elif field in payload.model_fields_set and value != getattr(current, field, None):
            visibility.ensure_option_allowed(user, EMPLOYEES_VISIBILITY_KEY, field, value)


def _mask(viewer: User, resp: HrEmployeeProfileResponse) -> HrEmployeeProfileResponse:
    """Blank the record sections `viewer`'s roles don't grant (response only —
    the stored data is untouched)."""
    blank = {f: None for fk, fields in _FEATURE_FIELDS
             if not can_feature(viewer, "hr", "employees", fk, "view") for f in fields}
    return resp.model_copy(update=blank) if blank else resp


def _drop_ungranted(viewer: User, payload, creating: bool) -> None:
    """A save from a role without create / edit on a section leaves that
    section's stored values as they are (the form hides them, and a masked
    blank must never overwrite real data)."""
    action = "create" if creating else "edit"
    for fk, fields in _FEATURE_FIELDS:
        allowed = can_feature(viewer, "hr", "employees", fk, "view" if fk == "hr_notes" else action)
        if not allowed:
            for f in fields:
                payload.model_fields_set.discard(f)


# Documents with confidentiality HR_ONLY_CONFIDENTIALITY (services/access.py)
# are visible to HR only — never listed on the employee's own My HR page.
MAX_DOCUMENT_BYTES = 100 * 1024 * 1024  # owner, 2026-12-04 (was 25 MB)
# Papers from an employee's past employers: need the company name, period optional.
PREVIOUS_EMPLOYMENT_TYPE = "Previous Employment"


def _get_user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User #{user_id} does not exist. They may have been removed — go back to the Employees list and refresh.")
    return user


def _ensure_not_own_record(actor: User, target: User, what: str) -> None:
    """HR staff never verify, upload or delete documents on their own record (four-eyes): identity and
    joining papers must be handled by another HR user or an admin (security review 2026-11-26, AZA-12)."""
    from app.core.permission_registry import is_admin_user

    if target.id == actor.id and not is_admin_user(actor):
        raise HTTPException(
            status_code=403,
            detail=f"You can't {what} on your own employee record - another HR user or an admin must do it so a second person checks it. "
                   "Ask them, or upload your papers through My HR if your company allows it.",
        )


def _hide_own_hr_only(actor: User, owner_id: int, document: UserDocument) -> bool:
    """True when `actor` is the owner and the file is HR-only (an employee never sees their own HR-only files, same as My HR)."""
    return owner_id == actor.id and document.confidentiality == HR_ONLY_CONFIDENTIALITY


def _require_sharepoint() -> None:
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(
            status_code=503,
            detail="Document storage (SharePoint) is not configured on the server, so files can't be uploaded or opened. Ask the portal admin to set SHAREPOINT_SITE_ID in the backend .env.",
        )


def _content_response(document: UserDocument, content: bytes, content_type: str | None) -> Response:
    safe_name = (document.filename or "document").replace('"', "").replace("\r", "").replace("\n", "")
    return Response(
        content=content,
        media_type=document.content_type or content_type or "application/octet-stream",
        headers={"Content-Disposition": f'inline; filename="{safe_name}"'},
    )


def _with_verifier(db: Session, docs: list[UserDocument]) -> list[UserDocument]:
    """Fill verified_by_name for the response (not a column)."""
    ids = {d.verified_by_id for d in docs if d.verified_by_id}
    names = {u.id: u.name for u in db.query(User).filter(User.id.in_(ids)).all()} if ids else {}
    for d in docs:
        d.verified_by_name = names.get(d.verified_by_id)
    return docs


class DocumentVerifyPayload(BaseModel):
    status: str  # pending | verified | rejected
    remarks: str | None = None


def _verify(db: Session, document: UserDocument, payload: DocumentVerifyPayload, user: User, owner_name: str) -> UserDocument:
    from app.modules.hr.models.employee_profile import VERIFICATION_STATUSES

    if payload.status not in VERIFICATION_STATUSES:
        raise HTTPException(status_code=422, detail=f"'{payload.status}' is not a verification status. Use one of: {', '.join(VERIFICATION_STATUSES.values())}.")
    remarks = (payload.remarks or "").strip() or None
    if payload.status == "rejected" and not remarks:
        raise HTTPException(status_code=422, detail="Say why the document is rejected (e.g. 'blurred scan', 'expired', 'name doesn't match'), so it can be fixed and uploaded again.")
    old = document.verification_status
    document.verification_status = payload.status
    document.verified_by_id = user.id if payload.status != "pending" else None
    document.verified_at = datetime.now(timezone.utc) if payload.status != "pending" else None
    if remarks:
        document.remarks = remarks
    record_audit(
        db, entity_type="user_document", entity_id=document.id, action="update", module_key="hr",
        summary=f"{document.document_name} of {owner_name} marked {payload.status} by {user.name}" + (f": {remarks}" if remarks else ""),
        old_value={"verification_status": old}, new_value={"verification_status": payload.status, "remarks": remarks},
        user_id=user.id,
    )
    db.commit()
    db.refresh(document)
    return _with_verifier(db, [document])[0]


class DocumentDetailsUpdate(BaseModel):
    """Change an employee document's details without re-uploading the file (2026-12-10)."""
    document_type: str | None = None
    document_name: str | None = None
    document_number: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None
    issuing_authority: str | None = None
    confidentiality: str | None = None
    tags: list[str] | None = None
    remarks: str | None = None
    previous_company: str | None = None
    period_from: date | None = None
    period_to: date | None = None


# Changing one of these on a verified joining document sends it back to HR's check.
_REVERIFY_FIELDS = ("document_type", "document_number", "issue_date", "expiry_date", "issuing_authority",
                    "previous_company", "period_from", "period_to")
_EDITABLE_DOC_FIELDS = tuple(DocumentDetailsUpdate.model_fields)


def _edit_document(db: Session, user: User, document: UserDocument, payload: DocumentDetailsUpdate, owner_name: str) -> UserDocument:
    """Apply a details edit to one employee document (HR). The file itself is changed with Replace."""
    from app.core.audit import mask_value
    from app.modules.hr.services.document_rules import validate_document_meta_change

    data = payload.model_dump(exclude_unset=True)
    for key in ("document_type", "document_name", "document_number", "issuing_authority", "confidentiality", "remarks", "previous_company"):
        if key in data and isinstance(data[key], str):
            data[key] = data[key].strip() or None
    if "tags" in data:
        data["tags"] = [t.strip() for t in (data["tags"] or []) if t and t.strip()] or None
    if "document_type" in data and not data["document_type"]:
        raise HTTPException(status_code=422, detail="Document type can't be empty. Pick a type (e.g. ID Proof, Offer Letter).")
    if "document_name" in data and not data["document_name"]:
        raise HTTPException(status_code=422, detail="Document name can't be empty. Enter a name so people can tell the files apart (e.g. 'PAN card').")
    validate_document_meta_change(document, data)
    merged = {k: data.get(k, getattr(document, k)) for k in _EDITABLE_DOC_FIELDS}
    if merged["issue_date"] and merged["expiry_date"] and merged["expiry_date"] < merged["issue_date"]:
        raise HTTPException(status_code=422, detail=(
            f"Expiry date ({merged['expiry_date'].strftime('%d-%m-%Y')}) is before the issue date "
            f"({merged['issue_date'].strftime('%d-%m-%Y')}). Check both dates."))
    if merged["document_type"] == PREVIOUS_EMPLOYMENT_TYPE:
        if not merged["previous_company"]:
            raise HTTPException(status_code=422, detail="Enter the previous company's name — the employer that issued this document.")
        if merged["period_from"] and merged["period_to"] and merged["period_to"] < merged["period_from"]:
            raise HTTPException(status_code=422, detail="Period 'To' is before 'From'. Check both dates.")
    else:
        for key in ("previous_company", "period_from", "period_to"):
            if getattr(document, key) is not None or data.get(key) is not None:
                data[key] = None
    old, new = {}, {}
    for key, value in data.items():
        if getattr(document, key) != value:
            old[key], new[key] = getattr(document, key), value
            setattr(document, key, value)
    if not new:
        return _with_verifier(db, [document])[0]
    reverify = document.verification_status == "verified" and any(k in new for k in _REVERIFY_FIELDS)
    if reverify:
        document.verification_status, document.verified_by_id, document.verified_at = "pending", None, None
    record_audit(
        db, entity_type="user_document", entity_id=document.id, action="update", module_key="hr",
        summary=f"Details of {document.document_type} '{document.document_name}' ({owner_name}) changed: {', '.join(new)}"
                + (" — back to HR's check" if reverify else ""),
        # Document numbers are PAN / Aadhaar / UAN / bank numbers: only the last 4 characters enter the audit trail.
        old_value={k: mask_value(v) if k == "document_number" else str(v) if isinstance(v, date) else v for k, v in old.items()},
        new_value={k: mask_value(v) if k == "document_number" else str(v) if isinstance(v, date) else v for k, v in new.items()},
        user_id=user.id,
    )
    db.commit()
    db.refresh(document)
    return _with_verifier(db, [document])[0]


async def _store_document(
    db: Session, user: User, file: UploadFile, *, owner_name: str, user_id: int | None, profile_id: int | None,
    folder_owner: str, document_type: str | None, document_name: str | None, document_number: str | None,
    issue_date: date | None, expiry_date: date | None, issuing_authority: str | None, confidentiality: str | None,
    tags: str | None, remarks: str | None, checklist_key: str | None,
    previous_company: str | None = None, period_from: date | None = None, period_to: date | None = None,
) -> UserDocument:
    """Validate, upload to SharePoint and record one employee document — for a
    portal account (user_id) or an HR record without one (profile_id). With a
    checklist_key the file counts as that joining document received."""
    from app.modules.hr.services.workforce_rules import CHECKLIST_DOCUMENT_TYPES, DOCUMENTS, SENSITIVE_DOCUMENTS

    checklist_key = (checklist_key or "").strip() or None
    if checklist_key:
        if checklist_key not in DOCUMENTS:
            raise HTTPException(status_code=422, detail=f"'{checklist_key}' is not one of the employee document types. Pick the type from the list on the employee form.")
        document_type = document_type or CHECKLIST_DOCUMENT_TYPES[checklist_key]
        document_name = document_name or DOCUMENTS[checklist_key]
        if checklist_key in SENSITIVE_DOCUMENTS:
            confidentiality = HR_ONLY_CONFIDENTIALITY  # statutory / identity papers: HR only
    if not (document_type or "").strip():
        raise HTTPException(status_code=422, detail="Pick a document type (e.g. ID Proof, Offer Letter).")
    if not (document_name or "").strip():
        raise HTTPException(status_code=422, detail="Enter a document name so people can tell the files apart (e.g. 'PAN card').")
    if issue_date and expiry_date and expiry_date < issue_date:
        raise HTTPException(
            status_code=422,
            detail=f"Expiry date ({expiry_date.strftime('%d-%m-%Y')}) is before the issue date ({issue_date.strftime('%d-%m-%Y')}). Check both dates.",
        )
    if file.size is not None and file.size > MAX_DOCUMENT_BYTES:
        raise HTTPException(status_code=413, detail=f"'{file.filename}' is {file.size / 1024 / 1024:.1f} MB; the limit is 100 MB. Compress or split the file and upload again.")
    previous_company = (previous_company or "").strip() or None
    if document_type.strip() == PREVIOUS_EMPLOYMENT_TYPE:
        if not previous_company:
            raise HTTPException(status_code=422, detail="Enter the previous company's name — the employer that issued this document "
                                                        "(e.g. 'ABC Engineering Pvt Ltd').")
        if period_from and period_to and period_to < period_from:
            raise HTTPException(status_code=422, detail=f"Period 'To' ({period_to.strftime('%d-%m-%Y')}) is before 'From' "
                                                        f"({period_from.strftime('%d-%m-%Y')}). Check both dates.")
    else:  # company / period only describe previous-employment papers
        previous_company, period_from, period_to = None, None, None
    _require_sharepoint()

    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None

    document = UserDocument(
        user_id=user_id,
        hr_profile_id=profile_id,
        checklist_key=checklist_key,
        verification_status="pending" if checklist_key else None,
        document_type=document_type.strip(),
        document_name=document_name.strip(),
        document_number=(document_number or "").strip() or None,
        issue_date=issue_date,
        expiry_date=expiry_date,
        issuing_authority=(issuing_authority or "").strip() or None,
        previous_company=previous_company,
        period_from=period_from,
        period_to=period_to,
        filename=file.filename or "document",
        content_type=file.content_type,
        confidentiality=confidentiality or None,
        tags=tag_list,
        remarks=(remarks or "").strip() or None,
        created_by_id=user.id,
    )
    db.add(document)
    db.flush()
    # One folder per document record: SharePoint PUT replaces a same-named
    # file, so a shared folder let a later 'scan.pdf' (e.g. HR Only) overwrite
    # the file behind an earlier, employee-visible record.
    folder_path = f"{sanitize_folder_name(settings.SHAREPOINT_FOLDER or 'ERP-media')}/hr/employees/{folder_owner}/{document.id}"
    try:
        result = await upload_file_to_sharepoint(settings.SHAREPOINT_SITE_ID, folder_path, file)
    except Exception:
        db.rollback()
        raise
    document.filename = result["name"]
    document.size = result.get("size")
    document.sharepoint_path = result["path"]
    document.sharepoint_url = result.get("webUrl")
    record_audit(
        db, entity_type="user_document", entity_id=document.id, action="create", module_key="hr",
        summary=f"Uploaded {document.document_type} '{document.document_name}' for {owner_name}",
        new_value={"user_id": user_id, "hr_profile_id": profile_id, "document_type": document.document_type,
                   "document_name": document.document_name, "checklist_key": checklist_key,
                   "expiry_date": expiry_date, "confidentiality": document.confidentiality,
                   "previous_company": previous_company, "period_from": period_from, "period_to": period_to},
        user_id=user.id,
    )
    db.commit()
    db.refresh(document)
    return document


# =================================================================== list

@router.get("", response_model=HrEmployeeListResponse)
async def list_employees(
    search: str | None = Query(None, description="Name, email, employee code or machine Attendance ID"),
    department_id: int | None = Query(None),
    department_name: str | None = Query(None, max_length=120, description="Department name, matched in every plant"),
    branch_id: int | None = Query(None),
    designation_id: int | None = Query(None),
    employment_status: str | None = Query(None),
    employment_type: str | None = Query(None),
    worker_type: str | None = Query(None, description="office | factory | contract"),
    has_profile: bool | None = Query(None),
    manager_id: int | None = Query(None),
    user_status: str = Query("active", description="active | inactive | all (portal account status)"),
    sort: str = Query("name"),
    order: str = Query("asc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr),
):
    """Every portal user (paged, no fixed cap) left-joined with their HR
    profile, plus employees without a portal account (has_login=false, opened
    by profile_id). Users without a profile appear with has_profile=false so
    HR can create one."""
    if employment_status and employment_status not in EMPLOYMENT_STATUSES:
        raise HTTPException(status_code=422, detail=f"Unknown employment status '{employment_status}'. Use one of {', '.join(EMPLOYMENT_STATUSES)}.")
    if employment_type and employment_type not in EMPLOYMENT_TYPES:
        raise HTTPException(status_code=422, detail=f"Unknown employment type '{employment_type}'. Use one of {', '.join(EMPLOYMENT_TYPES)}.")
    if worker_type and worker_type not in WORKER_TYPES:
        raise HTTPException(status_code=422, detail=f"Unknown worker type '{worker_type}'. Use one of {', '.join(WORKER_TYPES)}.")
    if user_status not in ("active", "inactive", "all"):
        raise HTTPException(status_code=422, detail="user_status must be 'active', 'inactive' or 'all'.")
    if sort not in svc.SORT_FIELDS:
        raise HTTPException(status_code=422, detail=f"Can't sort by '{sort}'. Sort by one of {', '.join(svc.SORT_FIELDS)}.")
    items, total, total_users, with_profile, without_login = svc.list_employees(
        db, search=search, department_id=department_id, branch_id=branch_id, designation_id=designation_id,
        employment_status=employment_status, employment_type=employment_type, has_profile=has_profile,
        user_status=user_status, manager_id=manager_id, sort=sort, order="desc" if order == "desc" else "asc",
        page=page, page_size=page_size, scope=employee_scope_filter(db, _user),
        worker_scope=worker_scope_filter(db, _user), worker_type=worker_type, department_name=department_name,
    )
    return HrEmployeeListResponse(
        items=items, total=total, page=page, page_size=page_size,
        total_users=total_users, with_profile=with_profile, without_profile=max(total_users - with_profile, 0),
        without_login=without_login,
    )


# =================================================================== self-service

@router.get("/me", response_model=HrEmployeeProfileResponse)
async def get_my_profile(db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    """The signed-in employee's own full record, PII included."""
    return svc.build_profile_response(db, user, svc.get_profile(db, user.id), include_hr_fields=False)


@router.patch("/me", response_model=HrEmployeeProfileResponse)
async def update_my_profile(payload: HrEmployeeSelfUpdate, db: Session = Depends(get_db), user: User = Depends(require_me_edit)):
    """Retired 2026-12-09 (owner): an employee no longer edits their own record - they send a change request
    (POST /hr/profile-changes/me) that HR approves. Kept so an older app gets the reason instead of a 404."""
    raise HTTPException(status_code=409, detail=(
        "Your profile can't be edited directly any more. Use 'Request a change' on My HR - HR approves it and then "
        "your record is updated. If this app has no such button, update the app."))


async def _replace_document(db: Session, user: User, old: UserDocument, file: UploadFile, *, owner_name: str,
                            user_id: int | None, profile_id: int | None, folder_owner: str, remarks: str | None) -> UserDocument:
    """HR swaps the file of any document (whoever uploaded it): the new file keeps the old one's type and
    checklist key and starts again as Awaiting verification; the old file and row are removed. Audited."""
    new = await _store_document(
        db, user, file, owner_name=owner_name, user_id=user_id, profile_id=profile_id, folder_owner=folder_owner,
        document_type=old.document_type, document_name=old.document_name, document_number=None, issue_date=None,
        expiry_date=None, issuing_authority=None, confidentiality=old.confidentiality, tags=None,
        remarks=remarks if remarks is not None else old.remarks, checklist_key=old.checklist_key,
        previous_company=old.previous_company, period_from=old.period_from, period_to=old.period_to,
    )
    # Older records shared one folder per employee: only remove the file once nothing else points at it.
    shared = bool(old.sharepoint_path) and db.query(UserDocument.id).filter(
        UserDocument.sharepoint_path == old.sharepoint_path, UserDocument.id != old.id).first() is not None
    if settings.SHAREPOINT_SITE_ID and old.sharepoint_path and not shared:
        try:
            await delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, old.sharepoint_path)
        except HTTPException:
            pass  # file already gone in SharePoint — the record is still replaced
    record_audit(
        db, entity_type="user_document", entity_id=new.id, action="replace", module_key="hr",
        summary=f"Replaced {old.document_type} '{old.filename}' with '{new.filename}' ({owner_name})",
        old_value={"document_id": old.id, "filename": old.filename, "checklist_key": old.checklist_key,
                   "verification_status": old.verification_status},
        new_value={"document_id": new.id, "filename": new.filename}, user_id=user.id,
    )
    db.delete(old)
    db.commit()
    db.refresh(new)
    return _with_verifier(db, [new])[0]


@router.get("/me/documents", response_model=list[UserDocumentResponse])
async def list_my_documents(db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    return (
        db.query(UserDocument)
        .filter(UserDocument.user_id == user.id)
        .filter((UserDocument.confidentiality.is_(None)) | (UserDocument.confidentiality != HR_ONLY_CONFIDENTIALITY))
        .order_by(UserDocument.id.desc())
        .all()
    )


@router.get("/me/documents/{document_id}/content")
async def get_my_document_content(document_id: int, db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    document = db.query(UserDocument).filter(UserDocument.id == document_id, UserDocument.user_id == user.id).first()
    if not document or document.confidentiality == HR_ONLY_CONFIDENTIALITY:
        raise HTTPException(status_code=404, detail="That document isn't on your record (or is restricted to HR). Refresh the page; if you need a copy, ask HR.")
    _require_sharepoint()
    if not document.sharepoint_path:
        raise HTTPException(status_code=404, detail="This document record has no stored file. Ask HR to upload it again.")
    content, content_type = await download_file_content(settings.SHAREPOINT_SITE_ID, document.sharepoint_path)
    return _content_response(document, content, content_type)


# =================================================================== directory / org chart

@router.get("/directory", response_model=list[HrDirectoryEntry])
async def employee_directory(
    search: str | None = Query(None),
    department: str | None = Query(None),
    db: Session = Depends(get_db),
    # PII-free people picker used across HR forms (any HR tab, My HR included):
    # the hr app (router-level require_hr_module) is enough.
    _user: User = Depends(get_current_user),
):
    """Company directory for everyone: name, designation, department, plant,
    manager and photo only. Exited and deactivated people are excluded."""
    return svc.directory_entries(db, search=search, department=department)


@router.get("/org-chart", response_model=HrOrgChartResponse)
async def employee_org_chart(db: Session = Depends(get_db), _user: User = Depends(require_org_chart)):
    """Flat node list with manager_id links; the client builds the tree.
    People whose manager has left are returned as roots."""
    nodes, roots = svc.org_chart(db)
    return HrOrgChartResponse(nodes=nodes, root_ids=roots)


# =================================================================== dynamic form rules

@router.get("/form-rules")
async def workforce_form_rules(db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    """Field rules of the dynamic workforce form: sections, per-field
    visibility / required conditions, why each field exists and which process
    uses it, document checklists and per-type defaults
    (services/workforce_rules.py). The backend enforces the same rules on save."""
    from app.modules.hr.services.workforce_rules import rules_payload
    from app.modules.main.models.role import Role

    roles = (db.query(Role).filter(Role.is_active.is_(True), Role.is_default.is_(False)).order_by(Role.name).all())
    payload = rules_payload([{"id": r.id, "name": r.name, "description": r.description} for r in roles])
    # Role-wise visibility (core/visibility.py): dropdown -> the values this user may pick, None = every value.
    # The lists above stay complete so an older record's value still shows; the form filters by `allowed`.
    allowed = {f: visibility.allowed_values(_user, EMPLOYEES_VISIBILITY_KEY, f) for f in _VISIBILITY_DROPDOWNS}
    payload["allowed"] = {f: (sorted(v) if v is not None else None) for f, v in allowed.items()}
    return payload


def _record_response(db: Session, profile: HrEmployeeProfile, viewer: User) -> HrEmployeeProfileResponse:
    """A worker record, or — once Portal Access linked it to an account — the account holder's record."""
    if profile.user_id:
        target = db.get(User, profile.user_id)
        return _mask(viewer, svc.build_profile_response(db, target, profile))
    return _mask(viewer, svc.build_worker_response(db, profile))


# =================================================================== HR: employees without a portal account

@router.post("/workers", response_model=HrEmployeeProfileResponse, status_code=201)
async def create_worker(payload: HrWorkerCreate, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    """Add someone who works for us but has no work email / portal login —
    workshop staff, contract labour. They exist only as an HR record."""
    ensure_tab_action(user, "hr", "employees", "create")
    _drop_ungranted(user, payload, creating=True)
    _check_visibility(user, payload, None)
    try:
        profile = svc.upsert_worker(db, None, payload, user)
        ensure_worker_in_scope(db, user, profile)
    except HTTPException:
        db.rollback()
        raise
    db.commit()
    db.refresh(profile)
    return _record_response(db, profile, user)


@router.get("/workers/{profile_id}", response_model=HrEmployeeProfileResponse)
async def get_worker(profile_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, _user, profile)
    return _mask(_user, svc.build_worker_response(db, profile))


@router.patch("/workers/{profile_id}", response_model=HrEmployeeProfileResponse)
async def update_worker(profile_id: int, payload: HrWorkerUpdate, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    ensure_tab_action(user, "hr", "employees", "edit")
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, user, profile)
    _drop_ungranted(user, payload, creating=False)
    _check_visibility(user, payload, profile)
    try:
        svc.upsert_worker(db, profile, payload, user)
    except HTTPException:
        db.rollback()
        raise
    db.commit()
    db.refresh(profile)
    return _record_response(db, profile, user)


@router.delete("/workers/{profile_id}")
async def delete_worker(profile_id: int, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    """Delete an HR record added by mistake (wrong import row, duplicate).
    Needs 'Delete' on HR › Employees (own records only, admin any). Refused
    when the record has history or a portal account — those are marked
    Exited instead, so attendance, approvals and audit keep their person."""
    # Locked so a machine punch arriving meanwhile can't slip past the history check.
    profile = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id == profile_id).with_for_update().first()
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Employee record #{profile_id} does not exist. It may already have been deleted — go back to the Employees list and refresh.")
    ensure_worker_in_scope(db, user, profile)
    ensure_can_delete(user, profile, "hr", "employees", what="employee record")
    name = profile.full_name or profile.employee_code or f"record #{profile_id}"
    if profile.user_id is not None:
        raise HTTPException(
            status_code=409,
            detail=f"'{name}' can't be deleted because a portal account is linked to this record, and their attendance and approvals belong to it. "
                   "If they have left, edit the record and set Employment status to Exited.",
        )
    blockers = svc.worker_delete_blockers(db, profile)
    if blockers:
        raise HTTPException(
            status_code=409,
            detail=f"'{name}' can't be deleted because {'; '.join(blockers)}. "
                   "If they have left, edit the record and set Employment status to Exited instead.",
        )
    documents = db.query(UserDocument).filter(UserDocument.hr_profile_id == profile_id).all()
    files = [d.sharepoint_path for d in documents if d.sharepoint_path]
    balances = svc.delete_unused_balances(db, profile)
    record_audit(
        db, entity_type="hr_employee_profile", entity_id=profile_id, action="delete", module_key="hr",
        summary=f"Deleted employee record {name}" + (f" with {len(documents)} document(s)" if documents else ""),
        old_value={"employee_code": profile.employee_code, "full_name": profile.full_name, "worker_type": profile.worker_type,
                   "department_id": profile.department_id, "branch_id": profile.branch_id,
                   "employment_status": profile.employment_status, "documents": [d.document_name for d in documents],
                   "leave_balances": balances},
        user_id=user.id,
    )
    for document in documents:
        db.delete(document)
    db.flush()
    db.delete(profile)
    db.commit()
    # Files go only after the record is really gone, so a failed delete never leaves a record without its files.
    if files and settings.SHAREPOINT_SITE_ID:
        for path in files:
            try:
                await delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, path)
            except HTTPException:
                pass  # already gone in SharePoint
    return {"ok": True}


class AdminDeleteRecordIn(BaseModel):
    reason: str


# History that is never deleted, not even by an admin: it feeds attendance, leave and the ADP payroll
# export, or is held by a database link that must stay (supervisor changes, profile change requests).
def _admin_delete_hard_blockers(db: Session, profile: HrEmployeeProfile) -> list[str]:
    from app.modules.hr.models.attendance import HrAttendance, HrAttendanceRegularization
    from app.modules.hr.models.leave import HrLeaveRequest
    from app.modules.hr.models.org_structure import HrReportingChange
    from app.modules.hr.models.overtime import HrOvertime
    from app.modules.hr.models.profile_change import HrProfileChangeRequest
    from app.modules.hr.models.punch import HrPunch
    from app.modules.hr.models.roster import HrShiftRoster

    out: list[str] = []
    team = db.query(HrEmployeeProfile.id).filter(HrEmployeeProfile.reporting_profile_id == profile.id,
                                                 HrEmployeeProfile.id != profile.id).count()
    if team:
        out.append(f"they are the supervisor of {team} employee record{'s' if team != 1 else ''} — pick another supervisor on those records first")
    for model, col, what in ((HrAttendance, HrAttendance.profile_id, "attendance day"), (HrPunch, HrPunch.profile_id, "punch"),
                             (HrLeaveRequest, HrLeaveRequest.profile_id, "leave request"), (HrOvertime, HrOvertime.profile_id, "overtime entry"),
                             (HrAttendanceRegularization, HrAttendanceRegularization.profile_id, "attendance correction"),
                             (HrShiftRoster, HrShiftRoster.profile_id, "roster day"),
                             (HrReportingChange, HrReportingChange.subject_profile_id, "supervisor change request"),
                             (HrProfileChangeRequest, HrProfileChangeRequest.profile_id, "profile change request")):
        n = db.query(model).filter(col == profile.id).count()
        if n:
            out.append(f"they have {n} {what}{'s' if n != 1 else ''}")
    return out


@router.post("/workers/{profile_id}/admin-delete")
async def admin_delete_record(profile_id: int, payload: AdminDeleteRecordIn, db: Session = Depends(get_db),
                              user: User = Depends(get_current_user)):
    """Admin override (owner decision 2026-12-10): delete an HR record that a normal user can't delete because a
    portal account is linked or it has lifecycle events. Still refused when the record has attendance, punches, leave,
    overtime, corrections, roster days, supervisor / profile change requests or a team — those must stay for payroll
    and audit (mark the person Exited instead). The linked portal account itself is NOT deleted; it simply has no HR
    record afterwards. Admin only, with a written reason, audited."""
    from app.core.admin_override import admin_override, is_admin
    from app.modules.hr.models.lifecycle import HrLifecycleEvent

    if not is_admin(user):
        raise HTTPException(status_code=403, detail=(
            "Only a portal admin can delete an employee record that has a portal account or lifecycle events. "
            "Use Delete for a record added by mistake, or edit the record and set Employment status to Exited."))
    profile = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id == profile_id).with_for_update().first()
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Employee record #{profile_id} does not exist. It may already have been deleted — go back to the Employees list and refresh.")
    name = profile.full_name or profile.employee_code or f"record #{profile_id}"
    hard = _admin_delete_hard_blockers(db, profile)
    if hard:
        raise HTTPException(status_code=409, detail=(
            f"'{name}' can't be deleted, not even by an admin, because {'; '.join(hard)}. That history feeds attendance, "
            "leave and payroll and must stay. Edit the record and set Employment status to Exited instead."))
    lifecycle = db.query(HrLifecycleEvent).filter(HrLifecycleEvent.profile_id == profile.id).count()
    locks = []
    if profile.user_id is not None:
        locks.append("a portal account is linked to it")
    if lifecycle:
        locks.append(f"it has {lifecycle} lifecycle event{'s' if lifecycle != 1 else ''}")
    lock = (f"'{name}' normally can't be deleted because {' and '.join(locks)}." if locks
            else f"'{name}' has no history, so it can be deleted with the normal Delete button.")
    reason = admin_override(
        db, user, reason=payload.reason, lock=lock, entity_type="hr_employee_profile", entity_id=profile.id, module_key="hr",
        action="delete", summary=f"Employee record {name} deleted" + (f" ({'; '.join(locks)})" if locks else ""),
        old_value={"employee_code": profile.employee_code, "full_name": profile.full_name, "user_id": profile.user_id,
                   "employment_status": profile.employment_status, "lifecycle_events": lifecycle},
    )
    # Files on the record alone go with it; files that also belong to the linked account stay on the account.
    documents = db.query(UserDocument).filter(UserDocument.hr_profile_id == profile_id).all()
    files: list[str] = []
    kept = 0
    for d in documents:
        if d.user_id is not None:
            d.hr_profile_id = None
            kept += 1
        else:
            if d.sharepoint_path:
                files.append(d.sharepoint_path)
            db.delete(d)
    balances = svc.delete_unused_balances(db, profile)
    # Lifecycle events keep their history (profile link is SET NULL in the database) — say so in the audit.
    db.query(HrLifecycleEvent).filter(HrLifecycleEvent.profile_id == profile.id).update({"profile_id": None}, synchronize_session=False)
    record_audit(
        db, entity_type="hr_employee_profile", entity_id=profile_id, action="delete", module_key="hr",
        summary=f"Deleted employee record {name} (admin override: {reason})"
                + (f"; {len(documents) - kept} document(s) removed" if len(documents) - kept else "")
                + (f"; {kept} document(s) kept on the portal account" if kept else ""),
        old_value={"leave_balances": balances, "documents": [d.document_name for d in documents]},
        user_id=user.id,
    )
    db.flush()
    db.delete(profile)
    db.commit()
    if files and settings.SHAREPOINT_SITE_ID:
        for path in files:
            try:
                await delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, path)
            except HTTPException:
                pass  # already gone in SharePoint
    return {"ok": True, "documents_kept_on_account": kept}


# =================================================================== admin: attach a portal account to an HR record
# Owner, 2026-12-05 (reverses the 2026-12-04 "never linked" rule): only a portal
# admin attaches a Microsoft account to an HR record, by hand. Never automatic,
# never by work email. Attaching gives no role; roles stay in Users & Roles.

ATTACH_ADMIN_ONLY = "Only a portal admin can attach a Microsoft account to an HR record. Ask an admin to do it from the record's Portal account section."


class AttachAccountIn(BaseModel):
    user_id: int


def _require_admin(user: User) -> None:
    from app.core.permission_registry import is_admin_user

    if not is_admin_user(user):
        raise HTTPException(status_code=403, detail=ATTACH_ADMIN_ONLY)


@router.get("/linkable-records")
async def linkable_records(search: str | None = Query(None), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """HR records with no portal account yet, not exited (admin only). The
    admin picks one from Organization > Users > the user's profile."""
    _require_admin(user)
    from sqlalchemy import func, or_

    P = HrEmployeeProfile
    q = db.query(P).filter(P.user_id.is_(None), P.employment_status != "exited")
    term = (search or "").strip().lower()
    if term:
        q = q.filter(or_(func.lower(P.full_name).contains(term), func.lower(P.employee_code).contains(term),
                         func.lower(P.work_email).contains(term)))
    rows = q.order_by(P.employee_code.asc(), P.full_name.asc()).limit(1000).all()
    return [{"id": p.id, "full_name": p.full_name, "employee_code": p.employee_code, "work_email": p.work_email} for p in rows]


@router.get("/by-account/{user_id}/record")
async def record_of_account(user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The HR record attached to an account, or null (admin only)."""
    _require_admin(user)
    p = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == user_id).first()
    return None if p is None else {"id": p.id, "full_name": p.full_name, "employee_code": p.employee_code, "work_email": p.work_email}


@router.post("/workers/{profile_id}/account")
async def attach_account(profile_id: int, payload: AttachAccountIn, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    """Attach a Microsoft account to an HR record that has none (admin only).
    From then on the record is that account's HR profile: machine punches with
    the record's Employee ID count in the account's attendance."""
    _require_admin(user)
    from app.modules.hr.services import workforce_link

    profile = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id == profile_id).with_for_update().first()
    if profile is None:
        raise HTTPException(status_code=404, detail=f"HR record #{profile_id} doesn't exist. Go back to the Employees list and refresh.")
    name = profile.full_name or "This record"
    code = f" ({profile.employee_code})" if profile.employee_code else ""
    if profile.user_id:
        current = db.get(User, profile.user_id)
        raise HTTPException(status_code=409, detail=f"{name}{code} already has the portal account {current.email if current else '#' + str(profile.user_id)}.")
    if profile.employment_status == "exited":
        raise HTTPException(status_code=409, detail=f"{name}{code} is marked Exited. Rehire them through HR > Lifecycle first, then attach the account.")
    account = db.get(User, payload.user_id)
    if account is None:
        raise HTTPException(status_code=404, detail="That portal account doesn't exist any more. Refresh the list and pick again.")
    if not account.is_active:
        raise HTTPException(status_code=409, detail=f"{account.email} is deactivated. Re-activate it in Organization > Users first, or pick another account.")
    other = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == account.id).first()
    if other is not None:
        other_code = f" ({other.employee_code})" if other.employee_code else ""
        raise HTTPException(status_code=409, detail=f"{account.email} already has its own HR record: {other.full_name or account.name}{other_code}. "
                                                    "One account belongs to one employee. Use that record, or remove the duplicate first.")
    claimed = svc.claim_account_rows(db, profile, account)  # 409 on clashing days, before anything changes
    workforce_link.link(db, profile, account, role=None, actor=user, give_role=False)
    record_audit(db, entity_type="hr_employee_profile", entity_id=profile.id, action="account_attached", module_key="hr",
                 summary=f"Portal account {account.email} attached to HR record {name}{code} by {user.name}",
                 old_value={"user_id": None}, new_value={"user_id": account.id}, user_id=user.id)
    if claimed:
        record_audit(db, entity_type="hr_employee_profile", entity_id=profile.id, action="old_rows_claimed", module_key="hr",
                     summary=f"Attendance and leave rows of {account.email} from before it had an HR record moved to {name}{code}",
                     new_value=claimed, user_id=user.id)
    db.commit()
    return {"profile_id": profile.id, "user_id": account.id, "user_name": account.name, "user_email": account.email}


# =================================================================== HR: documents of employees without a portal account

def _worker_document_or_404(db: Session, profile: HrEmployeeProfile, document_id: int) -> UserDocument:
    document = db.query(UserDocument).filter(UserDocument.id == document_id, UserDocument.hr_profile_id == profile.id,
                                             UserDocument.user_id.is_(None)).first()
    if not document:
        raise HTTPException(status_code=404, detail=f"Document #{document_id} isn't on {profile.full_name or 'this employee'}'s record. It may have been deleted — refresh the page.")
    return document


@router.get("/workers/{profile_id}/documents", response_model=list[UserDocumentResponse])
async def list_worker_documents(profile_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    ensure_feature_action(_user, "hr", "employees", "documents", "view")
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, _user, profile)
    return _with_verifier(db, db.query(UserDocument).filter(UserDocument.hr_profile_id == profile_id, UserDocument.user_id.is_(None))
                          .order_by(UserDocument.id.desc()).all())


@router.post("/workers/{profile_id}/documents/{document_id}/verify", response_model=UserDocumentResponse)
async def verify_worker_document(profile_id: int, document_id: int, payload: DocumentVerifyPayload, db: Session = Depends(get_db),
                                 user: User = Depends(require_hr)):
    """HR marks a document Verified or Rejected (rejection needs remarks)."""
    ensure_feature_action(user, "hr", "employees", "documents", "approve")
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, user, profile)
    return _verify(db, _worker_document_or_404(db, profile, document_id), payload, user, profile.full_name or f"record #{profile_id}")


@router.post("/workers/{profile_id}/documents", response_model=UserDocumentResponse, status_code=201)
async def upload_worker_document(
    profile_id: int,
    file: UploadFile = File(...),
    document_type: str | None = Form(None),
    document_name: str | None = Form(None),
    document_number: str | None = Form(None),
    issue_date: date | None = Form(None),
    expiry_date: date | None = Form(None),
    issuing_authority: str | None = Form(None),
    confidentiality: str | None = Form(None),
    tags: str | None = Form(None),
    remarks: str | None = Form(None),
    checklist_key: str | None = Form(None),
    previous_company: str | None = Form(None),
    period_from: date | None = Form(None),
    period_to: date | None = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    ensure_feature_action(user, "hr", "employees", "documents", "create")
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, user, profile)
    return await _store_document(
        db, user, file, owner_name=profile.full_name or f"record #{profile_id}", user_id=None, profile_id=profile_id,
        folder_owner=f"record-{profile_id}", document_type=document_type, document_name=document_name,
        document_number=document_number, issue_date=issue_date, expiry_date=expiry_date, issuing_authority=issuing_authority,
        confidentiality=confidentiality, tags=tags, remarks=remarks, checklist_key=checklist_key,
        previous_company=previous_company, period_from=period_from, period_to=period_to,
    )


@router.post("/workers/{profile_id}/documents/{document_id}/replace", response_model=UserDocumentResponse)
async def replace_worker_document(profile_id: int, document_id: int, file: UploadFile = File(...), remarks: str | None = Form(None),
                                  db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    """Replace a document's file (HR, any document). The new file is verified again."""
    ensure_feature_action(user, "hr", "employees", "documents", "create")
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, user, profile)
    old = _worker_document_or_404(db, profile, document_id)
    return await _replace_document(db, user, old, file, owner_name=profile.full_name or f"record #{profile_id}", user_id=None,
                                   profile_id=profile_id, folder_owner=f"record-{profile_id}", remarks=remarks)


@router.get("/workers/{profile_id}/documents/{document_id}/content")
async def get_worker_document_content(profile_id: int, document_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    ensure_feature_action(_user, "hr", "employees", "documents", "export")
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, _user, profile)
    document = _worker_document_or_404(db, profile, document_id)
    _require_sharepoint()
    if not document.sharepoint_path:
        raise HTTPException(status_code=404, detail="This document record has no stored file. Delete it and upload the file again.")
    content, content_type = await download_file_content(settings.SHAREPOINT_SITE_ID, document.sharepoint_path)
    return _content_response(document, content, content_type)


@router.delete("/workers/{profile_id}/documents/{document_id}")
async def delete_worker_document(profile_id: int, document_id: int, db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    ensure_feature_action(user, "hr", "employees", "documents", "delete")
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, user, profile)
    document = _worker_document_or_404(db, profile, document_id)
    # Company delete rule: 'delete' on Employees AND you uploaded it.
    ensure_can_delete(user, SimpleNamespace(created_by_id=document.created_by_id), "hr", "employees", what="employee document")
    if settings.SHAREPOINT_SITE_ID and document.sharepoint_path:
        try:
            await delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, document.sharepoint_path)
        except HTTPException:
            pass  # file already gone in SharePoint — still remove the record
    record_audit(
        db, entity_type="user_document", entity_id=document.id, action="delete", module_key="hr",
        summary=f"Deleted {document.document_type} '{document.document_name}' ({profile.full_name or f'record #{profile_id}'})",
        old_value={"hr_profile_id": profile_id, "document_type": document.document_type, "document_name": document.document_name,
                   "checklist_key": document.checklist_key, "filename": document.filename},
        user_id=user.id,
    )
    db.delete(document)
    db.commit()
    return {"ok": True}


@router.patch("/workers/{profile_id}/documents/{document_id}", response_model=UserDocumentResponse)
async def update_worker_document(profile_id: int, document_id: int, payload: DocumentDetailsUpdate, db: Session = Depends(get_db),
                                 user: User = Depends(require_hr_edit)):
    """Change a document's details (type, name, number, dates, visibility, notes) — HR › Employees › Documents › Edit."""
    ensure_feature_action(user, "hr", "employees", "documents", "edit")
    profile = svc.get_worker(db, profile_id)
    ensure_worker_in_scope(db, user, profile)
    document = _worker_document_or_404(db, profile, document_id)
    return _edit_document(db, user, document, payload, profile.full_name or f"record #{profile_id}")


# =================================================================== HR: one employee

@router.get("/{user_id}", response_model=HrEmployeeProfileResponse)
async def get_employee(user_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    target = _get_user_or_404(db, user_id)
    ensure_employee_in_scope(db, _user, target)
    return _mask(_user, svc.build_profile_response(db, target, svc.get_profile(db, user_id)))


@router.patch("/{user_id}", response_model=HrEmployeeProfileResponse)
async def upsert_employee_profile(
    user_id: int,
    payload: HrEmployeeProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    """Create the HR profile if it doesn't exist yet, otherwise update the
    fields sent. Department / designation / plant are mirrored onto the User
    row; reporting manager and date of joining are written to User."""
    target = _get_user_or_404(db, user_id)
    ensure_employee_in_scope(db, user, target)
    if svc.get_profile(db, user_id) is None:
        # A Microsoft account is never turned into an HR record (owner, 2026-12-04); older linked records stay editable.
        raise HTTPException(status_code=422, detail=svc.NO_ACCOUNT_LINK)
    ensure_tab_action(user, "hr", "employees", "edit")
    from app.core.permission_registry import is_admin_user

    # A portal admin may change everything, their own record included (owner, 2026-12-05).
    if target.id == user.id and not is_admin_user(user):
        raise HTTPException(
            status_code=403,
            detail=(
                "You can't change your own HR record here (reporting manager, grade, status and the like). Ask another HR "
                "user to do it. Your personal contact details can be edited under My HR > Profile."
            ),
        )
    from app.modules.hr.services import assignments as asg

    existing = svc.get_profile(db, user_id)
    _drop_ungranted(user, payload, creating=existing is None)
    _check_visibility(user, payload, existing)
    before = asg.current_values(target, existing) if existing is not None else None
    try:
        profile = svc.upsert_profile(db, target, payload, user)
        # PA30: an org-field change opens a new assignment slice from today.
        asg.sync_from_profile(db, target, before, asg.current_values(target, profile), actor_id=user.id,
                              source="profile_edit")
    except HTTPException:
        db.rollback()  # drop a half-built new profile / User edits
        raise
    db.commit()
    db.refresh(profile)
    db.refresh(target)
    return _mask(user, svc.build_profile_response(db, target, profile))


# =================================================================== HR: documents

@router.get("/{user_id}/documents", response_model=list[UserDocumentResponse])
async def list_employee_documents(user_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    ensure_feature_action(_user, "hr", "employees", "documents", "view")
    ensure_employee_in_scope(db, _user, _get_user_or_404(db, user_id))
    docs = db.query(UserDocument).filter(UserDocument.user_id == user_id).order_by(UserDocument.id.desc()).all()
    return _with_verifier(db, [d for d in docs if not _hide_own_hr_only(_user, user_id, d)])


@router.post("/{user_id}/documents/{document_id}/verify", response_model=UserDocumentResponse)
async def verify_employee_document(user_id: int, document_id: int, payload: DocumentVerifyPayload, db: Session = Depends(get_db),
                                   user: User = Depends(require_hr)):
    """HR marks a document Verified or Rejected (rejection needs remarks)."""
    ensure_feature_action(user, "hr", "employees", "documents", "approve")
    target = _get_user_or_404(db, user_id)
    ensure_employee_in_scope(db, user, target)
    _ensure_not_own_record(user, target, "verify documents")
    document = db.query(UserDocument).filter(UserDocument.id == document_id, UserDocument.user_id == user_id).first()
    if not document:
        raise HTTPException(status_code=404, detail=f"Document #{document_id} isn't on this employee's record. Refresh the page.")
    return _verify(db, document, payload, user, target.name)


@router.post("/{user_id}/documents", response_model=UserDocumentResponse, status_code=201)
async def upload_employee_document(
    user_id: int,
    file: UploadFile = File(...),
    document_type: str = Form(...),
    document_name: str = Form(...),
    document_number: str | None = Form(None),
    issue_date: date | None = Form(None),
    expiry_date: date | None = Form(None),
    issuing_authority: str | None = Form(None),
    confidentiality: str | None = Form(None),
    tags: str | None = Form(None),
    remarks: str | None = Form(None),
    checklist_key: str | None = Form(None, description="Joining-document checklist item this file satisfies"),
    previous_company: str | None = Form(None, description="Document type Previous Employment: the past employer"),
    period_from: date | None = Form(None),
    period_to: date | None = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    ensure_feature_action(user, "hr", "employees", "documents", "create")
    target = _get_user_or_404(db, user_id)
    ensure_employee_in_scope(db, user, target)
    _ensure_not_own_record(user, target, "upload documents")
    return await _store_document(
        db, user, file, owner_name=target.name, user_id=user_id, profile_id=None, folder_owner=str(user_id),
        document_type=document_type, document_name=document_name, document_number=document_number, issue_date=issue_date,
        expiry_date=expiry_date, issuing_authority=issuing_authority, confidentiality=confidentiality, tags=tags,
        remarks=remarks, checklist_key=checklist_key,
        previous_company=previous_company, period_from=period_from, period_to=period_to,
    )


@router.post("/{user_id}/documents/{document_id}/replace", response_model=UserDocumentResponse)
async def replace_employee_document(user_id: int, document_id: int, file: UploadFile = File(...), remarks: str | None = Form(None),
                                    db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    """Replace a document's file (HR, any document). The new file is verified again."""
    ensure_feature_action(user, "hr", "employees", "documents", "create")
    target = _get_user_or_404(db, user_id)
    ensure_employee_in_scope(db, user, target)
    _ensure_not_own_record(user, target, "replace documents")
    old = db.query(UserDocument).filter(UserDocument.id == document_id, UserDocument.user_id == user_id).first()
    if not old:
        raise HTTPException(status_code=404, detail=f"Document #{document_id} isn't on this employee's record. It may have been deleted — refresh the page.")
    return await _replace_document(db, user, old, file, owner_name=target.name, user_id=user_id, profile_id=None,
                                   folder_owner=str(user_id), remarks=remarks)


@router.get("/{user_id}/documents/{document_id}/content")
async def get_employee_document_content(user_id: int, document_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    ensure_feature_action(_user, "hr", "employees", "documents", "export")
    ensure_employee_in_scope(db, _user, _get_user_or_404(db, user_id))
    document = db.query(UserDocument).filter(UserDocument.id == document_id, UserDocument.user_id == user_id).first()
    if not document or _hide_own_hr_only(_user, user_id, document):
        raise HTTPException(status_code=404, detail=f"Document #{document_id} isn't on this employee's record (or is restricted to HR). It may have been deleted — refresh the Documents tab.")
    _require_sharepoint()
    if not document.sharepoint_path:
        raise HTTPException(status_code=404, detail="This document record has no stored file. Delete it and upload the file again.")
    content, content_type = await download_file_content(settings.SHAREPOINT_SITE_ID, document.sharepoint_path)
    return _content_response(document, content, content_type)


@router.delete("/{user_id}/documents/{document_id}")
async def delete_employee_document(user_id: int, document_id: int, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    ensure_feature_action(user, "hr", "employees", "documents", "delete")
    target = _get_user_or_404(db, user_id)
    ensure_employee_in_scope(db, user, target)
    _ensure_not_own_record(user, target, "delete documents")
    document = db.query(UserDocument).filter(UserDocument.id == document_id, UserDocument.user_id == user_id).first()
    if not document:
        raise HTTPException(status_code=404, detail=f"Document #{document_id} isn't on this employee's record. It may already have been deleted — refresh the Documents tab.")
    # Company delete rule: 'delete' on Employees AND you uploaded it. The proxy
    # stops record_owner_id falling back to user_id (the employee, not the uploader).
    ensure_can_delete(user, SimpleNamespace(created_by_id=document.created_by_id), "hr", "employees", what="employee document")
    # Older records shared one folder per employee, so two rows can point at
    # the same file — only remove it once nothing else references it.
    shared = bool(document.sharepoint_path) and db.query(UserDocument.id).filter(
        UserDocument.sharepoint_path == document.sharepoint_path, UserDocument.id != document.id,
    ).first() is not None
    if settings.SHAREPOINT_SITE_ID and document.sharepoint_path and not shared:
        try:
            await delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, document.sharepoint_path)
        except HTTPException:
            pass  # file already gone in SharePoint — still remove the record
    record_audit(
        db, entity_type="user_document", entity_id=document.id, action="delete", module_key="hr",
        summary=f"Deleted {document.document_type} '{document.document_name}' (user #{user_id})",
        old_value={"user_id": user_id, "document_type": document.document_type, "document_name": document.document_name, "filename": document.filename},
        user_id=user.id,
    )
    db.delete(document)
    db.commit()
    return {"ok": True}


@router.patch("/{user_id}/documents/{document_id}", response_model=UserDocumentResponse)
async def update_employee_document(user_id: int, document_id: int, payload: DocumentDetailsUpdate, db: Session = Depends(get_db),
                                   user: User = Depends(require_hr_edit)):
    """Change a document's details (type, name, number, dates, visibility, notes) — HR › Employees › Documents › Edit."""
    ensure_feature_action(user, "hr", "employees", "documents", "edit")
    target = _get_user_or_404(db, user_id)
    ensure_employee_in_scope(db, user, target)
    _ensure_not_own_record(user, target, "change document details")
    document = db.query(UserDocument).filter(UserDocument.id == document_id, UserDocument.user_id == user_id).first()
    if not document:
        raise HTTPException(status_code=404, detail=f"Document #{document_id} isn't on this employee's record. It may have been deleted — refresh the Documents tab.")
    return _edit_document(db, user, document, payload, target.name)


# =================================================================== HR: History

@router.get("/profiles/{profile_id}/history")
async def employee_record_history(profile_id: int, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    """Every change to one employee record, newest first: record edits
    (incl. lifecycle completions and imports), lifecycle events and documents.
    Read from the audit trail; sections the viewer's role hides stay hidden."""
    from app.core.permission_registry import is_admin_user
    from app.modules.hr.services.employee_history import employee_history

    # Admin only (owner, 2026-12-11): the change log is not shown to HR users or anyone else.
    if not is_admin_user(user):
        raise HTTPException(status_code=403, detail="An employee record's History is shown to admins only. Ask an admin if you need to know who changed this record.")
    ensure_feature_action(user, "hr", "employees", "history", "view")
    profile = db.get(HrEmployeeProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Employee record #{profile_id} does not exist. It may have been removed — go back to the Employees list and refresh.")
    if profile.user_id is not None:
        ensure_employee_in_scope(db, user, _get_user_or_404(db, profile.user_id))
    else:
        ensure_worker_in_scope(db, user, profile)
    hidden = {f for fk, fields in _FEATURE_FIELDS if not can_feature(user, "hr", "employees", fk, "view") for f in fields}
    return employee_history(db, profile, hidden)


# =================================================================== HR: Induction certificate

@router.get("/profiles/{profile_id}/induction-certificate.pdf")
async def induction_certificate_pdf(profile_id: int, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    """The company Induction certificate as a PDF — the Word document of record
    (with its edits) once one was saved, otherwise rendered from the record.
    The app shows it in its viewer (Preview) and saves the same bytes (Download)."""
    from app.core.safe_errors import internal_error
    from app.modules.hr.services.calendar import now_ist
    from app.modules.quality.reports.render import render_pdf

    ensure_feature_action(user, "hr", "employees", "documents", "export")
    profile = induction_cert.load_profile(db, profile_id, user)
    spec = induction_cert.certificate_spec(db, profile)

    def render() -> bytes:
        try:
            return render_pdf(spec, f"Generated {now_ist():%d-%m-%Y %H:%M} by {user.name or user.email} from the Premnath Rail portal.")
        except Exception as e:  # noqa: BLE001 — surface the real reason
            raise internal_error("Couldn't build the Induction certificate PDF.", e)

    try:
        from app.modules.main.services import managed_documents
    except ImportError:  # pragma: no cover
        managed_documents = None
    pdf = (await managed_documents.pdf_of_record(db, induction_cert.ENTITY, profile.id, induction_cert.revision(profile), render=render)
           if managed_documents else render())
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{induction_cert.certificate_filename(profile)}.pdf"'})
