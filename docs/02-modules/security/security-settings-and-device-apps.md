---
doc_id: ERP-MOD-SEC-012
title: Security - Security settings, System Monitor and device apps
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Portal administrators, IT support, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: teams-app/manifest.json, mobile/lib/update/windows_updater.dart, mobile/lib/desktop/windows_shell.dart, mobile/lib/modules/hr/attendance.dart, backend/app/modules/organization/routes/security.py, backend/app/modules/organization/services/security.py, backend/app/modules/organization/routes/desktop_app.py, backend/app/modules/organization/services/desktop_app.py, backend/app/modules/organization/routes/mobile_app.py, backend/app/modules/organization/services/mobile_app.py, backend/app/modules/organization/models/mobile_app_release.py, backend/app/modules/organization/schemas/mobile_app.py, backend/app/modules/main/routes/basis.py, backend/app/modules/main/routes/grc.py, backend/app/core/jobs.py, backend/app/main.py, backend/app/modules/main/services/app_lock.py, backend/app/modules/main/routes/auth.py, frontend/src/app/dashboard/organization/security/page.tsx, frontend/src/app/dashboard/organization/monitor/page.tsx, frontend/src/app/dashboard/organization/mobile-app/page.tsx, frontend/src/app/dashboard/windows-app/page.tsx, frontend/src/components/shared/DesktopAppDownload.tsx, mobile/lib/update/app_updater.dart
---

# Security - Security settings, System Monitor and device apps

This document covers the Security & Sessions screen (session policy, live sessions, sign-in log), the System Monitor (background jobs, server errors, refused requests), and the distribution of the Windows and Android apps, including the version and update rules. Sign-in, token handling and the app password itself are in [authentication-and-sessions.md](authentication-and-sessions.md). The audit rows written by these screens are described in [audit-trail.md](audit-trail.md). Request-level protections are in [request-protection-and-headers.md](request-protection-and-headers.md). Access reviews and separation of duties, which share the System Monitor's denied-access list, are in [segregation-of-duties-and-access-reviews.md](segregation-of-duties-and-access-reviews.md).

Generated references: [Organization API](../../03-reference/api/organization.md), [Platform main API](../../03-reference/api/platform-main.md), [scheduled jobs](../../03-reference/scheduled-jobs.md), [notification events](../../03-reference/notification-events.md), [permissions](../../03-reference/permissions.md).

## 1. Screens and navigation

| Screen | Route | Gate | Source |
|---|---|---|---|
| Security & Sessions | `/dashboard/organization/security` | Organization › Security & Sessions tab (`security`, actions view and edit) | `frontend/src/components/organization/OrganizationNav.tsx:21`, `backend/app/core/permission_registry.py:71` |
| System Monitor | `/dashboard/organization/monitor` | Organization › System Monitor tab (`monitor`; view reads, edit re-runs a job) | `frontend/src/components/organization/OrganizationNav.tsx:25`, `backend/app/core/permission_registry.py:76` |
| Mobile App (administration) | `/dashboard/organization/mobile-app` | Portal admin only (menu entry marked admin only; the page requires the admin check) | `frontend/src/components/organization/OrganizationNav.tsx:28`, `frontend/src/app/dashboard/organization/mobile-app/page.tsx:63` |
| Windows app (download page) | `/dashboard/windows-app` | Any signed-in user | `frontend/src/app/dashboard/windows-app/page.tsx:63` |
| Android app (download page) | `/dashboard/app` | Linked from the Mobile App page; not described further here | `frontend/src/app/dashboard/organization/mobile-app/page.tsx:135` |

"Portal admin" means a user whose own role is `admin`. Being a Global Administrator of the Microsoft tenant grants nothing here (`backend/app/core/permission_registry.py:740` to `backend/app/core/permission_registry.py:743`).

## 2. Security & Sessions

The page states that sign-in uses Microsoft Entra ID, and that multi-factor authentication, password rules and account lockout are set in Entra, not in the portal. It also states that deactivating a user in Organization › Users blocks portal sign-in, and offers an "Open Entra admin" button (`frontend/src/app/dashboard/organization/security/page.tsx:148` to `frontend/src/app/dashboard/organization/security/page.tsx:154`, `backend/app/modules/organization/services/security.py:1` to `backend/app/modules/organization/services/security.py:7`).

### 2.1 Session policy settings

The settings are one record under the key `security` in the organization settings table (`backend/app/modules/organization/services/security.py:20`, `backend/app/modules/organization/services/security.py:47` to `backend/app/modules/organization/services/security.py:52`). Stored values override the defaults; unknown keys are ignored.

| Key | Label on screen | Default in code | Allowed range | Effect | Source |
|---|---|---|---|---|---|
| `access_token_minutes` | Access token (minutes) | The server setting `ACCESS_TOKEN_EXPIRE_MINUTES` | 5 to 120 | Lifetime of the page token before silent renewal | `backend/app/modules/organization/services/security.py:22`, `backend/app/modules/organization/services/security.py:35`, `backend/app/modules/main/routes/auth.py:375` to `backend/app/modules/main/routes/auth.py:378` |
| `refresh_token_days` | Stay signed in (days) | The server setting `REFRESH_TOKEN_EXPIRE_DAYS` | 1 to 30 | Lifetime of each session record | `backend/app/modules/organization/services/security.py:23`, `backend/app/modules/organization/services/security.py:36`, `backend/app/modules/organization/services/security.py:147` to `backend/app/modules/organization/services/security.py:148` |
| `idle_timeout_minutes` | Idle sign-out (minutes) | 0 (off) | 0 to 10080 | See 2.2 | `backend/app/modules/organization/services/security.py:24`, `backend/app/modules/organization/services/security.py:37` |
| `max_sessions_per_user` | Devices per user | 0 (unlimited) | 0 to 20 | A new sign-in revokes the oldest live sessions beyond the cap, with reason `limit` | `backend/app/modules/organization/services/security.py:25`, `backend/app/modules/organization/services/security.py:38`, `backend/app/modules/organization/services/security.py:130` to `backend/app/modules/organization/services/security.py:144` |
| `app_lock_enabled` | App password lock (On or Off) | On (true) | switch | Off means Microsoft sign-in alone opens the portal | `backend/app/modules/organization/services/security.py:30`, `backend/app/modules/organization/services/security.py:41` |
| `app_lock_idle_minutes` | Lock after idle (minutes) | 15 | 1 to 480 | No activity for this long locks the portal | `backend/app/modules/organization/services/security.py:26`, `backend/app/modules/organization/services/security.py:42` |
| `app_password_min_length` | Minimum length | 6 | 4 to 32 | Shortest app password allowed | `backend/app/modules/organization/services/security.py:27`, `backend/app/modules/organization/services/security.py:43` |

Validation. A value equal to the current value is skipped, so a server-environment value outside the range does not block saving the others. The request model declares each number as an optional whole number (`backend/app/modules/organization/routes/security.py:22` to `backend/app/modules/organization/routes/security.py:29`), so a value with a fraction (for example 5.5) or a text is rejected by the model with the generic 422 body "Validation error" before the service runs. A whole number outside its range is refused with status 422 and the text of its row plus " You entered <value>.". The range texts are: "Access token lifetime must be 5–120 minutes.", "Session lifetime must be 1–30 days.", "Idle timeout must be 0 (off) up to 10080 minutes (7 days).", "Concurrent sessions must be 0 (unlimited) up to 20.", "App lock after idle must be 1–480 minutes.", "App password minimum length must be 4–32 characters." (`backend/app/modules/organization/services/security.py:21` to `backend/app/modules/organization/services/security.py:28`, `backend/app/modules/organization/services/security.py:57` to `backend/app/modules/organization/services/security.py:70`).

A save that changes values writes one audit row (`security_settings`, `updated`) whose summary lists each key as "old → new" (`backend/app/modules/organization/services/security.py:78` to `backend/app/modules/organization/services/security.py:84`). Controls of the form (edit tick only): a sticky bar with the text "Unsaved changes" when a value differs from the saved one, a "Discard" button that restores the saved values, and a "Save policy" button that is disabled until something changed (`frontend/src/app/dashboard/organization/security/page.tsx:184` to `frontend/src/app/dashboard/organization/security/page.tsx:190`). Without the edit tick the fields are disabled. On success the screen shows "Security settings saved. New lifetimes apply from each user’s next sign-in or token refresh." (`frontend/src/app/dashboard/organization/security/page.tsx:90`).

### 2.2 How the settings are applied

- Session lifetime and the device cap apply when a session record is created, at sign-in and at every refresh rotation (`backend/app/modules/main/routes/auth.py:332` to `backend/app/modules/main/routes/auth.py:352`).
- Each refresh revokes the old session (reason `rotated`) and creates a new session row (`backend/app/modules/main/routes/auth.py:964` to `backend/app/modules/main/routes/auth.py:970`).
- Idle sign-out measures the time since the current session row was created (`backend/app/modules/organization/services/security.py:151` to `backend/app/modules/organization/services/security.py:158`). Because every refresh creates a new row, the measure is the time since the last refresh, not since the last user action. The refresh endpoint ends such a session with reason `idle` and the message "Signed out after inactivity — sign in again." The session check used by token validation also treats an idle session as invalid (`backend/app/modules/main/routes/auth.py:181`, `backend/app/modules/main/routes/auth.py:953` to `backend/app/modules/main/routes/auth.py:956`).
- The app-password lock values are read by the app lock service. The constants of that service are 5 wrong tries, a 15-minute lock-out, a temporary password valid 15 minutes, and a 120-second pause before a self-service resend (`backend/app/modules/main/services/app_lock.py:35` to `backend/app/modules/main/services/app_lock.py:38`). Details of the lock are in [authentication-and-sessions.md](authentication-and-sessions.md).

### 2.3 Live sessions

A table of sessions that are not revoked and not expired, newest first, at most 500, optionally for one user (`backend/app/modules/organization/routes/security.py:54` to `backend/app/modules/organization/routes/security.py:63`). Columns on screen: User, Device (browser and operating system derived from the user agent text), IP address, Signed in / renewed, Expires, App lock (Unlocked, Resetting or Locked), and the actions (`frontend/src/app/dashboard/organization/security/page.tsx:196` to `frontend/src/app/dashboard/organization/security/page.tsx:207`). Because rotation creates a new row, "Signed in / renewed" is the creation time of the current row.

With the edit tick the row offers three actions.

| Action | Confirm dialog | Effect | Source |
|---|---|---|---|
| Sign out | "Sign out this session?" - "<user> will be signed out on <device> at their next request." | Revokes that session with reason `admin` and writes a `session_revoked` row "<admin> signed out <user> on one device" | `frontend/src/app/dashboard/organization/security/page.tsx:138` to `frontend/src/app/dashboard/organization/security/page.tsx:140`, `backend/app/modules/organization/routes/security.py:66` to `backend/app/modules/organization/routes/security.py:78` |
| Everywhere | "Sign out everywhere?" - "Sign <user> out of every device and browser?" | Revokes every session row of the user whose revoke time is empty, which includes rows that have already expired, and writes "<admin> signed out <user> everywhere (<n> session(s))"; the count in that text and in the success dialog therefore includes expired rows. The dialog says "<user> was signed out of <n> session(s). They stay signed out until they sign in again." (`frontend/src/app/dashboard/organization/security/page.tsx:105`) | `frontend/src/app/dashboard/organization/security/page.tsx:141` to `frontend/src/app/dashboard/organization/security/page.tsx:143`, `backend/app/modules/organization/routes/security.py:81` to `backend/app/modules/organization/routes/security.py:94` |
| Reset app password | "Email a temporary app password?" - the user gets a one-time temporary password by email, valid 15 minutes; the admin does not see it; the current app password keeps working until changed | Calls the app lock service to send the password; the success dialog gives the address | `frontend/src/app/dashboard/organization/security/page.tsx:144` to `frontend/src/app/dashboard/organization/security/page.tsx:146`, `backend/app/modules/organization/routes/security.py:97` to `backend/app/modules/organization/routes/security.py:105` |

The revoked session ends at the holder's next request because the access token carries the session id, which is checked on each request (`backend/app/modules/main/routes/auth.py:369` to `backend/app/modules/main/routes/auth.py:373`). Errors: "Session not found — it may have ended already. Reload the list." (404) and "User not found." (404) (`backend/app/modules/organization/routes/security.py:70`, `backend/app/modules/organization/routes/security.py:85`).

### 2.4 Sign-in activity

A table of audit rows of type `login`, newest first, default 200 and at most 1000 rows, with an option to show blocked sign-ins only (`backend/app/modules/organization/routes/security.py:108` to `backend/app/modules/organization/routes/security.py:120`). The page requests 1000 (`frontend/src/app/dashboard/organization/security/page.tsx:76`). Event labels: `login` "Signed in", `login_failed` "Blocked", `logout` "Signed out", `session_revoked` "Signed out by admin" (`frontend/src/app/dashboard/organization/security/page.tsx:28`). Columns: When, Event, Details, IP address, Device. Empty text: "No sign-in events recorded yet."

The endpoint returns every audit row of type `login`, not only sign-ins. The app lock service also writes `login` rows with the actions `app_password_set`, `app_password_lockout`, `app_password_temp_used` and `app_password_temp_sent` (`backend/app/modules/main/services/app_lock.py:88` to `backend/app/modules/main/services/app_lock.py:91`, `backend/app/modules/main/services/app_lock.py:201`, `backend/app/modules/main/services/app_lock.py:210`, `backend/app/modules/main/services/app_lock.py:228`, `backend/app/modules/main/services/app_lock.py:265`). The page has labels only for the four events above, so these rows show the raw action text in the Event column, and "Show blocked only" (which filters on `login_failed`) hides them (`backend/app/modules/organization/routes/security.py:111` to `backend/app/modules/organization/routes/security.py:120`, `frontend/src/app/dashboard/organization/security/page.tsx:244`).

Reasons written for a blocked sign-in in the sign-in routes: "Microsoft returned no email address", "not a company account", "employee exited in HR", "account deactivated" (for both the web and the Teams channel, channel text "web" or "teams") (`backend/app/modules/main/routes/auth.py:521`, `backend/app/modules/main/routes/auth.py:527`, `backend/app/modules/main/routes/auth.py:552`, `backend/app/modules/main/routes/auth.py:598`, `backend/app/modules/main/routes/auth.py:766`, `backend/app/modules/main/routes/auth.py:784`, `backend/app/modules/main/routes/auth.py:788`). The write is best effort; a failure is rolled back silently and never blocks the sign-in (`backend/app/modules/organization/services/security.py:98` to `backend/app/modules/organization/services/security.py:115`).

### 2.5 Endpoints

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/api/v1/organization/security/settings` | `security` view | Returns `values` and `defaults` | `backend/app/modules/organization/routes/security.py:32` to `backend/app/modules/organization/routes/security.py:34` |
| PUT `/api/v1/organization/security/settings` | `security` edit | Saves the fields of the payload model (all optional; null ignored) | `backend/app/modules/organization/routes/security.py:22` to `backend/app/modules/organization/routes/security.py:41` |
| GET `/api/v1/organization/security/sessions` | `security` view | Live sessions, optional `user_id` | `backend/app/modules/organization/routes/security.py:54` |
| POST `/api/v1/organization/security/sessions/{session_id}/revoke` | `security` edit | Revoke one session | `backend/app/modules/organization/routes/security.py:66` |
| POST `/api/v1/organization/security/users/{user_id}/revoke-all` | `security` edit | Revoke every live session of a user | `backend/app/modules/organization/routes/security.py:81` |
| POST `/api/v1/organization/security/users/{user_id}/app-password-reset` | `security` edit | Email a temporary app password | `backend/app/modules/organization/routes/security.py:97` |
| GET `/api/v1/organization/security/sign-ins` | `security` view | Sign-in events, `user_id`, `failed_only`, `limit` | `backend/app/modules/organization/routes/security.py:108` |

The session list response contains the user name and email, creation, last used, expiry and revoke times, the revoke reason, IP address, user agent and app lock state; no token value (`backend/app/modules/organization/routes/security.py:44` to `backend/app/modules/organization/routes/security.py:51`).

## 3. System Monitor

Title "System Monitor". Tabs: "Background jobs", "System errors", "Denied access". The two log tabs share a period filter: Last 24 hours, Last 7 days (default), Last 30 days, Last 90 days (`frontend/src/app/dashboard/organization/monitor/page.tsx:28`, `frontend/src/app/dashboard/organization/monitor/page.tsx:119` to `frontend/src/app/dashboard/organization/monitor/page.tsx:127`). The view tick opens the page; the edit tick shows the re-run button (`frontend/src/app/dashboard/organization/monitor/page.tsx:50` to `frontend/src/app/dashboard/organization/monitor/page.tsx:52`).

### 3.1 Background jobs

The table lists every job registered with the scheduler or with the job table: Job (label and id), Schedule, Next run, Last run with status, Result, Fails (7d), and an action. A row opens the run history (up to 50 runs by default, 500 at most) (`frontend/src/app/dashboard/organization/monitor/page.tsx:133` to `frontend/src/app/dashboard/organization/monitor/page.tsx:152`, `backend/app/modules/main/routes/basis.py:36` to `backend/app/modules/main/routes/basis.py:53`). The run-history popup has the columns Started, Status, Duration, Rows, By and Result / error, and the empty text "No runs recorded yet." (`frontend/src/app/dashboard/organization/monitor/page.tsx:234` to `frontend/src/app/dashboard/organization/monitor/page.tsx:236`). Run status values: `success`, `failed`, `running`, `skipped` (`frontend/src/app/dashboard/organization/monitor/page.tsx:26`).

Run tracking. Every scheduled job is wrapped so that each run is stored with start, end, duration, row count, result summary and error. A run is marked failed when the function raises, or when ERROR records were logged on its thread during the run (`backend/app/core/jobs.py:98` to `backend/app/core/jobs.py:157`). On PostgreSQL an advisory lock per job makes a second worker skip a run already in progress, recorded as `skipped` with the text "Skipped — the previous run of this job is still in progress." (`backend/app/core/jobs.py:10`, `backend/app/core/jobs.py:84` to `backend/app/core/jobs.py:122`). A job that fails twice in a row sends the bell notification "Background job failing" ("'<label>' failed twice in a row. Open Organization › System Monitor › Background jobs for the error.", type `job_failed`) to every active user whose role is `admin` (`backend/app/core/jobs.py:166` to `backend/app/core/jobs.py:180`).

Missed runs. Each job has a one-hour misfire grace, coalescing and one instance at a time. On start-up, a job that was due in the last hour and has no run since is run once, 60 seconds after start (`backend/app/core/jobs.py:24`, `backend/app/core/jobs.py:208` to `backend/app/core/jobs.py:274`).

Re-run from the screen. A job can be re-run only when it is marked idempotent in the job table. The button "Run now" opens "Run this job now?" - "'<label>' runs once more now. It is safe to repeat — reminders already sent today are not sent again." After the start the screen says "'<label>' started. Its run appears in the history when it finishes." Other jobs show "Scheduled only" with the tip "Not safe to repeat by hand — it runs at its next scheduled time" (`frontend/src/app/dashboard/organization/monitor/page.tsx:91` to `frontend/src/app/dashboard/organization/monitor/page.tsx:98`, `frontend/src/app/dashboard/organization/monitor/page.tsx:111` to `frontend/src/app/dashboard/organization/monitor/page.tsx:113`, `frontend/src/app/dashboard/organization/monitor/page.tsx:145` to `frontend/src/app/dashboard/organization/monitor/page.tsx:147`). The route answers 202 and starts the job on a background thread, after writing the audit row "<name> started background job '<label>' by hand" (`backend/app/modules/main/routes/basis.py:56` to `backend/app/modules/main/routes/basis.py:74`, `backend/app/core/jobs.py:297` to `backend/app/core/jobs.py:302`). Refusals:

| Status | Message | Source |
|---|---|---|
| 404 | "No background job '<id>' is registered on this server." | `backend/app/modules/main/routes/basis.py:60` |
| 409 | "'<label>' is not safe to re-run by hand (a second run could create duplicate records). It runs again at its next scheduled time." | `backend/app/modules/main/routes/basis.py:62` to `backend/app/modules/main/routes/basis.py:66` |
| 409 | "This job is running right now — wait for it to finish, then re-run if needed." | `backend/app/modules/main/routes/basis.py:68` |

Jobs with a label in the job table (`backend/app/core/jobs.py:26` to `backend/app/core/jobs.py:44`, the attendance job at `backend/app/core/jobs.py:32`):

| Job id | Label | Re-run allowed |
|---|---|---|
| `approval_escalations` | Approval escalations | Yes |
| `activity_followup_reminders` | CRM follow-up reminders | Yes |
| `po_overdue_reminders` | PO overdue reminders | Yes |
| `rfq_reminders` | RFQ quote reminders | Yes |
| `hr_reminders` | HR reminders | Yes |
| `hr_attendance_close_days` | Attendance: judge finished days | Yes |
| `pm_reminders` | Project task reminders | Yes |
| `design_reminders` | Design reminders | Yes |
| `store_jobwork_reminders` | Job work reminders | Yes |
| `quality_reminders` | Quality reminders | Yes |
| `maintenance_pm_scheduler` | Maintenance PM work-order generator | No |
| `maintenance_amc_reminders` | AMC / warranty reminders | Yes |
| `azure_user_sync` | Microsoft Entra user sync | Yes |
| `access_governance_daily` | Access expiry + review reminders | Yes |
| `basis_log_prune` | Prune job runs, errors, denials > 90 days | Yes |
| `rnd_review_reminders` | R&D requirement review reminders | Yes |
| `rnd_task_reminders` | R&D task due / overdue reminders | Yes |

The schedules are in `backend/app/main.py` (for example `approval_escalations` at minute 5 of every hour, `hr_attendance_close_days` at minute 20 of every hour (`backend/app/main.py:987` to `backend/app/main.py:992`), `azure_user_sync` at 02:00; `backend/app/main.py:935` to `backend/app/main.py:1066`) and the two governance jobs in `backend/app/core/jobs.py:213` to `backend/app/core/jobs.py:215` (`access_governance_daily` at 00:30, `basis_log_prune` at 01:15). The complete generated list is [scheduled jobs](../../03-reference/scheduled-jobs.md). Jobs registered in `main.py` that have no entry in the job table (for example `hr_lifecycle_apply`, `gauge_calibration_reminders`, `erp_sla_reminders`, `accounts_bank_guarantee_reminders`, `erp_contract_scheduler`, `accounts_collection_reminders`) are listed with their id as label and are shown as "Scheduled only" (`backend/app/main.py:973`, `backend/app/main.py:1015`, `backend/app/main.py:1021`, `backend/app/main.py:1039`, `backend/app/main.py:1045`, `backend/app/main.py:1054`, `backend/app/core/jobs.py:290` to `backend/app/core/jobs.py:293`). When no scheduler has started the screen shows "No jobs are registered on this server (the scheduler may not have started)."

### 3.2 System errors

Search by reference, message or exception, with a "Most frequent" strip. The summary endpoint returns up to 50 groups of method, path and exception type (`backend/app/modules/main/routes/basis.py:113`); the screen shows the first 8 (`frontend/src/app/dashboard/organization/monitor/page.tsx:162`). Empty text: "No server errors in this period." (`frontend/src/app/dashboard/organization/monitor/page.tsx:178`). A row opens a popup "Error <reference>" with the request, query string, user, IP address, exception, message and the full stack trace (`frontend/src/app/dashboard/organization/monitor/page.tsx:156` to `frontend/src/app/dashboard/organization/monitor/page.tsx:192`, `frontend/src/app/dashboard/organization/monitor/page.tsx:249` to `frontend/src/app/dashboard/organization/monitor/page.tsx:256`). The reference is a random UUID (`backend/app/modules/main/services/basis_log.py:105` to `backend/app/modules/main/services/basis_log.py:106`) and is the same one the user sees in the 500 message (see [request-protection-and-headers.md](request-protection-and-headers.md) section 14.2).

| Endpoint | Permission | Notes | Source |
|---|---|---|---|
| GET `/api/v1/organization/monitor/errors` | `monitor` view | `days` clamped to 1 to 90, optional `path`, `user_id`, `q`; `limit` default 200, at most 1000; the message is cut to 500 characters in the list | `backend/app/modules/main/routes/basis.py:77` to `backend/app/modules/main/routes/basis.py:104` |
| GET `/api/v1/organization/monitor/errors/summary` | `monitor` view | Up to 50 most frequent groups | `backend/app/modules/main/routes/basis.py:107` to `backend/app/modules/main/routes/basis.py:113` |
| GET `/api/v1/organization/monitor/errors/{error_ref}` | `monitor` view | Full detail. 404 text: "No error with reference '<reference>' — check the reference the user sent (it looks like 1b2c3d4e-…), or it may be older than 90 days and pruned." | `backend/app/modules/main/routes/basis.py:116` to `backend/app/modules/main/routes/basis.py:121` |
| GET `/api/v1/organization/monitor/jobs`, `/jobs/{job_id}/runs`, POST `/jobs/{job_id}/run` | `monitor` view; the POST needs edit | Section 3.1 | `backend/app/modules/main/routes/basis.py:36`, `backend/app/modules/main/routes/basis.py:49`, `backend/app/modules/main/routes/basis.py:56` |

### 3.3 Denied access

The list of refused requests (403). Summary buttons "Most refused permissions" filter the list; the endpoint returns up to 100 keys but the screen shows the first 12 (`backend/app/modules/main/routes/grc.py:335`, `frontend/src/app/dashboard/organization/monitor/page.tsx:200`); the table shows When, User ("Not signed in" when none), Missing permission (in words; "Record-level rule" when the refusal had no permission key, with the detail text), Request, Times, and "Fix: a role that grants it" (the roles that grant the key) (`frontend/src/app/dashboard/organization/monitor/page.tsx:194` to `frontend/src/app/dashboard/organization/monitor/page.tsx:228`). Empty texts: "Nothing was refused in this period." and "No denied requests."

| Endpoint | Permission | Notes | Source |
|---|---|---|---|
| GET `/api/v1/organization/grc/denials` | `monitor` view | `days` 1 to 90, optional `user_id`, `permission`; `limit` default 300, at most 1000 | `backend/app/modules/main/routes/grc.py:297` to `backend/app/modules/main/routes/grc.py:319` |
| GET `/api/v1/organization/grc/denials/summary` | `monitor` view | Up to 100 permission keys with counts (repeat counts summed) and the number of users | `backend/app/modules/main/routes/grc.py:322` to `backend/app/modules/main/routes/grc.py:335` |

How the rows are written and kept is in [audit-trail.md](audit-trail.md) section 6.

## 4. Windows app

The Windows app is an Electron shell that opens the live portal, so a new installer is needed only when the shell itself changes. One installer is kept; uploading a new one replaces the old (`backend/app/modules/organization/services/desktop_app.py:1` to `backend/app/modules/organization/services/desktop_app.py:18`).

### 4.1 Routes

| Method and path | Who | Purpose | Source |
|---|---|---|---|
| GET `/api/v1/desktop-app` | Any signed-in user | Version, file name, size, release time, uploader name, or `available: false` | `backend/app/modules/organization/routes/desktop_app.py:33` to `backend/app/modules/organization/routes/desktop_app.py:35`, `backend/app/modules/organization/services/desktop_app.py:62` to `backend/app/modules/organization/services/desktop_app.py:67` |
| GET `/api/v1/desktop-app/download-link` | Any signed-in user | A short-lived link (about one hour) straight to the file in SharePoint | `backend/app/modules/organization/routes/desktop_app.py:38` to `backend/app/modules/organization/routes/desktop_app.py:41` |
| POST `/api/v1/desktop-app/upload-session` | Portal admin | Checks the file description and opens the SharePoint upload session | `backend/app/modules/organization/routes/desktop_app.py:44` to `backend/app/modules/organization/routes/desktop_app.py:46` |
| POST `/api/v1/desktop-app/complete` | Portal admin | Checks the stored file and publishes it | `backend/app/modules/organization/routes/desktop_app.py:49` to `backend/app/modules/organization/routes/desktop_app.py:51` |

The non-admin refusal text is "Only the portal admin can upload the Windows app." (`backend/app/modules/organization/routes/desktop_app.py:18`).

### 4.2 Upload rules

The browser sends the file straight to SharePoint (about 100 MB), not through the API (`backend/app/modules/organization/services/desktop_app.py:10` to `backend/app/modules/organization/services/desktop_app.py:13`).

| Check | Rule and message | Source |
|---|---|---|
| Version | Matches a letter or digit, then up to 29 letters, digits, `.`, `_`, `+`, `-`. 422 "Version must be like 1.0.2 (letters, digits, dot, dash; up to 30)." | `backend/app/modules/organization/services/desktop_app.py:41`, `backend/app/modules/organization/services/desktop_app.py:70` to `backend/app/modules/organization/services/desktop_app.py:74` |
| Extension | Must end in `.exe`. 422 "'<name>' is not a Windows installer. Choose the Setup .exe made by the desktop app build (desktop/dist)." | `backend/app/modules/organization/services/desktop_app.py:80` to `backend/app/modules/organization/services/desktop_app.py:82` |
| Empty | 422 "'<name>' is empty. Choose the Setup .exe from the desktop app build." | `backend/app/modules/organization/services/desktop_app.py:83` to `backend/app/modules/organization/services/desktop_app.py:84` |
| Size | At most 500 MB. 413 "'<name>' is <n> MB; the limit is 500 MB. Upload the Setup .exe, not a zip of the build folder." | `backend/app/modules/organization/services/desktop_app.py:39`, `backend/app/modules/organization/services/desktop_app.py:85` to `backend/app/modules/organization/services/desktop_app.py:87` |
| Stored name | `PremnathrailPortal-Setup-<version>.exe` in the folder `<SHAREPOINT_FOLDER or ERP-media>/Desktop App/Windows` | `backend/app/modules/organization/services/desktop_app.py:44` to `backend/app/modules/organization/services/desktop_app.py:45`, `backend/app/modules/organization/services/desktop_app.py:88` |
| Storage not configured | 503 "The portal's SharePoint storage is not set up, so the Windows app file can't be stored or downloaded. Ask IT to set SHAREPOINT_SITE_ID for the portal, then try again." | `backend/app/modules/organization/services/desktop_app.py:48` to `backend/app/modules/organization/services/desktop_app.py:54` |
| Check on completion | The stored item must be in the Windows app folder, end in `.exe`, have a size above zero, and its first two bytes must be `MZ`. Otherwise the file is deleted from SharePoint and the route answers 422 "The uploaded file was removed: <problem>. Choose the Setup .exe made by the desktop app build and upload it again." with problems "it is not in the Windows app folder", "it is not a Windows installer (.exe)", "it is not a real Windows program (it may be a renamed file)" | `backend/app/modules/organization/services/desktop_app.py:98` to `backend/app/modules/organization/services/desktop_app.py:111` |
| Publish | The details (version, name, size, path, item id, time, uploader, and the file's entity tag) are stored as the organization setting `desktop_app_installer`; an audit row "<name> published Windows app <version> (<n> MB), replacing <old>" is written; the previous file is deleted, a failure to delete only logs a warning | `backend/app/modules/organization/services/desktop_app.py:38`, `backend/app/modules/organization/services/desktop_app.py:113` to `backend/app/modules/organization/services/desktop_app.py:139` |

The check on completion verifies only the `MZ` header; it does not verify a code-signing signature.

### 4.3 Download rules

The download link is created only for a signed-in user. For an installer published with an entity tag, the link is handed out only when the file's current tag in SharePoint equals the stored one; if the file was changed after publishing the route answers 409 "The Windows app file in SharePoint was changed after the portal admin published it, so it is not handed out. Ask the portal admin to upload the Setup .exe again on the Windows app page." The tag pins the exact file that was checked, because the Windows app updates itself from this link. An installer published before tags existed is served by path as before. With no installer the answer is 404 "The Windows app hasn't been uploaded yet. Ask the portal admin to upload it." (`backend/app/modules/organization/services/desktop_app.py:117` to `backend/app/modules/organization/services/desktop_app.py:119`, `backend/app/modules/organization/services/desktop_app.py:142` to `backend/app/modules/organization/services/desktop_app.py:157`).

### 4.4 Screens

- Profile menu line "Windows app": shows "Version <v> · <size>" or "Not uploaded yet", with a Download button, or an Upload button for the admin when nothing is uploaded; hidden inside the Windows app itself (`frontend/src/components/shared/DesktopAppDownload.tsx:40` to `frontend/src/components/shared/DesktopAppDownload.tsx:70`).
- Upload popup "Upload Windows app" (admin): installer file (`.exe` only, up to 500 MB), version (taken from the file name when empty). Messages: "Choose the Setup .exe file from the desktop app build (desktop/dist)." and "Fill in the version, e.g. 1.0.2 — it is in the file name and in desktop/package.json." (`frontend/src/components/shared/DesktopAppDownload.tsx:96` to `frontend/src/components/shared/DesktopAppDownload.tsx:121`).
- Page "Premnathrail Portal for Windows": the latest version, release date and size, a "Download for Windows" button, install steps in three phases (Download; Allow the download (browser warning); Install) with screenshots, and a "Good to know" list. When nothing is uploaded it says "The Windows app is not uploaded yet" and offers the admin an "Upload Windows app" button. Inside the app it says "You are already using the Windows app. Nothing to install." (`frontend/src/app/dashboard/windows-app/page.tsx:34` to `frontend/src/app/dashboard/windows-app/page.tsx:57`, `frontend/src/app/dashboard/windows-app/page.tsx:120` to `frontend/src/app/dashboard/windows-app/page.tsx:145`).

Attendance check-in inside the Windows app is switched off. On My Attendance, when the page runs inside the Windows app (the app bridge or an Electron user agent) and the app does not report that it can read location (`locationReady`, absent in every build so far), the Check in / Check out button is shown disabled with the tip "Check in from your phone", and a notice reads "Attendance can't be marked from the Windows app yet." followed by the instruction to check in from a phone browser, Teams on the phone or the Android app (`frontend/src/components/erp/desktopNotifications.ts:40`, `:47`, `frontend/src/app/dashboard/hr/me/attendance/page.tsx`). Browsers and Teams are unaffected; the server does not enforce this, it is a screen rule only.

The page tells users to choose "Keep" and "Keep anyway" in the browser and "More info" then "Run anyway" in Windows, because the app is not publicly known to Windows (`frontend/src/app/dashboard/windows-app/page.tsx:44` to `frontend/src/app/dashboard/windows-app/page.tsx:46`, `frontend/src/app/dashboard/windows-app/page.tsx:190`). No version gate for the Windows app exists in the backend: the app opens the live portal, and no minimum version is checked.

### 4.5 The native Windows build and its self-update

The tree also holds a native Windows build of the Flutter app (`mobile/windows`, window and tray behaviour in `mobile/lib/desktop/windows_shell.dart`), named in the message of the release commit `66df6354` (2026-12-07, "Windows desktop app + mobile web-style redesign"). It reads the same two routes of section 4.1 and updates itself from the installer the portal admin published (`mobile/lib/update/windows_updater.dart:17` to `mobile/lib/update/windows_updater.dart:27`). verify: whether users receive this build or the Electron shell of `desktop/` (section 4 intro); both exist at HEAD, and the admin upload screen, its messages and the stored file name still speak of the `desktop/dist` installer.

| Rule | Behaviour | Source |
|---|---|---|
| When it checks | 2 minutes after start, then every 3 hours, only while someone is signed in and the app lock is not showing; the profile card row "App update" also checks on tap | `mobile/lib/update/windows_updater.dart:32` to `mobile/lib/update/windows_updater.dart:33`, `:61` to `:72` |
| Newer version | Compares up to three numeric parts of the published version with the installed one ("2.1.0" is newer than "2.0.9") | `mobile/lib/update/windows_updater.dart:163` |
| Download checks | The link must be https on a SharePoint host, otherwise "The update link is not a SharePoint address, so it was not downloaded. Tell your admin."; the size must equal the size the server recorded, otherwise the file is deleted ("The update download was incomplete or changed (size differs), so it was not installed. It will be tried again later."); the first two bytes must be `MZ`, otherwise "The update download is not a Windows program, so it was not installed. Tell your admin." | `mobile/lib/update/windows_updater.dart:92` to `:94`, `:119` to `:127` |
| Before install | A SHA-256 is taken after the download and compared again immediately before the installer runs; a changed file is dropped with "The downloaded update changed on disk, so it was not installed. It will be downloaded again." | `mobile/lib/update/windows_updater.dart:128`, `:140` to `:145` |
| Install | The row shows "Version <v> ready - restart to update"; restart runs the installer silently and opens the app again, and Quit installs it silently without reopening | `mobile/lib/update/windows_updater.dart:24` to `:27`, `:147`, `:197` |
| Window and tray | One copy only; closing the window hides it to the tray; Start with Windows is on by default once; new bell items show as Windows notifications (only a count while the app lock is on) | `mobile/lib/desktop/windows_shell.dart:22` to `:33` |
| Location on My Attendance | The native app code reads the PC's location through Windows' Location service and gives plain messages when Location is off or denied | `mobile/lib/modules/hr/attendance.dart:305` to `:343` |

The server checks of section 4.3 (entity tag, SharePoint link) apply to this build as to any other client, and there is still no backend minimum-version gate. verify: commit `e7645f55` switched Check in and Check out off in the Windows app; the web page does this (section 4.4), but `mobile/lib/modules/hr/attendance.dart` still carries a Windows location reader. Whether the native build also blocks the button was not traced.

## 5. Android app releases

### 5.1 Data

Table `mobile_app_releases`: version name, version code (unique), notes, `required`, `min_supported_version_code`, `is_active`, file name, size, SHA-256, SharePoint path and item id, uploader, release time (`backend/app/modules/organization/models/mobile_app_release.py:21` to `backend/app/modules/organization/models/mobile_app_release.py:44`). The file itself is stored in SharePoint under `<SHAREPOINT_FOLDER or ERP-media>/Mobile App/Android/<version code>` (`backend/app/modules/organization/services/mobile_app.py:75` to `backend/app/modules/organization/services/mobile_app.py:76`, `backend/app/modules/organization/services/mobile_app.py:274`).

### 5.2 Routes

| Method and path | Who | Purpose | Source |
|---|---|---|---|
| GET `/api/v1/mobile-app/latest` | Any signed-in user | The highest-version-code active release (id, names, code, notes, required, minimum supported code, size, SHA-256, release time, download path). 404 "No app version has been published yet." when none | `backend/app/modules/organization/routes/mobile_app.py:61` to `backend/app/modules/organization/routes/mobile_app.py:66`, `backend/app/modules/organization/services/mobile_app.py:60`, `backend/app/modules/organization/services/mobile_app.py:101` to `backend/app/modules/organization/services/mobile_app.py:122` |
| GET `/api/v1/mobile-app/releases/{release_id}/download` | Any signed-in user; a withdrawn release only for admins | Redirects (307, no-store) to a short-lived SharePoint link; if no link is available, streams the file in chunks | `backend/app/modules/organization/routes/mobile_app.py:69` to `backend/app/modules/organization/routes/mobile_app.py:79`, `backend/app/modules/organization/services/mobile_app.py:422` to `backend/app/modules/organization/services/mobile_app.py:441` |
| GET `/api/v1/mobile-app/releases` | Portal admin | All releases by version code | `backend/app/modules/organization/routes/mobile_app.py:82` to `backend/app/modules/organization/routes/mobile_app.py:84` |
| POST `/api/v1/mobile-app/releases` | Portal admin | Publish (multipart: file, `version_name`, `version_code`, `notes`, `required`, `min_supported_version_code`); status 201 | `backend/app/modules/organization/routes/mobile_app.py:87` to `backend/app/modules/organization/routes/mobile_app.py:102` |
| PATCH `/api/v1/mobile-app/releases/{release_id}` | Portal admin | Change notes, `required`, `is_active`, `min_supported_version_code` only | `backend/app/modules/organization/routes/mobile_app.py:105` to `backend/app/modules/organization/routes/mobile_app.py:111`, `backend/app/modules/organization/schemas/mobile_app.py:9` to `backend/app/modules/organization/schemas/mobile_app.py:17` |
| DELETE `/api/v1/mobile-app/releases/{release_id}` | Portal admin | Delete the file from SharePoint and the record | `backend/app/modules/organization/routes/mobile_app.py:114` to `backend/app/modules/organization/routes/mobile_app.py:117` |

Admin refusal: 403 "Only a portal admin can publish or change mobile app versions. Ask a portal admin to do it, or to give you the admin role." (`backend/app/modules/organization/routes/mobile_app.py:51` to `backend/app/modules/organization/routes/mobile_app.py:58`). Withdrawn release for a non-admin: 404 "App version #<id> is not available any more. Download the latest version instead." (`backend/app/modules/organization/routes/mobile_app.py:72` to `backend/app/modules/organization/routes/mobile_app.py:77`). Unknown id: 404 "App version #<id> does not exist (it may have been deleted). Refresh the list." (`backend/app/modules/organization/services/mobile_app.py:148` to `backend/app/modules/organization/services/mobile_app.py:155`).

### 5.3 Publish rules

| Rule | Message and limit | Source |
|---|---|---|
| Version name | Letters, digits, `.`, `_`, `+`, `-`, no spaces, 1 to 50 characters, starting with a letter or digit. 422 "Version name '<name>' is not valid. Use up to 50 letters, digits, dots, dashes, underscores or + with no spaces, e.g. 1.4.0." | `backend/app/modules/organization/services/mobile_app.py:59`, `backend/app/modules/organization/services/mobile_app.py:193` to `backend/app/modules/organization/services/mobile_app.py:201` |
| Version code | A whole number of 1 or more (422 "Version code must be a whole number of 1 or more (got <n>). Use the versionCode from the app build."), and higher than the highest published (409 "Version code <n> is not higher than the latest published version (<h>). Use <h+1> or higher."). The same 409 is returned when two admins publish the same code at once (database unique index) | `backend/app/modules/organization/services/mobile_app.py:166` to `backend/app/modules/organization/services/mobile_app.py:179`, `backend/app/modules/organization/services/mobile_app.py:295` to `backend/app/modules/organization/services/mobile_app.py:304` |
| Minimum supported code | Between 1 and the release's own code. 422 "Oldest version still allowed (<n>) must be between 1 and this version's code (<code>). Enter a version code in that range, or leave it empty." | `backend/app/modules/organization/services/mobile_app.py:182` to `backend/app/modules/organization/services/mobile_app.py:190` |
| Notes | At most 5000 characters. 422 "What's new is <n> characters; the limit is 5000. Shorten the notes." | `backend/app/modules/organization/services/mobile_app.py:264` to `backend/app/modules/organization/services/mobile_app.py:269` |
| File type | Name must end `.apk` (422 "'<name>' is not an Android app file. Choose the .apk file from the app build."); the first four bytes must be the ZIP signature (422 "'<name>' is not a real Android app file (it does not start like an APK). Choose the .apk produced by the app build, not a renamed file."); not empty (422 "'<name>' is empty. Choose the .apk file from the app build."); unreadable (400 "Could not read '<name>'. Choose the file again and retry.") | `backend/app/modules/organization/services/mobile_app.py:204` to `backend/app/modules/organization/services/mobile_app.py:234` |
| File size | At most 250 MB. The file check answers 413 "'<name>' is <n> MB; the limit for an app file is 250 MB. Build a smaller APK (release build, split per CPU type) and upload that." (service text, with the file name). The whole request is refused before it is read when `Content-Length` exceeds 260 MB, with 413 "The upload is <n> MB; the limit for an app file is 250 MB. Build a smaller APK (release build, split per CPU type) and upload that." (route text, without the file name) | `backend/app/modules/organization/services/mobile_app.py:47`, `backend/app/modules/organization/services/mobile_app.py:49`, `backend/app/modules/organization/services/mobile_app.py:226`, `backend/app/modules/organization/routes/mobile_app.py:25` to `backend/app/modules/organization/routes/mobile_app.py:45` |
| Integrity | The server computes the SHA-256 of the file in chunks and stores it | `backend/app/modules/organization/services/mobile_app.py:235` to `backend/app/modules/organization/services/mobile_app.py:243` |
| Storage | SharePoint not configured: 503 (same wording as the Windows app, for "app files"); SharePoint refuses: 502 "SharePoint did not accept the file. Try again in a few minutes; if it keeps failing, ask IT to check the ERP SharePoint connection." | `backend/app/modules/organization/services/mobile_app.py:87` to `backend/app/modules/organization/services/mobile_app.py:94`, `backend/app/modules/organization/services/mobile_app.py:275` to `backend/app/modules/organization/services/mobile_app.py:283` |
| Audit | Publish: "<name> published app version <v> (code <c>)" plus ", update required" when required. Change: "<name> changed app version <v>: <list>". Delete: "<name> deleted app version <v> (code <c>)" | `backend/app/modules/organization/services/mobile_app.py:305` to `backend/app/modules/organization/services/mobile_app.py:307`, `backend/app/modules/organization/services/mobile_app.py:333` to `backend/app/modules/organization/services/mobile_app.py:334`, `backend/app/modules/organization/services/mobile_app.py:361` to `backend/app/modules/organization/services/mobile_app.py:362` |
| Delete failure | When SharePoint does not remove the file the record is kept: 502 "App version <v> was not deleted: SharePoint did not remove its file. ..." A file already gone is accepted | `backend/app/modules/organization/services/mobile_app.py:347` to `backend/app/modules/organization/services/mobile_app.py:364` |

The code check is only an extension, a ZIP signature and a size check; the server does not read the APK's package name, version code or signing certificate. The publish form reminds the admin that the version code must match the file's own version code, "otherwise phones will refuse the update" (`frontend/src/app/dashboard/organization/mobile-app/page.tsx:269` to `frontend/src/app/dashboard/organization/mobile-app/page.tsx:271`).

Download limit. Each user may start at most 6 downloads in any 10 minutes, kept in memory per worker process. The 429 text is "You have downloaded the app 6 times in the last 10 minutes. Wait about <n> minute(s) and try again." If SharePoint does not answer, 503 "The download service is busy - try again in a minute." (`backend/app/modules/organization/services/mobile_app.py:50` to `backend/app/modules/organization/services/mobile_app.py:54`, `backend/app/modules/organization/services/mobile_app.py:371` to `backend/app/modules/organization/services/mobile_app.py:386`, `backend/app/modules/organization/services/mobile_app.py:408` to `backend/app/modules/organization/services/mobile_app.py:413`).

### 5.4 Administration screen

Title "Mobile App", with the buttons "Open download page" and "+ Publish new version" and the line "Phones update themselves after a version is published: the app checks on start and every 6 hours and installs the newest active version." The table columns are Version, Code, What's new, Update (Required or Optional, with "Min supported: <code>"), Active (switch), Size, SHA-256 (shortened, with a copy button), Uploaded, Actions (Edit, Delete) (`frontend/src/app/dashboard/organization/mobile-app/page.tsx:132` to `frontend/src/app/dashboard/organization/mobile-app/page.tsx:209`). The newest active row is marked "Offered to phones now" (`frontend/src/app/dashboard/organization/mobile-app/page.tsx:180`). Deactivating asks "Deactivate version <v>?" and states what phones will be offered next; deleting asks "Delete version <v>?" and says the file is removed for good while installed phones keep working (`frontend/src/app/dashboard/organization/mobile-app/page.tsx:115` to `frontend/src/app/dashboard/organization/mobile-app/page.tsx:127`). The Publish popup checks the same rules in the browser before sending, and shows an upload progress bar (`frontend/src/app/dashboard/organization/mobile-app/page.tsx:234` to `frontend/src/app/dashboard/organization/mobile-app/page.tsx:258`). The Edit popup changes only notes, Update required and Min supported; it states that the APK cannot be changed (`frontend/src/app/dashboard/organization/mobile-app/page.tsx:328`).

### 5.5 Update and force-update rules in the app

The rules run in the Android app, not on the server; the server only provides the fields (`backend/app/modules/organization/services/mobile_app.py:110` to `backend/app/modules/organization/services/mobile_app.py:122`).

| Rule | Behaviour | Source |
|---|---|---|
| Check frequency | After sign-in and every 6 hours | `mobile/lib/update/app_updater.dart:68` to `mobile/lib/update/app_updater.dart:69`, `mobile/lib/update/app_updater.dart:81` |
| Update available | The newest active release has a higher version code than the installed one and was not rejected | `mobile/lib/update/app_updater.dart:138` to `mobile/lib/update/app_updater.dart:140` |
| Must update | An update is available and either the release is marked required, or the installed code is below the release's minimum supported code. The required-update screen then covers the app | `mobile/lib/update/app_updater.dart:142` to `mobile/lib/update/app_updater.dart:147`, `mobile/lib/main.dart:71` to `mobile/lib/main.dart:79` |
| Automatic install | Downloads quietly, checks the SHA-256, and installs when the app goes to the background or at the next start; "Update now" and a required update install straight away | `mobile/lib/update/app_updater.dart:68` to `mobile/lib/update/app_updater.dart:75` |
| Signer check before install | The file must have the same package name as the running app, be signed with the same key set, have a higher code than the running app, and exactly the code the server announced. Otherwise the file is deleted, the release is rejected for the session, and the text is "This update could not be verified, so it was not installed. Do not uninstall the app - tell your admin." | `mobile/lib/update/app_updater.dart:135` to `mobile/lib/update/app_updater.dart:136`, `mobile/lib/update/app_updater.dart:583` to `mobile/lib/update/app_updater.dart:590`, `mobile/lib/update/app_updater.dart:599` to `mobile/lib/update/app_updater.dart:622` |
| Rejected release | Never retried automatically and never blocks the app | `mobile/lib/update/app_updater.dart:129` to `mobile/lib/update/app_updater.dart:133` |

Server gate. The backend does not read an app version from API requests: the only places that name a minimum or required version are the release model, schema, routes and service of the mobile app (search `min_supported_version_code` and `app_version` under `backend/app` finds only those four files). An outdated phone is therefore blocked by the app, not refused by the API.

### 5.6 Teams app package (version 1.8.0)

The portal also runs as a personal tab inside Microsoft Teams. The package lives in the folder `teams-app` and its manifest carries its own version, which is separate from the web portal, the Android app and the Windows app. Version 1.8.0 (commit `36ffa144`, 2026-12-05, "re-upload so Teams grants location to the portal tab") declares these device permissions: `media` and `geolocation` (`teams-app/manifest.json:4`, `teams-app/manifest.json:37` to `teams-app/manifest.json:40`). The manifest also lists the single static tab "Home" (personal scope), the notification activity type and the sign-in resource; the identifiers in it are not repeated here.

What an administrator must know:

- Teams grants location to the tab only when the installed package declares `geolocation`. A copy installed from an older package does not have it, so the package has to be uploaded again in the Teams admin centre with the higher version (the commit message gives this as the reason for 1.8.0). The upload itself is done in Teams, not in the portal, and nothing in the portal shows which package version a user has installed.
- Where the location is used: the HR phone punch asks for the location through Teams when the portal is opened inside the Teams app (commit `c3ab2fbf`, 2026-12-05). The HR attendance behaviour is described in the HR module documents, not here.
- The backend's `Permissions-Policy` response header sets `geolocation=()` (`backend/app/middleware/owasp.py:406` to `backend/app/middleware/owasp.py:409`). verify: whether that header has any effect on the pages that run inside Teams; the pages are served by the frontend, so the header was not traced for them.
- The Windows app and location: see the last paragraph of section 4.4 and section 4.5 (commit `e7645f55`, 2026-12-05, switched Check in and Check out off in the Windows app with a notice to use the phone).

## 6. Security-related notifications and mail

| Item | Behaviour | Source |
|---|---|---|
| Bell "Background job failing" | To every active user with role `admin` after two failed runs in a row | `backend/app/core/jobs.py:166` to `backend/app/core/jobs.py:180` |
| App-password mail | A one-time temporary app password (10 characters, valid 15 minutes) is emailed by the admin reset or by the user's own reset request; a self-service resend is refused within 120 seconds | `backend/app/modules/main/services/app_lock.py:36` to `backend/app/modules/main/services/app_lock.py:38`, `backend/app/modules/main/services/app_lock.py:252` to `backend/app/modules/main/services/app_lock.py:277` |
| Security alerts | Direct notifications of kind `security`, defined in `backend/app/core/events/security_alerts.py:37` to `backend/app/core/events/security_alerts.py:62`. Recipients are fixed in code: the portal admin and every active Director (users with the `is_partner` flag), each once, including the person who made the change (`backend/app/core/events/security_alerts.py:73` to `backend/app/core/events/security_alerts.py:81`). Channels: bell and Teams, always delivered whatever a role's channels, a person's own override or "notifications off" say (`backend/app/core/events/security_alerts.py:5` to `backend/app/core/events/security_alerts.py:9`, `backend/app/core/events/security_alerts.py:27`). The alert is sent after the change committed, never raises, masks runs of 8 or more digits, and the same text to the same person within 10 minutes is sent once (`backend/app/core/events/security_alerts.py:11` to `backend/app/core/events/security_alerts.py:14`, `backend/app/core/events/security_alerts.py:66`, `backend/app/core/events/security_alerts.py:86`, `backend/app/core/events/security_alerts.py:119` to `backend/app/core/events/security_alerts.py:150`) | `backend/app/core/events/security_alerts.py:29` to `backend/app/core/events/security_alerts.py:33` |
| Approval emails and delegation notices | See [approval-email-and-delegation.md](approval-email-and-delegation.md) | |

The five security alert events:

| Event key | Title | Sent when | Source |
|---|---|---|---|
| `security_role_change` | Security alert: role changed | Someone creates, edits, copies or deletes a role, changes who holds a role, or widens a role's data access | `backend/app/core/events/security_alerts.py:37` to `backend/app/core/events/security_alerts.py:41` |
| `security_user_access` | Security alert: a person's access changed | Someone changes a person's roles, extra permissions, personal data access, plants or approval-head flags | `backend/app/core/events/security_alerts.py:42` to `backend/app/core/events/security_alerts.py:46` |
| `security_vendor_bank` | Security alert: vendor bank details | A vendor's bank details are first entered, a change is asked for, approved, rejected or withdrawn (names and fields only, never the account number) | `backend/app/core/events/security_alerts.py:47` to `backend/app/core/events/security_alerts.py:52` |
| `security_org_change` | Security alert: department / plant heads changed | A department head, reporting manager, plant head or manager, or a plant's user assignment is changed | `backend/app/core/events/security_alerts.py:53` to `backend/app/core/events/security_alerts.py:57` |
| `security_workflow_change` | Security alert: approval workflow changed | An approval workflow is saved with stages removed, switched off or reset | `backend/app/core/events/security_alerts.py:58` to `backend/app/core/events/security_alerts.py:62` |

Channel settings per role are described in [role-model-and-permissions.md](role-model-and-permissions.md); the generated list of events is [notification events](../../03-reference/notification-events.md).

## 7. Code observations

1. The label of "Idle sign-out" says it signs out a session "nobody has used" for the set time, but the code measures the age of the current session row, which every refresh replaces (section 2.2). A browser tab that keeps refreshing in the background keeps the session alive; the setting ends only sessions that did not refresh for that long (`backend/app/modules/organization/services/security.py:151` to `backend/app/modules/organization/services/security.py:158`, `frontend/src/app/dashboard/organization/security/page.tsx:162`).
2. Several scheduled jobs (those named in section 3.1) have no label or re-run flag in the job table and appear under their raw id as "Scheduled only" (section 3.1). The job table also lists `access_governance_daily` and `basis_log_prune`, which are added in `jobs.py`, not `main.py`.
3. The Mobile App administration page and routes are admin-only by role check, not by a permission tick; there is no Role-editor permission for it (`backend/app/modules/organization/routes/mobile_app.py:51`, `backend/app/core/permission_registry.py:62` to `backend/app/core/permission_registry.py:78`, which has no entry for mobile app or Windows app). The same holds for Windows app upload.
4. The mobile download limit and the job `_running` set are in process memory, so they are per worker (`backend/app/modules/organization/services/mobile_app.py:51` to `backend/app/modules/organization/services/mobile_app.py:54`, `backend/app/core/jobs.py:48`).
5. The sign-in log is written best effort, so a database failure at that moment leaves no row (`backend/app/modules/organization/services/security.py:114` to `backend/app/modules/organization/services/security.py:115`).
6. The Windows installer check is limited to the `MZ` header and entity-tag pinning; there is no signature or hash comparison against a value supplied by the admin (section 4.2). The Android release stores a SHA-256, which the app compares after download, but the server computes it from the same file it serves, so it protects against corruption and a swapped file, not against a malicious upload by an admin (`backend/app/modules/organization/services/mobile_app.py:235` to `backend/app/modules/organization/services/mobile_app.py:243`).
7. The continuous-integration workflow sets the variable `DOMAIN_EMAIL` to the company domain so that the external-domain sign-in test runs as it does in production (`.github/workflows/ci.yml:81`).
8. The System Monitor error popup shows the exception message and full trace to anyone with the `monitor` view tick (`backend/app/modules/main/routes/basis.py:83` to `backend/app/modules/main/routes/basis.py:85`).

## 8. Open questions

1. Should the Mobile App and Windows app administration be placed behind a permission tick instead of the fixed admin role? Looked at: `backend/app/core/permission_registry.py:62` to `backend/app/core/permission_registry.py:78`.
2. Is the idle sign-out meant to count user activity? In code it counts time since the last token refresh (observation 1).
3. Which production values are set for the session policy? The code shows only defaults (section 2.1); the stored record is not in the code.
4. Should the unlabelled jobs be added to the job table, and should any of them be re-runnable (section 3.1)?
5. Should the server verify the APK package name and signing certificate at publish time, instead of relying on the phone (section 5.3)?
