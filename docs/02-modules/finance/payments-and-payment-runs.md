---
doc_id: ERP-MOD-FIN-007
title: Finance - Vendor payments, payment runs, advances and MSME dues
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Accounts payable team, finance approvers, Directors, treasury, auditors, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, backend/app/modules/accounts/routes/payments.py, backend/app/modules/accounts/routes/payment_proposals.py, backend/app/modules/accounts/routes/msme.py, backend/app/modules/accounts/services/vouchers.py, backend/app/modules/accounts/services/payment_runs.py, backend/app/modules/accounts/services/msme.py, backend/app/modules/accounts/services/outstanding.py, backend/app/modules/accounts/services/proof.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/access.py, backend/app/modules/accounts/approval_mail_lines.py, backend/app/modules/accounts/models/payment_transaction.py, backend/app/modules/accounts/models/payment_proposal.py, backend/app/modules/accounts/models/settlement_adjustment.py, backend/app/modules/accounts/models/vendor.py, backend/app/modules/accounts/schemas/payment.py, backend/app/modules/accounts/schemas/payment_proposal.py, backend/app/modules/accounts/settings.py, backend/app/core/features/accounts.py, backend/app/core/features/accounts_b.py, backend/app/core/events/accounts.py, backend/app/modules/organization/services/approval_engine.py, frontend/src/app/dashboard/finance/payments/page.tsx, frontend/src/app/dashboard/finance/payments/runs/page.tsx, frontend/src/app/dashboard/finance/payments/advances/page.tsx, frontend/src/app/dashboard/finance/outstanding/msme/page.tsx, frontend/src/lib/financePaymentsApi.ts, frontend/src/components/finance/OutstandingSubNav.tsx, backend/app/modules/hr/routes/expense_posting.py, backend/app/modules/hr/services/expense_posting.py, frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx, frontend/src/components/finance/OldHrClaimSheet.tsx
---

# Finance - Vendor payments, payment runs, advances and MSME dues

This document covers how Finance pays vendors: the payment voucher for a vendor (and the expense voucher that shares its screen), the approval that holds every vendor payment, the posting entries, bill-wise allocation, cancelling a voucher, vendor advances and their adjustment, standalone write-offs and deductions on the vendor side, payment runs (proposal, approval, execution, bank file), the per-bill payment block, and the MSME dues alerts with the 43B(h) statement.

The same voucher model also records customer receipts, other receipts and contra transfers. Those customer-side and bank-side uses are described only where they share code with the vendor flow; the full description belongs to [receivables-and-collections.md](receivables-and-collections.md) and [banking-and-reconciliation.md](banking-and-reconciliation.md). The vendor master and its bank-detail control are in [vendors-and-vendor-documents.md](vendors-and-vendor-documents.md). The bill that a payment settles is in [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md). The ledger roles, voucher numbering and period locks are in [general-ledger-and-accounts.md](general-ledger-and-accounts.md), [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) and [period-close-and-fiscal.md](period-close-and-fiscal.md). Foreign-currency settlement is in [foreign-exchange.md](foreign-exchange.md). The Finance settings screen is in [finance-settings-and-access.md](finance-settings-and-access.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

Payment is the last step of the purchase flow in Finance. Procurement orders, the store receives, Finance books the bill, and the payment settles the bill and moves money out of a bank or cash account. Every vendor payment is held for approval by a Finance approver and then a Director before the books or the bank are touched (`backend/app/modules/accounts/routes/payments.py:272`, `backend/app/modules/accounts/access.py:618`).

Two routes lead to a vendor payment:

| Route | Use | Source |
|---|---|---|
| Payments & Receipts > New voucher (type "Vendor payment (PV)") | One vendor, bills ticked by hand | `frontend/src/app/dashboard/finance/payments/page.tsx:81` |
| Payment runs | Many bills of many vendors picked by due date, approved once, paid as one voucher per vendor, with a bank upload file | `frontend/src/app/dashboard/finance/payments/runs/page.tsx:3` |

A bill is paid, part-paid or still open; the settlement status of the bill (`pending`, `partial`, `paid`) is derived from the amounts settled against it by payments, advances, debit notes and deductions (`backend/app/modules/accounts/services/vouchers.py:534`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Payments & Receipts | `/dashboard/finance/payments` | Voucher list (tabs All, Vendor Payments, Customer Receipts, Expense Payments, Other Receipts, Contra), new voucher form, allocate, cancel | `frontend/src/app/dashboard/finance/payments/page.tsx:46`, `frontend/src/app/dashboard/finance/payments/page.tsx:850` |
| Payment runs | `/dashboard/finance/payments/runs` | Build, review, send for approval, execute (Pay now), download bank file, cancel | `frontend/src/app/dashboard/finance/payments/runs/page.tsx:62` |
| Advances & write-offs | `/dashboard/finance/payments/advances` | Open advances with Adjust; standalone write-offs | `frontend/src/app/dashboard/finance/payments/advances/page.tsx:45` |
| Old HR claims | `/dashboard/finance/payments/old-hr-claims` | Expense claims approved in HR before claim entry was removed: post to the books and pay (section 2.3) | `frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx:26` |
| MSME Dues | `/dashboard/finance/outstanding/msme` | MSME bills against the pay-by date; section 43B(h) statement | `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:30` |

The header of the Payments page has three secondary buttons, "Payment runs" (needs View on `payment_runs`), "Advances & write-offs" (needs the feature `payments.advances` view) and "Old HR claims" (needs View on `payments`), and the primary button "+ New voucher" (needs Create on `payments`) (`frontend/src/app/dashboard/finance/payments/page.tsx:854`, `frontend/src/app/dashboard/finance/payments/page.tsx:855`, `frontend/src/app/dashboard/finance/payments/page.tsx:857`). The Payments navigation tab covers the two tabs `payments` and `payment_runs` (`frontend/src/components/finance/FinanceNav.tsx:21`). The MSME page is a pill of the Outstanding sub-navigation, shown with the feature `outstanding.msme_dues` (`frontend/src/components/finance/OutstandingSubNav.tsx:16`). The old "Back" button on the runs and advances pages returns to the Payments page (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:182`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:182`).

### 2.1 Payments & Receipts list

- Heading "Payments & Receipts" with the sub-title "Vendor payments, customer receipts, expense payments, other receipts and contra transfers — settled bill-wise against open invoices." (`frontend/src/app/dashboard/finance/payments/page.tsx:851`, `frontend/src/app/dashboard/finance/payments/page.tsx:852`).
- Tabs All, Vendor Payments, Customer Receipts, Expense Payments, Other Receipts, Contra; date filters From (default start of the financial year) and To (default today); a Status filter with Posted, Waiting approval, Rejected, Cancelled (`frontend/src/app/dashboard/finance/payments/page.tsx:46`, `frontend/src/app/dashboard/finance/payments/page.tsx:133`, `frontend/src/app/dashboard/finance/payments/page.tsx:134`, `frontend/src/app/dashboard/finance/payments/page.tsx:871`).
- Columns: (expand arrow), Number, Date, Type, Party / ledgers, Bank / cash, Mode / ref, Amount (₹), Unallocated (₹), Bank reco, Status, actions. A role can hide Type, Party / ledgers, Bank / cash, Mode / ref and Bank reco (`frontend/src/app/dashboard/finance/payments/page.tsx:883`, `frontend/src/app/dashboard/finance/payments/page.tsx:885`, `backend/app/core/features/accounts.py:189`).
- The Status cell shows the status pill, a line "Advance · <PO number>" for an advance, and the approval stage while waiting (`frontend/src/app/dashboard/finance/payments/page.tsx:923`, `frontend/src/app/dashboard/finance/payments/page.tsx:924`, `frontend/src/app/dashboard/finance/payments/page.tsx:925`). On this list, and in the "Advance against" row of the payment detail, the PO number shown is the portal number (`PO-[YEAR]-[NNNN]`) even when the Tally PO is uploaded, although the payment response carries the Tally number as `purchase_order_tally_number` (`frontend/src/app/dashboard/finance/payments/page.tsx:925`, `frontend/src/app/dashboard/finance/payments/page.tsx:1015`, `backend/app/modules/accounts/routes/payments.py:130`, `backend/app/modules/accounts/routes/payments.py:131`). The Advances page shows the Tally number first with the portal number small beside it (`frontend/src/app/dashboard/finance/payments/advances/page.tsx:211`). verify: whether the payments list and detail should show the Tally number too (owner's rule: Tally number first on every screen).
- Row actions: "Allocate" (posted vendor or customer voucher with an unallocated amount, and the feature `payments.allocation` edit) and "Cancel" (posted voucher, feature `payments.cancellation` cancel). A voucher already reconciled with the bank statement shows the text "Reconciled" instead, with the hover text "This voucher has been matched to the bank statement, so it really went through the bank — record a reverse voucher instead of cancelling." (`frontend/src/app/dashboard/finance/payments/page.tsx:902`, `frontend/src/app/dashboard/finance/payments/page.tsx:929`, `frontend/src/app/dashboard/finance/payments/page.tsx:930`, `frontend/src/app/dashboard/finance/payments/page.tsx:932`, `frontend/src/app/dashboard/finance/payments/page.tsx:933`).
- Empty text: "No vouchers in this period." (`frontend/src/app/dashboard/finance/payments/page.tsx:898`).
- A pending voucher expands to an approval panel (entity type `accounts_payment`) and shows the note "Bills are settled when the payment is approved and posted." (`frontend/src/app/dashboard/finance/payments/page.tsx:942`, `frontend/src/app/dashboard/finance/payments/page.tsx:944`, `frontend/src/app/dashboard/finance/payments/page.tsx:1057`).
- The detail shows the narration, cheque, reference, cleared date, advance link, recorded by, approved by, rejection reason, ledger lines, deductions, the bills settled (with "Remove" for an allocation) and the supporting documents (`frontend/src/app/dashboard/finance/payments/page.tsx:1009`, `frontend/src/app/dashboard/finance/payments/page.tsx:1014`, `frontend/src/app/dashboard/finance/payments/page.tsx:1019`, `frontend/src/app/dashboard/finance/payments/page.tsx:1061`, `frontend/src/app/dashboard/finance/payments/page.tsx:1073`).
- A voucher that is waiting for approval carries a draft number (`DRAFT-` and twelve characters) until it is posted and numbered (`backend/app/modules/accounts/service.py:47`, `backend/app/modules/accounts/services/vouchers.py:300`).

### 2.2 New voucher form (vendor and expense)

The form opens in place of the list ("← Back" returns) with the title "New voucher" and the footer buttons "Clear", "Cancel" and "Record & send for approval" (vendor) or "Post voucher" (other types) (`frontend/src/app/dashboard/finance/payments/page.tsx:506`, `frontend/src/app/dashboard/finance/payments/page.tsx:510`, `frontend/src/app/dashboard/finance/payments/page.tsx:511`, `frontend/src/app/dashboard/finance/payments/page.tsx:513`). Typed data survives a refresh as a form draft (not when opened with a preset vendor) (`frontend/src/app/dashboard/finance/payments/page.tsx:189`). Opening the page with a signed vendor reference (from a bill's "Pay" link or from Outstanding) pre-fills the vendor and loads its open bills (`frontend/src/app/dashboard/finance/payments/page.tsx:150`, `frontend/src/app/dashboard/finance/payments/page.tsx:244`).

| Section | Fields | Source |
|---|---|---|
| Voucher | Voucher type, Vendor (vendors that are not blocked), Date (default today), Amount (₹), currency fields | `frontend/src/app/dashboard/finance/payments/page.tsx:544`, `frontend/src/app/dashboard/finance/payments/page.tsx:277` |
| Bank & mode | "Paid from (bank/cash)" with the book balance, Mode (Cheque, NEFT, RTGS, IMPS, UPI, Cash, Demand Draft), Cheque no. (required for cheque), Cheque date, "UTR / reference" (or "Reference" for cheque) | `frontend/src/app/dashboard/finance/payments/page.tsx:572`, `frontend/src/app/dashboard/finance/payments/page.tsx:586`, `frontend/src/app/dashboard/finance/payments/page.tsx:603` |
| Advance (down payment) | Checkbox "This is an advance (down payment) paid against a purchase order", Purchase order or "— on account (no order) —" (each order labelled with the Tally number first and the portal number in brackets when it has a Tally number, then its status, for example "1234 (PO-2026-0015) (issued)"), Reason (if on account) | `frontend/src/app/dashboard/finance/payments/page.tsx:290`, `frontend/src/app/dashboard/finance/payments/page.tsx:619`, `frontend/src/app/dashboard/finance/payments/page.tsx:625`, `frontend/src/app/dashboard/finance/payments/page.tsx:631` |
| Narration | Free text | `frontend/src/app/dashboard/finance/payments/page.tsx:648` |
| Supporting documents | File picker. Required when the Finance setting makes it compulsory | `frontend/src/app/dashboard/finance/payments/page.tsx:653` |
| Summary | Voucher amount, Allocated to bills, Deductions, On account (advance) | `frontend/src/app/dashboard/finance/payments/page.tsx:660` |
| Open bills | Bill no., Date, Due, Overdue days, Bill total, Due amount, Settle amount, "Pay in full"; a link "Auto-settle oldest first" | `frontend/src/app/dashboard/finance/payments/page.tsx:682`, `frontend/src/app/dashboard/finance/payments/page.tsx:687`, `frontend/src/app/dashboard/finance/payments/page.tsx:707` |
| Deductions made from the vendor | Per row: Bill, Reason, Amount (₹), Ledger (optional), Remarks | `frontend/src/app/dashboard/finance/payments/page.tsx:721`, `frontend/src/app/dashboard/finance/payments/page.tsx:734` |
| Expense ledgers (debit) | Per row: Ledger, Amount (₹), Cost centre, Internal order, Remarks | `frontend/src/app/dashboard/finance/payments/page.tsx:786`, `frontend/src/app/dashboard/finance/payments/page.tsx:791` |

Banners on the form: for a vendor payment, "A vendor payment is recorded now but posted only after a Finance approver and then a Director approve it (maker-checker) — until then nothing leaves the books and the bills stay due. Paying many bills at once? Use a Payment run."; for an expense payment, "Bills that carry GST should be booked as a direct purchase invoice (Finance > Purchase) and then paid as a vendor payment — an expense payment posts the gross amount to the expense ledger, so the GST input credit would be lost." (`frontend/src/app/dashboard/finance/payments/page.tsx:533`, `frontend/src/app/dashboard/finance/payments/page.tsx:535`, `frontend/src/app/dashboard/finance/payments/page.tsx:524`, `frontend/src/app/dashboard/finance/payments/page.tsx:526`).

Browser-side checks before sending (exact texts, vendor and expense relevant) (`frontend/src/app/dashboard/finance/payments/page.tsx:361`, `frontend/src/app/dashboard/finance/payments/page.tsx:362`, `frontend/src/app/dashboard/finance/payments/page.tsx:363`, `frontend/src/app/dashboard/finance/payments/page.tsx:364`):

- "Pick the paying bank/cash account." (the word "paying" for vendor and expense; "receiving" for receipts)
- "Enter an amount greater than zero."
- "Pick the vendor being paid."
- "Link the advance to the purchase order it is for, or give the reason it is on account."
- "Pick the bill each deduction was made against."
- "<bill>: deduction amount must be greater than zero."
- "<bill> has <due> due but cash + deductions come to <total>."
- "Pick the ledger for an "Other" deduction."
- "Settled amounts add up to <x> but the voucher is only <y> — reduce the settlements or raise the amount."
- "<bill>: settle amount can't be negative." and "<bill> has only <due> due — can't settle <v>."
- "Pick a ledger on every line (or remove the empty line)." and "The ledger lines add up to <x> but the voucher amount is <y> — they must match."
- "Enter the cheque number for a cheque payment."
- "Attach a supporting document (bill, bank advice or UTR screenshot) — Finance › Settings makes it compulsory for every voucher." (or "for vouchers above <amount>")

After a vendor payment is saved the dialog reads "Sent for approval": "<type> for <amount> has been recorded and is waiting for approval (<stage>). It is posted — and the bills settled — only once the Finance approver and then a Director approve it." (`frontend/src/app/dashboard/finance/payments/page.tsx:447`).

The payments tab visibility entry `accounts:payments` lets a role narrow the voucher types and the payment modes it may pick, hide the sections Advance, Narration and Summary (the sections Voucher, Bank & mode and Supporting documents are locked), and hide list columns. The server refuses a type or mode that is not allowed (`backend/app/core/features/accounts.py:170`, `backend/app/core/features/accounts.py:174`, `backend/app/core/features/accounts.py:183`, `backend/app/modules/accounts/routes/payments.py:316`, `backend/app/modules/accounts/routes/payments.py:317`). Payment runs and payments made from other screens follow their own rules (`backend/app/core/features/accounts.py:187`).

### 2.3 Old HR claims

Expense claims that were approved in HR before claim entry was removed are settled here; no new claim can be raised (`frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx:3`). The Finance side is served by routes registered without the HR module gate (`backend/app/modules/hr/routes/expense_posting.py:8`).

- Page: heading "Old HR claims", sub-title "Expense claims that were approved in HR before claims were removed. Post them to the books and pay them here. New claims can no longer be raised.", a "← Back" button to Payments & Receipts, and two tabs, "Waiting for payment" and "Paid in the last 90 days". Columns: Claim no., Employee, Title, Claim date, Amount (₹), Journal ("Not posted" or "Posting failed" pill until posted), Payment (or Voucher on the paid tab), and a "Pay" (needs Create on `payments`) or "View" link; a row click opens the claim popup (`frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx:65`, `frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx:20`, `frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx:74`, `frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx:88`).
- The page needs View on `payments`; without it the text "Old HR claims needs 'View' on Finance & Accounting › Payments & Receipts — ask an admin to add it to one of your roles in Organization › Role & Permissions." is shown (`frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx:30`, `frontend/src/app/dashboard/finance/payments/old-hr-claims/page.tsx:51`).
- Popup (`frontend/src/components/finance/OldHrClaimSheet.tsx:1`): claim details, the approval journal and payment voucher numbers, and the reason a posting failed. "Post to books" (needs Create on `journal_vouchers`) posts Dr expense ledger per category / Cr Employee reimbursements payable. "Pay this claim" (needs Create on `payments`, only for a claim still waiting) asks for the bank or cash account, mode (NEFT, RTGS, IMPS, UPI, CHEQUE, CASH), paid-on date and an optional bank reference, with the button "Record payment" (`frontend/src/components/finance/OldHrClaimSheet.tsx:31`, `frontend/src/components/finance/OldHrClaimSheet.tsx:93`, `frontend/src/components/finance/OldHrClaimSheet.tsx:98`).
- Routes under `/accounts/hr-claims`: `GET` (status `approved` or `paid`; `paid` keeps the last 90 days by default; ordered by claim number; at most 500 rows) needs View on `payments`; `GET /{id}`; `POST /{id}/post` needs Create on `journal_vouchers`; `POST /{id}/pay` needs Create on `payments` (`backend/app/modules/hr/routes/expense_posting.py:28`, `backend/app/modules/hr/routes/expense_posting.py:62`, `backend/app/modules/hr/routes/expense_posting.py:78`, `backend/app/modules/hr/routes/expense_posting.py:86`, `backend/app/modules/hr/routes/expense_posting.py:102`). A status other than the two gives 400 "Status must be 'approved' (waiting for payment) or 'paid'.".
- Posting and paying: the payment creates a voucher of type `expense` through the ordinary voucher function, debiting the ledger of the role `employee_reimbursement_payable` and crediting the chosen bank or cash account; if the claim was never posted, paying posts it first on the payment date. Refusals: "You can't pay your own expense claim. Another Finance user has to record the payment." and "Payment date <date> is before the claim was submitted (<date>). Enter the actual payment date." (`backend/app/modules/hr/services/expense_posting.py:95`, `backend/app/modules/hr/services/expense_posting.py:103`, `backend/app/modules/hr/services/expense_posting.py:105`, `backend/app/modules/hr/services/expense_posting.py:111`). A successful payment writes the audit entry "Expense claim <no> paid by voucher <number>" and sends the employee the notification "Expense claim paid" (`backend/app/modules/hr/routes/expense_posting.py:111`, `backend/app/modules/hr/routes/expense_posting.py:113`).
- The own-claim refusal applies to everyone; there is no admin exemption in this function (see "Code observations").

## 3. Data model

### 3.1 `payment_transactions` (the voucher)

| Group | Fields | Source |
|---|---|---|
| Number, type, mode | `payment_number` (unique), `payment_type`, `payment_mode`, `payment_date`, `amount` | `backend/app/modules/accounts/models/payment_transaction.py:50` |
| Accounts | `bank_account_id` (money leaves a payment's account), `counter_bank_account_id` (contra only) | `backend/app/modules/accounts/models/payment_transaction.py:57`, `backend/app/modules/accounts/models/payment_transaction.py:59` |
| Party | `vendor_id`, `customer_id`; legacy `vendor_invoice_id` and `ar_transaction_id`, still set when the voucher settles exactly one invoice for the full amount | `backend/app/modules/accounts/models/payment_transaction.py:60`, `backend/app/modules/accounts/models/payment_transaction.py:64`, `backend/app/modules/accounts/services/vouchers.py:619` |
| Instrument | `cheque_number`, `cheque_date`, `reference_no` (the bank's UTR), `narration` | `backend/app/modules/accounts/models/payment_transaction.py:66` |
| Settlement | `unallocated_amount`, `status`, `journal_entry_id`, `created_by_id`, `approved_by_id`, `rejection_reason` | `backend/app/modules/accounts/models/payment_transaction.py:71`, `backend/app/modules/accounts/models/payment_transaction.py:90` |
| Advance | `is_advance`, `sales_order_id`, `billing_line_id`, `purchase_order_id`, `advance_reason` | `backend/app/modules/accounts/models/payment_transaction.py:80` |
| Held voucher | `pending_allocations` (JSON list of `{target_type, target_id, amount}` kept until approval posts the voucher) | `backend/app/modules/accounts/models/payment_transaction.py:87` |
| Run link | `payment_proposal_id` | `backend/app/modules/accounts/models/payment_transaction.py:89` |
| Foreign currency | `currency`, `exchange_rate`, `amount_fc` | `backend/app/modules/accounts/models/payment_transaction.py:96` |
| Bank reconciliation | `reconciliation_status`, `bank_reconciliation_id`, `cleared_date`, and the counter pair for the receiving side of a contra | `backend/app/modules/accounts/models/payment_transaction.py:102`, `backend/app/modules/accounts/models/payment_transaction.py:106` |

Coded values: payment types `vendor`, `customer`, `expense`, `other_receipt`, `contra`, `employee` (legacy, reserved); modes `cheque`, `neft`, `rtgs`, `imps`, `upi`, `cash`, `dd`; statuses `pending_approval`, `posted`, `rejected`, `cancelled` (`backend/app/modules/accounts/models/payment_transaction.py:17`, `backend/app/modules/accounts/models/payment_transaction.py:18`, `backend/app/modules/accounts/models/payment_transaction.py:23`). The legacy type `employee` is refused when a voucher is created: "Unknown voucher type '<type>'." (`backend/app/modules/accounts/services/vouchers.py:228`, `backend/app/modules/accounts/services/vouchers.py:229`).

Other tables of the voucher: `payment_lines` (the ledger split of an expense or other receipt: ledger, cost centre, internal order, amount, remarks) and `payment_allocations` (a source set off against a target invoice) (`backend/app/modules/accounts/models/payment_transaction.py:115`, `backend/app/modules/accounts/models/payment_transaction.py:132`).

### 3.2 `payment_allocations`

| Field | Notes | Source |
|---|---|---|
| `source_type` | `payment`, `party_note`, `adjustment`, `advance`, `journal` | `backend/app/modules/accounts/models/payment_transaction.py:33` |
| `source_id`, `target_type`, `target_id` | The target is a `vendor_invoice` (or `ar_transaction` on the customer side) | `backend/app/modules/accounts/models/payment_transaction.py:32`, `backend/app/modules/accounts/models/payment_transaction.py:142` |
| `amount`, `allocation_date`, `created_by_id` | INR amount settled | `backend/app/modules/accounts/models/payment_transaction.py:145` |
| `journal_entry_id` | Only for `advance` allocations: the clearing journal, reversed when the allocation goes | `backend/app/modules/accounts/models/payment_transaction.py:150` |
| `source_amount`, `amount_fc`, `fx_difference`, `fx_journal_entry_id` | Foreign-currency settlement only | `backend/app/modules/accounts/models/payment_transaction.py:156` |

The sum of a bill's allocations is the amount paid; the sum of a voucher's allocations is what it no longer has unallocated (`backend/app/modules/accounts/models/payment_transaction.py:133`).

### 3.3 `accounts_settlement_adjustments` (deductions and write-offs)

| Field | Notes | Source |
|---|---|---|
| `payment_transaction_id` | Set when the deduction belongs to a voucher; empty for a standalone write-off | `backend/app/modules/accounts/models/settlement_adjustment.py:39` |
| `journal_entry_id` | The write-off's own journal (standalone); a voucher deduction shares the voucher's journal | `backend/app/modules/accounts/models/settlement_adjustment.py:40` |
| `target_type`, `target_id`, `reason`, `gl_account_id`, `cost_center_id`, `amount`, `adjustment_date`, `remarks` | One deduction settles part of one invoice | `backend/app/modules/accounts/models/settlement_adjustment.py:41` |
| `status` | `pending`, `posted`, `cancelled` | `backend/app/modules/accounts/models/settlement_adjustment.py:23` |

Reasons and labels (`ADJUSTMENT_REASONS`): `ld_deduction` "Liquidated damages (LD)", `penalty` "Penalty", `bank_charges` "Bank charges", `short_payment` "Short payment written off", `rounding` "Rounding / small difference", `cash_discount` "Cash (early-payment) discount", `other` "Other (pick the ledger)" (`backend/app/modules/accounts/models/settlement_adjustment.py:14`). There is no reason for withholding tax (TDS); see "Code observations".

### 3.4 `accounts_payment_proposals` and `accounts_payment_proposal_lines` (a payment run)

| Table | Fields | Source |
|---|---|---|
| Run | `proposal_number` (unique), `run_date`, `pay_by_date`, `bank_account_id`, `payment_mode` (default `neft`), `status` (default `draft`), `total_amount`, `notes`, `created_by_id`, `approved_by_id`, `executed_by_id`, `executed_at`, `rejection_reason` | `backend/app/modules/accounts/models/payment_proposal.py:25` |
| Line | `vendor_id`, `vendor_invoice_id`, `due_date`, `amount_due`, `credit_amount` (debit notes and advances set off), `discount_amount` (early-payment discount), `amount` (cash to pay), `excluded`, `exclusion_reason`, `payment_transaction_id` | `backend/app/modules/accounts/models/payment_proposal.py:54` |
| Frozen bank copy | `beneficiary_name`, `beneficiary_account`, `beneficiary_ifsc`, `beneficiary_bank`, `bank_snapshot_at`, filled at submit; the bank file is written from these | `backend/app/modules/accounts/models/payment_proposal.py:65` |

Run statuses: `draft`, `submitted`, `approved`, `executed`, `rejected`, `cancelled` (`backend/app/modules/accounts/models/payment_proposal.py:15`).

## 4. Recording a vendor payment

`POST /accounts/payments` (`create_voucher_route`) needs Create on `payments` (`backend/app/modules/accounts/routes/payments.py:310`, `backend/app/modules/accounts/routes/payments.py:311`). Steps:

| Step | Rule | Message | Source |
|---|---|---|---|
| 1 | Voucher type and mode must be allowed by the user's role visibility | Message of the visibility check | `backend/app/modules/accounts/routes/payments.py:316`, `backend/app/modules/accounts/routes/payments.py:317` |
| 2 | Vendor payment: the person who recorded any bill being settled (allocations and deductions) cannot pay it | "You recorded invoice '<number>', so you can't pay it yourself — another finance user must do that." (HTTP 403) | `backend/app/modules/accounts/routes/payments.py:318`, `backend/app/modules/accounts/routes/payments.py:301`, `backend/app/modules/accounts/routes/payments.py:307` |
| 3 | Staged supporting files must still belong to the user | "One of the files attached to this voucher is no longer waiting to be saved (removed, or already used on another voucher). Remove it from the Supporting documents list, upload it again and save." | `backend/app/modules/accounts/routes/payments.py:321`, `backend/app/modules/accounts/services/proof.py:80` |
| 4 | A file is required when the Finance setting says so | "Attach a supporting document (bill, bank advice or UTR screenshot) before saving this voucher — every voucher needs one (Finance › Settings › Supporting documents)." (or "vouchers above <amount> need one") | `backend/app/modules/accounts/routes/payments.py:322`, `backend/app/modules/accounts/routes/payments.py:324` |
| 5 | `create_voucher` validates and stores the voucher as `pending_approval` (section 4.1) | see below | `backend/app/modules/accounts/routes/payments.py:329` |
| 6 | The staged files are attached to the new voucher | none | `backend/app/modules/accounts/routes/payments.py:342` |
| 7 | `_needs_approval`: a vendor payment always waits ("every vendor payment is approved before money leaves the bank"); it is submitted to the approval engine with its title, amount and context | none | `backend/app/modules/accounts/routes/payments.py:272`, `backend/app/modules/accounts/routes/payments.py:344`, `backend/app/modules/accounts/routes/payments.py:346` |
| 8 | Audit entry `submitted`: "<user> recorded a payment of <amount> and sent it for approval (<reason>)." | none | `backend/app/modules/accounts/routes/payments.py:350`, `backend/app/modules/accounts/routes/payments.py:351` |

The proof rule applies to vendor, customer, expense and other-receipt vouchers (not contra). With `proof_required_payment` on, a voucher whose amount is above `proof_required_payment_above` needs a file (`backend/app/modules/accounts/services/proof.py:18`, `backend/app/modules/accounts/services/proof.py:61`, `backend/app/modules/accounts/services/proof.py:64`).

The approval title is "Payment to <vendor> — <amount>" or "Advance to <vendor> — <amount>" (for an expense voucher, "Expense payment — <amount>"); the context sent is the voucher type, whether it is an advance, and the write-off amount excluding bank charges (`backend/app/modules/accounts/routes/payments.py:291`, `backend/app/modules/accounts/routes/payments.py:292`, `backend/app/modules/accounts/routes/payments.py:296`).

There is also a legacy single-bill route, `POST /accounts/payments/pay-invoice`, with a smaller body (invoice id, bank account, amount, mode, date, cheque fields). It records a vendor payment held for approval, with the same maker check. It refuses a bill that is not posted ("Only a posted invoice can be paid (invoice '<number>' is <status>).") and an amount above the due amount ("Payment amount (<x>) exceeds the amount due (<y>)."). The API client has a method for it but no screen calls it (`backend/app/modules/accounts/routes/payments.py:359`, `backend/app/modules/accounts/routes/payments.py:367`, `backend/app/modules/accounts/routes/payments.py:369`, `backend/app/modules/accounts/routes/payments.py:371`, `frontend/src/lib/api.ts:3053`).

### 4.1 What `create_voucher` checks

`create_voucher` runs the same rules for every voucher type; those that concern vendor and expense vouchers are listed (`backend/app/modules/accounts/services/vouchers.py:208`).

| Rule | Message | Source |
|---|---|---|
| Unknown mode | "Unknown payment mode '<mode>' — use one of: cheque, neft, rtgs, imps, upi, cash, dd." | `backend/app/modules/accounts/services/vouchers.py:230`, `backend/app/modules/accounts/services/vouchers.py:231` |
| Amount rounded to 2 decimals; must be a finite number above zero | "Amount must be a finite number greater than zero." | `backend/app/modules/accounts/services/vouchers.py:232`, `backend/app/modules/accounts/services/vouchers.py:238`, `backend/app/modules/accounts/services/vouchers.py:239` |
| Cheque needs its number | "Enter the cheque number for a cheque payment." | `backend/app/modules/accounts/services/vouchers.py:240`, `backend/app/modules/accounts/services/vouchers.py:241` |
| Bank or cash account must be picked, exist, be `active` and have a ledger linked | "Pick the paying bank/cash account." / "The paying bank/cash account was not found." / "'<bank>' is <status> — only an active bank/cash account can be used." / "'<bank>' has no GL ledger linked — set one under Finance > Masters > Bank & Cash Accounts first." | `backend/app/modules/accounts/services/vouchers.py:40`, `backend/app/modules/accounts/services/vouchers.py:42`, `backend/app/modules/accounts/services/vouchers.py:44`, `backend/app/modules/accounts/services/vouchers.py:47`, `backend/app/modules/accounts/services/vouchers.py:49` |
| A cash account takes only the mode `cash`, and the mode `cash` needs a cash account | "'<bank>' is a cash account — the mode must be 'cash'." / "Cash mode needs a cash account — pick the cash box the money moves through (bank deposits/withdrawals are contra vouchers)." | `backend/app/modules/accounts/services/vouchers.py:244`, `backend/app/modules/accounts/services/vouchers.py:245`, `backend/app/modules/accounts/services/vouchers.py:246`, `backend/app/modules/accounts/services/vouchers.py:247` |
| Vendor must be picked and exist | "Pick the vendor being paid." | `backend/app/modules/accounts/services/vouchers.py:254`, `backend/app/modules/accounts/services/vouchers.py:256` |
| Vendor must not be blocked | "Vendor '<name>' is blocked — payments to it are stopped. Unblock it under Finance > Masters > Vendors first." | `backend/app/modules/accounts/services/vouchers.py:257`, `backend/app/modules/accounts/services/vouchers.py:258` |
| Advance cannot settle bills at the same time | "An advance doesn't settle bills when it is received/paid — record it on its own, then adjust it against the invoice later (Allocate on the voucher)." | `backend/app/modules/accounts/services/vouchers.py:264`, `backend/app/modules/accounts/services/vouchers.py:266` |
| Cash settled across the bills cannot exceed the voucher amount | "The bills settled in cash add up to <x> but the voucher amount is only <y> — reduce the settled amounts, or enter the shortfall as a deduction." | `backend/app/modules/accounts/services/vouchers.py:272`, `backend/app/modules/accounts/services/vouchers.py:273`, `backend/app/modules/accounts/services/vouchers.py:274` |
| A bill blocked for payment cannot be allocated | "Invoice '<number>' is blocked for payment (<reason>) — release the block on the invoice (Finance > Purchase) before paying it." | `backend/app/modules/accounts/services/vouchers.py:276`, `backend/app/modules/accounts/services/vouchers.py:280`, `backend/app/modules/accounts/services/vouchers.py:281` |
| Deductions and advances only on vendor payments and customer receipts | "Deductions and advances apply only to vendor payments and customer receipts." | `backend/app/modules/accounts/services/vouchers.py:285`, `backend/app/modules/accounts/services/vouchers.py:286` |
| Expense voucher needs ledger lines that add up | "Add at least one expense ledger line." / "Line <n>: amount must be greater than zero." / "Line <n>: pick a ledger." / "Line <n>: '<code> — <name>' is inactive or a group account." / "Line <n>: '<code> — <name>' is a party control account — use a vendor payment or customer receipt for party money." / "Line <n>: '<code> — <name>' is a bank/cash ledger — use a contra voucher to move money between accounts." / "The expense lines add up to <x> but the voucher amount is <y> — they must match." | `backend/app/modules/accounts/services/vouchers.py:70`, `backend/app/modules/accounts/services/vouchers.py:72`, `backend/app/modules/accounts/services/vouchers.py:77`, `backend/app/modules/accounts/services/vouchers.py:80`, `backend/app/modules/accounts/services/vouchers.py:82`, `backend/app/modules/accounts/services/vouchers.py:84`, `backend/app/modules/accounts/services/vouchers.py:86`, `backend/app/modules/accounts/services/vouchers.py:90` |
| Cash cannot go negative (checked at record time only when the voucher is not held, and again at posting) | "'<bank>' has only <available> on <date>; paying <amount> would make cash negative. Record the cash withdrawal/receipt first (a contra or receipt voucher)." | `backend/app/modules/accounts/services/vouchers.py:57`, `backend/app/modules/accounts/services/vouchers.py:64`, `backend/app/modules/accounts/services/vouchers.py:295`, `backend/app/modules/accounts/services/vouchers.py:407` |
| The payment date must be in an open financial year | Message of `assert_postable` | `backend/app/modules/accounts/services/vouchers.py:297`, `backend/app/modules/accounts/services/fiscal.py:57` |

For the voucher the service stores `pending_allocations` for every allocation with an amount above zero and `status` `pending_approval`; no journal, number or allocation exists yet (`backend/app/modules/accounts/services/vouchers.py:299`, `backend/app/modules/accounts/services/vouchers.py:310`). Deductions are stored with status `pending` (`backend/app/modules/accounts/services/vouchers.py:322`). A bank account that does not exist, a bill of another vendor, an unposted bill, or an allocation above the amount due is not checked for plain allocations at this point; those checks run when the voucher is posted (see section 5.3 and "Code observations").

### 4.2 Deductions on a vendor payment

A deduction settles part of one posted bill of the same vendor without cash. The checks are in `_validate_deductions` (`backend/app/modules/accounts/services/vouchers.py:135`).

| Rule | Message | Source |
|---|---|---|
| Amount above zero | "Deduction <n>: amount must be greater than zero." | `backend/app/modules/accounts/services/vouchers.py:143`, `backend/app/modules/accounts/services/vouchers.py:144` |
| A bill must be named | "Deduction <n>: pick the invoice the deduction was made against — a deduction always belongs to a bill." | `backend/app/modules/accounts/services/vouchers.py:145`, `backend/app/modules/accounts/services/vouchers.py:146` |
| The target must be a purchase invoice of this vendor | "Deduction <n>: a payment can only deduct against purchase invoices." / "Deduction <n>: invoice '<number>' belongs to another party." | `backend/app/modules/accounts/services/vouchers.py:147`, `backend/app/modules/accounts/services/vouchers.py:149`, `backend/app/modules/accounts/services/vouchers.py:152`, `backend/app/modules/accounts/services/vouchers.py:153` |
| The bill must be posted | "Deduction <n>: invoice '<number>' isn't posted — only a posted bill can be settled." | `backend/app/modules/accounts/services/vouchers.py:154`, `backend/app/modules/accounts/services/vouchers.py:155` |
| Reasons that change the taxable value are refused | "Deduction <n>: a <reason> changes the taxable value, so GST must be reversed too — raise a debit note against the invoice (Finance > Purchase > Notes) instead of a deduction on the voucher." (the reasons are rate_difference, price_difference, sales_return, purchase_return, quantity_difference) | `backend/app/modules/accounts/services/vouchers.py:106`, `backend/app/modules/accounts/services/vouchers.py:110`, `backend/app/modules/accounts/services/vouchers.py:112` |
| Unknown reason | "Deduction <n>: unknown reason '<reason>' — use one of: <list>." | `backend/app/modules/accounts/services/vouchers.py:116`, `backend/app/modules/accounts/services/vouchers.py:117` |
| A chosen ledger must be active, a posting ledger, not a party control ledger and not a bank or cash ledger | "Deduction <n>: the ledger picked was not found — pick it again." / "... is inactive or a group account — pick a posting ledger." / "... is a party control ledger — a deduction goes to an income/expense ledger." / "... is a bank/cash ledger — money that reached the bank is the voucher amount, not a deduction." | `backend/app/modules/accounts/services/vouchers.py:119`, `backend/app/modules/accounts/services/vouchers.py:121`, `backend/app/modules/accounts/services/vouchers.py:123`, `backend/app/modules/accounts/services/vouchers.py:125`, `backend/app/modules/accounts/services/vouchers.py:127` |
| Reason "other" needs a ledger | "Deduction <n>: for 'Other (pick the ledger)' pick the ledger the difference goes to." | `backend/app/modules/accounts/services/vouchers.py:130`, `backend/app/modules/accounts/services/vouchers.py:131` |
| Cash plus deductions per bill cannot exceed what is due | "Invoice '<number>' has <due> due, but cash settled plus deductions come to <total> — reduce the deduction or the settled amount." | `backend/app/modules/accounts/services/vouchers.py:160`, `backend/app/modules/accounts/services/vouchers.py:169`, `backend/app/modules/accounts/services/vouchers.py:170` |

Default ledger role of a vendor-side deduction when no ledger is chosen (`backend/app/modules/accounts/services/vouchers.py:100`):

| Reason | Ledger role | Default account (code in `LEDGER_ROLES`) | Source |
|---|---|---|---|
| `ld_deduction` | `ld_recovered_from_vendor` | 4130, LD / penalties recovered from vendors | `backend/app/modules/accounts/services/vouchers.py:100`, `backend/app/modules/accounts/models/settings.py:42` |
| `penalty` | `ld_recovered_from_vendor` | 4130 | `backend/app/modules/accounts/services/vouchers.py:100` |
| `bank_charges` | `bank_charges` | 5510, Bank Charges | `backend/app/modules/accounts/models/settings.py:40` |
| `short_payment` | `write_off_small_differences` | 5630, Short payments & small differences written off | `backend/app/modules/accounts/models/settings.py:41` |
| `rounding` | `round_off` | 5800, Round Off | `backend/app/modules/accounts/models/settings.py:22` |
| `cash_discount` | `discount_received` | 4140, Cash discount received | `backend/app/modules/accounts/models/settings.py:43` |
| `other` | none | The user must pick the ledger | `backend/app/modules/accounts/services/vouchers.py:101` |

A deduction is therefore a credit to an income ledger (for LD, penalty, discount) or an expense ledger (bank charges, write-offs) while the vendor's liability is cleared for the gross amount. The ledger roles can be remapped in Ledger Settings; the live mapping is not known from the code.

### 4.3 Advances to vendors

A vendor advance (down payment) is a voucher with `is_advance` true. It settles no bill when paid; it sits on the supplier-advance ledger until it is adjusted against a bill (`backend/app/modules/accounts/models/payment_transaction.py:76`).

| Rule | Message | Source |
|---|---|---|
| A supplier advance is linked to a purchase order, never to a sales order | "A supplier advance is linked to a purchase order, not a sales order." | `backend/app/modules/accounts/services/vouchers.py:193`, `backend/app/modules/accounts/services/vouchers.py:194` |
| The PO must exist | "The purchase order picked for this advance was not found — pick it again." | `backend/app/modules/accounts/services/vouchers.py:198`, `backend/app/modules/accounts/services/vouchers.py:199` |
| The PO's vendor must be the vendor paid (when the PO names a vendor id) | "<PO> is with another vendor — pick one of <vendor>'s purchase orders." | `backend/app/modules/accounts/services/vouchers.py:200`, `backend/app/modules/accounts/services/vouchers.py:201` |
| The PO must not be cancelled, rejected or draft | "<PO> is <status> — an advance can only be paid against an approved PO." | `backend/app/modules/accounts/services/vouchers.py:202`, `backend/app/modules/accounts/services/vouchers.py:203` |

In these two messages <PO> is "Tally PO 1234 (PO-2026-0015)" once Accounts have uploaded the Tally PO, otherwise "PO PO-2026-0015" (`backend/app/modules/p2p/po_ref.py:46`).
| Without a PO a reason is required | "Link the advance to the purchase order it is for, or give the reason it is 'on account' (e.g. 'tender EMD', 'against verbal order')." | `backend/app/modules/accounts/services/vouchers.py:204`, `backend/app/modules/accounts/services/vouchers.py:205` |

The advance is held for approval like every vendor payment. When it is posted the entry is: debit the ledger role `supplier_advance` ("Advances to Suppliers (Short-term Loans and Advances)", 1170) tagged with the vendor; credit the bank or cash ledger. `unallocated_amount` becomes the full amount (`backend/app/modules/accounts/services/vouchers.py:366`, `backend/app/modules/accounts/services/vouchers.py:367`, `backend/app/modules/accounts/services/vouchers.py:421`, `backend/app/modules/accounts/models/settings.py:36`). The screen note says the advance is not netted in trade payables and is adjusted against the invoice later with Allocate (`frontend/src/app/dashboard/finance/payments/page.tsx:639`).

## 5. Approval and posting of a vendor payment

### 5.1 Approval type

The approval type is `accounts.payment_voucher` for entity type `accounts_payment`, on tab `payments`, label "Payment voucher" (`backend/app/modules/accounts/access.py:84`, `backend/app/modules/accounts/access.py:607`). Description: "Vendor payments (and receipts with large write-offs, and expense payments above the Finance Settings limit) are posted only after a Finance approver and then a Director approve them. The person who recorded the payment can't approve it (maker-checker)." (`backend/app/modules/accounts/access.py:609`, `backend/app/modules/accounts/access.py:610`, `backend/app/modules/accounts/access.py:611`).

| Order | Stage | Who | Source |
|---|---|---|---|
| 1 | "Finance approver" | Any one holder of the permission `accounts:payments:approve` | `backend/app/modules/accounts/access.py:618`, `backend/app/modules/accounts/access.py:480` |
| 2 | "Director (final approval)" | The users flagged as Directors (rule `partner`, flag `is_partner`; the screens call them Director) | `backend/app/modules/accounts/access.py:619`, `backend/app/modules/organization/services/approval_engine.py:500` |

The type requires the permission, forbids self approval and does not require distinct approvers (`backend/app/modules/accounts/access.py:494`). The context fields are the voucher type, the write-off amount and the advance flag (`backend/app/modules/accounts/access.py:612`). The maker of the payment is excluded from approving; when a payment settles bills, the person who recorded those bills is also refused when recording (section 4) (`backend/app/modules/accounts/access.py:248`, `backend/app/modules/accounts/access.py:249`).

Which vouchers wait (`_needs_approval`) (`backend/app/modules/accounts/routes/payments.py:270`):

| Voucher | Waits when | Reason text | Source |
|---|---|---|---|
| Vendor payment (including an advance) | Always | "every vendor payment is approved before money leaves the bank" | `backend/app/modules/accounts/routes/payments.py:272`, `backend/app/modules/accounts/routes/payments.py:273` |
| Customer receipt | Its write-offs, excluding bank charges, are above the setting `receipt_writeoff_approval_limit` | "its write-offs (<x>) exceed the approval limit of <y> (Finance > Settings)" | `backend/app/modules/accounts/routes/payments.py:274`, `backend/app/modules/accounts/routes/payments.py:278` |
| Expense payment | The setting `expense_payment_approval_limit` is above 0 and the amount is above it | "it is above the expense payment approval limit of <y> (Finance > Settings)" | `backend/app/modules/accounts/routes/payments.py:279`, `backend/app/modules/accounts/routes/payments.py:282` |
| Other receipt, contra | Never; posted at once | none | `backend/app/modules/accounts/routes/payments.py:283`, `backend/app/modules/accounts/routes/payments.py:348` |

Settings (Finance > Settings) (`backend/app/modules/accounts/settings.py:19`, `backend/app/modules/accounts/settings.py:26`):

| Key | Label | Default in code | Meaning |
|---|---|---|---|
| `expense_payment_approval_limit` | Expense payment approval limit (₹) | 0 | Expense vouchers above this wait for approval; 0 means expense payments post at once |
| `receipt_writeoff_approval_limit` | Write-off approval limit (₹) | 1000 | A customer receipt with deductions above this waits |
| `small_difference_tolerance` | Small-difference tolerance (₹) | 10 (0 to 1000) | A standalone write-off up to this per bill may be posted by any user with Payments edit; above it needs Approve |
| `proof_required_payment` | Proof compulsory on payments & receipts | off | Vouchers above the amount below cannot be saved without a file |
| `proof_required_payment_above` | Payment proof needed above (₹) | 0 | 0 means every voucher |

(`backend/app/modules/accounts/settings.py:19`, `backend/app/modules/accounts/settings.py:23`, `backend/app/modules/accounts/settings.py:26`, `backend/app/modules/accounts/settings.py:51`, `backend/app/modules/accounts/settings.py:54`). The live values are not known from the code.

There is no payment-approval route in the payments router. Approval happens in the approval panel (`ApprovalPanel`, entity type `accounts_payment`) and the central approvals inbox through the engine (`frontend/src/app/dashboard/finance/payments/page.tsx:944`). The engine calls `_payment_decided` with the outcome.

### 5.2 Outcomes

| Outcome | Effect | Source |
|---|---|---|
| `approved` | The held voucher is posted (section 5.3) with the approving user as the poster and approver; audit entry `posted`: "<user> approved <reference>; posted as <number> (<amount>)." | `backend/app/modules/accounts/access.py:572`, `backend/app/modules/accounts/access.py:575`, `backend/app/modules/accounts/access.py:576` |
| Any other outcome (`rejected`, `returned`, or a cancelled or withdrawn request) | The voucher becomes `rejected`; `rejection_reason` = "<Outcome> by <user>: <reason>"; pending allocations are cleared and its deductions are cancelled; audit entry `rejected` | `backend/app/modules/accounts/access.py:578`, `backend/app/modules/accounts/access.py:580`, `backend/app/modules/accounts/services/vouchers.py:439`, `backend/app/modules/accounts/services/vouchers.py:445`, `backend/app/modules/accounts/services/vouchers.py:449` |

The engine calls the handler for every outcome, including a cancel (`backend/app/modules/organization/services/approval_engine.py:771`, `backend/app/modules/organization/services/approval_engine.py:773`). A voucher is acted on only while it is `pending_approval` (`backend/app/modules/accounts/access.py:570`). A rejected voucher is final; the user records a new one.

### 5.3 Posting entry (`post_held_voucher`)

`post_held_voucher` locks the voucher and re-checks what may have changed while it waited (`backend/app/modules/accounts/services/vouchers.py:343`). Entry for a vendor payment (`backend/app/modules/accounts/services/vouchers.py:361`):

| Line | Side | Ledger | Amount | Source |
|---|---|---|---|---|
| Vendor | Debit | The vendor's `gl_reconciliation_account_id`, else the ledger role `ap_control` (2010), tagged with the vendor | Voucher amount plus the total of its pending deductions | `backend/app/modules/accounts/services/vouchers.py:370`, `backend/app/modules/accounts/services/vouchers.py:371` |
| Bank or cash | Credit | The ledger linked to the paying account | Voucher amount (the cash that leaves) | `backend/app/modules/accounts/services/vouchers.py:372` |
| Each deduction | Credit | The deduction's ledger (default by reason, section 4.2), with its cost centre | The deduction amount. Remarks "<reason label> — <vendor>" and the remarks text | `backend/app/modules/accounts/services/vouchers.py:373`, `backend/app/modules/accounts/services/vouchers.py:374` |

Entry for a vendor advance: debit `supplier_advance` (1170) tagged with the vendor for the amount; credit the bank or cash ledger (`backend/app/modules/accounts/services/vouchers.py:367`). Entry for an expense payment: debit each expense line ledger (with cost centre, internal order, remarks); credit the bank or cash ledger for the full amount; no GST is split (`backend/app/modules/accounts/services/vouchers.py:392`, `backend/app/modules/accounts/services/vouchers.py:396`, `backend/app/modules/accounts/services/vouchers.py:399`). A contra debits the receiving account and credits the paying account.

Rules at posting:

| Rule | Message | Source |
|---|---|---|
| Voucher exists | "Voucher not found." | `backend/app/modules/accounts/services/vouchers.py:353` |
| Voucher must still be waiting | "Voucher '<number>' is already <status>." | `backend/app/modules/accounts/services/vouchers.py:354`, `backend/app/modules/accounts/services/vouchers.py:355` |
| Bank rules repeated | see section 4.1 | `backend/app/modules/accounts/services/vouchers.py:356` |
| Vendor must not have been blocked meanwhile | "Vendor '<name>' was blocked after this payment was recorded — unblock it under Finance > Masters > Vendors, or reject the payment." | `backend/app/modules/accounts/services/vouchers.py:363`, `backend/app/modules/accounts/services/vouchers.py:364` |
| Cash cannot go negative | see section 4.1 | `backend/app/modules/accounts/services/vouchers.py:407`, `backend/app/modules/accounts/services/vouchers.py:408` |
| Financial year open and not locked; accounting period open and not locked for the ledgers touched | see [period-close-and-fiscal.md](period-close-and-fiscal.md) | `backend/app/modules/accounts/services/vouchers.py:409`, `backend/app/modules/accounts/service.py:171`, `backend/app/modules/accounts/service.py:172` |
| Cost-object rules apply to expense payments | "Messages of the controlling service" | `backend/app/modules/accounts/service.py:229`, `backend/app/modules/accounts/services/controlling.py:84` |

Header values passed to the ledger engine: posting date = the voucher date; posting type and voucher type `payment`; the voucher number `PV/<financial year>/<NNNN>` drawn from the series of prefix `PV` for the payment date; reference document type `payment_transaction` with the voucher id (`backend/app/modules/accounts/services/vouchers.py:410`, `backend/app/modules/accounts/services/vouchers.py:411`, `backend/app/modules/accounts/services/vouchers.py:414`, `backend/app/modules/accounts/models/journal_entry.py:25`). After the journal is posted:

1. The voucher gets its number, journal id, status `posted`, `approved_by_id` and `unallocated_amount` (the full amount for a party voucher, 0 for an expense voucher) (`backend/app/modules/accounts/services/vouchers.py:417`, `backend/app/modules/accounts/services/vouchers.py:421`).
2. Each pending allocation is turned into a real allocation (section 6) (`backend/app/modules/accounts/services/vouchers.py:426`).
3. Each deduction becomes `posted`, takes the journal id and is applied to its bill as an allocation of source type `adjustment` (`backend/app/modules/accounts/services/vouchers.py:429`, `backend/app/modules/accounts/services/vouchers.py:433`).

If any allocation fails (for example the bill was already paid in full by another voucher), the error is returned to the approver as HTTP 400 and the approval stays pending (`backend/app/modules/accounts/access.py:102`, `backend/app/modules/accounts/access.py:575`).

### 5.4 Posting rounding and tax

The payment entry has no tax and no rounding line: the amounts are rounded to two decimals, and a rounding difference is entered as a deduction with the reason "Rounding / small difference" (`backend/app/modules/accounts/services/vouchers.py:232`, `backend/app/modules/accounts/services/vouchers.py:96`). The code has no withholding tax (TDS) on vendor payments. The only mention of TDS is in the permission text of "Write-offs & short payments", which lists "TDS" as an example of a short-payment deduction (`backend/app/core/features/accounts.py:85`).

## 6. Bill-wise allocation

`allocate` settles a source against a bill (`backend/app/modules/accounts/services/vouchers.py:568`). The rules for a vendor bill:

| Rule | Message | Source |
|---|---|---|
| Amount above zero | "Allocation amount must be greater than zero." | `backend/app/modules/accounts/services/vouchers.py:577` |
| Only a posted bill | "Invoice '<number>' isn't posted yet — only a posted invoice can be settled." | `backend/app/modules/accounts/services/vouchers.py:589`, `backend/app/modules/accounts/services/vouchers.py:590` |
| Not more than the amount due | "Invoice '<number>' has only <due> due; can't allocate <x>." | `backend/app/modules/accounts/services/vouchers.py:591`, `backend/app/modules/accounts/services/vouchers.py:592` |
| A bill blocked for payment | "Invoice '<number>' is blocked for payment (<reason>) — release the block first." (payments and advances only) | `backend/app/modules/accounts/services/vouchers.py:593`, `backend/app/modules/accounts/services/vouchers.py:594` |
| Voucher must be posted | "The voucher being allocated was not found, is cancelled or is still waiting for approval." | `backend/app/modules/accounts/services/vouchers.py:601`, `backend/app/modules/accounts/services/vouchers.py:602` |
| Voucher must pay this bill's vendor | "Voucher '<number>' isn't a payment to this invoice's vendor." | `backend/app/modules/accounts/services/vouchers.py:603`, `backend/app/modules/accounts/services/vouchers.py:604` |
| An advance source must be an advance | "Voucher '<number>' isn't an advance — allocate it as a payment." (a payment that is an advance is switched to source type `advance` automatically) | `backend/app/modules/accounts/services/vouchers.py:607`, `backend/app/modules/accounts/services/vouchers.py:609`, `backend/app/modules/accounts/services/vouchers.py:610` |
| Voucher must have enough left | "Voucher '<number>' has only <x> left to allocate." | `backend/app/modules/accounts/services/vouchers.py:615`, `backend/app/modules/accounts/services/vouchers.py:616` |
| A debit note source must be a posted debit note of this vendor with an unadjusted amount | "The note being adjusted was not found or isn't posted." / "Note '<number>' isn't a debit note on this invoice's vendor." / "Note '<number>' has only <x> left to adjust." | `backend/app/modules/accounts/services/vouchers.py:625`, `backend/app/modules/accounts/services/vouchers.py:626`, `backend/app/modules/accounts/services/vouchers.py:627`, `backend/app/modules/accounts/services/vouchers.py:631`, `backend/app/modules/accounts/services/vouchers.py:632` |
| A deduction applies in full to its own bill, once | "A deduction settles only the invoice it was made against." / "This deduction has already been applied to its invoice." / "A deduction is applied in full to its invoice." | `backend/app/modules/accounts/services/vouchers.py:638`, `backend/app/modules/accounts/services/vouchers.py:639`, `backend/app/modules/accounts/services/vouchers.py:642`, `backend/app/modules/accounts/services/vouchers.py:644` |
| Manual journal line | A line tagged to the vendor with a debit may settle a bill; see the messages of `journal_line_available` | `backend/app/modules/accounts/services/vouchers.py:545`, `backend/app/modules/accounts/services/vouchers.py:645` |

An allocation reduces `amount_due` and raises `amount_paid` on the bill and sets `payment_status` (section 10.3 of [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md)) (`backend/app/modules/accounts/services/vouchers.py:657`). The bill rows are locked with `SELECT ... FOR UPDATE` while they are settled (`backend/app/modules/accounts/services/vouchers.py:524`). A foreign-currency bill can be settled only by a voucher of the same currency and an exchange difference is posted ([foreign-exchange.md](foreign-exchange.md)) (`backend/app/modules/accounts/services/vouchers.py:578`, `backend/app/modules/accounts/services/vouchers.py:686`).

Routes: `POST /accounts/payments/allocate` and `DELETE /accounts/payments/allocations/{allocation_id}`, both needing the feature `payments.allocation` edit (`backend/app/modules/accounts/routes/payments.py:387`, `backend/app/modules/accounts/routes/payments.py:388`, `backend/app/modules/accounts/routes/payments.py:413`, `backend/app/modules/accounts/routes/payments.py:414`).

- Allocate: at least one invoice must be named ("Pick at least one invoice to settle."); the source type must be `payment`, `advance`, `party_note` or `journal` ("Can't allocate from '<x>' — use payment, advance, party_note or journal."); the user must have the source document in their data scope; for a voucher source the person who recorded the bill cannot settle it ("You recorded invoice '<number>', so you can't settle it with a payment yourself — another finance user must allocate it."); audit action `allocated` (`backend/app/modules/accounts/routes/payments.py:389`, `backend/app/modules/accounts/routes/payments.py:390`, `backend/app/modules/accounts/routes/payments.py:391`, `backend/app/modules/accounts/routes/payments.py:392`, `backend/app/modules/accounts/routes/payments.py:396`, `backend/app/modules/accounts/routes/payments.py:402`, `backend/app/modules/accounts/routes/payments.py:408`).
- Remove allocation: 404 "Allocation #<id> doesn't exist — it may already have been removed. Refresh the voucher's settlements."; the allocation is released (bill due again, voucher unallocated again); an allocation of source type `adjustment` cannot be removed alone: "A deduction / write-off can't be un-allocated on its own — cancel the voucher it belongs to, or cancel the write-off."; removing an advance allocation reverses its clearing journal; audit action `unallocated` (`backend/app/modules/accounts/routes/payments.py:417`, `backend/app/modules/accounts/services/vouchers.py:788`, `backend/app/modules/accounts/services/vouchers.py:789`, `backend/app/modules/accounts/services/vouchers.py:771`, `backend/app/modules/accounts/services/vouchers.py:778`, `backend/app/modules/accounts/routes/payments.py:422`).

Allocation does not post a journal for a normal payment (the payment's entry already debited the vendor control account). For an advance it posts a clearing journal (section 7). The allocate screen text says: "Set this advance off against the bills it pays; only the bill-wise status changes, the journal entry stays as it is." (`frontend/src/app/dashboard/finance/payments/page.tsx:1148`). See "Code observations" for how this differs for an advance.

Money left on a posted vendor payment after settlement stays as `unallocated_amount` on the voucher. It is posted to the vendor control account (a debit balance on the vendor), not to the supplier-advance ledger (`backend/app/modules/accounts/services/vouchers.py:371`, `backend/app/modules/accounts/services/vouchers.py:421`). The form tells the user "<amount> stays on account as an advance." (`frontend/src/app/dashboard/finance/payments/page.tsx:444`).

Routes for reading vouchers:

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /accounts/payments` | View on `payments` | Vouchers in the user's data scope, at most 500 rows, ordered by payment date descending then id descending. Filters: `payment_type`, `vendor_id`, `customer_id`, `bank_account_id` (matches the paying account or the contra's counter account), `status`, `from_date`, `to_date`, `is_advance` | `backend/app/modules/accounts/routes/payments.py:134`, `backend/app/modules/accounts/routes/payments.py:145`, `backend/app/modules/accounts/routes/payments.py:147`, `backend/app/modules/accounts/routes/payments.py:155`, `backend/app/modules/accounts/routes/payments.py:164` |
| `GET /accounts/payments/{payment_id}` | View on `payments` | One voucher, in the user's data scope. 404 "Payment voucher #<id> doesn't exist — it may have been removed. Refresh the Bank & Cash list." | `backend/app/modules/accounts/routes/payments.py:261`, `backend/app/modules/accounts/routes/payments.py:265`, `backend/app/modules/accounts/routes/payments.py:266` |

Open items of a vendor for the form come from `GET /accounts/payments/open-items` with `party_type` and `party_id`: the posted bills with an amount due, oldest due first, and the credits (unadjusted vouchers, debit notes and manual journal credits) (`backend/app/modules/accounts/routes/payments.py:170`, `backend/app/modules/accounts/services/outstanding.py:42`, `backend/app/modules/accounts/services/outstanding.py:78`). Permission: View on `payments`.

## 7. Adjusting a vendor advance

The Advances & write-offs page, tab "Open advances", lists posted advances with an unallocated amount: Voucher, Date, Type ("From customer" or "To supplier"), Party, Against (a PO, shown with its Tally number first and the portal number small beside it when the Tally PO is uploaded, or "On account — <reason>"; `frontend/src/app/dashboard/finance/payments/advances/page.tsx:211`), Advance (₹), Adjusted (₹), Open (₹) and an "Adjust" button for a user with the feature `payments.allocation` edit (`backend/app/modules/accounts/services/outstanding.py:137`, `backend/app/modules/accounts/services/outstanding.py:168`, `backend/app/modules/accounts/services/outstanding.py:169`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:197`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:214`). The page opens a banner: "Customer advances sit on Advances from Customers (Other Current Liabilities) and supplier advances on Advances to Suppliers (Short-term Loans & Advances) — shown separately on the Balance Sheet, not netted in receivables / payables. When the invoice is raised, Adjust the advance against it." (`frontend/src/app/dashboard/finance/payments/advances/page.tsx:189`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:190`). Empty text "No open advances." (`frontend/src/app/dashboard/finance/payments/advances/page.tsx:203`).

Adjust opens a dialog (`AllocateCreditDialog`) that loads the vendor's open bills and calls the allocate route with source type `advance`. Browser checks: "Enter an amount against at least one bill." and "You are allocating <x> but <voucher> has only <y> left." (`frontend/src/components/finance/AllocateCreditDialog.tsx:69`, `frontend/src/components/finance/AllocateCreditDialog.tsx:70`, `frontend/src/components/finance/AllocateCreditDialog.tsx:73`). The success text is "Advance adjusted": "<amount> of <voucher> has been adjusted against the selected invoice(s)." (`frontend/src/app/dashboard/finance/payments/advances/page.tsx:318`).

The clearing journal posted for a vendor advance adjustment (`backend/app/modules/accounts/services/vouchers.py:664`):

| Line | Side | Ledger | Amount | Source |
|---|---|---|---|---|
| Vendor | Debit | The vendor's reconciliation account, else `ap_control` (2010), tagged with the vendor | The amount the advance gives up | `backend/app/modules/accounts/services/vouchers.py:677`, `backend/app/modules/accounts/services/vouchers.py:678`, `backend/app/modules/accounts/services/vouchers.py:679` |
| Supplier advance | Credit | `supplier_advance` (1170), tagged with the vendor | Same | `backend/app/modules/accounts/services/vouchers.py:680` |

The journal is dated the later of the allocation date and the advance's payment date, has posting type `adjustment`, voucher type `journal`, description "Advance <number> adjusted against <bill>", and reference `payment_allocation` with the allocation id. The allocation stores the journal id; removing the allocation reverses it (`backend/app/modules/accounts/services/vouchers.py:669`, `backend/app/modules/accounts/services/vouchers.py:681`, `backend/app/modules/accounts/services/vouchers.py:684`, `backend/app/modules/accounts/services/vouchers.py:780`).

The route `GET /accounts/payments/advances` lists the open advances; filters `party_type`, `sales_order_id`, `purchase_order_id`. Permission: View on `payments` or `outstanding`; a user who cannot view Outstanding also needs the feature `payments.advances` view (`backend/app/modules/accounts/routes/payments.py:185`, `backend/app/modules/accounts/routes/payments.py:191`, `backend/app/modules/accounts/routes/payments.py:195`, `backend/app/modules/accounts/routes/payments.py:196`).

## 8. Write-offs on vendor bills

A standalone write-off clears what is left on one posted bill without cash (residual paise, an agreed short payment) (`backend/app/modules/accounts/services/vouchers.py:454`). It appears on the Advances & write-offs page, tab "Write-offs", shown with the feature `payments.write_offs` view; the button "+ Write off a bill" needs the feature action create; "Cancel" on a posted row needs the feature action cancel (`frontend/src/app/dashboard/finance/payments/advances/page.tsx:53`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:226`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:304`).

| Route | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/payments/write-offs` | Feature `payments.write_offs` view | List standalone write-offs (those with no voucher), newest first, 500 rows. Filters `target_type`, `target_id` | `backend/app/modules/accounts/routes/payments.py:207`, `backend/app/modules/accounts/routes/payments.py:210`, `backend/app/modules/accounts/routes/payments.py:212`, `backend/app/modules/accounts/routes/payments.py:217` |
| `GET /accounts/payments/deduction-reasons` | View on `payments` | The reasons list | `backend/app/modules/accounts/routes/payments.py:202` |
| `POST /accounts/payments/write-off` | Feature `payments.write_offs` create (the feature maps to the tab action edit) | Post a write-off | `backend/app/modules/accounts/routes/payments.py:220`, `backend/app/modules/accounts/routes/payments.py:222`, `backend/app/core/features/accounts.py:83` |
| `POST /accounts/payments/write-offs/{id}/cancel` | Feature `payments.write_offs` cancel | Cancel a write-off | `backend/app/modules/accounts/routes/payments.py:251`, `backend/app/modules/accounts/routes/payments.py:253` |

Tolerance rule of the post route: the tolerance is the setting `small_difference_tolerance` per bill. The earlier standalone write-offs that are still posted on the same bill count toward it, so a bill cannot be cleared in pieces each under the limit. If the total, including this write-off, is above the tolerance and the user does not hold `payments` Approve, the route refuses with HTTP 403: "A write-off of <amount> [on top of <already> already written off on this bill (total <total>)] is above the small-difference tolerance (<tolerance> per bill, Finance › Settings) — it needs 'Approve' permission on Finance & Accounting › Payments & Receipts. Ask an admin to tick it on your role, ask someone who has it, or record the deduction on the customer's receipt instead (it then goes through payment approval)." (`backend/app/modules/accounts/routes/payments.py:227`, `backend/app/modules/accounts/routes/payments.py:228`, `backend/app/modules/accounts/routes/payments.py:233`, `backend/app/modules/accounts/routes/payments.py:234`, `backend/app/modules/accounts/routes/payments.py:235`, `backend/app/modules/accounts/routes/payments.py:236`). The message mentions the customer's receipt even for a vendor bill.

Service rules: the target must be a purchase or sales invoice ("Can't write off a '<type>' — pick a sales or purchase invoice."); the bill must be posted ("Invoice '<number>' isn't posted — only a posted bill can be written off."); amount above zero ("Write-off amount must be greater than zero."); not above the amount due ("Invoice '<number>' has only <due> due — can't write off <amount>."); the ledger follows section 4.2; the write-off date must be in an open financial year (`backend/app/modules/accounts/services/vouchers.py:463`, `backend/app/modules/accounts/services/vouchers.py:464`, `backend/app/modules/accounts/services/vouchers.py:466`, `backend/app/modules/accounts/services/vouchers.py:467`, `backend/app/modules/accounts/services/vouchers.py:469`, `backend/app/modules/accounts/services/vouchers.py:470`, `backend/app/modules/accounts/services/vouchers.py:471`, `backend/app/modules/accounts/services/vouchers.py:472`, `backend/app/modules/accounts/services/vouchers.py:474`).

Vendor-side entry: debit the vendor control account (the vendor's reconciliation account or `ap_control`), tagged with the vendor; credit the deduction ledger (with the cost centre if given), for the amount. Posting type `adjustment`, voucher type `journal`, description "<reason label> written off on <number>[: <remarks>]", reference `settlement_adjustment`. The write-off then settles the bill through an allocation of source type `adjustment` (`backend/app/modules/accounts/services/vouchers.py:487`, `backend/app/modules/accounts/services/vouchers.py:490`, `backend/app/modules/accounts/services/vouchers.py:492`, `backend/app/modules/accounts/services/vouchers.py:496`).

Cancelling a write-off: the write-off must be posted ("Write-off not found or already cancelled."); a deduction that belongs to a voucher cannot be cancelled alone ("This deduction is part of a receipt/payment voucher — cancel the voucher instead."); a reason is required ("Give a reason for cancelling the write-off."); the allocation is released and the journal reversed on the later of today and the write-off date (`backend/app/modules/accounts/services/vouchers.py:501`, `backend/app/modules/accounts/services/vouchers.py:505`, `backend/app/modules/accounts/services/vouchers.py:508`, `backend/app/modules/accounts/services/vouchers.py:509`, `backend/app/modules/accounts/services/vouchers.py:510`, `backend/app/modules/accounts/services/vouchers.py:516`).

The screen form "Write off what is left on a bill" has Party type (Customer or Vendor), the party, the Bill, Reason, Amount (₹), Date, Ledger (required only for reason "Other") and Remarks. Browser checks: "Pick the bill to write off.", "Enter an amount greater than zero.", "<bill> has only <due> due.", "Pick the ledger for an "Other" write-off." (`frontend/src/app/dashboard/finance/payments/advances/page.tsx:230`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:239`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:125`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:126`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:128`, `frontend/src/app/dashboard/finance/payments/advances/page.tsx:129`). Notes on the page: "Up to the small-difference tolerance (Finance Settings) any Payments editor can post it; above it, someone with Approve on Payments & Receipts must. A rate difference or return needs a credit / debit note instead, so GST is reversed." (`frontend/src/app/dashboard/finance/payments/advances/page.tsx:257`). The Write-offs table columns are Date, Bill, Reason, Ledger, Amount (₹), Remarks, Status, actions (`frontend/src/app/dashboard/finance/payments/advances/page.tsx:288`).

## 9. Cancelling a posted voucher

`POST /accounts/payments/{payment_id}/cancel` with a reason; the feature `payments.cancellation` action cancel is required; the voucher must be in the user's data scope (`backend/app/modules/accounts/routes/payments.py:427`, `backend/app/modules/accounts/routes/payments.py:429`, `backend/app/modules/accounts/routes/payments.py:432`). The service:

| Rule | Message | Source |
|---|---|---|
| Voucher exists | "Voucher not found." | `backend/app/modules/accounts/services/vouchers.py:799` |
| A voucher waiting for approval is not cancelled; it is withdrawn from the approval panel | "Voucher '<number>' hasn't been posted — it is waiting for approval. Withdraw it from the Approval panel (or ask the approver to reject it) instead of cancelling." | `backend/app/modules/accounts/services/vouchers.py:800`, `backend/app/modules/accounts/services/vouchers.py:801` |
| Only a posted voucher | "Voucher '<number>' is already <status>." | `backend/app/modules/accounts/services/vouchers.py:803`, `backend/app/modules/accounts/services/vouchers.py:804` |
| A reconciled voucher cannot be cancelled | "Voucher '<number>' has been reconciled with the bank statement — it actually went through the bank, so record a fresh reverse voucher instead of cancelling." | `backend/app/modules/accounts/services/vouchers.py:805`, `backend/app/modules/accounts/services/vouchers.py:806` |
| A reason is required | "Give a reason for cancelling the voucher." | `backend/app/modules/accounts/services/vouchers.py:807`, `backend/app/modules/accounts/services/vouchers.py:808` |

On success every allocation of the voucher is released (the bills become due again, advance clearing journals are reversed), its deductions are released and cancelled, the voucher's journal is reversed on the later of today and the payment date, the status becomes `cancelled`, `unallocated_amount` becomes 0 and the narration gets " [Cancelled: <reason>]" appended. Audit entry `cancelled` (`backend/app/modules/accounts/services/vouchers.py:809`, `backend/app/modules/accounts/services/vouchers.py:812`, `backend/app/modules/accounts/services/vouchers.py:819`, `backend/app/modules/accounts/services/vouchers.py:822`, `backend/app/modules/accounts/services/vouchers.py:824`, `backend/app/modules/accounts/routes/payments.py:435`). The screen dialog is "Cancel <number>?" with "Reverses the voucher's journal entry and releases every bill it settled." and "Those bills become due again. A voucher already reconciled with the bank statement can't be cancelled. The reason is kept on the voucher and in the audit log." (`frontend/src/app/dashboard/finance/payments/page.tsx:960`, `frontend/src/app/dashboard/finance/payments/page.tsx:961`, `frontend/src/app/dashboard/finance/payments/page.tsx:962`). A voucher is never edited (`backend/app/modules/accounts/services/vouchers.py:11`).

A payment made from a payment run is cancelled the same way, voucher by voucher; the run itself stays `executed` (`backend/app/modules/accounts/routes/payment_proposals.py:198`, `backend/app/modules/accounts/routes/payment_proposals.py:199`).

## 10. Payment runs

A payment run picks the posted vendor bills due by a date, nets open debit notes and supplier advances, takes an early-payment discount where the vendor offers one, goes through approval as one batch, and is executed into one payment voucher per vendor, followed by a bank upload file (`backend/app/modules/accounts/models/payment_proposal.py:18`, `backend/app/modules/accounts/services/payment_runs.py:1`).

### 10.1 Routes

All routes use the prefix `/accounts` (`backend/app/modules/accounts/routes/payment_proposals.py:40`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/payment-proposals` | View on `payment_runs` | List runs, newest first, 200 rows. Filter `status`: "Unknown status '<x>' — use one of: draft, submitted, approved, executed, rejected, cancelled." | `backend/app/modules/accounts/routes/payment_proposals.py:89`, `backend/app/modules/accounts/routes/payment_proposals.py:91`, `backend/app/modules/accounts/routes/payment_proposals.py:96`, `backend/app/modules/accounts/routes/payment_proposals.py:97` |
| `POST /accounts/payment-proposals` | Create on `payment_runs` | Build a run | `backend/app/modules/accounts/routes/payment_proposals.py:103`, `backend/app/modules/accounts/routes/payment_proposals.py:105` |
| `GET /accounts/payment-proposals/{id}` | View | Detail with lines | `backend/app/modules/accounts/routes/payment_proposals.py:122` |
| `PATCH /accounts/payment-proposals/{id}/lines/{line_id}` | Edit on `payment_runs` | Leave out or trim a bill | `backend/app/modules/accounts/routes/payment_proposals.py:128`, `backend/app/modules/accounts/routes/payment_proposals.py:131` |
| `POST /accounts/payment-proposals/{id}/submit` | Submit on `payment_runs` | Send for approval | `backend/app/modules/accounts/routes/payment_proposals.py:140`, `backend/app/modules/accounts/routes/payment_proposals.py:142` |
| `POST /accounts/payment-proposals/{id}/approve` | Approve on `payment_runs` | Approve the current stage (not the maker) | `backend/app/modules/accounts/routes/payment_proposals.py:166`, `backend/app/modules/accounts/routes/payment_proposals.py:168` |
| `POST /accounts/payment-proposals/{id}/execute` | Feature `payment_runs.execution` create | Post the vouchers | `backend/app/modules/accounts/routes/payment_proposals.py:178`, `backend/app/modules/accounts/routes/payment_proposals.py:181` |
| `POST /accounts/payment-proposals/{id}/cancel` | Cancel on `payment_runs` | Abandon a run not yet executed | `backend/app/modules/accounts/routes/payment_proposals.py:194`, `backend/app/modules/accounts/routes/payment_proposals.py:196` |
| `GET /accounts/payment-proposals/{id}/bank-file` | Feature `payment_runs.bank_file` export | CSV bank upload file | `backend/app/modules/accounts/routes/payment_proposals.py:211`, `backend/app/modules/accounts/routes/payment_proposals.py:213` |
| `PATCH /accounts/vendor-invoices/{id}/payment-block` | Edit on `payments` | Block or release one bill for payment | `backend/app/modules/accounts/routes/payment_proposals.py:230`, `backend/app/modules/accounts/routes/payment_proposals.py:234` |

The run list does not apply a data scope (the proposal model is not registered as a scoped record) (`backend/app/modules/accounts/access.py:92`, `backend/app/modules/accounts/access.py:97`). A run that is not found answers 404: "Payment run #<id> doesn't exist — it may have been removed. Refresh the Payment runs list." (`backend/app/modules/accounts/routes/payment_proposals.py:46`).

### 10.2 Statuses

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `draft` | Build | `backend/app/modules/accounts/services/payment_runs.py:97` |
| `draft` or `rejected` | `submitted` | Submit | `backend/app/modules/accounts/routes/payment_proposals.py:145`, `backend/app/modules/accounts/routes/payment_proposals.py:153` |
| `submitted` | `approved` | Last approval stage approved | `backend/app/modules/accounts/access.py:590`, `backend/app/modules/accounts/access.py:591` |
| `submitted` | `rejected` | Rejected or returned in approval; `rejection_reason` is the approver's comment | `backend/app/modules/accounts/access.py:599`, `backend/app/modules/accounts/access.py:601` |
| `submitted` | `draft` | The approval request is withdrawn or cancelled (any other outcome), or the engine returns a different outcome | `backend/app/modules/accounts/access.py:601` |
| `rejected` | `draft` | A line is edited (excluded, included or trimmed) | `backend/app/modules/accounts/services/payment_runs.py:173`, `backend/app/modules/accounts/services/payment_runs.py:174` |
| `approved` | `executed` | Execute | `backend/app/modules/accounts/services/payment_runs.py:262` |
| `draft`, `submitted`, `approved`, `rejected` | `cancelled` | Cancel with a reason | `backend/app/modules/accounts/routes/payment_proposals.py:198`, `backend/app/modules/accounts/routes/payment_proposals.py:204` |
| `executed`, `cancelled` | none | Final. Cancel is refused | `backend/app/modules/accounts/routes/payment_proposals.py:198` |

```mermaid
stateDiagram-v2
    [*] --> draft: Build proposal
    draft --> submitted: Send for approval
    rejected --> submitted: Send for approval again
    submitted --> approved: Finance approver, then Director
    submitted --> rejected: Rejected or returned
    submitted --> draft: Approval withdrawn
    rejected --> draft: Line edited
    approved --> executed: Pay now
    draft --> cancelled: Cancel
    submitted --> cancelled: Cancel
    approved --> cancelled: Cancel
    rejected --> cancelled: Cancel
```

Screen labels: Draft, Waiting approval, "Approved — ready to pay", Paid, Rejected, Cancelled (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:47`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:48`).

### 10.3 Building a run

`POST /accounts/payment-proposals` takes `pay_by_date`, `bank_account_id`, `payment_mode` (default `neft`), optional `vendor_ids`, `run_date`, `notes`, `apply_credits` (default true) and `take_discounts` (default true) (`backend/app/modules/accounts/schemas/payment_proposal.py:34`). The screen sends the pay-by date (default 7 days from today), the bank account, the mode (NEFT, RTGS, IMPS or Cheque), at most one vendor, and the notes (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:53`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:80`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:129`).

`build_proposal` (`backend/app/modules/accounts/services/payment_runs.py:75`):

| Step | Rule | Message | Source |
|---|---|---|---|
| 1 | The mode must be a known mode other than `cash` | "Pick how the run pays — one of: cheque, neft, rtgs, imps, upi, dd. A payment run goes through the bank, not the cash box." | `backend/app/modules/accounts/services/payment_runs.py:82`, `backend/app/modules/accounts/services/payment_runs.py:83` |
| 2 | The bank account is validated like a voucher's, and must not be a cash account | "'<bank>' is a cash account — a payment run pays from a bank account." | `backend/app/modules/accounts/services/payment_runs.py:85`, `backend/app/modules/accounts/services/payment_runs.py:86`, `backend/app/modules/accounts/services/payment_runs.py:87` |
| 3 | The run date (default today) must be in an open financial year | Message of `assert_postable` | `backend/app/modules/accounts/services/payment_runs.py:88` |
| 4 | Candidate bills: status `posted`, amount due above 0.005, optionally limited to the chosen vendors, with due date (or bill date if there is none) on or before the pay-by date | none | `backend/app/modules/accounts/services/payment_runs.py:90`, `backend/app/modules/accounts/services/payment_runs.py:93` |
| 5 | A bill already in a live run (`draft`, `submitted`, `approved`, not excluded there) or in a held vendor payment is skipped entirely, never proposed twice | none | `backend/app/modules/accounts/services/payment_runs.py:94`, `backend/app/modules/accounts/services/payment_runs.py:107`, `backend/app/modules/accounts/services/payment_runs.py:108` |
| 6 | The run number is drawn from the series `PP` for the run date: `PP/<financial year>/<NNNN>` | none | `backend/app/modules/accounts/services/payment_runs.py:97` |

Lines are added in the order vendor, due date, bill id. A line is added but marked excluded, with the reason shown, when:

| Reason text | Condition | Source |
|---|---|---|
| "Payment block: <reason>" (or "blocked on the invoice") | The bill has `payment_block` | `backend/app/modules/accounts/services/payment_runs.py:109`, `backend/app/modules/accounts/services/payment_runs.py:110` |
| "Vendor is blocked" | The vendor is blocked or missing | `backend/app/modules/accounts/services/payment_runs.py:111`, `backend/app/modules/accounts/services/payment_runs.py:112` |
| "Vendor bank account / IFSC missing — add it under Finance > Masters > Vendors" | The vendor has no account number or no IFSC | `backend/app/modules/accounts/services/payment_runs.py:113`, `backend/app/modules/accounts/services/payment_runs.py:114` |

For a line that is not excluded:

- **Credit set-off.** With `apply_credits`, the vendor's open debit notes (posted, unadjusted above 0.005) and unallocated posted vendor vouchers (advances and unallocated payments) are totalled once per vendor and consumed across the vendor's lines in order: credit = min(credits left, amount due) (`backend/app/modules/accounts/services/payment_runs.py:61`, `backend/app/modules/accounts/services/payment_runs.py:117`, `backend/app/modules/accounts/services/payment_runs.py:120`).
- **Early-payment discount.** With `take_discounts`, when the vendor's `early_payment_discount_pct` is above 0, nothing has yet been paid on the bill (amount paid not above 0.005) and the run date is on or before the due date (or bill date), the discount is `compute_early_payment_discount` = round(invoice_amount x pct / 100, 2) on the bill's pre-GST amount, limited to the due amount less the credit. There is no day-window check beyond the due date (`backend/app/modules/accounts/services/payment_runs.py:122`, `backend/app/modules/accounts/services/payment_runs.py:125`, `backend/app/modules/accounts/service.py:927`, `backend/app/modules/accounts/service.py:932`).
- **Cash amount.** `amount` = amount due - credit - discount (`backend/app/modules/accounts/services/payment_runs.py:128`).

`total_amount` is the sum of `amount` over lines that are not excluded (`backend/app/modules/accounts/services/payment_runs.py:136`). If no line results, the route rolls back and answers: "No vendor bill is due by <date> that isn't already paid, blocked, in another payment run or waiting in a held payment — pick a later 'pay by' date or other vendors." (`backend/app/modules/accounts/routes/payment_proposals.py:112`, `backend/app/modules/accounts/routes/payment_proposals.py:114`). A run with only excluded lines does not hit this message because its lines exist.

The audit entry is `created`: "<user> built payment run <number> (<total>)." After building, the screen shows "Payment run built": "<number> lists <n> bill(s) for <total>. Review it, leave out anything that shouldn't be paid, then send it for approval." (`backend/app/modules/accounts/routes/payment_proposals.py:117`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:138`).

The "What the run picks" panel of the form reads: "Every posted vendor bill due on or before the date that isn't already paid, in another run or waiting in a held payment. Open debit notes and supplier advances are set off first; an early-payment discount is taken when the vendor offers one. Bills blocked for payment, blocked vendors and vendors without bank details are listed but left out." (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:224`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:225`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:226`). Browser checks: "Pick the bank account the run pays from." and "Pick the "pay bills due by" date." (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:124`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:125`).

### 10.4 Reviewing and editing a draft

`update_line` works only on a `draft` or `rejected` run, under a row lock so that an edit and a submit cannot interleave (`backend/app/modules/accounts/services/payment_runs.py:140`, `backend/app/modules/accounts/services/payment_runs.py:146`).

| Rule | Message | Source |
|---|---|---|
| Run exists | "Payment run not found." | `backend/app/modules/accounts/services/payment_runs.py:149` |
| Only a draft or rejected run | "Payment run <number> is <status> — only a draft (or a rejected run being reworked) can be changed." | `backend/app/modules/accounts/services/payment_runs.py:150`, `backend/app/modules/accounts/services/payment_runs.py:151` |
| The line must belong to the run | "That bill is not in this payment run." | `backend/app/modules/accounts/services/payment_runs.py:153`, `backend/app/modules/accounts/services/payment_runs.py:154` |
| Leaving out needs a reason | "Give the reason the bill is left out of the run (e.g. 'quality complaint open', 'hold per Director')." | `backend/app/modules/accounts/services/payment_runs.py:157`, `backend/app/modules/accounts/services/payment_runs.py:157` |
| Including a bill again is refused when its block or its vendor's block remains | "Invoice '<number>' is blocked for payment — release the block on the invoice first." / "Vendor '<name>' is blocked — unblock it under Finance > Masters > Vendors first." | `backend/app/modules/accounts/services/payment_runs.py:158`, `backend/app/modules/accounts/services/payment_runs.py:162`, `backend/app/modules/accounts/services/payment_runs.py:164` |
| A part payment must stay within the line's cap (amount due less credit less discount) | "Pay between 0 and <cap> on this bill (amount due less credits and discount)." | `backend/app/modules/accounts/services/payment_runs.py:167`, `backend/app/modules/accounts/services/payment_runs.py:168`, `backend/app/modules/accounts/services/payment_runs.py:171` |

A rejected run that is edited returns to `draft`; the total is recomputed (`backend/app/modules/accounts/services/payment_runs.py:173`, `backend/app/modules/accounts/services/payment_runs.py:175`). The audit entry is `edited`. On the screen each line shows: Vendor, "Pays to" (the account holder, bank, masked account and IFSC, with pills "Bank change waiting for approval" or "Bank changed recently"), Bill, Due, Due amount, "Notes/advances set off", Discount, Pay (₹) (an editable box while the run is editable), Status ("Paid — <voucher number>", "Left out: <reason>" or "To pay"), and "Include" or "Leave out". The leave-out dialog is "Leave <bill> out of the run?" with "The bill stays due and can be paid in a later run. The reason is kept on the run for the approver." (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:300`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:319`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:320`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:331`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:336`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:374`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:376`).

The line shows the masked account of the frozen copy once the run has been submitted, and the vendor's live details before that. The full account number is never in the run response; the response carries four bullet characters and the last four digits (`backend/app/modules/accounts/routes/payment_proposals.py:50`, `backend/app/modules/accounts/routes/payment_proposals.py:55`, `backend/app/modules/accounts/services/payment_runs.py:288`).

### 10.5 Submitting a run

`POST /accounts/payment-proposals/{id}/submit` (Submit on `payment_runs`) (`backend/app/modules/accounts/routes/payment_proposals.py:140`):

| Step | Rule | Message | Source |
|---|---|---|---|
| 1 | The run row is locked | none | `backend/app/modules/accounts/routes/payment_proposals.py:143` |
| 2 | Only a `draft` or `rejected` run | "Payment run <number> is <status> — only a draft can be sent for approval." | `backend/app/modules/accounts/routes/payment_proposals.py:145`, `backend/app/modules/accounts/routes/payment_proposals.py:146` |
| 3 | Refused only when the run total is zero or less and no included line has a credit or discount. A run whose cash is zero but which has a set-off or a discount is accepted (execution then posts the discounts as write-offs) | "Every bill in this run is excluded or zero — include at least one bill before sending it for approval." | `backend/app/modules/accounts/routes/payment_proposals.py:147`, `backend/app/modules/accounts/routes/payment_proposals.py:148`, `backend/app/modules/accounts/services/payment_runs.py:258` |
| 4 | No vendor in the run may have a waiting bank change | "Bank details of <names> are waiting for approval (Finance > Vendors). Approve or reject the change first, or leave that vendor's bills out of this run, then send the run for approval." | `backend/app/modules/accounts/services/payment_runs.py:311`, `backend/app/modules/accounts/services/payment_runs.py:317` |
| 5 | Each included vendor needs an account number and IFSC; they are copied onto the lines (name = account holder or vendor name) and `bank_snapshot_at` is set | "Vendor <name> has no bank account number / IFSC in the vendor master - add it in Finance › Vendors, then submit the run again." | `backend/app/modules/accounts/services/payment_runs.py:346`, `backend/app/modules/accounts/services/payment_runs.py:354`, `backend/app/modules/accounts/services/payment_runs.py:355`, `backend/app/modules/accounts/services/payment_runs.py:359` |
| 6 | The approval context is built (section 10.6) and the run is submitted to the engine with title "Payment run <number> — <total>", reference the run number and amount the total | none | `backend/app/modules/accounts/routes/payment_proposals.py:152`, `backend/app/modules/accounts/routes/payment_proposals.py:155`, `backend/app/modules/accounts/routes/payment_proposals.py:156` |
| 7 | Status `submitted`; audit `submitted` | none | `backend/app/modules/accounts/routes/payment_proposals.py:153`, `backend/app/modules/accounts/routes/payment_proposals.py:159` |

The snapshot is retaken at every submit, including a re-submit after rejection (`backend/app/modules/accounts/services/payment_runs.py:347`).

### 10.6 Approval of a run

The approval type is `accounts.payment_run` for entity type `accounts_payment_proposal`, on tab `payment_runs`, label "Payment run (proposal)" (`backend/app/modules/accounts/access.py:85`, `backend/app/modules/accounts/access.py:86`, `backend/app/modules/accounts/access.py:623`). Stages: "Finance approver" (holders of `accounts:payment_runs:approve`, any one) and "Director (final approval)" (`backend/app/modules/accounts/access.py:630`, `backend/app/modules/accounts/access.py:631`). The maker of the run (`created_by_id`) is excluded from approving (`backend/app/modules/accounts/routes/payment_proposals.py:158`).

The approval request carries these context texts, so the approver sees who is paid (`backend/app/modules/accounts/access.py:627`, `backend/app/modules/accounts/services/payment_runs.py:321`):

- `beneficiaries`: for each vendor, "<vendor> → pays <holder> a/c <masked account> IFSC <ifsc> (<amount>)", joined by semicolons.
- `recent_bank_change`: vendors whose bank details changed within the last 7 days (`RECENT_BANK_CHANGE_DAYS`), with the change date.
- `beneficiary_rows`: the same as rows (vendor, holder, masked account, IFSC, amount) for the email lines.

The approval email and confirm page list "Who gets paid (bank details as frozen on this run)" with columns Vendor, "Pays (account holder)", Account, IFSC and Amount, and a note naming vendors whose bank details changed in the last 7 days (`backend/app/modules/accounts/approval_mail_lines.py:15`, `backend/app/modules/accounts/approval_mail_lines.py:21`, `backend/app/modules/accounts/approval_mail_lines.py:22`, `backend/app/modules/accounts/approval_mail_lines.py:24`). Only masked account numbers appear.

Decision effects (`_payment_run_decided`, only while the run is `submitted`) (`backend/app/modules/accounts/access.py:584`):

| Outcome | Effect | Source |
|---|---|---|
| `approved` (final stage) | Status `approved`; `approved_by_id`; audit "<user> approved payment run <number> (<total>)."; role event `payment_run_approved` | `backend/app/modules/accounts/access.py:590`, `backend/app/modules/accounts/access.py:591`, `backend/app/modules/accounts/access.py:592`, `backend/app/modules/accounts/access.py:595` |
| `rejected` or `returned` | Status `rejected`; `rejection_reason` = the approver's comment or "approval <outcome>" | `backend/app/modules/accounts/access.py:599`, `backend/app/modules/accounts/access.py:600`, `backend/app/modules/accounts/access.py:601`, `backend/app/modules/accounts/access.py:602` |
| any other outcome | Status `draft` | `backend/app/modules/accounts/access.py:601` |

`POST .../approve` runs the one-click approval: only a `submitted` run ("Payment run <number> is <status> — only a submitted run can be approved."); the maker of the run is refused ("You recorded this payment run (proposal), so you can't approve or post it yourself — another finance user must do that (maker-checker)."); the actor must be an approver of the current stage (`backend/app/modules/accounts/routes/payment_proposals.py:170`, `backend/app/modules/accounts/routes/payment_proposals.py:171`, `backend/app/modules/accounts/access.py:263`, `backend/app/modules/accounts/access.py:264`). The submit response may carry a "message" saying who the run waits for: "Payment run <number> was submitted for approval and waits for <names> (stage '<stage>'). It runs as soon as it is approved." (`backend/app/modules/accounts/routes/payment_proposals.py:162`, `backend/app/modules/accounts/access.py:306`, `backend/app/modules/accounts/access.py:311`).

Notification events (all in `backend/app/core/events/accounts.py`):

| Event key | Title | When | Recipients (role grant) | Channels | Source |
|---|---|---|---|---|---|
| `payment_submitted` | Payment voucher waiting for approval | A vendor payment (or a receipt or expense payment above its limit) is held | Holders of `payments` approve | bell, teams | `backend/app/core/events/accounts.py:36` |
| `payment_run_submitted` | Payment run waiting for approval | A run is sent for approval | Holders of `payment_runs` approve | bell, teams | `backend/app/core/events/accounts.py:41` |
| `payment_run_approved` | Payment run approved — ready to execute | The last approval is given | Holders of `payment_runs.execution` create | bell, teams | `backend/app/core/events/accounts.py:68` |
| `payment_run_executed` | Payment run executed — upload the bank file | The run is executed | Holders of `payment_runs.bank_file` export | bell | `backend/app/core/events/accounts.py:73` |
| `purchase_invoice_posted` | Vendor bill posted — due for payment | A bill is posted | Holders of `payments` create | bell | `backend/app/core/events/accounts.py:58` |

The generated list of events is in [notification events](../../03-reference/notification-events.md). A voucher whose approval notice is also sent by the engine to the stage approvers directly; those people are skipped by the role event (`backend/app/modules/accounts/access.py:154`, `backend/app/modules/accounts/access.py:170`).

### 10.7 Executing a run

`POST /accounts/payment-proposals/{id}/execute` with an optional `payment_date` needs the feature `payment_runs.execution` create (`backend/app/modules/accounts/routes/payment_proposals.py:178`, `backend/app/modules/accounts/schemas/payment_proposal.py:51`). The screen shows "Pay <number> now?" with a Payment date (default today) and the button "Post payments"; the text reads "This posts one payment voucher per vendor, dated <date>, sets off the debit notes / advances and books the discounts — all together or not at all. Then download the bank file and upload it to the bank." (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:405`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:408`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:417`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:418`).

`execute_proposal` runs in one transaction (`backend/app/modules/accounts/services/payment_runs.py:180`):

| Step | Rule | Message | Source |
|---|---|---|---|
| 1 | The run is locked and must be `approved` | "Payment run not found." / "Payment run <number> is <status> — only an approved run can be executed." | `backend/app/modules/accounts/services/payment_runs.py:184`, `backend/app/modules/accounts/services/payment_runs.py:185`, `backend/app/modules/accounts/services/payment_runs.py:187`, `backend/app/modules/accounts/services/payment_runs.py:188` |
| 2 | If vendor payments need approval but the "Payment run (proposal)" approval is switched off, execution is refused, because the run's own approval is what stands in for the voucher approval | "Payment run <number> can't be executed: vendor payments need approval here, but the 'Payment run (proposal)' approval is switched off, so executing the run would post the payments with nobody approving them. Ask an admin to switch on 'Payment run (proposal)' in Organization > Approval Workflows, or pay these bills one by one with payment vouchers (Finance > Payments), which go through approval." | `backend/app/modules/accounts/services/payment_runs.py:189`, `backend/app/modules/accounts/services/payment_runs.py:273`, `backend/app/modules/accounts/services/payment_runs.py:280`, `backend/app/modules/accounts/services/payment_runs.py:283` |
| 3 | The payment date is the one sent, else today; lines not excluded are grouped by vendor; none left is refused | "Every bill in this run is excluded — there is nothing to pay." | `backend/app/modules/accounts/services/payment_runs.py:190`, `backend/app/modules/accounts/services/payment_runs.py:191`, `backend/app/modules/accounts/services/payment_runs.py:192`, `backend/app/modules/accounts/services/payment_runs.py:193` |
| 4 | Every vendor must have an approved bank copy on a line | "Payment run <number> has no approved bank details saved for vendor <name> (the run predates bank-detail locking). Nothing was paid - cancel this run and build a new one so the bank details are saved and approved again." | `backend/app/modules/accounts/services/payment_runs.py:202`, `backend/app/modules/accounts/services/payment_runs.py:203`, `backend/app/modules/accounts/services/payment_runs.py:204` |
| 5 | The vendor's live account number and IFSC (compared without spaces, upper-case) must equal the approved copy | "Vendor <name>'s bank details were changed after this payment run was approved - confirm the account with the vendor; if the new account is right, cancel this run and build a new one so it is approved again." | `backend/app/modules/accounts/services/payment_runs.py:207`, `backend/app/modules/accounts/services/payment_runs.py:209`, `backend/app/modules/accounts/services/payment_runs.py:269` |
| 6 | Per bill: the executor must not be the person who recorded the bill; the bill must still be posted; must not be blocked since; amount plus credit plus discount must not exceed the amount due | "You recorded this invoice, so you can't pay it yourself — another finance user must do that." / "Invoice '<number>' is no longer posted — take it out of the run." / "Invoice '<number>' was blocked for payment after the run was approved — exclude it (a changed run needs approval again) or release the block." / "Invoice '<number>' now has only <due> due (it was settled elsewhere after the run was built) — cancel this run and build a new one." | `backend/app/modules/accounts/services/payment_runs.py:217`, `backend/app/modules/accounts/services/payment_runs.py:218`, `backend/app/modules/accounts/services/payment_runs.py:220`, `backend/app/modules/accounts/services/payment_runs.py:223`, `backend/app/modules/accounts/service.py:438` |
| 7 | Credits are set off first: each line's `credit_amount` is allocated from the vendor's open debit notes and unallocated vouchers (oldest first) to the bill | "<vendor>'s debit notes / advances were used elsewhere after the run was built — <x> of the planned set-off is no longer available. Cancel the run and build a new one." | `backend/app/modules/accounts/services/payment_runs.py:227`, `backend/app/modules/accounts/services/payment_runs.py:236`, `backend/app/modules/accounts/services/payment_runs.py:240`, `backend/app/modules/accounts/services/payment_runs.py:241` |
| 8 | One payment voucher per vendor for the sum of its lines' cash amounts, bill-wise allocated, with a `cash_discount` deduction for each line that has a discount (remarks "Early-payment discount (<run number>)"), narration "Payment run <number>", linked to the run. It is posted at once, with no per-voucher approval | see below | `backend/app/modules/accounts/services/payment_runs.py:244`, `backend/app/modules/accounts/services/payment_runs.py:251`, `backend/app/modules/accounts/services/payment_runs.py:253`, `backend/app/modules/accounts/services/payment_runs.py:254` |
| 9 | If a vendor's cash is zero (everything covered by credits and discounts), the discounts are posted as write-offs of reason `cash_discount` instead of a voucher | none | `backend/app/modules/accounts/services/payment_runs.py:258`, `backend/app/modules/accounts/services/payment_runs.py:259`, `backend/app/modules/accounts/services/payment_runs.py:260` |
| 10 | The run becomes `executed` with the executor and time; each voucher gets `approved_by_id` = the run's approver | none | `backend/app/modules/accounts/services/payment_runs.py:255`, `backend/app/modules/accounts/services/payment_runs.py:262`, `backend/app/modules/accounts/services/payment_runs.py:264` |

Vouchers of a run are created through `create_voucher` without holding, so they post at once: the bank rules (active bank account with a ledger, paying account), the blocked-vendor rule, the payment-block rule, the deduction rules, the cash rule (not applicable to a bank account) and the period rules of sections 4.1 and 5.3 apply, and any failure rolls the whole run back, leaving it `approved` (`backend/app/modules/accounts/services/payment_runs.py:251`, `backend/app/modules/accounts/services/vouchers.py:329`).

Posting entries of an executed run, per vendor voucher: debit the vendor control account for cash + discounts; credit the bank ledger for cash; credit `discount_received` (4140) for the discounts. The credit set-off entries are allocations: a debit note adjusts the bill without a journal; an advance posts its clearing journal (section 7). A discount is credited in full with no GST reversal (reason `cash_discount` is not among the note-only reasons) (`backend/app/modules/accounts/services/vouchers.py:371`, `backend/app/modules/accounts/services/vouchers.py:373`, `backend/app/modules/accounts/services/vouchers.py:106`).

After execution the route writes the audit `executed` and raises the role event `payment_run_executed` ("Payment run <number> executed — upload the bank file"), whose message says to download the bank file from Finance > Payments > Payment runs and upload it to the bank (`backend/app/modules/accounts/routes/payment_proposals.py:185`, `backend/app/modules/accounts/routes/payment_proposals.py:186`, `backend/app/modules/accounts/routes/payment_proposals.py:189`). The success dialog says "<number> has been paid: one payment voucher per vendor is posted. Download the bank file to upload the transfers." (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:413`). The code does not send the money; it posts the books and writes a file. The actual bank transfer is made by uploading the file at the bank.

### 10.8 Cancelling a run

`POST .../cancel` with `reason`: an executed or cancelled run is refused ("Payment run <number> is already <status> — cancel its payment vouchers instead." for executed, "... nothing to do." for cancelled); a blank reason is refused ("Give the reason for cancelling the payment run."); a live approval request is cancelled first; the status becomes `cancelled`, `rejection_reason` holds the reason; audit `cancelled` (`backend/app/modules/accounts/routes/payment_proposals.py:198`, `backend/app/modules/accounts/routes/payment_proposals.py:199`, `backend/app/modules/accounts/routes/payment_proposals.py:201`, `backend/app/modules/accounts/routes/payment_proposals.py:202`, `backend/app/modules/accounts/routes/payment_proposals.py:203`, `backend/app/modules/accounts/routes/payment_proposals.py:204`, `backend/app/modules/accounts/routes/payment_proposals.py:206`). The screen dialog reads "Cancel <number>?" with "Nothing has been paid yet; the bills become free for another run." (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:391`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:392`). The Cancel button shows for any run that is not executed or cancelled, for a user with Cancel on `payment_runs` (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:280`).

### 10.9 Bank file

`GET /accounts/payment-proposals/{id}/bank-file` needs the feature `payment_runs.bank_file` export. The run must be `executed` ("Payment run <number> hasn't been executed yet — the bank file lists the posted payments.") (`backend/app/modules/accounts/routes/payment_proposals.py:211`, `backend/app/modules/accounts/routes/payment_proposals.py:213`, `backend/app/modules/accounts/services/payment_runs.py:368`, `backend/app/modules/accounts/services/payment_runs.py:370`, `backend/app/modules/accounts/services/payment_runs.py:371`).

The file is a CSV download named `<run number with "/" replaced by "-">-bank-upload.csv`. The columns, in order, are `payment_number`, `payment_date`, `mode`, `debit_account`, `beneficiary_name`, `beneficiary_account`, `ifsc`, `beneficiary_bank`, `amount`, `email`, `remarks`, `utr` (`backend/app/modules/accounts/routes/payment_proposals.py:218`, `backend/app/modules/accounts/routes/payment_proposals.py:225`, `backend/app/modules/accounts/routes/payment_proposals.py:227`). One row per posted voucher of the run (`backend/app/modules/accounts/services/payment_runs.py:374`):

| Column | Value | Source |
|---|---|---|
| `payment_number` | The voucher number | `backend/app/modules/accounts/services/payment_runs.py:388` |
| `payment_date` | ISO date | `backend/app/modules/accounts/services/payment_runs.py:388` |
| `mode` | The payment mode in upper case | `backend/app/modules/accounts/services/payment_runs.py:388` |
| `debit_account` | The paying bank account's number | `backend/app/modules/accounts/services/payment_runs.py:389` |
| `beneficiary_name`, `beneficiary_account`, `ifsc`, `beneficiary_bank` | From the approved bank copy on the run line, never from the live vendor | `backend/app/modules/accounts/services/payment_runs.py:378`, `backend/app/modules/accounts/services/payment_runs.py:389`, `backend/app/modules/accounts/services/payment_runs.py:390` |
| `amount` | Voucher amount to two decimals | `backend/app/modules/accounts/services/payment_runs.py:391` |
| `email` | The vendor's contact email | `backend/app/modules/accounts/services/payment_runs.py:392` |
| `remarks` | "<run number> <voucher number>", first 60 characters | `backend/app/modules/accounts/services/payment_runs.py:392` |
| `utr` | Empty | `backend/app/modules/accounts/services/payment_runs.py:392` |

Every cell passes through `safe_cell` so that no cell can run as a spreadsheet formula (`backend/app/modules/accounts/routes/payment_proposals.py:222`). A vendor with no approved copy blocks the file: "Payment run <number> has no approved bank details saved for vendor <name> (the run predates bank-detail locking). The bank file is blocked so a payment cannot go to an unchecked account - reverse these payments and run a new payment run so the bank details are saved and approved." A later edit of the vendor master does not block a re-download; the file still pays the approved account (`backend/app/modules/accounts/services/payment_runs.py:381`, `backend/app/modules/accounts/services/payment_runs.py:385`). The route writes the audit `exported` ("<user> downloaded the bank file of <number>."). There is no import of the bank's response into the runs; the `utr` column is empty and is entered on the voucher's reference field by hand (no code reads it back) (`backend/app/modules/accounts/routes/payment_proposals.py:223`).

The Bank file button shows only on an `executed` run and only with the feature (`frontend/src/app/dashboard/finance/payments/runs/page.tsx:277`).

### 10.10 Payment block on a bill

`PATCH /accounts/vendor-invoices/{id}/payment-block` with `payment_block` (true or false) and `reason` sets or clears the block. Blocking needs a reason: "Give the reason the bill is blocked for payment (e.g. 'short supply — debit note pending')." The route needs Edit on the `payments` tab; the dedicated feature "Block invoices for payment" was removed from the matrix on 2026-11-03 because no screen uses it (`backend/app/modules/accounts/routes/payment_proposals.py:230`, `backend/app/modules/accounts/routes/payment_proposals.py:234`, `backend/app/modules/accounts/routes/payment_proposals.py:238`, `backend/app/modules/accounts/routes/payment_proposals.py:239`, `backend/app/core/features/accounts.py:89`). The audit actions are `payment_block` and `payment_release`. The flag is read by voucher creation, allocation, run building, run line inclusion and run execution (sections 4.1, 6 and 10). The API client has a method for it (`setPaymentBlock`) but no screen calls it (`frontend/src/lib/financePaymentsApi.ts:29`). The route does not check the bill's status; a bill can be blocked in any status. The reason is cleared when the block is released (`backend/app/modules/accounts/routes/payment_proposals.py:241`).

## 11. MSME dues

### 11.1 Rules

The MSME rules come from the MSMED Act 2006 sections 15 and 16 and Income-tax section 43B(h) (`backend/app/modules/accounts/services/msme.py:1`). The constants are `STATUTORY_LIMIT_DAYS` = 45 and `NO_AGREEMENT_DAYS` = 15 (`backend/app/modules/accounts/services/msme.py:27`, `backend/app/modules/accounts/services/msme.py:28`).

| Rule | Behaviour | Source |
|---|---|---|
| Which vendors | Vendors with an `msme_category` (micro, small, medium); the category fields and their validation are in [vendors-and-vendor-documents.md](vendors-and-vendor-documents.md) | `backend/app/modules/accounts/services/msme.py:78`, `backend/app/modules/accounts/services/msme.py:79` |
| Statutory pay-by | Bill date + limit days. Limit days = the vendor's payment days capped at 45, or 15 when payment days is blank or not above 0 | `backend/app/modules/accounts/services/msme.py:66`, `backend/app/modules/accounts/services/msme.py:69`, `backend/app/modules/accounts/services/msme.py:71`, `backend/app/modules/accounts/services/msme.py:100` |
| Day count basis | From the bill date, used as the proxy for the day of acceptance of the goods | `backend/app/modules/accounts/services/msme.py:13` |
| Covered by 43B(h) | Micro or small, and the activity is not `trader` | `backend/app/modules/accounts/services/msme.py:74`, `backend/app/modules/accounts/services/msme.py:75` |
| Open bills | The posted vendor bills with an amount due of the MSME vendors, as returned by `open_documents` (for a past `as_of` date, the position on that date) | `backend/app/modules/accounts/services/msme.py:82`, `backend/app/modules/accounts/services/msme.py:87`, `backend/app/modules/accounts/services/outstanding.py:46` |

The bill's own `due_date` is not used by the MSME functions; only the bill date and the vendor's payment days are. The vendor field `msme_valid_from` is stored but is not read by any MSME function (`backend/app/modules/accounts/models/vendor.py:80`, `backend/app/modules/accounts/services/msme.py:82`).

### 11.2 Routes

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/msme/alerts` | Feature `outstanding.msme_dues` view | Open MSME bills with pay-by date and status. Query `as_of` (date) and `warn_days` (0 to 45, default 7) | `backend/app/modules/accounts/routes/msme.py:16`, `backend/app/modules/accounts/routes/msme.py:17`, `backend/app/modules/accounts/routes/msme.py:18` |
| `GET /accounts/msme/43bh` | Feature `outstanding.msme_dues` view | Section 43B(h) statement for a financial year. Query `fy_start_year` (for example 2025 for FY 2025-26) | `backend/app/modules/accounts/routes/msme.py:22`, `backend/app/modules/accounts/routes/msme.py:23`, `backend/app/modules/accounts/routes/msme.py:24` |

The feature `msme_dues` is a sub-tab of the Outstanding tab: "The MSME Dues page: MSME vendor bills nearing / past the 45-day limit and the section 43B(h) disallowance." (`backend/app/core/features/accounts_b.py:110`, `backend/app/core/features/accounts_b.py:111`). Neither route applies a data scope; aggregate reports are not scoped (`backend/app/modules/accounts/access.py:10`).

### 11.3 Alerts

`open_bill_alerts` returns for each open bill of an MSME vendor: vendor id, code and name, category, Udyam number, invoice id and number, invoice date, amount due, `limit_days`, `pay_by`, `days_outstanding` (as-of date minus bill date), `days_left` (pay-by minus as-of date) and `status` (`backend/app/modules/accounts/services/msme.py:91`, `backend/app/modules/accounts/services/msme.py:103`). The status is `breached` when `days_left` is below 0, `due_soon` when it is at most `warn_days`, otherwise `ok` (`backend/app/modules/accounts/services/msme.py:102`). Rows are sorted by days left, then vendor name. The summary has `breached_count`, `breached_amount` and `due_soon_count` (`backend/app/modules/accounts/services/msme.py:108`, `backend/app/modules/accounts/services/msme.py:109`).

### 11.4 The 43B(h) statement

`report_43bh` takes the financial year starting 1 April of `fy_start_year` and ending 31 March of the next year (`backend/app/modules/accounts/services/msme.py:115`, `backend/app/modules/accounts/services/msme.py:119`). It reads the open bills as of 31 March when that date is past, else as of today. Bills dated after 31 March are skipped. For each remaining bill:

| Case | Result | Source |
|---|---|---|
| Not covered (medium enterprise or trader) | Listed under `excluded` with the reason "Medium enterprise — outside 43B(h)" or "Trader — outside 43B(h)" | `backend/app/modules/accounts/services/msme.py:137`, `backend/app/modules/accounts/services/msme.py:138`, `backend/app/modules/accounts/services/msme.py:139` |
| Covered and pay-by date on or before 31 March | Listed under `rows` as disallowed, with `unpaid_at_year_end` (the amount due) and `days_beyond_limit` = 31 March minus pay-by | `backend/app/modules/accounts/services/msme.py:140`, `backend/app/modules/accounts/services/msme.py:141`, `backend/app/modules/accounts/services/msme.py:136` |
| Covered and pay-by date after 31 March | Not listed | `backend/app/modules/accounts/services/msme.py:140` |

`total_disallowed` is the sum of the listed rows. The report note reads: "Disallowed under sec. 43B(h) for this year; deductible in the year of actual payment. Bills whose pay-by date falls after 31 March are not listed — they are allowed if paid within the limit." (`backend/app/modules/accounts/services/msme.py:144`, `backend/app/modules/accounts/services/msme.py:146`, `backend/app/modules/accounts/services/msme.py:147`). The financial year label is "<year>-<yy>" (`backend/app/modules/accounts/services/msme.py:143`).

Route rules for the year: with no `fy_start_year` the default is the previous financial year. A year before 2023 is refused: "Sec. 43B(h) applies from FY 2023-24 (AY 2024-25) — pick 2023 or later." A future year is refused: "FY <year>-<yy> hasn't started yet — pick the current or a past year." (`backend/app/modules/accounts/routes/msme.py:26`, `backend/app/modules/accounts/routes/msme.py:27`, `backend/app/modules/accounts/routes/msme.py:28`, `backend/app/modules/accounts/routes/msme.py:29`, `backend/app/modules/accounts/routes/msme.py:30`).

### 11.5 Screen

The page "MSME Dues" has the sub-title "Micro, small and medium suppliers (Udyam) must be paid within the agreed days — at most 45 days from acceptance, 15 if nothing is agreed. Set the MSME category on the vendor in Procurement › Vendors." and the Outstanding sub-navigation (`frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:61`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:62`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:63`). Without the feature, the warning reads "You don't have view permission on MSME dues (Finance & Accounting › Receivables & Payables › MSME dues). Ask an admin to grant it in Organization › Role & Permissions." (`frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:64`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:66`).

| Block | Content | Source |
|---|---|---|
| Cards | "Bills past the limit", "Amount past the limit", "Due within 7 days". The cards filter the bill table when clicked (clicking again clears) | `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:73`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:74`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:75`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:55` |
| "Open MSME bills — 45-day limit" | Columns Vendor, Category, Bill, Bill date, Pay by (with the limit in days), Days left, Amount due, Status. Status labels "Past 45-day limit", "Due soon", "Within limit" | `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:80`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:84`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:22` |
| "Sec. 43B(h) statement" | A financial year picker (FY 2023-24 onward, default the previous year), the disallowed total, an info banner with the note and "Medium enterprises and traders are listed separately — outside 43B(h).", and a table Vendor, Udyam, Bill, Bill date, Pay by, Days beyond, "Unpaid at 31 March" | `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:105`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:113`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:117`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:33`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:56` |

Empty texts: "No open bills of MSME suppliers.", "No bills in this group. Click the highlighted card again to show all bills." and "Nothing disallowed for this year." (`frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:89`, `frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:122`). The excluded (medium and trader) rows returned by the API are not shown in a table; only the banner mentions them.

MSME dues are informational. No payment, payment-run or posting code reads the MSME limit: a run does not prioritise MSME bills and a breached bill is not blocked. No scheduled job or notification event for MSME dues exists: a search for `msme`, `payment_run`, `payment_proposal` and `vendor_invoice` in `backend/app/core/jobs.py` and `backend/app/core/notification_events.py` found nothing, and `backend/app/core/events/accounts.py` registers no MSME event.

## 12. Who can do what

Permission keys follow `accounts:<tab>:<action>` for tab actions and `accounts:<tab>.<feature>:<action>` for feature actions.

| Action | Permission | Extra rules | Data scope | Source |
|---|---|---|---|---|
| See vouchers | `accounts:payments:view` | | Vouchers in the user's scope. A role with no scope sees own and assigned records | `backend/app/modules/accounts/routes/payments.py:145`, `backend/app/modules/accounts/routes/payments.py:147` |
| Record a voucher or an advance | `accounts:payments:create` | A vendor payment cannot name a bill the user recorded | Own record | `backend/app/modules/accounts/routes/payments.py:311`, `backend/app/modules/accounts/routes/payments.py:318` |
| Approve a vendor payment | `accounts:payments:approve` (stage 1), then a Director (stage 2) | The maker cannot approve | Scope applies to who is told | `backend/app/modules/accounts/access.py:618`, `backend/app/modules/accounts/access.py:619` |
| Allocate or remove an allocation | `accounts:payments.allocation:edit` | The recorder of a bill cannot settle it with a voucher | Source document in scope | `backend/app/modules/accounts/routes/payments.py:388`, `backend/app/modules/accounts/routes/payments.py:393` |
| Cancel a posted voucher | `accounts:payments.cancellation:cancel` | Not reconciled; reason required | Voucher in scope | `backend/app/modules/accounts/routes/payments.py:429`, `backend/app/modules/accounts/routes/payments.py:432` |
| See the Advances & write-offs page | `accounts:payments.advances:view` (or Outstanding view) | | None | `frontend/src/app/dashboard/finance/payments/advances/page.tsx:50` |
| Write off, cancel a write-off | `accounts:payments.write_offs:create`, `...:cancel` (view for the list) | Above the tolerance, `payments` Approve | None | `backend/app/modules/accounts/routes/payments.py:222`, `backend/app/modules/accounts/routes/payments.py:253` |
| Block or release a bill | `accounts:payments:edit` | Reason to block | None | `backend/app/modules/accounts/routes/payment_proposals.py:234` |
| Build, edit lines, submit, cancel a run | `accounts:payment_runs:create`, `edit`, `submit`, `cancel` | | None (runs are not scoped) | `backend/app/modules/accounts/routes/payment_proposals.py:105`, `backend/app/modules/accounts/routes/payment_proposals.py:131`, `backend/app/modules/accounts/routes/payment_proposals.py:142`, `backend/app/modules/accounts/routes/payment_proposals.py:196` |
| Approve a run | `accounts:payment_runs:approve` (stage 1), then a Director (stage 2) | The maker of the run cannot approve | None | `backend/app/modules/accounts/access.py:630`, `backend/app/modules/accounts/access.py:631` |
| Execute a run | `accounts:payment_runs.execution:create` | The executor must not have recorded any bill in the run; vendor bank details unchanged since approval | None | `backend/app/modules/accounts/routes/payment_proposals.py:181`, `backend/app/modules/accounts/services/payment_runs.py:217` |
| Download the bank file | `accounts:payment_runs.bank_file:export` | Run executed | None | `backend/app/modules/accounts/routes/payment_proposals.py:213` |
| See MSME dues | `accounts:outstanding.msme_dues:view` | | None | `backend/app/modules/accounts/routes/msme.py:18` |

The tab `payments` has the workflow actions (view, create, edit, delete, approve, reject, export, print); the tab `payment_runs` has the workflow actions plus submit and cancel (`backend/app/core/permission_registry.py:269`, `backend/app/core/permission_registry.py:270`). Feature definitions: `payments` features allocation (view, edit), write_offs (view, create mapped to edit, cancel mapped to reject), cancellation (view, cancel mapped to reject), advances (a sub-tab, view), proof (supporting documents); `payment_runs` features execution (view, create) and bank_file (view, export) (`backend/app/core/features/accounts.py:78`, `backend/app/core/features/accounts.py:98`). The features inherit the legacy tab action until a role customises them (`backend/app/core/features/accounts.py:6`).

Payment runs are not a data-scoped record, while vouchers are registered as scoped with owner `created_by_id` (`backend/app/modules/accounts/access.py:96`).

## 13. Links to other modules

| Module | Link | Source |
|---|---|---|
| Finance - vendors | Vendor status, bank details (with the two-person change control), early-payment discount percent, control ledger, MSME fields | `backend/app/modules/accounts/services/payment_runs.py:111`, `backend/app/modules/accounts/services/payment_runs.py:346` |
| Finance - vendor bills | The bills settled; their `amount_due`, `amount_paid`, `payment_status`, `payment_block` | `backend/app/modules/accounts/services/vouchers.py:534` |
| Finance - debit notes | A posted debit note is a credit set off by allocation or in a run | `backend/app/modules/accounts/services/payment_runs.py:61`, `backend/app/modules/accounts/services/vouchers.py:623` |
| Finance - bank | Paying account, book balance, reconciliation status of the voucher | [banking-and-reconciliation.md](banking-and-reconciliation.md); `backend/app/modules/accounts/models/payment_transaction.py:102` |
| Finance - ledger | Posting through the single ledger engine; period and year locks | `backend/app/modules/accounts/service.py:199` |
| Procurement | An advance is linked to a purchase order (status not draft, cancelled, rejected; vendor must match) | `backend/app/modules/accounts/services/vouchers.py:194` |
| Approval engine | Types `accounts.payment_voucher` and `accounts.payment_run` | `backend/app/modules/accounts/access.py:606`, `backend/app/modules/accounts/access.py:622` |
| Organization | The Director flag (key `is_partner`; the Senior manager flag is `is_director`: the labels changed, the keys did not) decides the final approver; Approval Workflows can switch a type off | `backend/app/modules/organization/services/approval_engine.py:500`, `backend/app/modules/accounts/services/payment_runs.py:280` |

## 14. Code observations

1. **No TDS.** A vendor payment has no withholding-tax deduction, rate or ledger. TDS appears only as an example in a permission description (section 5.4).
2. **Allocation checks run late.** At record time the voucher checks only that cash allocations do not exceed the amount, the payment block, and deductions; it does not check that an allocated bill is posted, belongs to the vendor, or has enough due. Those checks run when the approver's decision posts the voucher, so a bad allocation shows up as an error to the approver and the voucher stays pending (`backend/app/modules/accounts/services/vouchers.py:272`, `backend/app/modules/accounts/services/vouchers.py:426`, `backend/app/modules/accounts/services/vouchers.py:591`, `backend/app/modules/accounts/services/vouchers.py:603`).
3. **Allocation hint is stale for advances.** The allocate dialog says "only the bill-wise status changes, the journal entry stays as it is", but an advance posts a clearing journal (Dr vendor control, Cr supplier advance) when it is adjusted (`frontend/src/app/dashboard/finance/payments/page.tsx:1148`, `backend/app/modules/accounts/services/vouchers.py:664`).
4. **Unallocated money on a normal payment is not on the advance ledger.** The form calls it "an advance", but it is a debit balance on the vendor control account, unlike a flagged advance, which uses `supplier_advance` (`frontend/src/app/dashboard/finance/payments/page.tsx:444`, `backend/app/modules/accounts/services/vouchers.py:371`).
5. **Run vouchers skip per-voucher approval.** Executing a run posts its vouchers at once; the run's own two-stage approval stands in. The guard refuses execution only when the run approval is switched off while voucher approval is on; it does not refuse when both are off, in which case a run posts with no approval (`backend/app/modules/accounts/services/payment_runs.py:273`, `backend/app/modules/accounts/services/payment_runs.py:280`).
6. **Discount base is the pre-GST amount.** The early-payment discount is a flat percentage of `invoice_amount` (taxable value) and is credited in full to the discount ledger; no GST adjustment is made, and the vendor's discount percent has no screen (`backend/app/modules/accounts/service.py:927`, `backend/app/modules/accounts/services/payment_runs.py:125`).
7. **Credits in a run are pooled, not matched.** Credit set-off is totalled per vendor and spread across the vendor's bills in order; it is not tied to a specific bill or a specific debit note until execution (`backend/app/modules/accounts/services/payment_runs.py:117`, `backend/app/modules/accounts/services/payment_runs.py:227`).
8. **The payment block has no screen.** The endpoint and the API-client method exist; the feature was removed from the matrix. A bill can therefore be blocked only by calling the API (`backend/app/core/features/accounts.py:89`, `frontend/src/lib/financePaymentsApi.ts:29`).
9. **The pay-invoice route is unused.** `POST /accounts/payments/pay-invoice` has no screen caller, and the matching service function `post_payment` is not called by any route (`frontend/src/lib/api.ts:3053`, `backend/app/modules/accounts/service.py:935`).
10. **Write-off refusal text names the customer receipt.** The 403 message advises recording "the deduction on the customer's receipt", also when the write-off is on a vendor bill (`backend/app/modules/accounts/routes/payments.py:240`).
11. **Run status `draft` after a withdrawn approval.** Withdrawing the approval request from the panel puts the run back to `draft`, while the cancel route sets `cancelled` after the engine has already moved it to `draft` (`backend/app/modules/accounts/access.py:601`, `backend/app/modules/accounts/routes/payment_proposals.py:203`, `backend/app/modules/accounts/routes/payment_proposals.py:204`).
12. **MSME limit label is fixed at 45 days.** The status "Past 45-day limit" and the heading "Open MSME bills — 45-day limit" are shown even when a vendor's limit is 15 days (no agreed payment days) or a smaller number (`frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:22`, `backend/app/modules/accounts/services/msme.py:66`).
13. **MSME dues do not feed payments.** No run, voucher or notification uses the MSME limit (section 11.5).
14. **Payment runs are not data-scoped.** Any user with View on `payment_runs` lists every run, while vouchers are scoped (`backend/app/modules/accounts/routes/payment_proposals.py:92`, `backend/app/modules/accounts/access.py:96`).
15. **Run mode list includes `upi` and `dd` in the API but not on the screen.** The API accepts every mode except cash; the screen offers NEFT, RTGS, IMPS and Cheque (`backend/app/modules/accounts/services/payment_runs.py:82`, `frontend/src/app/dashboard/finance/payments/runs/page.tsx:53`). A run in mode Cheque is created without any cheque number, because the run voucher creation passes none and the voucher rule "Enter the cheque number for a cheque payment." applies to every voucher; a cheque-mode run therefore fails at execution (`backend/app/modules/accounts/services/vouchers.py:240`, `backend/app/modules/accounts/services/payment_runs.py:251`).
16. **The vendor bank copy is compared at execution only by account number and IFSC.** A change in account holder or bank name does not stop execution (`backend/app/modules/accounts/services/payment_runs.py:207`).
17. **The `employee` voucher type** is reserved and refused by the service, though the model and the type map keep it (`backend/app/modules/accounts/services/vouchers.py:34`, `backend/app/modules/accounts/services/vouchers.py:228`).

18. **The own-claim payment block has no admin exemption.** `pay` refuses when the claim's employee is the person recording the payment, whatever the role (`backend/app/modules/hr/services/expense_posting.py:103`). The owner decision of 2026-12-05 exempts an admin from own-record and four-eyes blocks (an admin is still not an approver by being admin); this function does not do so. Likewise the maker-checker rule of vendor payments is the approval engine's, which does not exempt admins (`backend/app/modules/organization/services/approval_engine.py:1015`).

## 15. Not built or switched off

- No file import of the bank's payment response or UTR into a run; the `utr` column of the bank file is empty (section 10.9).
- No direct bank integration or API payment: the portal produces a CSV to be uploaded at the bank (`backend/app/modules/accounts/routes/payment_proposals.py:211`).
- No TDS deduction on vendor payments (section 5.4).
- No UI for the per-bill payment block (observation 8).
- No MSME-driven prioritisation, block or alert on payment (observation 13).
- No scheduled job for payment runs or MSME alerts: the same search of `backend/app/core/jobs.py` and `backend/app/core/notification_events.py` found nothing, and `backend/app/core/events/accounts.py` has only the events listed in section 10.6.

## 16. Open questions

1. Is a cheque-mode payment run meant to work? The screen offers "Cheque" for a run, but no cheque number is carried to the run vouchers (observation 15).
2. What are the live values of `expense_payment_approval_limit`, `receipt_writeoff_approval_limit`, `small_difference_tolerance` and the proof settings? The code shows defaults of 0, 1000, 10, off and 0.
3. Are the Finance approver and Director stages of the vendor payment and run workflows unchanged in production, and is the "Payment run (proposal)" workflow switched on? The execution guard depends on it.
4. Should MSME breach status feed payment runs or notifications? The code reads the limit only on the MSME page.
5. No debit-note document exists in this folder. Debit notes feed the credit set-off here; where are they to be documented?
