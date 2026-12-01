# ERP-PremnathRail — Backup & Restore

**Organization:** PremnathRail
**Project:** ERP-PremnathRail
**Module:** Deployment
**Document:** Backup & Restore
**Prepared by:** Vineet Sharma
**Project Lead / Product & Technical Owner:** Vineet Sharma
**Project Sponsor & Final Approver:** Madhav Arora Sir
**Date:** 25 November 2026 (v1.0: 31 August 2026)
**Version:** 1.1
**Status:** Current

---

# 1. Purpose

This document defines the current database backup and restore procedures for ERP-PremnathRail.

It records:

* Current backup practice
* Database connection requirements
* Manual backup procedure
* Production backup procedure
* Restore procedure
* Fresh-database restoration
* Current backup limitations

---

# 2. Current Backup State

Since 30 October 2026 the repository contains an **automated daily backup** in `infra/backup/` (full runbook: `infra/backup/README.md`).

> **Install status on the production VPS: INSTALLED 2026-11-26.** Scripts in `/opt/premnath-backup`, root cron `30 20 * * *` (VPS is UTC, so 02:00 IST), log `/var/log/premnath-backup.log` with logrotate. First run 2026-11-26 04:42 UTC: database `postgres`, 414 tables, 2.9 MB dump, uploaded to SharePoint `Database Backups/Daily` and verified. Restore rehearsal passed the same day (see section 14).

What the scripts do:

```text
02:00 IST, root cron on the production VPS -> backup.sh
  pg_dump -Fc inside the Postgres container (+ pg_dumpall --globals-only for roles)
  -> validate: alembic_version present and >= MIN_TABLES tables (catches an empty / wrong DB)
  -> GPG AES-256 encrypt, then decrypt-and-compare check
  -> upload.py: SharePoint <SHAREPOINT_BACKUP_FOLDER>/Daily (+Weekly on Sunday, +Monthly on the 1st)
     chunked upload, size verified, old copies pruned (Daily 30 / Weekly 12 / Monthly 12)
  -> local copies older than 7 days deleted, only if their upload was verified
  any failure -> Teams alert (ALERT_WEBHOOK_URL) + log, local file kept
restore.sh always restores into a NEW database; it refuses to overwrite the live DB_NAME.
```

The scripts use the container's own `POSTGRES_USER` / `POSTGRES_PASSWORD` and the ERP app registration from the Dokploy env. No password is stored in the repository.

Manual pre-migration snapshots (below) are still taken before risky migrations, in addition to the daily job.

Backup files are stored under:

```text
backend/db_backups/
```

Existing examples include:

```text
pre_purchase_migration_20260730_162406.sql
pre_remove_pricing_20260730_164345.sql
```

The naming pattern is:

```text
<reason>_<YYYYMMDD>_<HHMMSS>.sql
```

These snapshots are migration-safety copies, not disaster recovery.

---

# 3. Database Connection

The application's database connection is controlled by:

```text
DATABASE_URL
```

The configured format is:

```text
postgresql+psycopg://<user>:<password>@<host>:<port>/<dbname>
```

The same database configuration is used by the application and Alembic.

---

# 4. PostgreSQL Command-Line Tools

`pg_dump`, `pg_restore`, and `psql` do not use the SQLAlchemy driver suffix:

```text
+psycopg
```

Therefore, when using PostgreSQL command-line tools, use the database components directly.

Example:

```text
DATABASE_URL=
postgresql+psycopg://portal_user:secret@db-host:5432/premnathrail_portal
```

Corresponding backup command:

```bash
pg_dump \
  -U portal_user \
  -h db-host \
  -p 5432 \
  premnathrail_portal \
  > backup.sql
```

---

# 5. Manual Pre-Migration Backup

A database backup should be taken before:

* Database migrations
* Destructive schema changes
* Large data modifications
* Risky database operations

Create the backup directory:

```bash
cd backend
mkdir -p db_backups
```

Create a timestamped backup:

```bash
pg_dump \
  -U <user> \
  -h <host> \
  -d <dbname> \
  > "db_backups/pre_<reason>_$(date +%Y%m%d_%H%M%S).sql"
```

Example:

```text
pre_purchase_migration_20260730_162406.sql
```

---

# 6. Full Production Backup

For a complete production backup, a custom-format PostgreSQL dump is recommended:

```bash
pg_dump \
  -U <user> \
  -h <host> \
  -d <dbname> \
  --format=custom \
  -f "premnathrail_portal_$(date +%Y%m%d_%H%M%S).dump"
```

Custom-format backups can be restored using `pg_restore`.

They also support selective and parallel restoration.

The existing repository backups are plain `.sql` files.

---

# 7. Backup Formats

| Format    | Extension | Restore Tool | Current Use                             |
| --------- | --------- | ------------ | --------------------------------------- |
| Plain SQL | `.sql`    | `psql`       | Existing pre-migration backups          |
| Custom    | `.dump`   | `pg_restore` | Recommended for full production backups |

---

# 8. Plain SQL Restore

For an existing `.sql` backup:

```bash
psql \
  -U <user> \
  -h <host> \
  -d <dbname> \
  < backup.sql
```

This restores the SQL statements contained in the backup.

---

# 9. Custom Backup Restore

For a custom-format backup:

```bash
pg_restore \
  -U <user> \
  -h <host> \
  -d <dbname> \
  --clean \
  --if-exists \
  backup.dump
```

---

# 10. Restore to a Fresh Database

Create the database:

```bash
createdb \
  -U <user> \
  -h <host> \
  <dbname>
```

Restore the SQL backup:

```bash
psql \
  -U <user> \
  -h <host> \
  -d <dbname> \
  < backup.sql
```

If the backup predates later application migrations, apply the required migrations:

```bash
cd backend
alembic upgrade head
```

---

# 11. Backup Before Database Migration

The recommended migration sequence is:

```text
Database Backup
      ↓
Review Migration
      ↓
Apply Migration
      ↓
Run Tests
      ↓
Verify Application
```

For risky migrations, the backup should be created immediately before the migration.

---

# 12. Current Backup Storage

| Copy | Where | Kept |
| ---- | ----- | ---- |
| Daily encrypted dump | SharePoint `<SHAREPOINT_BACKUP_FOLDER>/Daily` | 30 |
| Weekly (Sunday) | SharePoint `.../Weekly` | 12 |
| Monthly (1st) | SharePoint `.../Monthly` | 12 |
| Local copy | VPS `/var/backups/premnathrail` | 7 days, deleted only after verified upload |
| Pre-migration snapshots | `backend/db_backups/` | manual |

Attachments are already in SharePoint (`ERP-media`) and are **not** part of this backup.

---

# 13. Current Limitations

### Install not confirmed

The repository cannot show whether the scripts are installed and the cron is active on the VPS. See section 14.

### Encryption key on the same server

The GPG key is `/root/.premnath-backup.key` on the VPS. If the VPS is lost and no other copy of the key exists, **every encrypted backup is unreadable**. The README asks for a copy in the company password manager; confirm that this copy exists.

### Restore testing is manual

The monthly restore test (`restore.sh` on the newest backup) is written in the README only. Nothing runs or reports it automatically, and no restore rehearsal has been recorded yet.

### RTO / RPO not defined

How long a recovery may take (RTO) and how much data may be lost (RPO, at most ~24 h with a daily job) are not yet agreed in `docs/09-operations/disaster-recovery.md`.

### Why this matters

Production was found with an empty database twice (2026-10-05 and 2026-10-19). A backup that has never been restored is not yet a proven backup.

---

# 14. Disaster Recovery Status

```text
Manual pre-migration backup         ✓
Automated daily backup (scripts)    ✓ in repo
Installed + cron on VPS             ✓ 2026-11-26 (cron 30 20 UTC = 02:00 IST)
Offsite copy (SharePoint)           ✓ first upload verified 2026-11-26
Retention policy (30/12/12)         ✓ in scripts
Encryption key copy off the VPS     ? confirm it is in the password manager
Restore rehearsal done              ✓ 2026-11-26 (SharePoint file → new DB, counts matched)
Automated restore test              ✗
RTO / RPO defined                   ✗
```

Read-only checks on the VPS to confirm the install:

```bash
sudo crontab -l                                         # backup.sh line present?
sudo python3 /opt/premnath-backup/upload.py list Daily  # one file per day in SharePoint?
tail -n 20 /var/log/premnath-backup.log                 # last run succeeded?
```

Restore rehearsal 2026-11-26 04:48 UTC: `premnathrail_db_2026-11-26_0442.dump.gpg` downloaded from SharePoint Daily, decrypted and restored into `premnathrail_restored` in about 15 seconds. Restored vs live: alembic `d4e8b2f6a1c9` = `d4e8b2f6a1c9`, tables 414 = 414, users 82 = 82. Test database dropped afterwards.

Note: before 2026-11-26 the scripts were in the repo but never installed, so production had no automatic backup until then.

---

# 15. Next Steps

1. Done 2026-11-26: installed, cron added, first backup in SharePoint. Confirmed 2026-11-27: the first automatic cron run (`premnathrail_db_2026-11-26_2030.dump.gpg`) reached SharePoint Daily.
2. Confirm the GPG key copy is in the company password manager (not only on the VPS).
3. Done 2026-11-26: first restore rehearsal passed. Repeat monthly.
4. Agree RTO / RPO in `docs/09-operations/disaster-recovery.md`.
5. Consider an automatic monthly restore check that alerts on failure.
6. Done 2026-11-26: failure alerts go to the Teams channel "Backup failure notification" (Workflows webhook, `ALERT_WEBHOOK_URL` in the VPS `.env`); test alert received. Failure email also sent via Graph from the ERP's `SENDER_EMAIL` to `ALERT_EMAILS` (3 recipients, set in the VPS `.env`); the Power Automate Outlook connector is blocked in this tenant, so email is sent by `upload.py` itself. A down VPS cannot alert, so check the newest file in SharePoint Daily once a month.

---

# 16. Backup Naming Convention

The existing manual convention is:

```text
<reason>_<YYYYMMDD>_<HHMMSS>.sql
```

Example:

```text
pre_purchase_migration_20260730_162406.sql
```

For custom production backups:

```text
premnathrail_portal_<YYYYMMDD>_<HHMMSS>.dump
```

---

# 17. Backup Verification

Every daily run checks the dump itself (alembic_version present, minimum table count) and the encryption (decrypt-and-compare), and verifies the uploaded size.

This proves the file is good, not that a recovery works. Only a restore with `restore.sh` into a new database proves that; it prints the alembic revision, table count and user count for the restored copy and the live DB to compare.

---

# 18. Backup Security

Database backups may contain sensitive organizational information.

Backup files should therefore be protected against unauthorized access.

They should not be:

* Publicly accessible
* Exposed through the web application
* Committed to public source repositories
* Shared without authorization

Production backup storage should use appropriate access controls.

---

# 19. Restore Decision

A restore should be performed only when authorized and after identifying:

```text
1. Backup to restore
2. Target database
3. Restoration point
4. Required application version
5. Required migrations
```

For production systems, restoration should be treated as a controlled operational activity.

---

# 20. Database and Application Compatibility

A database backup corresponds to the application/database state at the time it was created.

Therefore, after restoring an older backup, verify:

```text
Database Schema
       ↕
Application Version
       ↕
Alembic Migration State
```

Any migrations created after the backup may need to be applied.

---

# 21. Operational Procedure

### Before a risky database change

```text
1. Identify database.
2. Create backup.
3. Verify backup file exists.
4. Record backup filename.
5. Perform database change.
6. Test application.
7. Keep backup according to applicable retention requirements.
```

### If rollback is required

```text
1. Stop or restrict affected operations.
2. Identify the correct backup.
3. Restore the database.
4. Apply required compatible migrations.
5. Verify application.
6. Confirm data integrity.
7. Resume operations.
```

---

# 22. Change Management

Update this document when:

* Automated backups are introduced.
* Backup storage changes.
* A cloud backup service is introduced.
* Retention policies are established.
* Restore procedures change.
* Restore testing is introduced.
* Database architecture changes.
* Disaster-recovery requirements change.

---

# 23. Historical Versions

Previous approved versions should be retained.

Example:

```text
v1.0 — Initial backup and restore procedure
v1.1 — Daily encrypted SharePoint backup scripts (infra/backup/) documented; VPS install not yet confirmed
v1.2 — VPS install confirmed + first restore rehearsal
v2.0 — Disaster recovery architecture update
```

The latest approved version represents the current operational procedure.

---

# 24. Related Documents

* Deployment
* Server Configuration
* Database Schema
* Database Migrations
* Configuration
* Environment Variables
* Security Documentation
* Disaster Recovery Plan
* Operations Runbook

---

# 25. Approval

| Name             | Role                                     | Signature  | Date       |
| ---------------- | ---------------------------------------- | ---------- | ---------- |
| Madhav Arora Sir | Project Sponsor & Final Approver         | __________ | __________ |
| Vineet Sharma    | Project Lead / Product & Technical Owner | __________ | __________ |

---

# 26. Document Information

**Document:** Backup & Restore
**Project:** ERP-PremnathRail
**Organization:** PremnathRail
**Module:** Deployment
**Version:** 1.1
**Status:** Current
**Prepared By:** Vineet Sharma
**Date:** 25 November 2026
