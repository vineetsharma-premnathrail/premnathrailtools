---
doc_id: ERP-MOD-FIN-016
title: Finance - Financial statements and management reports
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, controllers, auditors, management, developers, administrators
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/reports.py, backend/app/modules/accounts/reports.py, backend/app/modules/accounts/services/balances.py, backend/app/modules/accounts/services/closing.py, backend/app/modules/accounts/services/outstanding.py, backend/app/modules/accounts/services/key_date.py, backend/app/modules/accounts/models/account_group.py, backend/app/modules/accounts/access.py, backend/app/core/permission_registry.py, backend/app/core/events/accounts.py, frontend/src/app/dashboard/finance/reports/page.tsx, frontend/src/app/dashboard/finance/page.tsx, frontend/src/components/finance/FinanceNav.tsx, frontend/src/components/finance/ControllingReports.tsx, frontend/src/components/finance/financeUi.tsx, frontend/src/lib/tabAccess.ts
---

# Finance - Financial statements and management reports

This document covers the Finance Reports screen and its routes: the trial balance, the ledger statement, the day book, the statement of profit and loss, the balance sheet, the cash flow statement, receivables and payables ageing, budget variance, the monthly pack, and the year-end close. It also covers the Finance landing page. The Cost Centres and Internal Orders tabs of the Reports screen are fed by controlling routes that are described in [controlling-and-cost-centers.md](controlling-and-cost-centers.md). The ledger master is in [general-ledger-and-accounts.md](general-ledger-and-accounts.md), vouchers in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), period locks in [period-close-and-fiscal.md](period-close-and-fiscal.md), open bills and statements in [receivables-and-collections.md](receivables-and-collections.md), bank books in [banking-and-reconciliation.md](banking-and-reconciliation.md), and GST registers and returns in [gst-and-tax.md](gst-and-tax.md). The closing-stock entry that the statements show is in [costing-and-inventory-accounting.md](costing-and-inventory-accounting.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

This is the closing end of the Finance step: every other module's postings end up in the books, and these reports read them. The module docstring states the rule: the reports are read-only, every figure is summed straight from posted journal lines for the exact dates asked, never from the monthly balance cache, and rolled up through the ledger's account group to its Schedule III head (Companies Act 2013, Division I) (`backend/app/modules/accounts/reports.py:1`). The balances service says the same: a cache bug cannot misstate a balance sheet because reports never read it (`backend/app/modules/accounts/services/balances.py:3`).

## 2. What exists and what does not

### 2.1 Statements and reports that exist

| Report | Route | Screen | Filters | Source |
|---|---|---|---|---|
| Trial balance | `GET /accounts/reports/trial-balance` | Reports › Trial Balance | From, To, or one month (`period`) | `backend/app/modules/accounts/routes/reports.py:17`, `backend/app/modules/accounts/reports.py:85` |
| Ledger statement | `GET /accounts/reports/gl-ledger` | Drawer opened from a trial balance row; also used on Journals and Bank & Cash | Ledger (required), From, To | `backend/app/modules/accounts/routes/reports.py:26`, `frontend/src/app/dashboard/finance/reports/page.tsx:233` |
| Day book | `GET /accounts/reports/day-book` | Journals (not on the Reports screen) | From, To, voucher type | `backend/app/modules/accounts/routes/reports.py:37` |
| Statement of profit and loss | `GET /accounts/reports/profit-and-loss` | Reports › Profit & Loss | From, To, or one month | `backend/app/modules/accounts/routes/reports.py:46` |
| Balance sheet | `GET /accounts/reports/balance-sheet` | Reports › Balance Sheet | "As at" date, or one month (its last day) | `backend/app/modules/accounts/routes/reports.py:55` |
| Cash flow statement (indirect method) | `GET /accounts/reports/cash-flow` | Reports › Cash Flow | From, To | `backend/app/modules/accounts/routes/reports.py:64` |
| Payables ageing | `GET /accounts/reports/ap-aging` | Reports › Aging › Payables (AP) | Key date `as_of` (the screen does not send it) | `backend/app/modules/accounts/routes/reports.py:73` |
| Receivables ageing | `GET /accounts/reports/ar-aging` | Reports › Aging › Receivables (AR) | Key date `as_of` (the screen does not send it) | `backend/app/modules/accounts/routes/reports.py:80` |
| Budget variance | `GET /accounts/reports/variance-analysis` | Reports › Budget Variance | From, To | `backend/app/modules/accounts/routes/reports.py:87` |
| Monthly pack | `GET /accounts/reports/monthly-pack` | Reports › Monthly Pack | Month | `backend/app/modules/accounts/routes/reports.py:96` |
| Year-end close | `GET /accounts/reports/year-end`, `POST /accounts/reports/year-end/close`, `POST /accounts/reports/year-end/reopen` | Reports › Year-end Close | Financial year | `backend/app/modules/accounts/routes/reports.py:105`, `backend/app/modules/accounts/routes/reports.py:115`, `backend/app/modules/accounts/routes/reports.py:136` |
| Cost centre actuals and line items, internal orders overview and report | `GET /accounts/reports/cost-center-actuals`, `cost-center-line-items`, `internal-orders`, `internal-orders/{id}` | Reports › Cost Centres, Reports › Internal Orders | Dates, cost centre, order | `backend/app/modules/accounts/routes/controlling.py:17`, `frontend/src/app/dashboard/finance/reports/page.tsx:777` |
| Profit centre profit and loss; profitability | `GET /accounts/profit-centers/report/pl`, `GET /accounts/reports/profitability` | Costing & Profitability (not the Reports screen) | See the controlling document | `backend/app/modules/accounts/routes/profit_centers.py:217`, `backend/app/modules/accounts/routes/profitability.py:19` |

### 2.2 What is not built

Only what the code shows is absent.

- No Excel, CSV or PDF export of any statement. No export route exists in `routes/reports.py` or `reports.py`; the Reports screen offers only Print, which calls the browser's print function (`backend/app/modules/accounts/routes/reports.py:1`, `frontend/src/app/dashboard/finance/reports/page.tsx:735`). The permission registry gives Financial Reports an Export action, but nothing in these routes checks it (`backend/app/core/permission_registry.py:33`, `backend/app/core/permission_registry.py:284`).
- No comparative columns (previous period or previous year) on the profit and loss, the balance sheet or the cash flow: each takes one date range (`backend/app/modules/accounts/reports.py:186`, `backend/app/modules/accounts/reports.py:228`, `backend/app/modules/accounts/reports.py:267`).
- No notes to the accounts and no ratio analysis: the statements stop at Schedule III heads with their ledgers (`backend/app/modules/accounts/reports.py:172`).
- No scheduled or e-mailed report: no scheduled job for reports appears in the files read; the generated list is the [scheduled jobs reference](../../03-reference/scheduled-jobs.md).
- No charts or key figures on the Finance landing page (section 5).
- No ageing screen filter for a past date, although the routes accept one (section 8).
- No separate screen for the day book or the ledger statement on the Reports screen; they are on Journals and Bank & Cash (see the documents linked above).
- GST registers, returns, cash position and liquidity, bank books, MSME dues and collections are other screens, not part of the Reports screen.

## 3. Screens and tabs

The Reports page is `/dashboard/finance/reports`, title "Financial Reports", subtitle "Trial Balance, Schedule III statements, cash flow, aging, budgets and the year-end close — computed live from posted vouchers." (`frontend/src/app/dashboard/finance/reports/page.tsx:732`, `frontend/src/app/dashboard/finance/reports/page.tsx:734`). The navigation shows the Reports tab when the user may view `financial_reports` or `year_end_close` (`frontend/src/components/finance/FinanceNav.tsx:28`).

| Tab | Permission tab shown on | Date bar | What it shows | Source |
|---|---|---|---|---|
| Trial Balance | `financial_reports` | From and To | Ledgers grouped by primary group, with opening, movement and closing columns | `frontend/src/app/dashboard/finance/reports/page.tsx:295` |
| Profit & Loss | `financial_reports` | From and To | Four cards and the Schedule III statement | `frontend/src/app/dashboard/finance/reports/page.tsx:353` |
| Balance Sheet | `financial_reports` | "As at" only | Equity and Liabilities, Assets | `frontend/src/app/dashboard/finance/reports/page.tsx:391` |
| Cash Flow | `financial_reports` | From and To | Operating, investing and financing activities | `frontend/src/app/dashboard/finance/reports/page.tsx:443` |
| Aging | `financial_reports` | none | Receivables or payables, party-wise and bill-wise | `frontend/src/app/dashboard/finance/reports/page.tsx:480` |
| Budget Variance | `financial_reports` | From and To | Cost centres and internal orders against budget | `frontend/src/app/dashboard/finance/reports/page.tsx:566` |
| Cost Centres | `financial_reports` | From and To | Controlling report | `frontend/src/app/dashboard/finance/reports/page.tsx:777` |
| Internal Orders | `financial_reports` | "To" only | Controlling report | `frontend/src/app/dashboard/finance/reports/page.tsx:778` |
| Monthly Pack | `financial_reports` | A month picker | Summary cards | `frontend/src/app/dashboard/finance/reports/page.tsx:607` |
| Year-end Close | `year_end_close` | none (financial year picker) | Preview, close, reopen, approval panel | `frontend/src/app/dashboard/finance/reports/page.tsx:675` |

Tabs map to permission tabs in `TAB_KEYS`; a tab the user may not view is hidden (`frontend/src/app/dashboard/finance/reports/page.tsx:36`, `frontend/src/app/dashboard/finance/reports/page.tsx:39`, `frontend/src/app/dashboard/finance/reports/page.tsx:151`). The date bar shows for Trial Balance, Profit & Loss, Balance Sheet, Cash Flow, Budget Variance, Cost Centres and Internal Orders. Balance Sheet and Internal Orders hide the From date. The text under the bar reads "A balance sheet is a position on one date — only the "to" date applies." and "Internal orders are shown life to date — only the "to" date applies." (`frontend/src/app/dashboard/finance/reports/page.tsx:43`, `frontend/src/app/dashboard/finance/reports/page.tsx:45`, `frontend/src/app/dashboard/finance/reports/page.tsx:763`, `frontend/src/app/dashboard/finance/reports/page.tsx:764`).

Date defaults and quick ranges: From defaults to 1 April of the Indian financial year that contains today, To to today. The quick buttons are This month, Last month, This FY and Last FY. Last FY is 1 April of the previous year to 31 March (`frontend/src/app/dashboard/finance/reports/page.tsx:154`, `frontend/src/app/dashboard/finance/reports/page.tsx:63`, `frontend/src/app/dashboard/finance/reports/page.tsx:752`, `frontend/src/components/finance/financeUi.tsx:55`). These are fixed in the browser; the server defaults use the configured financial years (section 4).

The Print button shows when the user holds the Print action on the tab behind the current sub-tab. The tab content hides the filter bar when printing (`frontend/src/app/dashboard/finance/reports/page.tsx:735`, `frontend/src/app/dashboard/finance/reports/page.tsx:731`). The Year-end Close tab's permission tab has no Print action (`backend/app/core/permission_registry.py:285`).

## 4. Common rules of all statements

| Rule | Detail | Source |
|---|---|---|
| Source of figures | Sums of posted or reversed journal lines (`JE_LEDGER_STATUSES`) through `account_totals`, filtered by posting date and optionally excluding posting types | `backend/app/modules/accounts/services/balances.py:79`, `backend/app/modules/accounts/models/journal_entry.py:12` |
| Excluded movement | The year-end transfer (`year_end`) is left out of the profit and loss, the cash flow and the cost-object reports, so a closed year's P&L stays readable. The opening voucher (`opening`) is also left out of the cash flow | `backend/app/modules/accounts/reports.py:24`, `backend/app/modules/accounts/reports.py:26`, `backend/app/modules/accounts/reports.py:272` |
| Sign | Balances are stored as debit minus credit. Assets and expenses show as they are. Liability, equity and income figures are flipped so the normal balance reads positive | `backend/app/modules/accounts/reports.py:7`, `backend/app/modules/accounts/reports.py:23`, `backend/app/modules/accounts/reports.py:48` |
| Roll-up | A ledger belongs to an account group; the group's Schedule III head places it. A ledger without a group falls back to a head by its type: asset to other current assets, liability to other current liabilities, equity to reserves and surplus, revenue to other income, expense to other expenses | `backend/app/modules/accounts/reports.py:58`, `backend/app/modules/accounts/reports.py:62` |
| Rounding | 2 decimals | `backend/app/modules/accounts/reports.py:44` |
| Default dates | From defaults to the start of the financial year of the "to" date; To defaults to today. A From after To answers 400 "The 'from' date is after the 'to' date." | `backend/app/modules/accounts/reports.py:72`, `backend/app/modules/accounts/reports.py:77` |
| One month | `period` (`YYYY-MM`) replaces the dates by the month's bounds. A wrong text answers "'{period}' is not a valid period — use YYYY-MM, e.g. 2026-10." | `backend/app/modules/accounts/reports.py:86`, `backend/app/modules/accounts/services/fiscal.py:85` |
| Error mapping | The trial balance, profit and loss, balance sheet, cash flow, variance, monthly pack and year-end routes return a `ValueError` as HTTP 400 with the message. The ledger statement maps "not found" to 404 and other errors to 400. The ageing and day book routes have no such wrapper | `backend/app/modules/accounts/routes/_common.py:25`, `backend/app/modules/accounts/routes/reports.py:22`, `backend/app/modules/accounts/routes/reports.py:34`, `backend/app/modules/accounts/routes/reports.py:77`, `backend/app/modules/accounts/routes/reports.py:43` |

The Schedule III heads are fixed in code (`backend/app/modules/accounts/models/account_group.py:11`, `backend/app/modules/accounts/models/account_group.py:30`).

| Side | Heads (code key: label) |
|---|---|
| Balance sheet | `share_capital` Share Capital; `reserves_surplus` Reserves and Surplus; `long_term_borrowings` Long-term Borrowings; `long_term_provisions` Long-term Provisions; `short_term_borrowings` Short-term Borrowings; `trade_payables` Trade Payables; `other_current_liabilities` Other Current Liabilities; `short_term_provisions` Short-term Provisions; `ppe` Property, Plant and Equipment; `non_current_investments` Non-current Investments; `long_term_loans_advances` Long-term Loans and Advances; `current_investments` Current Investments; `inventories` Inventories; `trade_receivables` Trade Receivables; `cash_equivalents` Cash and Cash Equivalents; `short_term_loans_advances` Short-term Loans and Advances; `other_current_assets` Other Current Assets |
| Profit and loss | `revenue_from_operations` Revenue from Operations; `other_income` Other Income; `cost_of_materials_consumed` Cost of Materials Consumed; `changes_in_inventories` Changes in Inventories; `employee_benefits` Employee Benefits Expense; `finance_costs` Finance Costs; `depreciation` Depreciation and Amortisation Expense; `other_expenses` Other Expenses; `tax_expense` Tax Expense |

Source: `backend/app/modules/accounts/models/account_group.py:11` and `backend/app/modules/accounts/models/account_group.py:30`.

## 5. Finance landing page

`/dashboard/finance` shows no figures. It opens the first Finance tab that the role may view, in the order of the navigation, and shows nothing while it redirects (`frontend/src/app/dashboard/finance/page.tsx:13`, `frontend/src/app/dashboard/finance/page.tsx:16`, `frontend/src/app/dashboard/finance/page.tsx:19`, `frontend/src/app/dashboard/finance/page.tsx:22`). The order is Masters, Journals, Purchase, Sales, Payments, Bank & Cash, GST, Outstanding, Inventory, Assets, Currencies & FX, Reports, Controlling, Costing & Profitability, Settings (`frontend/src/components/finance/FinanceNav.tsx:16`). A role that may view none sees the page title "Finance & Accounting" and the notice "You don't have access to any part of this section — ask an admin to give your role 'View' on one of its tabs (Finance & Accounting) in Organization › Role & Permissions." (`frontend/src/app/dashboard/finance/page.tsx:27`, `frontend/src/app/dashboard/finance/page.tsx:28`, `frontend/src/components/finance/financeUi.tsx:136`).

The tab filter in the browser shows every tab when the user record carries no tab-access list for the module; the server still checks each route (`frontend/src/lib/tabAccess.ts:15`, `frontend/src/lib/tabAccess.ts:16`). The page needs the Finance app (`accounts`) (`frontend/src/app/dashboard/finance/page.tsx:15`).

## 6. Trial balance

`get_trial_balance` (`backend/app/modules/accounts/reports.py:85`).

- Opening = the ledger's debit minus credit up to the day before the From date. Movement = debits and credits inside the range. Closing = opening + debits - credits (`backend/app/modules/accounts/reports.py:90`, `backend/app/modules/accounts/reports.py:91`, `backend/app/modules/accounts/reports.py:98`, `backend/app/modules/accounts/reports.py:99`).
- A ledger with no opening, no debit and no credit is left out (`backend/app/modules/accounts/reports.py:100`).
- Opening and closing show as a debit or credit column: the positive side of the balance in its column, the other zero (`backend/app/modules/accounts/reports.py:106`).
- Each row carries code, name, account type, group name and primary group (the top ancestor group). Rows are sorted by primary group (ledgers without one last), then code (`backend/app/modules/accounts/reports.py:104`, `backend/app/modules/accounts/reports.py:111`, `backend/app/modules/accounts/reports.py:66`).
- Totals are returned for the six columns. `is_balanced` is true when closing debit and closing credit differ by less than 0.01 and the period debit and credit differ by less than 0.01 (`backend/app/modules/accounts/reports.py:112`). The opening columns are not part of the test.

The screen groups rows under their primary group with group subtotals and a grand total in the footer, coloured green when balanced and red otherwise. Columns: Code, Ledger, Group, Opening Dr, Opening Cr, Debit, Credit, Closing Dr, Closing Cr. A row opens the ledger statement drawer. The empty text is "No ledger has a balance or movement in this range." (`frontend/src/app/dashboard/finance/reports/page.tsx:243`, `frontend/src/app/dashboard/finance/reports/page.tsx:302`, `frontend/src/app/dashboard/finance/reports/page.tsx:309`, `frontend/src/app/dashboard/finance/reports/page.tsx:334`). A "Balanced" or "Out of balance" pill shows beside the title (`frontend/src/app/dashboard/finance/reports/page.tsx:79`, `frontend/src/app/dashboard/finance/reports/page.tsx:298`). The banner under the table says that debits and credits must total the same and that a difference means something was posted outside the ledger engine (`frontend/src/app/dashboard/finance/reports/page.tsx:345`).

### 6.1 Ledger statement

`GET /accounts/reports/gl-ledger` needs View on any of the tabs Ledger Statement, Bank / Cash Book or Financial Reports (`backend/app/modules/accounts/routes/reports.py:29`, `backend/app/modules/accounts/routes/_common.py:71`). It returns the ledger's opening balance (up to the day before From), each posted or reversed line in date, entry and line order with a running balance, totals and the closing balance. Each row carries the entry number, voucher type, date, description (line remark else entry description), debit, credit and running balance (`backend/app/modules/accounts/reports.py:116`, `backend/app/modules/accounts/reports.py:121`, `backend/app/modules/accounts/reports.py:124`, `backend/app/modules/accounts/reports.py:135`). An unknown ledger answers "GL account not found."; the route returns 404 when the message contains "not found" and 400 otherwise (`backend/app/modules/accounts/reports.py:119`, `backend/app/modules/accounts/routes/reports.py:34`).

On the screen the statement opens in a side drawer from a trial balance row. It has four cards (Opening, Debits, Credits, Closing), shows balances as "{amount} Dr" or "{amount} Cr", and each row opens the voucher. The drawer closes only with its Close button. A response that arrives for a drawer no longer open is ignored (`frontend/src/app/dashboard/finance/reports/page.tsx:72`, `frontend/src/app/dashboard/finance/reports/page.tsx:233`, `frontend/src/app/dashboard/finance/reports/page.tsx:288`, `frontend/src/app/dashboard/finance/reports/page.tsx:791`, `frontend/src/app/dashboard/finance/reports/page.tsx:797`, `frontend/src/app/dashboard/finance/reports/page.tsx:817`).

### 6.2 Day book

`GET /accounts/reports/day-book` needs View on Day Book. `to_date` defaults to today and `from_date` defaults to `to_date`, so a request without `from_date` returns one day. The response lists each posted or reversed journal entry in the range, ordered by date and id, with number, voucher type, posting type, date, description, status, amount (the entry's total debit) and its lines (ledger code and name, debit, credit, remarks). `voucher_type` narrows the list (`backend/app/modules/accounts/routes/reports.py:37`, `backend/app/modules/accounts/routes/reports.py:42`, `backend/app/modules/accounts/reports.py:143`, `backend/app/modules/accounts/reports.py:146`, `backend/app/modules/accounts/reports.py:155`, `backend/app/modules/accounts/reports.py:160`). It is the only report here that applies the viewer's data scope: the journal list is narrowed with `apply_scope` for the journal entry, because a listing of vouchers must follow scope; the total is the total of the vouchers listed (`backend/app/modules/accounts/reports.py:144`, `backend/app/modules/accounts/reports.py:148`, `backend/app/modules/accounts/reports.py:152`, `backend/app/modules/accounts/reports.py:165`). The screen is on the Journals tab; see [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md).

## 7. Profit and loss, balance sheet, cash flow

### 7.1 Statement of profit and loss

`get_profit_and_loss` (`backend/app/modules/accounts/reports.py:186`).

- Totals per ledger over the range, excluding the year-end posting type (`backend/app/modules/accounts/reports.py:190`).
- Income heads in order: `revenue_from_operations`, `other_income`. Expense heads in order: `cost_of_materials_consumed`, `changes_in_inventories`, `employee_benefits`, `finance_costs`, `depreciation`, `other_expenses`. Tax expense is its own head (`backend/app/modules/accounts/reports.py:40`, `backend/app/modules/accounts/reports.py:41`, `backend/app/modules/accounts/reports.py:207`).
- A head's ledgers are those with a non-zero balance, shown as income (credit minus debit) or expense (debit minus credit), sorted by code. Every head is returned even with a zero amount (`backend/app/modules/accounts/reports.py:194`, `backend/app/modules/accounts/reports.py:197`, `backend/app/modules/accounts/reports.py:198`).
- Total income, total expenses, profit before tax (income less expenses), tax expense, profit for the period (profit before tax less tax) (`backend/app/modules/accounts/reports.py:204`, `backend/app/modules/accounts/reports.py:206`, `backend/app/modules/accounts/reports.py:208`).
- Gross profit (trading view): income minus expense over the ledgers whose group is marked "affects gross profit" (sales, purchases, direct expenses and incomes, stock change). A revenue-type ledger adds its credit minus debit; any other adds to the expense side with debit minus credit (`backend/app/modules/accounts/reports.py:210`, `backend/app/modules/accounts/reports.py:214`, `backend/app/modules/accounts/models/account_group.py:51`).
- The response also carries the older field names `total_revenue`, `total_expense` (total expenses plus tax) and `net_profit`, kept for the monthly pack (`backend/app/modules/accounts/reports.py:223`).

The screen shows four cards (Total income, Total expenses, Gross profit (trading), and "Profit for the period" or "Loss for the period") and the statement numbered I Revenue from operations, II Other income, III Total income (I + II), IV Expenses (with total), V Profit before tax (III − IV), VI Tax expense, VII Profit or Loss for the period (V − VI). A head expands to show its ledgers. The sub-title reads "For the period {from} to {to} · Schedule III, Division I · click a head to see its ledgers" (`frontend/src/app/dashboard/finance/reports/page.tsx:360`, `frontend/src/app/dashboard/finance/reports/page.tsx:366`, `frontend/src/app/dashboard/finance/reports/page.tsx:370`, `frontend/src/app/dashboard/finance/reports/page.tsx:378`). The banner under it explains gross profit and warns that cost of materials consumed is opening stock + purchases − closing stock, so the closing-stock voucher must be posted before reading month-end profit (`frontend/src/app/dashboard/finance/reports/page.tsx:381`).

### 7.2 Balance sheet

`get_balance_sheet` takes `as_of` (default today) or `period` (its last day). Balances are cumulative to the date (`backend/app/modules/accounts/reports.py:228`, `backend/app/modules/accounts/reports.py:233`, `backend/app/modules/accounts/reports.py:235`). The layout is fixed (`backend/app/modules/accounts/reports.py:28`):

| Section | Sub-section | Heads |
|---|---|---|
| Equity and Liabilities | Shareholders' Funds | `share_capital`, `reserves_surplus` |
| Equity and Liabilities | Non-current Liabilities | `long_term_borrowings`, `long_term_provisions` |
| Equity and Liabilities | Current Liabilities | `short_term_borrowings`, `trade_payables`, `other_current_liabilities`, `short_term_provisions` |
| Assets | Non-current Assets | `ppe`, `non_current_investments`, `long_term_loans_advances` |
| Assets | Current Assets | `current_investments`, `inventories`, `trade_receivables`, `cash_equivalents`, `short_term_loans_advances`, `other_current_assets` |

Liability and equity heads show credit minus debit; asset heads show debit minus credit. A head lists the ledgers with a non-zero balance (`backend/app/modules/accounts/reports.py:39`, `backend/app/modules/accounts/reports.py:246`, `backend/app/modules/accounts/reports.py:247`).

Surplus not yet closed: income and expense ledgers not yet transferred to Retained Earnings by a year-end close are shown as one extra line inside Reserves and Surplus, "Surplus in the Statement of Profit & Loss (not yet closed)", equal to the cumulative income minus expenses to the date. This keeps the sheet balanced before a year-end close (`backend/app/modules/accounts/reports.py:229`, `backend/app/modules/accounts/reports.py:237`, `backend/app/modules/accounts/reports.py:248`, `backend/app/modules/accounts/reports.py:249`).

The result carries the sections with sub-section and section totals, total assets, total equity and liabilities, the surplus, the difference (assets less equity and liabilities) and `is_balanced` (the difference below 0.01) (`backend/app/modules/accounts/reports.py:257`, `backend/app/modules/accounts/reports.py:258`).

The screen numbers the sections I and II, the sub-sections (1), (2), (3), and the heads (a), (b), and so on, hides empty heads, and shows "—" for an empty sub-section. When the surplus is non-zero a banner explains it. When the sheet does not balance, a warning says "Assets differ from Equity & Liabilities by {difference}. Check the Trial Balance for the same range — if it is balanced, a ledger is probably mapped to the wrong account group (Finance > Masters > Account Groups)." (`frontend/src/app/dashboard/finance/reports/page.tsx:403`, `frontend/src/app/dashboard/finance/reports/page.tsx:407`, `frontend/src/app/dashboard/finance/reports/page.tsx:425`, `frontend/src/app/dashboard/finance/reports/page.tsx:432`).

### 7.3 Cash flow statement (indirect method)

`get_cash_flow` is derived entirely from the movement of balance-sheet heads, so it reconciles to the change in cash. The movement excludes the year-end and opening posting types (`backend/app/modules/accounts/reports.py:267`, `backend/app/modules/accounts/reports.py:272`, `backend/app/modules/accounts/reports.py:273`). The lines are fixed:

| Block | Lines (label and rule) | Source |
|---|---|---|
| A. Operating | "Net profit before tax"; "Add: Depreciation (non-cash)"; "Add: Finance costs (shown under financing)"; "(Increase)/decrease in inventories"; "(Increase)/decrease in trade receivables"; "(Increase)/decrease in short-term loans & advances"; "(Increase)/decrease in other current assets"; "Increase/(decrease) in trade payables"; "Increase/(decrease) in other current liabilities"; "Increase/(decrease) in provisions" (short- and long-term together); "Less: Tax expense" | `backend/app/modules/accounts/reports.py:284` |
| B. Investing | "Purchase of fixed assets (net of disposals)" (the negative of the movement in property, plant and equipment plus depreciation); "(Increase)/decrease in investments" (non-current and current); "(Increase)/decrease in long-term loans & advances" | `backend/app/modules/accounts/reports.py:297` |
| C. Financing | "Proceeds from share capital"; "Movement in reserves (other than profit)"; "Net borrowings (long-term)"; "Net borrowings (short-term)"; "Finance costs paid" | `backend/app/modules/accounts/reports.py:302` |

Each block has a net. The net change is A + B + C. Opening cash is the cash-and-equivalents balance before the From date plus the cash effect of any opening voucher inside the range. Closing cash is the balance at the To date. `difference` = closing cash - opening cash - net change; it should be zero (`backend/app/modules/accounts/reports.py:309`, `backend/app/modules/accounts/reports.py:312`, `backend/app/modules/accounts/reports.py:322`, `backend/app/modules/accounts/reports.py:328`). The cash ledgers are those whose head is `cash_equivalents` (`backend/app/modules/accounts/reports.py:313`).

The screen titles it "Cash Flow Statement (indirect method, AS-3)" and shows the blocks A, B, C, the net increase or decrease, the opening and closing cash and a check line "✓ Check: opening cash + net change = closing cash" or "✗ Check: opening cash + net change ≠ closing cash". The pill reads "Reconciles to cash" or "Doesn't reconcile — difference {x}" (`frontend/src/app/dashboard/finance/reports/page.tsx:455`, `frontend/src/app/dashboard/finance/reports/page.tsx:456`, `frontend/src/app/dashboard/finance/reports/page.tsx:466`).

## 8. Receivables and payables ageing

`GET /accounts/reports/ar-aging` and `ap-aging` take an optional key date `as_of` and need Financial Reports: View (`backend/app/modules/accounts/routes/reports.py:73`, `backend/app/modules/accounts/routes/reports.py:80`). With a key date in the past, the bills and amounts are those open on that date; the bills are then aged against the key date (`backend/app/modules/accounts/services/outstanding.py:46`, `backend/app/modules/accounts/services/key_date.py:80`). The routes' docstring says "as_of = key date: bills open on that date, at the amount due then." (`backend/app/modules/accounts/routes/reports.py:76`).

The report returns (`backend/app/modules/accounts/reports.py:344`):

- `rows`: one row per open bill: bill number, party name, due date, amount due, disputed amount, bucket, days overdue.
- `parties`: the party-wise summary with open bills, outstanding, overdue, advances, disputed, each bucket and the net.
- `totals` and `total_due` (the sum of the bill amounts).

Bucket rule, by days past the due date at the key date: 0 or fewer "not_due", 1 to 30 "1_30", 31 to 60 "31_60", 61 to 90 "61_90", above 90 "over_90" (`backend/app/modules/accounts/services/outstanding.py:17`, `backend/app/modules/accounts/services/outstanding.py:20`). Posted invoices with an amount due above 0.005 are open; the vendor due date falls back to the invoice date when empty (`backend/app/modules/accounts/services/outstanding.py:47`, `backend/app/modules/accounts/services/outstanding.py:55`, `backend/app/modules/accounts/services/outstanding.py:59`). The party summary ages the undisputed part of each bill and keeps open disputes in their own column; `overdue` is everything outside "not_due"; advances are unallocated payments, unadjusted notes and manual journal lines of the party; net is outstanding less advances (`backend/app/modules/accounts/services/outstanding.py:179`, `backend/app/modules/accounts/services/outstanding.py:189`, `backend/app/modules/accounts/services/outstanding.py:190`, `backend/app/modules/accounts/services/outstanding.py:194`, `backend/app/modules/accounts/services/outstanding.py:200`). Party rows are ordered by outstanding, largest first (`backend/app/modules/accounts/services/outstanding.py:202`). The mechanics are in [receivables-and-collections.md](receivables-and-collections.md).

The screen calls both routes without a key date, so the Aging tab is always as of today. It has two sub-tabs, Receivables (AR) and Payables (AP). The text reads "Aging is a point-in-time view as of today: each unpaid posted invoice is placed in a bucket by days past its due date. Advances (unallocated payments and credit | debit notes) are shown separately — allocate them against bills in Payments so the outstanding is net." The party table has the columns Customer or Vendor, Bills, Not due, 1–30, 31–60, 61–90, > 90, Outstanding, Advances, Net, with a totals row. The bill table (oldest due first) has Bill no., Customer or Vendor, Due date, Days overdue, Amount due and Bucket pills "Not due", "1–30 days", "31–60 days", "61–90 days", "90+ days". A link opens "Open outstanding & party statements →" (`frontend/src/app/dashboard/finance/reports/page.tsx:217`, `frontend/src/app/dashboard/finance/reports/page.tsx:480`, `frontend/src/app/dashboard/finance/reports/page.tsx:487`, `frontend/src/app/dashboard/finance/reports/page.tsx:488`, `frontend/src/app/dashboard/finance/reports/page.tsx:490`, `frontend/src/app/dashboard/finance/reports/page.tsx:498`, `frontend/src/app/dashboard/finance/reports/page.tsx:529`, `frontend/src/app/dashboard/finance/reports/page.tsx:55`).

## 9. Budget variance

`get_variance_analysis` compares actual with budget (`backend/app/modules/accounts/reports.py:357`).

| Row type | Budget | Actual | Source |
|---|---|---|---|
| Internal order (every order with a budget) | The order's budget for its whole life | Life to date up to the To date: debit minus credit of every posted or reversed line carrying the order, excluding the year-end posting type, on any ledger; plus a `commitment_amount` of open purchase orders | `backend/app/modules/accounts/reports.py:374`, `backend/app/modules/accounts/reports.py:378`, `backend/app/modules/accounts/reports.py:379` |
| Cost centre (every centre with an annual budget) | `annual_budget x months / 12`, where months is the count of calendar months from the From month to the To month inclusive | Debit minus credit of every posted or reversed line carrying the centre, dated inside the range, excluding the year-end posting type, on any ledger | `backend/app/modules/accounts/reports.py:362`, `backend/app/modules/accounts/reports.py:384`, `backend/app/modules/accounts/reports.py:386` |

Variance = actual - budget; variance % = variance / budget x 100, empty for a zero budget. Rows come out internal orders first, then cost centres (`backend/app/modules/accounts/reports.py:380`, `backend/app/modules/accounts/reports.py:383`, `backend/app/modules/accounts/reports.py:388`). When no order and no cost centre has a budget, the report returns the note "No Internal Orders or Cost Centers have a budget set yet — Variance Analysis has nothing to compare against until one does (see Finance > Masters)." (`backend/app/modules/accounts/reports.py:392`).

The cost centre's `annual_budget` is a field of the Organization cost centre master and is not linked to the plan versions of Controlling (`backend/app/modules/organization/models/cost_center.py:27`).

The screen's banner explains the pro-rating and that a positive variance is shown in red. Columns: Type (Cost centre or Internal order), Code, Name, Budget, Actual, Variance, Variance %. A click on an internal order row opens the Internal Orders tab at that order. The empty text is the note above or "Nothing to compare." (`frontend/src/app/dashboard/finance/reports/page.tsx:568`, `frontend/src/app/dashboard/finance/reports/page.tsx:577`, `frontend/src/app/dashboard/finance/reports/page.tsx:588`, `frontend/src/app/dashboard/finance/reports/page.tsx:583`).

## 10. Monthly pack

`GET /accounts/reports/monthly-pack` takes a month (default: the current month) and returns, for that month, the trial balance, the profit and loss, the balance sheet at the month end, and both ageing reports at the month end, plus the note "AP/AR aging is as of the period end ({date}): only bills posted by then, less settlements made by then." (`backend/app/modules/accounts/routes/reports.py:96`, `backend/app/modules/accounts/reports.py:396`, `backend/app/modules/accounts/reports.py:405`). The pack therefore uses the key-date ageing, unlike the Aging tab.

The screen shows cards: Trial balance (total debit, total credit, closing Dr and Cr, with a balanced pill), Profit & loss (total income, total expenses, gross profit, profit before tax, profit for the period), Balance sheet as at the month end (total assets, total equity and liabilities, "P&L surplus not yet closed", the difference when out of balance), and Receivables / payables aging (outstanding with the bill count, overdue, over 90 days, each for AR and AP), followed by the ageing note (`frontend/src/app/dashboard/finance/reports/page.tsx:634`, `frontend/src/app/dashboard/finance/reports/page.tsx:640`, `frontend/src/app/dashboard/finance/reports/page.tsx:647`, `frontend/src/app/dashboard/finance/reports/page.tsx:653`, `frontend/src/app/dashboard/finance/reports/page.tsx:667`). The text beside the month picker is "The one-page summary to review at month-end close." (`frontend/src/app/dashboard/finance/reports/page.tsx:629`).

## 11. Year-end close

Closing a financial year posts one voucher on the last day of the year that brings every income and expense ledger to zero and moves the result to Retained Earnings, then marks the year closed, so nothing more can be posted in it (`backend/app/modules/accounts/services/closing.py:1`).

### 11.1 Routes

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /accounts/reports/year-end?fy_code=` | Year-end Close: View | Preview with the approval state of this year's close | `backend/app/modules/accounts/routes/reports.py:105` |
| `POST /accounts/reports/year-end/close?fy_code=` | Year-end Close: Approve | Submits the close to the approval engine | `backend/app/modules/accounts/routes/reports.py:115` |
| `POST /accounts/reports/year-end/reopen?fy_code=&reason=` | Year-end Close: Approve | Reverses the closing voucher and reopens the year | `backend/app/modules/accounts/routes/reports.py:136` |

### 11.2 Preview

`year_end_preview` returns the financial year code, its end date, the net profit, its status and the number of the closing voucher, if any. The net profit is the credit minus debit of the revenue and expense ledgers over the year's dates, excluding the year-end posting type (`backend/app/modules/accounts/services/closing.py:33`, `backend/app/modules/accounts/services/closing.py:36`). The route adds the approval entity id (the year's starting year) and the approval state (`backend/app/modules/accounts/routes/reports.py:109`, `backend/app/modules/accounts/routes/reports.py:110`, `backend/app/modules/accounts/routes/reports.py:111`). The year comes from the code: "'{code}' isn't a financial year code — use e.g. 2026-27." for a bad code, and "Financial year {code} isn't set up — check Company Info > Financial Years." when no year matches (`backend/app/modules/accounts/services/closing.py:24`, `backend/app/modules/accounts/services/closing.py:29`).

### 11.3 Status

| From | To | Trigger | Source |
|---|---|---|---|
| open | closed | The close is approved and runs; the financial year record's status becomes `closed` | `backend/app/modules/accounts/services/closing.py:90`, `backend/app/modules/accounts/access.py:467` |
| closed | open | Reopen; the closing voucher is reversed and the record's status becomes `open` | `backend/app/modules/accounts/services/closing.py:105` |

The screen colours the status pill with open, closed and locked; only open and closed are written here (`frontend/src/app/dashboard/finance/reports/page.tsx:49`). A lock date on the year is shown as "locked up to {date}" (`frontend/src/app/dashboard/finance/reports/page.tsx:695`).

### 11.4 Closing rules

`close_financial_year` (`backend/app/modules/accounts/services/closing.py:50`). Its checks, in order:

| Condition | Message | Source |
|---|---|---|
| The year already has a posted closing voucher that is not a reversal | "Financial year {code} has already been closed." | `backend/app/modules/accounts/services/closing.py:55` |
| Purchase invoices, sales invoices or debit/credit notes in status `pending` dated in the year | "{n} {purchase invoice | sales invoice | debit/credit note}(s) dated in {code} are still unposted — post or cancel them before closing the year." | `backend/app/modules/accounts/services/closing.py:61` |
| Draft journals dated in the year | "{n} draft journal(s) dated in {code} are still waiting — post or discard them first." | `backend/app/modules/accounts/services/closing.py:65` |
| No revenue or expense balance | "No income or expense balances in {code} — nothing to close." | `backend/app/modules/accounts/services/closing.py:78` |

The pending check counts documents with status `pending` whose date falls in the year (`backend/app/modules/accounts/services/closing.py:56`, `backend/app/modules/accounts/services/closing.py:59`).

### 11.5 Money rules: the closing voucher

| Item | Rule | Source |
|---|---|---|
| Lines | For every revenue or expense ledger with a non-zero cumulative balance: a credit line when the balance is a debit, a debit line when it is a credit, with the remark "Year-end close {code}" | `backend/app/modules/accounts/services/closing.py:67`, `backend/app/modules/accounts/services/closing.py:68`, `backend/app/modules/accounts/services/closing.py:72` |
| Balancing line | The net (income minus expense, rounded to 2 decimals) goes to the ledger role `retained_earnings` (default code 3010, "Retained Earnings (year-end P&L transfer)"): a credit for a profit, a debit for a loss, with the remark "Profit for {code} transferred" or "Loss for {code} transferred" | `backend/app/modules/accounts/services/closing.py:76`, `backend/app/modules/accounts/services/closing.py:80`, `backend/app/modules/accounts/models/settings.py:28` |
| Posting date | The last day of the year | `backend/app/modules/accounts/services/closing.py:83` |
| Posting type | `year_end` (not reversible from Journals by hand) | `backend/app/modules/accounts/services/closing.py:83`, `backend/app/modules/accounts/routes/journal_entries.py:43` |
| Description | "Year-end close {code} — net profit {amount} to Retained Earnings" (or "net loss") | `backend/app/modules/accounts/services/closing.py:84` |
| Posting rules | The ordinary posting function: balanced entry, financial year open and not locked, period open | `backend/app/modules/accounts/service.py:134`, `backend/app/modules/accounts/service.py:171` |
| Effect | Income and expense ledgers are zero after the close; the result sits in Retained Earnings. The closed year's profit and loss stays readable because the voucher is excluded from it | `backend/app/modules/accounts/reports.py:26`, `backend/app/modules/accounts/reports.py:190` |
| Reopen | `reverse_journal_entry` of the closing voucher, dated the last day of the year, with the user's reason; the year's record status goes back to `open` | `backend/app/modules/accounts/services/closing.py:106` |
| Tax | None | `backend/app/modules/accounts/services/closing.py:83` |

The reopen function stops with "Financial year {code} hasn't been closed." when there is no closing voucher (`backend/app/modules/accounts/services/closing.py:101`). The route writes the audit entry "{user} reopened financial year {code}: {reason}" and returns the reversal's journal id and number (`backend/app/modules/accounts/routes/reports.py:143`, `backend/app/modules/accounts/routes/reports.py:145`). A completed close writes "{user} closed financial year {code} ({entry number})." (`backend/app/modules/accounts/access.py:475`).

### 11.6 Approval of the close

The close goes through the approval engine as the type `accounts.year_end_close`, "Financial year close", with one stage "Year-end close approver" that is filled by holders of Year-end Close: Approve (mode "any"). The type requires the permission, allows self approval and does not require distinct approvers (`backend/app/modules/accounts/access.py:556`, `backend/app/modules/accounts/access.py:542`, `backend/app/modules/accounts/access.py:480`). The route calls `submit_process`: an approver who clicks closes the year at once, anyone else waits (HTTP 202 with "{what} was submitted for approval and waits for {approvers} ({stage}). It runs as soon as it is approved.") (`backend/app/modules/accounts/routes/reports.py:121`, `backend/app/modules/accounts/routes/reports.py:130`, `backend/app/modules/accounts/access.py:276`, `backend/app/modules/accounts/access.py:306`). A waiting request fires the role event `year_close_requested` ("Financial year close waiting for approval", bell and Teams, kind approval) with the message "{user} asked to close financial year {code}. Its approver must approve it (Approvals inbox or Finance › Reports › Year-end Close)." (`backend/app/modules/accounts/routes/reports.py:124`, `backend/app/core/events/accounts.py:51`). The approval decision runs `close_financial_year` as the approver (`backend/app/modules/accounts/access.py:467`).

Reopening is also gated by Year-end Close: Approve and is not routed through the engine. The route comment says the role matrix decides, not the portal-admin role (`backend/app/modules/accounts/routes/reports.py:139`).

### 11.7 Screen behaviour

The tab shows a warning "Before closing a year:" with four steps: post or cancel every pending purchase or sales invoice, debit or credit note and draft journal dated in the year; post the closing-stock valuation; run depreciation to the last month; post the GST set-off for March (`frontend/src/app/dashboard/finance/reports/page.tsx:681`). A financial year picker (from the Company Info years, with the status in brackets when not open) and the date range follow. The panel shows the year, the closing date, a status pill, the net profit or loss and the closing voucher number ("Not closed" when none) (`frontend/src/app/dashboard/finance/reports/page.tsx:687`, `frontend/src/app/dashboard/finance/reports/page.tsx:699`, `frontend/src/app/dashboard/finance/reports/page.tsx:702`, `frontend/src/app/dashboard/finance/reports/page.tsx:703`).

- Not closed, user holds Approve: the button "Close financial year" (shown as "Request year-end close" when the user cannot close directly, which in this screen never differs, because both depend on the same permission). A user without Approve sees "You need the Approve permission on Year-end Close to close a financial year." (`frontend/src/app/dashboard/finance/reports/page.tsx:191`, `frontend/src/app/dashboard/finance/reports/page.tsx:192`, `frontend/src/app/dashboard/finance/reports/page.tsx:712`, `frontend/src/app/dashboard/finance/reports/page.tsx:713`).
- Closed, user holds Approve: "Reopen year". Otherwise "Reopening needs 'Approve' on Finance & Accounting › Year-end Close — ask an admin to tick it on your role." (`frontend/src/app/dashboard/finance/reports/page.tsx:714`, `frontend/src/app/dashboard/finance/reports/page.tsx:716`).
- The confirm dialog "Close financial year {code}?" explains the voucher, that the year is marked closed and that only a holder of Approve can reopen it. The reopen dialog asks for a reason ("e.g. Auditor adjustment for closing stock valuation") and says the closing voucher will be reversed (`frontend/src/app/dashboard/finance/reports/page.tsx:846`, `frontend/src/app/dashboard/finance/reports/page.tsx:855`).
- Results: "Close of {code} submitted for approval" or "Financial year {code} closed" with "Closing voucher {number} posted on {date}. Income and expense ledgers are now zero for {code}; the result sits in Retained Earnings."; "Financial year {code} reopened" with "The closing voucher was reversed by {number}. Postings into {code} are allowed again — close the year again once the corrections are done." (`frontend/src/app/dashboard/finance/reports/page.tsx:262`, `frontend/src/app/dashboard/finance/reports/page.tsx:263`, `frontend/src/app/dashboard/finance/reports/page.tsx:277`).
- An approval panel for the type `accounts_year_end_close`, with the entity id the year's starting year, sits under the buttons (`frontend/src/app/dashboard/finance/reports/page.tsx:719`).

## 12. Who can do what

Permission ids are `accounts:<tab>:<action>`. The full list is in the [permission reference](../../03-reference/permissions.md).

| Tab key | Label and group | Actions | Source |
|---|---|---|---|
| `financial_reports` | Financial Reports, group Reports | view, export, print | `backend/app/core/permission_registry.py:284` |
| `year_end_close` | Year-end Close, group Reports | view, approve | `backend/app/core/permission_registry.py:285` |
| `day_book` | Day Book, group Journals | view, export, print | `backend/app/core/permission_registry.py:262` |
| `ledger_statement` | Ledger Statement, group Journals | view, export, print | `backend/app/core/permission_registry.py:263` |
| `bank_book` | Bank / Cash Book, group Bank & Cash | view, export, print | `backend/app/core/permission_registry.py:271` |

| Route | Permission | Source |
|---|---|---|
| `trial-balance`, `profit-and-loss`, `balance-sheet`, `cash-flow`, `ap-aging`, `ar-aging`, `variance-analysis`, `monthly-pack` | Financial Reports: View | `backend/app/modules/accounts/routes/reports.py:20`, `backend/app/modules/accounts/routes/reports.py:49`, `backend/app/modules/accounts/routes/reports.py:58`, `backend/app/modules/accounts/routes/reports.py:67`, `backend/app/modules/accounts/routes/reports.py:75`, `backend/app/modules/accounts/routes/reports.py:82`, `backend/app/modules/accounts/routes/reports.py:90`, `backend/app/modules/accounts/routes/reports.py:98` |
| `gl-ledger` | View on any of Ledger Statement, Bank / Cash Book, Financial Reports | `backend/app/modules/accounts/routes/reports.py:29` |
| `day-book` | Day Book: View | `backend/app/modules/accounts/routes/reports.py:40` |
| `year-end` (preview) | Year-end Close: View | `backend/app/modules/accounts/routes/reports.py:106` |
| `year-end/close`, `year-end/reopen` | Year-end Close: Approve | `backend/app/modules/accounts/routes/reports.py:116`, `backend/app/modules/accounts/routes/reports.py:138` |
| Cost centre and internal order reports | Financial Reports: View (internal orders also Internal Orders: View) | `backend/app/modules/accounts/routes/controlling.py:21`, `backend/app/modules/accounts/routes/controlling.py:44` |

Data scope: only the day book applies the viewer's data scope (section 6.2). The statements, ageing, variance, pack and year-end routes apply none: a user with the permission sees the whole company's figures.

## 13. Numbering and generated documents

The reports have no number series and generate no document. The only posting is the year-end voucher, which takes an ordinary journal voucher number on its posting date (`backend/app/modules/accounts/service.py:180`). The Print button prints the screen through the browser (`frontend/src/app/dashboard/finance/reports/page.tsx:735`).

## 14. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| Journals and ledgers | Every figure; ledger and account-group master | `backend/app/modules/accounts/services/balances.py:79`, `backend/app/modules/accounts/reports.py:52` |
| Receivables and payables | Open documents, credits, disputes, key-date logic | `backend/app/modules/accounts/reports.py:20`, `backend/app/modules/accounts/services/outstanding.py:46` |
| Controlling | Internal order commitments for the variance; cost centre and internal order reports | `backend/app/modules/accounts/reports.py:373`, `backend/app/modules/accounts/routes/controlling.py:14` |
| Organization | Cost centre annual budget; the financial year records closed and reopened by the year-end close | `backend/app/modules/accounts/reports.py:21`, `backend/app/modules/accounts/services/closing.py:86` |
| Inventory accounting | Closing stock and its next-day reversal sit in the inventories and changes-in-inventories heads | `backend/app/modules/accounts/reports.py:36`, `backend/app/modules/accounts/reports.py:41` |
| Period close | The year-end tab warns about open work; the period lock applies to the closing voucher | `backend/app/modules/accounts/service.py:171` |
| Approval engine | The year-end close request | `backend/app/modules/accounts/access.py:556` |

## 15. Rules and limits (summary)

- Every report reads posted and reversed lines only; drafts and cancelled documents never appear (`backend/app/modules/accounts/models/journal_entry.py:12`).
- The year-end posting type is excluded from the profit and loss, cash flow and variance reports (`backend/app/modules/accounts/reports.py:26`).
- The balance sheet shows the unclosed surplus as an extra line in Reserves and Surplus (`backend/app/modules/accounts/reports.py:248`).
- The trial balance is balanced only when both the closing columns and the movement columns agree to 0.01 (`backend/app/modules/accounts/reports.py:113`).
- A year cannot be closed twice, nor while documents of the year are pending or drafts remain (section 11.4).
- Reopening needs a reason (the route requires the query parameter `reason`) and the Approve tick (`backend/app/modules/accounts/routes/reports.py:137`).

## 16. Code observations

1. **The browser's financial-year defaults are fixed to April to March.** The From default, This FY and Last FY use a fixed 1 April start, while the server defaults use the configured financial years (`frontend/src/components/finance/financeUi.tsx:56`, `frontend/src/app/dashboard/finance/reports/page.tsx:63`, `backend/app/modules/accounts/reports.py:75`). The Profit Centre P&L tab uses the same helper and the Controlling financial year picker applies the same April rule (`frontend/src/components/finance/ProfitabilityTabs.tsx:255`, `frontend/src/app/dashboard/finance/controlling/page.tsx:52`).
2. **The Aging tab never sends a key date.** The routes and the monthly pack support a past date; the tab always shows today (`frontend/src/app/dashboard/finance/reports/page.tsx:217`, `backend/app/modules/accounts/reports.py:336`, `backend/app/modules/accounts/reports.py:401`).
3. **The year-end preview and the close use different bases.** The preview sums the year's dates only. The close sums every revenue and expense balance from the start of the books to the year end, so a prior year that was never closed is swept into the closing voucher and the voucher's net can differ from the preview (`backend/app/modules/accounts/services/closing.py:36`, `backend/app/modules/accounts/services/closing.py:68`).
4. **The Export action exists but nothing uses it.** Financial Reports has view, export and print, and the statements have no export route (`backend/app/modules/accounts/routes/reports.py:17`, `backend/app/core/permission_registry.py:284`).
5. **Budget variance sums every ledger on the cost centre or order, not only P&L ledgers.** A balance-sheet line that carries a cost centre counts, and the actual is debit minus credit (`backend/app/modules/accounts/reports.py:365`, `backend/app/modules/accounts/reports.py:371`). The Cost Centres report, in contrast, limits to revenue and expense ledgers (`backend/app/modules/accounts/services/controlling.py:313`).
6. **Budget variance reads each record's lines into memory one record at a time.** The function runs a query per internal order and per cost centre and sums in Python (`backend/app/modules/accounts/reports.py:365`, `backend/app/modules/accounts/reports.py:376`, `backend/app/modules/accounts/reports.py:384`).
7. **The cost centre budget is pro-rated by calendar months, not by financial-year months.** A range from 15 March to 15 April counts as two months (`backend/app/modules/accounts/reports.py:362`).
8. **The day book returns one day by default and applies data scope; no other statement applies scope.** A user with Financial Reports can read company-wide figures (`backend/app/modules/accounts/routes/reports.py:42`, `backend/app/modules/accounts/reports.py:148`).
9. **The trial balance's `is_balanced` ignores the opening columns.** A trial balance whose opening columns do not balance can still show Balanced (`backend/app/modules/accounts/reports.py:113`).
10. **The "Request year-end close" button text never shows.** Both the button and its label are driven by the same permission tick, so the alternative label is dead code (`frontend/src/app/dashboard/finance/reports/page.tsx:191`, `frontend/src/app/dashboard/finance/reports/page.tsx:192`, `frontend/src/app/dashboard/finance/reports/page.tsx:712`).
11. **The browser shows every Finance tab when the user record has no tab-access list.** The server still checks each route (`frontend/src/lib/tabAccess.ts:15`).

## 17. Not built or switched off

Section 2.2 lists what the statements and reports do not offer. In addition:

- No approval or lock on running a statement; any viewer may run any range, including a future date (`backend/app/modules/accounts/reports.py:72`).
- No segment or comparative reporting other than the profit centre profit and loss and profitability reports in the controlling document.
- No per-user saved report or schedule appears in the files read.

## Open questions

1. Is Excel or PDF export of the statements wanted? The registry gives Financial Reports an Export action, no export route exists. What was checked: `routes/reports.py`, `reports.py`, and the Reports screen.
2. Should the Aging tab offer a key date? The routes and the monthly pack already support it (observation 2).
3. Should the year-end close sweep only the year's own dates, as the preview shows (observation 3)?
4. Which roles hold Year-end Close: Approve in production? Role assignments are data and were not checked.
5. Should the browser's April-to-March defaults follow the configured financial years (observation 1)?
6. Should the budget variance be limited to P&L ledgers like the Cost Centres report (observation 5)?
