---
doc_id: ERP-MOD-FIN-004
title: Finance - Financial years, period close, year-end close and opening balances
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, approvers, auditors, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/period_close.py, backend/app/modules/accounts/routes/reports.py, backend/app/modules/accounts/reports.py, backend/app/modules/accounts/migrations.py, backend/app/core/permission_registry.py, backend/app/modules/accounts/routes/journal_entries.py, backend/app/modules/accounts/routes/_common.py, backend/app/modules/accounts/routes/account_setup.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/services/closing.py, backend/app/modules/accounts/services/fiscal.py, backend/app/modules/accounts/services/opening.py, backend/app/modules/accounts/services/balances.py, backend/app/modules/accounts/services/proof.py, backend/app/modules/accounts/services/key_date.py, backend/app/modules/accounts/services/outstanding.py, backend/app/modules/accounts/models/period_close.py, backend/app/modules/accounts/models/gl_balance.py, backend/app/modules/accounts/models/settings.py, backend/app/modules/accounts/models/journal_entry.py, backend/app/modules/accounts/schemas/period_close.py, backend/app/modules/accounts/schemas/journal_entry.py, backend/app/modules/accounts/settings.py, backend/app/modules/accounts/access.py, backend/app/core/events/accounts.py, backend/app/core/features/accounts.py, backend/app/modules/organization/routes/company.py, backend/app/modules/organization/models/company_financial_year.py, backend/app/modules/organization/services/approval_engine.py, frontend/src/app/dashboard/finance/ledger/page.tsx, frontend/src/app/dashboard/finance/reports/page.tsx, frontend/src/app/dashboard/finance/masters/page.tsx
---

# Finance - Financial years, period close, year-end close and opening balances

This document describes how time is controlled in the books: the financial year and its lock date, the accounting period and its close, the year-end close, the opening-balance voucher that starts the books, the financial-year voucher series, the monthly balance cache and its locks, the supporting-document (proof) rules, and the key-date logic that rebuilds open items for a past date. The posting engine that applies these gates is in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md). The chart of accounts and the ledger roles are in [general-ledger-and-accounts.md](general-ledger-and-accounts.md). The statements that read the books are in [statements-and-mis.md](statements-and-mis.md). Closing-stock valuation, depreciation and the GST set-off, which a year-end checklist mentions, are in [costing-and-inventory-accounting.md](costing-and-inventory-accounting.md), [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md) and [gst-and-tax.md](gst-and-tax.md). Finance-wide settings and the role matrix are in [finance-settings-and-access.md](finance-settings-and-access.md).

Generated references: [Accounts API](../../03-reference/api/accounts.md), [Accounts tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [Organization API](../../03-reference/api/organization.md).

## 1. Place in the business flow

Finance is the last step of the core flow. Period and year close are the controls that freeze what the earlier steps have posted: a closed month accepts no further vouchers, and a closed year accepts none dated inside it (`backend/app/modules/accounts/service.py:139`, `backend/app/modules/accounts/services/fiscal.py:57`). Every posting passes through both gates (`backend/app/modules/accounts/service.py:171`, `backend/app/modules/accounts/service.py:172`).

Three different locks exist, from the narrowest to the widest:

| Lock | Where it is set | Effect | Source |
|---|---|---|---|
| Lock date of a financial year | Organization > Company Info > Financial Years | No posting dated on or before the date | `backend/app/modules/accounts/services/fiscal.py:67` |
| Closed accounting period (one month) | Finance > Journals > Period Close | No posting dated in that month | `backend/app/modules/accounts/service.py:141` |
| Closed financial year | Finance > Reports > Year-end Close (and the status in Company Info) | No posting dated in that year | `backend/app/modules/accounts/services/fiscal.py:62` |

## 2. Screens and tabs

### 2.1 Journals page, tab "Period Close" (`/dashboard/finance/ledger`)

The tab shows only to a role with View on the permission tab `period_close` (`frontend/src/app/dashboard/finance/ledger/page.tsx:44`).

| Element | Behaviour | Source |
|---|---|---|
| Banner | "Closing a month locks it: nothing more can be posted with a date in it, so reports for that month stop changing. To close, every document dated in the month (invoices, notes, payment vouchers, journals) must be posted — drafts left behind block the close. Closing goes through the approval workflow (Organization › Approval Workflows › Accounting period close): by default a click by someone with Approve on Period Close closes it at once; otherwise the request waits for the approver. Reopening (with a reason) needs the same Approve permission." | `frontend/src/app/dashboard/finance/ledger/page.tsx:969` |
| Period selector | "Accounting Period": the current month and the 17 months before it, labelled "Mon YYYY" | `frontend/src/app/dashboard/finance/ledger/page.tsx:919`, `frontend/src/app/dashboard/finance/ledger/page.tsx:981` |
| Status | Pill "Open" or "Closed"; for a closed month "by <name> on <date>"; for an open month the approval badge of a pending close request | `frontend/src/app/dashboard/finance/ledger/page.tsx:986` |
| Close button | Shown when the user has `period_close` Approve and the month is open: "Close <Mon YYYY>". Opens the sheet "Close accounting period <Mon YYYY>?" with the subtitle "No further postings will be allowed with a date in this month.", a Notes field (placeholder "e.g. Bank reconciled, all purchase bills booked") and the button "Close Period" (the label "Request Close" appears instead when the page's `closesDirectly` flag is false, which cannot happen for a user who sees the button) | `frontend/src/app/dashboard/finance/ledger/page.tsx:993`, `frontend/src/app/dashboard/finance/ledger/page.tsx:1033`, `frontend/src/app/dashboard/finance/ledger/page.tsx:1037` |
| No permission | "You need the Approve permission on Period Close to close a period." | `frontend/src/app/dashboard/finance/ledger/page.tsx:997` |
| Reopen button | Shown when the month is closed and the user has Approve. Opens "Reopen accounting period <Mon YYYY>?" with the subtitle "Reopening allows postings into a month whose reports may already have been shared.", the message "The reason goes on the audit trail.", a required "Reason for reopening" (placeholder "Why must this month take postings again?") and the button "Reopen Period" | `frontend/src/app/dashboard/finance/ledger/page.tsx:998`, `frontend/src/app/dashboard/finance/ledger/page.tsx:1039` |
| No reopen permission | "Reopening needs 'Approve' on Finance & Accounting › Period Close — ask an admin to tick it on your role." | `frontend/src/app/dashboard/finance/ledger/page.tsx:1000` |
| Approval panel | Shows the approval request of the selected month (entity type `accounts_period_close`, id = year x 100 + month) with the title "Approval — close <Mon YYYY>" | `frontend/src/app/dashboard/finance/ledger/page.tsx:1004` |
| Table | Period, Status, Closed By (name and date), Notes, Reopened (name, date and reason). Clicking a row selects the month. Empty text "No period has been closed yet." | `frontend/src/app/dashboard/finance/ledger/page.tsx:1006`, `frontend/src/app/dashboard/finance/ledger/page.tsx:1017`, `frontend/src/app/dashboard/finance/ledger/page.tsx:1025` |
| After closing | If the server answers that the request is pending, the page shows the server message in a green banner; the list reloads | `frontend/src/app/dashboard/finance/ledger/page.tsx:953`, `frontend/src/app/dashboard/finance/ledger/page.tsx:954` |
| Errors | "Could not close <Mon YYYY>." or "Could not reopen <Mon YYYY>." or the server text; "Could not load accounting periods." | `frontend/src/app/dashboard/finance/ledger/page.tsx:957`, `frontend/src/app/dashboard/finance/ledger/page.tsx:963`, `frontend/src/app/dashboard/finance/ledger/page.tsx:941` |

### 2.2 Reports page, tab "Year-end Close" (`/dashboard/finance/reports`)

The tab belongs to the permission tab `year_end_close` (`frontend/src/app/dashboard/finance/reports/page.tsx:36`, `frontend/src/app/dashboard/finance/reports/page.tsx:41`). The other tabs of the page are described in [statements-and-mis.md](statements-and-mis.md).

| Element | Behaviour | Source |
|---|---|---|
| Warning banner | "Before closing a year: (1) post or cancel every pending purchase/sales invoice, debit/credit note and draft journal dated in the year; (2) post the closing-stock valuation; (3) run depreciation up to the last month; (4) post the GST set-off for March. Closing posts one voucher on the FY end date that zeroes every income and expense ledger into Retained Earnings and marks the year closed — no further postings can be dated in it." | `frontend/src/app/dashboard/finance/reports/page.tsx:681` |
| Financial year selector | The years from the setup call; a year that is not open shows its status in brackets. Default is the current year | `frontend/src/app/dashboard/finance/reports/page.tsx:690`, `frontend/src/app/dashboard/finance/reports/page.tsx:199` |
| Panel | "Year-end close — <code>", the closing date, the FY status pill, cards "Net profit for the year" (or "Net loss for the year") and "Closing voucher" ("Not closed" when none), an explanatory paragraph, and the approval panel | `frontend/src/app/dashboard/finance/reports/page.tsx:699`, `frontend/src/app/dashboard/finance/reports/page.tsx:702`, `frontend/src/app/dashboard/finance/reports/page.tsx:719` |
| Close button | "Close financial year" with `year_end_close` Approve; opens the confirmation "Close financial year <code>?" | `frontend/src/app/dashboard/finance/reports/page.tsx:712`, `frontend/src/app/dashboard/finance/reports/page.tsx:846` |
| Reopen button | "Reopen year" for a closed year with Approve; opens the sheet "Reopen financial year <code>?" with a required reason (placeholder "e.g. Auditor adjustment for closing stock valuation") | `frontend/src/app/dashboard/finance/reports/page.tsx:715`, `frontend/src/app/dashboard/finance/reports/page.tsx:855` |
| No permission | "You need the Approve permission on Year-end Close to close a financial year." and "Reopening needs 'Approve' on Finance & Accounting › Year-end Close — ask an admin to tick it on your role." | `frontend/src/app/dashboard/finance/reports/page.tsx:713`, `frontend/src/app/dashboard/finance/reports/page.tsx:716` |
| Result messages | "Close of <code> submitted for approval" (pending), "Financial year <code> closed" with "Closing voucher <number> posted on <date>. Income and expense ledgers are now zero for <code>; the result sits in Retained Earnings.", "Financial year <code> reopened" with "The closing voucher was reversed by <number>. Postings into <code> are allowed again — close the year again once the corrections are done." | `frontend/src/app/dashboard/finance/reports/page.tsx:262`, `frontend/src/app/dashboard/finance/reports/page.tsx:263`, `frontend/src/app/dashboard/finance/reports/page.tsx:277` |
| Empty | "No financial years are set up — add one in Company Info > Financial Years." or "Pick a financial year." | `frontend/src/app/dashboard/finance/reports/page.tsx:697` |

The confirmation text reads: "A year-end voucher dated <end date> will bring every income and expense ledger to zero and transfer the net profit (or loss) of <amount> to Retained Earnings. <code> will be marked closed and no further postings can be dated in it. Only someone with Approve on Year-end Close can reopen it." The reopen sheet reads: "The closing voucher <number> will be reversed and <code> opened for postings again. Give the reason — it is written to the audit log." (`frontend/src/app/dashboard/finance/reports/page.tsx:849`, `frontend/src/app/dashboard/finance/reports/page.tsx:860`).

### 2.3 Masters, tabs "Company & FY" and "Opening Balances"

The Company & FY tab is a read-only display of the financial years; it is described in [general-ledger-and-accounts.md](general-ledger-and-accounts.md) section 2.3. The Opening Balances tab is described in section 5 below. Financial years themselves are created and changed in Organization > Company Info > Financial Years (section 3.4).

## 3. Financial years and the posting gate

### 3.1 What the ledger reads

Financial years are maintained in Organization > Company Info > Financial Years; the Accounts code only reads them (`backend/app/modules/accounts/services/fiscal.py:1`). The record (`company_financial_years`) holds `name`, `start_date`, `end_date`, `fiscal_year_code`, `status` (default `open`), `lock_date`, `period_closing_rule` and `number_series_reset` (`backend/app/modules/organization/models/company_financial_year.py:8`, `backend/app/modules/organization/models/company_financial_year.py:17`). The ledger uses the dates, the status and the lock date. It does not read `fiscal_year_code`, `period_closing_rule` or `number_series_reset` anywhere in `backend/app` (section 12).

`FiscalYear` is the in-memory view: `code`, `start_date`, `end_date`, `status` ("open" or "closed"), `lock_date` and `record_id` (empty when the year is derived) (`backend/app/modules/accounts/services/fiscal.py:16`).

### 3.2 Year code and the derived year

| Function | Rule | Source |
|---|---|---|
| `fy_code(start, end)` | "<start year>-<last two digits of end year>" when the year spans two calendar years, for example "2026-27"; just the start year (for example "2026") when it starts and ends in one calendar year | `backend/app/modules/accounts/services/fiscal.py:26` |
| `derived_fiscal_year(d)` | The statutory 1 April to 31 March year of a date, status "open", no lock date, no record | `backend/app/modules/accounts/services/fiscal.py:30` |
| `fiscal_year_for(db, d)` | The defined year that contains the date. If no year is defined at all, the derived year. If years are defined but none covers the date, a `ValueError` | `backend/app/modules/accounts/services/fiscal.py:41`, `backend/app/modules/accounts/services/fiscal.py:46`, `backend/app/modules/accounts/services/fiscal.py:51` |
| `period_of(d)` | The accounting period "YYYY-MM" of a date | `backend/app/modules/accounts/services/fiscal.py:75` |
| `period_bounds("YYYY-MM")` | First and last day of the month. A malformed value gives "'<period>' is not a valid period — use YYYY-MM, e.g. 2026-10." | `backend/app/modules/accounts/services/fiscal.py:79`, `backend/app/modules/accounts/services/fiscal.py:85` |

The accounting period is a calendar month of the posting date. It is independent of the financial year; there are no 13th periods or special periods (`backend/app/modules/accounts/service.py:237`).

### 3.3 The gate: `assert_postable`

Every posting date passes `assert_postable`: inside a defined year, that year open, and after the lock date (`backend/app/modules/accounts/services/fiscal.py:57`). The messages:

| Test | Message | Source |
|---|---|---|
| Years defined, none covers the date | "No financial year covers <dd-Mon-YYYY>. Ask an admin to add it under Company Info > Financial Years before posting on that date." | `backend/app/modules/accounts/services/fiscal.py:51` |
| Year status is "closed" | "Financial year <code> is closed — nothing can be posted on <dd-Mon-YYYY>. An admin must reopen it under Company Info > Financial Years if a correction is genuinely needed." | `backend/app/modules/accounts/services/fiscal.py:62` |
| Date on or before the lock date | "Books for <code> are locked up to <dd-Mon-YYYY> — post on a later date, or ask an admin to move the lock date under Company Info > Financial Years." | `backend/app/modules/accounts/services/fiscal.py:67` |

The status is read as lower case and an empty status counts as open (`backend/app/modules/accounts/services/fiscal.py:50`). Only the value "closed" blocks; any other value, including a legacy value, does not (`backend/app/modules/accounts/services/fiscal.py:62`).

Other callers use the gate directly before they build documents: payment vouchers check `assert_postable` when recorded and again when posted, and sales invoices check it before drawing a number (`backend/app/modules/accounts/services/vouchers.py:297`, `backend/app/modules/accounts/services/vouchers.py:409`, `backend/app/modules/accounts/service.py:1088`). A manual journal draft needs only that a year covers the date (`fiscal_year_for`); the open, lock-date and period tests wait for posting (`backend/app/modules/accounts/service.py:273`).

### 3.4 Maintaining financial years (Organization)

The routes live under `/api/v1/organization/company/financial-years` (`backend/app/modules/organization/routes/company.py:30`). They are gated by the Organization feature `info.financial_years` (`view` for the list, `edit` for create, update and delete) (`backend/app/modules/organization/routes/company.py:626`, `backend/app/modules/organization/routes/company.py:632`, `backend/app/modules/organization/routes/company.py:650`, `backend/app/modules/organization/routes/company.py:683`). The rules that tie them to the books:

| Rule | Message | Source |
|---|---|---|
| End before start | "End date must be on or after the start date" | `backend/app/modules/organization/routes/company.py:635`, `backend/app/modules/organization/routes/company.py:659` |
| Status other than open or closed | "Status '<status>' isn't supported — use Open or Closed. To freeze books up to a date, set the Lock Date instead." | `backend/app/modules/organization/routes/company.py:555`, `backend/app/modules/organization/routes/company.py:564` |
| Overlap with another year | "<name> overlaps <other name> (<from> → <to>). Adjust the dates so years don't overlap." | `backend/app/modules/organization/routes/company.py:571`, `backend/app/modules/organization/routes/company.py:584` |
| Open a year that has a posted year-end entry | "Financial year <code> has a posted year-end closing entry, so it can't be reopened here. Reopen it from Accounts > Year-end close, which reverses the closing entry." (status 409) | `backend/app/modules/organization/routes/company.py:608`, `backend/app/modules/organization/routes/company.py:612` |
| Close a year that has postings but no year-end entry | "Financial year <code> has postings but no year-end closing entry, so it can't be marked closed here. Close it from Accounts > Year-end close, which posts the closing entry and closes the year." (status 409) | `backend/app/modules/organization/routes/company.py:616`, `backend/app/modules/organization/routes/company.py:620` |
| Delete a closed year | "Can't delete <name> — it is closed. Deleting it would drop the closed status while its year-end closing entry stays in the books. Reopen it from Accounts > Year-end close first." (status 409) | `backend/app/modules/organization/routes/company.py:688`, `backend/app/modules/organization/routes/company.py:692` |
| Delete a year with posted journals | "Can't delete <name> — it has <n> posted journal entr<y|ies> dated <from> → <to>. Postings must always fall inside a financial year; correct the dates or name instead of deleting it." (status 409) | `backend/app/modules/organization/routes/company.py:696`, `backend/app/modules/organization/routes/company.py:700` |
| Company record missing | "Company info has not been set up yet" (status 404) | `backend/app/modules/organization/routes/company.py:84` |

The check "has a posted year-end closing entry" counts a posted entry of type `year_end` for the year code, with no test that it is not a reversal; the reopening reversal is posted with the same type (section 8.5), so once a year has been reopened through Year-end Close the Organization screen still finds a posted year-end entry for it (`backend/app/modules/organization/routes/company.py:604`, `backend/app/modules/accounts/services/closing.py:107`). A change of status is notified by the Organization event `financial_year_changed`, and so is creating a year, titled "Financial year <name> added" (`backend/app/modules/organization/routes/company.py:641`, `backend/app/modules/organization/routes/company.py:673`). The lock date can be set or changed freely: no check compares it with the postings (`backend/app/modules/organization/routes/company.py:671`).

### 3.5 Setup summary used by Finance

`GET /accounts/setup` returns the years, the current year and the warnings; see [general-ledger-and-accounts.md](general-ledger-and-accounts.md) section 6 for the warning texts (`backend/app/modules/accounts/routes/account_setup.py:31`).

## 4. Financial-year voucher series

Voucher numbers are `<PREFIX>/<FY code>/<NNNN>` and restart in each financial year, because the series key contains the year code of the posting date (`backend/app/modules/accounts/services/fiscal.py:95`). The prefixes, the numbering rules, the locks and the placeholder numbers are in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) section 3. The points that belong to the financial year:

| Item | Rule | Source |
|---|---|---|
| Series key | `<prefix>/<FY code>`, for example "JV/2026-27", from the year of the posting date | `backend/app/modules/accounts/services/fiscal.py:99`, `backend/app/modules/accounts/services/fiscal.py:100` |
| First number | A series row is created with `last_number` 0 on first use, so the first voucher is 0001 | `backend/app/modules/accounts/services/fiscal.py:103`, `backend/app/modules/accounts/services/fiscal.py:107` |
| Derived year | With no year defined, the key uses the derived April to March code | `backend/app/modules/accounts/services/fiscal.py:46` |
| Year with a missing definition | `next_number` calls `fiscal_year_for`, which refuses a date outside every defined year | `backend/app/modules/accounts/services/fiscal.py:99`, `backend/app/modules/accounts/services/fiscal.py:51` |
| Reversal and reopen | A reversal takes the number of the year of its own posting date, not of the original | `backend/app/modules/accounts/service.py:361`, `backend/app/modules/accounts/service.py:181` |
| Flag `number_series_reset` | Stored on the year record; no code reads it, numbering restarts per year regardless | `backend/app/modules/organization/models/company_financial_year.py:20` |

## 5. Opening balances

### 5.1 What the voucher is

Figures from the previous system enter the books as one Opening Balance voucher, `OB/<FY>/<NNNN>`, dated the first day the books start, so they are dated, balanced and auditable like every other figure (`backend/app/modules/accounts/services/opening.py:1`). Debits must equal credits; if the old trial balance did not agree, the difference has to be found before go-live, not parked in a suspense ledger (`backend/app/modules/accounts/services/opening.py:5`). Party balances are entered bill-wise so that aging and bill-wise settlement work from the first day (`backend/app/modules/accounts/services/opening.py:8`).

It is posted through the ordinary engine with posting type `opening` and voucher type `opening`, so every date and period gate of section 3 applies to it (`backend/app/modules/accounts/services/opening.py:82`).

### 5.2 Screen: Masters > Opening Balances

Shown to a role with View on `opening_balances`. Posting needs Edit on `opening_balances`; without it the page shows "Posting opening balances needs 'Edit' on Finance & Accounting › Opening Balances. Ask an admin to tick it on your role in Organization › Role & Permissions." (`frontend/src/app/dashboard/finance/masters/page.tsx:1855`).

| Element | Behaviour | Source |
|---|---|---|
| Title | "Opening balances" with the subtitle "Posted once, as one Opening Balance voucher dated the first day the books start in this system." | `frontend/src/app/dashboard/finance/masters/page.tsx:1842` |
| Opening date | "Opening date (first day of books)", required; defaults to the start date of the current financial year | `frontend/src/app/dashboard/finance/masters/page.tsx:1782`, `frontend/src/app/dashboard/finance/masters/page.tsx:1858` |
| Ledger balances | Rows of ledger, debit, credit (typing one clears the other). The ledger list offers active posting ledgers that are not control ledgers and not income or expense ledgers. Section note: "Assets, liabilities and capital — not party control accounts, income or expense" | `frontend/src/app/dashboard/finance/masters/page.tsx:1789`, `frontend/src/app/dashboard/finance/masters/page.tsx:1863` |
| Vendor bills | "Vendor bills unpaid on the opening date (credit — we owe)": vendor (not inactive), bill no., bill date, due date, amount due. Hint: "Bill date defaults to the opening date; due date defaults to bill date + the vendor's payment days." | `frontend/src/app/dashboard/finance/masters/page.tsx:1790`, `frontend/src/app/dashboard/finance/masters/page.tsx:1896`, `frontend/src/app/dashboard/finance/masters/page.tsx:1916` |
| Customer invoices | "Customer invoices unpaid on the opening date (debit — owed to us)": customer, invoice no., invoice date, due date, amount due. Hint: "Invoice date defaults to the opening date; due date defaults to invoice date + the customer's credit days (30 if not set)." | `frontend/src/app/dashboard/finance/masters/page.tsx:1922`, `frontend/src/app/dashboard/finance/masters/page.tsx:1942` |
| Narration | Default "Opening balances" | `frontend/src/app/dashboard/finance/masters/page.tsx:1770` |
| Totals | Total debits (ledger debits plus customer invoices), total credits (ledger credits plus vendor bills), difference ("Balanced" or "<amount> more debit/credit") | `frontend/src/app/dashboard/finance/masters/page.tsx:1797`, `frontend/src/app/dashboard/finance/masters/page.tsx:1966` |
| Post button | "Post Opening Balances", enabled only when the user may edit, the totals balance, the total is above zero, the date is set and nothing is posting. Footer hints: "Enter at least one balance.", "Debits must equal credits before posting.", "Pick the opening date." | `frontend/src/app/dashboard/finance/masters/page.tsx:1801`, `frontend/src/app/dashboard/finance/masters/page.tsx:1844`, `frontend/src/app/dashboard/finance/masters/page.tsx:1845` |
| Confirmation | "Post opening balances?": "This posts one Opening Balance voucher dated <date> for <amount>. It can only be done once — to redo it, the voucher has to be reversed first." with the button "Post Opening Balances" | `frontend/src/app/dashboard/finance/masters/page.tsx:1839` |
| Success | "Opening balances posted as <number> — total <amount>. Party bills now show in outstanding and aging." The form resets | `frontend/src/app/dashboard/finance/masters/page.tsx:1854`, `frontend/src/app/dashboard/finance/masters/page.tsx:1825` |
| Help text | "How opening balances work": dated, balanced and auditable; vendor and customer balances bill-wise; the Sundry Creditors / Debtors control accounts are filled from those bills; income and expense start every year at zero (last year's profit comes in through Retained Earnings); debits must equal credits | `frontend/src/app/dashboard/finance/masters/page.tsx:1951` |

### 5.3 What `post_opening_balances` does

`POST /accounts/opening-balances` (permission `accounts:opening_balances:edit`) takes `as_of`, `narration`, `ledger_lines` (ledger, debit, credit), `vendor_bills` (vendor, bill number, optional bill date and due date, amount) and `customer_bills` (customer, invoice number, optional invoice date and due date, amount) (`backend/app/modules/accounts/routes/account_setup.py:216`, `backend/app/modules/accounts/schemas/journal_entry.py:77`, `backend/app/modules/accounts/schemas/journal_entry.py:99`). It runs in this order (`backend/app/modules/accounts/services/opening.py:22`):

1. **Once only.** A live opening voucher (posted, posting type `opening`, not a reversal) blocks a new one: "Opening balances were already posted (<number> on <dd-Mon-YYYY>). Reverse that voucher first if it has to be re-entered — two openings would double every balance." A unique index backs this (`backend/app/modules/accounts/services/opening.py:32`, `backend/app/modules/accounts/services/opening.py:37`, `backend/app/modules/accounts/models/journal_entry.py:58`).
2. **Ledger lines.** Each becomes a line with the remark "Opening balance". Refusals: "Ledger line <n>: pick a ledger."; "Ledger line <n>: '<name>' is a party control account — enter its balance bill-wise under vendor/customer bills instead."; "Ledger line <n>: '<name>' is an income/expense ledger — those start every year at zero; carry last year's profit through Retained Earnings instead." (`backend/app/modules/accounts/services/opening.py:43`, `backend/app/modules/accounts/services/opening.py:46`, `backend/app/modules/accounts/services/opening.py:48`, `backend/app/modules/accounts/services/opening.py:50`).
3. **Default control ledgers.** When there are vendor bills the `ap_control` role is resolved, and for customer bills `ar_control` (`backend/app/modules/accounts/services/opening.py:54`, `backend/app/modules/accounts/services/opening.py:55`).
4. **Vendor bills.** Refused with "Vendor bill <n>: needs a vendor, the bill number and an amount above zero." or "Vendor bill <n>: an opening bill can't be dated after the opening date." The bill date defaults to `as_of`; the due date defaults to the bill date plus the vendor's payment days (zero when empty). The credit line posts to the vendor's own reconciliation ledger, else `ap_control`, tagged with the vendor and the due date, remark "Opening bill <number>" (`backend/app/modules/accounts/services/opening.py:57`, `backend/app/modules/accounts/services/opening.py:61`, `backend/app/modules/accounts/services/opening.py:64`, `backend/app/modules/accounts/services/opening.py:65`, `backend/app/modules/accounts/services/opening.py:66`).
5. **Customer bills.** Refused with "Customer bill <n>: needs a customer, the invoice number and an amount above zero." or "Customer bill <n>: an opening invoice can't be dated after the opening date." The invoice date defaults to `as_of`; the due date to the invoice date plus the customer's credit days (30 when empty). The debit line posts to the customer's own reconciliation ledger, else `ar_control`, tagged with the customer, remark "Opening invoice <number>" (`backend/app/modules/accounts/services/opening.py:69`, `backend/app/modules/accounts/services/opening.py:72`, `backend/app/modules/accounts/services/opening.py:75`, `backend/app/modules/accounts/services/opening.py:77`, `backend/app/modules/accounts/services/opening.py:78`).
6. **Post.** `post_journal_entry` with posting date `as_of`, posting type and voucher type `opening`, the narration (default "Opening balances") and the user as creator. All engine rules apply: at least two lines, one side per line, out-of-balance refusal, financial-year gate and period lock (`backend/app/modules/accounts/services/opening.py:82`).
7. **Bill-wise open items.** For every vendor bill a `VendorInvoice` of type `opening` is created: GST zero, total equal to the amount, matching status `not_applicable`, amount due equal to the amount, status `posted`, narration "Opening balance bill", linked to the voucher. For every customer bill an `ARTransaction` is created with the number "OB-<invoice number>" (cut to 50 characters), GST zero, amount due equal to the amount, status `posted`, reference type `opening`, narration "Opening balance invoice". A vendor bill that already exists for that vendor and number gives "Bill '<number>' from '<vendor>' already exists — opening bills must be ones not yet in the system."; an existing "OB-" invoice gives "Opening invoice '<number>' has already been entered." (`backend/app/modules/accounts/services/opening.py:87`, `backend/app/modules/accounts/services/opening.py:88`, `backend/app/modules/accounts/services/opening.py:89`, `backend/app/modules/accounts/services/opening.py:90`, `backend/app/modules/accounts/services/opening.py:96`, `backend/app/modules/accounts/services/opening.py:98`, `backend/app/modules/accounts/services/opening.py:99`, `backend/app/modules/accounts/services/opening.py:100`, `backend/app/modules/accounts/services/opening.py:104`).

The route writes the audit row "<user> posted opening balances <number> as of <date>." and answers with `journal_entry_id`, `entry_number` and `total` (the total debit) (`backend/app/modules/accounts/routes/account_setup.py:225`, `backend/app/modules/accounts/routes/account_setup.py:227`). Errors are mapped to status 400 with the text and the transaction is rolled back (`backend/app/modules/accounts/routes/account_setup.py:219`, `backend/app/modules/accounts/routes/_common.py:24`).

What the opening voucher does not do: it has no approval step and no maker-checker (the posting user is its creator and poster); the supporting-document rules of section 9 do not apply to it; the cost-object rule does not apply (`requires_cost_object` is false for `opening`); and nothing requires the date to be the first day of a financial year or earlier than other postings (`backend/app/modules/accounts/service.py:258`, `backend/app/modules/accounts/services/proof.py:41`, `backend/app/modules/accounts/services/controlling.py:75`).

### 5.4 Reversing the opening voucher

The opening voucher is reversed from Journals (`POST /accounts/journal-entries/{id}/reverse`, feature `journal_vouchers.reversal` Cancel). The route treats it as a direct reversal: first `release_opening_documents`, then `reverse_journal_entry`, regardless of the state of the journal approval (`backend/app/modules/accounts/routes/journal_entries.py:353`, `backend/app/modules/accounts/routes/journal_entries.py:359`, `backend/app/modules/accounts/routes/journal_entries.py:363`). `release_opening_documents` (`backend/app/modules/accounts/services/opening.py:110`):

- Refuses if any opening vendor bill has been paid: "Opening bill '<number>' has already been settled (<amount>) — remove that allocation under Finance > Payments first, then reverse the opening voucher." The same for a customer invoice: "Opening invoice '<number>' has already been settled (<amount>) — remove that allocation under Finance > Payments first, then reverse the opening voucher." (`backend/app/modules/accounts/services/opening.py:127`, `backend/app/modules/accounts/services/opening.py:129`, `backend/app/modules/accounts/services/opening.py:133`, `backend/app/modules/accounts/services/opening.py:135`).
- Cancels each released bill, sets its amount due to zero, appends the suffix "~REV<journal id>" to its number (so the same bill number can be entered again in a corrected opening voucher) and stores "Opening voucher reversed (<original number>): <reason>" as the cancel reason (`backend/app/modules/accounts/services/opening.py:139`, `backend/app/modules/accounts/services/opening.py:142`, `backend/app/modules/accounts/services/opening.py:144`, `backend/app/modules/accounts/services/opening.py:146`).

After the reversal, the live-opening check no longer finds an opening voucher, and a fresh one may be posted (`backend/app/modules/accounts/services/opening.py:32`).

## 6. Balances: the monthly cache and its locks

The cache `gl_balances` and the live totals are explained in [general-ledger-and-accounts.md](general-ledger-and-accounts.md) section 7. The parts that concern close:

| Item | Rule | Source |
|---|---|---|
| Carry forward | A new (ledger, period) row opens with the previous period's closing balance, so balances carry across months and years | `backend/app/modules/accounts/services/balances.py:29`, `backend/app/modules/accounts/services/balances.py:32` |
| Back-dated posting | The net amount is added to the opening and closing balance of every later period row that exists, whether or not that period is closed or locked | `backend/app/modules/accounts/services/balances.py:41`, `backend/app/modules/accounts/services/balances.py:42` |
| Lock flag | `is_locked` on a row blocks postings to that ledger in that period. Closing a period sets it true on every row that exists for the period; reopening sets it false | `backend/app/modules/accounts/models/gl_balance.py:27`, `backend/app/modules/accounts/service.py:1221`, `backend/app/modules/accounts/service.py:1239` |
| Rebuild | Recomputes all rows from posted and reversed journal lines and restores each row's lock flag from the closed periods | `backend/app/modules/accounts/services/balances.py:49`, `backend/app/modules/accounts/services/balances.py:63`, `backend/app/modules/accounts/services/balances.py:72` |
| Reports | Statements read live totals from the journal lines, never the cache, so a cache fault cannot misstate a statement | `backend/app/modules/accounts/services/balances.py:6` |
| Bulk update | The lock flags are set by a bulk update that bypasses ORM events | `backend/app/modules/accounts/service.py:1221`, `backend/app/modules/accounts/service.py:1239` |

The period close also stops posting through `_check_period_open`, which looks at the `period_close` row first, so a ledger that has no cache row in the period is stopped too (`backend/app/modules/accounts/models/period_close.py:12`).

## 7. Period close

### 7.1 Data

One row of `period_close` per accounting period that has ever been closed; a period with no row is implicitly open (`backend/app/modules/accounts/models/period_close.py:12`).

| Field | Meaning | Source |
|---|---|---|
| `accounting_period` | "YYYY-MM", unique | `backend/app/modules/accounts/models/period_close.py:22` |
| `status` | `open` or `closed` (default open) | `backend/app/modules/accounts/models/period_close.py:8`, `backend/app/modules/accounts/models/period_close.py:23` |
| `closed_by_id`, `closed_at`, `close_notes` | Who closed it, when, and the notes | `backend/app/modules/accounts/models/period_close.py:25` |
| `reopened_by_id`, `reopened_at`, `reopen_reason` | Who reopened it, when, and why | `backend/app/modules/accounts/models/period_close.py:29` |

Only the latest close and the latest reopen are kept on the row; closing again overwrites the closing fields and the reopen fields keep the last reopening (`backend/app/modules/accounts/service.py:1216`, `backend/app/modules/accounts/service.py:1235`). The audit log keeps every action (section 7.5).

### 7.2 Statuses

| From | To | Trigger | Source |
|---|---|---|---|
| (no row) | open | Implicit. The list synthesises an "open" row for the current and the previous calendar month when none exists | `backend/app/modules/accounts/routes/period_close.py:44`, `backend/app/modules/accounts/routes/period_close.py:49` |
| open or no row | closed | The close request is approved (an approver's own click approves at once) and `close_period` passes all checks | `backend/app/modules/accounts/access.py:439`, `backend/app/modules/accounts/service.py:1216` |
| closed | open | `POST .../reopen` by a holder of `period_close` Approve with a reason | `backend/app/modules/accounts/routes/period_close.py:88`, `backend/app/modules/accounts/service.py:1234` |

### 7.3 Closing: approval flow

`POST /accounts/period-close/{period}/close` needs `accounts:period_close:approve` and takes optional `notes` (`backend/app/modules/accounts/routes/period_close.py:59`, `backend/app/modules/accounts/schemas/period_close.py:5`).

1. The period text must be "YYYY-MM" with a month from 1 to 12, otherwise status 400: "'<period>' isn't an accounting period — use YYYY-MM, e.g. 2026-10." (`backend/app/modules/accounts/access.py:180`, `backend/app/modules/accounts/access.py:189`).
2. `submit_process` finds a pending request for the month or creates one (title "Close accounting period <period>", reference the period, context period and notes). If the request is pending and the clicking user is an approver of the current stage, the user's click approves it at once; otherwise it waits (`backend/app/modules/accounts/routes/period_close.py:71`, `backend/app/modules/accounts/access.py:276`, `backend/app/modules/accounts/access.py:285`, `backend/app/modules/accounts/access.py:287`).
3. If the request stays pending, the event `period_close_requested` is sent to holders of `period_close` Approve (not to the stage approvers the engine already told) with the title "Closing period <period> waits for approval" and the message "<name> asked to close accounting period <period>. Its approver must approve it (Approvals inbox or Finance › Journals › Period Close)." (`backend/app/modules/accounts/routes/period_close.py:75`, `backend/app/modules/accounts/routes/period_close.py:76`, `backend/app/core/events/accounts.py:46`).
4. A pending request is answered with status 202 and the body `approval_status`, `approval_request_id`, `approval_stage` and a message "Closing <period> was submitted for approval and waits for <approver names> (<stage>). It runs as soon as it is approved." (`backend/app/modules/accounts/routes/period_close.py:82`, `backend/app/modules/accounts/access.py:306`, `backend/app/modules/accounts/access.py:311`).
5. When the request is approved, `_period_close_decided` runs `close_period` with the approver as closer and the notes from the request. A rejected or returned request does nothing (`backend/app/modules/accounts/access.py:439`, `backend/app/modules/accounts/access.py:442`, `backend/app/modules/accounts/access.py:446`).
6. After closing, the audit row "<user> closed accounting period <period>." (with " Notes: <notes>" when given) is written and the event `period_closed` goes to holders of View on `period_close` with the title "Accounting period <period> closed" and the message "<user> closed accounting period <period>. No voucher can be posted into it any more; date new entries in an open month." (the requester is skipped) (`backend/app/modules/accounts/access.py:448`, `backend/app/modules/accounts/access.py:450`, `backend/app/core/events/accounts.py:78`).

The approval type:

| Item | Value | Source |
|---|---|---|
| Key and label | `accounts.period_close`, "Accounting period close"; entity type `accounts_period_close`; entity id is the period as an integer, year x 100 + month (for example 202610) | `backend/app/modules/accounts/access.py:69`, `backend/app/modules/accounts/access.py:78`, `backend/app/modules/accounts/access.py:180`, `backend/app/modules/accounts/access.py:545` |
| Description | "Locks a month's books. Runs when a holder of Period Close › Approve approves." | `backend/app/modules/accounts/access.py:546` |
| Default stage | "Period close approver", approver rule "permission" with `accounts:period_close:approve`, mode "any" | `backend/app/modules/accounts/access.py:548`, `backend/app/modules/accounts/access.py:480` |
| Type settings | `require_permission` on, `allow_self_approval` on, `distinct_approvers` off | `backend/app/modules/accounts/access.py:542` |
| Data migration | An older stored workflow whose first stage was the "Finance Manager" flag stage is moved to the permission stage | `backend/app/modules/accounts/migrations.py:66` |

The engine creates the workflow row inactive on first use and the code states "every approval is OFF until an admin switches it on" (`backend/app/modules/organization/services/approval_engine.py:49`, `backend/app/modules/organization/services/approval_engine.py:52`). When the workflow is inactive the request is approved at once on submit with the requester as actor, which closes the month directly; the route's permission test (`period_close` Approve) still applies (`backend/app/modules/organization/services/approval_engine.py:825`, `backend/app/modules/organization/services/approval_engine.py:885`). The live state is an open question.

### 7.4 Closing: the checks of `close_period`

`close_period` refuses while anything dated in the month is still unposted, so a closed month holds every document that belongs to it (`backend/app/modules/accounts/service.py:1166`). The checks run in this order and the first one found stops the close.

| # | Check | Message | Source |
|---|---|---|---|
| 1 | The month has not ended: the last day is today or later | "<period> hasn't ended yet (it runs to <dd-Mon-YYYY>) — close a month only after its last day, once every document for it is in." | `backend/app/modules/accounts/service.py:1173`, `backend/app/modules/accounts/service.py:1174`, `backend/app/modules/accounts/service.py:1175` |
| 2 | A closing-stock valuation of the period is still `draft` | "Cannot close <period> — its closing-stock valuation is still a draft. Post it (Finance > Inventory) or cancel it first." | `backend/app/modules/accounts/service.py:1176`, `backend/app/modules/accounts/service.py:1180` |
| 3 | A vendor invoice with status `pending` and an invoice date in the month | "Cannot close <period> — vendor invoice '<invoice number>' is still pending (not posted). Post or cancel it first." | `backend/app/modules/accounts/service.py:1181`, `backend/app/modules/accounts/service.py:1185` |
| 4 | A sales invoice with status `pending` and an invoice date in the month | "Cannot close <period> — a draft sales invoice dated <dd-Mon-YYYY> for <amount> is still unposted. Post or cancel it first." | `backend/app/modules/accounts/service.py:1186`, `backend/app/modules/accounts/service.py:1190`, `backend/app/modules/accounts/service.py:1191` |
| 5 | A debit or credit note with status `pending` and a note date in the month | "Cannot close <period> — a <debit note|credit note> dated <dd-Mon-YYYY> is still unposted. Post or cancel it first." | `backend/app/modules/accounts/service.py:1192`, `backend/app/modules/accounts/service.py:1196` |
| 6 | A payment voucher with status `pending_approval` and a payment date in the month | "Cannot close <period> — a payment voucher dated <dd-Mon-YYYY> for <amount> is still waiting for approval. Get it approved or rejected first (My Approvals)." | `backend/app/modules/accounts/service.py:1197`, `backend/app/modules/accounts/service.py:1201` |
| 7 | A journal entry with status `draft` and a posting date in the month | "Cannot close <period> — a draft journal dated <dd-Mon-YYYY> is waiting to be posted. Post or discard it first." | `backend/app/modules/accounts/service.py:1203`, `backend/app/modules/accounts/service.py:1207` |
| 8 | The month is already closed | "Period <period> is already closed." | `backend/app/modules/accounts/service.py:1209`, `backend/app/modules/accounts/service.py:1211` |

A malformed period is caught earlier by `fiscal.period_bounds` with its own message (section 3.2) (`backend/app/modules/accounts/service.py:1173`). Each check reports the first matching record only, so a month with several open documents needs several attempts. The amounts in messages are formatted with thousands separators and two decimals.

When all checks pass the close row is created if needed and set to `closed`, with the closer, the time (UTC) and the notes; every cache row of the period is marked locked (`backend/app/modules/accounts/service.py:1212`, `backend/app/modules/accounts/service.py:1216`, `backend/app/modules/accounts/service.py:1219`, `backend/app/modules/accounts/service.py:1221`).

Not checked: bank reconciliation, depreciation run, GST set-off, foreign-currency revaluation, the order of months (an earlier month may stay open while a later one is closed), and whether the month lies inside a defined financial year.

### 7.5 The effect of a closed month

Any posting through the engine whose accounting period is closed is refused at `_check_period_open` with: "Period <YYYY-MM> is closed — cannot post. Ask someone with Finance › Period Close › Approve to reopen it (Finance › Journals › Period Close) if this posting is genuinely needed." A ledger whose cache row of that period is locked is refused with "Period <YYYY-MM> is locked for GL account '<code> — <name>' — cannot post." (`backend/app/modules/accounts/service.py:139`, `backend/app/modules/accounts/service.py:143`, `backend/app/modules/accounts/service.py:150`). The accounting period is the month of the posting date, so a document dated in a closed month cannot be posted, and a reversal dated in a closed month cannot be posted either; the default reversal date is today (`backend/app/modules/accounts/service.py:237`, `backend/app/modules/accounts/service.py:350`).

### 7.6 Reopening a period

`POST /accounts/period-close/{period}/reopen` needs `accounts:period_close:approve` and a `reason` (`backend/app/modules/accounts/routes/period_close.py:88`, `backend/app/modules/accounts/schemas/period_close.py:9`). The route comment states that the role matrix decides, not the portal-admin role (owner decision of 2026-11-14) (`backend/app/modules/accounts/routes/period_close.py:95`). There is no approval step and no notification: the permission is the control.

| Rule | Message | Source |
|---|---|---|
| The month has no close row, or is not closed | "Period <period> is not currently closed." | `backend/app/modules/accounts/service.py:1228`, `backend/app/modules/accounts/service.py:1230` |
| Reason empty | "A reason is required to reopen a closed period." | `backend/app/modules/accounts/service.py:1231`, `backend/app/modules/accounts/service.py:1232` |

A failure is returned as status 400 with the text (`backend/app/modules/accounts/routes/period_close.py:99`). On success the status is `open`, the reopen fields are filled, every cache row of the period is unlocked, and the audit row "<user> reopened accounting period <period>. Reason: <reason>" is written (`backend/app/modules/accounts/service.py:1234`, `backend/app/modules/accounts/service.py:1239`, `backend/app/modules/accounts/routes/period_close.py:103`).

### 7.7 Listing

`GET /accounts/period-close` (View on `period_close`) returns every period that has a row, newest first, plus an implicit open row for the current and the previous calendar month when they have none. Each row carries the closer and reopener names and the state of the latest approval request of that month (`backend/app/modules/accounts/routes/period_close.py:36`, `backend/app/modules/accounts/routes/period_close.py:53`, `backend/app/modules/accounts/routes/period_close.py:54`).

## 8. Year-end close

### 8.1 What it does

On the last day of the financial year every income and expense ledger is brought to zero and the net, the profit or loss of the year, is transferred to Retained Earnings (Reserves and Surplus). The next year's profit and loss starts from nothing, while the Balance Sheet carries the accumulated profit. The year is then marked closed (`backend/app/modules/accounts/services/closing.py:1`).

### 8.2 Preview

`GET /accounts/reports/year-end?fy_code=` (View on `year_end_close`) returns `fy_code`, `end_date`, `net_profit`, `status` and `closing_entry` (the entry number of the live closing voucher, or empty), plus `approval_entity_id` (the start year as an integer) and the state of the latest approval request (`backend/app/modules/accounts/routes/reports.py:105`, `backend/app/modules/accounts/routes/reports.py:110`, `backend/app/modules/accounts/services/closing.py:33`). The net profit in the preview is the sum, over every income and expense ledger, of credits minus debits dated from the year start to the year end, excluding entries of posting type `year_end` (`backend/app/modules/accounts/services/closing.py:35`, `backend/app/modules/accounts/services/closing.py:36`, `backend/app/modules/accounts/services/closing.py:37`).

The year code is looked up by probing 1 April of its start year. A text that does not start with a number gives "'<code>' isn't a financial year code — use e.g. 2026-27."; a probe that does not return the same code gives "Financial year <code> isn't set up — check Company Info > Financial Years." (`backend/app/modules/accounts/services/closing.py:20`, `backend/app/modules/accounts/services/closing.py:24`, `backend/app/modules/accounts/services/closing.py:26`, `backend/app/modules/accounts/services/closing.py:29`).

### 8.3 Closing the year

`POST /accounts/reports/year-end/close?fy_code=` needs `accounts:year_end_close:approve` (`backend/app/modules/accounts/routes/reports.py:115`). The flow is the same as the period close:

1. `submit_process` with the key `accounts.year_end_close`, entity id the start year of the code, title "Close financial year <code>", reference the code and context `fy_code`. An approver's own click approves at once (`backend/app/modules/accounts/routes/reports.py:121`, `backend/app/modules/accounts/access.py:192`, `backend/app/modules/accounts/access.py:276`). A bad code gives status 400: "'<code>' isn't a financial year code — use e.g. 2026-27." (`backend/app/modules/accounts/access.py:196`).
2. A pending request sends the event `year_close_requested` with the title "Closing financial year <code> waits for approval" and the message "<user> asked to close financial year <code>. Its approver must approve it (Approvals inbox or Finance › Reports › Year-end Close)." and answers status 202 with the pending body (`backend/app/modules/accounts/routes/reports.py:123`, `backend/app/modules/accounts/routes/reports.py:124`, `backend/app/modules/accounts/routes/reports.py:131`, `backend/app/core/events/accounts.py:51`).
3. When approved, `close_financial_year` runs and the audit row "<user> closed financial year <code> (<number>)." is written. The route answers `journal_entry_id` and `entry_number` of the closing voucher (`backend/app/modules/accounts/access.py:467`, `backend/app/modules/accounts/access.py:474`, `backend/app/modules/accounts/access.py:475`, `backend/app/modules/accounts/routes/reports.py:132`).

The approval type is `accounts.year_end_close`, label "Financial year close", entity type `accounts_year_end_close`, URL `/dashboard/finance/reports`, description "Transfers the year's profit to reserves and closes the FY. Runs when a holder of Year-end Close › Approve approves.", default stage "Year-end close approver" (permission `accounts:year_end_close:approve`, mode "any"), type settings as for the period close (`backend/app/modules/accounts/access.py:71`, `backend/app/modules/accounts/access.py:80`, `backend/app/modules/accounts/access.py:556`, `backend/app/modules/accounts/access.py:558`, `backend/app/modules/accounts/access.py:560`).

### 8.4 `close_financial_year`

The service checks and posts as follows (`backend/app/modules/accounts/services/closing.py:50`).

| Step | Rule or message | Source |
|---|---|---|
| Already closed | "Financial year <code> has already been closed." (a live posted `year_end` entry of that year exists that is not a reversal) | `backend/app/modules/accounts/services/closing.py:54`, `backend/app/modules/accounts/services/closing.py:55`, `backend/app/modules/accounts/services/closing.py:43` |
| Pending documents of the year | For purchase invoices, sales invoices and debit/credit notes with status `pending` dated inside the year: "<n> <purchase invoice|sales invoice|debit/credit note>(s) dated in <code> are still unposted — post or cancel them before closing the year." | `backend/app/modules/accounts/services/closing.py:56`, `backend/app/modules/accounts/services/closing.py:61` |
| Draft journals | "<n> draft journal(s) dated in <code> are still waiting — post or discard them first." | `backend/app/modules/accounts/services/closing.py:62`, `backend/app/modules/accounts/services/closing.py:65` |
| Nothing to close | No income or expense ledger has a balance: "No income or expense balances in <code> — nothing to close." | `backend/app/modules/accounts/services/closing.py:77`, `backend/app/modules/accounts/services/closing.py:78` |

The lines (`backend/app/modules/accounts/services/closing.py:67`):

- For every ledger of type revenue or expense, the balance (debits minus credits) is taken over all postings of the books up to the year end (the totals are read with no start date). A ledger with a non-zero balance gets one line that brings it to zero: a credit of the amount when the balance is a debit, a debit when it is a credit, with the remark "Year-end close <code>".
- The net profit is the negative sum of those balances, rounded to two decimals. When it is not zero, one line posts to the ledger of the role `retained_earnings`: a credit for a profit, a debit for a loss, with the remark "Profit for <code> transferred" or "Loss for <code> transferred".
- The voucher is posted by `post_journal_entry` with posting date the year end date, posting type `year_end`, voucher type `journal` (so a JV number), the description "Year-end close <code> — net profit|loss <amount> to Retained Earnings", and the user as creator (`backend/app/modules/accounts/services/closing.py:84`).

All engine gates apply to the closing voucher: the year must still be open, the year end date must be after the lock date, the month of the year end must not be a closed period, and the unique index allows one live close per year (`backend/app/modules/accounts/models/journal_entry.py:54`). After posting, the year record's status is set to `closed` when the year is a defined record; a derived year has no record and stores no status (`backend/app/modules/accounts/services/closing.py:87`, `backend/app/modules/accounts/services/closing.py:90`).

### 8.5 Reopening a year

`POST /accounts/reports/year-end/reopen?fy_code=&reason=` needs `accounts:year_end_close:approve`; there is no approval step. The route comment states that the role matrix decides, not the portal-admin role (owner decision of 2026-11-14) (`backend/app/modules/accounts/routes/reports.py:136`, `backend/app/modules/accounts/routes/reports.py:139`). `reopen_financial_year` (`backend/app/modules/accounts/services/closing.py:95`):

1. Finds the live closing voucher; if none: "Financial year <code> hasn't been closed."
2. Sets the year record's status to `open`.
3. Reverses the closing voucher through `reverse_journal_entry` with the year end date as the reversal date and the reason given. The reversal is a new `year_end` entry (a JV number) that restores every income and expense balance; the original becomes `reversed`, so a new close is possible (`backend/app/modules/accounts/services/closing.py:107`, `backend/app/modules/accounts/services/closing.py:44`).

An empty reason is refused by the reversal: "Give a reason for the reversal — it goes on the audit trail." The route writes the audit row "<user> reopened financial year <code>: <reason>" and answers `journal_entry_id` and `entry_number` of the reversal (`backend/app/modules/accounts/service.py:340`, `backend/app/modules/accounts/routes/reports.py:143`, `backend/app/modules/accounts/routes/reports.py:145`). The reversal also passes the engine gates, so a lock date on or after the year end, or a closed accounting month at the year end, blocks it with the standard messages.

From the Journals screen a year-end voucher cannot be reversed directly: "<number> is a year end entry and can't be reversed from Journals — use Reports > Year-end > Reopen — that also reopens the financial year." (`backend/app/modules/accounts/routes/journal_entries.py:43`, `backend/app/modules/accounts/routes/journal_entries.py:63`).

### 8.6 Effect on the statements

Statements that show profit and loss exclude entries of posting type `year_end`, so a closed year's Statement of Profit & Loss stays readable (`backend/app/modules/accounts/reports.py:24`, `backend/app/modules/accounts/reports.py:26`, `backend/app/modules/accounts/reports.py:190`). Until a year is closed, the Balance Sheet shows the accumulated surplus inside Reserves and Surplus; the close moves it into Retained Earnings (`backend/app/modules/accounts/reports.py:230`).

## 9. Supporting documents (proof)

Every entry in the books needs proof that an auditor can ask for. `services/proof.py` answers "does the document have proof?" and applies the Finance › Settings › Supporting documents rules at the point the document would reach the books (`backend/app/modules/accounts/services/proof.py:1`). Files are `FinanceAttachment` rows, with the bytes stored in SharePoint (`backend/app/modules/accounts/services/proof.py:5`).

| Function | Rule | Message | Source |
|---|---|---|---|
| `proof_count`, `proof_counts` | Count of files of a document type and id that are not deleted | none | `backend/app/modules/accounts/services/proof.py:21`, `backend/app/modules/accounts/services/proof.py:28` |
| `ensure_vendor_invoice_proof` | A purchase invoice cannot be submitted or posted without the vendor's bill. Opening-balance bills are exempt | "Attach the vendor's bill to purchase invoice '<number>' first — open it in Finance › Purchase, Supporting documents › Upload. Without the bill copy the GST input credit can't be defended. (Finance › Settings › Supporting documents makes this compulsory.)" (status 400) | `backend/app/modules/accounts/services/proof.py:38`, `backend/app/modules/accounts/services/proof.py:44` |
| `ensure_journal_proof` | A manual journal cannot be submitted or posted without its working | "Attach the working or approval behind this journal first — open the draft in Finance › Journals, Supporting documents › Upload. (Finance › Settings › Supporting documents makes this compulsory.)" (status 400) | `backend/app/modules/accounts/services/proof.py:50`, `backend/app/modules/accounts/services/proof.py:56` |
| `payment_proof_required` | True when the voucher type is vendor, customer, expense or other receipt (a contra is exempt), the payment switch is on, and the amount is above the threshold | none (the payment form raises its own text) | `backend/app/modules/accounts/services/proof.py:16`, `backend/app/modules/accounts/services/proof.py:61` |
| `staged_payment_files` | The files a user staged for a voucher they are about to save; any missing or not theirs gives status 400 | "One of the files attached to this voucher is no longer waiting to be saved (removed, or already used on another voucher). Remove it from the Supporting documents list, upload it again and save." | `backend/app/modules/accounts/services/proof.py:68`, `backend/app/modules/accounts/services/proof.py:80` |

The four switches live in the Finance settings (`backend/app/modules/accounts/settings.py:45`):

| Setting key | Label | Type | Default in code | Source |
|---|---|---|---|---|
| `proof_required_purchase_invoice` | Vendor bill compulsory on purchase invoices | switch | on | `backend/app/modules/accounts/settings.py:45` |
| `proof_required_journal` | Working compulsory on manual journals | switch | on | `backend/app/modules/accounts/settings.py:48` |
| `proof_required_payment` | Proof compulsory on payments & receipts | switch | off | `backend/app/modules/accounts/settings.py:51` |
| `proof_required_payment_above` | Payment proof needed above (₹) | decimal, minimum 0 | 0 (every voucher) | `backend/app/modules/accounts/settings.py:54` |

The live values are settings; they are an open question. The purchase-invoice and payment rules are described where those documents are described: [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md) and [payments-and-payment-runs.md](payments-and-payment-runs.md). The journal rule is used by [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) section 7.2. The proof section on a journal is the feature `journal_vouchers.proof` (view, create, delete) ("Files behind a manual journal (working, approval mail): see / open them, upload, and delete your own while the document is still unposted.") (`backend/app/core/features/accounts.py:18`, `backend/app/core/features/accounts.py:35`).

## 10. Key-date open items

`services/key_date.py` rebuilds what was open on a past date, for the aging and open-item reports. A bill counts as open on the key date when its posting journal is dated on or before the key date and the bill was not yet cancelled by then; the amount that was open is its total less only the allocations made on or before the key date. Credits (receipts and payments on account, advances, unadjusted notes, manual journal credits) are rebuilt the same way, so that for every party the sum of open bills as of the date minus the sum of open credits as of the date equals the party balance on that date (`backend/app/modules/accounts/services/key_date.py:1`).

| Function | Rule | Source |
|---|---|---|
| `documents_as_of(party_type, party_id, as_of)` | Vendor invoices or sales invoices with status `posted` or `cancelled`, with a journal, invoice date on or before the key date, optionally for one party; kept when live on the date (below); amount due is the total less allocations dated on or before the date; only an amount above 0.005 is listed | `backend/app/modules/accounts/services/key_date.py:80`, `backend/app/modules/accounts/services/key_date.py:98`, `backend/app/modules/accounts/services/key_date.py:108` |
| `_live_on(status, journal id, posted dates, reversal dates, fallback, as_of)` | Not live without a journal or when its posting date is after the key date. A `posted` document is live. A cancelled document is live only if its reversing journal is dated after the key date | `backend/app/modules/accounts/services/key_date.py:46` |
| `credits_as_of` payments | Vendor or customer payment vouchers with status `posted` or `cancelled`, with a journal, dated on or before the key date and live on it; available is the amount less allocations whose source type is payment or advance and dated on or before the date | `backend/app/modules/accounts/services/key_date.py:119`, `backend/app/modules/accounts/services/key_date.py:129`, `backend/app/modules/accounts/services/key_date.py:131` |
| `credits_as_of` notes | Debit notes for vendors, credit notes for customers, same live test, less allocations with source type `party_note` | `backend/app/modules/accounts/services/key_date.py:139`, `backend/app/modules/accounts/services/key_date.py:148` |
| `credits_as_of` journal credits | Lines of posted or reversed manual journals (posting type in the manual types, no reference document, not a reversal) naming the party, on the debit side for a vendor or the credit side for a customer, dated on or before the date and not reversed on or before it; available is the line amount less allocations with source type `journal` | `backend/app/modules/accounts/services/key_date.py:155`, `backend/app/modules/accounts/services/key_date.py:160`, `backend/app/modules/accounts/services/key_date.py:165`, `backend/app/modules/accounts/services/key_date.py:166` |

The functions are used when the aging or open-item service is asked for a date earlier than today; for today or later it reads the current balances instead (`backend/app/modules/accounts/services/outstanding.py:46`, `backend/app/modules/accounts/services/outstanding.py:47`, `backend/app/modules/accounts/services/outstanding.py:81`). The aging report routes pass `as_of` as the key date ("bills open on that date, at the amount due then") (`backend/app/modules/accounts/routes/reports.py:73`, `backend/app/modules/accounts/routes/reports.py:76`). The module states a known limit: an allocation released after the key date (a cancelled voucher, an un-allocated set-off) leaves no trace, because its row is deleted; a voucher cancelled after the key date therefore shows as an unapplied credit on the key date, so the party net still ties to the ledger, while the bill it had settled shows as open (`backend/app/modules/accounts/services/key_date.py:11`). Receivables reporting is described in [receivables-and-collections.md](receivables-and-collections.md).

## 11. Routes

All routes are under `/api/v1`. The generated route list is [Accounts API](../../03-reference/api/accounts.md).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/accounts/period-close` | View on `period_close` | List periods with approval state | `backend/app/modules/accounts/routes/period_close.py:36` |
| POST `/accounts/period-close/{period}/close` | `accounts:period_close:approve` | Submit and, for an approver, execute the close. Status 202 when pending | `backend/app/modules/accounts/routes/period_close.py:59` |
| POST `/accounts/period-close/{period}/reopen` | `accounts:period_close:approve` | Reopen a closed period with a reason | `backend/app/modules/accounts/routes/period_close.py:88` |
| GET `/accounts/reports/year-end` | View on `year_end_close` | Preview of a year's close, query `fy_code` | `backend/app/modules/accounts/routes/reports.py:105` |
| POST `/accounts/reports/year-end/close` | `accounts:year_end_close:approve` | Submit and, for an approver, execute the year close, query `fy_code`. Status 202 when pending | `backend/app/modules/accounts/routes/reports.py:115` |
| POST `/accounts/reports/year-end/reopen` | `accounts:year_end_close:approve` | Reopen a closed year, query `fy_code` and `reason` | `backend/app/modules/accounts/routes/reports.py:136` |
| POST `/accounts/opening-balances` | `accounts:opening_balances:edit` | Post the opening voucher | `backend/app/modules/accounts/routes/account_setup.py:216` |
| GET `/accounts/setup` | App access `accounts` | Years, current year, warnings | `backend/app/modules/accounts/routes/account_setup.py:31` |
| GET `/accounts/gl-accounts/{id}/balance` | App access `accounts` | Cached balance and lock flag of a ledger for a period | `backend/app/modules/accounts/routes/gl_accounts.py:97` |
| POST `/accounts/maintenance/rebuild-balances` | App access, admin role | Rebuild the cache | `backend/app/modules/accounts/routes/account_setup.py:230` |
| GET, POST, PATCH, DELETE `/organization/company/financial-years` | Organization feature `info.financial_years` view or edit | Maintain financial years | `backend/app/modules/organization/routes/company.py:625`, `backend/app/modules/organization/routes/company.py:631`, `backend/app/modules/organization/routes/company.py:649`, `backend/app/modules/organization/routes/company.py:682` |

The response of the period list carries `id`, `accounting_period`, `status`, closer and reopener ids and names, times, notes, reason and the approval state (`backend/app/modules/accounts/schemas/period_close.py:13`).

## 12. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See the Period Close tab | `accounts:period_close:view` | None | `backend/app/modules/accounts/routes/period_close.py:39` |
| Close a month | `accounts:period_close:approve` (the Period Close tab carries view, edit and approve; the route checks approve) | None | `backend/app/core/permission_registry.py:264`, `backend/app/modules/accounts/routes/period_close.py:65` |
| Reopen a month | `accounts:period_close:approve` | None | `backend/app/modules/accounts/routes/period_close.py:93` |
| See the year-end close preview | `accounts:year_end_close:view` | None | `backend/app/modules/accounts/routes/reports.py:106` |
| Close or reopen a year | `accounts:year_end_close:approve` (the tab carries view and approve) | None | `backend/app/core/permission_registry.py:285`, `backend/app/modules/accounts/routes/reports.py:116`, `backend/app/modules/accounts/routes/reports.py:138` |
| Post opening balances | `accounts:opening_balances:edit` (the tab carries view, edit and import) | None | `backend/app/core/permission_registry.py:258`, `backend/app/modules/accounts/routes/account_setup.py:218` |
| Maintain financial years and lock date | Organization feature `info.financial_years` edit | None | `backend/app/modules/organization/routes/company.py:632` |
| Rebuild the balance cache | App access plus the `admin` role | None | `backend/app/modules/accounts/routes/account_setup.py:234` |

The feature file states that "Period close / year-end close have no features: closing and reopening are the tab's Approve grant" (`backend/app/core/features/accounts.py:10`). An approver of a close request is whoever the workflow's stage names; being a portal admin does not allow approving (`backend/app/modules/organization/services/approval_engine.py:978`).

## 13. Links to other modules

| Reads from / writes to | What | Source |
|---|---|---|
| Organization, Financial Years | The ledger reads year dates, status and lock date; the year-end close writes the status; the Organization routes check the books before status changes and deletes | `backend/app/modules/accounts/services/closing.py:87`, `backend/app/modules/organization/routes/company.py:597` |
| Finance, Inventory | A draft closing-stock valuation blocks the period close | `backend/app/modules/accounts/service.py:1176` |
| Finance, Purchase, Sales, Notes, Payments | Pending vendor invoices, sales invoices, notes and payment vouchers dated in the month block the period close | `backend/app/modules/accounts/service.py:1181`, `backend/app/modules/accounts/service.py:1186`, `backend/app/modules/accounts/service.py:1192`, `backend/app/modules/accounts/service.py:1197` |
| Approval engine | Period close and year-end close are approval types; their approvals are decided in the Approvals inbox or on the Finance screens | `backend/app/modules/accounts/access.py:544`, `backend/app/modules/accounts/access.py:556` |
| Notifications | Events `period_close_requested`, `period_closed`, `year_close_requested` | `backend/app/core/events/accounts.py:46`, `backend/app/core/events/accounts.py:51`, `backend/app/core/events/accounts.py:78` |
| Fixed assets | The depreciation run uses the same period-end approval pattern with the entity id year x 100 + month | `backend/app/modules/accounts/access.py:70`, `backend/app/modules/accounts/access.py:550` |
| Outstanding and aging | Key-date functions; opening bills appear as open items | `backend/app/modules/accounts/services/outstanding.py:48`, `backend/app/modules/accounts/services/opening.py:90` |

## 14. Rules and limits

The messages are listed beside their rule above. Summary of the rules a user meets, with the section that has the text:

- A posting needs a financial year that covers its date, open and past the lock date (section 3.3).
- A posting needs an open accounting month (section 7.5).
- A month can be closed only after its last day and only when no draft or unposted document of the month remains (section 7.4).
- A closed month is reopened with a reason by a holder of Period Close Approve; there is no limit on how often (section 7.6).
- A year can be closed once; it is reopened by reversing its closing voucher (section 8).
- Opening balances can be posted once, balanced, and cannot name control, income or expense ledgers (section 5.3).
- A defined financial year cannot be deleted while it is closed or holds posted journals (section 3.4).

## 15. Code observations

1. **Year-end preview and close read different ranges.** The preview sums income and expense from the year start to the year end and excludes year-end entries; the close takes each ledger's balance from the beginning of the books to the year end with no exclusion. They agree when every earlier year has been closed. If an earlier year was never closed, the close posts that year's balances too while the preview shows this year only (`backend/app/modules/accounts/services/closing.py:36`, `backend/app/modules/accounts/services/closing.py:68`).
2. **Probe date of the year lookup.** The year-end code finds the year by 1 April of the start year in its code. A defined year whose code starts in one calendar year but does not contain 1 April of that year would be reported as "isn't set up" even though it is defined (`backend/app/modules/accounts/services/closing.py:26`, `backend/app/modules/accounts/services/closing.py:29`).
3. **Derived years cannot be marked closed.** When no year is defined, a year-end close posts the voucher but cannot store a closed status, because there is no record. A derived year is always status "open" with no lock date, so the year gate never stops postings in it. Ordinary postings are stopped only where the month is a closed period; the unique year-end index stops only a second live `year_end` entry (`backend/app/modules/accounts/services/closing.py:87`, `backend/app/modules/accounts/services/fiscal.py:33`, `backend/app/modules/accounts/models/journal_entry.py:54`).
4. **Legacy status "locked".** The Organization update route says an unchanged legacy value such as "locked" must not break an edit, and the gate blocks only "closed". A year left with another status is not stopped (`backend/app/modules/organization/routes/company.py:660`, `backend/app/modules/accounts/services/fiscal.py:62`).
5. **Unused year fields.** `fiscal_year_code`, `period_closing_rule` and `number_series_reset` are stored and returned but nothing in `backend/app` reads them, and the year code of vouchers is always derived from the dates (`backend/app/modules/organization/models/company_financial_year.py:16`, `backend/app/modules/organization/models/company_financial_year.py:19`, `backend/app/modules/organization/models/company_financial_year.py:20`, `backend/app/modules/accounts/services/fiscal.py:26`).
6. **Checklist wording versus code.** The year-end banner asks for closing stock, depreciation to the last month and the GST set-off for March; the code checks only pending invoices, notes and draft journals of the year (`frontend/src/app/dashboard/finance/reports/page.tsx:681`, `backend/app/modules/accounts/services/closing.py:56`, `backend/app/modules/accounts/services/closing.py:62`). The year close does not check pending payment vouchers, which the month close does (`backend/app/modules/accounts/service.py:1197`).
7. **Close by month is not sequential.** An earlier month can stay open while a later one closes, and a posting into the earlier month still adjusts the cached balances of the later closed month, because the roll-forward ignores the lock flag; the statements are unaffected as they read the journal lines (`backend/app/modules/accounts/services/balances.py:41`, `backend/app/modules/accounts/services/balances.py:6`).
8. **Button labels that cannot appear.** On the Period Close tab and the Year-end Close tab the flags `closesDirectly` and `canClose` are the same permission, so the labels "Request close of <month>", "Close requested", "Request year-end close" and the close sheet's confirm button "Request Close" (shown when `closesDirectly` is false) are unreachable; the button always reads "Close <month>" or "Close financial year" for a user who sees it (`frontend/src/app/dashboard/finance/ledger/page.tsx:111`, `frontend/src/app/dashboard/finance/ledger/page.tsx:995`, `frontend/src/app/dashboard/finance/reports/page.tsx:191`, `frontend/src/app/dashboard/finance/reports/page.tsx:192`).
9. **Period list empty text.** The empty text "No period has been closed yet." shows only before the list has loaded or when loading fails (the list starts empty and the error is set in `load`); once loaded it cannot show, because the list route always adds the current and previous month (`frontend/src/app/dashboard/finance/ledger/page.tsx:930`, `frontend/src/app/dashboard/finance/ledger/page.tsx:941`, `frontend/src/app/dashboard/finance/ledger/page.tsx:1017`, `backend/app/modules/accounts/routes/period_close.py:49`). The period selector offers only the last 18 months, so an older closed month appears in the table but cannot be chosen in the selector (`frontend/src/app/dashboard/finance/ledger/page.tsx:919`).
10. **Period close with workflow inactive.** The close executes at once for any holder of Approve when the workflow row is inactive, as the engine approves on submit with the requester as actor; with the workflow active, the requester may approve their own request because `allow_self_approval` is on for process types (`backend/app/modules/accounts/access.py:542`, `backend/app/modules/organization/services/approval_engine.py:885`).
11. **Reopen has no second pair of eyes.** Reopening a month or a year needs only the Approve permission, with no approval request, no event and no notification beyond the audit row (`backend/app/modules/accounts/routes/period_close.py:97`, `backend/app/modules/accounts/routes/reports.py:141`).
12. **Reopen keeps the old close details.** After a reopen the row still shows the previous closer and notes, and the table prints them for an open month (`backend/app/modules/accounts/service.py:1234`, `frontend/src/app/dashboard/finance/ledger/page.tsx:1025`).
13. **Opening voucher date.** The route accepts any date that passes the year gate; the label says "first day of books" but the code does not test it. The success text says "Party bills now show in outstanding and aging", which is true because the bill rows are created in the same call (`backend/app/modules/accounts/services/opening.py:82`, `backend/app/modules/accounts/services/opening.py:90`).
14. **Opening bills carry no tax and no GST registration data.** Their GST amounts are zero (`backend/app/modules/accounts/services/opening.py:92`, `backend/app/modules/accounts/services/opening.py:102`).
15. **Stale comment.** The balance model describes closing as a later phase that "ever sets this True; dormant until then", but close now sets it (`backend/app/modules/accounts/models/gl_balance.py:27`, `backend/app/modules/accounts/service.py:1221`).
16. **Organization check after a year reopen.** The "has a posted year-end closing entry" test in the Organization route does not exclude the reversal posted by a year reopen (also of type `year_end`), whereas the Accounts test excludes reversals; the two can disagree after a reopen (`backend/app/modules/organization/routes/company.py:604`, `backend/app/modules/accounts/services/closing.py:44`).
17. **Year reopen takes the reason from the query string.** `fy_code` and `reason` of the year reopen route are query parameters, not a body (`backend/app/modules/accounts/routes/reports.py:137`).

## 16. Not built or switched off

- No automatic close of a period or year and no scheduled job for either; both are user actions (no entry in the Finance events or jobs for it) (`backend/app/core/events/accounts.py:46`).
- No bank-reconciliation, depreciation, GST or revaluation precondition on the period close (section 7.4).
- No sequencing of periods and no "special" or adjustment periods (section 3.2).
- No second approval step on reopening a period or a year (observation 11).
- No import of opening balances: the Opening Balances tab lists an `import` action in the role matrix, with no route (`backend/app/core/permission_registry.py:258`).
- No separate account for a "closed" status of a derived year (observation 3).

## Open questions

1. **Are the approvals "Accounting period close" and "Financial year close" switched on in production?** The code creates workflow rows inactive, in which case a close executes at once for any holder of Approve. The live state is set in Organization > Approval workflows. Checked: `backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/accounts/access.py:544`.
2. **Which year statuses exist in live data?** The gate blocks only "closed". Whether any year holds another value (for example "locked") cannot be seen from the code. Checked: `backend/app/modules/accounts/services/fiscal.py:62`, `backend/app/modules/organization/routes/company.py:661`.
3. **Are the proof switches changed from their defaults?** The code defaults are on for purchase invoices and journals, off for payments. The live values are Finance settings. Checked: `backend/app/modules/accounts/settings.py:45`.
4. **Has the opening voucher been posted, and on which date?** The code allows one live opening voucher; whether it exists in production is not visible from the code. Checked: `backend/app/modules/accounts/services/opening.py:32`.
5. **Intended meaning of the unused year fields.** `period_closing_rule` and `number_series_reset` are stored with no effect. The owner should say whether to implement or remove them. Checked: grep of `backend/app` for the three field names.
6. **Should the year-end banner checks be enforced in code?** The screen asks for closing stock, depreciation and the March GST set-off before a close; the code does not check them. Checked: `backend/app/modules/accounts/services/closing.py:50`.
