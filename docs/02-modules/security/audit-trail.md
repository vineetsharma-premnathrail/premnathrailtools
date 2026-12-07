---
doc_id: ERP-MOD-SEC-011
title: Security - Audit trail
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, auditors, developers, support staff
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/core/audit.py, backend/app/core/audit_context.py, backend/app/core/audit_registry.py, backend/app/modules/organization/routes/company.py, backend/app/modules/organization/services/approval_engine.py, backend/app/modules/main/models/audit_log.py, backend/app/modules/organization/routes/audit_log.py, backend/app/modules/organization/schemas/audit_log.py, backend/app/modules/main/services/basis_log.py, backend/app/modules/main/routes/basis.py, backend/app/modules/main/routes/grc.py, backend/app/modules/main/routes/users.py, backend/app/modules/organization/services/security.py, backend/app/middleware/error_handler.py, backend/app/core/jobs.py, frontend/src/app/dashboard/organization/audit-logs/page.tsx, frontend/src/components/erp/ServiceRequestTimeline.tsx
---

# Security - Audit trail

This document describes how changes are recorded, what a record contains, which data is covered automatically, who can read the trail, and what is not recorded. Request-level protection is in [request-protection-and-headers.md](request-protection-and-headers.md). The Security & Sessions screen, which reads sign-in rows of this trail, is in [security-settings-and-device-apps.md](security-settings-and-device-apps.md). Approval decisions are in [approval-engine-and-workflows.md](approval-engine-and-workflows.md).

Generated references: [Organization API](../../03-reference/api/organization.md), [Platform main API](../../03-reference/api/platform-main.md), [Main tables](../../03-reference/database/main.md), [permissions](../../03-reference/permissions.md).

## 1. Overview: two mechanisms, one table

All records go into one table, `audit_logs` (`backend/app/modules/main/models/audit_log.py:22`). Rows are produced in two ways.

| Mechanism | How it works | Source |
|---|---|---|
| Automatic, ORM level | Every model registered with `register_audited` gets a row for each insert, update and delete made through the ORM, from any code path (routes, provisioning, background jobs). No route needs to remember to log | `backend/app/core/audit.py:1` to `backend/app/core/audit.py:21` |
| Explicit | A route or service adds an `AuditLog` row itself, or calls `record_audit`, with its own action and summary text. This is how CRM, ERP, Procurement, Accounts, HR, user and role changes are logged | `backend/app/core/audit.py:304` to `backend/app/core/audit.py:323`, for example `backend/app/modules/crm/routes/inquiries.py:131`, `backend/app/modules/p2p/routes/p2p_requests.py:236`, `backend/app/modules/accounts/routes/_common.py:16` |

The module comment of the automatic mechanism names the older per-route helpers (CRM, ERP, Procurement) as the other mechanism (`backend/app/core/audit.py:6`).

## 2. What a record contains

Columns of `audit_logs` (`backend/app/modules/main/models/audit_log.py:24` to `backend/app/modules/main/models/audit_log.py:56`):

| Column | Meaning |
|---|---|
| `id` | Row number |
| `entity_type` (up to 100 characters, indexed), `entity_id` | What the row is about |
| `action` (up to 50 characters) | What happened |
| `field_name`, `old_value`, `new_value` | Text. For automatic rows `old_value` and `new_value` are JSON of the changed fields |
| `summary` | One-line sentence shown in the screens |
| `performed_by_id`, `performed_at` | Acting user (nullable, so a system action has none) and time (server default) |
| `module_key` (indexed), `subtab_key`, `branch_id`, `department`, `status`, `result`, `reason`, `attachment_url`, `retention_date` | Optional classification fields, set only by call sites that choose to |
| `ip_address` (64), `user_agent` (255), `session_id`, `api_source` | Request context, filled automatically on insert |

Request context. A middleware stores the client IP, the `User-Agent` header and the refresh-token cookie in request-scoped variables (`backend/app/core/audit_context.py:79` to `backend/app/core/audit_context.py:101`). The IP is derived with the same trusted-proxy rule as the rate limiter, so a client cannot choose the address that is recorded (`backend/app/core/audit_context.py:81` to `backend/app/core/audit_context.py:85`; see [request-protection-and-headers.md](request-protection-and-headers.md) section 4.3). When a row is inserted, `ip_address`, `user_agent` (cut to 255 characters), `api_source` (`web_app` or `bearer_token`, set by the sign-in dependency) and `session_id` are filled if the caller did not set them. The session is found by hashing the refresh-token cookie and looking it up in `user_sessions`, only when a row is written (`backend/app/modules/main/models/audit_log.py:59` to `backend/app/modules/main/models/audit_log.py:97`; hashing and lookup of the refresh-token cookie at `backend/app/modules/main/models/audit_log.py:76` to `backend/app/modules/main/models/audit_log.py:88` and `backend/app/core/audit_context.py:32` to `backend/app/core/audit_context.py:37`; the source value at `backend/app/core/audit_context.py:57` to `backend/app/core/audit_context.py:65`). Outside a request (background jobs, scripts) these fields are empty. The same per-request state also holds the HTTP method; `get_request_method()` returns it (or nothing outside a request) so a data-scope rule can be read-only, as the Procurement PO desk scope is (`backend/app/core/audit_context.py:51`, `:89`, `backend/app/modules/p2p/access.py:67`). It is not written to the audit row.

The acting user is set by the authentication dependency into a per-request dictionary, because dependencies run in a copy of the context (`backend/app/core/audit_context.py:16` to `backend/app/core/audit_context.py:21`, `backend/app/core/audit_context.py:68` to `backend/app/core/audit_context.py:76`).

## 3. Automatic audit: rules

| Rule | Behaviour | Source |
|---|---|---|
| Trigger | After each ORM flush, for objects that are new, changed or deleted and whose class is registered | `backend/app/core/audit.py:256` to `backend/app/core/audit.py:284`, `backend/app/core/audit.py:301` |
| Insert | Action `created`; `new_value` holds a snapshot of the loaded column values | `backend/app/core/audit.py:263` to `backend/app/core/audit.py:266` |
| Update | Action `updated`; `old_value` and `new_value` hold only the changed fields. When exactly one field changed, `field_name` names it. A change that alters nothing is skipped | `backend/app/core/audit.py:143` to `backend/app/core/audit.py:159` (no-op skip at `backend/app/core/audit.py:155`, `backend/app/core/audit.py:273` to `backend/app/core/audit.py:274`), `backend/app/core/audit.py:248` (field name) |
| Soft delete and restore | A flip of `is_deleted` alone is logged as `deleted` ("deleted (record retained)") or `restored` | `backend/app/core/audit.py:14`, `backend/app/core/audit.py:275` to `backend/app/core/audit.py:277`, `backend/app/core/audit.py:236` |
| Hard delete | Action `deleted`; `old_value` holds the full snapshot so the record can be rebuilt; summary ends "permanently deleted" | `backend/app/core/audit.py:281` to `backend/app/core/audit.py:284`, `backend/app/core/audit.py:235` |
| Child rows | A registered child (line item, result) is logged against its parent: `entity_type` and `entity_id` become the parent's and the action becomes `<child action>_added`, `_updated` or `_removed` (`restored` for a restore) | `backend/app/core/audit.py:53` to `backend/app/core/audit.py:59`, `backend/app/core/audit.py:220` to `backend/app/core/audit.py:226` |
| Ignored fields | `created_at`, `updated_at`, `deleted_at`, `lock_version`, `lock_changed_by_id` are never logged | `backend/app/core/audit.py:39` |
| Skip hook | A registration may skip a row, used for stock ledger postings already covered by their source document | `backend/app/core/audit.py:60` to `backend/app/core/audit.py:62` |
| Summary text | "<label> <reference> created / updated / permanently deleted / deleted (record retained) / restored"; for an update the first four changed fields are spelled "field (old → new)" followed by "+N more"; values over 60 characters are cut; user-reference fields are shown as names | `backend/app/core/audit.py:41` to `backend/app/core/audit.py:43`, `backend/app/core/audit.py:166` to `backend/app/core/audit.py:253` |
| Written how | One insert through the Core connection in the same transaction as the change, so a rolled-back change leaves no audit row | `backend/app/core/audit.py:289` to `backend/app/core/audit.py:298` |

### 3.1 Redaction

Values of a column whose name contains one of the words `pan`, `uan`, `esic`, `aadhaar`, `aadhar`, `password`, `passwd`, `ssn`, or contains `account_no` or `account_number`, are masked when the value is a string: only four dots and the last four characters are stored (shorter values become four dots). This applies to both old and new values and to snapshots. Non-text values with such names (flags, counters, timestamps, for example a lock-until time) keep their value (`backend/app/core/audit.py:105` to `backend/app/core/audit.py:129`). The bank account registration also masks the account number inside the summary reference (`backend/app/core/audit_registry.py:562`, `backend/app/core/audit_registry.py:563`).

The masking applies to the automatic mechanism only. Explicit rows contain whatever text the calling route wrote.

### 3.2 Limits stated by the code

- A bulk `Query.update()` or `Query.delete()` bypasses ORM events and is not captured; audited models must be changed through loaded instances (`backend/app/core/audit.py:17`, `backend/app/core/audit.py:18`).
- The snapshot reads only already-loaded state and never triggers a lazy load during a flush (`backend/app/core/audit.py:132` to `backend/app/core/audit.py:140`). A column not loaded at that moment is absent from a snapshot.

## 4. Models covered automatically

The registrations are in `backend/app/core/audit_registry.py`, imported once from `backend/app/main.py:538`. The table gives the module key and the source range of each group. Individual models are listed in the file; a new model is added by one `register_audited` call, with no change to its routes (`backend/app/core/audit_registry.py:1` to `backend/app/core/audit_registry.py:3`).

| Module key | Covered (entity groups) | Source |
|---|---|---|
| `quality` | NCR (and its approvals), CAPA (actions, team, linked NCRs), customer complaint, inspection (results, attachments), inspection plan and lines, rejection, quality standard, checklist and items, supplier scorecard, approved vendor, vendor audit, quality document, characteristic, defect and disposition codes, master list values, settings, inspection lot (results), first article, inspection call | `backend/app/core/audit_registry.py:129` to `backend/app/core/audit_registry.py:190` |
| `store` | Item, item category, store location, bin, before-PO receipt, material issue and return (with lines), stock transfer, stock adjustment, stock reservation, valuation event, stock ledger entry | `backend/app/core/audit_registry.py:193` to `backend/app/core/audit_registry.py:239` |
| `organization` | Company (addresses, contacts, financial years, documents), plant (addresses, user assignments, documents), department, cost centre | `backend/app/core/audit_registry.py:242` to `backend/app/core/audit_registry.py:275` |
| `hr` | Grade, designation, shift, holiday, leave type, employee profile, lifecycle event (checklist items), checklist template, leave balance, leave request, attendance and regularization, asset and assignment, visitor, travel request, expense claim (lines), safety incident (people, CAPA actions), overtime | `backend/app/core/audit_registry.py:278` to `backend/app/core/audit_registry.py:323` |
| `rnd` | R&D project, feasibility study, document, requirement, requirement revision | `backend/app/core/audit_registry.py:326` to `backend/app/core/audit_registry.py:332` |
| `production` | Workstation, BOM (components, operations), work order (materials, operations, time logs), RRV build (stages, tests), rework order | `backend/app/core/audit_registry.py:335` to `backend/app/core/audit_registry.py:370` |
| `electrical` | Electrical job (stages, BOM lines, panels, cables, drawings and revisions, tests, issues, documents) | `backend/app/core/audit_registry.py:373` to `backend/app/core/audit_registry.py:411` |
| `design` | Design document (revisions, files), ECN (affected documents and BOMs, acknowledgements), engineering BOM (revisions, lines), ECR (items, votes), customer submission (lines, comments), design request, settings, team member, standard, standard part, template, approved make, checklist | `backend/app/core/audit_registry.py:414` to `backend/app/core/audit_registry.py:473` |
| `hydraulic` | System, component, circuit, BOM (lines), calculation, test (readings), maintenance plan, service record (spares), spare part, document | `backend/app/core/audit_registry.py:475` to `backend/app/core/audit_registry.py:497` |
| `maintenance` | Asset (bill of spares), request, PM plan (tasks, spares), work order (tasks, spares, labour), attachment | `backend/app/core/audit_registry.py:500` to `backend/app/core/audit_registry.py:531` |
| `sales` | Sales order (lines, delivery rows, billing milestones, amendments, extensions), approval, attachment. The module is retired; the registrations are kept so historic orders still read | `backend/app/core/audit_registry.py:533` to `backend/app/core/audit_registry.py:556` |
| `accounts` | Vendor, bank account, GL account, internal order, account group, GST rate, ledger role, bank guarantee, planned cash item, credit release, collection note, reminder letter, dispute. Journals, invoices and vouchers are deliberately not registered because their routes write explicit rows | `backend/app/core/audit_registry.py:558` to `backend/app/core/audit_registry.py:576` |
| `crm` | Finished product (specifications), product application, Knowledge Hub folder and file | `backend/app/core/audit_registry.py:578` to `backend/app/core/audit_registry.py:588` |

The stock ledger registration skips postings whose reference type is `material_issue`, `material_return`, `stock_transfer`, `stock_adjustment` or `work_order`, because those are captured by the source document (`backend/app/core/audit_registry.py:229` to `backend/app/core/audit_registry.py:239`).

No `register_audited` call was added to the registry since the last verification. Models added since then that are not registered, because their routes write explicit rows (section 5), are the Director signature (`PartnerSignature`) and the company stamp (`CompanyStamp`) of Company Info (`backend/app/modules/organization/models/partner_signature.py`, `backend/app/modules/organization/models/company_stamp.py`).

Models imported by the registry file but not registered, so not audited automatically: the lot photo (`QualityLotPhoto`), the RRV build event (`ProductionRrvEvent`) and the safety attachment (`HrSafetyAttachment`) (`backend/app/core/audit_registry.py:19`, `backend/app/core/audit_registry.py:47`, `backend/app/core/audit_registry.py:117`; no `register_audited` call names them).

## 5. Explicit audit rows

The count and list of call sites change often and are not typed here: search `AuditLog(` and `record_audit(` under `backend/app` (not the tests). Examples that matter for security:

| Event | Entity type and action | Source |
|---|---|---|
| Sign-in, blocked sign-in, sign-out | `login`: `login`, `login_failed`, `logout`; summary "<name> signed in (<channel>)", "Blocked sign-in for <name> (<channel>): <reason>", "Signed out"; IP and user agent set explicitly | `backend/app/modules/organization/services/security.py:98` to `backend/app/modules/organization/services/security.py:127` |
| Admin ends a session | `login`: `session_revoked` | `backend/app/modules/organization/routes/security.py:74`, `backend/app/modules/organization/routes/security.py:90` |
| Security settings changed | `security_settings`: `updated`, summary lists each key "old → new" | `backend/app/modules/organization/services/security.py:80` to `backend/app/modules/organization/services/security.py:84` |
| Role changes | `role`: action given by the caller, with before and after JSON; `user_permissions`: `update` when a role is added or removed for a user | `backend/app/modules/main/routes/roles.py:247` to `backend/app/modules/main/routes/roles.py:250`, `backend/app/modules/main/routes/roles.py:542` to `backend/app/modules/main/routes/roles.py:545` |
| User changes | Several rows in the user routes | `backend/app/modules/main/routes/users.py:246`, `backend/app/modules/main/routes/users.py:307`, `backend/app/modules/main/routes/users.py:387`, `backend/app/modules/main/routes/users.py:467`, `backend/app/modules/main/routes/users.py:528`, `backend/app/modules/main/routes/users.py:821`, `backend/app/modules/main/routes/users.py:877`, `backend/app/modules/main/routes/users.py:912` |
| Access review closed; separation-of-duties mitigation recorded or withdrawn | `access_review`: `closed`; `user_permissions`: `sod_mitigated`, `sod_mitigation_withdrawn` | `backend/app/modules/main/routes/grc.py:158`, `backend/app/modules/main/routes/grc.py:250`, `backend/app/modules/main/routes/grc.py:262` |
| Directors list, Director hierarchy, Director signature, company stamp | Entity type `company`: `partners_updated` ("... as director"), `director_hierarchy_updated`, `partner_signature_<verb>` ("... the signature of Director {name}"), `company_stamp_<verb>`. Each signature or stamp change also raises a security alert | `backend/app/modules/organization/routes/company.py:222`, `:291`, `:312`, `:391` |
| Approval decisions and open-approval changes | Entity type of the approved record: `submitted`, `approval_approved`, `approval_rejected`, `approval_returned` (the summary carries " [{return reason}]" when one was chosen), `approval_cancelled`, `approval_reassigned`, and `approvers_updated` when a change to roles, permissions, flags or heads re-resolves who an open stage waits for (written by the engine itself; the automatic refresh passes no actor, so the row has no acting user) | `backend/app/modules/organization/services/approval_engine.py:814`, `:1057`, `:1344` |
| HR record linked to a portal account | `hr_employee_profile`: `account_attached` ("Portal account {email} attached to HR record {name} by {admin}") | `backend/app/modules/hr/routes/employees.py:592` |
| Background job run by hand | `job_run`: `run_now` | `backend/app/modules/main/routes/basis.py:69` to `backend/app/modules/main/routes/basis.py:71` |
| Windows app published | `desktop_app`: `updated` | `backend/app/modules/organization/services/desktop_app.py:128` to `backend/app/modules/organization/services/desktop_app.py:131` |
| Mobile app release published, changed, deleted | `mobile_app_release`: `create`, `update`, `delete` | `backend/app/modules/organization/services/mobile_app.py:250` to `backend/app/modules/organization/services/mobile_app.py:254` |
| App password events | `login` rows written by the app lock service: `app_password_set` (set, reset or changed), `app_password_lockout`, `app_password_temp_used`, `app_password_temp_sent`; they carry the same entity type as sign-ins, so the Security & Sessions sign-in list shows them too | `backend/app/modules/main/services/app_lock.py:88` to `backend/app/modules/main/services/app_lock.py:91`, `backend/app/modules/main/services/app_lock.py:201`, `backend/app/modules/main/services/app_lock.py:210`, `backend/app/modules/main/services/app_lock.py:228`, `backend/app/modules/main/services/app_lock.py:265` |

## 6. Related logs that are not `audit_logs`

| Log | Table | Written by | Retention | Source |
|---|---|---|---|---|
| Refused requests (403) | `permission_denials` | HTTP exception handler on every 403: the user, the permission key, method, path, detail (up to 2000 characters). Identical refusals (user, key, path) within 600 seconds fold into one row with a repeat count; at most 120 new rows per minute process-wide | Deleted after 90 days | `backend/app/middleware/error_handler.py:227` to `backend/app/middleware/error_handler.py:233`, `backend/app/modules/main/services/basis_log.py:18` to `backend/app/modules/main/services/basis_log.py:25`, `backend/app/modules/main/services/basis_log.py:57` to `backend/app/modules/main/services/basis_log.py:98` |
| Unexpected server errors (500) | `system_error_logs` | Error handler: reference, method, path, query string with `t`, `token`, `code`, `password`, `secret`, `key`, `sig` values replaced by `***`, exception type, message (4000), trace (last 20000 characters), user, IP, user agent | Deleted after 90 days | `backend/app/modules/main/services/basis_log.py:101` to `backend/app/modules/main/services/basis_log.py:133`, `backend/app/middleware/error_handler.py:88` to `backend/app/middleware/error_handler.py:95` |
| Background job runs | `job_runs` | Job wrapper | Deleted after 90 days | `backend/app/core/jobs.py:98` to `backend/app/core/jobs.py:163`, `backend/app/modules/main/services/basis_log.py:136` to `backend/app/modules/main/services/basis_log.py:150` |
| Sessions | `user_sessions` | Sign-in and refresh | See [authentication-and-sessions.md](authentication-and-sessions.md) | `backend/app/modules/main/routes/auth.py:332` to `backend/app/modules/main/routes/auth.py:352` |
| Saved-request results | `idempotency_records` | Idempotency middleware | 24 hours | `backend/app/middleware/idempotency.py:38` |

Both logs write through their own database session, never the failing request's session, and never raise, so logging cannot turn a 403 or 500 into a different error (`backend/app/modules/main/services/basis_log.py:1` to `backend/app/modules/main/services/basis_log.py:6`, `backend/app/modules/main/services/basis_log.py:94`, `backend/app/modules/main/services/basis_log.py:129`). The prune function is run by the job `basis_log_prune`, daily at 01:15 (`backend/app/core/jobs.py:203` to `backend/app/core/jobs.py:215`).

## 7. Reading the trail

### 7.1 Audit Logs screen

Route `/dashboard/organization/audit-logs`, navigation label "Audit Logs" (`frontend/src/components/organization/OrganizationNav.tsx:22`). The page needs the Audit Logs tab of the Organization module (`frontend/src/app/dashboard/organization/audit-logs/page.tsx:113`). The page text states it is a read-only record that nothing can be added or edited manually (`frontend/src/app/dashboard/organization/audit-logs/page.tsx:158` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:160`).

| Element | Behaviour | Source |
|---|---|---|
| Statistics | Total Logs, Today, Last 7 Days, Most Active User (7d) | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:164` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:184` |
| Activity by Module | One chip per module with a count | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:186` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:197` |
| Filters | Free-text search over the summary; filter menu with Module and Action; Search button | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:202` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:214` |
| List | Newest first. Each row shows id, action, module chip, entity type and number, time, the summary, the actor as a link, change details, IP address, device or browser, session id and source | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:221` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:244` |
| Change details | An expandable block: "Changes (n)" with Field, Before, After for an update (open when 3 fields or fewer); "Record as it was before deletion" for a delete | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:63` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:101` |
| Row limit | The page calls the list without `limit` or `offset`, so it shows only the newest 200 rows (the endpoint default); there is no paging, and no date or entity filter in the screen, although the endpoint accepts them | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:129` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:133`, `backend/app/modules/organization/routes/audit_log.py:71` to `backend/app/modules/organization/routes/audit_log.py:72` |
| Insert rows | A row with only new values shows the details label "Values recorded" | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:79` |
| Empty text | "No audit logs match your filters." | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:219` |
| Error dialog | Title "Audit Logs Error"; fallback "Failed to load audit logs." | `frontend/src/app/dashboard/organization/audit-logs/page.tsx:136`, `frontend/src/app/dashboard/organization/audit-logs/page.tsx:162` |

Source labels: `web_app` is shown as "Web App" and `bearer_token` as "API Client (Bearer Token)" (`frontend/src/app/dashboard/organization/audit-logs/page.tsx:38` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:40`).

### 7.2 Endpoints

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/api/v1/organization/audit-logs` | Organization › Audit Logs tab (`audit_logs`, action view) | List with filters `module_key`, `action`, `entity_type`, `entity_id`, `performed_by_id`, `q`, `date_from`, `date_to`, `limit` (default 200, maximum 1000), `offset` | `backend/app/modules/organization/routes/audit_log.py:61` to `backend/app/modules/organization/routes/audit_log.py:101`, `backend/app/core/permission_registry.py:72` |
| GET `/api/v1/organization/audit-logs/dashboard` | Same | Totals, counts by action and by module, top five users of the last 7 days | `backend/app/modules/organization/routes/audit_log.py:104` to `backend/app/modules/organization/routes/audit_log.py:142` |
| GET `/api/v1/users/{user_id}/activity` | Feature `activity` (view) of Users | The last 200 rows performed by that user | `backend/app/modules/main/routes/users.py:591` to `backend/app/modules/main/routes/users.py:599` |
| GET `/api/v1/users/{user_id}/permission-history` | Same feature | The last 200 `user_permissions` rows for that user | `backend/app/modules/main/routes/users.py:567` to `backend/app/modules/main/routes/users.py:577` |
| Record history endpoints | Each module's own permission | Inquiry, tender, organization, project, service request, purchase requisition, journal entry and others return the rows of one record (see section 7.4) | see section 7.4 |

The generated list of all routes is in [Organization API](../../03-reference/api/organization.md).

Module classification. A row's module is its `module_key`; for older rows without one the entity type is mapped through a table in the route (project and service request to `erp`; PR, goods receipt and RFQ to `p2p`; organization, inquiry, tender and related to `crm`; user, permissions, branch, company, department to `organization`), merged with the entity types of the automatic registry; anything else is `other` (`backend/app/modules/organization/routes/audit_log.py:17` to `backend/app/modules/organization/routes/audit_log.py:48`).

### 7.3 Who can view and export

- View: the Audit Logs tab permission, which offers the single action `view` (`backend/app/core/permission_registry.py:31`, `backend/app/core/permission_registry.py:72`). Role and permission design is in [role-model-and-permissions.md](role-model-and-permissions.md).
- The list endpoint applies no data scope or module filter. A person with the tab sees the rows of every module, including the before and after values of every field of every audited record, except that masked fields stay masked (`backend/app/modules/organization/routes/audit_log.py:76` to `backend/app/modules/organization/routes/audit_log.py:101`).
- Export: no export endpoint or export button exists for the trail (the route file and the page contain neither).
- Edit and delete: no route edits or deletes an audit row. The only deletion of log rows is the 90-day prune of the other logs (section 6).

### 7.4 Per-record histories and timelines

Several screens show the rows of one record. Each endpoint applies the module's own permission and scope.

| Record | Endpoint | Gate | Source |
|---|---|---|---|
| Inquiry | GET `/{inquiry_id}/audit` | Feature "timeline" of Inquiries & Tenders, parent in scope. Returns id, action, summary, actor, time (no before and after values) | `backend/app/modules/crm/routes/inquiries.py:454` to `backend/app/modules/crm/routes/inquiries.py:476` |
| Purchase requisition | GET `/{pr_id}/audit` and `/{pr_id}/audit/{log_id}/document` | Requester or purchase access; feature "history"; record visible. Rows written before the requisition existed are not shown, because an id can be reused after a reset. The document route returns the uploaded PO PDF as it was at that entry and only to people who may see PO commercials | `backend/app/modules/p2p/routes/p2p_requests.py:1360` (history route), `backend/app/modules/p2p/routes/p2p_requests.py:1411` (document route) |
| Journal entry | GET `/{journal_entry_id}/history` | Feature "change_history" of Journal Vouchers, entry in scope; returns field name and old and new values | `backend/app/modules/accounts/routes/journal_entries.py:193` to `backend/app/modules/accounts/routes/journal_entries.py:207` |
| Service request | GET `/erp/service-requests/{id}/audit`, shown by the Audit Trail tab | Service module permissions | `backend/app/modules/erp/routes/service_requests.py:1121`, `frontend/src/components/erp/ServiceRequestTimeline.tsx:1` to `frontend/src/components/erp/ServiceRequestTimeline.tsx:20` |
| Other records | Tender, organization, quotation revision, project, PM project, R&D project and requirement | Each module's own gate | `backend/app/modules/crm/routes/tenders.py:401`, `backend/app/modules/crm/routes/organizations.py:504`, `backend/app/modules/crm/routes/workflow.py:717`, `backend/app/modules/erp/routes/projects.py:970`, `backend/app/modules/projects/routes/project.py:760`, `backend/app/modules/rnd/routes/project_milestones.py:68`, `backend/app/modules/rnd/routes/requirement_milestones.py:53` |

The Service Request timeline groups rows into categories such as "Status history" for display (`frontend/src/components/erp/ServiceRequestTimeline.tsx:27`, `frontend/src/components/erp/ServiceRequestTimeline.tsx:83`).

### 7.5 System Monitor views of the related logs

The System Monitor shows the refused-request log, the error log and the job runs (see [security-settings-and-device-apps.md](security-settings-and-device-apps.md)).

## 8. Retention

- `audit_logs` has a `retention_date` column and its schema returns it, but the code under `backend/app` writes it nowhere, and no job deletes `audit_logs` rows (`backend/app/modules/main/models/audit_log.py:47`, `backend/app/modules/organization/schemas/audit_log.py:28`; the prune function touches only `permission_denials`, `system_error_logs` and `job_runs`, `backend/app/modules/main/services/basis_log.py:136` to `backend/app/modules/main/services/basis_log.py:150`). In code the trail is kept without a time limit.
- Refused requests, server errors and job runs are kept 90 days (section 6). The error lookup message says an error may be "older than 90 days and pruned" (`backend/app/modules/main/routes/basis.py:120`).

## 9. What is not audited

- Reads. No row is written for viewing a record, exporting or downloading a file.
- Changes made by bulk `Query.update()` or `Query.delete()` (section 3.2).
- Models not registered in section 4, unless their routes write explicit rows. In particular the imported-but-unregistered models named in section 4 have no automatic rows.
- Fields not loaded at flush time (section 3.2) and the bookkeeping fields of section 3.
- Edits that happen outside the application (direct database changes).
- Refused requests are logged in `permission_denials`, not in `audit_logs`; and rate-limit or ban events of the request filter are written only to the server log (`backend/app/middleware/owasp.py:340`).
- Explicit-row routes are not complete by construction: a route that does not call the helper writes nothing, so coverage of CRM, ERP, Procurement and Accounts documents depends on each route.

## 10. Code observations

1. The Module filter of the Audit Logs screen offers only Organization, Service Module, CRM, Procurement, Quality, Store, Production, Hydraulic & Pneumatic, Design, R&D and Other. Rows of module keys `hr`, `accounts`, `maintenance`, `electrical` and `sales` (all registered in section 4) can be reached only through "All Modules" or search; the activity-by-module chip falls back to the raw key (`frontend/src/app/dashboard/organization/audit-logs/page.tsx:34` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:36`, `frontend/src/app/dashboard/organization/audit-logs/page.tsx:192`).
2. The Action filter offers a fixed list (`create`, `created`, `update`, `updated`, `delete`, `deleted`, `restored`, `approve`, `approved`, `reject`, `rejected`, `status_change`, `line_added`, `item_added`, `item_removed`, `member_added`, `member_removed`). Many real actions (`login`, `login_failed`, `session_revoked`, `run_now`, child actions such as `result_added`, `spec_revision`) are not in it, although the backend accepts any action text (`frontend/src/app/dashboard/organization/audit-logs/page.tsx:42` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:45`, `backend/app/modules/organization/routes/audit_log.py:79` to `backend/app/modules/organization/routes/audit_log.py:80`).
3. The old-module table in the list route does not contain the entity types `login`, `security_settings`, `role`, `desktop_app` and others; those rows carry an explicit `module_key` `organization`, so they classify correctly, but explicit rows that set no `module_key` (for example the inquiry rows at `backend/app/modules/crm/routes/inquiries.py:132`) rely on the mapping table (`backend/app/modules/organization/routes/audit_log.py:19` to `backend/app/modules/organization/routes/audit_log.py:25`).
4. Explicit rows vary in what they store. The purchase requisition rows put a status in `old_value` and `new_value` as plain text, while automatic rows store JSON; the screen shows plain text as "old → new" when the value is not JSON (`backend/app/modules/p2p/routes/p2p_requests.py:236` to `backend/app/modules/p2p/routes/p2p_requests.py:241`, `frontend/src/app/dashboard/organization/audit-logs/page.tsx:68` to `frontend/src/app/dashboard/organization/audit-logs/page.tsx:75`).
5. The masking applies by column name to string values only. A secret stored under a different column name, or inside a JSON text field, is stored in clear (`backend/app/core/audit.py:105` to `backend/app/core/audit.py:129`).
6. The Audit Logs list returns every module's before and after values to anyone with the single `view` tick, with no per-module restriction (section 7.3).
7. `retention_date` is a column that is never written (section 8).
8. The error log stores the exception message and trace, which the System Monitor shows in full to people with the System Monitor tab; the query string is redacted by a pattern list, but the message is not (`backend/app/modules/main/services/basis_log.py:122` to `backend/app/modules/main/services/basis_log.py:124`, `backend/app/modules/main/routes/basis.py:77` to `backend/app/modules/main/routes/basis.py:86`).

## 11. Open questions

1. Is a retention period required for `audit_logs` (for example by the quality certification the registry comments refer to)? In code the trail is never deleted and `retention_date` is unused. Looked at: `backend/app/modules/main/models/audit_log.py:47`, `backend/app/modules/main/services/basis_log.py:136`.
2. Should the Audit Logs screen offer the missing modules and actions in its filters (observations 1 and 2)?
3. Should the trail be exportable for auditors? No export exists in code (section 7.3).
4. Should the unregistered models be added to the registry (section 4)?
