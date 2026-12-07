---
doc_id: ERP-MOD-FIN-009
title: Finance - Receivables, collections, credit and disputes
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance users, collectors, approvers, store dispatch users, administrators, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/receivables.py, backend/app/modules/accounts/routes/outstanding.py, backend/app/modules/accounts/routes/party_notes.py, backend/app/modules/accounts/receivables_access.py, backend/app/modules/accounts/services/collections.py, backend/app/modules/accounts/services/credit.py, backend/app/modules/accounts/services/disputes.py, backend/app/modules/accounts/services/outstanding.py, backend/app/modules/accounts/services/notes.py, backend/app/modules/accounts/models/collections.py, backend/app/modules/accounts/models/party_note.py, backend/app/modules/accounts/schemas/receivables.py, backend/app/modules/accounts/settings.py, backend/app/core/events/accounts_b.py, backend/app/core/events/direct_supply_finance.py, backend/app/main.py, backend/app/modules/store/routes/material_issues.py, frontend/src/app/dashboard/finance/outstanding/, frontend/src/app/dashboard/finance/sales/page.tsx, frontend/src/components/finance/OutstandingSubNav.tsx, frontend/src/components/finance/CreditReleaseDialog.tsx, frontend/src/components/finance/DunningLetterDoc.tsx
---

# Finance - Receivables, collections, credit and disputes

This document covers what happens to a customer invoice after it is issued: the party-wise outstanding and aging, the collections worklist with the contact log, promises to pay and reminder (dunning) letters, the customer credit limit and credit hold, credit releases, customer disputes, and credit notes (the only correction of a posted sales invoice). Raising the invoice is in [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md). Receipts, allocations and write-off vouchers are in [payments-and-payment-runs.md](payments-and-payment-runs.md). GST treatment of credit notes in the returns is in [gst-and-tax.md](gst-and-tax.md). Permissions, approvals, notifications, jobs and Finance Settings are collected in [finance-settings-and-access.md](finance-settings-and-access.md). The MSME dues page is in [vendors-and-vendor-documents.md](vendors-and-vendor-documents.md). Debit notes are the vendor-side twin of credit notes and share the routes described in section 9; their business rules are in [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

This is the collection side of the last step of the core flow, Finance. It reads the receivable created when a sales invoice is posted and acts on it: it ages it, chases it, holds further dispatch when the customer is over the limit or overdue, and settles disputes. Store dispatch calls the credit check before material leaves for a customer (`backend/app/modules/store/routes/material_issues.py:486`, `backend/app/modules/store/routes/material_issues.py:488`).

## 2. Screens and tabs

The Outstanding tab of the Finance navigation (`/dashboard/finance/outstanding`) shows when the user may view Receivables & Payables, Collections & Dunning, Disputes or Credit Management (`frontend/src/components/finance/FinanceNav.tsx:24`). Inside it a second row of pills shows only the pages the user may view, and does not show at all when fewer than two pills are available (`frontend/src/components/finance/OutstandingSubNav.tsx:19`, `frontend/src/components/finance/OutstandingSubNav.tsx:22`, `frontend/src/components/finance/OutstandingSubNav.tsx:23`).

| Screen | Route | Pill label | Gate | Source |
|---|---|---|---|---|
| Receivables & Payables | `/dashboard/finance/outstanding` | "Receivables & Payables" | Tab view | `frontend/src/components/finance/OutstandingSubNav.tsx:12` |
| Collections & Dunning | `/dashboard/finance/outstanding/collections` | "Collections & Dunning" | Tab view | `frontend/src/components/finance/OutstandingSubNav.tsx:13` |
| Disputes | `/dashboard/finance/outstanding/disputes` | "Disputes" | Tab view | `frontend/src/components/finance/OutstandingSubNav.tsx:14` |
| Credit Management | `/dashboard/finance/outstanding/credit` | "Credit Management" | Tab view | `frontend/src/components/finance/OutstandingSubNav.tsx:15` |
| MSME Dues | `/dashboard/finance/outstanding/msme` | "MSME Dues" | Receivables & Payables tab, MSME dues feature | `frontend/src/components/finance/OutstandingSubNav.tsx:16` (page in the vendors document) |

### 2.1 Receivables & Payables

Title "Outstanding" with the subtitle "Party-wise receivables and payables, aged by due date, with open bills, advances and the party ledger statement." (`frontend/src/app/dashboard/finance/outstanding/page.tsx:83`). Two sub-tabs, "Receivables (customers)" and "Payables (vendors)", each shown only to a user with the matching feature (Receivables or Payables, view). A user with neither sees the warning "Your role can open Receivables & Payables but neither the customer nor the vendor view (Finance & Accounting › Receivables & Payables › Receivables / Payables). Ask an admin to grant one in Organization › Role & Permissions." (`frontend/src/app/dashboard/finance/outstanding/page.tsx:25`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:42`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:43`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:89`). This document describes the customer side; the vendor side of the same page and routes is described in [payments-and-payment-runs.md](payments-and-payment-runs.md).

- A "Key date (as of)" field. Empty means today. A past date shows only bills open on that date at the amount due then, aged against that date; the warning says so (`frontend/src/app/dashboard/finance/outstanding/page.tsx:96`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:100`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:102`).
- Cards: Total outstanding, Overdue (click to filter parties with overdue), Advances received, Net (`frontend/src/app/dashboard/finance/outstanding/page.tsx:114`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:115`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:116`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:117`).
- Table: Customer, Open bills, Outstanding (₹), the five buckets (Not due, 1–30, 31–60, 61–90, >90), Disputed (₹) (customers only), Overdue (₹), Advances (₹), Net (₹) (`frontend/src/app/dashboard/finance/outstanding/page.tsx:29`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:30`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:123`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:127`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:131`).
- A banner states: aging is by due date (invoice date plus credit days), and Net equals outstanding bills minus advances and unadjusted credit notes, which equals the party's balance in the Sundry Debtors control account (`frontend/src/app/dashboard/finance/outstanding/page.tsx:106`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:107`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:108`).
- Clicking a party opens the party panel: "Open bills" (Bill no., Date, Due date, Days overdue, Bucket, Bill total, Settled, Due, with "disputed <amount>" under Due), "Open credits (advances / unadjusted notes)" with a "Set off" button (not for a key date in the past, and only for a user with Allocate payments to bills (edit)), and a "Statement" with an Opening and Closing balance for a From and To date; the default From is the financial year start (`frontend/src/app/dashboard/finance/outstanding/page.tsx:176`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:237`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:256`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:263`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:282`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:181`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:313`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:324`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:341`).
- The panel button reads "Record receipt" for customers and links to the Payments screen for that customer (`frontend/src/app/dashboard/finance/outstanding/page.tsx:208`, `frontend/src/app/dashboard/finance/outstanding/page.tsx:225`).
- The kind of an open credit is shown as "On-account voucher", "Advance (down payment)", "Journal (JV) credit" or "Credit note" (`frontend/src/app/dashboard/finance/outstanding/page.tsx:277`).

### 2.2 Collections & Dunning

Title "Collections & Dunning", subtitle "Overdue customers ranked by priority (amount × age, broken promises), the contact log with promises to pay, and reminder letters." The "Dunning run" button shows to a user with the Dunning feature (create) (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:73`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:75`). A banner says only the undisputed overdue amount is chased and that reminder levels and the minimum amount are set in Finance › Settings › Collections & dunning (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:78`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:79`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:80`).

- Cards: Overdue (undisputed), Customers to chase, High priority (toggles a filter), Disputed (not chased) (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:85`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:86`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:87`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:89`).
- Worklist columns: Priority, Customer, Overdue (₹), Invoices, Oldest (days), Level, Last contact, Promise to pay, Next follow-up, Broken promises. Empty text: "No customer has an undisputed overdue invoice." (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:95`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:97`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:102`).
- A customer row opens the customer panel with "Overdue invoices", "Contact log", "Reminder letters to this customer", the button "Log contact / promise" (needs Create on Collections & Dunning) and per-promise "Cancel promise" (needs Edit) (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:202`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:222`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:230`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:290`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:302`).
- "Reminder letters" section (Dunning feature, view): Letter, Customer, Date, Level, Overdue, Invoices, Status; "Letter" opens the Word document panel; "Cancel" for a user with Dunning (cancel) and an issued letter (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:128`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:154`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:171`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:172`).
- "Log contact" sheet: Type, Date, Spoke to, Invoice ("Whole account" by default), "What was said", and for a promise "Promised date", "Promised amount (₹)" with the note "Checked against receipts after its date: kept if the amount came in, otherwise broken (you are reminded).", plus "Follow-up date" (hint "Blank = the promised date." for a promise) (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:313`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:356`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:369`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:374`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:383`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:388`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:392`). The type list omits "Reminder letter sent" because only the dunning run logs it (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:358`).
- "Dunning run — today" sheet: lists customers whose reminder level goes up today with level thresholds ("level 1 after N days overdue, level 2 after N, final notice after N"), all ticked by default, and a button "Issue N letter(s)". It sends the picked customer ids and no date (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:402`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:414`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:437`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:444`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:440`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:425`). Empty text: "No reminder is due today." (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:454`).
- The letter panel is a managed Word document with "Download PDF" as an extra item; editing the Word document needs the Dunning feature (edit) and an issued letter. The cancel sheet reads "Only cancel a letter that was not sent. Each invoice goes back to the reminder level it had before." (`frontend/src/components/finance/DunningLetterDoc.tsx:14`, `frontend/src/components/finance/DunningLetterDoc.tsx:43`, `frontend/src/components/finance/DunningLetterDoc.tsx:44`, `frontend/src/components/finance/DunningLetterDoc.tsx:45`, `frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:188`).

### 2.3 Credit Management

Title "Credit Management" with the subtitle "Credit exposure = open invoices + delivered-not-billed + open order value − unapplied receipts, against the CRM credit limit. Over the limit, or an invoice overdue beyond its credit days, puts SO confirmation and dispatch on hold." A banner says a hold is lifted only by a credit release approved by a Finance approver ("Approvals inbox; a Director too for a large excess"), that disputed amounts never count as overdue, and that dispatch follows Finance › Settings › Credit check at dispatch (`frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:57`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:58`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:60`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:61`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:62`).

- Cards: Customers on hold (toggle), Releases waiting (toggle), Total exposure (`frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:67`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:68`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:69`).
- Table: Customer, Limit (₹), Open invoices (₹), Delivered, not billed (₹), Open orders (₹), Unapplied (₹), Exposure (₹), Available (₹), Overdue (₹), Status ("On hold" or "Within credit"), with "Request release" on a held customer (`frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:75`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:77`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:97`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:100`). Empty text: "No customer has a credit limit, open invoices or open orders." (`frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:82`).
- "Credit releases" table: Release, Customer, For, Order, Why blocked, Reason given, Status, Valid until, with "Withdraw" for the requester of a pending release. The note "Approve or reject pending releases from your Approvals inbox (Organization › Approvals)." shows for a holder of Credit Management > Approve (`frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:112`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:113`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:132`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:141`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:142`).
- "Request credit release" sheet: why it is blocked, checkpoint ("Sales order confirmation" or "Dispatch"), the order, and "Why should it go ahead?" (required: "Say why the order / dispatch should go ahead despite the credit block."). The button reads "Send for approval" (`frontend/src/components/finance/CreditReleaseDialog.tsx:42`, `frontend/src/components/finance/CreditReleaseDialog.tsx:29`, `frontend/src/components/finance/CreditReleaseDialog.tsx:46`, `frontend/src/components/finance/CreditReleaseDialog.tsx:63`, `frontend/src/components/finance/CreditReleaseDialog.tsx:73`).

### 2.4 Disputes

Title "Disputes", subtitle "Customer claims against a sales invoice — quality, quantity, price, LD or documentation — tracked to resolution." The button "Raise dispute" shows for a user with Create on Disputes. Filters "Open" (default), "Resolved", "All". Columns: Dispute, Customer, Invoice, Disputed (₹), Invoice due (₹), Reason, Description, Owner, Status. Row buttons "Under review" (Edit, only for an `open` dispute) and "Resolve" (Resolve disputes feature, approve) (`frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:74`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:75`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:39`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:91`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:114`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:115`). The banner explains that an open dispute shows in the Disputed column, is not chased and does not put the customer on credit hold (`frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:77`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:78`).

The "Raise dispute" sheet picks an open sales invoice (the amount fills with due minus already disputed), the disputed amount, the reason and "What does the customer dispute?"; typed data survives a refresh (`frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:127`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:169`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:136`). The "Resolve" sheet offers "Credit note given (GST reversed by the note)", "Write off the disputed amount (no GST change)" and "Claim withdrawn — customer pays in full"; for a credit note it lists the credit notes against the same invoice that are `pending` or `posted` ("None yet — raise it in Finance › Sales › Credit Notes first") (`frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:194`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:230`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:231`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:232`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:203`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:238`).

### 2.5 Credit Notes

Credit Notes is a sub-tab of Finance › Sales (`frontend/src/app/dashboard/finance/sales/page.tsx:55`). Columns: Note no., Date, Customer, Against invoice, Reason, Taxable (₹), GST (₹), Total (₹), Unadjusted (₹), Status. The list button is "+ Issue credit note"; row actions are "Submit for approval", "Post" (not for the person who raised it, who sees "Posted by another finance user (maker-checker)") and "Cancel" (`frontend/src/app/dashboard/finance/sales/page.tsx:727`, `frontend/src/app/dashboard/finance/sales/page.tsx:729`, `frontend/src/app/dashboard/finance/sales/page.tsx:719`, `frontend/src/app/dashboard/finance/sales/page.tsx:761`, `frontend/src/app/dashboard/finance/sales/page.tsx:764`, `frontend/src/app/dashboard/finance/sales/page.tsx:765`, `frontend/src/app/dashboard/finance/sales/page.tsx:767`). Reasons are labelled "Goods returned", "Rate difference", "Discount", "Deficiency / shortage", "Other"; status labels are "Draft", "Posted", "Cancelled" (`frontend/src/app/dashboard/finance/sales/page.tsx:53`, `frontend/src/app/dashboard/finance/sales/page.tsx:50`). Empty text: "No credit notes yet — use + Issue credit note for a return, rate difference or discount." (`frontend/src/app/dashboard/finance/sales/page.tsx:733`).

The form "Issue credit note" (subtitle "A sales return or a reduction of an issued tax invoice — it reduces the output GST on it.") asks for the invoice (issued invoices only), the note date, the reason, narration, supporting documents, round-off and lines; "Copy lines from invoice <number>" copies the invoice lines (`frontend/src/app/dashboard/finance/sales/page.tsx:858`, `frontend/src/app/dashboard/finance/sales/page.tsx:824`, `frontend/src/app/dashboard/finance/sales/page.tsx:878`, `frontend/src/app/dashboard/finance/sales/page.tsx:882`). The banner reads "A credit note must name the original invoice. GST can be reduced only if the note is issued by 30 November after the end of the invoice's financial year (CGST Act s.34) — after that, issue it at 0% GST." A warning appears when the note date is after the deadline (`frontend/src/app/dashboard/finance/sales/page.tsx:866`, `frontend/src/app/dashboard/finance/sales/page.tsx:867`, `frontend/src/app/dashboard/finance/sales/page.tsx:868`, `frontend/src/app/dashboard/finance/sales/page.tsx:870`). The cancel sheet is titled "Cancel this credit note?" (`frontend/src/app/dashboard/finance/sales/page.tsx:709`).

## 3. Workflow and statuses

### 3.1 Credit release

Statuses: `pending_approval`, `released`, `rejected`, `withdrawn` (`backend/app/modules/accounts/models/collections.py:38`). Screen labels: "Waiting approval", "Released", "Rejected", "Withdrawn" (`frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:23`).

| From | To | Who / what triggers it | Source |
|---|---|---|---|
| (new) | `pending_approval` | A user requests a release; a request is created and sent to the approval engine | `backend/app/modules/accounts/services/credit.py:302`, `backend/app/modules/accounts/routes/receivables.py:191`, `backend/app/modules/accounts/routes/receivables.py:194` |
| `pending_approval` | `released` | The last approval stage approves; `valid_until` is set to today plus the validity days | `backend/app/modules/accounts/services/credit.py:324`, `backend/app/modules/accounts/services/credit.py:325`, `backend/app/modules/accounts/services/credit.py:326` |
| `pending_approval` | `rejected` | An approver rejects or returns it | `backend/app/modules/accounts/services/credit.py:327`, `backend/app/modules/accounts/services/credit.py:328` |
| `pending_approval` | `withdrawn` | The requester or an admin withdraws it | `backend/app/modules/accounts/routes/receivables.py:214`, `backend/app/modules/accounts/services/credit.py:329`, `backend/app/modules/accounts/services/credit.py:330` |

A decision on a release that is no longer `pending_approval` does nothing (`backend/app/modules/accounts/services/credit.py:319`, `backend/app/modules/accounts/services/credit.py:320`, `backend/app/modules/accounts/receivables_access.py:42`).

### 3.2 Promise to pay

Statuses: `open`, `kept`, `broken`, `cancelled` (`backend/app/modules/accounts/models/collections.py:73`). A promise is `open` until it is settled lazily on every read and by the daily job (section 5.3). Labels: "Open", "Kept", "Broken", "Cancelled" (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:31`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `open` | A "Promise to pay" note is saved | `backend/app/modules/accounts/services/collections.py:149`, `backend/app/modules/accounts/services/collections.py:154` |
| `open` | `kept` | Receipts reach the promised amount (checked up to the earlier of the promised date and today) | `backend/app/modules/accounts/services/collections.py:115`, `backend/app/modules/accounts/services/collections.py:117`, `backend/app/modules/accounts/services/collections.py:118` |
| `open` | `broken` | The promised date has passed and the amount is not reached | `backend/app/modules/accounts/services/collections.py:119`, `backend/app/modules/accounts/services/collections.py:120` |
| `open` | `cancelled` | "Cancel promise" (Edit on Collections & Dunning) | `backend/app/modules/accounts/services/collections.py:170`, `backend/app/modules/accounts/services/collections.py:173` |

### 3.3 Reminder letter

Statuses: `issued`, `cancelled` (`backend/app/modules/accounts/models/collections.py:98`). A letter is `issued` at creation and `cancelled` by "Cancel" with a reason (`backend/app/modules/accounts/services/collections.py:285`, `backend/app/modules/accounts/services/collections.py:312`). Labels "Issued" and "Cancelled" (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:33`).

### 3.4 Dispute

Statuses and their labels (`backend/app/modules/accounts/models/collections.py:124`):

| Value | Label | Meaning |
|---|---|---|
| `open` | Open | Raised, not yet looked at |
| `under_review` | Under review | Set with "Under review" |
| `resolved_credit_note` | Resolved — credit note | Settled by a credit note |
| `resolved_paid` | Resolved — customer paid | The claim was withdrawn; the customer pays in full |
| `written_off` | Resolved — written off | The disputed amount was written off |

`open` and `under_review` are the open statuses (`backend/app/modules/accounts/models/collections.py:128`).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `open` | A dispute is raised | `backend/app/modules/accounts/services/disputes.py:100` |
| `open` | `under_review` | `PATCH` with status `under_review` | `backend/app/modules/accounts/services/disputes.py:136`, `backend/app/modules/accounts/services/disputes.py:139` |
| `under_review` | `open` | `PATCH` with status `open` (the API allows it; the screen offers only "Under review") | `backend/app/modules/accounts/services/disputes.py:137`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:114` |
| `open` or `under_review` | `resolved_credit_note`, `written_off`, `resolved_paid` | Resolve | `backend/app/modules/accounts/services/disputes.py:32`, `backend/app/modules/accounts/services/disputes.py:181` |

A resolved dispute cannot be changed or resolved again: "Dispute <number> is already <status label lower-case> — it can't <be changed | be resolved> any more." (`backend/app/modules/accounts/services/disputes.py:115`, `backend/app/modules/accounts/services/disputes.py:117`).

### 3.5 Credit note

Statuses: `pending`, `posted`, `cancelled` (`backend/app/modules/accounts/models/party_note.py:18`). The posted note is numbered and set off against its invoice (section 8).

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `pending` | Draft created, number `DRAFT-<id>` | `backend/app/modules/accounts/services/notes.py:108`, `backend/app/modules/accounts/services/notes.py:120` |
| `pending` | `posted` | The last approval stage approves | `backend/app/modules/accounts/access.py:428`, `backend/app/modules/accounts/access.py:429`, `backend/app/modules/accounts/services/notes.py:183` |
| `pending` | `cancelled` | "Cancel" with a reason, or rejection in approval | `backend/app/modules/accounts/services/notes.py:208`, `backend/app/modules/accounts/access.py:432`, `backend/app/modules/accounts/access.py:435` |

### 3.6 Aging buckets

An open invoice is aged by days past its due date: `not_due` (zero or fewer), `1_30`, `31_60`, `61_90`, `over_90` (`backend/app/modules/accounts/services/outstanding.py:18`, `backend/app/modules/accounts/services/outstanding.py:21`, `backend/app/modules/accounts/services/outstanding.py:30`).

## 4. Outstanding: the open-item picture

### 4.1 Open documents

`open_documents` lists posted sales invoices with an amount due above 0.005, each with document number, dates, total, settled amount, amount due, days overdue (never below zero), bucket and the disputed part (limited to the amount due) (`backend/app/modules/accounts/services/outstanding.py:42`, `backend/app/modules/accounts/services/outstanding.py:58`, `backend/app/modules/accounts/services/outstanding.py:63`, `backend/app/modules/accounts/services/outstanding.py:70`, `backend/app/modules/accounts/services/outstanding.py:73`). Sorted by due date, then document number (`backend/app/modules/accounts/services/outstanding.py:74`). For a key date in the past the rows come from the key-date service instead, which rebuilds the position of that day (the service is `backend/app/modules/accounts/services/key_date.py`; its internals are not described in this document) (`backend/app/modules/accounts/services/outstanding.py:47`, `backend/app/modules/accounts/services/outstanding.py:48`).

### 4.2 Open credits

`open_credits` lists what the customer has paid or is credited and not yet set off: posted customer vouchers with an unallocated amount (kind `advance` when marked as an advance, else `payment`), posted credit notes with an unadjusted amount, and manual journal lines tagged to the customer that credit the customer and are not allocated (`backend/app/modules/accounts/services/outstanding.py:78`, `backend/app/modules/accounts/services/outstanding.py:85`, `backend/app/modules/accounts/services/outstanding.py:89`, `backend/app/modules/accounts/services/outstanding.py:94`, `backend/app/modules/accounts/services/outstanding.py:101`, `backend/app/modules/accounts/services/outstanding.py:106`). A journal line counts only when its journal is live, posted, not a reversal and not posted by a document (`backend/app/modules/accounts/services/outstanding.py:115`, `backend/app/modules/accounts/services/outstanding.py:116`).

### 4.3 Party summary

`party_outstanding` adds, per customer: open bills, outstanding, the five buckets, disputed, overdue, advances and net. Buckets and overdue age only the undisputed part, so buckets plus disputed equal outstanding; Net is outstanding minus advances (`backend/app/modules/accounts/services/outstanding.py:173`, `backend/app/modules/accounts/services/outstanding.py:179`, `backend/app/modules/accounts/services/outstanding.py:184`, `backend/app/modules/accounts/services/outstanding.py:188`, `backend/app/modules/accounts/services/outstanding.py:189`, `backend/app/modules/accounts/services/outstanding.py:200`). Rows sort by outstanding, largest first, and the totals row sums every row (`backend/app/modules/accounts/services/outstanding.py:202`, `backend/app/modules/accounts/services/outstanding.py:203`).

### 4.4 Party statement

`party_statement` builds the ledger of one party from journal lines tagged with it, with an opening balance as of the day before From, a running balance and a closing balance. The sign is natural: what a customer owes us is positive. Journal statuses included are those that count in the ledger (`backend/app/modules/accounts/services/outstanding.py:207`, `backend/app/modules/accounts/services/outstanding.py:215`, `backend/app/modules/accounts/services/outstanding.py:217`, `backend/app/modules/accounts/services/outstanding.py:220`, `backend/app/modules/accounts/services/outstanding.py:226`). An unknown party gives 400 "<Customer|Vendor> not found." (`backend/app/modules/accounts/services/outstanding.py:214`). `balance_meaning` is "amount the customer owes us" for customers (`backend/app/modules/accounts/services/outstanding.py:232`). The default From is the start of the financial year of the To date, and To defaults to today (`backend/app/modules/accounts/routes/outstanding.py:49`, `backend/app/modules/accounts/routes/outstanding.py:51`).

### 4.5 Settlement history

`allocation_history` returns every allocation against one invoice with the source number: a payment or advance voucher, a settlement adjustment (write-off or deduction, labelled by its reason), a journal entry, or a note (`backend/app/modules/accounts/services/outstanding.py:235`, `backend/app/modules/accounts/services/outstanding.py:239`, `backend/app/modules/accounts/services/outstanding.py:242`, `backend/app/modules/accounts/services/outstanding.py:247`, `backend/app/modules/accounts/services/outstanding.py:251`). The Sales page shows it as "Receipt history" (`frontend/src/app/dashboard/finance/sales/page.tsx:378`).

## 5. Collections and dunning

### 5.1 Overdue items

`overdue_items` selects posted invoices with an amount due above 0.005 and a due date before the as-of date. The disputed part of each invoice (limited to its amount due) is taken out; an invoice with no undisputed amount above 0.005 is skipped (`backend/app/modules/accounts/services/collections.py:65`, `backend/app/modules/accounts/services/collections.py:69`, `backend/app/modules/accounts/services/collections.py:77`, `backend/app/modules/accounts/services/collections.py:79`). Rows are sorted by due date, then invoice number, and carry days overdue, total, amount due, disputed, undisputed due and the invoice's `dunning_level` (`backend/app/modules/accounts/services/collections.py:81`, `backend/app/modules/accounts/services/collections.py:85`).

### 5.2 Worklist and priority

`worklist` returns one row per customer with undisputed overdue invoices (`backend/app/modules/accounts/services/collections.py:180`). Per customer:

| Field | Rule | Source |
|---|---|---|
| `overdue_amount` | Sum of the undisputed due | `backend/app/modules/accounts/services/collections.py:190` |
| `invoices`, `max_days_overdue`, `max_dunning_level` | Count, maximum days, maximum level | `backend/app/modules/accounts/services/collections.py:191`, `backend/app/modules/accounts/services/collections.py:192`, `backend/app/modules/accounts/services/collections.py:193` |
| `score` | Sum of undisputed due times an age weight, multiplied by (1 + 0.5 per broken promise). The weights are 1 up to 30 days, 2 up to 60, 3 up to 90, 4 beyond | `backend/app/modules/accounts/services/collections.py:38`, `backend/app/modules/accounts/services/collections.py:41`, `backend/app/modules/accounts/services/collections.py:194`, `backend/app/modules/accounts/services/collections.py:216` |
| `priority` | `high` when the oldest invoice is over 90 days overdue, or there is a broken promise, or the overdue amount is 1,000,000 or more; else `medium` when the oldest is over 30 days; else `low` | `backend/app/modules/accounts/services/collections.py:217`, `backend/app/modules/accounts/services/collections.py:218`, `backend/app/modules/accounts/services/collections.py:219` |
| `disputed` | Open disputed amount over all the customer's open invoices (not only overdue ones) | `backend/app/modules/accounts/services/collections.py:200`, `backend/app/modules/accounts/services/collections.py:204`, `backend/app/modules/accounts/services/collections.py:205` |
| Last contact | Newest note by date then id: date, type, remarks | `backend/app/modules/accounts/services/collections.py:206`, `backend/app/modules/accounts/services/collections.py:212`, `backend/app/modules/accounts/services/collections.py:222` |
| Open promise | The newest `open` promise: date and amount | `backend/app/modules/accounts/services/collections.py:213`, `backend/app/modules/accounts/services/collections.py:225` |
| Broken promises | Number of notes with promise status `broken` | `backend/app/modules/accounts/services/collections.py:214` |
| Next follow-up | The earliest follow-up date that is today or later | `backend/app/modules/accounts/services/collections.py:215`, `backend/app/modules/accounts/services/collections.py:227` |

Rows sort by score, highest first (`backend/app/modules/accounts/services/collections.py:228`). The route returns `as_of`, the rows and totals (`overdue_amount`, `disputed`, `customers`, `high`) (`backend/app/modules/accounts/routes/receivables.py:250`, `backend/app/modules/accounts/routes/receivables.py:255`, `backend/app/modules/accounts/routes/receivables.py:256`, `backend/app/modules/accounts/routes/receivables.py:257`, `backend/app/modules/accounts/routes/receivables.py:258`). The worklist call settles promises and commits the result (`backend/app/modules/accounts/routes/receivables.py:254`, `backend/app/modules/accounts/services/collections.py:184`).

### 5.3 Contact log and promises

`POST /accounts/collections/notes` (Create on Collections & Dunning) saves a collection note. Types: `call` "Phone call", `email` "E-mail", `visit` "Visit / meeting", `promise_to_pay` "Promise to pay", `reminder_sent` "Reminder letter sent", `note` "Note" (`backend/app/modules/accounts/models/collections.py:68`, `backend/app/modules/accounts/models/collections.py:69`, `backend/app/modules/accounts/models/collections.py:70`). `add_note` checks, in order:

| Check | Message (400) | Source |
|---|---|---|
| Note type allowed (not `reminder_sent`) | "Note type must be one of: call, email, visit, promise_to_pay, note (reminder letters are logged by the dunning run)." | `backend/app/modules/accounts/services/collections.py:134`, `backend/app/modules/accounts/services/collections.py:135`, `backend/app/modules/accounts/services/collections.py:136` |
| Customer exists | "Customer #<id> not found — pick the customer again." | `backend/app/modules/accounts/services/collections.py:137`, `backend/app/modules/accounts/services/collections.py:138` |
| Remarks not empty | "Write what was discussed (who you spoke to and what they said)." | `backend/app/modules/accounts/services/collections.py:139`, `backend/app/modules/accounts/services/collections.py:140` |
| Date not in the future | "The contact date can't be in the future." | `backend/app/modules/accounts/services/collections.py:142`, `backend/app/modules/accounts/services/collections.py:143` |
| Invoice is the customer's | "That invoice isn't this customer's — pick one of the customer's open invoices." | `backend/app/modules/accounts/services/collections.py:144`, `backend/app/modules/accounts/services/collections.py:147` |
| Promise has date and amount above zero | "A promise to pay needs the promised date and the amount promised." | `backend/app/modules/accounts/services/collections.py:150`, `backend/app/modules/accounts/services/collections.py:151` |
| Promised date not before the note date | "The promised date can't be before the date of the promise." | `backend/app/modules/accounts/services/collections.py:152`, `backend/app/modules/accounts/services/collections.py:153` |
| Promise fields only on a promise | "A promised date / amount belongs on a 'Promise to pay' note — change the note type." | `backend/app/modules/accounts/services/collections.py:156`, `backend/app/modules/accounts/services/collections.py:157` |
| Follow-up not before the note date | "The follow-up date can't be before the contact date." | `backend/app/modules/accounts/services/collections.py:158`, `backend/app/modules/accounts/services/collections.py:159` |

A promise gets status `open` and, when no follow-up date is given, the promised date as its follow-up date (`backend/app/modules/accounts/services/collections.py:154`, `backend/app/modules/accounts/services/collections.py:155`). The contact person is trimmed; remarks are trimmed; the amount is rounded to two places (`backend/app/modules/accounts/services/collections.py:160`, `backend/app/modules/accounts/services/collections.py:163`).

Settling a promise (`refresh_promises`): for each `open` promise the amount received is added up and stored in `promise_received`. With an invoice named, it is the allocations to that invoice dated from the note date to the earlier of the promised date and today; without an invoice, it is posted customer vouchers of that customer dated in the same window. If received plus half a paisa reaches the promised amount the promise is `kept`; else if the promised date is before today it is `broken` (`backend/app/modules/accounts/services/collections.py:91`, `backend/app/modules/accounts/services/collections.py:93`, `backend/app/modules/accounts/services/collections.py:98`, `backend/app/modules/accounts/services/collections.py:106`, `backend/app/modules/accounts/services/collections.py:115`, `backend/app/modules/accounts/services/collections.py:116`, `backend/app/modules/accounts/services/collections.py:117`, `backend/app/modules/accounts/services/collections.py:119`).

`POST /accounts/collections/notes/{id}/cancel-promise` (Edit on Collections & Dunning) cancels an open promise: 404 "Collection note #<id> not found — refresh the page."; 400 "Only an open promise to pay can be cancelled."; audit "<user> cancelled a promise to pay." (`backend/app/modules/accounts/routes/receivables.py:287`, `backend/app/modules/accounts/routes/receivables.py:292`, `backend/app/modules/accounts/services/collections.py:171`, `backend/app/modules/accounts/services/collections.py:172`, `backend/app/modules/accounts/routes/receivables.py:295`).

### 5.4 Dunning

Reminder levels come from three settings, default 7, 30 and 60 days overdue (`dunning_level1_days`, `dunning_level2_days`, `dunning_level3_days`); each must be above the previous one, and the code raises a value that is not (`backend/app/modules/accounts/settings.py:38`, `backend/app/modules/accounts/settings.py:39`, `backend/app/modules/accounts/settings.py:40`, `backend/app/modules/accounts/services/collections.py:48`, `backend/app/modules/accounts/services/collections.py:50`, `backend/app/modules/accounts/services/collections.py:53`). An invoice's level is the highest threshold it has reached, 0 when none; it is never lowered by the run (`backend/app/modules/accounts/services/collections.py:57`, `backend/app/modules/accounts/services/collections.py:247`).

`dunning_proposal` (for the date; default today) lists, per customer, the overdue items with the level each should be at and whether it would rise (`raise` is true when the new level is above the invoice's current level). A customer is proposed only when at least one invoice would rise and the customer's total undisputed overdue (all its items) is at least the minimum amount (`dunning_min_amount`, default 1,000; the comparison allows half a paisa). Customers are ordered by letter level, then total overdue, both highest first (`backend/app/modules/accounts/services/collections.py:234`, `backend/app/modules/accounts/services/collections.py:243`, `backend/app/modules/accounts/services/collections.py:247`, `backend/app/modules/accounts/services/collections.py:252`, `backend/app/modules/accounts/services/collections.py:254`, `backend/app/modules/accounts/services/collections.py:255`, `backend/app/modules/accounts/services/collections.py:260`, `backend/app/modules/accounts/settings.py:43`).

`run_dunning` issues one letter per proposed customer (optionally only for the listed customers). The letter takes the highest level of its invoices, the total overdue and a copy of the items; each invoice that would rise gets its `dunning_level` raised; and a collection note of type `reminder_sent` is logged for the customer with the text "Reminder letter <number> (level <n>) for ₹<total> overdue on <n> invoice(s)." (`backend/app/modules/accounts/services/collections.py:272`, `backend/app/modules/accounts/services/collections.py:276`, `backend/app/modules/accounts/services/collections.py:282`, `backend/app/modules/accounts/services/collections.py:288`, `backend/app/modules/accounts/services/collections.py:292`). The letter date is today; `as_of` is the run date (`backend/app/modules/accounts/services/collections.py:283`).

`POST /accounts/collections/dunning-run` (Dunning feature, create) refuses a date in the future with 400 "A dunning run can't be dated in the future — leave the date empty for today." and, when nothing is due, 409 "Nothing to remind: no customer has an invoice whose reminder level goes up today (check the day counts and the minimum amount in Finance › Settings › Collections & dunning)." Each letter writes the audit "<user> issued reminder <number> (level <n>)." (`backend/app/modules/accounts/routes/receivables.py:307`, `backend/app/modules/accounts/routes/receivables.py:310`, `backend/app/modules/accounts/routes/receivables.py:311`, `backend/app/modules/accounts/routes/receivables.py:313`, `backend/app/modules/accounts/routes/receivables.py:314`, `backend/app/modules/accounts/routes/receivables.py:317`).

`cancel_letter` withdraws a letter that was not sent. Every invoice whose level still equals the level this letter set goes back to its previous level (unless a later letter raised it again). Messages: "Letter <number> is already cancelled." and "Give a reason for cancelling the reminder letter." (`backend/app/modules/accounts/services/collections.py:301`, `backend/app/modules/accounts/services/collections.py:304`, `backend/app/modules/accounts/services/collections.py:305`, `backend/app/modules/accounts/services/collections.py:306`, `backend/app/modules/accounts/services/collections.py:307`, `backend/app/modules/accounts/services/collections.py:310`, `backend/app/modules/accounts/services/collections.py:311`). The route writes the audit "<user> cancelled <number>: <reason>." (`backend/app/modules/accounts/routes/receivables.py:342`).

### 5.5 The letter

A letter is a managed Word document built on the company letterhead; the title depends on the level: 1 "PAYMENT REMINDER", 2 "SECOND REMINDER", 3 "FINAL NOTICE". The text of each level is fixed in code. Level 3 states that unless payment is received within 7 days of the letter the company may hold further supplies, dispatches and services under the contract until the account is regularised. The table lists Invoice no., Invoice date, Due date, Days overdue and Amount due (₹), the undisputed amount, with a total row; when disputed amounts exist a remark says they are excluded (`backend/app/modules/accounts/services/collections.py:318`, `backend/app/modules/accounts/services/collections.py:321`, `backend/app/modules/accounts/services/collections.py:335`, `backend/app/modules/accounts/services/collections.py:342`, `backend/app/modules/accounts/services/collections.py:345`, `backend/app/modules/accounts/services/collections.py:353`). The signature line is "For <company name>" and "Authorised signatory (Accounts)" (`backend/app/modules/accounts/services/collections.py:358`).

The Word document is registered as a managed document of type `accounts_dunning_letter`, stored in SharePoint under the folder `Finance/Reminder-Letters/<number>`, with the file name `Reminder-<number>`; view needs `accounts:collections.dunning:view` and editing `accounts:collections.dunning:edit`; a cancelled letter cannot be edited (409 "Letter <number> was cancelled — it can't be edited.") (`backend/app/modules/accounts/receivables_access.py:101`, `backend/app/modules/accounts/receivables_access.py:112`, `backend/app/modules/accounts/receivables_access.py:113`, `backend/app/modules/accounts/receivables_access.py:117`, `backend/app/modules/accounts/receivables_access.py:118`, `backend/app/modules/accounts/receivables_access.py:123`, `backend/app/modules/accounts/receivables_access.py:126`). `GET /accounts/collections/letters/{id}/letter.pdf` (Dunning feature, print) returns the PDF of the Word document of record, or renders it fresh; on a rendering failure it answers 500 with a reference code and the advice to open the Word version (`backend/app/modules/accounts/routes/receivables.py:347`, `backend/app/modules/accounts/routes/receivables.py:349`, `backend/app/modules/accounts/routes/receivables.py:363`, `backend/app/modules/accounts/routes/receivables.py:368`).

### 5.6 Daily reminders

The job `accounts_collection_reminders` runs every day at 08:45 in the scheduler's Asia/Kolkata time zone (`backend/app/main.py:927`, `backend/app/main.py:1055`, `backend/app/main.py:1058`, `backend/app/main.py:1059`). It settles promises, then:

- for each promise that this run turned `broken`, notifies the person who logged the note (bell and Teams, type `collections_promise_broken`): "Promise to pay broken — <customer>" with "₹<promised> was promised by <date>; ₹<received> received. Follow up in Finance › Outstanding › Collections."; and fires the role event `promise_broken` to subscribed roles, skipping that person (`backend/app/modules/accounts/services/collections.py:371`, `backend/app/modules/accounts/services/collections.py:379`, `backend/app/modules/accounts/services/collections.py:381`, `backend/app/modules/accounts/services/collections.py:384`, `backend/app/modules/accounts/services/collections.py:387`, `backend/app/modules/accounts/services/collections.py:392`, `backend/app/modules/accounts/services/collections.py:396`);
- for each note whose follow-up date is today and that has not been reminded, marks it reminded and notifies its creator (bell and Teams, type `collections_follow_up`): "Collection follow-up today — <customer>" with "Your note of <date>: <first 160 characters of the remarks>" (`backend/app/modules/accounts/services/collections.py:397`, `backend/app/modules/accounts/services/collections.py:401`, `backend/app/modules/accounts/services/collections.py:404`, `backend/app/modules/accounts/services/collections.py:406`).

An error in the job is logged and the session is rolled back (`backend/app/modules/accounts/services/collections.py:412`, `backend/app/modules/accounts/services/collections.py:419`, `backend/app/modules/accounts/services/collections.py:420`, `backend/app/modules/accounts/services/collections.py:421`). The job is not listed among the labelled jobs of the job monitor, so it runs under its identifier and cannot be re-run from the monitor (`backend/app/core/jobs.py:26`, `backend/app/core/jobs.py:174`, `backend/app/core/jobs.py:290`).

## 6. Credit management

### 6.1 Exposure

`credit_exposure` computes the position of one customer as of today (`backend/app/modules/accounts/services/credit.py:92`):

| Component | Definition | Source |
|---|---|---|
| Open invoices (`open_ar`) | Sum of the amount due of the customer's posted invoices with something due, disputed amounts included ("it is owed until the dispute is resolved") | `backend/app/modules/accounts/services/credit.py:101`, `backend/app/modules/accounts/services/credit.py:105`, `backend/app/modules/accounts/services/credit.py:10` |
| Delivered, not billed | Per live order, the value dispatched (line total over quantity times the dispatched quantity, capped at the ordered quantity) minus the posted invoiced value linked to the order, never below zero | `backend/app/modules/accounts/services/credit.py:56`, `backend/app/modules/accounts/services/credit.py:76`, `backend/app/modules/accounts/services/credit.py:79`, `backend/app/modules/accounts/services/credit.py:81` |
| Open orders | For orders in an open status (or the order being checked), the grand total minus the larger of delivered value and invoiced value, never below zero | `backend/app/modules/accounts/services/credit.py:82` |
| Unapplied credits | The sum of the available amount of the customer's open credits (receipts on account, advances, credit notes, journal credits) | `backend/app/modules/accounts/services/credit.py:116` |
| Exposure | Open invoices + delivered not billed + open orders - unapplied credits | `backend/app/modules/accounts/services/credit.py:117` |
| Limit and available | The customer's CRM credit limit (none when the limit is empty or zero) and limit minus exposure | `backend/app/modules/accounts/services/credit.py:118`, `backend/app/modules/accounts/services/credit.py:132` |

Orders counted: statuses `pending_approval`, `confirmed`, `in_execution`, `partially_delivered`, `on_hold` are open; `delivered` and `short_closed` are added only for delivered-but-unbilled value; deleted orders are excluded; an order being confirmed that is not yet saved in an open status is added to the open order value unless it is `cancelled` or `closed` (`backend/app/modules/accounts/services/credit.py:34`, `backend/app/modules/accounts/services/credit.py:36`, `backend/app/modules/accounts/services/credit.py:62`, `backend/app/modules/accounts/services/credit.py:64`).

### 6.2 Block reasons

Either reason blocks (`backend/app/modules/accounts/services/credit.py:15`):

1. Over the limit: when a limit is set and exposure is above the limit by more than half a paisa: "credit exposure ₹<exposure> is above the credit limit ₹<limit> (by ₹<excess>)" (`backend/app/modules/accounts/services/credit.py:120`, `backend/app/modules/accounts/services/credit.py:121`).
2. Overdue: any open invoice past its due date by more than the grace days (`credit_overdue_grace_days`, default 0), counting only its undisputed part. The reason reads "<n> invoice(s) totalling ₹<amount> are overdue — the oldest by <days> days past due (credit days <d>, grace <g> days)" (the grace clause only when the grace is above zero) (`backend/app/modules/accounts/services/credit.py:104`, `backend/app/modules/accounts/services/credit.py:108`, `backend/app/modules/accounts/services/credit.py:110`, `backend/app/modules/accounts/services/credit.py:123`, `backend/app/modules/accounts/services/credit.py:124`, `backend/app/modules/accounts/services/credit.py:125`, `backend/app/modules/accounts/services/credit.py:126`).

A customer with no credit limit is checked for overdue only. Disputed amounts never count as overdue, but they remain in exposure (`backend/app/modules/accounts/services/credit.py:109`, `backend/app/modules/accounts/services/credit.py:110`). The setting help says the same (`backend/app/modules/accounts/settings.py:33`, `backend/app/modules/accounts/settings.py:34`, `backend/app/modules/accounts/settings.py:35`).

### 6.3 Release lifts the block

A block at a checkpoint is lifted only by a released `AccountsCreditRelease` for the same customer and checkpoint, valid until a date that is today or later, and for the same order or for any order (`sales_order_id` empty) (`backend/app/modules/accounts/services/credit.py:21`, `backend/app/modules/accounts/services/credit.py:144`, `backend/app/modules/accounts/services/credit.py:146`, `backend/app/modules/accounts/services/credit.py:149`, `backend/app/modules/accounts/services/credit.py:151`). A release approves the position it was requested at: it stops covering the customer when today's exposure is above the exposure at the request by more than 1.00 rupee (`RELEASE_EXPOSURE_TOLERANCE`) (`backend/app/modules/accounts/services/credit.py:139`, `backend/app/modules/accounts/services/credit.py:141`, `backend/app/modules/accounts/services/credit.py:154`, `backend/app/modules/accounts/services/credit.py:158`).

`credit_check` returns the position with `blocked` (would block and no active release), `release` (the active release), `release_exceeded` (an older valid release that no longer covers the exposure) and `pending_release` (a waiting request for the same customer and checkpoint, for that order or for any order) (`backend/app/modules/accounts/services/credit.py:171`, `backend/app/modules/accounts/services/credit.py:175`, `backend/app/modules/accounts/services/credit.py:180`, `backend/app/modules/accounts/services/credit.py:184`, `backend/app/modules/accounts/services/credit.py:191`).

The block message is "<what> is on credit hold for <customer> — <reasons>.<tail>". The tail is, in order of preference, "Release <number> is waiting for a Finance approver."; "Release <number> was approved at an exposure of ₹<x>, but the exposure is now ₹<y> - it no longer covers this order; request a new release at today's position."; or "Ask Finance to release the credit block: 'Request credit release' on this screen, or Finance › Outstanding › Credit — or collect the overdue amount / raise the limit in CRM first." (`backend/app/modules/accounts/services/credit.py:197`, `backend/app/modules/accounts/services/credit.py:200`, `backend/app/modules/accounts/services/credit.py:203`, `backend/app/modules/accounts/services/credit.py:205`, `backend/app/modules/accounts/services/credit.py:207`).

### 6.4 Where the check is enforced

| Checkpoint | Enforced by | Source |
|---|---|---|
| `dispatch` ("Dispatch") | A Store material issue whose issue type is `dispatch` calls `ensure_dispatch_credit_ok`; a block answers 409 "Dispatch blocked by Finance — <message>". The orders checked are the order named on the issue, the orders of the lines' delivery rows, or the machine's single open delivery row. The check is skipped when the setting `credit_check_at_dispatch` is off (default on) | `backend/app/modules/store/routes/material_issues.py:477`, `backend/app/modules/store/routes/material_issues.py:488`, `backend/app/modules/store/routes/material_issues.py:493`, `backend/app/modules/accounts/services/credit.py:219`, `backend/app/modules/accounts/services/credit.py:243`, `backend/app/modules/accounts/services/credit.py:245`, `backend/app/modules/accounts/settings.py:29` |
| `so_confirmation` ("Sales order confirmation") | Accepted by the credit-position, release-request and approval code; no call of the check from a sales-order confirmation was found in the code | `backend/app/modules/accounts/models/collections.py:36`, `backend/app/modules/accounts/routes/receivables.py:126` |

The dispatch-orders lookup works as follows: the issue's order id; the orders of the `sales_schedule_id` of its lines; and, when none is named, the single delivery row with units left to dispatch on the machine; any error in the machine lookup is ignored and nothing is checked (`backend/app/modules/accounts/services/credit.py:224`, `backend/app/modules/accounts/services/credit.py:227`, `backend/app/modules/accounts/services/credit.py:230`, `backend/app/modules/accounts/services/credit.py:233`, `backend/app/modules/accounts/services/credit.py:236`).

### 6.5 Requesting a release

`POST /accounts/credit/releases` (any user who can read the credit position, section 10) calls `request_release`, which checks:

| Check | Message (400 unless noted) | Source |
|---|---|---|
| Checkpoint is `so_confirmation` or `dispatch` | "Checkpoint must be one of: so_confirmation, dispatch." | `backend/app/modules/accounts/services/credit.py:281`, `backend/app/modules/accounts/services/credit.py:282` |
| Reason not empty | "Say why the order / dispatch should go ahead despite the credit block (e.g. 'payment of ₹12 L confirmed by the customer's accounts for 20-Oct, UTR to follow')." | `backend/app/modules/accounts/services/credit.py:283`, `backend/app/modules/accounts/services/credit.py:284` |
| Order exists | "Sales order #<id> not found — refresh and pick the order again." | `backend/app/modules/accounts/services/credit.py:289`, `backend/app/modules/accounts/services/credit.py:290` |
| Order belongs to the customer | "<order or 'That order'> belongs to another customer." | `backend/app/modules/accounts/services/credit.py:291`, `backend/app/modules/accounts/services/credit.py:292` |
| Customer is actually blocked | "<customer> is within credit (exposure ₹<x>, nothing overdue) — no release is needed." | `backend/app/modules/accounts/services/credit.py:294`, `backend/app/modules/accounts/services/credit.py:295` |
| Not already released | "The credit block is already released (<number>, valid until <date>)." | `backend/app/modules/accounts/services/credit.py:297`, `backend/app/modules/accounts/services/credit.py:298` |
| No request waiting | "Release <number> is already waiting for a Finance approver." | `backend/app/modules/accounts/services/credit.py:300`, `backend/app/modules/accounts/services/credit.py:301` |

The request snapshots the credit limit, exposure, overdue amount, oldest overdue days, block reasons (joined by "; ") and the reason, and takes the next release number (section 12) (`backend/app/modules/accounts/services/credit.py:302`, `backend/app/modules/accounts/services/credit.py:303`, `backend/app/modules/accounts/services/credit.py:306`). The route then submits it to the approval engine with the title "Credit release for <customer> (<checkpoint label lower-case>)", the release number as reference, the excess amount as amount and the context checkpoint, excess and oldest overdue days. The excess is the larger of exposure over limit and the overdue amount (`backend/app/modules/accounts/routes/receivables.py:193`, `backend/app/modules/accounts/routes/receivables.py:194`, `backend/app/modules/accounts/routes/receivables.py:195`, `backend/app/modules/accounts/routes/receivables.py:196`, `backend/app/modules/accounts/routes/receivables.py:197`, `backend/app/modules/accounts/routes/receivables.py:198`, `backend/app/modules/accounts/services/credit.py:312`, `backend/app/modules/accounts/services/credit.py:314`). When the request is pending, the role event `credit_release_requested` goes to subscribed roles, skipping the approvers the engine already told directly so nobody is notified twice (`skip=role_events_b.step_approvers(req)`): "Credit release <number> requested — <customer>" (`backend/app/modules/accounts/routes/receivables.py:199`, `backend/app/modules/accounts/routes/receivables.py:200`, `backend/app/modules/accounts/routes/receivables.py:202`). The audit entry reads "<user> asked for credit release <number>: <reason>" (`backend/app/modules/accounts/routes/receivables.py:208`).

`POST /accounts/credit/releases/{id}/withdraw` gives 404 "Credit release #<id> not found — refresh the page.", 409 "<number> is already <status> — it can't be withdrawn.", and 403 "Only the person who asked for the release (or an admin) can withdraw it." (`backend/app/modules/accounts/routes/receivables.py:220`, `backend/app/modules/accounts/routes/receivables.py:222`, `backend/app/modules/accounts/routes/receivables.py:224`). The reason defaults to "withdrawn by the requester" (`backend/app/modules/accounts/routes/receivables.py:225`).

### 6.6 Deciding a release

The engine type `accounts.credit_release` ("Credit block release") has two default stages (`backend/app/modules/accounts/receivables_access.py:64`, `backend/app/modules/accounts/receivables_access.py:65`):

| Stage | Rule | Source |
|---|---|---|
| "Finance approver" | Any one holder of `accounts:credit_management:approve` | `backend/app/modules/accounts/receivables_access.py:75` |
| "Director (large excess)" | A Director (the rule and flag keep their old names `partner` and `is_partner`), only when `excess_amount` is above 2,500,000 (`PARTNER_THRESHOLD`) | `backend/app/modules/accounts/receivables_access.py:27`, `backend/app/modules/accounts/receivables_access.py:76`, `backend/app/modules/accounts/receivables_access.py:77` |

Self approval is not allowed, a comment is required on approval, and a permission grant is required (`backend/app/modules/accounts/receivables_access.py:79`, `backend/app/modules/accounts/receivables_access.py:80`). The decision callback records the decision (`decide_release`), writes the audit entry "<actor> <outcome> credit release <number>: <comment>", tells the requester ("Released until <date> — the order / dispatch can go ahead now." or "Not released: <comment or 'no reason given'>.") by the direct notification `credit_release_decision`, and fires the role event `credit_release_decided` (`backend/app/modules/accounts/receivables_access.py:37`, `backend/app/modules/accounts/receivables_access.py:45`, `backend/app/modules/accounts/receivables_access.py:46`, `backend/app/modules/accounts/receivables_access.py:50`, `backend/app/modules/accounts/receivables_access.py:52`, `backend/app/modules/accounts/receivables_access.py:56`). A release is valid for `credit_release_validity_days` (default 7, 1 to 90) (`backend/app/modules/accounts/settings.py:36`).

## 7. Disputes

A dispute is a disputed amount on a posted sales invoice (`backend/app/modules/accounts/services/disputes.py:1`). Reasons: `quality` "Quality claim", `quantity` "Quantity / short supply", `price` "Price / rate", `ld` "LD (liquidated damages)", `documentation` "Documentation (missing / wrong papers)", `other` "Other" (`backend/app/modules/accounts/models/collections.py:120`, `backend/app/modules/accounts/models/collections.py:121`, `backend/app/modules/accounts/models/collections.py:122`, `backend/app/modules/accounts/models/collections.py:123`).

### 7.1 Raising

`POST /accounts/disputes` (Create on Disputes) calls `create_dispute`:

| Check | Message (400) | Source |
|---|---|---|
| Reason allowed | "Reason must be one of: quality, quantity, price, ld, documentation, other." | `backend/app/modules/accounts/services/disputes.py:88`, `backend/app/modules/accounts/services/disputes.py:89` |
| Description given | "Describe what the customer disputes (e.g. 'LD deducted for 3 weeks, delay was due to late drawing approval')." | `backend/app/modules/accounts/services/disputes.py:90`, `backend/app/modules/accounts/services/disputes.py:91` |
| Invoice exists | "Sales invoice #<id> not found — refresh the page and pick the invoice again." | `backend/app/modules/accounts/services/disputes.py:63`, `backend/app/modules/accounts/services/disputes.py:65` |
| Invoice is posted | "Invoice <number> isn't issued (status <status>) — only a posted sales invoice can be disputed." | `backend/app/modules/accounts/services/disputes.py:93`, `backend/app/modules/accounts/services/disputes.py:94` |
| Amount above zero | "Disputed amount must be greater than zero." | `backend/app/modules/accounts/services/disputes.py:71`, `backend/app/modules/accounts/services/disputes.py:72` |
| Amount within what is left | "Invoice <number> has only <room> due that isn't already under dispute (due <due>, already disputed <other>) — lower the disputed amount." (open disputes of the invoice together cannot exceed the amount due) | `backend/app/modules/accounts/services/disputes.py:73`, `backend/app/modules/accounts/services/disputes.py:79`, `backend/app/modules/accounts/services/disputes.py:80`, `backend/app/modules/accounts/services/disputes.py:81` |
| Date not in the future | "The dispute date can't be in the future." | `backend/app/modules/accounts/services/disputes.py:97`, `backend/app/modules/accounts/services/disputes.py:98` |

The dispute takes the customer from the invoice, `raised_on` (today by default), the owner (the picked user, else the person who raised it) and an optional Quality complaint id that is stored without validation (`backend/app/modules/accounts/services/disputes.py:99`, `backend/app/modules/accounts/services/disputes.py:102`, `backend/app/modules/accounts/services/disputes.py:103`). The route writes the audit "<user> raised dispute <number> for <amount>.", tells the owner by the direct notification "Dispute <number> assigned to you" when the owner is someone else, and fires the role event `dispute_raised`: "Dispute <number> raised — <customer>" with "The amount is held out of collections until it is resolved (Finance › Outstanding › Disputes)." (`backend/app/modules/accounts/routes/receivables.py:411`, `backend/app/modules/accounts/routes/receivables.py:412`, `backend/app/modules/accounts/routes/receivables.py:414`, `backend/app/modules/accounts/routes/receivables.py:418`, `backend/app/modules/accounts/routes/receivables.py:422`). The web form sends no owner, so the owner is the person who raises it (`frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:151`).

### 7.2 Effect of an open dispute

While a dispute is open (`open` or `under_review`): the disputed part is shown apart in aging; it is left out of the collections worklist and of the dunning run; it does not count as overdue in the credit block; it still counts in credit exposure (`backend/app/modules/accounts/services/disputes.py:6`, `backend/app/modules/accounts/services/disputes.py:7`, `backend/app/modules/accounts/services/disputes.py:8`, `backend/app/modules/accounts/services/disputes.py:9`). `disputed_by_invoice` sums the open disputed amounts per invoice; with a key date it counts disputes raised by that date that were open then or resolved after it (`backend/app/modules/accounts/services/disputes.py:37`, `backend/app/modules/accounts/services/disputes.py:46`, `backend/app/modules/accounts/services/disputes.py:48`).

### 7.3 Updating

`PATCH /accounts/disputes/{id}` (Edit on Disputes) changes the amount (checked again against the room left), reason, description (not empty: "The description can't be empty."), owner and status; the status can only be `open` or `under_review` ("Use Resolve to close a dispute; here the status can only be 'open' or 'under_review'.") (`backend/app/modules/accounts/services/disputes.py:121`, `backend/app/modules/accounts/services/disputes.py:125`, `backend/app/modules/accounts/services/disputes.py:131`, `backend/app/modules/accounts/services/disputes.py:132`, `backend/app/modules/accounts/services/disputes.py:137`, `backend/app/modules/accounts/services/disputes.py:138`). The update route writes no audit entry of its own (`backend/app/modules/accounts/routes/receivables.py:437`).

### 7.4 Resolving

`POST /accounts/disputes/{id}/resolve` needs the Resolve disputes feature (approve; an un-customised role inherits it from Disputes > Edit). The body carries `resolution` (`credit_note`, `write_off` or `paid`), a note, the credit note id, an optional write-off reason and a resolved-on date (`backend/app/modules/accounts/routes/receivables.py:451`, `backend/app/modules/accounts/routes/receivables.py:454`, `backend/app/modules/accounts/schemas/receivables.py:140`).

| Check | Message | Source |
|---|---|---|
| Resolution allowed | 400 "Resolution must be 'credit_note', 'write_off' or 'paid'." | `backend/app/modules/accounts/services/disputes.py:149`, `backend/app/modules/accounts/services/disputes.py:150` |
| Note given | 400 "Write how the dispute was settled (resolution note) — it stays on the record for audit." | `backend/app/modules/accounts/services/disputes.py:151`, `backend/app/modules/accounts/services/disputes.py:152` |
| Credit note chosen | 400 "Pick the credit note that settles the claim. Raise it first in Finance › Sales › Credit Notes against invoice <number>." | `backend/app/modules/accounts/services/disputes.py:156`, `backend/app/modules/accounts/services/disputes.py:157` |
| Credit note is a credit note against this invoice | 400 "That credit note isn't against invoice <number> — pick one raised on this invoice." | `backend/app/modules/accounts/services/disputes.py:160`, `backend/app/modules/accounts/services/disputes.py:161` |
| Credit note live | 400 "Credit note <number> is <status> — pick a pending or posted one." | `backend/app/modules/accounts/services/disputes.py:162`, `backend/app/modules/accounts/services/disputes.py:163` |
| Something is due (write-off) | 400 "Invoice <number> has nothing left due — resolve the dispute as 'paid' or by credit note instead." | `backend/app/modules/accounts/services/disputes.py:167`, `backend/app/modules/accounts/services/disputes.py:168`, `backend/app/modules/accounts/services/disputes.py:169` |
| Write-off above tolerance needs approval right | 403 "Writing off <amount> is above the small-difference tolerance (<tolerance>, Finance › Settings) — it needs 'Approve' permission on Finance & Accounting › Payments & Receipts. Ask an admin to tick it on your role, or ask someone who has it to resolve this dispute." | `backend/app/modules/accounts/services/disputes.py:170`, `backend/app/modules/accounts/services/disputes.py:172`, `backend/app/modules/accounts/services/disputes.py:173`, `backend/app/modules/accounts/services/disputes.py:174` |

- Credit note: the dispute links the credit note; the credit note itself is posted by its own approval (`backend/app/modules/accounts/services/disputes.py:164`).
- Write-off: the amount is the smaller of the disputed amount and the amount due, written off through the standard write-off ("Dr deduction ledger / Cr Debtors"); the write-off reason is the one sent, else `ld_deduction` for an LD dispute, `penalty` for a quality dispute and `short_payment` for the others; the remarks read "Dispute <number>: <note>" (up to 300 characters); the dispute stores the adjustment id (`backend/app/modules/accounts/services/disputes.py:14`, `backend/app/modules/accounts/services/disputes.py:15`, `backend/app/modules/accounts/services/disputes.py:34`, `backend/app/modules/accounts/services/disputes.py:167`, `backend/app/modules/accounts/services/disputes.py:176`, `backend/app/modules/accounts/services/disputes.py:177`, `backend/app/modules/accounts/services/disputes.py:179`, `backend/app/modules/accounts/services/disputes.py:180`). The write-off posting is described in [payments-and-payment-runs.md](payments-and-payment-runs.md).
- Paid: no posting; the claim is withdrawn and the customer pays in full.
- The dispute then holds the status, the resolution note (trimmed), the resolved-on date (today by default) and the resolving user (`backend/app/modules/accounts/services/disputes.py:181`, `backend/app/modules/accounts/services/disputes.py:182`, `backend/app/modules/accounts/services/disputes.py:183`, `backend/app/modules/accounts/services/disputes.py:184`).

The route then writes the audit "<user> resolved <number> (<status label>): <note>" and fires the role event `dispute_resolved`: "Dispute <number> resolved — <status label>" with "Any undisputed balance is back in the collections worklist." (`backend/app/modules/accounts/routes/receivables.py:461`, `backend/app/modules/accounts/routes/receivables.py:463`, `backend/app/modules/accounts/routes/receivables.py:466`).

## 8. Credit notes

A credit note is issued to a customer to correct a posted sales invoice (a sales return, a rate difference, a discount). It is a row of `accounts_party_notes` with `note_type` `credit_note` and lines in `accounts_party_note_lines` (the same table also holds debit notes) (`backend/app/modules/accounts/models/party_note.py:10`, `backend/app/modules/accounts/models/party_note.py:27`, `backend/app/modules/accounts/models/party_note.py:63`).

### 8.1 Drafting

`POST /accounts/notes` needs the app access and, by the note type, Create on Credit Notes (or on Debit Notes for a debit note; any other type gives 400 "note_type must be 'debit_note' (purchase return) or 'credit_note' (sales return).") (`backend/app/modules/accounts/routes/party_notes.py:99`, `backend/app/modules/accounts/routes/party_notes.py:100`, `backend/app/modules/accounts/routes/party_notes.py:101`, `backend/app/modules/accounts/routes/party_notes.py:22`, `backend/app/modules/accounts/routes/party_notes.py:28`). `create_party_note` checks for a credit note:

| Check | Message (400) | Source |
|---|---|---|
| Note type | "Note type must be 'debit_note' (to a vendor) or 'credit_note' (to a customer)." | `backend/app/modules/accounts/services/notes.py:42`, `backend/app/modules/accounts/services/notes.py:43` |
| Reason is one of `return`, `rate_difference`, `discount`, `deficiency`, `other` | "Reason must be one of: ..." | `backend/app/modules/accounts/models/party_note.py:17`, `backend/app/modules/accounts/services/notes.py:44`, `backend/app/modules/accounts/services/notes.py:45` |
| A financial year covers the note date | See the fiscal message in [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md) | `backend/app/modules/accounts/services/notes.py:46` |
| Company GST state known | As for an invoice | `backend/app/modules/accounts/services/notes.py:47` |
| An original invoice is named | "A credit note must reference the original sales invoice — GSTR-1 reports it against that invoice." | `backend/app/modules/accounts/services/notes.py:71`, `backend/app/modules/accounts/services/notes.py:72` |
| The invoice is posted | "A credit note can only be raised against a posted sales invoice." | `backend/app/modules/accounts/services/notes.py:74`, `backend/app/modules/accounts/services/notes.py:75` |
| Not dated before the invoice | "A credit note can't be dated before the invoice it corrects." | `backend/app/modules/accounts/services/notes.py:76`, `backend/app/modules/accounts/services/notes.py:77` |
| Line checks | As for invoice lines (quantity, rate, discount); the GST rate is not checked against the active rates | `backend/app/modules/accounts/services/notes.py:87` |
| Value above zero | "Note value must be greater than zero." | `backend/app/modules/accounts/services/notes.py:88`, `backend/app/modules/accounts/services/notes.py:89` |
| Round-off under one rupee | As for an invoice | `backend/app/modules/accounts/services/notes.py:90` |
| Total taxable of notes within the invoice | "Notes against invoice '<number>' would total <x> (before GST), more than the invoice's own taxable value <y>." The total counts every note of the invoice that is not cancelled, drafts included, with 0.01 tolerance | `backend/app/modules/accounts/services/notes.py:31`, `backend/app/modules/accounts/services/notes.py:32`, `backend/app/modules/accounts/services/notes.py:33`, `backend/app/modules/accounts/services/notes.py:93`, `backend/app/modules/accounts/services/notes.py:95`, `backend/app/modules/accounts/services/notes.py:96` |
| GST reduction deadline | For a note that carries tax and is dated after 30 November that follows the end of the invoice's financial year: "GST on a credit note for an invoice dated <date> can only be reduced up to <date> (CGST Act s.34). Raise it with 0% GST (a financial credit note) instead." | `backend/app/modules/accounts/services/notes.py:24`, `backend/app/modules/accounts/services/notes.py:100`, `backend/app/modules/accounts/services/notes.py:101`, `backend/app/modules/accounts/services/notes.py:102` |

The note copies the customer, the customer's GSTIN, place of supply and inter-state flag from the invoice (not from the customer master), takes the lines' default ledger from the role `sales_default`, and computes tax with the same split as an invoice. Its total is taxable plus tax plus round-off; its unadjusted amount starts at 0 (`backend/app/modules/accounts/services/notes.py:78`, `backend/app/modules/accounts/services/notes.py:79`, `backend/app/modules/accounts/services/notes.py:80`, `backend/app/modules/accounts/services/notes.py:107`, `backend/app/modules/accounts/services/notes.py:115`). The draft number is `DRAFT-<id>` (`backend/app/modules/accounts/services/notes.py:120`). The route writes the audit "<user> drafted a credit note for <total>." (`backend/app/modules/accounts/routes/party_notes.py:108`).

### 8.2 Approval and posting

Approval type `accounts.credit_note` ("Credit note", entity type `accounts_party_note`): one default stage "Credit note approver", any one holder of Credit Notes > Approve, no self-approval (`backend/app/modules/accounts/access.py:77`, `backend/app/modules/accounts/access.py:535`, `backend/app/modules/accounts/access.py:538`). The routes:

- `POST /accounts/notes/{id}/submit` needs Submit on Credit Notes; a note that is not a draft gives 400 "Only a draft (unposted) note goes through approval (current status: '<status>')." The title is "Credit note — <customer> (<reason or 'no reason given'>)" (`backend/app/modules/accounts/routes/party_notes.py:125`, `backend/app/modules/accounts/routes/party_notes.py:129`, `backend/app/modules/accounts/routes/party_notes.py:122`, `backend/app/modules/accounts/routes/party_notes.py:116`).
- `POST /accounts/notes/{id}/post` needs Approve on Credit Notes; it approves the current stage and posts at the last one (`backend/app/modules/accounts/routes/party_notes.py:137`, `backend/app/modules/accounts/routes/party_notes.py:142`).
- `POST /accounts/notes/{id}/cancel` needs Delete on the tab and ownership; a pending request is cancelled first (`backend/app/modules/accounts/routes/party_notes.py:151`, `backend/app/modules/accounts/routes/party_notes.py:156`, `backend/app/modules/accounts/routes/party_notes.py:157`).

`post_party_note` checks the draft is `pending` ("Only a pending note can be posted (current status: '<status>')."), that the poster is not the maker ("You recorded this note, so you can't post it yourself — another finance user must do that."), and that the date is postable; it then issues the number `CN/<FY>/<NNNN>` (voucher prefix `CN`) and posts (`backend/app/modules/accounts/services/notes.py:140`, `backend/app/modules/accounts/services/notes.py:143`, `backend/app/modules/accounts/services/notes.py:145`, `backend/app/modules/accounts/services/notes.py:146`, `backend/app/modules/accounts/services/notes.py:147`, `backend/app/modules/accounts/services/notes.py:148`, `backend/app/modules/accounts/models/journal_entry.py:27`).

| Line | Account | Side | Amount | Source |
|---|---|---|---|---|
| Sales | The line ledgers, grouped by ledger, cost centre and internal order | Debit | Taxable value of the group | `backend/app/modules/accounts/services/notes.py:170` |
| Output GST | CGST, SGST, IGST output ledgers | Debit | The note's tax by head | `backend/app/modules/accounts/services/notes.py:171` |
| Customer | The customer's reconciliation ledger, else the Sundry Debtors control ledger, tagged with the customer | Credit | `total_amount` | `backend/app/modules/accounts/services/notes.py:169`, `backend/app/modules/accounts/services/notes.py:173` |
| Round-off | The `round_off` ledger, on the opposite side of the customer line for a positive round-off | Opposite | Absolute round-off | `backend/app/modules/accounts/services/notes.py:174` |

The journal is a voucher of type `credit_note` with the posting date equal to the note date and the description "Credit note <number> — <customer>" (`backend/app/modules/accounts/services/notes.py:175`, `backend/app/modules/accounts/services/notes.py:177`, `backend/app/modules/accounts/services/notes.py:178`). The note then stores the journal id, becomes `posted` and its unadjusted amount equals the total. It is set off against the original invoice up to the invoice's amount due (the smaller of the note total and the amount due); any excess stays on the customer as an open credit (`backend/app/modules/accounts/services/notes.py:182`, `backend/app/modules/accounts/services/notes.py:183`, `backend/app/modules/accounts/services/notes.py:184`, `backend/app/modules/accounts/services/notes.py:187`, `backend/app/modules/accounts/services/notes.py:189`, `backend/app/modules/accounts/services/notes.py:191`). After posting, the sales-order billing hook re-derives the order's billed amounts (`backend/app/modules/accounts/services/notes.py:194`, `backend/app/modules/accounts/services/notes.py:196`).

A rejected credit note is cancelled with the reason "Rejected by <name>: <reason>" and the audit "<user> rejected a draft credit note: <reason>"; cancelling a draft appends " [Cancelled: <reason>]" to the narration and needs a reason ("Give a reason for cancelling the note."); a posted note cannot be cancelled ("Only an unposted note can be cancelled — a posted note is undone with a fresh opposite document.") (`backend/app/modules/accounts/access.py:432`, `backend/app/modules/accounts/access.py:435`, `backend/app/modules/accounts/access.py:436`, `backend/app/modules/accounts/services/notes.py:204`, `backend/app/modules/accounts/services/notes.py:206`, `backend/app/modules/accounts/services/notes.py:209`).

## 9. Routes

All routes are under `/api/v1` (`backend/app/main.py:706`, `backend/app/main.py:836`). The generated list is in [Finance API](../../03-reference/api/accounts.md).

### 9.1 Outstanding routes (`/accounts/outstanding`)

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/outstanding?party_type=customer&as_of=` | Receivables & Payables (view) plus Receivables feature (view) for customers | Party summary and totals | `backend/app/modules/accounts/routes/outstanding.py:26`, `backend/app/modules/accounts/routes/outstanding.py:15`, `backend/app/modules/accounts/routes/outstanding.py:20` |
| `GET /accounts/outstanding/bills?party_type=&party_id=&as_of=` | Same | `{documents, credits}` of one party or of all | `backend/app/modules/accounts/routes/outstanding.py:33`, `backend/app/modules/accounts/routes/outstanding.py:36` |
| `GET /accounts/outstanding/statement?party_type=&party_id=&from_date=&to_date=` | Same | Party statement | `backend/app/modules/accounts/routes/outstanding.py:40` |

An unknown `party_type` gives 400 "party_type must be 'vendor' (payables) or 'customer' (receivables)." (`backend/app/modules/accounts/routes/outstanding.py:17`). These aggregate reports are not data-scoped, "a scoped total would silently be a wrong total" (`backend/app/modules/accounts/access.py:10`, `backend/app/modules/accounts/access.py:12`).

### 9.2 Receivables routes

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/receivables/meta` | View on Credit Management, Collections or Disputes, or Store Issues viewer, or admin | Labels: credit checkpoints, note types, dispute reasons and statuses | `backend/app/modules/accounts/routes/receivables.py:115`, `backend/app/modules/accounts/routes/receivables.py:107`, `backend/app/modules/accounts/routes/receivables.py:110` |
| `GET /accounts/credit/customers/{customer_id}?checkpoint=&sales_order_id=` | Credit viewer (below) | The credit position of one customer at a checkpoint. 400 "checkpoint must be one of: so_confirmation, dispatch."; 404 "Sales order #<id> of this customer not found." | `backend/app/modules/accounts/routes/receivables.py:123`, `backend/app/modules/accounts/routes/receivables.py:126`, `backend/app/modules/accounts/routes/receivables.py:127`, `backend/app/modules/accounts/routes/receivables.py:134` |
| `GET /accounts/credit/overview` | Credit Management (view) | Every customer with an open invoice, an order that can hold unbilled value, or a credit limit; blocked customers first, then exposure descending; the count blocked | `backend/app/modules/accounts/routes/receivables.py:138`, `backend/app/modules/accounts/routes/receivables.py:139`, `backend/app/modules/accounts/routes/receivables.py:144`, `backend/app/modules/accounts/routes/receivables.py:154`, `backend/app/modules/accounts/routes/receivables.py:155` |
| `GET /accounts/credit/releases?status=&customer_id=` | Credit viewer | Releases, newest first, 300 rows; a Store viewer sees only their own | `backend/app/modules/accounts/routes/receivables.py:172`, `backend/app/modules/accounts/routes/receivables.py:176`, `backend/app/modules/accounts/routes/receivables.py:177`, `backend/app/modules/accounts/routes/receivables.py:182` |
| `POST /accounts/credit/releases` | Credit viewer, customer reach rule | Request a release (201) | `backend/app/modules/accounts/routes/receivables.py:185`, `backend/app/modules/accounts/routes/receivables.py:189` |
| `POST /accounts/credit/releases/{id}/withdraw` | Credit viewer; requester or admin | Withdraw | `backend/app/modules/accounts/routes/receivables.py:214` |
| `GET /accounts/collections/worklist?as_of=` | Collections & Dunning (view) | Worklist | `backend/app/modules/accounts/routes/receivables.py:250` |
| `GET /accounts/collections/customers/{customer_id}` | Collections & Dunning (view) | Overdue items, up to 200 notes (newest first) and, for a user with the Dunning feature (view), up to 50 letters | `backend/app/modules/accounts/routes/receivables.py:261`, `backend/app/modules/accounts/routes/receivables.py:267`, `backend/app/modules/accounts/routes/receivables.py:270`, `backend/app/modules/accounts/routes/receivables.py:271` |
| `POST /accounts/collections/notes` | Collections & Dunning (create) | Log a contact (201) | `backend/app/modules/accounts/routes/receivables.py:277` |
| `POST /accounts/collections/notes/{id}/cancel-promise` | Collections & Dunning (edit) | Cancel an open promise | `backend/app/modules/accounts/routes/receivables.py:287` |
| `GET /accounts/collections/dunning-proposal?as_of=` | Dunning (view) | Thresholds and proposed customers | `backend/app/modules/accounts/routes/receivables.py:300` |
| `POST /accounts/collections/dunning-run` | Dunning (create) | Issue the letters (201) | `backend/app/modules/accounts/routes/receivables.py:307` |
| `GET /accounts/collections/letters?customer_id=` | Dunning (view) | Letters, newest first, 300 rows | `backend/app/modules/accounts/routes/receivables.py:322`, `backend/app/modules/accounts/routes/receivables.py:328` |
| `GET /accounts/collections/letters/{id}` | Dunning (view) | One letter; 404 "Reminder letter #<id> not found — refresh the page." | `backend/app/modules/accounts/routes/receivables.py:331`, `backend/app/modules/accounts/receivables_access.py:97` |
| `POST /accounts/collections/letters/{id}/cancel` | Dunning (cancel) | Cancel a letter | `backend/app/modules/accounts/routes/receivables.py:336` |
| `GET /accounts/collections/letters/{id}/letter.pdf` | Dunning (print) | The letter as a PDF | `backend/app/modules/accounts/routes/receivables.py:347` |
| `GET /accounts/disputes?status=&customer_id=&ar_transaction_id=` | Disputes (view) | List, newest first, 500 rows; `status=open_all` selects `open` and `under_review` | `backend/app/modules/accounts/routes/receivables.py:390`, `backend/app/modules/accounts/routes/receivables.py:395`, `backend/app/modules/accounts/routes/receivables.py:403` |
| `POST /accounts/disputes` | Disputes (create) | Raise (201) | `backend/app/modules/accounts/routes/receivables.py:406` |
| `GET /accounts/disputes/{id}` | Disputes (view) | One dispute; 404 "Dispute #<id> not found — it may have been removed. Refresh the page." | `backend/app/modules/accounts/routes/receivables.py:429`, `backend/app/modules/accounts/services/disputes.py:111` |
| `PATCH /accounts/disputes/{id}` | Disputes (edit) | Update | `backend/app/modules/accounts/routes/receivables.py:437` |
| `POST /accounts/disputes/{id}/resolve` | Resolve disputes (approve) | Resolve | `backend/app/modules/accounts/routes/receivables.py:451` |

None of the collections, credit and dispute lists is filtered by the Finance data scope; their records (notes, letters, disputes, releases) are not registered as scoped models (`backend/app/modules/accounts/access.py:92`, `backend/app/modules/accounts/access.py:97`).

### 9.3 Credit notes routes (`/accounts/notes`)

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/notes?note_type=&status=&vendor_id=&customer_id=` | App access; Credit Notes (view) for credit notes, Debit Notes (view) for debit notes; with no type, the types the user may view | List, data-scoped, newest note date first, 500 rows | `backend/app/modules/accounts/routes/party_notes.py:65`, `backend/app/modules/accounts/routes/party_notes.py:74`, `backend/app/modules/accounts/routes/party_notes.py:76`, `backend/app/modules/accounts/routes/party_notes.py:79`, `backend/app/modules/accounts/routes/party_notes.py:89` |
| `GET /accounts/notes/{id}` | The tab of the note type (view) and data scope | One note; 404 "Debit/credit note #<id> doesn't exist — it may have been removed. Refresh the Notes list." | `backend/app/modules/accounts/routes/party_notes.py:94`, `backend/app/modules/accounts/routes/party_notes.py:36`, `backend/app/modules/accounts/routes/party_notes.py:39` |
| `POST /accounts/notes` | The tab (create) | Draft a note | `backend/app/modules/accounts/routes/party_notes.py:99` |
| `POST /accounts/notes/{id}/submit` | The tab (submit) and data scope | Send to approval | `backend/app/modules/accounts/routes/party_notes.py:125` |
| `POST /accounts/notes/{id}/post` | The tab (approve) and data scope | Approve and post | `backend/app/modules/accounts/routes/party_notes.py:137` |
| `POST /accounts/notes/{id}/cancel` | The tab (delete) and ownership | Cancel a draft | `backend/app/modules/accounts/routes/party_notes.py:151` |

There is no edit route for a draft note.

## 10. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See outstanding, open bills and statements | Receivables & Payables (view) and the Receivables feature (view) | Not scoped | `backend/app/modules/accounts/routes/outstanding.py:15`, `backend/app/modules/accounts/routes/outstanding.py:20` |
| See the collections worklist and a customer's contact log | Collections & Dunning (view) | Not scoped | `backend/app/modules/accounts/routes/receivables.py:252`, `backend/app/modules/accounts/routes/receivables.py:263` |
| Log contacts and promises | Collections & Dunning (create) | Not scoped | `backend/app/modules/accounts/routes/receivables.py:279` |
| Cancel a promise | Collections & Dunning (edit) | Not scoped | `backend/app/modules/accounts/routes/receivables.py:289` |
| See, run, print, edit and cancel reminder letters | Dunning feature: view, create, print, edit, cancel (each inherits from the Collections tab until a role is customised: view, create, view, edit, edit) | Not scoped | `backend/app/core/features/accounts_b.py:116`, `backend/app/core/features/accounts_b.py:117` |
| See customer credit overview | Credit Management (view) | Not scoped | `backend/app/modules/accounts/routes/receivables.py:139` |
| See a customer's credit position and request or withdraw a release | Credit Management (view), or Store Issues (view tab), or admin; a Store viewer only for an order they can reach | See below | `backend/app/modules/accounts/routes/receivables.py:45`, `backend/app/modules/accounts/routes/receivables.py:48`, `backend/app/modules/accounts/routes/receivables.py:61` |
| Approve a release | Credit Management > Approve (not the requester) | Not scoped | `backend/app/modules/accounts/receivables_access.py:75`, `backend/app/modules/accounts/receivables_access.py:79` |
| Raise and update disputes | Disputes (create, edit) | Not scoped | `backend/app/modules/accounts/routes/receivables.py:408`, `backend/app/modules/accounts/routes/receivables.py:440` |
| Resolve a dispute | Disputes > Resolve disputes (approve); a write-off above the tolerance also needs Payments & Receipts > Approve | Not scoped | `backend/app/modules/accounts/routes/receivables.py:454`, `backend/app/modules/accounts/services/disputes.py:172` |
| Credit notes: view, create, submit, approve, cancel | Credit Notes tab actions | Finance data scope (creator, approver) | `backend/app/modules/accounts/routes/party_notes.py:41`, `backend/app/modules/accounts/routes/party_notes.py:42`, `backend/app/modules/accounts/access.py:95` |

Tab actions: Collections & Dunning: view, create, edit, export, print; Disputes: view, create, edit, export; Credit Management: view, approve, export; Receivables & Payables: view, export, print (`backend/app/core/permission_registry.py:276`, `backend/app/core/permission_registry.py:277`, `backend/app/core/permission_registry.py:278`, `backend/app/core/permission_registry.py:279`). Feature actions: Disputes > Resolve disputes: view, approve (inherits Edit); Collections > Dunning: view, create, edit, cancel, print (`backend/app/core/features/accounts_b.py:121`, `backend/app/core/features/accounts_b.py:123`, `backend/app/core/features/accounts_b.py:114`, `backend/app/core/features/accounts_b.py:116`). No route or button for Export on these tabs was found. The complete matrix is in [finance-settings-and-access.md](finance-settings-and-access.md).

### 10.1 Credit viewers and the Store reach rule

A person may read credit positions and request releases when they are an admin, or may view Credit Management, or may view Store > Issues (the dispatch user, whom the block stops). Others get the 403 of Credit Management (view) (`backend/app/modules/accounts/routes/receivables.py:45`, `backend/app/modules/accounts/routes/receivables.py:48`, `backend/app/modules/accounts/routes/receivables.py:49`, `backend/app/modules/accounts/routes/receivables.py:51`). Finance (Credit Management > View) and admins see every customer and every release; a Store viewer without that tab sees a customer's position only when (`backend/app/modules/accounts/routes/receivables.py:55`, `backend/app/modules/accounts/routes/receivables.py:61`):

1. they already raised a release for that customer; or
2. the position is asked with an open order of that customer (statuses `pending_approval`, `confirmed`, `in_execution`, `partially_delivered`, `on_hold`) that they created or own, or whose plant is among the plants of their Store data access, or they have no plant restriction (`backend/app/modules/accounts/routes/receivables.py:68`, `backend/app/modules/accounts/routes/receivables.py:74`, `backend/app/modules/accounts/routes/receivables.py:79`).

If the order is outside their Store plants the answer is 403 "This sales order belongs to a plant outside your Store data access (or has no plant set), so its customer's credit position is not shown to you. Ask an admin to widen your Store data access in Organization › Role & Permissions, or ask Finance for 'Finance › Outstanding › Credit Management › View'." Otherwise: 403 "You can see a customer's credit position only for the open sales order your dispatch is against, or for a release you asked for yourself. Open the dispatch from its sales order (the position then loads with sales_order_id), or ask Finance for 'Finance › Outstanding › Credit Management › View' if you need every customer." (`backend/app/modules/accounts/routes/receivables.py:81`, `backend/app/modules/accounts/routes/receivables.py:82`, `backend/app/modules/accounts/routes/receivables.py:86`, `backend/app/modules/accounts/routes/receivables.py:87`).

## 11. Approvals

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Credit release | `accounts.credit_release`: "Finance approver" then, above an excess of 2,500,000, "Director (large excess)" | Holders of Credit Management > Approve; a Director | `backend/app/modules/accounts/receivables_access.py:24`, `backend/app/modules/accounts/receivables_access.py:74` |
| Credit note | `accounts.credit_note`: "Credit note approver" | Holders of Credit Notes > Approve | `backend/app/modules/accounts/access.py:535`, `backend/app/modules/accounts/access.py:538` |
| Dispute resolution, collection notes, reminder letters | No approval | Write-off above the tolerance needs a Payments & Receipts approval right at the click | `backend/app/modules/accounts/services/disputes.py:172` |

## 12. Numbering

| Item | Format | Source |
|---|---|---|
| Credit release | `CR-<year>-<NNNN>`, a counter per calendar year in `accounts_number_series`, taken under a lock; a new year's counter starts from the highest number already issued | `backend/app/modules/accounts/services/credit.py:253`, `backend/app/modules/accounts/services/credit.py:260`, `backend/app/modules/accounts/services/credit.py:262`, `backend/app/modules/accounts/services/credit.py:274` |
| Reminder letter | `DUN-<year>-<NNNN>`, year of the run date; next number is the highest letter number of the year by text order plus one | `backend/app/modules/accounts/services/collections.py:264`, `backend/app/modules/accounts/services/collections.py:266`, `backend/app/modules/accounts/services/collections.py:268` |
| Dispute | `DSP-<year>-<NNNN>`, year of the raised-on date; highest by text order plus one | `backend/app/modules/accounts/services/disputes.py:54`, `backend/app/modules/accounts/services/disputes.py:55`, `backend/app/modules/accounts/services/disputes.py:58` |
| Credit note | Draft `DRAFT-<id>`; issued `CN/<financial year>/<NNNN>` | `backend/app/modules/accounts/services/notes.py:120`, `backend/app/modules/accounts/services/notes.py:147` |

## 13. Notifications

| Event or notification | Recipients | Channels by default | Source |
|---|---|---|---|
| Role event `credit_release_requested` "Credit block release requested" | Roles subscribed, holding Credit Management > Approve | Bell, Teams | `backend/app/core/events/accounts_b.py:20` |
| Role event `credit_release_decided` "Credit release decided" | Roles subscribed, holding Credit Management > View | Bell | `backend/app/core/events/accounts_b.py:52` |
| Role event `dispute_raised` "Customer dispute raised" | Roles subscribed, holding Disputes > View | Bell | `backend/app/core/events/accounts_b.py:57` |
| Role event `dispute_resolved` "Customer dispute resolved" | Same | Bell | `backend/app/core/events/accounts_b.py:62` |
| Role event `promise_broken` "Customer promise to pay broken" | Roles subscribed, holding Collections > View | Bell | `backend/app/core/events/accounts_b.py:84` |
| Direct `accounts_dispute_assigned` "Dispute assigned to you" | The dispute owner | Bell, Teams | `backend/app/core/events/direct_supply_finance.py:206` |
| Direct `collections_promise_broken` | The collector who logged the promise | Bell, Teams | `backend/app/core/events/direct_supply_finance.py:210` |
| Direct `collections_follow_up` | The collector who logged the note | Bell, Teams | `backend/app/core/events/direct_supply_finance.py:215` |
| Direct `credit_release_decision` "Your credit release was decided" | The requester | Bell | `backend/app/core/events/direct_supply_finance.py:223` |

Events fired in a job go out on bell and Teams only, never by email (`backend/app/core/events/accounts_b.py:8`). The full list for the module is in [finance-settings-and-access.md](finance-settings-and-access.md) and the [notification events](../../03-reference/notification-events.md) reference.

## 14. Settings used

Finance › Settings groups used here (defaults in code):

| Key | Label | Default | Range | Used by | Source |
|---|---|---|---|---|---|
| `credit_check_at_dispatch` | "Credit check at dispatch" | on | bool | Store dispatch | `backend/app/modules/accounts/settings.py:29`, `backend/app/modules/accounts/services/credit.py:245` |
| `credit_overdue_grace_days` | "Overdue grace (days)" | 0 | 0 to 365 | Credit block | `backend/app/modules/accounts/settings.py:33`, `backend/app/modules/accounts/services/credit.py:104` |
| `credit_release_validity_days` | "Credit release valid for (days)" | 7 | 1 to 90 | Release validity | `backend/app/modules/accounts/settings.py:36`, `backend/app/modules/accounts/services/credit.py:326` |
| `dunning_level1_days` | "Reminder level 1 after (days overdue)" | 7 | 1 to 365 | Dunning | `backend/app/modules/accounts/settings.py:38` |
| `dunning_level2_days` | "Reminder level 2 after (days overdue)" | 30 | 1 to 365 | Dunning | `backend/app/modules/accounts/settings.py:39` |
| `dunning_level3_days` | "Final notice (level 3) after (days overdue)" | 60 | 1 to 730 | Dunning | `backend/app/modules/accounts/settings.py:40` |
| `dunning_min_amount` | "Minimum overdue to remind (₹)" | 1000 | 0 and above | Dunning | `backend/app/modules/accounts/settings.py:43`, `backend/app/modules/accounts/services/collections.py:241` |
| `small_difference_tolerance` | "Small-difference tolerance (₹)" | 10 | 0 to 1000 | Dispute write-off | `backend/app/modules/accounts/settings.py:23`, `backend/app/modules/accounts/services/disputes.py:170` |

The settings group labels are "Credit management" and "Collections & dunning" (`backend/app/modules/accounts/settings.py:12`, `backend/app/modules/accounts/settings.py:13`). The Director threshold of the credit release (2,500,000) is a constant in code, not a setting (`backend/app/modules/accounts/receivables_access.py:27`). All settings, their editing and audit are in [finance-settings-and-access.md](finance-settings-and-access.md).

## 15. Links to other modules

| Reads from / writes to | What | Source |
|---|---|---|
| Sales invoices | Open amounts, due dates, `dunning_level` (written by the dunning run) | `backend/app/modules/accounts/services/collections.py:290` |
| CRM organizations | Customer name, credit limit, credit days, address, GSTIN | `backend/app/modules/accounts/services/credit.py:118`, `backend/app/modules/accounts/services/collections.py:327` |
| Sales (historic orders) | Open order value, dispatched quantities, order plants | `backend/app/modules/accounts/services/credit.py:56`, `backend/app/modules/accounts/routes/receivables.py:74` |
| Store | Dispatch issue calls the credit check; Store Issues viewers read the credit position | `backend/app/modules/store/routes/material_issues.py:488`, `backend/app/modules/accounts/routes/receivables.py:45` |
| Payments and allocations | Receipts settle invoices and promises; write-offs from disputes | `backend/app/modules/accounts/services/collections.py:93`, `backend/app/modules/accounts/services/disputes.py:176` |
| Quality | A dispute can carry the id of a customer complaint (not validated) | `backend/app/modules/accounts/models/collections.py:145` |
| SharePoint and the managed-document framework | Reminder letters as Word documents | `backend/app/modules/accounts/receivables_access.py:86`, `backend/app/modules/accounts/receivables_access.py:117` |
| Notifications, Teams | Reminders and decisions | `backend/app/modules/accounts/services/collections.py:387` |

## 16. Rules and limits

- Disputed amounts are never chased and never count as overdue for the credit hold, but they count in exposure (`backend/app/modules/accounts/services/disputes.py:6`, `backend/app/modules/accounts/services/credit.py:10`).
- The open disputes of one invoice cannot together exceed the amount due on it (`backend/app/modules/accounts/services/disputes.py:79`).
- Only a posted sales invoice can be disputed, receive a credit note or a collection (`backend/app/modules/accounts/services/disputes.py:93`, `backend/app/modules/accounts/services/notes.py:74`).
- Notes of one invoice cannot together exceed its taxable value (`backend/app/modules/accounts/services/notes.py:95`).
- A credit note's GST can be reduced only up to 30 November after the end of the invoice's financial year (`backend/app/modules/accounts/services/notes.py:24`).
- A dunning run cannot be dated in the future (`backend/app/modules/accounts/routes/receivables.py:310`).
- List limits: credit releases 300, disputes 500, letters 300, notes 200 and letters 50 per customer panel, credit notes 500 (`backend/app/modules/accounts/routes/receivables.py:182`, `backend/app/modules/accounts/routes/receivables.py:403`, `backend/app/modules/accounts/routes/receivables.py:328`, `backend/app/modules/accounts/routes/receivables.py:267`, `backend/app/modules/accounts/routes/receivables.py:270`, `backend/app/modules/accounts/routes/party_notes.py:89`).
- The three letter levels are fixed; there is no level above 3 (`backend/app/modules/accounts/services/collections.py:335`).

## 17. Not built or switched off

- No automatic sending of reminder letters: the dunning run only creates the letters; sending is outside the portal (`backend/app/modules/accounts/services/collections.py:272`). The cancel sheet says "Only cancel a letter that was not sent." (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:188`).
- No credit check at sales-order confirmation (section 6.4).
- No export or print route for the Outstanding, Collections, Disputes and Credit Management tabs, although their tab actions list Export or Print (`backend/app/core/permission_registry.py:276`, `backend/app/core/permission_registry.py:277`, `backend/app/core/permission_registry.py:278`, `backend/app/core/permission_registry.py:279`).
- No edit of a draft credit note.
- No data scope on collections, credit and disputes.
- No dunning by e-mail or by Teams to the customer.

### Code observations

1. Letter and dispute numbers (`DUN-` and `DSP-`) take the highest number by text order with no lock and no number series. A year past 9999 sorts `DUN-2026-10000` before `DUN-2026-9999` and would repeat a number; two simultaneous runs could issue the same number, which the unique index would then refuse. The credit release number uses a locked series and compares as a number (`backend/app/modules/accounts/services/collections.py:266`, `backend/app/modules/accounts/services/collections.py:267`, `backend/app/modules/accounts/services/disputes.py:56`, `backend/app/modules/accounts/services/credit.py:255`, `backend/app/modules/accounts/services/credit.py:256`, `backend/app/modules/accounts/models/collections.py:105`).
2. The broken-promise reminder reaches the collector only if the daily job is the first to see the promise as broken. Reading the worklist or a customer panel also settles promises, and settling is done once (`open` to `broken`); the job then finds no `open` promise and sends nothing. The role event and the Teams notice depend on that race (`backend/app/modules/accounts/services/collections.py:109`, `backend/app/modules/accounts/services/collections.py:113`, `backend/app/modules/accounts/services/collections.py:184`, `backend/app/modules/accounts/routes/receivables.py:264`, `backend/app/modules/accounts/services/collections.py:379`).
3. The follow-up reminder is sent only for notes whose follow-up date equals the day the job runs. A day the job misses is never made up (`backend/app/modules/accounts/services/collections.py:397`, `backend/app/modules/accounts/services/collections.py:398`).
4. `GET /accounts/collections/worklist` is a read that writes. It settles promises as of the `as_of` date and commits; a future `as_of` date passed to the API marks promises `kept` or `broken` against receipts up to that date, permanently. The screen never sends `as_of` (`backend/app/modules/accounts/routes/receivables.py:251`, `backend/app/modules/accounts/routes/receivables.py:253`, `backend/app/modules/accounts/routes/receivables.py:254`, `backend/app/modules/accounts/services/collections.py:106`, `backend/app/modules/accounts/services/collections.py:108`).
5. The `so_confirmation` checkpoint can be requested, approved and shown, but no sales-order confirmation calls the check. Only the Store dispatch enforces it, and Sales Orders are retired (`backend/app/modules/accounts/services/credit.py:171`, `backend/app/modules/store/routes/material_issues.py:488`, `backend/app/modules/accounts/routes/sales_billing.py:5`).
6. Resolving a dispute by credit note links the note but does not compare the note's amount with the disputed amount, and a `pending` credit note is accepted, so a dispute can be closed before the note is posted or approved (`backend/app/modules/accounts/services/disputes.py:159`, `backend/app/modules/accounts/services/disputes.py:162`, `backend/app/modules/accounts/services/disputes.py:164`).
7. The dunning minimum amount is tested against the customer's total undisputed overdue, including invoices whose level does not rise, not against the amount being raised (`backend/app/modules/accounts/services/collections.py:252`, `backend/app/modules/accounts/services/collections.py:254`, `backend/app/modules/accounts/services/collections.py:255`).
8. The credit note GST rate is not checked against the active rates (`allowed_rates=None`), while invoices are (`backend/app/modules/accounts/services/notes.py:87`, `backend/app/modules/accounts/service.py:1013`).
9. A dispute can be moved from `under_review` back to `open` through the API, but the screen offers only "Under review" (`backend/app/modules/accounts/services/disputes.py:137`, `frontend/src/app/dashboard/finance/outstanding/disputes/page.tsx:114`).
10. `AccountsDispute.customer_complaint_id` has no foreign key and no validation (`backend/app/modules/accounts/models/collections.py:145`).
11. The Collections page empties the Reminder letters section for a role without the Dunning feature, and the API returns no letters for that role, while the worklist still shows the "Level" of each customer (`frontend/src/app/dashboard/finance/outstanding/collections/page.tsx:128`, `backend/app/modules/accounts/routes/receivables.py:270`, `backend/app/modules/accounts/routes/receivables.py:271`).
12. The credit overview computes the full exposure customer by customer (one set of queries per customer) (`backend/app/modules/accounts/routes/receivables.py:149`, `backend/app/modules/accounts/routes/receivables.py:150`).

## Open questions

- Which roles in production hold Credit Management > Approve, and is a Director flagged for the large-excess stage? Only the code defaults were read (`backend/app/modules/accounts/receivables_access.py:75`, `backend/app/modules/accounts/receivables_access.py:76`).
- Are the live values of `credit_check_at_dispatch`, the dunning day counts and the minimum amount the code defaults? The settings table was not read.
- Are reminder letters sent to customers by hand after the run, and is the cancel feature used when a letter is not sent? The code has no sending step.
- Should the credit check also apply when a sales order is confirmed? Sales Orders are retired in code, so the checkpoint has no caller.
- Should collections, disputes and credit releases follow the Finance data scope? Today any holder of the tab sees all rows.
