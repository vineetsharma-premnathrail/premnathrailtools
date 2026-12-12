"""PT-2026-12-08-1 (white-hat, authorized): HR record <-> portal account link and
leavers (rows A3 / A14).

Only a portal admin attaches an account to an HR record; an exited record is
never attached; a deactivated / signed-out account stops working at once; an
exit cannot be faked through the profile or worker edit routes. Synthetic users."""
from datetime import datetime, timedelta, timezone

from app.auth.jwt_handler import create_access_token
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.services.exit_guard import revoke_user_sessions
from app.modules.main.models.user_session import UserSession
from app.tests.test_cov_hr_support import HR, hdr, make_profile, make_user

E = f"{HR}/employees"


def _worker(db, name="Pt Link Worker", status="active"):
    p = HrEmployeeProfile(user_id=None, full_name=name, employment_status=status, employee_code=f"PTL{len(name)}{status[:1]}")
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_pt_hr_non_admin_hr_cannot_attach_account_or_list_linkable(client, db):
    hr = make_user(db, "pt.link.hr@premnathrail.com", apps=("hr",))
    target = make_user(db, "pt.link.acct@premnathrail.com", apps=())
    w = _worker(db)
    r = client.post(f"{E}/workers/{w.id}/account", json={"user_id": target.id}, headers=hdr(hr))
    assert r.status_code == 403 and "Only a portal admin" in r.json()["detail"]
    # Attaching your own account to a record (to inherit its punches) is refused too.
    r = client.post(f"{E}/workers/{w.id}/account", json={"user_id": hr.id}, headers=hdr(hr))
    assert r.status_code == 403
    assert client.get(f"{E}/linkable-records", headers=hdr(hr)).status_code == 403
    assert client.get(f"{E}/by-account/{target.id}/record", headers=hdr(hr)).status_code == 403
    db.expire_all()
    assert db.get(HrEmployeeProfile, w.id).user_id is None


def test_pt_hr_plain_employee_cannot_reach_link_routes(client, db):
    emp = make_user(db, "pt.link.emp@premnathrail.com", apps=())
    w = _worker(db, "Pt Link Worker Two")
    assert client.post(f"{E}/workers/{w.id}/account", json={"user_id": emp.id}, headers=hdr(emp)).status_code == 403
    assert client.get(f"{E}/linkable-records", headers=hdr(emp)).status_code == 403


def test_pt_hr_admin_cannot_attach_exited_record_or_inactive_account(client, db):
    admin = make_user(db, "pt.link.admin@premnathrail.com", role="admin")
    exited = _worker(db, "Pt Exited Worker", status="exited")
    live = _worker(db, "Pt Live Worker")
    acct = make_user(db, "pt.link.acct2@premnathrail.com", apps=())
    off = make_user(db, "pt.link.off@premnathrail.com", apps=())
    off.is_active = False
    db.commit()
    r = client.post(f"{E}/workers/{exited.id}/account", json={"user_id": acct.id}, headers=hdr(admin))
    assert r.status_code == 409 and "Exited" in r.json()["detail"]
    r = client.post(f"{E}/workers/{live.id}/account", json={"user_id": off.id}, headers=hdr(admin))
    assert r.status_code == 409 and "deactivated" in r.json()["detail"]
    assert all(x["id"] != exited.id for x in client.get(f"{E}/linkable-records", headers=hdr(admin)).json())


def test_pt_hr_exit_cannot_be_set_or_undone_through_profile_edit(client, db):
    hr = make_user(db, "pt.leave.hr@premnathrail.com", apps=("hr",))
    emp = make_user(db, "pt.leave.emp@premnathrail.com", apps=("hr",))
    make_profile(db, emp, employee_code="PTX1")
    r = client.patch(f"{E}/{emp.id}", json={"employment_status": "exited"}, headers=hdr(hr))
    assert r.status_code == 422 and "Lifecycle" in r.json()["detail"]
    gone = make_user(db, "pt.leave.gone@premnathrail.com", apps=("hr",))
    gone.is_active = False
    db.commit()
    make_profile(db, gone, employee_code="PTX2", employment_status="exited")
    r = client.patch(f"{E}/{gone.id}", json={"employment_status": "active"}, headers=hdr(hr))
    assert r.status_code == 422 and "rehire" in r.json()["detail"]


def test_pt_hr_linked_record_not_editable_through_worker_route(client, db):
    hr = make_user(db, "pt.leave.hr2@premnathrail.com", apps=("hr",))
    emp = make_user(db, "pt.leave.emp2@premnathrail.com", apps=("hr",))
    p = make_profile(db, emp, employee_code="PTX3")
    r = client.patch(f"{E}/workers/{p.id}", json={"employment_status": "exited"}, headers=hdr(hr))
    assert r.status_code == 409
    db.expire_all()
    assert db.get(HrEmployeeProfile, p.id).employment_status == "active"


def test_pt_hr_leaver_tokens_stop_at_once(client, db):
    """A14: deactivation and session revocation (what HR exit completion does) end a live token."""
    emp = make_user(db, "pt.leave.tok@premnathrail.com", apps=("hr",))
    now = datetime.now(timezone.utc)
    s = UserSession(user_id=emp.id, token_hash="pt" + "0" * 62, expires_at=now + timedelta(days=1),
                    app_lock_state="unlocked", app_activity_at=now)
    db.add(s)
    db.commit()
    tok = {"Authorization": "Bearer " + create_access_token({"sub": str(emp.id), "email": emp.email, "role": "user",
                                                             "sid": s.id})}
    revoke_user_sessions(db, emp.id)
    db.commit()
    r = client.get(f"{E}/me", headers=tok)
    assert r.status_code == 401
    # Session-less token of a deactivated account: refused as well.
    emp.is_active = False
    db.commit()
    assert client.get(f"{E}/me", headers=hdr(emp)).status_code == 401


def test_pt_hr_hr_user_can_edit_own_record_but_not_verify_own_documents(client, db):
    hr = make_user(db, "pt.own.hr@premnathrail.com", apps=("hr",))
    make_profile(db, hr, employee_code="PTO1")
    # Owner, 2026-12-12: HR may edit any record, their own included.
    r = client.patch(f"{E}/{hr.id}", json={"notes": "own record"}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    r = client.post(f"{E}/{hr.id}/documents/1/verify", json={"status": "verified"}, headers=hdr(hr))
    assert r.status_code == 403
