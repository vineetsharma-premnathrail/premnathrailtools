---
doc_id: ERP-INT-004
title: Microsoft Teams integration
category: Integration
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Microsoft Teams integration

## 1. Purpose
The portal runs inside Microsoft Teams as a personal app (a tab called "Home") and sends activity-feed alerts to users in Teams. The Teams sign-in is the portal sign-in: a person already signed in to Teams is signed in to the portal without a second prompt (owner decision 2026-10-27, "never re-login"). Code: `frontend/src/lib/teamsAuth.ts`, `frontend/src/app/login/page.tsx`, `frontend/src/app/auth/teams-success/page.tsx`, `backend/app/modules/main/routes/auth.py`, `backend/app/utils/notifications.py`, `teams-app/`.

Not implemented: Teams bot, message extension, adaptive cards, meeting app.

## 2. Parts
| Part | Where | Role |
|---|---|---|
| Teams app package | `teams-app/manifest.json`, `color.png`, `outline.png`, `HOW_TO_PACKAGE.md` | Registers the app and its tab |
| Teams SDK in the page | `@microsoft/teams-js` ^2.54.0, loaded on demand | Detects Teams, asks Teams for a sign-in token |
| Teams sign-in client | `lib/teamsAuth.ts` | Silent sign-in, popup sign-in, token renewal |
| Sign-in endpoints | `POST /api/v1/auth/teams-token`, `POST /api/v1/auth/teams-exchange` | Validate the token and open a portal session |
| Framing rule | `frontend/next.config.ts` | `Content-Security-Policy: frame-ancestors` lists Teams domains; no `X-Frame-Options` header |
| Session cookies | `auth.py` `_set_auth_cookies` | `SameSite=None; Secure; HttpOnly` when `SECURE_COOKIES=true` |
| Activity alerts | `utils/notifications.py` | Graph `sendActivityNotification` per user |

## 3. Manifest facts
| Item | Value read from `manifest.json` |
|---|---|
| Manifest schema | 1.17 |
| App version | 1.7.0 (must increase on every re-upload) |
| Tab | one personal static tab, entity `home`, name "Home" |
| Tab address | the portal dashboard with `?inTeams=1` (the flag keeps Teams mode for the tab session) |
| Scope | personal |
| Single sign-on block | `webApplicationInfo` pointing at the portal's Entra application and its Application ID URI |

The application ID, Entra client ID and domain are in the manifest and are not repeated here. The Teams catalog app id is also written as a constant (`TEAMS_APP_ID`) in `utils/notifications.py`, and it must equal the manifest `id`, or Graph rejects alerts.

## 4. Sign-in
### 4.1 Silent sign-in (normal path)
```mermaid
sequenceDiagram
  participant T as Teams tab (portal page)
  participant S as Teams client
  participant B as Portal backend
  participant E as Entra ID keys
  T->>S: app.initialize then authentication.getAuthToken()
  S-->>T: Teams SSO token
  T->>B: POST /auth/teams-token (token, previous portal token)
  B->>E: fetch signing keys (cached)
  B->>B: check audience, issuer, tenant, signature, domain, user active
  B-->>T: access token in body, cookies set
  T->>B: API calls with Bearer header
```
*Figure 1. Silent Teams sign-in.*

Checks in `teams_token_login`, in order: token present; Entra configured; audience equals one of the exact allowed audiences (built from the client id, the Application ID URI and every host in `FRONTEND_URL`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, plus `AZURE_API_AUDIENCES`); issuer is Microsoft; tenant equals `AZURE_TENANT_ID`; RS256 signature against the tenant keys; company e-mail domain when `DOMAIN_EMAIL` is set; user exists (created on first sign-in) or is updated; not exited in HR; account active. Then a best-effort On-Behalf-Of exchange for Graph.

Behaviour to know:
- Inside the Teams frame the browser often drops third-party cookies. The tab therefore keeps the 15-minute portal access token and sends it as a **Bearer header**; when it expires the tab asks Teams for a new token silently. The refresh token stays cookie-only.
- The tab sends its old token as `previous_token`; the server then continues (rotates) the same session instead of opening a new one and does not log a new sign-in.
- The client retries once after 1.5 s if Teams is not ready. It waits up to 12 s for the Teams SDK when everything says "Teams", and 1.5 s otherwise.
- There is no replay (`jti`) check on the Teams token. The earlier version of this document said there was; it was removed by owner decision on 2026-10-27 so people are not asked to sign in again.
- Errors are shown as: "Teams sign-in was refused: <reason from the server>." Server reasons include "Token not issued for this application. If the portal moved to a new address, add its App ID URI to AZURE_API_AUDIENCES on the server.", "Token not issued by the expected Azure AD tenant", "Account not authorized for this portal", "Account deactivated".

### 4.2 Popup sign-in (fallback)
Used only when silent sign-in needs the person: first-time consent or multi-factor prompt.
1. `teams.authentication.authenticate()` opens a Microsoft sign-in popup at `/api/v1/auth/microsoft-login?next=/auth/teams-success`.
2. After Microsoft sign-in, `/auth/teams-success` hands a one-time code to the Teams main frame (`notifySuccess`). The popup cannot set the session itself because its cookies are isolated.
3. The main frame posts the code to `/auth/teams-exchange`, which returns the access token and sets the cookies. The code is single use and short lived and is held in the backend's memory.

Pending sign-in states and one-time codes live in memory (`_oauth_states` capped at 500, `_teams_exchange_codes`). They work with the current single backend process; several processes would need a shared store.

## 5. Teams activity alerts
| Item | Fact |
|---|---|
| API | `POST /users/{azure user id}/teamwork/sendActivityNotification` (Graph, app-only token) |
| Recipient | Users with an `azure_id` (set at Microsoft or Teams sign-in) |
| Content | Activity type `notificationAlert`, title, preview text cut to 150 characters |
| Link | A Teams deep link to the app's `home` tab that opens the portal dashboard |
| Execution | On a pool of 8 background threads so the request that caused the alert is not delayed |
| Failure | Logged with Graph's reply; the bell notification and the business change stay. No retry |
| Required consent | `TeamsActivity.Send` application permission; the recipient must have the Teams app installed. Graph's reply tells the two apart |
| Channel choice | Per event and per role in Organization > Role editor > Notifications, with a personal override. By owner decision 2026-11-03, approval, reminder and assignment alerts go to bell and Teams, results go to the bell |
| Not sent | Record created, updated or deleted notices are never sent by themselves |

The deep link target is the dashboard, not the specific record (verify: per-record deep links are not built).

## 6. Packaging and release
1. Edit `teams-app/manifest.json` only if the domain, the app id or the Entra registration changes (see `teams-app/HOW_TO_PACKAGE.md`).
2. Increase `version` for every upload; the same version is not treated as an update.
3. Zip `manifest.json`, `color.png` (192 x 192) and `outline.png` (32 x 32) at the zip root.
4. Teams Admin Center > Teams apps > Manage apps > Upload new app, approve it. Users find it under Apps > Built for your org.

`HOW_TO_PACKAGE.md` still says the manifest version is 1.0.0 and quotes real identifiers. The manifest is at 1.7.0. The doc is outside this folder; see Open points.

## 7. Configuration and troubleshooting
Names: `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_API_AUDIENCES`, `FRONTEND_URL`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, `SECURE_COOKIES`, `DOMAIN_EMAIL`. In Entra: Application ID URI must match the manifest `webApplicationInfo.resource`; the exposed scope is `access_as_user` with the Teams desktop, web and mobile clients pre-authorized.

| Symptom | Likely cause | Fix |
|---|---|---|
| Every user sees the popup | Silent sign-in fails: Application ID URI mismatch or clients not pre-authorized | Align the URI with the manifest; pre-authorize Teams clients |
| "Token not issued for this application" | Portal moved to a new address | Add the new Application ID URI to `AZURE_API_AUDIENCES` |
| Blank frame | `frame-ancestors` missing the Teams domain | Check `next.config.ts` and the proxy does not add another policy |
| Signed in but logged out after a minute | Cookies dropped and the Bearer renewal failed | Check Teams token renewal, browser console, `SECURE_COOKIES=true` |
| No Teams alerts | Missing `TeamsActivity.Send` consent, app not installed for the user, `TEAMS_APP_ID` differs from the manifest id, or no `azure_id` | See Graph's reply in the server log |

## Open points
- verify: `backend/app/tests/test_teams_sso.py` still asserts replay behaviour or not. The file has uncommitted edits at the time of writing, so it was not changed or relied on.
- verify: the alert deep link is built from a constant portal address in `utils/notifications.py` (`PORTAL_URL`) and not from `FRONTEND_URL`. If the address changes the constant must change too.
- verify: that the `permissions` list in the manifest matches what the tab needs.
- `teams-app/HOW_TO_PACKAGE.md` is outdated (version, identifiers in plain text). It is outside the documentation scope; owner to decide whether to move its content here and remove the identifiers.

## Related documents
- [Microsoft Graph](microsoft-graph.md), [Mobile app](mobile-app.md), [Integration catalogue](integration-catalogue.md)
- [ADR 0002 Microsoft SSO](../11-decisions/0002-microsoft-sso.md)
- [Notification events](../12-reference/notification-events.md), [Security](../04-security/security.md)
