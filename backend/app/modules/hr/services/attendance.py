"""Attendance helpers: upserts, computed day statuses, late detection,
monthly summaries and CSV import parsing.

A day with no hr_attendance row is shown with a *computed* status:
'holiday' / 'weekly_off' from the plant calendar, 'unmarked' for a past or
current working day, and None for a future working day. Computed statuses
are never written to the table."""
from __future__ import annotations

import csv
import io
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.hr.models.attendance import ATTENDANCE_STATUSES, HrAttendance
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.masters import HrShift
from app.modules.hr.services.calendar import IST, CalendarCache, EmployeeContext, daterange, profile_of_user, today_ist

# Shown when a signed-in account has no HR employee record (My HR attendance, check-in, corrections).
NO_RECORD_MSG = (
    "No HR employee record is attached to your account, so there is nothing to show here. Ask HR to attach your "
    "account to your employee record (Organization > Users > your name > Link HR employee)."
)


def my_record(db: Session, user) -> HrEmployeeProfile:
    """The HR record of the signed-in account (the person attendance is kept on), or 404 with the fix."""
    profile = profile_of_user(db, user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail=NO_RECORD_MSG)
    return profile

STATUS_LABELS = {
    "present": "Present", "absent": "Absent", "half_day": "Half day", "on_leave": "On leave",
    "holiday": "Holiday", "weekly_off": "Weekly off", "on_duty": "On duty", "work_from_home": "Work from home",
    "unmarked": "Not marked",
}

STATUS_ALIASES = {
    "p": "present", "present": "present",
    "a": "absent", "ab": "absent", "absent": "absent",
    "hd": "half_day", "half": "half_day", "half day": "half_day", "half_day": "half_day", "halfday": "half_day",
    "l": "on_leave", "leave": "on_leave", "on leave": "on_leave", "on_leave": "on_leave",
    "h": "holiday", "holiday": "holiday",
    "wo": "weekly_off", "off": "weekly_off", "weekly off": "weekly_off", "weekly_off": "weekly_off",
    "od": "on_duty", "on duty": "on_duty", "on_duty": "on_duty",
    "wfh": "work_from_home", "work from home": "work_from_home", "work_from_home": "work_from_home",
}

LEAVE_PENDING_LABEL = "Absent (leave pending)"

SUMMARY_KEYS = ("present", "absent","half_day", "on_leave", "holiday", "weekly_off", "on_duty", "work_from_home", "unmarked")


def month_bounds(year: int, month: int) -> tuple[date, date]:
    if not (1 <= month <= 12):
        raise HTTPException(status_code=400, detail=f"Month must be 1–12, got {month}. Pick a month from the list.")
    return date(year, month, 1), date(year, month, monthrange(year, month)[1])


def combine_ist(d: date, t: time | None) -> datetime | None:
    if t is None:
        return None
    return datetime.combine(d, t.replace(tzinfo=None)).replace(tzinfo=IST)


def resolve_check_times(d: date, check_in: time | None, check_out: time | None, shift: HrShift | None) -> tuple[datetime | None, datetime | None]:
    ci = combine_ist(d, check_in)
    co = combine_ist(d, check_out)
    if ci and co and co <= ci:
        if shift and shift.is_night:
            co = co + timedelta(days=1)
        else:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Check-out ({check_out.strftime('%H:%M')}) is not after check-in ({check_in.strftime('%H:%M')}). "
                    "Fix the times — for a night shift, assign the employee a night shift in their profile."
                ),
            )
    return ci, co


def late_minutes(check_in: datetime | None, shift: HrShift | None, grace: int | None = None) -> int | None:
    """Minutes after (shift start + grace). None when there is no check-in or
    no shift; 0 when on time. grace None = the shift's own grace time."""
    if not check_in or not shift:
        return None
    local = check_in.astimezone(IST)
    start = datetime.combine(local.date(), shift.start_time).replace(tzinfo=IST)
    diff = (local - start).total_seconds() / 60 - (shift.grace_minutes or 0 if grace is None else grace)
    return max(0, int(diff))


def fmt_time(dt: datetime | None) -> str | None:
    return dt.astimezone(IST).strftime("%H:%M") if dt else None


def upsert_attendance(
    db: Session,
    *,
    profile_id: int,
    attendance_date: date,
    status: str,
    source: str,
    actor_id: int | None,
    check_in: datetime | None = None,
    check_out: datetime | None = None,
    remarks: str | None = None,
    shift_id: int | None = None,
    keep_times: bool = False,
    user_id: int | None = None,
) -> tuple[HrAttendance, bool]:
    """Returns (row, created). The person is the HR record (`profile_id`); `user_id`
    is the account attached to it (looked up when not given, None for no-login people)."""
    if status not in ATTENDANCE_STATUSES:
        raise HTTPException(status_code=400, detail=f"Unknown attendance status '{status}'. Use one of: {', '.join(ATTENDANCE_STATUSES)}.")
    from app.modules.hr.services.period_lock import assert_open

    assert_open(db, profile_id, attendance_date)  # payroll period lock (models/attendance_period.py)
    row = db.query(HrAttendance).filter(HrAttendance.profile_id == profile_id, HrAttendance.attendance_date == attendance_date).first()
    created = row is None
    if created:
        if user_id is None:
            prof = db.get(HrEmployeeProfile, profile_id)
            user_id = prof.user_id if prof is not None else None
        row = HrAttendance(profile_id=profile_id, user_id=user_id, attendance_date=attendance_date)
        db.add(row)
    row.status = status
    row.source = source
    row.marked_by_id = actor_id
    if not keep_times or check_in is not None:
        row.check_in = check_in
    if not keep_times or check_out is not None:
        row.check_out = check_out
    if remarks is not None:
        row.remarks = remarks or None
    if shift_id is not None:
        row.shift_id = shift_id
    return row, created


@dataclass
class DayView:
    date: date
    status: str | None
    computed: bool
    source: str | None = None
    id: int | None = None
    check_in: datetime | None = None
    check_out: datetime | None = None
    remarks: str | None = None
    holiday_name: str | None = None
    day_kind: str = "working"
    late_minutes: int | None = None
    marked_by_id: int | None = None  # creator of the stored row (delete = own entries only)
    # No attendance on a working day but a leave request still waiting for
    # approval: counted as absent, labelled "Absent (leave pending)".
    leave_pending: bool = False

    def as_dict(self) -> dict:
        return {
            "date": self.date, "status": self.status, "computed": self.computed, "source": self.source, "id": self.id,
            "check_in": self.check_in, "check_out": self.check_out, "check_in_time": fmt_time(self.check_in),
            "check_out_time": fmt_time(self.check_out), "remarks": self.remarks, "holiday_name": self.holiday_name,
            "day_kind": self.day_kind, "late_minutes": self.late_minutes, "marked_by_id": self.marked_by_id,
            "leave_pending": self.leave_pending,
            "status_label": LEAVE_PENDING_LABEL if self.leave_pending else STATUS_LABELS.get(self.status or "", None),
        }


def day_view(cache: CalendarCache, ctx: EmployeeContext, d: date, row: HrAttendance | None, today: date | None = None) -> DayView:
    today = today or today_ist()
    kind, hol_name = cache.day_kind(ctx, d)
    if row is not None:
        shift = cache.shift(row.shift_id) or cache.shift_on(ctx, d)
        return DayView(
            date=d, status=row.status, computed=False, source=row.source, id=row.id, check_in=row.check_in,
            check_out=row.check_out, remarks=row.remarks, holiday_name=hol_name, day_kind=kind, marked_by_id=row.marked_by_id,
            late_minutes=(late_minutes(row.check_in, shift, cache.att_rules.late_grace_for(shift))
                          if row.status in ("present", "half_day") else None),
        )
    if kind in ("holiday", "weekly_off") and off_day_absent(cache, ctx, d, today):
        what = "Holiday" if kind == "holiday" else "Weekly off"
        return DayView(date=d, status="absent", computed=True, holiday_name=hol_name, day_kind=kind,
                       remarks=f"{what} counted as absent — absent next to it (HR › Settings › Attendance rules).")
    if kind == "holiday":
        return DayView(date=d, status="holiday", computed=True, holiday_name=hol_name, day_kind=kind)
    if kind == "weekly_off":
        return DayView(date=d, status="weekly_off", computed=True, day_kind=kind)
    if d <= today and cache.leave_pending(ctx.pid, d):
        return DayView(date=d, status="absent", computed=True, day_kind=kind, leave_pending=True)
    return DayView(date=d, status="unmarked" if d <= today else None, computed=True, day_kind=kind)


def _absent_on(cache: CalendarCache, ctx: EmployeeContext, d: date, step: int, today: date) -> bool:
    """Was the employee absent on the nearest working day before (step -1) /
    after (step 1) d? A past working day with no attendance counts as absent;
    a day still to come never does."""
    nd = d
    for _ in range(21):
        nd += timedelta(days=step)
        if cache.day_kind(ctx, nd)[0] == "working":
            break
    else:
        return False
    if nd >= today:  # today is not judged yet
        return False
    row = cache.attendance_row(ctx.pid, nd)
    if row is None:
        # Nothing recorded: absent only once the person had joined.
        joined = (ctx.user.date_of_joining if ctx.user is not None else None) or \
            (ctx.profile.date_of_joining if ctx.profile is not None else None)
        return joined is not None and nd >= joined
    return row.status == "absent"


def off_day_absent(cache: CalendarCache, ctx: EmployeeContext, d: date, today: date) -> bool:
    """Attendance rules › 'Weekly off and holiday counted absent'."""
    rule = cache.att_rules.off_day_absent
    if rule == "off" or ctx.pid == 0 or d >= today:
        return False
    if rule == "prefix":
        return _absent_on(cache, ctx, d, -1, today)
    if rule == "suffix":
        return _absent_on(cache, ctx, d, 1, today)
    before = _absent_on(cache, ctx, d, -1, today)
    if rule == "either" and before:
        return True
    if rule == "both" and not before:
        return False
    return _absent_on(cache, ctx, d, 1, today)


def rows_for(db: Session, profile_ids: list[int], start: date, end: date) -> dict[tuple[int, date], HrAttendance]:
    """Stored attendance rows keyed (HR record id, date)."""
    if not profile_ids:
        return {}
    rows = (
        db.query(HrAttendance)
        .filter(HrAttendance.profile_id.in_(profile_ids), HrAttendance.attendance_date >= start, HrAttendance.attendance_date <= end)
        .all()
    )
    return {(r.profile_id, r.attendance_date): r for r in rows}


def month_days(cache: CalendarCache, ctx: EmployeeContext, start: date, end: date, rows: dict[tuple[int, date], HrAttendance]) -> list[DayView]:
    today = today_ist()
    return [day_view(cache, ctx, d, rows.get((ctx.pid, d)), today) for d in daterange(start, end)]


def summarize(days: list[DayView]) -> dict:
    counts = {k: 0 for k in SUMMARY_KEYS}
    late = 0
    for v in days:
        if v.status in counts:
            counts[v.status] += 1
        if v.late_minutes and v.late_minutes > 0:
            late += 1
    counts["late_days"] = late
    counts["present_equivalent"] = counts["present"] + counts["on_duty"] + counts["work_from_home"] + 0.5 * counts["half_day"]
    return counts


# ─────────────────────────── CSV import ───────────────────────────
_DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y", "%Y/%m/%d")
_TIME_FORMATS = ("%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M%p")


def parse_date_cell(value: str) -> date | None:
    value = (value or "").strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def parse_time_cell(value: str) -> time | None | str:
    """time, None for empty, or 'invalid'."""
    value = (value or "").strip()
    if not value:
        return None
    for fmt in _TIME_FORMATS:
        try:
            return datetime.strptime(value.upper(), fmt).time()
        except ValueError:
            continue
    return "invalid"


def read_csv(content: bytes) -> tuple[list[str], list[dict[str, str]]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    reader = csv.DictReader(io.StringIO(text))
    headers = [(h or "").strip().lower() for h in (reader.fieldnames or [])]
    rows = []
    for raw in reader:
        rows.append({(k or "").strip().lower(): (v or "").strip() if isinstance(v, str) else "" for k, v in raw.items()})
    return headers, rows


IMPORT_TEMPLATE = "email,employee_code,date,status,check_in,check_out,remarks\nname@premnathrail.com,,2026-09-01,present,09:05,17:45,\n,EMP001,01-09-2026,absent,,,Uninformed\n"
