---
doc_id: ERP-COD-001
title: Code documentation guide
category: Code
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, reviewers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Code documentation guide

## 1. Purpose
How the code is organised and the patterns every developer must know before changing it: access guards, data scope, approvals, notifications, scheduled jobs, managed documents, number series and optimistic locking. It uses the real function and class names, so you can open the file and read the code. It also tells you how to find any function or class and how to write docstrings and comments.

Rules about what a change must do are in [Coding standards](coding-standards.md). Folder layout is in [Project structure](project-structure.md).

## 2. How to find any function or class
1. Decide the area. Backend areas match `backend/app/modules/<area>`: accounts, crm, design, electrical, erp, hr, hydraulic, main, maintenance, organization, p2p, production, products, projects, quality, rnd, sales (retired), store, typing_assist. Shared code is split into: `platform-core` (`app/core`), `platform-middleware`, `platform-tasks` (scheduled jobs), `platform-utils`, `platform-db`, `platform-auth`, `platform-cli`, `platform-services`, `platform-root`, `platform-modules`.
2. Open the index: [Code reference](../12-reference/code/README.md). It links one file per area: `backend-<area>.md`. Each lists the Python files with their classes and functions. Frontend routes, components and libraries are in [frontend.md](../12-reference/code/frontend.md).
3. For an endpoint, start in the [API reference](../12-reference/api/README.md) (`api/<area>.md`) and follow the router file named there. For a table, use the [Database dictionary](../12-reference/database/README.md).
4. For a permission id, an approval type, a notification event or a job, use the generated lists: [Permissions](../12-reference/permissions.md), [Approval types](../12-reference/approval-types.md), [Notification events](../12-reference/notification-events.md), [Scheduled jobs](../12-reference/scheduled-jobs.md).
5. In the editor, search for the name. Registration functions are called at import time, so searching for `register_transaction(`, `register_scoped(`, `register_event(`, `register_direct(` or `register_features(` lists every declaration.
6. For a frontend call, open `frontend/src/lib/api.ts` and find the `<module>Api` object; the path equals the router prefix plus the route path.

The generated files change every Friday; do not edit them by hand.

## 3. Request path through the backend
```mermaid
flowchart LR
  A[Browser or app] --> B[Middleware: gzip, request protection, audit context, logging, trusted host, CORS, CSRF origin, idempotency, optimistic lock, record refs]
  B --> C[Router in modules/area/routes]
  C --> D[Guard: require_tab_action or require_feature_action]
  D --> E[Scope: apply_scope or ensure_in_scope]
  E --> F[Handler or service: validate, change, audit, notify]
  F --> G[db.commit once]
  G --> H[Response with signed record refs]
```
Figure 1. One API request. Order in the table below is the order the code runs inside the router; the middleware list is in [Configuration](configuration.md#6-build-and-runtime-configuration-layer-2).

| Step | What happens | Code |
|---|---|---|
| 1 | Session user is loaded from the cookie or bearer token | `get_current_user` in `modules/main/routes/auth.py` |
| 2 | A database session is opened per request | `get_db` in `app/db/session.py` |
| 3 | Permission guard checks the matrix | `core/permissions.py` |
| 4 | Data scope limits which records are visible | `core/data_scope.py` |
| 5 | Handler changes data, writes audit, notifies | module routes and services |
| 6 | One commit; errors are translated to readable text | `core/db_errors.py`, `middleware/error_handler.py` |
| 7 | Response gets a `<key>_ref` next to each id when the client sent `X-Record-Refs: 1` | `middleware/record_refs.py`, `core/record_ref.py` |

## 4. Patterns every developer must know

### 4.1 Permission guards (`backend/app/core/permissions.py`)
Permission ids have the form `module:tab:action`; features inside a tab add a third level. The catalogue is `MODULES` in `core/permission_registry.py`; sub-tab, section and action entries are declared with `register_features(module_key, tab_key, *features)` in `core/features/<module>.py`.

| Name | Use |
|---|---|
| `require_app_access(app)`, `require_any_app_access(...)` | Whole-module gate; can be put on the router |
| `require_tab_access(module, tab)` | View a tab |
| `require_tab_action(module, tab, action)` | Create, edit, delete, approve, submit, cancel |
| `ensure_tab_action(user, module, tab, action)` | Same check inside a handler, when the record decides |
| `require_feature_action(...)`, `ensure_feature_action(...)` | Sub-tab, section or action inside a tab |
| `ensure_can_delete(user, record, module, tab, what)` | Needs the delete action and an own record (admins any); owner name from `record_owner_id` |
| `PermissionDenied`, `GRANT_HINT` | The refusal carries the permission id; the message tells the user to ask an admin to add it to a role |

Deny by default. The matrix tick alone decides authority (owner decision 2026-11-14). On the frontend the same ids are read through `useRequireApp` (page), `useCan` with `can`, `canFeature`, `canDelete` (buttons) and `filterTabsByAccess` (navigation).

### 4.2 Data scope (`backend/app/core/data_scope.py`)
Permission says what a person may do; scope says on which records.
- Declare once per record table, usually in the module's `access.py`: `register_scoped(Model, "module_key", entity_type=..., owner=(...), assigned=(...), branch=..., department=..., label=...)`. Example: the purchase request, purchase order and RFQ declarations in `modules/p2p/access.py`.
- Every list: `apply_scope(query, user, Model)`. Every single-record read or action: `ensure_in_scope(db, user, record)`. Related helpers: `scope_filter`, `in_scope`, `user_scope`, `effective_scopes`, `can_change`, `ensure_can_change`.
- Edit and delete have their own scope per module (`user_edit_scope`).
- When a role sets no scope, `Settings.DEFAULT_DATA_SCOPE` applies (`assigned`: own, assigned, and anything the user approves). Admins see the whole organization.
- A model that is not registered raises `RuntimeError` in `scope_filter`; register it, do not bypass.
- Modules whose `access.py` registers scope or approvals today: accounts, crm, electrical, erp, hydraulic, maintenance, p2p, projects, store. Other modules declare scope next to their routes. verify: the exact place per module.

### 4.3 Approval engine (`backend/app/modules/organization/services/approval_engine.py`)
Every approval goes through the engine. There are no module-local approver lists.
- Register a document type once, at import time: `register_transaction(TransactionType(key, module_key, subtab_key, label, entity_type, url, context_fields, default_stages=[StageDef(...)], on_decided, ...))`. `module_key` and `subtab_key` must be a real tab. Real examples: "New machine" and "Service request closure" in `modules/erp/access.py` (default stage names the Partners).
- Workflows start switched off: `WORKFLOWS_ON_BY_DEFAULT = False`; `ensure_workflow(db, key)` creates the row when needed.
- Functions: `submit(db, key, entity_id=..., requester=..., title=..., reference=..., amount=..., context=...)` (refuses a second pending request and refuses when nobody can approve), `decide(db, request_id, user, "approve" or "reject", comment)`, `cancel`, `cancel_for_entity`, `reassign_step`, `reassign_pending`, `decided_by_me`.
- `on_decided` applies the business effect (for example the status change). Keep it repeat-safe and inside the same transaction.
- The person who prepared the document cannot approve it, admins included (pass `exclude_user_ids`). Admin is never an approver by being admin (owner decision 2026-11-04). Partners (`User.is_partner`) are the top approvers.
- Approval requests are the one place that sends Teams messages by default.
- UI: `ApprovalPanel` and `ApprovalBanner` on the frontend; central page `dashboard/approvals`.

### 4.4 Notifications
Four mechanisms, all bell-first:
| Mechanism | Code | Who receives |
|---|---|---|
| Direct message | `notify_user(db, user_id, title, message, notification_type, entity_type=..., entity_id=..., teams=False)` and `broadcast_notification(...)` in `app/utils/notifications.py` | People the code names (assignee, requester, approver) |
| Role event | `register_event(module, key, label, trigger, access, default_channels=..., kind=...)` in `core/events/<module>.py`; sent with `notify_event` in `core/notification_events.py` | Members of roles subscribed in Role > Notifications who hold the `access` grant and can open the record. The person who caused it is never notified |
| Declared direct type | `register_direct(module, notification_type, label, recipient, trigger, ...)` in `core/events/direct_*.py` | The same people as a direct message, but the channels become configurable |
| Per-module rules | `core/notify_rules.py` | "Notify these people" rules kept per module |

Rules: `teams=True` only for approval requests and reminders (owner decision 2026-11-03). Types ending `_created`, `_updated`, `_deleted` are suppressed (`_is_suppressed`); name an event by what the person must do. Teams sending runs on a background pool and never blocks a request. Imports send one summary notice, not one per row. A new direct type is registered with `register_direct`, or it does not appear in the role screen. Generated list: [Notification events](../12-reference/notification-events.md).

### 4.5 Scheduled jobs (`backend/app/core/jobs.py`, `backend/app/tasks/*.py`, `backend/app/main.py`)
- A job function lives in `app/tasks/<name>.py`, opens its own `SessionLocal()` and closes it.
- It is scheduled in `app/main.py` with `scheduler.add_job(...)` (APScheduler) and described in `JOB_INFO` (label and `idempotent` flag; `idempotent` is True only when a second run is harmless).
- `run_tracked` records runs and errors, takes a per-job lock on PostgreSQL so two workers do not run the same job, and notifies on repeated failure. `schedule_missed_runs` and `last_due_time` catch up runs missed during a restart (misfire grace 3600 seconds). `job_list` and `run_now` serve the admin monitor. `register_func` adds a job to the run-now table.
- Generated list: [Scheduled jobs](../12-reference/scheduled-jobs.md).

### 4.6 Managed documents (`backend/app/modules/main/services/managed_documents.py`)
System-generated documents are Word files kept in SharePoint, edited in Word, and available as PDF (owner decision: Word first, PDF second). The frontend action is "Save & Edit in Word" in `ManagedDocumentPanel`.
- A module registers one adapter per record type: `register(DocumentAdapter(entity_type, app, load, view_grant, edit_grant))`. `load(db, id, user, modify)` returns a `DocumentTarget` (entity id, revision, title, SharePoint folder, file name stem, a function that builds the `.docx`) and must raise 404 or 403 itself.
- Generic functions: `generate`, `open_for_edit`, `upload_revision`, `current_docx`, `current_pdf`, `changes` (compare versions), `state`, `sharepoint_folder`. The generic routes serve every registered type the same way, so a new document needs an adapter and a builder, not new routes.
- Registered in, for example, `crm/routes/activities.py`, `erp/routes/projects.py`, `store/routes/stock_transfers.py`, `p2p/reports/purchase_order.py`, `hr/routes/registers.py`.
- Word builders live in each module's `reports/` folder (python-docx).

### 4.7 Number series
| Need | Use |
|---|---|
| `PREFIX-0001` style ids | `next_sequential_id(db, prefix=..., column=Model.col)` in `core/sequential_id.py`. Takes a PostgreSQL advisory lock on the prefix before reading the maximum; released at the end of the transaction |
| Purchase numbers | `_lock_number_series` in `modules/p2p/service.py` |
| Project (PEW) numbers | `next_pew_number`, `normalise_serial`, `pew_number_taken` in `core/pew_numbers.py` (one series; typed serials such as a suffix letter are accepted; owner decision 2026-10-26) |
| Finance vouchers | `next_number(db, prefix, d, width=4)` in `modules/accounts/services/fiscal.py` (financial-year series) and `ledger_for(db, role)` in `services/ledgers.py` |
| Item codes | One global series that is never reused (owner decision 2026-10-30) |

Generate the number inside the transaction that inserts the row, then commit. Number columns have a unique index as the last defence.

### 4.8 Optimistic locking (`backend/app/core/optimistic_lock.py`)
- The model carries `lock_version` (SQLAlchemy `version_id_col`) and `lock_changed_by_id`.
- The frontend (`src/lib/lockVersion.ts`, `src/lib/api.ts`) sends `X-Lock-Version` on the next save of the same document. `OptimisticLockMiddleware` and `parse_target` compare it; a stale save returns 409 with who changed it and when (`message_for`, `conflict_response`, `StaleRecordError`).
- To lock a new document: add its API path prefix to `LOCKED_PATHS`, a label to `_LABELS`, and `version_id_col` to the model; `register_locked_models()` and `setup_lock_handlers()` wire it.
- Today: purchase orders, production BOMs, design BOMs, journal entries, vendor invoices, HR employee profiles.
- Related protection against double saves: `IdempotencyMiddleware` with the `Idempotency-Key` header.

### 4.9 Other shared helpers
| Helper | Where | Purpose |
|---|---|---|
| Signed links | `encode_ref`, `decode_ref`, `add_refs` in `core/record_ref.py`; `recordPath`, `recordHref`, `useRecordId` in `frontend/src/lib/recordRef.ts` | Page links never show a raw id; an edited link shows "Invalid link" |
| Audit | `register_audited` in `core/audit.py` (declarations in `core/audit_registry.py`); `AuditLog` rows elsewhere; `AuditContextMiddleware` fills address, agent and session | Who changed what |
| Settings screens | `register_module_settings`, `SettingSpec`, `make_settings_router` in `core/settings_framework.py` | Gear icon settings per module |
| Database errors | `describe_db_error` in `core/db_errors.py` | Readable reasons for duplicate, too long, missing, linked |
| Stage rules | `check_stage_move`, `ensure_no_live_order` in `crm/services/stage_guard.py` | Every CRM stage or status change |
| Duties | `core/sod_rules.py`, `core/assignee_rules.py` | Segregation of duties and assignee rules |
| Reports | `core/reporting/` (`engine`, `registry`, `providers`, `xlsx`) | Shared reporting and Excel export |
| Frontend errors | `extractErrorMessages` in `frontend/src/lib/validation.ts` | Show every server message |
| Form drafts | `useFormDraft`, `DraftBanner` | Keep an unsaved create form |

## 5. Docstring and comment conventions
1. **Module docstring** at the top of each non-trivial backend file: what the module is for, the rules it enforces, and the decision with its date when an owner decision shaped it. Good examples: `core/optimistic_lock.py`, `core/notification_events.py`, `core/settings_framework.py`, `cli/check_db.py` (names the two incidents with dates and the exit codes).
2. **Function docstring** for every public function that other modules call: one summary line, then only what is not obvious from the name and types (side effects, what it raises, locking, whether it commits). Private helpers start with `_` and need a docstring only when the logic is not obvious.
3. **Comments explain why, not what.** Name the incident, decision or owner date that forced the code ("added 2026-10-19 after ..."). Do not narrate the next line.
4. **Registration blocks** (`register_transaction`, `register_event`, `register_features`) carry a human-readable `label`, `description` or `trigger` in plain business words; these texts appear in the role editor and approval screens, so they follow the wording rules: no SAP words, no transaction codes.
5. **User-visible strings** (errors, notifications, e-mails, tours, help) follow the content rules: real reason plus how to fix; field, button and screen names exactly as shown in the application.
6. **Type hints** on public functions; Python 3.12 compatible; import every annotation type.
7. **TODO** comments name what is missing and the decision that blocks it (as in `settings_framework.py`). Do not leave unexplained TODOs.
8. **Frontend:** a short comment above a component says its job and its data source; shared components list their props in the type, not in prose. Keep `data-tour` ids stable and comment when an id is used by a tour.
9. **Never** write secrets, tokens, connection strings, addresses or personal data into code, comments, tests or docstrings.
10. **Tests:** the module docstring states the rule under test and its date (see `test_approval_save_guards.py` for the pattern).
11. When you add a pattern that others must use, add it to this guide in the same change.

## Open points
- verify: the docstring of `core/optimistic_lock.py` lists sales orders as covered, but `LOCKED_PATHS` has no sales order entry; the docstring should be corrected in code.
- verify: some code comments use a legacy vendor-style label for optimistic locking; they are not user-visible but should use plain words.
- verify: `modules/design/access.py` exists but contains no `register_transaction` or `register_scoped` call; design scope and approvals are wired elsewhere. Confirm before telling a new developer where to look.
- verify: which modules outside the nine with an `access.py` declare scope, and where.
- verify: the exact set of event files imported at start (`core/events/__init__.py`).

## Related documents
- [Coding standards](coding-standards.md) · [Project structure](project-structure.md) · [Development setup](development-setup.md)
- [Code reference](../12-reference/code/README.md) · [API reference](../12-reference/api/README.md) · [Permissions](../12-reference/permissions.md)
- [Permission matrix](../04-security/permission-matrix.md) · [Architecture](../01-architecture/architecture.md) · [LLD](../01-architecture/lld.md)
