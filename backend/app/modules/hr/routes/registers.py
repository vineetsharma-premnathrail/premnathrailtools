"""HR — statutory registers (Factories Act Form 12, Form 25 muster roll,
Form 14 leave register) as managed Word documents + Excel soft copy.

- GET  /hr/registers                       generated registers (filter by plant / type)
- POST /hr/registers                       {register_type, branch_id, year, month?} → create / refresh
- GET  /hr/registers/{id}/preview          the register as data (spec)
- GET  /hr/registers/{id}/xlsx             Excel soft copy
- GET  /hr/registers/{id}/pdf              PDF (the Word document of record once one exists)
- GET  /hr/registers/reports/types         date-range attendance reports offered
- GET  /hr/registers/reports/download      one such report as Excel / PDF / Word (built live, not stored)
Word: the generic managed-document routes (/api/v1/documents/hr_statutory_register/{id}…).
Access: HR › Statutory registers & reports (hr:reports:view / export / print).
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.data_scope import SCOPE_LABELS, user_branch_ids, user_scope
from app.core.permission_registry import can_feature
from app.core.safe_errors import internal_error
from app.db.session import get_db
from app.modules.hr.models.statutory_register import REGISTER_TYPES, HrStatutoryRegister
from app.modules.hr.services import registers as svc
from app.modules.hr.services.access import require_hr_tab
from app.modules.hr.services.calendar import today_ist
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch

try:  # managed Word documents framework
    from app.modules.main.services import managed_documents
except Exception:  # pragma: no cover
    managed_documents = None

router = APIRouter(prefix="/hr/registers", tags=["HR"])
ENTITY = "hr_statutory_register"
require_view = require_hr_tab("reports")
require_export = require_hr_tab("reports", "export")
require_print = require_hr_tab("reports", "print")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class HrRegisterGeneratePayload(BaseModel):
    register_type: str
    branch_id: int
    year: int = Field(ge=2000, le=2100)
    month: int = Field(default=0, ge=0, le=12)


def _period(r: HrStatutoryRegister) -> str:
    if r.register_type == "form25":
        return datetime(r.year, r.month, 1).strftime("%B %Y")
    if r.register_type == "form12":
        return f"As on {datetime(r.year, r.month, 1).strftime('%B %Y') + ' end' if r.month else str(r.year)}"
    return f"Year {r.year}"


def _out(db: Session, r: HrStatutoryRegister) -> dict:
    b = db.get(Branch, r.branch_id)
    u = db.get(User, r.generated_by_id) if r.generated_by_id else None
    return {"id": r.id, "register_type": r.register_type, "register_label": REGISTER_TYPES.get(r.register_type),
            "branch_id": r.branch_id, "branch_name": b.name if b else None, "year": r.year, "month": r.month,
            "period": _period(r), "revision": r.revision, "generated_at": r.generated_at,
            "generated_by_name": u.name if u else None}


def allowed_branch_ids(db: Session, user: User) -> set[int] | None:
    """Plants whose registers `user` may open: None = every plant (organization-wide HR data access); the plants of a
    plant / multi-plant scope; nothing for a scope below plant (own / assigned / department — a register lists the whole
    plant's workforce, security review 2026-11-25, L-1)."""
    level = user_scope(user, "hr")
    if level == "organization":
        return None
    if level not in ("plant", "multi_plant"):
        return set()
    return user_branch_ids(db, user, level)


def ensure_branch_allowed(db: Session, user: User, branch_id: int) -> None:
    """403 with the reason when a register of plant `branch_id` is outside the user's HR data access."""
    allowed = allowed_branch_ids(db, user)
    if allowed is None or branch_id in allowed:
        return
    b = db.get(Branch, branch_id)
    raise HTTPException(
        status_code=403,
        detail=f"Plant {b.name if b else '#' + str(branch_id)} is outside your HR data access — your scope for HR is "
               f"'{SCOPE_LABELS[user_scope(user, 'hr')]}', which covers {len(allowed)} plant(s)"
               + ("" if allowed else " — statutory registers list a whole plant's workforce, so they need at least a Plant scope")
               + ". Pick one of your own plants, or ask an admin to widen your HR data access in Organization › Role & Permissions "
               "(Data access column of your role).",
    )


def _may_see_personal(user: User) -> bool:
    return can_feature(user, "hr", "employees", "personal", "view")


def _load(db: Session, rid: int, user: User | None = None) -> HrStatutoryRegister:
    r = db.get(HrStatutoryRegister, rid)
    if r is None:
        raise HTTPException(status_code=404, detail=f"Register #{rid} doesn't exist. Generate it again from HR › Reports.")
    if user is not None:
        ensure_branch_allowed(db, user, r.branch_id)
    return r


@router.get("/types")
async def register_types(_user: User = Depends(require_view)):
    return [{"key": k, "label": v, "monthly": k == "form25"} for k, v in REGISTER_TYPES.items()]


@router.get("")
async def list_registers(branch_id: int | None = Query(None), register_type: str | None = Query(None),
                         db: Session = Depends(get_db), _user: User = Depends(require_view)):
    q = db.query(HrStatutoryRegister)
    if branch_id:
        ensure_branch_allowed(db, _user, branch_id)
        q = q.filter(HrStatutoryRegister.branch_id == branch_id)
    else:
        allowed = allowed_branch_ids(db, _user)
        if allowed is not None:
            q = q.filter(HrStatutoryRegister.branch_id.in_(allowed or {-1}))
    if register_type:
        q = q.filter(HrStatutoryRegister.register_type == register_type)
    rows = q.order_by(HrStatutoryRegister.year.desc(), HrStatutoryRegister.month.desc(), HrStatutoryRegister.id.desc()).limit(200).all()
    return [_out(db, r) for r in rows]


@router.post("")
async def generate_register(payload: HrRegisterGeneratePayload, db: Session = Depends(get_db), user: User = Depends(require_print)):
    if payload.register_type not in REGISTER_TYPES:
        raise HTTPException(status_code=400, detail=f"Unknown register '{payload.register_type}'. Use one of: {', '.join(REGISTER_TYPES)}.")
    if payload.register_type == "form25" and not payload.month:
        raise HTTPException(status_code=400, detail="The muster roll is monthly — pick the month.")
    month = payload.month if payload.register_type != "leave_register" else 0
    t = today_ist()
    if (payload.year, month or 1) > (t.year, t.month):
        raise HTTPException(status_code=400, detail="That period hasn't started yet. Pick the current or a past period.")
    ensure_branch_allowed(db, user, payload.branch_id)
    svc.build_spec(db, payload.register_type, payload.branch_id, payload.year, month)  # validates plant / month
    row = db.query(HrStatutoryRegister).filter(
        HrStatutoryRegister.register_type == payload.register_type, HrStatutoryRegister.branch_id == payload.branch_id,
        HrStatutoryRegister.year == payload.year, HrStatutoryRegister.month == month).first()
    if row is None:
        row = HrStatutoryRegister(register_type=payload.register_type, branch_id=payload.branch_id, year=payload.year,
                                  month=month, revision=0)
        db.add(row)
    else:
        row.revision = (row.revision or 0) + 1  # data may have changed: the Word draft is offered fresh
    row.generated_by_id = user.id
    row.generated_at = datetime.now(timezone.utc)
    db.flush()
    record_audit(db, entity_type=ENTITY, entity_id=row.id, action="generated", module_key="hr",
                 summary=f"{REGISTER_TYPES[row.register_type]} generated for {_out(db, row)['branch_name']}, {_period(row)} (rev {row.revision})",
                 user_id=user.id)
    db.commit()
    return _out(db, row)


@router.get("/{register_id}/preview")
async def preview_register(register_id: int, db: Session = Depends(get_db), _user: User = Depends(require_view)):
    r = _load(db, register_id, _user)
    return {**_out(db, r), "spec": svc.build_spec(db, r.register_type, r.branch_id, r.year, r.month,
                                                  show_personal=_may_see_personal(_user))}


@router.get("/{register_id}/xlsx")
async def register_xlsx(register_id: int, db: Session = Depends(get_db), user: User = Depends(require_export)):
    r = _load(db, register_id, user)
    spec = svc.build_spec(db, r.register_type, r.branch_id, r.year, r.month, show_personal=_may_see_personal(user))
    try:
        data = svc.spec_to_xlsx(spec)
    except Exception as e:  # noqa: BLE001 — real reason
        raise internal_error("Couldn't build the Excel file.", e)
    record_audit(db, entity_type=ENTITY, entity_id=r.id, action="exported", module_key="hr",
                 summary=f"{REGISTER_TYPES[r.register_type]} exported to Excel", user_id=user.id)
    db.commit()
    return Response(content=data, media_type=XLSX,
                    headers={"Content-Disposition": f'attachment; filename="{spec["number"]}.xlsx"'})


@router.get("/{register_id}/pdf")
async def register_pdf(register_id: int, db: Session = Depends(get_db), user: User = Depends(require_export)):
    """PDF of the register: the Word document of record (edits included) once one exists for this revision,
    else a fresh render. Form 12 without the personal-details right is always rendered with those columns blank."""
    from app.modules.quality.reports.render import render_pdf

    r = _load(db, register_id, user)
    personal = _may_see_personal(user)
    spec = svc.build_spec(db, r.register_type, r.branch_id, r.year, r.month, show_personal=personal)
    printed = f"Printed by {user.name or user.email} on {today_ist():%d-%m-%Y}"
    try:
        if managed_documents and (r.register_type != "form12" or personal):
            data = await managed_documents.pdf_of_record(db, ENTITY, r.id, r.revision or 0, lambda: render_pdf(spec, printed))
        else:
            data = render_pdf(spec, printed)
    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001 — real reason
        raise internal_error("Couldn't build the PDF.", e)
    record_audit(db, entity_type=ENTITY, entity_id=r.id, action="exported", module_key="hr",
                 summary=f"{REGISTER_TYPES[r.register_type]} downloaded as PDF", user_id=user.id)
    db.commit()
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{spec["number"]}.pdf"'})


# ───────────────────────── date-range attendance reports (not stored) ─────────────────────────
@router.get("/reports/types")
async def report_types(_user: User = Depends(require_view)):
    from app.modules.hr.services import attendance_reports as rep

    return [{"key": k, "label": v, "with_ot": k in rep.WITH_OT} for k, v in rep.REPORT_TYPES.items()]


_MIME = {"xlsx": XLSX, "pdf": "application/pdf",
         "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


@router.get("/reports/download")
async def download_report(report: str = Query(...), date_from: date = Query(...), date_to: date | None = Query(None),
                          branch_id: int | None = Query(None), department_id: int | None = Query(None),
                          with_ot: bool = Query(False), include_exited: bool = Query(False), fmt: str = Query("xlsx"),
                          db: Session = Depends(get_db), user: User = Depends(require_export)):
    """One attendance report for date_from..date_to (default today) as Excel, PDF or Word. Plant blank = every plant
    of the user's HR data access."""
    from app.modules.hr.services import attendance_reports as rep
    from app.modules.organization.models.department import Department
    from app.modules.quality.reports.render import render_docx, render_pdf

    date_to = date_to or today_ist()
    if branch_id:
        ensure_branch_allowed(db, user, branch_id)
        branch_ids: set[int] | None = {branch_id}
        b = db.get(Branch, branch_id)
        scope = b.name if b else f"Plant #{branch_id}"
    else:
        branch_ids = allowed_branch_ids(db, user)
        if branch_ids is not None and not branch_ids:
            ensure_branch_allowed(db, user, -1)  # raises the "needs at least a Plant scope" reason
        scope = "All plants" if branch_ids is None else "All my plants"
    if department_id:
        d = db.get(Department, department_id)
        if d is None:
            raise HTTPException(status_code=404, detail=f"Department #{department_id} doesn't exist — pick it again from the list.")
        scope += f" · {d.name}"
    spec = rep.build_report(db, report, branch_ids=branch_ids, scope_label=scope, department_id=department_id,
                            date_from=date_from, date_to=date_to, with_ot=with_ot, include_exited=include_exited, fmt=fmt)
    try:
        if fmt == "xlsx":
            data = svc.spec_to_xlsx(spec)
        elif fmt == "pdf":
            data = render_pdf(spec, f"Printed by {user.name or user.email} on {today_ist():%d-%m-%Y}")
        else:
            data = render_docx(spec)
    except Exception as e:  # noqa: BLE001 — real reason
        raise internal_error(f"Couldn't build the {'Excel' if fmt == 'xlsx' else fmt.upper() if fmt == 'pdf' else 'Word'} file.", e)
    record_audit(db, entity_type="hr_report", entity_id=None, action="exported", module_key="hr",
                 summary=f"{rep.REPORT_TYPES[report]} downloaded ({fmt}) — {scope}, {date_from:%d-%m-%Y} to {date_to:%d-%m-%Y}, "
                         f"{spec['employee_count']} employee(s)", user_id=user.id)
    db.commit()
    return Response(content=data, media_type=_MIME[fmt],
                    headers={"Content-Disposition": f'attachment; filename="{spec["number"]}.{fmt}"'})


def _target(db: Session, entity_id: int, user: User, modify: bool):
    from app.core.permission_registry import can_perform, can_view_tab
    from app.modules.quality.reports.render import render_docx

    r = _load(db, entity_id, user)
    if not can_view_tab(user, "hr", "reports") or (modify and not can_perform(user, "hr", "reports", "print")):
        raise HTTPException(status_code=403, detail="You need HR › Statutory registers & reports ('print' to edit) — ask an admin to grant it in Organization › Role & Permissions.")
    if r.register_type == "form12" and not _may_see_personal(user):
        # The Word file is the document of record shared with everyone who opens it: it must not be built
        # (or saved) with the personal columns blanked, nor with them shown to a role that may not see them.
        raise HTTPException(status_code=403, detail="Form 12 prints date of birth, sex and residential address, so its Word document needs "
                            "HR › Employees › Personal details & contact › View. Ask an admin to grant it in Organization › Role & Permissions "
                            "— the on-screen preview and Excel copy stay available without it, with those columns blank.")
    spec = svc.build_spec(db, r.register_type, r.branch_id, r.year, r.month)
    b = db.get(Branch, r.branch_id)
    return managed_documents.DocumentTarget(
        entity_id=r.id, revision=r.revision or 0, title=f"{REGISTER_TYPES[r.register_type]} — {b.name if b else ''} {_period(r)}",
        folder=managed_documents.sharepoint_folder("HR", "Statutory registers", b.name if b else str(r.branch_id)),
        filename_stem=managed_documents.safe_filename(spec["number"] + (f"-r{r.revision}" if r.revision else "")),
        build_docx=lambda: render_docx(spec),
    )


if managed_documents:
    managed_documents.register(managed_documents.DocumentAdapter(entity_type=ENTITY, app="hr", load=_target))
