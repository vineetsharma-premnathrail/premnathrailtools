---
doc_id: ERP-TRB-001
title: Troubleshooting and known issues
category: Troubleshooting
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Support, administrators, developers
last_verified: 2026-11-26
review_cycle: Weekly
---

# Troubleshooting and known issues

## 1. Purpose and how to use it
Part A lists symptoms users and administrators report, with the likely cause, the check and the fix. Part B is the register of known issues, limits and open risks. Wording of messages is in [Error and exception handling](error-and-exception-handling.md); incident steps are in [Incident runbook](incident-runbook.md). Admin checks happen mostly in **Organization > System Monitor** (tabs Background jobs, System errors, Denied access) and **Organization > Role & Permissions**.

Always start with three facts: the exact message (or error reference), who and which screen, and since when. A change that began right after a deploy points at the deploy.

## Part A. Symptom tables

### A1. Sign-in
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| "Account not authorized for this portal" (403) | The Microsoft account is outside the company domain set in `DOMAIN_EMAIL` | The e-mail used | Sign in with the company account |
| "Account deactivated" or an exit message (403) | User deactivated, or HR recorded an exit | Users screen, HR exit record | Admin or HR reactivates if wrong |
| Login page loads, every call is 401 | Session expired; `SECRET_KEY` changed (signs everyone out); clock wrong | Server log for token errors; whether a deploy changed the key | Sign in again; fix the setting |
| "Invalid or expired state parameter" (400) | Sign-in page left open over 10 minutes, or sign-in state lost after a restart | Retry once | Start sign-in again |
| Teams: "Token not issued for this application..." (401) | Teams package application id or portal address differs from the server's `AZURE_CLIENT_ID` / allowed audiences | Teams manifest against server settings | Admin corrects settings or the package |
| Teams sign-in works, SharePoint or mail features fail | Token exchange for Graph failed (scope or pre-authorised client missing in the app registration) | Log lines around the token exchange | Admin fixes the app registration |
| "Requests from your network are paused..." (429) | Address banned after repeated blocked requests | Log lines tagged `[A07]` | Sign in again with Microsoft, or wait 10 minutes |
| Locked screen / 423 | App password idle lock | Message text | Enter or set the app password; "Forgot app password" sends a temporary one (needs `SENDER_EMAIL`) |
| Repeated redirects to the login page | Dead refresh session in a stale tab | Close old tabs | Sign in once |

### A2. Permissions and empty lists
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| Module missing from the menu | No role grants any tab of it | Role & Permissions matrix | Admin ticks the tab |
| "You need access to ..." (403) | Missing tab or action tick (the tick alone decides) | **Denied access** tab shows the permission that was missing | Admin adds the tick |
| List is empty or shorter than expected | Data scope narrower than "all" (default is own and assigned records); a Visibility rule hides values or columns; a filter chip is active | Role's Data access column; Visibility chip; list filters | Admin widens scope or visibility; clear the filter |
| "This <record> is outside your data access" (403) | Scope check on one record | Role's Data access | Admin widens, or have the owner share it |
| "You can see this <record> but can't edit it" (403) | Edit scope narrower than view | Data access > Edit | Admin widens |
| Whole system empty, users must be recreated | Database replaced or empty | Earliest user date and user count (owner) | Treat as SEV1; [Incident runbook](incident-runbook.md) section 7 |
| Plants not offered | Plants for "Multiple plants" are ticked in the user's Data Access tab | User > Data Access | Tick the plants |
| "Invalid link" page | Link edited or old (signed record reference) | URL | Open the record from its list |
| "Your access is paused for 10 minutes..." (429) | Record-guessing guard on the account | Whether old links were opened in a loop | Wait 10 minutes |

### A3. Approvals
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| Submit gives "Can't submit for approval — nobody could be found..." (422) | The workflow resolves no approver | Approval workflow stages and the approver data (department head, flags) | Admin completes the stage or the data |
| No approval is created at all | Workflows start switched off; while off the requester is recorded as approver (owner decision) | Workflow switch | Owner decides whether to switch on |
| Approver cannot decide: "you're not an approver of it" (403) | Not the current stage approver or delegate; an admin is never an approver by being admin | Request detail: stage and names | Approver decides, or admin uses Reassign approver |
| "You can't approve your own request" (403) | Four-eyes rule | Requester and approver | Another person approves |
| "already waiting for approval" (409) | A pending request exists | Request list | Cancel it, edit, resubmit |
| Approver not notified | Bell and Teams channels follow the role's Notifications tab; approval mails carry Approve and Reject links (confirm page, no login, valid 72 hours) | Role Notifications; the mail | Admin sets channels; resend by reassigning |
| Approval stuck | Approver away or left | Hourly escalation job `approval_escalations` ran? | Reassign approver; check job history |

### A4. Documents and Word
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| "A Word draft ... already exists" (409) | A managed Word document exists | Document panel | Open it, or choose Regenerate (old draft kept as an older version) |
| "SharePoint is not configured on this server" (503) | `SHAREPOINT_SITE_ID` empty | Server settings | Admin sets it |
| Edit in Word refused: account has no email (400) | User has no Microsoft 365 e-mail | User record | Admin adds it |
| "That file is not a Word .docx document" (400) | Uploaded the wrong type | File | Save as .docx |
| "SharePoint did not return a Word Online link" (502) | Upstream answer incomplete | Retry | Regenerate |
| Report or calculator PDF fails | Report engine (TeX Live in the image) error | System errors tab reference | Technical owner |
| PDF offered instead of Word | Some documents are PDF only (see KI-016) | Module document list | Use the Word document where the module offers it |

### A5. Uploads and SharePoint
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| "<file> does not match its claimed file type" (400) | A renamed file; bytes do not fit the extension | Open file in its program | Save in the real format |
| "File <name> exceeds the maximum supported size" (413) | Over 2 GB through the API | File size | Smaller file |
| "SharePoint upload failed ..." (502) | Microsoft Graph refused or failed | System errors tab; the quoted upstream text; `SHAREPOINT_FOLDER` | Retry; then the technical owner checks the portal's SharePoint connection |
| "The file is no longer in SharePoint" | File moved or deleted in SharePoint | SharePoint library | Re-attach |
| Preview fails | Format not previewable or SharePoint busy | Use Download | Download |
| Large upload: "upload link has expired" (400) | Ticket expired | Start again | Re-upload from your own screen |
| Photos on a CRM activity refused | Only images allowed | File type | Choose a photo |

### A6. Imports
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| "Could not read the file as UTF-8 text" (422) | File saved in another encoding | Excel Save As | CSV UTF-8 |
| "The CSV file has no header row" / "no data rows" (422) | Wrong or empty file | Template | Use the module's template |
| "Your role limits ... and the import file sets it row by row" (422) | Visibility rules conflict | Role > CRM > Visibility | Use forms or ask admin |
| Rows skipped as duplicates | Duplicate rules: machine = serial; service request = old SR number or machine+title+date | Import result | Fix the data |
| Bank statement over 5 MB (413) | Size limit | File | Split |

### A7. Notifications
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| No bell or Teams message | Channel not enabled for the event in the role; Teams is used only for approval, reminder and assignment types; results go to the bell | Role > Notifications; [Notification events](../12-reference/notification-events.md) | Admin sets channels |
| Reminder missing | The reminder job failed or did not run (it is a daily job, not instant) | System Monitor > Background jobs | Fix the error; **Run now** if the job is safe to repeat |
| E-mail not sent | `SENDER_EMAIL` missing or Graph mail failing | Log lines "email failed" | Admin fixes mail setup; the failure does not affect the saved record |
| Windows popup not shown | Windows app notification permission | Windows settings | Allow notifications |

### A8. Scheduled jobs
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| Job not in the screen list | It has no schedule registered | `main.py` startup | Technical owner |
| Job shows only its id | No label in `JOB_INFO` (six jobs, KI-007) | Monitor | Add label |
| Status `skipped` | The previous run was still going | Duration of last run | Investigate slow job |
| Status `failed` | Error logged during the run | Run history error text | Fix; re-run only if marked safe |
| "Scheduled only" instead of Run now | Job is not safe to repeat (for example the maintenance work-order generator) | By design | Wait for the schedule |
| Job missed after a deploy | Restart across the run time | Catch-up runs once within an hour of start | Wait; else re-run |

### A9. Deployment
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| 502 for several minutes after a push | Image build and container swap | Deployment log | Wait |
| 502 persists, front page 200 | Backend crashed; the container restarts | Container log | See migration and import rows |
| `[db-check] STOPPED` | Empty or wrong database in production | `DATABASE_URL` points to the live database | Fix the setting; `ALLOW_EMPTY_DB` only for a first install, for one deploy |
| Traceback after "applying database migrations" | Two Alembic heads; stale model import; missing import that fails on Python 3.12 | `alembic heads`; the 3.12 lint | Fix and push |
| API 404 on a new route | Old code still serving | Bearer probe | Wait for the deploy to finish |
| Backend refuses to start: weak `SECRET_KEY` | Placeholder or short key in a public deployment | Server environment | Set a strong key |
| Blocked request from a portal address (403 "not an allowed portal origin") | Address missing in `ALLOWED_ORIGINS` | Server environment | Admin adds it |
| Every user looks like one address (rate limits shared) | `TRUSTED_PROXIES` not set to the proxy | Server environment | Admin sets it |

### A10. Database and migrations
| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| "column ... does not exist" (500) on a developer machine | Local database behind the code | `alembic current` against `alembic heads` | Upgrade to your own revision |
| "Multiple head revisions" | Two migrations chained to the same parent | `alembic heads` | Re-chain your own migration |
| "No module named psycopg2" at deploy | `DATABASE_URL` driver prefix | The configuration rewrites plain `postgresql://`; check the value format | Correct the value |
| Duplicate-value error on save (409) | Unique rule | Message names the field | Enter another value |
| "still linked to other records" (409) | Foreign key | Linked records | Remove or re-link first |
| "Bad request." (400) on a normal action | Security filter matched text such as database-command words, a script tag or a private address in a URL field | Log lines `[A03]` or `[A10]` with `rid` | Remove that text; report if legitimate |
| Change not showing on a developer machine | Second server on port 3000 or 8000, or stale build cache | Port list | Ask the owner to restart in their terminal |

## Part B. Known issues register
Status values: **Open**, **Mitigated** (fixed in code, verified), **Accepted** (owner decision), **verify** (needs re-check; the source may be out of date). Owner "Technical owner" is Vineet Sharma; "Owner" is the project owner's decision; "Unassigned" awaits assignment. No attack steps are recorded here; detail stays in the security reviews.

| ID | Area | Description | Workaround | Status | Owner |
|---|---|---|---|---|---|
| KI-001 | Security, sign-in | Teams and mobile sign-in accepts tokens meant for another app (review theme 1); fix seen in working tree, release not confirmed | None needed once released | Open (verify released) | Technical owner |
| KI-002 | Finance | Approved bank payments follow the vendor's current bank details (theme 2) | Check bank details before releasing a payment file | Open | Unassigned |
| KI-003 | Security, input | Rich-text notes can carry active content; pages have no script policy (theme 3) | Do not paste content from unknown sources | Open | Unassigned |
| KI-004 | Access | Some screens and reports ignore buyer, plant or role scope (purchase reports, price book, item rates, stock reports, postings, opening-stock import) (theme 4) | Limit who holds those tabs | Open | Unassigned |
| KI-005 | Approvals | A maker can approve or release their own work in finance documents, R&D task approvals and change requests; admin edits lack a "not yourself" guard (themes 6, 8) | Review role ticks; four-eyes applies in the approval engine when workflows are on | Open | Unassigned |
| KI-006 | Dependencies | Outdated front-end framework, HTTP client, upload parser, PDF library and token library with published advisories (theme 13) | None | Open | Technical owner |
| KI-007 | Jobs | Six scheduled jobs have no `JOB_INFO` entry (`hr_lifecycle_apply`, `gauge_calibration_reminders`, `erp_sla_reminders`, `accounts_bank_guarantee_reminders`, `erp_contract_scheduler`, `accounts_collection_reminders`); generated job list shows 16 of 22 | Read them by id in the monitor | Open | Technical owner |
| KI-008 | Monitoring | No automated alert to a person; `/health` does not check the database; no uptime service | Weekly check ([Monitoring](monitoring-alerting.md)) | Open | Technical owner |
| KI-009 | Backup | Daily encrypted backup installed 2026-11-26 (20:30 UTC) with a passed first restore test; open: monthly restore test, key copy in the password manager, full recovery rehearsal | Run the weekly status check and the monthly restore test | Mitigated | Owner |
| KI-010 | Errors | "Bad request.", SharePoint "not configured" messages give no reason or fix; SharePoint upload errors show upstream text | See [Error handling](error-and-exception-handling.md) | Open | Technical owner |
| KI-011 | Errors, web | A reply without `detail` can show the library text (for example "Request failed with status code 502") | Reload and retry | Open | Technical owner |
| KI-012 | Errors, mobile | The mobile app hides 5xx text, so no error reference is shown | Ask the user for time and screen | Open | Technical owner |
| KI-013 | Logging | `error_id` and request `rid` are not linked; database error messages stored in system errors may include submitted values | Access limited to the System errors tab | Open | Technical owner |
| KI-014 | Platform | Sign-in state is now a signed cookie (no server memory). Rate-limit counters and the job scheduler still live in the process, so a second worker would split them | Run one worker | Open (reduced) | Technical owner |
| KI-015 | Platform | Edit and data scope enforced only for record tables registered for scoping; masters and lookups are organisation-wide | By design | Accepted | Owner |
| KI-016 | Documents | Calculator reports are Word or PDF downloads, not managed Word documents; some HR registers also offer PDF | Use the Word document where offered | Open | Owner |
| KI-017 | Service | Machine page text says a service request can be raised at any stage (commit c69faee2), but the code still refuses earlier stages than Dispatched | Raise the request once the machine is Dispatched or later | Open (text or rule is wrong; owner to decide) | Owner |
| KI-018 | Service | No separate commissioning record; contracts (AMC/CMC) and request billing built but switched off; no warranty or AMC expiry reminders for machines | Track in the stage and dates | Accepted | Owner |
| KI-019 | Store | Posted issues, returns, transfers and adjustments cannot be reversed (corrections are new documents); GRN has its own reversal | Post a correcting document | Accepted | Owner |
| KI-020 | Store | Reservation fulfil does not consume stock; material still leaves by an issue | Issue against the reservation | verify | Technical owner |
| KI-021 | Procurement | Buyer routing by Item Master category is switched off; manual typed lines allowed on the PR form (owner, 2026-11-18); such lines have no item link until the GRN | Buyer takes a line on the RFQ or the purchase head assigns it | Accepted | Owner |
| KI-022 | Finance | Credit check enforced at dispatch only (order confirmation checkpoint not found in code); dunning letters not sent automatically; payment-run bank file is one CSV layout; month-end closing stock is manual | Manual steps | Open (verify credit check) | Owner |
| KI-023 | HR | No leave accrual engine; attendance is click or file import; exit checks HR assets only; payroll lives in ADP | Manual allotment each year | Accepted | Owner |
| KI-024 | CRM | Sales Orders retired 2026-10-30 (routes answer 410); historic orders still block some deletes; quotation outcomes cannot be undone; railway zone units were built and reverted on 2026-11-23 | Create projects in Project Management | Accepted | Owner |
| KI-025 | R&D | A calculation cannot be tied to a project or Design document; handover tick "Approved BOM and routing" is manual | Note the link in the handover text | Accepted | Owner |
| KI-026 | Projects | Activities, Meetings, Reports and Closure tabs are placeholders; no task attachments; no Gantt; no timesheet approval | None | Open | Owner |
| KI-027 | Security | Old expired development token in repository history (theme 16); owner confirmed production uses a different key | None | Accepted | Owner |
| KI-028 | Governance | Review score 50 of 100 (grade D) on 2026-11-25; 6 High, 28 Medium, 26 Low open ([summary](../04-security/security-review-2026-11.md)); owners per theme not yet assigned | Follow the "fix now" list | Open | Project lead |
| KI-029 | Documentation | The platform access document still lists the cross-site (CSRF) check as Open, but the code registers an origin check (`middleware/csrf.py`) | Read the code | verify | Documentation |
| KI-030 | Review 2026-09-29 | Items from the first review ([roadmap](../erp-review/05-summary-and-roadmap.md)) not yet re-verified: self-approval in purchasing (C-02, C-03), PO value and 3-way match (C-04), finance maker-checker (C-05), server-side Permission Matrix in every module (C-06, partly fixed per the platform document), audit trail in Quality, Store, Organization (C-12), money columns as Float (C-49), business dates in server-local time (C-52), list caps without paging (C-26) | See the roadmap | verify | Technical owner |

Items from the first review confirmed fixed in code on 2026-11-25: documentation pages switched off in production (C-41), nightly Microsoft user sync job exists (C-10, `azure_user_sync`), origin check for unsafe requests (C-07), upload type check replaced by safe-download handling with any file format accepted (owner, 2026-11-12), startup guard against an empty production database.

## Open points
- verify: statuses in Part B marked verify; each needs a code check before it can be closed.
- verify: whether Visibility rules explain a specific empty list (check the role's Visibility chips).
- verify: exact screen names for approval workflow setup.
- The Owner column for security themes is empty by design in the review; assign in the weekly review.

## Related documents
- [Error and exception handling](error-and-exception-handling.md) · [Operations runbook](runbook.md) · [Incident runbook](incident-runbook.md) · [Monitoring and alerting](monitoring-alerting.md)
- [Security review 2026-11](../04-security/security-review-2026-11.md) · [First review roadmap](../erp-review/05-summary-and-roadmap.md) · [Platform overview](../02-modules/platform/overview.md) · [Scheduled jobs](../12-reference/scheduled-jobs.md)
