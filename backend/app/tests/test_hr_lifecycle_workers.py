"""HR › Lifecycle on HR employee records without a portal login (factory,
housekeeping, contract staff): picker lists them with their Work ID, and
transfer / confirmation / exit complete onto the HR record."""
from datetime import date

import pytest

from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.lifecycle import HrLifecycleEvent
from app.tests.test_cov_hr_support import (  # noqa: F401 — frozen_hr_clock is an autouse fixture
    HR, frozen_hr_clock, hdr, make_branch, make_dept, make_profile, make_user,
)

LC = f"{HR}/lifecycle"


def make_worker(db, code="WF-00001", name="Vineet Worker", **fields):
    p = HrEmployeeProfile(user_id=None, full_name=name, employee_code=code, worker_type=fields.pop("worker_type", "factory"),
                          employment_status=fields.pop("employment_status", "active"), **fields)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@pytest.fixture
def world(db):
    p1 = make_branch(db, "P1")
    p2 = make_branch(db, "P2")
    shop1 = make_dept(db, "SHOP1", "Workshop P1", branch_id=p1.id)
    shop2 = make_dept(db, "SHOP2", "Workshop P2", branch_id=p2.id)
    hr = make_user(db, "hr.workers@premnathrail.com")
    sup = make_user(db, "shop.supervisor@premnathrail.com")
    worker = make_worker(db, department_id=shop1.id, branch_id=p1.id)
    return dict(p1=p1, p2=p2, shop1=shop1, shop2=shop2, hr=hr, sup=sup, worker=worker)


def _create(client, actor, **payload):
    return client.post(f"{LC}/events", json=payload, headers=hdr(actor))


def test_meta_lists_no_login_record_with_work_id(client, db, world):
    emp = make_user(db, "office.person@premnathrail.com")
    make_profile(db, emp, employee_code="OF-00007")
    gone = make_worker(db, code="WF-00099", name="Left Already", employment_status="exited")

    r = client.get(f"{LC}/meta", headers=hdr(world["hr"]))
    assert r.status_code == 200, r.text
    meta = r.json()
    by_profile = {e["profile_id"]: e for e in meta["employees"]}
    w = by_profile[world["worker"].id]
    assert (w["name"], w["employee_code"], w["has_login"], w["user_id"]) == ("Vineet Worker", "WF-00001", False, None)
    assert w["department"] == "Workshop P1"
    office = next(e for e in meta["employees"] if e["user_id"] == emp.id)
    assert office["has_login"] is True and office["employee_code"] == "OF-00007"
    assert gone.id not in by_profile  # exited records are not offered...
    assert next(u for u in meta["users"] if u["id"] == emp.id)["employee_code"] == "OF-00007"

    # ...unless asked for (rehire).
    r = client.get(f"{LC}/meta", params={"include_profile_id": gone.id}, headers=hdr(world["hr"]))
    assert gone.id in {e["profile_id"] for e in r.json()["employees"]}


def test_transfer_of_no_login_record_updates_department_and_plant(client, db, world):
    m = world
    r = _create(client, m["hr"], event_type="transfer", profile_id=m["worker"].id,
                to_department_id=m["shop2"].id, to_branch_id=m["p2"].id, to_manager_id=m["sup"].id)
    assert r.status_code == 200, r.text
    ev = r.json()
    assert ev["profile_id"] == m["worker"].id and ev["user_id"] is None
    assert ev["subject_name"] == "Vineet Worker" and ev["employee_code"] == "WF-00001" and ev["has_login"] is False
    assert ev["from_department_id"] == m["shop1"].id and ev["from_branch_id"] == m["p1"].id

    # Search on the list matches the Work ID and the name.
    for q in ("WF-00001", "vineet"):
        hits = client.get(f"{LC}/events", params={"q": q}, headers=hdr(m["hr"])).json()
        assert [e["id"] for e in hits] == [ev["id"]]

    # A second open transfer for the same record is refused.
    dup = _create(client, m["hr"], event_type="transfer", profile_id=m["worker"].id, to_branch_id=m["p2"].id)
    assert dup.status_code == 409 and ev["event_no"] in dup.json()["detail"]

    r = client.post(f"{LC}/events/{ev['id']}/complete", json={}, headers=hdr(m["hr"]))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "completed"
    db.expire_all()
    p = db.get(HrEmployeeProfile, m["worker"].id)
    assert (p.department_id, p.branch_id, p.reporting_manager_id) == (m["shop2"].id, m["p2"].id, m["sup"].id)
    assert any("Department:" in c for c in r.json()["completion_summary"]["changes"])


def test_department_of_another_plant_is_refused(client, db, world):
    m = world
    # New plant P2 but the department stays Workshop P1 (it belongs to P1).
    r = _create(client, m["hr"], event_type="transfer", profile_id=m["worker"].id, to_branch_id=m["p2"].id)
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert "Workshop P1" in detail and "Pick a department of the chosen plant" in detail

    r = _create(client, m["hr"], event_type="transfer", profile_id=m["worker"].id, to_department_id=m["shop2"].id)
    assert r.status_code == 422 and "Workshop P2" in r.json()["detail"]


def test_exit_of_no_login_record_sets_exited_and_date(client, db, world):
    m = world
    r = _create(client, m["hr"], event_type="exit", profile_id=m["worker"].id, last_working_day="2026-11-30",
                exit_type="resignation", exit_reason="Moved to home town")
    assert r.status_code == 200, r.text
    ev = r.json()
    db.expire_all()
    assert db.get(HrEmployeeProfile, m["worker"].id).employment_status == "notice"

    # An open promotion is cancelled by the exit.
    promo = _create(client, m["hr"], event_type="promotion", profile_id=m["worker"].id, to_department_id=m["shop1"].id)
    assert promo.status_code == 200, promo.text

    r = client.post(f"{LC}/events/{ev['id']}/complete", json={}, headers=hdr(m["hr"]))
    assert r.status_code == 200, r.text
    db.expire_all()
    p = db.get(HrEmployeeProfile, m["worker"].id)
    assert (p.employment_status, p.date_of_exit, p.exit_reason) == ("exited", date(2026, 11, 30), "Moved to home town")
    assert db.get(HrLifecycleEvent, promo.json()["id"]).status == "cancelled"

    # Exited: no further events except a joining (rehire).
    again = _create(client, m["hr"], event_type="transfer", profile_id=m["worker"].id, to_branch_id=m["p1"].id)
    assert again.status_code == 409 and "already exited" in again.json()["detail"]
    rehire = _create(client, m["hr"], event_type="joining", profile_id=m["worker"].id, effective_date="2026-12-15")
    assert rehire.status_code == 200, rehire.text
    r = client.post(f"{LC}/events/{rehire.json()['id']}/complete", json={}, headers=hdr(m["hr"]))
    assert r.status_code == 200, r.text
    db.expire_all()
    p = db.get(HrEmployeeProfile, m["worker"].id)
    assert (p.employment_status, p.date_of_exit, p.date_of_joining) == ("active", None, date(2026, 12, 15))


def test_confirmation_of_no_login_record(client, db, world):
    m = world
    w = make_worker(db, code="WF-00002", name="Probation Worker", probation_status="on_probation")
    r = _create(client, m["hr"], event_type="confirmation", profile_id=w.id)
    assert r.status_code == 200, r.text
    r = client.post(f"{LC}/events/{r.json()['id']}/complete", json={}, headers=hdr(m["hr"]))
    assert r.status_code == 200, r.text
    db.expire_all()
    p = db.get(HrEmployeeProfile, w.id)
    assert p.probation_status == "confirmed" and p.confirmation_date is not None


def test_account_holder_by_profile_id_sets_both(client, db, world):
    emp = make_user(db, "account.holder@premnathrail.com")
    prof = make_profile(db, emp, employee_code="OF-00011")
    r = _create(client, world["hr"], event_type="transfer", profile_id=prof.id, to_manager_id=world["sup"].id)
    assert r.status_code == 200, r.text
    ev = r.json()
    assert (ev["user_id"], ev["profile_id"], ev["has_login"], ev["employee_code"]) == (emp.id, prof.id, True, "OF-00011")
    # By user_id the profile is filled in too.
    r = _create(client, world["hr"], event_type="confirmation", user_id=emp.id)
    assert r.status_code == 200 and r.json()["profile_id"] == prof.id
    # Mismatched pair is refused with a clear reason.
    other = make_user(db, "someone.else@premnathrail.com")
    r = _create(client, world["hr"], event_type="exit", profile_id=prof.id, user_id=other.id, last_working_day="2026-11-30")
    assert r.status_code == 400 and "same person" in r.json()["detail"]
