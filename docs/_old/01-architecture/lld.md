---
doc_id: ERP-ARC-003
title: Low-level design
category: Architecture
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Developers who maintain or extend the portal
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Low-level design

## 1. Purpose
This document explains how the shared mechanisms are built in code, so a developer knows where to look and which rules to follow. Module-specific logic (for example service request states) belongs in the module documents under `../02-modules/`; table and route lists are generated into [../12-reference](../12-reference/README.md).

## 2. Backend layout
```
backend/
  alembic/            migrations (one linear chain, one head)
  app/
    main.py           app, middleware, routers, scheduler (shared registry)
    core/             cross-cutting rules (see section 4)
    middleware/       OWASP, CSRF, idempotency, record refs, errors, rate store
    auth/             Microsoft helpers (msal, Graph token), JWT helpers
    db/               engine, session, mixins
    utils/            SharePoint, email, notifications, GSTIN, document helpers
    tasks/            scheduled job functions
    cli/              check_db, set_admin (run by the entrypoint)
    modules/<area>/   models/ schemas/ routes/ [services/] [repositories/] [reports/] [tasks/]
    tests/            pytest suite
```
Module folders: `routes` (HTTP, dependencies, response shaping), `schemas` (pydantic), `models` (SQLAlchemy 2 declarative with `Mapped[...]`), optional `services` for business rules. Checked folder by folder on 2026-11-26. A `services` folder with code exists in `main`, `organization`, `store`, `hr`, `accounts`, `quality`, `rnd` and `crm` (the `crm` folder has no `__init__.py`). Only `main` has a `repositories` package (`user.py`). `typing_assist` is flat (`routes.py`, `service.py`) and `sales` is retired (models, `legacy.py`, `retired_routes.py`). The remaining modules (`erp`, `p2p`, `products`, `projects`, `design`, `electrical`, `hydraulic`, `maintenance`, `production`) have routes, schemas and models and keep logic in routes and flat helper files; some lack a `schemas` or `models` `__init__.py` (verify per module). This variation is accepted; add a `services` package when a route file becomes hard to read or a rule is shared.

## 3. Application assembly (`main.py`)
1. All models are imported so Alembic and the audit registry see them (a deleted or renamed model must be fixed in `alembic/env.py` and `main.py`, or the start-up fails).
2. `FastAPI(...)` is created. In production the API documentation routes (`/docs`, `/redoc`, `/openapi.json`) are switched off.
3. Middleware is added in this order; the last added runs first:

| Run order (outer to inner) | Middleware | Purpose |
|---|---|---|
| 1 | GZip (minimum 2048 bytes) | Compress large JSON |
| 2 | `OWASPMiddleware` | Rate limits, IP ban, record-guessing pause, body size, content type, injection and SSRF checks, security headers |
| 3 | `AuditContextMiddleware` | IP, user agent and session id for audit rows |
| 4 | `LoggingMiddleware` | Request logging |
| 5 | `TrustedHostMiddleware` | Host allow-list (`ALLOWED_HOSTS`) |
| 6 | `CORSMiddleware` | Allowed origins and headers (`ALLOWED_ORIGINS`) |
| 7 | `CSRFOriginMiddleware` | Origin or Referer check on cookie-authenticated unsafe requests |
| 8 | `IdempotencyMiddleware` | Replay of a retried save |
| 9 | `OptimisticLockMiddleware` | Stale-form protection target |
| 10 | `RecordRefMiddleware` | Signed references beside every id in JSON |

4. Error handlers: `setup_error_handlers` (database errors explained in plain words, 503 when the database is unreachable, generic text only for unknown errors) and `setup_lock_handlers`.
5. `/static` is mounted (company logo for emails; public by design).
6. Routers are included under `/api/v1`. Order matters where a fixed path must come before `/{id}` (comments in `main.py`). R&D routers use the prefix `/api/v1/rnd`. HR routers carry a `require_hr_module` dependency.
7. `GET /health` returns status, app name, version and environment (backend port only; not routed by the Next rewrite, which handles `/api/*`).
8. The `startup` event registers jobs and starts the scheduler; `shutdown` stops it.

## 4. Shared mechanisms (core)
### 4.1 Authentication and sessions
- `get_current_user` (in `modules/main/routes/auth.py`) accepts the `session_token` cookie or a `Bearer` header, loads the user, rejects deactivated and HR-exited users, and enforces the app lock.
- Access token: JWT (HS256), `ACCESS_TOKEN_EXPIRE_MINUTES` = 15. Refresh token: opaque, stored hashed in `user_sessions`, `REFRESH_TOKEN_EXPIRE_DAYS` = 30, renewed on every refresh (sliding), revocable, and a reused old token is detectable.
- Cookies: `HttpOnly`; with `SECURE_COOKIES=true` they are `Secure` and `SameSite=None` (needed inside the Teams iframe), otherwise `SameSite=Lax`.
- Sign-in entry points: `GET /auth/microsoft-login` and `/auth/callback` (code flow, server-side state with a cap of 500 pending states), `POST /auth/teams-token` (Teams and Android), `POST /auth/teams-exchange` (popup hand-off), `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`.
- `/auth/teams-token` checks: audience in an exact allow-list (`azure_api_audiences_set`), issuer prefix, tenant equality, RS256 signature against the tenant keys (cached), company e-mail domain when `DOMAIN_EMAIL` is set, user active, not exited in HR. Then a best-effort On-Behalf-Of exchange. There is no replay (`jti`) check in the current code (removed by owner decision 2026-10-27); older documents that mention it are wrong.
- App lock (`services/app_lock.py`): new sessions start locked; idle lock; five wrong tries lock for 15 minutes; locked sessions get HTTP 423.

### 4.2 Permissions (`core/permissions.py`, `core/permission_registry.py`)
- `MODULES` declares modules, tabs, features and actions once. Dependencies: `require_app_access(app)`, `require_any_app_access(...)`, `require_tab_access(module, tab)`, `require_tab_action(module, tab, action)`, feature checks (`can_feature`).
- Deny by default; admin passes. A denied call raises `PermissionDenied` (403) whose message names the module, tab and action and how to get it. The matrix tick alone decides (owner decision 2026-11-14).
- Permission modules match the UI modules (owner decision 2026-10-19).

### 4.3 Data scope (`core/data_scope.py`)
- Levels: `own`, `assigned`, `department`, `plant`, `multi_plant`, `organization`. A user gets the widest scope among their roles unless a personal override exists. Without any setting the default is `DEFAULT_DATA_SCOPE` = `assigned`.
- A module registers its record tables once with `register_scoped(Model, module_key, owner=..., assigned=..., branch=..., entity_type=...)`. Lists use `apply_scope(query, user, Model)`; single-record reads and writes use `ensure_in_scope(db, user, record)`.
- Approvers can always see what they approve (through `entity_type`).

### 4.4 Approval engine (`modules/organization/services/approval_engine.py`)
- Modules call `register_transaction(TransactionType(...))` at import time with key, module, tab, entity type, URL pattern, default stages and an `on_decided` callback.
- `submit()`, `decide()` and `cancel()` create and close `ApprovalRequest` and `ApprovalRequestStep` rows. The engine flushes but never commits; the calling route commits so the record status and the approval land together.
- Workflows are edited in Organization > Workflows. A workflow row is created the first time a type is used and is **off** until an admin switches it on (owner decision 2026-11-07). Delegation, escalation (`run_escalations`, hourly at minute 5), four-eyes and the tab approve/reject permission are applied inside the engine.
- E-mail approval: a signed token in the link opens `/api/v1/approvals/email`, a confirm page, never a GET approve (owner decision 2026-10-27).

### 4.5 Notifications
- `utils/notifications.py`: `notify_user` writes the bell row and, per channel rules, queues Teams and e-mail. Teams pushes and e-mails run on a pool of 8 background threads; e-mails wait for the transaction to commit and are dropped on rollback. Types ending in `_created`, `_updated`, `_deleted` are suppressed.
- `core/notification_events.py`: events declared per module in `core/events/*.py` with `register_event(...)`; role subscriptions (bell, email, Teams) in `Role.notification_events`; a user only receives an event if they hold its access permission and can open the record.
- `core/notify_rules.py`: admin rules per module Settings page (on/off, people, channels, extra addresses), bypassing the suppression.
- Direct notifications registered with `register_direct` take their channels from the role editor (owner decision 2026-11-03).

### 4.6 Scheduled jobs (`main.py`, `core/jobs.py`, `tasks/`)
- `BackgroundScheduler(timezone="Asia/Kolkata")`; 20 jobs added in `startup`, plus `access_governance_daily` and `basis_log_prune` added by `instrument_scheduler`. Times are in the generated [scheduled jobs](../12-reference/scheduled-jobs.md).
- Every job is wrapped by `run_tracked`: one `JobRun` row (start, end, status, rows, error), a per-process guard and a PostgreSQL session advisory lock (`pg_try_advisory_lock`) so a second worker or replica skips a run already in progress.
- `misfire_grace_time` 3600 s, `coalesce=True`, `max_instances=1`. On start, a job that was due in the last hour and has no `JobRun` since then runs once, 60 seconds after start (`schedule_missed_runs`).
- Two failed runs in a row send a bell notification to admins. Manual re-run is offered only for jobs marked idempotent. `maintenance_pm_scheduler` is not idempotent.
- Run records, errors and denials older than 90 days are pruned (`basis_log_prune`).

### 4.7 Audit (`core/audit.py`, `core/audit_registry.py`, `core/audit_context.py`)
- Models registered with `register_audited` (Quality, Store, Organization, and others in the registry) get an `audit_logs` row for every ORM insert, update and delete: updates store changed fields only, deletes store a full snapshot, soft-delete flips are logged as deleted or restored.
- Limit: bulk `Query.update()` and `Query.delete()` bypass ORM events and are not audited.
- Older modules (CRM, ERP, P2P, e-mail helpers) write `AuditLog` rows by hand; `before_insert` adds IP, user agent and session id from the request context.

### 4.8 Idempotency (`middleware/idempotency.py`)
- Applies to POST, PUT and PATCH outside `/api/v1/auth/` when the `Idempotency-Key` header (8 to 100 characters of letters, digits, `-`, `_`) is present and the user is signed in.
- First request inserts an `idempotency_records` row (state `in_progress`). Replies of 2xx JSON or text up to 2 MB are stored for 24 hours and replayed with header `Idempotent-Replayed: true`. Failures and file replies free the key. A request with the same key while the first runs returns 409 `idempotency_in_progress`; a stored reply that was too large returns 409 `idempotency_replayed`; a key reused for another path returns 422. An attempt stuck `in_progress` for 5 minutes is treated as dead.
- If the table is missing or the database call fails, the middleware lets the request through (fails open).

### 4.9 Optimistic locking (`core/optimistic_lock.py`)
- Tables with `lock_version` and `lock_changed_by_id` (SQLAlchemy `version_id_col`). The client sends `X-Lock-Version` on PUT, PATCH, POST and DELETE to the document URL.
- Covered paths (`LOCKED_PATHS`): P2P purchase orders, production BOMs, design BOMs, journal entries, vendor invoices, HR employee profiles. A stale save returns 409 with who changed it and when.

### 4.10 Signed record references (`core/record_ref.py`, `middleware/record_refs.py`)
- `encode_ref(id)` produces a 19-character URL-safe string: the id masked by a key derived from `SECRET_KEY` plus an 8-byte HMAC tag. `decode_ref` returns the id or `None` when altered.
- When the client sends `X-Record-Refs: 1`, JSON replies carry `<field>_ref` next to each id. The frontend resolves a reference with `GET /api/v1/refs/{ref}` (`recordPath`, `useRecordId`).
- References are not tied to a user; links shared in Teams or e-mail still work, and access is decided by permission and data scope on every call.

### 4.11 Managed documents (`modules/main/services/managed_documents.py`)
- Each module registers a `DocumentAdapter` for its record type (permission, current revision, SharePoint folder, `.docx` builder). Generic routes in `modules/main/routes/documents.py` then serve all document types: generate, open in Word Online, save, upload, version list, compare, download (Word first, PDF secondary).
- Files live in SharePoint; `ManagedDocument` and `ManagedDocumentEvent` rows hold the state and history.

### 4.12 Settings framework (`core/settings_framework.py`)
- Modules declare admin-tunable values in code (`ModuleSettingsDef`, `SettingSpec`); a database row exists only while a value differs from the code default; every change writes an audit row. Admins change values, never keys or types (owner decision: no metadata customization).

### 4.13 Numbering (`core/sequential_id.py`)
- `next_sequential_id` takes a PostgreSQL transaction advisory lock keyed on the prefix, reads the maximum and returns `{prefix}{NNNN}`. Two concurrent creates queue, never collide. Some modules keep their own counters (P2P, PEW numbers, item codes).

### 4.14 Database access (`db/session.py`)
- One SQLAlchemy engine with `pool_pre_ping=True` and `pool_recycle=1800`; default pool size (5 plus 10 overflow, verify against SQLAlchemy defaults); sessions are `autocommit=False, autoflush=False`; `get_db` yields one session per request.
- `TimestampMixin` and `SoftDeleteMixin` (`is_deleted`, `deleted_at`) live in `db/mixins.py`. Soft delete is per module; check each module before assuming a recycle bin exists.
- Schema changes only through Alembic. The entrypoint runs `alembic upgrade head` on every start, after `check_db` confirms the database holds the portal data.

## 5. Frontend layout
```
frontend/src/
  app/                 App Router: login, auth/teams-success, dashboard/<area>/...
  components/          shared UI (FormSheet, dialogs, tables, per-area folders)
  lib/                 api.ts and per-area API files, tour/configs, helpers
  hooks/               useAuth and small hooks
  store/               zustand auth store
  types/               shared TypeScript types
```
- One axios client (`lib/api.ts`): base URL `/api/v1`, default time-out 10 s (individual calls raise it, up to 10 minutes for uploads), headers added automatically: `X-Record-Refs`, `X-Lock-Version`, `Idempotency-Key`.
- Auth: cookies in the browser, Bearer header inside Teams (`lib/teamsAuth.ts`), 401 handler renews the session silently.
- Page URLs use signed references (`recordPath`, `useRecordId`).
- UI rules that affect code (pop-ups through `createPortal`, no browser dialogs, shared Select, FormSheet forms, real error text) are in [UI/UX](../13-ui-ux/README.md) and the project rules.

## 6. Testing and checks
`backend/app/tests` holds the pytest suite (inventory in [testing-inventory](../12-reference/testing-inventory.md)). Before a push: `ruff check --select F821 --target-version py312 app alembic` and a single Alembic head, because local Python is newer than the Python 3.12 image.

## Open points
- verify: SQLAlchemy pool defaults in use (no explicit `pool_size` is set).
- verify: which models are in `core/audit_registry.py` today; the registry is the authority, not this text.
- verify: whether `LoggingMiddleware` logs request bodies (read `middleware/error_handler.py` fully before documenting).
- `13-ui-ux/README.md` is linked and may not exist yet.
- The previous LLD contained a Service Request state machine and a Purchase module description. They were removed: the first belongs to the service module documents, the second does not match the code.

## Related documents
- [Architecture](architecture.md), [HLD](hld.md), [Deployment view](deployment-view.md)
- [Security](../04-security/security.md), [Database design](../03-database/schema.md), [Migrations](../03-database/migrations.md)
- [Generated reference](../12-reference/README.md)
