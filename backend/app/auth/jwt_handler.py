"""Signed tokens: portal session (access) tokens, document share links, direct-upload
tickets, approval-email links and the OAuth state cookie.

Library: PyJWT (python-jose and its ecdsa dependency were dropped, 2026-11-27).
Every algorithm is pinned (HS256 for our own tokens), so an `alg: none` token or an
HS256 token "signed" with a public key is refused.

Key separation (SEC-K): each token type is signed with its own key, derived from
SECRET_KEY as HMAC-SHA256(SECRET_KEY, b"premnathrail-token:" + purpose). A token made
for one purpose therefore fails the signature check for every other purpose, even if
someone writes the other purpose into its claims. The `purpose` claim is still checked
as a second guard.

No forced re-login / no dead links: tokens issued before the key change were signed
with the raw SECRET_KEY. They are still accepted until LEGACY_KEY_ACCEPT_UNTIL (long
enough for 7-day share links and 72-hour approval links), and only when they do not
claim to have been issued after the change. After that date the raw key is refused.
Refresh tokens are random hashed values, not JWTs, and are unaffected.
"""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from jwt import InvalidSignatureError, InvalidTokenError

from app.core.config import settings

_ALGORITHMS = ["HS256"]
_KEY_PREFIX = b"premnathrail-token:"

# Purposes (one derived key each).
PURPOSE_ACCESS = "access"
PURPOSE_SHARE = "share"
PURPOSE_UPLOAD = "upload"
PURPOSE_APPROVAL_MAIL = "approval_mail"
PURPOSE_OAUTH_STATE = "oauth_state"

# Tokens signed with the raw SECRET_KEY (everything issued before this change) are
# accepted until this moment (UTC): today + 8 days, which covers the longest-lived
# token (7-day document share link) and the 72-hour approval-email link.
LEGACY_KEY_ACCEPT_UNTIL = datetime(2026, 12, 5, tzinfo=timezone.utc)
# Tokens made by the old code carry no `iat`. A raw-key token that claims to have
# been issued after the change cannot have come from the old code: refused.
LEGACY_KEY_ISSUED_BEFORE = datetime(2026, 11, 28, tzinfo=timezone.utc)


def _now() -> datetime:
    """Current UTC time (one place, so tests can move the clock)."""
    return datetime.now(timezone.utc)


def key_for(purpose: str) -> bytes:
    """The signing key for one token purpose (32 bytes)."""
    return hmac.new(settings.SECRET_KEY.encode(), _KEY_PREFIX + purpose.encode(), hashlib.sha256).digest()


def sign_token(purpose: str, claims: dict, *, expires: timedelta) -> str:
    """Sign `claims` (plus iat and exp) with the key of `purpose`."""
    now = _now()
    payload = {**claims, "iat": int(now.timestamp()), "exp": now + expires}
    return jwt.encode(payload, key_for(purpose), algorithm="HS256")


def _legacy_key_open() -> bool:
    return _now() < LEGACY_KEY_ACCEPT_UNTIL


def decode_token(
    token: str,
    purpose: str,
    *,
    claim_purpose: str | None = None,
    verify_exp: bool = True,
) -> dict:
    """Verified claims of a token of `purpose`.

    Raises jwt.InvalidTokenError (ExpiredSignatureError for an expired one) for a forged,
    altered, expired, wrong-purpose or malformed token. `claim_purpose` is the value the
    `purpose` claim must hold; None means the token must carry no `purpose` claim (session
    tokens). `verify_exp=False` still needs a signature and an `exp`: it is for callers
    that only identify the sender of a just-lapsed session token.
    """
    if not isinstance(token, str) or not token:
        raise InvalidTokenError("empty token")
    options = {"require": ["exp"], "verify_exp": verify_exp, "verify_iat": False}
    try:
        payload = jwt.decode(token, key_for(purpose), algorithms=_ALGORITHMS, options=options)
    except InvalidSignatureError:
        if not _legacy_key_open():
            raise
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=_ALGORITHMS, options=options)
        iat = payload.get("iat")
        if iat is not None:
            try:
                too_new = datetime.fromtimestamp(float(iat), timezone.utc) >= LEGACY_KEY_ISSUED_BEFORE
            except (TypeError, ValueError, OverflowError, OSError):
                too_new = True
            if too_new:
                raise InvalidSignatureError("Signature verification failed")
    if payload.get("purpose") != claim_purpose:
        raise InvalidTokenError("token purpose does not match")
    return payload


def create_refresh_token() -> tuple[str, str]:
    """Returns (raw_token, hash). The raw value goes in the cookie and is
    never stored; the hash goes in `user_sessions.token_hash` so a stolen DB
    row can't be replayed as a cookie, and lookups still work without ever
    holding the plaintext token server-side."""
    raw = secrets.token_urlsafe(48)
    return raw, hash_refresh_token(raw)


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def create_access_token(data: dict, minutes: int | None = None) -> str:
    """Create a JWT access token (lifetime: `minutes`, else the config default —
    auth routes pass Organization › Security's setting)."""
    return sign_token(
        PURPOSE_ACCESS, data, expires=timedelta(minutes=minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )


def verify_access_token(token: str) -> dict | None:
    """Verify and decode a JWT access token. Returns payload on success, None on failure."""
    try:
        return decode_token(token, PURPOSE_ACCESS)
    except InvalidTokenError:
        return None


def read_session_claims(token: str, *, verify_exp: bool = False) -> dict | None:
    """Claims of a session token WE signed, ignoring expiry by default (callers that
    only need to know who sent a just-lapsed token: abuse limits, logout, Teams
    renewal). None when forged, malformed or not a session token."""
    try:
        return decode_token(token, PURPOSE_ACCESS, verify_exp=verify_exp)
    except InvalidTokenError:
        return None


def create_document_share_token(
    doc_type: str, doc_id: int, expires_hours: int = 168
) -> str:
    """Signs a link to one specific document that needs no portal login and no
    SharePoint access of its own — used for documents emailed to recipients
    who may have neither (e.g. external vendors on a Technical Offer
    Request). The token only ever proves "the holder was handed a link to
    this exact document before it expired"; it grants nothing else."""
    return sign_token(
        PURPOSE_SHARE,
        {"purpose": "doc_share", "doc_type": doc_type, "doc_id": doc_id},
        expires=timedelta(hours=expires_hours),
    )


def verify_document_share_token(token: str, doc_type: str, doc_id: int) -> bool:
    try:
        payload = decode_token(token, PURPOSE_SHARE, claim_purpose="doc_share")
    except InvalidTokenError:
        return False
    return payload.get("doc_type") == doc_type and payload.get("doc_id") == doc_id


def create_upload_token(claims: dict, expires_hours: int = 24) -> str:
    """Signs what a direct-to-SharePoint upload was opened for (folder, file
    name, size, owner, module context) so complete-upload can trust it
    without server-side state. 24 h covers very large uploads."""
    return sign_token(
        PURPOSE_UPLOAD, {**claims, "purpose": "direct_upload"}, expires=timedelta(hours=expires_hours)
    )


def verify_upload_token(token: str) -> dict | None:
    try:
        return decode_token(token, PURPOSE_UPLOAD, claim_purpose="direct_upload")
    except InvalidTokenError:
        return None
