---
doc_id: ERP-WF-FIN-001
title: Finance and Accounting: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Finance and Accounting: business processes and workflows

Approval facts come from [Approval types](../../12-reference/approval-types.md) and are explained in [overview, section 5](overview.md). All approval workflows start switched OFF and are switched on in Organization > Approval workflows. Message texts below are copied from the code (`backend/app/modules/accounts/`); if a message changes in code, change it here.

## 1. Process map
```mermaid
flowchart LR
  SET[Set-up: ledgers, roles, FY, vendors, banks] --> AP[Purchase: bill, match, post]
  AP --> PAY[Payment or payment run, approval, bank file]
  SO[Sales order / dispatch] --> AR[Sales invoice, e-invoice fields]
  AR --> COL[Collections, dunning, credit]
  PAY --> BNK[Bank statement, reconciliation]
  COL --> BNK
  AP --> CLOSE[Month end: stock, depreciation, FX, close]
  AR --> CLOSE
  BNK --> CLOSE
  CLOSE --> REP[Reports, year-end close]
```
Figure 1: Finance flow from set-up to year-end. Text equivalent: set-up first; purchase bills then payments; sales invoices then collections; both then bank reconciliation; all then month end and reports.

| Id | Process | Section |
|---|---|---|
| WF-FIN-01 | Set-up: chart of accounts, ledger roles, opening balances | 2.1 |
| WF-FIN-02 | Manual journal, approval and reversal | 2.2 |
| WF-FIN-03 | Vendor bill, 3-way match, post, debit note | 2.3 |
| WF-FIN-04 | Payment, allocation, payment run and bank file | 2.4 |
| WF-FIN-05 | Sales invoice, credit note, e-invoice fields | 2.5 |
| WF-FIN-06 | Bank statement and reconciliation | 2.6 |
| WF-FIN-07 | Receivables, collections, dunning, disputes, credit release | 2.7 |
| WF-FIN-08 | Bank guarantee, LC and EMD | 2.8 |
| WF-FIN-09 | Fixed assets and depreciation | 2.9 |
| WF-FIN-10 | Month end, period close and year-end close | 2.10 |
| WF-FIN-11 | Foreign currency and revaluation | 2.11 |
| WF-FIN-12 | Budgets (internal orders) and project link | 2.12 |
| WF-FIN-13 | Reports and GST working figures | 2.13 |
| WF-FIN-14 | Costing and profitability | 2.14 |

## 2. Processes

### 2.1 WF-FIN-01 Set-up
**Trigger:** new company, new ledger, new vendor or bank. **Actors:** Finance with Masters tick, admin for financial years. **Result:** system can post.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Admin | Define financial years in Company Info (start, end, status, lock date) | A posting is allowed only inside an open year after its lock date | 2 |
| 2 | Finance | Masters > Account Groups, Ledgers: create the tree and posting ledgers; mark control accounts and posting accounts | Group ledgers cannot take postings | 3 |
| 3 | Finance | Masters > Ledger Settings: map every ledger role (AP control, GST input and output, round-off, stock, retained earnings, depreciation, advances, FX, bank charges and so on) | Posting code reads the role, never a fixed code | 4 |
| 4 | Finance | Masters > GST Rates, Bank & Cash (link each bank to a ledger), Vendors (GSTIN, bank details, payment days, early-payment discount, status) | A bank without a ledger cannot be used for money | 5 |
| 5 | Finance | Masters > Opening Balances: post the opening voucher | OB voucher posts; closing balances carry forward | 6 |
| 6 | Finance | Gear > Finance settings: review limits, tolerances, proof switches | Values apply at once | End |

**States:** account active or inactive; vendor active, inactive or blocked (a blocked vendor is excluded from payment runs).

**Exceptions:** "No financial year covers dd-Mon-yyyy. Ask an admin to add it under Company Info > Financial Years before posting on that date." / "'<bank>' has no GL ledger linked - set one under Finance > Masters > Bank & Cash Accounts first."

### 2.2 WF-FIN-02 Manual journal, approval and reversal
**Trigger:** adjustment, accrual, correction or depreciation entry. **Actors:** maker, Journal approver. **Result:** posted JV voucher.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Maker | Journals > Journal Vouchers: create with date, type, lines (ledger, debit or credit, cost centre or internal order, party for control accounts), optional auto-reverse date | Draft saved; balanced, active posting ledgers only | 2 |
| 2 | Maker | Attach working or approval note | Required by setting "Working compulsory on manual journals" | 3 |
| 3 | Maker | Submit | Approval request "Manual journal voucher" opens; approvers are notified (bell and Teams) | 4 |
| 4 | Journal approver (not the maker) | Approve (the old Post button also does it) | Journal gets `JV/<FY>/<NNNN>`, balances updated | 5 |
| 5 | Reverser (feature "Reverse posted journals") | Reverse with reason and date | Mirror entry posts, original shows reversed | End |

**States:** draft > posted > reversed; draft > cancelled (discard or reject). Only draft may be discarded; posted may only be reversed. Reversal of a reversal is refused. A journal that settles bills cannot be reversed until those allocations are removed.

**Approvals:** type `accounts.journal_voucher`, default one stage, any one holder of Journal Vouchers > Approve, no self-approval. Reject cancels the draft with the reason.

**Exceptions:** "Journal entry is out of balance - total debit X does not equal total credit Y (difference +Z)." / "Line n: each line must have exactly one of debit or credit amount - not both, not neither." / "You recorded this journal, so you can't post it yourself - another finance user must do that." / "Give a reason for the reversal - it goes on the audit trail." / "... is itself a reversal and can't be reversed again - post a fresh journal instead." / "Line n: '<code - name>' is a control account - name the vendor or customer this line belongs to, or the party ledgers won't agree with it."

### 2.3 WF-FIN-03 Vendor bill, match, post, debit note
**Trigger:** vendor bill received. **Actors:** maker (Finance), Posting approver, variance approver. **Result:** posted bill, payable raised.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Maker | Purchase > Purchase Invoices: pick PO (or direct bill, or opening balance), enter vendor invoice number, date, lines with HSN or SAC, GST, ledger; attach the vendor's bill | Live 3-way match per PO line against accepted quantity on GRN and PO rate; duplicate vendor plus invoice number refused | 2 |
| 2 | System | Decides matched, variance or hard stop | Hard stop: PO approval incomplete, nothing accepted on GRN, or total above PO value | 3 |
| 3 | Maker | Submit | Request opens; if variance, the variance stage comes first | 4 |
| 4 | Variance approver (holder of Approve 3-way-match variance, not the maker) | Approve the variance stage | Variance approval recorded on the bill | 5 |
| 5 | Posting approver (not the maker) | Approve | Dr purchase or expense ledger and GST input (CGST, SGST or IGST, reverse charge if set), Cr Sundry Creditors (vendor); bell event "Vendor bill posted - due for payment" | 6 |
| 6 | Finance | Raise a debit note for a return or rate difference | Debit note goes through its own approval; GST reversed | End |

**States:** pending (recorded) > posted > paid or part-paid; pending > cancelled (reject or cancel). Matching status: matched, variance, hard stop never saved.

**Approvals:** `accounts.purchase_invoice`; stages: 3-way-match variance (only when the bill has variance) then Posting approver. `accounts.debit_note`: Debit note approver.

**Exceptions:** "Invoice '<no>' from vendor '<name>' has already been recorded (status: ...)". Proof missing while setting is on blocks submit and approve. A bill is blocked for payment only through the API (no screen). Bill maker trying to approve variance, post or pay: refused with "You recorded this invoice, so you can't <approve the variance on|post|pay> it yourself - another finance user must do that."

### 2.4 WF-FIN-04 Payment, allocation, payment run and bank file
**Trigger:** bill due or advance needed. **Actors:** Finance (recorder), Finance approver, Partner, executor. **Result:** posted payment vouchers, bank upload file.

Single payment:

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Recorder | Payments > New voucher (Vendor Payments, Customer Receipts, Expense Payments, Other Receipts, Contra), allocate to bills, add deductions if any, attach proof if the setting needs it | Voucher saved "pending approval" when it must wait (BR-FIN-012), else posts at once | 2 |
| 2 | Finance approver, then Partner (only when the workflow is ON; OFF = approved at once and posted) | Approve both stages | Voucher gets PV or RV or CV number and posts: vendor Dr Sundry Creditors Cr Bank; customer Dr Bank Cr Sundry Debtors | 3 |
| 3 | Finance (feature Allocate) | Allocate an advance or on-account amount later; remove an allocation | Bill balances change | End |

Payment run:

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Builder | Payments > Payment runs: pick pay-by date, bank account, mode, optional vendors, apply credits, take discounts | `PP/<FY>/<NNNN>` draft with due bills; open debit notes and supplier advances netted; blocked bills or vendors marked excluded with the reason | 2 |
| 2 | Builder | Exclude a bill (reason required) or part-pay it | Total recalculated; only draft or rejected runs change | 3 |
| 3 | Builder | Submit | Vendor bank details copied onto the lines; refused if a vendor has no account number or IFSC | 4 |
| 4 | Finance approver (not the builder), then Partner (workflow ON; OFF = approved at once) | Approve | Run becomes approved; event "Payment run approved - ready to execute" | 5 |
| 5 | Executor (feature Execute payment runs) | Execute (Pay now) | Credits set off first; one payment voucher per vendor, allocated bill-wise; early discount posted as a deduction; run becomes executed; event "upload the bank file" | 6 |
| 6 | Exporter (feature Download bank payment file) | Download the CSV | File built from the frozen bank details; export is logged | End |

**States:** run draft > submitted > approved > executed; draft or submitted or approved > cancelled (with reason); rejected returns to draft when edited.

**Exceptions:** "No vendor bill is due by dd-Mon-yyyy that isn't already paid, blocked, in another payment run or waiting in a held payment - pick a later 'pay by' date or other vendors." / "Vendor <name>'s bank details were changed after this payment run was approved - confirm the account with the vendor; if the new account is right, cancel this run and build a new one so it is approved again." / "Invoice '<no>' now has only X due (it was settled elsewhere after the run was built) - cancel this run and build a new one." / "Payment run <no> hasn't been executed yet - the bank file lists the posted payments." / "'<bank>' has only X on dd-Mon-yyyy; paying Y would make cash negative. Record the cash withdrawal/receipt first (a contra or receipt voucher)."

**Segregation:** the executor must not be the maker of any bill in the run; the vouchers record the run's approver as approver.

### 2.5 WF-FIN-05 Sales invoice, credit note, e-invoice fields
**Trigger:** goods dispatched or a billing milestone is due. **Actors:** maker, Invoice approver. **Result:** issued SI number, receivable raised.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Maker | Sales > Billing Due: pick a sales order and its milestone, or Sales > Sales Invoices > new; customer, lines with HSN, GST, place of supply, billing address | Draft; due date from the customer's credit days | 2 |
| 2 | Maker | Submit | Request "Sales invoice" opens | 3 |
| 3 | Invoice approver (not the maker) | Approve | SI number given; Dr Sundry Debtors, Cr revenue and GST output; if no IRN, event "Sales invoice issued without an IRN" | 4 |
| 4 | Finance (feature E-invoice details) | Record IRN, acknowledgement number and date, e-way bill number and date from the government portal | Saved on the invoice, no amount changes | 5 |
| 5 | Maker | Credit note for return or rate difference | Own approval; GST reversed | End |

**States:** pending (draft) > posted > collected (pending, partial, collected, overdue); pending > cancelled. Collection status shows overdue when posted, unpaid and past due.

**Exceptions:** "An IRN is exactly 64 characters - copy it in full from the e-invoice portal." / "An e-way bill number is 12 digits." / "This invoice is cancelled." / "Only a draft (unissued) sales invoice goes through approval (current status: '...')."

### 2.6 WF-FIN-06 Bank statement and reconciliation
**Trigger:** bank statement received. **Actors:** reconciler, completer (feature Complete reconciliation). **Result:** locked reconciliation for the statement date.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Reconciler | Bank & Cash > Reconciliation (BRS): new reconciliation with bank account, statement date, statement balance | Book balance taken from the ledger | 2 |
| 2 | Reconciler | Import statement file (choose a template: generic, HDFC, SBI, ICICI, Axis, Canara/PNB/BoB) | Header row found in first 40 rows; duplicate lines handled by the import | 3 |
| 3 | Reconciler | Auto-match | Passes: UTR or reference, cheque number, unique amount and date within 10 days | 4 |
| 4 | Reconciler | Match remaining lines by hand, or Book from statement (bank charges, interest, direct credits) | Voucher side marked cleared at the line's value date; booking posts and clears a voucher | 5 |
| 5 | Completer | Complete reconciliation | Locks the snapshot | End |

**Exceptions:** "Cannot complete - reconciliation is off by X. Tick the vouchers the bank has cleared, ..." / "Pick vouchers that add up exactly, or book the difference (e.g. bank charges) as its own voucher first."

### 2.7 WF-FIN-07 Receivables, collections, dunning, disputes, credit release
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Collector | Outstanding > Receivables: see open bills, ageing as of a key date, party statement | Disputed amount shown separately | 2 |
| 2 | Collector | Collections: log contact, promise to pay, follow-up date | Events "Collection follow-up today", "Promise to pay broken" | 3 |
| 3 | Collector | Dunning run | One letter per ticked customer, bill reminder level raised (levels at 7, 30, 60 days by default; below Rs 1,000 skipped); letter is a managed Word document | 4 |
| 4 | Collector | Raise a dispute on an invoice | Disputed amount held out of collections and credit overdue | 5 |
| 5 | Resolver (feature Resolve disputes) | Resolve with outcome (accepted, credit note, rejected) | Event "Customer dispute resolved" | End |

Credit release:

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Store user | Dispatch to a customer over limit or overdue | Blocked: "<what> is on credit hold for <customer> - <reasons>. Ask Finance to release the credit block: 'Request credit release' on this screen, or Finance > Outstanding > Credit - or collect the overdue amount / raise the limit in CRM first." | 2 |
| 2 | Requester | Request credit release with a reason | `CR-<year>-NNNN` pending; event to Finance approvers | 3 |
| 3 | Finance approver (not the requester), then Partner if excess above Rs 25,00,000 | Approve with comment | Released for the valid-days setting; requester told | 4 |
| 4 | Requester | Or withdraw the request | Status withdrawn | End |

**States:** release pending approval > released, rejected, withdrawn. `verify:` the sales order confirmation checkpoint is not enforced in code (see overview, section 10).

**Exceptions:** "Say why the order / dispatch should go ahead despite the credit block ..." / "<customer> is within credit (exposure X, nothing overdue) - no release is needed." / "Release <no> is already waiting for a Finance approver."

### 2.8 WF-FIN-08 Bank guarantee, LC and EMD
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Finance | Bank & Cash > Guarantees & EMD: create (instrument type, direction given or received, amount, margin percent, dates) | `BG/<FY>/<NNNN>`; draft | 2 |
| 2 | Finance | Submit | Request "Bank guarantee / LC / EMD" opens | 3 |
| 3 | Finance approver, then Partner (workflow ON; OFF = approved at once) | Approve | Status approved; event "approved - apply to the bank" | 4 |
| 4 | Finance (Issue, extend and release) | Issue (mark issued by the bank), extend, release or close | Status active, then released | 5 |
| 5 | Finance (Margin money and commission) | Place margin money, book commission | Vouchers post to the margin money and commission ledgers | 6 |
| 6 | Approver (Record invocation) | Record invocation | Claim booked; event "Bank guarantee invoked" | End |

**States:** draft > submitted > approved > active > released or invoked; cancelled from open states. Margin: none, placed, released, consumed. Event "Bank guarantee expiring" at 30, 15, 7, 1 days and after.

### 2.9 WF-FIN-09 Fixed assets and depreciation
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Finance | Assets > Register: add asset (method straight line or written-down value, rate, put-to-use date); or Capitalisation from a bill line or internal order | Asset and its ledgers set | 2 |
| 2 | Requester | Depreciation: preview, then run for a month | Approval request "Depreciation run" (self-approval allowed for holders of Depreciation > Approve) | 3 |
| 3 | Depreciation approver | Approve | Month's depreciation journal posts | 4 |
| 4 | Finance | Retirement (sell or scrap, all or part) | Catch-up depreciation, gain or loss; sale raises a draft sales invoice through the clearing ledger | 5 |
| 5 | Finance | Reverse a run (feature Reverse depreciation runs) | Journal reversed | End |

Tax depreciation: asset blocks, opening balances, schedule and deferred tax are on Assets > Tax Depreciation (view, edit, export).

### 2.10 WF-FIN-10 Month end, period close and year-end close
Order the module expects:

| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Finance | Post or cancel every pending bill, invoice, note, held payment and draft journal dated in the month | Required before close |
| 2 | Finance | Reconcile each bank account to the month-end statement | Locked reconciliations |
| 3 | Finance | Accruals (journal type accrual with auto-reverse date) | Mirror entry on the 1st |
| 4 | Finance | Depreciation run | Posts through approval |
| 5 | Finance | FX revaluation (WF-FIN-11) | Posts and auto-reverses |
| 6 | Finance | Closing stock valuation: create, adjust lines, post | Dr Stock-in-Hand, Cr Changes in Inventories; auto-reversal next day; event "Closing stock posted" |
| 7 | Finance | GST: check GSTR-1 and GSTR-3B figures, post ITC set-off, pay the cash portion by an expense payment | Set-off voucher posts |
| 8 | Finance | Review Trial Balance, P&L, Balance Sheet, Cash Flow | Reports |
| 9 | Period close approver | Journals > Period Close: Close the month | Request "Accounting period close"; a holder of Period Close > Approve closes at once; others' requests wait; month locked; event "Accounting period closed" |
| 10 | Year-end approver | At 31 March: Reports > Year-end Close | Request "Financial year close"; profit or loss moved to Retained Earnings; year marked closed |

**Reopen:** a holder of Period Close > Approve reopens a month with a reason (the old rule "admin only" is superseded, decision 2026-11-14). Year reopen reverses the year-end entry with a reason and sets the year open.

**Exceptions:** "<period> hasn't ended yet (it runs to dd-Mon-yyyy) - close a month only after its last day, once every document for it is in." / "Cannot close <period> - vendor invoice '<no>' is still pending (not posted). Post or cancel it first." / "Cannot close <period> - its closing-stock valuation is still a draft. Post it (Finance > Inventory) or cancel it first." / "Cannot close <period> - a payment voucher dated ... is still waiting for approval. Get it approved or rejected first (My Approvals)." / "Financial year <FY> has already been closed." / "<n> draft journal(s) dated in <FY> are still waiting - post or discard them first."

### 2.11 WF-FIN-11 Foreign currency and revaluation
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Finance (feature Exchange rates) | Currencies & FX > Currencies & Rates: add rate | Rate in force by date, used by documents |
| 2 | Maker | Enter a foreign bill, invoice or payment with currency and rate | Lines converted to INR before GST and posting; foreign amount kept |
| 3 | System | Settle in the same currency at a different rate | Realised gain or loss posted on the party's control ledger |
| 4 | Finance (feature FX revaluation, approve) | Revaluation preview, post, cancel | Unrealised difference posts on the last day of the month and reverses on the 1st; advances not revalued |

### 2.12 WF-FIN-12 Budgets and project link
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Finance | Masters > Internal Orders: create budget (code, type capital, maintenance, IT or training, dates, budgeted amount, ledger, cost centre) | Open |
| 2 | Finance | Move status open > in progress > completed > closed | Only open and in progress accept postings; reopening a closed budget needs a reason and a Partner |
| 3 | Project manager or R&D | Link the project to an open or in-progress budget no other project holds | Budget picker shows code, name and amount still available |
| 4 | System | Spend | Actual from posted bills, expenses and journals carrying the budget; committed from issued POs not yet billed; available = budget - actual - committed |
| 5 | Finance | Reports > Budget Variance, Internal Orders | Budget against actual |

**Exceptions:** "Budget <code> is already linked to <project>. One budget belongs to one project so spend is not counted twice - ask Finance to create a separate budget for this project." / "Budget <code> is <status> in Finance - only Open or In progress budgets can be linked. Ask Finance to reopen it, or pick another budget." / "Give the reason for reopening a closed order - it goes to the Partner who approves it and on the audit trail."

### 2.13 WF-FIN-13 Reports and GST working figures
Reports tab: Trial Balance, Profit & Loss, Balance Sheet, Cash Flow, Aging, Budget Variance, Cost Centres, Internal Orders, Monthly Pack, Year-end Close. Journals: Day Book, Ledger Statement (open a voucher by number). GST tab: Registers, GSTR-1, GSTR-3B, ITC Set-off (preview then post). Reports are not scoped by creator; they need the tab's view tick. Cost of materials = opening stock + purchases - closing stock (periodic inventory).

### 2.14 WF-FIN-14 Costing and profitability
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | Cost accountant | Costing & Profitability > Cost Estimates: preview and run for an item with a draft or active production BOM | Estimate saved |
| 2 | Cost accountant | Mark for release | Event "Cost estimate waiting for release" |
| 3 | Approver (Cost Estimates > Approve) | Release | Item standard price updated, history kept; event "Standard price released" |
| 4 | Viewer | Order Variance, Profit Centres, Profit Centre P&L, Profitability | Plan vs actual per work order; margins with drill-down |

Controlling tab: Planning (versions, grid, import, lock), Plan vs Actual, Activity Rates, Allocations, Overhead; allocation and overhead runs are reversible by the reversal feature.

## 3. Notifications raised
Names from [Notification events](../../12-reference/notification-events.md). Channels: approval, reminder and assignment events go to bell and Teams, results to the bell.

| Event | Who | Channel |
|---|---|---|
| `journal_submitted`, `purchase_invoice_submitted`, `purchase_invoice_variance`, `sales_invoice_submitted`, `payment_submitted`, `payment_run_submitted`, `guarantee_submitted`, `period_close_requested`, `depreciation_requested`, `year_close_requested`, `credit_release_requested`, `cost_estimate_marked` | Holders of the approving tick (approval) | Bell and Teams |
| `purchase_invoice_posted`, `payment_run_approved`, `payment_run_executed`, `closing_stock_posted`, `period_closed`, `standard_price_released`, `guarantee_approved`, `guarantee_rejected`, `guarantee_invoked`, `credit_release_decided`, `credit_release_decision`, `dispute_raised`, `dispute_resolved`, `sales_invoice_e_invoice_pending` | Role holders or the requester (results) | Bell |
| `guarantee_expiring` (30, 15, 7, 1 days and after) | Guarantee editors and the creator | Bell (`verify:` trigger, no Finance job found in `core/jobs.py`) |
| `collections_follow_up`, `collections_promise_broken` | The collector | Bell (`verify:` trigger) |
| `sales_billing_due` | Everyone with Finance access | Bell |

## Open points
- verify: switching a workflow off and clicking Post (see overview, section 5.2).
- verify: exact step texts of the screens for dunning run, disputes and guarantee forms were read from the routes and page titles, not by clicking through the live screens.
- verify: credit check at sales order confirmation is not wired.
- verify: scheduled triggers of reminder events.
- verify: the list of states of a dispute (read from route names only).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Approval types](../../12-reference/approval-types.md) · [API reference: accounts](../../12-reference/api/accounts.md)
