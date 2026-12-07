---
doc_id: ERP-MOD-FIN-003
title: Finance - Journal entries, vouchers and the posting engine
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, approvers, auditors, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/accounts/service.py, backend/app/modules/accounts/routes/journal_entries.py, backend/app/core/permission_registry.py, backend/app/modules/accounts/services/profit_centers.py, backend/app/modules/accounts/services/notes.py, backend/app/modules/accounts/services/inventory.py, backend/app/modules/accounts/services/fx.py, backend/app/modules/accounts/services/assets.py, backend/app/modules/accounts/services/asset_accounting.py, backend/app/modules/accounts/services/gst_returns.py, backend/app/modules/accounts/services/guarantees.py, backend/app/modules/accounts/services/payment_runs.py, backend/app/modules/accounts/services/co_allocation.py, backend/app/modules/hr/services/expense_posting.py, backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py, backend/app/modules/accounts/services/vouchers.py, backend/app/modules/accounts/services/fiscal.py, backend/app/modules/accounts/services/proof.py, backend/app/modules/accounts/services/controlling.py, backend/app/modules/accounts/services/balances.py, backend/app/modules/accounts/models/journal_entry.py, backend/app/modules/accounts/models/settings.py, backend/app/modules/accounts/schemas/journal_entry.py, backend/app/modules/accounts/access.py, backend/app/modules/accounts/routes/_common.py, backend/app/modules/accounts/settings.py, backend/app/core/features/accounts.py, backend/app/core/events/accounts.py, backend/app/core/optimistic_lock.py, backend/app/core/permissions.py, backend/app/modules/organization/services/approval_engine.py, frontend/src/app/dashboard/finance/ledger/page.tsx, frontend/src/app/dashboard/finance/ledger/voucher/page.tsx, frontend/src/components/finance/voucherLabels.ts
---

# Finance - Journal entries, vouchers and the posting engine

This document describes the one unit of double-entry posting, the journal entry, and the engine that puts it into the books. It covers manual journals (draft, submit, approve and post, discard), reversals, the voucher types and their numbers, every status, every validation message that blocks a posting, the duplicate-posting guard, maker-checker, and the tax and round-off line helpers that document posting code uses. The chart of accounts is in [general-ledger-and-accounts.md](general-ledger-and-accounts.md). Financial years, period lock, opening balances and year-end close are in [period-close-and-fiscal.md](period-close-and-fiscal.md). The documents that call the engine are described in their own files: [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md), [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md), [payments-and-payment-runs.md](payments-and-payment-runs.md), [banking-and-reconciliation.md](banking-and-reconciliation.md), [fixed-assets-and-guarantees.md](fixed-assets-and-guarantees.md), [foreign-exchange.md](foreign-exchange.md), [gst-and-tax.md](gst-and-tax.md) and [costing-and-inventory-accounting.md](costing-and-inventory-accounting.md). Cost centres, internal orders and profit centres are in [controlling-and-cost-centers.md](controlling-and-cost-centers.md).

Generated references: [Accounts API](../../03-reference/api/accounts.md), [Accounts tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

Finance is the last step of the core flow. Every business posting in the application, whether a vendor invoice, a customer invoice, a note, a payment, depreciation, closing stock or a year-end close, builds its lines and calls `post_journal_entry`. That function, and `post_draft_journal` which finishes a draft through the same path, are the only code allowed to put a journal entry into the books; nothing inserts journal rows itself (`backend/app/modules/accounts/service.py:1`, `backend/app/modules/accounts/service.py:199`, `backend/app/modules/accounts/service.py:297`). The journal entry model repeats the rule: "never inserted directly by a route" (`backend/app/modules/accounts/models/journal_entry.py:63`).

A journal entry (`journal_entries`) has lines (`journal_entry_lines`). Each line posts to one ledger, carries either a debit or a credit, and may carry a cost centre, an internal order, a profit centre (derived), a vendor or customer, a due date and a remark (`backend/app/modules/accounts/models/journal_entry.py:117`, `backend/app/modules/accounts/models/journal_entry.py:123`, `backend/app/modules/accounts/models/journal_entry.py:132`).

## 2. Screens and tabs

### 2.1 Journals page, tab "Journal Vouchers" (`/dashboard/finance/ledger`)

The page title is "Journals" and its sub-tabs are Journal Vouchers, Day Book, Ledger Statement and Period Close (`frontend/src/app/dashboard/finance/ledger/page.tsx:41`, `frontend/src/app/dashboard/finance/ledger/page.tsx:105`). Day Book and Ledger Statement are described in [general-ledger-and-accounts.md](general-ledger-and-accounts.md); Period Close in [period-close-and-fiscal.md](period-close-and-fiscal.md). The Journal Vouchers tab has these elements.

| Element | Behaviour | Source |
|---|---|---|
| Banner | "Manual journals are drafted by one user and posted by another (maker-checker) — the second pair of eyes is the control against errors and fraud. A posted entry's amounts and ledgers are never edited or deleted; it is reversed with a reason and, if needed, re-entered correctly. Only its narration and line remarks can be changed (Open voucher → Change), and each change is logged." | `frontend/src/app/dashboard/finance/ledger/page.tsx:220` |
| "Open voucher no." box and "Open" button | Looks up a voucher by number, for example "JV/2026-27/0001", and opens the voucher page. Errors show "Could not open voucher <number>." or the server text | `frontend/src/app/dashboard/finance/ledger/page.tsx:154`, `frontend/src/app/dashboard/finance/ledger/page.tsx:162`, `frontend/src/app/dashboard/finance/ledger/page.tsx:242` |
| "+ New Journal" | Shown with `journal_vouchers` Create. Replaces the list with the New Journal form | `frontend/src/app/dashboard/finance/ledger/page.tsx:246`, `frontend/src/app/dashboard/finance/ledger/page.tsx:214` |
| Filters | Status, Voucher Type and Posting Type in one filter menu; From and To dates; "Clear" | `frontend/src/app/dashboard/finance/ledger/page.tsx:251`, `frontend/src/app/dashboard/finance/ledger/page.tsx:262`, `frontend/src/app/dashboard/finance/ledger/page.tsx:265` |
| Table | Entry No., Date, Voucher, Posting Type, Description, Amount (₹), Status, Created / Posted By, action column. A draft shows "Draft" in place of its number. A paperclip marks entries with supporting documents. "auto-reverses <date>" and "Reversed <date>: <reason>" notes appear under the posting type and description | `frontend/src/app/dashboard/finance/ledger/page.tsx:272`, `frontend/src/app/dashboard/finance/ledger/page.tsx:295`, `frontend/src/app/dashboard/finance/ledger/page.tsx:302`, `frontend/src/app/dashboard/finance/ledger/page.tsx:306` |
| Empty text | "No journal entries match these filters." | `frontend/src/app/dashboard/finance/ledger/page.tsx:286` |
| Expanded row | The lines (Ledger, Cost Centre, Internal Order, Party, Remarks, Dr, Cr, total), the approval panel for a draft, and the Supporting documents panel. A posted entry shows "Open voucher →". For a draft the user drafted, a note reads "You drafted this journal — it must be posted by another finance user (maker-checker)." (`frontend/src/app/dashboard/finance/ledger/page.tsx:349`). On the voucher page the history table's empty text is "No history recorded for this voucher." (`frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:289`) | `frontend/src/app/dashboard/finance/ledger/page.tsx:346`, `frontend/src/app/dashboard/finance/ledger/page.tsx:352`, `frontend/src/app/dashboard/finance/ledger/page.tsx:356`, `frontend/src/app/dashboard/finance/ledger/page.tsx:383` |

The list is loaded from `GET /accounts/journal-entries` with the filters (`frontend/src/app/dashboard/finance/ledger/page.tsx:167`). A scope note component is drawn above the table so a user with a narrow data scope sees why records are missing (`frontend/src/app/dashboard/finance/ledger/page.tsx:269`).

**Row actions** (`frontend/src/app/dashboard/finance/ledger/page.tsx:319`).

| Status | Action | Shown when | Source |
|---|---|---|---|
| draft | "Submit for approval" | The draft has no pending approval and the user has `journal_vouchers` Submit | `frontend/src/app/dashboard/finance/ledger/page.tsx:322` |
| draft | "Post" | The user did not draft it and has `journal_vouchers` Approve. Opens "Post this journal?" | `frontend/src/app/dashboard/finance/ledger/page.tsx:327`, `frontend/src/app/dashboard/finance/ledger/page.tsx:398` |
| draft | "Awaiting another user" (grey note, hover "Posted by another finance user (maker-checker)") | The user drafted it | `frontend/src/app/dashboard/finance/ledger/page.tsx:325` |
| draft | "Discard" | The delete check passes (Delete on the tab and own draft) | `frontend/src/app/dashboard/finance/ledger/page.tsx:330` |
| posted | "Reverse" | The reversal is allowed (section 7); otherwise a grey note "Reversal entry", "No reverse permission" or "Correct via source" with the reason as hover text | `frontend/src/app/dashboard/finance/ledger/page.tsx:333`, `frontend/src/app/dashboard/finance/ledger/page.tsx:336` |

**Confirmation dialogs.** "Post this journal?" says "Posting gives it a JV number and updates every ledger on it (<amount>). After posting it can only be corrected by reversal." with the button "Post Journal" (`frontend/src/app/dashboard/finance/ledger/page.tsx:397`). "Discard this draft?" says "The draft never reached the books, so discarding it leaves no ledger impact. It stays listed as Discarded for the audit trail." with the button "Discard Draft" (`frontend/src/app/dashboard/finance/ledger/page.tsx:407`). The reverse dialog is described in section 7.

### 2.2 New Journal form

The form is titled "New Journal" with the subtitle "Saved as a draft — another finance user posts it (maker-checker)." (`frontend/src/app/dashboard/finance/ledger/page.tsx:566`).

| Field | Rule | Source |
|---|---|---|
| Posting Date | Required, default today | `frontend/src/app/dashboard/finance/ledger/page.tsx:583` |
| Posting Type | Required: Adjustment, Accrual, Correction, Depreciation (the manual types) | `frontend/src/app/dashboard/finance/ledger/page.tsx:48`, `frontend/src/app/dashboard/finance/ledger/page.tsx:588` |
| Auto-reverse On | Shown only for an Accrual. Defaults to the first of the month after the posting date and follows the posting date | `frontend/src/app/dashboard/finance/ledger/page.tsx:503`, `frontend/src/app/dashboard/finance/ledger/page.tsx:592` |
| Lines | Ledger (active posting ledgers), Party (control ledger lines only), Cost Centre (active cost centres), Internal Order (open or in-progress orders), Debit, Credit (typing one clears the other), Remarks. At least two lines; the remove button shows when there are more than two | `frontend/src/app/dashboard/finance/ledger/page.tsx:482`, `frontend/src/app/dashboard/finance/ledger/page.tsx:487`, `frontend/src/app/dashboard/finance/ledger/page.tsx:640`, `frontend/src/app/dashboard/finance/ledger/page.tsx:652` |
| Supporting documents | Files picked here are uploaded after the draft is saved. Required when the Finance setting is on | `frontend/src/app/dashboard/finance/ledger/page.tsx:669` |
| Description / Narration | Optional free text | `frontend/src/app/dashboard/finance/ledger/page.tsx:689` |
| Totals box | Total debit, total credit and the pill "Balanced" or "Difference: <amount> more Dr" / "more Cr" | `frontend/src/app/dashboard/finance/ledger/page.tsx:694`, `frontend/src/app/dashboard/finance/ledger/page.tsx:702` |

The banner says "Use a journal only for entries no document covers — accruals, provisions, corrections, depreciation. Invoices, notes and payments post their own entries. Every journal must balance: total debits = total credits." (`frontend/src/app/dashboard/finance/ledger/page.tsx:576`). For an accrual the hint says "An accrual books an expense or income in the month it belongs to, before the bill arrives. When posted, a reversal is automatically posted on the auto-reverse date (normally the 1st of next month), so the real bill isn't counted twice." (`frontend/src/app/dashboard/finance/ledger/page.tsx:600`).

**Save Draft** is disabled until the entry is balanced and has a debit total above zero, and while saving (`frontend/src/app/dashboard/finance/ledger/page.tsx:499`, `frontend/src/app/dashboard/finance/ledger/page.tsx:569`). Before sending, the form blocks with these messages (`frontend/src/app/dashboard/finance/ledger/page.tsx:511`):

- "<code> — <name> is a party control account: pick the vendor or customer on that line so their ledger stays in step with the control account." (`frontend/src/app/dashboard/finance/ledger/page.tsx:515`)
- "<code> — <name> is an overhead ledger: pick the cost centre that bears this cost, or the internal order it is spent on." Raised when the ledger needs a cost object, has no default cost centre, and the line has neither a cost centre nor an internal order (`frontend/src/app/dashboard/finance/ledger/page.tsx:518`, `frontend/src/app/dashboard/finance/ledger/page.tsx:524`)
- "Attach the working or approval under Supporting documents — a manual journal can't go for approval without it." Raised when the Finance setting makes proof compulsory and no file is picked (`frontend/src/app/dashboard/finance/ledger/page.tsx:527`, `frontend/src/app/dashboard/finance/ledger/page.tsx:528`)

After the draft is saved, proof files upload; a failed upload leaves the journal as a draft with the upload error shown. Then, if the user has `journal_vouchers` Submit, the draft goes straight to its approvers (`frontend/src/app/dashboard/finance/ledger/page.tsx:551`, `frontend/src/app/dashboard/finance/ledger/page.tsx:554`). A new journal's typed data survives a refresh through the shared form draft (`frontend/src/app/dashboard/finance/ledger/page.tsx:476`).

### 2.3 Voucher page (`/dashboard/finance/ledger/voucher?entry=<signed ref>`)

One voucher, opened from Journals, the Day Book or a ledger statement. The link carries a signed record reference; a missing or edited reference shows "This link does not name a voucher. Open the voucher from Journals, the Day Book or a ledger statement." or the link error with a "Back to journals" button (`frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:91`).

| Element | Behaviour | Source |
|---|---|---|
| Header | "Voucher" with the subtitle "One accounting entry — what was posted, its ledger lines (debits equal credits), supporting files and every change made to it." Buttons "Change" and "← Back" | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:156`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:159` |
| "Change" | Shown for a `posted` or `reversed` voucher when the user has `journal_vouchers` Edit. Opens the sheet "Change <number>" (narration and line remarks only) | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:108`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:166` |
| Summary card | Title (the number, or "Draft journal"), amount, narration (or "No narration was written for this voucher."), status pill, "Posted on <date>", and "From <source document>" or "Manual journal" | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:115`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:199` |
| Group "Posting" | Voucher type, Posting type, Posting date, Period / financial year, Amount (Dr = Cr), Source | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:208` |
| Group "Reversal" | Shown when the entry has an auto-reverse date, reverses another entry, or is reversed: Auto-reverses on, Reverses, Reversed by voucher, Reversed on (with the user), Reason | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:216` |
| Group "People" | Drafted by (with date), Posted by | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:227` |
| Lines table | #, Ledger, Cost Centre, Party, Remarks, Dr, Cr, Total | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:233` |
| Supporting documents | Shown with the feature `journal_vouchers.proof` View; locked once the journal is not a draft | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:268` |
| History | Shown with the feature `journal_vouchers.change_history` View. Columns When, Who, What, Details. A text change shows the field with the old and new text | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:55`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:277` |
| Draft note | "This journal is still a draft — approve or discard it from Journals." | `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:305` |

The history action labels are: created "Drafted", submitted "Submitted", posted "Posted", discarded "Discarded", reversed "Reversed", text_changed "Text changed", approved "Approved", rejected "Rejected"; any other action prints its code with underscores replaced by spaces (`frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:31`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:294`). The "Change" sheet says "Only the narration and line remarks can be changed after posting — they move no money.", warns that a wrong ledger, amount, party, cost centre or date is corrected by reversing the voucher, and keeps the hint "Every change is recorded in the voucher history with the old and new text." (`frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:167`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:176`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:192`).

## 3. Voucher types, posting types and numbering

### 3.1 Voucher types and number prefixes

A voucher number is `<PREFIX>/<FY>/<NNNN>`, for example `JV/2026-27/0001`, with a sequence per voucher type per financial year (`backend/app/modules/accounts/models/journal_entry.py:23`).

| Voucher type | Prefix | Screen label | Used by | Source |
|---|---|---|---|---|
| `journal` | JV | Journal | Manual journals, system journals, and every reversal | `backend/app/modules/accounts/models/journal_entry.py:26`, `backend/app/modules/accounts/service.py:361` |
| `payment` | PV | Payment | Vendor, expense and employee payment vouchers | `backend/app/modules/accounts/services/vouchers.py:34` |
| `receipt` | RV | Receipt | Customer receipts and other receipts | `backend/app/modules/accounts/services/vouchers.py:35` |
| `contra` | CV | Contra | Bank and cash transfers | `backend/app/modules/accounts/services/vouchers.py:35` |
| `purchase` | PI | Purchase | Posted vendor invoices | `backend/app/modules/accounts/service.py:899` |
| `sales` | SI | Sales | Posted customer invoices | `backend/app/modules/accounts/service.py:1090` |
| `debit_note` | DN | Debit Note | Debit notes | `backend/app/modules/accounts/services/notes.py:147` |
| `credit_note` | CN | Credit Note | Credit notes | `backend/app/modules/accounts/services/notes.py:147` |
| `opening` | OB | Opening | The one opening-balance voucher | `backend/app/modules/accounts/services/opening.py:83` |

The prefix map is `VOUCHER_TYPES` (`backend/app/modules/accounts/models/journal_entry.py:25`). The screen labels are `VOUCHER_LABELS` (`frontend/src/components/finance/voucherLabels.ts:7`). When the caller passes no voucher type, the engine uses `journal`, except that the posting types `payment`, `receipt`, `contra`, `debit_note`, `credit_note` and `opening` default to the voucher type of the same name (`backend/app/modules/accounts/service.py:41`, `backend/app/modules/accounts/service.py:235`).

### 3.2 How a number is assigned

| Step | Rule | Source |
|---|---|---|
| Placeholder | Every new entry is inserted with the placeholder number `DRAFT-` followed by 12 upper-case hexadecimal characters. The same placeholder form is used by payment vouchers and invoices before posting | `backend/app/modules/accounts/service.py:47`, `backend/app/modules/accounts/service.py:51`, `backend/app/modules/accounts/services/vouchers.py:300` |
| Final number | At posting, an entry still holding a placeholder (or no number) takes the next number of the series `<prefix of its voucher type>/<FY code of the posting date>`. A caller that already owns a voucher number passes it in and the journal shares it (sales invoice SI, notes, payment vouchers) | `backend/app/modules/accounts/service.py:177`, `backend/app/modules/accounts/service.py:181`, `backend/app/modules/accounts/service.py:220` |
| Series store | Table `accounts_number_series`: `series_key` (for example "JV/2026-27") and `last_number`. The row is read with a lock and incremented, never computed as the maximum plus one | `backend/app/modules/accounts/models/settings.py:81`, `backend/app/modules/accounts/models/settings.py:86` |
| Locking | On PostgreSQL an advisory transaction lock on the series key is taken first, then the series row is locked; two users posting at the same moment cannot get the same number. SQLite (tests) has no advisory locks | `backend/app/modules/accounts/services/fiscal.py:90`, `backend/app/modules/accounts/services/fiscal.py:95`, `backend/app/modules/accounts/services/fiscal.py:102` |
| Format | `<key>/<number>` with the number zero-padded to at least four digits (`0001`); a number above 9999 prints with more digits | `backend/app/modules/accounts/services/fiscal.py:109` |
| Financial year in the key | The financial year of the posting date, from `fy_code`: "<start year>-<last two digits of end year>" for a year that spans two calendar years, or just the start year for a year inside one calendar year | `backend/app/modules/accounts/services/fiscal.py:26`, `backend/app/modules/accounts/services/fiscal.py:99` |
| Reset | There is no reset step. A new financial year has a new series key, so numbering restarts at 0001 in each year | `backend/app/modules/accounts/services/fiscal.py:100` |
| Uniqueness | `entry_number` is unique and indexed | `backend/app/modules/accounts/models/journal_entry.py:81` |
| Other series | Bank guarantees ("BG") and payment proposals ("PP") use the same series table | `backend/app/modules/accounts/services/guarantees.py:156`, `backend/app/modules/accounts/services/payment_runs.py:97` |

Look-up by number: `GET /accounts/journal-entries/by-number` strips spaces, converts to upper case and finds the entry. The unknown-number message is "No voucher numbered '<number>'. Check the number in the Day Book — it is <TYPE>/<FY>/<NNNN>, e.g. JV/2026-27/0001. Drafts have no voucher number until posted." (`backend/app/modules/accounts/routes/journal_entries.py:157`, `backend/app/modules/accounts/routes/journal_entries.py:160`).

### 3.3 Posting types

`posting_type` says why an entry exists. The allowed values are fixed in code (`backend/app/modules/accounts/models/journal_entry.py:13`). The manual types a user may pick are `adjustment`, `accrual`, `correction`, `depreciation`; everything else is system-posted (`backend/app/modules/accounts/models/journal_entry.py:20`, `backend/app/modules/accounts/models/journal_entry.py:21`).

| Posting type | Screen label | Posted by (code found) | Source |
|---|---|---|---|
| `adjustment` | Adjustment | Manual journals; also system flows such as write-offs, allocation journals, guarantee invocation and HR expense claims | `backend/app/modules/accounts/services/vouchers.py:492`, `backend/app/modules/accounts/services/vouchers.py:681`, `backend/app/modules/accounts/services/guarantees.py:379`, `backend/app/modules/hr/services/expense_posting.py:77` |
| `accrual` | Accrual | Manual journals only | `backend/app/modules/accounts/models/journal_entry.py:21` |
| `correction` | Correction | Manual journals; also the type of a reversal draft of a non-manual original | `backend/app/modules/accounts/service.py:408` |
| `depreciation` | Depreciation | Manual journals; also the depreciation run | `backend/app/modules/accounts/services/assets.py:127` |
| `opening` | Opening | Opening balance voucher | `backend/app/modules/accounts/services/opening.py:83` |
| `closing_stock` | Closing Stock | Closing-stock valuation | `backend/app/modules/accounts/services/inventory.py:173`, `backend/app/modules/accounts/services/inventory.py:211` |
| `year_end` | Year End | Year-end close | `backend/app/modules/accounts/services/closing.py:84` |
| `gst_setoff` | GST Set-off | GST set-off | `backend/app/modules/accounts/services/gst_returns.py:262` |
| `invoice` | Invoice | Vendor and customer invoices | `backend/app/modules/accounts/service.py:899`, `backend/app/modules/accounts/service.py:1103` |
| `debit_note`, `credit_note` | Debit Note, Credit Note | Notes | `backend/app/modules/accounts/services/notes.py:178` |
| `payment`, `receipt`, `contra` | Payment, Receipt, Contra | Payment, receipt and contra vouchers | `backend/app/modules/accounts/services/vouchers.py:36`, `backend/app/modules/accounts/services/vouchers.py:412` |
| `asset_disposal` | Asset Disposal | Fixed-asset retirement and disposal | `backend/app/modules/accounts/services/asset_accounting.py:440`, `backend/app/modules/accounts/services/assets.py:207` |
| `asset_capitalisation` | none (raw value shown) | Asset capitalisation | `backend/app/modules/accounts/services/asset_accounting.py:234`, `backend/app/modules/accounts/services/asset_accounting.py:303` |
| `fx_difference`, `fx_revaluation` | none (raw value shown) | Foreign-currency differences and month-end revaluation | `backend/app/modules/accounts/services/fx.py:248`, `backend/app/modules/accounts/services/fx.py:383` |
| `co_allocation` | none (raw value shown) | Controlling allocation cycle run | `backend/app/modules/accounts/services/co_allocation.py:363` |
| `salary`, `transfer`, `production_settlement` | none | No code that posts these values was found under `backend/app/modules` | `backend/app/modules/accounts/models/journal_entry.py:16` |

The screen labels are `POSTING_LABELS` (`frontend/src/components/finance/voucherLabels.ts:11`). A posting type without a label is shown as its raw code on the list and cannot be chosen in the Posting Type filter, which is built from the labelled values only (`frontend/src/app/dashboard/finance/ledger/page.tsx:256`, `frontend/src/app/dashboard/finance/ledger/page.tsx:301`).

## 4. Statuses

### 4.1 Status values

| Value | Screen label | Meaning | Source |
|---|---|---|---|
| `draft` | Draft | Validated but not in the books. Holds a placeholder number | `backend/app/modules/accounts/models/journal_entry.py:9`, `frontend/src/components/finance/voucherLabels.ts:4` |
| `posted` | Posted | In the books; has its voucher number | `backend/app/modules/accounts/models/journal_entry.py:9` |
| `reversed` | Reversed | A posted original that a reversal entry has cancelled out. Its lines still count in the books | `backend/app/modules/accounts/models/journal_entry.py:10`, `backend/app/modules/accounts/models/journal_entry.py:12` |
| `cancelled` | Discarded | A draft that was discarded or rejected. Never reached the books | `frontend/src/components/finance/voucherLabels.ts:4`, `backend/app/modules/accounts/service.py:320` |

The statuses whose lines count in every statement, ledger and the Day Book are `posted` and `reversed` (`backend/app/modules/accounts/models/journal_entry.py:12`). The model default for a new row is `posted`, but the engine always inserts `draft` first (`backend/app/modules/accounts/models/journal_entry.py:96`, `backend/app/modules/accounts/service.py:244`).

### 4.2 Transitions

| From | To | Who or what triggers it | Source |
|---|---|---|---|
| (new) | draft | A manual journal is saved, or a reversal draft is created | `backend/app/modules/accounts/service.py:276`, `backend/app/modules/accounts/service.py:406` |
| (new) | draft, then posted in the same transaction | A system posting through `post_journal_entry`: the row is inserted as `draft` so the duplicate-posting indexes apply from the INSERT, then flipped to `posted` | `backend/app/modules/accounts/service.py:244`, `backend/app/modules/accounts/service.py:182` |
| draft | posted | The final approver approves the draft (`post_draft_journal`) | `backend/app/modules/accounts/access.py:352`, `backend/app/modules/accounts/service.py:297` |
| draft | cancelled | The user discards the draft | `backend/app/modules/accounts/service.py:320` |
| draft | cancelled | The approval is rejected: "<user> rejected the draft journal: <comment or 'no reason given'>" | `backend/app/modules/accounts/access.py:365`, `backend/app/modules/accounts/access.py:366`, `backend/app/modules/accounts/access.py:367` |
| draft | draft | The approval is returned or withdrawn: the approval hook does nothing for outcomes other than approved and rejected, so the draft stays and can be submitted again | `backend/app/modules/accounts/access.py:352`, `backend/app/modules/accounts/access.py:365`, `backend/app/modules/accounts/access.py:238` |
| posted | reversed | A reversal entry posts (directly, or when the approved reversal draft posts) | `backend/app/modules/accounts/service.py:366`, `backend/app/modules/accounts/service.py:425` |
| reversed, cancelled | none | Terminal | `backend/app/modules/accounts/service.py:336`, `backend/app/modules/accounts/service.py:318` |

```mermaid
stateDiagram-v2
    [*] --> draft: manual journal saved / reversal draft
    [*] --> posted: system posting (inserted as draft, flipped in the same transaction)
    draft --> posted: final approval (post_draft_journal)
    draft --> cancelled: discard, or approval rejected
    posted --> reversed: reversal entry posted
    reversed --> [*]
    cancelled --> [*]
```

The reversal entry is a separate `posted` entry that points back at the original; the original is never edited or deleted (`backend/app/modules/accounts/service.py:328`).

## 5. The posting engine

### 5.1 `post_journal_entry` step by step

The signature takes the posting date, the lines, the posting type (default `adjustment`), optional voucher type, description, accounting period, reference document type and id, the creating user, an optional pre-assigned entry number, an optional auto-reverse date and, for reversals only, the id of the entry reversed (`backend/app/modules/accounts/service.py:199`). Nothing is written until every check passes; callers roll back on error (`backend/app/modules/accounts/service.py:215`).

1. The lines are copied so the caller's data is not changed (`backend/app/modules/accounts/service.py:227`).
2. `_validate_lines` checks and normalises the lines (section 5.2).
3. Unless the entry is a reversal, default cost centres are filled in and every cost centre and internal order is checked (section 5.4). "Undoing a posting is always allowed" (`backend/app/modules/accounts/service.py:229`).
4. The entry row is inserted with status `draft`, the placeholder number, the voucher type, the posting date, the accounting period (the month of the posting date unless a period is passed) and the totals (`backend/app/modules/accounts/service.py:233`, `backend/app/modules/accounts/service.py:237`).
5. The row is flushed. A unique-index violation becomes a `ValueError` with the "already posted" text of section 5.6 (`backend/app/modules/accounts/service.py:250`).
6. The lines are inserted in order with line numbers 1 to n; the profit centre of each line is derived (`backend/app/modules/accounts/service.py:153`).
7. `_finalize_posting` runs the date checks, assigns the number, sets `posted`, updates the balance cache and posts any auto-reversal (section 5.3).

### 5.2 Line validation (`_validate_lines`)

`_validate_lines` is used by posting, draft creation and draft posting (`backend/app/modules/accounts/service.py:94`). Every amount is rounded to two decimals first and written back.

| Check | Message | Source |
|---|---|---|
| Fewer than two lines | "A journal entry needs at least two lines." | `backend/app/modules/accounts/service.py:97`, `backend/app/modules/accounts/service.py:98` |
| A negative amount | "Line <n>: debit/credit amounts cannot be negative." | `backend/app/modules/accounts/service.py:104`, `backend/app/modules/accounts/service.py:105` |
| Both or neither of debit and credit | "Line <n>: each line must have exactly one of debit or credit amount — not both, not neither." | `backend/app/modules/accounts/service.py:106`, `backend/app/modules/accounts/service.py:107` |
| No ledger | "Line <n>: pick a ledger." | `backend/app/modules/accounts/service.py:108`, `backend/app/modules/accounts/service.py:109` |
| Ledger id unknown | "Line <n>: GL account id <id> not found." | `backend/app/modules/accounts/service.py:116`, `backend/app/modules/accounts/service.py:117` |
| Ledger not active | "Line <n>: GL account '<code> — <name>' is inactive and cannot be posted to." | `backend/app/modules/accounts/service.py:118`, `backend/app/modules/accounts/service.py:119` |
| Ledger is a header | "Line <n>: GL account '<code> — <name>' is a group/header account — postings must go to a posting account." | `backend/app/modules/accounts/service.py:120`, `backend/app/modules/accounts/service.py:121` |
| Vendor and customer on one line | "Line <n>: a line can name a vendor or a customer, not both." | `backend/app/modules/accounts/service.py:122`, `backend/app/modules/accounts/service.py:123` |
| Control ledger without a party, on a manual posting type or an opening entry | "Line <n>: '<code> — <name>' is a control account — name the vendor or customer this line belongs to, or the party ledgers won't agree with it." | `backend/app/modules/accounts/service.py:113`, `backend/app/modules/accounts/service.py:126`, `backend/app/modules/accounts/service.py:127` |
| Total debit not equal to total credit (after rounding each total to two decimals) | "Journal entry is out of balance — total debit <d> does not equal total credit <c> (difference <signed amount>)." | `backend/app/modules/accounts/service.py:132`, `backend/app/modules/accounts/service.py:134`, `backend/app/modules/accounts/service.py:135` |

The control-ledger rule applies to the manual posting types (which includes system flows that post as `adjustment`) and to `opening`, not to system types such as `invoice` (`backend/app/modules/accounts/service.py:113`). There is no automatic round-off on a manual journal: an unbalanced entry is refused, not adjusted.

### 5.3 Date, period and number (`_finalize_posting`)

`_finalize_posting` is the shared tail of posting (`backend/app/modules/accounts/service.py:167`).

1. `fiscal.assert_postable` on the posting date: a financial year must cover the date (once any year is defined), the year must be open, and the date must be after the year's lock date. Messages in section 5.3.2 below and in section 3 of [period-close-and-fiscal.md](period-close-and-fiscal.md) (`backend/app/modules/accounts/service.py:171`).
2. `_check_period_open` on the accounting period (section 5.3.1).
3. An auto-reverse date on or before the posting date is refused: "The auto-reverse date must be after the posting date (an accrual reverses in the next period)." (`backend/app/modules/accounts/service.py:173`, `backend/app/modules/accounts/service.py:174`).
4. The entry takes the financial-year code, the voucher number (section 3.2), status `posted` and `posted_by_id` (`backend/app/modules/accounts/service.py:176`, `backend/app/modules/accounts/service.py:182`, `backend/app/modules/accounts/service.py:183`).
5. The debit and credit of each ledger are added up and applied to the monthly balance cache (`backend/app/modules/accounts/service.py:185`, `backend/app/modules/accounts/service.py:191`; rules in [general-ledger-and-accounts.md](general-ledger-and-accounts.md) section 7).
6. If the entry has an auto-reverse date, the reversal is posted straight away (section 7.5) (`backend/app/modules/accounts/service.py:194`).

For a direct post, `posted_by_id` is the same user as `created_by_id` (`backend/app/modules/accounts/service.py:258`). For a draft, `posted_by_id` is the approver (`backend/app/modules/accounts/service.py:309`).

#### 5.3.1 Period lock

`_check_period_open` runs two tests on the entry's accounting period (the month of the posting date) (`backend/app/modules/accounts/service.py:139`).

| Test | Message | Source |
|---|---|---|
| The period has a close row with status `closed` | "Period <YYYY-MM> is closed — cannot post. Ask someone with Finance › Period Close › Approve to reopen it (Finance › Journals › Period Close) if this posting is genuinely needed." | `backend/app/modules/accounts/service.py:141`, `backend/app/modules/accounts/service.py:143` |
| Any of the ledgers on the entry has a balance row for the period with `is_locked` set | "Period <YYYY-MM> is locked for GL account '<code> — <name>' — cannot post." | `backend/app/modules/accounts/service.py:145`, `backend/app/modules/accounts/service.py:150` |

The first test covers ledgers never posted to in the period; the second is described in the code as belt-and-suspenders once a period has been closed (`backend/app/modules/accounts/service.py:140`, `backend/app/modules/accounts/service.py:144`).

#### 5.3.2 Financial-year gate (`fiscal.assert_postable`)

| Test | Message | Source |
|---|---|---|
| Years are defined but none covers the date | "No financial year covers <dd-Mon-YYYY>. Ask an admin to add it under Company Info > Financial Years before posting on that date." | `backend/app/modules/accounts/services/fiscal.py:51` |
| The year is closed | "Financial year <code> is closed — nothing can be posted on <dd-Mon-YYYY>. An admin must reopen it under Company Info > Financial Years if a correction is genuinely needed." | `backend/app/modules/accounts/services/fiscal.py:62`, `backend/app/modules/accounts/services/fiscal.py:63` |
| The date is on or before the lock date | "Books for <code> are locked up to <dd-Mon-YYYY> — post on a later date, or ask an admin to move the lock date under Company Info > Financial Years." | `backend/app/modules/accounts/services/fiscal.py:67`, `backend/app/modules/accounts/services/fiscal.py:68` |

### 5.4 Cost centre, internal order and profit centre rules

`controlling.apply_account_assignment` fills defaults and checks the cost objects on the lines; it runs at direct posting (not for a reversal), at draft creation and again at draft posting (`backend/app/modules/accounts/service.py:229`, `backend/app/modules/accounts/service.py:272`, `backend/app/modules/accounts/service.py:308`). The comment at draft posting says it is re-checked because the order may have closed or the cost centre lapsed since the draft was saved (`backend/app/modules/accounts/service.py:306`).

| Rule | Source |
|---|---|
| A line naming an internal order takes the order's cost centre when it has none. A line with no cost centre and no order takes the ledger's default cost centre | `backend/app/modules/accounts/services/controlling.py:141`, `backend/app/modules/accounts/services/controlling.py:143` |
| An internal order id that does not exist: "<line>: internal order #<id> doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/controlling.py:139` |
| A cost centre id that does not exist: "<line>: cost centre #<id> doesn't exist — pick it again from the list." | `backend/app/modules/accounts/services/controlling.py:148` |
| An order that is not in a postable status: "<line>: internal order '<code> — <name>' is <status label> — no new postings are allowed on it. Post to another order, or <how to reopen>." | `backend/app/modules/accounts/services/controlling.py:87`, `backend/app/modules/accounts/services/controlling.py:91` |
| An order whose dates do not cover the posting date: "<line>: internal order '<code> — <name>' runs <from> to <to>, but the posting date is <date>. Change the date, or extend the order's dates under Finance › Masters › Internal Orders." | `backend/app/modules/accounts/services/controlling.py:95`, `backend/app/modules/accounts/services/controlling.py:96` |
| A cost centre that is not active: "<line>: cost centre '<code> — <name>' is <status> — postings to it are blocked. Pick an active cost centre, or re-activate it under Organization › Plants › (plant) › Cost centres." | `backend/app/modules/accounts/services/controlling.py:102`, `backend/app/modules/accounts/services/controlling.py:103` |
| A cost centre whose validity does not cover the posting date: "<line>: cost centre '<code> — <name>' is valid <from> to <to>, but the posting date is <date>. Pick a cost centre valid on that date, or extend its validity under Organization › Plants › (plant) › Cost centres." | `backend/app/modules/accounts/services/controlling.py:108`, `backend/app/modules/accounts/services/controlling.py:109` |
| A ledger flagged cost-object-required on a line with neither a cost centre nor an order, where enforcement applies: "<line>: ledger '<code> — <name>' is an overhead ledger and needs a cost centre or an internal order — pick the cost centre that bears this cost (or the order it is spent on). Finance can set a default cost centre on the ledger, or untick 'Cost object required', under Finance › Masters › Ledgers." | `backend/app/modules/accounts/services/controlling.py:150`, `backend/app/modules/accounts/services/controlling.py:152` |

The line label is "Line <n>". Enforcement of "cost object required" applies to the manual posting types (which includes the system flows that post as `adjustment`), to a purchase invoice (`invoice` with voucher type `purchase`), and to a payment voucher (`payment` with voucher type `payment`); system postings such as closing stock, GST set-off and year-end do not enforce it (`backend/app/modules/accounts/services/controlling.py:75`, `backend/app/modules/accounts/services/controlling.py:80`, `backend/app/modules/accounts/services/controlling.py:82`, `backend/app/modules/accounts/services/controlling.py:84`). The profit centre of a line is derived at posting from the line's cost centre (falling back to the cost centre's branch segment), then from its internal order's cost centre, then from the entry's source document, and finally from the default profit centre; an explicit profit centre id is validated instead of derived; details are in [controlling-and-cost-centers.md](controlling-and-cost-centers.md) (`backend/app/modules/accounts/services/profit_centers.py:143`, `backend/app/modules/accounts/services/profit_centers.py:157`, `backend/app/modules/accounts/services/profit_centers.py:166`, `backend/app/modules/accounts/services/profit_centers.py:171`, `backend/app/modules/accounts/services/profit_centers.py:175`, `backend/app/modules/accounts/services/profit_centers.py:177`).

### 5.5 Rounding

Every line amount is rounded to two decimals before the balance test, each total is rounded to two decimals, and the cache applies rounded sums per ledger (`backend/app/modules/accounts/service.py:101`, `backend/app/modules/accounts/service.py:132`, `backend/app/modules/accounts/service.py:191`). Money columns are NUMERIC(18,2) in the database (`backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:8`, `backend/alembic/versions/a8c3e5f7b9d1_accounts_standards_upgrade.py:28`). Round-off on a document is carried by the document and posted through the round-off helper (section 6).

### 5.6 Duplicate-posting guard

Two layers stop a document from reaching the books twice.

**Row locks.** Before a document is posted or reversed, the service takes `SELECT ... FOR UPDATE` on the row and re-reads it. The second of two simultaneous requests waits, then sees the first request's committed status instead of a stale one (`backend/app/modules/accounts/service.py:55`, `backend/app/modules/accounts/service.py:63`). `post_draft_journal`, `reverse_journal_entry`, `create_reversal_draft` and `complete_reversal` use it (`backend/app/modules/accounts/service.py:298`, `backend/app/modules/accounts/service.py:333`, `backend/app/modules/accounts/service.py:380`, `backend/app/modules/accounts/service.py:419`).

**Unique indexes.** Partial unique indexes make a double posting impossible even on a path that forgets to lock. They hold from the INSERT, because a journal is inserted as `draft` and flipped to `posted` in the same transaction (`backend/app/modules/accounts/models/journal_entry.py:30`).

| Index | Meaning | Source |
|---|---|---|
| `uq_je_one_posting_per_document` | One live original journal per business document (type plus id). A reversal is excluded; a reversed original no longer counts, so the remedy for a double posting is to reverse the extra voucher | `backend/app/modules/accounts/models/journal_entry.py:48`, `backend/app/modules/accounts/models/journal_entry.py:34` |
| `uq_je_one_reversal_per_entry` | At most one live reversal per journal | `backend/app/modules/accounts/models/journal_entry.py:50` |
| `uq_je_one_year_end_per_fy` | One live year-end close per financial year, keyed on the posting date | `backend/app/modules/accounts/models/journal_entry.py:54` |
| `uq_je_one_gst_setoff_per_period` | One live GST set-off per accounting period | `backend/app/modules/accounts/models/journal_entry.py:56` |
| `uq_je_one_opening` | One live opening voucher | `backend/app/modules/accounts/models/journal_entry.py:58` |

"Live" means status `draft` or `posted` (`backend/app/modules/accounts/models/journal_entry.py:39`). The year-end, GST and opening indexes exclude reversals because a reversal keeps its original's posting type (`backend/app/modules/accounts/models/journal_entry.py:42`).

When an index rejects the INSERT, the engine raises one of these messages (`backend/app/modules/accounts/service.py:72`):

| Case | Message | Source |
|---|---|---|
| A reversal of an already-reversed entry | "This journal entry has already been reversed (someone else did it at the same moment) — reload the page to see the reversal." | `backend/app/modules/accounts/service.py:75`, `backend/app/modules/accounts/service.py:76` |
| A second journal for a document | "This <document type> has already been posted to the books (someone else posted it at the same moment) — reload the page; nothing was posted twice." | `backend/app/modules/accounts/service.py:77`, `backend/app/modules/accounts/service.py:79` |
| A second year-end close | "The financial year ending <dd-Mon-YYYY> has already been closed — reload the page." | `backend/app/modules/accounts/service.py:81`, `backend/app/modules/accounts/service.py:82` |
| A second GST set-off | "The GST set-off for <YYYY-MM> is already posted — reload the page. Reverse it first to redo it." | `backend/app/modules/accounts/service.py:83`, `backend/app/modules/accounts/service.py:84` |
| A second opening voucher | "Opening balances were already posted — reload the page. Reverse that voucher first if it has to be re-entered." | `backend/app/modules/accounts/service.py:85`, `backend/app/modules/accounts/service.py:86` |
| Any other clash | "This journal clashes with one already posted — reload the page." | `backend/app/modules/accounts/service.py:87` |

The index violation test accepts SQLSTATE 23505 or SQLite's "UNIQUE constraint failed" text (`backend/app/modules/accounts/service.py:66`).

**Stale-form protection.** The journal entry also carries `lock_version` (optimistic lock). The frontend sends the version it loaded as `X-Lock-Version` on a PUT, PATCH, POST or DELETE to `/accounts/journal-entries/<id>/...`; if someone saved in between, the save is refused with status 409 and the text "This journal entry was changed by <name> at <time> after you opened it, so your save was not applied (it would have overwritten their changes). Reload the page to see the latest version, then re-apply your edits." A request without the header behaves as before (`backend/app/modules/accounts/models/journal_entry.py:74`, `backend/app/core/optimistic_lock.py:8`, `backend/app/core/optimistic_lock.py:30`, `backend/app/core/optimistic_lock.py:51`).

## 6. Tax and round-off line helpers

Document posting code builds lines with three helpers; manual journals never use them. They are listed here because every GST posting passes through them. The invoice flows that call them are in [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md) and [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md); tax rates and the CGST/SGST/IGST split are in [gst-and-tax.md](gst-and-tax.md).

| Helper | What it builds | Rules | Source |
|---|---|---|---|
| `tax_journal_lines(kind, side, cgst, sgst, igst, remarks)` | One line per non-zero tax component. `kind` is `input` or `output`; `side` is `debit` or `credit` | The ledger is the role `<tax>_<kind>` (for example `cgst_input`, `igst_output`). An amount that is empty or not above zero after rounding to two decimals produces no line. The remark is "<CGST/SGST/IGST> — <remarks>" | `backend/app/modules/accounts/service.py:459`, `backend/app/modules/accounts/service.py:462`, `backend/app/modules/accounts/service.py:463`, `backend/app/modules/accounts/service.py:464` |
| `round_off_line(round_off, party_side, remarks)` | At most one line on the `round_off` ledger | A zero round-off gives no line. `party_side` is the side on which the party's total sits. A positive round-off increases the party total, so the round-off ledger takes the opposite side; a negative round-off puts it on the same side as the party. The amount is the absolute value; the remark is "Round off — <remarks>" | `backend/app/modules/accounts/service.py:468`, `backend/app/modules/accounts/service.py:471`, `backend/app/modules/accounts/service.py:474`, `backend/app/modules/accounts/service.py:475`, `backend/app/modules/accounts/service.py:476` |
| `_grouped_ledger_lines(doc_lines, side, remarks, party)` | One journal line per (ledger, cost centre, internal order) | The taxable amounts of document lines are summed per group, rounded to two decimals; a group that is zero or negative is dropped. A 40-line bill therefore posts a short journal while cost-centre and order reporting still work | `backend/app/modules/accounts/service.py:441`, `backend/app/modules/accounts/service.py:445`, `backend/app/modules/accounts/service.py:451` |
| `_validate_doc_ledgers(gl_ids, purpose)` | Validation only | Refuses a ledger that is not found, is inactive or a header, or is a party control ledger | `backend/app/modules/accounts/service.py:479` |

The messages of `_validate_doc_ledgers` are "Ledger id <id> not found.", "Ledger '<code> — <name>' can't take <purpose> — it's inactive or a group account." and "Ledger '<code> — <name>' is a party control account — pick the <purpose> ledger itself." (`backend/app/modules/accounts/service.py:484`, `backend/app/modules/accounts/service.py:486`, `backend/app/modules/accounts/service.py:488`). The ledger roles used by the helpers resolve through `ledger_id_for` and raise the role messages of [general-ledger-and-accounts.md](general-ledger-and-accounts.md) section 5.1 when no active ledger can be found.

Two worked examples of the sign rule, taken from the code comments, are: a purchase invoice has the party (vendor) on the credit side, so a positive round-off is posted as a debit on the round-off ledger; a sales invoice has the party on the debit side, so a positive round-off is posted as a credit (`backend/app/modules/accounts/service.py:896`, `backend/app/modules/accounts/service.py:1100`).

## 7. Manual journals and reversals

### 7.1 Lifecycle of a manual journal

| Step | What happens | Source |
|---|---|---|
| 1. Draft | `POST /accounts/journal-entries` validates the lines, applies cost-object rules, checks that a financial year covers the date and that the auto-reverse date is after the posting date, then saves a `draft` with voucher type `journal` and the placeholder number. It does not check that the year or month is open (that is done when the draft posts) | `backend/app/modules/accounts/routes/journal_entries.py:259`, `backend/app/modules/accounts/service.py:263`, `backend/app/modules/accounts/service.py:271`, `backend/app/modules/accounts/service.py:272`, `backend/app/modules/accounts/service.py:273`, `backend/app/modules/accounts/service.py:274` |
| 2. Submit | `POST .../{id}/submit` sends the draft to the approval workflow "Manual journal voucher" | `backend/app/modules/accounts/routes/journal_entries.py:284` |
| 3. Approve and post | The approver approves; the last approval posts the journal. `POST .../{id}/post` is the approver's one click | `backend/app/modules/accounts/routes/journal_entries.py:304`, `backend/app/modules/accounts/access.py:346` |
| 3b. Reject | The draft becomes `cancelled` | `backend/app/modules/accounts/access.py:365` |
| 4. Discard | The maker discards an unposted draft | `backend/app/modules/accounts/routes/journal_entries.py:322` |

**Create.** `create_draft_journal` refuses a posting type that is not manual: "'<type>' isn't a manual journal type — pick one of: adjustment, accrual, correction, depreciation." Then it runs the line validation (section 5.2) and the cost-object rules with enforcement on (section 5.4), and `fiscal.fiscal_year_for` to fail early on a date outside every financial year (`backend/app/modules/accounts/service.py:268`, `backend/app/modules/accounts/service.py:269`, `backend/app/modules/accounts/service.py:271`, `backend/app/modules/accounts/service.py:272`, `backend/app/modules/accounts/service.py:273`). The audit row is "<user> drafted a <type> journal for <total>." (`backend/app/modules/accounts/routes/journal_entries.py:273`).

**Submit.** The route refuses a non-draft: "Only a draft journal can be submitted for approval (current status: '<status>')." It then requires proof when the Finance setting is on (section 7.2) and starts the approval with the drafter excluded as an approver. The approval title is "Journal (<type>) — <description or 'manual journal'>", the reference is "Draft journal of <dd-Mon-YYYY>", the amount is the total debit and the context carries the posting type (`backend/app/modules/accounts/routes/journal_entries.py:294`, `backend/app/modules/accounts/routes/journal_entries.py:296`, `backend/app/modules/accounts/routes/journal_entries.py:278`). A draft that already has a pending approval gives status 409 "<reference> is already waiting for approval (<stage>). Withdraw it from the Approval panel first if you need to change it." (`backend/app/modules/accounts/access.py:246`). The audit row is "<user> submitted a draft journal of <total> for approval." (`backend/app/modules/accounts/routes/journal_entries.py:299`).

**Post.** The route refuses a non-draft: "Only a draft journal can be posted (current status: '<status>')." Then `approve_now` decides the pending approval, or, for a draft nobody has submitted, submits it on the drafter's behalf and decides it in the same transaction (`backend/app/modules/accounts/routes/journal_entries.py:315`, `backend/app/modules/accounts/access.py:254`, `backend/app/modules/accounts/access.py:266`, `backend/app/modules/accounts/access.py:269`).

**What the final approval does** (`_journal_decided`, `backend/app/modules/accounts/access.py:346`):

1. Nothing happens if the entry is gone or no longer a draft.
2. On approval: the proof rule is checked again, `post_draft_journal` posts it, and the audit row "<approver> approved and posted journal entry <number>." is written. If the draft is a reversal draft, `complete_reversal` marks the original `reversed` and writes "<approver> approved the reversal of journal entry <original number> (posted as <number>)." (`backend/app/modules/accounts/access.py:352`, `backend/app/modules/accounts/access.py:357`, `backend/app/modules/accounts/access.py:358`, `backend/app/modules/accounts/access.py:363`).
3. On rejection: the draft is set to `cancelled`.

**`post_draft_journal`** (`backend/app/modules/accounts/service.py:297`): locks the row; "Journal entry not found." if missing; "Only a draft journal can be posted (current status: '<status>')." if not a draft; the maker-checker test (section 7.3); re-validates the lines; re-applies the cost-object rules with enforcement on; then `_finalize_posting` with `posted_by_id` set to the approver.

**Discard.** `discard_draft_journal` sets `cancelled`; it refuses a non-draft: "Only a draft can be discarded — a posted entry is corrected by reversing it (current status: '<status>')." and an unknown id: "Journal entry not found." (`backend/app/modules/accounts/service.py:314`, `backend/app/modules/accounts/service.py:317`, `backend/app/modules/accounts/service.py:318`). The route first applies the company delete rule (Delete on the Journal Vouchers tab and only the creator's own draft, admins excepted), with the text "You can only delete a draft journal you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." Then, for a draft with a pending approval, it cancels that approval; the engine allows this to the person who submitted it, an admin or a holder of the tab's Cancel permission, otherwise "Only the person who submitted it (or someone with the Cancel permission on this tab) can cancel this approval request." (`backend/app/modules/accounts/routes/journal_entries.py:328`, `backend/app/modules/accounts/routes/journal_entries.py:330`, `backend/app/modules/accounts/routes/journal_entries.py:331`, `backend/app/core/permissions.py:148`, `backend/app/modules/organization/services/approval_engine.py:1090`, `backend/app/modules/organization/services/approval_engine.py:1093`). The audit row is "<user> discarded a draft journal." (`backend/app/modules/accounts/routes/journal_entries.py:335`).

### 7.2 Supporting documents (proof)

When the Finance setting `proof_required_journal` is on, a manual journal cannot be submitted or approved without a file attached. The setting is a switch labelled "Working compulsory on manual journals"; its default in code is on (`backend/app/modules/accounts/settings.py:48`). The check, `ensure_journal_proof`, answers with status 400: "Attach the working or approval behind this journal first — open the draft in Finance › Journals, Supporting documents › Upload. (Finance › Settings › Supporting documents makes this compulsory.)" (`backend/app/modules/accounts/services/proof.py:50`, `backend/app/modules/accounts/services/proof.py:56`). It runs at submit, at final approval, and when a reversal draft is created (section 7.4) (`backend/app/modules/accounts/routes/journal_entries.py:296`, `backend/app/modules/accounts/access.py:354`, `backend/app/modules/accounts/routes/journal_entries.py:374`). Files are `FinanceAttachment` rows; deleted files do not count (`backend/app/modules/accounts/services/proof.py:21`). The attachments feature of the tab is `journal_vouchers.proof` (`backend/app/core/features/accounts.py:35`). The live value of the switch is a setting; see Open questions.

### 7.3 Maker-checker

The person who recorded a journal can never approve or post it. Three independent layers enforce this:

| Layer | Rule and message | Source |
|---|---|---|
| Approval engine, at submit | The drafter and the submitter are excluded from the approvers of the request; at decision time a user on that excluded list is refused: "You prepared or own this document, so you can't approve it — someone else has to (four-eyes rule)." A requester is refused: "You can't approve your own request — someone else has to (four-eyes rule)." | `backend/app/modules/accounts/access.py:249`, `backend/app/modules/organization/services/approval_engine.py:1015`, `backend/app/modules/organization/services/approval_engine.py:1017`, `backend/app/modules/organization/services/approval_engine.py:1019` |
| `approve_now` (the Post button) | Status 403: "You recorded this manual journal voucher, so you can't approve or post it yourself — another finance user must do that (maker-checker)." (the label of the approval type, in lower case) | `backend/app/modules/accounts/access.py:263`, `backend/app/modules/accounts/access.py:264` |
| `_ensure_not_maker` in `post_draft_journal` | `PermissionError`, shown as status 403: "You recorded this journal, so you can't post it yourself — another finance user must do that." The comment states it applies to admins too | `backend/app/modules/accounts/service.py:303`, `backend/app/modules/accounts/service.py:433`, `backend/app/modules/accounts/service.py:438` |

`_ensure_not_maker(maker_id, checker_id, action, what)` is a general rule used by other documents with `what="invoice"` by default (`backend/app/modules/accounts/service.py:433`). The screen mirrors the rule: the drafter sees "Awaiting another user" in place of "Post" (`frontend/src/app/dashboard/finance/ledger/page.tsx:325`).

### 7.4 Approval workflow and notification

| Item | Value | Source |
|---|---|---|
| Approval type key | `accounts.journal_voucher`, label "Manual journal voucher", entity type `accounts_journal_entry`, URL `/dashboard/finance/ledger`, description "A draft manual journal is posted to the books once approved (maker-checker)." | `backend/app/modules/accounts/access.py:63`, `backend/app/modules/accounts/access.py:73`, `backend/app/modules/accounts/access.py:496`, `backend/app/modules/accounts/access.py:498` |
| Default stage | One stage "Journal approver": approver rule "permission" with `accounts:journal_vouchers:approve`, mode "any" | `backend/app/modules/accounts/access.py:480`, `backend/app/modules/accounts/access.py:503` |
| Type settings | `require_permission` on, `allow_self_approval` off, `distinct_approvers` off | `backend/app/modules/accounts/access.py:494` |
| Context field | Journal type (adjustment, accrual, correction, depreciation) | `backend/app/modules/accounts/access.py:499` |
| On a decision | `_journal_decided` posts on approval and cancels the draft on rejection | `backend/app/modules/accounts/access.py:504` |
| Default state of a workflow row | The row is created inactive the first time the type is used; the code constant is "every approval is OFF until an admin switches it on in Organization › Approval workflows" | `backend/app/modules/organization/services/approval_engine.py:49`, `backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/organization/services/approval_engine.py:366`, `backend/app/modules/organization/services/approval_engine.py:369` |
| Submit event | Event `journal_submitted`, "Journal voucher waiting for approval", to holders of `journal_vouchers` Approve; default channels bell and Teams; skipped for the stage approvers (the engine tells them directly) and the submitter; a member must be able to open the journal under their data scope | `backend/app/core/events/accounts.py:16`, `backend/app/modules/accounts/access.py:127`, `backend/app/modules/accounts/access.py:154`, `backend/app/modules/accounts/access.py:170` |

The event text built by the code is "<title> waiting for approval" with the message "<submitter> submitted <title> for <amount>; it needs approval. Open it in Finance and approve or reject it from the Approval panel." (`backend/app/modules/accounts/access.py:164`, `backend/app/modules/accounts/access.py:166`).

### 7.5 Auto-reversal (accruals)

A journal with an auto-reverse date, normally an accrual, posts its own reversal at the moment it is posted. `_finalize_posting` calls `reverse_journal_entry` with the reason "Auto-reversal", the same user as the poster, and the auto-reverse date as the reversal date. The reversal is therefore created and posted immediately, dated on the auto-reverse date (in the later period), and the original becomes `reversed` straight away. No scheduled job posts it on that date (`backend/app/modules/accounts/service.py:194`, `backend/app/modules/accounts/service.py:195`). If the later date falls in a closed year or period, or on a locked date, the whole posting fails with the corresponding message, because the reversal passes the same date checks (`backend/app/modules/accounts/service.py:171`). The backend accepts an auto-reverse date on any manual type; the screen offers it for accruals only (`backend/app/modules/accounts/service.py:263`, `frontend/src/app/dashboard/finance/ledger/page.tsx:592`). System postings use the same field: closing stock and foreign-currency revaluation pass an auto-reverse date of the next day (`backend/app/modules/accounts/services/inventory.py:177`, `backend/app/modules/accounts/services/fx.py:386`, `backend/app/modules/accounts/services/fx.py:416`).

### 7.6 Reversal

`POST /accounts/journal-entries/{id}/reverse` takes a mandatory `reason` and an optional `reversal_date` (`backend/app/modules/accounts/schemas/journal_entry.py:49`). It needs the feature permission `accounts:journal_vouchers.reversal:cancel` (the feature action "cancel" maps to the tab action "reject") (`backend/app/modules/accounts/routes/journal_entries.py:346`, `backend/app/core/features/accounts.py:29`).

**Reversibility from Journals.** The route first checks the original with `_check_reversible`, in this order (`backend/app/modules/accounts/routes/journal_entries.py:49`):

| Test | Message | Source |
|---|---|---|
| The entry is itself a reversal | "<number> is itself a reversal — reversing it again would just re-post the original. If the original was right after all, post a fresh journal for it instead." | `backend/app/modules/accounts/routes/journal_entries.py:50`, `backend/app/modules/accounts/routes/journal_entries.py:51` |
| The entry was posted by a document | "<number> was posted by a <document type> so it can't be reversed from Journals — <fix>, so the document and the books stay in step." (the document type with underscores shown as spaces) | `backend/app/modules/accounts/routes/journal_entries.py:55`, `backend/app/modules/accounts/routes/journal_entries.py:58` |
| The posting type is a period-end process | "<number> is a <posting type> entry and can't be reversed from Journals — <fix>." | `backend/app/modules/accounts/routes/journal_entries.py:62`, `backend/app/modules/accounts/routes/journal_entries.py:63` |

The fix text per reference document type (`backend/app/modules/accounts/routes/journal_entries.py:30`):

| Reference document type | Fix text |
|---|---|
| `vendor_invoice` | raise a debit note against the vendor invoice (Finance > Notes) |
| `ar_transaction` | raise a credit note against the sales invoice (Finance > Notes) |
| `party_note` | cancel the debit/credit note itself (Finance > Notes) |
| `payment_transaction` | cancel the voucher (Finance > Payments) |
| `payment_allocation` | remove the advance adjustment from the voucher's settlements (Finance > Payments) |
| `settlement_adjustment` | cancel the write-off (Finance > Payments > Write-offs) |
| `depreciation_run` | reverse the depreciation run (Finance > Assets > Depreciation) |
| `fixed_asset` | correct the asset disposal on the asset itself (Finance > Assets) |
| `inventory_valuation` | cancel the closing-stock valuation (Finance > Inventory) |
| `inventory_valuation_cancel` | post a fresh closing-stock valuation (Finance > Inventory) — this entry cancelled the old one |
| any other type | correct it through the <type with spaces> that posted it |

The fix text per process posting type (`backend/app/modules/accounts/routes/journal_entries.py:42`): `year_end` "use Reports > Year-end > Reopen — that also reopens the financial year"; `closing_stock` "cancel the closing-stock valuation (Finance > Inventory)"; `asset_disposal` "correct the asset disposal on the asset itself (Finance > Assets)". A manual journal, an opening voucher and any entry with no reference document and a posting type other than those three can be reversed here. The screen mirrors the rule in `reverseBlockedReason` and shows the same reasons as hover text (`frontend/src/app/dashboard/finance/ledger/page.tsx:427`). The screen version also shows "Reversing a journal needs 'Cancel' on Finance & Accounting › Journal Vouchers › Reverse posted journals. Ask an admin to tick it on your role in Organization › Role & Permissions." when the user lacks the feature (`frontend/src/app/dashboard/finance/ledger/page.tsx:433`).

**The reverse dialog.** Title "Reverse <number>?", subtitle "A draft journal with every Dr and Cr swapped is created and sent for approval. The original stays posted until that reversal is approved.", a required Reason, an optional Reversal date ("Blank = today. Entries raised by an invoice, note or payment voucher must be corrected through that document instead."), and the button "Request Reversal" (`frontend/src/app/dashboard/finance/ledger/page.tsx:443`, `frontend/src/app/dashboard/finance/ledger/page.tsx:444`, `frontend/src/app/dashboard/finance/ledger/page.tsx:456`).

**Two paths.** After the reversibility check the route chooses (`backend/app/modules/accounts/routes/journal_entries.py:353`):

| Path | When | What happens | Source |
|---|---|---|---|
| Direct reversal | The original is an opening entry, or the "Manual journal voucher" approval is switched off | The reversal posts at once with `reverse_journal_entry`; the original becomes `reversed`; the audit rows "<user> reversed journal entry — <reason>" and "Reversal entry <number> posted by <user>." are written. For an opening entry its bill-wise open items are released first | `backend/app/modules/accounts/routes/journal_entries.py:353`, `backend/app/modules/accounts/routes/journal_entries.py:358`, `backend/app/modules/accounts/routes/journal_entries.py:363`, `backend/app/modules/accounts/routes/journal_entries.py:365`, `backend/app/modules/accounts/routes/journal_entries.py:366` |
| Reversal as a draft | Otherwise | `create_reversal_draft` creates a draft journal with every line's debit and credit swapped. The draft goes through the journal approval; the original becomes `reversed` only when that draft is approved and posts (`complete_reversal`). The audit rows "<user> asked to reverse journal entry — <reason>. The reversal is draft journal <draft number>; it posts when another approver approves it." and "<user> submitted the reversal draft for approval." are written | `backend/app/modules/accounts/routes/journal_entries.py:369`, `backend/app/modules/accounts/routes/journal_entries.py:371`, `backend/app/modules/accounts/routes/journal_entries.py:381`, `backend/app/modules/accounts/routes/journal_entries.py:385` |

The comment in the route explains the direct path: while the Manual journal approval is switched off, a draft plus approval "would only fail on the maker-checker rule with nobody to approve" (`backend/app/modules/accounts/routes/journal_entries.py:359`).

In the draft path, if the Finance setting makes proof compulsory and the reversal draft has no file, the draft is created but not submitted; the user attaches a file and submits it as usual (`backend/app/modules/accounts/routes/journal_entries.py:373`, `backend/app/modules/accounts/routes/journal_entries.py:377`).

**Rules of `create_reversal_draft`** (`backend/app/modules/accounts/service.py:374`):

| Rule | Message | Source |
|---|---|---|
| Original not found | "Journal entry not found." | `backend/app/modules/accounts/service.py:381` |
| Original not posted | "Only a posted journal entry can be reversed (current status: '<status>')." | `backend/app/modules/accounts/service.py:383`, `backend/app/modules/accounts/service.py:384` |
| Original is a reversal | "<number> is itself a reversal and can't be reversed again — post a fresh journal instead." | `backend/app/modules/accounts/service.py:385`, `backend/app/modules/accounts/service.py:386` |
| No reason | "Give a reason for the reversal — it goes on the audit trail." | `backend/app/modules/accounts/service.py:387`, `backend/app/modules/accounts/service.py:388` |
| A live reversal already exists | "<number> already has a reversal (waiting for approval | posted as <reversal number>) — approve or discard that draft first | it can only be reversed once." The text shows the matching half for a draft or a posted reversal | `backend/app/modules/accounts/service.py:389`, `backend/app/modules/accounts/service.py:392` |
| A manual journal line settled bills | "<number> has been allocated against open bills — remove those allocations first (Finance > Outstanding > the bill's settlements), then reverse it." | `backend/app/modules/accounts/service.py:394`, `backend/app/modules/accounts/service.py:398` |
| Reversal date before the original | "A reversal can't be dated before the original entry (<dd-Mon-YYYY>)." The default date is today | `backend/app/modules/accounts/service.py:400`, `backend/app/modules/accounts/service.py:402` |

The draft description is "Reversal of <original number>: <reason>"; its posting type is the original's when that is a manual type, otherwise `correction`; the reversal draft keeps no reference document (`backend/app/modules/accounts/service.py:406`, `backend/app/modules/accounts/service.py:408`). The draft is linked to the original by `reverses_journal_entry_id` (`backend/app/modules/accounts/service.py:410`).

**Rules of `reverse_journal_entry`** (the direct and system path, `backend/app/modules/accounts/service.py:325`): the original is locked; "Journal entry not found."; "Only a posted journal entry can be reversed (current status: '<status>')."; "<number> is itself a reversal and can't be reversed again — post a fresh journal instead." (unless the system flag `allow_reversal_of_reversal` is passed, which only system undo flows use, for example cancelling a closing-stock valuation); "Give a reason for the reversal — it goes on the audit trail."; the bills-allocated message above; and "A reversal can't be dated before the original entry (<date>)." (`backend/app/modules/accounts/service.py:333`, `backend/app/modules/accounts/service.py:335`, `backend/app/modules/accounts/service.py:337`, `backend/app/modules/accounts/service.py:339`, `backend/app/modules/accounts/service.py:340`, `backend/app/modules/accounts/service.py:341`, `backend/app/modules/accounts/service.py:348`, `backend/app/modules/accounts/service.py:352`). It then builds the reversal lines by swapping debit and credit of every line, and posts them through `post_journal_entry` as a new entry with posting type of the original, voucher type `journal`, the description "Reversal of <number>: <reason>", the original's reference document (when it has one) and `reverses_journal_entry_id`. Finally the original is marked `reversed` with the reversal date, reason and user (`backend/app/modules/accounts/service.py:354`, `backend/app/modules/accounts/service.py:359`, `backend/app/modules/accounts/service.py:366`).

**Effect of a reversal.**

- A reversal entry has its own JV number, because reversals always take voucher type `journal` (`backend/app/modules/accounts/service.py:361`).
- Both entries stay in the books. The original keeps counting (status `reversed`) and the reversal cancels it out, so a statement run for a date range that includes only one of them shows only that one (`backend/app/modules/accounts/models/journal_entry.py:10`).
- A reversal skips the cost-object rules (`reverses_journal_entry_id` is set), but it still passes the financial-year gate and the period lock (`backend/app/modules/accounts/service.py:229`, `backend/app/modules/accounts/service.py:171`).
- When the reversal posts as a draft, `complete_reversal` runs and requires the original to still be posted: "The entry this reversal undoes (<number>) is no longer posted (it is <status>), so the reversal can't be posted. Reject this draft." (`backend/app/modules/accounts/service.py:415`, `backend/app/modules/accounts/service.py:420`, `backend/app/modules/accounts/service.py:421`).
- The voucher page of the original shows "Reversed by voucher", "Reversed on" with the user, and the reason; the reversal shows "Reverses" with a link back (`backend/app/modules/accounts/routes/journal_entries.py:168`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:216`).

### 7.7 Changing the text of a posted voucher

`PATCH /accounts/journal-entries/{id}/details` changes the narration and the remarks of lines of a `posted` or `reversed` voucher. Ledger, amount, party, cost centre and dates never change (that is a reversal). It needs `accounts:journal_vouchers:edit` (`backend/app/modules/accounts/routes/journal_entries.py:210`, `backend/app/modules/accounts/routes/journal_entries.py:217`). The body is `description` and a list of `{line_id, remarks}`; omitted fields stay as they are (`backend/app/modules/accounts/schemas/journal_entry.py:54`, `backend/app/modules/accounts/schemas/journal_entry.py:59`).

| Rule | Message | Source |
|---|---|---|
| The entry is a draft or discarded | "Only a posted voucher's text can be changed here. A draft is corrected by discarding it and drafting it again; a discarded draft never reached the books." | `backend/app/modules/accounts/routes/journal_entries.py:222`, `backend/app/modules/accounts/routes/journal_entries.py:223` |
| A line id is not on the voucher | "Line #<id> is not on <number>. Reload the voucher and try again." | `backend/app/modules/accounts/routes/journal_entries.py:241`, `backend/app/modules/accounts/routes/journal_entries.py:242` |
| Nothing changed | "Nothing changed — edit the narration or a line remark before saving." | `backend/app/modules/accounts/routes/journal_entries.py:249`, `backend/app/modules/accounts/routes/journal_entries.py:250` |

Text is trimmed, and an empty text becomes empty. Every actual change writes one audit row with action `text_changed`, the field name ("description" or "line <n> remarks"), the old value, the new value and the summary "<user> changed the <field> of <number>." (`backend/app/modules/accounts/routes/journal_entries.py:230`, `backend/app/modules/accounts/routes/journal_entries.py:233`, `backend/app/modules/accounts/routes/journal_entries.py:247`, `backend/app/modules/accounts/routes/journal_entries.py:251`).

## 8. Routes

All routes are under `/api/v1/accounts/journal-entries` (`backend/app/modules/accounts/routes/journal_entries.py:25`). The generated route list is [Accounts API](../../03-reference/api/accounts.md).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `` | View on `journal_vouchers` | List entries. Filters: `accounting_period`, `status`, `voucher_type`, `posting_type`, `gl_account_id` (entries with any line on that ledger), `from_date`, `to_date` (posting date), `cost_center_id`, `internal_order_id`, `include_sub_cost_centers`. Data scope applied. Ordered by posting date then id, newest first, at most 500. Approval state is attached to drafts only | `backend/app/modules/accounts/routes/journal_entries.py:111`, `backend/app/modules/accounts/routes/journal_entries.py:126`, `backend/app/modules/accounts/routes/journal_entries.py:145`, `backend/app/modules/accounts/routes/journal_entries.py:146` |
| GET `/by-number` | View on `journal_vouchers` | Open a voucher by its number; checks data scope; returns the detail view with the reversal pair | `backend/app/modules/accounts/routes/journal_entries.py:150` |
| GET `/{id}` | View on `journal_vouchers` | One entry, with reversal pair, in data scope. 404 "Journal entry #<id> doesn't exist — it may have been discarded. Refresh the Journal Vouchers list." | `backend/app/modules/accounts/routes/journal_entries.py:184`, `backend/app/modules/accounts/routes/journal_entries.py:106` |
| GET `/{id}/history` | Feature `journal_vouchers.change_history` View | Audit rows of the entry, newest first | `backend/app/modules/accounts/routes/journal_entries.py:193` |
| PATCH `/{id}/details` | `accounts:journal_vouchers:edit` | Change narration and line remarks of a posted voucher | `backend/app/modules/accounts/routes/journal_entries.py:210` |
| POST `` | `accounts:journal_vouchers:create` | Save a manual journal as a draft (status 201) | `backend/app/modules/accounts/routes/journal_entries.py:259` |
| POST `/{id}/submit` | `accounts:journal_vouchers:submit` | Send the draft to approval | `backend/app/modules/accounts/routes/journal_entries.py:284` |
| POST `/{id}/post` | `accounts:journal_vouchers:approve` | The approver's one click | `backend/app/modules/accounts/routes/journal_entries.py:304` |
| POST `/{id}/discard` | View on `journal_vouchers`, then Delete (own draft) | Discard a draft | `backend/app/modules/accounts/routes/journal_entries.py:322` |
| POST `/{id}/reverse` | Feature `journal_vouchers.reversal` Cancel | Reverse a posted entry | `backend/app/modules/accounts/routes/journal_entries.py:340` |

Errors from the service layer pass through `service_errors`: a `ValueError` becomes status 400 with the real text, a `PermissionError` becomes 403, and the transaction is rolled back (`backend/app/modules/accounts/routes/_common.py:24`). The create body (`JournalEntryCreate`) carries `posting_date`, `description`, `posting_type` (default "adjustment"), `auto_reverse_on` and `lines`; a line carries `gl_account_id`, `debit_amount`, `credit_amount`, `cost_center_id`, `internal_order_id`, `vendor_id`, `customer_id`, `due_date` and `remarks` (`backend/app/modules/accounts/schemas/journal_entry.py:5`, `backend/app/modules/accounts/schemas/journal_entry.py:39`). The response carries the approval state (`approval_status`, `approval_stage`, `approval_request_id`) and, on the single-entry view, the reversal pair and the name of the user who reversed it (`backend/app/modules/accounts/schemas/journal_entry.py:107`, `backend/app/modules/accounts/routes/journal_entries.py:168`).

## 9. Who can do what

Permission keys are `accounts:<tab>:<action>` for tabs and `accounts:<tab>.<feature>:<action>` for features. The Journal Vouchers tab carries the actions view, create, edit, delete, approve, reject, export, print, submit and cancel, and two features: Reverse posted journals (`reversal`) and Change history (`change_history`), plus the Supporting documents section (`proof`) (`backend/app/core/permission_registry.py:261`, `backend/app/core/permission_registry.py:37`, `backend/app/core/features/accounts.py:27`).

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See the journal list and open an entry | `accounts:journal_vouchers:view` | Own, assigned (including entries the user approves), department, plant, multi-plant or organization, by role; owner column `created_by_id` | `backend/app/modules/accounts/routes/journal_entries.py:124`, `backend/app/modules/accounts/access.py:92` |
| Save a draft | `accounts:journal_vouchers:create` | Record of the creator | `backend/app/modules/accounts/routes/journal_entries.py:263` |
| Submit a draft | `accounts:journal_vouchers:submit` | In scope | `backend/app/modules/accounts/routes/journal_entries.py:289` |
| Approve and post a draft | `accounts:journal_vouchers:approve`; not the drafter | In scope | `backend/app/modules/accounts/routes/journal_entries.py:308` |
| Discard a draft | `accounts:journal_vouchers:delete` and own draft (admins excepted) | In scope | `backend/app/modules/accounts/routes/journal_entries.py:330` |
| Reverse a posted entry | `accounts:journal_vouchers.reversal:cancel` | In scope | `backend/app/modules/accounts/routes/journal_entries.py:346` |
| Change narration or line remarks of a posted entry | `accounts:journal_vouchers:edit` | In scope | `backend/app/modules/accounts/routes/journal_entries.py:215` |
| See the change history | `accounts:journal_vouchers.change_history:view` | In scope | `backend/app/modules/accounts/routes/journal_entries.py:197` |
| Withdraw a pending approval of a journal | The submitter, an admin, or a holder of the tab's Cancel permission | n/a | `backend/app/modules/organization/services/approval_engine.py:1090` |

Approvers are the holders of `journal_vouchers` Approve by default stage. Being a portal admin does not allow approving: the engine states that being an admin is never enough and offers "Reassign approver" instead (`backend/app/modules/organization/services/approval_engine.py:978`, `backend/app/modules/organization/services/approval_engine.py:1004`). The feature action rules for roles that were never customised inherit from the tab action named in the feature table (`backend/app/core/features/accounts.py:7`).

## 10. Links to other modules

| Module | What | Source |
|---|---|---|
| Purchase invoices ([vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md)) | Post through the engine with posting type `invoice`, voucher type `purchase`, reference type `vendor_invoice` | `backend/app/modules/accounts/service.py:898` |
| Sales invoices ([customer-invoicing-and-billing.md](customer-invoicing-and-billing.md)) | Same, voucher type `sales`, SI number, reference type `ar_transaction` | `backend/app/modules/accounts/service.py:1102` |
| Notes | Posting type and voucher type are the note type; the note number is the voucher number | `backend/app/modules/accounts/services/notes.py:177` |
| Payments, receipts, contra ([payments-and-payment-runs.md](payments-and-payment-runs.md)) | Post with posting type `payment`, `receipt` or `contra`; number PV, RV or CV drawn at posting; cancellation reverses the journal through `reverse_journal_entry` | `backend/app/modules/accounts/services/vouchers.py:410`, `backend/app/modules/accounts/services/vouchers.py:820` |
| Fixed assets, FX, inventory, GST, controlling | Post through the engine with their own posting types (section 3.3) | `backend/app/modules/accounts/services/assets.py:127` |
| HR | Approved expense claims post as `adjustment` journals | `backend/app/modules/hr/services/expense_posting.py:76` |
| Outstanding and aging | A posted manual journal line that names a vendor or customer is a credit available for allocation against open bills (key-date logic in [period-close-and-fiscal.md](period-close-and-fiscal.md)) | `backend/app/modules/accounts/services/key_date.py:155` |

## 11. Rules and limits not covered above

- **Draft needs a financial year.** A draft cannot be saved for a date outside every defined financial year ("No financial year covers <date>. ..."), but a closed year, closed month or lock date is detected only when the draft posts (`backend/app/modules/accounts/service.py:273`, `backend/app/modules/accounts/service.py:171`).
- **A month cannot close with drafts in it.** A draft journal dated in the month blocks the period close: "Cannot close <period> — a draft journal dated <date> is waiting to be posted. Post or discard it first." (`backend/app/modules/accounts/service.py:1203`, `backend/app/modules/accounts/service.py:1207`).
- **Reversal date.** Not before the original posting date. There is no upper limit (`backend/app/modules/accounts/service.py:350`).
- **Reversal of an entry settled against bills.** Blocked while a payment allocation with source type `journal` points at one of its lines (`backend/app/modules/accounts/service.py:345`).
- **List cap.** The journal list returns at most 500 entries (`backend/app/modules/accounts/routes/journal_entries.py:145`).
- **Voucher page lookup** for an unknown id: "Journal entry #<id> doesn't exist — it may have been discarded. Refresh the Journal Vouchers list." (`backend/app/modules/accounts/routes/journal_entries.py:106`).

## 12. Code observations

1. **Draft number format.** The model comment says a draft carries the placeholder "DRAFT-<id>"; the code generates "DRAFT-" plus 12 random hexadecimal characters (`backend/app/modules/accounts/models/journal_entry.py:79`, `backend/app/modules/accounts/service.py:47`). The list shows "Draft" for any draft number (`frontend/src/app/dashboard/finance/ledger/page.tsx:295`).
2. **Auto-reversal timing.** The screen text and the model comment describe an accrual reversal posted "on the auto-reverse date"; the code posts the reversal immediately when the accrual posts, with a future posting date, and the original turns `reversed` at once (`frontend/src/app/dashboard/finance/ledger/page.tsx:600`, `backend/app/modules/accounts/models/journal_entry.py:106`, `backend/app/modules/accounts/service.py:194`). A statement run up to a date before the auto-reverse date still shows the original as live, because the Day Book and statements filter by posting date and both `posted` and `reversed` statuses count (`backend/app/modules/accounts/services/balances.py:91`).
3. **Manual journals with the approval switched off.** By reading the code path (not exercised): when the "Manual journal voucher" workflow is inactive, `engine.submit` approves at once with the requester as actor and calls `post_draft_journal` with the requester as poster. On the Submit route the requester is the clicking user, so a user who holds Submit and is not the drafter posts the journal directly on submit, with no approver; the drafter's own Submit is refused by `_ensure_not_maker`. The Post button is refused for everyone, because `approve_now` submits on the drafter's behalf and the drafter becomes the poster. The reversal route special-cases an inactive workflow for exactly this reason, but the create, submit and post routes have no equivalent (`backend/app/modules/organization/services/approval_engine.py:825`, `backend/app/modules/organization/services/approval_engine.py:885`, `backend/app/modules/organization/services/approval_engine.py:785`, `backend/app/modules/organization/services/approval_engine.py:856`, `backend/app/modules/accounts/access.py:248`, `backend/app/modules/accounts/access.py:266`, `backend/app/modules/accounts/access.py:268`, `backend/app/modules/accounts/routes/journal_entries.py:297`, `backend/app/modules/accounts/service.py:303`, `backend/app/modules/accounts/routes/journal_entries.py:359`). The code default for a new workflow row is inactive (`backend/app/modules/organization/services/approval_engine.py:52`). The live setting is an open question.
4. **Cost-object rules differ between the two reversal paths.** A direct reversal skips them ("undoing a posting is always allowed") while a reversal draft enforces them at creation and again at posting, so a reversal draft can be refused for a lapsed cost centre or a ledger that has since become cost-object-required (`backend/app/modules/accounts/service.py:229`, `backend/app/modules/accounts/service.py:272`, `backend/app/modules/accounts/service.py:308`).
5. **Reversal draft loses the reference.** The direct reversal copies the original's reference document type and id onto the reversal; the reversal draft does not (`backend/app/modules/accounts/service.py:362`, `backend/app/modules/accounts/service.py:406`). Drafts cannot hold a reference because `create_draft_journal` has no such parameter (`backend/app/modules/accounts/service.py:263`).
6. **Posting type labels missing on screens.** `asset_capitalisation`, `fx_difference`, `fx_revaluation`, `co_allocation`, `salary`, `transfer` and `production_settlement` have no entry in `POSTING_LABELS`, so lists show the raw code and the filter cannot select them. The source label map also lacks `payment_allocation`, `settlement_adjustment` and `inventory_valuation_cancel` that the backend knows, so the voucher page shows the type with underscores replaced (`frontend/src/components/finance/voucherLabels.ts:11`, `frontend/src/components/finance/voucherLabels.ts:19`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:109`).
7. **Unused posting types.** `salary`, `transfer` and `production_settlement` are allowed values with no posting code found (`backend/app/modules/accounts/models/journal_entry.py:16`). `JE_POSTING_TYPES` and `JE_STATUSES` are not used to validate anything; the engine does not check the posting type against the list (`backend/app/modules/accounts/service.py:199`).
8. **System flows posted as `adjustment`.** Write-offs, allocation journals, guarantee invocation and HR expense claims use the manual posting type `adjustment`, so they inherit the manual-journal rules: the control-ledger party rule and the cost-object requirement (`backend/app/modules/accounts/service.py:113`, `backend/app/modules/accounts/services/controlling.py:80`).
9. **Voucher type of reversals.** A reversal of a payment, receipt, invoice or note takes the `journal` voucher type and a JV number, not the type of the original (`backend/app/modules/accounts/service.py:361`).
10. **Dead status tolerance.** `change_journal_entry_details` accepts `reversed` entries but not `cancelled`; the voucher page offers Change only for `posted` and `reversed` (`backend/app/modules/accounts/routes/journal_entries.py:222`, `frontend/src/app/dashboard/finance/ledger/voucher/page.tsx:108`).
11. **Day Book shows reversed originals.** The Day Book lists both the original (pill "Reversed") and its reversal; the screen states the Day Book lists "every posted voucher" (`frontend/src/app/dashboard/finance/ledger/page.tsx:741`, `frontend/src/app/dashboard/finance/ledger/page.tsx:782`).
12. **Month and year gates at draft time.** Because a draft is checked only against "a year covers the date", a drafter can save a journal into a closed month; only the approver's post fails (section 11).

## 13. Not built or switched off

- No scheduled job posts an auto-reversal; the posting itself posts it (section 7.5).
- No bulk import of journals exists. The Journal Vouchers tab has no export or print route; the actions `export` and `print` exist in the matrix (`backend/app/core/permission_registry.py:261`, `backend/app/core/permission_registry.py:37`).
- A posted journal's amounts, ledgers, parties, cost objects and dates cannot be edited; only narration and line remarks (section 7.7).
- A manual journal cannot be created with a system posting type; the backend rejects it (`backend/app/modules/accounts/service.py:268`).
- Journal approval has one default stage; any extra stage and the on or off state is an admin setting in Organization > Approval workflows, outside the code defaults documented here.

## Open questions

1. **Is the "Manual journal voucher" approval switched on in production?** The code default for a workflow row is off, and observation 3 describes what happens to manual journals when it is off. The state is set in Organization > Approval workflows and is not visible from the code. Checked: `backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/accounts/access.py:496`.
2. **Is proof compulsory on journals in production?** `proof_required_journal` defaults to on in code (`backend/app/modules/accounts/settings.py:48`); the live value is a Finance setting.
3. **Intended timing of accrual reversal.** The code posts the reversal immediately with a future date. The owner should confirm that this is intended, given the wording on the screen. Checked: `backend/app/modules/accounts/service.py:194`.
4. **Missing posting type labels.** Whether the unlabelled posting types (observation 6) should be added to the screen filters is a product decision. Checked: `frontend/src/components/finance/voucherLabels.ts:11`.
5. **Unused posting types.** Whether `salary`, `transfer` and `production_settlement` are reserved for planned modules cannot be derived from the code. Checked: grep for `posting_type=` under `backend/app/modules`.
