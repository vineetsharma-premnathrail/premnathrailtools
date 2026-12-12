"""Automatic annual leave allotment on 1 January (tasks/hr_leave_auto_allot.py)."""
from datetime import date
from decimal import Decimal

import pytest

from app.modules.hr.models.leave import HrLeaveBalance
from app.modules.main.models.module_setting import ModuleSetting
from app.tasks import hr_leave_auto_allot as job
from app.tests.test_cov_hr_support import make_balance, make_leave_type
from app.tests.test_hr_time_on_record_leave import make_profile, make_user  # noqa: F401


class _NoClose:
    """The test session, handed to the job; its close() must not end the test's session."""

    def __init__(self, db):
        self._db = db

    def __getattr__(self, name):
        return getattr(self._db, name)

    def close(self):
        pass


@pytest.fixture
def run(db, monkeypatch):
    monkeypatch.setattr(job, "SessionLocal", lambda: _NoClose(db))

    def _run(on: date):
        monkeypatch.setattr(job, "today_ist", lambda: on)
        return job.auto_allot_leave_year()
    return _run


def _count(db, year):
    db.expire_all()
    return db.query(HrLeaveBalance).filter_by(year=year).count()


def test_new_year_is_allotted_once(db, run):
    old = make_user(db, "auto.old@premnathrail.com", date_of_joining=date(2020, 1, 1))
    make_profile(db, old)
    pl = make_leave_type(db, "PL", "Paid Leave", 21)

    out = run(date(2027, 1, 1))
    assert out and out["balances created"] == 1
    b = db.query(HrLeaveBalance).filter_by(user_id=old.id, leave_type_id=pl.id, year=2027).one()
    assert b.allotted == Decimal("21") and b.updated_by_id is None

    # Next day: the year already has balances, nothing runs again.
    assert run(date(2027, 1, 2)) is None
    assert _count(db, 2027) == 1


def test_skips_when_hr_already_allotted(db, run):
    emp = make_user(db, "auto.hr@premnathrail.com")
    make_profile(db, emp)
    pl = make_leave_type(db, "PL", "Paid Leave", 21)
    make_balance(db, emp, pl, 2027, allotted=5)

    assert run(date(2027, 1, 1)) is None
    db.expire_all()
    assert db.query(HrLeaveBalance).filter_by(year=2027).one().allotted == Decimal("5")


def test_switched_off_in_settings(db, run):
    emp = make_user(db, "auto.off@premnathrail.com")
    make_profile(db, emp)
    make_leave_type(db, "PL", "Paid Leave", 21)
    db.add(ModuleSetting(module_key="hr", key="leave_auto_allot", value=False))
    db.commit()

    assert run(date(2027, 1, 1)) is None
    assert _count(db, 2027) == 0
