---
doc_id: ERP-IO-SVC-001
title: Service and Commissioning: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Service and Commissioning: inputs and outputs

## 1. Inputs
### 1.1 Forms
Forms use the standard popup or page form style. Page links use signed record references.

| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Add New Project (machine form, button "Create project") | Project name | text | Yes | Not blank | On the Machine Identity tab |
| | Serial No. | text | Yes | PEW-<number>, repeat as PEW-40-A or PEW-40-1; unique; upper-cased | Becomes the project number too |
| | Client company | text | Yes | Not blank | Client & Site tab. Can be filled from a CRM customer |
| | Customer PO number | text | Yes | Max 100 characters | Timeline & Warranty tab; copied to the project |
| | Client email, operator email | text | No | Email format | `validate_email_format` |
| | Client GST | text | No | GST format | `validate_gst_format` |
| | Year of manufacture | text | No | Financial-year format, for example 2025-26 | |
| | Operational Status | choice | Yes (default Active) | Active, Under Service, Standby, Inactive, Decommissioned, Cancel; a role may offer fewer | Role visibility rule |
| | Warranty start, end, extended warranty end | date | No | Start not after end; extended end not before end | |
| | Third-party inspection required, inspection agency | tick, choice | No | Agency from the Quality master | Store dispatch rule uses it |
| | Documents | files | No | Private or shared per file | Stored in SharePoint |
| Service request | Machine | choice | Yes | Approved, live, serviceable machine | |
| | Issue title | text | Yes | | |
| | Service type | choice | Yes | One of six; a role may offer fewer | |
| | Priority | choice | Yes (default Standard) | Standard or Urgent | Sets the SLA hours |
| | Status at creation | choice | No (Open) | Only the opening statuses | |
| | Reported by name, phone, email | text | No | Email gets the client mails | |
| | Assigned engineer | choice | No (creator) | Active, has Service access | |
| | Expected attend and completion dates | date | No | | |
| | Chargeable and reason | tick, text | No | A choice different from the default needs a reason | Audited |
| SR edit | Actual attended, actual completed | date | Needed to close | | "Edit execution dates" |
| | Failure mode, root cause, Corrective Action, preventive actions | text | Corrective Action needed to approve a closure | | Diagnostics & RCA tab |
| | Customer feedback, satisfaction, sign-off name and date | text, number, date | No | | |
| | Costs, tax, payment status | number, choice | No | Not negative; costs come from visits once visits exist; hidden without the Charges feature | |
| Material Request | Item (Item Master), quantity | choice, number | Yes | Quantity above 0; same item merged | Free stock shown live |
| | Required-by date, priority, remarks | date, choice, text | No | | |
| Issue spare | Store, quantity, challan no., vehicle no., site address, date | | Challan and quantity | Challan max 50 characters; date not in future | Needs Store > Material Issues > Create |
| Visit | Visit date, engineer, arrival, departure or site hours, travel hours, km, travel, stay, misc cost, work done, customer representative | | Date, hours, work done, representative | Hours above 0 and at most 24; travel hours at most 48; no negative cost; no future date | One visit per day for multi-day jobs |
| Letter | Type, date, recipient, subject, body, signatory | | | Type cannot change after creation | Default signatory a Partner |

### 1.2 Imports (Excel, CSV)
Both imports accept .xlsx or .csv, at most 5,000 rows, header in row 1. Errors name the row and column. The importer gets one bell summary.

| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| Machines (All Projects > Import) | `machines_import_template.csv` (download from the dialog) | Serial Number, Machine Type, Model Name, Engine Number, Chassis Number, Application Type, Status, Year of Manufacture, Software Version, PO Number and Date, Delivery Date, Commissioning Date, Handover Date, Client Company, Client Name, Designation, Email, Phone, Phone Alt, Address, GST, Site Name, Location, State, Pincode, Country, Zone, Is Export, Warranty Start and End, Warranty Override, Extended Warranty and End, AMC Status and End Date, Operator Name, Phone, Email, Qualification, Specifications, Installed Options, Notes, Tech Notes, Warranty Terms | Serial is the machine: a row whose serial matches an existing machine (live or in the Recycle Bin, ignoring case and spaces) or an earlier row of the file is not saved and comes back under "existing". A new serial whose engine or chassis number belongs to another machine is an error naming that machine. | 5,000 rows; not available to a role that limits Operational Status | All Projects > Import and Create ticks |
| Service requests (Service Requests > Import) | `service_requests_import_template.csv` | Machine Serial Number, Old SR Number, Issue Title, Issue Description, Service Type, Priority, Status, Issue Category, Sub Category, Failure Mode, Reported Date and by, Assigned To, expected and actual dates, Closed Date, durations, Root Cause, Corrective Action, Preventive Actions, Service Report Notes, customer feedback and sign-off, costs, Tax Percentage, Payment Status, Invoice Number | Same SR when its Old SR Number was imported before, or the same machine has an SR with the same issue title reported on the same date (live or recycled), or it repeats an earlier row. Duplicates are not saved and come back under "existing". SR numbers are always new app numbers. | 5,000 rows; no client or team emails on imported SRs | Service Requests > Import and Create ticks |

Imported machines get stage Delivered when no project is linked (past machines). Machine imports skip emails.

### 1.3 Uploads
Machine documents, SR attachments, material photos (images only) and visit report files go to SharePoint through the backend. If SharePoint is not configured the message is "File storage (SharePoint) is not configured ... Ask IT". Size limit: verify. Machine files can be private or shared per user, department or designation. SR attachments need the Attachments feature.

## 2. Outputs
### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Delivery Cover Letter, Delivery Confirmation, Guarantee Certificate, general letter | Machine data and the letter fields on the company letterhead | `<serial>/LTR/NNN`, revision on every content edit | Machine page letters feature (view, create, print) |
| Visit service report | Visit and SR data | Visit revision | Visits feature (print) |
| Final project report | Projects module | | See the projects documents |

Letters and visit reports are managed Word documents: users open them in Word, edit and save; the Word file is the document of record. The PDF is a secondary copy (letters: `file?format=pdf|docx`; visit: `report.pdf`).

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Machines Excel (All Projects > Export) | Same columns as the import sheet (an exported sheet imports as it is) | Same as the list page, plus date field and selected ids | All Projects > Export |
| Service requests Excel (Service Requests > Export) | SR registry columns; money columns need the Charges feature | Same as the list page, date range | Service Requests > Export |
| Reports tab | Computed from service requests: counts and performance tables; people and performance figures need the "People & performance" feature | Date, status, engineer | Reports > View, Export |
| Service request audit, machine audit | Field, old value, new value, who, when | | Audit trail feature |

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| SR created | Reported-by email; team mailbox | Email (Graph) | SR number, machine, issue |
| SR closed | Reported-by email; team mailbox | Email, once | Closure summary |
| Resend client email | Reported-by email | Email | Needs the Reported-by email, else "No client email on this service request - add the Reported-by email on the Edit page first." |
| PR raised from SR | Purchase mailbox | Email | PR number and lines |
| Machine registered | Role subscribers | Bell (per Service Settings rules) | Serial, client, site |
| Other events | See [notification events](../../12-reference/notification-events.md), group erp | Bell, Teams | |

Mail configuration test: admin only, error text names the missing setting (sender mailbox, Microsoft Graph sign-in).

## 3. Data flow
```mermaid
flowchart LR
  F[Machine form / Import] --> M[(erp_projects)]
  P[Project stage] --> M
  M --> S[Service request]
  S --> V[Visits]
  S --> MR[Material Request]
  MR --> ST[Store spare + issue]
  MR --> PR[Purchase requisition]
  V --> D[Service report Word / PDF]
  S --> E[Emails and bell]
```
Figure 1: Inputs to outputs. The machine takes its stage from the project; SR spares split to Store or Purchase.

## Open points
- verify: upload size limit for machine and SR files.
- verify: export column list for service requests and the Reports tab content.
- verify: the letter print wording "Original for recipient / Duplicate for supplier" (taken from the earlier overview).
- verify: machine export date fields and selected-ids option names in `EXPORT_DATE_FIELDS`.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API: erp](../../12-reference/api/erp.md) · [Database: erp](../../12-reference/database/erp.md)
