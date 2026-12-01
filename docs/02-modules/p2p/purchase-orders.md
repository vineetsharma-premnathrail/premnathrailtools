---
doc_id: ERP-MOD-P2P-007
title: Procurement - Purchase orders (creation, Accounts work, approval, tracking, closing)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, Accounts team, Store team, approvers, developers, administrators
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/p2p/routes/purchase_orders.py, backend/app/modules/p2p/routes/po_desk.py, backend/app/modules/p2p/routes/tally_po_import.py, backend/app/modules/p2p/routes/rfq.py, backend/app/modules/p2p/po_desk.py, backend/app/modules/p2p/po_split.py, backend/app/modules/p2p/po_tracking.py, backend/app/modules/p2p/approvals.py, backend/app/modules/p2p/reports/purchase_order.py, frontend/src/app/dashboard/p2p/purchase-orders/, frontend/src/components/p2p/
---

# Procurement - Purchase orders

This document describes the purchase order (PO) in the Procurement module: how a PO is created from an RFQ and its awards, the Tally PO that must accompany it, the PO statuses, approval, the Accounts work (papers check, Move to GRN, Close PO), PO tracking, numbering and documents.

Related documents: [PO amendments](po-amendments.md), [Service entries and landed cost](service-entries-and-landed-cost.md), [Reports and MIS](reports-and-mis.md). Generated references: [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

The PO sits between the RFQ (quotations and awards) and the goods receipt in Store. An approved PO is what the store receives against, and what Finance matches the vendor invoice to. Goods receipt behaviour is documented from the Store side in [Store - Receipts](../store/receipts.md).

A PO is never typed from scratch. Its lines come from the requisition lines (`backend/app/modules/p2p/routes/rfq.py:1083`, `backend/app/modules/p2p/routes/rfq.py:1090`), and the PO itself is made in Tally: the Tally PO number and PDF are uploaded in the portal and are mandatory before approval (`backend/app/modules/p2p/routes/rfq.py:1803`). The PO routes file offers no create route: it has only list, open, PATCH of delivery fields and link-item (`backend/app/modules/p2p/routes/purchase_orders.py:42`, `backend/app/modules/p2p/routes/purchase_orders.py:70`, `backend/app/modules/p2p/routes/purchase_orders.py:83`, `backend/app/modules/p2p/routes/purchase_orders.py:146`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Purchase Orders, view "All POs" | `/dashboard/p2p/purchase-orders` | Every PO with its tracking stage, plus one row per vendor sent to Accounts that has no PO yet. Needs `view` on Purchase Orders | `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:23`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:26`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:64` |
| Purchase Orders, view "Before PO" | same page | Goods the store received before a PO existed. Needs `create` on Purchase Orders | `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:24`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:27`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:63` |
| PO side detail | opens from a row of All POs | Tabs Items, Receipts, Approval, Accounts (only for a PO made from a hand-off), Documents (needs feature `po_document` view), Timeline | `frontend/src/components/p2p/POTrackingDetail.tsx:142`, `frontend/src/components/p2p/POTrackingDetail.tsx:143`, `frontend/src/components/p2p/POTrackingDetail.tsx:144`, `frontend/src/components/p2p/POTrackingDetail.tsx:145` |
| Sent to Accounts entry | `/dashboard/p2p/purchase-orders/sent/[id]` | One vendor sent to Accounts: awarded lines, terms, shared vendor papers, the POs made for it, and the actions Papers checked, Upload PO, Move to GRN, Close PO and Ask to reopen (take the vendor back; it needs Accounts and the RFQ's buyer to approve, and shows only when no request is pending and the entry is not taken back or closed) | `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:128`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:156`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:160`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:262`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:269`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:120`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:271` |
| Purchase Order draft page | `/dashboard/p2p/purchase-orders/new?rfq=<ref>&po=<ref>` | Shows a requisition's PO. A draft is corrected here: prices, quantity, dates, ship-to, Tally PO, Save, Download PO, Send for approval, Discard draft PO. Opened without an RFQ it says POs are not created here | `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:175`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:278`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:299` |
| PO approval redirect | `/dashboard/p2p/purchase-orders/[id]` | The approval inbox links here with the PO id; the page opens the requisition and names the PO | `frontend/src/app/dashboard/p2p/purchase-orders/[id]/page.tsx:22` |
| Old links | `/dashboard/p2p/po-tracking`, `/dashboard/p2p/po-approval` | Redirect to the Purchase Orders page | `frontend/src/app/dashboard/p2p/po-tracking/page.tsx:11`, `frontend/src/app/dashboard/p2p/po-approval/page.tsx:11` |

The Purchase Orders page shows a message when the role has neither `view` nor `create` on Purchase Orders (`frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:37`). PO approvals are not decided on this page. The approval transaction links to the PO page, which opens the requisition where the PO is decided (`backend/app/modules/p2p/approvals.py:366`, `frontend/src/app/dashboard/p2p/purchase-orders/[id]/page.tsx:22`, `frontend/src/app/dashboard/p2p/purchase-orders/[id]/page.tsx:23`).

## 3. Creating a PO

### 3.1 The two upload routes

Both routes run the same build (`_perform_upload`). They differ in who may use them.

| Route | Who | When it is refused | Source |
|---|---|---|---|
| `POST /api/v1/p2p/rfqs/{rfq_id}/upload-po` (the buyer's Upload PO) | The RFQ's buyer, with `create` and `submit` on Purchase Orders and the feature `po_document` create | 409 when the RFQ has a stage. A new RFQ starts at the stage `selection`, so this route serves only RFQs started before the Send to Accounts flow | `backend/app/modules/p2p/routes/rfq.py:1181`, `backend/app/modules/p2p/routes/rfq.py:1189`, `backend/app/modules/p2p/routes/rfq.py:1203`, `backend/app/modules/p2p/routes/rfq.py:1204`, `backend/app/modules/p2p/routes/rfq.py:1207`, `backend/app/modules/p2p/routes/rfq.py:1211`, `backend/app/modules/p2p/routes/rfq.py:57` |
| `POST /api/v1/p2p/po-desk/handoffs/{handoff_id}/upload-po` (Accounts) | A user with `create` and `submit` on Purchase Orders and feature `po_document` create. The vendor is fixed to the hand-off | 403 when the user chose the vendor (buyer, sender or awarder); 409 when the vendor was taken back, a reopen request is pending, or a new vendor's papers are not checked; 422 when the body names `vendor_id` or `vendor_tier`, or a different `vendor_quotation_id` | `backend/app/modules/p2p/routes/po_desk.py:131`, `backend/app/modules/p2p/routes/po_desk.py:140`, `backend/app/modules/p2p/routes/po_desk.py:141`, `backend/app/modules/p2p/routes/po_desk.py:147`, `backend/app/modules/p2p/routes/po_desk.py:151`, `backend/app/modules/p2p/po_desk.py:199`, `backend/app/modules/p2p/po_desk.py:203`, `backend/app/modules/p2p/po_desk.py:207`, `backend/app/modules/p2p/po_desk.py:209` |

The Accounts route flags the PO `store_release_required`, so the store can receive it only after Move to GRN (`backend/app/modules/p2p/routes/rfq.py:1279`, `backend/app/modules/p2p/routes/rfq.py:1280`).

### 3.2 What an upload carries

The request has three form parts: `tally_po_no`, `details` (JSON) and the PDF `file` (`backend/app/modules/p2p/routes/rfq.py:1185`, `backend/app/modules/p2p/routes/rfq.py:1186`, `backend/app/modules/p2p/routes/rfq.py:1187`). The JSON fields are:

| Field | Meaning | Source |
|---|---|---|
| `vendor_quotation_id` | The vendor's quote on this RFQ whose awarded lines the PO takes | `backend/app/modules/p2p/schemas/purchase_order.py:92` |
| `vendor_tier`, `selection_reason` | Pick the vendor of an L1 to L4 quote file. Any tier other than L1 needs a reason | `backend/app/modules/p2p/schemas/purchase_order.py:93`, `backend/app/modules/p2p/schemas/purchase_order.py:94`, `backend/app/modules/p2p/routes/rfq.py:1012` |
| `vendor_id` | Vendor master pick, only for an RFQ with no quotes | `backend/app/modules/p2p/schemas/purchase_order.py:96`, `backend/app/modules/p2p/routes/rfq.py:1249` |
| `ship_to_location_id` | Required. The store the goods are delivered to | `backend/app/modules/p2p/schemas/purchase_order.py:97` |
| `expected_delivery`, `delivery_terms` | Optional. Delivery terms fall back to the quote's payment terms, then the RFQ's payment terms | `backend/app/modules/p2p/schemas/purchase_order.py:98`, `backend/app/modules/p2p/schemas/purchase_order.py:99`, `backend/app/modules/p2p/routes/rfq.py:1275` |
| `cost_center_id` | Optional here; checked to exist and be active | `backend/app/modules/p2p/schemas/purchase_order.py:100`, `backend/app/modules/p2p/routes/rfq.py:1281`, `backend/app/modules/p2p/purpose.py:418` |
| `lines` | At least one. Each line has `pr_item_id`, optional `quantity` (above 0), `unit_price` (required, above 0) and `tax_rate` (0 to 100). The schema allows an empty `tax_rate`, but the route answers 422 when it is missing, so it is required in practice | `backend/app/modules/p2p/schemas/purchase_order.py:79`, `backend/app/modules/p2p/schemas/purchase_order.py:82`, `backend/app/modules/p2p/schemas/purchase_order.py:83`, `backend/app/modules/p2p/schemas/purchase_order.py:101`, `backend/app/modules/p2p/routes/rfq.py:1253`, `backend/app/modules/p2p/routes/rfq.py:1255` |

### 3.3 How lines and quantities are decided

1. Awards decide the quantity. With `vendor_quotation_id`, each line must be awarded to that vendor, and the quantity may not exceed what is awarded and not yet on a live PO. An omitted quantity means all that remains (`backend/app/modules/p2p/routes/rfq.py:1395`, `backend/app/modules/p2p/routes/rfq.py:1405`, `backend/app/modules/p2p/routes/rfq.py:1414`).
2. An RFQ that has awards refuses an upload with no vendor quotation, so a PO cannot ignore the awarded quantities (`backend/app/modules/p2p/routes/rfq.py:1421`, `backend/app/modules/p2p/routes/rfq.py:1424`).
3. Without awards the quantity defaults to what is left to order on the requisition line (`backend/app/modules/p2p/routes/rfq.py:1427`, `backend/app/modules/p2p/routes/rfq.py:1433`).
4. Across all live (not cancelled) POs, the quantity ordered per requisition line may not exceed what is still to buy. The to-buy quantity is the requisition quantity minus stock issued and minus short-closed quantity (`backend/app/modules/p2p/po_split.py:168`, `backend/app/modules/p2p/po_split.py:159`, `backend/app/modules/p2p/po_split.py:204`).
5. A line may only come from an active line of the same RFQ (`backend/app/modules/p2p/routes/rfq.py:1046`, `backend/app/modules/p2p/routes/rfq.py:1378`).
6. Every line must carry a GST percent; 0 is allowed for an exempt item (`backend/app/modules/p2p/routes/rfq.py:1253`).
7. The buyer rule: a line bought by another buyer cannot go on this RFQ owner's PO unless the user may work all buyers' lines, or the RFQ was created before 2026-10-31 (`backend/app/modules/p2p/routes/rfq.py:1372`, `backend/app/modules/p2p/routes/rfq.py:1386`, `backend/app/modules/p2p/routes/rfq.py:1339`).

The draft is built with the PR line data (item, make, part code, unit), the Item Master id, the line's item category, the price from the upload, and the quotation line it came from (`backend/app/modules/p2p/routes/rfq.py:1113`). The uploaded unit price and GST percent are written to each line with price source `manual` (`backend/app/modules/p2p/routes/rfq.py:1291`, `backend/app/modules/p2p/routes/rfq.py:1293`). The PO value is always the sum of the line totals, and is empty while any line is unpriced (`backend/app/modules/p2p/routes/rfq.py:974`, `backend/app/modules/p2p/routes/rfq.py:1295`). A line total is quantity times price plus the GST percent (`backend/app/modules/p2p/service.py:101`, `backend/app/modules/p2p/service.py:107`).

### 3.4 Checks before the PO is saved

| Check | Result | Source |
|---|---|---|
| The requisition is approved and still being bought | 409 otherwise | `backend/app/modules/p2p/routes/rfq.py:1563`, `backend/app/modules/p2p/po_split.py:38` |
| The RFQ is submitted (status `locked`) | 409 "RFQ ... is still a draft" | `backend/app/modules/p2p/routes/rfq.py:1567` |
| Vendor exists in the vendor master and is Active | 409 for a quote's vendor; 400 for a vendor-master pick | `backend/app/modules/p2p/routes/rfq.py:731`, `backend/app/modules/p2p/routes/rfq.py:733`, `backend/app/modules/p2p/routes/rfq.py:740`, `backend/app/modules/p2p/routes/rfq.py:742` |
| Vendor not blocked on the Quality approved vendor list for those items | Error with the status the Quality service returns | `backend/app/modules/p2p/routes/rfq.py:1097`, `backend/app/modules/p2p/routes/rfq.py:1099` |
| An item that has a source list is ordered only from a listed, unblocked vendor valid on the PO date | 409 naming the item and the approved sources | `backend/app/modules/p2p/routes/rfq.py:1104`, `backend/app/modules/p2p/info_records.py:110` |
| Tally PO number present, at most 100 characters, and on no other live PO | 422, 422, 409 | `backend/app/modules/p2p/routes/rfq.py:1533`, `backend/app/modules/p2p/routes/rfq.py:1535`, `backend/app/modules/p2p/routes/rfq.py:1542` |
| File is a PDF, at most 15 MB, starts with the PDF marker | 415, 413, 415 | `backend/app/modules/p2p/routes/rfq.py:1549`, `backend/app/modules/p2p/routes/rfq.py:1552`, `backend/app/modules/p2p/routes/rfq.py:1554`, `backend/app/modules/p2p/routes/rfq.py:55` |
| SharePoint is configured | 503 otherwise | `backend/app/modules/p2p/routes/rfq.py:1557` |
| Ship-to store exists and is active | 422 | `backend/app/modules/p2p/routes/rfq.py:1240` |
| A requisition line is listed twice | 422 | `backend/app/modules/p2p/routes/rfq.py:1243` |
| Vendor chosen once: quote or vendor master, not both; vendor master only without quotes | 422, 422 | `backend/app/modules/p2p/routes/rfq.py:1248`, `backend/app/modules/p2p/routes/rfq.py:1250` |
| Another buyer or Accounts upload holds the requisition lock | 409 "Another buyer is changing this requisition right now" | `backend/app/modules/p2p/po_split.py:111`, `backend/app/modules/p2p/po_split.py:115` |

The PDF is stored in SharePoint before the requisition row is locked, and removed again if the save fails (`backend/app/modules/p2p/routes/rfq.py:1262`, `backend/app/modules/p2p/routes/rfq.py:1318`, `backend/app/modules/p2p/routes/rfq.py:1322`). A duplicate Tally number saved at the same moment is caught by the database unique index on source and external reference and answered with 409 (`backend/app/modules/p2p/routes/rfq.py:1325`, `backend/app/modules/p2p/routes/rfq.py:1147`, `backend/app/modules/p2p/models/purchase_order.py:121`).

### 3.5 What the upload does after the PO exists

1. The Tally number is stored as `external_ref` and the PDF as the PO document; the requisition history records `po_document_uploaded` (`backend/app/modules/p2p/routes/rfq.py:1584`, `backend/app/modules/p2p/routes/rfq.py:1596`).
2. The PO goes straight into approval (`backend/app/modules/p2p/routes/rfq.py:1299`). See section 5.
3. A Before PO receipt waiting for a PO on the requisition is linked to it and set to `po_created`. When Store cancelled that receipt in the meantime, the upload is refused with 409 and nothing is saved (`backend/app/modules/p2p/routes/rfq.py:1304`, `backend/app/modules/p2p/routes/rfq.py:1307`, `backend/app/modules/p2p/routes/rfq.py:1312`).
4. The hand-off state of the RFQ is recomputed and the approval e-mails are queued (`backend/app/modules/p2p/routes/rfq.py:1316`, `backend/app/modules/p2p/routes/rfq.py:1329`).

### 3.6 Correcting a draft

A PO is a draft when an approver returned it for changes or it was withdrawn from approval (`backend/app/modules/p2p/approvals.py:283`, `backend/app/modules/p2p/approvals.py:284`). The upload itself sends the new PO for approval at once. The routes below work on a draft only.

| Action | Route | Rule | Source |
|---|---|---|---|
| Edit prices, quantity, GST, specification, delivery terms, expected delivery, cost centre | `PATCH /api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}` | `edit` on Purchase Orders. 409 "This PO draft is no longer editable" unless the PO is a draft and the requisition is still being bought. A quantity may be raised above the requisition, never below the floor (422). Any edit increases the PO `revision` | `backend/app/modules/p2p/routes/rfq.py:1457`, `backend/app/modules/p2p/routes/rfq.py:1463`, `backend/app/modules/p2p/routes/rfq.py:1472`, `backend/app/modules/p2p/routes/rfq.py:1494`, `backend/app/modules/p2p/routes/rfq.py:1497`, `backend/app/modules/p2p/routes/rfq.py:1480` |
| Set plant, ship-to store, per-line delivery date and ship-to | `PATCH /api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}/details` | `edit` on Purchase Orders. 409 once the PO has been sent for approval | `backend/app/modules/p2p/routes/mm_quotations.py:468`, `backend/app/modules/p2p/routes/mm_quotations.py:470`, `backend/app/modules/p2p/routes/mm_quotations.py:476`, `backend/app/modules/p2p/routes/mm_quotations.py:477` |
| Replace the Tally PO number and PDF | `POST .../po-draft/{po_id}/document` | `edit` on Purchase Orders and feature `po_document` create. 409 once the PO is no longer a draft ("Raise a PO amendment if the Tally PO changed") | `backend/app/modules/p2p/routes/rfq.py:1603`, `backend/app/modules/p2p/routes/rfq.py:1610`, `backend/app/modules/p2p/routes/rfq.py:1618`, `backend/app/modules/p2p/routes/rfq.py:1625` |
| Open the uploaded Tally PDF | `GET .../po-draft/{po_id}/document/content` | `view` on Purchase Orders and feature `po_document` view. The approvers of the requisition or PO may open it; others must own the PO | `backend/app/modules/p2p/routes/rfq.py:1645`, `backend/app/modules/p2p/routes/rfq.py:1650`, `backend/app/modules/p2p/routes/rfq.py:1652`, `backend/app/modules/p2p/routes/rfq.py:1657` |
| Send for approval again | `POST .../po-draft/{po_id}/submit` | `submit` on Purchase Orders. See section 5 | `backend/app/modules/p2p/routes/rfq.py:1671`, `backend/app/modules/p2p/routes/rfq.py:1677` |
| Discard a draft | `POST .../po-draft/{po_id}/discard` | `edit` on Purchase Orders. Reason of at least 5 characters (422). Only a draft (409). The PO becomes `cancelled`, its Tally number is free again, its quantity is open to order again, and the requisition status is rolled up | `backend/app/modules/p2p/routes/rfq.py:1716`, `backend/app/modules/p2p/routes/rfq.py:1722`, `backend/app/modules/p2p/routes/rfq.py:1738`, `backend/app/modules/p2p/routes/rfq.py:1747`, `backend/app/modules/p2p/routes/rfq.py:1760`, `backend/app/modules/p2p/routes/rfq.py:1537`, `backend/app/modules/p2p/routes/rfq.py:1768` |

Who may change a draft: for a PO Accounts uploaded, only users with `create` on Purchase Orders, and not the person who chose the vendor; for any other PO, its RFQ's owner or a user who works all buyers' lines (`backend/app/modules/p2p/routes/rfq.py:147`, `backend/app/modules/p2p/routes/rfq.py:150`, `backend/app/modules/p2p/routes/rfq.py:157`, `backend/app/modules/p2p/routes/rfq.py:164`). On discard, the requester, the RFQ's buyer and the buyers of the discarded lines receive a bell notification of type `p2p_po_discarded` (`backend/app/modules/p2p/routes/rfq.py:1772`, `backend/app/modules/p2p/routes/rfq.py:1776`).

The minimum quantity of a draft line is the requisition line's remaining need minus the quantity on other live POs, never above the line's own quantity and never below 0 (`backend/app/modules/p2p/pre_po.py:61`, `backend/app/modules/p2p/pre_po.py:69`). Approvers are told when a quantity was raised above the requisition (`backend/app/modules/p2p/pre_po.py:385`).

### 3.7 Edits outside the draft

`PATCH /api/v1/p2p/purchase-orders/{po_id}` accepts only `expected_delivery`, `delivery_terms` and `internal_order_id` (`backend/app/modules/p2p/schemas/purchase_order.py:112`, `backend/app/modules/p2p/schemas/purchase_order.py:113`, `backend/app/modules/p2p/schemas/purchase_order.py:116`). It needs `edit` on Purchase Orders and the PO inside the user's data scope (`backend/app/modules/p2p/routes/purchase_orders.py:83`, `backend/app/modules/p2p/routes/purchase_orders.py:93`). Any other field gives 400 (`backend/app/modules/p2p/routes/purchase_orders.py:98`). After the PO leaves draft, a changed value gives 409 and points to an amendment, to the approver's return, or (for the internal order) to Finance (`backend/app/modules/p2p/routes/purchase_orders.py:107`, `backend/app/modules/p2p/routes/purchase_orders.py:119`). A new internal order must exist and be in a status that accepts purchases, otherwise 400 (`backend/app/modules/p2p/routes/purchase_orders.py:127`, `backend/app/modules/p2p/routes/purchase_orders.py:129`). No screen calls this route (the client method exists, `frontend/src/lib/api.ts:2020`).

`POST /api/v1/p2p/purchase-orders/{po_id}/items/{item_id}/link-item` links an older PO line that has no Item Master id to its item, so goods can be received. It needs `edit` on Purchase Orders and the feature `link_item` edit. A linked line cannot be re-pointed (409), and a `fulfilled` or `cancelled` PO is refused (409) (`backend/app/modules/p2p/routes/purchase_orders.py:146`, `backend/app/modules/p2p/routes/purchase_orders.py:147`, `backend/app/modules/p2p/routes/purchase_orders.py:158`, `backend/app/modules/p2p/routes/purchase_orders.py:166`, `backend/app/modules/p2p/routes/purchase_orders.py:168`). The requisition page calls it (`frontend/src/app/dashboard/p2p/[id]/page.tsx:485`).

## 4. Statuses

### 4.1 PO status

The PO status is one of `draft`, `issued`, `acknowledged`, `partially_fulfilled`, `fulfilled`, `cancelled` (`backend/app/modules/p2p/models/purchase_order.py:15`). The default is `draft` (`backend/app/modules/p2p/models/purchase_order.py:56`).

`issued` is set when the PO is submitted, before approval is complete. A PO with status `issued` may therefore still be waiting for its approvers. The real release is decided by the approval request (section 4.3).

| From | To | What triggers it | Source |
|---|---|---|---|
| (new) | `draft` | The upload builds the draft, then submits it in the same request | `backend/app/modules/p2p/routes/rfq.py:1067`, `backend/app/modules/p2p/routes/rfq.py:1299` |
| `draft` | `issued` | Submit for approval | `backend/app/modules/p2p/approvals.py:628` |
| `issued` | `draft` | An approver returns the PO for changes, or it is withdrawn from approval | `backend/app/modules/p2p/approvals.py:283`, `backend/app/modules/p2p/approvals.py:284` |
| `issued` | `cancelled` | An approver rejects the PO. Its quantity is free for another PO | `backend/app/modules/p2p/approvals.py:276`, `backend/app/modules/p2p/approvals.py:277` |
| `draft` | `cancelled` | Discard draft PO | `backend/app/modules/p2p/routes/rfq.py:1760` |
| `draft` or released | `cancelled` | The requisition is cancelled. The cancel is refused (409) while a PO is in approval, when the requisition is `partially_received` or `received`, and, for an approved PO only, while a goods receipt awaits inspection. The cancel reaches only draft and approved POs. An approved PO needs `cancel` on Purchase Orders (or admin) and a written reason (403, 400) | `backend/app/modules/p2p/routes/p2p_requests.py:1633`, `backend/app/modules/p2p/routes/p2p_requests.py:1636`, `backend/app/modules/p2p/routes/p2p_requests.py:1638`, `backend/app/modules/p2p/routes/p2p_requests.py:1644`, `backend/app/modules/p2p/routes/p2p_requests.py:1648`, `backend/app/modules/p2p/routes/p2p_requests.py:1651`, `backend/app/modules/p2p/routes/p2p_requests.py:1509`, `backend/app/modules/p2p/routes/p2p_requests.py:1665` |
| any live PO | `cancelled` | An approved request to take the vendor back from Accounts, only when nothing is booked on the PO (no goods receipt, vendor bill, service entry, payment, bank guarantee, Before PO receipt, landed-cost voucher or pending amendment); otherwise 409 | `backend/app/modules/p2p/rfq_reopen.py:49`, `backend/app/modules/p2p/rfq_reopen.py:93`, `backend/app/modules/p2p/rfq_reopen.py:297`, `backend/app/modules/p2p/rfq_reopen.py:304` |
| `partially_fulfilled` or `fulfilled` | `partially_fulfilled` or `issued` | A GRN reversal or a return to vendor lowers the accepted quantity and the status is derived again. A closed PO stays `fulfilled` | `backend/app/modules/p2p/routes/goods_receipts.py:339`, `backend/app/modules/p2p/routes/goods_receipts.py:342`, `backend/app/modules/p2p/routes/goods_receipts.py:1283`, `backend/app/modules/p2p/routes/vendor_returns.py:304` |
| any released | derived again | An approved amendment re-derives the status from receipts against the amended quantities | `backend/app/modules/p2p/po_amendments.py:308`, `backend/app/modules/p2p/po_amendments.py:310` |
| `issued` | `partially_fulfilled` or `fulfilled` | Accepted quantity from completed GRNs and accepted service entries compared with the ordered quantity | `backend/app/modules/p2p/routes/goods_receipts.py:344`, `backend/app/modules/p2p/routes/goods_receipts.py:345`, `backend/app/modules/p2p/routes/goods_receipts.py:347` |
| any released | `fulfilled` | Close PO by Accounts (the balance is written off) | `backend/app/modules/p2p/po_desk.py:386`, `backend/app/modules/p2p/routes/goods_receipts.py:339`, `backend/app/modules/p2p/routes/goods_receipts.py:341` |

```mermaid
stateDiagram-v2
    [*] --> draft: upload builds the draft
    draft --> issued: submit for approval
    issued --> draft: returned or withdrawn
    issued --> cancelled: rejected
    draft --> cancelled: discarded
    issued --> partially_fulfilled: part accepted
    issued --> fulfilled: all accepted
    partially_fulfilled --> fulfilled: all accepted
    fulfilled --> partially_fulfilled: GRN reversed or goods returned
    partially_fulfilled --> issued: nothing accepted any more
    fulfilled --> issued: nothing accepted any more
    cancelled --> [*]
```

The status `acknowledged` is in the status list and in the receivable and committing lists, but no code found sets it (`backend/app/modules/p2p/routes/goods_receipts.py:57`, `backend/app/modules/accounts/services/controlling.py:54`). See Open questions.

### 4.2 Requisition status follows the POs

The requisition header status is a roll-up of its live POs: any PO in approval gives `po_raised`; otherwise any draft gives `po_drafted`; otherwise `received` when every PO is fulfilled and nothing is left to order, `partially_received` when any PO is part or fully fulfilled, else `po_approved` (`backend/app/modules/p2p/po_split.py:290`, `backend/app/modules/p2p/po_split.py:292`, `backend/app/modules/p2p/po_split.py:294`, `backend/app/modules/p2p/po_split.py:296`, `backend/app/modules/p2p/po_split.py:298`). With no live PO the requisition returns to `approved`, or `vendor_quotations` while an RFQ is out for quotes (`vendor_selected` when every such RFQ is a Before PO RFQ), or closes by itself when nothing is left to buy (`backend/app/modules/p2p/po_split.py:327`, `backend/app/modules/p2p/po_split.py:238`, `backend/app/modules/p2p/po_split.py:339`).

### 4.3 When a PO counts as released

A PO is released when it is not `draft` or `cancelled` and its own approval request is `approved`. A PO from the legacy source `tally` counts as released from import. A PO approved before the approval engine has no request, and its requisition status decides (`backend/app/modules/p2p/po_split.py:140`, `backend/app/modules/p2p/po_split.py:144`, `backend/app/modules/p2p/po_split.py:146`, `backend/app/modules/p2p/po_split.py:149`, `backend/app/modules/p2p/po_split.py:152`).

### 4.4 Tracking stage

PO tracking turns the PO status, release state, store release, closing and requisition status into one stage per PO (`backend/app/modules/p2p/po_tracking.py:73`):

| Stage | Label | Rule | Source |
|---|---|---|---|
| `awaiting_po` | Awaiting PO (with Accounts) | A vendor sent to Accounts with awarded quantity and no PO. Not a PO; a row of its own | `backend/app/modules/p2p/po_tracking.py:48`, `backend/app/modules/p2p/po_tracking.py:302`, `backend/app/modules/p2p/po_tracking.py:374` |
| `draft` | Draft | PO status `draft` | `backend/app/modules/p2p/po_tracking.py:49`, `backend/app/modules/p2p/po_tracking.py:84` |
| `returned` | Returned for changes | PO status `draft` and the latest approval request is `returned` | `backend/app/modules/p2p/po_tracking.py:50`, `backend/app/modules/p2p/po_tracking.py:85` |
| `in_approval` | In approval | Not draft or cancelled, and not released | `backend/app/modules/p2p/po_tracking.py:51`, `backend/app/modules/p2p/po_tracking.py:86` |
| `approved` | Approved - not yet sent to store | A released Accounts PO not yet moved to the store | `backend/app/modules/p2p/po_tracking.py:52`, `backend/app/modules/p2p/po_tracking.py:90` |
| `with_vendor` | With vendor | Released, nothing delivered | `backend/app/modules/p2p/po_tracking.py:53`, `backend/app/modules/p2p/po_tracking.py:99` |
| `partly_received` | Partly received | Released, status `partially_fulfilled` | `backend/app/modules/p2p/po_tracking.py:54`, `backend/app/modules/p2p/po_tracking.py:97` |
| `received` | Received | Released, status `fulfilled`, requisition still open | `backend/app/modules/p2p/po_tracking.py:55`, `backend/app/modules/p2p/po_tracking.py:93` |
| `short_closed` | Short-closed | Closed by Accounts with a balance, or the requisition closed while the PO was not fulfilled | `backend/app/modules/p2p/po_tracking.py:56`, `backend/app/modules/p2p/po_tracking.py:88`, `backend/app/modules/p2p/po_tracking.py:95` |
| `closed` | Closed | Closed by Accounts with nothing owing, or fulfilled with the requisition closed | `backend/app/modules/p2p/po_tracking.py:57`, `backend/app/modules/p2p/po_tracking.py:89`, `backend/app/modules/p2p/po_tracking.py:94` |
| `rejected` | Rejected | PO `cancelled` and the latest approval request is `rejected` | `backend/app/modules/p2p/po_tracking.py:58`, `backend/app/modules/p2p/po_tracking.py:83` |
| `cancelled` | Cancelled | PO `cancelled` otherwise | `backend/app/modules/p2p/po_tracking.py:59`, `backend/app/modules/p2p/po_tracking.py:83` |

Only `with_vendor` and `partly_received` count as awaited from the vendor. Only those stages can be overdue, count in open value, or be reminded (`backend/app/modules/p2p/po_tracking.py:63`).

## 5. Approval

Each PO has its own approval request in the central approval engine. The transaction type is `p2p.purchase_order` (entity `p2p_purchase_order`), module Procurement, tab Purchase Orders. The code default is one stage, "Partner (final approval)". The type is registered with `allow_self_approval=False`, `distinct_approvers=True` and a mandatory approver comment (`backend/app/modules/p2p/approvals.py:364`, `backend/app/modules/p2p/approvals.py:370`, `backend/app/modules/p2p/approvals.py:373`, `backend/app/modules/p2p/approvals.py:375`).

When the stored workflow does not exist yet, it is seeded from the old Procurement settings list `po_approvers` (all must approve) followed by the Partner stage (`backend/app/modules/p2p/approvals.py:403`, `backend/app/modules/p2p/approvals.py:405`, `backend/app/modules/p2p/approvals.py:408`). The approval type is listed in [approval types](../../03-reference/approval-types.md).

### 5.1 Checks before submit

The rows from "The PO has lines" to "The vendor is still active" run in `_send_po_for_approval`, which both the upload and the draft submit call (`backend/app/modules/p2p/routes/rfq.py:1784`). The cost centre check and the approval engine rows run inside `p2p_approvals.submit_po`, which `_send_po_for_approval` calls (`backend/app/modules/p2p/routes/rfq.py:1817`, `backend/app/modules/p2p/approvals.py:624`, `backend/app/modules/p2p/approvals.py:625`). The last row runs only in the draft submit route, not in the upload.

| Check | Status and text | Source |
|---|---|---|
| The PO has lines | 400 "has no line items" | `backend/app/modules/p2p/routes/rfq.py:1789`, `backend/app/modules/p2p/routes/rfq.py:1790` |
| Every line has a unit price above 0 | 400 "Enter a unit price for every line before sending the PO for approval" | `backend/app/modules/p2p/routes/rfq.py:1791`, `backend/app/modules/p2p/routes/rfq.py:1795` |
| A ship-to store is set | 400 "Pick where the goods ... are delivered" | `backend/app/modules/p2p/routes/rfq.py:1798` |
| Tally PO number and PDF are present | 400 "Upload the Tally PO ..." | `backend/app/modules/p2p/routes/rfq.py:1803` |
| The vendor is still active in the vendor master | 409 | `backend/app/modules/p2p/routes/rfq.py:1808`, `backend/app/modules/p2p/routes/rfq.py:731` |
| A department running-cost requisition has a cost centre or an internal order on the PO | 400 | `backend/app/modules/p2p/purpose.py:408`, `backend/app/modules/p2p/purpose.py:411` |
| Every stage that applies has an approver | 422 "Can't submit for approval"; a document is never approved without an approver | `backend/app/modules/organization/services/approval_engine.py:826`, `backend/app/modules/organization/services/approval_engine.py:830` |
| The PO has no pending approval already | 409 | `backend/app/modules/organization/services/approval_engine.py:806` |
| The PO is a draft of a requisition still being bought | 409 "can't be sent for approval" | `backend/app/modules/p2p/routes/rfq.py:1693`, `backend/app/modules/p2p/routes/rfq.py:1698` |

If the approval workflow is switched off, the engine plans no stage and approves the request at once (`backend/app/modules/organization/services/approval_engine.py:822`, `backend/app/modules/organization/services/approval_engine.py:823`, `backend/app/modules/organization/services/approval_engine.py:849`). Whether the workflow is on is a setting of the live system. See Open questions.

### 5.2 What the approver sees

The approval title carries risk flags: quantity raised above the requisition, vendor not L1 on a line, single quotation, and (Accounts PO) rate differs from the award (`backend/app/modules/p2p/approvals.py:630`, `backend/app/modules/p2p/approvals.py:632`, `backend/app/modules/p2p/approvals.py:634`, `backend/app/modules/p2p/approvals.py:636`, `backend/app/modules/p2p/approvals.py:638`). The same flags are fields an approval stage condition can use (`backend/app/modules/p2p/approvals.py:133`, `backend/app/modules/p2p/approvals.py:134`, `backend/app/modules/p2p/approvals.py:135`, `backend/app/modules/p2p/approvals.py:137`). The single-quotation flag is also true when the PO has no RFQ, or its RFQ is flagged single or carries a reason (`backend/app/modules/p2p/approvals.py:533`, `backend/app/modules/p2p/approvals.py:536`). A risk check that fails counts as a risk, not as "no risk" (`backend/app/modules/p2p/approvals.py:566`). The single-quotation rule counts the eligible vendors per line against the Procurement setting `rfq_min_vendors` (default 1 when empty) (`backend/app/modules/p2p/approvals.py:524`, `backend/app/modules/p2p/approvals.py:538`).

### 5.3 Decisions

| Outcome | Effect on the PO | Source |
|---|---|---|
| Approved | The item rates are updated from the PO; the requisition records the final approval and the approver's comment; event `po_approved` | `backend/app/modules/p2p/approvals.py:266`, `backend/app/modules/p2p/approvals.py:267`, `backend/app/modules/p2p/approvals.py:268`, `backend/app/modules/p2p/approvals.py:274` |
| Rejected | PO `cancelled`; a Before PO receipt behind it returns to waiting for a PO | `backend/app/modules/p2p/approvals.py:276`, `backend/app/modules/p2p/approvals.py:279` |
| Returned or withdrawn | PO back to `draft` | `backend/app/modules/p2p/approvals.py:283`, `backend/app/modules/p2p/approvals.py:284` |

A decision changes only that PO: the handler sets the status of that PO and then rolls the requisition up. It never rejects or returns the requisition (`backend/app/modules/p2p/approvals.py:251`, `backend/app/modules/p2p/approvals.py:254`, `backend/app/modules/p2p/approvals.py:288`). After every decision the requisition status is rolled up and the RFQ hand-off state is recomputed (`backend/app/modules/p2p/approvals.py:288`, `backend/app/modules/p2p/approvals.py:289`). For a rejection or a return, the RFQ's buyer, the requester and whoever uploaded the PO get a bell with the reason (`backend/app/modules/p2p/approvals.py:323`, `backend/app/modules/p2p/approvals.py:340`). For an approved Accounts PO, the Accounts users receive the notification type `p2p_po_desk_po_ready` asking for Move to GRN. They are the users picked in Procurement › Settings › "Accounts users (make the PO)" who are active and hold `create` on Purchase Orders (`backend/app/modules/p2p/approvals.py:314`, `backend/app/modules/p2p/approvals.py:318`, `backend/app/modules/p2p/rfq_handoff.py:88`, `backend/app/modules/p2p/rfq_handoff.py:91`, `backend/app/modules/p2p/rfq_handoff.py:92`, `backend/app/modules/p2p/rfq_handoff.py:95`).

The route `POST /api/v1/p2p/requests/{pr_id}/approve-po` also decides a PO. It needs `view` on Purchase Orders, the requisition in status `po_raised`, and a `po_id` when more than one PO waits (`backend/app/modules/p2p/routes/p2p_requests.py:1457`, `backend/app/modules/p2p/routes/p2p_requests.py:1468`, `backend/app/modules/p2p/routes/p2p_requests.py:1472`, `backend/app/modules/p2p/routes/p2p_requests.py:1453`, `backend/app/modules/p2p/routes/p2p_requests.py:1484`).

## 6. Accounts work on a PO (PO desk)

The URL prefix `/p2p/po-desk` is internal. The work sits inside Purchase Orders (`backend/app/modules/p2p/routes/po_desk.py:1`, `backend/app/modules/p2p/routes/po_desk.py:42`). The tick on Purchase Orders decides: `view` reads, `create` checks papers and uploads, `edit` moves to GRN and closes (`backend/app/modules/p2p/routes/po_desk.py:45`, `backend/app/modules/p2p/routes/po_desk.py:49`).

### 6.1 Papers checked

A vendor that has no approved PO yet is a new vendor on the hand-off. Its PO cannot be uploaded until an Accounts user clicks Papers checked, and that user must not be the person who chose the vendor (`backend/app/modules/p2p/po_desk.py:209`, `backend/app/modules/p2p/po_desk.py:224`, `backend/app/modules/p2p/po_desk.py:229`). The route needs `create` on Purchase Orders (`backend/app/modules/p2p/routes/po_desk.py:120`).

### 6.2 Move to GRN

A PO Accounts uploaded reaches the store only after Move to GRN. The action is refused (409) when:

| Condition | Source |
|---|---|
| The PO is cancelled | `backend/app/modules/p2p/po_desk.py:299` |
| The PO was not uploaded by Accounts (the store receives it as soon as it is approved) | `backend/app/modules/p2p/po_desk.py:301` |
| The user chose the vendor (403, separation of duties) | `backend/app/modules/p2p/po_desk.py:304`, `backend/app/modules/p2p/po_desk.py:281` |
| The PO is already with the store | `backend/app/modules/p2p/po_desk.py:305` |
| The PO is a draft or not yet approved | `backend/app/modules/p2p/po_desk.py:308` |
| A request to take the vendor back is pending | `backend/app/modules/p2p/po_desk.py:311`, `backend/app/modules/p2p/po_desk.py:241` |

On success the PO records `released_to_store_at` and `released_to_store_by_id`, the requisition and RFQ history record `po_released_to_store`, and the buyer and requester receive the notification type `p2p_po_released_to_store` (`backend/app/modules/p2p/po_desk.py:313`, `backend/app/modules/p2p/po_desk.py:316`, `backend/app/modules/p2p/po_desk.py:323`, `backend/app/modules/p2p/po_desk.py:325`). Until then the goods receipt refuses the PO with a message that names the Accounts users (`backend/app/modules/p2p/routes/goods_receipts.py:80`, `backend/app/modules/p2p/routes/goods_receipts.py:82`). The pending-PO picker of the GRN lists an Accounts PO only after release (`backend/app/modules/p2p/routes/goods_receipts.py:442`, `backend/app/modules/p2p/routes/goods_receipts.py:443`).

### 6.3 Close PO (short-close)

Close PO writes off the quantity never received and sets the PO to `fulfilled`. The requisition line is not reopened (`backend/app/modules/p2p/po_desk.py:384`, `backend/app/modules/p2p/po_desk.py:386`, `backend/app/modules/p2p/po_desk.py:394`).

| Condition (409 unless stated) | Source |
|---|---|
| The PO is cancelled | `backend/app/modules/p2p/po_desk.py:345` |
| The PO was not uploaded by Accounts. Its buyer short-closes the requisition line instead | `backend/app/modules/p2p/po_desk.py:347` |
| Already closed | `backend/app/modules/p2p/po_desk.py:351` |
| The user chose the vendor (403) | `backend/app/modules/p2p/po_desk.py:353`, `backend/app/modules/p2p/po_desk.py:281` |
| Not approved yet | `backend/app/modules/p2p/po_desk.py:354` |
| Approved but not yet moved to the store | `backend/app/modules/p2p/po_desk.py:357` |
| A request to take the vendor back is pending | `backend/app/modules/p2p/po_desk.py:360` |
| A goods receipt is still waiting for the quality check | `backend/app/modules/p2p/po_desk.py:361`, `backend/app/modules/p2p/po_desk.py:362` |
| An amendment is waiting for approval | `backend/app/modules/p2p/po_desk.py:366`, `backend/app/modules/p2p/po_desk.py:367` |
| A service entry is still a draft | `backend/app/modules/p2p/po_desk.py:370`, `backend/app/modules/p2p/po_desk.py:371` |
| A balance exists and the reason is shorter than 10 characters (422) | `backend/app/modules/p2p/po_desk.py:378`, `backend/app/modules/p2p/po_desk.py:45` |

The written-off balance of a line is the ordered quantity minus the accepted received quantity, stored in `closed_short_qty` (`backend/app/modules/p2p/po_desk.py:374`, `backend/app/modules/p2p/po_desk.py:375`, `backend/app/modules/p2p/po_desk.py:385`). The audit text shows the value before GST at the PO rate (`backend/app/modules/p2p/po_desk.py:389`, `backend/app/modules/p2p/po_desk.py:390`). A closed PO stays `fulfilled` when a GRN is reversed or goods are returned, and refuses further receipts (`backend/app/modules/p2p/routes/goods_receipts.py:339`, `backend/app/modules/p2p/routes/goods_receipts.py:726`). The buyer and requester receive the notification type `p2p_po_closed` (`backend/app/modules/p2p/po_desk.py:406`, `backend/app/modules/p2p/po_desk.py:407`).

### 6.4 Queue API

`GET /api/v1/p2p/po-desk/queue` lists live hand-offs with counts for the states `awaiting_po`, `draft`, `in_approval`, `approved`, `released`, `closed` and `reopen_pending`. It needs `view` on Purchase Orders, and returns 422 for an unknown state (`backend/app/modules/p2p/po_desk.py:90`, `backend/app/modules/p2p/po_desk.py:97`, `backend/app/modules/p2p/routes/po_desk.py:53`, `backend/app/modules/p2p/routes/po_desk.py:58`). No screen calls it; the All POs view shows the same vendors as `awaiting_po` rows (`frontend/src/lib/api.ts:1939`, `backend/app/modules/p2p/po_tracking.py:302`).

## 7. Tally PO import (legacy route)

The bulk upload of Tally POs was removed. POs already uploaded that way keep the source `tally` (`backend/app/modules/p2p/routes/tally_po_import.py:26`, `backend/app/modules/p2p/routes/tally_po_import.py:37`). Today the route file serves one endpoint: `GET /api/v1/p2p/tally-po-import/{po_id}/document/content`, which downloads the attached Tally PDF. It needs `view` on Purchase Orders and the feature `po_document` view, applies the PO data scope, and returns 404 when the PO is not a `tally` PO or has no document (`backend/app/modules/p2p/routes/tally_po_import.py:37`, `backend/app/modules/p2p/routes/tally_po_import.py:43`, `backend/app/modules/p2p/routes/tally_po_import.py:44`, `backend/app/modules/p2p/routes/tally_po_import.py:32`, `backend/app/modules/p2p/routes/tally_po_import.py:46`).

Such a PO counts as released from import, needs no portal approval to be received, and is excluded from the Accounts hand-off states (`backend/app/modules/p2p/po_split.py:146`, `backend/app/modules/p2p/routes/goods_receipts.py:106`, `backend/app/modules/p2p/rfq_handoff.py:255`). One Tally number belongs to one source and external reference pair (`backend/app/modules/p2p/models/purchase_order.py:121`). No code found creates a PO with source `tally` today.

## 8. Delivery reminders

A scheduled job runs daily at 08:30 (time zone Asia/Kolkata) and chases POs whose expected delivery date has passed (`backend/app/main.py:912`, `backend/app/main.py:947`, `backend/app/main.py:948`). A PO qualifies when its status is `issued`, `acknowledged` or `partially_fulfilled`, its stage is `with_vendor` or `partly_received`, its requisition is not closed, cancelled or rejected, and a balance remains (`backend/app/modules/p2p/po_tracking.py:575`, `backend/app/modules/p2p/po_tracking.py:578`, `backend/app/modules/p2p/po_tracking.py:579`, `backend/app/modules/p2p/po_tracking.py:581`). The buyer is the RFQ's buyer, else the requisition's assigned buyer or the PO creator (`backend/app/tasks/po_overdue_reminders.py:36`).

The role event `po_delivery_overdue` is sent once per PO. The buyer also gets a bell with Teams and an e-mail, at most once per day per PO, on every day the PO stays overdue (`backend/app/modules/p2p/notify.py:194`, `backend/app/modules/p2p/notify.py:198`, `backend/app/tasks/po_overdue_reminders.py:48`, `backend/app/tasks/po_overdue_reminders.py:70`, `backend/app/tasks/po_overdue_reminders.py:85`). Job and event are listed in [scheduled jobs](../../03-reference/scheduled-jobs.md) and [notification events](../../03-reference/notification-events.md).

## 9. Who can do what

Permission ids have the form `module:tab:action`, and features `module:tab.feature:action` (`docs/03-reference/permissions.md:6`). The Purchase Orders tab has the actions view, create, edit, delete, approve, reject, export, print, submit and cancel (`backend/app/core/permission_registry.py:37`, `backend/app/core/permission_registry.py:103`). The features of the tab are registered in `backend/app/core/features/p2p.py:81`.

| Action | Permission | Data scope | Source |
|---|---|---|---|
| List POs, open one PO | `p2p:purchase_orders:view` | PO data scope | `backend/app/modules/p2p/routes/purchase_orders.py:42`, `backend/app/modules/p2p/routes/purchase_orders.py:54`, `backend/app/modules/p2p/routes/purchase_orders.py:70`, `backend/app/modules/p2p/routes/purchase_orders.py:79` |
| Change delivery fields of a PO | `p2p:purchase_orders:edit` | PO data scope | `backend/app/modules/p2p/routes/purchase_orders.py:83`, `backend/app/modules/p2p/routes/purchase_orders.py:93` |
| Link a PO line to the Item Master | `p2p:purchase_orders:edit` and `p2p:purchase_orders.link_item:edit` | PO data scope | `backend/app/modules/p2p/routes/purchase_orders.py:147`, `backend/app/modules/p2p/routes/purchase_orders.py:158` |
| Upload PO (buyer) | `p2p:purchase_orders:create`, `p2p:purchase_orders:submit`, `p2p:purchase_orders.po_document:create` | The RFQ's owner, or all buyers' lines | `backend/app/modules/p2p/routes/rfq.py:1189`, `backend/app/modules/p2p/routes/rfq.py:1203`, `backend/app/modules/p2p/routes/rfq.py:1204`, `backend/app/modules/p2p/routes/rfq.py:1207` |
| Upload PO (Accounts), Papers checked | `p2p:purchase_orders:create` (upload also `submit` and `po_document` create) | Every hand-off for PO makers; others only requisitions in their scope | `backend/app/modules/p2p/routes/po_desk.py:122`, `backend/app/modules/p2p/routes/po_desk.py:135`, `backend/app/modules/p2p/routes/po_desk.py:140`, `backend/app/modules/p2p/routes/po_desk.py:141` |
| Edit, discard a draft | `p2p:purchase_orders:edit` | RFQ owner, or Accounts PO makers for an Accounts PO | `backend/app/modules/p2p/routes/rfq.py:1463`, `backend/app/modules/p2p/routes/rfq.py:1722`, `backend/app/modules/p2p/routes/rfq.py:147` |
| Upload or replace the Tally PO on a draft | `p2p:purchase_orders:edit` and `p2p:purchase_orders.po_document:create` | Same | `backend/app/modules/p2p/routes/rfq.py:1610`, `backend/app/modules/p2p/routes/rfq.py:1618` |
| Send a draft for approval | `p2p:purchase_orders:submit` | Same | `backend/app/modules/p2p/routes/rfq.py:1677` |
| Move to GRN, Close PO | `p2p:purchase_orders:edit` | PO makers skip the data scope for an Accounts PO; others need the PO in scope | `backend/app/modules/p2p/routes/po_desk.py:164`, `backend/app/modules/p2p/routes/po_desk.py:173`, `backend/app/modules/p2p/po_desk.py:261` |
| Read the list of vendor papers on a hand-off (`GET /p2p/po-desk/handoffs/{id}`) | `view` on Purchase Orders. The file names are returned only to holders of feature `p2p:purchase_orders.documents:view` (explicit tick only); others get an empty list | Entry readable only when its requisition is in the user's scope. Users with `create` on Purchase Orders read every entry | `backend/app/core/features/p2p.py:100`, `backend/app/modules/p2p/routes/po_desk.py:65`, `backend/app/modules/p2p/routes/po_desk.py:68`, `backend/app/modules/p2p/routes/po_desk.py:69`, `backend/app/modules/p2p/routes/po_desk.py:73`, `backend/app/modules/p2p/routes/po_desk.py:82` |
| Open a shared vendor file (`GET /p2p/po-desk/handoffs/{id}/documents/{shared_id}/content`) | Desk readers: `create` on Purchase Orders plus feature `documents` view. Section holders: `view` on the tab plus feature `documents` view. Anyone else: `view` on R.F.Q plus feature `p2p:vendors.documents:view` | Section holders need the requisition in scope. Anyone else must be able to read the RFQ itself | `backend/app/modules/p2p/routes/po_desk.py:94`, `backend/app/modules/p2p/routes/po_desk.py:95`, `backend/app/modules/p2p/routes/po_desk.py:96`, `backend/app/modules/p2p/routes/po_desk.py:97`, `backend/app/modules/p2p/routes/po_desk.py:98`, `backend/app/modules/p2p/routes/po_desk.py:103`, `backend/app/modules/p2p/routes/po_desk.py:105`, `backend/app/modules/p2p/routes/po_desk.py:107`, `backend/app/modules/p2p/routes/po_desk.py:108` |
| Download the Word PO | `view` on Purchase Orders; changing it needs `edit` | PO data scope | `backend/app/modules/p2p/reports/purchase_order.py:373`, `backend/app/modules/p2p/reports/purchase_order.py:375`, `backend/app/modules/p2p/reports/purchase_order.py:379` |
| Decide a PO | The engine's approvers; `view` on Purchase Orders for the `approve-po` route | Approvers see what they approve | `backend/app/modules/p2p/routes/p2p_requests.py:1468`, `backend/app/modules/p2p/access.py:95` |

The Purchase Orders data scope has these rules: own is the user who drafted the PO; assigned is the buyer of the RFQ it was ordered on (a PO with no RFQ uses the requisition's header buyer); PO makers may also read every PO Accounts uploaded, but only on read requests (`backend/app/modules/p2p/access.py:74`, `backend/app/modules/p2p/access.py:76`, `backend/app/modules/p2p/access.py:77`, `backend/app/modules/p2p/access.py:78`, `backend/app/modules/p2p/access.py:69`). A role with no scope set for a module gets the default scope `assigned` (own and assigned) (`backend/app/core/config.py:63`, `backend/app/core/data_scope.py:91`).

Prices are blanked in PO responses for a user who holds `view` on Purchase Orders but not the feature `p2p:purchase_orders.prices:view` and not `edit`. A user who reaches PO data without `view` on the tab is not governed by the switch and keeps seeing prices (`backend/app/modules/p2p/pricing.py:46`, `backend/app/modules/p2p/pricing.py:48`, `backend/app/modules/p2p/pricing.py:51`, `backend/app/modules/p2p/pricing.py:100`). The list and open routes pass their output through this mask (`backend/app/modules/p2p/routes/purchase_orders.py:67`, `backend/app/modules/p2p/routes/purchase_orders.py:80`).

Which buttons need which tick on the draft page: the draft is editable only when the PO is a draft and the user has `edit` on Purchase Orders; Download PO needs the feature `po_document` view; Discard needs the draft to be editable and the user to be the RFQ's buyer or hold the all-lines grant (`frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:175`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:180`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:183`).

## 10. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| PO number | `PO-<year>-<4 digits>`, one series per calendar year, taken as the highest number plus one under a lock | `backend/app/modules/p2p/service.py:48`, `backend/app/modules/p2p/service.py:52`, `backend/app/modules/p2p/service.py:58` |
| Tally PO number | Free text of at most 100 characters, stored as `external_ref` | `backend/app/modules/p2p/routes/rfq.py:1535`, `backend/app/modules/p2p/routes/rfq.py:1584` |

The upload route never passes a PO number, so every PO built by upload takes the generated number (`backend/app/modules/p2p/routes/rfq.py:1272`, `backend/app/modules/p2p/routes/rfq.py:1058`).

### 10.1 The Word PO

The portal builds the PO as a managed Word document of record (entity `p2p_purchase_order`, "Save & Edit in Word", versioned) laid out like the Tally purchase order: boxed header, Description of Goods grid, GST lines, amount in words, numbered declaration and authorised signatory block (`backend/app/modules/p2p/reports/purchase_order.py:1`, `backend/app/modules/p2p/reports/purchase_order.py:395`). Rules:

- CGST and SGST print for a buyer and vendor in the same GST state; IGST for different states; one plain GST line when either state is unknown (`backend/app/modules/p2p/reports/purchase_order.py:127`, `backend/app/modules/p2p/reports/purchase_order.py:128`).
- The declaration is the PO terms box, one numbered point per line. An empty box falls back to the company default terms (`backend/app/modules/p2p/reports/purchase_order.py:42`, `backend/app/modules/p2p/reports/purchase_order.py:54`).
- The terms box is made when the PO is drafted: the company terms from Procurement settings (or the RFQ's copy) and the late-delivery clause agreed on the RFQ. The vendor's own terms are not printed on the PO (`backend/app/modules/p2p/routes/rfq.py:1832`, `backend/app/modules/p2p/routes/rfq.py:1838`, `backend/app/modules/p2p/routes/rfq.py:1841`, `backend/app/modules/p2p/routes/rfq.py:1073`).
- The destination prints the plant, store and store address (`backend/app/modules/p2p/reports/purchase_order.py:104`, `backend/app/modules/p2p/reports/purchase_order.py:111`).
- Opening the document needs `view` on Purchase Orders. Changing it needs `edit`, and once the PO has left draft it can change only after an approved amendment (`amendment_no` above 0), otherwise 409 "it is the version the approvers signed off" (`backend/app/modules/p2p/reports/purchase_order.py:373`, `backend/app/modules/p2p/reports/purchase_order.py:375`, `backend/app/modules/p2p/reports/purchase_order.py:382`, `backend/app/modules/p2p/reports/purchase_order.py:383`).
- The draft page saves the draft, then creates the document if none exists or it is out of date, and downloads it as `PO-<number>.docx` (`frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:224`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:226`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:228`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:233`).

The Tally PDF is a separate file: the signed Tally print stored on the PO as its document (`backend/app/modules/p2p/models/purchase_order.py:78`, `backend/app/modules/p2p/models/purchase_order.py:81`). The Word PO and the Tally PDF are two documents. The Tally number and PDF are required before the PO can be sent for approval, while the Word PO is not (`backend/app/modules/p2p/routes/rfq.py:1803`).

### 10.2 Mail and notifications

| Event | Who is told | Source |
|---|---|---|
| PO sent for approval | Approvers of the current stage by the engine (bell and Teams), and a PO approval e-mail with the PO and line items, queued after commit. The e-mail is best effort; its success or failure is written to the requisition history | `backend/app/modules/p2p/approvals.py:640`, `backend/app/modules/organization/services/approval_engine.py:853`, `backend/app/modules/p2p/routes/rfq.py:1329`, `backend/app/modules/p2p/routes/p2p_requests.py:104`, `backend/app/utils/email.py:426`, `backend/app/utils/email.py:465` |
| PO sent for approval | Role event `po_submitted` for the people who follow POs, skipping the approvers already told | `backend/app/modules/p2p/notify.py:144`, `backend/app/modules/p2p/notify.py:154` |
| PO decided | Role event `po_decided`, skipping the submitter and the requester | `backend/app/modules/p2p/notify.py:157`, `backend/app/modules/p2p/notify.py:168` |
| PO raised | The notification rule "Purchase Order Raised" fires | `backend/app/modules/p2p/routes/rfq.py:1825` |

No code found mails or sends the PO to the vendor. The decision notice says the PO "can go to the vendor" (`backend/app/modules/p2p/notify.py:159`). See Open questions.

## 11. Goods receipt link

Goods receipt, Before PO receipts and returns to vendor are documented in [Store - Receipts](../store/receipts.md). This section lists only the effects on the PO.

| Effect | Rule | Source |
|---|---|---|
| Receivable PO | A GRN is accepted only for a PO with status `issued`, `acknowledged` or `partially_fulfilled`, otherwise 409 | `backend/app/modules/p2p/routes/goods_receipts.py:57`, `backend/app/modules/p2p/routes/goods_receipts.py:747`, `backend/app/modules/p2p/routes/goods_receipts.py:748` |
| Approval gate | The PO's own approval must be complete; a PO Accounts uploaded also needs Move to GRN. A `tally` PO needs neither. A closed requisition refuses receipt | `backend/app/modules/p2p/routes/goods_receipts.py:88`, `backend/app/modules/p2p/routes/goods_receipts.py:102`, `backend/app/modules/p2p/routes/goods_receipts.py:106`, `backend/app/modules/p2p/routes/goods_receipts.py:749` |
| Closed PO | Refused with 409 | `backend/app/modules/p2p/routes/goods_receipts.py:726` |
| Outstanding quantity | A line may not receive more than the PO line quantity minus what was received before and what is in the same GRN, otherwise 409 "exceeds what's still outstanding on the PO" | `backend/app/modules/p2p/routes/goods_receipts.py:805`, `backend/app/modules/p2p/routes/goods_receipts.py:807`, `backend/app/modules/p2p/routes/goods_receipts.py:811` |
| Service lines | Never received on a GRN (422); accepted service entries count as received | `backend/app/modules/p2p/routes/goods_receipts.py:790`, `backend/app/modules/p2p/routes/goods_receipts.py:335` |
| PO status | After each completed GRN, the PO becomes `partially_fulfilled` or `fulfilled` from accepted quantity (accepted minus returned) against the ordered total; with nothing accepted it stays `issued` | `backend/app/modules/p2p/routes/goods_receipts.py:314`, `backend/app/modules/p2p/routes/goods_receipts.py:332`, `backend/app/modules/p2p/routes/goods_receipts.py:342`, `backend/app/modules/p2p/routes/goods_receipts.py:344` |
| Requisition | Ordered and received quantity, receipt status and the requisition status are rolled up from all its POs | `backend/app/modules/p2p/routes/goods_receipts.py:358`, `backend/app/modules/p2p/routes/goods_receipts.py:376`, `backend/app/modules/p2p/routes/goods_receipts.py:385` |
| Valuation rate | The stock is valued at the PO line rate plus the planned delivery costs per unit | `backend/app/modules/p2p/routes/goods_receipts.py:165`, `backend/app/modules/p2p/routes/goods_receipts.py:170` |
| Invoiced quantity checks | Reversing a GRN is refused (409) when the vendor invoices on the PO already cover more than would remain received. The PO line floor in an amendment uses the invoiced quantity too | `backend/app/modules/p2p/routes/goods_receipts.py:1217`, `backend/app/modules/p2p/routes/goods_receipts.py:1223`, `backend/app/modules/p2p/po_amendments.py:80` |

## 12. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| RFQ and awards | A PO line names the quotation line it came from; the awarded quantity not yet on a live PO is what remains | `backend/app/modules/p2p/routes/rfq.py:1126`, `backend/app/modules/p2p/routes/rfq.py:210` |
| Item Master | A PO line carries the Item Master id copied from the requisition line. Its item category is derived from the Item Master item type when the draft is built, and decides stock, service or asset | `backend/app/modules/p2p/routes/rfq.py:1115`, `backend/app/modules/p2p/routes/rfq.py:1124`, `backend/app/modules/p2p/item_link.py:54`, `backend/app/modules/p2p/item_link.py:60`, `backend/app/modules/p2p/models/purchase_order.py:25` |
| Item rates | On final approval the PO updates the saved vendor rates. A new draft is checked against the source list and its lines are first priced from the saved item rate; the uploaded Tally prices then replace them with price source `manual` | `backend/app/modules/p2p/approvals.py:267`, `backend/app/modules/p2p/routes/rfq.py:1104`, `backend/app/modules/p2p/routes/rfq.py:1107`, `backend/app/modules/p2p/routes/rfq.py:1293` |
| Projects | A PO line copies the project (and unit) of its requisition line, and a GRN line copies it from the PO line | `backend/app/modules/p2p/order_project_links.py:151`, `backend/app/modules/p2p/order_project_links.py:161` |
| Finance | A PO may carry an internal order and a cost centre; the open value of POs in the statuses `issued`, `acknowledged`, `partially_fulfilled`, `fulfilled` is the internal order's commitment; vendor invoice lines reference PO lines | `backend/app/modules/p2p/models/purchase_order.py:70`, `backend/app/modules/p2p/models/purchase_order.py:75`, `backend/app/modules/accounts/services/controlling.py:54`, `backend/app/modules/accounts/services/controlling.py:391`, `backend/app/modules/p2p/routes/po_reports.py:49` |
| Store | Approved POs feed the GRN picker; a Before PO receipt is linked to the PO built from the same requisition | `backend/app/modules/p2p/routes/goods_receipts.py:432`, `backend/app/modules/p2p/routes/rfq.py:1312` |
| Quality | A vendor blocked on the approved vendor list gets no PO for those items | `backend/app/modules/p2p/routes/rfq.py:1097`, `backend/app/modules/p2p/routes/rfq.py:1099` |

## 13. Not built or switched off

- No screen creates a PO by typing it. The buyer's Upload PO route is closed for RFQs that have a stage, which is every new RFQ (`backend/app/modules/p2p/routes/rfq.py:1211`, `backend/app/modules/p2p/routes/rfq.py:57`).
- The bulk Tally PO upload was removed; only the PDF download route remains (`backend/app/modules/p2p/routes/tally_po_import.py:37`).
- The PO status `acknowledged` has no code that sets it (section 4.1).
- `PATCH /api/v1/p2p/purchase-orders/{po_id}` has no screen (section 3.7).
- `GET /api/v1/p2p/po-desk/queue` has no screen (section 6.4).
- The status labels in the draft page map (`pending_approval`, `approved`, `rejected`, `closed`) do not match PO status values; only `draft` and `cancelled` match, and other values fall back to a title-cased status text (`frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:43`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:44`).
- Two comments are out of date. The router comment names a "legacy PR create-po route" that does not exist, and the `build_po_draft` description says the Before PO receipt route shares it, but its only caller is the upload (`backend/app/modules/p2p/routes/purchase_orders.py:20`, `backend/app/modules/p2p/routes/rfq.py:986`, `backend/app/modules/p2p/routes/rfq.py:987`, `backend/app/modules/p2p/routes/rfq.py:1272`).

## Open questions

- Is the Purchase order approval workflow switched on in the live system, and which stages does it have? The code default is one Partner stage, and the engine plans no stage and approves at once when the workflow is off (`backend/app/modules/p2p/approvals.py:370`, `backend/app/modules/organization/services/approval_engine.py:823`, `backend/app/modules/organization/services/approval_engine.py:849`). Looked at: the transaction registration and the engine submit. The stored workflow is data.
- Should the PO be sent to the vendor from the portal? Looked at: `backend/app/utils/email.py` and the PO routes; the only PO e-mails are the approval e-mail and the overdue reminder (`backend/app/utils/email.py:426`, `backend/app/utils/email.py:474`). No vendor mail was found.
- Should the status `acknowledged` be removed or built? It is read in several places and never written (see section 4.1). Looked at: every assignment to `po.status` under `backend/app/modules/p2p`.
- The Purchase Orders page comment says counters follow the active filters, while the API counts ignore the stage, overdue and due-soon choice (`frontend/src/components/p2p/POTrackingList.tsx:197`, `backend/app/modules/p2p/po_tracking.py:396`). Which behaviour is intended?
