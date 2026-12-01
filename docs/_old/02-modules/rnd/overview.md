---
doc_id: ERP-MOD-RND-001
title: R&D: overview
category: Module
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-25
review_cycle: Monthly
---

# R&D: overview

## 1. Purpose and place in the business flow
R&D is the step after BD in the core flow: **Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance.**
BD sends a customer requirement (a CRM inquiry or tender) to R&D. R&D accepts it, hands out tasks, uploads its Technical Offer and answers BD. R&D also runs its own Prototype / Research projects and offers seven engineering calculators with a saved history. Design, Electrical and Hydraulic & Pneumatic engineers take part through tasks on the same requirement.

This version replaces the 2026-10-07 overview (`version 1.0`, stale on requirements, tasks and permissions). Experiments, Prototypes and "Release to Production" were removed by owner decision on 2026-11-17 (migration `b7e2d4f6a8c1`); only Prototype / Research **projects** remain.

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Requirement inbox from CRM: R&D ID `RDR-YYYY-NNNN`, revisions R0, R1..., accept, respond or close, ask BD for details | Return to BD (removed by owner decision on 2026-10-30; the old "returned" state is kept only on old revisions) |
| Requirement tasks, sub-tasks and approval requests; Technical Offer upload and release; requirement documents by category; link a requirement to a project | Per-requirement Access tab, Share Department, Milestones, Discussion (removed 2026-10-30) |
| Prototype / Research projects: origin, feasibility study, stage gates, handover checklist, budget card, attachments, project tasks | Experiments, Prototypes, prototype BOM (removed 2026-11-17) |
| R&D tasks on Project Management projects and on past machines of All Projects | Notifications for project stage changes (none exist) |
| One R&D Tasks board with analytics | Linking a calculation to a project or a Design document (not built) |
| Seven calculators and a per-user Calculation History (overview level only, see section 3.3) | Changing any calculator formula (never, owner rule) |

## 3. Screens and navigation
Tab names are those of the Role editor (see [Permissions](../../12-reference/permissions.md), section R&D). The gear next to the bell opens **Settings** (read-only).

### 3.1 Tabs
| Tab / screen | Route | Purpose | Main actions |
|---|---|---|---|
| Dashboard | `/dashboard/rnd` | Active projects, projects by stage, recently updated projects | Click a stage bar to filter the project list |
| Requirements | `/dashboard/rnd/requirements`, `/requirements/[source]/[id]` | Inbox of requirements sent by BD; detail with review bar, Tasks, Technical Offers, Documents and Timeline tabs | Accept, respond to BD, close, ask BD for details, give tasks, upload offer or documents |
| R&D Tasks | `/dashboard/rnd/tasks` and task pages | One board over requirement, project and PM-project/machine tasks, with filters and analytics | Create Task, open a task, complete, ask for approval |
| Prototype / Research | `/dashboard/rnd/projects`, `/projects/new`, `/projects/[id]` | R&D project list, create form, detail (stage bar, budget card, feasibility, handover, attachments, tasks, history) | Create, edit, change stage, delete |
| Documents | `/dashboard/rnd/documents` | All project files | Upload, open, delete |
| Engineering Tools | `/dashboard/rnd/tools` and seven calculator pages | Calculators (Braking, Hydraulic, Qmax, Load Distribution, Tractive Effort, Vehicle Performance, Spline) | Calculate, download report |
| Calculation History | `/dashboard/rnd/history` (opened from Engineering Tools) | Saved calculations | Open in tool, rename, delete; admin "View All Users" |
| Settings (gear) | `/dashboard/rnd/settings` | Shows who the R&D heads are and whether you may create Technical Offers | Read only |

### 3.2 Requirement detail tabs
| Tab | What it shows | Gate (feature id) |
|---|---|---|
| Review bar (top) | R&D ID, revision, status, who sent it, BD's change reason, **Accept** | `requirements.review` (approve) or R&D head |
| Customer, From CRM, Product requirement, CRM request | Sections that a role may hide | `customer`, `crm_info`, `product_requirement`, `crm_request` |
| Tasks | Tasks and sub-tasks with approval requests | `requirements.tasks` |
| Technical Offers | Uploaded offers and their release state | `requirements.technical_offers`, `offer_team` |
| Documents | Files by category | `requirements.documents` |
| Timeline | Revisions, decisions, responses, tasks, offers in one list | `requirements.history` |

### 3.3 Calculators (overview level only)
The calculators are owner-protected: their formulas, constants and report layouts are not described here and must not be changed (owner decision 2026-10-07; each known discrepancy is pinned by a strict `xfail` test in `test_cov_rnd_calc_*.py`). All seven share one pattern: the engineer types inputs, the page calls the tool and shows results, can download a report, and saves the run to history automatically.

| Tool | Tab id | Purpose (one line) | Inputs (kind) | Outputs (kind) |
|---|---|---|---|---|
| Braking | `braking` | Stopping-distance check for a rail-road vehicle | Vehicle mass, speeds, gradients, friction, report header | Result table per speed and gradient, PDF report |
| Hydraulic | `hydraulic` | Size the hydrostatic drive of a vehicle | Vehicle, wheel, drive and pump or motor data, mode | On-screen report, Word and PDF report |
| Qmax | `qmax` | Maximum permissible wheel load | Contact diameter, material strength, safety factor | Qmax values, Word report |
| Load Distribution | `load_distribution` | Wheel-load distribution and unloading check | Total load and split percentages | Q values and pass or fail, Word report |
| Tractive Effort | `tractive_effort` | Tractive effort and power to haul a load | Loads, speed, gradient, curvature, mode | Effort, power, current, Word report |
| Vehicle Performance | `vehicle_performance` | Tractive effort and speed curves for a vehicle | Vehicle, gearbox, engine torque curve | Curves and tables, Word report |
| Spline | `spline` | Strength check of a wheel-drive spline | Spline geometry, material, vehicle data | Safety factor and verdict, Word and PDF report |

Access: every calculator route needs the `rnd` app and the tool's own tab View (`rnd:<tool>:view`). History routes need only the `rnd` app plus owner-or-admin rules (see [Requirements](requirements.md), BR-RND-012). Reports are plain downloads, not managed Word documents ("Save & Edit in Word" is not offered here; see Open points).

## 4. Roles and access
Permission ids follow `module:tab:action`; the full catalogue is in [Permissions](../../12-reference/permissions.md).

| Role / grant | Can do | Data scope |
|---|---|---|
| **R&D head** = a head of the R&D department in Organization > Department (or, while none is set, every R&D user) | Everything on every requirement; accept; respond to BD; give and review tasks; release or return a Technical Offer; link projects | All |
| **Portal admin** | Sees and manages everything but does not decide: accept, review a task and release an offer need a named R&D head or the Review right (owner decision 2026-11-04) | All |
| **R&D engineer** with `rnd:requirements:view` | Sees requirements per the R&D data scope; uploads documents; works tasks given to them | R&D data scope: Department or wider sees every requirement; "Own records" or "Own + assigned" sees only requirements where the person holds or gave a task (owner decision 2026-11-12) |
| **Review right** `requirements.review` (approve) | Accepts a requirement for someone who is not head; never inherited, tick on purpose | Per record rules |
| **Technical Offer team** `requirements.offer_team` (view, create) | View: sees every requirement and its offers. Create: also uploads an offer on any requirement | All requirements |
| **Design, Electrical, Hydraulic & Pneumatic engineers** | View and download only the requirements on which they hold a task; work their task | Requirements with their task |
| **R&D Tasks** `rnd:tasks` view, create; `tasks.analytics` | Board; Create Task; analytics and all tasks (without analytics only own tasks) | Own or all |
| **Prototype / Research** `rnd:projects` (view, create, edit, delete, approve) | Project work; **approve** is listed in the matrix, but the stage gate route checks `edit` (see Open points) | R&D data scope |
| `projects.costs` (Budget & costs) | Budget card; people with `projects:edit` see it anyway | n/a |
| **Admin only** | History "View All Users" and `/history/admin/*` | All |
| **BD / CRM** | Nothing inside R&D; sees R&D's answer on the CRM record | n/a |

## 5. Approvals
R&D uses **no document type of the central approval engine** (see [Approval types](../../12-reference/approval-types.md): no `rnd.*` key). Decisions are made by named people inside the module and are recorded in the audit trail and Timeline.

| Decision | Who decides | Setting that controls it |
|---|---|---|
| Accept a requirement revision | R&D head, or holder of `requirements.review` approve | R&D heads are set in Organization > Department |
| Release or return an uploaded Technical Offer | R&D head (`technical_offers.approve`) | Same |
| Task approval request ("ask for approval") | The person who gave the task, or the R&D head | None |
| Completed task review | Whoever gave the task (or head) can reopen it | None |
| Stage move to Handover or Closed | Project editors; gates are rules, not approvers | None |

## 6. Data
Full columns: [Database dictionary: rnd](../../12-reference/database/rnd.md) (23 tables).

| Number series | Format | Source |
|---|---|---|
| R&D ID (requirement) | `RDR-YYYY-NNNN`, revision code `RDR-YYYY-NNNN-R0`, `-R1` | `rnd/services/requirements.py` (year in IST) |
| R&D project | `RND-YYYY-NNNN` | `rnd/service.py` |
| R&D Technical Offer | `TO-<CRM number>`, revision `-R1`, `-R2` | `rnd/services/technical_offers.py` |
| BD Technical Offer (uploaded by BD) | `BTO-<CRM number>` | same |

| Table group | Tables | Purpose |
|---|---|---|
| Intake | `rnd_requirements`, `rnd_requirement_revisions` | R&D ID and each BD send |
| Work on a requirement | `rnd_requirement_tasks`, `rnd_task_events`, `rnd_task_approvals`, `rnd_requirement_access` (legacy, no screen), `rnd_requirement_doc_visibility` (file category), `rnd_requirement_project_links`, `rnd_technical_offers`, `rnd_team_members` (legacy lists) | Tasks, approvals, documents, offers |
| Projects | `rnd_projects`, `rnd_feasibility_studies`, `rnd_project_tasks`, `rnd_project_task_events`, `rnd_documents` | Prototype / Research, with tasks also on PM projects (`pm_project_id`) and past machines (`machine_id`) |
| Calculators | `rnd_calculation_history` plus seven per-tool snapshot tables | Saved runs |

The requirement itself stays on the CRM record (single source of truth); R&D holds only the R&D-side record on top.

## 7. Interfaces
- API: [API reference: rnd](../../12-reference/api/rnd.md) (120 operations). Routers: `routes/requirements.py`, `requirement_work.py`, `technical_offers.py`, `tasks.py`, `project_tasks.py`, `projects.py`, `documents.py`, `history.py`, `calculations.py`, `dashboard.py`, `settings.py`.
- Notifications: [events](../../12-reference/notification-events.md), group `rnd` and the `rnd_*` entries of `crm`. Task and approval notices go to bell and Teams.
- Jobs: [scheduled jobs](../../12-reference/scheduled-jobs.md): `rnd_review_reminders` (requirement waiting for acceptance), `rnd_task_reminders` (due today, due tomorrow, overdue, escalated overdue).
- Other modules:

| Module | Link |
|---|---|
| CRM | Reads inquiries and tenders sent with "Send Technical Requirement to R&D"; writes R&D's response and files back as CRM documents flagged shared via TOR; BD's Technical Offers share the offer list |
| Design, Electrical, Hydraulic & Pneumatic | Engineers get tasks on a requirement; nothing else is shared yet |
| Project Management | R&D tasks hang on PM projects (R&D heads, admins and the project manager give and review them) |
| Finance | A project can link a Finance budget; the budget card shows budget, committed (open POs), actual (posted vouchers) and available |
| SharePoint | Project files under `RnD-media`, requirement and offer files under `CRM-media` |

Page links use signed record references (`recordPath` / `useRecordId`), never raw ids.

## 8. Settings (gear icon)
The R&D Settings page is read only. It lists the R&D heads (from Organization > Department) and says whether you can create Technical Offers. Team lists no longer live here: the Technical Offer team is a permission (`requirements.offer_team`).

| Switch | Default | Effect |
|---|---|---|
| R&D head set in Organization > Department | none | With none set, every R&D user acts as head for work; "head" notices go to admins only |
| Role "Assign to" rules (`requirements.tasks`, `projects.tasks`, `projects.team`) | allow all | Limit who a role may give tasks to or name as project lead or team |
| Role visibility (Requirements list columns, project form sections, Create Task sections) | all shown | Hide sections for a role; the server also refuses hidden values |

## 9. Known limits and deferred items
- Calculator reports are Word or PDF downloads, not managed Word documents.
- A calculation cannot be tied to a project, a requirement or a Design document.
- The handover tick "Approved BOM & routing" is a manual statement, not linked to a Design BOM.
- No editable engineering constants or calculator settings.
- Return to BD does not exist; BD sends a new revision instead.

## Open points
- verify: `rnd:projects:approve` is in the permission matrix and in the old design note, but `POST /rnd/projects/{id}/stage` only declares `require_tab_action(... edit)` (API reference). Confirm whether `approve` is meant to gate Handover and Closed.
- verify: `notification-events.md` still lists `rnd_returned` (crm group) and `direct:rnd_requirement_returned`, although Return to BD is removed. Confirm they are dead entries.
- verify: calculator "Save & Edit in Word" (managed Word document) is not offered; the owner rule says generated documents are Word-first.
- verify: R&D data scope default for a role with nothing set ("own + assigned" since 2026-10-10 per memory) was not re-read in `core/data_scope.py` for this edit.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API: rnd](../../12-reference/api/rnd.md) · [Database: rnd](../../12-reference/database/rnd.md) · [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md)
- [Design overview](../design/overview.md)
