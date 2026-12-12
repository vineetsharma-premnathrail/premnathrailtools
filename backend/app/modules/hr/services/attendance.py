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
    if ci and co and co == ci:
        raise HTTPException(
            status_code=400,
            detail=f"Check-out ({check_out.strftime('%H:%M')}) is the same as check-in. Fix one of the two times.",
        )
    if ci and co and co < ci:
        # A check-out earlier than the check-in is the next morning, for every employee (owner, 2026-12-11):
        # e.g. in 19:45, out 04:25 = 8 h 40 min ending the next day. The day stays the check-in day.
        co = co + timedelta(days=1)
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


def early_minutes(check_in: datetime | None, check_out: datetime | None, shift: HrShift | None,
                  grace: int | None = None) -> tuple[int | None, int | None]:
    """(early coming, early leaving) in minutes for one day. Early coming = check-in
    before the shift start (no grace); early leaving = check-out before the shift end
    minus `grace` (None = the shift's own grace). None when the time or the shift is missing."""
    if not shift:
        return None, None
    anchor = (check_in or check_out)
    if anchor is None:
        return None, None
    d = anchor.astimezone(IST).date()
    start = datetime.combine(d, shift.start_time.replace(tzinfo=None)).replace(tzinfo=IST)
    end = datetime.combine(d, shift.end_time.replace(tzinfo=None)).replace(tzinfo=IST)
    if end <= start:  # night shift ends the next morning
        end += timedelta(days=1)
    came = max(0, int((start - check_in.astimezone(IST)).total_seconds() // 60)) if check_in else None
    g = (shift.grace_minutes or 0) if grace is None else grace
    left = max(0, int((end - check_out.astimezone(IST)).total_seconds() // 60) - g) if check_out else None
    return came, left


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
    early_in_minutes: int | None = None    # came before the shift start
    early_out_minutes: int | None = None   # left before the shift end (after grace)
    # No attendance on a working day but a leave request still waiting for
    # approval: counted as absent, labelled "Absent (leave pending)".
    leave_pending: bool = False

    def as_dict(self) -> dict:
        return {
            "date": self.date, "status": self.status, "computed": self.computed, "source": self.source, "id": self.id,
            "check_in": self.check_in, "check_out": self.check_out, "check_in_time": fmt_time(self.check_in),
            "check_out_time": fmt_time(self.check_out), "remarks": self.remarks, "holiday_name": self.holiday_name,
            "day_kind": self.day_kind, "late_minutes": self.late_minutes, "marked_by_id": self.marked_by_id,
            "early_in_minutes": self.early_in_minutes, "early_out_minutes": self.early_out_minutes,
            "leave_pending": self.leave_pending,
            "status_label": LEAVE_PENDING_LABEL if self.leave_pending else STATUS_LABELS.get(self.status or "", None),
        }


def day_view(cache: CalendarCache, ctx: EmployeeContext, d: date, row: HrAttendance | None, today: date | None = None) -> DayView:
    today = today or today_ist()
    kind, hol_name = cache.day_kind(ctx, d)
    if row is not None:
        shift = cache.shift(row.shift_id) or cache.shift_on(ctx, d)
        timed = row.status in ("present", "half_day")
        came, left = early_minutes(row.check_in, row.check_out, shift, cache.att_rules.early_grace_for(shift)) if timed else (None, None)
        return DayView(
            date=d, status=row.status, computed=False, source=row.source, id=row.id, check_in=row.check_in,
            check_out=row.check_out, remarks=row.remarks, holiday_name=hol_name, day_kind=kind, marked_by_id=row.marked_by_id,
            late_minutes=(late_minutes(row.check_in, shift, cache.att_rules.late_grace_for(shift))
                          if timed else None),
            early_in_minutes=came, early_out_minutes=left,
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


# Month grid import (owner, 2026-12-11): one row per employee for a whole month.
# Row 1: employee_code, then the day number over each pair of columns; row 2: check_in / check_out
# under every day; from row 3: the Employee ID in column A and the times. No email column.
# A day with a time is imported as Present; a day with both cells empty is left as it is.
def month_grid_template(year: int, month: int) -> str:
    days = monthrange(year, month)[1]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    head, sub = ["Attendance ID"], [""]
    for d in range(1, days + 1):
        head += [str(d), ""]
        sub += ["check_in", "check_out"]
    w.writerow(head)
    w.writerow(sub)
    w.writerow(["EMP001", "09:05", "17:45"] + [""] * (2 * days - 2))
    return buf.getvalue()


def is_month_grid(content: bytes) -> bool:
    """True when the file is the month grid (row 2 carries check_in / check_out under the days)."""
    rows = _csv_rows(content, limit=2)
    if len(rows) < 2 or not rows[0]:
        return False
    sub = {c.strip().lower() for c in rows[1]}
    return _norm_head(rows[0][0]) in GRID_ID_HEADERS and "check_in" in sub


# Column A's heading: the Employee ID or the machine Attendance ID - both identify the person.
GRID_ID_HEADERS = {"employee_code", "employee_id", "employee id", "attendance_id", "attendance id", "id"}


def _norm_head(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


def _csv_rows(content: bytes, limit: int | None = None) -> list[list[str]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    out: list[list[str]] = []
    for row in csv.reader(io.StringIO(text)):
        out.append([(c or "").strip() for c in row])
        if limit and len(out) >= limit:
            break
    return out


def parse_month_grid(content: bytes, year: int, month: int) -> tuple[list[dict[str, str]], list[dict]]:
    """Month grid -> the day-wise rows the importer already checks (employee_code, date, status,
    check_in, check_out, remarks, _row = the CSV line), plus layout errors."""
    rows = _csv_rows(content)
    days_in_month = monthrange(year, month)[1]
    mname = date(year, month, 1).strftime("%b %Y")
    errors: list[dict] = []
    head, sub = rows[0], rows[1]
    if sub and sub[0].strip().lower() == "check_in":
        sub = [""] + sub  # row 2 typed from column A: shift it under the day numbers
    cols: dict[int, dict[str, int]] = {}  # day -> {"check_in": col, "check_out": col}
    day = 0
    for c in range(1, max(len(head), len(sub))):
        h = head[c] if c < len(head) else ""
        if h:
            if not h.isdigit():
                errors.append({"row": 1, "identifier": h, "message": f"Row 1, column {c + 1}: '{h}' isn't a day number. Row 1 holds 1, 2, 3 … over each check_in / check_out pair — download the template."})
                day = 0
                continue
            day = int(h)
            if not 1 <= day <= days_in_month:
                errors.append({"row": 1, "identifier": h, "message": f"Day {day} doesn't exist in {mname} (it has {days_in_month} days). Pick the right month, or remove that day's columns."})
                day = 0
                continue
        kind = (sub[c] if c < len(sub) else "").strip().lower()
        if day and kind in ("check_in", "check_out"):
            cols.setdefault(day, {})[kind] = c
    if not cols and not errors:
        errors.append({"row": 2, "identifier": "", "message": "No check_in / check_out columns were found under the day numbers. Download the template for the month and copy the times into it."})
    out: list[dict[str, str]] = []
    for line, r in enumerate(rows[2:], start=3):
        if not any(r):
            continue
        code = r[0] if r else ""
        cell = lambda c: r[c] if c is not None and c < len(r) else ""  # noqa: E731
        if not code:
            if any(r[1:]):
                errors.append({"row": line, "identifier": "", "message": f"Row {line} has times but no Employee ID in column A. Fill the Employee ID (e.g. PW189)."})
            continue
        for d in sorted(cols):
            ci, co = cell(cols[d].get("check_in")), cell(cols[d].get("check_out"))
            if not ci and not co:
                continue
            out.append({"employee_code": code, "date": f"{year:04d}-{month:02d}-{d:02d}", "status": "present",
                        "check_in": ci, "check_out": co, "remarks": "", "_row": str(line)})
    return out, errors
