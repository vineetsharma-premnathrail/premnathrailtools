"""Probation End Date = Confirmation Date (owner, 2026-12-04): the nightly HR job
confirms everyone whose end date has come; a future date keeps them on probation."""
from datetime import timedelta

from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.main.models.notification import Notification
from app.tasks.hr_reminders import run_hr_reminders
from app.tests.test_cov_hr_support import *  # noqa: F401,F403


def _worker(db, name, end, status="on_probation", employment="active"):
    p = HrEmployeeProfile(full_name=name, employee_code=name[:3].upper() + str(end.day), worker_type="factory",
                          employment_status=employment, probation_status=status, probation_end_date=end)
    db.add(p)
    db.commit()
    return p.id


def test_nightly_job_confirms_on_end_date(db):
    hr = make_user(db, "hr.probation@premnathrail.com", role="admin")
    due = _worker(db, "Ramesh", TODAY)
    past = _worker(db, "Suresh", TODAY - timedelta(days=3))
    future = _worker(db, "Mahesh", TODAY + timedelta(days=5))
    gone = _worker(db, "Dinesh", TODAY - timedelta(days=1), employment="exited")

    result = run_hr_reminders(db, today=TODAY)
    assert result["confirmed"] == 2
    db.expire_all()
    for pid in (due, past):
        p = db.get(HrEmployeeProfile, pid)
        assert p.probation_status == "confirmed" and p.confirmation_date == p.probation_end_date
    assert db.get(HrEmployeeProfile, future).probation_status == "on_probation"
    assert db.get(HrEmployeeProfile, gone).probation_status == "on_probation"  # exited: left alone
    bell = db.query(Notification).filter_by(user_id=hr.id, title="Probation confirmed").one()
    assert "Ramesh" in bell.message and "Suresh" in bell.message and "Mahesh" not in bell.message

    # next night: nothing left to confirm, no second message
    assert run_hr_reminders(db, today=TODAY + timedelta(days=1))["confirmed"] == 0
    assert db.query(Notification).filter_by(user_id=hr.id, title="Probation confirmed").count() == 1


def test_sync_on_save_matches_the_job():
    from datetime import date
    from app.modules.hr.services.employees import sync_probation

    p = HrEmployeeProfile(probation_status="on_probation", probation_end_date=date.today())
    sync_probation(p)
    assert p.probation_status == "confirmed" and p.confirmation_date == date.today()
    p = HrEmployeeProfile(probation_status="confirmed", probation_end_date=date.today() + timedelta(days=30))
    sync_probation(p)
    assert p.probation_status == "on_probation" and p.confirmation_date is None
