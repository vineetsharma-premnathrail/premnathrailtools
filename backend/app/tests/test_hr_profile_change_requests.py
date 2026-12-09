"""Profile change requests (owner, 2026-12-09): an employee can't edit their own HR record any more - they request a
change from My HR, HR (Employees › Edit, inside their HR data access) approves, and only then is the record changed."""
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.profile_change import HrProfileChangeRequest
from app.tests.test_cov_hr_support import HR
from app.tests.test_pt_hr_personal_data import _hdr, _user

PC = f"{HR}/profile-changes"


def _world(db):
    emp = _user(db, "pc.emp@premnathrail.com", ["hr:me:view", "hr:me:edit"])
    prof = HrEmployeeProfile(user_id=emp.id, employment_status="active", employee_code="PC1", personal_phone="9000000001",
                             blood_group="O+")
    db.add(prof)
    hr = _user(db, "pc.hr@premnathrail.com", ["hr:employees:view", "hr:employees:edit"])
    db.commit()
    return emp, prof, hr


def test_direct_self_edit_is_refused(client, db):
    emp, prof, _hr = _world(db)
    r = client.patch(f"{HR}/employees/me", json={"personal_phone": "9111111111"}, headers=_hdr(emp))
    assert r.status_code == 409 and "Request a change" in r.json()["detail"]
    db.expire_all()
    assert db.get(HrEmployeeProfile, prof.id).personal_phone == "9000000001"


def test_request_then_hr_approves_and_only_then_the_record_changes(client, db):
    emp, prof, hr = _world(db)
    r = client.post(f"{PC}/me", json={"changes": {"personal_phone": "9111111111", "blood_group": "O+"}, "reason": "New SIM"},
                    headers=_hdr(emp))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "pending" and [c["field"] for c in body["changes"]] == ["personal_phone"]  # unchanged field dropped
    db.expire_all()
    assert db.get(HrEmployeeProfile, prof.id).personal_phone == "9000000001"
    # A second open request is refused.
    again = client.post(f"{PC}/me", json={"changes": {"blood_group": "A+"}}, headers=_hdr(emp))
    assert again.status_code == 409
    pending = client.get(f"{PC}/pending-for-me", headers=_hdr(hr)).json()
    assert [p["id"] for p in pending] == [body["id"]] and pending[0]["can_decide"]
    assert pending[0]["changes"][0]["old"] == "9000000001" and pending[0]["changes"][0]["new"] == "9111111111"
    ok = client.post(f"{PC}/{body['id']}/approve", json={}, headers=_hdr(hr))
    assert ok.status_code == 200, ok.text
    db.expire_all()
    assert db.get(HrEmployeeProfile, prof.id).personal_phone == "9111111111"
    assert db.get(HrProfileChangeRequest, body["id"]).status == "approved"


def test_rejected_needs_a_reason_and_changes_nothing(client, db):
    emp, prof, hr = _world(db)
    rid = client.post(f"{PC}/me", json={"changes": {"personal_phone": "9222222222"}}, headers=_hdr(emp)).json()["id"]
    assert client.post(f"{PC}/{rid}/reject", json={}, headers=_hdr(hr)).status_code == 422
    r = client.post(f"{PC}/{rid}/reject", json={"remarks": "Number not verified"}, headers=_hdr(hr))
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    db.expire_all()
    assert db.get(HrEmployeeProfile, prof.id).personal_phone == "9000000001"


def test_employee_cannot_approve_own_and_can_cancel(client, db):
    emp, _prof, _hr = _world(db)
    rid = client.post(f"{PC}/me", json={"changes": {"personal_phone": "9333333333"}}, headers=_hdr(emp)).json()["id"]
    assert client.post(f"{PC}/{rid}/approve", json={}, headers=_hdr(emp)).status_code in (403, 409)
    r = client.post(f"{PC}/me/{rid}/cancel", headers=_hdr(emp))
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    mine = client.get(f"{PC}/me", headers=_hdr(emp)).json()
    assert mine[0]["status"] == "cancelled"


def test_org_fields_cannot_be_requested(client, db):
    emp, _prof, _hr = _world(db)
    r = client.post(f"{PC}/me", json={"changes": {"marital_status_other": "x"}}, headers=_hdr(emp))
    assert r.status_code == 403
