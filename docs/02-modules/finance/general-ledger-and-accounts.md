---
doc_id: ERP-MOD-FIN-002
title: Finance - General ledger, account groups and ledger setup
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, auditors, administrators, developers
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/gl_accounts.py, backend/app/modules/accounts/routes/account_setup.py, backend/app/modules/accounts/services/ledgers.py, backend/app/modules/accounts/services/balances.py, backend/app/modules/accounts/services/controlling.py, backend/app/modules/accounts/models/gl_account.py, backend/app/modules/accounts/models/account_group.py, backend/app/modules/accounts/models/gl_balance.py, backend/app/modules/accounts/models/settings.py, backend/app/modules/accounts/schemas/gl_account.py, backend/app/modules/accounts/schemas/settings.py, backend/app/modules/accounts/reports.py, backend/app/modules/accounts/routes/reports.py, backend/app/modules/accounts/routes/_common.py, backend/app/core/permission_registry.py, backend/app/core/audit_registry.py, backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py, backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py, frontend/src/app/dashboard/finance/masters/page.tsx, frontend/src/app/dashboard/finance/ledger/page.tsx, frontend/src/app/dashboard/finance/page.tsx, frontend/src/components/finance/FinanceNav.tsx, frontend/src/components/finance/financeUi.tsx
---

# Finance - General ledger, account groups and ledger setup

This document covers the chart of accounts: account groups, ledgers (also called GL accounts), the automatic account determination table ("ledger roles"), the monthly balance cache, and the read-only screens that show ledger data (Company & FY, Day Book and Ledger Statement). How a journal reaches the ledger is described in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md). Financial years, opening balances, period close and year-end close are described in [period-close-and-fiscal.md](period-close-and-fiscal.md). GST rates share the same router file as the account groups; their meaning is described in [gst-and-tax.md](gst-and-tax.md). Bank and cash accounts, vendors and internal orders sit on the same Masters page and are described in [banking-and-reconciliation.md](banking-and-reconciliation.md), [vendors-and-vendor-documents.md](vendors-and-vendor-documents.md) and [controlling-and-cost-centers.md](controlling-and-cost-centers.md). Finance-wide settings and the permission matrix are in [finance-settings-and-access.md](finance-settings-and-access.md).

Generated references: [Accounts API](../../03-reference/api/accounts.md), [Accounts tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

Finance is the last step of the core flow (Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance). Every other module that has a money effect ends in a journal entry, and a journal line can post only to a ledger (`backend/app/modules/accounts/models/gl_account.py:13`, `backend/app/modules/accounts/service.py:1`). The chart of accounts is therefore the foundation that all vouchers post against, and the Masters page says so in its header: "the foundations every voucher posts against" (`frontend/src/app/dashboard/finance/masters/page.tsx:158`).

The chart is a two-level structure. An **account group** is a node of a tree (Tally "group"). A **ledger** is a leaf that belongs to exactly one group. Reports roll ledgers up through the group's Schedule III head, so a new ledger lands on the right line of the Balance Sheet or Statement of Profit & Loss just by picking its group (`backend/app/modules/accounts/models/account_group.py:44`, `backend/app/modules/accounts/models/account_group.py:48`).

## 2. Screens and tabs

### 2.1 Navigation and tab visibility

| Item | Behaviour | Source |
|---|---|---|
| Finance landing `/dashboard/finance` | Redirects to the first Finance tab the role may view. A role that can view none sees the header "Finance & Accounting" and the notice text "You don't have access to any part of this section — ask an admin to give your role 'View' on one of its tabs (Finance & Accounting) in Organization › Role & Permissions." | `frontend/src/app/dashboard/finance/page.tsx:13`, `frontend/src/app/dashboard/finance/page.tsx:18`, `frontend/src/app/dashboard/finance/page.tsx:27`, `frontend/src/components/finance/financeUi.tsx:133` |
| Nav tab "Masters" | Shown when the role may view any one of `company_fy`, `account_groups`, `ledgers`, `ledger_settings`, `gst_rates`, `bank_cash_accounts`, `vendors`, `internal_orders`, `opening_balances` | `frontend/src/components/finance/FinanceNav.tsx:17`, `frontend/src/components/finance/FinanceNav.tsx:59` |
| Nav tab "Journals" | Shown when the role may view any of `journal_vouchers`, `day_book`, `ledger_statement`, `period_close` | `frontend/src/components/finance/FinanceNav.tsx:18` |
| Sub-tabs of a page | Each sub-tab shows only when the role has View on its permission tab key | `frontend/src/components/finance/financeUi.tsx:124`, `frontend/src/components/finance/financeUi.tsx:126` |

### 2.2 Masters & Setup (`/dashboard/finance/masters`)

The page title is "Masters & Setup" (`frontend/src/app/dashboard/finance/masters/page.tsx:158`). Its sub-tabs and the permission tab behind each are fixed in code (`frontend/src/app/dashboard/finance/masters/page.tsx:44`, `frontend/src/app/dashboard/finance/masters/page.tsx:49`).

| Sub-tab | Permission tab | Documented in | Source |
|---|---|---|---|
| Company & FY | `company_fy` (View only) | this document, section 2.3 | `frontend/src/app/dashboard/finance/masters/page.tsx:161` |
| Account Groups | `account_groups` | this document, section 2.4 | `frontend/src/app/dashboard/finance/masters/page.tsx:162` |
| Ledgers | `ledgers` | this document, section 2.5 | `frontend/src/app/dashboard/finance/masters/page.tsx:163` |
| Ledger Settings | `ledger_settings` | this document, section 2.6 | `frontend/src/app/dashboard/finance/masters/page.tsx:164` |
| GST Rates | `gst_rates` | [gst-and-tax.md](gst-and-tax.md) | `frontend/src/app/dashboard/finance/masters/page.tsx:165` |
| Bank & Cash | `bank_cash_accounts` | [banking-and-reconciliation.md](banking-and-reconciliation.md) | `frontend/src/app/dashboard/finance/masters/page.tsx:166` |
| Vendors | `vendors` | [vendors-and-vendor-documents.md](vendors-and-vendor-documents.md) | `frontend/src/app/dashboard/finance/masters/page.tsx:167` |
| Internal Orders | `internal_orders` | [controlling-and-cost-centers.md](controlling-and-cost-centers.md) | `frontend/src/app/dashboard/finance/masters/page.tsx:168` |
| Opening Balances | `opening_balances` | [period-close-and-fiscal.md](period-close-and-fiscal.md) | `frontend/src/app/dashboard/finance/masters/page.tsx:169` |

The Company & FY permission tab is described as "read-only; edited in Organization > Info" (`backend/app/core/permission_registry.py:250`).

### 2.3 Company & FY

A read-only view of the financial year and the company GST registration. It is fed by `GET /accounts/setup` (`frontend/src/app/dashboard/finance/masters/page.tsx:184`).

- A summary card titled "Financial year <code>" (or "No financial year covers today"), the status pill, the date range and the GSTIN (a "Missing" pill when it is blank) (`frontend/src/app/dashboard/finance/masters/page.tsx:206`, `frontend/src/app/dashboard/finance/masters/page.tsx:211`).
- A card "Current financial year" with Year, Period, Lock date ("<date> — no postings on or before this date", or "Not set") and Source ("Defined in Company Info", or "Using the standard April to March year until you set one") (`frontend/src/app/dashboard/finance/masters/page.tsx:216`, `frontend/src/app/dashboard/finance/masters/page.tsx:220`, `frontend/src/app/dashboard/finance/masters/page.tsx:221`).
- A card "Company GST registration" with GSTIN and State, and the sentence that our state against the party state decides CGST + SGST or IGST on every invoice (`frontend/src/app/dashboard/finance/masters/page.tsx:226`, `frontend/src/app/dashboard/finance/masters/page.tsx:229`).
- A table of every defined financial year (code, start, end, status, lock date) with "(current)" next to the current one. The empty text is "No financial years defined in Company Info yet." (`frontend/src/app/dashboard/finance/masters/page.tsx:238`, `frontend/src/app/dashboard/finance/masters/page.tsx:241`).
- A warning panel listing `warnings` from the server, with the button "Open Company Info" (`frontend/src/app/dashboard/finance/masters/page.tsx:196`, `frontend/src/app/dashboard/finance/masters/page.tsx:201`). The warnings are listed in section 6.

### 2.4 Account Groups

The tab is a tree table with columns Group, Nature, Schedule III head, Gross profit, Ledgers, Type and an action column. Groups are drawn in tree order (parent first, siblings by sequence then name) with the code beside the name. The column "Type" shows "System" or "Custom" (`frontend/src/app/dashboard/finance/masters/page.tsx:124`, `frontend/src/app/dashboard/finance/masters/page.tsx:417`, `frontend/src/app/dashboard/finance/masters/page.tsx:435`). The empty text is "No account groups yet — use + New Sub-group to add one under a primary group." (`frontend/src/app/dashboard/finance/masters/page.tsx:422`).

| Action | Visible when | Behaviour | Source |
|---|---|---|---|
| "+ New Sub-group" (header button) and "+ Sub-group" (per-row button, parent preselected) | `account_groups` Create | Opens the form "New account sub-group" | `frontend/src/app/dashboard/finance/masters/page.tsx:348`, `frontend/src/app/dashboard/finance/masters/page.tsx:438` |
| "Edit" or click on a row | `account_groups` Edit | Opens "Edit group '<name>'" | `frontend/src/app/dashboard/finance/masters/page.tsx:426`, `frontend/src/app/dashboard/finance/masters/page.tsx:439` |
| "Delete" | The group is custom, holds no ledger, has no child group, and the user passes the delete check | Confirm dialog "Delete this account group?" with the text `Delete "<name>"? Only empty custom groups can be deleted.` | `frontend/src/app/dashboard/finance/masters/page.tsx:424`, `frontend/src/app/dashboard/finance/masters/page.tsx:440`, `frontend/src/app/dashboard/finance/masters/page.tsx:350` |

The form has these fields (`frontend/src/app/dashboard/finance/masters/page.tsx:363`, `frontend/src/app/dashboard/finance/masters/page.tsx:376`, `frontend/src/app/dashboard/finance/masters/page.tsx:386`):

| Field | Create | Edit |
|---|---|---|
| Parent group (searchable list of the tree) | Required | Read-only |
| Nature (inherited) | Read-only, taken from the parent | Read-only |
| Code (placeholder "G-…") | Required | Disabled |
| Name | Required | Editable |
| Schedule III head | Optional, "Same as parent (<head>)" by default | Editable only for a custom group |
| Affects gross profit | "Same as parent (Yes/No)", Yes, No | Not offered |
| Sequence | Number, default 0 | Editable |

Client-side validation on save: "Parent group, code and name are required — every new group sits under an existing one." (`frontend/src/app/dashboard/finance/masters/page.tsx:305`). When the group is a standard (system) group the form shows "Standard group — its Schedule III head is fixed; create a sub-group with its own head instead." (`frontend/src/app/dashboard/finance/masters/page.tsx:408`). A new group's typed data survives a refresh through the shared form draft (`frontend/src/app/dashboard/finance/masters/page.tsx:279`).

### 2.5 Ledgers

The tab is titled "Ledgers (chart of accounts)" (`frontend/src/app/dashboard/finance/masters/page.tsx:576`). Ledgers are listed grouped by account group path and sorted by group order, then by code. A group heading row shows the group path, or "No group (legacy) — edit to assign one" for a ledger with no group (`frontend/src/app/dashboard/finance/masters/page.tsx:514`, `frontend/src/app/dashboard/finance/masters/page.tsx:692`).

- Filters: a Search box (code or name), a filter menu with "Group (incl. sub-groups)" and "Status" (default All), and the counter "<n> of <m> ledgers" (`frontend/src/app/dashboard/finance/masters/page.tsx:659`, `frontend/src/app/dashboard/finance/masters/page.tsx:666`, `frontend/src/app/dashboard/finance/masters/page.tsx:673`).
- Columns: Code, Name (with the sub-type in brackets), Type, Flags ("Posting" or "Header", "Control", "Cost centre req."), Status (`frontend/src/app/dashboard/finance/masters/page.tsx:679`, `frontend/src/app/dashboard/finance/masters/page.tsx:702`).
- Empty text: "No ledgers match the filters — clear the search or set Status to All." (`frontend/src/app/dashboard/finance/masters/page.tsx:684`).
- "+ New Ledger" needs `ledgers` Create; "Edit" needs `ledgers` Edit; "Delete" shows when the delete check passes and opens the confirm dialog "Delete this ledger?" with the text `Delete "<code> — <name>"? A ledger with postings can't be deleted — set it to inactive instead.` (`frontend/src/app/dashboard/finance/masters/page.tsx:464`, `frontend/src/app/dashboard/finance/masters/page.tsx:465`, `frontend/src/app/dashboard/finance/masters/page.tsx:578`, `frontend/src/app/dashboard/finance/masters/page.tsx:707`).

The ledger form (`frontend/src/app/dashboard/finance/masters/page.tsx:588`, `frontend/src/app/dashboard/finance/masters/page.tsx:623`, `frontend/src/app/dashboard/finance/masters/page.tsx:638`):

| Section / field | Notes |
|---|---|
| Group | Required searchable list of the group tree |
| Type (from group) | Read-only. Shows the group's nature as Asset, Liability, Capital / Equity, Income or Expense (`frontend/src/app/dashboard/finance/masters/page.tsx:55`) |
| Code, Name | Required. The code input stays editable when an existing ledger is opened |
| Sub-type | Optional free text |
| Status | Active or Inactive |
| Posting | "Yes — vouchers post here" or "No — header only" |
| Control account | "No" or "Yes — sum of a party sub-ledger" |
| Cost object (section shown only when the group nature is Income or Expense) | "Cost object required": "Auto — overheads need one" (offered only on create), "Yes — cost centre or order", "No"; "Default cost centre" (active cost centres only) |

The form carries the hint that opening balances are not typed on the ledger: "Opening balances are not typed here — they are posted once as an Opening Balance voucher from the Opening Balances tab, so they are dated and auditable." (`frontend/src/app/dashboard/finance/masters/page.tsx:617`). The ledger field `opening_balance` still exists in the API and table but nothing reads it (section 8).

Client-side validation on save: "Group, code and name are required — the group decides where this ledger shows in the Balance Sheet / P&L." (`frontend/src/app/dashboard/finance/masters/page.tsx:535`). For a ledger whose group is not a profit-and-loss group the form sends `default_cost_center_id: null`, and on edit also `cost_object_required: false` (`frontend/src/app/dashboard/finance/masters/page.tsx:543`, `frontend/src/app/dashboard/finance/masters/page.tsx:546`).

### 2.6 Ledger Settings (automatic postings)

The tab is titled "Ledger settings — automatic postings" and lists every ledger role (section 5): Role label, Current ledger (with a "Default" or "Changed" pill), Standard code, a searchable "Change to" list, and a "Reset to default" link on a changed role. A role whose resolved ledger cannot be found shows "Not found — pick a ledger" in red (`frontend/src/app/dashboard/finance/masters/page.tsx:754`, `frontend/src/app/dashboard/finance/masters/page.tsx:765`, `frontend/src/app/dashboard/finance/masters/page.tsx:773`, `frontend/src/app/dashboard/finance/masters/page.tsx:783`).

The information banner reads: "When the system posts on its own (a purchase invoice, a sales invoice, GST, round-off, closing stock), it needs to know which ledger plays each role. Defaults come from the standard chart; change one only if your chart uses a different ledger. Changing a role affects new postings only — past vouchers stay where they were posted." (`frontend/src/app/dashboard/finance/masters/page.tsx:756`).

A role without `ledger_settings` Edit sees the list read-only with the warning "You can see these, but changing them needs 'Edit' on Finance & Accounting › Ledger Settings. Ask an admin to tick it on your role in Organization › Role & Permissions." (`frontend/src/app/dashboard/finance/masters/page.tsx:761`). "Reset to default" sends the role with no ledger (`frontend/src/app/dashboard/finance/masters/page.tsx:783`).

### 2.7 Journals page: Day Book and Ledger Statement

The Journals page (`/dashboard/finance/ledger`) has the sub-tabs "Journal Vouchers", "Day Book", "Ledger Statement" and "Period Close" (`frontend/src/app/dashboard/finance/ledger/page.tsx:41`, `frontend/src/app/dashboard/finance/ledger/page.tsx:44`). Journal Vouchers is described in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) and Period Close in [period-close-and-fiscal.md](period-close-and-fiscal.md). The other two are read-only views of the ledger.

**Day Book** (`frontend/src/app/dashboard/finance/ledger/page.tsx:714`).

| Element | Behaviour | Source |
|---|---|---|
| Banner | "The Day Book lists every posted voucher in date order — the chronological record of all transactions, used to check that nothing was missed or entered twice." | `frontend/src/app/dashboard/finance/ledger/page.tsx:741` |
| Filters | From (default first day of the current month), To (default today), Voucher Type filter menu, button "Show" | `frontend/src/app/dashboard/finance/ledger/page.tsx:716`, `frontend/src/app/dashboard/finance/ledger/page.tsx:717`, `frontend/src/app/dashboard/finance/ledger/page.tsx:754` |
| Table | Date, Voucher No., Type, Particulars, Dr, Cr. A voucher is a heading row, its lines follow ("To " prefix on credit lines). A reversed voucher carries the pill "Reversed" | `frontend/src/app/dashboard/finance/ledger/page.tsx:760`, `frontend/src/app/dashboard/finance/ledger/page.tsx:794`, `frontend/src/app/dashboard/finance/ledger/page.tsx:782` |
| Totals | "Total — <n> voucher(s), value <amount>" with the sums of Dr and Cr | `frontend/src/app/dashboard/finance/ledger/page.tsx:805` |
| Empty | "No vouchers posted in this range." | `frontend/src/app/dashboard/finance/ledger/page.tsx:771` |
| Row action | Opens the voucher page | `frontend/src/app/dashboard/finance/ledger/page.tsx:774` |

The backend (`GET /accounts/reports/day-book`) needs View on `day_book`. It lists entries whose status is `posted` or `reversed`, dated from `from_date` to `to_date`, ordered by date then id, filtered by `voucher_type` when given, and limited to the records the caller's data scope allows. `to_date` defaults to today and `from_date` defaults to `to_date` (`backend/app/modules/accounts/routes/reports.py:37`, `backend/app/modules/accounts/routes/reports.py:42`, `backend/app/modules/accounts/reports.py:143`, `backend/app/modules/accounts/reports.py:146`, `backend/app/modules/accounts/reports.py:148`). Draft and discarded vouchers never appear because only `JE_LEDGER_STATUSES` are read (`backend/app/modules/accounts/models/journal_entry.py:12`).

**Ledger Statement** (`frontend/src/app/dashboard/finance/ledger/page.tsx:818`).

| Element | Behaviour | Source |
|---|---|---|
| Banner | "A ledger statement shows the opening balance, every posting in the period and the running balance. Dr balances are normal for assets and expenses; Cr for liabilities, capital and income." | `frontend/src/app/dashboard/finance/ledger/page.tsx:840` |
| Filters | Ledger (searchable, active ledgers, label "<code> — <name> (<group>)"), From (default start of the current Indian financial year, 1 April), To (default today), button "Show" | `frontend/src/app/dashboard/finance/ledger/page.tsx:836`, `frontend/src/app/dashboard/finance/ledger/page.tsx:820`, `frontend/src/components/finance/financeUi.tsx:56` |
| Cards | Opening, Total Dr, Total Cr, Closing. A balance prints as "<amount> Dr" or "<amount> Cr" | `frontend/src/app/dashboard/finance/ledger/page.tsx:51`, `frontend/src/app/dashboard/finance/ledger/page.tsx:853` |
| Table | Date, Voucher No., Type, Particulars, Dr, Cr, Balance, with an "Opening balance" row first and a totals row last | `frontend/src/app/dashboard/finance/ledger/page.tsx:865`, `frontend/src/app/dashboard/finance/ledger/page.tsx:885`, `frontend/src/app/dashboard/finance/ledger/page.tsx:904` |
| Empty | "Pick a ledger to see its statement." or "No postings to this ledger in the range." | `frontend/src/app/dashboard/finance/ledger/page.tsx:860` |

The backend (`GET /accounts/reports/gl-ledger`) is open to a user who can view any one of the tabs `ledger_statement`, `bank_book` or `financial_reports`; the 403 names the first tab (`backend/app/modules/accounts/routes/reports.py:26`, `backend/app/modules/accounts/routes/_common.py:71`). The opening balance is the sum of posted debits minus credits of all entries dated before `from_date`. Rows are the lines of entries with status `posted` or `reversed` in the range, ordered by date, entry id and line number, with a running balance (debit minus credit). The row description is the line remark, else the entry description. `from_date` defaults to the start of the financial year of `to_date`; a `from_date` after `to_date` gives "The 'from' date is after the 'to' date."; an unknown ledger gives "GL account not found." with status 404 (`backend/app/modules/accounts/reports.py:72`, `backend/app/modules/accounts/reports.py:77`, `backend/app/modules/accounts/reports.py:116`, `backend/app/modules/accounts/reports.py:119`, `backend/app/modules/accounts/reports.py:121`, `backend/app/modules/accounts/reports.py:127`, `backend/app/modules/accounts/reports.py:136`, `backend/app/modules/accounts/routes/reports.py:34`). The default date range calls the financial-year lookup, so the ledger statement can answer "No financial year covers <date>. ..." when years are defined but none covers the end date (the Day Book does not call it; it takes the dates as given) (`backend/app/modules/accounts/reports.py:75`). The statement is not filtered by data scope (the route passes no user) (`backend/app/modules/accounts/routes/reports.py:32`).

The Trial Balance, Statement of Profit & Loss and Balance Sheet use the same ledger totals; they are described in [statements-and-mis.md](statements-and-mis.md).

## 3. Data model

### 3.1 Account group (`account_groups`)

| Field | Meaning | Source |
|---|---|---|
| `code` | Unique, up to 20 characters | `backend/app/modules/accounts/models/account_group.py:58` |
| `name` | Up to 150 characters | `backend/app/modules/accounts/models/account_group.py:59` |
| `parent_id` | Parent group, empty for a primary group | `backend/app/modules/accounts/models/account_group.py:60` |
| `nature` | One of `asset`, `liability`, `equity`, `revenue`, `expense`; always equal to the parent's | `backend/app/modules/accounts/models/account_group.py:7`, `backend/app/modules/accounts/models/account_group.py:61` |
| `schedule_iii_head` | Key of a Schedule III line (section 3.3) | `backend/app/modules/accounts/models/account_group.py:62` |
| `affects_gross_profit` | Marks Trading-account groups (Sales, Purchases, Direct Expenses and Incomes) for the gross-profit subtotal | `backend/app/modules/accounts/models/account_group.py:50`, `backend/app/modules/accounts/models/account_group.py:63` |
| `sequence` | Sort order among siblings | `backend/app/modules/accounts/models/account_group.py:64` |
| `is_system` | Seeded group; can be renamed but not deleted or re-parented | `backend/app/modules/accounts/models/account_group.py:53`, `backend/app/modules/accounts/models/account_group.py:65` |

### 3.2 Ledger (`gl_accounts`)

| Field | Meaning | Source |
|---|---|---|
| `code` | Unique, up to 20 characters | `backend/app/modules/accounts/models/gl_account.py:23` |
| `name` | Up to 150 characters | `backend/app/modules/accounts/models/gl_account.py:24` |
| `account_type` | `asset`, `liability`, `equity`, `revenue` or `expense`. Always equals the group's nature | `backend/app/modules/accounts/models/gl_account.py:8`, `backend/app/modules/accounts/models/gl_account.py:16`, `backend/app/modules/accounts/models/gl_account.py:25` |
| `group_id` | Account group; nullable in the table for legacy rows, required by the API | `backend/app/modules/accounts/models/gl_account.py:26` |
| `account_sub_type` | Free text | `backend/app/modules/accounts/models/gl_account.py:27` |
| `currency` | Default "INR" | `backend/app/modules/accounts/models/gl_account.py:28` |
| `status` | Default `active`; the intended values are `active` and `inactive` | `backend/app/modules/accounts/models/gl_account.py:9`, `backend/app/modules/accounts/models/gl_account.py:29` |
| `opening_balance` | Legacy and informational only; never read by the ledger | `backend/app/modules/accounts/models/gl_account.py:30`, `backend/app/modules/accounts/models/gl_account.py:33` |
| `is_posting_account` | Only a posting ledger can receive journal lines; a header ledger never does | `backend/app/modules/accounts/models/gl_account.py:34`, `backend/app/modules/accounts/models/gl_account.py:37` |
| `is_control_account` | Control ledger of a party sub-ledger; a manual journal line on it must name the vendor or customer | `backend/app/modules/accounts/models/gl_account.py:38`, `backend/app/modules/accounts/models/gl_account.py:40` |
| `cost_object_required` | A manual journal, purchase invoice or expense payment line on this ledger must carry a cost centre or an internal order | `backend/app/modules/accounts/models/gl_account.py:41`, `backend/app/modules/accounts/models/gl_account.py:44` |
| `default_cost_center_id` | Filled in when a line on this ledger has no cost centre | `backend/app/modules/accounts/models/gl_account.py:45`, `backend/app/modules/accounts/models/gl_account.py:46` |

Money columns use the shared `Money` type (`backend/app/modules/accounts/models/gl_account.py:6`).

### 3.3 Schedule III heads

The head of a group decides the line of the Balance Sheet or Statement of Profit & Loss (Companies Act 2013, Schedule III, Division I). The allowed keys are fixed in code (`backend/app/modules/accounts/models/account_group.py:9`, `backend/app/modules/accounts/models/account_group.py:41`).

| Statement | Key and label | Source |
|---|---|---|
| Balance Sheet | `share_capital` Share Capital; `reserves_surplus` Reserves and Surplus; `long_term_borrowings` Long-term Borrowings; `long_term_provisions` Long-term Provisions; `short_term_borrowings` Short-term Borrowings; `trade_payables` Trade Payables; `other_current_liabilities` Other Current Liabilities; `short_term_provisions` Short-term Provisions; `ppe` Property, Plant and Equipment; `non_current_investments` Non-current Investments; `long_term_loans_advances` Long-term Loans and Advances; `current_investments` Current Investments; `inventories` Inventories; `trade_receivables` Trade Receivables; `cash_equivalents` Cash and Cash Equivalents; `short_term_loans_advances` Short-term Loans and Advances; `other_current_assets` Other Current Assets | `backend/app/modules/accounts/models/account_group.py:11` |
| Profit & Loss | `revenue_from_operations` Revenue from Operations; `other_income` Other Income; `cost_of_materials_consumed` Cost of Materials Consumed; `changes_in_inventories` Changes in Inventories; `employee_benefits` Employee Benefits Expense; `finance_costs` Finance Costs; `depreciation` Depreciation and Amortisation Expense; `other_expenses` Other Expenses; `tax_expense` Tax Expense | `backend/app/modules/accounts/models/account_group.py:30` |

A ledger with no group falls back to a head by its type: asset to `other_current_assets`, liability to `other_current_liabilities`, equity to `reserves_surplus`, revenue to `other_income`, expense to `other_expenses` (`backend/app/modules/accounts/reports.py:58`).

### 3.4 Ledger role mapping (`account_determinations`)

One row per role: `role` (unique, up to 40 characters) and `gl_account_id` (empty means "use the default code") (`backend/app/modules/accounts/models/settings.py:69`, `backend/app/modules/accounts/models/settings.py:77`, `backend/app/modules/accounts/models/settings.py:78`).

### 3.5 Monthly balance cache (`gl_balances`)

One row per (ledger, accounting period "YYYY-MM"): `opening_balance`, `total_debits`, `total_credits`, `closing_balance` and `is_locked`. The pair (ledger, period) is unique (`backend/app/modules/accounts/models/gl_balance.py:16`, `backend/app/modules/accounts/models/gl_balance.py:17`, `backend/app/modules/accounts/models/gl_balance.py:23`, `backend/app/modules/accounts/models/gl_balance.py:29`). The model describes it as a materialised cache, recomputed from journal lines and never hand-edited (`backend/app/modules/accounts/models/gl_balance.py:10`). The rules for how it is kept and rebuilt are in section 7.

### 3.6 Audit of master changes

The ledger, account group and ledger role tables are registered for automatic ORM-level audit: every insert, update and delete through the ORM writes an `audit_logs` row, updates store only the changed fields, deletes store a full snapshot (`backend/app/core/audit_registry.py:564`, `backend/app/core/audit_registry.py:566`, `backend/app/core/audit_registry.py:568`, `backend/app/core/audit.py:1`). In addition the account group and ledger setting routes write their own summary audit rows (section 4).

## 4. Routes

All routes are under `/api/v1` (the Accounts routers are included with that prefix from `backend/app/main.py:805` onward). The generated route list is [Accounts API](../../03-reference/api/accounts.md).

### 4.1 Ledgers (`/accounts/gl-accounts`)

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/accounts/gl-accounts` | App access `accounts` (any role that can view at least one Finance tab) | List ledgers, filter `account_type`, `status`, `search` (code or name, case-insensitive), ordered by code. No paging | `backend/app/modules/accounts/routes/gl_accounts.py:75`, `backend/app/modules/accounts/routes/gl_accounts.py:81`, `backend/app/modules/accounts/routes/gl_accounts.py:92` |
| GET `/accounts/gl-accounts/{id}/balance` | App access `accounts` | Cached balance of one ledger for `period` (YYYY-MM, default the current month). Returns zeros and `is_locked` false when no cache row exists. 404 "GL account not found" for an unknown ledger | `backend/app/modules/accounts/routes/gl_accounts.py:97`, `backend/app/modules/accounts/routes/gl_accounts.py:104`, `backend/app/modules/accounts/routes/gl_accounts.py:109` |
| POST `/accounts/gl-accounts` | `accounts:ledgers:create` | Create a ledger (status 201) | `backend/app/modules/accounts/routes/gl_accounts.py:116` |
| PATCH `/accounts/gl-accounts/{id}` | `accounts:ledgers:edit` | Update a ledger | `backend/app/modules/accounts/routes/gl_accounts.py:135` |
| DELETE `/accounts/gl-accounts/{id}` | `accounts:ledgers:view` plus `accounts:ledgers:delete` (checked inside) | Delete a ledger | `backend/app/modules/accounts/routes/gl_accounts.py:168`, `backend/app/modules/accounts/routes/gl_accounts.py:177` |

The list route is deliberately open to every Finance user because pickers on many Finance tabs read it; writes are gated per tab (`backend/app/modules/accounts/routes/gl_accounts.py:73`).

### 4.2 Account groups, ledger settings, setup, GST rates, opening balances and maintenance (`/accounts/...`)

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/accounts/setup` | App access `accounts` | Current financial year, all years, company GSTIN and state, state-code table, Schedule III heads and `warnings` | `backend/app/modules/accounts/routes/account_setup.py:31` |
| GET `/accounts/account-groups` | App access `accounts` | List groups ordered by sequence then name, with `parent_name`, `schedule_iii_label` and `ledger_count` | `backend/app/modules/accounts/routes/account_setup.py:70` |
| POST `/accounts/account-groups` | `accounts:account_groups:create` | Create a sub-group (status 201) | `backend/app/modules/accounts/routes/account_setup.py:77` |
| PATCH `/accounts/account-groups/{id}` | `accounts:account_groups:edit` | Rename, re-sequence or (custom groups only) change the head | `backend/app/modules/accounts/routes/account_setup.py:100` |
| DELETE `/accounts/account-groups/{id}` | `accounts:account_groups:view` plus `accounts:account_groups:delete` (checked inside) | Delete a custom, empty group | `backend/app/modules/accounts/routes/account_setup.py:121`, `backend/app/modules/accounts/routes/account_setup.py:126` |
| GET `/accounts/ledger-settings` | `accounts:ledger_settings:view` | The role table with the resolved ledger | `backend/app/modules/accounts/routes/account_setup.py:154` |
| PUT `/accounts/ledger-settings` | `accounts:ledger_settings:edit` | Point one role at a ledger, or reset it (null) | `backend/app/modules/accounts/routes/account_setup.py:159` |
| GET, POST, PATCH `/accounts/gst-rates` | App access (GET); `accounts:gst_rates:create` (POST); `accounts:gst_rates:edit` (PATCH) | GST rate master. See [gst-and-tax.md](gst-and-tax.md) | `backend/app/modules/accounts/routes/account_setup.py:182`, `backend/app/modules/accounts/routes/account_setup.py:187`, `backend/app/modules/accounts/routes/account_setup.py:201` |
| POST `/accounts/opening-balances` | `accounts:opening_balances:edit` | Post the Opening Balance voucher. See [period-close-and-fiscal.md](period-close-and-fiscal.md) | `backend/app/modules/accounts/routes/account_setup.py:216` |
| POST `/accounts/maintenance/rebuild-balances` | App access `accounts`, then admin role | Rebuild the balance cache | `backend/app/modules/accounts/routes/account_setup.py:230` |

### 4.3 Create and update rules for ledgers

`POST /accounts/gl-accounts` runs in this order (`backend/app/modules/accounts/routes/gl_accounts.py:116`):

1. The group decides the type. `_apply_group` loads the group and overwrites `account_type` with the group's nature, so the two can never disagree (`backend/app/modules/accounts/routes/gl_accounts.py:27`, `backend/app/modules/accounts/routes/gl_accounts.py:29`). A group id that does not exist gives "Account group not found." (`backend/app/modules/accounts/routes/gl_accounts.py:33`). A missing group gives "Pick the account group this ledger belongs to — it decides where the ledger shows in the Balance Sheet / P&L." (`backend/app/modules/accounts/routes/gl_accounts.py:36`, `backend/app/modules/accounts/routes/gl_accounts.py:124`).
2. A type outside the five allowed gives "Invalid account_type '<value>'" (`backend/app/modules/accounts/routes/gl_accounts.py:37`, `backend/app/modules/accounts/routes/gl_accounts.py:38`).
3. A duplicate code gives status 409 "GL account code '<code>' already exists" (`backend/app/modules/accounts/routes/gl_accounts.py:125`).
4. The cost-object rules are applied (section 4.4).
5. The row is saved and returned with the group name.

`PATCH /accounts/gl-accounts/{id}` applies the same group and cost-object rules to the fields sent, and then three guards for a ledger that already has journal lines (`backend/app/modules/accounts/routes/gl_accounts.py:135`):

- The type cannot change: "'<name>' already has postings, so it can't move from <old> to <new> — that would silently restate past statements. Create a new ledger and transfer the balance with a journal." (status 409) (`backend/app/modules/accounts/routes/gl_accounts.py:147`).
- The Posting and Control flags cannot change: "'<code> — <name>' already has postings, so its <posting/group or party control> setting can't change — a group ledger can't hold a balance, and a control ledger's balance must equal its party ledgers. Create a new ledger with the setting you need and move the balance across with a journal." (status 409) (`backend/app/modules/accounts/routes/gl_accounts.py:150`).
- A changed code that is already used by another ledger gives "GL account code '<code>' already exists" (status 409) (`backend/app/modules/accounts/routes/gl_accounts.py:158`).

The code, name, sub-type, currency and status may change at any time, including after postings. The status value is not validated against the allowed list (section 8). Setting a ledger to `inactive` stops new postings (the engine refuses an inactive ledger) but keeps its history.

`DELETE /accounts/gl-accounts/{id}` (`backend/app/modules/accounts/routes/gl_accounts.py:168`):

1. 404 "GL account not found" if unknown.
2. The company delete rule: the user needs Delete on the Ledgers tab, and may delete only a record they created; a record with no creator column can be deleted by anyone holding Delete (`backend/app/modules/accounts/routes/gl_accounts.py:177`, `backend/app/core/permissions.py:139`). A ledger has no creator column, so any holder of Delete passes. Admins pass the delete check regardless (`backend/app/core/permissions.py:144`).
3. A ledger with any journal line gives status 409 "'<name>' has postings, so it can't be deleted — set it to inactive instead." (`backend/app/modules/accounts/routes/gl_accounts.py:185`).
4. A ledger referenced by a ledger role mapping, a bank account, a vendor reconciliation ledger, an internal order, a cost centre or a customer reconciliation ledger gives status 409 "Cannot delete — this GL account is referenced elsewhere. Set it to inactive instead." (`backend/app/modules/accounts/routes/gl_accounts.py:187`, `backend/app/modules/accounts/routes/gl_accounts.py:196`).
5. Otherwise the row is deleted. The audit trail keeps a full snapshot (section 3.6).

### 4.4 Cost-object rules on a ledger

`_apply_cost_object` runs on create and update (`backend/app/modules/accounts/routes/gl_accounts.py:45`):

- On create, a `cost_object_required` of null is decided from the group: true when the ledger is an expense ledger whose group has the head `other_expenses` or `employee_benefits`, the ledger is a posting account and not a control account; otherwise false (`backend/app/modules/accounts/routes/gl_accounts.py:42`, `backend/app/modules/accounts/routes/gl_accounts.py:52`, `backend/app/modules/accounts/routes/gl_accounts.py:56`). On update, a null value is ignored (`backend/app/modules/accounts/routes/gl_accounts.py:53`).
- A true value on a balance-sheet ledger gives "Only a P&L ledger (income or expense) can require a cost centre — untick 'Cost object required' for a balance-sheet ledger." (`backend/app/modules/accounts/routes/gl_accounts.py:60`).
- A default cost centre that does not exist gives "The default cost centre doesn't exist — pick it again from the list." (`backend/app/modules/accounts/routes/gl_accounts.py:65`). One that is not active gives "Cost centre '<code> — <name>' is <status> — pick an active one as the ledger's default." (`backend/app/modules/accounts/routes/gl_accounts.py:67`). One set on a balance-sheet ledger gives "Only a P&L ledger (income or expense) can have a default cost centre." (`backend/app/modules/accounts/routes/gl_accounts.py:69`).

The enforcement at posting time is described in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) (cost-object rules) and in [controlling-and-cost-centers.md](controlling-and-cost-centers.md).

### 4.5 Account group rules

`POST /accounts/account-groups` (`backend/app/modules/accounts/routes/account_setup.py:77`):

1. A parent that does not exist gives "Parent group not found — every new group sits under an existing one." (status 400) (`backend/app/modules/accounts/routes/account_setup.py:84`).
2. A code already used gives "Group code '<code>' already exists." (status 409). The code is trimmed first (`backend/app/modules/accounts/routes/account_setup.py:85`).
3. The head is the one sent, else the parent's. An unknown head gives "Unknown Schedule III head '<head>'." (`backend/app/modules/accounts/routes/account_setup.py:87`, `backend/app/modules/accounts/routes/account_setup.py:89`).
4. The group inherits the parent's nature, takes the parent's `affects_gross_profit` unless a value is sent, and is never a system group (`backend/app/modules/accounts/routes/account_setup.py:90`).
5. A summary audit row "<user> created account group '<name>' under '<parent>'." is written (`backend/app/modules/accounts/routes/account_setup.py:94`).

`PATCH /accounts/account-groups/{id}` accepts `name`, `schedule_iii_head` and `sequence` only. Parent, nature and code cannot be changed (`backend/app/modules/accounts/schemas/settings.py:14`). An unknown head gives "Unknown Schedule III head '<head>'."; a head change on a system group gives "A standard group's Schedule III head is fixed — create a sub-group with its own head instead." (status 400) (`backend/app/modules/accounts/routes/account_setup.py:107`, `backend/app/modules/accounts/routes/account_setup.py:111`). An audit row "<user> updated account group '<name>'." is written (`backend/app/modules/accounts/routes/account_setup.py:114`).

`DELETE /accounts/account-groups/{id}` checks, in order: the group exists (404 "Account group not found"); the company delete rule (Delete on the tab and own record; a group has no creator column); a system group gives "Standard groups can't be deleted — reports depend on them." (status 400); a group with ledgers or sub-groups gives "'<name>' still has ledgers or sub-groups — move them first." (status 409). Otherwise it deletes and writes an audit row (`backend/app/modules/accounts/routes/account_setup.py:125`, `backend/app/modules/accounts/routes/account_setup.py:126`, `backend/app/modules/accounts/routes/account_setup.py:128`, `backend/app/modules/accounts/routes/account_setup.py:130`, `backend/app/modules/accounts/routes/account_setup.py:132`).

### 4.6 Ledger role routes

`GET /accounts/ledger-settings` returns one row per role in the order of the role table: `role`, `label`, `default_code`, the resolved ledger id, code and name, and `is_default` (true when no explicit ledger is stored). The resolved ledger is the stored one, else the ledger whose code equals the default code (`backend/app/modules/accounts/routes/account_setup.py:139`, `backend/app/modules/accounts/routes/account_setup.py:146`, `backend/app/modules/accounts/routes/account_setup.py:147`).

`PUT /accounts/ledger-settings` takes `role` and `gl_account_id` (`backend/app/modules/accounts/schemas/settings.py:37`). An unknown role gives "Unknown ledger role '<role>'." (status 400). A ledger id that is missing, not active or not a posting ledger gives "Pick an active posting ledger." (status 400). A null ledger id stores null, which resets the role to its default. The route creates the role row when it does not exist and writes the audit row "<user> set ledger for '<label>'." (`backend/app/modules/accounts/routes/account_setup.py:162`, `backend/app/modules/accounts/routes/account_setup.py:164`, `backend/app/modules/accounts/routes/account_setup.py:166`, `backend/app/modules/accounts/routes/account_setup.py:168`, `backend/app/modules/accounts/routes/account_setup.py:173`).

## 5. Ledger roles (automatic account determination)

Posting code never hard-codes a ledger code. It asks for a role, for example `cgst_input`, and `ledger_for` resolves it (`backend/app/modules/accounts/models/settings.py:8`, `backend/app/modules/accounts/services/ledgers.py:8`).

### 5.1 Resolution

`ledger_for(db, role)` (`backend/app/modules/accounts/services/ledgers.py:8`):

1. An unknown role raises "Unknown ledger role '<role>'." (`backend/app/modules/accounts/services/ledgers.py:12`).
2. The stored ledger of the role is used when it exists.
3. Otherwise the ledger whose code equals the default code is used.
4. If neither exists it raises "No ledger is set for '<label>' and the default code <code> doesn't exist. Pick one under Finance > Masters > Ledger Settings." (`backend/app/modules/accounts/services/ledgers.py:21`).
5. If the ledger found is not active it raises "The ledger set for '<label>' (<code> — <name>) is inactive. Re-activate it or pick another under Finance > Masters > Ledger Settings." (`backend/app/modules/accounts/services/ledgers.py:25`).

`ledger_id_for` returns the id only (`backend/app/modules/accounts/services/ledgers.py:33`). These messages are raised as `ValueError`, which the Accounts routes turn into status 400 with the message as the detail (`backend/app/modules/accounts/routes/_common.py:24`). The check does not test the posting or control flags of the resolved ledger; only the `PUT` route does that when the role is set (section 4.6).

### 5.2 Role table

The role table is fixed in code. The default code is used until Finance picks another ledger. Whether the live database holds those codes is not stated here (see Open questions).

| Role | Default code | Label | Source |
|---|---|---|---|
| `ap_control` | 2010 | Sundry Creditors control (Accounts Payable) | `backend/app/modules/accounts/models/settings.py:13` |
| `ar_control` | 1130 | Sundry Debtors control (Accounts Receivable) | `backend/app/modules/accounts/models/settings.py:14` |
| `cgst_input` | 1151 | CGST Input Credit | `backend/app/modules/accounts/models/settings.py:15` |
| `sgst_input` | 1152 | SGST Input Credit | `backend/app/modules/accounts/models/settings.py:16` |
| `igst_input` | 1153 | IGST Input Credit | `backend/app/modules/accounts/models/settings.py:17` |
| `cgst_output` | 2021 | CGST Output | `backend/app/modules/accounts/models/settings.py:18` |
| `sgst_output` | 2022 | SGST Output | `backend/app/modules/accounts/models/settings.py:19` |
| `igst_output` | 2023 | IGST Output | `backend/app/modules/accounts/models/settings.py:20` |
| `rcm_payable` | 2024 | GST Payable under Reverse Charge | `backend/app/modules/accounts/models/settings.py:21` |
| `round_off` | 5800 | Round Off | `backend/app/modules/accounts/models/settings.py:22` |
| `purchase_default` | 5001 | Purchases (default purchase ledger) | `backend/app/modules/accounts/models/settings.py:23` |
| `sales_default` | 4000 | Sales (default sales ledger) | `backend/app/modules/accounts/models/settings.py:24` |
| `stock_in_hand` | 1140 | Closing Stock (Balance Sheet — Stock-in-Hand) | `backend/app/modules/accounts/models/settings.py:25` |
| `stock_change` | 5050 | Changes in Inventories (P&L — opening/closing stock) | `backend/app/modules/accounts/models/settings.py:26` |
| `wip_in_hand` | 1141 | Work-in-Progress (Balance Sheet — open production orders at period end) | `backend/app/modules/accounts/models/settings.py:27` |
| `retained_earnings` | 3010 | Retained Earnings (year-end P&L transfer) | `backend/app/modules/accounts/models/settings.py:28` |
| `depreciation_expense` | 5400 | Depreciation expense | `backend/app/modules/accounts/models/settings.py:29` |
| `accumulated_depreciation` | 1030 | Accumulated Depreciation | `backend/app/modules/accounts/models/settings.py:30` |
| `asset_disposal_gain` | 4120 | Profit on Sale of Fixed Assets | `backend/app/modules/accounts/models/settings.py:31` |
| `asset_disposal_loss` | 5610 | Loss on Sale of Fixed Assets | `backend/app/modules/accounts/models/settings.py:32` |
| `customer_advance` | 2080 | Advances from Customers (Other Current Liabilities) | `backend/app/modules/accounts/models/settings.py:35` |
| `supplier_advance` | 1170 | Advances to Suppliers (Short-term Loans and Advances) | `backend/app/modules/accounts/models/settings.py:36` |
| `ld_recovered_by_customer` | 5620 | Liquidated Damages deducted by customers | `backend/app/modules/accounts/models/settings.py:38` |
| `penalty_by_customer` | 5621 | Penalties deducted by customers | `backend/app/modules/accounts/models/settings.py:39` |
| `bank_charges` | 5510 | Bank Charges | `backend/app/modules/accounts/models/settings.py:40` |
| `write_off_small_differences` | 5630 | Short payments & small differences written off | `backend/app/modules/accounts/models/settings.py:41` |
| `ld_recovered_from_vendor` | 4130 | LD / penalties recovered from vendors | `backend/app/modules/accounts/models/settings.py:42` |
| `discount_received` | 4140 | Cash discount received | `backend/app/modules/accounts/models/settings.py:43` |
| `discount_allowed` | 5640 | Cash discount allowed to customers | `backend/app/modules/accounts/models/settings.py:44` |
| `cwip` | 1040 | Capital Work-in-Progress (assets under construction) | `backend/app/modules/accounts/models/settings.py:46` |
| `asset_sale_clearing` | 1190 | Asset Sale Clearing (sale value until the buyer's invoice is posted) | `backend/app/modules/accounts/models/settings.py:47` |
| `fx_gain` | 4150 | Foreign exchange gain — realised | `backend/app/modules/accounts/models/settings.py:48` |
| `fx_loss` | 5650 | Foreign exchange loss — realised | `backend/app/modules/accounts/models/settings.py:49` |
| `fx_unrealised_gain` | 4151 | Foreign exchange gain — unrealised (month-end revaluation) | `backend/app/modules/accounts/models/settings.py:50` |
| `fx_unrealised_loss` | 5651 | Foreign exchange loss — unrealised (month-end revaluation) | `backend/app/modules/accounts/models/settings.py:51` |
| `bank_interest_income` | 4110 | Interest received from the bank (statement credits) | `backend/app/modules/accounts/models/settings.py:53` |
| `margin_money` | 1185 | Margin Money with Banks (BG / LC lien) | `backend/app/modules/accounts/models/settings.py:54` |
| `emd_security_deposit` | 1186 | EMD & Security Deposits with customers | `backend/app/modules/accounts/models/settings.py:55` |
| `bg_commission` | 5515 | Bank guarantee / LC commission | `backend/app/modules/accounts/models/settings.py:56` |
| `bg_invocation_loss` | 5660 | Bank guarantees invoked / EMD forfeited | `backend/app/modules/accounts/models/settings.py:57` |
| `employee_reimbursement_payable` | 2085 | Employee reimbursements payable (approved expense claims) | `backend/app/modules/accounts/models/settings.py:60` |
| `staff_travel_expense` | 5250 | Travelling expenses — staff (travel, lodging) | `backend/app/modules/accounts/models/settings.py:61` |
| `staff_conveyance_expense` | 5251 | Local conveyance & fuel — staff | `backend/app/modules/accounts/models/settings.py:62` |
| `staff_meals_expense` | 5252 | Staff welfare — meals on duty | `backend/app/modules/accounts/models/settings.py:63` |
| `staff_telephone_expense` | 5253 | Telephone & internet — staff | `backend/app/modules/accounts/models/settings.py:64` |
| `staff_other_expense` | 5254 | Miscellaneous staff expenses | `backend/app/modules/accounts/models/settings.py:65` |

Notes on use, all read from the code:

- The role rows are created empty by migration (`gl_account_id` null) for every role that existed when the migration ran (`backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:395`). Roles added later have no row until someone changes them; the resolver does not need a row (`backend/app/modules/accounts/services/ledgers.py:14`).
- The family comments in the table mark which module posts to each role: the down payments (`customer_advance`, `supplier_advance`) are party-tagged control ledgers kept apart from AR and AP so Schedule III shows them under their own heads; the payment differences, asset accounting and foreign currency, treasury (bank statement and guarantee register) and HR expense-claim roles are posted by their own modules (`backend/app/modules/accounts/models/settings.py:33`, `backend/app/modules/accounts/models/settings.py:37`, `backend/app/modules/accounts/models/settings.py:45`, `backend/app/modules/accounts/models/settings.py:52`, `backend/app/modules/accounts/models/settings.py:58`). The detailed posting patterns are in [payments-and-payment-runs.md](payments-and-payment-runs.md), [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md), [foreign-exchange.md](foreign-exchange.md), [banking-and-reconciliation.md](banking-and-reconciliation.md), [costing-and-inventory-accounting.md](costing-and-inventory-accounting.md) and [gst-and-tax.md](gst-and-tax.md).
- The helper that builds GST lines asks for the roles `cgst_input`, `sgst_input`, `igst_input`, `cgst_output`, `sgst_output` and `igst_output` by name (`backend/app/modules/accounts/service.py:459`, `backend/app/modules/accounts/service.py:464`). The round-off helper asks for `round_off` (`backend/app/modules/accounts/service.py:476`). The year-end close asks for `retained_earnings` (`backend/app/modules/accounts/services/closing.py:82`). The opening balance voucher asks for `ap_control` and `ar_control` when a party has no ledger of its own (`backend/app/modules/accounts/services/opening.py:54`, `backend/app/modules/accounts/services/opening.py:55`).
- A vendor or customer with its own reconciliation ledger overrides `ap_control` or `ar_control` for its bills (`backend/app/modules/accounts/service.py:886`, `backend/app/modules/accounts/service.py:1087`).

## 6. Setup warnings from `GET /accounts/setup`

The response carries `warnings`, a list of texts shown on the Company & FY tab (`backend/app/modules/accounts/routes/account_setup.py:35`).

| Warning | Condition | Source |
|---|---|---|
| "No financial years are set up, so the statutory April–March year (<code>) is assumed. Add them under Company Info > Financial Years." | No financial year is defined (the derived year is in use) | `backend/app/modules/accounts/routes/account_setup.py:43`, `backend/app/modules/accounts/routes/account_setup.py:44` |
| The text of the `ValueError` from the year lookup, for example "No financial year covers <date>. Ask an admin to add it under Company Info > Financial Years before posting on that date." | Financial years exist but none covers today | `backend/app/modules/accounts/routes/account_setup.py:45`, `backend/app/modules/accounts/routes/account_setup.py:47`, `backend/app/modules/accounts/services/fiscal.py:51` |
| "The company GSTIN isn't set, so CGST/SGST vs IGST can't be worked out on invoices. Enter it under Company Info > Legal & Tax." | The company GST profile has no state | `backend/app/modules/accounts/routes/account_setup.py:49`, `backend/app/modules/accounts/routes/account_setup.py:50` |

The response also returns each defined year as code, dates, lowercase status, lock date and `is_defined` true, the current year (with `is_defined` false when the year is derived), and the GST state-code table (`backend/app/modules/accounts/routes/account_setup.py:36`, `backend/app/modules/accounts/routes/account_setup.py:41`, `backend/app/modules/accounts/routes/account_setup.py:54`).

## 7. Balances: the cache and the live totals

Two views of the same data exist (`backend/app/modules/accounts/services/balances.py:3`).

**The cache (`gl_balances`).** Every posting updates the cache in the same transaction: `apply_to_gl_balances` locks the (ledger, period) row, or creates it with the previous period's closing balance as opening, adds the debit and credit totals and recomputes the closing balance. A back-dated posting adds its net amount to the opening and closing balance of every later period row that already exists for that ledger (`backend/app/modules/accounts/services/balances.py:23`, `backend/app/modules/accounts/services/balances.py:26`, `backend/app/modules/accounts/services/balances.py:32`, `backend/app/modules/accounts/services/balances.py:37`, `backend/app/modules/accounts/services/balances.py:42`). The engine calls it for every ledger of a posted journal (`backend/app/modules/accounts/service.py:190`). All balances are stored as debit minus credit; credit-nature accounts flip the sign for display (`backend/app/modules/accounts/services/balances.py:12`). The cache is read only by `GET /accounts/gl-accounts/{id}/balance` and by the period lock flags (section 6 of [period-close-and-fiscal.md](period-close-and-fiscal.md)).

**The live totals.** `account_totals` sums posted and reversed journal lines directly, by posting date, optionally from a start date, for chosen ledgers and excluding chosen posting types. The Trial Balance, Statement of Profit & Loss and Balance Sheet use it, and the ledger statement uses it for its opening balance only (its rows come from a direct query of journal lines). The Day Book reads journal entries directly. None of these reads the cache, so a cache fault cannot misstate a statement (`backend/app/modules/accounts/services/balances.py:6`, `backend/app/modules/accounts/services/balances.py:79`, `backend/app/modules/accounts/services/balances.py:91`, `backend/app/modules/accounts/reports.py:90`, `backend/app/modules/accounts/reports.py:121`, `backend/app/modules/accounts/reports.py:124`, `backend/app/modules/accounts/reports.py:146`). `account_balance` returns one ledger's debit-minus-credit as of a date, and `party_balance` the same for a vendor or customer across tagged lines (`backend/app/modules/accounts/services/balances.py:104`, `backend/app/modules/accounts/services/balances.py:110`).

**Rebuild.** `POST /accounts/maintenance/rebuild-balances` recomputes every cache row from the journal lines of status `posted` or `reversed`, restores the lock flag from the closed periods and returns the number of rows written. It is a repair tool, not a routine step. The route is open to any user with app access to `accounts` but refuses anyone whose role is not `admin` with "Only an admin can rebuild ledger balances." (status 403), and writes the audit row "<user> rebuilt <n> ledger balance rows from journal lines." (`backend/app/modules/accounts/services/balances.py:49`, `backend/app/modules/accounts/services/balances.py:52`, `backend/app/modules/accounts/services/balances.py:63`, `backend/app/modules/accounts/routes/account_setup.py:230`, `backend/app/modules/accounts/routes/account_setup.py:234`, `backend/app/modules/accounts/routes/account_setup.py:237`). The frontend defines the client method `rebuildBalances` but no page calls it (`frontend/src/lib/api.ts:2707`); the route is reachable through the API only.

## 8. Who can do what

Permission keys follow the pattern `module:tab:action`; the module key is `accounts` (Finance & Accounting) (`backend/app/core/permission_registry.py:248`). The role matrix, data scope and the audit are described in [finance-settings-and-access.md](finance-settings-and-access.md).

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See any Finance picker data (ledger list, group list, GST rate list, setup, ledger balance) | App access `accounts` (View on at least one Finance tab) | None (shared master data) | `backend/app/modules/accounts/routes/gl_accounts.py:75`, `backend/app/modules/accounts/routes/account_setup.py:31`, `backend/app/modules/accounts/routes/account_setup.py:70` |
| Open the Company & FY tab | `accounts:company_fy:view` | None | `backend/app/core/permission_registry.py:250` |
| Create, edit, delete an account group | `accounts:account_groups:create`, `:edit`, `:delete` | None; delete is own-record rule | `backend/app/core/permission_registry.py:251`, `backend/app/modules/accounts/routes/account_setup.py:79`, `backend/app/modules/accounts/routes/account_setup.py:102`, `backend/app/modules/accounts/routes/account_setup.py:126` |
| Create, edit, delete a ledger | `accounts:ledgers:create`, `:edit`, `:delete` | None | `backend/app/core/permission_registry.py:252`, `backend/app/modules/accounts/routes/gl_accounts.py:120`, `backend/app/modules/accounts/routes/gl_accounts.py:140`, `backend/app/modules/accounts/routes/gl_accounts.py:177` |
| Ledger export and import actions | `accounts:ledgers:export`, `accounts:ledgers:import` exist on the tab | None | `backend/app/core/permission_registry.py:252` (no route or screen uses them; section 11) |
| See and change ledger roles | `accounts:ledger_settings:view`, `:edit` | None | `backend/app/core/permission_registry.py:253`, `backend/app/modules/accounts/routes/account_setup.py:155`, `backend/app/modules/accounts/routes/account_setup.py:161` |
| Open the Day Book | `accounts:day_book:view` | The caller's Finance data scope on journal entries (owner column `created_by_id`) | `backend/app/modules/accounts/routes/reports.py:40`, `backend/app/modules/accounts/reports.py:148`, `backend/app/modules/accounts/access.py:92` |
| Open a ledger statement | View on any one of `ledger_statement`, `bank_book`, `financial_reports` | Not scoped | `backend/app/modules/accounts/routes/reports.py:29` |
| Rebuild the balance cache | App access plus the `admin` role | None | `backend/app/modules/accounts/routes/account_setup.py:234` |

A role that sets no data scope for a module gets the application default scope, and an admin sees everything (`backend/app/core/data_scope.py:16`). The Finance journal records register `created_by_id` as the owner column; an approver sees what they are an approver on (`backend/app/modules/accounts/access.py:92`, `backend/app/core/data_scope.py:7`).

## 9. Approvals and notifications

There is no approval workflow on account groups, ledgers or ledger roles. A change takes effect when saved. Audit rows are written automatically for the three tables (section 3.6), and by the group and ledger-setting routes (section 4). The notification events of Finance are listed in [notification-events](../../03-reference/notification-events.md); none is raised by the chart-of-accounts routes (`backend/app/core/events/accounts.py:16`).

## 10. Numbering

| Item | Format | Source |
|---|---|---|
| Ledger code | Typed by the user, unique, up to 20 characters; the seeded chart uses four-digit codes | `backend/app/modules/accounts/models/gl_account.py:23`, `backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py:23` |
| Account group code | Typed by the user, unique, up to 20 characters; the seeded groups use the pattern "G-<abbreviation>" | `backend/app/modules/accounts/models/account_group.py:58`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:34` |
| Voucher numbers | Separate series per voucher type and financial year, see [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) | `backend/app/modules/accounts/services/fiscal.py:95` |

## 11. Seeded chart of accounts

The code seeds a starter chart by migration. This section lists what the migrations create; it does not state what the live database holds.

**Account groups.** Migration `a8c3e5f7b9d1` inserts the groups below, all as system groups, and skips a code that already exists (`backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:33`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:365`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:371`). Columns: code, name, parent, nature, Schedule III head, affects gross profit, sequence.

| Code | Name | Parent | Nature | Head | Gross profit | Seq |
|---|---|---|---|---|---|---|
| G-CAP | Capital Account | none | equity | share_capital | No | 10 |
| G-RES | Reserves & Surplus | G-CAP | equity | reserves_surplus | No | 11 |
| G-LOAN | Loans (Liability) | none | liability | long_term_borrowings | No | 20 |
| G-LTL | Long-term Borrowings | G-LOAN | liability | long_term_borrowings | No | 21 |
| G-STL | Short-term Borrowings & Bank OD | G-LOAN | liability | short_term_borrowings | No | 22 |
| G-CL | Current Liabilities | none | liability | other_current_liabilities | No | 30 |
| G-SCR | Sundry Creditors | G-CL | liability | trade_payables | No | 31 |
| G-DT | Duties & Taxes | G-CL | liability | other_current_liabilities | No | 32 |
| G-PROV | Provisions | G-CL | liability | short_term_provisions | No | 33 |
| G-SUSP | Suspense A/c | none | liability | other_current_liabilities | No | 39 |
| G-FA | Fixed Assets | none | asset | ppe | No | 40 |
| G-INV | Investments | none | asset | non_current_investments | No | 45 |
| G-CA | Current Assets | none | asset | other_current_assets | No | 50 |
| G-STK | Stock-in-Hand | G-CA | asset | inventories | No | 51 |
| G-SDR | Sundry Debtors | G-CA | asset | trade_receivables | No | 52 |
| G-BANK | Bank Accounts | G-CA | asset | cash_equivalents | No | 53 |
| G-CASH | Cash-in-Hand | G-CA | asset | cash_equivalents | No | 54 |
| G-LA | Loans & Advances (Asset) | G-CA | asset | short_term_loans_advances | No | 55 |
| G-DEP | Deposits (Asset) | G-CA | asset | other_current_assets | No | 56 |
| G-TAXA | GST Input Credit | G-CA | asset | other_current_assets | No | 57 |
| G-SAL | Sales Accounts | none | revenue | revenue_from_operations | Yes | 60 |
| G-DI | Direct Incomes | none | revenue | revenue_from_operations | Yes | 61 |
| G-II | Indirect Incomes | none | revenue | other_income | No | 62 |
| G-PUR | Purchase Accounts | none | expense | cost_of_materials_consumed | Yes | 70 |
| G-CHINV | Stock Adjustment (Opening/Closing) | none | expense | changes_in_inventories | Yes | 71 |
| G-DE | Direct Expenses | none | expense | other_expenses | Yes | 72 |
| G-IE | Indirect Expenses | none | expense | other_expenses | No | 73 |
| G-EMP | Employee Benefit Expenses | G-IE | expense | employee_benefits | No | 74 |
| G-FIN | Finance Costs | G-IE | expense | finance_costs | No | 75 |
| G-DEPN | Depreciation | G-IE | expense | depreciation | No | 76 |
| G-TAX | Tax Expense | none | expense | tax_expense | No | 79 |

Source for every row: `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:34` to `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:64`.

**Ledgers.** Migration `f2a3b4c5d6e7` seeds a "starter chart" of ledgers in the ranges 1xxx (assets, including 1130 Accounts Receivable and 1140 to 1142 inventory), 2xxx (liabilities, including 2010 Accounts Payable), 3xxx (equity, including 3010 Retained Earnings), 4xxx (revenue, including 4000 Sales — Domestic) and 5xxx (expenses, including 5400 Depreciation). It states that codes and names are editable once a real chart is supplied (`backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py:7`, `backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py:23`, `backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py:32`, `backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py:40`, `backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py:50`, `backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py:53`, `backend/alembic/versions/f2a3b4c5d6e7_seed_standard_chart_of_accounts.py:68`). Migration `a8c3e5f7b9d1` adds the split GST ledgers (1151 to 1153, 2021 to 2024), 2070 Expenses Payable (Accruals), 4120, 5001 Purchases, 5050, 5610 and 5800 Round Off, assigns every existing ledger a group, marks the seeded header ledgers 1000, 1100 and 2000 inactive, and renames the legacy combined GST ledgers 1150 and 2020 (`backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:82`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:89`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:94`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:384`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:389`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:391`). Later migrations seed the ledgers of their own roles, for example 2080 and 1170 (payment differences and advances), 1186 (treasury), 2085 and 5250 (HR expense claims) and 4150 (foreign currency) (`backend/alembic/versions/80d6cf71a66d_fi_payment_differences_advances_payment_runs.py:28`, `backend/alembic/versions/80d6cf71a66d_fi_payment_differences_advances_payment_runs.py:29`, `backend/alembic/versions/4815a1529592_fi_treasury_bank_statements_cash_position_guarantees.py:26`, `backend/alembic/versions/85d34135438d_hcm_assignments_roster_punches_period_lock.py:28`, `backend/alembic/versions/85d34135438d_hcm_assignments_roster_punches_period_lock.py:29`, `backend/alembic/versions/cfbe9f919704_fi_asset_accounting_and_foreign_currency.py:32`).

## 12. Links to other modules

| Reads from / writes to | What | Source |
|---|---|---|
| Organization > Company Info > Financial Years | The Company & FY tab and every posting date check read the defined years | `backend/app/modules/accounts/routes/account_setup.py:33`, `backend/app/modules/accounts/services/fiscal.py:36` |
| Organization > Company Info > Legal & Tax | Company GSTIN and state for the GST warning and invoice tax split | `backend/app/modules/accounts/routes/account_setup.py:48` |
| Organization > Cost centres | A ledger may carry a default cost centre; a cost centre may name a ledger | `backend/app/modules/accounts/models/gl_account.py:46`, `backend/app/modules/accounts/routes/gl_accounts.py:192` |
| Bank & Cash, Vendors, Internal Orders, CRM customers | Each can reference a ledger; a ledger so referenced cannot be deleted | `backend/app/modules/accounts/routes/gl_accounts.py:187` |
| Store | Item accounts resolve a ledger through the same role function | `backend/app/modules/store/services/item_accounts.py:12`, `backend/app/modules/store/services/item_accounts.py:66` |
| HR | Expense-claim posting resolves its ledgers through the role table | `backend/app/modules/hr/services/expense_posting.py:47`, `backend/app/modules/hr/services/expense_posting.py:57` |

## 13. Rules and limits (every message that blocks a user)

Messages are shown to the user as the error detail. Group and ledger messages are listed with their route in sections 4.3 to 4.6 and 5.1; the lines below add the posting-side checks that depend on ledger flags. The full posting validation list is in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md).

| Rule | Message | Source |
|---|---|---|
| An inactive ledger cannot be posted to | "Line <n>: GL account '<code> — <name>' is inactive and cannot be posted to." | `backend/app/modules/accounts/service.py:118`, `backend/app/modules/accounts/service.py:119` |
| A header ledger cannot be posted to | "Line <n>: GL account '<code> — <name>' is a group/header account — postings must go to a posting account." | `backend/app/modules/accounts/service.py:120`, `backend/app/modules/accounts/service.py:121` |
| A manual journal line on a control ledger must name the party | "Line <n>: '<code> — <name>' is a control account — name the vendor or customer this line belongs to, or the party ledgers won't agree with it." | `backend/app/modules/accounts/service.py:126`, `backend/app/modules/accounts/service.py:127` |
| A document ledger (invoice line ledger) must not be a control or header ledger | "Ledger '<code> — <name>' can't take <purpose> — it's inactive or a group account." and "Ledger '<code> — <name>' is a party control account — pick the <purpose> ledger itself." | `backend/app/modules/accounts/service.py:479`, `backend/app/modules/accounts/service.py:486`, `backend/app/modules/accounts/service.py:488` |
| A ledger line on an overhead ledger needs a cost object | "<line>: ledger '<code> — <name>' is an overhead ledger and needs a cost centre or an internal order — pick the cost centre that bears this cost (or the order it is spent on). Finance can set a default cost centre on the ledger, or untick 'Cost object required', under Finance › Masters › Ledgers." | `backend/app/modules/accounts/services/controlling.py:150`, `backend/app/modules/accounts/services/controlling.py:152` |
| A ledger of a role must be active | "The ledger set for '<label>' (<code> — <name>) is inactive. Re-activate it or pick another under Finance > Masters > Ledger Settings." | `backend/app/modules/accounts/services/ledgers.py:25` |

## 14. Code observations

1. **Unused constants.** `GL_ACCOUNT_STATUSES`, `GROUP_NATURES`, `JE_STATUSES`, `JE_POSTING_TYPES` and `PERIOD_CLOSE_STATUSES` are defined but referenced nowhere else in the application code, so a ledger `status` outside `active` and `inactive` is accepted by the create and update routes and treated as inactive by the posting engine (`backend/app/modules/accounts/models/gl_account.py:9`, `backend/app/modules/accounts/models/account_group.py:7`, `backend/app/modules/accounts/service.py:118`).
2. **Legacy opening balance field.** `gl_accounts.opening_balance` is accepted by the create and update schemas and returned in responses, but "never read by the ledger" (`backend/app/modules/accounts/models/gl_account.py:30`, `backend/app/modules/accounts/schemas/gl_account.py:13`, `backend/app/modules/accounts/schemas/gl_account.py:49`). The ledger form does not send it.
3. **Ledger export and import permissions.** The Ledgers tab offers the actions `export` and `import` in the role matrix, but no backend route or Finance screen found in `backend/app/modules/accounts/routes/` or `frontend/src/app/dashboard/finance/` uses them (`backend/app/core/permission_registry.py:252`). The Opening Balances tab likewise lists an `import` action with no route (`backend/app/core/permission_registry.py:258`).
4. **Code change after postings.** A ledger code can change after postings; only uniqueness is checked (`backend/app/modules/accounts/routes/gl_accounts.py:158`). The role table matches default codes by value, so changing a default-code ledger's code makes the role resolve to "not found" until a ledger is picked (`backend/app/modules/accounts/services/ledgers.py:19`).
5. **Role resolution does not recheck flags.** `PUT /accounts/ledger-settings` insists on an active posting ledger, but `ledger_for` checks only that the ledger is active. A ledger set as a role and later changed to a header ledger is not caught at resolution (`backend/app/modules/accounts/routes/account_setup.py:166`, `backend/app/modules/accounts/services/ledgers.py:25`). The posting engine then refuses it at line validation with the header-account message (`backend/app/modules/accounts/service.py:120`).
6. **Delete check on ledger and group.** Neither table has a creator column, so the "own record only" part of the delete rule never blocks; any holder of Delete may delete any unreferenced ledger or empty custom group (`backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:147`).
7. **Double audit on groups and role changes.** The account group and ledger role tables are audited automatically and by the routes' own summary rows, so one change writes two audit rows (`backend/app/core/audit_registry.py:566`, `backend/app/modules/accounts/routes/account_setup.py:94`). The ledger routes write only the automatic row.
8. **Rebuild route has no screen call and an admin test inside the route.** The rebuild is gated by app access and then `user.role != "admin"`, unlike the other admin-sensitive Finance actions that follow the role matrix (`backend/app/modules/accounts/routes/account_setup.py:234`, `backend/app/modules/accounts/routes/reports.py:139`).
9. **Cache and period locks.** The cache `is_locked` flag is set for rows that exist when a period is closed and cleared on reopen; the comment on the model still says "Phase 5 ... is what ever sets this True; dormant until then" although the period close now sets it (`backend/app/modules/accounts/models/gl_balance.py:27`, `backend/app/modules/accounts/service.py:1221`).
10. **Ledger list is unpaged.** The list route returns every ledger in one response (`backend/app/modules/accounts/routes/gl_accounts.py:92`). The Day Book is limited by date range only, not by count (`backend/app/modules/accounts/reports.py:155`).

## 15. Not built or switched off

- No import of a chart of accounts and no export of the ledger list exist, although the matrix has the actions (observation 3).
- Account groups cannot be moved to another parent after creation, and a system group's head is fixed (`backend/app/modules/accounts/schemas/settings.py:14`, `backend/app/modules/accounts/routes/account_setup.py:110`).
- A ledger cannot be merged with another; the message on type change advises a new ledger plus a journal (`backend/app/modules/accounts/routes/gl_accounts.py:149`).
- The only control over who may create a ledger is the Ledgers tab Create grant. There is no approval step for new ledgers (section 9).

## Open questions

1. **Which ledgers exist in production.** The role table and the seeded chart assume default codes such as 2010, 1130, 1151 to 1153, 2021 to 2024, 5800 and 3010. Whether the production database holds those codes, and which roles Finance has re-pointed under Ledger Settings, is not visible from the code. Checked: migrations `a8c3e5f7b9d1`, `f2a3b4c5d6e7` and the role migrations only.
2. **Who holds Ledgers Delete and Create.** The code lets any holder of Delete remove an unreferenced ledger. Which roles carry it is a runtime setting in Organization > Role & Permissions. Checked: `backend/app/modules/accounts/routes/gl_accounts.py:168`.
3. **Ledger status values in live data.** Because status is not validated (observation 1), whether any ledger carries a value other than `active` or `inactive` cannot be derived from the code.
4. **Ledger import and export intent.** The matrix carries `import` and `export` on Ledgers and `import` on Opening Balances with no implementation found. The owner should say whether they are planned or should be removed. Checked: grep of the accounts routes and Finance pages.
