---
doc_id: ERP-MOD-STO-006
title: Store - Stock control (stock views, ledger, adjustments, physical counts, reservations, reorder, valuation)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Store team, store managers, Finance team, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, backend/app/modules/store/routes/stock.py, backend/app/modules/store/services/stock_ledger.py, backend/app/modules/store/services/valuation.py, backend/app/modules/store/routes/stock_adjustments.py, backend/app/modules/store/routes/physical_counts.py, backend/app/modules/store/routes/stock_reservations.py, backend/app/modules/store/services/reorder.py, frontend/src/app/dashboard/store/
---

# Store - Stock control

This document covers how stock is held and changed: the stock ledger and balances, the stock and movement screens, adjustments, physical counts, quarantine clearing, reservations, reorder planning and valuation. The module overview is in [README.md](README.md). Generated references: [Store API](../../03-reference/api/store.md), [Store database](../../03-reference/database/store.md), [permissions](../../03-reference/permissions.md).

## 1. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Stock | `/dashboard/store/stock` | Views: Store Overview, Item x Store, All Balances, Stock on Date; Export; Opening Stock Import; Clear Quarantine | `frontend/src/app/dashboard/store/stock/page.tsx:298` |
| Movements | `/dashboard/store/movements` | Ledger list with tabs All, Receipts, Issues; filters; export | `frontend/src/app/dashboard/store/movements/page.tsx:76` |
| Adjustments | `/dashboard/store/adjustments` | Stock adjustments and their approval | `frontend/src/app/dashboard/store/adjustments/page.tsx:24` |
| New adjustment | `/dashboard/store/adjustments/new` | Count entry with a named approver | `frontend/src/app/dashboard/store/adjustments/new/page.tsx:108` |
| Adjustment detail | `/dashboard/store/adjustments/[id]` | Approve and Reject | `frontend/src/app/dashboard/store/adjustments/[id]/page.tsx:135` |
| Physical Count | `/dashboard/store/cycle-count` | Counts list and start | `frontend/src/app/dashboard/store/cycle-count/page.tsx:23` |
| Count detail | `/dashboard/store/cycle-count/[id]` | Enter counts, add items, submit, cancel | `frontend/src/app/dashboard/store/cycle-count/[id]/page.tsx:36` |
| Reservations | `/dashboard/store/reservations` | Reserve stock; cancel or fulfil a reservation | `frontend/src/app/dashboard/store/reservations/page.tsx:245` |
| Reorder | `/dashboard/store/reorder` | Items at or below the reorder point; raise a purchase requisition | `frontend/src/app/dashboard/store/reorder/page.tsx:38` |

The Stock page shows a "Transfers In Transit" count tile from the transfer list (`frontend/src/app/dashboard/store/stock/page.tsx:339`). The Physical Count and Reorder pages are features of tabs, not tabs of their own (`frontend/src/components/store/StoreNav.tsx:32`, `frontend/src/components/store/StoreNav.tsx:33`).

## 2. The stock ledger and balances

Every stock change is one append-only row in `store_stock_transactions`. The quantity is always positive, and the movement type decides the direction (`backend/app/modules/store/models/stock_transaction.py:9`). The running balance per item and store is kept in `store_stock_balances` by the same posting call, and no other code path should change it (`backend/app/modules/store/services/stock_ledger.py:117`).

### Stock types

| Bucket | Column | Meaning | Source |
|---|---|---|---|
| Free | `on_hand_qty` | Usable stock. The only bucket that issue, transfer, reservation and dispatch draw on. Reserved stock is inside this figure; available = on hand minus reserved | `backend/app/modules/store/models/stock_balance.py:21`, `backend/app/modules/store/models/stock_balance.py:27` |
| Quality | `quality_qty` | Received and waiting for an inspection lot decision | `backend/app/modules/store/models/stock_balance.py:34` |
| Blocked (quarantine) | `quarantine_qty` | Rejected or damaged, waiting for an NCR disposition or a clearing | `backend/app/modules/store/models/stock_balance.py:33` |
| With vendor | `vendor_qty` | Sent out on a job work challan; still owned, never issuable | `backend/app/modules/store/models/stock_balance.py:38` |

### Movement types

The types are `receipt`, `issue`, `return_in`, `return_out`, `transfer_in`, `transfer_out`, `adjustment_in`, `adjustment_out`, `damage`, `manual_in`, `manual_out`, `quarantine_in`, `quarantine_out`, `quality_in`, `quality_release`, `quality_block`, `blocked_release`, `blocked_to_quality`, `free_block`, `quality_hold`, `jobwork_out`, `jobwork_in`, `jobwork_to_quality`, `jobwork_to_blocked`, `jobwork_consume` (`backend/app/modules/store/models/stock_transaction.py:14`). The stock bucket each type touches is in `STORE_STOCK_TYPE_EFFECT` (`backend/app/modules/store/models/stock_transaction.py:48`). The accepted source document kinds are in `STORE_STOCK_TXN_REFERENCE_TYPES` (`backend/app/modules/store/models/stock_transaction.py:67`).

`manual_in` and `manual_out` remain valid types in the ledger, but no screen posts a free-form entry any more (see section 9).

### Posting rules

`post_stock_transaction` refuses a movement when any of these hold:

| Rule | Error text (start) | Source |
|---|---|---|
| Quantity not a finite number above zero | "Stock transaction quantity must be a finite number greater than zero" | `backend/app/modules/store/services/stock_ledger.py:154` |
| The date is inside a period closed in Finance, or a closed or locked financial year | "Stock can't be moved on <date>: ..." and "Period <month> is closed in Finance › Period Close ..." | `backend/app/modules/store/services/posting_period.py:23`, `backend/app/modules/store/services/stock_ledger.py:156` |
| An inbound movement into an inactive store | "Store '<name>' is inactive, so stock can't be received into it ..." | `backend/app/modules/store/services/stock_ledger.py:178` |
| The item is under an open physical count (status `counting`) at that store | "... is being physically counted (<count>) — its stock movements are on hold ..." | `backend/app/modules/store/services/stock_ledger.py:188` |
| Not enough free stock, after reservations for reservation-aware types | "Not enough stock of ... — <n> on hand, <n> reserved ..." The text adds how much is in Quality or Blocked stock | `backend/app/modules/store/services/stock_ledger.py:236`, `backend/app/modules/store/services/stock_ledger.py:240` |
| A stock-type move from a bucket that does not hold the quantity | "Only <n> of ... is in <bucket> stock ..." | `backend/app/modules/store/services/stock_ledger.py:217` |
| A quarantine-out above what is quarantined | "Only <n> of ... is in quarantine, <n> requested" | `backend/app/modules/store/services/stock_ledger.py:231` |
| An unknown type | "Unknown stock transaction type '<type>'" | `backend/app/modules/store/services/stock_ledger.py:247` |

Reservation changes use `adjust_reserved_qty`. A reservation above the available quantity is refused with "Insufficient available stock to reserve ...", and a release above the reserved quantity with "Cannot release ..." (`backend/app/modules/store/services/stock_ledger.py:324`, `backend/app/modules/store/services/stock_ledger.py:334`, `backend/app/modules/store/services/stock_ledger.py:337`).

Hooks: other modules can register pre-posting and post-posting hooks. The Store registers project holds this way (`backend/app/modules/store/services/stock_ledger.py:65`, `backend/app/modules/store/services/stock_ledger.py:70`, `backend/app/modules/store/order_project_links.py:1`). After a posting the code raises the notification events `stock_below_reorder` and `stock_blocked` when the balance crosses the threshold (`backend/app/modules/store/services/stock_ledger.py:283`, `backend/app/core/events/store.py:56`, `backend/app/core/events/store.py:60`).

### Who writes to the ledger

Store documents (issue, return, transfer, adjustment, job work, opening stock import, quarantine clear) call the posting function directly. Other modules also post to it:

| Module | Source |
|---|---|
| Procurement (GRN, Before PO receipt, vendor return, issue from stock) | `backend/app/modules/p2p/routes/goods_receipts.py:200`, `backend/app/modules/p2p/pre_po.py:147`, `backend/app/modules/p2p/routes/vendor_returns.py:269`, `backend/app/modules/p2p/routes/p2p_requests.py:1967` |
| Quality (inspection lots, NCR dispositions) | `backend/app/modules/quality/services/lots.py:65`, `backend/app/modules/quality/services/ncr.py:54` |
| Production (work order issue and output) | `backend/app/modules/production/routes/work_orders.py:730`, `backend/app/modules/production/routes/work_orders.py:802` |
| Maintenance (work order spares) | `backend/app/modules/maintenance/routes/work_orders.py:726` |
| ERP (service request spares) | `backend/app/modules/erp/spares.py:153` |

## 3. Stock and movement screens

### Stock page

- Stock lists come from `GET /store/stock/balances`. The endpoint is a cross-module lookup that any module user can read. It returns only the stores in the user's store scope. Rows carry item code, name, unit, store, on hand, reserved, available and quarantine (`backend/app/modules/store/routes/stock.py:109`, `backend/app/modules/store/routes/stock.py:115`).
- The page offers four views: `overview`, `matrix`, `balances`, `asof`. The Stock on Date view shows only with the `as_of` feature (`frontend/src/app/dashboard/store/stock/page.tsx:297`, `frontend/src/app/dashboard/store/stock/page.tsx:46`).
- An item counts as "at or below reorder" when its available quantity is at or below the item's reorder level, and the level is above zero (`frontend/src/app/dashboard/store/stock/page.tsx:108`).
- Export: an Excel file with two sheets, Balances and Movements, using the page filters. The Movements sheet is limited to 50,000 rows (`backend/app/modules/store/routes/stock_import.py:189`, `backend/app/modules/store/routes/stock_import.py:230`).
- The balance export holds on hand, reserved, available and quarantine columns, and no Quality or With-vendor column (`backend/app/modules/store/routes/stock_import.py:212`).

### Movements page

- `GET /store/stock/transactions` takes the filters item, store, movement type (one or several), date range, reference type and number, user, vendor, bin and batch. A `limit` of 1 to 5000 (default 500) and a `skip` offset page the result (`backend/app/modules/store/routes/stock.py:180`, `backend/app/modules/store/routes/stock.py:194`). The row set is restricted by the store data scope (`backend/app/modules/store/routes/stock.py:139`).
- An unknown movement type returns 422 "Unknown movement type ..."; a from-date after the to-date returns 422 (`backend/app/modules/store/routes/stock.py:151`, `backend/app/modules/store/routes/stock.py:155`).
- Export to Excel is refused above 50,000 matching rows (422) (`backend/app/modules/store/routes/stock.py:247`).
- Unit cost, value and value-after columns are blanked for users without the `stock_values` feature (`backend/app/modules/store/routes/stock.py:176`).
- A movement links back to its source document through the reference type and number (`backend/app/modules/store/routes/stock.py:58`).

### Stock on a date

The report rebuilds opening, receipts, issues and closing per item and store from the ledger, never from today's balances. The closing quantity counts all four buckets, and the rate is the item's weighted average after the last valued ledger row on or before the date (`backend/app/modules/store/services/stock_asof.py:1`, `backend/app/modules/store/services/stock_asof.py:27`). It needs the feature `store` / `stock` / `as_of` / `view`, export needs `export` (`backend/app/modules/store/routes/stock.py:375`, `backend/app/modules/store/routes/stock.py:387`). When valuation is off, the report has quantities only (`backend/app/modules/store/services/stock_asof.py:133`).

## 4. Stock adjustments

An adjustment corrects stock at one store after a count. Nothing is posted until an approver approves it.

Status values: `pending_approval`, `approved`, `rejected`, `cancelled` (`backend/app/modules/store/models/stock_adjustment.py:10`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `pending_approval` | Save. The book quantity is read from the live free balance on the server, and the difference is stored per line | `backend/app/modules/store/routes/stock_adjustments.py:277`, `backend/app/modules/store/routes/stock_adjustments.py:287` |
| `pending_approval` | `approved` | The approver approves. The stored difference is posted as `adjustment_in` or `adjustment_out` per line | `backend/app/modules/store/routes/stock_adjustments.py:62`, `backend/app/modules/store/routes/stock_adjustments.py:33` |
| `pending_approval` | `rejected` | Reject, with a reason (400 without one), or returned for changes | `backend/app/modules/store/routes/stock_adjustments.py:352`, `backend/app/modules/store/routes/stock_adjustments.py:360` |
| `pending_approval` | `cancelled` | The approval request is cancelled | `backend/app/modules/store/routes/stock_adjustments.py:62` |

The adjustment applies the stored difference, not a re-derived one. Receipts and issues since the count are real movements and are not wiped out (`backend/app/modules/store/routes/stock_adjustments.py:34`).

### Create rules

| Rule | Error text (start) | Source |
|---|---|---|
| At least one line | "At least one item is required" | `backend/app/modules/store/routes/stock_adjustments.py:235` |
| Date not in the future | "Adjustment date ... is in the future ..." | `backend/app/modules/store/routes/stock_adjustments.py:237` |
| An approver other than the creator, active, with Store access, holding `store` / `adjustments` / `approve`, and allowed by the creator's role Assign-to rule | "You can't approve your own stock adjustment — pick a different approver." | `backend/app/modules/store/routes/stock_adjustments.py:243`, `backend/app/modules/store/routes/stock_adjustments.py:248`, `backend/app/modules/store/routes/stock_adjustments.py:251` |
| An item once only | "'<name>' is listed more than once ..." | `backend/app/modules/store/routes/stock_adjustments.py:262` |
| Actual quantity not negative | "Actual quantity for '<name>' cannot be negative" | `backend/app/modules/store/routes/stock_adjustments.py:267` |
| Stock cannot move (closed period, count in progress, stock) | "Adjustment ... can't be posted: ... Recount or fix the stock first, then approve it again." | `backend/app/modules/store/routes/stock_adjustments.py:72` |

The approver list shows only users who hold the Approve tick (`backend/app/modules/store/services/approvals.py:108`, `backend/app/modules/store/services/approvals.py:117`). The screen filters the list by the role's Assign-to rule and removes the creator (`frontend/src/app/dashboard/store/adjustments/new/page.tsx:174`). Admin status does not allow a user to decide an adjustment that is named on someone else (`backend/app/modules/store/routes/stock_adjustments.py:154`).

### Approval

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Stock adjustment | `store.stock_adjustment` | The Store manager named on the adjustment (`approver_id` in the context). Never the creator (four-eyes). Workflows are off by default, and an off workflow approves at once | `backend/app/modules/store/services/approvals.py:101`, `backend/app/modules/store/routes/stock_adjustments.py:106`, `backend/app/modules/organization/services/approval_engine.py:52` |

Events: `adjustment_submitted` to holders of `store:adjustments:approve`, `adjustment_decided` to holders of `store:adjustments:view` (`backend/app/core/events/store.py:8`, `backend/app/modules/store/routes/stock_adjustments.py:86`).

## 5. Physical counts

A physical count freezes the counted items at a store while people count. The differences go for approval as one stock adjustment.

Status values: `counting`, `submitted`, `posted`, `cancelled`. Only `counting` freezes stock (`backend/app/modules/store/models/physical_count.py:17`, `backend/app/modules/store/models/physical_count.py:18`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `counting` | Start a count. Book quantity of Free stock is snapshotted per line | `backend/app/modules/store/routes/physical_counts.py:110`, `backend/app/modules/store/routes/physical_counts.py:152` |
| `counting` | `posted` | Submit with no differences | `backend/app/modules/store/routes/physical_counts.py:255` |
| `counting` | `submitted` | Submit with differences. One adjustment is raised for the approver | `backend/app/modules/store/routes/physical_counts.py:285` |
| `submitted` | `posted` | The adjustment is approved | `backend/app/modules/store/routes/stock_adjustments.py:101` |
| `submitted` | `counting` | The adjustment is rejected, returned or cancelled; the count returns for a recount | `backend/app/modules/store/routes/stock_adjustments.py:103` |
| `counting` | `cancelled` | Cancel, with a reason. The freeze is lifted and nothing posts | `backend/app/modules/store/routes/physical_counts.py:309`, `backend/app/modules/store/routes/physical_counts.py:315` |

```mermaid
stateDiagram-v2
    [*] --> counting: start count
    counting --> posted: submit, no differences
    counting --> submitted: submit, differences
    counting --> cancelled: cancel with reason
    submitted --> posted: adjustment approved
    submitted --> counting: adjustment rejected, returned or cancelled
```

Rules:

- A count covers chosen items, a category, or all stocked items at one store, or one bin (`backend/app/modules/store/routes/physical_counts.py:119`, `backend/app/modules/store/routes/physical_counts.py:162`). A count with nothing to count is refused. An item already on an open count (`counting` or `submitted`) at the store is refused (409) (`backend/app/modules/store/routes/physical_counts.py:37`, `backend/app/modules/store/routes/physical_counts.py:139`, `backend/app/modules/store/routes/physical_counts.py:145`).
- A count is blind by default. Counters do not see book stock until submission, unless the user holds `store` / `adjustments` / `approve` (`backend/app/modules/store/models/physical_count.py:33`, `backend/app/modules/store/routes/physical_counts.py:40`).
- Entering counts is allowed only in `counting`. The first count is kept for audit, and the latest replaces it with a round counter. A counted quantity cannot be negative (`backend/app/modules/store/models/physical_count.py:57`, `backend/app/modules/store/routes/physical_counts.py:83`, `backend/app/modules/store/routes/physical_counts.py:207`).
- An item found on the shelf but not on the list can be added with book stock zero. The same item cannot be added twice (`backend/app/modules/store/routes/physical_counts.py:221`, `backend/app/modules/store/routes/physical_counts.py:231`).
- Submit requires every line counted ("Enter 0 for anything not found on the shelf") and a named approver other than the submitter, holding the Approve tick (`backend/app/modules/store/routes/physical_counts.py:249`, `backend/app/modules/store/routes/physical_counts.py:263`, `backend/app/modules/store/routes/physical_counts.py:268`).
- The adjustment raised from a count is the same document as in section 4. The event `count_submitted` goes to approvers (`backend/app/core/events/store.py:13`).

Feature actions: the Physical Count tab uses the feature `cycle_count` with actions view, create, edit, submit and cancel. In the registry edit, submit and cancel inherit the tab action create (`backend/app/core/features/store.py:61`).

## 6. Clearing blocked (quarantine) stock

`POST /store/stock/quarantine/clear` takes material out of a store's Blocked bucket. It needs the feature `store` / `adjustments` / `quarantine_clear` / `create` (`backend/app/modules/store/routes/stock.py:308`).

| Disposition | Result | Source |
|---|---|---|
| `scrap` ("Scrapped") | `quarantine_out` | `backend/app/modules/store/routes/stock.py:51`, `backend/app/modules/store/routes/stock.py:343` |
| `vendor_return` ("Returned to vendor") | `quarantine_out` | `backend/app/modules/store/routes/stock.py:51` |
| `release` ("Released to usable stock") | `quarantine_out` then `return_in` | `backend/app/modules/store/routes/stock.py:344` |

Blocked stock held by an open NCR or a usage decision can move only through that NCR's disposition. The route refuses to clear it and reports how much can be cleared (409 "... in quarantine is blocked by Quality under <NCR> ...") (`backend/app/modules/store/routes/stock.py:336`). An invalid disposition or a quantity of zero or less returns 422 (`backend/app/modules/store/routes/stock.py:317`).

## 7. Reservations

A reservation earmarks free stock for a project or production use. The earmark is part of `reserved_qty`.

Status values: `active`, `fulfilled`, `cancelled` (`backend/app/modules/store/models/stock_reservation.py:14`).

| Transition | Behaviour | Source |
|---|---|---|
| Create (`active`) | Earmarks the quantity; refused when the available quantity is lower (409). Stores the original quantity | `backend/app/modules/store/routes/stock_reservations.py:105`, `backend/app/modules/store/routes/stock_reservations.py:119` |
| Cancel (`cancelled`) | Releases the earmark and keeps the record. Needs the Edit action, not Delete | `backend/app/modules/store/routes/stock_reservations.py:235`, `backend/app/modules/store/routes/stock_reservations.py:252` |
| Fulfil (`fulfilled`) | Marks it consumed and releases the earmark. It does not issue stock. A separate material issue does | `backend/app/modules/store/routes/stock_reservations.py:267`, `backend/app/modules/store/models/stock_reservation.py:9` |
| Already decided | "This reservation is already '<status>'" (409) | `backend/app/modules/store/routes/stock_reservations.py:237` |

- A bulk call reserves several items at one store for the same purpose; one request holds at most 1000 lines (`backend/app/modules/store/routes/stock_reservations.py:133`, `backend/app/modules/store/routes/stock_reservations.py:145`). Lines can be loaded from a file with the columns item code, quantity and remarks (`backend/app/modules/store/routes/stock_reservations.py:199`, `backend/app/modules/store/routes/stock_reservations.py:223`).
- A reservation may be linked to a project or a project unit. A project without units is reserved as a whole (`backend/app/modules/store/routes/stock_reservations.py:96`).
- Holds created automatically from a GRN line of a project PO carry the source type `grn_item` (`backend/app/modules/store/models/stock_reservation.py:44`, `backend/app/modules/store/services/project_stock.py:51`). Manual holds carry the source `manual` (`backend/app/modules/store/routes/stock_reservations.py:123`).
- An issue for the same project consumes that project's holds first. An issue for something else cannot use held stock unless a Store Manager overrides it with a reason (`backend/app/modules/store/services/project_stock.py:358`). See [issues-and-returns.md](issues-and-returns.md).
- Permissions: view needs `store` / `reservations` tab access, create needs `create`, cancel and fulfil need `edit`. Scope is the store data scope (`backend/app/modules/store/routes/stock_reservations.py:49`, `backend/app/modules/store/routes/stock_reservations.py:87`, `backend/app/modules/store/routes/stock_reservations.py:255`, `backend/app/modules/store/access.py:133`).

## 8. Reorder planning

`GET /store/reorder` lists items due for reordering, net of what is on order. It needs `store` / `stock` tab access and the feature `store` / `stock` / `reorder` / `view` (`backend/app/modules/store/routes/reorder.py:18`).

- Only active items are planned, and only plants whose MRP type is `reorder_point` and which have a reorder level or a minimum stock (`backend/app/modules/store/services/reorder.py:166`, `backend/app/modules/store/services/reorder.py:151`).
- Projected stock is available free stock (on hand minus reserved) plus the quantity on order. An item is due when projected is at or below the reorder level, or below the minimum stock when no reorder level exists (`backend/app/modules/store/services/reorder.py:1`, `backend/app/modules/store/services/reorder.py:191`).
- On order counts the part of open PR lines that is on no PO yet and open PO lines not yet received, so the same shortage is not ordered twice (`backend/app/modules/store/services/reorder.py:34`). The documents behind the quantity (`on_order_docs`, shown as the hover text beside the "on order" count) list a PR by its number and a PO by its Tally number first with the portal number in brackets, for example "1234 (PO-2026-0015)", or the portal number alone before the Tally PO is uploaded (`backend/app/modules/store/services/reorder.py:90`, `backend/app/modules/store/services/reorder.py:100`, `backend/app/modules/store/services/reorder.py:202`, `frontend/src/app/dashboard/store/reorder/page.tsx:138`).
- Suggested quantity: top up to maximum stock when set; else the reorder quantity (repeated until the projected stock clears the reorder point); else the shortfall to the reorder level. The result is rounded up to whole units and to a multiple of the minimum order quantity (`backend/app/modules/store/services/reorder.py:103`).
- A user whose store scope is limited to plants gets one plan per permitted plant. Asking for another plant returns 403 (`backend/app/modules/store/routes/reorder.py:26`, `backend/app/modules/store/routes/reorder.py:33`).
- Raising the requisition needs Procurement > Purchase Requisitions > Create. The page stores the selection in the browser session and opens the new requisition form with a prefill flag (`frontend/src/app/dashboard/store/reorder/page.tsx:38`, `frontend/src/app/dashboard/store/reorder/page.tsx:78`).
- The event `stock_below_reorder` fires when a movement takes an item's available stock at a store from above to at or below its reorder level (`backend/app/core/events/store.py:56`).

## 9. Valuation

Valuation keeps one weighted-average cost per item for the whole company. It is switched by one Store setting and is off by default.

| Topic | Behaviour | Source |
|---|---|---|
| Setting `valuation_enabled` | Default false. On: every movement carries a rate and value and maintains the average. Off: movements are quantity-only | `backend/app/modules/store/settings.py:16` |
| Setting `valuation_cutover_date` | Text, default empty; the date of the cut-over run | `backend/app/modules/store/settings.py:20` |
| Setting `require_rate_on_manual_receipt` | Default true: a manual receipt or adjustment-in with no average and no standard cost is refused until a rate is entered | `backend/app/modules/store/settings.py:22` |
| Setting `allow_negative_stock` | Default false and locked | `backend/app/modules/store/settings.py:25` |
| Where the value lives | `store_item_valuations` (quantity, value, average rate, last receipt rate, date, reference, unvalued quantity). `value` is the source of truth; the average is derived | `backend/app/modules/store/models/valuation.py:41` |
| Value-only changes | `store_valuation_events` of types `cutover_opening`, `rounding_writeoff`, `revaluation`, `wo_settlement`, `invoice_price_difference`, `landed_cost` | `backend/app/modules/store/models/valuation.py:21`, `backend/app/modules/store/models/valuation.py:60` |
| Cost source on a ledger row | `po_rate`, `average`, `standard`, `manual_rate`, `opening`, `issue_rate`, `grn_rate`, `provisional`, `unpriced_po`, `backfill`, `none`, `production_actual`, `job_work`, `landed`, `pre_po_rate` | `backend/app/modules/store/models/valuation.py:31` |
| Rate rules | A rate cannot be negative. A zero rate is refused unless the cost source is `manual_rate` and a remark is given. `manual_rate` is reachable only through the removed manual stock entry (410), so no current screen can post a zero rate. The refusal text still says to "post it as a manual stock entry with rate 0" | `backend/app/modules/store/services/valuation.py:227`, `backend/app/modules/store/services/valuation.py:232`, `backend/app/modules/store/services/valuation.py:235`, `backend/app/modules/store/services/valuation.py:262`, `backend/app/modules/store/routes/stock.py:283`, `backend/app/modules/store/routes/stock_entries.py:158` |
| Locking order | Valuation row (item) first, then balance (item, store). Multi-line documents post in item and store order | `backend/app/modules/store/services/valuation.py:75`, `backend/app/modules/store/services/stock_ledger.py:191` |
| Item mirror | `store_items.moving_average_cost` follows the average, with no audit row | `backend/app/modules/store/services/valuation.py:403` |

There is no settings endpoint mounted for the Store module. The module's settings docstring states that no settings router is mounted and that `valuation_enabled` has no UI toggle (`backend/app/modules/store/settings.py:5`, `backend/app/modules/store/routes/settings.py:1`). The Store routes in the generated API reference contain no settings route other than the plant access label (see [api/store.md](../../03-reference/api/store.md)).

Stock value figures on screens (stock overview value, item rates, movement value, stock on date, job work values) need the feature `stock_values` (`backend/app/modules/store/services/stock_values.py:8`).

The stock overview page computes its value in the browser as quantity times a rate, where the rate is the item's moving average, else standard cost, else last receipt rate (`frontend/src/app/dashboard/store/stock/page.tsx:100`).

## 9a. Supporting lookup endpoints

| Endpoint | Purpose | Source |
|---|---|---|
| `GET /store/stock/vendor-options` | Vendor names for the stock-entry Vendor field. Still mounted although stock entry is removed | `backend/app/modules/store/routes/stock.py:291` |
| `GET /store/stock/transaction-types` | The movement type list for the Movements filter | `backend/app/modules/store/routes/stock.py:302` |
| `GET /store/stock-reservations/meta/statuses` | Reservation status list | `backend/app/modules/store/routes/stock_reservations.py:285` |
| `GET /store/stock-adjustments/approvers` | The approver picker list of an adjustment or a count | `backend/app/modules/store/routes/stock_adjustments.py:192` |

## 10. Plant visibility

A user sees stores and documents by the central data scope for the module. The rule for stores is in `backend/app/modules/store/services/plant_access.py:1`:

- Scope `organization`: every store.
- Scope `multi_plant`: stores of their plant and assigned plants.
- Scope `plant`, `department`, `assigned` or `own`: stores of their own plant.
- A user with no plant sees no store. Stores with no plant are visible to organization-wide users only.

`GET /store/settings/plant-access/me` returns the label shown on stock pages as "Showing stock of: <plant>" (`backend/app/modules/store/routes/settings.py:21`).

Documents carry the plant of their store through a computed column `plant_id` (`backend/app/modules/store/access.py:54`). The registrations for issues, returns, adjustments, transfers, reservations and movements are in `backend/app/modules/store/access.py:123` to `backend/app/modules/store/access.py:134`.

## 11. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| Read balances | Any module user | Stores in the user's store scope | `backend/app/modules/store/routes/stock.py:109` |
| Read movements, posted-by list | `store` / `movements` tab access | Movement scope: creator or plant of the store | `backend/app/modules/store/routes/stock.py:196`, `backend/app/modules/store/access.py:134` |
| Export movements | `store` / `movements` / `export` | Same | `backend/app/modules/store/routes/stock.py:233` |
| Export stock | `store` / `stock` / `export` | Store scope | `backend/app/modules/store/routes/stock_import.py:187` |
| Stock on date | Feature `stock` / `as_of` | Store scope | `backend/app/modules/store/routes/stock.py:381` |
| Read, create adjustments | `store` / `adjustments` tab access; `create` | Creator, named approver, or plant | `backend/app/modules/store/routes/stock_adjustments.py:182`, `backend/app/modules/store/routes/stock_adjustments.py:232`, `backend/app/modules/store/access.py:127` |
| Approve, reject adjustments | `store` / `adjustments` / `approve`, `reject`, and being the named approver | Approver | `backend/app/modules/store/routes/stock_adjustments.py:322`, `backend/app/modules/store/routes/stock_adjustments.py:356` |
| Physical counts | Feature `adjustments` / `cycle_count` | Store scope | `backend/app/modules/store/routes/physical_counts.py:91` |
| Clear quarantine | Feature `adjustments` / `quarantine_clear` / `create` | Store scope | `backend/app/modules/store/routes/stock.py:311` |
| Opening Stock Import | `store` / `adjustments` / `create` | Store scope | `backend/app/modules/store/routes/stock_import.py:64` |
| Reservations | `store` / `reservations` view, create, edit | Reserver or plant | `backend/app/modules/store/access.py:133` |
| Reorder | `stock` tab and feature `reorder` | Plants of the user | `backend/app/modules/store/routes/reorder.py:23` |

Adjustment tab actions are view, create, edit, delete, approve, reject, export and print. Stock has view, export, print. Movements has view, export, print. Reservations has view, create, edit, delete (`backend/app/core/permission_registry.py:190`, `backend/app/core/permission_registry.py:194`, `backend/app/core/permission_registry.py:195`, `backend/app/core/permission_registry.py:201`).

## 12. Numbering

| Item | Format | Source |
|---|---|---|
| Stock adjustment | `SA-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:50` |
| Physical count | `PC-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:64` |
| Reservation | `RES-[YEAR]-[NNNN]` (not `SR-`, which is used for service requests) | `backend/app/modules/store/service.py:75` |
| Stock entry (history only) | `SE-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:179` |

Numbers are scoped per year and generated under a database advisory lock (`backend/app/modules/store/service.py:17`, `backend/app/modules/store/service.py:19`).

## 13. Links to other modules

| Module | What | Source |
|---|---|---|
| Finance | Posting period lock; closing stock for a period is rebuilt from the ledger; valuation feeds stock value | `backend/app/modules/store/services/posting_period.py:1`, `backend/app/modules/store/services/stock_asof.py:1` |
| Quality | Quality and Blocked stock buckets; NCR holds block clearing | `backend/app/modules/store/routes/stock.py:330` |
| Procurement | On-order quantities for reorder; GRN, return and issue-from-stock postings; prefilled requisition | `backend/app/modules/store/services/reorder.py:34` |
| Projects | Project reservations, holds from project PO lines | `backend/app/modules/store/services/project_stock.py:1` |
| Organization | Approval engine, plants, role Assign-to rules | `backend/app/modules/store/services/approvals.py:1`, `backend/app/modules/store/routes/stock_adjustments.py:20` |

## 14. Not built or switched off

- Free-form stock entry and manual transaction posting are removed. `POST /store/stock/entries` and `POST /store/stock/transactions` return 410 with a message that lists the document to use instead (`backend/app/modules/store/routes/stock.py:43`, `backend/app/modules/store/routes/stock.py:283`, `backend/app/modules/store/routes/stock_entries.py:158`).
- The valuation switch is off by default and has no mounted settings endpoint (section 9).
- The Store's stock page export has no Quality, Blocked or With-vendor column other than quarantine (`backend/app/modules/store/routes/stock_import.py:212`).
- The in-transit stock endpoint has no screen (see [transfers.md](transfers.md)).

## Open questions

- The zero-rate refusal text tells the user to post a manual stock entry with rate 0 (`backend/app/modules/store/services/valuation.py:232`), but manual stock entry is removed and returns 410 (`backend/app/modules/store/routes/stock.py:283`). Checked the valuation code and the 410 routes. The owner should confirm how free material is to be received and whether the text is to be corrected.
- How `valuation_enabled` is switched on in a running database cannot be read from the code. The setting defaults to false, no Store settings route exists, and the setting documentation says it is set by a cut-over (`backend/app/modules/store/settings.py:5`, `backend/app/modules/store/settings.py:16`). Checked the Store routes, `backend/app/main.py` router includes and the migrations that mention the setting. The owner should confirm the current state and the switching procedure.
- The text of the 410 message says Opening Stock Import is loaded "by an admin" (`backend/app/modules/store/routes/stock.py:47`). The route allows any user with `store` / `adjustments` / `create` (`backend/app/modules/store/routes/stock_import.py:64`, comment at `backend/app/modules/store/routes/stock_import.py:35`). The owner should confirm which wording is correct.
- The comment in the store location route says a store's manager "is the only non-admin who may post manual stock entries" (`backend/app/modules/store/routes/locations.py:21`). Manual stock entry no longer exists. The comment is stale.
