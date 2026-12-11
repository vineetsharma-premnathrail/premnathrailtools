"""Employee record History section + Employees list department-name filter
(owner, 2026-12-04): history shows every change in readable words (names, not
ids). The list's department_name filter uses the Postgres-only list query
(split_part), so it is not covered on SQLite here."""
from app.auth.jwt_handler import create_access_token
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department


def _user(db, email, role="user", perms=None):
    u = User(email=email, name=email.split("@")[0].title(), role=role, is_active=True, granular_permissions=perms or [])
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _setup(db):
    b1, b2 = Branch(name="Unit 1", code="U1"), Branch(name="Unit 2", code="U2")
    db.add_all([b1, b2])
    db.flush()
    d1 = Department(name="HR & Admin", code="HR1", branch_id=b1.id)
    d2 = Department(name="HR & Admin", code="HR2", branch_id=b2.id)
    d3 = Department(name="Design", code="DES", branch_id=b1.id)
    db.add_all([d1, d2, d3])
    db.flush()
    p1 = HrEmployeeProfile(full_name="Ramesh Kumar", employee_code="WF-1", department_id=d3.id, branch_id=b1.id, worker_type="factory")
    p2 = HrEmployeeProfile(full_name="Suresh Lal", employee_code="WF-2", department_id=d2.id, branch_id=b2.id, worker_type="factory")
    db.add_all([p1, p2])
    db.commit()
    return p1, p2, d1, d2, d3


def test_history_shows_readable_changes(client, db):
    admin = _user(db, "admin@x.com", role="admin")
    p1, _, d1, _, _ = _setup(db)
    db.refresh(p1)  # the edit screen loads the record before saving
    p1.department_id = d1.id
    p1.biometric_code = "1001"
    db.commit()

    r = client.get(f"/api/v1/hr/employees/profiles/{p1.id}/history", headers=_auth(admin))
    assert r.status_code == 200, r.text
    rows = r.json()
    assert rows[0]["title"] == "Record updated"
    changes = {c["field"]: c for c in rows[0]["changes"]}
    assert changes["Department"]["from"] == "Design" and changes["Department"]["to"] == "HR & Admin"
    assert changes["Biometric Code"]["to"] == "1001"
    assert rows[-1]["title"] == "Employee record created"


def test_history_needs_employee_access(client, db):
    p1, *_ = _setup(db)
    plain = _user(db, "plain@x.com")
    r = client.get(f"/api/v1/hr/employees/profiles/{p1.id}/history", headers=_auth(plain))
    assert r.status_code == 403


def test_history_is_admin_only(client, db):
    # Owner, 2026-12-11: even a full-HR user doesn't see an employee record's History.
    p1, *_ = _setup(db)
    hr = _user(db, "hr@x.com", perms=["hr:*:*"])
    r = client.get(f"/api/v1/hr/employees/profiles/{p1.id}/history", headers=_auth(hr))
    assert r.status_code == 403 and "admins only" in r.json()["detail"]


def test_history_unknown_record(client, db):
    admin = _user(db, "admin@x.com", role="admin")
    r = client.get("/api/v1/hr/employees/profiles/999/history", headers=_auth(admin))
    assert r.status_code == 404
    assert "does not exist" in r.json()["detail"]
