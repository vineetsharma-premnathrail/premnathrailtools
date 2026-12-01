---
doc_id: ERP-SRS-MNT-001
title: Maintenance: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Maintenance: requirements

## 1. Introduction
Scope: asset register, requests, work orders, preventive maintenance, counters, permits, outside purchase, AMC and warranty, reports, settings. Terms are in the [glossary](../../00-overview/glossary.md). Paths are under `backend/app/modules/maintenance/` unless stated.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-MNT-001 | The system shall keep an asset register with a user-entered code (auto `EQ-NNNN` if blank), category, plant, department, criticality A/B/C, status, parent asset, optional workstation link (one asset per workstation). | Must | | `models/asset.py`, `routes/assets.py` |
| FR-MNT-002 | The system shall import assets from Excel with a dry run, all-or-nothing save, at most 2,000 rows, `.xlsx` or `.xlsm` only. | Should | | `asset_import.py` |
| FR-MNT-003 | The system shall keep a bill of spares per asset (Store item, quantity per replacement, critical flag) replaced as a whole. | Should | | `routes/assets.py` |
| FR-MNT-004 | The system shall print QR labels (3 x 6 per A4 sheet, at most 200) that open a scan page by asset code. | Should | | `routes/asset_tags.py` |
| FR-MNT-005 | A Production or Maintenance user shall raise a request (breakdown, abnormality, improvement, safety) with machine-down flag, reported time not in the future, description, photos. | Must | | `routes/requests.py` |
| FR-MNT-006 | A request on a decommissioned asset shall be refused. | Must | | `routes/requests.py` |
| FR-MNT-007 | A planner shall acknowledge, reject or mark a request duplicate (reason required) and convert it to a work order carrying machine-down and the downtime start. | Must | | `routes/requests.py` |
| FR-MNT-008 | Work order status shall change only through action endpoints (assign, start, hold, resume, complete, reopen, close, cancel). | Must | Design rule | `routes/work_orders.py` |
| FR-MNT-009 | Completing a breakdown or corrective job shall need failure category, root cause and action taken; every checklist line needs a result. | Must | | `routes/work_orders.py` complete |
| FR-MNT-010 | An asset with a meter shall need a reading at completion; the reading is stored and may trigger meter-based PM. | Should | | `routes/work_orders.py`, `counters.py` |
| FR-MNT-011 | The requester shall confirm the repair ("Yes, it's working" or "No, still a problem" with a comment, which reopens the job); a job from a request cannot be closed before confirmation while the setting is on. | Must | Owner: three-party sign-off | `routes/requests.py`, `routes/work_orders.py` |
| FR-MNT-012 | Close-out verification shall go through the approval engine (`maintenance.work_order`); approve closes, reject or return reopens; with no approver the Verify & Close button closes. | Must | Owner: central approval | `access.py` |
| FR-MNT-013 | Spares shall be planned, issued and returned through the Store ledger; short stock gives a 409 with the real numbers; cancel is blocked while spares are out. | Must | Store ledger rule | `routes/work_orders.py` |
| FR-MNT-014 | The system shall log labour (hours above 0 up to 24 per entry, optional rate) and always recompute spares, labour, outside and total cost. | Must | | `service.py` recompute_costs |
| FR-MNT-015 | The system shall keep asset and linked workstation status in step with open machine-down requests and jobs; only `operational`, `standby`, `decommissioned` can be set by hand. | Must | | `service.py` sync_asset_status |
| FR-MNT-016 | A PM plan shall generate a work order `lead_days` before due (calendar), or when the counter reaches next due minus lead (meter), or whichever first; once per occurrence. | Must | | `service.py`, `tasks/maintenance_pm_scheduler.py` |
| FR-MNT-017 | Closing a PM job shall roll the plan forward (fixed: due date plus interval; floating: completion date plus interval; meter: reading plus interval). | Must | | `service.py` advance_pm_plan, `counters.py` |
| FR-MNT-018 | The system shall remind assignee and planners daily about PM jobs open past their due date, once per user, job and day. | Should | | `tasks/maintenance_pm_scheduler.py` |
| FR-MNT-019 | The system shall keep measuring points per asset (counter or condition, limits) and measurement documents; a reading outside limits raises one abnormality request per point. | Should | | `counters.py`, `routes/readings.py` |
| FR-MNT-020 | A job needing a permit shall not start without an active permit and shall not complete while a permit is open; permits run issued > active > closed, issuer cannot accept, validity at most 7 days. | Must | Safety | `permits.py`, `routes/permits.py` |
| FR-MNT-021 | The permit shall be a managed Word document with a PDF of record. | Should | Owner: Word first | `routes/permits.py` |
| FR-MNT-022 | A planner shall raise a purchase requisition from an open job (Spares or Outside repair / service) through the normal Procurement approval; the posted vendor bill of the service lines becomes the job's outside purchase cost. | Should | Owner: PR lines by item id | `routes/wo_procurement.py`, `procurement.py` |
| FR-MNT-023 | The Spares page shall list spare items and items on any bill of spares with stock by store, minimum, reorder level, users, 90-day use and stock state, and offer Raise PR. | Should | | `routes/spares.py` |
| FR-MNT-024 | A critical spare falling below the Store minimum after an issue shall remind planners (bell and Teams), once per item per planner per day, switchable in Settings. | Should | | `service.py` check_spare_below_min |
| FR-MNT-025 | The AMC & Warranty page shall classify each cover Active, Expiring (60 days), Expired or Not covered, and a daily job shall remind planners on configured days. | Should | | `contracts.py`, `tasks/maintenance_amc_reminders.py` |
| FR-MNT-026 | Reports shall give downtime, breakdowns, MTTR, MTBF, availability, PM compliance, planned vs breakdown, cost, top 10, backlog, failure Pareto, with Excel export. | Must | | `reporting.py`, `routes/reports.py` |
| FR-MNT-027 | The Settings page shall expose the values in the overview section 8 with reset to default. | Should | Owner: gear icon | `settings.py`, `routes/settings.py` |
| FR-MNT-028 | Attachments shall be stored in SharePoint and streamed through the portal; a requester can attach only to their own requests. | Should | | `routes/documents.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-MNT-001 | Priority is Standard or Urgent app-wide (by owner decision on 2026-10-30); default comes from criticality and machine down (Settings). | `settings.py`, `core/priority.py` |
| BR-MNT-002 | Start needs an assigned technician; draft cannot start; an in-progress job must go On Hold before cancel; cancel only from draft, assigned, on hold. | `routes/work_orders.py` |
| BR-MNT-003 | Hand-back time cannot be in the future or before the machine went down. | `routes/work_orders.py` complete |
| BR-MNT-004 | Labour can be logged on a completed job, not on a closed or cancelled one; closed and cancelled jobs are locked. | `routes/work_orders.py` |
| BR-MNT-005 | Only the person who raised a request can confirm its repair; an admin cannot confirm on their behalf. | `routes/requests.py` confirm_repair |
| BR-MNT-006 | A cancelled job from a request sends the request back to Acknowledged. | `routes/work_orders.py` cancel |
| BR-MNT-007 | One PM occurrence has one job: unique (plan, due date). A plan with an open job raises nothing new; a cancelled occurrence is skipped and the plan moves one interval. | `models/work_order.py`, `service.py` |
| BR-MNT-008 | A PM plan cannot sit on a decommissioned or deleted asset; decommissioning deactivates its plans; a plan with an open job cannot be deleted or moved. | `service.py`, `routes/pm_plans.py` |
| BR-MNT-009 | A planned PM shutdown does not run the breakdown downtime clock; the asset goes down only when the job starts. | `service.py` |
| BR-MNT-010 | A counter never goes backwards; a lower reading needs an admin and a reason. | `counters.py` |
| BR-MNT-011 | A permit cannot be cancelled while its job is in progress under it; two permits of the same type cannot be open on a job. | `routes/permits.py` |
| BR-MNT-012 | An asset with request or job history cannot be deleted; set it to Decommissioned. | `routes/assets.py` |
| BR-MNT-013 | An outside-repair PR carries only Service items; a Spares PR carries no Service items. | `routes/wo_procurement.py` |
| BR-MNT-014 | Downtime and MTTR count breakdown-type jobs only; MTBF and availability use available hours (holidays not deducted); labour cost is optional because payroll is outside the portal. | `reporting.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-MNT-001 | Security | Routes need the `maintenance` app (requests and lookups also accept `production`); tab and feature checks; record routes check data scope; deny by default. |
| NFR-MNT-002 | Security | Money fields are blanked without the Maintenance costs switch; entering a different cost without it gives 403. |
| NFR-MNT-003 | Audit | All maintenance models are audited; approvals keep engine history. |
| NFR-MNT-004 | Reliability | The PM generator commits each plan on its own so one bad plan does not stop the rest; a failed alert never undoes an issue. |
| NFR-MNT-005 | Usability | The Report a Problem form is phone-friendly; errors give the real reason; reasons are collected in dialogs. |
| NFR-MNT-006 | Performance | Reports limited to 3 years; PM calendar to 400 days; asset import 2,000 rows; labels 200. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-MNT-009 | A breakdown job in progress | Mark Completed without root cause | 400 naming the missing fields and that they feed the repeat-failure reports |
| FR-MNT-011 | Job from a request, confirmation required | Planner presses Verify & Close before confirmation | 409 "Can't close MWO-... yet: waiting for ... to confirm the machine is OK on request MRQ-..." |
| FR-MNT-013 | 2 of 5 available | Issue 5 | 409 "Only 2 of 5 '...' available at .... Issue 2 now or transfer stock in first." |
| FR-MNT-016 | Plan due in 3 days, lead 3, no open job | The 06:00 job runs | One job `assigned` to the default technician; a second run creates nothing |
| FR-MNT-017 | Fixed monthly plan due 10 Oct, job completed 18 Oct and closed | Close | Next due 10 Nov (floating: 18 Nov) |
| FR-MNT-019 | Point with upper limit 80 | A reading of 90 is posted | An abnormality request is raised and the plant's maintenance users are notified |
| FR-MNT-020 | Job with permit required | Start without an active permit | 409 "Can't start MWO-...: it needs an active permit-to-work. ..." with the next step |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-MNT-001..004 | Workflow 6 | Assets; `/maintenance/assets`, `/asset-tags` | `test_maintenance.py`, `test_maintenance_tags.py` |
| FR-MNT-005..007 | Workflow 1 | Requests; `/maintenance/requests` | `test_maintenance.py` |
| FR-MNT-008..015 | Workflow 2 | Work Orders; `/maintenance/work-orders` | `test_maintenance.py`, `test_maintenance_central_authz.py` |
| FR-MNT-016..018 | Workflow 3 | PM Schedule; `/maintenance/pm-plans` | `test_maintenance_pm.py` |
| FR-MNT-019 | Workflow 4 | Asset Counters & Readings; `/maintenance/assets/{id}/readings` | verify: no named test file |
| FR-MNT-020, 021 | Workflow 5 | Permits card; `/maintenance/permits` | verify: no named test file |
| FR-MNT-022..024 | Workflow 2 | Spares; `/maintenance/spares`, `raise-pr` | `test_maintenance_spares.py` |
| FR-MNT-025 | Workflow 7 | AMC & Warranty; `/maintenance/contracts` | `test_maintenance_contracts.py` |
| FR-MNT-026 | Workflow 7 | Reports; `/maintenance/reports` | `test_maintenance_reports.py` |
| FR-MNT-027 | | Settings; `/maintenance/settings` | `test_maintenance_settings.py` |

## Open points
- verify: tests for permits, readings and outside purchase (none found by file name).
- verify: FR-MNT-028 attachment rules (taken from the previous overview and the route list, not re-read in full).

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference](../../12-reference/api/maintenance.md) · [Permissions](../../12-reference/permissions.md) · [Testing inventory](../../12-reference/testing-inventory.md)
