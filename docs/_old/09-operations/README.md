---
doc_id: ERP-MNT-000
title: Operations documents (folder guide)
category: Maintenance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Technical owner, support, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Operations documents

## 1. Purpose
This folder holds everything needed to run Premnathrail Portal day to day: runbooks, monitoring, maintenance, incident handling, recovery, troubleshooting, error handling and the weekly change log.

## 2. Which document to open

| I need to... | Open | Document id | Review |
|---|---|---|---|
| Start, check or restart the system; look up an error reference; re-run a job | [Operations runbook](runbook.md) | ERP-MNT-002 | Monthly |
| Handle something that is down, wrong, missing or exposed | [Incident runbook](incident-runbook.md) | ERP-MNT-003 | Monthly |
| Know what is monitored and what is not; run the weekly health check | [Monitoring and alerting](monitoring-alerting.md) | ERP-MNT-004 | Monthly |
| Do routine upkeep: migrations, dependencies, pre-push gates, retention | [Maintenance procedures](maintenance-procedures.md) | ERP-MNT-001 | Monthly |
| Recover from a major failure or data loss | [Disaster recovery](disaster-recovery.md) | see its header | Quarterly |
| Find the cause of a symptom, or check a known issue | [Troubleshooting and known issues](troubleshooting-and-known-issues.md) | ERP-TRB-001 | Weekly |
| Understand an error message or the error answer format | [Error and exception handling](error-and-exception-handling.md) | ERP-ERR-001 | Monthly |
| See what changed and when | [Change log](changelog.md) | ERP-CHG-001 | Weekly |
| Run the Friday documentation cycle | [Weekly documentation update](weekly-documentation-update.md) | see its header | Weekly |

## 3. Working rules for this folder
- Facts are verified in the code; anything unchecked is marked `verify:` and listed under Open points.
- Numbers that can drift (jobs, routes, permissions, settings) are generated in [Reference](../12-reference/README.md); link to them, do not copy them.
- No secrets, passwords, connection strings, server addresses or hosts. Use placeholders such as `<production-host>` and variable names such as `DATABASE_URL`.
- The owner's rules apply: a push to `main` is a production deploy; production infrastructure is changed only by the owner; error messages give the real reason and the fix; generated business documents are Word first.

## 4. Where the signals are
| Need | Place |
|---|---|
| Background job runs, system errors, denied access | Organization > System Monitor |
| Who changed what | Audit log under Organization |
| Sign-in events | Security & Sessions |
| Process log lines | Container log in the deployment panel |

## Open points
- verify: the document ids of the disaster-recovery and weekly update documents (written by others) in the table above.
- TBD (owner): on-call rota, response-time targets, RTO and RPO, alert thresholds.

## Related documents
- [Documentation standard](../DOCUMENT_CONTROL.md) · [Deployment](../07-deployment/deployment.md) · [Backup and restore](../07-deployment/backup-restore.md) · [Security](../04-security/security.md) · [Reference](../12-reference/README.md)
