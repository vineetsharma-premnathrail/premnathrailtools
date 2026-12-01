---
doc_id: ERP-WF-PRD-001
title: Production: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Production: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  D[Design BOM released] --> B[Production BOM and routing]
  B --> M[MRP run]
  M --> W[Work order]
  W --> S[Shop floor and quality gates]
  S --> O[Receive output]
  O --> Q[Quality final lot or Free stock]
  W --> R[RRV build stages]
  R --> H[Handover and machine live]
```
Figure 1: Production in the core flow. Text equivalent: a released Design BOM becomes a Production BOM; MRP or a planner raises work orders; the shop floor runs them through quality gates; output goes to Store (via a final lot where needed); an RRV build ties the orders of one vehicle to tests, rework and handover.

## 2. Process: BOM and routing lifecycle
**Trigger:** a new product, a Design release, or an engineering change. **Actors:** planner, BOM approver, Design. **Result:** one active BOM version per product.

```mermaid
flowchart LR
  A[Draft] -->|Activate: submit or approve| B{Valid from in future?}
  B -->|No| C[Active, old version obsolete]
  B -->|Yes| D[Scheduled]
  D -->|valid from reached| C
  C -->|Obsolete| E[Obsolete]
```
Figure 2: BOM statuses. Text equivalent in the table below.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Planner | New BOM, or Transfer from Design (needs the Design BOM link grant) | Draft with next version number; from Design: components of the released revision, routing copied from the active version | 2 |
| 2 | Planner | Edit components, routing, valid from/to, change number; optionally merge an Electrical or Hydraulic list | Draft only; merged lines tagged with their source | 3 |
| 3 | Planner / approver | Activate | Approver: activated at once. Others: approval request created, BOM stays Draft | 4 |
| 4 | BOM approver | Approves in the Approval inbox or on the BOM | Active, or Scheduled when valid-from is in the future; previous version becomes obsolete or gets valid-to; bell "BOM activated" | End |
| 5 | Planner | New version / Obsolete | New version: copy as draft (one open draft per product). Obsolete: only an active BOM | |

**States:** Draft > Scheduled > Active > Obsolete. Only Draft is editable or deletable; a draft waiting for approval cannot be edited or refreshed from Design.

**Approvals:** type `production.bom_activation`; rejected or withdrawn leaves the BOM a draft.

**Exceptions and controls:**
| Situation | Message the user sees (reason and fix) |
|---|---|
| No components | "BOM ... has no components. Add at least one component before activating it." |
| Design moved on | "... was taken from DBOM-... A, but Design has since released B. Use 'Refresh from Design' to pull in the current components before activating it." |
| Second open draft | "... is already an open draft for this product. Edit or activate that draft instead of starting another one." |
| Revision not released | "... is ..., not released. ..." (ask Design to finish review and approval) |
| Pending approval | "... is waiting for approval, so it can't be ... now. Withdraw the approval request (Approval panel on the page) first, or wait for the decision." |

**ECN path:** when Design marks an ECN implemented, each affected Design BOM with a released revision becomes a draft Production BOM stamped with the ECN number and effectivity (date, serial). Production still activates it through the approval above. Every open work order of the product (built to the old version) is flagged and the supervisor and creator get a bell. Production reviews material and routing, decides on the WIP, and uses the flag-clear action with a note. A product that cannot be built from (for example inactive in Store) is reported back and never blocks the ECN.

## 3. Process: work order, material and output
**Trigger:** a build need. **Actors:** planner, work-order approver, store, supervisor. **Result:** finished goods in Store with the cost carried.

```mermaid
flowchart LR
  A[Draft] -->|Release: submit or approve| B[Released]
  B -->|issue, operation start, time| C[In progress]
  C -->|Receive Output| C
  C -->|Complete| D[Completed]
  D -->|Close| E[Closed]
  A --> X[Cancelled]
  B --> X
  C --> X
```
Figure 3: Work order statuses. Text equivalent below.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Planner | Create from an active BOM (optional build, parent order, sales line, project unit, plant, supervisor) | Draft; materials and operations snapshot from the BOM; BOM validity and serial effectivity checked | 2 |
| 2 | Planner | Set "Issue materials from" and "Receive output into", dates | Both stores are needed to release | 3 |
| 3 | Approver / planner | Release to Shop Floor, or Submit for Release | Checks build state, stores, operations, first article; approver releases in one click; others create an approval request | 4 |
| 4 | System | On release | Status Released; stock reserved at the source store; bell to supervisor; "material short" event if a line could not be fully held | 5 |
| 5 | Store / planner | Issue from Store | Reservation drawn first; `issue` posted; cost posting at the ledger rate; project stock hold respected; order In progress | 6 |
| 6 | Store / planner | Return Unused | `return_in` posted at the order's issue rate | |
| 7 | Planner | Top Up Reservation | Retries holding stock for short lines | |
| 8 | Supervisor | Operations run (workflow 4) | | 9 |
| 9 | Store / planner | Receive Output | Gated steps must be accepted; quantity to a final lot (Quality stock) or to Free stock; goods-receipt cost posting | 10 |
| 10 | Approver | Complete Work Order | All operations completed and output received; remaining reservations released; bell to creator | 11 |
| 11 | Approver | Close Work Order | Closed, time stamped | End |
| 12 | Approver | Cancel Work Order (reason) | Allowed from draft, released, in progress only while nothing is issued or received | End |

**Sub-assembly orders:** "create sub orders" makes draft dependent orders for every make item in the tree (up to the chosen levels, optionally net of free stock); they inherit plant, machine, sales line, priority and project unit and are listed in the Sub-assembly orders section.

**Approvals:** type `production.work_order_release`. Rejected or withdrawn leaves the order Draft. Issue, return and receipt are not approvals.

**Exceptions and controls:**
| Situation | Message (reason and fix) |
|---|---|
| Stores missing | "Set the 'Issue materials from' and 'Receive output into' store location(s) on WO-... before releasing it to the shop floor." |
| No routing | "WO-... has no routing operations, so there is nothing for the shop floor to do. Add operations to the BOM and raise a new work order." |
| Wrong status | "Work order WO-... is released, so you can't edit it. ..." style: states the status and what is allowed |
| Component inactive | "Component(s) ... are no longer active in Store. Replace them in a new BOM version before raising a work order." |
| Quantity locked | "The planned quantity of WO-... is locked once it's released ... Raise a second work order for the extra units instead." |
| Stock short | "Can't issue ...: ..." with the ledger's real numbers; use Top Up Reservation or transfer stock in |
| Over-return | "Can't return 6 of ... only 5 is currently issued to WO-..." |
| Gate not accepted | "Quality hasn't accepted the in-process inspection for operation(s) ... yet. Request the inspection from the Operations tab and have Quality make the usage decision before receiving output." |
| Serial item | "... is serial-numbered — enter the unit's serial number in the Batch / Serial field." |
| Cancel with material out | "Material is still issued to WO-...: .... Return it to Store before cancelling." |
| Engineering change flag | Order shows the flag; clear it with a note on what was done to the WIP |

## 4. Process: shop floor and quality gates
**Trigger:** an operation is ready. **Actors:** operator, supervisor, Quality. **Result:** confirmed yield and hours, gate decisions.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Operator | Start | Workstation must be active; earlier gate must be decided and accepted; an external step needs its job-work challan linked | 2 |
| 2 | Operator | Log Time (hours, good, scrap, operator, date) | Rate snapshotted from the workstation (or the finance activity price); scrap adds to the order; a pending step becomes In progress | 3 |
| 3 | Operator | Request inspection (gated step) | In-process lot created in Quality; gate shows pending, in progress, passed, conditionally passed or failed | 4 |
| 4 | Quality | Usage decision | Accept: next step may start. Reject: held; on a build's order rework is raised against the lot's NCR; bell to supervisor and creator | 5 |
| 5 | Operator | Complete | Gated step needs its gate passed; "required" confirmation needs good quantity or a no-yield reason | End |

**Exceptions:** "Workstation WS-... is under maintenance, so operation ... can't run on it. Set the workstation back to active once it's available." Over-booking: "... at most N more good can be booked ... Book the extra as scrap if it was rejected, or raise a second work order for extra units." Link challan: "... is a 'general' issue, not a job-work challan. Issue the material to the vendor in Store > Issues with type Job Work, then link that challan."

## 5. Process: planning and MRP
**Trigger:** planner opens Planning, then "MRP & Planned Orders". **Actors:** planner. **Result:** planned orders converted to work orders or purchase requisition lines.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Planner | Run MRP (plant or company-wide; horizon; include drafts) | Run MRP-YYYY-NNNN with run log; demand (sales schedule lines, builds without orders, open order material, reservations, safety stock) netted lowest level first | 2 |
| 2 | System | Planned orders PLO-YYYY-NNNN | Make (item has an active BOM) or buy; previous open unfirmed orders of the same scope are marked deleted | 3 |
| 3 | Planner | Review tabs Planned Orders, MRP List, Exceptions, Run Log; Firm | Firmed orders survive the next run; an edited quantity or date firms it | 4 |
| 4 | Planner | To WO (make) | Draft work order through the normal create rules; planned order becomes Converted | End |
| 4 | Planner | Convert to PR (buy lines) | Purchase requisition with lines carrying `store_item_id`, through the normal P2P approval; needs Procurement > Purchase Requisitions > Create as well | End |

Exceptions listed include bring forward, postpone, cancel, start in the past, shortage, below safety stock, no lead time, inactive item and BOM loop. A run that fails shows its error in the Run Log.

## 6. Process: costing and WIP
Every issue, return and goods receipt writes one valued posting. Order cost open (WIP) = material issued minus returned plus labour minus cost relieved into finished goods. The Costing tab of the order and the Reports tab show estimated vs actual; "WIP valuation" lists open orders at a date (not a future date). Periodic inventory is by Finance decision: nothing is posted to the ledger accounts here; Finance adds the WIP snapshot to the closing-stock valuation. Without the costs grant these figures are blank.

## 7. Process: RRV build
**Trigger:** a vehicle is to be built. **Actors:** build manager, planner, Quality, production manager. **Result:** a handed-over vehicle registered as a machine.

```mermaid
flowchart LR
  P[Planned] --> I[In progress]
  I --> C[Completed]
  C --> H[Handed over]
  I --> O[On hold]
  O --> I
  P --> X[Cancelled]
  I --> X
```
Figure 4: RRV build statuses. Text equivalent below.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Planner | New build (model, customer, PO text, plant, manager, priority, dates, required tests) | Number PEW-n; 12 stages created; default 7 required tests | 2 |
| 2 | Planner | Raise or link work orders (one main, any sub-assemblies) | Same machine, not on another build | 3 |
| 3 | Assignees | Start and complete stages 1 to 7 | Each gate lists every blocking reason as a sentence | 4 |
| 4 | Build manager | Request final inspection (after Final Assembly) | Legacy final inspection `FIN-` raised in Quality; Quality users get a bell; a new one only after a failure | 5 |
| 5 | Tester | Record tests | A fail needs observed text or remarks and raises rework; a retest points at an earlier test of the same type | 6 |
| 6 | Doer / verifier | Rework start, done, verify | Verifier differs from doer and the check must pass again | 7 |
| 7 | Signer | Complete RRV Completion | Approval type `production.rrv_signoff`; machine created or filled; build Completed; bell | 8 |
| 8 | Signer | Complete Handover (date, recipient, location filled) | Machine Active, dates and warranty written; build Handed over; broadcast "New machine in service" to Service users | 9 |
| 9 | Build manager | Word certificate on the Handover tab | Managed Word document; PDF follows the Word version | End |

Stages: Production Planning, Material Kitting & Issue, Sub-Assemblies (N/A allowed), Chassis & Main Assembly, Electrical Integration (N/A), Hydraulic & Pneumatic Integration (N/A), Final Assembly, Final Quality Inspection, Vehicle Testing, Rework & Punch-list Closure, RRV Completion, Production Handover. Gates are listed in the [Requirements](requirements.md) and read from `service.rrv_stage_gate_problems`.

**Who may do what:** cancel a build needs `rrv_builds:approve` and the build manager or a production manager, or a portal admin. Reopen a stage and cancel rework: build manager, production manager or admin, latest stage first. Delete: only a planned build, with no orders or tests, by its creator or an admin.

**Exceptions:** "... can't be completed yet: ..." with each blocking reason; "Later stage(s) are already done (...). Reopen those first, latest first."; "A machine with serial ... is already in the registry (...). Link that machine to this build instead, or correct the serial number."; cancel with running orders: "Work order(s) ... are still running for this build. Complete or cancel them first (return any issued material)."

## 8. Notifications raised
Events and recipients are generated in [Notification events](../../12-reference/notification-events.md). Summary of Production events:
| Event | Who | Channel |
|---|---|---|
| Work order released; completed | Supervisor; creator | Bell (role-based events add subscribed roles) |
| Material short at release; release or BOM activation submitted | Planners / approvers | Bell (approvals also mail the approver) |
| Gate result on a work order | Supervisor and creator | Bell |
| Final inspection requested | Everyone with Quality access | Bell |
| Final inspection passed; vehicle build complete | Build manager and creator | Bell |
| Rework raised; done; sent back | Build manager, creator, assignee, doer | Bell and Teams |
| Vehicle handed over | Build manager, creator, all Service users | Bell |
| Engineering change on an open work order | Supervisor and creator | Bell |

## Open points
- verify: messages marked with "..." are shortened from the code; confirm wording against the screen.
- verify: no reminder exists for overdue orders, builds or rework; decide whether one is wanted.
- verify: final inspection of the build is the older free-text inspection; plan to move to a final lot.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Approval types](../../12-reference/approval-types.md) · [API reference](../../12-reference/api/production.md)
