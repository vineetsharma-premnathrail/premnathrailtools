---
doc_id: ERP-MOD-FIN-011
title: Finance - Banking, bank reconciliation and cash position
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, treasury users, approvers, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, backend/app/modules/accounts/routes/bank_accounts.py, backend/app/modules/accounts/routes/bank_statements.py, backend/app/modules/accounts/routes/bank_reconciliations.py, backend/app/modules/accounts/routes/cash_position.py, backend/app/modules/accounts/routes/liquidity_forecast.py, backend/app/modules/accounts/services/bank_statements.py, backend/app/modules/accounts/services/bank_statement_formats.py, backend/app/modules/accounts/services/cash_position.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/models/bank_account.py, backend/app/modules/accounts/models/bank_statement.py, backend/app/modules/accounts/models/bank_reconciliation.py, backend/app/modules/accounts/models/cash_forecast_item.py, backend/app/modules/accounts/access.py, backend/app/core/features/accounts_b.py, backend/app/core/permission_registry.py, frontend/src/app/dashboard/finance/banking/, frontend/src/app/dashboard/finance/masters/page.tsx, frontend/src/components/finance/BankStatementPanel.tsx, frontend/src/components/finance/CashPositionTab.tsx
---

# Finance - Banking, bank reconciliation and cash position

This document covers the bank and cash account master, the bank/cash book view, the bank reconciliation statement (BRS), the import and matching of bank statement files, and the cash position (liquidity forecast) with its planned cash items. The bank guarantee register shares the Bank & Cash screen and is described in [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md). The ledger itself is described in [general-ledger-and-accounts.md](general-ledger-and-accounts.md). Payment and receipt vouchers, which this area clears, are described in [payments-and-payment-runs.md](payments-and-payment-runs.md). Period locks are described in [period-close-and-fiscal.md](period-close-and-fiscal.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [scheduled jobs](../../03-reference/scheduled-jobs.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

This is the Finance step at the end of the core flow (Dispatch > Commissioning > Machine > Service > Finance). Money received from customers and paid to vendors is recorded as vouchers on a bank or cash account. This area then proves the books against the bank: a bank account is linked to its own ledger, the bank's statement is compared with that ledger, and each voucher is marked as cleared by the bank on a date. It also looks forward: the cash position lays expected receipts and payments into weekly buckets (`backend/app/modules/accounts/services/cash_position.py:1`, `backend/app/modules/accounts/models/bank_account.py:15`).

Nothing in this area posts a journal on its own, with one exception: booking a statement line creates a voucher through the normal voucher service (section 5, "Booking a statement line") (`backend/app/modules/accounts/services/bank_statements.py:300`).

## 2. Screens and tabs

Every Finance screen shows the Finance navigation. Bank & Cash is one page at `/dashboard/finance/banking` with the sub-tabs listed in the table below. A sub-tab shows only when the person may view its permission-matrix tab (`frontend/src/app/dashboard/finance/banking/page.tsx:31`, `frontend/src/app/dashboard/finance/banking/page.tsx:35`, `frontend/src/components/finance/FinanceNav.tsx:22`).

| Sub-tab | Permission-matrix tab | Purpose | Main actions | Source |
|---|---|---|---|---|
| Accounts | `bank_book` | Cards of the active bank and cash accounts with book balance and ledger code; totals "Total at Bank", "Total Cash in Hand", "Total Liquid Funds" | Click a total to filter by kind; "Open bank book" or "Open cash book" jumps to the book | `frontend/src/app/dashboard/finance/banking/page.tsx:114`, `frontend/src/app/dashboard/finance/banking/page.tsx:127` |
| Bank / Cash Book | `bank_book` | The linked ledger of one account between two dates with opening, receipts (Dr), payments (Cr), running balance and closing | Pick account, From, To, "Show"; a row opens the voucher | `frontend/src/app/dashboard/finance/banking/page.tsx:165`, `frontend/src/app/dashboard/finance/banking/page.tsx:205` |
| Reconciliation (BRS) | `reconciliation` | History of reconciliations; the open reconciliation with its summary, the Bank Statement Lines panel and the uncleared vouchers | "+ Start reconciliation", Import statement, Run Auto-match, Match, Book, Unmatch, "Mark N as Cleared", "Complete Reconciliation" | `frontend/src/app/dashboard/finance/banking/page.tsx:273`, `frontend/src/components/finance/BankStatementPanel.tsx:50` |
| Liquidity Forecast | `liquidity` | Weekly cash position table, drill-down, planned cash items | Horizon selector, click an amount, "+ Add planned item", Edit, Delete | `frontend/src/components/finance/CashPositionTab.tsx:32`, `frontend/src/components/finance/CashPositionTab.tsx:186` |
| Guarantees & EMD | `guarantees` | Bank guarantee register | See [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md) | `frontend/src/app/dashboard/finance/banking/page.tsx:107` |

The Accounts tab rides on the bank book permission because it shows ledger balances (`frontend/src/app/dashboard/finance/banking/page.tsx:33`). The page reads `?tab=guarantees`, `?tab=liquidity` or `?tab=reconciliation` to open a sub-tab directly (`frontend/src/app/dashboard/finance/banking/page.tsx:40`, `frontend/src/app/dashboard/finance/banking/page.tsx:87`).

Bank and cash accounts are created and edited on a different page: Finance > Masters, section "Bank & cash accounts" (button "+ New Account"), on the permission-matrix tab `bank_cash_accounts` (`frontend/src/app/dashboard/finance/masters/page.tsx:947`, `frontend/src/app/dashboard/finance/masters/page.tsx:1028`).

### Screen details

**Accounts tab.** Shows the banner "Balances are the book balance" and, when accounts exist, three stat cards. A card with no active accounts shows "No active bank or cash accounts. Add one under Finance → Masters → Bank & Cash." The balance is written as an amount with "Dr" (positive) or "Cr" (negative, an overdraft); a balance under 0.005 shows "0.00" (`frontend/src/app/dashboard/finance/banking/page.tsx:54`, `frontend/src/app/dashboard/finance/banking/page.tsx:133`). Only accounts with status `active` are loaded (`frontend/src/app/dashboard/finance/banking/page.tsx:74`).

**Bank / Cash Book tab.** The default range is the first of the current month to today. The tab reads the ledger statement of the account's linked ledger (`accountsApi.getGLLedger`). When the account has no linked ledger the tab shows "<name> has no GL ledger linked, so it has no book. Link one under Finance → Masters → Bank Accounts." For a cash account the banner adds that cash can never go negative (`frontend/src/app/dashboard/finance/banking/page.tsx:167`, `frontend/src/app/dashboard/finance/banking/page.tsx:177`, `frontend/src/app/dashboard/finance/banking/page.tsx:202`). The ledger statement endpoint itself belongs to the general ledger and is not part of this document.

**Reconciliation (BRS) tab.** Shows a banner explaining outstanding cheques and deposits in transit, the "+ Start reconciliation" button when the person may create, the history table (Bank Account, Statement Date, Book, Statement, Difference, Status), and the open reconciliation. The open reconciliation shows a summary block, then the Bank Statement Lines panel when the person may view bank statements, then, while the reconciliation is `in_progress`, the list of uncleared vouchers with tick boxes, the "Bank (clearing) date - blank = statement date" field, "Mark N as Cleared" and "Complete Reconciliation" (`frontend/src/app/dashboard/finance/banking/page.tsx:378`, `frontend/src/app/dashboard/finance/banking/page.tsx:431`, `frontend/src/app/dashboard/finance/banking/page.tsx:443`, `frontend/src/app/dashboard/finance/banking/page.tsx:451`).

The summary block has these lines, in this order: "Balance as per books", "Add: cheques issued, not yet paid by bank", "Less: deposits not yet credited by bank", "Expected balance as per bank", "Balance as per bank statement", and "Difference (must be 0 to complete)" or "Difference (reconciled)" (`frontend/src/app/dashboard/finance/banking/page.tsx:432`, `frontend/src/app/dashboard/finance/banking/page.tsx:438`). The Complete button is disabled until the difference is under 0.01 in absolute value, with the hover text "The difference must be zero before the reconciliation can be completed." The confirm dialog is titled "Complete this reconciliation?" with the message "The BRS is locked as a record of this statement date. Vouchers ticked as cleared stay cleared." (`frontend/src/app/dashboard/finance/banking/page.tsx:375`, `frontend/src/app/dashboard/finance/banking/page.tsx:501`, `frontend/src/app/dashboard/finance/banking/page.tsx:542`).

The start sheet is titled "Start a reconciliation". It asks for Bank account (bank accounts only), Statement date (default today) and "Statement closing balance (₹)". The client refuses an empty bank with "Pick the bank account whose statement you are reconciling." and an empty balance with "Enter the closing balance shown on the bank statement for the statement date." (`frontend/src/app/dashboard/finance/banking/page.tsx:325`, `frontend/src/app/dashboard/finance/banking/page.tsx:326`, `frontend/src/app/dashboard/finance/banking/page.tsx:395`).

**Bank Statement Lines panel.** Header "Bank Statement Lines" with three counters (Unmatched, Matched, Booked). Buttons "Import statement" (create right) and "Run Auto-match" (edit right, shown only while there are unmatched lines), both only while the reconciliation is in progress. Filter "All lines" or "Only unmatched". Each unmatched line offers "Match" and "Book"; each matched or booked line offers "Unmatch" (while in progress and with edit right). Each imported statement shows file name, date range, line count, closing balance and a "Remove" link (delete right, in progress only) (`frontend/src/components/finance/BankStatementPanel.tsx:131`, `frontend/src/components/finance/BankStatementPanel.tsx:143`, `frontend/src/components/finance/BankStatementPanel.tsx:167`, `frontend/src/components/finance/BankStatementPanel.tsx:179`, `frontend/src/components/finance/BankStatementPanel.tsx:217`). The remove dialog is titled "Remove this statement?" with the message "Its lines are deleted. Nothing in the books changes. You can import the file again afterwards." (`frontend/src/components/finance/BankStatementPanel.tsx:232`).

The import sheet is titled "Import bank statement". It has the field "Bank format" (default `generic`, or the last format used for the account), the file picker "Statement file (CSV / XLSX)" restricted to `.csv,.xlsx,.txt`, the hint "Lines dated after <statement date> are refused; lines already imported from an earlier file are skipped." and the button "Import & auto-match". An empty file picker gives "Pick the statement file (CSV or XLSX) downloaded from the bank." (`frontend/src/components/finance/BankStatementPanel.tsx:86`, `frontend/src/components/finance/BankStatementPanel.tsx:150`, `frontend/src/components/finance/BankStatementPanel.tsx:160`, `frontend/src/components/finance/BankStatementPanel.tsx:161`). After import the panel shows a notice with the counts per method and the warnings returned by the server (`frontend/src/components/finance/BankStatementPanel.tsx:92`).

The Match dialog lists uncleared vouchers in the line's direction, with a running total "Picked X of Y" and the Match button enabled only when the total equals the line amount to the paisa. If exactly one candidate has the exact amount it is pre-ticked (`frontend/src/components/finance/BankStatementPanel.tsx:254`, `frontend/src/components/finance/BankStatementPanel.tsx:260`, `frontend/src/components/finance/BankStatementPanel.tsx:273`). The Book dialog is titled "Book debit of ..." or "Book credit of ..." and has "What is it?", "Ledger", "Cost centre", "Narration" and the button "Post & clear" (`frontend/src/components/finance/BankStatementPanel.tsx:332`, `frontend/src/components/finance/BankStatementPanel.tsx:334`).

**Liquidity Forecast tab.** Described in section 7.

## 3. Bank and cash accounts

A bank or cash account is a row of `bank_accounts`. Its balance is never stored: the balance shown anywhere is the balance of the linked ledger, and the column `current_balance` is a legacy column that nothing writes. `opening_balance` is informational; the real opening figure is posted through the Opening Balance voucher (`backend/app/modules/accounts/models/bank_account.py:15`, `backend/app/modules/accounts/models/bank_account.py:23`).

### Fields

| Field | Type and rule | Source |
|---|---|---|
| `account_kind` | `bank` or `cash`. A cash account is a cash box or petty cash, has no bank fields and cannot go negative | `backend/app/modules/accounts/models/bank_account.py:11`, `backend/app/modules/accounts/models/bank_account.py:26` |
| `bank_name` | Up to 150 characters, required. For a cash account it holds the display name | `backend/app/modules/accounts/models/bank_account.py:28` |
| `account_no` | Up to 50 characters, unique across all accounts, optional in the schema, required for a bank account | `backend/app/modules/accounts/models/bank_account.py:29` |
| `account_holder_name`, `branch_name`, `ifsc_code` | Free text (150, 150, 20 characters) | `backend/app/modules/accounts/models/bank_account.py:30` |
| `currency` | Up to 10 characters, default `INR` | `backend/app/modules/accounts/models/bank_account.py:33` |
| `opening_balance`, `current_balance` | Money, default 0 | `backend/app/modules/accounts/models/bank_account.py:34` |
| `gl_account_id` | The linked ledger, required on creation | `backend/app/modules/accounts/models/bank_account.py:36`, `backend/app/modules/accounts/routes/bank_accounts.py:76` |
| `status` | Default `active`. Values named in code: `active`, `inactive`, `closed` | `backend/app/modules/accounts/models/bank_account.py:8`, `backend/app/modules/accounts/models/bank_account.py:37` |

### Rules

| Rule | Message or behaviour | Source |
|---|---|---|
| Kind must be bank or cash | 400 "Account kind must be 'bank' or 'cash'." | `backend/app/modules/accounts/routes/bank_accounts.py:27` |
| A bank account needs its number | 400 "A bank account needs its account number." (checked when the payload carries `account_no`) | `backend/app/modules/accounts/routes/bank_accounts.py:29` |
| Account numbers are unique | 409 "Account no. '<no>' already exists". The number is trimmed first | `backend/app/modules/accounts/routes/bank_accounts.py:30`, `backend/app/modules/accounts/routes/bank_accounts.py:36` |
| The ledger must be an asset posting ledger | 400 "Link an asset posting ledger (under Bank Accounts or Cash-in-Hand)." | `backend/app/modules/accounts/routes/bank_accounts.py:41` |
| One ledger per account | 409 "Ledger '<code> — <name>' is already linked to another bank/cash account — each account needs its own ledger, or the two balances merge." | `backend/app/modules/accounts/routes/bank_accounts.py:47` |
| A ledger is required on creation | 400 "Link the GL ledger this account posts to — its balance in the books is that ledger's balance." | `backend/app/modules/accounts/routes/bank_accounts.py:77` |
| The ledger cannot change once vouchers exist | 409 "This account already has vouchers, so its ledger can't change — past entries would stay on the old ledger." (any voucher where the account is the main or the counter account) | `backend/app/modules/accounts/routes/bank_accounts.py:98`, `backend/app/modules/accounts/routes/bank_accounts.py:101` |
| An account with vouchers cannot be deleted | 409 "'<name>' has vouchers, so it can't be deleted — set its status to closed instead." | `backend/app/modules/accounts/routes/bank_accounts.py:121` |
| Cash cannot go below zero | A vendor payment, expense or contra from a cash account that would take the cash ledger below zero is refused: "'<name>' has only <available> on <date>; paying <amount> would make cash negative. Record the cash withdrawal/receipt first (a contra or receipt voucher)." Banks are not checked. The check is skipped when a voucher is created held for approval and runs again when the held voucher is posted (`backend/app/modules/accounts/services/vouchers.py:295`, `backend/app/modules/accounts/services/vouchers.py:407`). | `backend/app/modules/accounts/services/vouchers.py:57`, `backend/app/modules/accounts/services/vouchers.py:296` |

The masters form refuses a missing name, account number (bank only) or ledger with "Fill in the <list>." before sending (`frontend/src/app/dashboard/finance/masters/page.tsx:993`).

### Routes

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/bank-accounts` | App access `accounts` only. The code comment says pickers on many Finance tabs read this list | List with optional `status` and `account_kind` filters, ordered by kind then bank name. Each row carries the ledger code and the book balance as of today | `backend/app/modules/accounts/routes/bank_accounts.py:51`, `backend/app/modules/accounts/routes/bank_accounts.py:58`, `backend/app/modules/accounts/routes/bank_accounts.py:65` |
| `POST /accounts/bank-accounts` | Tab `bank_cash_accounts`, action `create` | Create. `current_balance` is set to 0 | `backend/app/modules/accounts/routes/bank_accounts.py:69`, `backend/app/modules/accounts/routes/bank_accounts.py:73` |
| `PATCH /accounts/bank-accounts/{id}` | Tab `bank_cash_accounts`, action `edit` | Update. The schema does not carry `opening_balance` | `backend/app/modules/accounts/routes/bank_accounts.py:85`, `backend/app/modules/accounts/schemas/bank_account.py:18` |
| `DELETE /accounts/bank-accounts/{id}` | Tab access plus `ensure_can_delete`: Delete on `bank_cash_accounts`; admins delete anything; the table has no creator column so any holder of Delete may delete | Delete when no voucher exists | `backend/app/modules/accounts/routes/bank_accounts.py:109`, `backend/app/modules/accounts/routes/bank_accounts.py:118`, `backend/app/core/permissions.py:139` |

The book balance of an account is `account_balance` of its ledger as of the given date: the sum of debits minus credits of journal lines in status `posted` or `reversed` dated on or before the date. A reversed entry still counts, and its reversal cancels it (`backend/app/modules/accounts/service.py:1252`, `backend/app/modules/accounts/services/balances.py:104`, `backend/app/modules/accounts/services/balances.py:91`, `backend/app/modules/accounts/models/journal_entry.py:12`). An account with no linked ledger reports 0 (`backend/app/modules/accounts/service.py:1254`).

## 4. Bank reconciliation (BRS)

### Concept

A reconciliation is one comparison of the bank's closing balance on a statement date with the books. It is recorded in `bank_reconciliations` with the statement date, the statement balance the user typed, a snapshot of the book balance, and a status (`backend/app/modules/accounts/models/bank_reconciliation.py:12`).

Outstanding cheques and deposits in transit are not stored. They are computed at read time from voucher sides that touch the bank account and had not been cleared by the bank on the statement date (`backend/app/modules/accounts/service.py:1283`).

### Status values

| Status | Meaning | Source |
|---|---|---|
| `in_progress` | Open. Vouchers can be ticked, statements imported and matched. The book balance is read live | `backend/app/modules/accounts/models/bank_reconciliation.py:9`, `backend/app/modules/accounts/service.py:1304` |
| `completed` | Locked. The book balance is frozen at completion. Only one reconciliation per bank account can be `in_progress` at a time | `backend/app/modules/accounts/service.py:1415`, `backend/app/modules/accounts/service.py:1333` |

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `in_progress` | `POST /accounts/bank-reconciliations` | `backend/app/modules/accounts/service.py:1339` |
| `in_progress` | `completed` | `POST /accounts/bank-reconciliations/{id}/complete`, when every imported line is explained and the difference is under 0.01 | `backend/app/modules/accounts/service.py:1393`, `backend/app/modules/accounts/service.py:1416` |

There is no way back from `completed` to `in_progress` and no delete route for a reconciliation in the code read (`backend/app/modules/accounts/routes/bank_reconciliations.py:47`).

### Voucher sides

`voucher_sides` returns every voucher side that touches the bank account, in status `posted`, dated on or before the date, ordered by date then id. A voucher can appear twice for one account only if the account is both its main and its counter account (which a contra forbids). For the main account (`bank_account_id`) the direction is `out` when the voucher type is `vendor`, `expense`, `contra` or `employee`, otherwise `in`. For the counter account (`counter_bank_account_id`, the receiving side of a contra) the direction is always `in`. Unless `include_cleared` is set only sides whose reconciliation status is `pending` are returned (`backend/app/modules/accounts/service.py:1249`, `backend/app/modules/accounts/service.py:1259`, `backend/app/modules/accounts/service.py:1270`, `backend/app/modules/accounts/service.py:1275`).

Each voucher has two sets of reconciliation columns, one for the main side (`reconciliation_status`, `bank_reconciliation_id`, `cleared_date`) and one for the counter side (`counter_reconciliation_status`, `counter_bank_reconciliation_id`, `counter_cleared_date`). The status is `pending` until cleared and `reconciled` afterwards (`backend/app/modules/accounts/models/payment_transaction.py:100`, `backend/app/modules/accounts/models/payment_transaction.py:102`, `backend/app/modules/accounts/models/payment_transaction.py:106`).

### Summary arithmetic

`compute_reconciliation_summary` works as follows (`backend/app/modules/accounts/service.py:1283`).

1. Take every voucher side up to the statement date, including cleared ones.
2. Keep a side as outstanding when it is still `pending`, or has no cleared date, or was cleared after the statement date. This judges by the clearing date, so a completed reconciliation keeps its figures after later statements clear its outstanding items (`backend/app/modules/accounts/service.py:1290`, `backend/app/modules/accounts/service.py:1296`).
3. `outstanding_cheques` is the sum of the amounts of outstanding `out` sides. `deposits_in_transit` is the sum for `in` sides (`backend/app/modules/accounts/service.py:1298`).
4. The book balance is the stored snapshot, except while the reconciliation is `in_progress`, when it is read live as the ledger balance on the statement date. A bank charge or interest voucher dated back to the statement date is therefore counted (`backend/app/modules/accounts/service.py:1303`).
5. `reconciled_balance` = book balance + outstanding cheques - deposits in transit, rounded to 2 decimals. `difference` = statement balance - reconciled balance (`backend/app/modules/accounts/service.py:1312`, `backend/app/modules/accounts/service.py:1313`).

The response returns `book_balance`, `outstanding_cheques`, `deposits_in_transit`, `reconciled_balance` and `difference` (`backend/app/modules/accounts/service.py:1315`).

### Routes

All routes are under `/accounts/bank-reconciliations`. Every route that takes an id loads the record, answers 404 "Bank reconciliation #<id> doesn't exist — it may have been removed. Refresh the Reconciliation list." when it is missing, and then applies the role's data scope with `ensure_in_scope` (`backend/app/modules/accounts/routes/bank_reconciliations.py:24`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/bank-reconciliations` | Tab `reconciliation` (view). Result filtered by the role's data scope | List, optional `bank_account_id`, newest statement date first, each with the computed summary and the bank label "<bank> — <account no>" | `backend/app/modules/accounts/routes/bank_reconciliations.py:47`, `backend/app/modules/accounts/routes/bank_reconciliations.py:41` |
| `GET /{id}` | Tab `reconciliation` (view), data scope | One reconciliation with its summary | `backend/app/modules/accounts/routes/bank_reconciliations.py:60` |
| `GET /{id}/unreconciled-payments` | Tab `reconciliation` (view), data scope | Pending voucher sides up to the statement date, each with direction and a party name (vendor, else customer, else narration) | `backend/app/modules/accounts/routes/bank_reconciliations.py:70`, `backend/app/modules/accounts/routes/bank_reconciliations.py:96` |
| `POST /accounts/bank-reconciliations` | Tab `reconciliation`, action `create` | Start a reconciliation (`bank_account_id`, `statement_date`, `statement_balance`). Answers 201. Audit entry `created` | `backend/app/modules/accounts/routes/bank_reconciliations.py:101`, `backend/app/modules/accounts/routes/bank_reconciliations.py:116` |
| `POST /{id}/reconcile-payments` | Tab `reconciliation`, action `edit` | Mark the given vouchers cleared on `cleared_date` (default the statement date). Audit entry `payments_matched` | `backend/app/modules/accounts/routes/bank_reconciliations.py:122`, `backend/app/modules/accounts/routes/bank_reconciliations.py:137` |
| `POST /{id}/complete` | Feature `completion`, action `approve` on tab `reconciliation` (inherits tab `edit` until a role is customised) | Complete. Audit entry `completed` | `backend/app/modules/accounts/routes/bank_reconciliations.py:143`, `backend/app/core/features/accounts_b.py:27` |

A service `ValueError` becomes 400 with its text (`backend/app/modules/accounts/routes/bank_reconciliations.py:112`).

### Rules that block a user

| Action | Rule and message | Source |
|---|---|---|
| Start | Bank account must exist: "Bank account not found." | `backend/app/modules/accounts/service.py:1328` |
| Start | A cash account is refused: "Cash accounts aren't reconciled against a bank statement — count the cash and compare it with the cash book instead." | `backend/app/modules/accounts/service.py:1330` |
| Start | The account needs a ledger: "Bank account '<name>' has no GL ledger linked — set one under Finance > Masters > Bank Accounts first." | `backend/app/modules/accounts/service.py:1332` |
| Start | One open reconciliation per account: "A reconciliation for statement date <dd-Mon-yyyy> is still in progress on this account — complete it first." | `backend/app/modules/accounts/service.py:1337` |
| Start | The statement balance is rounded to 2 decimals and the book balance snapshot is the ledger balance on the statement date | `backend/app/modules/accounts/service.py:1340`, `backend/app/modules/accounts/service.py:1343` |
| Tick vouchers | Only an in-progress reconciliation: "This reconciliation is '<status>' — only an in-progress reconciliation can have payments matched." | `backend/app/modules/accounts/service.py:1356` |
| Tick vouchers | At least one id: "No payments selected." | `backend/app/modules/accounts/service.py:1358` |
| Tick vouchers | Clearing date not after the statement date: "The bank (clearing) date can't be after the statement date — it would not be on this statement." | `backend/app/modules/accounts/service.py:1361` |
| Tick vouchers | Unknown ids: "Payment(s) not found: [ids]" | `backend/app/modules/accounts/service.py:1367` |
| Tick vouchers | A cancelled or held voucher: "Voucher '<no>' is <status> — a cancelled voucher never reached the bank and can't be ticked as cleared." | `backend/app/modules/accounts/service.py:1370` |
| Tick vouchers | Voucher dated after the statement: "Voucher '<no>' is dated <date>, after this statement (<date>) — match it on the next statement." | `backend/app/modules/accounts/service.py:1372` |
| Tick vouchers | Clearing date before the voucher date: "Voucher '<no>' is dated <date> — the bank can't clear it before that." | `backend/app/modules/accounts/service.py:1374` |
| Tick vouchers | Already cleared: "Payment '<no>' is already reconciled." | `backend/app/modules/accounts/service.py:1377`, `backend/app/modules/accounts/service.py:1383` |
| Tick vouchers | Voucher on another bank account: "Payment '<no>' belongs to a different bank account than this reconciliation." | `backend/app/modules/accounts/service.py:1388` |
| Complete | Already completed: "This reconciliation is already completed." | `backend/app/modules/accounts/service.py:1398` |
| Complete | Open statement lines: "Cannot complete — <n> imported bank statement line(s) are still unmatched. Match each to its voucher, or book it (bank charges, interest) from the Statement Lines panel first." | `backend/app/modules/accounts/service.py:1404` |
| Complete | Difference of 0.01 or more: "Cannot complete — reconciliation is off by <difference>. Tick the vouchers the bank has cleared, and book anything on the statement that isn't in the books yet (bank charges, interest) as a voucher first." | `backend/app/modules/accounts/service.py:1409`, `backend/app/modules/accounts/service.py:1410` |
| Cancel a voucher | A cleared voucher cannot be cancelled: "Voucher '<no>' has been reconciled with the bank statement — it actually went through the bank, so record a fresh reverse voucher instead of cancelling." | `backend/app/modules/accounts/services/vouchers.py:805` |

Completion takes a row lock on the reconciliation, recomputes the summary, stores the frozen book balance, and sets `completed_by_id` and `completed_at` (`backend/app/modules/accounts/service.py:1394`, `backend/app/modules/accounts/service.py:1415`).

The data scope of a reconciliation is registered with the creator as owner (`created_by_id`) (`backend/app/modules/accounts/access.py:97`). The Reconciliation list shows a scope note when the list is empty (`frontend/src/app/dashboard/finance/banking/page.tsx:511`).

## 5. Bank statement import and matching

### Flow

The module header describes the intended flow: an in-progress reconciliation, an uploaded statement file read through a coded bank template, auto-match, manual match or booking of what is left, then completion (which also needs every line matched or booked). Matching never changes a voucher's amount or ledger. It only marks the voucher side as cleared by the bank, on the line's value date, exactly as ticking it on the BRS screen does (`backend/app/modules/accounts/services/bank_statements.py:1`).

### Statement and line data

`accounts_bank_statements` holds one uploaded file: bank account, reconciliation, format key (30 characters), file name (255), first and last value date, balance of the first and last line when the file has a balance column, line count, number of skipped duplicates and the uploader (`backend/app/modules/accounts/models/bank_statement.py:23`).

`accounts_bank_statement_lines` holds one row of a statement (`backend/app/modules/accounts/models/bank_statement.py:48`).

| Column | Meaning | Source |
|---|---|---|
| `line_number` | Position within the new lines of its file, starting at 1 | `backend/app/modules/accounts/services/bank_statements.py:107` |
| `txn_date`, `value_date` | Transaction date (optional) and value date (required) | `backend/app/modules/accounts/models/bank_statement.py:59` |
| `description`, `reference`, `cheque_number` | Text; reference up to 120, cheque number up to 50 characters | `backend/app/modules/accounts/models/bank_statement.py:61` |
| `debit`, `credit` | The bank's view of our account: debit = money out of our account, credit = money in | `backend/app/modules/accounts/models/bank_statement.py:49`, `backend/app/modules/accounts/models/bank_statement.py:64` |
| `balance` | Running balance from the file, if any | `backend/app/modules/accounts/models/bank_statement.py:66` |
| `dedup_key` | SHA-256 of account, date, amounts, reference, cheque number, first 80 characters of the description and balance | `backend/app/modules/accounts/services/bank_statement_formats.py:108` |
| `match_status` | `unmatched`, `matched` or `booked` | `backend/app/modules/accounts/models/bank_statement.py:16` |
| `match_method` | `utr`, `cheque`, `amount_date`, `manual` or `booked` | `backend/app/modules/accounts/models/bank_statement.py:20` |
| `matched_payments` | JSON list of `{payment_id, side}` where side is `main` or `counter` | `backend/app/modules/accounts/models/bank_statement.py:74` |
| `booked_payment_id` | The voucher created by Book | `backend/app/modules/accounts/models/bank_statement.py:76` |
| `amount`, `direction` | Properties: the debit if positive, otherwise the credit; direction `out` when the debit is above 0, else `in` | `backend/app/modules/accounts/models/bank_statement.py:82`, `backend/app/modules/accounts/models/bank_statement.py:87` |

### Supported statement file formats

The code reads CSV and XLSX files. The coded templates are in `FORMATS`; a new bank layout is a new entry in the code, not admin data (`backend/app/modules/accounts/services/bank_statement_formats.py:1`).

**File types** (`backend/app/modules/accounts/services/bank_statement_formats.py:115`).

| Extension (case-insensitive) | Handling |
|---|---|
| `.xlsx`, `.xlsm` | Opened with the Excel reader, read-only, values only (formulas are not evaluated; cached values are used). Only the first worksheet is read. A file that cannot be opened: "'<file>' couldn't be opened as an Excel workbook — save it again as .xlsx (or export the statement as CSV) and upload that." |
| `.xls` | Refused: "'<file>' is an old .xls workbook — open it in Excel and save it as .xlsx or CSV, then upload again." |
| Any other name (including `.csv` and `.txt`) | Read as delimited text. Encodings tried in order: `utf-8-sig`, `cp1252`, `latin-1`. The delimiter is sniffed from the first 4096 characters among comma, semicolon, tab and pipe; if the sniffer fails, the Excel comma dialect is used |

The upload limit is 5 MiB. Reading stops at the limit and answers 413 "'<file>' is larger than <n>, the most one import can take. Split it into smaller files (fewer rows each) and import them one by one." An xlsx that unpacks to far more than its size is refused through the shared import check (`backend/app/modules/accounts/routes/bank_statements.py:26`, `backend/app/modules/accounts/routes/bank_statements.py:88`, `backend/app/modules/accounts/routes/bank_statements.py:89`, `backend/app/core/import_limits.py:25`, `backend/app/core/import_limits.py:41`). The web file picker accepts `.csv,.xlsx,.txt` only (`frontend/src/components/finance/BankStatementPanel.tsx:161`).

An empty file answers "The uploaded file is empty." An unknown format key answers "Unknown statement format '<key>'. Pick one of: generic, hdfc, sbi, icici, axis, canara." (`backend/app/modules/accounts/services/bank_statement_formats.py:214`, `backend/app/modules/accounts/services/bank_statement_formats.py:217`).

**Bank templates.** Each template lists, per field, the header names that bank uses. Header names are compared after lower-casing and replacing every run of characters other than letters and digits by one space, so "Chq./Ref.No." matches "chq ref no" (`backend/app/modules/accounts/services/bank_statement_formats.py:83`). The "Source" column below is the template entry.

| Key | Label shown in the picker | Header names per field | Date formats tried first | Notes | Source |
|---|---|---|---|---|---|
| `generic` | "Generic (Date, Description, Reference, Debit, Credit, Balance)" | See the generic table below | All default formats | "Any CSV/XLSX with a header row; one Amount column + a Dr/Cr column also works." | `backend/app/modules/accounts/services/bank_statement_formats.py:36`, `backend/app/modules/accounts/services/bank_statement_formats.py:50` |
| `hdfc` | "HDFC Bank — NetBanking statement" | txn_date: `date`. description: `narration`. reference: `chq ref no`, `chq./ref.no.`. value_date: `value dt`, `value date`. debit: `withdrawal amt`, `withdrawal amt.`. credit: `deposit amt`, `deposit amt.`. balance: `closing balance` | `%d/%m/%y`, `%d/%m/%Y` | "Chq./Ref.No. is matched as both the UTR and the cheque number." (there is no `cheque_number` column in the template; the reference is read for both purposes by the matcher) | `backend/app/modules/accounts/services/bank_statement_formats.py:52` |
| `sbi` | "State Bank of India — account statement" | txn_date: `txn date`. value_date: `value date`. description: `description`. reference: `ref no cheque no`, `ref no./cheque no.`. debit: `debit`. credit: `credit`. balance: `balance` | `%d %b %Y`, `%d-%b-%Y`, `%d/%m/%Y`, `%d-%m-%Y` | none | `backend/app/modules/accounts/services/bank_statement_formats.py:57` |
| `icici` | "ICICI Bank — detailed statement" | value_date: `value date`. txn_date: `transaction date`. cheque_number: `cheque number`. description: `transaction remarks`. debit: `withdrawal amount inr`, `withdrawal amount`. credit: `deposit amount inr`, `deposit amount`. balance: `balance inr`, `balance` | `%d/%m/%Y`, `%d-%m-%Y`, `%d-%b-%Y` | none | `backend/app/modules/accounts/services/bank_statement_formats.py:61` |
| `axis` | "Axis Bank — account statement" | txn_date: `tran date`. value_date: `value date`, `tran date`. cheque_number: `chqno`, `chq no`. description: `particulars`. debit: `dr`, `debit`. credit: `cr`, `credit`. balance: `bal`, `balance` | `%d-%m-%Y`, `%d/%m/%Y` | none | `backend/app/modules/accounts/services/bank_statement_formats.py:66` |
| `canara` | "Canara Bank / PNB / BoB (Date, Particulars, Cheque, Debit, Credit, Balance)" | txn_date: `txn date`, `transaction date`, `date`. value_date: `value date`, `txn date`, `date`. description: `particulars`, `description`, `narration`. cheque_number: `cheque no`, `chq no`, `instrument id`. reference: `ref no`, `reference`. debit: `debit`, `withdrawal`. credit: `credit`, `deposit`. balance: `balance` | All default formats | none | `backend/app/modules/accounts/services/bank_statement_formats.py:70` |

**Generic template headers.**

| Field | Accepted header names | Source |
|---|---|---|
| `value_date` (required) | `value date`, `value dt`, `valuedate`, `date`, `txn date`, `transaction date`, `tran date`, `posting date` | `backend/app/modules/accounts/services/bank_statement_formats.py:37` |
| `txn_date` | `txn date`, `transaction date`, `tran date`, `posting date`, `date` | `backend/app/modules/accounts/services/bank_statement_formats.py:38` |
| `description` | `description`, `narration`, `particulars`, `transaction remarks`, `remarks`, `details`, `transaction details` | `backend/app/modules/accounts/services/bank_statement_formats.py:39` |
| `reference` | `reference`, `ref no`, `reference no`, `utr`, `utr no`, `ref no cheque no`, `chq ref no`, `transaction id`, `ref` | `backend/app/modules/accounts/services/bank_statement_formats.py:40` |
| `cheque_number` | `cheque no`, `cheque number`, `chq no`, `chqno`, `instrument no`, `cheque` | `backend/app/modules/accounts/services/bank_statement_formats.py:41` |
| `debit` | `debit`, `withdrawal`, `withdrawals`, `withdrawal amt`, `withdrawal amount`, `dr`, `debit amount`, `withdrawal amount inr` | `backend/app/modules/accounts/services/bank_statement_formats.py:42` |
| `credit` | `credit`, `deposit`, `deposits`, `deposit amt`, `deposit amount`, `cr`, `credit amount`, `deposit amount inr` | `backend/app/modules/accounts/services/bank_statement_formats.py:43` |
| `balance` | `balance`, `closing balance`, `running balance`, `bal`, `balance inr`, `available balance` | `backend/app/modules/accounts/services/bank_statement_formats.py:44` |
| `amount` | `amount`, `transaction amount`, `amount inr` | `backend/app/modules/accounts/services/bank_statement_formats.py:45` |
| `drcr` | `dr cr`, `drcr`, `type`, `cr dr`, `debit credit` | `backend/app/modules/accounts/services/bank_statement_formats.py:46` |

The default date formats, tried after the template's own, are `%d/%m/%Y`, `%d/%m/%y`, `%d-%m-%Y`, `%d-%m-%y`, `%d.%m.%Y`, `%d.%m.%y`, `%Y-%m-%d`, `%d %b %Y`, `%d-%b-%Y`, `%d-%b-%y`, `%d %b %y`, `%d %B %Y`, `%d/%b/%Y`, `%Y/%m/%d`. A real date or datetime cell from Excel is used as it is. A text value shaped `YYYY-MM-DD <time>` is cut at the space (`backend/app/modules/accounts/services/bank_statement_formats.py:22`, `backend/app/modules/accounts/services/bank_statement_formats.py:143`, `backend/app/modules/accounts/services/bank_statement_formats.py:153`).

**How a file is parsed** (`backend/app/modules/accounts/services/bank_statement_formats.py:212`).

1. The header row is searched in the first 40 rows, so bank preambles (account name, period) are skipped. A row qualifies when it maps a date column and either a debit or credit column, or an amount column. A column is used by one field only, but `txn_date` does not reserve its column. Fields are mapped in the order the template lists them. In the templates that list `txn_date` before `value_date` (`hdfc`, `sbi`, `axis`, `canara`), one date column is read as both dates. In `generic`, `value_date` is listed first and takes the column, so `txn_date` stays unmapped when the file has a single Date column. If only `txn_date` is found it is used as the value date too (`backend/app/modules/accounts/services/bank_statement_formats.py:185`, `backend/app/modules/accounts/services/bank_statement_formats.py:198`, `backend/app/modules/accounts/services/bank_statement_formats.py:202`). When no row qualifies: "No header row matching the '<label>' layout was found in the first 40 rows. The file needs a date column (e.g. <names>) and Debit/Credit (or Amount) columns. Check you picked the right bank format, or use 'Generic'." (`backend/app/modules/accounts/services/bank_statement_formats.py:207`).
2. Each later row is read. Fully blank rows are skipped. A row whose value date cannot be parsed is skipped when its text contains `total`, `closing`, `opening`, `end of`, `statement summary` or `balance b/f` (footer rows); otherwise it is an error "row <n>: '<value>' isn't a date" (`backend/app/modules/accounts/services/bank_statement_formats.py:228`, `backend/app/modules/accounts/services/bank_statement_formats.py:236`, `backend/app/modules/accounts/services/bank_statement_formats.py:238`). A row with an empty date is skipped (`backend/app/modules/accounts/services/bank_statement_formats.py:240`). An unreadable transaction date becomes empty (`backend/app/modules/accounts/services/bank_statement_formats.py:242`).
3. Amounts. With debit or credit columns, each is read and made positive. With one amount column, a Dr/Cr marker from the `drcr` column or from a trailing "Dr" or "Cr" in the amount decides the side; with no marker a negative amount is a debit, otherwise a credit (`backend/app/modules/accounts/services/bank_statement_formats.py:247`, `backend/app/modules/accounts/services/bank_statement_formats.py:252`, `backend/app/modules/accounts/services/bank_statement_formats.py:255`). A cell may carry a trailing "Cr" or "Dr", brackets for a negative, and thousands separators; every character except digits, dot and minus is dropped, so a comma-grouped Indian figure "1,23,456.50 Cr" reads as 123456.5 (`backend/app/modules/accounts/services/bank_statement_formats.py:162`). A dash alone is empty (`backend/app/modules/accounts/services/bank_statement_formats.py:170`).
4. A row with both debit and credit filled is an error "row <n>: both debit (<x>) and credit (<y>) are filled". A row with neither is skipped as an information row (`backend/app/modules/accounts/services/bank_statement_formats.py:259`, `backend/app/modules/accounts/services/bank_statement_formats.py:262`).
5. A balance with a trailing "Dr" is stored negative (`backend/app/modules/accounts/services/bank_statement_formats.py:265`).
6. Reference is cut to 120 characters and the cheque number to 50 (`backend/app/modules/accounts/services/bank_statement_formats.py:273`).
7. Errors are collected. At most five are shown: "The statement couldn't be read: <errors>; and <n> more. Fix those rows (or pick the right bank format) and upload again." No usable row: "The statement has a header row but no transaction lines with a debit or credit amount." (`backend/app/modules/accounts/services/bank_statement_formats.py:277`, `backend/app/modules/accounts/services/bank_statement_formats.py:281`).

Normalisation helpers for matching: `norm_ref` upper-cases and keeps only letters and digits; `norm_cheque` is `norm_ref` with leading zeros removed (`backend/app/modules/accounts/services/bank_statement_formats.py:87`, `backend/app/modules/accounts/services/bank_statement_formats.py:92`).

### Import rules

`import_statement` runs these checks in order (`backend/app/modules/accounts/services/bank_statements.py:75`).

| Check | Message | Source |
|---|---|---|
| Reconciliation must exist and be in progress | "Bank reconciliation #<id> doesn't exist — refresh the Reconciliation list." or "The reconciliation for <dd-Mon-yyyy> is already completed — statement lines can only be imported or matched while it is in progress. Start a new reconciliation for the next statement." | `backend/app/modules/accounts/services/bank_statements.py:49`, `backend/app/modules/accounts/services/bank_statements.py:51` |
| Parse the file | Messages above | `backend/app/modules/accounts/services/bank_statements.py:79` |
| No line after the statement date | "<n> line(s) are dated after this reconciliation's statement date (<date>), the first on <date>. Download the statement only up to <date>, or start the reconciliation with the statement's own closing date." | `backend/app/modules/accounts/services/bank_statements.py:81`, `backend/app/modules/accounts/services/bank_statements.py:84` |
| Skip lines already imported for this bank account | Every line already known: "Every line in '<file>' (<n>) was already imported for <bank> — nothing new to add." The check is across all reconciliations of the same bank account | `backend/app/modules/accounts/services/bank_statements.py:89`, `backend/app/modules/accounts/services/bank_statements.py:95` |

The statement row is stored with the first and last value date and the balance of the first and last parsed line that has a balance. `line_count` is the number of new lines and `skipped_duplicates` the number skipped (`backend/app/modules/accounts/services/bank_statements.py:97`, `backend/app/modules/accounts/services/bank_statements.py:102`). The file name is cut to 255 characters (`backend/app/modules/accounts/services/bank_statements.py:100`).

Two warnings can come back with a successful import: "<n> line(s) were already imported from an earlier file and were skipped." and, when the file's last date equals the statement date and its closing balance differs from the typed statement balance by 0.01 or more, "The file's closing balance (<x> on <date>) differs from the statement balance entered on this reconciliation (<y>). Check the figure you entered." (`backend/app/modules/accounts/services/bank_statements.py:117`, `backend/app/modules/accounts/services/bank_statements.py:118`).

### Auto-match

Auto-match works only on unmatched lines of an in-progress reconciliation, oldest value date first. A voucher "fits" a line when the direction is the same, the amounts agree within 0.005 and the voucher date is on or before the line's value date. The voucher pool is the same as the uncleared vouchers of the reconciliation (`voucher_sides` up to the statement date) (`backend/app/modules/accounts/services/bank_statements.py:142`, `backend/app/modules/accounts/services/bank_statements.py:147`, `backend/app/modules/accounts/services/bank_statements.py:167`).

A voucher is taken once. The passes run in the order of the table below, each marking a line only when exactly one voucher qualifies (`backend/app/modules/accounts/services/bank_statements.py:176`).

| Pass | Method key | Condition | Source |
|---|---|---|---|
| 1 | `utr` | The normalised voucher reference is at least 6 characters and equals the normalised line reference, or is contained in it (line reference at least 6 characters), or is contained in the normalised description | `backend/app/modules/accounts/services/bank_statements.py:186`, `backend/app/modules/accounts/services/bank_statements.py:194` |
| 2 | `cheque` | The normalised voucher cheque number (leading zeros removed) equals the line's cheque number or its reference after the same normalisation | `backend/app/modules/accounts/services/bank_statements.py:198`, `backend/app/modules/accounts/services/bank_statements.py:203` |
| 3 | `amount_date` | The voucher is dated no more than 10 days before the value date (`AMOUNT_DATE_WINDOW_DAYS`) and is the only candidate for the line, and no other line has it as a candidate | `backend/app/modules/accounts/services/bank_statements.py:36`, `backend/app/modules/accounts/services/bank_statements.py:206`, `backend/app/modules/accounts/services/bank_statements.py:218` |

The result is a count per method plus `ambiguous` (a line with more than one possible voucher in pass 3) and `unmatched` (no candidate in pass 3). Lines left in either state need manual matching. An empty list of unmatched lines returns zeros at once (`backend/app/modules/accounts/services/bank_statements.py:172`, `backend/app/modules/accounts/services/bank_statements.py:220`).

Clearing a line (`_clear`) marks the voucher sides cleared through `mark_payments_reconciled` with the line's value date as the bank date, sets the line to `matched` (or `booked`), stores the method, the `matched_payments` list with the side (`counter` when the voucher's counter account is this bank), the user and the time (`backend/app/modules/accounts/services/bank_statements.py:153`).

### Manual match, unmatch, candidates

| Action | Rule and message | Source |
|---|---|---|
| Candidates | Uncleared vouchers in the line's direction dated on or before the value date, exact amounts first, then closest amount, then newest. The API adds party name and `exact_amount` | `backend/app/modules/accounts/services/bank_statements.py:227`, `backend/app/modules/accounts/services/bank_statements.py:238`, `backend/app/modules/accounts/routes/bank_statements.py:115` |
| Match | Line must be unmatched: "Statement line <n> is already <status> — unmatch it first to change what it clears." | `backend/app/modules/accounts/services/bank_statements.py:245` |
| Match | At least one voucher: "Pick the voucher(s) this statement line clears." (the API also requires a non-empty list) | `backend/app/modules/accounts/services/bank_statements.py:249`, `backend/app/modules/accounts/schemas/bank_statement.py:6` |
| Match | Voucher must be an uncleared voucher of this account up to the statement date: "Voucher <no> isn't an uncleared voucher of this bank account dated on or before <date> — it may already be cleared, cancelled or on another account." | `backend/app/modules/accounts/services/bank_statements.py:257` |
| Match | Direction: "Voucher <no> moves money the other way — this line is a payment / withdrawal." or "... a receipt / deposit." | `backend/app/modules/accounts/services/bank_statements.py:261` |
| Match | Date: "Voucher <no> is dated <date>, after the line's value date <date> — the bank can't have cleared it yet." | `backend/app/modules/accounts/services/bank_statements.py:263` |
| Match | Sum must equal the line amount within 0.005: "The picked voucher(s) add up to <x> but the statement line is <y>. Pick vouchers that add up exactly, or book the difference (e.g. bank charges) as its own voucher first." One line can clear several vouchers | `backend/app/modules/accounts/services/bank_statements.py:266`, `backend/app/modules/accounts/services/bank_statements.py:268` |
| Unmatch | "Statement line <n> isn't matched." for an unmatched line. Otherwise each cleared voucher side returns to `pending` with its reconciliation id and cleared date removed (only if it was cleared by this reconciliation) and the line becomes `unmatched` again. A booked line's voucher stays posted but is uncleared; cancel it under Finance > Payments if booked by mistake | `backend/app/modules/accounts/services/bank_statements.py:284`, `backend/app/modules/accounts/services/bank_statements.py:290`, `backend/app/modules/accounts/services/bank_statements.py:274` |
| Delete statement | Refused while any line is not unmatched: "<n> line(s) of '<file>' are already matched or booked — unmatch them first, then remove the statement." In-progress reconciliations only | `backend/app/modules/accounts/services/bank_statements.py:126`, `backend/app/modules/accounts/services/bank_statements.py:133` |

### Booking a statement line

Booking posts the voucher the line implies and clears it at once: an expense voucher (Dr ledger, Cr bank) for a debit line, an other-receipt voucher (Dr bank, Cr ledger) for a credit line. The voucher is posted straight away because the bank has already moved the money; there is no payment approval (`backend/app/modules/accounts/services/bank_statements.py:300`, `backend/app/modules/accounts/services/vouchers.py:218`).

| Kind | Label in the picker | Ledger role on a debit line | Ledger role on a credit line | Source |
|---|---|---|---|---|
| `bank_charges` | "Bank charges / fees" | `bank_charges` | none (the user must pick the ledger) | `backend/app/modules/accounts/services/bank_statements.py:40` |
| `interest` | "Interest (paid on a debit line, received on a credit line)" | none (pick the ledger) | `bank_interest_income` | `backend/app/modules/accounts/services/bank_statements.py:41` |
| `other` | "Other — pick the ledger" | none | none | `backend/app/modules/accounts/services/bank_statements.py:42` |

The ledger roles default to a code and name when Ledger Settings has not changed them: `bank_charges` is "5510 Bank Charges", `bank_interest_income` is "4110 Interest received from the bank (statement credits)" (`backend/app/modules/accounts/models/settings.py:40`, `backend/app/modules/accounts/models/settings.py:53`). The live ledger mapping is in Open questions.

Rules (`backend/app/modules/accounts/services/bank_statements.py:300`).

| Rule | Message | Source |
|---|---|---|
| Line must be unmatched | "Statement line <n> is already <status>." | `backend/app/modules/accounts/services/bank_statements.py:314` |
| Kind must be known | "Unknown booking type '<kind>' — use one of: bank_charges, interest, other." | `backend/app/modules/accounts/services/bank_statements.py:316` |
| Maker-checker: the uploader cannot book | 403 "You uploaded this bank statement, so you can't book its lines yourself - one person must not both bring in the bank's figures and post the vouchers for them. Ask another finance user with Bank statements > Book lines to book line <n>." | `backend/app/modules/accounts/services/bank_statements.py:319` |
| Debit line above the expense approval limit | "Line <n> (<amount>) is above the expense payment approval limit of <limit> (Finance > Settings), so it can't be booked straight from the statement. Create a payment voucher for it (Finance > Payments) so it goes through approval, then match the voucher to this line." The limit is the setting `expense_payment_approval_limit` (decimal, default 0); 0 means no limit | `backend/app/modules/accounts/services/bank_statements.py:324`, `backend/app/modules/accounts/settings.py:26` |
| A ledger must resolve | "Pick the ledger to book interest paid to." or "Pick the ledger to book this line to." | `backend/app/modules/accounts/services/bank_statements.py:334` |

The voucher is created with type `expense` (debit) or `other_receipt` (credit), mode `neft`, the line's value date, the amount of the line, one ledger line with the chosen cost centre, the line's reference (or cheque number) as reference and the narration. The default narration is "<label> per bank statement: <first 150 characters of the description>" (label without its bracket text); a typed narration longer than 300 characters is refused by the request schema. Only the remark of the ledger line is cut to 300 characters; the voucher narration is stored as it is (`backend/app/modules/accounts/schemas/bank_statement.py:13`, `backend/app/modules/accounts/services/bank_statements.py:341`, `backend/app/modules/accounts/services/bank_statements.py:342`). An audit entry `created` on `payment_transaction` is written by the route (`backend/app/modules/accounts/services/bank_statements.py:337`, `backend/app/modules/accounts/services/bank_statements.py:338`, `backend/app/modules/accounts/routes/bank_statements.py:165`). Posting, period locks, cost-centre rules and the posting entries of vouchers are described in [payments-and-payment-runs.md](payments-and-payment-runs.md) and [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md).

### Routes

All routes are under `/accounts/bank-statements`. The module header says the area rides on the Reconciliation (BRS) permissions: view to see lines, create to import, edit to match or book, delete to remove an unused statement (`backend/app/modules/accounts/routes/bank_statements.py:1`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /formats` | Tab `reconciliation` (view) | The format options and the booking kinds | `backend/app/modules/accounts/routes/bank_statements.py:59` |
| `GET /reconciliation/{recon_id}` | Feature `bank_statements`, action `view` | Statements, lines (value date, statement, line number), counts per status and the last format used for the account | `backend/app/modules/accounts/routes/bank_statements.py:64` |
| `POST /accounts/bank-statements` (multipart: `bank_reconciliation_id`, `statement_format`, `auto_match` default true, `file`) | Feature `bank_statements`, action `create` | Import; optional auto-match; audit entry `statement_imported` on the reconciliation | `backend/app/modules/accounts/routes/bank_statements.py:78`, `backend/app/modules/accounts/routes/bank_statements.py:95` |
| `POST /reconciliation/{recon_id}/auto-match` | Tab `reconciliation`, action `edit` | Run auto-match; audit entry `auto_matched` | `backend/app/modules/accounts/routes/bank_statements.py:103`, `backend/app/modules/accounts/routes/bank_statements.py:110` |
| `GET /lines/{line_id}/candidates` | Tab `reconciliation` (view) | Candidate vouchers for the manual-match picker | `backend/app/modules/accounts/routes/bank_statements.py:115` |
| `POST /lines/{line_id}/match` | Tab `reconciliation`, action `edit` | Manual match; audit entry `statement_line_matched` | `backend/app/modules/accounts/routes/bank_statements.py:132`, `backend/app/modules/accounts/routes/bank_statements.py:138` |
| `POST /lines/{line_id}/unmatch` | Tab `reconciliation`, action `edit` | Unmatch; audit entry `statement_line_unmatched` | `backend/app/modules/accounts/routes/bank_statements.py:145`, `backend/app/modules/accounts/routes/bank_statements.py:151` |
| `POST /lines/{line_id}/book` | Feature `book_statement_lines`, action `create` | Book; audit entry `created` on the voucher | `backend/app/modules/accounts/routes/bank_statements.py:158`, `backend/app/modules/accounts/routes/bank_statements.py:165` |
| `DELETE /{statement_id}` | Feature `bank_statements`, action `delete`. Answers 204 | Remove an unused statement; audit entry `statement_removed` | `backend/app/modules/accounts/routes/bank_statements.py:172`, `backend/app/modules/accounts/routes/bank_statements.py:182` |

Every route that takes a reconciliation, a line or a statement first loads the reconciliation and applies the data scope (`backend/app/modules/accounts/routes/bank_statements.py:29`, `backend/app/modules/accounts/routes/bank_statements.py:37`). Missing records answer 404 with "Bank reconciliation #<id> doesn't exist — refresh the Reconciliation list.", "Statement line #<id> doesn't exist — reload the reconciliation." or "Statement #<id> doesn't exist — reload the reconciliation." (`backend/app/modules/accounts/routes/bank_statements.py:32`, `backend/app/modules/accounts/routes/bank_statements.py:40`, `backend/app/modules/accounts/routes/bank_statements.py:177`).

## 6. Who can do what

Permission keys are in the form `accounts:<tab>:<action>`, and for a feature `accounts:<tab>.<feature>:<action>` (a dot between tab and feature) (`backend/app/core/permission_registry.py:443`, `backend/app/core/permission_registry.py:447`). Feature rows inherit the legacy tab action until a role is customised, as the header of the feature file states (`backend/app/core/features/accounts_b.py:7`).

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See the account cards and bank/cash book | Tab `bank_book` (view). The account list endpoint needs only app access `accounts` | None on accounts | `backend/app/core/permission_registry.py:271`, `backend/app/modules/accounts/routes/bank_accounts.py:58` |
| Create a bank or cash account | `accounts:bank_cash_accounts:create` | None | `backend/app/core/permission_registry.py:255`, `backend/app/modules/accounts/routes/bank_accounts.py:73` |
| Edit an account | `accounts:bank_cash_accounts:edit` | None | `backend/app/modules/accounts/routes/bank_accounts.py:90` |
| Delete an account | `accounts:bank_cash_accounts:delete` | Creator rule does not apply (no creator column) | `backend/app/modules/accounts/routes/bank_accounts.py:118` |
| See reconciliations | `accounts:reconciliation:view` | Role data scope on `BankReconciliation`, owner field `created_by_id` | `backend/app/modules/accounts/routes/bank_reconciliations.py:51`, `backend/app/modules/accounts/access.py:97` |
| Start a reconciliation | `accounts:reconciliation:create` | Same | `backend/app/modules/accounts/routes/bank_reconciliations.py:105` |
| Tick vouchers as cleared, run auto-match, match, unmatch | `accounts:reconciliation:edit` | Same | `backend/app/modules/accounts/routes/bank_reconciliations.py:127`, `backend/app/modules/accounts/routes/bank_statements.py:105` |
| See statement lines, import, remove a statement | Feature `bank_statements`: view, create, delete (inherit tab view, create, delete) | Same | `backend/app/core/features/accounts_b.py:21` |
| Book a statement line | Feature `book_statement_lines`: create (inherits tab edit) | Same | `backend/app/core/features/accounts_b.py:24` |
| Complete a reconciliation | Feature `completion`: approve (inherits tab edit) | Same | `backend/app/core/features/accounts_b.py:27` |
| See the cash position and planned items | `accounts:liquidity:view` | None | `backend/app/modules/accounts/routes/cash_position.py:44` |
| Add, edit, delete planned cash items | `accounts:liquidity:create`, `edit`, `delete` | None | `backend/app/modules/accounts/routes/cash_position.py:62`, `backend/app/modules/accounts/routes/cash_position.py:74`, `backend/app/modules/accounts/routes/cash_position.py:88` |

The role matrix lists the tab `reconciliation` with the actions view, create, edit, delete, export, and the tab `liquidity` with the report actions plus create, edit and delete (the last three mean planned cash items) (`backend/app/core/permission_registry.py:272`, `backend/app/core/permission_registry.py:273`). The tab `reconciliation` has a Delete action in the matrix, but no route in this area requires it; the Delete permission of the feature `bank_statements` guards statement removal.

## 7. Cash position (liquidity forecast)

### Purpose

The cash position is a read-only projection. It starts from today's book balance of every active bank and cash account and places expected cash flows into weekly buckets, Monday to Sunday, the first week being the current one (13 weeks by default). It never posts and stores nothing except the planned cash items (`backend/app/modules/accounts/services/cash_position.py:1`).

### Flow rows

The rows (`ROWS`) and what each reads (`backend/app/modules/accounts/services/cash_position.py:46`).

| Key | Direction | Label | Source of the amount and date | Source |
|---|---|---|---|---|
| `ar_open` | in | "Open receivables (sales invoices)" | Sales invoices in status `posted` with amount due above 0, at the due date | `backend/app/modules/accounts/services/cash_position.py:138`, `backend/app/modules/accounts/services/cash_position.py:148` |
| `so_billing` | in | "SO billing milestones not yet invoiced" | Sales order billing plan lines in status `not_due`, `due`, `proforma_issued` or `invoice_requested` on orders in a billable status, open amount = amount - invoiced amount. A triggered line falls at the trigger date plus its due days. An `advance` line falls at the order's confirmation date plus due days. A `dispatch`, `delivery` or `commissioning` line falls at the earliest open delivery date of the order plus due days. Any other milestone with no date goes to "Not scheduled" with the note "No trigger date yet (raised on drawing approval / inspection / retention release)." | `backend/app/modules/accounts/services/cash_position.py:59`, `backend/app/modules/accounts/services/cash_position.py:60`, `backend/app/modules/accounts/services/cash_position.py:143`, `backend/app/modules/accounts/services/cash_position.py:158`, `backend/app/modules/accounts/services/cash_position.py:175` |
| `planned_in` | in | "Planned receipts" | Active planned items with direction `inflow` | `backend/app/modules/accounts/services/cash_position.py:235` |
| `ap_open` | out | "Open payables (vendor bills)" | Vendor bills in status `posted` with amount due above 0 at the due date; the invoice date plus the vendor's payment days when the bill has no due date. A bill is left out when it is already covered by a live payment run or a held payment voucher | `backend/app/modules/accounts/services/cash_position.py:194`, `backend/app/modules/accounts/services/cash_position.py:208` |
| `payment_runs` | out | "Payment runs awaiting execution" | Payment runs in status `submitted` or `approved`, the sum of their non-excluded lines, at the pay-by date | `backend/app/modules/accounts/services/cash_position.py:57`, `backend/app/modules/accounts/services/cash_position.py:179` |
| `held_payments` | out | "Payment vouchers awaiting approval" | Vouchers in status `pending_approval` of type `vendor`, `expense` or `contra`; contras are ignored (bank to bank has no net effect) | `backend/app/modules/accounts/services/cash_position.py:185`, `backend/app/modules/accounts/services/cash_position.py:189` |
| `po_commitments` | out | "Open PO commitments (not yet invoiced)" | Purchase orders in status `issued`, `acknowledged`, `partially_fulfilled` or `fulfilled`: sum of (quantity less closed-short quantity, when the PO was closed) x unit price x (1 + tax rate / 100), less all recorded non-cancelled vendor invoices of that PO, at the expected delivery date (or PO date) plus the vendor's payment days. The note is "Expected delivery <date>" or "No expected delivery date — PO date used". The row's reference is the PO's Tally number with the portal number in brackets when Accounts have uploaded the Tally PO (for example "1234 (PO-2026-0015)"), otherwise the portal number | `backend/app/modules/accounts/services/cash_position.py:45`, `backend/app/modules/accounts/services/cash_position.py:59`, `backend/app/modules/accounts/services/cash_position.py:216`, `backend/app/modules/accounts/services/cash_position.py:224`, `backend/app/modules/accounts/services/cash_position.py:232`, `backend/app/modules/p2p/po_ref.py:36` |
| `planned_out` | out | "Planned payments" | Active planned items with direction `outflow` | `backend/app/modules/accounts/services/cash_position.py:235` |

An amount of 0 or less is never added (`backend/app/modules/accounts/services/cash_position.py:118`). Timestamps are converted to dates in the time zone UTC+05:30 (`backend/app/modules/accounts/services/cash_position.py:56`, `backend/app/modules/accounts/services/cash_position.py:67`).

### Buckets and running balance

- `start` is the Monday of the week containing today (or of `as_of`); week _i_ runs from `start + i weeks` for seven days (`backend/app/modules/accounts/services/cash_position.py:103`).
- A date before `start` is bucket `overdue`; after the horizon it is `later`; no date is `unscheduled`; otherwise `w<n>` (`backend/app/modules/accounts/services/cash_position.py:107`).
- The opening balance is the sum of the book balances of the active accounts as of today (each rounded to 2 decimals). The label of a cash account is its name; a bank account is "<bank> — <account no>" (`backend/app/modules/accounts/services/cash_position.py:127`).
- The running balance starts from the opening and adds the net of `overdue` then each week. So overdue items count into the opening of week 1. `later` and `unscheduled` stay out of the running balance but are reported (`backend/app/modules/accounts/services/cash_position.py:258`, `backend/app/modules/accounts/services/cash_position.py:272`).
- `lowest_balance` is the smallest closing balance among the columns and `lowest_balance_key` its column (`backend/app/modules/accounts/services/cash_position.py:267`).
- Items are sorted by date (undated last) then category (`backend/app/modules/accounts/services/cash_position.py:268`).

The response carries `as_of`, `horizon_weeks`, `horizon_end`, `weeks` (key, start, end, label "Wk <n> · <dd Mon>"), `opening_balance`, `bank_balances`, `rows`, `columns`, `later`, `unscheduled`, `lowest_balance`, `lowest_balance_key` and `items` (`backend/app/modules/accounts/services/cash_position.py:269`).

The horizon must be 1 to 52 weeks. The API enforces this on the query parameter `weeks` (default 13) and the service raises "The forecast horizon must be between 1 and 52 weeks." (`backend/app/modules/accounts/routes/cash_position.py:43`, `backend/app/modules/accounts/services/cash_position.py:100`). The screen offers 4, 8, 13 and 26 weeks (`frontend/src/components/finance/CashPositionTab.tsx:77`).

### Planned cash items

A planned item is a row of `accounts_cash_forecast_items`. It feeds the forecast only and never posts to the ledger (`backend/app/modules/accounts/models/cash_forecast_item.py:28`).

| Field | Rule | Source |
|---|---|---|
| `direction` | `inflow` or `outflow` | `backend/app/modules/accounts/models/cash_forecast_item.py:9` |
| `category` | One of: `salaries` "Salaries & wages", `statutory` "GST / TDS / PF / ESI payments", `loan` "Loan EMI / interest", `rent_utilities` "Rent & utilities", `capex` "Capital expenditure", `tax` "Advance income tax", `other_outflow` "Other planned payment", `loan_inflow` "Loan / capital inflow", `other_inflow` "Other planned receipt" | `backend/app/modules/accounts/models/cash_forecast_item.py:12` |
| `description` | Up to 255 characters, required | `backend/app/modules/accounts/models/cash_forecast_item.py:37` |
| `amount` | Money, rounded to 2 decimals on create | `backend/app/modules/accounts/routes/cash_position.py:64` |
| `expected_date` | First date | `backend/app/modules/accounts/models/cash_forecast_item.py:39` |
| `recurrence` | `none`, `weekly` or `monthly`; default `none` | `backend/app/modules/accounts/models/cash_forecast_item.py:25` |
| `end_date` | Optional repeat-until date | `backend/app/modules/accounts/models/cash_forecast_item.py:41` |
| `bank_account_id` | Optional bank account | `backend/app/modules/accounts/models/cash_forecast_item.py:42` |
| `is_active` | Set true on create. The forecast reads active items only. No route changes it except the generic update | `backend/app/modules/accounts/routes/cash_position.py:63` |

Validation on create and update (`backend/app/modules/accounts/routes/cash_position.py:23`).

| Rule | Message |
|---|---|
| Direction | 400 "Direction must be 'inflow' (money coming in) or 'outflow' (money going out)." |
| Category | 400 "Unknown category '<value>' — use one of: <keys>." |
| Recurrence | 400 "Repeat must be none, weekly or monthly." |
| End date | 400 "The repeat-until date is before the first date." |
| Bank account | 400 "The bank account picked no longer exists — pick another or leave it blank." |
| Unknown id on update or delete | 404 "Planned item #<id> doesn't exist — reload the list." |

The screen additionally refuses an empty description with "Describe the planned flow, e.g. "October salaries" or "HDFC term loan EMI"." and an amount of 0 or less with "Enter an amount greater than zero." (`frontend/src/components/finance/CashPositionTab.tsx:205`, `frontend/src/components/finance/CashPositionTab.tsx:206`).

Expansion of a recurring item: a `none` item gives its single date (the code returns it whatever the horizon, so it is bucketed as `later` when beyond the horizon). A weekly item repeats at `expected_date + n weeks`, a monthly item at the same day of the month `n` months later, clipped to the last day of a short month. Repeating stops at the end date or the horizon end, and at 400 repeats. A recurring item's occurrences before the current week are dropped as history rather than shown as overdue (`backend/app/modules/accounts/services/cash_position.py:83`, `backend/app/modules/accounts/services/cash_position.py:77`, `backend/app/modules/accounts/services/cash_position.py:237`).

### Routes

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/cash-position?weeks=` | Tab `liquidity` (view) | The cash position | `backend/app/modules/accounts/routes/cash_position.py:42` |
| `GET /accounts/cash-position/categories` | Tab `liquidity` (view) | Category keys and labels | `backend/app/modules/accounts/routes/cash_position.py:49` |
| `GET /accounts/cash-position/items` | Tab `liquidity` (view) | All planned items, active first then by expected date | `backend/app/modules/accounts/routes/cash_position.py:54` |
| `POST /accounts/cash-position/items` | Tab `liquidity`, action `create`. Answers 201 | Add a planned item | `backend/app/modules/accounts/routes/cash_position.py:60` |
| `PATCH /accounts/cash-position/items/{id}` | Tab `liquidity`, action `edit` | Change a planned item | `backend/app/modules/accounts/routes/cash_position.py:72` |
| `DELETE /accounts/cash-position/items/{id}` | Tab `liquidity`, action `delete`. Answers 204 | Delete a planned item | `backend/app/modules/accounts/routes/cash_position.py:86` |
| `GET /accounts/liquidity-forecast` | Tab `liquidity` (view) | A coarser forecast in fixed due-date buckets (section 8) | `backend/app/modules/accounts/routes/liquidity_forecast.py:13` |

### Screen behaviour

The tab shows three stat cards ("Bank & Cash Today", "Projected after <n> weeks", "Lowest Projected Balance", red when negative), the per-account balances, the table "Cash flow" with columns Overdue / past due, each week, Later and Not scheduled, rows grouped under Inflows and Outflows with totals, "Net cash flow" and "Projected closing balance" (red background when negative). Clicking any amount opens a drill-down listing Expected, Document, Party, Note and Amount. Below, "Planned Cash Items" lists items with Edit and Delete links. The delete dialog is titled "Delete this planned item?" with the message "It drops out of the cash forecast. Nothing was ever posted, so the books don't change." A new item's typed data is kept as a draft in the browser (`frontend/src/components/finance/CashPositionTab.tsx:70`, `frontend/src/components/finance/CashPositionTab.tsx:88`, `frontend/src/components/finance/CashPositionTab.tsx:125`, `frontend/src/components/finance/CashPositionTab.tsx:201`, `frontend/src/components/finance/CashPositionTab.tsx:303`).

## 8. The older liquidity forecast

`get_liquidity_forecast` is a simpler projection with no stored table. Current cash is the book balance of every active bank or cash account today. Posted sales invoices with amount due are inflows and posted vendor bills with amount due are outflows (due date, or invoice date plus the vendor's payment days when there is none). Each is placed in a bucket by days from today: `overdue` (negative), `due_0_30` (up to 30), `due_31_60` (up to 60), `due_61_plus`. For each bucket in that order the net and a running projected balance are returned (`backend/app/modules/accounts/service.py:1423`, `backend/app/modules/accounts/service.py:1432`, `backend/app/modules/accounts/service.py:1457`).

The web client defines an API method for it, but no screen calls it. The Liquidity Forecast sub-tab uses the cash position (section 7) instead (`frontend/src/lib/api.ts:3162`, `frontend/src/components/finance/CashPositionTab.tsx:46`).

## 9. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| Reconciliation, statement, statement line, planned item | Database ids only. No document number | `backend/app/modules/accounts/models/bank_reconciliation.py:22` |
| Voucher booked from a statement line | A normal voucher number from the voucher service | `backend/app/modules/accounts/services/bank_statements.py:338` |
| Audit entries | Entity type `bank_reconciliation` with actions `created`, `payments_matched`, `completed`, `statement_imported`, `auto_matched`, `statement_line_matched`, `statement_line_unmatched`, `statement_removed`; entity type `payment_transaction` action `created` for a booked voucher | `backend/app/modules/accounts/routes/bank_reconciliations.py:33`, `backend/app/modules/accounts/routes/bank_statements.py:95` |

No Word or PDF document is generated in this area.

## 10. Approvals

The approval engine is not used in this area. Completion of a reconciliation is a permission-gated action (feature `completion`, action `approve`), not an approval workflow: no `register_transaction` call exists in the files read. The control that stands in for approval is the maker-checker rule on booking (the uploader of a statement cannot book its lines) and the expense approval limit (section 5, "Booking a statement line") (`backend/app/modules/accounts/routes/bank_reconciliations.py:147`, `backend/app/modules/accounts/services/bank_statements.py:319`).

## 11. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| General ledger | Account balance is the ledger balance; the bank/cash book screen reads the ledger statement of the linked ledger | `backend/app/modules/accounts/service.py:1252`, `frontend/src/app/dashboard/finance/banking/page.tsx:184` |
| Payments and receipts | Voucher sides are read and marked cleared; a cleared voucher cannot be cancelled; a statement line can book an expense or other-receipt voucher | `backend/app/modules/accounts/service.py:1259`, `backend/app/modules/accounts/services/vouchers.py:805`, `backend/app/modules/accounts/services/bank_statements.py:338` |
| Customer invoicing and receivables | Open sales invoices and sales order billing milestones feed the cash position | `backend/app/modules/accounts/services/cash_position.py:138`, `backend/app/modules/accounts/services/cash_position.py:143` |
| Vendor invoices and payment runs | Open vendor bills, live payment runs and held vouchers feed the cash position | `backend/app/modules/accounts/services/cash_position.py:179`, `backend/app/modules/accounts/services/cash_position.py:194` |
| Procurement | Issued purchase orders not yet invoiced feed the cash position as commitments | `backend/app/modules/accounts/services/cash_position.py:197` |
| Sales | Billing plan lines, order confirmation and delivery schedule dates | `backend/app/modules/accounts/services/cash_position.py:141` |
| CRM | Customer names for the drill-down | `backend/app/modules/accounts/services/cash_position.py:135` |
| Finance settings | Setting `expense_payment_approval_limit`; ledger roles `bank_charges` and `bank_interest_income` | `backend/app/modules/accounts/settings.py:26`, `backend/app/modules/accounts/models/settings.py:40` |
| Bank guarantees | The guarantee register posts margin, commission and refunds as vouchers on a bank account, which then appear on the statement for matching | [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md) |

## 12. Rules and limits (summary)

- A reconciliation is for one bank account and one statement date. Only one can be open for an account (`backend/app/modules/accounts/service.py:1333`).
- Cash accounts are never reconciled (`backend/app/modules/accounts/service.py:1329`).
- Ticking or matching never changes a voucher's amount, date or ledger. A voucher cannot be cleared on a date before its own date or after the statement date (`backend/app/modules/accounts/service.py:1360`, `backend/app/modules/accounts/service.py:1373`).
- A statement line can clear several vouchers, as long as their amounts add up to the line exactly (`backend/app/modules/accounts/services/bank_statements.py:266`).
- Re-uploading an overlapping statement skips lines already imported for the same bank account, across reconciliations (`backend/app/modules/accounts/services/bank_statements.py:90`).
- The tolerance for "same amount" is 0.005 and for completion 0.01 (`backend/app/modules/accounts/services/bank_statements.py:149`, `backend/app/modules/accounts/service.py:1409`).
- An imported statement cannot be added to or matched once the reconciliation is completed (`backend/app/modules/accounts/services/bank_statements.py:50`).

## 13. Code observations

- **Unused statuses.** `BANK_ACCOUNT_STATUSES` lists `active`, `inactive`, `closed`, but neither the create nor the update route checks that `status` is one of them. The schema takes any string (`backend/app/modules/accounts/models/bank_account.py:8`, `backend/app/modules/accounts/routes/bank_accounts.py:24`, `backend/app/modules/accounts/schemas/bank_account.py:15`). Every list that matters (cash position, Accounts tab) filters on the exact value `active`.
- **Opening balance on create.** The create schema accepts `opening_balance` and the model stores it, but the model comment states it is informational and the real opening figure is posted by an Opening Balance voucher. The update schema does not accept it (`backend/app/modules/accounts/schemas/bank_account.py:13`, `backend/app/modules/accounts/models/bank_account.py:20`).
- **Foreign currency on a bank account.** The account carries a `currency` text field (default `INR`). The reconciliation, the cash position and the book balance all work in the ledger currency; no code in the files read converts a bank account's currency (`backend/app/modules/accounts/models/bank_account.py:33`). Foreign-currency vouchers are described in [foreign-exchange.md](foreign-exchange.md).
- **Statement file type checks differ between screen and server.** The picker accepts `.csv,.xlsx,.txt`; the server also opens `.xlsm` as a workbook and reads every other extension as text (`frontend/src/components/finance/BankStatementPanel.tsx:161`, `backend/app/modules/accounts/services/bank_statement_formats.py:117`).
- **HDFC note versus template.** The HDFC template note says the Chq./Ref.No. column is "matched as both the UTR and the cheque number". The template maps that header only to `reference`; the cheque matcher then reads the line's `reference` as a cheque candidate in pass 2 (`backend/app/modules/accounts/services/bank_statement_formats.py:53`, `backend/app/modules/accounts/services/bank_statements.py:200`).
- **Identical branches in `expand_item`.** For a non-repeating item the code returns the same list in both branches of a condition (`return [item.expected_date] if item.expected_date <= until else [item.expected_date]`) (`backend/app/modules/accounts/services/cash_position.py:87`).
- **Planned item bank account is not used.** `bank_account_id` on a planned item is stored and validated but the cash position never reads it (`backend/app/modules/accounts/models/cash_forecast_item.py:42`, `backend/app/modules/accounts/services/cash_position.py:235`).
- **Message names a section that has another title.** The service message for a missing ledger reads "Bank account '<name>' has no GL ledger linked — set one under Finance > Masters > Bank Accounts first." The Masters page names the section "Bank & cash accounts" (`backend/app/modules/accounts/service.py:1332`, `frontend/src/app/dashboard/finance/masters/page.tsx:1028`).
- **Unused API.** `GET /accounts/liquidity-forecast` has no screen (section 8).
- **Held vouchers cannot be matched.** Only vouchers in status `posted` appear as sides, so a voucher in `pending_approval` cannot be matched until it is approved (`backend/app/modules/accounts/service.py:1265`).
- **Booking and approval.** A booked debit above the expense approval limit is refused; a booked credit (other receipt) has no limit (`backend/app/modules/accounts/services/bank_statements.py:324`).
- **No delete of a reconciliation.** No route deletes or reopens a completed reconciliation (`backend/app/modules/accounts/routes/bank_reconciliations.py:47`).
- **A matrix action no route uses.** The matrix has an action `delete` on the tab `reconciliation` that no route in this area uses (section 6).

## 14. Not built or switched off

- No notification event or scheduled job exists for this area in the files read: no reminder for an unreconciled bank account and no event for a completed reconciliation (the notification events of Finance part B concern guarantees, credit, collections, depreciation, costing and closing stock) (`backend/app/core/events/accounts_b.py:15`).
- No export of the BRS, the book or the cash position is built in the files read. The matrix lists `export` on the tab `reconciliation`, and the report actions on `liquidity` include export, but no route here produces a file (`backend/app/core/permission_registry.py:272`, `backend/app/modules/accounts/routes/cash_position.py:42`).
- The cash position has no multi-currency handling; it adds ledger and invoice amounts as they are (`backend/app/modules/accounts/services/cash_position.py:148`).
- Bank statements in the old `.xls` format and formats other than the coded keys are not supported (`backend/app/modules/accounts/services/bank_statement_formats.py:125`).

## Open questions

- Which ledgers the live Finance Ledger Settings map to the roles `bank_charges` and `bank_interest_income` cannot be read from the code. The code defaults are 5510 and 4110 (`backend/app/modules/accounts/models/settings.py:40`, `backend/app/modules/accounts/models/settings.py:53`).
- The live value of the setting `expense_payment_approval_limit` decides whether a debit line can be booked from a statement. The default in code is 0, which means no limit (`backend/app/modules/accounts/settings.py:26`).
- Whether a role customisation of the features `bank_statements`, `book_statement_lines` and `completion` exists in the live database cannot be read from the code. Until a role is customised the features follow the tab actions (`backend/app/core/features/accounts_b.py:7`).
- The account list route needs only app access, while the Accounts tab needs the bank book tab. Whether a user without the bank book tab should be able to read balances through the API is an owner decision (`backend/app/modules/accounts/routes/bank_accounts.py:51`).
- `GET /accounts/liquidity-forecast` has no screen. Whether it is kept for other clients (for example the mobile app) cannot be seen in the web code (`frontend/src/lib/api.ts:3162`).
- The booking of a statement line posts without payment approval and relies on a different person than the uploader booking it. Whether a booked other-receipt (credit) should also be limited is not stated in the code (`backend/app/modules/accounts/services/bank_statements.py:319`).
