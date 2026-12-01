---
doc_id: ERP-WF-ELC-001
title: Electrical: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Electrical: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  A[New RRV Electrical Job] --> B[Requirement]
  B --> C[Design: drawings, BOM, cables, panels]
  C --> D[Purchase requirement: Raise PR / Link PR]
  D --> E[Build: wiring, panel assembly]
  E --> F[Test and Quality inspection]
  F --> G[Commissioning and handover]
  G --> H[As-built records, Close Job]
  C -. merge when BOM stage done .-> P[Production BOM draft]
```
Figure 1: End-to-end flow of one job. Text equivalent: sections 2.1 to 2.10. Phases shown on the job page: Design & Engineering, Procurement, Assembly & Installation, Testing & QC, Commissioning & Handover. Stages run in parallel; only the gates force an order.

## 2. Processes

### 2.1 Create and plan a job
**Trigger:** an RRV needs an electrical scope. **Actors:** user with `electrical:jobs:create`. **Result:** a Draft job with 20 stages.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Engineer | RRV Jobs > New job. Fill Job Title (required), Priority, optionally Project / Unit, RRV / Machine (ERP), RRV Model, Vehicle / Serial No., Customer, Plant, Lead Engineer, Planned Start, Target Handover, requirement fields, Remarks | Validates machine, plant, lead engineer (active) and dates; refuses a priority the role does not offer | 2 |
| 2 | System | Fills blank customer, model and serial from the machine or the Project / Unit | Job `ELJ-YYYY-NNNN` created as Draft with 20 stages; lead engineer notified (assignment) | 3 |
| 3 | Lead engineer | Optionally assigns an owner and planned dates per stage (Stages tab) | Stage owner notified (bell and Teams) | 2.2 |

**States:** Draft > In Progress > Handed Over > Closed. On Hold and Cancelled are side states. Starting or completing the first stage moves Draft to In Progress. See sections 2.9.

**Exceptions:** "RRV / machine #n not found in ERP (it may have been deleted). Pick the machine again." / "Target handover date can't be before the planned start date." / "Lead engineer (user #n) not found or inactive. Pick someone else."

### 2.2 Work the stages
**Trigger:** engineer opens Job > Stages. **Result:** each stage Completed or Not applicable.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Stage owner | Start | Stage In Progress; job moves Draft to In Progress. 409 if the job is on hold, closed or cancelled | 2 |
| 2 | Stage owner | Complete (optional remarks) | Gate is checked. If met: Completed with who and when. If not: 409 "'<stage>' can't be completed yet." plus each open item | 3 |
| 3 | Stage owner | Not applicable with a reason (not for the four mandatory stages) | Stage done with remark "Not applicable: <reason>" | 4 |
| 4 | Stage owner | Reopen a done stage | Back to In Progress or Not started; reopening Handover sets the job back to In Progress | 1 |

**Stage gates** (the open items the user sees). Full rule list is BR-ELC-002 in [requirements](requirements.md).

| # | Stage | Phase | Gate in plain words |
|---|---|---|---|
| 1 | Electrical Requirement (mandatory) | Design | System voltage and requirement text on the job |
| 2 | Electrical System Design | Design | none (engineer's word) |
| 3 | Electrical Schematics | Design | An approved schematic or single line diagram |
| 4 | Component Selection | Design | Every BOM line Selected with make and part number |
| 5 | Electrical BOM (mandatory) | Design | At least one BOM line |
| 6 | Cable / Wiring Design | Design | At least one cable |
| 7 | Panel Design | Design | At least one panel (or N/A) |
| 8 | Component Specification | Design | Rating or specification on every line |
| 9 | Electrical Drawing / Revision | Design | Every drawing approved, no open revision |
| 10 | Purchase Requirement | Procurement | No line still To Buy |
| 11 | Electrical Assembly | Build | none |
| 12 | Wiring / Harness Installation | Build | Every cable Installed, Terminated or Tested |
| 13 | Panel Assembly | Build | Every panel Assembled, Tested or Installed |
| 14 | Electrical Testing (mandatory) | Test & QC | One factory test; every failure has a passing retest |
| 15 | Inspection & QC | Test & QC | Quality inspection Passed or Conditionally passed |
| 16 | Troubleshooting | Test & QC | No open or investigating issue |
| 17 | Commissioning | Handover | Commissioning date, one commissioning test, no open failure |
| 18 | Final Electrical Documentation | Handover | Test report, commissioning report or O&M manual uploaded; no open revision |
| 19 | RRV Electrical Handover (mandatory) | Handover | All other stages (except As-Built) done; handed-over-to name and date |
| 20 | As-Built Electrical Records | Handover | An approved drawing flagged As-built |

### 2.3 BOM line and component selection
**Trigger:** engineer adds components. **Actors:** BOM editor (`jobs.bom` create/edit), submitter, approver (`electrical:jobs:approve`).

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Editor | Job > BOM > + Add Component | Line gets the next line number. Selection status Proposed, procurement status To Buy (Required) by default | 2 |
| 2 | Editor | Enter make and part number, mark Selected | 400 "Enter both the make and the part number before marking a component as selected." if missing | 3 |
| 3 | Editor | Submit for approval | Approval request (stage "Electrical jobs approver"); approvers notified (bell and Teams); line frozen for make, part, status | 4 |
| 4 | Approver | Approve or reject in the approvals inbox or job BOM tab | Approved sets the line Approved and notifies; reject, return or cancel leaves it Selected | 5 |
| 5 | Approver with permission | Set a line Approved directly | Recorded as submit plus approve; 403 if not an approver | end |

**Approvals:** `electrical.bom_selection`; self-approval allowed by default; one permission stage. If only the submitter holds the permission, an approver can still approve directly; a non-approver gets a 422 naming the permission.

**Exceptions:** "BOM line n's component selection is waiting for approval, so its make, part number and selection status can't change. Withdraw the approval request on the line first (or wait for the decision)." / "BOM line n (...) is already <status>. Set its quantity or remarks instead of deleting a line that has been bought."

### 2.4 Purchase requirement
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Editor | Raise PR on a To Buy line | Opens the P2P New PR form prefilled with the line; the PR is processed in Procurement | 2 |
| 2 | Editor | Link PR with the PR number | PR must exist and not be rejected or cancelled; line becomes PR Raised | 3 |
| 3 | Editor | Set status Ordered, Received, Issued, or In stock | PR Raised and Ordered need a linked PR | 4 |
| 4 | Editor | Unlink PR if linked wrongly | Line returns to To Buy if it was PR-backed | end |

**Exceptions:** "No purchase requisition numbered '...' exists in Procurement. Check the PR number (e.g. P2P-ELE-2026-0001)." / "<PR> was rejected - link a live purchase requisition instead." / "BOM line n can't be marked 'PR Raised' until it is linked to a purchase requisition - use 'Link PR' (or 'Raise PR') first, or mark it 'In stock' if Store already holds it."

### 2.5 Drawing revision and approval
```mermaid
flowchart LR
  D[Draft R0] --> S[Submitted]
  S -->|approve| A[Approved - in force]
  S -->|reject| R[Rejected]
  S -->|return| D
  A -->|new revision approved| X[Superseded]
  R --> N[New revision R1]
```
Figure 2: Drawing revision states. Text equivalent in the table below.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Preparer | Job > Drawings > + Add Drawing (title required, number optional, type, As-built flag) | Drawing with revision R0 as Draft; number `<job>-E01` if left blank | 2 |
| 2 | Preparer | Attach the file | Stored in SharePoint; only a Draft can take a file | 3 |
| 3 | Preparer | Submit | 400 if no file; approval request to holders of `electrical:drawings:approve`; lead engineer and subscribed roles notified (bell and Teams) | 4 |
| 4 | Approver (not the preparer) | Approve, or Reject with a comment | Approve: revision in force, previous approved revision becomes Superseded, preparer notified. Reject: comment required | 5 |
| 5 | Preparer | New Revision (describe the change) | R1 draft; only one open revision at a time | 2 |

**Approvals:** `electrical.drawing_revision`, no self-approval, one permission stage. Approving needs the job to be draft, in progress or handed over.

**Exceptions:** "Attach the drawing file to R0 before submitting it for approval." / "You prepared this revision, so someone else has to approve it (four-eyes check). Ask another approver, or have the pending step reassigned in Organization > Approval Workflows." / "Nobody other than you holds 'Electrical > Drawings > Approve', and an admin can't approve just by being an admin. Give that permission..." / "Say why the revision is rejected so the author knows what to fix."

### 2.6 Testing and retest
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Tester | Job > Tests: record a test (phase Factory or Commissioning, type, instrument, expected and measured value, result Pass or Fail, date) | Test `T-001`... per job; a Fail notifies subscribed roles | 2 |
| 2 | Tester | On a Fail, record a retest against it | Allowed only for a failed test with no retest yet | 3 |
| 3 | System | The failure counts as open until the last retest in the chain passes | Gate of Electrical Testing / Commissioning clears | end |

**Exceptions:** "Test T-001 passed - only a failed test needs a retest." / "Test T-001 already has retest T-002. Retest that one instead if it failed too." / "Test T-001 has retest T-002 recorded against it. Delete the retest first."

### 2.7 Troubleshooting issue
Open issue (severity Minor, Major or Critical) > Start investigating > Resolve (root cause and corrective action required) > Close. A resolved or closed issue can be reopened. Assignee is notified on assignment (bell and Teams) and the reporter when it is resolved. Exceptions: "Issue ISS-001 is open. Resolve it (with its root cause and fix) before closing." / "Only the person who logged this issue (or an admin) can delete it."

### 2.8 Final QC inspection
Job > QC & Handover > **Request QC Inspection** (`handover` submit). The system creates a pending final inspection in Quality (batch number = job number), sets stage Inspection & QC to In Progress and notifies Quality users and subscribed roles. Quality passes or fails it; a failed inspection can be requested again. Exception: "Inspection <no> is already pending for this job."

### 2.9 Handover, hold, cancel, close
| Action | Who | Rule | Result |
|---|---|---|---|
| Put On Hold | `job_status` edit | Only draft or in progress; reason required | Stage work frozen; roles notified |
| Resume Job | `job_status` edit | Only on hold | Back to in progress (or draft if never started) |
| Cancel Job | `job_status` cancel | Draft, in progress or on hold; reason required | Pending drawing and component approvals withdrawn; roles notified |
| Complete handover stage | stage owner | Gate 19 | Job Handed Over; lead engineer and roles notified |
| Close Job | `job_status` edit | Only from Handed Over; all stages done or N/A | Records become final; roles notified |

### 2.10 Hand-over to Production BOM
Not an Electrical action. In Production > BOM a user with the discipline-merge feature lists electrical job BOMs and merges one into a **draft** Production BOM. Rules (`production/discipline.py`): job not cancelled; the Electrical BOM stage completed; every live line has an Item Master code; no inactive items. Messages: "The Electrical BOM stage of <job> is <status>. It must be completed (released by the Electrical head or the stage assignee) before Production can merge it." / "<job>: line n ... have no Item Master code. Pick the Store item on each line in Electrical > BOM (or ask Store to create the code), then merge again." Merging again after a revision replaces the earlier quantities. Production's Electrical Integration stage separately requires the machine's jobs to be handed over.

## 3. Notifications raised
Source: [events](../../12-reference/notification-events.md). Channels follow the Role editor Notifications tab; defaults shown.

| Event | Who | Channel |
|---|---|---|
| Job assigned (lead engineer set or changed) | Lead engineer | bell, Teams (direct type) |
| Stage assigned | New stage owner | bell, Teams |
| BOM component selection submitted | Approvers | bell, Teams (approval) |
| BOM component selection approved | Subscribed roles with Jobs > BOM view | bell |
| Drawing revision submitted | Approvers and lead engineer | bell, Teams (approval) |
| Drawing approved / rejected | Preparer and subscribed roles | bell |
| QC inspection requested | Quality users and subscribed roles | bell |
| Test failed | Roles with Testing view | bell |
| Issue logged / assigned / resolved | Roles with Troubleshooting view; assignee; reporter | bell; assignment also Teams |
| Job on hold, cancelled, handed over, closed | Subscribed roles and lead engineer | bell |

## Open points
- verify: exact label of the Request QC Inspection button and of the hand-over save button (tab labels taken from the Role editor).
- verify: that Raise PR opens the prefilled New PR form via session prefill (BomTab `raisePr`; not read).
- verify: Quality inspection message text "already pending" (code: "already <status> for this job").

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md)
