---
doc_id: ERP-MOD-CRM-009
title: CRM - Quotations
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development team, quotation approvers, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/quotation_status.py, backend/app/modules/crm/routes/workflow.py, backend/app/modules/crm/services/quotation_status.py, backend/app/modules/crm/services/quotation_parent.py, backend/app/modules/crm/services/rich_terms.py, backend/app/modules/crm/reports/quotation_docx.py, backend/app/modules/crm/reports/quotation_pdf.py, backend/app/modules/crm/models/inquiry.py, backend/app/modules/crm/schemas/workflow.py, backend/app/modules/crm/access.py, backend/app/modules/crm/settings.py, backend/app/core/features/crm.py, backend/app/core/events/crm.py, backend/app/tasks/followup_reminders.py, backend/app/modules/main/services/managed_documents.py, backend/app/modules/main/routes/documents.py, backend/app/utils/document_merge.py, frontend/src/app/dashboard/crm/quotations/[id]/page.tsx, frontend/src/components/crm/QuotationStatusBar.tsx, frontend/src/components/crm/InquiryDetailPanel.tsx, frontend/src/components/crm/TenderDetailPanel.tsx, frontend/src/components/crm/changeRights.ts, backend/app/modules/sales/models/order.py, backend/app/core/permission_registry.py, backend/app/modules/crm/reporting.py, backend/app/main.py, frontend/src/lib/api.ts
---

# CRM - Quotations

This document covers the CRM quotation: the priced offer made on an inquiry or on a tender (the tender's price bid). It describes how a quotation is created and revised, its numbering, its pricing lines, the Terms & Conditions editor, the status flow with the release approval, the generated Word and PDF documents, and the daily reminders. The Technical Offer that a quotation can quote against, and the Minutes of Meeting export, are in [technical-offers-and-mom.md](technical-offers-and-mom.md). The inquiry and the tender themselves are in [inquiries.md](inquiries.md) and [tenders.md](tenders.md). Pipeline stages are in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md). CRM settings and access are in [crm-settings-and-access.md](crm-settings-and-access.md). Quotation reporting is in [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

The quotation sits between the customer's requirement and the order: Customer, then Business Development (BD), then R&D for the technical answer, then the priced quotation sent back to the customer. A quotation belongs to exactly one parent record, an inquiry or a tender. A database check constraint enforces that exactly one of `inquiry_id` and `tender_id` is set (`backend/app/modules/crm/models/inquiry.py:130`, `backend/app/modules/crm/models/inquiry.py:131`, `backend/app/modules/crm/services/quotation_parent.py:1`).

Inquiry quotations and tender quotations behave identically. All quotation code asks the parent module for the parent kind, so there is one implementation with two URL families (`/crm/inquiries/{id}/quotations/...` and `/crm/tenders/{id}/quotations/...`) (`backend/app/modules/crm/routes/quotation_status.py:5`, `backend/app/modules/crm/services/quotation_parent.py:22`, `backend/app/modules/crm/services/quotation_parent.py:26`).

The quotation is the commercial half of the offer. The technical half is a Technical Offer picked on the quotation form (section 7). The Sales Order module that once raised orders from a quotation was retired on 2026-10-30; only old orders still guard the quotation they came from (section 8) (`backend/app/modules/crm/routes/workflow.py:573`).

In the files documented here, quotation actions do not move the inquiry or tender stage. The inquiry stage list contains a stage named "Quotation Sent" (`backend/app/modules/crm/routes/inquiries.py:64`), but neither the status service nor the quotation routes read or write a stage. Stage moves are separate user actions (see [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md)).

## 2. Screens

There is no stand-alone quotation list or detail page. A quotation lives on the Quotations tab of the inquiry or the tender. The only quotation page route is a link redirect.

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Quotation link redirect | `/dashboard/crm/quotations/[id]` | Link target used by the approval inbox and notifications. Calls `GET /crm/quotations/{id}`, then replaces the URL with the parent's page and `?tab=quotations`. While loading it shows "Opening the quotation…". On failure it shows the real error, or "Could not open this quotation. It may have been deleted, or you may not have access to its inquiry or tender - ask the sender to check, or open it from CRM › Inquiries & Tenders › Quotations tab." An edited link shows the invalid-link page with "Back to inquiries" | `frontend/src/app/dashboard/crm/quotations/[id]/page.tsx:15`, `frontend/src/app/dashboard/crm/quotations/[id]/page.tsx:24`, `frontend/src/app/dashboard/crm/quotations/[id]/page.tsx:28`, `frontend/src/app/dashboard/crm/quotations/[id]/page.tsx:32`, `frontend/src/app/dashboard/crm/quotations/[id]/page.tsx:40` |
| Inquiry detail, Quotations tab | `/dashboard/crm/inquiries/<ref>?tab=quotations` | `QuotationsTab` with parent `{ kind: 'inquiry' }`. Tabs of the inquiry: Info, Documents, Technical Offers, Quotations, Follow Ups, Timeline | `frontend/src/components/crm/InquiryDetailPanel.tsx:51`, `frontend/src/components/crm/InquiryDetailPanel.tsx:358`, `frontend/src/components/crm/InquiryDetailPanel.tsx:604` |
| Tender detail, Quotations tab | `/dashboard/crm/tenders/<ref>?tab=quotations` | The same `QuotationsTab` component with parent `{ kind: 'tender' }` | `frontend/src/components/crm/TenderDetailPanel.tsx:28`, `frontend/src/components/crm/TenderDetailPanel.tsx:317` |
| Quotation form popup | opens over the tab | "New Quotation", "New Quotation (revision)" or "Edit <number>" (section 4) | `frontend/src/components/crm/InquiryDetailPanel.tsx:1023`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1024` |
| Status bar | inside each quotation card | `QuotationStatusBar`: status pill and the status actions | `frontend/src/components/crm/QuotationStatusBar.tsx:27`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1326` |
| Documents tab, Internal Documents | on the inquiry, and the same on the tender (`frontend/src/components/crm/TenderDetailPanel.tsx:485`, `frontend/src/components/crm/TenderDetailPanel.tsx:520`) | Each quotation is listed as a generated PDF named `<number>.pdf` with the category "Quotation · rev N · generated". It is listed only for a user with Quotations View and Print and with quotation prices | `frontend/src/components/crm/InquiryDetailPanel.tsx:1466`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1503` |

The Quotations tab shows only on the Quotations View tick, and a role can hide the tab on screen with the visibility sections `inq_detail_quotations` and `tnd_detail_quotations`. Hiding is presentation only; the Quotations feature still decides access (`frontend/src/components/crm/InquiryDetailPanel.tsx:63`, `backend/app/core/features/crm.py:174`, `backend/app/core/features/crm.py:186`).

### 2.1 Quotation card

Below the status bar the card also prints "Conditions: <quote_conditions>" and "Contact: <name> · <email> · <phone>" when those older fields exist (`frontend/src/components/crm/InquiryDetailPanel.tsx:1327`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1331`).

Each quotation is a card, newest first (`backend/app/modules/crm/routes/workflow.py:421`). The card shows:

| Element | Behaviour | Source |
|---|---|---|
| Title line | `<quot_number> · <quotation_type>` and a revision selector when `revision_number` is above 0 | `frontend/src/components/crm/InquiryDetailPanel.tsx:1295`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1297` |
| Revision change list | Choosing a revision shows each changed field as old, an arrow, new. Labels come from a fixed map, for example "Total Price", "Line Items", "Terms & Conditions". A rich-text change is shown as plain text and an empty value as "(empty)" | `frontend/src/components/crm/InquiryDetailPanel.tsx:1305`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1433`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1442` |
| Summary line | client name, delivery time, "Valid till", "Submitted", and the discount when the user sees prices | `frontend/src/components/crm/InquiryDetailPanel.tsx:1321` |
| Lines | A lump-sum quotation shows a numbered Particulars list and "Total Price". An item-wise quotation shows a table with Description, Model No., Qty, Price/Unit, GST %, Subtotal, Total, a Discount row and a Grand Total. Money columns show only with quotation prices | `frontend/src/components/crm/InquiryDetailPanel.tsx:1333`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1345` |
| Terms | The rich Terms & Conditions in a collapsible block, else the older Payment and Notes lines | `frontend/src/components/crm/InquiryDetailPanel.tsx:1396` |
| Word document panel | `ManagedDocumentPanel` for the entity type `crm_quotation`, shown only to a user who sees quotation prices. It is editable only while the quotation is `draft` or `submitted` | `frontend/src/components/crm/InquiryDetailPanel.tsx:1405` |
| Download PDF | Shown with Quotations Print and quotation prices. Button text becomes "Generating…" while it runs | `frontend/src/components/crm/InquiryDetailPanel.tsx:1408` |
| "Create revision from this quotation" | Shown when the user may create quotations and the quotation is not `draft`. It opens the form as a new quotation | `frontend/src/components/crm/InquiryDetailPanel.tsx:1412` |
| Edit | Shown only while the status is `draft` and the user may modify the quotation | `frontend/src/components/crm/InquiryDetailPanel.tsx:1418` |

### 2.2 Status bar

The status pill uses the labels and colours below (`frontend/src/components/crm/QuotationStatusBar.tsx:17`, `frontend/src/components/crm/QuotationStatusBar.tsx:21`).

| Status | Label | Colour |
|---|---|---|
| `draft` | Draft | `#64748B` |
| `submitted` | Awaiting approval | `#D97706` |
| `approved` | Approved | `#2563EB` |
| `sent` | Sent to customer | `#7C3AED` |
| `accepted` | Accepted | `#16A34A` |
| `lost` | Lost | `#DC2626` |
| `expired` | Expired | `#DC2626` |

Buttons and notes in the bar:

| Control | Shown when | Result | Source |
|---|---|---|---|
| "Submit for approval" (primary) | status `draft` and the user may submit. The label is "Finalise quotation" when the status view says no approval is needed (`approval_rank` 0) | `POST .../submit` | `frontend/src/components/crm/QuotationStatusBar.tsx:117` |
| "Withdraw" | status `submitted` and the user may submit. Confirmation title "Withdraw from approval?", message "The quotation goes back to draft so you can change it." | `POST .../withdraw` | `frontend/src/components/crm/QuotationStatusBar.tsx:118` |
| "Approve", "Return", "Reject" | status `submitted` and the status view says `can_decide`. Approve confirms with "Approve this quotation?". Return opens a reason popup titled "Return for changes". Reject opens a reason popup titled "Reject this quotation" | `POST .../approve`, `.../return`, `.../reject` | `frontend/src/components/crm/QuotationStatusBar.tsx:119` |
| "Mark as sent to customer" | status `approved` and the user may work the quotation | `POST .../send` | `frontend/src/components/crm/QuotationStatusBar.tsx:126` |
| "Customer accepted" | status `sent` and the user may work the quotation. Optional remarks | `POST .../accept` | `frontend/src/components/crm/QuotationStatusBar.tsx:127` |
| "Customer rejected / lost" | status `approved` or `sent`. The reason is required | `POST .../lost` | `frontend/src/components/crm/QuotationStatusBar.tsx:128` |
| Waiting note | When an approval is pending: "<stage> stage — waiting on <names>". While `draft` with an approval level above 0: "Needs <level> approval" with the reasons in brackets | read only | `frontend/src/components/crm/QuotationStatusBar.tsx:104`, `frontend/src/components/crm/QuotationStatusBar.tsx:110` |
| Status comment | Under the pill for `draft`, `lost` and `accepted`, the stored `status_comment` (return, reject or withdraw reason, lost reason, acceptance remarks) | read only | `frontend/src/components/crm/QuotationStatusBar.tsx:130`, `frontend/src/components/crm/QuotationStatusBar.tsx:132` |
| Notes | `approved` without work rights: "Approved — the quotation's creator or the <inquiry or tender> owner marks it as sent to the customer." `expired`: "Validity ended without a decision — use "Create revision from this quotation" to offer it again (a finalised quotation can't be edited)." | read only | `frontend/src/components/crm/QuotationStatusBar.tsx:133`, `frontend/src/components/crm/QuotationStatusBar.tsx:134` |

The "Customer negotiating" text shows beside the pill for a `sent` quotation whose `customer_response` is "Negotiating" (`frontend/src/components/crm/QuotationStatusBar.tsx:102`). No button sets that value; only the API field `customer_response` does (section 3.4).

The reason popup refuses an empty reason for Return, Reject and Lost. For Lost the text is "Enter why the customer didn't take this quotation (price, delivery, competitor …) — it is saved on the quotation." For the others it is "Enter the reason — it is saved on the quotation and shown to the creator." (`frontend/src/components/crm/QuotationStatusBar.tsx:84`). If the status view cannot be loaded, an alert "Approval details could not be loaded — reload the <inquiry or tender>; if it persists check your connection." with a "Try again" button is shown (`frontend/src/components/crm/QuotationStatusBar.tsx:137`).

## 3. Workflow and statuses

### 3.1 Status values

The status values are fixed in code: `draft`, `submitted`, `approved`, `sent`, `accepted`, `lost`, `expired` (`backend/app/modules/crm/services/quotation_status.py:42`). The status is the source of truth. The column `customer_response` is a display mirror. The status service writes "— Awaiting —", "Accepted", "Rejected" (for `lost`) and "Expired" (for `expired`), and "Negotiating" through the customer-response path (`backend/app/modules/crm/services/quotation_status.py:52`, `backend/app/modules/crm/services/quotation_status.py:94`, `backend/app/modules/crm/services/quotation_status.py:95`). The write schema accepts only "— Awaiting —", "Accepted", "Rejected", "Negotiating" and the response field is a plain string, so "Expired" is returned but cannot be sent (`backend/app/modules/crm/models/inquiry.py:164`, `backend/app/modules/crm/models/inquiry.py:168`, `backend/app/modules/crm/schemas/workflow.py:16`). `OPEN_WITH_CUSTOMER` is `approved` and `sent`. `CLOSED` is `accepted`, `lost`, `expired` (`backend/app/modules/crm/services/quotation_status.py:46`, `backend/app/modules/crm/services/quotation_status.py:47`).

Every status change goes through `_set_status`. It sets `customer_response` to "Accepted", "Rejected" or "Expired" for `accepted`, `lost` or `expired`, and to "— Awaiting —" for any other status except a `sent` quotation that is not already closed. It stores the optional `status_comment` and writes an audit row with action `status_<status>` on entity type `quotation`, module `crm`, tab `inquiries_tenders` (`backend/app/modules/crm/services/quotation_status.py:85`, `backend/app/modules/crm/services/quotation_status.py:91`).

### 3.2 Transitions

| From | To | Trigger | Rule and message | Source |
|---|---|---|---|---|
| (new) | `draft` | Create quotation | Always starts as `draft` with `customer_response` "— Awaiting —", revision 0 | `backend/app/modules/crm/routes/workflow.py:526`, `backend/app/modules/crm/routes/workflow.py:529` |
| `draft` | `submitted` | Submit (approval needed) | Passes the submit checks (section 3.3). Opens an approval request on the central engine | `backend/app/modules/crm/services/quotation_status.py:311`, `backend/app/modules/crm/services/quotation_status.py:325` |
| `draft` | `submitted`, then `approved` at once | Submit (rank 0, no approval) | Status becomes `submitted`, then `approved` in the same call with `approved_by_id` empty | `backend/app/modules/crm/services/quotation_status.py:315`, `backend/app/modules/crm/services/quotation_status.py:316` |
| `submitted` | `approved` | Final approval stage decides "approved" | Engine callback `_decided`. Sets `approved_at` and `approved_by_id`. Refused with 409 if the quotation is no longer `submitted` | `backend/app/modules/crm/services/quotation_status.py:219`, `backend/app/modules/crm/services/quotation_status.py:223` |
| `submitted` | `draft` | Approver rejects or returns, or the submitter withdraws | Engine callback `_decided` for outcomes other than approved. The comment (or "withdrawn", or "no reason given") is stored in `status_comment` as "<Rejected, Returned for changes or Withdrawn> by <name>: <comment>" | `backend/app/modules/crm/services/quotation_status.py:230`, `backend/app/modules/crm/services/quotation_status.py:235` |
| `submitted` | `draft` | Withdraw | `engine.cancel_for_entity` with the reason "withdrawn by the submitter" | `backend/app/modules/crm/services/quotation_status.py:345` |
| `approved` | `sent` | Send | Only from `approved`. Stamps `sent_at`, `sent_by_id` and `submitted_date` (if empty). Sets `valid_until` from the default validity when empty. The payload may carry `sent_on` (default today; the screen never sends it). Refused when `valid_until` is before the send date | `backend/app/modules/crm/services/quotation_status.py:362` |
| `sent` | `accepted` | Accept | Only from `sent`. Refused when another quotation of the same record is already `accepted` | `backend/app/modules/crm/services/quotation_status.py:379` |
| `approved`, `sent` | `lost` | Lost | The reason is required | `backend/app/modules/crm/services/quotation_status.py:393` |
| `approved`, `sent` | `expired` | Valid Until passed | `expire_due` (section 3.7). No user action | `backend/app/modules/crm/services/quotation_status.py:447` |
| `approved`, `sent`, `accepted`, `lost`, `expired` | `draft` | Content revision | `on_revised` clears the approval, send and decision stamps and returns the quotation to `draft`. See section 3.6 | `backend/app/modules/crm/services/quotation_status.py:411` |
| `accepted`, `lost` | none | Reopen | Always refused (section 3.5) | `backend/app/modules/crm/services/quotation_status.py:403` |

The module docstring draws the same flow: draft to submitted to approved to sent, then accepted, lost, or expired (`backend/app/modules/crm/services/quotation_status.py:3`).

```mermaid
stateDiagram-v2
    [*] --> draft: Create quotation
    draft --> submitted: Submit (approval needed)
    draft --> approved: Submit (no approval needed)
    submitted --> approved: final approval stage approves
    submitted --> draft: reject, return or withdraw
    approved --> sent: Send
    approved --> lost: Lost (reason)
    approved --> expired: Valid Until passed
    sent --> accepted: Accept
    sent --> lost: Lost (reason)
    sent --> expired: Valid Until passed
    approved --> draft: content revision
    sent --> draft: content revision
    accepted --> draft: content revision
    lost --> draft: content revision
    expired --> draft: content revision
```

A content revision of an `accepted`, `lost` or `expired` quotation through the revise route is refused with 409 because only `draft` content can be edited and a `submitted` quotation must first be withdrawn (section 4.6). The arrows from those statuses in the diagram therefore show what `on_revised` can do when called, not what the routes allow. See "Code observations".

### 3.3 Submit checks

`submit` first checks the actor, then the status, then the content (`backend/app/modules/crm/services/quotation_status.py:286`).

| Check | Message | Source |
|---|---|---|
| Actor may change the quotation | 403 from `ensure_can_change` (section 5) | `backend/app/modules/crm/services/quotation_status.py:287` |
| Status is `draft` | 409 "Quotation <number> is <status label> — it can only be submitted for approval when it is Draft. Reload the <inquiry or tender>." | `backend/app/modules/crm/services/quotation_status.py:279`, `backend/app/modules/crm/services/quotation_status.py:288` |
| At least one line has a description | "it has no line item — add at least one item" | `backend/app/modules/crm/services/quotation_status.py:290` |
| Net value above zero | "its value is ₹0 — enter the unit prices (or the lump-sum price)" | `backend/app/modules/crm/services/quotation_status.py:293` |
| Quote Date present | "Quote Date is empty" | `backend/app/modules/crm/services/quotation_status.py:295` |
| Valid Until not already past | "Valid Until (dd-mm-yyyy) is already past — edit the quotation and set a later date" | `backend/app/modules/crm/services/quotation_status.py:297` |
| Combined | 422 "Can't submit quotation <number>: <problem; problem>." | `backend/app/modules/crm/services/quotation_status.py:300` |
| An approver exists for the required level | 422 "Can't submit quotation <number> for <level> approval: <hint>". The hints are listed in section 5.2 | `backend/app/modules/crm/services/quotation_status.py:307` |

### 3.4 Customer response mirror

`PATCH` accepts `customer_response` and `submitted_date` as status tracking, not content. A change of `customer_response` is mapped onto the status flow by `apply_customer_response` (`backend/app/modules/crm/services/quotation_status.py:424`).

| Value sent | Effect | Source |
|---|---|---|
| "Accepted" | If `approved`, send first; then accept (so it needs a valid send date and no other accepted quotation) | `backend/app/modules/crm/services/quotation_status.py:428` |
| "Rejected" | Mark lost with the existing `status_comment`, else "Rejected by the customer" | `backend/app/modules/crm/services/quotation_status.py:432` |
| "Negotiating" | If `approved`, send first; requires `sent`; sets `customer_response` to "Negotiating" and writes an audit row `negotiating` | `backend/app/modules/crm/services/quotation_status.py:434` |
| "— Awaiting —" | On `accepted` or `lost` it calls `reopen`, which always refuses. On any other status it only resets the mirror | `backend/app/modules/crm/services/quotation_status.py:440` |

The quotation form does not send `customer_response`; a revision explicitly removes it from the payload (`frontend/src/components/crm/InquiryDetailPanel.tsx:997`).

### 3.5 Final outcomes

A recorded outcome, accepted or lost, is final for everyone, administrators included (decision of the owner, 2026-10-28). `reopen` always raises 422 "Quotation <number> is <status> and a quotation status can't be undone. If the customer came back, create a revision from this quotation (it starts as a new draft)." The status view always returns `can_reopen` false (`backend/app/modules/crm/services/quotation_status.py:403`, `backend/app/modules/crm/services/quotation_status.py:499`). The reopen route still exists; before calling the service it runs the historic-order guard (section 8) (`backend/app/modules/crm/routes/quotation_status.py:122`).

### 3.6 Revision returns the quotation to draft

Any content revision is a new offer and needs approval again. `on_revised` cancels a pending approval ("the quotation was revised"), clears `approved_at`, `approved_by_id`, `sent_at`, `sent_by_id`, `decided_at`, `decided_by_id`, and sets `draft` with the note "<name> revised quotation <number> — back to draft; it needs approval again before it is sent." For a quotation already in `draft` it only resets a stale `customer_response` to "— Awaiting —" (`backend/app/modules/crm/services/quotation_status.py:411`).

### 3.7 Expiry and expiry reminders

`expire_due` moves every `approved` or `sent` quotation whose `valid_until` is before today to `expired`, sets the mirror to "Expired", and raises the event `quotation_expired` (`backend/app/modules/crm/services/quotation_status.py:447`).

`remind_expiring` raises the event `quotation_expiring` for every `approved` or `sent` quotation whose `valid_until` is exactly `EXPIRING_DAYS` (3) days away (`backend/app/modules/crm/services/quotation_status.py:463`, `backend/app/modules/crm/services/quotation_status.py:466`).

The daily CRM job `activity_followup_reminders` runs at 08:00 and calls `remind_expiring` as the last step of its role reminders (`backend/app/main.py:953`, `backend/app/main.py:955`, `backend/app/main.py:956`, `backend/app/tasks/followup_reminders.py:145`, `backend/app/tasks/followup_reminders.py:146`). Where `expire_due` is called is described in "Code observations".

## 4. Creating and revising a quotation

### 4.1 Routes

Every route exists for an inquiry (`/crm/inquiries/{inquiry_id}/...`) and for a tender (`/crm/tenders/{tender_id}/...`). The table gives the inquiry form; the tender form replaces the prefix. All paths are under `/api/v1`.

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /crm/inquiries/{id}/quotations` | `crm:inquiries_tenders.quotations:view` | List the quotations of the record, newest first. It first runs `expire_due` and commits if any changed | `backend/app/modules/crm/routes/workflow.py:417`, `backend/app/modules/crm/routes/workflow.py:424` |
| `GET /crm/quotations/{quot_id}` | `quotations:view` | Link target. Returns `id`, `inquiry_id`, `tender_id`, `quot_number`, `status`. 404 "Quotation not found — it may have been deleted." or a 404 naming the deleted parent: "The <kind> of this quotation was deleted — restore it from the recycle bin to open the quotation." Checks data scope | `backend/app/modules/crm/routes/quotation_status.py:55` |
| `POST /crm/inquiries/{id}/quotations` | `quotations:create` | Create a draft quotation | `backend/app/modules/crm/routes/workflow.py:547` |
| `PATCH /crm/inquiries/{id}/quotations/{qid}` | `quotations:edit` | Revise content, or record the customer response | `backend/app/modules/crm/routes/workflow.py:702` |
| `GET /crm/inquiries/{id}/quotations/{qid}/revisions` | `quotations:view` | Revision history (field, old, new, who, when) | `backend/app/modules/crm/routes/workflow.py:750` |
| `GET /crm/inquiries/{id}/quotations/{qid}/status` | `quotations:view` | Status view: label, amounts, approval state, which actions apply | `backend/app/modules/crm/routes/quotation_status.py:136` |
| `POST .../submit`, `POST .../withdraw` | `quotations:submit` | Submit for approval, withdraw | `backend/app/modules/crm/routes/quotation_status.py:141`, `backend/app/modules/crm/routes/quotation_status.py:146` |
| `POST .../approve`, `POST .../return` | `quotations:approve` | Decide on the central engine | `backend/app/modules/crm/routes/quotation_status.py:151`, `backend/app/modules/crm/routes/quotation_status.py:161` |
| `POST .../reject` | `quotations:reject` | Reject | `backend/app/modules/crm/routes/quotation_status.py:156` |
| `POST .../send`, `.../accept`, `.../lost`, `.../reopen` | `quotations:edit` | Work the offer | `backend/app/modules/crm/routes/quotation_status.py:166`, `backend/app/modules/crm/routes/quotation_status.py:171`, `backend/app/modules/crm/routes/quotation_status.py:176`, `backend/app/modules/crm/routes/quotation_status.py:181` |
| `GET .../pdf` | `quotations:print` | Quotation PDF (section 10.4) | `backend/app/modules/crm/routes/workflow.py:836` |
| `GET .../technical-offer-file` | `quotations:print` | The Technical Offer file attached to the quotation (section 10.4) | `backend/app/modules/crm/routes/workflow.py:951` |
| `DELETE /crm/inquiries/{id}/quotations/{qid}` | `quotations:delete` | Delete (section 8) | `backend/app/modules/crm/routes/workflow.py:867` |
| `GET /crm/quotation-products` | `quotations:view` | Product master choices for the line editor | `backend/app/modules/crm/routes/workflow.py:132` |
| `GET /crm/inquiries/{id}/quotation-products/{product_id}/price` | `quotations:view` | Price from the Product master's pricing conditions for this customer | `backend/app/modules/crm/routes/workflow.py:161` |
| `GET /crm/past-quotations?q=&limit=` | `quotations:view` | Recent quotations across live inquiries and tenders in the user's scope; `limit` is clamped to 1 to 100 | `backend/app/modules/crm/routes/workflow.py:434`, `backend/app/modules/crm/routes/workflow.py:451` |
| `/managed-documents/crm_quotation/{id}` and its sub-paths | View or Edit on the Quotations feature | Editable Word document (section 10.2) | `backend/app/modules/crm/routes/workflow.py:973`, `backend/app/modules/main/routes/documents.py:16` |

The routes for status actions use a thin wrapper per parent kind that loads the parent live (not soft-deleted, inside the user's data scope) and the quotation by id on that parent. A quotation of another record is a 404, never served through the wrong URL (`backend/app/modules/crm/services/quotation_parent.py:59`, `backend/app/modules/crm/services/quotation_parent.py:75`). The messages are "<Inquiry or Tender> not found or deleted — restore it before working on its quotations." and "Quotation not found — it may have been deleted, or it is not on this <kind>. Refresh the <kind>." (`backend/app/modules/crm/services/quotation_parent.py:69`, `backend/app/modules/crm/services/quotation_parent.py:83`).

### 4.2 The quotation form

The form is a popup (`FormSheet`). It has these sections and fields (`frontend/src/components/crm/InquiryDetailPanel.tsx:1058`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1124`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1136`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1225`).

| Section | Field | Behaviour |
|---|---|---|
| Fill from a past quotation (optional) | Search box | Shown only when creating and the record already has quotations. Copies items, prices and terms of an earlier quotation of this record; customer, Technical Offer and dates stay. The text says "Customer, Technical Offer and dates stay as they are for this <kind>; everything copied can be edited before saving." The list is the record's own quotations (`frontend/src/components/crm/InquiryDetailPanel.tsx:805`, `frontend/src/components/crm/InquiryDetailPanel.tsx:806`) |
| Quotation | Quotation Type (required) | "Domestic (INR)" or "Export (USD)" |
| Quotation | GST Type | "CGST + SGST (Intra-state)" or "IGST (Inter-state)". Hidden for Export |
| Quotation | Pricing | "Item-wise (price per line)" or "Lump sum (one total price)" |
| Quotation | Date of Quote (required) | Changing it moves Valid Until to quote date plus 30 days unless the user set their own validity |
| Quotation | Technical Offer | Dropdown of released and superseded offers of this record. Empty note: "No Technical Offer yet — R&D uploads theirs and the R&D head releases it to the BD team, or upload your own in this <kind>'s Technical Offers tab." Shows the offer date, an "Open file" link and a hint that a PDF is attached separately while a Word offer is placed first in the one Word file |
| Customer | Customer/Client (required), Contact Person Name, Contact Email, Contact Phone | Prefilled from the organization and contact (`frontend/src/components/crm/InquiryDetailPanel.tsx:627`, `frontend/src/components/crm/InquiryDetailPanel.tsx:628`) |
| Line Items | Product, Model No., Qty, Price/unit, GST %, line total, Details | Section 4.4 |
| Line Items | Total Price, GST % | Lump sum only. Total Price required |
| Terms | Quote Validity Date (required), Discount with a % or INR/USD selector | Discount is hidden for lump sum |
| Terms | Terms & Conditions (required) | Rich-text editor (section 6) with "Reuse terms from an earlier quotation or a saved payment term…" |

The popup subtitle for a revision is "Saving updates this quotation as revision r<N+1>; earlier versions stay available in its revision list." For a new quotation made from an existing one it is "Pre-filled from <number> (items and terms). Dates are reset; saving creates a new draft quotation that needs approval — <number> stays as it is." (`frontend/src/components/crm/InquiryDetailPanel.tsx:1026`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1028`). The validity default is `QUOTE_VALIDITY_DAYS = 30`, a constant in the screen (`frontend/src/components/crm/InquiryDetailPanel.tsx:540`).

On save the screen clears four fields that the Terms & Conditions editor replaced: `delivery_time`, `quote_conditions`, `payment_terms` and `notes` are sent as null (`frontend/src/components/crm/InquiryDetailPanel.tsx:970`, `frontend/src/components/crm/InquiryDetailPanel.tsx:971`). Saving is blocked while a save is in flight, so a double click cannot create two quotations (`frontend/src/components/crm/InquiryDetailPanel.tsx:948`).

Screen validation messages (all block the save with "Please fix the highlighted fields before saving the quotation.") (`frontend/src/components/crm/InquiryDetailPanel.tsx:894`):

| Field | Message |
|---|---|
| Customer | "Customer/Client is required." |
| Type | "Quotation Type is required." |
| Date | "Date of Quote is required." |
| Lines | "Add at least one line item." |
| Line product | "Pick the product from the list, or type the item name (a name not in the list is used for this quotation only)." |
| Quantity | "Quantity must be more than 0 — enter a positive number or leave it blank." |
| Price | "Price/Unit cannot be negative — enter 0 or more, or leave it blank." |
| GST | "GST % must be between 0 and 100 — fix it or leave it blank." |
| Lump sum price | "Total Price is required for a lump-sum offer — enter the price for the whole offer, or switch Pricing to Item-wise." |
| Lump sum GST | "GST % must be between 0 and 100." |
| Validity | "Quote Validity Date is required." and "Quote Validity Date (<date>) is before the Date of Quote (<date>). Set it on or after the quote date." |
| Discount | "Discount cannot be negative. Enter 0 or more, or leave it blank." / "Discount is <n>% — a percent discount cannot exceed 100%. Enter 100 or less, or switch the type to a flat amount." / "Flat discount (<n>) is more than the line items total (<total>). Reduce the discount." |
| Terms | "Terms & Conditions is required — write or paste the terms of this quotation (price basis, payment, delivery, warranty…)." |

### 4.3 Creating a quotation

`POST` creates the quotation under a row lock on the parent, so two saves on one record are serialised for numbering (`backend/app/modules/crm/routes/workflow.py:502`, `backend/app/modules/crm/routes/workflow.py:503`). Steps:

1. The actor must be inside the CRM Edit scope of the record. The tick Quotations Create and the Edit scope decide (owner, 2026-11-03 and 2026-11-14) (`backend/app/modules/crm/routes/workflow.py:504`, `backend/app/modules/crm/routes/workflow.py:505`).
2. Lines are prepared and validated (section 4.4).
3. The next number is assigned (section 4.5).
4. If `technical_offer_id` is sent, the offer must be quotable (section 7); the offer's number and date are copied onto the quotation so the printed quotation never changes (`backend/app/modules/crm/routes/workflow.py:509`, `backend/app/modules/crm/routes/workflow.py:511`, `backend/app/modules/crm/models/inquiry.py:148`).
5. For an Export quotation `lump_sum_gst_percent` and every line's `gst_percent` are cleared. For lump sum the lines' `unit_price` and `gst_percent` and the header `discount` and `discount_type` are cleared; for item-wise `price` and `lump_sum_gst_percent` are cleared (`backend/app/modules/crm/routes/workflow.py:512`, `backend/app/modules/crm/routes/workflow.py:516`, `backend/app/modules/crm/routes/workflow.py:522`).
6. `customer_response` is forced to "— Awaiting —", the status to `draft`, `revision_number` to 0, and `quot_number_base` to the new number (`backend/app/modules/crm/routes/workflow.py:526`, `backend/app/modules/crm/routes/workflow.py:529`).
7. Line `subtotal` and `total` are computed on the server and never trusted from the client: `subtotal = quantity x unit_price`; `total = subtotal` for Export, else `subtotal x (1 + gst_percent / 100)`; both rounded to 2 decimals (`backend/app/modules/crm/routes/workflow.py:532`, `backend/app/modules/crm/routes/workflow.py:537`, `backend/app/modules/crm/routes/workflow.py:539`).

Payload rules (`backend/app/modules/crm/schemas/workflow.py:60`):

| Rule | Message or limit | Source |
|---|---|---|
| `quotation_type` is Domestic or Export; `gst_type` is CGST_SGST or IGST; `pricing_mode` is itemwise or lumpsum; `discount_type` is percent or flat | fixed vocabularies | `backend/app/modules/crm/schemas/workflow.py:12`, `backend/app/modules/crm/schemas/workflow.py:15` |
| Line `quantity` greater than 0; `unit_price` at least 0; `gst_percent` 0 to 100 | field limits | `backend/app/modules/crm/schemas/workflow.py:25`, `backend/app/modules/crm/schemas/workflow.py:27` |
| `price` at least 0, `lump_sum_gst_percent` 0 to 100, `discount` at least 0 | field limits | `backend/app/modules/crm/schemas/workflow.py:72`, `backend/app/modules/crm/schemas/workflow.py:73`, `backend/app/modules/crm/schemas/workflow.py:78` |
| Percent discount cannot exceed 100 | "Discount is <n>% — a percent discount cannot exceed 100%. Enter 100 or less, or switch the discount type to a flat amount." | `backend/app/modules/crm/schemas/workflow.py:87` |
| Valid Until not before Quote Date | "Valid Until (<date>) is before the Quote Date (<date>). Set Valid Until on or after the quote date." | `backend/app/modules/crm/schemas/workflow.py:92` |
| Lump sum needs a price | "Pricing is set to Lump sum but Total Price is empty. Enter the total price for the whole offer, or switch Pricing to Item-wise." | `backend/app/modules/crm/schemas/workflow.py:97` |
| Terms are sanitized and limited | section 6 | `backend/app/modules/crm/schemas/workflow.py:8` |

### 4.4 Pricing lines (product and application)

Every line is chosen from the Product master (the finished-product master). A line has `product_id`, an optional `application_id`, `description`, `model_number`, `details`, `quantity`, `unit_price`, `gst_percent`, and the server-computed `subtotal` and `total`. The line also stores `list_price` and `price_override_reason`, linked to the Product master's pricing conditions (`backend/app/modules/crm/models/inquiry.py:196`, `backend/app/modules/crm/models/inquiry.py:213`, `backend/app/modules/crm/models/inquiry.py:216`, `backend/app/modules/crm/models/inquiry.py:219`).

`prepare_quotation_lines` runs on create and on any revision that sends lines (`backend/app/modules/crm/routes/workflow.py:91`):

| Rule | Message | Source |
|---|---|---|
| Entirely blank rows are dropped | none | `backend/app/modules/crm/routes/workflow.py:86`, `backend/app/modules/crm/routes/workflow.py:97` |
| A line with no product must have a typed name (a one-time item, owner 2026-11-12, used for this quotation only) | "Line <n>: pick the product from the list, or type the item name in the Product field (a name not in the list is used for this quotation only)." | `backend/app/modules/crm/routes/workflow.py:100`, `backend/app/modules/crm/routes/workflow.py:103` |
| The product must exist | "Line <n>: product #<id> does not exist — pick the product again from the list." | `backend/app/modules/crm/routes/workflow.py:107` |
| The product status must be `active` or `development` | "Line <n>: <name> is <status> and can't be quoted. Pick an active or in-development product, or ask Products to reactivate it." | `backend/app/modules/crm/routes/workflow.py:68`, `backend/app/modules/crm/routes/workflow.py:109` |
| An application, when given, must be a Product-master row of type `application`, and quotable | "Line <n>: that is not an application / attachment in the Product master. Pick one from the Application / attachment list, or clear it if the customer did not ask for one." and "Line <n>: <name> is <status> and can't be quoted. Pick an active or in-development application, or ask Products to reactivate it." | `backend/app/modules/crm/routes/workflow.py:115`, `backend/app/modules/crm/routes/workflow.py:118`, `backend/app/modules/crm/routes/workflow.py:122` |
| Description defaults to the product name; model number defaults to the product's model number | none | `backend/app/modules/crm/routes/workflow.py:125`, `backend/app/modules/crm/routes/workflow.py:127` |

The application is optional and not tied to the product: it is sold with the product only if the customer asks. Since 2026-10-28 an application or attachment is also quoted as its own line, and the screen's single Product dropdown lists products, applications and paid services in groups "Products", "Applications / attachments" and "Paid services" (`backend/app/modules/crm/routes/workflow.py:108`, `backend/app/modules/crm/routes/workflow.py:113`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1155`). The `application_id` field of the payload is still accepted for old quotations; the screen's save does send `application_id` only when a row carries one (`frontend/src/components/crm/InquiryDetailPanel.tsx:975`).

The lookup `GET /crm/quotation-products` returns two lists, `products` (every quotable product whose type is not `application`) and `applications`, ordered by code. It sits under the quotation permission because CRM users may not hold the Products app (`backend/app/modules/crm/routes/workflow.py:132`, `backend/app/modules/crm/routes/workflow.py:137`).

Picking a product prefills the unit price from the Product master's pricing conditions for this customer. A user without quotation prices gets `{"price": null}`. A missing product is a 404 "Product not found — pick the product again from the list." When the master has no price the screen says "<name> has no price for this customer in the Product master — type the Price/unit, or add a price under CRM › Products › <name> › Pricing." (`backend/app/modules/crm/routes/workflow.py:147`, `backend/app/modules/crm/routes/workflow.py:153`, `backend/app/modules/crm/routes/workflow.py:156`, `frontend/src/components/crm/InquiryDetailPanel.tsx:706`).

### 4.5 Numbering

| Item | Format | Source |
|---|---|---|
| Inquiry quotation | `QT-<part of the inquiry number after "INQ-">-<NN>`, for example `QT-2026-0042-01` (the example shape follows the code; the inquiry number itself is issued by the inquiry module). `NN` is two digits, `01`, `02`, and more digits after 99 | `backend/app/modules/crm/services/quotation_parent.py:115`, `backend/app/modules/crm/routes/workflow.py:484` |
| Tender quotation | `QT-TND-<part of the tender number after "TND-">-<NN>`. The `TND` marker keeps tender numbers apart from inquiry numbers | `backend/app/modules/crm/services/quotation_parent.py:115`, `backend/app/modules/crm/services/quotation_parent.py:120` |
| Fallback | If the parent has no `universal_id`, its row id is used in place of the suffix | `backend/app/modules/crm/services/quotation_parent.py:119`, `backend/app/modules/crm/services/quotation_parent.py:121` |
| Revision suffix | `<base>-r<revision_number>`, for example `QT-2026-0042-01-r2`. The base is `quot_number_base` and never changes | `backend/app/modules/crm/routes/workflow.py:680`, `backend/app/modules/crm/routes/workflow.py:681`, `backend/app/modules/crm/models/inquiry.py:138` |

The next sequence is the highest sequence found among the bases of the record's existing quotations plus the bases of deleted quotations, plus one. It is never a row count, because a count would re-issue a number after a delete. The numbers of deleted quotations stay burnt: the delete route records the base in an audit row of entity type `quotation_revision` and action `delete`, and the numbering reads those rows (`backend/app/modules/crm/routes/workflow.py:458`, `backend/app/modules/crm/routes/workflow.py:466`, `backend/app/modules/crm/routes/workflow.py:472`, `backend/app/modules/crm/routes/workflow.py:855`).

### 4.6 Revising a quotation

A revision edits the same row in place. It is not a new row. `PATCH` rules (`backend/app/modules/crm/routes/workflow.py:589`):

| Step | Rule | Message | Source |
|---|---|---|---|
| Scope | The parent is loaded live and inside the data scope | see 4.1 | `backend/app/modules/crm/routes/workflow.py:590` |
| Locked statuses | Only a `draft` quotation's content can be edited, by anyone including administrators; a content change on a `submitted` quotation is refused (row "Waiting for approval" below, `workflow.py:642`). The Word document, by contrast, stays editable while `submitted` (section 10.2). Recording the customer response alone (`customer_response`, `submitted_date`) is not a content edit | 409 "Quotation <number> is finalised (<status>) and can't be edited by anyone. To offer different prices or terms, use 'Create revision from this quotation' (or + Create Quote) on this <kind>." | `backend/app/modules/crm/routes/workflow.py:597`, `backend/app/modules/crm/routes/workflow.py:602` |
| Who | The quotation's creator, or someone whose CRM Edit scope covers the record | 403 text in section 5.3 | `backend/app/modules/crm/routes/workflow.py:606` |
| Dates | Valid Until not before Quote Date | 422 "Valid Until (<date>) is before the Quote Date (<date>). Set Valid Until on or after the quote date." | `backend/app/modules/crm/routes/workflow.py:611` |
| Discount | Percent not above 100 | 422 "Discount is <n>% — a percent discount cannot exceed 100%. Enter 100 or less, or switch the discount type to a flat amount." | `backend/app/modules/crm/routes/workflow.py:615` |
| Lump sum | Needs a price | 422 "Pricing is Lump sum but Total Price is empty. Enter the total price for the whole offer, or switch Pricing to Item-wise." | `backend/app/modules/crm/routes/workflow.py:621` |
| Lines | At least one line with a description | 422 "A quotation needs at least one line item with a Product and Application — add one before saving the revision." | `backend/app/modules/crm/routes/workflow.py:626` |
| Waiting for approval | A content change on a `submitted` quotation is refused | 409 "Quotation <number> is waiting for approval — withdraw it from approval before revising it." | `backend/app/modules/crm/routes/workflow.py:642` |
| Technical Offer | A changed `technical_offer_id` is re-checked and number and date recopied; cleared when empty | see section 7 | `backend/app/modules/crm/routes/workflow.py:628` |
| Normalisation | Same as create for Export and lump sum | none | `backend/app/modules/crm/routes/workflow.py:635` |

Fields that are `quotation_type`, `gst_type` or `pricing_mode` and are sent as null are ignored (`backend/app/modules/crm/routes/workflow.py:489`, `backend/app/modules/crm/routes/workflow.py:594`). Totals are always recomputed on the server, also after a type or pricing change with the same lines: `subtotal = quantity x unit_price` and `total = subtotal x (1 + gst_percent / 100)`. In the revise path the total uses the GST percent already cleared for Export and lump sum (`backend/app/modules/crm/routes/workflow.py:663`, `backend/app/modules/crm/routes/workflow.py:671`).

A revision counts only when real content changed. The change test is `value_changed` per field; `customer_response`, `submitted_date`, `technical_offer_number` and `technical_offer_date` never count by themselves. The line list counts as changed when its text summary changes (`description (model) x qty @ price GST n% — details`) (`backend/app/modules/crm/routes/workflow.py:649`, `backend/app/modules/crm/routes/workflow.py:651`, `backend/app/modules/crm/routes/workflow.py:557`, `backend/app/modules/crm/routes/workflow.py:673`). When something changed:

1. The historic-order guard runs (section 8).
2. `revision_number` is incremented by 1 and `quot_number` becomes `<base>-r<revision_number>`. This happens on every saved content change, also while the quotation is still `draft`.
3. If the status was not `draft`, or the customer response was not "— Awaiting —", the history records `status` old to "draft".
4. `on_revised` runs (section 3.6).
5. An audit row of entity type `quotation_revision`, action `revision` is written with the old and new values as JSON and the summary "<name> revised: <fields>." (`backend/app/modules/crm/routes/workflow.py:493`, `backend/app/modules/crm/routes/workflow.py:680`, `backend/app/modules/crm/routes/workflow.py:688`).

The revision list route returns the "revision" rows only (delete rows of the same entity type hold plain text and are never parsed), labelled `r1`, `r2`, ... in time order and shown newest first. Changes where old and new are equal after normalisation are dropped. A user without quotation prices gets the old and new values blanked for the money fields and for `items`, because the item text carries the price (`backend/app/modules/crm/routes/workflow.py:712`, `backend/app/modules/crm/routes/workflow.py:715`, `backend/app/modules/crm/routes/workflow.py:731`, `backend/app/modules/crm/routes/workflow.py:741`).

"Create revision from this quotation" in the screen is different: it opens the create form pre-filled and saves a new quotation row with its own base number, status `draft`, and revision 0. It is the only way to change a finalised quotation (`frontend/src/components/crm/InquiryDetailPanel.tsx:832`, `frontend/src/components/crm/InquiryDetailPanel.tsx:845`). "Revision" therefore has two meanings in the product: an in-place content revision of a draft (`-rN` suffix) and a new quotation derived from a finalised one.

## 5. Who can do what

### 5.1 Permissions

The Quotations feature lives under CRM, tab Inquiries & Tenders, and applies to an inquiry and to a tender. Permission keys have the form `crm:inquiries_tenders.quotations:<action>` (`backend/app/core/permission_registry.py:319`, `backend/app/core/permission_registry.py:322`, `backend/app/core/features/crm.py:7`). Until a role is customised, each action inherits a tab action (`backend/app/core/features/crm.py:32`, `backend/app/core/features/crm.py:34`).

| Action | Permission key | Inherits (until customised) | Used by | Source |
|---|---|---|---|---|
| View | `crm:inquiries_tenders.quotations:view` | tab view | list, status, revisions, link, lookups, Word document read | `backend/app/modules/crm/routes/workflow.py:425`, `backend/app/modules/crm/routes/quotation_status.py:131` |
| Create | `crm:inquiries_tenders.quotations:create` | tab edit | create | `backend/app/modules/crm/routes/workflow.py:548` |
| Edit | `crm:inquiries_tenders.quotations:edit` | tab edit | revise, send, accept, lost, reopen, Word document create and edit | `backend/app/modules/crm/routes/workflow.py:703`, `backend/app/modules/crm/routes/quotation_status.py:30` |
| Delete | `crm:inquiries_tenders.quotations:delete` | tab delete | delete | `backend/app/modules/crm/routes/workflow.py:868` |
| Submit | `crm:inquiries_tenders.quotations:submit` | tab edit | submit, withdraw | `backend/app/modules/crm/routes/quotation_status.py:29` |
| Approve | `crm:inquiries_tenders.quotations:approve` | tab approve | approve, return | `backend/app/modules/crm/routes/quotation_status.py:129` |
| Reject | `crm:inquiries_tenders.quotations:reject` | tab reject | reject | `backend/app/modules/crm/routes/quotation_status.py:130` |
| Print | `crm:inquiries_tenders.quotations:print` | tab print | PDF, Technical Offer file | `backend/app/modules/crm/routes/workflow.py:837` |
| Prices & margins | `crm:inquiries_tenders.prices:view` | tab view | quotation prices | `backend/app/core/features/crm.py:71` |

The feature help text says that until customised Approve, Reject and Print follow the Inquiries & Tenders row's own Approve, Reject and Print, which feed only this feature and Follow-ups (`backend/app/core/features/crm.py:28`, `backend/app/core/features/crm.py:35`).

### 5.2 Prices and margins

A user sees quotation prices if they hold Prices & margins, or if they can create, edit or approve quotations: editing implies seeing (`backend/app/modules/crm/access.py:245`, `backend/app/modules/crm/access.py:248`). Without that, the API blanks `price`, `lump_sum_gst_percent` and `discount` on the quotation and `unit_price`, `subtotal`, `total` and `list_price` on each line (`backend/app/modules/crm/access.py:236`, `backend/app/modules/crm/access.py:237`, `backend/app/modules/crm/routes/workflow.py:56`). The status view blanks `gross_value`, `discount_percent`, `net_value` and drops `approval_reasons`, because those quote the value and discount against the limits (`backend/app/modules/crm/access.py:238`, `backend/app/modules/crm/routes/quotation_status.py:47`). The PDF and the Word document are the priced offer and open only for such a user: 403 "The quotation document shows its prices, and you don't have CRM › Inquiries & Tenders › Prices & margins. Ask an admin to add it to one of your roles (Organization › Role & Permissions)." (`backend/app/modules/crm/routes/workflow.py:171`).

### 5.3 Data scope

Quotations are children of the inquiry or tender and are not registered as scoped records; every route checks the parent (`backend/app/modules/crm/access.py:60`).

| Action | Rule | Source |
|---|---|---|
| Read, list, download | The parent must be live and inside the user's CRM data scope | `backend/app/modules/crm/services/quotation_parent.py:71` |
| Create, revise, submit, withdraw, send, accept, lost | Quotations feature tick plus `can_change_quotation`: the quotation's creator, or anyone whose CRM Edit scope covers the record. The default Edit scope is the record's creator and BD owner; for an inquiry also the sales engineer (owner, 2026-11-03). It is set per role in Role & Permissions (Data access > Edit), never as a hard-coded creator rule | `backend/app/modules/crm/access.py:194`, `backend/app/modules/crm/access.py:197`, `backend/app/modules/crm/services/quotation_status.py:273` |
| Delete | Administrator only (section 8) | `backend/app/modules/crm/routes/workflow.py:850` |
| Approve, return, reject | Must be a step approver on the engine request; the creator and the submitter cannot approve (section 9.4) | `backend/app/modules/crm/services/quotation_status.py:267`, `backend/app/modules/crm/services/quotation_status.py:302` |

A 403 for a user outside the Edit scope reads: "You can't <verb> quotation <number> — it was made by someone else and <inquiry or tender> <number> is outside your CRM Edit scope ('<level>'). Ask its creator, the <inquiry or tender>'s BD owner, or an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." When no quotation exists yet, the sentence starts "You can't create a quotation on this <kind> —" without the "made by someone else" part (`backend/app/modules/crm/services/quotation_parent.py:96`, `backend/app/modules/crm/services/quotation_parent.py:109`).

The screen mirrors the same rule in `quotationChangeable`: creator, or whoever may change the parent. The "submit" and "work" buttons use the Submit and Edit ticks together with it (`frontend/src/components/crm/changeRights.ts:49`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1326`).

## 6. Terms & Conditions (rich text)

Since 2026-11-18 one rich-text editor replaces the form fields Quote Conditions, Payment Terms and Notes. The text is saved as sanitised HTML in `crm_quotations.terms_html` and is what the quotation prints when set. The older columns `payment_terms`, `quote_conditions`, `notes` stay for older quotations and the mobile app (`backend/app/modules/crm/services/rich_terms.py:1`, `backend/app/modules/crm/models/inquiry.py:182`, `backend/app/modules/crm/models/inquiry.py:185`).

| Rule | Detail | Source |
|---|---|---|
| Length limit | 60,000 characters. Message: "Terms & Conditions are <n> characters long - keep them within 60,000 (attach a separate document for very long terms)." | `backend/app/modules/crm/services/rich_terms.py:22`, `backend/app/modules/crm/services/rich_terms.py:88` |
| Allowed tags | Bold (`b`, `strong`), italic (`i`, `em`), underline (`u`), paragraph-like blocks (`p`, `div`, `h1` to `h6`, all written as `p`), lists (`ul`, `ol`, `li`) and `br`. Every attribute is dropped | `backend/app/modules/crm/services/rich_terms.py:24`, `backend/app/modules/crm/services/rich_terms.py:25`, `backend/app/modules/crm/services/rich_terms.py:26`, `backend/app/modules/crm/services/rich_terms.py:51` |
| Dropped with their content | `script`, `style`, `head`, `title`, `iframe`, `object`, `noscript`, `template` | `backend/app/modules/crm/services/rich_terms.py:27` |
| Empty result | If no readable text is left the value becomes null | `backend/app/modules/crm/services/rich_terms.py:94` |
| Sanitising point | Applied by the schema validator on create and update, and again when the printable blocks are built | `backend/app/modules/crm/schemas/workflow.py:8`, `backend/app/modules/crm/services/rich_terms.py:178` |
| Markers | Bullets are "•" at the top level and "–" at a nested level. Numbered lists use `1.`, `2.` at the top level and `a.`, `b.` at the nested level | `backend/app/modules/crm/services/rich_terms.py:109` |

The screen requires Terms & Conditions (section 4.2), but the API does not: `terms_html` may be null on create and update. A quotation without `terms_html` prints the older fields instead (section 10.3). For a quotation saved before 2026-11-18, the screen builds the editor text from the older fields: it adds "Price basis: <conditions>" unless the conditions are the legacy "Standard T&C" or already contained in the other text, then the payment clauses, then "Delivery: <time>" when no clause mentions delivery, then the notes (`frontend/src/components/crm/InquiryDetailPanel.tsx:560`, `frontend/src/components/crm/InquiryDetailPanel.tsx:564`, `frontend/src/components/crm/InquiryDetailPanel.tsx:567`, `frontend/src/components/crm/InquiryDetailPanel.tsx:571`).

"Reuse terms" lists the terms of the record's earlier quotations (group "Earlier quotations") and the saved payment terms (group "Saved payment terms"). Picking one replaces the editor text. When the editor already has text a dialog "Replace the Terms & Conditions?" asks first, with confirm label "Replace" (`frontend/src/components/crm/InquiryDetailPanel.tsx:715`, `frontend/src/components/crm/InquiryDetailPanel.tsx:726`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1272`). Saved payment terms are maintained in [crm-masters.md](crm-masters.md).

## 7. Link to the Technical Offer

A quotation can quote against one Technical Offer of the same inquiry or tender. The offer is picked on the form by `technical_offer_id` (`backend/app/modules/crm/models/inquiry.py:150`). The rules for who uploads, releases and numbers an offer are in [technical-offers-and-mom.md](technical-offers-and-mom.md). The quotation side:

| Rule | Message | Source |
|---|---|---|
| The offer must belong to this record (same source and record id) | 422 "That Technical Offer doesn't belong to this <kind> — reopen the quotation form and pick one from the list." | `backend/app/modules/crm/routes/workflow.py:221`, `backend/app/modules/crm/routes/workflow.py:225` |
| The offer must be `released` or `superseded` | 422 "Technical Offer <number> isn't released yet (<reason>). Ask R&D to release it (R&D › Requirements), then pick it again." The reason is "waiting for the R&D head's release", "returned by the R&D head — R&D has to upload a corrected file", or "not uploaded yet" | `backend/app/modules/crm/routes/workflow.py:227`, `backend/app/modules/crm/routes/workflow.py:231` |
| The offer's number and date are copied onto the quotation | `technical_offer_number`, `technical_offer_date` | `backend/app/modules/crm/routes/workflow.py:511` |
| The screen preselects the offer whose status is `released` for a new quotation | none | `frontend/src/components/crm/InquiryDetailPanel.tsx:625`, `frontend/src/components/crm/InquiryDetailPanel.tsx:629` |

The quotation document prints "Technical offer #" and "Technical offer date" in the meta block (section 10). The generated document combines the offer with the quotation as described in section 10.4.

## 8. Rules and limits

| Rule | Detail and message | Source |
|---|---|---|
| One accepted quotation per record | 409 "Quotation <other number> of this <kind> is already accepted — one accepted offer per <kind>. Mark <other number> as lost first if the customer took this offer instead." An `accepted` quotation can never be changed to `lost` (section 3.5), so the instruction in this message cannot be followed (observation 3) | `backend/app/modules/crm/services/quotation_status.py:382`, `backend/app/modules/crm/services/quotation_parent.py:125` |
| Send date against validity | 422 "Quotation <number> is valid only until <date>, before the send date. This quotation is already approved, so its Valid Until can't be edited — use 'Create revision from this quotation' on the <kind> to offer it again with a new Valid Until (the new quotation needs approval)." | `backend/app/modules/crm/services/quotation_status.py:368` |
| Default validity | When `valid_until` is empty at send, it is quote date (or today) plus the setting `quotation_default_validity_days` (default 30) | `backend/app/modules/crm/services/quotation_status.py:356`, `backend/app/modules/crm/settings.py:40` |
| Status guard | Each action names the allowed statuses: "Quotation <number> is <status label> — it can only be <verb> when it is <status labels joined by ' or '>. Reload the <kind>." The verbs are "submitted for approval", "withdrawn", "marked as sent", "marked as accepted", "marked as lost", "marked as under negotiation" | `backend/app/modules/crm/services/quotation_status.py:279` |
| Decide a quotation that is not waiting | 409 "Quotation <number> is <status label>, not awaiting approval — reload the <kind>." and 409 "Quotation <number> has no open approval request — withdraw it and submit again." | `backend/app/modules/crm/routes/quotation_status.py:92`, `backend/app/modules/crm/routes/quotation_status.py:97` |
| Reason on return or reject | 422 "Enter a reason — the quotation's creator sees it and revises the offer." The route checks any decision other than approve | `backend/app/modules/crm/routes/quotation_status.py:98` |
| Comment length | `comment` has a maximum of 2000 characters | `backend/app/modules/crm/schemas/workflow.py:181` |
| Deleted parent | The approval screen, inbox and email link refuse a decision once the quotation or its record is deleted: "This quotation was deleted after it was sent for approval, so there is nothing to decide — refresh the approval inbox." and "The <inquiry or tender> of quotation <number> was deleted — restore the <inquiry or tender> from the recycle bin first, then decide this approval." | `backend/app/modules/crm/services/quotation_status.py:244` |
| Historic sales order | A quotation that a live historic sales order was raised from cannot be revised, deleted or reopened, and its customer response cannot be changed to a different value (409 "... can't be given a different customer response: ..."; `workflow.py:689` to `:692`): 409 "Quotation <number> can't be <revised, deleted or reopened>: historic sales order <number> was raised from it — make a new quotation instead." The live order statuses are `draft`, `pending_approval`, `confirmed`, `in_execution`, `partially_delivered`, `delivered`, `closed`, `on_hold` | `backend/app/modules/crm/routes/workflow.py:573`, `backend/app/modules/sales/models/order.py:28` |
| Delete | Order of checks: the route dependency `quotations:delete` first; then the parent is loaded live and in scope (404 or scope error); then the administrator check, 403 "Only an admin can delete this quotation."; then the generic delete guard; then the historic-order guard. A non-admin who holds the tick therefore gets the 404 or scope error before the "Only an admin" message. The number is burnt, any pending approval is cancelled ("the quotation was deleted"), the row and its lines are deleted, the reply is "Quotation deleted" | `backend/app/modules/crm/routes/workflow.py:868`, `backend/app/modules/crm/routes/workflow.py:847`, `backend/app/modules/crm/routes/workflow.py:850`, `backend/app/modules/crm/routes/workflow.py:852`, `backend/app/modules/crm/routes/workflow.py:853`, `backend/app/modules/crm/routes/workflow.py:861` |
| Word document of a finalised quotation | Creating or changing it is refused: 409 "Quotation <number> is finalised (<status>), so its Word document can't be created or changed by anyone — open or download it, or use Download PDF. For a changed offer use + Create Quote." | `backend/app/modules/crm/routes/workflow.py:896` |
| Product in the line must exist and be quotable | section 4.4 | `backend/app/modules/crm/routes/workflow.py:105` |

## 9. Approvals

### 9.1 Approval type

| Document | Approval type | Approver | Source |
|---|---|---|---|
| CRM quotation | `crm.quotation`, entity `crm_quotation`, link `/dashboard/crm/quotations/{id}` | BD Head, then Senior manager, then Director, by rank | `backend/app/modules/crm/services/quotation_status.py:49`, `backend/app/modules/crm/services/quotation_status.py:260`, `backend/app/modules/crm/services/quotation_status.py:262` |

The transaction is registered on the central approval engine with `require_permission=True`, `distinct_approvers=False` and `allow_self_approval=False`. The workflow is administered in Organization › Approval Workflows (`backend/app/modules/crm/services/quotation_status.py:267`). The label is "CRM quotation" and the description "Price / discount release of a quotation before it is sent to the customer — BD Head, then Senior manager / Director by value or discount (limits in CRM › Settings › Quotation approval limits)." (`backend/app/modules/crm/services/quotation_status.py:261`).

### 9.2 Approval level (rank)

The release limits decide a rank from 0 to 3. Each default stage applies from its rank (`backend/app/modules/crm/services/quotation_status.py:66`).

| Rank | Label | Stages that apply | Source |
|---|---|---|---|
| 0 | no approval | none, approved at once | `backend/app/modules/crm/services/quotation_status.py:53` |
| 1 | BD Head | BD Head | `backend/app/modules/crm/services/quotation_status.py:68` |
| 2 | Senior manager | BD Head, Senior manager | `backend/app/modules/crm/services/quotation_status.py:70` |
| 3 | Director | BD Head, Senior manager, Director (top approver) | `backend/app/modules/crm/services/quotation_status.py:72` |

`approval_rank` is evaluated as follows (`backend/app/modules/crm/services/quotation_status.py:127`):

1. If the workflow `crm.quotation` exists and its "Approval required" switch is off, the rank is 0 and the reason is "approval is switched off in Organization › Approval Workflows › CRM quotation". That text is a system reason: for a user who is not an administrator the status view hides it, and the approval event text omits it (`backend/app/modules/crm/services/quotation_status.py:124`, `backend/app/modules/crm/services/quotation_status.py:485`, `backend/app/modules/crm/services/quotation_status.py:318`).
2. Value is the net amount (section 9.3); `pct` is the effective header discount percent.
3. The rank starts at 0 only when the setting `quotation_auto_approve_value` is above 0, the value is at most that figure, and there is no discount; otherwise it starts at 1.
4. If the setting `quotation_partner_value` is non-zero and the value exceeds it: rank 3, reason "value ₹<value> above the Director limit ₹<limit>". Else if `quotation_director_value` is non-zero and the value exceeds it: rank at least 2, reason "value ₹<value> above the Senior manager limit ₹<limit>".
5. If the discount percent exceeds `quotation_partner_discount_percent`: rank 3, reason "discount <n>% above <limit>%". Else if it exceeds `quotation_director_discount_percent`: rank at least 2, with the same reason form.

The status view evaluates the rank only while the quotation is `draft`; for other statuses `approval_rank` is null (`backend/app/modules/crm/services/quotation_status.py:484`).

### 9.3 Settings

The limits are module settings of CRM, group "Quotation approval limits" (`backend/app/modules/crm/settings.py:20`, `backend/app/modules/crm/settings.py:25`). Defaults shown are the defaults in code; the values in use are in Open questions.

| Setting key | Label | Type, default in code | Limits | Source |
|---|---|---|---|---|
| `quotation_head_id` | BD Head (quotation approver) | user, none | If blank, the head of the Sales or BD department is used | `backend/app/modules/crm/settings.py:27` |
| `quotation_auto_approve_value` | No approval up to (₹, incl. GST) | decimal, 0.0 | min 0. 0 = every quotation needs the BD Head | `backend/app/modules/crm/settings.py:30` |
| `quotation_director_value` | Senior manager approval above (₹, incl. GST) | decimal, 5000000.0 | min 0 | `backend/app/modules/crm/settings.py:32` |
| `quotation_partner_value` | Director approval above (₹, incl. GST) | decimal, 20000000.0 | min 0 | `backend/app/modules/crm/settings.py:34` |
| `quotation_director_discount_percent` | Senior manager approval for a discount above (%) | decimal, 10.0 | 0 to 100 | `backend/app/modules/crm/settings.py:36` |
| `quotation_partner_discount_percent` | Director approval for a discount above (%) | decimal, 20.0 | 0 to 100 | `backend/app/modules/crm/settings.py:38` |
| `quotation_default_validity_days` | Default validity (days) | int, 30 | 1 to 365 | `backend/app/modules/crm/settings.py:40` |

The group "Quotation approval limits" holds only these seven keys. The notification rules of the CRM create events (organization, inquiry, tender) are separate groups named "Notification — <label>" and do not concern quotations (`backend/app/modules/crm/settings.py:14`, `backend/app/modules/crm/settings.py:20`, `backend/app/modules/crm/settings.py:23`, `backend/app/core/notify_rules.py:29`, `backend/app/core/notify_rules.py:31`). The settings moved from the retired Sales module on 2026-10-30; the migration copied the old values (`backend/app/modules/crm/settings.py:7`).

Amounts used for the rank (`quotation_amounts`) (`backend/app/modules/crm/services/quotation_status.py:105`):

| Pricing | Gross | Discount percent | Net |
|---|---|---|---|
| Lump sum | `price x (1 + lump_sum_gst_percent / 100)`, with GST 0 for Export, rounded to 2 decimals | 0 | gross |
| Item-wise | sum of the line `total`, rounded to 2 decimals | percent: the discount capped at 100. Flat: `discount / gross x 100`, capped at 100. Percent when the type is empty. 0 when discount or gross is 0 or less | `gross x (1 - pct / 100)`, rounded to 2 decimals |

The discount is therefore applied to the GST-inclusive total, and the net is GST-inclusive. The settings labels say "incl. GST", which matches.

### 9.4 Who approves

The submit step builds the engine context: `approval_rank`, `discount_percent`, and three lists of eligible users. Those lists are the stage approvers (`backend/app/modules/crm/services/quotation_status.py:302`):

| Context field | Who | Source |
|---|---|---|
| `sales_head_ids` ("BD Head" stage) | The user in `quotation_head_id`; if blank, every active user flagged department head whose department, in lowercase, contains "sales" or equals "bd", "business development", "sales/bd" or "sales & bd". The key keeps the old name `sales_head_ids` because stored workflows refer to it | `backend/app/modules/crm/services/quotation_status.py:59`, `backend/app/modules/crm/services/quotation_status.py:158`, `backend/app/modules/crm/services/quotation_status.py:164` |
| `director_ids` ("Senior manager" stage) | Active users flagged `is_director` (shown as "Senior manager" in the role labels) | `backend/app/modules/crm/services/quotation_status.py:178` |
| `partner_ids` ("Director" stage) | Active users flagged `is_partner` (shown as "Director"). The submit hint says to mark the Director in Organization › Info › Directors | `backend/app/modules/crm/services/quotation_status.py:178`, `backend/app/modules/crm/services/quotation_status.py:188` |

A candidate must also hold Approve on the Quotations feature, and the creator and the submitter are excluded (`makers`) (`backend/app/modules/crm/services/quotation_status.py:180`, `backend/app/modules/crm/services/quotation_status.py:302`). The engine request is opened with `amount` = net value, `exclude_user_ids` = the makers, a reference of the quotation number, and a title built as "Quotation <number> — <customer>, [tender <number>, ]₹<net>[, discount <n>%]" (`backend/app/modules/crm/services/quotation_status.py:325`). No administrator override exists by being administrator; the engine only offers reassignment.

If a required level has no eligible approver, submit refuses with the message below (`backend/app/modules/crm/services/quotation_status.py:183`):

| Level | Hint text |
|---|---|
| BD Head | "No BD Head can approve this quotation — set one in CRM › Settings › Quotation approval limits › BD Head (or mark the Sales / BD department head), and give them 'Approve' on CRM › Inquiries & Tenders › Quotations. The creator / submitter can't approve." |
| Senior manager | "No Senior manager other than the creator / submitter holds 'Approve' on CRM › Inquiries & Tenders › Quotations — grant it in Organization › Role & Permissions, or raise the Senior manager limits in CRM › Settings › Quotation approval limits." |
| Director | "No Director other than the creator / submitter holds 'Approve' on CRM › Inquiries & Tenders › Quotations — mark the Director in Organization › Info › Directors and grant that permission." |

### 9.5 Decisions

`_decide` requires the quotation to be `submitted` and an open (pending) engine request, then a reason for any decision other than approve, then calls `engine.decide` (`backend/app/modules/crm/routes/quotation_status.py:90`). The status view reports `can_decide` from the engine for the current user, the pending stage name and the approver names (`backend/app/modules/crm/services/quotation_status.py:493`). The approval inbox, the approval email links and the link page use the engine's own screens; the quotation's own `validate_decision` callback runs for them (`backend/app/modules/crm/services/quotation_status.py:244`).

When the engine finishes, `_decided` runs: on "approved" the quotation becomes `approved` with "Quotation <number> approved by <name> — ready to send."; on reject, return or withdrawal it becomes `draft` (section 3.2).

### 9.6 Events

The quotation role events are registered with the notification system (`backend/app/core/events/crm.py:12`). Members hear only about records they can open (CRM data scope) (`backend/app/core/events/crm.py:7`, `backend/app/modules/crm/services/quotation_status.py:206`).

| Event key | Label | Fires when | Audience permission | Default channels | Kind | Source |
|---|---|---|---|---|---|---|
| `quotation_submitted` | Quotation sent for approval | A quotation is submitted for approval | `crm` `inquiries_tenders` `quotations` `approve` | bell, Teams | approval | `backend/app/core/events/crm.py:12`, `backend/app/modules/crm/services/quotation_status.py:335` |
| `quotation_approved` | Quotation approved | Released at the last stage, or approved at once (rank 0) | `quotations` `view` | bell | info | `backend/app/core/events/crm.py:31`, `backend/app/modules/crm/services/quotation_status.py:226`, `backend/app/modules/crm/services/quotation_status.py:320` |
| `quotation_returned` | Quotation returned for changes | An approver returns it | `quotations` `view` | bell | info | `backend/app/core/events/crm.py:36` |
| `quotation_rejected` | Quotation rejected | An approver rejects it | `quotations` `view` | bell | info | `backend/app/core/events/crm.py:41` |
| `quotation_expired` | Quotation expired | `expire_due` moves a quotation to `expired` | `quotations` `view` | bell | info | `backend/app/core/events/crm.py:46` |
| `quotation_expiring` | Quotation validity ending soon | Validity ends in 3 days (daily job) | `quotations` `view` | bell, Teams | reminder | `backend/app/core/events/crm.py:75` |

A withdrawal is the submitter's own act and raises no role event (`backend/app/modules/crm/services/quotation_status.py:238`). The role event for submission skips the engine's step approvers (they are told directly) and the makers (`backend/app/modules/crm/services/quotation_status.py:332`, `backend/app/modules/crm/services/quotation_status.py:338`). The role events for approval, return and reject skip the requester, who already gets the engine's own notice (`backend/app/modules/crm/services/quotation_status.py:225`, `backend/app/modules/crm/services/quotation_status.py:238`, `backend/app/modules/crm/services/quotation_status.py:241`). Which roles receive each event and on which channel is set in Role › Notifications (see [crm-settings-and-access.md](crm-settings-and-access.md)). Details printed in each event are Quotation, the inquiry or tender number, Customer and "Net value" (`backend/app/modules/crm/services/quotation_status.py:207`).

## 10. Generated documents

### 10.1 Document context

The PDF and the Word builders read the same context so both print the same client block, numbers and terms. The context is built by `quotation_document_context` (`backend/app/modules/crm/routes/workflow.py:760`). Contents:

| Group | Fields |
|---|---|
| Header | `quot_number`, `revision_number`, `quotation_type`, `gst_type`, `quote_date`, `valid_until`, `pricing_mode`, `delivery_time` |
| Tender | `tender_number`: for a tender quotation the tender's own number, else our tender record number; for an inquiry quotation none |
| Technical Offer | `technical_offer_number`, `technical_offer_date` |
| Client | `client_name`, `client_address` (the organization's address, city, state and PIN joined by commas), `client_gst_number` from the organization, `client_contact_name`, `client_contact_email`, `client_contact_phone` |
| Prices | `price`, `lump_sum_gst_percent`, `discount`, `discount_type`, and the lines (`description`, `model_number`, `details`, `quantity`, `unit_price`, `gst_percent`, `subtotal`, `total`) |
| Terms | `payment_terms`, `notes`, `quote_conditions`, `terms_html` |
| Currency | `currency_symbol` = "$" for Export, else "Rs." |

### 10.2 The Word document of record

The Word document is a managed document with entity type `crm_quotation`, handled by the generic routes under `/managed-documents/{entity_type}/{entity_id}`: read, create (`POST`, optionally `regenerate`), changes, edit (returns the editing URL), download docx, and upload (`backend/app/modules/main/routes/documents.py:46`, `backend/app/modules/main/routes/documents.py:52`, `backend/app/modules/main/routes/documents.py:63`, `backend/app/modules/main/routes/documents.py:69`, `backend/app/modules/main/routes/documents.py:75`, `backend/app/modules/main/routes/documents.py:85`). The quotation adapter grants View through `crm:inquiries_tenders.quotations:view` and Edit through `crm:inquiries_tenders.quotations:edit` (`backend/app/modules/crm/routes/workflow.py:973`).

The target loader (`backend/app/modules/crm/routes/workflow.py:879`):

| Rule | Source |
|---|---|
| Quotation exists, its record is live and inside the data scope | `backend/app/modules/crm/routes/workflow.py:880`, `backend/app/modules/crm/routes/workflow.py:884`, `backend/app/modules/crm/routes/workflow.py:885` |
| Open or download needs Quotations View; create, edit or upload needs Quotations Edit. Both need quotation prices | `backend/app/modules/crm/routes/workflow.py:888`, `backend/app/modules/crm/routes/workflow.py:892` |
| Create, edit or upload also needs the right to change the quotation (creator or Edit scope) | `backend/app/modules/crm/routes/workflow.py:893` |
| Create, edit or upload is refused once the quotation is not `draft` or `submitted` | `backend/app/modules/crm/routes/workflow.py:896` |
| The document is tied to the quotation's current `revision_number`, so a Word document made before a later content revision is no longer the document of record for the new revision | `backend/app/modules/crm/routes/workflow.py:902` |
| Word files are stored in SharePoint folder `CRM-Quotations` / quotation base number; file name stem is the quotation number made file-safe | `backend/app/modules/crm/routes/workflow.py:903`, `backend/app/modules/crm/routes/workflow.py:904` |
| The first version is built by `_quotation_docx` | `backend/app/modules/crm/routes/workflow.py:905` |

SharePoint must be configured: otherwise the managed-document service refuses with 503 "SharePoint is not configured on this server (SHAREPOINT_SITE_ID is empty), so editable documents can't be stored. Ask an admin to set it." (`backend/app/modules/main/services/managed_documents.py:112`). The Word-first rule applies: once a Word document exists for the quotation's current revision, it (with any edits made in Word) is the document of record and the PDF is its current PDF rendering, not a fresh render (`backend/app/modules/main/services/managed_documents.py:87`, `backend/app/modules/crm/routes/workflow.py:816`, `backend/app/modules/crm/routes/workflow.py:819`, `backend/app/modules/crm/routes/workflow.py:821`).

### 10.3 Contents of the quotation document

The Word builder `build_quotation_docx` mirrors the PDF builder section by section; amounts, words and text helpers are imported from the PDF module so both print identical numbers (`backend/app/modules/crm/reports/quotation_docx.py:1`, `backend/app/modules/crm/reports/quotation_docx.py:24`). The letterhead for Word comes from `utils/docx_letterhead.py`; for the PDF the letterhead images `logo.JPG` (header) and `logo-1.JPG` (footer) are cropped to their content and drawn edge to edge on every page (`backend/app/modules/crm/reports/quotation_docx.py:29`, `backend/app/modules/crm/reports/quotation_pdf.py:36`, `backend/app/modules/crm/reports/quotation_pdf.py:115`). The PDF uses the font Aptos when both Aptos font files are present in the templates folder, otherwise Helvetica (`backend/app/modules/crm/reports/quotation_pdf.py:41`, `backend/app/modules/crm/reports/quotation_pdf.py:46`). The page is A4 with 0.55 inch side margins (`backend/app/modules/crm/reports/quotation_pdf.py:63`, `backend/app/modules/crm/reports/quotation_pdf.py:64`).

| Section | Item-wise quotation | Lump-sum quotation | Source |
|---|---|---|---|
| Title | "QUOTATION" | "COMMERCIAL OFFER" (the line "Quotation type: Domestic or Export" is printed under the title in both cases) | `backend/app/modules/crm/reports/quotation_pdf.py:300`, `backend/app/modules/crm/reports/quotation_pdf.py:363`, `backend/app/modules/crm/reports/quotation_pdf.py:365` |
| Client block | "CLIENT", name, address (sentence case), "GSTIN: <number>", contact name, email, phone | same | `backend/app/modules/crm/reports/quotation_pdf.py:374`, `backend/app/modules/crm/reports/quotation_pdf.py:379` |
| Meta block | "Quotation #", "Quotation date", then when present "Tender No.", "Technical offer #", "Technical offer date", "Valid Until", "Delivery Time" | same | `backend/app/modules/crm/reports/quotation_pdf.py:389`, `backend/app/modules/crm/reports/quotation_pdf.py:399` |
| Lines | Columns "#", "Description", "Model no.", "Qty", "Unit price (<currency>)", "Taxable value (<currency>)", "GST %" (not for Export), "Total (<currency>)". The item's detail lines are printed under the description in a smaller muted style | Columns "S.No." and "Particulars": the item name lines, "Model - <number>", the detail lines, "Qty - <n>" | `backend/app/modules/crm/reports/quotation_pdf.py:452`, `backend/app/modules/crm/reports/quotation_pdf.py:309`, `backend/app/modules/crm/reports/quotation_docx.py:132` |
| Totals | Taxable value, then IGST, or CGST and SGST each at half the GST total (not for Export), then Discount (label "Discount (<n>%)" for percent), then "Grand total", then "Amount in words: ..." | One line "Total Price: <currency> <price>" plus " + <n>% GST" for Domestic when a GST percent is set, then "Amount in words" of the price | `backend/app/modules/crm/reports/quotation_pdf.py:507`, `backend/app/modules/crm/reports/quotation_pdf.py:325`, `backend/app/modules/crm/reports/quotation_docx.py:177` |
| Terms heading | "TERMS AND CONDITIONS" | "PRICE TERMS & CONDITIONS" | `backend/app/modules/crm/reports/quotation_pdf.py:301` |
| Signatory | Right aligned line and "Authorized Signatory" | "FOR & ON BEHALF OF", "Premnath Rail", "C/o PREMNATH ENGINEERING WORKS", left aligned | `backend/app/modules/crm/reports/quotation_pdf.py:302`, `backend/app/modules/crm/reports/quotation_docx.py:251` |

Number formatting (`backend/app/modules/crm/reports/quotation_pdf.py:221`, `backend/app/modules/crm/reports/quotation_pdf.py:237`, `backend/app/modules/crm/reports/quotation_pdf.py:263`):

| Item | Rule |
|---|---|
| Amount | Two decimals. Domestic uses Indian digit grouping (for example `10,00,00,000.00`); Export uses international grouping. A missing value prints "-" |
| Quantity | Rounded to a whole number with thousands separators; missing prints "-" |
| Amount in words | Domestic: Crore, Lakh, Thousand, "Rupees ... Only", with "and <n> Paise Only" for a fractional part. Export: Billion, Million, Thousand, "US Dollars ... Only", with "and <n> Cents Only". Zero prints "Zero". The whole number is `int(round(amount))` but the paise are `int(round((amount - int(amount)) * 100))`: for 100.60 the code gives 101 and 60, so the words read "One Hundred One Rupees and Sixty Paise Only" (observation 16). The Word document reuses the same function |
| Totals | The grand total is the sum of the line totals minus the discount. The taxable value and GST totals are summed from the line subtotals and GST percent |
| Discount in the document | Percent when `discount_type` is exactly "percent"; any other value, including an empty type, is treated as a flat amount |

Terms printing (`backend/app/modules/crm/reports/quotation_pdf.py:545`, `backend/app/modules/crm/reports/quotation_pdf.py:574`, `backend/app/modules/crm/reports/quotation_docx.py:214`):

1. If `terms_html` has readable content, it prints under the terms heading as written: paragraphs, numbered and bulleted clauses with hanging markers (indent grows with nesting), and bold, italic and underline runs. The PDF registers a bold face for Aptos only; italic prints upright in Aptos (`backend/app/modules/crm/reports/quotation_pdf.py:49`).
2. Otherwise the older fields print. Item-wise: sub-labels "Payment Terms", "Quote Conditions", "Notes". Lump sum: one plain list of Payment terms then Notes, with no sub-labels and without Quote Conditions (`backend/app/modules/crm/reports/quotation_pdf.py:193`). Text is converted to sentence case (only the first letter of each sentence is capitalised) and a run-on "1. xyz 2. abc" is split into separate numbered points (`backend/app/modules/crm/reports/quotation_pdf.py:148`, `backend/app/modules/crm/reports/quotation_pdf.py:183`).
3. The terms flow point by point; the heading is glued to the first point and the last point to the signatory, so neither is left alone on a page (`backend/app/modules/crm/reports/quotation_pdf.py:574`).

User text is XML-escaped before it reaches the PDF engine (`backend/app/modules/crm/reports/quotation_pdf.py:136`). The PDF module refuses to fetch remote resources (`backend/app/modules/crm/reports/quotation_pdf.py:17`).

### 10.4 PDF and Technical Offer file

`GET .../pdf` (`backend/app/modules/crm/routes/workflow.py:811`):

1. Loads the parent live and checks quotation prices (section 5.2).
2. File name is `<quot_number>.pdf`, or `Quotation-<id>.pdf` when there is no number.
3. If a Word document exists for the current revision, the PDF is that document's current PDF.
4. Otherwise it renders the PDF fresh from the data. If the quotation quotes a Technical Offer whose file is a PDF (an uploaded PDF, or an older offer written in Word and rendered to PDF), that PDF is placed first and the quotation PDF after it using a PDF merge (`backend/app/modules/crm/routes/workflow.py:823`, `backend/app/utils/document_merge.py:25`).

For the Word document the first build is `_quotation_docx`: the commercial quotation, and when the offer is Word (an uploaded .docx, or an older Word offer as last saved) the offer on top and the quotation after a page break in one file (`backend/app/modules/crm/routes/workflow.py:961`, `backend/app/utils/document_merge.py:15`). An offer uploaded as PDF is not merged into the Word file; it goes to the customer as a separate attachment through `GET .../technical-offer-file`. The form says so: "Technical Offer <number> is a PDF, so it is attached separately — it is not merged into the Word quotation." for a PDF, and for a Word offer "The quotation document will have Technical Offer <number> first, then the commercial quotation on the next page, in one Word file (editable in Word)." (`frontend/src/components/crm/InquiryDetailPanel.tsx:1113`). That route returns 404 "Quotation <number> doesn't quote a Technical Offer — pick one in the quotation first." when no offer is picked (`backend/app/modules/crm/routes/workflow.py:940`, `backend/app/modules/crm/routes/workflow.py:947`).

## 11. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| CRM inquiries and tenders | Parent record; data scope, number prefix, customer name, BD owner, deleted state. See [inquiries.md](inquiries.md) and [tenders.md](tenders.md) | `backend/app/modules/crm/services/quotation_parent.py:48` |
| CRM organization | Address, city, state, PIN, GST number printed on the document | `backend/app/modules/crm/routes/workflow.py:764`, `backend/app/modules/crm/routes/workflow.py:778` |
| Products (Product master) | Line product and application, status check, default description and model, unit price from pricing conditions | `backend/app/modules/crm/routes/workflow.py:105`, `backend/app/modules/crm/routes/workflow.py:151` |
| R&D Technical Offers | The offer a quotation quotes against, section 7 and [technical-offers-and-mom.md](technical-offers-and-mom.md) | `backend/app/modules/crm/routes/workflow.py:221` |
| Central approval engine | Transaction `crm.quotation`, see section 9 and [approval types](../../03-reference/approval-types.md) | `backend/app/modules/crm/services/quotation_status.py:260` |
| Managed documents and SharePoint | Editable Word quotation | `backend/app/modules/crm/routes/workflow.py:973` |
| Audit log | Status changes (entity `quotation`) and content revisions (entity `quotation_revision`) | `backend/app/modules/crm/services/quotation_status.py:85`, `backend/app/modules/crm/routes/workflow.py:493` |
| Sales (historic orders) | A live historic sales order raised from the quotation locks revise, delete and reopen (`source_quotation_id` on the order) | `backend/app/modules/crm/routes/workflow.py:579`, `backend/app/modules/sales/models/order.py:122` |
| CRM reporting | A reporting dataset `quotation` lists one row per quotation of a live inquiry or tender in scope; see [crm-dashboard-and-analytics.md](crm-dashboard-and-analytics.md) | `backend/app/modules/crm/reporting.py:10` |
| Finance | In the files documented here, no quotation action posts to the ledger or reads Finance data. Customer invoicing is in [../finance/customer-invoicing-and-billing.md](../finance/customer-invoicing-and-billing.md) | `backend/app/modules/crm/services/quotation_status.py:1` |

## 12. Code observations

1. **Expiry is not run by a scheduled job.** The status diagram and docstring say the quotation becomes `expired` through a "daily job" (`backend/app/modules/crm/services/quotation_status.py:7`). The only caller of `expire_due` in the CRM code is the list route, which runs it whenever someone lists the quotations of a record (`backend/app/modules/crm/routes/workflow.py:419`). The scheduled job `activity_followup_reminders` calls `remind_expiring` only (`backend/app/tasks/followup_reminders.py:146`). A quotation past its validity stays `approved` or `sent` until someone opens the Quotations tab of its record, and the `quotation_expired` event fires at that moment.
2. **Notification details can carry the net value to users without prices.** `_event` always adds a "Net value" detail from `quotation_amounts` and does not check quotation-price rights. Events other than `quotation_submitted` go to roles holding only Quotations View, a right that does not by itself allow seeing prices (`backend/app/modules/crm/services/quotation_status.py:203`, `backend/app/modules/crm/services/quotation_status.py:207`, `backend/app/core/events/crm.py:33`, `backend/app/modules/crm/access.py:245`).
3. **The accepted-quotation error gives an instruction that cannot be followed.** The accept error appears only when another quotation of the record is already `accepted`, and it says to mark that quotation as lost first. Only `approved` and `sent` quotations can be marked lost, and an accepted quotation is final (`backend/app/modules/crm/services/quotation_status.py:382`, `backend/app/modules/crm/services/quotation_status.py:395`, `backend/app/modules/crm/services/quotation_status.py:403`). The practical way to offer again is a new quotation made with "Create revision from this quotation".
4. **`discount_type` empty is percent in one place and flat in another.** `quotation_amounts` treats an empty type as percent (`backend/app/modules/crm/services/quotation_status.py:116`); the PDF and Word documents treat any value other than "percent" as flat (`backend/app/modules/crm/reports/quotation_pdf.py:519`, `backend/app/modules/crm/reports/quotation_docx.py:188`). The create schema leaves `discount_type` empty by default (`backend/app/modules/crm/schemas/workflow.py:79`). A third reading exists on screen: the card's discount row treats an empty type as percent (`frontend/src/components/crm/InquiryDetailPanel.tsx:1375`). The quotation screen always sends the type with a discount (`frontend/src/components/crm/InquiryDetailPanel.tsx:964`), so the mismatch can occur only for a client that sends a discount without a type.
5. **A discount reduces the grand total but not the printed CGST and SGST lines.** The documents compute tax on the line subtotals, then subtract the discount from the GST-inclusive grand total (`backend/app/modules/crm/reports/quotation_pdf.py:507`, `backend/app/modules/crm/reports/quotation_pdf.py:517`). The rank also uses the discounted GST-inclusive net (`backend/app/modules/crm/services/quotation_status.py:121`).
6. **A zero discount limit makes any discount escalate.** Both discount limits accept 0 (`min=0`). With `quotation_partner_discount_percent` set to 0 any discount above 0 gives rank 3 (`backend/app/modules/crm/settings.py:36`, `backend/app/modules/crm/settings.py:38`, `backend/app/modules/crm/services/quotation_status.py:149`). A zero value limit, by contrast, switches that value check off (`backend/app/modules/crm/services/quotation_status.py:143`, `backend/app/modules/crm/services/quotation_status.py:146`).
7. **Hard-coded 30 days on the screen.** The form defaults Valid Until to quote date plus 30 days (`frontend/src/components/crm/InquiryDetailPanel.tsx:540`). The setting `quotation_default_validity_days` applies only when a quotation is sent with an empty Valid Until (`backend/app/modules/crm/services/quotation_status.py:366`). Because the screen requires a Valid Until (`frontend/src/components/crm/InquiryDetailPanel.tsx:921`), the setting rarely applies to quotations made from the screen.
8. **Quotation approval text still says Sales.** The status bar comment names "Sales › Settings › Quotation approval" while the settings moved to CRM (`frontend/src/components/crm/QuotationStatusBar.tsx:5`, `backend/app/modules/crm/settings.py:7`).9. **`reopen` is a route that always fails.** Both `reopen` routes exist but the service always refuses; the status view fixes `can_reopen` to false (`backend/app/modules/crm/services/quotation_status.py:403`, `backend/app/modules/crm/services/quotation_status.py:499`).
10. **`on_revised` handles statuses the revise route never lets through.** The revise route lets a content change through only on a `draft` quotation: other statuses are refused at line 602 and `submitted` at line 642 (`backend/app/modules/crm/routes/workflow.py:602`, `backend/app/modules/crm/routes/workflow.py:642`). The branches of `on_revised` for `submitted` (cancel the approval, `quotation_status.py:413`), `approved`, `sent`, `accepted`, `lost`, `expired` can therefore be reached only by a path that bypasses the route; none was found in the files documented here (`backend/app/modules/crm/services/quotation_status.py:415`).
11. **Revision number rises on every saved draft change.** A quotation edited three times while still a draft is `<base>-r3` and its history lists three revisions (`backend/app/modules/crm/routes/workflow.py:680`, `backend/app/modules/crm/routes/workflow.py:681`).
12. **Tracking-only save on a submitted quotation.** The check that refuses edits of a `submitted` quotation runs after normalisation keys such as `price` and `lump_sum_gst_percent` have been added to the update set (`backend/app/modules/crm/routes/workflow.py:635`, `backend/app/modules/crm/routes/workflow.py:640`, `backend/app/modules/crm/routes/workflow.py:642`). A payload that only records `customer_response` on a `submitted` quotation therefore also gets the "waiting for approval" refusal. This is consistent with the intent (nothing is recorded while waiting) but the check reads the normalised set, not the user's payload.
13. **Unused cross-record search.** `GET /crm/past-quotations` and `crmApi.listPastQuotations` exist, but the screen's "Fill from a past quotation" lists only the record's own quotations, as the owner decided on 2026-10-27 (`backend/app/modules/crm/routes/workflow.py:434`, `frontend/src/lib/api.ts:781`, `frontend/src/components/crm/InquiryDetailPanel.tsx:801`, `frontend/src/components/crm/InquiryDetailPanel.tsx:806`).
14. **Column `version` is unused.** The model keeps `version` with default "V1" (`backend/app/modules/crm/models/inquiry.py:141`); none of the files documented here read or change it.
15. **Technical Offer file errors stop the document.** `_technical_offer_docx` and `_technical_offer_pdf` call `offer_file`, which can raise 404 or 503 (no file on record, SharePoint not configured); neither handler catches it, so the quotation PDF or Word build fails in that case (`backend/app/modules/crm/routes/workflow.py:925`, `backend/app/modules/crm/routes/workflow.py:936`).
16. **Amount in words mixes rounded rupees with unrounded paise.** `rupees = int(round(amount))` rounds 100.60 to 101 while `paise = int(round((amount - int(amount)) * 100))` gives 60, so the words read "One Hundred One Rupees and Sixty Paise Only". Any total with a fractional part of 0.50 or more prints a rupee figure one too high next to the paise. The Word document reuses the function (`backend/app/modules/crm/reports/quotation_pdf.py:270`, `backend/app/modules/crm/reports/quotation_pdf.py:271`, `backend/app/modules/crm/reports/quotation_docx.py:24`). The arithmetic was run for 100.60 (101 and 60).

## 13. Not built or switched off

| Item | Evidence |
|---|---|
| Reopening an accepted or lost quotation | Refused by design (owner, 2026-10-28), section 3.5 |
| Sales orders from a quotation | Retired 2026-10-30; only the guard for old orders remains (`backend/app/modules/crm/routes/workflow.py:573`) |
| Editing a finalised quotation or its Word document | Refused for everyone, administrators included (`backend/app/modules/crm/routes/workflow.py:602`, `backend/app/modules/crm/routes/workflow.py:896`) |
| A status that sets "Negotiating" from a button | No screen control; the value can be set only through the API field `customer_response` (`backend/app/modules/crm/services/quotation_status.py:434`) |
| Inquiry stage driven by quotation status | No code found in the quotation routes or services (section 1) |
| Quotation PDF in a template chosen by the user | One fixed layout each for item-wise and lump sum (`backend/app/modules/crm/reports/quotation_pdf.py:300`) |

## Open questions

1. What are the live values of the quotation approval settings (`quotation_head_id`, auto-approve value, Senior manager and Director value limits, Senior manager and Director discount limits, default validity days)? Default in code is listed in section 9.3; the live values were not checked.
2. Is the `crm.quotation` workflow in Organization › Approval Workflows active, and which stage approvers are configured? The code treats an inactive workflow as "no approval needed" (`backend/app/modules/crm/services/quotation_status.py:131`). The live state was not checked.
3. Is the Aptos font pair present in the deployed templates folder? The PDF uses Aptos only when both files exist, otherwise Helvetica (`backend/app/modules/crm/reports/quotation_pdf.py:46`). The deployment image contents were not checked.
4. Should an expired quotation be marked by a scheduled job rather than when a user lists the quotations (observation 1)? Checked: callers of `expire_due` in `backend/app` and the job list in `backend/app/main.py`.
5. Should notification details hide "Net value" for recipients without quotation prices (observation 2)? Checked: `_event` and the Quotations View audience.
6. Should the Terms & Conditions be required by the API as well as by the screen? Checked: `QuotationCreate` and `QuotationUpdate` accept a null `terms_html`.
7. Is the reopen route to be removed, since it always refuses (observation 9)? Checked: routes and service.
8. Should the amount in words use the rounded or the truncated rupee figure together with the paise (observation 16)? Checked: the `_amount_in_words` arithmetic for 100.60.
