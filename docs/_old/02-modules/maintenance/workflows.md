---
doc_id: ERP-WF-MNT-001
title: Maintenance: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Maintenance: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  R[Request raised] --> T[Triage]
  T --> W[Work order]
  P[PM plan or counter] --> W
  W --> E[Execute: permit, spares, labour]
  E --> C[Completed]
  C --> Q[Requester confirms]
  Q --> V[Close-out approval]
  V --> X[Closed, asset operational]
```
Figure 1: Maintenance main flow. Text equivalent: a request or a preventive plan creates a work order; the technician executes it (permit, spares, labour); on completion the requester confirms; the close-out approval closes the job and the asset returns to operational.

## 2. Process: breakdown request to closed work order
**Trigger:** a machine fails or misbehaves. **Actors:** requester, planner, technician. **Result:** repaired machine, frozen cost, downtime on record.

```mermaid
flowchart LR
  D[Draft] -->|assign| A[Assigned]
  A -->|start| I[In progress]
  I -->|hold| H[On hold]
  H -->|resume| I
  I -->|complete| C[Completed]
  C -->|close-out approved| Z[Closed]
  C -->|reopen or not OK| I
  D --> X[Cancelled]
  A --> X
  H --> X
```
Figure 2: Work order statuses. Text equivalent in the table and the rules below.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Requester | Report Breakdown > Raise Request (machine, type, Machine is stopped, When did it happen, priority, description, photos) | Request MRQ-... Open; priority from Settings if blank; asset set Breakdown and its workstation set under maintenance if machine down; bell to the plant's maintenance users, title marked URGENT and MACHINE DOWN where relevant | 2 |
| 2 | Planner | Acknowledge (optional) | Request Acknowledged; requester told | 3 |
| 2 | Planner | Reject or Mark Duplicate (reason) | Requester sees the reason; asset status recomputed | End |
| 3 | Planner | Create Work Order | Job from the request (type by request type, downtime clock carried over); request Converted; assignee notified | 4 |
| 4 | Planner | Assign technician (follows the role's assign-to rule) | Draft becomes Assigned | 5 |
| 5 | Planner | Issue permit if needed (workflow 5) | Job cannot start until the permit is accepted | 6 |
| 6 | Technician | Start Job | Actual start stamped; asset Under Maintenance if machine down | 7 |
| 7 | Technician | Issue from Store, Return, + Log Time, checklist results, + Raise PR | Stock via Store ledger; costs recomputed | 8 |
| 8 | Technician | Put On Hold (reason) or Resume | Status On Hold or In Progress | |
| 9 | Technician | Mark Completed (failure category, root cause, action taken, handed back at, meter reading if the asset has a meter) | Completed; downtime end and minutes stored; requester asked to confirm; creator told; close-out submitted | 10 |
| 10 | Requester | "Yes, it's working", or "No, still a problem" with a comment | Yes: close-out is submitted. No: job back In Progress, downtime end cleared, assignee told | 11 |
| 11 | Close-out approver | Approve (Verify & Close) | Closed; verifier and time stamped; cost frozen; asset Operational and workstation Active if nothing else is open; a PM job rolls its plan forward | End |

**States and who may move them:** Draft > Assigned > In Progress <> On Hold > Completed > Closed; Cancelled from Draft, Assigned or On Hold. Technician: start, hold, resume, complete (`work_orders:edit`). Planner: assign, cancel, close, reopen (feature grants). Requester: confirm.

**Approvals:** type `maintenance.work_order`. A rejected or returned close-out reopens the job to In Progress with the reason; the assignee gets a bell and Teams. Jobs completed before the approval engine existed, or when no approver resolves, close with the Verify & Close button.

**Exceptions and controls:**
| Situation | Message (reason and fix) |
|---|---|
| Start a draft | "Can't start MWO-...: assign a technician first." |
| Wrong status | "Can't close MWO-2026-0014: it's In Progress, and this needs Completed. Mark it Completed first." |
| Missing RCA | "A breakdown work order needs failure category, root cause, action taken before it can be completed — these feed the repeat-failure reports." |
| Open checklist | "N checklist line(s) have no result yet (e.g. '...'). Mark each OK / Not OK / N/A first." |
| Meter asset | "... has a hours counter — enter the reading at completion (last: ...). It feeds the counter-based PM plans and the reading history." |
| Waiting for requester | "Can't close MWO-... yet: waiting for ... to confirm the machine is OK on request MRQ-...." |
| Not the requester | "Only the person who raised this request can confirm the repair — an admin can't confirm it on their behalf. Ask the requester to confirm it, or raise a new request if they have left." |
| Short stock | "Only 2 of 5 '...' available at .... Issue 2 now or transfer stock in first." |
| Cancel with spares out | "Can't cancel MWO-...: N spare line(s) were issued from Store and not returned. Return them first so the stock ledger stays right." |
| Hold without reason | "Say why the job is on hold (e.g. waiting for spares / service engineer)." |
| Decommissioned asset | "... is decommissioned, so requests can't be raised on it." |

## 3. Process: preventive maintenance
**Trigger:** the 06:00 IST job, a meter reading, or Generate now. **Actors:** planner, technician. **Result:** a PM job per occurrence and a rolled-forward plan.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Planner | New Plan: asset, title, job type, instructions, Every (day, week, month, year), Next Due From (fixed or floating), Next Due Date, Lead Days, default technician, Requires shutdown, checklist, spares kit; trigger calendar, meter or calendar-or-meter | Plan PM-NNNN | 2 |
| 2 | Scheduler | Daily at 06:00, each active plan on its own commit | Open job exists: nothing. Cancelled occurrence: plan moves one interval. Closed but not rolled: rolls now. Completed not closed: waits. Due minus lead still ahead: nothing. Otherwise a job (assigned to the default technician, else draft) with checklist, spares kit at the plant's default store, planned start and end = due date | 3 |
| 3 | System | A meter reading reaching next due minus lead | Raises the meter-triggered job | 3 |
| 4 | Technician | Executes (workflow 2) | | 5 |
| 5 | Approver | Closes | `last_done_date` and last job set; next due moved; overdue reminders stop | End |

**Overdue:** a PM job open after its due date reminds the assignee and the plant's planners every morning (bell and Teams), once per user, job and day. **Skip an occurrence:** cancel its job with a reason. **Stop a plan:** untick Active; delete only a mistake; a plan with an open job cannot be deleted.

**Exceptions:** an asset decommissioned or deleted is skipped by the scheduler and logged ("deactivate the plan"); a plan with no Store location at the plant gets no spares kit and says why in the description; Generate now on a plan with an open job: "... already has an open work order ..."; with a completed, unclosed job: "... is Completed but not closed yet."

## 4. Process: counters and readings
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Planner | Asset > Counters & Readings: set the asset's meter unit; add measuring points (counter or condition, unit, lower and upper limit, target) | Point listed; duplicate name refused |
| 2 | Technician or planner | Enter a reading (also from the scan page or at completion) | Stored as a measurement document with previous value and difference; a counter lower than the last needs an admin and a reason |
| 3 | System | Reading outside limits | One open abnormality request per point; the plant's maintenance users are notified (bell) |
| 4 | System | Main-meter reading | Meter-triggered PM plans are re-checked |

Messages: "Lower limit (x) must be below the upper limit (y)."; "... has no meter unit, so it has no main counter. Edit the asset and set the meter unit (e.g. hours, km), or add a measuring point and enter the reading against it."

## 5. Process: work permit (permit-to-work and lockout)
Permit types: Hot work, Work at height, Confined space entry, Electrical isolation (LOTO), General work permit.

```mermaid
flowchart LR
  I[Issued] -->|technician accepts at site| A[Active]
  A -->|isolation removed| C[Closed]
  I --> X[Cancelled]
  A --> X
```
Figure 3: Permit statuses. Text equivalent in the table.

| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Planner (issuer) | + Issue permit: type, work, hazards, isolation points, precautions, PPE, valid from and to | Needs hazards; LOTO needs isolation points; validity at most 7 days and not already past; job marked permit required; technician notified (bell and Teams) |
| 2 | Technician | Accept at site | The issuer cannot accept (two-person rule); expired or not yet valid permits are refused; the job's assignee may accept, anyone else needs Work Orders edit |
| 3 | Technician | Start Job | Allowed only with an active permit |
| 4 | Technician | Close permit (confirm isolation removed, remarks) | Required before the job can complete |
| 5 | Planner | Cancel permit (reason) | Not while the job is in progress under it: put the job on hold first |

The permit is a managed Word document (edit in Word online) with PDF as secondary; each change raises the document revision. The Settings value "Permit required by default" pre-ticks new jobs.

## 6. Process: assets, import, labels, spares and outside purchase
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Planner | Assets > Import from Excel: download template, fill, Validate, Import | Dry run lists row errors; the real run saves all rows or nothing |
| 2 | Planner | Print labels (plant sheet or selected assets) | A4 sheet 3 x 6; a plant sheet skips decommissioned assets; QR opens the scan page by asset code |
| 3 | Planner | Asset > Spares: bill of spares with critical flag | Critical items below the Store minimum show on the dashboard and trigger a reminder |
| 4 | Planner | Spares > Raise PR (one or selected) | Opens the PR form with items and suggested quantity (Store reorder quantity, else shortfall to reorder level); needs the P2P app |
| 5 | Planner | Work order > + Raise PR with purpose Spares (out of stock) or Outside repair / service | PR created and submitted through the normal approval; linked to the job; service bill value flows back as outside purchase cost |

An asset with history cannot be deleted: "set it to Decommissioned instead". Decommissioning deactivates its PM plans.

## 7. Process: reports, AMC and warranty
Reports (period default first of month to today, IST): see definitions in the table below. AMC and warranty: the 06:15 IST job reminds planners (fall back to all maintenance users of the plant if none is configured) on the configured days before and after expiry, once per user, asset and day, bell and Teams.

| Metric | Definition |
|---|---|
| Downtime | Minutes down on breakdown-type jobs, clamped to the period |
| MTTR | Full downtime of breakdowns started in the period and handed back, divided by their count |
| Available hours | Per asset: hours per day (workstation capacity, else plant working hours, else the Settings default) times working days; holidays not deducted |
| MTBF, Availability % | (Available hours minus breakdown downtime) divided by breakdowns; divided by available hours |
| PM compliance % | On time over on time plus late plus missed, for PM jobs due in the period |
| Planned share | Planned (preventive, calibration, inspection) over breakdown, corrective plus planned |
| Cost | Spares (issued minus returned at issue cost) plus labour plus external, jobs completed or closed in the period |

## 8. Notifications raised
Full list with recipients: [Notification events](../../12-reference/notification-events.md).
| Event | Who | Channel |
|---|---|---|
| Request raised, acknowledged, rejected | Plant's maintenance users; requester | Bell |
| Work order assigned | Technician | Bell and Teams |
| Work order completed, requester confirmed, confirmation rejected | Requester and creator; creator and acknowledger; assignee and creator | Bell |
| Work order reopened | Technician | Bell and Teams |
| PM overdue | Assignee and plant planners | Bell and Teams (reminder) |
| Critical spare below minimum | Plant planners | Bell and Teams (reminder) |
| AMC or warranty expiring | Plant planners | Bell and Teams (reminder) |
| Permit issued | Technician | Bell and Teams |
| Reading outside its limit | Plant's maintenance users | Bell |

## Open points
- verify: the Teams channel of "Work order assigned" and "Work order reopened" follows the role's Notifications setting; the table shows the registered default.
- verify: message texts shortened with "..." against the screen.
- verify: PM scheduler idempotency flag in the job registry (see overview).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md) · [User guide](user-guide.md)
- [Approval types](../../12-reference/approval-types.md) · [Scheduled jobs](../../12-reference/scheduled-jobs.md) · [API reference](../../12-reference/api/maintenance.md)
