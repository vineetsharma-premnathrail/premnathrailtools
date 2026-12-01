---
doc_id: ERP-SEC-002
title: Authentication and sessions
category: Security
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, administrators, security reviewers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Authentication and sessions

## 1. Purpose
This document describes how a person proves who they are, how a session is kept and ended, and how the other signed links (email approval, document share, record references) work. It describes behaviour read from `backend/app/modules/main/routes/auth.py`, `backend/app/auth/`, `backend/app/middleware/` and `backend/app/core/record_ref.py`.

## 2. Sign-in paths
| Path | Route | Who uses it | Result |
|---|---|---|---|
| Browser redirect | `GET /auth/microsoft-login`, then `GET /auth/callback` | Staff in a normal browser | Cookies set, redirect to the page they asked for |
| Teams silent sign-in | `POST /auth/teams-token` | Staff using the portal as a Teams tab | Access token in the body and cookies |
| Teams popup hand-off | `/auth/callback` with a one-time code, then `POST /auth/teams-exchange` | Teams clients that need a popup | Cookies set in the main frame |
| Android app | `POST /auth/teams-token` (same route) | Staff using the Android app | Access token in the body, stored on the device |

There is no password login. Microsoft Entra ID checks credentials, MFA and Conditional Access.

### 2.1 Browser sign-in
1. The portal creates a random `state` and puts it, with the page to return to, in a signed, HttpOnly, 10-minute `oauth_state` cookie on the browser that started the sign-in (path `/api/v1/auth`, SameSite=Lax, Secure when cookies are secure). Nothing is kept on the server, so there is no pool to fill. It then redirects to Microsoft. The return page must start with `/` (no other address is accepted).
2. Microsoft returns to `/auth/callback` with a code and the `state`. The `state` must equal the one in that browser's cookie (compared in constant time); a missing, expired, forged or different `state` is refused with "The sign-in state could not be verified ... Open the portal and sign in again". This also stops a login link started by someone else from signing the victim in. The cookie is cleared after use.
3. The portal exchanges the code and reads the person's profile.
4. If `DOMAIN_EMAIL` is set and the mail address is not in that domain, the sign-in is refused and logged as "not a company account".
5. The portal finds the account by email. A new person gets a new account with role `user`, no permissions beyond the default role, and takes over a waiting HR record if one exists for that email.
6. A person whom HR has marked as exited is refused and deactivated; so is a deactivated account. Both are logged with the reason.
7. Profile fields (name, phone, office location; department and designation unless HR owns them) refresh from Microsoft. Plant and department links are re-derived.
8. The access token and refresh token are issued and the sign-in is logged.

### 2.2 Teams silent sign-in and mobile
The Teams (or app) token from `getAuthToken` is checked before anything else:

| Check | Rule |
|---|---|
| Format | Must be a JWT; a malformed token gets 401 "Malformed token" |
| Request type | Body must be JSON (`Content-Type: application/json`), otherwise 415 |
| Audience (`aud`) | Must match **exactly** one of the allowed values: the client id, `api://<client id>`, `api://<host>/<client id>` for each configured host, or an entry of `AZURE_API_AUDIENCES`. A "ends with" match is not used. On refusal the message says how to add the address. |
| Issuer and tenant | Issuer must be Microsoft for the configured tenant; `tid` must equal `AZURE_TENANT_ID` |
| Signature | RS256 against the tenant's public keys (cached one hour) |
| Replay | **No one-time-use check.** Teams hands back the same token for about an hour, so rejecting a second use broke reloads and retries (owner decision 2026-10-27). The token is still signature, audience, tenant and expiry checked. |
| Domain and account status | Same domain, exited-employee and deactivated checks as browser sign-in (403 with a reason) |

After that the portal may swap the Teams token for a Graph token (on-behalf-of). A failure does not stop sign-in.

If the tab already holds a still-valid portal token (even an expired access token whose session is live), the new sign-in **continues that session** (rotated like a refresh) so the app-lock state is kept and the person is not asked for the app password again.

Teams often blocks cookies in its frame, so the access token is also returned in the response body and the tab sends it as a Bearer header. The refresh token stays cookie-only. The Android app keeps its token in the device's secure storage.

### 2.3 Teams popup code
For the popup flow the callback does not set cookies. It stores the tokens under a random one-time code valid for 120 seconds and redirects to a success page with that code; the main frame posts the code to `/auth/teams-exchange` and receives the cookies. A used or expired code is refused: "Invalid or expired Teams auth code".

## 3. Token and cookie types
| Name | Kind | Lifetime | Stored | Purpose |
|---|---|---|---|---|
| `session_token` cookie / Bearer token | Signed JWT (HS256, `SECRET_KEY`) with user id, email, role and session id (`sid`) | Token expiry: 15 minutes by default; 5 to 120 in Organization > Security & Sessions (`access_token_minutes`). Cookie `max_age`: always `ACCESS_TOKEN_EXPIRE_MINUTES` x 60 from the server environment, ignoring the setting | Cookie, `HttpOnly` | Proves the person on every API call |
| `refresh_token` cookie | Random 48-byte value, **only its SHA-256 hash** is stored in `user_sessions` | Session row expiry: 30 days sliding by default; 1 to 30 days in settings. Cookie `max_age`: always `REFRESH_TOKEN_EXPIRE_DAYS` x 86400 from the environment, ignoring the setting | Cookie, `HttpOnly`, path `/api/v1/auth` | Gets a new access token |
| `ms_access_token` cookie | Microsoft Graph token | 1 hour | Cookie, `HttpOnly` | Graph features for the session. The review notes nothing reads it (low finding). |
| Approval-email token | Signed JWT, purpose `approval_mail`, names one step and one person | 72 hours | In the email link only | See section 8 |
| Document-share token | Signed JWT, purpose `doc_share`, one document | 168 hours (7 days) | In the shared link only | See section 9 |
| Upload token | Signed JWT, purpose `direct_upload` | 24 hours | Held by the uploading page | Lets a large direct upload complete without server state |
| Record reference | Not a token; id masked and signed (HMAC) | Does not expire | In page URLs | See section 10 |

Tokens with a `purpose` and no user id are refused as sign-in tokens ("This token isn't a sign-in token"). In production an access token without a session id is refused.

## 4. Session lifecycle
```mermaid
sequenceDiagram
  participant B as Browser or app
  participant A as Portal API
  participant D as user_sessions
  B->>A: Sign in (Microsoft)
  A->>D: Create session row (hash of refresh token, expiry, device, IP, lock state locked)
  A-->>B: Access token (15 min) + refresh cookie
  B->>A: API calls with access token
  A->>D: Is the session in the token still live?
  A-->>B: 401 when access token expired
  B->>A: POST /auth/refresh (refresh cookie)
  A->>D: Old row revoked (rotated), new row created
  A-->>B: New access token + new refresh cookie
  B->>A: POST /auth/logout
  A->>D: Row revoked (logout)
```
*Figure 1: session life. Table equivalent below.*

| Step | What the portal does |
|---|---|
| Sign-in | Creates a `user_sessions` row; enforces the concurrent-session cap by revoking the oldest (reason `limit`) |
| Every API call | Verifies the token signature and expiry; loads the user (inactive gives 401); loads the session from `sid` and refuses it if missing, another user's or revoked ("Your session was signed out"); then applies the app lock |
| Refresh | Reads the cookie, looks up the hash; refuses missing, revoked or expired rows; applies the idle timeout (reason `idle`); refuses inactive users; revokes the old row (reason `rotated`) and issues a new pair. The new session keeps the lock state and last activity of the old one. |
| Logout | Revokes the session (reason `logout`) even when the access token has expired; also works from a Bearer token when the cookie is missing (Teams). Clears the cookies. Always answers 200. |
| Revoke from outside | Logout, admin revoke, deactivation, HR exit and the session cap all set `revoked_at`. Because the access token carries `sid`, access stops on the next call instead of at expiry. |

Settings in Organization > Security & Sessions (defaults in `organization/services/security.py`):

| Setting | Default | Range |
|---|---|---|
| Access token lifetime (minutes) | 15 | 5 to 120 |
| Session lifetime (days) | 30 | 1 to 30 |
| Idle timeout (minutes) | 0 (off) | 0 to 10080 |
| Concurrent sessions per user | 0 (unlimited) | 0 to 20 |
| App lock | On | on or off |
| App lock after idle (minutes) | 15 | 1 to 480 |
| App password minimum length | 6 | 4 to 32 |

Cookie lifetime versus setting: the access-token expiry and the session-row expiry follow the Organization setting, but the browser cookies use only the environment defaults (`auth.py` `_set_auth_cookies`). Raising a setting above the default therefore does not keep the cookie longer; lowering it shortens the token, not the cookie. verify: end-to-end effect in a browser.

Refresh-token reuse: `auth.py` now carries a grace window for a rotated token shown again (double click, two tabs) and treats later reuse as theft (review item AUTH-4). verify: exact behaviour and whether it is released (uncommitted change).

## 5. App lock (app password)
Laptops in the company share one Windows and Microsoft password, so Microsoft sign-in alone does not prove the person at the keyboard. Each person keeps a short **app password** of their own (hashed with PBKDF2-SHA256, 260,000 rounds).

| Rule | Behaviour |
|---|---|
| When it asks | After every new sign-in (a new session starts locked), after the idle minutes with no real activity, and when the person presses Lock now |
| Enforcement | On the server for every API call except `/auth/*`. A locked session gets 423 with a message: set a password, enter your app password, or set a new one |
| Activity | The page sends `X-User-Active: 1` only while the person is really using it, so background polling does not keep a laptop unlocked |
| Wrong password | 5 wrong tries lock unlocking for 15 minutes |
| Forgot password | A one-time temporary password (valid 15 minutes, resend after 120 seconds) is emailed to the person's Microsoft mailbox. It only lets them set a new password. |
| Mobile | The Android app can keep the app password in the Android Keystore-backed secure storage for fingerprint unlock, after the person agrees |
| Audit | Lock, unlock and reset events are written to the sign-in audit |

## 6. Account state and administrators
- The portal admin is the person named by `PORTAL_ADMIN_EMAIL`, applied at start and at that person's sign-in (owner decision 2026-11-12). An Azure Global Administrator flag is stored for information only and grants nothing (owner decision 2026-11-04).
- Accounts are matched by email address (an open finding recommends matching by Azure object id first).
- With `DOMAIN_EMAIL` empty, any tenant guest account can be created as a portal user with no permissions. Set it in production.

## 7. Rate limits on sign-in
Sign-in and refresh routes have a flood guard of 600 per minute per IP and are never IP-banned, so staff can always get back in. Other `/auth` routes allow 5 per minute. Browser sign-in state is kept in a per-browser signed cookie (section 2.1), not in a shared server pool, so anonymous requests cannot lock other people's sign-ins out.

## 8. Email approval links
Every approval step mails the approver the document details with Approve and Reject links.

| Property | Behaviour |
|---|---|
| Login | None needed. The signed token in the link is the credential (owner decision 2026-10-27). |
| Scope | One approval step and one person. The link stops working once that step is no longer pending for them. |
| Lifetime | 72 hours. After that: "This approval link is not valid or is older than 72 hours. Open My Approvals in the portal to decide it there." |
| Safe opening | Opening the link (GET) only shows the document and a comment box; mail scanners that open links change nothing. The decision is a POST from the confirm page. |
| Decision path | Same approval engine as My Approvals, with the same four-eyes and permission checks. A reason is required to reject. |
| Page security | Page has its own tight policy: no scripts, inline styles only, posts back to itself only, `no-referrer`, not indexed, not cached |
| Logging | The token is blanked in the server access log and in the injection scan log |

## 9. Document share links
For people with no portal account (for example an outside vendor on a technical offer request), the portal emails a link to one document: `/crm/documents/<id>/shared-content?token=...`. The token names the document type and id and expires in 7 days. The route verifies it matches that exact document, then streams the file through the backend (no SharePoint address is exposed). The route is public in the request guard by an exact path pattern, never a prefix. Limits: the link works for whoever holds it until expiry and cannot be revoked (owner decision, [ADR 0004](../11-decisions/0004-signed-document-share-links.md)); the token is visible in the access log (open finding).

## 10. Record references in page URLs
Page URLs carry a signed reference (for example `?id=Xk3v9QpL0aB7cD2eF1g`), never the raw record id (owner decision 2026-10-11).

| Property | Behaviour |
|---|---|
| Form | 19 characters; the id is hidden by XOR with a key-derived mask and tagged with an 8-byte HMAC; neither can be made without `SECRET_KEY` |
| Editing the link | Any change gives "Invalid link" instead of the next record. Only the canonical spelling is accepted. |
| Not tied to a user | A link still works when shared in Teams or email. What a person may open is decided by permission and data scope on every API call. |
| In API responses | When the client sends `X-Record-Refs: 1`, each `id` and `*_id` gets a `<name>_ref` beside it. The page turns a reference back into an id with `GET /api/v1/refs/{ref}`. |
| Guessing guard | An account that opens 25 different records it cannot access within 5 minutes is paused for 10 minutes |

Changing `SECRET_KEY` invalidates every reference, share link, approval link and session in one step.

## 11. Related protections for sessions
- **Cross-site requests:** cookie-authenticated POST, PUT, PATCH and DELETE must come from an allowed origin (`CSRFOriginMiddleware`). The Teams sign-in routes take no cookie and require a JSON body instead.
- **Double submit:** the portal sends an `Idempotency-Key` on writes; the server replays the first answer for 24 hours.
- **Conflicting edits:** key documents carry a lock version sent as `X-Lock-Version`; a stale save gets 409 naming who changed it.
- **Audit:** the audit trail records the session id, IP address, device and whether the call came from the web app or a Bearer token.

## Open points
- verify: exact-audience check on Teams and mobile sign-in is in the working tree; confirm it is released.
- verify: how the idle timeout is measured. It reads the age of the current session row, and each refresh creates a new row.
- verify: whether the Teams access token is kept in browser local storage (review item AUTH-9); read `frontend/src/lib/authStore.ts`.
- Open review themes that touch this document: reuse of rotated refresh tokens (fix in working tree), email-based account matching, rate-limit exemption for expired tokens, unused Graph cookie. See [ERP-SEC-004](security-review-2026-11.md).

## Related documents
- [Security architecture overview](security.md) · [Secure development guidelines](secure-development-guidelines.md) · [Threat model](threat-model.md)
- [ADR 0002 Microsoft SSO](../11-decisions/0002-microsoft-sso.md) · [ADR 0004 Signed document share links](../11-decisions/0004-signed-document-share-links.md)
- [Configuration](../12-reference/configuration.md) · [Approval types](../12-reference/approval-types.md)
