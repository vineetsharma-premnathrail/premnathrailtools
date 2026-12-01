---
doc_id: ERP-DEP-005
title: Server configuration
category: Deployment
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: DevOps, Project Lead
last_verified: 2026-11-25
review_cycle: Monthly
---

# Server configuration

## 1. Purpose
Which settings the production server needs, grouped by purpose, with what each one does. The full list of names, types and public defaults is generated from the code: [Configuration reference](../12-reference/configuration.md). Developer notes: [Environment variables](../06-setup-and-development/environment-variables.md). This document gives names only; values are set in the host (Dokploy) environment and are never written to files, documents or chat.

## 2. How settings reach the application
```mermaid
flowchart LR
  H[Host environment: Dokploy application settings] --> C[Container environment]
  C --> S[backend/app/core/config.py Settings]
  S --> B[Backend routes, middleware, jobs]
  C --> E[Entrypoint tools: check_db, set_admin]
```
Caption: settings flow. For a developer machine a `backend/.env` file is read instead; it is git-ignored and excluded from the image.

## 3. Settings by purpose
| Purpose | Names | What they do |
|---|---|---|
| Identity of the deployment | `ENVIRONMENT` (`production` in production), `APP_NAME` | `production` turns on the strict start checks below |
| Database | `DATABASE_URL` | PostgreSQL connection (secret). A plain `postgresql://` form is accepted and rewritten for the driver |
| Signing and sessions | `SECRET_KEY` (secret), `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `SECURE_COOKIES` | Token signing and lifetime; `SECURE_COOKIES` must be true behind HTTPS (also needed for Teams) |
| Network trust | `FRONTEND_URL`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, `TRUSTED_PROXIES`, `APP_BASE_URL` | Allowed browser origins and host names; which proxy addresses may supply the client address (used by rate limiting); base address for links in emails and notifications |
| Microsoft sign-in | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` (secret), `AZURE_TENANT_ID`, `AZURE_REDIRECT_URI`, `AZURE_API_AUDIENCES`, `DOMAIN_EMAIL` | Single sign-on and Teams sign-in; `DOMAIN_EMAIL` limits sign-in to the company mail domain; the redirect address must be the one registered in the Microsoft application |
| Files and documents | `SHAREPOINT_SITE_ID`, `SHAREPOINT_FOLDER` | SharePoint site and media folder used through Microsoft Graph |
| Mail | `SENDER_EMAIL`, `TEAM_EMAIL`, `PURCHASE_EMAIL`, `RND_EMAIL` | Sender and department recipient addresses |
| Data scope | `DEFAULT_DATA_SCOPE` (default `assigned`) | What a user sees when no scope is set |
| Portal administrator | `PORTAL_ADMIN_EMAIL` | The one administrator; applied at every start and at that person's sign-in; see [Deployment guide](deployment.md) section 7 |
| First install only | `ALLOW_EMPTY_DB` (value `1`) | Lets one deploy start on an empty database; remove afterwards. Not part of the settings class |
| External lookup | `GSTINAPI_KEY` (secret), `GSTINAPI_BASE_URL` | GST number lookup |
| Local development only | `TRUSTED_LOCAL_DEV` | Never set in production |
| Frontend build | `NEXT_PUBLIC_API_URL` | Build-time; default `/api/v1` |

Backup-job settings (`DB_CONTAINER`, `DB_NAME`, retention and the alert address) belong to the backup job's own file on the server, not to the application: see [Backup and restore](backup-restore.md).

## 4. Start checks the application enforces
| Check | Rule | Result |
|---|---|---|
| Secret strength | In production, or when the frontend address or allowed origins are not local: `SECRET_KEY` must be set, not the placeholder, at least 32 characters | Application refuses to start with a message naming the fix |
| Database presence | Production only: portal schema and at least one user must exist (unless `ALLOW_EMPTY_DB=1`) | Container stops with `[db-check] STOPPED` |
| Migrations | `alembic upgrade head` must succeed | Container stops |

## 5. Network and proxy
HTTPS is terminated by a reverse proxy in front of the container; it forwards to container port 3000. Set `TRUSTED_PROXIES` to the proxy's real address so client addresses used by security controls are correct, and `ALLOWED_HOSTS` and `ALLOWED_ORIGINS` to the public application address only. Do not leave local development origins in production. The proxy product and its address are not recorded in the repository (verify).

## 6. Microsoft side
The redirect address registered in the Microsoft application must match `AZURE_REDIRECT_URI` exactly. The Teams app package must point at the production address; a change of permissions or address needs a new package uploaded to Teams (see `05-integration`). The Microsoft client secret expires: record its expiry date and renew it before then. The backup job uses the same application registration and keeps its own copy of the values, so renewal must be done in both places.

## 7. Change control
Change a setting only through the host panel, by the Project Lead or a person the Project Lead names. After a change, redeploy or restart as the setting requires, then run the post-deploy checks in [Release process](release-process.md) section 6. Record the date and reason of each production settings change in the release record (never the value of a secret).

## 8. Checklist before a production deploy that changes settings
- [ ] New variable exists in the host with its value.
- [ ] `ENVIRONMENT` is `production`; `SECRET_KEY` is strong.
- [ ] `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, `FRONTEND_URL`, `APP_BASE_URL` show the public address.
- [ ] `TRUSTED_PROXIES` matches the proxy.
- [ ] `SECURE_COOKIES` true.
- [ ] Azure values and redirect address correct; client secret not about to expire.
- [ ] `ALLOW_EMPTY_DB` not set.
- [ ] A recent backup exists.

## Open points
- verify: proxy product, trusted proxy value, and where the secret expiry date is tracked.
- verify: access lists to the host panel and the server (who can change settings).
- verify: whether `ACCESS_TOKEN_EXPIRE_MINUTES` and `REFRESH_TOKEN_EXPIRE_DAYS` production values match the 30-day sliding session the owner decided on 2026-10-27 (values are secret in the reference and were not read).

## Related documents
[Deployment guide](deployment.md) · [Docker](docker.md) · [Release process](release-process.md) · [Backup and restore](backup-restore.md) · [Configuration reference](../12-reference/configuration.md) · [Environment variables](../06-setup-and-development/environment-variables.md)
