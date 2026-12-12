"""Owner, 2026-12-11: the Employees list search also finds a person by the machine Attendance ID,
and a director (Partner) with no HR record / Employee ID can be picked as reporting manager.
The list search runs on the Postgres-only list query (split_part), so it is not covered on SQLite."""
from app.auth.jwt_handler import create_access_token
from app.modules.main.models.user import User


def _user(db, email, role="user", **kw):
    u = User(email=email, name=email.split("@")[0].title(), role=role, is_active=True, granular_permissions=[], **kw)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def test_director_without_record_is_offered_as_manager(client, db):
    admin = _user(db, "admin2@x.com", role="admin")
    director = _user(db, "director@x.com", is_partner=True)
    r = client.get("/api/v1/hr/masters/lookups", headers=_auth(admin))
    assert r.status_code == 200, r.text
    row = next(p for p in r.json()["people"] if p["user_id"] == director.id)
    assert row["is_director"] is True and row["profile_id"] is None and row["employee_code"] is None
