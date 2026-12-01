---
doc_id: ERP-BCP-002
title: Disaster recovery plan
category: Backup and recovery
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Project Lead, project sponsor, DevOps, department heads
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Disaster recovery plan

## 1. Purpose and status
This plan says what to do when the portal or its data is lost or unusable, who decides, and how recovery is proven. It builds on the backup job described in [Backup and restore](../07-deployment/backup-restore.md) (ERP-BCP-001). Routine incidents that do not need a restore are in the [Incident runbook](incident-runbook.md).

**Status: the plan has never been rehearsed.** The backup job was installed on the production server on 2026-11-26 (daily at 20:30 UTC, which is 02:00 IST); the first backup was uploaded and verified the same day, and the first restore rehearsal passed (owner note, 2026-11-26). A full recovery rehearsal (new host, off-server key) has not been done: until it is logged in section 12, treat full-loss recovery as unproven. The RTO and RPO in section 4 are **proposals awaiting the owner's decision**, not commitments.

## 2. What must survive
| Asset | Where it lives | Protected by |
|---|---|---|
| Business data (all modules) | PostgreSQL database | Daily encrypted dump to SharePoint (backup job, installed 2026-11-26) |
| Database roles | PostgreSQL server | Separate encrypted roles dump in the same job |
| Attachments and generated documents | SharePoint media folder | Microsoft 365 (retention and recycle bin settings: `verify:`); not part of the database backup |
| Application code and migrations | Git repository (GitHub) | Repository history; the image is rebuilt from it |
| Settings and secrets | Host (Dokploy) environment | Held by the Project Lead; a copy in the company password manager is `verify:` |
| Backup encryption key | A file on the server | A copy in the company password manager is `verify:`; without the key every backup is unreadable |
| Microsoft application registration and Teams package | Microsoft tenant | Microsoft; package source in the repository |

## 3. Scenarios
| ID | Scenario | Typical cause | Section |
|---|---|---|---|
| S1 | Database lost or corrupted | Disk failure, bad deletion, corruption | 6 |
| S2 | Bad migration or bad data rewrite after a deploy | Release defect | 7 |
| S3 | Production starts on an empty or wrong database | Wrong `DATABASE_URL`, new empty database (seen 2026-10-05 and 2026-10-19) | 8 |
| S4 | Application host lost, database intact | Server failure | 9 |
| S5 | Whole environment lost | Provider or site loss | 10 |
| S6 | Records deleted or changed wrongly by users | Human error | 11 |
| S7 | Microsoft sign-in or SharePoint unavailable, or client secret expired | Tenant or credential issue | 11 |
| S8 | Backup key lost | Server lost with the only key copy | 11 |
| S9 | Suspected compromise of credentials or data | Security incident | 11 |

## 4. Recovery objectives (proposed, awaiting owner decision)
| Objective | Meaning | Proposed target | Reasoning |
|---|---|---|---|
| RPO (data loss allowed) | How much recent work may be lost | **24 hours** | A daily backup at 02:00 IST (installed 2026-11-26) means the worst loss is the working day since the last good backup. It is what the current job can deliver; users re-enter one day of data. Anything better (a few minutes) needs continuous log shipping, which does not exist |
| RTO for S1, S2, S3 (database) | Time from decision to restore until users can work | **8 hours** (one working day, restore proven in a rehearsal) | About 200 users work in the portal daily; approvals, stock and ledger posting stop without it. Eight hours allows locating the backup, restoring into a new database, checking and switching. The restore time of the real database is unknown until rehearsed (`verify:`) |
| RTO for S4 (host) | Same, database intact | **4 hours** | Rebuilding the image from the repository and re-entering settings is mostly waiting for the build |
| RTO for S5 (whole environment) | Everything rebuilt elsewhere | **24 hours** | Needs a new host, database, proxy and Microsoft redirect settings |

How to use: the owner confirms or changes each figure and the date is recorded here. A rehearsal measures the real time; if it exceeds the target, either the target or the process changes. Raising the RPO ambition means a project, not a setting.

Owner decision record: RPO ____ ; RTO(DB) ____ ; RTO(host) ____ ; RTO(environment) ____ ; decided by ____ on ____-__-__.

## 5. Roles
| Role | Person | Duty |
|---|---|---|
| Recovery decision | Project sponsor named in the charter, with the Project Lead | Decides to restore, accepts data loss, approves return to service |
| Recovery lead | Project Lead | Runs the plan, keeps the timeline, talks to users |
| Technical operator | Project Lead or a named server administrator (`verify:` name and backup person) | Runs restore and deploy steps on the server and in the host panel |
| Validators | Department heads or named users of live modules (CRM, R&D, Procurement, Store, Projects, Finance, Service) | Confirm the business checks in section 13 |
| Scribe | Anyone named at the start | Writes the timeline for the record |

Contact list: names, mobile numbers and a backup person are **not defined yet**. Keep the list in the company password manager or another controlled place, not in the repository. `verify:` owner to name them.

## 6. S1: Database lost or corrupted
Goal: a verified copy from the newest good backup, in a new database.
1. Decide and announce: stop work (maintenance notice, section 12 of this plan for wording). Stop the application container in the host panel so nothing writes to a damaged database.
2. Take a copy of what is left of the current database if it is still readable (a dump of the damaged state), so nothing is lost for later analysis.
3. Find the newest good backup: list the daily files in SharePoint with the backup tool (`upload.py list Daily`) or look in the local backup folder. Prefer the newest file whose upload was verified.
4. Restore into a **new** database name with `restore.sh` (it refuses to overwrite the live name). Note start and end time.
5. Read the printed counts: migration revision, table count, user count. Compare with the last known figures. A user count of zero or a very low table count means a bad backup; take the next older one.
6. Point `DATABASE_URL` in the host environment at the restored database and redeploy. The start-up database check must pass without `ALLOW_EMPTY_DB`.
7. If the restored data is older than the code in production, the start-up applies the newer migrations automatically. Confirm the start log shows them applied.
8. Run the validation in section 13.
9. Announce return to service, with the time of the last good data (the data-loss window).
10. Keep the damaged database until the review is closed, then remove it on the owner's say-so.

Stop if: the key does not open the file (go to S8); the restore errors; counts look wrong. Do not switch users onto an unchecked database.

## 7. S2: Bad migration or data rewrite
1. Stop the application (or let it crash-loop; users see an error) and tell the owner.
2. If the migration failed before changing data: fix forward with a corrective commit, or revert the release commit and push ([Release process](../07-deployment/release-process.md) section 7).
3. If data was changed wrongly: follow S1 using the backup taken before the release, which the release record must name. The window since that backup is lost; the owner approves.
4. After service returns, add a guard (test or checklist item) so it cannot repeat.

## 8. S3: Empty or wrong database at start
The start-up check stops the container in production when the database has no portal schema or has no users, and prints `[db-check] STOPPED`.
1. Do **not** set `ALLOW_EMPTY_DB` and do not rebuild data by hand.
2. Compare `DATABASE_URL` in the host environment with the live database name (a changed or missing name is the usual cause).
3. If the live database still exists and is intact, correct `DATABASE_URL` and redeploy.
4. If the live database is really gone, treat it as S1.
5. Always check what a backup contains before trusting it: an owner note of 2026-10-29 records that earlier daily dumps held an old schema, not the live one. The current backup job counts tables and checks the migration table before it accepts a dump.

## 9. S4: Host lost, database intact
1. Provision a replacement host or application in the host panel.
2. Connect it to the repository, branch `main`.
3. Enter the environment settings from the controlled secret record ([Server configuration](../07-deployment/server-configuration.md) lists names). Secrets are never recovered from git.
4. Deploy; wait for the build. The start checks run.
5. Re-point the reverse proxy and DNS if the address changed; update the Microsoft redirect address and the Teams package if the address changed.
6. Install the backup job again on the new server (backup document) and restore the key from the password manager.
7. Validate (section 13).

## 10. S5: Whole environment lost
1. Provision host, PostgreSQL and reverse proxy.
2. Restore roles only if the new PostgreSQL has none of the roles: decrypt the roles file and apply it to the maintenance database (backup document).
3. Restore the database as in S1 steps 3 to 5 (from SharePoint; the key from the password manager).
4. Deploy as in S4 steps 2 to 5.
5. Check SharePoint access with the application registration; check mail and Teams.
6. Validate (section 13). Reinstall and test the backup job.

## 11. Other scenarios
| ID | Action |
|---|---|
| S6 | Restore the newest backup into a **new** scratch database (never over live), read the lost records from it, and re-enter or copy them with the owner's approval. Do not switch users to the scratch copy |
| S7 | Sign-in or SharePoint failure: check the Microsoft service status and the application's client secret expiry; renew the secret, update the host environment and the backup job's own file; redeploy. Users cannot sign in meanwhile, so tell them. Attachment links fail until SharePoint is back |
| S8 | If the key copy exists in the password manager, restore it to the server key path. If no copy exists, no existing backup can be opened: take a fresh key, run a backup immediately, record the loss in the review, and fix key custody |
| S9 | Follow the [Incident runbook](incident-runbook.md); rotate the affected secrets (Microsoft client secret, application secret key, database password, Dokploy and GitHub keys); review the audit trail; keep evidence; tell the Partners |

## 12. Communication
| When | Message | Channel | From |
|---|---|---|---|
| Start | The portal is unavailable. Cause not final. Next update at <time> | Teams channel and email to department heads | Recovery lead |
| Every 60 minutes | Status, what is being done, expected next decision | same | Recovery lead |
| Decision to accept data loss | Data entered after <time of last good data> must be re-entered | department heads, then all users | Project sponsor with Project Lead |
| Return to service | The portal is back; restored to <time>; what to re-enter; whom to call | all users | Recovery lead |
| Close | Short review shared with the owner | owner | Project Lead |

Plain words, no technical terms. Never put secrets or server details in a message. If Teams is part of the outage, use mobile or email.

## 13. Validation after recovery
| Area | Check |
|---|---|
| Start | Container up; no `[db-check] STOPPED`; migrations applied |
| Probe | A route that needs sign-in answers 401 with a made-up token ([Release process](../07-deployment/release-process.md) section 6) |
| Sign-in | A user signs in with Microsoft; roles and module access are as before; the one portal administrator is correct |
| Data | Newest known record of each live module is present: CRM inquiry, R&D requirement, purchase request, stock movement, project, service request, finance voucher |
| Counts | Users, tables and migration revision match the restore printout |
| Approvals | My Approvals shows pending items for a known approver |
| Documents | A Word document opens; an attachment opens from SharePoint |
| Numbering | The next number in a series continues without duplicate (create only with the owner's agreement; otherwise check the last number) |
| Notifications | A test bell notice arrives; Teams and mail as applicable |
| Security | Access limits still enforced; no test shortcuts left on |

Validators sign in the record (section 14).

## 14. Records and post-incident review
Every real event and every rehearsal gets a record; records are never overwritten.
```
Event or rehearsal id: DR-YYYY-NNN       Date:
Scenario (S1 to S9):                      Declared by:
Failure start / recovery start / service restored:
Backup used (file name and time of data):
Restore result (counts, revision):        Data-loss window:
Validation result by area:                Validators:
Targets: RPO ___ achieved ___ ; RTO ___ achieved ___
What went well / badly:
Cause:
Corrective actions (owner, due date):
Approved by:
```
Review within five working days of the event: cause, time taken against target, data lost, backup quality, restore problems, communication, missing documentation, security effects, actions with owners. Update this plan and the backup document with what was learned.

## 15. Rehearsal plan
| What | How often | Who |
|---|---|---|
| Restore test of the newest backup into a scratch database; compare counts; drop it | Monthly | Technical operator |
| Full rehearsal of S1 on a scratch database and a throw-away application instance: time every step, run the validation checks | Twice a year, and after any change of host, backup job or database version | Project Lead with validators |
| Key custody check: open one backup with the key copy from the password manager | Quarterly | Project Lead |
| Contact list check | Quarterly | Project Lead |
| Review this plan | Quarterly | Project Lead |

Rehearsals never touch production data or switch production to a test copy. The first rehearsal is the most important: it turns "backup exists" into "recovery works".

### Rehearsal and event log
| Id | Date | Scenario | Backup used | Restore time | Validation | RPO and RTO achieved | Issues and actions | Done by |
|---|---|---|---|---|---|---|---|---|
| (none yet) | | | | | | | First rehearsal not done | |

## 16. Limits
No standby server, no replicated database, no log shipping (so no recovery closer than the last daily dump), no multi-region failover, no automatic restore test, no named on-call list, attachments depend on Microsoft 365 retention. These are decisions for the owner, not defects of this plan.

## Open points
- verify: the backup keeps succeeding each day (read-only checks are in the key-custody document).
- verify: encryption key copy in the company password manager, and a second person who can open it.
- verify: actual restore duration of the production-size database.
- verify: owner decision on the RPO and RTO proposals in section 4.
- verify: named recovery roles, backup operator and contact list.
- verify: PostgreSQL location (same host or separate) and who administers it.
- verify: Microsoft 365 retention and recycle-bin settings for the media folder.

## Related documents
[Backup and restore](../07-deployment/backup-restore.md) · [Deployment guide](../07-deployment/deployment.md) · [Release process](../07-deployment/release-process.md) · [Server configuration](../07-deployment/server-configuration.md) · [Incident runbook](incident-runbook.md) · [Monitoring and alerting](monitoring-alerting.md) · [Runbook](runbook.md)
