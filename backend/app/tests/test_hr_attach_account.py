"""Admin attaches a Microsoft (portal) account to an HR record that has none
(owner, 2026-12-05). Only a portal admin; never automatic; no role granted;
guards for taken / deactivated accounts and records that already have one."""
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.tests.test_cov_hr_support import *  # noqa: F401,F403

E = f"{HR}/employees"


def worker(db, name="Vineet", code="1009", **fields):
    p = HrEmployeeProfile(user_id=None, full_name=name, employee_code=code, employment_status="active", **fields)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_admin_attaches_account_to_record(client, db):
    admin = make_user(db, "boss.admin@premnathrail.com", role="admin")
    acc = make_user(db, "vineet.s@premnathrail.com")
    rec = worker(db)

    listed = client.get(f"{E}/linkable-records", headers=hdr(admin))
    assert listed.status_code == 200, listed.text
    assert rec.id in {a["id"] for a in listed.json()}
    assert client.get(f"{E}/by-account/{acc.id}/record", headers=hdr(admin)).json() is None

    r = client.post(f"{E}/workers/{rec.id}/account", json={"user_id": acc.id}, headers=hdr(admin))
    assert r.status_code == 200, r.text
    db.expire_all()
    rec = db.get(HrEmployeeProfile, rec.id)
    assert rec.user_id == acc.id and rec.portal_access is True
    assert list(db.get(type(acc), acc.id).roles or []) == []  # no role granted

    # Now linked: shown on the account, gone from the picker, a second attach is refused.
    assert client.get(f"{E}/by-account/{acc.id}/record", headers=hdr(admin)).json()["id"] == rec.id
    assert rec.id not in {a["id"] for a in client.get(f"{E}/linkable-records", headers=hdr(admin)).json()}
    other = worker(db, "Someone", "2001")
    r = client.post(f"{E}/workers/{other.id}/account", json={"user_id": acc.id}, headers=hdr(admin))
    assert r.status_code == 409 and "already has its own HR record" in r.json()["detail"]


def test_only_admin_attaches(client, db):
    hr = make_user(db, "hr.only@premnathrail.com")
    acc = make_user(db, "someone@premnathrail.com")
    rec = worker(db)
    r = client.post(f"{E}/workers/{rec.id}/account", json={"user_id": acc.id}, headers=hdr(hr))
    assert r.status_code == 403 and "Only a portal admin" in r.json()["detail"]
    assert client.get(f"{E}/linkable-records", headers=hdr(hr)).status_code == 403
    db.expire_all()
    assert db.get(HrEmployeeProfile, rec.id).user_id is None


def test_attach_guards(client, db):
    admin = make_user(db, "boss2.admin@premnathrail.com", role="admin")
    off = make_user(db, "left.company@premnathrail.com")
    off.is_active = False
    db.commit()
    rec = worker(db)
    r = client.post(f"{E}/workers/{rec.id}/account", json={"user_id": off.id}, headers=hdr(admin))
    assert r.status_code == 409 and "deactivated" in r.json()["detail"]

    acc = make_user(db, "fresh.one@premnathrail.com")
    exited = worker(db, "Gone", "3001")
    exited.employment_status = "exited"
    db.commit()
    r = client.post(f"{E}/workers/{exited.id}/account", json={"user_id": acc.id}, headers=hdr(admin))
    assert r.status_code == 409 and "Exited" in r.json()["detail"]


def test_attach_claims_old_rows_and_refuses_clashes(client, db):
    from datetime import date

    from app.modules.hr.models.attendance import HrAttendance

    admin = make_user(db, "claim.admin@premnathrail.com", role="admin")
    acc = make_user(db, "claim.me@premnathrail.com")
    db.add(HrAttendance(user_id=acc.id, profile_id=None, attendance_date=date(2026, 12, 1), status="present", source="manual"))
    db.commit()

    clash = worker(db, "Clash", "4001")
    db.add(HrAttendance(profile_id=clash.id, attendance_date=date(2026, 12, 1), status="absent", source="manual"))
    db.commit()
    r = client.post(f"{E}/workers/{clash.id}/account", json={"user_id": acc.id}, headers=hdr(admin))
    assert r.status_code == 409 and "01-12-2026" in r.json()["detail"]
    db.expire_all()
    assert db.get(HrEmployeeProfile, clash.id).user_id is None

    rec = worker(db, "Claimer", "4002")
    r = client.post(f"{E}/workers/{rec.id}/account", json={"user_id": acc.id}, headers=hdr(admin))
    assert r.status_code == 200, r.text
    db.expire_all()
    row = db.query(HrAttendance).filter(HrAttendance.user_id == acc.id).one()
    assert row.profile_id == rec.id
