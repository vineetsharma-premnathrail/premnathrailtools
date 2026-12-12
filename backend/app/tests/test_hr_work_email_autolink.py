"""Owner, 2026-12-11: a Work Email on an HR record connects it to the portal account with that
email - on save if the account exists, else at the account's first sign-in. No role is granted;
an account that already has a record, or is deactivated, is refused with the reason."""
import pytest
from fastapi import HTTPException

from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.services.workforce_link import auto_link_by_work_email, link_pending_profile
from app.tests.test_cov_hr_support import make_user


def worker(db, name="Ravi", code="3001", **fields):
    p = HrEmployeeProfile(user_id=None, full_name=name, employee_code=code, **{"employment_status": "active", **fields})
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_existing_account_connects_on_save(db):
    acc = make_user(db, "ravi.k@premnathrail.com")
    rec = worker(db, work_email="Ravi.K@premnathrail.com")
    assert auto_link_by_work_email(db, rec, None).id == acc.id
    db.commit()
    db.expire_all()
    rec = db.get(HrEmployeeProfile, rec.id)
    assert rec.user_id == acc.id and rec.portal_access is True
    assert list(db.get(type(acc), acc.id).roles or []) == []  # no role granted


def test_no_account_yet_connects_at_first_sign_in(db):
    rec = worker(db, work_email="new.joiner@premnathrail.com")
    assert auto_link_by_work_email(db, rec, None) is None
    acc = make_user(db, "new.joiner@premnathrail.com")
    assert link_pending_profile(db, acc) is True
    db.commit()
    db.expire_all()
    assert db.get(HrEmployeeProfile, rec.id).user_id == acc.id


def test_account_with_own_record_is_refused(db):
    acc = make_user(db, "taken@premnathrail.com")
    worker(db, "Owner Record", "3002").user_id = acc.id
    db.commit()
    rec = worker(db, "Second", "3003", work_email="taken@premnathrail.com")
    with pytest.raises(HTTPException) as e:
        auto_link_by_work_email(db, rec, None)
    assert e.value.status_code == 409 and "already has its own HR record" in e.value.detail


def test_deactivated_account_is_refused(db):
    acc = make_user(db, "left@premnathrail.com")
    acc.is_active = False
    db.commit()
    rec = worker(db, "Left", "3004", work_email="left@premnathrail.com")
    with pytest.raises(HTTPException) as e:
        auto_link_by_work_email(db, rec, None)
    assert e.value.status_code == 409 and "deactivated" in e.value.detail


def test_exited_record_is_not_connected(db):
    make_user(db, "gone@premnathrail.com")
    rec = worker(db, "Gone", "3005", work_email="gone@premnathrail.com", employment_status="exited")
    assert auto_link_by_work_email(db, rec, None) is None
