---
doc_id: ERP-MOD-STO-003
title: Store - Receipts (GRN, quality check, Before PO receipts, opening stock import)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Store team, Quality team, Procurement team, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, frontend/src/components/p2p/PoNo.tsx, backend/app/modules/p2p/routes/goods_receipts.py, backend/app/modules/p2p/grn_posting.py, backend/app/modules/p2p/pre_po.py, backend/app/modules/store/routes/pre_po_receipts.py, backend/app/modules/store/routes/stock_import.py, frontend/src/app/dashboard/store/grn/, frontend/src/app/dashboard/store/before-po/
---

# Store - Receipts

This document covers how goods enter a store: the goods receipt note (GRN) and its quality check, the Before PO receipt, and the opening stock import. The module overview is in [README.md](README.md). Generated references: [Store API](../../03-reference/api/store.md), [Procurement API](../../03-reference/api/p2p.md), [permissions](../../03-reference/permissions.md).

The GRN screens sit under Store, but the GRN API and tables belong to the Procurement code (`/api/v1/p2p/goods-receipts`). The Store navigation says so in a comment: the page is "not a link out to P2P" and uses the same goods-receipts API (`frontend/src/components/store/StoreNav.tsx:39`). This document describes the Store side and links to the Procurement behaviour where the two meet.

## 1. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| GRN & Quality check list | `/dashboard/store/grn` | Buckets for upcoming deliveries (approved POs), pending quality check, completed, and an All bucket; Gate Inward Register print. The Upcoming table shows PO Number (the Tally number first and the portal number small beneath it once Accounts have uploaded the Tally PO), PR Number, PO Date, Vendor, Unit, Project, Expected Delivery, Pending from Vendor and Status. The GRN buckets show the same PO Number cell. See section 6 | `frontend/src/app/dashboard/store/grn/page.tsx:36`, `frontend/src/app/dashboard/store/grn/page.tsx:40`, `frontend/src/app/dashboard/store/grn/page.tsx:154`, `frontend/src/app/dashboard/store/grn/page.tsx:209` |
| Record Goods Receipt | `/dashboard/store/grn/new` | Records a receipt against one purchase order | `frontend/src/app/dashboard/store/grn/new/page.tsx:94` |
| GRN detail | `/dashboard/store/grn/[id]` | Quality decision per line, Return to Vendor, Reverse GRN, delivery documents. The summary sentence and the single "PO Number" row under Order show the Tally number first with the portal number small beside it (one row; the earlier separate "Tally PO Number" row is gone) | `frontend/src/app/dashboard/store/grn/[id]/page.tsx:91`, `frontend/src/app/dashboard/store/grn/[id]/page.tsx:317`, `frontend/src/app/dashboard/store/grn/[id]/page.tsx:327` |
| Before PO list | `/dashboard/store/before-po` | Goods that arrived before their PO. The PO column shows the Tally number first and the portal number beneath it once the PO has been made and uploaded to Accounts; a PO typed by the store (not in the portal list) shows as typed. The search box ("Receipt no., vendor, PO, item...") matches the portal number, the Tally number and the typed number. The receipt detail panel shows the same number pair | `frontend/src/components/store/StoreNav.tsx:43`, `frontend/src/app/dashboard/store/before-po/page.tsx:66`, `frontend/src/app/dashboard/store/before-po/page.tsx:99`, `frontend/src/app/dashboard/store/before-po/page.tsx:126`, `frontend/src/components/store/BeforePOReceiptDetail.tsx:80` |
| Opening Stock Import | Dialog on `/dashboard/store/stock` | Loads opening stock from a file | `frontend/src/app/dashboard/store/stock/page.tsx:256` |

The "upcoming" bucket and the New Goods Receipt button show only for admins and for users with the Store or Purchase module (`frontend/src/app/dashboard/store/grn/page.tsx:56`, `frontend/src/app/dashboard/store/grn/page.tsx:57`). The New Goods Receipt button also needs `can('store', 'grn', 'create')` (`frontend/src/app/dashboard/store/grn/page.tsx:113`).

In the Upcoming table the PO number, PR number and vendor are plain text. Clicking a row, or its "Receive →" button, opens Record Goods Receipt for that PO. Both exist only when the user has `store` / `grn` / `create`; otherwise the row is not clickable (`frontend/src/app/dashboard/store/grn/page.tsx:94`, `frontend/src/app/dashboard/store/grn/page.tsx:151`, `frontend/src/app/dashboard/store/grn/page.tsx:179`). The Unit column shows the PO's delivery unit with the ship-to store beneath it; the Project column shows the project, the line projects, "Inhouse", or the charged-to text (`frontend/src/app/dashboard/store/grn/page.tsx:158`, `frontend/src/app/dashboard/store/grn/page.tsx:162`).

## 2. GRN workflow and statuses

### GRN header status

The GRN header status is `draft`, `completed` or `reversed` (`backend/app/modules/p2p/models/goods_receipt.py:51`, `frontend/src/app/dashboard/store/grn/page.tsx:28`). The screens label them "Pending quality check", "Completed" and "Reversed".

### GRN line quality status

A line starts as `pending` (`backend/app/modules/p2p/routes/goods_receipts.py:906`). The decided values are `passed`, `failed`, `partial` (`backend/app/modules/p2p/routes/goods_receipts.py:149`). A line that waits for a Quality inspection lot has the status `in_quality` (`backend/app/modules/p2p/routes/goods_receipts.py:965`).

### How a line is posted

Each stock line is posted by one of two paths. The line's quality check decides which. On the Record Goods Receipt screen every stock line has a "Quality check needed" tick, pre-ticked from the Item Master flag "Quality check on receipt" (`frontend/src/app/dashboard/store/grn/new/page.tsx:223`, `frontend/src/app/dashboard/store/grn/new/page.tsx:595`). The API field `quality_check` is optional: when it is empty the Item Master flag decides, as before (`backend/app/modules/p2p/schemas/goods_receipt.py:40`, `backend/app/modules/p2p/schemas/goods_receipt.py:41`; `backend/app/modules/p2p/routes/goods_receipts.py:950`). Without a quality check the line goes straight to Free stock and counts as accepted. With one it goes to Quality stock with an incoming inspection lot.

A ticked line needs the person who checks it: the screen shows "Who checks it? (any department)" and the line goes to Quality stock "and can be issued only after the check" (`frontend/src/app/dashboard/store/grn/new/page.tsx:599`, `frontend/src/app/dashboard/store/grn/new/page.tsx:603`). The inspector is stored as the lot's assignee (`backend/app/modules/p2p/routes/goods_receipts.py:951`, `backend/app/modules/p2p/routes/goods_receipts.py:962`). An asset line cannot be ticked: the screen does not offer the tick on asset lines and the API refuses it with 422 (`frontend/src/app/dashboard/store/grn/new/page.tsx:591`, `backend/app/modules/p2p/routes/goods_receipts.py:836`).

| Line type | Posting | Line `receipt_posting` | Source |
|---|---|---|---|
| Asset line (PO line category `asset`) | No store stock; Finance capitalises it. The line waits for the accept or reject decision on the GRN | `none` | `backend/app/modules/p2p/routes/goods_receipts.py:933`, `backend/app/modules/p2p/routes/goods_receipts.py:213` |
| Item with a quality check (ticked on the GRN line, or the Item Master flag when not asked) | Quality stock plus an incoming inspection lot, one lot per heat for batch items; line status `in_quality` | `lot` | `backend/app/modules/p2p/routes/goods_receipts.py:953` |
| Any other stock item (no quality check) | Full received quantity into Free stock as a `receipt` movement, line status `passed` | `free` | `backend/app/modules/p2p/grn_posting.py:75`, `backend/app/modules/p2p/grn_posting.py:91` |
| Older path (before 2026-11-03) | Into Quality stock, released or blocked at the GRN inspection | `quality` | `backend/app/modules/p2p/grn_posting.py:11`, `backend/app/modules/p2p/routes/goods_receipts.py:221` |

With weighted-average valuation on, the GRN posts stock at the PO rate (`unit_cost=_po_rate(it.po_item)`, cost source `po_rate` when the rate exists) (`backend/app/modules/p2p/routes/goods_receipts.py:239`). With the Store setting `valuation_enabled` off, the cost arguments are ignored and the movement is quantity-only (`backend/app/modules/store/services/stock_ledger.py:143`, `backend/app/modules/store/services/stock_ledger.py:146`).

When no line is `pending` or `in_quality`, the GRN becomes `completed` at once, the PO and PR receipt status roll up, and the requester is notified. The audit action `grn_completed_on_receipt` is written, and `inspected_by` stays empty (`backend/app/modules/p2p/routes/goods_receipts.py:983`, `backend/app/modules/p2p/routes/goods_receipts.py:994`). The roll-up sets the PO to `fulfilled` when the PO was closed by Accounts, even after a reversal or a return (`backend/app/modules/p2p/routes/goods_receipts.py:333`).

```mermaid
stateDiagram-v2
    [*] --> draft: record GRN (a line is pending or in_quality)
    [*] --> completed: record GRN (nothing left to decide)
    draft --> completed: inspection decided on every line
    draft --> reversed: reverse GRN
    completed --> reversed: reverse GRN
```

The transitions follow `backend/app/modules/p2p/routes/goods_receipts.py:883` (draft on create), `backend/app/modules/p2p/routes/goods_receipts.py:988` (completed on receipt), `backend/app/modules/p2p/routes/goods_receipts.py:1143` (completed after inspection) and `backend/app/modules/p2p/routes/goods_receipts.py:1335` (reversal).

### Inspection decision

`POST /p2p/goods-receipts/{id}/inspect` records accepted and rejected quantity per line.

- It needs `store` / `grn` / `inspection` / `approve`, and the store scope of the user (`backend/app/modules/p2p/routes/goods_receipts.py:1060`, `backend/app/modules/p2p/routes/goods_receipts.py:1066`).
- Accepted plus rejected must equal the received quantity. Passed must have no rejected quantity, Failed no accepted, Partial both (`backend/app/modules/p2p/routes/goods_receipts.py:1095`).
- A line already decided, or held in a Quality lot, cannot be inspected on the GRN (409). The lot's usage decision in Quality writes the split back (`backend/app/modules/p2p/routes/goods_receipts.py:1082`, `backend/app/modules/p2p/routes/goods_receipts.py:1185`).
- Accepted quantity goes to Free stock; rejected quantity goes to Blocked stock until it is returned to the vendor (`backend/app/modules/p2p/grn_posting.py:109`).
- The inspection is refused with the real reason, and rolled back as a whole, when the ledger refuses the posting (`backend/app/modules/p2p/routes/goods_receipts.py:254`).

### Reversal

`POST /p2p/goods-receipts/{id}/reverse` needs `store` / `grn` / `reverse` / `approve` and a reason (422 without one) (`backend/app/modules/p2p/routes/goods_receipts.py:1249`, `backend/app/modules/p2p/routes/goods_receipts.py:1255`). It is refused when the GRN went through a Quality inspection lot, when goods were returned to the vendor, or, for a `completed` GRN, when the vendor's invoiced quantity on the PO is larger than the quantity that would stay received after the reversal (409) (`backend/app/modules/p2p/routes/goods_receipts.py:1266`, `backend/app/modules/p2p/routes/goods_receipts.py:1270`, `backend/app/modules/p2p/routes/goods_receipts.py:1276`, `backend/app/modules/p2p/routes/goods_receipts.py:1281`). The detail screen shows the Reverse button only when no returns exist (`frontend/src/app/dashboard/store/grn/[id]/page.tsx:211`).

## 3. Before PO receipt

Goods that physically arrive before their PO exist are recorded as a Before PO receipt and go into stock at once. Procurement makes the PO later, and the PO's GRN settles the quantity instead of posting it again (`backend/app/modules/store/models/pre_po_receipt.py:15`, `backend/app/modules/p2p/routes/goods_receipts.py:866`).

Status values: `pending_po`, `po_created`, `closed`, `cancelled` (`backend/app/modules/store/models/pre_po_receipt.py:12`).

| Status | Meaning | Source |
|---|---|---|
| `pending_po` | Goods are in the store; Procurement has not made the PO | `backend/app/modules/store/models/pre_po_receipt.py:8` |
| `po_created` | Procurement made the draft PO from this receipt | `backend/app/modules/store/models/pre_po_receipt.py:9` |
| `closed` | The PO's goods were received through GRN in full | `backend/app/modules/store/models/pre_po_receipt.py:10` |
| `cancelled` | Withdrawn by Store with a reason while still `pending_po` | `backend/app/modules/store/models/pre_po_receipt.py:11`, `backend/app/modules/store/routes/pre_po_receipts.py:272` |

Each line posts like a GRN line: an item flagged "Quality check on receipt" goes to Quality stock with an inspection lot (line `receipt_posting` `quality`), every other item goes to Free stock as a `receipt` movement. With valuation on, the movement carries cost source `pre_po_rate` when a rate was typed; with valuation off it is quantity-only (`backend/app/modules/store/services/stock_ledger.py:143`; `backend/app/modules/p2p/pre_po.py:114`, `backend/app/modules/p2p/pre_po.py:144`, `backend/app/modules/p2p/pre_po.py:152`). Any refusal rolls the whole receipt back with the reason (`backend/app/modules/p2p/pre_po.py:107`).

### Rules on create

| Rule | Error text (start) | Source |
|---|---|---|
| Received date not in the future | "Received date ... is in the future ..." | `backend/app/modules/store/routes/pre_po_receipts.py:185` |
| Vendor from the master, or a typed name. A typed name reuses an existing vendor of the same name, otherwise creates an active vendor with the name only, for Procurement to complete | "Pick the vendor the goods came from, or type its name ..." | `backend/app/modules/store/routes/pre_po_receipts.py:95`, `backend/app/modules/store/routes/pre_po_receipts.py:187` |
| Vendor must be active (409) | "Vendor <name> is <status> in the vendor master ..." | `backend/app/modules/store/routes/pre_po_receipts.py:191` |
| A store person books into their own store only; an admin may pick any store; several stores require a pick; none is refused (403) | "No store is linked to you, so goods can't be booked. ..." | `backend/app/modules/store/routes/pre_po_receipts.py:71`, `backend/app/modules/store/routes/pre_po_receipts.py:85` |
| Each item on one line only | "<names> is on the receipt more than once ..." | `backend/app/modules/store/routes/pre_po_receipts.py:208` |
| Items from the Item Master, active | "Item(s) ... are not in the Item Master ..." | `backend/app/modules/store/routes/pre_po_receipts.py:211`, `backend/app/modules/store/routes/pre_po_receipts.py:215` |
| Batch-tracked and serial-numbered items cannot be booked on this receipt | "... is batch-tracked, and a Before-PO receipt can't capture its ..." | `backend/app/modules/store/routes/pre_po_receipts.py:221` |
| Challan and invoice dates not after the received date; a PO date needs a PO number | "The challan date is after the date the goods were received ..." | `backend/app/modules/store/routes/pre_po_receipts.py:228` |

The receipt number format is `BPO-[YEAR]-[NNNN]` (`backend/app/modules/p2p/pre_po.py:32`).

### Cancel and files

- Cancel needs a reason and is allowed only while `pending_po`. Goods it put into stock are taken back out first; the take-back is refused when part was issued, when a lot is undecided, or when a GRN already settled part of it (409) (`backend/app/modules/store/routes/pre_po_receipts.py:280`, `backend/app/modules/p2p/pre_po.py:182`).
- Cancelling also cancels the receipt's requisition when no PO exists yet (`backend/app/modules/store/routes/pre_po_receipts.py:290`).
- Attachment types: `invoice`, `challan`, `po`, `other` (`backend/app/modules/store/models/pre_po_receipt.py:90`). Files are locked once the receipt leaves `pending_po` and `po_created` (409). Only the uploader or an admin can remove a file (`backend/app/modules/store/routes/pre_po_receipts.py:338`, `backend/app/modules/store/routes/pre_po_receipts.py:343`).
- The name a vendor's bill gives an item is remembered per vendor, so the next bill fills the item by itself (`backend/app/modules/store/models/pre_po_receipt.py:113`, `backend/app/modules/store/routes/pre_po_receipts.py:132`).

## 4. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| List, open and print GRNs, list pending POs | Purchase or Store module, plus `store` / `grn` / `view` or `print` | Store users: stores of their plant. Purchase module users: all stores | `backend/app/modules/p2p/routes/goods_receipts.py:44`, `backend/app/modules/p2p/routes/goods_receipts.py:177` |
| Record a GRN, attach vendor documents | Purchase or Store module, plus `store` / `grn` / `create` | Same | `backend/app/modules/p2p/routes/goods_receipts.py:44` |
| Inspection decision | Feature `store` / `grn` / `inspection` / `approve` | Store scope | `backend/app/modules/p2p/routes/goods_receipts.py:1060` |
| Reverse a GRN | Feature `store` / `grn` / `reverse` / `approve` | Store scope | `backend/app/modules/p2p/routes/goods_receipts.py:1249` |
| Return to vendor | Feature `store` / `grn` / `return_to_vendor` / `create` (view for the list) | Plant of the GRN store | `backend/app/modules/p2p/routes/vendor_returns.py:179` |
| Upload a mill test certificate | Feature `store` / `grn` / `mill_tc` / `create` | Plant of the batch store | `backend/app/modules/store/routes/batches.py:180` |
| Before PO: list, open, files | `store` / `grn` tab plus feature `before_po` / `view` | Receipt scope: owner or plant of the holding store | `backend/app/modules/store/routes/pre_po_receipts.py:46`, `backend/app/modules/store/routes/pre_po_receipts.py:163` |
| Before PO: record, cancel, attach | `store` / `grn` / `create` plus feature `before_po` / `create` | Same | `backend/app/modules/store/routes/pre_po_receipts.py:181` |
| Opening Stock Import | `store` / `adjustments` / `create` | Stores of the user's plants | `backend/app/modules/store/routes/stock_import.py:64`, `backend/app/modules/store/routes/stock_import.py:102` |

The GRN tab actions are view, create, edit, delete, approve, reject, export and print (`backend/app/core/permission_registry.py:196`). The features under GRN are registered in `backend/app/core/features/store.py:86`. Rate fields on Before PO lines are blanked for users without the `stock_values` feature (`backend/app/modules/store/routes/pre_po_receipts.py:55`).

## 5. Approvals

Neither the GRN nor the Before PO receipt has an approval type. The accept or reject decision is a permission-gated action, not an approval workflow (`backend/app/modules/p2p/routes/goods_receipts.py:1005`). The PO approval is a precondition: goods are refused against a PO that has not completed its approval, or that Accounts uploaded and whose purchaser has not yet clicked "Move to GRN" (`backend/app/modules/p2p/routes/goods_receipts.py:81`, `backend/app/modules/p2p/routes/goods_receipts.py:87`). The Move to GRN action is done by the PO's purchaser, or the Purchase head or an admin when the purchaser is away, not by Accounts (`backend/app/modules/p2p/po_desk.py:339`, `backend/app/modules/p2p/po_desk.py:347`). The same gate applies to the Upcoming list: a PO Accounts uploaded appears there only after Move to GRN, and a closed PO never appears (`backend/app/modules/p2p/routes/goods_receipts.py:466`, `backend/app/modules/p2p/routes/goods_receipts.py:467`).

## 6. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| GRN | `GRN-[YEAR]-[NNNN]` | `backend/app/modules/p2p/service.py:76` |
| Before PO receipt | `BPO-[YEAR]-[NNNN]` | `backend/app/modules/p2p/pre_po.py:32` |
| Return to vendor | `RTV-[YEAR]-[NNNN]` | `backend/app/modules/p2p/service.py:90` |
| Gate Inward Register (F/STR/02) | Excel in the owner's layout; one row per received line, with Before PO receipt lines; range at most 366 days | `backend/app/modules/store/services/iso_registers.py:14`, `backend/app/modules/store/services/iso_registers.py:46` |

The Record Goods Receipt screen lists a PO's "Expected delivery" (the PO's expected delivery, else the latest line delivery date, else "Not set on the PO") and, for the requisition, "Requested by", "Project", "Deliver to" and "Required by"; Purpose and Charged to are not repeated there (`frontend/src/app/dashboard/store/grn/new/page.tsx:372`, `frontend/src/app/dashboard/store/grn/new/page.tsx:375`, `frontend/src/app/dashboard/store/grn/new/page.tsx:382`). The PO picker label shows the Tally number first when there is one, for example "1234 (PO-2026-0015) — Vendor"; the picker searches by PO, vendor, PR number or requester (`frontend/src/app/dashboard/store/grn/new/page.tsx:365`, `frontend/src/app/dashboard/store/grn/new/page.tsx:366`).

### PO number on Store screens (from 2026-12-07)

Once Accounts have uploaded the Tally PO, its number is the number people use. Every Store screen that names a purchase order shows the Tally number first and the portal number (`PO-[YEAR]-[NNNN]`) small beside or beneath it. Before the upload only the portal number shows. The Tally number is the PO's `external_ref`. The customer's PO number on the sales side is a different document and is not touched (`backend/app/modules/p2p/po_ref.py:3`, `backend/app/modules/p2p/po_ref.py:13`, `frontend/src/components/p2p/PoNo.tsx:24`).

| Rule | Source |
|---|---|
| API contract: next to every key that carries a PO's portal number under a name containing `po_number`, the response carries the Tally number under the same name with `tally_po_number` in its place (`latest_po_number` becomes `latest_tally_po_number`); the value is null when there is none | `backend/app/modules/p2p/po_ref.py:8` |
| GRN list and detail, and the Upcoming list, carry `tally_po_number` | `backend/app/modules/p2p/routes/goods_receipts.py:262`, `backend/app/modules/p2p/routes/goods_receipts.py:528`, `backend/app/modules/p2p/schemas/goods_receipt.py:171` |
| Before PO receipt responses carry `tally_po_number` beside `po_number` | `backend/app/modules/p2p/pre_po.py:371`, `backend/app/modules/store/schemas/pre_po_receipt.py:101` |
| Vendor return responses carry `tally_po_number` | `backend/app/modules/p2p/routes/vendor_returns.py:51` |
| One component renders the pair: `PoNo` shows the Tally number first, `stacked` puts the portal number on a second line in narrow table cells; `poLabel` gives the one-line text "1234 (PO-2026-0015)" for pickers, titles and messages; `poDisplay` gives the Tally number, else the portal number | `frontend/src/components/p2p/PoNo.tsx:13`, `frontend/src/components/p2p/PoNo.tsx:20`, `frontend/src/components/p2p/PoNo.tsx:25` |
| Backend text helpers for mails, messages and registers: `po_display` (the one number: Tally first, else portal), `po_label` ("1234 (PO-2026-0015)"), `po_phrase` ("Tally PO 1234 (PO-2026-0015)" or "PO PO-2026-0015" in sentences), `label_from` (the same label from two plain values) and `file_safe` (file names use the Tally number when there is one) | `backend/app/modules/p2p/po_ref.py:29`, `backend/app/modules/p2p/po_ref.py:36`, `backend/app/modules/p2p/po_ref.py:46`, `backend/app/modules/p2p/po_ref.py:56`, `backend/app/modules/p2p/po_ref.py:62` |

The PO search in Procurement matches the Tally number as well as the portal number (`backend/app/modules/p2p/routes/purchase_orders.py:77`, `backend/app/modules/p2p/routes/purchase_orders.py:80`); see [purchase-orders.md](../p2p/purchase-orders.md). The GRN list has no search box. Other Store places that show the pair are the Gate Inward Register remarks (section 6 of [settings-and-registers.md](settings-and-registers.md)), the job-work PO line picker ([job-work.md](job-work.md)), the Reorder "on order" documents ([stock-control.md](stock-control.md)) and the vendor table on the Item Master ([item-master.md](item-master.md)).

GRN attachment types are `invoice`, `challan`, `other` (`backend/app/modules/p2p/models/goods_receipt.py:172`).

## 7. Validations and errors (GRN)

| Rule | Error text (start) | Source |
|---|---|---|
| The PO must exist, and not be closed by Accounts | "PO <number> was closed by ..." | `backend/app/modules/p2p/routes/goods_receipts.py:765` |
| A PO Accounts uploaded must have been moved to the store (409) | "PO '<number>' is approved but not sent to the store yet - ask its purchaser (<name>) to click 'Move to GRN' on the PO ..." | `backend/app/modules/p2p/routes/goods_receipts.py:73`, `backend/app/modules/p2p/routes/goods_receipts.py:790` |
| A line ticked for a quality check needs an active person to check it (422) | "'<name>' is ticked for a quality check - pick the person who checks it (any department), or untick the quality check." | `backend/app/modules/p2p/routes/goods_receipts.py:829`, `backend/app/modules/p2p/routes/goods_receipts.py:833` |
| An asset line cannot be ticked for a quality check (422) | "'<name>' is an asset line - it is accepted or rejected on the GRN itself, not in a quality inspection lot. Untick the quality check for it." | `backend/app/modules/p2p/routes/goods_receipts.py:836` |
| A store is required | "Pick the store the goods were received into ..." | `backend/app/modules/p2p/routes/goods_receipts.py:774` |
| The store must be active | "Store '<name>' is inactive, so goods can't be received into it ..." | `backend/app/modules/p2p/routes/goods_receipts.py:785` |
| PO status must be `issued`, `acknowledged` or `partially_fulfilled` | "Cannot record a receipt against a PO with status '<status>'" | `backend/app/modules/p2p/routes/goods_receipts.py:56`, `backend/app/modules/p2p/routes/goods_receipts.py:787` |
| At least one item | "At least one item is required" | `backend/app/modules/p2p/routes/goods_receipts.py:792` |
| Received date not in the future, not before the PO date | "Received date ... is in the future ..." | `backend/app/modules/p2p/routes/goods_receipts.py:801`, `backend/app/modules/p2p/routes/goods_receipts.py:803` |
| Every line needs an Item Master item | "'<name>' has no item code yet ..." | `backend/app/modules/p2p/routes/goods_receipts.py:824` |
| A service line is not received into stock | "'<name>' is a service line ..." | `backend/app/modules/p2p/routes/goods_receipts.py:841` |
| Received quantity above zero (422) | "Received quantity for '<name>' must be greater than zero" | `backend/app/modules/p2p/routes/goods_receipts.py:847` |
| Received quantity within what is still outstanding on the PO (409) | "Received quantity for '<name>' exceeds what's still outstanding on the PO ..." | `backend/app/modules/p2p/routes/goods_receipts.py:857` |
| Batch-tracked lines need heat numbers whose quantities add up | "'<name>' is batch-tracked — enter the vendor's heat / batch number(s) ..." | `backend/app/modules/store/services/batches.py:62`, `backend/app/modules/store/services/batches.py:82` |
| Serial-numbered lines need one serial per unit | "'<name>' is serial-numbered — enter the <n> serial number(s) ..." | `backend/app/modules/store/services/serials.py:61` |
| Every line decided before the GRN completes | "Every line item must be inspected before the goods receipt can be completed ..." | `backend/app/modules/p2p/routes/goods_receipts.py:1128` |
| A completed GRN cannot be inspected again | "This goods receipt has already been completed" | `backend/app/modules/p2p/routes/goods_receipts.py:1070` |
| Files cannot be added to a reversed GRN | "<number> was reversed, so files can't be added to it ..." | `backend/app/modules/p2p/routes/goods_receipts.py:675` |
| Stock cannot move in a closed period or while the item is under a physical count | See the posting rules in [stock-control.md](stock-control.md) | `backend/app/modules/store/services/stock_ledger.py:155` |

The Record Goods Receipt screen repeats the main rules before it calls the API: pick a PO and a store, a received quantity on at least one line, serial and heat counts that match, and an invoice date when an invoice number is given (`frontend/src/app/dashboard/store/grn/new/page.tsx:210`, `frontend/src/app/dashboard/store/grn/new/page.tsx:236`, `frontend/src/app/dashboard/store/grn/new/page.tsx:241`, `frontend/src/app/dashboard/store/grn/new/page.tsx:238`).

## 8. Return to vendor

A return to vendor posts when saved: stock leaves the store at once, the PO opens again for the quantity, and a pending debit note is raised for the part the vendor already invoiced. The decision to return is a Store action on a GRN (`backend/app/modules/p2p/models/vendor_return.py:27`, `backend/app/modules/p2p/routes/vendor_returns.py:86`).

| Rule | Source |
|---|---|
| Reasons: `quality_rejection` (Rejected in inspection), `damaged`, `wrong_item`, `excess`, `other`. Reason `other` needs remarks (422) | `backend/app/modules/p2p/models/vendor_return.py:9`, `backend/app/modules/p2p/routes/vendor_returns.py:183` |
| Return sources per line: `accepted` or `rejected` | `backend/app/modules/p2p/models/vendor_return.py:24` |
| Nothing can be returned from a reversed GRN; the return date cannot be in the future or before the goods were received | `backend/app/modules/p2p/routes/vendor_returns.py:189`, `backend/app/modules/p2p/routes/vendor_returns.py:195` |
| A line can be returned only after its accept or reject decision, and only up to what is left | `backend/app/modules/p2p/routes/vendor_returns.py:217`, `backend/app/modules/p2p/routes/vendor_returns.py:222` |
| Material rejected by a Quality lot goes back through the NCR "Return to vendor" disposition, not here | `backend/app/modules/p2p/routes/vendor_returns.py:228` |
| The debit note never blocks the return; when none can be raised, the reason is kept on the return for Finance | `backend/app/modules/p2p/routes/vendor_returns.py:86` |

## 9. Opening stock import

Opening Stock Import loads the stock on the shelves at go-live, or when a store is added. It is the only way to add stock without a document.

| Topic | Behaviour | Source |
|---|---|---|
| Access | `store` / `adjustments` / `create`, not admin-only | `backend/app/modules/store/routes/stock_import.py:33`, `backend/app/modules/store/routes/stock_import.py:64` |
| Columns | `item_code`, `warehouse`, `quantity`, `rate`, `batch_number`, `reference_number`, `transaction_date`, `remarks`; required: `item_code`, `warehouse`, `quantity`, `reference_number`, `remarks` | `backend/app/modules/store/routes/stock_import.py:40`, `backend/app/modules/store/routes/stock_import.py:92` |
| File | CSV or Excel, at most 5000 rows | `backend/app/modules/store/routes/stock_import.py:41`, `backend/app/modules/store/routes/stock_import.py:90` |
| Posting | One `manual_in` movement per row with entry type `opening_stock`, reference type `opening_stock`, cost source `opening` when a rate is given | `backend/app/modules/store/routes/stock_import.py:146` |
| All or nothing | When any row has a problem nothing is posted and every problem returns with its row number | `backend/app/modules/store/routes/stock_import.py:156` |
| Row rules | Item in the Item Master; store by code or name within the user's stores; quantity above zero; rate not negative; reference and remark required; date not in the future | `backend/app/modules/store/routes/stock_import.py:113`, `backend/app/modules/store/routes/stock_import.py:120`, `backend/app/modules/store/routes/stock_import.py:127`, `backend/app/modules/store/routes/stock_import.py:137`, `backend/app/modules/store/routes/stock_import.py:143` |

Free-form stock entry is removed. `POST /store/stock/entries` and `POST /store/stock/transactions` return 410 (`backend/app/modules/store/routes/stock_entries.py:158`, `backend/app/modules/store/routes/stock.py:283`). Old entries stay readable and take attachments (`backend/app/modules/store/routes/stock_entries.py:141`, `backend/app/modules/store/routes/stock_entries.py:165`).

## 10. Links to other modules

| Module | What | Source |
|---|---|---|
| Procurement | The PO, PR and vendor behind a GRN; PO and PR status roll-up; requester notification; a PO Accounts uploaded reaches the store when its purchaser clicks Move to GRN; Accounts are told of the vendor invoice on a GRN | `backend/app/modules/p2p/routes/goods_receipts.py:308`, `backend/app/modules/p2p/routes/goods_receipts.py:73` |
| Quality | Incoming inspection lots for items flagged on the Item Master; first article lots; NCR returns | `backend/app/modules/p2p/routes/goods_receipts.py:953`, `backend/app/modules/p2p/pre_po.py:133` |
| Finance | Asset lines capitalised under Finance; debit note on a vendor return; posting period lock | `backend/app/modules/p2p/routes/goods_receipts.py:933`, `backend/app/modules/p2p/routes/vendor_returns.py:86`, `backend/app/modules/store/services/posting_period.py:23` |
| Projects | Bought-out material of a project PO line is held for the project when it reaches Free stock | `backend/app/modules/store/services/project_stock.py:542` |
| Batches and serials | A batch-tracked line creates one batch per heat; a serial line creates one serial record per unit | `backend/app/modules/p2p/routes/goods_receipts.py:911`, `backend/app/modules/p2p/routes/goods_receipts.py:916` |

A recorded GRN also notifies the person who created the PO (notification type `p2p_grn_recorded`; the title says "Short Supply" when less than ordered arrived), and writes the audit actions `grn_recorded` and, for a short receipt, `grn_short_receipt` on the requisition (`backend/app/modules/p2p/routes/goods_receipts.py:999`, `backend/app/modules/p2p/routes/goods_receipts.py:1010`, `backend/app/modules/p2p/routes/goods_receipts.py:1019`).

Notifications raised by a receipt: the event `grn_awaiting_inspection` when asset lines wait for a decision, and `grn_inspected` after the decision (`backend/app/modules/p2p/routes/goods_receipts.py:1028`, `backend/app/modules/p2p/routes/goods_receipts.py:1168`). See [notification-events.md](../../03-reference/notification-events.md).

Accounts hear about the vendor invoice on a GRN through the notification type `p2p_grn_invoice_for_accounts`. It is sent to the Accounts users of Procurement settings: when an invoice is uploaded on the GRN (the text says whether the GRN is complete or still in quality check), and, for an invoice uploaded earlier, when the GRN completes. It carries numbers, vendor and status only, no prices (`backend/app/modules/p2p/routes/goods_receipts.py:388`, `backend/app/modules/p2p/routes/goods_receipts.py:411`, `backend/app/modules/p2p/routes/goods_receipts.py:688`, `backend/app/modules/p2p/routes/goods_receipts.py:1156`, `backend/app/modules/p2p/routes/goods_receipts.py:1230`).

## 11. Not built or switched off

- A Before PO receipt cannot take batch-tracked or serial-numbered items (`backend/app/modules/store/routes/pre_po_receipts.py:221`).
- A GRN cannot add batches or serials for goods that came in on a Before PO receipt without them (`backend/app/modules/p2p/routes/goods_receipts.py:872`).
- Service lines are not received on a GRN (`backend/app/modules/p2p/routes/goods_receipts.py:841`).
- The pre-2026-11-03 receipt path `quality` remains for old lines (`backend/app/modules/p2p/grn_posting.py:11`).

## Open questions

- The GRN list and create actions use the permission `store` / `grn` actions through `_grn_tab`, but the inspection and reversal endpoints use `_grn_tab("view")` plus an in-handler feature check (`backend/app/modules/p2p/routes/goods_receipts.py:1050`, `backend/app/modules/p2p/routes/goods_receipts.py:1241`). Checked whether a user with the feature tick but no GRN view tick can act. The route dependency requires the view action first, so the feature tick alone does not open the endpoint. The owner should confirm this is the intended rule.
