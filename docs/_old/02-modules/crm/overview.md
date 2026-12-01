---
doc_id: ERP-MOD-CRM-001
title: CRM: overview
category: Module
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-25
review_cycle: Monthly
---

# CRM: overview

This document replaces the 2026-08-29 version of the CRM overview (version 1, written before the 2026-10 to 2026-11 changes). The retired Sales module is covered in section 9 and in [Sales: overview](../sales/overview.md), which is now `Deprecated`.

## 1. Purpose and place in the business flow
CRM is the first two steps of the core flow: **Customer > BD** > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance.

It holds the customers (Customer Organizations and their contact persons), the business the BD team chases (Inquiries and Tenders), the offers sent back (Quotations), the follow-ups and meeting minutes, the Knowledge Hub of sales documents, and the Products master with its pricing. When a requirement needs a technical answer, CRM sends it to R&D (see [Workflows](workflows.md), process 5). When the customer orders, the work continues in Project Management: a new project is created there, optionally naming the CRM inquiry or tender as its source.

Products (the finished-product master and pricing) is a tab of CRM since 2026-10-30 and has its own document set: [Products: overview](../products/overview.md).

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Customer Organizations, contact persons, extra addresses | Creating Sales Orders (retired 2026-10-30; see section 9) |
| Inquiries and Tenders, stage and status, lost reason, reopen | Customer price lists by customer for finished products (a product is priced by country, never by customer) |
| Follow-ups (activities), Meeting MOM Word document | R&D calculators and the R&D requirement work itself (see [R&D](../rnd/overview.md)) |
| Quotations: revisions, approval, send, accept, lost, expire | Post-order project work (see [Projects](../projects/overview.md)) |
| Technical Offers (R&D's released ones and BD's own uploads) | Invoicing and receipts (Finance bills historic orders only) |
| Send Technical Requirement to R&D, change requirement, take back, reply to R&D | A customer-facing portal |
| Documents on an inquiry or tender, signed share links | |
| Knowledge Hub (folders, versions, share, favourites, expiry) | |
| Import (one CSV), Excel exports, Reports | |
| Settings: quotation limits, notification rules, categories, payment terms, document categories | |

## 3. Screens and navigation
The CRM navigation (component `CrmNav`) shows these tabs, matching the Role editor ([Permissions](../../12-reference/permissions.md), module `crm`). Settings is also reached with the gear next to the bell.

| Tab (Role editor name) | Tab id | Purpose | Main actions |
|---|---|---|---|
| Dashboard | `dashboard` | Recently viewed organizations, inquiries and tenders; recent follow-ups; counts | Open a record |
| Customer Organizations | `organizations` | Customer master | Add Customer Organization, Edit, Export, Import, find duplicates, delete |
| Inquiries & Tenders | `inquiries_tenders` | One list for inquiries and tenders, with detail pages | + new inquiry or tender, Edit, Export, Import, Send Technical Requirement to R&D, Change requirement |
| Products | `products` | Finished-product master and Pricing (own document set) | + New Product, Edit, Delete |
| Knowledge Hub | `sales_library` | Catalogues, videos, price lists, presentations in nested folders | + New folder, + Upload, Share, Upload new version |
| Reports | `reports` | Leads dashboard and explorer | Filter, show data |
| Settings | `settings` | Quotation limits, notification rules, lists | Edit values |

Detail pages (sub-tabs; each is a feature in the Role editor):

| Page | Sub-tabs (as shown) | Feature ids |
|---|---|---|
| Customer Organization | Overview, Contacts, Inquiries, Tenders, Audit Trail | `contacts`, `linked_records`, `audit_trail` |
| Inquiry | Info, Documents, Technical Offers, Quotations, Follow Ups, Timeline | `documents`, `technical_offer`, `quotations`, `followups`, `timeline` |
| Tender | Info, Documents, Technical Offers, Quotations, Dates, Follow Ups, Timeline | as above plus `tender_dates` |

Other pages: follow-ups list (`/dashboard/crm/followups`), quotation link page (`/dashboard/crm/quotations/[id]`, the target of approval links), Technical Offer viewer, Payment Terms, Bulk import page (legacy URL; the Import button on the organizations and inquiries lists opens `CrmImportDialog`). Page URLs use signed record references, never raw ids.

## 4. Roles and access
Authority comes from the ticked grant in the Role editor; data scope is set per module (see [Permissions](../../12-reference/permissions.md); by owner decision on 2026-11-14 the matrix tick alone decides authority). The old "whole-module access" description in version 1 of this document no longer holds.

| Grant | Can do | Data scope |
|---|---|---|
| `crm:organizations:view/create/edit/delete/export/import` | See, add, change, delete, export, import customers | Customer Organizations are a **shared master**: every CRM user sees them and may add contacts, inquiries, tenders and documents. Only the creator or an admin deletes one. |
| `crm:inquiries_tenders:view/create/edit/delete/export/print` | Work inquiries and tenders | Own and assigned (creator, BD owner, sales engineer, follow-up assignee) unless the role widens the scope |
| `crm:inquiries_tenders.quotations:*` (view, create, edit, delete, submit, approve, reject, print) | Quotation lifecycle | The quotation follows its inquiry or tender |
| `crm:inquiries_tenders.send_tor:create` | Send Technical Requirement (TOR) to R&D, Change requirement, reply to R&D | Edit scope of the record |
| `crm:inquiries_tenders.stage:edit` | Move pipeline stage | Edit scope |
| `crm:inquiries_tenders.prices:view` (sensitive) | See prices, discounts, totals, expected value | Without it money fields are blanked in the API |
| `crm:inquiries_tenders.bd_owner` / `.sales_engineer` (pickers) | Who this role may assign as owner | Assign-to rule |
| `crm:products:*`, `.pricing:*`, `.prices:view`, `.specifications:view` | Products and Pricing | see [Products: overview](../products/overview.md) |
| `crm:sales_library:*`, `.confidential:view` | Knowledge Hub; confidential folders | Confidential folders hidden without the grant |
| `crm:reports:view/export`, `.management:view` | Reports; per-person figures | Own data unless management grant |
| `crm:settings:view/edit` | Settings | n/a |

Edit and delete follow the per-module Edit/Delete scope in the role (by owner decision on 2026-11-03: "change only own" is a role setting, not hardcoded). The BD owner of an inquiry is the person who created it and cannot be changed.

## 5. Approvals
| Document type | Approver rule | Setting that controls it |
|---|---|---|
| `crm.quotation` (CRM quotation) | BD Head > Director > Partner (Partners are the top approval). The number of stages comes from the quotation value (incl. GST) and header discount against the limits. The creator and submitter never approve. | Organization > Approval Workflows > CRM quotation (workflows start OFF; when off, a submitted quotation is approved at once). Limits and BD Head: CRM > Settings > Quotation approval limits |

Generated list: [Approval types](../../12-reference/approval-types.md). Admin is not an approver by being admin.

## 6. Data
Numbering (all issued by the system, never typed):

| Record | Format | Source |
|---|---|---|
| Customer Organization code | `ORG-<year>-<NNNN>` (restarts each year) | `crm/services/org_code.py` |
| Inquiry | `INQ-<YYYYMMDD>-<running number>` | `core/sequential_id` (width: verify) |
| Tender | `TND-<YYYYMMDD>-<running number>` | same |
| Quotation on an inquiry | `QT-<part after INQ->-<NN>`; each revision adds `-r1`, `-r2` | `routes/workflow.py` `_next_quot_number` |
| Quotation on a tender | `QT-TND-<part after TND->-<NN>` | same |
| R&D request ID | `offer_number` on the R&D request (no separate TOR number or document since 2026-10-30) | `requirement_movement.create_rnd_request` |

A deleted quotation's number stays used and is never issued again.

Main tables (full columns: [Database dictionary: crm](../../12-reference/database/crm.md)): `crm_organizations`, `crm_org_contacts`, `crm_org_addresses`, `crm_inquiries`, `crm_inquiry_line_items`, `crm_tenders`, `crm_quotations`, `crm_quotation_line_items`, `crm_activities`, `crm_activity_attachments`, `crm_stage_logs`, `crm_documents`, `crm_document_categories`, `crm_rnd_requests`, `crm_rnd_request_queries`, `crm_requirement_comments`, `crm_library_folders`, `crm_library_documents`, `crm_library_document_versions`, `crm_library_document_links`, `crm_library_favorites`, `crm_payment_terms`, `crm_product_categories`, `crm_products` (legacy catalogue, kept for mapping). Soft delete (recycle bin) is used on organizations, inquiries, tenders, activities, documents and library items.

## 7. Interfaces
- API: [API reference: crm](../../12-reference/api/crm.md) (152 operations at the time of writing). Code map: [backend-crm](../../12-reference/code/backend-crm.md).
- R&D: sends and receives requirements ([R&D overview](../rnd/overview.md)). Events `rnd_request_*` and `rnd_requirement_*` reach the BD person.
- Projects: a new project can name an inquiry or a tender as its CRM source (`pm_projects.source_kind`, `source_id`); a linked inquiry or tender cannot be deleted ([Projects](../projects/overview.md)).
- Finance: customer credit fields on the organization (credit limit, credit days, discount percentage, reconciliation account); Finance bills historic orders.
- Products and Store: quotation lines come from the Product master; a product links one Store item.
- SharePoint: documents, Knowledge Hub files, Word documents ([Microsoft Graph](../../05-integration/microsoft-graph.md), [ADR 0004](../../11-decisions/0004-signed-document-share-links.md)).
- Notifications: [events](../../12-reference/notification-events.md) group `crm`. Scheduled job: `activity_followup_reminders` ([jobs](../../12-reference/scheduled-jobs.md)) which also runs the quotation validity reminder; tender closing reminders are sent by their own task (`tasks/tender_deadline_reminders.py`).
- Guided tours: `frontend/src/lib/tour/configs/crm*.ts` (organizations, inquiries, tenders, quotation, follow-ups, TOR dialog, MOM export, Knowledge Hub, products, reports, settings, dashboard).

## 8. Settings (gear icon)
CRM > Settings (shared settings framework, `crm/settings.py`).

| Switch | Default | Effect |
|---|---|---|
| BD Head (quotation approver) | blank = head of the Sales / BD department | First approval stage; also needs the Approve grant |
| No approval up to (incl. GST) | 0 | A quotation up to this value with no discount goes straight to Approved; 0 = every quotation needs the BD Head |
| Director approval above (incl. GST) | 5,000,000 | Adds a Director stage |
| Partner approval above (incl. GST) | 20,000,000 | Adds a Partner stage |
| Director approval for a discount above | 10 % | Adds a Director stage |
| Partner approval for a discount above | 20 % | Adds a Partner stage |
| Default validity (days) | 30 | Valid Until when none is set at send; unanswered quotations then expire |
| Notification rules: Organization created, Inquiry created, Tender created | per rule | Who is told and on which channel |

Lists on the same page: product categories, payment terms, document categories. The quotation settings moved here from the retired Sales module on 2026-10-30.

## 9. Known limits and deferred items
- **Sales Orders cannot be created any more** (retired 2026-10-30, by owner decision). Every `/api/v1/sales/...` call answers `410 Gone` with the message "Sales Orders were removed on 2026-10-30. Projects are created in Project Management > All Projects > + Create Project." Old `/dashboard/sales/...` addresses show a "Sales Orders were removed" page. The `sales_*` tables stay because Finance bills historic orders and other modules read them. The 2026-10-28 owner decision on order categories (New Project, Service, Rental) and the rental order form therefore describe the retired module; see [Workflows](workflows.md) process 9.
- A historic sales order no longer locks the stage, status or customer of its inquiry or tender. It still blocks deleting that record, deleting the customer organization, and revising or deleting the quotation it was raised from.
- An inquiry's stage is no longer shown or picked in CRM (owner, 2026-10-27); it follows the status. Tenders still use a 12-step stage list.
- Quotation outcomes (accepted or lost) cannot be undone, admins included. A changed offer is a new revision.
- A requirement already sent to R&D is locked in Edit; the inquiry uses "Change requirement". A tender is changed with Edit and sent again.
- Railway zone units, region merge and cleanup were built and reverted on the owner's order on 2026-11-23; not to be rebuilt unasked.
- The old free-text product fields (`crm_products`, inquiry product text) are being merged into the Product master; matching is exact only (see [Products: workflows](../products/workflows.md)).

## Open points
- verify: width of the running number in `INQ-` and `TND-` ids (`core/sequential_id.py`).
- verify: whether the CRM follow-ups page `/dashboard/crm/followups` is reachable from the navigation or only from the dashboard.
- verify: the Reports tab permission `reports:management` wording on screen.
- verify: whether the standalone Bulk import page is still linked anywhere (the Import dialog is the live entry).

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Products](../products/overview.md) · [R&D](../rnd/overview.md) · [Projects](../projects/overview.md) · [Platform](../platform/overview.md) · [Sales (deprecated)](../sales/overview.md)
- [Microsoft Graph integration](../../05-integration/microsoft-graph.md) · [ADR 0004: signed share links](../../11-decisions/0004-signed-document-share-links.md)
