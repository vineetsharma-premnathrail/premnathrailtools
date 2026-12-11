# Edit / delete / cancel / save / reset-default gaps — live modules (2026-12-10)

## Requirement (owner)
Everywhere a user enters data that is saved, they must be able to edit it, delete it, cancel it, and save / reset it
to the default — and Role & Permissions decides who may do which. Scope: every live module (CRM + Products,
Procurement, Store, Service, Project Management, R&D (no calculators), Quality incoming-inspection slice, Finance, HR,
Organization + Users + My Approvals). Source: the read-only audit of 2026-12-10 (one table per module, summarised below).

## Owner decisions (2026-12-10)
1. **ERP locks stay for normal users; an ADMIN may override them.** Posted invoices / vouchers / notes, stock postings,
   approval decisions, decided quality lots, masters already in use, records with history: a normal user keeps today's
   behaviour (correct via reversal / credit note / cancel / inactive). A portal admin gets the Edit / Delete / Cancel
   anyway, with a mandatory reason, audited. Use `backend/app/core/admin_override.py` (`admin_override`, `is_admin`) —
   do not write another helper. The override never leaves the books / stock inconsistent: an admin edit or delete of a
   posted document must reverse (and, for edit, re-post) its ledger / stock effect through the module's existing
   reversal code. Where no clean reversal exists, the admin action is "cancel with reversal" rather than in-place edit;
   say so in your report.
2. **Permissions = the existing matrix.** Gate every new button with the tab's existing action (view/create/edit/delete)
   via `can(...)` / `require_tab_action(...)`. Where a new action has no matching action in the matrix (e.g. RFQ cancel,
   quote delete, reset to default, set as default), add a feature entry in `backend/app/core/features/<module>.py`
   with `inherit` = the tab action that guards it today (so no role loses or gains access on day 1) and check it on
   both sides (`can_feature` backend, `canFeature` frontend). The admin override is NOT a matrix tick: it is admin-only.
3. **Scope = everything:** A (backend exists, button missing), B (backend missing too), C (one-click saves get an
   explicit Save or a confirm), D (Reset to default / Set as default where a system default exists), and the 2 bugs.

## Rules for every builder
- Edit existing files with Edit; re-read before editing. No git write. Never start/stop servers. No secrets.
- **Files modified before launch are protected** (list: `protected_at_launch.txt` in this folder). Do not edit them.
  If a fix needs one, skip it and report "blocked: file X has another session's uncommitted changes".
- **Shared registries are Manager-only**: `frontend/src/lib/api.ts`, `frontend/src/types/index.ts`,
  `backend/app/main.py`, `backend/alembic/env.py`, `backend/app/core/permission_registry.py`,
  `backend/app/core/notification_events.py`, `components/shared/**` (except new files you create), `components/erp/**`
  shared widgets. Put new frontend API calls in a NEW module file `frontend/src/lib/<module>RecordActionsApi.ts`
  (precedent: `qualityPrintApi.ts`) that imports `apiClient` from `./api`. New backend routes go into the module's
  existing routers (already mounted) — if you truly need a new router, return the `main.py` snippet.
- **At most ONE Alembic migration per builder**, `down_revision = "b8e2d4f6a0c3"`; report its revision id. The Manager
  re-chains. Defensive (check column exists). Downgrade included.
- UI rules: forms = existing FormSheet / sheet pattern; confirms = `ConfirmDialog` (components/erp), reasons =
  `ReasonSheet` (components/shared) or `PromptDialog`; never window.confirm/alert/prompt; shared `Select`, no native
  select; popups via createPortal; popups close only via Cancel/X; buttons use shared styles (`components/shared/ui`);
  user text: plain business English, no SAP words, real error messages (reason + how to fix); "purchaser" not "buyer"
  in visible text; tables with a code keep sorting ascending; signed record links (`recordPath` / `useRecordId`).
- Delete UX: confirm dialog naming the record; blocked delete shows the server's real reason. Admin-override buttons
  are visible only to admins (`user.role === 'admin'`), labelled e.g. "Edit (admin)" / "Delete (admin)", and always ask
  for "Reason for admin override".
- Python 3.12 in prod: import every annotated type. Add pytest tests for each new/changed endpoint (normal user blocked,
  admin with reason allowed + audited, permission gate) in a new test file `backend/app/tests/test_<module>_record_actions.py`.
- Never touch R&D calculator pages. Never link live modules to upcoming ones.

## Per-module work lists (from the audit; file:line are hints)
See the module section of your brief. Each item: A = add UI for existing endpoint, B = build endpoint + UI,
C = explicit save/confirm, D = reset/set default, L = admin override of a lock.
