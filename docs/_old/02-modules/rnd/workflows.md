---
doc_id: ERP-WF-RND-001
title: R&D: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# R&D: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  BD[BD sends requirement] --> REV[R&D review: Accept]
  REV --> WORK[Tasks, documents, Technical Offer]
  WORK --> RESP[R&D responds to BD]
  RESP --> NEXT[BD quotes / Design starts]
  REV -.-> PRJ[Link or start Prototype / Research project]
  PRJ --> FEAS[Feasibility] --> HAND[Handover] --> CLOSE[Closed]
  CALC[Calculators] --> HIST[Saved history]
```
Figure 1: R&D in the core flow. The solid path is the customer requirement; the dotted path is project work; calculators run alongside. Text equivalent in sections 2 to 7.

## 2. Process 1: Requirement from BD to R&D's response
**Trigger:** BD uses "Send Technical Requirement to R&D" on a CRM inquiry or tender. **Actors:** BD user, R&D head, R&D engineer. **Result:** BD has R&D's response, or R&D closed the request with a reason.

```mermaid
flowchart TD
  A[BD sends or re-sends] --> B[Revision Rn: Submitted]
  B -->|R&D head or Review right| C[Accepted]
  B -->|earlier unanswered revision| X[Superseded]
  C --> D[R&D works: tasks, offer, documents]
  D --> E[R&D responds to BD]
  E --> F[Responded]
  C -->|nothing to deliver, reason 10+ chars| G[Closed by R&D]
  C -->|ask for details| H[Waiting on BD]
  H -->|BD replies| C
  B -->|BD takes it back before R&D starts| W[Taken back by BD]
```
Figure 2: Status of one requirement revision. Text equivalent: the table below and the state list.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | BD user | Sends the requirement from CRM | First send creates `RDR-YYYY-NNNN` and revision R0; a re-send adds R1, R2 and marks an unanswered older revision "Superseded"; R&D head is told ("New requirement for R&D") | 2 |
| 2 | R&D head | Opens the requirement (Requirements tab) | Detail shows review bar, what BD changed, BD's reason, sections per role | 3 |
| 3 | R&D head or Review holder | Presses **Accept** and confirms | Revision becomes "Accepted"; BD requester and owner are told ("R&D accepted ...") | 4 |
| 4 | R&D head | Gives tasks, links a project, uploads documents | Workflow 2, 3 and 4 | 5 |
| 5 | R&D (head, engineer named on an old request, or holder of a legacy respond tick) | Needs more input: sends a question to BD | Request stays open; BD is told; R&D's clock pauses | 5a |
| 5a | BD | Answers on the record | R&D told ("BD replied to R&D's question") with a new due date | 6 |
| 6 | R&D (with Requirements > CRM request > Submit) | Responds with remarks and/or files; after BD's question, also records the channel and note of what BD told R&D | Files go to the CRM record flagged "shared via TOR"; revision becomes "Responded"; BD is told | end |
| 6b | R&D | Closes without a response and gives a reason of at least 10 characters | Revision becomes "Closed by R&D"; BD is told and can re-send later | end |

**States:** Submitted > Accepted > Responded, or Closed by R&D, Superseded (by a newer send), Taken back by BD. "Returned" exists only on revisions made before 2026-10-30. Who moves them: BD sends, withdraws; the head or Review holder accepts; the head or the person allowed to respond answers or closes. A revision still waiting for review can be closed only by a reviewer.

**Approvals:** none in the central engine. Accept is one head's decision; the audit entries and the Timeline record who did what.

**Exceptions and controls:**
| Situation | Message the user sees (shortened) | Recovery |
|---|---|---|
| Accept by an admin who is not head | "Only the R&D head (names) or someone with R&D > Requirements > Review can accept a requirement - an admin does not decide just because they are admin ..." | Ask the head, or grant the Review right in Organization > Role & Permissions |
| Work before Accept | "Accept the requirement first (RDR-... is submitted) before you ... R&D must review it first." | Accept first |
| Newer revision exists | "R1 is newer - review the latest revision (RDR-...-R1)." | Reload and review the latest |
| Respond to an answered request | The CRM request is already answered or closed | Nothing to do |
| Close without reason | A reason of at least 10 characters is mandatory | Type the reason |
| No access | "You don't have access to this requirement - ask the R&D head (names) to give you a task on it." | Ask for a task |
| Scope hides it | "Your R&D data access is '...', so you see only the requirements you hold or gave a task on ..." | Ask an admin to widen R&D data access |
| File storage missing | "SharePoint isn't configured on the server ..." | Ask IT to set `SHAREPOINT_SITE_ID`, or respond with remarks only |

## 3. Process 2: Tasks, sub-tasks and approval requests
**Trigger:** The head gives a task on an accepted requirement (or on a project, see processes 4 and 5). **Actors:** giver (head), assignee, sub-task assignees. **Result:** task closed with completion remarks, or cancelled.

```mermaid
flowchart TD
  A[Create Task] --> B[Open]
  B -->|assignee ticks steps, posts updates| B
  B -->|due date passed: reason + new date| B
  B -->|ask for approval| P[Approval pending]
  P -->|giver approves or rejects| B
  B -->|complete with remarks| C[Closed]
  C -->|giver reopens with reason| B
  B -->|giver cancels| X[Cancelled]
  X -->|delete| D[Deleted]
```
Figure 3: Life of a task. Text equivalent in the table.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Head (or a holder of `tasks` create) | Create Task: title, assignee, due date, optional remarks, files, priority, start date, checklist | Task is "Open"; assignee is told (bell and Teams); assignee's department head is told; assignee gets View and Download on the requirement | 2 |
| 2 | Assignee | Updates work status, ticks checklist steps, enters progress (progress follows the checklist when there is one), posts notes and files | Giver is told | 3 |
| 3 | Assignee | Past the due date: gives a reason and a new completion date | New due date saved; original due date kept; giver (and head) told | 3 |
| 4 | Assignee | **Add Sub-task** for other people (one level) | Each sub-task follows this same flow; the parent cannot close until they are done | 3 |
| 5 | Assignee | **Ask for approval**, writes what needs approval, **Send for approval** | One pending request per task; giver or head told (bell and Teams); the button then reads "Approval pending" | 6 |
| 6 | Giver or head | Approves or rejects (reason needed to reject) | Assignee told; the task stays open | 3 |
| 7 | Assignee | **Complete task** with completion remarks (and a delay reason when late) | Task "Closed"; giver told | 8 |
| 8 | Giver | Reopens with a reason, or leaves it | Task "Open" again and assignee told | 3 |
| 9 | Giver | Cancels an open task; deletes a cancelled one | Pending approvals are withdrawn automatically | end |

**Exceptions and controls:**
| Situation | Message (shortened) | Recovery |
|---|---|---|
| Complete with a pending approval | "An approval request on this task is still waiting for a decision. Wait for it, or withdraw it, before completing the task." | Wait or withdraw |
| Complete with open sub-tasks | "n sub-task(s) are still open: ... They must be completed or cancelled before this task." | Close or cancel them |
| Complete with no remarks | "Describe what you did (completion remarks) before completing the task." | Write remarks |
| Re-date to the past or to the same date | "New completion date ... must be after the current due date (...)." | Pick a later date |
| Second approval request | "This task already has an approval request waiting for a decision ..." | Wait or withdraw |
| Reject without a reason | "Enter why you reject it - the assignee needs to know what to change." | Type the reason |
| Task on a revision not accepted | 409 "Accept the requirement first ..." | Accept first |
| Sub-task of a sub-task | "This is already a sub-task - sub-tasks can't be split further ..." | Ask the giver for another task |

**Reminders:** due today, due tomorrow, overdue every day, overdue for 2 or more days every 3 days to the escalation people (job `rnd_task_reminders`).

## 4. Process 3: Technical Offer
**Trigger:** An accepted requirement needs R&D's offer. **Actors:** Technical Offer team member or head (uploader), R&D head (release). **Result:** a released offer BD can quote.

```mermaid
flowchart LR
  U[Upload .docx or PDF] --> P[Pending release]
  P -->|head releases| R[Released to BD]
  P -->|head returns with reason| T[Returned]
  T -->|corrected upload| P2[Next revision, Pending release]
  R -->|new revision| P2
```
Figure 4: Technical Offer states.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Offer team member or head | Uploads a Word or PDF file with title, offer date, notes | Number `TO-<CRM number>` (revision `-R1`...); status "Pending release"; head told (bell, Teams) | 2 |
| 2 | Head | Opens the offer and file | File streamed through the app | 3 |
| 3 | Head | **Release to BD** (confirm) | Offer is "Released"; BD team told; the file appears on the CRM record as a Technical Offer document | end |
| 3b | Head | **Return for changes** with a reason | Status "Returned"; uploader told | 4 |
| 4 | Uploader | Uploads a corrected file | Next revision, "Pending release" | 2 |

BD's own offers (uploaded in CRM, numbered `BTO-...`) need no R&D requirement, are quotable at once and cannot be changed or deleted by R&D.

**Exceptions:**
| Situation | Message (shortened) |
|---|---|
| Not on the offer team | "You can't upload Technical Offers. Ask an admin to tick R&D > Requirements > 'Technical Offer team (every requirement)' > Create ..." |
| Wrong file | "Only Word (.docx) or PDF files can be uploaded as a Technical Offer." |
| Over 25 MB | "The file is n MB or more; the limit is 25 MB. Reduce it (compress images) and upload again." |
| Content not matching the name | "This file isn't a real PDF document (its content doesn't match its name)." |
| Offer pending and new upload | "Technical Offer ... is Pending release - wait for the R&D head's decision ..." |
| Edit after release | "... is Released, so it can't be changed." |
| Return without a reason | "Say what must be corrected - the person who uploaded the offer sees it on the offer." |

## 5. Process 4: Prototype / Research project
**Trigger:** R&D starts a project (from a requirement or on its own). **Actors:** project lead, team, project editors, head. **Result:** a closed project with handover recorded.

```mermaid
flowchart LR
  I[Initiation] --> R[Research] --> D[Development] --> F[Feasibility]
  F -->|recommendation Go or Conditional Go| H[Handover to Production]
  H -->|four ticks| C[Closed]
```
Figure 5: Stages. Backwards moves are always allowed.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Editor with Create | New project: origin, proof record or reason, title, objective, priority, dates, leads, team, optional Finance budget, attachments | Number `RND-YYYY-NNNN`, stage Initiation, status Active | 2 |
| 2 | Lead or team | Gives tasks (Process 2 flow), uploads files | Files go to SharePoint; task files stay out of Attachments | 3 |
| 3 | Editor | Fills the feasibility study | Estimated unit cost and margin are calculated; the person who set the recommendation is stamped | 4 |
| 4 | Editor | Changes stage | Gates below | 5 |
| 5 | Editor | Ticks the handover list (specs, BOM and routing, process documents, quality standards) | Stored; handover time stamped on first entry into Handover | 6 |
| 6 | Editor | Moves to Closed | Allowed only with all four ticks; end date stamped | end |

**Stage gates and messages:**
| Situation | Message (shortened) |
|---|---|
| To Handover with no recommendation | "Can't move to Handover yet: the feasibility study has no recommendation ..." |
| Recommendation No-Go | "Can't move to Handover: the feasibility study recommends No-Go. Revise the study (or put the project On Hold / Cancel it) instead." |
| To Closed with missing ticks | "Can't close the project: the Handover checklist is incomplete - still unticked: ..." |
| Cancelled project | "This project is cancelled. Set its status back to Active before changing the stage." |
| Same stage | "Project is already in the ... stage." |
| Delete with files | "Can't delete [number]: it still has n attachment(s)/document(s). Delete those first ..." |
| Budget linked to Finance | "The budget comes from Finance budget ... ask Finance to change the amount there, or unlink the budget first." |
| Target before start | "Target end date can't be before the start date." |

## 6. Process 5: R&D tasks on PM projects and past machines
**Trigger:** R&D work is needed on a customer project (Project Management > All Projects) or a past machine. **Actors:** R&D head, admin, project manager, assignee.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | R&D head, admin, or the project's manager or management | R&D Tasks > Create Task, type Project, picks the project or machine | Task is created on the PM project (`pm_project_id`) or machine (`machine_id`); any active person with R&D access can be assigned | 2 |
| 2 | Assignee | Works and completes as in Process 2 | Same messages; a portal admin manages without deciding | end |

The R&D Tasks board shows requirement, prototype and project tasks together. Without the analytics feature a person sees only tasks given to or created by them; with it, all tasks and the analytics tiles.

## 7. Process 6: Calculators and history (overview level)
**Trigger:** An engineer opens Engineering Tools and picks a calculator. **Actors:** R&D engineer; admin for the all-users history. Formulas are not described here.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Engineer | Enters inputs and presses calculate | The tool returns results; invalid input returns a 400 reason, an unexpected failure a 500 asking the user to report it | 2 |
| 2 | System | Saves the run to history automatically | Row in `rnd_calculation_history` plus a typed snapshot (best effort); a failed save is silent in the page | 3 |
| 3 | Engineer | Downloads the report (Word or PDF depending on the tool) | Report built from the posted inputs, never from a stored result | 4 |
| 4 | Engineer | History > open, rename, delete | Open reloads the inputs and recalculates; delete removes the generic row only | end |

| Situation | Message |
|---|---|
| Payload over 200 KB | 413 with the real reason |
| Reading another user's row | 403 unless owner or admin |
| Tool tab not ticked | 403 on the tool route (tab View for that tool) |

## 8. Notifications raised
Full list: [notification events](../../12-reference/notification-events.md).
| Event | Who | Channel |
|---|---|---|
| New requirement for R&D (send or re-send) | R&D head | Bell, Teams |
| BD corrected a requirement before acceptance | R&D head | Bell, Teams |
| Requirement waiting for review (reminder) | R&D head and reviewers | Bell, Teams |
| R&D accepted the requirement | BD requester and owner | Bell |
| R&D responded, closed, or asked for details | BD | Bell |
| BD replied to R&D's question | R&D | Bell, Teams |
| Requirement taken back by BD | R&D | Bell |
| Task assigned, reopened | Assignee (and department head, info) | Bell, Teams |
| Task edited, extended, updated, completed, cancelled | Giver or assignee | Bell |
| Task approval requested | Giver or head | Bell, Teams |
| Task approval approved or rejected | Assignee | Bell |
| Task due today, due tomorrow, overdue, overdue escalated | Assignee, escalation people | Bell, Teams |
| Technical Offer submitted for release | R&D head | Bell, Teams |
| Technical Offer released or returned | BD team or uploader | Bell |
| Project task assigned (supervisor view) | Role subscribers with `rnd:projects.tasks` view | Bell |

## Open points
- verify: the exact recipients of "R&D accepted" for role subscribers (event `crm:rnd_accepted`) were not re-read.
- verify: whether "Technical Offer released" also reaches CRM role subscribers beyond the direct notice.
- verify: button names for Accept, Respond and Close on the requirement page were read for Accept only (`RequirementReviewBar.tsx`); the others are named from the API.
- verify: Teams delivery for each event depends on the role's Notifications tab (owner decision 2026-11-03).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [API: rnd](../../12-reference/api/rnd.md) · [Notification events](../../12-reference/notification-events.md) · [Scheduled jobs](../../12-reference/scheduled-jobs.md)
