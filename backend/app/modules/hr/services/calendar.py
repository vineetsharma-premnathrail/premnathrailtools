"""Working-calendar helpers shared by leave and attendance.

- Dates/times are evaluated in India Standard Time (every plant is in India);
  check-in timestamps are stored timezone-aware.
- Weekly offs come from the employee's plant (Branch.working_days, free
  text such as "Mon-Sat", "Mon–Fri", "Monday to Saturday" or
  "Mon, Tue, Wed, Thu, Fri, Sat"). When it can't be parsed, Sunday is the
  only weekly off.
- Holidays that block a working day are the active *national* and
  *festival* holidays that apply to the employee's plant (plant-specific
  or all-plant). Restricted / optional holidays are taken as leave, so they
  do not reduce leave days and are not auto-marked as holidays.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.holiday import HrHoliday
from app.modules.hr.models.masters import HrShift

IST = ZoneInfo("Asia/Kolkata")

# Holiday types that close the plant for everyone.
BLOCKING_HOLIDAY_TYPES = ("national", "festival")

_DAY_TOKENS = [
    ("mon", 0), ("tue", 1), ("wed", 2), ("thu", 3), ("fri", 4), ("sat", 5), ("sun", 6),
]
_DEFAULT_WORKING = frozenset({0, 1, 2, 3, 4, 5})  # Sunday off


def now_ist() -> datetime:
    return datetime.now(IST)


def today_ist() -> date:
    return now_ist().date()


def _day_index(token: str) -> int | None:
    token = token.strip().lower()[:3]
    for key, idx in _DAY_TOKENS:
        if token == key:
            return idx
    return None


def parse_working_days(text: str | None) -> frozenset[int]:
    """Weekday numbers (Mon=0 … Sun=6) that are working days."""
    if not text or not text.strip():
        return _DEFAULT_WORKING
    s = text.lower().replace("–", "-").replace("—", "-")
    s = re.sub(r"\bto\b|\bthrough\b|\btill\b|\buntil\b", "-", s)
    days: set[int] = set()
    # Ranges first: "mon - sat"
    for a, b in re.findall(r"([a-z]{3,9})\s*-\s*([a-z]{3,9})", s):
        ia, ib = _day_index(a), _day_index(b)
        if ia is None or ib is None:
            continue
        i = ia
        while True:
            days.add(i)
            if i == ib:
                break
            i = (i + 1) % 7
    s_no_ranges = re.sub(r"([a-z]{3,9})\s*-\s*([a-z]{3,9})", " ", s)
    for tok in re.findall(r"[a-z]{3,9}", s_no_ranges):
        idx = _day_index(tok)
        if idx is not None:
            days.add(idx)
    return frozenset(days) if days else _DEFAULT_WORKING


def parse_weekly_off(text: str | None) -> frozenset[int]:
    """Weekday numbers named in a profile's weekly_off ("sun", "sat,sun")."""
    if not text:
        return frozenset()
    return frozenset(i for i in (_day_index(t) for t in re.findall(r"[a-z]{3,9}", text.lower())) if i is not None)


@dataclass
class EmployeeContext:
    """One employee as attendance / leave / roster see them. The person is the
    HR record (`pid` = hr_employee_profiles.id, owner 2026-12-08); `user` is the
    attached portal account, or None for someone with no login. Key every
    per-person read and write on `pid`, never on `user.id`."""
    user: User | None
    profile: HrEmployeeProfile | None
    branch_id: int | None
    department_id: int | None
    department_name: str | None
    gender: str | None
    shift: HrShift | None
    employee_code: str | None
    working_days: frozenset[int]

    @property
    def pid(self) -> int:
        return self.profile.id if self.profile is not None else 0

    @property
    def user_id(self) -> int | None:
        return self.user.id if self.user is not None else None

    @property
    def name(self) -> str:
        return person_name(self.profile, self.user)

    @property
    def email(self) -> str | None:
        return self.user.email if self.user is not None else (self.profile.work_email if self.profile is not None else None)


class CalendarCache:
    """Per-request cache of plant working days and holidays."""

    def __init__(self, db: Session):
        self.db = db
        self._branch_days: dict[int | None, frozenset[int]] = {}
        self._holidays: dict[tuple[int | None, date, date], dict[date, HrHoliday]] = {}
        self._dept_by_name: dict[str, Department] | None = None
        self._depts: dict[int, Department] | None = None
        self._shifts: dict[int, HrShift] | None = None
        # Shift roster rows (models/roster.py) per (profile_id, year, month).
        self._roster: dict[tuple[int, int, int], dict[date, object]] = {}
        self._att_rules = None
        # Stored attendance rows per (profile_id, year, month) — neighbour lookups (Attendance rules).
        self._att_rows: dict[tuple[int, int, int], dict[date, object]] = {}
        # Dates covered by a PENDING leave request, per HR record (leave_pending).
        self._pending_leave: dict[int, set[date]] = {}

    @property
    def att_rules(self):
        """HR › Settings › Attendance rules, loaded once per request."""
        if self._att_rules is None:
            from app.modules.hr.services.attendance_rules import AttendanceRules

            self._att_rules = AttendanceRules.load(self.db)
        return self._att_rules

    def attendance_row(self, profile_id: int, d: date):
        key = (profile_id, d.year, d.month)
        if key not in self._att_rows:
            from app.modules.hr.models.attendance import HrAttendance

            first = date(d.year, d.month, 1)
            nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
            rows = self.db.query(HrAttendance).filter(HrAttendance.profile_id == profile_id,
                                                      HrAttendance.attendance_date >= first,
                                                      HrAttendance.attendance_date < nxt).all()
            self._att_rows[key] = {r.attendance_date: r for r in rows}
        return self._att_rows[key].get(d)


    def prefetch_pending_leave(self, profile_ids) -> None:
        """Load the pending leave requests of many employees (HR record ids) in one query."""
        from app.modules.hr.models.leave import HrLeaveRequest

        ids = [i for i in profile_ids if i and i not in self._pending_leave]
        if not ids:
            return
        for pid in ids:
            self._pending_leave[pid] = set()
        rows = (self.db.query(HrLeaveRequest.profile_id, HrLeaveRequest.from_date, HrLeaveRequest.to_date)
                .filter(HrLeaveRequest.profile_id.in_(ids), HrLeaveRequest.status == "pending").all())
        for pid, start, end in rows:
            if start and end and (end - start).days <= 366:
                self._pending_leave[pid].update(daterange(start, end))

    def leave_pending(self, profile_id: int | None, d: date) -> bool:
        """True when the employee (HR record id) has a pending (not yet approved)
        leave request covering `d` — such a day without attendance is shown as
        'Absent (leave pending)' and counted as absent until it is approved."""
        if not profile_id:
            return False
        if profile_id not in self._pending_leave:
            self.prefetch_pending_leave([profile_id])
        return d in self._pending_leave.get(profile_id, ())

    def working_days(self, branch_id: int | None) -> frozenset[int]:
        if branch_id not in self._branch_days:
            text = None
            if branch_id:
                branch = self.db.get(Branch, branch_id)
                text = branch.working_days if branch else None
            self._branch_days[branch_id] = parse_working_days(text)
        return self._branch_days[branch_id]

    def holidays(self, branch_id: int | None, start: date, end: date) -> dict[date, HrHoliday]:
        """Blocking holidays for a plant in [start, end], keyed by date."""
        key = (branch_id, start, end)
        if key not in self._holidays:
            q = self.db.query(HrHoliday).filter(
                HrHoliday.is_active.is_(True),
                HrHoliday.holiday_type.in_(BLOCKING_HOLIDAY_TYPES),
                HrHoliday.holiday_date >= start,
                HrHoliday.holiday_date <= end,
            )
            if branch_id:
                q = q.filter(or_(HrHoliday.branch_id.is_(None), HrHoliday.branch_id == branch_id))
            else:
                q = q.filter(HrHoliday.branch_id.is_(None))
            self._holidays[key] = {h.holiday_date: h for h in q.all()}
        return self._holidays[key]

    def departments(self) -> dict[int, Department]:
        if self._depts is None:
            self._depts = {d.id: d for d in self.db.query(Department).all()}
            self._dept_by_name = {d.name.strip().lower(): d for d in self._depts.values() if d.name}
        return self._depts

    def department_by_name(self, name: str | None) -> Department | None:
        self.departments()
        if not name:
            return None
        return (self._dept_by_name or {}).get(name.strip().lower())

    def shift(self, shift_id: int | None) -> HrShift | None:
        if not shift_id:
            return None
        if self._shifts is None:
            self._shifts = {s.id: s for s in self.db.query(HrShift).all()}
        return self._shifts.get(shift_id)

    def prefetch_roster(self, profile_ids, start: date, end: date) -> None:
        """Load the roster of many employees (HR record ids) for start..end in one query."""
        from app.modules.hr.models.roster import HrShiftRoster

        ids = [i for i in profile_ids if i]
        if not ids:
            return
        months = set()
        d = date(start.year, start.month, 1)
        while d <= end:
            months.add((d.year, d.month))
            d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        first = date(start.year, start.month, 1)
        last_y, last_m = end.year, end.month
        last = date(last_y + (last_m == 12), last_m % 12 + 1, 1) - timedelta(days=1)
        for uid in ids:
            for y, m in months:
                self._roster.setdefault((uid, y, m), {})
        for r in self.db.query(HrShiftRoster).filter(HrShiftRoster.profile_id.in_(ids), HrShiftRoster.roster_date >= first,
                                                     HrShiftRoster.roster_date <= last).all():
            self._roster[(r.profile_id, r.roster_date.year, r.roster_date.month)][r.roster_date] = r

    def roster_row(self, profile_id: int | None, d: date):
        """The employee's (HR record id) roster row for `d`, or None (no dated plan)."""
        if not profile_id:
            return None
        key = (profile_id, d.year, d.month)
        if key not in self._roster:
            from app.modules.hr.models.roster import HrShiftRoster

            first = date(d.year, d.month, 1)
            last = date(d.year + (d.month == 12), d.month % 12 + 1, 1) - timedelta(days=1)
            rows = self.db.query(HrShiftRoster).filter(HrShiftRoster.profile_id == profile_id, HrShiftRoster.roster_date >= first,
                                                       HrShiftRoster.roster_date <= last).all()
            self._roster[key] = {r.roster_date: r for r in rows}
        return self._roster[key].get(d)

    def shift_on(self, ctx: "EmployeeContext", d: date) -> HrShift | None:
        """Planned shift on `d`: the roster's shift, else the profile's default."""
        r = self.roster_row(ctx.pid, d)
        if r is not None and r.shift_id:
            return self.shift(r.shift_id) or ctx.shift
        return ctx.shift

    def context(self, user: User | None, profile: HrEmployeeProfile | None = None, *, load_profile: bool = True) -> EmployeeContext:
        """Context of one employee. Pass the HR record (`profile`); `user` is its
        attached account or None. With only `user` given, its record is loaded."""
        if profile is None and load_profile and user is not None:
            profile = self.db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == user.id).first()
        if user is None and profile is not None and profile.user_id:
            user = self.db.get(User, profile.user_id)
        branch_id = (profile.branch_id if profile and profile.branch_id else None) or (user.branch_id if user else None)
        dept = None
        if profile and profile.department_id:
            dept = self.departments().get(profile.department_id)
        if dept is None and user is not None:
            dept = self.department_by_name(user.department)
        return EmployeeContext(
            user=user,
            profile=profile,
            branch_id=branch_id,
            department_id=dept.id if dept else None,
            department_name=dept.name if dept else (user.department if user else None),
            gender=((profile.gender or "").strip().lower() or None) if profile else None,
            shift=self.shift(profile.shift_id if profile else None),
            employee_code=profile.employee_code if profile else None,
            # A personal weekly off (staggered offs, Factories Act s.52) replaces the plant's working days.
            working_days=(frozenset(range(7)) - parse_weekly_off(profile.weekly_off)
                          if profile is not None and parse_weekly_off(profile.weekly_off) else self.working_days(branch_id)),
        )

    def day_kind(self, ctx: EmployeeContext, d: date) -> tuple[str, str | None]:
        """('holiday', name) / ('weekly_off', None) / ('working', None)."""
        hol = self.holidays(ctx.branch_id, date(d.year, 1, 1), date(d.year, 12, 31)).get(d)
        if hol:
            return "holiday", hol.name
        # A dated roster overrides the plant's working days (rotating weekly offs).
        r = self.roster_row(ctx.pid, d)
        if r is not None:
            return ("weekly_off", None) if r.is_weekly_off else ("working", None)
        if d.weekday() not in ctx.working_days:
            return "weekly_off", None
        return "working", None


def daterange(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def person_name(profile: HrEmployeeProfile | None, user: User | None) -> str:
    """Display name of an employee: the account's name when one is attached, else the record's."""
    if user is not None and user.name:
        return user.name
    if profile is not None:
        return profile.full_name or profile.employee_code or f"Employee #{profile.id}"
    return "—"


def active_employees(db: Session) -> list[tuple[User | None, HrEmployeeProfile]]:
    """Every HR record that is not exited, with its attached account (or None).

    The HR record is the employee (owner, 2026-12-05 / 2026-12-08): people with
    no portal login are in the register, summary, roster, time evaluation and
    leave allotment too, and a deactivated account does not take an employed
    person out. A Microsoft account without an HR record is not an employee."""
    rows = (
        db.query(HrEmployeeProfile, User)
        .outerjoin(User, HrEmployeeProfile.user_id == User.id)
        .filter(HrEmployeeProfile.employment_status != "exited")
        .all()
    )
    out = [(u, p) for p, u in rows]
    out.sort(key=lambda up: person_name(up[1], up[0]).lower())
    return out


def login_active(user: User | None) -> bool:
    """The person can sign in and act for themself: an attached, active account.
    A record with no account or a deactivated one is handled by HR on their behalf."""
    return user is not None and bool(user.is_active)


def is_own_record(actor: User, profile: HrEmployeeProfile | None) -> bool:
    """True when `profile` is the acting user's own HR record — attached to their
    account, or (no account attached yet) carrying their e-mail as Work Email.
    HR may not mark, enter or approve time for themself (four-eyes). Admins are
    exempt (owner, 2026-12-05); callers check is_admin_user before this."""
    if profile is None or actor is None:
        return False
    if profile.user_id is not None:
        return profile.user_id == actor.id
    mail = (profile.work_email or "").strip().lower()
    return bool(mail) and mail == (actor.email or "").strip().lower()


OWN_RECORD_MSG = ("This is your own HR record. Someone else in HR must enter or approve your own attendance, "
                  "leave and overtime (four-eyes rule).")


def profile_of_user(db: Session, user_id: int) -> HrEmployeeProfile | None:
    """The HR record attached to a portal account (My HR, approvals), or None."""
    return db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == user_id).first()
