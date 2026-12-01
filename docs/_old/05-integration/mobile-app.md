---
doc_id: ERP-INT-006
title: Android mobile app
category: Integration
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators, portal admins
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Android mobile app

## 1. Purpose
The Android app is a native Flutter client of the same backend as the web portal. By owner decision on 2026-10-30 it is Android only, distributed as a private app file (no iPhone version, no Play Store), and the whole ERP is meant to be available natively with the portal's design at phone width, in English. Code is in `mobile/` (Flutter, Dart SDK ^3.13.7, app version 1.0.0+1 in `pubspec.yaml`); the backend side is `backend/app/modules/organization/` (routes and service `mobile_app`), the web page is `frontend/src/app/dashboard/app/page.tsx`.

`mobile/README.md` is the default Flutter text; this document is the real description.

## 2. How it fits
```mermaid
flowchart LR
  PH[Android app] -->|MSAL sign-in| EN[Microsoft Entra ID]
  PH -->|/api/v1 with session token| BE[Portal backend]
  BE --> DB[(PostgreSQL)]
  BE -->|app files| SP[SharePoint]
  PH -->|update download, short-lived link| SP
  AD[Portal admin] -->|Organization, Mobile App, publish| BE
```
*Figure 1. Mobile app context.*

| Item | Fact |
|---|---|
| Platform | Android; package name `com.premnathrail.premnath_erp`; permission `INTERNET` only in the manifest |
| API | Same `/api/v1` routes and the same permissions, data scope and approvals as the web portal |
| Libraries | `dio` (HTTP), `msal_auth` (Microsoft sign-in), `flutter_secure_storage`, `local_auth` (fingerprint), `package_info_plus`, `crypto`, `open_filex`, `file_picker`, `image_picker`, `url_launcher`, `path_provider`, `intl` |
| Build settings | Passed at build time from an `env` file (copy of `env/dev.example.json`): `API_BASE_URL`, `PORTAL_URL`, `AZURE_CLIENT_ID`, `API_SCOPE`, `ANDROID_REDIRECT_URI`. Nothing environment-specific is in source. If one of the last three is missing the app reports the setting name |
| Modules in the app | Folders under `mobile/lib/modules`: CRM, ERP (service), P2P, Store, Production, Quality, Maintenance, Design, Electrical, Hydraulic, Projects, HR, Finance, Organization, Home (my tasks). verify: screen-by-screen parity with the web portal |

## 3. Authentication
1. The user presses Login. MSAL signs in with the Microsoft account on the phone, asking for the portal's API scope (`access_as_user`).
2. The app posts that Microsoft token to `POST /api/v1/auth/teams-token`, the same endpoint Teams uses. The backend checks audience, issuer, tenant, signature, company domain, active user and HR exit, then returns the portal session token (see [teams.md](teams.md) for the checks).
3. The app keeps the session token in the Android secure storage (Keystore-backed) and sends it on API calls. On HTTP 401 it renews silently through MSAL and a new `teams-token` call, sharing one renewal between parallel calls.
4. Later app starts sign in silently with the account kept on the phone. With no network the app keeps the person logged in using the last saved profile and shows "could not reach the server" with Retry. Only a real end of the login (Microsoft asks to sign in again, or the server answers 400, 401 or 403) logs the person out.
5. Logout calls `/auth/logout`, signs out of MSAL, forgets the fingerprint password and clears local data.

**App password lock.** The server-side app lock applies: a new sign-in starts locked, it locks after idle time and on "Lock now", and a locked session gets HTTP 423 on data calls. The app shows a lock screen. Fingerprint unlock is optional: after a manual unlock the app password can be stored in secure storage and is released only after a fingerprint check, then sent to the normal unlock endpoint, which still verifies it, counts wrong tries and audits. If the password was changed in the portal the stored one fails once and is forgotten.

## 4. Behaviour shared with the web portal
| Rule | In the app |
|---|---|
| Signed record references | Sends `X-Record-Refs: 1`; links and screens use references, not raw ids |
| No double save | Adds an `Idempotency-Key` to saves (not to `/auth/` calls); keeps the key after a network failure so a retry replays the first save |
| Friendly errors | Messages are plain words, never exception names or raw JSON (owner decision 2026-11-12); a cancelled action is not shown as an error. A not-found record says it may have been deleted or moved; a stale save says someone else changed the record |
| Time-outs | Connect 15 s, receive 30 s |
| Roles | Menu and buttons follow the permissions returned by `/auth/me` |

## 5. Update mechanism
```mermaid
flowchart TD
  A[Portal admin uploads APK: Organization, Mobile App] --> B[Backend checks file, hash SHA-256, stores in SharePoint, writes release row]
  B --> C[App checks /mobile-app/latest after login and every 6 hours]
  C --> D{Newer version code?}
  D -- No --> E[Up to date]
  D -- Yes --> F[Download through a short-lived link]
  F --> G[Check SHA-256 and the Android package signer]
  G --> H{Required or too old?}
  H -- No --> I[Install when the app goes to background or at next start]
  H -- Yes --> J[Block use until updated, install now]
```
*Figure 2. Publish and update.*

**Publishing (portal admin only, deny by default):**
- `POST /api/v1/mobile-app/releases` with the `.apk`, version name, version code, notes, "required" flag and "oldest version still allowed".
- Checks: file ends in `.apk`, not empty, starts with the ZIP signature, at most 250 MB (the request is refused from its size header before it is read, limit 260 MB); version name up to 50 characters of letters, digits, `. - _ +`; version code a whole number and higher than the highest published (message names the next number); "oldest version still allowed" between 1 and the new version code.
- The server computes the SHA-256 and stores the file in SharePoint under `<SHAREPOINT_FOLDER>/Mobile App/Android/<version code>`; each publish, change and delete is audited.
- `PATCH` changes notes, flags or withdraws a version; `DELETE` removes the file from SharePoint first and keeps the record if SharePoint refuses.
- A withdrawn version is downloadable by portal admins only.

**On the phone (`mobile/lib/update/app_updater.dart`):**
- Checks `GET /mobile-app/latest` after login and every 6 hours.
- Downloads quietly, verifies the SHA-256 and, through a native check (`MainActivity.kt`, channel `premnath/updater`), the package name, version code and signing certificate against the installed app. A file that fails is never installed, is not retried in that session and does not block the app. The user sees: "This update could not be verified, so it was not installed. Do not uninstall the app - tell your admin."
- Installs through Android's package installer. Automatic installs run when the app goes to the background or at the next start, never while the person is working. "Update now" installs at once.
- An update is forced (the app cannot be used) when the release is marked required or the installed version code is below "oldest version still allowed".
- If Android has not allowed this app to install apps, the screen explains it and opens the setting.

**Download for first install:** signed-in users open the portal page `/dashboard/app`, or the app file downloads from `GET /mobile-app/releases/{id}/download`. A user may start 6 downloads per 10 minutes; beyond that the message is "The download service is busy - try again in a minute."

## 6. Limits and known gaps
| Limit | Detail |
|---|---|
| Android only | No iPhone app by owner decision |
| Private distribution | Install from the portal page or a managed device channel; Play Store is not used |
| Installer permission | Each phone must allow "install unknown apps" for the app once |
| Offline | Reading saved profile only; data screens need the network |
| File size | App file up to 250 MB |
| Language | English only |
| Teams-style sign-in | The app relies on the Teams sign-in endpoint and on the Entra registration allowing the Android redirect |
| Uploads from phone | Photos and files go through the normal upload rules; verify: whether the direct large-file path is used on the phone |
| Version in repository | `pubspec.yaml` says 1.0.0+1; the server's latest published version is data, not code |

## 7. Secrets and configuration
No secret is stored in the repository. The Entra client id, API scope and redirect address are passed as build settings and are not written here. Server variables used: `SHAREPOINT_SITE_ID`, `SHAREPOINT_FOLDER`, `AZURE_CLIENT_ID`, `AZURE_API_AUDIENCES`. The APK signing key is held by the build owner (verify: who and where).

## Open points
- verify: parity of screens with the web portal and which web-only pages remain (`PORTAL_URL` is used for them).
- verify: the Android redirect registration in Entra and the signing key custody.
- verify: whether managed-device distribution (Intune) is in use or only the portal page.
- verify: minimum Android version (`minSdk` comes from the Flutter default).
- `mobile/README.md` is the Flutter template; replace it with a link to this document (outside the documentation scope).

## Related documents
- [Teams](teams.md) (shared sign-in endpoint), [Microsoft Graph](microsoft-graph.md), [SharePoint](sharepoint.md), [Integration catalogue](integration-catalogue.md)
- [Desktop app](desktop-app.md)
- [Security](../04-security/security.md)
