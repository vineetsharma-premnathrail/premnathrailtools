---
doc_id: ERP-MOD-FIN-017
title: Finance - Settings, permissions, approvals, notifications and jobs
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, Finance heads, auditors, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/default_access.py, backend/alembic/versions/d7a3e5b9c1f4_accounts_role_accounts_desk_tick.py, backend/app/modules/accounts/access.py, backend/app/modules/accounts/receivables_access.py, backend/app/modules/accounts/settings.py, backend/app/modules/accounts/routes/settings.py, backend/app/modules/accounts/routes/attachments.py, backend/app/modules/accounts/models/attachment.py, backend/app/modules/accounts/models/settings.py, backend/app/modules/accounts/services/proof.py, backend/app/modules/accounts/approval_mail_lines.py, backend/app/modules/accounts/role_events_b.py, backend/app/modules/accounts/migrations.py, backend/app/modules/accounts/services/guarantees.py, backend/app/modules/accounts/routes/internal_orders.py, backend/app/core/permission_registry.py, backend/app/core/features/accounts.py, backend/app/core/features/accounts_b.py, backend/app/core/events/accounts.py, backend/app/core/events/accounts_b.py, backend/app/core/events/direct_supply_finance.py, backend/app/core/events/direct_scheduled.py, backend/app/core/notification_events.py, backend/app/core/settings_framework.py, backend/app/core/data_scope.py, backend/app/core/jobs.py, backend/app/core/sod_rules.py, backend/app/main.py, backend/app/tasks/bank_guarantee_reminders.py, frontend/src/app/dashboard/finance/settings/page.tsx, frontend/src/components/finance/FinanceNav.tsx, frontend/src/components/finance/FinanceAttachments.tsx
---

# Finance - Settings, permissions, approvals, notifications and jobs

This is the module-wide reference for who may do what in Finance and which rules the module applies: the permission matrix (tabs and features), the data scope, the approval types, the notification events, the scheduled jobs, the segregation-of-duties rules, Finance Settings and the supporting-documents rules. The business behaviour of each area is described in the other Finance documents: [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md), [receivables-and-collections.md](receivables-and-collections.md), [gst-and-tax.md](gst-and-tax.md), [general-ledger-and-accounts.md](general-ledger-and-accounts.md), [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), [period-close-and-fiscal.md](period-close-and-fiscal.md), [vendors-and-vendor-documents.md](vendors-and-vendor-documents.md), [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md), [payments-and-payment-runs.md](payments-and-payment-runs.md), [banking-and-reconciliation.md](banking-and-reconciliation.md), [foreign-exchange.md](foreign-exchange.md), [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md), [controlling-and-cost-centers.md](controlling-and-cost-centers.md), [costing-and-inventory-accounting.md](costing-and-inventory-accounting.md) and [statements-and-mis.md](statements-and-mis.md).

Generated references: [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md), [configuration](../../03-reference/configuration.md), [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md).

## 1. Place in the business flow

These rules apply to the whole Finance step of the core flow. The module key in the permission matrix and in settings is `accounts`; its label is "Finance & Accounting" (`backend/app/core/permission_registry.py:248`, `backend/app/core/permission_registry.py:249`, `backend/app/modules/accounts/settings.py:7`, `backend/app/modules/accounts/settings.py:70`).

## 2. How a permission is decided

| Rule | Behaviour | Source |
|---|---|---|
| Permission id | `module:tab:action`, for example `accounts:sales_invoices:approve`; a feature id is `module:tab.feature:action` | `backend/app/core/permission_registry.py:5`, `backend/app/core/permission_registry.py:322`, `backend/app/core/permission_registry.py:324` |
| Actions that exist | view, create, edit, delete, submit, approve, reject, cancel, export, print, import | `backend/app/core/permission_registry.py:23` |
| Deny by default | A user may view a tab or do an action only when it is in their effective set | `backend/app/core/permission_registry.py:13`, `backend/app/core/permission_registry.py:14` |
| Effective set | The union of the grants of the user's roles and the user's own extra grants; wildcard forms `module:*:*` and `module:*:<action>` exist | `backend/app/core/permission_registry.py:6`, `backend/app/core/permission_registry.py:9`, `backend/app/core/permission_registry.py:10` |
| Module assigned | A user has the Finance module when they can view at least one Finance tab | `backend/app/core/permission_registry.py:14`, `backend/app/core/permission_registry.py:15`, `backend/app/core/permission_registry.py:788` |
| Administrators | A portal admin holds every grant except the decision actions approve and reject, which need a real grant like anyone else (owner decision 2026-11-04). Being a Global Administrator of the Microsoft tenant grants nothing | `backend/app/core/permission_registry.py:740`, `backend/app/core/permission_registry.py:746`, `backend/app/core/permission_registry.py:749`, `backend/app/core/permission_registry.py:759` |
| Tab check | `require_tab_access` demands View; `require_tab_action` demands the action; the 403 text is "You don't have '<Action>' permission on Finance & Accounting › <Tab label>. <hint>" | `backend/app/core/permissions.py:59`, `backend/app/core/permissions.py:73`, `backend/app/core/permissions.py:88` |
| Feature check | `require_feature_action` demands the feature grant; the 403 names "Finance & Accounting › <Tab label> › <Feature label>" | `backend/app/core/permissions.py:99`, `backend/app/core/permissions.py:117` |
| Delete rule | Delete on the tab and ownership of the record; an admin may delete anyone's: "You can only delete a <thing> you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." | `backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:148` |

### 2.1 Features inherit from the tab until a role is customised

A feature is a third level under a tab: a sub-tab of a record page, a page section, a specific action or a sensitive switch (`backend/app/core/permission_registry.py:317`, `backend/app/core/permission_registry.py:335`). Each feature action names the tab action that guarded it before features existed (`inherit`). Until a role is customised for that tab, meaning it holds at least one `module:tab.<feature>:...` id, the feature follows the tab: a role with Sales Invoices > Edit still records e-invoice details. Once customised, only the role's explicit feature ids count for that tab. Inheritance is worked out per grant list, so customising one role never changes what another role inherits (`backend/app/core/permission_registry.py:327`, `backend/app/core/permission_registry.py:331`, `backend/app/core/permission_registry.py:333`, `backend/app/core/permission_registry.py:671`, `backend/app/core/permission_registry.py:713`). An action mapped to none is explicit-only and is never inherited nor granted by a wildcard (`backend/app/core/permission_registry.py:344`, `backend/app/core/permission_registry.py:347`). No Finance feature uses an explicit-only action.

A check on a feature that is not declared is logged as an error and denies everyone except admins (`backend/app/core/permission_registry.py:779`, `backend/app/core/permission_registry.py:782`).

### 2.2 Retired grants

These Finance grants were retired because no screen or route used them; a role that still holds one keeps saving, because the retired id is dropped on save: `accounts:company_fy:edit` and `accounts:payments.payment_block` (`backend/app/core/permission_registry.py:519`, `backend/app/core/permission_registry.py:522`, `backend/app/core/permission_registry.py:533`, `backend/app/core/permission_registry.py:534`).

## 3. Finance navigation and the tabs of the matrix

The Finance top navigation shows a tab when the user may view any of the matrix tabs it covers (the list `FINANCE_TABS`, `frontend/src/components/finance/FinanceNav.tsx:13`, `frontend/src/components/finance/FinanceNav.tsx:16`). Settings is not in the tab row; it appears as a gear next to the bell for a user who may view the Finance Settings tab (`frontend/src/components/finance/FinanceNav.tsx:58`, `frontend/src/components/finance/FinanceNav.tsx:60`, `frontend/src/components/finance/FinanceNav.tsx:98`). The landing page `/dashboard/finance` sends the user to the first Finance tab they may view; a user with none sees "Finance & Accounting" with a no-access message (`frontend/src/app/dashboard/finance/page.tsx:10`, `frontend/src/app/dashboard/finance/page.tsx:16`, `frontend/src/app/dashboard/finance/page.tsx:19`, `frontend/src/app/dashboard/finance/page.tsx:27`, `frontend/src/app/dashboard/finance/page.tsx:28`).

| Navigation tab | Route | Matrix tabs it covers | Source |
|---|---|---|---|
| Masters | `/dashboard/finance/masters` | company_fy, account_groups, ledgers, ledger_settings, gst_rates, bank_cash_accounts, vendors, internal_orders, opening_balances | `frontend/src/components/finance/FinanceNav.tsx:17` |
| Journals | `/dashboard/finance/ledger` | journal_vouchers, day_book, ledger_statement, period_close | `frontend/src/components/finance/FinanceNav.tsx:18` |
| Purchase | `/dashboard/finance/purchase` | purchase_invoices, debit_notes | `frontend/src/components/finance/FinanceNav.tsx:19` |
| Sales | `/dashboard/finance/sales` | sales_invoices, credit_notes | `frontend/src/components/finance/FinanceNav.tsx:20` |
| Payments | `/dashboard/finance/payments` | payments, payment_runs | `frontend/src/components/finance/FinanceNav.tsx:21` |
| Bank & Cash | `/dashboard/finance/banking` | bank_book, reconciliation, liquidity, guarantees | `frontend/src/components/finance/FinanceNav.tsx:22` |
| GST | `/dashboard/finance/gst` | gst | `frontend/src/components/finance/FinanceNav.tsx:23` |
| Outstanding | `/dashboard/finance/outstanding` | outstanding, collections, disputes, credit_management | `frontend/src/components/finance/FinanceNav.tsx:24` |
| Inventory | `/dashboard/finance/inventory` | inventory | `frontend/src/components/finance/FinanceNav.tsx:25` |
| Assets | `/dashboard/finance/assets` | fixed_assets, depreciation, tax_depreciation | `frontend/src/components/finance/FinanceNav.tsx:26` |
| Currencies & FX | `/dashboard/finance/currencies` | currencies | `frontend/src/components/finance/FinanceNav.tsx:27` |
| Reports | `/dashboard/finance/reports` | financial_reports, year_end_close | `frontend/src/components/finance/FinanceNav.tsx:28` |
| Controlling | `/dashboard/finance/controlling` | co_planning, activity_rates, allocations, overhead | `frontend/src/components/finance/FinanceNav.tsx:29` |
| Costing & Profitability | `/dashboard/finance/costing` | product_costing, profit_centers, profitability | `frontend/src/components/finance/FinanceNav.tsx:30` |
| Settings (gear) | `/dashboard/finance/settings` | settings | `frontend/src/components/finance/FinanceNav.tsx:31` |

The routes `/dashboard/finance/ar-ap`, `/dashboard/finance/outstanding/msme` and others are sub-pages; the old AR/AP page redirects to Purchase (`frontend/src/app/dashboard/finance/ar-ap/page.tsx:6`).

## 4. The permission matrix of Finance & Accounting

Each row is a tab of the matrix (the Role & Permissions editor groups the tabs under the group heading). The bundles are: view only; CRUD = view, create, edit, delete; DOC = CRUD plus export and print; REPORT = view, export, print; WORKFLOW = view, create, edit, delete, approve, reject, export, print; SETTINGS = view, edit (`backend/app/core/permission_registry.py:31`, `backend/app/core/permission_registry.py:37`). Document tabs that go through approval add submit and cancel.

| Tab key | Label | Group | Actions | Source |
|---|---|---|---|---|
| `company_fy` | Company & FY | Masters | view | `backend/app/core/permission_registry.py:250` |
| `account_groups` | Account Groups | Masters | view, create, edit, delete | `backend/app/core/permission_registry.py:251` |
| `ledgers` | Ledgers | Masters | view, create, edit, delete, export, import | `backend/app/core/permission_registry.py:252` |
| `ledger_settings` | Ledger Settings | Masters | view, edit | `backend/app/core/permission_registry.py:253` |
| `gst_rates` | GST Rates | Masters | view, create, edit, delete | `backend/app/core/permission_registry.py:254` |
| `bank_cash_accounts` | Bank & Cash | Masters | view, create, edit, delete | `backend/app/core/permission_registry.py:255` |
| `vendors` | Vendors | Masters | view, create, edit, delete, export, import | `backend/app/core/permission_registry.py:256` |
| `internal_orders` | Internal Orders | Masters | view, create, edit, delete | `backend/app/core/permission_registry.py:257` |
| `opening_balances` | Opening Balances | Masters | view, edit, import | `backend/app/core/permission_registry.py:258` |
| `settings` | Finance Settings | Masters | view, edit | `backend/app/core/permission_registry.py:259` |
| `currencies` | Currencies & FX | Currencies & FX | view, create, edit, approve, export (approve = month-end revaluation) | `backend/app/core/permission_registry.py:260` |
| `journal_vouchers` | Journal Vouchers | Journals | view, create, edit, delete, submit, approve, reject, cancel, export, print | `backend/app/core/permission_registry.py:261` |
| `day_book` | Day Book | Journals | view, export, print | `backend/app/core/permission_registry.py:262` |
| `ledger_statement` | Ledger Statement | Journals | view, export, print | `backend/app/core/permission_registry.py:263` |
| `period_close` | Period Close | Journals | view, edit, approve | `backend/app/core/permission_registry.py:264` |
| `purchase_invoices` | Purchase Invoices | Purchase | view, create, edit, delete, submit, approve, reject, cancel, export, print | `backend/app/core/permission_registry.py:265` |
| `debit_notes` | Debit Notes | Purchase | same as Purchase Invoices | `backend/app/core/permission_registry.py:266` |
| `sales_invoices` | Sales Invoices | Sales | view, create, edit, delete, submit, approve, reject, cancel, export, print | `backend/app/core/permission_registry.py:267` |
| `credit_notes` | Credit Notes | Sales | same as Sales Invoices | `backend/app/core/permission_registry.py:268` |
| `payments` | Payments & Receipts | Payments | view, create, edit, delete, approve, reject, export, print | `backend/app/core/permission_registry.py:269` |
| `payment_runs` | Payment Runs | Payments | view, create, edit, delete, submit, approve, reject, cancel, export, print | `backend/app/core/permission_registry.py:270` |
| `bank_book` | Bank / Cash Book | Bank & Cash | view, export, print | `backend/app/core/permission_registry.py:271` |
| `reconciliation` | Reconciliation (BRS) | Bank & Cash | view, create, edit, delete, export | `backend/app/core/permission_registry.py:272` |
| `liquidity` | Liquidity Forecast | Bank & Cash | view, create, edit, delete, export, print (create, edit, delete = planned cash items) | `backend/app/core/permission_registry.py:273` |
| `guarantees` | Guarantees & EMD | Bank & Cash | view, create, edit, delete, submit, approve, reject, cancel, export, print | `backend/app/core/permission_registry.py:274` |
| `gst` | GST Registers & Returns | GST | view, edit, export, print | `backend/app/core/permission_registry.py:275` |
| `outstanding` | Receivables & Payables | Outstanding | view, export, print | `backend/app/core/permission_registry.py:276` |
| `collections` | Collections & Dunning | Outstanding | view, create, edit, export, print | `backend/app/core/permission_registry.py:277` |
| `disputes` | Disputes | Outstanding | view, create, edit, export | `backend/app/core/permission_registry.py:278` |
| `credit_management` | Credit Management | Outstanding | view, approve, export (approve = release a credit block) | `backend/app/core/permission_registry.py:279` |
| `inventory` | Inventory | Inventory | view, edit, export, print | `backend/app/core/permission_registry.py:280` |
| `fixed_assets` | Asset Register | Assets | view, create, edit, delete, export | `backend/app/core/permission_registry.py:281` |
| `depreciation` | Depreciation | Assets | view, approve, export (run and reverse = approve) | `backend/app/core/permission_registry.py:282` |
| `tax_depreciation` | Tax Depreciation & Deferred Tax | Assets | view, edit, export | `backend/app/core/permission_registry.py:283` |
| `financial_reports` | Financial Reports | Reports | view, export, print | `backend/app/core/permission_registry.py:284` |
| `year_end_close` | Year-end Close | Reports | view, approve | `backend/app/core/permission_registry.py:285` |
| `product_costing` | Cost Estimates | Costing & Profitability | view, create, edit, delete, approve, export, print (approve = release to standard price) | `backend/app/core/permission_registry.py:287` |
| `profit_centers` | Profit Centres | Costing & Profitability | view, create, edit, delete | `backend/app/core/permission_registry.py:288` |
| `profitability` | Profitability | Costing & Profitability | view, export, print | `backend/app/core/permission_registry.py:289` |
| `co_planning` | Planning | Controlling | view, create, edit, delete, approve, export, import (approve = lock a plan) | `backend/app/core/permission_registry.py:291` |
| `activity_rates` | Activity Rates | Controlling | view, create, edit, delete | `backend/app/core/permission_registry.py:292` |
| `allocations` | Allocations | Controlling | view, create, edit, delete, approve | `backend/app/core/permission_registry.py:293` |
| `overhead` | Overhead | Controlling | view, create, edit, delete, approve | `backend/app/core/permission_registry.py:294` |

The matrix has no row for MSME dues (it is a feature of Receivables & Payables) and none for the reconciliation of fixed assets (a feature of Asset Register).

## 5. Features of Finance

The feature entries are declared in two files, Part A (journals, masters, payments, purchase, sales) and Part B (bank, assets, GST, currencies, inventory, outstanding, costing, controlling). Each action lists the tab action it inherits from (`feature action <- tab action`) (`backend/app/core/features/accounts.py:1`, `backend/app/core/features/accounts_b.py:1`).

| Tab | Feature key | Label | Kind | Actions (inherits from tab action) | Source |
|---|---|---|---|---|---|
| journal_vouchers | `reversal` | Reverse posted journals | action | view <- view; cancel <- reject | `backend/app/core/features/accounts.py:29` |
| journal_vouchers | `change_history` | Change history | section | view <- view | `backend/app/core/features/accounts.py:32` |
| journal_vouchers, purchase_invoices, debit_notes, sales_invoices, credit_notes, payments | `proof` | Supporting documents | section | view <- view; create <- create; delete <- delete | `backend/app/core/features/accounts.py:18`, `backend/app/core/features/accounts.py:35`, `backend/app/core/features/accounts.py:49`, `backend/app/core/features/accounts.py:52`, `backend/app/core/features/accounts.py:67`, `backend/app/core/features/accounts.py:74`, `backend/app/core/features/accounts.py:91` |
| purchase_invoices | `variance_approval` | Approve 3-way-match variance | action | view <- view; approve <- approve | `backend/app/core/features/accounts.py:43` |
| purchase_invoices | `settlements` | Payments against the invoice | section | view <- view | `backend/app/core/features/accounts.py:46` |
| sales_invoices | `bill_from_so` | Bill from sales order | action | view <- view; create <- create | `backend/app/core/features/accounts.py:58` |
| sales_invoices | `e_invoice` | E-invoice details | action | view <- view; edit <- edit | `backend/app/core/features/accounts.py:61` |
| sales_invoices | `settlements` | Receipts against the invoice | section | view <- view | `backend/app/core/features/accounts.py:64` |
| sales_invoices | `billing_due` | Billing Due tab | subtab | view <- view | `backend/app/core/features/accounts.py:68` |
| payments | `allocation` | Allocate payments to bills | action | view <- view; edit <- edit | `backend/app/core/features/accounts.py:80` |
| payments | `write_offs` | Write-offs & short payments | action | view <- view; create <- edit; cancel <- reject | `backend/app/core/features/accounts.py:83` |
| payments | `cancellation` | Cancel payment vouchers | action | view <- view; cancel <- reject | `backend/app/core/features/accounts.py:86` |
| payments | `advances` | Advances & write-offs page | subtab | view <- view | `backend/app/core/features/accounts.py:92` |
| payment_runs | `execution` | Execute payment runs | action | view <- view; create <- create | `backend/app/core/features/accounts.py:100` |
| payment_runs | `bank_file` | Download bank payment file | action | view <- view; export <- export | `backend/app/core/features/accounts.py:103` |
| vendors | `bank_details` | Vendor bank details | section | view <- view; create <- create; edit <- edit | `backend/app/core/features/accounts.py:112` |
| reconciliation | `bank_statements` | Bank statement import | section | view <- view; create <- create; delete <- delete | `backend/app/core/features/accounts_b.py:21` |
| reconciliation | `book_statement_lines` | Book from statement | action | view <- view; create <- edit | `backend/app/core/features/accounts_b.py:24` |
| reconciliation | `completion` | Complete reconciliation | action | view <- view; approve <- edit | `backend/app/core/features/accounts_b.py:27` |
| guarantees | `lifecycle` | Issue, extend & release | action | view <- view; edit <- edit | `backend/app/core/features/accounts_b.py:34` |
| guarantees | `bank_postings` | Margin money & commission | action | view <- view; create <- edit | `backend/app/core/features/accounts_b.py:37` |
| guarantees | `invocation` | Record invocation | action | view <- view; approve <- approve | `backend/app/core/features/accounts_b.py:40` |
| guarantees | `instrument_copy` | Instrument copy | section | view <- view; create <- edit | `backend/app/core/features/accounts_b.py:43` |
| fixed_assets | `capitalisation` | Capitalisation | subtab | view <- view; create <- create | `backend/app/core/features/accounts_b.py:52` |
| fixed_assets | `retirements` | Retirements | subtab | view <- view; create <- edit | `backend/app/core/features/accounts_b.py:55` |
| fixed_assets | `asset_reconciliation` | Asset reconciliation | subtab | view <- view | `backend/app/core/features/accounts_b.py:58` |
| depreciation | `reversal` | Reverse depreciation runs | action | view <- view; cancel <- approve | `backend/app/core/features/accounts_b.py:65` |
| gst | `gstr1` | GSTR-1 | subtab | view <- view | `backend/app/core/features/accounts_b.py:74` |
| gst | `gstr3b` | GSTR-3B | subtab | view <- view | `backend/app/core/features/accounts_b.py:76` |
| gst | `itc_setoff` | ITC set-off | subtab | view <- view; approve <- edit | `backend/app/core/features/accounts_b.py:78` |
| currencies | `exchange_rates` | Exchange rates | action | view <- view; create <- create | `backend/app/core/features/accounts_b.py:85` |
| currencies | `revaluation` | FX revaluation | subtab | view <- view; approve <- approve; cancel <- approve | `backend/app/core/features/accounts_b.py:88` |
| inventory | `purchase_sales_impact` | Purchase / sales impact | subtab | view <- view | `backend/app/core/features/accounts_b.py:95` |
| inventory | `closing_stock` | Closing stock | subtab | view <- view; create, edit, approve, cancel <- edit | `backend/app/core/features/accounts_b.py:97` |
| outstanding | `receivables` | Receivables (customers) | subtab | view <- view | `backend/app/core/features/accounts_b.py:106` |
| outstanding | `payables` | Payables (vendors) | subtab | view <- view | `backend/app/core/features/accounts_b.py:108` |
| outstanding | `msme_dues` | MSME dues | subtab | view <- view | `backend/app/core/features/accounts_b.py:110` |
| collections | `dunning` | Dunning & reminder letters | action | view <- view; create <- create; edit <- edit; cancel <- edit; print <- view | `backend/app/core/features/accounts_b.py:116` |
| disputes | `resolution` | Resolve disputes | action | view <- view; approve <- edit | `backend/app/core/features/accounts_b.py:123` |
| product_costing | `order_variance` | Order variance | subtab | view <- view | `backend/app/core/features/accounts_b.py:132` |
| product_costing | `price_history` | Standard price history | section | view <- view | `backend/app/core/features/accounts_b.py:134` |
| profit_centers | `pl_report` | Profit centre P&L | subtab | view <- view | `backend/app/core/features/accounts_b.py:140` |
| profit_centers | `assignment` | Assign & re-derive | action | view <- view; edit <- edit | `backend/app/core/features/accounts_b.py:143` |
| profitability | `line_items` | Line-item drill-down | section | view <- view | `backend/app/core/features/accounts_b.py:149` |
| co_planning | `plan_vs_actual` | Plan vs actual | subtab | view <- view | `backend/app/core/features/accounts_b.py:157` |
| allocations | `reversal` | Reverse allocation runs | action | view <- view; cancel <- approve | `backend/app/core/features/accounts_b.py:162` |
| overhead | `reversal` | Reverse overhead runs | action | view <- view; cancel <- approve | `backend/app/core/features/accounts_b.py:169` |

Period close and year-end close have no features: closing and reopening are the tab's Approve grant (`backend/app/core/features/accounts.py:10`, `backend/app/core/features/accounts.py:11`). The Part B header states that no "sensitive data" switch exists in Finance, because every Finance tab is money by nature (`backend/app/core/features/accounts_b.py:13`, `backend/app/core/features/accounts_b.py:14`). The tab Payments & Receipts used to have "payment_block"; it was removed on 2026-11-03 and the route now checks Payments > Edit (`backend/app/core/features/accounts.py:89`, `backend/app/core/features/accounts.py:90`).

### 5.1 Role-wise screen visibility

These Finance screens have role-wise visibility settings (what a member sees on the form and list). Hiding a section or column is on screen only; dropdown values that a role does not allow are also refused by the server (`backend/app/core/features/accounts.py:117`, `backend/app/core/features/accounts.py:119`, `backend/app/core/features/accounts.py:122`, `backend/app/core/features/accounts.py:123`).

| Screen | Sections (locked = holds a required field) | Options | Table columns | Source |
|---|---|---|---|---|
| "Vendors — form & list" (`accounts:vendors`) | vendor (locked), gst_pan (locked), address, contact, referral (locked), bank_details, terms | GST registration (regular, composition, unregistered, overseas, sez), Vendor status (active, inactive, blocked) | gst_type, gstin, city_state, payment_days, referred_by, created_by | `backend/app/core/features/accounts.py:142`, `backend/app/core/features/accounts.py:147`, `backend/app/core/features/accounts.py:157`, `backend/app/core/features/accounts.py:160`, `backend/app/core/features/accounts.py:165` |
| "Payments & Receipts — voucher form & list" (`accounts:payments`) | voucher (locked), bank_mode (locked), advance, narration, documents (locked), summary | Voucher type (vendor, customer, expense, other_receipt, contra), Payment mode (cheque, neft, rtgs, imps, upi, cash, dd) | type, party, bank, mode, bank_reco | `backend/app/core/features/accounts.py:170`, `backend/app/core/features/accounts.py:174`, `backend/app/core/features/accounts.py:183`, `backend/app/core/features/accounts.py:185`, `backend/app/core/features/accounts.py:190` |

The legacy voucher type `employee` is reserved and not offered (`backend/app/core/features/accounts.py:136`). The labels of the options are "Regular", "Composition", "Unregistered", "Overseas (import)", "SEZ", "Active", "Inactive", "Blocked", "Vendor payment", "Customer receipt", "Expense payment", "Other receipt", "Contra (bank / cash transfer)", "Cheque", "NEFT", "RTGS", "IMPS", "UPI", "Cash", "Demand Draft" (`backend/app/core/features/accounts.py:133`, `backend/app/core/features/accounts.py:135`, `backend/app/core/features/accounts.py:137`, `backend/app/core/features/accounts.py:139`). A customer collection recorded from a sales invoice is checked against the same payment type and mode options (`backend/app/modules/accounts/routes/ar_transactions.py:213`, `backend/app/modules/accounts/routes/ar_transactions.py:214`).

## 6. Data scope

The data scope answers "which records". Permissions say what a user may do on a tab; the scope limits the rows. The levels are `own`, `assigned`, `department`, `plant`, `multi_plant` and `organization`, labelled "Own records", "Own + assigned", "Department", "Plant / branch", "Multiple plants" and "Entire organization" (`backend/app/core/data_scope.py:36`, `backend/app/core/data_scope.py:37`, `backend/app/core/data_scope.py:44`). A user's scope for a module is the widest scope among their active roles that open the module, unless the user has a personal override; admins are organization-wide; a role that sets no scope for a module gets the default scope, own plus assigned (`backend/app/core/data_scope.py:13`, `backend/app/core/data_scope.py:15`, `backend/app/core/data_scope.py:17`). The owner of a record is its creator, and a user also sees any record they are an approver on or decided (`backend/app/core/data_scope.py:219`, `backend/app/core/data_scope.py:222`, `backend/app/core/data_scope.py:196`, `backend/app/core/data_scope.py:200`). A record outside the scope answers 403 "This <label> is outside your data access — your scope for this module is '<level label>'. Ask an admin to widen it in Organization › Role & Permissions (Data access column of your role) if you need it." (`backend/app/core/data_scope.py:319`, `backend/app/core/data_scope.py:320`, `backend/app/core/data_scope.py:321`, `backend/app/core/data_scope.py:322`).

Finance registers these record types (owner = creator, `created_by_id`) (`backend/app/modules/accounts/access.py:92`, `backend/app/modules/accounts/access.py:97`):

| Record | Entity type | Label in the 403 text | Source |
|---|---|---|---|
| Journal entry | `accounts_journal_entry` | journal entry | `backend/app/modules/accounts/access.py:92`, `backend/app/modules/accounts/access.py:63` |
| Purchase invoice (vendor invoice) | `accounts_vendor_invoice` | purchase invoice | `backend/app/modules/accounts/access.py:93`, `backend/app/modules/accounts/access.py:64` |
| Sales invoice | `accounts_ar_transaction` | sales invoice | `backend/app/modules/accounts/access.py:94`, `backend/app/modules/accounts/access.py:65` |
| Debit and credit note | `accounts_party_note` | debit/credit note | `backend/app/modules/accounts/access.py:95`, `backend/app/modules/accounts/access.py:66` |
| Payment voucher | `accounts_payment` | payment voucher | `backend/app/modules/accounts/access.py:96`, `backend/app/modules/accounts/access.py:67` |
| Bank reconciliation | `accounts_bank_reconciliation` | bank reconciliation | `backend/app/modules/accounts/access.py:97`, `backend/app/modules/accounts/access.py:68` |
| Bank guarantee | `accounts_bank_guarantee` | bank guarantee | `backend/app/modules/accounts/services/guarantees.py:43`, `backend/app/modules/accounts/services/guarantees.py:52` |

None of these models carries a plant column, so a plant scope is resolved through the plant of the person who made the record (`backend/app/modules/accounts/access.py:5`, `backend/app/modules/accounts/access.py:6`, `backend/app/core/data_scope.py:246`, `backend/app/core/data_scope.py:247`). The module header states that masters (ledgers, vendors, internal orders, bank accounts) are not scoped, and that aggregate reports (trial balance, P&L, balance sheet, cash flow, ageing, outstanding, GST returns, liquidity) are not scoped: "a scoped total would silently be a wrong total", so they stay gated by their tab's view permission (`backend/app/modules/accounts/access.py:8`, `backend/app/modules/accounts/access.py:9`, `backend/app/modules/accounts/access.py:10`, `backend/app/modules/accounts/access.py:11`, `backend/app/modules/accounts/access.py:12`, `backend/app/modules/accounts/access.py:13`). Credit releases, collection notes, reminder letters and disputes are not registered either; any holder of their tab sees all rows ([receivables-and-collections.md](receivables-and-collections.md)). Payment runs, period closes, internal orders and the other records of the Finance tables are not in the registry. A data-scope note ("ScopeNote") appears on the lists of scoped records, for example Sales Invoices and Credit Notes (`frontend/src/app/dashboard/finance/sales/page.tsx:286`, `frontend/src/app/dashboard/finance/sales/page.tsx:723`).

## 7. Approvals

All approval types of Finance are registered in the central approval engine; Organization > Approval Workflows can change the stages of each. The code gives only the default stages. The flag "Finance Manager" of a user is no longer a default approver: the role matrix decides (owner, 2026-11-14), and an administrator can still name flag holders in Approval Workflows (`backend/app/modules/accounts/access.py:29`, `backend/app/modules/accounts/access.py:34`, `backend/app/modules/accounts/access.py:35`, `backend/app/modules/accounts/access.py:36`, `backend/app/modules/accounts/access.py:37`).

Approval level names: the screens and stage names say "Director" for the approver rule that the code keys `partner` and the user flag `is_partner`, and "Senior manager" for the rule `director` and the flag `is_director`; the keys keep their old names (`backend/app/modules/organization/models/approval.py:29`, `backend/app/modules/organization/models/approval.py:30`, `backend/app/modules/organization/services/approval_engine.py:501`). Every Finance stage below that says "Director" uses the `partner` rule (`backend/app/modules/accounts/access.py:619`).

Common flags: documents (`_DOC`): the module key `accounts`, a permission grant is required to act, no self approval, approvers need not be distinct people across stages. Process types (`_PROCESS`): the same except self approval is allowed, so a holder's own click closes at once (`backend/app/modules/accounts/access.py:494`, `backend/app/modules/accounts/access.py:542`).

| Key | Label | Matrix tab | Entity type | Default stages | When approved | Source |
|---|---|---|---|---|---|---|
| `accounts.journal_voucher` | Manual journal voucher | journal_vouchers | `accounts_journal_entry` | "Journal approver": any holder of Journal Vouchers > Approve | Draft journal posted; a reversal draft completes the reversal; on rejection the draft is cancelled | `backend/app/modules/accounts/access.py:496`, `backend/app/modules/accounts/access.py:503`, `backend/app/modules/accounts/access.py:346` |
| `accounts.purchase_invoice` | Purchase invoice | purchase_invoices | `accounts_vendor_invoice` | "3-way-match variance" (holders of Purchase Invoices > Approve 3-way-match variance, only when `has_variance`), then "Posting approver" (holders of Purchase Invoices > Approve) | Bill posted; role event `purchase_invoice_posted`; on rejection the bill is cancelled | `backend/app/modules/accounts/access.py:506`, `backend/app/modules/accounts/access.py:515`, `backend/app/modules/accounts/access.py:371` |
| `accounts.sales_invoice` | Sales invoice | sales_invoices | `accounts_ar_transaction` | "Invoice approver": any holder of Sales Invoices > Approve | Invoice numbered and posted | `backend/app/modules/accounts/access.py:523`, `backend/app/modules/accounts/access.py:526`, `backend/app/modules/accounts/access.py:399` |
| `accounts.debit_note` | Debit note | debit_notes | `accounts_party_note` | "Debit note approver": any holder of Debit Notes > Approve | Note posted | `backend/app/modules/accounts/access.py:529`, `backend/app/modules/accounts/access.py:532`, `backend/app/modules/accounts/access.py:421` |
| `accounts.credit_note` | Credit note | credit_notes | `accounts_party_note` | "Credit note approver": any holder of Credit Notes > Approve | Note posted | `backend/app/modules/accounts/access.py:535`, `backend/app/modules/accounts/access.py:538`, `backend/app/modules/accounts/access.py:421` |
| `accounts.period_close` | Accounting period close | period_close | `accounts_period_close` (entity id = YYYYMM) | "Period close approver": holders of Period Close > Approve | The month is closed; role event `period_closed` | `backend/app/modules/accounts/access.py:544`, `backend/app/modules/accounts/access.py:548`, `backend/app/modules/accounts/access.py:439` |
| `accounts.depreciation_run` | Depreciation run | depreciation | `accounts_depreciation_run` (entity id = YYYYMM) | "Depreciation approver": holders of Depreciation > Approve | The month's depreciation is run | `backend/app/modules/accounts/access.py:550`, `backend/app/modules/accounts/access.py:554`, `backend/app/modules/accounts/access.py:456` |
| `accounts.year_end_close` | Financial year close | year_end_close | `accounts_year_end_close` (entity id = the year's start year) | "Year-end close approver": holders of Year-end Close > Approve | The year is closed | `backend/app/modules/accounts/access.py:556`, `backend/app/modules/accounts/access.py:560`, `backend/app/modules/accounts/access.py:467` |
| `accounts.payment_voucher` | Payment voucher | payments | `accounts_payment` | "Finance approver" (holders of Payments & Receipts > Approve), then "Director (final approval)" | Held voucher posted; on rejection or return the voucher is rejected | `backend/app/modules/accounts/access.py:606`, `backend/app/modules/accounts/access.py:618`, `backend/app/modules/accounts/access.py:566` |
| `accounts.payment_run` | Payment run (proposal) | payment_runs | `accounts_payment_proposal` | "Finance approver" (holders of Payment Runs > Approve), then "Director (final approval)" | Run status `approved`; role event `payment_run_approved`; on rejection `rejected`, on a return `draft` | `backend/app/modules/accounts/access.py:622`, `backend/app/modules/accounts/access.py:630`, `backend/app/modules/accounts/access.py:584` |
| `accounts.credit_release` | Credit block release | credit_management | `accounts_credit_release` | "Finance approver" (holders of Credit Management > Approve), then "Director (large excess)" when the excess is above 2,500,000; comment required on approval | Release `released` with a validity date | `backend/app/modules/accounts/receivables_access.py:64`, `backend/app/modules/accounts/receivables_access.py:74`, `backend/app/modules/accounts/receivables_access.py:80` |
| `accounts.bank_guarantee` | Bank guarantee / LC / EMD | guarantees | `accounts_bank_guarantee` | "Finance approver" (holders of Guarantees & EMD > Approve), then "Director (final approval)"; comment, no self approval | Instrument `approved`; on rejection back to `draft` | `backend/app/modules/accounts/services/guarantees.py:231`, `backend/app/modules/accounts/services/guarantees.py:239`, `backend/app/modules/accounts/services/guarantees.py:201` |
| `accounts.internal_order_reopen` | Reopen closed internal order | internal_orders | `accounts_internal_order` | "Director" only (the approver rule "Any company Director"); no permission grant required, self approval allowed | Closed order goes to `in_progress` | `backend/app/modules/accounts/routes/internal_orders.py:152`, `backend/app/modules/accounts/routes/internal_orders.py:166`, `backend/app/modules/accounts/routes/internal_orders.py:171` |

Details by type:

- **Purchase invoice.** Approving the variance stage needs the feature grant whether the click is made on the Finance screen or in the central Approvals inbox; the rest of the invoice's approval needs the tab's Approve (`backend/app/modules/accounts/access.py:484`, `backend/app/modules/accounts/access.py:490`, `backend/app/modules/accounts/access.py:491`). Once the variance stage is approved the variance approval is recorded on the invoice (`backend/app/modules/accounts/access.py:325`, `backend/app/modules/accounts/access.py:340`).
- **Payment voucher.** Vendor payments, customer receipts whose write-offs exceed the limit in Finance Settings and expense payments above their limit are held until approved; the person who recorded the payment cannot approve it (`backend/app/modules/accounts/access.py:609`, `backend/app/modules/accounts/access.py:610`, `backend/app/modules/accounts/access.py:611`). The rule that decides which vouchers are held is in `_needs_approval` (`backend/app/modules/accounts/routes/payments.py:270`).
- **Payment run.** The approval email lists who gets paid, with masked bank details (section 8.3) (`backend/app/modules/accounts/access.py:627`, `backend/app/modules/accounts/access.py:628`).
- **Internal order reopen.** A Director's own click reopens at once; anyone else's request waits (HTTP 202) (`backend/app/modules/accounts/routes/internal_orders.py:183`, `backend/app/modules/accounts/routes/internal_orders.py:185`).

### 7.1 Engine helpers

| Helper | Behaviour | Source |
|---|---|---|
| `submit_document` | Starts or restarts approval; a document already waiting gives 409 "<reference or title> is already waiting for approval (<stage>). Withdraw it from the Approval panel first if you need to change it."; excludes the maker and the submitter from the approvers; fires the "waiting for approval" role event | `backend/app/modules/accounts/access.py:237`, `backend/app/modules/accounts/access.py:246`, `backend/app/modules/accounts/access.py:249`, `backend/app/modules/accounts/access.py:250` |
| `approve_now` | The approver's one click: decides the pending request, or submits a never-submitted draft on the maker's behalf and decides it in one transaction; the maker gets 403 "You recorded this <label>, so you can't approve or post it yourself — another finance user must do that (maker-checker)." where <label> is the lower-cased label of the approval type | `backend/app/modules/accounts/access.py:254`, `backend/app/modules/accounts/access.py:264`, `backend/app/modules/accounts/access.py:266`, `backend/app/modules/accounts/access.py:268`, `backend/app/modules/accounts/access.py:272` |
| `submit_process` | For period-end processes: submits and, if the person who clicked is an approver of the first stage, approves at once | `backend/app/modules/accounts/access.py:276`, `backend/app/modules/accounts/access.py:287` |
| `cancel_live` | Closes the live approval of a record that was discarded or cancelled; the engine allows the submitter, an admin or a holder of the tab's Cancel permission | `backend/app/modules/accounts/access.py:292`, `backend/app/modules/accounts/access.py:296` |
| `approval_states`, `approval_state` | Latest approval request per record for list screens: status, current stage name, request id | `backend/app/modules/accounts/access.py:199`, `backend/app/modules/accounts/access.py:227` |
| `period_entity_id`, `fy_entity_id` | The period-end processes have no row before they run, so `YYYY-MM` becomes `YYYYMM` and `2026-27` becomes 2026; a bad value gives 400 "'<period>' isn't an accounting period — use YYYY-MM, e.g. 2026-10." or "'<code>' isn't a financial year code — use e.g. 2026-27." | `backend/app/modules/accounts/access.py:180`, `backend/app/modules/accounts/access.py:189`, `backend/app/modules/accounts/access.py:196` |
| `_as_http` | Service errors inside an approval callback surface as real HTTP reasons: PermissionError becomes 403, ValueError 400 | `backend/app/modules/accounts/access.py:102`, `backend/app/modules/accounts/access.py:108` |

The maker-checker rule is also in the service layer: `_ensure_not_maker` refuses the person who recorded a document from approving, posting or paying it, "Applies to admins too" (`backend/app/modules/accounts/service.py:433`, `backend/app/modules/accounts/service.py:436`).

## 8. Notifications

### 8.1 How an event reaches a person

Role events: an administrator subscribes a role (Organization › Roles › Notifications) to an event and picks the channels (bell, email, Teams); the subscription is stored on the role. A person also may hold a personal override that replaces the role's channels for that event; an empty list switches the event off for them (`backend/app/core/notification_events.py:1`, `backend/app/core/notification_events.py:4`, `backend/app/core/notification_events.py:240`, `backend/app/core/notification_events.py:243`). A member receives an event only when (`backend/app/core/notification_events.py:9`, `backend/app/core/notification_events.py:259`, `backend/app/core/notification_events.py:261`):

1. they hold the event's access permission (a tab or feature grant; admins pass, here including the decision actions);
2. when the caller passes a record test, they can open that very record in their data scope;
3. they are not the person who caused the event;
4. for the bell and Teams channels their own notifications are enabled.

Email goes out after the response as a background task; a notification never breaks the business action (`backend/app/core/notification_events.py:268`, `backend/app/core/notification_events.py:280`, `backend/app/core/notification_events.py:282`, `backend/app/core/notification_events.py:220`). Events raised inside an approval decision have no request background task, so they go out on bell and Teams only (`backend/app/core/events/accounts.py:11`, `backend/app/core/events/accounts.py:12`). The approval engine's own direct notices (stage approvers on submit, the requester on the outcome) are kept; those people are skipped by the role event (`backend/app/core/events/accounts.py:8`, `backend/app/core/events/accounts.py:9`, `backend/app/core/events/accounts.py:10`).

Finance sends role events through two helpers. `access.role_event` makes a member able to open the record for the scoped record types journal, vendor invoice, sales invoice and payment; for other entity types no record test is applied (`backend/app/modules/accounts/access.py:125`, `backend/app/modules/accounts/access.py:132`, `backend/app/modules/accounts/access.py:140`, `backend/app/modules/accounts/access.py:144`). `role_events_b.fire` applies the record test when a record is passed and never raises; a failure is logged as "Finance role event '<event>' failed" (`backend/app/modules/accounts/role_events_b.py:12`, `backend/app/modules/accounts/role_events_b.py:21`, `backend/app/modules/accounts/role_events_b.py:31`, `backend/app/modules/accounts/role_events_b.py:33`). `step_approvers` returns the people the engine already told directly (`backend/app/modules/accounts/role_events_b.py:36`).

The "waiting" events use the text "<reference or title> waiting for approval" (or "variance approval" for a purchase bill outside tolerance) with "<requester> submitted <title> for <amount>; it needs <approval | its 3-way-match variance approved (PO / GRN / invoice differ beyond tolerance)>. Open it in Finance and approve or reject it from the Approval panel." (`backend/app/modules/accounts/access.py:154`, `backend/app/modules/accounts/access.py:159`, `backend/app/modules/accounts/access.py:166`, `backend/app/modules/accounts/access.py:167`, `backend/app/modules/accounts/access.py:168`, `backend/app/modules/accounts/access.py:169`).

### 8.2 Role events

| Event key | Label | Needs | Default channels | Kind | Fired from | Source |
|---|---|---|---|---|---|---|
| `journal_submitted` | Journal voucher waiting for approval | Journal Vouchers > Approve | bell, Teams | approval | Submit of a journal | `backend/app/core/events/accounts.py:16`, `backend/app/modules/accounts/access.py:127` |
| `purchase_invoice_submitted` | Purchase invoice waiting for approval | Purchase Invoices > Approve | bell | approval | Submit of a vendor bill | `backend/app/core/events/accounts.py:21`, `backend/app/modules/accounts/access.py:127` |
| `purchase_invoice_variance` | Purchase invoice variance waiting for approval | Purchase Invoices > Approve 3-way-match variance | bell, Teams | approval | Submit of a bill with a variance | `backend/app/core/events/accounts.py:26`, `backend/app/modules/accounts/access.py:161` |
| `sales_invoice_submitted` | Sales invoice waiting for approval | Sales Invoices > Approve | bell | approval | Submit of a sales invoice | `backend/app/core/events/accounts.py:31`, `backend/app/modules/accounts/access.py:128` |
| `payment_submitted` | Payment voucher waiting for approval | Payments & Receipts > Approve | bell, Teams | approval | A voucher held for approval | `backend/app/core/events/accounts.py:36`, `backend/app/modules/accounts/access.py:128` |
| `payment_run_submitted` | Payment run waiting for approval | Payment Runs > Approve | bell, Teams | approval | Submit of a payment run | `backend/app/core/events/accounts.py:41`, `backend/app/modules/accounts/access.py:129` |
| `period_close_requested` | Period close waiting for approval | Period Close > Approve | bell, Teams | approval | Request to close a month | `backend/app/core/events/accounts.py:46`, `backend/app/modules/accounts/routes/period_close.py:76` |
| `year_close_requested` | Financial year close waiting for approval | Year-end Close > Approve | bell, Teams | approval | Request to close a year | `backend/app/core/events/accounts.py:51`, `backend/app/modules/accounts/routes/reports.py:124` |
| `purchase_invoice_posted` | Vendor bill posted — due for payment | Payments & Receipts > Create | bell | info | Approval of a vendor bill | `backend/app/core/events/accounts.py:58`, `backend/app/modules/accounts/access.py:388` |
| `sales_invoice_e_invoice_pending` | Sales invoice issued without e-invoice (IRN) | Sales Invoices > E-invoice details (edit) | bell | info | Approval of a sales invoice without an IRN | `backend/app/core/events/accounts.py:63`, `backend/app/modules/accounts/access.py:410` |
| `payment_run_approved` | Payment run approved — ready to execute | Payment Runs > Execute payment runs (create) | bell, Teams | info | Last approval of a payment run | `backend/app/core/events/accounts.py:68`, `backend/app/modules/accounts/access.py:595` |
| `payment_run_executed` | Payment run executed — upload the bank file | Payment Runs > Download bank payment file (export) | bell | info | Execution of a payment run | `backend/app/core/events/accounts.py:73`, `backend/app/modules/accounts/routes/payment_proposals.py:186` |
| `period_closed` | Accounting period closed | Period Close > View | bell | info | Approval of a period close | `backend/app/core/events/accounts.py:78`, `backend/app/modules/accounts/access.py:450` |
| `guarantee_submitted` | Bank guarantee waiting for approval | Guarantees & EMD > Approve | bell, Teams | approval | Submit of an instrument | `backend/app/core/events/accounts_b.py:15`, `backend/app/modules/accounts/routes/bank_guarantees.py:147` |
| `credit_release_requested` | Credit block release requested | Credit Management > Approve | bell, Teams | approval | Request of a credit release | `backend/app/core/events/accounts_b.py:20`, `backend/app/modules/accounts/routes/receivables.py:200` |
| `depreciation_requested` | Depreciation run waiting for approval | Depreciation > Approve | bell | approval | Request of a depreciation run | `backend/app/core/events/accounts_b.py:25`, `backend/app/modules/accounts/routes/fixed_assets.py:119` |
| `cost_estimate_marked` | Cost estimate waiting for release | Cost Estimates > Approve | bell | approval | Marking of a cost estimate | `backend/app/core/events/accounts_b.py:30`, `backend/app/modules/accounts/routes/product_costing.py:205` |
| `guarantee_approved` | Bank guarantee approved — apply to the bank | Guarantees & EMD > Issue, extend & release (edit) | bell | info | Last approval of an instrument | `backend/app/core/events/accounts_b.py:37`, `backend/app/modules/accounts/services/guarantees.py:218` |
| `guarantee_rejected` | Bank guarantee returned / rejected | Guarantees & EMD > View | bell | info | Rejection or return of an instrument | `backend/app/core/events/accounts_b.py:42`, `backend/app/modules/accounts/services/guarantees.py:224` |
| `guarantee_invoked` | Bank guarantee invoked | Guarantees & EMD > View | bell, Teams | info | Invocation of an instrument | `backend/app/core/events/accounts_b.py:47`, `backend/app/modules/accounts/routes/bank_guarantees.py:224` |
| `credit_release_decided` | Credit release decided | Credit Management > View | bell | info | Decision on a credit release | `backend/app/core/events/accounts_b.py:52`, `backend/app/modules/accounts/receivables_access.py:56` |
| `dispute_raised` | Customer dispute raised | Disputes > View | bell | info | Raising a dispute | `backend/app/core/events/accounts_b.py:57`, `backend/app/modules/accounts/routes/receivables.py:418` |
| `dispute_resolved` | Customer dispute resolved | Disputes > View | bell | info | Resolving a dispute | `backend/app/core/events/accounts_b.py:62`, `backend/app/modules/accounts/routes/receivables.py:463` |
| `standard_price_released` | Standard price released | Cost Estimates > View | bell | info | Release of a standard price | `backend/app/core/events/accounts_b.py:67`, `backend/app/modules/accounts/routes/product_costing.py:236` |
| `closing_stock_posted` | Closing stock posted | Inventory > Closing stock (view) | bell | info | Posting of closing stock | `backend/app/core/events/accounts_b.py:72`, `backend/app/modules/accounts/routes/inventory_accounting.py:72` |
| `guarantee_expiring` | Bank guarantee expiring | Guarantees & EMD > Issue, extend & release (edit) | bell, Teams | reminder | Daily guarantee job | `backend/app/core/events/accounts_b.py:79`, `backend/app/tasks/bank_guarantee_reminders.py:66` |
| `promise_broken` | Customer promise to pay broken | Collections & Dunning > View | bell | reminder | Daily collections job | `backend/app/core/events/accounts_b.py:84`, `backend/app/modules/accounts/services/collections.py:392` |

The events' trigger texts are in the events files; the generated list in [notification events](../../03-reference/notification-events.md) shows them. The guarantee events and the reminder are described in [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md).

### 8.3 Direct notifications

A direct notification is sent straight to named people. A role never adds recipients to it; the role's Notifications tab and a user's override only choose the channels (`backend/app/core/events/direct_supply_finance.py:3`, `backend/app/core/events/direct_supply_finance.py:4`, `backend/app/core/events/direct_supply_finance.py:5`, `backend/app/core/events/direct_supply_finance.py:6`, `backend/app/core/events/direct_supply_finance.py:7`, `backend/app/core/notification_events.py:74`, `backend/app/core/notification_events.py:82`). A direct notification may also be of the kind `security`, which is always delivered by bell and Teams and never silenced; no Finance notification has that kind (`backend/app/core/notification_events.py:46`, `backend/app/core/notification_events.py:47`). Approvals, reminders and work handed to one person default to bell and Teams, results and information to the bell only (`backend/app/core/events/direct_supply_finance.py:8`, `backend/app/core/events/direct_supply_finance.py:9`, `backend/app/core/events/direct_supply_finance.py:10`, `backend/app/core/events/direct_supply_finance.py:11`).

| Notification type | Label | Recipient | Trigger | Default channels | Kind | Source |
|---|---|---|---|---|---|---|
| `accounts_dispute_assigned` | Dispute assigned to you | The owner of the dispute | A customer dispute is raised with you as its owner | bell, Teams | assignment | `backend/app/core/events/direct_supply_finance.py:206` |
| `collections_promise_broken` | Promise to pay broken | The collector who logged the promise | A promised date passes without the promised amount | bell, Teams | reminder | `backend/app/core/events/direct_supply_finance.py:210` |
| `collections_follow_up` | Collection follow-up today | The collector who logged the note | The follow-up date of a note is today | bell, Teams | reminder | `backend/app/core/events/direct_supply_finance.py:215` |
| `sales_billing_due` | Billing due on a sales order | Everyone with Finance access | A billing milestone of a sales order becomes due | bell | info | `backend/app/core/events/direct_supply_finance.py:219` |
| `credit_release_decision` | Your credit release was decided | The person who asked for the release | Finance releases or refuses it | bell | info | `backend/app/core/events/direct_supply_finance.py:223` |
| `accounts_bg_expiring` | Bank guarantee expiring | Everyone who can edit guarantees, and the creator of the guarantee | An instrument nears expiry or its claim period | bell, Teams | reminder | `backend/app/core/events/direct_scheduled.py:10` |

The Finance approval email of a payment run carries a table "Who gets paid (bank details as frozen on this run)" with the columns Vendor, "Pays (account holder)", Account, IFSC and Amount, with the account number masked to its last four digits (shown as "not set" when empty); when a vendor's bank details changed recently the title adds " - bank details changed in the last <n> days: <vendors>" (7 by default). The provider is registered for the approval key `accounts.payment_run` and is loaded when the Finance routes load (`backend/app/modules/accounts/approval_mail_lines.py:1`, `backend/app/modules/accounts/approval_mail_lines.py:3`, `backend/app/modules/accounts/approval_mail_lines.py:13`, `backend/app/modules/accounts/approval_mail_lines.py:16`, `backend/app/modules/accounts/approval_mail_lines.py:23`, `backend/app/modules/accounts/approval_mail_lines.py:24`, `backend/app/modules/accounts/approval_mail_lines.py:26`, `backend/app/modules/accounts/approval_mail_lines.py:30`, `backend/app/modules/accounts/access.py:637`).

## 9. Scheduled jobs

The scheduler is an APScheduler background scheduler in the time zone Asia/Kolkata (`backend/app/main.py:927`). Finance adds the jobs below (`backend/app/main.py:1041`, `backend/app/main.py:1056`):

| Job id | Time | What it does | Source |
|---|---|---|---|
| `accounts_bank_guarantee_reminders` | Daily 07:00 | For every active instrument whose expiry or claim-period end is 30, 15, 7 or 1 day(s) away, or that expired and is still open (a weekly nag), the person who recorded it and every holder of `accounts:guarantees:edit` get one bell and Teams reminder (type `accounts_bg_expiring`), at most one per user, instrument and day; subscribed roles get the role event `guarantee_expiring`; no email from a job | `backend/app/main.py:1041`, `backend/app/main.py:1042`, `backend/app/main.py:1043`, `backend/app/main.py:1044`, `backend/app/tasks/bank_guarantee_reminders.py:1`, `backend/app/tasks/bank_guarantee_reminders.py:7`, `backend/app/tasks/bank_guarantee_reminders.py:36` |
| `accounts_collection_reminders` | Daily 08:45 | Settles promises to pay; reminds the collector of broken promises and of today's follow-ups (bell and Teams) | `backend/app/main.py:1053`, `backend/app/main.py:1056`, `backend/app/main.py:1057`, `backend/app/modules/accounts/services/collections.py:371` |

The details of the collections job are in [receivables-and-collections.md](receivables-and-collections.md), section 5.6. The job wrapper (`instrument_scheduler`) wraps every job so that each run is stored as a run record with start, end, status, row counts and error; ERROR records logged on the job's thread also mark the run failed; on PostgreSQL an advisory lock per job makes a second worker skip a run already in progress (status "skipped"); two failures in a row send a bell "Background job failing" to every active admin; a run missed because of a restart is run once, a minute after start, when its time fell within the last hour and the job has no run record since (`backend/app/core/jobs.py:24`, `backend/app/core/jobs.py:223`, `backend/app/core/jobs.py:242`, `backend/app/core/jobs.py:272`, `backend/app/core/jobs.py:1`, `backend/app/core/jobs.py:3`, `backend/app/core/jobs.py:4`, `backend/app/core/jobs.py:6`, `backend/app/core/jobs.py:7`, `backend/app/core/jobs.py:10`, `backend/app/core/jobs.py:11`, `backend/app/core/jobs.py:166`, `backend/app/core/jobs.py:178`). Re-run from the System Monitor is offered only for jobs listed as idempotent in `JOB_INFO`; neither Finance job is listed, so their label in the monitor is the job id and they cannot be re-run there (`backend/app/core/jobs.py:13`, `backend/app/core/jobs.py:14`, `backend/app/core/jobs.py:26`, `backend/app/core/jobs.py:291`, `backend/app/core/jobs.py:292`). The generated [scheduled jobs](../../03-reference/scheduled-jobs.md) list names all jobs of the system.

## 10. Segregation of duties

The rules are coded, not configurable (project rule: no metadata customization). A rule is violated when one holder has at least one permission of side A and at least one of side B. A "high" risk needs a recorded mitigation reason before the role or user can be assigned; a "medium" risk is a warning. Portal admins are reported separately, not as violations (`backend/app/core/sod_rules.py:3`, `backend/app/core/sod_rules.py:7`, `backend/app/core/sod_rules.py:9`, `backend/app/core/sod_rules.py:10`, `backend/app/core/sod_rules.py:14`, `backend/app/core/sod_rules.py:15`).

| Rule | Title | Risk | Side A | Side B | Source |
|---|---|---|---|---|---|
| SOD-01 | Vendor master edit + vendor payment | high | accounts:vendors:create, accounts:vendors:edit, p2p:vendors:create, p2p:vendors:edit | accounts:payments:create, accounts:payments:approve, accounts:payment_runs:approve | `backend/app/core/sod_rules.py:33`, `backend/app/core/sod_rules.py:35`, `backend/app/core/sod_rules.py:36` |
| SOD-03 | Journal voucher create + approve | high | accounts:journal_vouchers:create | accounts:journal_vouchers:approve | `backend/app/core/sod_rules.py:45`, `backend/app/core/sod_rules.py:47`, `backend/app/core/sod_rules.py:48` |
| SOD-04 | Purchase invoice entry + vendor payment | high | accounts:purchase_invoices:create | accounts:payments:create, accounts:payments:approve, accounts:payment_runs:approve | `backend/app/core/sod_rules.py:51`, `backend/app/core/sod_rules.py:53`, `backend/app/core/sod_rules.py:54` |
| SOD-05 | Role administration + finance posting | high | organization:roles:edit, organization:roles:create | accounts:journal_vouchers:approve, accounts:payments:approve, accounts:payment_runs:approve | `backend/app/core/sod_rules.py:57`, `backend/app/core/sod_rules.py:59`, `backend/app/core/sod_rules.py:60` |
| SOD-07 | Journal voucher create + period close | medium | accounts:journal_vouchers:create | accounts:period_close:edit, accounts:period_close:approve | `backend/app/core/sod_rules.py:69`, `backend/app/core/sod_rules.py:71`, `backend/app/core/sod_rules.py:72` |
| SOD-10 | Sales invoice create + receipt posting | medium | accounts:sales_invoices:create | accounts:payments:approve | `backend/app/core/sod_rules.py:81`, `backend/app/core/sod_rules.py:83`, `backend/app/core/sod_rules.py:84` |

SOD-02 (purchase order create or edit, including the Accounts Upload PO, + goods receipt; its Side A label in the code reads "Create / edit purchase orders (incl. the Accounts Upload PO)"), SOD-06 (requisition create + approve) and SOD-09 (stock adjustment create + approve) belong to Procurement and Store (`backend/app/core/sod_rules.py:39`, `backend/app/core/sod_rules.py:41`, `backend/app/core/sod_rules.py:63`, `backend/app/core/sod_rules.py:75`). The rule number SOD-08 is not used in the set. The code-level maker-checker (section 7.1) works in addition to these rules; it applies to the record, the rules apply to the roles.

## 11. Finance Settings

Finance Settings use the shared settings framework: every module declares its admin-tunable values once, in code, as typed specs; admins change values, never keys or types (`backend/app/core/settings_framework.py:3`, `backend/app/core/settings_framework.py:13`). Only values the Finance code reads are declared (`backend/app/modules/accounts/settings.py:1`, `backend/app/modules/accounts/settings.py:2`).

### 11.1 Access and behaviour

| Rule | Behaviour | Source |
|---|---|---|
| Routes | `GET /accounts/settings`, `PUT /accounts/settings` with `{"values": {key: value}}`, `POST /accounts/settings/reset/{key}` | `backend/app/modules/accounts/routes/settings.py:1`, `backend/app/modules/accounts/routes/settings.py:7`, `backend/app/core/settings_framework.py:570`, `backend/app/main.py:842` |
| Reading | The user must have the Finance app; otherwise 403 "You don't have access to the Finance & Accounting module, so you can't open its settings — ask an admin to give you Finance & Accounting in Users." | `backend/app/core/settings_framework.py:576`, `backend/app/core/settings_framework.py:580`, `backend/app/core/settings_framework.py:583` |
| Editing | Admin, or an explicit `accounts:settings:edit` grant; otherwise 403 "Only admins or users granted Settings → Edit in the Finance & Accounting permission matrix can change these settings — ask an admin." The check runs before the body is read | `backend/app/core/settings_framework.py:530`, `backend/app/core/settings_framework.py:536`, `backend/app/core/settings_framework.py:539`, `backend/app/core/settings_framework.py:590`, `backend/app/core/settings_framework.py:594` |
| Body | A body without `values` gives 422 "Send the changed settings as {"values": {key: value}} — nothing was saved." | `backend/app/core/settings_framework.py:604`, `backend/app/core/settings_framework.py:606` |
| Validation | Each value is coerced and checked; one bad value saves nothing (422 with the message: "<Label> is required — enter a number.", "<Label> must be Yes or No — tick or untick the box.", and the range messages); an unknown key gives "'<key>' is not a Finance & Accounting setting — reload the page and try again." | `backend/app/core/settings_framework.py:226`, `backend/app/core/settings_framework.py:234`, `backend/app/core/settings_framework.py:259`, `backend/app/core/settings_framework.py:462`, `backend/app/core/settings_framework.py:463` |
| Storage | A row exists only while the value differs from the code default; saving the default back deletes the row, so later changes of a default stay live. Resolution: code default (Finance has no per-plant settings) | `backend/app/core/settings_framework.py:14`, `backend/app/core/settings_framework.py:362`, `backend/app/core/settings_framework.py:484`, `backend/app/core/settings_framework.py:487` |
| Audit | Every change and reset writes an audit row: entity type `module_setting`, field name = key, old and new values, summary "<Label>: <old> → <new>" or "<Label> reset to default (<value>)", module `accounts`, sub-tab `settings` | `backend/app/core/settings_framework.py:431`, `backend/app/core/settings_framework.py:433`, `backend/app/core/settings_framework.py:498`, `backend/app/core/settings_framework.py:522` |
| Concurrent save | An integrity conflict gives 409 "Someone else changed this setting at the same moment — nothing was saved; reload the page and save again." | `backend/app/core/settings_framework.py:565`, `backend/app/core/settings_framework.py:612`, `backend/app/core/settings_framework.py:614` |
| Reset | Deletes the stored value, so the code default applies again | `backend/app/core/settings_framework.py:504`, `backend/app/core/settings_framework.py:515` |

### 11.2 Screen

The settings page is titled "Finance settings", is opened by the gear next to the bell and shown to a user who may view the Finance Settings tab. It calls the shared settings page with the Finance load, save and reset calls; its Back link goes to Payments (`frontend/src/app/dashboard/finance/settings/page.tsx:12`, `frontend/src/app/dashboard/finance/settings/page.tsx:13`, `frontend/src/components/finance/FinanceNav.tsx:99`, `frontend/src/lib/financePaymentsApi.ts:78`, `frontend/src/lib/financePaymentsApi.ts:79`, `frontend/src/lib/financePaymentsApi.ts:80`). The page reads `can_edit` and the editors' note from the settings payload (`backend/app/core/settings_framework.py:560`, `backend/app/core/settings_framework.py:561`). A saved page shows "Settings saved." (`frontend/src/components/shared/ModuleSettingsPage.tsx:282`).

### 11.3 Settings

Group labels: "Receipts & payment differences" (`settlement`), "Payment approval" (`approval`), "Credit management" (`credit`), "Collections & dunning" (`dunning`), "Supporting documents" (`proof`), "Invoice match tolerances (3-way match per PO line)" (`invoice_match`) (`backend/app/modules/accounts/settings.py:9`, `backend/app/modules/accounts/settings.py:15`). The defaults below are the defaults in code; the live values are in Open questions.

| Key | Group | Label | Type | Default | Range | Read by | Source |
|---|---|---|---|---|---|---|---|
| `receipt_writeoff_approval_limit` | settlement | Write-off approval limit (₹) | decimal | 1000 | 0 and above | A customer receipt whose deductions (not counting bank charges) add up to more than the limit waits for approval (Finance approver, then a Director); 0 means every receipt with a deduction needs approval | `backend/app/modules/accounts/settings.py:19`, `backend/app/modules/accounts/routes/payments.py:276`, `backend/app/modules/accounts/routes/payments.py:277` |
| `small_difference_tolerance` | settlement | Small-difference tolerance (₹) | decimal | 10 | 0 to 1000 | A standalone write-off up to this amount per bill may be posted by any Finance user with Payments > Edit; above it, Payments > Approve is needed; earlier standalone write-offs on the bill count; also the dispute write-off | `backend/app/modules/accounts/settings.py:23`, `backend/app/modules/accounts/routes/payments.py:227`, `backend/app/modules/accounts/routes/payments.py:234`, `backend/app/modules/accounts/services/disputes.py:170` |
| `expense_payment_approval_limit` | approval | Expense payment approval limit (₹) | decimal | 0 | 0 and above | Expense payment vouchers above the limit wait for approval; 0 means expense payments post at once (vendor payments always need approval) | `backend/app/modules/accounts/settings.py:26`, `backend/app/modules/accounts/routes/payments.py:280`, `backend/app/modules/accounts/services/bank_statements.py:326` |
| `credit_check_at_dispatch` | credit | Credit check at dispatch | yes/no | yes | | Store dispatch | `backend/app/modules/accounts/settings.py:29`, `backend/app/modules/accounts/services/credit.py:245` |
| `credit_overdue_grace_days` | credit | Overdue grace (days) | whole number | 0 | 0 to 365 | Credit block | `backend/app/modules/accounts/settings.py:33`, `backend/app/modules/accounts/services/credit.py:104` |
| `credit_release_validity_days` | credit | Credit release valid for (days) | whole number | 7 | 1 to 90 | Release validity | `backend/app/modules/accounts/settings.py:36`, `backend/app/modules/accounts/services/credit.py:326` |
| `dunning_level1_days` | dunning | Reminder level 1 after (days overdue) | whole number | 7 | 1 to 365 | Dunning thresholds | `backend/app/modules/accounts/settings.py:38`, `backend/app/modules/accounts/services/collections.py:50` |
| `dunning_level2_days` | dunning | Reminder level 2 after (days overdue) | whole number | 30 | 1 to 365 | Dunning thresholds | `backend/app/modules/accounts/settings.py:39`, `backend/app/modules/accounts/services/collections.py:50` |
| `dunning_level3_days` | dunning | Final notice (level 3) after (days overdue) | whole number | 60 | 1 to 730 | Dunning thresholds | `backend/app/modules/accounts/settings.py:40`, `backend/app/modules/accounts/services/collections.py:50` |
| `dunning_min_amount` | dunning | Minimum overdue to remind (₹) | decimal | 1000 | 0 and above | Dunning proposal | `backend/app/modules/accounts/settings.py:43`, `backend/app/modules/accounts/services/collections.py:241` |
| `proof_required_purchase_invoice` | proof | Vendor bill compulsory on purchase invoices | yes/no | yes | | A purchase invoice cannot be submitted or approved until the vendor's bill is attached; opening-balance bills are exempt | `backend/app/modules/accounts/settings.py:45`, `backend/app/modules/accounts/services/proof.py:41` |
| `proof_required_journal` | proof | Working compulsory on manual journals | yes/no | yes | | A manual journal cannot be submitted or approved until its working or approval note is attached | `backend/app/modules/accounts/settings.py:48`, `backend/app/modules/accounts/services/proof.py:53` |
| `proof_required_payment` | proof | Proof compulsory on payments & receipts | yes/no | no | | Vendor payments, customer receipts, expense payments and other receipts above the amount below cannot be saved without a supporting file; contra transfers are exempt | `backend/app/modules/accounts/settings.py:51`, `backend/app/modules/accounts/services/proof.py:16`, `backend/app/modules/accounts/services/proof.py:62` |
| `proof_required_payment_above` | proof | Payment proof needed above (₹) | decimal | 0 | 0 and above | Used only when the switch above is on; 0 means every voucher | `backend/app/modules/accounts/settings.py:54`, `backend/app/modules/accounts/services/proof.py:64`, `backend/app/modules/accounts/services/proof.py:65` |
| `invoice_qty_tolerance_pct` | invoice_match | Quantity tolerance (%) | decimal | 2.0 | 0 to 50 | A bill line may invoice up to this percent more than was received and not yet invoiced on its PO line before it is held as a variance | `backend/app/modules/accounts/settings.py:59`, `backend/app/modules/accounts/services/po_match.py:47` |
| `invoice_price_tolerance_pct` | invoice_match | Price tolerance (%) | decimal | 1.0 | 0 to 50 | A bill line's rate may differ from the PO line's rate by up to this percent either way | `backend/app/modules/accounts/settings.py:62`, `backend/app/modules/accounts/services/po_match.py:48` |
| `invoice_price_tolerance_abs` | invoice_match | Price tolerance cap (₹ per line) | decimal | 500.0 | 0 to 10,000,000 | Even inside the percent tolerance, a line whose price difference times quantity is more than this amount is held; 0 means no cap | `backend/app/modules/accounts/settings.py:64`, `backend/app/modules/accounts/services/po_match.py:49` |

The three invoice-match tolerances moved here from Procurement settings on 2026-11-14, because checking a vendor bill against its PO is a Finance control (`backend/app/modules/accounts/settings.py:56`, `backend/app/modules/accounts/settings.py:57`, `backend/app/modules/accounts/settings.py:58`). The module has no cross-field rule. The coded Director threshold of the credit release (2,500,000) and the fixed lists (document kinds, promise statuses) are not settings.

## 12. Supporting documents

A supporting document (voucher proof) is a file behind a Finance document: the vendor's bill behind a purchase invoice (the basis of the input credit), the working behind a manual journal, the bank advice behind a receipt, the customer PO behind a sales invoice. Files are rows of `accounts_attachments` and the bytes live in SharePoint (`backend/app/modules/accounts/services/proof.py:1`, `backend/app/modules/accounts/models/attachment.py:30`, `backend/app/modules/accounts/models/attachment.py:33`, `backend/app/modules/accounts/models/attachment.py:39`).

### 12.1 Documents that carry proof

| Entity type | Document | Tab that decides access | Open statuses (files may be removed only then) | Number used in the file path | Source |
|---|---|---|---|---|---|
| `vendor_invoice` | Purchase invoice | purchase_invoices | `pending` | invoice number | `backend/app/modules/accounts/routes/attachments.py:49`, `backend/app/modules/accounts/models/attachment.py:11` |
| `party_note` | Debit or credit note | debit_notes or credit_notes by note type | `pending` | note number | `backend/app/modules/accounts/routes/attachments.py:50`, `backend/app/modules/accounts/routes/attachments.py:63`, `backend/app/modules/accounts/routes/attachments.py:65` |
| `ar_transaction` | Sales invoice | sales_invoices | `pending` | invoice number | `backend/app/modules/accounts/routes/attachments.py:51`, `backend/app/modules/accounts/models/attachment.py:13` |
| `journal` | Manual journal | journal_vouchers | `draft` | entry number | `backend/app/modules/accounts/routes/attachments.py:52`, `backend/app/modules/accounts/models/attachment.py:14` |
| `payment` | Payment voucher | payments | `pending_approval` | payment number | `backend/app/modules/accounts/routes/attachments.py:53`, `backend/app/modules/accounts/models/attachment.py:15` |

Document kinds (fixed in code, no admin customisation): `bill` "Bill / tax invoice", `bank_proof` "Bank advice / UTR proof", `working` "Working / calculation", `approval` "Approval mail / note", `customer_po` "Customer PO", `delivery_proof` "Signed delivery / LR copy", `other` "Other" (`backend/app/modules/accounts/models/attachment.py:18`, `backend/app/modules/accounts/models/attachment.py:19`, `backend/app/modules/accounts/models/attachment.py:20`, `backend/app/modules/accounts/models/attachment.py:26`). The screen offers only a subset per document: vendor invoice bill, approval, other; note bill, working, approval, other; sales invoice customer_po, delivery_proof, approval, other; journal working, approval, bill, other; payment bill, bank_proof, approval, other (`frontend/src/components/finance/FinanceAttachments.tsx:39`, `frontend/src/components/finance/FinanceAttachments.tsx:40`, `frontend/src/components/finance/FinanceAttachments.tsx:41`, `frontend/src/components/finance/FinanceAttachments.tsx:42`, `frontend/src/components/finance/FinanceAttachments.tsx:43`). The file picker accepts images, .pdf, .doc, .docx, .xls, .xlsx, .csv, .eml and .msg (`frontend/src/components/finance/FinanceAttachments.tsx:46`).

### 12.2 Routes

The router needs the user to view at least one of the six document tabs (purchase_invoices, debit_notes, sales_invoices, credit_notes, journal_vouchers, payments); the 403 names the first tab. Each call then checks the document's own tab and feature (`backend/app/modules/accounts/routes/attachments.py:36`, `backend/app/modules/accounts/routes/attachments.py:38`, `backend/app/modules/accounts/routes/attachments.py:39`, `backend/app/modules/accounts/routes/_common.py:71`).

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /accounts/attachments?entity_type=&entity_id=` | The tab's Supporting documents (view) and the document in the data scope | The live files of the document, newest first | `backend/app/modules/accounts/routes/attachments.py:128`, `backend/app/modules/accounts/routes/attachments.py:132`, `backend/app/modules/accounts/routes/attachments.py:136` |
| `GET /accounts/attachments/counts?entity_type=&ids=` | Supporting documents (view); for a note, view on either note tab | `{document id: number of files}` for up to 500 comma-separated ids, for the paper-clip marker on a list; a bad id list gives 400 "ids must be a comma-separated list of numbers." | `backend/app/modules/accounts/routes/attachments.py:139`, `backend/app/modules/accounts/routes/attachments.py:145`, `backend/app/modules/accounts/routes/attachments.py:147`, `backend/app/modules/accounts/routes/attachments.py:151` |
| `POST /accounts/attachments` (form: `entity_type`, `entity_id`, `doc_type`, `files`) | Supporting documents (create) and scope | Uploads one or more files | `backend/app/modules/accounts/routes/attachments.py:158`, `backend/app/modules/accounts/routes/attachments.py:168` |
| `POST /accounts/attachments/staged` | Payments > Supporting documents (create) | Uploads proof for a payment voucher before it is saved, because a voucher posts the moment it is saved; the returned ids are passed as `attachment_ids` when creating the voucher | `backend/app/modules/accounts/routes/attachments.py:181`, `backend/app/modules/accounts/routes/attachments.py:188`, `backend/app/modules/accounts/routes/attachments.py:191` |
| `GET /accounts/attachments/{id}/content` | Supporting documents (view) and scope | Streams the file inline; the media type comes from the file extension and the file name is cleaned for the header | `backend/app/modules/accounts/routes/attachments.py:199`, `backend/app/modules/accounts/routes/attachments.py:203`, `backend/app/modules/accounts/routes/attachments.py:207`, `backend/app/modules/accounts/routes/attachments.py:208` |
| `DELETE /accounts/attachments/{id}` | Supporting documents (delete), uploader or admin, document still open | Soft-deletes the file | `backend/app/modules/accounts/routes/attachments.py:211`, `backend/app/modules/accounts/routes/attachments.py:215`, `backend/app/modules/accounts/routes/attachments.py:216` |

### 12.3 Rules and messages

| Rule | Message or behaviour | Source |
|---|---|---|
| Unknown document type | 400 "Invalid document type '<type>'. Valid: vendor_invoice, party_note, ar_transaction, journal, payment." | `backend/app/modules/accounts/routes/attachments.py:58`, `backend/app/modules/accounts/routes/attachments.py:60` |
| Document not found | 404 "<Label> #<id> doesn't exist — it may have been removed. Refresh the list." | `backend/app/modules/accounts/routes/attachments.py:74` |
| File not found | 404 "Supporting document #<id> not found (it may have been deleted). Refresh the page." | `backend/app/modules/accounts/routes/attachments.py:87` |
| Unknown file kind | 400 "Invalid document kind '<kind>'. Valid: ..." | `backend/app/modules/accounts/routes/attachments.py:106`, `backend/app/modules/accounts/routes/attachments.py:107` |
| No file chosen | 400 "Choose at least one file to upload." | `backend/app/modules/accounts/routes/attachments.py:108`, `backend/app/modules/accounts/routes/attachments.py:110` |
| Storage not configured | 503 "File storage isn't configured on this server (SHAREPOINT_SITE_ID is empty), so supporting documents can't be uploaded or opened. Ask the portal administrator to set the SharePoint site in the backend environment." | `backend/app/modules/accounts/routes/attachments.py:41`, `backend/app/modules/accounts/routes/attachments.py:111`, `backend/app/modules/accounts/routes/attachments.py:112` |
| Closed document | 400 "<Label> <number> is <status>, so no more files can be added to it." for a document that is `cancelled`, `rejected` or `reversed` | `backend/app/modules/accounts/routes/attachments.py:55`, `backend/app/modules/accounts/routes/attachments.py:169`, `backend/app/modules/accounts/routes/attachments.py:171` |
| Staged file of another user | 403 "This file is waiting to be attached to someone else's unsaved voucher." | `backend/app/modules/accounts/routes/attachments.py:93`, `backend/app/modules/accounts/routes/attachments.py:96` |
| Delete by someone else | 403 "Only the uploader (<name or 'unknown'>) or an admin can delete this file." | `backend/app/modules/accounts/routes/attachments.py:216`, `backend/app/modules/accounts/routes/attachments.py:217` |
| Delete on a posted document | 400 "<Label> <number> is <status> — its supporting documents are part of the audit trail and can't be removed. Upload the corrected file as well, with a note in its name." | `backend/app/modules/accounts/routes/attachments.py:219`, `backend/app/modules/accounts/routes/attachments.py:220`, `backend/app/modules/accounts/routes/attachments.py:221`, `backend/app/modules/accounts/routes/attachments.py:223` |
| Audit | "<user> attached <files> (<kind label>)." and "<user> removed supporting document <name>." on the document | `backend/app/modules/accounts/routes/attachments.py:173`, `backend/app/modules/accounts/routes/attachments.py:174`, `backend/app/modules/accounts/routes/attachments.py:232` |
| Removal | The file is deleted from SharePoint (an error there is ignored) and flagged deleted with a time; the row stays | `backend/app/modules/accounts/routes/attachments.py:224`, `backend/app/modules/accounts/routes/attachments.py:228`, `backend/app/modules/accounts/routes/attachments.py:229`, `backend/app/modules/accounts/routes/attachments.py:230` |
| Folder | `build_sharepoint_folder_path(<user name or email>, "Finance", "<entity type>/<reference>", root_folder="Finance-media")`; each uploaded file keeps its name, type, size, path, URL, uploader id and uploader name | `backend/app/modules/accounts/routes/attachments.py:113`, `backend/app/modules/accounts/routes/attachments.py:117`, `backend/app/modules/accounts/routes/attachments.py:118`, `backend/app/modules/accounts/routes/attachments.py:119`, `backend/app/modules/accounts/routes/attachments.py:120` |

A staged file (no document yet) has no `entity_id`; creating the voucher links it. Opening or deleting a staged file needs Payments > Supporting documents and the uploader (or an admin) (`backend/app/modules/accounts/models/attachment.py:35`, `backend/app/modules/accounts/models/attachment.py:36`, `backend/app/modules/accounts/models/attachment.py:37`, `backend/app/modules/accounts/routes/attachments.py:91`, `backend/app/modules/accounts/routes/attachments.py:97`). The staged files of a user are checked when the voucher is saved: "One of the files attached to this voucher is no longer waiting to be saved (removed, or already used on another voucher). Remove it from the Supporting documents list, upload it again and save." (`backend/app/modules/accounts/services/proof.py:68`, `backend/app/modules/accounts/services/proof.py:79`, `backend/app/modules/accounts/services/proof.py:80`, `backend/app/modules/accounts/services/proof.py:81`, `backend/app/modules/accounts/services/proof.py:82`).

### 12.4 When proof is compulsory

| Document | Rule | Source |
|---|---|---|
| Purchase invoice | Compulsory while `proof_required_purchase_invoice` is on, except opening-balance bills. 400 "Attach the vendor's bill to purchase invoice '<number>' first — open it in Finance › Purchase, Supporting documents › Upload. Without the bill copy the GST input credit can't be defended. (Finance › Settings › Supporting documents makes this compulsory.)" The check runs at approval and at submit | `backend/app/modules/accounts/services/proof.py:38`, `backend/app/modules/accounts/services/proof.py:41`, `backend/app/modules/accounts/services/proof.py:44`, `backend/app/modules/accounts/access.py:377`, `backend/app/modules/accounts/access.py:379` |
| Manual journal | Compulsory while `proof_required_journal` is on. 400 "Attach the working or approval behind this journal first — open the draft in Finance › Journals, Supporting documents › Upload. (Finance › Settings › Supporting documents makes this compulsory.)" | `backend/app/modules/accounts/services/proof.py:50`, `backend/app/modules/accounts/services/proof.py:53`, `backend/app/modules/accounts/services/proof.py:56`, `backend/app/modules/accounts/access.py:353`, `backend/app/modules/accounts/access.py:354` |
| Payment voucher | Compulsory above the amount when `proof_required_payment` is on, for vendor, customer, expense and other-receipt vouchers | `backend/app/modules/accounts/services/proof.py:16`, `backend/app/modules/accounts/services/proof.py:18`, `backend/app/modules/accounts/services/proof.py:61` |
| Sales invoice, debit note, credit note | No rule: no setting and no check makes a file compulsory | `backend/app/modules/accounts/settings.py:45`, `backend/app/modules/accounts/settings.py:51` |

## 13. Data migrations of the permission model

`backend/app/modules/accounts/migrations.py` holds two data migrations for the move of Finance onto the central authorization framework. The module does not create revisions itself; an Alembic revision calls them (`backend/app/modules/accounts/migrations.py:1`, `backend/app/modules/accounts/migrations.py:3`).

| Function | What it does | Source |
|---|---|---|
| `migrate_accounts_submit_cancel_grants` | For every role (`roles.permissions`) and every user's extra grants (`users.granular_permissions`) that holds `accounts:<tab>:create` on an engine-backed tab (journal_vouchers, purchase_invoices, debit_notes, sales_invoices, credit_notes), adds `submit` and `cancel` on the same tab, so whoever could record the document can still send it for approval and withdraw it. Idempotent; returns the number of rows changed | `backend/app/modules/accounts/migrations.py:15`, `backend/app/modules/accounts/migrations.py:16`, `backend/app/modules/accounts/migrations.py:19`, `backend/app/modules/accounts/migrations.py:42`, `backend/app/modules/accounts/migrations.py:47`, `backend/app/modules/accounts/migrations.py:56` |
| `migrate_finance_flag_stages` | Moves the untouched default stages that named the "Finance Manager" flag onto the matching Approve grant: period close ("Finance Manager" to "Period close approver", `accounts:period_close:approve`), depreciation ("Depreciation approver", `accounts:depreciation:approve`), year-end close ("Year-end close approver", `accounts:year_end_close:approve`), purchase invoice ("3-way-match variance (Finance Manager)" to "3-way-match variance", `accounts:purchase_invoices.variance_approval:approve`). A stage an admin renamed or re-pointed is left alone. Idempotent | `backend/app/modules/accounts/migrations.py:59`, `backend/app/modules/accounts/migrations.py:64`, `backend/app/modules/accounts/migrations.py:74`, `backend/app/modules/accounts/migrations.py:77`, `backend/app/modules/accounts/migrations.py:95`, `backend/app/modules/accounts/migrations.py:91` |

Only `migrate_finance_flag_stages` is called from an Alembic revision found in the code (`backend/alembic/versions/c5a8e2f4b6d9_finance_stages_to_grants.py:27`, `backend/alembic/versions/c5a8e2f4b6d9_finance_stages_to_grants.py:29`).

## 14. Ledger roles

The Ledger Settings tab (View, Edit) repoints the ledger a system posting uses. Every ledger the system posts to on its own has a role with a seeded default code; the posting code asks for a role, never for an account code (`backend/app/modules/accounts/models/settings.py:8`, `backend/app/modules/accounts/models/settings.py:12`, `backend/app/modules/accounts/models/settings.py:69`, `backend/app/modules/accounts/models/settings.py:70`, `backend/app/modules/accounts/models/settings.py:71`, `backend/app/modules/accounts/models/settings.py:72`). The role list (`LEDGER_ROLES`) and the rule that resolves a role (`ledger_for`) are described in [general-ledger-and-accounts.md](general-ledger-and-accounts.md); the roles used by the receivables and tax documents are named in [gst-and-tax.md](gst-and-tax.md) and [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md). The number series table keeps the last number per series key such as `JV/2026-27` or `SI/2026-27`, read under a row lock and incremented, "never MAX(number)+1" (`backend/app/modules/accounts/models/settings.py:81`, `backend/app/modules/accounts/models/settings.py:82`, `backend/app/modules/accounts/models/settings.py:83`, `backend/app/modules/accounts/models/settings.py:84`, `backend/app/modules/accounts/models/settings.py:86`).

## 15. Links to other modules

| Reads from / writes to | What | Source |
|---|---|---|
| Organization | Roles, role permissions, role data scopes, role notification subscriptions, approval workflows, financial years and company GST data, SoD rules | `backend/app/core/permission_registry.py:62`, `backend/app/core/sod_rules.py:59`, `backend/app/modules/accounts/migrations.py:47` |
| Approval engine (Organization) | All approval types of section 7 | `backend/app/modules/accounts/access.py:50`, `backend/app/modules/accounts/access.py:52` |
| Procurement | SOD-01 includes Procurement vendor grants; invoice match tolerances moved from Procurement settings | `backend/app/core/sod_rules.py:35`, `backend/app/modules/accounts/settings.py:56` |
| Procurement hand-off (Sent to Accounts) | Accounts' work on the vendors a purchaser sends from an RFQ (papers check, Upload PO, Move to GRN, Close PO) is decided by Procurement grants, not by the Finance matrix: the ticks on Procurement > Purchase Orders, plus the feature "Vendor papers sent to Accounts" and the feature "Accounts: make the PO", which a role gets only by ticking it (an admin is not an Accounts user by being admin). Finance holds none of these grants. The seeded Procurement role "Accounts - Purchase Orders" (first seeded as "PO Desk (Accounts)") carries the "Accounts: make the PO" tick (view and edit) and Procurement data scope "organization", so Accounts see all purchase orders; without the tick, Send to Accounts had nobody to go to. Migration `d7a3e5b9c1f4` adds the tick and widens the scope on an existing role of either name (never removing a tick or narrowing a wider scope); a fresh install gets the same from the role seed. See [../p2p/purchase-orders.md](../p2p/purchase-orders.md) | `backend/app/modules/p2p/routes/po_desk.py:47`, `backend/app/modules/p2p/routes/po_desk.py:133`, `backend/app/core/features/p2p.py:100`, `backend/app/core/features/p2p.py:107`, `backend/app/modules/p2p/default_access.py:248`, `backend/app/modules/p2p/default_access.py:252`, `backend/app/modules/p2p/default_access.py:262`, `backend/app/modules/p2p/default_access.py:280`, `backend/alembic/versions/d7a3e5b9c1f4_accounts_role_accounts_desk_tick.py:28`, `backend/alembic/versions/d7a3e5b9c1f4_accounts_role_accounts_desk_tick.py:36` |
| Store | The dispatch credit check; SOD rules for store | `backend/app/modules/accounts/settings.py:29`, `backend/app/core/sod_rules.py:75` |
| SharePoint | Supporting documents and the managed Word documents | `backend/app/modules/accounts/routes/attachments.py:32` |
| System monitor | Job runs and the failure notice | `backend/app/core/jobs.py:166` |

### 7.2 Engine behaviour that reaches Finance approvals

Two engine behaviours apply to every Finance type of section 7 without any Finance code: an open stage follows the current approver setup (holders of the permission, flags, heads, managers, active users) and a stage an admin reassigned by hand stays pinned (`backend/app/modules/organization/services/approval_engine.py:1214`, `backend/app/modules/organization/services/approval_engine.py:1221`, `backend/app/modules/organization/services/approval_engine.py:1229`, `backend/app/modules/organization/services/approval_engine.py:1403`); and a document returned for changes tells its requester, with the approver's comment, to open it, change it and submit it again, and may come back to the returning approver only (`backend/app/modules/organization/services/approval_engine.py:803`, `backend/app/modules/organization/services/approval_engine.py:896`). The Finance types declare no return reasons, so the Return dialog asks for a comment only (`backend/app/modules/organization/services/approval_engine.py:1038`). When no active person holds a stage, the engine keeps the step and tells the admins to use Reassign approver (`backend/app/modules/organization/services/approval_engine.py:1279`, `backend/app/modules/organization/services/approval_engine.py:1285`).

## 16. Rules and limits

- Approve and reject are never implied by the admin role (section 2).
- A person cannot approve, post or pay their own document, in the engine and in the service layer (section 7.1).
- Closing a month or a year and running depreciation are approvals; the approver holds the tab's Approve (section 7).
- A supporting file cannot be removed from a document that left its open status (section 12.3).
- Finance Settings values are validated as a whole: one invalid value saves nothing (section 11.1).
- A feature of Finance follows its tab until a role is customised for that tab (section 2.1).

## 17. Not built or switched off

- Role-wise visibility settings exist only for the Vendor form and list and the Payments voucher form and list (section 5.1). No other Finance screen has them.
- No per-plant Finance settings: none of the specs is marked per-plant (`backend/app/modules/accounts/settings.py:18`).
- No cross-field validation among Finance settings: the three dunning day counts are corrected at read time to be increasing, not at save time (`backend/app/modules/accounts/services/collections.py:52`, `backend/app/modules/accounts/services/collections.py:53`).
- No notification for the GST set-off, the period lock reopening, collections of sales invoices or sales invoice approvals decisions other than through the approval engine's own notices (`backend/app/core/events/accounts.py:15`).
- No export or print route behind the tab actions Export and Print of several tabs; this document did not audit every tab (see the tab documents).

### Code observations

1. The Finance jobs are not in `JOB_INFO`, so the System Monitor shows their ids, cannot re-run them and records no idempotency flag; the other reminder jobs are listed (`backend/app/core/jobs.py:26`, `backend/app/core/jobs.py:37`, `backend/app/core/jobs.py:44`).
2. `migrate_accounts_submit_cancel_grants` is called only from tests in the code; no Alembic revision calls it, so whether it has run in production depends on a revision not found here (`backend/app/modules/accounts/migrations.py:42`, `backend/app/tests/test_accounts_central_approvals.py:174`).
3. The module docstring of `access.py` lists the document and period-end types but not the later-registered payment voucher and payment run, which the file also registers; further types (guarantee, internal order reopen) are registered in other files (`backend/app/modules/accounts/access.py:17`, `backend/app/modules/accounts/access.py:564`, `backend/app/modules/accounts/services/guarantees.py:231`, `backend/app/modules/accounts/routes/internal_orders.py:166`).
4. The role event helper `access.role_event` applies a record test only for journal, vendor invoice, sales invoice and payment, so an event about a note or a reconciliation reaches every subscribed holder of the permission whatever their data scope (`backend/app/modules/accounts/access.py:125`, `backend/app/modules/accounts/access.py:126`, `backend/app/modules/accounts/access.py:144`). `role_events_b.fire` applies the test only when the caller passes a record (`backend/app/modules/accounts/role_events_b.py:21`).
5. SOD-10 flags only Payments & Receipts > Approve with Sales Invoices > Create. A holder of Payments > Create and Sales Invoices > Create is not flagged. The code-level maker-checker is on the invoice, not on the receipt (`backend/app/core/sod_rules.py:83`, `backend/app/core/sod_rules.py:84`).
6. The settings framework docstring says editing needs an explicit grant; `can_edit_settings` uses `has_grant`, which lets an admin edit without the grant (admins hold every grant except approve and reject) (`backend/app/core/settings_framework.py:22`, `backend/app/core/settings_framework.py:536`, `backend/app/core/permission_registry.py:759`).
7. The Finance Settings screen's Back link goes to Payments, not to the previous page (`frontend/src/app/dashboard/finance/settings/page.tsx:12`).
8. A payment voucher's proof can be removed only while the voucher is `pending_approval`; a voucher that posts at once is never in that status, so its proof is permanent as soon as it is saved (`backend/app/modules/accounts/routes/attachments.py:53`, `backend/app/modules/accounts/routes/attachments.py:219`, `backend/app/modules/accounts/routes/attachments.py:220`).
9. The attachment list and count routes use the document's data scope; the staged-file route does not need a document (`backend/app/modules/accounts/routes/attachments.py:75`, `backend/app/modules/accounts/routes/attachments.py:76`, `backend/app/modules/accounts/routes/attachments.py:181`).
10. The tab Finance Settings (`settings`, View and Edit) is separate from the tab Ledger Settings (`ledger_settings`, View and Edit). The first holds the values of section 11; the second holds the ledger roles (`backend/app/core/permission_registry.py:253`, `backend/app/core/permission_registry.py:259`).
11. The maker-checker rule of the services says it applies to admins too, and the engine's four-eyes check has no admin exception; the owner decision of 2026-12-05 that an admin may do everything is applied in the HR code read (an admin edits their own HR record) but not in Finance (`backend/app/modules/accounts/service.py:433`, `backend/app/modules/organization/services/approval_engine.py:1015`, `backend/app/modules/hr/routes/employees.py:737`). The delete rule already lets an admin delete a record created by someone else (`backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:148`).

## Open questions

- What are the live values of the Finance Settings of section 11, and which of them differ from the code defaults? Only the code defaults were read; the settings table and its audit rows are live data.
- Which roles hold which Finance grants and which data scope each role has? The role data was not read; the code gives only the matrix and the default scope (own plus assigned).
- Has `migrate_accounts_submit_cancel_grants` been applied in production? No revision in the repository calls it.
- Which Finance role events are subscribed by which roles, and on which channels? The subscriptions are stored on the roles and were not read.
- Should the maker-checker rule and the engine's four-eyes check be waived for a portal admin, as the owner decision of 2026-12-05 (an admin may do everything; still not an approver by being admin) suggests? Today neither is waived in the Finance code, and an admin never decides an approval by being admin (`backend/app/modules/organization/services/approval_engine.py:1004`).
- Is the 2,500,000 Director threshold of the credit release meant to be a setting? It is a constant in code.
