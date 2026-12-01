---
doc_id: ERP-MOD-FIN-008
title: Finance - Customer invoicing and billing
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance users, approvers, administrators, developers
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/ar_transactions.py, backend/app/modules/accounts/routes/sales_billing.py, backend/app/modules/accounts/services/billing.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/models/ar_transaction.py, backend/app/modules/accounts/models/tax_line.py, backend/app/modules/accounts/schemas/ar_transaction.py, backend/app/modules/accounts/services/gst.py, backend/app/modules/accounts/services/fiscal.py, backend/app/modules/accounts/access.py, backend/app/core/features/accounts.py, backend/app/core/permission_registry.py, frontend/src/app/dashboard/finance/sales/page.tsx, frontend/src/components/finance/SalesBillingDue.tsx, frontend/src/components/finance/FinanceNav.tsx
---

# Finance - Customer invoicing and billing

This document covers the sales (tax) invoice that Finance raises to a customer: drafting it, approval, numbering, posting to the ledger, the e-invoice and e-way bill fields, cancelling a draft, collecting a receipt against it from the invoice screen, and the historic "Create from sales order" milestone billing. Credit notes, collections, credit limits and disputes are in [receivables-and-collections.md](receivables-and-collections.md). The GST calculation helpers and the GST returns are in [gst-and-tax.md](gst-and-tax.md). Permissions, scope, approvals and notifications of the whole Finance module are in [finance-settings-and-access.md](finance-settings-and-access.md). Receipt vouchers and allocations are in [payments-and-payment-runs.md](payments-and-payment-runs.md). Vendor-side invoices are in [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

This is the invoicing part of the last step of the core flow, Finance. A sales invoice is a row of `ar_transactions` with its lines in `ar_transaction_lines`; it is addressed to a CRM organization (the customer) (`backend/app/modules/accounts/models/ar_transaction.py:25`, `backend/app/modules/accounts/models/ar_transaction.py:29`, `backend/app/modules/accounts/models/ar_transaction.py:85`). Once posted it creates the receivable that Outstanding, Collections and Credit Management read ([receivables-and-collections.md](receivables-and-collections.md)).

Sales Orders were retired on 2026-10-30. The route that bills a milestone of an old sales order stays only so that historic orders can still be invoiced until they are closed (`backend/app/modules/accounts/routes/sales_billing.py:1`, `backend/app/modules/accounts/routes/sales_billing.py:5`). Sales invoice drafts are created by several callers of `create_ar_transaction`, not only by the Sales Invoices form: the form itself (no reference type), historic sales-order billing (section 9), service-request billing, service-contract billing and the sale of a fixed asset (section 14). Opening-balance invoices are inserted already posted by the opening-balance service (`backend/app/modules/accounts/routes/ar_transactions.py:106`, `backend/app/modules/erp/billing.py:212`, `backend/app/modules/erp/contracts.py:416`, `backend/app/modules/accounts/services/asset_accounting.py:447`, `backend/app/modules/accounts/services/opening.py:103`).

## 2. Screens and tabs

Finance has one top navigation row. The Sales tab opens `/dashboard/finance/sales` and shows when the user may view Sales Invoices or Credit Notes (`frontend/src/components/finance/FinanceNav.tsx:20`). The old `/dashboard/finance/ar-ap` page only redirects to `/dashboard/finance/purchase` (`frontend/src/app/dashboard/finance/ar-ap/page.tsx:6`, `frontend/src/app/dashboard/finance/ar-ap/page.tsx:11`).

The page header reads "Sales" with the subtitle "Raise GST tax invoices to customers (CRM organizations), record e-invoice / e-way bill details, and issue credit notes for returns and rate differences." (`frontend/src/app/dashboard/finance/sales/page.tsx:180`). A warning banner repeats the set-up warnings of the Finance set-up call, for example a missing company GSTIN (`frontend/src/app/dashboard/finance/sales/page.tsx:182`, `backend/app/modules/accounts/routes/account_setup.py:50`).

| Screen / tab | Purpose | Main actions | Source |
|---|---|---|---|
| Sales > Sales Invoices | List of sales invoices with filters, expandable detail, approval panel | "+ New sales invoice", "Submit for approval", "Issue / Post", "Cancel", "E-invoice / e-way bill", "Receive" | `frontend/src/app/dashboard/finance/sales/page.tsx:55`, `frontend/src/app/dashboard/finance/sales/page.tsx:199` |
| Sales > Billing Due | Historic sales-order billing milestones waiting for an invoice | "Create invoice" per milestone, which opens a "Create draft invoice" sheet | `frontend/src/components/finance/SalesBillingDue.tsx:37`, `frontend/src/components/finance/SalesBillingDue.tsx:122` |
| Sales > Credit Notes | Credit notes against issued invoices | Described in [receivables-and-collections.md](receivables-and-collections.md) | `frontend/src/app/dashboard/finance/sales/page.tsx:677` |
| New sales invoice form | Full-page form that replaces the list ("← Back" returns) | "Save draft" | `frontend/src/app/dashboard/finance/sales/page.tsx:247`, `frontend/src/app/dashboard/finance/sales/page.tsx:484`, `frontend/src/app/dashboard/finance/sales/page.tsx:573` |
| E-invoice / e-way bill sheet | Records IRN, acknowledgement and e-way bill details | "Save details" | `frontend/src/app/dashboard/finance/sales/page.tsx:399`, `frontend/src/app/dashboard/finance/sales/page.tsx:435` |

The sub-tabs available to a user depend on their permissions. Sales Invoices and Billing Due follow the Sales Invoices tab, Credit Notes follows the Credit Notes tab (`frontend/src/app/dashboard/finance/sales/page.tsx:58`). Billing Due shows only to a user who holds both the Billing Due tab feature (view) and the Bill from sales order feature (create) (`frontend/src/app/dashboard/finance/sales/page.tsx:159`).

### List columns and filters

The Sales Invoices list shows Invoice no., Date, Due, Customer, GSTIN, POS, Taxable (₹), Tax (₹), Total (₹), Due (₹), Overdue, E-docs and Status, plus an action column (`frontend/src/app/dashboard/finance/sales/page.tsx:290`, `frontend/src/app/dashboard/finance/sales/page.tsx:293`). A draft shows "Draft" instead of its temporary number (`frontend/src/app/dashboard/finance/sales/page.tsx:304`). Under tax it names "IGST" or "CGST + SGST" (`frontend/src/app/dashboard/finance/sales/page.tsx:316`). A customer without a GSTIN shows "Unregistered" (`frontend/src/app/dashboard/finance/sales/page.tsx:311`). E-docs shows an "IRN" badge when an IRN is recorded and an "EWB" badge when an e-way bill number is recorded (`frontend/src/app/dashboard/finance/sales/page.tsx:323`, `frontend/src/app/dashboard/finance/sales/page.tsx:324`). The Due and Overdue columns show a value only for an issued invoice (Due) and when days overdue is above zero (Overdue) (`frontend/src/app/dashboard/finance/sales/page.tsx:319`, `frontend/src/app/dashboard/finance/sales/page.tsx:320`).

The filter menu offers Status (Draft, Issued, Cancelled), Collection (Uncollected, Part received, Overdue, Received) and Customer (`frontend/src/app/dashboard/finance/sales/page.tsx:276`, `frontend/src/app/dashboard/finance/sales/page.tsx:277`, `frontend/src/app/dashboard/finance/sales/page.tsx:278`). The list shows the data-scope note of the module (`frontend/src/app/dashboard/finance/sales/page.tsx:286`).

A row opens a detail area with the approval panel, the line table, "Customer & amounts", "E-invoice / e-way bill", "Receipt history" (issued invoices, and only for a user who may see the Receipts against the invoice feature) and the "Supporting documents" panel (`frontend/src/app/dashboard/finance/sales/page.tsx:358`, `frontend/src/app/dashboard/finance/sales/page.tsx:361`, `frontend/src/app/dashboard/finance/sales/page.tsx:371`, `frontend/src/app/dashboard/finance/sales/page.tsx:377`, `frontend/src/app/dashboard/finance/sales/page.tsx:384`). The line table shows HSN/SAC, quantity, rate, discount, taxable value, GST % and the tax (IGST, or CGST + SGST) with the ledger of each line (`frontend/src/app/dashboard/finance/sales/page.tsx:97`).

### Row actions

| Button | Shown when | What it calls | Source |
|---|---|---|---|
| "Submit for approval" | Draft, not already in approval, user has Submit on Sales Invoices | `POST /accounts/ar-transactions/{id}/submit` | `frontend/src/app/dashboard/finance/sales/page.tsx:337` |
| "Issue / Post" | Draft, user did not draft it, user has Approve | `POST /accounts/ar-transactions/{id}/post` | `frontend/src/app/dashboard/finance/sales/page.tsx:340`, `frontend/src/app/dashboard/finance/sales/page.tsx:342` |
| "Posted by another finance user (maker-checker)" (text, hover "You drafted this invoice, so a different finance user must issue it.") | Draft drafted by the logged-in user | none | `frontend/src/app/dashboard/finance/sales/page.tsx:341` |
| "Cancel" | Draft and the user may delete it (Delete on the tab and own record) | `POST /accounts/ar-transactions/{id}/cancel` with a reason | `frontend/src/app/dashboard/finance/sales/page.tsx:343` |
| "E-invoice / e-way bill" | Not cancelled and the user holds the E-invoice details feature (edit) | `PATCH /accounts/ar-transactions/{id}/e-invoice` | `frontend/src/app/dashboard/finance/sales/page.tsx:346` |
| "Receive" | Issued, amount due above 0.005, user has Create on Payments & Receipts | Link to `/dashboard/finance/payments` pre-filled with the customer | `frontend/src/app/dashboard/finance/sales/page.tsx:349` |

The cancel dialog is titled "Cancel this draft invoice?" with the subtitle "Only a draft can be cancelled — it never received a tax-invoice number." and the text "No gap is left in the series. An issued tax invoice is corrected with a credit note." (`frontend/src/app/dashboard/finance/sales/page.tsx:253`, `frontend/src/app/dashboard/finance/sales/page.tsx:254`, `frontend/src/app/dashboard/finance/sales/page.tsx:255`).

## 3. Workflow and statuses

### Invoice status

The status values are fixed in code: `pending`, `posted`, `cancelled` (`backend/app/modules/accounts/models/ar_transaction.py:11`). The screen labels them "Draft", "Issued" and "Cancelled" (`frontend/src/app/dashboard/finance/sales/page.tsx:48`).

| From | To | Who / what triggers it | Source |
|---|---|---|---|
| (new) | `pending` | Create (a draft with a temporary number `DRAFT-<12 hex>`) | `backend/app/modules/accounts/service.py:1031`, `backend/app/modules/accounts/models/ar_transaction.py:81` |
| `pending` | `posted` | The last approval stage is approved; the invoice is numbered and posted | `backend/app/modules/accounts/access.py:405`, `backend/app/modules/accounts/service.py:1109` |
| `pending` | `cancelled` | "Cancel" on a draft, with a reason | `backend/app/modules/accounts/service.py:1127` |
| `pending` | `cancelled` | An approver rejects it ("Rejected by <name>: <reason>") | `backend/app/modules/accounts/access.py:414` |
| `posted` | (none) | A posted invoice cannot be cancelled or edited; it is corrected with a credit note | `backend/app/modules/accounts/service.py:1120` |

A rejected invoice becomes `cancelled` and keeps its temporary `DRAFT-` number, because a number is issued only at posting (`backend/app/modules/accounts/access.py:415`, `backend/app/modules/accounts/access.py:416`, `backend/app/modules/accounts/service.py:1089`).

```mermaid
stateDiagram-v2
    [*] --> pending: Create (draft, DRAFT- number)
    pending --> pending: Submit for approval
    pending --> posted: final approval (SI number issued, journal posted)
    pending --> cancelled: Cancel (reason) or approver rejects
    posted --> [*]: corrected only by a credit note
```

### Collection status

`collection_status` is stored as `pending`, `partial` or `collected`; the model also lists `overdue` as a value (`backend/app/modules/accounts/models/ar_transaction.py:10`). Each settlement (receipt, advance, credit note, write-off) changes `amount_received`, `amount_due` and the status: `collected` when the amount due reaches zero, `partial` when something was received, otherwise `pending` (`backend/app/modules/accounts/services/vouchers.py:540`, `backend/app/modules/accounts/services/vouchers.py:541`, `backend/app/modules/accounts/services/vouchers.py:542`).

"Overdue" is derived on read and never stored: an issued invoice with more than 0.005 due and a due date before today shows `overdue` (`backend/app/modules/accounts/routes/ar_transactions.py:48`, `backend/app/modules/accounts/routes/ar_transactions.py:49`). The screen labels are "Uncollected", "Part received", "Received" and "Overdue" (`frontend/src/app/dashboard/finance/sales/page.tsx:51`). The response also carries `days_outstanding` (days since the invoice date) and `days_overdue` (days since the due date, never below zero), both only for an issued invoice that still has an amount due (`backend/app/modules/accounts/routes/ar_transactions.py:42`, `backend/app/modules/accounts/routes/ar_transactions.py:46`, `backend/app/modules/accounts/routes/ar_transactions.py:47`, `backend/app/modules/accounts/service.py:1157`).

The list filter on collection status works the same way. "overdue" selects issued invoices with an amount due above 0.005 and a due date before today. "pending" and "partial" additionally leave out any row that would be shown as overdue, so a row never appears under two filters (`backend/app/modules/accounts/routes/ar_transactions.py:67`, `backend/app/modules/accounts/routes/ar_transactions.py:72`, `backend/app/modules/accounts/routes/ar_transactions.py:74`).

### Approval state

Next to the status a draft shows an approval badge built from the latest approval request of the invoice: `approval_status`, `approval_stage`, `approval_request_id` (`backend/app/modules/accounts/schemas/ar_transaction.py:108`, `backend/app/modules/accounts/access.py:199`). The badge shows only while the invoice is a draft (`frontend/src/app/dashboard/finance/sales/page.tsx:331`).

## 4. Drafting a sales invoice

`POST /accounts/ar-transactions` needs Create on Sales Invoices. The route calls `create_ar_transaction`, writes the audit entry "<user> drafted a sales invoice for <total>." and commits (`backend/app/modules/accounts/routes/ar_transactions.py:99`, `backend/app/modules/accounts/routes/ar_transactions.py:103`, `backend/app/modules/accounts/routes/ar_transactions.py:106`, `backend/app/modules/accounts/routes/ar_transactions.py:107`). `create_ar_transaction` runs these steps in order (`backend/app/modules/accounts/service.py:963`).

1. The customer must exist as a CRM organization (400 "Customer not found.") (`backend/app/modules/accounts/service.py:983`, `backend/app/modules/accounts/service.py:985`).
2. A financial year must cover the invoice date (`backend/app/modules/accounts/service.py:986`, `backend/app/modules/accounts/services/fiscal.py:41`). When no year covers it the error reads "No financial year covers <date>. Ask an admin to add it under Company Info > Financial Years before posting on that date." (`backend/app/modules/accounts/services/fiscal.py:51`).
3. The customer's GSTIN is normalised and validated; a bad GSTIN stops the draft with "Customer '<name>': <reason> Fix it under CRM > Organizations before invoicing." A blank GSTIN is allowed (B2C) (`backend/app/modules/accounts/service.py:988`, `backend/app/modules/accounts/service.py:991`, `backend/app/modules/accounts/services/gst.py:41`).
4. The company's GST state must be known; otherwise "The company's GST state isn't known, so CGST/SGST vs IGST can't be decided. Enter the company GSTIN under Company Info > Legal & Tax." (`backend/app/modules/accounts/service.py:992`, `backend/app/modules/accounts/services/gst.py:98`).
5. The place of supply is the value sent, else the state of the customer's GSTIN, else the customer's state name. If none is known: "Customer '<name>' has no GSTIN or state, so the place of supply (and CGST/SGST vs IGST) can't be decided. Add it under CRM > Organizations, or enter the place of supply on the invoice." A value that is not a GST state code gives "'<code>' is not a GST state code." (`backend/app/modules/accounts/service.py:993`, `backend/app/modules/accounts/service.py:994`, `backend/app/modules/accounts/service.py:1000`).
6. The invoice is inter-state when the place of supply differs from the company state (`backend/app/modules/accounts/service.py:1002`).
7. The currency and rate are resolved (section 5.4) (`backend/app/modules/accounts/service.py:1004`).
8. With line items: a blank ledger on a line becomes the default sales ledger, a blank description becomes "Sale", and the GST split is computed from each line's GST rate, checked against the active GST rates (`backend/app/modules/accounts/service.py:1008`, `backend/app/modules/accounts/service.py:1011`, `backend/app/modules/accounts/service.py:1012`, `backend/app/modules/accounts/service.py:1013`). Without line items the legacy single-amount payload is used (section 5.5). With neither: "Add at least one invoice line (item/description, quantity, rate, GST rate)." (`backend/app/modules/accounts/service.py:1015`, `backend/app/modules/accounts/service.py:1016`).
9. The taxable value must be above zero: "Invoice value must be greater than zero." (`backend/app/modules/accounts/service.py:1023`, `backend/app/modules/accounts/service.py:1024`).
10. Every line ledger must be active, a posting account and not a party control account (section 8) (`backend/app/modules/accounts/service.py:1025`).
11. Round-off must be less than one rupee either way (section 5.2) (`backend/app/modules/accounts/service.py:1026`).
12. The due date is the invoice date plus the customer's credit days; a customer with no credit days set gets 30 (`backend/app/modules/accounts/service.py:1028`, `backend/app/modules/accounts/service.py:1034`).
13. The header and the lines are written. The invoice starts with `amount_due` equal to the total, `collection_status` `pending`, `dunning_level` 0 and `status` `pending` (`backend/app/modules/accounts/service.py:1030`, `backend/app/modules/accounts/service.py:1052`, `backend/app/modules/accounts/models/ar_transaction.py:70`, `backend/app/modules/accounts/models/ar_transaction.py:72`, `backend/app/modules/accounts/models/ar_transaction.py:81`).

Billing address defaults to the customer's address when none is sent (`backend/app/modules/accounts/service.py:1045`). Drafting an invoice does not check the period lock; that check happens at posting (section 5.3).

### Fields of the draft

| Field | Rule | Source |
|---|---|---|
| `customer_id` | Required, a CRM organization | `backend/app/modules/accounts/schemas/ar_transaction.py:8` |
| `invoice_date` | Required | `backend/app/modules/accounts/schemas/ar_transaction.py:9` |
| `place_of_supply_state_code` | Optional; derived when blank | `backend/app/modules/accounts/schemas/ar_transaction.py:10` |
| `round_off` | Default 0 | `backend/app/modules/accounts/schemas/ar_transaction.py:11` |
| `billing_address`, `shipping_address`, `customer_po_number`, `customer_po_date`, `narration` | Optional | `backend/app/modules/accounts/schemas/ar_transaction.py:12`, `backend/app/modules/accounts/schemas/ar_transaction.py:16` |
| `irn`, `ack_no`, `ack_date`, `eway_bill_no`, `eway_bill_date`, `vehicle_no` | Optional e-invoice fields (section 7) | `backend/app/modules/accounts/schemas/ar_transaction.py:17`, `backend/app/modules/accounts/schemas/ar_transaction.py:22` |
| `reference_type`, `reference_id` | Optional, informational free text, not validated against any source. The values the code writes are `sales_order` (sales-order billing), `service_request` (service billing), `service_contract` (contract billing), `asset_retirement` (fixed-asset sale) and `opening` (opening-balance invoices); the form sends none | `backend/app/modules/accounts/schemas/ar_transaction.py:23`, `backend/app/modules/accounts/models/ar_transaction.py:64` |
| `lines` | Tax lines: description, store item, HSN/SAC, quantity (default 1), UOM, rate, discount, GST rate, ledger, cost centre, internal order | `backend/app/modules/accounts/schemas/ar_transaction.py:25`, `backend/app/modules/accounts/schemas/tax_line.py:4` |
| `invoice_amount`, `gst_amount`, `discount_amount`, `revenue_gl_account_id` | Legacy single-amount payload | `backend/app/modules/accounts/schemas/ar_transaction.py:27`, `backend/app/modules/accounts/schemas/ar_transaction.py:30` |
| `currency`, `exchange_rate` | Foreign-currency invoice | `backend/app/modules/accounts/schemas/ar_transaction.py:32`, `backend/app/modules/accounts/schemas/ar_transaction.py:33` |

Each line stores the columns of the shared tax-line shape: line number, description (up to 300 characters), store item, HSN/SAC (up to 20), quantity, UOM, rate, discount, taxable amount, GST rate, CGST, SGST, IGST, ledger, cost centre and internal order (`backend/app/modules/accounts/models/tax_line.py:16`, `backend/app/modules/accounts/models/tax_line.py:32`). The shape is shared with purchase invoice lines and with debit and credit note lines (`backend/app/modules/accounts/models/tax_line.py:8`).

### The invoice form

The form is a full page titled "New sales invoice" with the subtitle "Saved as a draft — the tax-invoice number is issued when another finance user posts it." (`frontend/src/app/dashboard/finance/sales/page.tsx:570`). An information banner says "The tax-invoice number (SI/FY/NNNN) is issued only when another finance user posts it, so the series stays consecutive with no gaps (GST Rule 46). If turnover is above ₹5 crore an e-invoice is mandatory — generate the IRN on the IRP portal and record it here." (`frontend/src/app/dashboard/finance/sales/page.tsx:579`, `frontend/src/app/dashboard/finance/sales/page.tsx:580`).

Sections: Customer (customer, invoice date, place of supply), Customer PO (number and date), Addresses (billing, shipping, with "Copy billing address"), Narration, Supporting documents, Totals (document currency, round-off, taxable value, GST, invoice total), Lines, and a collapsible "E-invoice / e-way bill (optional — can be added after issuing)" (`frontend/src/app/dashboard/finance/sales/page.tsx:586`, `frontend/src/app/dashboard/finance/sales/page.tsx:607`, `frontend/src/app/dashboard/finance/sales/page.tsx:617`, `frontend/src/app/dashboard/finance/sales/page.tsx:630`, `frontend/src/app/dashboard/finance/sales/page.tsx:635`, `frontend/src/app/dashboard/finance/sales/page.tsx:638`, `frontend/src/app/dashboard/finance/sales/page.tsx:658`, `frontend/src/app/dashboard/finance/sales/page.tsx:662`).

Choosing a customer sets the place of supply to the customer's GSTIN state, else the customer's state, else the company state, and fills the billing address from the customer when it is empty (`frontend/src/app/dashboard/finance/sales/page.tsx:527`, `frontend/src/app/dashboard/finance/sales/page.tsx:532`, `frontend/src/app/dashboard/finance/sales/page.tsx:534`). The customer hint shows the GSTIN ("not registered (B2C)" when empty) and the credit days ("30 credit days (default)" when the customer has none) (`frontend/src/app/dashboard/finance/sales/page.tsx:591`). A new line starts with a GST rate of 18 (`frontend/src/components/finance/financeUi.tsx:220`). The form shows a live preview of taxable value, GST and total (`frontend/src/app/dashboard/finance/sales/page.tsx:524`, `frontend/src/app/dashboard/finance/sales/page.tsx:646`). Typed data survives a refresh through a form draft (`frontend/src/app/dashboard/finance/sales/page.tsx:510`).

Messages before the call: "Pick the customer (CRM organization) this invoice is for.", "Round-off only absorbs paise — it must be less than ₹1 either way.", "An IRN is exactly 64 characters (this one is N) — copy it in full from the e-invoice portal." and "An e-way bill number is 12 digits." (`frontend/src/app/dashboard/finance/sales/page.tsx:539`, `frontend/src/app/dashboard/finance/sales/page.tsx:540`, `frontend/src/app/dashboard/finance/sales/page.tsx:541`, `frontend/src/app/dashboard/finance/sales/page.tsx:542`).

After the draft is saved the form uploads any chosen supporting files and, when the user holds Submit on Sales Invoices, submits the draft for approval straight away (`frontend/src/app/dashboard/finance/sales/page.tsx:555`, `frontend/src/app/dashboard/finance/sales/page.tsx:557`, `frontend/src/app/dashboard/finance/sales/page.tsx:558`). A user without Submit leaves the draft in the list for someone to submit.

## 5. Money rules and posting

### 5.1 Amounts

| Amount | Definition | Source |
|---|---|---|
| Line taxable value | quantity x rate, rounded to two places, minus the line discount | `backend/app/modules/accounts/services/gst.py:134`, `backend/app/modules/accounts/services/gst.py:142` |
| Line tax | Rate in percent of the taxable value; inter-state all IGST; intra-state half as CGST and half as SGST, each rounded to the paisa | `backend/app/modules/accounts/services/gst.py:108`, `backend/app/modules/accounts/services/gst.py:115` |
| `invoice_amount` | Sum of the line taxable values | `backend/app/modules/accounts/service.py:1039` |
| `gst_amount` | CGST + SGST + IGST | `backend/app/modules/accounts/service.py:1040` |
| `total_amount` | Taxable + tax + round-off, rounded to two places | `backend/app/modules/accounts/service.py:1029` |
| `discount_amount` (header) | Always 0 on a new invoice; legacy field of old invoices. New invoices discount per line, before tax | `backend/app/modules/accounts/service.py:1041`, `backend/app/modules/accounts/models/ar_transaction.py:20` |
| `amount_received` | Every settlement: receipts, advances, credit notes | `backend/app/modules/accounts/models/ar_transaction.py:22` |

Money columns are exact `NUMERIC(18,2)`, quantity and rate are `NUMERIC(18,4)`, the GST rate is `NUMERIC(7,3)` (`backend/app/modules/accounts/models/_types.py:10`, `backend/app/modules/accounts/models/_types.py:11`, `backend/app/modules/accounts/models/_types.py:12`, `backend/app/modules/accounts/models/_types.py:13`).

Line validation of `compute_lines` (400 messages): "Add at least one line.", "Line N: quantity must be greater than zero.", "Line N: rate and discount can't be negative.", "Line N: discount X is more than the line value Y." and "Line N: GST rate R% isn't an active rate. Active rates: ... (Finance > Masters > GST Rates)." (`backend/app/modules/accounts/services/gst.py:124`, `backend/app/modules/accounts/services/gst.py:131`, `backend/app/modules/accounts/services/gst.py:133`, `backend/app/modules/accounts/services/gst.py:136`, `backend/app/modules/accounts/services/gst.py:138`). The active rates come from the GST rate master; when no rate is active the code falls back to 0, 5, 18 and 40 (`backend/app/modules/accounts/services/gst.py:154`, `backend/app/modules/accounts/services/gst.py:157`). The master and its screen are described in [general-ledger-and-accounts.md](general-ledger-and-accounts.md).

### 5.2 Round-off

Round-off may only absorb paise: an absolute value of 1.00 or more is refused with "Round-off of <value> is too large — round-off only absorbs paise (less than ₹1 either way)." (`backend/app/modules/accounts/services/gst.py:160`, `backend/app/modules/accounts/services/gst.py:163`). It is rounded to two places before it is added to the total (`backend/app/modules/accounts/services/gst.py:161`).

### 5.3 Posting entry

An invoice is posted when its last approval stage is approved; there is no separate manual posting path. The approval callback calls `post_customer_invoice` with the approver as the posting user (`backend/app/modules/accounts/access.py:399`, `backend/app/modules/accounts/access.py:405`, `backend/app/modules/accounts/access.py:407`). The function locks the invoice row, so two simultaneous approvals cannot both post it (`backend/app/modules/accounts/service.py:1079`, `backend/app/modules/accounts/service.py:55`).

Checks, in order:

| Check | Message | Source |
|---|---|---|
| Invoice found | "AR transaction not found." | `backend/app/modules/accounts/service.py:1080` |
| Status is `pending` | "Only a pending invoice can be posted (current status: '<status>')." | `backend/app/modules/accounts/service.py:1082` |
| Maker is not the poster | "You recorded this invoice, so you can't post it yourself — another finance user must do that." (403, applies to admins too) | `backend/app/modules/accounts/service.py:1084`, `backend/app/modules/accounts/service.py:433` |
| Date is postable | Financial year closed: "Financial year <code> is closed — nothing can be posted on <date>. An admin must reopen it under Company Info > Financial Years if a correction is genuinely needed." Date on or before the lock date: "Books for <code> are locked up to <date> — post on a later date, or ask an admin to move the lock date under Company Info > Financial Years." | `backend/app/modules/accounts/service.py:1088`, `backend/app/modules/accounts/services/fiscal.py:57`, `backend/app/modules/accounts/services/fiscal.py:63`, `backend/app/modules/accounts/services/fiscal.py:68` |
| Accounting period is open | "Period <period> is closed — cannot post. Ask someone with Finance › Period Close › Approve to reopen it (Finance › Journals › Period Close) if this posting is genuinely needed." | `backend/app/modules/accounts/service.py:139`, `backend/app/modules/accounts/service.py:143` |
| Every ledger exists, is active, is a posting account | See the ledger messages in section 8 | `backend/app/modules/accounts/service.py:100`, `backend/app/modules/accounts/service.py:118` |
| Debits equal credits | "Journal entry is out of balance — ..." | `backend/app/modules/accounts/service.py:134` |

The posting entry (the date of the entry is the invoice date) is:

| Line | Account | Side | Amount | Source |
|---|---|---|---|---|
| Customer | The customer's own reconciliation ledger, else the Sundry Debtors control ledger (`ar_control`), tagged with the customer and the due date | Debit | `total_amount` | `backend/app/modules/accounts/service.py:1087`, `backend/app/modules/accounts/service.py:1093`, `backend/app/modules/accounts/service.py:1095` |
| Sales | One line per (ledger, cost centre, internal order) group of invoice lines; zero or negative groups are skipped | Credit | Sum of the group's taxable value | `backend/app/modules/accounts/service.py:1097`, `backend/app/modules/accounts/service.py:441`, `backend/app/modules/accounts/service.py:452` |
| Output GST | CGST, SGST and IGST output ledgers, one line per head with an amount above zero | Credit | The invoice's CGST, SGST, IGST | `backend/app/modules/accounts/service.py:1098`, `backend/app/modules/accounts/service.py:459` |
| Round-off | The `round_off` ledger. A positive round-off increases the debtor total, so the round-off ledger takes the credit side; a negative one takes the debit side | Opposite of the party side | The absolute round-off | `backend/app/modules/accounts/service.py:1100`, `backend/app/modules/accounts/service.py:468` |

The default ledger codes of the roles `ar_control`, `cgst_output`, `sgst_output`, `igst_output`, `round_off` and `sales_default` are 1130, 2021, 2022, 2023, 5800 and 4000; Finance can repoint each role in Ledger Settings (`backend/app/modules/accounts/models/settings.py:14`, `backend/app/modules/accounts/models/settings.py:18`, `backend/app/modules/accounts/models/settings.py:19`, `backend/app/modules/accounts/models/settings.py:20`, `backend/app/modules/accounts/models/settings.py:22`, `backend/app/modules/accounts/models/settings.py:24`, `backend/app/modules/accounts/services/ledgers.py:8`). A role with no usable ledger stops the posting with "No ledger is set for '<role label>' and the default code <code> doesn't exist. Pick one under Finance > Masters > Ledger Settings." (`backend/app/modules/accounts/services/ledgers.py:21`).

When the entry is accepted the invoice takes the journal number as its own: `post_journal_entry` is given the invoice number as the entry number, so document and journal share one number. The journal is a voucher of type `sales`, posting type `invoice`, with the description "Sales invoice <number> — <customer>" and a reference to the invoice (`backend/app/modules/accounts/service.py:1102`, `backend/app/modules/accounts/service.py:1103`, `backend/app/modules/accounts/service.py:1104`, `backend/app/modules/accounts/service.py:1105`, `backend/app/modules/accounts/service.py:1106`). The invoice then stores `journal_entry_id` and becomes `posted` (`backend/app/modules/accounts/service.py:1108`, `backend/app/modules/accounts/service.py:1109`). The ledger engine, the period lock and the one-journal-per-document rule are described in [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md) and [period-close-and-fiscal.md](period-close-and-fiscal.md).

After posting the function calls the sales-order billing hook, which re-derives the billed amounts of an order the invoice is linked to and sets off any advance the milestone recovers (section 9) (`backend/app/modules/accounts/service.py:1111`, `backend/app/modules/accounts/service.py:1112`).

### 5.4 Foreign-currency invoices

An invoice can be entered in a foreign currency. The line rates are in that currency; a blank exchange rate takes the rate master's rate on the invoice date (`backend/app/modules/accounts/schemas/ar_transaction.py:31`, `backend/app/modules/accounts/service.py:1004`). The lines are converted to INR (rate and discount multiplied by the exchange rate) and GST is then computed and posted in INR as usual. The invoice stores the currency, the exchange rate, the amount in the foreign currency (`amount_fc`, taxable value plus tax) and the foreign amount due (`amount_due_fc`) (`backend/app/modules/accounts/services/fx.py:128`, `backend/app/modules/accounts/services/fx.py:143`, `backend/app/modules/accounts/services/fx.py:145`, `backend/app/modules/accounts/services/fx.py:118`, `backend/app/modules/accounts/services/fx.py:122`, `backend/app/modules/accounts/models/ar_transaction.py:75`).

Rules and messages: a foreign-currency document needs line items ("A <code> document needs line items (quantity x rate in <code>) — the single-amount entry is INR only."), the currency must exist and be active in the currency master, and a rate on or before the invoice date must exist ("No <type> exchange rate for <currency> on or before <date> — enter the day's rate ...") (`backend/app/modules/accounts/services/fx.py:138`, `backend/app/modules/accounts/services/fx.py:51`, `backend/app/modules/accounts/services/fx.py:53`, `backend/app/modules/accounts/services/fx.py:65`). Currencies, rates and revaluation are in [foreign-exchange.md](foreign-exchange.md). The foreign-currency fields of the form come from the shared document-currency component (`frontend/src/app/dashboard/finance/sales/page.tsx:490`, `frontend/src/app/dashboard/finance/sales/page.tsx:640`).

### 5.5 Legacy single-amount payload

An old-style payload (`invoice_amount`, `gst_amount`, one ledger) is turned into one line so it posts through the same path. The client's GST amount is not trusted: it must match the taxable value at one of the active GST rates within five paise, otherwise "GST of <tax> doesn't match any GST rate on a taxable value of <taxable> (rates in use: ...). Enter invoice lines with a GST rate so the tax is calculated for you, or correct the GST amount." The tax that is posted is then recomputed from the matching rate (`backend/app/modules/accounts/service.py:663`, `backend/app/modules/accounts/service.py:671`, `backend/app/modules/accounts/service.py:675`, `backend/app/modules/accounts/service.py:679`). The payload needs `invoice_amount` and `revenue_gl_account_id`, else the "Add at least one invoice line" error (`backend/app/modules/accounts/service.py:1015`). The web form never sends the legacy payload.

### 5.6 Reversal and correction

There is no reversal of a posted sales invoice. `cancel_ar_transaction` refuses anything that is not a draft with "Only a draft invoice can be cancelled. A posted tax invoice is corrected with a credit note (Finance > Sales > Credit Notes) — GST law doesn't allow deleting an issued invoice." (`backend/app/modules/accounts/service.py:1120`, `backend/app/modules/accounts/service.py:1122`). Cancelling a draft also needs a reason: 400 "Give a reason for cancelling the invoice." (`backend/app/modules/accounts/service.py:1125`, `backend/app/modules/accounts/service.py:1126`). The credit note is described in [receivables-and-collections.md](receivables-and-collections.md).

## 6. Approval

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Sales invoice | `accounts.sales_invoice`, label "Sales invoice", entity type `accounts_ar_transaction` | One default stage "Invoice approver": any one holder of Sales Invoices > Approve; no self-approval | `backend/app/modules/accounts/access.py:75`, `backend/app/modules/accounts/access.py:523`, `backend/app/modules/accounts/access.py:526`, `backend/app/modules/accounts/access.py:480`, `backend/app/modules/accounts/access.py:494` |

An administrator can change the stages under Organization > Approval Workflows; the code only defines the default (`backend/app/modules/accounts/access.py:29`). Each decision runs `_sales_invoice_decided`, which acts only while the invoice is still `pending` (`backend/app/modules/accounts/access.py:399`, `backend/app/modules/accounts/access.py:403`).

| Step | Route | Behaviour | Source |
|---|---|---|---|
| Submit | `POST /accounts/ar-transactions/{id}/submit` (Submit on Sales Invoices) | Only a draft goes through approval: 400 "Only a draft (unissued) sales invoice goes through approval (current status: '<status>')." The request title is "Sales invoice to <customer> dated <dd-Mon-yyyy>" (max 300 characters) with the invoice total as amount. A second submit while one is waiting gives 409 "<title> is already waiting for approval (<stage>). Withdraw it from the Approval panel first if you need to change it." The maker and the submitter are excluded from the approvers | `backend/app/modules/accounts/routes/ar_transactions.py:119`, `backend/app/modules/accounts/routes/ar_transactions.py:121`, `backend/app/modules/accounts/routes/ar_transactions.py:115`, `backend/app/modules/accounts/access.py:243`, `backend/app/modules/accounts/access.py:246`, `backend/app/modules/accounts/access.py:249` |
| Approve and post | `POST /accounts/ar-transactions/{id}/post` (Approve on Sales Invoices) | Approves the current stage; when nobody submitted the draft yet, it is submitted on the maker's behalf and decided in the same transaction. The maker gets 403 "You recorded this sales invoice, so you can't approve or post it yourself — another finance user must do that (maker-checker)." (the text begins "You recorded this " plus the lower-cased label of the approval type) | `backend/app/modules/accounts/routes/ar_transactions.py:142`, `backend/app/modules/accounts/access.py:254`, `backend/app/modules/accounts/access.py:264`, `backend/app/modules/accounts/access.py:266` |
| Reject | Approval panel on the row (central engine) | The invoice becomes `cancelled` with "Rejected by <name>: <reason>" (or "rejected in approval" when no comment); audit "<user> rejected a draft sales invoice: <reason>" | `backend/app/modules/accounts/access.py:414`, `backend/app/modules/accounts/access.py:415`, `backend/app/modules/accounts/access.py:416`, `backend/app/modules/accounts/access.py:418` |
| Cancel a draft | "Cancel" on a draft (Delete on the tab and own record) | The live approval request is cancelled first; a blank reason is refused with 400 "Give a reason for cancelling the invoice." | `backend/app/modules/accounts/routes/ar_transactions.py:169`, `backend/app/modules/accounts/service.py:1125` |
| Cancel a live request | Part of "Cancel" on a draft | The live approval request is cancelled first | `backend/app/modules/accounts/routes/ar_transactions.py:170`, `backend/app/modules/accounts/access.py:292` |

On approval the audit entry "<approver> approved and issued sales invoice '<number>'." is written (`backend/app/modules/accounts/access.py:408`). The "Submitted" role event `sales_invoice_submitted` tells Finance roles when an invoice is waiting; the complete list of events is in [finance-settings-and-access.md](finance-settings-and-access.md) (`backend/app/modules/accounts/access.py:127`).

## 7. E-invoice and e-way bill

The e-invoice and e-way bill fields are captured, not generated. There is no connection to the government e-invoice or e-way bill portals in the code; the fields hold what the user copies from the portals (`backend/app/modules/accounts/models/ar_transaction.py:55`, `backend/app/modules/accounts/models/ar_transaction.py:56`). The sheet says "Generate the IRN on the IRP (e-invoice) portal and the e-way bill on the EWB portal, then record them here. They don't change any amount." (`frontend/src/app/dashboard/finance/sales/page.tsx:439`).

| Field | Column | Rule | Source |
|---|---|---|---|
| IRN | `irn`, up to 64 characters | Exactly 64 characters after trimming (PATCH route only) | `backend/app/modules/accounts/models/ar_transaction.py:57`, `backend/app/modules/accounts/routes/ar_transactions.py:193` |
| Acknowledgement number and date | `ack_no` (up to 30), `ack_date` | No rule | `backend/app/modules/accounts/models/ar_transaction.py:58`, `backend/app/modules/accounts/models/ar_transaction.py:59` |
| E-way bill number and date | `eway_bill_no` (up to 20), `eway_bill_date` | Exactly 12 digits after trimming (PATCH route only) | `backend/app/modules/accounts/models/ar_transaction.py:60`, `backend/app/modules/accounts/models/ar_transaction.py:61`, `backend/app/modules/accounts/routes/ar_transactions.py:195` |
| Vehicle number | `vehicle_no` (up to 20) | Upper-cased by the screen | `backend/app/modules/accounts/models/ar_transaction.py:62`, `frontend/src/app/dashboard/finance/sales/page.tsx:423` |

`PATCH /accounts/ar-transactions/{id}/e-invoice` needs the E-invoice details feature (edit), which an un-customised role inherits from Sales Invoices > Edit. It works on a draft or an issued invoice and refuses a cancelled one with 400 "This invoice is cancelled." The IRN rule gives 400 "An IRN is exactly 64 characters — copy it in full from the e-invoice portal." and the e-way bill rule gives 400 "An e-way bill number is 12 digits." Only the fields sent are changed; strings are trimmed; the audit entry reads "<user> updated e-invoice/e-way bill details on '<number>'." (`backend/app/modules/accounts/routes/ar_transactions.py:179`, `backend/app/modules/accounts/routes/ar_transactions.py:184`, `backend/app/modules/accounts/routes/ar_transactions.py:190`, `backend/app/modules/accounts/routes/ar_transactions.py:192`, `backend/app/modules/accounts/routes/ar_transactions.py:194`, `backend/app/modules/accounts/routes/ar_transactions.py:196`, `backend/app/modules/accounts/routes/ar_transactions.py:198`, `backend/app/modules/accounts/routes/ar_transactions.py:199`, `backend/app/core/features/accounts.py:61`). The screen sheet checks the same lengths first (`frontend/src/app/dashboard/finance/sales/page.tsx:417`, `frontend/src/app/dashboard/finance/sales/page.tsx:418`).

When an invoice is posted without an IRN, the role event `sales_invoice_e_invoice_pending` is sent to Finance roles that hold the E-invoice details edit grant: "Sales invoice <number> was issued with no e-invoice IRN recorded. If e-invoicing applies, generate the IRN on the IRP portal and record it (Finance › Sales › E-invoice / e-way bill)." The code does not know whether e-invoicing applies to the company; it sends the event for every invoice without an IRN (`backend/app/modules/accounts/access.py:409`, `backend/app/modules/accounts/access.py:410`, `backend/app/core/events/accounts.py:63`).

GSTR-1 does not read the IRN or e-way bill fields; they are stored and shown only (`backend/app/modules/accounts/services/gst_returns.py:98`).

## 8. Ledger rules for invoice lines

`_validate_doc_ledgers` checks every ledger of the lines at drafting time (purpose "the sale"): an unknown id gives "Ledger id <id> not found."; an inactive ledger or a group account gives "Ledger '<code> — <name>' can't take the sale — it's inactive or a group account."; a party control account gives "Ledger '<code> — <name>' is a party control account — pick the sale ledger itself." (`backend/app/modules/accounts/service.py:479`, `backend/app/modules/accounts/service.py:484`, `backend/app/modules/accounts/service.py:486`, `backend/app/modules/accounts/service.py:488`). A line with no ledger uses the role `sales_default` (`backend/app/modules/accounts/service.py:1008`, `backend/app/modules/accounts/service.py:1011`). The editor labels the ledger column "Ledger (default: Sales)" (`frontend/src/app/dashboard/finance/sales/page.tsx:659`).

## 9. Billing from sales orders (milestone billing)

The billing route and service copy a draft invoice from a historic sales order. They are reachable from the Billing Due tab. A draft created this way then follows the normal submit, approve and post path of sections 4 to 6.

### 9.1 Routes

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/sales-billing/orders` | Bill from sales order (create) and Billing Due tab (view) | Every non-deleted order in a billable status (no amount-due filter): the latest 500 by id, with order number, customer, status, grand total, invoiced and due amounts, then sorted by largest due amount, then order number. The "Billable now" filter (due above 0.5) is applied on the screen (`frontend/src/components/finance/SalesBillingDue.tsx:55`) | `backend/app/modules/accounts/routes/sales_billing.py:40`, `backend/app/modules/accounts/routes/sales_billing.py:42`, `backend/app/modules/accounts/routes/sales_billing.py:50`, `backend/app/modules/accounts/routes/sales_billing.py:56` |
| `GET /accounts/sales-billing/orders/{so_id}` | Same | Re-derives the order's milestones (`sync_order`, commits) and returns the milestones with the customer's GSTIN and place of supply | `backend/app/modules/accounts/routes/sales_billing.py:60`, `backend/app/modules/accounts/routes/sales_billing.py:66`, `backend/app/modules/accounts/routes/sales_billing.py:67` |
| `POST /accounts/sales-billing/invoices` | Bill from sales order (create) | Creates the draft invoice. A business-rule failure is 422 with the message; audit "<user> drafted a sales invoice for <total> from sales order #<id>." | `backend/app/modules/accounts/routes/sales_billing.py:74`, `backend/app/modules/accounts/routes/sales_billing.py:76`, `backend/app/modules/accounts/routes/sales_billing.py:83`, `backend/app/modules/accounts/routes/sales_billing.py:85` |

The request carries `so_id`, `billing_plan_line_id`, `schedule_ids` (delivery rows to bill), `invoice_date`, `narration`, `round_off`, `eway_bill_no`, `eway_bill_date` and `vehicle_no` (`backend/app/modules/accounts/routes/sales_billing.py:27`). The billing routes do not apply the Finance data scope of the invoice, because they are gated by features, not by the invoice list (`backend/app/modules/accounts/routes/sales_billing.py:24`, `backend/app/modules/accounts/routes/sales_billing.py:42`).

### 9.2 Order statuses that can be billed

A sales order can be billed while its status is one of `confirmed`, `in_execution`, `partially_delivered`, `delivered`, `on_hold`, `short_closed`, `closed` (`backend/app/modules/accounts/services/billing.py:38`). Another status gives "<order> is <status> — only a confirmed order is invoiced." (`backend/app/modules/accounts/services/billing.py:368`, `backend/app/modules/accounts/services/billing.py:369`).

### 9.3 Milestones

A billing milestone line belongs to the order. The milestone types the billing service knows are: order-level `advance`, `drawing_approval`, `inspection`, `retention_release`, `other`, and delivery-linked `dispatch`, `delivery`, `commissioning` (`backend/app/modules/accounts/services/billing.py:36`, `backend/app/modules/accounts/services/billing.py:37`, `backend/app/modules/accounts/services/billing.py:40`). Their screen labels are "Advance", "On drawing approval", "On inspection", "On dispatch", "On delivery", "On commissioning", "Retention release" and "Milestone" (`backend/app/modules/accounts/services/billing.py:40`).

When a milestone falls due:

| Milestone | Trigger | Source |
|---|---|---|
| `advance` | The order is confirmed | `backend/app/modules/accounts/services/billing.py:209`, `backend/app/modules/accounts/services/billing.py:210` |
| `dispatch`, `delivery`, `commissioning` | A delivery row reaches that event; the first date is used | `backend/app/modules/accounts/services/billing.py:211`, `backend/app/modules/accounts/services/billing.py:214` |
| `retention_release` | Every live unit's warranty has ended; the latest warranty end is the date | `backend/app/modules/accounts/services/billing.py:215`, `backend/app/modules/accounts/services/billing.py:218` |
| `inspection` | A third-party inspection call result is recorded with an accepted quantity above zero, that is `accepted` or `partially_accepted`; `rejected` does not trigger (Quality hook `record_result`, which needs the certificate number). It marks the milestone due through the project's order when linked, and through the machine's orders for old calls | `backend/app/modules/accounts/services/billing.py:299`, `backend/app/modules/accounts/services/billing.py:313` |
| `drawing_approval`, `other` | Marked due by Sales ("Mark due"); the earlier trigger is kept | `backend/app/modules/accounts/services/billing.py:221`, `backend/app/modules/accounts/services/billing.py:286` |

When a milestone newly becomes due, the broadcast notification "Billing due: <order>" with the text "<customer> — <percent>% <milestone> can be invoiced (Finance › Sales › Billing due)." is sent to everyone with Finance access (type `sales_billing_due`). A failure of the notification never stops billing (`backend/app/modules/accounts/services/billing.py:263`, `backend/app/modules/accounts/services/billing.py:274`, `backend/app/modules/accounts/services/billing.py:279`, `backend/app/modules/accounts/services/billing.py:282`, `backend/app/core/events/direct_supply_finance.py:188`).

### 9.4 Milestone status

`sync_order` sets each milestone's status from the live invoice links (`backend/app/modules/accounts/services/billing.py:252`).

| Status | Rule | Source |
|---|---|---|
| `invoiced` | Milestone amount above zero and the remainder (amount minus posted invoiced amount) at most 0.5 rupee, and not every posted invoice is settled | `backend/app/modules/accounts/services/billing.py:253`, `backend/app/modules/accounts/services/billing.py:254`, `backend/app/modules/accounts/services/billing.py:256` |
| `settled` | As `invoiced`, and every posted invoice of the milestone has an amount due of 0.005 or less | `backend/app/modules/accounts/services/billing.py:255`, `backend/app/modules/accounts/services/billing.py:256` |
| `not_due` | Not fully invoiced and the milestone has not been triggered | `backend/app/modules/accounts/services/billing.py:257`, `backend/app/modules/accounts/services/billing.py:258` |
| `invoice_requested` | Triggered, an invoice was requested (`invoice_requested_at`) | `backend/app/modules/accounts/services/billing.py:259`, `backend/app/modules/accounts/services/billing.py:260` |
| `cancelled` | A cancelled milestone is skipped by the billing service; the sales model lists the value | `backend/app/modules/sales/models/order.py:93`, `backend/app/modules/accounts/services/billing.py:161` |
| `due` | Triggered, not requested | `backend/app/modules/accounts/services/billing.py:261`, `backend/app/modules/accounts/services/billing.py:262` |

The screen also has a label for `proforma_issued`, a status the sales model lists; the billing service never assigns it (`frontend/src/components/finance/SalesBillingDue.tsx:28`, `backend/app/modules/sales/models/order.py:93`). The labels on the Billing Due tab are "Not due", "Due", "Invoice requested", "Invoiced", "Settled" and "Proforma issued" (`frontend/src/components/finance/SalesBillingDue.tsx:27`).

`sync_order` also recomputes the order line's billed quantity from posted invoices, net of posted credit notes against them, and closes a `delivered` order automatically when every live milestone is `settled`, with the close reason "Closed automatically — every unit delivered and every billing milestone invoiced and collected." (`backend/app/modules/accounts/services/billing.py:233`, `backend/app/modules/accounts/services/billing.py:237`, `backend/app/modules/accounts/services/billing.py:266`, `backend/app/modules/accounts/services/billing.py:268`). It does nothing for an order in `draft`, `pending_approval` or `cancelled` (`backend/app/modules/accounts/services/billing.py:226`).

### 9.5 What a milestone can bill

| Case | Cap | Source |
|---|---|---|
| Order-level milestone (advance, drawing approval, inspection, retention, other) | At most what is left of the milestone amount after posted invoices (net of credit notes) and drafts | `backend/app/modules/accounts/services/billing.py:195`, `backend/app/modules/accounts/services/billing.py:380` |
| Delivery-linked milestone (dispatch, delivery, commissioning) | Per delivery row, the units that reached the event and are not yet billed for it, at the milestone percent of the net unit price including the line's GST; never more than what is left of the milestone | `backend/app/modules/accounts/services/billing.py:179`, `backend/app/modules/accounts/services/billing.py:187`, `backend/app/modules/accounts/services/billing.py:188`, `backend/app/modules/accounts/services/billing.py:194` |

A draft invoice reserves its amount until it is posted or cancelled; a credit note against a posted invoice gives the amount back (`backend/app/modules/accounts/services/billing.py:165`, `backend/app/modules/accounts/services/billing.py:167`, `backend/app/modules/accounts/services/billing.py:93`). The rupee tolerance of the comparisons is 0.5 (`backend/app/modules/accounts/services/billing.py:39`).

### 9.6 Creating the invoice from a milestone

`create_invoice_from_so` (`backend/app/modules/accounts/services/billing.py:357`) locks the order row and then:

1. Refuses a status that cannot be billed (section 9.2).
2. Refuses an unknown or cancelled milestone: "Billing milestone #<id> isn't on <order> — reload the order and pick it again." and "Milestone <n> of <order> is cancelled." (`backend/app/modules/accounts/services/billing.py:372`, `backend/app/modules/accounts/services/billing.py:374`).
3. Refuses a milestone with nothing left: "Milestone <n> (<percent>% <label>) of <order> is already fully invoiced", with " — a draft invoice is waiting for approval (<numbers>)." when drafts exist (`backend/app/modules/accounts/services/billing.py:381`, `backend/app/modules/accounts/services/billing.py:383`).
4. Refuses a milestone that has not fallen due, naming why: for `advance` "the order isn't confirmed"; for `retention_release` "the warranty of every unit hasn't ended yet"; for `drawing_approval` "the customer's drawing approval hasn't been marked (Sales › order › Billing › Mark due)"; for `inspection` "no inspection call on this order was accepted yet"; for `other` "it hasn't been marked due on the order"; otherwise "its event hasn't happened". The message is "Milestone <n> (<percent>% <label>) isn't due yet: <why>." (`backend/app/modules/accounts/services/billing.py:385`, `backend/app/modules/accounts/services/billing.py:386`, `backend/app/modules/accounts/services/billing.py:390`).
5. Builds one invoice line per delivery row (delivery-linked milestone) or per priced order line (order-level milestone). Each order line must carry an HSN/SAC code: "Order line <n> (<description>) has no HSN/SAC code — a tax invoice needs it. Add it to the order through an amendment, then raise the invoice." (`backend/app/modules/accounts/services/billing.py:395`, `backend/app/modules/accounts/services/billing.py:397`). The line rate is the net unit price times the milestone percent (and, for the balance of an order-level milestone, times the share left) (`backend/app/modules/accounts/services/billing.py:419`, `backend/app/modules/accounts/services/billing.py:427`).
6. For a delivery-linked milestone: with no `schedule_ids` every billable row is used, with none billable "Nothing to bill on milestone <n> (...): no unit has reached <event> without being invoiced for it already."; a named row that is not billable gives "<row label> has nothing to bill on this milestone — it hasn't reached <event> or it is already invoiced for it." The shipping address is taken from the first row's consignee (`backend/app/modules/accounts/services/billing.py:405`, `backend/app/modules/accounts/services/billing.py:408`, `backend/app/modules/accounts/services/billing.py:415`, `backend/app/modules/accounts/services/billing.py:421`).
7. Without any priced line: "<order> has no priced line to invoice." (`backend/app/modules/accounts/services/billing.py:430`, `backend/app/modules/accounts/services/billing.py:431`).
8. Calls `create_ar_transaction` with the order's customer, place of supply, billing address, customer PO and date, the narration and `reference_type` `sales_order` with the order id; the narration defaults to "Against <SO>, customer PO <PO or —> — milestone <n>: <percent>% <label>." and gains "Recovers <p>% of the advance — adjust the customer's advance against this invoice." for a milestone that recovers advance (`backend/app/modules/accounts/services/billing.py:432`, `backend/app/modules/accounts/services/billing.py:434`, `backend/app/modules/accounts/services/billing.py:436`, `backend/app/modules/accounts/services/billing.py:441`).
9. A draft that would bill more than what is left of the milestone plus 1.00 rupee is refused: "This invoice (<total>) would bill more than what is left of milestone <n> (<left>)." (`backend/app/modules/accounts/services/billing.py:445`, `backend/app/modules/accounts/services/billing.py:446`, `backend/app/modules/accounts/services/billing.py:447`).
10. Writes one `sales_invoice_links` row per invoice line with the order line, milestone, delivery row, quantity, taxable amount and GST, clears the "invoice requested" mark and re-syncs the order (`backend/app/modules/accounts/services/billing.py:450`, `backend/app/modules/accounts/services/billing.py:456`, `backend/app/modules/accounts/services/billing.py:460`, `backend/app/modules/sales/models/delivery.py:53`).

Any `ValueError` of the invoice drafting step is re-raised as a billing error with the same text (`backend/app/modules/accounts/services/billing.py:443`, `backend/app/modules/accounts/services/billing.py:444`).

### 9.7 Advance recovery

A milestone can recover a percentage of the customer's advance. When the invoice is posted (or when a posted invoice is created) the billing hook calls the advance-recovery routine, which sets off up to that share of the invoice total against the customer's open advances taken on the same order, oldest first, once per invoice (`backend/app/modules/accounts/services/billing.py:327`, `backend/app/modules/accounts/services/billing.py:330`, `backend/app/modules/accounts/services/billing.py:345`, `backend/app/modules/accounts/services/vouchers.py:710`, `backend/app/modules/accounts/services/vouchers.py:736`, `backend/app/modules/accounts/services/vouchers.py:741`). The allocation mechanics are in [payments-and-payment-runs.md](payments-and-payment-runs.md).

### 9.8 Screen: Billing Due

The tab offers a filter "Show" with "Billable now" (default), "Overdue" and "All milestones", and the line "Billable now: <amount> incl. GST" (`frontend/src/components/finance/SalesBillingDue.tsx:33`, `frontend/src/components/finance/SalesBillingDue.tsx:96`). Columns: Order, Customer, Milestone, Status, Due since, Due date, Milestone, Invoiced, Billable now (`frontend/src/components/finance/SalesBillingDue.tsx:101`, `frontend/src/components/finance/SalesBillingDue.tsx:102`). It loads the orders, then each order's milestones, one call per order (`frontend/src/components/finance/SalesBillingDue.tsx:52`, `frontend/src/components/finance/SalesBillingDue.tsx:54`). "Create invoice" shows for a user with Create on Sales Invoices and a milestone with more than 0.5 due (`frontend/src/components/finance/SalesBillingDue.tsx:82`, `frontend/src/components/finance/SalesBillingDue.tsx:121`).

The sheet "Invoice <percent>% <milestone>" asks for the invoice date (required), e-way bill number, vehicle number, narration (hint "Defaults to the SO, PO and milestone.") and supporting documents, and for delivery-linked milestones the units to bill ("Tick at least one unit.") (`frontend/src/components/finance/SalesBillingDue.tsx:139`, `frontend/src/components/finance/SalesBillingDue.tsx:152`, `frontend/src/components/finance/SalesBillingDue.tsx:160`, `frontend/src/components/finance/SalesBillingDue.tsx:165`, `frontend/src/components/finance/SalesBillingDue.tsx:171`). The sheet text says "Customer, GSTIN, place of supply, customer PO and the order lines (item, HSN, rate, GST) are copied from the sales order. The draft then goes through the normal approval and posting." (`frontend/src/components/finance/SalesBillingDue.tsx:148`, `frontend/src/components/finance/SalesBillingDue.tsx:149`). On success the banner says "Draft sales invoice for <total> created from <order> — submit it for approval on the Sales Invoices tab." (`frontend/src/components/finance/SalesBillingDue.tsx:76`). A draft created here is not submitted automatically.

## 10. Routes

All routes are under `/api/v1` (`backend/app/main.py:694`, `backend/app/main.py:813`). The complete generated list is in [Finance API](../../03-reference/api/accounts.md). The invoice routes are:

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/ar-transactions` | Sales Invoices (view) | List with `status`, `collection_status`, `customer_id`; data-scoped; newest invoice date first, then id; at most 500 rows | `backend/app/modules/accounts/routes/ar_transactions.py:56`, `backend/app/modules/accounts/routes/ar_transactions.py:62`, `backend/app/modules/accounts/routes/ar_transactions.py:64`, `backend/app/modules/accounts/routes/ar_transactions.py:78` |
| `GET /accounts/ar-transactions/{id}` | Sales Invoices (view) and data scope | One invoice. 404 "Sales invoice #<id> doesn't exist — it may have been removed. Refresh the Sales Invoices list." | `backend/app/modules/accounts/routes/ar_transactions.py:83`, `backend/app/modules/accounts/routes/ar_transactions.py:34` |
| `GET /accounts/ar-transactions/{id}/settlements` | Receipts against the invoice (view) and data scope | Allocation history: receipts, advances, credit notes, adjustments and journal lines settled against the invoice | `backend/app/modules/accounts/routes/ar_transactions.py:92`, `backend/app/modules/accounts/routes/ar_transactions.py:94`, `backend/app/modules/accounts/services/outstanding.py:235` |
| `POST /accounts/ar-transactions` | Sales Invoices (create) | Draft an invoice (201) | `backend/app/modules/accounts/routes/ar_transactions.py:99` |
| `POST /accounts/ar-transactions/{id}/submit` | Sales Invoices (submit) and data scope | Send the draft to approval | `backend/app/modules/accounts/routes/ar_transactions.py:124` |
| `POST /accounts/ar-transactions/{id}/post` | Sales Invoices (approve) and data scope | The approver's click: approve the current stage; numbered and posted at the last stage | `backend/app/modules/accounts/routes/ar_transactions.py:142` |
| `POST /accounts/ar-transactions/{id}/cancel` | Sales Invoices (view), then Delete on the tab and own record | Cancel a draft with a reason | `backend/app/modules/accounts/routes/ar_transactions.py:160`, `backend/app/modules/accounts/routes/ar_transactions.py:165`, `backend/app/modules/accounts/routes/ar_transactions.py:169` |
| `PATCH /accounts/ar-transactions/{id}/e-invoice` | E-invoice details (edit) and data scope | Record IRN, acknowledgement and e-way bill | `backend/app/modules/accounts/routes/ar_transactions.py:179` |
| `POST /accounts/ar-transactions/{id}/collect` | Payments & Receipts (create) and data scope | Record a receipt against one invoice (section 11) | `backend/app/modules/accounts/routes/ar_transactions.py:204` |
| `GET /accounts/sales-billing/orders`, `GET /accounts/sales-billing/orders/{so_id}`, `POST /accounts/sales-billing/invoices` | Bill from sales order and Billing Due tab | Historic order billing (section 9) | `backend/app/modules/accounts/routes/sales_billing.py:40`, `backend/app/modules/accounts/routes/sales_billing.py:60`, `backend/app/modules/accounts/routes/sales_billing.py:74` |

There is no route to edit a draft invoice, to delete one, or to print or export one (section 13).

The invoice response adds the customer name, the revenue ledger code (legacy single-ledger invoices only), the creator's name, the line list with ledger code and name, and the approval state (`backend/app/modules/accounts/routes/ar_transactions.py:40`, `backend/app/modules/accounts/routes/ar_transactions.py:41`, `backend/app/modules/accounts/routes/ar_transactions.py:50`, `backend/app/modules/accounts/routes/ar_transactions.py:51`, `backend/app/modules/accounts/routes/ar_transactions.py:52`).

## 11. Collecting against an invoice

The "Receive" button on an issued invoice only opens the Payments screen for the customer (`frontend/src/app/dashboard/finance/sales/page.tsx:350`). The invoice route `POST /accounts/ar-transactions/{id}/collect` records one receipt against one invoice. The request carries `bank_account_id`, `amount`, `payment_mode` and `payment_date` (`backend/app/modules/accounts/schemas/ar_transaction.py:50`).

The route needs Create on Payments & Receipts and the invoice in the user's data scope. A collection is a customer payment, so the role's voucher-form visibility rules must allow the payment type "customer" and the chosen payment mode, else the call is refused (`backend/app/modules/accounts/routes/ar_transactions.py:209`, `backend/app/modules/accounts/routes/ar_transactions.py:211`, `backend/app/modules/accounts/routes/ar_transactions.py:213`, `backend/app/modules/accounts/routes/ar_transactions.py:214`). `post_collection` then checks:

| Check | Message | Source |
|---|---|---|
| Invoice found | "AR transaction not found." | `backend/app/modules/accounts/service.py:1141` |
| Invoice is `posted` | "Only a posted invoice can be collected against (current status: '<status>')." | `backend/app/modules/accounts/service.py:1143` |
| Amount at most the amount due | "Collection amount (<amount>) exceeds the amount due (<due>)." | `backend/app/modules/accounts/service.py:1145`, `backend/app/modules/accounts/service.py:1146` |

It then creates a customer receipt voucher allocated entirely to the invoice, through the shared voucher engine (`backend/app/modules/accounts/service.py:1147`). The voucher posting, the approval of receipts with large write-offs and the allocation rules are in [payments-and-payment-runs.md](payments-and-payment-runs.md). The audit entry reads "<user> recorded a collection of <amount> against invoice '<number>'." (`backend/app/modules/accounts/routes/ar_transactions.py:221`). The route does not require the invoice's tab permission, only Payments & Receipts (create) and data scope.

## 12. Numbering

| Item | Format | Source |
|---|---|---|
| Draft invoice | `DRAFT-<12 upper-case hex characters>` | `backend/app/modules/accounts/service.py:47`, `backend/app/modules/accounts/service.py:48` |
| Issued invoice | `SI/<financial year>/<NNNN>`, for example `SI/2026-27/0001`; a series per financial year, four digits, from the shared number series under a row lock and an advisory lock on PostgreSQL | `backend/app/modules/accounts/services/fiscal.py:95`, `backend/app/modules/accounts/services/fiscal.py:99`, `backend/app/modules/accounts/services/fiscal.py:109`, `backend/app/modules/accounts/models/journal_entry.py:27` |
| Legacy number | Older rows keep `ARINV-YYYY-NNNN` | `backend/app/modules/accounts/models/ar_transaction.py:15` |
| Uniqueness | `invoice_number` is unique across all invoices | `backend/app/modules/accounts/models/ar_transaction.py:28` |

The number is issued only at posting, so a draft that is discarded or rejected never leaves a gap in the consecutive series that GST requires (rule 46 of the CGST rules) (`backend/app/modules/accounts/service.py:977`, `backend/app/modules/accounts/service.py:1089`, `backend/app/modules/accounts/service.py:1090`). The format stays within the 16-character limit of an invoice number on GST documents (`backend/app/modules/accounts/models/ar_transaction.py:16`).

## 13. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See the Sales tab | View on Sales Invoices or Credit Notes | none | `frontend/src/components/finance/FinanceNav.tsx:20` |
| List and open invoices | Sales Invoices > View | Finance scope (own, assigned, wider per role) | `backend/app/modules/accounts/routes/ar_transactions.py:62`, `backend/app/modules/accounts/routes/ar_transactions.py:64` |
| See receipt history | Sales Invoices > Receipts against the invoice (view) | Record in scope | `backend/app/modules/accounts/routes/ar_transactions.py:94` |
| Draft an invoice | Sales Invoices > Create | none for create | `backend/app/modules/accounts/routes/ar_transactions.py:103` |
| Submit for approval | Sales Invoices > Submit | Record in scope | `backend/app/modules/accounts/routes/ar_transactions.py:129` |
| Approve and post | Sales Invoices > Approve; not the person who drafted it; an administrator needs the grant too | Record in scope | `backend/app/modules/accounts/routes/ar_transactions.py:146`, `backend/app/core/permission_registry.py:749`, `backend/app/core/permission_registry.py:759` |
| Cancel a draft | Sales Invoices > Delete and the creator (an administrator may delete anyone's) | Record in scope | `backend/app/modules/accounts/routes/ar_transactions.py:169`, `backend/app/core/permissions.py:139` |
| Record e-invoice details | Sales Invoices > E-invoice details (edit) | Record in scope | `backend/app/modules/accounts/routes/ar_transactions.py:184` |
| Bill from a sales order | Sales Invoices > Bill from sales order (create) plus Billing Due tab (view) | none | `backend/app/modules/accounts/routes/sales_billing.py:42`, `backend/app/modules/accounts/routes/sales_billing.py:43` |
| Receive a payment | Payments & Receipts > Create | Record in scope | `backend/app/modules/accounts/routes/ar_transactions.py:209` |

Sales invoices are registered with the data scope; the owner of a record is its creator (`created_by_id`) and an approver of the record also sees it (`backend/app/modules/accounts/access.py:94`, `backend/app/core/data_scope.py:196`). A role with no scope set for Finance gets the default scope, own plus assigned (`backend/app/core/data_scope.py:17`). The tab actions are View, Create, Edit, Delete, Approve, Reject, Export, Print, Submit and Cancel (`backend/app/core/permission_registry.py:267`, `backend/app/core/permission_registry.py:37`). The complete matrix of the module is in [finance-settings-and-access.md](finance-settings-and-access.md).

The segregation-of-duties rule SOD-10 flags a role that holds both Create on Sales Invoices and Approve on Payments & Receipts as a medium risk (`backend/app/core/sod_rules.py:80`, `backend/app/core/sod_rules.py:83`, `backend/app/core/sod_rules.py:84`).

## 14. Links to other modules

| Reads from / writes to | What | Source |
|---|---|---|
| CRM organizations | Customer name, GSTIN, state, address, credit days, reconciliation ledger | `backend/app/modules/accounts/service.py:983`, `backend/app/modules/accounts/service.py:1028`, `backend/app/modules/accounts/service.py:1087` |
| Company Info | Company GSTIN and state; financial years and lock dates | `backend/app/modules/accounts/services/gst.py:85`, `backend/app/modules/accounts/services/fiscal.py:36` |
| Ledger engine | Posts the sales journal | `backend/app/modules/accounts/service.py:1102` |
| Approval engine | Sales invoice approval | `backend/app/modules/accounts/access.py:523` |
| Payments and receipts | Settle the invoice; `amount_received`, `amount_due`, `collection_status` | `backend/app/modules/accounts/services/vouchers.py:534` |
| Credit notes | Reduce the invoice and the order's billed amount | `backend/app/modules/accounts/services/notes.py:194` |
| Sales (historic orders) | Billing milestones, invoice links, order status | `backend/app/modules/accounts/services/billing.py:70`, `backend/app/modules/sales/models/delivery.py:53` |
| Quality | An inspection result with an accepted quantity above zero (accepted or partially accepted) triggers the `inspection` milestone (`backend/app/modules/quality/services/inspection_calls.py:180`, `backend/app/modules/quality/services/order_project_inspection.py:144`) | `backend/app/modules/accounts/services/billing.py:299` |
| Service requests | Chargeable service request billed as a draft invoice, `reference_type` `service_request` | `backend/app/modules/erp/billing.py:1`, `backend/app/modules/erp/billing.py:212`, `backend/app/modules/erp/billing.py:218` |
| Service contracts | Contract billing creates a draft invoice, `reference_type` `service_contract` | `backend/app/modules/erp/contracts.py:416`, `backend/app/modules/erp/contracts.py:420` |
| Fixed assets | Sale of an asset creates a draft invoice, `reference_type` `asset_retirement` | `backend/app/modules/accounts/services/asset_accounting.py:447`, `backend/app/modules/accounts/services/asset_accounting.py:453` |
| Opening balances | Opening-balance customer bills are inserted already `posted`, `reference_type` `opening`, not through the form | `backend/app/modules/accounts/services/opening.py:103` |
| Supporting documents | Customer PO, signed delivery copy | `backend/app/modules/accounts/routes/attachments.py:51` |

## 15. Rules and limits

- A posted invoice cannot be edited or cancelled (section 5.6).
- The maker of a draft cannot approve, post or pay their own document, and administrators are not exempt (`backend/app/modules/accounts/service.py:436`).
- A draft cannot be changed after it is saved. To correct one, cancel it and draft a new invoice (no edit route exists, section 10).
- The list returns at most 500 invoices; the filters narrow it (`backend/app/modules/accounts/routes/ar_transactions.py:78`).
- Supporting documents on a sales invoice may be added at any time except to a cancelled invoice and may be removed only while the invoice is a draft; see the attachment rules in [finance-settings-and-access.md](finance-settings-and-access.md) (`backend/app/modules/accounts/routes/attachments.py:51`, `backend/app/modules/accounts/routes/attachments.py:169`, `backend/app/modules/accounts/routes/attachments.py:220`). Finance Settings has no switch that makes a file compulsory on a sales invoice (`backend/app/modules/accounts/settings.py:45`, `backend/app/modules/accounts/settings.py:51`).
- The `ARTransaction` model docstring notes the invoice number is unique per financial year and within the GST 16-character limit (`backend/app/modules/accounts/models/ar_transaction.py:16`).

## 16. Not built or switched off

- No generation of the IRN, QR code or e-way bill through the government portals; the fields are typed in (`backend/app/modules/accounts/models/ar_transaction.py:55`).
- No printed or PDF tax invoice: no route, button or document template for a sales invoice was found in the Finance routes or the Sales page. The invoice has no print or export route although the tab lists Export and Print as actions (`backend/app/core/permission_registry.py:37`, `backend/app/core/permission_registry.py:267`).
- No edit of a draft invoice and no Reject route of its own: rejection is made in the central approval panel (`backend/app/modules/accounts/access.py:414`).
- No credit hold check when an invoice is drafted or posted. The credit check applies to a Store dispatch ([receivables-and-collections.md](receivables-and-collections.md)).
- Billing from a sales order works only for historic orders, since Sales Orders are retired (`backend/app/modules/accounts/routes/sales_billing.py:5`).
- No GST proforma invoice or advance receipt voucher: the status `proforma_issued` is never set by the billing service (`backend/app/modules/accounts/services/billing.py:252`).

### Code observations

1. The IRN and e-way bill rules are enforced only by `PATCH /e-invoice` and by the screens. `POST /accounts/ar-transactions` copies `irn`, `ack_no`, `eway_bill_no` and the other e-document fields from the payload without a length or digit check (`backend/app/modules/accounts/service.py:1048`, `backend/app/modules/accounts/routes/ar_transactions.py:193`, `backend/app/modules/accounts/routes/ar_transactions.py:195`).
2. The comment on `dunning_level` in the model says it is "Informational only, manually incremented — no automatic dunning". The dunning run now raises it (`backend/app/modules/accounts/models/ar_transaction.py:71`, `backend/app/modules/accounts/services/collections.py:290`, `backend/app/modules/accounts/services/collections.py:291`).
3. The cancel route requires Delete on the tab and ownership of the record, not the tab's Cancel action; the Cancel action is used by the approval engine to let a holder withdraw a live request (`backend/app/modules/accounts/routes/ar_transactions.py:169`, `backend/app/modules/accounts/access.py:296`).
4. The collection route needs Payments & Receipts (create) but not any grant on Sales Invoices, so a user who can post receipts can record a collection on an invoice they may not open in the list; the invoice must still be in their data scope (`backend/app/modules/accounts/routes/ar_transactions.py:209`, `backend/app/modules/accounts/routes/ar_transactions.py:211`).
5. The model lists `overdue` among the stored collection statuses (`AR_COLLECTION_STATUSES`), but the route states that it is derived at read time and never stored (`backend/app/modules/accounts/models/ar_transaction.py:10`, `backend/app/modules/accounts/routes/ar_transactions.py:48`).
6. The journal of an approved invoice is created by the approver (`created_by_id` is the approver), not by the person who drafted the invoice; the invoice keeps the maker in its own `created_by_id` (`backend/app/modules/accounts/access.py:407`, `backend/app/modules/accounts/service.py:1106`, `backend/app/modules/accounts/service.py:1053`).
7. The role event "sales invoice issued without an IRN" is sent for every invoice without an IRN, including for companies to which e-invoicing may not apply (`backend/app/modules/accounts/access.py:409`).
8. The frontend sends the invoice through two calls (create, then submit). A failed submit leaves a saved draft; the form shows a warning built by `submitAfterSave` (`frontend/src/app/dashboard/finance/sales/page.tsx:558`).

## Open questions

- Is the live Finance data scope of the finance roles "Entire organization" or the default own plus assigned? The code default is own plus assigned; the live setting is in the role data, which was not read (`backend/app/core/data_scope.py:17`).
- Does the company require e-invoicing, so that the "issued without an IRN" notice is useful? The code has no threshold test and no company switch.
- Are invoices still raised from historic sales orders in production? The code keeps the route "until they are closed (owner decision)"; the number of billable orders is live data (`backend/app/modules/accounts/routes/sales_billing.py:5`).
- Is a printed tax invoice produced outside the portal? No generation code was found in the files covered by this document.
