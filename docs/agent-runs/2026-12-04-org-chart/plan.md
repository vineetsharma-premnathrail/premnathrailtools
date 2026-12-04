# Plan — HR › Org Chart rebuild (architecture)

Source: architecture-agent report, 2026-12-04, saved by the Manager. Manager decisions on its open points at the end.

## A. Context
Today: indented list from `User.reporting_manager_id` (`GET /hr/employees/org-chart`), account holders only, no
positions/approval/history/export. Android app (`mobile/lib/modules/hr/org_chart.dart`) calls `/hr/employees/org-chart`
and `/directory` → **both stay unchanged**.
Reporting lines are written from ~8 paths (profile edit, Department "Reports to", lifecycle transfer/promotion, exit
handover, assignment slices + nightly `hr_lifecycle_apply`, import, workforce link, Azure sync guard); the approval engine
reads `User.reporting_manager_id` → that stays the company-wide truth. Everything new is additive, in new hr files.

## B. Data model (database-agent) — ONE migration, 5 new tables, no change to existing tables
Models in new file `backend/app/modules/hr/models/org_structure.py`. JSON (house convention), DateTime(timezone=True), TimestampMixin.

**B1 `hr_positions`** (a seat; not `hr_designations`, which is a job title):
id; code String(30) UNIQUE idx (`POS-0001` via `next_sequential_id`); title String(150) NN; designation_id FK
hr_designations SET NULL idx; department_id FK departments idx; branch_id FK branches idx; grade_id FK hr_grades;
reports_to_position_id FK self SET NULL idx; headcount int NN default 1 CHECK ≥1; status String(20) NN default
'active' idx (active/frozen/closed); sort_order int default 0; notes Text; lock_version int NN default 1 +
lock_changed_by_id (optimistic lock, same as profile); created_by_id/updated_by_id FK users.
CHECK reports_to_position_id IS NULL OR <> id. Deeper loops rejected in service under advisory lock.

**B2 `hr_position_assignments`** (dated holder history): id; position_id FK NN idx RESTRICT; profile_id FK
hr_employee_profiles NN idx CASCADE (covers no-login workers; account holder without profile gets a minimal profile
first, as assignments.apply_slice does); valid_from Date NN; valid_to Date; is_primary bool NN default true;
source String(20) default 'manual' (manual/generate/exit_close); reason Text; created_by_id.
Partial UNIQUE `uq_hr_position_assignment_open_primary` (profile_id) WHERE valid_to IS NULL AND is_primary;
index (position_id, valid_to). Headcount checked in service with SELECT … FOR UPDATE on the position.

**B3 `hr_reporting_changes`** (approval document): id; change_no String(30) UNIQUE (`RC-YYYY-NNNN`); status
String(20) idx (pending/approved/rejected/returned/cancelled); subject_profile_id FK NN idx RESTRICT; subject_user_id
FK users idx; from_manager_user_id; from_supervisor_profile_id; to_manager_user_id; to_supervisor_profile_id (both "to"
NULL = no manager); move_position bool default true; from_/to_reports_to_position_id FK hr_positions SET NULL;
reason Text NN; source String(20) (drag_drop/panel); requested_by_id NN idx; decided_by_id; decided_at; applied_at;
failure_note Text. Partial UNIQUE `uq_hr_reporting_change_one_pending` (subject_profile_id) WHERE status='pending'.

**B4 `hr_org_changes`** (append-only business log): id BigInteger; occurred_at NN server now() idx; change_type
String(30) idx (manager_changed, change_proposed, change_rejected, change_returned, change_cancelled, position_created,
position_updated, position_moved, position_closed, holder_assigned, holder_removed, snapshot_created);
subject_profile_id / subject_user_id / position_id / request_id FKs SET NULL idx; old_value/new_value JSON (ids +
display names at that time); summary Text NN; source String(30) (org_chart/profile_edit/department/lifecycle/import/
sync/job/other); actor_id. Index (subject_profile_id, occurred_at).

**B5 `hr_org_snapshots`**: id; kind String(10) (auto/manual); period String(7) 'YYYY-MM' (auto); title String(150) NN;
as_of_date Date NN; taken_at DateTime NN idx; schema_version int default 1; payload JSON NN (non-HR graph);
node_count/position_count/vacant_count/department_count/level_count int default 0; notes; created_by_id.
Partial UNIQUE `uq_hr_org_snapshot_auto_period` (period) WHERE kind='auto'.

**Single source of truth:** login users → `User.reporting_manager_id` (profile `reporting_profile_id` kept in step);
no-login workers → `profile.reporting_profile_id` (+ `reporting_manager_id` = supervisor's account if any).
`hr_positions.reports_to_position_id` = planned structure, never read by approvals. Consistency: approved change with
move_position re-parents the subject's primary position; graph flags `structure_mismatch` (HR only); vacant cards hang
under the holder of the parent position.
**Back-fill:** none in migration. HR action `POST /positions/generate` (dry run first, idempotent): one position per
active person, assigned. Change log starts at go-live. First daily job run creates this month's snapshot.

## C. API (backend-agent) — router `hr/routes/org_chart.py`, prefix `/hr/org-chart`, `require_hr_module`
Schemas `hr/schemas/org_chart.py` (requests `extra="forbid"`; signed `*_ref` via record_ref.add_refs).
Read gate `require_hr_tab(("org_chart","me"))`; features via `ensure_feature_action(user,"hr","org_chart",feature,action)`.
- `GET /graph?include_vacant&include_workers` → `OrgGraphOut {generated_at, org{name,fy_label}, counts{employees,
  departments,levels,positions,vacant}, nodes[OrgNodeOut], edges[OrgEdgeOut], departments[OrgDeptOut], can{manage_positions,
  propose, approve, export, view_log, view_snapshots, create_snapshot, view_hr_extras}}`.
  `OrgNodeOut {key "p12"/"u5"/"v7", kind person|vacant, user_id?, profile_id?, name, employee_code?, designation?,
  department_id?, department?, branch?, photo_url?, work_email?, has_login, position_id?, position_code?, position_title?,
  manager_key?, direct_count, total_count, vacant_seats?, hr?{employment_status, worker_type, pending_change_no?,
  structure_mismatch, over_headcount?}}`. `hr` only with `hr:org_chart:edit`. No PII_FIELDS ever. Loops broken
  server-side. ≤5 queries. fy_label from company financial years (fallback Apr–Mar).
- `POST /export-log {format, view, node_count}` → 204, gate export, record_audit.
- Positions (feature `positions`): GET /positions (code asc, filters), GET /positions/{id} (holders, vacant_seats),
  POST /positions, PATCH /positions/{id} (+X-Lock-Version), POST /positions/{id}/close {reason} (refused with holders/
  active children), DELETE /positions/{id} (only never-held, else 409 close instead), POST /positions/{id}/holders
  {profile_id, valid_from?, reason?} (ends current primary on valid_from−1), POST /positions/{id}/holders/{aid}/end,
  GET /vacancies, POST /positions/generate?dry_run=true → {would_create, would_assign, skipped[{name,reason}]}.
- Reporting changes (feature `reporting_changes`): POST /reporting-changes/preview → {ok, problems[], from, to,
  pending_requests_to_move, position_move, approvers[{stage,names}]}; POST /reporting-changes (+reason ≥5, source);
  GET list (scoped); GET /{id} (+approval status; proposer / subject / approver / scoped viewer, else 404);
  POST /{id}/approve, /reject {comment} via engine.decide (comment required on reject); POST /{id}/cancel.
- Change log (feature `change_log`): GET /changes?from&to&type&subject_profile_id&position_id&page&page_size≤200, newest first, HR-scoped.
- Snapshots (feature `snapshots`): GET /snapshots (no payload), GET /snapshots/{id}, POST /snapshots {title?, notes?}. Immutable.
- Real error messages: see architecture report (already-reports-to, loop, one-pending 409, workflow-off 422,
  self-manager 403, stale-on-apply 409, exited 409, headcount 409, close-with-holders/children 409, position loop 422).

## D. Approval wiring
`engine.register_transaction` (not register_hr_type): key `hr.org_reporting_change`, module hr, subtab org_chart,
entity_type `hr_reporting_change`, url `/dashboard/hr/org-chart/changes/{id}` (verify id signing), context_fields subject/
new_manager/old_manager/department, allow_self_approval False. Default stage `StageDef("HR approval","permission",
{"permission":"hr:org_chart:approve"})`; admin may add "New manager" / Partner stages in Organization › Approval workflows.
Submit: exclude proposer + subject; branch_id = subject plant; refuse with 422 if workflow inactive (else engine auto-approves).
`on_decided` approved: advisory lock `hr_org_structure`; lock rows; re-validate (active, from unchanged, target active,
no loop); ctx var source=org_chart; login subject → set User.reporting_manager_id, sync profile.reporting_profile_id,
`lifecycle.reroute_pending_requests`, `assignments.sync_from_profile`; no-login → profile.reporting_profile_id +
reporting_manager_id; move_position (loop-checked, note skip in failure_note); status/applied_at/decided_by; log; audit; notify.
rejected/returned/cancelled → status + log row. HTTPException in on_decided aborts the decision.

## E. Scope, audit, change-log listener
`register_scoped(HrReportingChange, "hr", entity_type="hr_reporting_change", owner=("requested_by_id","subject_user_id"))`.
`register_audited` HrPosition / HrPositionAssignment (Manager, audit_registry.py).
`hr/services/org_change_log.py`: Session `before_flush` listener on attribute history of User.reporting_manager_id and
HrEmployeeProfile.reporting_profile_id / reporting_manager_id (user_id NULL) → hr_org_changes rows; actor from
get_current_user_id(); source from context var. Must be cheap (only dirty instances of these classes).

## F. Notifications — new auto-imported `backend/app/core/events/hr_org_chart.py`
register_direct hr_reporting_change_applied (bell), hr_reporting_change_closed (bell); register_event
reporting_change_submitted (approval, bell+teams), reporting_change_applied (info, bell). Engine already mails approvers.

## G. Permissions
permission_registry (Manager): `("org_chart","Org Chart",["view","create","edit","delete","approve","export"])`.
New auto-imported `backend/app/core/features/hr_org_chart.py`: positions (view/create/edit/delete), reporting_changes
(view←edit, create←edit, cancel←edit), change_log (view←edit), snapshots (view←view, create←edit). Export = tab export;
HR extras = tab edit.

## H. Frontend (frontend-agent)
Packages (npm view first): `@xyflow/react` ^12, `@dagrejs/dagre` ^1.1, `html-to-image` 1.11.11 (exact), `jspdf` ^3 —
export libs via dynamic import(). **dagre, not ELK** (~300-node tree, sync, small, MIT; ELK 1.5 MB + worker + EPL) with
leaf-stacking for wide teams. Module-local API client `frontend/src/lib/hrOrgChartApi.ts` + types in
`components/hr/orgchart/types.ts` (no edits to lib/api.ts, types/index.ts).
Pages: `app/dashboard/hr/org-chart/page.tsx` (replace), `positions/page.tsx`, `changes/page.tsx` (Requests | Change log),
`changes/[id]/page.tsx` (useRecordId + approval panel), `snapshots/[id]/page.tsx` (read-only canvas).
Components `components/hr/orgchart/`: types.ts, tree.ts, layout.ts, OrgChartCanvas.tsx, PersonNode.tsx, VacantNode.tsx,
DepartmentNode.tsx, OrgChartHeader.tsx, OrgChartToolbar.tsx, OrgChartSubNav.tsx, ProfilePanel.tsx, ProposeChangeSheet.tsx,
PositionFormSheet.tsx, AssignHolderSheet.tsx, DirectoryView.tsx, DepartmentView.tsx, ChangeLogTable.tsx,
SnapshotsSheet.tsx, exportChart.ts. Tour `lib/tour/configs/hrOrgChart.ts`.
Interactions: 2 levels open by default; expand/collapse; double-click department expands; click card → right panel +
highlight direct/indirect reports (CSS data attrs); drag-drop only with can.propose → target via getIntersectingNodes,
reject self/descendant/vacant inline, open ProposeChangeSheet, node snaps back, "Change pending RC-…" badge; same via
"Change manager" button in panel (keyboard path). Export: getNodesBounds/getViewportForBounds → toPng pixelRatio 2 (cap
~8000 px) → jsPDF A3 landscape with header → POST export-log; photos failing CORS → initials.
UI rules: portal popups closed only by Cancel/X, no native select, 34/28 scale, real errors, no SAP words.

## I. File ownership
| Role | Files |
|---|---|
| database-agent | `backend/app/modules/hr/models/org_structure.py`; `backend/alembic/versions/<rev>_hr_org_chart_positions_snapshots.py` |
| backend-agent | `backend/app/modules/hr/schemas/org_chart.py`; `hr/services/org_chart.py`; `hr/services/org_positions.py`; `hr/services/org_reporting_changes.py`; `hr/services/org_change_log.py`; `hr/routes/org_chart.py`; `backend/app/tasks/hr_org_snapshot.py`; `backend/app/core/features/hr_org_chart.py`; `backend/app/core/events/hr_org_chart.py`; `backend/app/tests/test_hr_org_chart.py` |
| frontend-agent | `frontend/src/app/dashboard/hr/org-chart/**`; `frontend/src/components/hr/orgchart/**`; `frontend/src/lib/hrOrgChartApi.ts`; `frontend/src/lib/tour/configs/hrOrgChart.ts`; `frontend/package.json` + lock (deps only) |
| Manager | `main.py`, `alembic/env.py`, `permission_registry.py`, `core/jobs.py`, `core/audit_registry.py` |

## J. Build order
DB (needs single head) → Manager registries → backend → Manager router/job/audit → frontend (hierarchy → cards/panel →
department/search → HR edit/propose → export/snapshots) → QA live check, test:ui 0 errors.

## K. ADR (Proposed)
Person-level reporting stays the truth; positions = planned structure with dated holders; approval-gated
`hr_reporting_changes` on the central engine; structured change log via ORM listener; JSON snapshots (auto monthly +
manual); React Flow + dagre; client-side PNG/PDF. Rejected: position tree as master, holder column on profile, audit_logs
as change log, normalised snapshots, ELK, seeding positions in migration.

## Manager decisions on the architect's open points (2026-12-04)
1. plan.md saved by Manager (agent is read-only).
2. Workflow off would auto-approve → proposing is refused until "Reporting change" is switched on in Organization ›
   Approval workflows; owner told at go-live.
3. Profile edit / Department "Reports to" / lifecycle stay direct in v1 (logged by the listener); ask owner later.
4. HR Settings gear only links to the workflow page (approval-design principle).
5. Export = PNG + PDF (a chart image is not a managed document).
6. Work email shown on the panel (business contact, not PII).
7. Assigning a holder does not change the person's designation/department/grade in v1 (mismatch badge only).
8. Verify every employee holds hr + me so everyone can view; if not, report.
9. No-login workers included by default, filter to hide.
10. Android app keeps the old list chart; follow-up task.

## Manager reconciliation of BA spec (spec.md) vs this plan (2026-12-04) — FINAL, builders follow this
| Topic | BA | Plan | Decision |
|---|---|---|---|
| Change log completeness | refactor all writers into one service | ORM before_flush listener | **Listener** (no edits to other sessions' dirty HR files) |
| Position seats | single-incumbent | `headcount` ≥1 | **headcount** (factory "Welder ×12"); vacant_seats = headcount − open holders |
| Default approval stage | any one Partner, seeded ON | permission holders of hr:org_chart:approve | **Any one Partner** (`User.is_partner`; use the engine's partner/role stage if it exists, else permission stage — backend verifies and reports). Propose is REFUSED with a clear 422 while the workflow is inactive (fail-closed). `require_permission=True` with the approve tick if the engine supports it. |
| Contract labour (worker_type contract) | hidden by default, counted separately | included | **Hidden by default**, toggle "Show contract labour", counted separately in header. Other no-login workers shown. |
| Snapshots | creator may delete manual ones | immutable | **Immutable** (no delete) |
| Batch requests | up to 50 lines | one person | **One person per request** |
| Header FY | "As of" + FY if data | fy_label | "As of dd-mm-yyyy" always + FY label when company FY data exists |
| Layout | worker | dagre sync + leaf stacking | **dagre sync + leaf stacking**, start collapsed to 2 levels |
| Phases | P1/P2a/P2b/P3 | J order | Build ALL phases in this run (owner rule: autonomous multi-phase builds), in J order |
| HR-only node details | grade, joining date, employment status | hr{} block | hr{} block + grade/date_of_joining, only with tab edit |
Acceptance criteria: spec.md §10 (AC-1…AC-70) adjusted by this table.
