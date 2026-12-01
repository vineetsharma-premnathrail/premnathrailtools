---
doc_id: ERP-DB-002
title: Data lifecycle and retention
category: Database
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Owner, administrators, developers, auditors
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Data lifecycle and retention

## 1. Purpose
This document describes what the system **does today** with data from creation to deletion, by data type, and lists the **decisions the owner still has to take**. Where a retention period is not implemented in code it says so. Nothing here is a legal opinion; statutory periods (tax, labour, safety registers) must be confirmed by the owner and the accountants. Items marked **Owner decision needed** are open.

## 2. Lifecycle stages
| Stage | What happens | Where it is implemented |
|---|---|---|
| Creation | A user or an import saves a record. A unique number is generated in the same transaction. Retried saves are replayed, not duplicated. | `core/sequential_id.py`, module number helpers, `middleware/idempotency.py` |
| Change | Edits are checked against permission and data scope. Key documents are protected from overwriting each other. Changes are written to the audit trail. Approval workflows (off until an admin switches them on) gate status changes. | `core/permissions.py`, `core/data_scope.py`, `core/optimistic_lock.py`, `core/audit_registry.py`, approval engine |
| Closing | Status moves to closed, cancelled, delivered, posted and so on. Posted ledger entries are not edited; a reversal voucher is created. | module services; partial unique indexes on `journal_entries` |
| Archive | There is **no archive tier**. Old records stay in the live tables. | (none) |
| Deletion | Soft delete for most business records; hard delete for some masters and child rows; scheduled clean-up for technical logs. | see section 3 |
| Backup and restore | Daily encrypted dump to SharePoint (scripts in the repository; install on the server not confirmed). | `infra/backup/` and [Backup and restore](../07-deployment/backup-restore.md) |

## 3. Rules by data type
| Data type | Creation and change | Deletion or expiry today | Retention as implemented | Owner decision needed |
|---|---|---|---|---|
| Business records (inquiries, tenders, organisations, machines, service requests, designs, work orders and so on) | Audited; numbers unique | **Soft delete**: `is_deleted` and `deleted_at` set; row stays; hidden from lists | Kept indefinitely | How long soft-deleted rows may stay, and who may purge |
| Recycle Bin (machines, service requests) | Restore needs Recycle Bin edit permission | The screen shows "10 days remaining". **No scheduled job deletes the rows**; they stay after day 10 | Indefinite | Either add a purge job after N days, or change the "10 days" text. Also decide whether restore must stay possible after the period |
| Ledger: vouchers, vendor and customer invoices, payments | Posted once per source document (partial unique indexes); corrections by reversal | Not deleted; reversed | Indefinite | Statutory retention period and whether anything may be purged after it |
| Stock ledger (`store_stock_transactions`) | Append-only; balances kept alongside | Not edited or deleted | Indefinite | Same as ledger |
| Approval requests and steps | Written by the approval engine; delegation and reassign recorded | Not purged (no job found) | Indefinite | Retention of closed approvals |
| Audit trail (`audit_logs`) | Written in the same transaction as the change; includes IP address, user agent, session id | Not purged. The column `retention_date` exists but no code sets or reads it | Indefinite | Retention period; whether to use `retention_date` |
| Permission denials, system error log, job run history | Written on refused requests, server errors and every job run | **Deleted after 90 days** by job `basis_log_prune` (daily 01:15 IST) | 90 days | Confirm 90 days is enough for incident review |
| Idempotency keys (`idempotency_records`) | One row per saving request that sent a key | Replies kept 24 hours; rows older than 24 hours are deleted on every 500th claim; a first attempt still "in progress" after 5 minutes is treated as dead | 24 hours | None |
| Sessions (`user_sessions`) | Refresh token stored as a hash; rotated on each use; sliding expiry | Revoked on sign-out, idle timeout, deactivation; expires after the refresh lifetime (default 30 days since last use). Revoked rows are not purged (no job found) | 30 days of inactivity ends a session; rows remain | Purge of old session rows |
| Notifications (`notifications`) | Bell entries, optional email and Teams | Not purged (no job found) | Indefinite | Retention of read notifications |
| Feedback | Free text from users | Not purged | Indefinite | Retention |
| Personal data of employees (HR profiles, documents, leave, attendance, safety incidents, visitors) | Edited with lock protection (HR profile) and audit | Soft or hard delete depends on the screen; no retention rule coded | Indefinite | Retention after leaving; data-protection policy (see the compliance documents when available) |
| Uploaded files and generated documents | File goes to SharePoint; the database keeps a pointer (name, size, path, URL) | Deleting a record does not by itself delete the SharePoint file (`verify:` per module) | Per SharePoint policy | Who cleans SharePoint; library retention rules |
| Managed Word documents | Generated as a Word document, edited in Word Online, new revision stored; history in `managed_document_events` | Not purged | Indefinite | Retention of superseded revisions |
| Imports | Bulk imports skip duplicates and report errors; one summary notice, no per-row notifications | Imported rows follow the rules of their type | Same as the type | None |
| Test and development data | Local only | Never copied to production | n/a | n/a |

## 4. Deletion rules for developers
1. Delete means soft delete unless the owner decided otherwise for that data type.
2. Every list and lookup filters `is_deleted == False`.
3. A soft-deleted parent hides its children. For polymorphic children (CRM) the code marks them deleted explicitly (`crm/services/cascade.py`).
4. Uniqueness counts soft-deleted rows unless the index is partial. The message to the user must say so ("it is in the Recycle Bin, restore it or use a different value").
5. A hard delete of a row that other tables point at is refused by the database and shown as a plain message.
6. Never delete audit, ledger or stock rows.
7. Removing a whole table or column needs a migration and the owner's approval (see [Migrations](migrations.md)).

## 5. Files and SharePoint
- Ordinary uploads go through the API. Files larger than 20 MB go directly from the browser to SharePoint through an upload session; the portal then verifies and records the file (`frontend/src/lib/largeUpload.ts`, `crm/routes/documents.py`).
- Downloads are served with a type decided from the file extension, never from the uploader's claim (`middleware/file_safety.py`). Uploads of every format are allowed (owner decision 2026-11-12).
- Access to a file follows access to its record; private attachments have share rows (user, department, designation).
- Details of the integration: [SharePoint](../05-integration/sharepoint.md).

## 6. Backups
| Item | Fact |
|---|---|
| Schedule | 02:00 IST, root cron on the production server, script `backup.sh` (design in `infra/backup/`) |
| Content | Database dump plus roles; validated (alembic version present, minimum table count); encrypted; decrypt-and-compare check |
| Destination and keep | SharePoint: Daily 30, Weekly 12, Monthly 12 copies |
| Restore | Always into a new database; refuses to overwrite the live database |
| Status | **Install on the production server not confirmed**; treat production as having no proven backup until the checks in the backup document pass |
| Manual snapshots | Before risky migrations |
| RTO and RPO | Not defined (about 24 hours of data loss at most with a daily job) |

Source: [Backup and restore](../07-deployment/backup-restore.md) (that file was being edited by another session when this was written; re-check it). The production database was found empty or reset twice (2026-10-05 and 2026-10-19); the start-up check `app.cli.check_db` now refuses to serve production on an empty database.

## 7. Owner decisions needed (summary)
1. Recycle Bin: purge after 10 days, or no purge and remove the text.
2. Retention periods for ledger, audit trail, approvals, HR personal data, notifications and sessions.
3. Whether to introduce an archive tier or keep everything live.
4. Who cleans SharePoint files of deleted records.
5. RTO and RPO values (the backup was installed and a first restore test passed on 2026-11-26).

## Open points
- verify: whether deleting a record removes its SharePoint file in each module (not checked per module).
- verify: no job purges `notifications`, `user_sessions` or approval rows (none found in `backend/app/main.py` or `core/jobs.py`; a manual script is not excluded).
- verify: hard-delete versus soft-delete per screen (the dictionary shows which tables have `is_deleted`; the routes decide).
- verify: statutory retention periods with the accountants.

## Related documents
- [Database design](schema.md) · [Relationships](relationships.md) · [Migrations](migrations.md)
- [Backup and restore](../07-deployment/backup-restore.md) · [Disaster recovery](../09-operations/disaster-recovery.md) · [SharePoint](../05-integration/sharepoint.md)
- [Scheduled jobs (generated)](../12-reference/scheduled-jobs.md)
