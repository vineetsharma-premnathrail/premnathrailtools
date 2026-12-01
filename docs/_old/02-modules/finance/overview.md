---
doc_id: ERP-MOD-FIN-001
title: Finance and Accounting: overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Finance and Accounting: overview

Replaces `FINANCE_MODULE_OVERVIEW.md` (2026-10-06, now Deprecated). Code: `backend/app/modules/accounts/` (module key `accounts`, shown as "Finance & Accounting"); screens: `frontend/src/app/dashboard/finance/`; navigation: `frontend/src/components/finance/FinanceNav.tsx`.

## 1. Purpose and place in the business flow
Finance is the last step of the core flow: Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > **Finance**. It keeps the double-entry books in INR, pays vendors for what Purchase ordered and Store received, bills customers for what was sold and dispatched, controls customer credit, tracks bank, cash, assets, budgets and costs, and closes the books each month and year.

Every posting to the books goes through one function, `post_journal_entry()` in `backend/app/modules/accounts/service.py`. Posted vouchers are never edited or deleted: a mistake is reversed or corrected by a note.

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Chart of accounts, account groups, ledger roles, opening balances | Payroll (kept outside the portal, ADP); HR expense claims only post through ledger roles `employee_reimbursement_payable` and `staff_*_expense` |
| Financial-year voucher series, period close, year-end close | TDS and TCS: not built (owner decision, section 6) |
| Manual journals (maker-checker, reversal, auto-reversing accruals) | Calling the government e-invoice or e-way bill service (fields only, section 6) |
| Vendor invoices (3-way match), debit notes, payments, payment runs, bank file | Automatic Store receipt and issue postings (periodic inventory, section 6) |
| Sales invoices (including billing from sales orders), credit notes, e-invoice fields | GST return filing (the screens give working figures only) |
| Receivables: outstanding, collections, dunning letters, disputes, credit management, MSME dues | Auto-send of reminder letters |
| Bank accounts, cash book, bank statement import, reconciliation, liquidity forecast, guarantees and EMD | Customer payment-terms master (due date comes from the customer's credit days) |
| Fixed assets, depreciation, tax depreciation, retirements | |
| Foreign currency and month-end revaluation | |
| Budgets (internal orders) and their link to projects; cost estimates, profit centres, planning, allocations, overhead | |
| Financial reports and monthly pack | |

## 3. Screens and navigation
Top tabs come from `FinanceNav.tsx`; sub-tabs are the names shown in the Role editor (see [Permissions](../../12-reference/permissions.md), section "Finance & Accounting"). Settings is the gear next to the bell, not a tab.

| Tab | Sub-tabs / screens | Permission tab ids | Purpose |
|---|---|---|---|
| Masters | Company & FY, Account Groups, Ledgers, Ledger Settings, GST Rates, Bank & Cash, Vendors, Internal Orders, Opening Balances | `company_fy`, `account_groups`, `ledgers`, `ledger_settings`, `gst_rates`, `bank_cash_accounts`, `vendors`, `internal_orders`, `opening_balances` | Set-up data. Financial years themselves are kept in Company Info (Platform module) |
| Journals | Journal Vouchers, Day Book, Ledger Statement, Period Close | `journal_vouchers`, `day_book`, `ledger_statement`, `period_close` | Manual journals, voucher lookup, month close |
| Purchase | Purchase Invoices, Debit Notes | `purchase_invoices`, `debit_notes` | Vendor bills, 3-way match, purchase returns and rate differences |
| Sales | Sales Invoices, Billing Due, Credit Notes | `sales_invoices` (feature `billing_due`), `credit_notes` | Customer invoices, billing from sales-order milestones, e-invoice fields |
| Payments | All, Vendor Payments, Customer Receipts, Expense Payments, Other Receipts, Contra; Payment runs page; Advances and write-offs page | `payments`, `payment_runs` | Vouchers, bill-wise allocation, payment runs |
| Bank & Cash | Accounts, Bank / Cash Book, Reconciliation (BRS), Liquidity Forecast, Guarantees & EMD | `bank_book`, `reconciliation`, `liquidity`, `guarantees` | Bank balances, statement matching, cash forecast, BG / LC / EMD register |
| GST | Registers, GSTR-1, GSTR-3B, ITC Set-off | `gst` | Tax registers and working figures |
| Outstanding | Receivables (customers), Payables (vendors); pages Collections, Disputes, Credit, MSME dues | `outstanding`, `collections`, `disputes`, `credit_management` | Open bills, ageing, follow-up, credit holds |
| Inventory | Stock Value, Purchase / Sales Impact, Closing Stock | `inventory` | Month-end stock valuation posted to the books |
| Assets | Register, Depreciation, Capitalisation, Retirements, Reconciliation, Tax Depreciation | `fixed_assets`, `depreciation`, `tax_depreciation` | Asset register and depreciation |
| Currencies & FX | Currencies & Rates, Revaluation | `currencies` | Exchange rates, revaluation |
| Reports | Trial Balance, Profit & Loss, Balance Sheet, Cash Flow, Aging, Budget Variance, Cost Centres, Internal Orders, Monthly Pack, Year-end Close | `financial_reports`, `year_end_close` | Statements and close |
| Controlling | Planning, Plan vs Actual, Activity Rates, Allocations, Overhead | `co_planning`, `activity_rates`, `allocations`, `overhead` | Cost-centre planning and cost distribution |
| Costing & Profitability | Cost Estimates, Order Variance, Profit Centres, Profit Centre P&L, Profitability | `product_costing`, `profit_centers`, `profitability` | Standard cost, plan vs actual per work order, margins |
| Settings (gear) | Finance settings | `settings` | Switches in section 8 |

## 4. Roles and access
Owner decision (2026-11-14, `access.py` header): the role matrix tick alone decides who may do what. The per-user "Finance Manager" flag is no longer a default approver; an admin may still name flag holders as approvers in Organization > Approval workflows. Admin is not an approver by being admin (decision 2026-11-04): an admin can only reassign a stuck step.

| Grant (module `accounts`) | Can do | Data scope |
|---|---|---|
| Tab `view` | Open the screen and read | Journals, purchase and sales invoices, notes, payment vouchers and reconciliations are scoped by creator (`register_scoped` in `access.py`); a role with no scope sees own plus assigned records, "Entire organization" sees all |
| Tab `create` / `edit` / `delete` | Record, change, delete drafts | Same; delete of a draft also needs the Delete scope of the role |
| Tab `submit` | Send a draft to its approvers | Same |
| Tab `approve` | Approve the current approval stage and so post | Same; the maker can never approve own document |
| Tab `cancel` / `reject` | Cancel a posted voucher or reject at approval | Same |
| Feature grants | Reverse posted journals, approve 3-way-match variance, execute payment runs, download the bank file, e-invoice details, bill from sales order, margin and invocation on guarantees, and others | Same |

Masters (ledgers, vendors, internal orders, bank accounts) are not scoped. Reports (trial balance, P&L, balance sheet, cash flow, ageing, outstanding, GST, liquidity) are not scoped on purpose, because a scoped total would be a wrong total; they are gated by their tab's view tick. Full list of ids: [Permissions](../../12-reference/permissions.md).

## 5. Approvals
Facts from [Approval types](../../12-reference/approval-types.md) and `access.py`, `receivables_access.py`, `services/guarantees.py`, `routes/internal_orders.py`. **Every approval workflow starts switched OFF** and is switched on per document type in Organization > Approval workflows. When a workflow is off the engine approves a submitted request at once (`approval_engine.submit`), but the posting code still enforces the maker-checker rule (section 5.2).

| Key | Document | Default stages | Self-approval | What posts when approved |
|---|---|---|---|---|
| `accounts.journal_voucher` | Manual journal voucher | Journal approver (any one holder of Journal Vouchers > Approve) | No | Journal gets its JV number and posts |
| `accounts.purchase_invoice` | Purchase invoice | 3-way-match variance stage (only if the bill is outside tolerance; holders of Purchase Invoices > Approve 3-way-match variance), then Posting approver | No | Bill posts to the books |
| `accounts.sales_invoice` | Sales invoice | Invoice approver | No | Invoice gets its SI number and posts |
| `accounts.debit_note` | Debit note | Debit note approver | No | Note posts with GST reversal |
| `accounts.credit_note` | Credit note | Credit note approver | No | Note posts with GST reversal |
| `accounts.payment_voucher` | Payment voucher | Finance approver, then Partner (final approval) | No | Voucher posts; see rule BR-FIN-012 for which vouchers wait |
| `accounts.payment_run` | Payment run (proposal) | Finance approver, then Partner (final approval) | No | Run becomes "approved", ready to execute |
| `accounts.bank_guarantee` | Bank guarantee / LC / EMD | Finance approver, then Partner (final approval) | No | Application may go to the bank |
| `accounts.credit_release` | Credit block release | Finance approver; plus Partner when the excess is above Rs 25,00,000 (`PARTNER_THRESHOLD = 2_500_000`) | No | Released block lets the order or dispatch go ahead |
| `accounts.internal_order_reopen` | Reopen a closed internal order | Partner | Yes | Order moves from Closed to In progress |
| `accounts.period_close` | Accounting period close | Period close approver (Period Close > Approve) | Yes | Month is locked |
| `accounts.depreciation_run` | Depreciation run | Depreciation approver (Depreciation > Approve) | Yes | Month's depreciation posts |
| `accounts.year_end_close` | Financial year close | Year-end close approver (Year-end Close > Approve) | Yes | P&L is transferred to Retained Earnings and the year is closed |

Approving the document-type stages needs the stage's `approve` tick (`require_permission` is on). Partners are set only in Company Info > Partners (owner decision, memory note "Partners = top approval").

### 5.2 Segregation of duties (what the code enforces)
| Duty that must be separate | Rule | Enforced in |
|---|---|---|
| Record a journal vs post it | The maker cannot post or approve own journal, also not an admin | `service._ensure_not_maker`, `access.approve_now` |
| Record a vendor bill vs approve its variance, post it, pay it | The bill's maker cannot do any of the three | `service.py` (approve_variance, post, pay), `routes/payments.py` `_check_not_invoice_maker` |
| Pay a vendor vs book the bill | A payment or allocation of an advance against a bill is refused for the person who recorded that bill | `routes/payments.py` (create, pay-invoice, allocate) |
| Record a payment vs approve it | Workflow ON: the recorder cannot approve; Finance approver, then a Partner must. Workflow OFF: no second person (see warning below) | approval type `accounts.payment_voucher` |
| Build a payment run vs approve and execute it | Creator cannot approve; executing a run is refused if the executor recorded any bill in it | `routes/payment_proposals.py`, `services/payment_runs.py` |
| Approve a payment run vs change the bank account | Vendor bank details are copied onto the run lines when it is submitted; execution and the bank file use that copy. If the vendor's bank details change after approval, execution stops and the run must be rebuilt and approved again | `services/payment_runs.py` (`snapshot_bank_details`, `execute_proposal`, `bank_file_rows`) |
| Request a credit release vs grant it | Requester cannot approve; a comment is required | `receivables_access.py` |
| Request a period close vs approve it | Allowed by design for period-end processes: a holder of the process tab's Approve ticks closes at once; anyone else's request waits | `access.submit_process` |
| Vendor bank details | Seeing and changing them is a separate feature grant (`vendors` > `bank_details`) | permission registry |
| Admin | An admin never approves by being admin; only "Reassign approver" | approval engine (decision 2026-11-04) |

**Warning (`verify:`):** with a workflow switched OFF (default), the engine approves a submit at once with the submitter as the acting user. For manual journals (and, by the same maker check in the posting service, bills, invoices and notes) the posting step then refuses because the submitter is the maker, so a second user must click Post. **Payment vouchers are different:** `create_voucher_route` has no such refusal, so with the `accounts.payment_voucher` workflow OFF a vendor payment posts at once with no second person (only the "you recorded the bill" check applies at save). Payment runs likewise are approved at once. Confirm in the live system. Switch the workflows on for all documents above before go-live.

## 6. Owner decisions that shape the module
| Decision | Date | Effect in the code |
|---|---|---|
| Periodic inventory (Tally-style): purchases go to the purchase ledger; month-end closing stock from Store is posted and auto-reversed the next day | 2026-10-06 | `services/inventory.py`; ledger roles `stock_in_hand`, `stock_change`; no posting on Store receipt or issue |
| E-invoice and e-way bill: fields only, no call to the government service | 2026-10-06 (turnover against the Rs 5 crore threshold unconfirmed) | Fields on sales invoices (`irn`, `ack_no`, ack date, `eway_bill_no`, `eway_bill_date`), event `sales_invoice_e_invoice_pending` when issued without an IRN |
| No TDS or TCS: vendors are paid gross | 2026-10-06 | No TDS fields or ledgers in the posting code; the payment-difference reasons are LD, penalty, bank charges, short payment, rounding, cash discount, other |
| Vendors and customers are sub-ledgers under control accounts (Sundry Creditors 2010, Sundry Debtors 1130) | 2026-10-06 | Manual lines on a control account must name the party |
| Money columns `Numeric(18,2)` | 2026-10-06 | See [database dictionary](../../12-reference/database/accounts.md) |
| The role matrix tick decides; Finance Manager flag is not a default approver | 2026-11-14 | `access.py` |
| Budgets are Finance internal orders, linked one-to-one to a project | 2026-10-27 | `services/project_budget.py` |
| Admin is not an approver | 2026-11-04 | Approval engine |

## 7. Data
Reference only (no copied numbers): [Database dictionary: accounts](../../12-reference/database/accounts.md) (57 tables at generation time).

| Topic | Tables | Notes |
|---|---|---|
| Chart of accounts | `account_groups`, `gl_accounts`, `account_determinations`, `gl_balances` | Groups map to Schedule III heads; `gl_balances` is a monthly cache that can be rebuilt from journal lines |
| Journals | `journal_entries`, `journal_entry_lines` | Statuses draft, posted, reversed, cancelled |
| Number series | `accounts_number_series` | Key `<PREFIX>/<FY>`; read under a lock |
| Payables | `vendors`, `vendor_invoices`, `vendor_invoice_lines`, `vendor_documents`, `vendor_catalog_items`, `accounts_party_notes`, `accounts_party_note_lines` | Vendor master is shared with Purchase |
| Receivables | `ar_transactions`, `ar_transaction_lines`, `accounts_collection_notes`, `accounts_dunning_letters`, `accounts_disputes`, `accounts_credit_releases` | |
| Payments | `payment_transactions`, `payment_lines`, `payment_allocations`, `accounts_settlement_adjustments`, `accounts_payment_proposals`, `accounts_payment_proposal_lines` | |
| Bank | `bank_accounts`, `bank_reconciliations`, `accounts_bank_statements`, `accounts_bank_statement_lines`, `accounts_cash_forecast_items`, `accounts_bank_guarantees`, `accounts_bank_guarantee_events` | |
| Assets | `accounts_fixed_assets`, `accounts_depreciation_runs`, `accounts_depreciation_run_lines`, `accounts_asset_retirements`, `accounts_it_asset_blocks`, `accounts_it_block_balances` | |
| FX | `accounts_currencies`, `accounts_exchange_rates`, `accounts_fx_revaluations` | |
| Close | `period_close` | Year close is a journal of type `year_end` plus the FY status |
| Controlling | `internal_orders`, `co_*` tables | |
| Inventory | `inventory_valuations`, `inventory_valuation_lines` | |
| Proof files | `accounts_attachments` | |

### Numbering (voucher series `<PREFIX>/<FY>/<NNNN>`, per type, per financial year, e.g. `JV/2026-27/0001`)
Prefixes from `VOUCHER_TYPES` in `models/journal_entry.py`: JV journal, PV payment, RV receipt, CV contra, PI purchase invoice, SI sales invoice, DN debit note, CN credit note, OB opening balance. Also in the same series mechanism: `PP/<FY>/` payment runs, `BG/<FY>/` guarantees. Credit releases are `CR-<calendar year>-NNNN` (calendar year, not financial year; `services/credit.py`). A draft has a temporary number; the real number is given when it posts. A posting dated outside a defined financial year, inside a closed year, or on or before the year's lock date is refused (`services/fiscal.py`). The financial year list is kept in Company Info, not in Finance.

### Ledger roles (chart of accounts hooks)
The system never posts to a hard-coded account code. It asks for a **role**, and Finance maps each role to a ledger in Masters > Ledger Settings (`account_determinations`; defaults seeded from `LEDGER_ROLES` in `models/settings.py`). Roles include: AP control, AR control, CGST/SGST/IGST input and output, reverse-charge payable, round-off, default purchase and sales, stock in hand, change in inventories, work in progress, retained earnings, depreciation expense and accumulated depreciation, asset disposal gain and loss, customer and supplier advances, payment-difference ledgers (LD, penalty, bank charges, small write-off, discounts), CWIP and asset sale clearing, FX gain and loss (realised and unrealised), bank interest, margin money, EMD deposit, BG commission and invocation loss, employee reimbursement and staff expense heads. Exact list and default codes: `LEDGER_ROLES`.

## 8. Settings (gear icon)
Source: `backend/app/modules/accounts/settings.py`. Editing needs admin or `accounts:settings:edit`.

| Switch | Default | Effect |
|---|---|---|
| Write-off approval limit | Rs 1,000 | A customer receipt whose deductions (LD, penalty, short payment, rounding, other) exceed this waits for approval (Finance approver, then a Partner). Bank charges and smaller deductions post at once. 0 means every receipt with a deduction needs approval |
| Small-difference tolerance | Rs 10 (max 1,000) | A standalone no-cash write-off up to this may be posted with Payments > Edit; above it needs Payments > Approve |
| Expense payment approval limit | 0 | Expense payments above this are submitted for approval; 0 means expense payments post at once. Vendor payments are always submitted (they wait only when the workflow is ON) |
| Credit check at dispatch | On | A Store dispatch to a customer over limit or overdue is blocked until a credit release |
| Overdue grace (days) | 0 | An invoice blocks credit only when overdue by more than this many days |
| Credit release valid for (days) | 7 | How long a released block lets the order or dispatch go ahead |
| Reminder level 1, 2, 3 after (days overdue) | 7, 30, 60 | Dunning levels |
| Minimum overdue to remind | Rs 1,000 | Customers below this get no letter |
| Vendor bill compulsory on purchase invoices | On | Cannot submit or approve without the bill file; opening-balance bills exempt |
| Working compulsory on manual journals | On | Cannot submit or approve without the working or approval note |
| Proof compulsory on payments and receipts | Off | Vouchers above the amount below need a file; contra exempt |
| Payment proof needed above | Rs 0 | Used only when the previous switch is on |
| Quantity tolerance (%) | 2 | Bill line may invoice this much above received and not yet invoiced |
| Price tolerance (%) | 1 | Rate may differ from the PO rate by this much |
| Price tolerance cap (Rs per line) | 500 | A line whose price difference exceeds this is a variance even inside the percentage; 0 means no cap |

The 3-way-match tolerances moved here from Procurement settings on 2026-11-14, so a buyer does not set the slack for checking their own POs.

## 9. Interfaces
- **API:** [API reference: accounts](../../12-reference/api/accounts.md) (281 operations at generation time, prefix `/api/v1/accounts`). Other generated references: [Permissions](../../12-reference/permissions.md), [Approval types](../../12-reference/approval-types.md), [Notification events](../../12-reference/notification-events.md), [Scheduled jobs](../../12-reference/scheduled-jobs.md).
- **Purchase (P2P):** a vendor invoice against a PO needs the PO to have completed its approval and a GRN with accepted quantity (`service.check_three_way_match`). Vendor master is shared with Purchase and Store.
- **Store:** GRN accepted quantity feeds the match; closing stock valuation reads Store balances; a Store dispatch to a customer calls the credit check (`store/routes/material_issues.py`).
- **CRM:** the customer on a sales invoice is a CRM organisation; credit limit and credit days come from there.
- **Sales orders:** invoices can be raised from billing milestones (Sales > Billing Due, feature `bill_from_so`).
- **Projects and R&D:** a Project Management project or an R&D project links to one Finance budget (internal order); spend is read back through `services/project_budget.py`.
- **HR:** approved expense claims post through ledger roles; payment vouchers settle them.
- **Production:** cost estimates read the production BOM; order variance reads work orders.
- **Platform:** financial years and Partners (Company Info), approval workflows (Organization), audit log.
- **Notifications:** see [Workflows, section 3](workflows.md). No Finance job was found in `backend/app/core/jobs.py` (`verify:` how guarantee-expiry and promise-broken events are raised).
- **Documents:** reminder letters are managed Word documents ("Save & Edit in Word", SharePoint folder Finance/Reminder-Letters), PDF secondary.

## 10. Known limits and deferred items
1. Credit check is enforced at dispatch only. The "Sales order confirmation" checkpoint exists in the release request, the screens and the settings text, but no call that enforces it on order confirmation was found (`verify:`; search of `backend/app` outside tests found only the dispatch hook).
2. Dunning level is a counter and letter record; letters are not sent automatically.
3. Payment-run bank file is a CSV with the columns in [io.md](io.md); a bank-specific format is not built.
4. There is no "Block invoices for payment" screen; the API route remains and is used by nobody (comment in `routes/payment_proposals.py`, removed from the matrix 2026-11-03).
5. Month-end closing stock must be created and posted by hand; the month cannot close with a draft valuation.
6. Existing payment runs created before bank-detail locking cannot be executed; they must be cancelled and rebuilt.
7. Bank statement templates are coded (generic, HDFC, SBI, ICICI, Axis, Canara/PNB/BoB); a new bank layout is a code change.

## Open points
- verify: behaviour of submit and post with workflows OFF (section 5.2 warning).
- verify: credit check at sales order confirmation (section 10, item 1).
- verify: GST rate seed (plan said 0, 5, 18, 40 active; 12 and 28 inactive) in the live data.
- verify: scheduled triggers for `guarantee_expiring`, `promise_broken`, `collections_follow_up`.
- verify: `payment_proposal.py`, `payment_runs.py` and `routes/payment_proposals.py` carry uncommitted changes in the working tree at the time of writing (bank-detail snapshot); re-check after commit.
- The wording of the feature hint for Payments > Write-offs in the permission registry mentions TDS, while the code has no TDS reason (owner decision: no TDS).

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference: accounts](../../12-reference/api/accounts.md) · [Database dictionary: accounts](../../12-reference/database/accounts.md) · [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md)
- Superseded: [FINANCE_MODULE_OVERVIEW.md](FINANCE_MODULE_OVERVIEW.md), [FINANCE_STANDARDS_PLAN.md](FINANCE_STANDARDS_PLAN.md)
