---
doc_id: ERP-IO-DSN-001
title: Design: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Design: inputs and outputs

## 1. Inputs

### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| New document | Title | Text | Yes | 2 to 255 characters | |
| New document | Document type | Choice | Yes | GA Drawing, Part Drawing, Assembly Drawing, Schematic, Specification, Calculation, Datasheet, Procedure, Manual, BOM, Wiring Diagram, Harness Drawing, Hydraulic Circuit, Pneumatic Circuit, Panel Layout, Other | Fixed after creation (sets the number prefix) |
| New document | Discipline | Choice | Yes | mechanical, electrical, hydraulic, pneumatic, structural, civil, instrumentation, general | |
| New document | Description | Text | No | Up to 4000 | |
| New document | Project, machine, Item Master part, department, design request | Pickers | No | Must exist | Item link is by id |
| New document | Customer, "customer approval required" | Picker, tick | No | Tick makes release wait for the customer | |
| New document | Standard, legacy number | Picker, text | No | Legacy number up to 100 | Legacy number is the number the drawing had before the register |
| New document | Owner | Picker | No | Defaults to the creator; role "Assign to" rule | |
| New document (R0 sign-off) | Checker, approver, change summary | Pickers, text | Checker and approver before submit | Summary up to 4000; mandatory from R1 | |
| Revision files | Files, role | Files, choice | At least one before submit | Role: primary, native, supporting; duplicate file name refused | Draft only |
| Submit | Checker, approver, comment | Pickers, text | Yes, yes, no | Four-eyes and role rules | |
| Check | Decision, comment, checklist answers (OK, Not OK, N/A, remark) | Choice, text | Comment on return | Every item answered to pass; none Not OK | |
| Approve | Decision, comment | Choice, text | Comment on return | | |
| New revision | Change summary, optional ECN | Text, picker | Summary yes | ECN must be approved and list the document | |
| Obsolete | Reason | Text | Yes | 3 to 4000 | |
| New BOM | Product (active Item Master item), title, description, drawing, project, machine, owner, checker, approver | Pickers, text | Product and title | Title 2 to 255 | Can copy lines from another BOM |
| BOM line | Item (by code), or new item name and specification, quantity, unit, drawing, make or buy, remarks, position | Picker, text, number | Item or new item name; quantity | Quantity above 0; unit up to 20; new item name up to 255 | New item blocks release |
| Raise ECR | Title, source, urgency, reason, proposed change, NCR, CAPA, source reference, project, machine, affected items | Text, choices, pickers | Title, reason, proposed change, at least one item | Title 3 to 255; text 3 to 8000; items released only, each exactly one of drawing or BOM, no duplicates | Urgency: low, normal, high, critical |
| Impact check | Summary, stock, open orders, cost, delivery days, board | Text, number, pickers | Summary | Board defaults to Settings; members must be active Design users | Cost needs the cost impact feature |
| Vote | Vote, comment | Choice, text | Vote | Comment mandatory unless Approve | |
| Decide ECR | Decision, comment | Choice, text | Decision | Comment mandatory unless Approved; every board member must have voted | |
| Create ECN | Target date, effectivity (immediate, date, serial, next order, project), date or serial, note, stock and WIP disposition (use up, rework, scrap, not applicable), note | Choices, date, text | Effectivity | Date format YYYY-MM-DD; date, serial or project needed for those types | |
| New ECN without ECR | Title, reason, priority, description, impact, target date, approver, affected documents and BOMs | Text, choices, pickers | Title, approver, items before submit | Reason: design improvement, customer request, manufacturing issue, quality issue, cost reduction, safety, regulatory, other; priority Standard or Urgent; approver is not the raiser | |
| Acknowledge ECN | Department, remarks | Choice, text | Department | Production, purchase, store, quality, project | |
| New customer submission | Customer (CRM) or name, contact, email, project, machine, cover note, drawing revisions | Picker, text | Customer, at least one drawing before Send | Cover note up to 8000 | Revisions approved internally only |
| Send submission | Sent date | Date | Yes | Not in the future | |
| Record response | Response date, remarks, verdict per drawing and comment | Date, text, choice | Date, at least one verdict | Not in the future, not before the sent date; Approved, Approved with comments, Rejected | Comment mandatory for the last two |
| Customer comment action | Drawing, comment, assignee | Picker, text | Comment | Close with a resolution | |
| Customer letter | File | File | No | | Attach after sending |
| Raise design request | Title, source (BD, project, R&D, internal), CRM inquiry or tender, customer, project, WBS, requirement, priority, due date, lead designer | Text, choices, pickers | Title, requirement | Title 3 to 255; requirement 5 to 20000; WBS must belong to the project | |
| Request actions | Accept, start, hold, resume, complete, cancel, reopen, waiting on, revise requirement | Buttons | Reason for hold, cancel, reopen; note for waiting on requester | Accept needs a lead designer | |
| Library: standard | Body, code, title, version, current, remarks, file | Choice, text, file | Body, code, title | Code plus version unique | |
| Library: standard part | Item, drawing, standard, discipline, notes | Pickers | Item | One entry per item | |
| Library: approved make | Item, make, part number, status, remarks | Picker, text, choice | Item, make | Status: approved, provisional, withdrawn; one entry per make and item | |
| Library: template | Kind, name, description, file | Choice, text, file | Kind, name, file | Kinds: title block, drawing sheet, BOM sheet, specification, transmittal, ECN notice, other | |
| Library: checklist | Name, document type or BOM, discipline, items | Text, choice | Name, at least one item | One active per type and discipline; item up to 500 characters | |
| Settings | Team, change board, ECN acknowledgers, default approver, customer response days, review overdue days | Pickers, numbers | No | At least one head; active users with the Design app | |

### 1.2 Imports (Excel, CSV, ZIP)
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| BOM lines (into the New BOM or draft revision form; nothing is saved until the form is saved) | Excel template from "download template" (`GET /design/boms/import-lines/template`) | `item_code` (or `new_item_name` for new items) plus the line fields | Duplicate positions are refused ("Two lines use position n") | 1000 lines per BOM level; errors listed per row | Design app users who can edit the BOM |

verify: exact column names beyond `item_code` and `new_item_name` were not read from the template builder.

### 1.3 Uploads
| Upload | Allowed content | Limit | Stored in | Who can view |
|---|---|---|---|---|
| Revision files (primary, native, supporting) | PDF, images, CAD, Office, zip (CAD extensions registered for SharePoint) | verify: no size limit in `routes/revisions.py` | SharePoint `Design-media/<document number>/<revision>/` | Released revisions: any Design user in scope; unreleased: Design team only |
| Standard file | Any file | verify | SharePoint | Library viewers |
| Template file | Any file | verify | SharePoint | Design app users |
| Customer letter | Any file | verify | SharePoint | Submission viewers |

PDF and common images open in the browser; every other type downloads. A missing SharePoint site returns 503 and asks to contact IT.

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
Design does not generate business documents. The controlled files are uploaded by engineers (PDF print, native CAD, supporting). The only generated outputs are CSV sheets below. The library holds templates (title block, drawing sheet, BOM sheet, transmittal, ECN notice) that engineers download and fill in; whether those are Word files is up to the template that is uploaded.

| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Controlled revision files | Uploaded by the author | `<TYPE>-YYYY-NNNN` plus revision label | Author, owner, admin while the revision is a draft |
| Customer transmittal | The submission record (TRN) | `TRN-YYYY-NNNN`; the letter is an attachment | Design team prepares; head sends |

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Document register | Number, title, type, discipline, customer, controlled revision, work in progress, owner, status | Status, revision status, type, discipline, project, item, owner, search | `design:documents:view` |
| Master Document List (CSV) | Every controlled document and its current revision | Status, document type | `design:reports:export` |
| Register summary | Counts by type, discipline, status; releases by month (12 months); average cycle days; average returns per release | none | `design:reports:view` |
| Revision history, change register, customer approvals, first-time-right, milestone status, workload | See the API reference | per report | `design:reports:view` |
| BOM export (CSV) | Multi-level BOM sheet | Revision | `boms.explosion` export |
| BOM explosion | Level, path, item, quantity per level and total, drawing | Revision | `boms.explosion` view |
| Where used | BOMs and projects using an item or drawing | Item or drawing | `where_used` feature |
| ECR register | Number, title, source, urgency, items, raised by, votes, days open, ECN | Status, source, mine, search | `design:change_notices:view` |
| My Work | Per kind with days waiting | none | `design:tasks:view` |

### 2.3 Notifications and emails
See [workflows](workflows.md), section 9, and [notification events](../../12-reference/notification-events.md).
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Submitted for check | Checker | Bell, Teams | Reference, title, author |
| Check passed | Approver | Bell, Teams | "Design approval needed" |
| Return, recall, release, supersede | Author, checker, owner | Bell | Reference and comment |
| ECR board vote needed | Board | Bell, Teams | Reference, title |
| ECN released | Acknowledgers or department users | Bell, Teams | New revisions, effectivity, disposition |
| Reminders | Waiting person | Bell, Teams | Daily, weekly or after the Settings days |

Approval emails with Approve and Reject links come from the central approval engine, not from Design routes. verify: the engine email content for Design types.

## 3. Data flow
```mermaid
flowchart LR
  REQ[Design request, ECR, customer comment] --> DWG[Drawing revision]
  DWG --> FILES[(SharePoint Design-media)]
  DWG --> REL[Released revision]
  REL --> BOM[BOM lines by item id]
  BOM --> OUT[Store, Purchase, Production notices, CSV export]
  REL --> SUB[Customer submission]
  ECN[ECN release] --> PROD[Production BOM draft and work order flags]
```
Figure 1: Design data flow. Files stay in SharePoint; released drawings and BOMs feed Store, Purchase and Production by notice and CSV export; an ECN release asks Production to update its BOM.

## Open points
- verify: file size limits for revision, standard, template and letter uploads (none found in the Design routes).
- verify: BOM import template columns and the Word or Excel nature of library templates.
- verify: exact column list of the Document Register under role visibility (Type, Discipline, Customer, Controlled Rev, Work in Progress, Owner are the hideable ones).
- verify: no Word-first generated documents exist in Design; confirm with the owner whether the customer transmittal letter should be generated as a managed Word document.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API: design](../../12-reference/api/design.md) · [Database: design](../../12-reference/database/design.md)
