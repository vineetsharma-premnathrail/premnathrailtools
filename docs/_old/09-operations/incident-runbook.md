---
doc_id: ERP-MNT-003
title: Incident runbook
category: Maintenance
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Technical owner, on-call developer, project owner
last_verified: 2026-11-26
review_cycle: Monthly
---

# Incident runbook

## 1. Purpose
Steps to follow when production or a development environment is down, wrong, missing data, or exposed. It is written to be followed under pressure: numbered steps, what to look at, when to stop. Large infrastructure or data-loss recovery continues in [Disaster recovery](disaster-recovery.md). Signals and where to read them are in [Monitoring and alerting](monitoring-alerting.md); symptom tables are in [Troubleshooting and known issues](troubleshooting-and-known-issues.md).

## 2. Rules that always apply
These come from the owner's recorded decisions and the project rules.
1. **A push to `main` is a production deploy.** A rollback is also a push. Get the owner's explicit yes first, stage only the named files, and scan the staged diff for secrets.
2. **Do not act on the production server or database on your own.** Prepare the exact commands and give them to the owner. Never run a restore, a delete or a volume change as an operator without approval.
3. **Never start, stop or restart a development server** that someone else started. Diagnose read-only (ports, process list, log tail), say what is wrong, and ask the owner to restart.
4. **No secrets in notes, chat, files or commits.** Use placeholders such as `<production-host>` and variable names such as `DATABASE_URL`.
5. **State the real reason.** Messages to users give the reason and what to do; no "something went wrong".
6. **If the cause is your own change, say so first** and plainly, with the exact change.
7. Do not edit or revert files that other sessions have uncommitted.

## 3. Severity levels

| Level | Meaning | Examples | Working target | Update rhythm |
|---|---|---|---|---|
| SEV1 | Whole portal unusable, or data lost or exposed | Production on an empty database, API down for more than 10 minutes, a leaked credential | Start at once; tell users within 5 minutes | Every 30 minutes |
| SEV2 | A major module or many users blocked | Approvals cannot be decided, PR or PO save fails for everyone, sign-in fails for a department | Within 1 hour | Every 1 to 2 hours |
| SEV3 | One feature broken, a workaround exists | One report wrong, one reminder job failing | Same business day | At resolution |
| SEV4 | Cosmetic or one person | Label, layout | Normal backlog | None |

When unsure, pick the higher level and lower it later. The response targets are proposals from the operations guidance; the owner has not formally set response-time targets (TBD). Reminder jobs run on IST mornings (08:00 to 09:50), so a failed reminder job matters most before that window.

## 4. First 15 minutes
Write down the start time and keep a running note (template in section 11).
1. **One-sentence symptom:** who, which screen, since when, exact message, error reference if shown.
2. **Was there a deploy?** Check the latest commits on `main` and the deployment panel. A break that starts within minutes of a push points at the push. The build takes several minutes and the container swap gives a short 502.
3. **Probe from outside** (read-only; section 4 of the [Operations runbook](runbook.md)): front page, `/health`, and the Bearer probe.
   - Front page 200 and API 502: backend died; the entrypoint stops the container when the backend exits, so expect a restart loop.
   - Probe 401: API alive on new code. 404: old code still serving. 502 for several minutes: swap in progress or crash.
4. **Read the deployment and container log.** Look for these lines.
   - `[entrypoint] checking the database holds the portal data...` followed by `[db-check] STOPPED`: the database is empty or wrong (section 7).
   - `[entrypoint] applying database migrations...` followed by a traceback: a migration or import failure. Known causes: two Alembic heads (run `alembic heads`, it must print one), a stale model name in `alembic/env.py` or `main.py` after a model was deleted or renamed, a missing import that only fails on Python 3.12 (production) while Python 3.14 (local) hides it.
5. **Is it the right database with the right data?** Compare the earliest user `created_at`, the user count and `alembic_version` with last week's values (the technical owner or the owner runs the read-only query). Zero users or a new earliest date is a wrong or empty database, not a code bug.
6. **Decide:** roll back (section 6) if a recent deploy is the cause and the fix is not obvious within about 15 minutes; otherwise fix forward. Inform users for SEV1 and SEV2 (section 9).

## 5. Triage by symptom

| Symptom | First check | Likely next step |
|---|---|---|
| Everything 502 after a push | Deployment build log, entrypoint output, `alembic heads` | Fix the failing step; or roll back |
| Login page loads, every API call 401 | Sign-in settings (`AZURE_*`, `SECRET_KEY` changed?), clock, `[A07]` ban lines | See [Troubleshooting](troubleshooting-and-known-issues.md) section 1 |
| Permissions vanished, lists empty, users must be recreated | Earliest `users.created_at`, user count | A whole-database swap: go to section 7, write nothing |
| One module answers 500 | System Monitor > System errors > top reference; the last migration touching that table | Fix forward or roll back |
| Reminders or escalations did not arrive | System Monitor > Background jobs: failed or missing run | Fix, then **Run now** if the job is safe to repeat |
| Slow everywhere | Container CPU and memory in the panel, database connections, one hot endpoint (log line `[A09] Slow request`) | Performance work; restart only with owner's approval |
| A change does not show (developer machine) | A second process on port 3000 or 8000, then the Next.js build cache | Ask the owner to restart in their own terminal |

## 6. Rollback
Production redeploys on every push to `main`.
1. **Use the deployment panel first** if it offers "redeploy a previous deployment" (verify: availability). It needs no code change.
2. **Git path, with the owner's approval:** find the bad commit (`git log --oneline`), then `git revert <sha>`. A revert is a new commit and keeps history. Never use a hard reset or a forced push on `main`.
3. **If the bad change included a migration that already ran,** the database is ahead of the code. Either keep the code compatible with the new column or add a new corrective migration whose `down_revision` is the single current head. Do not edit an applied migration and do not run `alembic downgrade` on production without a fresh backup and the owner's approval.
4. Stage only the revert's files, scan `git diff --cached` for secrets, push, watch the deploy, run the probes.
5. Verify by the original symptom, not by a 200.

Pre-push guards that prevent most rollbacks: exactly one Alembic head; `ruff check --select F821 --target-version py312 app alembic`; the app imports on Python 3.12; the narrow tests for touched files; CRM tour configs updated when CRM screens changed. The continuous-integration workflow runs the first three plus the full tests, a migration run on a fresh PostgreSQL and the frontend checks (see [CI/CD](../07-deployment/ci-cd.md)).

## 7. Missing data or an empty database
Facts: production PostgreSQL is a managed service; the application reads `DATABASE_URL`; `alembic upgrade head` runs at every start. The start-up check `app.cli.check_db` now stops a production start on a database without `alembic_version` or without users, but a database that was swapped for a different non-empty one would still pass.

1. **Write nothing.** Check the earliest `users.created_at`, the user count, a business table count (for example inquiries) and `alembic_version`.
2. Work out which case it is: (a) `DATABASE_URL` points to a new database; (b) the database volume was recreated; (c) rows were deleted by a user or a bug (the audit log under Organization tells); (d) a migration dropped data.
3. Prefer re-attaching the old volume or database over restoring a dump. Ask the owner; the server is theirs.
4. Restore a backup only with the owner's explicit go-ahead, into a **new scratch database first**; compare counts; then decide. Bring the schema to the revision the backup was taken at. Procedure: [Backup and restore](../07-deployment/backup-restore.md).
5. Data created after the backup is lost. List what business users must re-enter (users, role assignments, module assignments) and have department heads confirm.
6. Afterwards take a fresh backup and keep the "earliest user date and user count" line in the weekly check.

Earlier cases (summarised): production reset on 2026-10-05 (all users created the same morning, other data absent; cause outside the code) and production deployed on an empty database on 2026-10-19 (the guard in section 4 step 4 was added afterwards).

## 8. Security incident
Triggers: a token or password pasted into chat or committed; an unexpected admin or Partner change; `[A01] Possible record-ID enumeration` or bursts of `[A03]` lines from one address; a lost laptop.
1. **Contain first.** Rotate the exposed secret: the database password and `DATABASE_URL`, `SECRET_KEY`, the Azure client secret, Microsoft Graph and SharePoint application secrets, the Teams notification webhook. The owner does the rotation in the deployment panel and Azure; give exact steps and variable names only. Changing `SECRET_KEY` signs everyone out (verify before promising).
2. **A secret in Git** is not removed by rewriting history. Rotate it, then stop tracking the file and add it to `.gitignore`. Never commit `.claude/settings.json`, `.vscode/`, environment files other than `*.example`, archives or dumps.
3. **Review the audit log** for the window: new users, role and permission changes, the Partner flag (set only in Company Info > Partners), exports. Check **System Monitor > Denied access**, **Security & Sessions** sign-in events and `[A07]` bans.
4. **Keep evidence** before the 90-day clean-up job removes it (system errors, denied access, job runs).
5. Tell the owner plainly what was exposed and what is not yet known.

Summarised history: a development-database credential was committed on 2026-10-24 and later removed from tracking; the owner confirmed it was a development database. An expired development token in older history was reviewed on 2026-11-25; the owner confirmed the production signing key differs. Detail is in [Security](../04-security/security.md).

## 9. Messages to users
Use plain business words. State reason, impact, what to do, next update time. No stack traces.

**English**
> Subject: Portal is temporarily unavailable - [time]
> The portal has not been working since [time] because [plain reason, for example "an update we released did not start"]. Work already saved is safe [or: "data entered after [date] may need to be entered again; we will confirm by [time]"]. Please do not re-enter records now. Next update by [time]. If you saw an error reference, send it to [contact].

**Hinglish**
> Portal [time] se band hai kyunki [seedha karan]. Jo data pehle save ho chuka hai wo safe hai [ya: "[date] ke baad ka data dobara bharna pad sakta hai, hum [time] tak confirm karenge"]. Abhi koi record dobara na bharein. Agla update [time] tak. Agar screen par error reference dikha ho to [contact] ko bhej dein.

**All clear**
> The portal is working again since [time]. Cause: [...]. What you need to do: [nothing / check these records].

## 10. After the incident
Validation checklist:
- [ ] Front page and `/health` answer; the Bearer probe returns 401.
- [ ] Sign-in works (Microsoft and, if used, Teams).
- [ ] The original symptom is gone, checked by the same steps the user took.
- [ ] `alembic current` equals `alembic heads`.
- [ ] Background jobs show recent successful runs in System Monitor.
- [ ] No legitimate user is still paused or banned.
- [ ] Users told (all clear).

For SEV1 and SEV2 write a blameless review within 3 working days (template in section 12) and save it in this folder as `pir-YYYY-MM-DD-<slug>.md` with its own header (naming proposal). Add lasting rules to the project rules, not to the review.

## 11. Live incident note
`Start | Severity | Symptom | Suspected cause | Actions (time, who) | Users informed (time) | Resolved (time)`

## 12. Post-incident review template
```text
Title / date:
Severity, duration, users affected:
Timeline (IST):
Detection: user report / monitor / operator
Root cause (five whys, each with evidence):
What went well / badly:
Data impact and recovery (numbers: rows, date range):
Security impact:
Prevention actions: # | action | owner | due | type (detect / prevent / mitigate) | done
Documents updated: runbook / troubleshooting / known issues / tour / What's New
```

## 13. Roles
| Role | Does |
|---|---|
| Technical owner (Vineet Sharma) | Investigates, prepares recovery steps, writes the review |
| Project owner | Runs production changes, decides on restore and rollback |
| Project sponsor (see Project Charter) | Final decision on major recovery |
| On-call rota, formal contact list, RTO and RPO | Not defined (TBD). See [Disaster recovery](disaster-recovery.md). |

## Open points
- verify: the deployment panel offers redeploying a previous deployment.
- verify: that changing `SECRET_KEY` invalidates all sessions as described.
- verify: whether `ALLOW_EMPTY_DB` and the database check are live in the deployed image (see [Operations runbook](runbook.md)).
- TBD (owner): response-time targets, on-call rota, RTO and RPO.

## Related documents
- [Operations runbook](runbook.md) · [Monitoring and alerting](monitoring-alerting.md) · [Troubleshooting and known issues](troubleshooting-and-known-issues.md) · [Error and exception handling](error-and-exception-handling.md)
- [Disaster recovery](disaster-recovery.md) · [Backup and restore](../07-deployment/backup-restore.md) · [Security](../04-security/security.md)
