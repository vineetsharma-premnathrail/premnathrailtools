"""Hourly: judge attendance days whose window has ended (owner, 2026-12-05).

While a day is still running, punches only mark it Present ("in progress");
Half day / Absent from too few minutes is decided here once the day is over."""
from __future__ import annotations

from app.db.session import SessionLocal
from app.modules.hr.services.punches import close_finished_days


def close_attendance_days() -> int:
    db = SessionLocal()
    try:
        return close_finished_days(db)
    finally:
        db.close()
