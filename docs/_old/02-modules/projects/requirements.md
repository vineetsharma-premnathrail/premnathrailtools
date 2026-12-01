---
doc_id: ERP-SRS-PRJ-001
title: Project Management: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Project Management: requirements

## 1. Introduction
Scope: the project record, its lifecycle stage, milestones and tasks, My Tasks, documents, the Finance budget link, closure, and R&D tasks given on a project. Terms: **project** = one customer order tracked by a PEW number (table `pm_projects`); **milestone** = a result one person owes by a date (stored as a department task); **task** = a step inside a milestone; **checklist item** = a line under a task; see the [glossary](../../00-overview/glossary.md).

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-PRJ-001 | The system shall create a project together with its machine in one save and roll both back if either fails. | Must | Owner 2026-10-27 | `routes/project.py::create_project_with_machine` |
| FR-PRJ-002 | The system shall number projects in the PEW series (next free number, or a typed number such as PEW-64A), shared with machines and builds. | Must | Owner 2026-10-26 | `core/pew_numbers.py`, `_check_code` |
| FR-PRJ-003 | The system shall require project name, customer and a customer PO number; the PO and SO text are plain text, not links. | Must | | `schemas/project.py` |
| FR-PRJ-004 | The system shall default the project manager to the creator and require every project to keep a manager. | Must | | `_add_project`, `update_project` |
| FR-PRJ-005 | The system shall keep priority as Standard or Urgent. | Must | Owner 2026-10-30 | `core/priority.py` |
| FR-PRJ-006 | The system shall hold a lifecycle stage per project (twelve stages) separate from the workflow status. | Must | Owner 2026-10-26, 2026-11-23 | `projects/lifecycle.py` |
| FR-PRJ-007 | The system shall copy a project's stage to its machines. | Must | | `lifecycle.mirror_to_machines` |
| FR-PRJ-008 | The system shall let the project manager or management move the stage forward by any number of steps, and let only an admin or a Partner move it back, with a reason. | Must | Owner 2026-10-31 | `lifecycle.set_stage`, `move_project_stage` |
| FR-PRJ-009 | The system shall require a reason and management role to mark a project Cancelled. | Must | Owner 2026-11-23 | `move_project_stage` |
| FR-PRJ-010 | The system shall move a project to Dispatched by itself when every live unit is dispatched or delivered. | Should | | `lifecycle.on_units_changed` |
| FR-PRJ-011 | The system shall move project status through Planning, Active, On hold, Technically complete, Closed and Cancelled only through one transition endpoint. Activate needs the project in Planning, at least one department WBS element, and a lead on every WBS (legacy path; refusals: "Add at least one department WBS before releasing the project - releasing is what sends WBS elements to the departments." and "No lead is set for: <titles>. Edit each WBS and pick the person who represents the department - otherwise nobody would plan it."). | Must | | `routes/project.py::transition_project` (action activate, `POST /projects/{id}/transition`) |
| FR-PRJ-012 | The system shall let a manager give a milestone to one person of a department with a due date; the owner is told at once. | Must | Owner 2026-10-14 | `routes/project_tasks.py::create_task` |
| FR-PRJ-013 | The system shall let the owner start a milestone, split it into tasks and mark it done once every task is done. | Must | | `project_tasks.py` (status action) |
| FR-PRJ-014 | The system shall limit task due dates to the milestone's due date and checklist items to open tasks. | Must | | `project_tasks.py` |
| FR-PRJ-015 | The system shall let the manager reopen a done milestone and cancel an open one, each with a reason. | Must | | `project_tasks.py` |
| FR-PRJ-016 | The system shall show each user only their own milestones and tasks in My Tasks. | Must | Owner 2026-10-14 | `/pm-ongoing/my` |
| FR-PRJ-017 | The system shall let people comment on a task, tag colleagues with @, attach files and log hours. | Should | | `pm_task_updates`, `pm_task_time_logs` |
| FR-PRJ-018 | The system shall store project files in SharePoint with types drawing, report, certificate, specification, contract and other. | Must | | `routes/documents.py` |
| FR-PRJ-019 | The system shall link at most one Finance budget to a project and one project to a budget; linking is a management action and not allowed at create. | Must | Owner 2026-10-27 | `update_project`, `budget_options` |
| FR-PRJ-020 | The system shall show the linked budget, committed amount (open POs), actual (posted vouchers) and available amount on Overview. | Must | | `GET /projects/{id}/budget` |
| FR-PRJ-021 | The system shall list the purchases, store issues and tasks charged to a project on the project's history tabs. | Should | Owner 2026-11-14 | `GET /projects/{id}/purchases`, `/store-issues`, `/task-history` (`routes/project_history.py`; handlers `project_purchases`, `project_store_issues`, `project_task_history`); test `test_project_history_tabs.py` |
| FR-PRJ-022 | The system shall show a 360 Units table, or one Whole project row for a project without units. | Should | Owner 2026-10-30 | `routes/units.py` |
| FR-PRJ-023 | The system shall hold a closure checklist and block closing until required checks pass, a closure note is typed and document filing is confirmed. | Must | | `closure.py` |
| FR-PRJ-024 | The system shall produce a Final Project Report as a managed Word document. | Should | Owner (Word first) | `closure.py::_report_target` |
| FR-PRJ-025 | The system shall allow deleting only a Planning project that has no machine, milestones, tasks (including R&D tasks) or documents. | Must | | `delete_project` |
| FR-PRJ-026 | The system shall record every change in a project history with who and when. | Must | | `workflow.audit`, `routes/project_history.py` |
| FR-PRJ-027 | The system shall let R&D give tasks on a project (R&D Tasks > Project) while keeping the R&D flow. | Should | Owner 2026-11-03 | `rnd/models/project_task.py` |
| FR-PRJ-028 | The system shall send daily reminders (09:15) for tasks due and overdue and milestones overdue, with escalation. | Should | | `tasks/pm_reminders.py` |
| FR-PRJ-029 | The system shall offer All Projects export and import (import needs Create too). | Should | | `components/projects/ProjectListView.tsx` |
| FR-PRJ-030 | The system shall let the project manager put a project on hold with a reason visible to departments and resume it. | Should | | `transition_project` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-PRJ-001 | Management = admin, Partner, Director, or holder of All Projects > Create. The project manager has the same authority on that project. | `workflow.is_management`, `can_manage` |
| BR-PRJ-002 | The tick decides: a ticked tab or feature allows the action if the project is inside the role's Edit scope (default own and assigned). | `workflow.ticked_on`, `require_manage` (owner 2026-11-14) |
| BR-PRJ-003 | A project code can change only while the project is in Planning; the machine serial follows it unless an RRV build is signed off. | `update_project`, `rename_machine_serial` |
| BR-PRJ-004 | Target handover date cannot be before the start date, and cannot be earlier than a live legacy WBS date. | `update_project` |
| BR-PRJ-005 | Closed and Cancelled projects accept only the closure note and lessons learned. | `update_project` |
| BR-PRJ-006 | A milestone due date cannot be in the past when created; milestone and task start dates must not run past the due date. | `project_tasks.py` |
| BR-PRJ-007 | A milestone owner must belong to the chosen department. | `_person_in` |
| BR-PRJ-008 | A milestone cannot be deleted when tasks in it are completed, or linked to a Design deliverable. | `project_tasks.py` |
| BR-PRJ-009 | A task cannot be Done while checklist items are open. | `project_tasks.py` |
| BR-PRJ-010 | Only a Done milestone can be reopened (reason needed); only an open milestone can be cancelled (reason needed). | `project_tasks.py` |
| BR-PRJ-011 | Hold needs a reason; cancel needs a reason and closes all open milestones and tasks. | `transition_project` |
| BR-PRJ-012 | Close needs the closure checks, a closure note, confirmation that documents are filed, and status Planning, Active or Technically complete. | `transition_project`, `closure.require_closable` |
| BR-PRJ-013 | A budget linked to another project, or not Open or In progress, cannot be linked; a budget with posted spend cannot be unlinked. | `_linkable_budget`, `project_budget.check_unlinkable` |
| BR-PRJ-014 | Moving a project stage when it is Closed or Cancelled is refused. | `move_project_stage` |
| BR-PRJ-015 | Stage Dispatched or later by a non-manager is refused while units are undispatched. | `move_project_stage` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-PRJ-001 | Security | Every route needs the `projects` app or its feature tick; My Tasks routes need only sign-in and show own items. Data scope applies to single records. |
| NFR-PRJ-002 | Security | Project pages use signed record references; an edited link shows Invalid link. |
| NFR-PRJ-003 | Audit | Every project change writes a history line with old and new values where a field changed. |
| NFR-PRJ-004 | Usability | Errors give reason and fix, for example which role tick or scope is missing. |
| NFR-PRJ-005 | Usability | Create form is a full-page form with a saved draft banner (no double save, idempotency key). |
| NFR-PRJ-006 | Reliability | Project create and its machine commit or roll back together. |
| NFR-PRJ-007 | Performance | Lists load scoped; the 360 table and history tabs read scoped queries. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-PRJ-001 | A management user, free serial PEW-90 | Add New Project submitted with name, client, PO | Project PEW-90 (Planning, stage Planned) and machine PEW-90 exist and are linked |
| FR-PRJ-008 | Project at stage Testing | A non-admin non-Partner moves it to Design | 403 "Only an admin or a Partner can move PEW-90 back from Testing to Design ..." |
| FR-PRJ-009 | Any project | Cancel stage without a reason | 422 "Give a reason for marking PEW-90 Cancelled ..." |
| FR-PRJ-019 | Budget B linked to project X | Project Y tries to link B | Refused: budget held by another project (not offered in the list) |
| FR-PRJ-023 | A project with an open task | Close is pressed | 409 "Can't close yet - No open tasks: n task(s) still open ... Cancel or finish them." |
| FR-PRJ-025 | A Planning project with a machine | Delete is pressed | 409 "Machine ... belongs to this project. Cancel the project instead ..." |
| FR-PRJ-013 | Milestone with an unfinished task | Owner marks it done | 409 "n sub-task(s) are not done yet ..." |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-PRJ-001..005 | Workflow 1 | Add New Project; `POST /projects/with-machine` | `test_pm_project_with_machine.py`, `test_pm_project_create_rules.py`, `test_pm_project_po_so.py`, `test_pew_number_series.py` |
| FR-PRJ-006..010, 014 | Workflow 2 | `POST /projects/{id}/stage` | `test_pm_lifecycle_stage.py`, `test_cov_projects_lifecycle.py` |
| FR-PRJ-011, 030 | Workflow 5 | `POST /projects/{id}/transition` | `test_pm_review_fixes.py` (verify) |
| FR-PRJ-012..017 | Workflow 3 | Plan & Milestones; `/projects/{id}/project-tasks`, `/pm-ongoing` | `test_pm_team_sequence_chat.py`, `test_pm_department_workflow.py` (legacy path; verify) |
| FR-PRJ-019, 020 | Workflow 4 | Overview budget card | `test_project_budget_link.py` |
| FR-PRJ-021, 022 | Workflow 6 | History tabs, Units | `test_project_history_tabs.py`, `test_project_level_links.py` |
| FR-PRJ-023..025 | Workflow 5 | Closure panel | `test_pm_wbs_delete_dependents.py` (verify) |
| FR-PRJ-027 | Workflow 7 | R&D Tasks > Project | `test_rnd_project_origin.py`, `test_rnd_project_charge.py` |
| NFR-PRJ-001 | all | all routes | `test_rbac_projects.py`, `test_erp_pm_central_authz.py`, `test_pm_rnd_tick_decides.py` |

Full list: [Testing inventory](../../12-reference/testing-inventory.md).

## Open points
- verify: test mapping for rows marked verify.
- verify: owner decision whether a Planning project should move to Active automatically.
- verify: whether FR-PRJ-016 My Tasks shows "Milestones I gave" to people with no Project Management app.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Service requirements](../service-commissioning/requirements.md) · [API: projects](../../12-reference/api/projects.md)
