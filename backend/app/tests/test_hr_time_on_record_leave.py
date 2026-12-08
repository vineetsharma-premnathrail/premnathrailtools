"""Leave on the HR record (owner, 2026-12-08: "not needed to portal").

Balances, allotment, requests, approvals and attendance days key on the HR record (`profile_id`), so a person with
no portal login has leave too: HR enters it (saved approved at once, balance deducted, days marked on leave,
"entered by" recorded, supervisor told). A person with a login keeps the apply -> approve flow. The helpers
`make_user` / `make_profile` below give every test account an HR record, as production accounts have one now;
the other leave / approval test files import them from here."""
from datetime import date
from types import SimpleNamespace

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.attendance_period import HrAttendancePeriod
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.leave import HrLeaveBalance, HrLeaveRequest
from app.modules.hr.services import lifecycle
from app.modules.main.models.notification import Notification
from app.modules.main.models.role import Role
from app.tests.test_cov_hr_support import *  # noqa: F401,F403
from app.tests.test_cov_hr_support import make_profile as _make_profile, make_user as _make_user

import pytest

L = f"{HR}/leave"
NO_RECORD = (
    "No HR employee record is attached to your account, so there is nothing to show here. "
    "Ask HR to attach your account to your employee record (Organization > Users > your name > Link HR employee)."
)


def make_user(db, email, apps=("hr",), role="user", with_record=True, **fields):
    """Like the shared helper, plus the HR employee record every account has now."""
    u = _make_user(db, email, apps=apps, role=role, **fields)
    if with_record:
        _make_profile(db, u)
    return u


def make_profile(db, user, **fields):
    """The account's HR record (made when missing), updated with `fields`."""
    p = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == user.id).first()
    if p is None:
        return _make_profile(db, user, **fields)
    for k, v in fields.items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


def record_balance(db, profile, lt, year=2026, allotted=10, used=0):
    b = HrLeaveBalance(user_id=profile.user_id, profile_id=profile.id, leave_type_id=lt.id, year=year,
                       opening=Decimal("0"), allotted=Decimal(str(allotted)), adjusted=Decimal("0"), used=Decimal(str(used)))
    db.add(b)
    db.commit()
    db.refresh(b)
    return b


def enter(client, hr, profile, lt, start, end, fs="full", ts="full", reason="Fever, informed by phone"):
    data = {"profile_id": str(profile.id), "leave_type_id": str(lt.id), "from_date": start.isoformat(),
            "to_date": end.isoformat(), "from_session": fs, "to_session": ts, "reason": reason}
    return client.post(f"{L}/requests/for-employee", data=data, headers=hdr(hr))


@pytest.fixture
def org(db):
    plant = make_branch(db, "P1", "Mon-Sat")
    other_plant = make_branch(db, "P2", "Mon-Sat")
    hr = make_user(db, "hr.entry@premnathrail.com", apps=("hr",))
    sup = make_user(db, "line.sup@premnathrail.com", apps=("hr",), branch_id=plant.id)
    cl = make_leave_type(db, "CL", "Casual Leave", 12)
    worker = make_record(db, "Ravi Worker", "W-101", branch_id=plant.id, reporting_manager_id=sup.id)
    record_balance(db, worker, cl, 2026, allotted=5)
    return {"plant": plant, "other_plant": other_plant, "hr": hr, "sup": sup, "cl": cl, "worker": worker}


# ───────────────────────────── AC-33: HR enters leave for a no-login record ─────────────────────────────

def test_hr_enters_leave_for_no_login_record_approved_at_once(client, db, org):
    w, cl = org["worker"], org["cl"]
    r = enter(client, org["hr"], w, cl, date(2026, 10, 12), date(2026, 10, 13))  # Mon-Tue
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "approved" and Decimal(str(body["days"])) == Decimal("2")
    assert body["profile_id"] == w.id and body["user_id"] is None and body["has_login"] is False
    assert body["employee_name"] == "Ravi Worker" and body["employee_code"] == "W-101"
    assert body["entered_by_id"] == org["hr"].id and body["entered_by_name"] == org["hr"].name
    assert body["decided_by_id"] == org["hr"].id and body["approval_request_id"] is None

    db.expire_all()
    bal = db.query(HrLeaveBalance).filter_by(profile_id=w.id, leave_type_id=cl.id, year=2026).one()
    assert Decimal(bal.used) == Decimal("2") and Decimal(bal.available) == Decimal("3")
    days = db.query(HrAttendance).filter_by(profile_id=w.id).order_by(HrAttendance.attendance_date).all()
    assert [(d.attendance_date, d.status, d.source, d.user_id) for d in days] == [
        (date(2026, 10, 12), "on_leave", "leave", None), (date(2026, 10, 13), "on_leave", "leave", None)]
    req = db.query(HrLeaveRequest).filter_by(profile_id=w.id).one()
    assert req.entered_by_id == org["hr"].id and req.user_id is None and req.status == "approved"

    # The supervisor's account is told (bell); nobody is asked to approve.
    bells = db.query(Notification).filter_by(user_id=org["sup"].id, notification_type="hr_leave_entered").all()
    assert len(bells) == 1 and "Ravi Worker" in bells[0].message and req.request_no in bells[0].message
    assert db.query(Notification).filter_by(user_id=org["hr"].id, notification_type="hr_leave_entered").count() == 0


def test_entered_leave_shows_in_hr_lists_and_by_record_filter(client, db, org):
    w = org["worker"]
    assert enter(client, org["hr"], w, org["cl"], date(2026, 10, 12), date(2026, 10, 12)).status_code == 200
    rows = client.get(f"{L}/requests", params={"profile_id": w.id}, headers=hdr(org["hr"])).json()
    assert [(x["profile_id"], x["has_login"], x["entered_by_name"]) for x in rows] == [(w.id, False, org["hr"].name)]
    rows = client.get(f"{L}/requests", params={"search": "W-101"}, headers=hdr(org["hr"])).json()
    assert len(rows) == 1
    bals = client.get(f"{L}/balances", params={"profile_id": w.id, "year": 2026}, headers=hdr(org["hr"])).json()
    assert [(b["profile_id"], b["employee_name"], b["has_login"], Decimal(str(b["used"]))) for b in bals] == [
        (w.id, "Ravi Worker", False, Decimal("1"))]


def test_entering_for_linked_employee_is_refused_409(client, db, org):
    emp = make_user(db, "linked.emp@premnathrail.com", branch_id=org["plant"].id)
    prof = make_profile(db, emp)
    record_balance(db, prof, org["cl"], 2026, allotted=5)
    r = enter(client, org["hr"], prof, org["cl"], date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 409
    assert r.json()["detail"] == f"{emp.name} has a portal login, so they apply from My HR > Leave."
    assert db.query(HrLeaveRequest).count() == 0 and db.query(HrAttendance).count() == 0


def test_entering_for_inactive_account_is_allowed(client, db, org):
    gone = make_user(db, "gone.emp@premnathrail.com", branch_id=org["plant"].id, is_active=False)
    prof = make_profile(db, gone)
    record_balance(db, prof, org["cl"], 2026, allotted=5)
    r = enter(client, org["hr"], prof, org["cl"], date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 200 and r.json()["status"] == "approved" and r.json()["user_id"] == gone.id


def test_exited_record_refused(client, db, org):
    w = org["worker"]
    w.employment_status = "exited"
    db.commit()
    r = enter(client, org["hr"], w, org["cl"], date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 400 and "has exited" in r.json()["detail"]


def test_enter_needs_reason_balance_and_no_overlap(client, db, org):
    w, cl, hr = org["worker"], org["cl"], org["hr"]
    r = enter(client, hr, w, cl, date(2026, 10, 12), date(2026, 10, 12), reason="  ")
    assert r.status_code == 400 and "Ravi Worker" in r.json()["detail"]
    r = enter(client, hr, w, cl, date(2026, 10, 12), date(2026, 10, 19))  # 7 working days > 5
    assert r.status_code == 400 and "Ravi Worker's Casual Leave balance is 5 days" in r.json()["detail"]
    assert enter(client, hr, w, cl, date(2026, 10, 12), date(2026, 10, 12)).status_code == 200
    r = enter(client, hr, w, cl, date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 400 and "overlap Ravi Worker's approved leave" in r.json()["detail"]
    # Nothing was saved for the refused attempts.
    assert db.query(HrLeaveRequest).filter_by(profile_id=w.id, status="approved").count() == 1


def test_enter_half_day_deducts_half_and_marks_half_day(client, db, org):
    w = org["worker"]
    r = enter(client, org["hr"], w, org["cl"], date(2026, 10, 14), date(2026, 10, 14), fs="first_half", ts="first_half")
    assert r.status_code == 200 and Decimal(str(r.json()["days"])) == Decimal("0.5")
    db.expire_all()
    assert db.query(HrAttendance).filter_by(profile_id=w.id).one().status == "half_day"


def test_enter_refuses_when_attendance_shows_worked(client, db, org):
    w = org["worker"]
    db.add(HrAttendance(user_id=None, profile_id=w.id, attendance_date=date(2026, 10, 12), status="present", source="manual"))
    db.commit()
    r = enter(client, org["hr"], w, org["cl"], date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 409 and "Ravi Worker's attendance already shows" in r.json()["detail"]


def test_enter_respects_payroll_period_lock(client, db, org):
    db.add(HrAttendancePeriod(year=2026, month=10, branch_id=None, status="locked", locked_by_id=org["hr"].id))
    db.commit()
    r = enter(client, org["hr"], org["worker"], org["cl"], date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 409
    db.rollback()
    assert db.query(HrLeaveRequest).count() == 0 and db.query(HrAttendance).count() == 0


def test_enter_denied_without_leave_create_and_outside_data_scope(client, db, org):
    w, cl = org["worker"], org["cl"]
    viewer = make_user(db, "leave.viewer@premnathrail.com", apps=("hr",), granular_permissions=["hr:leave:view"])
    r = enter(client, viewer, w, cl, date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 403
    # A plant-scoped clerk of ANOTHER plant cannot enter leave for this plant's worker; their own plant's worker is fine.
    clerk = make_user(db, "plant2.clerk@premnathrail.com", apps=(), branch_id=org["other_plant"].id)
    role = Role(name="HR clerk (plant)", permissions=["hr:leave:view", "hr:leave:create", "hr:me:view"], data_scopes={"hr": "plant"})
    db.add(role)
    db.commit()
    clerk.roles = [role]
    db.commit()
    r = enter(client, clerk, w, cl, date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"] and "Ravi Worker" in r.json()["detail"]
    mine = make_record(db, "Plant Two Worker", "W-201", branch_id=org["other_plant"].id)
    record_balance(db, mine, cl, 2026, allotted=3)
    assert enter(client, clerk, mine, cl, date(2026, 10, 12), date(2026, 10, 12)).status_code == 200
    # The clerk's lists show only their plant's people.
    assert [x["profile_id"] for x in client.get(f"{L}/requests", headers=hdr(clerk)).json()] == [mine.id]
    assert [x["profile_id"] for x in client.get(f"{L}/balances", params={"year": 2026}, headers=hdr(clerk)).json()] == [mine.id]
    # ...and cannot read the other plant's worker by record id either.
    assert client.get(f"{L}/balances", params={"profile_id": w.id, "year": 2026}, headers=hdr(clerk)).json() == []
    assert client.get(f"{L}/requests", params={"profile_id": w.id}, headers=hdr(clerk)).json() == []


def test_get_by_id_of_entered_leave_checks_scope(client, db, org):
    w, cl = org["worker"], org["cl"]
    rid = enter(client, org["hr"], w, cl, date(2026, 10, 12), date(2026, 10, 12)).json()["id"]
    clerk = make_user(db, "plant2.viewer@premnathrail.com", apps=(), branch_id=org["other_plant"].id)
    role = Role(name="HR viewer (plant)", permissions=["hr:leave:view", "hr:me:view"], data_scopes={"hr": "plant"})
    db.add(role)
    db.commit()
    clerk.roles = [role]
    db.commit()
    r = client.get(f"{L}/requests/{rid}", headers=hdr(clerk))
    assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"]
    assert client.get(f"{L}/requests/{rid}", headers=hdr(org["hr"])).status_code == 200
    outsider = make_user(db, "nosy.colleague2@premnathrail.com", apps=("crm",))
    assert client.get(f"{L}/requests/{rid}", headers=hdr(outsider)).status_code == 403


def test_hr_cancels_entered_future_leave_restores_balance_and_days(client, db, org):
    w, cl = org["worker"], org["cl"]
    rid = enter(client, org["hr"], w, cl, date(2026, 10, 12), date(2026, 10, 13)).json()["id"]
    body = client.get(f"{L}/requests/{rid}", headers=hdr(org["hr"])).json()
    assert body["can_cancel"] is True
    r = client.post(f"{L}/requests/{rid}/cancel", json={"remarks": "Came back early"}, headers=hdr(org["hr"]))
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    db.expire_all()
    assert Decimal(db.query(HrLeaveBalance).filter_by(profile_id=w.id).one().used) == Decimal("0")
    assert db.query(HrAttendance).filter_by(profile_id=w.id).count() == 0


# ───────────────────────────── allotment, balances, adjust ─────────────────────────────

def test_allot_year_includes_no_login_records_and_skips_exited(client, db, org):
    linked = make_user(db, "allot.linked@premnathrail.com", branch_id=org["plant"].id)
    make_profile(db, linked, date_of_joining=date(2020, 1, 1))
    nl = make_record(db, "Allot Worker", "W-300", date_of_joining=date(2020, 1, 1))
    mid = make_record(db, "Mid Year Worker", "W-301", date_of_joining=date(2026, 3, 20))
    gone = make_record(db, "Left Worker", "W-302", employment_status="exited")
    admin = make_user(db, "allot.admin@premnathrail.com", role="admin")
    r = client.post(f"{L}/balances/allot", json={"year": 2027}, headers=hdr(admin))
    assert r.status_code == 200, r.text
    assert r.json()["employees_without_login"] >= 3
    rows = {b["profile_id"]: b for b in client.get(f"{L}/balances", params={"year": 2027}, headers=hdr(admin)).json()}
    assert Decimal(str(rows[nl.id]["allotted"])) == Decimal("12") and rows[nl.id]["has_login"] is False
    assert rows[nl.id]["user_id"] is None and rows[nl.id]["employee_name"] == "Allot Worker"
    assert Decimal(str(rows[mid.id]["allotted"])) == Decimal("12")  # joined an earlier year than 2027 -> full quota
    assert rows[db.query(HrEmployeeProfile).filter_by(user_id=linked.id).one().id]["has_login"] is True
    assert gone.id not in rows
    # Re-running changes nothing (idempotent) and never touches `used`.
    before = db.query(HrLeaveBalance).filter_by(year=2027).count()
    assert client.post(f"{L}/balances/allot", json={"year": 2027}, headers=hdr(admin)).status_code == 200
    assert db.query(HrLeaveBalance).filter_by(year=2027).count() == before


def test_allot_is_gated(client, db, org):
    r = client.post(f"{L}/balances/allot", json={"year": 2027}, headers=hdr(make_user(
        db, "no.allot@premnathrail.com", granular_permissions=["hr:leave:view"])))
    assert r.status_code == 403


def test_adjust_balance_by_profile_id_for_no_login_record(client, db, org):
    w, cl = org["worker"], org["cl"]
    r = client.post(f"{L}/balances/adjust", json={"profile_id": w.id, "leave_type_id": cl.id, "year": 2026, "delta": 2,
                                                   "reason": "Carry over from register"}, headers=hdr(org["hr"]))
    assert r.status_code == 200, r.text
    assert r.json()["profile_id"] == w.id and Decimal(str(r.json()["available"])) == Decimal("7") and r.json()["has_login"] is False
    r = client.post(f"{L}/balances/adjust", json={"profile_id": w.id, "leave_type_id": cl.id, "year": 2026, "delta": -9,
                                                   "reason": "Too much"}, headers=hdr(org["hr"]))
    assert r.status_code == 400 and "Ravi Worker's Casual Leave balance for 2026 is 7 days" in r.json()["detail"]
    r = client.post(f"{L}/balances/adjust", json={"leave_type_id": cl.id, "year": 2026, "delta": 1, "reason": "No one picked"},
                    headers=hdr(org["hr"]))
    assert r.status_code == 400 and "profile_id" in r.json()["detail"]


def test_adjust_balance_by_user_id_still_works_and_self_is_refused(client, db, org):
    emp = make_user(db, "adj.emp@premnathrail.com", branch_id=org["plant"].id)
    prof = make_profile(db, emp)
    cl = org["cl"]
    record_balance(db, prof, cl, 2026, allotted=3)
    r = client.post(f"{L}/balances/adjust", json={"user_id": emp.id, "leave_type_id": cl.id, "year": 2026, "delta": 1,
                                                   "reason": "Compat call"}, headers=hdr(org["hr"]))
    assert r.status_code == 200 and r.json()["profile_id"] == prof.id and r.json()["has_login"] is True
    r = client.post(f"{L}/balances/adjust", json={"profile_id": prof.id, "leave_type_id": cl.id, "year": 2026, "delta": 1,
                                                   "reason": "Self"}, headers=hdr(emp))
    assert r.status_code == 403
    nobody = make_user(db, "adj.norecord@premnathrail.com", with_record=False)
    r = client.post(f"{L}/balances/adjust", json={"user_id": nobody.id, "leave_type_id": cl.id, "year": 2026, "delta": 1,
                                                   "reason": "No record"}, headers=hdr(org["hr"]))
    assert r.status_code == 404 and "no HR employee record" in r.json()["detail"]


# ───────────────────────────── linked employees keep the apply -> approve flow ─────────────────────────────

def _linked(db, org, email="flow.emp@premnathrail.com"):
    emp = make_user(db, email, branch_id=org["plant"].id, reporting_manager_id=org["sup"].id)
    prof = make_profile(db, emp, reporting_manager_id=org["sup"].id)
    record_balance(db, prof, org["cl"], 2026, allotted=5)
    return emp, prof


def test_linked_employee_apply_and_manager_approve_flow(client, db, org):
    emp, prof = _linked(db, org)
    cl = org["cl"]
    r = client.post(f"{L}/requests", data={"leave_type_id": str(cl.id), "from_date": "2026-10-12", "to_date": "2026-10-12",
                                           "reason": "Family function"}, headers=hdr(emp))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "pending" and body["profile_id"] == prof.id and body["user_id"] == emp.id
    assert body["has_login"] is True and body["entered_by_name"] is None
    mine = client.get(f"{L}/requests/me", headers=hdr(emp)).json()
    assert [m["id"] for m in mine] == [body["id"]]
    assert Decimal(str(client.get(f"{L}/balances/me", params={"year": 2026}, headers=hdr(emp)).json()[0]["pending"])) == Decimal("1")
    r = client.post(f"{L}/requests/{body['id']}/approve", json={}, headers=hdr(org["sup"]))
    assert r.status_code == 200 and r.json()["status"] == "approved"
    db.expire_all()
    assert Decimal(db.query(HrLeaveBalance).filter_by(profile_id=prof.id).one().used) == Decimal("1")
    row = db.query(HrAttendance).filter_by(profile_id=prof.id).one()
    assert (row.user_id, row.status) == (emp.id, "on_leave")
    assert client.get(f"{L}/balances/me", params={"year": 2026}, headers=hdr(emp)).json()[0]["employee_name"] == emp.name


def test_hr_apply_on_behalf_of_linked_record_by_profile_id_goes_to_approval(client, db, org):
    emp, prof = _linked(db, org, "behalf.emp@premnathrail.com")
    cl = org["cl"]
    p = client.post(f"{L}/requests/preview", json={"leave_type_id": cl.id, "from_date": "2026-10-12", "to_date": "2026-10-12",
                                                    "profile_id": prof.id}, headers=hdr(org["hr"]))
    assert p.status_code == 200 and p.json()["profile_id"] == prof.id and p.json()["has_login"] is True
    assert p.json()["approver_id"] == org["sup"].id
    r = client.post(f"{L}/requests", data={"leave_type_id": str(cl.id), "from_date": "2026-10-12", "to_date": "2026-10-12",
                                           "reason": "Applied by HR", "profile_id": str(prof.id)}, headers=hdr(org["hr"]))
    assert r.status_code == 200 and r.json()["status"] == "pending" and r.json()["profile_id"] == prof.id
    assert r.json()["approval_request_id"] is not None


def test_normal_apply_for_no_login_record_points_to_enter_leave(client, db, org):
    w, cl = org["worker"], org["cl"]
    r = client.post(f"{L}/requests", data={"leave_type_id": str(cl.id), "from_date": "2026-10-12", "to_date": "2026-10-12",
                                           "reason": "x", "profile_id": str(w.id)}, headers=hdr(org["hr"]))
    assert r.status_code == 409 and "has no portal login" in r.json()["detail"] and "Enter leave for employee" in r.json()["detail"]
    p = client.post(f"{L}/requests/preview", json={"leave_type_id": cl.id, "from_date": "2026-10-12", "to_date": "2026-10-12",
                                                    "profile_id": w.id}, headers=hdr(org["hr"]))
    assert p.status_code == 200 and p.json()["has_login"] is False and p.json()["employee_name"] == "Ravi Worker"
    assert p.json()["approver_id"] == org["sup"].id and Decimal(str(p.json()["balance_available"])) == Decimal("5")
    assert p.json()["errors"] == []


def test_apply_on_behalf_denied_without_leave_create(client, db, org):
    emp, prof = _linked(db, org, "deny.emp@premnathrail.com")
    other = make_user(db, "plain.colleague@premnathrail.com", branch_id=org["plant"].id,
                     granular_permissions=["hr:me:view", "hr:me:create"])
    r = client.post(f"{L}/requests", data={"leave_type_id": str(org["cl"].id), "from_date": "2026-10-12", "to_date": "2026-10-12",
                                           "reason": "x", "profile_id": str(prof.id)}, headers=hdr(other))
    assert r.status_code == 403 and "on behalf of another employee" in r.json()["detail"]


# ───────────────────────────── /me needs an attached HR record ─────────────────────────────

def test_my_leave_endpoints_404_without_hr_record(client, db, org):
    nobody = make_user(db, "no.record@premnathrail.com", with_record=False)
    for path in ("/balances/me", "/requests/me"):
        r = client.get(f"{L}{path}", headers=hdr(nobody))
        assert r.status_code == 404 and r.json()["detail"] == NO_RECORD
    r = client.post(f"{L}/requests", data={"leave_type_id": str(org["cl"].id), "from_date": "2026-10-12", "to_date": "2026-10-12",
                                           "reason": "x"}, headers=hdr(nobody))
    assert r.status_code == 404 and r.json()["detail"] == NO_RECORD


# ───────────────────────────── exit gives back leave that can no longer be taken ─────────────────────────────

def test_exit_of_no_login_record_cancels_leave_after_last_day_and_restores_balance(client, db, org):
    w, cl, hr = org["worker"], org["cl"], org["hr"]
    assert enter(client, hr, w, cl, date(2026, 10, 12), date(2026, 10, 13)).status_code == 200  # after the exit date
    assert enter(client, hr, w, cl, date(2026, 10, 8), date(2026, 10, 8)).status_code == 200    # before it: stays
    from datetime import datetime, timezone
    from app.modules.hr.models.leave import HrLeaveRequest as LR

    done = lifecycle._cancel_leave_after(db, LR.profile_id == w.id, date(2026, 10, 9), hr, SimpleNamespace(event_no="EXIT-1"),
                                         datetime.now(timezone.utc))
    db.commit()
    assert len(done) == 1 and "after last working day" in done[0]
    db.expire_all()
    assert Decimal(db.query(HrLeaveBalance).filter_by(profile_id=w.id).one().used) == Decimal("1")
    assert [d.attendance_date for d in db.query(HrAttendance).filter_by(profile_id=w.id).all()] == [date(2026, 10, 8)]


# ───────────────────────────── registry scope (apply_scope) covers no-login rows ─────────────────────────────

def test_registered_scope_covers_no_login_rows_by_record(client, db, org):
    from app.core.data_scope import apply_scope, in_scope
    from app.modules.hr.models.overtime import HrOvertime  # noqa: F401  (registered with the others)

    w, cl, hr = org["worker"], org["cl"], org["hr"]
    far = make_record(db, "Far Worker", "W-401", branch_id=org["other_plant"].id)
    record_balance(db, far, cl, 2026, allotted=3)
    assert enter(client, hr, w, cl, date(2026, 10, 12), date(2026, 10, 12)).status_code == 200
    assert enter(client, hr, far, cl, date(2026, 10, 12), date(2026, 10, 12)).status_code == 200
    db.expire_all()

    def clerk_with(level, plant):
        u = make_user(db, f"scope.{level}.{plant.id}@premnathrail.com", apps=(), branch_id=plant.id)
        role = Role(name=f"scope {level} {plant.id}", permissions=["hr:leave:view", "hr:me:view"], data_scopes={"hr": level})
        db.add(role)
        db.commit()
        u.roles = [role]
        db.commit()
        return u

    plant_clerk = clerk_with("plant", org["plant"])
    attendance = {a.profile_id for a in apply_scope(db.query(HrAttendance), plant_clerk, HrAttendance).all()}
    leave = {r.profile_id for r in apply_scope(db.query(HrLeaveRequest), plant_clerk, HrLeaveRequest).all()}
    assert attendance == {w.id} and leave == {w.id}
    row = db.query(HrLeaveRequest).filter_by(profile_id=far.id).one()
    assert in_scope(db, plant_clerk, row) is False
    # Own scope: nothing of a no-login person; organization: everything.
    own_clerk = clerk_with("own", org["plant"])
    assert apply_scope(db.query(HrLeaveRequest), own_clerk, HrLeaveRequest).count() == 0
    org_clerk = clerk_with("organization", org["plant"])
    assert apply_scope(db.query(HrLeaveRequest), org_clerk, HrLeaveRequest).count() == 2
    # A linked employee still sees their own rows under own scope.
    emp, prof = _linked(db, org, "scope.own.emp@premnathrail.com")
    req = HrLeaveRequest(request_no="LV-2026-7001", user_id=emp.id, profile_id=prof.id, leave_type_id=cl.id,
                         from_date=date(2026, 10, 14), to_date=date(2026, 10, 14), days=Decimal("1"), status="approved")
    db.add(req)
    db.commit()
    role = Role(name="own emp", permissions=["hr:me:view"], data_scopes={"hr": "own"})
    db.add(role)
    db.commit()
    emp.roles = [role]
    db.commit()
    assert [r.id for r in apply_scope(db.query(HrLeaveRequest), emp, HrLeaveRequest).all()] == [req.id]


# ───────────────────────────── review fixes: scope first, four-eyes, login_active, supervisor view ─────────────────────────────

def test_enter_checks_scope_before_revealing_login_or_exit(client, db, org):
    from app.modules.hr.services.calendar import OWN_RECORD_MSG  # noqa: F401
    far_emp = make_user(db, "far.linked@premnathrail.com", branch_id=org["other_plant"].id)
    far_prof = make_profile(db, far_emp, branch_id=org["other_plant"].id)
    gone = make_record(db, "Far Left Worker", "W-501", branch_id=org["other_plant"].id, employment_status="exited")
    clerk = make_user(db, "plant1.clerk@premnathrail.com", apps=(), branch_id=org["plant"].id)
    role = Role(name="HR clerk (plant 1)", permissions=["hr:leave:view", "hr:leave:create", "hr:me:view"], data_scopes={"hr": "plant"})
    db.add(role)
    db.commit()
    clerk.roles = [role]
    db.commit()
    for prof in (far_prof, gone):  # linked (would be 409) and exited (would be 400): both must be a plain scope 403
        r = enter(client, clerk, prof, org["cl"], date(2026, 10, 12), date(2026, 10, 12))
        assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"], r.text


def test_four_eyes_on_own_record_for_entry_and_balance_adjust(client, db, org):
    from app.modules.hr.services.calendar import OWN_RECORD_MSG
    cl = org["cl"]
    hr = org["hr"]
    # A no-login record that carries HR's own work e-mail is HR's own record.
    mine = make_record(db, "HR Self Record", "W-601", branch_id=org["plant"].id, work_email=hr.email)
    record_balance(db, mine, cl, 2026, allotted=5)
    r = enter(client, hr, mine, cl, date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 403 and r.json()["detail"] == OWN_RECORD_MSG
    own = db.query(HrEmployeeProfile).filter_by(user_id=hr.id).one()
    r = client.post(f"{L}/balances/adjust", json={"profile_id": own.id, "leave_type_id": cl.id, "year": 2026, "delta": 1,
                                                   "reason": "Self"}, headers=hdr(hr))
    assert r.status_code == 403 and r.json()["detail"] == OWN_RECORD_MSG
    # Admins are exempt (owner, 2026-12-05).
    admin = make_user(db, "four.eyes.admin@premnathrail.com", role="admin")
    aprof = db.query(HrEmployeeProfile).filter_by(user_id=admin.id).one()
    r = client.post(f"{L}/balances/adjust", json={"profile_id": aprof.id, "leave_type_id": cl.id, "year": 2026, "delta": 1,
                                                   "reason": "Admin on own record"}, headers=hdr(admin))
    assert r.status_code == 200, r.text


def test_hr_cannot_approve_leave_on_their_own_record(client, db, org):
    from app.modules.hr.services.calendar import OWN_RECORD_MSG
    from app.modules.hr.routes.leave import _approve_pending
    from fastapi import HTTPException
    hr = org["hr"]
    prof = db.query(HrEmployeeProfile).filter_by(user_id=hr.id).one()
    record_balance(db, prof, org["cl"], 2026, allotted=5)
    req = HrLeaveRequest(request_no="LV-2026-7100", user_id=hr.id, profile_id=prof.id, leave_type_id=org["cl"].id,
                         from_date=date(2026, 10, 14), to_date=date(2026, 10, 14), days=Decimal("1"), status="pending")
    db.add(req)
    db.commit()
    with pytest.raises(HTTPException) as e:
        _approve_pending(db, req, hr, None)
    assert e.value.status_code == 403 and e.value.detail == OWN_RECORD_MSG


def test_login_active_flag_and_inactive_account_rules(client, db, org):
    gone = make_user(db, "inactive.flag@premnathrail.com", branch_id=org["plant"].id, is_active=False)
    prof = make_profile(db, gone)
    record_balance(db, prof, org["cl"], 2026, allotted=5)
    # Normal apply on behalf is refused (nobody can approve for them); the entry route is the way.
    r = client.post(f"{L}/requests", data={"leave_type_id": str(org["cl"].id), "from_date": "2026-10-12", "to_date": "2026-10-12",
                                           "reason": "x", "profile_id": str(prof.id)}, headers=hdr(org["hr"]))
    assert r.status_code == 409 and "inactive portal account" in r.json()["detail"]
    r = enter(client, org["hr"], prof, org["cl"], date(2026, 10, 12), date(2026, 10, 12))
    assert r.status_code == 200 and r.json()["has_login"] is True and r.json()["login_active"] is False
    emp, eprof = _linked(db, org, "active.flag@premnathrail.com")
    row = client.get(f"{L}/balances", params={"profile_id": eprof.id, "year": 2026}, headers=hdr(org["hr"])).json()[0]
    assert row["has_login"] is True and row["login_active"] is True
    p = client.post(f"{L}/requests/preview", json={"leave_type_id": org["cl"].id, "from_date": "2026-10-12", "to_date": "2026-10-12",
                                                    "profile_id": org["worker"].id}, headers=hdr(org["hr"])).json()
    assert p["has_login"] is False and p["login_active"] is False


def test_supervisor_of_a_no_login_record_can_open_the_entered_leave(client, db, org):
    w, cl = org["worker"], org["cl"]
    rid = enter(client, org["hr"], w, cl, date(2026, 10, 12), date(2026, 10, 12)).json()["id"]
    # The supervisor holds only My HR (no HR team tab): the bell link must still open.
    org["sup"].granular_permissions = ["hr:me:view"]
    db.commit()
    r = client.get(f"{L}/requests/{rid}", headers=hdr(org["sup"]))
    assert r.status_code == 200 and r.json()["employee_name"] == "Ravi Worker"
    stranger = make_user(db, "not.the.sup@premnathrail.com", granular_permissions=["hr:me:view"])
    assert client.get(f"{L}/requests/{rid}", headers=hdr(stranger)).status_code == 403
