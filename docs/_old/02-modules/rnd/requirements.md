---
doc_id: ERP-SRS-RND-001
title: R&D: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-25
review_cycle: Monthly
---

# R&D: requirements

## 1. Introduction
This document lists what the R&D module must do, as built on 2026-11-25. Scope: requirement inbox (from BD), tasks and approval requests, Technical Offers, documents, Prototype / Research projects, project tasks on PM projects and past machines, and the calculators (overview level). Terms: see the [glossary](../../00-overview/glossary.md). "Head" means a head of the R&D department in Organization > Department. Calculator formulas are out of scope and untouchable.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-RND-001 | The system shall list every CRM inquiry or tender that BD sent to R&D, with its R&D ID `RDR-YYYY-NNNN`, the current revision, status, customer, product, BD owner and last received date. | Must | Owner flow | `routes/requirements.py` `list_requirements` |
| FR-RND-002 | The system shall create a new revision (R0, R1...) each time BD sends or re-sends the requirement, and mark an unanswered earlier revision "superseded". | Must | Owner decision 2026-10-31 (re-send only if the Customer Requirement changed) | `services/requirements.py` `on_bd_submit` |
| FR-RND-003 | The system shall show what BD changed in each re-send (field, before, after) and BD's reason (customer changed, correction of BD's mistake, other). | Must | R&D rework | `RequirementReviewBar.tsx`, `revisions_out` |
| FR-RND-004 | The system shall let the R&D head, or a holder of Requirements > Review > Approve, accept the latest revision; an admin who is not a named head shall be refused. | Must | Owner decision 2026-11-04 | `requirement_access.can_accept`, `requirements.accept` |
| FR-RND-005 | The system shall refuse tasks, an R&D Technical Offer and a response to BD until the latest revision is accepted (or already responded). | Must | R&D rework | `requirements.require_accepted` |
| FR-RND-006 | The system shall let R&D respond to BD with remarks and files, require a delay reason when answered after the due date, and file the files with the CRM record. | Must | Owner flow | `routes/requirements.py` `respond_to_request` |
| FR-RND-007 | The system shall let R&D ask BD for more details (the request stays open and R&D's clock pauses) and shall require BD's answer note and channel before the final response. | Should | R&D rework (BD query) | `respond_to_request` (`ask_details`, `bd_told_*`), `test_rnd_bd_query_and_change.py` |
| FR-RND-008 | The system shall let R&D close a request without a response with a reason of at least 10 characters. | Should | R&D rework | `close_request` |
| FR-RND-009 | The system shall let the head give tasks on an accepted requirement to R&D people and to Design, Electrical and Hydraulic & Pneumatic engineers, and give those engineers view and download access to that requirement automatically. | Must | R&D rework | `routes/requirement_work.py`, `requirement_access.has_task` |
| FR-RND-010 | The system shall let a task assignee post updates, tick checklist steps, set work status and progress, split the task into sub-tasks, and complete it with remarks and files (delay reason when late). | Must | Owner decision 2026-10-30 (self-complete) | `requirement_work.py`, `services/task_fields.py` |
| FR-RND-011 | The system shall require a reason and a new completion date when an assignee moves an overdue task, keep the original due date, and notify the giver. | Must | R&D rework | `requirement_work.py` `extend_task`, `rnd_task_events` |
| FR-RND-012 | The system shall let an assignee ask the giver (or the head) for approval of something task-related, allow one pending request per task, and require a reason when it is rejected. | Must | Owner decision 2026-10-30 | `services/task_approvals.py` |
| FR-RND-013 | The system shall let whoever gave a task edit it while open, cancel it, delete a cancelled task, and reopen a completed task with a reason. | Must | R&D rework | `requirement_work.py`, `project_tasks.py` |
| FR-RND-014 | The system shall show a "requirement changed since the task was created" flag on a task when a newer revision is waiting and not accepted. | Should | R&D rework | `requirements.changed_flags` |
| FR-RND-015 | The system shall let the Technical Offer team or the head upload R&D's Technical Offer as a Word (.docx) or PDF file (up to 25 MB, content checked) on an accepted requirement, numbered `TO-<CRM number>` with a revision suffix. | Must | Owner decision 2026-10-30 | `services/technical_offers.py` |
| FR-RND-016 | The system shall hold an uploaded R&D offer as "Pending release" until the head releases it to BD or returns it with a reason; a corrected upload shall become the next revision. | Must | Owner decision 2026-10-30 | `routes/technical_offers.py` |
| FR-RND-017 | The system shall store requirement files under one fixed category (Customer Specification, Technical Specification, Reference Standard, Drawing, Calculation, Test Report, Datasheet, Other; Technical Offer is set by the system), and let the uploader or the head change a category. | Should | R&D rework | `models/document.py`, `set_document_category` |
| FR-RND-018 | The system shall let the head link an existing Prototype / Research project to a requirement and unlink it. | Should | R&D rework | `link_project`, `unlink_project` |
| FR-RND-019 | The system shall create Prototype / Research projects with a number `RND-YYYY-NNNN`, an origin (Existing Projects or New Project) with its proof record or reason, title, objective, priority, dates, leads, team and optional Finance budget. | Must | Owner decision 2026-10-30 | `routes/projects.py`, `services/project_origin.py` |
| FR-RND-020 | The system shall keep one feasibility study per project (costing, sourcing, process, quality ratings and a Go, Conditional Go or No-Go recommendation) and stamp who set the recommendation. | Must | R&D workflow | `routes/projects.py` `upsert_feasibility` |
| FR-RND-021 | The system shall enforce stage gates: moving to Handover or beyond needs a recommendation that is not No-Go; Closed needs all four handover ticks; backwards moves are free; a cancelled project cannot change stage. | Must | R&D workflow | `rnd/service.py` `check_stage_gate` |
| FR-RND-022 | The system shall show a project budget card (budget, committed, actual, available) from the linked Finance budget, only to people with Budget & costs or project edit. | Should | Finance link | `project_budget_spend`, `service.hide_costs` |
| FR-RND-023 | The system shall let R&D heads, admins and the project's manager give R&D tasks on a Project Management project and on a past machine of All Projects, with the same task flow. | Must | Owner decisions 2026-11-03, 2026-11-17 | `routes/project_tasks.py` |
| FR-RND-024 | The system shall provide one R&D Tasks board with filters, a Create Task form by type (Requirement, Prototype, Project), and analytics (total, pending, completed, overdue, average progress, by person and by parent); people without the analytics feature see only tasks assigned to or created by them. | Must | Owner decision 2026-10-30 | `routes/tasks.py`, `services/task_board.py` |
| FR-RND-025 | The system shall send reminders: a requirement waiting for acceptance, and tasks due today, due tomorrow, overdue and overdue for 2 or more days. | Should | R&D rework | Jobs `rnd_review_reminders`, `rnd_task_reminders` |
| FR-RND-026 | The system shall offer seven calculators (Braking, Hydraulic, Qmax, Load Distribution, Tractive Effort, Vehicle Performance, Spline), each gated by its own tab, with downloadable reports. | Must | Module scope | `routes/calculations.py`, `tools/*` |
| FR-RND-027 | The system shall save every calculation to the user's history, keep the typed snapshot of key inputs and results, and let the owner or an admin open, rename or delete a saved row; an admin can list all users. | Should | Module scope | `routes/history.py`, `models/tool_calculations.py` |
| FR-RND-028 | The system shall store project files in SharePoint and stream them through the app, never exposing the raw SharePoint link. | Must | Security | `routes/documents.py` |
| FR-RND-029 | The system shall let a role hide requirement sections, list columns, project form sections and Create Task sections, and shall also refuse hidden values on the server. | Should | Feature permissions (2026-10-16) | `core/features/rnd.py`, `core/visibility.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-RND-001 | R&D heads are the heads of the R&D department in Organization > Department; with none set, R&D users act as head and head notices go to admins only. | `requirement_access.heads` |
| BR-RND-002 | An admin does not decide by being admin: accept, task review and offer release need a named head or the Review right. | Owner decision 2026-11-04; `is_head_for_decision` |
| BR-RND-003 | Return to BD does not exist. R&D accepts, responds, closes or asks BD for details. BD sends a new revision to change what R&D sees. | Owner decision 2026-10-30 |
| BR-RND-004 | A re-send to R&D happens only if the Customer Requirement changed. | Owner decision 2026-10-31 (CRM side) |
| BR-RND-005 | Accept applies only to the latest revision in "submitted" state; an older or already answered revision returns a clear 409. | `requirements.accept` |
| BR-RND-006 | The R&D data scope wins over "R&D sees all": with "Own records" or "Own + assigned" a person sees only requirements where they hold or gave a task. | Owner decision 2026-11-12; `sees_every_requirement` |
| BR-RND-007 | People outside R&D only view and download the requirements on which they hold a task. | `requirement_access.access_for` |
| BR-RND-008 | A task is "open"; the assignee completes it themselves (it becomes "closed") with completion remarks. The giver can cancel an open task or reopen a closed one with a reason. The old "submitted" state is kept in the model but is no longer used by the complete route. | `requirement_work.py` `complete_task`, `reopen_task`, `cancel_task` |
| BR-RND-016 | A task can be split into sub-tasks one level deep only; a task cannot be completed while a sub-task is open or while its checklist has unticked steps. | `create_subtask`, `complete_task`, `task_fields.ensure_checklist_done` |
| BR-RND-009 | A task cannot be completed while an approval request on it is pending; approvals can be decided only on an open task. | `task_approvals.ensure_none_pending`, `ensure_task_open` |
| BR-RND-010 | A project cannot be deleted while it still has attachments or documents. Delete is a soft delete. | `routes/projects.py` `delete_project` |
| BR-RND-011 | BD's own offer (`BTO-...`) is quotable at once and R&D cannot change it; a released R&D offer cannot be deleted. | `routes/technical_offers.py` |
| BR-RND-012 | Calculation history rows are the owner's; the owner or an admin may open, rename or delete; only admins list other users. A saved payload (inputs plus results) over 200 KB is refused. | `routes/history.py` |
| BR-RND-013 | Calculator formulas and constants are never changed without a fresh owner decision. | Owner decision 2026-10-07; strict xfail tests |
| BR-RND-014 | A project's budget figures are hidden from people without Budget & costs who cannot edit projects. | `service.hide_costs` |
| BR-RND-015 | A page link to any R&D record uses a signed record reference. | `recordPath`, `useRecordId` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-RND-001 | Security | Every route needs the `rnd` app, a tab check, record rules and, where listed, a feature check; the default is deny. Requirement routes also allow people who hold a task on a requirement. |
| NFR-RND-002 | Security | Calculator report text fields that reach LaTeX are escaped, the compiler runs without shell escape, and `lualatex` is not used (see tests `test_rnd_latex_escaping.py`). |
| NFR-RND-003 | Security | Files are streamed through the application token; SharePoint links are never handed to the browser. A short-lived viewer link is used for in-portal Office preview. |
| NFR-RND-004 | Audit | Projects, feasibility studies and documents are audited; requirement actions write audit entries (`requirement_submitted`, `requirement_accepted`, `requirement_responded`, `requirement_closed`, `requirement_withdrawn`) and a Timeline. |
| NFR-RND-005 | Concurrency | Accept, respond and close lock the requirement or request row; project and offer numbers use an advisory lock on PostgreSQL. |
| NFR-RND-006 | Usability | Error messages state the reason and the fix (for example the 403 names the R&D head and who can grant the right). |
| NFR-RND-007 | Performance | Lists are paged (task board 50 per page) and history lists are capped (100 own rows, 500 admin rows). |
| NFR-RND-008 | Usability | Forms follow the popup standard, shared Select, and no browser dialogs; every popup renders through a portal. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-RND-004 | A requirement revision is "submitted" and the user is a portal admin but not a named head | The user presses Accept | The server answers 403 naming the R&D head and says an admin can grant the Review right |
| FR-RND-005 | The latest revision is "submitted" | A head tries to create a task | The server answers 409 "Accept the requirement first (RDR-... is submitted) ..." |
| FR-RND-002 | R0 is accepted and not answered | BD re-sends the requirement | R1 is created as "submitted" and R0 is "superseded" |
| FR-RND-015 | An accepted requirement | The offer team uploads a `.txt` file renamed `.pdf` | The server answers 422 "This file isn't a real PDF document ..." |
| FR-RND-016 | An uploaded offer is "Pending release" | The head returns it with no reason | 422 "Say what must be corrected ..." |
| FR-RND-012 | A task has a pending approval request | The assignee tries to complete the task | 409 "An approval request on this task is still waiting for a decision ..." |
| FR-RND-021 | A project has no feasibility recommendation | Someone moves it to Handover | 400 "Can't move to Handover yet: the feasibility study has no recommendation ..." |
| FR-RND-021 | Two handover ticks are missing | Someone moves it to Closed | 400 "Can't close the project: the Handover checklist is incomplete - still unticked: ..." |
| FR-RND-027 | A user saves a calculation whose payload is over 200 KB | The save is requested | 413 with the real reason |
| FR-RND-024 | A user without the analytics feature | Opens R&D Tasks | Only tasks assigned to or created by that user are listed |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-RND-001 to 005 | Workflow 1, steps 1 to 5 | Requirements; `GET /rnd/requirements`, `POST .../accept` | `test_rnd_intake.py`, `test_rnd_requirement_scope.py` |
| FR-RND-006 to 008 | Workflow 1, steps 6 to 8 | Requirement detail; `POST /rnd/requirements/requests/{id}/respond`, `.../close` | `test_rnd_bd_query_and_change.py`, `test_rnd_requirement_work.py` |
| FR-RND-009 to 014 | Workflow 2 | Tasks tab; `/rnd/requirement-work/...` | `test_rnd_requirement_work.py`, `test_rnd_task_board.py`, `test_rnd_assignee_rules.py` |
| FR-RND-015, 016 | Workflow 3 | Technical Offers tab; `/rnd/requirement-work/.../technical-offers` | `test_rnd_technical_offers.py` |
| FR-RND-017 | Workflow 1, step 9 | Documents tab | `test_rnd_requirement_work.py` |
| FR-RND-018 to 022 | Workflow 4 | Prototype / Research; `/rnd/projects/...` | `test_rnd_projects.py`, `test_rnd_project_origin.py`, `test_rnd_project_charge.py` |
| FR-RND-023 | Workflow 5 | R&D Tasks; `/rnd/pm-projects/...`, `/rnd/machines/...` | `test_rnd_tasks_on_past_machines.py`, `test_rnd_task_board.py` |
| FR-RND-024, 025 | Workflow 2, 5 | R&D Tasks; `/rnd/tasks` | `test_rnd_task_board.py`, `test_rnd_task_reminders.py` |
| FR-RND-026, 027 | Workflow 6 | Engineering Tools; `/rnd/tools/*`, `/rnd/history/*` | `test_rnd_tool_errors.py`, `test_rnd_tool_snapshots.py`, `test_rnd_history_security.py`, `test_cov_rnd_calc_*.py` |
| FR-RND-028 | Workflow 4, step 9 | `/rnd/documents` | `test_rnd.py` |
| FR-RND-029 | n/a | Role editor, Visibility | verify: no dedicated test found for R&D visibility |

## Open points
- verify: acceptance texts above are taken from the code messages; the exact wording of the 409 and 422 messages can drift, so re-check before quoting to users.
- verify: FR-RND-029 has no matching R&D test file; `test_design_features.py` covers Design only.
- verify: whether the "submitted" task state is still reachable anywhere (the board and old rows may still show it).
- verify: the tab id `rnd:projects:approve` is not enforced by the stage route (see overview, Open points).

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API: rnd](../../12-reference/api/rnd.md) · [Permissions](../../12-reference/permissions.md)
