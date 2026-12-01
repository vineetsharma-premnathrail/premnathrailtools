---
doc_id: ERP-MNT-002
title: Operations runbook
category: Maintenance
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Technical owner, on-call developer, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Operations runbook

## 1. Purpose
This runbook is the day-to-day reference for running Premnathrail Portal: how it is started, how to check that it is healthy, the routine tasks an operator does, and the limits built into the application. It describes the system as it is in the code on 2026-11-25. Incident handling is in [Incident runbook](incident-runbook.md), signals and alerts in [Monitoring and alerting](monitoring-alerting.md), recurring work in [Maintenance procedures](maintenance-procedures.md), symptom tables in [Troubleshooting and known issues](troubleshooting-and-known-issues.md).

Version 2.0 replaces the 2026-08-29 runbook. Removed because they no longer match the code: the ERP permission list (`project_view`, `sr_create` and similar; access now comes from roles and the permission matrix), the manual test-user script, the `drop_all` database reset, and the `start-servers.bat` instructions (no such file in the repository).

## 2. How the system runs

| Part | What it is | Notes |
|---|---|---|
| Frontend | Next.js 16 standalone server, port 3000 | The only public port in production. Proxies `/api` to the backend. |
| Backend | FastAPI under uvicorn, port 8000 | In production it listens on the loopback address only. API paths start with `/api/v1`. Interactive API pages (`/docs`, `/redoc`, `/openapi.json`) are switched off when `ENVIRONMENT` is `production`. |
| Database | PostgreSQL | Reached through `DATABASE_URL`; a plain `postgresql://` value is rewritten to the `psycopg` driver by the configuration. |
| Scheduler | APScheduler inside the backend process, time zone Asia/Kolkata (IST) | Jobs are listed in [Scheduled jobs](../12-reference/scheduled-jobs.md). One worker is assumed (see Open points). |
| Files | SharePoint, through the application's own Microsoft Graph identity | `SHAREPOINT_SITE_ID`, `SHAREPOINT_FOLDER`. Browsers never get a raw SharePoint address. |
| Sign-in | Microsoft Entra ID single sign-on, also inside Microsoft Teams | No password login. See [Security](../04-security/security.md). |
| Hosting | One Docker image (backend and frontend together) deployed by Dokploy; every push to `main` redeploys production (by owner decision, recorded in the project rules) | The image build installs TeX Live and takes several minutes. During the container swap the API briefly answers 502. |

### 2.1 Container start sequence
`docker-entrypoint.sh` runs these steps in order and stops the container if any of the first three fails.

1. **Database check** (`python -m app.cli.check_db`). In production it refuses to start when the database has no `alembic_version` table or has no users. This guard exists because production came up on an empty database on 2026-10-05 and 2026-10-19. A genuine first install sets `ALLOW_EMPTY_DB` to `1` for one deploy and then removes it. Outside production the check only prints a warning.
2. **Migrations** (`alembic upgrade head`) under `set -e`. A failed migration or import stops the deploy before the API starts.
3. **Admin setting** (`python -m app.cli.set_admin`). Sets the one portal admin from `PORTAL_ADMIN_EMAIL`. A failure is logged and does not stop the start.
4. **Backend** starts in the background. If it exits, the container stops, so a crash loop is visible instead of serving a frontend with no API.
5. **Frontend** starts as the main process.

```mermaid
flowchart TD
  A[Container starts] --> B{check_db: portal data present?}
  B -- no, production --> X[Container stops with db-check STOPPED message]
  B -- yes or allowed --> C[alembic upgrade head]
  C -- fails --> Y[Container stops: migration or import error in log]
  C -- ok --> D[set_admin from PORTAL_ADMIN_EMAIL]
  D --> E[uvicorn backend on port 8000]
  E --> F[Next.js frontend on port 3000]
  E -- backend exits later --> Z[Container stops]
```
*Figure 1. Container start sequence. The numbered list above is the text equivalent.*

`docker-entrypoint.sh` showed as modified in the working tree on 2026-11-25. verify: the database check step is committed and live in the deployed image.

## 3. Starting the system on a developer machine
The two development servers (ports 3000 and 8000) belong to the person who works on the machine. Check the ports first so no second copy is started, and never stop a server someone else started.

```text
Terminal 1 (backend):  cd backend, activate the virtual environment, then
                       uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
Terminal 2 (frontend): cd frontend, then  npm run dev
```
(Source: `start.md`.) After pulling code that adds a file under `backend/alembic/versions/`, run `alembic upgrade head` in `backend` before starting. Use `alembic heads` to confirm there is exactly one head.

## 4. Health checks
Replace `<production-host>` with the production address from the server configuration; it is not recorded in documents.

| Probe | Command | Healthy answer | What it tells you |
|---|---|---|---|
| Front page | `curl -s -o /dev/null -w "%{http_code} %{time_total}s" https://<production-host>/` | 200 | The frontend is serving. |
| Liveness | `curl -s https://<production-host>/health` | JSON with `status` `ok`, `app`, `version`, `environment` | The API process is up. It does **not** touch the database, so it can say `ok` while the database is gone. |
| New code live | `curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer probe" https://<production-host>/api/v1/auth/me` | 401 | 401 means the route exists and the API answers. 404 means old code. 502 means the container is swapping or crashed. |
| Data present | Run by the technical owner in a database session: the smallest `created_at` and the row count of `users`, and the content of `alembic_version` | Same earliest date as last week; the revision equals `alembic heads` | A new earliest date means production came up on an empty or different database. |

A request to an `/api/` path without a Bearer header or session cookie is answered 401 by the security middleware itself, so it proves nothing about the route.

## 5. Routine tasks

### 5.1 Find a user's error by its reference
1. Ask the user for the error reference shown with the message (a screenshot is enough). It is a full UUID.
2. Open **Organization > System Monitor** and choose the **System errors** tab. The tab needs the `organization:monitor:view` permission.
3. Type the reference into the search box ("Error reference, message or exception...") and click **Search**; the filter menu changes the period (Last 24 hours, 7 days, 30 days, 90 days). Click the row to open **Error `<reference>`**, which shows the request and the stack trace.
4. Fix the cause, then tell the user the real reason and what to do. A user-caused problem (text too long, duplicate, missing field) must not end as a 500: extend `core/db_errors.py` instead.

### 5.2 See why a person was refused
Open **Organization > System Monitor > Denied access**. Every refused request (403) is listed once per user, permission and path, with a repeat count, kept for 90 days. Use it with the user's role in **Organization > Role & Permissions**.

### 5.3 Check or re-run a background job
1. Open **Organization > System Monitor > Background jobs**. Each row shows the schedule, the last run, the failures in the last 7 days.
2. Open a job to see its run history (status, duration, rows, error).
3. To re-run, you need `organization:monitor:edit`. The portal offers **Run now** only for jobs marked safe to repeat; others show "Scheduled only". A second run is skipped while one is in progress (status `skipped`).
4. Two failures in a row send a bell notification "Background job failing" to every active admin.

### 5.4 Confirm migrations
In `backend`: `alembic current` (what the database has) against `alembic heads` (what the code expects). They must match. Local databases lag after pulling other people's migrations; upgrade only as far as your own revision when other people's work is uncommitted.

### 5.5 Verify a deploy
1. Wait for the deployment panel to show the build finished (several minutes).
2. Run the probes in section 4 (200, `ok`, 401).
3. Open the page or flow that changed and confirm the symptom is gone. A green `/health` alone is not proof.

### 5.6 Unblock a person
| Message the person sees | Meaning | Action |
|---|---|---|
| "Requests from your network are paused for up to 10 minutes..." (429) | The network address was banned after 10 blocked requests. Company-domain accounts and sign-in routes are exempt. | Sign in again with Microsoft, or wait 10 minutes. Check the security log lines tagged `[A07]` if it repeats. |
| "Your access is paused for 10 minutes: this account opened 25 different records..." (429) | Record-guessing guard on one account. | Wait 10 minutes; check the role in Role & Permissions; stop using old or edited links. |
| "The portal is locked - enter your app password to continue." (423) | App password lock after idle time. | Enter the app password, or use "Forgot app password". |
| "Set your app password to continue..." (423) | No app password set yet. | Set one on the lock screen. |

## 6. Limits built into the application

| Limit | Value | Source |
|---|---|---|
| Sign-in routes except Microsoft/Teams (`auth` bucket) | 5 per minute per address | `RATE_CONFIG` in `middleware/owasp.py` |
| Microsoft / Teams sign-in and refresh (`sso`) | 600 per minute per address | same |
| DELETE / POST, PATCH, PUT / other requests | 10 / 40 / 200 per minute per address | same |
| Ban after repeated blocked requests | 10 violations, 10 minutes | `BAN_THRESHOLD`, `BAN_DURATION_SECONDS` |
| Record-guessing pause per account | 25 different records refused (403 or 404) in 5 minutes, paused 10 minutes | `OBJECT_*` constants |
| JSON body | 512 KB | `MAX_JSON_BYTES` |
| Upload through the API | 2 GB per file (SharePoint helper); middleware cap 10 GB for multipart | `utils/sharepoint.py`, `middleware/owasp.py` |
| Direct (large file) upload | 100 GB per file | `DIRECT_UPLOAD_MAX_BYTES` |
| Slow request warning | 5 seconds | `SLOW_REQUEST_MS` |
| Idempotency key | Replays a saved reply for 24 hours; a first try still "in progress" after 5 minutes counts as dead | `middleware/idempotency.py` |
| Log and monitor retention | 90 days of job runs, system errors and denied-access rows | job `basis_log_prune`, daily 01:15 IST |
| Access token / refresh token | 15 minutes / 30 days | `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` |

The rate store is in memory unless `REDIS_URL` is set; with in-memory storage the limits are per process and are lost on restart.

## 7. Restart and recovery
- **Production:** restart or redeploy from the deployment panel. Do not restart backend and frontend separately. The infrastructure belongs to the owner: operators prepare exact commands, the owner runs them.
- **Rolling back:** see [Incident runbook](incident-runbook.md) section 6. Rolling back the code does not roll back the database.
- **Restore a backup:** only with the owner's explicit approval, always into a new database first. See [Backup and restore](../07-deployment/backup-restore.md) and [Disaster recovery](disaster-recovery.md).
- **Developer machine:** restart your own terminal tabs. If changes do not show, look for a second process on 3000 or 8000 before anything else.

## 8. What not to do
- Do not reset a database with `drop_all`; build a fresh local database through `alembic upgrade head`.
- Do not edit a migration that has already run anywhere; add a new one with `down_revision` set to the single current head.
- Do not restore a dump over production.
- Do not put database addresses, passwords, tokens or hosts into documents, commit messages or saved command lists.
- Do not push to `main` without the owner's yes: a push is a production deploy.

## 9. Ownership and escalation
| Area | Owner |
|---|---|
| Application, database migrations, security configuration | Vineet Sharma (Project Lead / technical owner) |
| Production infrastructure (deployment panel, server, database service) | Project owner; commands are prepared by the technical owner |
| Major recovery decisions | Project sponsor named in the Project Charter |
| On-call rota and response-time targets | Not defined (TBD) |

## Open points
- verify: production runs a single uvicorn worker. The entrypoint starts one; sign-in state, the scheduler and the in-memory rate store assume it.
- verify: whether `REDIS_URL` is set in production.
- verify: `docker-entrypoint.sh` change (database check) is committed and deployed.
- verify: the deployment panel keeps a "redeploy previous deployment" action (used in the rollback section).
- verify: `.github/workflows/ci.yml` was untracked on 2026-11-25; its checks only report until the owner switches deployment to be started by the workflow (see [CI/CD](../07-deployment/ci-cd.md)).

## Related documents
- [Incident runbook](incident-runbook.md) · [Monitoring and alerting](monitoring-alerting.md) · [Maintenance procedures](maintenance-procedures.md) · [Troubleshooting and known issues](troubleshooting-and-known-issues.md) · [Error and exception handling](error-and-exception-handling.md)
- [Disaster recovery](disaster-recovery.md) · [Backup and restore](../07-deployment/backup-restore.md) · [Deployment](../07-deployment/deployment.md) · [Configuration reference](../12-reference/configuration.md)
