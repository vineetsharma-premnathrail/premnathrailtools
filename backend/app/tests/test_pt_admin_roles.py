"""PT-2026-12-08-1 (white-hat, admin/roles area): Role & Permissions, user access
and Segregation of Duties as privilege-escalation surfaces.

Rows A3 / A7 of the white-hat test plan. Tests marked xfail(strict=True)
demonstrate an open finding (PT-ADM-nn). Synthetic users, in-memory SQLite."""
import pytest

from app.auth.jwt_handler import create_access_token
from app.modules.main.models.grc import SodMitigation
from app.modules.main.models.role import Role
from app.modules.main.models.user import User

ROLES = "/api/v1/roles"
USERS = "/api/v1/users"
ROLE_EDITOR = ["organization:roles:view", "organization:roles:create", "organization:roles:edit",
               "organization:users:view"]
JV_CREATE = ["accounts:journal_vouchers:view", "accounts:journal_vouchers:create"]
JV_APPROVE = "accounts:journal_vouchers:approve"


def _user(db, email, grants=(), **kw):
    u = User(email=email, name=email.split("@")[0], role=kw.pop("role", "user"), is_active=True, **kw)
    u.granular_permissions = list(grants)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _role(db, name, perms, **kw):
    r = Role(name=name, permissions=list(perms), data_scopes=kw.pop("data_scopes", {}), **kw)
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


def _h(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


@pytest.fixture
def ppl(db):
    return {
        "admin": _user(db, "pt.ro.admin@example-pt.test", role="admin"),
        "editor": _user(db, "pt.ro.editor@example-pt.test", grants=ROLE_EDITOR),
        "target": _user(db, "pt.ro.target@example-pt.test"),
        "nogrant": _user(db, "pt.ro.nogrant@example-pt.test"),
    }


# ── Tested and passed ────────────────────────────────────────────────────

def test_no_grant_user_is_refused_on_every_role_write(client, db, ppl):
    u = ppl["nogrant"]
    role = _role(db, "PT plain", ["organization:audit_logs:view"])
    assert client.post(ROLES, headers=_h(u), json={"name": "PT x", "permissions": []}).status_code == 403
    assert client.patch(f"{ROLES}/{role.id}", headers=_h(u), json={"name": "PT y", "permissions": []}).status_code == 403
    assert client.put(f"{ROLES}/{role.id}/users", headers=_h(u), json={"user_ids": [u.id]}).status_code == 403
    assert client.put(f"{USERS}/{u.id}/roles", headers=_h(u), json={"role_ids": [role.id]}).status_code == 403
    assert client.patch(f"{USERS}/{u.id}/permissions", headers=_h(u),
                        json={"granular_permissions": ["organization:roles:edit"]}).status_code == 403
    assert client.put(f"/api/v1/organization/grc/users/{u.id}/validity", headers=_h(u),
                      json={"kind": "role", "role_id": role.id}).status_code == 403


def test_role_editor_cannot_grant_beyond_own_permissions(client, ppl):
    r = client.post(ROLES, headers=_h(ppl["editor"]), json={"name": "PT finance", "permissions": [JV_APPROVE]})
    assert r.status_code == 403 and "don't hold yourself" in r.json()["detail"]


def test_role_editor_cannot_change_own_access(client, db, ppl):
    ed = ppl["editor"]
    role = _role(db, "PT own", ["organization:audit_logs:view"])
    ed.granular_permissions = [*ROLE_EDITOR, "organization:audit_logs:view"]
    db.commit()
    assert client.put(f"{ROLES}/{role.id}/users", headers=_h(ed), json={"user_ids": [ed.id]}).status_code == 403
    assert client.put(f"{USERS}/{ed.id}/roles", headers=_h(ed), json={"role_ids": [role.id]}).status_code == 403
    assert client.patch(f"{USERS}/{ed.id}/permissions", headers=_h(ed),
                        json={"granular_permissions": [*ROLE_EDITOR, "organization:audit_logs:view"]}).status_code == 403
    assert client.put(f"{USERS}/{ed.id}/data-scopes", headers=_h(ed), json={"overrides": {"crm": "organization"}}).status_code == 403
    v = client.put(f"/api/v1/organization/grc/users/{ed.id}/validity", headers=_h(ed),
                   json={"kind": "grant", "permission": "organization:audit_logs:view"})
    assert v.status_code == 403


def test_role_editor_cannot_reshape_an_admin(client, db, ppl):
    role = _role(db, "PT for admin", ["organization:audit_logs:view"])
    ed = ppl["editor"]
    ed.granular_permissions = [*ROLE_EDITOR, "organization:audit_logs:view"]
    db.commit()
    assert client.put(f"{USERS}/{ppl['admin'].id}/roles", headers=_h(ed), json={"role_ids": [role.id]}).status_code == 403
    assert client.patch(f"{USERS}/{ppl['admin'].id}/deactivate", headers=_h(_user(
        db, "pt.ro.usered@example-pt.test", grants=["organization:users:view", "organization:users:edit"]))).status_code == 403


def test_portal_admin_flag_cannot_be_set_from_the_portal(client, db, ppl):
    ued = _user(db, "pt.ro.useredit@example-pt.test", grants=["organization:users:view", "organization:users:edit"])
    r = client.patch(f"{USERS}/{ppl['target'].id}", headers=_h(ued), json={"role": "admin"})
    assert r.status_code == 403
    r2 = client.patch(f"{USERS}/{ued.id}", headers=_h(ued), json={"is_finance_manager": True})
    assert r2.status_code == 403  # own approval flags


def test_role_editor_cannot_widen_data_scope_beyond_own(client, db, ppl):
    ed = ppl["editor"]
    ed.data_access_scopes = {"crm": "own"}  # the editor's own CRM data access is narrow
    db.commit()
    r = client.post(ROLES, headers=_h(ed), json={
        "name": "PT wide", "permissions": ["organization:users:view"], "data_scopes": {"crm": "organization"}})
    assert r.status_code == 403 and "wider access than you hold" in r.json()["detail"]


def test_sod_high_conflict_refused_on_user_role_assignment(client, db, ppl):
    target = ppl["target"]
    r1 = _role(db, "PT JV maker", JV_CREATE)
    r2 = _role(db, "PT JV checker", ["accounts:journal_vouchers:view", JV_APPROVE])
    target.roles.append(r1)
    db.commit()
    r = client.put(f"{USERS}/{target.id}/roles", headers=_h(ppl["admin"]), json={"role_ids": [r1.id, r2.id]})
    assert r.status_code == 409 and "SOD-03" in r.json()["detail"]
    r = client.put(f"{ROLES}/{r2.id}/users", headers=_h(ppl["admin"]), json={"user_ids": [target.id]})
    assert r.status_code == 409


# ── Open findings ────────────────────────────────────────────────────────

@pytest.mark.xfail(strict=True, reason="PT-ADM-03: editing a role's grants never runs the SoD check - its holders get a "
                                       "high-risk conflict (SOD-03) with no mitigation recorded")
def test_pt_adm_03_role_edit_adds_sod_conflict_to_holders_without_check(client, db, ppl):
    target = ppl["target"]
    maker = _role(db, "PT JV maker 2", JV_CREATE)
    target.roles.append(maker)
    db.commit()
    r = client.patch(f"{ROLES}/{maker.id}", headers=_h(ppl["admin"]), json={
        "name": maker.name, "permissions": [*JV_CREATE, JV_APPROVE]})
    if r.status_code == 200:
        db.expire_all()
        held = db.get(User, target.id).effective_permissions
        assert {"accounts:journal_vouchers:create", JV_APPROVE} <= held  # evidence: conflict now held
        assert db.query(SodMitigation).filter(SodMitigation.user_id == target.id).count() == 0
    assert r.status_code == 409, f"role saved with status {r.status_code}; no SoD check, no mitigation"


@pytest.mark.xfail(strict=True, reason="PT-ADM-04: 'applies to everyone' (is_default) hands a role to every user without "
                                       "the Role users 'Edit' feature and without the SoD check")
def test_pt_adm_04_is_default_bypasses_members_edit(client, db, ppl):
    ed, target = ppl["editor"], ppl["target"]
    # Editor's role is customised for the Roles tab: Role users = view only (no members:edit).
    ed.granular_permissions = [*ROLE_EDITOR, "organization:roles.members:view", "organization:audit_logs:view"]
    db.commit()
    role = _role(db, "PT audit readers", ["organization:audit_logs:view"])
    denied = client.put(f"{ROLES}/{role.id}/users", headers=_h(ed), json={"user_ids": [target.id]})
    assert denied.status_code == 403  # the feature gate holds on the direct route
    r = client.patch(f"{ROLES}/{role.id}", headers=_h(ed), json={
        "name": role.name, "permissions": ["organization:audit_logs:view"], "is_default": True})
    if r.status_code == 200:
        db.expire_all()
        assert "organization:audit_logs:view" in db.get(User, target.id).effective_permissions
    assert r.status_code == 403, f"is_default saved with status {r.status_code}"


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
