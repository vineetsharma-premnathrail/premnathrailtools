---
doc_id: ERP-IO-PRD-001
title: Production: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Production: inputs and outputs

## 1. Inputs
### 1.1 Forms
Field names as in the application; column detail in the [Database dictionary](../../12-reference/database/production.md). All create and edit forms follow the app form standard (popup or form page, shared Select, real error text).

| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| BOM | Product | Store item | Yes | Active item | One BOM per version; version = next number |
| BOM | Base quantity | Number | Yes | Greater than 0 | Component quantities are per this many units |
| BOM | Valid from / Valid to | Date | No | To not before From | A future From makes the version Scheduled |
| BOM | Change number | Text | No | | ECN number or free reference |
| BOM line | Item, Quantity, Scrap %, Remarks, Category | Mixed | Item and Quantity for stock and non-stock | No duplicates, not the product itself | Text and document lines carry text or a Design document |
| Routing step | Sequence, Operation name, Workstation, Setup hours, Run hours per unit, Quality gate, Control key, Confirmation, Print on job card, Vendor, External cost, Instructions | Mixed | Sequence (unique), Name | External step needs a vendor; External cost hidden without the costs grant | |
| Workstation | Code, Name, Type, Plant, Department, Cost centre, Capacity hours per day, Hourly rate, Status | Mixed | Code (unique), Name | Type: machine, work centre, assembly bay, test bench, paint booth, other | Delete refused while a released or in-progress order has an open operation on it |
| Work order | Product BOM, Quantity planned, Priority, Plant, Machine, Issue materials from, Receive output into, Planned start/end, Supervisor, Sales order line, Project unit, Remarks | Mixed | BOM, Quantity | End not before start; Priority Standard or Urgent; supervisor follows the role's assign-to rule | Optional build and role (main or sub-assembly) |
| Issue / Return | Item lines, Quantity, Batch, Store location, Remarks | Mixed | Lines | Return not above issued minus returned; project stock override needs a reason | |
| Receive Output | Quantity, Batch / Serial, Store location, Remarks | Mixed | Quantity | Not above planned minus completed; whole units and a serial for serial items | |
| Log Time | Operation, Hours, Good, Scrap, Operator, Date, Activity type, Remarks | Mixed | Operation, Hours | Date not in future; good not above order quantity; operator other than self follows the role's rule | |
| Run MRP | Plant (or company-wide), Include unassigned, Horizon days, Include draft work orders | Mixed | | Horizon and draft switch are the only overridable parameters | |
| Planned order | Item, Make or Buy, Quantity, Start, Finish, Plant, Firmed | Mixed | Item, quantity, dates | Converted orders cannot change | Manual orders are firmed |
| RRV build | RRV model, Customer, Customer PO number/date, Order reference, Plant, Build manager, Priority, Planned start, Target completion, Target handover, Required tests, Machine, serial, chassis, engine, year | Mixed | RRV model | Identity fields freeze after completion | Customer and PO are text |
| Vehicle test | Test type, Date, Result, Expected, Observed, Remarks, Witnessed by, Retest of | Mixed | Type, Result | A fail needs Observed or Remarks; retest of same type | Locked once Vehicle Testing is done |
| Rework | Title, Defect description, Root cause, Corrective action, Assignee, Due date, Hours spent | Mixed | Title | Done needs corrective action and hours | |
| Handover | Handover date, Commissioning date, Handed over to, Organisation, Location, Customer acceptance ref, Warranty months, Remarks | Mixed | Date, recipient, location to complete the stage | Handover date not in future; warranty default 12 | |
| Reasons | Hold, cancel, N/A, reopen, reject | Text | Yes | Collected in a dialog | |

### 1.2 Imports
No Production import exists. Items, vendors and locations are imported in Store and Finance.

### 1.3 Uploads
Production stores no free uploads. The handover certificate is uploaded or edited as a managed Word document (SharePoint folder `Production-Handover/<build number>`), with view and edit by the Handover grants.

## 2. Outputs
### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| RRV handover certificate (Word, edited in Word online, PDF of record) | The handed-over build | Build number, revision 0 | View: `rrv_builds` Handover print grant; edit: Handover edit grant |
| Job card (PDF only) | Work order pick list and routing | Work order number | Work orders, feature Job card, print |

verify: the job card has no Word version; the owner rule is Word first for generated business documents.

### 2.2 Reports and exports
| Report | Columns | Filters | Permission |
|---|---|---|---|
| Finished Goods Output (Export CSV) | Item, quantity, orders (from the ledger and final lots) | From and To date (at most 366 days, default last 30) | Reports > view; export needs Reports > export |
| Work Order Cost — Estimated vs Actual (Export CSV) | Order, planned/completed/scrapped, estimated, actual, variance, variance %, cost per unit | Same | Reports > view and feature Costs; export needs Reports > export |
| Workstation Utilization (Export CSV) | Workstation, hours logged, capacity (Mon-Sat), utilisation %, good, scrap | Same | Reports > view; export needs Reports > export |
| Scrap rate | Scrap over good plus scrap | Same | Reports > view |
| WIP valuation (API `/production/reports/wip`; verify: the Reports page shows only the cost KPIs, no separate WIP table was found) | Order, material, labour, relieved, WIP value; totals; by RRV build | As-of date (not future) | Reports feature Costs |
| MRP list, exceptions, run log | Per item stock, demand, receipts, planned, ending available | Run, plant, exception code | Planning > view |
| Dashboard | Counts and lists | | Dashboard > view |

Exports are CSV files (three buttons on the Reports tab), not Excel.

### 2.3 Notifications and emails
See [Workflows, section 8](workflows.md) and [Notification events](../../12-reference/notification-events.md). Approval steps notify the approver; Teams is used for approvals and reminders (rework events here are assignments).

## 3. Data flow
```mermaid
flowchart LR
  DB[Design BOM] --> PB[Production BOM]
  PB --> WO[Work order]
  MRP[MRP] --> WO
  ST[Store ledger] <--> WO
  WO --> QL[Quality lots]
  WO --> CP[Cost postings]
  CP --> WIP[WIP report]
  WO --> RB[RRV build]
  RB --> MC[Machine registry]
```
Figure 1: Data in and out of Production. Text equivalent: BOMs and MRP feed work orders; work orders post to the Store ledger, request Quality lots and write cost postings that give the WIP report; RRV builds write the machine registry.

## Open points
- verify: whether a WIP screen exists in the UI (API and permission exist).
- verify: field list of the New RRV build form against the page `rrv-builds/new`.
- verify: job card Word version.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API reference](../../12-reference/api/production.md) · [Database dictionary](../../12-reference/database/production.md)
