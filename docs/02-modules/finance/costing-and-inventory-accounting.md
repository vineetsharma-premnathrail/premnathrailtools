---
doc_id: ERP-MOD-FIN-015
title: Finance - Product costing and inventory accounting
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, controllers, store managers, production planners, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/product_costing.py, backend/app/modules/accounts/routes/inventory_accounting.py, backend/app/modules/accounts/services/inventory.py, backend/app/modules/accounts/models/inventory_valuation.py, backend/app/modules/accounts/schemas/inventory_valuation.py, backend/app/modules/accounts/models/settings.py, backend/app/modules/production/cost_estimating.py, backend/app/modules/production/models/cost_estimate.py, backend/app/modules/production/costing.py, backend/app/modules/store/services/stock_asof.py, backend/app/modules/store/services/valuation.py, backend/app/modules/store/settings.py, backend/app/core/permission_registry.py, backend/app/core/features/accounts_b.py, backend/app/core/events/accounts_b.py, backend/app/core/events/store.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/reports.py, frontend/src/app/dashboard/finance/inventory/page.tsx, frontend/src/app/dashboard/finance/costing/page.tsx, frontend/src/components/finance/ProductCostingTabs.tsx, frontend/src/lib/controllingCostingApi.ts
---

# Finance - Product costing and inventory accounting

This document covers two things. First, product costing: a cost estimate for a product from its production BOM and routing, the release of an estimate to the item's standard price, the standard price history, and the plan-versus-actual analysis of a work order. Second, inventory accounting: the live stock value taken from Store, the purchase and sales impact report, and the month-end closing-stock valuation that puts stock and work in progress on the balance sheet. The stock side is described in the Store documents: [stock-control.md](../store/stock-control.md) (stock ledger and valuation), [receipts.md](../store/receipts.md), [issues-and-returns.md](../store/issues-and-returns.md) and [job-work.md](../store/job-work.md). Controlling, activity rates and the overhead run are in [controlling-and-cost-centers.md](controlling-and-cost-centers.md). The statements that show the closing stock are in [statements-and-mis.md](statements-and-mis.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

This is the Finance end of the Store / Purchase, Production and Finance steps. Costing sets what a product is expected to cost and the standard price of an item. Inventory accounting turns the stock that Store holds and the cost sitting in open production orders into a ledger entry at the end of each month.

The method is periodic inventory. During a period, purchases are expensed and nothing is posted to the ledger when stock is received or issued. At period end, the closing stock is valued and posted, and it reverses the next day as the new period's opening stock (`backend/app/modules/accounts/services/inventory.py:1`). Releasing a standard price never posts a revaluation journal (`backend/app/modules/production/cost_estimating.py:4`).

## 2. Screens and tabs

| Screen | Route | Tab | Purpose | Source |
|---|---|---|---|---|
| Finance › Inventory | `/dashboard/finance/inventory` (page title "Inventory Accounting") | Stock Value | Live stock value from Store by category and by item | `frontend/src/app/dashboard/finance/inventory/page.tsx:25`, `frontend/src/app/dashboard/finance/inventory/page.tsx:53` |
| Finance › Inventory | same | Purchase / Sales Impact | Quantity and taxable value bought and sold per item in a date range | `frontend/src/app/dashboard/finance/inventory/page.tsx:143` |
| Finance › Inventory | same | Closing Stock | List of month-end valuations; a valuation opens as a detail view with its lines | `frontend/src/app/dashboard/finance/inventory/page.tsx:216`, `frontend/src/app/dashboard/finance/inventory/page.tsx:318` |
| Finance › Costing & Profitability | `/dashboard/finance/costing` | Cost Estimates | Run, mark, release, cancel estimates; itemisation; standard price history | `frontend/src/app/dashboard/finance/costing/page.tsx:13`, `frontend/src/components/finance/ProductCostingTabs.tsx:53` |
| Finance › Costing & Profitability | same | Order Variance | Plan, target and actual cost of a work order with variance split | `frontend/src/components/finance/ProductCostingTabs.tsx:362` |

The other three tabs of the Costing page (Profit Centres, Profit Centre P&L, Profitability) are in the controlling document. The Finance navigation shows Inventory when the user may view `inventory`, and Costing & Profitability for `product_costing`, `profit_centers` or `profitability` (`frontend/src/components/finance/FinanceNav.tsx:25`, `frontend/src/components/finance/FinanceNav.tsx:30`).

Tab visibility on the Inventory page: Stock Value is the tab's base view. Purchase / Sales Impact needs the feature `inventory.purchase_sales_impact` (View); Closing Stock needs the feature `inventory.closing_stock` (View) (`frontend/src/app/dashboard/finance/inventory/page.tsx:44`, `frontend/src/app/dashboard/finance/inventory/page.tsx:45`, `frontend/src/app/dashboard/finance/inventory/page.tsx:46`). On the Costing page each sub-tab shows on its permission tab; the Cost Estimates tab needs `product_costing` and the Order Variance tab needs `product_costing.order_variance` (`frontend/src/app/dashboard/finance/costing/page.tsx:16`).

## 3. How Store and Production reach Finance

### 3.1 Store posts nothing to the ledger

The Store module does not post journals. A search of `backend/app/modules/store` for `post_journal_entry` and for imports of the Finance posting code found none. Store imports Finance master data models (vendor, ledger, GST rate, vendor catalogue) and a few read-only Finance services: the dispatch credit check, ledger lookup, financial-year lookup and GST helpers (`backend/app/modules/store/routes/items.py:22`, `backend/app/modules/store/routes/items.py:23`, `backend/app/modules/store/routes/items.py:24`, `backend/app/modules/store/issue_forms.py:180`, `backend/app/modules/store/routes/material_issues.py:488`, `backend/app/modules/store/services/item_accounts.py:12`, `backend/app/modules/store/services/posting_period.py:26`, `backend/app/modules/store/services/transfer_gst.py:28`, `backend/app/modules/store/services/transfer_gst.py:39`). None of these posts a journal. The Finance inventory service states the same rule: nothing posts on store receipt or issue (`backend/app/modules/accounts/services/inventory.py:3`).

The Store event file registers notifications between Store people (adjustment, count, return and transfer approvals, goods received awaiting inspection, reorder, blocked stock, job-work due). None of them is addressed to Finance or posts to the ledger (`backend/app/core/events/store.py:1`, `backend/app/core/events/store.py:7`). The Finance event that concerns stock is `closing_stock_posted`, sent by the Finance route (section 7.6).

### 3.2 What Finance reads from Store

| Finance reads | From Store | Used for | Source |
|---|---|---|---|
| Stock balance table: on-hand, quarantine, quality and vendor quantities per item | `StoreStockBalance` | The live Stock Value tab | `backend/app/modules/accounts/services/inventory.py:24`, `backend/app/modules/accounts/services/inventory.py:30` |
| The append-only stock ledger rebuilt to a date, in the Free, Quality, Blocked and With-vendor buckets | `StoreStockTransaction` through `stock_asof.py` | The closing-stock valuation of a past period end | `backend/app/modules/store/services/stock_asof.py:1`, `backend/app/modules/store/services/stock_asof.py:148` |
| Item moving-average cost and standard cost | `StoreItem` | The rate of a line when the ledger has no valued row, the live Stock Value, and BOM costing | `backend/app/modules/accounts/services/inventory.py:50`, `backend/app/modules/store/services/stock_asof.py:119` |
| Weighted-average valuation of each stock movement | `store/services/valuation.py` | The rate per item on a date | `backend/app/modules/store/services/stock_asof.py:99` |

### 3.3 The Store valuation switch

Store keeps one company-wide weighted average per item, kept as a running total value and quantity. It is maintained only while the Store setting `valuation_enabled` is on. The default in code is off, and the help text says it is turned on by the valuation cut-over and has no screen toggle (`backend/app/modules/store/settings.py:16`, `backend/app/modules/store/settings.py:5`, `backend/app/modules/store/services/valuation.py:1`). The live state is in Open questions.

With the switch off, stock movements are quantity-only. A closing-stock valuation then takes the rate of each item from the item's current average or standard cost (`backend/app/modules/store/services/stock_asof.py:119`, `backend/app/modules/store/services/stock_asof.py:137`).

### 3.4 What Production holds

Material issued to a work order, material returned, goods received from the order into stock and the period-end overhead are written as dated, valued cost postings on the work order. Labour is hours multiplied by the rate stored on each time log. No ledger entry is posted by any of it (`backend/app/modules/production/costing.py:1`, `backend/app/modules/production/costing.py:22`). The cost still open on an order is `material issued - returned + labour + overhead - cost received into stock`, and that is the work in progress used by the closing-stock valuation (section 7.4) (`backend/app/modules/production/costing.py:20`, `backend/app/modules/production/costing.py:166`).

## 4. Product costing: cost estimates

A cost estimate is a dated, versioned snapshot of what one lot of a product costs to make from its production BOM and routing on the costing date. It has four cost components (`backend/app/modules/production/models/cost_estimate.py:3`, `backend/app/modules/production/models/cost_estimate.py:28`):

| Component | Meaning | Source |
|---|---|---|
| `material` | Components multiplied by (1 + scrap %) and their cost; a sub-assembly takes its own released estimate, else its BOM is rolled up level by level | `backend/app/modules/production/cost_estimating.py:179`, `backend/app/modules/production/cost_estimating.py:219` |
| `labour` | Routing operations: (setup hours + run hours per unit x lot) x activity rate | `backend/app/modules/production/cost_estimating.py:195` |
| `overhead` | Costing-sheet percentage on the estimate's own material and on its own labour | `backend/app/modules/production/cost_estimating.py:280` |
| `job_work` | The vendor's job charge for components bought back from job work | `backend/app/modules/production/cost_estimating.py:229` |

### 4.1 Status

| Status | Meaning | Source |
|---|---|---|
| `draft` | Saved by Run estimate; can be marked, cancelled | `backend/app/modules/production/cost_estimating.py:312` |
| `marked` | Marked for release; waits for a controller | `backend/app/modules/production/cost_estimating.py:353` |
| `released` | Its unit cost is the item's standard price from `valid_from` | `backend/app/modules/production/cost_estimating.py:399` |
| `superseded` | A later release replaced it; its `valid_to` is the day before | `backend/app/modules/production/cost_estimating.py:385` |
| `cancelled` | Cancelled with a reason | `backend/app/modules/production/cost_estimating.py:411` |

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `draft` | Run estimate | `backend/app/modules/production/cost_estimating.py:305` |
| `draft` | `marked` | Mark for release (Edit). Any other `marked` estimate of the same item goes back to `draft` | `backend/app/modules/production/cost_estimating.py:342`, `backend/app/modules/production/cost_estimating.py:348` |
| `marked` | `draft` | Unmark (Edit) | `backend/app/modules/production/cost_estimating.py:358` |
| `marked` | `released` | Release to standard price (Approve) | `backend/app/modules/production/cost_estimating.py:366` |
| `released` | `superseded` | The next estimate of the item is released | `backend/app/modules/production/cost_estimating.py:384` |
| `draft`, `marked` | `cancelled` | Cancel estimate (Delete), with a reason | `backend/app/modules/production/cost_estimating.py:406` |

The model also fixes these values: line types `material`, `activity`, `overhead`; and cost sources `sub_estimate`, `sub_rollup`, `job_work`, `standard`, `moving_average`, `activity_rate`, `workstation_rate`, `costing_sheet`, `none` (`backend/app/modules/production/models/cost_estimate.py:27`, `backend/app/modules/production/models/cost_estimate.py:29`, `backend/app/modules/production/models/cost_estimate.py:31`).

### 4.2 Routes

All routes are under `/api/v1/accounts/product-costing`. `require_costing_view` lets through a user who may view Finance Product Costing or Production BOM & Routing (`backend/app/modules/accounts/routes/product_costing.py:32`, `backend/app/modules/accounts/routes/product_costing.py:36`).

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /estimates` | Product Costing: View, or Production BOM: View | Newest first, at most 500. Filters `item_id`, `status`, `search` (item code, item name or estimate number, case-insensitive) | `backend/app/modules/accounts/routes/product_costing.py:141` |
| `GET /costable-items` | Same | Items with a draft or active, not deleted, production BOM, with their BOM versions | `backend/app/modules/accounts/routes/product_costing.py:158` |
| `POST /preview` | Same | Costs the BOM without saving; the body is the run payload except remarks | `backend/app/modules/accounts/routes/product_costing.py:173` |
| `POST /estimates` | Product Costing: Create | Runs and saves a draft. Audit "{number}: ₹{total} for lot {lot} (unit ₹{unit})" | `backend/app/modules/accounts/routes/product_costing.py:180` |
| `GET /estimates/{id}` | Same as list | One estimate with lines. 404 "Cost estimate not found — it may have been removed; reload the list." | `backend/app/modules/accounts/routes/product_costing.py:191`, `backend/app/modules/accounts/routes/product_costing.py:89` |
| `POST /estimates/{id}/mark` | Product Costing: Edit | Marks; fires the event `cost_estimate_marked` | `backend/app/modules/accounts/routes/product_costing.py:196` |
| `POST /estimates/{id}/unmark` | Product Costing: Edit | Back to draft | `backend/app/modules/accounts/routes/product_costing.py:213` |
| `POST /estimates/{id}/release` | Product Costing: Approve | Releases to the standard price; fires `standard_price_released` | `backend/app/modules/accounts/routes/product_costing.py:224` |
| `POST /estimates/{id}/cancel` | Product Costing: Delete | Cancels a draft or marked estimate; body `reason` | `backend/app/modules/accounts/routes/product_costing.py:244` |
| `GET /price-history?item_id=` | Costing view, plus the feature Product Costing › Standard price history: View unless the user views Production BOM | Standard price rows of the item, newest start first | `backend/app/modules/accounts/routes/product_costing.py:255`, `backend/app/modules/accounts/routes/product_costing.py:60` |
| `GET /work-orders` | Costing view, plus the feature Product Costing › Order variance: View unless the user views Production BOM | Variance summary per work order, optional `status` | `backend/app/modules/accounts/routes/product_costing.py:270`, `backend/app/modules/accounts/routes/product_costing.py:55` |
| `GET /work-orders/{id}` | Same as above | One order's plan, target and actual. 404 "Work order not found." | `backend/app/modules/accounts/routes/product_costing.py:277`, `backend/app/modules/accounts/routes/product_costing.py:282` |
| `GET /workstations` | Costing view | Workstation id, code, name, hourly rate | `backend/app/modules/accounts/routes/product_costing.py:287` |

The 403 for a user without either view permission reads "You don't have 'View' permission on Finance & Accounting › Product Costing or Production › BOM & Routing. Ask an admin to grant it under Organization › Role & Permissions." (`backend/app/modules/accounts/routes/product_costing.py:38`).

### 4.3 Running an estimate

The run payload has `item_id`, `bom_id`, `costing_date` (default today), `lot_size` (more than 0), `branch_id`, `material_overhead_pct` and `labour_overhead_pct` (each 0 to 1000) and `remarks` (`backend/app/modules/accounts/routes/product_costing.py:65`). `preview` and `run_estimate` go through the same function. In order (`backend/app/modules/production/cost_estimating.py:264`):

1. A BOM is chosen. With `bom_id`, that BOM; without it, the item's active BOM with the highest version. Errors: "BOM #{id} doesn't exist."; "BOM {number} is not a BOM of the selected item — pick one of the item's own BOM versions."; "BOM {number} v{version} is obsolete — cost the active version instead."; "Pick the item (finished good or sub-assembly) to cost."; "{item} has no active production BOM — activate one in Production › BOM & Routing, or pick the draft BOM version to cost." (`backend/app/modules/production/cost_estimating.py:244`).
2. Lot size is the given lot, else the BOM base quantity (1 when empty). A lot of zero or less: "Lot size must be more than zero." (`backend/app/modules/production/cost_estimating.py:270`).
3. Overhead percentages come from the payload when given, else from the costing sheet valid for the plant (`branch_id`) on the costing date, else 0. Negative: "Overhead % can't be negative." (`backend/app/modules/production/cost_estimating.py:273`, `backend/app/modules/production/cost_estimating.py:56`).
4. Each BOM component is costed (4.4), each routing operation is costed (4.5).
5. Overhead lines are added for the estimate's own material and own labour (4.6).
6. Totals are rounded to 2 decimals; `unit_cost = total / lot` rounded to 4 decimals (`backend/app/modules/production/cost_estimating.py:287`).

A saved estimate takes the number `CE-{item code}-{version:03d}` (cut at 100 characters), where the version is one more than the highest version of that item. An item and version pair is unique (`backend/app/modules/production/cost_estimating.py:308`, `backend/app/modules/production/cost_estimating.py:310`, `backend/app/modules/production/models/cost_estimate.py:47`). It stores the header figures, the warnings and one line per row (`backend/app/modules/production/cost_estimating.py:309`).

### 4.4 Unit cost of a component

For each BOM line the quantity is `line quantity x (1 + scrap % / 100) x lot / BOM base quantity` (`backend/app/modules/production/cost_estimating.py:179`). The unit cost is the first of these that applies (`backend/app/modules/production/cost_estimating.py:8`, `backend/app/modules/production/cost_estimating.py:213`):

| Order | Rule | Cost source stored | Source |
|---|---|---|---|
| 1 | The component has its own active production BOM (a sub-assembly): its released or superseded estimate valid on the costing date, scaled by quantity over that estimate's lot size | `sub_estimate` | `backend/app/modules/production/cost_estimating.py:219`, `backend/app/modules/production/cost_estimating.py:221` |
| 1 | Otherwise the sub-assembly's BOM costed inside this estimate, one level deeper | `sub_rollup` | `backend/app/modules/production/cost_estimating.py:226` |
| 2 | It came back from job work: the last job-work receipt up to the costing date; material = component value / quantity, job work = the job charge rate, else the output unit cost minus the material | `job_work` | `backend/app/modules/production/cost_estimating.py:229`, `backend/app/modules/production/cost_estimating.py:120` |
| 3 | The Item Master standard cost, when above zero | `standard` | `backend/app/modules/production/cost_estimating.py:233` |
| 4 | The Store moving-average cost, when above zero | `moving_average` | `backend/app/modules/production/cost_estimating.py:236` |
| 5 | Nothing: zero, with a warning | `none` | `backend/app/modules/production/cost_estimating.py:239` |

The estimate looks for a released estimate of a sub-assembly valid on the costing date, matching released or superseded status (`backend/app/modules/production/cost_estimating.py:106`). A BOM structure deeper than 15 levels stops with "The BOM structure is deeper than 15 levels — check for a loop." A BOM that contains itself stops with "BOM loop: {chain}. A product can't contain itself — fix the BOM in Production › BOM & Routing." (`backend/app/modules/production/cost_estimating.py:41`, `backend/app/modules/production/cost_estimating.py:174`, `backend/app/modules/production/cost_estimating.py:218`).

Warning for a component with no cost: "{item} has no cost — set its standard cost in Store › Items (or receive it once so Store has a moving-average cost); it is costed at ₹0." (`backend/app/modules/production/cost_estimating.py:239`).

### 4.5 Routing operations

Each operation costs `(setup hours + run hours per unit x lot) x rate`, put in the labour component. The rate is (`backend/app/modules/production/cost_estimating.py:194`, `backend/app/modules/production/cost_estimating.py:84`):

1. The CO activity price valid on the costing date for the work centre (cost source `activity_rate`), when it is above zero. See the activity rate lookup in [controlling-and-cost-centers.md](controlling-and-cost-centers.md).
2. Else the work centre's flat hourly rate (`workstation_rate`).
3. Else zero, with the warning "Operation {sequence} '{name}' ({BOM number}) has no activity rate — set an hourly rate on work centre {code} in Production › Workstations." (or "assign a work centre with an hourly rate" when the operation has no work centre) (`backend/app/modules/production/cost_estimating.py:198`).

### 4.6 Overhead

Overhead is the costing-sheet percentage on the estimate's own material and own labour. The costed sub-assembly estimates already carry their own overhead, so a roll-up adds only the top-level share (`backend/app/modules/production/cost_estimating.py:21`, `backend/app/modules/production/cost_estimating.py:280`). An overhead line is added for each of Material overhead and Labour overhead when its amount is above zero, with the description "Material overhead {pct}%" or "Labour overhead {pct}%" and cost source `costing_sheet` (`backend/app/modules/production/cost_estimating.py:282`).

### 4.7 Marking, releasing and cancelling

| Action | Condition and message | Source |
|---|---|---|
| Mark | Only a draft: "Only a draft estimate can be marked (this one is {status})." A total of 0 or less: "This estimate costs ₹0 — fix the missing costs listed under Warnings and run a new estimate before marking it." | `backend/app/modules/production/cost_estimating.py:343`, `backend/app/modules/production/cost_estimating.py:345` |
| Unmark | Only a marked estimate: "Only a marked estimate can be unmarked (this one is {status})." | `backend/app/modules/production/cost_estimating.py:359` |
| Release | Only a marked estimate: "Only a marked estimate can be released — mark it first (this one is {status})." | `backend/app/modules/production/cost_estimating.py:371` |
| Release date | `valid_from` defaults to today. If a released estimate of the item already starts on or after it: "{estimate} is already released from {date}. The new standard price must start after that date — pick a later 'valid from'." | `backend/app/modules/production/cost_estimating.py:373`, `backend/app/modules/production/cost_estimating.py:378` |
| Release item | "The estimate's item no longer exists." | `backend/app/modules/production/cost_estimating.py:383` |
| Release history | An open price-history row starting on or after the date: "A standard price for {item code} already starts on {date}. Pick a 'valid from' after that date." | `backend/app/modules/production/cost_estimating.py:389` |
| Cancel | Only a draft or marked estimate: "A {status} estimate can't be cancelled — it is part of the price history. Release a new one instead." A blank reason: "Give a reason for cancelling the estimate." | `backend/app/modules/production/cost_estimating.py:407`, `backend/app/modules/production/cost_estimating.py:409` |

A release does these things in one step (`backend/app/modules/production/cost_estimating.py:384`, `backend/app/modules/production/cost_estimating.py:394`, `backend/app/modules/production/cost_estimating.py:398`):

1. The previously released estimate becomes `superseded` with `valid_to` the day before `valid_from`.
2. Open price-history rows end the day before `valid_from`.
3. A price-history row is added: standard cost = the estimate's unit cost, previous cost, `valid_from`, source `estimate`, the estimate, the releaser and the remarks.
4. `StoreItem.standard_cost` is set to the estimate's unit cost.
5. The estimate becomes `released` with `valid_from`, no `valid_to`, the previous standard cost, the releaser and the time.

The standard price is set immediately; the release date only fixes the validity row. No journal is posted. The audit entries are "{number} marked for release", "{number} mark removed", "{number} released: standard price ₹{old} → ₹{new} from {date}" and "{number} cancelled: {reason}" (`backend/app/modules/accounts/routes/product_costing.py:203`, `backend/app/modules/accounts/routes/product_costing.py:219`, `backend/app/modules/accounts/routes/product_costing.py:232`, `backend/app/modules/accounts/routes/product_costing.py:250`).

### 4.8 Standard price history

Rows are written only by a release (`backend/app/modules/production/cost_estimating.py:394`). The model lists the sources `estimate`, `manual` and `import`, but no code in the application writes the last two (`backend/app/modules/production/models/cost_estimate.py:42`). The price valid on a date is the history row covering the date, else the item's current standard cost (`backend/app/modules/production/cost_estimating.py:416`). Profitability uses it for the planned cost of a quoted order (see the controlling document).

### 4.9 Screen behaviour

The Cost Estimates tab (`frontend/src/components/finance/ProductCostingTabs.tsx:53`):

- Banner: a cost estimate costs one lot from the BOM and routing on the costing date; marking, then a controller releases it; "No journal is posted (periodic inventory)." (`frontend/src/components/finance/ProductCostingTabs.tsx:134`).
- "+ Run cost estimate" (Create) opens a form: Item (picker of costable items), BOM version (default "Active version"), Costing date (default today), Lot size (blank is the BOM base), Material OH % and Labour OH % (blank is the costing sheet), Remarks (`frontend/src/components/finance/ProductCostingTabs.tsx:142`, `frontend/src/components/finance/ProductCostingTabs.tsx:146`). Without an item the form says "Pick the item to cost." (`frontend/src/components/finance/ProductCostingTabs.tsx:102`). After a run the page shows "{number} costed: {total} for a lot of {lot} (unit {unit})." and opens the estimate.
- A search box (Enter searches) and a Status filter menu (`frontend/src/components/finance/ProductCostingTabs.tsx:185`, `frontend/src/components/finance/ProductCostingTabs.tsx:187`).
- Table columns: Estimate, Item, BOM, Costing date, Lot, Material, Job work, Labour, Overhead, Unit cost, Status, Valid (`frontend/src/components/finance/ProductCostingTabs.tsx:199`).
- The detail shows seven cards (Material, Job work, Labour, Overhead with the percentages, Total (lot), Unit cost, Current standard), the warnings under "Check before marking:", the itemisation with collapsible sub-assembly levels and a Source column, and the standard price history of the item for users with the feature (`frontend/src/components/finance/ProductCostingTabs.tsx:293`, `frontend/src/components/finance/ProductCostingTabs.tsx:302`, `frontend/src/components/finance/ProductCostingTabs.tsx:335`). The source labels are Sub-assembly estimate, Rolled up, Job work receipt, Standard cost, Moving average, Activity rate, Work centre rate, Costing sheet and No cost (`frontend/src/components/finance/ProductCostingTabs.tsx:32`).
- Buttons: Mark for release (draft, Edit); Release to standard price (marked, Approve), which opens a dialog with the text "Standard price of {item}: {old} → {new}. The previously released price ends the day before the date below. No journal is posted." and a Valid from date; Unmark (marked, Edit, with a confirmation "The estimate goes back to draft and can't be released until it is marked again."); Cancel estimate (draft or marked, Delete, with a reason); Close (`frontend/src/components/finance/ProductCostingTabs.tsx:228`, `frontend/src/components/finance/ProductCostingTabs.tsx:229`, `frontend/src/components/finance/ProductCostingTabs.tsx:230`, `frontend/src/components/finance/ProductCostingTabs.tsx:231`, `frontend/src/components/finance/ProductCostingTabs.tsx:259`, `frontend/src/components/finance/ProductCostingTabs.tsx:244`).

### 4.10 Notifications

| Event | When | Recipients and channel | Source |
|---|---|---|---|
| `cost_estimate_marked` "Cost estimate waiting for release" | An estimate is marked for release | Role event addressed through `product_costing` Approve; kind approval; default channel bell | `backend/app/core/events/accounts_b.py:30`, `backend/app/modules/accounts/routes/product_costing.py:204` |
| `standard_price_released` "Standard price released" | An estimate is released | Role event through `product_costing` View; kind info; default channel bell | `backend/app/core/events/accounts_b.py:67`, `backend/app/modules/accounts/routes/product_costing.py:235` |

The message texts are "Cost estimate {number} waiting for release" with "{user} marked {number} (unit cost ₹{unit}) for release. Release it to the standard price in Finance › Costing & Profitability › Cost Estimates." and "Standard price changed — {number}" with "{user} released {number}: standard price ₹{old} → ₹{new} from {date}. Stock valuation and planned costs use the new price from that date." (`backend/app/modules/accounts/routes/product_costing.py:205`, `backend/app/modules/accounts/routes/product_costing.py:236`). The second text says stock valuation uses the new price; the closing-stock valuation uses the Store average and falls back to the standard cost (section 6.4), so the claim holds only for items with no average.

## 5. Order variance (work-order plan versus actual)

`GET /work-orders/{id}` returns the analysis of one work order. The list returns a summary of up to 200 work orders that are not deleted and not cancelled, newest first, optionally by status (`backend/app/modules/production/cost_estimating.py:625`).

### 5.1 Plan, target and actual

| Item | Definition | Source |
|---|---|---|
| Plan | The released estimate valid on the order's planned start date (else its creation date, else today) for the product, preferring the order's BOM, else the estimate valid today; failing that the BOM is previewed and the plan source is `bom_preview`; failing that none | `backend/app/modules/production/cost_estimating.py:432`, `backend/app/modules/production/cost_estimating.py:435`, `backend/app/modules/production/cost_estimating.py:449` |
| Plan scaling | The estimate figures multiplied by planned quantity over the estimate's lot size | `backend/app/modules/production/cost_estimating.py:500` |
| Target | The plan for the completed quantity; planned quantity while nothing is completed | `backend/app/modules/production/cost_estimating.py:471` |
| Actual material | Material issued less returned, at the value actually issued | `backend/app/modules/production/costing.py:162` |
| Actual labour | Hours booked x the rate stored on each log | `backend/app/modules/production/costing.py:135` |
| Actual overhead | Overhead applied by the period-end run. While the run has not charged the order, overhead is estimated at the plan percentages on the actual material and labour (`overhead_basis` `plan_rate`; `overhead_run` once charged) | `backend/app/modules/production/cost_estimating.py:572` |
| Job work in actual | The share of the material actual that the plan holds as job work | `backend/app/modules/production/cost_estimating.py:571` |

When there is no plan the message is "No released cost estimate and the order's BOM couldn't be costed — run and release an estimate in Finance › Controlling › Product Costing." (`backend/app/modules/production/cost_estimating.py:607`).

### 5.2 Variance categories

With a plan rate above zero, per item and per work centre (`backend/app/modules/production/cost_estimating.py:458`, `backend/app/modules/production/cost_estimating.py:524`, `backend/app/modules/production/cost_estimating.py:550`):

| Variance | Formula | Source |
|---|---|---|
| Input quantity | (actual quantity - target quantity) x plan rate | `backend/app/modules/production/cost_estimating.py:530` |
| Input price | actual value - actual quantity x plan rate | `backend/app/modules/production/cost_estimating.py:530` |
| Resource usage (labour) | (actual hours - target hours) x plan rate | `backend/app/modules/production/cost_estimating.py:557` |
| Rate (labour) | actual labour - actual hours x plan rate | `backend/app/modules/production/cost_estimating.py:557` |
| Scrap | scrapped quantity x plan unit cost (shown, inside the totals) | `backend/app/modules/production/cost_estimating.py:613` |
| Overhead | actual overhead - target overhead | `backend/app/modules/production/cost_estimating.py:619` |

An item with no plan rate has its whole difference to target as quantity variance and no price variance. An item issued but not on the plan appears with the mark "(not on plan)" (`backend/app/modules/production/cost_estimating.py:532`, `backend/app/modules/production/cost_estimating.py:545`, `frontend/src/components/finance/ProductCostingTabs.tsx:459`). Components of the order total are material (less job work), job work, labour and overhead, each with plan, target, actual, variance and variance % (empty when the target is zero); the order variance is actual minus target. The response also carries the cost received into stock and the open WIP (`backend/app/modules/production/cost_estimating.py:582`, `backend/app/modules/production/cost_estimating.py:591`, `backend/app/modules/production/cost_estimating.py:621`). Positive variance means over target (`frontend/src/components/finance/ProductCostingTabs.tsx:386`).

The screen lists work orders (filter by status: Draft, Released, In progress, Completed, Closed) with the columns Work order, Product, Status, Planned, Done, Plan from, Plan, Target, Actual, Variance, and opens the detail with ten cards, the component table, the material table and the labour-by-work-centre table (`frontend/src/components/finance/ProductCostingTabs.tsx:358`, `frontend/src/components/finance/ProductCostingTabs.tsx:397`, `frontend/src/components/finance/ProductCostingTabs.tsx:432`, `frontend/src/components/finance/ProductCostingTabs.tsx:444`, `frontend/src/components/finance/ProductCostingTabs.tsx:452`, `frontend/src/components/finance/ProductCostingTabs.tsx:469`).

## 6. Inventory accounting: stock value and impact

### 6.1 Routes

All routes are under `/api/v1/accounts/inventory` (`backend/app/modules/accounts/routes/inventory_accounting.py:15`).

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /stock-value` | Inventory: View | Live stock value from Store | `backend/app/modules/accounts/routes/inventory_accounting.py:18` |
| `GET /purchase-sales-impact` | Feature Inventory › Purchase / sales impact: View | Purchases and sales per item in a range | `backend/app/modules/accounts/routes/inventory_accounting.py:23` |
| `GET /valuations` | Feature Inventory › Closing stock: View | All valuations, newest period first, then newest id | `backend/app/modules/accounts/routes/inventory_accounting.py:32` |
| `GET /valuations/{id}` | Feature Inventory › Closing stock: View | One valuation with lines. 404 "Valuation not found" | `backend/app/modules/accounts/routes/inventory_accounting.py:37` |
| `POST /valuations` | Feature Inventory › Closing stock: Create | Drafts a valuation (201) | `backend/app/modules/accounts/routes/inventory_accounting.py:45` |
| `PATCH /valuation-lines/{id}` | Feature Inventory › Closing stock: Edit | Corrects a line of a draft | `backend/app/modules/accounts/routes/inventory_accounting.py:55` |
| `POST /valuations/{id}/post` | Feature Inventory › Closing stock: Approve | Posts the journal | `backend/app/modules/accounts/routes/inventory_accounting.py:64` |
| `POST /valuations/{id}/cancel` | Feature Inventory › Closing stock: Cancel | Cancels a draft or posted valuation; body `reason` | `backend/app/modules/accounts/routes/inventory_accounting.py:80` |

### 6.2 Stock value (live)

`GET /stock-value` returns the stock on hand now, valued per item (`backend/app/modules/accounts/services/inventory.py:65`).

- Quantity per item: on-hand + quarantine + quality + with-vendor quantities summed over all locations, from the stock balance table. An item appears when its quantity is above zero. The comment says quality (awaiting inspection) and job-work-vendor stock is ours too (`backend/app/modules/accounts/services/inventory.py:30`, `backend/app/modules/accounts/services/inventory.py:38`, `backend/app/modules/accounts/services/inventory.py:41`).
- Rate: the item's moving-average cost if set (rate source `moving_average`), else its standard cost (`standard`), else zero (`none`). Quantity is rounded to 4 decimals, rate to 4, value to 2 (`backend/app/modules/accounts/services/inventory.py:49`).
- Rows are ordered by category (items without a category last) then item code; the summary groups value by category (largest first; "Uncategorised" when empty), gives the total, the count of items without cost and a note "{n} item(s) in stock have no moving-average or standard cost, so they are valued at zero — set a standard cost in Store > Items or receive them through a priced GRN." (`backend/app/modules/accounts/services/inventory.py:61`, `backend/app/modules/accounts/services/inventory.py:67`, `backend/app/modules/accounts/services/inventory.py:77`).
- It does not include work in progress.

The screen shows three cards (Stock value as of the date, Items in stock, Items without cost, which toggles a filter to items without cost), a table by category and a table by item (Code, Item, Category, Qty, UoM, Rate, Value, Rate source). The rate source pills read "Moving avg", "Standard cost", "Manual" and "No cost" (`frontend/src/app/dashboard/finance/inventory/page.tsx:88`, `frontend/src/app/dashboard/finance/inventory/page.tsx:97`, `frontend/src/app/dashboard/finance/inventory/page.tsx:117`, `frontend/src/app/dashboard/finance/inventory/page.tsx:29`).

### 6.3 Purchase and sales impact

For a date range (to date defaults to today, from date to the start of the financial year of the to date), per item (`backend/app/modules/accounts/routes/inventory_accounting.py:26`, `backend/app/modules/accounts/routes/inventory_accounting.py:28`, `backend/app/modules/accounts/services/inventory.py:224`):

- Purchases: quantity and taxable amount of the lines of posted vendor invoices dated in the range.
- Sales: quantity and taxable amount of the lines of posted sales invoices dated in the range.
- Lines linked to a Store item are grouped by the item; a line without an item is grouped by its description (trimmed, lower case).
- Rows are ordered by purchase value plus sales value, largest first. Totals of purchases and sales are returned.

The screen has From and To date pickers and a Show button; the empty text is "No posted purchase or sales invoices in this range." (`frontend/src/app/dashboard/finance/inventory/page.tsx:169`, `frontend/src/app/dashboard/finance/inventory/page.tsx:189`). The report reads invoices only; it does not read stock movements.

## 7. Closing-stock valuation

A valuation is the closing-stock figure for one period end. It is built as a draft from Store and from open production orders, may be corrected from a physical count, and is then posted as one journal with an automatic reversal the next day (`backend/app/modules/accounts/models/inventory_valuation.py:20`).

### 7.1 Fixed values and status

| Item | Values | Source |
|---|---|---|
| Valuation status | `draft`, `posted`, `cancelled` | `backend/app/modules/accounts/models/inventory_valuation.py:9` |
| Line kind | `stock`, `wip` | `backend/app/modules/accounts/models/inventory_valuation.py:17` |
| Rate source (declared) | `moving_average`, `standard`, `manual`, `none` | `backend/app/modules/accounts/models/inventory_valuation.py:13` |
| Rate source (written by the rebuild) | `average_on_date`, `current_average`, `standard`, `none`; WIP lines `order_actual`; a corrected rate `manual` | `backend/app/modules/store/services/stock_asof.py:116`, `backend/app/modules/store/services/stock_asof.py:123`, `backend/app/modules/accounts/services/inventory.py:138`, `backend/app/modules/production/costing.py:279` |

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `draft` | + New valuation | `backend/app/modules/accounts/services/inventory.py:103` |
| `draft` | `posted` | Post closing stock | `backend/app/modules/accounts/services/inventory.py:180` |
| `draft` | `cancelled` | Cancel valuation | `backend/app/modules/accounts/services/inventory.py:214` |
| `posted` | `cancelled` | Cancel valuation, with counter-entries (7.5) | `backend/app/modules/accounts/services/inventory.py:203`, `backend/app/modules/accounts/services/inventory.py:214` |

A valuation has the period (`YYYY-MM`), the valuation date (the last day of the period), the total value, notes, the posting journal and the creator and poster. A line has the Store item, code, name, category, unit, quantity (4 decimals), rate (4 decimals), value (2 decimals), rate source, line kind and, for WIP, the work order (`backend/app/modules/accounts/models/inventory_valuation.py:30`, `backend/app/modules/accounts/models/inventory_valuation.py:47`).

### 7.2 Creating a draft

`POST /valuations` takes `accounting_period` and optional `notes` (`backend/app/modules/accounts/schemas/inventory_valuation.py:5`). After the draft is created the route writes the audit entry "{user} drafted the closing-stock valuation for {period} ({total})." (`backend/app/modules/accounts/routes/inventory_accounting.py:50`). `create_valuation` (`backend/app/modules/accounts/services/inventory.py:82`):

| Condition | Message | Source |
|---|---|---|
| Period text not `YYYY-MM` | "'{period}' is not a valid period — use YYYY-MM, e.g. 2026-10." | `backend/app/modules/accounts/services/fiscal.py:85` |
| A valuation of the period exists that is not cancelled | "A closing-stock valuation for {period} already exists ({status}). Open it instead of creating another." | `backend/app/modules/accounts/services/inventory.py:88` |
| No financial year covers the period end | "No financial year covers {date}. Ask an admin to add it under Company Info > Financial Years before posting on that date." | `backend/app/modules/accounts/services/fiscal.py:51` |
| Store valuation is on and stock movements of the period carry no valuation | "Closing stock for {period} can't be valued: stock movements of {up to 10 items and 'and N more'} in that period carry no valuation, so their value at period end can't be rebuilt. Ask the Store admin to run the valuation back-fill (Store valuation cut-over) for those items, then create the valuation again." | `backend/app/modules/accounts/services/inventory.py:98`, `backend/app/modules/store/services/stock_asof.py:131` |

The unvalued-movement check covers only the movement types that bring stock in or take it out, and only while Store valuation is on; with it off the check finds nothing (`backend/app/modules/store/services/stock_asof.py:137`, `backend/app/modules/store/services/stock_asof.py:139`).

### 7.3 Stock lines

Stock lines are rebuilt from the Store stock ledger as it stood at the period end, never from today's balances, which later movements have already changed (`backend/app/modules/accounts/services/inventory.py:90`).

- Quantity per item on the date: the signed sum of every ledger row dated on or before the date, split into Free, Quality, Blocked and With-vendor buckets by the ledger's stock-type effect. All four count as owned stock, summed over all stores. An item appears when its total is above a tiny tolerance (`backend/app/modules/store/services/stock_asof.py:57`, `backend/app/modules/store/services/stock_asof.py:148`, `backend/app/modules/store/services/stock_asof.py:155`).
- Rate per item on the date: the company-wide weighted average after the last valued ledger row dated on or before the date (value after / quantity after), rate source `average_on_date`; when that quantity is zero, the row's unit cost. Items with no valued row by then fall back to today's moving average (`current_average`), else the standard cost (`standard`), else zero (`none`) (`backend/app/modules/store/services/stock_asof.py:99`, `backend/app/modules/store/services/stock_asof.py:116`, `backend/app/modules/store/services/stock_asof.py:122`).
- Value = quantity x rate, rounded to 2 decimals. Rows are ordered by category then item code (`backend/app/modules/store/services/stock_asof.py:168`).

### 7.4 Work in progress lines

Material issued from Store to a work order is otherwise expensed and would drop off the balance sheet, so closing stock is Store stock plus WIP (`backend/app/modules/accounts/services/inventory.py:110`). `wip_valuation_lines` adds one line per open work order, quantity 1 "order", category "Work in Progress", rate source `order_actual`, line kind `wip` and the order's WIP value as rate and value (`backend/app/modules/production/costing.py:268`). The item name reads "WIP {work order number} — {product name}" with " · RRV {build number}" when the order builds an RRV, cut at 300 characters (`backend/app/modules/production/costing.py:275`).

WIP at the end of a date (`backend/app/modules/production/costing.py:217`):

- Orders with a cost posting or time log up to the date, not deleted, not cancelled and not delivered by then. An order counts as delivered when it is completed or closed on or before the date, because cost still on it is then a variance, not WIP (`backend/app/modules/production/costing.py:208`).
- WIP = material issued - returned + labour + overhead - cost received into stock, up to the date. Orders with 0.005 or less are left out.

### 7.5 Correcting lines on a draft

`PATCH /valuation-lines/{id}` takes optional `quantity` and `rate` (`backend/app/modules/accounts/schemas/inventory_valuation.py:10`).

| Condition | Message | Source |
|---|---|---|
| Line not found | "Valuation line not found." | `backend/app/modules/accounts/services/inventory.py:126` |
| Valuation not a draft | "Only a draft valuation can be edited — a posted one is cancelled and re-created." | `backend/app/modules/accounts/services/inventory.py:129` |
| Negative quantity | "Quantity can't be negative." | `backend/app/modules/accounts/services/inventory.py:132` |
| Negative rate | "Rate can't be negative." | `backend/app/modules/accounts/services/inventory.py:136` |

A changed rate sets the rate source to `manual`. The line value is recomputed as quantity x rate rounded to 2 decimals, and the valuation total is the sum of its line values (`backend/app/modules/accounts/services/inventory.py:138`, `backend/app/modules/accounts/services/inventory.py:139`, `backend/app/modules/accounts/services/inventory.py:141`). On a WIP line, the rate is the order's value, so an override of the rate overrides the order's value (`backend/app/modules/production/costing.py:269`). Editing a line writes no audit entry in the route (`backend/app/modules/accounts/routes/inventory_accounting.py:55`).

### 7.6 Posting

`post_valuation` (`backend/app/modules/accounts/services/inventory.py:150`):

| Condition | Message | Source |
|---|---|---|
| Valuation not found | "Valuation not found." | `backend/app/modules/accounts/services/inventory.py:155` |
| Not a draft | "Only a draft valuation can be posted (current status: '{status}')." | `backend/app/modules/accounts/services/inventory.py:157` |
| Total is zero or negative (`total_value <= 0`) | "Closing stock is zero — nothing to post. Check Store quantities and item costs first." | `backend/app/modules/accounts/services/inventory.py:159` |
| A ledger role has no active ledger | "No ledger is set for '{label}' and the default code {code} doesn't exist. Pick one under Finance > Masters > Ledger Settings." | `backend/app/modules/accounts/services/ledgers.py:21` |

The route then writes the audit entry "{user} posted closing stock for {period} ({total})." and fires the event `closing_stock_posted` (`backend/app/modules/accounts/routes/inventory_accounting.py:70`, `backend/app/modules/accounts/routes/inventory_accounting.py:71`). The event message reads "Closing stock for {period} posted" and "{user} posted closing stock of {total} for {period}; it reverses on the 1st as opening stock. The month's P&L now shows cost of materials consumed (Finance › Inventory › Closing Stock)." It goes to the role event for the feature `inventory.closing_stock` (View), kind info, default channel bell (`backend/app/core/events/accounts_b.py:72`, `backend/app/modules/accounts/routes/inventory_accounting.py:73`).

### 7.7 Money rules: the closing-stock journal

| Item | Rule | Source |
|---|---|---|
| Accounts | Ledger roles `stock_in_hand` (default code 1140, "Closing Stock (Balance Sheet — Stock-in-Hand)"), `wip_in_hand` (1141, "Work-in-Progress (Balance Sheet — open production orders at period end)") and `stock_change` (5050, "Changes in Inventories (P&L — opening/closing stock)"). Finance can point each role at another ledger under Finance › Masters › Ledger Settings | `backend/app/modules/accounts/models/settings.py:25`, `backend/app/modules/accounts/models/settings.py:26`, `backend/app/modules/accounts/models/settings.py:27`, `backend/app/modules/accounts/models/settings.py:69` |
| Debit lines | Stock-in-Hand for the stock value (total less WIP) when not zero; Work-in-Progress for the WIP value when not zero, with the remark "Work-in-progress {period}" | `backend/app/modules/accounts/services/inventory.py:163`, `backend/app/modules/accounts/services/inventory.py:166`, `backend/app/modules/accounts/services/inventory.py:169` |
| Credit line | Changes in Inventories for the total, remark "Closing stock {period}" | `backend/app/modules/accounts/services/inventory.py:174` |
| Posting date | The valuation date, the last day of the period | `backend/app/modules/accounts/services/inventory.py:173` |
| Posting type, voucher type | `closing_stock`, `journal` | `backend/app/modules/accounts/services/inventory.py:173` |
| Reference | Reference document type `inventory_valuation`, reference id = the valuation id | `backend/app/modules/accounts/services/inventory.py:176` |
| Description | "Closing stock {period} — valued at {total}; reverses on {next day} as next period's opening stock" | `backend/app/modules/accounts/services/inventory.py:175` |
| Auto-reversal | The valuation date plus one day; the journal is posted and then reversed on that date with the reason "Auto-reversal" | `backend/app/modules/accounts/services/inventory.py:177`, `backend/app/modules/accounts/service.py:194` |
| Effect on the statements | The reversal debits Changes in Inventories and credits the stock and WIP ledgers on the next day, so the closing figure becomes the next period's opening. The period's P&L carries opening stock + purchases - closing stock as cost of materials consumed | `backend/app/modules/accounts/services/inventory.py:8`, `backend/app/modules/accounts/services/inventory.py:11` |
| Rounding | Line value 2 decimals; the journal must balance to 2 decimals | `backend/app/modules/accounts/services/inventory.py:139`, `backend/app/modules/accounts/service.py:134` |
| Tax | None | `backend/app/modules/accounts/services/inventory.py:172` |
| Financial year and period lock | The posting date must be inside an open, unlocked financial year and the period must be open: "Financial year {code} is closed — nothing can be posted on {date}. ...", "Books for {code} are locked up to {date} — post on a later date, or ask an admin to move the lock date under Company Info > Financial Years.", "Period {period} is closed — cannot post. ...", "Period {period} is locked for GL account '{code — name}' — cannot post." | `backend/app/modules/accounts/services/fiscal.py:57`, `backend/app/modules/accounts/service.py:142`, `backend/app/modules/accounts/service.py:150` |
| Cost object | Not enforced (system posting) | `backend/app/modules/accounts/services/controlling.py:76` |
| Auto-reverse date rule | The auto-reverse date must be after the posting date ("The auto-reverse date must be after the posting date (an accrual reverses in the next period).") | `backend/app/modules/accounts/service.py:173` |

### 7.8 Cancelling

`cancel_valuation` (`backend/app/modules/accounts/services/inventory.py:186`):

| Condition | Message | Source |
|---|---|---|
| Valuation not found | "Valuation not found." | `backend/app/modules/accounts/services/inventory.py:200` |
| Already cancelled | "This valuation is already cancelled." | `backend/app/modules/accounts/services/inventory.py:202` |

A draft is only marked cancelled. A posted valuation needs two counter-entries because the original already has its auto-reversal (`backend/app/modules/accounts/services/inventory.py:187`):

1. The auto-reversal is reversed on its own date (the reversal of a reversal is allowed for this flow).
2. The opposite of the original journal is posted on the valuation date, with the description "Cancellation of closing stock {period}: {reason}" and the remarks "Cancel closing stock {period}", under the reference type `inventory_valuation_cancel`, because the original's auto-reversal already holds the one reversal slot of the document (`backend/app/modules/accounts/services/inventory.py:147`, `backend/app/modules/accounts/services/inventory.py:206`, `backend/app/modules/accounts/services/inventory.py:209`, `backend/app/modules/accounts/services/inventory.py:211`).

Both dates then net to zero. The valuation becomes `cancelled` and the notes get " [Cancelled: {reason}]" appended (`backend/app/modules/accounts/services/inventory.py:215`). Both counter-entries go through the ordinary posting rules, so a posted valuation cannot be cancelled while its period or financial year is closed. The route writes the audit entry "{user} cancelled closing stock for {period}: {reason}" (`backend/app/modules/accounts/routes/inventory_accounting.py:85`).

A closing-stock journal cannot be reversed by hand from Journals. The reversal route names the valuation: "cancel the closing-stock valuation (Finance > Inventory)" for the reference type `inventory_valuation` and for the posting type `closing_stock`. The exception is the cancellation entry (reference type `inventory_valuation_cancel`), whose text is "post a fresh closing-stock valuation (Finance > Inventory) — this entry cancelled the old one" (`backend/app/modules/accounts/routes/journal_entries.py:39`, `backend/app/modules/accounts/routes/journal_entries.py:40`, `backend/app/modules/accounts/routes/journal_entries.py:44`).

### 7.9 Link to period close

Period close refuses while the period's valuation is still a draft: "Cannot close {period} — its closing-stock valuation is still a draft. Post it (Finance > Inventory) or cancel it first." (`backend/app/modules/accounts/service.py:1176`, `backend/app/modules/accounts/service.py:1179`). The year-end screen tells the user to post the closing-stock valuation before closing the year (`frontend/src/app/dashboard/finance/reports/page.tsx:682`). See [period-close-and-fiscal.md](period-close-and-fiscal.md).

### 7.10 Screen behaviour

The Closing Stock tab (`frontend/src/app/dashboard/finance/inventory/page.tsx:216`):

- A banner explains the periodic method and that a draft can be corrected from a physical count (`frontend/src/app/dashboard/finance/inventory/page.tsx:260`).
- "+ New valuation" (feature Create) opens a popup titled "New closing-stock valuation" with a Period (month) picker, a hint "The valuation is dated the last day of that month.", Notes, and the button "Create draft from Store". The period defaults to the current month (`frontend/src/app/dashboard/finance/inventory/page.tsx:266`, `frontend/src/app/dashboard/finance/inventory/page.tsx:272`, `frontend/src/app/dashboard/finance/inventory/page.tsx:278`).
- The list columns are Period, Valuation date, Closing stock, Status, Journal (Open voucher), Notes; the empty text is "No closing-stock valuations yet — use + New valuation at month end." (`frontend/src/app/dashboard/finance/inventory/page.tsx:291`, `frontend/src/app/dashboard/finance/inventory/page.tsx:296`).
- The detail shows the period, status pill, valuation date, line count and a link to the journal. Buttons: Post closing stock (draft, feature Approve), Cancel valuation (not cancelled, feature Cancel), "← Back" (`frontend/src/app/dashboard/finance/inventory/page.tsx:370`, `frontend/src/app/dashboard/finance/inventory/page.tsx:371`, `frontend/src/app/dashboard/finance/inventory/page.tsx:372`).
- On a draft, quantity and rate cells are number inputs that save when the user leaves the cell or presses Enter, only when the value changed (`frontend/src/app/dashboard/finance/inventory/page.tsx:327`, `frontend/src/app/dashboard/finance/inventory/page.tsx:436`).
- The confirmation to post reads "Posts Dr Stock-in-Hand / Cr Changes in Inventories for {total} on {date}. It reverses automatically on {next day}, becoming next period's opening stock. After posting, the lines can't be edited — cancel and re-create instead." The cancel dialog asks for a reason and says the posted entry and its next-day reversal will both be undone with counter-entries on their own dates (`frontend/src/app/dashboard/finance/inventory/page.tsx:411`, `frontend/src/app/dashboard/finance/inventory/page.tsx:422`).
- When the user holds neither Approve nor Cancel and the valuation is not cancelled, the screen shows "Posting or cancelling a closing-stock valuation needs 'Approve' / 'Cancel' on Finance & Accounting › Inventory › Closing stock — ask an admin to tick it on your role." (`frontend/src/app/dashboard/finance/inventory/page.tsx:375`).
- The confirmation text states the debit and credit as "Dr Stock-in-Hand / Cr Changes in Inventories" although WIP lines debit a separate ledger (section 7.7).

## 8. Who can do what

Permission ids are `accounts:<tab>:<action>` and `accounts:<tab>.<feature>:<action>`. The full list is in the [permission reference](../../03-reference/permissions.md).

| Tab key | Label and group | Actions | Source |
|---|---|---|---|
| `inventory` | Inventory, group Inventory | view, edit, export, print | `backend/app/core/permission_registry.py:280` |
| `product_costing` | Cost Estimates, group Costing & Profitability | view, create, edit, delete, export, print, approve | `backend/app/core/permission_registry.py:287` |

Features (`backend/app/core/features/accounts_b.py:93`, `backend/app/core/features/accounts_b.py:128`):

| Feature | Actions (inherited tab action) | Purpose | Source |
|---|---|---|---|
| `inventory.purchase_sales_impact` | view (view) | The Purchase / Sales Impact sub-tab | `backend/app/core/features/accounts_b.py:95` |
| `inventory.closing_stock` | view (view), create (edit), edit (edit), approve (edit), cancel (edit) | Create, adjust, post and cancel a month-end valuation | `backend/app/core/features/accounts_b.py:97` |
| `product_costing.order_variance` | view (view) | The Order Variance sub-tab; Production BOM viewers keep seeing it | `backend/app/core/features/accounts_b.py:131` |
| `product_costing.price_history` | view (view) | The standard price history of an item | `backend/app/core/features/accounts_b.py:134` |

Until a role is customised for a tab, each feature action follows the tab action in brackets, so a role with Edit on Inventory can create, adjust, post and cancel closing stock (`backend/app/core/features/accounts_b.py:6`). The records of this document have no data scope: the route files apply no `apply_scope` or `data_scope`, and anyone with the permission sees every valuation, estimate and work order.

| Action | Permission | Source |
|---|---|---|
| Run an estimate | Product Costing: Create | `backend/app/modules/accounts/routes/product_costing.py:182` |
| Mark and unmark | Product Costing: Edit | `backend/app/modules/accounts/routes/product_costing.py:198`, `backend/app/modules/accounts/routes/product_costing.py:215` |
| Release to the standard price | Product Costing: Approve | `backend/app/modules/accounts/routes/product_costing.py:227` |
| Cancel an estimate | Product Costing: Delete | `backend/app/modules/accounts/routes/product_costing.py:246` |
| Create, edit, post, cancel a valuation | Inventory › Closing stock: Create, Edit, Approve, Cancel | `backend/app/modules/accounts/routes/inventory_accounting.py:47`, `backend/app/modules/accounts/routes/inventory_accounting.py:57`, `backend/app/modules/accounts/routes/inventory_accounting.py:66`, `backend/app/modules/accounts/routes/inventory_accounting.py:82` |

The maker of an estimate may also mark and release it: the routes check only the permission, with no separation between the person who ran the estimate and the person who releases it (`backend/app/modules/accounts/routes/product_costing.py:224`). The same holds for creating and posting a valuation (`backend/app/modules/accounts/routes/inventory_accounting.py:64`).

## 9. Approvals

Neither estimate release nor closing-stock posting uses the approval engine. The Approve permission (the feature for closing stock) is the control. The event `cost_estimate_marked` is registered as an approval-kind notice to holders of Product Costing Approve, but it is a notification, not an approval request (`backend/app/core/events/accounts_b.py:30`).

## 10. Numbering

| Item | Format | Source |
|---|---|---|
| Cost estimate | `CE-{item code}-{version:03d}`, version per item starting at 1 | `backend/app/modules/production/cost_estimating.py:308`, `backend/app/modules/production/cost_estimating.py:310` |
| Closing-stock valuation | None; identified by period and id. Its journal takes the ordinary voucher number of the journal series | `backend/app/modules/accounts/services/inventory.py:173`, `backend/app/modules/accounts/service.py:180` |

## 11. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| Store | Stock balance, stock ledger, valuation rates, item standard cost, job-work receipts. See [../store/stock-control.md](../store/stock-control.md) and [../store/job-work.md](../store/job-work.md) | `backend/app/modules/accounts/services/inventory.py:24`, `backend/app/modules/store/services/stock_asof.py:148`, `backend/app/modules/production/cost_estimating.py:120` |
| Production | BOM, routing, work orders, time logs, cost postings, workstations, RRV builds | `backend/app/modules/production/cost_estimating.py:32`, `backend/app/modules/production/costing.py:35` |
| Finance controlling | Costing sheet percentages, activity prices; see [controlling-and-cost-centers.md](controlling-and-cost-centers.md) | `backend/app/modules/production/cost_estimating.py:56`, `backend/app/modules/production/cost_estimating.py:84` |
| Finance ledgers and settings | Ledger roles `stock_in_hand`, `wip_in_hand`, `stock_change` | `backend/app/modules/accounts/models/settings.py:25` |
| Journals and period close | The closing-stock journal and its auto-reversal; the draft blocks period close | `backend/app/modules/accounts/service.py:194`, `backend/app/modules/accounts/service.py:1176` |
| Vendor and sales invoices | Purchase and sales impact reads posted invoice lines | `backend/app/modules/accounts/services/inventory.py:227`, `backend/app/modules/accounts/services/inventory.py:234` |
| Procurement | A priced goods receipt moves the item's average in the Store valuation; see [../p2p/requisitions.md](../p2p/requisitions.md) | `backend/app/modules/store/services/valuation.py:13`, `backend/app/modules/store/services/valuation.py:52` |
| Statements | The Balance Sheet "Inventories" head and the P&L "Changes in Inventories" and "Cost of Materials Consumed" heads carry the entry; see [statements-and-mis.md](statements-and-mis.md) | `backend/app/modules/accounts/reports.py:36`, `backend/app/modules/accounts/reports.py:41` |
| Profitability | Planned cost of a quoted order uses the standard price valid on the order date | `backend/app/modules/accounts/services/profitability.py:327` |

## 12. Rules and limits (summary)

- One valuation per period that is not cancelled (`backend/app/modules/accounts/services/inventory.py:84`).
- A draft valuation can be edited; a posted one is cancelled and re-created (`backend/app/modules/accounts/services/inventory.py:128`).
- A draft valuation blocks the close of its period (`backend/app/modules/accounts/service.py:1176`).
- The estimate list returns at most 500 rows and the work-order variance list at most 200 (`backend/app/modules/accounts/routes/product_costing.py:155`, `backend/app/modules/production/cost_estimating.py:625`).
- One marked estimate per item; marking another sends the older mark back to draft (`backend/app/modules/production/cost_estimating.py:348`).
- A released estimate cannot be cancelled; release a new one (`backend/app/modules/production/cost_estimating.py:407`).
- Errors from these services are returned as HTTP 400 with the message; a `PermissionError` as 403 (`backend/app/modules/accounts/routes/_common.py:25`).

## 13. Code observations

1. **Estimate figures are floating-point.** The estimate and line columns use `Float`, while the valuation and journal models use the Finance money type (`backend/app/modules/production/models/cost_estimate.py:59`, `backend/app/modules/accounts/models/inventory_valuation.py:35`).
2. **The overhead percentage limits differ.** The run payload allows 0 to 1000; the costing sheet row allows 0 to 500 (`backend/app/modules/accounts/routes/product_costing.py:71`, `backend/app/modules/accounts/services/co_overhead.py:50`).
3. **Rate-source values do not match the declared list.** The model declares `moving_average`, `standard`, `manual`, `none`, but the rebuild writes `average_on_date` and `current_average` (and `order_actual` for WIP). The screen labels only the four declared values, so the others show as plain text with underscores replaced by spaces and the default pill colour (`backend/app/modules/accounts/models/inventory_valuation.py:13`, `backend/app/modules/store/services/stock_asof.py:116`, `frontend/src/app/dashboard/finance/inventory/page.tsx:28`, `frontend/src/components/finance/financeUi.tsx:107`).
4. **The live Stock Value and the closing-stock rebuild use different sources.** The live value reads the balance table (on-hand, quarantine, quality and vendor quantities) and the item's current average, then standard cost. The valuation rebuilds quantities from the stock ledger as of the date and rates at the average on that date. The live tab's banner says it is what a valuation would pick up if created now (`backend/app/modules/accounts/services/inventory.py:30`, `backend/app/modules/store/services/stock_asof.py:57`, `frontend/src/app/dashboard/finance/inventory/page.tsx:82`).
5. **The estimate's `source` values `manual` and `import` are never written.** Only a release writes price history (`backend/app/modules/production/models/cost_estimate.py:42`, `backend/app/modules/production/cost_estimating.py:394`).
6. **`GET /product-costing/workstations` has no caller.** `frontend/src/lib/controllingCostingApi.ts` lists no method for it (`backend/app/modules/accounts/routes/product_costing.py:287`, `frontend/src/lib/controllingCostingApi.ts:103`).
7. **Menu names differ between messages and the screen.** The estimate messages and docstrings say "Finance › Controlling › Product Costing" or "Finance & Accounting › Product Costing"; the screen is Finance › Costing & Profitability › Cost Estimates and the permission group is "Costing & Profitability" (`backend/app/modules/production/cost_estimating.py:607`, `backend/app/modules/accounts/routes/product_costing.py:5`, `backend/app/modules/accounts/routes/product_costing.py:39`, `backend/app/core/permission_registry.py:287`).
8. **The post confirmation names only Stock-in-Hand.** The journal also debits Work-in-Progress when WIP lines exist (`frontend/src/app/dashboard/finance/inventory/page.tsx:411`, `backend/app/modules/accounts/services/inventory.py:169`).
9. **The work-order variance list computes every order in the request.** `order_variance_list` runs the full analysis for up to 200 orders per call, with no paging (`backend/app/modules/production/cost_estimating.py:625`).
10. **The release message overstates the use of the standard price.** The `standard_price_released` text says stock valuation uses the new price from the release date; the valuation uses the Store average first (section 4.10, section 7.3) (`backend/app/modules/accounts/routes/product_costing.py:238`, `backend/app/modules/store/services/stock_asof.py:116`).
11. **The estimate has no maker-checker.** The person who runs and marks an estimate may release it (section 8).
12. **A posted valuation in a closed period cannot be cancelled** until the period is reopened, because both counter-entries pass the period lock (section 7.8) (`backend/app/modules/accounts/services/inventory.py:206`, `backend/app/modules/accounts/service.py:171`).

## 14. Not built or switched off

- No ledger posting on a standard price release, on a stock receipt or on a stock issue (periodic inventory) (`backend/app/modules/production/cost_estimating.py:4`).
- Store weighted-average valuation is off by default in code, and has no screen toggle (`backend/app/modules/store/settings.py:16`).
- No scheduled job creates or posts a closing-stock valuation; a person does it each month. The scheduled jobs are listed in the [generated reference](../../03-reference/scheduled-jobs.md).
- No export or print route exists in `inventory_accounting.py` or `product_costing.py`, although the registry gives Inventory and Cost Estimates export and print actions (`backend/app/core/permission_registry.py:280`, `backend/app/core/permission_registry.py:287`).
- No lower-of-cost-and-net-realisable-value test: the rate is the average or standard cost, and a person may override a rate by hand (`backend/app/modules/accounts/services/inventory.py:1`, `backend/app/modules/accounts/services/inventory.py:138`).
- Standard price changes by hand (`manual`) and by import (`import`) are declared in the model and not built (`backend/app/modules/production/models/cost_estimate.py:42`).

## Open questions

1. Is Store weighted-average valuation switched on in production, and was the cut-over run? The default in code is off. What was checked: `backend/app/modules/store/settings.py` and the valuation engine; the live setting is data.
2. Which roles hold Product Costing Approve and Inventory Closing stock Approve? Roles are data.
3. Should the estimate's maker be barred from releasing it (observation 11)? The code checks only the permission.
4. Should the rate source values be aligned between the model, the rebuild and the screen (observation 3)?
5. Is a value-based check (lower of cost and net realisable value) intended later? The service text names AS-2 in its docstring but the code applies no such test.
