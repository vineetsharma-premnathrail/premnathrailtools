---
doc_id: ERP-IO-RPT-001
title: Reports and documents: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-26
review_cycle: Monthly
---

# Reports and documents: inputs and outputs

## 1. Inputs

### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Word menu | action (create, edit, download) | click | n/a | Needs the adapter's grants | `regenerate` flag exists on the API only |
| Report screen | Period preset or From / To dates | choice, date | no | Valid dates | Defaults per report (for example this financial year) |
| Report screen | Date to use | choice | no | One of the dataset's date fields, or none | |
| Report screen | Compare | choice | no | Earlier period or previous year; off when no date field | |
| Report screen | Filters | multi-select, user, entity, text, number, yes/no | no | Allowed keys only (422 lists them); people and money filters need the matching switch | Some filters are locked by the report |
| Report screen | Search | text | no | Detail level | |
| Report screen | Summary or Detail, group by, measures | choice | no | Only those the user may see | |
| Export sheet | Sheets (summary, detail), more reports | choice | no | At most 50,000 detail records | |

### 1.2 Imports (Excel, CSV, ZIP)
None. This module has no import.

### 1.3 Uploads
| Upload | Allowed content | Limit | Stored | Who can view |
|---|---|---|---|---|
| Any attachment through `upload_file_to_sharepoint` | Files whose byte signature matches the extension | 2 GB; simple upload up to 4 MB, chunks of 10 MB above | SharePoint under the root folder (`SHAREPOINT_FOLDER`, default `ERP-media`) and the area folder | Holders of the owning tab's document feature |
| Revised Word copy (API) | `.docx` (ZIP signature) | 25 MB | Replaces content of the same SharePoint file as a new version | Edit grant of the document type |

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Quotation (`crm_quotation`) | Quotation lines and terms of the inquiry or tender | Quotation number with revision, for example "Quotation QT-...-r1" | `crm:inquiries_tenders.quotations` view / edit |
| Minutes of meeting (`crm_activity_mom`) | The activity (meeting) record | Activity | CRM module and record rules |
| Project letter (`erp_project_letter`) | Project data, letter text from the letter dialog | Letter number | `projects:all_projects.letters` view / edit |
| Service visit report (`erp_service_visit_report`) | Visit and service request | Visit | `erp:service_requests.visits` view / edit |
| Reminder letter (`accounts_dunning_letter`) | Collection reminder | Reminder-<letter number> | `accounts:collections.dunning` view / edit |
| Purchase order (`p2p_purchase_order`) | PO | PO number | Procurement module and record rules |
| RRV handover certificate (`production_rrv_handover`) | RRV build | Build | `production:rrv_builds.handover` print / edit |
| Work permit (`maintenance_work_permit`) | Work order permit | Permit | `maintenance:work_orders.permits` print / edit |
| Inspection report, test certificate, deviation approval, 8D report (`quality_*`) | Lot, NCR or CAPA | Record number | Quality tab of the kind (Inspection Lots, NCR, CAPA) |
| Job work challan, stock transfer note (`store_*`) | Store document | Document number | Store module and record rules |
| Statutory register, Safety form 18 (`hr_*`) | HR register or safety record | Record | HR module |
| Project closure report (`pm_project_closure_report`) | Project closure data | Project | Projects module |
| Technical offer request (`crm_tor_*`) | Legacy drafts only (no new ones since 2026-10-30) | TOR-... | `crm:inquiries_tenders.send_tor` view / create |
All are Word documents on the company letterhead (`utils/docx_letterhead.py`); file name is a safe form of the title. Menu names: Create in Word, Edit in Word, Download .docx. PDF comes from the record's Download PDF.

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Service reports: Overview, Engineers, Pending & Ageing, Timing, Customers & Machines, Billing, Visits (dashboard pages) | Defined per dataset (service request, pending service request, visit) | Period, date field, slicers, search | `erp:reports` view; export needs `erp:reports` export; Billing needs the money switch; Engineers needs People & performance |
| CRM: Leads (inquiries), Quotations explorers and CRM dashboard | Any column of the dataset, with default columns | Period (default this financial year), filters, search | `crm:reports` view / export (verify: tab id) |
| Excel workbook | Head sheet (company, module, user, generated time IST, scope, filters, definitions), summary sheet, detail sheet | As the report | Export action; file name from module, report and dates |
Number format: money in rupees, ratios shown as percent. Export cap 50,000 records.

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| None from this module | | | Delivery channels belong to Platform |

## 3. Data flow
```mermaid
flowchart LR
  REC[Record] --> B[Word builder + letterhead]
  B --> SP[(SharePoint)]
  SP --> W[Word Online edits]
  W --> SP
  SP --> PDF[PDF render]
  DS[Datasets in code] --> ENG[Report engine + data scope]
  ENG --> UI[Report screen]
  ENG --> XL[Excel workbook + audit row]
```
Figure 1: Inputs are records and datasets; processing is the Word builder, SharePoint versioning and the report engine; outputs are Word and PDF files, report screens and Excel workbooks.

## Open points
- verify: tab ids `crm:reports` and `erp:reports` (reports are tab-gated by `ReportDef.tab`).
- verify: columns of each dataset (listed in `erp/reporting.py` and `crm/reporting.py`, not copied here).
- verify: the document numbering of types marked "Record" or "Visit".

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [Permissions](../../12-reference/permissions.md) · [SharePoint](../../05-integration/sharepoint.md) · [Platform inputs and outputs](../platform/io.md)
