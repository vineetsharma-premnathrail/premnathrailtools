"""Delete an HR record added by mistake (owner, 2026-12-08). Allowed only
without history: no portal account, not anyone's supervisor, no lifecycle
events. Needs 'Delete' on HR › Employees (own records only, admin any)."""
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.lifecycle import HrLifecycleEvent
from app.modules.main.models.role import Role
from app.tests.test_cov_hr_support import HR, frozen_hr_clock, hdr, make_user  # noqa: F401  (frozen_hr_clock: autouse)

E = f"{HR}/employees"


def worker(db, name="Wrong Row", code="9001", **fields):
    fields.setdefault("user_id", None)
    p = HrEmployeeProfile(full_name=name, employee_code=code, employment_status="active", **fields)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_admin_deletes_mistaken_record(client, db):
    admin = make_user(db, "del.admin@premnathrail.com", role="admin")
    rec = worker(db)
    r = client.delete(f"{E}/workers/{rec.id}", headers=hdr(admin))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(HrEmployeeProfile, rec.id) is None
    again = client.delete(f"{E}/workers/{rec.id}", headers=hdr(admin))
    assert again.status_code == 404 and "already have been deleted" in again.json()["detail"]


def test_supervisor_and_history_block_delete(client, db):
    admin = make_user(db, "del2.admin@premnathrail.com", role="admin")
    boss = worker(db, "Boss", "9100")
    worker(db, "Team Member", "9101", reporting_profile_id=boss.id)
    r = client.delete(f"{E}/workers/{boss.id}", headers=hdr(admin))
    assert r.status_code == 409 and "supervisor of Team Member" in r.json()["detail"]
    assert "Exited" in r.json()["detail"]

    joined = worker(db, "Joined", "9200")
    db.add(HrLifecycleEvent(event_no="LC-TEST-1", profile_id=joined.id, event_type="joining", status="completed"))
    db.commit()
    r = client.delete(f"{E}/workers/{joined.id}", headers=hdr(admin))
    assert r.status_code == 409 and "lifecycle event" in r.json()["detail"]


def test_linked_account_cannot_be_deleted(client, db):
    admin = make_user(db, "del3.admin@premnathrail.com", role="admin")
    acc = make_user(db, "linked.person@premnathrail.com")
    rec = worker(db, "Linked", "9300", user_id=acc.id)
    r = client.delete(f"{E}/workers/{rec.id}", headers=hdr(admin))
    assert r.status_code == 409 and "portal account is linked" in r.json()["detail"]


def _hr_user(db, email, permissions):
    role = Role(name=f"HR {email}", permissions=permissions)
    db.add(role)
    u = make_user(db, email)
    u.roles = [role]
    db.commit()
    return u


def test_non_admin_deletes_only_own_records(client, db):
    deleter = _hr_user(db, "hr.deleter@premnathrail.com", ["hr:employees:view", "hr:employees:delete"])
    other = make_user(db, "hr.creator@premnathrail.com")
    theirs = worker(db, "Theirs", "9401", created_by_id=other.id)
    r = client.delete(f"{E}/workers/{theirs.id}", headers=hdr(deleter))
    assert r.status_code == 403 and "created yourself" in r.json()["detail"]
    mine = worker(db, "Mine", "9402", created_by_id=deleter.id)
    assert client.delete(f"{E}/workers/{mine.id}", headers=hdr(deleter)).status_code == 200
    db.expire_all()
    assert db.get(HrEmployeeProfile, theirs.id) is not None and db.get(HrEmployeeProfile, mine.id) is None


def test_attendance_history_blocks_delete(client, db):
    from datetime import date

    from app.modules.hr.models.attendance import HrAttendance

    admin = make_user(db, "del4.admin@premnathrail.com", role="admin")
    rec = worker(db, "Worked Here", "9500")
    db.add(HrAttendance(profile_id=rec.id, attendance_date=date(2026, 12, 1), status="present", source="manual"))
    db.commit()
    r = client.delete(f"{E}/workers/{rec.id}", headers=hdr(admin))
    assert r.status_code == 409 and "1 attendance day" in r.json()["detail"]
