---
doc_id: ERP-MOD-STO-001
title: Store (inventory): module overview
category: Module
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Store users, Procurement, Quality, Finance, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Store (inventory): module overview

## 1. Purpose and place in the core flow
Store answers three questions for every item: what do we have, where is it, and why did it change. In the core business flow (Customer > BD > R&D > Design/EHP > BOM > **Store/Purchase** > Production > QC > Dispatch > Commissioning > Machine > Service > Finance) Store receives what Procurement buys, holds it by store and stock type, and issues it to Production, Maintenance, Projects, Service and Dispatch. Store is a live module (owner list of 2026-11-05).

Central design rule: every quantity change, from any module, is one row in one append-only ledger (`store_stock_transactions`). Only one function writes it: `post_stock_transaction()` in `backend/app/modules/store/services/stock_ledger.py`. That same call updates the balance row (`store_stock_balances`) in the same database transaction. Nothing else may write to either table. Any balance can therefore be rebuilt by adding up its ledger rows, and each row names its source document (`reference_type`, `reference_number`).

This version replaces the 2026-10-07 overview. That text is superseded where this document differs; the main corrections are listed in section 11.

## 2. Screens
Top row of the Store navigation (`frontend/src/components/store/StoreNav.tsx`), each group with its own pill row. The Role editor names are in [permissions](../../12-reference/permissions.md#store-store).

| Group | Tab (as shown) | Role editor tab / feature | What it does |
|---|---|---|---|
| Inventory | Item Master | Item Master | Items, Add Item, Import, Find duplicates, item page with unit-wise names, plant data, vendor suggestions |
| Inventory | Stock | Stock | Stock by item and store with Free, Quality, Blocked and Reserved columns; stock cards (Stock Value, At / Below Reorder, In Quality, Blocked, Transfers In Transit); Clear (blocked stock); Excel export; Stock on a date |
| Inventory | Batches | Stock > Batches tab | Batches by heat number with mill test certificate and stock per batch |
| Inventory | Bins | Bins | Rack, shelf, bin master and the stock in each bin; bin-to-bin moves; inventory register print |
| Inventory | Serial Nos. | Stock > Serial Nos. tab | Every unit of a serial-numbered item and its history |
| Inventory | Movements | Movements | The stock ledger as a list, with Excel export |
| Inventory | Adjustments | Adjustments | Stock adjustments awaiting or past approval |
| Inventory | Reorder | Stock > Reorder tab | Items at or below reorder point, net of what is on order |
| Inventory | Physical Count | Adjustments > Physical Count tab | Counts of one store, bin or category (shown only with that feature's View) |
| Inward | GRN & Quality check | GRN & Quality check | Goods receipts (same goods-receipt API as Procurement), accept/reject inspection, reverse, return to vendor |
| Inward | Before PO | GRN > Before PO tab | Goods that arrived before their PO |
| Inward | Returns | Returns | Material returns with approval |
| Outward | Issues | Issues | Material issues; type-driven form |
| Outward | Job Work | Issues > Job work | Challans at vendors, stock with vendors, ITC-04 report, receipts of processed items |
| Outward | Transfers | Transfers | Store-to-store transfers: approve, dispatch, receive |
| Outward | Reservations | Reservations | Earmark stock for a job |
| Gear icon (next to the bell) | Store settings | Settings, Item Types, Units of Measure, Categories, Stores, Issue Types | Master data. Settings is a gear, never a tab |

## 3. Roles and grants
Authority is decided by the ticks in the Role editor (Organization > Role & Permissions), not by user flags. By owner decision on 2026-11-14 the matrix tick alone decides; the `is_store_manager` flag does not gate Store routes. Data scope (which plants' stores a user sees) comes from the user's data scope for the `store` module; see section 6. The grants that need explanation:

| Grant | Meaning |
|---|---|
| Adjustments > Create | Raise a stock adjustment, load opening stock, clear Blocked stock |
| Adjustments > Approve | Approve or reject an adjustment; also needed to be named as its approver |
| Adjustments > Physical Count (view, create, edit, submit, cancel) | Run a count |
| Transfers > Approve, Dispatch (edit), Receive (edit) | Three different people may hold these |
| GRN > Quality inspection decision (approve) | Record accepted/rejected split on a GRN line |
| GRN > Reverse (approve), Return to vendor, Upload mill test certificates | Corrections and vendor returns |
| Items > Stock value & rates (sensitive) | See weighted average, last receipt rate, stock value. Without it the amounts are blank |
| Issues > Job work | Create a job-work issue (sending material to a job worker) |
| Issues > Issue Type visibility list | Which issue types a role may use (for example only some roles use Scrap / Disposal) |

Material returns are approved by their approvers even if they hold no Store grant (department heads usually have none).

## 4. Approvals
All three approval workflows use the central approval engine (Organization > Approval Workflows). By owner decision, workflows start switched off; a switched-off workflow means no approval step for that document (verify: confirm the live setting of the three workflows below on production).

| Workflow key | Document | Default stage | Rule |
|---|---|---|---|
| `store.stock_adjustment` | Stock adjustment (also a physical count's differences) | The Store manager named on the adjustment | Must hold Adjustments > Approve; creator never approves; an admin does not approve by role |
| `store.stock_transfer` | Stock transfer | Manager of the sending store, or anyone with Transfers > Approve | Four-eyes rule |
| `store.material_return` | Material return | One stage per return source or condition that needs it: store in-charge, department head, designated users | Creator is removed from every approver list |

Material issues, manual entries and opening stock have no approval step. GRN acceptance is an inspection decision, not an approval document.

## 5. Numbering
| Document | Format | Where |
|---|---|---|
| Item code | One global number: `01`, `02` ... `99`, `100`. No type or category part. Never reused (counter `STORE/ITEM`) | `store/service.py` |
| Material issue / return / transfer / adjustment / reservation | `MI-`, `MR-`, `ST-`, `SA-`, `RES-` + `YYYY-NNNN` | `store/service.py` |
| Physical count | `PC-YYYY-NNNN` | `store/service.py` |
| Batch | `BT-YYYY-NNNN` | `store/services/batches.py` |
| Before-PO receipt | `BPO-YYYY-NNNN` | `p2p/pre_po.py` |

Numbers continue per year and are serialised with a database lock so two users never draw the same number. Item codes: by owner decision on 2026-10-30; the older `TYPE-CATEGORY-NNNN` format is retired. A code typed by hand is accepted if not a duplicate (409 otherwise).

## 6. Stores, plants and data access
- A store (`store_locations`) belongs to a plant (`branch_id`). Stock cannot be received into an inactive store. A store with ledger rows, issues, returns, transfers, reservations, GRNs or other links cannot be deleted; make it Inactive. The error lists what holds it.
- Bins (rack > shelf > bin) sit inside a store. Ledger rows may carry a bin. Balances are kept per item and store; bin stock is derived from ledger rows (`services/bins.py`).
- The old Store > Settings > Plant Access list is gone. A user sees stores according to the data scope of the `store` module (`services/plant_access.py`): organization = every store; multi-plant = own plant plus assigned plants; plant, department, assigned or own = stores of the user's plant. A user with no plant sees no store. A store with no plant is visible only to organization-wide users. The ledger function itself has no plant check; each route calls `ensure_location_allowed` before posting, and the 403 says which store and how to fix it. Routes that check: Store issues, returns, transfers, adjustments, physical counts, reservations, Clear blocked stock, opening stock import, Before-PO receipts, batches and serials pages, job work; Procurement goods receipts (create, open, inspect) and vendor returns; Production, Maintenance and Service-spares stock postings; NCR stock moves. Not found checking (verify): issue from stock on the PR page (`p2p_requests.py`); lot decisions in Quality post for the lot's store without a user plant check.
- Transfers: plant access is checked on the sending store when raising and dispatching, and on the receiving store when receiving. The destination may be another plant (inter-plant transfer), but whoever receives must have access to that store.

## 7. Item master
Fields, validations and import are in [Inputs and outputs](io.md). Points that matter for the flow:
- Item type (Material, Service, Asset, Consumable, Tool & Equipment; labels editable by admin) and category tree come from masters. Category and subcategory on the item are stored as text.
- Unit of measure (UOM) is stored uppercase and is locked once the item has any stock movement; create a new item instead.
- **Unit-wise names:** `item_name` is the name as on the vendor's invoice. Each unit (plant that runs an active store) may carry its own name for the same item. Search covers all of them. By owner decision on 2026-11-07.
- Control flags: batch tracked, serial numbered, expiry controlled with shelf life, Quality check on receipt, Test certificate required. Changing either quality flag is written to the audit log.
- Planning: minimum, maximum, reorder level, safety stock, reorder quantity, minimum order quantity, lead time (0 to 730 calendar days), and optional per-plant rows (MRP type, reorder point, lot size per plant).
- Costing: standard cost (editable) and weighted average (read-only, kept by the valuation engine).
- "Added at inward, needs review": an item created from the Before-PO form is usable at once but flagged until the Item Master owner presses Mark reviewed (audited).
- Delete is refused while the item has stock movements or any issue, return, transfer, adjustment, reservation line, or a link from BOM, work order, design document or spare list. Set it Inactive.
- PR, PO, GRN and Before-PO lines carry `store_item_id`; items are never matched by name (owner decision 2026-10-11).

## 8. Stock types, batches and serials
| Stock type | Column | Meaning | Issuable? |
|---|---|---|---|
| Free | `on_hand_qty` | Usable | Yes (Free minus Reserved = Available) |
| Quality | `quality_qty` | Received, waiting for an inspection lot's usage decision | No |
| Blocked | `quarantine_qty` | Rejected or damaged, waiting for NCR disposition or a Clear | No |
| With vendor | `vendor_qty` | Sent on a job-work challan; still ours and valued | No |
| Reserved | `reserved_qty` | Earmark inside Free | Reduces Available |

Quality, Blocked and With-vendor stock sit outside `on_hand_qty`, so every issue, transfer and reservation check protects them without extra code. The error names how much is held in Quality or Blocked.

Batch-tracked items must name the vendor's heat or batch number(s) on a GRN line (the split must equal the received quantity); issues pick the batch first-in-first-out or by expiry. Serial-numbered items carry one unit record per serial with status Quality, In stock, Blocked, In transit, Issued, Returned to vendor or Cancelled. A Before-PO receipt cannot take batch-tracked or serial-numbered items.

## 9. Valuation and moving average
`services/valuation.py` keeps one weighted-average rate per item for the whole company, as a running value and quantity. It runs only while the Store setting `valuation_enabled` is on; off, the ledger is quantity-only. Rules: a priced receipt (GRN at PO rate, Before-PO at the typed rate, opening stock at its rate) moves the average; an issue goes out at the current average; the last unit takes the remaining value; moves between Free, Quality and Blocked are value-neutral; transfers are value-neutral company-wide (the arriving row takes the leaving row's value); posting follows posting order, so a back-dated receipt never re-costs an earlier issue. A receipt of an item with no average and no standard cost needs a rate while `require_rate_on_manual_receipt` is on. Negative stock is locked off. verify: whether `valuation_enabled` is on in production (the cut-over is a separate step; the Stock page shows Stock Value only when rates exist).

Stock on a date (Stock > as_of feature) rebuilds opening, receipts, issues and closing per item and store from the ledger, valued at the average as it stood on that date. A posting date inside a period Finance has closed, or a closed or locked financial year, is refused.

## 10. Notifications and settings
Role events: stock reaches the reorder level, material goes into Blocked stock, adjustment submitted or decided, transfer submitted, dispatched or received, physical count submitted. Channels follow the owner decision: approval requests and reminders go to the bell and Teams; results go to the bell. See [notification events](../../12-reference/notification-events.md). Store settings values are in the shared settings framework (Store group: valuation switches). Issue rules (challan, vendor, return date) are in `store_settings`.

## 11. Corrections to the 2026-10-07 overview
| Earlier statement | Code today |
|---|---|
| Item code is `TYPE-CATEGORY-NNNN` | One global number series (`generate_item_code`) |
| Costing fields stored only, no valuation | Weighted-average engine exists, gated by `valuation_enabled` |
| Plant Access is a Store setting changed by admins | Removed; central data scope decides |
| Transfer is a single step, no in-transit state | Pending approval > Approved > In transit > Received, with a Stock Transfer Note |
| Adjustment approver is any Store user | Approver must hold Adjustments > Approve; central approval engine |
| Record Stock Entry posts manual receipts, issues, damage | Removed: `POST /store/stock/transactions` and `/store/stock-entries` return 410. Opening stock import is the only bulk entry; stock enters through GRN, Before PO, Return, Transfer, Adjustment |
| Material return approvers by `approver_rule` in code | Central engine workflow `store.material_return` |
| No batch, serial or expiry enforcement | Batches and serials are enforced on GRN, issue and transfer (flags are no longer stored only) |
| Issue types editable list | Eleven fixed issue types, renamed by admin only; the form depends on the type |
| GRN cannot be reversed | GRN can be reversed while untouched downstream; return to vendor exists |

## 12. Dependencies
Procurement (PR, PO, GRN, vendor returns, vendor master), Quality (inspection lots, NCR, dispatch release), Finance (period close, GST rates, ledgers, credit check on dispatch, vendor invoices), Projects (project stock holds), Service (spares issue), Production, Maintenance, Hydraulic (post to the ledger; those modules are upcoming and Store flows must not depend on them, owner decision 2026-11-05). verify: Store Issue types Production and Maintenance still ask for upcoming-module records only as optional fields.

## 13. Known limits
- Posted issues, returns, transfers and adjustments cannot be reversed; corrections are new documents. GRN has its own reversal.
- Reservation fulfil does not consume stock; material still leaves through an issue. verify: how the project-stock hooks interact with an issue against its own reservation (earlier gap C-24).
- Settings changes and some masters are not individually audit-logged (verify against `core/audit_registry.py`).
- Reminders: job `approval_escalations` (hourly, minute 5) escalates pending approvals, including Store documents; `store_jobwork_reminders` (daily 09:50) reminds about job-work challans. See [scheduled jobs](../../12-reference/scheduled-jobs.md).

## Open points
- verify: live values of the three approval workflows and `valuation_enabled` on production.
- verify: Before-PO receipt status labels in the UI; plant check on issue from stock.
- verify: audit coverage of Store masters and settings.
- verify: Store moves between plants require both stores' GST data (transfer note layout switches to a tax document between plants).

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Foundation plan (deprecated)](foundation-plan.md)
- Reference: [API](../../12-reference/api/store.md) · [Database](../../12-reference/database/store.md) · [Permissions](../../12-reference/permissions.md)
- [Procurement overview](../p2p/overview.md) · [Quality overview](../quality/overview.md)
