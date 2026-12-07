---
doc_id: ERP-MOD-CRM-010
title: CRM - Technical Offers and Minutes of Meeting
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development team, R&D team and head, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/services/technical_offer.py, backend/app/modules/crm/reports/technical_offer_docx.py, backend/app/modules/crm/reports/technical_offer_pdf.py, backend/app/modules/crm/reports/mom_docx.py, backend/app/modules/crm/reports/mom_pdf.py, backend/app/modules/crm/routes/workflow.py, backend/app/modules/crm/routes/activities.py, backend/app/modules/crm/routes/inquiries.py, backend/app/modules/crm/routes/tenders.py, backend/app/modules/crm/routes/documents.py, backend/app/modules/crm/schemas/activity.py, backend/app/modules/crm/models/activity.py, backend/app/modules/crm/services/requirement_change.py, backend/app/modules/crm/services/requirement_movement.py, backend/app/modules/rnd/routes/technical_offers.py, backend/app/modules/rnd/services/technical_offers.py, backend/app/modules/rnd/services/requirement_access.py, backend/app/modules/rnd/models/technical_offer.py, backend/app/core/features/crm.py, backend/app/core/features/rnd.py, backend/app/core/events/rnd.py, backend/app/core/events/direct_rnd_crm_projects.py, backend/app/modules/main/services/managed_documents.py, frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx, frontend/src/components/crm/BdTechnicalOffers.tsx, frontend/src/components/crm/MomExportDialog.tsx, frontend/src/components/crm/ActivityViewDialog.tsx, frontend/src/components/crm/InquiryDetailPanel.tsx, frontend/src/components/crm/TenderDetailPanel.tsx, frontend/src/components/rnd/TechnicalOfferUploadSheet.tsx, frontend/src/lib/api.ts, backend/app/main.py, backend/app/tests/test_security_phase3_input.py, frontend/src/lib/tour/modules/crm.ts, backend/app/modules/rnd/routes/requirement_work.py
---

# CRM - Technical Offers and Minutes of Meeting

This document has two parts. Part A covers the Technical Offer: the technical half of the offer to the customer, which R&D or BD uploads as a Word or PDF file and which a quotation then quotes against, together with the older generated Technical Offer Request document that CRM used to send to R&D. Part B covers the Minutes of Meeting (MoM): the Word and PDF documents made from the follow-ups of an inquiry or a tender. The quotation that picks an offer is in [quotations.md](quotations.md). The Technical Requirement that CRM sends to R&D, and R&D's accept and return decision, are in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). Follow-ups themselves are in [activities-and-followups.md](activities-and-followups.md). Inquiries and tenders are in [inquiries.md](inquiries.md) and [tenders.md](tenders.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [R&D API](../../03-reference/api/rnd.md), [CRM tables](../../03-reference/database/crm.md), [R&D tables](../../03-reference/database/rnd.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

The flow is: Customer, then BD, then R&D, then back to BD for the quotation. BD sends the customer's requirement to R&D. R&D accepts it and answers with a Technical Offer. The R&D head releases the offer to BD, and BD picks it on the quotation. BD can also upload its own offer without any R&D requirement (`backend/app/modules/rnd/routes/technical_offers.py:1`, `backend/app/modules/rnd/services/technical_offers.py:1`).

The MoM is not part of that chain. It is a record of a customer meeting, built from the follow-ups logged on an inquiry, a tender or an organization (`backend/app/modules/crm/routes/inquiries.py:729`).

# Part A. Technical Offers

## 2. What a Technical Offer is today

Since 2026-10-30 a Technical Offer is an uploaded file (Word `.docx` or PDF), not a document written in the portal. There are two origins, stored in the column `origin` of the table `rnd_technical_offers` (`backend/app/modules/rnd/services/technical_offers.py:4`, `backend/app/modules/rnd/models/technical_offer.py:61`, `backend/app/modules/rnd/models/technical_offer.py:64`).

| Origin | Value | Who uploads | Release | Number | Source |
|---|---|---|---|---|---|
| R&D offer | `rnd` | The Technical Offer team or the R&D head, on an accepted requirement | Waits for the R&D head's release (status `submitted`, shown as "Pending release") | `TO-<inquiry or tender number>`, then `-R1`, `-R2` | `backend/app/modules/rnd/services/technical_offers.py:7`, `backend/app/modules/rnd/services/technical_offers.py:52` |
| BD offer | `bd` | BD, from the inquiry or tender, with no R&D requirement needed | Released at once (status `released`), quotable immediately | `BTO-<inquiry or tender number>`, then `-R1`, `-R2` | `backend/app/modules/crm/routes/workflow.py:309`, `backend/app/modules/rnd/services/technical_offers.py:51` |

The quotation screen and the offers table mark a BD offer with the text "Uploaded by BD, not reviewed by R&D" (`backend/app/modules/crm/routes/workflow.py:198`, `backend/app/modules/rnd/routes/technical_offers.py:96`).

The columns `scope`, `technical_details`, `deviations` and `exclusions` of the offer table are legacy authoring columns that are kept but unused. Offers written in Word before uploads existed keep their managed Word document, served read only; migrated drafts are completed by an upload (`backend/app/modules/rnd/models/technical_offer.py:46`, `backend/app/modules/rnd/models/technical_offer.py:63`, `backend/app/modules/rnd/services/technical_offers.py:16`).

### 2.1 Number, file and storage

| Item | Rule | Source |
|---|---|---|
| Number base | `<prefix>-<universal_id of the inquiry or tender>`, for example prefix `TO` for R&D and `BTO` for BD. If the record has no number the text `INQ-<id>` or `TND-<id>` is used | `backend/app/modules/rnd/services/technical_offers.py:60`, `backend/app/modules/rnd/services/technical_offers.py:63` |
| Number with revision | The base when revision is 0, else `<base>-R<revision>` | `backend/app/modules/rnd/services/technical_offers.py:66` |
| Next revision | One more than the latest offer of the same origin on the record; 0 for the first | `backend/app/modules/rnd/services/technical_offers.py:180` |
| Number is unique | A unique constraint on `offer_number`. A clash of two simultaneous uploads is refused with 409 "Two uploads got the same number — upload again." | `backend/app/modules/rnd/models/technical_offer.py:34`, `backend/app/modules/rnd/services/technical_offers.py:177` |
| Allowed file types | `.docx` and `.pdf` only | `backend/app/modules/rnd/services/technical_offers.py:49` |
| Size limit | 25 MB (`MAX_BYTES = 25 * 1024 * 1024`) | `backend/app/modules/rnd/services/technical_offers.py:50` |
| Storage | SharePoint folder under `CRM-media`, path `crm/<inquiry or tender>/<number>/technical-offers`. The stored file is named `<offer number><extension>`. A CRM document row is created (`related_sub_module` "technical_offer", category "Technical Offer", folder type `rnd`) and linked through `document_id` | `backend/app/modules/rnd/services/technical_offers.py:45`, `backend/app/modules/rnd/services/technical_offers.py:46`, `backend/app/modules/rnd/services/technical_offers.py:154`, `backend/app/modules/rnd/services/technical_offers.py:155`, `backend/app/modules/rnd/services/technical_offers.py:157` |

Upload validation (`backend/app/modules/rnd/services/technical_offers.py:127`):

| Check | Message |
|---|---|
| No file chosen | 422 "Choose the offer file to upload. Only Word (.docx) or PDF files can be uploaded as a Technical Offer." |
| Wrong extension | 422 "Only Word (.docx) or PDF files can be uploaded as a Technical Offer." |
| Empty file | 422 "The file is empty." |
| Too large | 413 "The file is <n> MB or more; the limit is 25 MB. Reduce it (compress images) and upload again." |
| Content does not match the name (a PDF must start with `%PDF-`; a `.docx` must be a zip holding `word/document.xml`) | 422 "This file isn't a real <PDF or DOCX> document (its content doesn't match its name). Only Word (.docx) or PDF files can be uploaded as a Technical Offer." |
| SharePoint not configured | 503 "File storage (SharePoint) isn't configured on the server, so the offer can't be saved. Ask IT to set SHAREPOINT_SITE_ID." |

### 2.2 Offer statuses

The statuses are `draft`, `submitted`, `released`, `superseded` (`backend/app/modules/rnd/models/technical_offer.py:28`). Labels used on screens (`backend/app/modules/rnd/services/technical_offers.py:70`):

| Status | Label | Meaning |
|---|---|---|
| `draft` with no returned reason | "Draft — upload the file" | A migrated draft that still needs its file |
| `draft` with a returned reason | "Returned" | The R&D head returned the upload; the uploader uploads a corrected file |
| `submitted` | "Pending release" | R&D upload waiting for the R&D head |
| `released` | "Released" | Quotable |
| `superseded` | "Superseded" | A later offer of the same origin replaced it; still quotable for older quotations |

| From | To | Trigger | Source |
|---|---|---|---|
| (new, R&D) | `draft`, then `submitted` in the same call | R&D uploads a file. The offer is created as `draft`, the file stored, and the status set to `submitted` with submitter and time; the returned reason is cleared | `backend/app/modules/rnd/routes/technical_offers.py:181`, `backend/app/modules/rnd/routes/technical_offers.py:190` |
| (new, BD) | `released` | BD uploads a file. Released at once with `released_by_id` and `submitted_by_id` set to the uploader | `backend/app/modules/crm/routes/workflow.py:323` |
| `submitted` | `released` | The R&D head releases | `backend/app/modules/rnd/routes/technical_offers.py:286` |
| `submitted` | `draft` (returned) | The R&D head returns it with a reason | `backend/app/modules/rnd/routes/technical_offers.py:324` |
| `released` (R&D) | `superseded` | Another R&D offer of the same record is released | `backend/app/modules/rnd/routes/technical_offers.py:281` |
| `released` (BD) | `superseded` | BD uploads a newer BD offer on the same record | `backend/app/modules/crm/routes/workflow.py:332` |

## 3. Who can do what

### 3.1 Permissions

| Action | Where | Permission | Data scope and further rule | Source |
|---|---|---|---|---|
| See the BD Technical Offers tab | CRM inquiry or tender | `crm:inquiries_tenders.technical_offer:view` | The parent must be in the user's CRM data scope | `backend/app/core/features/crm.py:41`, `frontend/src/components/crm/InquiryDetailPanel.tsx:67` |
| List the offers of a record | CRM | tab access to Inquiries & Tenders (`require_tab_access`), not the offer feature | Parent live and in scope. Lists `released` and `superseded` offers only, newest first | `backend/app/modules/crm/routes/workflow.py:256`, `backend/app/modules/crm/routes/workflow.py:246` |
| Download an offer file from CRM | CRM | `crm:inquiries_tenders.technical_offer:view` | The offer must be on this record and `released` or `superseded` | `backend/app/modules/crm/routes/workflow.py:397`, `backend/app/modules/crm/routes/workflow.py:404` |
| Upload BD's own offer | CRM | `crm:inquiries_tenders.technical_offer:create` | Parent live and in scope | `backend/app/modules/crm/routes/workflow.py:346`, `backend/app/modules/crm/routes/workflow.py:357` |
| Delete BD's own offer | CRM | `crm:inquiries_tenders.technical_offer:delete` | Parent in scope; origin must be `bd`; no quotation may use it | `backend/app/modules/crm/routes/workflow.py:368` |
| Upload R&D's offer | R&D | R&D side user, Technical Offer team Create or R&D head, and `rnd:requirements.technical_offers:create` | The requirement must be accepted | `backend/app/modules/rnd/routes/technical_offers.py:157`, `backend/app/modules/rnd/routes/technical_offers.py:158`, `backend/app/modules/rnd/routes/technical_offers.py:159` |
| Change title, date or notes | R&D | `rnd:requirements.technical_offers:edit` | Not after release; R&D offers only. The requirement-level check `ensure_can_prepare` runs before the feature tick | `backend/app/modules/rnd/routes/technical_offers.py:204`, `backend/app/modules/rnd/routes/technical_offers.py:209` |
| Delete an unreleased R&D upload | R&D | `rnd:requirements.technical_offers:delete` | The uploader or the R&D head; not after release. `ensure_can_prepare` runs before the feature tick | `backend/app/modules/rnd/routes/technical_offers.py:228`, `backend/app/modules/rnd/routes/technical_offers.py:233` |
| Release or return | R&D | R&D head (named head for decisions) and `rnd:requirements.technical_offers:approve` | Release only: not the person who uploaded it (maker and checker). Return has no such rule | `backend/app/modules/rnd/routes/technical_offers.py:267`, `backend/app/modules/rnd/routes/technical_offers.py:269`, `backend/app/modules/rnd/routes/technical_offers.py:273`, `backend/app/modules/rnd/routes/technical_offers.py:311` |
| Download an offer file from R&D | R&D | requirement Download access, and `rnd:requirements.technical_offers:view` for R&D users | Offer, then requirement | `backend/app/modules/rnd/routes/technical_offers.py:250` |

The CRM feature Technical Offers inherits its actions from the Inquiries & Tenders tab until a role is customised: view from view, create from edit, delete from edit (`backend/app/core/features/crm.py:41`, `backend/app/core/features/crm.py:42`). The feature text reads: it lets the user see the offers, upload BD's own Word or PDF offer (create) and delete one no quotation uses yet; it is quotable at once, marked "Uploaded by BD, not reviewed by R&D" (`backend/app/core/features/crm.py:43`, `backend/app/core/features/crm.py:45`).

The R&D feature Technical Offers has the actions view, create, edit, delete and approve, all inheriting view. Create is "upload a Word / PDF offer (Technical Offer team or the R&D head, once the requirement is accepted)"; edit changes title, date and notes before release; delete removes a not-yet-released upload; approve releases the offer to the BD team (R&D head) (`backend/app/core/features/rnd.py:44`, `backend/app/core/features/rnd.py:46`). A separate explicit-only feature, "Technical Offer team (every requirement)", has View and Create ticks that are never inherited and never given by a module preset; View lets a user see every requirement and its offers and download them, Create also lets them upload on any requirement. Releasing stays with the R&D head (`backend/app/core/features/rnd.py:47`, `backend/app/core/features/rnd.py:50`, `backend/app/core/features/rnd.py:52`).

R&D checks (`backend/app/modules/rnd/services/technical_offers.py:80`, `backend/app/modules/rnd/services/requirement_access.py:96`, `backend/app/modules/rnd/services/requirement_access.py:151`):

| Check | Message |
|---|---|
| The user is not on the R&D side (admins count everywhere; others need the R&D app and view of the Requirements tab) | 403 "Only R&D uploads R&D's Technical Offer (BD uploads its own from the inquiry / tender). Design / Electrical / Hydraulic & Pneumatic give their input through tasks and documents." |
| R&D side but not an R&D head and without Technical Offer team Create | 403 "You can't upload Technical Offers. Ask an admin to tick R&D › Requirements › 'Technical Offer team (every requirement)' › Create for you (or your role) in Organization › Role & Permissions. R&D head: <names>." |
| Not the R&D head when releasing or returning (an administrator passes only as a named head) | 403 "Only the R&D head (<names>) can <release a Technical Offer to the BD team, or return a Technical Offer for changes>. A portal admin does not decide for them — R&D heads are the R&D department's heads in Organization › Department; an admin can name or change them there." |

## 4. Screens

| Screen | Route or place | Purpose | Source |
|---|---|---|---|
| Technical Offers tab, inquiry | Inquiry detail, `?tab=technical-offers` | `BdTechnicalOffers` with kind "inquiry". Tab order: Info, Documents, Technical Offers, Quotations, Follow Ups, Timeline | `frontend/src/components/crm/InquiryDetailPanel.tsx:46`, `frontend/src/components/crm/InquiryDetailPanel.tsx:51`, `frontend/src/components/crm/InquiryDetailPanel.tsx:359` |
| Technical Offers tab, tender | Tender detail, `?tab=technical-offers` | The same component with kind "tender" | `frontend/src/components/crm/TenderDetailPanel.tsx:43` |
| Upload sheet | popup | `TechnicalOfferUploadSheet`: Title (required, limited to 200 characters on screen, 255 on the server), Offer date (required, default today), Notes (optional), a Word or PDF file (required, one file, `.docx` or `.pdf`). It keeps a form draft with a draft banner. Screen messages: "Give the offer a title — it identifies the file in lists (e.g. “Technical Offer — 600 mm platform trolley”).", "Pick the offer date — it is printed on the quotation.", "Choose the offer file — Word (.docx) or PDF.", "“<file>” can't be uploaded — only Word (.docx) or PDF files are accepted as a Technical Offer.", "“<file>” is empty — pick the final offer file and upload again.", and on failure "The Technical Offer was not uploaded. Check the file and try again." | `frontend/src/components/rnd/TechnicalOfferUploadSheet.tsx:41`, `frontend/src/components/rnd/TechnicalOfferUploadSheet.tsx:49`, `frontend/src/components/rnd/TechnicalOfferUploadSheet.tsx:55`, `frontend/src/components/rnd/TechnicalOfferUploadSheet.tsx:74`, `frontend/src/components/rnd/TechnicalOfferUploadSheet.tsx:77`, `frontend/src/components/rnd/TechnicalOfferUploadSheet.tsx:85` |
| Quotation form field "Technical Offer" | inside the quotation form | Picks the offer to quote; see [quotations.md](quotations.md) section 7 | `frontend/src/components/crm/InquiryDetailPanel.tsx:1091` |
| Technical Offer Request viewer | `/dashboard/crm/technical-offer/[id]` | Opens a CRM document by its id in the browser (section 7) | `frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx:18` |

### 4.1 The BD Technical Offers tab

The tab explains: "Offers you can quote: the ones R&D released, and the ones BD uploaded here. A BD offer is quotable at once and shows “Uploaded by BD, not reviewed by R&D” on the quotation." (`frontend/src/components/crm/BdTechnicalOffers.tsx:64`). The button "Upload Technical Offer" shows with the Create tick (`frontend/src/components/crm/BdTechnicalOffers.tsx:22`, `frontend/src/components/crm/BdTechnicalOffers.tsx:68`).

The table columns are Offer no., Title, From, Offer date, File, Used in quotation, and an action column. Rows are sorted by offer number in natural order. The cell "From" shows a pill "BD upload" or "R&D released", the label, "Based on an earlier requirement revision" when applicable, and "Superseded by a newer offer" for superseded rows. The Title cell also shows the notes; the File cell shows the file name, the size, and "by <uploader> · <date and time>" (`frontend/src/components/crm/BdTechnicalOffers.tsx:100`, `frontend/src/components/crm/BdTechnicalOffers.tsx:110`, `frontend/src/components/crm/BdTechnicalOffers.tsx:111`). Actions are "Download" (only when the offer has a file name) and, for a BD offer with the Delete tick, "Delete", which is disabled with the tooltip "Used by quotation <numbers> — remove it from the quotation first." when a quotation uses the offer (`frontend/src/components/crm/BdTechnicalOffers.tsx:31`, `frontend/src/components/crm/BdTechnicalOffers.tsx:84`, `frontend/src/components/crm/BdTechnicalOffers.tsx:102`, `frontend/src/components/crm/BdTechnicalOffers.tsx:116`, `frontend/src/components/crm/BdTechnicalOffers.tsx:117`). Empty text is "No Technical Offer yet." followed by "Upload one, or wait for R&D to release theirs." for a user who can upload, or "R&D releases theirs here once it is ready." (`frontend/src/components/crm/BdTechnicalOffers.tsx:93`). Delete asks "Delete <number>?" with "The uploaded offer is removed. This cannot be undone." (`frontend/src/components/crm/BdTechnicalOffers.tsx:140`, `frontend/src/components/crm/BdTechnicalOffers.tsx:141`). The upload sheet's own hint says: "It is quotable at once and shows “Uploaded by BD, not reviewed by R&D” on the quotation. You can delete it only while no quotation uses it." (`frontend/src/components/crm/BdTechnicalOffers.tsx:133`). Errors read "Could not load the Technical Offers. Refresh the page; if it persists, check your CRM › Inquiries & Tenders › Technical Offers permission." and "Could not download <number>. Refresh the page and try again." (`frontend/src/components/crm/BdTechnicalOffers.tsx:32`, `frontend/src/components/crm/BdTechnicalOffers.tsx:47`).

## 5. Routes

All CRM routes are under `/api/v1/crm`; R&D routes are under `/api/v1/rnd/requirement-work` (the router prefix is `/requirement-work`; the front-end calls it with `/rnd`) (`backend/app/modules/rnd/routes/technical_offers.py:37`, `frontend/src/lib/api.ts:3753`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /crm/inquiries/{id}/technical-offers` and `GET /crm/tenders/{id}/technical-offers` | Inquiries & Tenders tab access | Released and superseded offers of the record | `backend/app/modules/crm/routes/workflow.py:256`, `backend/app/modules/crm/routes/workflow.py:263` |
| `POST /crm/inquiries/{id}/technical-offers` and tender form | `technical_offer:create` | Upload BD's offer (form fields `file`, `title`, `offer_date`, `notes`); returns 201 | `backend/app/modules/crm/routes/workflow.py:346`, `backend/app/modules/crm/routes/workflow.py:357` |
| `GET /crm/inquiries/{id}/technical-offers/{offer_id}/file` and tender form | `technical_offer:view` | Download the file | `backend/app/modules/crm/routes/workflow.py:397`, `backend/app/modules/crm/routes/workflow.py:404` |
| `DELETE /crm/technical-offers/{offer_id}` | `technical_offer:delete` | Delete BD's offer | `backend/app/modules/crm/routes/workflow.py:368` |
| `GET /crm/inquiries/{id}/rnd-requirement` and tender form | Inquiries & Tenders tab access | BD's view of the R&D requirement state; see [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | `backend/app/modules/crm/routes/workflow.py:288`, `backend/app/modules/crm/routes/workflow.py:294` |
| `GET /requirement-work/{source}/{record_id}/technical-offers` | requirement View, and `rnd:requirements.technical_offers:view` on the R&D side | All offers of the requirement, with status | `backend/app/modules/rnd/routes/technical_offers.py:138` |
| `POST /requirement-work/{source}/{record_id}/technical-offers` | see section 3.1 | Upload R&D's offer (optional `revise_of_id`) | `backend/app/modules/rnd/routes/technical_offers.py:147` |
| `PATCH /requirement-work/technical-offers/{offer_id}` | `technical_offers:edit` | Title, offer date, notes | `backend/app/modules/rnd/routes/technical_offers.py:204` |
| `DELETE /requirement-work/technical-offers/{offer_id}` | `technical_offers:delete` | Delete an unreleased upload | `backend/app/modules/rnd/routes/technical_offers.py:228` |
| `GET /requirement-work/technical-offers/{offer_id}/file` | requirement Download | Offer file | `backend/app/modules/rnd/routes/technical_offers.py:250` |
| `POST /requirement-work/technical-offers/{offer_id}/release` | R&D head and `technical_offers:approve` | Release to BD | `backend/app/modules/rnd/routes/technical_offers.py:261` |
| `POST /requirement-work/technical-offers/{offer_id}/return` | R&D head and `technical_offers:approve` | Return with a reason | `backend/app/modules/rnd/routes/technical_offers.py:311` |

## 6. Business rules of each action

### 6.1 BD upload

`_upload_bd_offer` (`backend/app/modules/crm/routes/workflow.py:309`):

| Rule | Message | Source |
|---|---|---|
| Title required | 422 "Give the offer a title — what it is for, e.g. 'Rail Grinding Machine RGM-25'." | `backend/app/modules/crm/routes/workflow.py:314` |
| Title at most 255 characters | 422 "Title is <n> characters — keep it under 255." | `backend/app/modules/crm/routes/workflow.py:316` |
| Offer date required and valid | 422 "Enter the offer date — it is printed on the quotation next to the offer number." and 422 "Offer date '<value>' isn't a valid date — pick it from the calendar." | `backend/app/modules/crm/routes/workflow.py:300`, `backend/app/modules/crm/routes/workflow.py:302`, `backend/app/modules/crm/routes/workflow.py:306` |
| File checks | section 2.1 | `backend/app/modules/crm/routes/workflow.py:319` |
| Number | `BTO-...` with the next BD revision. A replacing upload stores the reason "Replaces <previous number>" | `backend/app/modules/crm/routes/workflow.py:320`, `backend/app/modules/crm/routes/workflow.py:328` |
| Supersede | Every earlier `released` BD offer of the record becomes `superseded` | `backend/app/modules/crm/routes/workflow.py:332` |
| Audit | Action `technical_offer_uploaded` on the inquiry or tender: "<name> uploaded Technical Offer <number> (<file name>) — BD's own offer." | `backend/app/modules/crm/routes/workflow.py:338` |

No notification is sent for a BD upload (none in the code read).

### 6.2 BD delete

The parent loaders for the BD routes answer 404 "Tender not found or deleted — restore it before working on its Technical Offers." for a deleted tender, and 404 "Inquiry not found or deleted — restore it before working on its quotations." for an inquiry (`backend/app/modules/crm/routes/workflow.py:51`, `backend/app/modules/crm/routes/workflow.py:241`).

`DELETE /crm/technical-offers/{offer_id}` (`backend/app/modules/crm/routes/workflow.py:368`):

| Rule | Message |
|---|---|
| Offer gone | 404 "This Technical Offer was already deleted — refresh the page." |
| Origin is not `bd` | 403 "<number> is R&D's offer — only R&D manages it (R&D › Requirements › Technical Offers)." |
| Used by a quotation | 409 "Used by quotation <numbers> — remove it from the quotation first." |
| Success | The linked CRM document is marked deleted, an audit row `technical_offer_deleted` is written ("<name> deleted BD's Technical Offer <number>."), the row is removed, and the reply is "Technical Offer <number> deleted." |

A superseded BD offer can still be deleted if no quotation uses it (`backend/app/modules/crm/routes/workflow.py:378`).

### 6.3 R&D upload

`POST /requirement-work/{source}/{record_id}/technical-offers` (`backend/app/modules/rnd/routes/technical_offers.py:147`):

1. The user must satisfy the creator check (section 3.1) and view access to the requirement, and hold the Technical Offers Create tick.
2. The requirement must be accepted by R&D. The helper `require_accepted` is called with the action text "upload a Technical Offer".
3. Title (required, 255), offer date and the file are validated with the same messages as a BD upload.
4. If `revise_of_id` is sent, it must be the latest R&D offer: 409 "That offer isn't the latest one on this requirement any more — refresh the page and revise the latest offer."
5. If the latest offer is `submitted`: 409 "Technical Offer <number> is waiting for the R&D head's release — wait for the R&D head's decision (release or return) before uploading a new revision."
6. A migrated draft without a file is completed by the upload; otherwise a new offer with the next revision is created as `draft`, and then the status is set to `submitted`.
7. The offer records the requirement revision number current at upload (`requirement_revision_no`); a later requirement revision makes the offer show "based on an earlier requirement revision".
8. An audit row `technical_offer_uploaded` is written on the requirement: "<name> uploaded Technical Offer <number> (<file>) — pending release."
9. Every R&D head other than the uploader gets a bell notice (type `rnd_technical_offer_submitted`) "Technical Offer <number> needs your release": "<name> uploaded <number> (<title>). Release it to the BD team, or return it with a reason." The direct-event registration marks it as an approval event with bell and Teams channels.

Sources: `backend/app/modules/rnd/routes/technical_offers.py:157` to `backend/app/modules/rnd/routes/technical_offers.py:200`, `backend/app/core/events/direct_rnd_crm_projects.py:152`.

### 6.4 R&D release

`POST .../release` (`backend/app/modules/rnd/routes/technical_offers.py:261`):

| Rule | Message |
|---|---|
| Offer must be an R&D offer | 403 "<number> was uploaded by BD — it is quotable at once and R&D can't release it. BD manages its own offers on the inquiry / tender." (`backend/app/modules/rnd/routes/technical_offers.py:118`) |
| Only a `submitted` offer | 409 "Technical Offer <number> is <status text> — only an uploaded offer pending release can be released." |
| Maker and checker differ | 403 "You uploaded Technical Offer <number>, so you can't release it yourself — somebody else must sign it off. Ask another R&D head to release it; if there is only one head, ask an admin to name a second R&D head in Organization › Department." The check covers both `created_by_id` and `submitted_by_id` |
| File must exist | 400 "<number> has no file — ask the uploader to upload the offer file first." |
| Success | Earlier `released` R&D offers of the record become `superseded`; the offer becomes `released` with releaser and time; the returned reason is cleared |

After release: the uploader (if not the releaser) gets "Technical Offer <number> released" (type `rnd_technical_offer_released`); the creator of the inquiry or tender (if not the releaser) gets "Technical Offer <number> received from R&D" with "R&D released Technical Offer <number> for <inquiry or tender number>. Pick it in the quotation's Technical Offer field."; and the R&D role event `technical_offer_released` ("Technical Offer sent to the BD team") is raised for roles holding `requirements` `technical_offers` `view`, skipping the record's creator. The audit row is `technical_offer_released` (`backend/app/modules/rnd/routes/technical_offers.py:290`, `backend/app/modules/rnd/routes/technical_offers.py:291`, `backend/app/modules/rnd/routes/technical_offers.py:297`, `backend/app/modules/rnd/routes/technical_offers.py:301`, `backend/app/core/events/rnd.py:43`).

### 6.5 R&D return

An audit row `technical_offer_returned` is written on the requirement (`backend/app/modules/rnd/routes/technical_offers.py:326`).

`POST .../return` needs an R&D offer, the R&D head, a `submitted` offer, and a non-empty reason. Messages: 409 "Technical Offer <number> is <status text> — only an offer pending release can be returned." and 422 "Say what must be corrected — the person who uploaded the offer sees it on the offer." The offer goes back to `draft` with `returned_reason`; the uploader (if not the head) gets "Technical Offer <number> returned" with "<head>: <reason> Upload a corrected file." (type `rnd_technical_offer_returned`, bell). A corrected upload is the next revision (`backend/app/modules/rnd/routes/technical_offers.py:311`, `backend/app/modules/rnd/routes/technical_offers.py:324`, `backend/app/core/events/direct_rnd_crm_projects.py:358`).

### 6.6 R&D change and delete

Delete writes an audit row `technical_offer_deleted` and marks the linked CRM document deleted before removing the offer (`backend/app/modules/rnd/routes/technical_offers.py:240`, `backend/app/modules/rnd/routes/technical_offers.py:244`).

`PATCH` changes title, offer date and notes only while the offer is not `released` or `superseded`: 409 "Technical Offer <number> is <status text>, so it can't be changed. Upload a new revision instead (Technical Offers › Upload)." An empty title is refused with 422 "Title can't be empty — say what the offer is for, e.g. 'Rail Grinding Machine RGM-25'." (`backend/app/modules/rnd/routes/technical_offers.py:211`, `backend/app/modules/rnd/routes/technical_offers.py:218`). `DELETE` is refused after release with 409 "Technical Offer <number> is <status text> — a quotation may already cite it, so it can't be deleted. Upload a new revision instead." and by a non-uploader who is not the head with 403 "Only the person who uploaded this offer, or the R&D head, can delete it." (`backend/app/modules/rnd/routes/technical_offers.py:235`, `backend/app/modules/rnd/routes/technical_offers.py:239`). The status texts are: `submitted` "waiting for the R&D head's release", `released` "already released to the BD team", `superseded` "superseded by a later revision", `draft` "waiting for the file to be uploaded" (`backend/app/modules/rnd/routes/technical_offers.py:43`).

## 7. Quoting against an offer

The quotation form lists the offers returned by `GET .../technical-offers`: `released` and `superseded` only. A pending or returned R&D offer is never listed (`backend/app/modules/crm/routes/workflow.py:246`). On save the quotation re-checks the offer and copies its number and date; the offer must belong to the record and be released or superseded, with the messages given in [quotations.md](quotations.md) section 7. The offer dictionary seen by CRM carries `file_type`, `stacked_in_quotation` (true for `.docx`), `file_name`, `file_size`, `uploaded_by`, `uploaded_at`, `quoted_in` (the quotation numbers using it) and `can_delete` (`backend/app/modules/crm/routes/workflow.py:191`).

How the offer reaches the customer is decided by the file type (`backend/app/modules/crm/routes/workflow.py:202`, `backend/app/modules/crm/routes/workflow.py:916`, `backend/app/modules/crm/routes/workflow.py:929`):

| Offer file | Quotation Word document | Quotation PDF |
|---|---|---|
| Uploaded `.docx`, or an older offer written in Word (no stored file) | Placed first; the commercial quotation follows on the next page in one editable Word file | An uploaded `.docx` is not merged into a PDF rendered from data (it "can't be rendered here"). An older Word offer is rendered to PDF and merged first. If a Word document of record exists the PDF is its rendering, which includes the offer |
| `.pdf` | Not merged; attached separately through the quotation's `technical-offer-file` route | Placed first, then the commercial quotation PDF, when the PDF is rendered fresh |

## 8. Older Technical Offer Request document

Before 2026-10-30 CRM generated a "Technical Offer Request" (TOR) document and emailed it to R&D. Since then no TOR document is created or sent. R&D works from the requirement in R&D › Requirements and from the client documents chosen in the send dialog (`backend/app/modules/crm/services/technical_offer.py:1`, `backend/app/modules/crm/routes/inquiries.py:498`). What remains in the code:

| Piece | What it does today | Source |
|---|---|---|
| `offer_number(module, record)` | Returns `TOR-<part after "INQ-" or "TND-">`. It is called only inside the same file, by `build_context` and by the Word adapter loader. The send flow passes `offer_number=None` and the send is known by its R&D revision code; the correction path reads the number from the stored send record, falling back to the revision code | `backend/app/modules/crm/services/technical_offer.py:35`, `backend/app/modules/crm/services/technical_offer.py:53`, `backend/app/modules/crm/services/technical_offer.py:99`, `backend/app/modules/crm/routes/inquiries.py:516`, `backend/app/modules/crm/routes/inquiries.py:526`, `backend/app/modules/crm/services/requirement_movement.py:349`, `backend/app/modules/crm/services/requirement_movement.py:356`, `backend/app/modules/crm/services/requirement_change.py:136` |
| `send_revision` | Counts the audit rows with action `SENT_ACTION` on entity type `<module>_tor` for the record; 1 for the first send | `backend/app/modules/crm/services/technical_offer.py:40` |
| `build_context` | Builds the requirement snapshot used when a requirement is sent or corrected, not a document. It carries organization (name, type, address, GST number, city, state), contact (name, designation, department, mobile, email), `raised_by`, `raised_at` ("%d %b %Y, %I:%M %p"). For an inquiry it adds the Product master name of the product (falling back to the typed text), the product specification, the additional items and the project details. For a tender it adds `project_details` from the tender authority, the product category, the tender name, the value as "<currency> <value with 2 decimals>" and `requirement_desc` from the reason for not participating | `backend/app/modules/crm/services/technical_offer.py:48`, `backend/app/modules/crm/routes/inquiries.py:493`, `backend/app/modules/crm/routes/tenders.py:434` |
| Word adapters `crm_tor_inquiry`, `crm_tor_tender` | Managed Word draft for drafts made before the change. View needs `crm:inquiries_tenders.send_tor:view`, create or edit needs `...send_tor:create`. The document revision is the send revision. Stored in SharePoint folder `CRM-TechnicalOffers` / the record's number | `backend/app/modules/crm/services/technical_offer.py:27`, `backend/app/modules/crm/services/technical_offer.py:89`, `backend/app/modules/crm/services/technical_offer.py:111` |
| `DOC_CATEGORY` | The text "Technical Offer Request" is a reserved internal document category: a user cannot create a category of that name | `backend/app/modules/crm/services/technical_offer.py:32`, `backend/app/modules/crm/routes/document_categories.py:22` |
| `build_technical_offer_docx` | Builds the Word document (section 8.1) | `backend/app/modules/crm/reports/technical_offer_docx.py:197` |
| `build_technical_offer_pdf` | Builds the same content as a PDF. No caller in `backend/app` was found | `backend/app/modules/crm/reports/technical_offer_pdf.py:81` (observation 1) |
| Viewer page | `/dashboard/crm/technical-offer/[id]` | section 8.2 |

The helper functions of `technical_offer_docx.py` (cropped letterhead images, `add_footer_banner`) are also imported by the ERP letter builder and by `utils/docx_letterhead.py` (`backend/app/modules/erp/reports/letter.py:28`, `backend/app/utils/docx_letterhead.py:17`).

### 8.1 Contents of the older Word and PDF document

The Word builder prints a title "TECHNICAL OFFER", the product (else the category, else the record number), "For <customer>", and a line "TOR No. <number>   ·   Inquiry No. <number>" (the label becomes "Tender No. " for a tender number and "Ref. " otherwise). The comment states that R&D gets only what bears on the technical answer: GST, postal address, the customer's contact person, commercial terms and the removed inquiry fields (quantity, delivery, inspection, warranty) stay in CRM (`backend/app/modules/crm/reports/technical_offer_docx.py:225`, `backend/app/modules/crm/reports/technical_offer_docx.py:251`, `backend/app/modules/crm/reports/technical_offer_docx.py:261`). Numbered sections:

| Section (Word) | Content | Source |
|---|---|---|
| 1. Customer & Application | Table Field/Value: Customer, Customer Type, and Region (city and state) when present | `backend/app/modules/crm/reports/technical_offer_docx.py:266` |
| 2. Products & Technical Specification | One table per product with the product name (numbered "1. name" when more than one) and its specification text, else "Specification not provided." | `backend/app/modules/crm/reports/technical_offer_docx.py:275` |
| Requirement Summary | Tenders only, when `requirement_desc` exists | `backend/app/modules/crm/reports/technical_offer_docx.py:286` |
| Project Background | `project_details` or "Not provided." | `backend/app/modules/crm/reports/technical_offer_docx.py:291` |
| Document Control | Document Title "Technical Offer – <product>", Customer, Revision "00", Issue Date (the date part of `raised_at`), Status "Technical Offer Request" | `backend/app/modules/crm/reports/technical_offer_docx.py:296` |
| Footer lines | An optional "Reference documents already on file: <link>", the bold line "Please quote Technical Offer No. <number> in your technical offer for tracking.", "End of Technical Offer", and "Raised by <name> on <time>." | `backend/app/modules/crm/reports/technical_offer_docx.py:307`, `backend/app/modules/crm/reports/technical_offer_docx.py:320`, `backend/app/modules/crm/reports/technical_offer_docx.py:332`, `backend/app/modules/crm/reports/technical_offer_docx.py:340` |

The Word page has margins of 0.6 inch left and right, 1.05 inch top and 0.75 inch bottom, the font Calibri, the header banner (`logo.JPG`, cropped) anchored to the page, and the footer banner (`logo-1.JPG`) inline (`backend/app/modules/crm/reports/technical_offer_docx.py:211`, `backend/app/modules/crm/reports/technical_offer_docx.py:215`, `backend/app/modules/crm/reports/technical_offer_docx.py:133`). The PDF builder uses sections "Customer Organization Details" (with GST Number and Address), "Contact Person", "Requirement Overview" (Category, Product, Inspection), "Technical Specification", "Requirement Description", "Project Background", "Document Control" and the same closing lines. It numbers sections by a running counter so an empty section leaves no gap, and it prints its text one paragraph per line so numbering and indentation survive. Its heading line reads "Offer No. <number>  ·  Ref. <record number>" (`backend/app/modules/crm/reports/technical_offer_pdf.py:99`, `backend/app/modules/crm/reports/technical_offer_pdf.py:107`, `backend/app/modules/crm/reports/technical_offer_pdf.py:110`, `backend/app/modules/crm/reports/technical_offer_pdf.py:127`, `backend/app/modules/crm/reports/technical_offer_pdf.py:141`, `backend/app/modules/crm/reports/technical_offer_pdf.py:58`). The PDF module reuses the quotation PDF's letterhead and fonts (`backend/app/modules/crm/reports/technical_offer_pdf.py:25`).

### 8.2 The viewer page

The page `/dashboard/crm/technical-offer/[id]` is titled "Technical Offer Request". It reads a signed record link, requests the CRM document content by id, and shows a PDF in an embedded frame, with a "Download document" link; for a non-PDF file only the link shows. Errors are "You do not have access to this document." for a 403 and "This document could not be loaded — it may have been removed." otherwise. The page is protected only by sign-in on the browser side, deliberately not by the CRM app grant, because recipients in R&D may not hold the CRM app. The server decides the real boundary (`frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx:12`, `frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx:19`, `frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx:38`, `frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx:53`).

The server rule for such a document (flagged `shared_via_tor`): an administrator passes; any other user needs the CRM or the R&D app, and then, for CRM, view of the document's tab and the parent record in the data scope, or for R&D access to the requirement. Otherwise 403 "This document was shared with R&D through a Technical Offer Request — opening it needs the CRM or R&D app. Ask an admin to grant one of them, or ask the sender to share it with you." (`backend/app/modules/crm/routes/documents.py:30`, `backend/app/modules/crm/routes/documents.py:34`, `backend/app/modules/crm/routes/documents.py:39`, `backend/app/modules/crm/routes/documents.py:49`, `backend/app/modules/crm/routes/documents.py:57`). The content route is `GET /crm/documents/{document_id}/content` (`backend/app/modules/crm/routes/documents.py:320`). The viewer page has a guided tour entry (`frontend/src/lib/tour/modules/crm.ts:14`).

Since 2026-12-01 the flag `shared_via_tor` is also set by the one-click "Share with R&D" on any inquiry or tender file once the record was sent to R&D, so the rule above covers those files too (`backend/app/modules/crm/routes/documents.py:357`, `backend/app/modules/crm/routes/documents.py:385`). Files of a Technical Offer are not offered for that button: the sub-module `technical_offer` is reserved and the route answers 409 "<file> is already an R&D file — R&D has it." (`backend/app/modules/crm/routes/documents.py:72`, `backend/app/modules/crm/routes/documents.py:375`, `backend/app/modules/crm/routes/documents.py:376`). In the other direction R&D can show an offer file to BD with "Share with BD" (`technical_offer` is one of the R&D-side sub-modules that may be shared); the file then also appears under Documents > Internal Documents of the record in CRM, in addition to the Technical Offers tab (`backend/app/modules/rnd/routes/requirement_work.py:498`, `backend/app/modules/rnd/routes/requirement_work.py:514`, `backend/app/modules/rnd/routes/requirement_work.py:506`). Details are in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) section 10.1.

## 9. Notifications of the offer flow

| Event | Kind | Audience | Default channels | Source |
|---|---|---|---|---|
| `rnd_technical_offer_submitted` ("Technical Offer needs release") | direct, approval | The R&D head(s) | bell, Teams | `backend/app/core/events/direct_rnd_crm_projects.py:152` |
| `rnd_technical_offer_released` ("Technical Offer released") | direct | The person who uploaded the offer, and the BD owner of the inquiry or tender | bell (the default of a direct registration) | `backend/app/core/events/direct_rnd_crm_projects.py:158`, `backend/app/core/notification_events.py:75` |
| `rnd_technical_offer_returned` ("Your Technical Offer was returned") | direct, info | The person who uploaded the offer | bell | `backend/app/core/events/direct_rnd_crm_projects.py:357` |
| `technical_offer_released` ("Technical Offer sent to the BD team") | role event | Roles with `rnd` `requirements` `technical_offers` `view` | registration default | `backend/app/core/events/rnd.py:43` |

# Part B. Minutes of Meeting (MoM)

## 10. What the MoM is

The MoM is a Word or PDF document that lists a meeting: client, subject, date, who was present from Premnath and from the client, and a table of observation, action plan, responsibility and target date. It is built from follow-ups logged on an inquiry, a tender or an organization (`backend/app/modules/crm/reports/mom_docx.py:1`). There are three ways to produce it.

| Way | Where | Output | Source |
|---|---|---|---|
| Meeting MoM export | Follow Ups tab of an inquiry or a tender, button "Export Meeting MOM" | One Word or PDF document from the follow-ups the user picks, with subject, date and attendees chosen in a dialog | `frontend/src/components/crm/InquiryDetailPanel.tsx:1579`, `frontend/src/components/crm/MomExportDialog.tsx:107` |
| One-click follow-up MoM | Each follow-up row, button "Export MoM" | One Word file for that follow-up. If a Word MoM of record exists for its current content, that file is returned | `frontend/src/components/crm/InquiryDetailPanel.tsx:1656`, `backend/app/modules/crm/routes/activities.py:396` |
| Editable Word MoM of a follow-up | Follow-up view dialog, section "Minutes of Meeting" | Managed Word document `crm_activity_mom`, editable in Word | `frontend/src/components/crm/ActivityViewDialog.tsx:45`, `backend/app/modules/crm/routes/activities.py:421` |

The CRM exports route file has no MoM route; the MoM routes live in the inquiry, tender and activity routers (`backend/app/modules/crm/routes/inquiries.py:785`, `backend/app/modules/crm/routes/tenders.py:643`, `backend/app/modules/crm/routes/activities.py:396`).

## 11. Routes and permissions

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `POST /crm/inquiries/{inquiry_id}/mom-docx` | `crm:inquiries_tenders.followups:print` | Meeting MoM as Word | `backend/app/modules/crm/routes/inquiries.py:785`, `backend/app/modules/crm/routes/inquiries.py:790` |
| `POST /crm/inquiries/{inquiry_id}/mom-pdf` | `followups:print` | Meeting MoM as PDF | `backend/app/modules/crm/routes/inquiries.py:809`, `backend/app/modules/crm/routes/inquiries.py:814` |
| `POST /crm/tenders/{tender_id}/mom-docx` | `followups:print` | Meeting MoM as Word | `backend/app/modules/crm/routes/tenders.py:643`, `backend/app/modules/crm/routes/tenders.py:648` |
| `POST /crm/tenders/{tender_id}/mom-pdf` | `followups:print` | Meeting MoM as PDF | `backend/app/modules/crm/routes/tenders.py:665`, `backend/app/modules/crm/routes/tenders.py:670` |
| `POST /crm/activities/{activity_id}/mom-docx` | CRM app access, then `followups:print` for an inquiry or tender follow-up or Organizations View for an organization follow-up | One-click Word MoM of one follow-up | `backend/app/modules/crm/routes/activities.py:396`, `backend/app/modules/crm/routes/activities.py:410` |
| `GET /crm/activities/team-members` | CRM app access | Lookup of internal users for the attendee picker (a lookup route; the dialog itself uses the users directory) | `backend/app/modules/crm/routes/activities.py:43`, `frontend/src/components/crm/MomExportDialog.tsx:69` |
| `/managed-documents/crm_activity_mom/{id}` and sub-paths | follow-up View to read, follow-up Edit to create, edit or upload | Editable Word MoM | `backend/app/modules/crm/routes/activities.py:442`, `backend/app/modules/crm/routes/activities.py:421` |

The feature Follow-ups has the actions view, create, edit, delete and print. Print inherits the tab Print action; its description reads that it covers "export Meeting MoMs" (`backend/app/core/features/crm.py:46`, `backend/app/core/features/crm.py:47`, `backend/app/core/features/crm.py:48`). The buttons "Export Meeting MOM" and "Export MoM" show with `followups:print` (`frontend/src/components/crm/InquiryDetailPanel.tsx:1579`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1656`). The tender screen has the same two buttons (`frontend/src/components/crm/TenderDetailPanel.tsx:651`).

Data scope: the meeting export loads the parent not deleted and runs the scope check `ensure_in_scope`. It does not require the Edit scope; printing is a read action (`backend/app/modules/crm/routes/inquiries.py:729`, `backend/app/modules/crm/routes/inquiries.py:733`). The one-click route checks the follow-up's own scope (`backend/app/modules/crm/routes/activities.py:408`). The Word MoM of record needs, to create, edit or upload, the follow-up Edit tick and the Edit scope of the follow-up (default: its creator and the person it is assigned to) (`backend/app/modules/crm/routes/activities.py:426`, `backend/app/modules/crm/routes/activities.py:430`, `backend/app/modules/crm/routes/activities.py:37`).

## 12. The meeting export

### 12.1 The dialog

The one-click route answers 404 "Activity not found" for a missing or deleted follow-up (`backend/app/modules/crm/routes/activities.py:405`).

`MomExportDialog` is a popup "Export Meeting MOM" with the subtitle "One Minutes of Meeting from the follow-ups you pick" followed by the customer name. It is mounted only while open, so each opening starts blank (`frontend/src/components/crm/MomExportDialog.tsx:50`, `frontend/src/components/crm/MomExportDialog.tsx:107`).

| Field | Behaviour | Source |
|---|---|---|
| Subject (required) | Free text. Placeholder "e.g. Technical discussion on signalling requirement". Empty gives the error "Enter the meeting subject — it is the title of the MOM document." | `frontend/src/components/crm/MomExportDialog.tsx:77`, `frontend/src/components/crm/MomExportDialog.tsx:123` |
| Meeting Date | Date field, default today's local date | `frontend/src/components/crm/MomExportDialog.tsx:58`, `frontend/src/components/crm/MomExportDialog.tsx:127` |
| PEW Attendees | Chips of all users from the user directory; toggle with a check mark. Empty text "No users found." | `frontend/src/components/crm/MomExportDialog.tsx:69`, `frontend/src/components/crm/MomExportDialog.tsx:134` |
| Client Attendees | Chips of the contacts of the customer organization. Empty text "No contacts saved for this customer organization yet." | `frontend/src/components/crm/MomExportDialog.tsx:68`, `frontend/src/components/crm/MomExportDialog.tsx:143` |
| Follow-ups to Include | A tick list of the follow-ups of the record, all ticked at the start. Empty text "No follow-ups logged yet." Each row shows the subject, else the activity type, else "Follow-up #<id>", and the created date | `frontend/src/components/crm/MomExportDialog.tsx:63`, `frontend/src/components/crm/MomExportDialog.tsx:151` |
| Buttons | "Close", "Export PDF", "Export Word (.docx)". While exporting the label is "Exporting…". On error the text is the server error or "MOM Word export failed." or "MOM PDF export failed." | `frontend/src/components/crm/MomExportDialog.tsx:109`, `frontend/src/components/crm/MomExportDialog.tsx:99` |

The download name in the browser is `MOM_<customer>_<yyyymmdd>.docx` or `.pdf`, with spaces in the customer name replaced by underscores and slashes by hyphens (`frontend/src/components/crm/MomExportDialog.tsx:92`, `frontend/src/components/crm/MomExportDialog.tsx:94`). The browser name falls back to "Meeting" when the customer name is missing, while the server falls back to "Inquiry" or "Tender" (`frontend/src/components/crm/MomExportDialog.tsx:92`). The dialog closes after a successful download (`frontend/src/components/crm/MomExportDialog.tsx:96`). The dialog is a plain export: nothing is stored in SharePoint and no managed document is created.

### 12.2 The request

`MomExportRequest` has `subject` (required text), `meeting_date` (required date), `pew_member_ids`, `client_contact_ids` and `activity_ids` (lists of ids, default empty) (`backend/app/modules/crm/schemas/activity.py:188`).

### 12.3 Building the document context

`_build_mom_ctx` is implemented separately for inquiries and for tenders, with the same logic (`backend/app/modules/crm/routes/inquiries.py:729`, `backend/app/modules/crm/routes/tenders.py:592`):

| Step | Rule | Source |
|---|---|---|
| Parent | Not deleted, else 404 "Inquiry not found" or "Tender not found". In the data scope | `backend/app/modules/crm/routes/inquiries.py:730`, `backend/app/modules/crm/routes/inquiries.py:733` |
| Follow-ups | Live follow-ups of the record, ordered by id ascending. When `activity_ids` is not empty only those ids; when it is empty, all of them | `backend/app/modules/crm/routes/inquiries.py:737`, `backend/app/modules/crm/routes/inquiries.py:740`, `backend/app/modules/crm/routes/inquiries.py:742` |
| PEW members | Users with the picked ids; name and designation printed | `backend/app/modules/crm/routes/inquiries.py:744`, `backend/app/modules/crm/routes/inquiries.py:778` |
| Client members | Only contacts of this record's own organization; a picked contact of another organization, or a deleted one, gives 422 "A picked client contact doesn't belong to this inquiry's customer organization (or was deleted) — reopen the MoM dialog and pick the contacts again." (for a tender "this tender's customer organization") | `backend/app/modules/crm/routes/inquiries.py:748`, `backend/app/modules/crm/routes/inquiries.py:752`, `backend/app/modules/crm/routes/tenders.py:616` |
| Rows | Per follow-up: if it has `mom_items`, one row per item (observation, action plan, responsibility or else the record's BD owner, target date text). Otherwise `mom_rows_from_activity` using the record's BD owner as responsibility and the next follow-up date as target in `dd.mm.yyyy` | `backend/app/modules/crm/routes/inquiries.py:760`, `backend/app/modules/crm/routes/inquiries.py:771` |
| Header | Customer name, `payload.subject`, meeting date as `dd.mm.yyyy` | `backend/app/modules/crm/routes/inquiries.py:774` |

`mom_rows_from_activity` (`backend/app/modules/crm/reports/mom_docx.py:53`): the observation (the follow-up's remarks) and the action plan are rich text. If either holds a numbered or bulleted list with more than one point, one row is made per point, pairing observation and action plan by position; a missing counterpart is left empty. Otherwise one row is made with both fields as plain text (tags removed, entities decoded). Responsibility and target are copied to every row. `strip_html` removes tags with a pattern, inserting no separator, and decodes entities, so `<p>Check wiring</p><p>Share drawing</p>` becomes "Check wiringShare drawing" when the field has no list (observation 13); `list_items` takes the text of each list item in order (`backend/app/modules/crm/reports/mom_docx.py:36`, `backend/app/modules/crm/reports/mom_docx.py:44`).

The `mom_items` model: a follow-up may carry an ordered JSON list of `{observation, action_plan, responsibility, target_date}` rows, so one follow-up can hold a whole multi-row MoM. The target date is free text, not a strict date (`backend/app/modules/crm/models/activity.py:29`, `backend/app/modules/crm/models/activity.py:32`, `backend/app/modules/crm/schemas/activity.py:113`, `backend/app/modules/crm/schemas/activity.py:119`). The follow-up create and update schemas accept `mom_items`. The follow-up form does not set it; the screen only displays it on the follow-up row when present (`backend/app/modules/crm/schemas/activity.py:137`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1627`).

The Word file name for a meeting export is `MOM_<customer>_<yyyymmdd>.docx` (`.pdf` for the PDF), the customer name having spaces turned into underscores and slashes into hyphens, with "Inquiry" or "Tender" in place of the customer name when the organization is missing (`backend/app/modules/crm/routes/inquiries.py:800`, `backend/app/modules/crm/routes/inquiries.py:801`, `backend/app/modules/crm/routes/tenders.py:656`).

## 13. The one-click follow-up MoM and the Word MoM of record

`_activity_mom_docx` builds the MoM of a single follow-up from what is saved on it (`backend/app/modules/crm/routes/activities.py:374`):

| Field | Value | Source |
|---|---|---|
| Customer | The organization of the follow-up, else empty | `backend/app/modules/crm/routes/activities.py:377` |
| Subject | The follow-up's subject | `backend/app/modules/crm/routes/activities.py:385` |
| Meeting date | The follow-up's created date as `dd.mm.yyyy`, else empty | `backend/app/modules/crm/routes/activities.py:386` |
| PEW members | The `assigned_to` text, with no designation, when set | `backend/app/modules/crm/routes/activities.py:387` |
| Client members | The contacts in `contact_ids`, with name and designation | `backend/app/modules/crm/routes/activities.py:378`, `backend/app/modules/crm/routes/activities.py:388` |
| Rows | `mom_rows_from_activity(remarks, action_plan, assigned_to, next follow-up date as dd.mm.yyyy)` | `backend/app/modules/crm/routes/activities.py:389` |
| File name stem | `MOM_<customer with spaces to underscores, slashes to hyphens>_<yyyymmdd of creation, or "undated">` ("Activity" when there is no organization) | `backend/app/modules/crm/routes/activities.py:391`, `backend/app/modules/crm/routes/activities.py:392` |

The one-click route returns a Word file only. It first looks for a Word MoM of record for the follow-up's current `mom_revision`; if one exists (with any edits made in Word) it is returned, otherwise a fresh render is returned (`backend/app/modules/crm/routes/activities.py:402`, `backend/app/modules/crm/routes/activities.py:412`, `backend/app/modules/main/services/managed_documents.py:100`).

`mom_revision` rises by 1 whenever a follow-up update changes one of the printed fields `subject`, `org_id`, `assigned_to`, `contact_ids`, `remarks`, `action_plan`, `next_followup`. A status change alone does not (`backend/app/modules/crm/routes/activities.py:32`, `backend/app/modules/crm/routes/activities.py:34`, `backend/app/modules/crm/routes/activities.py:224`, `backend/app/modules/crm/routes/activities.py:229`). A Word MoM made for an older revision is therefore flagged out of date and is no longer returned as the document of record (`backend/app/modules/crm/models/activity.py:33`, `backend/app/modules/main/services/managed_documents.py:87`).

The managed document of a follow-up (`crm_activity_mom`) (`backend/app/modules/crm/routes/activities.py:421`):

| Rule | Source |
|---|---|
| The follow-up exists and is live: 404 "Follow-up not found — it may have been deleted. Refresh the page." | `backend/app/modules/crm/routes/activities.py:424` |
| In the follow-up's scope | `backend/app/modules/crm/routes/activities.py:425` |
| Read needs Follow-ups View (Organizations View for an organization follow-up); create or edit needs Follow-ups Edit (Organizations Edit) and the follow-up's Edit scope | `backend/app/modules/crm/routes/activities.py:426`, `backend/app/modules/crm/routes/activities.py:429`, `backend/app/modules/crm/routes/activities.py:431` |
| Title "MoM — <subject> (<dd-mm-yyyy>)", SharePoint folder `CRM-MoM` / the follow-up's number, file name stem the one-click stem plus the follow-up id | `backend/app/modules/crm/routes/activities.py:435`, `backend/app/modules/crm/routes/activities.py:436`, `backend/app/modules/crm/routes/activities.py:437` |
| The first version is the one-click Word render | `backend/app/modules/crm/routes/activities.py:438` |

The dialog panel `ManagedDocumentPanel` shows the document; it can modify only when the user holds the follow-up Edit tick (organization follow-ups: Organizations Edit) and the follow-up is inside the user's Edit scope (`frontend/src/components/crm/ActivityViewDialog.tsx:19`, `frontend/src/components/crm/ActivityViewDialog.tsx:21`). There is no status lock on the MoM: it can be re-made at any time.

## 14. Contents of the MoM document

### 14.1 Word

`build_mom_docx` makes a landscape page of 11 by 8.5 inches in a single table of five columns, font Calibri 10 pt, with zero paragraph spacing (`backend/app/modules/crm/reports/mom_docx.py:223`, `backend/app/modules/crm/reports/mom_docx.py:235`, `backend/app/modules/crm/reports/mom_docx.py:244`). Column widths in twips are 688, 6617, 2801, 2201 and 1282 (`backend/app/modules/crm/reports/mom_docx.py:80`). The rows:

| Row | Content | Source |
|---|---|---|
| 1 to 4 | Left block, three columns merged: the logo mark `premnath_logo_mark.png` floated behind the text and the company name "Premnath Engineering Works" at 14.5 pt bold. Right block: "Format No :" "F/HRD/4"; "Effective Date :" "01.02.2025"; "Rev. No :" "00"; "Rev Date :" "00" | `backend/app/modules/crm/reports/mom_docx.py:271`, `backend/app/modules/crm/reports/mom_docx.py:285`, `backend/app/modules/crm/reports/mom_docx.py:288` |
| 5 | Black banner with white text "MINUTES OF MEETING" at 18 pt | `backend/app/modules/crm/reports/mom_docx.py:298` |
| 6 | Thin spacer | `backend/app/modules/crm/reports/mom_docx.py:306` |
| 7 | "CLIENT: <customer or ->" | `backend/app/modules/crm/reports/mom_docx.py:316` |
| 8 | "SUBJECT : <subject or ->" and "DATE: <date or ->" | `backend/app/modules/crm/reports/mom_docx.py:321` |
| 9 | "PEW MEMBER PRESENT:-" and "CLIENT MEMBERS PRESENT -", each followed by one line per person, "<name> (<designation>)" or "-" when none | `backend/app/modules/crm/reports/mom_docx.py:328`, `backend/app/modules/crm/reports/mom_docx.py:207` |
| 10 | Column headers "S NO", "OBSERVATION", "ACTION PLAN", "RESPONSIBILITY", "TARGET DATE" (two lines) | `backend/app/modules/crm/reports/mom_docx.py:337` |
| 11 and after | One row per MoM row: number, observation, action plan, responsibility, target; an empty value prints "-" | `backend/app/modules/crm/reports/mom_docx.py:351`, `backend/app/modules/crm/reports/mom_docx.py:359` |

The letterhead block follows a signed-off paper form of format number F/HRD/4; the structure and low-level helpers mirror a recreation of that form (`backend/app/modules/crm/reports/mom_docx.py:3`). The format number, effective date, revision number and revision date are fixed texts in the code and are not read from a setting.

### 14.2 PDF

`build_mom_pdf` builds the same layout with reportlab, so no Word to PDF conversion step is needed. Page: landscape 11 by 8.5 inches, margins 0.2 inch top and bottom, 0.5 inch left and 0.75 inch right. Column widths in inches are 0.49, 4.72, 2.00, 1.57 and 0.92. The fonts are Helvetica and Helvetica-Bold (`backend/app/modules/crm/reports/mom_pdf.py:36`, `backend/app/modules/crm/reports/mom_pdf.py:62`, `backend/app/modules/crm/reports/mom_pdf.py:63`, `backend/app/modules/crm/reports/mom_pdf.py:30`). Differences from the Word file:

| Item | PDF | Source |
|---|---|---|
| Letterhead | Logo image 0.9 by 0.34 inch beside the company name inside the merged cell; the same four format lines | `backend/app/modules/crm/reports/mom_pdf.py:96`, `backend/app/modules/crm/reports/mom_pdf.py:112` |
| Sentence case | The subject, the observation and the action plan are converted to sentence case (the first letter of each sentence is capitalised); the Word file prints them as written | `backend/app/modules/crm/reports/mom_pdf.py:155`, `backend/app/modules/crm/reports/mom_pdf.py:187`, `backend/app/modules/crm/reports/mom_pdf.py:188` |
| Table | The header row repeats on each page | `backend/app/modules/crm/reports/mom_pdf.py:193` |
| Escaping | Every user value is XML-escaped before it reaches the paragraph engine, and the module refuses remote resources. A test asserts that markup in user text neither fails the build nor makes ReportLab fetch an image | `backend/app/modules/crm/reports/mom_pdf.py:26`, `backend/app/modules/crm/reports/mom_pdf.py:71`, `backend/app/tests/test_security_phase3_input.py:70` |
| Attendee labels | Same "<name> (<designation>)" text, "-" when none | `backend/app/modules/crm/reports/mom_pdf.py:39` |

## 15. Rules and limits

| Rule | Detail | Source |
|---|---|---|
| Offer file types and size | Word `.docx` or PDF, 25 MB | `backend/app/modules/rnd/services/technical_offers.py:49`, `backend/app/modules/rnd/services/technical_offers.py:50` |
| Offer title | Required, at most 255 characters on the server (200 on the upload sheet) | `backend/app/modules/crm/routes/workflow.py:314`, `backend/app/modules/crm/routes/workflow.py:316` |
| Offer date | Required | `backend/app/modules/crm/routes/workflow.py:300` |
| Quotable offers | Only `released` and `superseded` | `backend/app/modules/crm/routes/workflow.py:227` |
| Maker and checker | The uploader of an R&D offer cannot release it (return has no such rule) | `backend/app/modules/rnd/routes/technical_offers.py:273` |
| BD offer delete | Refused while any quotation uses it | `backend/app/modules/crm/routes/workflow.py:378` |
| R&D offer delete | Only before release | `backend/app/modules/rnd/routes/technical_offers.py:235` |
| R&D upload | Only on an accepted requirement; no new revision while the latest is `submitted` | `backend/app/modules/rnd/routes/technical_offers.py:159`, `backend/app/modules/rnd/routes/technical_offers.py:172` |
| MoM subject | Required by the screen and by the request schema; no maximum length in the schema | `backend/app/modules/crm/schemas/activity.py:189`, `backend/app/modules/crm/schemas/activity.py:188` |
| MoM client contacts | Must belong to the customer organization of the record | `backend/app/modules/crm/routes/inquiries.py:752` |
| MoM export | Needs Follow-ups Print on an inquiry or tender | `backend/app/modules/crm/routes/inquiries.py:790` |
| MoM text fields | Remarks and action plan are cleaned by the follow-up's rich-text cleaner at save time | `backend/app/modules/crm/schemas/activity.py:12`, `backend/app/modules/crm/schemas/activity.py:90` |
| Document of record | A Word MoM matches only the `mom_revision` it was made for | `backend/app/modules/main/services/managed_documents.py:87` |

## 16. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| R&D requirement | Offers are uploaded against an accepted requirement; BD sees only released offers. See [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) | `backend/app/modules/rnd/routes/technical_offers.py:159` |
| R&D department heads | Heads release and return offers | `backend/app/modules/rnd/services/requirement_access.py:344` |
| CRM quotations | The picked offer; see [quotations.md](quotations.md) | `backend/app/modules/crm/routes/workflow.py:221` |
| CRM documents | An offer file is a CRM document with `related_sub_module` "technical_offer", category "Technical Offer"; R&D may also share it with BD (Internal Documents); see [document-library.md](document-library.md) | `backend/app/modules/rnd/services/technical_offers.py:157` |
| CRM follow-ups | MoM rows are built from follow-up remarks, action plan, assignee, next follow-up and contacts; see [activities-and-followups.md](activities-and-followups.md) | `backend/app/modules/crm/routes/activities.py:374` |
| Customer contacts | Client attendees are contacts of the record's organization; see [organizations-and-customer-master.md](organizations-and-customer-master.md) | `backend/app/modules/crm/routes/inquiries.py:748` |
| Users directory | PEW attendees are picked from the user directory | `frontend/src/components/crm/MomExportDialog.tsx:69` |
| SharePoint | Offer files, TOR drafts and Word MoMs are stored there | `backend/app/modules/rnd/services/technical_offers.py:156`, `backend/app/modules/main/services/managed_documents.py:110` |
| ERP letter and Word letterhead | Reuse the letterhead helpers of `technical_offer_docx.py` | `backend/app/modules/erp/reports/letter.py:28`, `backend/app/utils/docx_letterhead.py:17` |
| Finance | None found in the files documented here | not applicable |

## 17. Code observations

1. **`build_technical_offer_pdf` has no caller.** A search of `backend/app` finds the function defined in `technical_offer_pdf.py` and mentioned in a comment in `utils/email.py`; nothing calls it. The only live generator of the older Technical Offer Request document is the Word builder through the managed-document adapters (`backend/app/modules/crm/reports/technical_offer_pdf.py:81`, `backend/app/modules/crm/services/technical_offer.py:105`). The frontend has no reference to the entity types `crm_tor_inquiry` or `crm_tor_tender`, so no screen creates or opens that Word draft.
2. **The viewer page title and text are the old Technical Offer Request, not the offers of this document.** The route `/dashboard/crm/technical-offer/[id]` opens a CRM document by id; it does not show Technical Offer rows (`frontend/src/app/dashboard/crm/technical-offer/[id]/page.tsx:31`).
3. **The meeting export treats an empty `activity_ids` as "all follow-ups".** The dialog starts with every follow-up ticked, but if the user unticks all of them the request carries an empty list and the server exports every follow-up of the record (`backend/app/modules/crm/routes/inquiries.py:740`, `backend/app/modules/crm/routes/tenders.py:603`, `frontend/src/components/crm/MomExportDialog.tsx:63`).
4. **The one-click MoM ignores `mom_items`.** The meeting export expands `mom_items` into rows; the one-click and managed MoM of the same follow-up use only remarks and action plan (`backend/app/modules/crm/routes/inquiries.py:762`, `backend/app/modules/crm/routes/activities.py:389`). `mom_items` is also absent from the printed-field list that raises `mom_revision` (`backend/app/modules/crm/routes/activities.py:34`). The follow-up form does not set `mom_items`; only the API accepts it (`backend/app/modules/crm/schemas/activity.py:137`).
5. **Meeting date differs between the two MoM routes.** The meeting export prints the date typed in the dialog; the one-click MoM prints the follow-up's creation date (`backend/app/modules/crm/routes/inquiries.py:777`, `backend/app/modules/crm/routes/activities.py:386`).
6. **Word and PDF MoM differ in text case.** The PDF applies sentence case to subject, observation and action plan; the Word file prints the text as written (`backend/app/modules/crm/reports/mom_pdf.py:155`, `backend/app/modules/crm/reports/mom_docx.py:321`, `backend/app/modules/crm/reports/mom_docx.py:359`). The PDF also uses Helvetica where the Word file uses Calibri.
7. **Fixed form details.** "Format No : F/HRD/4", "Effective Date : 01.02.2025", "Rev. No : 00" and "Rev Date : 00" are literals in both builders (`backend/app/modules/crm/reports/mom_docx.py:288`, `backend/app/modules/crm/reports/mom_pdf.py:112`). The company name "Premnath Engineering Works" is also a literal (`backend/app/modules/crm/reports/mom_docx.py:285`).
8. **The offer list needs only tab access, while the file download needs the feature.** `GET .../technical-offers` is guarded by `require_tab_access("crm", "inquiries_tenders")`, which returns titles, numbers and the quotation numbers using each offer; the file route needs `technical_offer:view` (`backend/app/modules/crm/routes/workflow.py:257`, `backend/app/modules/crm/routes/workflow.py:398`). The tab itself shows only with the feature View tick (`frontend/src/components/crm/InquiryDetailPanel.tsx:67`).
9. **Two download checks for the same condition.** The inquiry download uses `_quotable_offer` (422 messages); the tender download repeats the checks inline with a 404 for a wrong record and 422 for an unreleased offer (`backend/app/modules/crm/routes/workflow.py:397`, `backend/app/modules/crm/routes/workflow.py:404`).
10. **A BD upload makes the earlier BD offer superseded even if no quotation was made on the new one.** Quotations can still pick the superseded offer (`backend/app/modules/crm/routes/workflow.py:332`).
11. **The older TOR number has no revision, only the send count.** `offer_number` is `TOR-<suffix>` without a revision, while `send_revision` counts sends. The Word document of an older draft is therefore keyed to the send revision, not to a TOR revision number (`backend/app/modules/crm/services/technical_offer.py:35`, `backend/app/modules/crm/services/technical_offer.py:101`).
12. **The uploader is the only one told about a return.** If `submitted_by_id` equals the head, no notice is sent; the return reason is otherwise shown on the offer (`backend/app/modules/rnd/routes/technical_offers.py:327`).
13. **Rich-text paragraphs run together in the MoM.** `strip_html` removes tags without a separator, so a field written as paragraphs rather than a list prints "Check wiringShare drawing" in one cell (`backend/app/modules/crm/reports/mom_docx.py:36`, `backend/app/modules/crm/reports/mom_docx.py:41`, `backend/app/modules/crm/reports/mom_docx.py:70`).

## 18. Not built or switched off

| Item | Evidence |
|---|---|
| Writing a Technical Offer in the portal, "Edit in Word" for offers, and the TOR picker | Removed 2026-10-30 (`backend/app/modules/rnd/routes/technical_offers.py:6`) |
| Creating or sending a Technical Offer Request document | No Technical Offer document is created or sent any more (`backend/app/modules/crm/services/technical_offer.py:4`) |
| Notification when BD uploads its own offer | None in `_upload_bd_offer` (`backend/app/modules/crm/routes/workflow.py:309`) |
| MoM numbering, approval or sign-off | None; the MoM has no number, status or approval in the code read |
| MoM stored copy for the meeting export | The meeting export is not stored; only the per-follow-up Word MoM is a managed document |
| Editing `mom_items` on screen | No form control found (`frontend/src/components/crm/InquiryDetailPanel.tsx:1627` only displays it) |
| Rendering an uploaded Word offer into a PDF | A Word offer cannot be rendered when the quotation PDF is built fresh (`backend/app/modules/crm/routes/workflow.py:823`) |

## Open questions

1. Are any `crm_tor_inquiry` or `crm_tor_tender` Word drafts still open in production? The adapters remain registered (`backend/app/modules/crm/services/technical_offer.py:110`) but the screens do not create them. Checked: all callers in `backend` and `frontend/src`; live data not checked.
2. Is the viewer page `/dashboard/crm/technical-offer/[id]` still linked from any email or screen? Checked: no reference to the path in `frontend/src` other than the tour entry and in the code that builds links; the sent emails were not checked.
3. Should an empty `activity_ids` list export no follow-ups instead of all (observation 3)? Checked: both routes and the dialog.
4. Should the MoM carry a controlled format number and revision from settings rather than fixed literals (observation 7)? Checked: both builders.
5. Who is the live R&D head and who holds the Technical Offer team Create tick? The release check needs a second person when the head uploads (`backend/app/modules/rnd/routes/technical_offers.py:273`). The live state was not checked.
6. Should paragraph breaks be kept when the MoM turns rich text into plain text (observation 13)? Checked: `strip_html` and `mom_rows_from_activity`.
