# Spec: Main project → Sub projects (Project Management)

Owner decision 2026-12-09 (plan "Option 2", decisions A–D accepted as recommended).
Core-flow position: Project Management (execution of customer orders). Size: L.

## 1. Data (DONE by Manager)
`pm_projects` new columns (migration `b8e2d4f6a0c3`, head):
- `project_kind` `'project' | 'main'` (default `'project'`; every existing row stays `'project'`)
- `parent_project_id` → `pm_projects.id` (set on a sub; parent always kind `main`)
- `held_by_parent` bool — sub is on hold only because its main was put on hold
DB checks: main never has a parent; not own parent.
Helper (DONE): `backend/app/modules/projects/main_guard.py` — `only_workable(query)`, `is_main(db, id)`, `assert_workable_project(db, id, what)`.

## 2. Decisions
- A: Main project code = own series `MP-YYYY-NN` (e.g. MP-2026-01, NN restarts each year, 2 digits min), auto when blank; may be typed (must start `MP-`). NOT the PEW series (PEW = machine serial). Sub projects keep normal PEW numbers.
- B: Main has an optional "Program Manager" = the existing `project_manager_id` column (UI label "Program manager" on a main). Blank = creator.
- C: Customer on the main; a new sub defaults to the main's customer (client_name / customer_id), editable.
- D: 1 Sales Order = 1 project stays. An SO-created project can be attached under a main later.

## 3. Rules
Main project:
1. Carries no work: no WBS/milestones, tasks, units, Finance budget link, machine (`/with-machine` refuses a parent of kind main? no: `/with-machine` may take `parent_project_id` for the NEW sub, but can never create a main), lifecycle stage moves, PR/PO/GRN/issue/reservation/BOM/design/work order/inspection/R&D task. Documents tab and Activity are allowed.
2. Status roll-up (computed after every sub change, server side, in one function `rollup_main(db, main)`):
   - main in `planning` and any sub becomes `active` → main `active` (audit "Activated because sub X was released").
   - main may also be activated by hand (`transition activate`) — no WBS requirement for a main.
   - every sub is `technically_complete`/`closed`/`cancelled` (and ≥1 sub not cancelled) → main `technically_complete`.
   - a main at `technically_complete` whose sub re-opens/new sub attached → back to `active`.
   - `close`: allowed only when every sub is `closed` or `cancelled` (≥1 sub). Else 409 naming the open subs (codes).
   - `hold` (reason required): every `active` sub → `on_hold`, `hold_reason` = "Main project MP-.. on hold: <reason>", `held_by_parent=True`; subs that were already on hold untouched.
   - `resume`: main → active; only subs with `held_by_parent=True` → `active`, flag cleared. Sub's own Resume clears the flag too.
   - `cancel` (reason required): only when no sub is open (all closed/cancelled or no subs).
   - While main is on hold: attaching a sub is refused; a sub can't be resumed by its own Resume if `held_by_parent` (409 "resume the main project MP-.. first").
3. Delete main: only if it has no subs (attached or detached history doesn't matter) — same delete permission as projects.
4. Progress/budget/dates are never stored on the main; computed: progress = avg of non-cancelled subs' progress; budget = sum of subs' linked Finance budgets; spend = sum; target date = latest sub target; start = earliest sub start; stage summary "2 of 5 Delivered" (count subs whose lifecycle_stage in FINISHED_STAGES minus cancelled… use: delivered+closed count of non-cancelled).

Sub project:
1. A normal project; everything works as today.
2. Attach: on create (`parent_project_id` in POST /projects and /projects/with-machine) or later `POST /projects/{id}/attach {parent_project_id}`. Allowed only when the sub is `planning` or `active` (also `on_hold`? NO — planning/active only), the target is kind main and in `planning`/`active`, the project is kind project. Audit on both projects. Needs manage rights on the sub AND on the main.
3. Detach: `POST /projects/{id}/detach {reason}` — reason required, audit on both; clears `held_by_parent` (sub stays on hold if it was; tell in audit). Then main roll-up runs.
4. Making an existing project a main is NOT supported (no convert endpoint) — create a new main and attach.

## 4. Permissions / data scope
- Create main = management (`wf.require_management`), like projects. Edit/transition main = `wf.require_manage(main, user)` (management or its program manager).
- Data scope: a main is visible to a user who passes the normal project scope on the main (PM/creator/full scope) OR can see at least one of its subs. Sub list on the main shows only subs the user can see + `hidden_sub_count`.
- No new permission module/tab; reuse `projects › all_projects` and `projects › overview`.

## 5. API contract (backend-pm owns; frontend + mobile consume)
`PmProjectResponse` adds: `project_kind: str = "project"`, `parent_project_id: int|None`, `parent_project_code: str|None`, `parent_project_name: str|None`, `held_by_parent: bool=False`, `sub_count: int = 0` (all non-deleted subs, regardless of scope). For a main, the existing rollup fields (`progress_percent`, `target_handover_date` display, etc.) are filled from the subs; `lifecycle_stage_label` = stage summary e.g. "2 of 5 delivered".
`PmProjectCreate` + `PmProjectWithMachineCreate` add `parent_project_id: int|None`.

Endpoints (prefix `/projects`):
- `POST /projects/main` body `PmMainProjectCreate {project_code?, name, client_name?, customer_id?, description?, project_manager_id?, priority='standard', start_date?, target_handover_date?}` → `PmProjectResponse`. No PO/SO refs required on a main.
- `GET /projects?kind=main|project&parent_id=<id>` — new optional filters (existing filters unchanged). Default (no kind) = all rows, both kinds.
- `GET /projects/main-options?search=` → `[{id, project_code, name, client_name, customer_id, status}]` — mains in planning/active the user may attach to (management or program manager).
- `GET /projects/{id}/subs` (main only, 422 otherwise) → `{subs: PmProjectResponse[] (visible only, sorted by project_code asc), hidden_sub_count: int, rollup: {progress_percent, start_date, target_handover_date, budget_total, spend_total, status_counts: {status: n}, stage_summary: str, open_sub_codes: str[]}}`.
- `POST /projects/{id}/attach` body `{parent_project_id: int}` → `PmProjectResponse` (the sub).
- `POST /projects/{id}/detach` body `{reason: str}` → `PmProjectResponse` (the sub).
- `POST /projects/{id}/transition` keeps one endpoint; main rules per §3.
- Every existing endpoint that adds work on a project (milestones, tasks, units, stage, budget link via PATCH internal_order_id, machine link) refuses a main with `assert_workable_project`.

## 6. Notifications
- Sub put on hold (own reason) or sub WBS/handover overdue → bell to the main's program manager (`notify_many`, type `pm_sub_project_update`, register as direct bell type like other PM types).
- Program manager set/changed → same as project manager notification ("You are program manager").

## 7. UI (web)
- All Projects list: a main row has ▸ to expand its subs (indented). Count chip "Main projects" filters to mains (toggle). Sort by code asc.
- Create: New Project FormSheet first question "Normal project / Main project". Main → fields: name, customer, program manager, priority, description, optional dates. Normal → existing form + optional searchable "Part of main project" (from `/projects/main-options`), picking it pre-fills customer.
- Main workspace: tabs Overview (KPIs from rollup + sub table: code, name, PM, status, stage, progress, target date, budget/spend; "+N sub projects you can't open"), Timeline (one bar per sub, start→target), Documents, Activity. No WBS/Tasks/Units/Machine tabs. Header actions: Activate/Hold/Resume/Close/Cancel per rules, "Add sub project" (opens create with parent preset), "Attach existing project".
- Sub workspace header: "Main: MP-2026-01 Name ›" signed link; Overview has "Detach from main" (reason dialog, PromptDialog).
- Plain English, no SAP words, ConfirmDialog/PromptDialog, portals, FormSheet, FilterMenu.

## 8. Mobile (Flutter)
Same: list shows main badge + subs under it, main workspace (Overview + subs list), sub header link to main, create main. Friendly errors via ApiClient.describe.

## Acceptance criteria
- Given existing projects, when migration runs, then all are kind project and nothing else changes.
- Given management, when POST /projects/main with blank code, then code = MP-<year>-01 (next in year).
- Given a main, when anyone books PR/PO/GRN/issue/reservation/BOM/design request/work order/inspection/R&D task/WBS/task/unit/budget on it, then 422 with the main-project message; and the main never appears in those pickers.
- Given main with subs A(active), B(on_hold own reason), when main hold, then A on hold held_by_parent, B unchanged; on resume A active, B still on hold.
- Given main with open sub, when close/cancel main, then 409 naming the open subs.
- Given all subs closed, when close main, then closed.
- Given sub planning, when attach to main in planning/active, then parent set, audits on both; attach to a main on hold/closed → 409; attach a main → 422.
- Given a user who sees only sub A of main M, when list/get M, then M visible, subs list shows A + hidden_sub_count.
- Delete main with subs → 409.
