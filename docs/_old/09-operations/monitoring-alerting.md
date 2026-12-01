---
doc_id: ERP-MNT-004
title: Monitoring and alerting
category: Maintenance
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Technical owner, administrators, on-call developer
last_verified: 2026-11-26
review_cycle: Monthly
---

# Monitoring and alerting

## 1. Purpose and status legend
This document records what the portal already reports about its own health, where to read it, and what is still missing. Every row says whether it is:

| Label | Meaning |
|---|---|
| **Implemented** | In the code and verified on 2026-11-25 |
| **Configured** | In the repository but needs a check that it runs where it should |
| **Planned** | Proposed, not built; needs the owner's yes |
| **TBD** | A decision is still open |

Version 2.0 replaces the 2026-08-31 text, which said that no monitoring existed. The System Monitor, error references and job history have since been built.

## 2. Signals that exist today

| Signal | Where it lives | Status | Notes |
|---|---|---|---|
| Liveness | `GET /health` in `main.py` returns `status`, `app`, `version`, `environment` | Implemented | Public. Does not query the database. |
| Start-up data check | `python -m app.cli.check_db`, run by `docker-entrypoint.sh` before migrations | Configured | Stops a production start on an empty or wrong database. verify: live in the deployed image. |
| Request log lines for errors | `middleware/owasp.py`: `[A09] <status> \| ip= method= path= duration=ms rid=` | Implemented | Only for status 400 and above (CRITICAL for 500 and above, WARNING for 4xx). Successful requests are not logged by the application (the server's own access log covers them). |
| Slow request warning | same file, `[A09] Slow request`, threshold 5000 ms | Implemented | 5 seconds is high; ordinary slowness of 1 to 5 seconds is invisible. |
| Request id header | `X-Request-ID` (first 8 characters of a UUID) added at the end of the security middleware | Implemented | Present on responses that pass the whole middleware chain. Not present on early rejections (401 for a missing token, 429, banned address). Not stored in the database and not linked to the error reference. |
| Security log lines | tags `[A01]` to `[A10]`, `[BULK-DELETE]` | Implemented | See section 4. |
| Server error reference | `middleware/error_handler.py` creates a UUID; `basis_log.record_error` stores a row in `system_error_logs` (method, path, redacted query string, exception type and message, stack trace, user, address, browser) | Implemented | The user sees the reference in the message and the JSON field `error_id`. |
| Denied-access trace | table `permission_denials`, one row per user, permission and path within 10 minutes (repeat counter), at most 120 new rows per minute | Implemented | Fed by every 403. |
| System Monitor screen | **Organization > System Monitor** (tabs **Background jobs**, **System errors**, **Denied access**); API under `/organization/monitor` (`/jobs`, `/jobs/{id}/runs`, `/jobs/{id}/run`, `/errors`, `/errors/summary`, `/errors/{ref}`) | Implemented | View needs `organization:monitor:view`, re-running a job needs `organization:monitor:edit`. |
| Background job history | `core/jobs.py` wraps every scheduler job and writes a `job_runs` row: status (`success`, `failed`, `skipped`, `running`), start, duration, rows, summary, error | Implemented | ERROR log records written on the job's thread also mark the run failed, because most jobs catch their own exceptions. |
| Repeated job failure alert | Two failed runs in a row create the bell notification "Background job failing" for every active admin | Implemented | Bell only; no Teams or e-mail. |
| Missed-run catch-up | At start, a job that was due in the last hour and has no run since is run once, one minute after start | Implemented | Covers a deploy that spans a job's run time. |
| Overlap guard | A database advisory lock per job (PostgreSQL) plus an in-process set; a second start is recorded as `skipped` | Implemented | |
| Business audit trail | `core/audit.py`, `audit_registry.py`, table `audit_log`; screen under Organization | Implemented | A model is tracked only if it is registered in `audit_registry.py`. |
| Sign-in events | Security & Sessions screen, written by the sign-in routes (success and refusal with reason and channel) | Implemented | |
| Log and monitor retention | job `basis_log_prune`, daily 01:15 IST, removes denied-access rows, system errors and job runs older than 90 days | Implemented | The audit log is not pruned by this job. |
| Backup failure alert | `infra/backup/backup.sh` posts a Teams alert and keeps the local file on failure | Configured | Install status on the production server is not confirmed. See [Backup and restore](../07-deployment/backup-restore.md). |
| Continuous integration | `.github/workflows/ci.yml`: Python 3.12 lint for undefined names, app import, single Alembic head, tests, migrations on a fresh PostgreSQL, TypeScript, UI rules, production build | Configured | The file was untracked on 2026-11-25. Checks only report until deployment is started by the workflow. |

Not present (verified): a structured (JSON) log formatter, a Prometheus or error-tracking service, a readiness endpoint that checks the database, centralised log storage, an uptime service, host CPU, memory and disk alerts, and any logging configuration in `backend/app` (no `basicConfig` or `dictConfig`). Because the root logger is not configured, ordinary `info` lines are probably not visible in the container log while warnings and errors are (verify).

## 3. How the pieces fit

```mermaid
flowchart LR
  U[User request] --> M[Security middleware]
  M -->|4xx or 5xx or slow| L[Container log with rid]
  M --> R[Route]
  R -->|403| D[permission_denials]
  R -->|unexpected error| E[system_error_logs plus error reference to user]
  S[Scheduler job] --> J[job_runs]
  J -->|2 failures in a row| B[Bell to admins]
  P[basis_log_prune 01:15] -.-> D & E & J
  SM[System Monitor screen] --> D & E & J
```
*Figure 1. Where each signal is recorded. Text equivalent: the table in section 2.*

## 4. Reading the log lines
Format: `[TAG] message | key=value key=value rid=xxxxxxxx`. Prefer `rid=` as the search key. The container log is read in the deployment panel (Logs) or by the owner with the container tools; `rid` appears only on error and slow lines.

| Tag | Meaning | Example reason |
|---|---|---|
| `[A01]` | Access control: unauthenticated API call, record-id guessing pause, path scanning | A caller without a token; 25 different records refused for one account |
| `[A03]` | Injection or traversal pattern in URL, header or body | A search text that looks like a database command (see [Troubleshooting](troubleshooting-and-known-issues.md), "Bad request" row) |
| `[A04]` | Method not allowed, body too large | Unsupported verb, JSON body over 512 KB |
| `[A07]` | Rate limit hit, banned address request, address banned | More than the allowed requests per minute |
| `[A08]` | Missing or disallowed Content-Type | A client sending a file as an unusual type |
| `[A09]` | Request result 400 and above, slow request | `[A09] 500 ...`, `[A09] Slow request ...` |
| `[A10]` | Private or loopback address inside a URL parameter or header | A parameter holding a local address |
| `[BULK-DELETE]` | Delete of a whole collection or an id list blocked | Delete call with `ids=` in the query |

Company-domain accounts (`DOMAIN_EMAIL`) are exempt from address bans and per-address limits because the whole office shares one public address; sign-in routes are never banned.

Do not log tokens, passwords, authorization headers or request bodies. The stored query string of a server error masks parameters named like `token`, `code`, `password`, `secret`, `key` or `sig`.

## 5. What to watch (thresholds are proposals)

| Area | Signal | Where to read it | Proposed threshold | Status |
|---|---|---|---|---|
| Availability | Front page 200, `/health` ok | Probes in the [Operations runbook](runbook.md) | Two failures in a row (two minutes) is SEV2 | Planned (no uptime service) |
| Real readiness | Bearer probe returns 401 | same | 401 alive, 502 swap, 404 old code | Implemented as a manual probe |
| 5xx rate | Count of `[A09] 5xx` lines; System errors tab | Log; System Monitor | More than 5 different references in an hour, or one reference repeating | Implemented, no alert |
| Slow endpoints | `[A09] Slow request` | Log | Add a 1.5 second tier; review the top 10 weekly | Planned |
| Sign-in trouble | 401 on auth paths, `[A07]` lines, Security & Sessions refusals | Log; screen | A burst from one address is an attack; many users at once is a sign-in setup problem | Implemented, no alert |
| Approval backlog | Oldest pending approval step; job `approval_escalations` runs every hour at minute 5 | Approvals screen; System Monitor | More than 20 pending, or oldest older than 5 days: tell the department head | Planned |
| Background jobs | A failed or missing run for any scheduled job today | System Monitor | A failed reminder job is fixed the same day | Implemented, bell on 2 failures |
| Database | Size, connections, long queries | Database session by the owner | Growth over 20 percent a month; any query over 30 seconds | TBD |
| Backups | Newest encrypted dump on SharePoint younger than 24 hours; restore test monthly | [Backup and restore](../07-deployment/backup-restore.md) | Older than 24 hours is SEV3 | Installed 2026-11-26 (owner note) |
| Disk and memory | Free disk on the server, container memory | Deployment panel | Under 20 percent free disk | TBD |
| Security | New admin, Partner flag change, role change, enumeration pauses | Audit log; `[A01]` lines | An unannounced admin or Partner change is SEV2 | Implemented, no alert |

## 6. Weekly health check (15 minutes)
- [ ] Probes return 200, `ok`, 401; note the response time.
- [ ] Deployment panel: the last deploy succeeded and matches the newest commit on `main`; CPU and memory not pinned; disk above 20 percent free.
- [ ] System Monitor > System errors: group by path (period 7 days); open the top three references; any user-caused error landing as 500 is fixed by extending `core/db_errors.py`.
- [ ] System Monitor > Background jobs: every job ran daily, none failed; re-run safe jobs after a fix.
- [ ] System Monitor > Denied access: unusual repeat counts or one user hitting many permissions.
- [ ] Log: count lines tagged `[A07]`, `[A01]` enumeration and `[A03]`; note repeating external addresses.
- [ ] Database (owner): size trend; earliest `users.created_at` and the user count unchanged; `alembic_version` equals `alembic heads`.
- [ ] Backups: newest file younger than 24 hours; one restore test this month.
- [ ] Audit log: new admins, Partner flag, role changes.
- [ ] Three lines in the weekly note: good, watch, action with owner.

Read-only queries the owner can run (table and column names verified in `modules/main/models/grc.py`):
```text
errors per path, last 7 days   : system_error_logs (path, occurred_at)
job outcomes, last 7 days      : job_runs (job_id, status, started_at)
database size                  : the database size function of PostgreSQL
data swap detector             : users (created_at), alembic_version
```

## 7. Alerts and routing
No automated alert goes to a person today, except: the bell notification on a second consecutive job failure, the Teams alert from a failed backup script, and the CI workflow results on GitHub. Everything else needs someone to look.

Proposals that fit one server (owner decision needed):
1. Use the deployment panel's own CPU and memory graphs and its deploy and backup notifications (zero cost; verify channels in the panel).
2. Run an uptime checker as one more application on the server, with checks for `/`, `/health`, the Bearer probe and certificate expiry, alerting to Teams or e-mail.
3. Add `/health/ready` that runs a trivial query and compares the Alembic revision; keep `/health` as liveness.
4. Add a "Health" card to System Monitor (5xx per day, failed jobs, oldest pending approval, earliest user date) that reads existing tables.
5. Return the `rid` in the 500 body next to `error_id` and store it in `system_error_logs`, so the two ids can be matched.
Alert hygiene: one channel, at most one message per incident per hour, plus an all-clear.

Escalation: technical owner first (Vineet Sharma), then the project owner, then the project sponsor for major decisions. On-call rota and alert thresholds: TBD.

## 8. Keeping this document current
Update it when a signal or threshold changes, when a job is added (add it to `JOB_INFO` in `core/jobs.py` so it has a label and the monitor knows whether it is safe to re-run), or after an incident shows a missing signal. The job list itself is generated: [Scheduled jobs](../12-reference/scheduled-jobs.md).

## Open points
- verify: root logging level in production (whether `info` lines reach the container log).
- verify: `DOMAIN_EMAIL`, `TRUSTED_PROXIES` and `REDIS_URL` values in production affect which limits apply (read the server environment, not recorded here).
- verify: the Teams alert address for a failed backup is set and reaches the right channel.
- Gap: six scheduled jobs have no entry in `JOB_INFO` (`hr_lifecycle_apply`, `gauge_calibration_reminders`, `erp_sla_reminders`, `accounts_bank_guarantee_reminders`, `erp_contract_scheduler`, `accounts_collection_reminders`). They run and are recorded, but show their id as label and cannot be re-run from the screen. The generated [Scheduled jobs](../12-reference/scheduled-jobs.md) lists only the 16 labelled ones.
- Gap: the 2026-10 monitoring guidance in the project skills says the request id is not returned to users; the code does return `X-Request-ID` on completed responses.
- TBD (owner): alert thresholds, uptime service, on-call rota.

## Related documents
- [Operations runbook](runbook.md) · [Incident runbook](incident-runbook.md) · [Maintenance procedures](maintenance-procedures.md) · [Troubleshooting and known issues](troubleshooting-and-known-issues.md) · [Error and exception handling](error-and-exception-handling.md)
- [Scheduled jobs](../12-reference/scheduled-jobs.md) · [Security](../04-security/security.md) · [Platform overview](../02-modules/platform/overview.md)
