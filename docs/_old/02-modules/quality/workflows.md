---
doc_id: ERP-WF-QUA-001
title: Quality (incoming inspection): business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Quality (incoming inspection): business processes and workflows

Only the live slice is described (see the [overview](overview.md#1-purpose-and-place-in-the-core-flow)). Section 7 states what is not live.

## 1. Process map
```mermaid
flowchart LR
  G[GRN or Before PO line, item flagged Quality check on receipt] --> L[Lot created, stock in Quality]
  L --> A[Assign or pick up]
  A --> S[Start inspection]
  S --> R[Record results]
  R --> SB[Submit results for decision]
  SB --> D{Usage decision}
  D -->|Accept| F[Free stock]
  D -->|Accept with deviation| F
  D -->|Reject| B[Blocked stock]
  D -->|Partial| F
  D -->|Partial| B
  F --> C[Close lot]
  B --> C
```
Figure 1: Incoming inspection lot. Text equivalent in section 2.

Lot states: Created > In inspection > Results recorded > Decision made > Closed; Cancelled (manual lot with no stock, only from Created or In inspection).

| State | Who moves it | What it blocks |
|---|---|---|
| Created | System on receipt, or a user with Inspection Lots > Create for a manual lot | Start needs a checklist |
| In inspection | Inspector (Inspection Lots > Edit, Inspection results, or My Inspections > Edit for own or unassigned lots) | Recording results |
| Results recorded | Inspector submits | Usage decision |
| Decision made | User with Usage decision > Approve | No more edits |
| Closed | Same user group with edit rights | |

## 2. Process Q1: Lot arrives from a receipt
**Trigger:** a GRN or Before-PO line of an item with Quality check on receipt. **Actors:** store keeper (books the receipt), system. **Result:** lot in Created state, stock in Quality.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Store keeper | Books the GRN or Before-PO receipt | Quantity posted to Quality stock; lot `IL-YYYY-NNNN` created with item, quantity, vendor, batch, source reference | 2 |
| 2 | System | Attaches the item's approved incoming plan or the default F/STR/01 checklist | Sample size worked out per characteristic; with first-article control On, the first lot of a new item, vendor or drawing revision becomes a first-article lot | 3 |
| 3 | System | Notifies | The assigned inspector, or every user who can edit lots, gets a bell message "Inspection Lot Waiting". If no checklist could be attached, Quality engineers get "Inspection Plan Needed" (bell and Teams) | Q2 |
Exceptions: if the item has an unapproved or no plan the standard checklist is used for incoming lots; for other types: "Lot <no> has no approved checklist ... ask a Quality head to set one up, then press Attach checklist on the lot and start again." Store sees the lot status read-only on the GRN line.

Manual lot: Incoming Inspection > New lot for stock re-inspection, sales return, in-process, job work, final or customer / third-party types. "Incoming lots are created automatically by the GRN for items flagged 'inspection on receipt' - record the GRN in Store instead." (422). Option take from Free stock moves Free stock to Quality for the lot and needs a store.

## 3. Process Q2: Inspect
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Inspector | Open My Inspections; pick a lot assigned to you, or an unassigned one | Lot page opens | 2 |
| 2 | Quality user | Assign inspector (optional, within the role's assign-to rule) | Inspector set; notified | 2 |
| 3 | Inspector | Press Start inspection (or just record results, which starts it); set the Sampling state if needed | Status In inspection; the starter becomes inspector if none | 4 |
| 4 | Inspector | Enter results for each characteristic: measured values (not more than the sample size) or the number of defective units, a defect code for any failure, remarks | Each characteristic marked pass or fail against its accept number | 5 |
| 5 | Inspector | Mark the test certificate / MTC received with its number, if the item needs one; add photos | Certificate flag stored | 6 |
| 6 | Inspector | Press Submit results for decision | Status Results recorded | Q3 |
Exceptions (real messages): "<name> is measured - enter at least one measured value."; "<name>: <n> values entered but the sample is only <m>."; "<name> is a pass/fail check - enter the number of defective units found (0 if none)."; "<name> failed (<n> nonconforming, accept number <k>) - pick the defect code."; "Record a result for every characteristic first - missing: <list>."

## 4. Process Q3: Usage decision
**Actors:** user with Inspection Lots > Usage decision > Approve. **Result:** stock released or blocked; GRN line updated.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Decider | Press Record decision; choose Accept, Accept with deviation, Reject (full) or Reject (partial); for partial enter accepted and rejected quantity; enter deviation reference and remarks where needed | Checks the rules below | 2 |
| 2 | System | Moves stock | Accepted quantity Quality to Free; rejected quantity Quality to Blocked; accepted and rejected written to the GRN line | 3 |
| 3 | System | Raises NCR only if the NCR setting is On | Off by default: no NCR, rejected quantity sits in Blocked stock | 4 |
| 4 | System | Updates vendor performance and first-article status where those are on | Lot status Decision made | Q4 |
Decision rules: a lot with failures cannot be plainly accepted ("Choose Accept with deviation or Reject."); Accept with deviation needs something to have failed; deviation or partial acceptance of a failed lot needs the deviation reference and a decider who did not record the results; a failed critical characteristic cannot be accepted at all ("a lot can never be accepted with a failed critical characteristic - reject it"); an item that needs a test certificate cannot be accepted until it is marked received; accepted quantity of an item from a Blocked vendor is refused; with first-article control On, acceptance waits for the first article.

## 5. Process Q4: Close, cancel, documents
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Press Close lot after the decision | Status Closed, who and when kept | End |
| 2 | User | Cancel lot (manual lot without stock only) with a reason | Status Cancelled | End |
| 3 | User | Documents: Inspection report, Test certificate (for accepted quantity); Excel inspection report | Generated on the company letterhead | End |
Exceptions: "Only a manual lot with no stock behind it can be cancelled. A lot holding Quality stock must get a decision (reject it if the material shouldn't be used)." "Give a reason for cancelling the lot."

## 6. Process Q5: Dashboard, reports, masters, settings
Dashboard cards open the lot list already filtered (waiting, in inspection, overdue, decided this month, rejected this month). Quality Reports: Defect Pareto. Masters: add and edit inspection characteristics, defect codes and disposition codes; the six F/STR/01 characteristics are protected. Settings gear: values for rules, numbering, thresholds, KPI targets and sampling; vendor rating weights must add up to 100% ("Vendor rating weights must add up to 100% - they add up to <n>%.").

## 7. What is not live
NCR (raise, disposition proposal and approval, action, verification, closure with cost of non-quality), Inspection Plans, Gauges and calibration, In-process inspection, First Article inspection screens, Inspection Calls (customer and third-party calls, certificates), RRV Final Inspections, CAPA (8D), Customer Complaints, Supplier Quality (scorecards, approved vendor list, audits), Standards and Documents are hidden in the screens by `qualityLive.ts`. Their code, tables and routes remain. They are not part of the daily process and must not be taught to users. Two effects reach the live slice: (1) a lot decision can raise an NCR only if the NCR setting is switched On, which is not the default; (2) a Blocked vendor, if one exists, blocks lot acceptance for that item. NCR states in code, for the record: Open, Disposition decided, Action done, Verified, Closed, Cancelled. Inspection call states in code: Requested, Scheduled, Accepted, Partially accepted, Rejected, Cancelled.

## 8. Notifications raised
| Event | Who | Channel |
|---|---|---|
| New lot waiting | Assigned inspector, or users who can edit lots | Bell |
| Plan needed (no checklist) | Quality engineers | Bell and Teams |
| Lot waiting longer than the alert days | Quality engineers | Teams and bell (job `quality_reminders`, daily 09:45) |
| Lot decided with rejection | Role subscribers (Quality role events) | Bell |
| Material into Blocked stock | Store role subscribers | Bell |

## Open points
- verify: exact recipient lists for role events `lot_waiting_results` and the decision events (see [notification events](../../12-reference/notification-events.md)).
- verify: whether first-article control and NCR auto-raise are switched On in production.
- verify: the first-article and supplier hooks run on lots even though their screens are hidden.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Store workflows](../store/workflows.md) · [API reference](../../12-reference/api/quality.md)
