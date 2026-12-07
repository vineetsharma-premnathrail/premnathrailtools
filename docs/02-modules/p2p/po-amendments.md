---
doc_id: ERP-MOD-P2P-008
title: Procurement - PO amendments
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, approvers, Finance team, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/p2p/routes/po_amendments.py, backend/app/modules/p2p/po_amendments.py, backend/app/modules/p2p/models/po_amendment.py, backend/app/modules/p2p/schemas/mm_purchasing.py, frontend/src/components/p2p/POAmendmentPanel.tsx, frontend/src/app/dashboard/p2p/purchase-orders/amendments/
---

# Procurement - PO amendments

A released PO is changed only through an amendment. The amendment goes through its own approval, and nothing changes on the PO until it is approved. This document describes what an amendment can change, the limits checked on submit and again on approval, the approval itself, and the effects of an approved amendment.

Related documents: [Purchase orders](purchase-orders.md), [Service entries and landed cost](service-entries-and-landed-cost.md), [Reports and MIS](reports-and-mis.md). Generated references: [Procurement API](../../03-reference/api/p2p.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

An amendment sits after PO approval and before or during goods receipt: Purchase corrects a quantity, price, GST rate or delivery date of an approved PO, adds or deletes a line, or changes the PO delivery date or terms. A PO that is still a draft is edited directly. A PO that is still in approval is returned by the approver instead (`backend/app/modules/p2p/po_amendments.py:407`, `backend/app/modules/p2p/po_amendments.py:410`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Section "5. Amendments & versions" on the PO page | `/dashboard/p2p/purchase-orders/new?rfq=<ref>&po=<ref>` | Shown for a PO that is not a draft, to users with the feature `amendments` view. Holds the Amend PO button, the amendment history and the version history | `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:545`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:547` |
| Amendment page | `/dashboard/p2p/purchase-orders/amendments/[id]` | One amendment: change table (before and after), reason, PO value change, decision comment and the approval panel. The approval inbox links here | `frontend/src/app/dashboard/p2p/purchase-orders/amendments/[id]/page.tsx:87`, `frontend/src/app/dashboard/p2p/purchase-orders/amendments/[id]/page.tsx:112`, `backend/app/modules/p2p/po_amendments.py:353` |

The Amend PO button shows only when the user can edit (`edit` on Purchase Orders and the feature `amendments` create) and the server says the PO can be amended. When it cannot, the page shows the server's reason (`frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:548`, `frontend/src/components/p2p/POAmendmentPanel.tsx:60`, `frontend/src/components/p2p/POAmendmentPanel.tsx:61`). A "Show version history" button appears when a version beyond v0 exists (`frontend/src/components/p2p/POAmendmentPanel.tsx:62`). The amendment page opens only for users with `view` on Purchase Orders and the feature `amendments` view (`frontend/src/app/dashboard/p2p/purchase-orders/amendments/[id]/page.tsx:42`).

`POAmendmentPanel` has no withdraw button and does not call the withdraw route. The amendment page mounts the shared approval panel, which shows "Withdraw approval request" while the request is pending and the user may cancel it. That button calls the approval engine's cancel (the requester, an admin, or a holder of `cancel` on the Purchase Orders tab), and the outcome sets the amendment to `withdrawn` (`backend/app/modules/p2p/routes/po_amendments.py:121`, `frontend/src/components/p2p/POAmendmentPanel.tsx:60`, `frontend/src/app/dashboard/p2p/purchase-orders/amendments/[id]/page.tsx:112`, `frontend/src/components/shared/ApprovalPanel.tsx:205`, `frontend/src/components/shared/ApprovalPanel.tsx:211`, `frontend/src/components/shared/ApprovalPanel.tsx:247`, `backend/app/modules/organization/services/approval_engine.py:1090`, `backend/app/modules/organization/services/approval_engine.py:1091`, `backend/app/modules/p2p/po_amendments.py:331`).

## 3. Statuses

The amendment status is one of `pending_approval`, `approved`, `rejected`, `returned`, `withdrawn` (`backend/app/modules/p2p/models/po_amendment.py:10`). A new amendment is `pending_approval` (`backend/app/modules/p2p/po_amendments.py:435`). The screens label them "Waiting for approval", "Approved — applied", "Rejected", "Returned", "Withdrawn" (`frontend/src/app/dashboard/p2p/purchase-orders/amendments/[id]/page.tsx:26`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `pending_approval` | Submit amendment | `backend/app/modules/p2p/po_amendments.py:435`, `backend/app/modules/p2p/po_amendments.py:446` |
| `pending_approval` | `approved` | The approval request is approved. The changes are applied first | `backend/app/modules/p2p/po_amendments.py:325`, `backend/app/modules/p2p/po_amendments.py:326`, `backend/app/modules/p2p/po_amendments.py:327` |
| `pending_approval` | `rejected` or `returned` | The approver rejects or returns it. The PO is unchanged | `backend/app/modules/p2p/po_amendments.py:331`, `backend/app/modules/p2p/po_amendments.py:332` |
| `pending_approval` | `withdrawn` | The approval request is cancelled, or the withdraw route finds no request to cancel | `backend/app/modules/p2p/po_amendments.py:331`, `backend/app/modules/p2p/routes/po_amendments.py:132`, `backend/app/modules/p2p/routes/po_amendments.py:136` |

```mermaid
stateDiagram-v2
    [*] --> pending_approval: submit
    pending_approval --> approved: approved and applied
    pending_approval --> rejected: rejected
    pending_approval --> returned: returned
    pending_approval --> withdrawn: cancelled
    approved --> [*]
    rejected --> [*]
    returned --> [*]
    withdrawn --> [*]
```

Only one amendment per PO may wait for approval at a time (`backend/app/modules/p2p/po_amendments.py:413`).

## 4. What an amendment can change

The request body accepts these items and nothing else (`backend/app/modules/p2p/schemas/mm_purchasing.py:141`, `backend/app/modules/p2p/schemas/mm_purchasing.py:159`):

| Item | Fields | Source |
|---|---|---|
| Line changes | `po_item_id` and any of `quantity`, `unit_price`, `tax_rate` (0 to 100), `delivery_date` | `backend/app/modules/p2p/schemas/mm_purchasing.py:141`, `backend/app/modules/p2p/po_amendments.py:42` |
| Added lines | `store_item_id`, optional `pr_item_id`, `quantity` above 0, `unit_price` above 0, optional `tax_rate`, `delivery_date`, `specification` | `backend/app/modules/p2p/schemas/mm_purchasing.py:149` |
| Deleted lines | `delete_po_item_ids` | `backend/app/modules/p2p/schemas/mm_purchasing.py:163` |
| Header | `expected_delivery`, `delivery_terms` | `backend/app/modules/p2p/schemas/mm_purchasing.py:164`, `backend/app/modules/p2p/schemas/mm_purchasing.py:165` |
| Reason | Required text of at least 5 characters | `backend/app/modules/p2p/schemas/mm_purchasing.py:160`, `backend/app/modules/p2p/po_amendments.py:422` |

The vendor, the Tally PO, the plant and ship-to store, the cost centre and the internal order are not in the body. The cost centre is an optional field of the PO that no PO screen sets any more (`backend/app/modules/p2p/models/purchase_order.py:75`, `backend/app/modules/p2p/routes/rfq.py:1281`). The PO's internal order is explicitly outside amendments (`backend/app/modules/p2p/routes/purchase_orders.py:147`).

The change list records each change as `change` (line, field, old, new), `add`, `delete` or `header`. Alongside it the amendment stores the full PO as it was (`before`) and as it would be (`after`), including header and lines. Those snapshots are the PO's version history (`backend/app/modules/p2p/po_amendments.py:157`, `backend/app/modules/p2p/po_amendments.py:169`, `backend/app/modules/p2p/po_amendments.py:57`, `backend/app/modules/p2p/po_amendments.py:436`).

## 5. Limits ("floors")

The limits are checked when the amendment is submitted and again when it is approved, because receipts and invoices may move in between (`backend/app/modules/p2p/po_amendments.py:429`, `backend/app/modules/p2p/po_amendments.py:252`).

| Rule | Result | Source |
|---|---|---|
| A quantity cannot go below the larger of the quantity received and the quantity invoiced on that line | 409 "quantity can't go below ..." | `backend/app/modules/p2p/po_amendments.py:104`, `backend/app/modules/p2p/po_amendments.py:105`, `backend/app/modules/p2p/po_amendments.py:106`, `backend/app/modules/p2p/po_amendments.py:108` |
| A price or GST rate cannot change once any invoice is booked on the line. The difference is settled with a debit or credit note in Finance | 409 | `backend/app/modules/p2p/po_amendments.py:111`, `backend/app/modules/p2p/po_amendments.py:112`, `backend/app/modules/p2p/po_amendments.py:113` |
| A line with any receipt, invoice or service entry cannot be deleted | 409 "can't be deleted ... part of it has already been ..." | `backend/app/modules/p2p/po_amendments.py:98`, `backend/app/modules/p2p/po_amendments.py:99`, `backend/app/modules/p2p/po_amendments.py:101` |
| A price change on a line that already received goods is allowed, with a warning that stock was valued at the old price | Warning in the response | `backend/app/modules/p2p/po_amendments.py:117`, `backend/app/modules/p2p/po_amendments.py:118` |
| An added line or a raised quantity tied to a requisition line must fit what is still open to order on the requisition | 409 "Raise a new requisition for the extra quantity" | `backend/app/modules/p2p/po_amendments.py:175`, `backend/app/modules/p2p/po_amendments.py:186`, `backend/app/modules/p2p/po_amendments.py:188` |
| The same check runs again under the requisition lock at approval | 409 | `backend/app/modules/p2p/po_amendments.py:255`, `backend/app/modules/p2p/po_amendments.py:258` |
| An added line's item must be an active Item Master item. A requisition line named on it must belong to the PO's requisition and use the same item | 422 | `backend/app/modules/p2p/po_amendments.py:160`, `backend/app/modules/p2p/po_amendments.py:163`, `backend/app/modules/p2p/po_amendments.py:166`, `backend/app/modules/p2p/item_link.py:23` |
| An item with a source list may only be added from a listed, unblocked vendor valid today | 409 | `backend/app/modules/p2p/po_amendments.py:430`, `backend/app/modules/p2p/po_amendments.py:432`, `backend/app/modules/p2p/info_records.py:110` |

The received quantity used for the floor counts goods physically in, including a GRN still in inspection, and takes the larger of two calculations (`backend/app/modules/p2p/po_amendments.py:70`, `backend/app/modules/p2p/po_amendments.py:77`, `backend/app/modules/p2p/po_amendments.py:79`). The Amend PO form receives `min_quantity`, `price_locked` and `can_delete` per line from `amendment-context` (`backend/app/modules/p2p/routes/po_amendments.py:90`, `backend/app/modules/p2p/routes/po_amendments.py:91`, `backend/app/modules/p2p/routes/po_amendments.py:92`, `backend/app/modules/p2p/routes/po_amendments.py:93`).

A quantity reduction needs no extra step. The open quantity of a requisition line is computed from the live PO lines, so what a PO no longer orders is open to order again (`backend/app/modules/p2p/po_split.py:168`, `backend/app/modules/p2p/po_split.py:191`).

## 6. Submit

`POST /api/v1/p2p/purchase-orders/{po_id}/amendments` runs these checks in order (`backend/app/modules/p2p/po_amendments.py:403`):

| Check | Status | Source |
|---|---|---|
| PO is `draft` or `cancelled` | 409 "a draft is edited directly on the PO page, and a cancelled PO can't be amended" | `backend/app/modules/p2p/po_amendments.py:407`, `backend/app/modules/p2p/po_amendments.py:408` |
| PO is not released | 409 "Ask the approver to return it for changes" | `backend/app/modules/p2p/po_amendments.py:410`, `backend/app/modules/p2p/po_amendments.py:411` |
| Another amendment is waiting | 409 | `backend/app/modules/p2p/po_amendments.py:413`, `backend/app/modules/p2p/po_amendments.py:416` |
| The PO approval workflow is ON while the amendment workflow is OFF | 409 | `backend/app/modules/p2p/po_amendments.py:389`, `backend/app/modules/p2p/po_amendments.py:396`, `backend/app/modules/p2p/po_amendments.py:397`, `backend/app/modules/p2p/po_amendments.py:419`, `backend/app/modules/p2p/po_amendments.py:420` |
| Reason shorter than 5 characters | 422 | `backend/app/modules/p2p/po_amendments.py:421`, `backend/app/modules/p2p/po_amendments.py:422`, `backend/app/modules/p2p/po_amendments.py:423` |
| Another purchaser or upload holds the requisition lock (only when the request adds lines or changes a quantity) | 409 "Another purchaser is changing this requisition right now ..." | `backend/app/modules/p2p/po_amendments.py:424`, `backend/app/modules/p2p/po_amendments.py:427`, `backend/app/modules/p2p/po_split.py:115` |
| `build_changes`: a listed line is not on the PO, is both changed and deleted, or is listed twice | 422 | `backend/app/modules/p2p/po_amendments.py:134`, `backend/app/modules/p2p/po_amendments.py:140`, `backend/app/modules/p2p/po_amendments.py:142`, `backend/app/modules/p2p/po_amendments.py:144` |
| `build_changes`: a changed quantity is not above 0 (to drop the line, delete it); a changed unit price is not above 0 | 422 | `backend/app/modules/p2p/po_amendments.py:150`, `backend/app/modules/p2p/po_amendments.py:151`, `backend/app/modules/p2p/po_amendments.py:152`, `backend/app/modules/p2p/po_amendments.py:153` |
| `build_changes`: an added line's item is not an active Item Master item, its requisition line is not on this PO's requisition, or it names another item | 422 | `backend/app/modules/p2p/po_amendments.py:160`, `backend/app/modules/p2p/po_amendments.py:163`, `backend/app/modules/p2p/po_amendments.py:166` |
| `build_changes`: an added line or raised quantity exceeds the open quantity of the requisition line (section 5) | 409 | `backend/app/modules/p2p/po_amendments.py:175`, `backend/app/modules/p2p/po_amendments.py:186`, `backend/app/modules/p2p/po_amendments.py:188` |
| `build_changes`: no change in the request | 422 "Nothing changes" | `backend/app/modules/p2p/po_amendments.py:200`, `backend/app/modules/p2p/po_amendments.py:201` |
| A floor (section 5) | 409 | `backend/app/modules/p2p/po_amendments.py:429` |
| An added item with a source list is ordered from a vendor that is not listed, is blocked, or not valid today | 409 | `backend/app/modules/p2p/po_amendments.py:430`, `backend/app/modules/p2p/po_amendments.py:432`, `backend/app/modules/p2p/info_records.py:110` |

The amendment number is the highest number used on the PO plus one (`backend/app/modules/p2p/po_amendments.py:433`, `backend/app/modules/p2p/po_amendments.py:435`). The approval request carries the title "PO <number> amendment <n>", the reference `<PO number>-A<n>`, and the new PO total as the amount (`backend/app/modules/p2p/po_amendments.py:446`, `backend/app/modules/p2p/po_amendments.py:447`, `backend/app/modules/p2p/po_amendments.py:448`, `backend/app/modules/p2p/po_amendments.py:449`). The requisition history records `po_amendment_submitted` (`backend/app/modules/p2p/po_amendments.py:454`).

## 7. Approval

The transaction type is `p2p.po_amendment` (entity `p2p_po_amendment`), module Procurement, tab Purchase Orders. It is registered with `allow_self_approval=False`, `distinct_approvers=True` and a mandatory approver comment. The code default is one stage, "Director (final approval)", whose approver rule key is still `partner` (the screens call a Partner a Director) (`backend/app/modules/p2p/po_amendments.py:40`, `backend/app/modules/p2p/po_amendments.py:41`, `backend/app/modules/p2p/po_amendments.py:351`, `backend/app/modules/p2p/po_amendments.py:359`, `backend/app/modules/p2p/po_amendments.py:360`, `backend/app/modules/p2p/po_amendments.py:361`). The type is listed in [approval types](../../03-reference/approval-types.md).

On first use the workflow is created as a copy of the stages of the Purchase order workflow, so an amendment is re-released by the people who released the PO, and it starts with the same on or off state as that workflow (`backend/app/modules/p2p/po_amendments.py:366`, `backend/app/modules/p2p/po_amendments.py:374`, `backend/app/modules/p2p/po_amendments.py:379`, `backend/app/modules/p2p/po_amendments.py:385`). After that the two workflows are edited separately in the approval workflow settings. The submit check in section 6 stops an amendment from bypassing approval when only the amendment workflow is off.

The approval context holds the PO's own fields, the PO risk flags as they stand at submit, and `value_change` (new total minus old total), so a stage condition on any of these is valid (`backend/app/modules/p2p/po_amendments.py:358`, `backend/app/modules/p2p/po_amendments.py:442`, `backend/app/modules/p2p/po_amendments.py:444`, `backend/app/modules/p2p/po_amendments.py:445`).

Approvers are told by the engine and by the role event `po_amendment_submitted`, which names the amendment number, the vendor and the reason (`backend/app/modules/p2p/notify.py:171`, `backend/app/modules/p2p/notify.py:178`, `backend/app/modules/p2p/po_amendments.py:450`).

## 8. Effects of an approved amendment

When the request is approved, `apply_amendment` runs before the amendment is marked `approved` (`backend/app/modules/p2p/po_amendments.py:326`, `backend/app/modules/p2p/po_amendments.py:327`).

| Effect | Source |
|---|---|
| Refuses (409) when the PO was cancelled after the amendment was raised ("reject it") | `backend/app/modules/p2p/po_amendments.py:250`, `backend/app/modules/p2p/po_amendments.py:251` |
| Re-checks the floors and the open quantity on the requisition | `backend/app/modules/p2p/po_amendments.py:252`, `backend/app/modules/p2p/po_amendments.py:258` |
| Deletes the listed lines and applies the field changes. A changed unit price sets the price source to `manual` and records "Amendment <n>: <reason>" as the override reason | `backend/app/modules/p2p/po_amendments.py:261`, `backend/app/modules/p2p/po_amendments.py:272`, `backend/app/modules/p2p/po_amendments.py:273`, `backend/app/modules/p2p/po_amendments.py:274` |
| Adds the new lines from the Item Master with price source `manual` and the reason "Added by amendment <n>" | `backend/app/modules/p2p/po_amendments.py:276`, `backend/app/modules/p2p/po_amendments.py:279`, `backend/app/modules/p2p/po_amendments.py:285` |
| Sets the header delivery date or terms | `backend/app/modules/p2p/po_amendments.py:287`, `backend/app/modules/p2p/po_amendments.py:291` |
| Recomputes the PO total from its lines and sets the PO's `amendment_no` to the amendment number | `backend/app/modules/p2p/po_amendments.py:293`, `backend/app/modules/p2p/po_amendments.py:294`, `backend/app/modules/p2p/po_amendments.py:295` |
| Increases the PO `revision`, so the Word PO is out of date and is rebuilt. A changed PO may be regenerated after an approved amendment even though the PO left draft | `backend/app/modules/p2p/po_amendments.py:296`, `backend/app/modules/p2p/reports/purchase_order.py:383` |
| Stores the final `after` snapshot and the new total | `backend/app/modules/p2p/po_amendments.py:297`, `backend/app/modules/p2p/po_amendments.py:298` |
| Updates the saved vendor rates from the PO | `backend/app/modules/p2p/po_amendments.py:299` |
| Updates the requisition's PO value from its live POs | `backend/app/modules/p2p/po_amendments.py:300`, `backend/app/modules/p2p/po_amendments.py:306` |
| Re-derives the PO status from the receipts against the amended quantities (for example a quantity lowered to the received quantity makes the PO `fulfilled`) | `backend/app/modules/p2p/po_amendments.py:308`, `backend/app/modules/p2p/po_amendments.py:309`, `backend/app/modules/p2p/po_amendments.py:310` |
| Writes the decision, who decided and when, and audit entries on the requisition (`po_amendment_<status>`) and on the PO (`amendment_<status>`, with the before and after snapshots) | `backend/app/modules/p2p/po_amendments.py:334`, `backend/app/modules/p2p/po_amendments.py:338`, `backend/app/modules/p2p/po_amendments.py:341` |

The amendment does not change the PO's approval request, the Tally PO document, the vendor, the cost centre, the internal order or the ship-to store (the apply code touches only lines and the two header fields, `backend/app/modules/p2p/po_amendments.py:260`, `backend/app/modules/p2p/po_amendments.py:291`).

## 9. Version history

`GET /api/v1/p2p/purchase-orders/{po_id}/versions` returns version 0 "As released" (the `before` snapshot of the first approved amendment, or the current PO when none is approved), then one entry per approved amendment with its snapshot, changes, reason, approval time and approver (`backend/app/modules/p2p/routes/po_amendments.py:142`, `backend/app/modules/p2p/routes/po_amendments.py:148`, `backend/app/modules/p2p/routes/po_amendments.py:151`, `backend/app/modules/p2p/routes/po_amendments.py:152`, `backend/app/modules/p2p/routes/po_amendments.py:155`).

## 10. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| Read the context of a PO ("can I amend", floors) | `p2p:purchase_orders:view` and `p2p:purchase_orders.amendments:view` | PO data scope | `backend/app/modules/p2p/routes/po_amendments.py:68`, `backend/app/modules/p2p/routes/po_amendments.py:72`, `backend/app/modules/p2p/routes/po_amendments.py:31`, `backend/app/modules/p2p/routes/po_amendments.py:35` |
| List amendments, open one, read versions | Same | Same | `backend/app/modules/p2p/routes/po_amendments.py:57`, `backend/app/modules/p2p/routes/po_amendments.py:98`, `backend/app/modules/p2p/routes/po_amendments.py:142` |
| Raise an amendment | `p2p:purchase_orders:edit` and `p2p:purchase_orders.amendments:create` | Same | `backend/app/modules/p2p/routes/po_amendments.py:108`, `backend/app/modules/p2p/routes/po_amendments.py:109`, `backend/app/modules/p2p/routes/po_amendments.py:112` |
| Withdraw an amendment, route `POST .../amendments/{id}/withdraw` | `p2p:purchase_orders:edit` and `p2p:purchase_orders.amendments:cancel` | Same. The route does not check who raised it | `backend/app/modules/p2p/routes/po_amendments.py:122`, `backend/app/modules/p2p/routes/po_amendments.py:125`, `backend/app/modules/p2p/routes/po_amendments.py:126` |
| Withdraw an amendment, button "Withdraw approval request" on the amendment page | Not the feature `amendments` cancel. The requester, an admin, or a holder of `cancel` on Purchase Orders (`can_cancel`) | The approval request, not the PO scope, decides | `frontend/src/components/shared/ApprovalPanel.tsx:211`, `backend/app/modules/organization/services/approval_engine.py:1090`, `backend/app/modules/organization/services/approval_engine.py:1091`, `backend/app/modules/organization/services/approval_engine.py:1505` |
| Approve or reject | The approvers the workflow names | Approvers see what they approve | `backend/app/modules/p2p/po_amendments.py:351`, `backend/app/modules/p2p/access.py:95` |

The feature `amendments` is registered with the actions view, create and cancel. Create and cancel inherit the tab action `edit` for roles that were never customised (`backend/app/core/features/p2p.py:83`). Prices in the responses are blanked for a user without the Purchase Orders prices switch (`backend/app/modules/p2p/routes/po_amendments.py:65`, `backend/app/modules/p2p/routes/po_amendments.py:105`, `backend/app/modules/p2p/pricing.py:100`).

For a PO that Accounts uploaded, the read pass of the PO data scope applies to read requests only. A user who has `edit` and the feature but neither owns nor is assigned the PO is refused when raising or withdrawing (`backend/app/modules/p2p/access.py:63`, `backend/app/modules/p2p/access.py:69`).

## 11. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| Amendment number | 1, 2, 3 ... per PO: the highest number used plus one | `backend/app/modules/p2p/po_amendments.py:433`, `backend/app/modules/p2p/po_amendments.py:435` |
| Approval reference | `<PO number>-A<amendment number>` | `backend/app/modules/p2p/po_amendments.py:448` |
| Word PO after an amendment | Rebuilt from the amended PO; the PO shows "Current version: Amendment <n>" or "As released" | `backend/app/modules/p2p/reports/purchase_order.py:383`, `frontend/src/components/p2p/POAmendmentPanel.tsx:59` |

## 12. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| Store (GRN) | Received quantity per line sets the quantity floor; a GRN still in inspection counts | `backend/app/modules/p2p/po_amendments.py:77`, `backend/app/modules/p2p/po_amendments.py:79` |
| Finance (vendor invoices) | Invoiced quantity per line sets the quantity floor and locks price and GST | `backend/app/modules/p2p/po_amendments.py:80`, `backend/app/modules/p2p/po_amendments.py:112` |
| Service entries | A line with a service entry that is not cancelled cannot be deleted | `backend/app/modules/p2p/po_amendments.py:81`, `backend/app/modules/p2p/po_amendments.py:82` |
| Item rates | An approved amendment updates the saved vendor rates | `backend/app/modules/p2p/po_amendments.py:299` |
| Requisition | Added or raised quantity is checked against the open quantity; the requisition's PO value is refreshed | `backend/app/modules/p2p/po_amendments.py:175`, `backend/app/modules/p2p/po_amendments.py:306` |

## 13. Not built or switched off

- `POAmendmentPanel` has no withdraw button; withdrawing is done on the amendment page (section 2).
- The body has no field for the vendor, ship-to store, cost centre, internal order or the Tally PO (section 4).
- The approval of an amendment is an engine workflow; the code gives only the default stage. Whether it is on in the live system is not stated by the code.

## Open questions

- What happens to the approval request when `apply_amendment` raises 409 during the approver's decision (a floor crossed since submit)? Looked at: `_decided` and `apply_amendment`; the engine's handling of an exception inside the decision callback was not traced.
- Is the Purchase order amendment workflow switched on in the live system? The code seeds it from the PO workflow's on or off state at first use and then leaves it separate (`backend/app/modules/p2p/po_amendments.py:385`).
