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
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.reporting.xlsx import safe_row
from app.core.audit import record_audit
from app.modules.hr.services import approvals as hr_approvals
from app.core.sequential_id import next_sequential_id
from app.core.import_limits import read_import_upload
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department
from app.modules.hr.models.attendance import HrAttendance, HrAttendanceRegularization, REGULARIZATION_STATUSES
from app.modules.hr.models.biometric import HrBiometricCode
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
    is_month_grid,
    month_grid_template,
    parse_month_grid,
    STATUS_ALIASES,
    STATUS_LABELS,
    SUMMARY_KEYS,
    day_view,
    fmt_time,
    late_minutes,
    my_record,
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
from app.core.permission_registry import is_admin_user
from app.modules.hr.services.calendar import (
    OWN_RECORD_MSG, CalendarCache, EmployeeContext, active_employees, is_own_record, login_active, now_ist, person_name,
    profile_of_user, today_ist,
)
from app.modules.hr.services.leave import fmt_date
from app.modules.hr.services import period_lock
from app.modules.hr.services.exit_stop import attendance_stopped, ensure_attendance_open, stopped_reason
from app.modules.hr.services import geo_punch
from app.modules.hr.services.lookup import department_names, user_department_name, users_by_id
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
        "late_minutes": late_minutes(row.check_in, shift, cache.att_rules.late_grace_for(shift) if cache else None),
    })


def _employees(db: Session, cache: CalendarCache, branch_id: int | None, department_id: int | None, search: str | None,
               user_id: int | None = None, viewer: User | None = None, profile_id: int | None = None) -> list[EmployeeContext]:
    """Every non-exited HR record (with or without a login). `viewer`: keep only records inside the viewer's
    HR data access. `profile_id` / `user_id` narrow to one person."""
    term = (search or "").strip().lower()
    allowed: set[int] | None = None
    scope = hr_approvals.record_scope_filter(db, viewer) if viewer is not None else None
    if scope is not None:
        allowed = {r[0] for r in db.query(HrEmployeeProfile.id).filter(scope).all()}
    out = []
    for user, profile in active_employees(db):
        if profile_id and profile.id != profile_id:
            continue
        if user_id and (user is None or user.id != user_id):
            continue
        if allowed is not None and profile.id not in allowed:
            continue
        ctx = cache.context(user, profile, load_profile=False)
        if branch_id and ctx.branch_id != branch_id:
            continue
        if department_id and ctx.department_id != department_id:
            continue
        if term and term not in ctx.name.lower() and term not in (ctx.email or "").lower() and term not in (ctx.employee_code or "").lower():
            continue
        out.append(ctx)
    return out


def _employee_brief(ctx: EmployeeContext, branches: dict[int, str]) -> dict:
    """One employee row: the HR record is the person (`profile_id`); `user_id` is the attached account or None."""
    return {
        "profile_id": ctx.pid, "user_id": ctx.user_id, "has_login": ctx.user is not None,
        "login_active": login_active(ctx.user),
        "user_name": ctx.name, "employee_name": ctx.name, "user_email": ctx.email,
        "employee_code": ctx.employee_code, "department_name": ctx.department_name,
        "branch_id": ctx.branch_id, "branch_name": branches.get(ctx.branch_id or 0),
        "shift_name": ctx.shift.name if ctx.shift else None,
    }


def _branch_map(db: Session) -> dict[int, str]:
    return {b.id: b.name for b in db.query(Branch.id, Branch.name).all()}


def _resolve_record(db: Session, profile_id: int | None, user_id: int | None = None) -> HrEmployeeProfile:
    """The HR record an HR screen means: `profile_id`, or (installed apps) the record attached to `user_id`."""
    if profile_id:
        prof = db.get(HrEmployeeProfile, profile_id)
        if prof is None:
            raise HTTPException(status_code=404, detail=f"Employee record #{profile_id} doesn't exist. Pick the employee again from the list.")
        return prof
    if user_id:
        prof = profile_of_user(db, user_id)
        if prof is None:
            raise HTTPException(
                status_code=404,
                detail=(f"Account #{user_id} has no HR employee record, so it has no attendance. Ask HR to attach the account to "
                        "the employee record (Organization > Users > the name > Link HR employee)."),
            )
        return prof
    raise HTTPException(status_code=400, detail="Say which employee: send profile_id (the HR employee record). Pick the employee from the list and try again.")


def _account(db: Session, profile: HrEmployeeProfile) -> User | None:
    return db.get(User, profile.user_id) if profile.user_id else None


def _manager_user_id(db: Session, profile: HrEmployeeProfile, account: User | None) -> int | None:
    """Portal account of the record's supervisor: the account's reporting manager when it has a login, else the
    record's own reporting manager, else the account of the record it reports to."""
    if account is not None and account.reporting_manager_id:
        return account.reporting_manager_id
    if profile.reporting_manager_id:
        return profile.reporting_manager_id
    if profile.reporting_profile_id:
        boss = db.get(HrEmployeeProfile, profile.reporting_profile_id)
        return boss.user_id if boss is not None else None
    return None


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
    scope = hr_approvals.record_scope_filter(db, _user)  # HR data access; None = organization-wide
    allowed = None if scope is None else {r[0] for r in db.query(HrEmployeeProfile.id).filter(scope).all()}
    employees = [_employee_brief(cache.context(u, p, load_profile=False), branches) for u, p in active_employees(db)
                 if allowed is None or p.id in allowed]
    return {
        "branches": [{"id": k, "name": v} for k, v in sorted(branches.items(), key=lambda kv: kv[1])],
        "departments": [{"id": d.id, "name": d.name, "branch_id": d.branch_id} for d in db.query(Department).order_by(Department.name).all()],
        "employees": employees,
        "statuses": [{"value": k, "label": v} for k, v in STATUS_LABELS.items() if k != "unmarked"],
    }


# ─────────────────────────────── Self service ───────────────────────────────
def _today_payload(db: Session, user: User) -> dict:
    profile = my_record(db, user)
    cache = CalendarCache(db)
    ctx = cache.context(user, profile)
    today = today_ist()
    row = db.query(HrAttendance).filter(HrAttendance.profile_id == profile.id, HrAttendance.attendance_date == today).first()
    view = day_view(cache, ctx, today, row, today)
    shift = ctx.shift
    on_full_leave = bool(row and row.source == "leave" and row.status == "on_leave")
    # Phone punches of today that still count (verified) or wait for the
    # manager (pending): a pending check-in already uses up today's check-in.
    sites = geo_punch.site_names(db)
    punches = [p for p in geo_punch.day_punches(db, profile.id, today) if (p.status or "verified") != "rejected"]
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


def _today_punches(db: Session, profile: HrEmployeeProfile, today: date) -> list:
    return [p for p in geo_punch.day_punches(db, profile.id, today) if (p.status or "verified") != "rejected"]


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
    my_record(db, user)  # a phone punch is stored on the account's HR record
    geo_punch.validate_fix(payload.latitude, payload.longitude, payload.accuracy_m)
    chk = geo_punch.check_position(db, payload.latitude, payload.longitude)
    return {**chk, "message": None if chk["inside"] else geo_punch.outside_message(chk)}


@router.post("/me/check-in")
async def my_check_in(request: Request, payload: HrAttendanceCheckPayload | None = None, db: Session = Depends(get_db),
                      user: User = Depends(require_me_create)):
    today = today_ist()
    profile = my_record(db, user)
    row = db.query(HrAttendance).filter(HrAttendance.profile_id == profile.id, HrAttendance.attendance_date == today).first()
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
    earlier = [p for p in _today_punches(db, profile, today) if p.direction == "in"]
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
    profile = my_record(db, user)
    row = db.query(HrAttendance).filter(HrAttendance.profile_id == profile.id, HrAttendance.attendance_date == today).first()
    punches = _today_punches(db, profile, today)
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
    profile = my_record(db, user)
    cache = CalendarCache(db)
    ctx = cache.context(user, profile)
    row = db.query(HrAttendance).filter(HrAttendance.profile_id == profile.id, HrAttendance.attendance_date == attendance_date).first()
    view = day_view(cache, ctx, attendance_date, row, today)
    shift = (cache.shift(row.shift_id) if row is not None else None) or cache.shift_on(ctx, attendance_date)
    worked = worked_minutes(row.check_in, row.check_out, TimeRules.load(db), shift, attendance_date) if row and row.check_in and row.check_out else None
    sites = geo_punch.site_names(db)
    regs = (db.query(HrAttendanceRegularization)
            .filter(HrAttendanceRegularization.profile_id == profile.id, HrAttendanceRegularization.attendance_date == attendance_date)
            .order_by(HrAttendanceRegularization.id.desc()).all())
    return {
        "date": attendance_date,
        "day": view.as_dict(),
        "shift": {"id": shift.id, "name": shift.name, "start_time": shift.start_time.strftime("%H:%M"),
                  "end_time": shift.end_time.strftime("%H:%M"), "grace_minutes": shift.grace_minutes} if shift else None,
        "punches": [geo_punch.punch_out(p, sites) for p in geo_punch.day_punches(db, profile.id, attendance_date)],
        "worked_minutes": worked,
        "regularizations": [r.model_dump(mode="json") for r in _reg_responses(db, regs, user)],
        "can_request_correction": attendance_date <= today and (today - attendance_date).days <= REGULARIZATION_WINDOW_DAYS
                                  and not (row is not None and row.source == "leave" and row.status == "on_leave"),
    }


def _month_payload(db: Session, profile: HrEmployeeProfile, year: int, month: int) -> dict:
    """One employee record's month (the record is the person; the account may be missing)."""
    start, end = month_bounds(year, month)
    cache = CalendarCache(db)
    ctx = cache.context(None, profile)
    rows = rows_for(db, [profile.id], start, end)
    cache.prefetch_pending_leave([profile.id])
    days = month_days(cache, ctx, start, end, rows)
    # Overtime per day on the month calendar: computed from check-in / check-out by the
    # time-evaluation rules, plus the day's overtime request (pending / approved / rejected).
    from app.modules.hr.services.time_evaluation import TimeRules, attach_overtime, evaluate_range, evaluation_rows, live_overtime

    evals = evaluate_range(cache, ctx, start, end, evaluation_rows(db, [profile.id], start, end), TimeRules.load(db))
    attach_overtime(evals, live_overtime(db, [profile.id], start, end).get(profile.id, {}))
    ot_by_date = {
        ev.date: {"ot_minutes": ev.ot_minutes, "ot_status": ev.ot_status, "ot_request_no": ev.ot_request_no,
                  "ot_claimed_minutes": ev.ot_claimed_minutes, "ot_approved_minutes": ev.ot_approved_minutes}
        for ev in evals
    }
    out_days = []
    for d in days:
        row = d.as_dict()
        row.update(ot_by_date.get(d.date, {}))
        out_days.append(row)
    return {
        "profile_id": profile.id, "user_id": ctx.user_id, "has_login": ctx.user is not None,
        "login_active": login_active(ctx.user), "user_name": ctx.name, "employee_name": ctx.name, "employee_code": ctx.employee_code,
        "department_name": ctx.department_name, "shift_name": ctx.shift.name if ctx.shift else None,
        "year": year, "month": month, "days": out_days, "counts": summarize(days),
    }


@router.get("/me/month")
async def my_month(year: int | None = Query(None), month: int | None = Query(None), db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    t = today_ist()
    return _month_payload(db, my_record(db, user), year or t.year, month or t.month)


# ─────────────────────────────── HR register ───────────────────────────────
@router.get("/month")
async def employee_month(
    profile_id: int | None = Query(None),
    user_id: int | None = Query(None),
    year: int | None = Query(None),
    month: int | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    profile = _resolve_record(db, profile_id, user_id)
    account = _account(db, profile)
    mine = profile.user_id == user.id
    reports_to_me = _manager_user_id(db, profile, account) == user.id
    # Read-only: also shown on Employees › profile › Attendance and to HR approvers.
    if not mine and not is_hr_for(user, ("attendance", "employees", "approvals")) and not reports_to_me:
        raise HTTPException(status_code=403, detail="You can see attendance only for yourself and your direct reports. Ask HR for anyone else's.")
    if not mine and not reports_to_me:
        hr_approvals.ensure_record_in_scope(db, user, profile)
    t = today_ist()
    return _month_payload(db, profile, year or t.year, month or t.month)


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
    rows = rows_for(db, [c.pid for c in emps], d, d)
    cache.prefetch_pending_leave([c.pid for c in emps])  # "Absent (leave pending)" in one query
    today = today_ist()
    items = []
    for ctx in emps:
        v = day_view(cache, ctx, d, rows.get((ctx.pid, d)), today)
        items.append({**_employee_brief(ctx, branches), **v.as_dict()})
    counts: dict[str, int] = {k: 0 for k in SUMMARY_KEYS}
    for it in items:
        if it["status"] in counts:
            counts[it["status"]] += 1
    return {"date": d, "items": items, "counts": counts, "total": len(items)}


@router.put("/entries", response_model=HrAttendanceResponse)
async def mark_attendance(payload: HrAttendanceCreate, db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    profile = _resolve_record(db, payload.profile_id, payload.user_id)
    if not is_admin_user(user) and is_own_record(user, profile):
        raise HTTPException(status_code=403, detail=OWN_RECORD_MSG)
    hr_approvals.ensure_record_in_scope(db, user, profile)
    who = person_name(profile, _account(db, profile))
    ensure_attendance_open(profile, payload.attendance_date, who)
    if payload.attendance_date > today_ist() and payload.status not in ("on_duty", "work_from_home", "absent"):
        raise HTTPException(
            status_code=400,
            detail=f"{fmt_date(payload.attendance_date)} is in the future. Only On duty, Work from home or Absent can be marked ahead of time; leave goes through a leave request.",
        )
    cache = CalendarCache(db)
    ctx = cache.context(None, profile)
    existing = db.query(HrAttendance).filter(HrAttendance.profile_id == profile.id, HrAttendance.attendance_date == payload.attendance_date).first()
    _leave_row_guard(existing, who, payload.attendance_date)
    if payload.status == "on_leave":
        raise HTTPException(
            status_code=400,
            detail="Leave days are created by approving a leave request so the balance is deducted. Apply leave for the employee (HR → Leave) instead of marking 'On leave' here.",
        )
    ci, co = resolve_check_times(payload.attendance_date, payload.check_in, payload.check_out, ctx.shift)
    row, _ = upsert_attendance(
        db, profile_id=profile.id, user_id=profile.user_id, attendance_date=payload.attendance_date, status=payload.status,
        source="manual", actor_id=user.id, check_in=ci, check_out=co, remarks=payload.remarks or "",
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
    profile = db.get(HrEmployeeProfile, row.profile_id) if row.profile_id else (profile_of_user(db, row.user_id) if row.user_id else None)
    if not is_admin_user(_user) and (row.user_id == _user.id or is_own_record(_user, profile)):
        raise HTTPException(status_code=403, detail=OWN_RECORD_MSG)
    if profile is None:
        raise HTTPException(status_code=409, detail=f"Attendance entry #{entry_id} is not attached to an HR employee record, so it can't be checked against your HR data access. Ask an admin to attach it to the right employee record.")
    hr_approvals.ensure_record_in_scope(db, _user, profile)  # HR data access (Organization › Role & Permissions)
    # Company delete rule: 'delete' on Attendance AND you marked this entry
    # yourself (marked_by_id is the entry's creator; user_id is the employee).
    ensure_can_delete(_user, SimpleNamespace(created_by_id=row.marked_by_id), "hr", "attendance", what="attendance entry")
    _leave_row_guard(row, person_name(profile, _account(db, profile)), row.attendance_date)
    period_lock.assert_open(db, profile.id, row.attendance_date)  # payroll period lock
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
    # Employees are HR records; installed apps may still send account ids (resolved to the attached record).
    pids: list[int] = list(dict.fromkeys(payload.profile_ids or []))
    skipped: list[dict] = []
    for uid in dict.fromkeys(payload.user_ids or []):
        prof = profile_of_user(db, uid)
        if prof is None:
            skipped.append({"profile_id": None, "user_id": uid, "user_name": None, "employee_name": None,
                            "reason": "This account has no HR employee record. Ask HR to attach it under Organization > Users > Link HR employee."})
        elif prof.id not in pids:
            pids.append(prof.id)
    profiles = {p.id: p for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id.in_(pids or [-1])).all()}
    accounts = users_by_id(db, [p.user_id for p in profiles.values()])
    existing = rows_for(db, list(profiles.keys()), payload.attendance_date, payload.attendance_date)
    scope = hr_approvals.record_scope_filter(db, user)
    in_scope = None if scope is None else {r[0] for r in db.query(HrEmployeeProfile.id).filter(scope, HrEmployeeProfile.id.in_(pids or [-1])).all()}
    updated = created = 0
    for pid in pids:
        prof = profiles.get(pid)
        if not prof:
            skipped.append({"profile_id": pid, "user_id": None, "user_name": None, "employee_name": None, "reason": "Employee record not found. Refresh the register and pick again."})
            continue
        acc = accounts.get(prof.user_id) if prof.user_id else None
        name = person_name(prof, acc)
        base = {"profile_id": pid, "user_id": prof.user_id, "user_name": name, "employee_name": name}
        if in_scope is not None and pid not in in_scope:
            skipped.append({**base, "reason": "Outside your HR data access — ask an admin to widen it in Organization › Role & Permissions."})
            continue
        if not is_admin_user(user) and is_own_record(user, prof):
            skipped.append({**base, "reason": OWN_RECORD_MSG})
            continue
        if attendance_stopped(prof, payload.attendance_date):
            skipped.append({**base, "reason": stopped_reason(prof, name)})
            continue
        row = existing.get((pid, payload.attendance_date))
        if row is not None and row.source == "leave":
            skipped.append({**base, "reason": f"On approved leave ({row.remarks}). Cancel the leave to change this day."})
            continue
        if row is not None and not payload.overwrite_existing:
            skipped.append({**base, "reason": f"Already marked {STATUS_LABELS.get(row.status, row.status)}."})
            continue
        if period_lock.is_locked(db, pid, payload.attendance_date):
            skipped.append({**base, "reason": "This month is locked for payroll for their plant. Ask HR to unlock the period first."})
            continue
        ctx = cache.context(acc, prof, load_profile=False)
        _, was_created = upsert_attendance(
            db, profile_id=pid, user_id=prof.user_id, attendance_date=payload.attendance_date, status=payload.status, source="manual",
            actor_id=user.id, remarks=payload.remarks if payload.remarks is not None else None,
            shift_id=ctx.shift.id if ctx.shift else None, keep_times=True,
        )
        created += int(was_created)
        updated += int(not was_created)
    db.commit()
    return {"created": created, "updated": updated, "skipped": skipped}


# ─────────────────────────────── Import ───────────────────────────────
def _import_month(month: str | None) -> tuple[int, int] | None:
    """'YYYY-MM' -> (year, month); None when not given; 400 when malformed."""
    if not month:
        return None
    try:
        y, m = (int(x) for x in month.split("-", 1))
        date(y, m, 1)
        return y, m
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail=f"Month '{month}' isn't valid. Pick the month above the file (it is sent as YYYY-MM).")


@router.get("/import/template")
async def import_template(month: str | None = Query(None, description="YYYY-MM: month grid for this month (default: this month)"),
                          layout: str = Query("month", description="month = one row per employee for the month; day = one row per employee per day"),
                          _user: User = Depends(require_hr_import)):
    if layout == "day":
        content, fname = IMPORT_TEMPLATE, "attendance_import_template.csv"
    else:
        ym = _import_month(month) or (today_ist().year, today_ist().month)
        content, fname = month_grid_template(*ym), f"attendance_{ym[0]:04d}-{ym[1]:02d}.csv"
    return Response(content=content, media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{fname}"'})


@router.post("/import")
async def import_attendance(
    file: UploadFile = File(...),
    dry_run: bool = Query(False),
    month: str | None = Query(None, description="YYYY-MM: the month of a month-grid file"),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr_import),
):
    name = (file.filename or "").lower()
    if not name.endswith(".csv"):
        raise HTTPException(status_code=400, detail=f"'{file.filename}' isn't a CSV file. Save the sheet as CSV (Comma delimited) and upload that — download the template to see the columns.")
    content = await read_import_upload(file, limit=5 * 1024 * 1024)  # refused while reading; split by month if it trips
    errors: list[dict] = []
    if is_month_grid(content):
        # Month grid (owner, 2026-12-11): one row per employee, check_in / check_out under each day.
        ym = _import_month(month)
        if ym is None:
            raise HTTPException(status_code=400, detail="This is a month sheet (days 1, 2, 3 … across). Pick its month above the file, then check it again.")
        rows, errors = parse_month_grid(content, *ym)
        headers = ["employee_code", "date", "status", "check_in", "check_out"]
    else:
        headers, rows = read_csv(content)
    missing = [h for h in ("date", "status") if h not in headers]
    if missing or not ({"email", "employee_code"} & set(headers)):
        raise HTTPException(
            status_code=400,
            detail=(
                f"The CSV header row is {', '.join(headers) or '(empty)'}; it must include 'date', 'status' and either 'employee_code' "
                "(the Employee ID) or 'email' (plus optional check_in, check_out, remarks). Download the template and copy your data into it."
            ),
        )
    if len(rows) > 20000:
        raise HTTPException(status_code=400, detail=f"The CSV has {len(rows)} rows; the limit is 20,000 per import. Split it into smaller files.")

    # The Employee ID identifies the HR record (with or without a portal login); an e-mail is matched to the
    # account's e-mail, else the record's work e-mail.
    profiles = {p.id: p for p in db.query(HrEmployeeProfile).all()}
    accounts = users_by_id(db, [p.user_id for p in profiles.values()])
    by_code = {p.employee_code.strip().lower(): p.id for p in profiles.values() if p.employee_code}
    by_email: dict[str, int] = {p.work_email.strip().lower(): p.id for p in profiles.values() if p.work_email}
    for p in profiles.values():
        acc = accounts.get(p.user_id) if p.user_id else None
        if acc is not None and acc.email:
            by_email[acc.email.strip().lower()] = p.id
    # Attendance ID (User ID on the biometric machine) also identifies the person (owner, 2026-12-11), so a
    # sheet exported from the machine imports as it is. The Employee ID wins when both match; a machine code
    # that belongs to different people on different machines is refused as ambiguous.
    by_att: dict[str, set[int]] = {}
    for pid, code in db.query(HrBiometricCode.profile_id, HrBiometricCode.code).all():
        if code and pid in profiles:
            by_att.setdefault(code.strip().lower(), set()).add(pid)
    for p in profiles.values():
        if p.biometric_code:
            by_att.setdefault(p.biometric_code.strip().lower(), set()).add(p.id)
    cache = CalendarCache(db)
    ctx_cache: dict[int, EmployeeContext] = {}
    today = today_ist()
    created = updated = 0
    seen: set[tuple[int, date]] = set()
    # HR data access (Organization › Role & Permissions): an import may only
    # touch employees the importer could mark one by one.
    scope = hr_approvals.record_scope_filter(db, user)
    in_scope = None if scope is None else {r[0] for r in db.query(HrEmployeeProfile.id).filter(scope).all()}

    for n, r in enumerate(rows, start=2):  # row 1 is the header
        idx = int(r.get("_row") or n)  # month grid: the sheet line the day came from
        ident = r.get("email") or r.get("employee_code") or ""
        if r.get("_row"):
            ident = f"{ident} · day {int(r['date'][-2:])}"
        def err(msg: str):
            errors.append({"row": idx, "identifier": ident, "message": msg})
        target: HrEmployeeProfile | None = None
        if r.get("employee_code"):
            key = r["employee_code"].strip().lower()
            target = profiles.get(by_code.get(key) or 0)
            if not target:
                matches = by_att.get(key) or set()
                if len(matches) > 1:
                    names = ", ".join(sorted(f"{person_name(profiles[i], accounts.get(profiles[i].user_id))} ({profiles[i].employee_code or '-'})" for i in matches))
                    err(f"Attendance ID '{r['employee_code']}' belongs to more than one employee on different machines ({names}). "
                        "Write that person's Employee ID in column A instead.")
                    continue
                target = profiles.get(next(iter(matches))) if matches else None
            if not target:
                err(f"'{r['employee_code']}' is neither an Employee ID nor an Attendance ID (row {idx}). Check it against HR > Employees "
                    "(Employee ID) or HR > Attendance > Biometric punches (User ID on machine), or add the employee first.")
                continue
        elif r.get("email"):
            target = profiles.get(by_email.get(r["email"].lower()) or 0)
            if not target:
                err(f"No HR employee record has the email '{r['email']}' (row {idx}). Check the spelling, or use the Employee ID.")
                continue
        else:
            err("Both employee_code and email are empty. Fill the Employee ID.")
            continue
        tname = person_name(target, accounts.get(target.user_id) if target.user_id else None)
        if not is_admin_user(user) and is_own_record(user, target):
            err(OWN_RECORD_MSG + " Remove the row and ask another HR user to import it.")
            continue
        if in_scope is not None and target.id not in in_scope:
            err(f"{tname} is outside your HR data access, so you can't import their attendance. Remove the row, or ask an admin to widen your data access in Organization › Role & Permissions.")
            continue
        d = parse_date_cell(r.get("date", ""))
        if not d:
            err(f"Date '{r.get('date', '')}' isn't a valid date. Use YYYY-MM-DD or DD-MM-YYYY.")
            continue
        if d > today:
            err(f"{fmt_date(d)} is in the future. Only past or today's attendance can be imported.")
            continue
        if attendance_stopped(target, d):
            err(stopped_reason(target, tname) + " Remove the row.")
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
            err(f"{tname} on {fmt_date(d)} appears more than once in this file. Keep one row per employee per day.")
            continue
        seen.add(key)
        ctx = ctx_cache.get(target.id) or cache.context(None, target)
        ctx_cache[target.id] = ctx
        try:
            ci, co = resolve_check_times(d, ci_t, co_t, ctx.shift)
        except HTTPException as exc:
            err(str(exc.detail))
            continue
        existing = db.query(HrAttendance).filter(HrAttendance.profile_id == target.id, HrAttendance.attendance_date == d).first()
        if existing is not None and existing.source == "leave":
            err(f"{tname} is on approved leave on {fmt_date(d)} ({existing.remarks}). Cancel the leave to change this day.")
            continue
        if period_lock.is_locked(db, target.id, d):
            err(f"{fmt_date(d)} is in a month locked for payroll for {tname}'s plant. Ask HR to unlock the period, or remove the row.")
            continue
        if dry_run:
            created += int(existing is None)
            updated += int(existing is not None)
            continue
        _, was_created = upsert_attendance(
            db, profile_id=target.id, user_id=target.user_id, attendance_date=d, status=status, source="import", actor_id=user.id,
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
    from app.modules.hr.models.overtime import HrOvertime
    from app.modules.hr.services.time_evaluation import TimeRules, attach_overtime, evaluate_range, evaluation_rows, totals

    pids = [c.pid for c in emps]
    rows = rows_for(db, pids, start, end)
    cache.prefetch_pending_leave(pids)
    # Overtime of the month (owner, 2026-12-09): computed from check-in/out by the
    # time-evaluation rules, plus what is approved / waiting in OT requests.
    trules = TimeRules.load(db)
    ev_rows = evaluation_rows(db, pids, start, end)  # from the Monday of the first week (weekly OT limit)
    ot_reqs: dict[int, dict[date, HrOvertime]] = {}
    if pids:
        for r in (db.query(HrOvertime)
                  .filter(HrOvertime.profile_id.in_(pids), HrOvertime.work_date >= start, HrOvertime.work_date <= end,
                          HrOvertime.status.in_(("pending", "approved")))
                  .order_by(HrOvertime.id.asc()).all()):
            ot_reqs.setdefault(r.profile_id, {})[r.work_date] = r
    items = []
    for ctx in emps:
        days = month_days(cache, ctx, start, end, rows)
        evs = evaluate_range(cache, ctx, start, end, ev_rows, trules)
        attach_overtime(evs, ot_reqs.get(ctx.pid, {}))
        t = totals(evs)
        ot = {"ot_minutes": t["ot_minutes"], "ot_approved_minutes": t["ot_approved_minutes"],
              "ot_pending_minutes": t["ot_pending_minutes"]}
        items.append({**_employee_brief(ctx, branches), **summarize(days), **ot})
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
    def hrs(m: int) -> str:
        return f"{m // 60}:{m % 60:02d}"
    w.writerow(["Employee", "Email", "Employee code", "Department", "Plant", *[STATUS_LABELS.get(c, c.replace("_", " ").title()) for c in cols],
                "OT computed (h:mm)", "OT approved (h:mm)", "OT pending (h:mm)"])
    for it in data["items"]:
        w.writerow(safe_row([it["user_name"], it["user_email"] or "", it["employee_code"] or "", it["department_name"] or "", it["branch_name"] or "", *[it[c] for c in cols],
                             hrs(it["ot_minutes"]), hrs(it["ot_approved_minutes"]), hrs(it["ot_pending_minutes"])]))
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
    return can_decide(viewer, r.approver_id, r.user_id or 0)


def _reg_profile_ids(db: Session, rows: list[HrAttendanceRegularization]) -> dict[int, int | None]:
    """regularization id -> HR record id (rows written before the re-key resolve through their account)."""
    by_user = {}
    missing = {r.user_id for r in rows if not r.profile_id and r.user_id}
    if missing:
        by_user = {p.user_id: p.id for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id.in_(missing)).all()}
    return {r.id: r.profile_id or by_user.get(r.user_id or 0) for r in rows}


def _reg_responses(db: Session, rows: list[HrAttendanceRegularization], viewer: User) -> list[HrAttendanceRegularizationResponse]:
    users = users_by_id(db, [r.user_id for r in rows] + [r.approver_id for r in rows] + [r.decided_by_id for r in rows]
                        + [r.entered_by_id for r in rows])
    areqs = hr_approvals.latest_by_entity(db, REG_ENTITY, [r.id for r in rows])
    pid_of = _reg_profile_ids(db, rows)
    wanted = {i for i in pid_of.values() if i}
    profiles = {p.id: p for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id.in_(wanted or {-1})).all()}
    depts = department_names(db)
    current: dict[tuple[int, date], str] = {}
    if rows and wanted:
        for a in db.query(HrAttendance).filter(
            HrAttendance.profile_id.in_(wanted),
            HrAttendance.attendance_date.in_({r.attendance_date for r in rows}),
        ).all():
            current[(a.profile_id, a.attendance_date)] = a.status
    out = []
    for r in rows:
        u = users.get(r.user_id or 0)
        p = profiles.get(pid_of.get(r.id) or 0)
        if u is None and p is not None and p.user_id:
            u = users.get(p.user_id)
        a, d = users.get(r.approver_id or 0), users.get(r.decided_by_id or 0)
        e = users.get(r.entered_by_id or 0)
        name = person_name(p, u) if (p is not None or u is not None) else None
        out.append(HrAttendanceRegularizationResponse.model_validate(r).model_copy(update={
            "profile_id": p.id if p else r.profile_id,
            "check_in_time": fmt_time(r.check_in), "check_out_time": fmt_time(r.check_out),
            "user_name": name, "employee_name": name, "has_login": u is not None, "login_active": login_active(u),
            "user_email": (u.email if u else (p.work_email if p else None)), "entered_by_name": e.name if e else None,
            "employee_code": p.employee_code if p else None, "department_name": user_department_name(u, p, depts),
            "approver_name": a.name if a else None, "decided_by_name": d.name if d else None,
            "current_status": current.get((p.id, r.attendance_date)) if p else None,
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
    profile = my_record(db, user)
    existing = db.query(HrAttendance).filter(HrAttendance.profile_id == profile.id, HrAttendance.attendance_date == d).first()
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
        HrAttendanceRegularization.profile_id == profile.id,
        HrAttendanceRegularization.attendance_date == d,
        HrAttendanceRegularization.status == "pending",
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail=f"You already have a pending request {dup.request_no} for {fmt_date(d)}. Cancel it first if you want to change the details.")
    cache = CalendarCache(db)
    ctx = cache.context(user, profile)
    ci, co = resolve_check_times(d, payload.check_in, payload.check_out, ctx.shift)
    reg = HrAttendanceRegularization(
        request_no=next_sequential_id(db, prefix=f"AR-{today.year}-", column=HrAttendanceRegularization.request_no),
        user_id=user.id, profile_id=profile.id, attendance_date=d, requested_status=payload.requested_status,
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
        .filter(HrAttendanceRegularization.profile_id == my_record(db, user).id)
        .order_by(HrAttendanceRegularization.attendance_date.desc(), HrAttendanceRegularization.id.desc())
        .limit(200).all()
    )
    return _reg_responses(db, rows, user)


@router.get("/regularizations/pending-for-me", response_model=list[HrAttendanceRegularizationResponse])
async def regularizations_pending_for_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(HrAttendanceRegularization).filter(
        HrAttendanceRegularization.status == "pending",
        or_(HrAttendanceRegularization.user_id.is_(None), HrAttendanceRegularization.user_id != user.id),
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
    profile_id: int | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    q = db.query(HrAttendanceRegularization)
    # HR data access by employee record (the signed-in user's own requests and the ones routed to them stay visible).
    scope = hr_approvals.record_scope_filter(db, user)
    if scope is not None:
        q = q.filter(or_(
            HrAttendanceRegularization.profile_id.in_(select(HrEmployeeProfile.id).where(scope)),
            HrAttendanceRegularization.user_id == user.id, HrAttendanceRegularization.approver_id == user.id,
        ))
    if status:
        if status not in REGULARIZATION_STATUSES:
            raise HTTPException(status_code=400, detail=f"Unknown status '{status}'. Use one of: {', '.join(REGULARIZATION_STATUSES)}.")
        q = q.filter(HrAttendanceRegularization.status == status)
    if profile_id:
        q = q.filter(HrAttendanceRegularization.profile_id == profile_id)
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
    profile = db.get(HrEmployeeProfile, _reg_profile_ids(db, [reg])[reg.id] or 0)
    if profile is None:
        raise HTTPException(status_code=409, detail=f"{reg.request_no} is not attached to an HR employee record, so it can't change attendance. Reject it, and ask the employee to raise it again once HR has linked their account to their record.")
    requester = db.get(User, reg.user_id) if reg.user_id else None
    rname = person_name(profile, requester)
    existing = db.query(HrAttendance).filter(HrAttendance.profile_id == profile.id, HrAttendance.attendance_date == reg.attendance_date).first()
    if existing is not None and existing.source == "leave" and existing.status == "on_leave":
        raise HTTPException(
            status_code=409,
            detail=f"{rname} is on approved leave on {fmt_date(reg.attendance_date)} ({existing.remarks}). Reject this request, or cancel that leave first.",
        )
    if existing is not None and existing.source == "leave" and reg.requested_status != "half_day":
        raise HTTPException(
            status_code=409,
            detail=(
                f"{rname} has an approved half-day leave on {fmt_date(reg.attendance_date)} ({existing.remarks}); "
                f"approving this would mark the day {STATUS_LABELS.get(reg.requested_status)} while the half day stays "
                "deducted from their balance. Reject it, or ask HR to correct the leave first."
            ),
        )
    cache = CalendarCache(db)
    ctx = cache.context(requester, profile)
    upsert_attendance(
        db, profile_id=profile.id, user_id=profile.user_id, attendance_date=reg.attendance_date, status=reg.requested_status, source="regularization",
        actor_id=user.id, check_in=reg.check_in, check_out=reg.check_out, remarks=f"Regularized {reg.request_no}: {reg.reason or ''}".strip(),
        shift_id=ctx.shift.id if ctx.shift else None,
    )
    reg.status = "approved"
    reg.decided_by_id = user.id
    reg.decided_at = datetime.now(timezone.utc)
    reg.decision_remarks = (remarks or "").strip() or None
    record_audit(
        db, entity_type=REG_ENTITY, entity_id=reg.id, action="approved", module_key="hr",
        summary=f"Approved {reg.request_no} for {rname} ({fmt_date(reg.attendance_date)} → {STATUS_LABELS.get(reg.requested_status)})",
        user_id=user.id,
    )
    if notify and reg.user_id:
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
    if notify and reg.user_id:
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
