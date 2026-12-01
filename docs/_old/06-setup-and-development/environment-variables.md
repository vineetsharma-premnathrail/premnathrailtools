---
doc_id: ERP-CFG-002
title: Environment variables
category: Configuration
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, deployment administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Environment variables

## 1. Purpose
Every environment variable the portal reads, with its meaning and when it matters. **Names and meaning only. Values are never written in documents, in git or in chat.** Values for production live in the host's environment (Dokploy); values for a developer machine live in `backend/.env` and `frontend/.env.local`, both outside git.

The generated list with types and public defaults is [Configuration reference](../12-reference/configuration.md). That list is produced from `Settings` in `backend/app/core/config.py`. This document adds the variables that the generator does not see and explains each one.

## 2. Rules
1. Never commit a `.env` file. Only `*.example` files with empty values may be committed.
2. Pass secrets to commands through environment variables, never typed inline in a command (inline commands are saved in local allow-lists).
3. A variable marked Secret must never appear in logs, errors, documents or screenshots.
4. Names are case-insensitive for the backend settings class (`DATABASE_URL` sets `database_url`).
5. A placeholder or weak `SECRET_KEY` stops the backend at start when `ENVIRONMENT=production` or when the frontend URL or an allowed origin is not local.

## 3. Backend settings (read by `Settings`)
Required in production are marked **Prod: must set**.

### 3.1 Core
| Variable | Meaning | Secret | Prod |
|---|---|---|---|
| `ENVIRONMENT` | `development` (default) or `production`. In production the `/docs`, `/redoc` and `/openapi.json` pages are off and the placeholder-key check is strict | No | Must set to `production` |
| `DATABASE_URL` | PostgreSQL connection for the application, Alembic and the start check. A plain `postgresql://` or `postgres://` prefix is rewritten to the installed driver | Yes | Must set |
| `SECRET_KEY` | Signs session tokens and signed record links. 32 or more characters, unique per environment | Yes | Must set |
| `APP_NAME` | Display name (default "Premnathrail Portal") | No | Optional |
| `FRONTEND_URL` | Public address of the portal; used in links and to derive accepted token audiences | No | Must set |
| `APP_BASE_URL` | Public base address used in e-mail links (approval mails, R&D requirement mails, shared document links) | No | Must set |
| `ALLOWED_ORIGINS` | Comma list of browser origins allowed by CORS | No | Must set |
| `ALLOWED_HOSTS` | Comma list of host names the backend accepts | No | Must set |
| `TRUSTED_PROXIES` | Comma list of reverse proxy addresses allowed to set the forwarded-client header. Empty means no header is trusted (fails safe) | No | Set to the proxy in front of the container |
| `TRUSTED_LOCAL_DEV` | `true` exempts local requests from rate limits and bans. Local `.env` only. **Never set in production** | No | Must stay unset |
| `SECURE_COOKIES` | `true` when served over HTTPS; needed because Teams runs the portal in a frame, which needs cross-site cookies | No | Must set `true` |
| `DEFAULT_DATA_SCOPE` | Data scope for a module when a user's roles set none (default `assigned`: own, assigned, approvable) | No | Keep default |

### 3.2 Sign-in and sessions
| Variable | Meaning | Secret | Prod |
|---|---|---|---|
| `AZURE_TENANT_ID` | Microsoft tenant of the company | No | Must set |
| `AZURE_CLIENT_ID` | Microsoft app registration id; also builds the accepted token audiences for Teams and the mobile app | No | Must set |
| `AZURE_CLIENT_SECRET` | Secret of the app registration; also used for Graph mail and SharePoint | Yes | Must set |
| `AZURE_REDIRECT_URI` | Return address after Microsoft sign-in; must match the app registration | No | Must set |
| `AZURE_API_AUDIENCES` | Extra exact token audiences (comma list), only for an application id URI on another host | No | Optional |
| `DOMAIN_EMAIL` | Company mail domain. Sign-in and sync accept only this domain when set. verify: when empty the request-protection middleware falls back to the built-in company domain, while auth routes allow all domains | No | Should set |
| `PORTAL_ADMIN_EMAIL` | The one portal administrator (owner decision 2026-11-12). Applied at start and at that person's sign-in; empty leaves the admin as it is | No | Must set |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Lifetime of the short access token (default 15) | No | Keep default |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Sliding session length (default 30). Only someone away longer than this is signed out | No | Keep default |

The generated configuration list shows the last two as secret because their names contain "TOKEN". They are numbers, not secrets (see Open points).

### 3.3 Files, mail and lookups
| Variable | Meaning | Secret | Prod |
|---|---|---|---|
| `SHAREPOINT_SITE_ID` | SharePoint site where attachments and managed documents are stored | No | Must set |
| `SHAREPOINT_FOLDER` | Root folder name inside the site (default "ERP-media") | No | Optional |
| `SENDER_EMAIL` | Mailbox the application sends mail from (Graph, application permission) | No | Must set |
| `TEAM_EMAIL` | Internal service team inbox that gets the new Service Request mail | No | Set if used |
| `PURCHASE_EMAIL` | Purchase department inbox for material requests raised from a Service Request | No | Set if used |
| `RND_EMAIL` | R&D inbox for the requirement mail from CRM. If it is empty or mail fails, the user sees an error that names this setting | No | Must set |
| `GSTINAPI_KEY` | Key for the GSTIN lookup that fills vendor and organization forms | Yes | Set if lookup is used |
| `GSTINAPI_BASE_URL` | Address of the GSTIN lookup service (public default in code) | No | Optional |

## 4. Other backend variables (read outside `Settings`)
| Variable | Meaning | Read in |
|---|---|---|
| `ALLOW_EMPTY_DB` | Set to `1` for exactly one deploy on a first install, so the start check does not stop on an empty database. Remove it afterwards | `app/cli/check_db.py` |
| `REDIS_URL` | When set, rate limiting is shared through Redis; when empty or unreachable, an in-memory store is used (one process only) | `app/middleware/rate_store.py` |
| `PGPASSWORD` | Passed by the demo-data helper to the PostgreSQL client | `backend/scripts/seed_demo.py` |

## 5. Frontend
| Variable | Meaning | When read |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | API base address in the browser. The production image sets `/api/v1` (same origin); local default is the local backend on port 8000 | Build time (baked into the client) |
| `NEXT_TELEMETRY_DISABLED` | Switches off Next.js telemetry in the image build | Build time |
| `PORT`, `HOSTNAME` | Port and bind address of the frontend server inside the image (3000, all interfaces) | Run time |
| `UI_BASE_URL`, `UI_BROWSER_CHANNEL`, `UI_WORKERS`, `UI_ROUTES`, `UI_SHOTS` | Control the Playwright layout checks (target address, browser, parallel workers, route list, screenshots) | Test run only |

## 6. Backup scripts (`infra/backup`)
The example settings file lists these names; values come from the server. Names: `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` (secret), `SHAREPOINT_SITE_ID`, `SHAREPOINT_DRIVE_ID`, `SHAREPOINT_BACKUP_FOLDER`, `DB_CONTAINER`, `DB_NAME`, `DB_USER`, `MIN_TABLES`, `ENCRYPTION_KEY_FILE`, `BACKUP_DIR`, `LOCAL_KEEP_DAYS`, `KEEP_DAILY`, `KEEP_WEEKLY`, `KEEP_MONTHLY`, `ALERT_WEBHOOK_URL`. Meaning and schedule: [Backup and restore](../07-deployment/backup-restore.md). Treat the encryption key file and the alert address as secret.

## 7. Where each set is stored
| Environment | Where | Who may change |
|---|---|---|
| Developer machine | `backend/.env`, `frontend/.env.local` (not in git) | The developer |
| Production | Environment of the container in Dokploy | Deployment administrator, with the owner's approval |
| Tests | Fixed in `conftest.py` and by `monkeypatch` | Test authors |

## 8. Adding a variable
1. Add it to `Settings` with a safe default (empty or off, never a real value).
2. Document it here with meaning, secret flag and production need.
3. If production needs it, add it to the host environment before the deploy that uses it.
4. If a missing value must stop the start, say so in a clear error message (reason and fix), as the `SECRET_KEY` check does.

## Open points
- verify: the generator marks `ACCESS_TOKEN_EXPIRE_MINUTES` and `REFRESH_TOKEN_EXPIRE_DAYS` as secret (name match on "TOKEN"). The generator is outside this folder; ask the owner to fix its rule.
- verify: `DOMAIN_EMAIL` empty behaviour differs between the middleware and the auth routes.
- verify: production values of `TRUSTED_PROXIES`, `ALLOWED_HOSTS`, `ALLOWED_ORIGINS` are set (cannot be checked from the repository).
- verify: that the Microsoft app registration values are the same ones used for sign-in, Graph mail and SharePoint (one app registration serves all in the settings class; the backup scripts have their own copy of the names).
- verify: whether `REDIS_URL` is set in production (without it, rate limits are per process).

## Related documents
- [Configuration](configuration.md) · [Configuration reference (generated)](../12-reference/configuration.md) · [Setup](setup.md)
- [Server configuration](../07-deployment/server-configuration.md) · [Authentication and sessions](../04-security/authentication-and-sessions.md) · [SharePoint](../05-integration/sharepoint.md) · [E-mail](../05-integration/email.md)
