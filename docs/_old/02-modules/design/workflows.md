---
doc_id: ERP-WF-DSN-001
title: Design: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Design: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  REQ[Design request] --> DWG[Drawing: create, check, approve]
  DWG -->|customer approval needed| CUST[Customer submission]
  CUST --> REL[Released drawing]
  DWG --> REL
  REL --> BOM[BOM: lines, check, release]
  BOM --> STORE[Store, Purchase, Production]
  REL --> ECR[ECR: impact, board, decision]
  ECR --> ECN[ECN: revisions, release, acknowledge]
  ECN --> REL
```
Figure 1: Design in the core flow. Requests bring work in; released drawings and BOMs feed Store, Purchase and Production; changes loop back through ECR and ECN. Text equivalent in sections 2 to 8.

## 2. Process 1: Drawing or document, from creation to release
**Trigger:** An engineer needs a controlled document. **Actors:** author, checker, approver, owner. **Result:** a released revision that is the controlled one.

```mermaid
flowchart TD
  A[New document R0 draft] --> B[Upload files]
  B --> C[Submit with checker and approver]
  C --> D[In review]
  D -->|checker passes| E[In approval]
  D -->|checker returns with comment| A2[Draft again]
  E -->|approver returns with comment| A2
  E -->|customer approval not needed| F[Released]
  E -->|customer approval needed| G[Approved: held for customer]
  G -->|customer approves| F
  G -->|customer rejects| H[Rejected by customer]
  D -->|author recalls| A2
  E -->|author recalls| A2
  A2 --> C
  F -->|new revision released| S[Superseded]
  F -->|owner marks obsolete| O[Obsolete]
```
Figure 2: Revision states. Text equivalent in the steps and the state list.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Designer | Drawings > New document: title, type, discipline, optional links, owner, checker, approver, change summary | Document number `<TYPE>-YYYY-NNNN`; revision R0 "Draft" | 2 |
| 2 | Author, owner or admin | Uploads files by role: primary (controlled print), native (CAD), supporting | Files in SharePoint; same file name twice is refused | 3 |
| 3 | Author, owner or admin | **Submit** (names or confirms checker and approver) | Revision "In review"; four-eyes and role checks; checker told (bell, Teams); heads and team told by role | 4 |
| 4 | Named checker | Answers the review checklist (if one is active) and passes or returns | Pass: "In approval", approver told; return: back to "Draft" with comment, author told | 5 |
| 5 | Named approver | Approves or returns | Approve: "Released" and the previous released revision "Superseded"; author, checker and owner told; return: "Draft" | 6 |
| 6 | Owner | Starts the next revision from the released one with a change summary | R1 "Draft" (one open revision only) | 2 |

**States and who moves them:**
| State | Set by | Meaning |
|---|---|---|
| Draft | Create, return, recall | Editable by author, owner or admin |
| In review | Submit | With the named checker |
| In approval | Checker passes | With the named approver |
| Approved | Approver, when customer approval is required | Held; waiting for a customer submission answer |
| Released | Approver, or head or named approver after the customer answer | The controlled revision |
| Superseded | A newer release | Kept, labelled not for use |
| Customer rejected | Head records "Rejected" | Frozen record; the fix goes out as the next revision |
| Document Obsolete | Owner or admin, with a reason | Frozen; admin can reactivate |

**Approvals:** `design.document_revision` in the central engine (stages Check, then Approval; see the overview, section 5). Checklist answers are saved on the check and cannot be skipped from the approval inbox: a checklist makes the check pass only from the Design check panel.

**Exceptions and controls:**
| Situation | Message (shortened) | Recovery |
|---|---|---|
| Submit without checker or approver | "Name a checker and an approver before submitting ... they're the two people who sign it off." | Pick both |
| Author named as checker or approver | "... wrote this revision, so they can't also be its checker - pick another engineer." | Pick someone else |
| Same person as checker and approver | "The checker and the approver must be two different people ..." | Pick a different approver |
| Signatory not on the right team role | "... is not on the Design team / a reviewer - the checker must be a reviewer or the Design head ..." | Pick another, or change the role in Design > Settings |
| Signatory without the Design app | "... doesn't have access to the Design module ..." | Pick another, or ask an admin to assign the app |
| Checker is not the named one | "... is with (name) for checking - only they can pass or return it. If they are away, an admin can reassign the approval in My Approvals." | Reassign in My Approvals |
| Return without comment | "Say what needs fixing when returning ... - the author sees your comment." | Write the comment |
| Edit after submit | "... is in review, so it can't be changed. Recall it to draft first if you need to change something." | Recall |
| Released file change | "Start a new revision to make changes - released files are the controlled record and can't be altered." | New revision |
| Open the file of an unreleased revision as a viewer | 403 "... isn't released, so its files are only open to the Design team. Use the released revision instead." | Use the released revision |
| No file storage | 503 "File storage isn't set up on this server (SharePoint site ID missing) ..." | Ask IT |
| Linked ECN no longer open | 409 "... is linked to ECN-..., which is no longer approved and open. Unlink it ..." | Unlink or pick the right ECN |

## 3. Process 2: Customer approval and held revisions
**Trigger:** A document flagged "Customer approval required" is approved internally. **Actors:** Design team, Design head. **Result:** the customer's approved revision is released, or rejected and revised.

```mermaid
flowchart TD
  A[Revision Approved: held] --> B[Team prepares submission TRN: Draft]
  B -->|head sends| C[Sent: with customer]
  C -->|head records response per drawing| D{Verdict}
  D -->|Approved| E[Head or approver releases revision]
  D -->|Approved with comments| F[Release allowed, comment becomes action]
  D -->|Rejected| G[Revision: Rejected by customer]
  F --> E
  G --> H[Next revision]
  C -->|all lines answered| I[Submission Closed]
  B -->|cancel| X[Cancelled]
```
Figure 3: Customer approval. Text equivalent in the table.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | System | Revision stops at "Approved" | Author, owner and heads told "Ready for customer approval" | 2 |
| 2 | Design team | Reviews & Approvals > New submission: customer, contact, cover note, drawing revisions | Submission `TRN-YYYY-NNNN` "Draft"; only approved revisions waiting on the customer, one open submission per revision | 3 |
| 3 | Design head | **Send** with the sent date | Submission "Sent"; response due date from Settings (default 14 days) | 4 |
| 4 | Design head | Records the response per drawing (date, verdict, comments), optionally attaches the customer's letter | Approved or with comments: owner, named approver and heads told; comments become actions for the owner; Rejected: revision "Rejected by customer", author and owner told | 5 |
| 5 | Design head or named approver | Releases the held revision | Revision "Released" (needs the recorded approval); previous revision superseded | 6 |
| 6 | Assignee or head | Closes each customer comment action with a resolution | Action "Done" | end |

When every line has an answer the submission becomes "Closed". The first customer approval of the drawings of a sales order can bring that order's drawing-approval billing milestone due (verify).

**Exceptions:**
| Situation | Message (shortened) |
|---|---|
| Add a revision not approved internally | "... is ... - only revisions approved internally and waiting on the customer can be submitted." |
| Revision already on an open submission | "... is already on submission TRN-..., which is still open. Finish or cancel that one first." |
| Send an empty submission | "... has no drawings. Add the approved drawing revisions before sending it." |
| Response date in the future or before the sent date | "The response date can't be in the future." / "... is before the date it was sent (...)" |
| Verdict without comment | "Write down the customer's comments for ... - the designer needs them for the next revision." |
| Not the head | "Only the Design head records the customer's response ... being an admin is not enough." |
| Cancel after a partial answer | "The customer has already answered part of ..., so it can't be cancelled - record the remaining responses instead." |
| Release without a recorded approval | 409 "... needs the customer's approval before release, and no customer submission has recorded it yet ..." |

## 4. Process 3: BOM, from draft to release
**Trigger:** A product needs an engineering BOM. **Actors:** designer, checker, approver, Store. **Result:** a released BOM revision for Store, Purchase and Production.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Designer | BOMs > New BOM: product (active Item Master item), title, optional drawing, project, owner, checker, approver, lines (item, quantity, unit, drawing, make or buy, remarks); lines can be loaded from an Excel template | BOM `BOM-YYYY-NNNN`, revision R0 "Draft" | 2 |
| 2 | Designer | A line for a part that has no code: describes the new item | Store is told (first time per item name); the line is a new-item request | 3 |
| 3 | Store | Creates the Item Master code | The designer links the line to it | 4 |
| 4 | Designer | **Submit** | Same engine flow as drawings: In review, In approval | 5 |
| 5 | Checker, approver | Check with BOM checklist; release | Release is refused with the blocking lines if any line fails (see below); on release the previous revision is superseded, each line stores the drawing revision in force, Store, Purchase and Production users are told | 6 |
| 6 | Anyone with explosion access | Opens Explosion, exports CSV | Multi-level sheet through sub-assembly BOMs, with a loop guard | end |

A change after release is a new BOM revision that starts as a copy of the released lines, with a change summary (and an ECN when a change is under control).

**Release blockers (message shortened):**
| Blocker | Message |
|---|---|
| Line without item code | "Line n (name) has no item code yet - Store must create it and the line must be linked to it." |
| Item not active | "Line n: CODE is inactive in Item Master - pick an active item or ask Store to reactivate it." |
| Drawing deleted, obsolete or not released | "Line n: drawing ... is obsolete - link its replacement." and similar |
| Import problems | "Missing the item_code column ... download the template and keep its header row." / "The file has n lines - one BOM level holds at most 1000; split it into sub-assembly BOMs." |
| BOM contains itself | "... an assembly can't contain itself - pick the component item, not the product." |

## 5. Process 4: Engineering change (ECR then ECN)
**Trigger:** Anyone sees that a released drawing or BOM must change. **Actors:** requester, Design team, change board, Design head, departments. **Result:** new released revisions under a released ECN, acknowledged by the departments.

```mermaid
flowchart TD
  A[ECR open] --> B[Impact check by Design team]
  B --> C[Impact checked: board votes]
  C -->|every member voted, head decides| D{Decision}
  D -->|Approved| E[ECN created: Open]
  D -->|Rejected| X[Rejected]
  D -->|Deferred| F[Deferred]
  F -->|head reopens| C
  A -->|raiser withdraws| W[Withdrawn]
  E --> G[Revisions raised under the ECN and released]
  G --> H[ECN released: Released]
  H -->|all departments acknowledge| I[Closed]
```
Figure 4: ECR and ECN. Text equivalent in the table.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Anyone with the Design app (including Production, Quality, Purchase viewers) | Changes > Raise ECR: title, source (NCR, CAPA, customer, production, purchase, quality, service, design, other), urgency, reason, proposed change, affected released drawings and BOMs | `ECR-YYYY-NNNN` "Open"; Design heads and team told | 2 |
| 2 | Design team | Records the impact: summary, stock, open orders, cost, delivery days (the where-used list helps) and the board | ECR "Impact checked"; board members asked to vote (bell, Teams) | 3 |
| 3 | Board member | Votes Approve, Reject or Defer; comment needed unless Approve; can change the vote | Heads told when every member has voted (bell, Teams) | 4 |
| 4 | Design head | Decides Approved, Rejected or Deferred (comment needed unless Approved) | Raiser told; others by role | 5 |
| 5 | Design head | **Create ECN** from the approved ECR: target date, effectivity, stock and WIP disposition | ECN `ECN-YYYY-NNNN` starts "Approved" (shown as Open) with the affected items; owners told to start revisions | 6 |
| 6 | Owners | Raise the next revision of each affected drawing or BOM under the ECN and release it | The ECN timeline shows each release | 7 |
| 7 | Raiser, approver or admin | Releases the ECN | Allowed only when every affected item has a released revision under it; status "Released"; each department gets an acknowledgement row; production update and flags raised | 8 |
| 8 | Named acknowledger or department user | Acknowledges for the department | When all have acknowledged: ECN "Closed", raiser told | end |

An ECN may also be raised without an ECR: draft, submitted to the named approver (central engine), approved or rejected. The raiser cannot approve it. A cancel is possible from draft, submitted, or approved while nothing under it is released or in flight.

**Exceptions:**
| Situation | Message (shortened) |
|---|---|
| ECR item not released | "... has no released revision - an unreleased drawing is simply changed in draft; no ECR is needed." |
| ECR without items | "List at least one released drawing or BOM this change affects." |
| Vote when not on the board | "You're not on the change board for ECR-..., so you can't vote on it." |
| Vote without comment on Reject or Defer | "Say why you vote to reject - the board and the raiser see it." |
| Decide too early | "... needs its impact checked before the board can decide." / "Waiting for the change board: names haven't voted ..." |
| Not the head | "Only the Design head (chair of the change board) decides an ECR - being an admin is not enough ..." |
| ECN already exists | "ECR-... already has ECN-... (status) - work under that ECN. To replace it, cancel ... first ..." |
| Effectivity incomplete | "ECN-...: give the date the change takes effect, or pick another effectivity." (also serial, project) |
| Release with pending items | "ECN-... can't be marked implemented yet - these documents don't have a released revision under it: ..." |
| Cancel with a released revision | "... can't be cancelled - DWG-... R1 is already released under it. Finish the remaining revisions and mark the ECN implemented, or raise a new ECR to reverse the change." |
| Acknowledge without right | "You can't acknowledge ECN-... for (department) - that's for the people named in Design > Settings ... being an admin is not enough." |

## 6. Process 5: Design request
**Trigger:** Work is brought to Design: BD (inquiry or tender), a project WBS, R&D, a confirmed sales order, or internal. **Actors:** requester, Design head, lead designer. **Result:** deliverables released, request completed.

```mermaid
flowchart LR
  O[Open] -->|head accepts with lead designer| A[Accepted]
  A -->|start| P[In progress]
  P -->|hold with reason| H[On hold]
  H -->|resume| P
  P -->|complete| C[Completed]
  A -->|complete| C
  O -->|cancel with reason| X[Cancelled]
  C -->|reopen with reason| P
```
Figure 5: Design request status.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Anyone with the Design app | Requests > raise a request: title, source, CRM reference, customer, project, WBS, requirement text, priority, due date, optional lead designer | `DRQ-YYYY-NNNN` "Open"; heads told | 2 |
| 2 | Design head | Accepts with a lead designer | "Accepted"; requester and lead designer told | 3 |
| 3 | Lead designer or head | Starts; marks "waiting on the requester" with a note when input is missing | "In progress"; the clock shows who it waits on | 4 |
| 4 | Requester or head | Revises the requirement | New requirement revision; lead designer sees "changed since your review" until they confirm | 3 |
| 5 | Assignee of the PM task or head | Links drawings or BOMs as deliverables of the task | The task shows each deliverable's release state and when all are released it is ready to close | 6 |
| 6 | Head or lead designer | Completes | "Completed"; requester told | end |

| Situation | Message (shortened) |
|---|---|
| Accept without a lead designer | "Assign a lead designer to DRQ-... before accepting it." |
| Hold, cancel or reopen without a reason | "Give a reason to hold DRQ-...." |
| Action not allowed in this state | "... is ... - you can't 'x' it now (only the Design head moves requests, the lead designer may complete one)." |
| WBS without project, or of another project | "A WBS was picked without its project ..." / "That WBS belongs to a different project ..." |
| Not the assignee linking a deliverable | "Only the task's assignee or the Design head can link its deliverable." |

## 7. Process 6: Library, team and settings
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Design head, or someone with Settings Edit, or admin | Settings: sets team roles, change board, ECN acknowledgers, default approver, response days, overdue days | Saved with an audit event; the team needs at least one head; removing yourself as head without other rights is refused |
| 2 | Design head | Library: adds standards (body: RDSO, IS, EN, ISO, IEC, UIC, DIN, ASME, customer, internal, other), uploads the standard's file, publishes templates (title block, drawing sheet, BOM sheet, specification, transmittal, ECN notice, other), creates review checklists | A standard cited by drawings can only be set "not current"; one active checklist per document type and discipline |
| 3 | Design team | Adds standard parts (an Item Master part, optionally its drawing and standard) and approved makes (approved, provisional, withdrawn) per item | Duplicate part or make is refused with a pointer to the existing entry |

## 8. Process 7: Waiting on me, reports and reminders
My Work lists everything waiting on the user: revisions to check, approve or release, returned drafts, BOM check and approve, ECN approve, implement and acknowledge, ECR vote and decide, customer comments. Reports give the register summary, Master Document List (CSV), revision history, change register (ECR to ECN time), customer approvals, first-time-right, milestone status and workload. The job `design_reminders` raises: review overdue (after the Settings days), customer response overdue (weekly), request overdue (daily), ECN acknowledgement pending (after 3 days).

## 9. Notifications raised
Full list: [notification events](../../12-reference/notification-events.md).
| Event | Who | Channel |
|---|---|---|
| Drawing or BOM submitted for check | Named checker; role subscribers | Bell, Teams |
| Checker passed: approval needed | Named approver | Bell, Teams |
| Revision returned or recalled | Author, checker | Bell |
| Revision released | Author, checker, owner, role subscribers | Bell |
| Ready for customer approval | Author, owner, heads, team | Bell |
| Customer approved or rejected, response recorded, comment action added | Approver, owner, heads, assignee | Bell (Teams for assigned actions) |
| BOM released | Store, Purchase, Production users | Bell |
| New item code needed for a BOM | Store | Bell |
| ECR raised | Design heads, team | Bell |
| Change board vote needed; board has voted | Board; heads | Bell, Teams |
| ECR decided | Raiser | Bell |
| ECN approved or opened from an ECR | Owners of affected items | Bell |
| ECN released: acknowledge | Named acknowledgers or department users | Bell, Teams |
| ECN closed | Raiser | Bell |
| Design request new, accepted, assigned, waiting, overdue | Heads, requester, lead designer | Bell (Teams for assigned, waiting, overdue) |
| Review, customer response, request and acknowledgement reminders | Waiting person | Bell, Teams |

## Open points
- verify: the drawing and BOM check and approval in this document describe the approval engine path. When the workflow is off, the engine approves at once and the revision releases on submit (see the overview, Open points).
- verify: the legacy route path (`review`, `approve` without an engine request) is kept for revisions submitted before the cut-over; confirm none remain.
- verify: button names on the Drawings, BOMs and Changes pages (Submit, Send, Create ECN, Release) were taken from API and message text, not from `documents/[id]/page.tsx`.
- verify: exact recipients and channels of role-based events from `core/events/design.py`.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [API: design](../../12-reference/api/design.md) · [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md) · [Scheduled jobs](../../12-reference/scheduled-jobs.md)
