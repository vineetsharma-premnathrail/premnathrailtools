---
doc_id: ERP-IO-STO-001
title: Store (inventory): inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Store (inventory): inputs and outputs

## 1. Inputs
### 1.1 Forms
Field lists are from the server rules (`routes/*.py`, `issue_forms.py`, `models/item.py`). Required means the server refuses a save without it.

| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Add / Edit Item | Item name | Text, max 200 | Yes | Not blank | Name as on the vendor's invoice |
| | Item code | Text, max 50 | No | Unique; blank = next global number | Previewed, not reserved |
| | Item type, Category, Subcategory | Pick | Type needed when the role's visibility list restricts it | Category list filtered by type | |
| | Unit of measure | Pick | Yes | Stored uppercase; locked after the first movement | |
| | Name at <unit> | Text, max 200 each | No | One per unit; unit must exist | Only units that run an active store |
| | Technical specification, Make, Model, Material grade, Manufacturer, Manufacturer part no., Part code | Text | No | Part code is always optional | Search reads all of them |
| | HSN / SAC | Digits | No | HSN 4, 6 or 8 digits; SAC 6 digits starting 99 for services | |
| | GST rate | Pick | No | Must be an active rate in Finance's GST rate master | |
| | Preferred vendor | Pick | No | Vendor must be active | |
| | Purchase / sales ledger | Pick | No | Item, then category, then Finance default | |
| | Batch tracked, Serial numbered, Expiry controlled, Shelf life (days) | Tick, whole days | No | Expiry needs shelf life | Batch and serial cannot be added on a Before-PO receipt |
| | Quality check on receipt, Test certificate required | Tick | No | Certificate needs the quality check | Flips are audited |
| | Minimum, Maximum, Reorder level, Safety stock, Reorder quantity, Minimum order quantity, Standard cost | Number | No | Not negative; minimum <= maximum; reorder level <= maximum; safety <= reorder level | Average cost is read-only |
| | Purchase lead time | Whole days | No | 0 to 730 | Used by planning |
| | Legacy code | Text, max 50 | No | Unique, any case | Old sheet or Tally code |
| | Photo | JPG, PNG or WEBP | No | Under 5 MB; one per item | Needs SharePoint configured; stored in SharePoint |
| Material Issue | Store, Issue type, Issue date | Pick, date | Yes | Date not in the future; plant access | |
| | Lines: Item, Quantity, Bin, Batch, Serial numbers, Remarks, Name on delivery challan | | Item, Quantity | Quantity above zero | Excel line import: columns item_code, quantity, batch_number, remarks |
| | Type fields (Department, Project / machine, Maintenance work order, Machine / asset, Service request, NCR, Inspection lot, Vendor, Process, Customer, Purpose, Returnable, Expected return date, Delivery challan no., Vehicle / courier no., Transporter, LR no., Site address, Scrap buyer, Destructive test) | | Per type | See the rules table below | Fields a type does not list are cleared on save |
| Material Return | Source, Store, Lines (Item, Quantity, Condition), Remarks | | Yes | Issue source: same store, capped quantity | |
| Stock Transfer | From store, To store, Date, Reason, Lines (item, quantity, batch, from bin, serials) | | Yes | Stores differ; destination active; availability | Dispatch adds vehicle, transporter, driver name and phone, e-way bill, transfer rate |
| Stock Adjustment | Store, Date, Reason, Approver, Lines (item, actual quantity, remarks) | | Yes | Approver holds Adjustments > Approve; not self; no duplicate item | Existing quantity is read by the server |
| Physical Count | Store, Bin (optional), Category or chosen items, Blind | | Store | Nothing to count is refused; one open count per item and store | |
| Reservation | Item, Store, Quantity, purpose | | Yes | Available stock must cover it | Excel line import: item_code, quantity, remarks |
| Before-PO receipt | Vendor (or typed name), Store, Received date, Delivery challan no. and date, Vendor invoice no. and date, Manual PO no. and date, Lines (item, quantity, rate, name on invoice) | | Vendor, Store, lines | Dates not after received date; no duplicate item | Typed vendor name creates a vendor with name only for Procurement to complete |
| GRN | PO, received quantities, batch / heat rows, serials, bin, attachments | | | Batch split equals received | Recorded through the goods-receipt API |

Issue type rules (from `issue_forms.py`): Production (project optional); Maintenance (work order or asset); Project / Site (project, challan required; return date when returnable); General / Office (department); Rework (NCR or work order no.); Testing (inspection lot or NCR, destructive yes or no); Job Work / Subcontracting (vendor, process, expected return date, challan); Scrap / Disposal (remarks with reason; challan when a buyer is named); Customer Sample / Trial (customer, purpose, returnable, challan); Dispatch to customer (project unless a Sales Order is named, challan); Service / Spares to site (service request, challan).

### 1.2 Imports (Excel, CSV)
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| Items | Item Master > Import, CSV template `item_master_import_template.csv`; CSV or Excel accepted | item_type, category, subcategory, item_name, one "Name at <unit>" column per store unit, uom, technical_specification, lead_time_days, legacy_code, part_code, hsn_sac_code, gst_rate, preferred_vendor, standard_cost, min_order_qty, reorder_level | A row whose name and specification both match an existing item or an earlier row is not saved and is listed as existing. An item_code column is ignored. Legacy code must be unique | 5,000 rows | Items > Import |
| Opening stock | Stock import template `opening_stock_import_template.csv` | item_code, warehouse, quantity, rate, batch_number, reference_number, transaction_date, remarks | None; all rows or none; each row needs reference and remark; no future date | 5,000 rows | Adjustments > Create |
| Issue lines | `material_issue_lines_template.xlsx` | item_code, quantity, batch_number, remarks | Per issue | | Issues > Create |
| Reservation lines | `stock_reservation_lines_template.xlsx` | item_code, quantity, remarks | Per reservation | | Reservations > Create |
| Job-work processed outputs | Template on the Job Work receipt | verify: columns | | | Job work receipts grant |
A unit, category or subcategory in an item file that is not yet a master value is created from the file and reported as new. Accepted dates in the opening stock file: YYYY-MM-DD, DD-MM-YYYY, DD/MM/YYYY.

### 1.3 Uploads
| Upload | Allowed | Size | Stored in | Who views |
|---|---|---|---|---|
| Item photo | JPG, PNG, WEBP | 5 MB | SharePoint, served by the app | Users with Item Master view |
| Before-PO receipt attachments | verify: types and size | | SharePoint | Users with GRN view and scope |
| GRN attachments, mill test certificates | verify: types and size | | SharePoint | Users with GRN view and scope |

## 2. Outputs
### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Stock Transfer Note (delivery challan or tax invoice layout between plants) | A transfer from Approved on | Transfer number, revision per stage | Transfers view; Save & Edit in Word needs Transfers > Edit; PDF also offered |
| Job-work challan | A job-work issue | Issue number | Issues > Job work |
| Material issue slip | An issue (`print-slip`) | Issue number | Issues view / print. verify: Word or PDF |
| Registers: inward register, outward register, issue register, bin inventory register | Ledger and documents | none | print grants on GRN, Issues, Bins. verify: format |

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Stock export (Excel, sheets Balances and Movements) | Balances: Item Code, Item Name, Category, Subcategory, Store, UOM, On Hand, Reserved, Available, Quarantine. Movements: Date, Item, Store, Type, Quantity, UOM, Vendor, Batch, Reference, Remarks, By | Search, Store, Category, Subcategory | Stock > Export |
| Movements export | Ledger columns including rate and value when allowed | Store, item, type, date, posted by | Movements > Export |
| Stock on a date (screen and Excel) | Per item and store: opening, receipts, issues, closing, rate, value | To-date, from-date, store, item | Stock > Stock on a date (view, export) |
| Item export (Excel) | Same columns as the import template | Item filters | Items > Export |
| Reorder list | Item, plant, on hand, reserved, available, on order (with PR/PO numbers), projected, levels, suggested quantity | Category, plant, due only | Stock > Reorder tab |
| Bin stock export | Stock per bin | Store, bin | Bins view |
| Job work: challans, stock with vendors, ITC-04 | Challan, vendor, item, quantity, process | Vendor, period | Issues > Job work |

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Adjustment, transfer, count or return awaiting approval | Approvers | Bell and Teams | Number, store, line count, link to the document |
| Decision on adjustment, transfer approved, dispatched, received | Creator, receiving manager | Bell | Result and reason |
| Stock at reorder level | Role subscribers | Bell | Item, store, level; suggests a PR or transfer |
| Material into Blocked stock | Role subscribers | Bell | Item, quantity, store; how to clear |
Approval emails with Approve and Reject links belong to the approval engine (owner decision 2026-10-27); see [notification events](../../12-reference/notification-events.md).

## 3. Data flow
```mermaid
flowchart LR
  I[Forms and imports] --> V[Server checks: tick, data scope, rules]
  V --> L[post_stock_transaction]
  L --> LG[(Ledger: store_stock_transactions)]
  L --> BL[(Balances and valuation)]
  LG --> O[Movements, Stock on a date, exports, registers]
  BL --> S[Stock page, Reorder, reports]
```
Figure 1: Every input reaches stock only through the ledger call. Outputs are read from the ledger and balances.

## Open points
- verify: columns and template of the job-work output import.
- verify: formats (Word or PDF) of the issue slip and the registers; upload types and size limits for GRN, Before-PO and mill certificates.
- verify: Item export permission label (the Role editor lists Export on Item Master).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API reference](../../12-reference/api/store.md) · [Database reference](../../12-reference/database/store.md) · [Permissions](../../12-reference/permissions.md)
