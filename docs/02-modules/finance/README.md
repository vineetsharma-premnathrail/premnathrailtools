---
doc_id: ERP-MOD-FIN-001
title: Finance - module overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, finance team, approvers, administrators, developers
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: frontend/src/components/finance/FinanceNav.tsx, frontend/src/components/finance/OutstandingSubNav.tsx, frontend/src/app/dashboard/finance/, frontend/src/lib/tabAccess.ts, backend/app/modules/accounts/service.py, backend/app/modules/accounts/access.py, backend/app/modules/accounts/services/, backend/app/modules/accounts/routes/, backend/app/modules/accounts/models/journal_entry.py, backend/app/modules/accounts/settings.py, backend/app/modules/organization/services/approval_engine.py, backend/app/main.py
---

# Finance - module overview

Finance & Accounting is the module that keeps the books. This page is the overview and the map of the sixteen other documents of the module. These documents describe the working tree, which includes uncommitted changes made by other sessions on top of commit `ff742397`. They must be re-verified after the code is committed.

Every statement on this page carries a citation read in the code while it was written. Where this page and a sibling document disagree, the code citation decides.

Generated references (never edited by hand): [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md). The code name of the module is `accounts`; the screen name is "Finance & Accounting" (`backend/app/core/permission_registry.py:248`, `backend/app/core/permission_registry.py:249`).

## 0. Sub-documents

| Document | doc_id | Scope |
|---|---|---|
| [general-ledger-and-accounts.md](general-ledger-and-accounts.md) | ERP-MOD-FIN-002 | Account groups, ledgers, ledger roles (automatic account determination), seeded chart, balances |
| [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) | ERP-MOD-FIN-003 | Journal entries, voucher types, the posting engine, manual journals and their reversal, Day Book |
| [period-close-and-fiscal.md](period-close-and-fiscal.md) | ERP-MOD-FIN-004 | Financial years and the posting gate, opening balances, period close, year-end close, supporting documents |
| [vendors-and-vendor-documents.md](vendors-and-vendor-documents.md) | ERP-MOD-FIN-005 | Vendor master in Finance, GSTIN and PAN rules, bank-detail change control, documents, deletion |
| [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md) | ERP-MOD-FIN-006 | Vendor bills, the match against PO and goods received, variance approval, posting, cancellation |
| [payments-and-payment-runs.md](payments-and-payment-runs.md) | ERP-MOD-FIN-007 | Payment vouchers, approval, allocation, advances, write-offs, payment runs, MSME dues |
| [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md) | ERP-MOD-FIN-008 | Sales invoices, posting, e-invoice fields, milestone billing from orders |
| [receivables-and-collections.md](receivables-and-collections.md) | ERP-MOD-FIN-009 | Outstanding, collections and dunning, credit management, disputes, credit notes |
| [gst-and-tax.md](gst-and-tax.md) | ERP-MOD-FIN-010 | Tax calculation, registers, GSTR-1, GSTR-3B, input credit set-off |
| [banking-and-reconciliation.md](banking-and-reconciliation.md) | ERP-MOD-FIN-011 | Bank and cash accounts, books, bank reconciliation, statement import, cash position |
| [foreign-exchange.md](foreign-exchange.md) | ERP-MOD-FIN-012 | Currencies, rates, foreign-currency documents, settlement differences, month-end revaluation |
| [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md) | ERP-MOD-FIN-013 | Asset register, depreciation, capitalisation, retirement, tax depreciation, bank guarantees |
| [controlling-and-cost-centers.md](controlling-and-cost-centers.md) | ERP-MOD-FIN-014 | Cost centres, internal orders, planning, activity rates, allocations, profit centres, profitability |
| [costing-and-inventory-accounting.md](costing-and-inventory-accounting.md) | ERP-MOD-FIN-015 | Product cost estimates, order variance, stock value, closing-stock valuation |
| [statements-and-mis.md](statements-and-mis.md) | ERP-MOD-FIN-016 | Trial balance, profit and loss, balance sheet, cash flow, ageing, budget variance, monthly pack |
| [finance-settings-and-access.md](finance-settings-and-access.md) | ERP-MOD-FIN-017 | Permission matrix, features, data scope, approvals, notifications, jobs, Finance Settings |

Procurement side of the flows below: [../p2p/README.md](../p2p/README.md), [../p2p/purchase-orders.md](../p2p/purchase-orders.md). Store side of goods receipt: [../store/receipts.md](../store/receipts.md).

## 1. Place in the business flow

Finance is where every money effect ends in a journal entry. The code states it as a rule: `post_journal_entry()` is the only code allowed to put a journal entry into the books, and every business posting builds its lines and calls it (`backend/app/modules/accounts/service.py:1`, `backend/app/modules/accounts/service.py:2`). Outside the Finance module the only code that calls it directly is HR expense posting (`backend/app/modules/hr/services/expense_posting.py:67`, `backend/app/modules/hr/services/expense_posting.py:76`). The other modules reach the books through Finance functions:

| From | What reaches Finance | Source |
|---|---|---|
| Procurement | A vendor bill is booked against a purchase order and the goods accepted on it; a return to vendor creates a debit note | `backend/app/modules/accounts/routes/vendor_invoices.py:20`, `backend/app/modules/p2p/routes/vendor_returns.py:92` |
| Store | Stock on hand is read at period end for the closing-stock valuation; a goods movement cannot be dated in a period Finance refuses; a dispatch is checked against the customer credit block | `backend/app/modules/accounts/services/inventory.py:24`, `backend/app/modules/store/services/posting_period.py:26`, `backend/app/modules/store/routes/material_issues.py:488` |
| Service and contracts | Service-request and contract-billing invoices are created through the Finance invoice function | `backend/app/modules/erp/billing.py:189`, `backend/app/modules/erp/contracts.py:397` |
| Historic orders | Milestones of orders that pre-date the retirement of Sales Orders are still billed through a Finance route | `backend/app/modules/accounts/routes/sales_billing.py:1`, `backend/app/modules/accounts/routes/sales_billing.py:5` |
| Production | Cost estimates read the Production BOM and work orders; work in progress becomes closing-stock lines | `backend/app/modules/accounts/routes/product_costing.py:25`, `backend/app/modules/production/costing.py:269` |
| Projects and R&D | A Finance budget (an internal order) is linked to a project and shows its spend | `backend/app/modules/accounts/services/project_budget.py:1`, `backend/app/modules/projects/routes/project.py:38`, `backend/app/modules/rnd/routes/projects.py:30` |
| HR | An approved expense claim posts a liability and is paid through a voucher | `backend/app/modules/hr/services/expense_posting.py:65`, `backend/app/modules/hr/services/expense_posting.py:95` |

Inventory is accounted by the periodic method. During a period purchases are expensed and nothing posts on store receipt or issue; closing stock is valued and posted at period end (`backend/app/modules/accounts/services/inventory.py:1`, `backend/app/modules/accounts/services/inventory.py:4`). A goods receipt therefore creates no journal entry. The vendor bill is the first ledger event of a purchase.

## 2. Finance navigation

The Finance navigation is the tab row of `FinanceNav`. A tab shows when the user may view any one of the permission tabs it covers (`frontend/src/components/finance/FinanceNav.tsx:13`, `frontend/src/lib/tabAccess.ts:17`, `frontend/src/lib/tabAccess.ts:20`). When the user record carries no tab list for the module, every tab shows (`frontend/src/lib/tabAccess.ts:15`, `frontend/src/lib/tabAccess.ts:16`). Settings is not a tab: it is a gear next to the bell, labelled "Finance settings" (`frontend/src/components/finance/FinanceNav.tsx:58`, `frontend/src/components/finance/FinanceNav.tsx:60`, `frontend/src/components/finance/FinanceNav.tsx:99`). The path `/dashboard/finance` opens the first tab the role may view, and shows a "no section access" page when there is none (`frontend/src/app/dashboard/finance/page.tsx:16`, `frontend/src/app/dashboard/finance/page.tsx:19`, `frontend/src/app/dashboard/finance/page.tsx:28`).

| Tab | Route | Sub-tabs on the page | Source | Documents |
|---|---|---|---|---|
| Masters | `/dashboard/finance/masters` | Company & FY, Account Groups, Ledgers, Ledger Settings, GST Rates, Bank & Cash, Vendors, Internal Orders, Opening Balances | `frontend/src/components/finance/FinanceNav.tsx:17`, `frontend/src/app/dashboard/finance/masters/page.tsx:44` | [general-ledger](general-ledger-and-accounts.md), [period-close](period-close-and-fiscal.md), [vendors](vendors-and-vendor-documents.md), [gst](gst-and-tax.md), [banking](banking-and-reconciliation.md), [controlling](controlling-and-cost-centers.md) |
| Journals | `/dashboard/finance/ledger` | Journal Vouchers, Day Book, Ledger Statement, Period Close | `frontend/src/components/finance/FinanceNav.tsx:18`, `frontend/src/app/dashboard/finance/ledger/page.tsx:41` | [journal-entries](journal-entries-and-vouchers.md), [period-close](period-close-and-fiscal.md) |
| Purchase | `/dashboard/finance/purchase` | Purchase Invoices, Debit Notes | `frontend/src/components/finance/FinanceNav.tsx:19`, `frontend/src/app/dashboard/finance/purchase/page.tsx:56` | [vendor-invoices](vendor-invoices-and-three-way-match.md) |
| Sales | `/dashboard/finance/sales` | Sales Invoices, Billing Due, Credit Notes | `frontend/src/components/finance/FinanceNav.tsx:20`, `frontend/src/app/dashboard/finance/sales/page.tsx:55` | [customer-invoicing](customer-invoicing-and-billing.md), [receivables](receivables-and-collections.md) |
| Payments | `/dashboard/finance/payments` | All, Vendor Payments, Customer Receipts, Expense Payments, Other Receipts, Contra; buttons to Payment runs and Advances & write-offs | `frontend/src/components/finance/FinanceNav.tsx:21`, `frontend/src/app/dashboard/finance/payments/page.tsx:46`, `frontend/src/app/dashboard/finance/payments/page.tsx:854`, `frontend/src/app/dashboard/finance/payments/page.tsx:855` | [payments](payments-and-payment-runs.md) |
| Bank & Cash | `/dashboard/finance/banking` | Accounts, Bank / Cash Book, Reconciliation (BRS), Liquidity Forecast, Guarantees & EMD | `frontend/src/components/finance/FinanceNav.tsx:22`, `frontend/src/app/dashboard/finance/banking/page.tsx:31` | [banking](banking-and-reconciliation.md), [fixed-assets-and-guarantees](fixed-assets-and-guarantees.md) |
| GST | `/dashboard/finance/gst` | Registers, GSTR-1, GSTR-3B, ITC Set-off | `frontend/src/components/finance/FinanceNav.tsx:23`, `frontend/src/app/dashboard/finance/gst/page.tsx:20` | [gst](gst-and-tax.md) |
| Outstanding | `/dashboard/finance/outstanding` | A second row: Receivables & Payables, Collections & Dunning, Disputes, Credit Management, MSME Dues | `frontend/src/components/finance/FinanceNav.tsx:24`, `frontend/src/components/finance/OutstandingSubNav.tsx:11`, `frontend/src/components/finance/OutstandingSubNav.tsx:16` | [receivables](receivables-and-collections.md), [payments](payments-and-payment-runs.md) (MSME dues) |
| Inventory | `/dashboard/finance/inventory` | Stock Value, Purchase / Sales Impact, Closing Stock | `frontend/src/components/finance/FinanceNav.tsx:25`, `frontend/src/app/dashboard/finance/inventory/page.tsx:25` | [costing-and-inventory](costing-and-inventory-accounting.md) |
| Assets | `/dashboard/finance/assets` | Register, Depreciation, Capitalisation, Retirements, Reconciliation, Tax Depreciation | `frontend/src/components/finance/FinanceNav.tsx:26`, `frontend/src/app/dashboard/finance/assets/page.tsx:32` | [fixed-assets-and-guarantees](fixed-assets-and-guarantees.md) |
| Currencies & FX | `/dashboard/finance/currencies` | Currencies & Rates, Revaluation | `frontend/src/components/finance/FinanceNav.tsx:27`, `frontend/src/app/dashboard/finance/currencies/page.tsx:22` | [foreign-exchange](foreign-exchange.md) |
| Reports | `/dashboard/finance/reports` | Trial Balance, Profit & Loss, Balance Sheet, Cash Flow, Aging, Budget Variance, Cost Centres, Internal Orders, Monthly Pack, Year-end Close | `frontend/src/components/finance/FinanceNav.tsx:28`, `frontend/src/app/dashboard/finance/reports/page.tsx:36` | [statements-and-mis](statements-and-mis.md), [controlling](controlling-and-cost-centers.md), [period-close](period-close-and-fiscal.md) |
| Controlling | `/dashboard/finance/controlling` | Planning, Plan vs Actual, Activity Rates, Allocations, Overhead | `frontend/src/components/finance/FinanceNav.tsx:29`, `frontend/src/app/dashboard/finance/controlling/page.tsx:39` | [controlling](controlling-and-cost-centers.md) |
| Costing & Profitability | `/dashboard/finance/costing` | Cost Estimates, Order Variance, Profit Centres, Profit Centre P&L, Profitability | `frontend/src/components/finance/FinanceNav.tsx:30`, `frontend/src/app/dashboard/finance/costing/page.tsx:13` | [costing-and-inventory](costing-and-inventory-accounting.md), [controlling](controlling-and-cost-centers.md) |
| Settings (gear) | `/dashboard/finance/settings` | Finance settings page, back link to Payments | `frontend/src/components/finance/FinanceNav.tsx:31`, `frontend/src/app/dashboard/finance/settings/page.tsx:12` | [finance-settings-and-access](finance-settings-and-access.md) |

Pages that exist outside the tab row:

| Route | What it is | Source |
|---|---|---|
| `/dashboard/finance/payments/runs` | Payment runs: proposal, approval, execution, bank file | `frontend/src/app/dashboard/finance/payments/runs/page.tsx:3`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:6` |
| `/dashboard/finance/payments/advances` | Advances and write-offs | `frontend/src/app/dashboard/finance/payments/advances/page.tsx:3`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:5` |
| `/dashboard/finance/outstanding/collections`, `/credit`, `/disputes`, `/msme` | The pages of the Outstanding second row | `frontend/src/components/finance/OutstandingSubNav.tsx:13`, `frontend/src/components/finance/OutstandingSubNav.tsx:14`, `frontend/src/components/finance/OutstandingSubNav.tsx:15`, `frontend/src/components/finance/OutstandingSubNav.tsx:16` |
| `/dashboard/finance/ledger/voucher` | One voucher, opened with a signed journal reference from Journals, the Day Book or a ledger statement; after posting only the narration and line remarks change | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:3`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:7` |
| `/dashboard/finance/ar-ap` | Old page; redirects to Purchase | `frontend/src/app/dashboard/finance/ar-ap/page.tsx:11` |

The Finance API is mounted under `/api/v1` with the prefix of each router; the full list is in the [Finance API reference](../../03-reference/api/accounts.md) (`backend/app/main.py:805`, `backend/app/main.py:811`).

## 3. The main money flows

### 3.1 Procure to pay

```mermaid
flowchart TD
    A[PO approved in Procurement] --> B[Goods receipt in Store]
    B --> C[Vendor bill recorded]
    C --> D{Three-way match}
    D -->|within tolerance| E[Approval]
    D -->|variance| V[Variance approval first]
    V --> E
    E --> F[Bill posted to the ledger]
    F --> G[Payment voucher or payment run]
    G --> H[Finance approver then Partner]
    H --> I[Voucher posted: vendor debited, bank credited]
    I --> J[Bank file and bank reconciliation]
```

| # | Step | What the code does | Owner of the step | Detail |
|---|---|---|---|---|
| 1 | PO released | A bill cannot be booked until the PO has completed its own approval; the PO must be linked to a requisition | `backend/app/modules/accounts/service.py:589`, `backend/app/modules/accounts/service.py:590`, `backend/app/modules/accounts/service.py:596` | [purchase-orders](../p2p/purchase-orders.md) |
| 2 | Goods receipt | A GRN can be raised only while the PO status is `issued`, `acknowledged` or `partially_fulfilled`. It posts stock in Store and nothing in the ledger | `backend/app/modules/p2p/routes/goods_receipts.py:57`, `backend/app/modules/p2p/routes/goods_receipts.py:709`, `backend/app/modules/p2p/routes/goods_receipts.py:747` | [receipts](../store/receipts.md) |
| 3 | Bill recorded | `POST /accounts/vendor-invoices` (Create on Purchase Invoices) builds the bill and stamps its matching status; `match-preview` shows the result first | `backend/app/modules/accounts/routes/vendor_invoices.py:143`, `backend/app/modules/accounts/routes/vendor_invoices.py:60`, `backend/app/modules/accounts/routes/vendor_invoices.py:78`, `backend/app/modules/accounts/service.py:695` | [vendor-invoices](vendor-invoices-and-three-way-match.md) |
| 4 | Match | Hard stops: PO not approved, nothing accepted on a GRN, total invoiced above the PO value. Otherwise the status is `variance` or `matched` against the 2.0 and 1.0 percent constants, or per PO line against the three Finance settings | `backend/app/modules/accounts/service.py:556`, `backend/app/modules/accounts/service.py:38`, `backend/app/modules/accounts/service.py:39`, `backend/app/modules/accounts/services/po_match.py:106`, `backend/app/modules/accounts/settings.py:59`, `backend/app/modules/accounts/settings.py:62`, `backend/app/modules/accounts/settings.py:64` | [vendor-invoices](vendor-invoices-and-three-way-match.md) |
| 5 | Submit and approve | The approval type `accounts.purchase_invoice` has a "3-way-match variance" stage, which applies only when `has_variance` is true, then a "Posting approver" stage. The one-click `post` route approves the current stage | `backend/app/modules/accounts/access.py:506`, `backend/app/modules/accounts/access.py:515`, `backend/app/modules/accounts/access.py:519`, `backend/app/modules/accounts/routes/vendor_invoices.py:175`, `backend/app/modules/accounts/routes/vendor_invoices.py:224` | [vendor-invoices](vendor-invoices-and-three-way-match.md) |
| 6 | Post | Dr purchase or expense ledgers, Dr input CGST, SGST, IGST; Cr the vendor on the payables control ledger; Cr the reverse-charge payable for reverse charge; plus or minus round-off. A bill still in `variance` cannot post | `backend/app/modules/accounts/service.py:869`, `backend/app/modules/accounts/service.py:881`, `backend/app/modules/accounts/service.py:889`, `backend/app/modules/accounts/service.py:892`, `backend/app/modules/accounts/service.py:894`, `backend/app/modules/accounts/service.py:896` | [vendor-invoices](vendor-invoices-and-three-way-match.md), [gst](gst-and-tax.md) |
| 7 | Payment voucher | `POST /accounts/payments` always records the voucher as held. A vendor payment always waits for approval; a receipt waits only when write-offs exceed the limit; an expense payment waits above its limit. A person who recorded a bill cannot pay it | `backend/app/modules/accounts/routes/payments.py:310`, `backend/app/modules/accounts/routes/payments.py:270`, `backend/app/modules/accounts/routes/payments.py:301`, `backend/app/modules/accounts/routes/payments.py:340`, `backend/app/modules/accounts/routes/payments.py:344` | [payments](payments-and-payment-runs.md) |
| 8 | Approval | The approval type `accounts.payment_voucher` has the stages "Finance approver" and "Partner (final approval)" | `backend/app/modules/accounts/access.py:606`, `backend/app/modules/accounts/access.py:618`, `backend/app/modules/accounts/access.py:619` | [payments](payments-and-payment-runs.md) |
| 9 | Post the voucher | On approval `post_held_voucher` posts Dr vendor on the payables control ledger, Cr the bank or cash ledger, gives the PV number and then settles the named bills. It re-checks a blocked vendor, cash available and the posting gate | `backend/app/modules/accounts/services/vouchers.py:343`, `backend/app/modules/accounts/services/vouchers.py:363`, `backend/app/modules/accounts/services/vouchers.py:371`, `backend/app/modules/accounts/services/vouchers.py:408`, `backend/app/modules/accounts/services/vouchers.py:409`, `backend/app/modules/accounts/access.py:566` | [payments](payments-and-payment-runs.md) |
| 10 | Payment run (alternative) | A proposal is built, submitted, approved (Finance approver, then Partner) and executed into one voucher per vendor. Execution refuses a vendor whose bank details changed after approval, and refuses when voucher approval is on and the run approval is off | `backend/app/modules/accounts/routes/payment_proposals.py:103`, `backend/app/modules/accounts/routes/payment_proposals.py:140`, `backend/app/modules/accounts/routes/payment_proposals.py:166`, `backend/app/modules/accounts/routes/payment_proposals.py:178`, `backend/app/modules/accounts/services/payment_runs.py:180`, `backend/app/modules/accounts/services/payment_runs.py:207`, `backend/app/modules/accounts/services/payment_runs.py:273`, `backend/app/modules/accounts/access.py:630` | [payments](payments-and-payment-runs.md) |
| 11 | Bank | The bank upload file is a CSV download of an executed run. A statement is imported, auto-matched, and each line is matched or booked; the reconciliation completes only when no line is open and the difference is below 0.01. A reconciled voucher cannot be cancelled | `backend/app/modules/accounts/routes/payment_proposals.py:211`, `backend/app/modules/accounts/routes/bank_statements.py:78`, `backend/app/modules/accounts/routes/bank_statements.py:103`, `backend/app/modules/accounts/routes/bank_statements.py:158`, `backend/app/modules/accounts/service.py:1393`, `backend/app/modules/accounts/service.py:1402`, `backend/app/modules/accounts/service.py:1409`, `backend/app/modules/accounts/services/vouchers.py:805` | [banking](banking-and-reconciliation.md) |

### 3.2 Order to cash

| # | Step | What the code does | Source | Detail |
|---|---|---|---|---|
| 1 | Invoice drafted | `POST /accounts/ar-transactions` creates a pending invoice; service, contract and historic-order billing create theirs through the same function | `backend/app/modules/accounts/routes/ar_transactions.py:99`, `backend/app/modules/accounts/service.py:963`, `backend/app/modules/accounts/routes/sales_billing.py:74` | [customer-invoicing](customer-invoicing-and-billing.md) |
| 2 | Approval | The approval type `accounts.sales_invoice` has one stage, "Invoice approver". The maker cannot approve | `backend/app/modules/accounts/routes/ar_transactions.py:124`, `backend/app/modules/accounts/routes/ar_transactions.py:142`, `backend/app/modules/accounts/access.py:523`, `backend/app/modules/accounts/access.py:526` | [customer-invoicing](customer-invoicing-and-billing.md) |
| 3 | Post | The posting date must pass the posting gate. The invoice receives its number, then Dr the customer on the receivables control ledger, Cr the sales ledgers, Cr output GST, plus or minus round-off. The linked order's billed amount is refreshed | `backend/app/modules/accounts/service.py:1071`, `backend/app/modules/accounts/service.py:1084`, `backend/app/modules/accounts/service.py:1088`, `backend/app/modules/accounts/service.py:1090`, `backend/app/modules/accounts/service.py:1112` | [customer-invoicing](customer-invoicing-and-billing.md) |
| 4 | Correction | Only a draft invoice can be cancelled. A posted invoice is corrected with a credit note | `backend/app/modules/accounts/service.py:1116`, `backend/app/modules/accounts/service.py:1121`, `backend/app/modules/accounts/routes/party_notes.py:99` | [receivables](receivables-and-collections.md) |
| 5 | Collection | A customer receipt goes through `POST /accounts/payments` or the invoice's `collect` route. A receipt posts at once unless its write-offs exceed the limit: Dr bank, Cr the customer | `backend/app/modules/accounts/routes/ar_transactions.py:204`, `backend/app/modules/accounts/service.py:1135`, `backend/app/modules/accounts/routes/payments.py:276`, `backend/app/modules/accounts/services/vouchers.py:4` | [payments](payments-and-payment-runs.md) |
| 6 | Allocation | Whatever a party voucher does not allocate stays on the party as an advance and can be allocated later | `backend/app/modules/accounts/services/vouchers.py:11`, `backend/app/modules/accounts/services/vouchers.py:568` | [payments](payments-and-payment-runs.md) |
| 7 | Dunning | A proposal of overdue customers is raised by level; running it issues a letter per customer and a contact-log note. A daily job at 08:45 settles promises to pay and sends collector reminders. A dispatch is held when the customer is over the credit limit | `backend/app/modules/accounts/services/collections.py:234`, `backend/app/modules/accounts/services/collections.py:272`, `backend/app/modules/accounts/routes/receivables.py:307`, `backend/app/main.py:1034`, `backend/app/main.py:1037`, `backend/app/modules/store/routes/material_issues.py:486`, `backend/app/modules/store/routes/material_issues.py:488` | [receivables](receivables-and-collections.md) |

### 3.3 Period end

| # | Step | What the code does | Source | Detail |
|---|---|---|---|---|
| 1 | Closing stock | Stock is valued from Store and posted Dr stock in hand, Cr changes in inventories, with an automatic reversal on the next day. The post route needs the Closing stock Approve feature and does not use the approval engine | `backend/app/modules/accounts/services/inventory.py:82`, `backend/app/modules/accounts/services/inventory.py:150`, `backend/app/modules/accounts/services/inventory.py:174`, `backend/app/modules/accounts/services/inventory.py:177`, `backend/app/modules/accounts/routes/inventory_accounting.py:64`, `backend/app/modules/accounts/routes/inventory_accounting.py:65` | [costing-and-inventory](costing-and-inventory-accounting.md) |
| 2 | Depreciation | A run per month goes through the approval type `accounts.depreciation_run`. One posted run per period, in month order. Dr depreciation expense, Cr accumulated depreciation | `backend/app/modules/accounts/routes/fixed_assets.py:107`, `backend/app/modules/accounts/access.py:456`, `backend/app/modules/accounts/services/assets.py:79`, `backend/app/modules/accounts/services/assets.py:83`, `backend/app/modules/accounts/services/assets.py:88`, `backend/app/modules/accounts/services/assets.py:123`, `backend/app/modules/accounts/services/assets.py:124` | [fixed-assets](fixed-assets-and-guarantees.md) |
| 3 | FX revaluation | Open foreign-currency bills are revalued at the closing rate and the entry reverses the next day. The route needs the Revaluation Approve feature | `backend/app/modules/accounts/services/fx.py:343`, `backend/app/modules/accounts/services/fx.py:383`, `backend/app/modules/accounts/routes/fx.py:118`, `backend/app/modules/accounts/routes/fx.py:120` | [foreign-exchange](foreign-exchange.md) |
| 4 | GST set-off | Input credit is set against output tax in the order the code documents; reverse-charge tax is paid in cash only. One set-off per period is allowed. The post route needs the ITC Set-off Approve feature | `backend/app/modules/accounts/services/gst_returns.py:202`, `backend/app/modules/accounts/services/gst_returns.py:245`, `backend/app/modules/accounts/services/gst_returns.py:250`, `backend/app/modules/accounts/models/journal_entry.py:56`, `backend/app/modules/accounts/routes/gst.py:51`, `backend/app/modules/accounts/routes/gst.py:52` | [gst](gst-and-tax.md) |
| 5 | Period close | Refused while the month has not ended, or while a draft valuation, pending bill, draft invoice, pending note, held payment or draft journal is dated in it. Closing locks the monthly balances. It goes through the approval type `accounts.period_close` | `backend/app/modules/accounts/routes/period_close.py:59`, `backend/app/modules/accounts/access.py:439`, `backend/app/modules/accounts/service.py:1166`, `backend/app/modules/accounts/service.py:1174`, `backend/app/modules/accounts/service.py:1221`, `backend/app/modules/accounts/service.py:1227` | [period-close](period-close-and-fiscal.md) |
| 6 | Year-end close | The approval type `accounts.year_end_close` closes the year: it refuses while documents of the year are unposted, sweeps income and expense balances into one journal dated the last day, moves the net result to retained earnings and sets the year to closed | `backend/app/modules/accounts/routes/reports.py:115`, `backend/app/modules/accounts/access.py:467`, `backend/app/modules/accounts/services/closing.py:50`, `backend/app/modules/accounts/services/closing.py:56`, `backend/app/modules/accounts/services/closing.py:67`, `backend/app/modules/accounts/services/closing.py:82`, `backend/app/modules/accounts/services/closing.py:90` | [period-close](period-close-and-fiscal.md), [statements-and-mis](statements-and-mis.md) |

## 4. Module-wide rules

### 4.1 One ledger engine, balanced entries

Every journal entry is validated before it can exist, as a posting or as a draft: at least two lines, one side per line, an active posting ledger, a party on a control-account line of a manual journal, and total debit equal to total credit (`backend/app/modules/accounts/service.py:94`, `backend/app/modules/accounts/service.py:98`, `backend/app/modules/accounts/service.py:107`, `backend/app/modules/accounts/service.py:119`, `backend/app/modules/accounts/service.py:121`, `backend/app/modules/accounts/service.py:126`, `backend/app/modules/accounts/service.py:134`). Amounts are rounded to two decimals (`backend/app/modules/accounts/service.py:101`). System postings find their ledger by role, and the error names the role and where to fix it (`backend/app/modules/accounts/services/ledgers.py:8`, `backend/app/modules/accounts/services/ledgers.py:21`).

### 4.2 Maker-checker

Whoever recorded a document cannot approve, post or pay it, and this applies to admins too (`backend/app/modules/accounts/service.py:433`, `backend/app/modules/accounts/service.py:436`). The rule is enforced in the services for a journal, a bill, a payment, an invoice, a note and a payment-run line (`backend/app/modules/accounts/service.py:303`, `backend/app/modules/accounts/service.py:883`, `backend/app/modules/accounts/service.py:946`, `backend/app/modules/accounts/service.py:1084`, `backend/app/modules/accounts/services/notes.py:145`, `backend/app/modules/accounts/services/payment_runs.py:217`). It is enforced again before the approval engine is called, and the maker is excluded from the approver list of the request (`backend/app/modules/accounts/access.py:263`, `backend/app/modules/accounts/access.py:264`, `backend/app/modules/accounts/access.py:249`). The payment screen refuses the maker of a bill at record time (`backend/app/modules/accounts/routes/payments.py:301`, `backend/app/modules/accounts/routes/payments.py:307`). Because the service check does not read the workflow, the rule holds even when an approval workflow is switched off.

### 4.3 Approval engine hooks

Finance registers its approval types with the engine in `access.py`. Documents use four-eyes, with `allow_self_approval` false; period-end processes allow the person who clicks to approve at once when they hold the tab's Approve (`backend/app/modules/accounts/access.py:494`, `backend/app/modules/accounts/access.py:542`, `backend/app/modules/accounts/access.py:276`, `backend/app/modules/accounts/access.py:287`). The default stage of most types is "holders of the tab's Approve" (`backend/app/modules/accounts/access.py:480`, `backend/app/modules/accounts/access.py:481`). The engine creates a workflow inactive by default, and an inactive workflow approves at once, which fires the type's `on_decided` hook that posts the document (`backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/organization/services/approval_engine.py:788`, `backend/app/modules/organization/services/approval_engine.py:792`, `backend/app/modules/organization/services/approval_engine.py:823`). Nobody approves a document they prepared, even when someone else submitted it (`backend/app/modules/organization/services/approval_engine.py:924`, `backend/app/modules/organization/services/approval_engine.py:928`, `backend/app/modules/accounts/access.py:241`, `backend/app/modules/accounts/access.py:242`). Being an admin does not decide a step (`backend/app/modules/organization/services/approval_engine.py:913`). The hooks that post:

| Hook | Effect on approval | Source |
|---|---|---|
| Journal | Posts the draft, then completes a reversal when the draft reverses an entry; a rejection cancels the draft | `backend/app/modules/accounts/access.py:346`, `backend/app/modules/accounts/access.py:356`, `backend/app/modules/accounts/access.py:365` |
| Purchase invoice | Posts the bill; a rejection cancels it | `backend/app/modules/accounts/access.py:371`, `backend/app/modules/accounts/access.py:382`, `backend/app/modules/accounts/access.py:393` |
| Payment voucher | Posts the held voucher; any other outcome rejects it | `backend/app/modules/accounts/access.py:566`, `backend/app/modules/accounts/access.py:572`, `backend/app/modules/accounts/access.py:579` |

The registered Finance types are listed, with their stages, in the [approval types reference](../../03-reference/approval-types.md). Sales invoices, debit notes and credit notes follow the same pattern (`backend/app/modules/accounts/access.py:523`, `backend/app/modules/accounts/access.py:529`, `backend/app/modules/accounts/access.py:535`). Further types are registered outside `access.py`: credit release, internal order reopen and bank guarantee (`backend/app/modules/accounts/receivables_access.py:64`, `backend/app/modules/accounts/routes/internal_orders.py:166`, `backend/app/modules/accounts/services/guarantees.py:231`). Closing stock, GST set-off and FX revaluation are not approval types; their routes need the Approve action of a feature (see section 3.3).

### 4.4 Period lock and the posting gate

Every posting passes two gates. The financial-year gate refuses a closed year and any date on or before the year's lock date (`backend/app/modules/accounts/services/fiscal.py:57`, `backend/app/modules/accounts/services/fiscal.py:62`, `backend/app/modules/accounts/services/fiscal.py:68`). The period gate refuses a closed month and any ledger balance row that is locked (`backend/app/modules/accounts/service.py:139`, `backend/app/modules/accounts/service.py:141`, `backend/app/modules/accounts/service.py:145`). Both run in the shared tail of posting (`backend/app/modules/accounts/service.py:171`, `backend/app/modules/accounts/service.py:172`). The message for a closed month reads "Period {period} is closed — cannot post. Ask someone with Finance › Period Close › Approve to reopen it (Finance › Journals › Period Close) if this posting is genuinely needed." (`backend/app/modules/accounts/service.py:142`). Reopening needs a reason and unlocks the balances (`backend/app/modules/accounts/service.py:1227`, `backend/app/modules/accounts/service.py:1231`, `backend/app/modules/accounts/service.py:1239`).

### 4.5 Posting entries are never edited

A posted voucher keeps its ledger, amount, party, cost centre and dates. Only the narration and the line remarks can change, and every change is written to the audit log with the old and new value (`backend/app/modules/accounts/routes/journal_entries.py:210`, `backend/app/modules/accounts/routes/journal_entries.py:217`, `backend/app/modules/accounts/routes/journal_entries.py:253`). Payment, receipt and contra vouchers are never edited (`backend/app/modules/accounts/services/vouchers.py:11`). A draft journal is corrected by discarding it, never by editing the posted record (`backend/app/modules/accounts/routes/journal_entries.py:224`). The database also refuses a second live posting per business document, a second live reversal per entry, a second year-end close per year, a second GST set-off per month and a second opening voucher (`backend/app/modules/accounts/models/journal_entry.py:48`, `backend/app/modules/accounts/models/journal_entry.py:50`, `backend/app/modules/accounts/models/journal_entry.py:54`, `backend/app/modules/accounts/models/journal_entry.py:56`, `backend/app/modules/accounts/models/journal_entry.py:58`).

### 4.6 Reversal, not deletion

A posted entry is undone by a new entry with every line swapped; the original is marked reversed and still counts in the books (`backend/app/modules/accounts/service.py:325`, `backend/app/modules/accounts/service.py:330`, `backend/app/modules/accounts/service.py:356`). A reversal cannot be reversed again, and a reason is required (`backend/app/modules/accounts/service.py:339`, `backend/app/modules/accounts/service.py:341`). A manual-journal reversal is a draft that goes through approval, and the original becomes reversed only when the draft posts; the direct form remains for opening vouchers and for a switched-off journal approval (`backend/app/modules/accounts/service.py:374`, `backend/app/modules/accounts/service.py:415`, `backend/app/modules/accounts/routes/journal_entries.py:359`, `backend/app/modules/accounts/routes/journal_entries.py:363`). The other documents follow the same pattern:

| Document | Correction | Source |
|---|---|---|
| Vendor bill | Only a pending bill is cancelled; a posted bill is corrected by a debit note | `backend/app/modules/accounts/service.py:910`, `backend/app/modules/accounts/service.py:915` |
| Sales invoice | Only a draft is cancelled; a posted tax invoice is corrected by a credit note | `backend/app/modules/accounts/service.py:1116`, `backend/app/modules/accounts/service.py:1121` |
| Voucher | Cancelling reverses its journal and releases its allocations; a voucher waiting for approval is withdrawn instead; a bank-reconciled voucher needs a fresh reverse voucher | `backend/app/modules/accounts/services/vouchers.py:794`, `backend/app/modules/accounts/services/vouchers.py:800`, `backend/app/modules/accounts/services/vouchers.py:805`, `backend/app/modules/accounts/services/vouchers.py:821` |
| Year-end close | Reopening reverses the closing journal | `backend/app/modules/accounts/services/closing.py:95`, `backend/app/modules/accounts/services/closing.py:96` |

### 4.7 Supporting documents

Finance Settings can require a supporting document before a bill, a manual journal or a voucher is saved or approved. The code defaults are on for purchase invoices and journals, off for payments, with a payment threshold of 0 (`backend/app/modules/accounts/settings.py:45`, `backend/app/modules/accounts/settings.py:48`, `backend/app/modules/accounts/settings.py:51`, `backend/app/modules/accounts/settings.py:54`). The checks are `ensure_vendor_invoice_proof`, `ensure_journal_proof` and `payment_proof_required` (`backend/app/modules/accounts/services/proof.py:38`, `backend/app/modules/accounts/services/proof.py:50`, `backend/app/modules/accounts/services/proof.py:61`).

## 5. Scheduled jobs

Finance has two scheduled jobs: a bank-guarantee expiry reminder at 07:00 and the collection reminders at 08:45 (`backend/app/main.py:1023`, `backend/app/main.py:1034`, `backend/app/main.py:1037`). The generated list is in [scheduled jobs](../../03-reference/scheduled-jobs.md). The detail is in [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md) and [receivables-and-collections.md](receivables-and-collections.md).

## 6. Consolidated open questions for the owner

Collected from each sub-document's own Open questions section on 2026-11-28. Each item names its document, which holds what was looked at. Most items ask for the live state of settings, roles or data, which the code cannot show.

**Approval workflows and settings in the live system**

- **journal-entries-and-vouchers.md.** Is the "Manual journal voucher" approval switched on? Is proof compulsory on journals? Should the accrual reversal, which posts at once with a future date, wait for its date?
- **period-close-and-fiscal.md.** Are "Accounting period close" and "Financial year close" switched on? Which year statuses exist in live data, given that the gate refuses only `closed`? Has the opening voucher been posted? Should the year-end banner checks (closing stock, depreciation, March GST set-off) be enforced in code? Should the unused `period_closing_rule` and `number_series_reset` be implemented or removed?
- **vendor-invoices-and-three-way-match.md.** What are the live tolerance settings, and does any role hold the variance feature? Is the live "Purchase invoice" workflow still the two default stages? Should the PO value cap use the price tolerance setting instead of the fixed 1 percent?
- **payments-and-payment-runs.md.** Is a cheque-mode payment run meant to work, given that no cheque number reaches the run vouchers? What are the live values of the approval limits, the small-difference tolerance and the proof settings? Are the Finance approver and Partner stages unchanged, and is the "Payment run (proposal)" workflow on? Should MSME breach status feed payment runs or notifications?
- **fixed-assets-and-guarantees.md.** Are the "Depreciation run" and "Bank guarantee / LC / EMD" workflows active? Does any Income-tax block exist in live data? Which time zone does the scheduler use for the 07:00 reminder? Should a retirement be reversible, given the status `reversed` has no writer?
- **finance-settings-and-access.md.** What are the live values of the Finance Settings? Which roles hold which grants and data scope? Has `migrate_accounts_submit_cancel_grants` been applied in production, given that no revision calls it? Should the 2,500,000 Partner threshold of the credit release be a setting?
- **receivables-and-collections.md.** Which roles hold Credit Management Approve, and is a Partner flagged for the large-excess stage? Are the live credit and dunning settings the defaults? Are reminder letters sent by hand, given there is no sending step? Should collections, disputes and credit releases follow the Finance data scope?
- **customer-invoicing-and-billing.md.** Is the Finance data scope of the finance roles "Entire organization" or the default? Does the company require e-invoicing? Are invoices still raised from historic orders? Is a printed tax invoice produced outside the portal?
- **controlling-and-cost-centers.md.** Which controlling set-ups exist in production? Which roles hold Approve on Allocations, Overhead and Planning, and who is the Partner stage of the internal order reopen? Should the overhead run be blocked for a closed period, as its reversal is? Should the requisition charge picker exclude `completed` internal orders? Should two unused routes get screens or be removed?
- **costing-and-inventory-accounting.md.** Is Store weighted-average valuation switched on, and was the cut-over run? Which roles hold Product Costing Approve and Closing stock Approve? Should the estimate's maker be barred from releasing it? Should the rate source values be aligned? Is a lower-of-cost-and-net-realisable-value check intended?

**Master data and ledgers**

- **general-ledger-and-accounts.md.** Which ledgers exist in production and which roles were re-pointed? Who holds Ledgers Delete and Create? Do ledgers carry a status other than `active` or `inactive`? Are the Ledgers import and export actions planned or to be removed?
- **vendors-and-vendor-documents.md.** Which live vendors have an early-payment discount, a reconciliation account, MSME fields or a credit limit, and by which path? Should an `inactive` vendor be refused for new bills and payments, as `blocked` is? Which roles hold Vendors Bank details Edit?
- **banking-and-reconciliation.md.** Which ledgers do the live roles `bank_charges` and `bank_interest_income` map to? What is the live `expense_payment_approval_limit`, which decides whether a debit line can be booked from a statement? Are the statement features role-customised? Should a user without the bank book tab read balances through the API? Should a booked credit line also be limited?
- **foreign-exchange.md.** Does the live database hold any currency, rate or revaluation run? Which ledgers do the four FX roles map to? Should a revaluation need a second approver?

**Reports and returns**

- **gst-and-tax.md.** Are GSTR-1 and GSTR-3B compared with the portal each month? Is the set-off posted every month and the cash portion paid as advised? Which database constraint prevents a second set-off for one period? Section 4.5 of this page answers the last question from the code: the unique index on `accounting_period` for a live `gst_setoff` entry (`backend/app/modules/accounts/models/journal_entry.py:56`). The migration that creates it was not read.
- **statements-and-mis.md.** Is Excel or PDF export of the statements wanted, given the Export action has no route? Should the Aging tab offer a key date? Should the year-end close sweep only the year's own dates? Should the April-to-March defaults follow the configured financial years?

**Documentation gap**

- Debit notes have no document of their own. Four documents ask for one (`vendors-and-vendor-documents.md`, `vendor-invoices-and-three-way-match.md`, `payments-and-payment-runs.md` and the "Debit Notes" tab of the Purchase page). The notes share the `party_notes` routes with credit notes, which [receivables-and-collections.md](receivables-and-collections.md) covers (`backend/app/modules/accounts/routes/party_notes.py:99`, `backend/app/modules/accounts/services/notes.py:145`). The Purchase page lists the tab (`frontend/src/app/dashboard/finance/purchase/page.tsx:56`).

## 7. Reading paths by role

| Role | Read in this order |
|---|---|
| Accountant | [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), [general-ledger-and-accounts.md](general-ledger-and-accounts.md), [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md), [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md), [payments-and-payment-runs.md](payments-and-payment-runs.md), [banking-and-reconciliation.md](banking-and-reconciliation.md), [gst-and-tax.md](gst-and-tax.md), then [period-close-and-fiscal.md](period-close-and-fiscal.md) for month end |
| Approver | Section 4.2 and 4.3 of this page, then [finance-settings-and-access.md](finance-settings-and-access.md) for the stages and who approves, then the document of what is approved: [payments-and-payment-runs.md](payments-and-payment-runs.md), [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md), [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md) |
| Administrator | [finance-settings-and-access.md](finance-settings-and-access.md), [general-ledger-and-accounts.md](general-ledger-and-accounts.md) (ledger roles), [period-close-and-fiscal.md](period-close-and-fiscal.md), [vendors-and-vendor-documents.md](vendors-and-vendor-documents.md) (bank-detail change control), and section 6 |
| Developer | Section 4 of this page, [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) (the posting engine), [finance-settings-and-access.md](finance-settings-and-access.md), then the document of the area to change and the generated [Finance API](../../03-reference/api/accounts.md) and [Finance tables](../../03-reference/database/accounts.md) |
