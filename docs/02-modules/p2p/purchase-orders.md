---
doc_id: ERP-MOD-P2P-007
title: Procurement - Purchase orders (creation, Accounts work, approval, tracking, closing)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, Accounts team, Store team, approvers, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/routes/purchase_orders.py, backend/app/modules/p2p/routes/po_desk.py, backend/app/modules/p2p/routes/tally_po_import.py, backend/app/modules/p2p/routes/rfq.py, backend/app/modules/p2p/po_desk.py, backend/app/modules/p2p/po_split.py, backend/app/modules/p2p/po_tracking.py, backend/app/modules/p2p/po_terms.py, backend/app/modules/p2p/po_signature.py, backend/app/modules/p2p/routes/po_terms.py, backend/app/modules/p2p/routes/pr_lines.py, backend/app/modules/p2p/approvals.py, backend/app/modules/p2p/reports/purchase_order.py, frontend/src/app/dashboard/p2p/purchase-orders/, frontend/src/components/p2p/
---

# Procurement - Purchase orders

This document describes the purchase order (PO) in the Procurement module: how a PO is created from an RFQ and its awards, the Tally PO that must accompany it, the terms pages and the Director's stamp and signature, the PO statuses, approval, the Accounts work (papers check, Close PO), the purchaser's work (terms pages, Move to GRN, Send to vendor, delivery date change), PO tracking, numbering and documents.

Related documents: [PO amendments](po-amendments.md), [Service entries and landed cost](service-entries-and-landed-cost.md), [Reports and MIS](reports-and-mis.md). Generated references: [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

The PO sits between the RFQ (quotations and awards) and the goods receipt in Store. An approved PO is what the store receives against, and what Finance matches the vendor invoice to. Goods receipt behaviour is documented from the Store side in [Store - Receipts](../store/receipts.md).

A PO is never typed from scratch. Its lines come from the requisition lines (`backend/app/modules/p2p/routes/rfq.py:978`, `backend/app/modules/p2p/routes/rfq.py:1370`), and the PO itself is made in Tally: the Tally PO number and PDF are uploaded in the portal and are mandatory before approval (`backend/app/modules/p2p/routes/rfq.py:1871`). The PO routes file offers no create route: it has only list, "to send to vendor", open, PATCH of delivery fields and link-item (`backend/app/modules/p2p/routes/purchase_orders.py:42`, `backend/app/modules/p2p/routes/purchase_orders.py:104`, `backend/app/modules/p2p/routes/purchase_orders.py:117`, `backend/app/modules/p2p/routes/purchase_orders.py:180`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Purchase Orders, view "All POs" | `/dashboard/p2p/purchase-orders` | Every PO with its tracking stage, plus one row per vendor sent to Accounts that has no PO yet. A row opens the PO in a split view beside the list. Needs `view` on Purchase Orders. The list has two count chips ("All" and "Awaiting PO (with Accounts)") and an "Open value" total; the other statuses, delivery, purchaser, dates and project are in the Filter menu | `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:23`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:64`, `frontend/src/components/p2p/POTrackingList.tsx:215`, `frontend/src/components/p2p/POTrackingList.tsx:216`, `frontend/src/components/p2p/POTrackingList.tsx:219`, `frontend/src/components/p2p/POTrackingList.tsx:226` |
| Purchase Orders, view "Before PO" | same page | Goods the store received before a PO existed. Needs `create` on Purchase Orders | `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:24`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:63` |
| PO side detail | opens from a row of All POs | Header with Close, "Open requisition & this PO", the PO vendor actions (section 14) and, for the stage `reupload`, "Upload corrected Tally PO". Tabs Items, Receipts, Approval, Accounts (only for a PO made from a hand-off), Documents (needs feature `po_document` view), Timeline | `frontend/src/components/p2p/POTrackingDetail.tsx:147`, `frontend/src/components/p2p/POTrackingDetail.tsx:148`, `frontend/src/components/p2p/POTrackingDetail.tsx:149`, `frontend/src/components/p2p/POTrackingDetail.tsx:150` |
| Open a PO by link | `/dashboard/p2p/purchase-orders/open/[id]` | A PO number clicked anywhere in the app. With `view` on Purchase Orders it opens All POs with that PO picked (`?po=<signed ref>`); without it, the PO's requisition page | `frontend/src/app/dashboard/p2p/purchase-orders/open/[id]/page.tsx:25`, `frontend/src/components/p2p/POTrackingList.tsx:107` |
| Sent to Accounts entry | `/dashboard/p2p/purchase-orders/sent/[id]` | One vendor sent to Accounts. Tabs Details (awarded lines, terms from the RFQ, the purchaser's note), Documents (vendor papers; only with the feature `documents` view) and Purchase orders. The "Next step" panel offers Upload PO and Ask to reopen, and Papers checked only when the server requires it for a new vendor. Each PO row offers Move to GRN and Close PO when the user's ticks allow, and "Upload corrected Tally PO" for a PO returned as a PO mistake | `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:129`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:284`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:296`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:309`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:313`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:171`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:175`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:415` |
| Purchase Order draft page | `/dashboard/p2p/purchase-orders/new?rfq=<ref>&po=<ref>` | Opened from the requisition's "Edit & send for approval" for a draft that the purchaser drafted or that an approver returned. A draft is corrected here: prices, quantity, dates, ship-to, Tally PO, Save, Download PO, Send for approval, Discard draft PO. Opened without an RFQ it says POs are not created here | `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:167`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:265`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:292` |
| PO approval redirect | `/dashboard/p2p/purchase-orders/[id]` | The approval inbox links here with the PO id; the page opens the requisition (Procurement tab, `?from=po-approval&po=`) and names the PO | `frontend/src/app/dashboard/p2p/purchase-orders/[id]/page.tsx:22`, `frontend/src/app/dashboard/p2p/purchase-orders/[id]/page.tsx:23` |
| Old links | `/dashboard/p2p/po-tracking`, `/dashboard/p2p/po-approval` | Redirect to the Purchase Orders page | `frontend/src/app/dashboard/p2p/po-tracking/page.tsx:11`, `frontend/src/app/dashboard/p2p/po-approval/page.tsx:11` |

The Purchase Orders page shows a message when the role has neither `view` nor `create` on Purchase Orders (`frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:37`). PO approvals are not decided on this page. The approval transaction links to the PO page, which opens the requisition where the PO is decided (`backend/app/modules/p2p/approvals.py:457`, `frontend/src/app/dashboard/p2p/purchase-orders/[id]/page.tsx:22`).

On the requisition page the PO block shows, for a draft PO, "Edit & send for approval" and "Discard draft PO" (for an Accounts PO the text says the purchaser sends it from Add terms pages, and only Discard draft PO is offered), then the PO's details, the "Send to vendor" row (the PO vendor actions), "Change" next to the expected delivery, and "Move to GRN" in the Store row (`frontend/src/app/dashboard/p2p/[id]/page.tsx:1211`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1215`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1219`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1254`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1282`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1291`).

## 3. Creating a PO

### 3.1 The two upload routes

Both routes run the same build (`_perform_upload`). They differ in who may use them and in what happens after the PO is built.

| Route | Who | When it is refused | What follows | Source |
|---|---|---|---|---|
| `POST /api/v1/p2p/rfqs/{rfq_id}/upload-po` (the purchaser's Upload PO) | The RFQ's purchaser, with `create` and `submit` on Purchase Orders and the feature `po_document` create | 409 when the RFQ has a stage. A new RFQ starts at the stage `selection`, so this route serves only RFQs started before the Send to Accounts flow | The PO goes straight into approval | `backend/app/modules/p2p/routes/rfq.py:1177`, `backend/app/modules/p2p/routes/rfq.py:1198`, `backend/app/modules/p2p/routes/rfq.py:1199`, `backend/app/modules/p2p/routes/rfq.py:1200`, `backend/app/modules/p2p/routes/rfq.py:1203`, `backend/app/modules/p2p/routes/rfq.py:1207`, `backend/app/modules/p2p/routes/rfq.py:1307` |
| `POST /api/v1/p2p/po-desk/handoffs/{handoff_id}/upload-po` (Accounts) | A user with `create` and `submit` on Purchase Orders and feature `po_document` create. The vendor is fixed to the hand-off | 409 when the vendor was taken back or a reopen request is pending, and (only if the server requires it) when a new vendor's papers are not checked; 422 when the body names `vendor_id` or `vendor_tier`, or a different `vendor_quotation_id`. Whoever chose the vendor may upload: no separation-of-duties block remains | The PO is built and runs the same readiness checks as a submit, but is NOT sent for approval. It stays a draft with `waiting_on` = `buyer_terms` and waits for the purchaser's terms pages (section 14) | `backend/app/modules/p2p/routes/po_desk.py:133`, `backend/app/modules/p2p/routes/po_desk.py:144`, `backend/app/modules/p2p/routes/po_desk.py:145`, `backend/app/modules/p2p/routes/po_desk.py:151`, `backend/app/modules/p2p/po_desk.py:195`, `backend/app/modules/p2p/po_desk.py:205`, `backend/app/modules/p2p/po_desk.py:210`, `backend/app/modules/p2p/routes/rfq.py:1300`, `backend/app/modules/p2p/routes/rfq.py:1301` |

The Accounts route flags the PO `store_release_required`, so the store can receive it only after Move to GRN (`backend/app/modules/p2p/routes/rfq.py:1280`). When the hand-off carries `delivery_days`, the PO's expected delivery is the upload date plus those days and the date in the upload is ignored (`backend/app/modules/p2p/routes/po_desk.py:162`).

### 3.2 What an upload carries

The request has three form parts: `tally_po_no`, `details` (JSON) and the PDF `file` (`backend/app/modules/p2p/routes/rfq.py:1181`, `backend/app/modules/p2p/routes/rfq.py:1182`, `backend/app/modules/p2p/routes/rfq.py:1183`). The JSON fields are:

| Field | Meaning | Source |
|---|---|---|
| `vendor_quotation_id` | The vendor's quote on this RFQ whose awarded lines the PO takes | `backend/app/modules/p2p/schemas/purchase_order.py:92` |
| `vendor_tier`, `selection_reason` | Pick the vendor of an L1 to L4 quote file. Any tier other than L1 needs a reason | `backend/app/modules/p2p/schemas/purchase_order.py:93`, `backend/app/modules/p2p/schemas/purchase_order.py:94`, `backend/app/modules/p2p/routes/rfq.py:1008` |
| `vendor_id` | Vendor master pick, only for an RFQ with no quotes | `backend/app/modules/p2p/schemas/purchase_order.py:96`, `backend/app/modules/p2p/routes/rfq.py:1249` |
| `ship_to_location_id` | Required. The store the goods are delivered to | `backend/app/modules/p2p/schemas/purchase_order.py:97` |
| `expected_delivery`, `delivery_terms` | Optional. Delivery terms fall back to the quote's payment terms, then the RFQ's payment terms | `backend/app/modules/p2p/schemas/purchase_order.py:98`, `backend/app/modules/p2p/schemas/purchase_order.py:99`, `backend/app/modules/p2p/routes/rfq.py:1275` |
| `cost_center_id` | Still accepted by the API and checked to exist and be active, but neither upload dialog has a field for it, so no screen sets it. A cost centre is not asked on any requisition or PO any more | `backend/app/modules/p2p/schemas/purchase_order.py:100`, `backend/app/modules/p2p/routes/rfq.py:1281`, `backend/app/modules/p2p/purpose.py:418` |
| `lines` | At least one. Each line has `pr_item_id`, optional `quantity` (above 0), `unit_price` (required, above 0) and `tax_rate` (0 to 100). The schema allows an empty `tax_rate`, but the route answers 422 when it is missing, so it is required in practice | `backend/app/modules/p2p/schemas/purchase_order.py:79`, `backend/app/modules/p2p/schemas/purchase_order.py:82`, `backend/app/modules/p2p/schemas/purchase_order.py:83`, `backend/app/modules/p2p/schemas/purchase_order.py:101`, `backend/app/modules/p2p/routes/rfq.py:1253`, `backend/app/modules/p2p/routes/rfq.py:1255` |

### 3.3 How lines and quantities are decided

1. Awards decide the quantity. With `vendor_quotation_id`, each line must be awarded to that vendor, and the quantity may not exceed what is awarded and not yet on a live PO. An omitted quantity means all that remains (`backend/app/modules/p2p/routes/rfq.py:1404`, `backend/app/modules/p2p/routes/rfq.py:1414`, `backend/app/modules/p2p/routes/rfq.py:1423`).
2. An RFQ that has awards refuses an upload with no vendor quotation, so a PO cannot ignore the awarded quantities (`backend/app/modules/p2p/routes/rfq.py:1430`, `backend/app/modules/p2p/routes/rfq.py:1433`).
3. Without awards the quantity defaults to what is left to order on the requisition line (`backend/app/modules/p2p/routes/rfq.py:1436`, `backend/app/modules/p2p/routes/rfq.py:1442`).
4. Across all live (not cancelled) POs, the quantity ordered per requisition line may not exceed what is still to buy. The to-buy quantity is the requisition quantity minus stock issued and minus short-closed quantity (`backend/app/modules/p2p/po_split.py:168`, `backend/app/modules/p2p/po_split.py:159`, `backend/app/modules/p2p/po_split.py:204`).
5. A line may only come from an active line of the same RFQ (`backend/app/modules/p2p/routes/rfq.py:1042`, `backend/app/modules/p2p/routes/rfq.py:1387`).
6. Every line must carry a GST percent; 0 is allowed for an exempt item (`backend/app/modules/p2p/routes/rfq.py:1253`).
7. The purchaser rule: a line bought by another purchaser cannot go on this RFQ owner's PO unless the user may work all buyers' lines, or the RFQ was created before 2026-10-31 (`backend/app/modules/p2p/routes/rfq.py:1381`, `backend/app/modules/p2p/routes/rfq.py:1395`, `backend/app/modules/p2p/routes/rfq.py:1351`).

The draft is built with the PR line data (item, make, part code, unit), the Item Master id, the line's item category, the price from the upload, and the quotation line it came from (`backend/app/modules/p2p/routes/rfq.py:1109`). The uploaded unit price and GST percent are written to each line with price source `manual` (`backend/app/modules/p2p/routes/rfq.py:1291`, `backend/app/modules/p2p/routes/rfq.py:1293`). The PO value is always the sum of the line totals, and is empty while any line is unpriced (`backend/app/modules/p2p/routes/rfq.py:970`, `backend/app/modules/p2p/routes/rfq.py:1295`). A line total is quantity times price plus the GST percent (`backend/app/modules/p2p/service.py:101`, `backend/app/modules/p2p/service.py:107`).

### 3.4 Checks before the PO is saved

| Check | Result | Source |
|---|---|---|
| The requisition is approved and still being bought | 409 otherwise | `backend/app/modules/p2p/routes/rfq.py:1575`, `backend/app/modules/p2p/po_split.py:38` |
| The RFQ is submitted (status `locked`) | 409 "RFQ ... is still a draft" | `backend/app/modules/p2p/routes/rfq.py:1579` |
| Vendor exists in the vendor master and is Active | 409 for a quote's vendor; 400 for a vendor-master pick | `backend/app/modules/p2p/routes/rfq.py:728`, `backend/app/modules/p2p/routes/rfq.py:730`, `backend/app/modules/p2p/routes/rfq.py:737`, `backend/app/modules/p2p/routes/rfq.py:739` |
| Vendor not blocked on the Quality approved vendor list for those items | Error with the status the Quality service returns | `backend/app/modules/p2p/routes/rfq.py:1093`, `backend/app/modules/p2p/routes/rfq.py:1095` |
| An item that has a source list is ordered only from a listed, unblocked vendor valid on the PO date | 409 naming the item and the approved sources | `backend/app/modules/p2p/routes/rfq.py:1100`, `backend/app/modules/p2p/info_records.py:110` |
| Tally PO number present, at most 100 characters, and on no other live PO | 422, 422, 409 | `backend/app/modules/p2p/routes/rfq.py:1542`, `backend/app/modules/p2p/routes/rfq.py:1544`, `backend/app/modules/p2p/routes/rfq.py:1551` |
| File is a PDF, at most 15 MB, starts with the PDF marker | 415, 413, 415 | `backend/app/modules/p2p/routes/rfq.py:1561`, `backend/app/modules/p2p/routes/rfq.py:1564`, `backend/app/modules/p2p/routes/rfq.py:1567`, `backend/app/modules/p2p/routes/rfq.py:55` |
| SharePoint is configured | 503 otherwise | `backend/app/modules/p2p/routes/rfq.py:1567` |
| Ship-to store exists and is active | 422 | `backend/app/modules/p2p/routes/rfq.py:1240` |
| A requisition line is listed twice | 422 | `backend/app/modules/p2p/routes/rfq.py:1243` |
| Vendor chosen once: quote or vendor master, not both; vendor master only without quotes | 422, 422 | `backend/app/modules/p2p/routes/rfq.py:1248`, `backend/app/modules/p2p/routes/rfq.py:1250` |
| Another purchaser or Accounts upload holds the requisition lock | 409 "Another purchaser is changing this requisition right now ..." | `backend/app/modules/p2p/po_split.py:111`, `backend/app/modules/p2p/po_split.py:115` |

The PDF is stored in SharePoint before the requisition row is locked, and removed again if the save fails (`backend/app/modules/p2p/routes/rfq.py:1262`, `backend/app/modules/p2p/routes/rfq.py:1326`, `backend/app/modules/p2p/routes/rfq.py:1330`). A duplicate Tally number saved at the same moment is caught by the database unique index on source and external reference and answered with 409 (`backend/app/modules/p2p/routes/rfq.py:1333`, `backend/app/modules/p2p/routes/rfq.py:1143`, `backend/app/modules/p2p/models/purchase_order.py:121`).

### 3.5 What the upload does after the PO exists

1. The Tally number is stored as `external_ref` and the PDF as the PO document, together with its SHA-256 fingerprint inside the PO's terms record; the requisition history records `po_document_uploaded` (`backend/app/modules/p2p/routes/rfq.py:1595`).
2. The purchaser's upload sends the PO straight into approval (`backend/app/modules/p2p/routes/rfq.py:1307`). The Accounts upload instead runs the readiness checks of section 5.1, sets `waiting_on` to `buyer_terms`, writes the history entry `po_uploaded_for_terms`, rolls the requisition up so it shows a PO draft, and tells the purchaser (`backend/app/modules/p2p/routes/rfq.py:1300`, `backend/app/modules/p2p/routes/rfq.py:1301`, `backend/app/modules/p2p/routes/rfq.py:1302`, `backend/app/modules/p2p/routes/rfq.py:1327`). See section 14.
3. A Before PO receipt waiting for a PO on the requisition is linked to it and set to `po_created`. When Store cancelled that receipt in the meantime, the upload is refused with 409 and nothing is saved (`backend/app/modules/p2p/routes/rfq.py:1311`, `backend/app/modules/p2p/routes/rfq.py:1316`, `backend/app/modules/p2p/routes/rfq.py:1321`).
4. The hand-off state of the RFQ is recomputed. For the purchaser's route the approval e-mails are queued after the commit; for Accounts' route they go out later, when the purchaser sends the PO for approval (`backend/app/modules/p2p/routes/rfq.py:1324`, `backend/app/modules/p2p/routes/rfq.py:1340`).

### 3.6 Correcting a draft

A PO is a draft when it was just built by Accounts' upload (waiting for the purchaser), when an approver returned it for changes, or when it was withdrawn from approval (`backend/app/modules/p2p/approvals.py:329`). The purchaser's upload sends the new PO for approval at once. The routes below work on a draft only.

| Action | Route | Rule | Source |
|---|---|---|---|
| Edit prices, quantity, GST, specification, delivery terms, expected delivery | `PATCH /api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}` | `edit` on Purchase Orders. 409 "This PO draft is no longer editable" unless the PO is a draft and the requisition is still being bought. A quantity may be raised above the requisition, never below the floor (422). Any edit increases the PO `revision`. The body may still carry `cost_center_id` (checked if present); no screen sends it | `backend/app/modules/p2p/routes/rfq.py:1469`, `backend/app/modules/p2p/routes/rfq.py:1488`, `backend/app/modules/p2p/routes/rfq.py:1507`, `backend/app/modules/p2p/routes/rfq.py:1492` |
| Set plant, ship-to store, per-line delivery date and ship-to | `PATCH /api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}/details` | `edit` on Purchase Orders. 409 once the PO has been sent for approval | `backend/app/modules/p2p/routes/mm_quotations.py:468`, `backend/app/modules/p2p/routes/mm_quotations.py:476` |
| Replace the Tally PO number and PDF | `POST .../po-draft/{po_id}/document` | `edit` on Purchase Orders and feature `po_document` create. 409 once the PO is no longer a draft ("Raise a PO amendment if the Tally PO changed"). For a PO waiting in `accounts_reupload` this is the corrected upload: the new number and file replace the old, `revision` rises, `waiting_on` becomes `buyer_terms`, and the purchaser is told again | `backend/app/modules/p2p/routes/rfq.py:1622`, `backend/app/modules/p2p/routes/rfq.py:1629`, `backend/app/modules/p2p/routes/rfq.py:1643`, `backend/app/modules/p2p/routes/rfq.py:1645`, `backend/app/modules/p2p/routes/rfq.py:1669`, `backend/app/modules/p2p/routes/rfq.py:1672` |
| Open the uploaded Tally PDF | `GET .../po-draft/{po_id}/document/content` | `view` on Purchase Orders and feature `po_document` view. The approvers of the requisition or PO may open it; Accounts people read an RFQ once a vendor of it was sent to Accounts. A PDF opens joined with its two terms pages (and stamped and signed once approved); `?with_terms=false` gives the bare Tally file, which Accounts use on the Sent to Accounts page | `backend/app/modules/p2p/routes/rfq.py:1695`, `backend/app/modules/p2p/routes/rfq.py:1701`, `backend/app/modules/p2p/routes/rfq.py:1703`, `backend/app/modules/p2p/routes/rfq.py:1717`, `backend/app/modules/p2p/routes/rfq.py:1725` |
| Send for approval again | `POST .../po-draft/{po_id}/submit` | `submit` on Purchase Orders. Refused with 409 for a PO Accounts uploaded: its purchaser sends it from Add terms pages. See section 5 | `backend/app/modules/p2p/routes/rfq.py:1733`, `backend/app/modules/p2p/routes/rfq.py:1739`, `backend/app/modules/p2p/routes/rfq.py:1763` |
| Discard a draft | `POST .../po-draft/{po_id}/discard` | `edit` on Purchase Orders. Reason of at least 5 characters (422). Only a draft (409). The PO becomes `cancelled`, its Tally number is free again, its quantity is open to order again, and the requisition status is rolled up | `backend/app/modules/p2p/routes/rfq.py:1783`, `backend/app/modules/p2p/routes/rfq.py:1789`, `backend/app/modules/p2p/routes/rfq.py:1806` |

Who may change a draft: for a PO Accounts uploaded, only users with `create` on Purchase Orders (the person who chose the vendor included); for any other PO, its RFQ's owner or a user who works all purchasers' lines (`backend/app/modules/p2p/routes/rfq.py:147`, `backend/app/modules/p2p/routes/rfq.py:150`, `backend/app/modules/p2p/routes/rfq.py:154`). On discard, the requester, the RFQ's purchaser and the purchasers of the discarded lines receive a bell notification of type `p2p_po_discarded` (`backend/app/modules/p2p/routes/rfq.py:1840`, `backend/app/modules/p2p/routes/rfq.py:1844`). The requisition's Discard popup is titled "Discard draft PO" and warns that discarding cancels the PO and does not send it again; "Keep the draft" closes it (`frontend/src/components/p2p/DiscardPoDraftDialog.tsx:47`, `frontend/src/components/p2p/DiscardPoDraftDialog.tsx:58`).

The minimum quantity of a draft line is the requisition line's remaining need minus the quantity on other live POs, never above the line's own quantity and never below 0 (`backend/app/modules/p2p/pre_po.py:61`, `backend/app/modules/p2p/pre_po.py:69`). Approvers are told when a quantity was raised above the requisition (`backend/app/modules/p2p/pre_po.py:385`).

### 3.7 Edits outside the draft

`PATCH /api/v1/p2p/purchase-orders/{po_id}` accepts only `expected_delivery`, `delivery_terms` and `internal_order_id` (`backend/app/modules/p2p/schemas/purchase_order.py:112`, `backend/app/modules/p2p/schemas/purchase_order.py:113`, `backend/app/modules/p2p/schemas/purchase_order.py:116`). It needs `edit` on Purchase Orders and the PO inside the user's data scope (`backend/app/modules/p2p/routes/purchase_orders.py:117`, `backend/app/modules/p2p/routes/purchase_orders.py:127`). Any other field gives 400 (`backend/app/modules/p2p/routes/purchase_orders.py:132`). After the PO leaves draft, a changed value gives 409 and points to an amendment, to the approver's return, or (for the internal order) to Finance (`backend/app/modules/p2p/routes/purchase_orders.py:141`, `backend/app/modules/p2p/routes/purchase_orders.py:153`). A new internal order must exist and be in a status that accepts purchases, otherwise 400 (`backend/app/modules/p2p/routes/purchase_orders.py:161`, `backend/app/modules/p2p/routes/purchase_orders.py:163`). No screen calls this route (the client method exists, `frontend/src/lib/api.ts:2090`).

`POST /api/v1/p2p/purchase-orders/{po_id}/items/{item_id}/link-item` links an older PO line that has no Item Master id to its item, so goods can be received. It needs `edit` on Purchase Orders and the feature `link_item` edit. A linked line cannot be re-pointed (409), and a `fulfilled` or `cancelled` PO is refused (409) (`backend/app/modules/p2p/routes/purchase_orders.py:180`, `backend/app/modules/p2p/routes/purchase_orders.py:181`, `backend/app/modules/p2p/routes/purchase_orders.py:192`, `backend/app/modules/p2p/routes/purchase_orders.py:200`, `backend/app/modules/p2p/routes/purchase_orders.py:202`). The requisition page calls it (`frontend/src/app/dashboard/p2p/[id]/page.tsx:645`).

## 4. Statuses

### 4.1 PO status

The PO status is one of `draft`, `issued`, `acknowledged`, `partially_fulfilled`, `fulfilled`, `cancelled` (`backend/app/modules/p2p/models/purchase_order.py:15`). The default is `draft` (`backend/app/modules/p2p/models/purchase_order.py:56`).

`issued` is set when the PO is submitted, before approval is complete. A PO with status `issued` may therefore still be waiting for its approvers. The real release is decided by the approval request (section 4.3).

| From | To | What triggers it | Source |
|---|---|---|---|
| (new) | `draft` | The purchaser's upload builds the draft and submits it in the same request. Accounts' upload builds the draft and leaves it waiting for the purchaser's terms pages | `backend/app/modules/p2p/routes/rfq.py:1300`, `backend/app/modules/p2p/routes/rfq.py:1307` |
| `draft` | `issued` | Submit for approval: the purchaser's upload, the draft page's Send for approval, or the purchaser's Save in Add terms pages | `backend/app/modules/p2p/approvals.py:720`, `backend/app/modules/p2p/routes/po_terms.py:243` |
| `issued` | `draft` | An approver returns the PO for changes, or it is withdrawn from approval. A PO Accounts uploaded then waits in `accounts_reupload` (returned as a PO mistake) or `buyer_terms` (any other return, or a withdrawal); see section 5.3 | `backend/app/modules/p2p/approvals.py:329`, `backend/app/modules/p2p/approvals.py:345` |
| `issued` | `cancelled` | An approver rejects the PO. Its quantity is free for another PO | `backend/app/modules/p2p/approvals.py:321`, `backend/app/modules/p2p/approvals.py:322` |
| `draft` | `cancelled` | Discard draft PO | `backend/app/modules/p2p/routes/rfq.py:1783` |
| `draft` or released | `cancelled` | The requisition is cancelled. The cancel is refused (409) while a PO is in approval, when the requisition is `partially_received` or `received`, and, for an approved PO only, while a goods receipt awaits inspection. The cancel reaches only draft and approved POs. An approved PO needs `cancel` on Purchase Orders (or admin) and a written reason (403, 400) | `backend/app/modules/p2p/routes/p2p_requests.py:1812`, `backend/app/modules/p2p/routes/p2p_requests.py:1815`, `backend/app/modules/p2p/routes/p2p_requests.py:1817`, `backend/app/modules/p2p/routes/p2p_requests.py:1818`, `backend/app/modules/p2p/routes/p2p_requests.py:1820`, `backend/app/modules/p2p/routes/p2p_requests.py:1827`, `backend/app/modules/p2p/routes/p2p_requests.py:1831`, `backend/app/modules/p2p/routes/p2p_requests.py:1834` |
| any live PO | `cancelled` | An approved request to take the vendor back from Accounts, only when nothing is booked on the PO (no goods receipt, vendor bill, service entry, payment, bank guarantee, Before PO receipt, landed-cost voucher or pending amendment); otherwise 409 | `backend/app/modules/p2p/rfq_reopen.py:49`, `backend/app/modules/p2p/rfq_reopen.py:93`, `backend/app/modules/p2p/rfq_reopen.py:297`, `backend/app/modules/p2p/rfq_reopen.py:304` |
| `partially_fulfilled` or `fulfilled` | `partially_fulfilled` or `issued` | A GRN reversal or a return to vendor lowers the accepted quantity and the status is derived again. A closed PO stays `fulfilled` | `backend/app/modules/p2p/routes/goods_receipts.py:333`, `backend/app/modules/p2p/routes/goods_receipts.py:336`, `backend/app/modules/p2p/routes/goods_receipts.py:1329`, `backend/app/modules/p2p/routes/vendor_returns.py:304` |
| any released | derived again | An approved amendment re-derives the status from receipts against the amended quantities | `backend/app/modules/p2p/po_amendments.py:308`, `backend/app/modules/p2p/po_amendments.py:310` |
| `issued` | `partially_fulfilled` or `fulfilled` | Accepted quantity from completed GRNs and accepted service entries compared with the ordered quantity | `backend/app/modules/p2p/routes/goods_receipts.py:338`, `backend/app/modules/p2p/routes/goods_receipts.py:339`, `backend/app/modules/p2p/routes/goods_receipts.py:341` |
| any released | `fulfilled` | Close PO by Accounts (the balance is written off) | `backend/app/modules/p2p/po_desk.py:421`, `backend/app/modules/p2p/routes/goods_receipts.py:333`, `backend/app/modules/p2p/routes/goods_receipts.py:335` |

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

The status `acknowledged` is in the status list and in the receivable and committing lists, but no code found sets it (`backend/app/modules/p2p/routes/goods_receipts.py:56`, `backend/app/modules/accounts/services/controlling.py:54`). See Open questions.

### 4.2 Requisition status follows the POs

The requisition header status is a roll-up of its live POs: any PO in approval gives `po_raised`; otherwise any draft gives `po_drafted`; otherwise `received` when every PO is fulfilled and nothing is left to order, `partially_received` when any PO is part or fully fulfilled, else `po_approved` (`backend/app/modules/p2p/po_split.py:290`, `backend/app/modules/p2p/po_split.py:292`, `backend/app/modules/p2p/po_split.py:294`, `backend/app/modules/p2p/po_split.py:296`, `backend/app/modules/p2p/po_split.py:298`). With no live PO the requisition returns to `approved`, or `vendor_quotations` while an RFQ is out for quotes (`vendor_selected` when every such RFQ is a Before PO RFQ), or closes by itself when nothing is left to buy (`backend/app/modules/p2p/po_split.py:327`, `backend/app/modules/p2p/po_split.py:238`, `backend/app/modules/p2p/po_split.py:339`).

### 4.3 When a PO counts as released

A PO is released when it is not `draft` or `cancelled` and its own approval request is `approved`. A PO from the legacy source `tally` counts as released from import. A PO approved before the approval engine has no request, and its requisition status decides (`backend/app/modules/p2p/po_split.py:140`, `backend/app/modules/p2p/po_split.py:144`, `backend/app/modules/p2p/po_split.py:146`, `backend/app/modules/p2p/po_split.py:149`, `backend/app/modules/p2p/po_split.py:152`).

### 4.4 Tracking stage

PO tracking turns the PO status, release state, store release, closing and requisition status into one stage per PO (`backend/app/modules/p2p/po_tracking.py:77`):

| Stage | Label | Rule | Source |
|---|---|---|---|
| `awaiting_po` | Awaiting PO (with Accounts) | A vendor sent to Accounts with awarded quantity and no PO. Not a PO; a row of its own | `backend/app/modules/p2p/po_tracking.py:50`, `backend/app/modules/p2p/po_tracking.py:313`, `backend/app/modules/p2p/po_tracking.py:385` |
| `draft` | Draft | PO status `draft` and not waiting on the purchaser or on Accounts | `backend/app/modules/p2p/po_tracking.py:50`, `backend/app/modules/p2p/po_tracking.py:90` |
| `buyer_terms` | Waiting for purchaser's terms | PO status `draft` and `waiting_on` = `buyer_terms`: Accounts uploaded the Tally PO and the purchaser has to add the terms pages. Read before `returned` | `backend/app/modules/p2p/po_tracking.py:53`, `backend/app/modules/p2p/po_tracking.py:91`, `backend/app/modules/p2p/po_tracking.py:92` |
| `reupload` | Returned - Accounts to upload a corrected Tally PO | PO status `draft` and `waiting_on` = `accounts_reupload`: an approver returned it as a PO mistake | `backend/app/modules/p2p/po_tracking.py:54`, `backend/app/modules/p2p/po_tracking.py:93`, `backend/app/modules/p2p/po_tracking.py:94` |
| `returned` | Returned for changes | PO status `draft` and the latest approval request is `returned` | `backend/app/modules/p2p/po_tracking.py:52`, `backend/app/modules/p2p/po_tracking.py:95` |
| `in_approval` | In approval | Not draft or cancelled, and not released | `backend/app/modules/p2p/po_tracking.py:55`, `backend/app/modules/p2p/po_tracking.py:96` |
| `approved` | Approved - not yet sent to store | A released Accounts PO not yet moved to the store | `backend/app/modules/p2p/po_tracking.py:56`, `backend/app/modules/p2p/po_tracking.py:100` |
| `with_vendor` | With vendor | Released, nothing delivered | `backend/app/modules/p2p/po_tracking.py:57`, `backend/app/modules/p2p/po_tracking.py:109` |
| `partly_received` | Partly received | Released, status `partially_fulfilled` | `backend/app/modules/p2p/po_tracking.py:58`, `backend/app/modules/p2p/po_tracking.py:107` |
| `received` | Received | Released, status `fulfilled`, requisition still open | `backend/app/modules/p2p/po_tracking.py:59`, `backend/app/modules/p2p/po_tracking.py:103` |
| `short_closed` | Short-closed | Closed by Accounts with a balance, or the requisition closed while the PO was not fulfilled | `backend/app/modules/p2p/po_tracking.py:60`, `backend/app/modules/p2p/po_tracking.py:98`, `backend/app/modules/p2p/po_tracking.py:105` |
| `closed` | Closed | Closed by Accounts with nothing owing, or fulfilled with the requisition closed | `backend/app/modules/p2p/po_tracking.py:61`, `backend/app/modules/p2p/po_tracking.py:99`, `backend/app/modules/p2p/po_tracking.py:104` |
| `rejected` | Rejected | PO `cancelled` and the latest approval request is `rejected` | `backend/app/modules/p2p/po_tracking.py:62`, `backend/app/modules/p2p/po_tracking.py:89` |
| `cancelled` | Cancelled | PO `cancelled` otherwise | `backend/app/modules/p2p/po_tracking.py:63`, `backend/app/modules/p2p/po_tracking.py:89` |

Only `with_vendor` and `partly_received` count as awaited from the vendor. Only those stages can be overdue, count in open value, or be reminded (`backend/app/modules/p2p/po_tracking.py:67`).

## 5. Approval

Each PO has its own approval request in the central approval engine. The transaction type is `p2p.purchase_order` (entity `p2p_purchase_order`), module Procurement, tab Purchase Orders. The code default is one stage, "Director (final approval)" (approver rule key `partner`; since the 2026-12 rename of the approval levels the label "Director" is what was called Partner, and the user flag `is_partner` and the rule key keep their old names). The type is registered with `allow_self_approval=False`, `distinct_approvers=True`, a mandatory approver comment, and a return reason (section 5.3) (`backend/app/modules/p2p/approvals.py:456`, `backend/app/modules/p2p/approvals.py:461`, `backend/app/modules/p2p/approvals.py:464`, `backend/app/modules/p2p/approvals.py:466`, `backend/app/modules/p2p/approvals.py:468`).

When the stored workflow does not exist yet, it is seeded from the old Procurement settings list `po_approvers` (all must approve) followed by the Director stage (`backend/app/modules/p2p/approvals.py:497`, `backend/app/modules/p2p/approvals.py:499`). The approval type is listed in [approval types](../../03-reference/approval-types.md).

### 5.1 Checks before submit

The rows from "The PO has lines" to "The vendor is still active" run in `_check_po_ready_for_approval`. `_send_po_for_approval` calls it for the purchaser's upload, the draft submit and the terms Save, and Accounts' upload calls it too, so an incomplete PO is refused when Accounts upload it, not later when the purchaser sends it (`backend/app/modules/p2p/routes/rfq.py:1300`, `backend/app/modules/p2p/routes/rfq.py:1852`, `backend/app/modules/p2p/routes/rfq.py:1880`, `backend/app/modules/p2p/routes/rfq.py:1883`). The approval engine rows run inside `p2p_approvals.submit_po`, which `_send_po_for_approval` calls (`backend/app/modules/p2p/approvals.py:714`). The last row runs only in the draft submit route.

| Check | Status and text | Source |
|---|---|---|
| The PO has lines | 400 "has no line items" | `backend/app/modules/p2p/routes/rfq.py:1856`, `backend/app/modules/p2p/routes/rfq.py:1857` |
| Every line has a unit price above 0 | 400 "Enter a unit price for every line before sending the PO for approval" | `backend/app/modules/p2p/routes/rfq.py:1858`, `backend/app/modules/p2p/routes/rfq.py:1862` |
| A ship-to store is set | 400 "Pick where the goods ... are delivered" | `backend/app/modules/p2p/routes/rfq.py:1865`, `backend/app/modules/p2p/routes/rfq.py:1867` |
| Tally PO number and PDF are present | 400 "Upload the Tally PO ..." | `backend/app/modules/p2p/routes/rfq.py:1871`, `backend/app/modules/p2p/routes/rfq.py:1872` |
| The vendor is still active in the vendor master | 409 | `backend/app/modules/p2p/routes/rfq.py:1876`, `backend/app/modules/p2p/routes/rfq.py:1877`, `backend/app/modules/p2p/routes/rfq.py:723` |
| Four-eyes: whoever uploaded the Tally PO, created the PO, or is its purchaser cannot be an approver of it (they are excluded from every stage). A stage left with nobody is refused as in the next row | `backend/app/modules/p2p/approvals.py:735`, `backend/app/modules/p2p/approvals.py:736`, `backend/app/modules/p2p/approvals.py:742` |
| Every stage that applies has an approver | 422 "Can't submit for approval"; a document is never approved without an approver | `backend/app/modules/organization/services/approval_engine.py:860`, `backend/app/modules/organization/services/approval_engine.py:864` |
| The PO has no pending approval already | 409 | `backend/app/modules/organization/services/approval_engine.py:840` |
| The PO is a draft of a requisition still being bought | 409 "can't be sent for approval" | `backend/app/modules/p2p/routes/rfq.py:1752`, `backend/app/modules/p2p/routes/rfq.py:1757` |

If the approval workflow is switched off, the engine plans no stage and approves the request at once (`backend/app/modules/organization/services/approval_engine.py:856`, `backend/app/modules/organization/services/approval_engine.py:857`, `backend/app/modules/organization/services/approval_engine.py:885`). Whether the workflow is on is a setting of the live system. See Open questions.

### 5.2 What the approver sees

The approval title carries risk flags: quantity raised above the requisition, vendor not L1 on a line, single quotation, and (Accounts PO) rate differs from the award (`backend/app/modules/p2p/approvals.py:725`, `backend/app/modules/p2p/approvals.py:726`, `backend/app/modules/p2p/approvals.py:727`, `backend/app/modules/p2p/approvals.py:729`, `backend/app/modules/p2p/approvals.py:731`). The same flags are fields an approval stage condition can use (`backend/app/modules/p2p/approvals.py:147`, `backend/app/modules/p2p/approvals.py:148`, `backend/app/modules/p2p/approvals.py:149`, `backend/app/modules/p2p/approvals.py:151`). The single-quotation flag is also true when the PO has no RFQ, or its RFQ is flagged single or carries a reason (`backend/app/modules/p2p/approvals.py:628`, `backend/app/modules/p2p/approvals.py:631`). A risk check that fails counts as a risk, not as "no risk" (`backend/app/modules/p2p/approvals.py:670`). The single-quotation rule counts the eligible vendors per line against the Procurement setting `rfq_min_vendors` (default 1 when empty) (`backend/app/modules/p2p/approvals.py:632`, `backend/app/modules/p2p/approvals.py:638`).

### 5.3 Decisions

| Outcome | Effect on the PO | Source |
|---|---|---|
| Approved | The item rates are updated from the PO; the requisition records the final approval and the approver's comment; event `po_approved`; the PO's purchaser gets a bell "PO ... approved - send it to the vendor" (and "and move it to GRN" for an Accounts PO), notification type `p2p_po_send_to_vendor` | `backend/app/modules/p2p/approvals.py:301`, `backend/app/modules/p2p/approvals.py:302`, `backend/app/modules/p2p/approvals.py:303`, `backend/app/modules/p2p/approvals.py:310`, `backend/app/modules/p2p/approvals.py:313`, `backend/app/modules/p2p/approvals.py:320` |
| Rejected | PO `cancelled`; a Before PO receipt behind it returns to waiting for a PO | `backend/app/modules/p2p/approvals.py:290`, `backend/app/modules/p2p/approvals.py:293` |
| Returned or withdrawn | PO back to `draft`; the saved terms freeze (`terms_submitted_*`) is cleared. For a PO Accounts uploaded: a return with the reason "PO mistake - Accounts upload a corrected Tally PO" sets `waiting_on` = `accounts_reupload`; the reason "PR mistake - the purchaser fixes and resubmits, same Tally PO", no reason, or a withdrawal sets `buyer_terms` | `backend/app/modules/p2p/approvals.py:329`, `backend/app/modules/p2p/approvals.py:345`, `backend/app/modules/p2p/approvals.py:352`, `backend/app/modules/p2p/approvals.py:353`, `backend/app/modules/p2p/approvals.py:71` |

A decision changes only that PO: the handler sets the status of that PO and then rolls the requisition up. It never rejects or returns the requisition (`backend/app/modules/p2p/approvals.py:289`, `backend/app/modules/p2p/approvals.py:333`). After every decision the requisition status is rolled up and the RFQ hand-off state is recomputed (`backend/app/modules/p2p/approvals.py:335`, `backend/app/modules/p2p/approvals.py:369`). For a rejection or a return, the RFQ's purchaser, the requester and (for a rejection, or a PO that is not an Accounts PO) whoever uploaded the PO get a bell with the reason; for a PO mistake the Accounts users (those with the tick "Accounts: make the PO") and the uploader get the assignment `p2p_po_desk_reupload` "upload a corrected Tally PO" instead (`backend/app/modules/p2p/approvals.py:380`, `backend/app/modules/p2p/approvals.py:394`, `backend/app/modules/p2p/approvals.py:420`). Accounts are no longer told when an Accounts PO is approved: the purchaser is, and Move to GRN is the purchaser's step (`backend/app/modules/p2p/approvals.py:369`).

The route `POST /api/v1/p2p/requests/{pr_id}/approve-po` also decides a PO. It needs `view` on Purchase Orders, the requisition in status `po_raised`, and a `po_id` when more than one PO waits (`backend/app/modules/p2p/routes/p2p_requests.py:1639`, `backend/app/modules/p2p/routes/p2p_requests.py:1650`, `backend/app/modules/p2p/routes/p2p_requests.py:1654`, `backend/app/modules/p2p/routes/p2p_requests.py:1662`, `backend/app/modules/p2p/routes/p2p_requests.py:1662`).

## 6. Accounts work on a PO (PO desk)

The URL prefix `/p2p/po-desk` is internal. The work sits inside Purchase Orders (`backend/app/modules/p2p/routes/po_desk.py:1`, `backend/app/modules/p2p/routes/po_desk.py:44`). For Accounts the tick on Purchase Orders decides: `view` reads, `create` checks papers and uploads, `edit` closes a PO (`backend/app/modules/p2p/routes/po_desk.py:47`, `backend/app/modules/p2p/routes/po_desk.py:55`, `backend/app/modules/p2p/routes/po_desk.py:122`, `backend/app/modules/p2p/routes/po_desk.py:183`). Move to GRN is no longer an Accounts step: it is the PO's purchaser's (section 6.2). Who is told about Accounts work (a corrected Tally PO to upload, a vendor invoice on a GRN, a request to take a vendor back) is decided by the explicit tick "Accounts: make the PO" in Organization > Role & Permissions > Procurement > Purchase Orders; it replaced the old list in Procurement > Settings, and an admin is not an Accounts user by being admin (`backend/app/modules/p2p/rfq_handoff.py:91`, `backend/app/modules/p2p/rfq_handoff.py:94`, `backend/app/modules/p2p/rfq_handoff.py:99`, `backend/app/core/features/p2p.py:107`). Since 2026-12-07 the seeded Accounts roles carry this tick: migration `d7a3e5b9c1f4` adds `p2p:purchase_orders.accounts_desk` view and edit to the roles named "Accounts - Purchase Orders" and "PO Desk (Accounts)" and widens their Procurement data scope to Entire organization, so Accounts see every PO. It only adds; a tick or a wider scope set by an admin is kept, and a fresh install gets the same role (`backend/alembic/versions/d7a3e5b9c1f4_accounts_role_accounts_desk_tick.py:1`, `backend/app/modules/p2p/default_access.py:252`, `backend/app/modules/p2p/default_access.py:262`). Before this, with nobody ticked, Send to Accounts failed with 409.

### 6.1 Papers checked

A vendor that has no approved PO yet is a new vendor on the hand-off. The server constant `NEW_VENDOR_PAPERS_REQUIRED` is `False` ("optional for now"), so nothing waits for the papers: Upload PO is not blocked, the Sent to Accounts page hides the papers banner, and the response carries `papers_required` false (`backend/app/modules/p2p/rfq_handoff.py:87`, `backend/app/modules/p2p/po_desk.py:170`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:122`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:293`). The action still exists for an Accounts user with `create` on Purchase Orders: the route refuses a vendor that is not new, was taken back, or was already checked, and no separation-of-duties rule applies any more (`backend/app/modules/p2p/routes/po_desk.py:122`, `backend/app/modules/p2p/po_desk.py:217`, `backend/app/modules/p2p/po_desk.py:223`, `backend/app/modules/p2p/po_desk.py:225`, `backend/app/modules/p2p/po_desk.py:228`). When the constant is switched to `True`, the upload route answers 409 until the papers are checked (`backend/app/modules/p2p/po_desk.py:210`).

### 6.2 Move to GRN

A PO Accounts uploaded reaches the store only after Move to GRN. Since 2026-12-03 the step belongs to the PO's purchaser: the RFQ's purchaser, else whoever sent the vendor to Accounts, else whoever started the RFQ; the Purchase head (a user who works all purchasers' lines) and an admin may stand in. Accounts do not move a PO unless they also hold one of these roles (`backend/app/modules/p2p/po_desk.py:339`, `backend/app/modules/p2p/po_desk.py:347`, `backend/app/modules/p2p/po_terms.py:162`, `backend/app/modules/p2p/po_terms.py:192`, `backend/app/modules/p2p/routes/po_desk.py:171`). A user without the right gets 403 "Move to GRN is done by <name> (the purchaser of PO ...), or by the Purchase head when the purchaser is away. Ask them to move it." The action is refused (409) when:

| Condition | Source |
|---|---|
| The PO is cancelled | `backend/app/modules/p2p/po_desk.py:354` |
| The PO was not uploaded by Accounts (the store receives it as soon as it is approved) | `backend/app/modules/p2p/po_desk.py:356` |
| The PO is already with the store | `backend/app/modules/p2p/po_desk.py:359` |
| The PO is a draft or not yet approved | `backend/app/modules/p2p/po_desk.py:362` |
| A request to take the vendor back is pending | `backend/app/modules/p2p/po_desk.py:364`, `backend/app/modules/p2p/po_desk.py:239` |

On success the PO records `released_to_store_at` and `released_to_store_by_id`, the requisition and RFQ history record `po_released_to_store`, and the purchaser and requester receive the notification type `p2p_po_released_to_store` (`backend/app/modules/p2p/po_desk.py:366`, `backend/app/modules/p2p/po_desk.py:369`, `backend/app/modules/p2p/po_desk.py:372`, `backend/app/modules/p2p/po_desk.py:378`). Until then the goods receipt refuses the PO with a message that names the PO's purchaser and says to click "Move to GRN" on the PO (Procurement > Purchase Requisitions > the requisition, or the dashboard) (`backend/app/modules/p2p/routes/goods_receipts.py:66`, `backend/app/modules/p2p/routes/goods_receipts.py:73`, `backend/app/modules/p2p/routes/goods_receipts.py:76`). The pending-PO picker of the GRN lists an Accounts PO only after release (`backend/app/modules/p2p/routes/goods_receipts.py:467`).

The button sits in the Store row of the PO on the requisition page (shown to the purchaser, the Purchase head and an admin; enabled once the PO's approval is `approved`), on the Sent to Accounts page and in the Accounts tab of the PO detail (`frontend/src/app/dashboard/p2p/[id]/page.tsx:1285`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1291`, `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:171`, `frontend/src/components/p2p/poAccounts.ts:31`, `frontend/src/components/p2p/poAccounts.ts:42`). The popup is "Move to GRN?" (`frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:193`).

### 6.3 Close PO (short-close)

Close PO writes off the quantity never received and sets the PO to `fulfilled`. The requisition line is not reopened (`backend/app/modules/p2p/po_desk.py:394`, `backend/app/modules/p2p/po_desk.py:437`, `backend/app/modules/p2p/po_desk.py:438`). The route needs `edit` on Purchase Orders (`backend/app/modules/p2p/routes/po_desk.py:183`); the person who chose the vendor is not barred.

| Condition (409 unless stated) | Source |
|---|---|
| The PO is cancelled | `backend/app/modules/p2p/po_desk.py:399` |
| The PO was not uploaded by Accounts. Its purchaser short-closes the requisition line instead | `backend/app/modules/p2p/po_desk.py:401` |
| Already closed | `backend/app/modules/p2p/po_desk.py:405` |
| Not approved yet | `backend/app/modules/p2p/po_desk.py:407` |
| Approved but not yet moved to the store | `backend/app/modules/p2p/po_desk.py:410` |
| A request to take the vendor back is pending | `backend/app/modules/p2p/po_desk.py:412` |
| A goods receipt is still waiting for the quality check | `backend/app/modules/p2p/po_desk.py:414`, `backend/app/modules/p2p/po_desk.py:415` |
| An amendment is waiting for approval | `backend/app/modules/p2p/po_desk.py:419`, `backend/app/modules/p2p/po_desk.py:420` |
| A service entry is still a draft | `backend/app/modules/p2p/po_desk.py:423`, `backend/app/modules/p2p/po_desk.py:424` |
| A balance exists and the reason is shorter than 10 characters (422) | `backend/app/modules/p2p/po_desk.py:430`, `backend/app/modules/p2p/po_desk.py:46` |

The written-off balance of a line is the ordered quantity minus the accepted received quantity, stored in `closed_short_qty` (`backend/app/modules/p2p/po_desk.py:427`, `backend/app/modules/p2p/po_desk.py:428`, `backend/app/modules/p2p/po_desk.py:437`). The audit text shows the value before GST at the PO rate (`backend/app/modules/p2p/po_desk.py:441`, `backend/app/modules/p2p/po_desk.py:442`). A closed PO stays `fulfilled` when a GRN is reversed or goods are returned, and refuses further receipts (`backend/app/modules/p2p/routes/goods_receipts.py:333`, `backend/app/modules/p2p/routes/goods_receipts.py:765`). The purchaser and requester receive the notification type `p2p_po_closed` (`backend/app/modules/p2p/po_desk.py:458`, `backend/app/modules/p2p/po_desk.py:459`).

### 6.4 Queue API

`GET /api/v1/p2p/po-desk/queue` lists live hand-offs with counts for the states `awaiting_po`, `reupload`, `draft`, `buyer_terms`, `in_approval`, `approved`, `released`, `closed` and `reopen_pending`. It needs `view` on Purchase Orders, and returns 422 for an unknown state (`backend/app/modules/p2p/po_desk.py:66`, `backend/app/modules/p2p/po_desk.py:91`, `backend/app/modules/p2p/po_desk.py:98`, `backend/app/modules/p2p/routes/po_desk.py:55`, `backend/app/modules/p2p/routes/po_desk.py:58`). No screen calls it; the All POs view shows the same vendors as `awaiting_po` rows (`frontend/src/lib/api.ts:1957`, `backend/app/modules/p2p/po_tracking.py:385`).

## 7. Tally PO import (legacy route)

The bulk upload of Tally POs was removed. POs already uploaded that way keep the source `tally` (`backend/app/modules/p2p/routes/tally_po_import.py:26`, `backend/app/modules/p2p/routes/tally_po_import.py:37`). Today the route file serves one endpoint: `GET /api/v1/p2p/tally-po-import/{po_id}/document/content`, which downloads the attached Tally PDF. It needs `view` on Purchase Orders and the feature `po_document` view, applies the PO data scope, and returns 404 when the PO is not a `tally` PO or has no document (`backend/app/modules/p2p/routes/tally_po_import.py:37`, `backend/app/modules/p2p/routes/tally_po_import.py:43`, `backend/app/modules/p2p/routes/tally_po_import.py:44`, `backend/app/modules/p2p/routes/tally_po_import.py:32`, `backend/app/modules/p2p/routes/tally_po_import.py:46`).

Such a PO counts as released from import, needs no portal approval to be received, and is excluded from the Accounts hand-off states (`backend/app/modules/p2p/po_split.py:146`, `backend/app/modules/p2p/routes/goods_receipts.py:99`, `backend/app/modules/p2p/rfq_handoff.py:297`). One Tally number belongs to one source and external reference pair (`backend/app/modules/p2p/models/purchase_order.py:136`). No code found creates a PO with source `tally` today.

## 8. Delivery reminders

A scheduled job runs daily at 08:30 (time zone Asia/Kolkata) and chases POs whose expected delivery date has passed (`backend/app/main.py:961`, `backend/app/main.py:963`, `backend/app/main.py:961`). A PO qualifies when its status is `issued`, `acknowledged` or `partially_fulfilled`, its stage is `with_vendor` or `partly_received`, its requisition is not closed, cancelled or rejected, and a balance remains (`backend/app/modules/p2p/po_tracking.py:586`, `backend/app/modules/p2p/po_tracking.py:589`, `backend/app/modules/p2p/po_tracking.py:590`, `backend/app/modules/p2p/po_tracking.py:592`). The buyer is the RFQ's buyer, else the requisition's assigned buyer or the PO creator (`backend/app/tasks/po_overdue_reminders.py:36`).

The role event `po_delivery_overdue` is sent once per PO. The purchaser also gets a bell with Teams and an e-mail, at most once per day per PO, on every day the PO stays overdue (`backend/app/modules/p2p/notify.py:194`, `backend/app/modules/p2p/notify.py:199`, `backend/app/tasks/po_overdue_reminders.py:48`, `backend/app/tasks/po_overdue_reminders.py:58`). The purchaser can move the date at any time while the goods are awaited, with a reason and without an approval (section 15). Job and event are listed in [scheduled jobs](../../03-reference/scheduled-jobs.md) and [notification events](../../03-reference/notification-events.md).

## 9. Who can do what

Permission ids have the form `module:tab:action`, and features `module:tab.feature:action` (`docs/03-reference/permissions.md:6`). The Purchase Orders tab has the actions view, create, edit, delete, approve, reject, export, print, submit and cancel (`backend/app/core/permission_registry.py:37`, `backend/app/core/permission_registry.py:103`). The features of the tab are registered in `backend/app/core/features/p2p.py:81`.

| Action | Permission | Data scope | Source |
|---|---|---|---|
| List POs, open one PO. Each item line also carries `invoiced_qty` (on vendor invoices that are not cancelled) and `to_invoice_qty` (delivered less invoiced, never below 0); the PO side detail shows them as Invoiced and To invoice | `p2p:purchase_orders:view` | PO data scope | `backend/app/modules/p2p/routes/purchase_orders.py:29`, `backend/app/modules/p2p/routes/purchase_orders.py:42`, `backend/app/modules/p2p/routes/purchase_orders.py:104`, `frontend/src/components/p2p/POTrackingDetail.tsx:207` |
| Change delivery fields of a PO | `p2p:purchase_orders:edit` | PO data scope | `backend/app/modules/p2p/routes/purchase_orders.py:117`, `backend/app/modules/p2p/routes/purchase_orders.py:127` |
| Link a PO line to the Item Master | `p2p:purchase_orders:edit` and `p2p:purchase_orders.link_item:edit` | PO data scope | `backend/app/modules/p2p/routes/purchase_orders.py:181`, `backend/app/modules/p2p/routes/purchase_orders.py:192` |
| Upload PO (buyer) | `p2p:purchase_orders:create`, `p2p:purchase_orders:submit`, `p2p:purchase_orders.po_document:create` | The RFQ's owner, or all buyers' lines | `backend/app/modules/p2p/routes/rfq.py:1185`, `backend/app/modules/p2p/routes/rfq.py:1199`, `backend/app/modules/p2p/routes/rfq.py:1200`, `backend/app/modules/p2p/routes/rfq.py:1203` |
| Upload PO (Accounts), Papers checked | `p2p:purchase_orders:create` (upload also `submit` and `po_document` create) | Every hand-off for PO makers; others only requisitions in their scope | `backend/app/modules/p2p/routes/po_desk.py:122`, `backend/app/modules/p2p/routes/po_desk.py:135`, `backend/app/modules/p2p/routes/po_desk.py:141`, `backend/app/modules/p2p/routes/po_desk.py:141` |
| Edit, discard a draft | `p2p:purchase_orders:edit` | RFQ owner, or Accounts PO makers for an Accounts PO | `backend/app/modules/p2p/routes/rfq.py:1470`, `backend/app/modules/p2p/routes/rfq.py:1784`, `backend/app/modules/p2p/routes/rfq.py:147` |
| Upload or replace the Tally PO on a draft | `p2p:purchase_orders:edit` and `p2p:purchase_orders.po_document:create` | Same | `backend/app/modules/p2p/routes/rfq.py:1623`, `backend/app/modules/p2p/routes/rfq.py:1629` |
| Send a draft for approval | `p2p:purchase_orders:submit` | Same | `backend/app/modules/p2p/routes/rfq.py:1739` |
| Close PO | `p2p:purchase_orders:edit` | PO makers skip the data scope for an Accounts PO; others need the PO in scope | `backend/app/modules/p2p/routes/po_desk.py:183`, `backend/app/modules/p2p/po_desk.py:252`, `backend/app/modules/p2p/po_desk.py:263` |
| Move to GRN | No tick on Purchase Orders: the PO's purchaser, the Purchase head (all purchasers' lines) or an admin (checked in the service, section 6.2) | The PO's requisition lock and the PO are read without the data scope | `backend/app/modules/p2p/routes/po_desk.py:171`, `backend/app/modules/p2p/po_desk.py:347`, `backend/app/modules/p2p/po_terms.py:192` |
| Open the terms pages, download the PO with its terms, view it, read the draft mail | `p2p:purchase_orders:view` plus Procurement access; then the PO's purchaser, the Purchase head, a user with `create` or `edit` on Purchase Orders, an admin, or (read only) an approver of the PO | Requisition data scope (Accounts PO makers skip it for these reads) | `backend/app/modules/p2p/routes/po_terms.py:55`, `backend/app/modules/p2p/routes/po_terms.py:67`, `backend/app/modules/p2p/routes/po_terms.py:80`, `backend/app/modules/p2p/po_terms.py:185` |
| Change or remove the terms pages, Save & send for approval | The PO's purchaser, the Purchase head or an admin, and for the send also `edit` on R.F.Q or `submit` on Purchase Orders. Accounts by their own ticks cannot | Requisition data scope | `backend/app/modules/p2p/po_terms.py:192`, `backend/app/modules/p2p/po_terms.py:233`, `backend/app/modules/p2p/routes/po_terms.py:129`, `backend/app/modules/p2p/routes/po_terms.py:142`, `backend/app/modules/p2p/routes/po_terms.py:190` |
| Send to vendor (mail) | Same people as opening the terms pages, and the PO must be approved | Requisition data scope | `backend/app/modules/p2p/routes/po_terms.py:297`, `backend/app/modules/p2p/routes/po_terms.py:300` |
| Change the delivery date of a PO | The PO's purchaser, or `p2p:purchase_requisitions.all_lines:edit`, or an admin; the user also needs `view` on Purchase Requisitions | Requisition data scope | `backend/app/modules/p2p/routes/pr_lines.py:431`, `backend/app/modules/p2p/routes/pr_lines.py:444`, `backend/app/modules/p2p/routes/pr_lines.py:456` |
| Be told about Accounts work | `p2p:purchase_orders.accounts_desk:edit`, an explicit tick | n/a | `backend/app/modules/p2p/rfq_handoff.py:91`, `backend/app/core/features/p2p.py:107` |
| Read the list of vendor papers on a hand-off (`GET /p2p/po-desk/handoffs/{id}`) | `view` on Purchase Orders. The file names are returned only to holders of feature `p2p:purchase_orders.documents:view` (explicit tick only); others get an empty list | Entry readable only when its requisition is in the user's scope. Users with `create` on Purchase Orders read every entry | `backend/app/core/features/p2p.py:100`, `backend/app/modules/p2p/routes/po_desk.py:70`, `backend/app/modules/p2p/routes/po_desk.py:83`, `backend/app/modules/p2p/routes/po_desk.py:85`, `backend/app/modules/p2p/routes/po_desk.py:87`, `backend/app/modules/p2p/routes/po_desk.py:87` |
| Open a shared vendor file (`GET /p2p/po-desk/handoffs/{id}/documents/{shared_id}/content`) | Desk readers: `create` on Purchase Orders plus feature `documents` view. Section holders: `view` on the tab plus feature `documents` view. Anyone else: `view` on R.F.Q plus feature `p2p:vendors.documents:view` | Section holders need the requisition in scope. Anyone else must be able to read the RFQ itself | `backend/app/modules/p2p/routes/po_desk.py:94`, `backend/app/modules/p2p/routes/po_desk.py:95`, `backend/app/modules/p2p/routes/po_desk.py:96`, `backend/app/modules/p2p/routes/po_desk.py:97`, `backend/app/modules/p2p/routes/po_desk.py:98`, `backend/app/modules/p2p/routes/po_desk.py:103`, `backend/app/modules/p2p/routes/po_desk.py:105`, `backend/app/modules/p2p/routes/po_desk.py:107`, `backend/app/modules/p2p/routes/po_desk.py:108` |
| Download the Word PO | `view` on Purchase Orders; changing it needs `edit` | PO data scope | `backend/app/modules/p2p/reports/purchase_order.py:374`, `backend/app/modules/p2p/reports/purchase_order.py:376`, `backend/app/modules/p2p/reports/purchase_order.py:380` |
| Decide a PO | The engine's approvers; `view` on Purchase Orders for the `approve-po` route | Approvers see what they approve | `backend/app/modules/p2p/routes/p2p_requests.py:1650`, `backend/app/modules/p2p/access.py:95` |

The Purchase Orders data scope has these rules: own is the user who drafted the PO; assigned is the purchaser of the RFQ it was ordered on (a PO with no RFQ uses the requisition's header purchaser); PO makers may also read every PO Accounts uploaded, but only on read requests (`backend/app/modules/p2p/access.py:74`, `backend/app/modules/p2p/access.py:76`, `backend/app/modules/p2p/access.py:77`, `backend/app/modules/p2p/access.py:78`, `backend/app/modules/p2p/access.py:69`). A role with no scope set for a module gets the default scope `assigned` (own and assigned) (`backend/app/core/config.py:63`, `backend/app/core/data_scope.py:91`).

Prices are blanked in PO responses for a user who holds `view` on Purchase Orders but not the feature `p2p:purchase_orders.prices:view` and not `edit`. A user who reaches PO data without `view` on the tab is not governed by the switch and keeps seeing prices (`backend/app/modules/p2p/pricing.py:46`, `backend/app/modules/p2p/pricing.py:48`, `backend/app/modules/p2p/pricing.py:51`, `backend/app/modules/p2p/pricing.py:100`). The list and open routes pass their output through this mask (`backend/app/modules/p2p/routes/purchase_orders.py:67`, `backend/app/modules/p2p/routes/purchase_orders.py:114`).

Which buttons need which tick on the draft page: the draft is editable only when the PO is a draft and the user has `edit` on Purchase Orders; Download PO needs the feature `po_document` view; Discard needs the draft to be editable and the user to be the RFQ's purchaser or hold the all-lines grant (`frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:167`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:172`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:175`).

## 10. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| PO number | `PO-<year>-<4 digits>`, one series per calendar year, taken as the highest number plus one under a lock | `backend/app/modules/p2p/service.py:48`, `backend/app/modules/p2p/service.py:52`, `backend/app/modules/p2p/service.py:58` |
| Tally PO number | Free text of at most 100 characters, stored as `external_ref` | `backend/app/modules/p2p/routes/rfq.py:1544`, `backend/app/modules/p2p/routes/rfq.py:1596` |

The upload route never passes a PO number, so every PO built by upload takes the generated number (`backend/app/modules/p2p/routes/rfq.py:1272`, `backend/app/modules/p2p/routes/rfq.py:1054`).

**Which number people see (owner decision, 2026-12-07).** Once Accounts have uploaded the Tally PO, the Tally PO number is the number people use. Every screen, vendor mail, approval title and reference, approval and overdue email, bell and Teams notice, audit line, error message, attachment and download name, GRN, Finance, Store, Projects, Maintenance and dashboard view, and the phone and Windows app show the Tally number first, with the portal number (`PO-<year>-<4 digits>`) small beside it. Before the upload the portal number is the only one shown (`backend/app/modules/p2p/po_ref.py:1`).

| Rule | Source |
|---|---|
| One helper names a PO in server text: `tally_no` (the Tally number or nothing), `po_display` (one number where only one fits: Tally first), `po_label` ("1234 (PO-2026-0015)"), `po_phrase` ("Tally PO 1234 (PO-2026-0015)" in sentences) and `file_safe` (attachment and file names) | `backend/app/modules/p2p/po_ref.py:21`, `backend/app/modules/p2p/po_ref.py:29`, `backend/app/modules/p2p/po_ref.py:36`, `backend/app/modules/p2p/po_ref.py:46`, `backend/app/modules/p2p/po_ref.py:62` |
| API contract: every response key that carries a purchase order's portal number (a key containing `po_number`) has a sibling with `po_number` replaced by `tally_po_number` (for example `latest_po_number` and `latest_tally_po_number`), null when there is no Tally PO | `backend/app/modules/p2p/po_ref.py:8` |
| The web screens render the pair with `PoNo`, `poLabel` and `poDisplay`; the app uses `lib/ui/po_no.dart` | `frontend/src/components/p2p/PoNo.tsx:13`, `frontend/src/components/p2p/PoNo.tsx:20`, `mobile/lib/ui/po_no.dart` |
| PO searches also match the Tally number | `backend/app/modules/p2p/po_tracking.py:467` |
| A customer's PO number on the sales side (sales orders, service contracts, machines, quality calls) is a different document and is not changed | `backend/app/modules/p2p/po_ref.py:13` |

Tests: `backend/app/tests/test_p2p_tally_number_everywhere.py`, `backend/app/tests/test_tally_po_number_downstream.py`.

### 10.1 The Word PO

The portal builds the PO as a managed Word document of record (entity `p2p_purchase_order`, "Save & Edit in Word", versioned) laid out like the Tally purchase order: boxed header, Description of Goods grid, GST lines, amount in words, numbered declaration and authorised signatory block (`backend/app/modules/p2p/reports/purchase_order.py:1`, `backend/app/modules/p2p/reports/purchase_order.py:396`). Rules:

- CGST and SGST print for a buyer and vendor in the same GST state; IGST for different states; one plain GST line when either state is unknown (`backend/app/modules/p2p/reports/purchase_order.py:127`, `backend/app/modules/p2p/reports/purchase_order.py:128`).
- The declaration is the PO terms box, one numbered point per line. An empty box prints no Declaration heading and no points: the company terms setting was removed and the fallback list with it (`backend/app/modules/p2p/reports/purchase_order.py:42`, `backend/app/modules/p2p/reports/purchase_order.py:342`, `backend/app/modules/p2p/reports/purchase_order.py:344`).
- The terms box is made when the PO is drafted: the RFQ's own copy of terms, when an older RFQ carries one, and the late-delivery clause agreed on the RFQ. There is no company standard-terms setting any more; the commercial terms go out on the two terms pages behind the Tally PO (section 14). The vendor's own terms are not printed on the PO (`backend/app/modules/p2p/routes/rfq.py:1906`, `backend/app/modules/p2p/routes/rfq.py:1913`, `backend/app/modules/p2p/routes/rfq.py:1916`, `backend/app/modules/p2p/reports/purchase_order.py:36`).
- The destination prints the plant, store and store address (`backend/app/modules/p2p/reports/purchase_order.py:104`, `backend/app/modules/p2p/reports/purchase_order.py:111`).
- Opening the document needs `view` on Purchase Orders. Changing it needs `edit`, and once the PO has left draft it can change only after an approved amendment (`amendment_no` above 0), otherwise 409 "it is the version the approvers signed off" (`backend/app/modules/p2p/reports/purchase_order.py:374`, `backend/app/modules/p2p/reports/purchase_order.py:376`, `backend/app/modules/p2p/reports/purchase_order.py:383`, `backend/app/modules/p2p/reports/purchase_order.py:384`).
- The draft page saves the draft, then creates the document if none exists or it is out of date, and downloads it as `PO-<number>.docx` (`frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:214`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:216`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:218`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:223`).

The Tally PDF is a separate file: the signed Tally print stored on the PO as its document (`backend/app/modules/p2p/models/purchase_order.py:78`, `backend/app/modules/p2p/models/purchase_order.py:81`). The Word PO and the Tally PDF are two documents. The Tally number and PDF are required before the PO can be sent for approval, while the Word PO is not (`backend/app/modules/p2p/routes/rfq.py:1871`).

### 10.2 Mail and notifications

| Event | Who is told | Source |
|---|---|---|
| PO sent for approval | Approvers of the current stage by the engine (bell and Teams), and a PO approval e-mail with the PO and line items, queued after commit (for an Accounts PO: after the purchaser's Save in Add terms pages). The e-mail is best effort; its success or failure is written to the requisition history | `backend/app/modules/p2p/approvals.py:742`, `backend/app/modules/p2p/approvals.py:750`, `backend/app/modules/p2p/routes/rfq.py:1154`, `backend/app/modules/p2p/routes/rfq.py:1340`, `backend/app/utils/email.py:426` |
| PO sent for approval | Role event `po_submitted` for the people who follow POs, skipping the approvers already told | `backend/app/modules/p2p/notify.py:144`, `backend/app/modules/p2p/notify.py:154` |
| PO decided | Role event `po_decided`, skipping the submitter and the requester | `backend/app/modules/p2p/notify.py:157`, `backend/app/modules/p2p/notify.py:168` |
| PO raised | The notification rule "Purchase Order Raised" fires | `backend/app/modules/p2p/routes/rfq.py:1899` |
| Accounts PO uploaded | The PO's purchaser (bell, e-mail and Teams by default), type `p2p_po_desk_uploaded`: "PO ... uploaded - add the terms pages and send it for approval". Other people who sent the vendor are told who will do it. With no purchaser on record the Purchase heads get `p2p_po_terms_waiting_head`. A corrected Tally PO notifies the same people again | `backend/app/modules/p2p/po_desk.py:289`, `backend/app/modules/p2p/po_desk.py:322` |
| PO approved | The PO's purchaser, type `p2p_po_send_to_vendor`: open the PO and click Send to vendor (and Move to GRN for an Accounts PO) | `backend/app/modules/p2p/approvals.py:310`, `backend/app/modules/p2p/approvals.py:320` |
| PO returned as a PO mistake | The Accounts users and the uploader, type `p2p_po_desk_reupload`: upload a corrected Tally PO | `backend/app/modules/p2p/approvals.py:404`, `backend/app/modules/p2p/approvals.py:410` |
| Vendor invoice on a GRN | The Accounts users, type `p2p_grn_invoice_for_accounts`, when an invoice is uploaded on the GRN and when a GRN with an invoice completes | `backend/app/modules/p2p/routes/goods_receipts.py:388`, `backend/app/modules/p2p/routes/goods_receipts.py:411` |

The PO is mailed to the vendor from the purchaser's own mailbox with Send to vendor (section 14.6). The decision notice says the PO "can go to the vendor" (`backend/app/modules/p2p/notify.py:158`).

## 11. Goods receipt link

Goods receipt, Before PO receipts and returns to vendor are documented in [Store - Receipts](../store/receipts.md). This section lists only the effects on the PO.

| Effect | Rule | Source |
|---|---|---|
| Receivable PO | A GRN is accepted only for a PO with status `issued`, `acknowledged` or `partially_fulfilled`, otherwise 409 | `backend/app/modules/p2p/routes/goods_receipts.py:56`, `backend/app/modules/p2p/routes/goods_receipts.py:786`, `backend/app/modules/p2p/routes/goods_receipts.py:787` |
| Approval gate | The PO's own approval must be complete; a PO Accounts uploaded also needs Move to GRN. A `tally` PO needs neither. A closed requisition refuses receipt | `backend/app/modules/p2p/routes/goods_receipts.py:81`, `backend/app/modules/p2p/routes/goods_receipts.py:93`, `backend/app/modules/p2p/routes/goods_receipts.py:99`, `backend/app/modules/p2p/routes/goods_receipts.py:788` |
| Closed PO | Refused with 409 | `backend/app/modules/p2p/routes/goods_receipts.py:765` |
| Outstanding quantity | A line may not receive more than the PO line quantity minus what was received before and what is in the same GRN, otherwise 409 "exceeds what's still outstanding on the PO" | `backend/app/modules/p2p/routes/goods_receipts.py:859`, `backend/app/modules/p2p/routes/goods_receipts.py:861`, `backend/app/modules/p2p/routes/goods_receipts.py:861` |
| Service lines | Never received on a GRN (422); accepted service entries count as received | `backend/app/modules/p2p/routes/goods_receipts.py:840`, `backend/app/modules/p2p/routes/goods_receipts.py:844` |
| PO status | After each completed GRN, the PO becomes `partially_fulfilled` or `fulfilled` from accepted quantity (accepted minus returned) against the ordered total; with nothing accepted it stays `issued` | `backend/app/modules/p2p/routes/goods_receipts.py:308`, `backend/app/modules/p2p/routes/goods_receipts.py:326`, `backend/app/modules/p2p/routes/goods_receipts.py:336`, `backend/app/modules/p2p/routes/goods_receipts.py:338` |
| Requisition | Ordered and received quantity, receipt status and the requisition status are rolled up from all its POs | `backend/app/modules/p2p/routes/goods_receipts.py:352`, `backend/app/modules/p2p/routes/goods_receipts.py:370`, `backend/app/modules/p2p/routes/goods_receipts.py:379` |
| Valuation rate | The stock is valued at the PO line rate plus the planned delivery costs per unit | `backend/app/modules/p2p/routes/goods_receipts.py:158`, `backend/app/modules/p2p/routes/goods_receipts.py:163` |
| Invoiced quantity checks | Reversing a GRN is refused (409) when the vendor invoices on the PO already cover more than would remain received. The PO line floor in an amendment uses the invoiced quantity too | `backend/app/modules/p2p/routes/goods_receipts.py:1263`, `backend/app/modules/p2p/routes/goods_receipts.py:1269`, `backend/app/modules/p2p/po_amendments.py:80` |
| Vendor invoice notice | An invoice file attached to a GRN (and a completed GRN that carries one) tells the Accounts users, so they can book the bill | `backend/app/modules/p2p/routes/goods_receipts.py:388`, `backend/app/modules/p2p/routes/goods_receipts.py:702`, `backend/app/modules/p2p/routes/goods_receipts.py:1156` |

## 12. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| RFQ and awards | A PO line names the quotation line it came from; the awarded quantity not yet on a live PO is what remains | `backend/app/modules/p2p/routes/rfq.py:1122`, `backend/app/modules/p2p/routes/rfq.py:204` |
| Item Master | A PO line carries the Item Master id copied from the requisition line. Its item category is derived from the Item Master item type when the draft is built, and decides stock, service or asset | `backend/app/modules/p2p/routes/rfq.py:1111`, `backend/app/modules/p2p/routes/rfq.py:1120`, `backend/app/modules/p2p/item_link.py:54`, `backend/app/modules/p2p/item_link.py:60`, `backend/app/modules/p2p/models/purchase_order.py:25` |
| Item rates | On final approval the PO updates the saved vendor rates. A new draft is checked against the source list and its lines are first priced from the saved item rate; the uploaded Tally prices then replace them with price source `manual` | `backend/app/modules/p2p/approvals.py:302`, `backend/app/modules/p2p/routes/rfq.py:1100`, `backend/app/modules/p2p/routes/rfq.py:1103`, `backend/app/modules/p2p/routes/rfq.py:1293` |
| Projects | A PO line copies the project (and unit) of its requisition line, and a GRN line copies it from the PO line | `backend/app/modules/p2p/order_project_links.py:151`, `backend/app/modules/p2p/order_project_links.py:161` |
| Finance | A PO may carry an internal order and a cost centre; the open value of POs in the statuses `issued`, `acknowledged`, `partially_fulfilled`, `fulfilled` is the internal order's commitment; vendor invoice lines reference PO lines | `backend/app/modules/p2p/models/purchase_order.py:70`, `backend/app/modules/p2p/models/purchase_order.py:75`, `backend/app/modules/accounts/services/controlling.py:54`, `backend/app/modules/accounts/services/controlling.py:391`, `backend/app/modules/p2p/routes/po_reports.py:49` |
| Store | Approved POs feed the GRN picker; a Before PO receipt is linked to the PO built from the same requisition | `backend/app/modules/p2p/routes/goods_receipts.py:455`, `backend/app/modules/p2p/routes/rfq.py:1320` |
| Quality | A vendor blocked on the approved vendor list gets no PO for those items | `backend/app/modules/p2p/routes/rfq.py:1093`, `backend/app/modules/p2p/routes/rfq.py:1095` |

## 13. Not built or switched off

- No screen creates a PO by typing it. The purchaser's Upload PO route is closed for RFQs that have a stage, which is every new RFQ (`backend/app/modules/p2p/routes/rfq.py:1207`, `backend/app/modules/p2p/routes/rfq.py:57`).
- The bulk Tally PO upload was removed; only the PDF download route remains (`backend/app/modules/p2p/routes/tally_po_import.py:37`).
- No screen sets a cost centre on a PO. The column, the API fields on the upload, the draft edit and the amendment body, and the finance cost-centre links remain (`backend/app/modules/p2p/models/purchase_order.py:75`, `backend/app/modules/p2p/routes/rfq.py:1281`, `backend/app/modules/p2p/routes/rfq.py:1488`).
- `GET /api/v1/p2p/po-desk/queue` is not used by any screen (section 6.4).
- The PO status `acknowledged` has no code that sets it (section 4.1).
- `PATCH /api/v1/p2p/purchase-orders/{po_id}` has no screen (section 3.7).
- The status labels in the draft page map (`pending_approval`, `approved`, `rejected`, `closed`) do not match PO status values; only `draft` and `cancelled` match, and other values fall back to a title-cased status text (`frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:43`, `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:44`).
- Two comments are out of date. The router comment names a "legacy PR create-po route" that does not exist, and the `build_po_draft` description says the Before PO receipt route shares it, but its only caller is the upload (`backend/app/modules/p2p/routes/purchase_orders.py:20`, `backend/app/modules/p2p/routes/rfq.py:982`, `backend/app/modules/p2p/routes/rfq.py:983`, `backend/app/modules/p2p/routes/rfq.py:1272`).

## 14. PO terms pages, Director signature and Send to vendor

### 14.1 What the terms pages are

Behind the Tally PO the portal adds two pages: page 2 "Commercial Terms and Conditions" (fields such as Taxes, P&F Charges, Freight, Transit Insurance, Payment terms, Delivery period/terms, Mode of Desp, Guarantee/Warranty, Quality, Inspection, Rejection, Jurisdiction, Weighment Terms, LD Charges, Risk Purchase, Documents, Test certificates, Force majeure, Cancellation / termination, Acceptance of order) and page 3 "General Terms" (`backend/app/modules/p2p/po_terms.py:44`, `backend/app/modules/p2p/po_terms.py:79`, `frontend/src/components/p2p/PoTermsDialog.tsx:149`, `frontend/src/components/p2p/PoTermsDialog.tsx:162`). Every PO starts from the standard text kept in the code, not from a setting; Payment terms and Delivery are filled from the awarded quote and the hand-off's delivery days (`backend/app/modules/p2p/po_terms.py:154`, `backend/app/modules/p2p/po_terms.py:290`, `backend/app/modules/p2p/po_terms.py:305`, `backend/app/modules/p2p/settings.py:9`). The pages are built as a Word file in the company's PO format and turned into PDF through SharePoint (`backend/app/modules/p2p/po_terms.py:356`, `backend/app/modules/p2p/po_terms.py:512`).

### 14.2 The purchaser's step

1. Accounts upload the Tally PO. The PO stays a draft with `waiting_on` = `buyer_terms`, shown as "Waiting for purchaser's terms" (`backend/app/modules/p2p/routes/rfq.py:1301`, `backend/app/modules/p2p/po_tracking.py:53`).
2. The PO's purchaser opens the PO (All POs, the requisition's PO block or the Sent to Accounts page), clicks "Add terms pages" and checks every value in the popup "Add terms pages". "Save & download PDF" keeps the values and downloads the PDF; "Save & send for approval" asks "Save the terms and send the PO for approval?" and confirms with "Save & send" (`frontend/src/components/p2p/PoVendorActions.tsx:79`, `frontend/src/components/p2p/PoVendorActions.tsx:80`, `frontend/src/components/p2p/PoTermsDialog.tsx:119`, `frontend/src/components/p2p/PoTermsDialog.tsx:131`, `frontend/src/components/p2p/PoTermsDialog.tsx:136`, `frontend/src/components/p2p/PoTermsDialog.tsx:140`). The people who are not the purchaser see the same popup titled "PO terms pages", read only.
3. The server stores the values as shown, fingerprints the Tally PDF with SHA-256, clears `waiting_on`, and sends the PO into the normal approval (section 5). It answers 409 unless the PO waits for its terms, and 403 without `edit` on R.F.Q or `submit` on Purchase Orders (`backend/app/modules/p2p/routes/po_terms.py:190`, `backend/app/modules/p2p/routes/po_terms.py:201`, `backend/app/modules/p2p/routes/po_terms.py:204`, `backend/app/modules/p2p/routes/po_terms.py:241`, `backend/app/modules/p2p/po_terms.py:258`, `backend/app/modules/p2p/po_terms.py:239`). The requisition history records `po_terms_submitted`.
4. From then on (in approval, approved, with the vendor) the terms are locked: "Terms of PO ... are locked - it is ... What the approvers approve is what goes to the vendor." A return or withdrawal unlocks them again; a PO returned as a PO mistake waits for Accounts first (`backend/app/modules/p2p/po_terms.py:208`, `backend/app/modules/p2p/po_terms.py:219`).
5. "Remove terms pages" (a confirm popup "Remove the terms pages of <PO>?") deletes the saved values while they can still change; the PO then shows the standard text again (`backend/app/modules/p2p/routes/po_terms.py:168`, `frontend/src/components/p2p/PoVendorActions.tsx:85`, `frontend/src/components/p2p/PoVendorActions.tsx:105`).
6. Before the PO is sent for approval, `GET .../{po_id}/approval-preview` lists the approvers stage by stage, or the reason a stage is skipped (`backend/app/modules/p2p/routes/po_terms.py:267`, `backend/app/modules/p2p/approvals.py:754`).

A PO that the purchaser drafted (older RFQs) has editable terms while it is a draft and is sent with "Send for approval" on the draft page (`backend/app/modules/p2p/po_terms.py:208`, `backend/app/modules/p2p/routes/po_terms.py:204`).

### 14.3 Download and view with the terms

"View PO + terms" and "Download PO + terms" give the Tally PO followed by the two terms pages as one PDF named "<PO number> with terms.pdf". The Tally PO document route also returns a PDF with its terms by default; `with_terms=false` returns the bare Tally file, and a file that is not a PDF cannot be joined (422 from the merged route) (`backend/app/modules/p2p/po_terms.py:554`, `backend/app/modules/p2p/po_terms.py:595`, `backend/app/modules/p2p/routes/po_terms.py:259`, `backend/app/modules/p2p/routes/rfq.py:1696`, `backend/app/modules/p2p/routes/rfq.py:1713`, `frontend/src/components/p2p/PoVendorActions.tsx:88`, `frontend/src/components/p2p/PoVendorActions.tsx:90`). Building the PDF takes seconds, so the client waits up to 120 seconds for it (`frontend/src/lib/api.ts:1908`).

### 14.4 Director stamp and signature

Once a PO has its final approval, the company stamp and the signature of the Director who gave it are printed on every page of the Tally PO and of the two terms pages, with "Approved by <name>, <date>" under them. The Director is the approver of the stage whose rule is `partner`, found by the stage rule and not by who carries the flag today. The stamp and signatures are added in Organization > Info (`backend/app/modules/p2p/po_signature.py:62`, `backend/app/modules/p2p/po_signature.py:45`, `backend/app/modules/p2p/po_signature.py:101`, `backend/app/modules/p2p/po_signature.py:142`). Procurement settings group "Director stamp and signature on the PO" holds the switch and the block's position and width (`backend/app/modules/p2p/po_signature.py:31`, `backend/app/modules/p2p/po_signature.py:45`, `backend/app/modules/p2p/po_signature.py:49`, `backend/app/modules/p2p/po_signature.py:53`, `backend/app/modules/p2p/po_signature.py:56`). If the Tally file changed after it was approved (its fingerprint differs), nothing is stamped (`backend/app/modules/p2p/po_terms.py:275`, `backend/app/modules/p2p/po_signature.py:177`).

### 14.5 The PO vendor actions

The buttons come from one component shown on the Sent to Accounts page (for the RFQ's purchaser), in the PO detail of All POs and in the requisition's PO block: Add terms pages or Terms pages, Remove terms pages, View PO + terms, Download PO + terms, Send to vendor (Send again once sent) and the line "Sent to vendor <date>". A PO returned as a PO mistake shows "Returned - Accounts upload a corrected Tally PO" to everyone who cannot upload; Accounts with `create` and `edit` see "Upload corrected Tally PO" instead (`frontend/src/components/p2p/PoVendorActions.tsx:1`, `frontend/src/components/p2p/PoVendorActions.tsx:72`, `frontend/src/components/p2p/PoVendorActions.tsx:74`, `frontend/src/components/p2p/PoVendorActions.tsx:92`, `frontend/src/components/p2p/PoVendorActions.tsx:94`, `frontend/src/components/p2p/PoVendorActions.tsx:95`, `frontend/src/components/p2p/POTrackingDetail.tsx:178`, `frontend/src/components/p2p/POTrackingDetail.tsx:180`). The component hides itself for a user who may not work the PO's terms (403 or 404 from the server) (`frontend/src/components/p2p/PoVendorActions.tsx:49`).

### 14.6 Send to vendor

Only after the PO's final approval (an approved Accounts PO that is not yet moved to the store counts). The popup "Send PO to vendor" shows a draft mail: To (the vendor's contact e-mails), Cc (the sender), Subject "Purchase Order <Tally number>", Message, and the attachments; the purchaser may change everything before "Send" (`frontend/src/components/p2p/SendToVendorDialog.tsx:64`, `frontend/src/components/p2p/SendToVendorDialog.tsx:76`, `frontend/src/components/p2p/SendToVendorDialog.tsx:103`, `frontend/src/components/p2p/SendToVendorDialog.tsx:106`, `backend/app/modules/p2p/po_terms.py:198`, `backend/app/modules/p2p/po_terms.py:639`). The server checks:

| Check | Result | Source |
|---|---|---|
| PO not approved | 409 "It can be sent to the vendor only after its final approval." | `backend/app/modules/p2p/routes/po_terms.py:300` |
| No To address, or an invalid address | 422 | `backend/app/modules/p2p/routes/po_terms.py:305`, `backend/app/modules/p2p/routes/po_terms.py:290` |
| More than 30 addresses, subject over 250 or message over 20000 characters, empty subject or message | 422 | `backend/app/modules/p2p/routes/po_terms.py:308`, `backend/app/modules/p2p/routes/po_terms.py:312`, `backend/app/modules/p2p/routes/po_terms.py:314` |
| The sender has no e-mail address | 422 | `backend/app/modules/p2p/routes/po_terms.py:316` |
| The approved PO would go out without its complete sign-off: Tally file changed, stamp or Director signature missing, or stamping failed | 409 with what to fix | `backend/app/modules/p2p/routes/po_terms.py:320`, `backend/app/modules/p2p/po_terms.py:554` |

The mail goes from the sender's own mailbox through Microsoft 365, with the PDF and the requisition's line files (drawings, specifications) that fit in about 3 MB; files that do not fit are named in the history and must be sent separately. The PO then records `sent_to_vendor_at` and `sent_to_vendor_by_id` and the requisition history records `po_sent_to_vendor` (`backend/app/modules/p2p/po_terms.py:670`, `backend/app/modules/p2p/routes/po_terms.py:325`, `backend/app/modules/p2p/routes/po_terms.py:328`, `backend/app/modules/p2p/routes/po_terms.py:331`, `backend/app/modules/p2p/rfq_mail.py:129`).

### 14.7 Dashboard prompt

`GET /api/v1/p2p/purchase-orders/to-send-to-vendor` lists the caller's approved POs (the caller must be the PO's purchaser, the PO must have a Tally file and be created within 120 days) that are still to be sent to the vendor or, for an Accounts PO, still to be moved to GRN. The dashboard shows them as "Approved POs to send / move to GRN" (`backend/app/modules/p2p/routes/purchase_orders.py:70`, `backend/app/modules/p2p/routes/purchase_orders.py:80`, `backend/app/modules/p2p/routes/purchase_orders.py:90`, `frontend/src/app/dashboard/page.tsx:395`).

## 15. Delivery date change

While the goods are awaited (stages `with_vendor` and `partly_received`) the PO's purchaser, the Purchase head (feature `all_lines` edit on Purchase Requisitions) or an admin can change the delivery date, not only when it is overdue. The action needs no approval. `POST /api/v1/p2p/requests/{pr_id}/pos/{po_id}/delivery-date` takes the new date and a reason of at least 5 characters; a date in the past gives 422. It changes the PO's expected delivery and every line that carried the old date (or none), writes `po_delivery_redated` to the requisition history and sends the requester the bell `p2p_po_delivery_redated` "New delivery date for your requisition" (`backend/app/modules/p2p/routes/pr_lines.py:415`, `backend/app/modules/p2p/routes/pr_lines.py:431`, `backend/app/modules/p2p/routes/pr_lines.py:444`, `backend/app/modules/p2p/routes/pr_lines.py:462`, `backend/app/modules/p2p/routes/pr_lines.py:473`, `backend/app/modules/p2p/routes/pr_lines.py:481`, `backend/app/modules/p2p/routes/pr_lines.py:486`). Other stages give 409 "only a PO that is with the vendor (goods still awaited) can be re-dated", and other users 403 naming the purchaser (`backend/app/modules/p2p/routes/pr_lines.py:464`, `backend/app/modules/p2p/routes/pr_lines.py:468`). The popup is "Change delivery date" with the fields "New delivery date" and "Reason" and the button "Save new date"; it opens from "Change date" in the requisition's tracker and "Change" beside Expected delivery in the PO block (`frontend/src/components/p2p/ChangeDeliveryDialog.tsx:1`, `frontend/src/components/p2p/ChangeDeliveryDialog.tsx:37`, `frontend/src/components/p2p/ChangeDeliveryDialog.tsx:42`, `frontend/src/components/p2p/PrTracker.tsx:150`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1254`).

## Open questions

- Is the Purchase order approval workflow switched on in the live system, and which stages does it have? The code default is one Director stage, and the engine plans no stage and approves at once when the workflow is off (`backend/app/modules/p2p/approvals.py:461`, `backend/app/modules/organization/services/approval_engine.py:857`, `backend/app/modules/organization/services/approval_engine.py:885`). Looked at: the transaction registration and the engine submit. The stored workflow is data.
- Should a new vendor's papers check be mandatory again? The constant is `False` with the comment "optional for now" (`backend/app/modules/p2p/rfq_handoff.py:87`, `backend/app/modules/p2p/rfq_handoff.py:88`). Looked at: the constant, the upload gate and the Sent to Accounts page. Which setting the owner wants is not recorded in the code.
- Should the status `acknowledged` be removed or built? It is read in several places and never written (see section 4.1). Looked at: every assignment to `po.status` under `backend/app/modules/p2p`.
- The Purchase Orders page comment says counters follow the active filters, while the API counts ignore the stage, overdue and due-soon choice (`frontend/src/components/p2p/POTrackingList.tsx:210`, `backend/app/modules/p2p/po_tracking.py:407`). Which behaviour is intended?
