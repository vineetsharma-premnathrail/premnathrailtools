---
doc_id: ERP-MOD-CRM-005
title: CRM - Inquiries
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development users, sales managers, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/inquiries.py, backend/app/modules/crm/routes/opportunity.py, backend/app/modules/crm/schemas/inquiry.py, backend/app/modules/crm/models/inquiry.py, backend/app/modules/crm/services/opportunity.py, backend/app/modules/crm/services/won.py, backend/app/modules/crm/services/stage_guard.py, backend/app/modules/crm/services/cascade.py, backend/app/modules/crm/access.py, backend/app/core/features/crm.py, backend/app/core/data_scope.py, frontend/src/app/dashboard/crm/inquiries/, frontend/src/components/crm/InquiryForm.tsx, frontend/src/components/crm/InquiryDetailPanel.tsx, frontend/src/components/crm/LostReasonDialog.tsx, frontend/src/components/crm/constants.ts, frontend/src/components/crm/changeRights.ts, backend/app/modules/crm/routes/documents.py, backend/app/modules/rnd/routes/requirement_work.py, frontend/src/components/crm/CrmDocumentFolder.tsx
---

# CRM - Inquiries

This document covers the inquiry: a customer requirement logged by business development (BD). It describes the screens, every field, the status and stage values, how an inquiry is created, edited, closed as won or lost, reopened and deleted, the owner fields, the data scope and the validation messages. The tender, which shares the same list screen, is in [tenders.md](tenders.md). Stage rules, the stage log and the cascades are in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md). Sending the requirement to R&D is in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). Quotations, follow-ups, documents and technical offers are sub-tabs of the inquiry page but are described in [quotations.md](quotations.md), [activities-and-followups.md](activities-and-followups.md), [document-library.md](document-library.md) and [technical-offers-and-mom.md](technical-offers-and-mom.md). The customer organization an inquiry belongs to is in [organizations-and-customer-master.md](organizations-and-customer-master.md). Reports and the dashboard that read inquiries are in [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md). Settings and role access are in [crm-settings-and-access.md](crm-settings-and-access.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

The inquiry is the first record after the customer in the core flow Customer > BD > R&D. BD logs what a customer asked for, qualifies it, optionally sends the technical requirement to R&D, prepares quotations against it and closes it as ordered or not ordered. The record is the row `crm_inquiries` with its extra products in `crm_inquiry_line_items` (`backend/app/modules/crm/models/inquiry.py:21`, `backend/app/modules/crm/models/inquiry.py:110`). Quotations hang off an inquiry or a tender through a check constraint that allows exactly one parent (`backend/app/modules/crm/models/inquiry.py:127`, `backend/app/modules/crm/models/inquiry.py:130`).

The code that closes an inquiry as ordered when a sales order is confirmed exists (`backend/app/modules/crm/services/won.py:33`) but nothing in the Python source calls it (section 15). Closing as ordered is therefore a manual status change today.

## 2. Screens and tabs

| Screen | Route | Purpose | Actions | Source |
|---|---|---|---|---|
| Inquiries & Tenders list | `/dashboard/crm/inquiries` | One list for inquiries and tenders. Shows inquiries by default; the Type filter switches to tenders or both. Opens the detail page in place when `?id=<signed ref>` is present | Search, filters, the count chips, pin a row, sort, Export, Import, "+ New inquiry or tender" | `frontend/src/app/dashboard/crm/inquiries/page.tsx:99`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:120`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:515` |
| New inquiry or tender | `/dashboard/crm/inquiries/new` | A toggle "inquiry / tender" above one form card. `?org=<signed ref>` pre-fills and locks the customer organization; `?back=` must start with `/dashboard/` | Create Inquiry, Cancel | `frontend/src/app/dashboard/crm/inquiries/new/page.tsx:16`, `frontend/src/app/dashboard/crm/inquiries/new/page.tsx:25`, `frontend/src/app/dashboard/crm/inquiries/new/page.tsx:58` |
| Inquiry detail | `/dashboard/crm/inquiries/[id]` (also embedded in the list page) | Header, R&D status card, sub-tabs, edit mode | Edit, Delete, Send Technical Requirement to R&D, Change requirement, "← Back" | `frontend/src/app/dashboard/crm/inquiries/[id]/page.tsx:10`, `frontend/src/components/crm/InquiryDetailPanel.tsx:55` |
| Tender pages | `/dashboard/crm/tenders`, `/dashboard/crm/tenders/new` | Redirects into the inquiries list and the new-record page with `type=tender` | none | `frontend/src/app/dashboard/crm/tenders/page.tsx:12`, `frontend/src/app/dashboard/crm/tenders/new/page.tsx:10` |

Page URLs carry a signed reference of the record, not the raw id; an edited link shows an "Invalid link" page (`frontend/src/app/dashboard/crm/inquiries/page.tsx:125`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:525`).

### 2.1 The list

The list loads all inquiries and all tenders the user may see in two calls, each with `limit: 10000`, and a third call for the organization names (`frontend/src/app/dashboard/crm/inquiries/page.tsx:165`). The API default limit is 200 and the API has no upper bound on `limit` (`backend/app/modules/crm/routes/inquiries.py:168`).

| Element | Behaviour | Source |
|---|---|---|
| Columns | ID (sortable), Customer Organization, Product, Created Date (sortable, "Old"/"Latest"), Created By. Status and priority are not columns; Status is a filter | `frontend/src/app/dashboard/crm/inquiries/page.tsx:284`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:288` |
| Default sort | ID ascending; pinned rows first | `frontend/src/app/dashboard/crm/inquiries/page.tsx:271`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:311` |
| Pin | A pin icon on each row; pins are stored in browser local storage only | `frontend/src/app/dashboard/crm/inquiries/page.tsx:139`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:148` |
| Search box | Placeholder "Search ID, customer organization, product, owner, zone..."; sent to the API after 300 ms | `frontend/src/app/dashboard/crm/inquiries/page.tsx:186`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:365` |
| Filter menu | Type (Inquiries default, Tenders, "Inquiries and tenders"), Status, Customer Organization, Created By | `frontend/src/app/dashboard/crm/inquiries/page.tsx:368` |
| Buttons | "+ New inquiry or tender" needs `crm:inquiries_tenders:create`; Export needs `crm:inquiries_tenders:export`; Import needs `crm:organizations:import` | `frontend/src/app/dashboard/crm/inquiries/page.tsx:354`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:381`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:382` |
| Role visibility | Columns Customer Organization, Product, Created Date and Created By can be hidden per role; the ID column always shows | `backend/app/core/features/crm.py:205`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:104` |

The the count chips each filter the list on click (a second click clears). Counts follow search and the column filters but not the Type filter (`frontend/src/app/dashboard/crm/inquiries/page.tsx:316`).

| Chip | Rule | Source |
|---|---|---|
| Leads | Inquiry, not starting with "Closed", status before "Qualified Inquiry" in the status order (Lead, Requirement Received, R&D / Technical Review) | `frontend/src/app/dashboard/crm/inquiries/page.tsx:77` |
| Inquiries | Inquiry, not starting with "Closed", status "Qualified Inquiry" or later in the order | `frontend/src/app/dashboard/crm/inquiries/page.tsx:80` |
| Tenders published, Tender participation, Pending tenders | Tender rules, see [tenders.md](tenders.md) | `frontend/src/app/dashboard/crm/inquiries/page.tsx:83`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:86`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:89` |

The query parameters `type` and `stat` (used by the CRM home cards) open the list pre-filtered (`frontend/src/app/dashboard/crm/inquiries/page.tsx:131`).

### 2.2 The new-inquiry form (`InquiryForm`)

The form has two columns (`frontend/src/components/crm/InquiryForm.tsx:406`). Until a Client Company and a saved Contact Person are chosen, all sections except Company Information are dimmed and inert, and a blue note says "Pick the Client Company and Contact Person first — the rest of the inquiry opens once the client is chosen." (`frontend/src/components/crm/InquiryForm.tsx:137`, `frontend/src/components/crm/InquiryForm.tsx:491`).

| Section (visibility key) | Fields | Source |
|---|---|---|
| Company Information (`inq_company`) | Client Company (searchable, required, locked when opened from an organization), Contact Person (required; "+ Add New Contact" opens an inline contact form: Name required, Designation, Mobile, Email, additional mobiles and emails, "Save Contact"). A typed contact that matches an existing contact by name, mobile or email re-uses the existing one | `frontend/src/components/crm/InquiryForm.tsx:408`, `frontend/src/components/crm/InquiryForm.tsx:209`, `frontend/src/components/crm/InquiryForm.tsx:436`, `frontend/src/components/crm/InquiryForm.tsx:468` |
| Basic Information (`inq_basic`) | Inquiry Number (read-only; "Auto-generated on save" or a preview), Inquiry Date (required), Lead Source (required), Customer Requirement Priority (required), Status (required), Current Status (free-text note) | `frontend/src/components/crm/InquiryForm.tsx:497`, `frontend/src/components/crm/InquiryForm.tsx:538` |
| Product Requirement (`inq_product`) | Product (required, free text), a square "+" button to add Product 2, 3 ..., Customer Requirement (free text); each extra product has Product and Customer Requirement | `frontend/src/components/crm/InquiryForm.tsx:548`, `frontend/src/components/crm/InquiryForm.tsx:558`, `frontend/src/components/crm/InquiryForm.tsx:577` |
| Project Details (`inq_project_details`) | One free-text box | `frontend/src/components/crm/InquiryForm.tsx:602` |

Behaviours in the form:

- The Product field is free text in the customer's words. The exact product from the Product master is chosen later on the quotation line (`frontend/src/components/crm/InquiryForm.tsx:556`).
- The "+" button next to Product is enabled only when the first product and every extra product so far are filled, so no empty rows pile up (`frontend/src/components/crm/InquiryForm.tsx:168`).
- The same Category/Product combination entered twice is flagged on every row and blocks saving (`frontend/src/components/crm/InquiryForm.tsx:177`, `frontend/src/components/crm/InquiryForm.tsx:347`). The category input is not drawn in the form, so the key is the product name alone.
- On a new inquiry, choosing the organization copies its railway zone and division workshop into the inquiry and shows a yellow warning when that organization already has open inquiries or tenders: "This customer organization already has ... Make sure you're not creating a duplicate." Open means the status does not start with "Closed" and, for tenders, is not "Tender Cancelled" (`frontend/src/components/crm/InquiryForm.tsx:280`, `frontend/src/components/crm/InquiryForm.tsx:293`, `frontend/src/components/crm/InquiryForm.tsx:299`).
- The inquiry number preview is `INQ-<yyyymmdd>-<number of inquiries returned by the list call + 1, 4 digits>`. The form calls the list with no parameters, so the API default limit of 200 applies and the count is of the first 200 records the user may see. It is only a hint, not the server's per-day sequence; the server computes the real number (section 7) (`frontend/src/components/crm/InquiryForm.tsx:259`).
- The Priority and Status lists are narrowed to what the user's roles offer; a saved value that the role does not offer stays selectable (`frontend/src/components/crm/InquiryForm.tsx:124`, `frontend/src/components/crm/InquiryForm.tsx:126`).
- When the requirement was sent to R&D, the Customer Requirement text is read-only with the note "Sent to R&D — to change a Customer Requirement, cancel this edit and use Change requirement at the top of the inquiry. R&D then gets a new revision." (`frontend/src/components/crm/InquiryForm.tsx:118`, `frontend/src/components/crm/InquiryForm.tsx:574`).
- The form keeps no draft (no `useFormDraft` call); the tender form does.

The form carries values for Sales Engineer, Expected Value, Win Probability and Expected Order Date in its state and sends them back unchanged, but draws no input for them (`frontend/src/components/crm/InquiryForm.tsx:43`, `frontend/src/components/crm/InquiryForm.tsx:363`). The detail page shows them only when already filled, with the comment "Older inquiries may still carry these (the form no longer asks for them)" (`frontend/src/components/crm/InquiryDetailPanel.tsx:491`).

### 2.3 The inquiry detail page (`InquiryDetailPanel`)

| Part | Content | Source |
|---|---|---|
| Header | Inquiry number, created date, status pill, the customer organization name as title; buttons "← Back", "Send Technical Requirement to R&D", "Change requirement", Edit, Delete | `frontend/src/components/crm/InquiryDetailPanel.tsx:243`, `frontend/src/components/crm/InquiryDetailPanel.tsx:258` |
| Sent note | "Sent as <R&D revision code> on <date-time>"; "Previously sent as" when the inquiry was edited after the send | `frontend/src/components/crm/InquiryDetailPanel.tsx:288` |
| R&D card and banner | The R&D intake card, and a purple "R&D is waiting for your response" banner with "Reply to R&D" when R&D asked a question. See [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | `frontend/src/components/crm/InquiryDetailPanel.tsx:307`, `frontend/src/components/crm/InquiryDetailPanel.tsx:308` |
| Tabs | Info, Documents, Technical Offers, Quotations, Follow Ups, Timeline. Each tab other than Info needs its feature view tick and the role visibility toggle | `frontend/src/components/crm/InquiryDetailPanel.tsx:51`, `frontend/src/components/crm/InquiryDetailPanel.tsx:65` |
| Documents tab and R&D file sharing | The tab has two folders, "Client Documents" and "Internal Documents". Internal Documents also lists R&D's reply files (category "R&D Response") and every file R&D shared with BD one click (category "Shared by R&D"). Once the inquiry was sent to R&D (`technical_offer_sent_at` set), each BD file that R&D does not yet have shows a button "Share with R&D" (tooltip "Give this file to R&D — it shows in the requirement's Documents tab"); a file already shared shows the label "With R&D". The buttons need the Create tick on the Documents feature and the Edit scope over the inquiry. Server rules and messages are in section 8a. The upload and the other document mechanics are in [document-library.md](document-library.md) | `frontend/src/components/crm/InquiryDetailPanel.tsx:360`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1492`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1501`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1502`, `frontend/src/components/crm/CrmDocumentFolder.tsx:126`, `frontend/src/components/crm/CrmDocumentFolder.tsx:191` |
| Tab links | `?tab=quotations` opens Quotations, `?tab=technical-offers` opens Technical Offers; an older `?tab=discussion` lands on Info | `frontend/src/components/crm/InquiryDetailPanel.tsx:46` |
| Revision selector | On the Info tab, a counter and selector list the revisions of the requirement text; a selected revision shows "What changed in this revision" and marks changed fields | `frontend/src/components/crm/InquiryDetailPanel.tsx:325`, `frontend/src/components/crm/InquiryDetailPanel.tsx:434` |

The Info tab shows, in one card, a summary (product, current status note, "Inquiry of <created date>", lead source, BD owner, created by), then the groups Customer, Lead and Product Requirement (`frontend/src/components/crm/InquiryDetailPanel.tsx:449`).

| Group | Rows | Source |
|---|---|---|
| Customer (needs feature `customer_contact`) | Client company with type, GST number, address, contact person, mobile, email | `frontend/src/components/crm/InquiryDetailPanel.tsx:461` |
| Lead | Status (dropdown for a user who may change the record, else a pill), Customer requirement priority (same), Expected value (only if the user may see prices and it is filled), Win probability, Expected order, Lost reason | `frontend/src/components/crm/InquiryDetailPanel.tsx:472` |
| Product Requirement | Product, Customer requirement, Additional product 1..n, Project details | `frontend/src/components/crm/InquiryDetailPanel.tsx:498` |

The Info tab and the header show the system created date (`created_at`), not the editable Inquiry Date (`inquiry_date`). The Inquiry Date appears only in the form (`frontend/src/components/crm/InquiryDetailPanel.tsx:248`, `frontend/src/components/crm/InquiryDetailPanel.tsx:455`).

Status and priority are quick toggles on the Info tab. A status change to "Closed - Not Ordered" opens the lost-reason dialog when the inquiry has no lost reason code yet; otherwise the status is saved at once (`frontend/src/components/crm/InquiryDetailPanel.tsx:354`). The tab is the same list of statuses the form offers, plus the record's current value if it is a retired status (`frontend/src/components/crm/constants.ts:144`).

The Timeline tab merges the audit log (created, deleted and R&D events; rows with the action `updated` are hidden), the requirement revision entries (kind "Info Update"), the stage log (without the pseudo-stage "Inquiry created"), follow-ups, and quotations, sorted newest first. The audit filter drops only rows with the action `updated`, so other audit rows (for example `requirement_corrected`, `rnd_withdrawn`, `rnd_query_answered`, `sales_order_confirmed` and technical-offer email rows) also appear. Labels: Created, Updated, Deleted, Stage, Follow Up, Quotation, Info Update, Email Sent, Email Failed, R&D Query (`frontend/src/components/crm/InquiryDetailPanel.tsx:1718`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1804`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1822`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1843`). Empty state: "No timeline history yet." (`frontend/src/components/crm/InquiryDetailPanel.tsx:1876`).

### 2.3a Edit mode and the toolbar

- The list toolbar has a "Clear" button that clears search, chip and column filters (`frontend/src/app/dashboard/crm/inquiries/page.tsx:379`).
- In edit mode the page header hides "← Back", "Send Technical Requirement to R&D", "Change requirement" and Delete, and shows the pill "✎ Editing Inquiry" with a Cancel button (`frontend/src/components/crm/InquiryDetailPanel.tsx:255`, `frontend/src/components/crm/InquiryDetailPanel.tsx:296`).
- Edit and "Change requirement" need the record inside the user's Edit scope (`inquiryChangeable`); Send needs only `send_tor:create` (`frontend/src/components/crm/changeRights.ts:33`, `frontend/src/components/crm/InquiryDetailPanel.tsx:136`, `frontend/src/components/crm/InquiryDetailPanel.tsx:262`).
- Edits to the additional products (`additional_items`) are not logged in the Info revisions: the field is excluded from the update diff. Only a change made through Change requirement logs the specification text of an additional product (`backend/app/modules/crm/routes/inquiries.py:313`, `backend/app/modules/crm/routes/inquiries.py:377`, `backend/app/modules/crm/services/requirement_change.py:99`).

### 2.4 The lost-reason dialog (`LostReasonDialog`)

A popup titled "Close inquiry as not ordered", subtitle "Why was it lost? This feeds the CRM win / loss report. If it was set by mistake, the status can be changed back later." It has a Lost reason select (loaded from `GET /crm/opportunity/meta`), a "Lost to (competitor)" box when the reason is "Lost to a competitor", and Remarks (required when the reason is "Other"). The button "Close as not ordered" stays disabled while a required value is missing, with the hint "Pick the lost reason.", "Enter the competitor's name." or "Describe the reason in the remarks." (`frontend/src/components/crm/LostReasonDialog.tsx:43`, `frontend/src/components/crm/LostReasonDialog.tsx:39`, `frontend/src/components/crm/LostReasonDialog.tsx:48`).

## 3. Fields of an inquiry

All columns of `crm_inquiries` (`backend/app/modules/crm/models/inquiry.py:21`). The create payload is `InquiryCreate`, the edit payload `InquiryUpdate` (every field optional plus `stage_reason`), the response `InquiryResponse` (`backend/app/modules/crm/schemas/inquiry.py:20`, `backend/app/modules/crm/schemas/inquiry.py:72`, `backend/app/modules/crm/schemas/inquiry.py:126`).

| Field | Type | Rules | Source |
|---|---|---|---|
| `universal_id` | text(50), unique | Inquiry number, set by the server | `backend/app/modules/crm/models/inquiry.py:25` |
| `org_id` | integer, required | Customer organization; must exist and not be in the recycle bin | `backend/app/modules/crm/models/inquiry.py:27`, `backend/app/modules/crm/routes/inquiries.py:210` |
| `org_contact_id` | integer | Required on create (the schema field has no default); the database column is nullable for one legacy row | `backend/app/modules/crm/models/inquiry.py:28`, `backend/app/modules/crm/schemas/inquiry.py:22` |
| `bulk_import_ref` | text(100) | The `inquiry_ref` of a CRM bulk-import file, per organization, so a later upload updates the same inquiry. Null for a UI-created inquiry. See [bulk-import.md](bulk-import.md) | `backend/app/modules/crm/models/inquiry.py:38` |
| `inquiry_date` | date | The day the customer raised it; defaults to today; not in the future | `backend/app/modules/crm/models/inquiry.py:42`, `backend/app/modules/crm/routes/inquiries.py:230` |
| `railway_zone`, `division` | text | Copied from the organization on the form; zone "Other" saves the custom text | `backend/app/modules/crm/models/inquiry.py:43`, `frontend/src/components/crm/InquiryForm.tsx:358` |
| `lead_source` | text(100) | Required on create (`lead_source: str`). The server does not check the value against a list; the form offers Website, WhatsApp, Referral, Phone Call, Email, Visiting, LinkedIn, Exhibition/Event, Other | `backend/app/modules/crm/schemas/inquiry.py:26`, `frontend/src/components/crm/constants.ts:100` |
| `bd_owner`, `bd_owner_id` | text, user id | Always the person who logs the inquiry; fixed afterwards (section 8) | `backend/app/modules/crm/routes/inquiries.py:233` |
| `sales_engineer`, `sales_engineer_id` | text, user id | Optional second owner; must be an active user with CRM access (section 8) | `backend/app/modules/crm/models/inquiry.py:47` |
| `status` | text(50) | One of the status values in section 4; default `Lead` | `backend/app/modules/crm/models/inquiry.py:53` |
| `current_stage` | text(50) | One of the stage values; follows the status (section 4); default `Requirement Received` | `backend/app/modules/crm/models/inquiry.py:54` |
| `current_status_note` | text | Free-text "where things stand now"; logged like any other info field | `backend/app/modules/crm/models/inquiry.py:58` |
| `product`, `product_category`, `product_spec`, `quantity` | text, text, text, float | First product. `product_spec` is the Customer Requirement; it locks after a send to R&D. `product_category` and `quantity` have no input in the form | `backend/app/modules/crm/models/inquiry.py:60` |
| `product_id` | integer, nullable | Product master link set automatically by exact code, model or name match (see [../../03-reference/database/crm.md](../../03-reference/database/crm.md)); the typed text stays as typed | `backend/app/modules/crm/models/inquiry.py:65`, `backend/app/modules/products/linking.py:11` |
| `additional_items` | list of `InquiryLineItem` | Product 2..n with `product`, `product_category`, `product_spec`, `quantity`, `sort_order`, `product_id`. A save replaces the whole list | `backend/app/modules/crm/models/inquiry.py:105`, `backend/app/modules/crm/routes/inquiries.py:391` |
| `required_delivery_date`, `delivery_location`, `requirement_desc`, `inspection_req`, `warranty_req` | date, text | Present in the model and schema; no input in the form | `backend/app/modules/crm/models/inquiry.py:67` |
| `project_details` | text | Free-text project background | `backend/app/modules/crm/models/inquiry.py:70` |
| `budget` | float | No input in the form | `backend/app/modules/crm/models/inquiry.py:74` |
| `expected_value` | float | Money field; blanked for a user without the Prices & margins feature | `backend/app/modules/crm/models/inquiry.py:75`, `backend/app/modules/crm/access.py:234` |
| `probability` | integer 0 to 100 | Win probability in percent | `backend/app/modules/crm/models/inquiry.py:76`, `backend/app/modules/crm/routes/inquiries.py:97` |
| `expected_order_date` | date | Used by the forecast report | `backend/app/modules/crm/models/inquiry.py:77`, `backend/app/modules/crm/routes/opportunity.py:106` |
| `priority` | text(20) | `standard` or `urgent` (labels Standard, Urgent); default `standard` | `backend/app/modules/crm/models/inquiry.py:78`, `backend/app/core/priority.py:11` |
| `lost_reason_code`, `lost_to_competitor`, `lost_remarks`, `closed_at` | text, text, text, timestamp | Win/loss fields (section 4.3) | `backend/app/modules/crm/models/inquiry.py:81` |
| `next_followup_date`, `followup_priority`, `followup_assigned_to`, `followup_assigned_to_id`, `followup_remarks` | date, text, text, user id, text | Follow-up columns of the inquiry; no input in the form (section 14) | `backend/app/modules/crm/models/inquiry.py:86` |
| `technical_offer_number`, `technical_offer_sent_at` | text, timestamp | Set when the requirement is sent to R&D; see [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | `backend/app/modules/crm/models/inquiry.py:94` |
| `created_by_id` | integer | The creator; drives the data scope and the delete rule | `backend/app/modules/crm/models/inquiry.py:97` |
| `is_deleted`, `deleted_at`, timestamps | | Soft delete and timestamp mixins | `backend/app/modules/crm/models/inquiry.py:21` |

The response adds `sales_order_number` and `can_change` on a detail read, and `created_by_name` on list reads (`backend/app/modules/crm/schemas/inquiry.py:132`, `backend/app/modules/crm/schemas/inquiry.py:135`, `backend/app/modules/crm/routes/inquiries.py:197`). `sales_order_number` names the live historic sales order raised from the inquiry. It is information only and no longer locks the record (`backend/app/modules/crm/routes/inquiries.py:48`, `backend/app/modules/crm/services/stage_guard.py:14`).

The "Priority" label shown in the form is "<Standard or Urgent> — <meaning>", where Standard means "Normal requirement" and Urgent means "Important requirement, quick action needed" (`frontend/src/components/crm/constants.ts:115`, `frontend/src/components/crm/constants.ts:122`). Any priority other than Standard or Urgent is refused: "Priority must be Standard or Urgent." (`backend/app/core/priority.py:27`).

## 4. Workflow and statuses

### 4.1 Status values

The status list is coded; it is shared by the routes and by the role visibility catalogue (`backend/app/modules/crm/models/inquiry.py:15`). The frontend list is the same values in the same order (`frontend/src/components/crm/constants.ts:128`).

| # | Status | List chip |
|---|---|---|
| 1 | `Lead` | Leads |
| 2 | `Requirement Received` | Leads |
| 3 | `R&D / Technical Review` | Leads |
| 4 | `Qualified Inquiry` | Inquiries |
| 5 | `Quotation Sent` | Inquiries |
| 6 | `Order Received` | Inquiries (see section 14) |
| 7 | `Closed - Ordered` | none (closed) |
| 8 | `Closed - Not Ordered` | none (closed) |

The hyphen in the two closed statuses is an ASCII hyphen. The stage value for lost has an en dash (next section) (`backend/app/modules/crm/services/opportunity.py:33`, `backend/app/modules/crm/services/opportunity.py:34`). The colour map also holds "Under Production", a retired status that no list offers (`frontend/src/components/crm/constants.ts:154`).

An older record may carry a status outside the list (the code names "Negotiation"). It stays selectable on that record so opening it does not change it; a change to a value outside the list is refused (`frontend/src/components/crm/constants.ts:139`, `backend/app/modules/crm/routes/inquiries.py:82`).

### 4.2 Stage values and the status-to-stage map

The stage is no longer shown or picked in CRM (owner, 2026-10-27, per the code comment); it follows the status so the Sales hand-off and the won/lost logic keep working (`backend/app/modules/crm/routes/inquiries.py:72`). The stage values are `Requirement Received`, `Requirement Qualified`, `Quotation Sent`, `Negotiation`, `Order Received` and `Closed – Not Ordered` (en dash) (`backend/app/modules/crm/routes/inquiries.py:63`).

| Status | Stage it maps to |
|---|---|
| `Lead` | `Requirement Received` |
| `Requirement Received` | `Requirement Received` |
| `R&D / Technical Review` | `Requirement Received` |
| `Qualified Inquiry` | `Requirement Qualified` |
| `Quotation Sent` | `Quotation Sent` |
| `Order Received` | `Order Received` |
| `Closed - Ordered` | `Order Received` |
| `Closed - Not Ordered` | `Closed – Not Ordered` |

Source: `backend/app/modules/crm/routes/inquiries.py:74`. No status maps to the stage `Negotiation`. The stage guards and the stage log are described in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md).

### 4.3 Transitions

The code does not enforce an order between statuses. Any status in the list can be set from any other, subject to the checks below. The order of the list matters only to decide whether a change is a move back (section 4.5) (`backend/app/modules/crm/routes/inquiries.py:370`).

| From | To | Trigger | What the code does | Source |
|---|---|---|---|---|
| (new) | any status in the list | Create | Stage set from the map; if the status is "Closed - Not Ordered" a lost reason is required first; `closed_at` stamped when the status is a closed one | `backend/app/modules/crm/routes/inquiries.py:229`, `backend/app/modules/crm/routes/inquiries.py:239`, `backend/app/modules/crm/routes/inquiries.py:242` |
| any | any other | Status dropdown on the Info tab, or the Edit form | PATCH with the new status; the stage follows (`STATUS_STAGE`); the change appears in the Info Update timeline entry and, when the mapped stage differs from the current one, in a stage log entry "Stage updated" | `backend/app/modules/crm/routes/inquiries.py:364`, `backend/app/modules/crm/routes/inquiries.py:401` |
| any | `Closed - Not Ordered` | Lost-reason dialog, or the form when a reason already exists | Needs a valid lost reason (section 4.4); `closed_at` stamped | `backend/app/modules/crm/routes/inquiries.py:356`, `backend/app/modules/crm/services/opportunity.py:82` |
| any | `Order Received` or `Closed - Ordered` | Status dropdown | `closed_at` stamped (the record counts as won) | `backend/app/modules/crm/services/opportunity.py:43`, `backend/app/modules/crm/services/opportunity.py:104` |
| `Closed - Ordered` or `Closed - Not Ordered` or `Order Received` | an open status | Status dropdown ("reopen") | Allowed; `closed_at` is cleared; lost fields are left as they were | `backend/app/modules/crm/routes/inquiries.py:362`, `backend/app/modules/crm/services/opportunity.py:108` |
| any | `Closed - Ordered` (status) and `Order Received` (stage) | `mark_won`, called when a sales order is confirmed | Written with a stage log entry "Sales Order confirmed" and an audit entry `sales_order_confirmed`. No caller in the source (section 15) | `backend/app/modules/crm/services/won.py:46`, `backend/app/modules/crm/services/won.py:67` |

A closed inquiry can be reopened by anyone allowed to change it; the code comment records the owner decisions of 2026-10-31 that status may move back and a closed inquiry may be reopened (`backend/app/modules/crm/routes/inquiries.py:362`).

### 4.4 Won and lost

| Item | Rule | Source |
|---|---|---|
| Lost | The stage `Closed – Not Ordered` or the status `Closed - Not Ordered` | `backend/app/modules/crm/services/opportunity.py:39` |
| Won | The status `Closed - Ordered` or the stage `Order Received` (so the status `Order Received` also counts as won) | `backend/app/modules/crm/services/opportunity.py:43` |
| Closed | Lost or won. `closed_at` is set to now the first time the record is closed and cleared when it is open again | `backend/app/modules/crm/services/opportunity.py:104` |
| Lost reasons | `price` "Price too high"; `technical` "Technical / specification not met"; `delivery` "Delivery period too long"; `budget_dropped` "Budget dropped / requirement cancelled"; `competitor` "Lost to a competitor"; `no_response` "No response from the customer"; `other` "Other" | `backend/app/modules/crm/services/opportunity.py:24` |
| Lost needs | A reason code. Reason `competitor` also needs the competitor's name. Reason `other` also needs remarks | `backend/app/modules/crm/services/opportunity.py:82` |
| Where checked | On create, on every PATCH (against the values as they will be after the save), and on `POST /stages` for the stage `Closed – Not Ordered` | `backend/app/modules/crm/routes/inquiries.py:239`, `backend/app/modules/crm/routes/inquiries.py:356`, `backend/app/modules/crm/routes/inquiries.py:714` |

Messages (exact):

- "Closing this inquiry as not ordered needs a lost reason — pick why it was lost (Price too high, Technical / specification not met, Delivery period too long, Budget dropped / requirement cancelled, Lost to a competitor, No response from the customer, Other)." (`backend/app/modules/crm/services/opportunity.py:88`)
- "'<code>' isn't a lost reason. Pick one of: price, technical, delivery, budget_dropped, competitor, no_response, other." (`backend/app/modules/crm/services/opportunity.py:92`)
- "The inquiry was lost to a competitor — enter the competitor's name." (`backend/app/modules/crm/services/opportunity.py:94`)
- "Lost reason is 'Other' — describe the reason in Lost remarks." (`backend/app/modules/crm/services/opportunity.py:96`)

The win/loss report counts a closed inquiry as won when `is_won` is true and as lost otherwise, using `closed_at` and `expected_value`. A lost inquiry whose reason code is empty is listed as "Not recorded (closed before reasons were required)". The forecast report lists open inquiries weighted by `probability`. Both reports need the CRM Dashboard tab and are described in [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md) (`backend/app/modules/crm/routes/opportunity.py:50`, `backend/app/modules/crm/routes/opportunity.py:83`, `backend/app/modules/crm/routes/opportunity.py:96`).

### 4.5 Moving a status back

When the status moves to an earlier position in the status list (for example from "Quotation Sent" to "Lead", or from "Closed - Not Ordered" to "Closed - Ordered", which is position 8 to 7) and R&D still holds the requirement, the requirement is taken back from R&D. This is refused with a 409 once R&D has started work. Details and messages are in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) (`backend/app/modules/crm/routes/inquiries.py:370`, `backend/app/modules/crm/routes/inquiries.py:373`). A status move back does not ask for a reason; the reason text used for the take-back note is "status changed to <status>" (`backend/app/modules/crm/routes/inquiries.py:376`).

```mermaid
stateDiagram-v2
    [*] --> Lead: create (default)
    Lead --> RequirementReceived
    RequirementReceived --> RnDTechnicalReview
    RnDTechnicalReview --> QualifiedInquiry
    QualifiedInquiry --> QuotationSent
    QuotationSent --> OrderReceived
    OrderReceived --> ClosedOrdered
    ClosedOrdered --> [*]
    QuotationSent --> ClosedNotOrdered: lost reason required
    ClosedNotOrdered --> [*]
    ClosedOrdered --> QuotationSent: reopen
    ClosedNotOrdered --> Lead: reopen
```

The diagram shows the intended order of the list. The code allows any status to follow any other.

## 5. Creating, editing and deleting

### 5.1 Create (`POST /crm/inquiries`)

The steps run in this order (`backend/app/modules/crm/routes/inquiries.py:203`).

1. The user needs `crm:inquiries_tenders:create` (`backend/app/modules/crm/routes/inquiries.py:208`).
2. The organization must exist: "Customer Organization not found" (404). The contact must belong to that organization: "org_contact_id does not belong to the specified customer organization" (422) (`backend/app/modules/crm/routes/inquiries.py:210`, `backend/app/modules/crm/routes/inquiries.py:213`).
3. Stage and status must be in the coded lists (section 11) (`backend/app/modules/crm/routes/inquiries.py:219`).
4. The priority is normalised; a priority or status the user's roles do not offer is refused by role visibility (`backend/app/modules/crm/routes/inquiries.py:223`, `backend/app/modules/crm/routes/inquiries.py:225`).
5. The stage is set from the status map. The inquiry date defaults to today and must not be in the future (`backend/app/modules/crm/routes/inquiries.py:229`, `backend/app/modules/crm/routes/inquiries.py:230`).
6. The BD owner is set to the logged-in user (`backend/app/modules/crm/routes/inquiries.py:233`).
7. Probability, lost reason code, owners and follow-up assignee are validated; the number is generated; the row is added and flushed (`backend/app/modules/crm/routes/inquiries.py:235`, `backend/app/modules/crm/routes/inquiries.py:240`).
8. The additional products are written in order (`backend/app/modules/crm/routes/inquiries.py:246`).
9. A stage log entry "Inquiry created" is written. If a next follow-up date was sent, an activity of type "Follow-up" is also created (`backend/app/modules/crm/routes/inquiries.py:251`, `backend/app/modules/crm/routes/inquiries.py:252`).
10. An audit entry `created` is written: "Inquiry <number> created by <name>." (`backend/app/modules/crm/routes/inquiries.py:258`).
11. Notifications are sent (section 10) and the transaction is committed (`backend/app/modules/crm/routes/inquiries.py:260`, `backend/app/modules/crm/routes/inquiries.py:282`).

The create form sends the whole form state with empty values removed (`frontend/src/components/crm/InquiryForm.tsx:354`, `frontend/src/components/crm/InquiryForm.tsx:375`). After creating, the browser goes to the new inquiry's detail page (`frontend/src/app/dashboard/crm/inquiries/new/page.tsx:60`).

### 5.2 Edit (`PATCH /crm/inquiries/{id}`)

The user needs `crm:inquiries_tenders:edit`, the inquiry inside the view scope, and the inquiry inside the Edit scope (`backend/app/modules/crm/routes/inquiries.py:305`, `backend/app/modules/crm/routes/inquiries.py:310`, `backend/app/modules/crm/routes/inquiries.py:311`). The order of the checks, each with its message (section 11):

1. A changed BD owner is refused (`backend/app/modules/crm/routes/inquiries.py:327`).
2. A change to the Customer Requirement text after a send to R&D is refused; use Change requirement (`backend/app/modules/crm/routes/inquiries.py:334`).
3. Stage and status must be in the coded lists, but a legacy value sent back unchanged passes (`backend/app/modules/crm/routes/inquiries.py:338`).
4. A changed priority or status must be offered to the user's roles (`backend/app/modules/crm/routes/inquiries.py:342`).
5. Money fields are silently dropped for a user without Prices & margins, so a save of the form never wipes them (`backend/app/modules/crm/routes/inquiries.py:346`).
6. An explicit stage change needs `crm:inquiries_tenders.stage:edit`, and a move back needs a reason (see [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md)) (`backend/app/modules/crm/routes/inquiries.py:347`).
7. Probability, lost reason code, owners and the lost details are checked as they will be after the save (`backend/app/modules/crm/routes/inquiries.py:353`).
8. A changed organization or contact must be consistent (`backend/app/modules/crm/routes/inquiries.py:358`).
9. A status change updates the stage from the map (`backend/app/modules/crm/routes/inquiries.py:364`).
10. The take-back from R&D runs when the status or stage moved back (`backend/app/modules/crm/routes/inquiries.py:372`).

What is written: all changed fields except the stage go into one `inquiry_spec` audit row (action `spec_revision`, old and new values as JSON, summary "<name> updated requirement spec: <fields>."), shown as one "Info Update" in the timeline. A stage change writes a stage log entry. A stage change also calls the bell helpers with the types `inquiry_stage_updated`; these deliver nothing (section 10) (`backend/app/modules/crm/routes/inquiries.py:377`, `backend/app/modules/crm/routes/inquiries.py:397`, `backend/app/modules/crm/routes/inquiries.py:401`, `backend/app/modules/crm/routes/inquiries.py:404`). The additional products are a full replace of what the form last sent (`backend/app/modules/crm/routes/inquiries.py:389`).

The Info tab revision list counts only edits to `product_spec`, `requirement_desc` and `project_details` (`backend/app/modules/crm/routes/inquiries.py:633`, `backend/app/modules/crm/routes/inquiries.py:636`). Revisions are numbered `Rev-1`, `Rev-2` ... in time order and returned newest first; changes where old and new are both blank are skipped; the `expected_value` entries are blanked for a user without Prices & margins (`backend/app/modules/crm/routes/inquiries.py:661`, `backend/app/modules/crm/routes/inquiries.py:669`, `backend/app/modules/crm/routes/inquiries.py:675`).

### 5.3 Delete (`DELETE /crm/inquiries/{id}`)

| Step | Rule | Source |
|---|---|---|
| Permission | View on the tab, then `ensure_can_delete`: the `delete` tick on Inquiries & Tenders, and only the creator may delete unless the user is an admin | `backend/app/modules/crm/routes/inquiries.py:425`, `backend/app/modules/crm/routes/inquiries.py:431`, `backend/app/core/permissions.py:139` |
| Scope | The inquiry must be inside the view scope | `backend/app/modules/crm/routes/inquiries.py:430` |
| Link check | Refused with 409 when a sales order, a PM project, an R&D offer request, R&D requirement tasks or an R&D project still point at the inquiry | `backend/app/modules/crm/routes/inquiries.py:432`, `backend/app/modules/crm/services/stage_guard.py:76` |
| Effect | Soft delete (`is_deleted`, `deleted_at`); the inquiry's follow-ups and documents are soft-deleted with it; audit entry `deleted`; the code also calls the bell helpers, which deliver nothing (section 10) | `backend/app/modules/crm/routes/inquiries.py:434`, `backend/app/modules/crm/routes/inquiries.py:439`, `backend/app/modules/crm/routes/inquiries.py:440` |

Quotations are not touched by the delete. They become unreachable through their parent URL because the loader returns 404 for a deleted inquiry (`backend/app/modules/crm/services/quotation_parent.py:59`).

The delete button in the page shows only for a user who passes `canDelete('crm', 'inquiries_tenders', created_by_id)`; the confirm popup is titled "Delete this inquiry?" with the message "Delete inquiry <number>? This action cannot be undone." (`frontend/src/components/crm/InquiryDetailPanel.tsx:139`, `frontend/src/components/crm/InquiryDetailPanel.tsx:390`). The message is shown although the delete is a soft delete.

## 6. Routes

All routes are under the prefix `/crm/inquiries` (`backend/app/modules/crm/routes/inquiries.py:45`). "View" means the tab view tick `crm:inquiries_tenders:view` (`require_tab_access`). Feature keys are written `crm:inquiries_tenders.<feature>:<action>`.

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /crm/inquiries` | View; rows inside the view scope | List. Parameters `search`, `status`, `org_id`, `skip`, `limit` (default 200); newest id first; money blanked without Prices & margins | `backend/app/modules/crm/routes/inquiries.py:162` |
| `POST /crm/inquiries` | `crm:inquiries_tenders:create` | Create | `backend/app/modules/crm/routes/inquiries.py:203` |
| `GET /crm/inquiries/{id}` | View; in scope | Detail with `sales_order_number` and `can_change` | `backend/app/modules/crm/routes/inquiries.py:287` |
| `PATCH /crm/inquiries/{id}` | `crm:inquiries_tenders:edit`; in view scope and Edit scope | Update | `backend/app/modules/crm/routes/inquiries.py:300` |
| `DELETE /crm/inquiries/{id}` | View plus delete rule | Soft delete | `backend/app/modules/crm/routes/inquiries.py:421` |
| `GET /crm/inquiries/{id}/audit` | `crm:inquiries_tenders.timeline:view`; in scope | Audit log rows of the inquiry, oldest first | `backend/app/modules/crm/routes/inquiries.py:454` |
| `GET /crm/inquiries/{id}/spec-revisions` | View; in scope | Info-tab revisions; `requirement_only=true` keeps only the three requirement fields | `backend/app/modules/crm/routes/inquiries.py:636` |
| `GET /crm/inquiries/{id}/stages` | `crm:inquiries_tenders.timeline:view`; in scope | Stage log entries, oldest first | `backend/app/modules/crm/routes/inquiries.py:678` |
| `POST /crm/inquiries/{id}/stages` | `crm:inquiries_tenders.stage:edit`; in scope and Edit scope | Add a stage entry and set the stage (no UI calls it) | `backend/app/modules/crm/routes/inquiries.py:693` |
| `POST /crm/inquiries/{id}/technical-offer-request` | `crm:inquiries_tenders.send_tor:create`; in scope | Send the requirement to R&D | `backend/app/modules/crm/routes/inquiries.py:552` |
| `POST /crm/inquiries/{id}/change-requirement` | `send_tor:create` and `crm:inquiries_tenders:edit`; in scope and Edit scope | Change the requirement after a send | `backend/app/modules/crm/routes/inquiries.py:568` |
| `GET /crm/inquiries/{id}/requirement-movements` | View; in scope | Every send to R&D with the R&D request | `backend/app/modules/crm/routes/inquiries.py:618` |
| `POST /crm/inquiries/{id}/mom-docx`, `POST /crm/inquiries/{id}/mom-pdf` | `crm:inquiries_tenders.followups:print`; in scope | Minutes-of-meeting export, see [technical-offers-and-mom.md](technical-offers-and-mom.md) | `backend/app/modules/crm/routes/inquiries.py:785`, `backend/app/modules/crm/routes/inquiries.py:809` |
| `GET /crm/opportunity/meta` | View on Organizations or Inquiries & Tenders | Lost reasons and the CRM users for owner pickers | `backend/app/modules/crm/routes/opportunity.py:32` |
| `GET /crm/opportunity/win-loss`, `GET /crm/opportunity/forecast` | `crm:dashboard:view`; rows inside the view scope | Reports, see [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md) | `backend/app/modules/crm/routes/opportunity.py:50`, `backend/app/modules/crm/routes/opportunity.py:96` |

The route files `workflow.py` (quotations, technical offers) and `activities.py` add more routes under `/crm/inquiries/{id}/...`; they are in the documents named above. See the [CRM API reference](../../03-reference/api/crm.md) for the complete generated list.

The list search matches the start of a word in product, BD owner, sales engineer, railway zone, division, lead source, status, stage, product category, delivery location, follow-up assignee and priority, and the customer organization name; the inquiry number matches anywhere in the text. The long requirement text is not searched (`backend/app/modules/crm/routes/inquiries.py:177`).

## 7. Numbering

| Item | Format | Source |
|---|---|---|
| Inquiry number (`universal_id`) | `INQ-<yyyymmdd>-<NNNN>`, for example `INQ-20261128-0001`. The date is the server's date at creation. The sequence is the highest number under that date prefix plus one, four digits, and restarts at `0001` each day | `backend/app/modules/crm/routes/inquiries.py:149`, `backend/app/core/sequential_id.py:6` |
| Concurrency | On PostgreSQL a transaction-scoped advisory lock keyed on the prefix serialises two creations in the same instant; the column is also unique | `backend/app/core/sequential_id.py:26`, `backend/app/modules/crm/models/inquiry.py:25` |
| Quotation numbers | `QT-<part after "INQ-">-NN`; see [quotations.md](quotations.md) | `backend/app/modules/crm/services/quotation_parent.py:115` |
| R&D ID and revision | `RDR-<year>-<NNNN>` and `<R&D ID>-R<n>`; see [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | `backend/app/modules/rnd/services/requirements.py:151`, `backend/app/modules/rnd/services/requirements.py:168` |

## 8. Owners and assignment

| Owner | Rules | Source |
|---|---|---|
| BD owner | Always the user who logs the inquiry (`bd_owner_id` and `bd_owner` set from the session). Not picked on the form. A later PATCH that asks for a different `bd_owner_id` is refused: "The BD owner of inquiry <number> is the person who created it (<name or "not recorded">) and can't be changed." The form sends the current value back, which is accepted; both fields are then dropped from the update | `backend/app/modules/crm/routes/inquiries.py:233`, `backend/app/modules/crm/routes/inquiries.py:327`, `backend/app/modules/crm/routes/inquiries.py:331` |
| Sales engineer | Optional user. The owner must be an active user: "The sales engineer picked (user #<id>) isn't an active user — pick someone else." and must have CRM app access: "<name> can't open the CRM module, so they can't be the sales engineer. Pick a CRM user, or give them CRM access in Organization › Role & Permissions." | `backend/app/modules/crm/services/opportunity.py:47`, `backend/app/modules/crm/services/opportunity.py:52` |
| Assign-to rule | A changed owner must satisfy the user's "Assign to" rule for key `crm:inquiries_tenders.sales_engineer` (and `crm:inquiries_tenders.bd_owner` for the BD owner), except owning the inquiry yourself as BD owner. Without a rule a user owns what they log | `backend/app/modules/crm/services/opportunity.py:62`, `backend/app/modules/crm/services/opportunity.py:74`, `backend/app/core/features/crm.py:79` |
| Name columns | `bd_owner` and `sales_engineer` text columns are kept equal to the user's name. A cleared owner clears the name that came from it | `backend/app/modules/crm/services/opportunity.py:76`, `backend/app/modules/crm/services/opportunity.py:78` |
| Follow-up assignee | `followup_assigned_to` text is resolved to a user id when it matches a user (`resolve_user_id`) | `backend/app/modules/crm/routes/inquiries.py:238`, `backend/app/modules/crm/routes/inquiries.py:386` |

The form has no Sales Engineer input (section 2.2), so the Sales Engineer can be set only through the API or an import today. The owners matter for the data scope: a user whose scope is "Own + assigned" sees inquiries where they are creator, BD owner, sales engineer or follow-up assignee (section 9).

### 8a. Sharing files with R&D and from R&D

`POST /crm/documents/{id}/share-with-rnd` marks one inquiry or tender file as shared with R&D (`shared_via_tor` set), so that it appears in the R&D requirement under "From the business team". It is open at any time after the record was sent to R&D, before or after R&D responds, and needs no new send (`backend/app/modules/crm/routes/documents.py:357`, `backend/app/modules/crm/routes/documents.py:385`). The route needs the app `crm`, the Create tick on the feature Documents of Inquiries & Tenders, and the record inside the user's data scope (`backend/app/modules/crm/routes/documents.py:377`, `backend/app/modules/crm/routes/documents.py:378`). It writes an audit entry `document_shared_with_rnd` and sends the notice type `crm_file_shared_with_rnd` ("BD shared a file with R&D", title "BD shared a file on <record number>") to the R&D head or heads, not to the sharer (`backend/app/modules/crm/routes/documents.py:387`, `backend/app/modules/crm/routes/documents.py:392`, `backend/app/core/events/direct_rnd_crm_projects.py:165`).

| Case | Message | Source |
|---|---|---|
| Document deleted | "This document was deleted — refresh the page." (404) | `backend/app/modules/crm/routes/documents.py:372` |
| Organization file | "Only inquiry and tender files can be shared with R&D — organization files aren't part of a requirement." (422) | `backend/app/modules/crm/routes/documents.py:374` |
| File that belongs to R&D | "\"<file>\" is already an R&D file — R&D has it." (409) | `backend/app/modules/crm/routes/documents.py:376` |
| Record not sent to R&D | "This <inquiry or tender> hasn't been sent to R&D yet. Send it to R&D first (Send to R&D on the record); after that any file can be shared with one click." (409) | `backend/app/modules/crm/routes/documents.py:381` |
| Already shared | "\"<file>\" is already shared with R&D — refresh the page." (409) | `backend/app/modules/crm/routes/documents.py:384` |

The other direction is on the R&D side: `POST /rnd/requirement-work/documents/{id}/share-with-bd` stores `shared_with_bd_at` and `shared_with_bd_by_id` on the file, which then shows under Internal Documents of the inquiry or tender for everyone who can see the record there; `DELETE` on the same path takes the share back (the sharer or the R&D head). Only R&D-side files (task, requirement, technical offer and R&D response files) can be shared; the notice type `rnd_file_shared_with_bd` ("R&D shared a file with BD") goes to the BD owner and the creator of the record, not to the sharer (`backend/app/modules/rnd/routes/requirement_work.py:506`, `backend/app/modules/rnd/routes/requirement_work.py:520`, `backend/app/modules/rnd/routes/requirement_work.py:525`, `backend/app/modules/rnd/routes/requirement_work.py:532`, `backend/app/modules/rnd/routes/requirement_work.py:545`, `backend/app/core/events/direct_rnd_crm_projects.py:172`, `backend/app/modules/crm/models/document.py:41`). The R&D screen shows the button "Share with BD" (`frontend/src/components/rnd/RequirementDocumentsTab.tsx:203`). Details of the R&D side belong to the R&D documents.

## 9. Who can do what

### 9.1 Permissions

The CRM tab "Inquiries & Tenders" has the actions view, create, edit, delete, approve, reject, export and print (`backend/app/core/permission_registry.py:92`, `backend/app/core/permission_registry.py:37`). The approve, reject and print ticks guard no screen of their own; they are what Quotations (approve, reject, print) and Follow-ups (print) inherit until a role is customised (`backend/app/core/features/crm.py:28`). The features of the tab are registered in `backend/app/core/features/crm.py`.

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See the list and open an inquiry | `crm:inquiries_tenders:view` | View scope of the role | `backend/app/modules/crm/routes/inquiries.py:170`, `backend/app/modules/crm/routes/inquiries.py:296` |
| Create | `crm:inquiries_tenders:create` | none (the user becomes creator and BD owner) | `backend/app/modules/crm/routes/inquiries.py:208` |
| Edit, change status, change priority | `crm:inquiries_tenders:edit` | View scope and Edit scope | `backend/app/modules/crm/routes/inquiries.py:305`, `backend/app/modules/crm/routes/inquiries.py:311` |
| Move the stage explicitly | `crm:inquiries_tenders.stage:edit` | Edit scope | `backend/app/modules/crm/routes/inquiries.py:347`, `backend/app/modules/crm/routes/inquiries.py:704` |
| Delete | `crm:inquiries_tenders:delete` and being the creator, or admin | View scope | `backend/app/core/permissions.py:139` |
| See the Timeline tab and audit | `crm:inquiries_tenders.timeline:view` | View scope | `backend/app/modules/crm/routes/inquiries.py:458`, `backend/app/modules/crm/routes/inquiries.py:682` |
| See prices (Expected Value) | `crm:inquiries_tenders.prices:view` | | `backend/app/modules/crm/access.py:241` |
| Send or change the requirement to R&D | `crm:inquiries_tenders.send_tor:create` | View scope (and Edit scope for Change requirement) | `backend/app/modules/crm/routes/inquiries.py:557`, `backend/app/modules/crm/routes/inquiries.py:573` |
| See the Customer card (GST, address, contact) | `crm:inquiries_tenders.customer_contact:view` | | `backend/app/core/features/crm.py:68` |
| Export the list | `crm:inquiries_tenders:export` (button) | | `frontend/src/app/dashboard/crm/inquiries/page.tsx:381` |

### 9.2 Data scope

Inquiries are registered with the data scope: the owner column is `created_by_id`, and the "assigned" people are `bd_owner_id`, `sales_engineer_id` and `followup_assigned_to_id`. A person is matched by user id; the display name is used only while the id column is empty (legacy rows) (`backend/app/modules/crm/access.py:92`, `backend/app/modules/crm/access.py:70`).

| Scope level | What the user sees | Source |
|---|---|---|
| `own` | Records they created | `backend/app/core/data_scope.py:219`, `backend/app/core/data_scope.py:220` |
| `assigned` ("Own + assigned") | Created plus the assigned columns above | `backend/app/core/data_scope.py:225` |
| `department` | Plus records created by people of the same department | `backend/app/core/data_scope.py:228` |
| `plant`, `multi_plant` | Plus records created by people of the same plant or plants | `backend/app/core/data_scope.py:240` |
| `organization` | Everything | `backend/app/core/data_scope.py:215` |

The levels are listed in `SCOPE_LEVELS` (`backend/app/core/data_scope.py:36`). A module for which no role of the user sets a scope uses `settings.DEFAULT_DATA_SCOPE`, else `assigned` (`backend/app/core/data_scope.py:91`). An admin sees everything (`backend/app/core/data_scope.py:133`). The setting value in production is in Open questions.

There are two scopes. The View scope (Role > Data access) decides what is listed and opened. The Edit scope (`crm:edit`) decides what the user may change: edit, stage, upload documents, send to R&D changes. The Edit scope defaults to `assigned` and is never wider than the View scope (`backend/app/core/data_scope.py:113`, `backend/app/core/data_scope.py:122`). The refusal messages are in section 11.

An inquiry outside the View scope returns 403: "This inquiry is outside your data access — your scope for this module is '<level label>'. Ask an admin to widen it in Organization › Role & Permissions (Data access column of your role) if you need it." (`backend/app/core/data_scope.py:319`).

The delegates or escalation targets of a live approval step may open a record even outside the scope; no approval entity type is registered for inquiries, so this does not apply to them (`backend/app/core/data_scope.py:264`).

### 9.3 Role-wise visibility

Beyond permissions, each role can hide sections of the form and the page, narrow the coded dropdowns (Priority, Inquiry Status) and hide list columns. Visibility decides what is drawn; the feature ticks still decide who may read the data. The server also refuses a priority or status the role does not offer, but only when the value changes (`backend/app/core/features/crm.py:150`, `backend/app/core/features/crm.py:193`, `backend/app/modules/crm/routes/inquiries.py:342`). The inquiry sections are `inq_company`, `inq_basic`, `inq_product` and `inq_project_details` on the form; `inq_detail_header`, `inq_detail_rnd`, `inq_detail_customer`, `inq_detail_lead`, `inq_detail_product` and one section per sub-tab on the page (`backend/app/core/features/crm.py:157`, `backend/app/core/features/crm.py:168`).

## 10. Notifications

| Moment | What is sent | Source |
|---|---|---|
| Inquiry created | Role event `crm.inquiry_received` "New inquiry received" (default channel bell; reaches members with `inquiries_tenders` view who can open the record); the rule `inquiry_create` of CRM settings, which sends only when its switch "Send this notification" is on (the default in code is off). The code also calls the bell helpers for "New Inquiry Raised" and "Inquiry Created" (types `inquiry_created`); these deliver nothing | `backend/app/modules/crm/routes/inquiries.py:260`, `backend/app/modules/crm/routes/inquiries.py:269`, `backend/app/modules/crm/routes/inquiries.py:273`, `backend/app/modules/crm/routes/inquiries.py:277`, `backend/app/core/events/crm.py:19` |
| Stage changed | Nothing is delivered. The routes call the helpers with the type `inquiry_stage_updated`, which ends in `_updated` and is dropped | `backend/app/modules/crm/routes/inquiries.py:404`, `backend/app/modules/crm/routes/inquiries.py:410` |
| Deleted | Nothing is delivered (type `inquiry_deleted` ends in `_deleted` and is dropped) | `backend/app/modules/crm/routes/inquiries.py:441`, `backend/app/modules/crm/routes/inquiries.py:446` |
| File shared with R&D | Direct notice `crm_file_shared_with_rnd` to the R&D head or heads (section 8a) | `backend/app/modules/crm/routes/documents.py:392` |
| File shared by R&D | Direct notice `rnd_file_shared_with_bd` to the BD owner and the creator (section 8a) | `backend/app/modules/rnd/routes/requirement_work.py:525` |

Why the helpers deliver nothing: `_SUPPRESSED_SUFFIXES` is `_created`, `_updated`, `_deleted`; `broadcast_notification`, `notify_user` and the CRM `broadcast_except` return at once for a type ending in one of them, by the design comment "Record create/update/delete events are not notified at all" (2026-09-30) (`backend/app/utils/notifications.py:88`, `backend/app/utils/notifications.py:91`, `backend/app/utils/notifications.py:182`, `backend/app/utils/notifications.py:207`, `backend/app/modules/crm/services/notify.py:17`). Only the role event and the settings rule are real paths for a new inquiry.

The title of the creation event is "New inquiry <number> — <organization>" and the message "<name> logged inquiry <number> for <organization> (<product>). Open it to qualify the requirement." (`backend/app/modules/crm/routes/inquiries.py:262`). The CRM settings rule `inquiry_create` is "Inquiry created / a new inquiry is created" and is configured in CRM settings; whoever the role event already reached is left out of the rule (`backend/app/modules/crm/settings.py:16`, `backend/app/modules/crm/routes/inquiries.py:281`). R&D-related notifications are in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). The follow-up reminders that mention an inquiry are in [activities-and-followups.md](activities-and-followups.md).

## 11. Rules and limits

Every validation that can block a user on the inquiry screens, with the exact message.

| Rule | Message or behaviour | Source |
|---|---|---|
| Customer organization missing | "Customer Organization not found" (404, create) | `backend/app/modules/crm/routes/inquiries.py:212` |
| Contact of another organization (create) | "org_contact_id does not belong to the specified customer organization" (422) | `backend/app/modules/crm/routes/inquiries.py:216` |
| Organization missing or in the recycle bin (edit) | "Customer Organization #<id> was not found or is in the recycle bin — pick an active customer organization." (404) | `backend/app/modules/crm/routes/inquiries.py:108` |
| Contact does not exist (edit) | "Contact #<id> no longer exists — pick one of <organization>'s contacts, or leave the contact empty." (422) | `backend/app/modules/crm/routes/inquiries.py:117` |
| Contact of another organization (edit) | "Contact '<name>' belongs to <other organization>, not <organization>. When moving this inquiry to <organization>, also pick one of its contacts." (422) | `backend/app/modules/crm/routes/inquiries.py:123` |
| Status or stage outside the list | "'<value>' is not a valid inquiry status. Pick one of: <list>." or "... inquiry stage ..." (422). A value equal to the record's current one passes | `backend/app/modules/crm/routes/inquiries.py:91` |
| Inquiry date in the future | "Inquiry Date <dd-mm-yyyy> is in the future. Enter the day it was actually received (today or earlier)." (422) | `backend/app/modules/crm/routes/inquiries.py:146` |
| Probability outside 0 to 100 | "Probability is <value>% — enter a win probability between 0 and 100%." (422) | `backend/app/modules/crm/routes/inquiries.py:99` |
| Priority not Standard or Urgent | The schema validator rejects the value first. The client receives the 422 body `{"detail": "Validation error", "errors": [...]}`, where the entry's `msg` is "Value error, Priority must be Standard or Urgent." The route-level `parse_priority` message of the same text is reached only for a value the validator accepted | `backend/app/core/priority.py:57`, `backend/app/modules/crm/schemas/inquiry.py:60`, `backend/app/middleware/error_handler.py:111` |
| Role does not offer the priority or status | "<label> '<value>' isn't available to your role — you can pick: <list>. Ask an admin to widen it in <where>." (422) | `backend/app/core/visibility.py:388` |
| BD owner changed | "The BD owner of inquiry <number> is the person who created it (<name or not recorded>) and can't be changed." (422) | `backend/app/modules/crm/routes/inquiries.py:328` |
| Requirement locked after a send | "Customer Requirement was sent to R&D as <reference> — change it with "Change requirement" on the R&D tab, so R&D gets the change as a new revision with a reason." (409) | `backend/app/modules/crm/services/requirement_change.py:64` |
| Lost without a reason, competitor or remarks | The four messages in section 4.4 | `backend/app/modules/crm/services/opportunity.py:88` |
| Outside the Edit scope | "You can see this inquiry but can't edit it — your Edit scope for this module is '<level label>'. Ask an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." The verb is "edit", "change the stage of", "change the requirement of" or similar | `backend/app/core/data_scope.py:294` |
| Outside the View scope | See section 9.2 | `backend/app/core/data_scope.py:319` |
| Delete by a non-creator | "You can only delete an inquiry you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (403) | `backend/app/core/permissions.py:150` |
| Delete with links | "This inquiry can't be deleted: it is linked to <list>. Remove or unlink those first; only a inquiry with no project, order or R&D link can be deleted." (409). The text reads "a inquiry" | `backend/app/modules/crm/services/stage_guard.py:82` |
| Inquiry not found | "Inquiry not found" (404); on the stage list "Inquiry not found — it may have been deleted. Refresh the list." | `backend/app/modules/crm/routes/inquiries.py:309`, `backend/app/modules/crm/routes/inquiries.py:686` |
| Invalid stage on `POST /stages` | "Invalid stage. Must be one of: <stages>" (422) | `backend/app/modules/crm/routes/inquiries.py:706` |
| Form: no organization | "Please select a customer organization." | `frontend/src/components/crm/InquiryForm.tsx:311` |
| Form: no inquiry date | "Please pick the Inquiry Date — the day the customer raised this requirement." | `frontend/src/components/crm/InquiryForm.tsx:315` |
| Form: future date | "Inquiry Date cannot be in the future. Pick the day the customer actually raised it (today or earlier)." | `frontend/src/components/crm/InquiryForm.tsx:319` |
| Form: no lead source | "Please select a lead source." | `frontend/src/components/crm/InquiryForm.tsx:323` |
| Form: no priority | "Please select the Customer Requirement Priority (Standard or Urgent)." | `frontend/src/components/crm/InquiryForm.tsx:327` |
| Form: no status | "Please select a status." | `frontend/src/components/crm/InquiryForm.tsx:331` |
| Form: no product | "Please enter the product." | `frontend/src/components/crm/InquiryForm.tsx:335` |
| Form: no contact | "Please select a contact person, or save the new contact you are adding." | `frontend/src/components/crm/InquiryForm.tsx:339` |
| Form: empty extra product | "Please enter a Product for every additional product row, or remove the empty row." | `frontend/src/components/crm/InquiryForm.tsx:344` |
| Form: duplicate product | "The same Category/Product combination is added more than once. Remove the duplicate before saving." | `frontend/src/components/crm/InquiryForm.tsx:348` |
| Form: new contact incomplete | "Please enter a name for the new contact.", "Please enter a valid email for the new contact.", "Please enter a valid mobile number for the new contact.", "Please enter valid additional mobile numbers / emails for the new contact." | `frontend/src/components/crm/InquiryForm.tsx:211`, `frontend/src/components/crm/InquiryForm.tsx:215`, `frontend/src/components/crm/InquiryForm.tsx:219`, `frontend/src/components/crm/InquiryForm.tsx:223` |

Other limits:

- A list read returns at most the requested `limit` rows (default 200, no cap), skipped by `skip` (`backend/app/modules/crm/routes/inquiries.py:167`).
- The Edit form cannot close an inquiry as not ordered: it has no lost-reason fields, so the save is refused with the lost-reason message unless a reason is already stored. The lost dialog on the Info tab is the way to close it (`frontend/src/components/crm/InquiryForm.tsx:354`, `frontend/src/components/crm/InquiryDetailPanel.tsx:354`).
- Money fields (`expected_value`) are blanked in responses and ignored on save for a user without Prices & margins (`backend/app/modules/crm/access.py:234`, `backend/app/modules/crm/access.py:265`).

## 12. Approvals

An inquiry has no approval workflow and registers no approval entity type. Status, stage, win and loss are set directly by users who may change the record. The only approval attached to an inquiry is the quotation approval (BD Head, Senior manager, Director), described in [quotations.md](quotations.md), and R&D's acceptance of a sent requirement, which is a hand-off gate rather than an approval (see [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md)). The generated [approval types](../../03-reference/approval-types.md) list only `crm.quotation` for CRM.

## 13. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| Customer organization (CRM) | `org_id`, `org_contact_id`; an organization's inquiries and tenders show on its tabs; deleting an organization is refused with 409 while any live inquiry or tender exists; the cascade then reaches only follow-ups and documents attached directly to the organization | `backend/app/modules/crm/models/inquiry.py:27`, `backend/app/modules/crm/services/cascade.py:43`, `backend/app/modules/crm/routes/organizations.py:465` |
| Product master (Products) | `product_id` links on the inquiry and its extra products by exact match | `backend/app/modules/products/linking.py:11` |
| R&D | Send Technical Requirement, R&D ID, revisions, acceptance, questions; see [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | `backend/app/modules/crm/routes/inquiries.py:552` |
| Quotations (CRM) | One parent per quotation; see [quotations.md](quotations.md) | `backend/app/modules/crm/models/inquiry.py:130` |
| Sales (historic orders) | `sales_order_number` on the detail; a linked order blocks deleting the inquiry. The Sales module was retired on 2026-10-30 per code comments | `backend/app/modules/crm/routes/inquiries.py:54`, `backend/app/modules/crm/services/stage_guard.py:3` |
| Projects | A PM project may name an inquiry as its CRM source; such a project blocks deleting the inquiry | `backend/app/modules/projects/routes/project.py:278`, `backend/app/modules/crm/services/stage_guard.py:27` |
| Main dashboard analytics | The count of open inquiries excludes the statuses "Closed - Ordered", "Closed - Not Ordered", "Closed – Not Ordered", "Order Received" and "Under Production" | `backend/app/modules/main/routes/analytics.py:33`, `backend/app/modules/main/routes/analytics.py:73` |
| Bulk import | `bulk_import_ref` lets a re-import update the same inquiry; see [bulk-import.md](bulk-import.md) | `backend/app/modules/crm/models/inquiry.py:38` |
| Follow-ups | Creating an inquiry with `next_followup_date` adds a "Follow-up" activity; see [activities-and-followups.md](activities-and-followups.md) | `backend/app/modules/crm/routes/inquiries.py:252` |

## 14. Code observations

These are behaviours that look inconsistent or unused. They are recorded as the code is today.

1. **Status `Order Received` is counted as won but listed as open.** `is_won` is true for the stage `Order Received`, and the status `Order Received` maps to that stage, so such an inquiry gets `closed_at`, counts in the win/loss report and leaves the forecast. The list chip rule treats only statuses starting with "Closed" as closed, so the same inquiry still counts under "Inquiries". The main dashboard analytics already treats "Order Received" as closed (`backend/app/modules/crm/services/opportunity.py:43`, `backend/app/modules/crm/routes/opportunity.py:99`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:73`, `backend/app/modules/main/routes/analytics.py:33`).
2. **The docstring of `opportunity.py` says "Stages stay forward-only", but the stage guard allows moving back with a reason** (owner decision 2026-10-31) (`backend/app/modules/crm/services/opportunity.py:10`, `backend/app/modules/crm/services/stage_guard.py:3`).
3. **A status move back asks for no reason and writes a stage log entry "Stage updated", not "Stage moved back".** The stage is synchronised from the status after the stage guard has run, so `moved_back` is false for that path (`backend/app/modules/crm/routes/inquiries.py:349`, `backend/app/modules/crm/routes/inquiries.py:364`, `backend/app/modules/crm/routes/inquiries.py:402`).
4. **Stage and status can diverge.** `POST /stages` sets the stage without touching the status. No screen calls it for an inquiry (`backend/app/modules/crm/routes/inquiries.py:722`, `frontend/src/lib/api.ts:574`).
5. **Reopening keeps the lost reason.** `stamp_closed` clears only `closed_at`. The Info tab keeps showing the old lost reason, and closing the inquiry again as not ordered skips the dialog because a reason code is already stored (`backend/app/modules/crm/services/opportunity.py:108`, `frontend/src/components/crm/InquiryDetailPanel.tsx:354`).
6. **Fields with no input.** Sales Engineer, Expected Value, Win Probability, Expected Order Date, Budget, delivery date and location, inspection and warranty requirements, Requirement Summary and all follow-up columns exist in the model but have no input in the current form. The forecast and win/loss reports still read `expected_value`, `probability` and `expected_order_date`, so inquiries created through the form carry no value for them (`backend/app/modules/crm/routes/opportunity.py:104`, `frontend/src/components/crm/InquiryForm.tsx:354`).
7. **Follow-up on create only.** An activity is created from `next_followup_date` on create but not when the date is changed in a PATCH (`backend/app/modules/crm/routes/inquiries.py:252`, `backend/app/modules/crm/routes/inquiries.py:384`).
8. **`budget` is not masked.** `INQUIRY_MONEY_FIELDS` lists only `expected_value`; `budget` is returned to a user without Prices & margins (`backend/app/modules/crm/access.py:234`, `backend/app/modules/crm/models/inquiry.py:74`).
9. **The Info tab shows the system created date, not `inquiry_date`** (section 2.3).
10. **The delete message says "cannot be undone"** although the delete is a soft delete with no restore screen in this module (`frontend/src/components/crm/InquiryDetailPanel.tsx:393`).
11. **Delete-link message grammar.** "only a inquiry with no project ..." (`backend/app/modules/crm/services/stage_guard.py:84`).
12. **No-op functions with no caller in the source.** `ensure_no_live_order` and `ensure_not_with_sales` return nothing and nothing calls them (`backend/app/modules/crm/services/stage_guard.py:14`, `backend/app/modules/crm/services/stage_guard.py:21`).
13. **`mark_won` has no caller.** See section 15.
14. **The "Under Production" colour entry** belongs to a status no list offers (`frontend/src/components/crm/constants.ts:154`).
15. **The status-based Edit scope.** The status dropdown on the Info tab needs only the Edit tick and Edit scope; it does not need the `stage` feature although it changes the stage (`backend/app/modules/crm/routes/inquiries.py:347`, `backend/app/modules/crm/routes/inquiries.py:364`).
16. **A quotation outcome does not move the inquiry.** Sending, approving or accepting a quotation changes only the quotation's own status. Moving the inquiry to "Quotation Sent" or "Closed - Ordered" is a separate manual step (`backend/app/modules/crm/services/quotation_status.py:379`, `backend/app/modules/crm/services/quotation_status.py:389`).
17. **Share with R&D checks less than the screen.** The button is shown only when the Edit scope covers the record (`changeable`) and the Create tick on Documents is held, but the route checks the Create tick and the View scope only; the upload route also calls `ensure_can_attach` (the Edit scope), the share route does not (`frontend/src/components/crm/InquiryDetailPanel.tsx:360`, `backend/app/modules/crm/routes/documents.py:377`, `backend/app/modules/crm/routes/documents.py:378`, `backend/app/modules/crm/routes/documents.py:133`).
18. **The document list returns every file of the record.** `GET /crm/documents` filters on the record only; it does not filter on `shared_with_bd_at` or on the R&D sub-module values. The Internal Documents folder hides R&D files that were not shared, in the browser only (`backend/app/modules/crm/routes/documents.py:101`, `backend/app/modules/crm/routes/documents.py:107`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1492`).

## 15. Not built or switched off

| Item | What the code shows | Source |
|---|---|---|
| Automatic win on sales-order confirmation | `mark_won` exists and writes the stage log and audit entries, but no `.py` file imports or calls `crm.services.won`; the only other mention is a comment in `opportunity.py` | `backend/app/modules/crm/services/won.py:33`, `backend/app/modules/crm/services/opportunity.py:12` |
| Stage picker for an inquiry | The comment in the page says the stage is shown by a stage bar, but no stage bar is drawn on the inquiry page. The tender page draws one | `frontend/src/components/crm/InquiryDetailPanel.tsx:250`, `frontend/src/components/crm/TenderDetailPanel.tsx:226` |
| Order lock on a linked sales order | Both lock functions return nothing since the Sales retirement | `backend/app/modules/crm/services/stage_guard.py:14`, `backend/app/modules/crm/services/stage_guard.py:21` |
| Restore of a deleted inquiry | The quotation loaders say "restore it before working on its quotations", but this module has no restore route for inquiries | `backend/app/modules/crm/services/quotation_parent.py:70` |
| Draft of a new inquiry | The tender form saves a draft; the inquiry form does not | `frontend/src/components/crm/TenderForm.tsx:190` |
| Inquiry approval | None (section 12) | |

## Open questions

1. **Production value of the default data scope.** `settings.DEFAULT_DATA_SCOPE` decides the scope for roles that store none; the code falls back to `assigned`. Looked at `backend/app/core/data_scope.py:91`; the configured value is not in the code.
2. **Who closes an inquiry as ordered.** With no caller of `mark_won`, closing as ordered is manual. Looked at: all Python files for `crm.services.won`; the Sales module comments say it was retired on 2026-10-30. The owner should confirm whether a new hook (for example from a project created from a quotation) is planned.
3. **Whether `Negotiation` should stay a stage.** The stage list holds it, no status maps to it, and the colour map lacks it. Looked at: `backend/app/modules/crm/routes/inquiries.py:63`, `backend/app/modules/crm/routes/inquiries.py:74`.
4. **Whether Sales Engineer, Expected Value, Probability and Expected Order Date should return to the form.** The pipeline reports read them. Looked at: `frontend/src/components/crm/InquiryForm.tsx` and `backend/app/modules/crm/routes/opportunity.py`.
5. **Whether `Order Received` as a status should count as closed in the list chips**, to match the reports (observation 1).
6. **Role and scope settings of live roles.** Which roles hold `crm:inquiries_tenders.stage:edit`, `crm:edit` and the Prices & margins feature is held in the database, not in the code.
