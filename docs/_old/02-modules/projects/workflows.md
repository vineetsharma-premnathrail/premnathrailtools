---
doc_id: ERP-WF-PRJ-001
title: Project Management: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Project Management: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  A[Add New Project + machine] --> B[Add milestones to owners]
  B --> C[Owners split into tasks and work]
  C --> D[Stage moves: Design to Handover]
  D --> E[Delivered]
  E --> F[Closure checklist + Final Project Report]
  F --> G[Closed]
```
Figure 1: A project from creation to closure. Stage moves are separate from milestones. Text equivalent in sections 2 to 7.

## 2. Process: create a project and move its stage
**Trigger:** an order is won. **Actors:** management user; project manager. **Result:** project in Planning, machine linked, stage tracked.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Management | All Projects > + Create Project; fills the machine form with the project name | Creates project (Planning, stage Planned, manager = creator) and machine in one save; manager gets a "You are project manager" message | 2 |
| 2 | Management | Opens the project, Overview tab > Edit: sets dates, manager, priority, SO number | Saves with a history line per changed field | 3 |
| 3 | PM | Moves the stage (Design, Manufacturing, Assembly, Testing, Ready for Dispatch, Dispatched, Commissioning, Handover, Delivered) | Stage copied to the machine; history line "Stage: A to B"; may skip steps forward | 4 |
| 4 | System | Units of an old sales-order project all dispatched | Stage becomes Dispatched by itself | 5 |
| 5 | Admin or Partner | Moves back | Needs a reason | 6 |
| 6 | Management | Cancelled | Needs a reason; management only | End |

**States:** status Planning > Active > On hold > Technically complete > Closed; Cancelled from Planning, Active or On hold. Stage is separate (twelve values). Delivered and Closed stages show the machine's Operational Status instead of the stage on the register.

**Exceptions and controls:**
| Situation | Message (shortened) | Recovery |
|---|---|---|
| No permission | "Only authorised management can create projects - Partners, Directors, or users an admin grants 'Project Management > All Projects > Create' ..." | Ask an admin |
| Project closed | "Project ... is Closed - its stage can't change. Reopen it first if work continues." | |
| Units not dispatched | "Units ... of ... are not dispatched yet - the stage moves to Dispatched by itself when they ship. Only management can set it earlier." | Ask management |
| Code change after Planning | "The project code can only change while the project is in Planning ..." | Keep the code |
| Handover before start | "Target handover date ... is before the start date ... Fix one of the dates." | Fix dates |

## 3. Process: milestones, tasks and My Tasks
**Trigger:** a project needs work from departments. **Actors:** project manager (or anyone with the Milestones Create tick), milestone owner, task assignee.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | PM | Project > Milestones tab (Project Plan & Milestones) > Add Milestone: name, department, owner, co-owners, start, end date, colour, icon | Creates the milestone (To do); owner is told "New milestone for you"; history line | 2 |
| 2 | Owner | My Tasks > Given to me > opens the milestone; Start | Status In progress | 3 |
| 3 | Owner | Splits it into tasks with assignee, collaborators, dates, priority, labels | Task due date cannot pass the milestone date; assignees see it in My Tasks | 4 |
| 4 | Assignee | Opens the task: sets status (To do, In progress, On hold, Done), ticks Checklist items, adds Files and Comments, logs hours | Done is refused while checklist items are open; every status change goes to the Activity Log; @ tags notify | 5 |
| 5 | Owner or PM | Marks the milestone Done (Achieved) | Refused while tasks are open; the PM and creator are told ("Milestone done") | 6 |
| 6 | PM | Reopens (reason) or cancels (reason) | Owner is told | End |

**States of a milestone:** To do > In progress > Done; On hold with a reason; Cancelled with a reason; Done > In progress by Reopen. Who may change: owner or manager for start and done; the creator or manager for reopen and cancel; the Milestone status feature ticks apply to Project Management users.

**Approvals:** none in this flow (the legacy plan and acceptance approvals are not in the screens).

**Exceptions and controls:**
| Situation | Message (shortened) | Recovery |
|---|---|---|
| Milestone date in the past | "Expected achievable date ... is in the past - pick today or later." | Pick a later date |
| Owner not in department | "... is not in <department>. Pick someone from the <department> list ..." | Pick another person |
| Done with open tasks | "n sub-task(s) are not done yet: ... Finish or remove them first." | Finish tasks |
| Task done with open checklist | "'x' still has n unticked checklist item(s) ... Tick or remove them first." | Tick items |
| Not yours | "'x' isn't yours - only whoever created it and the people it is assigned to can open it." | Ask the owner |
| Project on hold or closed | "Project ... is <status>, so its milestones can't change." | Resume or leave |
| Delete with finished tasks | "'x' can't be deleted - n of its tasks are completed ..." | Cancel it instead |

## 4. Process: link a Finance budget
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Finance | Creates the budget (internal order) in Finance | |
| 2 | Management | Project Overview > Edit > Finance budget | Offers only budgets that are Open or In progress and not held by another project |
| 3 | Management | Saves | History line "Finance budget ... linked"; Overview card shows budget, committed (open POs), actual (posted vouchers), available |
| 4 | Management | Unlinks or changes | Refused if the old budget has posted spend ("check_unlinkable" message from Finance) |

Not allowed at create: "Finance budgets aren't linked when a project is created - create the project first, then link a budget later from the project's Overview, if needed." Non-management users are refused: "Only authorised management can link or change a project's Finance budget".

## 5. Process: hold, cancel, technically complete, close
| Step | Actor | Action | System response |
|---|---|---|---|
| 0 | PM / management | Activate (Planning only; "Release project", shown for older projects with WBS elements) | Needs at least one department WBS element and a lead on each; then status Active and department heads are told. Refusals: "Add at least one department WBS before releasing the project - releasing is what sends WBS elements to the departments." and "No lead is set for: <titles>. Edit each WBS and pick the person who represents the department - otherwise nobody would plan it." (usual reason Activate fails) |
| 1 | PM / management | Hold (Active only) | Needs a reason; everyone on open work is told; Resume brings it back |
| 2 | PM / management | Cancel (Planning, Active, On hold) | Needs a reason; open milestones and tasks are cancelled with "Project cancelled: reason" |
| 3 | PM | Complete (Active) | Needs every WBS achieved (legacy path); sets Technically complete |
| 4 | PM | Overview > Project closure: works through the checklist: every WBS accepted (only if WBS exist), no open tasks, deliverable evidence (advisory), Final Project Report created, documents archived | Shows what is missing |
| 5 | PM | Creates the Final Project Report (managed Word document in SharePoint folder Projects/<code>), reviews it in Word | Report uses schedule, effort, closure note, lessons learned |
| 6 | PM | Close: closure note, confirm documents filed, lessons learned | Status Closed, closure date set, audit; role event "project closed" |

Exceptions: Activate refused without a WBS or without a lead on each WBS (messages in step 0); "Can't activate project ...: it is <status>, and this needs it to be Planning"; "Can't close yet - <check>: <detail>", "Add a closure note: final billing, retention released, warranty start and anything still owed to the customer.", "Confirm that every project document (drawings, reports, certificates) is filed in the Documents tab before closing.", "Give a reason for putting the project on hold - every department will see it."

## 6. Process: documents and history
Documents tab: upload files with a type (drawing, report, certificate, specification, contract, other); files go to SharePoint through the backend; if storage is not configured the message is "File storage (SharePoint) is not configured on the server ... Ask IT". History tab shows the audit log. Store Issues, Purchases and Tasks tabs list what other modules charged to the project; Units shows the 360 table or one Whole project row.

## 7. Process: R&D tasks on a project
R&D gives a task on a project from R&D > R&D Tasks (type Project) and keeps the R&D flow. The PM sees them on the project's Tasks tab (read only). Documents of such a task carry the project reference. A project holding R&D tasks cannot be deleted; cancel it instead.

## 8. Notifications raised
From [notification events](../../12-reference/notification-events.md), group projects.

| Event | Who | Channel |
|---|---|---|
| You are project manager (`pm_project_manager`) | New manager | bell, Teams |
| New milestone for you | Owner | bell |
| Milestone done (`pm_project_task_done`) | PM and creator | bell |
| Milestone reopened, cancelled | Owner | bell |
| Project on hold, resumed, cancelled | People on open work and role subscribers | bell |
| Project technically complete, closed | PM, role subscribers | bell |
| Reminders 09:15: task due tomorrow, task overdue (head from 2nd day), milestone overdue (PM daily; Directors after 7 days) | Owner, PM, Directors | bell, Teams |

## Open points
- verify: which action moves a new project from Planning to Active (see overview, 9.2).
- verify: reminder rules in `pm_reminders.py` for the current Milestone model (the docstring still speaks of WBS).
- verify: milestone To do shows as "Not started" in the UI strings; status chips not re-read in `ProjectPlan.tsx`.
- verify: whether "Technically complete" is reachable for new projects (it needs every WBS achieved).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Service workflows](../service-commissioning/workflows.md) · [Approval types](../../12-reference/approval-types.md)
