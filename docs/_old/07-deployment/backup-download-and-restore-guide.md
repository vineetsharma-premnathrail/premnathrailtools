---
doc_id: ERP-BCP-004
title: Backup guide: download a backup and read it on your PC
category: Backup and recovery
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Project Lead, authorised administrators
last_verified: 2026-11-27
review_cycle: Quarterly
---

# Backup guide: download a backup and read it on your PC

## 1. Purpose
The portal database is backed up every day, encrypted, to SharePoint. This guide shows how to **download one backup file** and **open it (restore it) into a separate test database on your own PC**, so you can look at the data in pgAdmin 4. It is a read-and-check procedure. It never touches the live database.

For the server side of the backup (schedule, retention, restoring production) see [Backup and restore](backup-restore.md) and [Backup key custody and restore test](backup-key-custody-and-restore-test.md).

**Who may do this:** the Project Lead or a person the Project Lead authorises. A backup holds everything in the portal: vendor bank details, HR personal data, prices. Treat the downloaded file and the restored database as confidential.

## 2. What you need (requirements)
Check every line before you start.

| # | Requirement | Why | How to check |
|---|---|---|---|
| 1 | **Permission to open the SharePoint folder `Database Backups`** on the company SharePoint site | The backups are stored there (folders Daily, Weekly, Monthly) | You can open the folder in a browser. If not, ask the Project Lead or IT |
| 2 | **The backup encryption key** (a long passphrase) from the **company password manager** | Without it the file cannot be opened | You can copy the entry. Never ask for it in chat or email, never save it in a file |
| 3 | A **Windows PC** with **PowerShell** | The steps below are PowerShell commands | Open PowerShell from the Start menu |
| 4 | **PostgreSQL 18 command-line tools** (`pg_restore`, `createdb`, `dropdb`, `psql`), normally installed with PostgreSQL 18 in `C:\Program Files\PostgreSQL\18\bin` | Restores the data. The tools must be the same version as the dump or newer | `& "C:\Program Files\PostgreSQL\18\bin\pg_restore.exe" --version` |
| 5 | **GnuPG** (`gpg.exe`). The copy that comes with **Git for Windows** works: `C:\Program Files\Git\usr\bin\gpg.exe` | Decrypts the file | `& "C:\Program Files\Git\usr\bin\gpg.exe" --version` |
| 6 | A **local PostgreSQL server** on this PC (`localhost`) and the password of its `postgres` user | The test database is created here | Open pgAdmin 4 and connect to the server |
| 7 | **pgAdmin 4** (optional) | To browse tables and run queries | Start it from the Start menu |
| 8 | A **work folder** for the temporary files, for example `D:\PremnathrailBackup\dumps` | The decrypted dump is stored there for a few minutes | `New-Item -ItemType Directory -Force D:\PremnathrailBackup\dumps` |
| 9 | **Free disk space**: at least **1 GB** | The decrypted dump (about 3 MB) and the restored database (about 60 to 100 MB) need room, with margin | File Explorer, drive properties |
| 10 | **Internet access** to SharePoint | To download the file | Open any web page |

Quick check of the tools (all three must print a version, not an error):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\pg_restore.exe" --version
```
```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" --version
```
```powershell
& "C:\Program Files\Git\usr\bin\gpg.exe" --version
```

## 3. Part A: download the backup file from SharePoint
1. Open the company SharePoint site in a browser and sign in with your work account.
2. Open the library **Database Backups**.
3. Pick the folder:
   - **Daily**: the last 30 days (a new file every night),
   - **Weekly**: the last 12 Sundays,
   - **Monthly**: the first of each month, the last 12.
4. Choose the file you need. The name looks like `premnathrail_db_2026-11-26_2030.dump.gpg` (date, then time). The time in the name is the **server time (UTC)**, so `2030` is 20:30 UTC, which is 02:00 the next morning in India.
   - Take the file that starts with **`premnathrail_db_`** and ends with **`.dump.gpg`**.
   - Do **not** take `premnathrail_globals_...`: that file only holds database users and is needed only for a brand-new server.
5. Click **Download**. The file goes to your **Downloads** folder.
6. Check the size in File Explorer: it must be more than zero (the daily file is a few MB). A file of 0 KB means the download failed: download it again.

You do not need to unzip or rename anything. The file stays encrypted until Part B.

## 4. Part B: read the backup (restore it into a test database)
Run these steps in **PowerShell**, one at a time. Wait for each step to finish before the next.

### Step 1: set the paths
Change `$enc` to the file you downloaded. Change `$db` only if you want a different test database name.

```powershell
$pg   = "C:\Program Files\PostgreSQL\18\bin"
$gpg  = "C:\Program Files\Git\usr\bin\gpg.exe"
$enc  = "$env:USERPROFILE\Downloads\premnathrail_db_2026-11-26_2030.dump.gpg"
$dump = "D:\PremnathrailBackup\dumps\prod_view.dump"
$db   = "prod_view"
```

### Step 2: decrypt the file
```powershell
& $gpg --pinentry-mode loopback -o $dump -d $enc
```
At **Enter passphrase:** paste the key (right-click, or Ctrl+V) and press **Enter**. **Nothing is shown while you paste.** That is normal. Wait until the PowerShell prompt returns. The decrypted file `prod_view.dump` now exists.

### Step 3: remove the old test database (if any)
Type the `postgres` password when asked.

```powershell
& "$pg\dropdb.exe" -h localhost -U postgres --if-exists $db
```
If it says the database is being used, close every pgAdmin Query Tool tab that points at `prod_view` and run it again.

### Step 4: create an empty test database
```powershell
& "$pg\createdb.exe" -h localhost -U postgres $db
```

### Step 5: restore the data
```powershell
& "$pg\pg_restore.exe" -h localhost -U postgres -d $db --no-owner --no-privileges $dump
```
This takes from a few seconds to a few minutes. A few warnings are normal; see section 6 if it stops with an **error**.

### Step 6: delete the unencrypted file
Do this as soon as the restore has finished. The decrypted dump is readable by anyone who finds it.

```powershell
Remove-Item $dump
```
Also delete the downloaded `.gpg` file from **Downloads** when you no longer need it.

### Step 7: look at the data in pgAdmin 4
1. Open pgAdmin 4.
2. Go to **Servers**, then **PostgreSQL 18**, then **Databases**.
3. Right-click **Databases** and choose **Refresh**.
4. Expand **prod_view**, then **Schemas**, then **public**, then **Tables**.

### Step 8: check that the restore is complete
These three read-only checks tell you whether the backup is healthy. Type the password when asked.

```powershell
& "$pg\psql.exe" -h localhost -U postgres -d $db -Atc "select version_num from alembic_version"
```
```powershell
& "$pg\psql.exe" -h localhost -U postgres -d $db -Atc "select count(*) from information_schema.tables where table_schema='public'"
```
```powershell
& "$pg\psql.exe" -h localhost -U postgres -d $db -Atc "select count(*) from users"
```

| Check | Healthy result |
|---|---|
| `alembic_version` | exactly one revision, equal to the portal version of that day |
| Number of tables | about 400 or more (the live portal has about 414 on 2026-11-26) |
| Number of users | the number of portal users, not 0 or 1 |

A backup that shows no `alembic_version`, a very small table count or 0 users is **not a usable backup**: tell the Project Lead the same day.

### Step 9: clean up when finished (optional)
When you no longer need the test database, drop it so the data does not stay on the PC:

```powershell
& "$pg\dropdb.exe" -h localhost -U postgres $db
```

## 5. Safety rules
| Rule | Why |
|---|---|
| Keep the key in the password manager only. Do **not** type it in chat, email, a document or a script | Whoever has the key and a backup file can read every record |
| Restore only into a **new test database** on your own PC. Never over the live database | A wrong restore replaces real data. Restoring production is a separate, approved procedure (see [Backup and restore](backup-restore.md)) |
| Delete the decrypted `.dump` file straight after the restore | It is not encrypted |
| Do not copy the backup or the dump to email, chat, a shared drive or a USB stick | The data includes personal and financial details |
| Do not share the test database or a pgAdmin screen with people who do not already have access to this data | Same reason |
| Write the date of each restore test in the [restore test log](backup-key-custody-and-restore-test.md) | A backup that was never opened is not proven |

## 6. Problems and fixes
| What you see | Likely cause | What to do |
|---|---|---|
| `gpg: decryption failed: Bad session key` or `No secret key` | Wrong passphrase, or a copy/paste added a space or line break | Copy the key again from the password manager; paste it once; press Enter |
| `gpg: can't open ... No such file` | Wrong path in `$enc` | Check the file name in Downloads and fix `$enc` |
| `gpg.exe` not found | Git for Windows is not installed, or installed elsewhere | Install Git for Windows, or install Gpg4win and set `$gpg` to its `gpg.exe` |
| `dropdb: ... database "prod_view" is being accessed by other users` | pgAdmin still has a tab open on it | Close those tabs (or disconnect the database in pgAdmin) and run Step 3 again |
| `password authentication failed for user "postgres"` | Wrong local `postgres` password | Use the password set when PostgreSQL was installed on this PC |
| `pg_restore: error: unsupported version (...) in file header` | The tool is older than the server that made the dump | Use a newer `pg_restore` (version 18 or higher) |
| Many lines about `role ... does not exist` or `must be owner` | Normal when owners differ between servers; the command already uses `--no-owner --no-privileges` | Ignore them. Continue to Step 8 and check the counts |
| `pg_restore: error: could not execute query` and the restore stops | A real error | Copy the first error line, stop, and send it to the Project Lead. Do not use the partly restored database |
| `no space left on device` | Not enough free disk | Free space (at least 1 GB), then repeat from Step 3 |
| The downloaded file is 0 KB | The download was cut | Download it again from SharePoint |
| PowerShell says a command is not recognised | A path in Step 1 is wrong | Run the tool checks in section 2 and fix the path |

## 7. If you need production restored
This guide is only for reading a backup. If the live database is lost or wrong, do **not** use these steps. Follow [Backup and restore](backup-restore.md) and the [Disaster recovery](../09-operations/disaster-recovery.md) plan: the restore goes into a **new** database on the server, is checked, and only then is the portal pointed at it, with the Project Lead's approval.

## 8. Quick reference
| Task | Command or place |
|---|---|
| Where are the files | SharePoint, library **Database Backups**, folders Daily / Weekly / Monthly |
| Which file | `premnathrail_db_<date>_<time>.dump.gpg` |
| Decrypt | `& $gpg --pinentry-mode loopback -o $dump -d $enc` |
| Create and restore | `createdb`, then `pg_restore --no-owner --no-privileges` |
| Delete the plain dump | `Remove-Item $dump` |
| Healthy backup | one `alembic_version`, about 400+ tables, users above 1 |

## Open points
- verify: the exact name of the SharePoint site and library as shown to users (this guide uses `Database Backups`).
- verify: that the daily file name keeps the format `premnathrail_db_<date>_<time>.dump.gpg` after future script changes.
- verify: the table count in Step 8 for each release (read it from the live database).

## Related documents
- [Backup and restore](backup-restore.md) · [Backup key custody and restore test](backup-key-custody-and-restore-test.md) · [Disaster recovery](../09-operations/disaster-recovery.md) · [Release process](release-process.md)
