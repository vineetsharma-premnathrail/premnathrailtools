---
doc_id: ERP-IO-MNT-001
title: Maintenance: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Maintenance: inputs and outputs

## 1. Inputs
### 1.1 Forms
Column detail: [Database dictionary, maintenance](../../12-reference/database/maintenance.md).

| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Report a Problem | Machine / Equipment | Asset picker | Yes | Not decommissioned | Pre-filled from a QR scan |
| Report a Problem | Type | Choice | Yes | Breakdown, Abnormality, Improvement, Safety | |
| Report a Problem | Machine is stopped | Tick | No | Starts the downtime clock | |
| Report a Problem | When did it happen? | Date and time | No | Default now; not in the future | |
| Report a Problem | Priority | Choice | No | Standard or Urgent; blank = from Settings | |
| Report a Problem | What's wrong? | Text | Yes | | |
| Report a Problem | Photos | Files | No | | Stored in SharePoint |
| Create Work Order (from request or new) | Type, Priority, Title, Description, Technician, Planned start/end, Estimated hours, Machine is down, Permit required, Checklist | Mixed | Title | Technician follows the role's assign-to rule; downtime start not in the future; dates in order | Types: Breakdown, Preventive, Corrective, Calibration, Improvement, Inspection |
| Mark Completed | Failure category, Root cause, Action taken, Handed back at, Meter reading | Mixed | First three for Breakdown and Corrective; reading when the asset has a meter | Hand-back not in the future nor before downtime start | Categories: mechanical, electrical, hydraulic, pneumatic, lubrication, electronic control, wear and tear, operator error, external, other |
| Issue from Store | Spare, Store location, Quantity, Remarks | Mixed | Spare, location, quantity | Quantity above 0; stock must cover it | |
| Return | Spare line, Quantity | Mixed | Yes | Not above issued minus returned | |
| + Log Time | Technician, Hours or Start/End, Hourly rate, Remarks | Mixed | Technician, hours | Hours above 0 up to 24 per entry; rate optional (default 0) | |
| Asset | Code, Name, Category, Plant, Department, Location, Parent, Workstation, Make, Model, Serial, Year, Supplier, Purchase date/cost, Warranty expiry, AMC vendor, AMC expiry, Criticality, Meter unit, Commissioned on, Remarks | Mixed | Name, Category, Plant | Code unique (upper case); workstation unique; status set by hand only to Operational, Standby, Decommissioned | |
| Bill of spares | Item, Qty per replacement, Critical, Remarks | Mixed | Item | Replaced as a whole | |
| PM plan | See workflows section 3 | Mixed | Asset, Title, Next due date | Frequency 1 to 366; Lead days 0 to 365; a plan cannot be created on a decommissioned or deleted asset | Spares kit: each Store item once |
| Measuring point | Name, Unit, Counter, Lower limit, Upper limit, Target, Active | Mixed | Name, Unit | Lower below upper; unique name per asset; a point with readings cannot switch type | |
| Reading | Reading, Point (blank = main counter), Time, Remarks | Number | Reading | Number; counter never lower than last without admin and reason | |
| Issue permit | Type, Work, Hazards, Isolation points, Precautions, PPE, Valid from, Valid to | Mixed | Type, Hazards, Valid to; Isolation points for LOTO | Valid to after valid from, not past; at most 7 days; one open permit per type per job | |
| Raise PR (from job) | Purpose, Category, Priority, Required date, Requirement type, Reason, Lines (Item Master item, Quantity, Make, Ship to) | Mixed | At least one line | Lines carry `store_item_id`; Outside repair needs Service items, Spares needs non-service | |
| Reasons | Hold, reject, duplicate, cancel, reopen, permit cancel | Text | Yes | Collected in a dialog | |
| Settings | See overview section 8 | Mixed | | Reminder days 1 to 365 | Reset per value |

### 1.2 Imports (Excel, CSV, ZIP)
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| Assets | Assets > Import from Excel > template (an Assets sheet and a help sheet) | asset_code, name*, category*, plant*, department, location, make, model, serial_number, year_of_manufacture, criticality, commissioned_on, workstation_code, remarks (* required). Header aliases such as machine_no, branch accepted | A duplicate code, in the file or in the register, is an error; a blank code becomes EQ-NNNN | 2,000 rows; `.xlsx` or `.xlsm`; Validate first; save is all rows or none | `assets:import` |

Plant is the name or code as in Organization > Plants; category is the code or label (Production Machine, Material Handling, Utility, Tooling / Fixture, Instrument / Gauge, Facility, Vehicle, Other).

### 1.3 Uploads
Attachments on assets (manuals, drawings, photos, certificates), requests (breakdown photos) and work orders (service reports): stored in SharePoint under `Maintenance-media/`, streamed through the portal (the SharePoint address is never exposed). A requester attaches only to their own requests; asset and work-order files are for maintenance users. Work order documents: view, upload, delete (uploader only) by the "Service reports & photos" grant.

## 2. Outputs
### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Permit to work (managed Word document, PDF of record) | The permit | `PTW` series (verify: pattern) | View: permit print grant; edit: permit edit grant plus Work Orders edit |
| QR label sheet (A4, 3 x 6, about 63 x 42 mm) | Asset codes | Asset code | `assets` view |

The label sheet is a print layout, not a managed business document.

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Reports summary and Excel export (one sheet per metric) | Downtime, MTTR, MTBF, availability, PM compliance, breakdown vs planned, cost, top 10, backlog, failure Pareto | Period (max 3 years), plant, machine, category | `reports` view; export needs `reports:export`; cost columns need the costs switch |
| AMC & Warranty and its Excel download | Asset, cover kind, vendor, expiry, days left, status | Plant, kind, status, search, window (default 60 days) | `assets` tab and the AMC & Warranty feature; export needs `assets:export` |
| Asset import template | See 1.2 | | `assets` view |
| Dashboard | Counts and lists | Plant | `dashboard` view |
| PM calendar | Generated jobs and projected due dates (at most 400 days) | Plant, asset | `schedule` view |

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Request raised | Plant's maintenance users | Bell | Title marked URGENT and MACHINE DOWN where relevant |
| Work order assigned, reopened, permit issued | Technician | Bell and Teams | Job and asset |
| Completed | Requester ("please confirm"), creator | Bell | |
| PM overdue, critical spare below minimum, AMC or warranty expiring | Planners (and assignee for PM) | Bell and Teams | Reminder once per day |
| Reading outside limit | Plant's maintenance users | Bell | Request number raised |

No email is sent on breakdowns. Approval steps notify the approver through the approval engine.

## 3. Data flow
```mermaid
flowchart LR
  QR[QR scan or form] --> RQ[Request]
  RQ --> WO[Work order]
  PM[PM plan, meter] --> WO
  WO --> ST[Store ledger]
  WO --> PR[Purchase requisition]
  WO --> AS[Asset and workstation status]
  WO --> RP[Reports]
```
Figure 1: Data in and out of Maintenance. Text equivalent: requests and PM plans create work orders; work orders post spares to the Store ledger, raise purchase requisitions, drive asset and workstation status, and feed the reports.

## Open points
- verify: attachment limits (size, types) were not read; see `routes/documents.py`.
- verify: permit numbering pattern.
- verify: the PM calendar and report limits (400 days, 3 years) are taken from the route list of the previous overview.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API reference](../../12-reference/api/maintenance.md) · [Database dictionary](../../12-reference/database/maintenance.md)
