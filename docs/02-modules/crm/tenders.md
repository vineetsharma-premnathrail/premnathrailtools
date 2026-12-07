---
doc_id: ERP-MOD-CRM-006
title: CRM - Tenders
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development users, tender team, sales managers, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/tenders.py, backend/app/modules/crm/schemas/tender.py, backend/app/modules/crm/models/tender.py, backend/app/modules/crm/services/stage_guard.py, backend/app/modules/crm/services/won.py, backend/app/modules/crm/services/technical_offer.py, backend/app/modules/crm/services/requirement_movement.py, backend/app/modules/crm/access.py, backend/app/tasks/tender_deadline_reminders.py, backend/app/tasks/followup_reminders.py, backend/app/core/events/crm.py, backend/app/core/features/crm.py, frontend/src/app/dashboard/crm/tenders/, frontend/src/app/dashboard/crm/inquiries/page.tsx, frontend/src/components/crm/TenderForm.tsx, frontend/src/components/crm/TenderDetailPanel.tsx, frontend/src/components/crm/constants.ts, frontend/src/components/crm/ui.tsx, backend/app/modules/crm/routes/documents.py, frontend/src/components/crm/CrmDocumentFolder.tsx
---

# CRM - Tenders

This document covers the tender: a published tender notice (for example a railway tender) that the company may bid for. It describes the screens, every field, the status and stage values, the rules for a published tender, the duplicate rule, stage moves, the deadline reminders, and the hand-off points to R&D, quotations and the won/lost close. The inquiry, which shares the same list screen and many rules, is in [inquiries.md](inquiries.md). The stage guards, the stage log and the cascades are in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md). Sending the requirement to R&D is in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). Quotations (the price bid), follow-ups, documents and technical offers are described in [quotations.md](quotations.md), [activities-and-followups.md](activities-and-followups.md), [document-library.md](document-library.md) and [technical-offers-and-mom.md](technical-offers-and-mom.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

A tender is a second kind of opportunity next to the inquiry: Customer > BD > R&D, then a price bid. The record is the row `crm_tenders` (`backend/app/modules/crm/models/inquiry.py` holds the quotation that hangs off it; the tender model is `backend/app/modules/crm/models/tender.py:22`). A tender has no tab of its own in the permission matrix: it shares the tab "Inquiries & Tenders" and every feature of that tab, and quotations exist on both (`backend/app/core/features/crm.py:7`). The price bid of a tender is a quotation whose parent is the tender; its number is `QT-TND-<tender number suffix>-NN` (`backend/app/modules/crm/services/quotation_parent.py:115`).

## 2. Screens and tabs

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Inquiries & Tenders list | `/dashboard/crm/inquiries?type=tender` | The shared list; the Type filter "Tenders" shows tenders. Rows open the tender in place with `?id=<signed ref>&type=tender` | `frontend/src/app/dashboard/crm/inquiries/page.tsx:120`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:331` |
| `/dashboard/crm/tenders` | redirect | Replaces itself with the list (with `?id=` and `type=tender` when an id was given) | `frontend/src/app/dashboard/crm/tenders/page.tsx:12` |
| `/dashboard/crm/tenders/new` | redirect | Replaces itself with `/dashboard/crm/inquiries/new?type=tender` | `frontend/src/app/dashboard/crm/tenders/new/page.tsx:10` |
| New tender | `/dashboard/crm/inquiries/new?type=tender` | The new-record page with the toggle set to tender; button "Create Tender" | `frontend/src/app/dashboard/crm/inquiries/new/page.tsx:20`, `frontend/src/app/dashboard/crm/inquiries/new/page.tsx:71` |
| Tender detail | `/dashboard/crm/tenders/[id]` and embedded in the list | Header with stage bar, R&D card, sub-tabs, edit mode | `frontend/src/app/dashboard/crm/tenders/[id]/page.tsx:10`, `frontend/src/components/crm/TenderDetailPanel.tsx:50` |

After a tender is created the browser goes to `/dashboard/crm/tenders/<signed ref>` (`frontend/src/app/dashboard/crm/inquiries/new/page.tsx:75`).

### 2.1 List behaviour for tenders

The list columns are shared with inquiries (ID, Customer Organization, Product, Created Date, Created By). For a tender row, "Product" shows the tender category, or "Not provided"; the row title is the tender name, else the tender number (`frontend/src/app/dashboard/crm/inquiries/page.tsx:233`). The tender-specific count chips:

| Chip | Rule | Source |
|---|---|---|
| Tenders published | Every tender whose status is not "Tender Cancelled" | `frontend/src/app/dashboard/crm/inquiries/page.tsx:83` |
| Tender participation | Status is "Tender Participation" or any later status in the status order, and not "Tender Cancelled" | `frontend/src/app/dashboard/crm/inquiries/page.tsx:86` |
| Pending tenders | Status does not start with "Closed" and is not "Tender Cancelled" (so "LOA / Order Received" is pending) | `frontend/src/app/dashboard/crm/inquiries/page.tsx:89` |

The search sent to the API matches the start of a word in tender name, authority, portal, type, category, status, stage, zone, division and workshop, and the customer organization name; the tender number and the tender universal id match anywhere (`backend/app/modules/crm/routes/tenders.py:139`).

### 2.2 The tender form (`TenderForm`)

Two columns (`frontend/src/components/crm/TenderForm.tsx:337`). A new tender keeps a draft in the browser (`useFormDraft` key `crm-tender-new`) and a banner offers to restore it after a refresh; the draft is cleared after a successful save (`frontend/src/components/crm/TenderForm.tsx:190`, `frontend/src/components/crm/TenderForm.tsx:306`, `frontend/src/components/crm/TenderForm.tsx:335`).

| Section (visibility key) | Fields | Source |
|---|---|---|
| Tender Information (`tnd_info`) | Tender Number, Tender Name (both required when published, section 4.2), Tender Authority, Tender Portal (GeM, IREPS, CPP Portal, eProcure, Direct, Other; "Other" opens a text box), Tender Type (Open, Limited, Single, Global), Tender Value (hidden without Prices & margins), Currency (INR, USD, EUR; default INR), Status, Tender Details, Current Status | `frontend/src/components/crm/TenderForm.tsx:339`, `frontend/src/components/crm/constants.ts:204`, `frontend/src/components/crm/constants.ts:206`, `frontend/src/components/crm/constants.ts:208` |
| Key Dates (`tnd_dates`) | Publish Date, Document Download Date, Submission Date, Tender Closing Date and Time (a date picker plus a time input, default time 00:00). Publish Date and Closing Date are required when published | `frontend/src/components/crm/TenderForm.tsx:400`, `frontend/src/components/crm/TenderForm.tsx:412` |
| Basic Information (`tnd_basic`) | Internal Tender ID (read-only; "Auto-generated on save" or a preview), Created Date (required), Priority (required) | `frontend/src/components/crm/TenderForm.tsx:423` |
| Customer Organization & Contact (`tnd_customer`) | Customer Organization (searchable, required, locked when opened from an organization), Contact Person (optional; "+ Add New Contact" with Name required, Designation, Mobile, Email; saved with the tender) | `frontend/src/components/crm/TenderForm.tsx:446`, `frontend/src/components/crm/TenderForm.tsx:457` |

Details:

- A new contact typed in the form is created on the organization when the tender is saved, unless a contact with the same name already exists, in which case that contact is used. The tender form does not check for matches on mobile or email (the inquiry form does) (`frontend/src/components/crm/TenderForm.tsx:270`).
- Choosing the organization copies its railway zone and division workshop into the tender on a new tender only (`frontend/src/components/crm/TenderForm.tsx:225`).
- The Closing Date and Time is sent as `closing_at` = `<date>T<time>:00` (wall-clock time, no zone); a blank time becomes 00:00. Clearing the date on an edit sends `null` (`frontend/src/components/crm/TenderForm.tsx:291`).
- The form never sends `bd_owner`; the server sets it (`frontend/src/components/crm/TenderForm.tsx:295`).
- The tender number preview is `TND-<yyyymmdd>-<number of tenders returned by the list call + 1, 4 digits>`. The form calls the list with no parameters, so the API default limit of 200 applies. It is only a hint, not the server's per-day sequence; the server computes the real number (`frontend/src/components/crm/TenderForm.tsx:199`).
- Many fields exist in the model but have no input in the form or any other screen (section 13).

### 2.3 The tender detail page (`TenderDetailPanel`)

| Part | Content | Source |
|---|---|---|
| Header | Tender number (internal), status pill, title = tender name, else the organization name, else "Tender" | `frontend/src/components/crm/TenderDetailPanel.tsx:206` |
| Stage bar | `StageProgress`: "Stage <n> of <total>", the stage name and a percent, with a pop-up list of stages. Clickable only for a user who may change the record and holds `crm:inquiries_tenders.stage:edit`; earlier stages are clickable too (move back) | `frontend/src/components/crm/TenderDetailPanel.tsx:226`, `frontend/src/components/crm/ui.tsx:183`, `frontend/src/components/crm/ui.tsx:245` |
| Buttons | "← Back", "Send Technical Requirement to R&D" (feature `send_tor` create), Edit (Edit tick plus Edit scope), Delete (delete rule) | `frontend/src/components/crm/TenderDetailPanel.tsx:241`, `frontend/src/components/crm/TenderDetailPanel.tsx:253` |
| R&D card and banner | Same components as the inquiry; see [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | `frontend/src/components/crm/TenderDetailPanel.tsx:266` |
| Tabs | Info, Documents, Technical Offers, Quotations, Dates, Follow Ups, Timeline. Each tab other than Info needs its feature view tick (Dates uses `tender_dates`) and the role visibility toggle | `frontend/src/components/crm/TenderDetailPanel.tsx:46`, `frontend/src/components/crm/TenderDetailPanel.tsx:125` |
| Documents tab and R&D file sharing | Same behaviour as the inquiry: "Client Documents" and "Internal Documents"; Internal Documents also lists R&D reply files and files R&D shared with BD (category "Shared by R&D"). After the tender was sent to R&D, a BD file shows "Share with R&D", or the label "With R&D" once shared. Rules, messages and notices are in [inquiries.md](inquiries.md) section 8a; they apply to tenders with the tender as the record (`related_module` "tender") | `frontend/src/components/crm/TenderDetailPanel.tsx:318`, `frontend/src/components/crm/TenderDetailPanel.tsx:509`, `frontend/src/components/crm/TenderDetailPanel.tsx:518`, `frontend/src/components/crm/TenderDetailPanel.tsx:519`, `frontend/src/components/crm/CrmDocumentFolder.tsx:126`, `frontend/src/components/crm/CrmDocumentFolder.tsx:191` |
| Edit mode | The form replaces the Info tab; the stage bar stays above it | `frontend/src/components/crm/TenderDetailPanel.tsx:225`, `frontend/src/components/crm/TenderDetailPanel.tsx:299` |

The Info tab shows a summary (title "Tender No. <number>" or "Tender number not filled in yet", the current status note, "Submission due", priority, BD owner, created date and creator), then the group Tender Information (Status dropdown for a user who may change the record, Tender details, authority, portal, type, value when prices are visible, lead source, tender number only when a revision touched it) and the group Customer (organization, railway zone, division, contact, mobile, email; needs `customer_contact`) (`frontend/src/components/crm/TenderDetailPanel.tsx:393`, `frontend/src/components/crm/TenderDetailPanel.tsx:406`, `frontend/src/components/crm/TenderDetailPanel.tsx:425`).

The Dates tab is a table "Milestone / Date" with rows: Publish Date, Document Download, Submission Date, Tender Closing (date and time as printed on the tender) (`frontend/src/components/crm/TenderDetailPanel.tsx:440`). The other date fields (section 3) are not shown (section 13).

The Timeline tab merges audit rows, requirement revision entries ("Info Update"), stage log entries and follow-ups, newest first. Unlike the inquiry timeline, it does not hide the pseudo-stage "Tender created" and it does not list quotations (`frontend/src/components/crm/TenderDetailPanel.tsx:792`, `frontend/src/components/crm/TenderDetailPanel.tsx:825`).

## 3. Fields of a tender

All columns of `crm_tenders` (`backend/app/modules/crm/models/tender.py:22`). Payloads: `TenderCreate`, `TenderUpdate` (all optional plus `stage_reason`) and `TenderResponse` (`backend/app/modules/crm/schemas/tender.py:7`, `backend/app/modules/crm/schemas/tender.py:54`, `backend/app/modules/crm/schemas/tender.py:103`).

| Field | Type | Rules | Source |
|---|---|---|---|
| `universal_id` | text(50), unique | Tender number `TND-yyyymmdd-NNNN`, set by the server | `backend/app/modules/crm/models/tender.py:26` |
| `org_id` | integer, required | Must exist and not be in the recycle bin | `backend/app/modules/crm/models/tender.py:28`, `backend/app/modules/crm/routes/tenders.py:168` |
| `org_contact_id` | integer, optional | Contact of the same organization | `backend/app/modules/crm/models/tender.py:29`, `backend/app/modules/crm/routes/tenders.py:171` |
| `tender_number` | text(100), indexed | The number printed on the tender notice. Required once published; unique per live tender within a zone and division | `backend/app/modules/crm/models/tender.py:31`, `backend/app/modules/crm/routes/tenders.py:179` |
| `tender_name` | text(255) | Required once published | `backend/app/modules/crm/models/tender.py:32` |
| `tender_authority`, `tender_portal`, `tender_type`, `tender_category` | text | Free text on the server; the form offers lists. `tender_category` has no input | `backend/app/modules/crm/models/tender.py:33` |
| `tender_value`, `currency` | float, text(10) | Money; default currency `INR`. `tender_value` is blanked for a user without Prices & margins | `backend/app/modules/crm/models/tender.py:37`, `backend/app/modules/crm/access.py:235` |
| `status` | text(50) | One of the statuses in section 4.1; default `Waiting for Future Tender` | `backend/app/modules/crm/models/tender.py:40` |
| `current_stage` | text(50) | One of the stages in section 4.3; default `Tender Published` | `backend/app/modules/crm/models/tender.py:41` |
| `current_status_note` | text | Free-text current status | `backend/app/modules/crm/models/tender.py:45` |
| `tender_details` | text | Scope, items, eligibility | `backend/app/modules/crm/models/tender.py:47` |
| `tender_date` | date | Created Date: the day the tender was taken up; defaults to today; not in the future | `backend/app/modules/crm/models/tender.py:51`, `backend/app/modules/crm/routes/tenders.py:195` |
| `lead_source` | text(100) | No input in the form | `backend/app/modules/crm/models/tender.py:52` |
| `priority` | text(20) | `standard` or `urgent`; default `standard` | `backend/app/modules/crm/models/tender.py:53` |
| `bd_owner`, `bd_owner_id` | text, user id | Always the user who logs the tender; fixed afterwards | `backend/app/modules/crm/routes/tenders.py:198` |
| `railway_zone`, `division`, `workshop` | text | Copied from the organization on a new tender; `workshop` has no input | `backend/app/modules/crm/models/tender.py:57` |
| `publish_date` | date | Required once published | `backend/app/modules/crm/models/tender.py:61` |
| `doc_download_date`, `submission_date` | date | Optional. The submission date is the deadline when the closing time is absent | `backend/app/modules/crm/models/tender.py:62`, `backend/app/modules/crm/routes/tenders.py:206` |
| `pre_bid_meeting_date`, `query_submission_date`, `opening_date`, `financial_opening_date`, `expected_award_date` | date | Present in the model and schema; no input and not shown | `backend/app/modules/crm/models/tender.py:63` |
| `closing_at` | datetime, no zone | Closing date and time as printed (India wall-clock). Required once published | `backend/app/modules/crm/models/tender.py:70` |
| `participate`, `decision_by`, `decision_date`, `reason_no_participate` | bool, text, date, text | Participation decision; the form builds `participate` from its state but draws no input | `backend/app/modules/crm/models/tender.py:72`, `backend/app/modules/crm/schemas/tender.py:38` |
| `awarded_to`, `loi_number`, `contract_value`, `loss_reason` | text, text, float, text | Award and loss details. `contract_value` is a money field. No input in any screen | `backend/app/modules/crm/models/tender.py:77` |
| `technical_offer_number`, `technical_offer_sent_at` | text, timestamp | Set when the requirement is sent to R&D | `backend/app/modules/crm/models/tender.py:84` |
| `created_by_id` | integer | Creator; drives scope and the delete rule | `backend/app/modules/crm/models/tender.py:87` |
| `quotations` | relationship | Price-bid quotations; no ORM cascade because tenders are soft-deleted | `backend/app/modules/crm/models/tender.py:91` |

The tender has no `closed_at` column and no structured lost reason; `loss_reason` is free text and is not checked when a tender is closed as not ordered (`backend/app/modules/crm/models/tender.py:80`). The win/loss and forecast reports read inquiries only (`backend/app/modules/crm/routes/opportunity.py:56`, `backend/app/modules/crm/routes/opportunity.py:98`).

## 4. Workflow and statuses

### 4.1 Status values

The status list is coded and shared by the routes and the role visibility catalogue (`backend/app/modules/crm/models/tender.py:15`). The frontend list holds the same values in the same order (`frontend/src/components/crm/constants.ts:180`). The two closed statuses and "Closed – Ordered" use an en dash.

| # | Status | Needs tender details | Colour class in the UI |
|---|---|---|---|
| 1 | `Waiting for Future Tender` | no | blue |
| 2 | `Tender Published` | yes | blue |
| 3 | `Tender Participation` | yes | yellow |
| 4 | `Tender Submitted` | yes | purple |
| 5 | `LOA / Order Received` | yes | green |
| 6 | `Closed – Ordered` | yes | green |
| 7 | `Closed – Not Ordered` | yes | red |
| 8 | `Tender Cancelled` | no | grey |

Source for the "needs details" column: `backend/app/modules/crm/routes/tenders.py:96`. Colours: `frontend/src/components/crm/constants.ts:191`.

### 4.2 Rule for a published tender

A tender whose status is not `Waiting for Future Tender` and not `Tender Cancelled` must carry its Tender Number, Tender Name, Publish Date and Tender Closing Date & Time (owner decision 2026-10-29, per the code comment) (`backend/app/modules/crm/routes/tenders.py:93`).

| Where checked | When | Source |
|---|---|---|
| Create | Always, against the payload | `backend/app/modules/crm/routes/tenders.py:177` |
| Update | Only when the status changes, or when one of the four required fields is being cleared (set to null or blank). A tender with gaps can still be edited for other fields | `backend/app/modules/crm/routes/tenders.py:296`, `backend/app/modules/crm/routes/tenders.py:298` |
| Form | The same rule, before sending | `frontend/src/components/crm/TenderForm.tsx:239` |

Messages:

- Server: "A tender with status '<status>' needs <list of missing labels>. Fill these in, or keep the status at 'Waiting for Future Tender' until the tender is published." The labels are "Tender Number", "Tender Name", "Publish Date", "Tender Closing Date & Time" (`backend/app/modules/crm/routes/tenders.py:109`, `backend/app/modules/crm/routes/tenders.py:97`).
- Form: "A tender with status "<status>" needs <labels>. Fill these in, or set the status to "Waiting for Future Tender" until the tender is published." The form's last label is "Tender Closing Date" (`frontend/src/components/crm/TenderForm.tsx:247`).

### 4.3 Stage values

The coded stage list of the server is, in order: `Tender Published`, `Documents Downloaded`, `Participate Decision`, `Design Started`, `Costing Completed`, `Technical Offer Prepared`, `Commercial Offer Prepared`, `Management Approval`, `Bid Submitted`, `Technical Qualified`, `Financial Opened`, `Awarded / Lost` (`backend/app/modules/crm/routes/tenders.py:54`). The frontend stage bar offers only some of them: `Tender Published`, `Documents Downloaded`, `Participate Decision`, `Bid Submitted`, `Technical Qualified`, `Financial Opened`, `Awarded / Lost` (`frontend/src/components/crm/constants.ts:170`). A tender whose stage is one of the five missing values shows "Stage 0 of <total>" and no active entry in the bar (`frontend/src/components/crm/ui.tsx:196`, `frontend/src/components/crm/ui.tsx:230`).

Unlike an inquiry, the tender stage does not follow the status; stage and status are separate and independent. The default stage on create is `Tender Published` (`backend/app/modules/crm/schemas/tender.py:19`).

### 4.4 Stage moves

| From | To | Trigger | Rules | Source |
|---|---|---|---|---|
| any stage | a later stage | Stage bar click, which sends `current_stage` in a PATCH after a confirm popup "Update Stage": `Move this tender from "<old>" to "<new>"? The move is recorded on the timeline.` | Needs the stage feature, the Edit scope; logged as "Stage updated" with the note "Moved to <stage>" | `frontend/src/components/crm/TenderDetailPanel.tsx:349`, `backend/app/modules/crm/routes/tenders.py:304`, `backend/app/modules/crm/routes/tenders.py:341` |
| any stage | an earlier stage | Stage bar click on an earlier stage, which opens a reason sheet "Move Stage Back" | A reason is mandatory; logged as "Stage moved back" with the note "Moved back to <stage> — reason: <reason>"; the requirement is taken back from R&D when R&D has not started | `frontend/src/components/crm/TenderDetailPanel.tsx:358`, `backend/app/modules/crm/services/stage_guard.py:87`, `backend/app/modules/crm/routes/tenders.py:329` |

**Off-screen stage.** For a tender whose current stage is not in the screen list (for example `Design Started`), `movingBack` is false because the stage's index is -1, so the screen shows the plain "Update Stage" confirm with no reason sheet. The server then refuses a backward move with "Moving this tender back from '<old>' to '<new>' needs a reason — enter why the stage is being reversed." (422). The user cannot move such a tender back from the stage bar (`frontend/src/components/crm/TenderDetailPanel.tsx:133`, `frontend/src/components/crm/TenderDetailPanel.tsx:350`, `backend/app/modules/crm/services/stage_guard.py:98`).

**Edit tick needed too.** The stage bar is clickable for a user who may change the record and holds `crm:inquiries_tenders.stage:edit`, but the stage PATCH also needs `crm:inquiries_tenders:edit`; a role with the stage feature and no Edit tick gets 403 (`frontend/src/components/crm/TenderDetailPanel.tsx:233`, `backend/app/modules/crm/routes/tenders.py:264`).

Reason sheet texts: label "Reason for moving the stage back", placeholder "e.g. LOA cancelled by the railway — tender re-opened", hint "The reason is kept on the tender's timeline.", button "Move Back", required message "Enter the reason for moving the stage back — it is required and is kept on the record." (`frontend/src/components/crm/TenderDetailPanel.tsx:358`). Server message when the reason is empty: "Moving this tender back from '<old>' to '<new>' needs a reason — enter why the stage is being reversed." (`backend/app/modules/crm/services/stage_guard.py:99`). The mechanics, including the guard for a legacy stage value, are in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md).

### 4.5 Status changes

The status is edited from the Status dropdown of the Info tab or from the form. The dropdown saves at once through `patchLeadInfo`, which keeps the previous `updated_at` in the browser state so that the "Send Technical Requirement" button is not re-armed by a status toggle (`frontend/src/components/crm/TenderDetailPanel.tsx:148`, `frontend/src/components/crm/TenderDetailPanel.tsx:410`). The server enforces only: the value is in the list or equal to the current one, the role offers it (when changed), and the published-tender rule (section 4.2) (`backend/app/modules/crm/routes/tenders.py:290`, `backend/app/modules/crm/routes/tenders.py:294`, `backend/app/modules/crm/routes/tenders.py:298`). There is no ordering between statuses, no reason requirement, and no R&D take-back on a status move back (the take-back runs only for a stage move back) (`backend/app/modules/crm/routes/tenders.py:329`).

```mermaid
stateDiagram-v2
    [*] --> WaitingForFutureTender: create (default)
    WaitingForFutureTender --> TenderPublished: number, name, publish date, closing date and time required
    TenderPublished --> TenderParticipation
    TenderParticipation --> TenderSubmitted
    TenderSubmitted --> LOAOrderReceived
    LOAOrderReceived --> ClosedOrdered
    TenderSubmitted --> ClosedNotOrdered
    WaitingForFutureTender --> TenderCancelled
    TenderPublished --> TenderCancelled
```

The diagram shows the usual order of the list. The code allows any status after any other.

### 4.6 Close as ordered or not ordered

| Case | What the code does | Source |
|---|---|---|
| Closed as not ordered by a user | The status `Closed – Not Ordered` is saved like any status. No lost reason is asked; `loss_reason` is free text with no input. No `closed_at` is stamped | `backend/app/modules/crm/routes/tenders.py:289`, `backend/app/modules/crm/models/tender.py:80` |
| Closed as ordered by a user | The status `Closed – Ordered` is saved like any status | `backend/app/modules/crm/models/tender.py:18` |
| Closed as ordered by a sales order | `mark_won` would set the status `Closed – Ordered` and the stage `Awarded / Lost` and write the stage log entry "Sales Order confirmed" and the audit entry `sales_order_confirmed`. No source file calls it | `backend/app/modules/crm/services/won.py:29`, `backend/app/modules/crm/services/won.py:30`, `backend/app/modules/crm/services/won.py:46` |

The stage `Awarded / Lost` covers both outcomes; there is no separate lost stage.

## 5. Creating, editing and deleting

### 5.1 Create (`POST /crm/tenders`)

1. The user needs `crm:inquiries_tenders:create` (`backend/app/modules/crm/routes/tenders.py:166`).
2. The organization must exist ("Customer Organization not found", 404). A contact, when given, must belong to that organization ("org_contact_id does not belong to the specified customer organization", 422) (`backend/app/modules/crm/routes/tenders.py:168`, `backend/app/modules/crm/routes/tenders.py:171`).
3. Stage and status must be in the coded lists (`backend/app/modules/crm/routes/tenders.py:175`).
4. The published-tender rule is applied (section 4.2) (`backend/app/modules/crm/routes/tenders.py:177`).
5. Duplicate check (section 6) (`backend/app/modules/crm/routes/tenders.py:179`).
6. The number `TND-<yyyymmdd>-<NNNN>` is generated (section 7). The priority is normalised; a priority or status the role does not offer is refused; the Created Date defaults to today and must not be in the future (`backend/app/modules/crm/routes/tenders.py:189`, `backend/app/modules/crm/routes/tenders.py:193`, `backend/app/modules/crm/routes/tenders.py:195`).
7. The BD owner is set to the logged-in user (`backend/app/modules/crm/routes/tenders.py:198`).
8. A stage log entry "Tender created" is written. The due date is `submission_date`, else the date of `closing_at`; when it exists, an activity of type "Submission" is created for that date (`backend/app/modules/crm/routes/tenders.py:204`, `backend/app/modules/crm/routes/tenders.py:206`).
9. The audit entry `created` ("Tender <number> created by <name>.") is written; notifications are sent (section 8); the transaction commits (`backend/app/modules/crm/routes/tenders.py:213`, `backend/app/modules/crm/routes/tenders.py:239`).

### 5.2 Edit (`PATCH /crm/tenders/{id}`)

Needs `crm:inquiries_tenders:edit`, the tender inside the view scope and inside the Edit scope (`backend/app/modules/crm/routes/tenders.py:264`, `backend/app/modules/crm/routes/tenders.py:269`, `backend/app/modules/crm/routes/tenders.py:270`). Checks, in order:

1. Priority normalised; a null priority is ignored. The Created Date cannot be cleared (a null is ignored) and cannot be in the future (`backend/app/modules/crm/routes/tenders.py:273`, `backend/app/modules/crm/routes/tenders.py:277`).
2. A different `bd_owner` is refused: "The BD owner of tender <number> is the person who created it (<name or not recorded>) and can't be changed." The form sends the current value back or nothing (`backend/app/modules/crm/routes/tenders.py:284`).
3. Stage and status in the lists; role visibility for a changed priority or status (`backend/app/modules/crm/routes/tenders.py:289`, `backend/app/modules/crm/routes/tenders.py:292`).
4. The published-tender rule when applicable (section 4.2).
5. Money fields (`tender_value`, `contract_value`) are dropped for a user without Prices & margins (`backend/app/modules/crm/routes/tenders.py:303`).
6. A changed stage needs `crm:inquiries_tenders.stage:edit`; a move back needs a reason (`backend/app/modules/crm/routes/tenders.py:304`, `backend/app/modules/crm/routes/tenders.py:306`).
7. A changed organization or contact must be consistent (same messages as the inquiry, with the word "tender") (`backend/app/modules/crm/routes/tenders.py:310`).
8. The duplicate rule (section 6) runs again when the number, zone or division is in the payload (`backend/app/modules/crm/routes/tenders.py:315`).
9. A stage move back takes the requirement back from R&D when R&D has not started (`backend/app/modules/crm/routes/tenders.py:329`).

Written: every changed field except `current_stage` goes into one `tender_spec` audit row ("<name> updated tender details: <fields>."), shown as one "Info Update" entry; a stage change writes a stage log entry and calls the bell helpers with the type `tender_stage_updated`, which deliver nothing (see section 8) (`backend/app/modules/crm/routes/tenders.py:331`, `backend/app/modules/crm/routes/tenders.py:337`, `backend/app/modules/crm/routes/tenders.py:341`, `backend/app/modules/crm/routes/tenders.py:344`). Unlike an inquiry, the tender has no field that is locked after a send to R&D and no "Change requirement" action.

### 5.3 Delete (`DELETE /crm/tenders/{id}`)

The same rule as an inquiry: View on the tab, the `delete` tick, creator-only unless admin, inside the view scope, and no link from a sales order, a PM project, an R&D offer request, requirement tasks or an R&D project (`backend/app/modules/crm/routes/tenders.py:365`, `backend/app/modules/crm/routes/tenders.py:371`, `backend/app/modules/crm/routes/tenders.py:372`). The tender is soft-deleted together with its own follow-ups and documents; an audit entry `deleted` follows (the bell helpers called with `tender_deleted` deliver nothing) (`backend/app/modules/crm/routes/tenders.py:374`, `backend/app/modules/crm/routes/tenders.py:379`). The link message reads "This tender can't be deleted: it is linked to <list>. Remove or unlink those first; only a tender with no project, order or R&D link can be deleted." (`backend/app/modules/crm/services/stage_guard.py:82`). A bank guarantee in Finance may carry a `tender_id`; that link is not part of the delete check (`backend/app/modules/accounts/models/bank_guarantee.py:67`, `backend/app/modules/crm/services/stage_guard.py:42`). The confirm popup says "Delete this tender?" and "Delete tender <number>? This action cannot be undone." (`frontend/src/components/crm/TenderDetailPanel.tsx:342`).

## 6. The duplicate rule

A live tender (not soft-deleted) cannot share its `tender_number` with another live tender in the same `railway_zone` and `division`. The comparison uses equality on all three columns, so a null zone matches only a null zone. The check runs on create and, on update, when any of the three fields is in the payload (`backend/app/modules/crm/routes/tenders.py:179`, `backend/app/modules/crm/routes/tenders.py:315`).

| Where | Message | Source |
|---|---|---|
| Create | "A tender with this number already exists for this zone/division" (409) | `backend/app/modules/crm/routes/tenders.py:187` |
| Update | "Tender number <number> is already used by tender <other id> in <zone or "no zone"> / <division or "no division"> — check the number, or edit that tender instead." (409) | `backend/app/modules/crm/routes/tenders.py:323` |

An empty tender number is never a duplicate. The database has an index on `tender_number` but no unique constraint (`backend/app/modules/crm/models/tender.py:31`).

## 7. Numbering

| Item | Format | Source |
|---|---|---|
| Tender number (`universal_id`) | `TND-<yyyymmdd>-<NNNN>`; the server date at creation; highest number under that date prefix plus one, four digits, restarting each day; guarded by an advisory lock on PostgreSQL; the column is unique | `backend/app/modules/crm/routes/tenders.py:88`, `backend/app/core/sequential_id.py:6`, `backend/app/modules/crm/models/tender.py:26` |
| Tender notice number (`tender_number`) | Typed by the user, as on the tender notice | `backend/app/modules/crm/models/tender.py:31` |
| Price-bid quotation | `QT-TND-<part after "TND-">-NN` | `backend/app/modules/crm/services/quotation_parent.py:115` |
| R&D ID and revision | `RDR-<year>-<NNNN>`, `<R&D ID>-R<n>`; see [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | `backend/app/modules/rnd/services/requirements.py:151` |

## 8. Deadlines, reminders and notifications

| Moment | What is sent | Source |
|---|---|---|
| Tender created | Role event `crm.tender_received` "New tender added" (default bell), whose message reads "<name> added tender <name or number> for <organization>; submission due <dd-mm-yyyy>. Open it to decide participation." (the due part only when a due date exists); the CRM settings rule `tender_create`, which sends only when its switch is on (default in code off). The calls for "New Tender Added" and "Tender Created" (types `tender_created`) deliver nothing | `backend/app/modules/crm/routes/tenders.py:216`, `backend/app/modules/crm/routes/tenders.py:225`, `backend/app/modules/crm/routes/tenders.py:229`, `backend/app/modules/crm/routes/tenders.py:233`, `backend/app/core/events/crm.py:24` |
| Stage changed, deleted | Nothing is delivered: the types `tender_stage_updated` and `tender_deleted` end in `_updated` / `_deleted`, which the notification layer drops (`backend/app/utils/notifications.py:88`, `backend/app/utils/notifications.py:91`, `backend/app/modules/crm/services/notify.py:17`) | `backend/app/modules/crm/routes/tenders.py:344`, `backend/app/modules/crm/routes/tenders.py:381` |
| Tender closing in 7, 3 or 1 day(s) | Daily job: bell, Teams and email to the tender's creator and to the active user whose name equals the BD owner text; the role event `crm.tender_submission_due` for subscribed roles (default bell and Teams) | `backend/app/tasks/tender_deadline_reminders.py:23`, `backend/app/tasks/tender_deadline_reminders.py:38`, `backend/app/core/events/crm.py:85` |

The reminder rules:

- The last date of a tender is the date of `closing_at`, else `submission_date` (`backend/app/tasks/tender_deadline_reminders.py:28`).
- Candidates are live tenders whose last date falls within the next seven days (the closing time is compared as a date range, the submission date only when `closing_at` is empty) (`backend/app/tasks/tender_deadline_reminders.py:66`).
- A tender is skipped when its status starts with "Closed", "Tender Cancelled" or "Tender Submitted" (`backend/app/tasks/tender_deadline_reminders.py:25`, `backend/app/tasks/tender_deadline_reminders.py:77`). The statuses "Waiting for Future Tender", "Tender Published", "Tender Participation" and "LOA / Order Received" still get reminders.
- Title "Tender <number> closes in <n> day(s)"; message "Tender <name> (<organization>) closes on <date and time> (status: <status>). Finish the bid documents and submit it before then." (`backend/app/tasks/tender_deadline_reminders.py:82`, `backend/app/tasks/tender_deadline_reminders.py:83`).
- Each milestone reaches a person once per user, tender and title (`backend/app/tasks/tender_deadline_reminders.py:52`).
- The creator and BD owner are told directly; roles subscribed to the event get it on their own channels, and the two direct recipients are skipped for the role event (`backend/app/tasks/tender_deadline_reminders.py:86`, `backend/app/tasks/tender_deadline_reminders.py:95`).
- There is no separate tender job. The reminder is called from inside the single daily job `activity_followup_reminders` (function `send_activity_followup_reminders`), registered with a cron trigger at 08:00 (`backend/app/tasks/followup_reminders.py:143`, `backend/app/tasks/followup_reminders.py:149`, `backend/app/main.py:958`; the `main.py` lines register the follow-up job, not a tender job). See the [scheduled jobs reference](../../03-reference/scheduled-jobs.md) for the generated list; this document does not repeat counts.
- At creation, when a due date exists, a "Submission" activity is also created on that date and appears in the follow-up list (`backend/app/modules/crm/routes/tenders.py:207`).
- File sharing with R&D is notified directly: `crm_file_shared_with_rnd` goes to the R&D head or heads when BD shares a file, and `rnd_file_shared_with_bd` goes to the tender's BD owner and creator when R&D shares one (`backend/app/modules/crm/routes/documents.py:392`, `backend/app/modules/rnd/routes/requirement_work.py:525`).

## 9. Hand-off points

### 9.1 To R&D

`POST /crm/tenders/{id}/technical-offer-request` (needs `crm:inquiries_tenders.send_tor:create` and the tender inside the view scope) records the send, opens an R&D request and its revision, emails R&D, and sets `technical_offer_number` and `technical_offer_sent_at` (`backend/app/modules/crm/routes/tenders.py:419`). The differences from the inquiry send, all visible in the code:

| Difference | Inquiry | Tender | Source |
|---|---|---|---|
| Pre-send check for filled requirement | Product and Specification must be filled | No check | `backend/app/modules/crm/routes/inquiries.py:483`, `backend/app/modules/crm/routes/tenders.py:426` |
| "Requirement changed since last send" check | Yes (409 when unchanged) | Not called | `backend/app/modules/crm/routes/inquiries.py:494`, `backend/app/modules/crm/routes/tenders.py:434` |
| Customer Requirement lock after a send | Locked in Edit | No lock | `backend/app/modules/crm/routes/inquiries.py:334` |
| "Change requirement" action | Yes | None | `backend/app/modules/crm/routes/inquiries.py:568` |
| Content sent to R&D | Product, specification, additional products, project details | Tender name as product, tender authority as project details, tender category as category, "<currency> <tender value>" as quantity | `backend/app/modules/crm/services/technical_offer.py:68`, `backend/app/modules/crm/services/technical_offer.py:76` |
| Stage move back takes the requirement back | Also on a status move back | Only on a stage move back | `backend/app/modules/crm/routes/inquiries.py:370`, `backend/app/modules/crm/routes/tenders.py:329` |

The remaining mechanics (due date, reference documents, reason on a re-send, R&D accept, questions and answers) are the same and are in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). The R&D side opens the tender at `/dashboard/rnd/requirements/tender/<signed ref>` (`backend/app/modules/crm/routes/tenders.py:484`).

### 9.2 To quotations

A tender's price bid is a quotation with `tender_id` set; the check constraint allows one parent only. All quotation routes exist in a tender form `/crm/tenders/{id}/quotations...`, and the quotation PDF prints the tender notice number (the `tender_number`, else the tender's internal number) (`backend/app/modules/crm/models/inquiry.py:130`, `backend/app/modules/crm/routes/workflow.py:552`, `backend/app/modules/crm/routes/workflow.py:773`). Quotation behaviour is in [quotations.md](quotations.md). Accepting a quotation does not change the tender status or stage (`backend/app/modules/crm/services/quotation_status.py:379`).

### 9.3 To the sales order (won)

The status and stage written by `mark_won` for a tender are `Closed – Ordered` and `Awarded / Lost`. The function is not called anywhere in the source (section 13) (`backend/app/modules/crm/services/won.py:29`, `backend/app/modules/crm/services/won.py:49`).

### 9.4 To other modules

| Module | Link | Source |
|---|---|---|
| Projects | A PM project may name a tender as its CRM source; such a project blocks deleting the tender | `backend/app/modules/projects/routes/project.py:278`, `backend/app/modules/crm/services/stage_guard.py:27` |
| R&D projects | An R&D project may originate from a tender or link to it through requirement access; both block delete | `backend/app/modules/crm/services/stage_guard.py:64` |
| Finance | A bank guarantee may reference a tender | `backend/app/modules/accounts/models/bank_guarantee.py:67` |
| Main dashboard | The open-tender count excludes the statuses in `_CLOSED_ENQ`, which contains only the inquiry spellings and "Closed – Not Ordered", so "Closed – Ordered", "Tender Cancelled" and "LOA / Order Received" still count as open | `backend/app/modules/main/routes/analytics.py:33`, `backend/app/modules/main/routes/analytics.py:74` |

## 10. Routes

All routes use the prefix `/crm/tenders` (`backend/app/modules/crm/routes/tenders.py:45`). The permissions are those of the tab "Inquiries & Tenders" and its features.

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /crm/tenders` | View; rows inside the view scope | List with `search`, `status`, `org_id`, `skip`, `limit` (default 200, no cap); newest id first | `backend/app/modules/crm/routes/tenders.py:122` |
| `POST /crm/tenders` | `crm:inquiries_tenders:create` | Create | `backend/app/modules/crm/routes/tenders.py:161` |
| `GET /crm/tenders/{id}` | View; in scope | Detail with `can_change` | `backend/app/modules/crm/routes/tenders.py:244` |
| `PATCH /crm/tenders/{id}` | `crm:inquiries_tenders:edit`; view and Edit scope | Update | `backend/app/modules/crm/routes/tenders.py:259` |
| `DELETE /crm/tenders/{id}` | View plus delete rule | Soft delete | `backend/app/modules/crm/routes/tenders.py:361` |
| `GET /crm/tenders/{id}/audit` | `crm:inquiries_tenders.timeline:view`; in scope | Audit rows | `backend/app/modules/crm/routes/tenders.py:394` |
| `POST /crm/tenders/{id}/technical-offer-request` | `crm:inquiries_tenders.send_tor:create`; in scope | Send to R&D | `backend/app/modules/crm/routes/tenders.py:419` |
| `GET /crm/tenders/{id}/requirement-movements` | View; in scope | Sends to R&D | `backend/app/modules/crm/routes/tenders.py:495` |
| `GET /crm/tenders/{id}/spec-revisions` | View; in scope | Info-tab revisions (all changed fields except the stage); money fields masked | `backend/app/modules/crm/routes/tenders.py:508` |
| `GET /crm/tenders/{id}/stages` | `crm:inquiries_tenders.timeline:view`; in scope | Stage log | `backend/app/modules/crm/routes/tenders.py:545` |
| `POST /crm/tenders/{id}/stages` | `crm:inquiries_tenders.stage:edit`; in scope and Edit scope | Add a stage entry and set the stage (no UI calls it) | `backend/app/modules/crm/routes/tenders.py:560` |
| `POST /crm/tenders/{id}/mom-docx`, `POST /crm/tenders/{id}/mom-pdf` | `crm:inquiries_tenders.followups:print`; in scope | Minutes-of-meeting export | `backend/app/modules/crm/routes/tenders.py:643`, `backend/app/modules/crm/routes/tenders.py:665` |

Quotation, technical offer and R&D requirement routes under `/crm/tenders/{id}/...` are in `routes/workflow.py` and are documented in [quotations.md](quotations.md), [technical-offers-and-mom.md](technical-offers-and-mom.md) and [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). The full list is in the [CRM API reference](../../03-reference/api/crm.md).

## 11. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See the list, open a tender | `crm:inquiries_tenders:view` | View scope | `backend/app/modules/crm/routes/tenders.py:130`, `backend/app/modules/crm/routes/tenders.py:253` |
| Create | `crm:inquiries_tenders:create` | none | `backend/app/modules/crm/routes/tenders.py:166` |
| Edit, change status | `crm:inquiries_tenders:edit` | View scope and Edit scope | `backend/app/modules/crm/routes/tenders.py:264`, `backend/app/modules/crm/routes/tenders.py:270` |
| Move the stage | `crm:inquiries_tenders.stage:edit` | Edit scope | `backend/app/modules/crm/routes/tenders.py:304` |
| Delete | `crm:inquiries_tenders:delete`, creator or admin | View scope | `backend/app/core/permissions.py:139` |
| Timeline and audit | `crm:inquiries_tenders.timeline:view` | View scope | `backend/app/modules/crm/routes/tenders.py:398` |
| Dates tab | `crm:inquiries_tenders.tender_dates:view` | | `backend/app/core/features/crm.py:52` |
| Send to R&D | `crm:inquiries_tenders.send_tor:create` | View scope | `backend/app/modules/crm/routes/tenders.py:424` |
| See Tender Value and Contract Value | `crm:inquiries_tenders.prices:view` | | `backend/app/modules/crm/access.py:235` |

Tenders are registered for the data scope with `created_by_id` as owner and `bd_owner_id` as the only assigned column (there is no sales engineer on a tender). A person is matched by id; the name is used only while the id column is empty (`backend/app/modules/crm/access.py:99`). The scope levels, the default scope and the Edit scope are explained in [inquiries.md](inquiries.md) section 9.2. The tender is also reached through the organizations a user works: an organization counts as "worked" when the user created, or is BD owner of, a tender on it (`backend/app/modules/crm/access.py:77`).

Role visibility: sections `tnd_info`, `tnd_dates`, `tnd_basic`, `tnd_customer` on the form; `tnd_detail_header`, `tnd_detail_rnd`, `tnd_detail_info`, `tnd_detail_customer`, `tnd_detail_dates` and one section per sub-tab on the page; the dropdowns Priority and Tender Status (the status help text says statuses other than "Waiting for Future Tender" and "Tender Cancelled" require number, name, publish and closing dates) (`backend/app/core/features/crm.py:161`, `backend/app/core/features/crm.py:179`, `backend/app/core/features/crm.py:198`).

## 12. Rules and limits

| Rule | Message or behaviour | Source |
|---|---|---|
| Organization missing | "Customer Organization not found" (404) | `backend/app/modules/crm/routes/tenders.py:170` |
| Contact of another organization (create) | "org_contact_id does not belong to the specified customer organization" (422) | `backend/app/modules/crm/routes/tenders.py:174` |
| Status or stage outside the list | "'<value>' is not a valid tender status. Pick one of: <list>." or "... tender stage ..." (422) | `backend/app/modules/crm/routes/inquiries.py:91`, `backend/app/modules/crm/routes/tenders.py:175` |
| Published tender incomplete | Section 4.2 | `backend/app/modules/crm/routes/tenders.py:109` |
| Duplicate tender number | Section 6 | `backend/app/modules/crm/routes/tenders.py:187` |
| Created Date in the future | "Tender Date <dd-mm-yyyy> is in the future. Enter the day it was actually received (today or earlier)." (422) | `backend/app/modules/crm/routes/tenders.py:85` |
| BD owner changed | "The BD owner of tender <number> is the person who created it (<name or not recorded>) and can't be changed." (422) | `backend/app/modules/crm/routes/tenders.py:285` |
| Stage move back without reason | "Moving this tender back from '<old>' to '<new>' needs a reason — enter why the stage is being reversed." (422) | `backend/app/modules/crm/services/stage_guard.py:99` |
| Stage move back after R&D started | "This tender can't move back: R&D has already started on <reference> (<work>). Let R&D finish and respond, or ask the R&D head to close the request without a response — then move the tender back." (409) | `backend/app/modules/crm/services/requirement_movement.py:129` |
| Invalid stage on `POST /stages` | "Invalid stage. Must be one of: <stages>" (422) | `backend/app/modules/crm/routes/tenders.py:573` |
| Outside the Edit scope | "You can see this tender but can't edit it — your Edit scope for this module is '<level label>'. Ask an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." The verb is "edit" or "change the stage of" | `backend/app/core/data_scope.py:294`, `backend/app/modules/crm/routes/tenders.py:270`, `backend/app/modules/crm/routes/tenders.py:571` |
| Outside the View scope | "This tender is outside your data access — your scope for this module is '<level label>'. Ask an admin to widen it in Organization › Role & Permissions (Data access column of your role) if you need it." | `backend/app/core/data_scope.py:319` |
| Delete by a non-creator | "You can only delete a tender you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (403) | `backend/app/core/permissions.py:150` |
| Delete with links | Section 5.3 | `backend/app/modules/crm/services/stage_guard.py:82` |
| Tender not found | "Tender not found" (404); on the stage list "Tender not found — it may have been deleted. Refresh the list." | `backend/app/modules/crm/routes/tenders.py:268`, `backend/app/modules/crm/routes/tenders.py:553` |
| Form: no organization | "Please select a customer organization." | `frontend/src/components/crm/TenderForm.tsx:236` |
| Form: no Created Date | "Please pick the Created Date — the day this tender was taken up." | `frontend/src/components/crm/TenderForm.tsx:252` |
| Form: future Created Date | "Created Date cannot be in the future. Pick the day the tender was actually taken up (today or earlier)." | `frontend/src/components/crm/TenderForm.tsx:256` |
| Form: no priority | "Please select a Priority (Standard or Urgent)." | `frontend/src/components/crm/TenderForm.tsx:260` |
| Form: new contact without name | "Please enter a name for the new contact, or select an existing one." | `frontend/src/components/crm/TenderForm.tsx:264` |

Other limits: the money fields `tender_value` and `contract_value` are blanked in responses and ignored on save for a user without Prices & margins (`backend/app/modules/crm/access.py:235`, `backend/app/modules/crm/routes/tenders.py:303`). A tender has no approval workflow and registers no approval entity type; the only approval connected to a tender is the quotation approval described in [quotations.md](quotations.md).

## 13. Code observations

1. **The frontend stage list is shorter than the server list.** Fewer stages are offered than are valid. The missing values (`Design Started`, `Costing Completed`, `Technical Offer Prepared`, `Commercial Offer Prepared`, `Management Approval`) cannot be reached from the screen (`backend/app/modules/crm/routes/tenders.py:54`, `frontend/src/components/crm/constants.ts:170`).
2. **Many fields have no input.** `tender_category`, `workshop`, `lead_source`, `pre_bid_meeting_date`, `query_submission_date`, `opening_date`, `financial_opening_date`, `expected_award_date`, the participation decision fields (`participate`, `decision_by`, `decision_date`, `reason_no_participate`) and the award fields (`awarded_to`, `loi_number`, `contract_value`, `loss_reason`) exist in the model, schema and form state, but the form draws no input for them and no screen shows them. The feature text of the Dates tab says it shows "publish, pre-bid, submission, opening and award dates", but the tab draws only publish, document download, submission and closing (`frontend/src/components/crm/TenderDetailPanel.tsx:442`, `backend/app/core/features/crm.py:52`).
3. **No close-out data for tenders.** No `closed_at`, no lost reason structure, no reports on tender wins and losses; the win/loss and forecast reports read inquiries only (`backend/app/modules/crm/routes/opportunity.py:56`).
4. **The tender timeline shows the pseudo-stage "Tender created"** as "Moved to stage: Tender created", while the inquiry timeline hides "Inquiry created". It also omits quotations (`frontend/src/components/crm/TenderDetailPanel.tsx:825`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1844`).
5. **Reminders continue for "LOA / Order Received".** The skipped statuses are those starting with "Closed", "Tender Cancelled" and "Tender Submitted" (`backend/app/tasks/tender_deadline_reminders.py:25`).
6. **The reminder matches the BD owner by name text**, not by `bd_owner_id` (which the tender now stores and the data scope uses); a BD owner whose name matches no active user, or matches two, is not reminded individually (`backend/app/tasks/tender_deadline_reminders.py:45`).
7. **The main dashboard's "open tenders" count** uses a status set built for inquiries (section 9.4) (`backend/app/modules/main/routes/analytics.py:33`).
8. **Status move back has no side effects.** For an inquiry a status move back can take the requirement back from R&D; for a tender only a stage move back does (`backend/app/modules/crm/routes/inquiries.py:370`, `backend/app/modules/crm/routes/tenders.py:329`).
9. **No "requirement changed" guard for tenders.** The same tender can be sent to R&D again without a change, and a send is allowed with no requirement text (section 9.1).
10. **The tender `_check_choice` is imported from `inquiries.py`.** Its message names "inquiry" only through the `label` argument; the tender call passes "tender status" and "tender stage" (`backend/app/modules/crm/routes/tenders.py:29`).
11. **Two dash spellings.** The inquiry closed statuses use an ASCII hyphen ("Closed - Ordered", "Closed - Not Ordered"); the tender closed statuses use an en dash ("Closed – Ordered", "Closed – Not Ordered"). They are different strings. `won.py` carries both spellings and notes the difference; the analytics set lists the en-dash spelling of "Not Ordered" only (`backend/app/modules/crm/services/won.py:25`, `backend/app/modules/main/routes/analytics.py:33`).
12. **`mark_won` is never called** (section 4.6).
13. **No-op lock functions** `ensure_no_live_order` and `ensure_not_with_sales` accept a `tender_id` and do nothing (`backend/app/modules/crm/services/stage_guard.py:14`).

## 14. Not built or switched off

| Item | What the code shows | Source |
|---|---|---|
| Automatic close on sales-order confirmation | `mark_won` exists; nothing calls it | `backend/app/modules/crm/services/won.py:33` |
| Tender win/loss analysis | No report and no `closed_at` | `backend/app/modules/crm/models/tender.py:22` |
| Participation decision screen | Fields exist; no input | `backend/app/modules/crm/models/tender.py:72` |
| Award record (awarded to, LOI number, contract value) | Fields exist; no input | `backend/app/modules/crm/models/tender.py:77` |
| Server stages missing from the stage bar | Not offered by the screen | `frontend/src/components/crm/constants.ts:170` |
| Tender-level approval | None | |
| Restore of a deleted tender | No route in this module | `backend/app/modules/crm/routes/tenders.py:361` |

## Open questions

1. **Why does the server stage list have stages the screen never offers?** Looked at: the server list (`backend/app/modules/crm/routes/tenders.py:54`) and the frontend constant. The owner should decide whether the bar should show every server stage or the server list should be cut to the screen's list.
2. **Should a tender closed as not ordered capture a reason?** The fields `loss_reason` and `awarded_to` exist but no screen uses them.
3. **Should tender wins feed a report?** Looked at: `routes/opportunity.py`, which reads inquiries only.
4. **Should "LOA / Order Received" stop the deadline reminders?** Looked at: `backend/app/tasks/tender_deadline_reminders.py:25`.
5. **Production state of roles and scopes.** Which roles hold `crm:inquiries_tenders.stage:edit`, the Edit scope and Prices & margins is held in the database, not in the code.
6. **Whether the daily job runs in production.** The tender reminder has no job of its own; it runs inside `activity_followup_reminders`, registered at 08:00 (`backend/app/main.py:958`, `backend/app/tasks/followup_reminders.py:143`); whether the scheduler is enabled for the live deployment is not in the code that was read.
