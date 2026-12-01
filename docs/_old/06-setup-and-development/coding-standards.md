---
doc_id: ERP-COD-005
title: Coding standards
category: Code
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, reviewers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Coding standards

## 1. Purpose
The rules a change must follow before it is merged: backend, database, frontend, testing and git. They come from the owner's decisions in `CLAUDE.md` and the project memory, and from the patterns in the code. Rules marked "owner decision" carry a date. Shared function names are explained in the [Code documentation guide](code-documentation-guide.md).

## 2. Always-on rules (every change)
| # | Rule | Source |
|---|---|---|
| 1 | The change fits the core flow: Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance | `CLAUDE.md` |
| 2 | Errors show the real reason and how to fix it. Never "Something went wrong", "Internal server error" or "Validation error" | Owner decision |
| 3 | No SAP words, transaction codes or "info record" in any text a user can see (screens, errors, e-mails, tours, help). Use plain business words | Owner decision |
| 4 | Page links carry a signed reference, never a raw id | Owner decision 2026-10 |
| 5 | Purchase request, purchase order and goods receipt lines carry `store_item_id`. Items are never matched by name | Owner decision 2026-10-11 |
| 6 | Documents the application creates are managed Word documents. "Save & Edit in Word" is the main action; PDF is secondary | Owner decision |
| 7 | Every route has a permission check and a data-scope check. Deny by default | Owner decision (RBAC redesign) |
| 8 | Approvals use the central approval engine. Partners (`User.is_partner`) are the top approvers. Admin never approves by being admin | Owner decisions 2026-10-08, 2026-11-04 |
| 9 | No metadata customisation: no custom-field JSON, no form or view builders. Every field is a migration and a deploy | Owner decision |
| 10 | R&D calculator pages and formulas are never edited, not even for style or lint | Owner decision |
| 11 | Only live modules are linked or changed in flows; do not wire a flow to a module marked upcoming | Owner decision 2026-11-05 |

## 3. Backend
### 3.1 Layout and naming
- Module layout: `models/`, `routes/`, `schemas/`, optional `services/`, `repositories/`, `service.py`, `access.py` ([Project structure](project-structure.md)). A small module does not need services and repositories; a large module does not put everything in one routes file.
- Routers declare their own prefix (`APIRouter(prefix="/module/thing", tags=[...])`) and are registered in `app/main.py` with `prefix="/api/v1"`. Static paths are registered before paths with `{id}`.
- Pydantic v2 schemas in this order: Create, Update (all fields optional), `<X><Verb>Payload`, Response (`model_config = {"from_attributes": True}`, display names last). Class names start with the entity name of the model.
- Validators give one sentence: field, limit, fix.

### 3.2 Guard every route
1. Module or tab access: `require_app_access`, `require_tab_access`, `require_tab_action` (create, edit, delete, approve, submit, cancel). Inside a handler: `ensure_tab_action`.
2. Sub-tab, section or action inside a tab: `require_feature_action` or `ensure_feature_action`. A new feature needs an entry in `core/features/<module>.py` and enforcement on both backend and frontend.
3. Delete: `ensure_can_delete` (needs the delete action and an own record; admins any).
4. Data scope: register the record table once with `register_scoped` in the module's `access.py`. Every list uses `apply_scope`; every read, update or action on one record uses `ensure_in_scope`. A by-id route without it opens a colleague's record when the id in the URL changes.
5. The matrix tick alone decides authority; flags such as Purchase Desk only route approvals (owner decision 2026-11-14). The default data scope for a module without a role setting is `assigned` (own, assigned, and what the user approves).
6. New tab or module keys are added to `core/permission_registry.py` and only if a screen exists for them.

### 3.3 Handler body
Validate, load with scope check, change, write audit, notify, `db.commit()` once, return.
- One request is one transaction. Raise before a partial write or roll back.
- A GET never writes (no inserts, status changes, number allocation, "mark read"). If a read must create something, keep it idempotent and say so in a comment.
- Lists: no per-row queries (batch with `IN` or `selectinload`), a limit, a deterministic order. Tables with a code or number load in ascending order (owner decision).
- Money, stock and status changes lock the parent row (`with_for_update`) before checking status. Postings are idempotent.
- Batch imports wrap each row in `begin_nested()`; existing rows are reported, not overwritten; problems carry reason and fix; no per-row notifications, one summary notice.
- Stage or status changes of CRM inquiries and tenders go through `crm/services/stage_guard.py` (`check_stage_move`, `ensure_no_live_order`). Stages may move back with a reason (owner decision 2026-10-31).
- Errors: `HTTPException.detail` states reason and fix. Database errors are translated in one place, `core/db_errors.py` (`describe_db_error`). Never put `str(exc)` or provider text in `detail`.

### 3.4 Audit and notifications
- Audit rows are written in the same transaction as the change, with a plain sentence as summary. Quality, Store, Organization and Products use automatic audit (`register_audited`); CRM, ERP, P2P and Accounts write per route. Never store secrets or file contents in audit values.
- Notifications are bell-only by default. Microsoft Teams is used for approval requests and reminders only (owner decision 2026-11-03). Event types ending `_created`, `_updated`, `_deleted` are suppressed; name events by what the person must do.

### 3.5 Numbers, locking, jobs
- Numbers come from the shared generators inside the transaction that inserts the row, and the column has a unique index. One series for project numbers (PEW). Finance vouchers use the fiscal-year series.
- Key documents carry `lock_version`; stale saves return 409 with who and when.
- Scheduled jobs open their own session, close it, and are listed in `JOB_INFO` in `core/jobs.py` with an honest `idempotent` flag.

### 3.6 Python
- Python 3.12 compatible. Import every annotation type. Check with `ruff check --select F821 --target-version py312 app alembic` ([Development setup](development-setup.md)).
- Comments explain why, not what. Public functions have a short docstring ([Code documentation guide](code-documentation-guide.md)).

## 4. Database and migrations
- One migration per change, one linear chain, one head. Defensive checks (`inspector`) before adding columns or tables. `batch_alter_table` for existing tables. Working `downgrade()`.
- Number and reference columns have a unique index. Source documents that post to Finance have partial unique indexes so they post once.
- Models are imported in `app/main.py` and `alembic/env.py`; fix both after delete or rename.
- Never drop and recreate a table to rename it.
- Details: [Migrations](../03-database/migrations.md), [Schema](../03-database/schema.md).

## 5. Frontend
### 5.1 Structure
- Pages are client components that fetch in effects. API calls go through the per-module client objects in `src/lib/api.ts`; the path equals router prefix plus route path. Add the call in the same change as the endpoint.
- Style is inline objects with the tokens from `src/lib/theme.ts` and the shared styles in `components/shared/ui.tsx`. Do not mix in Tailwind classes.
- Use the shared inventory first: `FormSheet`, `ReasonSheet`, `ConfirmDialog`, `PromptDialog`, `Select`, `SearchableSelect`, `DateField`, `TableScroll`, `Pill`, `AnchoredPopover`, `NavSettingsGear`, `ManagedDocumentPanel`, `ApprovalPanel`.

### 5.2 UI rules (owner decisions)
| # | Rule |
|---|---|
| 1 | No `window.confirm`, `alert` or `prompt`. Use `ConfirmDialog` or `PromptDialog` |
| 2 | Every popup and dialog renders through `createPortal` to `document.body` (glass cards clip fixed overlays) |
| 3 | Popups close only through Cancel or the X button, not by clicking outside (menus may) |
| 4 | The module navigation bar renders above the page header block |
| 5 | Every "Back" is a `secondaryBtnStyle` pill "← Back" at the top right of the header row |
| 6 | All create and edit forms use the FormSheet popup standard (project task "Create Task" is the model) |
| 7 | Shared `Select`, never a native `<select>`. Controls have the same height. "+ Add" is an icon button inside the field row, never a link under it |
| 8 | Settings is the gear icon next to the bell, never a tab |
| 9 | Filters sit behind one funnel button; count chips and cards filter their list on click |
| 10 | Every create form uses `useFormDraft` with `DraftBanner`; double saves are stopped by the idempotency key (owner decision 2026-10-28) |
| 11 | Fixed popups are placed with `AnchoredPopover` or `placePopover`, never with raw coordinates |
| 12 | Tables sort ascending by code or id by default, in the backend and in the page |

`npm run test:ui` enforces many of these and must stay at zero errors.

### 5.3 Access and links
- Page guard: `useRequireApp('<module>')`; button gating: `useCan()` (`can`, `canFeature`, `canDelete`). The server still enforces.
- Links: `recordPath` or `recordHref` with the API row (it carries a `<key>_ref`); read with `useRecordId`; show the invalid-link component on error.
- Errors: `extractErrorMessages(err)` and show every line. verify: its default fallback text is generic ("Something went wrong. Please try again."); pass a specific fallback at each call site.
- Large uploads over 20 MB go from the browser to SharePoint directly; the default request timeout is 10 seconds, so long calls set their own.

### 5.4 Tours
Every page with a guided tour keeps stable `data-tour` ids. When CRM screens change, the matching `crm*.ts` tour configs are updated before any push (owner rule).

## 6. Testing expectations
- Every new endpoint: allowed role, denied role with the real message, out-of-scope record, validation failure, side effects (audit, notification).
- Assert on the message text, not only the status code.
- No real network calls. No server needed for backend tests.
- Name files `test_<module>_<topic>.py` and put the decision and date in the module docstring.
- Do not fix expected-failure R&D calculator tests.
- UI changes get a look at the real screen at laptop width and phone width (owner or Playwright run; nobody types or stores passwords).
- Strategy and inventory: [Test plan](../08-testing/test-plan.md), [Testing inventory](../12-reference/testing-inventory.md).

## 7. Git and release
1. Push goes straight to `main`; no branches or pull requests (owner decision). A push to `main` deploys to production, so push only after the owner's explicit yes.
2. Commit only the files of your session, staged by exact path. Never `git add -A` or `git add .`. Files already modified at the start of a session belong to someone else.
3. Never commit `.claude/settings*.json`, `.vscode/`, `.env*` (except `*.example`), archives, dumps, backups, scratch files or logs.
4. Read `git diff --cached` for secrets before every commit. A secret in history needs the owner told at once and the secret rotated.
5. Commit messages state the user-visible change in plain words.
6. Shared registries (`main.py`, `alembic/env.py`, `permission_registry.py`, `notification_events.py`, `lib/api.ts`, `types/index.ts`, `useAuth.ts`, the sidebar) are edited with small anchored changes, re-read immediately before editing, because other sessions edit them too.
7. Pre-push list: one Alembic head; Python 3.12 check; relevant tests; `tsc`, `lint`, `test:ui`; CRM tours if CRM screens changed; secret scan.

## Open points
- verify: the dashboard card, sidebar and notification-link registries to touch for a new module (listed by the frontend skill; not re-checked file by file here).
- verify: that `useRequireApp` accepts every module key used by pages. The type in `src/hooks/useAuth.ts` lists 15 keys and does not list `sales` or `products`, although a frontend skill note says it does.
- verify: no automated test enforces "GET does not write"; reviewers check it by reading.

## Related documents
- [Code documentation guide](code-documentation-guide.md) · [Development setup](development-setup.md) · [Project structure](project-structure.md)
- [Secure development guidelines](../04-security/secure-development-guidelines.md) · [Design system](../13-ui-ux/design-system.md) · [Forms and validation standard](../13-ui-ux/forms-and-validation-standard.md) · [Error and exception handling](../09-operations/error-and-exception-handling.md)
