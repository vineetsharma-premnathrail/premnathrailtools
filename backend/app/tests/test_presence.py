"""
Tests for the "who's viewing this" live presence indicator (ERP SR/Project
detail pages). Ported from legacy's app/api/v1/presence.py: an in-memory,
lazily-TTL'd store — clients heartbeat every 30s, entries older than 45s
are purged on the next touch of that resource's key.
"""
import time

from app.modules.erp.models.project import Project
from app.modules.erp.models.service_request import ServiceRequest
from app.modules.main.models.user import User
from app.auth.jwt_handler import create_access_token
from app.modules.main.routes import presence as presence_module

# Presence only exists for records that exist and are inside the caller's data scope (AZA-7), so these tests
# use admins and real records; the scope cases live in test_security_phase2_hr_users.py.


def make_sr(db, number):
    machine = Project(serial_number=f"PRES-{number}")
    db.add(machine)
    db.flush()
    sr = ServiceRequest(request_number=number, project_id=machine.id, issue_title="x")
    db.add(sr)
    db.commit()
    return machine, sr


def make_user(db, email, name):
    user = User(email=email, name=name, role="admin", is_active=True, assigned_apps=["erp"])
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def auth_header(user):
    token = create_access_token({"sub": str(user.id), "email": user.email, "role": user.role})
    return {"Authorization": f"Bearer {token}"}


def test_heartbeat_registers_viewer_for_other_users(client, db):
    alice = make_user(db, "alice@premnathrail.com", "Alice")
    bob = make_user(db, "bob@premnathrail.com", "Bob")
    _m, sr = make_sr(db, "SR-PRES-1")

    response = client.post(
        "/api/v1/presence/heartbeat",
        json={"resource_type": "sr", "resource_id": sr.id},
        headers=auth_header(alice),
    )
    assert response.status_code == 204

    viewers = client.get(f"/api/v1/presence/sr/{sr.id}", headers=auth_header(bob)).json()
    assert viewers == [{"name": "Alice", "email": "alice@premnathrail.com"}]


def test_viewer_excludes_self(client, db):
    alice = make_user(db, "alice2@premnathrail.com", "Alice")
    machine, _sr = make_sr(db, "SR-PRES-2")

    client.post(
        "/api/v1/presence/heartbeat",
        json={"resource_type": "project", "resource_id": machine.id},
        headers=auth_header(alice),
    )
    viewers = client.get(f"/api/v1/presence/project/{machine.id}", headers=auth_header(alice)).json()
    assert viewers == []


def test_stale_heartbeat_is_purged(client, db):
    alice = make_user(db, "alice3@premnathrail.com", "Alice")
    bob = make_user(db, "bob3@premnathrail.com", "Bob")
    _m, sr = make_sr(db, "SR-PRES-3")

    presence_module._presence[f"sr:{sr.id}"] = {
        alice.id: {"name": "Alice", "email": alice.email, "last_seen": time.time() - 999},
    }

    viewers = client.get(f"/api/v1/presence/sr/{sr.id}", headers=auth_header(bob)).json()
    assert viewers == []


def test_different_resources_are_isolated(client, db):
    alice = make_user(db, "alice4@premnathrail.com", "Alice")
    bob = make_user(db, "bob4@premnathrail.com", "Bob")
    _m1, sr1 = make_sr(db, "SR-PRES-4")
    _m2, sr2 = make_sr(db, "SR-PRES-5")

    client.post(
        "/api/v1/presence/heartbeat",
        json={"resource_type": "sr", "resource_id": sr1.id},
        headers=auth_header(alice),
    )

    assert client.get(f"/api/v1/presence/sr/{sr2.id}", headers=auth_header(bob)).json() == []
