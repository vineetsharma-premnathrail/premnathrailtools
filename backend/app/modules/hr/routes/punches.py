"""HR — biometric punch log import and evaluation (time events).

- GET  /hr/punches/import/template
- POST /hr/punches/import?dry_run=      CSV / XLSX of employee_code|email, timestamp, direction, device_id
- GET  /hr/punches?profile_id=&from=&to=   raw punches of one HR employee record (user_id still accepted)
- POST /hr/punches/evaluate             re-build attendance from punches for a date range
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.permissions import require_feature_action
from app.core.import_limits import read_import_upload
from app.db.session import get_db
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import punches as svc
from app.modules.hr.services import approvals as hr_approvals
from app.modules.hr.services import geo_punch
from app.modules.hr.services.access import require_hr_tab
from app.modules.hr.services.approvals import ensure_record_in_scope, record_scope_filter
from app.core.permission_registry import is_admin_user
from app.modules.hr.services.calendar import IST, daterange, is_own_record, login_active, person_name, profile_of_user
from app.modules.hr.services.time_evaluation import as_ist
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user

router = APIRouter(prefix="/hr/punches", tags=["HR"])
require_view = require_hr_tab("attendance")
require_import = require_hr_tab("attendance", "import")
# Attendance › Biometric punches feature (core/features/hr.py)
require_punch_view = require_feature_action("hr", "attendance", "punches", "view")
require_punch_import = require_feature_action("hr", "attendance", "punches", "import")
MAX_UPLOAD = 15 * 1024 * 1024


class HrPunchEvaluatePayload(BaseModel):
    from_date: date
    to_date: date
    profile_ids: list[int] | None = None   # HR employee records (preferred)
    user_ids: list[int] | None = None      # still accepted: resolved to the attached records


def _in_scope(db: Session, user: User) -> set[int] | None:
    """HR employee record ids the user's HR data access covers (None = all)."""
    scope = record_scope_filter(db, user)
    return None if scope is None else {r[0] for r in db.query(HrEmployeeProfile.id).filter(scope).all()}


def _people(db: Session, pids) -> dict[int, tuple[HrEmployeeProfile, User | None]]:
    """HR record id -> (record, attached account or None), for names on a page of results."""
    profs = {p.id: p for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id.in_({i for i in pids if i} or {-1})).all()}
    accs = {u.id: u for u in db.query(User).filter(User.id.in_({p.user_id for p in profs.values() if p.user_id} or {-1})).all()}
    return {i: (p, accs.get(p.user_id) if p.user_id else None) for i, p in profs.items()}


def _own_pids(db: Session, user: User, pids) -> set[int]:
    """Record ids among `pids` that are the HR user's own record (four-eyes: someone else evaluates them). Admins are exempt."""
    if is_admin_user(user):
        return set()
    return {p.id for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id.in_({i for i in pids if i} or {-1})).all()
            if is_own_record(user, p)}


def _day_out(r: svc.DayResult, people: dict) -> dict:
    prof, acc = people.get(r.profile_id, (None, None))
    return {"profile_id": r.profile_id, "user_id": r.user_id, "has_login": r.user_id is not None, "login_active": login_active(acc),
            "user_name": person_name(prof, acc) if prof is not None else None,
            "employee_name": person_name(prof, acc) if prof is not None else None,
            "employee_code": prof.employee_code if prof is not None else None,
            "date": r.date, "action": r.action, "status": r.status, "exceptions": r.exceptions}


@router.get("/import/template")
async def punch_template(_user: User = Depends(require_punch_import)):
    return Response(content=svc.PUNCH_TEMPLATE, media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="punch_log_template.csv"'})


@router.post("/import")
async def import_punch_log(file: UploadFile = File(...), dry_run: bool = Query(False), db: Session = Depends(get_db),
                           user: User = Depends(require_punch_import)):
    content = await read_import_upload(file)  # 10 MB cap, refused while reading; export a shorter date range if it trips
    rows = svc.read_rows(file.filename or "", content)
    if not rows:
        raise HTTPException(status_code=400, detail="The file has no punch rows under the header. Check the export and the template's column names.")
    res = svc.import_punches(db, rows, user, dry_run=dry_run, in_scope=_in_scope(db, user))
    own_pids = _own_pids(db, user, {p[0] for p in res.days})
    days: list[svc.DayResult] = []
    if not dry_run:
        days = svc.derive_days(db, {p for p in res.days if p[0] not in own_pids}, user)
        record_audit(db, entity_type="hr_punch", entity_id=None, action="imported", module_key="hr",
                     summary=(f"Punch log {file.filename} ({res.batch}): {res.inserted} punch(es) loaded, {res.duplicates} duplicate(s), "
                              f"{len(res.errors)} row error(s); {sum(1 for d in days if d.action in ('created', 'updated'))} day(s) evaluated"),
                     user_id=user.id)
        db.commit()
    people = _people(db, {d.profile_id for d in days})
    own_punched = bool(own_pids)
    return {
        "dry_run": dry_run, "batch": res.batch, "total_rows": res.total_rows, "inserted": res.inserted,
        "duplicates": res.duplicates, "errors": res.errors,
        "days": [_day_out(d, people) for d in days],
        "exceptions": [_day_out(d, people) for d in days if d.exceptions],
        "note": ("Your own punches were stored but not evaluated — another HR user has to evaluate your days." if own_punched else None),
    }


@router.get("")
async def list_punches(profile_id: int | None = Query(None), user_id: int | None = Query(None), from_date: date = Query(..., alias="from"), to_date: date = Query(..., alias="to"),
                       db: Session = Depends(get_db), user: User = Depends(require_punch_view)):
    if profile_id:
        target = db.get(HrEmployeeProfile, profile_id)
        if target is None:
            raise HTTPException(status_code=404, detail=f"Employee record #{profile_id} doesn't exist. Pick the employee again from the list.")
    elif user_id:
        target = profile_of_user(db, user_id)
        if target is None:
            raise HTTPException(status_code=404, detail=f"Account #{user_id} has no HR employee record, so it has no punches. Ask HR to attach the account to the employee record.")
    else:
        raise HTTPException(status_code=400, detail="Say which employee: send profile_id (the HR employee record).")
    ensure_record_in_scope(db, user, target)
    if (to_date - from_date).days > 62:
        raise HTTPException(status_code=400, detail="Pick at most 62 days of punches at a time.")
    start = datetime.combine(from_date, time(0, 0)).replace(tzinfo=IST)
    end = datetime.combine(to_date + timedelta(days=1), time(12, 0)).replace(tzinfo=IST)
    rows = (db.query(HrPunch).filter(HrPunch.profile_id == target.id, HrPunch.punched_at >= start, HrPunch.punched_at < end)
            .order_by(HrPunch.punched_at).all())
    return [{"id": p.id, "punched_at": as_ist(p.punched_at), "time": as_ist(p.punched_at).strftime("%d-%m-%Y %H:%M"),
             "direction": p.direction, "device_id": p.device_id, "import_batch": p.import_batch,
             "source": p.source, "status": p.status or "verified", "distance_m": p.distance_m, "reason": p.reason,
             "map_url": geo_punch.map_url(p.latitude, p.longitude)} for p in rows]


@router.post("/evaluate")
async def evaluate_punches(payload: HrPunchEvaluatePayload, db: Session = Depends(get_db), user: User = Depends(require_punch_import)):
    if payload.to_date < payload.from_date or (payload.to_date - payload.from_date).days > 62:
        raise HTTPException(status_code=400, detail="Pick a date range of at most 62 days, with the end on or after the start.")
    start = datetime.combine(payload.from_date, time(0, 0)).replace(tzinfo=IST)
    end = datetime.combine(payload.to_date + timedelta(days=1), time(12, 0)).replace(tzinfo=IST)
    q = db.query(HrPunch.profile_id).filter(HrPunch.punched_at >= start, HrPunch.punched_at < end, HrPunch.profile_id.isnot(None))
    wanted = set(payload.profile_ids or [])
    if payload.user_ids:
        wanted |= {r[0] for r in db.query(HrEmployeeProfile.id).filter(HrEmployeeProfile.user_id.in_(payload.user_ids)).all()}
    if payload.profile_ids or payload.user_ids:
        q = q.filter(HrPunch.profile_id.in_(wanted or {-1}))
    scope = _in_scope(db, user)
    pids = {r[0] for r in q.distinct().all()}
    pids -= _own_pids(db, user, pids)
    if scope is not None:
        pids &= scope
    pairs = {(u, d) for u in pids for d in daterange(payload.from_date, payload.to_date)}
    days = svc.derive_days(db, pairs, user)
    record_audit(db, entity_type="hr_punch", entity_id=None, action="evaluated", module_key="hr",
                 summary=f"Punches re-evaluated {payload.from_date:%d-%m-%Y}–{payload.to_date:%d-%m-%Y}: {len(days)} day(s)", user_id=user.id)
    db.commit()
    people = _people(db, pids)
    return {"days": [_day_out(d, people) for d in days], "exceptions": [_day_out(d, people) for d in days if d.exceptions]}


# ─────────────── Phone punches outside the punch locations (approvals) ───────────────
# My HR › Attendance check-in / check-out outside every punch location waits
# for the reporting manager (services/geo_punch.py). Shown in HR › Approvals.

class HrGeoPunchDecisionPayload(BaseModel):
    remarks: str | None = None


def _geo_rows(db: Session, rows: list[HrPunch], viewer: User) -> list[dict]:
    areqs = hr_approvals.latest_by_entity(db, hr_approvals.GEO_PUNCH_ENTITY, [p.id for p in rows])
    people = _people(db, {p.profile_id for p in rows})
    sites = geo_punch.site_names(db)
    out = []
    for p in rows:
        prof, acc = people.get(p.profile_id or 0, (None, None))
        name = person_name(prof, acc) if prof is not None else None
        out.append({
            **geo_punch.punch_out(p, sites),
            "date": geo_punch.day_of(p), "profile_id": p.profile_id, "user_id": p.user_id, "has_login": p.user_id is not None,
            "login_active": login_active(acc), "user_name": name, "employee_name": name,
            "employee_code": prof.employee_code if prof is not None else None,
            "approval_request_id": areqs[p.id].id if p.id in areqs else None,
            "can_decide": p.status == "pending" and hr_approvals.can_decide_engine(db, viewer, areqs.get(p.id)),
        })
    return out


@router.get("/geo/pending-for-me")
async def geo_punches_pending_for_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Outside-location phone punches waiting for the signed-in user's decision."""
    ids = hr_approvals.inbox_ids(db, user, hr_approvals.GEO_PUNCH_ENTITY)
    if not ids:
        return []
    rows = (db.query(HrPunch).filter(HrPunch.id.in_(ids), HrPunch.status == "pending",
                                       or_(HrPunch.user_id.is_(None), HrPunch.user_id != user.id))
            .order_by(HrPunch.punched_at.asc()).all())
    return _geo_rows(db, rows, user)


def _decide_geo(db: Session, punch_id: int, user: User, approve: bool, remarks: str | None) -> dict:
    p = db.query(HrPunch).filter(HrPunch.id == punch_id).with_for_update().populate_existing().first()
    if p is None:
        raise HTTPException(status_code=404, detail=f"Punch #{punch_id} doesn't exist. Refresh HR › Approvals — it may have been removed.")
    if p.status != "pending":
        raise HTTPException(status_code=400, detail=f"This punch is already {p.status}, so it can't be decided again. Refresh the page to see its latest status.")
    if not hr_approvals.decide(db, hr_approvals.GEO_PUNCH_ENTITY, p.id, user, approve, remarks, what="punch"):
        raise HTTPException(status_code=409, detail="This punch has no open approval. Ask an admin to check it in Organization › My Approvals.")
    db.commit()
    db.refresh(p)
    return _geo_rows(db, [p], user)[0]


@router.post("/geo/{punch_id}/approve")
async def approve_geo_punch(punch_id: int, payload: HrGeoPunchDecisionPayload | None = None, db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    remarks = ((payload.remarks or "").strip() or None) if payload else None
    return _decide_geo(db, punch_id, user, True, remarks)


@router.post("/geo/{punch_id}/reject")
async def reject_geo_punch(punch_id: int, payload: HrGeoPunchDecisionPayload, db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    remarks = (payload.remarks or "").strip()
    if not remarks:
        raise HTTPException(status_code=400, detail="Give a reason for rejecting so the employee knows why the punch does not count. Add remarks and try again.")
    return _decide_geo(db, punch_id, user, False, remarks)


hr_approvals.register_hr_type(
    hr_approvals.GEO_PUNCH_KEY, "attendance", "Punch outside punch locations", hr_approvals.GEO_PUNCH_ENTITY,
    "/dashboard/hr/approvals", geo_punch.on_decided,
    description="A phone check-in / check-out made outside every punch location (My HR › Attendance), with the "
                "employee's reason. Approving counts the punch in attendance; a rejected punch never counts.",
    context_fields={"direction": {"label": "Punch", "type": "choice", "choices": ["in", "out"],
                                  "choice_labels": {"in": "Check-in", "out": "Check-out"}}},
)
