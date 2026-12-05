"""
OWASP Top 10 (2021) Middleware — Premnathrail Portal (Ideal rebuild)
=====================================================================
Ported from the legacy app's app/middleware/owasp.py, adapted to Ideal's
Bearer-token/API-key auth model (no session cookie yet — Ideal's frontend is a
separate Next.js app, not server-rendered pages, so there's no PROTECTED_PAGE_PATHS
redirect-to-login concept here either).

A01 - Broken Access Control        → auth pre-check on all /api/ routes + path-scan detection
A02 - Cryptographic Failures       → HSTS
A03 - Injection                    → SQLi / XSS / path traversal / template injection / cmd injection
A04 - Insecure Design              → body size limit, HTTP method allowlist, slow request alerting
A05 - Security Misconfiguration    → strict security headers, CSP, cache-control, hide server info
A06 - Outdated Components          → documented; enforced via pip-audit in CI (not middleware)
A07 - Auth & Session Failures      → per-IP rate limiting per bucket + temporary IP ban on abuse
A08 - Data Integrity Failures      → Content-Type allowlist on mutating requests
A09 - Logging & Monitoring         → Request-ID tracing, structured security events, slow request alerts
A10 - SSRF                         → block private IP ranges in query params and URL-valued headers
"""

import json
import re
import time
import uuid
import logging
import ipaddress
from urllib.parse import urlparse, unquote
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.auth.jwt_handler import read_session_claims
from app.core.config import settings
from .rate_store import build_rate_store
from .file_safety import harden_file_response
from .log_redaction import install as _install_log_redaction, redact_urls

logger = logging.getLogger("owasp")
# uvicorn's access log prints the full URL, query included: blank ?token= / ?t= (LOG-1).
_install_log_redaction()

# Redis or in-memory rate store (auto-selected at startup)
_store = build_rate_store()


def get_rate_store():
    """Test-only accessor so tests can reset state between runs."""
    return _store


# ─────────────────────────────────────────────────────────────────────────────
# A07 — Rate limit buckets (requests / window_seconds)
# ─────────────────────────────────────────────────────────────────────────────
RATE_CONFIG = {
    "auth":    {"limit": 5,   "window": 60},   # other /auth routes — max 5 attempts/min
    # Microsoft / Teams sign-in and session refresh. No passwords pass through
    # these (Microsoft checks credentials; refresh tokens are 256-bit random),
    # and the whole office shares one public IP — every signed-in browser
    # refreshes every 15 min — so only a flood guard applies here.
    "sso":     {"limit": 600, "window": 60},
    "delete":  {"limit": 10,  "window": 60},   # DELETE — max 10 deletes/min per IP
    "write":   {"limit": 40,  "window": 60},   # POST / PATCH
    # Biometric machines (/iclock/*; a new machine needs HR approval in the route). 2-5
    # machines share the office IP; after a network outage each re-sends its stored
    # punches in a POST every few seconds, which the "write" limit would cut off.
    "device":  {"limit": 600, "window": 60},
    "default": {"limit": 200, "window": 60},   # everything else (GET)
}

# Bulk delete protection — block query params that look like ID lists
BULK_ID_PATTERN = re.compile(r"(?:ids|id_list|delete_ids)\s*=|[\[\{].*\d+.*,.*\d+.*[\]\}]", re.IGNORECASE)

# A07 — Temporary IP ban: block IP for BAN_DURATION_SECONDS after BAN_THRESHOLD violations
BAN_THRESHOLD = 10
BAN_DURATION_SECONDS = 600  # 10-minute ban window

# A01 — Record-ID guessing (IDOR probing) per signed-in user. Company users skip
# the per-IP limits above (one shared office IP), so this is what catches an
# insider walking ?id=1…5000: OBJECT_DENIAL_LIMIT *different* records answered
# 403/404 (counted per record — a page's sub-requests for one record count
# once) within OBJECT_DENIAL_WINDOW pauses that account for OBJECT_PAUSE_SECONDS.
OBJECT_DENIAL_LIMIT = 25
OBJECT_DENIAL_WINDOW = 300
OBJECT_PAUSE_SECONDS = 600
RECORD_PATH_RE = re.compile(r"/\d+(?:/|$)")

# A04 — Max body sizes
MAX_BODY_BYTES = 10 * 1024 * 1024 * 1024   # 10 GB (file uploads)
MAX_JSON_BYTES = 512 * 1024                 # 512 KB (JSON payloads)
# Biometric machines (/iclock/*): a first upload can hold every punch stored in the
# machine; the route caps one batch at the same 2 MB (hr/routes/adms.py MAX_BODY).
MAX_DEVICE_BYTES = 2 * 1024 * 1024


class _NonFiniteNumber(ValueError):
    pass


def _reject_json_constant(token: str):
    raise _NonFiniteNumber(token)


# 1e999 parses to inf without going through parse_constant.
_EXPONENT_OVERFLOW = re.compile(rb"[0-9][eE][+-]?[0-9]{3,}")


def _finite_float(text: str) -> float:
    value = float(text)
    if value in (float("inf"), float("-inf")):
        raise _NonFiniteNumber(text)
    return value

# A04 — Allowed HTTP methods
ALLOWED_METHODS = {"GET", "POST", "PATCH", "DELETE", "PUT", "OPTIONS", "HEAD"}

# A09 — Slow request threshold
SLOW_REQUEST_MS = 5000

# ─────────────────────────────────────────────────────────────────────────────
# A03 — Injection detection patterns (URL/header check, no body read needed)
# ─────────────────────────────────────────────────────────────────────────────
INJECTION_PATTERNS = re.compile(
    r"(\.\./|%2e%2e%2f|%252e%252e|\.\.\\|%2e%2e\\|"
    r"<script[\s>]|</script|javascript:|vbscript:|data:text/html|"
    r"\bon(?:click|load|error|unload|change|submit|reset|select|"
    r"blur|focus|key\w+|mouse\w+|drag\w+|contextmenu|dblclick|"
    r"copy|paste|cut|input|pointer\w+|touch\w+)\s*=|"
    r"union\s+(?:all\s+)?select|drop\s+table|drop\s+database|"
    r"insert\s+into|delete\s+from|update\s+\w+\s+set\s|"
    r"exec\s*\(|execute\s*\(|xp_cmdshell|sp_executesql|"
    r"alter\s+table|create\s+table|truncate\s+table|"
    r"information_schema|pg_sleep|pg_tables|sys\.tables|"
    r";\s*(?:rm|del|wget|curl|bash|sh|cmd|powershell)\s|"
    r"\{\{.*?\}\}|\$\{.*?\}|<%=.*?%>|"
    r"\$(?:where|gt|lt|ne|in|nin|regex|exists|type)\b|"
    r"(?:sleep|benchmark|waitfor\s+delay)\s*\(|"
    r"0x[0-9a-f]{4,}|char\s*\(\s*\d|"
    r"load_file\s*\(|into\s+outfile\s|into\s+dumpfile\s)",
    re.IGNORECASE,
)

# Body-level SQLi patterns (checked on POST/PATCH JSON bodies)
SQLI_BODY_PATTERNS = re.compile(
    r"union\s+(?:all\s+)?select|drop\s+(?:table|database|schema)|"
    r"insert\s+into\s+\w|delete\s+from\s+\w|truncate\s+table|"
    r"alter\s+table|create\s+(?:table|user|database)|"
    r"exec(?:ute)?\s*\(|xp_cmdshell|sp_executesql|"
    r"information_schema|pg_sleep|pg_tables|sys\.tables|"
    r"load_file\s*\(|into\s+(?:outfile|dumpfile)|"
    r"(?:sleep|benchmark|waitfor\s+delay)\s*\(",
    re.IGNORECASE,
)

# ─────────────────────────────────────────────────────────────────────────────
# A10 — SSRF: private / loopback IP ranges
# ─────────────────────────────────────────────────────────────────────────────
PRIVATE_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
]

# ─────────────────────────────────────────────────────────────────────────────
# A01 — Public paths: bypass auth pre-check
# ─────────────────────────────────────────────────────────────────────────────
PUBLIC_PATHS = {
    "/",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/api/v1/auth/microsoft-login",
    "/api/v1/auth/callback",
    "/api/v1/auth/logout",
    "/api/v1/auth/refresh",
    "/api/v1/auth/teams-token",
    "/api/v1/auth/teams-exchange",
    # A logged-out user's browser calls this on every protected-page mount just to
    # check session status — that's expected traffic, not an attack, so it shouldn't
    # count toward the IP ban. The route's own get_current_user dependency still
    # returns a real 401 when there's no valid session.
    "/api/v1/auth/me",
}
# Approve / Reject page opened from an approval email, no portal session.
# The signed token in the query / form (organization/routes/approval_mail.py) is the gate.
APPROVAL_EMAIL_PATH = "/api/v1/approvals/email"
PUBLIC_PATHS.add(APPROVAL_EMAIL_PATH)
PUBLIC_PREFIXES = ("/static/",)
# Signed share links (Technical Offer Request emails) are opened by recipients
# with no portal session. Exempt ONLY this exact pattern — never a prefix; the
# route's own signed-token check (crm/routes/documents.py) is the real gate.
SHARED_DOC_RE = re.compile(r"^/api/v1/crm/documents/\d+/shared-content$")

# A08 — Allowed Content-Type values for mutating requests
ALLOWED_CONTENT_TYPES = {
    "application/json",
    "multipart/form-data",
    "application/x-www-form-urlencoded",
    "text/plain",
}

# Collection endpoints where a DELETE without a specific ID in the path would
# affect every row — block those outright (only per-resource delete is allowed).
BULK_DELETE_COLLECTION_SUFFIXES = (
    "projects", "service-requests", "organizations", "inquiries", "tenders",
    "users", "activities",
)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _client_ip(request: Request) -> str:
    direct_ip = request.client.host if request.client else "unknown"
    # Only honor X-Forwarded-For when the immediate TCP peer is a configured,
    # trusted reverse proxy — otherwise any client can spoof this header to
    # evade rate limiting / IP bans / 404-scan detection.
    trusted = settings.trusted_proxies_set
    if direct_ip in trusted:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            # Proxies APPEND the address they saw, so the left side is whatever the
            # client wrote. Walk from the right and stop at the first address that is
            # not one of our own proxies: that is the real client as seen by the
            # outermost proxy we trust. An entry that is not an IP ends the walk.
            for entry in reversed([e.strip() for e in forwarded.split(",")]):
                if not entry or entry in trusted:
                    continue
                try:
                    ipaddress.ip_address(entry)
                except ValueError:
                    return direct_ip
                return entry
    return direct_ip


# Sign-in / refresh routes: never IP-banned and only flood-limited (see
# RATE_CONFIG["sso"]), so a company user can always get back in.
SSO_PATHS = {
    "/api/v1/auth/microsoft-login",
    "/api/v1/auth/refresh",
    "/api/v1/auth/teams-token",
    "/api/v1/auth/teams-exchange",
    # The login page's "am I signed in?" check. If an office-IP ban blocked
    # it, a signed-out user would see "Too many violations" instead of
    # being signed straight back in with Microsoft / Teams.
    "/api/v1/auth/me",
}


def _company_domain() -> str:
    return (settings.DOMAIN_EMAIL or "premnathrail.com").strip().lstrip("@").lower()


# How long past its expiry a portal token still identifies its sender for the
# abuse checks: the 15-minute token lapses between two silent refreshes, but a
# token from last week (or a leaked old one) must not buy an exemption (AUTH-7).
EXEMPT_TOKEN_MAX_AGE_SECONDS = 3600


def _recent_portal_payload(request: Request) -> dict | None:
    """Claims of a portal token WE signed (HS256, our key), accepted only when it
    carries a session id (`sid`, like every real sign-in token) and expired no
    more than an hour ago. Otherwise None."""
    token = request.cookies.get("session_token")
    if not token:
        auth = request.headers.get("Authorization", "")
        token = auth[7:] if auth.startswith("Bearer ") else ""
    if not token:
        return None
    payload = read_session_claims(token, verify_exp=False)
    if payload is None or payload.get("purpose") or payload.get("sid") in (None, ""):
        return None
    try:
        exp = float(payload.get("exp"))
    except (TypeError, ValueError):
        return None
    if exp < time.time() - EXEMPT_TOKEN_MAX_AGE_SECONDS:
        return None
    return payload


def _is_company_user(request: Request) -> bool:
    """True when the request carries a portal token WE signed for an
    @<company domain> account and is recent (see _recent_portal_payload: it needs
    a `sid` and may have lapsed at most an hour ago). A token that just lapsed
    still proves who sent it (the route itself still answers 401
    and the browser refreshes). Such requests are never rate-limited, never
    counted as violations and never blocked by an IP ban: the whole office
    shares one public IP, so per-IP limits would lock everyone out at once."""
    payload = _recent_portal_payload(request)
    if payload is None:
        return False
    email = str(payload.get("email") or "").strip().lower()
    return email.endswith("@" + _company_domain())


def _token_user_key(request: Request) -> str | None:
    """Stable per-account key from a portal token we signed (recent and with a
    `sid`, as in _is_company_user) — used to pause one account, never the shared IP."""
    payload = _recent_portal_payload(request)
    if payload is None:
        return None
    sub = payload.get("sub") or payload.get("email")
    return f"user:{sub}" if sub else None


def _rate_bucket(path: str, method: str) -> str:
    _AUTH_EXCLUDE = {"/api/v1/auth/me", "/api/v1/auth/logout", "/api/v1/auth/callback"}
    if path in SSO_PATHS:
        return "sso"
    if path.startswith("/iclock/"):
        return "device"
    if "/auth" in path and path not in _AUTH_EXCLUDE:
        return "auth"
    if method == "DELETE":
        return "delete"
    if method in ("POST", "PATCH", "PUT"):
        return "write"
    return "default"


def _is_rate_limited(bucket: str, ip: str) -> bool:
    if _is_exempt_from_abuse_checks(ip):
        return False
    cfg = RATE_CONFIG[bucket]
    return _store.is_rate_limited(f"{bucket}:{ip}", cfg["limit"], cfg["window"])


def _record_violation(ip: str, trusted: bool = False) -> bool:
    if trusted or _is_exempt_from_abuse_checks(ip):
        return False
    banned = _store.record_violation(ip, BAN_DURATION_SECONDS, BAN_THRESHOLD)
    if banned:
        logger.critical("[A07] IP BANNED | ip=%s", ip)
    return banned


def _is_banned(ip: str) -> bool:
    return _store.is_banned(ip)


# Local-dev-only escape hatch — see TRUSTED_LOCAL_DEV's docstring in config.py
# for why this must never be true in production.
_LOCAL_DEV_EXEMPT_IPS = {"127.0.0.1", "::1"}


def _is_exempt_from_abuse_checks(ip: str) -> bool:
    return settings.TRUSTED_LOCAL_DEV and ip in _LOCAL_DEV_EXEMPT_IPS


def _is_private_ip(host: str) -> bool:
    try:
        addr = ipaddress.ip_address(host)
        return any(addr in net for net in PRIVATE_RANGES)
    except ValueError:
        return (
            host in ("localhost", "metadata.google.internal", "169.254.169.254")
            or host.endswith(".local")
            or host.endswith(".internal")
        )


def _check_ssrf(value: str) -> bool:
    """Return True if value contains a URL pointing at a private IP."""
    if not value.startswith(("http://", "https://")):
        return False
    try:
        host = urlparse(value).hostname or ""
        return _is_private_ip(host)
    except Exception:
        return False


def _track_404(ip: str) -> bool:
    """A01: Detect port/path scanning. Returns True if IP is scanning."""
    if _is_exempt_from_abuse_checks(ip):
        return False
    return _store.track_scan(ip, window=60, limit=30)


# ─────────────────────────────────────────────────────────────────────────────
# Middleware
# ─────────────────────────────────────────────────────────────────────────────

HSTS_VALUE = "max-age=31536000; includeSubDomains; preload"


def _apply_security_headers(request: Request, response) -> None:
    """A05 + A02 response headers, set on EVERY response of this middleware: the
    ones it answers itself (401, 400, 413, 429 ...) as well as the routes' own."""
    path = request.url.path
    h = response.headers
    # nosniff and HSTS on every response, not only file downloads. HSTS is sent
    # whatever scheme the backend sees: behind Traefik -> Next -> uvicorn it sees
    # plain http, and browsers ignore the header on an http connection anyway.
    h["X-Content-Type-Options"] = "nosniff"
    h["X-XSS-Protection"] = "1; mode=block"
    h["Strict-Transport-Security"] = HSTS_VALUE
    h["Referrer-Policy"] = "strict-origin-when-cross-origin"
    h["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=(), payment=(), "
        "usb=(), bluetooth=(), accelerometer=(), gyroscope=()"
    )

    if path == APPROVAL_EMAIL_PATH and "Content-Security-Policy" in h:
        # An HTML page: keeps the route's own tight CSP (inline styles, own form only).
        h["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
        h["Pragma"] = "no-cache"
    elif path.startswith("/api/"):
        # Uploaded files: type from the file's extension, never the uploader's
        # claim, so a file can be shown or saved but never run as a page/script.
        is_file = harden_file_response(path, h)
        # sandbox also stops script in a file opened straight from its /api URL;
        # not on PDFs, because the browser's PDF viewer refuses to run sandboxed.
        sandbox = is_file and not (h.get("content-type") or "").startswith("application/pdf")
        h["Content-Security-Policy"] = "default-src 'none'; sandbox" if sandbox else "default-src 'none'"
        h["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
        h["Pragma"] = "no-cache"
    else:
        h["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; object-src 'none'"

    h["Cross-Origin-Opener-Policy"] = "same-origin"
    h["Cross-Origin-Resource-Policy"] = "cross-origin"

    # A02/A05: Remove server fingerprinting
    for leak_header in ("server", "x-powered-by", "x-aspnet-version", "x-aspnetmvc-version"):
        if leak_header in h:
            del h[leak_header]


class OWASPMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await self._handle(request, call_next)
        if request.method != "OPTIONS":
            # Also the early answers (401 / 400 / 429 ...), which used to leave without them.
            _apply_security_headers(request, response)
        return response

    async def _handle(self, request: Request, call_next):
        ip = _client_ip(request)
        path = request.url.path
        method = request.method

        # CORS preflight requests never carry auth/cookies by design — the
        # browser sends them itself before the real request. Middleware order
        # means this runs before CORSMiddleware, so without this bypass every
        # preflight gets rejected here (401) and CORSMiddleware never gets a
        # chance to answer it, breaking every cross-origin POST/PATCH/DELETE.
        if method == "OPTIONS":
            return await call_next(request)

        request_id = str(uuid.uuid4())[:8]
        trusted = _is_company_user(request)

        # ── A07: Check IP ban first (fastest reject) ──────────────────────
        # Company users and sign-in routes skip it, so an office IP ban can
        # never lock @company staff out of the portal or out of logging in.
        if not trusted and path not in SSO_PATHS and _is_banned(ip) and not _is_exempt_from_abuse_checks(ip):
            logger.warning("[A07] Banned IP request | ip=%s path=%s", ip, path)
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(BAN_DURATION_SECONDS)},
                content={"detail": (
                    f"Requests from your network are paused for up to {BAN_DURATION_SECONDS // 60} minutes after "
                    "repeated blocked requests. Signing in again with Microsoft works right away and lifts this "
                    "for you; if it keeps happening, ask the portal admin to check the security log."
                )},
            )

        # ── A01: Account paused for record-ID guessing (see OBJECT_DENIAL_*) ─
        user_key = _token_user_key(request) if path.startswith("/api/") else None
        if user_key and path not in SSO_PATHS and _store.is_banned(user_key) and not _is_exempt_from_abuse_checks(ip):
            logger.warning("[A01] Paused account request | %s ip=%s path=%s", user_key, ip, path)
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(OBJECT_PAUSE_SECONDS)},
                content={"detail": (
                    f"Your access is paused for {OBJECT_PAUSE_SECONDS // 60} minutes: this account opened "
                    f"{OBJECT_DENIAL_LIMIT} different records it has no access to (or that don't exist) within "
                    f"{OBJECT_DENIAL_WINDOW // 60} minutes, which looks like record IDs being guessed. "
                    "If you were following broken or old links, wait and try again; if it keeps happening, "
                    "ask an admin to check your role's access in Organization › Role & Permissions."
                )},
            )

        # ── A01: Auth pre-check — API routes ─────────────────────────────
        if path.startswith("/api/"):
            is_public = (
                path in PUBLIC_PATHS
                or any(path.startswith(p) for p in PUBLIC_PREFIXES)
                or bool(SHARED_DOC_RE.match(path))
            )
            if not is_public:
                auth_header = request.headers.get("Authorization", "")
                has_bearer = auth_header.startswith("Bearer ")
                has_session_cookie = bool(request.cookies.get("session_token"))
                if not (has_bearer or has_session_cookie):
                    logger.warning(
                        "[A01] Unauthenticated API access | ip=%s path=%s rid=%s",
                        ip, path, request_id,
                    )
                    # Not counted as a violation: the session_token cookie expires
                    # every 15 min by design, and the frontend's background polling
                    # (notifications, dashboard widgets, etc.) legitimately fires
                    # several calls in that same window before the silent refresh
                    # completes. Counting every one of those as an attack signal
                    # bans the user's own IP off normal traffic, not abuse.
                    return JSONResponse(status_code=401, content={"detail": "Not authenticated. Missing or invalid token."})

        # ── A04: HTTP method allowlist ────────────────────────────────────
        if method not in ALLOWED_METHODS:
            logger.warning("[A04] Method not allowed | ip=%s method=%s path=%s", ip, method, path)
            _record_violation(ip, trusted)
            return JSONResponse(status_code=405, content={"detail": "Method not allowed."})

        # ── Bulk DELETE protection ─────────────────────────────────────────
        if method == "DELETE":
            query_str = str(request.url.query)
            if BULK_ID_PATTERN.search(query_str):
                logger.warning(
                    "[BULK-DELETE] Bulk ID query blocked | ip=%s path=%s query=%s rid=%s",
                    ip, path, redact_urls("?" + query_str)[1:201], request_id,
                )
                _record_violation(ip, trusted)
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Bulk delete is not allowed. Delete one record at a time."},
                )
            if path.startswith("/api/") and path.rstrip("/").endswith(BULK_DELETE_COLLECTION_SUFFIXES):
                logger.warning(
                    "[BULK-DELETE] Collection DELETE blocked | ip=%s path=%s rid=%s",
                    ip, path, request_id,
                )
                _record_violation(ip, trusted)
                return JSONResponse(status_code=405, content={"detail": "Bulk delete is not allowed."})

        # ── A03: Injection detection in URL + query string ────────────────
        # Decode percent-encoding first (e.g. "%20"/"+") so patterns using \s
        # and literal chars like <, > still match encoded attack payloads.
        full_url = unquote(str(request.url))
        if path == APPROVAL_EMAIL_PATH:
            # The signed token is random base64 (can match e.g. 0x....) and is
            # verified by the route; scan the rest and never log the token.
            full_url = re.sub(r"([?&]t=)[^&]*", r"\1", full_url)
        if INJECTION_PATTERNS.search(full_url):
            # Never log a signed-link token (?token= / ?t=) - LOG-6.
            logger.warning("[A03] Injection attempt in URL | ip=%s url=%s rid=%s", ip, redact_urls(full_url)[:300], request_id)
            _record_violation(ip, trusted)
            return JSONResponse(status_code=400, content={"detail": "Bad request."})

        # ── A03: Injection detection in suspicious headers ────────────────
        for header_name in ("User-Agent", "Referer", "X-Forwarded-Host", "X-Original-URL"):
            hval = request.headers.get(header_name, "")
            if hval and INJECTION_PATTERNS.search(hval):
                logger.warning("[A03] Injection in header %s | ip=%s rid=%s", header_name, ip, request_id)
                _record_violation(ip, trusted)
                return JSONResponse(status_code=400, content={"detail": "Bad request."})

        # ── Bare NaN / Infinity in a JSON body ─────────────────────────────
        # Python's json accepts these tokens, and `NaN <= 0` is False, so a
        # NaN quantity/amount would walk past every "must be > 0" and stock
        # check. Only real tokens are refused (a "NaN" inside a string is fine).
        # FastAPI also parses a body as JSON when Content-Type is missing, "+json" or
        # mixed case, and a chunked body has no Content-Length, so neither is a
        # reason to skip: every non-form body up to the JSON cap is checked.
        _ctype = request.headers.get("content-type", "").lower()
        if method in ("POST", "PUT", "PATCH") and path.startswith("/api/") \
                and "multipart" not in _ctype and "x-www-form-urlencoded" not in _ctype:
            try:
                _len = int(request.headers.get("content-length", "0"))
            except ValueError:
                _len = 0
            if _len <= MAX_JSON_BYTES:
                try:
                    _raw = await request.body()
                    if len(_raw) <= MAX_JSON_BYTES and (
                        b"NaN" in _raw or b"Infinity" in _raw or _EXPONENT_OVERFLOW.search(_raw)
                    ):
                        json.loads(_raw, parse_constant=_reject_json_constant, parse_float=_finite_float)
                except _NonFiniteNumber:
                    return JSONResponse(status_code=422, content={"detail": (
                        "A number in this request is NaN or Infinity, which is not a valid quantity or amount. "
                        "Send a normal finite number (for example 12.5).")})
                except Exception:
                    pass  # not valid JSON: the route's own parser reports that

        # ── A03: SQLi scan on JSON body (POST/PATCH/DELETE to /api/ only) ──
        if method in ("POST", "PATCH", "DELETE") and path.startswith("/api/"):
            content_type = request.headers.get("content-type", "")
            if "application/json" in content_type:
                content_length = request.headers.get("content-length", "0")
                try:
                    body_size = int(content_length)
                except ValueError:
                    body_size = 0
                if 0 < body_size <= 64 * 1024:
                    try:
                        body_bytes = await request.body()
                        body_text = body_bytes.decode("utf-8", errors="ignore")
                        if SQLI_BODY_PATTERNS.search(body_text):
                            logger.warning("[A03] SQLi in request body | ip=%s path=%s rid=%s", ip, path, request_id)
                            _record_violation(ip, trusted)
                            return JSONResponse(status_code=400, content={"detail": "Bad request."})
                    except Exception:
                        pass

        # ── A10: SSRF — check query params and URL-valued headers ─────────
        for param_value in request.query_params.values():
            if _check_ssrf(param_value):
                logger.warning("[A10] SSRF in query param | ip=%s param=%s rid=%s", ip, param_value[:100], request_id)
                _record_violation(ip, trusted)
                return JSONResponse(status_code=400, content={"detail": "Bad request."})

        for ssrf_header in ("X-Forwarded-For", "X-Real-IP"):
            hval = request.headers.get(ssrf_header, "")
            if hval and _check_ssrf(hval):
                logger.warning("[A10] SSRF in header %s | ip=%s rid=%s", ssrf_header, ip, request_id)
                _record_violation(ip, trusted)
                return JSONResponse(status_code=400, content={"detail": "Bad request."})

        # ── A04: Block oversized bodies ───────────────────────────────────
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                size = int(content_length)
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Bad request."})
            content_type = request.headers.get("content-type", "")
            if path.startswith("/iclock/"):
                limit = MAX_DEVICE_BYTES
            else:
                limit = MAX_BODY_BYTES if "multipart" in content_type else MAX_JSON_BYTES
            if size > limit:
                logger.warning("[A04] Body too large | ip=%s size=%d limit=%d path=%s", ip, size, limit, path)
                return JSONResponse(status_code=413, content={"detail": "Request body too large."})

        # ── A08: Content-Type allowlist on mutating requests ─────────────
        # Biometric machines send plain text with whatever Content-Type their firmware
        # uses (command replies come as application/octet-stream); the /iclock route
        # reads the body as text only and never parses it as JSON or a form.
        if (method in ("POST", "PATCH", "PUT") and content_length and int(content_length) > 0
                and not path.startswith("/iclock/")):
            ct = request.headers.get("content-type", "").split(";")[0].strip().lower()
            if not ct:
                logger.warning("[A08] Missing Content-Type | ip=%s path=%s", ip, path)
                return JSONResponse(status_code=415, content={"detail": "Content-Type header required."})
            if ct not in ALLOWED_CONTENT_TYPES:
                logger.warning("[A08] Disallowed Content-Type '%s' | ip=%s path=%s", ct, ip, path)
                return JSONResponse(status_code=415, content={"detail": f"Content-Type '{ct}' not allowed."})

        # ── A07: Rate limiting ────────────────────────────────────────────
        bucket = _rate_bucket(path, method)
        if not trusted and _is_rate_limited(bucket, ip):
            logger.warning("[A07] Rate limit hit | ip=%s bucket=%s path=%s rid=%s", ip, bucket, path, request_id)
            # Plain page reads (GET) over the limit are not an attack signal on
            # their own — the whole office shares one IP, and signed-out tabs
            # retrying must not get that IP banned for everyone.
            _record_violation(ip, trusted=bucket in ("sso", "default", "device"))
            cfg = RATE_CONFIG[bucket]
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(cfg["window"])},
                content={"detail": (
                    f"Too many requests from your network without a sign-in (limit {cfg['limit']} per "
                    f"{cfg['window']} seconds). Wait {cfg['window']} seconds and try again, or sign in with "
                    "Microsoft first."
                )},
            )

        # ── Process request ───────────────────────────────────────────────
        start = time.time()
        response = await call_next(request)
        duration_ms = round((time.time() - start) * 1000)

        # ── A01: Track record-ID guessing per account (403/404 on /…/<id>) ─
        if (
            user_key
            and response.status_code in (403, 404)
            and RECORD_PATH_RE.search(path)
            and not _is_exempt_from_abuse_checks(ip)
            and _store.track_distinct(f"objdeny:{user_key}", path[:RECORD_PATH_RE.search(path).end()].rstrip("/"),
                                  OBJECT_DENIAL_WINDOW, OBJECT_DENIAL_LIMIT)
        ):
            logger.critical(
                "[A01] Possible record-ID enumeration — account paused %ds | %s ip=%s last=%s %s rid=%s",
                OBJECT_PAUSE_SECONDS, user_key, ip, method, path, request_id,
            )
            _store.record_violation(user_key, OBJECT_PAUSE_SECONDS, 1)

        # ── A01: Track path scanning (mass 404s) ──────────────────────────
        if response.status_code == 404 and path.startswith("/api/"):
            if not trusted and _track_404(ip):
                logger.warning("[A01] Path scanning detected | ip=%s", ip)
                _record_violation(ip, trusted)

        # ── A09: Structured logging ───────────────────────────────────────
        if response.status_code >= 400:
            level = logging.CRITICAL if response.status_code >= 500 else logging.WARNING
            logger.log(
                level, "[A09] %d | ip=%s method=%s path=%s duration=%dms rid=%s",
                response.status_code, ip, method, path, duration_ms, request_id,
            )

        if duration_ms > SLOW_REQUEST_MS:
            logger.warning("[A09] Slow request | ip=%s method=%s path=%s duration=%dms rid=%s", ip, method, path, duration_ms, request_id)

        # ── A05 + A02: security headers are added by dispatch() ───────────
        response.headers["X-Request-ID"] = request_id

        return response
