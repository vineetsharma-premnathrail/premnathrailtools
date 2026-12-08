"""PT-2026-12-08-1 (white-hat, admin/roles area): Organization module admin
surfaces - Company Info Directors (is_partner), Security & Sessions, SoD
mitigations, Department heads / "Reports to", HR record <-> account link.

Tests marked xfail(strict=True) demonstrate an open finding (PT-ADM-nn).
Synthetic users, in-memory SQLite, no network."""
import pytest

from app.auth.jwt_handler import create_access_token
from app.modules.main.models.user import User
from app.modules.organization.models.department import Department

ORG = "/api/v1/organization"


def _user(db, email, grants=(), **kw):
    u = User(email=email, name=email.split("@")[0], role=kw.pop("role", "user"), is_active=True, **kw)
    u.granular_permissions = list(grants)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _h(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


@pytest.fixture
def ppl(db):
    return {
        "admin": _user(db, "pt.org.admin@example-pt.test", role="admin"),
        # Company Info 'Edit' only (e.g. the person who keeps addresses / contacts current).
        "info_editor": _user(db, "pt.org.info@example-pt.test", grants=["organization:info:view", "organization:info:edit"]),
        "sec_editor": _user(db, "pt.org.sec@example-pt.test", grants=["organization:security:view", "organization:security:edit"]),
        "grc_editor": _user(db, "pt.org.grc@example-pt.test", grants=["organization:grc:view", "organization:grc:edit"]),
        "dept_editor": _user(db, "pt.org.dept@example-pt.test",
                             grants=["organization:department:view", "organization:department:edit", "organization:department:create"]),
        "colleague": _user(db, "pt.org.colleague@example-pt.test"),
        "nogrant": _user(db, "pt.org.nogrant@example-pt.test"),
    }


# ── Tested and passed ────────────────────────────────────────────────────

def test_no_grant_user_cannot_touch_directors_security_or_sod(client, ppl):
    u = ppl["nogrant"]
    assert client.put(f"{ORG}/company/partners", headers=_h(u), json={"user_ids": [u.id]}).status_code == 403
    assert client.put(f"{ORG}/security/settings", headers=_h(u), json={"app_lock_enabled": False}).status_code == 403
    assert client.post(f"{ORG}/security/users/{ppl['admin'].id}/revoke-all", headers=_h(u)).status_code == 403
    assert client.post(f"{ORG}/grc/sod/mitigations", headers=_h(u),
                       json={"user_id": u.id, "rule_id": "SOD-03", "reason": "x"}).status_code == 403


def test_non_admin_cannot_add_self_as_director(client, ppl):
    ed = ppl["info_editor"]
    r = client.put(f"{ORG}/company/partners", headers=_h(ed), json={"user_ids": [ed.id]})
    assert r.status_code == 403


def test_department_editor_cannot_route_approvals_to_self(client, db, ppl):
    ed, col = ppl["dept_editor"], ppl["colleague"]
    dept = Department(name="PT Stores", code="PT-STORES")
    db.add(dept)
    db.commit()
    # Self as head (create and update).
    assert client.post(f"{ORG}/departments", headers=_h(ed), json={"name": "PT Mine", "head_user_id": ed.id}).status_code == 403
    assert client.patch(f"{ORG}/departments/{dept.id}", headers=_h(ed), json={"head_user_id": ed.id}).status_code == 403
    # Move self in.
    assert client.post(f"{ORG}/departments/{dept.id}/members", headers=_h(ed), json={"user_id": ed.id}).status_code == 403
    # Colleague in, then try to become their reporting manager / change own line.
    assert client.post(f"{ORG}/departments/{dept.id}/members", headers=_h(ed), json={"user_id": col.id}).status_code == 201
    r = client.put(f"{ORG}/departments/{dept.id}/members/{col.id}/manager", headers=_h(ed), json={"reporting_manager_id": ed.id})
    assert r.status_code == 403
    # A head may not pull people under themselves.
    dept.head_user_id = ed.id
    db.commit()
    other = _user(db, "pt.org.other@example-pt.test")
    assert client.post(f"{ORG}/departments/{dept.id}/members", headers=_h(ed), json={"user_id": other.id}).status_code == 403


def test_hr_record_account_link_is_admin_only(client, db, ppl):
    hr = _user(db, "pt.org.hr@example-pt.test", grants=["hr:*:*"])
    r = client.post("/api/v1/hr/employees/workers/999999/account", headers=_h(hr), json={"user_id": ppl["colleague"].id})
    assert r.status_code == 403  # refused before the record is even looked up


# ── Open findings ────────────────────────────────────────────────────────

@pytest.mark.xfail(strict=True, reason="PT-ADM-05: Company Info 'Edit' alone (Directors feature inherited) appoints or "
                                       "removes Directors - the top approval level - recorded as admin-only")
def test_pt_adm_05_company_info_editor_appoints_a_director(client, db, ppl):
    ed, col = ppl["info_editor"], ppl["colleague"]
    r = client.put(f"{ORG}/company/partners", headers=_h(ed), json={"user_ids": [col.id]})
    if r.status_code == 200:
        db.expire_all()
        assert db.get(User, col.id).is_partner is True  # evidence
    assert r.status_code == 403, f"Directors list changed by a non-admin: {r.status_code}"


@pytest.mark.xfail(strict=True, reason="PT-ADM-06: a non-admin Security 'Edit' holder switches the app lock off for "
                                       "the whole company (no admin gate, no security alert)")
def test_pt_adm_06_non_admin_switches_app_lock_off(client, ppl):
    r = client.put(f"{ORG}/security/settings", headers=_h(ppl["sec_editor"]),
                   json={"app_lock_enabled": False, "idle_timeout_minutes": 0, "max_sessions_per_user": 0})
    if r.status_code == 200:
        assert r.json()["values"]["app_lock_enabled"] is False  # evidence
    assert r.status_code == 403, f"security controls weakened by a non-admin: {r.status_code}"


@pytest.mark.xfail(strict=True, reason="PT-ADM-07: a non-admin Security 'Edit' holder signs the portal admin out "
                                       "everywhere (no admin-target protection)")
def test_pt_adm_07_non_admin_revokes_admin_sessions(client, ppl):
    r = client.post(f"{ORG}/security/users/{ppl['admin'].id}/revoke-all", headers=_h(ppl["sec_editor"]))
    assert r.status_code == 403, f"admin sessions revoked by a non-admin: {r.status_code}"


@pytest.mark.xfail(strict=True, reason="PT-ADM-08: an Access Risk 'Edit' holder records an SoD mitigation (accepted "
                                       "risk) for their own account")
def test_pt_adm_08_self_sod_mitigation(client, ppl):
    me = ppl["grc_editor"]
    r = client.post(f"{ORG}/grc/sod/mitigations", headers=_h(me),
                    json={"user_id": me.id, "rule_id": "SOD-03", "reason": "I check my own journals"})
    assert r.status_code == 403, f"self-mitigation accepted: {r.status_code}"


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
