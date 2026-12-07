---
doc_id: ERP-MOD-CRM-008
title: CRM - Customer requirement and hand-off to R&D
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development users, R&D heads and engineers, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/rnd_requests.py, backend/app/modules/crm/routes/inquiries.py, backend/app/modules/crm/routes/tenders.py, backend/app/modules/crm/routes/workflow.py, backend/app/modules/crm/services/requirement_change.py, backend/app/modules/crm/services/requirement_movement.py, backend/app/modules/crm/services/technical_offer.py, backend/app/modules/crm/models/rnd_request.py, backend/app/modules/crm/models/requirement_comment.py, backend/app/modules/crm/schemas/document.py, backend/app/modules/crm/routes/documents.py, backend/app/modules/rnd/routes/requirements.py, backend/app/modules/rnd/routes/requirement_work.py, backend/app/modules/rnd/routes/documents.py, backend/app/modules/rnd/services/requirements.py, backend/app/modules/rnd/services/requirement_access.py, backend/app/modules/rnd/services/events.py, backend/app/modules/rnd/models/requirement.py, backend/app/modules/rnd/tasks/review_reminders.py, backend/app/core/events/crm.py, backend/app/core/events/rnd.py, backend/app/utils/email.py, frontend/src/components/crm/RequirementMovementTab.tsx, frontend/src/components/crm/ChangeRequirementSheet.tsx, frontend/src/components/crm/RndIntakeCard.tsx, frontend/src/components/crm/DiscussionDocumentPicker.tsx, frontend/src/components/crm/TechnicalOfferPickerDialog.tsx, frontend/src/components/crm/RndReplySheet.tsx, frontend/src/components/crm/RndRequestBlock.tsx, frontend/src/components/crm/CrmDocumentFolder.tsx, frontend/src/components/rnd/RequirementDocumentsTab.tsx, frontend/src/components/crm/InquiryDetailPanel.tsx, frontend/src/components/crm/TenderDetailPanel.tsx, frontend/src/types/rndIntake.ts
---

# CRM - Customer requirement and hand-off to R&D

This document covers what BD writes down as the customer's requirement on an inquiry or a tender, and how BD hands it to R&D: the "Send Technical Requirement to R&D" action, re-sending and the reason it asks for, "Change requirement" after a send, the requirement movement history, R&D's questions and BD's replies, the take-back of a requirement, the one-click sharing of files between BD and R&D, and the R&D side only as far as CRM triggers it. The R&D module itself (tasks, technical offers, projects) is not described here. The inquiry and tender records are in [inquiries.md](inquiries.md) and [tenders.md](tenders.md). The stage rules that can take a requirement back are in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md). BD's own technical offers and the offer a quotation quotes are in [technical-offers-and-mom.md](technical-offers-and-mom.md). Client documents attached to a send are described in [document-library.md](document-library.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [R&D API](../../03-reference/api/rnd.md), [CRM tables](../../03-reference/database/crm.md), [R&D tables](../../03-reference/database/rnd.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

The hand-off is the Customer > BD > R&D step of the core flow. BD qualifies a customer requirement; when it needs technical review, BD sends it to R&D, whose head accepts it and distributes the work. R&D answers CRM with remarks or documents, or closes the request with a reason when no R&D input is needed. BD then continues with the quotation. The hand-off links two modules through these tables: `crm_rnd_requests` (one row per send), `crm_rnd_request_queries` (R&D's questions to BD) and, on the R&D side, `rnd_requirements` with `rnd_requirement_revisions` (`backend/app/modules/crm/models/rnd_request.py:22`, `backend/app/modules/crm/models/rnd_request.py:57`, `backend/app/modules/rnd/models/requirement.py:31`, `backend/app/modules/rnd/models/requirement.py:50`).

## 2. Terms and identifiers

| Term | Meaning | Source |
|---|---|---|
| Customer Requirement | The text in `product_spec` of the first product and of each additional product of an inquiry. The label on screen is "Customer Requirement". A tender has no such text | `backend/app/modules/crm/services/requirement_change.py:35`, `frontend/src/components/crm/InquiryForm.tsx:571` |
| Send | One successful "Send Technical Requirement to R&D". It creates one audit row `<module>_tor` with a snapshot, one `crm_rnd_requests` row and one R&D revision | `backend/app/modules/crm/services/requirement_movement.py:59`, `backend/app/modules/crm/services/requirement_movement.py:323` |
| R&D ID | `RDR-<year>-<NNNN>`, created at the first send of a record; one per record (unique per `source` and `record_id`) | `backend/app/modules/rnd/services/requirements.py:151`, `backend/app/modules/rnd/models/requirement.py:33`, `backend/app/modules/rnd/models/requirement.py:34` |
| Revision | `R0` at the first send, then `R1`, `R2` ... for each later send. The revision code is `<R&D ID>-R<n>`, for example `RDR-2026-0001-R1` | `backend/app/modules/rnd/services/requirements.py:158`, `backend/app/modules/rnd/services/requirements.py:168` |
| Offer number | The number the send is known by. Since the owner decision of 2026-10-30 there is no separate TOR number: the offer number of a send is its revision code | `backend/app/modules/crm/services/requirement_movement.py:349`, `backend/app/modules/crm/services/requirement_movement.py:351` |
| `technical_offer_number`, `technical_offer_sent_at` | Columns on the inquiry and tender holding the latest offer number and the time of the latest send | `backend/app/modules/crm/routes/inquiries.py:519`, `backend/app/modules/crm/routes/inquiries.py:530` |
| Movement | The history of sends of one record, read from the audit log | `backend/app/modules/crm/services/requirement_movement.py:1` |
| Legacy TOR number | `TOR-<suffix of the record number>`; still produced by `offer_number()` for the old Word draft, not used for new sends | `backend/app/modules/crm/services/technical_offer.py:35` |

## 3. Screens and components

| Component | Where it is used | What it does | Source |
|---|---|---|---|
| `TechnicalOfferPickerDialog` | Inquiry and tender detail pages, opened by "Send Technical Requirement to R&D" or "Re-send to R&D" | The send popup: reason (on a re-send), Response Due Date, Remarks to R&D, reference client documents | `frontend/src/components/crm/TechnicalOfferPickerDialog.tsx:30`, `frontend/src/components/crm/InquiryDetailPanel.tsx:364` |
| `RndIntakeCard` | Under the page header of both detail pages | Shows the R&D ID, revision and review state; "Returned by R&D" block and "Re-send to R&D" button when returned | `frontend/src/components/crm/RndIntakeCard.tsx:12` |
| `RndWaitingBanner` | Both detail pages, when R&D asked a question that BD has not answered | Purple banner "R&D is waiting for your response" with "Reply to R&D" | `frontend/src/components/crm/RequirementMovementTab.tsx:51`, `frontend/src/components/crm/InquiryDetailPanel.tsx:308` |
| `RndReplySheet` | Opened from the banner | BD's answer to R&D's question | `frontend/src/components/crm/RndReplySheet.tsx:28` |
| `ChangeRequirementSheet` | Inquiry detail page only, opened by "Change requirement" | Edits the Customer Requirement after a send, as a new revision or a same-revision correction; also exports the reason fields reused by the send popup | `frontend/src/components/crm/ChangeRequirementSheet.tsx:106` |
| `RequirementMovementTab` (default export) | Not rendered by any page. Its helper functions are used | The component lists every send with changes since the previous send and the documents sent | `frontend/src/components/crm/RequirementMovementTab.tsx:91` |
| `DiscussionDocumentPicker` | Not used by any file | A popup to attach already-uploaded Client or Internal documents to a requirement discussion message | `frontend/src/components/crm/DiscussionDocumentPicker.tsx:24` |
| `CrmDocumentFolder` | The Documents tab of both detail pages (Client and Internal folders) | Besides upload, shows a "With R&D" pill on a BD file already shared with R&D, or a "Share with R&D" button (record sent to R&D and the user may change the record), and lists a file R&D shared back under the category "Shared by R&D" | `frontend/src/components/crm/CrmDocumentFolder.tsx:126`, `frontend/src/components/crm/CrmDocumentFolder.tsx:190`, `frontend/src/components/crm/CrmDocumentFolder.tsx:192` |
| `RequirementDocumentsTab` | The R&D requirement page, Documents tab | Lists the requirement's files by group; a file that did not come from the business team and that the user may download carries "Share with BD"; once shared it shows "Shared with BD" (a button to stop sharing for the person who shared it or the R&D head, a plain pill for others) | `frontend/src/components/rnd/RequirementDocumentsTab.tsx:192`, `frontend/src/components/rnd/RequirementDocumentsTab.tsx:203` |
| `RndRequestBlock` | Used by `RequirementMovementTab` and by the R&D requirement page | The request card with respond, ask, close actions for the R&D side | `frontend/src/components/crm/RequirementMovementTab.tsx:8` |

The R&D requirement page lives at `/dashboard/rnd/requirements/<source>/<signed ref>`; the CRM pages link to it from the R&D ID in the card and from the notification email (`frontend/src/components/crm/RndIntakeCard.tsx:25`, `backend/app/modules/crm/routes/inquiries.py:543`).

### 3.1 The buttons on the inquiry and tender pages

| Button | Shown when | Enabled when | Source |
|---|---|---|---|
| "Send Technical Requirement to R&D" | The user holds `crm:inquiries_tenders.send_tor:create` | Never sent, or the record was edited after the last send (`updated_at` later than `technical_offer_sent_at`), or R&D returned it. Otherwise disabled with the title "Already sent as <number> — to change what R&D has, use Change requirement." (inquiry) or "Already sent as <number> — edit the tender to send again." (tender) | `frontend/src/components/crm/InquiryDetailPanel.tsx:180`, `frontend/src/components/crm/InquiryDetailPanel.tsx:186`, `frontend/src/components/crm/InquiryDetailPanel.tsx:262`, `frontend/src/components/crm/TenderDetailPanel.tsx:244` |
| "Change requirement" | Inquiry only: `send_tor:create`, plus the record is changeable by the user and the Edit tick, plus the requirement is locked by a send | Always when shown | `frontend/src/components/crm/InquiryDetailPanel.tsx:201`, `frontend/src/components/crm/InquiryDetailPanel.tsx:277` |
| "Re-send to R&D" (in the R&D card) | R&D returned the requirement and the user holds `send_tor:create` | Not while sending | `frontend/src/components/crm/RndIntakeCard.tsx:56` |
| "Reply to R&D" (banner) | An unanswered R&D question exists | When the user holds `send_tor:create`; otherwise disabled with the hint "Replying to R&D needs Inquiries & Tenders › Send Technical Requirement (TOR) to R&D › Create in your role. Ask your admin, or ask the BD owner to reply." | `frontend/src/components/crm/RequirementMovementTab.tsx:71` |

The enabled state of the send button is only a hint to the user. The real gate on the server is the "requirement changed" check (section 6.2). Status and priority toggles keep the old `updated_at` in the browser state so that they do not re-arm the button (`frontend/src/components/crm/InquiryDetailPanel.tsx:152`).

The inquiry page also blocks opening the popup when Product or Customer Requirement is empty with the message "Please fill Product and Customer Requirement (click Edit) before sending the Technical Requirement to R&D — otherwise R&D gets a document with no requirement details." (`frontend/src/components/crm/InquiryDetailPanel.tsx:190`, `frontend/src/components/crm/InquiryDetailPanel.tsx:204`). The tender page has no such check.

### 3.2 The send popup

Title "Send Technical Requirement to R&D"; subtitle "The whole R&D team sees the requirement under R&D › Requirements; whoever answers after the due date must give a reason." Buttons "Cancel" and "Send" (`frontend/src/components/crm/TechnicalOfferPickerDialog.tsx:75`).

| Section | Fields | Source |
|---|---|---|
| "Why are you sending this again?" | Only when the record was sent before: Reason (required: "Customer changed requirement", "Correction of BD's mistake" or "Other") and Note (required, at least 10 characters, when the reason is "Other"; up to 1000 characters). Hint "R&D already has an earlier send of this requirement; the reason is shown with the new revision." | `frontend/src/components/crm/TechnicalOfferPickerDialog.tsx:86`, `frontend/src/components/crm/ChangeRequirementSheet.tsx:24`, `frontend/src/components/crm/ChangeRequirementSheet.tsx:56` |
| Response | Response Due Date (required), Remarks to R&D (optional) | `frontend/src/components/crm/TechnicalOfferPickerDialog.tsx:92` |
| Reference client documents (optional) | The record's documents in the Client folder, as checkboxes; the list is loaded only for a user with `documents:view` | `frontend/src/components/crm/TechnicalOfferPickerDialog.tsx:44`, `frontend/src/components/crm/TechnicalOfferPickerDialog.tsx:107` |

Popup messages: "Set the Response Due Date — the date R&D must reply by." and "Response Due Date is in the past — pick today or a later date." (`frontend/src/components/crm/TechnicalOfferPickerDialog.tsx:65`). The reason messages come from `changeReasonError`: "Pick why the requirement is being sent again — Customer changed requirement, Correction of BD's mistake or Other. R&D sees it with the new revision." and "You picked Other — write the reason in the note (at least 10 characters) so R&D understands why it was sent again." (`frontend/src/components/crm/ChangeRequirementSheet.tsx:31`).

The labels on screen for the reasons differ from the server labels: the screen shows "Customer changed requirement" and "Correction of BD's mistake"; the server (emails, notices, timeline) uses "Customer changed the requirement" and "BD corrected what was sent" (`frontend/src/components/crm/ChangeRequirementSheet.tsx:25`, `backend/app/modules/crm/services/requirement_movement.py:36`).

### 3.3 The R&D card (`RndIntakeCard`)

The card shows "R&D ID <number>" (a link to the requirement in R&D for a user who may open R&D requirements), "Revision <code>", a status pill, and, when more than one revision exists, one pill per revision "R<n> <label>". Status labels and colours (`frontend/src/types/rndIntake.ts:271`):

| Status | Label | Colour |
|---|---|---|
| `submitted` | Awaiting R&D review | `#2563EB` |
| `accepted` | Accepted by R&D | `#16A34A` |
| `returned` | Returned to BD | `#DC2626` |
| `responded` | Responded | `#0D9488` |
| `closed` | Closed by R&D | `#78716c` |
| `superseded` | Superseded | `#78716c` |

For an accepted requirement with remarks the card adds "R&D note: <remarks>" (`frontend/src/components/crm/RndIntakeCard.tsx:47`). For a returned requirement it shows "Returned by R&D: <reason or 'No reason was given.'>" and "Fix what R&D asked for (Edit the record or its documents), then send it again." (`frontend/src/components/crm/RndIntakeCard.tsx:41`). The card is hidden when the requirement was never sent (the API returns null) (`frontend/src/components/crm/RndIntakeCard.tsx:24`).

## 4. The Customer Requirement

The texts compared and sent are normalised: runs of whitespace become one space, and empty texts are dropped (`backend/app/modules/crm/services/requirement_movement.py:83`, `backend/app/modules/crm/services/requirement_change.py:31`). The snapshot sent to R&D has these fields in display order (`backend/app/modules/crm/services/requirement_movement.py:45`):

| Key | Label | Source on an inquiry | Source on a tender |
|---|---|---|---|
| `org_name` | Customer Organization | the organization name | the organization name |
| `product` | Product | the Product master name when the product is linked, else the typed text | the tender name |
| `product_category` | Category | not set by the inquiry context | the tender category |
| `quantity_display` | Quantity | not set by the inquiry context | "<currency> <tender value>" when a tender value exists |
| `product_spec` | Specification | the first product's Customer Requirement | not set |
| `project_details` | Project Details | the inquiry's project details | the tender authority |

Source: `backend/app/modules/crm/services/technical_offer.py:48`, `backend/app/modules/crm/services/technical_offer.py:68`, `backend/app/modules/crm/services/technical_offer.py:76`. The context also carries the additional products and the contact. The additional products' specifications are part of the compared texts (`requirements` list) but not of the snapshot fields (`backend/app/modules/crm/services/requirement_movement.py:67`, `backend/app/modules/crm/services/requirement_movement.py:68`). For a tender, the context key `requirement_desc` is filled with `reason_no_participate` and `inspection_req` with nothing; the key `requirement_desc` is not one of the snapshot fields (`backend/app/modules/crm/services/technical_offer.py:80`).

## 5. Sending the requirement to R&D

### 5.1 Routes

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `POST /crm/inquiries/{id}/technical-offer-request` | `crm:inquiries_tenders.send_tor:create`; inquiry inside the view scope | Send or re-send | `backend/app/modules/crm/routes/inquiries.py:552` |
| `POST /crm/tenders/{id}/technical-offer-request` | the same | Send or re-send a tender | `backend/app/modules/crm/routes/tenders.py:419` |
| `POST /crm/inquiries/{id}/change-requirement` | `send_tor:create` and `crm:inquiries_tenders:edit`; view and Edit scope | Change after a send (section 7) | `backend/app/modules/crm/routes/inquiries.py:568` |

The body is `TechnicalOfferRequestBody`: `document_ids` (list of document ids), `response_due_date`, `remarks`, `change_reason` (`customer_changed`, `bd_correction` or `other`) and `change_note` (`backend/app/modules/crm/schemas/document.py:33`).

### 5.2 Steps of an inquiry send

`_send_requirement_to_rnd` runs the following in this order (`backend/app/modules/crm/routes/inquiries.py:479`).

1. Product and Specification must be filled: "Fill Product and Specification on inquiry <number> (click Edit) before sending the Technical Requirement to R&D — otherwise R&D gets a document with no requirement details." (422) (`backend/app/modules/crm/routes/inquiries.py:483`).
2. The request is validated: Response Due Date given and not in the past, and a recipient exists (section 5.4) (`backend/app/modules/crm/routes/inquiries.py:489`).
3. The requirement snapshot is built (`backend/app/modules/crm/routes/inquiries.py:493`).
4. The "requirement changed" check runs (section 6.2) (`backend/app/modules/crm/routes/inquiries.py:494`).
5. On a re-send the reason is checked (section 6.1) (`backend/app/modules/crm/routes/inquiries.py:496`).
6. The chosen client documents, which must belong to this inquiry and not be deleted, are flagged `shared_via_tor` and get a share link with a signed token, to be put in the email (`backend/app/modules/crm/routes/inquiries.py:502`).
7. `technical_offer_sent_at` is set to now; the movement audit row is recorded; the R&D request and revision are created (`backend/app/modules/crm/routes/inquiries.py:519`, `backend/app/modules/crm/routes/inquiries.py:520`, `backend/app/modules/crm/routes/inquiries.py:524`).
8. `technical_offer_number` is set to the offer number (the revision code) (`backend/app/modules/crm/routes/inquiries.py:529`).
9. The email goes to R&D (section 5.5). If it fails, the transaction is rolled back and nothing is opened or sent: "Failed to email the requirement to R&D — nothing was sent or opened. <error> Check the R&D email setting (RND_EMAIL) and try again." (502) (`backend/app/modules/crm/routes/inquiries.py:537`, `backend/app/modules/crm/routes/inquiries.py:545`).
10. The transaction commits (`backend/app/modules/crm/routes/inquiries.py:549`).

The tender send runs steps 2, 3, 5, 6 to 10 and not steps 1 and 4 (`backend/app/modules/crm/routes/tenders.py:426`, `backend/app/modules/crm/routes/tenders.py:434`, `backend/app/modules/crm/routes/tenders.py:459`, `backend/app/modules/crm/routes/tenders.py:486`). See [tenders.md](tenders.md) section 9.1.

### 5.3 What a send writes

| Where | What | Source |
|---|---|---|
| `audit_logs`, `entity_type` `inquiry_tor` or `tender_tor`, action `technical_offer_sent` | JSON snapshot: `offer_number`, `snapshot` (the snapshot fields), `requirements` (list of normalised texts), `tor_document` (null since 2026-10-30), `reference_documents` (id, name, size); summary "<name> sent the requirement to R&D as <code>." | `backend/app/modules/crm/services/requirement_movement.py:59`, `backend/app/modules/crm/services/requirement_movement.py:65`, `backend/app/modules/crm/services/requirement_movement.py:354` |
| `crm_rnd_requests` | `source`, `record_id`, `movement_log_id`, `offer_number`, `due_date`, `crm_remarks`, `requested_by_id`, `status` `open`; any still-open request of the same record becomes `superseded` | `backend/app/modules/crm/services/requirement_movement.py:334`, `backend/app/modules/crm/services/requirement_movement.py:337` |
| `rnd_requirements` | Created at the first send with the R&D ID, status `submitted`, `current_revision` 0; later sends update `current_revision`, `last_received_at` and `status` | `backend/app/modules/rnd/services/requirements.py:150`, `backend/app/modules/rnd/services/requirements.py:175` |
| `rnd_requirement_revisions` | A new revision with status `submitted`, the movement log id, the changed field labels, who and when, and (from R1) the reason and note. An earlier revision that is still `submitted` or `accepted` becomes `superseded` | `backend/app/modules/rnd/services/requirements.py:161`, `backend/app/modules/rnd/services/requirements.py:167` |
| `audit_logs`, `entity_type` `rnd_req_<source>`, action `requirement_submitted` | "<name> sent <code> to R&D" with the changed fields and the reason | `backend/app/modules/rnd/services/requirements.py:179` |
| `crm_documents` | The selected client documents get `shared_via_tor = true` so that R&D users without CRM access can open them | `backend/app/modules/crm/routes/inquiries.py:510` |
| Email | Section 5.5 | `backend/app/utils/email.py:521` |
| Notifications | Section 12 | `backend/app/modules/crm/services/requirement_movement.py:357` |

### 5.4 Validation of the request

| Check | Message | Source |
|---|---|---|
| No due date | "Set the Response Due Date — the date R&D must reply by." (400) | `backend/app/modules/crm/services/requirement_movement.py:310` |
| Due date before today (India date) | "Response Due Date <dd Mon yyyy> is in the past — pick today or a later date." (400) | `backend/app/modules/crm/services/requirement_movement.py:312` |
| No recipient | "Nobody could receive this request: no active R&D head is set (Organization › Department, R&D department › Head) and there is no active admin to receive it instead. Ask an admin to set the R&D department head, then send again." (400) | `backend/app/modules/crm/services/requirement_movement.py:316` |

The recipients are the R&D head(s) from Organization > Department; with no head set, the active admins who can open R&D; never the whole R&D department (`backend/app/modules/crm/services/requirement_movement.py:299`, `backend/app/modules/rnd/services/requirement_access.py:121`). "R&D department" means a department whose name the R&D access module recognises (`backend/app/modules/rnd/services/requirement_access.py:49`).

### 5.5 The email

The send email goes to the address in the setting `RND_EMAIL` and is sent from the acting user's own mailbox when known, else from the fixed sender address. With either address missing the send fails with "Sender or R&D email is not configured." (`backend/app/utils/email.py:546`, `backend/app/utils/email.py:548`). Subject: "New requirement <code> for R&D — <record number>". The body names the R&D ID, the reference number, the organization, the project (product or tender name), who raised it, the due date and the remarks, lists the reference documents as links, has an "Open & Accept" button to the requirement page in R&D (the accept itself happens after sign-in on that page, never from the email) and asks R&D to quote the code in its reply (`backend/app/utils/email.py:551`, `backend/app/utils/email.py:576`, `backend/app/utils/email.py:580`). No attachment is sent since there is no Technical Offer document any more; the body then points to R&D > Requirements (`backend/app/modules/crm/routes/inquiries.py:498`, `backend/app/utils/email.py:565`). On a re-send the remarks of the email start with "Reason for this revision: <reason>." (`backend/app/modules/crm/routes/inquiries.py:533`).

## 6. Re-sending a requirement

### 6.1 A reason is required

Once any send exists for the record (a `crm_rnd_requests` row, even a taken-back one), every further send must say why (owner decision 2026-11-17, per the code comment). The check runs before any change is made (`backend/app/modules/crm/services/requirement_movement.py:203`).

| Condition | Message | Source |
|---|---|---|
| Reason missing or not one of the three values | "Say why this requirement goes to R&D again — pick "Customer changed the requirement", "BD corrected what was sent" or "Other" as the reason, so R&D knows what to expect." (422) | `backend/app/modules/crm/services/requirement_movement.py:213` |
| Reason `other` with a note shorter than 10 characters | "Write the reason for sending this to R&D again (at least 10 characters) — e.g. "Drawing revision received from the customer"." (422) | `backend/app/modules/crm/services/requirement_movement.py:217` |

On the first send nothing is asked and nothing is stored; the reason is stored on the new revision from R1 only (`backend/app/modules/crm/services/requirement_movement.py:209`, `backend/app/modules/rnd/services/requirements.py:171`). The reason labels used by the server are "Customer changed the requirement", "BD corrected what was sent" and "Other reason"; notices show "<label> — <note>" (`backend/app/modules/crm/services/requirement_movement.py:36`, `backend/app/modules/crm/services/requirement_movement.py:191`).

### 6.2 The requirement must have changed

A requirement goes to R&D again only when the Customer Requirement changed since the last send (owner decision 2026-10-31); nothing else re-opens it for R&D (`backend/app/modules/crm/services/requirement_movement.py:157`). This check is called for inquiries only.

| Case | Result | Source |
|---|---|---|
| The latest request is `closed` or `withdrawn` | The check is skipped, so BD may send the same requirement again | `backend/app/modules/crm/services/requirement_movement.py:165` |
| No earlier send log | Allowed | `backend/app/modules/crm/services/requirement_movement.py:170` |
| Earlier send found and the requirement texts are equal | 409 "R&D already has this Customer Requirement (sent as <code> on <dd Mon yyyy>). Send it again only after the customer's requirement changes: use Change requirement on the R&D tab to send the new text as a new revision with a reason. Other changes (dates, documents, remarks, status) don't need a new send to R&D." For a tender the middle sentence ends "click Edit, update the requirement, save, then send" | `backend/app/modules/crm/services/requirement_movement.py:180`, `backend/app/modules/crm/services/requirement_movement.py:185` |

Sends made before 2026-10-31 stored only the first product's text; for those the comparison uses only the first product (`backend/app/modules/crm/services/requirement_movement.py:173`). The comparison is against the last non-corrected `technical_offer_sent` row; a same-revision correction keeps the latest snapshot as the live row (section 7.3) (`backend/app/modules/crm/services/requirement_movement.py:167`).

## 7. Change requirement

Once a requirement was sent and not taken back, the Customer Requirement text of the inquiry is locked in the normal Edit and changes only through "Change requirement" (owner decision 2026-11-17) (`backend/app/modules/crm/services/requirement_change.py:1`).

### 7.1 The lock

`live_send` returns the latest request of the inquiry whose status is not `withdrawn`; if one exists, an Edit that changes the first product's specification or any additional product's specification is refused (`backend/app/modules/crm/services/requirement_change.py:41`, `backend/app/modules/crm/services/requirement_change.py:48`). Message (409): "Customer Requirement was sent to R&D as <reference> — change it with "Change requirement" on the R&D tab, so R&D gets the change as a new revision with a reason." (`backend/app/modules/crm/services/requirement_change.py:64`). The lock applies to an inquiry only; a tender has no Customer Requirement text. The screen is stricter than the server: `requirementLockedBySend` locks the field when any send has a request that is not `withdrawn`, while the server looks only at the latest request. Example: R0 sent, R1 re-sent (R0 becomes `superseded`), R1 taken back (`withdrawn`): the server allows the edit, the screen still locks the field (`frontend/src/components/crm/RequirementMovementTab.tsx:43`, `backend/app/modules/crm/services/requirement_change.py:41`). `requirementLockedBySend` and the other helper functions of that file are live (used by both detail pages); only the default component `RequirementMovementTab` is not rendered. Rows that existed when the form opened keep their requirement text locked; a row added in the same edit can still be typed (`frontend/src/components/crm/InquiryForm.tsx:156`, `frontend/src/components/crm/InquiryForm.tsx:163`).

### 7.2 `POST /crm/inquiries/{id}/change-requirement`

Body `ChangeRequirementBody`: `mode` (`revision` or `correction`), `product_spec`, `item_specs` (one entry per additional product, `null` keeps that product's text, `""` clears it), `change_reason`, `change_note`, `response_due_date`, `remarks`, `document_ids` (`backend/app/modules/crm/schemas/document.py:45`). Permissions: `crm:inquiries_tenders.send_tor:create` and `crm:inquiries_tenders:edit`, the inquiry inside the view scope and the Edit scope (`backend/app/modules/crm/routes/inquiries.py:573`, `backend/app/modules/crm/routes/inquiries.py:574`, `backend/app/modules/crm/routes/inquiries.py:585`, `backend/app/modules/crm/routes/inquiries.py:586`).

| Step | Rule and message | Source |
|---|---|---|
| Earlier send exists | Else 409 "Inquiry <number> has not been sent to R&D yet — use Edit to change the Customer Requirement, then Send Technical Requirement to R&D." | `backend/app/modules/crm/routes/inquiries.py:587` |
| Something changed | Else 400 "Nothing changed — edit the Customer Requirement text (the first product or an additional product) before you submit the change." | `backend/app/modules/crm/routes/inquiries.py:591` |
| Main text not empty | Else 422 "The Customer Requirement can't be empty — write the specification R&D should work from (inquiry <number>)." | `backend/app/modules/crm/services/requirement_change.py:75` |
| Item count matches | Else 400 "This inquiry has <n> additional product(s) but <m> specification text(s) were sent — reload the inquiry and open Change requirement again." | `backend/app/modules/crm/services/requirement_change.py:83` |
| Revision mode: reason and request pre-checked | Reason (section 6.1) and due date and recipient (section 5.4) are checked before the text is touched | `backend/app/modules/crm/routes/inquiries.py:598` |
| Apply | The new texts are written and logged as an `inquiry_spec` revision "<name> updated requirement spec: <fields>." | `backend/app/modules/crm/services/requirement_change.py:90` |
| Revision mode | The normal send runs (section 5.2), which opens R1, R2 ... | `backend/app/modules/crm/routes/inquiries.py:606` |
| Correction mode | `correct_in_place` (section 7.3) then commit | `backend/app/modules/crm/routes/inquiries.py:609` |
| Any HTTP error | The transaction is rolled back, so the new text is saved only together with the send or the correction | `backend/app/modules/crm/routes/inquiries.py:611` |

### 7.3 Correction in the same revision

`correct_in_place` fixes a typo in the current revision. It runs after `apply_texts` and refuses (409) unless the latest revision is `submitted` (not accepted, answered or closed) (`backend/app/modules/crm/services/requirement_change.py:111`, `backend/app/modules/crm/services/requirement_change.py:122`).

| Case | Message | Source |
|---|---|---|
| Never sent | "Inquiry <number> has not been sent to R&D yet — use Edit to change the Customer Requirement, then Send Technical Requirement to R&D." | `backend/app/modules/crm/services/requirement_change.py:119` |
| Revision accepted | "R&D already accepted <code> — send the change as a new revision." | `backend/app/modules/crm/services/requirement_change.py:124` |
| Other state | "<code> is <state label>, so it can't be corrected in place — send the change as a new revision." | `backend/app/modules/crm/services/requirement_change.py:126` |

What it does: a new movement snapshot replaces the old one as the send (same time and sender); the old audit row is kept with the action `technical_offer_sent_corrected` and no longer listed as a send; the revision and its request point at the new log; the revision's changed fields are recomputed against the previous revision; `corrected_at` and `corrected_by_id` are stamped; `technical_offer_sent_at` is set to now so that the "edited after send" signals do not fire for the typo fix; audit rows `requirement_corrected` are written on the CRM record and on the R&D requirement; and each R&D head other than the actor gets a bell "<code> corrected by BD" (`backend/app/modules/crm/services/requirement_change.py:134`, `backend/app/modules/crm/services/requirement_change.py:139`, `backend/app/modules/crm/services/requirement_change.py:149`, `backend/app/modules/crm/services/requirement_change.py:157`, `backend/app/modules/crm/services/requirement_change.py:160`, `backend/app/modules/crm/services/requirement_change.py:162`, `backend/app/modules/crm/services/requirement_change.py:167`, `backend/app/modules/crm/services/requirement_change.py:176`). The due date is unchanged and no new revision is made.

### 7.4 The sheet (`ChangeRequirementSheet`)

Title "Change requirement"; subtitle "<number> · already sent to R&D — the change is recorded and R&D is told" (`frontend/src/components/crm/ChangeRequirementSheet.tsx:187`).

| Section | Content | Source |
|---|---|---|
| Type of change | Two options: "New revision for R&D" and "Fix a typo (same revision)". The second is enabled only when the latest R&D revision is `submitted`; otherwise it carries the hint "R&D already accepted or answered the latest revision, so it cannot be corrected in place. Send a new revision instead." | `frontend/src/components/crm/ChangeRequirementSheet.tsx:115`, `frontend/src/components/crm/ChangeRequirementSheet.tsx:198` |
| Customer Requirement | For the main product and each additional product: the text now at R&D (read-only) and an editable "New Customer Requirement"; a changed box turns amber and shows "Changed — <n> line(s) added, <m> removed" with a line diff | `frontend/src/components/crm/ChangeRequirementSheet.tsx:173`, `frontend/src/components/crm/ChangeRequirementSheet.tsx:63`, `frontend/src/components/crm/ChangeRequirementSheet.tsx:89` |
| Why (revision only) | The reason fields of section 3.2 | `frontend/src/components/crm/ChangeRequirementSheet.tsx:219` |
| Response (revision only) | R&D due date (required), Remarks to R&D | `frontend/src/components/crm/ChangeRequirementSheet.tsx:222` |
| Reference client documents (revision only) | Optional pick list | `frontend/src/components/crm/ChangeRequirementSheet.tsx:232` |

Buttons: "Send new revision to R&D" or "Save correction", and "Cancel". Messages: "Nothing has changed yet — edit the Customer Requirement of at least one product, or close this window.", "The main product's Customer Requirement cannot be empty — R&D needs it to work on.", "Set the R&D due date — the date R&D must reply to this new revision by.", "The R&D due date is in the past — pick today or a later date." (`frontend/src/components/crm/ChangeRequirementSheet.tsx:147`). An emptied additional requirement is sent as "" to clear it (`frontend/src/components/crm/ChangeRequirementSheet.tsx:161`).

## 8. The requirement movement history

`GET /crm/inquiries/{id}/requirement-movements` and the tender twin return the sends of the record oldest first, each with the changes since the previous send. They need View on Inquiries & Tenders and the record in scope (`backend/app/modules/crm/routes/inquiries.py:618`, `backend/app/modules/crm/routes/tenders.py:495`).

Each entry carries: `id`, `sequence` (1 for the first), `offer_number`, `sent_by`, `sent_at`, `snapshot` (the snapshot fields with labels), `changes` (fields that differ from the previous send, `[]` for the first), `tor_document`, `reference_documents`, `legacy`, and `rnd_request` (the serialised R&D request of that send) (`backend/app/modules/crm/services/requirement_movement.py:231`, `backend/app/modules/crm/services/requirement_movement.py:274`).

| Rule | Detail | Source |
|---|---|---|
| Source | Audit rows with `entity_type` `<module>_tor` and action `technical_offer_sent`, oldest first | `backend/app/modules/crm/services/requirement_movement.py:233` |
| Corrected sends | Rows with the action `technical_offer_sent_corrected` are not listed | `backend/app/modules/crm/services/requirement_movement.py:33` |
| Changes | Differences in the snapshot fields only, in display order; the additional products and the requirement texts of other products are not diffed here | `backend/app/modules/crm/services/requirement_movement.py:223` |
| Legacy | A record with `technical_offer_sent_at` and no audit rows yields one entry with `legacy: true`, id 0 and no snapshot, with the sender taken from an old TOR document if one exists | `backend/app/modules/crm/services/requirement_movement.py:244` |
| `rnd_request` | Joined by `movement_log_id` | `backend/app/modules/crm/services/requirement_movement.py:261` |

The R&D request carries: `id`, `status`, `offer_number`, `assigned_to` (older requests only), `due_date`, `crm_remarks`, `requested_by`, `requested_at`, `response_remarks`, `delay_reason`, `responded_by`, `responded_at`, `is_late`, `waiting_on` (`"bd"` while R&D waits for an answer), `response_documents`, the R&D intake fields (`rd_number`, `revision_no`, `revision_code`, `review_status`, `review_remarks`, `return_reason`, `reviewed_by`, `reviewed_at`, `change_reason`, `change_note`, `corrected_at`) and `queries` (`backend/app/modules/crm/services/requirement_movement.py:446`).

The Info tab of each detail page shows the R&D card, not the movement list. The full list component `RequirementMovementTab` exists but is not rendered by any page (section 16) (`frontend/src/components/crm/RequirementMovementTab.tsx:91`).

## 9. Statuses

### 9.1 R&D request (`crm_rnd_requests.status`)

The column comment lists `open`, `responded`, `closed`, `superseded` and `withdrawn` (`backend/app/modules/crm/models/rnd_request.py:36`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `open` | A send or re-send | `backend/app/modules/crm/services/requirement_movement.py:337` |
| `open` | `superseded` | BD re-sends while the request is still open | `backend/app/modules/crm/services/requirement_movement.py:334` |
| `open` | `responded` | R&D submits its response | `backend/app/modules/crm/services/requirement_movement.py:680` |
| `open` | `closed` | R&D closes it without a response (reason of at least 10 characters) | `backend/app/modules/crm/services/requirement_movement.py:748` |
| `open` | `withdrawn` | BD moves the record back before R&D has started | `backend/app/modules/crm/services/requirement_movement.py:134` |

The code also tests for the request status `returned` in the respond and close checks and shows a "Returned by R&D" block, but no code sets that status (section 16) (`backend/app/modules/crm/services/requirement_movement.py:623`, `backend/app/modules/crm/services/requirement_movement.py:719`).

The label of a request on screen (`rndRequestBadge`): "Superseded by re-send", "Closed by R&D", "Taken back by BD", "Responded late" (amber) or "Responded on time" (green), "Waiting for BD" (purple, R&D's clock paused), "Overdue" (red) or "Awaiting R&D" (blue) (`frontend/src/components/crm/RndRequestBlock.tsx:19`).

### 9.2 R&D requirement and revision (read by CRM)

| Value | Label on the R&D side | Set by | Source |
|---|---|---|---|
| `submitted` | "Submitted — waiting for R&D review" | A send | `backend/app/modules/rnd/services/requirements.py:46`, `backend/app/modules/rnd/services/requirements.py:167` |
| `accepted` | "Accepted" | R&D accepts (R&D head or a role with R&D › Requirements › Review › Approve) | `backend/app/modules/rnd/services/requirements.py:341` |
| `returned` | "Returned to BD" | No code in the source | `backend/app/modules/rnd/services/requirements.py:48` |
| `responded` | "Responded" | R&D responds to CRM | `backend/app/modules/rnd/services/requirements.py:278` |
| `closed` | "Closed by R&D — no response needed" | R&D closes the request | `backend/app/modules/rnd/services/requirements.py:246` |
| `superseded` (revision only) | "Superseded by a newer revision" | A later send while the earlier one is `submitted` or `accepted` | `backend/app/modules/rnd/services/requirements.py:161` |
| `withdrawn` | "Taken back by BD" | BD moves the record back before R&D started | `backend/app/modules/rnd/services/requirements.py:263` |

The requirement shows the status of its latest revision. Before work (tasks, offers) may start the latest revision must be accepted (`WORK_OPEN` is `accepted` and `responded`), and R&D can respond to CRM only on an accepted revision (`backend/app/modules/rnd/services/requirements.py:58`, `backend/app/modules/rnd/services/requirements.py:61`, `backend/app/modules/rnd/services/requirements.py:212`). Message: "Accept the requirement first (<code> is <label>) before you <action>. <hint>" with the hint "R&D must review it first (Accept it from the requirement page)." for `submitted` (`backend/app/modules/rnd/services/requirements.py:190`).

```mermaid
stateDiagram-v2
    [*] --> submitted: BD sends (R0 or a new revision)
    submitted --> accepted: R&D head accepts
    submitted --> superseded: BD sends again
    accepted --> superseded: BD sends again
    accepted --> responded: R&D responds to CRM
    submitted --> closed: R&D closes without a response
    accepted --> closed: R&D closes without a response
    submitted --> withdrawn: BD moves record back, R&D not started
    accepted --> withdrawn: BD moves record back, R&D not started
    responded --> [*]
    closed --> [*]
```

## 10. R&D side, as far as CRM triggers it

The R&D routes sit under `/api/v1/rnd/requirements` and need R&D › Requirements › View or a task on the requirement; what each person may open is decided per record (`backend/app/modules/rnd/routes/requirements.py:43`, `backend/app/modules/rnd/routes/requirements.py:56`; the router is mounted in `backend/app/main.py:849`). Only the calls that the CRM hand-off causes are listed. The rest of the R&D module is not part of this document.

| R&D call site | Triggered by | What happens | Source |
|---|---|---|---|
| `requirements.on_bd_submit` | BD's send | Creates the R&D ID and revision, supersedes older unanswered revisions | `backend/app/modules/rnd/services/requirements.py:134` |
| `GET /rnd/requirements` | R&D user | Lists every requirement the user may see; the list reads the CRM records that have `technical_offer_sent_at` | `backend/app/modules/rnd/routes/requirements.py:112`, `backend/app/modules/rnd/routes/requirements.py:142` |
| `GET /rnd/requirements/{source}/{id}` | R&D user | The requirement page | `backend/app/modules/rnd/routes/requirements.py:265` |
| `POST /rnd/requirements/{source}/{id}/accept` | R&D head, or a role with R&D › Requirements › Review › Approve; an admin only if named as R&D head | `intake.accept`: the latest submitted revision becomes `accepted`; BD (the sender and the record's creator) gets a bell; the role event `crm.rnd_accepted` goes to subscribed roles | `backend/app/modules/rnd/routes/requirements.py:352`, `backend/app/modules/rnd/services/requirements.py:330`, `backend/app/modules/rnd/services/requirements.py:316`, `backend/app/modules/rnd/services/requirement_access.py:108` |
| `POST /rnd/requirements/requests/{id}/respond` | R&D user with respond access and `rnd:requirements.crm_request:submit` (R&D side) | Either a question to BD (`ask_details=true`) or the final response with remarks and files | `backend/app/modules/rnd/routes/requirements.py:367`, `backend/app/modules/rnd/routes/requirements.py:398`, `backend/app/modules/rnd/routes/requirements.py:400` |
| `POST /rnd/requirements/requests/{id}/close` | The same right; while the revision is still `submitted` only a reviewer | Closes without a response, with a reason | `backend/app/modules/rnd/routes/requirements.py:451`, `backend/app/modules/rnd/services/requirements.py:223` |
| `on_withdrawn` | BD's move back | The revision and requirement become `withdrawn` | `backend/app/modules/rnd/services/requirements.py:258` |
| `send_review_reminders` | Daily job at 09:40 | The R&D heads get a Teams and bell reminder for a revision still `submitted` after 2 working days, repeated every 3 days | `backend/app/main.py:941`, `backend/app/modules/rnd/tasks/review_reminders.py:34`, `backend/app/modules/rnd/services/requirements.py:62` |

The comment in the R&D routes records the owner decision of 2026-10-30 that "Return to BD" was removed: R&D only accepts a requirement (`backend/app/modules/rnd/routes/requirements.py:364`).

The accept check refuses an already handled revision with 409 messages such as "<code> is already accepted.", "<code> was returned to BD — wait for BD to fix it and send it again.", "<code> is already answered — nothing left to accept." and "R&D closed <code> without a response — nothing left to accept. Ask BD to send it again if R&D work is needed now." (`backend/app/modules/rnd/services/requirements.py:334`).

BD reads the R&D state through `GET /crm/inquiries/{id}/rnd-requirement` and the tender twin (View on the tab, record in scope). The response is the requirement header plus `review_remarks`, `return_reason` (only when returned), `reviewed_by`, `reviewed_at`, `can_resend` (always true) and every revision (`backend/app/modules/crm/routes/workflow.py:269`, `backend/app/modules/crm/routes/workflow.py:288`, `backend/app/modules/crm/routes/workflow.py:294`).

### 10.1 One-click file sharing between BD and R&D

Since 2026-12-01 a file can be handed to the other side at any time after the record was sent, before or after R&D responds, without a new send. Both directions use the table `crm_documents`: `shared_via_tor` (BD to R&D) and `shared_with_bd_at` with `shared_with_bd_by_id` (R&D to BD) (`backend/app/modules/crm/models/document.py:38`, `backend/app/modules/crm/models/document.py:41`, `backend/app/modules/crm/models/document.py:42`). Both flags are returned by the document list (`backend/app/modules/crm/schemas/document.py:29`, `backend/app/modules/crm/schemas/document.py:30`).

| Direction | Route and button | Rules and messages | What it writes and who is told | Source |
|---|---|---|---|---|
| BD to R&D | `POST /crm/documents/{document_id}/share-with-rnd`, button "Share with R&D" in the Client and Internal folders | Only inquiry and tender files: "Only inquiry and tender files can be shared with R&D — organization files aren't part of a requirement." (422). A file of an R&D sub-module: "<file> is already an R&D file — R&D has it." (409). Needs the Documents Create action (inherits the tab Edit tick) and the record inside the user's scope. The record must have been sent: "This <inquiry or tender> hasn't been sent to R&D yet. Send it to R&D first (Send to R&D on the record); after that any file can be shared with one click." (409). Already shared: "<file> is already shared with R&D — refresh the page." (409) | Sets `shared_via_tor`; audit row `document_shared_with_rnd`; every R&D head except the actor gets the bell "BD shared a file on <record>" (type `crm_file_shared_with_rnd`). The file appears in R&D > Requirement > Documents under "From the business team" | `backend/app/modules/crm/routes/documents.py:357`, `backend/app/modules/crm/routes/documents.py:374`, `backend/app/modules/crm/routes/documents.py:376`, `backend/app/modules/crm/routes/documents.py:377`, `backend/app/modules/crm/routes/documents.py:381`, `backend/app/modules/crm/routes/documents.py:385` |
| R&D to BD | `POST /rnd/requirement-work/documents/{document_id}/share-with-bd`, button "Share with BD" | Only R&D-side files (task, requirement, technical offer and R&D response files): "<file> came from the BD team, so it is already in CRM — nothing to share." (409). Anyone who may open the file on the requirement may share it. A file already visible in CRM (shared, or filed as R&D's response to CRM): "<file> is already shared with the BD team — refresh the page." (409) | Sets `shared_with_bd_at` and `shared_with_bd_by_id`; audit row `document_shared_with_bd`; the BD owner of the inquiry or tender and its creator, except the actor, get the bell "R&D shared a file on <record>" (type `rnd_file_shared_with_bd`). The file is listed under Documents > Internal Documents in CRM for everyone who can see the record | `backend/app/modules/rnd/routes/requirement_work.py:506`, `backend/app/modules/rnd/routes/requirement_work.py:514`, `backend/app/modules/rnd/routes/requirement_work.py:515`, `backend/app/modules/rnd/routes/requirement_work.py:517`, `backend/app/modules/rnd/routes/requirement_work.py:520`, `backend/app/modules/rnd/routes/requirement_work.py:527` |
| R&D takes the share back | `DELETE /rnd/requirement-work/documents/{document_id}/share-with-bd` | Only the person who shared it or the R&D head: "Only the person who shared this file, or the R&D head, can stop sharing it with the BD team." (403). A file sent as R&D's response to CRM cannot be un-shared and stays with BD (409) | Clears both fields; audit row `document_unshared_with_bd` | `backend/app/modules/rnd/routes/requirement_work.py:532`, `backend/app/modules/rnd/routes/requirement_work.py:540`, `backend/app/modules/rnd/routes/requirement_work.py:543` |

On the CRM pages the Internal folder lists a file when its folder type is `internal`, its category is `rnd_response` or `shared_with_bd_at` is set (`frontend/src/components/crm/InquiryDetailPanel.tsx:1492`, `frontend/src/components/crm/TenderDetailPanel.tsx:509`). The R&D file list marks each row with `shared_with_bd` and `can_unshare_bd` (`backend/app/modules/rnd/routes/requirement_work.py:599`, `backend/app/modules/rnd/routes/requirement_work.py:600`). No CRM route clears `shared_via_tor`, so a "Share with R&D" cannot be taken back from CRM. The document rules of CRM are in [document-library.md](document-library.md).

### 10.2 R&D tasks, as far as this hand-off touches them

The R&D task screens belong to the R&D module. The rules below changed on 2026-12-01 and 2026-12-05 and are listed here because tasks start from an accepted requirement.

| Rule | Detail | Source |
|---|---|---|
| Who completes a task | The assignee, the person who gave the task, or the R&D head; the same checks apply to all (open sub-tasks, pending approvals, checklist, remarks, delay reason). Someone other than the assignee who is on the R&D side also needs R&D > Requirements > Tasks > Edit. The giver is the task's creator (a sub-task's creator is the main task's assignee). Others: "Only the person who gave this task (or the R&D head) can complete it." (403) | `backend/app/modules/rnd/routes/requirement_work.py:986`, `backend/app/modules/rnd/routes/requirement_work.py:993`, `backend/app/modules/rnd/routes/requirement_work.py:940` |
| Completion notice | The creator (and, for a main task, the R&D heads) are told, and the assignee too when someone else completed the task; the actor is left out | `backend/app/modules/rnd/routes/requirement_work.py:1021` |
| Manager notice on assignment | When a task or sub-task is given, the assignee's Reports-to manager (Organization > Department) gets the bell "<assignee> (reports to you) got a task on <reference>" (type `rnd_task_assigned_manager`), unless the manager is the assignee, the giver or already told as a department head. Role subscribers skip the manager. Project tasks behave the same | `backend/app/modules/rnd/routes/requirement_work.py:924`, `backend/app/modules/rnd/routes/project_tasks.py:691`, `backend/app/core/events/direct_rnd_crm_projects.py:83` |
| Delete a task file | `DELETE /rnd/requirement-work/task-documents/{document_id}`. Allowed for whoever uploaded it, the giver of the task (or of its main task, and the main task's assignee), the R&D head, and only while the user may open the file. Only this task's link to the file is removed; the stored file stays, because task files can be shared to other tasks as the same item. Refusal: "You can delete only the task files you uploaded — '<file>' was added by <name>. Ask them, the person who gave the task or the R&D head to delete it." (403) | `backend/app/modules/rnd/routes/requirement_work.py:693`, `backend/app/modules/rnd/routes/requirement_work.py:716` |
| Replace a task file | `POST /rnd/requirement-work/task-documents/{document_id}/replace`. Same rule. The row and its id stay, the file it points at changes, and the uploader becomes the person who replaced it. With no file: "Choose the new file to put in place of the old one." (422). Audit rows `task_document_deleted` and `task_document_replaced` | `backend/app/modules/rnd/routes/requirement_work.py:730` |
| The same on R&D Documents | `DELETE /rnd/documents/{id}` and `POST /rnd/documents/{id}/replace` share one rule: the Delete action of R&D > Documents plus uploader, project lead or admin; for a project task's file the uploader, the task giver, the project manager or admin | `backend/app/modules/rnd/routes/documents.py:299`, `backend/app/modules/rnd/routes/documents.py:365`, `backend/app/modules/rnd/routes/documents.py:379` |
| Why the project picker is empty | `GET /rnd/tasks/pm-project-options/empty-reason` returns `no_projects` (All Projects has no running project and no past machine) or `no_rights` (some exist, none the user may give R&D tasks on); only counts are used and no project is revealed. The Create Task form calls it when the project list is empty | `backend/app/modules/rnd/routes/tasks.py:181`, `frontend/src/components/rnd/TaskCreateSheet.tsx:100` |
| Uploader id on task files | Task file rows carry `uploaded_by_id` | `backend/app/modules/rnd/routes/requirement_work.py:205`, `backend/app/modules/rnd/routes/project_tasks.py:457` |

## 11. Questions from R&D and BD's replies

### 11.1 R&D asks (`ask_details`)

R&D can ask BD for more details without closing the request (owner decision 2026-10-30). The request stays `open`; R&D's clock is paused while a question is unanswered (`waiting_on = "bd"`) (`backend/app/modules/crm/services/requirement_movement.py:505`).

| Check | Message | Source |
|---|---|---|
| Request not open | "This request is no longer open — only an open request can get a question. Answer the latest request instead." (409) | `backend/app/modules/crm/services/requirement_movement.py:511` |
| Revision not accepted | The accept-first message of section 9.2 (409) | `backend/app/modules/crm/services/requirement_movement.py:513` |
| Request assigned to another engineer | "Only the engineer this request is assigned to can ask BD about it." (403; admins pass) | `backend/app/modules/crm/services/requirement_movement.py:515` |
| Question shorter than 10 characters | "Write which details R&D needs from BD (at least 10 characters) — e.g. "Axle load and gauge are missing"." (400) | `backend/app/modules/crm/services/requirement_movement.py:518` |
| An earlier question is unanswered | "BD has not answered R&D's earlier question yet (asked <date>: "<question>"). Wait for BD's reply on the R&D tab — or, if BD already told you by phone, email or in a meeting, give the final response and record what BD said." (409) | `backend/app/modules/crm/services/requirement_movement.py:521` |
| Files attached to a question | "A question to BD carries no documents — remove the files, or attach them to the final response." (400) | `backend/app/modules/rnd/routes/requirements.py:404` |

A question row stores the text, who asked, when, and the due date at that moment (`due_date_before`). The record gets an audit row `rnd_asked_details`. The requester of the send gets a bell "R&D needs more details on <code>" (`backend/app/modules/crm/services/requirement_movement.py:526`, `backend/app/modules/crm/services/requirement_movement.py:530`, `backend/app/modules/crm/services/requirement_movement.py:538`). One question is open at a time (`backend/app/modules/crm/services/requirement_movement.py:492`).

### 11.2 BD replies (`POST /crm/rnd-requests/{request_id}/queries/{query_id}/answer`)

A multipart form with `answer`, `channel`, `due_date` and up to ten `files`. Needs `crm:inquiries_tenders.send_tor:create`, and the inquiry or tender inside the view scope; the request row is locked while it is answered (`backend/app/modules/crm/routes/rnd_requests.py:41`, `backend/app/modules/crm/routes/rnd_requests.py:50`, `backend/app/modules/crm/routes/rnd_requests.py:56`, `backend/app/modules/crm/routes/rnd_requests.py:62`).

| Check | Message | Source |
|---|---|---|
| Request not found | "This R&D request no longer exists — refresh the page." (404) | `backend/app/modules/crm/routes/rnd_requests.py:58` |
| Record deleted | "The CRM <inquiry or tender> behind this request was deleted, so R&D's question can't be answered." (404) | `backend/app/modules/crm/routes/rnd_requests.py:61` |
| Question not on this request | "This question isn't on this request (or was removed) — refresh the R&D tab." (404) | `backend/app/modules/crm/routes/rnd_requests.py:65` |
| More than 10 files | "<n> files attached — a reply to R&D takes at most 10. Zip the extra files together, or send the rest by email." (400) | `backend/app/modules/crm/routes/rnd_requests.py:68` |
| Bad new due date | "Set R&D's new due date — the date R&D must reply by now that BD has answered (today or later).", "'<text>' is not a valid date — use the date picker (YYYY-MM-DD).", "R&D's new due date <date> is in the past — pick today or a later date." (400) | `backend/app/modules/crm/services/requirement_movement.py:546` |
| SharePoint not configured while files are attached | "SharePoint isn't configured on the server, so documents can't be stored. Ask IT to set SHAREPOINT_SITE_ID, or reply without files." (503) | `backend/app/modules/crm/routes/rnd_requests.py:73` |
| Request not open | "<code or 'This request'> is <status>, so R&D's question can't be answered on it any more. Open the latest request on the R&D tab instead." (409) | `backend/app/modules/crm/services/requirement_movement.py:569` |
| Already answered | "This question was already answered (<date><, by R&D, who recorded what BD told them>) — nothing more to send. Refresh the R&D tab." (409) | `backend/app/modules/crm/services/requirement_movement.py:574` |
| Answer shorter than 10 characters | "Write your answer to R&D (at least 10 characters) — e.g. "Axle load is 22.5 t, gauge 1676 mm"." (400) | `backend/app/modules/crm/services/requirement_movement.py:578` |
| Channel missing | "Say how you are answering — pick Portal, Phone, Email or Meeting as the channel." (400) | `backend/app/modules/crm/services/requirement_movement.py:580` |

The channels are `portal`, `phone`, `email`, `meeting` (`backend/app/modules/crm/services/requirement_movement.py:41`). A successful reply stores the answer, channel, `answered_side = "bd"`, who and when and the new due date (`due_date_after`), replaces the request's due date, writes an audit row on the CRM record (`rnd_query_answered`) and one on the R&D requirement, and tells the person who asked, the assigned engineer (or the R&D heads when none) except the actor, with the notification type `rnd_query_answered` (`backend/app/modules/crm/services/requirement_movement.py:582`, `backend/app/modules/crm/services/requirement_movement.py:585`, `backend/app/modules/crm/services/requirement_movement.py:588`, `backend/app/modules/crm/services/requirement_movement.py:599`). Attached files are stored in SharePoint under `crm/<source>/<record number>/rnd-query` as `crm_documents` with `related_sub_module = "rnd_query"`, category "BD reply to R&D's question", prefixed `q<question id>_` in the file name and flagged `shared_via_tor` (`backend/app/modules/crm/routes/rnd_requests.py:75`, `backend/app/modules/crm/routes/rnd_requests.py:83`, `backend/app/modules/crm/routes/rnd_requests.py:85`).

The sheet `RndReplySheet` collects the channel (Portal, Phone, Email, Meeting), the answer, optional attachments and "New due date for R&D"; its messages are "Write the details R&D asked for (at least 10 characters).", "Write a short summary of what you gave R&D by <channel> (at least 10 characters) so the record shows it.", "Set R&D's new due date — the date R&D must reply by now that you have answered." and "R&D's due date is in the past — pick today or a later date." (`frontend/src/components/crm/RndReplySheet.tsx:20`, `frontend/src/components/crm/RndReplySheet.tsx:45`, `frontend/src/components/crm/RndReplySheet.tsx:51`).

### 11.3 R&D records what BD told it

If BD answered outside the portal, R&D's final response must record how BD told R&D (`bd_told_channel`, `bd_told_note` of at least 10 characters). That closes the open question with `answered_side = "rnd"` and does not move the due date (`backend/app/modules/crm/services/requirement_movement.py:654`, `backend/app/modules/crm/services/requirement_movement.py:676`). Message: "BD has not answered R&D's question yet (asked <date>: "<question>"). Either wait for BD's reply on the R&D tab, or — if BD told you the answer by phone, email or in a meeting — choose how BD told you and write what BD said (at least 10 characters), then submit the response." (400) (`backend/app/modules/crm/services/requirement_movement.py:659`).

### 11.4 The final response and lateness

`mark_responded` (`POST /rnd/requirements/requests/{id}/respond` without `ask_details`) (`backend/app/modules/crm/services/requirement_movement.py:612`):

| Check | Message | Source |
|---|---|---|
| Status `returned` | "<code> was returned to BD — it can't be answered until BD fixes it and sends it again." (409) | `backend/app/modules/crm/services/requirement_movement.py:623` |
| Status `superseded` | "CRM re-sent this requirement after <code> — answer the latest request instead, since the requirement may have changed." (409) | `backend/app/modules/crm/services/requirement_movement.py:628` |
| Status `responded` | "This request has already been answered. Ask CRM to re-send it if a revised answer is needed." (409) | `backend/app/modules/crm/services/requirement_movement.py:634` |
| Status `closed` | "R&D closed this request without a response — ask BD to re-send it if R&D work is needed now." (409) | `backend/app/modules/crm/services/requirement_movement.py:636` |
| Revision not accepted | The accept-first message | `backend/app/modules/crm/services/requirement_movement.py:643` |
| Assigned to another engineer | "Only <name> can answer this request — CRM assigned it to them." (403; admins pass) | `backend/app/modules/crm/services/requirement_movement.py:646` |
| Nothing to answer with | "Add response remarks or attach at least one response document." (400) | `backend/app/modules/crm/services/requirement_movement.py:652` |
| Late without a reason | "This response is late — it was due on <date>. Enter the reason for the delay before submitting." (400) | `backend/app/modules/crm/services/requirement_movement.py:671` |
| SharePoint not configured while files are attached | "SharePoint isn't configured on the server, so response documents can't be stored. Ask IT to set SHAREPOINT_SITE_ID, or respond with remarks only." (503) | `backend/app/modules/rnd/routes/requirements.py:415` |

Lateness: with no pending question the response is late when today (India date) is after the due date. With a pending question R&D is late only if the request was already past due when it asked (`due_date_before` earlier than the day of asking); the time waiting for BD never counts against R&D (`backend/app/modules/crm/services/requirement_movement.py:662`, `backend/app/modules/crm/services/requirement_movement.py:668`). `is_late` for display is false while waiting for BD, for a closed request, and when R&D responded after the due date only because it had waited on BD and gave no reason (`backend/app/modules/crm/services/requirement_movement.py:378`, `backend/app/modules/crm/services/requirement_movement.py:425`). Response files are stored in SharePoint under `crm/<source>/<record number>/rnd-response` as `crm_documents` with `related_sub_module = "rnd_request"`, category `rnd_response`, and flagged `shared_via_tor` (`backend/app/modules/rnd/routes/requirements.py:417`, `backend/app/modules/rnd/routes/requirements.py:423`).

On a successful response BD's requester gets a bell "R&D responded to <code>" ("responded late — delay reason given." or "responded on time."); the role event `crm.tor_responded` goes to subscribed roles who can open the record (`backend/app/modules/crm/services/requirement_movement.py:686`, `backend/app/modules/crm/services/requirement_movement.py:699`).

### 11.5 R&D closes without a response

`mark_closed` (`POST /rnd/requirements/requests/{id}/close`): statuses `returned`, `superseded`, `responded` and `closed` are refused with a message naming the state (409), any other non-open status too; an assigned engineer other than the user is refused (403); the reason must have at least 10 characters: "Write why R&D is closing this without a response (at least 10 characters) — e.g. "Standard product, no R&D input needed"." (422) (`backend/app/modules/crm/services/requirement_movement.py:713`, `backend/app/modules/crm/services/requirement_movement.py:719`, `backend/app/modules/crm/services/requirement_movement.py:724`, `backend/app/modules/crm/services/requirement_movement.py:730`, `backend/app/modules/crm/services/requirement_movement.py:732`, `backend/app/modules/crm/services/requirement_movement.py:734`, `backend/app/modules/crm/services/requirement_movement.py:741`). The request becomes `closed`; BD's requester gets "R&D closed <code> without a response" and the role event `crm.tor_closed` goes to subscribed roles. BD can then send the same requirement again; the "requirement changed" check is skipped after a closed request (section 6.2).

## 12. Taking a requirement back

When BD moves the record's stage back (inquiry or tender) or the inquiry's status back, `take_back_on_move_back` runs (`backend/app/modules/crm/services/requirement_movement.py:115`). The effect is described in [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md) section 7.3. In short: nothing happens unless the latest request is `open`; once R&D has started (tasks other than cancelled, documents uploaded by R&D with sub-module `rnd_requirement` or `rnd_task`, or technical offers) the move is refused with 409; otherwise the request, the revision and the requirement become `withdrawn`, `technical_offer_sent_at` is cleared, the response remark becomes "Taken back by BD: <reason>", an audit row `rnd_withdrawn` is written and the R&D heads other than the actor get a bell titled "<code> taken back by BD" (`backend/app/modules/crm/services/requirement_movement.py:90`, `backend/app/modules/crm/services/requirement_movement.py:103`, `backend/app/modules/crm/services/requirement_movement.py:135`, `backend/app/modules/crm/services/requirement_movement.py:147`). A delete of the record is refused while any R&D request exists (see [pipeline-stages-and-workflow.md](pipeline-stages-and-workflow.md) section 7.2).

## 13. Notifications

| Moment | Recipients and channel | Source |
|---|---|---|
| Send or re-send | Each R&D head except the sender: bell "New requirement <code> for R&D" ("<name> sent <code> — response due <date>. Open it in R&D › Requirements and accept it." plus the reason from R1 and the remark), type `rnd_request_assigned`. Roles subscribed to the R&D event `rnd.tor_received` ("New requirement received"), bell only, with the heads skipped | `backend/app/modules/crm/services/requirement_movement.py:357`, `backend/app/modules/rnd/services/events.py:29`, `backend/app/core/events/rnd.py:13` |
| Not accepted after 2 working days | R&D heads: Teams and bell, repeated every 3 days; event `rnd.review_pending` for roles | `backend/app/modules/rnd/tasks/review_reminders.py:34`, `backend/app/core/events/rnd.py:18` |
| R&D accepts | BD requester and record creator (bell, types `rnd_requirement_accepted`); role event `crm.rnd_accepted` ("R&D accepted a requirement") | `backend/app/modules/rnd/services/requirements.py:306`, `backend/app/modules/rnd/services/requirements.py:316`, `backend/app/core/events/crm.py:63` |
| R&D asks a question | The requester of the send: bell "R&D needs more details on <code>" | `backend/app/modules/crm/services/requirement_movement.py:538` |
| BD replies | The asker and the assigned engineer (or R&D heads), except the actor: "BD replied to R&D's question on <code>" | `backend/app/modules/crm/services/requirement_movement.py:599` |
| R&D responds | BD requester: "R&D responded to <code>"; role event `crm.tor_responded` | `backend/app/modules/crm/services/requirement_movement.py:686`, `backend/app/core/events/crm.py:53` |
| R&D closes | BD requester: "R&D closed <code> without a response"; role event `crm.tor_closed` | `backend/app/modules/crm/services/requirement_movement.py:755`, `backend/app/core/events/crm.py:58` |
| BD shares a file with R&D | Each R&D head except the actor: bell "BD shared a file on <record>", type `crm_file_shared_with_rnd` | `backend/app/modules/crm/routes/documents.py:392`, `backend/app/core/events/direct_rnd_crm_projects.py:165` |
| R&D shares a file with BD | The record's BD owner and its creator, except the actor: bell "R&D shared a file on <record>", type `rnd_file_shared_with_bd` | `backend/app/modules/rnd/routes/requirement_work.py:524`, `backend/app/core/events/direct_rnd_crm_projects.py:172` |
| A task is given | The assignee's Reports-to manager: bell "<assignee> (reports to you) got a task on <reference>", type `rnd_task_assigned_manager` (section 10.2) | `backend/app/modules/rnd/routes/requirement_work.py:927` |
| BD corrects a typo | R&D heads except the actor: "<code> corrected by BD" | `backend/app/modules/crm/services/requirement_change.py:181` |
| BD takes back | R&D heads except the actor: "<code> taken back by BD" | `backend/app/modules/crm/services/requirement_movement.py:148` |

Every CRM role event is checked against the CRM data scope, so a member hears only about records they can open (`backend/app/core/events/crm.py:7`). The event `crm.rnd_returned` ("R&D returned a requirement") is registered, but nothing in the source fires it (section 16) (`backend/app/core/events/crm.py:68`).

## 14. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| Send or re-send to R&D | `crm:inquiries_tenders.send_tor:create` | View scope of the record | `backend/app/modules/crm/routes/inquiries.py:557`, `backend/app/modules/crm/routes/tenders.py:424` |
| Change requirement | `send_tor:create` and `crm:inquiries_tenders:edit` | View scope and Edit scope | `backend/app/modules/crm/routes/inquiries.py:573`, `backend/app/modules/crm/routes/inquiries.py:574` |
| Reply to R&D's question | `send_tor:create` | View scope | `backend/app/modules/crm/routes/rnd_requests.py:50` |
| See the requirement movement and the R&D card | View on the tab `crm:inquiries_tenders` | View scope | `backend/app/modules/crm/routes/inquiries.py:621`, `backend/app/modules/crm/routes/workflow.py:289` |
| List R&D users (lookup) | CRM app access | none | `backend/app/modules/crm/routes/rnd_requests.py:27` |
| Move a record back, which may take a requirement back | `crm:inquiries_tenders:edit` (status) or `crm:inquiries_tenders.stage:edit` (stage) | Edit scope | `backend/app/modules/crm/routes/inquiries.py:347` |
| Accept a requirement (R&D) | R&D head, or `rnd:requirements.review:approve` | R&D record access | `backend/app/modules/rnd/services/requirement_access.py:108` |
| Respond, ask or close (R&D) | R&D access to respond plus `rnd:requirements.crm_request:submit` | R&D record access | `backend/app/modules/rnd/routes/requirements.py:398`, `backend/app/modules/rnd/routes/requirements.py:400` |
| Share a BD file with R&D | Documents Create (inherits the tab Edit tick) on the inquiry or tender; the record must have been sent to R&D | View scope of the record | `backend/app/modules/crm/routes/documents.py:377`, `backend/app/modules/crm/routes/documents.py:378` |
| Share an R&D file with BD; take it back | Anyone who may open the file on the requirement; taking it back: the sharer or the R&D head | R&D record access | `backend/app/modules/rnd/routes/requirement_work.py:515`, `backend/app/modules/rnd/routes/requirement_work.py:543` |
| Open or change the legacy Technical Requirement Word draft | `send_tor:view` to open, `send_tor:create` to change | View scope | `backend/app/modules/crm/services/technical_offer.py:94` |

In the feature registry `send_tor` is "Send Technical Requirement (TOR) to R&D", an action with `view` and `create` (create inherits from the tab's Edit tick until a role is customised) (`backend/app/core/features/crm.py:55`).

## 15. Rules and limits

| Rule | Detail | Source |
|---|---|---|
| Documents in a send | Only documents of the same record that are not deleted; others are silently ignored | `backend/app/modules/crm/routes/inquiries.py:505` |
| Reply files | At most 10 per reply (`MAX_REPLY_FILES`) | `backend/app/modules/crm/routes/rnd_requests.py:22` |
| Reserved document sub-modules | `rnd_task`, `rnd_requirement`, `discussion`, `rnd_request`, `rnd_query`, `rnd_dept_share`, `technical_offer`: a CRM Documents upload may not use them: "R&D task, requirement and discussion files are attached from those screens (R&D › Requirements or the Discussion tab), not from CRM Documents." (422) | `backend/app/modules/crm/routes/documents.py:72`, `backend/app/modules/crm/routes/documents.py:86` |
| Shared files | A file shared into a discussion is a second row pointing at the same file; deleting one row keeps the file while another row uses it | `backend/app/modules/crm/routes/documents.py:416` |
| Minimum text lengths | Question, answer, "Other" reason, "told by" note and close reason: 10 characters (`MIN_NOTE`, `MIN_CLOSE_REASON`) | `backend/app/modules/crm/services/requirement_movement.py:42`, `backend/app/modules/crm/services/requirement_movement.py:710` |
| Time zone | Due dates and lateness use India time (`Asia/Kolkata`) | `backend/app/modules/crm/services/requirement_movement.py:27` |
| Row lock | The respond, close and reply routes lock the request row so parallel actions wait | `backend/app/modules/rnd/routes/requirements.py:390`, `backend/app/modules/crm/routes/rnd_requests.py:56` |
| Timeline | Audit rows named `rnd_asked_details` appear in the record timeline as "R&D Query" entries | `frontend/src/components/crm/InquiryDetailPanel.tsx:1741` |
| Edit date | The record `updated_at` re-arms the send button on the screen only | `frontend/src/components/crm/InquiryDetailPanel.tsx:180` |

## 16. Code observations

1. **`RequirementMovementTab` is not rendered.** Only its helper functions (`latestRndRequest`, `openBdQuestion`, `sentToRndBefore`, `requirementLockedBySend`, `RndWaitingBanner`) are imported by the two detail pages; the default component that lists every send has no caller (`frontend/src/components/crm/InquiryDetailPanel.tsx:30`, `frontend/src/components/crm/TenderDetailPanel.tsx:25`, `frontend/src/components/crm/RequirementMovementTab.tsx:91`). The pages mention that "there is no Discussion any more" (`frontend/src/components/crm/InquiryDetailPanel.tsx:44`).
2. **The Discussion client code is orphaned.** `frontend/src/lib/api.ts` still defines `listDiscussion`, `postDiscussion`, `deleteDiscussion` and `discussionPeople`, which call `/requirement-discussion/...`; no backend route with that prefix exists (`frontend/src/lib/api.ts:748`, `frontend/src/lib/api.ts:763`). `DiscussionDocumentPicker` is unused, and the model `CrmRequirementComment` (table `crm_requirement_comments`, a Discussion thread) is registered in the model imports but no route or service reads or writes it (`frontend/src/components/crm/DiscussionDocumentPicker.tsx:24`, `backend/app/modules/crm/models/requirement_comment.py:9`, `backend/app/main.py:194`). The data-scope comment still lists "discussion comments" as non-registered children (`backend/app/modules/crm/access.py:60`).
3. **The status `returned` can never be set.** The R&D routes say "Return to BD was removed (owner, 2026-10-30)". The status remains in the status lists, in `mark_responded`, `mark_closed`, the card ("Returned by R&D", "Re-send to R&D") and the event `crm.rnd_returned`, none of which can be reached today (`backend/app/modules/rnd/routes/requirements.py:364`, `backend/app/modules/rnd/models/requirement.py:24`, `backend/app/core/events/crm.py:68`). `can_resend` is also returned as true always (`backend/app/modules/crm/routes/workflow.py:283`).
4. **`withdrawn` is unknown to the frontend types.** The type `RndRevisionStatus` and the label and colour maps have no `withdrawn`, while the server sets that status on a take-back; the R&D card would draw an empty label for it (`frontend/src/types/rndIntake.ts:10`, `frontend/src/types/rndIntake.ts:271`, `backend/app/modules/rnd/services/requirements.py:263`).
5. **Reason labels differ** between the screen ("Customer changed requirement", "Correction of BD's mistake") and the server ("Customer changed the requirement", "BD corrected what was sent") (section 3.2).
6. **A tender send has no guards.** No filled-requirement check, no changed-requirement check, no lock, no "Change requirement" (section 5.2).
7. **The tender context fills requirement fields from unrelated columns:** the tender authority goes into "Project Details", the tender value into "Quantity" and `reason_no_participate` into an unused `requirement_desc` key (`backend/app/modules/crm/services/technical_offer.py:76`).
8. **The Word draft of the Technical Offer Request is legacy.** The adapters `crm_tor_inquiry` and `crm_tor_tender` are still registered, but the send no longer creates the document (owner decision 2026-10-30) (`backend/app/modules/crm/services/technical_offer.py:85`, `backend/app/modules/crm/services/technical_offer.py:110`).
9. **`GET /crm/rnd-requests/assignees` has no caller.** The API method `listRndAssignees` exists in `api.ts` and nothing calls it; the request goes to the team queue, not to a named engineer (`frontend/src/lib/api.ts:557`, `backend/app/modules/crm/routes/rnd_requests.py:27`). `assigned_to_id` remains only on older requests (`backend/app/modules/crm/models/rnd_request.py:12`).
10. **The take-back also clears `technical_offer_sent_at`,** which makes the send button enabled again and removes the record from the R&D requirement list (`backend/app/modules/crm/services/requirement_movement.py:140`).
11. **The correction mode needs `crm:inquiries_tenders:edit` as well as `send_tor:create`;** a user with only `send_tor:create` can send but not change (`backend/app/modules/crm/routes/inquiries.py:573`).
12. **Documents in the send are filtered quietly.** A selected document that belongs to another record, or is deleted, is skipped without a message (`backend/app/modules/crm/routes/inquiries.py:505`).
13. **The Documents upload error still mentions "the Discussion tab",** which does not exist (`backend/app/modules/crm/routes/documents.py:87`).
14. **The pre-send check text speaks of "a document".** The messages "otherwise R&D gets a document with no requirement details" (server and screen) predate the removal of the Technical Offer document (`backend/app/modules/crm/routes/inquiries.py:488`, `frontend/src/components/crm/InquiryDetailPanel.tsx:205`).
15. **The movement list diffs only the snapshot fields.** A change to an additional product's text shows in the R&D revision's cache only through the snapshot-field diff, so a change limited to an additional product's requirement is not named in "changes" (`backend/app/modules/crm/services/requirement_movement.py:45`, `backend/app/modules/crm/services/requirement_movement.py:223`).
16. **A share with R&D cannot be taken back.** R&D can stop sharing a file with BD, but no CRM route clears `shared_via_tor`; a file also stays shared when it was attached to a send (`backend/app/modules/rnd/routes/requirement_work.py:532`, `backend/app/modules/crm/routes/documents.py:385`).

## 17. Not built or switched off

| Item | What the code shows | Source |
|---|---|---|
| Return to BD | Removed on 2026-10-30; status, card block and event remain | `backend/app/modules/rnd/routes/requirements.py:364` |
| Requirement Discussion thread | Model exists, no routes or screen | `backend/app/modules/crm/models/requirement_comment.py:9` |
| Full send history list on the page | Component exists, not rendered | `frontend/src/components/crm/RequirementMovementTab.tsx:91` |
| Technical Offer Request Word document and PDF | Not created by a send since 2026-10-30; legacy adapters only | `backend/app/modules/crm/routes/inquiries.py:498`, `backend/app/modules/crm/services/technical_offer.py:1` |
| Choosing a named R&D engineer | The lookup route exists, no screen uses it | `backend/app/modules/crm/routes/rnd_requests.py:27` |
| Change requirement for a tender | Not present | `backend/app/modules/crm/routes/tenders.py:419` |
| Approval of a send | None; R&D acceptance is a gate, not an approval type | `backend/app/modules/rnd/services/requirements.py:330` |

## Open questions

1. **Is the requirement Discussion thread coming back?** The model, the picker and the reserved sub-module name `discussion` remain, but the code comments say there is no Discussion any more. Looked at: `backend/app/modules/crm/models/requirement_comment.py`, `frontend/src/components/crm/DiscussionDocumentPicker.tsx`, the pages. The owner should confirm whether to remove or revive them.
2. **Should `returned` be removed everywhere or restored?** Looked at: the R&D routes comment (2026-10-30), the model status lists, the card, the event `crm.rnd_returned`.
3. **Should a tender have the same guards as an inquiry** (filled requirement, changed requirement, Change requirement)? A tender has no requirement text; the owner should say what R&D should receive for a tender.
4. **Who is the R&D head in the live system, and is `RND_EMAIL` set?** A send fails without a head or admin recipient and without the email setting; both values are in the database and the environment, not in the code. Looked at: `backend/app/modules/crm/services/requirement_movement.py:316`, `backend/app/utils/email.py:547`.
5. **Should the send wording stop speaking of a "document"?** Several messages still say R&D "gets a document" although no document is created (observation 14).
6. **Should the take-back clear `technical_offer_sent_at`?** It re-enables the send button and hides the record from R&D; the code comment states it is intended ("Off R&D › Requirements") (`backend/app/modules/crm/services/requirement_movement.py:139`).
