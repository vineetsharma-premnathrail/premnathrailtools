"""Biometric punch import and day evaluation (SAP PT_ERL00 / time events).

Import: rows of (employee_code | email, timestamp | date + time, direction,
device). A punch already stored (same employee record, same minute-exact
timestamp) is a duplicate and skipped. The person is the HR record
(profile_id), with or without a portal login (owner, 2026-12-08).

derive_day(profile, d) builds hr_attendance from the punches inside the day's
shift window (shift start − 4 h … shift end + 6 h; a night shift's window
runs into the next morning; no shift = the calendar day):
- check-in = first IN (or first punch when the device gives no direction),
  check-out = last OUT (or last punch);
- status from worked minutes: >= full-day minutes → present, >= half-day
  minutes → half_day, else absent (HR settings, Time evaluation);
- a repeat within the duplicate window is ignored and reported;
- one punch only → check-in (or check-out) alone, reported as a missing
  punch (time evaluation then shows it as "missing check-out");
- it NEVER overwrites leave, regularization, manual or self check-in rows,
  and it respects the payroll period lock — those days are reported, not changed.
"""
from __future__ import annotations

import io
import logging
import uuid
from dataclasses import dataclass, field
from itertools import islice
from datetime import date, datetime, time, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.import_limits import check_import_bytes
from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import period_lock
from app.modules.hr.services.attendance import parse_date_cell, parse_time_cell, read_csv
from app.modules.hr.services.calendar import IST, CalendarCache, person_name
from app.modules.hr.services.exit_stop import attendance_stopped, stopped_reason
from app.modules.hr.services.time_evaluation import TimeRules, as_ist, early_by, late_by, worked_minutes
from app.modules.main.models.user import User

MAX_ROWS = 100_000
_log = logging.getLogger(__name__)
PROTECTED_SOURCES = ("leave", "regularization", "manual", "self")
PUNCH_TEMPLATE = ("employee_code,email,timestamp,direction,device_id\n"
                  "E001,,2026-11-02 08:55,in,GATE-1\nE001,,2026-11-02 17:41,out,GATE-1\n"
                  ",name@premnathrail.com,02-11-2026 22:04,in,PLANT2\n")
_DT_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M:%S",
               "%d/%m/%Y %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%d.%m.%Y %H:%M")
DIRECTION_ALIASES = {"in": "in", "i": "in", "entry": "in", "0": "in", "checkin": "in", "check-in": "in",
                     "out": "out", "o": "out", "exit": "out", "1": "out", "checkout": "out", "check-out": "out"}


@dataclass
class PunchRules:
    full_day: int = 360
    half_day: int = 240
    dup_window: int = 2
    # Overnight work (owner, 2026-12-05): a day runs from its start to the next
    # day's start, so a 4 AM punch after a 9 AM check-in closes that day.
    day_start_hour: int = 5        # no shift: the day starts at 05:00
    early_in: int = 240            # shift: the day starts 4 h before shift start
    max_day: int = 1200            # first → last punch longer than 20 h = flagged

    @property
    def day_start(self) -> timedelta:
        return timedelta(hours=self.day_start_hour)

    @classmethod
    def load(cls, db: Session) -> "PunchRules":
        from app.modules.hr.settings import get_setting

        def val(key, default):
            try:
                v = get_setting(db, key)
                return int(v) if v is not None else default
            except Exception:  # noqa: BLE001 — settings unavailable: defaults
                return default

        d = cls()
        return cls(full_day=val("punch_full_day_minutes", d.full_day), half_day=val("punch_half_day_minutes", d.half_day),
                   dup_window=val("punch_duplicate_window_minutes", d.dup_window),
                   day_start_hour=val("punch_day_start_hour", d.day_start_hour),
                   early_in=val("punch_early_in_minutes", d.early_in),
                   max_day=val("punch_max_day_minutes", d.max_day))


def parse_timestamp(value) -> datetime | None:
    if isinstance(value, datetime):
        return value.replace(tzinfo=IST) if value.tzinfo is None else value.astimezone(IST)
    value = str(value or "").strip()
    for fmt in _DT_FORMATS:
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=IST)
        except ValueError:
            continue
    return None


def read_rows(filename: str, content: bytes) -> list[dict[str, str]]:
    name = (filename or "").lower()
    check_import_bytes(content, filename)
    if name.endswith(".csv") or name.endswith(".txt"):
        _, rows = read_csv(content)
        return rows[:MAX_ROWS + 1]  # one over the limit is enough for import_punches to refuse it
    if name.endswith(".xlsx"):
        from openpyxl import load_workbook

        try:
            wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception as e:  # noqa: BLE001 — the library's text can carry paths; it goes to the log only
            _log.warning("Punch log '%s' could not be opened as an Excel file: %s: %s", filename, e.__class__.__name__, e)
            raise HTTPException(status_code=400, detail=f"Couldn't open '{filename}' as an Excel file: it may be corrupt, password-protected or not really .xlsx. Open it in Excel, save it again as .xlsx (or export as .csv) and upload that.")
        ws = wb.active
        it = ws.iter_rows(values_only=True)
        header = next(it, None)
        if not header:
            return []
        keys = [str(h or "").strip().lower() for h in header]
        out = []
        for row in islice(it, MAX_ROWS + 1):  # stop reading at MAX_ROWS + 1 sheet rows
            if row is None or all(c in (None, "") for c in row):
                continue
            out.append({k: (v if isinstance(v, (datetime, date, time)) else ("" if v is None else str(v).strip()))
                        for k, v in zip(keys, row)})
        return out
    raise HTTPException(status_code=400, detail=f"'{filename}' isn't a CSV or Excel (.xlsx) file. Export the punch log from the biometric software as CSV or XLSX.")


def _row_timestamp(r: dict) -> datetime | None:
    ts = r.get("timestamp") or r.get("punch_time") or r.get("datetime")
    if ts:
        return parse_timestamp(ts)
    d, t = r.get("date"), r.get("time")
    if isinstance(d, datetime):
        d = d.date()
    if isinstance(d, str):
        d = parse_date_cell(d)
    if isinstance(t, str):
        t = parse_time_cell(t)
        if t == "invalid":
            return None
    if isinstance(d, date) and isinstance(t, time):
        return datetime.combine(d, t.replace(tzinfo=None)).replace(tzinfo=IST)
    return None


@dataclass
class ImportResult:
    batch: str
    total_rows: int = 0
    inserted: int = 0
    duplicates: int = 0
    errors: list[dict] = field(default_factory=list)
    days: set = field(default_factory=set)


def import_punches(db: Session, rows: list[dict], actor: User, *, dry_run: bool, in_scope: set[int] | None) -> ImportResult:
    """`in_scope`: HR record ids the importer may touch (None = all). Rows identify the HR record by
    Employee ID (employee_code) or by email (the account's, or the record's work e-mail)."""
    if len(rows) > MAX_ROWS:
        raise HTTPException(status_code=400, detail=f"The file has {len(rows):,} rows; the limit is {MAX_ROWS:,}. Split it by date range.")
    res = ImportResult(batch=f"PB-{datetime.now(IST):%Y%m%d%H%M%S}-{uuid.uuid4().hex[:4]}", total_rows=len(rows))
    profiles = {p.id: p for p in db.query(HrEmployeeProfile).all()}
    accounts = {u.id: u for u in db.query(User).filter(User.id.in_({p.user_id for p in profiles.values() if p.user_id} or {-1})).all()}
    by_code = {p.employee_code.strip().lower(): p.id for p in profiles.values() if p.employee_code}
    by_email: dict[str, int] = {}
    for p in profiles.values():
        if p.work_email:
            by_email[p.work_email.strip().lower()] = p.id
    for p in profiles.values():
        acc = accounts.get(p.user_id) if p.user_id else None
        if acc is not None and acc.email:
            by_email[acc.email.strip().lower()] = p.id  # the account's e-mail wins over a work e-mail
    seen: set[tuple[int, datetime]] = set()
    for idx, r in enumerate(rows, start=2):
        code = str(r.get("employee_code") or r.get("emp_code") or r.get("code") or "").strip()
        email = str(r.get("email") or "").strip().lower()
        ident = code or email

        def err(msg):
            res.errors.append({"row": idx, "identifier": ident, "message": msg})

        prof = None
        if code:
            prof = profiles.get(by_code.get(code.lower()) or 0)
            if prof is None:
                err(f"Employee ID '{code}' is not an HR record. Check it against HR > Employees, or add the employee there first.")
                continue
        elif email:
            prof = profiles.get(by_email.get(email) or 0)
            if prof is None:
                err(f"No HR employee record has the email '{email}'. Use the Employee ID, or add the employee under HR > Employees.")
                continue
        else:
            err("employee_code and email are both empty. Fill one of them.")
            continue
        pid = prof.id
        if in_scope is not None and pid not in in_scope:
            err(f"{person_name(prof, accounts.get(prof.user_id) if prof.user_id else None)} is outside your HR data access. Remove the row, or ask an admin to widen it in Organization › Role & Permissions.")
            continue
        ts = _row_timestamp(r)
        if ts is None:
            err(f"Timestamp '{r.get('timestamp') or ((r.get('date') or '') and str(r.get('date')) + ' ' + str(r.get('time') or ''))}' isn't valid. Use YYYY-MM-DD HH:MM or DD-MM-YYYY HH:MM (24-hour).")
            continue
        raw_dir = str(r.get("direction") or r.get("in_out") or "").strip().lower()
        direction = DIRECTION_ALIASES.get(raw_dir) if raw_dir else None
        if raw_dir and direction is None:
            err(f"Direction '{raw_dir}' isn't recognised. Use in / out (or leave it blank when the device doesn't record it).")
            continue
        ts = ts.replace(second=0, microsecond=0)
        if attendance_stopped(prof, ts.astimezone(IST).date()):
            err(stopped_reason(prof, person_name(prof, accounts.get(prof.user_id) if prof.user_id else None)) + " Remove the row.")
            continue
        key = (pid, ts)
        if key in seen or db.query(HrPunch.id).filter(HrPunch.profile_id == pid, HrPunch.punched_at == ts).first():
            res.duplicates += 1
            continue
        seen.add(key)
        res.inserted += 1
        res.days.add((pid, ts.date()))
        res.days.add((pid, ts.date() - timedelta(days=1)))  # may close a night shift that began the day before
        if not dry_run:
            db.add(HrPunch(profile_id=pid, user_id=prof.user_id, punched_at=ts, direction=direction,
                           device_id=str(r.get("device_id") or r.get("device") or "").strip() or None,
                           source="biometric", import_batch=res.batch, created_by_id=actor.id))
    if not dry_run:
        db.flush()
    return res


def _day_anchor(d: date, shift, rules: PunchRules) -> datetime:
    """When day d starts for punches: `early_in` minutes before the shift
    start, or the day-start hour when the employee has no shift."""
    if shift is None:
        return datetime.combine(d, time(0, 0)).replace(tzinfo=IST) + rules.day_start
    s = datetime.combine(d, shift.start_time.replace(tzinfo=None)).replace(tzinfo=IST)
    return s - timedelta(minutes=max(rules.early_in, 0))


def _window(d: date, shift, next_shift, rules: PunchRules) -> tuple[datetime, datetime]:
    """Day d owns the punches from its start up to the NEXT day's start, so
    the windows touch: a punch is never in two days or in none. A 9:00 shift
    (start 05:00) keeps a 04:00 punch of the next morning as its check-out;
    a 09:00 punch the next morning opens the next day."""
    start = _day_anchor(d, shift, rules)
    end = _day_anchor(d + timedelta(days=1), next_shift, rules)
    if end - start < timedelta(hours=12):  # odd roster change (e.g. night → early morning): keep a sane day
        end = start + timedelta(hours=24)
    return start, end


@dataclass
class DayResult:
    profile_id: int         # the HR record (the person)
    date: date
    action: str            # created / updated / skipped / none
    status: str | None = None
    exceptions: list[str] = field(default_factory=list)
    user_id: int | None = None   # the account attached to the record (None = no portal login)


def derive_day(db: Session, cache: CalendarCache, profile: HrEmployeeProfile, d: date, rules: PunchRules, trules: TimeRules,
               actor: User | None) -> DayResult:
    pid = profile.id
    if attendance_stopped(profile, d):
        # After the exit no attendance is built, even from punches already stored.
        return DayResult(profile_id=pid, user_id=profile.user_id, date=d, action="skipped",
                         exceptions=["Employee exited before this day — attendance is no longer recorded."])
    ctx = cache.context(None, profile)
    shift = cache.shift_on(ctx, d)
    w_start, w_end = _window(d, shift, cache.shift_on(ctx, d + timedelta(days=1)), rules)
    # Only verified punches count: a phone punch outside every punch location
    # waits for the manager ('pending') and a rejected one never counts.
    punches = (db.query(HrPunch).filter(HrPunch.profile_id == pid, HrPunch.punched_at >= w_start, HrPunch.punched_at < w_end,
                                        HrPunch.status == "verified")
               .order_by(HrPunch.punched_at.asc()).all())
    res = DayResult(profile_id=pid, user_id=profile.user_id, date=d, action="none")
    if not punches:
        # An entry built from punches that now belong to the day before (an
        # overnight check-out, before the day-start rule) is removed.
        stale = db.query(HrAttendance).filter(HrAttendance.profile_id == pid, HrAttendance.attendance_date == d,
                                              HrAttendance.source == "import").first()
        if stale is not None and not period_lock.is_locked(db, pid, d):
            db.delete(stale)
            res.action = "removed"
        return res
    # Debounce double swipes.
    kept: list[HrPunch] = []
    for p in punches:
        if kept and (as_ist(p.punched_at) - as_ist(kept[-1].punched_at)) < timedelta(minutes=max(rules.dup_window, 0) or 0) \
                and (p.direction == kept[-1].direction or p.direction is None or kept[-1].direction is None):
            res.exceptions.append(f"Duplicate punch at {as_ist(p.punched_at):%H:%M} ignored (within {rules.dup_window} min of the previous).")
            continue
        kept.append(p)
    # People punch several times a day (owner, 2026-12-05): the FIRST punch of
    # the day is the check-in and the LAST punch is the check-out, whatever
    # direction the machine or phone gave them.
    # A day is judged (Absent / Half day / missing OUT) only once its window is
    # over; until then a short day is just "in progress", never Absent.
    day_open = datetime.now(IST) < w_end
    att = trules.att
    if (att.ignore_last_in and not day_open and len(kept) >= 3 and len(kept) % 2 == 1
            and kept[-1].direction == "in"):
        dropped = kept.pop()
        res.exceptions.append(f"Last IN punch at {as_ist(dropped.punched_at):%H:%M} ignored — its OUT punch is missing "
                              "(HR › Settings › Attendance rules).")
    ci_t = as_ist(kept[0].punched_at)
    # The check-out is the day's LAST punch, so it is known only once the day is
    # over (owner, 2026-12-09): while the day is open only the check-in shows;
    # the hourly close job (close_finished_days) then sets the last punch as OUT.
    co_t = as_ist(kept[-1].punched_at) if len(kept) > 1 and not day_open else None
    if not co_t and not day_open:
        res.exceptions.append("Missing OUT punch — only one punch was recorded. Regularize the day or add the punch.")
    if co_t and (co_t - ci_t) > timedelta(minutes=rules.max_day):
        res.exceptions.append(
            f"{(co_t - ci_t).total_seconds() / 3600:.1f} h between the first punch ({ci_t:%d-%m %H:%M}) and the last "
            f"({co_t:%d-%m %H:%M}) — longer than the {rules.max_day // 60} h limit, so an OUT punch is probably missing. "
            "Check the day and regularize it if needed.")

    row = db.query(HrAttendance).filter(HrAttendance.profile_id == pid, HrAttendance.attendance_date == d).first()
    if row is not None and row.source in PROTECTED_SOURCES:
        res.action = "skipped"
        res.exceptions.append(f"Kept the existing {row.source} entry ({row.status}); punches don't overwrite it.")
        return res
    if period_lock.is_locked(db, pid, d):
        res.action = "skipped"
        res.exceptions.append("The month is locked for payroll for this plant — the day wasn't changed.")
        return res
    kind, _ = cache.day_kind(ctx, d)
    worked = worked_minutes(ci_t, co_t, trules, shift, d) if ci_t and co_t else None
    if worked is None:
        status = "present"  # one punch: present, flagged; time evaluation reports the missing punch
        if day_open:
            res.exceptions.append("Day in progress — the last punch becomes the check-out after the day ends.")
    elif kind != "working":
        status = "present"
    elif day_open:
        status = "present"
        res.exceptions.append("Day in progress — Absent / Half day is decided after the day ends.")
    elif worked >= rules.full_day:
        status = "present"
    elif worked >= rules.half_day:
        status = "half_day"
    else:
        status = "absent"
        res.exceptions.append(f"Only {worked} minutes between the first IN and last OUT — marked Absent (below the half-day {rules.half_day} min).")
    if worked is not None and kind == "working" and not day_open and shift is not None:
        status = _late_early_rules(db, cache, ctx, profile, d, shift, ci_t, co_t, status, trules, res)
    created = row is None
    if created:
        row = HrAttendance(profile_id=pid, user_id=profile.user_id, attendance_date=d)
        db.add(row)
    row.status = status
    row.source = "import"
    row.check_in = ci_t
    row.check_out = co_t
    row.shift_id = shift.id if shift else None
    row.marked_by_id = actor.id if actor else None  # None = machine push (services/biometric.py)
    label = "Phone punches" if all(p.source == "gps" for p in kept) else "Biometric punches"
    row.remarks = (label + (": " + " ".join(res.exceptions) if res.exceptions else ""))[:1000]
    res.action = "created" if created else "updated"
    res.status = status
    return res


def _late_early_rules(db: Session, cache: CalendarCache, ctx, profile: HrEmployeeProfile, d: date, shift, ci_t, co_t,
                      status: str, trules: TimeRules, res: DayResult) -> str:
    """Attendance rules on a judged working day: half day when late / early by
    X minutes, and every Nth late day of the month half day / absent."""
    att = trules.att
    if status == "absent":
        return status
    late = late_by(ci_t, shift, d, trules)
    early = early_by(co_t, shift, d, trules)
    if status == "present" and att.half_day_late_by > 0 and late >= att.half_day_late_by:
        status = "half_day"
        res.exceptions.append(f"Late by {late} min (half day from {att.half_day_late_by} min) — marked Half day.")
    if status == "present" and att.half_day_early_by > 0 and early >= att.half_day_early_by:
        status = "half_day"
        res.exceptions.append(f"Left {early} min early (half day from {att.half_day_early_by} min) — marked Half day.")
    if att.late_count_action != "off" and att.counts_late(as_ist(ci_t), late):
        n = 1 + _late_days_before(db, cache, ctx, profile.id, d, trules)
        if n % att.late_count_days == 0:
            target = att.late_count_action
            if target == "absent" or status == "present":
                status = target
            per = "week" if att.late_count_period == "week" else "month"
            res.exceptions.append(f"Late day {n} of the {per} (rule: {att.late_count_text()} = "
                                  f"{'Absent' if target == 'absent' else 'Half day'}) — marked "
                                  f"{'Absent' if status == 'absent' else 'Half day'}.")
    return status


def _late_days_before(db: Session, cache: CalendarCache, ctx, pid: int, d: date, trules: TimeRules) -> int:
    """Days of d's week / month (Attendance rules) before d whose check-in counts as late for the rule."""
    att = trules.att
    first = att.late_period_start(d)
    rows = (db.query(HrAttendance)
            .filter(HrAttendance.profile_id == pid, HrAttendance.attendance_date >= first, HrAttendance.attendance_date < d,
                    HrAttendance.check_in.isnot(None), HrAttendance.status.in_(("present", "half_day", "absent")))
            .all())
    n = 0
    for r in rows:
        if cache.day_kind(ctx, r.attendance_date)[0] != "working":
            continue
        sh = cache.shift(r.shift_id) or cache.shift_on(ctx, r.attendance_date)
        if att.counts_late(as_ist(r.check_in), late_by(r.check_in, sh, r.attendance_date, trules)):
            n += 1
    return n


def derive_days(db: Session, pairs, actor: User | None) -> list[DayResult]:
    """Re-build attendance for (HR record id, date) pairs."""
    cache = CalendarCache(db)
    rules, trules = PunchRules.load(db), TimeRules.load(db)
    out = []
    for pid, d in sorted(pairs):
        prof = db.get(HrEmployeeProfile, pid)
        if prof is None:
            continue
        r = derive_day(db, cache, prof, d, rules, trules, actor)
        if r.action != "none":
            out.append(r)
    db.flush()
    return out


def close_finished_days(db: Session) -> int:
    """Hourly job: judge the days whose window has ended since the last punch
    (a short day becomes Half day / Absent only then). Re-derives the last
    three days of everyone who punched in them; derive_day keeps protected
    entries (leave, HR marks, corrections) and locked months untouched."""

    from app.modules.hr.services.calendar import today_ist

    today = today_ist()
    since = datetime.combine(today - timedelta(days=3), time(0, 0)).replace(tzinfo=IST)
    pids = [r[0] for r in db.query(HrPunch.profile_id).filter(HrPunch.punched_at >= since, HrPunch.status == "verified",
                                                              HrPunch.profile_id.isnot(None)).distinct().all()]
    pairs = {(pid, today - timedelta(days=k)) for pid in pids for k in (1, 2)}
    changed = sum(1 for r in derive_days(db, pairs, None) if r.action in ("created", "updated"))
    db.commit()
    return changed
