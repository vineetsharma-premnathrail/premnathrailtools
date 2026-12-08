"""Application-wide configuration, loaded from environment variables."""

import ipaddress
import logging
from urllib.parse import urlparse

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Microsoft's own, well-known Teams client application ids (public values, the
# same for every tenant). They are the apps that call getAuthToken() for a tab.
TEAMS_DESKTOP_MOBILE_CLIENT_ID = "1fec8e78-bce4-4aaf-ab1b-5451cc387264"
TEAMS_WEB_CLIENT_ID = "5e3ce6c0-2b1f-4285-8d4b-75ee78787346"


def _is_local_origin(url: str, *, allow_private: bool) -> bool:
    """True for localhost / loopback, and (allow_private) for an http origin on a
    private network or a .local name."""
    parts = urlparse(url if "://" in url else f"//{url}")
    host = (parts.hostname or "").lower()
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return allow_private and parts.scheme == "http" and host.endswith(".local")
    return addr.is_loopback or (allow_private and parts.scheme == "http" and addr.is_private)


class Settings(BaseSettings):
    app_name: str = "Premnathrail Portal"
    environment: str = "development"
    database_url: str = ""

    # Frontend
    FRONTEND_URL: str = "http://localhost:3000"

    # Comma-separated lists; production deploys must override these via env.
    ALLOWED_ORIGINS: str = (
        "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000"
    )
    ALLOWED_HOSTS: str = "localhost,127.0.0.1,testserver"

    # IPs of reverse proxies (e.g. Coolify/Traefik) allowed to set X-Forwarded-For.
    # Empty by default (fail closed) — the client-supplied header is otherwise
    # trivially spoofable and would let rate limiting/IP bans be bypassed.
    # Behind a reverse proxy in production, set this to that proxy's IP.
    TRUSTED_PROXIES: str = ""

    # Exempts 127.0.0.1/::1 from the OWASP middleware's rate limiting and IP
    # bans (app/middleware/owasp.py). False by default — only ever set True in
    # a local .env. Never set this in production: if the app sits behind a
    # same-host reverse proxy that isn't in TRUSTED_PROXIES (misconfigured),
    # every real external request also arrives from 127.0.0.1, and this flag
    # would blind the rate limiter/ban to all of them, not just a developer's
    # own machine.
    TRUSTED_LOCAL_DEV: bool = False

    # Data access for a module when a user's roles set none for it
    # (core/data_scope.py). "assigned" = own + assigned + anything they approve,
    # so changing a record id in the URL never opens a colleague's record unless
    # an admin widened the role (Organization › Role & Permissions).
    DEFAULT_DATA_SCOPE: str = "assigned"

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def allowed_hosts_list(self) -> list[str]:
        return [h.strip() for h in self.ALLOWED_HOSTS.split(",") if h.strip()]

    @property
    def azure_api_audiences_set(self) -> set[str]:
        """Exact `aud` values a Teams/mobile SSO token may carry (AUTH-1).

        Never a suffix match: an App ID URI like api://anything/<client_id>
        registered by another app in the tenant must not pass."""
        from urllib.parse import urlparse

        cid = self.AZURE_CLIENT_ID.strip()
        if not cid:
            return set()
        auds = {cid, f"api://{cid}"}
        hosts: set[str] = set()
        for url in [self.FRONTEND_URL, *self.allowed_origins_list]:
            host = urlparse(url).hostname
            if host:
                hosts.add(host.lower())
        hosts.update(h.lower() for h in self.allowed_hosts_list if h and "*" not in h)
        if self.environment == "production":
            hosts -= {"localhost", "127.0.0.1", "::1", "[::1]", "testserver"}
        auds.update(f"api://{h}/{cid}" for h in hosts)
        auds.update(a.strip() for a in self.AZURE_API_AUDIENCES.split(",") if a.strip())
        return auds

    @property
    def azure_sso_client_ids_set(self) -> set[str]:
        """Client apps allowed to obtain a Teams/mobile SSO token for this portal
        (the token's `azp` / `appid`, AUTH-10). Any other app in the tenant that
        gets a token for our API is refused, even with a valid signature."""
        ids = {
            TEAMS_DESKTOP_MOBILE_CLIENT_ID,
            TEAMS_WEB_CLIENT_ID,
            self.AZURE_CLIENT_ID.strip(),
            *(c.strip() for c in self.AZURE_SSO_CLIENT_IDS.split(",")),
        }
        return {i.lower() for i in ids if i}

    @property
    def trusted_proxies_set(self) -> set[str]:
        return {p.strip() for p in self.TRUSTED_PROXIES.split(",") if p.strip()}

    # Microsoft Azure OAuth
    AZURE_CLIENT_ID: str = ""
    AZURE_CLIENT_SECRET: str = ""
    AZURE_TENANT_ID: str = ""
    AZURE_REDIRECT_URI: str = "http://localhost:8000/auth/callback"
    # Extra exact audiences accepted on Teams/mobile SSO tokens (comma list).
    # The defaults below already cover <client_id>, api://<client_id> and
    # api://<host>/<client_id> for every host in FRONTEND_URL / ALLOWED_ORIGINS
    # / ALLOWED_HOSTS; set this only for an App ID URI on another host.
    AZURE_API_AUDIENCES: str = ""
    # Extra client application ids (comma list) allowed to present an SSO token
    # on /auth/teams-token, on top of the Teams desktop/mobile + web clients and
    # AZURE_CLIENT_ID. Add the Android app's own client id here, plus the
    # Outlook / Microsoft 365 host client ids if the tab is ever opened there.
    AZURE_SSO_CLIENT_IDS: str = ""
    DOMAIN_EMAIL: str = ""  # e.g., "@premnathrail.com" — empty means allow all domains
    # The one portal admin (owner, 2026-11-12). Set in the server's environment
    # only; applied on every start and when that person logs in. Empty = leave
    # the admin as it is. See app/cli/set_admin.py.
    PORTAL_ADMIN_EMAIL: str = ""

    # Cookies: Teams runs the app inside an iframe (top-level site is
    # teams.microsoft.com), so cross-site cookies need SameSite=None, which
    # browsers only honor when Secure=True (i.e. served over HTTPS).
    SECURE_COOKIES: bool = False

    # JWT
    SECRET_KEY: str = "..."

    # Short-lived: minimizes the damage window if a session_token is ever
    # leaked (XSS, logs, a stolen device snapshot). Session length for an
    # active user comes from REFRESH_TOKEN_EXPIRE_DAYS instead — see
    # /auth/refresh, which is what actually keeps daily-active users signed
    # in without re-prompting for Microsoft login.
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15

    # Refresh tokens are opaque (not JWTs) and stored hashed in `user_sessions`,
    # so — unlike a bare JWT — they can be revoked server-side (logout,
    # deactivation, password/security incident) before they naturally expire.
    # Sliding: every refresh issues a new one with a fresh expiry, so only
    # someone who has not opened the portal for this many days is signed out
    # (and the login page then signs them back in with Microsoft by itself).
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # SharePoint (ERP attachment storage)
    SHAREPOINT_SITE_ID: str = ""
    SHAREPOINT_FOLDER: str = "ERP-media"

    # ERP notification email (app-only Graph sendMail)
    SENDER_EMAIL: str = ""
    TEAM_EMAIL: str = ""
    PURCHASE_EMAIL: str = ""
    RND_EMAIL: str = ""
    APP_BASE_URL: str = "http://localhost:8000"

    # GSTIN lookup (gstinapi.in) — used to auto-fill Vendor/Organization forms
    GSTINAPI_KEY: str = ""
    GSTINAPI_BASE_URL: str = "https://www.gstinapi.in"

    # Local AI assistant service (guide/how-to answers only). Empty URL = assistant off.
    AI_SERVICE_URL: str = ""
    AI_SERVICE_TOKEN: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def _use_installed_postgres_driver(self) -> "Settings":
        # Only psycopg (v3) is installed (requirements.txt). A plain
        # postgresql:// / postgres:// URL (as hosting panels usually give it)
        # makes SQLAlchemy load psycopg2, which isn't there, and the deploy's
        # `alembic upgrade head` dies with "No module named 'psycopg2'".
        for prefix in ("postgresql://", "postgres://"):
            if self.database_url.startswith(prefix):
                self.database_url = "postgresql+psycopg://" + self.database_url[len(prefix):]
        return self

    @model_validator(mode="after")
    def _reject_placeholder_secret_in_production(self) -> "Settings":
        weak = not self.SECRET_KEY or self.SECRET_KEY == "..." or len(self.SECRET_KEY) < 32
        # Fail closed: ENVIRONMENT defaults to "development", so a deploy that forgot
        # to set it must not silently run with a forgeable key. A public (non-local)
        # frontend URL or allowed origin means this is not a developer laptop.
        local = ("localhost", "127.0.0.1", "[::1]")
        public = any(
            o and not any(h in o for h in local)
            for o in [self.FRONTEND_URL, *self.allowed_origins_list]
        )
        if weak and (self.environment == "production" or public):
            raise ValueError(
                "SECRET_KEY must be set to a strong, unique value (32+ chars) when environment=production "
                "or when FRONTEND_URL / ALLOWED_ORIGINS point to a non-local address (set ENVIRONMENT=production and SECRET_KEY in the host's env). "
                "Refusing to start with a placeholder/weak key, since it would let anyone forge session tokens."
            )
        return self

    @model_validator(mode="after")
    def _secure_cookies_on_real_deployments(self) -> "Settings":
        # SEC-9: a real deployment (production, or a non-local FRONTEND_URL /
        # ALLOWED_ORIGINS - same test as the SECRET_KEY check above) always gets
        # Secure cookies, whatever SECURE_COOKIES says. A missing env var must not
        # leave session cookies travelling over plain HTTP, and must not take the
        # deploy down either, so it is corrected instead of refused. Only a
        # localhost setup keeps non-secure cookies (browsers drop Secure cookies
        # on http://localhost for SameSite=None). An http origin on a private network
        # (192.168.x.x, 10.x, 172.16-31.x, *.local: a phone or colleague on the LAN
        # reaching a dev machine) counts as local too, unless environment=production.
        production = self.environment == "production"
        public = any(
            o and not _is_local_origin(o, allow_private=not production)
            for o in [self.FRONTEND_URL, *self.allowed_origins_list]
        )
        if (self.environment == "production" or public) and not self.SECURE_COOKIES:
            if "SECURE_COOKIES" in self.model_fields_set:
                logging.getLogger("app.config").warning(
                    "SECURE_COOKIES is set to false but this deployment is public (environment=%s, FRONTEND_URL=%s): "
                    "forcing Secure cookies on. Remove SECURE_COOKIES=false or set it to true, and serve the site over HTTPS.",
                    self.environment, self.FRONTEND_URL,
                )
            self.SECURE_COOKIES = True
        return self


settings = Settings()
