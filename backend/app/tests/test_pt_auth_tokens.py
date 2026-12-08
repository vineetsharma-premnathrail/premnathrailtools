"""PT-2026-12-08-1 - authentication and session tokens (test plan rows A1, A2, A15).

White-hat engagement tests, synthetic users only, in-memory SQLite, no network.
Tests that prove an open finding are marked xfail(strict=True) with the finding id,
so they turn into a loud failure (XPASS) once the finding is fixed.

Covers: the token matrix on a protected route (no / garbage / alg=none / wrong key /
expired / legacy raw-key / other-purpose tokens / unknown user / deactivated user /
foreign or revoked session / sid-less token in production), refresh rotation and reuse,
logout without a valid access token, admin revoke-all, app lock (423) and idle rules,
and Teams SSO with REAL RS256 signatures against a mocked key list (never Microsoft).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone

import httpx
import jwt as pyjwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.auth.jwt_handler import (
    PURPOSE_OAUTH_STATE, create_access_token, create_document_share_token, create_refresh_token,
    create_upload_token, sign_token,
)
from app.core.config import TEAMS_WEB_CLIENT_ID, settings
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.main.models.user import User
from app.modules.main.models.user_session import UserSession
from app.modules.main.routes import auth as auth_module
from app.modules.organization.models.approval import OrganizationSetting

PROBE = "/api/v1/notifications"          # any signed-in user, not under /auth (so the app lock applies)
DOMAIN = "premnathrail.com"


# ── guard rails: no outbound network and no write outside the in-memory DB ──────
@pytest.fixture(autouse=True)
def _no_network(monkeypatch, db):
    def refuse(*_a, **_k):
        raise RuntimeError("PT tests must not open network connections")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", refuse)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", refuse)
    monkeypatch.setattr(settings, "PORTAL_ADMIN_EMAIL", "")
    # PT-AUTH-01: every 403 / 500 is logged by basis_log through its OWN session, and the
    # Idempotency-Key middleware too; conftest does not redirect them, so they would open
    # the real DATABASE_URL from .env. Point both at this test's in-memory database.
    from sqlalchemy.orm import sessionmaker

    from app.middleware import idempotency
    from app.modules.main.services import basis_log
    factory = sessionmaker(bind=db.get_bind(), autoflush=False)
    monkeypatch.setattr(basis_log, "SESSION_FACTORY", factory)
    monkeypatch.setattr(idempotency, "session_factory", factory)

    def no_real_db(*_a, **_k):
        raise RuntimeError("PT tests must not open the configured (real) database")

    import app.db.session as real_session
    monkeypatch.setattr(real_session, "SessionLocal", no_real_db)
    yield


# ── fixtures / helpers (patterned on test_idor_enumeration.py) ──────────────────
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _user(db, local: str, *, role="user", active=True) -> User:
    u = User(email=f"{local}@{DOMAIN}", name=local.title(), role=role, is_active=active, granular_permissions=[])
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _session(db, user: User, *, state="unlocked", created_ago_min: float = 0, activity_ago_min: float | None = 0):
    raw, token_hash = create_refresh_token()
    s = UserSession(
        user_id=user.id, token_hash=token_hash, expires_at=_now() + timedelta(days=1),
        app_lock_state=state,
        app_activity_at=None if activity_ago_min is None else _now() - timedelta(minutes=activity_ago_min),
    )
    db.add(s)
    db.commit()
    if created_ago_min:
        s.created_at = _now() - timedelta(minutes=created_ago_min)
        db.commit()
    db.refresh(s)
    return s, raw


def _token(user: User, sid: int | None, minutes: int = 15) -> str:
    claims = {"sub": str(user.id), "email": user.email, "role": user.role}
    if sid is not None:
        claims["sid"] = sid
    return create_access_token(claims, minutes)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _b64(obj) -> str:
    raw = obj if isinstance(obj, bytes) else json.dumps(obj, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _security(db, **values):
    db.add(OrganizationSetting(key="security", value=values))
    db.commit()


# ════════════════════════════════════════════════════════════════════════════════
# A1 - token matrix on a protected route
# ════════════════════════════════════════════════════════════════════════════════
def test_valid_session_token_is_accepted(client, db):
    u = _user(db, "pt.valid")
    s, _ = _session(db, u)
    assert client.get(PROBE, headers=_bearer(_token(u, s.id))).status_code == 200


def _forged_tokens(u: User, sid: int) -> dict[str, str]:
    exp = int(time.time()) + 600
    claims = {"sub": str(u.id), "email": u.email, "role": "admin", "sid": sid, "exp": exp}
    alg_none = f"{_b64({'alg': 'none', 'typ': 'JWT'})}.{_b64(claims)}."
    wrong_key = pyjwt.encode(claims, "pt-not-the-server-key-" + "x" * 32, algorithm="HS256")
    # Signed with the raw SECRET_KEY, no iat: the pre-2026-11-28 format. The legacy
    # window closed on 2026-12-05 (jwt_handler.LEGACY_KEY_ACCEPT_UNTIL).
    legacy_raw_key = pyjwt.encode(claims, settings.SECRET_KEY, algorithm="HS256")
    # Other token purposes, signed by the server for something else.
    share = create_document_share_token("crm_document", 1)
    upload = create_upload_token({"sub": str(u.id), "folder": "x"})
    approval = sign_token("approval_mail", {"purpose": "approval_mail", "sid": 1, "uid": u.id}, expires=timedelta(hours=1))
    oauth_state = sign_token(PURPOSE_OAUTH_STATE, {"purpose": "oauth_state", "state": "s", "next": "/"},
                             expires=timedelta(minutes=5))
    # An access-key token that claims a purpose (key separation + purpose check).
    purpose_claim = create_access_token({"sub": str(u.id), "email": u.email, "sid": sid, "purpose": "doc_share"})
    return {
        "garbage": "not-a-jwt",
        "alg_none": alg_none,
        "wrong_key": wrong_key,
        "legacy_raw_key": legacy_raw_key,
        "expired": create_access_token({"sub": str(u.id), "email": u.email, "sid": sid}, minutes=-1),
        "share_token": share,
        "upload_token": upload,
        "approval_mail_token": approval,
        "oauth_state_token": oauth_state,
        "access_with_purpose": purpose_claim,
    }


@pytest.mark.parametrize("kind", [
    "garbage", "alg_none", "wrong_key", "legacy_raw_key", "expired", "share_token", "upload_token",
    "approval_mail_token", "oauth_state_token", "access_with_purpose",
])
def test_forged_or_foreign_tokens_are_refused(client, db, kind):
    u = _user(db, f"pt.forged.{kind.replace('_', '')}")
    s, _ = _session(db, u)
    tok = _forged_tokens(u, s.id)[kind]
    for headers, cookies in ((_bearer(tok), None), ({}, {"session_token": tok})):
        if cookies:
            client.cookies.set("session_token", tok)
        r = client.get(PROBE, headers=headers)
        client.cookies.clear()
        assert r.status_code == 401, (kind, r.status_code, r.text[:200])
        assert "Traceback" not in r.text and "jwt" not in r.text.lower()


def test_no_token_is_refused_before_the_route(client):
    r = client.get(PROBE)
    assert r.status_code == 401


def test_token_for_unknown_user_is_refused(client, db):
    u = _user(db, "pt.ghost")
    s, _ = _session(db, u)
    ghost = create_access_token({"sub": "987654", "email": "ghost@" + DOMAIN, "sid": s.id})
    assert client.get(PROBE, headers=_bearer(ghost)).status_code == 401


def test_deactivated_user_token_stops_at_once(client, db):
    u = _user(db, "pt.leaver")
    s, _ = _session(db, u)
    tok = _token(u, s.id)
    assert client.get(PROBE, headers=_bearer(tok)).status_code == 200
    u.is_active = False
    db.commit()
    assert client.get(PROBE, headers=_bearer(tok)).status_code == 401


def test_token_naming_another_users_session_is_refused(client, db):
    victim = _user(db, "pt.victim")
    attacker = _user(db, "pt.attacker")
    vs, _ = _session(db, victim)
    # A token of the attacker that points at the victim's session id.
    assert client.get(PROBE, headers=_bearer(_token(attacker, vs.id))).status_code == 401


def test_revoked_session_token_is_refused(client, db):
    u = _user(db, "pt.revoked")
    s, _ = _session(db, u)
    tok = _token(u, s.id)
    s.revoked_at, s.revoked_reason = _now(), "admin"
    db.commit()
    assert client.get(PROBE, headers=_bearer(tok)).status_code == 401


def test_sid_less_token_is_refused_in_production(client, db, monkeypatch):
    u = _user(db, "pt.nosid")
    monkeypatch.setattr(settings, "environment", "production")
    r = client.get(PROBE, headers=_bearer(_token(u, None)))
    assert r.status_code == 401 and "no session" in r.json()["detail"]


# ════════════════════════════════════════════════════════════════════════════════
# A1/A2 - refresh rotation, reuse, logout, revoke-all
# ════════════════════════════════════════════════════════════════════════════════
def _refresh(client, raw):
    client.cookies.set("refresh_token", raw)
    r = client.post("/api/v1/auth/refresh")
    client.cookies.clear()
    return r


def test_refresh_rotates_and_old_cookie_is_single_use(client, db):
    u = _user(db, "pt.rotate")
    s, raw = _session(db, u)
    r = _refresh(client, raw)
    assert r.status_code == 200
    db.refresh(s)
    assert s.revoked_reason == "rotated"
    successor = db.query(UserSession).filter(UserSession.user_id == u.id, UserSession.id != s.id).one()
    assert successor.revoked_at is None
    # Within the 30 s race grace the old cookie is refused but nothing else closes.
    r2 = _refresh(client, raw)
    assert r2.status_code == 401
    db.refresh(successor)
    assert successor.revoked_at is None


def test_reused_refresh_cookie_after_grace_closes_the_stolen_chain(client, db):
    u = _user(db, "pt.reuse")
    s, raw = _session(db, u)
    assert _refresh(client, raw).status_code == 200
    successor = db.query(UserSession).filter(UserSession.user_id == u.id, UserSession.id != s.id).one()
    db.refresh(s)
    s.revoked_at = s.revoked_at - timedelta(seconds=90)
    successor.created_at = s.revoked_at
    db.commit()
    r = _refresh(client, raw)
    assert r.status_code == 401 and "already-used" in r.json()["detail"]
    db.refresh(successor)
    assert successor.revoked_reason == "reuse"


def test_refresh_refused_for_deactivated_user_and_session_closed(client, db):
    u = _user(db, "pt.refresh.leaver", active=False)
    s, raw = _session(db, u)
    assert _refresh(client, raw).status_code == 401
    db.refresh(s)
    assert s.revoked_at is not None


def test_logout_with_expired_bearer_still_revokes_the_session(client, db):
    """Retest of 2026-09 finding S-11 (logout failed once the 15-minute token had expired)."""
    u = _user(db, "pt.logout")
    s, _ = _session(db, u)
    expired = _token(u, s.id, minutes=-5)
    r = client.post("/api/v1/auth/logout", headers=_bearer(expired))
    assert r.status_code == 200
    db.refresh(s)
    assert s.revoked_reason == "logout"


def test_logout_with_forged_bearer_revokes_nothing(client, db):
    u = _user(db, "pt.logout.forged")
    s, _ = _session(db, u)
    forged = pyjwt.encode({"sub": str(u.id), "sid": s.id, "exp": int(time.time()) + 60}, "x" * 40, algorithm="HS256")
    assert client.post("/api/v1/auth/logout", headers=_bearer(forged)).status_code == 200
    db.refresh(s)
    assert s.revoked_at is None


def test_logout_cookie_deletion_repeats_samesite_and_secure(client, db, monkeypatch):
    """Retest of S-37: deletion must carry the attributes the cookies were set with."""
    monkeypatch.setattr(settings, "SECURE_COOKIES", True)
    u = _user(db, "pt.logout.cookie")
    _s, raw = _session(db, u)
    client.cookies.set("refresh_token", raw)
    r = client.post("/api/v1/auth/logout")
    client.cookies.clear()
    cookies = [c.lower() for c in r.headers.get_list("set-cookie")]
    for name in ("session_token=", "refresh_token="):
        line = next(c for c in cookies if c.startswith(name))
        assert "samesite=none" in line and "secure" in line and "httponly" in line


def test_admin_revoke_all_cuts_live_access_tokens(client, db):
    admin = _user(db, "pt.admin", role="admin")
    a_s, _ = _session(db, admin)
    victim = _user(db, "pt.revoke.target")
    v1, _ = _session(db, victim)
    v2, _ = _session(db, victim)
    t1, t2 = _token(victim, v1.id), _token(victim, v2.id)
    assert client.get(PROBE, headers=_bearer(t1)).status_code == 200
    r = client.post(f"/api/v1/organization/security/users/{victim.id}/revoke-all",
                    headers={**_bearer(_token(admin, a_s.id)), "X-User-Active": "1"})
    assert r.status_code == 200 and r.json()["revoked"] == 2
    assert client.get(PROBE, headers=_bearer(t1)).status_code == 401
    assert client.get(PROBE, headers=_bearer(t2)).status_code == 401


def test_plain_user_cannot_revoke_other_users_sessions(client, db):
    plain = _user(db, "pt.plain")
    p_s, _ = _session(db, plain)
    victim = _user(db, "pt.revoke.victim2")
    v_s, _ = _session(db, victim)
    r = client.post(f"/api/v1/organization/security/users/{victim.id}/revoke-all",
                    headers={**_bearer(_token(plain, p_s.id)), "X-User-Active": "1"})
    assert r.status_code == 403
    db.refresh(v_s)
    assert v_s.revoked_at is None


# ════════════════════════════════════════════════════════════════════════════════
# A2 - app lock (423) and idle rules
# ════════════════════════════════════════════════════════════════════════════════
def test_new_sign_in_session_is_locked_on_data_routes(client, db):
    u = _user(db, "pt.locked")
    s, _ = _session(db, u, state="locked")
    r = client.get(PROBE, headers=_bearer(_token(u, s.id)))
    assert r.status_code == 423 and r.headers.get("X-App-Lock") == "locked"


def test_unlocked_session_relocks_after_idle_minutes(client, db):
    u = _user(db, "pt.idlelock")
    s, _ = _session(db, u, activity_ago_min=16)  # default app_lock_idle_minutes = 15
    assert client.get(PROBE, headers=_bearer(_token(u, s.id))).status_code == 423


def test_background_polling_does_not_refresh_activity(client, db):
    u = _user(db, "pt.polling")
    s, _ = _session(db, u, activity_ago_min=10)
    before = s.app_activity_at
    assert client.get(PROBE, headers=_bearer(_token(u, s.id))).status_code == 200  # no X-User-Active header
    db.refresh(s)
    assert s.app_activity_at == before


def test_refresh_keeps_the_lock_state(client, db):
    u = _user(db, "pt.lock.rotate")
    s, raw = _session(db, u, state="locked")
    assert _refresh(client, raw).status_code == 200
    successor = db.query(UserSession).filter(UserSession.user_id == u.id, UserSession.id != s.id).one()
    assert successor.app_lock_state == "locked"


def test_lock_cannot_be_dodged_with_path_tricks(client, db):
    u = _user(db, "pt.lock.path")
    s, _ = _session(db, u, state="locked")
    h = _bearer(_token(u, s.id))
    for path in ("/api/v1/auth/../notifications", "/api/v1/auth/%2e%2e/notifications", "/api/v1/notifications/"):
        r = client.get(path, headers=h)
        assert r.status_code in (400, 404, 423, 307), (path, r.status_code)
        assert r.status_code != 200


@pytest.mark.xfail(strict=True, reason="PT-AUTH-05 idle sign-out is measured from the session's creation "
                                       "(the last refresh), not from the last use: an active user is signed out")
def test_idle_signout_does_not_sign_out_an_active_user(client, db):
    # Admin sets "Idle sign-out" to 10 minutes; access tokens keep the 15-minute default.
    _security(db, idle_timeout_minutes=10)
    u = _user(db, "pt.idle.active")
    # Session opened 16 minutes ago; the person clicked something 1 minute ago.
    s, raw = _session(db, u, created_ago_min=16, activity_ago_min=1)
    s.last_used_at = _now() - timedelta(minutes=1)
    db.commit()
    r = _refresh(client, raw)
    assert r.status_code == 200, r.json()


def test_idle_signout_closes_an_untouched_session(client, db):
    _security(db, idle_timeout_minutes=10)
    u = _user(db, "pt.idle.untouched")
    s, raw = _session(db, u, created_ago_min=30, activity_ago_min=30)
    r = _refresh(client, raw)
    assert r.status_code == 401 and "inactivity" in r.json()["detail"]
    db.refresh(s)
    assert s.revoked_reason == "idle"


# ════════════════════════════════════════════════════════════════════════════════
# A1/A15 - Teams SSO with real RS256 signatures (mocked key list, no Microsoft)
# ════════════════════════════════════════════════════════════════════════════════
TENANT = "00000000-0000-4000-8000-0000000000aa"
CLIENT = "11111111-1111-4111-8111-111111111111"


@pytest.fixture
def teams(monkeypatch):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(pyjwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update({"kid": "pt-k1", "use": "sig"})
    jwks = {"keys": [jwk]}

    async def fake_fetch(tenant_id, *, force=False):
        assert tenant_id == TENANT
        return jwks

    async def no_admin_ids():
        return set()

    monkeypatch.setattr(settings, "AZURE_TENANT_ID", TENANT)
    monkeypatch.setattr(settings, "AZURE_CLIENT_ID", CLIENT)
    monkeypatch.setattr(settings, "DOMAIN_EMAIL", "@" + DOMAIN)
    monkeypatch.setattr(auth_module, "_fetch_jwks", fake_fetch)
    monkeypatch.setattr(auth_module, "get_azure_admin_ids", no_admin_ids)

    def make(*, signer=None, kid="pt-k1", **overrides) -> str:
        now = int(time.time())
        claims = {
            "aud": f"api://{CLIENT}", "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0", "tid": TENANT,
            "iat": now, "nbf": now - 5, "exp": now + 3600, "scp": "access_as_user", "azp": TEAMS_WEB_CLIENT_ID,
            "preferred_username": f"pt.teams@{DOMAIN}", "name": "PT Teams", "oid": "pt-oid-1",
        }
        claims.update(overrides)
        claims = {k: v for k, v in claims.items() if v is not None}
        return pyjwt.encode(claims, signer or key, algorithm="RS256", headers={"kid": kid})

    make.other_key = other
    make.public_pem = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    return make


def _teams_login(client, token):
    return client.post("/api/v1/auth/teams-token", json={"token": token})


def test_teams_valid_token_starts_a_locked_session(client, db, teams):
    r = _teams_login(client, teams())
    assert r.status_code == 200, r.json().get("detail")
    u = db.query(User).filter(User.email == f"pt.teams@{DOMAIN}").one()
    s = db.query(UserSession).filter(UserSession.user_id == u.id).one()
    assert s.app_lock_state == "locked"


@pytest.mark.parametrize("case", ["other_key", "hs256_with_public_key", "wrong_tenant", "wrong_audience",
                                  "expired", "not_yet_valid", "app_only", "no_scope", "unknown_client"])
def test_teams_bad_tokens_are_refused(client, db, teams, case):
    if case == "other_key":
        tok = teams(signer=teams.other_key)
    elif case == "hs256_with_public_key":
        now = int(time.time())
        claims = {"aud": f"api://{CLIENT}", "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0", "tid": TENANT,
                  "exp": now + 600, "scp": "access_as_user", "azp": TEAMS_WEB_CLIENT_ID,
                  "preferred_username": f"pt.teams@{DOMAIN}", "oid": "pt-oid-1"}
        head = _b64({"alg": "HS256", "typ": "JWT", "kid": "pt-k1"})
        body = _b64(claims)
        sig = hmac.new(teams.public_pem, f"{head}.{body}".encode(), hashlib.sha256).digest()
        tok = f"{head}.{body}.{_b64(sig)}"
    elif case == "wrong_tenant":
        tok = teams(tid="99999999-0000-4000-8000-000000000000")
    elif case == "wrong_audience":
        tok = teams(aud=f"api://evil.example/{CLIENT}")
    elif case == "expired":
        tok = teams(exp=int(time.time()) - 60)
    elif case == "not_yet_valid":
        tok = teams(nbf=int(time.time()) + 600)
    elif case == "app_only":
        tok = teams(scp=None, idtyp="app", roles=["x"])
    elif case == "no_scope":
        tok = teams(scp="User.Read")
    else:
        tok = teams(azp="22222222-2222-4222-8222-222222222222")
    r = _teams_login(client, tok)
    assert r.status_code == 401, (case, r.status_code, r.text[:200])
    assert db.query(UserSession).count() == 0


def test_teams_refuses_deactivated_and_exited_accounts(client, db, teams):
    off = _user(db, "pt.teams.off", active=False)
    off.azure_id = "pt-oid-off"
    exited = _user(db, "pt.teams.exited")  # still active: only the HR record says exited
    exited.azure_id = "pt-oid-exit"
    db.add(HrEmployeeProfile(user_id=exited.id, employment_status="exited"))
    db.commit()
    r1 = _teams_login(client, teams(preferred_username=off.email, oid="pt-oid-off"))
    r2 = _teams_login(client, teams(preferred_username=exited.email, oid="pt-oid-exit"))
    assert r1.status_code == 403 and r2.status_code == 403
    assert db.query(UserSession).count() == 0


def test_teams_refuses_other_domain_when_domain_is_configured(client, db, teams):
    r = _teams_login(client, teams(preferred_username="guest.vendor@outside.example", oid="pt-guest"))
    assert r.status_code == 403
    assert db.query(User).filter(User.email == "guest.vendor@outside.example").count() == 0


@pytest.mark.xfail(strict=True, reason="PT-AUTH-02 DOMAIN_EMAIL empty = every tenant account, including B2B "
                                       "guests, gets a portal account and session, even with environment=production")
def test_production_without_domain_setting_refuses_guest_accounts(client, db, teams, monkeypatch):
    monkeypatch.setattr(settings, "DOMAIN_EMAIL", "")
    monkeypatch.setattr(settings, "environment", "production")
    r = _teams_login(client, teams(preferred_username="guest.vendor@outside.example", oid="pt-guest"))
    assert r.status_code == 403, r.status_code  # never print the body: it carries a session token
    assert db.query(UserSession).count() == 0


def test_teams_previous_token_of_another_user_does_not_continue_their_session(client, db, teams):
    victim = _user(db, "pt.teams.victim")
    vs, _ = _session(db, victim, state="unlocked")
    stolen = _token(victim, vs.id, minutes=-1)
    r = client.post("/api/v1/auth/teams-token", json={"token": teams(), "previous_token": stolen})
    assert r.status_code == 200
    db.refresh(vs)
    assert vs.revoked_at is None  # the victim's session was not taken over
    me = db.query(User).filter(User.email == f"pt.teams@{DOMAIN}").one()
    mine = db.query(UserSession).filter(UserSession.user_id == me.id).one()
    assert mine.app_lock_state == "locked"  # the victim's unlocked state was not inherited


def test_teams_exchange_code_is_single_use(client):
    auth_module._teams_exchange_codes["pt-code"] = {"session_token": "a", "refresh_token": "", "expiry": time.time() + 60}
    assert client.post("/api/v1/auth/teams-exchange", json={"code": "pt-code"}).status_code == 200
    assert client.post("/api/v1/auth/teams-exchange", json={"code": "pt-code"}).status_code == 400


def test_teams_routes_need_json(client):
    r = client.post("/api/v1/auth/teams-token", content="token=x", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


def test_oauth_callback_refuses_state_without_matching_cookie(client):
    r = client.get("/api/v1/auth/callback?code=x&state=attacker-state", follow_redirects=False)
    assert r.status_code == 400 and "state" in r.json()["detail"]


@pytest.mark.parametrize("raw,expected", [
    ("/dashboard", "/dashboard"), ("//evil.example", "/"), ("https://evil.example", "/"),
    ("evil.example", "/"), ("/\\evil.example", "/\\evil.example"),
])
def test_next_path_is_kept_on_the_portal(raw, expected):
    # The callback prefixes FRONTEND_URL, so even "/\\evil" stays a path on the portal host.
    assert auth_module._safe_next_path(raw) == expected
