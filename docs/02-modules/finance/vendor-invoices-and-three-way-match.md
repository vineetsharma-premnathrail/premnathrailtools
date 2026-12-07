---
doc_id: ERP-MOD-FIN-006
title: Finance - Vendor invoices and three-way match
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Accounts payable team, finance approvers, procurement and store teams, auditors, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, backend/app/modules/p2p/po_tracking.py, backend/app/modules/accounts/routes/vendor_invoices.py, backend/app/modules/accounts/services/po_match.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/access.py, backend/app/modules/accounts/models/vendor_invoice.py, backend/app/modules/accounts/models/tax_line.py, backend/app/modules/accounts/schemas/vendor_invoice.py, backend/app/modules/accounts/schemas/tax_line.py, backend/app/modules/accounts/services/gst.py, backend/app/modules/accounts/services/proof.py, backend/app/modules/accounts/services/fx.py, backend/app/modules/accounts/services/controlling.py, backend/app/modules/accounts/services/opening.py, backend/app/modules/accounts/services/vouchers.py, backend/app/modules/accounts/settings.py, backend/app/modules/accounts/routes/_common.py, backend/app/core/features/accounts.py, backend/app/core/events/accounts.py, backend/app/core/optimistic_lock.py, frontend/src/app/dashboard/finance/purchase/page.tsx, frontend/src/app/dashboard/finance/ar-ap/page.tsx
---

# Finance - Vendor invoices and three-way match

This document covers the purchase invoice (the vendor's bill) in Finance: how it is recorded against a purchase order or directly, the three-way match against the purchase order and the goods received, the tolerances, the variance approval, the approval and posting of the bill to the ledger, the GST and reverse-charge handling, and cancellation. It describes what the code does, including inconsistencies.

Not covered here: the vendor master ([vendors-and-vendor-documents.md](vendors-and-vendor-documents.md)); paying a bill, payment runs and advances ([payments-and-payment-runs.md](payments-and-payment-runs.md)); the purchase order and goods receipt of Procurement ([../p2p/purchase-orders.md](../p2p/purchase-orders.md)); the ledger roles, vouchers and period locks ([general-ledger-and-accounts.md](general-ledger-and-accounts.md), [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), [period-close-and-fiscal.md](period-close-and-fiscal.md)); GST registers and returns ([gst-and-tax.md](gst-and-tax.md)); foreign exchange ([foreign-exchange.md](foreign-exchange.md)); the Finance settings screen ([finance-settings-and-access.md](finance-settings-and-access.md)). Customer invoices are in [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

A vendor invoice is the Finance step that follows Store / Purchase: Procurement raises and approves a purchase order, the store receives and inspects the goods (a goods receipt or an accepted service entry), and Finance books the vendor's bill against that order. The bill creates the liability to the vendor and the GST input credit, and it is what the payment step settles. The match compares three things: the approved purchase order, what was actually accepted, and what the vendor billed (`backend/app/modules/accounts/service.py:556`, `backend/app/modules/accounts/service.py:558`).

Three kinds of invoice exist (`backend/app/modules/accounts/models/vendor_invoice.py:13`, `backend/app/modules/accounts/models/vendor_invoice.py:17`):

| `invoice_type` | Meaning | Matching | Created by |
|---|---|---|---|
| `po` | Goods or services against an approved purchase order | Three-way matched | `POST /accounts/vendor-invoices` with `purchase_order_id` |
| `direct` | A bill with no purchase order (rent, power, professional fees, freight): no match, but still maker-checker before posting | `not_applicable` | `POST /accounts/vendor-invoices` with `vendor_id` |
| `opening` | An unpaid bill brought in from the old books, created already posted by the opening-balance voucher | `not_applicable` | Opening balances (`backend/app/modules/accounts/services/opening.py:90`) |

A bill is recorded as `pending`, goes through the approval engine, and is posted to the ledger on the last approval. A posted bill is never edited or deleted; a correction is a debit note (`backend/app/modules/accounts/service.py:916`, `frontend/src/app/dashboard/finance/purchase/page.tsx:265`).

Accounts can see how far billing has gone from Procurement without opening each bill. The All POs list in Procurement has a Billed column (Not billed, Received, not billed, Part billed, Billed; quantities only, never amounts), and each PO's item lines show Invoiced and To invoice quantities. Both count the vendor bills of this document that are not cancelled (`backend/app/modules/p2p/po_tracking.py:271`, `backend/app/modules/p2p/po_tracking.py:276`, `backend/app/modules/p2p/routes/purchase_orders.py:29`). The meaning of each status and the filter are described in [../p2p/reports-and-mis.md](../p2p/reports-and-mis.md); the PO screen is in [../p2p/purchase-orders.md](../p2p/purchase-orders.md). Accounts reach those lists through the Procurement role "Accounts - Purchase Orders" ([finance-settings-and-access.md](finance-settings-and-access.md)).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Finance > Purchase > Purchase Invoices | `/dashboard/finance/purchase` (sub-tab "Purchase Invoices") | List of bills, expandable detail, record, submit, approve variance, post, cancel, Pay link | `frontend/src/app/dashboard/finance/purchase/page.tsx:56`, `frontend/src/app/dashboard/finance/purchase/page.tsx:200` |
| Record purchase invoice | Same page, replaces the list when "+ Record purchase invoice" is clicked | The bill form with the live three-way-match panel | `frontend/src/app/dashboard/finance/purchase/page.tsx:404` |
| Finance > Purchase > Debit Notes | `/dashboard/finance/purchase` (sub-tab "Debit Notes") | Vendor debit notes (purchase return, rate difference). Listed here only because they correct a posted bill; they are not described in this document | `frontend/src/app/dashboard/finance/purchase/page.tsx:728`, `frontend/src/app/dashboard/finance/purchase/page.tsx:741` |
| Old AR/AP page | `/dashboard/finance/ar-ap` | Redirects to `/dashboard/finance/purchase`. Contains no logic | `frontend/src/app/dashboard/finance/ar-ap/page.tsx:6`, `frontend/src/app/dashboard/finance/ar-ap/page.tsx:11` |

The Purchase tab shows its two sub-tabs on separate ticks: `purchase_invoices` and `debit_notes` (`frontend/src/app/dashboard/finance/purchase/page.tsx:59`). The page title is "Purchase" with the sub-title "Book vendor bills (against a PO with 3-way match, or direct for services and expenses) and raise debit notes for returns and rate differences." Company setup warnings show as a warning banner (`frontend/src/app/dashboard/finance/purchase/page.tsx:178`, `frontend/src/app/dashboard/finance/purchase/page.tsx:180`).

### 2.1 Purchase Invoices list

- Filters (one funnel button): Status (Pending, Posted, Cancelled), Payment (Unpaid, Part paid, Paid), Type (Against PO, Direct, Opening), Vendor (`frontend/src/app/dashboard/finance/purchase/page.tsx:282`, `frontend/src/app/dashboard/finance/purchase/page.tsx:283`, `frontend/src/app/dashboard/finance/purchase/page.tsx:284`, `frontend/src/app/dashboard/finance/purchase/page.tsx:285`).
- Columns: Bill no., Date, Due, Vendor (with "PO" and the PO number below it: the Tally number first with the portal number small beside it once Accounts have uploaded the Tally PO, otherwise the portal number; the number opens the purchase order), Type, Taxable (₹), GST (₹) (with the CGST + SGST or IGST split and an "RCM" badge), Total (₹), Due (₹), Match, Status, Journal, actions (`frontend/src/app/dashboard/finance/purchase/page.tsx:297`, `frontend/src/app/dashboard/finance/purchase/page.tsx:315`). The list response carries `po_number` and `tally_po_number` for the bill's PO (`backend/app/modules/accounts/routes/vendor_invoices.py:47`, `backend/app/modules/accounts/routes/vendor_invoices.py:48`, `backend/app/modules/accounts/schemas/vendor_invoice.py:46`).
- The Status cell shows the status pill, an approval badge while pending ("Awaiting approval · <stage>" or "Returned for changes") and, once posted, the payment status pill (`frontend/src/app/dashboard/finance/purchase/page.tsx:329`, `frontend/src/app/dashboard/finance/purchase/page.tsx:330`, `frontend/src/app/dashboard/finance/purchase/page.tsx:331`, `frontend/src/components/finance/financeUi.tsx:87`).
- Labels: status Pending, Posted, Cancelled; payment Unpaid, Part paid, Paid; match Matched, Variance, Variance approved, No PO; type Against PO, Direct, Opening (`frontend/src/app/dashboard/finance/purchase/page.tsx:47`, `frontend/src/app/dashboard/finance/purchase/page.tsx:49`, `frontend/src/app/dashboard/finance/purchase/page.tsx:51`, `frontend/src/app/dashboard/finance/purchase/page.tsx:53`).
- A paperclip shows the number of supporting documents of each bill (`frontend/src/app/dashboard/finance/purchase/page.tsx:310`).
- Empty text: "No purchase invoices match these filters."; a data-scope note shows when a scoped role sees an empty list (`frontend/src/app/dashboard/finance/purchase/page.tsx:293`, `frontend/src/app/dashboard/finance/purchase/page.tsx:303`).
- The list returns at most 500 bills, newest bill date first (`backend/app/modules/accounts/routes/vendor_invoices.py:122`).

Row actions (each hidden unless the user qualifies):

| Action | Shown when | Source |
|---|---|---|
| "Approve variance" | status pending, matching status `variance`, the user holds the variance feature and did not record the bill | `frontend/src/app/dashboard/finance/purchase/page.tsx:337` |
| "Post" | status pending, matching status is not `variance`, the user did not record the bill, and holds Approve on the tab | `frontend/src/app/dashboard/finance/purchase/page.tsx:340` |
| "Submit for approval" | status pending, no approval pending, and the user holds Submit | `frontend/src/app/dashboard/finance/purchase/page.tsx:343` |
| Text "Posted by another finance user (maker-checker)" | status pending and the user recorded the bill. The hover text reads "You recorded this bill, so a different finance user must approve/post it." | `frontend/src/app/dashboard/finance/purchase/page.tsx:346`, `frontend/src/app/dashboard/finance/purchase/page.tsx:347` |
| "Cancel" | status pending and the delete rule is met (section 9) | `frontend/src/app/dashboard/finance/purchase/page.tsx:349` |
| "Pay" | status posted, amount due above 0.005, and Create on `payments`. It opens the payments page with the vendor preset | `frontend/src/app/dashboard/finance/purchase/page.tsx:352` |

Expanding a row shows the approval panel (entity type `accounts_vendor_invoice`), the line table, the groups "Tax & amounts" and "Matching & record" (quantities PO / GRN accepted / invoiced, variance approver and note, narration, cancellation reason, recorded by, posted by), a "Settlement history" group (only with the feature `settlements`), and the "Supporting documents" panel (`frontend/src/app/dashboard/finance/purchase/page.tsx:361`, `frontend/src/app/dashboard/finance/purchase/page.tsx:362`, `frontend/src/app/dashboard/finance/purchase/page.tsx:364`, `frontend/src/app/dashboard/finance/purchase/page.tsx:373`, `frontend/src/app/dashboard/finance/purchase/page.tsx:382`, `frontend/src/app/dashboard/finance/purchase/page.tsx:388`). The line table columns are #, Description, HSN/SAC, Qty, Rate, Discount, Taxable, GST %, IGST or CGST + SGST, Ledger (`frontend/src/app/dashboard/finance/purchase/page.tsx:105`).

### 2.2 Record purchase invoice (form)

The page is titled "Record purchase invoice" with the sub-title "Book the vendor's bill exactly as printed — it goes to its approvers when saved." The save button is "Record invoice" (`frontend/src/app/dashboard/finance/purchase/page.tsx:533`, `frontend/src/app/dashboard/finance/purchase/page.tsx:536`). The typed data survives a refresh or network failure as a form draft with a draft banner (`frontend/src/app/dashboard/finance/purchase/page.tsx:428`, `frontend/src/app/dashboard/finance/purchase/page.tsx:539`).

| Section | Fields and behaviour | Source |
|---|---|---|
| Vendor | Toggle "Against PO" or "Direct (no PO)". Against PO: pick a purchase order (only those with status issued, acknowledged, partially_fulfilled or fulfilled are offered, each labelled with the Tally number first and the portal number in brackets when the PO has a Tally number, for example "1234 (PO-2026-0015) — Vendor"; `frontend/src/app/dashboard/finance/purchase/page.tsx:490`) and the vendor is taken from it. Direct: pick a vendor that is not blocked | `frontend/src/app/dashboard/finance/purchase/page.tsx:559`, `frontend/src/app/dashboard/finance/purchase/page.tsx:488`, `frontend/src/app/dashboard/finance/purchase/page.tsx:490` |
| Bill | Vendor bill no. (required, "As printed on the bill"), Bill date (required, default today), Due date (optional; blank = bill date + vendor payment days, shown as a hint), Place of supply (required, list of state codes; default is the company's state), currency fields | `frontend/src/app/dashboard/finance/purchase/page.tsx:580`, `frontend/src/app/dashboard/finance/purchase/page.tsx:586`, `frontend/src/app/dashboard/finance/purchase/page.tsx:592`, `frontend/src/app/dashboard/finance/purchase/page.tsx:438` |
| GST | Checkbox "Reverse charge (RCM)" with an explanatory text | `frontend/src/app/dashboard/finance/purchase/page.tsx:602` |
| Narration | Free text "What this bill is for" | `frontend/src/app/dashboard/finance/purchase/page.tsx:614` |
| Supporting documents | A file picker; required when the Finance setting makes the vendor's bill compulsory | `frontend/src/app/dashboard/finance/purchase/page.tsx:619` |
| Totals | Round-off (₹), and a summary: Taxable value, GST (marked "RCM — paid by us" under reverse charge), Round-off, "Payable to vendor" (or "Payable to vendor (excl. RCM GST)") | `frontend/src/app/dashboard/finance/purchase/page.tsx:623`, `frontend/src/app/dashboard/finance/purchase/page.tsx:627`, `frontend/src/app/dashboard/finance/purchase/page.tsx:631` |
| Lines | Line editor (description, HSN/SAC, quantity, unit, rate, discount, GST rate, ledger, cost centre / internal order). With a PO: a "Load PO lines" button that creates one line per PO line at the PO rate, unit and GST (18 when the PO line has no tax rate); and, when the PO has more than one line, a selector "PO line for each bill line" | `frontend/src/app/dashboard/finance/purchase/page.tsx:475`, `frontend/src/app/dashboard/finance/purchase/page.tsx:642`, `frontend/src/app/dashboard/finance/purchase/page.tsx:649` |
| 3-way match | A live panel, see section 4.5 | `frontend/src/app/dashboard/finance/purchase/page.tsx:665` |

Warnings shown above the form: a banner "A bill against a PO is checked against the PO and goods received (3-way match); a difference beyond tolerance needs a Finance Manager's approval. Once posted the bill can't be edited — correct it with a debit note."; a warning when the vendor is composition or unregistered ("... so its bill carries no input tax credit. Keep the GST rate at 0% on every line — unless this supply falls under reverse charge, in which case tick RCM."); and a warning when the vendor has neither GSTIN nor state (`frontend/src/app/dashboard/finance/purchase/page.tsx:541`, `frontend/src/app/dashboard/finance/purchase/page.tsx:545`, `frontend/src/app/dashboard/finance/purchase/page.tsx:551`).

Browser-side checks before the call (exact texts) (`frontend/src/app/dashboard/finance/purchase/page.tsx:501`, `frontend/src/app/dashboard/finance/purchase/page.tsx:502`, `frontend/src/app/dashboard/finance/purchase/page.tsx:503`, `frontend/src/app/dashboard/finance/purchase/page.tsx:504`, `frontend/src/app/dashboard/finance/purchase/page.tsx:505`):

- "Pick the purchase order this bill is against — or switch to "Direct (no PO)" for a service/expense bill."
- "Pick the vendor who issued this bill."
- "Enter the vendor's bill number exactly as printed on their invoice."
- "Round-off only absorbs paise — it must be less than ₹1 either way."
- "Attach the vendor's bill under Supporting documents — the invoice can't go for approval without it."

The save sequence is: create the invoice, upload the picked files, then, if the user holds Submit, submit it for approval. If the upload fails, the invoice stays pending and the user is told to submit after attaching (`frontend/src/app/dashboard/finance/purchase/page.tsx:508`, `frontend/src/app/dashboard/finance/purchase/page.tsx:516`, `frontend/src/app/dashboard/finance/purchase/page.tsx:518`, `frontend/src/app/dashboard/finance/purchase/page.tsx:520`).

## 3. Data model

### 3.1 `vendor_invoices`

| Group | Fields | Notes | Source |
|---|---|---|---|
| Key | `id`, unique pair (`vendor_id`, `invoice_number`) named `uq_vendor_invoice_number` | The database pair is case-sensitive; the service compares case-insensitively | `backend/app/modules/accounts/models/vendor_invoice.py:32`, `backend/app/modules/accounts/service.py:735` |
| Concurrency | `lock_version`, `lock_changed_by_id` | Optimistic lock: a save that carries an older `X-Lock-Version` for `/accounts/vendor-invoices/` is refused with 409 | `backend/app/modules/accounts/models/vendor_invoice.py:37`, `backend/app/core/optimistic_lock.py:31` |
| Type and links | `invoice_type` (default `po`), `purchase_order_id`, `vendor_id`, `invoice_number`, `invoice_date`, `due_date` | | `backend/app/modules/accounts/models/vendor_invoice.py:40` |
| GST snapshot | `vendor_gstin`, `place_of_supply_state_code`, `is_interstate`, `is_reverse_charge`, `cgst_amount`, `sgst_amount`, `igst_amount` | The vendor's GSTIN and the place of supply are copied at booking time so a later vendor edit never changes a filed return | `backend/app/modules/accounts/models/vendor_invoice.py:47` |
| Amounts (INR) | `invoice_amount` (sum of taxable values), `invoice_gst` (CGST + SGST + IGST), `round_off`, `invoice_total` | `invoice_total` = taxable + GST + round-off, but GST is left out under reverse charge | `backend/app/modules/accounts/models/vendor_invoice.py:25`, `backend/app/modules/accounts/models/vendor_invoice.py:57` |
| Legacy ledger | `expense_gl_account_id` | Kept for single-ledger invoices from before line items | `backend/app/modules/accounts/models/vendor_invoice.py:61` |
| Match | `qty_po`, `qty_gr`, `qty_invoice`, `matching_status` (default `matched`) | | `backend/app/modules/accounts/models/vendor_invoice.py:66` |
| Settlement | `payment_status` (default `pending`), `amount_paid`, `amount_due`, `payment_block`, `payment_block_reason` | `amount_paid` counts payments and debit-note adjustments alike. Payment block is in [payments-and-payment-runs.md](payments-and-payment-runs.md) | `backend/app/modules/accounts/models/vendor_invoice.py:71`, `backend/app/modules/accounts/models/vendor_invoice.py:76` |
| Foreign currency | `currency` (default `INR`), `exchange_rate` (default 1), `amount_fc`, `amount_due_fc` | All other amounts are INR | `backend/app/modules/accounts/models/vendor_invoice.py:82` |
| Posting | `journal_entry_id`, `status` (default `pending`) | | `backend/app/modules/accounts/models/vendor_invoice.py:87` |
| Variance | `variance_approved_by_id`, `variance_approved_at`, `variance_note` | | `backend/app/modules/accounts/models/vendor_invoice.py:90` |
| Cancellation | `cancelled_reason`, `created_by_id` | | `backend/app/modules/accounts/models/vendor_invoice.py:94` |

### 3.2 `vendor_invoice_lines`

A line has the standard GST line columns from `TaxLineMixin` plus the match columns (`backend/app/modules/accounts/models/vendor_invoice.py:102`, `backend/app/modules/accounts/models/tax_line.py:7`).

| Field | Notes | Source |
|---|---|---|
| `line_number`, `description` (300) | Required | `backend/app/modules/accounts/models/tax_line.py:16` |
| `store_item_id`, `hsn_sac_code`, `quantity`, `uom`, `rate`, `discount_amount` | `taxable_amount` = quantity x rate - discount | `backend/app/modules/accounts/models/tax_line.py:18`, `backend/app/modules/accounts/models/tax_line.py:12` |
| `taxable_amount`, `gst_rate`, `cgst_amount`, `sgst_amount`, `igst_amount` | Tax split computed on the server, never taken from the client | `backend/app/modules/accounts/models/tax_line.py:24` |
| `gl_account_id` (required), `cost_center_id`, `internal_order_id` | The purchase or expense ledger and the cost object | `backend/app/modules/accounts/models/tax_line.py:30` |
| `po_item_id` | The PO line this bill line is for | `backend/app/modules/accounts/models/vendor_invoice.py:107` |
| `match_status`, `qty_variance`, `price_variance` | Line result of the match (`matched` or `variance`) | `backend/app/modules/accounts/models/vendor_invoice.py:111`, `backend/app/modules/accounts/models/vendor_invoice.py:112`, `backend/app/modules/accounts/models/vendor_invoice.py:113` |

### 3.3 Status values

| Field | Values | Source |
|---|---|---|
| `status` | `pending`, `posted`, `cancelled` | `backend/app/modules/accounts/models/vendor_invoice.py:12` |
| `matching_status` | `matched`, `variance`, `approved_variance`, `not_applicable` | `backend/app/modules/accounts/models/vendor_invoice.py:10` |
| `payment_status` | `pending`, `partial`, `paid` | `backend/app/modules/accounts/models/vendor_invoice.py:11` |
| `invoice_type` | `po`, `direct`, `opening` | `backend/app/modules/accounts/models/vendor_invoice.py:17` |

## 4. The three-way match

### 4.1 Preconditions: hard stops

`check_three_way_match` is read-only. It raises an error that no approval can override in these cases (`backend/app/modules/accounts/service.py:562`). In the create route and the preview route the error becomes HTTP 400 (the preview uses 404 for the not-found message) with the exact text (`backend/app/modules/accounts/routes/vendor_invoices.py:70`, `backend/app/modules/accounts/routes/vendor_invoices.py:73`).

| Check | Message | Source |
|---|---|---|
| PO does not exist | "Purchase order not found." | `backend/app/modules/accounts/service.py:585` |
| Quantity or amount is zero or negative | "Invoice quantity and amount must both be greater than zero." | `backend/app/modules/accounts/service.py:587` |
| PO has no parent requisition | "<PO> isn't linked to a purchase requisition, so it never went through PO approval — an invoice can't be booked against it." | `backend/app/modules/accounts/service.py:592` |
| PO not released | "<PO> hasn't completed its own approval yet (Purchase Head / Senior manager / Director) — an invoice can't be booked against it until it has. Other POs of the same requisition don't matter; wait for this PO's approval to finish." The test is `po_is_released`, per PO | `backend/app/modules/accounts/service.py:597`, `backend/app/modules/accounts/service.py:598` |
| Nothing accepted yet | "No goods have been accepted against <PO> yet — record and inspect the GRN before booking the vendor's invoice." | `backend/app/modules/accounts/service.py:601`, `backend/app/modules/accounts/service.py:602` |
| Total invoiced above the PO value | "This invoice would take the total invoiced on <PO> to <total>, above the approved PO value of <value> (before GST). Already invoiced: <amount>. The PO must be amended and re-approved to pay more." | `backend/app/modules/accounts/service.py:612`, `backend/app/modules/accounts/service.py:614` |

In these messages (and in the match messages of sections 4.3 and 5) <PO> names the purchase order as "Tally PO 1234 (PO-2026-0015)" once Accounts have uploaded the Tally PO, and as "PO PO-2026-0015" before that (`backend/app/modules/p2p/po_ref.py:46`, `backend/app/modules/accounts/service.py:592`, `backend/app/modules/accounts/service.py:598`). The earlier wording quoted the portal number only.

The cap is evaluated only when every PO line has a unit price. It is the sum of quantity x unit price over all PO lines, compared with the already invoiced pre-GST amounts of all non-cancelled bills plus this bill; a 1 percent allowance is added (`backend/app/modules/accounts/service.py:609`, `backend/app/modules/accounts/service.py:610`, `backend/app/modules/accounts/service.py:611`). The 1 percent is the constant `AMOUNT_TOLERANCE_PCT` and is not a setting (`backend/app/modules/accounts/service.py:38`, `backend/app/modules/accounts/service.py:39`).

When a bill is recorded the purchase order row is locked first so that two bills booked at the same moment cannot both pass the cumulative cap (`backend/app/modules/accounts/service.py:717`).

### 4.2 What counts as "received"

Two different definitions are used.

| Used for | Definition | Source |
|---|---|---|
| Header totals and the "nothing accepted yet" stop (`_po_grn_rollup`) | Sum over goods receipts with status `completed` of accepted quantity less returned-to-vendor quantity, per line floored at zero; plus the accepted quantity of accepted service entries. The received value is that quantity times the PO line's unit price, or none if any received line has no price | `backend/app/modules/accounts/service.py:512`, `backend/app/modules/accounts/service.py:526`, `backend/app/modules/accounts/service.py:535`, `backend/app/modules/accounts/service.py:541` |
| Line-level match (`received_by_po_item`) | Per PO line: goods receipts whose status is not `reversed` and whose line quality status is `passed`, `failed` or `partial`, accepted less returned (floored at zero); plus the quantity on accepted service entries | `backend/app/modules/accounts/services/po_match.py:53`, `backend/app/modules/accounts/services/po_match.py:60`, `backend/app/modules/accounts/services/po_match.py:64`, `backend/app/modules/accounts/services/po_match.py:66`, `backend/app/modules/accounts/services/po_match.py:68` |

"Already invoiced" is the sum of invoice-line quantity per PO line over bills whose status is not `cancelled`, optionally excluding one bill (`backend/app/modules/accounts/services/po_match.py:73`, `backend/app/modules/accounts/services/po_match.py:80`).

### 4.3 Line-level match (decides the variance)

Each bill line must name the PO line it is for (`po_item_id`). On a PO with a single line the id is filled in automatically; otherwise a missing id is refused with: "Line <n>: pick which line of <PO> this invoice line is for — each bill line is matched to its own PO line and its goods receipt (use 'Load PO lines' to start from the PO)." (`backend/app/modules/accounts/services/po_match.py:92`, `backend/app/modules/accounts/services/po_match.py:99`, `backend/app/modules/accounts/services/po_match.py:102`, `backend/app/modules/accounts/services/po_match.py:103`).

`match_lines` groups the bill lines by PO line and, per PO line, computes (`backend/app/modules/accounts/services/po_match.py:106`):

| Quantity | Formula | Source |
|---|---|---|
| Group quantity | Sum of the bill-line quantities for that PO line | `backend/app/modules/accounts/services/po_match.py:128` |
| Group value | Sum of quantity x rate - discount | `backend/app/modules/accounts/services/po_match.py:126`, `backend/app/modules/accounts/services/po_match.py:129` |
| Invoice rate | Group value / group quantity (after discount) | `backend/app/modules/accounts/services/po_match.py:141` |
| Open quantity | Received - already invoiced | `backend/app/modules/accounts/services/po_match.py:139` |
| Quantity variance | Invoiced - open | `backend/app/modules/accounts/services/po_match.py:144` |
| Price variance (₹) | (Invoice rate - PO rate) x invoiced quantity, rounded to 2 decimals | `backend/app/modules/accounts/services/po_match.py:157` |
| Price variance (%) | (Invoice rate - PO rate) / PO rate x 100 | `backend/app/modules/accounts/services/po_match.py:158` |

A line is marked `variance` when any of these reasons applies; otherwise `matched` (`backend/app/modules/accounts/services/po_match.py:164`):

| Reason | Condition | Reason text | Source |
|---|---|---|---|
| Nothing open | Open quantity is not above the epsilon (1e-9) | "'<item>': nothing received and not yet invoiced (<received> received, <invoiced> already invoiced)" | `backend/app/modules/accounts/services/po_match.py:145`, `backend/app/modules/accounts/services/po_match.py:147` |
| Over-invoiced quantity | Open quantity above zero and (invoiced - open) / open x 100 is above the quantity tolerance. Invoicing less than the open quantity is never a variance | "'<item>': invoiced <qty> <unit> vs <open> received and not yet invoiced" | `backend/app/modules/accounts/services/po_match.py:149`, `backend/app/modules/accounts/services/po_match.py:150`, `backend/app/modules/accounts/services/po_match.py:151` |
| PO line has no price | PO unit price is null | "'<item>': the PO line has no unit price, so there is no agreed rate to match against" | `backend/app/modules/accounts/services/po_match.py:152`, `backend/app/modules/accounts/services/po_match.py:155` |
| Price outside tolerance | The absolute price variance percent is above the price tolerance percent, or the price cap is above zero and the absolute price variance in rupees is above the cap | "'<item>': invoice rate <rate> vs PO rate <rate> (<+x.xx%>[, <amount> on the line])" | `backend/app/modules/accounts/services/po_match.py:159`, `backend/app/modules/accounts/services/po_match.py:160`, `backend/app/modules/accounts/services/po_match.py:163` |

The price test is two-sided: a rate below the PO rate by more than the tolerance is also a variance (`backend/app/modules/accounts/services/po_match.py:159`). A PO rate of zero gives 0 percent when the invoice rate is also zero, otherwise 100 percent (`backend/app/modules/accounts/services/po_match.py:158`).

Units: when a bill line names a unit that differs from the PO line's unit (compared case-insensitively after trimming), the bill is refused rather than converted: "Line <n>: billed in '<uom>' but PO line '<item>' is ordered in '<unit>'. Enter the quantity in the PO unit (<unit>) — quantities in different units are never compared or added together." (`backend/app/modules/accounts/services/po_match.py:86`, `backend/app/modules/accounts/services/po_match.py:120`, `backend/app/modules/accounts/services/po_match.py:121`). A line that names a PO line of another PO is refused: "Line <n>: PO line #<id> is not on <PO> — pick the line from this invoice's own PO." (`backend/app/modules/accounts/services/po_match.py:121`).

The per-line result is written back to each bill line. The quantity difference belongs to the PO line and is stored on the first bill line of the group only; the price variance is stored per bill line as value minus quantity x PO rate (`backend/app/modules/accounts/services/po_match.py:174`, `backend/app/modules/accounts/services/po_match.py:181`, `backend/app/modules/accounts/services/po_match.py:182`).

### 4.4 Tolerances

The three tolerances are Finance settings in the group "Invoice match tolerances (3-way match per PO line)". They were moved from Procurement settings on 2026-11-14 (`backend/app/modules/accounts/settings.py:15`, `backend/app/modules/accounts/services/po_match.py:17`).

| Setting key | Label | Default in code | Range | Meaning | Source |
|---|---|---|---|---|---|
| `invoice_qty_tolerance_pct` | Quantity tolerance (%) | 2.0 | 0 to 50 | A bill line may invoice up to this percent more than was received and not yet invoiced on its PO line | `backend/app/modules/accounts/settings.py:59` |
| `invoice_price_tolerance_pct` | Price tolerance (%) | 1.0 | 0 to 50 | A bill line's rate may differ from the PO rate by up to this percent either way | `backend/app/modules/accounts/settings.py:62` |
| `invoice_price_tolerance_abs` | Price tolerance cap (₹ per line) | 500.0 | 0 to 10,000,000 | Even inside the percent, a line whose price difference (rate difference x quantity) is above this amount is a variance. 0 means no cap | `backend/app/modules/accounts/settings.py:64` |

Which value applies: if no Finance row exists for the key and a row saved under the old Procurement module key `p2p` does exist, the old value is used; otherwise the Finance setting, or its default in code. The effect is that moving the setting changed no company's tolerance (`backend/app/modules/accounts/services/po_match.py:27`, `backend/app/modules/accounts/services/po_match.py:40`, `backend/app/modules/accounts/services/po_match.py:42`). The live values of these settings are not known from the code (see "Open questions").

Edit permission of settings is `accounts:settings:edit` or admin (`backend/app/modules/accounts/settings.py:4`).

### 4.5 Header-level figures and the preview

`check_three_way_match` also computes header figures for display, using two hard-coded constants, 2.0 percent for quantity and 1.0 percent for amount (`backend/app/modules/accounts/service.py:38`, `backend/app/modules/accounts/service.py:39`):

- Open quantity = accepted quantity - quantity already invoiced on non-cancelled bills; the quantity variance percent is the absolute difference between invoice quantity and open quantity over open quantity (`backend/app/modules/accounts/service.py:619`, `backend/app/modules/accounts/service.py:624`).
- Open value = received value - amount already invoiced; the amount variance percent is the absolute difference between the bill's taxable value and the open value over the open value (`backend/app/modules/accounts/service.py:628`, `backend/app/modules/accounts/service.py:636`).
- When the lines are passed in, the reasons produced by these header checks are discarded and replaced by the line-level reasons (`backend/app/modules/accounts/service.py:640`, `backend/app/modules/accounts/service.py:644`). The header percentages are still returned.

Every vendor-invoice creation passes lines (a legacy single-amount payload is converted to one line), so in practice the line-level result decides `matching_status`; the header tolerances decide nothing except the PO value cap (`backend/app/modules/accounts/service.py:781`, `backend/app/modules/accounts/service.py:806`).

The returned `matching_status` is `variance` when there is at least one reason, otherwise `matched` (`backend/app/modules/accounts/service.py:654`). The result also carries `qty_po`, `qty_gr`, `po_value`, `received_value`, `already_invoiced_qty`, `already_invoiced_amount` and `variance_reasons` (`backend/app/modules/accounts/service.py:646`).

Preview routes (permission: View on `purchase_invoices`):

| Method and path | Input | Purpose | Source |
|---|---|---|---|
| `GET /accounts/vendor-invoices/match-preview` | Query `purchase_order_id`, `invoice_qty`, `invoice_amount` | Header-level preview without lines | `backend/app/modules/accounts/routes/vendor_invoices.py:60` |
| `POST /accounts/vendor-invoices/match-preview` | Body `purchase_order_id` and `lines` (each `po_item_id`, `quantity`, `rate`, `discount_amount`, `uom`) | Line-level preview. Lines with zero quantity are dropped; the quantity and amount are totalled from the lines; 404 "Purchase order not found." if the PO is missing | `backend/app/modules/accounts/routes/vendor_invoices.py:78`, `backend/app/modules/accounts/routes/vendor_invoices.py:87`, `backend/app/modules/accounts/routes/vendor_invoices.py:91` |

The form calls the POST preview 450 ms after the last change. The panel shows a badge "3-way match: within tolerance" or "3-way match: variance — needs approval", the PO quantity, GRN accepted quantity, already invoiced quantity, received value and approved PO value (before GST), a per-PO-line table (PO line, Received, Already billed, This bill, Qty diff, PO rate, Bill rate, Price diff, Match), the tolerances, and the list of variance reasons (`frontend/src/app/dashboard/finance/purchase/page.tsx:456`, `frontend/src/app/dashboard/finance/purchase/page.tsx:461`, `frontend/src/app/dashboard/finance/purchase/page.tsx:672`, `frontend/src/app/dashboard/finance/purchase/page.tsx:674`, `frontend/src/app/dashboard/finance/purchase/page.tsx:682`, `frontend/src/app/dashboard/finance/purchase/page.tsx:704`, `frontend/src/app/dashboard/finance/purchase/page.tsx:712`). A blocked match appears as an error with the real reason instead of the panel (`frontend/src/app/dashboard/finance/purchase/page.tsx:464`). The tolerance line on screen reads "Tolerances (Procurement › Settings): ..." although the settings are now in Finance (see "Code observations").

## 5. Recording a bill (`POST /accounts/vendor-invoices`)

Permission: Create on `purchase_invoices` (`backend/app/modules/accounts/routes/vendor_invoices.py:147`). The route calls `create_vendor_invoice`, writes the audit entry `created` ("<user> recorded vendor invoice '<number>' (matching: <status>).") and commits. The service raises `ValueError` messages that the route turns into HTTP 400, or 403 for a permission error (`backend/app/modules/accounts/routes/vendor_invoices.py:149`, `backend/app/modules/accounts/routes/vendor_invoices.py:159`, `backend/app/modules/accounts/routes/_common.py:24`).

The service performs these steps in order (`backend/app/modules/accounts/service.py:695`):

| Step | Rule | Message | Source |
|---|---|---|---|
| 1 | Invoice number trimmed; blank refused | "Enter the vendor's invoice number exactly as printed on their bill." | `backend/app/modules/accounts/service.py:711`, `backend/app/modules/accounts/service.py:713` |
| 2 | With a PO: the PO row is locked. Missing PO refused. The vendor is resolved from the PO: first by `vendor_id`, then by case-insensitive name | "Purchase order not found." / "No vendor master found matching PO vendor name '<name>' — add it under Finance > Masters > Vendors first." | `backend/app/modules/accounts/service.py:716`, `backend/app/modules/accounts/service.py:719`, `backend/app/modules/accounts/service.py:722`, `backend/app/modules/accounts/service.py:724`, `backend/app/modules/accounts/service.py:495` |
| 2b | Without a PO: a vendor id is required and must exist | "Pick the vendor — a direct (non-PO) invoice must name one." / "Vendor not found." | `backend/app/modules/accounts/service.py:726`, `backend/app/modules/accounts/service.py:727`, `backend/app/modules/accounts/service.py:730` |
| 3 | A blocked vendor is refused | "Vendor '<name>' is blocked — unblock it under Finance > Masters > Vendors before booking its bills." | `backend/app/modules/accounts/service.py:731`, `backend/app/modules/accounts/service.py:732` |
| 4 | Duplicate bill number for the vendor (case-insensitive, any status including cancelled) refused | "Invoice '<number>' from vendor '<name>' has already been recorded (status: <status>) — the same bill can't be booked twice." | `backend/app/modules/accounts/service.py:734`, `backend/app/modules/accounts/service.py:738` |
| 5 | The invoice date must fall in a defined financial year | Message of `fiscal_year_for` | `backend/app/modules/accounts/service.py:743` |
| 6 | Place of supply: the one sent, else the company's state (the company's state must be known) | "'<code>' is not a GST state code." / "The company's GST state isn't known, so CGST/SGST vs IGST can't be decided. Enter the company GSTIN under Company Info > Legal & Tax." | `backend/app/modules/accounts/service.py:746`, `backend/app/modules/accounts/service.py:747`, `backend/app/modules/accounts/service.py:749`, `backend/app/modules/accounts/services/gst.py:101` |
| 7 | The vendor's state comes from its GSTIN, else its state name; neither refuses the bill. Interstate = vendor state differs from place of supply | "Vendor '<name>' has no GSTIN or state, so CGST/SGST vs IGST can't be decided — complete it under Finance > Masters > Vendors." | `backend/app/modules/accounts/service.py:750`, `backend/app/modules/accounts/service.py:752`, `backend/app/modules/accounts/service.py:753` |
| 8 | Foreign currency: lines are converted to INR (see section 7.4) | see [foreign-exchange.md](foreign-exchange.md) | `backend/app/modules/accounts/service.py:756` |
| 9 | Lines: ledger defaults to the vendor's default expense ledger, else the purchase default ledger role; description defaults to "Purchase"; a `po_item_id` must be on this PO (or the bill is direct, which is refused for a line that names a PO line); a bill-line item must equal the PO line's item | "Line <n>: PO line #<id> is not on <the PO, named as in section 4.1, or "a direct (non-PO) invoice"> — pick the line from this invoice's own PO." / "Line <n>: the item doesn't match PO line #<id> — invoice the item that was ordered on that line." | `backend/app/modules/accounts/service.py:764`, `backend/app/modules/accounts/service.py:765`, `backend/app/modules/accounts/service.py:769`, `backend/app/modules/accounts/service.py:772`, `backend/app/modules/accounts/service.py:774` |
| 10 | Tax is computed on the server per line (section 7). The quantity total is the sum of line quantities | see section 7 | `backend/app/modules/accounts/service.py:776`, `backend/app/modules/accounts/service.py:777` |
| 10b | Without lines: the legacy payload needs `invoice_amount` and an expense ledger | "Add at least one invoice line (ledger, quantity, rate, GST rate)." | `backend/app/modules/accounts/service.py:778`, `backend/app/modules/accounts/service.py:779`, `backend/app/modules/accounts/service.py:780` |
| 11 | Taxable total must be above zero | "Invoice value must be greater than zero." | `backend/app/modules/accounts/service.py:789`, `backend/app/modules/accounts/service.py:790` |
| 12 | Every line ledger must be an active posting ledger and not a party control account | "Ledger id <id> not found." / "Ledger '<code> — <name>' can't take the purchase — it's inactive or a group account." / "Ledger '<code> — <name>' is a party control account — pick the purchase ledger itself." | `backend/app/modules/accounts/service.py:791`, `backend/app/modules/accounts/service.py:479`, `backend/app/modules/accounts/service.py:484`, `backend/app/modules/accounts/service.py:486`, `backend/app/modules/accounts/service.py:488` |
| 13 | Cost object: default internal order and cost centre from the PO, its requisition and the requisition's department (a new requisition or PO no longer asks for a cost centre; this chain serves older documents and the department rule, see [controlling-and-cost-centers.md](controlling-and-cost-centers.md) section 3.4); then the cost-centre and internal-order checks run with `enforce_required=True`, so a ledger that requires a cost object must have one | Messages of the controlling service | `backend/app/modules/accounts/service.py:794`, `backend/app/modules/accounts/service.py:795`, `backend/app/modules/accounts/services/controlling.py:175` |
| 14 | A composition or unregistered vendor with GST above zero is refused unless the bill is reverse charge | "Vendor '<name>' is <registration> under GST, so its bill can't carry GST input credit. Set the GST rate to 0 on every line, or mark the bill as reverse charge if RCM applies." | `backend/app/modules/accounts/service.py:796`, `backend/app/modules/accounts/service.py:797` |
| 15 | Round-off must be less than 1 rupee in absolute value | "Round-off of <+x.xx> is too large — round-off only absorbs paise (less than ₹1 either way)." | `backend/app/modules/accounts/service.py:801`, `backend/app/modules/accounts/services/gst.py:160`, `backend/app/modules/accounts/services/gst.py:163` |
| 16 | PO bills: lines get their PO line (single-line PO fills it in), then `check_three_way_match` runs. Direct bills get matching status `not_applicable` | Messages of sections 4.1 and 4.3 | `backend/app/modules/accounts/service.py:803`, `backend/app/modules/accounts/service.py:805`, `backend/app/modules/accounts/service.py:806`, `backend/app/modules/accounts/service.py:808` |
| 17 | The invoice and its lines are written with status `pending` | none | `backend/app/modules/accounts/service.py:812`, `backend/app/modules/accounts/service.py:840` |

Values stored on the invoice:

| Field | Value | Source |
|---|---|---|
| `invoice_type` | `po` with a PO, else `direct` | `backend/app/modules/accounts/service.py:813` |
| `due_date` | the date sent, else invoice date + vendor payment days (0 if blank) | `backend/app/modules/accounts/service.py:818` |
| `invoice_total` | taxable + (GST unless reverse charge) + round-off, rounded to 2 decimals | `backend/app/modules/accounts/service.py:810`, `backend/app/modules/accounts/service.py:811` |
| `amount_due` | equals `invoice_total` | `backend/app/modules/accounts/service.py:834` |
| `vendor_gstin` | the vendor's GSTIN, trimmed and upper-case, or null | `backend/app/modules/accounts/service.py:819` |
| `expense_gl_account_id` | only when the legacy ledger was sent and all lines share one ledger | `backend/app/modules/accounts/service.py:828` |
| `qty_po`, `qty_gr`, `qty_invoice` | from the match and the line quantities | `backend/app/modules/accounts/service.py:830` |
| `payment_status` | default `pending` | `backend/app/modules/accounts/models/vendor_invoice.py:71` |

## 6. Approval and posting

### 6.1 Approval type

The approval engine type is `accounts.purchase_invoice` for entity type `accounts_vendor_invoice`, on tab `purchase_invoices`, label "Purchase invoice", linking to `/dashboard/finance/purchase` (`backend/app/modules/accounts/access.py:507`). Its description reads: "A recorded vendor bill is posted to the books once approved. Bills outside 3-way-match tolerance first need a variance approval (Purchase Invoices › Approve 3-way-match variance)." (`backend/app/modules/accounts/access.py:509`, `backend/app/modules/accounts/access.py:510`).

Default stages (an admin can change the workflow in Organization > Approval Workflows) (`backend/app/modules/accounts/access.py:515`):

| Order | Stage name | Who | Condition | Source |
|---|---|---|---|---|
| 1 | "3-way-match variance" | Holders of the permission `accounts:purchase_invoices.variance_approval:approve` | Only when the request context field `has_variance` is true | `backend/app/modules/accounts/access.py:516`, `backend/app/modules/accounts/access.py:517`, `backend/app/modules/accounts/access.py:518` |
| 2 | "Posting approver" | Holders of `accounts:purchase_invoices:approve`, any one holder | Always | `backend/app/modules/accounts/access.py:519`, `backend/app/modules/accounts/access.py:480` |

Settings of the type: permission required, self approval not allowed, approvers need not be distinct (`backend/app/modules/accounts/access.py:494`). The context sent with a bill is `has_variance` (true when `matching_status` is `variance`) and `invoice_type` (po, direct, opening) (`backend/app/modules/accounts/routes/vendor_invoices.py:164`, `backend/app/modules/accounts/routes/vendor_invoices.py:166`). The amount sent is `invoice_total` and the reference is the invoice number (`backend/app/modules/accounts/routes/vendor_invoices.py:165`). The generated list shows the type in [approval types](../../03-reference/approval-types.md).

Variance approval from the Finance screen or from the central Approvals inbox needs the feature Purchase Invoices > Approve 3-way-match variance; a validator on the type enforces it for the variance stage (`backend/app/modules/accounts/access.py:484`, `backend/app/modules/accounts/access.py:490`, `backend/app/modules/accounts/access.py:491`).

### 6.2 Maker-checker

- The person who recorded the bill (`created_by_id`) cannot approve or post it, even when somebody else submitted it. The engine is told to exclude the maker and the submitter from the approvers (`backend/app/modules/accounts/access.py:248`, `backend/app/modules/accounts/access.py:249`).
- The one-click approve refuses the maker: "You recorded this purchase invoice, so you can't approve or post it yourself — another finance user must do that (maker-checker)." (`backend/app/modules/accounts/access.py:263`, `backend/app/modules/accounts/access.py:264`).
- The ledger posting function repeats the rule and applies it to administrators too: "You recorded this invoice, so you can't post it yourself — another finance user must do that." (`backend/app/modules/accounts/service.py:433`, `backend/app/modules/accounts/service.py:438`, `backend/app/modules/accounts/service.py:883`).
- The variance approval function repeats it: "You recorded this invoice, so you can't approve the variance on it yourself — another finance user must do that." (`backend/app/modules/accounts/service.py:860`).

### 6.3 Routes

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `POST /accounts/vendor-invoices/{id}/submit` | Tab `purchase_invoices` action `submit` | Send a pending bill to its approvers | `backend/app/modules/accounts/routes/vendor_invoices.py:175`, `backend/app/modules/accounts/routes/vendor_invoices.py:180` |
| `POST /accounts/vendor-invoices/{id}/approve-variance` | Feature `purchase_invoices.variance_approval` action `approve` | Kept for the old button: approves the current stage (the variance stage) through the engine. Body `note` optional | `backend/app/modules/accounts/routes/vendor_invoices.py:205`, `backend/app/modules/accounts/routes/vendor_invoices.py:210`, `backend/app/modules/accounts/routes/vendor_invoices.py:212` |
| `POST /accounts/vendor-invoices/{id}/post` | Tab `purchase_invoices` action `approve` | The approver's one click: approves the current stage, submitting the bill on the maker's behalf if nobody did. Posts to the ledger when the last stage is approved. If the bill has a variance, also needs the variance feature | `backend/app/modules/accounts/routes/vendor_invoices.py:224`, `backend/app/modules/accounts/routes/vendor_invoices.py:228`, `backend/app/modules/accounts/routes/vendor_invoices.py:234`, `backend/app/modules/accounts/routes/vendor_invoices.py:236` |
| `POST /accounts/vendor-invoices/{id}/cancel` | Tab view, then the delete rule | Cancel a pending bill | `backend/app/modules/accounts/routes/vendor_invoices.py:242`, `backend/app/modules/accounts/routes/vendor_invoices.py:247`, `backend/app/modules/accounts/routes/vendor_invoices.py:251` |
| `GET /accounts/vendor-invoices`, `GET /accounts/vendor-invoices/{id}`, `GET /accounts/vendor-invoices/{id}/settlements`, match previews | See section 10 | Read | `backend/app/modules/accounts/routes/vendor_invoices.py:101`, `backend/app/modules/accounts/routes/vendor_invoices.py:127`, `backend/app/modules/accounts/routes/vendor_invoices.py:136` |

Common guards: the bill is loaded inside the user's data scope (404 "Purchase invoice #<id> doesn't exist — it may have been removed. Refresh the Purchase Invoices list." if missing); submit and approve work only on a pending bill: "Only a pending (unposted) invoice goes through approval (current status: '<status>')." (`backend/app/modules/accounts/routes/vendor_invoices.py:30`, `backend/app/modules/accounts/routes/vendor_invoices.py:33`, `backend/app/modules/accounts/routes/vendor_invoices.py:170`, `backend/app/modules/accounts/routes/vendor_invoices.py:172`).

Submit also requires the supporting bill when the setting makes it compulsory (section 6.5) and refuses a second submission while one is live: "<reference> is already waiting for approval (<stage>). Withdraw it from the Approval panel first if you need to change it." (`backend/app/modules/accounts/routes/vendor_invoices.py:187`, `backend/app/modules/accounts/access.py:246`).

`approve-variance` answers 400 "This invoice isn't awaiting variance approval (current matching status: '<status>')." when the bill is not in `variance` (`backend/app/modules/accounts/routes/vendor_invoices.py:215`, `backend/app/modules/accounts/routes/vendor_invoices.py:216`). After a variance stage is approved the audit entry `variance_approved` is written when the matching status became `approved_variance` (`backend/app/modules/accounts/routes/vendor_invoices.py:218`, `backend/app/modules/accounts/routes/vendor_invoices.py:219`).

### 6.4 Variance approval recorded on the invoice

The engine has no per-stage hook. After every decision from the Finance routes and again inside the final decision, `sync_variance_approval` runs. When the stages whose conditions test `has_variance` are all decided and at least one is approved, it calls `approve_variance` with the first approved step's decider and comment. That function sets `matching_status` to `approved_variance` and stores the approver, the time and the note (`backend/app/modules/accounts/access.py:325`, `backend/app/modules/accounts/access.py:332`, `backend/app/modules/accounts/access.py:339`, `backend/app/modules/accounts/service.py:854`, `backend/app/modules/accounts/service.py:861`, `backend/app/modules/accounts/service.py:864`).

The screen dialog for the old button is "Approve the 3-way-match variance?" with the sub-title "The bill differs from the PO / goods received beyond tolerance.", the text "Approving lets it be posted — record why the difference is acceptable." and a note field; the button is "Approve variance" (`frontend/src/app/dashboard/finance/purchase/page.tsx:256`, `frontend/src/app/dashboard/finance/purchase/page.tsx:257`, `frontend/src/app/dashboard/finance/purchase/page.tsx:258`, `frontend/src/app/dashboard/finance/purchase/page.tsx:259`).

### 6.5 Supporting document rule

The Finance setting `proof_required_purchase_invoice` ("Vendor bill compulsory on purchase invoices", default true) makes the vendor's bill compulsory. Without it the bill cannot be submitted or posted; opening bills are exempt (`backend/app/modules/accounts/settings.py:45`, `backend/app/modules/accounts/services/proof.py:38`, `backend/app/modules/accounts/services/proof.py:41`). The check counts the non-deleted attachments of entity type `vendor_invoice` (`backend/app/modules/accounts/services/proof.py:21`). The message is: "Attach the vendor's bill to purchase invoice '<number>' first — open it in Finance › Purchase, Supporting documents › Upload. Without the bill copy the GST input credit can't be defended. (Finance › Settings › Supporting documents makes this compulsory.)" (`backend/app/modules/accounts/services/proof.py:44`, `backend/app/modules/accounts/services/proof.py:47`). It is checked at submit and again when the final approval posts the bill (`backend/app/modules/accounts/routes/vendor_invoices.py:187`, `backend/app/modules/accounts/access.py:378`, `backend/app/modules/accounts/access.py:379`).

### 6.6 What the final decision does

`_vendor_invoice_decided` runs on the engine's outcome (`backend/app/modules/accounts/access.py:371`). It acts only if the invoice still exists and is `pending`.

| Outcome | Effect | Source |
|---|---|---|
| `approved` | Check proof; sync variance approval; post to the ledger as the approving user; audit entry `posted`; send the role event `purchase_invoice_posted` ("Vendor bill <number> posted — due for payment") to holders of Payments > Create who can open the record, skipping the requester | `backend/app/modules/accounts/access.py:377`, `backend/app/modules/accounts/access.py:379`, `backend/app/modules/accounts/access.py:380`, `backend/app/modules/accounts/access.py:382`, `backend/app/modules/accounts/access.py:383`, `backend/app/modules/accounts/access.py:388` |
| `rejected` | `status` becomes `cancelled`; `cancelled_reason` = "Rejected by <user>: <reason>" (reason "rejected in approval" if none); audit entry `cancelled` | `backend/app/modules/accounts/access.py:392`, `backend/app/modules/accounts/access.py:394`, `backend/app/modules/accounts/access.py:395`, `backend/app/modules/accounts/access.py:396` |
| any other outcome (for example a return) | No handler. The bill stays `pending`; the list shows "Returned for changes"; it can be submitted again | `backend/app/modules/accounts/access.py:371`, `backend/app/modules/accounts/access.py:238`, `frontend/src/components/finance/financeUi.tsx:88` |

Notification events of this document (all registered in `backend/app/core/events/accounts.py`):

| Event key | Title | When | Recipients (role event grant) | Default channels | Source |
|---|---|---|---|---|---|
| `purchase_invoice_submitted` | Purchase invoice waiting for approval | A bill within tolerance is submitted | Holders of `purchase_invoices` approve | bell | `backend/app/core/events/accounts.py:21` |
| `purchase_invoice_variance` | Purchase invoice variance waiting for approval | A bill outside tolerance is submitted | Holders of `purchase_invoices.variance_approval` approve | bell, teams | `backend/app/core/events/accounts.py:26` |
| `purchase_invoice_posted` | Vendor bill posted — due for payment | The bill is approved and posted | Holders of Payments create | bell | `backend/app/core/events/accounts.py:58` |

The submit event text is "<reference> waiting for variance approval" or "... waiting for approval", with the message "<user> submitted <title> for <amount>; it needs its 3-way-match variance approved (PO / GRN / invoice differ beyond tolerance) or approval. Open it in Finance and approve or reject it from the Approval panel." People the engine already told directly (stage approvers) and the submitter are skipped (`backend/app/modules/accounts/access.py:154`, `backend/app/modules/accounts/access.py:159`, `backend/app/modules/accounts/access.py:164`, `backend/app/modules/accounts/access.py:166`, `backend/app/modules/accounts/access.py:170`). Events raised inside a decision go out on bell and Teams only, without email (`backend/app/core/events/accounts.py:11`). The generated list is in [notification events](../../03-reference/notification-events.md).

## 7. GST, reverse charge and rounding

### 7.1 Where the tax comes from

The tax is always computed on the server from each line's GST rate and the document's place of supply. The client's tax amounts are not used (`backend/app/modules/accounts/models/tax_line.py:12`, `backend/app/modules/accounts/services/gst.py:118`).

| Rule | Behaviour | Message | Source |
|---|---|---|---|
| Quantity | Must be above zero | "Line <n>: quantity must be greater than zero." | `backend/app/modules/accounts/services/gst.py:130`, `backend/app/modules/accounts/services/gst.py:131` |
| Rate and discount | Cannot be negative | "Line <n>: rate and discount can't be negative." | `backend/app/modules/accounts/services/gst.py:132`, `backend/app/modules/accounts/services/gst.py:133` |
| Discount | Cannot exceed quantity x rate (gross is rounded to 2 decimals) | "Line <n>: discount <d> is more than the line value <g>." | `backend/app/modules/accounts/services/gst.py:134`, `backend/app/modules/accounts/services/gst.py:135`, `backend/app/modules/accounts/services/gst.py:136` |
| GST rate | Must be one of the active rates of Finance > Masters > GST Rates; if no rate rows are active the fallback set is 0, 5, 18 and 40 | "Line <n>: GST rate <r>% isn't an active rate. Active rates: <list> (Finance > Masters > GST Rates)." | `backend/app/modules/accounts/services/gst.py:137`, `backend/app/modules/accounts/services/gst.py:154`, `backend/app/modules/accounts/services/gst.py:157` |
| Taxable | Gross minus discount, 2 decimals | none | `backend/app/modules/accounts/services/gst.py:142` |
| Split | Interstate: all tax is IGST = taxable x rate / 100, rounded to the paisa. Intrastate: CGST = SGST = taxable x rate / 200, each rounded to the paisa. A zero rate or zero taxable gives no tax | none | `backend/app/modules/accounts/services/gst.py:108`, `backend/app/modules/accounts/services/gst.py:112`, `backend/app/modules/accounts/services/gst.py:114` |
| Header totals | Sum of the rounded line figures; tax is CGST + SGST + IGST | none | `backend/app/modules/accounts/services/gst.py:145`, `backend/app/modules/accounts/services/gst.py:149`, `backend/app/modules/accounts/services/gst.py:150` |

Because the two halves are rounded separately, two half-amounts can total one paisa more or less than the single tax figure; the document uses the split amounts as computed.

Interstate or intrastate is decided by comparing the vendor's state with the place of supply. The place of supply defaults to the company's state because an inward supply is delivered to the company (`backend/app/modules/accounts/service.py:745`, `backend/app/modules/accounts/service.py:747`, `backend/app/modules/accounts/service.py:753`).

### 7.2 Registration type of the vendor

A composition or unregistered vendor cannot carry GST above zero on a bill unless reverse charge is ticked (`backend/app/modules/accounts/service.py:796`). Vendors of type `overseas` and `sez` are not restricted by this check; the code computes their tax like a regular vendor's.

### 7.3 Reverse charge

When `is_reverse_charge` is true (`backend/app/modules/accounts/service.py:810`, `backend/app/modules/accounts/service.py:894`):

- The vendor is owed only the taxable value (plus round-off). `invoice_total` and `amount_due` exclude the GST.
- The GST is credited to the ledger role `rcm_payable` ("GST Payable under Reverse Charge") instead of the vendor.
- The input credit is still debited when the bill is posted (see 7.5).
- The foreign-currency amount excludes the tax too (`backend/app/modules/accounts/service.py:837`, `backend/app/modules/accounts/services/fx.py:118`).

The code does not check that the supply is one that falls under reverse charge, and does not generate a self-invoice or pay the RCM liability; those steps are outside this document ([gst-and-tax.md](gst-and-tax.md)).

### 7.4 Foreign-currency bills

A bill may be entered in a foreign currency with line rates in that currency. The lines are converted to INR at the rate sent or the rate master's rate on the invoice date, then the GST is computed on INR lines as usual. All stored amounts are INR; `amount_fc` holds taxable plus tax in the document currency (tax excluded under reverse charge) and `amount_due_fc` starts equal to it. A foreign bill needs line items; the single-amount entry is INR only: "A <code> document needs line items (quantity x rate in <code>) — the single-amount entry is INR only." (`backend/app/modules/accounts/service.py:756`, `backend/app/modules/accounts/services/fx.py:128`, `backend/app/modules/accounts/services/fx.py:138`, `backend/app/modules/accounts/services/fx.py:145`). The tax of the document-currency amount is computed as interstate (`backend/app/modules/accounts/services/fx.py:141`). Settlement and the exchange difference are in [foreign-exchange.md](foreign-exchange.md) and [payments-and-payment-runs.md](payments-and-payment-runs.md).

### 7.5 Rounding

Round-off is a number typed by the user, less than one rupee in absolute value. It is added to the party total: a positive value increases the amount owed to the vendor (`backend/app/modules/accounts/service.py:801`, `backend/app/modules/accounts/service.py:811`). In the ledger it goes to the ledger role `round_off` on the side opposite to the party's side (`backend/app/modules/accounts/service.py:468`, `backend/app/modules/accounts/service.py:474`, `backend/app/modules/accounts/service.py:476`).

### 7.6 TDS

The code has no withholding-tax (TDS) deduction on vendor bills. No TDS field, rate, ledger or section exists on the invoice, its lines or the vendor, and the payment deduction reasons contain no TDS reason (`backend/app/modules/accounts/models/vendor_invoice.py:20`, `backend/app/modules/accounts/models/settlement_adjustment.py:14`). The only mention of TDS in the Finance feature text is as an example of a "short-payment deduction" (`backend/app/core/features/accounts.py:85`).

## 8. Posting entries

`post_vendor_invoice` builds the journal and posts it through the single ledger engine (`backend/app/modules/accounts/service.py:869`). The engine docstring of the function shows the intended entry (`backend/app/modules/accounts/service.py:870`).

| Line | Side | Ledger | Amount | Notes | Source |
|---|---|---|---|---|---|
| Purchase or expense | Debit | The ledger of each bill line, one journal line per (ledger, cost centre, internal order) | Sum of the lines' taxable amounts in that group, rounded to 2 decimals; groups of zero or less are skipped | Remarks "Invoice <number>" | `backend/app/modules/accounts/service.py:441`, `backend/app/modules/accounts/service.py:449`, `backend/app/modules/accounts/service.py:452`, `backend/app/modules/accounts/service.py:889` |
| CGST, SGST, IGST input credit | Debit | Ledger roles `cgst_input` (1151), `sgst_input` (1152), `igst_input` (1153) | The invoice's CGST, SGST and IGST amounts, only those above zero | Remarks "CGST — Invoice <number>" etc. | `backend/app/modules/accounts/service.py:459`, `backend/app/modules/accounts/service.py:464`, `backend/app/modules/accounts/service.py:890`, `backend/app/modules/accounts/models/settings.py:15` |
| Vendor | Credit | The vendor's `gl_reconciliation_account_id`, else the ledger role `ap_control` (2010, Sundry Creditors control) | `invoice_total` | Tagged with the vendor id and the due date | `backend/app/modules/accounts/service.py:886`, `backend/app/modules/accounts/service.py:892`, `backend/app/modules/accounts/models/settings.py:13` |
| RCM payable | Credit | Ledger role `rcm_payable` (2024) | `invoice_gst` | Only when reverse charge and GST above zero | `backend/app/modules/accounts/service.py:894`, `backend/app/modules/accounts/service.py:895`, `backend/app/modules/accounts/models/settings.py:21` |
| Round-off | Debit or credit | Ledger role `round_off` (5800) | The absolute round-off | Opposite side to the party side; omitted when zero | `backend/app/modules/accounts/service.py:896`, `backend/app/modules/accounts/models/settings.py:22` |

The account codes in brackets are the defaults of the ledger roles in code; a company can map a role to another ledger in Ledger Settings, and the live mapping is not known from the code ([general-ledger-and-accounts.md](general-ledger-and-accounts.md)). The purchase default ledger role is `purchase_default` (5001) and is used only to default a bill line that names no ledger (`backend/app/modules/accounts/models/settings.py:23`, `backend/app/modules/accounts/service.py:760`).

Balance: debits are taxable plus all input tax; credits are the vendor total plus, under reverse charge, the RCM tax. Under reverse charge the vendor total excludes the tax but the input credit is still debited, so the RCM credit balances it.

Header values passed to the engine (`backend/app/modules/accounts/service.py:898`):

| Item | Value | Source |
|---|---|---|
| Posting date | The invoice date | `backend/app/modules/accounts/service.py:899` |
| Posting type and voucher type | `invoice` and `purchase` | `backend/app/modules/accounts/service.py:899` |
| Voucher number | `PI/<financial year>/<NNNN>`, allocated at posting from the series of prefix `PI` | `backend/app/modules/accounts/models/journal_entry.py:25`, `backend/app/modules/accounts/service.py:179`, `backend/app/modules/accounts/service.py:181`, `backend/app/modules/accounts/services/fiscal.py:95` |
| Description | "Purchase invoice <number> — <vendor name>" | `backend/app/modules/accounts/service.py:900` |
| Reference | document type `vendor_invoice`, the invoice id. An index lets one live original journal exist per document | `backend/app/modules/accounts/service.py:901`, `backend/app/modules/accounts/models/journal_entry.py:40` |
| Created by | The approving user | `backend/app/modules/accounts/service.py:902` |

Rules enforced at posting (`backend/app/modules/accounts/service.py:869`):

| Rule | Message | Source |
|---|---|---|
| Invoice row is locked first (`SELECT ... FOR UPDATE`, reloaded) so two simultaneous posts wait | none | `backend/app/modules/accounts/service.py:55`, `backend/app/modules/accounts/service.py:876` |
| Invoice exists | "Vendor invoice not found." | `backend/app/modules/accounts/service.py:878` |
| Only a pending invoice | "Only a pending invoice can be posted (current status: '<status>')." | `backend/app/modules/accounts/service.py:879`, `backend/app/modules/accounts/service.py:880` |
| A bill still in `variance` cannot post | "This invoice is outside 3-way-match tolerance and needs variance approval before it can be posted." | `backend/app/modules/accounts/service.py:881`, `backend/app/modules/accounts/service.py:882` |
| Maker-checker | see section 6.2 | `backend/app/modules/accounts/service.py:883` |
| Every journal line: at least two lines, one side per line, ledger active and a posting ledger, vendor and customer not both on one line, balanced totals | "A journal entry needs at least two lines." and the other messages of the ledger engine | `backend/app/modules/accounts/service.py:94`, `backend/app/modules/accounts/service.py:97`, `backend/app/modules/accounts/service.py:106`, `backend/app/modules/accounts/service.py:118`, `backend/app/modules/accounts/service.py:135` |
| Financial year open and after its lock date | "Financial year <code> is closed — nothing can be posted on <date>. An admin must reopen it under Company Info > Financial Years if a correction is genuinely needed." / "Books for <code> are locked up to <date> — post on a later date, or ask an admin to move the lock date under Company Info > Financial Years." | `backend/app/modules/accounts/service.py:171`, `backend/app/modules/accounts/services/fiscal.py:57`, `backend/app/modules/accounts/services/fiscal.py:63`, `backend/app/modules/accounts/services/fiscal.py:68` |
| Accounting period open and not locked for any touched ledger | "Period <period> is closed — cannot post. Ask someone with Finance › Period Close › Approve to reopen it (Finance › Journals › Period Close) if this posting is genuinely needed." / "Period <period> is locked for GL account '<code> — <name>' — cannot post." | `backend/app/modules/accounts/service.py:139`, `backend/app/modules/accounts/service.py:143`, `backend/app/modules/accounts/service.py:150` |
| Cost centre and internal order checks, with the cost object required where the ledger demands it (purchase invoices are among the postings that enforce it) | Messages of the controlling service | `backend/app/modules/accounts/service.py:229`, `backend/app/modules/accounts/services/controlling.py:75`, `backend/app/modules/accounts/services/controlling.py:82` |
| Already posted by another request at the same moment | "This vendor invoice has already been posted to the books (someone else posted it at the same moment) — reload the page; nothing was posted twice." | `backend/app/modules/accounts/service.py:72`, `backend/app/modules/accounts/service.py:77`, `backend/app/modules/accounts/service.py:79` |

After posting, the invoice gets `journal_entry_id` and status `posted`. The service raises errors as `ValueError`; when the posting runs from the engine decision the error is returned as HTTP 400 with the reason (`backend/app/modules/accounts/service.py:904`, `backend/app/modules/accounts/service.py:905`, `backend/app/modules/accounts/access.py:102`, `backend/app/modules/accounts/access.py:381`).

A period or financial-year problem therefore surfaces at the time of the final approval, not when the bill is recorded: recording only checks that the invoice date lies in a defined financial year (`backend/app/modules/accounts/service.py:743`).

The reversal of a posted bill is not offered: no route reverses a vendor invoice. A posted bill is corrected with a debit note, which has its own approval and posting (see "Open questions").

## 9. Cancelling a bill

`POST /accounts/vendor-invoices/{id}/cancel` with body `reason` (`backend/app/modules/accounts/routes/vendor_invoices.py:242`).

| Rule | Message | Source |
|---|---|---|
| The user needs View on the tab and then the company delete rule: Delete on `purchase_invoices` and the bill was created by the user, unless the user is an admin | "You can only delete an unposted purchase invoice you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." | `backend/app/modules/accounts/routes/vendor_invoices.py:247`, `backend/app/modules/accounts/routes/vendor_invoices.py:251`, `backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:150` |
| If the bill is pending its live approval request is cancelled first (the engine allows the submitter, an admin or a holder of the tab's Cancel action) | Message of the engine | `backend/app/modules/accounts/routes/vendor_invoices.py:252`, `backend/app/modules/accounts/routes/vendor_invoices.py:253`, `backend/app/modules/accounts/access.py:292`, `backend/app/modules/accounts/access.py:296` |
| Only a pending bill | "Only a pending (unposted) invoice can be cancelled. A posted invoice is corrected with a debit note (Finance > Purchase > Debit Notes), so the books keep both the bill and its correction." | `backend/app/modules/accounts/service.py:914`, `backend/app/modules/accounts/service.py:916` |
| A reason is required | "Give a reason for cancelling the invoice." | `backend/app/modules/accounts/service.py:919`, `backend/app/modules/accounts/service.py:920` |

The bill becomes `cancelled` with `cancelled_reason`; the audit entry is `cancelled` ("<user> cancelled vendor invoice '<number>': <reason>"). A cancelled bill no longer counts as "already invoiced" in the match, and its number cannot be reused for the same vendor because the duplicate check ignores status (`backend/app/modules/accounts/service.py:921`, `backend/app/modules/accounts/service.py:922`, `backend/app/modules/accounts/routes/vendor_invoices.py:256`, `backend/app/modules/accounts/services/po_match.py:80`, `backend/app/modules/accounts/service.py:737`). The cancel dialog on the screen reads "Cancel this purchase invoice?" with "Only an unposted bill can be cancelled." and "A posted bill is never edited or deleted — correct it with a debit note."; the reason is required (`frontend/src/app/dashboard/finance/purchase/page.tsx:262`, `frontend/src/app/dashboard/finance/purchase/page.tsx:263`, `frontend/src/app/dashboard/finance/purchase/page.tsx:264`, `frontend/src/app/dashboard/finance/purchase/page.tsx:265`).

## 10. Workflow and statuses

### 10.1 `status`

| From | To | Trigger | Source |
|---|---|---|---|
| (new) | `pending` | Bill recorded (`opening` bills are created `posted`) | `backend/app/modules/accounts/service.py:812`, `backend/app/modules/accounts/services/opening.py:93` |
| `pending` | `posted` | Final approval of the engine request, or the approver's Post click when the last stage is approved | `backend/app/modules/accounts/service.py:905`, `backend/app/modules/accounts/access.py:382` |
| `pending` | `cancelled` | Cancel route, or rejection in approval | `backend/app/modules/accounts/service.py:921`, `backend/app/modules/accounts/access.py:394` |
| `posted` | none | No transition exists | `backend/app/modules/accounts/service.py:914` |

```mermaid
stateDiagram-v2
    [*] --> pending: Record bill
    pending --> pending: Submit / return / resubmit
    pending --> posted: Final approval (variance stage first when needed)
    pending --> cancelled: Cancel or rejected in approval
    posted --> [*]
    cancelled --> [*]
```

### 10.2 `matching_status`

| From | To | Trigger | Source |
|---|---|---|---|
| (new, direct bill) | `not_applicable` | Direct bill | `backend/app/modules/accounts/service.py:808` |
| (new, PO bill) | `matched` | No variance reason | `backend/app/modules/accounts/service.py:654` |
| (new, PO bill) | `variance` | At least one reason | `backend/app/modules/accounts/service.py:654` |
| `variance` | `approved_variance` | Variance stage approved (`approve_variance`) | `backend/app/modules/accounts/service.py:861` |

The status is fixed when the bill is recorded and is not recomputed later: if goods are received or another bill is cancelled after recording, the stored status does not change.

### 10.3 `payment_status`

| From | To | Trigger | Source |
|---|---|---|---|
| `pending` | `partial` | A settlement (payment, advance, debit note, deduction) reduces the amount due but not to zero | `backend/app/modules/accounts/services/vouchers.py:538` |
| `pending` or `partial` | `paid` | Amount due reaches zero or below the epsilon | `backend/app/modules/accounts/services/vouchers.py:538` |
| `paid` or `partial` | back | A settlement is released (voucher cancelled, allocation removed, write-off cancelled) | `backend/app/modules/accounts/services/vouchers.py:753`, `backend/app/modules/accounts/services/vouchers.py:760` |

The derivation is `paid` when the amount due is at most 1e-9, otherwise `partial` when the amount paid is above 1e-9, otherwise `pending` (`backend/app/modules/accounts/services/vouchers.py:538`).

## 11. Routes (reference list)

All routes are under `/accounts/vendor-invoices` (`backend/app/modules/accounts/routes/vendor_invoices.py:23`), reached at `/api/v1` (`backend/app/main.py:820`). The generated list is in [Finance API](../../03-reference/api/accounts.md).

| Method and path | Permission | Notes | Source |
|---|---|---|---|
| `GET /match-preview` | View `purchase_invoices` | Header-level preview | `backend/app/modules/accounts/routes/vendor_invoices.py:60` |
| `POST /match-preview` | View `purchase_invoices` | Line-level preview | `backend/app/modules/accounts/routes/vendor_invoices.py:78` |
| `GET ""` | View `purchase_invoices` | Filters `status`, `matching_status`, `payment_status`, `invoice_type`, `vendor_id`; data scope applied; 500 rows; each row carries the approval state | `backend/app/modules/accounts/routes/vendor_invoices.py:101`, `backend/app/modules/accounts/routes/vendor_invoices.py:111`, `backend/app/modules/accounts/routes/vendor_invoices.py:123` |
| `GET /{id}` | View `purchase_invoices` | Detail, scope applied | `backend/app/modules/accounts/routes/vendor_invoices.py:127` |
| `GET /{id}/settlements` | Feature `purchase_invoices.settlements` view | Payments, advances and debit notes settled against the bill | `backend/app/modules/accounts/routes/vendor_invoices.py:136`, `backend/app/modules/accounts/routes/vendor_invoices.py:138` |
| `POST ""` | Create | Record | `backend/app/modules/accounts/routes/vendor_invoices.py:143` |
| `POST /{id}/submit` | Submit | | `backend/app/modules/accounts/routes/vendor_invoices.py:175` |
| `POST /{id}/approve-variance` | Feature variance approve | | `backend/app/modules/accounts/routes/vendor_invoices.py:205` |
| `POST /{id}/post` | Approve | | `backend/app/modules/accounts/routes/vendor_invoices.py:224` |
| `POST /{id}/cancel` | View plus delete rule | | `backend/app/modules/accounts/routes/vendor_invoices.py:242` |
| `PATCH /accounts/vendor-invoices/{id}/payment-block` | Payments edit | Defined in the payment-run router; see [payments-and-payment-runs.md](payments-and-payment-runs.md) | `backend/app/modules/accounts/routes/payment_proposals.py:230` |

There is no route to edit a recorded bill. A mistake in a pending bill is corrected by cancelling it and recording it again.

## 12. Who can do what

Permission keys follow the pattern `accounts:<tab>:<action>` for tab actions and `accounts:<tab>.<feature>:<action>` for feature actions (`backend/app/modules/accounts/access.py:517`). The tab `purchase_invoices` has the actions of the workflow group plus submit and cancel (`backend/app/core/permission_registry.py:265`).

| Action | Permission | Extra rules | Data scope | Source |
|---|---|---|---|---|
| See bills and previews | `accounts:purchase_invoices:view` | | Bills are in the user's scope; a role with no scope for Finance sees own and assigned records only | `backend/app/modules/accounts/routes/vendor_invoices.py:109`, `backend/app/modules/accounts/access.py:93` |
| See settlement history | Feature `settlements` view | | Scope | `backend/app/core/features/accounts.py:46` |
| Record | `accounts:purchase_invoices:create` | | | `backend/app/modules/accounts/routes/vendor_invoices.py:147` |
| Submit | `accounts:purchase_invoices:submit` | The maker cannot approve afterwards | Scope | `backend/app/modules/accounts/routes/vendor_invoices.py:180` |
| Approve variance | `accounts:purchase_invoices.variance_approval:approve` | Not the maker | Scope | `backend/app/core/features/accounts.py:43`, `backend/app/modules/accounts/routes/vendor_invoices.py:210` |
| Approve and post | `accounts:purchase_invoices:approve` | Not the maker; with a variance, also the variance feature | Scope | `backend/app/modules/accounts/routes/vendor_invoices.py:228`, `backend/app/modules/accounts/routes/vendor_invoices.py:236` |
| Cancel | `accounts:purchase_invoices:delete` and own record, or admin | Only pending | Scope | `backend/app/core/permissions.py:139` |
| Attach supporting documents | Feature `proof` view, create, delete | Delete only while unposted | Scope | `backend/app/core/features/accounts.py:18`, `backend/app/core/features/accounts.py:49` |

The data scope of the bill is registered with owner `created_by_id`; a plant scope is resolved through the maker's plant because the bill has no plant column (`backend/app/modules/accounts/access.py:4`, `backend/app/modules/accounts/access.py:93`).

## 13. Links to other modules

| Module | Link | Source |
|---|---|---|
| Procurement | A PO bill is booked against `p2p_purchase_orders` and its lines; the PO must be released; the goods receipt and accepted service entries give the received quantity | `backend/app/modules/accounts/service.py:595`, `backend/app/modules/accounts/services/po_match.py:53` |
| Procurement | Goods receipt screens read the invoiced quantity of the PO from non-cancelled bills; the RFQ reopen rule reads the bill numbers on a PO | `backend/app/modules/p2p/routes/goods_receipts.py:1274`, `backend/app/modules/p2p/rfq_reopen.py:56` |
| Procurement | PO reports read invoiced quantity per PO line from the bill lines | `backend/app/modules/p2p/routes/po_reports.py:52` |
| Store | Bill lines carry the Item Master item of the PO line (`store_item_id`) | `backend/app/modules/accounts/service.py:775` |
| Finance | Cost centre and internal order defaults come from the PO and the requisition's department | `backend/app/modules/accounts/services/controlling.py:175` |
| Finance | Posting into the ledger, GST input registers, payment of the bill | [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), [gst-and-tax.md](gst-and-tax.md), [payments-and-payment-runs.md](payments-and-payment-runs.md) | |

## 14. Code observations

1. **Header tolerances are fixed constants and mostly inactive.** `QTY_TOLERANCE_PCT` = 2.0 and `AMOUNT_TOLERANCE_PCT` = 1.0 are code constants "not exposed as user-facing config yet". Their variance reasons are always replaced by the line-level result, so only the PO value cap uses `AMOUNT_TOLERANCE_PCT` (1 percent) in practice. That cap is not governed by the Finance setting `invoice_price_tolerance_pct` (`backend/app/modules/accounts/service.py:36`, `backend/app/modules/accounts/service.py:38`, `backend/app/modules/accounts/service.py:611`, `backend/app/modules/accounts/service.py:644`).
2. **Two definitions of "received".** The header roll-up uses goods receipts with status `completed`; the line match uses receipts not `reversed` whose lines are `passed`, `failed` or `partial` (section 4.2). A receipt counted by one and not the other can pass the "nothing accepted yet" stop while the line match shows nothing open (`backend/app/modules/accounts/service.py:526`, `backend/app/modules/accounts/services/po_match.py:60`).
3. **The screen text names the wrong settings home.** The match panel says "Tolerances (Procurement › Settings)" although the tolerances moved to Finance › Settings on 2026-11-14 (`frontend/src/app/dashboard/finance/purchase/page.tsx:706`, `backend/app/modules/accounts/services/po_match.py:17`).
4. **The form banner names a role.** It says a variance "needs a Finance Manager's approval", but the code routes it to holders of the variance feature, and the per-user Finance Manager flag is no longer a default approver (`frontend/src/app/dashboard/finance/purchase/page.tsx:542`, `backend/app/modules/accounts/access.py:35`).
5. **A variance bill can become unpostable if the workflow loses its variance stage.** The variance approval is derived from the stages whose conditions test `has_variance`. If an administrator removes that stage, `sync_variance_approval` finds no such stage, the status stays `variance`, and posting fails with "This invoice is outside 3-way-match tolerance and needs variance approval before it can be posted." (`backend/app/modules/accounts/access.py:318`, `backend/app/modules/accounts/access.py:332`, `backend/app/modules/accounts/service.py:882`).
6. **The approve-variance route and the post route both approve whatever stage is current.** The route name suggests the variance stage only; it checks that the matching status is `variance`, then approves the current stage (`backend/app/modules/accounts/routes/vendor_invoices.py:212`, `backend/app/modules/accounts/routes/vendor_invoices.py:217`).
7. **`matching_status` is a snapshot.** It is not recomputed at submit or at posting, so a bill matched at entry stays `matched` even if the match no longer holds when it is posted (`backend/app/modules/accounts/service.py:654`, `backend/app/modules/accounts/service.py:881`).
8. **Reverse charge is a user choice.** The code accepts the flag on any vendor and any line and posts the input credit at once (section 7.3).
9. **Input credit is posted without eligibility checks.** Every GST amount of a bill is debited to input-credit ledgers; the code has no blocked-credit or ineligible-credit handling on the bill (`backend/app/modules/accounts/service.py:890`).
10. **No TDS.** See section 7.6.
11. **Unused service functions.** `post_payment` ("Pay one vendor invoice") is defined in the same file but is not called from any route; the pay-invoice route builds the voucher itself. `QTY_TOLERANCE_PCT` is used only for the header display figures (`backend/app/modules/accounts/service.py:935`, `backend/app/modules/accounts/routes/payments.py:360`).
12. **The PO selector on the form filters by PO status in the browser only.** The server's release test is `po_is_released`; it does not check the PO status list the form uses (`frontend/src/app/dashboard/finance/purchase/page.tsx:488`, `backend/app/modules/accounts/service.py:595`).
13. **Cancelled bills still block their number.** The duplicate check does not exclude cancelled bills, so a bill cancelled by mistake cannot be re-recorded under the same number for the same vendor (`backend/app/modules/accounts/service.py:734`).
14. **Cancel needs the delete right, not a cancel right.** The route inherits the "Delete on the tab and own record" rule for an unposted bill, while the tab also has a Cancel action used by the approval engine (`backend/app/modules/accounts/routes/vendor_invoices.py:249`, `backend/app/modules/accounts/routes/vendor_invoices.py:251`, `backend/app/core/permission_registry.py:265`).
15. **The legacy single-amount payload is still accepted.** The GST amount sent must match one of the active rates within 5 paise, and the tax actually stored is recomputed from that rate (`backend/app/modules/accounts/service.py:663`, `backend/app/modules/accounts/service.py:674`, `backend/app/modules/accounts/service.py:679`).
16. **A switched-off approval workflow posts the bill at submit.** If the workflow "Purchase invoice" is switched off or no stage applies, the engine approves the request at once when it is submitted and `on_decided` posts the bill with the submitter as the poster; the posting function then refuses if the submitter is the maker (`backend/app/modules/accounts/service.py:883`, `backend/app/modules/organization/services/approval_engine.py:885`).

## 15. Not built or switched off

- No edit of a recorded bill; no reversal of a posted bill; correction is by debit note only.
- No TDS or other withholding on vendor bills.
- No automatic creation of a bill from a goods receipt; the bill is typed from the vendor's invoice.
- No payment terms discount posting at bill time; early-payment discount is taken only in payment runs ([payments-and-payment-runs.md](payments-and-payment-runs.md)).
- No import of vendor bills in the files read; the only bulk source is the opening-balance voucher.

## 16. Open questions

1. What are the live values of the three tolerance settings and has any role been given the variance feature? The code shows defaults of 2.0 percent, 1.0 percent and 500 rupees only.
2. Is the live approval workflow for "Purchase invoice" still the default two stages, or has an administrator changed it? The variance behaviour in observation 5 depends on it.
3. No debit-note document exists in this folder. The Purchase page has a "Debit Notes" tab, and posted-bill corrections depend on it. Where is it to be documented?
4. Should the PO value cap use the price tolerance setting rather than the fixed 1 percent? The code uses the fixed constant (observation 1).
5. Is the difference between the two definitions of "received" intended (observation 2)?
