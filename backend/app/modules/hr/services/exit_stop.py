"""Attendance stops at the exit (owner, 2026-12-10).

Once an exit is completed the HR record is 'exited' with a date of exit (the
last working day). From the day after it nothing records attendance for that
person any more: machine punches (eSSL / ADMS), punch-log imports, phone
punches, manual and bulk marking and the attendance import all refuse or skip
those days, and punches already stored are not turned into attendance.

Days up to and including the last working day stay open, so HR can still
correct the final weeks. A rehire (a new joining) clears the exit and opens
attendance again.
"""
from __future__ import annotations

from datetime import date

from fastapi import HTTPException

from app.modules.hr.models.employee_profile import HrEmployeeProfile


def attendance_stopped(profile: HrEmployeeProfile | None, d: date) -> bool:
    """True when `d` is after the person's exit: no attendance may be recorded for it."""
    if profile is None or profile.employment_status != "exited":
        return False
    return profile.date_of_exit is None or d > profile.date_of_exit


def stopped_reason(profile: HrEmployeeProfile, who: str) -> str:
    when = profile.date_of_exit.strftime("%d-%m-%Y") if profile.date_of_exit else "an earlier date"
    return (f"{who} exited on {when} (last working day). Attendance is not recorded after that date. "
            "For someone who has come back, HR completes a new Joining under HR > Lifecycle first.")


def ensure_attendance_open(profile: HrEmployeeProfile, d: date, who: str) -> None:
    if attendance_stopped(profile, d):
        raise HTTPException(status_code=409, detail=stopped_reason(profile, who))
