---
doc_id: ERP-MOD-CRM-007
title: CRM - Pipeline stages and workflow
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business development users, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/workflow.py, backend/app/modules/crm/schemas/workflow.py, backend/app/modules/crm/services/stage_guard.py, backend/app/modules/crm/services/cascade.py, backend/app/modules/crm/services/won.py, backend/app/modules/crm/services/opportunity.py, backend/app/modules/crm/services/quotation_parent.py, backend/app/modules/crm/services/quotation_status.py, backend/app/modules/crm/models/stage_log.py, backend/app/modules/crm/routes/inquiries.py, backend/app/modules/crm/routes/tenders.py, backend/app/modules/crm/routes/organizations.py, backend/app/modules/crm/access.py, backend/app/core/data_scope.py, backend/app/core/features/crm.py, backend/app/core/permissions.py, frontend/src/components/crm/ui.tsx, frontend/src/components/crm/constants.ts, frontend/src/components/crm/InquiryDetailPanel.tsx, frontend/src/components/crm/TenderDetailPanel.tsx
---

# CRM - Pipeline stages and workflow

This document collects the rules that move an inquiry or a tender through the pipeline: the stage and status values, the guards on a stage move, moving a stage back with a reason, the stage log and the other history stores, and the cascades between an inquiry or tender and its quotations, follow-ups, documents, the R&D requirement and linked records. It also states, from the code, which approvals exist on the pipeline (none on the records themselves). The fields, screens and numbering of each record are in [inquiries.md](inquiries.md) and [tenders.md](tenders.md). The R&D hand-off is in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md). The quotation status flow and its approval are in [quotations.md](quotations.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

The pipeline is the Customer > BD part of the core flow: a record starts as a lead or a published tender, goes through qualification, optional R&D review and the quotation, and ends as ordered or not ordered. CRM owns the pre-sales stages only; the code comment states that post-order stages (Project, Manufacturing, Dispatch and so on) belong to other modules and were trimmed from the CRM list (`backend/app/modules/crm/routes/inquiries.py:60`).

## 2. What `routes/workflow.py` contains

The file named `workflow.py` is not the stage logic. Its router has the prefix `/crm` and tag "CRM - Workflow", and it holds the quotation, technical offer and R&D-requirement-read routes of both parents (`backend/app/modules/crm/routes/workflow.py:39`). The stage routes are in `routes/inquiries.py` and `routes/tenders.py`. The schemas file `schemas/workflow.py` holds the quotation payloads and the stage log response.

| Group in `workflow.py` | Lines | Described in |
|---|---|---|
| Quotation product lookup, price lookup, quotation price guard | `backend/app/modules/crm/routes/workflow.py:132`, `backend/app/modules/crm/routes/workflow.py:161`, `backend/app/modules/crm/routes/workflow.py:171` | [quotations.md](quotations.md) |
| Technical offers (list, upload, delete, file download) | `backend/app/modules/crm/routes/workflow.py:187`, `backend/app/modules/crm/routes/workflow.py:256`, `backend/app/modules/crm/routes/workflow.py:346`, `backend/app/modules/crm/routes/workflow.py:368` | [technical-offers-and-mom.md](technical-offers-and-mom.md) |
| `GET /crm/inquiries/{id}/rnd-requirement` and the tender twin | `backend/app/modules/crm/routes/workflow.py:269`, `backend/app/modules/crm/routes/workflow.py:288` | [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md) |
| Quotations (list, create, revise, revisions, PDF, delete) for an inquiry or a tender | `backend/app/modules/crm/routes/workflow.py:417`, `backend/app/modules/crm/routes/workflow.py:502`, `backend/app/modules/crm/routes/workflow.py:589`, `backend/app/modules/crm/routes/workflow.py:712`, `backend/app/modules/crm/routes/workflow.py:811`, `backend/app/modules/crm/routes/workflow.py:846` | [quotations.md](quotations.md) |
| Quotation as an editable Word document | `backend/app/modules/crm/routes/workflow.py:877` | [quotations.md](quotations.md) |

The schema `StageLogResponse` (fields `id`, `related_module`, `related_id`, `universal_id`, `stage`, `entered_by_id`, `entered_by_name`, `notes`, `created_at`) is the only stage-related model in `schemas/workflow.py` (`backend/app/modules/crm/schemas/workflow.py:187`).

## 3. Stage and status values

### 3.1 Inquiry

| Kind | Values (in order) | Source |
|---|---|---|
| Stage | `Requirement Received`, `Requirement Qualified`, `Quotation Sent`, `Negotiation`, `Order Received`, `Closed – Not Ordered` | `backend/app/modules/crm/routes/inquiries.py:63` |
| Status | `Lead`, `Requirement Received`, `R&D / Technical Review`, `Qualified Inquiry`, `Quotation Sent`, `Order Received`, `Closed - Ordered`, `Closed - Not Ordered` | `backend/app/modules/crm/models/inquiry.py:15` |

The inquiry stage follows the status through a fixed map (`STATUS_STAGE`); it is no longer shown or picked in CRM (`backend/app/modules/crm/routes/inquiries.py:72`, `backend/app/modules/crm/routes/inquiries.py:74`). The map and the won/lost rules are in [inquiries.md](inquiries.md) sections 4.2 to 4.4. No status maps to the stage `Negotiation`; the frontend list keeps it (`frontend/src/components/crm/constants.ts:161`). The inquiry page has no stage bar (`frontend/src/components/crm/InquiryDetailPanel.tsx:250`).

### 3.2 Tender

| Kind | Values (in order) | Source |
|---|---|---|
| Stage (server list and screen list differ) | Server: `Tender Published`, `Documents Downloaded`, `Participate Decision`, `Design Started`, `Costing Completed`, `Technical Offer Prepared`, `Commercial Offer Prepared`, `Management Approval`, `Bid Submitted`, `Technical Qualified`, `Financial Opened`, `Awarded / Lost`. Screen: `Tender Published`, `Documents Downloaded`, `Participate Decision`, `Bid Submitted`, `Technical Qualified`, `Financial Opened`, `Awarded / Lost` | `backend/app/modules/crm/routes/tenders.py:54`, `frontend/src/components/crm/constants.ts:170` |
| Status | `Waiting for Future Tender`, `Tender Published`, `Tender Participation`, `Tender Submitted`, `LOA / Order Received`, `Closed – Ordered`, `Closed – Not Ordered`, `Tender Cancelled` | `backend/app/modules/crm/models/tender.py:15` |

The tender stage is independent of the tender status (`backend/app/modules/crm/schemas/tender.py:18`). The stage bar is drawn on the tender page only (`frontend/src/components/crm/TenderDetailPanel.tsx:226`). See [tenders.md](tenders.md) section 4.

### 3.3 Quotation (context only)

A quotation has its own document status in `crm_quotations.status`: `draft`, `submitted`, `approved`, `sent`, `accepted`, `lost`, `expired`, with the display mirror `customer_response` (`backend/app/modules/crm/models/inquiry.py:164`, `backend/app/modules/crm/models/inquiry.py:168`). The values and transitions are in [quotations.md](quotations.md). They are separate from the inquiry or tender status (section 7.4).

### 3.4 The coded lists are checked on every write

A create or an update with a stage or status outside the list is refused with a 422; a value equal to the record's current value passes, so a record that holds a retired value stays editable (`backend/app/modules/crm/routes/inquiries.py:82`).

Exact message: "'<value>' is not a valid <label>. Pick one of: <list>." with the label "inquiry stage", "inquiry status", "tender stage" or "tender status" (`backend/app/modules/crm/routes/inquiries.py:91`, `backend/app/modules/crm/routes/inquiries.py:219`, `backend/app/modules/crm/routes/tenders.py:175`, `backend/app/modules/crm/routes/tenders.py:289`).

## 4. Guards on a stage move

A stage can change in four ways: an explicit `current_stage` in `PATCH`, the stage bar on the tender page (which sends that PATCH), the status-to-stage sync of an inquiry, and `POST .../stages`. The checks differ by path.

| Guard | Applies to | What it does | Source |
|---|---|---|---|
| Edit tick | `PATCH` | `crm:inquiries_tenders:edit` | `backend/app/modules/crm/routes/inquiries.py:305`, `backend/app/modules/crm/routes/tenders.py:264` |
| View scope | all | The record must be inside the user's view scope | `backend/app/modules/crm/routes/inquiries.py:310`, `backend/app/modules/crm/routes/tenders.py:269` |
| Edit scope | all | `ensure_can_change`: the record must be inside the user's Edit scope | `backend/app/modules/crm/routes/inquiries.py:311`, `backend/app/modules/crm/routes/inquiries.py:704`, `backend/app/modules/crm/routes/tenders.py:571` |
| Stage feature | `PATCH` with a changed stage, and `POST .../stages` | `crm:inquiries_tenders.stage:edit` ("Move pipeline stage") | `backend/app/modules/crm/routes/inquiries.py:347`, `backend/app/modules/crm/routes/inquiries.py:698`, `backend/app/modules/crm/routes/tenders.py:304`, `backend/app/modules/crm/routes/tenders.py:565` |
| Coded list | all | Section 3.4 | `backend/app/modules/crm/routes/inquiries.py:338` |
| Direction and reason | `PATCH` with an explicit stage, and `POST .../stages` | `check_stage_move` (section 5) | `backend/app/modules/crm/services/stage_guard.py:87` |
| Lost details | inquiry | A lost close needs a reason code, competitor name or remarks (see [inquiries.md](inquiries.md)) | `backend/app/modules/crm/routes/inquiries.py:356`, `backend/app/modules/crm/routes/inquiries.py:714` |
| R&D take-back | stage or status moving back | Takes the requirement back from R&D or refuses (section 7.3) | `backend/app/modules/crm/routes/inquiries.py:372`, `backend/app/modules/crm/routes/tenders.py:329` |
| Published-tender rule | tender status | See [tenders.md](tenders.md) section 4.2 | `backend/app/modules/crm/routes/tenders.py:103` |
| Role visibility | changed priority or status | The role must offer the value | `backend/app/modules/crm/routes/inquiries.py:342`, `backend/app/modules/crm/routes/tenders.py:292` |

Edit scope for the tender stage bar on screen: the bar is clickable only when `tenderChangeable(user, tender)` and `can_feature stage:edit` are both true (`frontend/src/components/crm/TenderDetailPanel.tsx:120`, `frontend/src/components/crm/TenderDetailPanel.tsx:233`). `tenderChangeable` uses the `can_change` flag the server returns on a detail read, and falls back to creator and BD-owner matching (`frontend/src/components/crm/changeRights.ts:41`).

The stage bar makes every stage other than the current one clickable (earlier ones too, because the tender page passes `allowBackward`). A user who may not change the record, or whose role lacks the stage feature, sees the bar without any clickable entry (`frontend/src/components/crm/ui.tsx:245`, `frontend/src/components/crm/TenderDetailPanel.tsx:226`).

### 4.1 What does not guard a stage

The stage PATCH needs the tab Edit tick as well as the stage feature, although the tender stage bar is shown clickable for `changeable && stage:edit`; a role with only the stage feature gets 403 (`backend/app/modules/crm/routes/tenders.py:264`, `frontend/src/components/crm/TenderDetailPanel.tsx:233`). For a tender in a stage the screen list does not know (for example `Design Started`) the screen cannot tell a move back from a move forward, shows the plain confirm and the server answers 422 "Moving this tender back from '<old>' to '<new>' needs a reason — enter why the stage is being reversed." (`frontend/src/components/crm/TenderDetailPanel.tsx:133`, `backend/app/modules/crm/services/stage_guard.py:98`). The mobile app also sends a tender's `current_stage` and `stage_reason` through the same PATCH (`mobile/lib/modules/crm/crm_inquiry_detail.dart:402`, `mobile/lib/modules/crm/crm_inquiry_detail.dart:408`).


| Item | Observation | Source |
|---|---|---|
| Order of forward moves | A stage may skip forward over any number of stages; only direction is checked | `backend/app/modules/crm/services/stage_guard.py:96` |
| Linked sales order | `ensure_no_live_order` and `ensure_not_with_sales` return nothing since the Sales retirement of 2026-10-30; a historic order no longer freezes stage, status or customer | `backend/app/modules/crm/services/stage_guard.py:14`, `backend/app/modules/crm/services/stage_guard.py:21` |
| Quotation state | An open, sent or accepted quotation does not block or force a stage | `backend/app/modules/crm/services/quotation_status.py:379` |
| A stage the list does not know | `check_stage_move` returns "not a move back" when either the old or the new stage is outside the list | `backend/app/modules/crm/services/stage_guard.py:94` |
| Status change of an inquiry | Needs only the Edit tick and Edit scope; it changes the stage without checking the stage feature | `backend/app/modules/crm/routes/inquiries.py:347`, `backend/app/modules/crm/routes/inquiries.py:364` |

## 5. Moving a stage back

The code comments record the owner decision of 2026-10-31: stages may move back; anyone allowed to change the stage may do it, with a written reason kept on the timeline (`backend/app/modules/crm/services/stage_guard.py:3`).

### 5.1 The rule

`check_stage_move(db, stages, old, new, user, reason, label, ...)` returns `True` when the move is permitted and backward (`backend/app/modules/crm/services/stage_guard.py:87`).

| Condition | Result | Source |
|---|---|---|
| `new == old` | Not a move; returns false | `backend/app/modules/crm/services/stage_guard.py:92` |
| Old or new stage is not in the coded list | Not a move; returns false (legacy value, nothing to compare) | `backend/app/modules/crm/services/stage_guard.py:94` |
| New index greater than old | Forward; returns false | `backend/app/modules/crm/services/stage_guard.py:96` |
| New index lower, reason empty or blank | 422 "Moving this <inquiry or tender> back from '<old>' to '<new>' needs a reason — enter why the stage is being reversed." | `backend/app/modules/crm/services/stage_guard.py:98` |
| New index lower, reason given | Backward move permitted; returns true | `backend/app/modules/crm/services/stage_guard.py:101` |

The comparison uses the position in the list of the record's own kind: the inquiry stages or the tender stages (`backend/app/modules/crm/routes/inquiries.py:351`, `backend/app/modules/crm/routes/tenders.py:308`). The reason is not length-checked.

### 5.2 Where the reason comes from

| Path | Reason source | Reaches the check | Source |
|---|---|---|---|
| Tender stage bar to an earlier stage | The "Move Stage Back" reason sheet; sent as `stage_reason` in the PATCH | Yes | `frontend/src/components/crm/TenderDetailPanel.tsx:358`, `frontend/src/components/crm/TenderDetailPanel.tsx:368`, `backend/app/modules/crm/routes/tenders.py:308` |
| Tender stage bar to a later stage | None needed; a confirm popup "Update Stage" | Yes (forward) | `frontend/src/components/crm/TenderDetailPanel.tsx:349` |
| `PATCH` with `current_stage` for an inquiry | `stage_reason` in the payload; no screen sends it | Yes | `backend/app/modules/crm/routes/inquiries.py:351`, `backend/app/modules/crm/schemas/inquiry.py:74` |
| `POST .../stages` | The `notes` field of the entry is used as the reason | Yes | `backend/app/modules/crm/routes/inquiries.py:707`, `backend/app/modules/crm/routes/tenders.py:574` |
| Inquiry status moved back (stage follows) | None asked. The stage is synchronised after the guard has run | No | `backend/app/modules/crm/routes/inquiries.py:364` |

The schema comment says `stage_reason` is "Only for an admin moving the stage back"; the check itself does not look at the role (`backend/app/modules/crm/schemas/inquiry.py:73`, `backend/app/modules/crm/schemas/tender.py:55`, `backend/app/modules/crm/services/stage_guard.py:98`).

### 5.3 What a move back writes

| Path | Stage log entry | Notes | Source |
|---|---|---|---|
| `PATCH`, moved back | stage "Stage moved back", note "Moved back to <stage> — reason: <reason trimmed>" | The bell helpers are called (types `inquiry_stage_updated`, `tender_stage_updated`) but deliver nothing (section 9) | `backend/app/modules/crm/routes/inquiries.py:401`, `backend/app/modules/crm/routes/tenders.py:341` |
| `PATCH`, moved forward | stage "Stage updated", note "Moved to <stage>" | Same notices | `backend/app/modules/crm/routes/inquiries.py:402`, `backend/app/modules/crm/routes/tenders.py:343` |
| `PATCH` that took the requirement back from R&D | an extra entry, stage "Taken back from R&D", note "<R&D reference> taken back from R&D" | Written before the stage entry | `backend/app/modules/crm/routes/inquiries.py:399`, `backend/app/modules/crm/services/requirement_movement.py:154` |
| `POST .../stages` | stage = the stage typed, note = `notes` as given | No notification; the stage is set on the record without changing the status; an inquiry's `closed_at` is re-stamped | `backend/app/modules/crm/routes/inquiries.py:716`, `backend/app/modules/crm/routes/inquiries.py:722`, `backend/app/modules/crm/routes/tenders.py:580` |
| Status moved back (inquiry) | stage "Stage updated", note "Moved to <stage>" when the mapped stage differs | Not labelled as a move back | `backend/app/modules/crm/routes/inquiries.py:402` |

## 6. The stage log and the other history stores

### 6.1 The stage log (`crm_stage_logs`)

| Column | Type | Meaning | Source |
|---|---|---|---|
| `id` | integer | Row id | `backend/app/modules/crm/models/stage_log.py:11` |
| `related_module` | text(30) | `inquiry` or `tender` | `backend/app/modules/crm/models/stage_log.py:12` |
| `related_id` | integer, indexed | The record id | `backend/app/modules/crm/models/stage_log.py:13` |
| `universal_id` | text(50) | The record number | `backend/app/modules/crm/models/stage_log.py:14` |
| `stage` | text(100) | A stage name, or a label such as "Inquiry created" | `backend/app/modules/crm/models/stage_log.py:15` |
| `entered_by_id`, `entered_by_name` | integer, text(150) | Who made the entry | `backend/app/modules/crm/models/stage_log.py:16` |
| `notes` | text | Free text | `backend/app/modules/crm/models/stage_log.py:18` |
| `created_at` | timestamp | When | `backend/app/modules/crm/models/stage_log.py:19` |

There is no foreign key on `related_id`: it is a bare pair with `related_module` (the same applies to follow-ups and documents) (`backend/app/modules/crm/services/cascade.py:1`).

The values written to the `stage` column:

| Value | Written by | Source |
|---|---|---|
| `Inquiry created` | Create inquiry | `backend/app/modules/crm/routes/inquiries.py:251` |
| `Tender created` | Create tender | `backend/app/modules/crm/routes/tenders.py:204` |
| `Stage updated`, `Stage moved back` | `PATCH` that changed the stage | `backend/app/modules/crm/routes/inquiries.py:402`, `backend/app/modules/crm/routes/tenders.py:342` |
| `Taken back from R&D` | A move back that took the requirement back | `backend/app/modules/crm/routes/inquiries.py:400`, `backend/app/modules/crm/routes/tenders.py:340` |
| any stage name | `POST .../stages` | `backend/app/modules/crm/routes/inquiries.py:716`, `backend/app/modules/crm/routes/tenders.py:580` |
| `Sales Order confirmed` | `mark_won` (no caller) | `backend/app/modules/crm/services/won.py:69` |

There is no update or delete of a stage log row in the code. The log is read oldest first by `GET /crm/inquiries/{id}/stages` and `GET /crm/tenders/{id}/stages`, each needing `crm:inquiries_tenders.timeline:view` and the record inside the view scope (`backend/app/modules/crm/routes/inquiries.py:678`, `backend/app/modules/crm/routes/tenders.py:545`). The timeline tab shows each entry as "Moved to stage: <stage>" with the note as detail; the inquiry timeline hides the entry "Inquiry created" (`frontend/src/components/crm/InquiryDetailPanel.tsx:1844`, `frontend/src/components/crm/InquiryDetailPanel.tsx:1848`).

### 6.2 The three history stores of a record

| Store | Table and key | What goes in | Read by | Source |
|---|---|---|---|---|
| Stage log | `crm_stage_logs` | Stage moves, creation, R&D take-back, sales order | Timeline tab, "Stage" badge | `backend/app/modules/crm/models/stage_log.py:8` |
| Info revisions | `audit_logs` with `entity_type` `inquiry_spec` or `tender_spec`, action `spec_revision`, old and new values as JSON | Every changed field of one save except the stage; the requirement-text change of "Change requirement" | Timeline "Info Update" entries and the Info tab revision selector | `backend/app/modules/crm/routes/inquiries.py:135`, `backend/app/modules/crm/routes/tenders.py:74` |
| Audit trail | `audit_logs` with `entity_type` `inquiry` or `tender` | `created`, `deleted`, R&D events, technical offer events, `sales_order_confirmed` | Timeline "Created", "Deleted", "Email Sent" and similar labels | `backend/app/modules/crm/routes/inquiries.py:131`, `backend/app/modules/crm/routes/tenders.py:65` |

The revision selector on the Info tab labels revisions `Rev-1`, `Rev-2`, ... in time order; the numbers are computed on read and are not stored (`backend/app/modules/crm/routes/inquiries.py:666`, `backend/app/modules/crm/routes/tenders.py:533`). The inquiry list of revisions can be limited to the three requirement fields (`backend/app/modules/crm/routes/inquiries.py:633`).

The timeline filters out audit rows with the action `updated` because every real edit now produces an info revision; only created, deleted and event rows remain (`frontend/src/components/crm/InquiryDetailPanel.tsx:1819`). The audit writers in the inquiry and tender routes use the actions `created` and `deleted` only (`backend/app/modules/crm/routes/inquiries.py:258`, `backend/app/modules/crm/routes/inquiries.py:440`, `backend/app/modules/crm/routes/tenders.py:213`, `backend/app/modules/crm/routes/tenders.py:380`).

## 7. Cascades

### 7.1 Deleting an inquiry or tender

`cascade_delete_children(db, related_module, related_id, now)` soft-deletes the follow-ups (`Activity`) and the documents (`CrmDocument`) logged under the record, by the pair `(related_module, related_id)` (`backend/app/modules/crm/services/cascade.py:26`). The file explains why: these rows have no foreign key to the parent, so marking the parent deleted would leave them in the follow-up list and in dashboard counters and could resurface them under a later record that gets the same id (`backend/app/modules/crm/services/cascade.py:1`).

| Child | Effect of deleting the parent | Source |
|---|---|---|
| Follow-ups and documents | Soft-deleted with the parent (`is_deleted`, `deleted_at`) | `backend/app/modules/crm/services/cascade.py:33`, `backend/app/modules/crm/services/cascade.py:37` |
| Stage log, audit rows, info revisions | Kept | `backend/app/modules/crm/routes/inquiries.py:439` |
| Quotations | Not changed. They are unreachable through the parent URL because `load_live` returns 404 "<Inquiry or Tender> not found or deleted — restore it before working on its quotations." | `backend/app/modules/crm/services/quotation_parent.py:59`, `backend/app/modules/crm/services/quotation_parent.py:68` |
| R&D request and requirement | Not changed, but the delete is refused while any exists (section 7.2) | `backend/app/modules/crm/services/stage_guard.py:60` |
| Additional products of an inquiry | Kept (no ORM delete on a soft delete) | `backend/app/modules/crm/models/inquiry.py:105` |

### 7.2 What blocks a delete

`ensure_deletable` refuses with 409 when `record_links` finds any of the following for the record (`backend/app/modules/crm/services/stage_guard.py:42`, `backend/app/modules/crm/services/stage_guard.py:76`):

| Link | Test | Phrase in the message | Source |
|---|---|---|---|
| Historic sales order | a live `SalesOrder` with `source_inquiry_id` or `source_tender_id` equal to the record | "sales order <numbers>" (up to three, then "and more") | `backend/app/modules/crm/services/stage_guard.py:53` |
| PM project | a live project whose `source_kind` and `source_id` name the record | "project <codes>" | `backend/app/modules/crm/services/stage_guard.py:57`, `backend/app/modules/crm/services/stage_guard.py:27` |
| R&D offer request | a `CrmRndRequest` for the record | "an R&D technical offer request" | `backend/app/modules/crm/services/stage_guard.py:60` |
| R&D requirement tasks | an `RndRequirementTask` for the record | "R&D requirement tasks" | `backend/app/modules/crm/services/stage_guard.py:62` |
| R&D project | an R&D project linked through requirement access, or one whose origin is the record | "R&D project <numbers>" | `backend/app/modules/crm/services/stage_guard.py:64` |

Message: "This <inquiry or tender> can't be deleted: it is linked to <list joined by '; '>. Remove or unlink those first; only a <label> with no project, order or R&D link can be deleted." (`backend/app/modules/crm/services/stage_guard.py:82`). For an inquiry the label produces "only a inquiry" (grammar slip in the source). A quotation does not block a delete; a bank guarantee that names a tender does not either (`backend/app/modules/accounts/models/bank_guarantee.py:67`).

### 7.3 R&D take-back on a move back

When the stage moves back (inquiry or tender) or the inquiry status moves back, `take_back_on_move_back` looks at the latest R&D request for the record (`backend/app/modules/crm/services/requirement_movement.py:115`).

| Latest request state | Outcome | Source |
|---|---|---|
| none, or status not `open` | Nothing happens | `backend/app/modules/crm/services/requirement_movement.py:124` |
| `open`, and R&D has started (tasks other than cancelled, documents uploaded by R&D, or technical offers) | 409 "This <label> can't move back: R&D has already started on <reference> (<work list>). Let R&D finish and respond, or ask the R&D head to close the request without a response — then move the <label> back." | `backend/app/modules/crm/services/requirement_movement.py:127`, `backend/app/modules/crm/services/requirement_movement.py:129` |
| `open`, R&D has not started | The request becomes `withdrawn`; the R&D revision and requirement become `withdrawn`; `technical_offer_sent_at` is cleared so the record leaves R&D › Requirements; an audit row `rnd_withdrawn` is written; the R&D head(s) other than the actor get a bell notice; the stage log gets "Taken back from R&D" | `backend/app/modules/crm/services/requirement_movement.py:134`, `backend/app/modules/crm/services/requirement_movement.py:140`, `backend/app/modules/crm/services/requirement_movement.py:142`, `backend/app/modules/crm/services/requirement_movement.py:146` |

The full R&D hand-off is in [requirement-and-rnd-handoff.md](requirement-and-rnd-handoff.md).

### 7.4 Between an inquiry or tender and its quotations

| Relation | Rule | Source |
|---|---|---|
| One parent | A quotation has exactly one parent: `inquiry_id` XOR `tender_id` (database check) | `backend/app/modules/crm/models/inquiry.py:130` |
| Quotation outcome to the record | None. Submitting, approving, sending or accepting a quotation changes only the quotation. The inquiry status and stage, or the tender status and stage, change only when a user changes them | `backend/app/modules/crm/services/quotation_status.py:379`, `backend/app/modules/crm/services/quotation_status.py:389` |
| One accepted quotation per record | Accepting a second quotation of the same inquiry or tender is refused: "Quotation <number> of this <inquiry or tender> is already accepted — one accepted offer per <kind>. Mark <number> as lost first if the customer took this offer instead." | `backend/app/modules/crm/services/quotation_status.py:382`, `backend/app/modules/crm/services/quotation_parent.py:125` |
| Record deleted | Quotations of a deleted record cannot be listed, revised, downloaded or deleted | `backend/app/modules/crm/services/quotation_parent.py:59`, `backend/app/modules/crm/routes/workflow.py:42` |
| Edit rights on a quotation | The quotation's creator, or anyone whose Edit scope covers the inquiry or tender | `backend/app/modules/crm/access.py:194` |
| Quotation numbers | Derived from the record number; see [quotations.md](quotations.md) | `backend/app/modules/crm/services/quotation_parent.py:115` |
| Technical offer | A quotation may quote a released technical offer of the same record | `backend/app/modules/crm/routes/workflow.py:221` |
| Decision on a sales order | A quotation from which a live historic sales order was raised cannot be revised or deleted | `backend/app/modules/crm/routes/workflow.py:573` |

### 7.5 From a sales order to the record (won hand-off)

`mark_won(db, so, actor)` is the CRM side of a CRM > Sales hand-off: for a sales order with `source_inquiry_id` it sets the inquiry status `Closed - Ordered` and the stage `Order Received`; for `source_tender_id` it sets the tender status `Closed – Ordered` and the stage `Awarded / Lost`; it stamps `closed_at` when the record has that column and it is empty; it writes the stage log entry "Sales Order confirmed" with the note "Sales Order <number> confirmed — moved to <stage>, status <status>." and the audit entry `sales_order_confirmed`. It never commits, never raises for a missing or deleted source, and returns `None` when the record is already in the target state (`backend/app/modules/crm/services/won.py:33`, `backend/app/modules/crm/services/won.py:46`, `backend/app/modules/crm/services/won.py:58`, `backend/app/modules/crm/services/won.py:66`). No Python source file imports or calls it (the retired Sales module no longer does); see section 11.

### 7.6 Deleting a customer organization

`delete_organization` refuses with 409 while the organization has any live inquiry or tender ("<name> can't be deleted: it still has inquiries / tenders (<numbers>). Delete them one by one first (Inquiries & Tenders) — one that is linked to Sales or R&D can't be deleted, and then the organization stays."), and while a sales order names it as customer (`backend/app/modules/crm/routes/organizations.py:453`, `backend/app/modules/crm/routes/organizations.py:465`, `backend/app/modules/crm/routes/organizations.py:470`). Only after those checks does `cascade_delete_organization` run; its loops over the organization's inquiries and tenders therefore find none, and it effectively soft-deletes the follow-ups and documents attached directly to the organization, leaving alone any whose parent is a live inquiry or tender elsewhere (`backend/app/modules/crm/routes/organizations.py:480`, `backend/app/modules/crm/services/cascade.py:43`, `backend/app/modules/crm/services/cascade.py:66`, `backend/app/modules/crm/services/cascade.py:76`). The organization side is in [organizations-and-customer-master.md](organizations-and-customer-master.md).

## 8. Approvals

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Inquiry | none | none | `backend/app/modules/crm/routes/inquiries.py:300` |
| Tender | none | none | `backend/app/modules/crm/routes/tenders.py:259` |
| Stage move, status change, won, lost | none; the stage feature and the Edit scope decide, not an approver | | `backend/app/modules/crm/routes/inquiries.py:347` |
| Quotation (child of the record) | `crm.quotation`, a rank-driven chain BD Head, Senior manager, Director (see [quotations.md](quotations.md)) | BD Head, then Senior manager, then Director, by value and discount limits | `backend/app/modules/crm/services/quotation_status.py:66`, `backend/app/modules/crm/services/quotation_status.py:127` |
| R&D acceptance of a requirement | not an approval type | The R&D head, or a role with R&D › Requirements › Review › Approve | `backend/app/modules/rnd/services/requirement_access.py:108` |

The data-scope code adds one exception for approvals: a delegate or escalation target of a live approval step may open the record. It applies only to models registered with an approval entity type; inquiries and tenders are not (`backend/app/core/data_scope.py:264`, `backend/app/modules/crm/access.py:92`).

## 9. Notifications on the pipeline

| Event | Recipients and channel | Source |
|---|---|---|
| Stage changed (inquiry or tender) | Nothing is delivered. The routes call `broadcast_notification` and `notify_user` with `inquiry_stage_updated` / `tender_stage_updated`; both return at once for a type ending in `_updated` | `backend/app/modules/crm/routes/inquiries.py:404`, `backend/app/modules/crm/routes/tenders.py:344` |
| Record created | Role events `crm.inquiry_received`, `crm.tender_received`; CRM settings rules `inquiry_create`, `tender_create` | `backend/app/core/events/crm.py:19`, `backend/app/core/events/crm.py:24`, `backend/app/modules/crm/settings.py:16` |
| Record deleted | Nothing is delivered (types end in `_deleted`) | `backend/app/modules/crm/routes/inquiries.py:441`, `backend/app/modules/crm/routes/tenders.py:381` |
| Requirement taken back from R&D | Bell to the R&D head(s), type `rnd_request_withdrawn` | `backend/app/modules/crm/services/requirement_movement.py:148` |

The message of the stage notice is "Inquiry '<number>' moved to '<stage>' by <name>." (tender: "Tender '<number>' moved to '<stage>' by <name>.") and to the actor "You moved inquiry '<number>' to '<stage>'." (`backend/app/modules/crm/routes/inquiries.py:406`, `backend/app/modules/crm/routes/inquiries.py:412`, `backend/app/modules/crm/routes/tenders.py:346`, `backend/app/modules/crm/routes/tenders.py:352`). These texts are never delivered: `_SUPPRESSED_SUFFIXES` (`_created`, `_updated`, `_deleted`) makes `broadcast_notification` and `notify_user` return before sending, by the design comment "Record create/update/delete events are not notified at all" (`backend/app/utils/notifications.py:88`, `backend/app/utils/notifications.py:91`, `backend/app/utils/notifications.py:182`, `backend/app/utils/notifications.py:207`). A stage move therefore notifies nobody; it is visible only on the timeline.

## 10. Rules and limits

| Rule | Message or behaviour | Source |
|---|---|---|
| Stage outside the list | Section 3.4 | `backend/app/modules/crm/routes/inquiries.py:91` |
| Move back without reason | "Moving this <label> back from '<old>' to '<new>' needs a reason — enter why the stage is being reversed." (422) | `backend/app/modules/crm/services/stage_guard.py:99` |
| Invalid stage on `POST /stages` | "Invalid stage. Must be one of: <list>" (422) | `backend/app/modules/crm/routes/inquiries.py:706`, `backend/app/modules/crm/routes/tenders.py:573` |
| Move back after R&D started | Section 7.3 (409) | `backend/app/modules/crm/services/requirement_movement.py:129` |
| Outside the Edit scope | "You can see this <inquiry or tender> but can't <verb> it — your Edit scope for this module is '<level label>'. Ask an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." with the verb "edit" or "change the stage of" | `backend/app/core/data_scope.py:294`, `backend/app/modules/crm/routes/inquiries.py:704` |
| Edit scope never wider than the view scope | `user_edit_scope` returns the narrower of the two | `backend/app/core/data_scope.py:122` |
| Delete blocked by links | Section 7.2 | `backend/app/modules/crm/services/stage_guard.py:82` |
| Lost without details | See [inquiries.md](inquiries.md) section 4.4 | `backend/app/modules/crm/services/opportunity.py:82` |
| Reminder to a tender | See [tenders.md](tenders.md) section 8 | `backend/app/tasks/tender_deadline_reminders.py:23` |
| Screen: greyed earlier stage | The component carries the hover text "You don’t have permission to move this stage back." for an earlier stage that is not clickable while the user may change the record. The tender page passes `allowBackward`, so earlier stages are clickable there and the text is not reached | `frontend/src/components/crm/ui.tsx:245`, `frontend/src/components/crm/ui.tsx:253` |

## 11. Code observations

1. **`workflow.py` holds no stage logic.** The stage routes, the guards and the log writers are in the inquiry and tender route files and `stage_guard.py` (section 2).
2. **The stage log has no writer outside the routes and `mark_won`.** There is no job or event that writes it.
3. **The stage bar is a tender-only screen.** The inquiry stage is driven by the status (`frontend/src/components/crm/InquiryDetailPanel.tsx:250`).
4. **A status move back on an inquiry skips the reason rule and is logged as "Stage updated"** (section 5.2, 5.3).
5. **`POST .../stages` has no screen and does not re-sync the status.** The inquiry stage and status can diverge (`frontend/src/lib/api.ts:574`, `frontend/src/lib/api.ts:632`).
6. **The tender stage list on the server is longer than on the screen** (section 3.2).
7. **`opportunity.py` still describes stages as forward-only.** The module docstring contradicts `stage_guard.py` (`backend/app/modules/crm/services/opportunity.py:10`).
8. **The stage, create and delete notices are dead calls.** The routes build the notice but the notification layer drops every type ending in `_created`, `_updated` or `_deleted` (section 9).
9. **`cascade_delete_organization` loops find nothing in practice,** because the organization delete refuses first while live inquiries or tenders exist (section 7.6).
10. **`mark_won` has no caller.** It is documented in the services module as called by Sales when a sales order is confirmed; the Sales module was retired (2026-10-30 per code comments) and the call is gone (`backend/app/modules/crm/services/won.py:1`, `backend/app/modules/crm/services/stage_guard.py:3`).
11. **`pm_projects_from_source` guards for a missing `source_kind` column** ("Empty until that column exists on the model"), although the project model now has `source_kind` and `source_id` (`backend/app/modules/crm/services/stage_guard.py:27`, `backend/app/modules/projects/models/project.py:77`).
12. **An accepted quotation does not close the inquiry.** A user must set the inquiry status separately (section 7.4).

## 12. Not built or switched off

| Item | What the code shows | Source |
|---|---|---|
| Automatic stage or status change from a quotation outcome | Not present | `backend/app/modules/crm/services/quotation_status.py:379` |
| Automatic close on sales-order confirmation | `mark_won` exists, no caller | `backend/app/modules/crm/services/won.py:33` |
| Order lock after a sales order | Both lock functions are no-ops | `backend/app/modules/crm/services/stage_guard.py:14` |
| Approval of a stage move | None | |
| Stage bar on the inquiry page | Not drawn | `frontend/src/components/crm/InquiryDetailPanel.tsx:250` |
| Edit or delete of a stage log entry | No route | `backend/app/modules/crm/models/stage_log.py:8` |
| Restore of a deleted inquiry or tender | No route in the CRM module; the quotation messages mention "restore it" | `backend/app/modules/crm/services/quotation_parent.py:70` |

## Open questions

1. **Should `mark_won` be wired to a successor of the retired sales order?** Looked at: every `.py` file under `backend/app` for `crm.services.won`; only the stale compiled files and the comment in `opportunity.py` mention it. The owner should say what closes an inquiry or tender as ordered now.
2. **Should a status move back on an inquiry ask for a reason?** The guard runs only for an explicit stage. Looked at: `backend/app/modules/crm/routes/inquiries.py:349`, `backend/app/modules/crm/routes/inquiries.py:364`.
3. **Should the tender stages the screen cannot reach stay on the server list?** Looked at: `backend/app/modules/crm/routes/tenders.py:54`, `frontend/src/components/crm/constants.ts:170`.
4. **Should a stage move notify anyone?** Today the calls are suppressed by design (`backend/app/utils/notifications.py:88`); a role event with `can_open_record` would be the way, as for creation.
5. **Which roles hold `crm:inquiries_tenders.stage:edit` in the live system, and which hold the CRM Edit scope?** These are stored in the database and are not in the code.
