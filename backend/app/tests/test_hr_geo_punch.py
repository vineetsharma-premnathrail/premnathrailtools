"""Phone (GPS) check-in / check-out (services/geo_punch.py): inside a punch
location counts at once; outside needs a reason and the reporting manager's
approval; pending / rejected punches never count; plus "Absent (leave
pending)" on the attendance views and the My Attendance day view."""
from datetime import date, datetime, time
from decimal import Decimal

import pytest

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.leave import HrLeaveRequest
from app.modules.hr.models.masters import HrWorkSite
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import approvals as hr_approvals
from app.modules.hr.services.calendar import IST
from app.modules.hr.services.geo_punch import haversine_m
from app.modules.organization.services import approval_engine as engine
from app.tests.test_cov_hr_support import *  # noqa: F401,F403

A = f"{HR}/attendance"
P = f"{HR}/punches"
INSIDE = {"latitude": 28.6139, "longitude": 77.2090, "accuracy_m": 10}
# ~1.1 km north of the gate.
OUTSIDE = {"latitude": 28.6239, "longitude": 77.2090, "accuracy_m": 10}


@pytest.fixture
def org(db):
    plant = make_branch(db, "P1", "Mon-Sat")
    shift = make_shift(db, "GEN", time(9, 0), time(17, 30), grace=10)
    hr = make_user(db, "geo.hr@premnathrail.com", branch_id=plant.id)
    mgr = make_user(db, "geo.mgr@premnathrail.com", branch_id=plant.id)
    emp = make_user(db, "geo.emp@premnathrail.com", branch_id=plant.id, reporting_manager_id=mgr.id)
    make_profile(db, emp, shift_id=shift.id, branch_id=plant.id, employee_code="G100")
    site = HrWorkSite(name="Plant gate", branch_id=plant.id, latitude=Decimal("28.6139000"),
                      longitude=Decimal("77.2090000"), radius_m=200)
    db.add(site)
    db.commit()
    return {"plant": plant, "shift": shift, "hr": hr, "mgr": mgr, "emp": emp, "site": site}


def _clock(monkeypatch, hh, mm):
    monkeypatch.setattr("app.modules.hr.routes.attendance.now_ist",
                        lambda: datetime.combine(TODAY, time(hh, mm)).replace(tzinfo=IST))


def test_haversine_distance():
    assert abs(haversine_m(28.6139, 77.2090, 28.6239, 77.2090) - 1112) < 5
    assert haversine_m(28.6139, 77.2090, 28.6139, 77.2090) == 0


def test_inside_punch_is_verified_and_counts(client, db, org, monkeypatch):
    emp = org["emp"]
    r = client.post(f"{A}/me/geo-check", json=INSIDE, headers=hdr(emp))
    assert r.status_code == 200 and r.json()["inside"] is True and r.json()["location_name"] == "Plant gate"

    r = client.post(f"{A}/me/check-in", json=INSIDE, headers=hdr(emp))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["punch"]["status"] == "verified" and body["punch"]["source"] == "gps"
    assert body["punch"]["location_name"] == "Plant gate" and body["punch"]["distance_m"] == 0
    p = db.query(HrPunch).filter_by(user_id=emp.id).one()
    assert p.status == "verified" and p.location_id == org["site"].id and float(p.accuracy_m) == 10.0
    row = db.query(HrAttendance).filter_by(user_id=emp.id, attendance_date=TODAY).one()
    assert row.status == "present" and row.check_in is not None

    _clock(monkeypatch, 17, 40)
    r = client.post(f"{A}/me/check-out", json=INSIDE, headers=hdr(emp))
    assert r.status_code == 200, r.text
    db.expire_all()
    row = db.query(HrAttendance).filter_by(user_id=emp.id, attendance_date=TODAY).one()
    assert row.status == "present" and row.check_out is not None

    # Day view: both punches, worked time.
    r = client.get(f"{A}/me/day", params={"date": TODAY.isoformat()}, headers=hdr(emp))
    assert r.status_code == 200, r.text
    d = r.json()
    assert [x["direction"] for x in d["punches"]] == ["in", "out"]
    assert d["worked_minutes"] and d["shift"]["name"] == "GEN shift" and d["can_request_correction"] is True


def test_poor_accuracy_and_missing_location_refused(client, db, org):
    r = client.post(f"{A}/me/check-in", json={**INSIDE, "accuracy_m": 120}, headers=hdr(org["emp"]))
    assert r.status_code == 422 and "50 m" in r.json()["detail"]
    r = client.post(f"{A}/me/check-in", json={"remarks": None}, headers=hdr(org["emp"]))
    assert r.status_code == 422 and "location" in r.json()["detail"].lower()
    assert db.query(HrPunch).count() == 0


def test_outside_without_reason_is_refused(client, db, org):
    r = client.post(f"{A}/me/geo-check", json=OUTSIDE, headers=hdr(org["emp"]))
    assert r.json()["inside"] is False and r.json()["distance_m"] > 1000 and "Plant gate" in r.json()["message"]
    r = client.post(f"{A}/me/check-in", json=OUTSIDE, headers=hdr(org["emp"]))
    assert r.status_code == 422 and "reason" in r.json()["detail"].lower()
    assert db.query(HrPunch).count() == 0


def test_outside_with_reason_waits_for_manager_then_counts(client, db, org):
    emp, mgr = org["emp"], org["mgr"]
    r = client.post(f"{A}/me/check-in", json={**OUTSIDE, "reason": "Customer site visit"}, headers=hdr(emp))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["punch"]["status"] == "pending" and body["pending_punches"] == 1
    assert body["can_check_in"] is False and body["can_check_out"] is True
    p = db.query(HrPunch).filter_by(user_id=emp.id).one()
    assert p.status == "pending" and p.reason == "Customer site visit" and p.distance_m > 1000
    # Pending never counts.
    assert db.query(HrAttendance).filter_by(user_id=emp.id, attendance_date=TODAY).first() is None

    areq = engine.latest_request(db, hr_approvals.GEO_PUNCH_ENTITY, p.id)
    assert areq is not None and areq.workflow_key == "hr.geo_punch" and areq.status == "pending"
    assert {s.approver_id for s in areq.steps} == {mgr.id}

    # Manager's HR › Approvals list: map link, distance, reason.
    pend = client.get(f"{P}/geo/pending-for-me", headers=hdr(mgr)).json()
    assert [x["id"] for x in pend] == [p.id] and pend[0]["can_decide"] is True
    assert pend[0]["map_url"] == "https://www.google.com/maps?q=28.6239000,77.2090000"
    assert pend[0]["reason"] == "Customer site visit" and pend[0]["location_name"] == "Plant gate"
    assert client.get(f"{P}/geo/pending-for-me", headers=hdr(emp)).json() == []

    # The employee can't approve their own punch.
    r = client.post(f"{P}/geo/{p.id}/approve", json={}, headers=hdr(emp))
    assert r.status_code == 403

    r = client.post(f"{P}/geo/{p.id}/approve", json={"remarks": "Was at the customer"}, headers=hdr(mgr))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "verified"
    db.expire_all()
    row = db.query(HrAttendance).filter_by(user_id=emp.id, attendance_date=TODAY).one()
    assert row.status == "present" and row.check_in is not None


def test_rejected_outside_punch_never_counts(client, db, org):
    emp, mgr = org["emp"], org["mgr"]
    r = client.post(f"{A}/me/check-in", json={**OUTSIDE, "reason": "Traffic"}, headers=hdr(emp))
    pid = r.json()["punch"]["id"]
    r = client.post(f"{P}/geo/{pid}/reject", json={"remarks": ""}, headers=hdr(mgr))
    assert r.status_code == 400
    r = client.post(f"{P}/geo/{pid}/reject", json={"remarks": "You were not on duty there"}, headers=hdr(mgr))
    assert r.status_code == 200, r.text and r.json()["status"] == "rejected"
    db.expire_all()
    assert db.get(HrPunch, pid).status == "rejected"
    assert db.query(HrAttendance).filter_by(user_id=emp.id, attendance_date=TODAY).first() is None
    # A rejected check-in frees today's check-in again.
    assert client.get(f"{A}/me/today", headers=hdr(emp)).json()["can_check_in"] is True


def test_pending_leave_shows_absent_leave_pending(client, db, org):
    emp = org["emp"]
    lt = make_leave_type(db, "CL", "Casual Leave", 12)
    db.add(HrLeaveRequest(request_no="LV-2026-0099", user_id=emp.id, leave_type_id=lt.id, from_date=date(2026, 10, 5),
                          to_date=date(2026, 10, 6), days=Decimal("2"), status="pending"))
    db.commit()
    r = client.get(f"{A}/me/month", params={"year": 2026, "month": 10}, headers=hdr(emp))
    assert r.status_code == 200, r.text
    days = {d["date"]: d for d in r.json()["days"]}
    assert days["2026-10-05"]["status"] == "absent" and days["2026-10-05"]["leave_pending"] is True
    assert days["2026-10-05"]["status_label"] == "Absent (leave pending)"
    assert days["2026-10-02"]["leave_pending"] is False
    assert r.json()["counts"]["absent"] == 2

    # HR date register shows the same.
    reg = client.get(f"{A}/register", params={"date": "2026-10-06"}, headers=hdr(org["hr"])).json()
    item = next(i for i in reg["items"] if i["user_id"] == emp.id)
    assert item["status"] == "absent" and item["leave_pending"] is True


def test_hr_manages_punch_locations(client, db, org):
    hr = org["hr"]
    r = client.post(f"{HR}/masters/punch-locations", json={"name": "Customer yard", "branch_id": org["plant"].id,
                                                           "latitude": 19.07, "longitude": 72.87}, headers=hdr(hr))
    assert r.status_code == 201, r.text
    loc = r.json()
    assert loc["radius_m"] == 200 and loc["map_url"].startswith("https://www.google.com/maps?q=19.07")
    r = client.patch(f"{HR}/masters/punch-locations/{loc['id']}", json={"radius_m": 350, "is_active": False}, headers=hdr(hr))
    assert r.status_code == 200 and r.json()["radius_m"] == 350 and r.json()["is_active"] is False
    names = [x["name"] for x in client.get(f"{HR}/masters/punch-locations", headers=hdr(hr)).json()]
    assert names == ["Customer yard", "Plant gate"]
