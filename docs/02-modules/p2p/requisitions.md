---
doc_id: ERP-MOD-P2P-002
title: Procurement - Purchase requisitions
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Requesters, approvers, purchasers, store team, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/routes/p2p_requests.py, backend/app/modules/p2p/routes/pr_lines.py, backend/app/modules/p2p/routes/pr_transfer.py, backend/app/modules/p2p/routes/my_lines.py, backend/app/modules/p2p/approvals.py, backend/app/modules/p2p/access.py, backend/app/modules/p2p/pr_notify_people.py, backend/app/modules/p2p/notify.py, backend/app/modules/p2p/line_progress.py, backend/app/modules/p2p/item_link.py, backend/app/modules/p2p/service.py, backend/app/modules/p2p/models/p2p_request.py, backend/app/modules/p2p/pr_export.py, backend/app/modules/p2p/rfq_handoff.py, backend/app/core/features/p2p.py, frontend/src/app/dashboard/p2p/, frontend/src/components/p2p/
---

# Procurement - Purchase requisitions

This document covers the purchase requisition (PR): raising it, editing it, the PR approval, the stock check that follows approval, issuing lines from store stock, closing and cancelling, the requester's notify list, attachments, and Excel export and import. The purpose rules, the charge of a requisition and the purchaser of each line are in [purpose-and-buyers.md](purpose-and-buyers.md). The Store side of an issue from stock is in [../store/issues-and-returns.md](../store/issues-and-returns.md). The Store side of receiving goods is in [../store/receipts.md](../store/receipts.md). RFQ, quotations, purchase orders and goods receipt against a PO are described in the other documents of this module.

Generated references: [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

A requisition asks for items. After approval each line is either issued from store stock or bought through an RFQ and a purchase order. This is the start of the Store / Purchase step (`backend/app/modules/p2p/routes/p2p_requests.py:1996`, `backend/app/modules/p2p/routes/p2p_requests.py:2011`).

Requisitions are also created by other modules (see section 7). Every requisition is a row of `p2p_requests` with its lines in `p2p_request_items` (`backend/app/modules/p2p/models/p2p_request.py:219`, `backend/app/modules/p2p/models/p2p_request_item.py:18`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Purchase Requisitions list | `/dashboard/p2p` | Segments Approved by me, My requisitions, All PRs (shown on feature ticks, see below); count chips Requisitions, Pending approval, In progress, Closed; search; Filters (Status, Category, Purchaser, Project, Raised by me); Export; Import; "+ New Purchase Requisition". A click on a row opens it in place and shows its lines under it; the PR number opens the requisition page | `frontend/src/app/dashboard/p2p/page.tsx:24`, `frontend/src/app/dashboard/p2p/page.tsx:87`, `frontend/src/app/dashboard/p2p/page.tsx:87`, `frontend/src/components/p2p/P2PRequestList.tsx:397`, `frontend/src/components/p2p/P2PRequestList.tsx:403`, `frontend/src/components/p2p/P2PRequestList.tsx:442` |
| New / Edit Purchase Requisition | `/dashboard/p2p/new` (`?edit=<ref>` edits) | One form: Purpose & Charging, Request Details (required date, priority, Notify), Item Details, Remarks. Buttons Cancel, Save as Draft, Submit | `frontend/src/app/dashboard/p2p/new/page.tsx:143`, `frontend/src/app/dashboard/p2p/new/page.tsx:658` |
| Requisition detail | `/dashboard/p2p/[id]` | Header buttons by state (Approve, Resubmit for Approval, Submit for Approval, Edit Draft / Edit Requisition, Discard Draft, Close Requisition / Short-close Requisition, RFQ, PO, Upload PO, Raise RFQ, Cancel Requisition, Back). Tabs Details (summary, Purpose, Project Head, Purchaser, item lines with stock check and fulfilment stage, PR approval panel, requisition files), Procurement (progress tracker, purchase orders of the requisition) and History (shown when the history feature is held and there are entries); a draft has no Procurement tab | `frontend/src/app/dashboard/p2p/[id]/page.tsx:123`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:631`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:709`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1067`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1113`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1526` |
| My Lines | `/dashboard/p2p/my-lines` | The purchaser's worklist of requisition lines (section 3, My Lines). Columns PR no., Priority, Required by, Stage, To buy, Left to order, Awaiting delivery, RFQ, PO, Requester (and Purchaser for the Purchase head) | `frontend/src/app/dashboard/p2p/my-lines/page.tsx:33`, `frontend/src/app/dashboard/p2p/my-lines/page.tsx:91` |
| Approval redirect | `/dashboard/p2p/approval` | Forwards old links to the list with `view=approvals`. The list no longer knows that value, so the link opens the default segment (the Waiting for me segment was removed) | `frontend/src/app/dashboard/p2p/approval/page.tsx:12`, `frontend/src/app/dashboard/p2p/page.tsx:39` |

Each Procurement tab shows on its own permission tick. The Purchase Requisitions tab needs View on Purchase Requisitions. My Lines needs that tab plus the My Lines feature (`frontend/src/components/p2p/P2PNav.tsx:60`, `frontend/src/components/p2p/P2PNav.tsx:65`).

The segments of the list show on feature ticks: Approved by me needs the person to be a PR approver and the Waiting for me feature (the code still names the feature that way); My requisitions needs the My Requisitions feature; All PRs needs the All segment feature or the Purchase Desk tick. "Approved by me" asks the list with `queue=pr-approved-by-me` and shows every requisition on which the viewer approved a PR step, whatever happened next. "My requisitions" shows the requisitions the viewer raised, in any status. The segments Waiting for me, Approved and Rejected were removed from the page (`frontend/src/app/dashboard/p2p/page.tsx:28`, `frontend/src/app/dashboard/p2p/page.tsx:31`, `frontend/src/app/dashboard/p2p/page.tsx:31`, `frontend/src/app/dashboard/p2p/page.tsx:31`, `frontend/src/app/dashboard/p2p/page.tsx:126`, `backend/app/modules/p2p/routes/p2p_requests.py:1208`, `frontend/src/components/p2p/P2PRequestList.tsx:208`). A role with none of them sees only a message (`frontend/src/app/dashboard/p2p/page.tsx:123`).

The list shows the columns PR No., Created Date, Project, Required By, Priority and Status. A role can hide Project, Required By and Priority. The Visibility settings also list "Category", but the list draws no Category column, so hiding it changes nothing (`backend/app/core/features/p2p.py:182`, `frontend/src/components/p2p/P2PRequestList.tsx:242`, `frontend/src/components/p2p/P2PRequestList.tsx:245`). Role Visibility can also hide sections and columns on the form and on the detail page, but the feature ticks still decide who may read the data (`backend/app/core/features/p2p.py:137`, `backend/app/core/features/p2p.py:150`).

## 3. Workflow and statuses

### Status values

The status values are fixed in code (`backend/app/modules/p2p/models/p2p_request.py:37`).

| Value | Meaning | Set by | Source |
|---|---|---|---|
| `draft` | Saved by the requester without submitting. Visible only to the requester (and an admin). No approval has started | Create or edit with Save as Draft | `backend/app/modules/p2p/models/p2p_request.py:50`, `backend/app/modules/p2p/routes/p2p_requests.py:693`, `backend/app/modules/p2p/routes/p2p_requests.py:436` |
| `submitted` | Waiting for approval | Create, submit, edit with Submit | `backend/app/modules/p2p/approvals.py:689` |
| `returned` | An approver sent it back for changes, or the requester withdrew it. The requester resubmits or cancels it | Approval engine decision `return` or withdrawal | `backend/app/modules/p2p/approvals.py:238`, `backend/app/modules/p2p/models/p2p_request.py:46` |
| `rejected` | An approver rejected it, or the purchase team turned down an approved requisition | Engine decision `reject`, or the reject route | `backend/app/modules/p2p/approvals.py:254`, `backend/app/modules/p2p/routes/p2p_requests.py:1751` |
| `cancelled` | Cancelled with its history kept | Cancel route | `backend/app/modules/p2p/routes/p2p_requests.py:1841` |
| `approved` | Final approval given. The lines are with procurement | Engine decision `approved`, or no stage applies | `backend/app/modules/p2p/approvals.py:230`, `backend/app/modules/organization/services/approval_engine.py:885` |
| `vendor_quotations`, `vendor_selected`, `po_drafted`, `po_raised`, `po_approved`, `partially_received`, `received` | Summary of the work under an approved requisition. Written only by the roll-up of RFQs, awards, POs and goods receipts. Nothing may gate on these values except `is_procurement_open` | `rollup_pr_status` | `backend/app/modules/p2p/po_split.py:291`, `backend/app/modules/p2p/po_split.py:258`, `backend/app/modules/p2p/po_split.py:53`, `backend/app/modules/p2p/po_split.py:47` |
| `closed` | Closed by Close Requisition, or closed automatically when nothing is left to buy | Close route, issue from stock, roll-up | `backend/app/modules/p2p/routes/p2p_requests.py:2395`, `backend/app/modules/p2p/routes/p2p_requests.py:2219`, `backend/app/modules/p2p/po_split.py:328` |
| `technical_evaluation`, `commercial_evaluation` | Listed as valid values and labels, but no code assigns them. The roll-up produces neither | none | `backend/app/modules/p2p/models/p2p_request.py:39`, `backend/app/modules/p2p/po_split.py:291` |

`is_procurement_open` is true for `approved`, `vendor_quotations`, `technical_evaluation`, `commercial_evaluation`, `vendor_selected`, `po_drafted`, `po_raised`, `po_approved`, `partially_received` and `received` (`backend/app/modules/p2p/po_split.py:40`, `backend/app/modules/p2p/po_split.py:53`). It is the gate for assigning a purchaser, moving a line and short-closing a line (`backend/app/modules/p2p/routes/p2p_requests.py:1894`, `backend/app/modules/p2p/routes/pr_lines.py:116`).

The screens show three sets of status labels. The list uses `submitted` = "Pending Approval" and `po_drafted` = "Draft PO" (`frontend/src/components/p2p/P2PRequestList.tsx:43`). The detail page uses `submitted` = "Submitted" and `po_drafted` = "PO Draft" (`frontend/src/app/dashboard/p2p/[id]/page.tsx:61`). The tracker uses its own labels, for example `submitted` = "Waiting for approval" (`backend/app/modules/p2p/routes/pr_lines.py:76`).

**Status label on the list.** For a requisition that is not `draft`, `submitted`, `returned`, `rejected`, `cancelled` or `closed`, the list endpoint adds `progress_stage`, `progress_label` and `progress_note` from the progress of its lines. The least-advanced open line decides, in this order: `awaiting_stock_decision`, `to_quote`, `quoting`, `awarded`, `po_in_approval`, `with_vendor`, `partly_received`, `received`. Lines issued from stock or closed short do not hold the requisition back. The list shows that label in the Status pill, with the note "N lines: X ordered, Y received" as hover text when there is more than one line. The labels are "PR approved - stock check", "PR approved - with purchaser", "RFQ sent to vendors", "Vendor selected", "PO in approval", "PO created - with vendor", "Partly received", "GRN complete", "Issued from stock" and "Closed short". The detail page keeps the status labels above (`backend/app/modules/p2p/routes/p2p_requests.py:1338`, `backend/app/modules/p2p/routes/p2p_requests.py:1349`, `backend/app/modules/p2p/routes/p2p_requests.py:1349`, `backend/app/modules/p2p/line_progress.py:53`, `backend/app/modules/p2p/line_progress.py:53`, `backend/app/modules/p2p/line_progress.py:62`, `backend/app/modules/p2p/schemas/p2p_request.py:396`, `frontend/src/components/p2p/P2PRequestList.tsx:100`). In the opened row of the list each line shows its own stage in the column Fulfillment (the line's `progress_label`, else Awaiting Decision / Issued from Stock / In Procurement) (`frontend/src/components/p2p/P2PRequestList.tsx:458`, `frontend/src/components/p2p/P2PRequestList.tsx:458`). The list response also carries the RFQ numbers and PO numbers of the requisition and of each line, without prices (`backend/app/modules/p2p/routes/p2p_requests.py:1302`).

**Stage of a line on the requisition page.** For a requisition that is past `draft`, `submitted`, `returned`, `rejected` and `cancelled`, the detail response adds to each line a `progress_label` from `tracker_label`: "PO submitted - awaiting PO approval", "PO approved - pending from vendor (N)", "GRN done", "Partly received - N pending from vendor", each with " - quality check pending (N)" or " - quality done" when a quality check applies. For a requisition not yet approved the page shows "Not submitted yet", "Awaiting PR approval", "Returned to requester", "PR rejected" or "PR cancelled" instead of "Awaiting Decision" (`backend/app/modules/p2p/routes/p2p_requests.py:1398`, `backend/app/modules/p2p/line_progress.py:331`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:46`).

### Status diagram

The diagram shows the requisition stage only. "Procurement statuses" stands for the roll-up values of the table above.

```mermaid
stateDiagram-v2
    [*] --> draft: Save as Draft
    [*] --> submitted: Submit
    draft --> submitted: Submit
    draft --> [*]: Discard draft (row deleted)
    submitted --> approved: final approval, or no stage applies
    submitted --> rejected: approver rejects
    submitted --> returned: approver returns or requester withdraws
    returned --> submitted: Resubmit
    returned --> draft: edit saved as draft
    submitted --> draft: edit saved as draft
    approved --> draft: edit saved as draft
    approved --> submitted: edit and submit again
    approved --> rejected: purchase team rejects (no PO yet)
    submitted --> cancelled: Cancel
    returned --> cancelled: Cancel
    approved --> cancelled: Cancel
    approved --> closed: every line issued from stock or short-closed
    approved --> ProcurementStatuses: RFQ, award, PO, goods receipt
    ProcurementStatuses --> closed: Close Requisition
    ProcurementStatuses --> cancelled: Cancel (not at po_raised, not after receipt)
```

Each arrow is backed by: create (`backend/app/modules/p2p/routes/p2p_requests.py:693`), submit (`backend/app/modules/p2p/routes/p2p_requests.py:2318`), discard (`backend/app/modules/p2p/routes/p2p_requests.py:1894`), engine decisions (`backend/app/modules/p2p/approvals.py:213`), edit, including Save as Draft on a `returned` requisition, a status that is editable (`backend/app/modules/p2p/models/p2p_request.py:57`, `backend/app/modules/p2p/routes/p2p_requests.py:1090`, `backend/app/modules/p2p/routes/p2p_requests.py:1091`, `backend/app/modules/p2p/routes/p2p_requests.py:1103`), purchase team reject (`backend/app/modules/p2p/routes/p2p_requests.py:1747`), cancel (`backend/app/modules/p2p/routes/p2p_requests.py:1796`), automatic close (`backend/app/modules/p2p/routes/p2p_requests.py:2215`), and the roll-up (`backend/app/modules/p2p/po_split.py:261`).

### Raising a requisition

`POST /p2p/requests` runs these steps in order (`backend/app/modules/p2p/routes/p2p_requests.py:657`).

1. The user needs Create on Purchase Requisitions (`backend/app/modules/p2p/routes/p2p_requests.py:664`). The app access `p2p` is also required (`backend/app/modules/p2p/routes/p2p_requests.py:662`).
2. Purpose and priority must be values the user's roles offer (section 8) (`backend/app/modules/p2p/routes/p2p_requests.py:665`, `backend/app/modules/p2p/routes/p2p_requests.py:736`).
3. The payload is validated (see "Line and header validation" below) (`backend/app/modules/p2p/routes/p2p_requests.py:667`).
4. The web form sends no category. The requisition then carries the category code `ITM` ("By line item") and no header purchaser (`backend/app/modules/p2p/routes/p2p_requests.py:672`, `backend/app/modules/p2p/routes/p2p_requests.py:675`, `backend/app/modules/p2p/models/p2p_request.py:83`).
5. The PR number is generated (section 6) (`backend/app/modules/p2p/routes/p2p_requests.py:678`).
6. The header takes the requester (the current user), the user's department, today's request date, the priority, remarks, the required date, and the purpose. `project_type` is derived from the purpose (`new` for `development`, otherwise `existing`). `approval_scheme` is set to `engine` (`backend/app/modules/p2p/routes/p2p_requests.py:682`, `backend/app/modules/p2p/routes/p2p_requests.py:683`, `backend/app/modules/p2p/routes/p2p_requests.py:683`, `backend/app/modules/p2p/purpose.py:344`).
7. The requirement type sent is kept. If none is sent, the purpose's usual one is used (`backend/app/modules/p2p/routes/p2p_requests.py:761`).
8. The charge (account assignment), the Project Head and a display label are applied. If the project label is blank, it is filled with the name of the charged record, or else with the purpose label (`backend/app/modules/p2p/routes/p2p_requests.py:695`, `backend/app/modules/p2p/routes/p2p_requests.py:696`, `backend/app/modules/p2p/routes/p2p_requests.py:697`, `backend/app/modules/p2p/routes/p2p_requests.py:753`).
9. The lines are written (see "Lines" below). If a line is refused, nothing is saved (`backend/app/modules/p2p/routes/p2p_requests.py:701`).
10. A requisition with no category of its own takes the purchaser of its first line that has one as its main purchaser. This does nothing while no line has a purchaser (`backend/app/modules/p2p/routes/p2p_requests.py:707`, `backend/app/modules/p2p/routes/p2p_requests.py:790`).
11. The notify list is saved (section 3, "Notify people") (`backend/app/modules/p2p/routes/p2p_requests.py:708`).
12. A draft stops here. The audit entry `draft_saved` is written and the requisition is committed (`backend/app/modules/p2p/routes/p2p_requests.py:711`).
13. A submitted requisition gets the audit entry `created`, then goes into approval (`submit_pr`), then the notify people are told, then it is committed. The approval emails are sent after the commit as a background task (`backend/app/modules/p2p/routes/p2p_requests.py:717`, `backend/app/modules/p2p/routes/p2p_requests.py:724`, `backend/app/modules/p2p/routes/p2p_requests.py:724`, `backend/app/modules/p2p/routes/p2p_requests.py:724`).

The call `fire_rule(... "pr_create" ...)` in this route sends nothing, because Procurement settings define no `notify_pr_create_enabled` setting and no role event is mapped to `pr_create` (`backend/app/modules/p2p/routes/p2p_requests.py:727`, `backend/app/core/notify_rules.py:78`, `backend/app/core/notify_rules.py:78`, `backend/app/modules/p2p/settings.py:20`). Notices to people who follow the work come from the role event `pr_submitted` (section 5) (`backend/app/modules/p2p/notify.py:64`).

### Line and header validation

`_validate_pr_payload` checks a create or edit payload (`backend/app/modules/p2p/routes/p2p_requests.py:807`).

| Check | When | HTTP | Source |
|---|---|---|---|
| Category must be a known code | A category is sent | 400 "Pick a valid Purchase Requisition category (got '...')." | `backend/app/modules/p2p/routes/p2p_requests.py:813` |
| Project type must be `existing` or `new` | A project type is sent | 400 "Project Type must be 'Existing project' or 'New project'." | `backend/app/modules/p2p/routes/p2p_requests.py:815` |
| Purpose must be one of the six | A purpose is sent | 400 "Purpose must be one of: ..." | `backend/app/modules/p2p/routes/p2p_requests.py:817` |
| At least one line | Submit | 400 "Add at least one item line before submitting the requisition." | `backend/app/modules/p2p/routes/p2p_requests.py:825` |
| Each line is an active Item Master item, or a typed line | Always, per kept line | 422 (see below) | `backend/app/modules/p2p/routes/p2p_requests.py:832` |
| Each line says Project or Inhouse | Submit | 400 "Line N (...): choose Project or Inhouse." | `backend/app/modules/p2p/routes/p2p_requests.py:834` |
| Quantity above zero | Always, per kept line | 400 "Line N (...): quantity must be more than 0." | `backend/app/modules/p2p/routes/p2p_requests.py:839` |
| Item types must fit the purpose | Submit, new or draft requisition, purpose set | 422 with the line and the allowed types | `backend/app/modules/p2p/routes/p2p_requests.py:843` |
| Header problems of the purpose | Submit, purpose set | 400, the messages joined | `backend/app/modules/p2p/routes/p2p_requests.py:850` |
| Project label and project type | Submit, no purpose (older requisitions, imports) | 400 "Project is required — pick the existing project, or give the new project's name." and 400 "Choose whether this requisition is for an existing project or a new project." | `backend/app/modules/p2p/routes/p2p_requests.py:863` |

A draft keeps only the lines that hold an item or a typed name. Lines with no item are dropped silently (`backend/app/modules/p2p/routes/p2p_requests.py:819`). The purpose rules behind the item type and header checks are in [purpose-and-buyers.md](purpose-and-buyers.md).

A line with a `store_item_id` must be an active Item Master item. The server answers 422 "Line N: pick the item from the Item Master. If it's a new item, add it first in Store › Item Master, then select it here." when that id does not exist, and 422 "... is <status> in the Item Master, so it can't be purchased. ..." when the item is not active (`backend/app/modules/p2p/item_link.py:23`). A line with no `store_item_id` is a typed line and goes to `manual_line` instead (`backend/app/modules/p2p/routes/p2p_requests.py:832`, `backend/app/modules/p2p/routes/p2p_requests.py:833`). It answers 422 "Line N: type the item name, or pick the item from the Item Master." when the name is empty, then the category and unit messages listed below (`backend/app/modules/p2p/item_link.py:66`, `backend/app/modules/p2p/item_link.py:66`, `backend/app/modules/p2p/item_link.py:66`).

A typed line (no Item Master item yet) is accepted for now. It needs a name, a category of at most 100 characters, a unit of at most 20 characters (upper-cased), and a name plus technical details of at most 255 characters, otherwise 422. A typed category that matches an active Item Master category takes that category's exact name and item type. The line has no item code. Store gives it one on the GRN (`backend/app/modules/p2p/item_link.py:8`, `backend/app/modules/p2p/item_link.py:66`, `backend/app/modules/p2p/item_link.py:90`). The web form creates every new line as a typed line unless an item is picked, and offers "Not in the list — type it by hand" in the item picker (`frontend/src/app/dashboard/p2p/new/page.tsx:59`, `frontend/src/app/dashboard/p2p/new/page.tsx:907`).

### Lines

`_sync_pr_lines` makes the lines of the requisition match the payload (`backend/app/modules/p2p/routes/p2p_requests.py:873`).

- A payload line that carries the id of an existing line updates it in place and keeps its attachments. New lines are added. Existing lines that are not sent are removed (`backend/app/modules/p2p/routes/p2p_requests.py:879`, `backend/app/modules/p2p/routes/p2p_requests.py:907`).
- The line copies a snapshot of the Item Master: item name, part code, unit, category. The make comes from the Item Master only (for a typed line, what the requester typed). Quantity, Project / Inhouse and Ship To come from the payload (`backend/app/modules/p2p/item_link.py:42`, `backend/app/modules/p2p/routes/p2p_requests.py:892`, `backend/app/modules/p2p/routes/p2p_requests.py:897`).
- Every line returns to fulfilment status `pending` with a fresh store-stock snapshot (`backend/app/modules/p2p/routes/p2p_requests.py:901`, `backend/app/modules/p2p/routes/p2p_requests.py:901`).
- The project link of each line (vehicle or lot of a project) is set by `link_pr_lines`. An Inhouse line never carries a project. A Project line is tied to the project in scope, and the unit is filled when it can be derived (`backend/app/modules/p2p/routes/p2p_requests.py:906`, `backend/app/modules/p2p/order_project_links.py:83`, `backend/app/modules/p2p/order_project_links.py:145`).
- The line purchaser of a new line is resolved from the Item Master category (section 5 and [purpose-and-buyers.md](purpose-and-buyers.md)) (`backend/app/modules/p2p/routes/p2p_requests.py:887`).

The store-stock snapshot sets the line's `stock_status`: `in_stock` when the available quantity covers the line, `partial` when some is available, `not_in_stock` when none is, and `no_match` when the line has no Item Master item. Available quantity is on hand minus reserved, summed over all stores, never below zero. Only lines whose fulfilment status is still `pending` are refreshed (`backend/app/modules/p2p/routes/p2p_requests.py:1964`, `backend/app/modules/p2p/routes/p2p_requests.py:1976`, `backend/app/modules/p2p/routes/p2p_requests.py:1990`, `backend/app/modules/p2p/routes/p2p_requests.py:1972`).

The fulfilment status of a line is `pending`, `stock_issued` or `sent_to_procurement` (`backend/app/modules/p2p/models/p2p_request_item.py:48`, `backend/app/modules/p2p/routes/p2p_requests.py:2013`, `backend/app/modules/p2p/routes/p2p_requests.py:2204`). The screen labels are "Awaiting Decision", "Issued from Stock" and "In Procurement" (`frontend/src/app/dashboard/p2p/[id]/page.tsx:49`).

### Drafts

- A draft is the requester's private copy. Nobody else may open it (403 "<number> is still a draft — only the person who raised it can open it until they submit it."), except an admin. Lists never show another person's draft (`backend/app/modules/p2p/routes/p2p_requests.py:436`, `backend/app/modules/p2p/routes/p2p_requests.py:1309`).
- Only the requester or an admin can discard a draft. Discard deletes the row. A non-draft is refused with 409 "Only a draft can be discarded —<number> is <status>. Use Cancel instead." (`backend/app/modules/p2p/routes/p2p_requests.py:1870`, `backend/app/modules/p2p/routes/p2p_requests.py:1870`, `backend/app/modules/p2p/routes/p2p_requests.py:1870`).
- Submitting a draft checks it as strictly as a new requisition. `_check_draft_complete` answers 400 "<number> can't be submitted yet —... Click Edit to complete the draft." and names what is missing (`backend/app/modules/p2p/routes/p2p_requests.py:2270`).
- On the detail page the requester sees "Submit for Approval", "Edit Draft" and "Discard Draft" for a draft (`frontend/src/app/dashboard/p2p/[id]/page.tsx:722`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:726`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:730`).
- A new requisition's typed data is kept in the browser as a form draft, and restored after a refresh (`frontend/src/app/dashboard/p2p/new/page.tsx:283`).

### Editing

`PUT /p2p/requests/{id}` rewrites the header and the lines (`backend/app/modules/p2p/routes/p2p_requests.py:971`). `_edit_block_reason` decides whether editing is allowed and answers 409 with the reason when it is not (`backend/app/modules/p2p/routes/p2p_requests.py:933`, `backend/app/modules/p2p/routes/p2p_requests.py:1035`).

| Rule | Source |
|---|---|
| Only the requester, an admin, or a user with Edit on Purchase Requisitions whose Edit data scope covers the requisition | `backend/app/modules/p2p/routes/p2p_requests.py:936`, `backend/app/modules/p2p/routes/p2p_requests.py:938` |
| The status must be `draft`, `returned`, `submitted` or `approved` | `backend/app/modules/p2p/models/p2p_request.py:57`, `backend/app/modules/p2p/routes/p2p_requests.py:916` |
| The requester (an admin excepted) may edit a `submitted` or `approved` requisition only until the first approver acts. After that: 409 "<name, or An approver> has already approved this requisition, so you can no longer edit it. If the requirement has changed, cancel it and raise a new one, or ask the approver to return it to you." The rule also binds a Purchase user on their own requisition. A `draft` or `returned` requisition is a fresh round and is not blocked by it | `backend/app/modules/p2p/routes/p2p_requests.py:951`, `backend/app/modules/p2p/routes/p2p_requests.py:951`, `backend/app/modules/p2p/routes/p2p_requests.py:915` |
| "Already approved" means an approved engine step of the current request, else an approved row of the old routing, else a Project Head approval stamp | `backend/app/modules/p2p/routes/p2p_requests.py:920`, `backend/app/modules/p2p/routes/p2p_requests.py:924`, `backend/app/modules/p2p/routes/p2p_requests.py:926` |
| No RFQ may exist for the requisition | `backend/app/modules/p2p/routes/p2p_requests.py:952` |
| No PO that is not cancelled may exist | `backend/app/modules/p2p/routes/p2p_requests.py:956` |
| No line may have been issued from stock (`stock_issued`) | `backend/app/modules/p2p/routes/p2p_requests.py:962` |
| A requisition raised from a Service Request's Materials tab is changed on that service request | `backend/app/modules/p2p/routes/p2p_requests.py:964` |

When the edit is allowed:

- Submitting needs Create for a draft and Submit for any other status (`backend/app/modules/p2p/routes/p2p_requests.py:1039`).
- A `submitted` requisition has its live approval request cancelled with the comment "Requisition edited — resubmitted with changes". A `submitted` or `approved` requisition loses `approved_by_id` and `approved_at` (`backend/app/modules/p2p/routes/p2p_requests.py:1065`, `backend/app/modules/p2p/routes/p2p_requests.py:1065`). Since 2026-12-03 the audit entry of a save lists what the edit changed in plain words (header fields purpose, charged to, project head, required by, priority, remarks; lines added, removed or changed in quantity, UOM, make, part code, ship to, category, project / inhouse), or says "No field was changed." (`backend/app/modules/p2p/routes/p2p_requests.py:952`, `backend/app/modules/p2p/routes/p2p_requests.py:1031`, `backend/app/modules/p2p/routes/p2p_requests.py:1109`).
- Editing a `submitted` requisition cancels its live approval request while the status is still `submitted`. The decision handler treats every outcome other than `approved` and `rejected` as a return. It sets `returned`, writes the audit entry `returned` (the summary says the person "withdrew it from approval") and sends the role event `pr_decided` with the outcome "cancelled". The route then overwrites the status with `draft` or `submitted`. The history of such an edit therefore shows a `returned` entry, and the followers of the requisition get a notice (`backend/app/modules/p2p/routes/p2p_requests.py:1066`, `backend/app/modules/p2p/routes/p2p_requests.py:1063`, `backend/app/modules/organization/services/approval_engine.py:1097`, `backend/app/modules/p2p/approvals.py:247`, `backend/app/modules/p2p/approvals.py:242`, `backend/app/modules/p2p/approvals.py:247`).
- The category cannot change after submission: 400 "The category can't be changed once the requisition has been submitted — it is part of the number <number>. Cancel this requisition and raise a new one under the right category." A draft whose category changes is renumbered (`backend/app/modules/p2p/routes/p2p_requests.py:1045`, `backend/app/modules/p2p/routes/p2p_requests.py:1052`).
- Only a new or draft requisition is held to the item type rule of the purpose. A submitted one is not re-judged for item types (`backend/app/modules/p2p/routes/p2p_requests.py:1041`).
- Save as Draft sets the status to `draft`. Otherwise the requisition goes into approval again, submitted as its original requester (`backend/app/modules/p2p/routes/p2p_requests.py:1094`, `backend/app/modules/p2p/routes/p2p_requests.py:1097`).
- On the detail page the requester sees "Edit Draft" for a draft and "Edit Requisition" for their own `submitted` or `returned` requisition, when the server reports `can_edit`. When the server refuses, the page shows "Editing is locked: <reason>". Other people with Edit reach the form only through `?edit=` (`frontend/src/app/dashboard/p2p/[id]/page.tsx:621`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:622`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:726`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:788`, `frontend/src/app/dashboard/p2p/new/page.tsx:357`).

`PATCH /p2p/requests/{id}` changes only `project_label`, `required_date`, `requirement_type`, `priority` and `remarks`. It needs Edit on Purchase Requisitions, uses the same edit lock, and refuses the keys `status`, `approver_id`, `approver_name`, `project_head_id`, `project_head_name`, `plant_head_id`, `plant_head_name`, `project_type` and `approvers` with 400 (`backend/app/modules/p2p/routes/p2p_requests.py:1489`, `backend/app/modules/p2p/routes/p2p_requests.py:1540`, `backend/app/modules/p2p/routes/p2p_requests.py:1564`, `backend/app/modules/p2p/schemas/p2p_request.py:184`). No screen calls it (section 9).

### Submit and resubmit

`POST /p2p/requests/{id}/submit` sends a draft or a `returned` requisition into approval (`backend/app/modules/p2p/routes/p2p_requests.py:2308`).

1. The user needs Create (draft) or Submit (returned) (`backend/app/modules/p2p/routes/p2p_requests.py:2312`).
2. Only the requester, or a user whose Edit data scope covers the requisition, may submit: 403 "Only the requester, or someone whose Edit scope covers <number>, can submit it. Ask the requester to submit it." A draft can be submitted only by its requester (`backend/app/modules/p2p/routes/p2p_requests.py:2313`, `backend/app/modules/p2p/routes/p2p_requests.py:2316`).
3. Any other status answers 409 "Only a draft, or a requisition returned for changes, can be submitted (current status: ...)." (`backend/app/modules/p2p/routes/p2p_requests.py:2319`).
4. A draft is checked for completeness. The project links of the lines are checked again (`backend/app/modules/p2p/routes/p2p_requests.py:2321`, `backend/app/modules/p2p/routes/p2p_requests.py:2323`).
5. The requisition goes into approval as its original requester. The notify people are told. The audit entry is `submitted` for a draft and `resubmitted` for a returned requisition (`backend/app/modules/p2p/routes/p2p_requests.py:2328`, `backend/app/modules/p2p/routes/p2p_requests.py:2328`, `backend/app/modules/p2p/routes/p2p_requests.py:2328`).

A new submission is a new approval request in the engine. The earlier request stays as history (`backend/app/modules/p2p/routes/p2p_requests.py:2308`).

### PR approval

Every submission goes through the central approval engine, with the transaction type `p2p.purchase_requisition` (`backend/app/modules/p2p/approvals.py:63`, `backend/app/modules/p2p/approvals.py:662`).

**Switch.** A stored approval workflow is created inactive the first time it is needed. While the workflow is inactive, or when no stage applies, the engine approves the requisition at once and the status goes from `submitted` to `approved` in the same call (`backend/app/modules/organization/services/approval_engine.py:50`, `backend/app/modules/organization/services/approval_engine.py:369`, `backend/app/modules/organization/services/approval_engine.py:854`, `backend/app/modules/organization/services/approval_engine.py:885`). Whether the live system has switched the workflow on is not a code fact (see Open questions).

**Stages.** The stages are set in Organization › Approval Workflows. The code defaults are:

| Source of the default | Stages | Source |
|---|---|---|
| Static default of the type (what "Reset to default" gives) | One stage "PR approvers": holders of `p2p:purchase_requisitions:approve` | `backend/app/modules/p2p/approvals.py:400` |
| Seeded from the removed Procurement settings `pr_approvers`, when that setting still holds active users | One stage "PR approvers": those users, every one must approve | `backend/app/modules/p2p/approvals.py:478`, `backend/app/modules/p2p/approvals.py:478` |
| The default Procurement setup migration `e8b4c2d6f1a3` | 1 Department head (skipped when none or the head raised it); 2 Project head picked on the requisition (skipped when none is picked); 3 Purchase team, holders of `p2p:purchase_desk:view`, any one approves. The workflow is set active | `backend/app/modules/p2p/default_access.py:129`, `backend/app/modules/p2p/default_access.py:203`, `backend/alembic/versions/e8b4c2d6f1a3_default_procurement_roles_workflows.py:20` |

Nobody approves their own requisition by default (owner decision, 2026-12-07): the PR type is registered with `allow_self_approval=False`, so "Reset to default" keeps this four-eyes rule as well. It does not demand different approvers per stage. The comment of an approval is mandatory (`backend/app/modules/p2p/approvals.py:449`). The setup migration also sets self approval off for the stored workflow (`backend/app/modules/p2p/default_access.py:144`).

**What a stage condition can test.** Project type, purpose, category, priority, requirement type, the requester's department, the estimated value, whether some lines have no price, and the Project Head picked on the requisition (`backend/app/modules/p2p/approvals.py:112`, `backend/app/modules/p2p/approvals.py:135`). For a requisition with the category `ITM`, the category the conditions see is the usual category of its purpose (`backend/app/modules/p2p/approvals.py:158`).

**Estimated value.** The value is the sum of quantity times the best known unit rate: the rate of the last released PO of the item, else its moving average cost, else its standard cost. A line with no rate adds nothing and sets the "unpriced" flag. When there is no value, no amount is sent (`backend/app/modules/p2p/approvals.py:515`, `backend/app/modules/p2p/approvals.py:535`, `backend/app/modules/p2p/approvals.py:692`). The approval title is "Purchase requisition <number>", then the project label, then "est. ₹<value>" when a value exists (`backend/app/modules/p2p/approvals.py:692`).

**A stage with nobody to approve.** The engine refuses the submission with 422 "Can't submit for approval — Stage '...': ..." and nothing is saved. If every stage that applies is skipped, it refuses with 422 "... a document is never approved without an approver." (`backend/app/modules/organization/services/approval_engine.py:858`, `backend/app/modules/organization/services/approval_engine.py:860`). A stage that has `skip_if_no_approver` set is skipped instead (`backend/app/modules/organization/services/approval_engine.py:858`).

**Deciding.** The approver decides in the approval panel on the detail page, in My Approvals, or with the compatibility routes. The panel offers Approve, Return for changes and Reject, with one comment box (`frontend/src/components/shared/ApprovalPanel.tsx:203`, `frontend/src/components/shared/ApprovalPanel.tsx:206`, `frontend/src/components/shared/ApprovalPanel.tsx:207`, `frontend/src/components/shared/ApprovalPanel.tsx:208`).

| Route | Behaviour | Source |
|---|---|---|
| `POST /approvals/requests/{id}/decide` | Decision `approve`, `reject` or `return` | `backend/app/modules/organization/routes/workflows.py:428` |
| `POST /p2p/requests/{id}/approve` | Needs View on Purchase Requisitions only (not an Approve tick). Status must be `submitted`, else 409 "Only a submitted PR can be approved (current status: ...)". Calls the engine | `backend/app/modules/p2p/routes/p2p_requests.py:1603`, `backend/app/modules/p2p/routes/p2p_requests.py:1602`, `backend/app/modules/p2p/routes/p2p_requests.py:1603` |
| `POST /p2p/requests/{id}/reject` for a `submitted` requisition | Needs View. The reason is required: 422 "Give the reason for rejecting — the requester needs it to understand what to change." Calls the engine | `backend/app/modules/p2p/routes/p2p_requests.py:1722`, `backend/app/modules/p2p/routes/p2p_requests.py:1737` |

The engine rules on every decision:

- Only the named approver, a delegate, an escalation target or an "also allowed" holder decides. Being a portal admin is not enough. An admin can only reassign a step (`backend/app/modules/organization/services/approval_engine.py:978`, `backend/app/modules/organization/services/approval_engine.py:978`).
- Approve needs a comment: 422 "Write a comment with your approval — Purchase requisition approvals need one (e.g. what you checked)." Reject and return need a comment: 422 "Write a comment saying why you reject it — ..." (`backend/app/modules/organization/services/approval_engine.py:1034`, `backend/app/modules/organization/services/approval_engine.py:1043`).
- A request that is no longer pending answers 409 "This request is already <status>— nothing left to decide. Reload the page." (`backend/app/modules/organization/services/approval_engine.py:986`).

**Result of a decision** (`backend/app/modules/p2p/approvals.py:213`):

| Outcome | What changes | Source |
|---|---|---|
| Approved (last stage done) | `status` = `approved`; `approved_by_id` and `approved_at` set; audit `approved`; a Purchase Desk holder who gave the final approval becomes the main purchaser when none is set (never the requester or an admin); the lines are checked against stock and routed (next section); `fire_rule` "pr_approved" (no effect, see above) | `backend/app/modules/p2p/approvals.py:230`, `backend/app/modules/p2p/approvals.py:243` |
| Rejected | `status` = `rejected`; `rejected_reason` = the comment; `rejected_by_role` = the stage name (30 characters); audit `rejected` | `backend/app/modules/p2p/approvals.py:237` |
| Returned, or withdrawn | `status` = `returned`; audit `returned`. The approver's Return dialog asks for a comment and, when the approver has approved an earlier stage, where the request goes after the fix: "Back to me only" (the earlier approvals stand and only the returning stage approves again) or "All approvers again" (every stage again). The requester gets the notice type `approval_returned` (bell, Teams and email by the engine) with the comment, instead of `approval_decided` | `backend/app/modules/p2p/approvals.py:243`, `frontend/src/components/shared/ApprovalPanel.tsx:30`, `backend/app/modules/organization/services/approval_engine.py:896`, `backend/app/modules/organization/services/approval_engine.py:807` |

After every decision the role event `pr_decided` is sent (`backend/app/modules/p2p/approvals.py:233`, `backend/app/modules/p2p/notify.py:77`). The engine itself tells the requester with a bell notice of type `approval_decided` when the requester did not decide and the outcome is not a return (`backend/app/modules/organization/services/approval_engine.py:811`).

**Waiting for the approver.** The engine notifies the approvers of the current stage with the bell and Teams, and queues an approval email with Approve and Reject links (`backend/app/modules/organization/services/approval_engine.py:749`, `backend/app/modules/organization/services/approval_engine.py:762`). The email lists the items requested: number, item, make, quantity and unit (`backend/app/modules/p2p/approval_mail_lines.py:24`). After create, edit and submit, the module also sends its own email "PR Approval Required —<number>" to each approver of the current stage, when a sender address is configured (`backend/app/modules/p2p/routes/p2p_requests.py:60`, `backend/app/utils/email.py:396`, `backend/app/utils/email.py:396`).

**Old approval route.** The code of the approval route that existed before the workflow was removed. A `submitted` requisition with no approval request is sent into the workflow the first time a permitted person tries to approve or reject it. The call answers 409 with the message "This requisition was waiting on the old approval route; it has now been sent to the approval workflow — approve it from My Approvals." and decides nothing. When the move finds that no stage applies, the call instead answers 409 "<number> was waiting on the old approval route; it has been sent to the approval workflow, where no stage applies, so it is now approved. Reload the page." The sentence "Your rejection was not applied — the requisition is approved." is added after "approved." when the click was a Reject (`backend/app/modules/p2p/routes/p2p_requests.py:549`, `backend/app/modules/p2p/routes/p2p_requests.py:549`) (`backend/app/modules/p2p/approvals.py:27`, `backend/app/modules/p2p/routes/p2p_requests.py:486`, `backend/app/modules/p2p/routes/p2p_requests.py:539`). Who may trigger this is an admin, a holder of Approve on the tab, or a person named on the old route's rows (`backend/app/modules/p2p/routes/p2p_requests.py:525`).

**Approval state on the screens.** The list of requisitions and the detail page carry `engine_approval` (request id, status, current stage, who is waited on, `can_decide`, `can_reassign`, pending PO ids) for statuses `submitted`, `returned`, `po_drafted` and `po_raised` (`backend/app/modules/p2p/approvals.py:836`, `backend/app/modules/p2p/routes/p2p_requests.py:264`, `backend/app/modules/p2p/routes/p2p_requests.py:282`). The server queue `queue=pr-approval` returns only requisitions where the user holds an approver slot, even for an admin or the purchase team; no list segment asks for it any more. The segment Approved by me asks `queue=pr-approved-by-me` (`backend/app/modules/p2p/routes/p2p_requests.py:1194`, `backend/app/modules/p2p/routes/p2p_requests.py:1203`).

### Stock check and routing on approval

When a requisition reaches `approved`, `_route_lines_on_approval` runs (`backend/app/modules/p2p/routes/p2p_requests.py:1996`).

1. A line with no purchaser takes the main purchaser of the requisition, when it has one (`backend/app/modules/p2p/routes/p2p_requests.py:2006`).
2. The store-stock snapshot is refreshed (`backend/app/modules/p2p/routes/p2p_requests.py:2010`).
3. Lines with status `not_in_stock` or `no_match` are set to fulfilment status `sent_to_procurement`. Lines that are `in_stock` or `partial` stay `pending`. Stock is never moved without a person (`backend/app/modules/p2p/routes/p2p_requests.py:2011`, `backend/app/modules/p2p/routes/p2p_requests.py:2022`, `backend/app/modules/p2p/routes/p2p_requests.py:2024`).
4. The audit entry `stock_checked` carries the summary: "N line(s) not in store — sent to procurement for RFQ", "N line(s) fully available in store — issue from stock", "N line(s) partially available — decide split" (`backend/app/modules/p2p/routes/p2p_requests.py:2021`, `backend/app/modules/p2p/routes/p2p_requests.py:2027`).
5. The role event `pr_to_procurement` is sent for the lines to buy (`backend/app/modules/p2p/routes/p2p_requests.py:2032`, `backend/app/modules/p2p/notify.py:92`).
6. The main purchaser gets the direct notice "PR Approved — Stock Check Result", and every other line purchaser gets "PR Approved — Lines For You". Both use the type `p2p_stock_routing` (bell and Teams by default) (`backend/app/modules/p2p/routes/p2p_requests.py:2041`, `backend/app/modules/p2p/routes/p2p_requests.py:2050`, `backend/app/core/events/direct_supply_finance.py:53`).

If the requisition has no pending line, nothing is audited or notified (`backend/app/modules/p2p/routes/p2p_requests.py:2015`).

### Stock check, issue from stock, send to procurement

These actions apply to an approved requisition. The statuses `draft`, `submitted`, `returned`, `rejected`, `cancelled` and `closed` are refused with 409 (`backend/app/modules/p2p/routes/p2p_requests.py:2062`).

**Stock check** (`GET /p2p/requests/{id}/items/{item_id}/stock-check`). It needs View on Purchase Requisitions and View on the Stock check & issue feature. The line must be `pending`, else 409 "This item has already been decided ('...')". A typed line returns `matched: false` with the text "'<name>' isn't an Item Master item yet (typed by hand on the requisition), so its store stock can't be checked or issued. Send it to procurement; Store gives it an item code when the goods arrive (GRN)." For an Item Master line it returns the stock at the line's Ship To store, the total over all stores, and every store with available stock, largest first (`backend/app/modules/p2p/routes/p2p_requests.py:2077`, `backend/app/modules/p2p/routes/p2p_requests.py:2093`, `backend/app/modules/p2p/routes/p2p_requests.py:2094`, `backend/app/modules/p2p/routes/p2p_requests.py:1939`, `backend/app/modules/p2p/routes/p2p_requests.py:2111`). The detail page runs it automatically for every pending line (`frontend/src/app/dashboard/p2p/[id]/page.tsx:501`).

**Issue from stock** (`POST /p2p/requests/{id}/items/{item_id}/issue-from-stock`):

1. A comment is required: 400 "Add a comment before issuing — e.g. who received it or where it was handed over. It is recorded on the material issue and the requisition history." (`backend/app/modules/p2p/routes/p2p_requests.py:2139`).
2. The user needs View on Purchase Requisitions and Create on the Stock check & issue feature (`backend/app/modules/p2p/routes/p2p_requests.py:2144`, `backend/app/modules/p2p/routes/p2p_requests.py:2145`).
3. Only an admin, or the Store Manager picked on this requisition, may issue: 403 "Only the Store Manager picked on this requisition can issue its items from store stock." (`backend/app/modules/p2p/routes/p2p_requests.py:2074`). See Open questions on how that Store Manager is set.
4. The store location must exist (404) and lie in the issuer's Store data scope (`backend/app/modules/p2p/routes/p2p_requests.py:2161`, `backend/app/modules/p2p/routes/p2p_requests.py:2163`).
5. The line must be an Item Master line, else 409 with the typed-line text above. The line is locked while it is decided. A line that is not `pending` answers 409 (`backend/app/modules/p2p/routes/p2p_requests.py:2151`, `backend/app/modules/p2p/routes/p2p_requests.py:2159`, `backend/app/modules/p2p/routes/p2p_requests.py:2159`).
6. The quantity defaults to the line quantity. Zero or less answers 422 "Quantity must be greater than zero". More than the line quantity answers 422 "Quantity (...) cannot exceed the PR item's requested quantity (...)" (`backend/app/modules/p2p/routes/p2p_requests.py:2172`, `backend/app/modules/p2p/routes/p2p_requests.py:2172`, `backend/app/modules/p2p/routes/p2p_requests.py:2172`).
7. A Store material issue is created with a new issue number, the store, the requisition's requester as requester, the requisition's project label, today's date, the issuer, remarks "Issued against P2P request <number>, item '<name>'. <comment>", and the link `p2p_request_id`. It has one line with the item and quantity. It has no issue type (`backend/app/modules/p2p/routes/p2p_requests.py:2184`, `backend/app/modules/p2p/routes/p2p_requests.py:2184`).
8. The stock ledger posts a movement of type `issue` with reference type `p2p_request`. If the ledger refuses, the call rolls back and answers 409 with the ledger's text (`backend/app/modules/p2p/routes/p2p_requests.py:2188`, `backend/app/modules/p2p/routes/p2p_requests.py:2193`).
9. A full issue sets the line to `stock_issued`. A partial issue splits the line: the issued part is fulfilled from stock and the line goes to `sent_to_procurement` with `issued_qty` set, so only the shortfall is bought. The line records the store and the issue (`backend/app/modules/p2p/routes/p2p_requests.py:2204`, `backend/app/modules/p2p/routes/p2p_requests.py:2204`, `backend/app/modules/p2p/routes/p2p_requests.py:2204`).
10. The audit entry is `item_issued_from_stock`. The requester is told with the type `p2p_request_item_issued_from_stock` (bell) (`backend/app/modules/p2p/routes/p2p_requests.py:2210`, `backend/app/modules/p2p/routes/p2p_requests.py:2231`).
11. If the requisition is `approved` and every line is `stock_issued` or has nothing left to buy, the requisition is closed at once with the audit entry `closed` (`backend/app/modules/p2p/routes/p2p_requests.py:2215`).

On the screen the issue button reads "Issue from Stock", or "Issue N & Buy M" for a partial issue. It shows only for an admin or the picked Store Manager with Create on the feature. Others see "Waiting for the Store Manager to issue from stock" (`frontend/src/app/dashboard/p2p/[id]/page.tsx:351`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1023`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1033`).

**Send to procurement** (`POST /p2p/requests/{id}/items/{item_id}/send-to-procurement`). It needs Edit on Purchase Requisitions and Edit on the Stock check & issue feature. The user must be the line's purchaser or have the requisition inside the Edit data scope (403 otherwise). A line that is not `pending` answers 409. The line becomes `sent_to_procurement`, the audit entry is `item_sent_to_procurement`, and the role event `pr_to_procurement` is sent (`backend/app/modules/p2p/routes/p2p_requests.py:2239`, `backend/app/modules/p2p/routes/p2p_requests.py:2242`, `backend/app/modules/p2p/routes/p2p_requests.py:2260`, `backend/app/modules/p2p/routes/p2p_requests.py:2259`). The screen button is hidden when one store covers the whole quantity (`frontend/src/app/dashboard/p2p/[id]/page.tsx:1039`).

### Reject, cancel, close

**Reject an approved requisition.** `POST /p2p/requests/{id}/reject` accepts the statuses `submitted`, `approved` and `po_raised`, else 409 "Cannot reject a PR with status '...'" (`backend/app/modules/p2p/routes/p2p_requests.py:1710`). For an `approved` requisition the purchase team rejects it before a PO exists:

- The user needs Reject on Purchase Requisitions and the requisition inside the Edit data scope, or the Purchase Desk. An admin has no extra right here (`backend/app/modules/p2p/routes/p2p_requests.py:471`).
- A reason is required: 422. A requisition that has a PO that is not cancelled answers 409 "<number> already has a PO. Cancel or reject the PO first; a requisition with a PO can't be rejected." (`backend/app/modules/p2p/routes/p2p_requests.py:1745`, `backend/app/modules/p2p/routes/p2p_requests.py:1747`).
- The status becomes `rejected` with `rejected_by_role` = `purchase_team`. The requester gets the notice type `p2p_request_rejected` (`backend/app/modules/p2p/routes/p2p_requests.py:1753`, `backend/app/modules/p2p/routes/p2p_requests.py:1753`).
- The detail page has no button for this. Its Reject button shows only for a `submitted` requisition that is not on the engine (`frontend/src/app/dashboard/p2p/[id]/page.tsx:578`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:578`).

**Cancel.** `POST /p2p/requests/{id}/cancel` needs Cancel on Purchase Requisitions (`backend/app/modules/p2p/routes/p2p_requests.py:1799`).

| Condition | HTTP | Source |
|---|---|---|
| The user is not the requester and the requisition is outside the Edit data scope | 403 | `backend/app/modules/p2p/routes/p2p_requests.py:1808` |
| Status `closed`, `rejected` or `cancelled` | 409 "This requisition is already <status>— there is nothing left to cancel." | `backend/app/modules/p2p/routes/p2p_requests.py:1812` |
| Status `po_raised`, or a PO was sent for approval and is not released | 409, a PO approver must reject it, or the purchaser withdraw it | `backend/app/modules/p2p/routes/p2p_requests.py:1815` |
| Status `partially_received` | 409, Purchase can short-close it instead | `backend/app/modules/p2p/routes/p2p_requests.py:1818` |
| Status `received` | 409, Purchase can close it instead | `backend/app/modules/p2p/routes/p2p_requests.py:1820` |
| Status `po_approved` and the user is not an admin and lacks Cancel on Purchase Orders | 403 | `backend/app/modules/p2p/routes/p2p_requests.py:1822`, `backend/app/modules/p2p/routes/p2p_requests.py:1822` |
| Status `po_approved` without a reason | 400 | `backend/app/modules/p2p/routes/p2p_requests.py:1822` |
| Status `po_approved` and a goods receipt is still awaiting quality inspection | 409 | `backend/app/modules/p2p/routes/p2p_requests.py:1822` |

A cancel withdraws the live approval request, sets `cancelled`, stores the reason, and cancels every PO of the requisition that is not cancelled (a draft PO dies with its requisition). The requester is told when someone else cancelled (`backend/app/modules/p2p/routes/p2p_requests.py:1840`, `backend/app/modules/p2p/routes/p2p_requests.py:1847`, `backend/app/modules/p2p/routes/p2p_requests.py:1846`, `backend/app/modules/p2p/routes/p2p_requests.py:1684`). The reason is optional unless the status is `po_approved`. A cancel of a `submitted` requisition withdraws the engine request while the status is still `submitted`. The decision handler then treats the outcome as a return: it sets `returned`, writes the audit entry `returned` and calls `p2p_notify.pr_decided` with the outcome "cancelled"; the route then sets `cancelled`. The history therefore shows a `returned` entry before the `cancelled` entry (`backend/app/modules/p2p/routes/p2p_requests.py:1840`, `backend/app/modules/p2p/routes/p2p_requests.py:1841`, `backend/app/modules/organization/services/approval_engine.py:791`, `backend/app/modules/organization/services/approval_engine.py:1084`, `backend/app/modules/p2p/approvals.py:247`, `backend/app/modules/p2p/approvals.py:242`). The detail page offers Cancel for the statuses `submitted`, `returned`, `approved`, `vendor_quotations`, `technical_evaluation`, `commercial_evaluation`, `vendor_selected` and `po_drafted`, and for `po_approved` only with Cancel on Purchase Orders (`frontend/src/app/dashboard/p2p/[id]/page.tsx:79`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:601`). The server does not refuse a `draft` in the cancel route, but the detail page offers Discard Draft for drafts instead.

**Close and short-close.** `POST /p2p/requests/{id}/close` needs Edit on Purchase Requisitions, Edit on the Close / short-close feature, and the requisition inside the Edit data scope (`backend/app/modules/p2p/routes/p2p_requests.py:2341`, `backend/app/modules/p2p/routes/p2p_requests.py:2353`, `backend/app/modules/p2p/routes/p2p_requests.py:2356`).

- Only `received` or `partially_received` can be closed, else 409 "Only a received or partially received requisition can be closed (current status: ...). ..." (`backend/app/modules/p2p/routes/p2p_requests.py:2360`).
- A `partially_received` requisition is short-closed and needs a reason: 400 "Only part of this order has been received. Give a reason to short-close it ...; the unreceived quantity is written off and no more goods can be received against this PO." (`backend/app/modules/p2p/routes/p2p_requests.py:2362`).
- The requisition row is locked (409 when another purchaser is working it), then rechecked (`backend/app/modules/p2p/routes/p2p_requests.py:2368`, `backend/app/modules/p2p/po_split.py:104`).
- A PO that is a draft or still in approval blocks the close (409). A short-close is also blocked while a goods receipt awaits quality inspection (409) (`backend/app/modules/p2p/routes/p2p_requests.py:2372`, `backend/app/modules/p2p/routes/p2p_requests.py:2375`).
- A short-close writes off what was never ordered, line by line, in `short_closed_qty` with the reason, the user and the time (`backend/app/modules/p2p/routes/p2p_requests.py:2388`).
- The status becomes `closed` with `closed_by_id` and `closed_at`. The audit entry is `short_closed` or `closed`. The requester gets the notice type `p2p_request_closed` (`backend/app/modules/p2p/routes/p2p_requests.py:2391`, `backend/app/modules/p2p/routes/p2p_requests.py:2405`, `backend/app/modules/p2p/routes/p2p_requests.py:2405`).
- On the detail page the button reads "Close Requisition", or "Short-close Requisition" for a partly received one (`frontend/src/app/dashboard/p2p/[id]/page.tsx:628`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:733`).

### Line short-close and the progress tracker

**Short-close one line** (`POST /p2p/requests/{id}/lines/{item_id}/short-close`). The purchaser writes off the quantity of one line that has not been ordered (`backend/app/modules/p2p/routes/pr_lines.py:293`).

- The user needs View on Purchase Requisitions and Edit on the Close / short-close feature. The requisition must be with procurement (`is_procurement_open`), else 409 (`backend/app/modules/p2p/routes/pr_lines.py:312`, `backend/app/modules/p2p/routes/pr_lines.py:313`, `backend/app/modules/p2p/routes/pr_lines.py:116`).
- The reason has at least 5 characters, else 422. A quantity of zero or less answers 422. An empty quantity writes off everything not yet ordered (`backend/app/modules/p2p/routes/pr_lines.py:54`, `backend/app/modules/p2p/routes/pr_lines.py:105`, `backend/app/modules/p2p/routes/pr_lines.py:317`).
- The line must be the user's own line, or the user must hold All purchasers' lines (Edit): 403 "'<item>' is assigned to <purchaser>. Ask the Purchase head to reassign it, or ask <purchaser> to short-close it." (`backend/app/modules/p2p/routes/pr_lines.py:143`, `backend/app/modules/p2p/routes/pr_lines.py:323`).
- Nothing open to order answers 409. More than the open quantity answers 422 (`backend/app/modules/p2p/routes/pr_lines.py:331`, `backend/app/modules/p2p/routes/pr_lines.py:354`).
- Awards above the new buy quantity are trimmed, never below what is already on a PO. A vendor already sent to Accounts keeps its awards, and the call is refused until the purchaser asks to reopen (`backend/app/modules/p2p/routes/pr_lines.py:376`, `backend/app/modules/p2p/routes/pr_lines.py:405`).
- The requisition closes by itself when nothing is left to buy and nothing was bought. The requester gets a bell notice. The line's purchaser gets one when someone else acted (`backend/app/modules/p2p/routes/pr_lines.py:501`, `backend/app/modules/p2p/routes/pr_lines.py:511`, `backend/app/modules/p2p/routes/pr_lines.py:513`).

Moving a line to another purchaser is described in [purpose-and-buyers.md](purpose-and-buyers.md).

**Line progress.** The state of a line is derived on every read and never stored (`backend/app/modules/p2p/line_progress.py:1`). The figures are: buy quantity (quantity minus issued minus short-closed), ordered, released, accepted, rejected, open to order, and pending receipt (`backend/app/modules/p2p/line_progress.py:9`).

| State | Label | Source |
|---|---|---|
| `awaiting_stock_decision` | Waiting for stock check | `backend/app/modules/p2p/line_progress.py:36` |
| `issued_from_stock` | Issued from stock | `backend/app/modules/p2p/line_progress.py:37` |
| `to_quote` | With purchaser - RFQ not sent yet | `backend/app/modules/p2p/line_progress.py:38` |
| `quoting` | Waiting for vendor quotes | `backend/app/modules/p2p/line_progress.py:39` |
| `awarded` | Vendor chosen - PO to upload | `backend/app/modules/p2p/line_progress.py:40` |
| `po_in_approval` | PO in approval (shown "PO being prepared" when only drafts exist) | `backend/app/modules/p2p/line_progress.py:41`, `backend/app/modules/p2p/line_progress.py:132` |
| `with_vendor` | With vendor | `backend/app/modules/p2p/line_progress.py:42` |
| `partly_received` | Partly received | `backend/app/modules/p2p/line_progress.py:43` |
| `received` | Received | `backend/app/modules/p2p/line_progress.py:44` |
| `short_closed` | Closed short | `backend/app/modules/p2p/line_progress.py:45` |

Label variants (`backend/app/modules/p2p/line_progress.py:140`):

- An `awarded` line whose latest PO was rejected by its approvers shows "Vendor chosen - PO rejected, upload again" (`backend/app/modules/p2p/line_progress.py:49`, `backend/app/modules/p2p/line_progress.py:130`).
- A `po_in_approval` line that has draft POs only shows "PO being prepared" (`backend/app/modules/p2p/line_progress.py:131`).
- A `to_quote`, `quoting` or `awarded` line with part of its quantity already ordered gets " (part already ordered)" added (`backend/app/modules/p2p/line_progress.py:133`).
- A line ordered above its buy quantity gets " - ordered above need" added, and its `over_ordered` flag is set (`backend/app/modules/p2p/line_progress.py:136`, `backend/app/modules/p2p/line_progress.py:102`, `backend/app/modules/p2p/line_progress.py:321`).

**Tracker** (`GET /p2p/requests/{id}/tracker`). It shows the PR approval trail, then per line the purchaser, RFQ, PO with its approval, goods receipts, and the ordered, accepted and pending quantities. It carries no prices. A draft returns an empty tracker. Since 2026-12-07 the vendor name of a PO is shown to everyone who may open the requisition; the approvers' comments of a PO are still shown only to people who may see PO commercials and who own or approve that PO, or see all lines (`backend/app/modules/p2p/routes/pr_lines.py:582`, `backend/app/modules/p2p/routes/pr_lines.py:698`). Each line also carries `expected_delivery` (the earliest expected delivery of its live POs, in approval up to partly received, that still owe goods) and `received_qty` (received on GRNs, goods still in quality check included, reversed GRNs counted 0). The tracker shows them as Expected delivery and Received so far; the former Received column is now called Accepted (goods received and passed quality check) (`backend/app/modules/p2p/routes/pr_lines.py:76`, `backend/app/modules/p2p/routes/pr_lines.py:694`, `backend/app/modules/p2p/routes/pr_lines.py:715`, `frontend/src/components/p2p/PrTracker.tsx:442`, `frontend/src/components/p2p/PrTracker.tsx:446`). The detail page shows the tracker for every requisition that is not a draft (`frontend/src/app/dashboard/p2p/[id]/page.tsx:1118`). Each PO card also reports late days, whether the viewer may change the delivery date, the terms-page work state, and whether it was sent to the vendor (`backend/app/modules/p2p/routes/pr_lines.py:627`, `backend/app/modules/p2p/routes/pr_lines.py:684`).

**Change the delivery date of a PO** (`POST /p2p/requests/{id}/pos/{po_id}/delivery-date`). While the goods of a PO are still awaited (stages `with_vendor`, `partly_received`) the PO's purchaser or the Purchase head (All purchasers' lines Edit, or an admin) enters the date the vendor now promises, with a reason of at least 5 characters, no earlier than today. No approval is needed. The audit entry is `po_delivery_redated`, line dates that carried the old date move with it, and the requester gets a bell notice of type `p2p_po_delivery_redated` (`backend/app/modules/p2p/routes/pr_lines.py:444`, `backend/app/modules/p2p/routes/pr_lines.py:415`, `backend/app/core/events/direct_supply_finance.py:76`).

### My Lines

`GET /p2p/my-lines` is the purchaser's worklist: the lines the purchaser must still quote, order or chase (`backend/app/modules/p2p/routes/my_lines.py:97`).

- The user needs View on Purchase Requisitions and View on the My Lines feature (`backend/app/modules/p2p/routes/my_lines.py:111`, `backend/app/modules/p2p/routes/my_lines.py:111`).
- A purchaser sees the lines whose purchaser they are: the line's own purchaser, else the requisition's main purchaser. Another purchaser's lines, all lines, and the unassigned lines (`buyer_id=0`) need the right to see all lines: All purchasers' lines (View or Edit), or the purchaser status (Purchase Desk and Create on R.F.Q.). Otherwise 403 "You can see only your own lines. ..." (`backend/app/modules/p2p/routes/my_lines.py:112`, `backend/app/modules/p2p/routes/my_lines.py:112`, `backend/app/modules/p2p/po_split.py:59`, `backend/app/modules/p2p/po_split.py:62`).
- Only requisitions with a procurement-open status, inside the Procurement data scope, appear. Finished lines (`received`, `short_closed`, `issued_from_stock`) show only when that state is asked for by name (`backend/app/modules/p2p/routes/my_lines.py:111`, `backend/app/modules/p2p/routes/my_lines.py:55`, `backend/app/modules/p2p/routes/my_lines.py:111`).
- Filters: state, search (PR number, item code or name, part code, charged-to), one requisition, Urgent only, Overdue (past the required date). Page size 100 by default, at most 500. Rows are sorted by PR number in natural order, then line. The response carries counts per state and no prices (`backend/app/modules/p2p/routes/my_lines.py:97`, `backend/app/modules/p2p/routes/my_lines.py:111`, `backend/app/modules/p2p/routes/my_lines.py:158`, `backend/app/modules/p2p/routes/my_lines.py:174`, `backend/app/modules/p2p/routes/my_lines.py:224`).
- The page shows one row per requisition, item category and purchaser. The row opens on its PR number and shows the lines below it with their ordered and received quantities. Only the All count chip remains; the per-stage chips were removed, each line still shows its stage in the table. Urgent only and Overdue stay as chips. A line can be moved to another purchaser or short-closed from the opened row (`frontend/src/app/dashboard/p2p/my-lines/page.tsx:33`, `frontend/src/app/dashboard/p2p/my-lines/page.tsx:229`, `frontend/src/app/dashboard/p2p/my-lines/page.tsx:231`, `frontend/src/app/dashboard/p2p/my-lines/page.tsx:232`). The response still carries counts per state (`backend/app/modules/p2p/routes/my_lines.py:224`).

### Attachments

- Upload: `POST /p2p/requests/{id}/attachments`. The requester with Create may upload to their own requisition. Anyone else needs Edit. The Attachments feature (Create) is required. A user other than the requester also needs the requisition inside the Edit data scope (403). `doc_type` must be `supporting`, `specification` or `po_document`, else 400. `item_id` must be a line of the requisition, else 400. When no SharePoint site is configured the call answers 503 "SharePoint site is not configured". Files go to SharePoint, and the audit entry is `attachment_added` (`backend/app/modules/p2p/routes/p2p_requests.py:2425`, `backend/app/modules/p2p/routes/p2p_requests.py:2425`, `backend/app/modules/p2p/routes/p2p_requests.py:2438`, `backend/app/modules/p2p/routes/p2p_requests.py:2441`, `backend/app/modules/p2p/models/p2p_request_attachment.py:14`). A file uploaded against a line is stored under the item's name (the part before the typed-line separator, at most 150 characters) with its own extension, and the audit entry names the line and the files (`backend/app/modules/p2p/routes/p2p_requests.py:2425`, `backend/app/modules/p2p/routes/p2p_requests.py:2475`).
- The web form attaches files per line as `specification`, up to 10 files per line, after the requisition is saved. If an upload fails, the requisition stays saved and a dialog lists the files that did not upload (`frontend/src/app/dashboard/p2p/new/page.tsx:93`, `frontend/src/app/dashboard/p2p/new/page.tsx:604`, `frontend/src/app/dashboard/p2p/new/page.tsx:604`).
- View, preview and download: anyone who may open the requisition and holds View on the Attachments feature. A missing file answers 404 "This file is no longer on the requisition — refresh the page to see its current files." (`backend/app/modules/p2p/routes/p2p_requests.py:2495`, `backend/app/modules/p2p/routes/p2p_requests.py:2495`).
- Delete: `DELETE /p2p/requests/{id}/attachments/{attachment_id}`. Only a file the user uploaded (admins any), with the Attachments feature (Delete). After the requisition leaves `submitted` and `returned`, only the Purchase Desk, or a non-requester with Edit and the Edit data scope, may remove a file: 409 "Attachments are locked once the requisition is approved (...) — ask Purchase (or an admin) to remove it." (`backend/app/modules/p2p/routes/p2p_requests.py:2556`, `backend/app/modules/p2p/routes/p2p_requests.py:2556`, `backend/app/modules/p2p/routes/p2p_requests.py:2561`). No screen calls it (section 9).

### Notify people

The requester may name people of any department to be told that the requisition was raised. They are informed and never approve (`backend/app/modules/p2p/pr_notify_people.py:1`).

- The list is saved with the requisition, as a draft or not. At most 25 people: 400 "You picked N people to notify — at most 25 can be named on one requisition. ..." The request schema allows up to 50 and the server limit is 25 (`backend/app/modules/p2p/pr_notify_people.py:23`, `backend/app/modules/p2p/pr_notify_people.py:37`, `backend/app/modules/p2p/schemas/p2p_request.py:161`).
- The requester is never on the list. An unknown person or an inactive person answers 400 and asks to remove them (`backend/app/modules/p2p/pr_notify_people.py:35`, `backend/app/modules/p2p/pr_notify_people.py:45`, `backend/app/modules/p2p/pr_notify_people.py:48`). When the client sends no list, the saved list is kept (`backend/app/modules/p2p/pr_notify_people.py:31`).
- Each person is told once, when the requisition leaves draft (`notified_at`). Someone added later is told at the next submit. The notice has the title "Purchase requisition <number> raised — for your information" and the type `p2p_request_notify`, default channel bell (`backend/app/modules/p2p/pr_notify_people.py:68`, `backend/app/modules/p2p/pr_notify_people.py:81`, `backend/app/core/events/direct_supply_finance.py:22`).
- A person on the list may open the requisition read-only whatever their data scope says. Action routes still refuse them (`backend/app/modules/p2p/access.py:152`, `backend/app/modules/p2p/access.py:172`, `backend/app/modules/p2p/routes/p2p_requests.py:451`).

### Other requisition routes

| Route | Behaviour | Source |
|---|---|---|
| `GET /p2p/requests/{id}/audit/{log_id}/document` | The Tally PO PDF as uploaded at that point of the history. Needs View on the History feature (when the user has View on the tab) and View on the Purchase Orders feature `po_document`. Only people who may see PO commercials open it, else 403 "The PO document shows the vendor's prices — only Purchase and the PO approvers can open it." A history entry with no PO document answers 404 | `backend/app/modules/p2p/routes/p2p_requests.py:1456`, `backend/app/modules/p2p/routes/p2p_requests.py:1467`, `backend/app/modules/p2p/routes/p2p_requests.py:1467`, `backend/app/modules/p2p/routes/p2p_requests.py:1474` |
| `PUT /p2p/requests/{id}/project-head` | Adds or changes the Project Head after the requisition was raised (rules in [purpose-and-buyers.md](purpose-and-buyers.md)). Audit entry `project_head_set` | `backend/app/modules/p2p/routes/p2p_requests.py:1498`, `backend/app/modules/p2p/routes/p2p_requests.py:1538` |
| `GET /p2p/requests/approver-flags` | Tells whether the viewer approves requisitions or POs at all, from the engine steps and the old routing tables. Any signed-in user | `backend/app/modules/p2p/routes/p2p_requests.py:1352`, `backend/app/modules/p2p/routes/p2p_requests.py:1353` |
| `GET /p2p/requests/by-po/{po_id}` | The requisition of a PO. The approval engine links a PO approval to it. 404 when the PO is missing or has no requisition. Same view access as the requisition itself | `backend/app/modules/p2p/routes/p2p_requests.py:1366`, `backend/app/modules/p2p/routes/p2p_requests.py:1375` |
| `POST /p2p/requests/{id}/approve-po` | Approves one PO of the requisition. Needs View on Purchase Orders. The status must be `po_raised`, else 409 "Only a PO raised request can be approved (current status: ...)". A PO still on the old route is moved into the workflow first (409). With several POs waiting, `po_id` names the one, else 409. The engine decides, and the comment is mandatory | `backend/app/modules/p2p/routes/p2p_requests.py:1635`, `backend/app/modules/p2p/routes/p2p_requests.py:1654`, `backend/app/modules/p2p/routes/p2p_requests.py:1654`, `backend/app/modules/p2p/routes/p2p_requests.py:1655`, `backend/app/modules/p2p/routes/p2p_requests.py:1662`, `backend/app/modules/p2p/routes/p2p_requests.py:1662` |
| `POST /p2p/requests/{id}/reject`, status `po_raised` | Rejects the pending PO through the same route as the requisition reject. Needs View on Purchase Orders. A PO still on the old route is moved into the workflow first (409). `po_id` names the PO when several wait. The reason is required (422). A rejection cancels only that PO | `backend/app/modules/p2p/routes/p2p_requests.py:1726`, `backend/app/modules/p2p/routes/p2p_requests.py:1730`, `backend/app/modules/p2p/routes/p2p_requests.py:1730`, `backend/app/modules/p2p/approvals.py:290` |

The PO side of these routes is described in the purchase order document of this module.

### Excel export and import (PR transfer)

**Export** (`GET /p2p/requests/export`) needs Export on Purchase Requisitions. It returns the ticked requisitions (`ids`), or every visible requisition narrowed by status, category, search and a From-To range on the request date. PR numbers run ascending. The file `purchase_requisitions.xlsx` has one bold row per requisition and, under it, one row per line (a line split over several POs gets one row per PO); Excel's outline +/- collapses the lines, and every row carries the PR number. The requisition columns are PR No., Line, Request Date, PR Status, Purpose, Charged To, Department, Requested By, Priority, Required By, Requirement Type, Purchaser, Approvers, Approval Comments, PR Attachments, Remarks, PO Value. The line columns are Item Code, Item, Make, Part Code, Unit, Quantity, Project / Inhouse, Item Category, Ship To, Stock, Line Stage, Issued from Stock, Line Attachments, RFQ No., PO No., PO Status, Vendor, PO Date, Delivery By, PO Qty, Received Qty, Pending Qty. The columns Unit Price and PO Line Value, and the PO Value cell, are filled only for a caller who holds the Prices switch (Purchase Requisitions, or Purchase Orders for a caller who reaches requisitions only through that tab); the header cells stay (`backend/app/modules/p2p/routes/pr_transfer.py:76`, `backend/app/modules/p2p/routes/pr_transfer.py:76`, `backend/app/modules/p2p/routes/pr_transfer.py:76`, `backend/app/modules/p2p/pr_export.py:29`, `backend/app/modules/p2p/pr_export.py:31`, `backend/app/modules/p2p/pr_export.py:34`, `backend/app/modules/p2p/pr_export.py:89`). If none of the ticked requisitions is visible, the call answers 404 "None of the selected requisitions exist or are visible to you — refresh the list." (`backend/app/modules/p2p/routes/pr_transfer.py:76`).

**Import** (`POST /p2p/requests/import`) needs Create. Importing raises requisitions, and no Import action exists on this tab (`backend/app/modules/p2p/routes/pr_transfer.py:110`, `backend/app/modules/p2p/routes/pr_transfer.py:131`).

- The template is `purchase_requisition_import_template.csv`. The columns are PR Ref*, Category Code*, Project Type*, Project*, Required By, Requirement Type, Priority, Remarks, Item Code*, Make, Quantity*, Project / Inhouse*, Ship To (`backend/app/modules/p2p/routes/pr_transfer.py:116`, `backend/app/modules/p2p/routes/pr_transfer.py:116`).
- Rows with the same PR Ref become one requisition. An empty PR Ref, an invalid category code, a project type other than `existing` or `new`, an invalid requirement type, a quantity of zero or less, a Project / Inhouse other than Project or Inhouse, an empty item code, or an item code that is not in the Item Master is reported for that requisition with the row number. The reason texts name the fix (`backend/app/modules/p2p/routes/pr_transfer.py:149`, `backend/app/modules/p2p/routes/pr_transfer.py:149`, `backend/app/modules/p2p/routes/pr_transfer.py:149`).
- Priority reads `urgent`, `critical` and `high` as Urgent, and anything else as Standard (`backend/app/core/priority.py:21`, `backend/app/core/priority.py:31`).
- Each group is created by the same function as the form, so it goes through the same approval. A rejected group is reported and the others continue. Created requisitions are not rolled back when a later group fails (`backend/app/modules/p2p/routes/pr_transfer.py:182`, `backend/app/modules/p2p/routes/pr_transfer.py:184`, `backend/app/modules/p2p/routes/pr_transfer.py:190`).
- The file has no Purpose column. Imported requisitions therefore have no purpose and follow the older project rules (section 3, "Line and header validation"). A role that limits the Purpose cannot import: 422 "Your role limits the Purpose of requisitions, and the import file has no Purpose column —..." (`backend/app/modules/p2p/routes/pr_transfer.py:130`, `backend/app/modules/p2p/routes/pr_transfer.py:177`).
- Limits: 10 MB per file (413) and 5000 rows (422) (`backend/app/core/import_limits.py:16`, `backend/app/modules/erp/importing.py:21`, `backend/app/modules/erp/importing.py:125`).
- The Export and Import buttons show on the list for the Export and Create ticks (`frontend/src/app/dashboard/p2p/page.tsx:100`, `frontend/src/app/dashboard/p2p/page.tsx:104`).

## 4. Who can do what

Permission ids are `p2p:<tab>:<action>` for tab actions and `p2p:<tab>.<feature>:<action>` for features (`backend/app/core/permission_registry.py:98`, `backend/app/core/features/p2p.py:16`). Admins pass every check except where stated. The full list is in the [permission reference](../../03-reference/permissions.md).

Data scope: the Procurement data scope applies to every list and record. A requisition belongs to its requester ("own") and, for "assigned", to its main purchaser and the purchaser of any line; the department column serves the department scope. Approvers, delegates, people on the notify list (read-only) and Accounts staff who make POs (read-only, once an RFQ of the requisition was sent to Accounts) are added on top (`backend/app/modules/p2p/access.py:52`, `backend/app/modules/p2p/access.py:172`, `backend/app/modules/p2p/access.py:172`). A role that sets no scope gets the default scope "Own + assigned" (`backend/app/core/config.py:63`).

| Action | Permission | Data scope and record rule | Source |
|---|---|---|---|
| Call any requisition route | View on `p2p:purchase_requisitions` or View on `p2p:purchase_orders` | 403 "You don't have 'View' permission on Procurement › Purchase Requisitions (or › Purchase Orders), so you can't open requisitions - even ones you are named to approve. ..." | `backend/app/modules/p2p/routes/p2p_requests.py:163` |
| Open a requisition | as above | Draft: requester or admin. Otherwise the user sees every requisition (Purchase Desk, or the All segment feature), or is the requester, an approver, the Project Head, the Plant Head, a purchaser of the requisition or of a line, a notify person, an Accounts PO maker with a hand-off, or an engine approver | `backend/app/modules/p2p/routes/p2p_requests.py:435` |
| Raise a requisition | Create `p2p:purchase_requisitions:create` | none beyond the app access `p2p` | `backend/app/modules/p2p/routes/p2p_requests.py:664` |
| Free stock on the form | Create on Purchase Requisitions | none | `backend/app/modules/p2p/routes/p2p_requests.py:1133` |
| Edit | The requester (until the first approver acts), an admin, or Edit on Purchase Requisitions | Edit data scope (a role that sets none gets own + assigned) | `backend/app/modules/p2p/routes/p2p_requests.py:936`, `backend/app/modules/p2p/routes/p2p_requests.py:947`, `backend/app/modules/p2p/routes/p2p_requests.py:217` |
| Submit a draft | Create | requester only | `backend/app/modules/p2p/routes/p2p_requests.py:2316` |
| Resubmit a returned requisition | Submit `p2p:purchase_requisitions:submit` | requester, or Edit data scope | `backend/app/modules/p2p/routes/p2p_requests.py:2312` |
| Approve, reject, return (PR stage) | View on Purchase Requisitions | The named approver of the current stage, a delegate or an escalation target. Not an admin | `backend/app/modules/p2p/routes/p2p_requests.py:1599`, `backend/app/modules/organization/services/approval_engine.py:978` |
| Reject an approved requisition | Reject `p2p:purchase_requisitions:reject` | Edit data scope, or Purchase Desk | `backend/app/modules/p2p/routes/p2p_requests.py:471` |
| Cancel | Cancel `p2p:purchase_requisitions:cancel` (and `p2p:purchase_orders:cancel` at `po_approved`) | requester, or Edit data scope, or Purchase Desk | `backend/app/modules/p2p/routes/p2p_requests.py:1822`, `backend/app/modules/p2p/routes/p2p_requests.py:1822`, `backend/app/modules/p2p/routes/p2p_requests.py:1826` |
| Discard a draft | none declared | requester or admin | `backend/app/modules/p2p/routes/p2p_requests.py:1871` |
| See the stock check | View, plus `p2p:purchase_requisitions.fulfilment:view` | data scope | `backend/app/modules/p2p/routes/p2p_requests.py:2089` |
| Issue from stock | View, plus `p2p:purchase_requisitions.fulfilment:create` | The Store Manager picked on the requisition, or admin. Store location inside the issuer's Store data scope | `backend/app/modules/p2p/routes/p2p_requests.py:2145`, `backend/app/modules/p2p/routes/p2p_requests.py:2089` |
| Send a line to procurement | Edit, plus `p2p:purchase_requisitions.fulfilment:edit` | line purchaser, or Edit data scope | `backend/app/modules/p2p/routes/p2p_requests.py:2248`, `backend/app/modules/p2p/routes/p2p_requests.py:2248` |
| Close or short-close | Edit, plus `p2p:purchase_requisitions.close:edit` | Edit data scope | `backend/app/modules/p2p/routes/p2p_requests.py:2354` |
| Short-close a line | View, plus `p2p:purchase_requisitions.close:edit` | own line, or `p2p:purchase_requisitions.all_lines:edit` | `backend/app/modules/p2p/routes/pr_lines.py:302`, `backend/app/modules/p2p/routes/pr_lines.py:144` |
| My Lines | View, plus `p2p:purchase_requisitions.my_lines:view` | own lines; others need All purchasers' lines or purchaser status | `backend/app/modules/p2p/routes/my_lines.py:110` |
| Attachments: upload, view, delete | `p2p:purchase_requisitions.attachments:create`, `:view`, `:delete` (upload also Create for own, or Edit) | requester or Edit data scope; delete only own files | `backend/app/modules/p2p/routes/p2p_requests.py:2432`, `backend/app/modules/p2p/routes/p2p_requests.py:2490`, `backend/app/modules/p2p/routes/p2p_requests.py:2551` |
| Read the history | `p2p:purchase_requisitions.history:view` (checked when the user has View on the tab) | data scope | `backend/app/modules/p2p/routes/p2p_requests.py:1427` |
| See the PO block and PO values | `p2p:purchase_requisitions.purchase_order:view`, and prices need `p2p:purchase_requisitions.prices:view` | PO commercials only for Purchase Desk, admins, company-wide PO approvers, purchasers and PO approvers of this requisition | `backend/app/modules/p2p/routes/p2p_requests.py:411`, `backend/app/modules/p2p/routes/p2p_requests.py:353` |
| Export | Export `p2p:purchase_requisitions:export` | visible requisitions only | `backend/app/modules/p2p/routes/pr_transfer.py:69` |
| Import | Create | per requisition, as for create | `backend/app/modules/p2p/routes/pr_transfer.py:131` |

The feature actions inherit a tab action until a role is customised: for example Stock check & issue `view` and `create` inherit tab View, and `edit` inherits tab Edit. The All segment, All purchasers' lines and the Purchase Desk are explicit ticks only, never inherited and never granted by a module wildcard (`backend/app/core/permission_registry.py:330`, `backend/app/core/features/p2p.py:38`, `backend/app/core/features/p2p.py:38`, `backend/app/core/features/p2p.py:47`).

**Who sees which requisitions in the list.** `GET /p2p/requests` returns, newest first, 200 rows by default and at most 1000 (`backend/app/modules/p2p/routes/p2p_requests.py:1162`, `backend/app/modules/p2p/routes/p2p_requests.py:1174`, `backend/app/modules/p2p/routes/p2p_requests.py:1332`):

- A user who sees every requisition (Purchase Desk, or the All segment feature) gets all that the data scope allows. A company-wide PO approver gets the PO-stage statuses. Everyone else gets requisitions they raised, approve, buy (main or line purchaser) or are the Project Head or Plant Head of (`backend/app/modules/p2p/routes/p2p_requests.py:1225`, `backend/app/modules/p2p/routes/p2p_requests.py:1233`, `backend/app/modules/p2p/routes/p2p_requests.py:1238`).
- A user who has only View on Purchase Orders sees only PO-stage statuses (`backend/app/modules/p2p/routes/p2p_requests.py:1192`).
- Another person's draft is never listed (`backend/app/modules/p2p/routes/p2p_requests.py:1309`).
- Filters: status, category, department, project text, priority, required date, search on the PR number, and the project or project unit (`backend/app/modules/p2p/routes/p2p_requests.py:1312`).

The detail page's row values for prices are blanked unless the Prices feature is held (`backend/app/modules/p2p/routes/p2p_requests.py:381`).

## 5. Approvals

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Purchase requisition | `p2p.purchase_requisition` | The stages of the stored workflow. Code default for "Reset to default": holders of `p2p:purchase_requisitions:approve`. The default setup migration names Department head, Project head (picked on the requisition) and the Purchase team | `backend/app/modules/p2p/approvals.py:383`, `backend/app/modules/p2p/default_access.py:139` |
| Purchase order | `p2p.purchase_order` | Not covered here | `backend/app/modules/p2p/approvals.py:456` |

The people who follow the work, and are not approvers, are told with role events: `pr_submitted` (the requisition waits for approval, default bell and Teams, kind approval), `pr_decided` (approved, rejected or returned, bell), `pr_to_procurement` (lines to buy, bell), and `buyer_assigned` (bell). Approvers and the requester, who are already notified directly, are skipped (`backend/app/modules/p2p/notify.py:64`, `backend/app/modules/p2p/notify.py:77`, `backend/app/modules/p2p/notify.py:92`, `backend/app/modules/p2p/notify.py:111`, `backend/app/core/events/p2p.py:15`, `backend/app/core/events/p2p.py:44`, `backend/app/core/events/p2p.py:68`).

Direct notices for requisitions, with their default channels (`backend/app/core/events/direct_supply_finance.py:21`):

| Type | To | When | Default channels |
|---|---|---|---|
| `p2p_request_notify` | The people under Notify | The requisition is submitted | bell |
| `p2p_request_rejected` | The requester | The purchase team rejects an approved requisition | bell |
| `p2p_request_cancelled` | The requester | Someone other than the requester cancels | bell |
| `p2p_request_closed` | The requester | Closed or short-closed | bell |
| `p2p_request_item_issued_from_stock` | The requester | A line is issued from stock | bell |
| `p2p_request_buyer_assigned` | The assigned purchaser | A main purchaser is assigned | bell and Teams |
| `p2p_stock_routing` | Main purchaser and line purchasers | An approved requisition was checked against stock | bell and Teams |

The sources for the sending of these notices are `backend/app/modules/p2p/routes/p2p_requests.py:1764`, `backend/app/modules/p2p/routes/p2p_requests.py:1853`, `backend/app/modules/p2p/routes/p2p_requests.py:2414`, `backend/app/modules/p2p/routes/p2p_requests.py:2231`, `backend/app/modules/p2p/routes/p2p_requests.py:1918`, `backend/app/modules/p2p/routes/p2p_requests.py:2043`.

## 6. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| PR number, requisition raised from the form | `P2P-[YEAR]-[NUMBER]`, number with four digits, one series per year | `backend/app/modules/p2p/service.py:32`, `backend/app/modules/p2p/service.py:32`, `backend/app/modules/p2p/service.py:32` |
| PR number, requisition with a category other than `ITM` (raised from a Service Request, a maintenance work order, or an import with a category) | `P2P-[CATEGORY]-[YEAR]-[NUMBER]`, one series per category and year | `backend/app/modules/p2p/service.py:33` |
| Concurrency | A database advisory lock on the prefix serialises number generation on PostgreSQL | `backend/app/modules/p2p/service.py:14`, `backend/app/modules/p2p/service.py:27` |
| Excel export of requisitions | `purchase_requisitions.xlsx` | `backend/app/modules/p2p/routes/pr_transfer.py:90` |
| CSV import template | `purchase_requisition_import_template.csv` | `backend/app/modules/p2p/routes/pr_transfer.py:116` |
| Approval email | "PR Approval Required —<number>" and the approval email of the engine with the items table | `backend/app/utils/email.py:396`, `backend/app/modules/p2p/approval_mail_lines.py:24` |
| Material issue from stock | A Store issue number, linked to the requisition | `backend/app/modules/p2p/routes/p2p_requests.py:2177` |

The category codes and their labels are in `P2P_CATEGORIES`; `ITM` is "By line item" (`backend/app/modules/p2p/models/p2p_request.py:66`, `backend/app/modules/p2p/models/p2p_request.py:83`). The requisition has no Word or PDF document in the code read for this document.

The history of a requisition is the audit log with entity type `p2p_request`. It shows only entries written after the requisition was created, because a reused id must not show the history of an earlier, deleted requisition (`backend/app/modules/p2p/routes/p2p_requests.py:239`, `backend/app/modules/p2p/routes/p2p_requests.py:1421`, `backend/app/modules/p2p/routes/p2p_requests.py:1431`).

## 7. Links to other modules

| Module | What | Source |
|---|---|---|
| Store | Item Master items are the lines; the line copies name, part code, unit and category; stock balances give the stock check; an issue from stock creates a Store material issue and a ledger movement; a typed line gets its item code on the GRN | `backend/app/modules/p2p/item_link.py:42`, `backend/app/modules/p2p/routes/p2p_requests.py:1946`, `backend/app/modules/p2p/routes/p2p_requests.py:2176`, `backend/app/modules/p2p/routes/p2p_requests.py:2190`, `backend/app/modules/p2p/item_link.py:8` |
| Service requests (ERP) | A service request raises an already approved requisition for its unlinked materials. The approval is skipped. The stock check and line routing run at once (`status="approved"`, then `_route_lines_on_approval`) | `backend/app/modules/erp/routes/service_requests.py:1678`, `backend/app/modules/erp/routes/service_requests.py:1678`, `backend/app/modules/erp/routes/service_requests.py:1705` |
| Service requests (material request) | The engineer says only item and quantity. Free store stock is booked as spare material for Store to issue. The shortfall becomes an approved requisition with Project lines and requirement type Service | `backend/app/modules/erp/routes/service_requests.py:1822`, `backend/app/modules/erp/routes/service_requests.py:1889`, `backend/app/modules/erp/routes/service_requests.py:1892` |
| Maintenance | A work order raises a requisition for spares or an outside service. It goes through the PR approval. It has a category, so the number is category-based | `backend/app/modules/maintenance/routes/wo_procurement.py:146`, `backend/app/modules/maintenance/routes/wo_procurement.py:172` |
| Store (reorder) | The form can be pre-filled from a Store low-stock alert, or from other callers with a session pre-fill. Nothing is submitted until the requester submits | `frontend/src/app/dashboard/p2p/new/page.tsx:298`, `frontend/src/app/dashboard/p2p/new/page.tsx:302` |
| Before-PO receipts (Procurement) | A receipt of goods that arrived before a PO creates a requisition with purpose `stock`, status `vendor_selected` and a locked RFQ | `backend/app/modules/p2p/routes/pre_po_receipts.py:106`, `backend/app/modules/p2p/routes/pre_po_receipts.py:112` |
| Projects | Lines of a Project line are tied to the project (and the unit when derivable). The project picker lists projects at any stage | `backend/app/modules/p2p/order_project_links.py:83`, `backend/app/modules/p2p/routes/p2p_requests.py:623` |
| R&D, Finance | The charge of a requisition (R&D project, internal order, cost centre, sales order, production work order) | `backend/app/modules/p2p/account_assignment.py:25` |
| Organization | The approval engine, workflows, departments and role data scopes | `backend/app/modules/p2p/approvals.py:50`, `backend/app/modules/p2p/access.py:28` |

## 8. Rules and limits

- **Role options.** A role's Visibility rule can limit the purposes and priorities a user may pick. A value outside the rule answers 422 "Purpose '...' isn't available to your role — you can pick: .... Ask an admin to widen it in Organization › Role & Permissions › ... › Visibility." Leaving the purpose empty on a submitted requisition is also refused when the role limits it: 422 "Pick a Purpose — your role allows: ...". On an edit only a changed value is checked (`backend/app/modules/p2p/routes/p2p_requests.py:736`, `backend/app/core/visibility.py:368`, `backend/app/core/visibility.py:368`).
- **Project Head.** For the purposes `customer_order`, `machine_project` and `stock` the server stores a Project Head when one is sent and clears it for any other purpose. The form requires it for Project and Service and offers it for Store requirement. The server never requires it. A Project Head that is not an active user answers 422 "The Project Head picked (user #N) is not an active user - pick another Project Head." The "Project head" stage of the approval workflow sends the approval to that person. `PUT /p2p/requests/{id}/project-head` adds or changes it later (see [purpose-and-buyers.md](purpose-and-buyers.md)) (`backend/app/modules/p2p/routes/p2p_requests.py:772`, `backend/app/modules/p2p/routes/p2p_requests.py:772`, `backend/app/modules/p2p/routes/p2p_requests.py:1506`, `frontend/src/components/p2p/ProjectHeadPicker.tsx:14`).
- **Web form checks.** The form refuses to submit without a purpose, a typed project for `customer_order` and `machine_project`, a Project Head for those purposes, an R&D project for `development`, and a category, name, unit and quantity for each typed line. These checks are in the form. The server does not require the R&D project (see [purpose-and-buyers.md](purpose-and-buyers.md)) (`frontend/src/app/dashboard/p2p/new/page.tsx:514`, `frontend/src/app/dashboard/p2p/new/page.tsx:516`, `frontend/src/app/dashboard/p2p/new/page.tsx:516`).
- **Row locks.** Close, cancel by PO state, line short-close and line reassign take the requisition row lock without waiting. When another purchaser holds it, the call answers 409 "Another purchaser is changing this requisition right now ... Wait a few seconds, reload the page ..." (`backend/app/modules/p2p/po_split.py:116`).
- **Double click.** Issue from stock locks the line row so a double click cannot post two issues (`backend/app/modules/p2p/routes/p2p_requests.py:2154`).
- **Not found.** An unknown requisition answers 404 "P2P request not found". A line that is not on the requisition answers 404 (`backend/app/modules/p2p/routes/p2p_requests.py:405`, `backend/app/modules/p2p/routes/p2p_requests.py:1928`).
- **Outside the data scope.** A requisition outside the user's scope answers 403 with the user's scope (`backend/app/modules/p2p/access.py:172`).
- **Free stock on the form.** `GET /p2p/requests/stock-availability` takes up to 200 item ids (422 "Ask for at most 200 items at a time.") and returns free quantity per plant and store. Free is on hand minus reserved (`backend/app/modules/p2p/routes/p2p_requests.py:1141`, `backend/app/modules/p2p/routes/p2p_requests.py:1141`, `backend/app/modules/p2p/routes/p2p_requests.py:1141`).

## 9. Not built or switched off

- **Approval workflows start switched off.** The engine creates a workflow inactive, and an inactive PR or PO workflow approves at once. The amendment workflow is created with the state of the PO workflow, and a reopen request is refused while its workflow is off. The default setup migration activates the PR and PO workflows and inserts the reopen workflow active (`backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/organization/services/approval_engine.py:857`, `backend/app/modules/p2p/po_amendments.py:385`, `backend/app/modules/p2p/rfq_reopen.py:459`, `backend/app/modules/p2p/default_access.py:206`, `backend/app/modules/p2p/default_access.py:277`).
- **No header category or requirement type on the form.** The web form sends neither. The category is `ITM` and the lines decide what is bought (`backend/app/modules/p2p/routes/p2p_requests.py:672`, `frontend/src/app/dashboard/p2p/new/page.tsx:551`).
- **Charged To is hidden on the form.** Only the R&D project of a `development` requisition and the typed project of a Project or Service requisition are asked. A blank charge is accepted for every purpose (`frontend/src/app/dashboard/p2p/new/page.tsx:234`, `backend/app/modules/p2p/purpose.py:351`).
- **The project is typed by hand.** The form loads the project list (`GET /p2p/requests/projects`) but does not show it (`frontend/src/app/dashboard/p2p/new/page.tsx:339`, `frontend/src/app/dashboard/p2p/new/page.tsx:707`).
- **Free stock is fetched but not shown.** The form calls `stock-availability` for the picked items and keeps the result. No part of the form displays it, and the "In Stock" column key has no header (`frontend/src/app/dashboard/p2p/new/page.tsx:422`, `frontend/src/app/dashboard/p2p/new/page.tsx:428`, `frontend/src/app/dashboard/p2p/new/page.tsx:652`, `frontend/src/app/dashboard/p2p/new/page.tsx:822`).
- **The old approval route is gone.** In-flight items are moved into the workflow on first use (`backend/app/modules/p2p/approvals.py:27`).
- **`technical_evaluation` and `commercial_evaluation` are never assigned** (section 3, status table).
- **Routes with no screen.** `PATCH /p2p/requests/{id}`, `POST /p2p/requests/{id}/assign-buyer`, and the attachment delete route have API methods in the web client and no screen that calls them (`frontend/src/lib/api.ts:1262`, `frontend/src/lib/api.ts:1336`, `frontend/src/lib/api.ts:1384`).
- **No screen to reject an approved requisition.** The route exists (section 3, "Reject, cancel, close").
- **The attachment card of the detail page is read-only.** It lists files, with no upload or delete (`frontend/src/app/dashboard/p2p/[id]/page.tsx:1531`).
- **Unused component.** `PRApprovalQueue` is defined and not used by any page (`frontend/src/components/p2p/PRApprovalQueue.tsx:26`). `P2PRequestSidePanel` (the right-side panel the list used before rows opened in place) is defined and imported by no file (`frontend/src/components/p2p/P2PRequestSidePanel.tsx:46`).
- **Waiting for me, Approved and Rejected segments are gone from the list.** The role feature labels in code still read "Approved / Rejected segments" (`my_requisitions`) and "Waiting for me segment" (`approvals`), and the old redirect `/dashboard/p2p/approval` still sends `view=approvals`, which the list ignores (`backend/app/core/features/p2p.py:25`, `backend/app/core/features/p2p.py:33`, `frontend/src/app/dashboard/p2p/approval/page.tsx:12`). The server queue `pr-approval` still exists and no screen asks for it (`backend/app/modules/p2p/routes/p2p_requests.py:1196`).
- **A direct notification type that is never sent.** `p2p_request_approved` is registered, and no code sends it. The requester gets the engine's `approval_decided` notice (`backend/app/core/events/direct_supply_finance.py:26`, `backend/app/modules/organization/services/approval_engine.py:811`).
- **Typed lines are temporary.** The code comment says typed lines are accepted "for now" (`backend/app/modules/p2p/item_link.py:8`).
- **Notification rules of the old settings are gone.** Procurement settings no longer carry PR rules, and `fire_rule` calls for PR events send nothing (`backend/app/core/notify_rules.py:68`, `backend/app/core/notify_rules.py:78`).

## Open questions

- Whether the "Purchase requisition" approval workflow is switched on in the live database, and which stages it has, cannot be read from the code. The engine default is off (`backend/app/modules/organization/services/approval_engine.py:52`). The default setup migration sets the workflow active with three stages (`backend/app/modules/p2p/default_access.py:206`). Which one applies live depends on the database.
- Issue from stock is allowed only for an admin or the "Store Manager picked on this requisition", read from `P2PRequestApproval` rows with the role `store_manager` (`backend/app/modules/p2p/routes/p2p_requests.py:2065`). A search of the application code for `P2PRequestApproval(` finds no code that creates such a row (the only hits are in `backend/app/tests/test_p2p_central_approvals.py:187` and `backend/app/tests/test_security_phase5_p2p_gaps.py:326`). The approval engine does not write these rows. So for a requisition raised since the engine, only an admin can issue from stock. Checked: `backend/app/modules/p2p/approvals.py`, `backend/app/modules/p2p/models/p2p_request.py:354`. Whether another person should be allowed to issue is an owner decision.
- The cancel route does not refuse a `draft` (`backend/app/modules/p2p/routes/p2p_requests.py:1796`). The screen offers Discard Draft instead. Whether a cancelled draft is wanted is not stated in the code.
- The detail page maps the priority values `low`, `medium` and `high` to labels, but stored values are `standard` and `urgent`. The pill shows the raw value with the word "priority" (`frontend/src/app/dashboard/p2p/[id]/page.tsx:249`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:800`, `backend/app/core/priority.py:8`). Requisitions created from a Before-PO receipt store the priority `medium` (`backend/app/modules/p2p/routes/pre_po_receipts.py:112`).
- The import dialog says "Item Name" is required, while the file needs "Item Code" (`frontend/src/app/dashboard/p2p/page.tsx:137`, `backend/app/modules/p2p/routes/pr_transfer.py:100`). The sample row of the template uses the priority `medium`, which the import reads as Standard (`backend/app/modules/p2p/routes/pr_transfer.py:114`).
- The schema comment says an approval without a comment answers 400 (`backend/app/modules/p2p/schemas/p2p_request.py:203`), but the engine answers 422 (`backend/app/modules/organization/services/approval_engine.py:1035`).
