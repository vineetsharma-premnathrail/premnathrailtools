---
doc_id: ERP-DEP-001
title: Release process
category: Deployment
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Project Lead, developers, reviewers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Release process

## 1. Purpose
A push to `main` is the production deploy. This document is the gate before the push, the check after it, and the way back. Technical background: [Deployment guide](deployment.md), [Docker](docker.md), [CI/CD](ci-cd.md).

## 2. Facts
| Fact | Detail |
|---|---|
| Push equals deploy | Dokploy rebuilds and replaces the production container on every push to `main` (owner record; verify: panel settings) |
| Direct to main | By owner decision every push goes straight to `main`; no branches, no pull requests |
| No staging | There is no environment between a developer machine and production |
| Build time | Several minutes; the API answers 502 for a short time during the container swap |
| Start order | Database check, `alembic upgrade head`, portal admin setting, backend, frontend; any failure before the backend stops the container |
| CI | The workflow file exists but is not committed, so nothing is checked automatically ([CI/CD](ci-cd.md)) |
| Version identifier | The git commit id. The `version` returned by `/health` and in `frontend/package.json` is not maintained |
| Parallel work | Other sessions leave uncommitted files and add migrations to the same chain; those must not ship by accident |

## 3. Who does what
| Step | Person |
|---|---|
| Prepares the change, runs the checklist, drafts notes | Author (developer or agent) |
| Reviews the change list and the migration | Reviewer |
| Says "yes, push" in chat | Product owner (Project Lead) |
| Commits and pushes | The main working session only, after that yes; sub-agents never commit or push |
| Dokploy panel access (deploy log, settings) | Project Lead |
| Approves anything touching money, approvals or permissions | Project Lead; final authority with the project sponsor named in the charter |
| Approves a restore or a rollback that loses data | Project Lead and the project sponsor |

An agent never pushes on its own. Documentation-only changes are batched with a real push, not pushed alone, because each push is a build and a restart.

## 4. Lifecycle
```mermaid
flowchart TD
  A[Collect: list commits and changed files] --> B[Batch small changes into one push]
  B --> C[Run the pre-push checklist]
  C --> D[Review migration and settings]
  D --> E[Draft What's New and release note, choose probe route]
  E --> F[Tell the owner what ships and the risks]
  F --> G{Owner says yes?}
  G -->|no| B
  G -->|yes| H[git push origin main]
  H --> I[Verify deploy by probe]
  I --> J[Smoke test]
  J --> K[Record range and result]
```
Caption: release lifecycle. Text equivalent: sections 5, 6 and 8.

## 5. Pre-push checklist
Run from the repository root. Nothing here needs a running server. Anything red means do not push.

| # | Check | Command or evidence |
|---|---|---|
| 1 | Change list is this session's only | list commits not yet on `origin/main`; list uncommitted files and keep other sessions' files out; stage by explicit path, never "all" |
| 2 | Undefined names on Python 3.12 | `cd backend` then `ruff check --select F821 --target-version py312 app alembic` (the local Python 3.14 hides missing imports) |
| 3 | App imports | `python -c "import app.main"` |
| 4 | Exactly one Alembic head | `alembic heads` prints one revision. Re-run right before pushing: other sessions add migrations. A second head makes `upgrade head` fail and keeps production down |
| 5 | Model imports in sync | A deleted or renamed model is gone from `alembic/env.py`, `app/main.py` and the models package; a new model is added to both |
| 6 | Tests | Narrow file, then area files (see [QA process](../08-testing/qa-process.md) section 5); full run in the background when shared code changed |
| 7 | Frontend | `cd frontend` then `npx tsc --noEmit` and `npm run test:ui` (0 errors); `npm run build` for large changes |
| 8 | CRM tour configs | If the push touches `frontend/src/components/crm/**`, CRM pages or CRM routes, review and update `frontend/src/lib/tour/configs/crm*.ts` first (owner standing rule). Other modules with tours: update those too |
| 9 | Migration safety | Additive where possible; a data-changing or destructive migration (drop, rename, narrowing, new unique rule on existing data) has a backup taken first and the dump name noted. Check for duplicates before adding a unique index |
| 10 | Settings and variables | Any new environment variable already exists in the host. Risky business behaviour ships behind a Setting with the safe default |
| 11 | Secret scan | Search the staged diff for password, secret, token, key, connection strings and address-with-port patterns. The staged file list has no `.env*`, `.claude/`, `.vscode/`, archives or dumps. Anything found: unstage and tell the owner |
| 12 | Notes | "What's New" entry in `frontend/src/lib/changelog.ts` with a date newer than the previous top entry (otherwise users do not see the unread dot), plain words, no jargon; release note drafted in `docs/releases/` for a version |
| 13 | Probe route | Choose one route that exists only in this release and write it in the release record before the push |
| 14 | Owner approval | Written "yes, push" in chat for this exact change list |

## 6. Verify the deploy
Wait; do not hammer the server. Replace the placeholder with the public application address.

```bash
APP_URL=<public application address>
# A. Old route: backend alive. 401 with a made-up Bearer is the healthy answer.
curl -s -o /dev/null -w "%{http_code}\n" -H 'Authorization: Bearer probe' "$APP_URL/api/v1/<existing route>"
# B. New route from this release: is the new code live?
curl -s -i -H 'Authorization: Bearer probe' "$APP_URL/api/v1/<new route>" | head -5
# C. Frontend alive
curl -s -o /dev/null -w "%{http_code}\n" "$APP_URL/"
```
Always send the Bearer header: without it the security middleware answers 401 for everything and the probe tells nothing.

| Result | Meaning |
|---|---|
| 401 "Invalid or expired token" on the new route | Route exists: new code is live. The backend is up, so migrations succeeded |
| 404 on the new route | Still the old container: build not finished or failed |
| 502 or 503 or connection reset | Build or swap in progress; retry every 30 to 60 seconds for about 10 minutes |
| 502 for more than about 15 minutes | Failed deploy or crash loop: read the deploy log in the Dokploy panel |
| 200 on `/` but the API gives 502 | Frontend up, backend not: read the log for `[db-check]` and the migration output |
| `[db-check] STOPPED` in the log | The database looks empty or wrong. Do not set the first-install switch. Check `DATABASE_URL`, then follow [Disaster recovery](../09-operations/disaster-recovery.md) |

When probes are inconclusive, the deploy log in the Dokploy panel is the source of truth; ask the Project Lead to read the `[entrypoint]` lines and the tail.

Smoke test (about 10 minutes, a person with administrator access in a browser; read-only unless the owner agrees otherwise):
1. Sign in with Microsoft single sign-on (and inside Teams if relevant).
2. Dashboard loads; the module list matches the role; the bell opens.
3. Open the feature that shipped; check the screen and message text. Create a record only if the owner agreed.
4. Open a record that existed before the release (guards against an empty database; check that an old record is there).
5. My Approvals opens and shows only the user's pending items.
6. A generated Word document opens ("Save & Edit in Word").
7. An attachment opens.
8. Watch the deploy log for new errors for a few minutes.

Record pass or fail, the pushed commit range and the probe result in the release record.

## 7. Rollback
There is no tested one-click rollback. In order of preference:

1. **Revert and push.** Create revert commits (newest first), run the checklist, push, verify as in section 6. Never rewrite or force-push `main`.
2. **Redeploy an earlier build in Dokploy.** verify: whether the panel keeps earlier builds for this application. Fast for code, but the database may already be migrated forward. Safe only when the release's migrations were additive and the older code ignores the new columns and tables.
3. **Data problem (bad migration or data rewrite).** Restore the last good backup into a **new** database, check it, then point `DATABASE_URL` at it and redeploy. Everything entered since the backup is lost, so the owner is told the window first and approves. Steps: [Backup and restore](backup-restore.md).

Facts that shape the choice:
- The container only runs `upgrade head`. A downgrade is not part of a deploy; a bad migration is fixed forward or by restore.
- During any rollback: tell the owner at once, stop pushing other changes, write down what happened. Afterwards write a short review (what users saw, cause, fix, guard).

## 8. Records and communication
| Item | Where |
|---|---|
| Pushed commit range, checklist result, probe result, smoke result | the release record (`docs/releases/vX.Y.md` for a version, otherwise the run record under `docs/agent-runs/`) |
| Staff-facing note | `frontend/src/lib/changelog.ts` (What's New). Write what a user can now do and where; no table names, no migration ids, no SAP words |
| Permission changes | Say it in the note: a new screen may need a role grant |
| Teams package | If the Teams manifest changed, a new package must be uploaded (see `05-integration`) |
| Risky release | Tell the owner the time window beforehand |

## 9. Pitfalls seen in this project
- Treating a commit as "just a commit": any push by anyone, any session, is a release.
- Pushing while another session's half-done migration is already on `main`: check the migration list and `alembic heads`.
- Python 3.14 locally against 3.12 in production.
- A model deleted without updating `alembic/env.py` and `app/main.py` (crashed a deploy).
- A secret in a tracked file; rotating it is the only fix.
- Production started on an empty database (2026-10-05, 2026-10-19).

## Open points
- verify: Dokploy build retention and rollback feature.
- verify: whether a pre-release backup should be automatic when a migration changes data (today it is a manual step).
- verify: the old memory note says feature work stays on a branch; the later owner decision (every push straight to `main`) replaces it. Confirm and retire the old note.
- verify: owner decision on committing the CI workflow ([CI/CD](ci-cd.md)).

## Related documents
[Deployment guide](deployment.md) · [Docker](docker.md) · [CI/CD](ci-cd.md) · [Backup and restore](backup-restore.md) · [QA process](../08-testing/qa-process.md) · [Disaster recovery](../09-operations/disaster-recovery.md) · [Releases](../releases/v0.7.md)
