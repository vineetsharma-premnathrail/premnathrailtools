---
doc_id: ERP-MOD-RPT-001
title: Reports and documents: overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Reports and documents: overview

## 1. Purpose and place in the business flow
Reports and documents is a cross-cutting service, not a step of the core flow (Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance). It gives every step three things:

1. **Word documents of record.** The system builds a document (quotation, minutes of meeting, purchase order, handover certificate, inspection report and others) on the company letterhead in SharePoint, people edit it in Word Online, and the latest Word version is the document of record. PDF is made from it on demand and is secondary.
2. **SharePoint storage.** Attachments and generated files live in the company SharePoint site; the portal checks every upload and controls who may open it.
3. **A shared reporting framework.** A module describes its datasets and reports once in code; the portal runs them with period, compare, filters, search, drill-down, charts and a designed Excel export, always limited by the viewer's permission and data scope.

There is no separate "Documents" or "Reports" app or screen. Both services appear inside the module that owns the record or the data (a Word menu on a record page; a Reports tab in the module). The earlier plan for a Documents register, a management dashboard and scheduled report e-mails was not built; see [plan.md](plan.md) (Deprecated).

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Managed Word documents for 19 registered record types (section 6) | A cross-module register of all documents, controlled documents (SOPs, policies) |
| Create in Word, Edit in Word, Download .docx, What was edited in Word, History, stale check | PDF as frozen copy (PDF is always rendered from the latest Word version) |
| SharePoint upload, download, preview, versions, edit access | A SharePoint document library UI of its own |
| Reporting framework with CRM and Service (ERP) reports and dashboards | A report builder or admin-defined reports (owner decision: coded, not configurable) |
| Excel export of framework reports (cap 50,000 records) | Scheduled report e-mails, management MIS dashboard (not built) |
| Notifications as a delivery service (documented in Platform) | Report-specific notifications (none exist) |
| Reports of other modules that keep their own pages (see section 9) | Their report content (documented in each module) |

## 3. Screens and navigation
| Tab / screen | Purpose | Main actions |
|---|---|---|
| Word document button on a record page (`ManagedDocumentPanel`) | Shows the state of the record's Word document | First time: **Create in Word**. After that a menu named "Word document · v<version>": **Edit in Word**, **Rebuild from current revision & edit** (when the record changed after the draft), **Download .docx**, **What was edited in Word**, **History (n versions)**, plus record-specific entries such as Download PDF |
| Letter editor dialog (Projects letters) and Quality record document | Same Word flow inside a dialog | Button **Save & Edit in Word** (saves the dialog data first, then opens Word) |
| Service > Reports (`/dashboard/erp/reports`) | Service request reports and the Service dashboard | Pick a report chip, Summary or Detail, period, Compare, filters, **Export to Excel**, **Reset this report** |
| CRM > Reports (`/dashboard/crm/reports`) | Leads (inquiries) and Quotations explorers and the CRM dashboard | Same as above |
| Drill-down sheet | Opens the records behind a number | Open full report |

The Reports tab of each module is a permission tab (`<module>:reports`); see [Permissions](../../12-reference/permissions.md).

## 4. Roles and access
| Role / grant | Can do | Data scope |
|---|---|---|
| Any user with the module and the record's document view grant | Open, download .docx, see history and changes | Record must be in their data scope (checked in the record loader) |
| User with the document edit grant (for example `crm:inquiries_tenders.quotations:edit`) | Create, edit in Word, rebuild | Same |
| Holder of `<module>:reports:view` | Run reports of that module | Rows limited by `apply_scope`; money columns need the module's money switch; per-person figures need `<module>:reports.management:view` (explicit only) |
| Holder of `<module>:reports:export` | Export to Excel | Same as the report run |
| Admin | All tabs; Approve and Reject excluded as everywhere | Whole organization |

Document grants per type (from the code): quotation `crm:inquiries_tenders.quotations` view and edit; technical offer (legacy) `crm:inquiries_tenders.send_tor` view and create; project letter `projects:all_projects.letters` view and edit; service visit report `erp:service_requests.visits` view and edit; maintenance permit `maintenance:work_orders.permits` print and edit; RRV handover `production:rrv_builds.handover` print and edit; reminder letter `accounts:collections.dunning` view and edit. Other types have no extra grant: module access and the record's own rules decide.

## 5. Approvals
None of its own. A document of record is not approved here; where a document is approved (quotation, quality records) the owning module's approval type does it. See [Approval types](../../12-reference/approval-types.md).

## 6. Data
| Table | Purpose |
|---|---|
| `managed_documents` | One row per generated Word file: `entity_type`, `entity_id`, `source_revision`, `title`, SharePoint item id, path, Word Online link, creator. Older rows for the same record stay as history; the newest row is active. |
| `managed_document_events` | Portal actions: `generated`, `regenerated`, `uploaded`, `edit_access`, with the real user, because SharePoint attributes portal writes to the app |

Registered document types (entity type, module, document). Source: `managed_documents.register` calls.
| Entity type | Module | Document |
|---|---|---|
| `crm_quotation` | CRM | Quotation |
| `crm_activity_mom` | CRM | Minutes of meeting |
| `crm_tor_inquiry`, `crm_tor_tender` | CRM | Technical offer request, kept only for drafts made before 2026-10-30 |
| `erp_project_letter` | Projects | Project letter |
| `erp_service_visit_report` | Service | Service visit report |
| `hr_statutory_register` | HR | Statutory register |
| `hr_safety_form18` | HR | Safety form 18 |
| `maintenance_work_permit` | Maintenance | Work permit |
| `p2p_purchase_order` | Procurement | Purchase order |
| `pm_project_closure_report` | Projects | Project closure report |
| `production_rrv_handover` | Production | RRV handover certificate |
| `quality_inspection_report`, `quality_test_certificate`, `quality_deviation_approval`, `quality_8d_report` | Quality | Inspection report, test certificate, deviation approval, 8D report |
| `store_job_work_challan` | Store | Job work challan |
| `store_stock_transfer_note` | Store | Stock transfer note |
| `accounts_dunning_letter` | Finance | Reminder letter |
Count: 19 entity types in the table (the technical offer pair and the four Quality kinds are counted one by one). verify: the count at run time (`_ADAPTERS`); types registered inside a loop or function (CRM technical offer, Quality, some HR and Store ones) register when their module loads.

Numbering: documents carry the record's number (for example the quotation or inquiry number) in title and file name; no series of their own.

## 7. Interfaces
- API: generic routes `/api/v1/managed-documents/{entity_type}/{entity_id}` (state, create, changes, edit, docx, upload) in [API main](../../12-reference/api/main.md); framework routes `/api/v1/reports/{module}` (catalogue, run, filter options, dashboard, export) in [platform-core](../../12-reference/api/platform-core.md). verify: which generated file lists the reports router.
- SharePoint through Microsoft Graph (`utils/sharepoint.py`): [SharePoint](../../05-integration/sharepoint.md), [Graph](../../05-integration/microsoft-graph.md).
- Word comparison and letterhead: `utils/docx_diff.py`, `utils/docx_letterhead.py`, `utils/document_merge.py`.
- Notifications: [Platform workflows](../platform/workflows.md) section 3 and [events](../../12-reference/notification-events.md). Generating or editing a document raises no notification of its own. verify: no `register_direct` entry names a managed document.
- Scheduled jobs: none (see [jobs](../../12-reference/scheduled-jobs.md)).

## 8. Settings (gear icon)
| Switch | Default | Effect |
|---|---|---|
| `SHAREPOINT_SITE_ID` (server environment) | empty | Empty gives 503 "SharePoint is not configured on this server (SHAREPOINT_SITE_ID is empty), so editable documents can't be stored. Ask an admin to set it." |
| `SHAREPOINT_FOLDER` (server environment) | `ERP-media` | Root folder of every stored file |
No gear settings of its own. Report permissions are role grants (Reports tab and its features).

## 9. Known limits and deferred items
- Reports of the other modules were built before the framework and keep their own pages and endpoints (Production, Quality, Maintenance, Design, Finance, Procurement MIS, HR attendance). Only CRM and Service use the framework (`core/reporting/providers.py` lists `erp` and `crm`). verify: current report pages of each module in their own documents.
- Upload of a revised copy and Regenerate still exist as API options but the Word panel no longer offers them (comment in `ManagedDocumentPanel.tsx`, 2026-10-19); people edit in Word Online.
- Edits made in Word Online show only in SharePoint version history, not as portal events.
- A document is stale when its record revision moved on; the portal flags it and offers a rebuild, it never rebuilds silently.
- No register of all documents across modules exists, so "every test certificate issued in August" is a per-module question today.

## Open points
- verify: the 19-type count and any type registered lazily.
- verify: that the guided tours mention Word buttons by the labels shown in section 3 (the label "Save & Edit in Word" is used in the letter dialog and Quality documents, while the panel menu says "Edit in Word").
- Owner decision needed: build the Documents register and management dashboard from the old plan, or drop them.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md) · [Old plan (Deprecated)](plan.md)
- [Platform overview](../platform/overview.md) · [SharePoint integration](../../05-integration/sharepoint.md) · [ADR 0004 signed document share links](../../11-decisions/0004-signed-document-share-links.md)
- [Permissions](../../12-reference/permissions.md) · [Notification events](../../12-reference/notification-events.md)
