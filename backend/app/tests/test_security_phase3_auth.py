"""Security review 2026-11-26, phase 3: sign-in, sessions and log hygiene.

AUTH-10 (Teams token must be delegated, scoped, from a known client app),
AUTH-5 (identity by Microsoft id, never overwritten), AUTH-4 (refresh token
reuse), AUTH-7 (abuse-check exemption needs a recent token with a sid),
AUTH-11 (JWKS caching), SEC-9 (Secure cookies in production), SEC-IP (trusted
peer only), LOG-1/LOG-6 (token redaction), LOG-2 (no Microsoft/JWT-library text to the
client), LOG-3 (validation errors log no values).
"""
import asyncio
import base64
import json
import logging

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.exceptions import RequestValidationError
from jwt import InvalidTokenError
from pydantic import BaseModel, ValidationError
from starlette.requests import Request

from app.auth.jwt_handler import create_access_token, create_refresh_token, verify_access_token
from app.core.config import Settings, settings
from app.middleware import log_redaction
from app.middleware.error_handler import validation_error_handler
from app.middleware.owasp import _client_ip, _is_company_user, _token_user_key
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.main.models.user_session import UserSession
from app.modules.main.routes import auth as auth_module
from app.modules.organization.services import security as org_security
from app.tests.test_microsoft_oauth import seed_state
from app.tests.test_teams_sso import GOOD_KEYS, TEAMS_CLAIMS, keys_response, make_teams_token

TEAMS_URL = "/api/v1/auth/teams-token"


# ── helpers ──────────────────────────────────────────────────────────────────

def _teams_login(client, claims, token=None, jwks_response=None):
    """POST /auth/teams-token with the Microsoft token check patched to return `claims`."""
    auth_module._jwks_cache.clear()
    with patch("app.modules.main.routes.auth._verify_microsoft_token") as mock_decode, \
         patch("app.modules.main.routes.auth.httpx.AsyncClient") as mock_httpx:
        mock_decode.return_value = claims
        mock_httpx.return_value.__aenter__.return_value.get.return_value = jwks_response or keys_response()
        return client.post(TEAMS_URL, json={"token": token or make_teams_token()})


@pytest.fixture
def azure(monkeypatch):
    monkeypatch.setattr(settings, "AZURE_CLIENT_ID", "test-client-id")
    monkeypatch.setattr(settings, "AZURE_TENANT_ID", "test-tenant-id")
    monkeypatch.setattr(settings, "AZURE_SSO_CLIENT_IDS", "")


def _user(db, email, azure_id=None, active=True):
    u = User(email=email, name=email.split("@")[0], role="user", is_active=active, azure_id=azure_id)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _request(headers=None, client=("10.0.0.5", 1234), path="/api/v1/x", query=b""):
    return Request({
        "type": "http", "method": "GET", "path": path, "query_string": query,
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": client, "server": ("testserver", 80), "scheme": "http",
    })


# ── AUTH-10 ──────────────────────────────────────────────────────────────────

def test_teams_login_accepts_delegated_token_from_teams_client(client, db, azure):
    assert _teams_login(client, dict(TEAMS_CLAIMS)).status_code == 200


def test_teams_login_accepts_teams_web_client_and_portal_client(client, db, azure):
    for i, azp in enumerate(("5e3ce6c0-2b1f-4285-8d4b-75ee78787346", "test-client-id", "TEST-CLIENT-ID")):
        r = _teams_login(client, {**TEAMS_CLAIMS, "azp": azp, "oid": f"oid-{i}", "preferred_username": f"u{i}@premnathrail.com"})
        assert r.status_code == 200, r.text


def test_teams_login_refuses_app_only_token_without_scp(client, db, azure):
    claims = {k: v for k, v in TEAMS_CLAIMS.items() if k != "scp"}
    claims["roles"] = ["Some.Role"]
    r = _teams_login(client, claims)
    assert r.status_code == 401
    assert "application" in r.json()["detail"].lower()
    assert db.query(User).count() == 0


def test_teams_login_refuses_idtyp_app_even_with_scp(client, db, azure):
    r = _teams_login(client, {**TEAMS_CLAIMS, "idtyp": "app"})
    assert r.status_code == 401
    assert "application" in r.json()["detail"].lower()


def test_teams_login_requires_access_as_user_scope(client, db, azure):
    r = _teams_login(client, {**TEAMS_CLAIMS, "scp": "User.Read openid"})
    assert r.status_code == 401
    assert "access_as_user" in r.json()["detail"]


def test_teams_login_refuses_unknown_client_app_and_says_how_to_fix(client, db, azure):
    r = _teams_login(client, {**TEAMS_CLAIMS, "azp": "99999999-0000-0000-0000-000000000000"})
    assert r.status_code == 401
    detail = r.json()["detail"]
    assert "AZURE_SSO_CLIENT_IDS" in detail and "99999999-0000-0000-0000-000000000000" in detail
    assert db.query(User).count() == 0


def test_teams_login_accepts_extra_client_from_setting(client, db, azure, monkeypatch):
    monkeypatch.setattr(settings, "AZURE_SSO_CLIENT_IDS", "aaaa-1111, bbbb-2222")
    assert _teams_login(client, {**TEAMS_CLAIMS, "azp": "bbbb-2222"}).status_code == 200


def test_teams_login_uses_appid_for_v1_tokens(client, db, azure):
    claims = {k: v for k, v in TEAMS_CLAIMS.items() if k != "azp"}
    assert _teams_login(client, {**claims, "appid": "1fec8e78-bce4-4aaf-ab1b-5451cc387264"}).status_code == 200
    r = _teams_login(client, {**claims, "appid": "not-allowed"})
    assert r.status_code == 401


def test_teams_login_refuses_token_without_email(client, db, azure):
    for claims in ({**TEAMS_CLAIMS, "preferred_username": ""}, {**TEAMS_CLAIMS, "preferred_username": "no-at-sign"}):
        r = _teams_login(client, claims)
        assert r.status_code == 403
        assert "email" in r.json()["detail"].lower()
    assert db.query(User).count() == 0


def test_teams_login_failure_messages_do_not_echo_library_text(client, db, azure):
    auth_module._jwks_cache.clear()
    with patch("app.modules.main.routes.auth._verify_microsoft_token", side_effect=InvalidTokenError("Signature verification failed SECRET-DETAIL")), \
         patch("app.modules.main.routes.auth.httpx.AsyncClient") as mock_httpx:
        mock_httpx.return_value.__aenter__.return_value.get.return_value = keys_response()
        r = client.post(TEAMS_URL, json={"token": make_teams_token()})
    assert r.status_code == 401
    assert "SECRET-DETAIL" not in r.text and "Signature verification" not in r.text
    assert "teams" in r.json()["detail"].lower()


# ── AUTH-5 ───────────────────────────────────────────────────────────────────

def test_sign_in_finds_user_by_azure_id_before_email(client, db, azure):
    existing = _user(db, "old.name@premnathrail.com", azure_id="azure-oid-1")
    r = _teams_login(client, {**TEAMS_CLAIMS, "preferred_username": "renamed@premnathrail.com"})
    assert r.status_code == 200
    assert db.query(User).count() == 1
    sid = verify_access_token(r.json()["access_token"])
    assert sid["sub"] == str(existing.id)


def test_sign_in_matches_email_case_insensitively_and_binds_id_once(client, db, azure):
    existing = _user(db, "Mixed.Case@Premnathrail.com", azure_id=None)
    r = _teams_login(client, {**TEAMS_CLAIMS, "preferred_username": "mixed.case@premnathrail.com"})
    assert r.status_code == 200
    assert db.query(User).count() == 1
    db.refresh(existing)
    assert existing.azure_id == "azure-oid-1"


def test_teams_sign_in_refused_when_email_belongs_to_another_microsoft_account(client, db, azure):
    victim = _user(db, "teamsuser@premnathrail.com", azure_id="the-real-oid")
    r = _teams_login(client, {**TEAMS_CLAIMS, "oid": "someone-elses-oid"})
    assert r.status_code == 403
    assert "different Microsoft account" in r.json()["detail"] and "Users" in r.json()["detail"]
    db.refresh(victim)
    assert victim.azure_id == "the-real-oid"
    assert "session_token" not in r.cookies
    failed = db.query(AuditLog).filter(AuditLog.action == "login_failed").all()
    assert failed and "different Microsoft account" in failed[-1].summary


def test_browser_callback_refused_when_email_belongs_to_another_microsoft_account(client, db):
    victim = _user(db, "john@premnathrail.com", azure_id="the-real-oid")
    with patch("app.modules.main.routes.auth.exchange_code_for_token") as ex, \
         patch("app.modules.main.routes.auth.get_microsoft_user_profile") as prof:
        ex.return_value = {"access_token": "t"}
        prof.return_value = {"id": "intruder-oid", "mail": "John@PremnathRail.com", "displayName": "Intruder"}
        seed_state(client, "s-conflict")
        r = client.get("/api/v1/auth/callback?code=c&state=s-conflict", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["location"].endswith("/login?error=linked")
    assert "session_token" not in r.cookies
    db.refresh(victim)
    assert victim.azure_id == "the-real-oid" and victim.name != "Intruder"


def test_browser_callback_never_overwrites_a_stored_azure_id(client, db):
    existing = _user(db, "john@premnathrail.com", azure_id="oid-keep")
    with patch("app.modules.main.routes.auth.exchange_code_for_token") as ex, \
         patch("app.modules.main.routes.auth.get_microsoft_user_profile") as prof:
        ex.return_value = {"access_token": "t"}
        prof.return_value = {"id": "oid-keep", "mail": "john@premnathrail.com", "displayName": "John"}
        seed_state(client, "s-same")
        r = client.get("/api/v1/auth/callback?code=c&state=s-same", follow_redirects=False)
    assert r.status_code == 302 and r.cookies.get("session_token")
    db.refresh(existing)
    assert existing.azure_id == "oid-keep"


# ── AUTH-2 / AUTH-3 / LOG-2 on the browser callback ──────────────────────────

def test_callback_does_not_echo_microsoft_error_text(client, db):
    with patch("app.modules.main.routes.auth.exchange_code_for_token", side_effect=ValueError("OAuth error: AADSTS70008 internal-secret")):
        seed_state(client, "s-err")
        r = client.get("/api/v1/auth/callback?code=c&state=s-err", follow_redirects=False)
    assert r.status_code == 400
    assert "AADSTS" not in r.text and "internal-secret" not in r.text
    assert "sign in again" in r.json()["detail"].lower()


# ── AUTH-4: refresh token reuse ──────────────────────────────────────────────

def _session(db, user, *, created_ago=0.0, rotated_ago_seconds=None, user_agent=None):
    raw, token_hash = create_refresh_token()
    now = datetime.now(timezone.utc)
    s = UserSession(user_id=user.id, token_hash=token_hash, expires_at=now + timedelta(days=5),
                    created_at=now - timedelta(seconds=created_ago), user_agent=user_agent)
    if rotated_ago_seconds is not None:
        s.revoked_at = now - timedelta(seconds=rotated_ago_seconds)
        s.revoked_reason = "rotated"
    db.add(s)
    db.commit()
    return raw, s


def _refresh(client, raw):
    return client.post("/api/v1/auth/refresh", headers={"Cookie": f"refresh_token={raw}"})


def test_reusing_a_rotated_token_closes_only_its_own_chain(client, db):
    """N4: the laptop's chain S0 -> S1 -> S2 is closed at its live end (S2); the
    phone's sessions - even one made right after S0's rotation - and other
    accounts stay signed in."""
    user = _user(db, "reuse@premnathrail.com")
    old_raw, s0 = _session(db, user, created_ago=1000, rotated_ago_seconds=300, user_agent="laptop")
    _, phone_old = _session(db, user, created_ago=5000, user_agent="phone")
    _, phone_decoy = _session(db, user, created_ago=299, user_agent="phone")  # created in S0's rotation window
    _, s1 = _session(db, user, created_ago=299.5, rotated_ago_seconds=200, user_agent="laptop")
    _, s2 = _session(db, user, created_ago=199.5, user_agent="laptop")
    other = _user(db, "bystander@premnathrail.com")
    _, other_live = _session(db, other, created_ago=299)

    r = _refresh(client, old_raw)

    assert r.status_code == 401
    assert "Session ended for safety; sign in again" in r.json()["detail"]
    assert "other devices stay signed in" in r.json()["detail"]
    db.expire_all()
    assert db.get(UserSession, s2.id).revoked_reason == "reuse"
    assert db.get(UserSession, s1.id).revoked_reason == "rotated"  # history untouched
    assert db.get(UserSession, phone_old.id).revoked_at is None
    assert db.get(UserSession, phone_decoy.id).revoked_at is None
    assert db.get(UserSession, other_live.id).revoked_at is None
    audit = db.query(AuditLog).filter(AuditLog.action == "session_reuse", AuditLog.performed_by_id == user.id).all()
    assert len(audit) == 1 and "1 live session" in audit[0].summary and f"session {s0.id}" in audit[0].summary


def test_reuse_with_no_live_descendant_closes_nothing_but_is_audited(client, db):
    user = _user(db, "orphan@premnathrail.com")
    old_raw, _ = _session(db, user, created_ago=1000, rotated_ago_seconds=300)
    _, other_device = _session(db, user, created_ago=4000, user_agent="phone")

    r = _refresh(client, old_raw)

    assert r.status_code == 401 and "Session ended for safety" in r.json()["detail"]
    db.expire_all()
    assert db.get(UserSession, other_device.id).revoked_at is None
    audit = db.query(AuditLog).filter(AuditLog.action == "session_reuse", AuditLog.performed_by_id == user.id).all()
    assert len(audit) == 1 and "0 live session" in audit[0].summary


def test_reuse_just_after_rotation_is_a_race_not_theft(client, db):
    user = _user(db, "race@premnathrail.com")
    old_raw, _ = _session(db, user, created_ago=500, rotated_ago_seconds=3)
    _, live = _session(db, user, created_ago=2.5)

    r = _refresh(client, old_raw)

    assert r.status_code == 401
    assert "Session ended for safety" not in r.json()["detail"]
    db.expire_all()
    assert db.get(UserSession, live.id).revoked_at is None
    assert db.query(AuditLog).filter(AuditLog.action == "session_reuse").count() == 0


def test_normal_refresh_still_rotates(client, db):
    user = _user(db, "normal@premnathrail.com")
    raw, session = _session(db, user)
    r = _refresh(client, raw)
    assert r.status_code == 200 and r.cookies.get("session_token")
    db.expire_all()
    assert db.get(UserSession, session.id).revoked_reason == "rotated"


# ── AUTH-7: abuse-check exemption ────────────────────────────────────────────

def _bearer(claims, minutes=15):
    return _request({"Authorization": "Bearer " + create_access_token(claims, minutes)})


STAFF = {"sub": "7", "email": "staff@premnathrail.com", "role": "user"}


def test_exemption_needs_a_sid_claim():
    assert _is_company_user(_bearer({**STAFF, "sid": 5})) is True
    assert _is_company_user(_bearer(STAFF)) is False
    assert _token_user_key(_bearer(STAFF)) is None
    assert _token_user_key(_bearer({**STAFF, "sid": 5})) == "user:7"


def test_exemption_ends_an_hour_after_expiry():
    just_lapsed = _bearer({**STAFF, "sid": 5}, minutes=-30)
    long_dead = _bearer({**STAFF, "sid": 5}, minutes=-180)
    assert _is_company_user(just_lapsed) is True
    assert _is_company_user(long_dead) is False
    assert _token_user_key(long_dead) is None


def test_exemption_refuses_share_tokens_and_foreign_domains():
    assert _is_company_user(_bearer({**STAFF, "sid": 5, "purpose": "doc_share"})) is False
    assert _is_company_user(_bearer({**STAFF, "sid": 5, "email": "x@outside-vendor.com"})) is False


# ── AUTH-11: JWKS cache ──────────────────────────────────────────────────────

def _fetch(resp_by_call, **kw):
    calls = []

    async def get(*a, **k):
        calls.append(1)
        return resp_by_call[min(len(calls) - 1, len(resp_by_call) - 1)]

    with patch("app.modules.main.routes.auth.httpx.AsyncClient") as mock_httpx:
        mock_httpx.return_value.__aenter__.return_value.get = get
        result = asyncio.run(auth_module._fetch_jwks("tenant-x", **kw))
    return result, len(calls)


def test_jwks_error_answers_are_not_cached():
    auth_module._jwks_cache.clear()
    for bad in (keys_response(status=500, body={"error": "boom"}), keys_response(status=200, body={"keys": []}),
                keys_response(status=200, body={"nokeys": 1})):
        _fetch([bad])
        assert auth_module._get_cached_jwks("tenant-x") is None


def test_jwks_good_answer_is_cached_then_reused():
    auth_module._jwks_cache.clear()
    result, calls = _fetch([keys_response()])
    assert result == GOOD_KEYS and calls == 1
    _, calls_again = _fetch([keys_response()])
    assert calls_again == 0
    _, calls_forced = _fetch([keys_response()], force=True)
    assert calls_forced == 1


def test_unknown_kid_refetches_once(client, db, azure):
    auth_module._jwks_cache.clear()
    auth_module._set_cached_jwks("test-tenant-id", {"keys": [{"kid": "old-key"}]})
    header = base64.urlsafe_b64encode(json.dumps({"alg": "RS256", "kid": "new-key"}).encode()).rstrip(b"=").decode()
    token = make_teams_token()
    body = token.split(".")[1]
    token = f"{header}.{body}.c2lnbmF0dXJl"  # a decodable signature segment, as in a real token
    calls = []

    async def get(*a, **k):
        calls.append(1)
        return MagicMock(status_code=200, json=lambda: {"keys": [{"kid": "new-key"}]})

    with patch("app.modules.main.routes.auth._verify_microsoft_token", return_value=dict(TEAMS_CLAIMS)), \
         patch("app.modules.main.routes.auth.httpx.AsyncClient") as mock_httpx:
        mock_httpx.return_value.__aenter__.return_value.get = get
        r = client.post(TEAMS_URL, json={"token": token})
    assert r.status_code == 200
    assert len(calls) == 1


# ── SEC-9 ────────────────────────────────────────────────────────────────────

STRONG = "x" * 40


def _settings(**kw):
    base = dict(_env_file=None, SECRET_KEY=STRONG, database_url="sqlite://")
    base.update(kw)
    return Settings(**base)


def test_production_forces_secure_cookies_when_unset():
    assert _settings(environment="production").SECURE_COOKIES is True


def test_public_frontend_url_forces_secure_cookies_when_unset():
    assert _settings(FRONTEND_URL="https://erp.example.com").SECURE_COOKIES is True


def test_explicit_false_on_public_url_is_overridden_with_a_warning(caplog):
    with caplog.at_level(logging.WARNING, logger="app.config"):
        cfg = _settings(environment="production", FRONTEND_URL="https://erp.example.com", SECURE_COOKIES=False)
    assert cfg.SECURE_COOKIES is True
    assert "SECURE_COOKIES is set to false" in caplog.text and "forcing Secure cookies on" in caplog.text


def test_unset_flag_on_public_url_is_corrected_without_a_warning(caplog):
    with caplog.at_level(logging.WARNING, logger="app.config"):
        assert _settings(environment="production").SECURE_COOKIES is True
    assert "SECURE_COOKIES" not in caplog.text


def test_local_dev_keeps_plain_cookies_and_explicit_true_stays():
    assert _settings().SECURE_COOKIES is False  # laptop: localhost defaults
    assert _settings(SECURE_COOKIES=False).SECURE_COOKIES is False
    assert _settings(environment="production", SECURE_COOKIES=True).SECURE_COOKIES is True


def test_private_network_http_dev_origin_keeps_plain_cookies_outside_production():
    for origin in ("http://192.168.1.20:3000", "http://10.0.0.7:3000", "http://172.20.1.1:3000", "http://devbox.local:3000"):
        cfg = _settings(FRONTEND_URL=origin, ALLOWED_ORIGINS=f"{origin},http://localhost:3000")
        assert cfg.SECURE_COOKIES is False, origin


def test_private_network_origin_is_public_in_production_and_https_is_always_public():
    assert _settings(environment="production", FRONTEND_URL="http://192.168.1.20:3000").SECURE_COOKIES is True
    assert _settings(FRONTEND_URL="https://192.168.1.20:3000").SECURE_COOKIES is True
    assert _settings(FRONTEND_URL="http://8.8.8.8:3000").SECURE_COOKIES is True


# ── SEC-IP ───────────────────────────────────────────────────────────────────

def test_forwarded_for_from_untrusted_peer_is_ignored(monkeypatch):
    monkeypatch.setattr(settings, "TRUSTED_PROXIES", "")
    req = _request({"X-Forwarded-For": "6.6.6.6"}, client=("10.0.0.5", 1))
    assert _client_ip(req) == "10.0.0.5"
    assert org_security.client_ip(req) == "10.0.0.5"


def test_forwarded_for_from_trusted_proxy_is_honoured(monkeypatch):
    monkeypatch.setattr(settings, "TRUSTED_PROXIES", "10.0.0.5")
    req = _request({"X-Forwarded-For": "6.6.6.6, 10.0.0.5"}, client=("10.0.0.5", 1))
    assert org_security.client_ip(req) == "6.6.6.6"


def test_forwarded_for_is_read_from_the_right_not_the_client_written_left(monkeypatch):
    """N3: Traefik and Next append, so the left entry is whatever the client wrote."""
    monkeypatch.setattr(settings, "TRUSTED_PROXIES", "10.0.0.5,172.18.0.2")
    # client wrote 6.6.6.6; the outer proxy saw 203.0.113.9; one more of our own proxies on the right
    req = _request({"X-Forwarded-For": "6.6.6.6, 203.0.113.9, 172.18.0.2"}, client=("10.0.0.5", 1))
    assert _client_ip(req) == "203.0.113.9"
    assert org_security.client_ip(req) == "203.0.113.9"
    # a single proxy hop: the one real client address
    assert _client_ip(_request({"X-Forwarded-For": "203.0.113.9"}, client=("10.0.0.5", 1))) == "203.0.113.9"


def test_forwarded_for_all_trusted_or_garbage_falls_back_to_the_peer(monkeypatch):
    monkeypatch.setattr(settings, "TRUSTED_PROXIES", "10.0.0.5,172.18.0.2")
    assert _client_ip(_request({"X-Forwarded-For": "172.18.0.2, 10.0.0.5"}, client=("10.0.0.5", 1))) == "10.0.0.5"
    assert _client_ip(_request({"X-Forwarded-For": "1.2.3.4, not-an-ip"}, client=("10.0.0.5", 1))) == "10.0.0.5"
    assert _client_ip(_request({"X-Forwarded-For": "  ,  "}, client=("10.0.0.5", 1))) == "10.0.0.5"


def test_audit_context_ip_follows_the_trusted_peer_rule(monkeypatch):
    from app.core.audit_context import AuditContextMiddleware, get_request_ip

    monkeypatch.setattr(settings, "TRUSTED_PROXIES", "")
    seen = []

    async def call_next(request):
        seen.append(get_request_ip())
        return MagicMock()

    asyncio.run(AuditContextMiddleware(app=MagicMock()).dispatch(
        _request({"X-Forwarded-For": "6.6.6.6"}, client=("10.0.0.5", 1)), call_next))
    assert seen == ["10.0.0.5"]


def test_error_log_ip_follows_the_trusted_peer_rule(monkeypatch):
    from app.modules.main.models.grc import SystemErrorLog
    from app.modules.main.services import basis_log

    monkeypatch.setattr(settings, "TRUSTED_PROXIES", "")
    added = []
    fake_db = MagicMock()
    fake_db.add.side_effect = added.append
    monkeypatch.setattr(basis_log, "_session", lambda: fake_db)
    basis_log.record_error("ref-1", _request({"X-Forwarded-For": "6.6.6.6"}, query=b"t=abc&limit=5"), RuntimeError("x"), None)
    row = next(a for a in added if isinstance(a, SystemErrorLog))
    assert row.ip_address == "10.0.0.5"
    assert "abc" not in row.query_string and "limit=5" in row.query_string


# ── LOG-1 / LOG-6 ────────────────────────────────────────────────────────────

def test_redact_urls_blanks_token_and_t_everywhere():
    assert log_redaction.redact_urls("/api/v1/crm/documents/3/shared-content?token=abc.def&x=1") == \
        "/api/v1/crm/documents/3/shared-content?token=REDACTED&x=1"
    assert log_redaction.redact_urls("/any/path?a=1&t=SECRET") == "/any/path?a=1&t=REDACTED"
    assert log_redaction.redact_urls("/x?limit=5&start=2") == "/x?limit=5&start=2"
    # N9: the one-time Microsoft sign-in code
    assert log_redaction.redact_urls("/api/v1/auth/callback?code=0.AAA-bbb&state=xyz") == \
        "/api/v1/auth/callback?code=REDACTED&state=xyz"


def test_access_log_filter_covers_share_links_and_is_installed_once():
    log_redaction.install()
    log_redaction.install()
    access = logging.getLogger("uvicorn.access")
    assert sum(isinstance(f, log_redaction.RedactSecretsFilter) for f in access.filters) == 1
    rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                            ("1.2.3.4", "GET", "/api/v1/crm/documents/9/shared-content?token=abc.def.ghi", "1.1", 200), None)
    for f in access.filters:
        f.filter(rec)
    assert "abc.def.ghi" not in rec.getMessage() and "token=REDACTED" in rec.getMessage()


def test_injection_warning_does_not_log_share_token(client, caplog):
    secret = "SECRETSHARETOKEN"
    with caplog.at_level(logging.WARNING, logger="owasp"):
        r = client.get(f"/api/v1/crm/documents/3/shared-content?token={secret}&q=<script>x</script>")
    assert r.status_code == 400
    assert any("Injection attempt" in m for m in caplog.messages)
    assert secret not in caplog.text


# ── LOG-3 ────────────────────────────────────────────────────────────────────

def test_validation_errors_are_logged_without_submitted_values(caplog):
    class Body(BaseModel):
        amount: int

    try:
        Body.model_validate({"amount": "my-password-hunter2"})
    except ValidationError as ve:
        exc = RequestValidationError(ve.errors())
    with caplog.at_level(logging.WARNING):
        response = asyncio.run(validation_error_handler(_request(path="/api/v1/thing"), exc))
    assert response.status_code == 422
    assert "hunter2" not in caplog.text
    assert "amount" in caplog.text and "int_parsing" in caplog.text
