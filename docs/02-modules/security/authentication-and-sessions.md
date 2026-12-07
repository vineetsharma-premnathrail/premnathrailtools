---
doc_id: ERP-MOD-SEC-002
title: Security - Authentication and sessions
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, security reviewers, developers, support staff
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/auth/microsoft.py, backend/app/auth/jwt_handler.py, backend/app/modules/main/routes/auth.py, backend/app/modules/main/routes/app_lock.py, backend/app/modules/main/services/app_lock.py, backend/app/modules/main/models/user_session.py, backend/app/modules/organization/services/security.py, backend/app/modules/organization/routes/security.py, backend/app/middleware/csrf.py, backend/app/middleware/owasp.py, backend/app/core/config.py, backend/app/cli/set_admin.py, frontend/src/app/login/page.tsx, frontend/src/app/auth/teams-success/page.tsx, frontend/src/lib/teamsAuth.ts, frontend/src/lib/api.ts, frontend/src/lib/appLock.ts, frontend/src/lib/appLockState.ts, frontend/src/store/authStore.ts, frontend/src/hooks/useAuth.ts, frontend/src/components/shared/AppLock.tsx, frontend/src/components/Sidebar.tsx
---

# Security - Authentication and sessions

This document describes how a person signs in to the portal, how the session is kept and ended, and the app password lock that sits on top of the Microsoft sign-in. It covers the backend routes under `/auth`, the token and cookie rules, the frontend login and lock screens, and the settings that control session length. User accounts, provisioning and the Azure directory sync are in [users-and-provisioning.md](users-and-provisioning.md). Roles and permissions are in [role-model-and-permissions.md](role-model-and-permissions.md). Request protection (rate limits, headers, the CSRF middleware as a whole) is in [request-protection-and-headers.md](request-protection-and-headers.md). The audit trail is in [audit-trail.md](audit-trail.md). The Organization Security & Sessions settings screen and the device apps are in [security-settings-and-device-apps.md](security-settings-and-device-apps.md).

Generated references: [Main API](../../03-reference/api/main.md), [Organization API](../../03-reference/api/organization.md), [configuration names](../../03-reference/configuration.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

All routes in this document are mounted under the prefix `/api/v1` (`backend/app/main.py:624`, `backend/app/main.py:625`).

## 1. Place in the business flow

Every module of the portal sits behind this one sign-in. The portal has no local password login: authentication is Microsoft Entra ID (Azure AD) single sign-on, in a normal browser through the OAuth redirect and inside Microsoft Teams through the Teams SSO token (`backend/app/modules/organization/services/security.py:1`, `backend/app/modules/main/models/user.py:14`). The code has no dev-login route, and a search of `backend/app` for a dev login finds none. The columns `hashed_password` and `must_change_password` exist on the user table but are marked dormant and are not read by any sign-in path (`backend/app/modules/main/models/user.py:84`, `backend/app/modules/main/models/user.py:94`, `backend/app/modules/main/models/user.py:97`).

MFA, the Microsoft password policy and Microsoft account lockout are configured in Entra, not in the portal. The portal owns what happens after sign-in: session length, idle timeout, the number of concurrent sessions, revoking sessions, the audit of sign-ins, and the portal's own app password lock (`backend/app/modules/organization/services/security.py:1`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Login | `/login` | Heading "Welcome back", text "Sign in with your Microsoft account to continue.", the button "Sign in with Microsoft" (while busy "Redirecting to Microsoft…"), the note "Use your official work email address to sign in.", links to Privacy Policy, Terms of Use and Permissions | `frontend/src/app/login/page.tsx:249`, `frontend/src/app/login/page.tsx:250`, `frontend/src/app/login/page.tsx:300`, `frontend/src/app/login/page.tsx:305`, `frontend/src/app/login/page.tsx:310` |
| Teams sign-in return page | `/auth/teams-success` | Runs only inside the Teams sign-in window. Hands the one-time code back to the Teams tab with `notifySuccess`, or `notifyFailure('missing_code')` when no code is present. Outside Teams it shows "This page must be opened from inside Microsoft Teams." | `frontend/src/app/auth/teams-success/page.tsx:12`, `frontend/src/app/auth/teams-success/page.tsx:31`, `frontend/src/app/auth/teams-success/page.tsx:37` |
| App lock overlay | shown over every `/dashboard` page | Cover "Checking your session…", then one of: "Set your app password", "Portal locked", "Set a new app password", "Change app password" | `frontend/src/components/shared/AppLock.tsx:213`, `frontend/src/components/shared/AppLock.tsx:225`, `frontend/src/app/dashboard/layout.tsx:102` |
| User menu | Sidebar | Buttons "Lock now", "Change app password" and "Sign out" | `frontend/src/components/Sidebar.tsx:440`, `frontend/src/components/Sidebar.tsx:458` |

### Login page behaviour

- The page asks `/auth/me` once. If a user is returned it goes to `/dashboard` (`frontend/src/app/login/page.tsx:73`, `frontend/src/app/login/page.tsx:77`).
- It tries to sign the person in by itself, with no click, unless the person signed out deliberately (the browser-wide flag `pr-signed-out` in local storage) or the URL carries an `error` parameter. The attempt is made once per two minutes per tab (`AUTO_RETRY_GAP_MS`, 2 minutes). If it comes back signed out again, the page shows "Automatic sign-in didn't keep you signed in — this browser may be blocking the portal's cookies. Tap below to sign in, and allow cookies for this site if it happens again." (in Teams: "Automatic Teams sign-in didn't complete a moment ago. Tap below to sign in.") (`frontend/src/app/login/page.tsx:27`, `frontend/src/app/login/page.tsx:31`, `frontend/src/app/login/page.tsx:100`, `frontend/src/app/login/page.tsx:113`, `frontend/src/app/login/page.tsx:116`).
- In a plain browser the page sends the browser to `<NEXT_PUBLIC_API_URL>/auth/microsoft-login` (`frontend/src/app/login/page.tsx:123`, `frontend/src/app/login/page.tsx:172`). Inside Teams it first tries the silent Teams sign-in and, if that fails, the Teams popup sign-in (`frontend/src/app/login/page.tsx:127`, `frontend/src/app/login/page.tsx:130`).
- The Sign in button clears the sign-out flag first (`frontend/src/app/login/page.tsx:165`).
- The error codes the backend puts in the `error` parameter map to these texts. Any other code shows "Sign-in failed. Please try again." (`frontend/src/app/login/page.tsx:12`, `frontend/src/app/login/page.tsx:68`).

| `error` value | Text shown |
|---|---|
| `unauthorized` | "Your Microsoft account's email domain is not authorized for this portal." |
| `inactive` | "Your account has been deactivated. Contact an administrator." |
| `linked` | "This email is linked to a different Microsoft account. Ask the portal admin to re-link it in Users." |
| `exited` | "Your employment was closed in HR & Administration, so portal sign-in is disabled. If you have rejoined, ask HR to complete a joining event for you in HR > Lifecycle." |

If Microsoft sign-in works but `/auth/me` then fails inside Teams, the page shows "Microsoft sign-in worked, but the portal could not load your profile (<reason>). Tap below to try again; if it keeps happening, tell the portal admin." (`frontend/src/app/login/page.tsx:81`, `frontend/src/app/login/page.tsx:87`).

### Front-end session handling

| Item | Behaviour | Source |
|---|---|---|
| API client | Sends cookies (`withCredentials`) and, when the store holds a token, an `Authorization: Bearer` header | `frontend/src/lib/api.ts:21`, `frontend/src/lib/api.ts:43` |
| Browser sessions | Authenticated by the HttpOnly `session_token` cookie. `user`, not `token`, is the "am I signed in" signal | `frontend/src/store/authStore.ts:13`, `frontend/src/store/authStore.ts:15` |
| Teams tab token | Kept in `sessionStorage` under `pr-tab-token`, never in local storage. Only the profile is persisted to local storage | `frontend/src/store/authStore.ts:49`, `frontend/src/store/authStore.ts:139` |
| 401 handling | On a 401 the client makes one `POST /auth/refresh` (concurrent 401s share one call) and retries the request once. In Teams, if refresh fails and the person did not sign out deliberately, it signs in again silently with a new Teams token. If nothing works the session is cleared and the browser goes to `/login` | `frontend/src/lib/api.ts:163`, `frontend/src/lib/api.ts:189`, `frontend/src/lib/api.ts:198`, `frontend/src/lib/api.ts:215` |
| 403 handling | A 403 outside `/auth/` re-reads `/auth/me` (throttled to once per 60 seconds) so changed roles reach an open tab | `frontend/src/lib/api.ts:208`, `frontend/src/store/authStore.ts:63` |
| Window focus | Focus and visibility changes re-read `/auth/me` (same throttle) | `frontend/src/hooks/useAuth.ts:36`, `frontend/src/hooks/useAuth.ts:37` |
| Not signed in | A protected page with no user sends the browser to `/login` | `frontend/src/hooks/useAuth.ts:47` |
| Sign out | `logout()` calls `POST /auth/logout`, clears the user and token, removes the stored profile, sets the sign-out flag in local storage, clears unsaved form drafts and pending save keys | `frontend/src/store/authStore.ts:110`, `frontend/src/store/authStore.ts:119`, `frontend/src/store/authStore.ts:123`, `frontend/src/store/authStore.ts:125` |
| 423 handling | A 423 from any call tells the lock screen to open | `frontend/src/lib/api.ts:85`, `frontend/src/lib/appLockState.ts:19` |
| Activity header | `X-User-Active: 1` is sent only while the person used the page in the last 60 seconds and the call is not marked background | `frontend/src/lib/api.ts:79`, `frontend/src/lib/appLockState.ts:9` |

## 3. Sign-in flows

### 3.1 Browser sign-in (OAuth redirect)

1. `GET /auth/microsoft-login` needs `AZURE_CLIENT_ID` and `AZURE_TENANT_ID`; otherwise it answers 503 "Microsoft OAuth not configured". It creates a random `state`, reads the page to return to from `next` (only a path that starts with a single `/` and has no scheme or host is accepted; anything else becomes `/`), sets the signed state cookie and redirects (302) to Microsoft. `account=pick` adds Microsoft's account picker (`prompt=select_account`); no code under `frontend/src` sends that parameter, so only a hand-built link uses it; without it no prompt is sent so a browser already signed in to Microsoft is signed straight in (`backend/app/modules/main/routes/auth.py:471`, `backend/app/modules/main/routes/auth.py:204`, `backend/app/auth/microsoft.py:20`). The delegated scope requested is `User.Read` (`backend/app/auth/microsoft.py:27`).
2. The state cookie `oauth_state` is a signed token holding `state` and `next`, HttpOnly, `Secure` per `SECURE_COOKIES`, SameSite Lax, path `/api/v1/auth`, 600 seconds. Nothing is kept in server memory, so anonymous calls cannot fill a pool (`backend/app/modules/main/routes/auth.py:43`, `backend/app/modules/main/routes/auth.py:212`).
3. `GET /auth/callback?code=...&state=...` first checks the cookie. If it is missing, forged, expired or its `state` differs (constant-time compare), the answer is 400 "The sign-in state could not be verified: the sign-in window expired (10 minutes) or was started in another browser. Open the portal and sign in again." (`backend/app/modules/main/routes/auth.py:223`). The cookie is deleted only when the callback function returns a response, which includes the redirects to `/login?error=<code>` (`backend/app/modules/main/routes/auth.py:492`, `backend/app/modules/main/routes/auth.py:494`). When the state check fails (line 491) or an exception is raised (the 400 for a code Microsoft rejects, below), the cookie is not deleted and lapses after its 600 seconds.
4. The code is exchanged for a Microsoft token and the profile is read from Microsoft Graph (`id`, display name, mail, user principal name, job title, department, mobile phone, office location) (`backend/app/auth/microsoft.py:37`, `backend/app/auth/microsoft.py:50`). The email is `mail`, else `userPrincipalName`.
5. The checks and the account match are in section 3.3. On success the browser is redirected to `FRONTEND_URL` plus `next` with the cookies set (`backend/app/modules/main/routes/auth.py:617`).

If Microsoft rejects the code, the route answers 400 "Microsoft did not accept this sign-in (the sign-in code was already used, has expired, or the portal's Microsoft app settings are wrong). Go back to the portal and sign in again; if it keeps failing, ask the portal admin to check the server log." Microsoft's own wording goes to the log only (`backend/app/modules/main/routes/auth.py:621`).

### 3.2 Teams single sign-on

**Silent sign-in: `POST /auth/teams-token`.** The Teams tab sends `{token, previous_token?}` as JSON. The checks run in this order and each stops the request (`backend/app/modules/main/routes/auth.py:633`):

| Order | Check | Answer |
|---|---|---|
| 1 | Content type must be `application/json` | 415 "Send this sign-in request as JSON (Content-Type: application/json)." (`backend/app/modules/main/routes/auth.py:153`) |
| 2 | `token` present | 400 "Missing token" |
| 3 | `AZURE_TENANT_ID` and `AZURE_CLIENT_ID` set | 503 "Azure AD not configured" |
| 4 | Token payload readable | 401 "Malformed token" |
| 5 | `aud` exactly one of the allowed audiences (no suffix matching) | 401 "Token not issued for this application. If the portal moved to a new address, add its App ID URI to AZURE_API_AUDIENCES on the server." |
| 6 | `iss` starts with the Microsoft login or STS address | 401 "Token not issued by Microsoft" |
| 7 | `tid` equals the configured tenant | 401 "Token not issued by the expected Azure AD tenant" |
| 8 | Microsoft signing keys fetched (cached one hour; refetched once when the token's key id is not in the cached list) | 503 "The portal could not reach Microsoft to check your Teams sign-in. Try again in a minute; if it keeps failing, ask the portal admin to check the server's internet access to login.microsoftonline.com." |
| 9 | Signature (RS256 only), audience, issuer (two accepted forms for the tenant), expiry and not-before, no leeway | 401 "Your Teams sign-in token has expired. Close and reopen the portal tab in Teams to get a new one." for an expired token, otherwise 401 "Teams sign-in token was rejected: it is not signed by Microsoft for this portal. Close and reopen the portal tab in Teams; if it keeps happening, tell the portal admin." |
| 10 | Must be a delegated token: no `idtyp=app` and a non-empty `scp` | 401 "This token belongs to an application, not to a signed-in person. Open the portal from Teams or the portal's own sign-in page." |
| 11 | `scp` contains `access_as_user` | 401 "This token was not granted the portal's access_as_user permission. Ask the portal admin to expose the access_as_user scope on the portal's Microsoft app and pre-authorize the Teams clients." |
| 12 | Requesting client (`azp` or `appid`) is in the allowed list | 401 "This token was requested by an application the portal does not trust for sign-in (client id <id>). If it is the portal's own Android app or a Microsoft 365 host, the portal admin must add its client id to AZURE_SSO_CLIENT_IDS on the server." |
| 13 | Email from `preferred_username` or `upn` contains `@` | 403 "Your Microsoft account has no email address in this sign-in token, so the portal cannot match it to a user. Ask the portal admin to check your email in Microsoft 365 and in Users." |
| 14 | Company domain (when `DOMAIN_EMAIL` is set) | 403 "Account not authorized for this portal" |
| 15 | Account match (section 3.3) | 403 with the "linked to a different Microsoft account" text |
| 16 | HR exit | 403 with the exit text: "Your employment was closed in HR & Administration[ on dd-mm-yyyy], so portal sign-in is disabled. If you have rejoined, ask HR to complete a joining event for you in HR > Lifecycle." (`backend/app/modules/hr/services/exit_guard.py:42`) |
| 17 | Account active | 403 "Account deactivated" |

Source for the table: `backend/app/modules/main/routes/auth.py:637` to `backend/app/modules/main/routes/auth.py:789`, `backend/app/modules/main/routes/auth.py:91`, `backend/app/modules/main/routes/auth.py:120`.

**Which refusals are audited.** Only four Teams refusals write an audit row (action `login_failed`, channel `teams`): "not a company account" (step 14), "email is linked to a different Microsoft account" (step 15), "employee exited in HR" (step 16) and "account deactivated" (step 17). Every refusal before step 14 writes no audit row (`backend/app/modules/main/routes/auth.py:766`, `backend/app/modules/main/routes/auth.py:264`, `backend/app/modules/main/routes/auth.py:784`, `backend/app/modules/main/routes/auth.py:788`).

The allowed audiences are the client id, `api://<client id>` and `api://<host>/<client id>` for every host in `FRONTEND_URL`, `ALLOWED_ORIGINS` and `ALLOWED_HOSTS` (localhost names are removed in production), plus the list in `AZURE_API_AUDIENCES`. The allowed client applications are the Teams desktop/mobile client, the Teams web client, the portal's own client id and the list in `AZURE_SSO_CLIENT_IDS` (`backend/app/core/config.py:73`, `backend/app/core/config.py:97`).

After the checks: when `previous_token` is a portal token of the same user whose session is still valid (not revoked, not expired, not idle), that session is revoked as `rotated` and the new one inherits its app lock state, so the person is not asked for the app password again. Otherwise a new session starts locked and a successful `login` audit row is written. The answer is `{"ok": true, "access_token": <token>}` and the same cookies as a browser sign-in are set; the token is also in the body because Teams often drops third-party cookies. The refresh token stays cookie-only (`backend/app/modules/main/routes/auth.py:161`, `backend/app/modules/main/routes/auth.py:795`, `backend/app/modules/main/routes/auth.py:807`).

**No replay check.** The Teams token is not made single-use. The owner decision of 2026-10-27 is recorded in the code: Teams returns the same cached token for about an hour, and rejecting a second use broke retries and silent renewals. The token is still checked for signature, audience, tenant and expiry (`backend/app/modules/main/routes/auth.py:66`).

**Popup sign-in.** Used when silent sign-in needs the person (consent, MFA). The tab opens `/auth/microsoft-login?next=/auth/teams-success` in a Teams authentication window (600 by 640). The callback sees `next` equal to `/auth/teams-success`, stores the tokens in a process-memory dictionary under a random one-time code valid 120 seconds, and redirects to `/auth/teams-success?code=<code>`. That page returns the code to the tab, which calls `POST /auth/teams-exchange` with `{code}`. The code is removed on first use; an unknown or expired code answers 400 "Invalid or expired Teams auth code". The answer has the same body and cookies as the silent sign-in (`backend/app/modules/main/routes/auth.py:57`, `backend/app/modules/main/routes/auth.py:604`, `backend/app/modules/main/routes/auth.py:812`, `frontend/src/lib/teamsAuth.ts:111`).

**Teams detection on the front end.** The page counts as Teams when the tab URL carried `inTeams=1` earlier in the tab session, when the user agent contains "Teams/", or when it runs inside a frame. The Teams SDK initialisation is raced against a timeout of 12 seconds when everything says Teams and 1.5 seconds otherwise. Silent sign-in tries `getAuthToken()` twice with a 1.5 second pause (`frontend/src/lib/teamsAuth.ts:24`, `frontend/src/lib/teamsAuth.ts:29`, `frontend/src/lib/teamsAuth.ts:45`, `frontend/src/lib/teamsAuth.ts:94`). A refusal from the server is shown as "Teams sign-in was refused: <detail>." (`frontend/src/lib/teamsAuth.ts:76`).

### 3.3 Who is let in, and which account is used

Browser flow, in order (`backend/app/modules/main/routes/auth.py:520`):

| Step | Refusal | Redirect `error` | Audit reason (action `login_failed`) |
|---|---|---|---|
| Microsoft returned no `@` in the email | yes | `unauthorized` | "Microsoft returned no email address" |
| `DOMAIN_EMAIL` set and email not in that domain | yes | `unauthorized` | "not a company account" |
| Email already belongs to a user with a different Microsoft id | yes | `linked` | "email is linked to a different Microsoft account" |
| Existing user is exited in HR (the account is also switched off if it was active) | yes | `exited` | "employee exited in HR" |
| Account inactive (checked after the profile update and organization link) | yes | `inactive` | "account deactivated" |

Account match (`backend/app/modules/main/routes/auth.py:251`): identity is the Microsoft object id. The user with that `azure_id` is used. If nobody has it, the email is matched case-insensitively; a user found by email with no Microsoft id yet takes this one (a pre-created or HR-created account); a user whose stored id differs is refused and audited. A stored id is never overwritten. The text for the refusal is "This email is linked to a different Microsoft account - ask the portal admin to re-link it in Users." (`backend/app/modules/main/routes/auth.py:247`).

A person with no account gets one: role `user`, active, with name, designation, department, phone and office location from Microsoft (browser flow) or only email, name and Microsoft id (Teams flow). No HR record is adopted at account creation any more; `link_pending_profile` is switched off, and only a portal admin links an account to an HR record (see [users-and-provisioning.md](users-and-provisioning.md) section 6). New accounts hold no roles; module access comes only from roles (`backend/app/modules/main/routes/auth.py:535`, `backend/app/modules/main/routes/auth.py:774`).

For an existing user the browser flow updates the name, phone and office location from Microsoft on every sign-in, and designation and department unless HR owns them. It then tries to read the Microsoft manager (a failure is expected on tenants that did not grant it and is only logged; the manager is not applied to a Director or to a user whose organization fields HR owns), links branch and department, refreshes the Azure Global Administrator flag and applies the server's portal admin setting (`backend/app/modules/main/routes/auth.py:554`, `backend/app/modules/main/routes/auth.py:574`, `backend/app/modules/main/routes/auth.py:594`). The Teams flow updates none of the profile fields (`backend/app/modules/main/routes/auth.py:779`).

`is_azure_admin` is stored for information only and grants nothing. It is refreshed at sign-in; if Graph cannot be asked the old value stays (`backend/app/modules/main/routes/auth.py:439`). The portal admin is the `PORTAL_ADMIN_EMAIL` server setting, applied at every server start by the entrypoint and again when that person signs in; there is exactly one admin, and the change is audited and told to the Directors (the users with the `is_partner` flag, called Directors on screens since 2026-12-02; the flag name is unchanged) by bell and Teams (`backend/app/cli/set_admin.py:1`, `backend/app/modules/main/routes/auth.py:461`, `docker-entrypoint.sh:12`).

## 4. Tokens, cookies and sessions

### 4.1 Token kinds

Each signed token type has its own key, derived from `SECRET_KEY` with HMAC-SHA256 and a purpose label, so a token made for one purpose fails the signature check for every other. The `purpose` claim is checked as a second guard. The library pins HS256, so `alg: none` and key-confusion tokens are refused (`backend/app/auth/jwt_handler.py:1`, `backend/app/auth/jwt_handler.py:54`, `backend/app/auth/jwt_handler.py:102`).

| Purpose | Used for | Lifetime | Source |
|---|---|---|---|
| `access` | The portal session (access) token | Organization Security setting, default from `ACCESS_TOKEN_EXPIRE_MINUTES` (15) | `backend/app/auth/jwt_handler.py:120`, `backend/app/core/config.py:148` |
| `oauth_state` | OAuth state cookie | 600 seconds | `backend/app/modules/main/routes/auth.py:52` |
| `share` | Document share link | 168 hours by default | `backend/app/auth/jwt_handler.py:146` |
| `upload` | Direct-upload ticket | 24 hours by default | `backend/app/auth/jwt_handler.py:169` |
| `approval_mail` | Approval e-mail link | set by the approval mail code (see [approval-email-and-delegation.md](approval-email-and-delegation.md)) | `backend/app/auth/jwt_handler.py:37` |

Refresh tokens are not JWTs: 48 random bytes in URL-safe form, SHA-256 hashed before storage; the raw value exists only in the cookie (`backend/app/auth/jwt_handler.py:107`, `backend/app/auth/jwt_handler.py:116`).

Tokens signed with the raw `SECRET_KEY` before the key separation are still accepted until 2026-12-05 (UTC), and only when they do not claim to have been issued on or after 2026-11-28. After that date the raw key is refused (`backend/app/auth/jwt_handler.py:43`, `backend/app/auth/jwt_handler.py:46`, `backend/app/auth/jwt_handler.py:90`).

The access token carries `sub` (user id), `email`, `role` and `sid` (session id) (`backend/app/modules/main/routes/auth.py:375`).

### 4.2 Lifetimes and the sliding session

| Setting | Default | Range | Message when outside the range | Source |
|---|---|---|---|---|
| `access_token_minutes` | `ACCESS_TOKEN_EXPIRE_MINUTES`, 15 | 5 to 120 | "Access token lifetime must be 5–120 minutes." | `backend/app/modules/organization/services/security.py:22`, `backend/app/modules/organization/services/security.py:35` |
| `refresh_token_days` | `REFRESH_TOKEN_EXPIRE_DAYS`, 30 | 1 to 30 | "Session lifetime must be 1–30 days." | `backend/app/modules/organization/services/security.py:23`, `backend/app/core/config.py:156` |
| `idle_timeout_minutes` | 0 (off) | 0 to 10080 | "Idle timeout must be 0 (off) up to 10080 minutes (7 days)." | `backend/app/modules/organization/services/security.py:24`, `backend/app/modules/organization/services/security.py:37` |
| `max_sessions_per_user` | 0 (unlimited) | 0 to 20 | "Concurrent sessions must be 0 (unlimited) up to 20." | `backend/app/modules/organization/services/security.py:25`, `backend/app/modules/organization/services/security.py:38` |
| `app_lock_enabled` | true | on/off | none | `backend/app/modules/organization/services/security.py:30`, `backend/app/modules/organization/services/security.py:41` |
| `app_lock_idle_minutes` | 15 | 1 to 480 | "App lock after idle must be 1–480 minutes." | `backend/app/modules/organization/services/security.py:26`, `backend/app/modules/organization/services/security.py:42` |
| `app_password_min_length` | 6 | 4 to 32 | "App password minimum length must be 4–32 characters." | `backend/app/modules/organization/services/security.py:27`, `backend/app/modules/organization/services/security.py:43` |

The settings are stored under the organization setting key `security`. A value outside its range is refused with 422 and the text above followed by " You entered <value>." A value equal to the one already stored is skipped without the range check, so an environment default outside the range does not block saving the other fields. Every change writes an audit row "<name> changed security settings: <key> <old> → <new>" (`backend/app/modules/organization/services/security.py:55`, `backend/app/modules/organization/services/security.py:63`, `backend/app/modules/organization/services/security.py:69`, `backend/app/modules/organization/services/security.py:83`). The screen and routes that edit them are described in [security-settings-and-device-apps.md](security-settings-and-device-apps.md); the permission is Organization › Security & Sessions, view for reading and edit for changing (`backend/app/modules/organization/routes/security.py:18`).

**Sliding session.** Every `POST /auth/refresh` revokes the presented session row as `rotated` and creates a new one with a fresh expiry of `refresh_token_days` from now. A user who opens the portal at least once in that period never has to sign in again; someone absent longer is signed out, and the login page then signs them in again with Microsoft by itself (`backend/app/modules/main/routes/auth.py:966`, `backend/app/modules/organization/services/security.py:147`, `backend/app/core/config.py:150`).

**Concurrent session cap.** Before a new session row is created the oldest live rows beyond `max_sessions_per_user - 1` are revoked with reason `limit` (`backend/app/modules/organization/services/security.py:130`).

**Idle timeout.** Measured from the `created_at` of the session row, which is renewed at every rotation. It is checked at `/auth/refresh` and when a Teams tab continues a session; it is not checked on ordinary API calls. At refresh the session is revoked as `idle` and the answer is 401 "Signed out after inactivity — sign in again." (`backend/app/modules/organization/services/security.py:151`, `backend/app/modules/main/routes/auth.py:953`).

### 4.3 Cookies

| Cookie | Value | Attributes | Source |
|---|---|---|---|
| `session_token` | Access token | HttpOnly; `Secure` per `SECURE_COOKIES`; SameSite `none` when secure, else `lax`; max age `ACCESS_TOKEN_EXPIRE_MINUTES` x 60; default path | `backend/app/modules/main/routes/auth.py:186` |
| `refresh_token` | Raw refresh token | Same, max age `REFRESH_TOKEN_EXPIRE_DAYS` x 86400, path `/api/v1/auth` (sent only to the auth routes) | `backend/app/modules/main/routes/auth.py:197` |
| `oauth_state` | Signed state | HttpOnly; SameSite `lax`; 600 s; path `/api/v1/auth` | `backend/app/modules/main/routes/auth.py:212` |

Logout deletes `session_token`, the legacy `ms_access_token` (no longer set; deleted to clean up old browsers) and `refresh_token` (`backend/app/modules/main/routes/auth.py:1013`).

Two separate rules decide what counts as a public deployment:

- `SECURE_COOKIES` is forced on when the environment is production or when `FRONTEND_URL` or `ALLOWED_ORIGINS` is not local. For this rule only, an address on a private network (192.168.x.x, 10.x, 172.16 to 31.x, `*.local`) counts as local unless the environment is production (`backend/app/core/config.py:205`, `backend/app/core/config.py:216`).
- The `SECRET_KEY` check refuses to start with a missing or short key (under 32 characters) in production, or when any origin is not `localhost`, `127.0.0.1` or `[::1]`. A LAN address therefore counts as public for this rule (`backend/app/core/config.py:175`, `backend/app/core/config.py:192`, `backend/app/core/config.py:197`).

### 4.4 The session row and its end reasons

The table `user_sessions` holds: user, SHA-256 `token_hash` (unique), `created_at`, `expires_at`, `revoked_at`, `last_used_at`, user agent (255), IP address (64), `revoked_reason`, `app_lock_state` (default `locked`) and `app_activity_at` (`backend/app/modules/main/models/user_session.py:16`). The IP recorded honours `X-Forwarded-For` only from a configured proxy in `TRUSTED_PROXIES` (`backend/app/modules/organization/services/security.py:88`, `backend/app/middleware/owasp.py:218`).

| `revoked_reason` | Set when | Source |
|---|---|---|
| `rotated` | `/auth/refresh`, or a Teams tab continuing its session | `backend/app/modules/main/routes/auth.py:967`, `backend/app/modules/main/routes/auth.py:798` |
| `logout` | `POST /auth/logout` | `backend/app/modules/main/routes/auth.py:990` |
| `idle` | Refresh after the idle timeout | `backend/app/modules/main/routes/auth.py:954` |
| `limit` | Concurrent session cap | `backend/app/modules/organization/services/security.py:144` |
| `admin` | An administrator signs a session or a user out | `backend/app/modules/organization/routes/security.py:72`, `backend/app/modules/organization/routes/security.py:89` |
| `reuse` | A used refresh token is shown again after the grace period | `backend/app/modules/main/routes/auth.py:317` |
| none (blank) | Deactivation, HR exit, Azure sync deactivation and refresh for an inactive user | `backend/app/modules/hr/services/exit_guard.py:52`, `backend/app/modules/main/routes/auth.py:960` |

`last_used_at` is stamped only when a session is rotated (at refresh or Teams continuation), not on each request. The "last used" time shown for a session is therefore the last token renewal (`backend/app/modules/main/routes/auth.py:798`, `backend/app/modules/main/routes/auth.py:968`).

### 4.5 Rotation and reuse detection

Each refresh token is single use. With no refresh cookie the answer is 401 "Missing refresh token"; an unknown, revoked or expired token answers 401 "Invalid or expired refresh token" (`backend/app/modules/main/routes/auth.py:929`, `backend/app/modules/main/routes/auth.py:951`). When a rotated token comes back within 30 seconds (two tabs racing) it is simply refused with 401 "Invalid or expired refresh token". When it comes back later, someone holds a copy: the live session that descends from it by rotation (found by user, creation time within 120 seconds of the revocation and preferably the same device) is closed with reason `reuse`, an audit row `session_reuse` is written ("An already-used refresh token (session <id>) was presented again; <n> live session(s) descended from it were closed"), and the answer is 401 "Session ended for safety; sign in again. An already-used sign-in token was presented a second time, so the session it led to was closed (your other devices stay signed in). If that was not you, tell the portal admin." The person's other devices stay signed in (`backend/app/modules/main/routes/auth.py:55`, `backend/app/modules/main/routes/auth.py:278`, `backend/app/modules/main/routes/auth.py:281`, `backend/app/modules/main/routes/auth.py:308`, `backend/app/modules/main/routes/auth.py:934`).

## 5. Authenticating an API request

`get_current_user` is the dependency behind every protected route (`backend/app/modules/main/routes/auth.py:382`). It reads the `session_token` cookie first, then an `Authorization: Bearer` header. It does not renew the token; renewal is only `/auth/refresh`.

| Problem | Status and text | Source |
|---|---|---|
| No token | 401 "Missing or invalid token" | `backend/app/modules/main/routes/auth.py:404` |
| Bad signature, wrong purpose or expired | 401 "Invalid or expired token" | `backend/app/modules/main/routes/auth.py:408` |
| A share or upload token, or no numeric `sub` | 401 "This token isn't a sign-in token — sign in again to get one." | `backend/app/modules/main/routes/auth.py:414` |
| User missing or inactive | 401 "User not found or inactive" | `backend/app/modules/main/routes/auth.py:418` |
| No `sid` in production | 401 "This token has no session — sign in again to get a valid one." | `backend/app/modules/main/routes/auth.py:420` |
| Session row missing, of another user or revoked | 401 "Your session was signed out — sign in again." | `backend/app/modules/main/routes/auth.py:430` |
| Session locked by the app password | 423, see section 6 | `backend/app/modules/main/services/app_lock.py:107` |

Because the session row is read on every request, revoking a session (logout, administrator, deactivation, session cap) cuts the access token off at once, and deactivating the user does the same through the active check. A token without `sid` is accepted outside production, for test tooling; it has no app lock (`backend/app/modules/main/routes/auth.py:419`, `backend/app/modules/main/services/app_lock.py:18`).

Before the route runs, the request-protection middleware requires a bearer header or a `session_token` cookie on every `/api/` path except the public ones, and answers 401 "Not authenticated. Missing or invalid token." otherwise (`backend/app/middleware/owasp.py:170`, `backend/app/middleware/owasp.py:493`). The public paths are `/auth/microsoft-login`, `/auth/callback`, `/auth/logout`, `/auth/refresh`, `/auth/teams-token`, `/auth/teams-exchange` and `/auth/me` (`backend/app/middleware/owasp.py:176`).

## 6. App password lock

The company's laptops share one Windows/Microsoft password, so anyone on an open laptop could reach the portal through single sign-on. Each user therefore keeps a short app password of their own, asked after every new sign-in, after idle time and on "Lock now". It is enforced on the server, not only drawn over the page (`backend/app/modules/main/services/app_lock.py:1`).

### 6.1 States

| State | Meaning | Source |
|---|---|---|
| `locked` | Default of every new session. API calls answer 423 | `backend/app/modules/main/models/user_session.py:31`, `backend/app/modules/main/services/app_lock.py:34` |
| `unlocked` | The app password was entered or set | `backend/app/modules/main/services/app_lock.py:241` |
| `reset` | An emailed temporary password was accepted; the session may only set a new password | `backend/app/modules/main/services/app_lock.py:227` |

| From | To | Trigger | Source |
|---|---|---|---|
| any new session | `locked` | Sign-in (a refresh rotation keeps the state and the last activity of the replaced session) | `backend/app/modules/main/routes/auth.py:347` |
| `locked` | `unlocked` | `POST /auth/app-lock/unlock` with the right password | `backend/app/modules/main/services/app_lock.py:241` |
| `locked` | `reset` | Unlock with a valid temporary password | `backend/app/modules/main/services/app_lock.py:227` |
| `reset`, `locked` (no password yet), `unlocked` | `unlocked` | `POST /auth/app-lock/set` succeeds | `backend/app/modules/main/services/app_lock.py:199` |
| `unlocked` | `locked` | `POST /auth/app-lock/lock`, or no activity for `app_lock_idle_minutes` (applied when the state is read) | `backend/app/modules/main/services/app_lock.py:99`, `backend/app/modules/main/services/app_lock.py:246` |

### 6.2 Enforcement

`enforce` runs for every session that has a `sid`. It does nothing when the policy is switched off. It lets through every path that starts with `/api/v1/auth/` (so `/auth/me` and the lock routes work while locked) and `GET /api/v1/notifications/unread-count` (a number only; the Windows app shows "N new notifications — unlock to see them"). Everything else answers 423 with the header `X-App-Lock: <state>` and one of (`backend/app/modules/main/services/app_lock.py:107`, `backend/app/modules/main/services/app_lock.py:41`, `backend/app/modules/main/services/app_lock.py:48`):

- no password set: "Set your app password to continue — it protects your account if someone else uses your laptop."
- state `reset`: "Set a new app password to continue."
- otherwise: "The portal is locked — enter your app password to continue."

While unlocked, a request with `X-User-Active: 1` records activity, at most once every 30 seconds. Background polling is sent without the header and never keeps a session open (`backend/app/modules/main/services/app_lock.py:52`, `backend/app/modules/main/services/app_lock.py:126`).

### 6.3 Password rules, storage and lockout

- Storage: PBKDF2-HMAC-SHA256, 260,000 iterations, a random 16-byte salt, stored as `pbkdf2_sha256$<iterations>$<salt>$<digest>`; verified with a constant-time compare (`backend/app/modules/main/services/app_lock.py:40`, `backend/app/modules/main/services/app_lock.py:65`, `backend/app/modules/main/services/app_lock.py:79`).
- A new password is refused with 422 when: shorter than the minimum, "The app password must be at least <n> characters."; longer than 128, "The app password can be at most 128 characters."; starts or ends with a space, "The app password can't start or end with a space."; one repeated character, "Pick an app password that isn't one character repeated (like 111111)."; one of `123456`, `1234567`, `12345678`, `123456789`, `password`, `qwerty`, `abcdef`, `abc123`, "That app password is too easy to guess — pick another one."; the same as the current one, "The new app password is the same as the current one — pick a different one." (`backend/app/modules/main/services/app_lock.py:165`).
- Lockout: 5 wrong passwords (`MAX_FAILED`) lock unlocking for 15 minutes (`LOCKOUT_MINUTES`), the counter is reset, and an audit row `app_password_lockout` is written. Each wrong try answers 422 "Wrong app password — <n> try|tries left before a 15-minute lock."; the fifth answers 422 "Wrong app password 5 times — locked for 15 minutes. Use 'Forgot app password' to get a temporary password by email." A try during the lock answers 429 "Too many wrong tries — the app password is locked for <n> more minute(s). Use 'Forgot app password' to get a temporary password by email." (`backend/app/modules/main/services/app_lock.py:35`, `backend/app/modules/main/services/app_lock.py:205`, `backend/app/modules/main/services/app_lock.py:231`).
- The lock screen shows "Too many wrong tries — locked until <time>. Use "Forgot app password" to get a temporary password by email." (`frontend/src/components/shared/AppLock.tsx:260`).

### 6.4 Temporary password (forgot or administrator reset)

A temporary password is 10 characters from the alphabet `ABCDEFGHJKMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789`, which leaves out the digits 0 and 1 and the letters I, L and O in both cases (`backend/app/modules/main/services/app_lock.py:54`); it is valid 15 minutes, usable once. It is stored hashed. A user may ask again only after 120 seconds (429 "A temporary password was just sent to <masked address> — check your inbox (and Junk), or ask again in <n> seconds."); an administrator reset is not limited that way. The mail subject is "Your temporary app password — Premnathrail ERP" and it says the password works once and expires in 15 minutes. Errors: 422 "This user has no email address, so a temporary password can't be sent — ask an admin."; 503 "Email isn't set up on the server (SENDER_EMAIL is empty), so a temporary password can't be sent — ask an admin to set it."; 503 "The temporary password email couldn't be sent (<reason>). Try again in a minute, or ask an admin." with nothing kept (`backend/app/modules/main/services/app_lock.py:37`, `backend/app/modules/main/services/app_lock.py:38`, `backend/app/modules/main/services/app_lock.py:251`, `backend/app/modules/main/services/app_lock.py:269`, `backend/app/modules/main/services/app_lock.py:282`).

Entering a valid temporary password (checked before the lockout, so it works even during a lock) clears the failure counter and the lockout, moves the session to `reset` and writes `app_password_temp_used`. Setting a new password then unlocks (`backend/app/modules/main/services/app_lock.py:219`).

An administrator with Organization › Security & Sessions edit can mail a temporary password with `POST /organization/security/users/{user_id}/app-password-reset`; the administrator never sees it (`backend/app/modules/organization/routes/security.py:97`). The administrator's screen asks "Email a temporary app password?" (`frontend/src/app/dashboard/organization/security/page.tsx:144`).

### 6.5 Lock screen texts

Modes and wording of the overlay (`frontend/src/components/shared/AppLock.tsx`):

- First: "Your own short password for this portal. It is asked after every sign-in and when you leave the portal idle, so nobody else can work in your name from your laptop. At least <n> characters. Forgot it later? You can reset it by email." (248)
- Reset: "Temporary password accepted. Set your new app password to continue." (254)
- Unlock: "Enter your app password to continue. Your open pages stay as they were." (255)
- Labels "App password" or "App password or temporary password", "Current app password", "New app password", "Type it again"; buttons "Unlock", "Save app password", "Please wait…", "Cancel" (change mode), links "Forgot app password?" and "Not you? Sign out" (267 to 295).
- Client checks before saving: "Enter your current app password.", "The app password must be at least <n> characters.", "The two passwords don't match — type the same password twice.", "Enter your app password." (177 to 188).
- After Forgot: "A temporary password was emailed to <masked address>. Enter it below — it works once and expires in <n> minutes." (193)
- The overlay checks the lock state on open, on a 423, and when the tab becomes visible. It locks by itself when the person was inactive longer than the idle minutes (timer every 15 seconds) and sends a heartbeat at most once a minute while the person is active. After unlocking a brand-new sign-in whose page loaded nothing, the page reloads (`frontend/src/components/shared/AppLock.tsx:105`, `frontend/src/components/shared/AppLock.tsx:111`, `frontend/src/components/shared/AppLock.tsx:163`).

## 7. Endpoints

Rate bucket: the per-IP bucket the request-protection middleware applies to the path (`backend/app/middleware/owasp.py:313`). Requests that carry a recent portal token of an account in the company domain are not limited and not counted (`backend/app/middleware/owasp.py:288`, `backend/app/middleware/owasp.py:459`, `backend/app/middleware/owasp.py:659`). Limits: `sso` 600 per 60 s, `auth` 5 per 60 s, `write` 40 per 60 s, `device` 600 per 60 s (paths under `/iclock/`, used by the biometric machines), `default` 200 per 60 s (`backend/app/middleware/owasp.py:53`). Over the limit the answer is 429 with `Retry-After` and "Too many requests from your network without a sign-in (limit <n> per <seconds> seconds). Wait <seconds> seconds and try again, or sign in with Microsoft first." (`backend/app/middleware/owasp.py:666`). The Microsoft Teams app package (`teams-app/manifest.json`) is at version 1.8.0 and declares the permission `identity` and the device permissions `media` and `geolocation` (`teams-app/manifest.json:4`, `teams-app/manifest.json:34`, `teams-app/manifest.json:37`). The details of the middleware are in [request-protection-and-headers.md](request-protection-and-headers.md).

| Method and path | Auth required | Rate bucket | Body / query | Result and errors | Source |
|---|---|---|---|---|---|
| GET `/auth/microsoft-login` | none | `sso` | query `next`, `account=pick` | 302 to Microsoft with state cookie; 503 "Microsoft OAuth not configured" | `backend/app/modules/main/routes/auth.py:471` |
| GET `/auth/callback` | none (state cookie) | `default` | query `code`, `state` | 302 to the portal with cookies, or to `/login?error=<code>`; 400 texts in 3.1 | `backend/app/modules/main/routes/auth.py:487` |
| POST `/auth/teams-token` | none | `sso` | JSON `token`, `previous_token` | 200 `{"ok": true, "access_token": ...}` plus cookies; errors in 3.2 | `backend/app/modules/main/routes/auth.py:633` |
| POST `/auth/teams-exchange` | none | `sso` | JSON `code` | 200 `{"ok": true, "access_token": ...}` plus cookies; 400 "Invalid or expired Teams auth code" | `backend/app/modules/main/routes/auth.py:812` |
| GET `/auth/me` | session | `sso` | none | The signed-in user's profile, approval flags, `permissions`, `roles`, `visibility` and `data_scopes` | `backend/app/modules/main/routes/auth.py:861` |
| POST `/auth/refresh` | refresh cookie | `sso` | none | 200 `{"ok": true}` with new cookies; 401 "Missing refresh token" (no cookie); 401 "Invalid or expired refresh token" (unknown, revoked or expired); other 401 texts in 4.5 and 4.2 | `backend/app/modules/main/routes/auth.py:914` |
| POST `/auth/logout` | none | `write` | none | Always 200 `{"message": "Logged out successfully", "status": "ok"}`; also deletes the legacy `ms_access_token` cookie | `backend/app/modules/main/routes/auth.py:976` |
| GET `/auth/app-lock/status` | session | `auth` | none | Status object | `backend/app/modules/main/routes/app_lock.py:40` |
| POST `/auth/app-lock/set` | session | `auth` | `new_password`, `current_password` | Status object; 422 texts in 6.3; 423 "Unlock first with your app password, or use 'Forgot app password'." when locked with a password set and not in reset; 422 "The current app password is wrong." | `backend/app/modules/main/routes/app_lock.py:45`, `backend/app/modules/main/services/app_lock.py:182` |
| POST `/auth/app-lock/unlock` | session | `auth` | `password` | Status object; 409 "You haven't set an app password yet — set one first."; 422 and 429 texts in 6.3 | `backend/app/modules/main/routes/app_lock.py:51` |
| POST `/auth/app-lock/lock` | session | `auth` | none | Status object | `backend/app/modules/main/routes/app_lock.py:57` |
| POST `/auth/app-lock/heartbeat` | session | `auth` | none | Status object; never unlocks | `backend/app/modules/main/routes/app_lock.py:63`, `backend/app/modules/main/services/app_lock.py:133` |
| POST `/auth/app-lock/forgot` | session | `auth` | none | `{"sent_to": <masked>, "valid_minutes": 15}`; errors in 6.4 | `backend/app/modules/main/routes/app_lock.py:69` |

The status object has the keys `enabled`, `idle_minutes`, `min_length`, `has_password`, `state`, `locked_until`, `temp_password_pending` and `email` (masked: the first two characters of the name part, then dots) (`backend/app/modules/main/services/app_lock.py:142`, `backend/app/modules/main/services/app_lock.py:158`). The `set`, `unlock`, `lock`, `heartbeat` and `forgot` routes answer 409 "The app password is for browser sign-ins only — this token has no sign-in session." when the token has no session (`backend/app/modules/main/routes/app_lock.py:33`). `status` then reports `unlocked`.

The session-related administrator routes (`GET /organization/security/sessions`, `POST /organization/security/sessions/{id}/revoke`, `POST /organization/security/users/{id}/revoke-all`, `GET /organization/security/sign-ins`) are described in [security-settings-and-device-apps.md](security-settings-and-device-apps.md).

## 8. CSRF, cookies and Teams

Auth cookies are SameSite `none` when `SECURE_COOKIES` is on, because Teams runs the portal in an iframe. The CSRF middleware therefore rejects POST, PUT, PATCH and DELETE on `/api/` paths that carry a `session_token` or `refresh_token` cookie when the request's `Origin` (or, without it, the origin of `Referer`) is not in `ALLOWED_ORIGINS` and not the API's own host (also read from `X-Forwarded-Host`). The answer is 403 "Request blocked: it came from <origin>, which is not an allowed portal origin. If this is a legitimate portal URL, add it to ALLOWED_ORIGINS on the server." An `Origin: null` header is treated as a source and rejected the same way (`backend/app/middleware/csrf.py:57`, `backend/app/middleware/csrf.py:77`). Requests with no cookie, and requests with neither `Origin` nor `Referer`, pass. `/api/v1/auth/callback` is exempt (`backend/app/middleware/csrf.py:1`, `backend/app/middleware/csrf.py:22`, `backend/app/middleware/csrf.py:41`, `backend/app/middleware/csrf.py:70`, `backend/app/middleware/csrf.py:83`).

The Teams routes are guarded additionally by requiring a JSON content type, which a cross-site form cannot send without a preflight (`backend/app/modules/main/routes/auth.py:153`).

## 9. Who can do what

| Action | Who | Source |
|---|---|---|
| Sign in, refresh, sign out | Anyone with a Microsoft account in the company domain (when `DOMAIN_EMAIL` is set) | `backend/app/modules/main/routes/auth.py:524` |
| Set, change, lock, unlock, forgot (own app password) | The signed-in user, own session only; no permission tick | `backend/app/modules/main/routes/app_lock.py:41` |
| See and change session policy, see live sessions, revoke sessions, mail a temporary app password to another user | Organization › Security & Sessions, view or edit | `backend/app/modules/organization/routes/security.py:18` |
| See a user's own sessions on the user page | Organization › Users › Login history, view (feature) | `backend/app/modules/main/routes/users.py:580` |
| Change the portal admin | Nobody in the portal. Server setting only | `backend/app/modules/main/routes/users.py:768` |

Scopes and the meaning of the permission ticks are in [role-model-and-permissions.md](role-model-and-permissions.md).

## 10. Configuration names

Names only; values are never documented. All are read by `Settings` (`backend/app/core/config.py:30`). The generated list is in [configuration.md](../../03-reference/configuration.md).

| Name | Effect | Source |
|---|---|---|
| `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_CLIENT_SECRET` | Microsoft sign-in and Graph | `backend/app/core/config.py:115` |
| `AZURE_REDIRECT_URI` | OAuth redirect address | `backend/app/core/config.py:118` |
| `AZURE_API_AUDIENCES` | Extra exact audiences for Teams/mobile SSO tokens | `backend/app/core/config.py:123` |
| `AZURE_SSO_CLIENT_IDS` | Extra client apps allowed on `/auth/teams-token` | `backend/app/core/config.py:128` |
| `DOMAIN_EMAIL` | Only this domain may sign in; empty allows all | `backend/app/core/config.py:129` |
| `PORTAL_ADMIN_EMAIL` | The one portal admin | `backend/app/core/config.py:133` |
| `SECURE_COOKIES` | Secure and SameSite behaviour of cookies | `backend/app/core/config.py:138` |
| `SECRET_KEY` | Root of all token keys | `backend/app/core/config.py:141` |
| `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` | Defaults for the two Security settings | `backend/app/core/config.py:148`, `backend/app/core/config.py:156` |
| `FRONTEND_URL`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, `TRUSTED_PROXIES` | Redirect target, CSRF origins, audiences, client IP | `backend/app/core/config.py:36`, `backend/app/core/config.py:39`, `backend/app/core/config.py:42`, `backend/app/core/config.py:48` |
| `SENDER_EMAIL` | Needed to mail a temporary app password | `backend/app/core/config.py:163` |
| `environment` | `production` makes a session-less token invalid and strips localhost audiences | `backend/app/core/config.py:32` |

## 11. Audit and notifications

Sign-in events are rows of the audit trail with entity type `login`, module `organization`, tab `security` (`backend/app/modules/organization/services/security.py:98`). The audit trail itself is in [audit-trail.md](audit-trail.md).

| Action | Written when | Summary | Source |
|---|---|---|---|
| `login` | Successful sign-in (also sets `last_login_at`) | "<name> signed in (web)" or "(teams)". A Teams session continuation writes none | `backend/app/modules/organization/services/security.py:107`, `backend/app/modules/main/routes/auth.py:801` |
| `login_failed` | A refused sign-in | "Blocked sign-in for <name or email> (<channel>): <reason>" | `backend/app/modules/organization/services/security.py:107` |
| `logout` | Logout with a refresh cookie or a bearer token naming a live session | "Signed out" | `backend/app/modules/organization/services/security.py:118` |
| `session_reuse` | Reuse of a rotated refresh token | text in 4.5 | `backend/app/modules/main/routes/auth.py:318` |
| `session_revoked` | Administrator revokes | "<admin> signed out <user> on one device" or "everywhere (<n> session(s))" | `backend/app/modules/organization/routes/security.py:74`, `backend/app/modules/organization/routes/security.py:90` |
| `app_password_set`, `app_password_lockout`, `app_password_temp_sent`, `app_password_temp_used` | App lock events | texts in `services/app_lock.py` | `backend/app/modules/main/services/app_lock.py:201`, `backend/app/modules/main/services/app_lock.py:210`, `backend/app/modules/main/services/app_lock.py:265`, `backend/app/modules/main/services/app_lock.py:228` |

Writing a sign-in or sign-out row is best effort: a failure is rolled back and ignored (`backend/app/modules/organization/services/security.py:114`).

## 12. Rules and limits

- A new browser sign-in always starts locked; a Teams tab that continues its session keeps its lock state (`backend/app/modules/main/routes/auth.py:347`).
- An inactive user cannot refresh: the session is revoked and the answer is 401 "User not found or inactive" (`backend/app/modules/main/routes/auth.py:958`).
- A tenant Global Administrator is not a portal admin (`backend/app/modules/main/routes/auth.py:451`).
- The Graph token for the server's own calls fails with 503 "The server could not reach Microsoft sign-in (login.microsoftonline.com), so SharePoint, mail and Teams are unavailable right now. Check the server's internet/DNS connection and try again in a minute." when the network is down (`backend/app/auth/microsoft.py:92`).
- The Microsoft signing keys list is cached only when the answer is 200 with a non-empty key list (`backend/app/modules/main/routes/auth.py:91`).

## 13. Not built or switched off

- No local password login, no dev login route and no portal-side account lockout for the Microsoft sign-in; those belong to Entra (`backend/app/modules/organization/services/security.py:1`).
- The idle timeout is off by default (`backend/app/modules/organization/services/security.py:37`). The app lock is on by default (`backend/app/modules/organization/services/security.py:41`). Their live state is in Open questions.
- `encrypted_graph_refresh_token` has no reader or writer (`backend/app/modules/main/models/user.py:99`).
- `TokenResponse` exists in the auth schemas and no route returns it (`backend/app/modules/main/schemas/auth.py:4`).

## Code observations

- **Idle timeout is measured from the row's creation.** `is_idle` reads `created_at`, which a rotation renews, and it runs only at refresh and Teams continuation. Any positive idle value below the access-token lifetime therefore signs the person out at the first refresh, and the range allows values from 1 minute (`backend/app/modules/organization/services/security.py:24`, `backend/app/modules/organization/services/security.py:155`).
- **Cookie lifetimes ignore the Security settings.** `session_token` and `refresh_token` use `ACCESS_TOKEN_EXPIRE_MINUTES` and `REFRESH_TOKEN_EXPIRE_DAYS` from the environment, while the token and the session row use the Organization setting. A saved access-token lifetime above the environment value is cut short by the cookie in browsers that rely on the cookie (`backend/app/modules/main/routes/auth.py:191`, `backend/app/modules/main/routes/auth.py:199`, `backend/app/modules/main/routes/auth.py:375`).
- **`set` does not check the lockout.** `unlock` refuses during `app_password_locked_until`; `set_password` never reads it, so wrong current passwords sent to `/auth/app-lock/set` count toward the lock but are not refused during it. The fifth wrong try there answers the plain "The current app password is wrong." (`backend/app/modules/main/services/app_lock.py:182`, `backend/app/modules/main/services/app_lock.py:231`).
- **Exited employees are handled differently.** The browser flow switches an exited user's account off; the Teams flow only refuses (`backend/app/modules/main/routes/auth.py:548`, `backend/app/modules/main/routes/auth.py:783`).
- **The inactive check comes late in the browser flow.** Profile fields, organization links, the Azure admin flag and the portal-admin setting are processed before the `inactive` refusal (`backend/app/modules/main/routes/auth.py:566`, `backend/app/modules/main/routes/auth.py:597`).
- **Teams exchange codes are per process.** They sit in a dictionary in server memory (`backend/app/modules/main/routes/auth.py:59`).
- **Unhandled Graph failure at callback.** A failure of the Graph profile call raises a `RuntimeError`, which the callback does not catch (only `ValueError` is) (`backend/app/auth/microsoft.py:61`, `backend/app/modules/main/routes/auth.py:621`).
- **`callback` needs `code`.** The route declares `code` and `state` as required query values, so a Microsoft error return without `code` is a framework validation error, not one of the login messages (`backend/app/modules/main/routes/auth.py:488`).
- **Revoke reason list is longer than the stored comment.** The model comment lists `deactivated`, which no code writes; sessions revoked by deactivation have no reason, and the user page then labels them "Revoked". `reuse` is also missing from the page's label map (`backend/app/modules/main/models/user_session.py:25`, `backend/app/modules/hr/services/exit_guard.py:61`, `frontend/src/app/dashboard/users/[id]/page.tsx:582`).
- **`/auth/me` stays open while locked.** The whole `/api/v1/auth/` prefix is exempt from the lock, so the profile with effective permission ids is readable while locked (`backend/app/modules/main/services/app_lock.py:43`).
- **Route comment versus behaviour.** The comment of `_require_json` says the Teams routes take no cookie, while the front end sends cookies with them; the CSRF check applies when a cookie is present (`backend/app/modules/main/routes/auth.py:154`, `frontend/src/lib/teamsAuth.ts:69`).

## Open questions

- The live values of the Security settings (idle timeout, session cap, app lock switch and minutes) are rows in the database and cannot be read from the code. The code defaults are in section 4.2.
- Whether `DOMAIN_EMAIL` is set on the live server cannot be read from the code. The request-protection middleware falls back to a built-in company domain when it is empty, while the sign-in routes then allow every domain (`backend/app/middleware/owasp.py:256`, `backend/app/core/config.py:129`).
- Whether the session-reuse rule is acceptable when a rotated token is sent after a lost response (the code limits the closure to the one descended session) is a policy question; the code states the intent at `backend/app/modules/main/routes/auth.py:310`.
