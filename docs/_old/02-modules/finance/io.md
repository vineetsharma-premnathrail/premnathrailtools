---
doc_id: ERP-IO-FIN-001
title: Finance and Accounting: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-26
review_cycle: Monthly
---

# Finance and Accounting: inputs and outputs

Field names below follow the request schemas in `backend/app/modules/accounts/schemas/`; screen labels may differ slightly (`verify:` against each form). Routes: [API reference](../../12-reference/api/accounts.md). Dates `YYYY-MM-DD`, money in INR unless a currency is chosen.

## 1. Inputs

### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Journal voucher | Posting date | date | Yes | Must fall in an open financial year after its lock date | Period must be open at posting |
| | Journal type | choice | Yes | adjustment, accrual, correction, depreciation | System types (opening, year end, closing stock, GST set-off and others) cannot be picked |
| | Narration | text | No | | Editable after posting (text only, logged) |
| | Auto-reverse on | date | No | After the posting date | Used for accruals |
| | Lines: ledger | pick | Yes | Active posting ledger; not a group | Control account needs the party |
| | Lines: debit or credit | amount | Yes | One of the two, not negative | Total debit must equal total credit |
| | Lines: cost centre, internal order, vendor or customer, due date, remarks | pick, text | Conditional | A line names a vendor or a customer, not both; cost object required where the ledger says so | Internal order must be open or in progress |
| | Supporting file | file | By setting | Compulsory while "Working compulsory on manual journals" is on | |
| Purchase invoice | Purchase order or vendor | pick | One of the two | PO must be approved with a GRN accepted quantity; vendor from the PO | Direct bill = vendor, no PO |
| | Vendor invoice number, date | text, date | Yes | Same vendor plus number refused | Due date defaults from vendor payment days |
| | Place of supply (state code), reverse charge, round-off, narration | choice, bool, amount, text | No | | |
| | Lines (PO item, quantity, rate, HSN or SAC, GST rate, ledger, cost centre) | lines | Yes | Quantity and price tolerance in settings | Per-line match preview |
| | Currency, exchange rate | choice, number | No | Blank rate uses the rate master | |
| | Vendor's bill file | file | By setting | Compulsory while "Vendor bill compulsory on purchase invoices" is on | Opening-balance bills exempt |
| Debit note, credit note | Party, date, reason, lines, linked invoice | mixed | Yes | Changes taxable value; GST reversed | Own approval |
| Sales invoice | Customer | pick | Yes | CRM organisation | Credit days give the due date |
| | Invoice date, place of supply, billing and shipping address, customer PO number and date, narration, vehicle number | mixed | Date yes, rest no | | |
| | Lines (item or description, HSN, quantity, rate, discount, GST rate, ledger) | lines | Yes | | Or raised from a sales-order billing milestone |
| E-invoice details | IRN | text | No | Exactly 64 characters | Added after the government portal gives it |
| | Acknowledgement number and date | text, date | No | | |
| | E-way bill number and date | text, date | No | 12 digits | |
| Payment, receipt, expense, other receipt, contra | Type, bank or cash account, amount, mode, date | mixed | Yes | Active account with a linked ledger; cash cannot go negative | Mode: cheque, NEFT, RTGS, cash and others |
| | Vendor or customer | pick | For party vouchers | | |
| | Allocations (bill, amount) | lines | No | Not above the amount due; the bill's maker cannot settle it | Unallocated part stays as an advance |
| | Deductions (bill, reason, amount, ledger) | lines | No | Reasons: LD, penalty, bank charges, short payment, rounding, cash discount, other | Value changes need a note |
| | Advance, sales order, billing line, purchase order, advance reason | bool, pick | No | Customer advance links a sales order; supplier advance links a PO | |
| | Cheque number and date, reference or UTR, narration | text | No | | UTR helps statement matching |
| | Proof file | file | By setting | Above the "Payment proof needed above" amount; contra exempt | Can be uploaded before saving |
| Payment run | Pay-by date, bank account, mode (default NEFT), vendors, run date, notes | mixed | Date and bank yes | Mode not cash; bank not a cash account | Apply credits and take discounts are switches (on) |
| Payment run line | Exclude, reason, part amount | bool, text, amount | No | Reason compulsory when excluding; amount between 0 and due less credit and discount | Draft or rejected runs only |
| Bank reconciliation | Bank account, statement date, statement balance | mixed | Yes | | |
| Bank guarantee or LC or EMD | Direction (issued or received), instrument type and form, number, bank, party, linked order or tender, amount, currency, issue, expiry and claim-expiry dates, margin percent and amount, margin ledger, commission rate, purpose | mixed | Type and amount yes | Amount above 0 | Approval before it goes to the bank |
| Credit release request | Customer, checkpoint, order, reason | mixed | Reason yes | Only when the customer is on credit hold | |
| Dispute, collection note | Invoice, reason, promise date and amount, follow-up date | mixed | | | |
| Internal order (budget) | Code, name, description, type (capital, maintenance, IT, training), start and end date, budgeted amount, ledger, cost centre, status | mixed | Code, name | End not before start | Code unique |
| Vendor | Code, name, GSTIN, PAN, address, contact, bank name, account number, IFSC, account holder, credit limit, payment days, early-payment discount percent, reconciliation ledger, status | mixed | Code, name | Bank fields need the bank-details grant | Shared with Purchase and Store |
| Bank or cash account | Kind (bank, cash), bank name, account number and opening balance (locked after create), holder, branch, IFSC, ledger, status | mixed | | Balance never edited by hand | |
| Fixed asset | Code, name, ledger, method (SLM or WDV), rate, put-to-use date, cost | mixed | | | Capitalise from bill line or internal order |
| Exchange rate | Currency, rate type, date, rate | mixed | | | |
| Finance settings | See [overview, section 8](overview.md) | | | min and max per switch | |

### 1.2 Imports (Excel, CSV, ZIP)
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| Bank statement | Chosen bank template: generic, HDFC, SBI, ICICI, Axis, Canara / PNB / BoB (`services/bank_statement_formats.py`) | Value date (required), transaction date, description, reference or UTR, cheque number, debit, credit, balance; or one amount column plus a Dr/Cr column | Re-imported lines are handled in `services/bank_statements.py` (`verify:` exact rule) | CSV or XLSX; header row within the first 40 rows; many date formats accepted | Reconciliation > Bank statement import, create |
| Opening balances | Posted through the Opening Balances screen | Ledger lines (debit or credit), vendor bills | A bill number per vendor | | Opening Balances > edit or import |
| Planning grid | Excel export and import of a planning version | | | Locked versions refuse import | Planning > import |
| Ledgers, vendors | Permission ids `import` and `export` exist for Ledgers and Vendors (`verify:` no matching import route was found in the generated API list) | | | | |

### 1.3 Uploads
Supporting files ("Supporting documents" section) on journals, purchase invoices, debit notes, sales invoices, credit notes and payment vouchers; instrument copy on a guarantee. Stored in `accounts_attachments` (`verify:` storage location and size limit, see `routes/attachments.py`). Who can see: holders of the document's tab; delete only your own upload, per the permission hint.

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Reminder letter (dunning) | Dunning run, customer's overdue invoices | `accounts_dunning_letters.letter_number` | Dunning feature (view, create, print, edit); a managed Word document in SharePoint folder Finance / Reminder-Letters ("Save & Edit in Word"); the PDF download renders from the Word document when one exists |
| Vouchers, invoices, notes | Posted documents | JV, PV, RV, CV, PI, SI, DN, CN | On-screen. `verify:` no Word or PDF print adapter for Finance vouchers was found in the code read; Print is a permission action on these tabs |

### 2.2 Reports and exports
| Report / export | Columns / content | Filters | Permission |
|---|---|---|---|
| Trial Balance | Ledger, opening, debit, credit, closing, grouped | Period or date range | Financial Reports > view, export, print |
| Profit & Loss, Balance Sheet (Schedule III), Cash Flow | Statement lines | Period | Financial Reports |
| Aging (receivables, payables) | Buckets by party | Key date | Financial Reports |
| Budget Variance, Internal Orders, Cost Centres | Budget, actual, committed, available | Order, period | Financial Reports or Internal Orders |
| Monthly Pack | Close pack for a month | Month | Financial Reports |
| Day Book, Ledger Statement, Bank / Cash Book | Vouchers by date or ledger | Date, ledger or bank | Day Book, Ledger Statement, Bank / Cash Book (view, export, print) |
| Outstanding, party statement, MSME dues | Open bills, statement lines, 43B(h) | Key date, party | Receivables and Payables, MSME dues |
| GST registers, GSTR-1, GSTR-3B, ITC set-off preview | Working figures | Return period | GST (view, edit, export, print) |
| Payment run bank file | CSV columns: `payment_number, payment_date, mode, debit_account, beneficiary_name, beneficiary_account, ifsc, beneficiary_bank, amount, email, remarks, utr`; file name `<run number>-bank-upload.csv` | Executed runs only | Payment Runs > Download bank payment file (export) |
| Planning export | Plan grid | Version | Planning > export |
| Profit Centre P&L, Profitability | Contribution by centre, drill to line items | Period | Profit Centres, Profitability |

### 2.3 Notifications and emails
See [Workflows, section 3](workflows.md) and [Notification events](../../12-reference/notification-events.md). Approval emails and links are part of the central approval engine (every approval step mails the approver with Approve and Reject, confirm page, no login).

## 3. Data flow
```mermaid
flowchart LR
  P2P[Purchase PO and Store GRN] --> PI[Purchase invoice]
  PI --> GL[(Journal entries and balances)]
  SO[Sales order and dispatch] --> SI[Sales invoice]
  SI --> GL
  PI --> PAY[Payments and payment runs]
  SI --> COL[Collections and receipts]
  PAY --> BF[Bank file CSV]
  PAY --> GL
  COL --> GL
  BS[Bank statement file] --> REC[Reconciliation]
  PAY --> REC
  COL --> REC
  GL --> REP[Reports and monthly pack]
  GL --> CLOSE[Period and year-end close]
```
Figure 1: Data flow of Finance. Text equivalent: purchase and sales documents post to the journal; payments and receipts settle them; the bank statement is matched to payments and receipts; the journal feeds reports and closing.

## Open points
- verify: exact label text of each form field on the screens (schema names used above).
- verify: statement re-import duplicate rule, attachment size limit and storage location.
- verify: whether Ledgers and Vendors import/export exists in the UI (permissions exist; no matching API route found).
- verify: any print or Word output for vouchers and invoices.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API reference: accounts](../../12-reference/api/accounts.md) · [Database dictionary: accounts](../../12-reference/database/accounts.md) · [Permissions](../../12-reference/permissions.md)
