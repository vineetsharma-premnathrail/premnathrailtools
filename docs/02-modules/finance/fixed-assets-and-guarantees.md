---
doc_id: ERP-MOD-FIN-013
title: Finance - Fixed assets, depreciation, tax depreciation and bank guarantees
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, treasury users, approvers, Directors, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, backend/app/modules/accounts/routes/fixed_assets.py, backend/app/modules/accounts/routes/asset_accounting.py, backend/app/modules/accounts/routes/bank_guarantees.py, backend/app/modules/accounts/services/assets.py, backend/app/modules/accounts/services/asset_accounting.py, backend/app/modules/accounts/services/tax_depreciation.py, backend/app/modules/accounts/services/guarantees.py, backend/app/modules/accounts/models/fixed_asset.py, backend/app/modules/accounts/models/asset_accounting.py, backend/app/modules/accounts/models/bank_guarantee.py, backend/app/modules/accounts/schemas/fixed_asset.py, backend/app/modules/accounts/schemas/asset_accounting.py, backend/app/modules/accounts/schemas/bank_guarantee.py, backend/app/modules/accounts/access.py, backend/app/modules/accounts/role_events_b.py, backend/app/tasks/bank_guarantee_reminders.py, backend/app/core/features/accounts_b.py, backend/app/core/events/accounts_b.py, backend/app/core/events/direct_scheduled.py, backend/app/core/permission_registry.py, backend/app/main.py, frontend/src/app/dashboard/finance/assets/page.tsx, frontend/src/components/finance/AssetAccountingTabs.tsx, frontend/src/components/finance/GuaranteesTab.tsx, frontend/src/app/dashboard/finance/banking/page.tsx
---

# Finance - Fixed assets, depreciation, tax depreciation and bank guarantees

This document covers two registers of the Finance module. The first is the fixed-asset register: registering an asset, capitalising it from a purchase invoice line or a capital internal order, monthly depreciation (Companies Act Schedule II), disposal, retirement by scrap or sale, the register-to-ledger reconciliation, and the parallel Income-tax depreciation and deferred tax report. The second is the register of bank guarantees, letters of credit, earnest money deposits (EMD) and security deposits: the approval of an issued instrument, margin money, commission, extension, release, invocation, and the daily expiry reminders. The ledger, vouchers, vendor invoices and sales invoices are described in [general-ledger-and-accounts.md](general-ledger-and-accounts.md), [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md) and [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md). The bank account and bank statement matching are in [banking-and-reconciliation.md](banking-and-reconciliation.md). Internal orders are in [controlling-and-cost-centers.md](controlling-and-cost-centers.md). Period locks are in [period-close-and-fiscal.md](period-close-and-fiscal.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [scheduled jobs](../../03-reference/scheduled-jobs.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

Both registers belong to the Finance step at the end of the core flow. An asset is bought through Procurement and a purchase invoice, then registered here so it can be written off over its life. A bank guarantee or EMD is applied for by Finance for a customer order or tender and ties up money at the bank (`backend/app/modules/accounts/models/fixed_asset.py:18`, `backend/app/modules/accounts/models/bank_guarantee.py:9`).

## 2. Screens and tabs

### Assets

The page is `/dashboard/finance/assets` ("Fixed Assets") with the sub-tabs listed below. Each shows only when the person may view its permission-matrix key (`frontend/src/app/dashboard/finance/assets/page.tsx:32`, `frontend/src/app/dashboard/finance/assets/page.tsx:35`, `frontend/src/components/finance/FinanceNav.tsx:26`).

| Sub-tab | Permission-matrix key | Purpose | Main actions | Source |
|---|---|---|---|---|
| Register | `fixed_assets` | List of assets with cost, method, accumulated depreciation, book value, "Depreciated to", status | "+ Register asset", Edit, Dispose, Delete, status filter (Active by default, Disposed, All) | `frontend/src/app/dashboard/finance/assets/page.tsx:91`, `frontend/src/app/dashboard/finance/assets/page.tsx:173` |
| Depreciation | `depreciation` | Month preview, approval panel, list of runs with their lines | Preview, "Run depreciation", Reverse | `frontend/src/app/dashboard/finance/assets/page.tsx:416` |
| Capitalisation | `fixed_assets.capitalisation` | Purchase lines and capital orders waiting to become assets | Register asset from a line, settle an order | `frontend/src/components/finance/AssetAccountingTabs.tsx:118` |
| Retirements | `fixed_assets.retirements` | Past retirements | Retire / sell | `frontend/src/components/finance/AssetAccountingTabs.tsx:284` |
| Reconciliation | `fixed_assets.asset_reconciliation` | Register against the ledgers | "As of" date | `frontend/src/components/finance/AssetAccountingTabs.tsx:418` |
| Tax Depreciation | `tax_depreciation` | Income-tax schedule per block and deferred tax | Financial year, tax rate, "Opening WDV", map an asset to a block | `frontend/src/components/finance/AssetAccountingTabs.tsx:443` |

The page subtitle reads "Asset register, monthly depreciation (Companies Act 2013, Schedule II) and disposals." (`frontend/src/app/dashboard/finance/assets/page.tsx:54`).

**Register.** The "Register a fixed asset" sheet asks for Asset code, Name, Location, Description, Asset cost ledger, Cost centre, Accumulated depreciation ledger, Depreciation expense ledger (the last two default to Ledger Settings), Purchase date and Put to use date (both default today), Cost, Residual value, Method (Straight line (SLM) or Written-down value (WDV)), Useful life (months) for SLM or "WDV rate (% p.a.)" for WDV, and "Opening accumulated depreciation (₹)". The sheet text says: "Cost, dates and method can't change once registered, because they drive depreciation already charged." The list shows cost ledger, put to use, cost, method ("SLM <n> months" or "WDV <rate>%"), accumulated depreciation, book value, "Depreciated to" ("Not yet" when none), status; a disposed asset shows its date and proceeds. A new asset's typed data is kept as a draft in the browser (`frontend/src/app/dashboard/finance/assets/page.tsx:183`, `frontend/src/app/dashboard/finance/assets/page.tsx:190`, `frontend/src/app/dashboard/finance/assets/page.tsx:232`, `frontend/src/app/dashboard/finance/assets/page.tsx:256`, `frontend/src/app/dashboard/finance/assets/page.tsx:275`, `frontend/src/app/dashboard/finance/assets/page.tsx:295`, `frontend/src/app/dashboard/finance/assets/page.tsx:106`). Three cards show Cost, Accumulated depreciation and Net book value of the listed assets (`frontend/src/app/dashboard/finance/assets/page.tsx:264`).

The Edit dialog changes only name, description, location and cost centre, under the notice "Only descriptive fields can change. Cost, dates and method drive depreciation already charged — to correct them, dispose of the asset (or delete it if never depreciated) and register it again." The delete dialog says "Allowed only because no depreciation has been charged on it. Once depreciated, an asset stays in the register and is disposed instead." (`frontend/src/app/dashboard/finance/assets/page.tsx:325`, `frontend/src/app/dashboard/finance/assets/page.tsx:347`, `frontend/src/app/dashboard/finance/assets/page.tsx:317`).

The Dispose dialog is titled "Dispose of <code>". It states the posting in words, shows cost, accumulated depreciation, book value and "depreciated to", and asks for Disposal date, "Sale proceeds (₹)" (default 0) and "Proceeds ledger" (required when proceeds are above 0; the options list bank and cash ledgers first). The button is "Dispose & post" (`frontend/src/app/dashboard/finance/assets/page.tsx:362`, `frontend/src/app/dashboard/finance/assets/page.tsx:388`, `frontend/src/app/dashboard/finance/assets/page.tsx:404`, `frontend/src/app/dashboard/finance/assets/page.tsx:386`).

**Depreciation.** The banner explains the pro-rata by days and the catch-up. A month picker (default the current month) feeds the Preview table (Asset, From, To, Days, "Depreciation (₹)", "Book value now (₹)") and a total. The button reads "Run depreciation" for a person who may run it and "Request depreciation run" otherwise; a person without the permission sees "You need the Approve permission on Depreciation to run it." The confirm dialog is titled "Run depreciation for <month>?" with the message "Posts one journal for <total>: Dr Depreciation expense / Cr Accumulated depreciation, for every active asset with a charge due up to month end. It can only be undone by reversing this run (newest first)." A shared Approval panel for entity `accounts_depreciation_run` shows the approval of that month. The run table shows Month, Run date, Amount, Assets, Status ("Posted" or "Reversed"), Journal ("Open voucher") and a "Reverse" link that appears only on the newest posted run for a person who may reverse. Clicking a run expands its lines (Asset, Days, "Book value before (₹)", "Depreciation (₹)") (`frontend/src/app/dashboard/finance/assets/page.tsx:475`, `frontend/src/app/dashboard/finance/assets/page.tsx:481`, `frontend/src/app/dashboard/finance/assets/page.tsx:485`, `frontend/src/app/dashboard/finance/assets/page.tsx:489`, `frontend/src/app/dashboard/finance/assets/page.tsx:493`, `frontend/src/app/dashboard/finance/assets/page.tsx:524`, `frontend/src/app/dashboard/finance/assets/page.tsx:546`, `frontend/src/app/dashboard/finance/assets/page.tsx:588`). The reverse sheet asks for a required reason: "Posts a reversal journal on the run date and puts each asset's accumulated depreciation back to what it was before this run. Give the reason." (`frontend/src/app/dashboard/finance/assets/page.tsx:597`).

**Capitalisation.** A banner explains the queue. The first table "Purchase lines to capitalise" shows Invoice, Date, Vendor, Line, Ledger, "Line value", Capitalised and Open. The second table lists capital orders (Order, Name, Status, "Spend to settle", "Already settled"). A third warning list names PO lines received on a goods receipt and not yet billed, with the note "These were received on a GRN (asset item category — no store stock). They can be capitalised once the vendor's bill is booked and posted under Finance › Purchase." The empty texts are "Nothing waiting — every asset purchase is in the register." and "No capital order has unsettled spend." (`frontend/src/components/finance/AssetAccountingTabs.tsx:132`, `frontend/src/components/finance/AssetAccountingTabs.tsx:142`, `frontend/src/components/finance/AssetAccountingTabs.tsx:146`, `frontend/src/components/finance/AssetAccountingTabs.tsx:161`, `frontend/src/components/finance/AssetAccountingTabs.tsx:163`, `frontend/src/components/finance/AssetAccountingTabs.tsx:177`). The line dialog is titled "Capitalise <invoice no>" with "Cost to register (₹)" and, for a line not on an asset ledger, "Move to fixed-asset ledger"; the order dialog is "Settle <code> to a fixed asset" with the banner "Posts Dr the asset ledger and Cr each ledger the order was charged to (in proportion), tagged with the order, so the order's open spend falls by the amount settled." (`frontend/src/components/finance/AssetAccountingTabs.tsx:216`, `frontend/src/components/finance/AssetAccountingTabs.tsx:223`, `frontend/src/components/finance/AssetAccountingTabs.tsx:253`, `frontend/src/components/finance/AssetAccountingTabs.tsx:259`). Both dialogs ask for asset code, name, put-to-use date, units, location, method, life or rate, residual value and an optional Income-tax block (`frontend/src/components/finance/AssetAccountingTabs.tsx:74`).

**Retirements.** The banner says: "Retire all or part of an asset (by % of cost or by units). Depreciation is charged to the retirement date, the retired share of cost and accumulated depreciation is removed, and the gain or loss is posted. A sale also raises a draft GST tax invoice to the buyer under Finance › Sales — its revenue line clears the Asset Sale Clearing ledger once another finance user posts it." The table shows Date, Asset, Type, Share, "Cost retired", "Dep. retired", "Sale value", "Gain / (loss)", "Buyer / invoice", Journal. The "Retire / sell an asset" dialog asks for Asset, Date, Type, "Retire by" (percent or units), Percent or Units, Reason, and for a sale the Buyer (customer), "Sale value before GST (₹)", "GST rate %" and HSN; the button is "Retire & post" (`frontend/src/components/finance/AssetAccountingTabs.tsx:286`, `frontend/src/components/finance/AssetAccountingTabs.tsx:295`, `frontend/src/components/finance/AssetAccountingTabs.tsx:352`, `frontend/src/components/finance/AssetAccountingTabs.tsx:364`, `frontend/src/components/finance/AssetAccountingTabs.tsx:385`).

**Reconciliation.** A card shows "Reconciled" or "Differences". The banner says: "Register figures are the current register; run it as of today (or after the last posting) for an exact match. A difference explained by purchases waiting to be capitalised clears once they are registered on the Capitalisation tab." The table shows Ledger, What, "Ledger balance", Register, Difference, "Awaiting capitalisation", Unexplained. The empty text is "No fixed-asset ledger has a balance." (`frontend/src/components/finance/AssetAccountingTabs.tsx:419`, `frontend/src/components/finance/AssetAccountingTabs.tsx:421`, `frontend/src/components/finance/AssetAccountingTabs.tsx:424`, `frontend/src/components/finance/AssetAccountingTabs.tsx:426`).

**Tax Depreciation.** Asks for the financial year (default the current year; the value must look like `2026-27`) and the "Tax rate for deferred tax %" (default 25.168). The schedule table shows Block, Rate, "Opening WDV", "Additions ≥180 d", "Additions <180 d", Sales, Depreciation, "Closing WDV", "STCG / STCL (s.50)". A warning lists assets not yet mapped to a block, with a picker per asset. The deferred tax section shows "Book WDV (Schedule II)", "Tax WDV", "Net deferred tax liability" or "Net deferred tax asset", and the movement against the previous year. Notes say the schedule is report only and nothing is posted, and "A deferred tax asset is recognised only with reasonable certainty of future taxable income (AS 22 para 17). Post the year's charge with a journal at year end." (`frontend/src/components/finance/AssetAccountingTabs.tsx:444`, `frontend/src/components/finance/AssetAccountingTabs.tsx:479`, `frontend/src/components/finance/AssetAccountingTabs.tsx:491`, `frontend/src/components/finance/AssetAccountingTabs.tsx:517`, `frontend/src/components/finance/AssetAccountingTabs.tsx:534`, `frontend/src/components/finance/AssetAccountingTabs.tsx:549`).

### Guarantees & EMD

The register is the fifth sub-tab of Bank & Cash (`/dashboard/finance/banking`, key `guarantees`). The page also reads `?tab=guarantees`, and the bell opens that link for a guarantee notification (`frontend/src/app/dashboard/finance/banking/page.tsx:31`, `frontend/src/app/dashboard/finance/banking/page.tsx:40`, `frontend/src/components/erp/NotificationBell.tsx:110`). The register component accepts an `initialId` to open one instrument, but the page does not pass it (`frontend/src/components/finance/GuaranteesTab.tsx:59`, `frontend/src/app/dashboard/finance/banking/page.tsx:107`).

The tab shows a banner describing the flow, three cards ("Issued & Active", "Margin / Deposits Blocked", "Expiring ≤ 30 Days"; each filters the list on click), the filter menu "Direction" ("Issued & received", "Issued by us", "Received by us"), the "Open only" tick (on by default) and "+ New Instrument" for a person with create. The table columns are "BG No.", Type, "Beneficiary / Applicant", "Linked To", "Bank / Instrument No.", "Amount (₹)", Expiry (with days left or "<n> d ago"), "Claim Until", Margin and Status. A status of `submitted` also shows the approval badge. A row opens the detail dialog. The list is data-scoped (`frontend/src/components/finance/GuaranteesTab.tsx:99`, `frontend/src/components/finance/GuaranteesTab.tsx:106`, `frontend/src/components/finance/GuaranteesTab.tsx:111`, `frontend/src/components/finance/GuaranteesTab.tsx:127`, `frontend/src/components/finance/GuaranteesTab.tsx:153`, `frontend/src/components/finance/GuaranteesTab.tsx:126`).

The status labels on the screen are: `draft` "Draft", `submitted` "Awaiting approval", `approved` "Approved — apply to bank", `active` "Active", `released` "Released", `invoked` "Invoked", `cancelled` "Cancelled" (`frontend/src/components/finance/GuaranteesTab.tsx:31`).

The "New bank guarantee / LC / EMD" dialog asks Direction ("Issued by us" or "Received by us"), Instrument, "Given as" (for an EMD or security deposit: "Bank guarantee" or "Cash deposit (DD / NEFT / FDR)"), Amount, "Margin %" (default 10 for an issued guarantee that is not a deposit or LC), the customer or supplier, the name as on the instrument, our bank account, a tender, dates and purpose. An issued instrument is saved as "Save draft"; a received one is recorded with "Record" (`frontend/src/components/finance/GuaranteesTab.tsx:168`, `frontend/src/components/finance/GuaranteesTab.tsx:215`, `frontend/src/components/finance/GuaranteesTab.tsx:236`, `frontend/src/components/finance/GuaranteesTab.tsx:246`). The client refuses a missing amount with "Enter the guarantee amount." (`frontend/src/components/finance/GuaranteesTab.tsx:197`).

The detail dialog shows the status, party and bank, amount and dates, the instrument copy and the event history (Date, Event, Amount, Voucher, Details, By). Its buttons, with the permission each needs, are in section 5 (`frontend/src/components/finance/GuaranteesTab.tsx:330`).

## 3. Fixed-asset register

### Asset fields (`accounts_fixed_assets`)

| Field | Meaning and rule | Source |
|---|---|---|
| `asset_code` | Unique, up to 30 characters, typed by the user | `backend/app/modules/accounts/models/fixed_asset.py:30` |
| `name`, `description`, `location` | Text (200, free, 150) | `backend/app/modules/accounts/models/fixed_asset.py:31` |
| `asset_gl_account_id` | The cost ledger, required | `backend/app/modules/accounts/models/fixed_asset.py:33` |
| `accumulated_depreciation_gl_account_id`, `depreciation_expense_gl_account_id` | Optional; the ledger roles `accumulated_depreciation` and `depreciation_expense` apply when empty | `backend/app/modules/accounts/models/fixed_asset.py:34`, `backend/app/modules/accounts/services/assets.py:93` |
| `cost_center_id` | Optional cost centre for the depreciation expense | `backend/app/modules/accounts/models/fixed_asset.py:36` |
| `vendor_invoice_id`, `vendor_invoice_line_id`, `internal_order_id`, `capitalisation_journal_entry_id` | Origin when capitalised from a bill line or a capital order | `backend/app/modules/accounts/models/fixed_asset.py:37`, `backend/app/modules/accounts/models/fixed_asset.py:62` |
| `purchase_date`, `put_to_use_date` | Required dates; depreciation starts at the later of the put-to-use date and the day after the last charge | `backend/app/modules/accounts/models/fixed_asset.py:40` |
| `cost`, `residual_value` | Money; `cost` falls with partial retirements | `backend/app/modules/accounts/models/fixed_asset.py:42`, `backend/app/modules/accounts/models/fixed_asset.py:66` |
| `depreciation_method` | `slm` or `wdv` | `backend/app/modules/accounts/models/fixed_asset.py:13`, `backend/app/modules/accounts/models/fixed_asset.py:44` |
| `useful_life_months`, `wdv_rate_pct` | Life for SLM; annual rate for WDV | `backend/app/modules/accounts/models/fixed_asset.py:45` |
| `opening_accumulated_depreciation`, `accumulated_depreciation` | Opening figure from older books, and the running total (starts at the opening figure) | `backend/app/modules/accounts/models/fixed_asset.py:47`, `backend/app/modules/accounts/services/assets.py:70` |
| `depreciated_up_to` | Last day already charged | `backend/app/modules/accounts/models/fixed_asset.py:49` |
| `status` | `active` or `disposed` | `backend/app/modules/accounts/models/fixed_asset.py:14`, `backend/app/modules/accounts/models/fixed_asset.py:51` |
| `disposal_date`, `disposal_proceeds`, `disposal_journal_entry_id` | Set by a full disposal or full retirement | `backend/app/modules/accounts/models/fixed_asset.py:52` |
| `quantity`, `original_cost` | Units held (default 1); cost at acquisition (set to cost when empty) | `backend/app/modules/accounts/models/fixed_asset.py:68`, `backend/app/modules/accounts/services/assets.py:72` |
| `it_block_id` | The Income-tax block, for the tax schedule only | `backend/app/modules/accounts/models/fixed_asset.py:71` |
| `created_by_id` | Creator, used by the delete rule | `backend/app/modules/accounts/models/fixed_asset.py:55` |

### Status values of an asset

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `active` | Register, capitalise from a bill line, settle a capital order | `backend/app/modules/accounts/services/assets.py:66`, `backend/app/modules/accounts/models/fixed_asset.py:51` |
| `active` | `disposed` | Dispose, or a retirement of 100 percent | `backend/app/modules/accounts/services/assets.py:212`, `backend/app/modules/accounts/services/asset_accounting.py:463` |

There is no route that returns a disposed asset to `active` (`backend/app/modules/accounts/routes/fixed_assets.py:82`).

### Validation when registering (`validate_asset_fields`)

| Rule | Message | Source |
|---|---|---|
| Method | "Depreciation method must be 'slm' (straight line) or 'wdv' (written-down value)." | `backend/app/modules/accounts/services/assets.py:46` |
| SLM needs a life | "Straight-line depreciation needs the useful life in months (Schedule II, e.g. plant & machinery 15 years = 180)." | `backend/app/modules/accounts/services/assets.py:48` |
| WDV rate between 0 and 100 (exclusive) | "WDV depreciation needs an annual rate between 0 and 100% (e.g. 18.1% for plant & machinery over 15 years at 5% residual)." | `backend/app/modules/accounts/services/assets.py:50` |
| Cost above zero | "Asset cost must be greater than zero." | `backend/app/modules/accounts/services/assets.py:53` |
| Residual between 0 and cost | "Residual value must be at least zero and less than cost (Schedule II caps it at 5% of cost unless justified)." (the 5 percent cap is not enforced by code) | `backend/app/modules/accounts/services/assets.py:56` |
| Opening depreciation | "Opening accumulated depreciation can't exceed cost minus residual value." | `backend/app/modules/accounts/services/assets.py:58` |
| Dates | "An asset can't be put to use before it was bought." | `backend/app/modules/accounts/services/assets.py:60` |
| Cost ledger | "Pick the asset's cost ledger — a Fixed Assets ledger such as Plant & Machinery." (the ledger must exist and be of type `asset`) | `backend/app/modules/accounts/services/assets.py:61`, `backend/app/modules/accounts/services/assets.py:63` |
| Unique code | "Asset code '<code>' already exists." | `backend/app/modules/accounts/services/assets.py:69` |

The register entry itself posts nothing to the ledger. The purchase of the asset is booked through a purchase invoice to the cost ledger, and the register tracks life, depreciation and disposal (`backend/app/modules/accounts/models/fixed_asset.py:19`, `backend/app/modules/accounts/services/assets.py:66`).

### Routes: register and depreciation

All routes are under `/accounts/fixed-assets`. A `ValueError` of a service becomes 400 with its text (`backend/app/modules/accounts/routes/fixed_assets.py:17`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/fixed-assets` | Tab `fixed_assets` (view) | List, optional `status`, by asset code; each row adds book value and the cost ledger label | `backend/app/modules/accounts/routes/fixed_assets.py:37`, `backend/app/modules/accounts/routes/fixed_assets.py:20` |
| `POST /accounts/fixed-assets` | Tab `fixed_assets`, action `create`. Answers 201 | Register an asset; audit entry `created` | `backend/app/modules/accounts/routes/fixed_assets.py:45` |
| `PATCH /accounts/fixed-assets/{id}` | Tab `fixed_assets`, action `edit` | Change name, description, location, cost centre only; audit entry `updated`. 404 "Asset not found" | `backend/app/modules/accounts/routes/fixed_assets.py:55`, `backend/app/modules/accounts/schemas/fixed_asset.py:25` |
| `DELETE /accounts/fixed-assets/{id}` | Tab access plus `ensure_can_delete`: Delete on `fixed_assets` and only the creator (admins delete anything) | Delete an asset with no depreciation and not disposed; audit entry `deleted`. 409 "Asset '<code>' has depreciation or a disposal posted — it stays in the register. Dispose of it instead." | `backend/app/modules/accounts/routes/fixed_assets.py:68`, `backend/app/modules/accounts/routes/fixed_assets.py:73`, `backend/app/modules/accounts/routes/fixed_assets.py:75` |
| `POST /accounts/fixed-assets/{id}/dispose` | Tab `fixed_assets`, action `edit` | Simple disposal (section 6); audit entry `disposed` | `backend/app/modules/accounts/routes/fixed_assets.py:82` |
| `GET /accounts/fixed-assets/depreciation/preview?period=` | Tab `depreciation` (view) | One row per active asset in use by the month end | `backend/app/modules/accounts/routes/fixed_assets.py:94` |
| `GET /accounts/fixed-assets/depreciation/runs` | Tab `depreciation` (view) | All runs with lines, newest period first | `backend/app/modules/accounts/routes/fixed_assets.py:100` |
| `POST /accounts/fixed-assets/depreciation/runs` | Tab `depreciation`, action `approve`. Answers 201, or 202 when it waits for approval | Run depreciation through the approval engine (section 4.3) | `backend/app/modules/accounts/routes/fixed_assets.py:106` |
| `POST /accounts/fixed-assets/depreciation/runs/{id}/reverse` | Feature `reversal`, action `cancel` on tab `depreciation` (maps to tab approve) | Reverse a posted run; audit entry `reversed` | `backend/app/modules/accounts/routes/fixed_assets.py:133`, `backend/app/core/features/accounts_b.py:65` |

The fixed-asset data is not data-scoped: no `register_scoped` call covers it (`backend/app/modules/accounts/access.py:92`).

## 4. Depreciation

### 4.1 The charge

`charge_for(asset, from_date, to_date)` returns the amount and the number of days. It never charges past cost less residual (`backend/app/modules/accounts/services/assets.py:1`).

1. The start is the later of `from_date` and the put-to-use date. If the end is before the start the charge is 0 and 0 days (`backend/app/modules/accounts/services/assets.py:29`).
2. Days = end - start + 1 (inclusive) (`backend/app/modules/accounts/services/assets.py:32`).
3. The depreciable amount left is book value (cost - accumulated) less residual, rounded to 2 decimals. At 0 or less the charge is 0 (the days are still returned) (`backend/app/modules/accounts/services/assets.py:33`).
4. SLM: annual = (cost - residual) / (useful life months / 12). WDV: annual = current book value x rate / 100 (`backend/app/modules/accounts/services/assets.py:36`).
5. Charge = min(annual x days / 365, the depreciable amount left), rounded to 2 decimals. The divisor is 365 in every year, leap years included (`backend/app/modules/accounts/services/assets.py:40`).

Rule from the module header: a monthly run charges every active asset from the day after its last charge to the month end, so a missed month is caught up (`backend/app/modules/accounts/services/assets.py:6`).

### 4.2 Preview

For every active asset with a put-to-use date on or before the month end the preview returns the from date (the day after `depreciated_up_to`, or the put-to-use date), the month end, the days, the amount and the book value now. An asset with nothing due still appears with an amount of 0 (`backend/app/modules/accounts/services/assets.py:220`).

### 4.3 The run

`run_depreciation(period)` runs these steps (`backend/app/modules/accounts/services/assets.py:79`).

| Step | Rule and message | Source |
|---|---|---|
| One posted run per period | "Depreciation for <period> has already been run (<amount>). Reverse that run first to redo it." | `backend/app/modules/accounts/services/assets.py:86` |
| Month order | "Depreciation for a later month (<period>) is already posted — runs must go in month order." | `backend/app/modules/accounts/services/assets.py:88`, `backend/app/modules/accounts/services/assets.py:90` |
| Assets | Active assets whose put-to-use date is on or before the month end; those with a from date after the month end are skipped; assets with a charge of 0 are skipped | `backend/app/modules/accounts/services/assets.py:92`, `backend/app/modules/accounts/services/assets.py:97` |
| Nothing due | "No asset has depreciation due for <period> — every active asset is fully depreciated, not yet in use, or already charged." | `backend/app/modules/accounts/services/assets.py:103` |
| Simultaneous run | "Depreciation for <period> was just run by someone else — reload the page; nothing was charged twice." (a partial unique index keeps one posted run per period) | `backend/app/modules/accounts/services/assets.py:111`, `backend/app/modules/accounts/models/fixed_asset.py:82` |

For each asset the run writes a line (amount, days, book value before, previous `depreciated_up_to`), raises `accumulated_depreciation` by the amount and sets `depreciated_up_to` to the month end (`backend/app/modules/accounts/services/assets.py:115`). The run date is the month end and the total is the sum of the lines (`backend/app/modules/accounts/services/assets.py:105`, `backend/app/modules/accounts/services/assets.py:125`).

**Posting entry.** One journal is posted dated the month end, with the posting type `depreciation`, the description "Depreciation for <period> — <n> asset(s)" and the reference `depreciation_run` with the run id. Charges are grouped by the triple (expense ledger, accumulated depreciation ledger, cost centre). For each group (`backend/app/modules/accounts/services/assets.py:117`, `backend/app/modules/accounts/services/assets.py:126`):

| Line | Debit | Credit |
|---|---|---|
| Expense | The asset's depreciation expense ledger (or role `depreciation_expense`), with the cost centre; remark "Depreciation <period>" | |
| Accumulated depreciation | | The asset's accumulated depreciation ledger (or role `accumulated_depreciation`) |

The default ledgers of the roles are `depreciation_expense` "5400 Depreciation expense" and `accumulated_depreciation` "1030 Accumulated Depreciation" (`backend/app/modules/accounts/models/settings.py:29`). Amounts are rounded to 2 decimals per group. No tax is involved. The journal goes through the general posting function, so a closed period or an unopened financial year stops the run (`backend/app/modules/accounts/service.py:171`, `backend/app/modules/accounts/service.py:139`).

**Approval.** The route calls `submit_process` with the key `accounts.depreciation_run`, the entity id derived from the period (YYYYMM) and the title "Depreciation run for <period>". If the person who clicked can act on the first stage, the request is approved at once and the run is posted in the same call (201). Otherwise the call answers 202 with a message "Depreciation for <period> was submitted for approval and waits for <approvers> (<stage>). It runs as soon as it is approved." The run is executed by the approval callback `_depreciation_decided`, using the approver as creator, when the outcome is `approved`; other outcomes do nothing (`backend/app/modules/accounts/routes/fixed_assets.py:109`, `backend/app/modules/accounts/routes/fixed_assets.py:114`, `backend/app/modules/accounts/access.py:276`, `backend/app/modules/accounts/access.py:306`, `backend/app/modules/accounts/access.py:456`). When the call waits, the event `depreciation_requested` (bell only by default) is fired to holders of Depreciation approve, skipping the stage approvers (`backend/app/modules/accounts/routes/fixed_assets.py:116`, `backend/app/core/events/accounts_b.py:25`).

The transaction type is registered as "Depreciation run", tab key `depreciation`, with one default stage "Depreciation approver" (holders of Depreciation approve), `allow_self_approval=True`, `require_permission=True` and `distinct_approvers=False` (`backend/app/modules/accounts/access.py:542`, `backend/app/modules/accounts/access.py:550`). Because the route itself requires the approve action, a person who reaches the route normally holds the permission that makes them an approver of the default stage, so the 202 path happens when the workflow has been customised. Which workflow is live is in Open questions.

### 4.4 Reversal

| Rule | Message | Source |
|---|---|---|
| Only a posted run | "Only a posted depreciation run can be reversed." | `backend/app/modules/accounts/services/assets.py:140` |
| Newest first | "Reverse the later run for <period> first — runs are undone newest first." | `backend/app/modules/accounts/services/assets.py:142`, `backend/app/modules/accounts/services/assets.py:144` |
| No disposed asset | "Asset '<code>' has since been disposed — its depreciation can't be reversed." | `backend/app/modules/accounts/services/assets.py:147` |
| No retired asset | "Part of asset '<code>' has since been retired — its earlier depreciation can't be reversed." | `backend/app/modules/accounts/services/assets.py:150` |

For each line the asset's accumulated depreciation goes back by the line amount and `depreciated_up_to` to its previous value. The journal is reversed with the reason typed, dated the run date, and the run becomes `reversed` (`backend/app/modules/accounts/services/assets.py:152`, `backend/app/modules/accounts/services/assets.py:154`, `backend/app/modules/accounts/services/assets.py:155`). The reverse audit text is "<user> reversed depreciation for <period>: <reason>" (`backend/app/modules/accounts/routes/fixed_assets.py:138`).

### Run status values

| Value | Meaning | Source |
|---|---|---|
| `posted` | The run is in the books | `backend/app/modules/accounts/models/fixed_asset.py:15`, `backend/app/modules/accounts/models/fixed_asset.py:90` |
| `reversed` | Undone; stays for the audit trail and the month can be run again | `backend/app/modules/accounts/models/fixed_asset.py:75` |

## 5. Capitalisation and settlement

### Capitalisation queue

`capitalisation_queue` lists posted vendor invoice lines that waited to be capitalised and capital orders with unsettled spend (`backend/app/modules/accounts/services/asset_accounting.py:108`).

- A line is a candidate when its ledger is a posting asset ledger under the group head "Property, Plant and Equipment" (schedule head `ppe`; the accumulated depreciation ledgers and the CWIP ledger are excluded), or its Item Master item has the type `asset`, or its PO line has the category `asset` (`backend/app/modules/accounts/services/asset_accounting.py:67`, `backend/app/modules/accounts/services/asset_accounting.py:117`, `backend/app/modules/accounts/models/account_group.py:20`).
- The value of a line is its taxable amount. `capitalised` is the sum of the original costs of assets already registered from that line. `remaining` = value - capitalised; a line with 0.01 or less remaining is dropped (`backend/app/modules/accounts/services/asset_accounting.py:78`, `backend/app/modules/accounts/services/asset_accounting.py:125`, `backend/app/modules/accounts/services/asset_accounting.py:47`).
- Capital internal orders: for each order of type `capital` the balance by ledger of every posted journal line tagged with the order; the total above 0.01 is the spend to settle, and the already-settled amount is the original cost of assets from that order (`backend/app/modules/accounts/services/asset_accounting.py:93`).
- "Received, not invoiced": PO lines of category `asset` accepted on completed goods receipts (accepted less returned quantity) whose vendor bill is not yet posted, with an estimated value at the PO rate (`backend/app/modules/accounts/services/asset_accounting.py:157`). Each row carries `po_number` and `tally_po_number`; the "PO" column of the table "Asset PO lines received, bill not posted yet" shows the Tally number first with the portal number beneath it once the Tally PO is uploaded, and the number opens the purchase order (`backend/app/modules/accounts/services/asset_accounting.py:191`, `backend/app/modules/accounts/services/asset_accounting.py:192`, `frontend/src/components/finance/AssetAccountingTabs.tsx:177`, `frontend/src/components/finance/AssetAccountingTabs.tsx:183`).

### Capitalise a bill line

`create_asset_from_invoice_line` (`backend/app/modules/accounts/services/asset_accounting.py:198`).

| Rule | Message | Source |
|---|---|---|
| Line exists | "That purchase-invoice line was not found — reload the capitalisation queue." | `backend/app/modules/accounts/services/asset_accounting.py:204` |
| Bill posted | "Invoice '<no>' isn't posted yet — an asset is capitalised only from a posted bill." | `backend/app/modules/accounts/services/asset_accounting.py:207` |
| Cost | The cost typed, or all that remains. "Asset cost must be greater than zero." and "Line <n> of invoice '<no>' has only <x> left to capitalise (line value <y>); can't register <z>." (tolerance 0.01) | `backend/app/modules/accounts/services/asset_accounting.py:210`, `backend/app/modules/accounts/services/asset_accounting.py:213` |
| Asset ledger | A line on a non-asset ledger needs a chosen asset ledger: "Line <n> of invoice '<no>' was booked to a non-asset ledger — pick the fixed-asset ledger to move it to (a reclassification journal is posted)." | `backend/app/modules/accounts/services/asset_accounting.py:218` |
| Same ledger | A line already on an asset ledger must stay on it: "The bill already debited a fixed-asset ledger — the asset must sit on that same ledger, or the register and the ledger won't agree. Reclassify with a journal first if it is wrong." | `backend/app/modules/accounts/services/asset_accounting.py:221` |

Dates default to the invoice date. The register entry is created with the normal validation (section 3). When the line was not on an asset ledger a reclassification journal is posted (posting type `asset_capitalisation`, voucher type `journal`, reference `asset_capitalisation` with the asset id), dated the later of the invoice date and the purchase date (`backend/app/modules/accounts/services/asset_accounting.py:224`, `backend/app/modules/accounts/services/asset_accounting.py:232`):

| Debit | Credit |
|---|---|
| The asset ledger (cost) | The ledger the line was booked to (with the line's cost centre and internal order) |

A line already on an asset ledger posts no journal, since the bill already debited the ledger (`backend/app/modules/accounts/services/asset_accounting.py:8`).

### Settle a capital order

`settle_internal_order` (`backend/app/modules/accounts/services/asset_accounting.py:261`).

| Rule | Message | Source |
|---|---|---|
| Order exists | "Internal order not found." | `backend/app/modules/accounts/services/asset_accounting.py:268` |
| Capital type only | "Internal order <code> is a '<type>' order — only a capital order is settled into a fixed asset (maintenance / IT / training spend stays an expense)." | `backend/app/modules/accounts/services/asset_accounting.py:269` |
| Something to settle | "Internal order <code> has no unsettled spend up to <date> — book the purchases against the order first (Purchase invoice line › Internal order)." | `backend/app/modules/accounts/services/asset_accounting.py:276` |
| Amount | Between 0.01 and the total: "Settle between 0.01 and <total> (the order's spend still to settle)." The amount defaults to the total | `backend/app/modules/accounts/services/asset_accounting.py:278`, `backend/app/modules/accounts/services/asset_accounting.py:280` |
| Asset ledger | Must be a PPE ledger: "Pick the fixed-asset ledger the order is settled to (a ledger under Property, Plant and Equipment)." | `backend/app/modules/accounts/services/asset_accounting.py:282` |

The journal (posting type `asset_capitalisation`, dated the settlement date): Dr the asset ledger for the amount; Cr each ledger the order was charged to, in proportion to its balance, each tagged with the order and its cost centre. The last ledger takes the rounding remainder; a negative balance is debited. Dates of the asset default to the settlement date (`backend/app/modules/accounts/services/asset_accounting.py:284`, `backend/app/modules/accounts/services/asset_accounting.py:290`, `backend/app/modules/accounts/services/asset_accounting.py:303`).

### Routes

All routes are under `/accounts/asset-accounting` (`backend/app/modules/accounts/routes/asset_accounting.py:25`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /capitalisation-queue` | Feature `capitalisation`, view on tab `fixed_assets` | The queue | `backend/app/modules/accounts/routes/asset_accounting.py:45` |
| `POST /capitalise/invoice-line` | Feature `capitalisation`, create. Answers 201 | Register an asset from a bill line; audit entry `created` | `backend/app/modules/accounts/routes/asset_accounting.py:54` |
| `POST /capitalise/internal-order` | Feature `capitalisation`, create. Answers 201 | Settle a capital order into an asset | `backend/app/modules/accounts/routes/asset_accounting.py:67` |
| `GET /reconciliation?as_of=` | Feature `asset_reconciliation`, view | Register against ledgers | `backend/app/modules/accounts/routes/asset_accounting.py:80` |
| `GET /retirements?fixed_asset_id=` | Feature `retirements`, view | Retirements, newest first | `backend/app/modules/accounts/routes/asset_accounting.py:88` |
| `POST /assets/{id}/retire` | Feature `retirements`, create (inherits tab edit). Answers 201 | Retire or sell | `backend/app/modules/accounts/routes/asset_accounting.py:97` |
| `PATCH /assets/{id}/tax-block` | Tab `tax_depreciation`, action `edit` | Map an asset to an Income-tax block, or clear it | `backend/app/modules/accounts/routes/asset_accounting.py:110` |
| `GET /it-blocks` | Tab `tax_depreciation` (view) | List blocks with the number of assets | `backend/app/modules/accounts/routes/asset_accounting.py:132` |
| `POST /it-blocks` | Tab `tax_depreciation`, action `edit`. Answers 201 | Add a block | `backend/app/modules/accounts/routes/asset_accounting.py:142` |
| `PATCH /it-blocks/{id}` | Tab `tax_depreciation`, action `edit` | Change name, rate, active flag | `backend/app/modules/accounts/routes/asset_accounting.py:157` |
| `PUT /it-blocks/{id}/opening` | Tab `tax_depreciation`, action `edit` | Set the opening WDV of a block for a financial year | `backend/app/modules/accounts/routes/asset_accounting.py:173` |
| `GET /it-schedule?fy=` | Tab `tax_depreciation` (view) | The tax depreciation schedule | `backend/app/modules/accounts/routes/asset_accounting.py:193` |
| `GET /deferred-tax?fy=&tax_rate_pct=` | Tab `tax_depreciation` (view) | The deferred tax report | `backend/app/modules/accounts/routes/asset_accounting.py:200` |

Features of the register (`backend/app/core/features/accounts_b.py:50`): `capitalisation` "Capitalisation" (sub-tab; view, create), `retirements` "Retirements" (sub-tab; view, create mapped to tab edit), `asset_reconciliation` "Asset reconciliation" (sub-tab; view). Feature `reversal` "Reverse depreciation runs" of tab `depreciation` has view and cancel mapped to tab approve (`backend/app/core/features/accounts_b.py:63`).

The reconciliation is the register compared with the ledgers, per fixed-asset ledger and per accumulated depreciation ledger, as of a date (default today) (`backend/app/modules/accounts/services/asset_accounting.py:311`).

| Row kind | GL figure | Register figure | Source |
|---|---|---|---|
| `cost` | Ledger balance as of the date | Sum of `cost` of active assets on that ledger | `backend/app/modules/accounts/services/asset_accounting.py:336`, `backend/app/modules/accounts/services/asset_accounting.py:327` |
| `accumulated_depreciation` | The credit balance of the ledger (shown positive) | Sum of `accumulated_depreciation` of active assets using it (the role default when the asset has none) | `backend/app/modules/accounts/services/asset_accounting.py:346`, `backend/app/modules/accounts/services/asset_accounting.py:328` |

Each row has `difference`, `awaiting_capitalisation` (the remaining value of queue lines on that ledger), `unexplained` = difference - awaiting, and `ok` when the absolute difference is under 0.5. `is_reconciled` is true when every row is ok. Rows with a zero ledger balance and a zero register are left out. The register figures are the register's current values and are not restricted to the date (`backend/app/modules/accounts/services/asset_accounting.py:341`, `backend/app/modules/accounts/services/asset_accounting.py:358`, `backend/app/modules/accounts/services/asset_accounting.py:311`).

## 6. Disposal and retirement

### Simple disposal (Register > Dispose)

`dispose_asset` disposes the whole asset in one journal (`backend/app/modules/accounts/services/assets.py:160`).

| Rule | Message | Source |
|---|---|---|
| Asset exists | "Asset not found." | `backend/app/modules/accounts/services/assets.py:166` |
| Active only | "Asset '<code>' is already <status>." | `backend/app/modules/accounts/services/assets.py:168` |
| Date not before use | "Disposal can't be before the asset was put to use." | `backend/app/modules/accounts/services/assets.py:170` |
| After depreciation | "Depreciation is already charged up to <date> — dispose after that date, or reverse the later run." (disposal on or before `depreciated_up_to` is refused) | `backend/app/modules/accounts/services/assets.py:172` |
| Proceeds not negative | "Sale proceeds can't be negative." | `backend/app/modules/accounts/services/assets.py:175` |
| Ledger for proceeds | "Pick the ledger the sale money went to (the bank, or the buyer's ledger if not yet received)." | `backend/app/modules/accounts/services/assets.py:177` |
| Not a control ledger | "'<code> — <name>' is a party control ledger — a sale to a buyer goes through Retire / Sell (it raises the GST invoice to the customer). Use the bank ledger here only when the money is already in." | `backend/app/modules/accounts/services/assets.py:181` |

Posting entry: catch-up depreciation to the disposal date is charged first when above 0 (Dr depreciation expense ledger with the asset's cost centre, Cr accumulated depreciation ledger). Then all accumulated depreciation is debited to the accumulated depreciation ledger, the proceeds are debited to the chosen ledger when above 0, the cost is credited to the asset's cost ledger, and the difference between proceeds and book value goes to the role `asset_disposal_gain` (credit) or `asset_disposal_loss` (debit). The journal has the posting type `asset_disposal`, is dated the disposal date, has the description "Disposal of <code> <name> — proceeds <x>, book value <y>" and the reference `fixed_asset` with the asset id. No GST is raised: this path books no tax on the sale (`backend/app/modules/accounts/services/assets.py:187`, `backend/app/modules/accounts/services/assets.py:191`, `backend/app/modules/accounts/services/assets.py:194`, `backend/app/modules/accounts/services/assets.py:201`, `backend/app/modules/accounts/services/assets.py:207`).

| Line | Debit | Credit |
|---|---|---|
| Catch-up expense | Depreciation expense ledger | |
| Catch-up accumulated | | Accumulated depreciation ledger |
| Remove accumulated | Accumulated depreciation ledger (all of it, when above 0) | |
| Proceeds | The ledger picked (when proceeds above 0) | |
| Remove cost | | Asset cost ledger (full cost) |
| Gain | | `asset_disposal_gain` (when proceeds exceed book value) |
| Loss | `asset_disposal_loss` (when book value exceeds proceeds) | |

The ledger roles default to `asset_disposal_gain` "4120 Profit on Sale of Fixed Assets" and `asset_disposal_loss` "5610 Loss on Sale of Fixed Assets" (`backend/app/modules/accounts/models/settings.py:31`). After posting, the asset gets the new accumulated depreciation, `depreciated_up_to` and `disposal_date` set to the disposal date, `disposal_proceeds`, `disposal_journal_entry_id` and the status `disposed`. The audit text is "<user> disposed of asset '<code>' for <proceeds>." (`backend/app/modules/accounts/services/assets.py:210`, `backend/app/modules/accounts/routes/fixed_assets.py:88`).

### Retirement (Retirements > Retire / sell)

`retire_asset` handles a scrap or a sale, in full or in part, by percentage or by units (`backend/app/modules/accounts/services/asset_accounting.py:362`).

| Rule | Message | Source |
|---|---|---|
| Type | "Retirement type must be 'scrap' (written off, no buyer) or 'sale' (sold to a customer)." | `backend/app/modules/accounts/services/asset_accounting.py:369` |
| Active asset | "Asset not found." / "Asset '<code>' is already <status>." | `backend/app/modules/accounts/services/asset_accounting.py:372`, `backend/app/modules/accounts/services/asset_accounting.py:374` |
| Date | "An asset can't be retired before it was put to use." and "Depreciation is already charged up to <date> — retire after that date, or reverse the later depreciation run first." | `backend/app/modules/accounts/services/asset_accounting.py:376`, `backend/app/modules/accounts/services/asset_accounting.py:378` |
| Units | Between 0 and the units held: "Asset '<code>' holds <n> unit(s) — retire between 1 and <n>." | `backend/app/modules/accounts/services/asset_accounting.py:383` |
| Percent | Above 0 and at most 100 (default 100): "Retire a percentage between 0 and 100 of the asset (100 = the whole asset)." | `backend/app/modules/accounts/services/asset_accounting.py:388` |
| Sale needs a buyer | "Pick the customer buying the asset — a sale of a used asset is a taxable supply and needs a tax invoice." | `backend/app/modules/accounts/services/asset_accounting.py:397` |
| Sale value | "Enter the sale value (before GST). If nothing is received, retire it as scrap." | `backend/app/modules/accounts/services/asset_accounting.py:399` |
| GST rate | "Enter the GST rate on the sale (the rate of the goods, e.g. 18% for machinery)." | `backend/app/modules/accounts/services/asset_accounting.py:401` |
| Scrap has no value | "Scrap has no sale value — if a scrap dealer pays for it, record it as a sale to that buyer." | `backend/app/modules/accounts/services/asset_accounting.py:403` |
| Reason | "Give the reason for the retirement (e.g. obsolete, damaged beyond repair, sold) — it goes on the audit trail." | `backend/app/modules/accounts/services/asset_accounting.py:405` |

Arithmetic (`backend/app/modules/accounts/services/asset_accounting.py:407`):

- Catch-up depreciation is charged on the whole asset from the day after the last charge to the retirement date.
- Accumulated depreciation after the catch-up = current + catch-up.
- Retired cost = whole cost for a full retirement, otherwise cost x share. Retired accumulated depreciation = whole accumulated for a full retirement, otherwise accumulated x share. Book value of the retired share = retired cost - retired accumulated.
- Gain or loss = sale value - book value (positive gain).

Posting entry: a row `accounts_asset_retirements` is created first (status `posted`), then one journal with the posting type `asset_disposal`, dated the retirement date, the reference `asset_retirement` with the retirement id and the description "Sale|Scrapping of [<pct>% of ]<code> <name> — book value <x>, sale value <y>" (`backend/app/modules/accounts/services/asset_accounting.py:417`, `backend/app/modules/accounts/services/asset_accounting.py:426`, `backend/app/modules/accounts/services/asset_accounting.py:440`).

| Line | Debit | Credit |
|---|---|---|
| Catch-up depreciation (when above 0) | Depreciation expense ledger | Accumulated depreciation ledger |
| Retired accumulated depreciation (when above 0) | Accumulated depreciation ledger | |
| Sale value (sale only) | Role `asset_sale_clearing` | |
| Retired cost | | The asset's cost ledger |
| Gain | | `asset_disposal_gain` |
| Loss | `asset_disposal_loss` | |

The default of the clearing role is "1190 Asset Sale Clearing (sale value until the buyer's invoice is posted)" (`backend/app/modules/accounts/models/settings.py:47`).

For a sale, a sales invoice is created in the same call through the normal invoice service, as a draft: customer, the retirement date, one line "Sale of used asset <code> — <name>" with the quantity (units retired, or 1), the rate (sale value / quantity), the GST rate, the HSN and the revenue ledger set to `asset_sale_clearing`, and the narration "Sale of fixed asset <code> (<text>). Revenue line clears Asset Sale Clearing." The invoice id is stored on the retirement. Once another finance user posts that invoice (maker-checker), the clearing ledger returns to zero and the customer owes the sale value plus GST (`backend/app/modules/accounts/services/asset_accounting.py:445`, `backend/app/modules/accounts/services/asset_accounting.py:23`). The invoice posting, GST and approval are in [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md) and [gst-and-tax.md](gst-and-tax.md).

After posting, the asset: accumulated depreciation = accumulated after catch-up - retired accumulated; cost reduced by the retired cost; residual value reduced to residual x (1 - share) (0 for a full retirement); quantity 0 for a full retirement, otherwise reduced by the units retired; `depreciated_up_to` = retirement date. A full retirement also sets `status = disposed`, `disposal_date`, `disposal_proceeds` and `disposal_journal_entry_id` (`backend/app/modules/accounts/services/asset_accounting.py:457`).

The audit text reads "<user> sold|scrapped <pct>% of the asset (cost <x>, gain|loss <y>)." (`backend/app/modules/accounts/routes/asset_accounting.py:102`).

Retirement status values are `posted` and `reversed`. Only `posted` is ever written (section 12) (`backend/app/modules/accounts/models/asset_accounting.py:16`).

## 7. Tax depreciation and deferred tax

This is a report only: it posts nothing, and the books keep the Schedule II depreciation (`backend/app/modules/accounts/services/tax_depreciation.py:1`).

### Blocks and openings

An Income-tax block (`accounts_it_asset_blocks`) has a unique code (up to 20 characters), a name, a rate in percent and an active flag. Depreciation is on the block's written-down value, never per asset. The opening WDV of a block for a financial year (`accounts_it_block_balances`, unique per block and year) is entered once, from the last tax audit report, for the first year the portal computes; later years carry the computed closing WDV forward, and a stored opening for a year always wins (`backend/app/modules/accounts/models/asset_accounting.py:51`, `backend/app/modules/accounts/models/asset_accounting.py:65`, `backend/app/modules/accounts/services/tax_depreciation.py:144`).

| Rule | Message | Source |
|---|---|---|
| Block rate | 400 "The block rate must be between 0 and 100% (e.g. 15 for plant & machinery)." (above 0 and up to 100) | `backend/app/modules/accounts/routes/asset_accounting.py:137` |
| Unique code | 400 "Block code '<code>' is blank or already used — pick another code." The code is trimmed and upper-cased | `backend/app/modules/accounts/routes/asset_accounting.py:146` |
| Opening WDV | 400 "Opening WDV can't be negative — enter the block's WDV from the last tax audit report." | `backend/app/modules/accounts/routes/asset_accounting.py:179` |
| Unknown block | 404 "Income-tax block not found — reload the page." | `backend/app/modules/accounts/routes/asset_accounting.py:162` |
| Mapping an asset | 404 "Asset not found — reload the register." and 400 "That Income-tax block doesn't exist — pick it again from the list." | `backend/app/modules/accounts/routes/asset_accounting.py:115`, `backend/app/modules/accounts/routes/asset_accounting.py:117` |
| Financial year code | "'<code>' isn't a financial year — use the FY code, e.g. 2026-27." (a code that matches no company year is read as April to March from its first four digits) | `backend/app/modules/accounts/services/tax_depreciation.py:41`, `backend/app/modules/accounts/services/tax_depreciation.py:53` |

### The schedule

For each block and year (`backend/app/modules/accounts/services/tax_depreciation.py:95`).

1. Additions are assets of the block put to use in the year, at their original cost. If the days used in the year (to the year end, inclusive) are fewer than 180 (`HALF_RATE_DAYS`) the cost goes to the half-rate base, otherwise to the full-rate base (`backend/app/modules/accounts/services/tax_depreciation.py:32`, `backend/app/modules/accounts/services/tax_depreciation.py:99`).
2. Deductions are the sale values of posted retirements of the block's assets in the year, plus the proceeds of legacy full disposals made before retirements existed (assets disposed in the year with no retirement row) (`backend/app/modules/accounts/services/tax_depreciation.py:76`).
3. Full-rate base = opening + full-rate additions - deductions. If it is negative the shortfall reduces the half-rate base, and a still-negative half-rate base is a short-term capital gain (section 50) with a base of 0 (`backend/app/modules/accounts/services/tax_depreciation.py:111`).
4. If no asset is left in the block at year end but a WDV remains (and there were sales or an opening) the remaining base is a short-term capital loss and no depreciation is allowed (`backend/app/modules/accounts/services/tax_depreciation.py:120`).
5. Depreciation = full base x rate / 100 + half base x rate / 200. Closing WDV = bases - depreciation. All rounded to 2 decimals (`backend/app/modules/accounts/services/tax_depreciation.py:127`).

Additional depreciation under section 32(1)(iia) is not computed (`backend/app/modules/accounts/services/tax_depreciation.py:21`). The schedule walks forward from the earliest year the block has an asset or a stored opening, to the requested year (at most 80 years) (`backend/app/modules/accounts/services/tax_depreciation.py:155`). The report lists blocks that have any figure or that are active, with totals, and the active assets not mapped to any block (`unmapped_assets`) (`backend/app/modules/accounts/services/tax_depreciation.py:169`).

### Deferred tax

For each block at the year end: book WDV (Schedule II net book value on that date, computed from posted runs and retirements and not from today's register) minus tax WDV is the timing difference; deferred tax = difference x tax rate / 100; the nature is "DTL" when the difference is positive and "DTA" when negative. The default tax rate is 25.168 percent (22 percent under section 115BAA plus 10 percent surcharge plus 4 percent cess); a rate outside 0 to 100 is refused ("The tax rate must be between 0 and 100% (25.168% for a company under Sec 115BAA)."). The report also gives the previous year's net and the movement (the P&L charge or credit), and the book value of unmapped assets, which is left out of the deferred tax (`backend/app/modules/accounts/services/tax_depreciation.py:33`, `backend/app/modules/accounts/services/tax_depreciation.py:183`, `backend/app/modules/accounts/services/tax_depreciation.py:202`, `backend/app/modules/accounts/services/tax_depreciation.py:208`, `backend/app/modules/accounts/services/tax_depreciation.py:227`).

## 8. Bank guarantees, LCs, EMD and security deposits

### Concepts

An issued instrument is one the firm gives (PBG, ABG, EMD, SD, bid bond, warranty guarantee, LC). A received instrument is one the firm holds (a supplier's guarantee). The register keeps the instrument, its approval, its margin and commission postings, its extensions and its closure (`backend/app/modules/accounts/models/bank_guarantee.py:9`, `backend/app/modules/accounts/services/guarantees.py:1`).

| Value set | Values | Source |
|---|---|---|
| Direction | `issued`, `received` | `backend/app/modules/accounts/models/bank_guarantee.py:14` |
| Instrument type | `pbg` "Performance bank guarantee (PBG)", `abg` "Advance bank guarantee (ABG)", `emd` "Earnest money deposit (EMD)", `security_deposit` "Security deposit (SD)", `bid_bond` "Bid bond", `warranty` "Warranty / defect-liability guarantee", `lc` "Letter of credit (LC)" | `backend/app/modules/accounts/models/bank_guarantee.py:15` |
| Form | `bank_guarantee` (bank issues it against a margin), `lc`, `deposit` (the money itself is deposited with the beneficiary; the full amount is the margin) | `backend/app/modules/accounts/models/bank_guarantee.py:29` |
| Margin status | `none`, `placed`, `released`, `consumed` | `backend/app/modules/accounts/models/bank_guarantee.py:39` |
| Event type | `created`, `submitted`, `approved`, `rejected`, `issued`, `extended`, `margin_placed`, `margin_released`, `commission`, `released`, `invoked`, `cancelled`, `document` | `backend/app/modules/accounts/models/bank_guarantee.py:40` |

### Fields (`accounts_bank_guarantees`)

| Field | Meaning | Source |
|---|---|---|
| `bg_number` | Unique number `BG/<FY>/<NNNN>` | `backend/app/modules/accounts/models/bank_guarantee.py:48` |
| `direction`, `instrument_type`, `instrument_form` | As above | `backend/app/modules/accounts/models/bank_guarantee.py:49` |
| `instrument_number` | The bank's own number, up to 80 characters, known once issued | `backend/app/modules/accounts/models/bank_guarantee.py:53` |
| `status` | See section 8.1 | `backend/app/modules/accounts/models/bank_guarantee.py:54` |
| `bank_account_id` | Our bank account (margin, commission and refunds move through it) | `backend/app/modules/accounts/models/bank_guarantee.py:58` |
| `issuing_bank_name`, `issuing_bank_branch` | The bank as printed on the instrument (received instruments) | `backend/app/modules/accounts/models/bank_guarantee.py:61` |
| `customer_id`, `vendor_id`, `sales_order_id`, `tender_id`, `purchase_order_id` | Links. The response adds `purchase_order_number` (portal number) and `purchase_order_tally_number` (Tally number, null before the Tally PO is uploaded). The "Linked to" line in the list and the "Linked to" row of the guarantee detail show the PO with the Tally number first, as "1234 (PO-2026-0015)" in the detail and with the portal number small beside it in the list | `backend/app/modules/accounts/models/bank_guarantee.py:64`, `backend/app/modules/accounts/routes/bank_guarantees.py:56`, `backend/app/modules/accounts/routes/bank_guarantees.py:68`, `backend/app/modules/accounts/routes/bank_guarantees.py:69`, `backend/app/modules/accounts/schemas/bank_guarantee.py:164`, `frontend/src/components/finance/GuaranteesTab.tsx:55`, `frontend/src/components/finance/GuaranteesTab.tsx:145`, `frontend/src/components/finance/GuaranteesTab.tsx:363` |
| `counterparty_name` | Beneficiary (issued) or applicant (received) as named on the instrument | `backend/app/modules/accounts/models/bank_guarantee.py:71` |
| `amount`, `currency` | Money and currency text (default `INR`); no exchange handling | `backend/app/modules/accounts/models/bank_guarantee.py:73` |
| `issue_date`, `expiry_date`, `claim_expiry_date` | Dates; the claim date is the last day the beneficiary may still claim | `backend/app/modules/accounts/models/bank_guarantee.py:75` |
| `margin_percent`, `margin_amount`, `margin_status`, `margin_gl_account_id` | Margin; empty ledger means the role default | `backend/app/modules/accounts/models/bank_guarantee.py:80` |
| `commission_rate`, `commission_total` | Rate (informational) and total booked | `backend/app/modules/accounts/models/bank_guarantee.py:86` |
| `purpose`, `remarks`, `document_name`, `document_path` | Text and the scanned instrument copy | `backend/app/modules/accounts/models/bank_guarantee.py:89` |
| `closed_on`, `invoked_amount`, `closure_reason` | Closure data | `backend/app/modules/accounts/models/bank_guarantee.py:94` |
| `created_by_id`, `approved_by_id` | Creator and the person whose approval completed the engine step | `backend/app/modules/accounts/models/bank_guarantee.py:97` |

The history of an instrument is kept in `accounts_bank_guarantee_events` (event type, date, amount, old and new expiry and claim dates, voucher id, journal id, notes, user) (`backend/app/modules/accounts/models/bank_guarantee.py:105`).

### 8.1 Status values and transitions

The screen labels are in section 2. Statuses `draft`, `submitted`, `approved`, `active` are the open statuses (`backend/app/modules/accounts/models/bank_guarantee.py:33`, `backend/app/modules/accounts/models/bank_guarantee.py:34`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new, issued) | `draft` | Create | `backend/app/modules/accounts/services/guarantees.py:154` |
| (new, received) | `active` | Create (recorded straight into the register) | `backend/app/modules/accounts/services/guarantees.py:154` |
| `draft` | `submitted` | Send for approval (issued, draft only) | `backend/app/modules/accounts/services/guarantees.py:186` |
| `submitted` | `approved` | Final approval in the approval engine; the approver is stored in `approved_by_id` | `backend/app/modules/accounts/services/guarantees.py:205` |
| `submitted` | `draft` | An approver rejects or returns it; the reason goes on the event | `backend/app/modules/accounts/services/guarantees.py:208` |
| `approved` | `active` | "Mark Issued by Bank" with the bank's instrument number | `backend/app/modules/accounts/services/guarantees.py:247` |
| `active` | `released` | Release (instrument returned or claim period over) | `backend/app/modules/accounts/services/guarantees.py:340` |
| `active` | `invoked` | Record invocation | `backend/app/modules/accounts/services/guarantees.py:354` |
| `draft`, `submitted`, `approved` (or a received `active`) | `cancelled` | Cancel | `backend/app/modules/accounts/services/guarantees.py:401` |

The engine callback acts only when the instrument is still `submitted` (`backend/app/modules/accounts/services/guarantees.py:203`). A `cancelled`, `released` or `invoked` instrument is closed and cannot be edited (`backend/app/modules/accounts/services/guarantees.py:168`).

### 8.2 Validation (`_validate`, on create, edit and submit)

| Rule | Message | Source |
|---|---|---|
| Direction | "Direction must be one of: issued, received." | `backend/app/modules/accounts/services/guarantees.py:105` |
| Type | "Unknown instrument type '<type>' — use one of: <keys>." | `backend/app/modules/accounts/services/guarantees.py:107` |
| LC form | An LC always takes the form `lc` | `backend/app/modules/accounts/services/guarantees.py:108` |
| Form | "Form must be one of: bank_guarantee, lc, deposit." | `backend/app/modules/accounts/services/guarantees.py:111` |
| Deposit type | "Only an EMD or a security deposit can be paid as a cash deposit (DD / NEFT / pledged FDR); a PBG, ABG, bid bond or warranty guarantee is a bank guarantee." | `backend/app/modules/accounts/services/guarantees.py:113` |
| Amount | "The guarantee amount must be greater than zero." (amount is rounded to 2 decimals; the API also requires an amount above 0) | `backend/app/modules/accounts/services/guarantees.py:116`, `backend/app/modules/accounts/schemas/bank_guarantee.py:39` |
| Expiry | "The expiry date (<date>) is before the issue date (<date>)." | `backend/app/modules/accounts/services/guarantees.py:119` |
| Claim period | "The claim period can't end (<date>) before the guarantee expires (<date>) — leave it blank if there is no separate claim period." | `backend/app/modules/accounts/services/guarantees.py:121` |
| Our bank (issued) | "Pick our bank account the instrument is issued from (margin, commission and refunds move through it)."; "'<name>' is a cash account — guarantees, LCs and deposits go through a bank account."; "Bank account '<name>' is <status> — pick an active one." | `backend/app/modules/accounts/services/guarantees.py:86`, `backend/app/modules/accounts/services/guarantees.py:89`, `backend/app/modules/accounts/services/guarantees.py:91` |
| Beneficiary (issued) | "Name the beneficiary — pick the customer, or type the beneficiary as printed on the instrument." | `backend/app/modules/accounts/services/guarantees.py:126` |
| Deposit margin | For the form `deposit` the margin is 100 percent and equals the amount | `backend/app/modules/accounts/services/guarantees.py:128` |
| Margin percent | Between 0 and 100: "Margin % must be between 0 and 100."; the margin amount is then amount x percent / 100 | `backend/app/modules/accounts/services/guarantees.py:130`, `backend/app/modules/accounts/services/guarantees.py:132` |
| Margin amount | "The margin (<x>) must be between 0 and the guarantee amount (<y>)." | `backend/app/modules/accounts/services/guarantees.py:135` |
| Applicant (received) | "Name who gave us this instrument — pick the vendor, or type the applicant's name." | `backend/app/modules/accounts/services/guarantees.py:138` |
| Issuing bank (received) | "Enter the bank that issued the instrument (as printed on it)." | `backend/app/modules/accounts/services/guarantees.py:140` |
| Expiry (received) | "Enter the expiry date printed on the instrument — it drives the expiry reminders." | `backend/app/modules/accounts/services/guarantees.py:143` |

A received instrument has no margin (percent empty, amount 0) (`backend/app/modules/accounts/services/guarantees.py:142`).

### 8.3 Create, edit

`create` builds the instrument from the payload (id, status and number cannot be set by the caller), defaults direction to `issued`, form to `bank_guarantee`, currency to `INR`, validates, sets the status (`draft` or `active`) and margin status `none`, takes the number `BG/<FY>/<NNNN>` from the issue date (or today) through the financial year number series, and writes the event `created` with the note "<user> recorded a received|a draft <type> for <amount>." (`backend/app/modules/accounts/services/guarantees.py:146`, `backend/app/modules/accounts/services/fiscal.py:95`). The audit text is "<user> recorded <number> (<type>[, <instrument no>]) for <amount>." (`backend/app/modules/accounts/routes/bank_guarantees.py:122`).

`update` (`backend/app/modules/accounts/services/guarantees.py:167`):

- A released, invoked or cancelled instrument: "<number> is <status> — a closed instrument can't be edited."
- Fields that may always be edited: instrument number, issuing bank name and branch, counterparty name, purpose, remarks, sales order, tender, purchase order and commission rate. While the instrument is a draft (or a received instrument that is active) these also become editable: instrument type and form, bank account, customer, vendor, amount, currency, issue date, expiry date, claim date, margin percent, margin amount and margin ledger (`backend/app/modules/accounts/services/guarantees.py:46`).
- Any other field: "<fields> can't be changed once <number> is <status> — amount and dates change only through an extension (Extend), and the bank / party are fixed after approval."
- "The margin has already been posted — release it first to change it." when the margin amount is sent after margin has been placed. The check runs after the values are set on the object and before validation.

### 8.4 Approval

Only an issued instrument in `draft` is sent for approval: "Only a draft issued instrument is sent for approval — <number> is <status>." The instrument is validated again, set to `submitted`, the event `submitted` ("<user> sent it for approval.") is written, and the engine request is started with `submit_document` (title "Bank guarantee <label>", reference the number, amount the instrument amount, context instrument type and margin amount). `submit_document` refuses a second live request with 409 and excludes both the creator and the submitter from approving (`backend/app/modules/accounts/services/guarantees.py:186`, `backend/app/modules/accounts/access.py:237`, `backend/app/modules/accounts/access.py:249`).

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Bank guarantee / LC / EMD | Key `accounts.bank_guarantee`, label "Bank guarantee / LC / EMD", entity `accounts_bank_guarantee`, tab key `guarantees`, page `/dashboard/finance/banking?tab=guarantees` | Stage 1 "Finance approver": holders of the permission `accounts:guarantees:approve`, mode `any`. Stage 2 "Director (final approval)": a Director. `allow_self_approval=False`, `require_permission=True`, `distinct_approvers=False`. The description reads: "A guarantee, LC or EMD the firm applies for (it blocks bank limits and margin money) is approved by a Finance approver and then a Director before the application goes to the bank." | `backend/app/modules/accounts/services/guarantees.py:231` |

On a decision (`_decided`), an approval sets the status to `approved`, records the approver and the event `approved` ("Approved by <user> — apply to the bank now."). A rejection or a return sets the status back to `draft` and writes the event `rejected` with the first stage comment as the reason ("no reason given" when empty). An audit entry of the outcome is written, and role events are fired: `guarantee_approved` with the title "<type> <number> approved — apply to the bank", or `guarantee_rejected` with "<type> <number> <outcome>" (`backend/app/modules/accounts/services/guarantees.py:201`).

When the request is `pending` after submit, the route fires the event `guarantee_submitted` ("<type> <number> waiting for approval", with the margin text when there is one), skipping the stage approvers (`backend/app/modules/accounts/routes/bank_guarantees.py:144`).

Cancelling a `submitted` instrument also cancels its live approval request (`backend/app/modules/accounts/services/guarantees.py:409`).

### 8.5 Lifecycle actions and posting entries

The module header states the rule for all money postings: they are always made through vouchers, so the bank side appears on the bank book and can be matched on the bank statement; they are posted at once with no payment approval, because the bank has already moved the money when Finance records it, and the instrument itself was approved before it was applied for (`backend/app/modules/accounts/services/guarantees.py:9`). Vouchers are created through the voucher service with the bank account of the instrument, the payment mode (default `neft`), one ledger line and a narration (`backend/app/modules/accounts/services/guarantees.py:267`). The ledgers are ledger roles: `margin_money` "1185 Margin Money with Banks (BG / LC lien)", `emd_security_deposit` "1186 EMD & Security Deposits with customers", `bg_commission` "5515 Bank guarantee / LC commission", `bg_invocation_loss` "5660 Bank guarantees invoked / EMD forfeited", and for a received instrument's invocation `ld_recovered_from_vendor` "4130 LD / penalties recovered from vendors" (`backend/app/modules/accounts/models/settings.py:54`, `backend/app/modules/accounts/models/settings.py:42`).

The ledger for the margin is the instrument's own `margin_gl_account_id`, else `emd_security_deposit` for a deposit form and `margin_money` otherwise (`backend/app/modules/accounts/services/guarantees.py:96`).

| Action | Condition and messages | Posting entry | Source |
|---|---|---|---|
| Mark issued by bank | Issued and `approved`: "<number> is <status> — only an approved instrument can be marked as issued by the bank (send the draft for approval first)." (the bracket text only for a draft). Needs the instrument number: "Enter the bank's BG / LC / DD number printed on the instrument." Needs an expiry unless a deposit: "Enter the expiry date printed on the guarantee — it drives the expiry reminders." Sets number, issue date, expiry and claim dates; status `active`; event `issued` | None | `backend/app/modules/accounts/services/guarantees.py:247` |
| Place margin | Issued and `approved` or `active`: "Margin is placed for an approved or active issued instrument — <number> is <status>." Margin must not already be posted: "The margin for <number> is already <status>." Margin must be above 0: "<number> has no margin (0%) — set the margin % first if the bank blocked money for it." | An expense voucher on the instrument's bank account: Dr the margin ledger / Cr the bank, for the margin amount, dated the posting date; text "Margin money for <label>" or "EMD / security deposit for <label>". Margin status becomes `placed`; event `margin_placed` | `backend/app/modules/accounts/services/guarantees.py:278` |
| Book commission | Issued and `approved` or `active`; amount above 0 ("Commission amount must be greater than zero.", the route also says "Enter the commission amount the bank charged." when none is sent) | An expense voucher: Dr `bg_commission` / Cr the bank. `commission_total` increases; event `commission` | `backend/app/modules/accounts/services/guarantees.py:294`, `backend/app/modules/accounts/routes/bank_guarantees.py:189` |
| Extend | `active` only: "Only an active instrument can be extended — <number> is <status>." Reason required: "Give the reason for the extension (e.g. customer letter no. / delivery period extended)." New expiry after the current: "The new expiry (<date>) must be after the current one (<date>)." New claim date not before the new expiry: "The new claim period can't end before the new expiry date." If no new claim date is given and the old claim period existed, the same gap is kept. Event `extended` with old and new dates | None | `backend/app/modules/accounts/services/guarantees.py:310` |
| Release | `active` only: "Only an active instrument can be released — <number> is <status>." Reason required: "Say why it is released (e.g. 'original BG returned by customer, letter no. ...', 'claim period over')." Status `released`, `closed_on` and `closure_reason` set; event `released`. If the instrument is issued and its margin was `placed`, the margin comes back | An other-receipt voucher: Dr the bank / Cr the margin ledger for the margin amount, dated the release date. Margin status `released`; event `margin_released` | `backend/app/modules/accounts/services/guarantees.py:340`, `backend/app/modules/accounts/services/guarantees.py:331` |
| Invoke | `active` only: "Only an active instrument can be invoked — <number> is <status>." Amount above 0 and at most the guarantee amount: "The invoked amount must be more than zero and at most the guarantee amount (<amount>)." Reason: "Give the reason / the beneficiary's claim letter reference." See below | See below | `backend/app/modules/accounts/services/guarantees.py:354` |
| Cancel | Draft, submitted, approved, or a received active instrument; "<number> is <status> — an issued instrument the bank has already given out is closed by Release, not cancelled."; "Money has already been posted for <number> (margin / commission) — release it instead so the margin comes back through a voucher."; "Give the reason for cancelling." | None | `backend/app/modules/accounts/services/guarantees.py:401` |
| Upload instrument copy | File stored under "Finance/Bank Guarantees/<number with / replaced by ->"; replaces the old file; event `document` "Instrument copy uploaded: <name>" | None | `backend/app/modules/accounts/routes/bank_guarantees.py:238` |

**Invoke on an issued instrument.** The loss ledger is the one picked, else `bg_invocation_loss`. The part paid from margin is the smaller of the amount and the margin amount, when the margin is `placed`, else 0. If that part is above 0 a manual journal (posting type `adjustment`, reference `bank_guarantee`, description "<label> invoked — margin adjusted") posts Dr the loss ledger / Cr the margin ledger for it. The rest, if above 0, is an expense voucher Dr the loss ledger / Cr the bank. The event `invoked` records both, with the note "<reason> (from margin <x>, from bank <y>)". If the margin was `placed`, any unused margin comes back by an other-receipt voucher (Dr bank / Cr margin ledger, "Unused margin after invocation.") and the margin status becomes `consumed`. The instrument becomes `invoked` with `closed_on`, `closure_reason` and `invoked_amount` (`backend/app/modules/accounts/services/guarantees.py:374`).

**Invoke on a received instrument.** It needs our bank account: "Pick our bank account the claim money was credited to (edit the instrument's bank account) before recording the invocation." An other-receipt voucher is posted: Dr the bank / Cr the ledger picked, default `ld_recovered_from_vendor`, with the text "Claim received under <label>" (`backend/app/modules/accounts/services/guarantees.py:367`).

The invoke route requires the feature `invocation` with action `approve`. After the invocation the route fires the event `guarantee_invoked` with the title "<type> <number> invoked by the beneficiary" (issued) or "... invoked by us (claim received)" (received) and commits again (`backend/app/modules/accounts/routes/bank_guarantees.py:212`, `backend/app/modules/accounts/routes/bank_guarantees.py:219`).

The voucher posting entries, numbering, period locks and cash rules are described in [payments-and-payment-runs.md](payments-and-payment-runs.md) and [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md).

### 8.6 Routes

All routes are under `/accounts/bank-guarantees`. A service `ValueError` becomes 400 and a `PermissionError` 403 (`backend/app/modules/accounts/routes/_common.py:25`). Every route that takes an id loads the instrument, answers 404 "Bank guarantee #<id> doesn't exist — it may have been removed. Refresh the register." when missing, and applies the data scope (`backend/app/modules/accounts/routes/bank_guarantees.py:32`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /meta` | Tab `guarantees` (view) | Instrument types, forms, statuses | `backend/app/modules/accounts/routes/bank_guarantees.py:86` |
| `GET ` list | Tab `guarantees` (view), data scope | Filters `status`, `direction`, `open_only`, `expiring_within_days` (0 to 730; keeps `active` instruments whose days to expiry are at most the number given, so an active instrument already past its expiry is included; the filter runs after the 1000-row limit). Ordered by expiry date (undated last) then newest; at most 1000 rows. Each row carries labels, days to expiry (open statuses only) and the approval state of issued instruments | `backend/app/modules/accounts/routes/bank_guarantees.py:92`, `backend/app/modules/accounts/routes/bank_guarantees.py:105` |
| `GET /{id}` | Tab `guarantees` (view), data scope | One instrument with its events, voucher numbers and user names | `backend/app/modules/accounts/routes/bank_guarantees.py:112` |
| `POST ` create | Tab `guarantees`, action `create`. Answers 201 | Create | `backend/app/modules/accounts/routes/bank_guarantees.py:117` |
| `PATCH /{id}` | Tab `guarantees`, action `edit` | Edit within the rules of section 8.3 | `backend/app/modules/accounts/routes/bank_guarantees.py:127` |
| `POST /{id}/submit` | Tab `guarantees`, action `submit` | Send for approval | `backend/app/modules/accounts/routes/bank_guarantees.py:137` |
| `POST /{id}/issue` | Feature `lifecycle`, action `edit` | Mark issued by the bank (`instrument_number`, `issue_date`, optional dates) | `backend/app/modules/accounts/routes/bank_guarantees.py:170` |
| `POST /{id}/margin` | Feature `bank_postings`, action `create` | Place margin (`posting_date`, `payment_mode`, `reference_no`; the `amount` field of the payload is not used) | `backend/app/modules/accounts/routes/bank_guarantees.py:178`, `backend/app/modules/accounts/schemas/bank_guarantee.py:85` |
| `POST /{id}/commission` | Feature `bank_postings`, action `create` | Book commission | `backend/app/modules/accounts/routes/bank_guarantees.py:186` |
| `POST /{id}/extend` | Feature `lifecycle`, action `edit` | Extend | `backend/app/modules/accounts/routes/bank_guarantees.py:196` |
| `POST /{id}/release` | Feature `lifecycle`, action `edit` | Release | `backend/app/modules/accounts/routes/bank_guarantees.py:204` |
| `POST /{id}/invoke` | Feature `invocation`, action `approve` | Record invocation | `backend/app/modules/accounts/routes/bank_guarantees.py:212` |
| `POST /{id}/cancel` | Tab `guarantees`, action `cancel` | Cancel | `backend/app/modules/accounts/routes/bank_guarantees.py:231` |
| `POST /{id}/document` | Feature `instrument_copy`, action `create` | Upload the scanned copy | `backend/app/modules/accounts/routes/bank_guarantees.py:238` |
| `GET /{id}/document?download=` | Feature `instrument_copy`, action `view` | Open or download the copy. 404 "No instrument copy is attached to <number> yet — upload the scanned BG / LC first." | `backend/app/modules/accounts/routes/bank_guarantees.py:254` |

Audit entries are written with entity type `bank_guarantee` and the actions `created`, `submitted`, `issued`, `margin_placed`, `commission`, `extended`, `released`, `invoked`, `cancelled`, `document`, and the engine outcomes (`approved`, `rejected`, `returned`) (`backend/app/modules/accounts/routes/bank_guarantees.py:122`, `backend/app/modules/accounts/routes/bank_guarantees.py:143`, `backend/app/modules/accounts/services/guarantees.py:212`). The entity is registered for audit as "Bank guarantee / LC / EMD" (`backend/app/core/audit_registry.py:571`).

### 8.7 Detail dialog buttons

| Button | Shown when | Permission | Source |
|---|---|---|---|
| "Send for Approval" | Issued, `draft` | Tab `guarantees` submit | `frontend/src/components/finance/GuaranteesTab.tsx:331` |
| "Mark Issued by Bank" | Issued, `approved` | Feature `lifecycle` edit | `frontend/src/components/finance/GuaranteesTab.tsx:332` |
| "Post Margin Money" or "Post Deposit Payment" | Issued, `approved` or `active`, margin status `none`, margin above 0 | Feature `bank_postings` create | `frontend/src/components/finance/GuaranteesTab.tsx:333` |
| "Book Commission" | Issued, not a deposit, `approved` or `active` | Feature `bank_postings` create | `frontend/src/components/finance/GuaranteesTab.tsx:334` |
| "Extend", "Release / Close" | `active` | Feature `lifecycle` edit | `frontend/src/components/finance/GuaranteesTab.tsx:335` |
| "Record Invocation" | `active` | Feature `invocation` approve | `frontend/src/components/finance/GuaranteesTab.tsx:337` |
| "Cancel" | `draft`, `submitted` or `approved`, margin status `none` | Tab `guarantees` cancel | `frontend/src/components/finance/GuaranteesTab.tsx:338` |

The action dialog shows the posting in words before confirming (for example for margin: "Posts a payment voucher: Dr Margin Money with Banks / Cr <bank> for <margin>."), asks for the posting date, amount, mode (NEFT, RTGS, IMPS, DD), bank reference, and a required reason for extend, release, invoke and cancel ("Give the reason — it is kept on the instrument history."). An empty new expiry gives "Enter the new expiry date from the bank's amendment."; an empty instrument number gives "Enter the bank's instrument number." (`frontend/src/components/finance/GuaranteesTab.tsx:443`, `frontend/src/components/finance/GuaranteesTab.tsx:444`, `frontend/src/components/finance/GuaranteesTab.tsx:445`, `frontend/src/components/finance/GuaranteesTab.tsx:450`, `frontend/src/components/finance/GuaranteesTab.tsx:494`).

## 9. Expiry reminders (scheduled job and notification events)

### Job

The function `send_bank_guarantee_reminders` is scheduled with a cron trigger every day at 07:00 as the job id `accounts_bank_guarantee_reminders` (07:00 in the scheduler's time zone, Asia/Kolkata) (`backend/app/main.py:927`, `backend/app/main.py:1043`, `backend/app/tasks/bank_guarantee_reminders.py:1`). The job is listed in the generated [scheduled jobs](../../03-reference/scheduled-jobs.md) reference.

What it does (`backend/app/tasks/bank_guarantee_reminders.py:43`):

1. Finds the active users who hold the permission `accounts:guarantees:edit` (`editors`).
2. Takes every instrument in status `active` for which `reminder_reasons` returns text (below).
3. For each instrument, sends a bell and Teams reminder (a "reminder", so Teams on) to each editor and to the creator (if still an active user), skipping anyone who already received one for that instrument today. The notification type is `accounts_bg_expiring`; the entity is `accounts_bank_guarantee`. The title is "<instrument type> <instrument number or BG number>: <first reason without its bracket>", the message "<number> (<type>[ for <counterparty>], <amount>) <reasons joined by "; ">. Extend it with the bank, or release it once the original is back." (title cut to 200 characters).
4. Fires the role event `guarantee_expiring` to roles that subscribe to it, skipping the people reminded directly. No e-mail is sent from the job.
5. Commits per instrument; an error on one instrument is logged, counted as failed and rolled back; the job continues. It logs the counts of instruments, sent and failed.

### When a reminder is due

`reminder_reasons(bg, today)` checks the expiry date ("expires") and the claim expiry date ("claim period ends") separately (`backend/app/modules/accounts/services/guarantees.py:418`).

- When the number of days left equals 30, 15, 7 or 1 (`REMINDER_DAYS`), the reason reads "<what> on <dd-Mon-yyyy> (<n> day(s) left)".
- When the expiry date has passed, the instrument is still active, and the days overdue modulo 7 equal 1 (so on days 1, 8, 15 ... after expiry), and the claim date is empty or already passed, the reason reads "expired on <date> and is still open — get the original back and release it, or extend it". This applies to the expiry date only, not the claim date.

`due_for_reminder` applies this to every instrument in status `active` (`backend/app/modules/accounts/services/guarantees.py:433`). The reminders have no per-user schedule setting in the code read.

### Events

| Event key | Title in the role's Notifications tab | Fired by | Default channels | Kind | Recipients | Source |
|---|---|---|---|---|---|---|
| `guarantee_submitted` | "Bank guarantee waiting for approval" | The submit route when the request is pending | bell, Teams | approval | Holders of `guarantees:approve`, in data scope, minus the stage approvers | `backend/app/core/events/accounts_b.py:15` |
| `guarantee_approved` | "Bank guarantee approved — apply to the bank" | The engine callback on approval | bell | info | Holders of `guarantees.lifecycle:edit`, minus the requester and creator | `backend/app/core/events/accounts_b.py:37` |
| `guarantee_rejected` | "Bank guarantee returned / rejected" | The engine callback on reject or return | bell | info | Holders of `guarantees:view`, minus the requester and creator | `backend/app/core/events/accounts_b.py:42` |
| `guarantee_invoked` | "Bank guarantee invoked" | The invoke route | bell, Teams | info | Holders of `guarantees:view` | `backend/app/core/events/accounts_b.py:47` |
| `guarantee_expiring` | "Bank guarantee expiring" | The daily job | bell, Teams | reminder | Holders of `guarantees.lifecycle:edit`, minus those reminded directly | `backend/app/core/events/accounts_b.py:79` |
| `depreciation_requested` | "Depreciation run waiting for approval" | The depreciation route when the run waits | bell | approval | Holders of `depreciation:approve` | `backend/app/core/events/accounts_b.py:25` |
| `accounts_bg_expiring` (direct) | "Bank guarantee expiring"; sent to everyone who can edit guarantees and the creator | The daily job | bell, Teams | reminder | The people named by the job | `backend/app/core/events/direct_scheduled.py:10` |

The helper `fire` sends a role event and never raises; for a data-scoped record it sends only to members who can open that record (`backend/app/modules/accounts/role_events_b.py:12`). The generated [notification events](../../03-reference/notification-events.md) lists these keys.

## 10. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See the asset register | `accounts:fixed_assets:view` | None | `backend/app/modules/accounts/routes/fixed_assets.py:38` |
| Register an asset | `accounts:fixed_assets:create` | None | `backend/app/modules/accounts/routes/fixed_assets.py:46` |
| Edit an asset's description | `accounts:fixed_assets:edit` | None | `backend/app/modules/accounts/routes/fixed_assets.py:56` |
| Delete an asset | `accounts:fixed_assets:delete`, and only the creator or an admin | Creator rule | `backend/app/modules/accounts/routes/fixed_assets.py:73` |
| Dispose of an asset | `accounts:fixed_assets:edit` | None | `backend/app/modules/accounts/routes/fixed_assets.py:84` |
| Capitalise an asset | `accounts:fixed_assets.capitalisation:create` | None | `backend/app/modules/accounts/routes/asset_accounting.py:56` |
| Retire or sell an asset | `accounts:fixed_assets.retirements:create` (inherits tab edit) | None | `backend/app/modules/accounts/routes/asset_accounting.py:99`, `backend/app/core/features/accounts_b.py:55` |
| See the asset reconciliation | `accounts:fixed_assets.asset_reconciliation:view` | None | `backend/app/modules/accounts/routes/asset_accounting.py:82` |
| See depreciation | `accounts:depreciation:view` | None | `backend/app/modules/accounts/routes/fixed_assets.py:95` |
| Run depreciation (approves in the same click when the stage allows) | `accounts:depreciation:approve` | None | `backend/app/modules/accounts/routes/fixed_assets.py:108` |
| Reverse a depreciation run | `accounts:depreciation.reversal:cancel` (maps to tab approve) | None | `backend/app/modules/accounts/routes/fixed_assets.py:135` |
| See and maintain Income-tax blocks and openings, map assets | `accounts:tax_depreciation:view` / `edit` | None | `backend/app/modules/accounts/routes/asset_accounting.py:112`, `backend/app/modules/accounts/routes/asset_accounting.py:133` |
| See guarantees | `accounts:guarantees:view` | Role data scope on `BankGuarantee`, owner `created_by_id` | `backend/app/modules/accounts/routes/bank_guarantees.py:96`, `backend/app/modules/accounts/services/guarantees.py:52` |
| Create, edit a guarantee | `accounts:guarantees:create`, `edit` | Same | `backend/app/modules/accounts/routes/bank_guarantees.py:119`, `backend/app/modules/accounts/routes/bank_guarantees.py:129` |
| Send for approval | `accounts:guarantees:submit` | Same | `backend/app/modules/accounts/routes/bank_guarantees.py:139` |
| Approve a guarantee (stage 1) | `accounts:guarantees:approve`, then a Director | Not the creator or submitter | `backend/app/modules/accounts/services/guarantees.py:239`, `backend/app/modules/accounts/access.py:249` |
| Mark issued, extend, release | `accounts:guarantees.lifecycle:edit` | Same | `backend/app/core/features/accounts_b.py:34` |
| Post margin, book commission | `accounts:guarantees.bank_postings:create` (inherits tab edit) | Same | `backend/app/core/features/accounts_b.py:37` |
| Record invocation | `accounts:guarantees.invocation:approve` (inherits tab approve) | Same | `backend/app/core/features/accounts_b.py:40` |
| Open or upload the instrument copy | `accounts:guarantees.instrument_copy:view` / `create` (inherits tab edit) | Same | `backend/app/core/features/accounts_b.py:43` |
| Cancel a guarantee | `accounts:guarantees:cancel` | Same | `backend/app/modules/accounts/routes/bank_guarantees.py:233` |

The role matrix tabs are "Asset Register" (`fixed_assets`: view, create, edit, delete, export), "Depreciation" (`depreciation`: view, approve, export), "Tax Depreciation & Deferred Tax" (`tax_depreciation`: view, edit, export) and "Guarantees & EMD" (`guarantees`: the workflow actions plus submit and cancel) (`backend/app/core/permission_registry.py:274`, `backend/app/core/permission_registry.py:281`, `backend/app/core/permission_registry.py:282`, `backend/app/core/permission_registry.py:283`). Feature rows inherit the tab action until a role is customised (`backend/app/core/features/accounts_b.py:7`).

## 11. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| Asset code | Typed by the user, unique; the screen suggests `FA-0001` as a placeholder only | `backend/app/modules/accounts/models/fixed_asset.py:30`, `frontend/src/app/dashboard/finance/assets/page.tsx:192` |
| Guarantee number | `BG/<FY>/<NNNN>` (4 digits), per financial year, taken under a lock; the year is that of the issue date (or today) and a date outside every financial year is refused | `backend/app/modules/accounts/services/guarantees.py:156`, `backend/app/modules/accounts/services/fiscal.py:95` |
| Depreciation run, retirement, Income-tax block | Database id; the run is identified by its month | `backend/app/modules/accounts/models/fixed_asset.py:86` |
| Journals | Normal journal numbers of voucher type `journal` | `backend/app/modules/accounts/services/assets.py:126` |
| Documents | No generated Word or PDF document. The scanned instrument copy of a guarantee is an uploaded file | `backend/app/modules/accounts/routes/bank_guarantees.py:238` |

## 12. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| General ledger | Cost, accumulated depreciation and expense ledgers; ledger roles; the journals posted here | `backend/app/modules/accounts/services/assets.py:93`, `backend/app/modules/accounts/models/settings.py:29` |
| Vendor invoices | Posted bill lines feed the capitalisation queue | `backend/app/modules/accounts/services/asset_accounting.py:112` |
| Procurement (PO, goods receipt) | Asset-category PO lines and received-not-billed lines | `backend/app/modules/accounts/services/asset_accounting.py:144`, `backend/app/modules/accounts/services/asset_accounting.py:157` |
| Store | Item Master items of type `asset` | `backend/app/modules/accounts/services/asset_accounting.py:86` |
| Internal orders | Capital orders settled into assets | `backend/app/modules/accounts/services/asset_accounting.py:93` |
| Customer invoicing | A retirement by sale creates a draft sales invoice | `backend/app/modules/accounts/services/asset_accounting.py:447` |
| Financial year and period close | Period bounds, postable dates, FY codes | `backend/app/modules/accounts/services/assets.py:82`, `backend/app/modules/accounts/services/tax_depreciation.py:41` |
| Approval engine | Depreciation run and bank guarantee transactions | `backend/app/modules/accounts/access.py:550`, `backend/app/modules/accounts/services/guarantees.py:231` |
| Payments and bank accounts | Margin, commission, refund and claim vouchers on the instrument's bank account | `backend/app/modules/accounts/services/guarantees.py:267` |
| CRM | Customers and tenders on a guarantee | `backend/app/modules/accounts/routes/bank_guarantees.py:41` |
| Sales | Sales order link on a guarantee | `backend/app/modules/accounts/routes/bank_guarantees.py:44` |
| Notifications and Teams | Events and reminders (section 9) | `backend/app/modules/accounts/role_events_b.py:12` |

## 13. Rules and limits (summary)

- One posted depreciation run per month; runs go in month order and are reversed newest first (`backend/app/modules/accounts/services/assets.py:86`, `backend/app/modules/accounts/services/assets.py:142`).
- Depreciation is never charged past cost less residual, pro rata by days over 365 (`backend/app/modules/accounts/services/assets.py:40`).
- Cost, dates and method of a registered asset cannot be edited (`backend/app/modules/accounts/schemas/fixed_asset.py:25`).
- An asset with depreciation or a disposal cannot be deleted (`backend/app/modules/accounts/routes/fixed_assets.py:74`).
- Disposal or retirement must be after the date depreciation was last charged (`backend/app/modules/accounts/services/assets.py:171`, `backend/app/modules/accounts/services/asset_accounting.py:377`).
- A sale of an asset always needs a customer, a value and a GST rate (`backend/app/modules/accounts/services/asset_accounting.py:396`).
- A register entry from a bill line can never exceed the line's taxable value (`backend/app/modules/accounts/services/asset_accounting.py:213`).
- An issued instrument is approved by a Finance approver and then a Director before it is applied for; its creator and submitter cannot approve it (`backend/app/modules/accounts/services/guarantees.py:239`, `backend/app/modules/accounts/access.py:249`).
- Margin, commission and refunds always go through a voucher on the instrument's bank account (`backend/app/modules/accounts/services/guarantees.py:9`).
- A guarantee with margin or commission posted is released, not cancelled (`backend/app/modules/accounts/services/guarantees.py:405`).
- Expiry reminders go out at 30, 15, 7 and 1 days, and weekly after expiry (`backend/app/modules/accounts/services/guarantees.py:45`, `backend/app/modules/accounts/services/guarantees.py:428`).

## 14. Code observations

- **The Request depreciation label cannot appear.** The screen passes the same permission check (`depreciation: approve`) as both `canManage` and `canRequest`, so the button label "Request depreciation run" is never shown, and the route also requires that permission (`frontend/src/app/dashboard/finance/assets/page.tsx:57`, `frontend/src/app/dashboard/finance/assets/page.tsx:487`, `backend/app/modules/accounts/routes/fixed_assets.py:108`).
- **Two ways to dispose of an asset.** The Register's Dispose books one journal with no tax and no retirement row; Retire / sell posts a retirement row, handles partial retirement and raises a GST invoice. Simple disposal does not set `quantity` to 0 (retirement does) and writes no `accounts_asset_retirements` row; the tax schedule has a fallback for these legacy full disposals (`backend/app/modules/accounts/services/assets.py:160`, `backend/app/modules/accounts/services/asset_accounting.py:461`, `backend/app/modules/accounts/services/tax_depreciation.py:88`).
- **A directly registered asset has no purchase journal.** The register form does not link a purchase invoice, and the registration posts nothing. A register-only asset therefore shows as an unexplained difference on the Reconciliation tab unless its cost was booked to the same ledger by a bill or journal (`backend/app/modules/accounts/services/assets.py:66`, `backend/app/modules/accounts/services/asset_accounting.py:345`).
- **The register form cannot set the Income-tax block or units.** The create schema has no `it_block_id` or `quantity`; they are set only through Capitalisation (which sends them) and the mapping on the Tax Depreciation tab. The asset response does not return `it_block_id` or `quantity` either (`backend/app/modules/accounts/schemas/fixed_asset.py:5`, `backend/app/modules/accounts/schemas/asset_accounting.py:21`, `backend/app/modules/accounts/schemas/fixed_asset.py:48`).
- **No screen creates or edits an Income-tax block.** The API (`POST` and `PATCH /it-blocks`) and the web client methods exist, but no component calls them. The migration that created the table inserts eight blocks: BLDG-RES 5, BLDG 10, FURN 10, PM-GEN 15, PM-CAR 15, PM-COMP 40, PM-40 40 and INTANG 25 percent (`backend/app/modules/accounts/routes/asset_accounting.py:142`, `frontend/src/lib/financeAssetsFxApi.ts:151`, `backend/alembic/versions/cfbe9f919704_fi_asset_accounting_and_foreign_currency.py:39`, `backend/alembic/versions/cfbe9f919704_fi_asset_accounting_and_foreign_currency.py:127`).
- **Retirement status `reversed` is never written.** No code reverses a retirement, though the tax schedule and the depreciation reversal filter on `posted` (`backend/app/modules/accounts/models/asset_accounting.py:16`, `backend/app/modules/accounts/services/tax_depreciation.py:82`).
- **Retirement has no approval.** The journal posts at once. The only second-person control is the posting of the draft sales invoice (`backend/app/modules/accounts/services/asset_accounting.py:440`).
- **Schedule II residual cap is not enforced.** The message mentions a 5 percent cap, the code only requires residual below cost (`backend/app/modules/accounts/services/assets.py:55`).
- **Depreciation divisor.** Days are divided by 365 whatever the year (`backend/app/modules/accounts/services/assets.py:40`).
- **WDV catch-up.** For a run covering several months after a gap, the WDV annual amount uses the book value at the start of the run, not month by month (`backend/app/modules/accounts/services/assets.py:39`).
- **Reconciliation figures are not date-restricted.** The "As of" date applies to the ledger balance only; the register figures are current values (`backend/app/modules/accounts/services/asset_accounting.py:311`).
- **Margin payload amount unused.** The place-margin route takes the common money payload, whose `amount` is ignored; the margin posted is the instrument's margin amount (`backend/app/modules/accounts/schemas/bank_guarantee.py:87`, `backend/app/modules/accounts/services/guarantees.py:286`).
- **`default_claim_expiry` is unused.** The helper at the end of the guarantee service has no caller in the application code (`backend/app/modules/accounts/services/guarantees.py:438`).
- **Unused argument.** The helper `_action(name, perm)` in the guarantee routes takes `perm` and never reads it (`backend/app/modules/accounts/routes/bank_guarantees.py:158`).
- **Invocation commits twice.** The invoke route commits the action, then fires the event and commits again (`backend/app/modules/accounts/routes/bank_guarantees.py:215`, `backend/app/modules/accounts/routes/bank_guarantees.py:227`).
- **Guarantee currency.** `currency` is stored on an instrument and the vouchers it posts are in INR; the field is not converted (`backend/app/modules/accounts/models/bank_guarantee.py:74`, `backend/app/modules/accounts/services/guarantees.py:267`).
- **The screen can open one instrument by id, but no caller passes it.** `initialId` is a prop of the register, and the Bank & Cash page does not pass it (`frontend/src/components/finance/GuaranteesTab.tsx:59`, `frontend/src/app/dashboard/finance/banking/page.tsx:107`).
- **The approval rejection statuses.** Both a rejection and a return put the instrument back to `draft`; the history event is `rejected` for both (`backend/app/modules/accounts/services/guarantees.py:208`).
- **A reminder for a deposit without expiry.** An instrument of form `deposit` can be marked issued without an expiry date; `reminder_reasons` then returns nothing for the missing date, so no reminder is sent (`backend/app/modules/accounts/services/guarantees.py:258`, `backend/app/modules/accounts/services/guarantees.py:423`).

## 15. Not built or switched off

- No Word or PDF output for the asset register, depreciation, guarantees or the tax schedule. The permission tabs list `export`, and no route here produces a file (`backend/app/core/permission_registry.py:281`).
- No journal for the deferred tax: the screen says to post the year's charge with a journal at year end (`frontend/src/components/finance/AssetAccountingTabs.tsx:549`).
- No additional depreciation under section 32(1)(iia) (`backend/app/modules/accounts/services/tax_depreciation.py:21`).
- No reversal of a retirement and no reopen of a disposed asset (section 14).
- No foreign-currency guarantee handling (section 14).
- No e-mail for guarantee reminders (`backend/app/tasks/bank_guarantee_reminders.py:7`).
- Bank charges for the guarantee on a bank statement are matched like any voucher; there is no automatic link from a statement line to a guarantee (`backend/app/modules/accounts/services/guarantees.py:9`).

## Open questions

- Whether the approval workflow "Depreciation run" and the workflow "Bank guarantee / LC / EMD" are active in the live database, and with which stages, cannot be read from the code. The code defaults are the one stage "Depreciation approver" for the run and the two stages "Finance approver" and "Director (final approval)" for a guarantee (`backend/app/modules/accounts/access.py:554`, `backend/app/modules/accounts/services/guarantees.py:239`). The approval engine's default for a new workflow is described in [../p2p/requisitions.md](../p2p/requisitions.md) (inactive until activated).
- The live mapping of the ledger roles used here (`depreciation_expense`, `accumulated_depreciation`, `asset_disposal_gain`, `asset_disposal_loss`, `asset_sale_clearing`, `cwip`, `margin_money`, `emd_security_deposit`, `bg_commission`, `bg_invocation_loss`, `ld_recovered_from_vendor`) cannot be read from the code. The code defaults are 5400, 1030, 4120, 5610, 1190, 1040, 1185, 1186, 5515, 5660 and 4130 (`backend/app/modules/accounts/models/settings.py:29`).
- Whether the live database still has the eight seeded Income-tax blocks, and their opening WDV, cannot be read from the code; no screen edits them (section 14).
- Whether a retirement should be reversible is not stated in the code; the status `reversed` exists with no writer (`backend/app/modules/accounts/models/asset_accounting.py:16`).
