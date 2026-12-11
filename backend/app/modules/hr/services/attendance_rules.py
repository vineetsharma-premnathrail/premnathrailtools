"""Attendance rules applied to punches and to the month register
(HR › Settings › Attendance rules). One company-wide set, like the 'Default'
category of a biometric attendance package. Defaults keep the behaviour
from before these settings existed, so nothing changes until HR turns a rule on.

Where each rule acts:
- grace / early-late counting / OT formula -> services/time_evaluation.py
- ignore last IN, half day for late/early, late-count rule -> services/punches.py (derive_day)
- weekly off / holiday counted absent -> services/attendance.py (day_view)
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

OT_FORMULAS = ("statutory", "total_minus_shift", "late_going", "early_plus_late")
LATE_COUNT_ACTIONS = ("off", "half_day", "absent")
LATE_COUNT_PERIODS = ("month", "week")
LATE_COUNT_AFTER = ("grace", "time")
OFF_DAY_ABSENT_RULES = ("off", "both", "either", "prefix", "suffix")


@dataclass
class AttendanceRules:
    grace_from: str = "shift"          # shift = each shift's own grace time | setting = the two values below
    late_grace: int = 15
    early_grace: int = 15
    count_early_in: bool = True        # worked time starts at the check-in even when before the shift
    count_late_out: bool = True        # worked time runs to the check-out even when after the shift
    ignore_last_in: bool = False       # odd punches ending on an IN: that IN is dropped (missed OUT)
    half_day_late_by: int = 0          # 0 = off
    half_day_early_by: int = 0         # 0 = off
    late_count_action: str = "off"     # every Nth late day of a month becomes half day / absent
    late_count_days: int = 3
    late_count_period: str = "month"   # month | week (Mon–Sun): where the Nth late day is counted
    late_count_after: str = "grace"    # grace = after shift start + grace | time = after late_count_time
    late_count_time: tuple[int, int] = (10, 0)
    off_day_absent: str = "off"        # weekly off / holiday next to absence counted absent
    ot_formula: str = "statutory"

    @classmethod
    def load(cls, db: Session) -> "AttendanceRules":
        from app.modules.hr.settings import get_setting

        d = cls()

        def raw(key: str):
            try:
                return get_setting(db, key)
            except Exception:  # noqa: BLE001 — settings table unavailable: defaults
                return None

        def num(key: str, default: int) -> int:
            v = raw(key)
            try:
                return int(v) if v is not None else default
            except (TypeError, ValueError):
                return default

        def flag(key: str, default: bool) -> bool:
            v = raw(key)
            return default if v is None else bool(v)

        def pick(key: str, default: str, allowed: tuple[str, ...]) -> str:
            v = raw(key)
            return v if v in allowed else default

        return cls(
            grace_from=pick("att_grace_from", d.grace_from, ("shift", "setting")),
            late_grace=num("att_late_grace_minutes", d.late_grace),
            early_grace=num("att_early_grace_minutes", d.early_grace),
            count_early_in=flag("att_count_early_coming", d.count_early_in),
            count_late_out=flag("att_count_late_going", d.count_late_out),
            ignore_last_in=flag("att_ignore_last_in_punch", d.ignore_last_in),
            half_day_late_by=num("att_half_day_late_by_minutes", d.half_day_late_by),
            half_day_early_by=num("att_half_day_early_by_minutes", d.half_day_early_by),
            late_count_action=pick("att_late_count_action", d.late_count_action, LATE_COUNT_ACTIONS),
            late_count_days=max(1, num("att_late_count_days", d.late_count_days)),
            late_count_period=pick("att_late_count_period", d.late_count_period, LATE_COUNT_PERIODS),
            late_count_after=pick("att_late_count_after", d.late_count_after, LATE_COUNT_AFTER),
            late_count_time=_clock(raw("att_late_count_after_time"), d.late_count_time),
            off_day_absent=pick("att_off_day_absent", d.off_day_absent, OFF_DAY_ABSENT_RULES),
            ot_formula=pick("ot_formula", d.ot_formula, OT_FORMULAS),
        )

    def late_period_start(self, d: date) -> date:
        """First day of the period the repeated-late count runs in (week = from Monday)."""
        return d - timedelta(days=d.weekday()) if self.late_count_period == "week" else d.replace(day=1)

    def counts_late(self, check_in_ist: datetime | None, late_minutes: int) -> bool:
        """Does this check-in count for 'Repeated late coming'? late_minutes = after shift start + grace."""
        if self.late_count_after == "time":
            if check_in_ist is None:
                return False
            return (check_in_ist.hour, check_in_ist.minute) > self.late_count_time
        return late_minutes > 0

    def late_count_text(self) -> str:
        when = (f"after {self.late_count_time[0]:02d}:{self.late_count_time[1]:02d}" if self.late_count_after == "time"
                else "after the grace time")
        per = "week" if self.late_count_period == "week" else "month"
        return f"every {self.late_count_days} days late {when} in a {per}"

    def late_grace_for(self, shift) -> int:
        if self.grace_from == "setting":
            return max(self.late_grace, 0)
        return (shift.grace_minutes or 0) if shift is not None else 0

    def early_grace_for(self, shift) -> int:
        if self.grace_from == "setting":
            return max(self.early_grace, 0)
        return (shift.grace_minutes or 0) if shift is not None else 0


def _clock(text, default: tuple[int, int]) -> tuple[int, int]:
    from app.modules.hr.settings import parse_clock

    return parse_clock(text) or default
