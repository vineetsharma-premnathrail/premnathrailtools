"""HR & Administration — time evaluation (SAP PT60) and overtime approvals.

- GET  /hr/time-evaluation/me                  my month, day by day (My HR)
- GET  /hr/time-evaluation/month               every employee's month totals (HR › Attendance)
- GET  /hr/time-evaluation/record/{profile_id} one employee's month, day by day (HR); works for people
                                               with no portal login (the HR record is the person)
- GET  /hr/time-evaluation/employee/{user_id}  same, by portal account (kept for installed apps)
- GET  /hr/time-evaluation/export              monthly CSV for ADP payroll (HR › Attendance › export)
- /hr/time-evaluation/overtime…                OT claims and approvals (central approval engine,
                                               type "hr.overtime": reporting manager + HR approvers)
- POST /hr/time-evaluation/overtime/for-employee  HR enters overtime for a person who cannot sign in (no account or a
                                               deactivated one): saved approved at once, bounded by the day's computed
                                               overtime; a person who can sign in claims themself

Figures are computed live (services/time_evaluation.py); only OT requests
are stored. The export carries APPROVED OT hours only — the double rate
(Factories Act s.59) is applied by ADP."""
import csv
import io
from collections import defaultdict
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.permission_registry import is_admin_user
from app.core.permissions import ensure_feature_action, require_feature_action
from app.core.sequential_id import next_sequential_id
from app.core.reporting.xlsx import safe_row
from app.db.session import get_db
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.overtime import OVERTIME_STATUSES, HrOvertime
from app.modules.hr.routes.attendance import _branch_map, _employee_brief, _employees
from app.modules.hr.schemas.overtime import (
    HrOvertimeCreate, HrOvertimeDecisionPayload, HrOvertimeForEmployee, HrOvertimeGeneratePayload, HrOvertimeResponse,
)
from app.modules.hr.services import approvals as hr_approvals
from app.modules.hr.services.access import can_hr, ensure_self_or_hr, require_hr_tab, require_me_create, require_me_view
from app.modules.hr.services.attendance import month_bounds, month_days, my_record, summarize
from app.modules.hr.services.calendar import (
    OWN_RECORD_MSG, CalendarCache, EmployeeContext, is_own_record, login_active, person_name, profile_of_user, today_ist,
)
from app.modules.hr.services.leave import fmt_date
from app.modules.hr.services.period_lock import assert_open
from app.modules.hr.services.lookup import department_names, user_department_name, users_by_id
from app.modules.hr.services.time_evaluation import (
    WORKED_STATUSES, TimeRules, attach_overtime, evaluate_range, evaluation_rows, fmt_hours, live_overtime, quarter_bounds, quarter_label,
    supervisor_account_id, totals,
)
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.utils.notifications import notify_user

router = APIRouter(prefix="/hr/time-evaluation", tags=["HR"])

require_hr = require_hr_tab("attendance")
require_hr_edit = require_hr_tab("attendance", "edit")
require_hr_export = require_hr_tab("attendance", "export")
# The HR-team page (Attendance › Time evaluation) = feature hr:attendance.time_evaluation (inherits Attendance › View).
_TIME_EVAL = require_feature_action("hr", "attendance", "time_evaluation", "view")

OT_ENTITY = hr_approvals.OVERTIME_ENTITY
NOTIFY_TYPE = "hr_overtime_entered"  # bell to the supervisor when HR enters overtime for a person with no login
LIVE = ("pending", "approved")


def _rules_out(r: TimeRules) -> dict:
    return {"ot_daily_threshold_minutes": r.daily_ot, "ot_weekly_threshold_minutes": r.weekly_ot,
            "ot_minimum_minutes": r.ot_min, "rest_interval_minutes": r.rest, "standard_day_minutes": r.standard_day,
            "ot_daily_cap_minutes": r.ot_daily_cap, "ot_quarter_cap_minutes": r.ot_quarter_cap,
            "ot_quarter_cap_action": r.ot_cap_action}


def ot_used_in_quarter(db: Session, profile_id: int, d: date, *, with_pending: bool, exclude_id: int | None = None) -> int:
    """Overtime minutes already taken in d's quarter by an HR record: approved, plus
    pending claims when `with_pending` (a new claim must fit beside them)."""
    start, end = quarter_bounds(d)
    q = db.query(HrOvertime).filter(HrOvertime.profile_id == profile_id, HrOvertime.work_date >= start, HrOvertime.work_date <= end,
                                    HrOvertime.status.in_(LIVE if with_pending else ("approved",)))
    if exclude_id is not None:
        q = q.filter(HrOvertime.id != exclude_id)
    return sum((r.approved_minutes or r.claimed_minutes or 0) if r.status == "approved" else (r.claimed_minutes or 0)
               for r in q.all())


def _quarter_check(rules: TimeRules, used: int, minutes: int, d: date, who: str) -> str | None:
    """None when `minutes` fit in the quarter; otherwise the message (raised
    as 400 in block mode, returned as a warning in warn mode)."""
    cap = rules.ot_quarter_cap
    if cap <= 0 or used + minutes <= cap:
        return None
    left = max(0, cap - used)
    msg = (f"{who} {fmt_hours(used)} h of overtime in {quarter_label(d)}; the quarterly limit is {fmt_hours(cap)} h "
           f"(HR settings, Factories Act s.64), so only {fmt_hours(left)} h ({left} minutes) remain"
           f" — {fmt_hours(minutes)} h is too much.")
    if rules.ot_cap_action == "block":
        raise HTTPException(status_code=400, detail=msg + (
            f" Claim or approve at most {left} minutes." if left else
            " No more overtime can be claimed or approved this quarter; HR can change the limit in HR settings."))
    return msg


def _evaluate(db: Session, cache: CalendarCache, ctxs: list[EmployeeContext], start: date, end: date, rules: TimeRules):
    ids = [c.pid for c in ctxs]
    rows = evaluation_rows(db, ids, start, end)
    ot = live_overtime(db, ids, start, end)
    result = []
    for ctx in ctxs:
        days = evaluate_range(cache, ctx, start, end, rows, rules)
        attach_overtime(days, ot.get(ctx.pid, {}))
        result.append((ctx, days, rows))
    return result


def _month(year: int | None, month: int | None) -> tuple[int, int, date, date]:
    t = today_ist()
    y, m = year or t.year, month or t.month
    start, end = month_bounds(y, m)
    return y, m, start, end


def _month_payload(db: Session, ctx: EmployeeContext, cache: CalendarCache, y: int, m: int, start: date, end: date) -> dict:
    rules = TimeRules.load(db)
    (_, days, rows), = _evaluate(db, cache, [ctx], start, end, rules)
    branches = _branch_map(db)
    return {
        "year": y, "month": m, "from_date": start, "to_date": end, "rules": _rules_out(rules),
        "employee": {**_employee_brief(ctx, branches), "login_active": login_active(ctx.user)},
        "days": [d.as_dict() for d in days],
        "totals": {**totals(days), **summarize(month_days(cache, ctx, start, end, rows))},
    }


@router.get("/me")
async def my_time_evaluation(year: int | None = Query(None), month: int | None = Query(None),
                             db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    profile = my_record(db, user)  # 404 with the fix when no HR record is attached to the account
    y, m, start, end = _month(year, month)
    cache = CalendarCache(db)
    return _month_payload(db, cache.context(user, profile), cache, y, m, start, end)


def _record_or_404(db: Session, profile_id: int) -> HrEmployeeProfile:
    prof = db.get(HrEmployeeProfile, profile_id)
    if prof is None:
        raise HTTPException(status_code=404, detail=f"Employee record #{profile_id} doesn't exist. Pick the employee from the list again.")
    return prof


def _record_payload(db: Session, viewer: User, prof: HrEmployeeProfile, year: int | None, month: int | None) -> dict:
    hr_approvals.ensure_record_in_scope(db, viewer, prof)
    y, m, start, end = _month(year, month)
    cache = CalendarCache(db)
    return _month_payload(db, cache.context(None, prof), cache, y, m, start, end)


@router.get("/record/{profile_id}")
async def record_time_evaluation(profile_id: int, year: int | None = Query(None), month: int | None = Query(None),
                                 db: Session = Depends(get_db), user: User = Depends(require_hr), _f: User = Depends(_TIME_EVAL)):
    """One employee's month by HR record — also for people with no portal login."""
    return _record_payload(db, user, _record_or_404(db, profile_id), year, month)


@router.get("/employee/{user_id}")
async def employee_time_evaluation(user_id: int, year: int | None = Query(None), month: int | None = Query(None),
                                   db: Session = Depends(get_db), user: User = Depends(require_hr), _f: User = Depends(_TIME_EVAL)):
    """Kept for installed apps: the account is resolved to its HR record."""
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail=f"Employee (user #{user_id}) doesn't exist. Pick the employee from the list again.")
    prof = profile_of_user(db, user_id)
    if prof is None:
        raise HTTPException(status_code=404, detail=(
            f"{target.name or target.email} has no HR employee record, so there is no time evaluation to show. "
            "Create or link the employee record first (HR > Employees > Add employee, or Organization > Users > the person > Link HR employee)."))
    return _record_payload(db, user, prof, year, month)


def _month_items(db: Session, viewer: User, y: int, m: int, start: date, end: date, branch_id, department_id, search) -> dict:
    cache = CalendarCache(db)
    rules = TimeRules.load(db)
    branches = _branch_map(db)
    ctxs = _employees(db, cache, branch_id, department_id, search, viewer=viewer)
    items = []
    for ctx, days, rows in _evaluate(db, cache, ctxs, start, end, rules):
        items.append({**_employee_brief(ctx, branches), "login_active": login_active(ctx.user), **totals(days),
                      **summarize(month_days(cache, ctx, start, end, rows))})
    return {"year": y, "month": m, "from_date": start, "to_date": end, "rules": _rules_out(rules), "items": items}


@router.get("/month")
async def month_time_evaluation(
    year: int | None = Query(None), month: int | None = Query(None), branch_id: int | None = Query(None),
    department_id: int | None = Query(None), search: str | None = Query(None),
    db: Session = Depends(get_db), user: User = Depends(require_hr), _f: User = Depends(_TIME_EVAL),
):
    y, m, start, end = _month(year, month)
    return _month_items(db, user, y, m, start, end, branch_id, department_id, search)


EXPORT_COLUMNS = [
    ("Employee code", lambda it: it["employee_code"] or ""), ("Employee", lambda it: it["user_name"]),
    ("Email", lambda it: it["user_email"] or ""), ("Department", lambda it: it["department_name"] or ""),
    ("Plant", lambda it: it["branch_name"] or ""),
    ("Present days (equivalent)", lambda it: it["present_equivalent"]), ("Absent days", lambda it: it["absent"]),
    ("Leave days", lambda it: it["on_leave"]), ("Not marked days", lambda it: it["unmarked"]),
    ("Planned hours", lambda it: fmt_hours(it["planned_minutes"])), ("Worked hours", lambda it: fmt_hours(it["worked_minutes"])),
    ("Short hours", lambda it: fmt_hours(it["short_minutes"])), ("Late days", lambda it: it["late_days"]),
    ("Late minutes", lambda it: it["late_minutes"]), ("Early-leaving days", lambda it: it["early_days"]),
    ("Off days worked", lambda it: it["off_day_worked_days"]),
    ("OT hours computed", lambda it: fmt_hours(it["ot_minutes"])),
    ("OT hours approved (pay at 2x)", lambda it: fmt_hours(it["ot_approved_minutes"])),
    ("OT hours pending approval", lambda it: fmt_hours(it["ot_pending_minutes"])),
]


@router.get("/export")
async def export_time_evaluation(
    year: int | None = Query(None), month: int | None = Query(None), branch_id: int | None = Query(None),
    department_id: int | None = Query(None), search: str | None = Query(None),
    db: Session = Depends(get_db), user: User = Depends(require_hr_export), _f: User = Depends(_TIME_EVAL),
):
    y, m, start, end = _month(year, month)
    data = _month_items(db, user, y, m, start, end, branch_id, department_id, search)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([c for c, _ in EXPORT_COLUMNS])
    for it in data["items"]:
        w.writerow(safe_row([f(it) for _, f in EXPORT_COLUMNS]))
    record_audit(db, entity_type="hr_time_evaluation", entity_id=None, action="exported", module_key="hr",
                 summary=f"Exported time evaluation for {start:%B %Y} ({len(data['items'])} employees)", user_id=user.id)
    db.commit()
    return Response(content=buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="time_evaluation_{y}_{m:02d}.csv"'})


@router.get("/status-report")
async def status_report_xlsx(
    from_date: date | None = Query(None), to_date: date | None = Query(None),
    year: int | None = Query(None), month: int | None = Query(None), branch_id: int | None = Query(None),
    department_id: int | None = Query(None), search: str | None = Query(None),
    db: Session = Depends(get_db), user: User = Depends(require_hr_export), _f: User = Depends(_TIME_EVAL),
):
    """Monthly Status Report (Detailed Work Duration) as Excel: one block per employee, grouped by department,
    one column per day. Range = from_date..to_date (at most 62 days), else the month (up to today)."""
    from app.modules.hr.services.status_report import build_status_report
    from app.modules.organization.models.company import Company

    if from_date or to_date:
        if not (from_date and to_date):
            raise HTTPException(status_code=400, detail="Pick both a From and a To date, or leave both empty for the month.")
        start, end = from_date, to_date
        if end < start:
            raise HTTPException(status_code=400, detail="The To date is before the From date — pick a To date on or after it.")
        if (end - start).days > 61:
            raise HTTPException(status_code=400, detail="The report covers at most 62 days — pick a shorter range (one month fits).")
    else:
        _, _, start, end = _month(year, month)
        end = min(end, max(start, today_ist()))
    cache = CalendarCache(db)
    rules = TimeRules.load(db)
    ctxs = _employees(db, cache, branch_id, department_id, search, viewer=user)
    blocks = []
    for ctx, days, rows in _evaluate(db, cache, ctxs, start, end, rules):
        counts = summarize(month_days(cache, ctx, start, end, rows))
        blocks.append({"department": ctx.department_name or "", "code": ctx.employee_code, "name": ctx.name,
                       "days": days, "counts": counts})
    blocks.sort(key=lambda b: (b["department"].lower() or "~", (b["code"] or "").zfill(12), b["name"].lower()))
    company = db.query(Company).first()
    data = build_status_report(getattr(company, "name", None) or "Premnath Rail Tools", start, end, blocks)
    record_audit(db, entity_type="hr_time_evaluation", entity_id=None, action="exported", module_key="hr",
                 summary=f"Exported the monthly status report {start:%d-%m-%Y} to {end:%d-%m-%Y} ({len(blocks)} employees)",
                 user_id=user.id)
    db.commit()
    return Response(content=data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="status_report_{start:%Y%m%d}_{end:%Y%m%d}.xlsx"'})


# ─────────────────────────────── Overtime ───────────────────────────────
def _entered_by_hr(r: HrOvertime) -> bool:
    """Entered by HR for a person with no portal login (saved approved at once)."""
    return r.source == "hr"


def _ot_responses(db: Session, rows: list[HrOvertime], viewer: User) -> list[HrOvertimeResponse]:
    pids = {r.profile_id for r in rows if r.profile_id}
    profiles = {p.id: p for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id.in_(pids or {-1})).all()}
    users = users_by_id(db, [r.user_id for r in rows] + [r.approver_id for r in rows] + [r.decided_by_id for r in rows]
                        + [r.created_by_id for r in rows] + [p.user_id for p in profiles.values()])
    depts = department_names(db)
    areqs = hr_approvals.latest_by_entity(db, OT_ENTITY, [r.id for r in rows])
    # Today's evaluation of each requested day (punches may have changed).
    current: dict[tuple[int, date], object] = {}
    by_rec: dict[int, list[date]] = defaultdict(list)
    for r in rows:
        if r.profile_id:
            by_rec[r.profile_id].append(r.work_date)
    if rows:
        cache, rules = CalendarCache(db), TimeRules.load(db)
        for pid, dates in by_rec.items():
            prof = profiles.get(pid)
            if prof is None:
                continue
            ctx = cache.context(users.get(prof.user_id) if prof.user_id else None, prof)
            start, end = min(dates), max(dates)
            evrows = evaluation_rows(db, [pid], start, end)
            for ev in evaluate_range(cache, ctx, start, end, evrows, rules):
                current[(pid, ev.date)] = ev
    # Quarterly limit (pending rows only): what is already approved in that quarter.
    qrules = TimeRules.load(db) if any(r.status == "pending" for r in rows) else None
    qnotes: dict[int, str] = {}
    if qrules is not None and qrules.ot_quarter_cap > 0:
        for r in rows:
            if r.status != "pending":
                continue
            used = ot_used_in_quarter(db, r.profile_id, r.work_date, with_pending=False, exclude_id=r.id)
            over = used + r.claimed_minutes > qrules.ot_quarter_cap
            qnotes[r.id] = (f"{quarter_label(r.work_date)}: {fmt_hours(used)} h of {fmt_hours(qrules.ot_quarter_cap)} h already approved"
                            + (" — this request goes over the quarterly limit"
                               + (" and can't be approved in full" if qrules.ot_cap_action == "block" else "") if over else ""))
    out = []
    for r in rows:
        p = profiles.get(r.profile_id) if r.profile_id else None
        u = users.get(r.user_id) if r.user_id else (users.get(p.user_id) if p is not None and p.user_id else None)
        a, d = users.get(r.approver_id or 0), users.get(r.decided_by_id or 0)
        c = users.get(r.created_by_id or 0)
        ev = current.get((r.profile_id, r.work_date))
        areq = areqs.get(r.id)
        evd = ev.as_dict() if ev is not None else {}
        who = person_name(p, u)
        hr_made = _entered_by_hr(r)
        out.append(HrOvertimeResponse.model_validate(r).model_copy(update={
            "profile_id": r.profile_id, "has_login": u is not None, "login_active": login_active(u), "employee_name": who,
            "user_name": who, "user_email": (u.email if u else (p.work_email if p else None)),
            "employee_code": p.employee_code if p else None, "department_name": user_department_name(u, p, depts),
            "approver_name": a.name if a else None, "decided_by_name": d.name if d else None,
            "entered_by_name": (c.name if c else None) if hr_made else None,
            "current_ot_minutes": ev.ot_minutes if ev is not None else None,
            "worked_minutes": ev.worked_minutes if ev is not None else None,
            "check_in_time": evd.get("check_in_time"), "check_out_time": evd.get("check_out_time"),
            "can_decide": r.status == "pending" and hr_approvals.can_decide_engine(db, viewer, areq),
            "approval_request_id": areq.id if areq else None,
            "quarter_note": qnotes.get(r.id),
            "can_cancel": (r.status == "pending" and (
                can_hr(viewer, "me", "edit") if viewer.id == r.user_id else can_hr(viewer, "attendance", "edit")))
                or (r.status == "approved" and r.source == "hr" and can_hr(viewer, "attendance", "edit")),
        }))
    return out


def _load_ot(db: Session, ot_id: int, lock: bool = False) -> HrOvertime:
    q = db.query(HrOvertime).filter(HrOvertime.id == ot_id)
    ot = q.with_for_update().populate_existing().first() if lock else q.first()
    if ot is None:
        raise HTTPException(status_code=404, detail=f"Overtime request #{ot_id} doesn't exist. Refresh the list — it may have been cancelled.")
    return ot


def _day_ot(db: Session, prof: HrEmployeeProfile, d: date):
    cache = CalendarCache(db)
    ctx = cache.context(None, prof)
    rows = evaluation_rows(db, [prof.id], d, d)
    return evaluate_range(cache, ctx, d, d, rows, TimeRules.load(db))[0]


def _new_request_no(db: Session, d: date) -> str:
    return next_sequential_id(db, prefix=f"OT-{d.year}-", column=HrOvertime.request_no)


def _raise_ot(db: Session, prof: HrEmployeeProfile, employee: User, d: date, minutes: int, computed: int, reason: str | None,
              source: str, actor: User) -> HrOvertime:
    """A pending overtime request of a person WITH a login, through the approval engine."""
    assert_open(db, prof.id, d)  # payroll period lock: OT of a locked month is already with ADP
    who = person_name(prof, employee)
    ot = HrOvertime(
        request_no=_new_request_no(db, d),
        user_id=employee.id, profile_id=prof.id, work_date=d, computed_minutes=computed, claimed_minutes=minutes, status="pending",
        source=source, reason=reason, approver_id=employee.reporting_manager_id, created_by_id=actor.id,
    )
    db.add(ot)
    db.flush()
    appr = hr_approvals.submit(
        db, hr_approvals.OVERTIME_KEY, entity_id=ot.id, requester=employee,
        title=f"Overtime — {who}, {fmt_date(d)}: {fmt_hours(minutes)} h",
        reference=ot.request_no, context={"ot_minutes": minutes},
    )
    # Role event for HR approvers who opted in (bell / Teams — this helper
    # has no request context for email); the engine pinged the routed approvers.
    from app.modules.hr.services import role_events
    role_events.fire(
        db, None, "overtime_submitted", title=f"Overtime waiting for approval — {ot.request_no}",
        message=(f"{who}: {fmt_hours(minutes)} h overtime on {fmt_date(d)}"
                 + (f" ({reason})" if reason else "") + ". Approve or reject it under HR › Approvals."),
        entity_type=OT_ENTITY, entity_id=ot.id, actor=actor, can_open=role_events.employee_opener(db, employee),
        skip={employee.id} | role_events.approver_ids(appr),
    )
    return ot


def _enter_ot_for_record(db: Session, prof: HrEmployeeProfile, d: date, minutes: int, computed: int, reason: str | None,
                         source: str, actor: User) -> HrOvertime:
    """HR enters overtime for a person who cannot sign in (no account, or a deactivated one): nobody could
    approve it in the portal, so it is saved approved at once (owner, 2026-12-08), with HR as the enterer.
    Payroll period lock and the quarterly limit apply as for any overtime."""
    assert_open(db, prof.id, d)
    rules = TimeRules.load(db)
    who = person_name(prof, None)
    warn = _quarter_check(rules, ot_used_in_quarter(db, prof.id, d, with_pending=True), minutes, d, f"{who} already has")
    remarks = f"Entered by {actor.name} for the employee (cannot sign in)."
    if warn:
        remarks = (remarks + " Over the quarterly limit: " + warn)[:1000]
    ot = HrOvertime(
        request_no=_new_request_no(db, d), user_id=prof.user_id, profile_id=prof.id, work_date=d, computed_minutes=computed,
        claimed_minutes=minutes, approved_minutes=minutes, status="approved", source=source, reason=reason,
        approver_id=None, decided_by_id=actor.id, decided_at=datetime.now(timezone.utc), decision_remarks=remarks,
        created_by_id=actor.id,
    )
    db.add(ot)
    db.flush()
    record_audit(db, entity_type=OT_ENTITY, entity_id=ot.id, action="entered_by_hr", module_key="hr",
                 summary=f"{ot.request_no}: {actor.name} entered {fmt_hours(minutes)} h overtime for {who} on {fmt_date(d)} "
                         f"(cannot sign in, approved at once)" + (f". {warn}" if warn else ""), user_id=actor.id)
    return ot


def _existing_live(db: Session, profile_id: int, d: date) -> HrOvertime | None:
    return db.query(HrOvertime).filter(HrOvertime.profile_id == profile_id, HrOvertime.work_date == d,
                                       HrOvertime.status.in_(LIVE)).first()


@router.post("/overtime/me", response_model=HrOvertimeResponse)
async def claim_overtime(payload: HrOvertimeCreate, db: Session = Depends(get_db), user: User = Depends(require_me_create)):
    d = payload.work_date
    prof = my_record(db, user)
    if prof.ot_eligible is False:
        raise HTTPException(status_code=403, detail=(
            "Your HR record says you are not eligible for overtime, so overtime can't be claimed. If that is wrong, "
            "ask HR to set Overtime Eligible to Yes on your record (HR > Employees)."))
    if d > today_ist():
        raise HTTPException(status_code=400, detail=f"{fmt_date(d)} is in the future. Overtime is claimed after the day is worked and you have checked out.")
    dup = _existing_live(db, prof.id, d)
    if dup:
        raise HTTPException(status_code=409, detail=f"You already have overtime request {dup.request_no} ({dup.status}) for {fmt_date(d)}. Cancel it first if the hours are wrong.")
    ev = _day_ot(db, prof, d)
    if not ev.has_punches:
        raise HTTPException(status_code=400, detail=(
            f"{fmt_date(d)} has no check-in and check-out, so no overtime can be worked out. "
            "Raise an attendance regularization with your actual times first."))
    if ev.ot_minutes <= 0:
        rules = TimeRules.load(db)
        raise HTTPException(status_code=400, detail=(
            f"You worked {fmt_hours(ev.worked_minutes)} h on {fmt_date(d)}, which is not overtime: overtime starts after "
            f"{fmt_hours(rules.daily_ot)} h in a day or {fmt_hours(rules.weekly_ot)} h in a week (Factories Act s.59), "
            f"and at least {rules.ot_min} minutes."))
    minutes = payload.claimed_minutes or ev.ot_minutes
    if minutes > ev.ot_minutes:
        raise HTTPException(status_code=400, detail=(
            f"You can claim at most {ev.ot_minutes} minutes for {fmt_date(d)} — that is what your check-in/check-out "
            "gives. If the times are wrong, regularize the day first."))
    warn = _quarter_check(TimeRules.load(db), ot_used_in_quarter(db, prof.id, d, with_pending=True), minutes, d, "You already have")
    ot = _raise_ot(db, prof, user, d, minutes, ev.ot_minutes, payload.reason.strip(), "self", user)
    if warn:
        record_audit(db, entity_type=OT_ENTITY, entity_id=ot.id, action="over_quarter_limit", module_key="hr",
                     summary=f"{ot.request_no} claimed over the quarterly overtime limit: {warn}", user_id=user.id)
    db.commit()
    return _ot_responses(db, [ot], user)[0]


@router.post("/overtime/for-employee", response_model=HrOvertimeResponse)
async def enter_overtime_for_employee(payload: HrOvertimeForEmployee, db: Session = Depends(get_db),
                                      user: User = Depends(require_hr_edit), _f: User = Depends(_TIME_EVAL)):
    """HR enters overtime for an employee record that has NO portal login. It is saved approved
    at once (approved minutes = the minutes entered), HR is recorded as the enterer and the
    supervisor gets a bell. A person with a login claims their own overtime (My HR) or their
    manager approves the generated request, so this is refused for them."""
    prof = _record_or_404(db, payload.profile_id)
    hr_approvals.ensure_record_in_scope(db, user, prof)
    acct = db.get(User, prof.user_id) if prof.user_id else None
    who = person_name(prof, acct)
    if not is_admin_user(user) and is_own_record(user, prof):
        raise HTTPException(status_code=403, detail=OWN_RECORD_MSG)
    if login_active(acct):
        raise HTTPException(status_code=409, detail=(
            f"{who} has a portal login, so they claim overtime themselves from My HR > Attendance "
            "(or their manager approves the generated request)."))
    if prof.employment_status == "exited":
        raise HTTPException(status_code=400, detail=f"{who} has left the company, so overtime can't be entered. Reopen the record in HR > Employees first if this is a mistake.")
    if prof.ot_eligible is False:
        raise HTTPException(status_code=403, detail=(
            f"{who}'s HR record says they are not eligible for overtime. Set Overtime Eligible to Yes on the record "
            "(HR > Employees) if that is wrong, then enter the overtime again."))
    d = payload.work_date
    if d > today_ist():
        raise HTTPException(status_code=400, detail=f"{fmt_date(d)} is in the future. Enter overtime after the day is worked.")
    rules = TimeRules.load(db)
    minutes = payload.claimed_minutes
    if minutes < max(rules.ot_min, 1):
        raise HTTPException(status_code=400, detail=f"{minutes} minutes is below the minimum overtime of {max(rules.ot_min, 1)} minutes (HR settings). Enter at least that.")
    if rules.ot_daily_cap > 0 and minutes > rules.ot_daily_cap:
        raise HTTPException(status_code=400, detail=(
            f"Overtime is limited to {fmt_hours(rules.ot_daily_cap)} h a day (HR settings); {fmt_hours(minutes)} h is too much. "
            f"Enter at most {rules.ot_daily_cap} minutes, or change the limit in HR settings."))
    assert_open(db, prof.id, d)  # payroll period lock: that month is already with ADP
    dup = _existing_live(db, prof.id, d)
    if dup:
        raise HTTPException(status_code=409, detail=f"{who} already has overtime {dup.request_no} ({dup.status}) for {fmt_date(d)}. Cancel it first if the hours are wrong.")
    ev = _day_ot(db, prof, d)  # bounded by the day's evaluation: no attendance, no overtime
    if ev.status not in WORKED_STATUSES:
        raise HTTPException(status_code=409, detail=(
            f"No attendance on {fmt_date(d)} for {who}, so there is no overtime to enter. Mark the day first (HR > Attendance)."))
    if minutes > ev.ot_minutes:
        raise HTTPException(status_code=409, detail=(
            f"{who} has {fmt_hours(ev.ot_minutes)} h ({ev.ot_minutes} minutes) of overtime computed for {fmt_date(d)} from the "
            f"check-in and check-out, so {fmt_hours(minutes)} h is too much. Enter at most {ev.ot_minutes} minutes, or correct "
            "the day's times first (HR > Attendance)."))
    ot = _enter_ot_for_record(db, prof, d, minutes, ev.ot_minutes, payload.reason.strip(), "hr", user)
    sup = supervisor_account_id(db, prof)
    if sup and sup != user.id:  # bell to the supervisor; nobody when there is none
        notify_user(db, sup, f"Overtime entered for {who} — {ot.request_no}",
                    f"{user.name} entered {fmt_hours(minutes)} h overtime for {who} on {fmt_date(d)} ({payload.reason.strip()}).",
                    NOTIFY_TYPE, OT_ENTITY, ot.id)
    db.commit()
    return _ot_responses(db, [ot], user)[0]


@router.post("/overtime/generate")
async def generate_overtime(payload: HrOvertimeGeneratePayload, db: Session = Depends(get_db), user: User = Depends(require_hr_edit),
                            _f: User = Depends(_TIME_EVAL)):
    """Raise an OT approval for every day of the month whose computed OT has no live request, for people who
    can sign in (the approval engine sends it to their manager). People who cannot sign in (no account, or a
    deactivated one) are not raised: their computed overtime comes back in `no_login` for HR to enter one by one
    (POST /overtime/for-employee). Your own record is skipped (four-eyes; admins exempt)."""
    start, end = month_bounds(payload.year, payload.month)
    end = min(end, today_ist())
    if end < start:
        raise HTTPException(status_code=400, detail=f"{start:%B %Y} hasn't started yet, so there is no overtime to raise.")
    cache = CalendarCache(db)
    rules = TimeRules.load(db)
    ctxs = _employees(db, cache, payload.branch_id, payload.department_id, None, viewer=user)
    if payload.profile_ids or payload.user_ids:
        wanted = set(payload.profile_ids or [])
        if payload.user_ids:  # installed apps still send accounts: resolved to their records
            wanted |= {pid for (pid,) in db.query(HrEmployeeProfile.id).filter(HrEmployeeProfile.user_id.in_(payload.user_ids)).all()}
        ctxs = [c for c in ctxs if c.pid in wanted]
    raised, skipped, errors, no_login = [], 0, [], []
    admin = is_admin_user(user)
    for ctx, days, _rows in _evaluate(db, cache, ctxs, start, end, rules):
        if not admin and is_own_record(user, ctx.profile):
            continue  # nobody raises their own OT as HR — use My HR
        if ctx.profile is not None and ctx.profile.ot_eligible is False:
            skipped += sum(1 for ev in days if ev.ot_minutes)  # not eligible for overtime (HR record)
            continue
        for ev in days:
            if not ev.ot_minutes:
                continue
            if ev.ot_status in LIVE or ev.ot_status == "rejected":
                skipped += 1
                continue
            if not login_active(ctx.user):
                no_login.append({"profile_id": ctx.pid, "employee_name": ctx.name, "employee_code": ctx.employee_code,
                                 "work_date": ev.date, "ot_minutes": ev.ot_minutes})
                continue
            minutes = ev.ot_minutes
            if rules.ot_quarter_cap > 0 and rules.ot_cap_action == "block":
                left = rules.ot_quarter_cap - ot_used_in_quarter(db, ctx.pid, ev.date, with_pending=True)
                if left < max(rules.ot_min, 1):
                    errors.append(f"{ctx.name} — {fmt_date(ev.date)}: the quarterly overtime limit of "
                                  f"{fmt_hours(rules.ot_quarter_cap)} h for {quarter_label(ev.date)} is used up, so no request was raised.")
                    continue
                minutes = min(minutes, left)
            try:
                ot = _raise_ot(db, ctx.profile, ctx.user, ev.date, minutes, ev.ot_minutes,
                               f"Raised by {user.name} from time evaluation", "evaluation", user)
                raised.append(ot.request_no)
            except HTTPException as exc:
                # The engine refused before creating its request: drop our row too.
                pending = db.query(HrOvertime).filter(HrOvertime.profile_id == ctx.pid, HrOvertime.work_date == ev.date,
                                                      HrOvertime.status == "pending").order_by(HrOvertime.id.desc()).first()
                if pending is not None and hr_approvals.open_request(db, OT_ENTITY, pending.id) is None:
                    db.delete(pending)
                    db.flush()
                errors.append(f"{ctx.name} — {fmt_date(ev.date)}: {exc.detail}")
                break  # same reason for the employee's other days
    if raised:
        record_audit(db, entity_type=OT_ENTITY, entity_id=None, action="generated", module_key="hr",
                     summary=f"Raised {len(raised)} overtime request(s) for {start:%B %Y} from time evaluation", user_id=user.id)
    db.commit()
    return {"raised": len(raised), "request_nos": raised, "skipped_existing": skipped, "errors": errors, "no_login": no_login}


@router.get("/overtime/me", response_model=list[HrOvertimeResponse])
async def my_overtime(db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    prof = my_record(db, user)
    rows = (db.query(HrOvertime).filter(HrOvertime.profile_id == prof.id)
            .order_by(HrOvertime.work_date.desc(), HrOvertime.id.desc()).limit(200).all())
    return _ot_responses(db, rows, user)


@router.get("/overtime/pending-for-me", response_model=list[HrOvertimeResponse])
async def overtime_pending_for_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = hr_approvals.inbox_ids(db, user, OT_ENTITY)
    if not ids:
        return []
    rows = (db.query(HrOvertime).filter(HrOvertime.id.in_(ids), HrOvertime.status == "pending",
                                        or_(HrOvertime.user_id.is_(None), HrOvertime.user_id != user.id))
            .order_by(HrOvertime.work_date.asc()).all())
    return _ot_responses(db, rows, user)


@router.get("/overtime", response_model=list[HrOvertimeResponse])
async def list_overtime(
    status: str | None = Query(None), profile_id: int | None = Query(None), user_id: int | None = Query(None),
    year: int | None = Query(None), month: int | None = Query(None), db: Session = Depends(get_db),
    user: User = Depends(require_hr), _f: User = Depends(_TIME_EVAL),
):
    q = db.query(HrOvertime)
    scope = hr_approvals.record_scope_filter(db, user)  # HR data access over HR records, with or without a login
    if scope is not None:
        q = q.filter(or_(HrOvertime.profile_id.in_(select(HrEmployeeProfile.id).where(scope)),
                         HrOvertime.approver_id == user.id, HrOvertime.user_id == user.id))
    if status:
        if status not in OVERTIME_STATUSES:
            raise HTTPException(status_code=400, detail=f"Unknown status '{status}'. Use one of: {', '.join(OVERTIME_STATUSES)}.")
        q = q.filter(HrOvertime.status == status)
    if profile_id:
        q = q.filter(HrOvertime.profile_id == profile_id)
    if user_id:  # installed apps: the account's record
        q = q.filter(HrOvertime.profile_id.in_(select(HrEmployeeProfile.id).where(HrEmployeeProfile.user_id == user_id)))
    if year and month:
        start, end = month_bounds(year, month)
        q = q.filter(HrOvertime.work_date >= start, HrOvertime.work_date <= end)
    rows = q.order_by(HrOvertime.work_date.desc(), HrOvertime.id.desc()).limit(1000).all()
    return _ot_responses(db, rows, user)


def _finish_ot(db: Session, ot: HrOvertime, actor: User, outcome: str, comment: str | None) -> None:
    if ot.status != "pending":
        return
    if outcome == "approved" and ot.profile_id:
        assert_open(db, ot.profile_id, ot.work_date)  # payroll period lock
    ot.decided_by_id = actor.id
    ot.decided_at = datetime.now(timezone.utc)
    ot.decision_remarks = (comment or "").strip() or None
    if outcome == "approved":
        minutes = min(ot.approved_minutes or ot.claimed_minutes, ot.claimed_minutes)
        rules = TimeRules.load(db)
        used = ot_used_in_quarter(db, ot.profile_id, ot.work_date, with_pending=False, exclude_id=ot.id)
        warn = _quarter_check(rules, used, minutes, ot.work_date, "The employee already has approved")
        if warn:
            ot.decision_remarks = ((ot.decision_remarks + " — ") if ot.decision_remarks else "") + "Over the quarterly limit: " + warn
            ot.decision_remarks = ot.decision_remarks[:1000]
        ot.status = "approved"
        ot.approved_minutes = minutes
    elif outcome in ("rejected", "returned"):
        ot.status = "rejected"
        ot.approved_minutes = None
    elif outcome == "cancelled":
        ot.status = "cancelled"
        ot.approved_minutes = None
    record_audit(db, entity_type=OT_ENTITY, entity_id=ot.id, action=ot.status, module_key="hr",
                 summary=f"{ot.request_no} {ot.status}" + (f" ({fmt_hours(ot.approved_minutes)} h)" if ot.approved_minutes else "")
                 + (f": {ot.decision_remarks}" if ot.decision_remarks else ""), user_id=actor.id)


def _on_ot_decided(db: Session, areq, outcome: str, actor: User) -> None:
    """Approval engine callback (hr.overtime) — the engine notifies the employee."""
    ot = _load_ot(db, areq.entity_id, lock=True)
    _finish_ot(db, ot, actor, outcome, hr_approvals.decision_comment(areq, actor))


hr_approvals.register_hr_type(
    hr_approvals.OVERTIME_KEY, "attendance", "Overtime", OT_ENTITY, "/dashboard/hr/approvals", _on_ot_decided,
    description="Overtime worked beyond 9 h/day or 48 h/week (Factories Act s.59), from time evaluation. "
                "Only approved hours go to the ADP export.",
    context_fields={"ot_minutes": {"label": "Overtime minutes", "type": "number"}},
)


def _pending_or_400(ot: HrOvertime, verb: str) -> None:
    if ot.status != "pending":
        raise HTTPException(status_code=400, detail=f"{ot.request_no} is already {ot.status}, so it can't be {verb}. Refresh the page to see its latest status.")


@router.post("/overtime/{ot_id}/approve", response_model=HrOvertimeResponse)
async def approve_overtime(ot_id: int, payload: HrOvertimeDecisionPayload | None = None,
                           db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ot = _load_ot(db, ot_id, lock=True)
    _pending_or_400(ot, "approved")
    payload = payload or HrOvertimeDecisionPayload()
    if payload.approved_minutes:
        if payload.approved_minutes > ot.claimed_minutes:
            raise HTTPException(status_code=400, detail=(
                f"{ot.request_no} claims {ot.claimed_minutes} minutes; you can approve that or less, not "
                f"{payload.approved_minutes}."))
        ot.approved_minutes = payload.approved_minutes
    remarks = (payload.remarks or "").strip() or None
    if payload.approved_minutes and payload.approved_minutes < ot.claimed_minutes and not remarks:
        raise HTTPException(status_code=400, detail="Say why you are approving fewer minutes than claimed, so the employee knows.")
    rules = TimeRules.load(db)
    if rules.ot_cap_action == "block":
        _quarter_check(rules, ot_used_in_quarter(db, ot.profile_id, ot.work_date, with_pending=False, exclude_id=ot.id),
                       ot.approved_minutes or ot.claimed_minutes, ot.work_date, "The employee already has approved")
    db.flush()  # the engine callback re-reads the row
    if not hr_approvals.decide(db, OT_ENTITY, ot.id, user, True, remarks, what="overtime request"):
        raise HTTPException(status_code=409, detail=f"{ot.request_no} has no open approval — ask an admin to check it in Organization › My Approvals.")
    db.commit()
    db.refresh(ot)
    return _ot_responses(db, [ot], user)[0]


@router.post("/overtime/{ot_id}/reject", response_model=HrOvertimeResponse)
async def reject_overtime(ot_id: int, payload: HrOvertimeDecisionPayload,
                          db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ot = _load_ot(db, ot_id, lock=True)
    _pending_or_400(ot, "rejected")
    remarks = (payload.remarks or "").strip()
    if not remarks:
        raise HTTPException(status_code=400, detail="Give a reason for rejecting the overtime so the employee knows why. Add remarks and try again.")
    if not hr_approvals.decide(db, OT_ENTITY, ot.id, user, False, remarks, what="overtime request"):
        raise HTTPException(status_code=409, detail=f"{ot.request_no} has no open approval — ask an admin to check it in Organization › My Approvals.")
    db.commit()
    db.refresh(ot)
    return _ot_responses(db, [ot], user)[0]


@router.post("/overtime/{ot_id}/cancel", response_model=HrOvertimeResponse)
async def cancel_overtime(ot_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ot = _load_ot(db, ot_id, lock=True)
    ensure_self_or_hr(user, ot.user_id, "edit", "attendance", "edit")
    if ot.source == "hr" and ot.profile_id and ot.status == "approved":
        # Overtime HR entered for a person who cannot sign in (approved at once): HR can take it back while the month is open.
        ensure_feature_action(user, "hr", "attendance", "time_evaluation", "view")
        prof = _record_or_404(db, ot.profile_id)
        hr_approvals.ensure_record_in_scope(db, user, prof)
        assert_open(db, prof.id, ot.work_date)
        ot.status, ot.approved_minutes = "cancelled", None
        ot.decided_by_id, ot.decided_at = user.id, datetime.now(timezone.utc)
        record_audit(db, entity_type=OT_ENTITY, entity_id=ot.id, action="cancelled", module_key="hr",
                     summary=f"{ot.request_no} cancelled by {user.name} (overtime entered for {person_name(prof, None)})", user_id=user.id)
        db.commit()
        db.refresh(ot)
        return _ot_responses(db, [ot], user)[0]
    hr_approvals.ensure_scope_unless_party(db, user, ot, ot.user_id)
    _pending_or_400(ot, "cancelled")
    hr_approvals.withdraw(db, OT_ENTITY, ot.id, user)
    _finish_ot(db, ot, user, "cancelled", None)
    db.commit()
    db.refresh(ot)
    return _ot_responses(db, [ot], user)[0]
