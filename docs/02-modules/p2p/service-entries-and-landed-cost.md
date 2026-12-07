---
doc_id: ERP-MOD-P2P-009
title: Procurement - Service entries and landed cost (delivery costs)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, Store team, Finance team, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/p2p/routes/service_entries.py, backend/app/modules/p2p/models/service_entry.py, backend/app/modules/p2p/routes/landed_cost.py, backend/app/modules/p2p/landed_cost.py, backend/app/modules/p2p/models/landed_cost.py, backend/app/modules/p2p/grn_posting.py, frontend/src/components/p2p/ServiceEntriesPanel.tsx, frontend/src/components/p2p/PoDeliveryCostsPanel.tsx
---

# Procurement - Service entries and landed cost

This document covers two parts of a PO that are not ordinary goods: service entries (how a service line is received) and delivery costs with landed-cost vouchers (how freight and similar costs enter stock value). Both are described from the Procurement side. The Finance side is named only where the code links to it.

Related documents: [Purchase orders](purchase-orders.md), [PO amendments](po-amendments.md), [Reports and MIS](reports-and-mis.md), and [Store - Receipts](../store/receipts.md) for goods receipts. Generated references: [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

A PO line has an item category. It is `stock` (received into store stock on the GRN), `service` (received by a service entry, no store stock) or `asset` (received on the GRN and capitalised by Finance, no store stock) (`backend/app/modules/p2p/models/purchase_order.py:18`). The category comes from the Item Master item type: `service` and `asset` map to their own categories, every other type is `stock` (`backend/app/modules/p2p/models/purchase_order.py:25`, `backend/app/modules/p2p/models/purchase_order.py:30`, `backend/app/modules/p2p/models/purchase_order.py:32`, `backend/app/modules/p2p/models/purchase_order.py:34`). The category is stored on the PO line when the draft is built (`backend/app/modules/p2p/routes/rfq.py:1120`).

- A service line is received by a service entry. A GRN refuses it (`backend/app/modules/p2p/routes/goods_receipts.py:840`, `backend/app/modules/p2p/routes/goods_receipts.py:844`).
- Delivery costs are spread over the stock lines only (`backend/app/modules/p2p/landed_cost.py:40`).

## 2. Screens

The Service Entries panel sits on the requisition page, inside the pane of the PO picked from the PO list. The Delivery costs & landed cost panel exists as a component, but no screen mounts it (section 6).

| Panel | Shown when | Source |
|---|---|---|
| Delivery costs & landed cost | Not mounted by any page. The requisition page carries a comment that delivery costs are entered with the PO upload, but neither upload dialog has a delivery cost field. The component hides itself when the server refuses the read | `frontend/src/app/dashboard/p2p/[id]/page.tsx:1379`, `frontend/src/components/p2p/PoDeliveryCostsPanel.tsx:54` |
| Service Entries | The user has the feature `service_entries` view and the PO has a service line. The panel is empty-hidden when there are no service lines and no entries | `frontend/src/app/dashboard/p2p/[id]/page.tsx:1380`, `frontend/src/components/p2p/ServiceEntriesPanel.tsx:119` |

## 3. Service entries

### 3.1 Statuses

A service entry is `draft`, `accepted` or `cancelled` (`backend/app/modules/p2p/models/service_entry.py:10`). The panel labels them "Awaiting acceptance", "Accepted", "Cancelled" (`frontend/src/components/p2p/ServiceEntriesPanel.tsx:47`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `draft` | Record service entry | `backend/app/modules/p2p/routes/service_entries.py:142` |
| `draft` | `accepted` | Accept, by another user than the one who recorded it | `backend/app/modules/p2p/routes/service_entries.py:161`, `backend/app/modules/p2p/routes/service_entries.py:165` |
| `draft` or `accepted` | `cancelled` | Cancel with a reason | `backend/app/modules/p2p/routes/service_entries.py:195` |

```mermaid
stateDiagram-v2
    [*] --> draft: record
    draft --> accepted: accept (another user)
    draft --> cancelled: cancel with reason
    accepted --> cancelled: cancel with reason, if not invoiced
    accepted --> [*]
    cancelled --> [*]
```

Accepting is the receipt. An accepted entry counts as received quantity on its PO line. After accept, and after cancelling an accepted entry, the PO status is recomputed (`backend/app/modules/p2p/routes/service_entries.py:169`, `backend/app/modules/p2p/routes/service_entries.py:200`, `backend/app/modules/p2p/routes/service_entries.py:201`). The recompute adds the accepted service quantity to the accepted goods quantity, so the PO becomes `partially_fulfilled` or `fulfilled`. A PO that Accounts closed (balance written off) stays `fulfilled` (`backend/app/modules/p2p/routes/goods_receipts.py:334`, `backend/app/modules/p2p/routes/goods_receipts.py:329`, `backend/app/modules/p2p/routes/goods_receipts.py:330`, `backend/app/modules/p2p/routes/goods_receipts.py:338`, `backend/app/modules/p2p/routes/goods_receipts.py:341`). The accepted quantity is the sum of accepted entries per PO line (`backend/app/modules/p2p/service.py:134`, `backend/app/modules/p2p/service.py:139`).

### 3.2 Record an entry

`POST /api/v1/p2p/purchase-orders/{po_id}/service-entries` records what was done. The checks run in this order:

| Check | Status | Source |
|---|---|---|
| The PO is `issued`, `acknowledged` or `partially_fulfilled` | 409 "a service can only be confirmed on an issued PO that is still open" | `backend/app/modules/p2p/routes/service_entries.py:113`, `backend/app/modules/p2p/routes/service_entries.py:114`, `backend/app/modules/p2p/routes/goods_receipts.py:56` |
| The PO's own approval is complete. A PO Accounts uploaded must also have been moved to the store: its purchaser clicks Move to GRN (the message names the purchaser and the button). A closed requisition refuses | 409 with the reason | `backend/app/modules/p2p/routes/service_entries.py:115`, `backend/app/modules/p2p/routes/service_entries.py:116`, `backend/app/modules/p2p/routes/goods_receipts.py:73`, `backend/app/modules/p2p/routes/goods_receipts.py:81`, `backend/app/modules/p2p/routes/goods_receipts.py:84` |
| The line is on the PO | 422 | `backend/app/modules/p2p/routes/service_entries.py:120` |
| The line is a service line | 422 "goods are received on a GRN" | `backend/app/modules/p2p/routes/service_entries.py:121`, `backend/app/modules/p2p/routes/service_entries.py:122` |
| Quantity above 0 | 422 | `backend/app/modules/p2p/routes/service_entries.py:123`, `backend/app/modules/p2p/routes/service_entries.py:124` |
| Service date not in the future (default today) | 422 | `backend/app/modules/p2p/routes/service_entries.py:125`, `backend/app/modules/p2p/routes/service_entries.py:126`, `backend/app/modules/p2p/routes/service_entries.py:127` |
| Service date not before the PO date | 422 | `backend/app/modules/p2p/routes/service_entries.py:128`, `backend/app/modules/p2p/routes/service_entries.py:129` |
| Period "from" not after period "to" | 422 | `backend/app/modules/p2p/routes/service_entries.py:130`, `backend/app/modules/p2p/routes/service_entries.py:131` |
| Quantity not above the open quantity: ordered minus all draft and accepted entries on the line. More needs a PO amendment | 409 | `backend/app/modules/p2p/routes/service_entries.py:132`, `backend/app/modules/p2p/routes/service_entries.py:134`, `backend/app/modules/p2p/routes/service_entries.py:135`, `backend/app/modules/p2p/routes/service_entries.py:138` |

The PO row is locked while the entry is recorded (`backend/app/modules/p2p/routes/service_entries.py:112`, `backend/app/modules/p2p/routes/service_entries.py:43`). The entry stores the line, the service date, the optional period, the quantity and a free-text description (`backend/app/modules/p2p/routes/service_entries.py:139`, `backend/app/modules/p2p/routes/service_entries.py:142`). The requisition history records `service_entry_recorded` (`backend/app/modules/p2p/routes/service_entries.py:146`). The role event `service_entry_waiting` asks for acceptance (`backend/app/modules/p2p/routes/service_entries.py:149`, `backend/app/modules/p2p/notify.py:184`).

### 3.3 Accept and cancel

| Action | Rule | Source |
|---|---|---|
| Accept | 409 when the entry is not a draft. 403 when the user recorded the entry ("Ask another user who holds Approve on Purchase orders > Service entries"). The accept route does not repeat the PO status or approval checks of the record route | `backend/app/modules/p2p/routes/service_entries.py:159`, `backend/app/modules/p2p/routes/service_entries.py:161`, `backend/app/modules/p2p/routes/service_entries.py:162`, `backend/app/modules/p2p/routes/service_entries.py:165` |
| Cancel | 422 when no reason is given. 409 when already cancelled | `backend/app/modules/p2p/routes/service_entries.py:182`, `backend/app/modules/p2p/routes/service_entries.py:183`, `backend/app/modules/p2p/routes/service_entries.py:185` |
| Cancel an accepted entry | 409 when the vendor invoices on the line (not cancelled) cover more than would stay accepted. Cancel or credit-note the invoice in Finance first | `backend/app/modules/p2p/routes/service_entries.py:187`, `backend/app/modules/p2p/routes/service_entries.py:188`, `backend/app/modules/p2p/routes/service_entries.py:190`, `backend/app/modules/p2p/routes/service_entries.py:61` |

Accept and cancel lock the entry row first and then the PO row (`backend/app/modules/p2p/routes/service_entries.py:52`, `backend/app/modules/p2p/routes/service_entries.py:54`, `backend/app/modules/p2p/routes/service_entries.py:57`). Accept writes `service_entry_accepted` and cancel writes `service_entry_cancelled` on the requisition history (`backend/app/modules/p2p/routes/service_entries.py:170`, `backend/app/modules/p2p/routes/service_entries.py:202`).

### 3.4 Overview

`GET /api/v1/p2p/purchase-orders/{po_id}/service-entries` returns, per service line, the ordered quantity, accepted quantity, quantity in draft entries and the open quantity (ordered minus accepted minus draft), and the list of entries, newest first (`backend/app/modules/p2p/routes/service_entries.py:87`, `backend/app/modules/p2p/routes/service_entries.py:91`, `backend/app/modules/p2p/routes/service_entries.py:97`, `backend/app/modules/p2p/routes/service_entries.py:99`, `backend/app/modules/p2p/routes/service_entries.py:102`).

### 3.5 Who can do what

Every service entry route first needs access to the Procurement or the Purchase app, then the tab action on Purchase Orders, then the feature action (`backend/app/modules/p2p/routes/service_entries.py:31`, `backend/app/modules/p2p/routes/service_entries.py:34`, `backend/app/modules/p2p/routes/service_entries.py:37`). The PO must be inside the user's PO data scope (`backend/app/modules/p2p/routes/service_entries.py:48`).

| Action | Permission | Source |
|---|---|---|
| List the entries of a PO | `p2p:purchase_orders:view` and `p2p:purchase_orders.service_entries:view` | `backend/app/modules/p2p/routes/service_entries.py:88`, `backend/app/modules/p2p/routes/service_entries.py:89` |
| Record an entry | `p2p:purchase_orders:create` and `p2p:purchase_orders.service_entries:create` | `backend/app/modules/p2p/routes/service_entries.py:110`, `backend/app/modules/p2p/routes/service_entries.py:111` |
| Accept an entry | `p2p:purchase_orders:approve` and `p2p:purchase_orders.service_entries:approve` | `backend/app/modules/p2p/routes/service_entries.py:156`, `backend/app/modules/p2p/routes/service_entries.py:157` |
| Cancel an entry | `p2p:purchase_orders:cancel` and `p2p:purchase_orders.service_entries:cancel` | `backend/app/modules/p2p/routes/service_entries.py:179`, `backend/app/modules/p2p/routes/service_entries.py:180` |

The feature `service_entries` has the actions view, create, approve and cancel, each inheriting the tab action of the same name for roles that were never customised (`backend/app/core/features/p2p.py:88`, `backend/app/core/features/p2p.py:89`).

The buttons follow the same ticks. "+ Record service entry" shows when the PO status is `issued`, `acknowledged` or `partially_fulfilled`, the user has `create` on the tab and on the feature, and an open service line exists. "Accept" shows on a draft entry for users with `approve` on both. "Cancel" shows on any entry that is not cancelled for users with `cancel` on both (`frontend/src/components/p2p/ServiceEntriesPanel.tsx:120`, `frontend/src/components/p2p/ServiceEntriesPanel.tsx:156`, `frontend/src/components/p2p/ServiceEntriesPanel.tsx:217`, `frontend/src/components/p2p/ServiceEntriesPanel.tsx:220`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:1381`).

### 3.6 Numbering

| Item | Format | Source |
|---|---|---|
| Service entry number | `SES-<year>-<4 digits>`, one series per calendar year | `backend/app/modules/p2p/service.py:121`, `backend/app/modules/p2p/service.py:126`, `backend/app/modules/p2p/service.py:130` |

### 3.7 Links to other rules

| Reads from or writes to | What | Source |
|---|---|---|
| PO status | Accepted entries count as received for `partially_fulfilled` and `fulfilled` | `backend/app/modules/p2p/routes/goods_receipts.py:329` |
| Close PO | A draft service entry on the PO blocks Close PO (409 "Service entry <number> on PO <number> is still a draft. Accept or cancel it ... then close the PO.") | `backend/app/modules/p2p/po_desk.py:394`, `backend/app/modules/p2p/po_desk.py:422`, `backend/app/modules/p2p/po_desk.py:424` |
| PO amendment | A line with a service entry that is not cancelled cannot be deleted | `backend/app/modules/p2p/po_amendments.py:81`, `backend/app/modules/p2p/po_amendments.py:99` |
| Vendor taken back from Accounts | A service entry that is not cancelled on the PO blocks it (409) | `backend/app/modules/p2p/rfq_reopen.py:60`, `backend/app/modules/p2p/rfq_reopen.py:63`, `backend/app/modules/p2p/rfq_reopen.py:93` |
| PO reports | A service line's delivered quantity is the sum of accepted entries; the PO history lists every entry | `backend/app/modules/p2p/routes/po_reports.py:60`, `backend/app/modules/p2p/routes/po_reports.py:106`, `backend/app/modules/p2p/routes/po_reports.py:371` |
| Finance (invoice matching) | The received quantity used to match a vendor invoice takes stock and asset lines from the GRNs and service lines from accepted service entries. Invoiced quantity per PO line comes from vendor invoice lines that are not cancelled | `backend/app/modules/accounts/services/po_match.py:53`, `backend/app/modules/accounts/services/po_match.py:68`, `backend/app/modules/accounts/services/po_match.py:73`, `backend/app/modules/accounts/services/po_match.py:80` |

## 4. Delivery costs and landed cost

### 4.1 What is loaded and what is not

Only costs that are not recoverable are part of stock value: freight, packing and forwarding, transit insurance, customs duty (BCD and SWS, non-creditable), clearing and handling, and other delivery cost. The amount is always entered before GST. The GST rate on a charge is kept for reference only and is never loaded into stock value (`backend/app/modules/p2p/models/landed_cost.py:26`, `backend/app/modules/p2p/models/landed_cost.py:45`, `backend/app/modules/p2p/models/landed_cost.py:46`, `backend/app/modules/p2p/landed_cost.py:131`).

The charge types and their labels are `freight` "Freight", `packing` "Packing & forwarding", `insurance` "Transit insurance", `customs_duty` "Customs duty (BCD + SWS, non-creditable)", `clearing` "Clearing & handling", `other` "Other delivery cost". The bases are `value` "By line value" and `quantity` "By quantity" (`backend/app/modules/p2p/models/landed_cost.py:26`, `backend/app/modules/p2p/models/landed_cost.py:34`).

Stock value is reached by the planned delivery cost and by the landed-cost voucher.

| Route | When | Effect | Source |
|---|---|---|---|
| Planned delivery cost (PO charge) | Known before any goods are received | Every GRN of the PO is valued at the PO rate plus the charge per ordered unit of the line | `backend/app/modules/p2p/landed_cost.py:75`, `backend/app/modules/p2p/landed_cost.py:89`, `backend/app/modules/p2p/landed_cost.py:100`, `backend/app/modules/p2p/grn_posting.py:36` |
| Landed-cost voucher | Billed after receipt, or not planned | Spread over what was received. The part whose stock is still on hand is added to the item's stock value (moving average). The part already issued is shown as consumption cost | `backend/app/modules/p2p/landed_cost.py:210`, `backend/app/modules/p2p/landed_cost.py:247`, `backend/app/modules/p2p/landed_cost.py:249`, `backend/app/modules/p2p/landed_cost.py:250`, `backend/app/modules/p2p/landed_cost.py:257`, `backend/app/modules/p2p/landed_cost.py:263` |

### 4.2 Planned delivery costs

Routes: `GET`, `POST` on `/api/v1/p2p/purchase-orders/{po_id}/charges`, and `PATCH`, `DELETE` on `.../charges/{charge_id}` (`backend/app/modules/p2p/routes/landed_cost.py:75`, `backend/app/modules/p2p/routes/landed_cost.py:81`, `backend/app/modules/p2p/routes/landed_cost.py:96`, `backend/app/modules/p2p/routes/landed_cost.py:113`).

How the charge is spread: the charge is split over the PO's stock lines in proportion to line value (quantity times unit price) or to quantity, to the paisa, and the last line takes the rounding remainder. The uplift per ordered unit is the line's share divided by its ordered quantity. The landed rate of a stock line is the PO rate plus that uplift, rounded to four decimals. A service or asset line is valued at its PO rate (`backend/app/modules/p2p/landed_cost.py:53`, `backend/app/modules/p2p/landed_cost.py:69`, `backend/app/modules/p2p/landed_cost.py:97`, `backend/app/modules/p2p/landed_cost.py:107`, `backend/app/modules/p2p/landed_cost.py:109`).

Rules when a planned charge is added, changed or deleted (`ensure_charges_editable` and `clean_charge`):

| Rule | Status | Source |
|---|---|---|
| The PO is not `cancelled` or `fulfilled` | 409 | `backend/app/modules/p2p/landed_cost.py:139`, `backend/app/modules/p2p/landed_cost.py:140` |
| No goods receipt that is not reversed exists on the PO. The planned costs are then frozen; a voucher is used for any extra or changed cost | 409 | `backend/app/modules/p2p/landed_cost.py:114`, `backend/app/modules/p2p/landed_cost.py:141`, `backend/app/modules/p2p/landed_cost.py:142` |
| The PO has at least one stock line | 422 | `backend/app/modules/p2p/landed_cost.py:145`, `backend/app/modules/p2p/landed_cost.py:147` |
| The charge type is one of the types listed above | 422 | `backend/app/modules/p2p/landed_cost.py:122`, `backend/app/modules/p2p/landed_cost.py:123` |
| The basis is `value` or `quantity` (default `value`) | 422 | `backend/app/modules/p2p/landed_cost.py:124`, `backend/app/modules/p2p/landed_cost.py:125`, `backend/app/modules/p2p/landed_cost.py:126` |
| The amount is above 0 | 422 | `backend/app/modules/p2p/landed_cost.py:127`, `backend/app/modules/p2p/landed_cost.py:128`, `backend/app/modules/p2p/landed_cost.py:129` |
| The GST rate, when given, is between 0 and 28 | 422 | `backend/app/modules/p2p/landed_cost.py:130`, `backend/app/modules/p2p/landed_cost.py:131`, `backend/app/modules/p2p/landed_cost.py:132` |

The PO charge has an optional vendor (for example a separate transporter) and an optional description of up to 200 characters (`backend/app/modules/p2p/models/landed_cost.py:43`, `backend/app/modules/p2p/models/landed_cost.py:47`). The panel component offers Add and Remove for a planned cost; it has no Edit button, although the PATCH route exists. Because no page mounts the panel, the routes in this section have no screen in the portal (`frontend/src/components/p2p/PoDeliveryCostsPanel.tsx:110`, `frontend/src/components/p2p/PoDeliveryCostsPanel.tsx:157`, `frontend/src/lib/mmLogisticsApi.ts:115`).

The view returns the charges, the total planned, the PO rate, allocated cost and landed rate per line, and the vouchers. It also states whether planned costs are still editable: no unreversed GRN and the PO not cancelled or fulfilled (`backend/app/modules/p2p/landed_cost.py:150`, `backend/app/modules/p2p/landed_cost.py:163`, `backend/app/modules/p2p/landed_cost.py:167`).

### 4.3 Landed-cost voucher

`POST /api/v1/p2p/purchase-orders/{po_id}/landed-cost-vouchers` (`backend/app/modules/p2p/routes/landed_cost.py:128`). The panel component shows the button "+ Post landed-cost voucher" instead of "+ Add delivery cost" when the planned costs are no longer editable (`frontend/src/components/p2p/PoDeliveryCostsPanel.tsx:56`, `frontend/src/components/p2p/PoDeliveryCostsPanel.tsx:157`). The form takes a bill or BOE reference ("Bill / BOE ref.") and a voucher date (`frontend/src/components/p2p/PoDeliveryCostsPanel.tsx:205`, `frontend/src/components/p2p/PoDeliveryCostsPanel.tsx:209`).

| Rule | Status | Source |
|---|---|---|
| The charge fields follow the same rules as a planned charge (type, basis, amount above 0, GST 0 to 28) | 422 | `backend/app/modules/p2p/landed_cost.py:217` |
| The PO is not `cancelled` | 409 | `backend/app/modules/p2p/landed_cost.py:218`, `backend/app/modules/p2p/landed_cost.py:219` |
| Stock valuation is switched on in the Store settings | 409 "Stock valuation is switched off in Store › Settings" | `backend/app/modules/p2p/landed_cost.py:220`, `backend/app/modules/p2p/landed_cost.py:221` |
| The voucher date is not in the future (default today) | 422 | `backend/app/modules/p2p/landed_cost.py:223`, `backend/app/modules/p2p/landed_cost.py:224`, `backend/app/modules/p2p/landed_cost.py:225` |
| The date falls in a period open for stock posting | 409 | `backend/app/modules/p2p/landed_cost.py:226`, `backend/app/modules/p2p/landed_cost.py:227`, `backend/app/modules/p2p/landed_cost.py:229` |
| Something has been received into stock on a stock line that has an Item Master id. Otherwise the cost belongs in the planned costs | 409 | `backend/app/modules/p2p/landed_cost.py:230`, `backend/app/modules/p2p/landed_cost.py:231`, `backend/app/modules/p2p/landed_cost.py:232`, `backend/app/modules/p2p/landed_cost.py:233` |
| The stock valuation step fails | 409 "The landed cost couldn't be loaded into stock" | `backend/app/modules/p2p/routes/landed_cost.py:138`, `backend/app/modules/p2p/routes/landed_cost.py:140` |

How a voucher is posted:

1. The received quantity per line is the accepted quantity minus returned quantity once inspected, else the received quantity. Reversed GRNs and asset lines with no posting are left out (`backend/app/modules/p2p/landed_cost.py:187`, `backend/app/modules/p2p/landed_cost.py:194`, `backend/app/modules/p2p/landed_cost.py:196`, `backend/app/modules/p2p/landed_cost.py:197`).
2. The amount is spread over the lines that were received, by received value or received quantity (`backend/app/modules/p2p/landed_cost.py:236`).
3. For each Item Master item, the share that goes to stock is the part of the received quantity still on hand and valued. The rest is consumption cost (`backend/app/modules/p2p/landed_cost.py:247`, `backend/app/modules/p2p/landed_cost.py:248`, `backend/app/modules/p2p/landed_cost.py:249`, `backend/app/modules/p2p/landed_cost.py:250`, `backend/app/modules/p2p/landed_cost.py:254`, `backend/app/modules/p2p/landed_cost.py:256`, `backend/app/modules/p2p/landed_cost.py:257`).
4. The item's stock value increases by the stock share and its average rate is recalculated. A valuation event of type `landed_cost` is written with the reason text, and the average rate is mirrored to the item (`backend/app/modules/p2p/landed_cost.py:261`, `backend/app/modules/p2p/landed_cost.py:263`, `backend/app/modules/p2p/landed_cost.py:264`, `backend/app/modules/p2p/landed_cost.py:265`, `backend/app/modules/p2p/landed_cost.py:266`, `backend/app/modules/p2p/landed_cost.py:271`, `backend/app/modules/p2p/landed_cost.py:272`).
5. The voucher stores the total to stock and the total to consumption (`backend/app/modules/p2p/landed_cost.py:273`, `backend/app/modules/p2p/landed_cost.py:274`).

A voucher is born with the status `posted`, and no code found cancels or reverses it (`backend/app/modules/p2p/models/landed_cost.py:67`). A request to take a vendor back from Accounts is refused with 409 while a landed-cost voucher that is not cancelled exists on its PO (`backend/app/modules/p2p/rfq_reopen.py:76`, `backend/app/modules/p2p/rfq_reopen.py:79`, `backend/app/modules/p2p/rfq_reopen.py:93`).

### 4.4 Who can do what

| Action | Permission | Source |
|---|---|---|
| Read the charges, landed rates and vouchers of a PO | `p2p:purchase_orders:view` and `p2p:purchase_orders.delivery_costs:view` | `backend/app/modules/p2p/routes/landed_cost.py:76`, `backend/app/modules/p2p/routes/landed_cost.py:77` |
| Add a planned cost, post a voucher | `p2p:purchase_orders:edit` and `p2p:purchase_orders.delivery_costs:create` | `backend/app/modules/p2p/routes/landed_cost.py:83`, `backend/app/modules/p2p/routes/landed_cost.py:84`, `backend/app/modules/p2p/routes/landed_cost.py:130`, `backend/app/modules/p2p/routes/landed_cost.py:131` |
| Change a planned cost | `p2p:purchase_orders:edit` and `p2p:purchase_orders.delivery_costs:edit` | `backend/app/modules/p2p/routes/landed_cost.py:98`, `backend/app/modules/p2p/routes/landed_cost.py:99` |
| Remove a planned cost | `p2p:purchase_orders:edit` and `p2p:purchase_orders.delivery_costs:delete` | `backend/app/modules/p2p/routes/landed_cost.py:115`, `backend/app/modules/p2p/routes/landed_cost.py:116` |

The data scope is the PO data scope: the PO must be inside the user's scope for every route (`backend/app/modules/p2p/routes/landed_cost.py:50`, `backend/app/modules/p2p/routes/landed_cost.py:54`). The feature `delivery_costs` has the actions view, create, edit and delete. View inherits the tab action `view`, and create, edit and delete all inherit the tab action `edit` for roles that were never customised (`backend/app/core/features/p2p.py:85`, `backend/app/core/features/p2p.py:86`). Charges and vouchers are audited (`backend/app/modules/p2p/routes/landed_cost.py:29`, `backend/app/modules/p2p/routes/landed_cost.py:31`).

Money fields are blanked for a user without the Purchase Orders prices switch. The landed-cost fields masked on top of the common price fields are `po_rate`, `landed_rate`, `allocated`, `total_planned`, `value_to_stock`, `value_to_consumption`, `allocated_amount` and `basis_value` (`backend/app/modules/p2p/pricing.py:30`, `backend/app/modules/p2p/pricing.py:31`, `backend/app/modules/p2p/pricing.py:32`, `backend/app/modules/p2p/pricing.py:33`, `backend/app/modules/p2p/routes/landed_cost.py:68`, `backend/app/modules/p2p/routes/landed_cost.py:143`). A holder of `edit` on Purchase Orders always sees them (`backend/app/modules/p2p/pricing.py:50`, `backend/app/modules/p2p/pricing.py:51`).

### 4.5 Numbering

| Item | Format | Source |
|---|---|---|
| Landed-cost voucher number | `LCV-<year>-<4 digits>`, one series per calendar year | `backend/app/modules/p2p/landed_cost.py:202`, `backend/app/modules/p2p/landed_cost.py:204`, `backend/app/modules/p2p/landed_cost.py:207` |

## 5. Links to Finance (Procurement side)

| What | Link | Source |
|---|---|---|
| Stock value, planned cost | A planned cost raises the GRN valuation rate of stock lines. The GRN posting records the cost source `landed` only when the valuation rate differs from the PO unit price, and `po_rate` otherwise | `backend/app/modules/p2p/grn_posting.py:59`, `backend/app/modules/p2p/grn_posting.py:60`, `backend/app/modules/store/models/valuation.py:36` |
| Stock value, voucher | A voucher revalues the stock on hand and writes a valuation event of type `landed_cost` | `backend/app/modules/p2p/landed_cost.py:266`, `backend/app/modules/p2p/landed_cost.py:270`, `backend/app/modules/store/models/valuation.py:27` |
| Vendor invoice matching | Vendor invoice lines name the PO line (`po_item_id`). The PO reports show the invoiced quantity and the quantity still to invoice per line, and the PO history lists the invoices | `backend/app/modules/p2p/routes/po_reports.py:49`, `backend/app/modules/p2p/routes/po_reports.py:122`, `backend/app/modules/p2p/routes/po_reports.py:377` |
| PO commitment | The open value of POs in the statuses `issued`, `acknowledged`, `partially_fulfilled`, `fulfilled` is the commitment of the internal order the PO is charged to | `backend/app/modules/accounts/services/controlling.py:54`, `backend/app/modules/accounts/services/controlling.py:391` |
| Vendor master | A charge or voucher that names a vendor blocks deleting that vendor from the vendor master | `backend/app/modules/accounts/services/vendor_usage.py:22`, `backend/app/modules/accounts/services/vendor_usage.py:23` |
| Accepted service quantity | Used by the invoice match and by the check that stops cancelling an invoiced service entry | `backend/app/modules/accounts/services/po_match.py:68`, `backend/app/modules/p2p/routes/service_entries.py:187` |

## 6. Not built or switched off

- The Delivery costs & landed cost panel is not mounted on any page, so planned delivery costs and landed-cost vouchers can be reached only through the API routes (section 2, section 4.2). The requisition page keeps a comment that delivery costs are entered with the PO upload, and the upload dialogs have no such field (`frontend/src/app/dashboard/p2p/[id]/page.tsx:1379`, `frontend/src/components/p2p/PoDeliveryCostsPanel.tsx:54`).
- The panel component has no Edit button for a planned delivery cost (section 4.2).
- A landed-cost voucher cannot be cancelled or reversed by any code found (section 4.3).
- The landed-cost code reads an `exchange_rate` attribute of the PO and defaults to 1 when it is absent. The PO model has no such column, so the rate is always 1 (`backend/app/modules/p2p/landed_cost.py:45`, `backend/app/modules/p2p/landed_cost.py:46`).
- Asset lines are costed by their own documents; delivery costs are not spread over service or asset lines (`backend/app/modules/p2p/landed_cost.py:146`, `backend/app/modules/p2p/landed_cost.py:147`).

## Open questions

- Does Finance post a ledger entry for a landed-cost voucher or for an accepted service entry? Looked at: `backend/app/modules/p2p/landed_cost.py`, `backend/app/modules/p2p/routes/landed_cost.py` and `backend/app/modules/p2p/routes/service_entries.py`. None of them refers to an accounts module for posting. The voucher changes Store valuation only in these files. Whether Finance books the cost elsewhere is not shown here.
- Is a voucher posted in error to be reversed? Looked at: the voucher model and routes. There is no cancel route, and the status column has the default `posted` only.
- Should the accept route repeat the PO status and approval checks of the record route? A PO cancelled or amended after an entry was recorded can still have the entry accepted by the route code (`backend/app/modules/p2p/routes/service_entries.py:155`).
