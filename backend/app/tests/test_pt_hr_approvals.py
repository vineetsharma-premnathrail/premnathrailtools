"""PT-2026-12-08-1 (white-hat, authorized): HR approvals - who may decide.

Covers: HR co-approvers deciding leave / outside punches for employees outside
their HR data access (HR screens and central My Approvals), employees deciding
their own requests. Synthetic users only; in-memory SQLite via conftest.

Tests marked xfail(strict=True) demonstrate an open finding (PT-HR-nn in
D:/Desktop/PremnathrailSecurity/PT-2026-12-08/05-hr-personal-data.md); they flip
to a failure once the application is fixed, then become normal tests."""
from datetime import date

import pytest

from app.modules.hr.models.leave import HrLeaveRequest
from app.modules.hr.models.masters import HrWorkSite
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import approvals as hr_approvals
from app.modules.organization.services import approval_engine as engine
from app.tests.test_cov_hr_support import *  # noqa: F401,F403
from app.tests.test_hr_time_on_record_leave import make_profile, make_user  # noqa: F401  (every account has an HR record)

A = f"{HR}/attendance"
P = f"{HR}/punches"
L = f"{HR}/leave"
PHONE = {"X-Client": "android-app"}
ME = ["hr:me:view", "hr:me:create", "hr:me:edit"]
INSIDE = {"latitude": 28.6139, "longitude": 77.2090, "accuracy_m": 10, "is_mocked": False}
OUTSIDE = {"latitude": 28.6239, "longitude": 77.2090, "accuracy_m": 10, "is_mocked": False}


def _hr_approver(db, email, branch_id, scope):
    return make_user(db, email, branch_id=branch_id, granular_permissions=["hr:approvals:approve", "hr:approvals:reject"],
                     data_access_scopes={"hr": scope})


@pytest.fixture
def two_plants(db):
    p1 = make_branch(db, "PT1", "Mon-Sat")
    p2 = make_branch(db, "PT2", "Mon-Sat")
    shift = make_shift(db, "GEN")
    from decimal import Decimal as D
    db.add(HrWorkSite(name="PT gate", branch_id=p1.id, latitude=D("28.6139000"), longitude=D("77.2090000"), radius_m=200))
    db.commit()
    # Employee of plant 1 with NO reporting manager (new joiner, or manager not yet set).
    emp = make_user(db, "pt.hr.emp@premnathrail.com", branch_id=p1.id)
    make_profile(db, emp, shift_id=shift.id, branch_id=p1.id, employee_code="PT100")
    far_hr = _hr_approver(db, "pt.hr.far@premnathrail.com", p2.id, "plant")  # HR of plant 2 only
    return {"p1": p1, "p2": p2, "emp": emp, "far_hr": far_hr}


# ---------------------------------------------------------------- PT-HR-01

@pytest.mark.xfail(strict=True, reason="PT-HR-01: with no reporting manager, HR co-approvers become direct step approvers "
                                       "and check_decider_scope is skipped - plant-2 HR decides a plant-1 punch")
def test_pt_hr_01_out_of_scope_hr_decides_punch_when_employee_has_no_manager(client, db, two_plants):
    emp, far_hr = two_plants["emp"], two_plants["far_hr"]
    r = client.post(f"{A}/me/check-in", json={**OUTSIDE, "reason": "Customer site"}, headers={**hdr(emp), **PHONE})
    assert r.status_code == 200, r.text
    pid = r.json()["punch"]["id"]
    areq = engine.latest_request(db, hr_approvals.GEO_PUNCH_ENTITY, pid)
    assert areq is not None and areq.status == "pending"

    r = client.post(f"/api/v1/approvals/requests/{areq.id}/decide", json={"decision": "approve"}, headers=hdr(far_hr))
    # Expected: 403 "outside your HR data access" (same as when a manager exists).
    assert r.status_code == 403, (r.status_code, r.text[:300])


@pytest.mark.xfail(strict=True, reason="PT-HR-01: same gap on leave - plant-2 HR approves plant-1 leave when the "
                                       "employee has no reporting manager")
def test_pt_hr_01_out_of_scope_hr_approves_leave_when_employee_has_no_manager(client, db, two_plants):
    emp, far_hr = two_plants["emp"], two_plants["far_hr"]
    cl = make_leave_type(db, "PL", "Paid Leave", 12)
    make_balance(db, emp, cl, 2026, allotted=10)
    r = client.post(f"{L}/requests", headers=hdr(emp), data={
        "leave_type_id": str(cl.id), "from_date": "2026-11-02", "to_date": "2026-11-02",
        "from_session": "full", "to_session": "full", "reason": "Family function"})
    assert r.status_code == 200, r.text
    lid = r.json()["id"]
    r = client.post(f"{L}/requests/{lid}/approve", json={}, headers=hdr(far_hr))
    db.expire_all()
    assert r.status_code == 403 and db.get(HrLeaveRequest, lid).status == "pending", (r.status_code, r.text[:300])


def test_pt_hr_control_out_of_scope_hr_refused_when_manager_exists(client, db, two_plants):
    """Control for PT-HR-01: with a manager set, the 2026-12-07 rule holds on both paths."""
    emp, far_hr = two_plants["emp"], two_plants["far_hr"]
    mgr = make_user(db, "pt.hr.mgr@premnathrail.com", branch_id=two_plants["p1"].id)
    emp.reporting_manager_id = mgr.id
    db.commit()
    r = client.post(f"{A}/me/check-in", json={**OUTSIDE, "reason": "Customer site"}, headers={**hdr(emp), **PHONE})
    pid = r.json()["punch"]["id"]
    r = client.post(f"{P}/geo/{pid}/approve", json={}, headers=hdr(far_hr))
    assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"]
    areq = engine.latest_request(db, hr_approvals.GEO_PUNCH_ENTITY, pid)
    r = client.post(f"/api/v1/approvals/requests/{areq.id}/decide", json={"decision": "reject", "comment": "x"},
                    headers=hdr(far_hr))
    assert r.status_code == 403
    db.expire_all()
    assert db.get(HrPunch, pid).status == "pending"


# ---------------------------------------------------------------- self-approval (passed)

def test_pt_hr_employee_cannot_decide_own_leave_on_any_path(client, db, two_plants):
    """An employee who also holds hr:approvals:approve still cannot decide their own leave."""
    p1 = two_plants["p1"]
    mgr = make_user(db, "pt.hr.mgr2@premnathrail.com", branch_id=p1.id)
    selfish = make_user(db, "pt.hr.selfish@premnathrail.com", branch_id=p1.id, reporting_manager_id=mgr.id,
                        granular_permissions=ME + ["hr:approvals:approve"], data_access_scopes={"hr": "organization"})
    cl = make_leave_type(db, "PL", "Paid Leave", 12)
    make_balance(db, selfish, cl, 2026, allotted=10)
    r = client.post(f"{L}/requests", headers=hdr(selfish), data={
        "leave_type_id": str(cl.id), "from_date": "2026-11-03", "to_date": "2026-11-03",
        "from_session": "full", "to_session": "full", "reason": "Personal"})
    assert r.status_code == 200, r.text
    lid = r.json()["id"]
    r = client.post(f"{L}/requests/{lid}/approve", json={}, headers=hdr(selfish))
    assert r.status_code == 403
    areq = engine.latest_request(db, hr_approvals.LEAVE_ENTITY, lid)
    r = client.post(f"/api/v1/approvals/requests/{areq.id}/decide", json={"decision": "approve"}, headers=hdr(selfish))
    assert r.status_code == 403
    db.expire_all()
    assert db.get(HrLeaveRequest, lid).status == "pending"


def test_pt_hr_legacy_leave_self_decision_refused(client, db, two_plants):
    """Pre-engine request (no engine row): the legacy can_decide path also refuses the requester."""
    hr_user = make_user(db, "pt.hr.legacy@premnathrail.com", branch_id=two_plants["p1"].id)
    cl = make_leave_type(db, "PL", "Paid Leave", 12)
    req = HrLeaveRequest(request_no="LV-PT-0001", user_id=hr_user.id, profile_id=pid(db, hr_user), leave_type_id=cl.id, from_date=date(2026, 11, 4),
                         to_date=date(2026, 11, 4), days=Decimal("1"), status="pending", approver_id=None)
    db.add(req)
    db.commit()
    r = client.post(f"{L}/requests/{req.id}/approve", json={}, headers=hdr(hr_user))
    assert r.status_code == 403 and "your own" in r.json()["detail"]


def test_pt_hr_employee_cannot_decide_own_outside_punch(client, db, two_plants):
    emp = two_plants["emp"]
    emp.granular_permissions = ME + ["hr:approvals:approve"]
    db.commit()
    r = client.post(f"{A}/me/check-in", json={**OUTSIDE, "reason": "Customer site"}, headers={**hdr(emp), **PHONE})
    assert r.status_code == 200, r.text
    pid = r.json()["punch"]["id"]
    r = client.post(f"{P}/geo/{pid}/approve", json={}, headers=hdr(emp))
    assert r.status_code == 403
    db.expire_all()
    assert db.get(HrPunch, pid).status == "pending"
