---
doc_id: ERP-MOD-STO-007
title: Store - Batches, serial numbers, stores (locations) and bins
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Store team, Quality team, store managers, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/store/routes/batches.py, backend/app/modules/store/services/batches.py, backend/app/modules/store/routes/serials.py, backend/app/modules/store/services/serials.py, backend/app/modules/store/routes/locations.py, backend/app/modules/store/routes/bins.py, backend/app/modules/store/routes/bin_stock.py, backend/app/modules/store/services/bins.py, frontend/src/app/dashboard/store/
---

# Store - Batches, serial numbers, stores and bins

This document covers traceability (batches by heat number and serial numbers per unit) and the physical layout (stores, racks, shelves and bins, and the stock in each). The module overview is in [README.md](README.md). Generated references: [Store API](../../03-reference/api/store.md), [Store database](../../03-reference/database/store.md).

## 1. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Batches | `/dashboard/store/batches` | Batches by heat number with stock per store and stock type | `frontend/src/app/dashboard/store/batches/page.tsx:26` |
| Batch detail | `/dashboard/store/batches/[id]` | Trace, mill test certificate, block or release | `frontend/src/app/dashboard/store/batches/[id]/page.tsx:124` |
| Serial Nos. | `/dashboard/store/serials` | Every unit of a serialised item and its history | `frontend/src/app/dashboard/store/serials/page.tsx:151` |
| Bins | `/dashboard/store/bins` | Racks, shelves and bins, the stock in each, bin moves, Inventory Register print, export | `frontend/src/app/dashboard/store/bins/page.tsx:271` |
| Bin Stock | `/dashboard/store/bin-stock` | Redirects to the Bins page | `frontend/src/app/dashboard/store/bin-stock/page.tsx:1` |
| Stores | `/dashboard/store/locations` | Store (location) master, under Settings | `frontend/src/components/store/StoreSettingsNav.tsx:15` |

Batches and Serial Nos. are features of the Stock tab, so they need both the Stock tab and the feature (`frontend/src/components/store/StoreNav.tsx:25`, `frontend/src/components/store/StoreNav.tsx:28`).

## 2. Batches

### What a batch is

A batch is one homogeneous lot of a batch-tracked item, in practice one steel heat. It is created at the GRN, one row per heat the vendor supplied on that line. Every ledger row of the item carries its batch number, so stock by batch and the trace (batch, GRN, vendor, issues) are read from the ledger (`backend/app/modules/store/models/batch.py:9`). An item is batch managed when `batch_controlled` is set on the Item Master (`backend/app/modules/store/services/batches.py:34`).

| Field | Meaning | Source |
|---|---|---|
| `batch_number` | Internal number `BT-[YEAR]-[NNNN]`, carried by every ledger row. Unique per item | `backend/app/modules/store/services/batches.py:38`, `backend/app/modules/store/models/batch.py:24` |
| `heat_number` | The supplier's heat, cast or batch number as printed on the mill test certificate | `backend/app/modules/store/models/batch.py:31` |
| `received_qty`, `accepted_qty` | Received quantity; accepted quantity set at GRN inspection when a multi-batch line is only partly accepted | `backend/app/modules/store/models/batch.py:41` |
| `mfg_date`, `expiry_date` | Expiry can be derived from the manufacturing date plus the item's shelf life | `backend/app/modules/store/services/batches.py:90` |
| `tc_number` and file fields | Mill test certificate number and scan in SharePoint | `backend/app/modules/store/models/batch.py:47` |
| `status` | `active` or `blocked` | `backend/app/modules/store/models/batch.py:19` |

### Rules at the GRN

| Rule | Error text (start) | Source |
|---|---|---|
| Batch rows only for an item that is batch-tracked | "'<name>' isn't batch-tracked in the Item Master, so it can't take batch / heat ..." | `backend/app/modules/store/services/batches.py:58` |
| A batch-tracked line needs heat numbers | "'<name>' is batch-tracked — enter the vendor's heat / batch number(s) ..." | `backend/app/modules/store/services/batches.py:62` |
| Every batch row needs a heat number; each heat once; quantity above zero | "... every batch row needs the vendor's heat / batch number ..." | `backend/app/modules/store/services/batches.py:69`, `backend/app/modules/store/services/batches.py:71`, `backend/app/modules/store/services/batches.py:74` |
| An expiry-controlled item needs an expiry date, or a manufacturing date with a shelf life | "'<name>' is expiry-controlled — enter heat <heat>'s expiry date ..." | `backend/app/modules/store/services/batches.py:75` |
| Manufacturing date not in the future | "... manufacturing date ... is in the future." | `backend/app/modules/store/services/batches.py:79` |
| Batch quantities add up to the received quantity | "... the batch quantities add up to ... but ... was received ..." | `backend/app/modules/store/services/batches.py:82` |
| A partly accepted multi-heat line needs the accepted quantity per heat | "... was received in <n> heats; say how much of each heat was accepted ..." | `backend/app/modules/store/services/batches.py:124`, `backend/app/modules/store/services/batches.py:129` |

### Batch pick on an issue

- When an issue line names a batch, the code checks that it exists, is not blocked or expired, and has enough Free stock at the store. When none is named, it picks first in, first out. For expiry-controlled items it picks first expiry, first out (`backend/app/modules/store/services/batches.py:218`, `backend/app/modules/store/services/batches.py:250`).
- Blocked and expired batches are listed but marked not issuable, with the reason "Batch blocked" or "Expired" (`backend/app/modules/store/services/batches.py:224`).
- Errors: "Batch <no> of '<name>' has no Free stock in <store> ...", "... can't be issued: <reason> ...", "... has only <n> Free in ...", "Not enough batch stock of '<name>' ..." (409) (`backend/app/modules/store/services/batches.py:266`, `backend/app/modules/store/services/batches.py:269`, `backend/app/modules/store/services/batches.py:272`, `backend/app/modules/store/services/batches.py:288`).
- On a stock transfer, the same item and batch pair cannot be listed twice (`backend/app/modules/store/routes/stock_transfers.py:268`).

### Block and release

`POST /store/batches/{id}/status` sets a batch to `active` or `blocked`. A block needs a reason, and the reason is shown to anyone who tries to issue the batch. The change writes an audit row `batch_blocked` or `batch_active` (`backend/app/modules/store/routes/batches.py:155`, `backend/app/modules/store/routes/batches.py:165`, `backend/app/modules/store/routes/batches.py:171`).

| Case | Error text (start) | Source |
|---|---|---|
| Value is not `active` or `blocked` (422) | "Status must be 'active' (released) or 'blocked'." | `backend/app/modules/store/routes/batches.py:162` |
| Block without a reason (422) | "Say why the batch is blocked ..." | `backend/app/modules/store/routes/batches.py:165` |
| No change (409) | "Batch <no> is already <status>." | `backend/app/modules/store/routes/batches.py:167` |

### Mill test certificate

- Upload: PDF or image, at most 15 MB, needs SharePoint storage configured (503 otherwise). It attaches or replaces the scan (`backend/app/modules/store/routes/batches.py:28`, `backend/app/modules/store/routes/batches.py:179`, `backend/app/modules/store/routes/batches.py:186`, `backend/app/modules/store/routes/batches.py:189`, `backend/app/modules/store/routes/batches.py:191`).
- Download: 404 "No mill TC is attached to batch ... yet — upload it from the batch page." when none exists (`backend/app/modules/store/routes/batches.py:212`).
- The GRN screen can also carry the mill TC upload step, shown only with the `mill_tc` feature (`frontend/src/app/dashboard/store/grn/new/page.tsx:70`).

### Trace

`GET /store/batches/{id}` returns the batch, its GRN and vendor, the movements and the issues from the stock ledger (`backend/app/modules/store/routes/batches.py:127`, `backend/app/modules/store/services/batches.py:320`). A batch is visible only when its store is in the user's store scope, for status change and certificate access (`backend/app/modules/store/routes/batches.py:38`).

## 3. Serial numbers

### What a serial record is

One row per physical unit of a serialised item (`serial_controlled` on the Item Master). It is captured on the GRN, followed through Quality, Free and Blocked stock, transfers and the issue, and every change writes a history row (`backend/app/modules/store/models/serial_number.py:8`, `backend/app/modules/store/models/serial_number.py:65`). A serial number is unique per item (`backend/app/modules/store/models/serial_number.py:34`).

### Status values

| Status | Label | Meaning | Source |
|---|---|---|---|
| `quality` | In Quality stock | Received on a GRN, waiting for inspection | `backend/app/modules/store/models/serial_number.py:23`, `backend/app/modules/store/models/serial_number.py:24` |
| `in_stock` | In stock | Usable, Free stock at a store and bin | same |
| `blocked` | Blocked | Rejected or damaged | same |
| `in_transit` | In transit | On a dispatched transfer, at neither store | same |
| `issued` | Issued | Issued out; `issued_to` says against what | same |
| `returned_to_vendor` | Returned to vendor | Sent back on a return to vendor | same |
| `cancelled` | Cancelled (GRN reversed) | The GRN that brought it in was reversed | same |

The statuses in which the unit is physically in a store are `quality`, `in_stock`, `blocked` (`backend/app/modules/store/models/serial_number.py:29`).

### Behaviour

| Event | Rule | Source |
|---|---|---|
| Quantity | A serialised item moves in whole units | `backend/app/modules/store/services/serials.py:42` |
| Entry | One serial number per unit; no duplicates in one entry | `backend/app/modules/store/services/serials.py:50` |
| GRN receipt | A serial already in the books for the item is refused | `backend/app/modules/store/services/serials.py:99` |
| GRN inspection | A serial unit follows the line: accepted go to Free, rejected to Blocked; rejected serials must be named | `backend/app/modules/store/services/serials.py:140` |
| Quality result on one unit | Allowed only for a unit in Quality stock; the choice is "release to stock" or "block"; a reason is required | `backend/app/modules/store/services/serials.py:186`, `backend/app/modules/store/services/serials.py:192`, `backend/app/modules/store/services/serials.py:194` |
| Issue | Units picked must be in stock at the store; each unit records what it went against | `backend/app/modules/store/services/serials.py:233`, `backend/app/modules/store/services/serials.py:263` |
| Return | Units must be out on issue, from the named issue when one is given | `backend/app/modules/store/services/serials.py:272`, `backend/app/modules/store/services/serials.py:292` |
| Transfer | Units are booked when the transfer is raised, go in transit at dispatch, arrive at receipt, and are released when it is rejected or cancelled | `backend/app/modules/store/services/serials.py:301`, `backend/app/modules/store/services/serials.py:311`, `backend/app/modules/store/services/serials.py:320`, `backend/app/modules/store/services/serials.py:326` |
| GRN reversal and return to vendor | Units are cancelled or marked returned | `backend/app/modules/store/services/serials.py:198`, `backend/app/modules/store/services/serials.py:205` |

The Serial Nos. page lists units with filters (status, store). `GET /store/serials` returns 422 "Unknown serial status ..." for a bad status. The "available" and "issued" pick lists are cross-module lookups for any module user, limited to stores in the user's scope (`backend/app/modules/store/routes/serials.py:53`, `backend/app/modules/store/routes/serials.py:70`, `backend/app/modules/store/routes/serials.py:86`, `backend/app/modules/store/routes/serials.py:106`). A serial the user cannot see returns 404 "Serial record #... not found, or it is at a store outside your plant access." (`backend/app/modules/store/routes/serials.py:120`). The serial detail page lets a user with the `inspection` / `approve` feature release or block a unit in Quality stock (`frontend/src/app/dashboard/store/serials/page.tsx:151`).

## 4. Stores (locations)

A store is a physical warehouse that belongs to a plant (branch). Stock, documents and data scope hang off the store (`backend/app/modules/store/models/location.py:8`).

| Field | Meaning | Source |
|---|---|---|
| `name`, `code` (unique, 30) | Store identity | `backend/app/modules/store/models/location.py:14` |
| `branch_id` | The plant. It decides who sees the store's stock | `backend/app/modules/store/models/location.py:12`, `backend/app/modules/store/routes/locations.py:20` |
| `manager_user_id` | The store manager. Approves "Other" returns, and is the default approver of transfers from the store | `backend/app/modules/store/models/location.py:16`, `backend/app/modules/store/services/approvals.py:137` |
| `status` and `is_active` | A store can be inactive; inbound postings into an inactive store are refused | `backend/app/modules/store/models/location.py:21`, `backend/app/modules/store/services/stock_ledger.py:178` |
| `warehouse_type`, `address`, `storage_type`, `inventory_type`, `operating_hours` | Descriptive fields | `backend/app/modules/store/schemas/location.py:4` |

| Rule | Behaviour | Source |
|---|---|---|
| Create | `store` / `warehouses` / `create`. A non-admin cannot set a manager (403), and can create a store only in their own plant (403). A duplicate code returns 409 | `backend/app/modules/store/routes/locations.py:62`, `backend/app/modules/store/routes/locations.py:71`, `backend/app/modules/store/routes/locations.py:76`, `backend/app/modules/store/routes/locations.py:80` |
| Update | `store` / `warehouses` / `edit`. Only an admin can move a store to another plant or change its manager (403) | `backend/app/modules/store/routes/locations.py:89`, `backend/app/modules/store/routes/locations.py:23` |
| Delete | Tab access plus the Delete scope of the role. Refused (409) when stock movements, issues, returns, adjustments, transfers, reservations, GRNs, PR lines, maintenance spares, production work orders or hydraulic service parts refer to it. The text advises setting the store to Inactive | `backend/app/modules/store/routes/locations.py:114`, `backend/app/modules/store/routes/locations.py:144`, `backend/app/modules/store/routes/locations.py:165` |
| List | Any module user, limited to stores in the user's store scope | `backend/app/modules/store/routes/locations.py:46` |

## 5. Bins (racks, shelves, bins)

A rack contains shelves and a shelf contains bins. The bin type values are `rack`, `shelf`, `bin` (`backend/app/modules/store/models/bin.py:10`). Bins are kept by the store team itself, not as a Settings master (`backend/app/core/permission_registry.py:191`).

### Structure rules

| Rule | Error text (start) | Source |
|---|---|---|
| Type must be rack, shelf or bin | "Type '<type>' is not valid — pick Rack, Shelf or Bin." | `backend/app/modules/store/routes/bins.py:25` |
| A rack is the top level and has no parent | "A rack is the top level — leave Parent empty." | `backend/app/modules/store/routes/bins.py:46` |
| A shelf must sit in a rack | "A shelf must sit in a rack ..." | `backend/app/modules/store/routes/bins.py:48` |
| A bin sits under a rack or shelf, or none | "A bin can't sit under a <level> ..." | `backend/app/modules/store/routes/bins.py:49` |
| A parent must be in the same store and cannot be the bin itself or inside it | "Parent '<code>' belongs to another store ..." | `backend/app/modules/store/routes/bins.py:37`, `backend/app/modules/store/routes/bins.py:42` |
| Code required and unique inside a store (the same code may be used in another store) | "Code '<code>' is already used in <store> ..." | `backend/app/modules/store/routes/bins.py:101`, `backend/app/modules/store/routes/bins.py:64` |
| Deactivating a bin that still holds stock | "'<code>' still holds <n> unit(s) of stock — move it out first ..." | `backend/app/modules/store/routes/bins.py:142` |
| Deactivating a bin with active shelves or bins under it | "'<code>' has active shelves/bins under it ..." | `backend/app/modules/store/routes/bins.py:144` |
| Deleting a bin with children, or with posted movements | "... can't be deleted — it has shelves/bins under it ..." and "... stock movement(s) were posted to it ..." (409). The text advises deactivating | `backend/app/modules/store/routes/bins.py:163`, `backend/app/modules/store/routes/bins.py:168` |

### Bin stock

- Bin stock is derived from the ledger: rows posted with a bin, plus moves in, minus moves out. Stock with no bin is "unassigned" (store stock less the bins) (`backend/app/modules/store/models/bin_move.py:9`, `backend/app/modules/store/services/bins.py:57`, `backend/app/modules/store/services/bins.py:217`).
- Picking from a bin needs the bin to hold the quantity. Picking with no bin is allowed only while the unassigned stock covers it. Once an item is put away into bins, the picker must name the bin (`backend/app/modules/store/services/bins.py:139`).
- A bin must belong to the store of the document, and must be active (`backend/app/modules/store/services/bins.py:124`). The same check runs on issues, returns and transfers (`backend/app/modules/store/routes/material_issues.py:504`, `backend/app/modules/store/routes/material_returns.py:376`, `backend/app/modules/store/routes/stock_transfers.py:277`).
- Corrections that must never be blocked (GRN reversal, return to vendor) take stock out of the put-away bin when it still holds the quantity, otherwise from unassigned stock (`backend/app/modules/store/services/bins.py:165`).

### Bin moves (put-away)

A bin move changes which bin the material sits in, inside one store. It is not a ledger movement: stock and value do not change (`backend/app/modules/store/models/bin_move.py:9`). The number format is `BM-[YEAR]-[NNNN]` (`backend/app/modules/store/services/bins.py:174`).

| Rule | Error text (start) | Source |
|---|---|---|
| Quantity above zero | "Quantity to move must be greater than zero." | `backend/app/modules/store/services/bins.py:186` |
| From and to must differ | "The 'from' and 'to' bin are the same — pick a different destination bin." | `backend/app/modules/store/services/bins.py:188` |
| The source bin must hold the quantity; or the unassigned stock must cover it | "Bin '<code>' holds only <n> ..." | `backend/app/modules/store/services/bins.py:195` |

Moves need the feature `store` / `transfers` / `bin_moves` / `create` (`backend/app/modules/store/routes/bin_stock.py:173`). The list needs the Stock or Bins view (`backend/app/modules/store/routes/bin_stock.py:26`).

### Exports and registers

- Bin stock export needs `store` / `stock` / `export` (`backend/app/modules/store/routes/bin_stock.py:65`).
- The Inventory Register (F/STR/06) is a rack-wise bin card for one store and one month. It needs `store` / `stock` / `print`. A bad month returns 422 "Month '...' is not a month ..." (`backend/app/modules/store/routes/bin_stock.py:107`, `backend/app/modules/store/routes/bin_stock.py:128`, `backend/app/modules/store/services/iso_registers.py:15`).

## 6. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| List batches | `store` / `stock` tab plus feature `stock` / `batches` / `view` | Store scope | `backend/app/modules/store/routes/batches.py:70` |
| Batch pick list for an issue | `store` module; `issues` / `create` or `stock` / `view` | The store must be in scope | `backend/app/modules/store/routes/batches.py:108` |
| Open a batch trace and its certificate | `store` / `stock` tab access | Batch store scope for the certificate | `backend/app/modules/store/routes/batches.py:127`, `backend/app/modules/store/routes/batches.py:207` |
| Block or release a batch | Feature `store` / `adjustments` / `batch_status` / `edit` | The batch's store | `backend/app/modules/store/routes/batches.py:155` |
| Upload a mill TC | Feature `store` / `grn` / `mill_tc` / `create` | The batch's store | `backend/app/modules/store/routes/batches.py:180` |
| List serials, open a unit | `store` / `stock` tab plus feature `stock` / `serials` / `view` for the list | Store scope | `backend/app/modules/store/routes/serials.py:62` |
| Release or block a serial in Quality stock | Feature `store` / `grn` / `inspection` / `approve` | The unit's store | `backend/app/modules/store/routes/serials.py:135` |
| Create, edit, delete a bin | `store` / `bins` / `create`, `edit`, `delete` | The bin's store | `backend/app/modules/store/routes/bins.py:92`, `backend/app/modules/store/routes/bins.py:117`, `backend/app/modules/store/routes/bins.py:156` |
| List bins | Any module user | None | `backend/app/modules/store/routes/bins.py:77` |
| View bin stock | `store` / `stock` / `view` or `store` / `bins` / `view` | Store scope | `backend/app/modules/store/routes/bin_stock.py:26` |
| Create, edit, delete a store | `store` / `warehouses` / `create`, `edit`, tab access with Delete scope | See section 4 | `backend/app/modules/store/routes/locations.py:65` |

Bins have view, create, edit and delete actions in the matrix (`backend/app/core/permission_registry.py:193`). Stores are the tab `warehouses` with the same four actions (`backend/app/core/permission_registry.py:209`).

## 7. Approvals

There is no approval type for batches, serials, stores or bins. Release or block actions are permission-gated.

## 8. Links to other modules

| Module | What | Source |
|---|---|---|
| Procurement | GRN creates batches and serial records; vendor return and reversal update them | `backend/app/modules/p2p/routes/goods_receipts.py:911`, `backend/app/modules/p2p/routes/goods_receipts.py:916` |
| Quality | Inspection lots per heat carry the heat and TC reference; Quality decides serial units | `backend/app/modules/p2p/routes/goods_receipts.py:957`, `backend/app/modules/store/services/serials.py:171` |
| Job work | A processed batch-tracked item gets its own batch that carries the components' heat | `backend/app/modules/store/services/job_work.py:459` |
| Organization | Plants (branches) own the stores | `backend/app/modules/store/models/location.py:12` |
| Production, Maintenance, Hydraulic | Store references block store deletion | `backend/app/modules/store/routes/locations.py:144` |

## 9. Not built or switched off

- A Before PO receipt cannot take batch-tracked or serial-numbered items, so no batch or serial is created on that path (`backend/app/modules/store/routes/pre_po_receipts.py:221`).
- Stock by bin is shown on the Bins page. The standalone Bin Stock route only redirects (`frontend/src/app/dashboard/store/bin-stock/page.tsx:1`).
- The Stores screen lives under Settings and uses the original `locations` route (`frontend/src/components/store/StoreNav.tsx:60`).

## Open questions

- The store location comment in the route mentions that the store's manager "approves 'Other' returns" and may post manual stock entries (`backend/app/modules/store/routes/locations.py:21`). Manual stock entries no longer exist (see [stock-control.md](stock-control.md)). Checked the comment and the 410 routes. The owner should confirm the comment can be corrected.
