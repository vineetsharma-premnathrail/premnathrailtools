"""HR & Administration — attendance register, self check-in/out and regularizations.

Owner: Agent C. HR-management endpoints use `Depends(require_hr)`;
self-service endpoints use `Depends(get_current_user)` (see
app/modules/hr/services/access.py). Helpers live in
app/modules/hr/services/attendance.py and services/calendar.py."""
import csv
import io
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.core.reporting.xlsx import safe_row
from app.core.audit import record_audit
from app.core.data_scope import apply_scope
from app.modules.hr.services import approvals as hr_approvals
from app.core.sequential_id import next_sequential_id
from app.core.import_limits import read_import_upload
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department
from app.modules.hr.models.attendance import HrAttendance, HrAttendanceRegularization, REGULARIZATION_STATUSES
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.schemas.attendance import (
    HrAttendanceBulkPayload,
    HrAttendanceCheckPayload,
    HrAttendanceCreate,
    HrAttendanceRegularizationCreate,
    HrAttendanceRegularizationDecisionPayload,
    HrAttendanceRegularizationResponse,
    HrAttendanceResponse,
)
from types import SimpleNamespace

from app.core.permissions import ensure_can_delete
from app.modules.hr.services.access import (
    can_decide, can_hr, ensure_can_decide, ensure_self_or_hr, is_hr_for, require_hr_tab,
    require_me_create, require_me_edit, require_me_view,
)
from app.modules.hr.services.access import require_hr as require_hr_app
from app.modules.hr.services.attendance import (
    IMPORT_TEMPLATE,
    STATUS_ALIASES,
    STATUS_LABELS,
    SUMMARY_KEYS,
    day_view,
    fmt_time,
    late_minutes,
    month_bounds,
    month_days,
    parse_date_cell,
    parse_time_cell,
    read_csv,
    resolve_check_times,
    rows_for,
    summarize,
    upsert_attendance,
)
from app.modules.hr.services.calendar import CalendarCache, EmployeeContext, active_employees, now_ist, today_ist
from app.modules.hr.services.leave import fmt_date
from app.modules.hr.services import period_lock
from app.modules.hr.services import geo_punch
from app.modules.hr.services.lookup import department_names, profiles_by_user, user_department_name, users_by_id
from app.utils.notifications import notify_user

router = APIRouter(prefix="/hr/attendance", tags=["HR"])

# HR-team gate for this file: hr app + Permission Matrix › HR › attendance.
require_hr = require_hr_tab("attendance")
require_hr_edit = require_hr_tab("attendance", "edit")      # mark / bulk-mark the register
require_hr_import = require_hr_tab("attendance", "import")
require_hr_export = require_hr_tab("attendance", "export")

SELF_ATTENDANCE_MSG = (
    "You can't mark or change your own attendance here. Ask another HR user to do it, "
    "or raise a regularization request from My HR > Attendance."
)

NOTIFY_TYPE = "hr_attendance"
REG_ENTITY = "hr_attendance_regularization"
REGULARIZATION_WINDOW_DAYS = 60


def _row_response(row: HrAttendance, cache: CalendarCache | None = None, ctx: EmployeeContext | None = None) -> HrAttendanceResponse:
    shift = (cache.shift(row.shift_id) if cache else None) or (ctx.shift if ctx else None)
    return HrAttendanceResponse.model_validate(row).model_copy(update={
        "check_in_time": fmt_time(row.check_in), "check_out_time": fmt_time(row.check_out),
        "late_minutes": late_minutes(row.check_in, shift),
    })


def _employees(db: Session, cache: CalendarCache, branch_id: int | None, department_id: int | None, search: str | None,
               user_id: int | None = None, viewer: User | None = None) -> list[EmployeeContext]:
    """`viewer`: keep only employees inside the viewer's HR data access."""
    term = (search or "").strip().lower()
    allowed: set[int] | None = None
    scope = hr_approvals.employee_scope_filter(db, viewer) if viewer is not None else None
    if scope is not None:
        allowed = {r[0] for r in db.query(User.id).filter(scope).all()}
    out = []
    for user, profile in active_employees(db):
        if user_id and user.id != user_id:
            continue
        if allowed is not None and user.id not in allowed:
            continue
        ctx = cache.context(user, profile, load_profile=False)
        if branch_id and ctx.branch_id != branch_id:
            continue
        if department_id and ctx.department_id != department_id:
            continue
        if term and term not in (user.name or "").lower() and term not in (user.email or "").lower() and term not in (ctx.employee_code or "").lower():
            continue
        out.append(ctx)
    return out


def _employee_brief(ctx: EmployeeContext, branches: dict[int, str]) -> dict:
    return {
        "user_id": ctx.user.id, "user_name": ctx.user.name, "user_email": ctx.user.email,
        "employee_code": ctx.employee_code, "department_name": ctx.department_name,
        "branch_id": ctx.branch_id, "branch_name": branches.get(ctx.branch_id or 0),
        "shift_name": ctx.shift.name if ctx.shift else None,
    }


def _branch_map(db: Session) -> dict[int, str]:
    return {b.id: b.name for b in db.query(Branch.id, Branch.name).all()}


def _leave_row_guard(row: HrAttendance | None, who: str, d: date) -> None:
    if row is not None and row.source == "leave":
        raise HTTPException(
            status_code=409,
            detail=(
                f"{who} is on approved leave on {fmt_date(d)} ({row.remarks or 'leave'}). Changing this day here would "
                "leave their leave balance wrong — cancel or change the leave request instead."
            ),
        )


# ─────────────────────────────── Lookups ───────────────────────────────
@router.get("/lookups")
async def attendance_lookups(db: Session = Depends(get_db), _user: User = Depends(require_hr_app)):
    """Filters and employee pickers for the HR leave/attendance screens
    (shared by both tabs, so only the hr app is checked here)."""
    cache = CalendarCache(db)
    branches = _branch_map(db)
    employees = [_employee_brief(cache.context(u, p, load_profile=False), branches) for u, p in active_employees(db)]
    return {
        "branches": [{"id": k, "name": v} for k, v in sorted(branches.items(), key=lambda kv: kv[1])],
        "departments": [{"id": d.id, "name": d.name, "branch_id": d.branch_id} for d in db.query(Department).order_by(Department.name).all()],
        "employees": employees,
        "statuses": [{"value": k, "label": v} for k, v in STATUS_LABELS.items() if k != "unmarked"],
    }


# ─────────────────────────────── Self service ───────────────────────────────
def _today_payload(db: Session, user: User) -> dict:
    cache = CalendarCache(db)
    ctx = cache.context(user)
    today = today_ist()
    row = db.query(HrAttendance).filter(HrAttendance.user_id == user.id, HrAttendance.attendance_date == today).first()
    view = day_view(cache, ctx, today, row, today)
    shift = ctx.shift
    on_full_leave = bool(row and row.source == "leave" and row.status == "on_leave")
    # Phone punches of today that still count (verified) or wait for the
    # manager (pending): a pending check-in already uses up today's check-in.
    sites = geo_punch.site_names(db)
    punches = [p for p in geo_punch.day_punches(db, user.id, today) if (p.status or "verified") != "rejected"]
    has_in = bool(row and row.check_in) or any(p.direction == "in" for p in punches)
    has_out = bool(row and row.check_out) or any(p.direction == "out" for p in punches)
    return {
        "date": today,
        "now": now_ist(),
        "day": view.as_dict(),
        "shift": {
            "id": shift.id, "name": shift.name, "start_time": shift.start_time.strftime("%H:%M"),
            "end_time": shift.end_time.strftime("%H:%M"), "grace_minutes": shift.grace_minutes,
        } if shift else None,
        "can_check_in": not on_full_leave and not has_in,
        "can_check_out": has_in and not has_out,
        "on_leave": on_full_leave,
        "punches": [geo_punch.punch_out(p, sites) for p in punches],
        "pending_punches": sum(1 for p in punches if p.status == "pending"),
    }


@router.get("/me/today")
async def my_today(db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    return _today_payload(db, user)


def _today_punches(db: Session, user: User, today: date) -> list:
    return [p for p in geo_punch.day_punches(db, user.id, today) if (p.status or "verified") != "rejected"]


def _geo_punch(db: Session, user: User, direction: str, payload: HrAttendanceCheckPayload | None,
               request: Request | None = None) -> dict:
    """Check-in / check-out from My HR › Attendance: always a phone (GPS)
    punch in hr_punches (services/geo_punch.py) — inside a punch location it
    counts at once, outside it waits for the reporting manager."""
    p = payload or HrAttendanceCheckPayload()
    now = now_ist()
    punch, chk = geo_punch.record_punch(
        db, user, direction, now, latitude=p.latitude, longitude=p.longitude, accuracy_m=p.accuracy_m,
        reason=p.reason or p.remarks, client=geo_punch.punch_client(request), is_mocked=p.is_mocked,
    )
    if punch.status == "verified":
        geo_punch.apply_verified(db, punch, user)
    db.commit()
    out = _today_payload(db, user)
    out["punch"] = geo_punch.punch_out(punch, geo_punch.site_names(db))
    out["position"] = chk
    return out


@router.post("/me/geo-check")
async def my_geo_check(payload: HrAttendanceCheckPayload, request: Request, db: Session = Depends(get_db),
                       user: User = Depends(require_me_view)):
    """Before a check-in / check-out: is this phone position inside a punch
    location? (The punch itself checks again.) Nothing is stored."""
    geo_punch.ensure_phone(geo_punch.punch_client(request), payload.is_mocked)
    geo_punch.validate_fix(payload.latitude, payload.longitude, payload.accuracy_m)
    chk = geo_punch.check_position(db, payload.latitude, payload.longitude)
    return {**chk, "message": None if chk["inside"] else geo_punch.outside_message(chk)}


@router.post("/me/check-in")
async def my_check_in(request: Request, payload: HrAttendanceCheckPayload | None = None, db: Session = Depends(get_db),
                      user: User = Depends(require_me_create)):
    today = today_ist()
    row = db.query(HrAttendance).filter(HrAttendance.user_id == user.id, HrAttendance.attendance_date == today).first()
    if row and row.check_in:
        raise HTTPException(
            status_code=400,
            detail=f"You already checked in today at {fmt_time(row.check_in)}. Only one check-in per day is allowed — use Check out when you leave.",
        )
    if row and row.source == "leave" and row.status == "on_leave":
        raise HTTPException(
            status_code=400,
            detail=f"You're on approved leave today ({row.remarks}). If you came to work, cancel the leave first or ask HR to mark your attendance.",
        )
    earlier = [p for p in _today_punches(db, user, today) if p.direction == "in"]
    if earlier:
        e = earlier[0]
        raise HTTPException(
            status_code=400,
            detail=(f"You already checked in today at {fmt_time(e.punched_at)}"
                    + (" — it is waiting for your manager's approval" if e.status == "pending" else "")
                    + ". Only one check-in per day is allowed — use Check out when you leave."),
        )
    return _geo_punch(db, user, "in", payload, request)


@router.post("/me/check-out")
async def my_check_out(request: Request, payload: HrAttendanceCheckPayload | None = None, db: Session = Depends(get_db),
                       user: User = Depends(require_me_edit)):
    today = today_ist()
    row = db.query(HrAttendance).filter(HrAttendance.user_id == user.id, HrAttendance.attendance_date == today).first()
    punches = _today_punches(db, user, today)
    if not (row and row.check_in) and not any(p.direction == "in" for p in punches):
        raise HTTPException(status_code=400, detail="You haven't checked in today, so there is nothing to check out of. Check in first, or raise a regularization request if you forgot.")
    outs = [p for p in punches if p.direction == "out"]
    if (row and row.check_out) or outs:
        when = fmt_time(row.check_out) if row and row.check_out else fmt_time(outs[-1].punched_at)
        raise HTTPException(status_code=400, detail=f"You already checked out today at {when}. If that time is wrong, raise a regularization request.")
    return _geo_punch(db, user, "out", payload, request)


@router.get("/me/day")
async def my_day(attendance_date: date = Query(..., alias="date"), db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    """One day of My Attendance: status, shift, every punch (with where and
    whether it counts), worked time and any correction request."""
    from app.modules.hr.services.time_evaluation import TimeRules, worked_minutes

    today = today_ist()
    if attendance_date > today + timedelta(days=366) or attendance_date < date(2000, 1, 1):
        raise HTTPException(status_code=400, detail="Pick a date from the calendar.")
    cache = CalendarCache(db)
    ctx = cache.context(user)
    row = db.query(HrAttendance).filter(HrAttendance.user_id == user.id, HrAttendance.attendance_date == attendance_date).first()
    view = day_view(cache, ctx, attendance_date, row, today)
    shift = (cache.shift(row.shift_id) if row is not None else None) or cache.shift_on(ctx, attendance_date)
    worked = worked_minutes(row.check_in, row.check_out, TimeRules.load(db)) if row and row.check_in and row.check_out else None
    sites = geo_punch.site_names(db)
    regs = (db.query(HrAttendanceRegularization)
            .filter(HrAttendanceRegularization.user_id == user.id, HrAttendanceRegularization.attendance_date == attendance_date)
            .order_by(HrAttendanceRegularization.id.desc()).all())
    return {
        "date": attendance_date,
        "day": view.as_dict(),
        "shift": {"id": shift.id, "name": shift.name, "start_time": shift.start_time.strftime("%H:%M"),
                  "end_time": shift.end_time.strftime("%H:%M"), "grace_minutes": shift.grace_minutes} if shift else None,
        "punches": [geo_punch.punch_out(p, sites) for p in geo_punch.day_punches(db, user.id, attendance_date)],
        "worked_minutes": worked,
        "regularizations": [r.model_dump(mode="json") for r in _reg_responses(db, regs, user)],
        "can_request_correction": attendance_date <= today and (today - attendance_date).days <= REGULARIZATION_WINDOW_DAYS
                                  and not (row is not None and row.source == "leave" and row.status == "on_leave"),
    }


def _month_payload(db: Session, target: User, year: int, month: int) -> dict:
    start, end = month_bounds(year, month)
    cache = CalendarCache(db)
    ctx = cache.context(target)
    rows = rows_for(db, [target.id], start, end)
    days = month_days(cache, ctx, start, end, rows)
    return {
        "user_id": target.id, "user_name": target.name, "employee_code": ctx.employee_code,
        "department_name": ctx.department_name, "shift_name": ctx.shift.name if ctx.shift else None,
        "year": year, "month": month, "days": [d.as_dict() for d in days], "counts": summarize(days),
    }


@router.get("/me/month")
async def my_month(year: int | None = Query(None), month: int | None = Query(None), db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    t = today_ist()
    return _month_payload(db, user, year or t.year, month or t.month)


# ─────────────────────────────── HR register ───────────────────────────────
@router.get("/month")
async def employee_month(
    user_id: int = Query(...),
    year: int | None = Query(None),
    month: int | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail=f"Employee #{user_id} doesn't exist. Pick the employee again from the list.")
    # Read-only: also shown on Employees › profile › Attendance and to HR approvers.
    if target.id != user.id and not is_hr_for(user, ("attendance", "employees", "approvals")) and target.reporting_manager_id != user.id:
        raise HTTPException(status_code=403, detail="You can see attendance only for yourself and your direct reports. Ask HR for anyone else's.")
    if target.id != user.id and target.reporting_manager_id != user.id:
        hr_approvals.ensure_employee_in_scope(db, user, target)
    t = today_ist()
    return _month_payload(db, target, year or t.year, month or t.month)


@router.get("/register")
async def date_register(
    attendance_date: date | None = Query(None, alias="date"),
    branch_id: int | None = Query(None),
    department_id: int | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr),
):
    d = attendance_date or today_ist()
    cache = CalendarCache(db)
    branches = _branch_map(db)
    emps = _employees(db, cache, branch_id, department_id, search, viewer=_user)
    rows = rows_for(db, [c.user.id for c in emps], d, d)
    cache.prefetch_pending_leave([c.user.id for c in emps])  # "Absent (leave pending)" in one query
    today = today_ist()
    items = []
    for ctx in emps:
        v = day_view(cache, ctx, d, rows.get((ctx.user.id, d)), today)
        items.append({**_employee_brief(ctx, branches), **v.as_dict()})
    counts: dict[str, int] = {k: 0 for k in SUMMARY_KEYS}
    for it in items:
        if it["status"] in counts:
            counts[it["status"]] += 1
    return {"date": d, "items": items, "counts": counts, "total": len(items)}


@router.put("/entries", response_model=HrAttendanceResponse)
async def mark_attendance(payload: HrAttendanceCreate, db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    target = db.get(User, payload.user_id)
    if not target:
        raise HTTPException(status_code=404, detail=f"Employee #{payload.user_id} doesn't exist. Pick the employee again from the list.")
    if target.id == user.id:
        raise HTTPException(status_code=403, detail=SELF_ATTENDANCE_MSG)
    hr_approvals.ensure_employee_in_scope(db, user, target)
    if payload.attendance_date > today_ist() and payload.status not in ("on_duty", "work_from_home", "absent"):
        raise HTTPException(
            status_code=400,
            detail=f"{fmt_date(payload.attendance_date)} is in the future. Only On duty, Work from home or Absent can be marked ahead of time; leave goes through a leave request.",
        )
    cache = CalendarCache(db)
    ctx = cache.context(target)
    existing = db.query(HrAttendance).filter(HrAttendance.user_id == target.id, HrAttendance.attendance_date == payload.attendance_date).first()
    _leave_row_guard(existing, target.name, payload.attendance_date)
    if payload.status == "on_leave":
        raise HTTPException(
            status_code=400,
            detail="Leave days are created by approving a leave request so the balance is deducted. Apply leave for the employee (HR → Leave) instead of marking 'On leave' here.",
        )
    ci, co = resolve_check_times(payload.attendance_date, payload.check_in, payload.check_out, ctx.shift)
    row, _ = upsert_attendance(
        db, user_id=target.id, attendance_date=payload.attendance_date, status=payload.status, source="manual",
        actor_id=user.id, check_in=ci, check_out=co, remarks=payload.remarks or "",
        shift_id=ctx.shift.id if ctx.shift else None,
    )
    db.commit()
    db.refresh(row)
    return _row_response(row, cache, ctx)


@router.delete("/entries/{entry_id}")
async def delete_attendance(entry_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    row = db.get(HrAttendance, entry_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Attendance entry #{entry_id} doesn't exist. Refresh the register — it may already be cleared.")
    if row.user_id == _user.id:
        raise HTTPException(status_code=403, detail=SELF_ATTENDANCE_MSG)
    hr_approvals.ensure_scope_unless_party(db, _user, row)  # HR data access (Organization › Role & Permissions)
    # Company delete rule: 'delete' on Attendance AND you marked this entry
    # yourself (marked_by_id is the entry's creator; user_id is the employee).
    ensure_can_delete(_user, SimpleNamespace(created_by_id=row.marked_by_id), "hr", "attendance", what="attendance entry")
    target = db.get(User, row.user_id)
    _leave_row_guard(row, target.name if target else "This employee", row.attendance_date)
    period_lock.assert_open(db, row.user_id, row.attendance_date)  # payroll period lock
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.put("/register/bulk")
async def bulk_mark(payload: HrAttendanceBulkPayload, db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    if payload.status == "on_leave":
        raise HTTPException(status_code=400, detail="Leave days come from approved leave requests so balances stay right. Pick another status for bulk marking.")
    if payload.attendance_date > today_ist() and payload.status not in ("on_duty", "work_from_home", "absent", "holiday", "weekly_off"):
        raise HTTPException(status_code=400, detail=f"{fmt_date(payload.attendance_date)} is in the future, so employees can't be marked {STATUS_LABELS[payload.status]} yet.")
    cache = CalendarCache(db)
    users = users_by_id(db, payload.user_ids)
    profiles = profiles_by_user(db, payload.user_ids)
    existing = rows_for(db, list(users.keys()), payload.attendance_date, payload.attendance_date)
    scope = hr_approvals.employee_scope_filter(db, user)
    in_scope = None if scope is None else {r[0] for r in db.query(User.id).filter(scope, User.id.in_(payload.user_ids)).all()}
    updated = created = 0
    skipped: list[dict] = []
    for uid in payload.user_ids:
        u = users.get(uid)
        if not u:
            skipped.append({"user_id": uid, "user_name": None, "reason": "Employee not found."})
            continue
        if in_scope is not None and uid not in in_scope:
            skipped.append({"user_id": uid, "user_name": u.name, "reason": "Outside your HR data access — ask an admin to widen it in Organization › Role & Permissions."})
            continue
        if uid == user.id:
            skipped.append({"user_id": uid, "user_name": u.name, "reason": "You can't mark your own attendance. Ask another HR user to do it."})
            continue
        row = existing.get((uid, payload.attendance_date))
        if row is not None and row.source == "leave":
            skipped.append({"user_id": uid, "user_name": u.name, "reason": f"On approved leave ({row.remarks}). Cancel the leave to change this day."})
            continue
        if row is not None and not payload.overwrite_existing:
            skipped.append({"user_id": uid, "user_name": u.name, "reason": f"Already marked {STATUS_LABELS.get(row.status, row.status)}."})
            continue
        if period_lock.is_locked(db, uid, payload.attendance_date):
            skipped.append({"user_id": uid, "user_name": u.name, "reason": "This month is locked for payroll for their plant. Ask HR to unlock the period first."})
            continue
        ctx = cache.context(u, profiles.get(uid), load_profile=False)
        _, was_created = upsert_attendance(
            db, user_id=uid, attendance_date=payload.attendance_date, status=payload.status, source="manual",
            actor_id=user.id, remarks=payload.remarks if payload.remarks is not None else None,
            shift_id=ctx.shift.id if ctx.shift else None, keep_times=True,
        )
        created += int(was_created)
        updated += int(not was_created)
    db.commit()
    return {"created": created, "updated": updated, "skipped": skipped}


# ─────────────────────────────── Import ───────────────────────────────
@router.get("/import/template")
async def import_template(_user: User = Depends(require_hr_import)):
    return Response(
        content=IMPORT_TEMPLATE, media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="attendance_import_template.csv"'},
    )


@router.post("/import")
async def import_attendance(
    file: UploadFile = File(...),
    dry_run: bool = Query(False),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr_import),
):
    name = (file.filename or "").lower()
    if not name.endswith(".csv"):
        raise HTTPException(status_code=400, detail=f"'{file.filename}' isn't a CSV file. Save the sheet as CSV (Comma delimited) and upload that — download the template to see the columns.")
    content = await read_import_upload(file, limit=5 * 1024 * 1024)  # refused while reading; split by month if it trips
    headers, rows = read_csv(content)
    missing = [h for h in ("date", "status") if h not in headers]
    if missing or not ({"email", "employee_code"} & set(headers)):
        raise HTTPException(
            status_code=400,
            detail=(
                f"The CSV header row is {', '.join(headers) or '(empty)'}; it must include 'date', 'status' and either 'email' "
                "or 'employee_code' (plus optional check_in, check_out, remarks). Download the template and copy your data into it."
            ),
        )
    if len(rows) > 20000:
        raise HTTPException(status_code=400, detail=f"The CSV has {len(rows)} rows; the limit is 20,000 per import. Split it into smaller files.")

    by_email = {u.email.lower(): u for u in db.query(User).all() if u.email}
    by_code = {}
    for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.employee_code.isnot(None), HrEmployeeProfile.user_id.isnot(None)).all():
        by_code[p.employee_code.strip().lower()] = p.user_id
    cache = CalendarCache(db)
    ctx_cache: dict[int, EmployeeContext] = {}
    today = today_ist()
    errors: list[dict] = []
    created = updated = 0
    seen: set[tuple[int, date]] = set()
    # HR data access (Organization › Role & Permissions): an import may only
    # touch employees the importer could mark one by one.
    scope = hr_approvals.employee_scope_filter(db, user)
    in_scope = None if scope is None else {r[0] for r in db.query(User.id).filter(scope).all()}

    for idx, r in enumerate(rows, start=2):  # row 1 is the header
        ident = r.get("email") or r.get("employee_code") or ""
        def err(msg: str):
            errors.append({"row": idx, "identifier": ident, "message": msg})
        target: User | None = None
        if r.get("email"):
            target = by_email.get(r["email"].lower())
            if not target:
                err(f"No portal user has the email '{r['email']}'. Check the spelling or use the employee code.")
                continue
        elif r.get("employee_code"):
            uid = by_code.get(r["employee_code"].lower())
            target = db.get(User, uid) if uid else None
            if not target:
                err(f"No employee has the code '{r['employee_code']}'. Check it against HR → Employees.")
                continue
        else:
            err("Both email and employee_code are empty. Fill one of them.")
            continue
        if target.id == user.id:
            err("This row is your own attendance, which you can't import yourself. Remove it and ask another HR user to import it.")
            continue
        if in_scope is not None and target.id not in in_scope:
            err(f"{target.name} is outside your HR data access, so you can't import their attendance. Remove the row, or ask an admin to widen your data access in Organization › Role & Permissions.")
            continue
        d = parse_date_cell(r.get("date", ""))
        if not d:
            err(f"Date '{r.get('date', '')}' isn't a valid date. Use YYYY-MM-DD or DD-MM-YYYY.")
            continue
        if d > today:
            err(f"{fmt_date(d)} is in the future. Only past or today's attendance can be imported.")
            continue
        status = STATUS_ALIASES.get((r.get("status") or "").strip().lower())
        if not status:
            err(f"Status '{r.get('status', '')}' isn't recognised. Use present, absent, half_day, on_duty, work_from_home, holiday or weekly_off (or P, A, HD, OD, WFH, H, WO).")
            continue
        if status == "on_leave":
            err("'On leave' can't be imported — leave days come from approved leave requests so balances stay right. Apply the leave instead.")
            continue
        ci_t = parse_time_cell(r.get("check_in", ""))
        co_t = parse_time_cell(r.get("check_out", ""))
        if ci_t == "invalid" or co_t == "invalid":
            err(f"Check-in/out time '{r.get('check_in', '')}' / '{r.get('check_out', '')}' isn't valid. Use 24-hour HH:MM, e.g. 09:05.")
            continue
        key = (target.id, d)
        if key in seen:
            err(f"{target.name} on {fmt_date(d)} appears more than once in this file. Keep one row per employee per day.")
            continue
        seen.add(key)
        ctx = ctx_cache.get(target.id) or cache.context(target)
        ctx_cache[target.id] = ctx
        try:
            ci, co = resolve_check_times(d, ci_t, co_t, ctx.shift)
        except HTTPException as exc:
            err(str(exc.detail))
            continue
        existing = db.query(HrAttendance).filter(HrAttendance.user_id == target.id, HrAttendance.attendance_date == d).first()
        if existing is not None and existing.source == "leave":
            err(f"{target.name} is on approved leave on {fmt_date(d)} ({existing.remarks}). Cancel the leave to change this day.")
            continue
        if period_lock.is_locked(db, target.id, d):
            err(f"{fmt_date(d)} is in a month locked for payroll for {target.name}'s plant. Ask HR to unlock the period, or remove the row.")
            continue
        if dry_run:
            created += int(existing is None)
            updated += int(existing is not None)
            continue
        _, was_created = upsert_attendance(
            db, user_id=target.id, attendance_date=d, status=status, source="import", actor_id=user.id,
            check_in=ci, check_out=co, remarks=r.get("remarks") or "", shift_id=ctx.shift.id if ctx.shift else None,
        )
        created += int(was_created)
        updated += int(not was_created)

    if not dry_run:
        record_audit(
            db, entity_type="hr_attendance", entity_id=None, action="imported", module_key="hr",
            summary=f"Imported attendance from {file.filename}: {created} created, {updated} updated, {len(errors)} rows with errors",
            new_value={"file": file.filename, "created": created, "updated": updated, "errors": len(errors)}, user_id=user.id,
        )
        db.commit()
    return {"dry_run": dry_run, "total_rows": len(rows), "created": created, "updated": updated, "errors": errors}


# ─────────────────────────────── Summary ───────────────────────────────
def _summary(db: Session, year: int, month: int, branch_id: int | None, department_id: int | None, search: str | None,
             viewer: User | None = None) -> dict:
    start, end = month_bounds(year, month)
    cache = CalendarCache(db)
    branches = _branch_map(db)
    emps = _employees(db, cache, branch_id, department_id, search, viewer=viewer)
    rows = rows_for(db, [c.user.id for c in emps], start, end)
    cache.prefetch_pending_leave([c.user.id for c in emps])
    items = []
    for ctx in emps:
        days = month_days(cache, ctx, start, end, rows)
        items.append({**_employee_brief(ctx, branches), **summarize(days)})
    return {"year": year, "month": month, "from_date": start, "to_date": end, "items": items}


@router.get("/summary")
async def monthly_summary(
    year: int | None = Query(None),
    month: int | None = Query(None),
    branch_id: int | None = Query(None),
    department_id: int | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr),
):
    t = today_ist()
    return _summary(db, year or t.year, month or t.month, branch_id, department_id, search, viewer=_user)


@router.get("/summary/export")
async def export_summary(
    year: int | None = Query(None),
    month: int | None = Query(None),
    branch_id: int | None = Query(None),
    department_id: int | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr_export),
):
    t = today_ist()
    data = _summary(db, year or t.year, month or t.month, branch_id, department_id, search, viewer=_user)
    buf = io.StringIO()
    w = csv.writer(buf)
    cols = ["present", "absent", "half_day", "on_leave", "on_duty", "work_from_home", "holiday", "weekly_off", "unmarked", "late_days", "present_equivalent"]
    w.writerow(["Employee", "Email", "Employee code", "Department", "Plant", *[STATUS_LABELS.get(c, c.replace("_", " ").title()) for c in cols]])
    for it in data["items"]:
        w.writerow(safe_row([it["user_name"], it["user_email"], it["employee_code"] or "", it["department_name"] or "", it["branch_name"] or "", *[it[c] for c in cols]]))
    fname = f"attendance_summary_{data['year']}_{data['month']:02d}.csv"
    return Response(content=buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{fname}"'})


# ─────────────────────────────── Regularizations ───────────────────────────────
def _reg_can_decide(db: Session, viewer: User, r: HrAttendanceRegularization, areqs: dict) -> bool:
    """Engine-routed: whoever the engine lets act now. Pre-engine requests:
    the legacy access.can_decide."""
    if r.status != "pending":
        return False
    if r.id in areqs:
        return hr_approvals.can_decide_engine(db, viewer, areqs[r.id])
    return can_decide(viewer, r.approver_id, r.user_id)


def _reg_responses(db: Session, rows: list[HrAttendanceRegularization], viewer: User) -> list[HrAttendanceRegularizationResponse]:
    users = users_by_id(db, [r.user_id for r in rows] + [r.approver_id for r in rows] + [r.decided_by_id for r in rows])
    areqs = hr_approvals.latest_by_entity(db, REG_ENTITY, [r.id for r in rows])
    profiles = profiles_by_user(db, [r.user_id for r in rows])
    depts = department_names(db)
    current: dict[tuple[int, date], str] = {}
    if rows:
        for a in db.query(HrAttendance).filter(
            HrAttendance.user_id.in_({r.user_id for r in rows}),
            HrAttendance.attendance_date.in_({r.attendance_date for r in rows}),
        ).all():
            current[(a.user_id, a.attendance_date)] = a.status
    out = []
    for r in rows:
        u, p = users.get(r.user_id), profiles.get(r.user_id)
        a, d = users.get(r.approver_id or 0), users.get(r.decided_by_id or 0)
        out.append(HrAttendanceRegularizationResponse.model_validate(r).model_copy(update={
            "check_in_time": fmt_time(r.check_in), "check_out_time": fmt_time(r.check_out),
            "user_name": u.name if u else None, "user_email": u.email if u else None,
            "employee_code": p.employee_code if p else None, "department_name": user_department_name(u, p, depts),
            "approver_name": a.name if a else None, "decided_by_name": d.name if d else None,
            "current_status": current.get((r.user_id, r.attendance_date)),
            "can_decide": _reg_can_decide(db, viewer, r, areqs),
            "approval_request_id": areqs[r.id].id if r.id in areqs else None,
            "can_cancel": r.status == "pending" and (
                can_hr(viewer, "me", "edit") if viewer.id == r.user_id else can_hr(viewer, "attendance", "edit")
            ),
        }))
    return out


def _load_reg(db: Session, reg_id: int, lock: bool = False) -> HrAttendanceRegularization:
    """`lock=True` for approve/reject/cancel (SELECT ... FOR UPDATE) so two
    concurrent decisions on one request are serialised."""
    if lock:
        reg = (
            db.query(HrAttendanceRegularization).filter(HrAttendanceRegularization.id == reg_id)
            .with_for_update().populate_existing().first()
        )
    else:
        reg = db.get(HrAttendanceRegularization, reg_id)
    if not reg:
        raise HTTPException(status_code=404, detail=f"Regularization request #{reg_id} doesn't exist. Refresh the list — it may have been removed.")
    return reg


@router.post("/regularizations", response_model=HrAttendanceRegularizationResponse)
async def request_regularization(payload: HrAttendanceRegularizationCreate, db: Session = Depends(get_db), user: User = Depends(require_me_create),
                                 background_tasks: BackgroundTasks = None):
    today = today_ist()
    d = payload.attendance_date
    if d > today:
        raise HTTPException(status_code=400, detail=f"{fmt_date(d)} is in the future. Regularization corrects a past day — for planned days out use a leave or travel request.")
    if (today - d).days > REGULARIZATION_WINDOW_DAYS:
        raise HTTPException(
            status_code=400,
            detail=f"{fmt_date(d)} is more than {REGULARIZATION_WINDOW_DAYS} days ago, which is outside the regularization window. Ask HR to correct it directly.",
        )
    if payload.requested_status in ("present", "half_day") and not payload.check_in:
        raise HTTPException(status_code=400, detail="Enter the time you actually checked in so your approver can verify it.")
    existing = db.query(HrAttendance).filter(HrAttendance.user_id == user.id, HrAttendance.attendance_date == d).first()
    if existing is not None and existing.source == "leave" and existing.status == "on_leave":
        raise HTTPException(
            status_code=400,
            detail=f"You're on approved leave on {fmt_date(d)} ({existing.remarks}). If you actually worked that day, cancel the leave (if not started) or ask HR.",
        )
    if existing is not None and existing.source == "leave" and payload.requested_status != "half_day":
        # Half-day leave: the day must stay a half day, or the 0.5 day already
        # deducted from the balance no longer matches the register.
        raise HTTPException(
            status_code=400,
            detail=(
                f"You have an approved half-day leave on {fmt_date(d)} ({existing.remarks}), so that day can only be "
                "regularized as 'Half day'. If you didn't take the leave, ask HR to correct the leave and your balance."
            ),
        )
    dup = db.query(HrAttendanceRegularization).filter(
        HrAttendanceRegularization.user_id == user.id,
        HrAttendanceRegularization.attendance_date == d,
        HrAttendanceRegularization.status == "pending",
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail=f"You already have a pending request {dup.request_no} for {fmt_date(d)}. Cancel it first if you want to change the details.")
    cache = CalendarCache(db)
    ctx = cache.context(user)
    ci, co = resolve_check_times(d, payload.check_in, payload.check_out, ctx.shift)
    reg = HrAttendanceRegularization(
        request_no=next_sequential_id(db, prefix=f"AR-{today.year}-", column=HrAttendanceRegularization.request_no),
        user_id=user.id, attendance_date=d, requested_status=payload.requested_status,
        check_in=ci, check_out=co, reason=payload.reason.strip(), status="pending",
        approver_id=user.reporting_manager_id,
    )
    db.add(reg)
    db.flush()
    # Route through Organization › Approval Workflows (default: reporting
    # manager + HR approvers). The engine notifies the approvers and refuses
    # with the exact reason when nobody can approve.
    appr = hr_approvals.submit(
        db, hr_approvals.REGULARIZATION_KEY, entity_id=reg.id, requester=user,
        title=f"Attendance correction — {user.name}, {fmt_date(d)} as {STATUS_LABELS[payload.requested_status]}",
        reference=reg.request_no, context={"requested_status": payload.requested_status},
    )
    from app.modules.hr.services import role_events
    role_events.fire(
        db, background_tasks, "regularization_submitted", title=f"Attendance correction waiting — {reg.request_no}",
        message=(f"{user.name} asks to mark {fmt_date(d)} as {STATUS_LABELS[payload.requested_status]}. "
                 f"Reason: {reg.reason}. Approve or reject it under HR › Approvals."),
        entity_type=REG_ENTITY, entity_id=reg.id, actor=user, can_open=role_events.employee_opener(db, user),
        skip=role_events.approver_ids(appr),
    )
    db.commit()
    db.refresh(reg)
    return _reg_responses(db, [reg], user)[0]


@router.get("/regularizations/me", response_model=list[HrAttendanceRegularizationResponse])
async def my_regularizations(db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    rows = (
        db.query(HrAttendanceRegularization)
        .filter(HrAttendanceRegularization.user_id == user.id)
        .order_by(HrAttendanceRegularization.attendance_date.desc(), HrAttendanceRegularization.id.desc())
        .limit(200).all()
    )
    return _reg_responses(db, rows, user)


@router.get("/regularizations/pending-for-me", response_model=list[HrAttendanceRegularizationResponse])
async def regularizations_pending_for_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(HrAttendanceRegularization).filter(
        HrAttendanceRegularization.status == "pending", HrAttendanceRegularization.user_id != user.id,
    )
    # Engine-routed: the engine's inbox. Pre-engine: the captured approver,
    # plus HR for requests with no approver.
    if is_hr_for(user, "approvals"):
        legacy = or_(HrAttendanceRegularization.approver_id == user.id, HrAttendanceRegularization.approver_id.is_(None))
    else:
        legacy = HrAttendanceRegularization.approver_id == user.id
    legacy = and_(legacy, HrAttendanceRegularization.id.notin_(hr_approvals.engine_tracked_ids(REG_ENTITY)))
    engine_ids = hr_approvals.inbox_ids(db, user, REG_ENTITY)
    q = q.filter(or_(legacy, HrAttendanceRegularization.id.in_(engine_ids)) if engine_ids else legacy)
    return _reg_responses(db, q.order_by(HrAttendanceRegularization.attendance_date.asc()).all(), user)


@router.get("/regularizations", response_model=list[HrAttendanceRegularizationResponse])
async def list_regularizations(
    status: str | None = Query(None),
    user_id: int | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    q = apply_scope(db.query(HrAttendanceRegularization), user, HrAttendanceRegularization)
    if status:
        if status not in REGULARIZATION_STATUSES:
            raise HTTPException(status_code=400, detail=f"Unknown status '{status}'. Use one of: {', '.join(REGULARIZATION_STATUSES)}.")
        q = q.filter(HrAttendanceRegularization.status == status)
    if user_id:
        q = q.filter(HrAttendanceRegularization.user_id == user_id)
    if date_from:
        q = q.filter(HrAttendanceRegularization.attendance_date >= date_from)
    if date_to:
        q = q.filter(HrAttendanceRegularization.attendance_date <= date_to)
    rows = q.order_by(HrAttendanceRegularization.attendance_date.desc(), HrAttendanceRegularization.id.desc()).limit(1000).all()
    return _reg_responses(db, rows, user)


def _reg_pending_or_400(reg: HrAttendanceRegularization, verb: str) -> None:
    if reg.status != "pending":
        raise HTTPException(status_code=400, detail=f"{reg.request_no} is already {reg.status}, so it can't be {verb}. Refresh the page to see its latest status.")


def _approve_reg(db: Session, reg: HrAttendanceRegularization, user: User, remarks: str | None, notify: bool = True) -> None:
    _reg_pending_or_400(reg, "approved")
    requester = db.get(User, reg.user_id)
    existing = db.query(HrAttendance).filter(HrAttendance.user_id == reg.user_id, HrAttendance.attendance_date == reg.attendance_date).first()
    if existing is not None and existing.source == "leave" and existing.status == "on_leave":
        raise HTTPException(
            status_code=409,
            detail=f"{requester.name} is on approved leave on {fmt_date(reg.attendance_date)} ({existing.remarks}). Reject this request, or cancel that leave first.",
        )
    if existing is not None and existing.source == "leave" and reg.requested_status != "half_day":
        raise HTTPException(
            status_code=409,
            detail=(
                f"{requester.name} has an approved half-day leave on {fmt_date(reg.attendance_date)} ({existing.remarks}); "
                f"approving this would mark the day {STATUS_LABELS.get(reg.requested_status)} while the half day stays "
                "deducted from their balance. Reject it, or ask HR to correct the leave first."
            ),
        )
    cache = CalendarCache(db)
    ctx = cache.context(requester)
    upsert_attendance(
        db, user_id=reg.user_id, attendance_date=reg.attendance_date, status=reg.requested_status, source="regularization",
        actor_id=user.id, check_in=reg.check_in, check_out=reg.check_out, remarks=f"Regularized {reg.request_no}: {reg.reason or ''}".strip(),
        shift_id=ctx.shift.id if ctx.shift else None,
    )
    reg.status = "approved"
    reg.decided_by_id = user.id
    reg.decided_at = datetime.now(timezone.utc)
    reg.decision_remarks = (remarks or "").strip() or None
    record_audit(
        db, entity_type=REG_ENTITY, entity_id=reg.id, action="approved", module_key="hr",
        summary=f"Approved {reg.request_no} for {requester.name} ({fmt_date(reg.attendance_date)} → {STATUS_LABELS.get(reg.requested_status)})",
        user_id=user.id,
    )
    if notify:
        notify_user(
            db, reg.user_id, "Attendance correction approved",
            f"{user.name} approved {reg.request_no}: {fmt_date(reg.attendance_date)} is now {STATUS_LABELS.get(reg.requested_status)}."
            + (f" Remarks: {reg.decision_remarks}" if reg.decision_remarks else ""),
            NOTIFY_TYPE, REG_ENTITY, reg.id,
        )


def _reject_reg(db: Session, reg: HrAttendanceRegularization, user: User, remarks: str, notify: bool = True, returned: bool = False) -> None:
    _reg_pending_or_400(reg, "rejected")
    reg.status = "rejected"
    reg.decided_by_id = user.id
    reg.decided_at = datetime.now(timezone.utc)
    # No draft to edit: "returned for changes" ends it like a rejection; the employee raises a new request.
    reg.decision_remarks = f"Returned for changes: {remarks}" if returned else remarks
    record_audit(db, entity_type=REG_ENTITY, entity_id=reg.id, action="rejected", module_key="hr", summary=f"{'Returned' if returned else 'Rejected'} {reg.request_no}: {remarks}", user_id=user.id)
    if notify:
        notify_user(db, reg.user_id, "Attendance correction rejected", f"{user.name} rejected {reg.request_no} for {fmt_date(reg.attendance_date)}. Reason: {remarks}", NOTIFY_TYPE, REG_ENTITY, reg.id)


def _on_reg_decided(db: Session, areq, outcome: str, actor: User) -> None:
    """Approval engine callback (hr.attendance_regularisation). The engine has
    already notified the employee, so no second notification here."""
    reg = _load_reg(db, areq.entity_id, lock=True)
    comment = hr_approvals.decision_comment(areq, actor)
    if outcome == "approved":
        _approve_reg(db, reg, actor, comment, notify=False)
    elif outcome in ("rejected", "returned"):
        _reject_reg(db, reg, actor, comment or "", notify=False, returned=outcome == "returned")
    elif outcome == "cancelled" and reg.status == "pending":
        reg.status = "cancelled"


hr_approvals.register_hr_type(
    hr_approvals.REGULARIZATION_KEY, "attendance", "Attendance regularization", REG_ENTITY, "/dashboard/hr/approvals",
    _on_reg_decided,
    description="An employee's correction of a past day's attendance (My HR › Attendance). Approving updates the register.",
    context_fields={"requested_status": {"label": "Requested status", "type": "choice", "choices": list(STATUS_LABELS),
                                         "choice_labels": dict(STATUS_LABELS)}},
)


@router.post("/regularizations/{reg_id}/approve", response_model=HrAttendanceRegularizationResponse)
async def approve_regularization(
    reg_id: int,
    payload: HrAttendanceRegularizationDecisionPayload | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    reg = _load_reg(db, reg_id, lock=True)
    remarks = ((payload.remarks or "").strip() or None) if payload else None
    # Engine-routed: the engine checks who may act and calls _on_reg_decided.
    if not hr_approvals.decide(db, REG_ENTITY, reg.id, user, True, remarks, what="attendance regularization", record_pending=reg.status == "pending"):
        # Pre-engine request: routed approver passes on routing alone; anyone
        # else needs hr:approvals:approve (Attendance has no approve action).
        ensure_can_decide(user, reg.approver_id, reg.user_id, "attendance regularization", "approve")
        hr_approvals.ensure_scope_unless_party(db, user, reg, reg.user_id, reg.approver_id)  # HR deciders: data access
        _approve_reg(db, reg, user, remarks)
    db.commit()
    db.refresh(reg)
    return _reg_responses(db, [reg], user)[0]


@router.post("/regularizations/{reg_id}/reject", response_model=HrAttendanceRegularizationResponse)
async def reject_regularization(
    reg_id: int,
    payload: HrAttendanceRegularizationDecisionPayload,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    reg = _load_reg(db, reg_id, lock=True)
    remarks = (payload.remarks or "").strip()
    if not remarks:
        raise HTTPException(status_code=400, detail="Give a reason for rejecting so the employee knows what to fix. Add remarks and try again.")
    if not hr_approvals.decide(db, REG_ENTITY, reg.id, user, False, remarks, what="attendance regularization", record_pending=reg.status == "pending"):
        ensure_can_decide(user, reg.approver_id, reg.user_id, "attendance regularization", "reject")
        hr_approvals.ensure_scope_unless_party(db, user, reg, reg.user_id, reg.approver_id)  # HR deciders: data access
        _reject_reg(db, reg, user, remarks)
    db.commit()
    db.refresh(reg)
    return _reg_responses(db, [reg], user)[0]


@router.post("/regularizations/{reg_id}/cancel", response_model=HrAttendanceRegularizationResponse)
async def cancel_regularization(reg_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    reg = _load_reg(db, reg_id, lock=True)
    if user.id != reg.user_id and not is_hr_for(user, "attendance"):
        raise HTTPException(status_code=403, detail="Only the employee who raised this request (or HR with access to HR & Administration › Attendance) can cancel it.")
    # Withdrawing your own = hr:me:edit; HR cancelling someone else's = hr:attendance:edit.
    ensure_self_or_hr(user, reg.user_id, "edit", "attendance", "edit")
    hr_approvals.ensure_scope_unless_party(db, user, reg, reg.user_id)
    _reg_pending_or_400(reg, "cancelled")
    # Close the live approval so it leaves every approver's inbox.
    hr_approvals.withdraw(db, REG_ENTITY, reg.id, user)
    reg.status = "cancelled"
    db.commit()
    db.refresh(reg)
    return _reg_responses(db, [reg], user)[0]
