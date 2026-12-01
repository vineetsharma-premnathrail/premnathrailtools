---
doc_id: ERP-MOD-MNT-001
title: Maintenance: overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Maintenance: overview

## 1. Purpose and place in the business flow
Maintenance keeps our own plant equipment running: production machines, cranes, compressors, DG sets, utilities, tooling, instruments and facilities. In the core flow (Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > **Production** > QC > Dispatch > Commissioning > Machine > Service > Finance) it supports Production: a machine that is down is blocked on the shop floor until it is repaired.

Maintenance owns no stock. Spares are Store items; every spare used on a job is issued and returned through the Store ledger (reference type `maintenance_work_order`). It does not cover employee-issued assets (HR) or customer machines (Service and commissioning).

It answers four questions: what equipment do we have and in what state; what broke, for how long, and what fixed it; what servicing is due; what it cost and which machines are the worst.

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Asset register, bill of spares, Excel import, QR labels and scan page | Employee assets (HR), customer machines (Service) |
| Breakdown requests (raised by Production or Maintenance users) with requester confirmation | Kiosk or shared shop-floor login |
| Work orders with checklist, spares, labour, hold/resume, close-out approval | Multi-technician crews; calibration certificate register |
| Preventive maintenance plans: calendar, meter, calendar-or-meter; daily generator | Reservation of spares for planned jobs (stock is committed only on issue) |
| Counters and readings, measuring points with limits (auto request on a breach) | Email on breakdowns (alerts are bell and Teams) |
| Work permits (permit-to-work, lockout) with a Word permit | Cost booking to cost centres or internal orders |
| Purchase requisitions raised from a job (spares or outside repair) | |
| AMC and warranty tracking with expiry reminders | |
| Reports and dashboard (downtime, MTTR, MTBF, availability, PM compliance, cost) | |
| Settings page (gear) for the values that used to be coded | |

## 3. Screens and navigation
Tabs as shown in the Role editor (see [Permissions](../../12-reference/permissions.md), module Maintenance). A user who only has the Production app sees only the Requests tab.

| Tab / screen | Purpose | Main actions |
|---|---|---|
| Dashboard | Machines down with live clock, open requests, my jobs, awaiting close, 30-day and month KPIs, PM due and overdue, critical spares below minimum | Open items |
| Project Work | Department milestones and tasks (shared component, display only) | |
| Requests (list, Report a Problem, detail) | Raise and triage requests | Report Breakdown, Raise Request, Acknowledge, Create Work Order, Reject, Mark Duplicate, "Yes, it's working", "No, still a problem" |
| Work Orders (list, new, detail) | Job execution. Detail: status stepper, checklist, spares, labour, permits card, purchase card, documents | Start Job, Put On Hold, Resume, Mark Completed, Verify & Close, Reopen, Cancel Work Order, Issue from Store, Return, + Log Time, + Issue permit, Accept at site, Close permit, + Raise PR |
| Assets (list, new, edit, detail, labels) | Register. Detail tabs: Overview, History, PM Plans, Spares, Counters & Readings, Documents | Import from Excel, Report Breakdown, print labels |
| PM Schedule (list and calendar, new, detail, edit) | Plans | New Plan, Generate now |
| Spares | Read-only view over Store stock for spare items | Raise PR, Raise PR for selected |
| AMC & Warranty (under the Assets grant, feature "AMC & Warranty tab") | Cover per asset: Active, Expiring, Expired, Not covered | Excel download |
| Reports | KPIs with period, plant, machine, category filters | Excel export |
| Settings (gear icon next to the bell, not a tab) | Values listed in section 8 | Edit, reset |
| Scan page | QR resolver: shows the machine, open items, a "Report Breakdown" button | |

## 4. Roles and access
Permission ids follow `module:tab:action`; the catalogue is in [Permissions](../../12-reference/permissions.md). The tick alone decides.

| Role / grant | Can do | Data scope |
|---|---|---|
| Requester (Production app is enough) | Raise requests, see own requests, attach to own requests, confirm the repair of their own request | Own requests |
| Technician | `work_orders` view/edit, `requests` view; accept a permit assigned to them | Work orders assigned, with labour, or on their request |
| Planner / maintenance head | `work_orders` create and approve; feature Verify, close, reopen and cancel; `schedule`, `assets` create/edit/import; `reports` export; Triage feature for Acknowledge and Reject | As set in role |
| Maintenance costs switch | See and enter spare, labour, outside-service costs and totals; without it they are blank | |
| Plant head / management | Dashboard and Reports | |

A "planner" for reminders is an active maintenance user of the plant with `work_orders:approve`. Work orders, requests and PM plans take their plant and department from the asset. Only the person who raised a request can confirm its repair; an admin cannot confirm on their behalf.

## 5. Approvals
| Document type | Approver rule | Setting that controls it |
|---|---|---|
| `maintenance.work_order` (close-out verification) | Work order approver: holders of `maintenance:work_orders:approve` of the same plant; self-approval allowed by default | Organization > Approval workflows (starts off) |

Submitted automatically when the technician marks the job Completed, or when the requester confirms the machine is OK. Approve closes the job (cost frozen, PM plan rolls forward). Reject, return or withdraw sends it back to In Progress. If no approver can be resolved, the job stays Completed and the Verify & Close button closes it. Permits and purchase requisitions have their own rules (permit: two-person rule; PR: the normal Procurement approval). Generated list: [Approval types](../../12-reference/approval-types.md).

## 6. Data
Numbering: `MRQ-YYYY-NNNN` requests, `MWO-YYYY-NNNN` work orders, `PM-NNNN` plans (never restarts), `EQ-NNNN` assets when the code is left blank, permit numbers `PTW-` series (verify: exact year pattern, see Open points). Each takes an advisory lock.

Main tables (columns: [Database dictionary, maintenance](../../12-reference/database/maintenance.md)): `maintenance_assets`, `maintenance_asset_spares`, `maintenance_requests`, `maintenance_work_orders` (+ tasks, spares, labour logs), `maintenance_pm_plans` (+ tasks, spares), `maintenance_attachments`, `maintenance_measuring_points`, `maintenance_measurement_docs`, `maintenance_work_permits`, `maintenance_wo_purchase_requests`. Statuses and types are coded tuples in the model files. Models are audited.

## 7. Interfaces
API: [API reference, maintenance](../../12-reference/api/maintenance.md) (78 operations at last generation). Events: [Notification events](../../12-reference/notification-events.md). Jobs: [Scheduled jobs](../../12-reference/scheduled-jobs.md): `maintenance_pm_scheduler` (06:00 IST) and `maintenance_amc_reminders` (06:15 IST).

| Module | Relationship |
|---|---|
| [Production](../production/overview.md) | An asset may link to one workstation; Maintenance sets it `under_maintenance` while the asset is down and back to `active` after (an `inactive` workstation is never reactivated) |
| [Store](../store/overview.md) | Spare items, stock, issue and return_in through the ledger |
| [P2P](../p2p/overview.md) | "Raise PR" from Spares and from a job; PR lines carry `store_item_id`; vendor bill of an outside-service PO flows back to the job as outside purchase cost |
| [Hydraulic](../hydraulic/overview.md) | See section 9: hydraulic plans and service records there are retired |
| Organization | Plants (branch), departments, plant assignments of users, plant working days and hours |
| Finance (vendors, vendor invoices) | Vendors for supplier and AMC; posted vendor invoice lines of service PO lines |
| SharePoint | Attachments under `Maintenance-media/`; permits under `Maintenance/Permits/<number>` |

## 8. Settings (gear icon)
Maintenance > Settings, on the shared settings framework. Anyone with the Maintenance app can read; edit needs admin or the `maintenance:settings:edit` grant.

| Switch | Default | Effect |
|---|---|---|
| Default PM lead days | 3 | Pre-fills a new plan |
| Dashboard 'PM due' window (days) | 7 | Look-ahead of the PM due card |
| Default priority (six values: criticality A/B/C by machine down or running) | A down Urgent, others Standard | Priority of a new request when left blank |
| Requester must confirm before close | On | Job from a request cannot be closed until the requester confirms |
| Remind this many days before expiry | 30, 15, 7, 1 | AMC and warranty reminder days (1 to 365) |
| Remind this many days after expiry | 1 | 0 = none |
| Default available hours per day | 8 | MTBF and availability fallback |
| Alert planners when a critical spare drops below minimum | On | Bell and Teams reminder |
| Permit required by default on new work orders | Never | Never, Criticality A assets, or Every work order |

## 9. Known limits and deferred items
- **Hydraulic maintenance.** The Hydraulic module's own maintenance plans, service records and spare parts are retired: existing records stay readable, creating or changing them returns an error (HTTP 410) that points to Maintenance for plant equipment upkeep and to Service for customer machines. The hydraulic system status "Under Maintenance" is retired from the status filter. In Maintenance, hydraulic appears only as a failure category (Hydraulic, Pneumatic), as an example measuring point, and through the Production RRV stage that reads Hydraulic tests.
- Planned spares do not reserve stock.
- Available hours do not deduct holidays.
- The Spares panel and PM Plans tab on an asset depend on the feature grants shown in the Role editor.
- Calibration is a job and plan type; a calibration certificate register does not exist.

## Open points
- Plant scope of stock postings: `maintenance/routes/work_orders.py` calls the Store plant check (`ensure_location_allowed`) on spare issue and spare return. This is a recent change in the working tree; verify: committed.
- verify: scheduler idempotency. Code keys generation on (plan, due date) and says a second run creates nothing, but the job registry marks `maintenance_pm_scheduler` "Safe to re-run: no". Align one of them.
- verify: permit numbering pattern (`PTW` with a yearly counter, per `permits.generate_permit_number`).
- verify: the former overview marked AMC reminder as a stub; the code is now built (bell and Teams, once per user, asset and day).
- verify: the Maintenance request form for a user with only the Production app (Requests tab only).

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [User guide](user-guide.md) · [Plan](plan.md) (Deprecated)
- [API reference](../../12-reference/api/maintenance.md) · [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md)
