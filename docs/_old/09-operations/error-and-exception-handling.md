---
doc_id: ERP-ERR-001
title: Error and exception handling
category: Error handling
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, support, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Error and exception handling

## 1. Purpose
How the portal reports problems: the shape of an error answer, who produces it, what the status codes mean, how a user and support find the same error, how the web and mobile apps show it, what is logged, and a catalogue of the messages users meet with their meaning and fix. Messages are quoted from the code on 2026-11-25; text in angle brackets changes with the record.

## 2. The rule (owner decision)
Every message states **the real reason and how to fix it**. "Something went wrong" is not acceptable as the only text. A person who typed a text that is too long, repeated a number, or left a field empty must be told which field and what to change, and must never be sent to support for it. Messages for business users contain no SAP names or transaction codes, no stack traces and no exception names. The generic server-error message is allowed only for a failure nobody can fix on the form, and then it must carry an error reference.

Example of the standard: "Issue title is too long — it can hold up to 300 characters, but you entered 375. Please shorten it by 75 characters." (built by `core/db_errors.py`).

## 3. Error response shape
All errors are JSON. The key `detail` is always present.

| Case | Body | Notes |
|---|---|---|
| Intentional error raised by a route or dependency (`HTTPException`) | `{"detail": "<message>"}` | The standard shape for 4xx and most 5xx. Some add `code`, for example `stale_record`, `idempotency_in_progress`, `idempotency_replayed`. Headers may be added (`X-App-Lock`, `Retry-After`). |
| Field validation failure | `{"detail": "Validation error", "errors": [ { "type", "loc", "msg", ... } ]}` | HTTP 422. `loc` names the field (last element). |
| Business-rule validation | `{"detail": "<sentence>"}` with 422 | Many routes use 422 with a readable sentence instead of the field list. |
| Database error the user can fix | `{"detail": "<sentence>"}` with 400 or 409 | From `describe_db_error`; no error reference. |
| Database server unreachable | `{"detail": "The database server is not reachable right now ..."}` with 503 and `Retry-After: 30` | One log line; nothing is stored because the store itself is down. |
| Unexpected server error | `{"detail": "Something went wrong on the server while handling this request, so nothing was saved. Please try again — if it keeps happening, report this error reference to support: <reference>.", "error_id": "<reference>"}` with 500 | `<reference>` is a full UUID stored with the stack trace. |

Security answers from the middleware (before a route runs) use the same `{"detail": ...}` shape; some are short, for example "Bad request." (see section 11).

## 4. Where errors are produced and handled

| Layer | File | What it does |
|---|---|---|
| Security middleware | `middleware/owasp.py` | Rejects early: 400 (pattern or bulk delete), 401 (no token on `/api/`), 405, 413, 415, 422 (NaN or Infinity), 429 (rate limit, ban, paused account). Adds security headers and `X-Request-ID` on completed responses. |
| Cross-site check | `middleware/csrf.py` | 403 for a cookie-authenticated unsafe request from an origin that is not an allowed portal origin. |
| Idempotency | `middleware/idempotency.py` | 409 `idempotency_in_progress`, 409 `idempotency_replayed`, 422 when a save key is reused for a different action. |
| Optimistic locking | `core/optimistic_lock.py` | 409 `stale_record` when a locked document (purchase order, production or design BOM, journal entry, vendor invoice, employee record) changed after the form was opened. |
| Sign-in and app lock | `modules/main/routes/auth.py`, `services/app_lock.py` | 401 for token problems, 423 while the session is locked, 429 after too many wrong app passwords. |
| Permission checks | `core/permissions.py`, `core/data_scope.py` | 403 with the reason and where an admin can change it. Every 403 is also written to the denied-access trace. |
| Route and service code | `modules/*` | `HTTPException` with a readable sentence. |
| Global handlers | `middleware/error_handler.py` (`setup_error_handlers`) | Turns everything else into the shapes in section 3. |
| Database translation | `core/db_errors.py` (`describe_db_error`) | Turns PostgreSQL rejections into sentences (below). |

Global handler order (`error_handler.py`):
1. `HTTPException` is returned as is (`detail` plus headers); a 403 also records a denied-access row.
2. `RequestValidationError` returns 422 with `errors` (values made JSON-safe).
3. A database error: if the server is unreachable (connection errors, SQLSTATE class 08 or 57P) return 503; otherwise try `describe_db_error`; if it is explained return its status and sentence (logged as a warning with the trace).
4. A stale-save error returns 409 (the conflict is first logged at ERROR level).
5. Anything else: a UUID reference is created, `system_error_logs` receives the request and the trace, and the user gets the 500 body with `error_id`.

### 4.1 Database errors explained to the user (`core/db_errors.py`)

| PostgreSQL condition | Status | Message pattern |
|---|---|---|
| Text too long (22001) | 400 | "<Field> is too long — it can hold up to <limit> characters, but you entered <actual>. Please shorten it by <n> characters." If the field cannot be found: "One of the fields is too long ..." |
| Required value missing (23502) | 400 | "<Field> is required. Please fill it in before saving." |
| Duplicate value (23505) | 409 | "<Field> is already used by another record, and it has to be unique. Please enter a different value." |
| Record still referenced (23503, delete) | 409 | "This record is still linked to other records, so it can't be removed. Please delete or re-link those records first." |
| Linked record missing (23503, save) | 400 | "<Field> points to a record that no longer exists. Please refresh the page and select it again." |
| Rule violated (23514) | 400 | "<Field> is not allowed by the rule '<name>'. Please correct it and save again." |
| Number too large (22003) | 400 | "One of the numbers you entered is too large for the field it goes in. Please enter a smaller value." |
| Wrong format (22P02, 22007, 22008) | 400 | "One of the values isn't in the format the field expects — most often a date or a number typed as text. ..." |
| Division by zero (22012) | 400 | "A calculation divided by zero. Please check the quantities and rates you entered." |

If a user-caused problem reaches the generic 500, extend this file, not the route.

## 5. Validation errors
- Request shape problems (wrong type, missing field) come from Pydantic and return 422 with `errors`. The word in `detail` is only "Validation error"; the field names are in `errors`, so a client must read `errors` first.
- Business checks (limits, states, four-eyes rules, approver stages) return 422 or 409 with a sentence.
- Numbers that are `NaN`, `Infinity` or overflow to infinity are refused before the route: "A number in this request is NaN or Infinity, which is not a valid quantity or amount. Send a normal finite number (for example 12.5)."
- The web client builds one line per field: "Issue Title: Field required" (field name from `loc`, capitalised).

## 6. Status code conventions

| Code | Meaning in this portal | Typical fix |
|---|---|---|
| 400 | The request cannot be done with the details given, or a database rule rejected it, or the security filter refused it ("Bad request.") | Correct the field named in the message |
| 401 | No token, expired token, signed-out session. The web app tries one silent refresh and retries once; if that fails it signs the person out and opens the login page | Sign in again |
| 403 | Signed in but not allowed: missing permission, outside data scope, four-eyes rule, not an approver, deactivated or exited account, blocked origin | The message names the missing permission or scope and where an admin changes it |
| 404 | Record or route not found (also an old or edited link shows the "Invalid link" page in the web app) | Go back and refresh the list |
| 405 | Method not allowed, or deleting a whole collection | Delete one record at a time |
| **409** | **Conflict with the current state.** Duplicate value, record still linked, approval already decided or already pending, Word draft already exists, vendor bill already received, stale save (`stale_record`), repeated save (`idempotency_in_progress`, `idempotency_replayed`) | Reload and look at the current state, then redo only what is still needed |
| 413 | Body or file too large | Choose a smaller file |
| 415 | Content-Type missing or not allowed | Send JSON, multipart or form data |
| 422 | Validation: wrong shape, missing fields, or a business rule with a sentence | Fix the fields named |
| **423** | **Locked: the session is locked by the app password** (idle timeout, no password set, or reset required). Header `X-App-Lock` gives the state. Only `/api/v1/auth/` routes are exempt. The web app opens the lock screen. It does not mean a record is locked by someone; record conflicts are 409 | Enter or set the app password |
| 429 | Too many requests, banned address, paused account, too many wrong app passwords. `Retry-After` is set | Wait, or sign in again with Microsoft |
| 500 | Unexpected. Body carries `error_id` | Report the reference; support opens it in System Monitor |
| 502 | An upstream service (SharePoint, Microsoft Graph) answered wrongly | Try again in a minute |
| 503 | A needed service is not configured or not reachable (database, SharePoint, Microsoft sign-in, e-mail) | Ask an admin; the message says what is missing |

## 7. Error references and request ids

| Id | Where it appears | Stored | Used for |
|---|---|---|---|
| `error_id` (UUID) | In the 500 message and body | Yes: `system_error_logs.error_ref`, with method, path, redacted query string, exception type and message, stack trace, user, address, browser | Support finds the exact failure: **Organization > System Monitor > System errors**, search the reference |
| `rid` (8 characters) | Container log lines `[A09]`, `[A01]`, `[A03]`, `[A10]` | No | Find a failed or slow request in the log |
| `X-Request-ID` header | Completed responses (same value as `rid`) | No | Match a browser request with a log line. Missing on early rejections. |
| `code` field | Some 409 answers | n/a | Client logic: `stale_record`, `idempotency_in_progress`, `idempotency_replayed` |

`error_id` and `rid` are not linked to each other (open point).

## 8. How the web app shows errors (`frontend/src/lib/api.ts`)
- One shared Axios client sends the cookie or Bearer token and these headers: `X-User-Active` (only when the person is really active), `X-Lock-Version` (the version of a locked document), `X-Record-Refs`, `Idempotency-Key` on every POST, PUT and PATCH outside `/auth/`.
- **401:** one shared silent refresh, then one retry of the failed call; inside Microsoft Teams a silent Teams sign-in is tried; if nothing works the session is cleared and the login page opens.
- **403:** the person's roles are re-read (throttled) so the screen stops offering what the server refuses.
- **423:** the lock screen opens.
- **409 `idempotency_in_progress`:** the client waits 1.5 seconds and asks again, up to 8 times, then shows the message. A save with no reply keeps its key, so pressing Save again can never save twice; gateway answers (408, 502, 503, 504 without the portal's JSON) keep the key too.
- **Text for the user:** pages call `extractErrorMessages(err)` (`frontend/src/lib/validation.ts`). It returns: the field lines from `errors`; else the string `detail`; else a list of `detail` items. With no reply at all it says either "The server took too long to answer. Try again — if you were saving, your data is still in the form, and if the first try did save it will not be saved twice." or "Couldn't reach the server — check your internet connection and try again. If you were saving, your data is still in the form, and a save that already went through is never saved twice."
- Confirmations and prompts use the portal's own dialogs, never browser `confirm`, `alert` or `prompt`.
- A record page opened with an edited or old address shows the page "Invalid link" (signed record references).

## 9. The mobile app rule
The Android app (`mobile/`) shows **friendly errors only**: never exception names, status codes or raw JSON (owner decision, 2026-11-12). Every error goes through `ApiClient.describe` (`mobile/lib/api/api_client.dart`):
1. A text given as a string is shown as is.
2. Field problems from `errors` are shown as lines.
3. A server `detail` is shown when the status is below 500. For 500 and above the server text is hidden, because it can hold internal text.
4. Otherwise a fixed sentence by case: no connection ("Could not reach the server. Check your internet connection and try again."), slow server (adds that a save already sent is not done twice), stopped request, and by status 400, 401, 403, 404, 409, 413, 422, 423 (for example 423: "The app is locked. Enter your app password to continue.").
5. Cancelling a dialog or sheet is not an error and shows nothing.

Consequence: on mobile a 500 does not show the error reference (open point).

## 10. Logging and redaction
- Application errors use Python's `logging`. No logging configuration exists in `backend/app`, so warnings and errors reach the container log and ordinary `info` lines probably do not (verify).
- Log lines for the security middleware use `[TAG] message | key=value rid=`; see [Monitoring and alerting](monitoring-alerting.md) section 4.
- **Never logged or stored:** passwords, tokens, authorization headers, request bodies. The stored query string of a server error masks parameters whose name contains `token`, `code`, `password`, `secret`, `key` or `sig`. The signed token of an approval e-mail link is cut out of the URL before it is scanned or logged.
- The message of a server error is stored as raised (up to 4000 characters) with the stack trace (last 20000 characters). Database error messages can include statement parameters, so business data may appear in a stored message (verify). Access to the System errors tab needs `organization:monitor:view`; rows are deleted after 90 days.
- A scheduled job that fails writes the trace into its run record (last 8000 characters) and, on a second failure in a row, rings the bell of every active admin.

## 11. Catalogue of common messages
Status in brackets. "Fix" is what the person does or asks for.

### 11.1 Sign-in and session
| Message | Meaning | Fix |
|---|---|---|
| "Missing or invalid token" (401) / "Invalid or expired token" (401) | The 15-minute access token is missing or has expired | Automatic refresh; if it repeats, sign in again |
| "Your session was signed out — sign in again." (401) | The session was ended (sign-out, deactivation) | Sign in |
| "Signed out after inactivity — sign in again." (401) | The refresh token's session lapsed | Sign in |
| "Account not authorized for this portal" (403) | The Microsoft account is not in the company domain set in `DOMAIN_EMAIL` | Use the company account |
| "Account deactivated" (403) | An admin deactivated the user | Ask an admin |
| "Token not issued for this application. If the portal moved to a new ..." (401) | Teams token for another app or address | Admin updates the Teams package or `AZURE_API_AUDIENCES` |
| "The sign-in state could not be verified: the sign-in window expired (10 minutes) or was started in another browser. Open the portal and sign in again." (400) | The sign-in was started more than 10 minutes ago, or in another browser (the state travels in a short-lived signed cookie) | Open the portal and sign in again |
| "Microsoft OAuth not configured" / "Azure AD not configured" (503) | `AZURE_*` settings are missing on the server | Admin sets them |

### 11.2 App password lock
| Message | Meaning | Fix |
|---|---|---|
| "The portal is locked — enter your app password to continue." (423) | Idle lock | Enter the app password |
| "Set your app password to continue — it protects your account if someone else uses your laptop." (423) | No app password yet | Set one |
| "Set a new app password to continue." (423) | A reset is pending | Set a new one |
| "Too many wrong tries — the app password is locked for <n> more minute(s). Use 'Forgot app password' to get a temporary password by email." (429) | Wrong password too often | Wait or use "Forgot app password" |
| "You haven't set an app password yet — set one first." (409) | Unlock tried before setting | Set one |
| "Email isn't set up on the server (SENDER_EMAIL is empty), so a temporary password can't be sent — ask an admin to set it." (503) | Sender mailbox missing | Admin sets `SENDER_EMAIL` |

### 11.3 Permissions and access
| Message | Meaning | Fix |
|---|---|---|
| "You can't open the <Module> module — none of your roles lets you view any of its tabs. Ask an admin to add it to one of your roles (Organization › Role & Permissions — the Permission Matrix)." (403) | No role grants any tab | Ask an admin |
| "You need access to <module> for this. ..." (403) | Missing module grant | Same |
| "You can only delete a <record> you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (403) | Delete scope is "own" | Ask creator or admin |
| "You can see this <record> but can't <action> it — your Edit scope for this module is '<scope>'. Ask an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." (403) | Edit scope narrower than view scope | Ask an admin |
| "This <record> is outside your data access — your scope for this module is '<scope>'. Ask an admin to widen it ..." (403) | View scope | Ask an admin |
| "Request blocked: it came from <origin>, which is not an allowed portal origin. If this is a legitimate portal URL, add it to ALLOWED_ORIGINS on the server." (403) | Cross-site check | Admin adds the address |
| "Not authenticated. Missing or invalid token." (401) | API call without a token | Sign in |
| "Requests from your network are paused for up to 10 minutes after repeated blocked requests. Signing in again with Microsoft works right away ..." (429) | Address ban | Sign in again or wait |
| "Your access is paused for 10 minutes: this account opened 25 different records it has no access to ..." (429) | Record-guessing guard | Wait; check role access |
| "Too many requests from your network without a sign-in (limit <n> per <seconds> seconds). Wait <seconds> seconds and try again, or sign in with Microsoft first." (429) | Rate limit | Wait |
| "Bad request." (400) | The security filter matched the address, a header or the JSON body (for example text such as "union select", "drop table", a script tag, `../`, or a private address in a URL field) | Remove that text from the field; if it is legitimate, send the time and the `rid` to the technical owner. **Gap:** this message does not give the reason. |
| "Bulk delete is not allowed. Delete one record at a time." (400) / "Bulk delete is not allowed." (405) | Delete of a whole list refused | Delete one record |
| "Request body too large." (413) | JSON over 512 KB or file over the limit | Reduce the data |

### 11.4 Approvals
| Message | Meaning | Fix |
|---|---|---|
| "<reference> is already waiting for approval — cancel that request first if you need to change it." (409) | A pending request exists | Cancel it, then change and resubmit |
| "Can't submit for approval — nobody could be found to approve it, and a document is never approved without an approver. <stage reasons>" (422) | No approver resolves for any stage | Admin completes the approval workflow or approver data in Organization (verify: exact screen name) |
| "Can't submit for approval — Stage '<name>': <problem>" (422) | One stage cannot find its approver | Fix that stage |
| "This request is waiting for <names> at stage '<stage>' — you're not an approver of it (nor their delegate)." (403) | The person is not the current approver. For an admin the text adds that being admin does not allow deciding and points to "Reassign approver" | Ask the approver; admin may reassign |
| "You can't approve your own request — someone else has to (four-eyes rule)." (403) | Requester equals approver | Another person approves |
| "You prepared or own this document, so you can't approve it — someone else has to (four-eyes rule)." (403) | Preparer excluded | Same |
| "You already approved an earlier stage of this request — each stage needs a different person." (403) | Distinct approvers rule | Another person |
| "This request is already <status> — nothing left to decide. Reload the page." (409) | Decided elsewhere | Reload |
| "Only a portal admin can reassign an approval step. ..." (403) | Reassign needs the admin | Ask the admin |
| "Approval request #<n> not found — reload the page." (404) | Request removed or old link | Reload |
| Workflow setup: "Stage '<name>': pick who approves — one of: ..." and similar (422) | The approval workflow is incomplete | Complete the stage as the message says |

### 11.5 Saving and concurrent edits
| Message | Meaning | Fix |
|---|---|---|
| Database sentences in section 4.1 (400, 409) | A field is too long, missing, duplicate, malformed | Change the named field |
| "This <purchase order / BOM / journal entry / vendor invoice / employee record> was changed by <name> at <time> after you opened it, so your save was not applied ... Reload the page to see the latest version, then re-apply your edits." (409) | Stale save | Reload, re-enter your change |
| "Someone else saved this record at the same moment, so your save was not applied. Reload ..." (409) | Two saves collided | Reload |
| "This save is still being processed on the server — wait a few seconds; it will not be saved twice." (409) | The same save is running | Wait |
| "This was already saved. Reload the page to see it." (409) | A repeat of a finished save without a stored reply | Reload |
| "This save key was already used for a different action. Reload the page and save again." (422) | Form reused after a different save | Reload |
| "The database server is not reachable right now (it is restarting or down), so nothing was saved. ..." (503) | Database restart or outage | Wait a minute and retry; admin checks the database |
| "Something went wrong on the server while handling this request, so nothing was saved. ... report this error reference to support: <reference>." (500) | Unexpected failure | Send the reference |

### 11.6 Documents and Word
| Message | Meaning | Fix |
|---|---|---|
| "A Word draft for '<title>' already exists. Open it to edit, or choose Regenerate to rebuild it from the system data (the current draft is kept as an older version)." (409) | A managed Word document exists | Open it, or Regenerate |
| "That file is not a Word .docx document. Save it as .docx in Word and upload again." (400) | Wrong file type on upload | Save as .docx |
| "Your portal account has no email, so SharePoint can't give you edit access. Ask an admin to add your Microsoft 365 email." (400) | Missing e-mail on the user | Admin adds it |
| "SharePoint is not configured on this server (SHAREPOINT_SITE_ID is empty), so editable documents can't be stored. Ask an admin to set it." (503) | Server setting missing | Admin sets `SHAREPOINT_SITE_ID` |
| "SharePoint stored the file but returned no item id, so it can't be tracked. Try again." (502) / "SharePoint did not return a Word Online link for this document. Regenerate it." (502) | Upstream answer incomplete | Retry or Regenerate |
| "Could not compare the Word versions (<error>). The file may not be a valid .docx — download it and check it opens in Word." (422) | Version compare failed | Check the file opens in Word |
| "'<type>' is not a document type that supports Word editing." (404) | Unknown document type | Report to the technical owner |

### 11.7 Uploads and SharePoint files
| Message | Meaning | Fix |
|---|---|---|
| "File <name> exceeds the maximum supported size of 2048 MB" (413) | Over the API upload cap | Use a smaller file or the large-file route |
| "<name> is <n> GB. The maximum is 100 GB per file." (4xx) | Over the direct-upload cap | Split or compress |
| "<name> does not match its claimed file type" (400) | The first bytes of the file do not fit its extension (a renamed file) | Save the file in its real format |
| "'<name>' is not an image — only photos can be attached to an activity." (400) | Wrong type for CRM activity photos | Choose a photo |
| "'<name>' is <n> MB — a statement file can be at most 5 MB. ..." (413) | Bank statement too big | Split the statement |
| "This upload link has expired or is invalid. Start the upload again." (400) / "This upload was started by a different user." (403) | Large-file upload ticket | Start again from your own screen |
| "SharePoint site ID is not configured" / "SharePoint site is not configured" (503) | Server setting missing | Admin sets `SHAREPOINT_SITE_ID`. **Gap:** these texts give no fix. |
| "SharePoint upload failed for <name>: <upstream text>" (502) | Microsoft Graph refused or failed; the text of its answer is included | Retry; if it repeats, give the text to the technical owner. **Gap:** shows upstream text. |
| "The file is no longer in SharePoint — it may have been moved or deleted there. Ask the uploader to attach it again." | Missing file | Re-attach |
| "SharePoint did not return the file (it may be busy or the portal's SharePoint connection was refused). Try again in a minute; if it keeps failing, ask IT to check the portal's SharePoint connection." | Upstream busy or refused | Retry, then IT |
| "SharePoint could not open a preview of this file (format not supported or SharePoint busy). Use Download to open it on your computer." | Preview not possible | Use Download |

### 11.8 Imports
| Message | Meaning | Fix |
|---|---|---|
| "Could not read the file as UTF-8 text — save it as CSV (UTF-8) from Excel and try again." (422) | Wrong encoding | Save as CSV UTF-8 |
| "The CSV file has no header row." / "The CSV file has no data rows." (422) | Empty or wrong file | Use the template |
| "Your role limits <fields>, and the import file sets <them> row by row — add the customer organizations and inquiries from their forms, or ask an admin to widen <them> for your role in Organization › Role & Permissions › CRM › Visibility." (422) | Visibility rules conflict with the import | Use forms, or ask an admin |
| "Upload an .xlsx file — download this version's template, fill it in and upload it back." (400) | Wrong file type for plan upload | Use the template |

### 11.9 Procurement and Store
| Message | Meaning | Fix |
|---|---|---|
| "Vendor invoice no. '<n>' of <vendor> is already received on GRN <no> — the same bill can't be received twice. Check the number on the bill; if the earlier GRN was entered wrongly, reverse it first." (409) | Duplicate bill | Check the number or reverse the earlier receipt |
| "Enter the delivery challan date too — it is printed next to the challan number." (422) | Missing date | Fill it |
| "Line #<n> is no longer on PO <no> — reload the PO and amend again." (409) | Stale amendment | Reload |
| "The PO was cancelled after this amendment was raised, so it can't be applied — reject it." (409) | Amendment on a cancelled PO | Reject the amendment |
| "Not enough batch stock of '<item>' in <location>: <n> Free in issuable ..." | Issue larger than stock | Lower the quantity or receive stock |

### 11.10 Background jobs and monitor
| Message | Meaning | Fix |
|---|---|---|
| "No background job '<id>' is registered on this server." (404) | Unknown job id | Reload the monitor |
| "'<label>' is not safe to re-run by hand (a second run could create duplicate records). It runs again at its next scheduled time." (409) | Job is not marked safe to repeat | Wait for the schedule |
| "This job is running right now — wait for it to finish, then re-run if needed." (409) | Already running | Wait |

### 11.11 Other services
| Message | Meaning | Fix |
|---|---|---|
| Sales routes answer 410 "Sales Orders were removed on 2026-10-30. Projects are created in Project Management > All Projects > + Create Project." | Retired module (by owner decision) | Create the project in Project Management |

## 12. Checklist for a new error
1. Is there a real reason a person can act on? Say it, with the limit or rule, and what to do.
2. Use the right status (section 6). A conflict is 409, a rule in a form is 422, a missing right is 403 with where to get it.
3. Never include stack traces, exception names or SQL in `detail`.
4. For a database rule a user can break, extend `core/db_errors.py` instead of catching in the route.
5. In the web app read the message with `extractErrorMessages`; in the mobile app go through `ApiClient.describe`.
6. Add a row to section 11 if it is common.

## Open points
- Gap: `extractErrorMessages` returns `err.message` when a reply has no `detail` (for example an HTML 502 page from a gateway); for such replies the user can see the library text "Request failed with status code 502". Its final fallback "Something went wrong. Please try again." is also generic (`frontend/src/lib/validation.ts`).
- Gap: the mobile app hides the text of 5xx replies, so the error reference is not shown on mobile.
- Gap: "Bad request." and the SharePoint "not configured" messages give no reason or fix; some SharePoint messages include the upstream response text.
- Gap: `error_id` and `rid` are not linked.
- verify: database error messages stored in `system_error_logs.message` can contain statement parameters (business data).
- verify: which screens show the message in a banner, a field line or a dialog (not audited here).
- verify: the exact text and status for "Not enough batch stock" (status taken as 4xx).
- verify: that 404 is used for records outside a user's scope (the class `SecurityErrorHandler` in `error_handler.py` describes this but is not wired to the app).

## Related documents
- [Troubleshooting and known issues](troubleshooting-and-known-issues.md) · [Monitoring and alerting](monitoring-alerting.md) · [Operations runbook](runbook.md) · [Incident runbook](incident-runbook.md)
- [Platform overview](../02-modules/platform/overview.md) · [Access and permissions](../02-modules/platform/access-and-permissions.md) · [Security](../04-security/security.md) · [API reference: main](../12-reference/api/main.md)
