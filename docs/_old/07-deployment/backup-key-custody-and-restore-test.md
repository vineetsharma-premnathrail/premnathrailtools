---
doc_id: ERP-BCP-003
title: Backup key custody, restore test and status checks
category: Backup and recovery
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Project Lead, DevOps, the person who operates the backup
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Backup key custody, restore test and status checks

## 1. Purpose
This document covers the parts of the backup that decide whether a backup is usable on the day it is needed: who holds the encryption key, how a restore is tested every month, how to confirm that the backup really runs, and what the backup does not cover. The backup procedure itself (flow, schedule, restore steps) is in [Backup and restore](backup-restore.md); the source scripts are in `infra/backup/` (`backup.sh`, `restore.sh`, `upload.py`, `common.sh`, `.env.example`, `README.md`).

## 2. What the backup does (summary)
| Step | Detail |
|---|---|
| Schedule | Daily 02:00 from root's cron on the production server (check the server time zone; 02:00 IST is `30 20 * * *` when the server runs on UTC) |
| Dump | `pg_dump` custom format of the portal database, plus a roles-only dump |
| Validation | The dump must contain `alembic_version` and at least the configured minimum number of tables; this catches an empty or wrong database |
| Encryption | GPG, AES-256, with a key file; the script decrypts the file again and compares it with the original |
| Storage | SharePoint backup folder: Daily (kept 30), Weekly on Sunday (kept 12), Monthly on the 1st (kept 12); size verified after upload |
| Local copies | Deleted after 7 days, only when they were uploaded and verified |
| Failure | A Teams alert (when the alert webhook is configured) and a log entry; the local file is kept |

## 3. Key custody
The backups cannot be opened without the key. A backup whose key is lost is the same as no backup.

| Rule | Detail |
|---|---|
| What the key is | A random passphrase generated once on the server and stored in a root-only file on that server (`/root/.premnath-backup.key`). Its value is never written in any document, chat, ticket or repository. |
| Copies | At least two copies besides the server file: the company password manager, and a sealed offline copy held by a second named person. The current layout keeps the key on the same machine as the local backups, so a server loss without an off-server copy loses access to every backup. |
| Custodians | Primary: Project Lead. Secondary: a named deputy. verify: names to be assigned by the owner. |
| Access | Only the people who may restore. Access to the password-manager entry is reviewed every quarter. |
| Use | Only by `backup.sh` and `restore.sh`, or by hand with `gpg -d` on a recovery machine. |
| Rotation | Generate a new key, keep the old key for as long as any backup encrypted with it exists (up to the longest retention, 12 months), and record the date of change below. verify: the scripts read a single key file, so after a rotation old files need the old key supplied by hand. |
| Loss | If the server key file is lost but a copy exists, restore the file from the copy. If every copy is lost, the existing backups are unreadable: create a new key at once so that new backups are readable, and record the incident. |

### Key register (no key values)
| Date | Event (created, copied, rotated, access reviewed) | Done by | Checked by |
|---|---|---|---|
| | | | |

## 4. Monthly restore test
A restore that was never tried is not proven. Once a month, on the first working day after the monthly backup is created:

1. List the backups: `sudo python3 upload.py list Daily` (and `Monthly` once a quarter).
2. Download the newest Daily file if it is no longer local: `sudo python3 upload.py download Daily <file> /var/backups/premnathrail`.
3. Restore into a new database, never over the live one: `sudo ./restore.sh <file> premnathrail_restored`. The script refuses to restore over the live database.
4. Compare the printed counts of the restored copy with the live database: Alembic revision, number of tables, number of users. A difference larger than one day of normal activity is a failure.
5. Open the restored copy read-only and check three records you know (a recent PO, a recent user, a recent journal).
6. Drop the test database: `docker exec <container> dropdb -U <user> premnathrail_restored`.
7. Record the result in the log below. A failed test is a high-priority defect: find the cause the same day.

Once a year (and after any change of server or key), do a full rehearsal from the [Disaster recovery](../09-operations/disaster-recovery.md) plan on a spare machine, using only the off-server key copy.

### Restore test log
| Date | Backup file (name only) | Restore OK | Counts matched | Time taken | Tester | Notes |
|---|---|---|---|---|---|---|
| 2026-11-26 | First backup, taken 04:42 UTC and fetched back from SharePoint | Yes | Yes (Alembic revision, tables and users matched the live database) | not recorded | Project Lead | Restored into a test database, then dropped. Record timings at the next test |

## 5. Weekly status check (Friday)
Part of the [weekly documentation update](../09-operations/weekly-documentation-update.md). On the production server, read-only:

```bash
sudo crontab -l
sudo python3 /opt/premnath-backup/upload.py list Daily
tail -n 20 /var/log/premnath-backup.log
```

| Check | Expected | If not |
|---|---|---|
| The cron entry exists | One line for `backup.sh` at 02:00 | The backup is not scheduled; install it from `infra/backup/README.md` |
| Newest Daily file | Dated today or yesterday | Read the log; fix and run `backup.sh` by hand |
| Last log lines | `OK` for upload and prune, no `FAILED` | Follow the failure step named in the alert |
| Alert path | A test alert reaches the Teams channel | Check the alert webhook setting |
| Azure client secret | Not close to expiry | When the portal secret is rotated, update the backup environment file too |

Record the Friday result in the weekly change draft ("Backup status"). Status: the job was installed on the production server on 2026-11-26 (daily at 20:30 UTC, which is 02:00 IST); the first backup was uploaded and verified the same day, and the first restore rehearsal passed (owner note, 2026-11-26).

## 6. Limitations
- **Database only.** Attachments live in SharePoint and are not part of this backup; SharePoint has its own retention. Configuration (environment variables in Dokploy) is not backed up here.
- **Key on the same server** unless the off-server copies in section 3 exist.
- **Restore test is manual.** There is no automatic check that a restore works.
- **Alert depends on one webhook.** If the webhook is unset or the channel is removed, a failed backup is silent apart from the log.
- **Single destination.** SharePoint is the only copy off the server; a tenant-level problem would affect both the portal documents and the backups.
- **Recovery targets are not yet approved.** The proposed RPO and RTO are in the disaster recovery plan and wait for the owner.
- **Old local dump folders.** Dumps taken by hand during development are not production backups. Before any restore from a dump, check its Alembic revision and table count against the current schema (an old dump holds an older schema).

## Open points
- verify: names of the primary and secondary key custodians.
- verify: whether the off-server key copies exist today (the password-manager copy is still to be confirmed).
- verify: a failed-backup alert reaches the intended Teams channel (test once).
- verify: log rotation is installed (`/etc/logrotate.d/premnath-backup`).
- verify: how key rotation is handled by `restore.sh` for files made with an older key.

## Related documents
- [Backup and restore](backup-restore.md) · [Disaster recovery](../09-operations/disaster-recovery.md) · [Release process](release-process.md) · [Runbook](../09-operations/runbook.md)
