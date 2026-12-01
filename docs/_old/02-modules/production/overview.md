---
doc_id: ERP-MOD-PRD-001
title: Production: overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Production: overview

## 1. Purpose and place in the business flow
Production turns an approved product structure into finished machines. It sits after **Store/Purchase** and before **QC** in the core flow (Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > **Production** > QC > Dispatch > Commissioning > Machine > Service > Finance).

Production owns no stock and no inspections. Components, finished goods and reservations live in the Store ledger (reference type `work_order`, reference number = work order number). Inspections live in Quality. Production records which order consumed what, what it cost, and which gate it waits for.

It answers five questions:
1. How is the product made? (BOM and routing)
2. What are we building now, and is the material there? (work orders, reservations, MRP)
3. What is happening on the floor? (shop floor queue, time logs)
4. What does it cost? (order cost postings, WIP, reports)
5. Where is vehicle PEW-n, and can it be handed over? (RRV builds)

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| BOM and routing with versions, validity dates, ECN effectivity | Engineering BOM authoring (Design owns it; Production only transfers released revisions) |
| Transfer of a released Design BOM revision; merge of Electrical and Hydraulic part lists into a draft | Hydraulic/Electrical design and release (their own modules) |
| Workstations (type, plant, cost centre, capacity, hourly rate) | Plant calendar and holidays in capacity (reports assume Mon-Sat) |
| Work orders: create, release (approval), reserve, issue, return, receive output, complete, close, cancel | Settlement at close, scrap reasons, rework on ordinary orders (see [next-phase-plan](next-phase-plan.md), Deprecated) |
| Sub-assembly (dependent) work orders from a multi-level BOM | Backflush issue, labour rate by skill |
| MRP run per plant or company-wide, planned orders, exceptions, conversion to work order or purchase requisition | Finite capacity scheduling; per-run settings page (MRP parameters are coded) |
| Shop floor: start/complete operation, book time, quality gate request, job-work link | Time clock or barcode terminals |
| RRV builds: 12 gated stages, tests, rework, final inspection request, completion, handover, Word certificate | Sales invoice at handover (Finance), test templates per RRV model |
| Order cost postings, WIP valuation report, cost table in Reports | GL postings (periodic inventory: Finance adds WIP to closing stock) |

## 3. Screens and navigation
Tabs as shown in the Role editor (see [Permissions](../../12-reference/permissions.md), module Production). The sub-nav sits above the page header.

| Tab / screen | Purpose | Main actions |
|---|---|---|
| Dashboard | Counts, overdue, 30-day output/scrap/hours, pending inspections, shortage items | Open lists |
| Project Work | Department milestones and tasks (shared component, display only) | Open task |
| RRV Builds (list, new, detail, rework list) | One record per vehicle. Detail tabs: Stages, Work Orders & Material, Tests, Rework, Handover, Timeline | New build, start/complete stage, link or raise work order, record test, request final inspection, hold/resume/cancel, Word certificate |
| Work Orders (list, new, detail) | Detail tabs: Materials, Operations, Output & Stock, Time Logs, Costing; Sub-assembly orders section; Release approval panel | Release to Shop Floor / Submit for Release, Issue from Store, Return Unused, Top Up Reservation, Receive Output, Complete Work Order, Close Work Order, Cancel Work Order, Print Job Card, Edit Details |
| Shop Floor | Queue of open operations | Start, Link Challan, Log Time, request inspection |
| Planning | Material requirements vs stock; button "MRP & Planned Orders" opens Material Requirements Planning (tabs Planned Orders, MRP List, Exceptions, Run Log) | Run MRP, Firm, To WO, Convert to PR |
| BOM & Routing (list, new, detail) | Versions, standard cost, multi-level explosion, Design link and diff, discipline merges | New version, Activate, Obsolete, Transfer from Design, Refresh from Design, merge Electrical/Hydraulic |
| Workstations | Machines and work centres | Create, edit, delete |
| Reports | Finished Goods Output, Work Order Cost (Estimated vs Actual), Workstation Utilization, scrap rate; WIP valuation is an API report (verify: no WIP table on the page) | Date range, Export CSV |

## 4. Roles and access
Every Production route requires the `production` app. Fine-grained rights come from the matrix tick (tab, feature, action); the tick alone decides. Data scope (own, assigned, plant, all) is registered for work orders, RRV builds, rework orders and time logs (`production/authz.py`). BOMs and workstations are organisation-wide.

| Role / grant | Can do | Data scope |
|---|---|---|
| Production planner | `bom` create/edit, `work_orders` create/edit, `planning` view/edit | As set in role |
| Work-order approver | `work_orders:approve` / feature Release to shop floor > approve; Complete, close, cancel | |
| BOM approver | `bom` feature Activate, obsolete and new versions > approve | |
| Supervisor / operator | `shop_floor` run operations (start, complete, book time, request inspection) | Work orders where supervisor or booker |
| Build manager | `rrv_builds` edit; signs off own build with `approve` | Builds they manage or have a stage in |
| Production manager (`is_production_manager` flag on the user) | Signs off any build (with `rrv_builds:approve`) | |
| Cost viewer | Feature "costs" on BOM, Work Orders, RRV Builds, Reports; without it cost fields come back blank | |

Admin is not a signer or approver just by being admin (by owner decision on 2026-11-04). A portal admin may cancel a build, reopen a stage or cancel rework (management actions, not approvals).

## 5. Approvals
Three document types go through the central engine; workflows start switched off and an admin switches each on in Organization > Approval workflows. With no approver configured the engine refuses with a message naming where to configure one. Generated list: [Approval types](../../12-reference/approval-types.md).

| Document type | Approver rule (default stage) | Controls |
|---|---|---|
| `production.bom_activation` | BOM approver: holders of `production:bom:approve` (self-approval allowed) | Activating a draft BOM |
| `production.work_order_release` | Work order approver: holders of `production:work_orders:approve` (self-approval allowed) | Releasing a draft work order |
| `production.rrv_signoff` | Build manager or any production manager (also needs `rrv_builds:approve`; self-approval allowed) | Stages RRV Completion and Handover |

A user holding the approve right does the action in one click; a user with only Submit/Edit sends it to the approvers. Complete, close and cancel of a work order, and cancel of a build, are permission-gated actions, not approvals. Material issue, return and output receipt post straight to the Store ledger with no approval.

## 6. Data
Numbering (restarts each calendar year unless noted; each series takes a Postgres advisory lock):

| Series | Format |
|---|---|
| BOM | `BOM-YYYY-NNNN` |
| Work order | `WO-YYYY-NNNN` |
| Rework | `RW-YYYY-NNNN` |
| Planned order | `PLO-YYYY-NNNN` |
| MRP run | `MRP-YYYY-NNNN` |
| RRV build | The project vehicle number (for example `PEW-80/01`), or the next company `PEW-n` for a build made by hand (by owner decision on 2026-10-27). Builds before that keep `RRV-YYYY-NNNN`. |

Main tables (full columns: [Database dictionary, production](../../12-reference/database/production.md)): `production_boms` (+ items, operations, discipline merges), `production_workstations`, `production_work_orders` (+ materials, operations, time logs, `production_order_cost_postings`), `production_rrv_builds` (+ stages, tests, rework orders, events), `production_mrp_runs`, `production_planned_orders`, `production_mrp_exceptions`, `production_cost_estimates` (+ lines; `store_item_standard_price_history`). BOM statuses: draft, scheduled, active, obsolete. Status tuples are coded in the model files (no admin-editable structure).

## 7. Interfaces
API: [API reference, production](../../12-reference/api/production.md) (105 operations at last generation). Notification events: [Notification events](../../12-reference/notification-events.md). Production has no scheduled job ([Scheduled jobs](../../12-reference/scheduled-jobs.md)); the BOM effectivity switch runs lazily when a product is read or planned.

| Module | Relationship |
|---|---|
| [Store](../store/overview.md) | Reservations, issue, return_in, receipt through `post_stock_transaction`; job-work challans; project stock hold (`secure_issue_qty`) |
| Quality (live slice; no module document yet, see [Store](../store/overview.md) for the dispatch rule) | In-process gate lots, first article check on release, final lot on receipt, rework from rejected lots and failed inspections; dispatch rule stays in Store/Quality |
| [Design](../design/overview.md) | Released BOM revisions transferred in; implemented ECN creates a draft BOM and flags open orders |
| [Electrical](../electrical/overview.md), [Hydraulic](../hydraulic/overview.md) | BOM merge; RRV stages 5 and 6 read their jobs, systems and tests |
| [Maintenance](../maintenance/overview.md) | Maintenance sets a linked workstation to `under_maintenance`; Production then blocks operations on it |
| [P2P](../p2p/overview.md) | MRP buy planned orders become purchase requisition lines carrying `store_item_id` |
| [Service and commissioning](../service-commissioning/overview.md) | RRV completion creates or fills the machine; handover sets it live with warranty dates |
| [Projects](../projects/overview.md) | Builds, work orders and planned orders link to a project or vehicle element |
| Finance (accounts) | WIP snapshot feeds closing-stock valuation; cost estimate screens live in Finance, logic in `production/cost_estimating.py` |

## 8. Settings
Production has no settings page. MRP parameters (horizon 365 days, lot-for-lot, 15 BOM levels, make days) are coded; a run can override only the planning horizon and whether draft work orders count as demand. Role visibility rules (for example the priority list) and assign-to rules (supervisor, build manager, stage assignee, operator) are set per role in Organization > Role and permissions.

## 9. Known limits and deferred items
- Plant scope: records (work order, build) are scoped by data scope, and stock postings now also check the Store location against the user's plants (see Open points).
- Closing a work order only stamps the time; there is no settlement or variance split.
- Scrap has no reason code and no stock movement. Rework exists only on RRV builds.
- Capacity ignores holidays; the utilisation report counts Mon-Sat.
- The RRV final inspection is still the older free-text inspection (`FIN-`), not a final lot with a plan.
- Handover does not check dispatch rules (they apply on the Store dispatch issue).
- No overdue reminders for work orders, builds or rework.
- The job card is a PDF only. Business documents are Word-first by owner decision; the job card has no Word version: verify: owner to decide.
- Required tests are per build, not per RRV model.

## Open points
- Plant scope of stock postings: `production/routes/work_orders.py` calls the Store plant check (`ensure_location_allowed`) on create/edit of the store locations, release, issue-materials, reserve, return-materials and receive-output. This is a recent change in the working tree; verify: committed. Whether the stores must also belong to the order's own plant is not checked (only the user's plant access).
- verify: whether Sales Order lines still feed work orders. Code keeps the lookup and the `sales_order_id` fields although the Sales module was retired on 2026-10-30.
- verify: the module visibility email allow-list (`core/module_visibility.py`) named in the old overview no longer exists in the tree; confirm no lock applies.
- verify: warranty start. Code starts warranty at handover date; the plan text said commissioning. The contract clause wins.
- verify: whether the job card needs a Word version.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [RRV build design note](rrv-build.md) (Deprecated) · [Next-phase plan](next-phase-plan.md) (Deprecated)
- [API reference](../../12-reference/api/production.md) · [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md)
