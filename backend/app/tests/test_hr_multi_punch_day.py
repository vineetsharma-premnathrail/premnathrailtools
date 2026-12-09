"""2026-12-05 owner: people punch several times a day. The FIRST punch is the
check-in and the LAST punch the check-out, whatever direction machine or
phone gave; and a day is never marked Absent / Half day while it is still
running - the hourly job judges it once the day's window has ended."""
from datetime import date, datetime, timedelta

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import punches as svc
from app.modules.hr.services.calendar import IST
from app.tests.test_cov_hr_support import *  # noqa: F401,F403


def _punch(db, user, when, direction=None, source="biometric"):
    db.add(HrPunch(user_id=user.id, profile_id=pid(db, user), punched_at=when, direction=direction, source=source, status="verified"))
    db.commit()


def _day(db, user, d):
    db.expire_all()
    return db.query(HrAttendance).filter_by(user_id=user.id, attendance_date=d).one()


def test_last_punch_is_check_out_even_after_a_phone_out(db):
    emp = make_user(db, "multi.punch@premnathrail.com")
    make_profile(db, emp, employee_code="1008")
    d = date(2026, 10, 6)  # a past Tuesday: the day is over
    at = lambda h, m: datetime(2026, 10, 6, h, m, tzinfo=IST)  # noqa: E731
    _punch(db, emp, at(9, 2))
    _punch(db, emp, at(13, 0), "out", "gps")   # phone OUT at lunch
    _punch(db, emp, at(13, 40))
    _punch(db, emp, at(18, 10))                # machine, no direction: the real check-out
    svc.derive_days(db, {(emp.id, d)}, None)
    db.commit()
    row = _day(db, emp, d)
    assert row.check_in.astimezone(IST).strftime("%H:%M") == "09:02"
    assert row.check_out.astimezone(IST).strftime("%H:%M") == "18:10"
    assert row.status == "present"


def test_short_day_not_absent_while_running_then_judged_after(db, monkeypatch):
    emp = make_user(db, "short.day@premnathrail.com")
    make_profile(db, emp, employee_code="1009")
    d = date(2026, 10, 6)
    at = lambda h, m: datetime(2026, 10, 6, h, m, tzinfo=IST)  # noqa: E731
    _punch(db, emp, at(14, 52))
    _punch(db, emp, at(15, 10))

    class _Clock(datetime):
        now_value = datetime(2026, 10, 6, 15, 30, tzinfo=IST)

        @classmethod
        def now(cls, tz=None):
            return cls.now_value

    monkeypatch.setattr(svc, "datetime", _Clock)
    svc.derive_days(db, {(emp.id, d)}, None)
    db.commit()
    row = _day(db, emp, d)
    assert row.status == "present" and "in progress" in (row.remarks or "")
    # 2026-12-09 owner: the last punch is the check-out only after the day ends.
    assert row.check_in.astimezone(IST).strftime("%H:%M") == "14:52" and row.check_out is None

    # Next day: the hourly job judges the finished day.
    _Clock.now_value = datetime(2026, 10, 7, 5, 20, tzinfo=IST)  # the day ends at 05:00 (day-start hour)
    monkeypatch.setattr("app.modules.hr.services.calendar.today_ist", lambda: date(2026, 10, 7))
    assert svc.close_finished_days(db) >= 1
    row = _day(db, emp, d)
    assert row.status == "absent" and "below the half-day" in (row.remarks or "")
    assert row.check_out.astimezone(IST) - row.check_in.astimezone(IST) == timedelta(minutes=18)
