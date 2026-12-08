"""PT-2026-12-08-1 (white-hat, admin/roles area): leavers and access lifecycle
(row A14) - deactivated users, ended validity windows, access-review revokes and
the Azure AD sync. The sync is exercised through apply_azure_sync with synthetic
Graph-shaped dicts; Microsoft is never called.

Tests marked xfail(strict=True) demonstrate an open finding (PT-ADM-nn)."""
from datetime import timedelta

import pytest

from app.auth.jwt_handler import create_access_token
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.grc import AccessValidity
from app.modules.main.models.role import Role
from app.modules.main.models.user import User
from app.modules.main.services import grc
from app.modules.main.services.azure_sync import apply_azure_sync

DOMAIN = "example-pt.test"


def _user(db, email, grants=(), **kw):
    u = User(email=email, name=email.split("@")[0], role=kw.pop("role", "user"), is_active=kw.pop("is_active", True), **kw)
    u.granular_permissions = list(grants)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _h(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


@pytest.fixture
def sync_domain(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "DOMAIN_EMAIL", DOMAIN)
    return DOMAIN


# ── Tested and passed ────────────────────────────────────────────────────

def test_deactivated_user_token_is_refused_at_once(client, db):
    admin = _user(db, f"pt.lv.admin@{DOMAIN}", role="admin")
    leaver = _user(db, f"pt.lv.leaver@{DOMAIN}", grants=["organization:audit_logs:view"])
    assert client.get("/api/v1/organization/audit-logs", headers=_h(leaver)).status_code == 200
    assert client.patch(f"/api/v1/users/{leaver.id}/deactivate", headers=_h(admin)).status_code == 200
    r = client.get("/api/v1/organization/audit-logs", headers=_h(leaver))
    assert r.status_code == 401


def test_ended_validity_window_removes_the_role_today(client, db):
    role = Role(name="PT temp auditors", permissions=["organization:audit_logs:view"], data_scopes={})
    db.add(role)
    db.commit()
    u = _user(db, f"pt.lv.temp@{DOMAIN}")
    u.roles.append(role)
    db.commit()
    hdr = _h(u)
    assert client.get("/api/v1/organization/audit-logs", headers=hdr).status_code == 200
    db.add(AccessValidity(user_id=u.id, kind="role", role_id=role.id, valid_to=grc.today() - timedelta(days=1)))
    db.commit()
    # A real request opens a new session (new User instance); the shared test session keeps the
    # per-instance day cache of inactive_access, so drop the instances to mirror production.
    db.expunge_all()
    assert client.get("/api/v1/organization/audit-logs", headers=hdr).status_code == 403


def test_access_review_revoke_removes_access_and_no_self_recertification(client, db):
    role = Role(name="PT reviewed", permissions=["organization:audit_logs:view"], data_scopes={})
    db.add(role)
    db.commit()
    manager = _user(db, f"pt.lv.mgr@{DOMAIN}", grants=["organization:access_reviews:view", "organization:access_reviews:edit"])
    u = _user(db, f"pt.lv.report@{DOMAIN}", reporting_manager_id=manager.id)
    u.roles.append(role)
    db.commit()
    r = client.post("/api/v1/organization/grc/reviews", headers=_h(manager), json={"period": "PT-2026-Q4"})
    assert r.status_code == 201, r.text
    lines = client.get("/api/v1/organization/grc/reviews/my-lines", headers=_h(manager)).json()
    line = next(x for x in lines if x["user_id"] == u.id and x["role_id"] == role.id)
    # The user cannot keep their own access.
    own = client.post(f"/api/v1/organization/grc/review-lines/{line['id']}/decide", headers=_h(u), json={"decision": "keep"})
    assert own.status_code == 403
    rv = client.post(f"/api/v1/organization/grc/review-lines/{line['id']}/decide", headers=_h(manager),
                     json={"decision": "revoke", "comment": "PT: moved team"})
    assert rv.status_code == 200, rv.text
    db.expire_all()
    assert client.get("/api/v1/organization/audit-logs", headers=_h(u)).status_code == 403


def test_sync_does_not_reactivate_an_admin_deactivated_user(db, sync_domain):
    u = _user(db, f"pt.lv.off@{DOMAIN}", azure_id="pt-obj-1", is_active=False)
    db.add(AuditLog(entity_type="user", entity_id=u.id, action="deactivated", module_key="organization", summary="PT"))
    db.commit()
    apply_azure_sync(db, [{"id": "pt-obj-1", "mail": u.email, "displayName": "PT Off"}], set())
    db.expire_all()
    assert db.get(User, u.id).is_active is False


def test_sync_deactivates_and_revokes_a_user_gone_from_the_tenant(db, sync_domain):
    u = _user(db, f"pt.lv.gone@{DOMAIN}", azure_id="pt-obj-2")
    apply_azure_sync(db, [], set())
    db.expire_all()
    assert db.get(User, u.id).is_active is False
    assert db.query(AuditLog).filter(AuditLog.entity_id == u.id, AuditLog.action == "azure_deactivated").count() == 1


# ── Open findings ────────────────────────────────────────────────────────

@pytest.mark.xfail(strict=True, reason="PT-ADM-09: Azure sync matches by email, overwrites the stored Microsoft object id "
                                       "and re-activates a former employee's account (roles kept) for whoever now holds "
                                       "the mailbox")
def test_pt_adm_09_recycled_mailbox_inherits_leaver_account(db, sync_domain):
    role = Role(name="PT finance approver", permissions=["accounts:journal_vouchers:approve"], data_scopes={})
    db.add(role)
    db.commit()
    leaver = _user(db, f"pt.lv.recycled@{DOMAIN}", azure_id="pt-old-object-id")
    leaver.roles.append(role)
    db.commit()
    apply_azure_sync(db, [], set())  # leaver removed from the tenant -> azure_deactivated
    db.expire_all()
    assert db.get(User, leaver.id).is_active is False
    # IT gives the same mailbox to a new joiner: new Microsoft object id, same address.
    apply_azure_sync(db, [{"id": "pt-new-object-id", "mail": f"pt.lv.recycled@{DOMAIN}", "displayName": "PT New Joiner"}], set())
    db.expire_all()
    acct = db.get(User, leaver.id)
    inherited = acct.is_active and acct.azure_id == "pt-new-object-id" and role in acct.roles
    assert not inherited, "the new joiner signs in (matched by object id) into the leaver's account with the leaver's roles"


# ── guard rails (lead stop condition, PT-2026-12-08-1): no network, no write outside the in-memory DB ──
@pytest.fixture(autouse=True)
def _pt_local_db_guard(monkeypatch, db):
    """basis_log (403 / 500 log) and the Idempotency-Key middleware open their own
    session; conftest does not redirect them, so point both at this test's in-memory
    database and make any use of the configured (real) DATABASE_URL fail loudly."""
    import httpx
    from sqlalchemy.orm import sessionmaker

    import app.db.session as real_session
    from app.middleware import idempotency
    from app.modules.main.services import basis_log

    def refuse(*_a, **_k):
        raise RuntimeError("PT tests must not open network connections")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", refuse)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", refuse)
    factory = sessionmaker(bind=db.get_bind(), autoflush=False)
    monkeypatch.setattr(basis_log, "SESSION_FACTORY", factory)
    monkeypatch.setattr(idempotency, "session_factory", factory)

    def no_real_db(*_a, **_k):
        raise RuntimeError("PT tests must not open the configured (real) database")

    monkeypatch.setattr(real_session, "SessionLocal", no_real_db)
    yield
