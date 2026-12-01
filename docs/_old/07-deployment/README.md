---
doc_id: ERP-DEP-006
title: Deployment: folder guide
category: Deployment
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Project Lead, DevOps, developers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Deployment: folder guide

How the portal is built, released, configured and backed up. Production is one Docker image deployed by Dokploy from branch `main`; a push to `main` is the production deploy.

| Document | doc_id | Read it to |
|---|---|---|
| [Release process](release-process.md) | ERP-DEP-001 | Run the pre-push checklist, verify a deploy, roll back, know who approves |
| [Deployment guide](deployment.md) | ERP-DEP-002 | See the architecture, start sequence, first install and the empty-database guard |
| [Docker](docker.md) | ERP-DEP-003 | Understand the `Dockerfile` stages and `docker-entrypoint.sh` |
| [CI/CD](ci-cd.md) | ERP-DEP-004 | See the status of the GitHub Actions workflow (not committed yet) and how to make it a gate |
| [Server configuration](server-configuration.md) | ERP-DEP-005 | Group the environment variables by purpose; start checks |
| [Backup and restore](backup-restore.md) | ERP-BCP-001 | Run and restore the encrypted daily database backup |
| [Backup key custody and restore test](backup-key-custody-and-restore-test.md) | ERP-BCP-003 | Keep the key safe, run the monthly restore test, check weekly that the backup runs, know the limits |
| [Backup guide: download and read a backup](backup-download-and-restore-guide.md) | ERP-BCP-004 | Requirements, download from SharePoint, restore into a test database on your PC, checks, fixes |

Related: [Disaster recovery](../09-operations/disaster-recovery.md) (ERP-BCP-002), [Configuration reference](../12-reference/configuration.md) (generated), [Testing](../08-testing/README.md).

Rules for this folder: environment variables by name only; no passwords, tokens, connection strings, addresses or internal server names; the public application address only where needed.

## Open points
- Backup status: installed on the production server on 2026-11-26 (daily at 20:30 UTC, which is 02:00 IST); the first backup was uploaded and verified the same day, and the first restore rehearsal passed (owner note, 2026-11-26). Weekly checks and the monthly restore test are in the key-custody document.
- verify: Dokploy settings that cannot be read from the repository (autodeploy, health check, rollback).

## Related documents
[Documentation standard](../DOCUMENT_CONTROL.md) · [Operations runbook](../09-operations/runbook.md)
