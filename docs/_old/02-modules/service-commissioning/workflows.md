---
doc_id: ERP-WF-SVC-001
title: Service and Commissioning: business processes and workflows
category: Workflow
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Service and Commissioning: business processes and workflows

Replaces the workflow page of 2026-08-29 (same file name).

## 1. Process map
```mermaid
flowchart LR
  A[Add New Project: project + machine] --> B[Stage moves to Dispatched]
  B --> C[Commissioning and Handover stages]
  C --> D[Delivered: machine with customer]
  D --> E[Service request raised]
  E --> F[Visits and spares]
  F --> G[Review and Close]
  G --> H[Reopen if needed]
```
Figure 1: Machine from creation to service. The machine follows its project's stage. Service work starts at Dispatched. Text equivalent in sections 2 to 8.

## 2. Process: register a machine (Add New Project)
**Trigger:** a new order becomes a project. **Actors:** management user (Partner, Director, or holder of All Projects > Create). **Result:** one project (Planning) and one machine, linked.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Manager | All Projects > + Create Project | Opens "Add New Project" with tabs Machine Identity, Client & Site, Technical Specs, Timeline & Warranty, Documents | 2 |
| 2 | Manager | Types the project name and the PEW serial (for example PEW-90); fills client company and PO number | Normalises the serial; checks it against projects, builds and machines | 3 |
| 3 | Manager | Presses "Create project" | Creates project and machine in one transaction; the machine copies the project stage (Planned); audit lines; role event "machine registered" | 4 |
| 4 | System | Machine approval, only if the setting is on | Machine stays pending until approved; SRs are refused meanwhile | 5 |
| 5 | Manager | Optionally uploads files | If upload fails the project still exists and Overview says so | End |

**States of a machine record:** approval pending, approved or rejected; lifecycle stage (same keys as the project); operational status (Active, Under Service, Standby, Inactive, Decommissioned, Cancel).

**Exceptions and controls:**
| Situation | Message the user sees (shortened) | Recovery |
|---|---|---|
| No serial | "Serial number is required - enter it on the Machine Identity tab (the next free number is PEW-n)." | Type the serial |
| Not a PEW number | "Serial number 'x' is not a PEW number - use PEW-<number> ... or PEW-40-A / PEW-40-1 for a repeat of PEW-40." | Fix the serial |
| Number already used | "PEW-n is already used by ... - type another serial number ..." (409) | Use the suggested number or a suffix |
| Client missing | "Client company is required - enter it on the Client & Site tab." | Fill client |
| PO missing | "Customer PO number is required - enter it on the Timeline & Warranty tab (PO number)." | Fill PO |
| Warranty dates wrong | "Warranty end date ... is before the warranty start date ..." | Correct dates |

## 3. Process: lifecycle stage and the machine
**Trigger:** work progresses. **Actors:** project manager or management; Partner or admin to go back.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | PM | Moves the project stage forward (any number of steps) | Copies the stage to every linked machine; audit | 2 |
| 2 | System | All live units dispatched or delivered (old sales-order projects) | Moves the project to Dispatched by itself, never backwards | 3 |
| 3 | Admin or Partner | Moves back | Needs a reason (422 without); otherwise 403 "Only an admin or a Partner can move ... back" | 4 |
| 4 | Management | Marks Cancelled | Needs a reason and management role | End |
| 5 | Owner of a past machine | Sets the stage of a machine that has no project (All Projects > Edit) | Same back and cancel rules; a machine with a project answers 409 "follows its project's stage" | End |

Stage list: Planned, Design, Manufacturing, Assembly, Testing, Ready for Dispatch, Dispatched, Commissioning, Handover, Delivered, Closed, Cancelled. Serviceable: Dispatched, Commissioning, Handover, Delivered, Closed.

## 4. Process: service request
**Trigger:** the customer reports a problem. **Actors:** service coordinator, engineer, approver, Store.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Coordinator | Service Requests > create; picks machine, title, service type, priority, reporter contact | Checks machine approved and serviceable; warranty check; number `SR-YYYY-YY-NNNN`; SLA clock; creator becomes engineer; emails to client and team in background | 2 |
| 2 | Coordinator | Optionally assigns another engineer | Engineer must be active and have Service access; engineer gets a direct bell message | 3 |
| 3 | Engineer | Moves status (acknowledged, assigned, scheduled, in progress, pending parts, on hold, work completed) | First move out of open stops the response clock; work completed starts nothing new and stops the resolution clock | 4 |
| 4 | Engineer | Logs visits (workflow 5) and spares (workflow 6) | Costs and hours roll into the SR | 5 |
| 5 | Engineer | Fills Diagnostics & RCA (failure mode, root cause, Corrective Action, preventive actions) and the actual attended and completed dates | Saved with audit | 6 |
| 6a | Engineer | Closes the SR (approval off) | Needs both actual dates; stamps closed time; bell `sr_closed`; client "closed" email once | End |
| 6b | Engineer | Sets Review (approval on) | Approvers named in Organization > Approval Workflows > Service request closure are asked (bell and Teams) | 7 |
| 7 | Approver | Approves or sends back | Approve closes the SR; sending back needs a note of what is still to do. Approval needs Corrective Action | End or 3 |
| 8 | Engineer | Reopens a closed or cancelled SR | Needs a reason; clears closed time; clocks run again | 3 |

**States:** open, acknowledged, assigned, scheduled, in_progress, pending_parts, on_hold, work_completed, review, closed, cancelled. Status may move between most states; a new SR can start only as open, acknowledged, assigned, scheduled, in progress, pending parts or on hold (Work Completed, Review, Closed and Cancelled are reached through the status steps); closed or cancelled SRs freeze their technical fields (billing fields stay editable).

**Approvals:** document type `erp.sr_closure`, default one Partner stage. Reject = back to the engineer with the note.

**Exceptions and controls:**
| Situation | Message (shortened) | Recovery |
|---|---|---|
| Machine not approved | "Machine ... is not approved yet, so service requests can't be raised on it." plus the approver or rejection reason | Approve or correct the machine |
| Machine not dispatched | "Machine ... is at stage ... - it can be serviced once it is Dispatched. Project Management moves the stage." | PM moves stage |
| Close with approval on | "Closing a service request needs approval, and an admin cannot close it around the approvers. Set the status to 'Review' instead ..." | Set Review |
| Dates missing | "Fill Actual Attended and Actual Completed dates before closing ... use 'Edit execution dates' in the Execution card" | Fill dates |
| Cancel or reopen without reason | "Enter a reason to cancel/reopen ... it is kept in the audit trail." | Use the status steps, which ask |
| Edit closed SR | "... is closed, so ... can't be changed. Reopen it first ..." | Reopen |
| Costs typed after visits exist | "... come from the visit log once an SR has visits, so they can't be typed." | Edit the visit |
| Delete SR with a material on a PR | "... can't be deleted: '...' is on purchase requisition ..." | Cancel the PR first |
| Machine in recycle bin | "Machine ... is in the Recycle Bin - restore the machine first (that also restores its SRs)." | Restore machine |

## 5. Process: visit and service report
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Engineer | Visits tab > add visit: date, travel start, arrival, departure, hours, km, costs, work done, customer name | Validates (see rules BR-SVC-008); rolls totals into the SR; earliest arrival can set first response | 2 |
| 2 | Engineer | Prints the field service report | Managed Word document `erp_service_visit_report` (open in Word) and a PDF | 3 |
| 3 | Engineer | Attaches the signed copy on the Attachments tab and links it to the visit | A visit with a signed report can be removed only with Service Requests > Edit | End |

Exceptions: "Only the visiting engineer can log their own visit ...", "Visit date can't be in the future", "Departure must be after arrival at site", "Describe the work done on this visit - it goes on the customer's service report", "Enter the name of the customer's representative who signed the service report".

## 6. Process: spares (Material Request, issue, return, Raise PR)
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Engineer | Materials tab > Material Request: items from the Item Master with quantities, required-by date, priority, remarks. Live free stock is shown | Merges repeated items; checks free stock (on hand minus reserved, all stores) | 2 |
| 2 | System | Splits each item | Stock part: a spare line on the SR (pending). Shortfall: one approved requisition, project line, requirement type Service, buyer from the item category; Purchase is told | 3 |
| 3 | Store user | Issue from Store: store, quantity, challan number, vehicle, site | Posts a Store material issue of type Service against the SR; line status issued; weighted unit cost kept | 4 |
| 4 | Engineer | Marks parts received at site | Updates received quantity; does not change the PR (Procurement's goods receipt owns it) | 5 |
| 5 | Store user | Return unused spares | Takes the quantity back into the issuing store | End |

Exceptions: "Not enough in store (...). Buying the shortfall needs the Service Requests > Purchase Requisition permission ...", "'x' is a free-text line with no Item Master item, so Store can't issue it", "Enter the delivery challan no.", "Quantity can't be less than the n already issued from Store".

## 7. Process: import
See [Inputs and outputs](io.md) section 1.2. Steps: download template, fill, Import, read the result (created, existing, errors), fix error rows and import again. The importer gets one bell message with the counts (`direct:erp_import_result`).

## 8. Process: delivery letters and documents
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Service user | Machine page > letters: create a Delivery Cover Letter, Delivery Confirmation, Guarantee Certificate or general letter | Number `<serial>/LTR/NNN`; default signatory is a Partner |
| 2 | Service user | Open in Word, edit, save | The Word file is the document of record; a content edit raises the revision and flags an older Word draft as out of date |
| 3 | Service user | Download | Word first, PDF secondary; delivery letters print Original for recipient and Duplicate for supplier |

## 9. Notifications raised
Names from [notification events](../../12-reference/notification-events.md), group erp.

| Event | Who | Channel |
|---|---|---|
| New service request raised (`sr_raised`) | Role subscribers | bell |
| Service request assigned (`sr_assigned`) | The engineer | bell |
| Closure waiting for approval (`sr_closure_pending`) | Approvers | bell, Teams |
| Service request closed (`sr_closed`) | Role subscribers | bell |
| SLA at risk or breached (`sr_sla_alert`, `direct:erp_sla_*`) | Owner and service heads | bell, Teams |
| PR raised from SR (`sr_pr_raised`) | Purchase | bell |
| Spare issued (`sr_spare_issued`) | Role subscribers | bell |
| Machine approved or rejected | Person who registered it | bell |
| Import finished (`direct:erp_import_result`) | Importer | bell |
| Contract events (expiring, billing failed, submitted) | Contract roles | off while contracts are off |

Emails: client "created" and "closed" mails to the Reported-by address, team mail, purchase mail. Delivered through Microsoft Graph.

## Open points
- verify: the order and names of the SR page tabs.
- verify: when the machine approval request is decided, who is told besides the registrar.
- verify: whether Corrective Action is required on the direct close path.
- verify: whether the Word service report is used by users or only the PDF button (route is named `report.pdf`).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Projects workflows](../projects/workflows.md) · [Approval types](../../12-reference/approval-types.md)
