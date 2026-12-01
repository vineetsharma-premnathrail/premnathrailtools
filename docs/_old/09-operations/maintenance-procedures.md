---
doc_id: ERP-MNT-001
title: Maintenance procedures
category: Maintenance
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Technical owner, developers, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Maintenance procedures

## 1. Purpose
Routine and periodic work that keeps the portal healthy: migrations, dependency updates, the pre-push gates, scheduled-job upkeep, data retention, backups, the Teams package, the in-app What's New and guided tours, and the weekly documentation cycle. Incident work is in [Incident runbook](incident-runbook.md). Version 2.0 replaces the 2026-08-31 text; the old claims "no CI/CD" and "backups are manual only" are no longer true (sections 7 and 8).

## 2. Maintenance calendar

| When | Task | Section |
|---|---|---|
| Every push | Pre-push gates | 3 |
| Daily (look, 2 minutes) | System Monitor: jobs ran, no new error references | [Monitoring](monitoring-alerting.md) section 6 |
| Weekly (Friday) | Documentation refresh, change log, known-issues review | 11 |
| Weekly | Health check, backup age check | [Monitoring](monitoring-alerting.md) section 6 |
| Monthly | Dependency audit, restore test, runbook review, one job-history review | 6, 8, 11 |
| Quarterly | Security and disaster-recovery review, access review, performance review | 11 |
| On change | Teams package version, new scheduled job registration, settings help text | 6, 5, 9 |

## 3. Before every push to `main`
A push is a production deploy, so these gates are the maintenance that matters most. The owner gives the explicit yes in chat.

1. `alembic heads` prints exactly one head. A forked head keeps production down, because the container stops when `alembic upgrade head` fails.
2. `ruff check --select F821 --target-version py312 app alembic` finds nothing. Local Python is 3.14 and production is 3.12; lazy annotations hide missing imports locally.
3. Every annotated type that a file uses is imported; the app imports cleanly.
4. After deleting or renaming a model, `alembic/env.py` and `main.py` imports are fixed.
5. The narrow tests for the touched files pass. The continuous-integration workflow runs the full suite and the frontend checks (`npx tsc --noEmit`, `npm run test:ui`, `npm run build`) on every push; see [CI/CD](../07-deployment/ci-cd.md).
6. If a CRM screen changed, the CRM tour configs in `frontend/src/lib/tour/configs/crm*.ts` are updated (rule recorded by the owner).
7. A user-visible change has a What's New entry in `frontend/src/lib/changelog.ts` (section 9).
8. `git diff --cached` is scanned for passwords, database addresses, tokens, keys and addresses; files are staged by explicit path only, never by `add -A`.
9. Files that other sessions left uncommitted are not touched or staged.

## 4. Database migrations
Rules: one migration per change, a linear chain, never edit a migration that has run anywhere, exactly one head. Policy detail: [Migrations](../03-database/migrations.md).

1. After pulling code with new files in `backend/alembic/versions/`, run `alembic upgrade head` in `backend` before starting the local backend.
2. Check status with `alembic current` and `alembic heads`; they must agree.
3. A model column added without a migration breaks queries with "column does not exist". Create the migration, then check every route, schema and raw query that reads or writes the column.
4. When several people work in parallel, upgrade a shared development database only to your own revision; later revisions may belong to other people's unfinished work. A forked head is fixed by re-chaining your own migration (set its `down_revision` to the other head), never by dropping tables.
5. In production the container applies migrations at every start. Take a fresh backup before a risky schema change (section 8). Rolling back code does not roll back the schema.

## 5. Scheduled jobs
All jobs run inside the backend process in IST; the generated list is [Scheduled jobs](../12-reference/scheduled-jobs.md).

Adding a job:
1. Register the schedule in `main.py` startup.
2. Add an entry to `JOB_INFO` in `core/jobs.py` with a label and `idempotent` set to true only if a second run on the same day creates no duplicates. Without an entry the monitor shows the raw id and offers no re-run (six jobs are in this state today, see [Monitoring](monitoring-alerting.md) open points).
3. Write the job so that it returns a count or a dictionary of counts (shown as rows and summary) and logs real errors at ERROR level (marks the run failed).
4. Reminder jobs de-duplicate per recipient and day; keep that property.
5. Update the weekly reference refresh and, if users get new messages, the notification event list.

Operating rules: a deploy or restart across a run time is covered by a catch-up run within one hour; a run in progress blocks a second one (`skipped`); the catch-up and re-run are safe only for idempotent jobs; the PM work-order generator (`maintenance_pm_scheduler`) is not idempotent and is never re-run by hand.

## 6. Dependencies and packages
### Backend
- Packages are listed in `backend/requirements.txt`. Update the specific package you need, install, run the tests, and review the diff of the file. Do not regenerate the whole file from an environment dump.
- `numpy` and other compiled packages need prebuilt wheels for Python 3.12 (production); confirm installation in a clean 3.12 environment before raising a version.
- Run a dependency audit monthly (`pip-audit -r requirements.txt`). It is not part of the CI workflow today.
### Frontend
- `frontend/package.json` and the lock file. Check with `npm outdated`; verify with `npm run lint`, `npx tsc --noEmit`, `npm run test:ui` (must stay at zero errors) and `npm run build`. Run `npm audit` monthly.
### Microsoft Teams package
- The Teams manifest (`teams-app/manifest.json`, version 1.7.0 on 2026-11-25) has its own version. Raise it for every package change, validate, rebuild, and deploy the new package. Installed copies update only when the package version is higher.
### Python and Node versions
- Production images use Python 3.12 and Node 22 (CI uses the same).

## 7. Release and deployment upkeep
- Deployment is automatic on a push to `main` through Dokploy (owner decision). The CI workflow can be made the gate by switching the autodeploy off and adding three repository secrets; do both together or each push deploys twice. Steps are in the header of `.github/workflows/ci.yml` and in [CI/CD](../07-deployment/ci-cd.md). verify: whether the owner has done this.
- The build installs TeX Live for R&D reports and takes several minutes.
- Required environment values are listed by name in [Configuration reference](../12-reference/configuration.md). A weak or placeholder `SECRET_KEY` stops the backend from starting when `ENVIRONMENT` is `production` or when the frontend address is not local.
- After a deploy run the probes in the [Operations runbook](runbook.md) section 4.

## 8. Backups and restore tests
- An automated daily backup exists in `infra/backup/` (02:00 IST on the server: dump, validation, encryption, upload to SharePoint with Daily 30, Weekly 12, Monthly 12 retention, Teams alert on failure). Install status on the production server is **not confirmed**; until the checks in [Backup and restore](../07-deployment/backup-restore.md) pass, treat production as having no proven backup.
- Before a risky migration or data change take a manual snapshot and name it `pre_<change>_<YYYYMMDD>_<HHMMSS>`.
- Monthly: restore the newest backup into a **new** scratch database, compare table counts and the Alembic revision, record the result. Restore never overwrites the live database name. Never restore onto production without the owner's approval.
- A backup that was never restored is an open risk.

## 9. Content upkeep: What's New, tours, help text
- **What's New** (`frontend/src/lib/changelog.ts`): newest entry first, `date`, `title`, `items`; one entry per release day and module; two to five plain lines; the unread badge follows the first entry's date. The newest entry on 2026-11-25 is dated 2026-11-17, so several recent user-visible changes (see [Change log](changelog.md)) have no entry yet.
- **Guided tours** (`frontend/src/lib/tour/configs/` and `modules/`): after UI changes check that every `data-tour` target still exists. For CRM changes update the CRM tours before pushing.
- **Settings help text:** every new switch states what it changes, its default and who is affected.
- No SAP names, transaction codes or "info record" in any user-visible text; real error messages with the reason and the fix.

## 10. Data retention and clean-up

| Data | Kept | Clean-up |
|---|---|---|
| Job runs, system errors, denied-access rows | 90 days | Job `basis_log_prune` daily 01:15 IST |
| Idempotency keys | 24 hours (replayable); failed saves are deleted at once | Purged by the idempotency middleware on a counter |
| Audit log | No limit in code | No clean-up job (retention decision open) |
| Notifications, sessions | No limit found in code | verify |
| Application logs | Container log of the hosting platform | Rotation is done by the platform; the application has no file log handler |

## 11. Periodic reviews
- **Weekly documentation cycle (Friday):** `python docs/_tools/refresh.py` regenerates the reference, drafts the weekly change in `docs/releases/weekly/`, rebuilds the index and runs the checks; the accepted items are moved into [Change log](changelog.md). Procedure: [Weekly documentation update](weekly-documentation-update.md).
- **Monthly:** dependency audits, restore test, runbook walk-through, review of [Known issues](troubleshooting-and-known-issues.md).
- **Quarterly:** access review (Organization access governance reminders run daily; reviewers confirm), security and disaster-recovery review, performance review.
- Record significant maintenance in the Git history and, if it changed operations, in the change log. A short record template: date, who, type, component, reason, migration, backup taken, tests run, result, follow-up.

## 12. Local development housekeeping
- Two servers (3000 and 8000) belong to the developer; check ports before starting, never run duplicates. Stale or duplicate servers make changes "not show".
- Stop servers before deleting the frontend build cache, then restart from your own terminal. Do not run several type-checks or builds in the same tree at once.
- Local dump files are not live production data; verify the table count and Alembic revision before relying on one.

## Open points
- verify: whether the dependency audit should be added to the CI workflow.
- verify: retention for audit log, notifications and sessions (no clean-up job found).
- verify: owner has chosen whether CI becomes the deployment gate.
- verify: `backend/requirements.txt` and `docker-entrypoint.sh` were modified and uncommitted on 2026-11-25; the packages and start steps described here may change when those are committed.
- The weekly update runbook link depends on [Weekly documentation update](weekly-documentation-update.md) being present in this folder.

## Related documents
- [Operations runbook](runbook.md) · [Incident runbook](incident-runbook.md) · [Monitoring and alerting](monitoring-alerting.md) · [Change log](changelog.md)
- [Deployment](../07-deployment/deployment.md) · [CI/CD](../07-deployment/ci-cd.md) · [Backup and restore](../07-deployment/backup-restore.md) · [Migrations](../03-database/migrations.md)
