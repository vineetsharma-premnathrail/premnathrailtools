"""Security phase 4: PyJWT instead of python-jose, and one signing key per token type (SEC-K).

- Our tokens are signed with a key derived from SECRET_KEY per purpose, so a token of one
  purpose fails the signature check for every other purpose.
- Tokens issued before the change (signed with the raw SECRET_KEY) still work until
  jwt_handler.LEGACY_KEY_ACCEPT_UNTIL, so nobody is logged out and no mailed link dies.
- Microsoft RS256 tokens are checked against the tenant's JWK set (key picked by kid);
  other algorithms are refused.
- The security headers (nosniff, HSTS) are on every /api response, including the 401/400
  answers the middleware gives itself.
"""
import time
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import jwt as pyjwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.auth import jwt_handler as jh
from app.core.config import settings
from app.modules.main.models.user import User
from app.modules.main.routes import auth as auth_module
from app.modules.organization.services import approval_mail

PURPOSES = ["access", "share", "upload", "approval_mail", "oauth_state"]
AFTER_CUTOFF = datetime(2026, 12, 6, tzinfo=timezone.utc)
BEFORE_CUTOFF = datetime(2026, 11, 28, tzinfo=timezone.utc)


def _legacy(claims: dict, minutes: int = 60) -> str:
    """A token as the OLD code made it: raw SECRET_KEY, no iat."""
    return pyjwt.encode({**claims, "exp": int(time.time()) + minutes * 60}, settings.SECRET_KEY, algorithm="HS256")


def _legacy_claims() -> dict:
    return {
        "access": ({"sub": "5", "email": "a@premnathrail.com", "sid": 9}, None),
        "share": ({"purpose": "doc_share", "doc_type": "inquiry", "doc_id": 7}, None),
        "upload": ({"purpose": "direct_upload", "folder": "x"}, None),
        "approval_mail": ({"purpose": "approval_mail", "sid": 3, "uid": 4}, None),
    }


# ── key derivation ───────────────────────────────────────────────────────────

def test_each_purpose_has_its_own_32_byte_key_different_from_secret():
    keys = [jh.key_for(p) for p in PURPOSES]
    assert len(set(keys)) == len(PURPOSES)
    assert all(len(k) == 32 for k in keys)
    assert settings.SECRET_KEY.encode() not in keys


def test_new_tokens_verify_only_with_their_derived_key():
    token = jh.create_access_token({"sub": "1", "email": "a@premnathrail.com", "sid": 2})
    claims = pyjwt.decode(token, jh.key_for("access"), algorithms=["HS256"])
    assert claims["sub"] == "1" and "iat" in claims and "exp" in claims
    with pytest.raises(pyjwt.InvalidSignatureError):
        pyjwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    assert jh.verify_access_token(token)["sid"] == 2


def test_every_token_type_round_trips():
    assert jh.verify_document_share_token(jh.create_document_share_token("inquiry", 7), "inquiry", 7)
    assert jh.verify_upload_token(jh.create_upload_token({"folder": "x"}))["folder"] == "x"
    assert approval_mail.read_token(approval_mail.make_token(3, 4)) == (3, 4)
    assert jh.decode_token(
        jh.sign_token("oauth_state", {"purpose": "oauth_state", "state": "s"}, expires=timedelta(minutes=5)),
        "oauth_state", claim_purpose="oauth_state",
    )["state"] == "s"


def test_share_link_rejects_another_document_or_type():
    token = jh.create_document_share_token("inquiry", 7)
    assert not jh.verify_document_share_token(token, "inquiry", 8)
    assert not jh.verify_document_share_token(token, "tender", 7)


# ── key separation: a token cannot be used as another purpose ────────────────

def test_tokens_of_one_purpose_are_refused_by_every_other():
    share = jh.create_document_share_token("inquiry", 7)
    upload = jh.create_upload_token({"folder": "x"})
    approval = approval_mail.make_token(3, 4)
    access = jh.create_access_token({"sub": "1", "sid": 2})
    assert jh.verify_access_token(share) is None
    assert jh.verify_access_token(upload) is None
    assert jh.verify_access_token(approval) is None
    assert jh.verify_upload_token(share) is None
    assert jh.verify_upload_token(access) is None
    assert not jh.verify_document_share_token(upload, "inquiry", 7)
    assert not jh.verify_document_share_token(access, "inquiry", 7)
    assert approval_mail.read_token(share) is None
    assert approval_mail.read_token(access) is None
    assert approval_mail.read_token(upload) is None


def test_forged_purpose_claim_on_a_session_token_does_not_help():
    # Someone holding a valid session token cannot just re-label it: the claim is signed,
    # and re-signing needs the other purpose's key.
    forged = pyjwt.encode(
        {"purpose": "doc_share", "doc_type": "inquiry", "doc_id": 7, "exp": int(time.time()) + 600},
        jh.key_for("access"), algorithm="HS256",
    )
    assert not jh.verify_document_share_token(forged, "inquiry", 7)
    forged_access = pyjwt.encode(
        {"sub": "1", "sid": 2, "exp": int(time.time()) + 600}, jh.key_for("share"), algorithm="HS256"
    )
    assert jh.verify_access_token(forged_access) is None


def test_purpose_claim_is_still_checked_with_the_right_key():
    # Right key, wrong purpose claim (e.g. a bug): still refused.
    wrong_claim = pyjwt.encode(
        {"purpose": "direct_upload", "doc_type": "inquiry", "doc_id": 7, "exp": int(time.time()) + 600},
        jh.key_for("share"), algorithm="HS256",
    )
    assert not jh.verify_document_share_token(wrong_claim, "inquiry", 7)
    # A session token never carries a purpose claim.
    labelled = pyjwt.encode(
        {"sub": "1", "sid": 2, "purpose": "doc_share", "exp": int(time.time()) + 600},
        jh.key_for("access"), algorithm="HS256",
    )
    assert jh.verify_access_token(labelled) is None
    assert jh.read_session_claims(labelled) is None


def test_expired_and_garbage_tokens_are_refused():
    expired = jh.create_access_token({"sub": "1", "sid": 2}, minutes=-5)
    assert jh.verify_access_token(expired) is None
    # Just-lapsed session token: still identifies its sender when expiry is not checked.
    assert jh.read_session_claims(expired, verify_exp=False)["sid"] == 2
    assert jh.read_session_claims(expired, verify_exp=True) is None
    for junk in ("", "abc", "a.b.c", None):
        assert jh.verify_access_token(junk) is None


# ── algorithm confusion ──────────────────────────────────────────────────────

def _none_token(claims: dict) -> str:
    return pyjwt.encode(claims, key=None, algorithm="none")


def test_alg_none_is_refused_everywhere():
    claims = {"sub": "1", "sid": 2, "exp": int(time.time()) + 600}
    assert jh.verify_access_token(_none_token(claims)) is None
    assert not jh.verify_document_share_token(
        _none_token({"purpose": "doc_share", "doc_type": "inquiry", "doc_id": 7, "exp": claims["exp"]}), "inquiry", 7)
    assert approval_mail.read_token(_none_token({"purpose": "approval_mail", "sid": 3, "uid": 4, "exp": claims["exp"]})) is None


def test_other_hmac_algorithms_are_refused():
    claims = {"sub": "1", "sid": 2, "exp": int(time.time()) + 600}
    token = pyjwt.encode(claims, jh.key_for("access"), algorithm="HS512")
    assert jh.verify_access_token(token) is None


# ── legacy key window ────────────────────────────────────────────────────────

@pytest.mark.parametrize("kind", ["access", "share", "upload", "approval_mail"])
def test_legacy_tokens_are_accepted_before_the_cutoff(monkeypatch, kind):
    monkeypatch.setattr(jh, "_now", lambda: BEFORE_CUTOFF)
    claims, _ = _legacy_claims()[kind]
    token = _legacy(claims)
    if kind == "access":
        assert jh.verify_access_token(token)["sid"] == 9
    elif kind == "share":
        assert jh.verify_document_share_token(token, "inquiry", 7)
    elif kind == "upload":
        assert jh.verify_upload_token(token)["folder"] == "x"
    else:
        assert approval_mail.read_token(token) == (3, 4)


@pytest.mark.parametrize("kind", ["access", "share", "upload", "approval_mail"])
def test_legacy_tokens_are_refused_after_the_cutoff(monkeypatch, kind):
    monkeypatch.setattr(jh, "_now", lambda: AFTER_CUTOFF)
    claims, _ = _legacy_claims()[kind]
    token = _legacy(claims)
    if kind == "access":
        assert jh.verify_access_token(token) is None
    elif kind == "share":
        assert not jh.verify_document_share_token(token, "inquiry", 7)
    elif kind == "upload":
        assert jh.verify_upload_token(token) is None
    else:
        assert approval_mail.read_token(token) is None


def test_cutoff_constant_covers_the_longest_lived_token_but_stays_short():
    # 7-day share links + margin; under two weeks so the raw-key window stays short.
    delta = jh.LEGACY_KEY_ACCEPT_UNTIL - jh.LEGACY_KEY_ISSUED_BEFORE
    assert timedelta(days=7) <= delta <= timedelta(days=14)


def test_derived_tokens_keep_working_after_the_cutoff(monkeypatch):
    token = jh.create_access_token({"sub": "1", "sid": 2})
    share = jh.create_document_share_token("inquiry", 7)
    monkeypatch.setattr(jh, "_now", lambda: AFTER_CUTOFF)
    assert jh.verify_access_token(token)["sid"] == 2
    assert jh.verify_document_share_token(share, "inquiry", 7)


def test_legacy_token_claiming_to_be_new_is_refused_even_before_the_cutoff(monkeypatch):
    monkeypatch.setattr(jh, "_now", lambda: BEFORE_CUTOFF)
    token = pyjwt.encode(
        {"sub": "1", "sid": 2, "iat": int(AFTER_CUTOFF.timestamp()), "exp": int(time.time()) + 600},
        settings.SECRET_KEY, algorithm="HS256",
    )
    assert jh.verify_access_token(token) is None


def test_expired_legacy_token_is_still_refused_in_the_window(monkeypatch):
    monkeypatch.setattr(jh, "_now", lambda: BEFORE_CUTOFF)
    assert jh.verify_access_token(_legacy({"sub": "1", "sid": 2}, minutes=-5)) is None


def test_legacy_token_cannot_cross_purposes_in_the_window(monkeypatch):
    # Raw-key tokens are not separated by key, so the purpose claim does the work.
    monkeypatch.setattr(jh, "_now", lambda: BEFORE_CUTOFF)
    legacy_share = _legacy(_legacy_claims()["share"][0])
    assert jh.verify_access_token(legacy_share) is None
    assert jh.verify_upload_token(legacy_share) is None
    assert approval_mail.read_token(legacy_share) is None
    legacy_access = _legacy(_legacy_claims()["access"][0])
    assert not jh.verify_document_share_token(legacy_access, "inquiry", 7)


def test_legacy_session_token_still_opens_the_api(client, db, monkeypatch):
    """No forced re-login: a 15-minute access token minted before the deploy keeps working."""
    from app.modules.main.models.user_session import UserSession

    monkeypatch.setattr(jh, "_now", lambda: BEFORE_CUTOFF)
    user = User(email="legacy@premnathrail.com", name="Legacy", role="user", is_active=True, assigned_apps=["erp"])
    db.add(user)
    db.commit()
    sess = UserSession(
        user_id=user.id, token_hash="x" * 64, expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )
    db.add(sess)
    db.commit()
    token = _legacy({"sub": str(user.id), "email": user.email, "role": "user", "sid": sess.id})
    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    assert r.json()["email"] == "legacy@premnathrail.com"


# ── Microsoft RS256 / JWK set ────────────────────────────────────────────────

def _rsa():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _jwk(private_key, kid):
    jwk = pyjwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key(), as_dict=True)
    return {**jwk, "kid": kid, "use": "sig"}


ISS = "https://login.microsoftonline.com/tenant-1/v2.0"
AUD = "api://client-1"


def _ms_token(private_key, kid="k1", **over):
    claims = {"iss": ISS, "aud": AUD, "exp": int(time.time()) + 600, "scp": "access_as_user", **over}
    return pyjwt.encode(claims, private_key, algorithm="RS256", headers={"kid": kid})


@pytest.fixture(scope="module")
def keypair():
    return _rsa()


def test_microsoft_token_verifies_against_the_jwk_set(keypair):
    other = _rsa()
    jwks = {"keys": [_jwk(other, "other"), _jwk(keypair, "k1")]}
    claims = auth_module._verify_microsoft_token(_ms_token(keypair), jwks, audience=AUD, issuer=ISS)
    assert claims["scp"] == "access_as_user"


def test_microsoft_token_without_kid_tries_every_rsa_key(keypair):
    token = pyjwt.encode({"iss": ISS, "aud": AUD, "exp": int(time.time()) + 600}, keypair, algorithm="RS256")
    jwks = {"keys": [_jwk(_rsa(), "a"), _jwk(keypair, "b")]}
    assert auth_module._verify_microsoft_token(token, jwks, audience=AUD, issuer=ISS)["aud"] == AUD


def test_microsoft_token_refusals(keypair):
    jwks = {"keys": [_jwk(keypair, "k1")]}
    verify = lambda t, **kw: auth_module._verify_microsoft_token(t, jwks, audience=kw.get("aud", AUD), issuer=kw.get("iss", ISS))  # noqa: E731
    with pytest.raises(pyjwt.ExpiredSignatureError):
        verify(_ms_token(keypair, exp=int(time.time()) - 5))
    with pytest.raises(pyjwt.InvalidAudienceError):
        verify(_ms_token(keypair), aud="api://someone-else")
    with pytest.raises(pyjwt.InvalidIssuerError):
        verify(_ms_token(keypair), iss="https://login.microsoftonline.com/other/v2.0")
    with pytest.raises(pyjwt.InvalidTokenError):
        verify(_ms_token(keypair, kid="unknown-kid"))               # no matching key
    with pytest.raises(pyjwt.InvalidSignatureError):
        verify(_ms_token(_rsa()))                                    # signed by someone else
    with pytest.raises(pyjwt.InvalidTokenError):
        verify(pyjwt.encode({"iss": ISS, "exp": int(time.time()) + 600}, keypair, algorithm="RS256", headers={"kid": "k1"}))  # no aud
    with pytest.raises(pyjwt.InvalidTokenError):
        auth_module._verify_microsoft_token(_ms_token(keypair), {"keys": []}, audience=AUD, issuer=ISS)
    with pytest.raises(pyjwt.InvalidTokenError):
        auth_module._verify_microsoft_token("not-a-jwt", jwks, audience=AUD, issuer=ISS)


def test_microsoft_path_refuses_algorithm_confusion(keypair):
    jwks = {"keys": [_jwk(keypair, "k1")]}
    claims = {"iss": ISS, "aud": AUD, "exp": int(time.time()) + 600}
    # alg none
    none_token = pyjwt.encode(claims, key=None, algorithm="none", headers={"kid": "k1"})
    with pytest.raises(pyjwt.InvalidTokenError):
        auth_module._verify_microsoft_token(none_token, jwks, audience=AUD, issuer=ISS)
    # HS256 "signed" with the PUBLIC key (the classic confusion attack)
    public_pem = keypair.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    import hashlib
    import hmac
    import base64
    import json

    def b64(b: bytes) -> str:
        return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

    head = b64(json.dumps({"alg": "HS256", "typ": "JWT", "kid": "k1"}).encode())
    body = b64(json.dumps(claims).encode())
    sig = b64(hmac.new(public_pem, f"{head}.{body}".encode(), hashlib.sha256).digest())
    with pytest.raises(pyjwt.InvalidTokenError):
        auth_module._verify_microsoft_token(f"{head}.{body}.{sig}", jwks, audience=AUD, issuer=ISS)
    # a symmetric (oct) entry in the key list is never used for RS256
    oct_jwks = {"keys": [{"kty": "oct", "kid": "k1", "k": b64(b"secret")}]}
    with pytest.raises(pyjwt.InvalidTokenError):
        auth_module._verify_microsoft_token(_ms_token(keypair), oct_jwks, audience=AUD, issuer=ISS)


def _teams_post(client, token, jwks):
    auth_module._jwks_cache.clear()
    with patch("app.modules.main.routes.auth.httpx.AsyncClient") as mock_httpx:
        mock_httpx.return_value.__aenter__.return_value.get.return_value = MagicMock(
            status_code=200, json=lambda: jwks)
        return client.post("/api/v1/auth/teams-token", json={"token": token})


def test_teams_login_works_end_to_end_with_a_real_rs256_token(client, db, monkeypatch, keypair):
    monkeypatch.setattr(settings, "AZURE_CLIENT_ID", "client-1")
    monkeypatch.setattr(settings, "AZURE_TENANT_ID", "tenant-1")
    monkeypatch.setattr(settings, "AZURE_SSO_CLIENT_IDS", "")
    azp = "1fec8e78-bce4-4aaf-ab1b-5451cc387264"
    token = _ms_token(
        keypair, tid="tenant-1", preferred_username="phase4@premnathrail.com", name="Phase Four",
        oid="oid-phase4", azp=azp,
    )
    r = _teams_post(client, token, {"keys": [_jwk(keypair, "k1")]})
    assert r.status_code == 200, r.text
    assert jh.verify_access_token(r.json()["access_token"])["email"] == "phase4@premnathrail.com"
    assert db.query(User).filter(User.email == "phase4@premnathrail.com").count() == 1


def test_teams_login_refuses_a_token_signed_by_another_key(client, db, monkeypatch, keypair):
    monkeypatch.setattr(settings, "AZURE_CLIENT_ID", "client-1")
    monkeypatch.setattr(settings, "AZURE_TENANT_ID", "tenant-1")
    token = _ms_token(
        _rsa(), tid="tenant-1", preferred_username="phase4b@premnathrail.com", oid="o2",
        azp="1fec8e78-bce4-4aaf-ab1b-5451cc387264",
    )
    r = _teams_post(client, token, {"keys": [_jwk(keypair, "k1")]})
    assert r.status_code == 401
    assert "rejected" in r.json()["detail"].lower()
    assert db.query(User).filter(User.email == "phase4b@premnathrail.com").count() == 0


def test_teams_login_expired_token_message(client, db, monkeypatch, keypair):
    monkeypatch.setattr(settings, "AZURE_CLIENT_ID", "client-1")
    monkeypatch.setattr(settings, "AZURE_TENANT_ID", "tenant-1")
    token = _ms_token(keypair, tid="tenant-1", exp=int(time.time()) - 30, preferred_username="x@premnathrail.com")
    r = _teams_post(client, token, {"keys": [_jwk(keypair, "k1")]})
    assert r.status_code == 401
    assert "expired" in r.json()["detail"].lower()


def test_teams_login_rotated_key_is_refetched_once(client, db, monkeypatch, keypair):
    monkeypatch.setattr(settings, "AZURE_CLIENT_ID", "client-1")
    monkeypatch.setattr(settings, "AZURE_TENANT_ID", "tenant-1")
    monkeypatch.setattr(settings, "AZURE_SSO_CLIENT_IDS", "")
    auth_module._jwks_cache.clear()
    auth_module._set_cached_jwks("tenant-1", {"keys": [_jwk(_rsa(), "old-key")]})   # stale list
    calls = []

    async def get(*a, **k):
        calls.append(1)
        return MagicMock(status_code=200, json=lambda: {"keys": [_jwk(keypair, "new-key")]})

    token = _ms_token(
        keypair, kid="new-key", tid="tenant-1", preferred_username="rot@premnathrail.com", oid="o3",
        azp="1fec8e78-bce4-4aaf-ab1b-5451cc387264",
    )
    with patch("app.modules.main.routes.auth.httpx.AsyncClient") as mock_httpx:
        mock_httpx.return_value.__aenter__.return_value.get = get
        r = client.post("/api/v1/auth/teams-token", json={"token": token})
    assert r.status_code == 200, r.text
    assert len(calls) == 1


# ── security headers on every /api response ──────────────────────────────────

def _assert_hardened(r):
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert "max-age=" in r.headers.get("Strict-Transport-Security", "")
    assert r.headers.get("Content-Security-Policy") == "default-src 'none'"
    assert r.headers.get("Cache-Control", "").startswith("no-store")
    assert r.headers.get("Permissions-Policy")
    assert "server" not in r.headers


def test_security_headers_on_a_bad_bearer_401(client):
    r = client.get("/api/v1/erp/projects", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401
    _assert_hardened(r)


def test_security_headers_on_the_middlewares_own_answers(client):
    missing = client.get("/api/v1/erp/projects")           # 401 from the auth pre-check
    assert missing.status_code == 401
    _assert_hardened(missing)
    bad = client.get("/api/v1/erp/projects?search=../../etc/passwd", headers={"Authorization": "Bearer x"})
    assert bad.status_code == 400                           # 400 from injection detection
    _assert_hardened(bad)


def test_hsts_does_not_depend_on_the_scheme_the_backend_sees(client):
    # Behind the proxy chain the backend sees http; the header must still be sent.
    r = client.get("/api/v1/erp/projects", headers={"Authorization": "Bearer x", "X-Forwarded-Proto": "http"})
    assert "Strict-Transport-Security" in r.headers
