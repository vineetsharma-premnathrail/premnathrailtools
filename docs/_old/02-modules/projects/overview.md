---
doc_id: ERP-MOD-PRJ-001
title: Project Management: overview
category: Module
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-25
review_cycle: Monthly
---

# Project Management: overview

Replaces the overview of 2026-10-06 (same file name, version 1). That text described Project > Milestones (one per department) > Plan > Tasks with plan approval. The screens now work differently (section 3); the old WBS and plan model is still in the code but no longer used in the UI.

## 1. Purpose and place in the business flow
Project Management tracks one customer order from creation to handover and closure. In the core flow (Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance) it is the spine that every department links its work to: Design, Purchase, Store, Production, Quality and Dispatch records point at the project, and the machine record (owned by [Service and Commissioning](../service-commissioning/overview.md)) is created with it. Code: backend `app/modules/projects`, frontend `src/app/dashboard/projects` (module code PRJ). The route `dashboard/pm` does not exist; `dashboard/ongoing-projects` only redirects to My Tasks.

By owner decision 2026-10-30 one project is one machine. Sales Orders can no longer be raised, so projects made from sales orders (units: vehicles and lots) are historic. Every new project has no units.

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Projects (Add New Project form creates project and machine together) and past machines in one All Projects table | Prototype versus Project choice on create (decision of 2026-10-30; verify: not found in the project form) |
| Project number (PEW series), manager, priority, dates, customer PO and SO number | Gantt chart, timesheet approval (not built) |
| Lifecycle stage Planned to Delivered, Closed, Cancelled, mirrored on the machine | Procurement, Store and Service data entry (done in those modules; shown here as history tabs) |
| Milestones (one owner each), tasks inside milestones, checklist items | Plan approval, task review by the head (legacy WBS flow, not in the UI) |
| My Tasks, Department Board, Dashboard | |
| Documents (SharePoint), history tabs, audit log | |
| Link to one Finance budget, with budget versus spend | Project costing beyond the linked budget |
| Closure checklist and Final Project Report (Word) | |
| R&D tasks given on a project | |

## 3. Screens and navigation
Navigation bar (`ProjectsNav.tsx`): Dashboard, All Projects, Department Board, Department Work, My Tasks. Some tabs show only to Project Management users (`pmOnly`). Tab ids are in [Permissions](../../12-reference/permissions.md), section "Project Management (`projects`)".

| Tab / screen | Purpose | Main actions |
|---|---|---|
| Dashboard | Management view: health of live projects, overdue items | Open a project |
| All Projects | One table, 12 old machine columns plus Stage (Project No., Serial No., Project / Model, Machine Type, Application Type, Client, Site, Year of Mfg., Dispatch Date, Commissioning Date, Status, Stage, SRs, Warranty); count chips filter the list; filter menu; search | + Create Project, Export, Import |
| Add New Project (`/dashboard/projects/new`) | The machine form with the project name; tabs Machine Identity, Client & Site, Technical Specs, Timeline & Warranty, Documents | Create project |
| Project page (`/dashboard/projects/[ref]`) | Tabs: Overview, Milestones, Units, Store Issues, Purchases, Tasks, Documents, History | Edit, change stage, link budget, close |
| Machine page (`/dashboard/projects/service-projects/[ref]`) | The machine record (see the Service document) | |
| Department Board | Projects by departments grid | View |
| Department Work | For department heads: the department's milestones, tasks and workload (legacy WBS path; verify current use) | |
| My Tasks (also reached from old Ongoing Projects links) | The viewer's own work in the Plan & Milestones design: Given to me, My tasks in others' milestones, Milestones I gave | Add Milestone, start, complete, tick checklist, comment, upload files |
| Project Plan & Milestones | The same design inside a project: timeline of milestones, each with tasks | Add Milestone, Edit Milestone, Save Milestone |

Project page "Milestones" tab only shows with the Overview feature "Milestones"; "Units" with the "Units tab" feature; Store Issues, Purchases and Tasks are features of History.

## 4. Roles and access
Permission ids follow `module:tab:action`.

| Role / grant | Can do | Data scope |
|---|---|---|
| Management: portal admin, Partner (`is_partner`), Director (`is_director`), or anyone holding Project Management > All Projects > Create | Create projects, link a Finance budget, mark Cancelled, move stage | All, subject to role data scope |
| Project manager (field on the project) | Same authority on that project. Does not decide acceptance on the old WBS path unless Partner, Director or holder of the Create tick (an admin alone does not decide, owner decision 2026-11-04) | The project |
| Tab and feature ticks: Overview (view, edit), Overview features Milestones, Milestone status, Tasks, Task Checklist, Task Files, Task Comments, Task Activity Log, Units; Documents; History and its features | Each screen part and button follows its tick (owner decision 2026-11-14: the tick decides) | Role Edit scope: default own and assigned |
| Everyone (no app needed) | My Tasks: their own milestones and the tasks given to them | Own and assigned |
| Milestone owner | Starts and completes the milestone, splits it into tasks | |
| Partner or admin | Moves a project stage backwards, with a reason | |

Role "Assign to" rules restrict who may be picked as owner or assignee (`core/assignee_rules`, keys `projects:overview.milestones` and `projects:overview.tasks`).

## 5. Approvals
| Document type | Approver rule | Setting that controls it |
|---|---|---|
| `projects.milestone_acceptance` WBS acceptance | Management acceptance; self-approval allowed | Approval workflow switch (default off); legacy WBS path |

Other project moves (stage, close, cancel) are direct actions with reasons, not approval requests. Generated list: [Approval types](../../12-reference/approval-types.md). The Final Project Report is a managed Word document.

## 6. Data
Full columns: [Database dictionary: projects](../../12-reference/database/projects.md).

| Table | Purpose |
|---|---|
| `pm_projects` | The project: code, name, client, PO and SO text, manager, dates, status, priority, stage, hold and cancel reasons, closure note and lessons, Finance budget link (`internal_order_id`, unique), customer, CRM source (`source_kind`, `source_id`) |
| `pm_project_tasks` | Milestones (rows with no `milestone_id`: department, one owner, co-owners, dates, colour, icon) and legacy WBS tasks |
| `pm_task_subtasks` | Tasks inside a milestone, and their checklist items (child rows with `parent_id`) |
| `pm_task_updates`, `pm_task_time_logs` | Comments and status history; hours per day |
| `pm_project_documents` | Files, types drawing, report, certificate, specification, contract, other |
| `pm_project_milestones`, `pm_milestone_messages` | Legacy WBS elements (strict sequence, lead, team chat) |
| `pm_project_elements` | Units of historic sales-order projects (vehicle or lot) |

Numbering: project code is typed as a PEW number or left blank to take the next free number (highest used plus 1 across machines, projects and builds). On Add New Project the serial is also the project number. Project statuses: Planning, Active, On hold, Technically complete, Closed, Cancelled. Lifecycle stages: Planned, Design, Manufacturing, Assembly, Testing, Ready for Dispatch, Dispatched, Commissioning, Handover, Delivered, Closed, Cancelled. Milestone statuses in the current UI: To do (shown Not started), In progress, On hold, Done (Achieved), Cancelled. Task statuses: To do, In progress, On hold, Done. Priority: Standard or Urgent.

## 7. Interfaces
- API: [projects API reference](../../12-reference/api/projects.md). Prefixes: `/projects` (management side), `/pm-ongoing` (My Tasks), `/pm-work` (legacy department work).
- Service: the machine is created with the project; project stage is copied to the machine; Service works on Dispatched or later (`lifecycle.py`).
- Finance: `internal_order_id` links one budget (internal order); budget, committed (open POs), actual (posted vouchers) and available are shown on Overview (`accounts/services/project_budget.py`).
- Procurement and Store: History tabs list purchases and store issues charged to the project; departments link by project (`so_projects.py`).
- R&D: R&D tasks can be given on a project (`rnd_project_tasks.pm_project_id`); they keep the R&D flow. A project that has R&D tasks cannot be deleted.
- CRM: optional source inquiry or tender, with a CRM delete guard.
- SharePoint: project files under Projects-media.
- Notifications: [events](../../12-reference/notification-events.md) (project manager assigned, hold, resume, cancel, milestone done, technically complete). Job: `pm_reminders` ([jobs](../../12-reference/scheduled-jobs.md)).

## 8. Settings (gear icon)
No Project Management settings page found. Behaviour is controlled by role ticks, role data scope and the "Assign to" rules. verify: any hidden setting.

## 9. Known limits and deferred items
1. Two models live together: the current Milestones and Tasks (department tasks) and the older WBS, plan and `pm-work` routes. Closure, delete and several messages still say "WBS". Needs an owner decision to retire the old model.
2. A project made on Add New Project stays in status Planning; the "Release project" button shows only for older Planning projects that have WBS elements. verify: what moves a new project to Active.
3. Project start and handover dates are not asked on Add New Project; set them later on Overview. Dates are required when saving the Overview form.
4. Customer PO is required on Add New Project; SO number is optional there.
5. A Finance budget cannot be linked while creating; link it afterwards on Overview (management only).
6. No file attachments on tasks in the old model; the current Task has a Files tab.
7. Activities, Meetings, Gantt and timesheet approval are not built.

## Open points
- verify: Prototype versus Project choice on create (decision 2026-10-30) is not in the current project form.
- verify: module visibility lock (the old text said Project Management is locked to Azure admins); the file `core/module_visibility.py` no longer exists.
- verify: how a new project reaches Active (see 9.2) and who sees the Release button.
- verify: Department Work page content under the current model.
- verify: Dashboard figures and Department Board columns.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Service and Commissioning overview](../service-commissioning/overview.md)
- [API: projects](../../12-reference/api/projects.md) · [Database: projects](../../12-reference/database/projects.md) · [Permissions](../../12-reference/permissions.md)
