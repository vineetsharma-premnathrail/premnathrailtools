---
doc_id: ERP-INT-001
title: Integration catalogue
category: Integration
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators, security reviewers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Integration catalogue

## 1. Purpose
One table of every external system or client the portal talks to. Each row says direction, protocol, authentication, data exchanged, failure handling, owner and which secrets (by name only) are involved. Details are in the linked documents. No identifiers, addresses or secret values are written here.

Owner column: "IT admin" means the person administering the Microsoft tenant and the deployment platform; "Project Lead" is Vineet Sharma. verify: named owners per system are not recorded in the repository.

## 2. Catalogue
| ID | System or client | Direction | Protocol | Authentication | Data exchanged | Failure handling | Owner | Secrets and settings (names) | Detail |
|---|---|---|---|---|---|---|---|---|---|
| INT-01 | Microsoft Entra ID, interactive sign-in | Out and in | HTTPS, OAuth authorization code | Confidential client (client secret) | Sign-in redirect, authorization code, user profile and manager | Sign-in error shown; no new sessions while down; existing sessions continue | IT admin | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_REDIRECT_URI`, `DOMAIN_EMAIL` | [microsoft-graph.md](microsoft-graph.md) |
| INT-02 | Microsoft Graph, app-only | Out | HTTPS REST, `v1.0` | Client credentials token | Files, mail, Teams alerts, user directory, admin role lookup | Token failure gives HTTP 503 with reason; callers show plain messages | IT admin | same `AZURE_*` | [microsoft-graph.md](microsoft-graph.md) |
| INT-03 | SharePoint (via Graph) | Out | HTTPS REST; browser sends large files directly in chunks | App-only token; browser uses a pre-authenticated upload address | Uploaded and generated files, Word versions, installers | Plain error per case; 413 and 400 for limits; failed delete keeps the record | IT admin, Project Lead | `SHAREPOINT_SITE_ID`, `SHAREPOINT_FOLDER`, `SECRET_KEY` | [sharepoint.md](sharepoint.md) |
| INT-04 | Microsoft Word Online (editing) | Out (user opens it) | Browser, SharePoint link | The user's own Microsoft account; portal grants write on one file | Managed Word documents | If access grant fails the portal says so; PDF download remains | Project Lead | none beyond INT-02 | [sharepoint.md](sharepoint.md) |
| INT-05 | Exchange mail (via Graph) | Out | HTTPS `sendMail` | App-only token | Approval, notification, reminder, vendor RFQ, customer and R&D mails | Logged; some write an audit note; no retry; never rolls back the action | IT admin | `SENDER_EMAIL`, `TEAM_EMAIL`, `PURCHASE_EMAIL`, `RND_EMAIL`, `APP_BASE_URL` | [email.md](email.md) |
| INT-06 | Approval e-mail links | In | HTTPS GET page and POST confirm | Signed token (72 hours), no login | Approve or reject decision with comment | Plain reason when the link no longer works | Project Lead | `SECRET_KEY` | [email.md](email.md) |
| INT-07 | Signed document share link | In | HTTPS GET | Signed token (168 hours default), no login | One shared document's bytes | Invalid or expired token refused | Project Lead | `SECRET_KEY` | [sharepoint.md](sharepoint.md) |
| INT-08 | Microsoft Teams tab | In | HTTPS in an iframe; Teams SDK | Teams SSO token checked by the backend, then portal session | Whole portal inside Teams | Falls back to popup sign-in; plain refusal reason | IT admin | `AZURE_*`, `AZURE_API_AUDIENCES`, `SECURE_COOKIES` | [teams.md](teams.md) |
| INT-09 | Teams activity alerts (via Graph) | Out | HTTPS `sendActivityNotification` | App-only token | Title and short text per user | Logged; bell notification stays; no retry | IT admin | `AZURE_*` | [teams.md](teams.md) |
| INT-10 | Entra user directory sync | Out | HTTPS Graph, nightly job and manual run | App-only token | Enabled users, managers, Global Administrator list | Job failure recorded; two failures in a row alert admins; a failed admin lookup never clears flags | IT admin | `AZURE_*`, `PORTAL_ADMIN_EMAIL` | [microsoft-graph.md](microsoft-graph.md) |
| INT-11 | Android app | In | HTTPS `/api/v1` | Microsoft token exchanged for portal session; app lock; optional fingerprint | All modules' data; app update file | Plain error text; silent renewal; update checks SHA-256 and signer | Project Lead | `AZURE_CLIENT_ID`, `AZURE_API_AUDIENCES`; build settings by name `API_BASE_URL`, `API_SCOPE`, `ANDROID_REDIRECT_URI` | [mobile-app.md](mobile-app.md) |
| INT-12 | Windows app (Electron shell) | In | HTTPS to the portal; installer download | Same as browser | Whole portal; installer file | Offline page with Retry | Project Lead | `PORTAL_URL` (testing only) | [desktop-app.md](desktop-app.md) |
| INT-13 | GST lookup service | Out | HTTPS REST | API key | GSTIN in; legal name, address, status out (fills Vendor and Organization forms) | Form stays editable; verify: exact message shown on failure | Project Lead | `GSTINAPI_KEY`, `GSTINAPI_BASE_URL` | `backend/app/utils/gstin.py` |
| INT-14 | PostgreSQL | Out | TCP, SQL via psycopg | Connection string from the server environment | All business data | HTTP 503 with plain message when unreachable; start-up refuses an empty or wrong database | IT admin | `DATABASE_URL` | [deployment-view.md](../01-architecture/deployment-view.md) |
| INT-15 | Redis rate store (optional) | Out | Redis protocol | URL | Rate-limit counters | Falls back to memory; the client package is not in `requirements.txt` so memory is what runs | IT admin | `REDIS_URL` | [performance-and-scalability.md](../01-architecture/performance-and-scalability.md) |
| INT-16 | Reverse proxy and platform (Dokploy, Traefik) | In | HTTPS to container port 3000 | TLS at proxy; backend trusts forwarded headers only from `TRUSTED_PROXIES` | All web traffic | verify: restart and health policy | IT admin | `TRUSTED_PROXIES`, `ALLOWED_HOSTS`, `ALLOWED_ORIGINS` | [deployment-view.md](../01-architecture/deployment-view.md) |

## 3. Not integrated
Tally and ADP are referred to in business notes (Tally PO number entered by hand, payroll outside the portal) but the code has no connection to them. No calendar, Planner, Copilot, Teams bot, SMS or e-mail receiving. Redis is optional only.

## 4. Review rules
1. Add a row when any new external call, client, token or link type appears.
2. Check secrets are named only, never valued.
3. Review quarterly with the Entra consent list and the secret expiry dates.

## Open points
- verify: named owners per system, secret expiry dates and rotation owner.
- verify: Entra consented permissions (see microsoft-graph.md).
- verify: whether any other third-party service is called (search was for Graph, GST and Redis).

## Related documents
- [README](README.md), [Microsoft Graph](microsoft-graph.md), [SharePoint](sharepoint.md), [Teams](teams.md), [Email](email.md), [Mobile app](mobile-app.md), [Desktop app](desktop-app.md)
- [Architecture](../01-architecture/architecture.md), [Security](../04-security/security.md)
