"""Leave business rules: day counting, application checks, balance
movements and the attendance rows an approved leave creates.

Day counting (see services/calendar.py for what is a weekly off/holiday):
- Only working days count. Weekly offs and national/festival holidays that
  apply to the employee's plant are skipped — unless the HR setting
  `leave_sandwich_rule` (HR → Settings, default off) is on: then an off or
  holiday that falls between two leave days is charged as a full leave day:
  inside one request, and also between this request and another pending or
  approved leave of the same employee (charged to the request being
  evaluated; see _sandwich_with_other_leave). Offs/holidays at the start or
  end of a request with no leave on the other side are never charged.
- Single-day leave: session 'full' = 1 day, 'first_half'/'second_half' = 0.5.
- Multi-day leave: the first day may start in the 'second_half' (0.5) and
  the last day may end after the 'first_half' (0.5). Starting a multi-day
  leave with only the first half (or ending it with only the second half)
  would leave a working gap in the middle, so it is rejected.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.main.models.user import User
from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.leave import HrLeaveBalance, HrLeaveRequest, HrLeaveType, LEAVE_SESSIONS
from app.modules.hr.services.attendance import STATUS_LABELS
from app.modules.hr.services.calendar import CalendarCache, EmployeeContext, active_employees, daterange
from app.modules.hr.settings import get_setting as get_hr_setting

HALF = Decimal("0.5")
ONE = Decimal("1")
ZERO = Decimal("0")

SESSION_LABELS = {"full": "Full day", "first_half": "First half", "second_half": "Second half"}


def fmt_days(value: Decimal | float | int) -> str:
    d = Decimal(str(value)).normalize()
    text = f"{d:f}"
    return f"{text} day" if d == 1 else f"{text} days"


def fmt_date(d: date) -> str:
    return d.strftime("%d-%m-%Y")


@dataclass
class DayPortion:
    date: date
    kind: str  # working / weekly_off / holiday
    portion: Decimal
    holiday_name: str | None = None


@dataclass
class LeaveEvaluation:
    days: Decimal = ZERO
    breakdown: list[DayPortion] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    document_required: bool = False
    balance_available: Decimal | None = None
    balance_pending: Decimal = ZERO
    balance_checked: bool = False


def count_leave_days(
    cache: CalendarCache,
    ctx: EmployeeContext,
    from_date: date,
    to_date: date,
    from_session: str,
    to_session: str,
    sandwich: bool = False,
) -> tuple[Decimal, list[DayPortion], list[str]]:
    """`sandwich=True` applies the sandwich rule (see module docstring)."""
    errors: list[str] = []
    if from_session not in LEAVE_SESSIONS or to_session not in LEAVE_SESSIONS:
        errors.append(f"Session must be one of: {', '.join(LEAVE_SESSIONS)}.")
        return ZERO, [], errors
    if to_date < from_date:
        errors.append(
            f"The 'to' date ({fmt_date(to_date)}) is before the 'from' date ({fmt_date(from_date)}). "
            "Pick a 'to' date on or after the start date."
        )
        return ZERO, [], errors
    if (to_date - from_date).days > 366:
        errors.append("A single leave request can't be longer than a year. Split it into shorter requests.")
        return ZERO, [], errors

    single = from_date == to_date
    if single:
        session = from_session if from_session != "full" else to_session
    else:
        if from_session == "first_half":
            errors.append(
                "A multi-day leave can't start with only the first half of the first day — you'd be working the "
                "afternoon and then on leave the next day. Choose 'Full day' or 'Second half' for the start date."
            )
        if to_session == "second_half":
            errors.append(
                "A multi-day leave can't end with only the second half of the last day. Choose 'Full day' or "
                "'First half' for the end date."
            )
        if errors:
            return ZERO, [], errors

    total = ZERO
    breakdown: list[DayPortion] = []
    for d in daterange(from_date, to_date):
        kind, name = cache.day_kind(ctx, d)
        portion = ZERO
        if kind == "working":
            portion = ONE
            if single and session != "full":
                portion = HALF
            elif not single and d == from_date and from_session == "second_half":
                portion = HALF
            elif not single and d == to_date and to_session == "first_half":
                portion = HALF
        total += portion
        breakdown.append(DayPortion(date=d, kind=kind, portion=portion, holiday_name=name))
    if sandwich:
        leave_idx = [i for i, p in enumerate(breakdown) if p.portion > 0]
        if len(leave_idx) >= 2:
            for p in breakdown[leave_idx[0] + 1:leave_idx[-1]]:
                if p.kind != "working":
                    p.portion = ONE
                    total += ONE
    return total, breakdown, errors


def account_of_record(db: Session, profile_id: int) -> int | None:
    """The portal account attached to an HR record, or None (no-login person)."""
    return db.query(HrEmployeeProfile.user_id).filter(HrEmployeeProfile.id == profile_id).scalar()


def supervisor_account_id(db: Session, profile: HrEmployeeProfile) -> int | None:
    """The portal account that supervises an HR record: its reporting manager's account, else the account of
    the record named in `reporting_profile_id`. None when nobody with a login is set (owner, 2026-12-08)."""
    if profile.reporting_manager_id:
        return profile.reporting_manager_id
    if profile.reporting_profile_id:
        sup = db.get(HrEmployeeProfile, profile.reporting_profile_id)
        if sup is not None and sup.user_id:
            return sup.user_id
    return None


def get_balance(db: Session, profile_id: int, leave_type_id: int, year: int) -> HrLeaveBalance | None:
    """Leave balance of an HR record (the person is the record, not the login)."""
    return (
        db.query(HrLeaveBalance)
        .filter(HrLeaveBalance.profile_id == profile_id, HrLeaveBalance.leave_type_id == leave_type_id, HrLeaveBalance.year == year)
        .first()
    )


def get_or_create_balance(db: Session, profile_id: int, leave_type_id: int, year: int, actor_id: int | None, lock: bool = False) -> HrLeaveBalance:
    """`lock=True` takes a row lock (SELECT ... FOR UPDATE) so two concurrent
    approvals/cancellations can't both read the same `used` and lose an update."""
    if lock:
        bal = (
            db.query(HrLeaveBalance)
            .filter(HrLeaveBalance.profile_id == profile_id, HrLeaveBalance.leave_type_id == leave_type_id, HrLeaveBalance.year == year)
            .with_for_update().populate_existing().first()
        )
    else:
        bal = get_balance(db, profile_id, leave_type_id, year)
    if bal is None:
        bal = HrLeaveBalance(
            user_id=account_of_record(db, profile_id), profile_id=profile_id, leave_type_id=leave_type_id, year=year,
            opening=ZERO, allotted=ZERO, adjusted=ZERO, used=ZERO, updated_by_id=actor_id,
        )
        db.add(bal)
        db.flush()
    return bal


PAID_LEAVE_CODE = "PL"
PAID_LEAVE_NAME = "Paid Leave"


def ensure_paid_leave(db: Session) -> HrLeaveType:
    """The company uses one leave type, "Paid Leave" (owner, 2026-12-04).
    Idempotent and migration-free: finds it by name (any case) or code PL,
    re-activates it and keeps it paid; creates it (quota 0 — HR sets the
    annual quota in HR › Masters › Leave Types) only when it is missing.
    Other leave types and their balances/requests are never touched.
    Flushes, never commits: the caller's transaction decides."""
    from sqlalchemy import func
    from sqlalchemy.exc import IntegrityError

    lt = (
        db.query(HrLeaveType).filter(func.lower(HrLeaveType.name) == PAID_LEAVE_NAME.lower())
        .order_by(HrLeaveType.id).first()
        or db.query(HrLeaveType).filter(HrLeaveType.code == PAID_LEAVE_CODE).first()
    )
    if lt is not None:
        if not lt.is_active or not lt.is_paid:
            lt.is_active = True
            lt.is_paid = True
            db.flush()
        return lt
    lt = HrLeaveType(code=PAID_LEAVE_CODE, name=PAID_LEAVE_NAME, annual_quota=ZERO, is_paid=True, carry_forward=False,
                     max_carry_forward=ZERO, allow_half_day=True, is_active=True, sort_order=0)
    try:
        with db.begin_nested():  # two first visits at once: the loser re-reads the winner's row
            db.add(lt)
    except IntegrityError:
        lt = db.query(HrLeaveType).filter(HrLeaveType.code == PAID_LEAVE_CODE).one()
    return lt


def pending_days(db: Session, profile_id: int, leave_type_id: int, year: int, exclude_id: int | None = None) -> Decimal:
    q = db.query(HrLeaveRequest).filter(
        HrLeaveRequest.profile_id == profile_id,
        HrLeaveRequest.leave_type_id == leave_type_id,
        HrLeaveRequest.status == "pending",
    )
    if exclude_id:
        q = q.filter(HrLeaveRequest.id != exclude_id)
    return sum((Decimal(r.days) for r in q.all() if r.from_date.year == year), ZERO)


def _overlaps(db: Session, profile_id: int, from_date: date, to_date: date, from_session: str, to_session: str, exclude_id: int | None):
    q = db.query(HrLeaveRequest).filter(
        HrLeaveRequest.profile_id == profile_id,
        HrLeaveRequest.status.in_(("pending", "approved")),
        HrLeaveRequest.from_date <= to_date,
        HrLeaveRequest.to_date >= from_date,
    )
    if exclude_id:
        q = q.filter(HrLeaveRequest.id != exclude_id)
    clashes = []
    for other in q.all():
        # Two half-days on the same single date in different halves don't clash.
        if (
            from_date == to_date == other.from_date == other.to_date
            and from_session != "full" and other.from_session != "full"
            and from_session != other.from_session
        ):
            continue
        clashes.append(other)
    return clashes


def evaluate_application(
    db: Session,
    cache: CalendarCache,
    ctx: EmployeeContext,
    leave_type: HrLeaveType | None,
    from_date: date,
    to_date: date,
    from_session: str,
    to_session: str,
    *,
    has_attachment: bool,
    exclude_request_id: int | None = None,
    third_person: bool = False,
) -> LeaveEvaluation:
    """`third_person=True`: HR is entering leave for someone else, so the messages name the employee
    ("Ravi's Paid Leave balance ...") instead of saying "your"."""
    ev = LeaveEvaluation()
    whose = f"{ctx.name}'s" if third_person else "your"
    Whose = f"{ctx.name}'s" if third_person else "Your"
    to_whom = ctx.name if third_person else "you"
    if leave_type is None:
        ev.errors.append("That leave type doesn't exist. Pick a leave type from the list.")
        return ev
    if not leave_type.is_active:
        ev.errors.append(f"{leave_type.name} is no longer offered. Pick another leave type or ask HR to reactivate it.")
        return ev

    if from_date.year != to_date.year:
        ev.errors.append(
            f"Leave balances are per calendar year, so a leave can't run from {from_date.year} into {to_date.year}. "
            f"Apply in two parts: up to 31-12-{from_date.year}, then from 01-01-{to_date.year}."
        )
        return ev

    if not leave_type.allow_half_day and ("first_half" in (from_session, to_session) or "second_half" in (from_session, to_session)):
        ev.errors.append(f"{leave_type.name} can only be taken in full days. Set both sessions to 'Full day'.")

    sandwich = bool(get_hr_setting(db, "leave_sandwich_rule"))
    # Working days first; the sandwich rule (inside the request and around it) is applied on top.
    days, breakdown, errs = count_leave_days(cache, ctx, from_date, to_date, from_session, to_session)
    ev.days, ev.breakdown = days, breakdown
    ev.errors.extend(errs)
    if errs:
        return ev
    if sandwich and days > 0:
        ev.days, ev.breakdown = _apply_sandwich(
            db, cache, ctx, breakdown, days, from_date, to_date, from_session, to_session, exclude_request_id, ev.warnings,
            scope=str(get_hr_setting(db, "leave_sandwich_scope") or "both_sides"),
            half=str(get_hr_setting(db, "leave_sandwich_half_day") or "adjacent_half"),
        )
        days = ev.days
    if days <= 0:
        ev.errors.append(
            "Every date you picked is a weekly off or a plant holiday, so there is nothing to apply leave for. "
            "Pick dates that include at least one working day."
        )
        return ev

    # 2026-12-04 (owner): one leave type, Paid Leave, with no per-type rules.
    # The old rule columns (gender_restriction, max_consecutive_days,
    # requires_document_after_days) stay in the table but no longer block a
    # request; a supporting document is always optional.

    clashes = _overlaps(db, ctx.pid, from_date, to_date, from_session, to_session, exclude_request_id)
    if clashes:
        c = clashes[0]
        ev.errors.append(
            f"These dates overlap {whose} {c.status} leave {c.request_no} ({fmt_date(c.from_date)} to {fmt_date(c.to_date)}). "
            "Pick other dates, or cancel that request first."
        )

    if leave_type.is_paid:
        ev.balance_checked = True
        bal = get_balance(db, ctx.pid, leave_type.id, from_date.year)
        available = Decimal(bal.available) if bal else ZERO
        pend = pending_days(db, ctx.pid, leave_type.id, from_date.year, exclude_request_id)
        ev.balance_available = available
        ev.balance_pending = pend
        if bal is None:
            ev.errors.append(
                f"No {leave_type.name} balance has been allotted to {to_whom} for {from_date.year}. "
                f"Allot this year's leave first (HR › Leave › Allot year) or adjust {whose} balance."
            )
        elif days > available - pend:
            if pend > 0:
                ev.errors.append(
                    f"{Whose} {leave_type.name} balance is {fmt_days(available)}, of which {fmt_days(pend)} is already in "
                    f"pending requests, so {fmt_days(max(available - pend, ZERO))} is free — but {fmt_days(days)} "
                    f"were requested. Pick fewer days, cancel a pending request, or adjust {whose} balance."
                )
            else:
                ev.errors.append(
                    f"{Whose} {leave_type.name} balance is {fmt_days(available)} but {fmt_days(days)} were requested. "
                    f"Pick fewer days, or {'adjust' if third_person else 'ask HR to adjust'} {whose} balance."
                )
    return ev


_SANDWICH_MAX_GAP = 15  # longest run of offs/holidays looked through (a long festival break)

@dataclass
class SandwichDay:
    """One day of a sandwich check. `am` / `pm` = on leave in that half; `worked` = attendance shows they
    worked (only matters on a non-working day: working a holiday breaks the sandwich)."""
    kind: str  # working / weekly_off / holiday
    am: bool = False
    pm: bool = False
    worked: bool = False


def sandwich_charged(days: list[SandwichDay], scope: str = "both_sides", half: str = "adjacent_half") -> set[int]:
    """Indexes of the non-working days the sandwich rule turns into leave. Pure: the leave screens and the
    Settings scenario tester both use it. Present / half-day-present days carry no leave, so they never
    bring an off day in (a sandwich charges leave only)."""
    n = len(days)

    def ends_on_leave(i: int) -> bool:  # leave at the END of working day i (the off days follow it)
        d = days[i]
        return {"full_only": d.am and d.pm, "any_half": d.am or d.pm}.get(half, d.pm)

    def starts_on_leave(i: int) -> bool:  # leave at the START of working day i (the off days come before it)
        d = days[i]
        return {"full_only": d.am and d.pm, "any_half": d.am or d.pm}.get(half, d.am)

    runs: list[tuple[int, int]] = []
    i = 0
    while i < n:
        if days[i].kind == "working":
            i += 1
            continue
        j = i
        while j + 1 < n and days[j + 1].kind != "working":
            j += 1
        runs.append((i, j))
        i = j + 1
    clean = {s for s, e in runs if not any(days[k].worked for k in range(s, e + 1))}

    def block_reaches_run(start: int, step: int) -> bool:
        """From a leave day next to a run, walk the leave block the other way: does it end on leave right
        before another (not worked) run of off days?"""
        j = start
        while 0 <= j + step < n and days[j + step].kind == "working":
            nxt = days[j + step]
            if not ((days[j].pm and nxt.am) if step > 0 else (days[j].am and nxt.pm)):
                return False  # a worked half inside the block
            j += step
        k = j + step
        if not (0 <= k < n):
            return False
        edge_ok = ends_on_leave(j) if step > 0 else starts_on_leave(j)
        run_start = k if step > 0 else next((s for s, e in runs if e == k), None)
        return edge_ok and run_start in clean

    out: set[int] = set()
    for s, e in runs:
        if s not in clean:
            continue
        left = s - 1 >= 0 and ends_on_leave(s - 1)
        right = e + 1 < n and starts_on_leave(e + 1)
        if scope == "either_side":
            ok = left or right
        else:
            ok = left and right
            if not ok and scope == "flanked":
                ok = (right and block_reaches_run(e + 1, 1)) or (left and block_reaches_run(s - 1, -1))
        if ok:
            out.update(range(s, e + 1))
    return out


def _halves(from_date: date, to_date: date, from_session: str, to_session: str, d: date) -> tuple[bool, bool]:
    """(morning, afternoon) on leave on day d for a request. A single-day request uses one session."""
    if not (from_date <= d <= to_date):
        return False, False
    if from_date == to_date:
        session = from_session if from_session != "full" else to_session
        return session != "second_half", session != "first_half"
    return not (d == from_date and from_session == "second_half"), not (d == to_date and to_session == "first_half")


def _apply_sandwich(
    db: Session, cache: CalendarCache, ctx: EmployeeContext, breakdown: list[DayPortion], days: Decimal,
    from_date: date, to_date: date, from_session: str, to_session: str,
    exclude_id: int | None, warnings: list[str], scope: str, half: str,
) -> tuple[Decimal, list[DayPortion]]:
    """Sandwich rule on the days around this request, together with the employee's other pending or
    approved leave. An off day is charged to this request only when it is charged WITH this request and
    would not be without it — so a gap between two requests is charged once, to the one that completes it
    (both_sides: the later request; either_side: the first request next to it)."""
    from datetime import timedelta

    lo, hi = from_date - timedelta(days=_SANDWICH_MAX_GAP + 1), to_date + timedelta(days=_SANDWICH_MAX_GAP + 1)
    q = db.query(HrLeaveRequest).filter(
        HrLeaveRequest.profile_id == ctx.pid,
        HrLeaveRequest.status.in_(("pending", "approved")),
        HrLeaveRequest.from_date <= hi,
        HrLeaveRequest.to_date >= lo,
    )
    if exclude_id:
        # Recounting a saved request (approval, edit): only requests made before it count as "already there".
        q = q.filter(HrLeaveRequest.id < exclude_id)
    others = q.all()
    worked = {
        r.attendance_date for r in db.query(HrAttendance).filter(
            HrAttendance.profile_id == ctx.pid,
            HrAttendance.attendance_date.between(lo, hi),
            HrAttendance.source != "leave",
            HrAttendance.status.in_(WORKED_STATUSES),
        ).all()
    }
    dates = [lo + timedelta(days=i) for i in range((hi - lo).days + 1)]
    kinds = [cache.day_kind(ctx, d) for d in dates]
    theirs: list[SandwichDay] = []
    mine: list[SandwichDay] = []
    for d, (kind, _name) in zip(dates, kinds):
        o_am = o_pm = False
        for r in others:
            am, pm = _halves(r.from_date, r.to_date, r.from_session, r.to_session, d)
            o_am, o_pm = o_am or am, o_pm or pm
        t_am, t_pm = _halves(from_date, to_date, from_session, to_session, d) if kind == "working" else (False, False)
        theirs.append(SandwichDay(kind, o_am, o_pm, d in worked))
        mine.append(SandwichDay(kind, o_am or t_am, o_pm or t_pm, d in worked))
    take = sorted(sandwich_charged(mine, scope, half) - sandwich_charged(theirs, scope, half))
    if not take:
        return days, breakdown

    by_date = {p.date: p for p in breakdown}
    added = ZERO
    for i in take:
        d, (kind, name) = dates[i], kinds[i]
        p = by_date.get(d)
        if p is None:
            by_date[d] = DayPortion(date=d, kind=kind, portion=ONE, holiday_name=name)
            added += ONE
        elif p.portion == 0:
            p.portion = ONE
            added += ONE
    # One note per run of charged days.
    runs: list[list[date]] = []
    for i in take:
        if runs and (dates[i] - runs[-1][-1]).days == 1:
            runs[-1].append(dates[i])
        else:
            runs.append([dates[i]])
    for r in runs:
        span = fmt_date(r[0]) if len(r) == 1 else f"{fmt_date(r[0])} to {fmt_date(r[-1])}"
        warnings.append(f"Sandwich rule: {span} ({len(r)} weekly off / holiday day{'s' if len(r) != 1 else ''}) "
                        "next to this leave is counted as leave.")
    return days + added, sorted(by_date.values(), key=lambda p: p.date)


def working_portions(ev_breakdown: list[DayPortion]) -> list[DayPortion]:
    return [p for p in ev_breakdown if p.portion > 0]


# Attendance statuses that mean the person worked (or was on company duty).
WORKED_STATUSES = ("present", "half_day", "on_duty", "work_from_home")


def leave_attendance_conflicts(db: Session, req: HrLeaveRequest, portions: list[DayPortion]) -> list[str]:
    """Days in `portions` that already have a non-leave attendance entry
    saying the person worked. Approving would overwrite those entries (and a
    later cancellation would delete them), so the caller refuses instead.
    A half-day leave next to a present / half-day entry is fine (they worked
    the other half)."""
    by_date = {p.date: p for p in portions}
    if not by_date:
        return []
    rows = (
        db.query(HrAttendance)
        .filter(
            HrAttendance.profile_id == req.profile_id,
            HrAttendance.attendance_date.in_(list(by_date)),
            HrAttendance.source != "leave",
            HrAttendance.status.in_(WORKED_STATUSES),
        )
        .order_by(HrAttendance.attendance_date)
        .all()
    )
    out = []
    for row in rows:
        p = by_date[row.attendance_date]
        if p.portion < ONE and row.status in ("present", "half_day"):
            continue
        out.append(f"{STATUS_LABELS.get(row.status, row.status)} on {fmt_date(row.attendance_date)}")
    return out


def apply_leave_to_attendance(db: Session, req: HrLeaveRequest, leave_type: HrLeaveType, portions: list[DayPortion], actor_id: int | None) -> int:
    """Upsert hr_attendance for each leave day. Returns rows touched."""
    count = 0
    from app.modules.hr.services.period_lock import assert_open

    for p in portions:  # payroll period lock: approving leave rewrites the attendance of those days
        assert_open(db, req.profile_id, p.date)
    for p in portions:
        row = db.query(HrAttendance).filter(HrAttendance.profile_id == req.profile_id, HrAttendance.attendance_date == p.date).first()
        status = "on_leave" if p.portion >= ONE else "half_day"
        remarks = f"{leave_type.code} leave {req.request_no}" + (" (half day)" if p.portion < ONE else "")
        if row is None:
            row = HrAttendance(user_id=req.user_id, profile_id=req.profile_id, attendance_date=p.date)
            db.add(row)
        row.status = status
        row.source = "leave"
        row.remarks = remarks
        if status == "on_leave":
            # A full day of leave has no punches; stale times from an absent/other row would contradict it.
            row.check_in = None
            row.check_out = None
        row.marked_by_id = actor_id
        count += 1
    db.flush()
    return count


def remove_leave_attendance(db: Session, req: HrLeaveRequest) -> int:
    from datetime import timedelta

    # Sandwich days charged to a request may lie just outside its own dates.
    pad = timedelta(days=_SANDWICH_MAX_GAP + 1)
    rows = (
        db.query(HrAttendance)
        .filter(
            HrAttendance.profile_id == req.profile_id,
            HrAttendance.attendance_date >= req.from_date - pad,
            HrAttendance.attendance_date <= req.to_date + pad,
            HrAttendance.source == "leave",
        )
        .all()
    )
    from app.modules.hr.services.period_lock import assert_open

    n = 0
    for row in rows:
        if row.remarks and req.request_no in row.remarks.split():
            assert_open(db, req.profile_id, row.attendance_date)  # payroll period lock
            db.delete(row)
            n += 1
    db.flush()
    return n


def _prorated_quota(quota: Decimal, doj: date | None, year: int) -> Decimal | None:
    """None = employee joins after this year (skip)."""
    if doj is None or doj.year < year:
        return quota
    if doj.year > year:
        return None
    # Joining month counts if joined by the 15th.
    months = 12 - (doj.month - 1) - (0 if doj.day <= 15 else 1)
    raw = quota * Decimal(months) / Decimal(12)
    return (raw * 2).to_integral_value(rounding="ROUND_FLOOR") / 2


def allot_year(
    db: Session,
    year: int,
    actor: User | None,
    leave_type_ids: list[int] | None = None,
    prorate_joiners: bool = True,
) -> dict:
    """Idempotent: re-running sets the same opening/allotted values again;
    `adjusted` and `used` are never touched. actor None = the automatic
    year-start run (tasks/hr_leave_auto_allot.py)."""
    q = db.query(HrLeaveType).filter(HrLeaveType.is_active.is_(True))
    if leave_type_ids:
        q = q.filter(HrLeaveType.id.in_(leave_type_ids))
    types = q.order_by(HrLeaveType.sort_order, HrLeaveType.id).all()
    if not types:
        raise HTTPException(
            status_code=400,
            detail="There are no active leave types to allot. Activate a leave type in HR Masters → Leave Types first.",
        )

    existing = {
        (b.profile_id, b.leave_type_id): b
        for b in db.query(HrLeaveBalance).filter(HrLeaveBalance.year == year, HrLeaveBalance.profile_id.isnot(None)).all()
    }
    previous = {
        (b.profile_id, b.leave_type_id): b
        for b in db.query(HrLeaveBalance).filter(HrLeaveBalance.year == year - 1, HrLeaveBalance.profile_id.isnot(None)).all()
    }
    created = updated = unchanged = skipped_gender = skipped_not_joined = 0
    employees = active_employees(db)
    for user, profile in employees:  # every non-exited HR record, with or without a portal login
        joined = (user.date_of_joining if user is not None else None) or profile.date_of_joining
        for lt in types:
            # gender_restriction is no longer a rule (2026-12-04): every active
            # employee gets the quota; skipped_gender stays 0 in the summary.
            quota = _prorated_quota(Decimal(lt.annual_quota or 0), joined, year) if prorate_joiners else Decimal(lt.annual_quota or 0)
            if quota is None:
                skipped_not_joined += 1
                continue
            carry = None
            if lt.carry_forward:
                prev = previous.get((profile.id, lt.id))
                carry = ZERO
                if prev is not None:
                    carry = max(ZERO, min(Decimal(prev.available), Decimal(lt.max_carry_forward or 0)))
            bal = existing.get((profile.id, lt.id))
            if bal is None:
                if quota == 0 and not carry:
                    continue
                bal = HrLeaveBalance(
                    user_id=profile.user_id, profile_id=profile.id, leave_type_id=lt.id, year=year,
                    opening=carry or ZERO, allotted=quota, adjusted=ZERO, used=ZERO, updated_by_id=actor.id if actor else None,
                )
                db.add(bal)
                created += 1
                continue
            changed = False
            if Decimal(bal.allotted) != quota:
                bal.allotted = quota
                changed = True
            if carry is not None and Decimal(bal.opening) != carry:
                bal.opening = carry
                changed = True
            if changed:
                bal.updated_by_id = actor.id if actor else None
                updated += 1
            else:
                unchanged += 1
    db.flush()
    return {
        "year": year,
        "employees": len(employees),
        "employees_without_login": sum(1 for u, _p in employees if u is None),
        "leave_types": [lt.code for lt in types],
        "created": created,
        "updated": updated,
        "unchanged": unchanged,
        "skipped_gender": skipped_gender,
        "skipped_not_joined": skipped_not_joined,
    }
