---
doc_id: ERP-SRS-FIN-001
title: Finance and Accounting: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Finance and Accounting: requirements

## 1. Introduction
Describes what the Finance module does today, checked against `backend/app/modules/accounts/`. It is not a plan. Terms: see the [glossary](../../00-overview/glossary.md). "Maker" is the person who recorded a document; "checker" is the person who approves or posts it. Routes and permissions: [API reference](../../12-reference/api/accounts.md), [Permissions](../../12-reference/permissions.md). Approval facts: [Approval types](../../12-reference/approval-types.md).

Priority uses Must, Should, Could. Test names are the pytest files in `backend/app/tests/`; the mapping is by file, not by test function (`verify:`).

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-FIN-001 | The system shall keep a chart of accounts as a tree of account groups (mapped to Schedule III heads) and posting ledgers, with account type, posting flag, control-account flag and active status. | Must | Plan 2026-10-06 | `models/account_group.py`, `models/gl_account.py`, `routes/account_setup.py`, `routes/gl_accounts.py` |
| FR-FIN-002 | The system shall post to the system ledgers only through named ledger roles that Finance maps to ledgers in Ledger Settings. | Must | Plan 2026-10-06 | `models/settings.py` (`LEDGER_ROLES`), `services/ledgers.py` |
| FR-FIN-003 | The system shall number every voucher `<PREFIX>/<FY>/<NNNN>` per type per financial year, under a lock so two users never get the same number. | Must | Plan | `services/fiscal.py` `next_number` |
| FR-FIN-004 | The system shall refuse any posting dated outside a defined financial year, inside a closed year, or on or before the year's lock date, with a message that says where to fix it. | Must | Plan | `services/fiscal.py` `assert_postable` |
| FR-FIN-005 | The system shall record opening balances as an Opening Balance voucher and carry closing balances forward to the next period. | Must | Plan | `services/opening.py`, `services/balances.py` |
| FR-FIN-006 | The system shall let a user record a manual journal (adjustment, accrual, correction, depreciation) as a draft with two or more lines, each line either debit or credit, total debit equal to total credit. | Must | Code | `service.create_draft_journal`, `_validate_lines` |
| FR-FIN-007 | The system shall post a draft journal only after approval by a user other than the maker, give it its JV number, and refuse it if its working note is missing while the setting requires one. | Must | Code, settings | `access._journal_decided`, `service.post_draft_journal`, `services/proof.py` |
| FR-FIN-008 | The system shall reverse a posted journal by posting a new mirror entry with a reason, mark the original reversed, and never edit or delete the original. A reversal cannot itself be reversed. | Must | Code | `service.reverse_journal_entry` |
| FR-FIN-009 | The system shall support auto-reversing accruals: a journal with an auto-reverse date posts a mirror entry on that date (later than the posting date). | Should | Code | `service._finalize_posting` |
| FR-FIN-010 | The system shall record a vendor invoice against a PO (3-way match on PO, GRN and bill, per PO line) or directly (services, expenses) or as an opening-balance bill, with HSN or SAC and GST rate per line. | Must | Code | `service.py` (vendor invoices), `services/po_match.py`, `routes/vendor_invoices.py` |
| FR-FIN-011 | The system shall stop a PO-based bill whose PO never completed approval, with nothing accepted on a GRN, or that would take the total invoiced above the approved PO value; no approval can override these. | Must | Code | `service.check_three_way_match` |
| FR-FIN-012 | The system shall hold a bill as a "variance" when quantity or price is outside the tolerances in Finance settings, and require the variance stage before posting. | Must | Code | `service.py`, `access.py` (variance stage), `settings.py` |
| FR-FIN-013 | The system shall refuse a second bill with the same vendor and invoice number. | Must | Code | `service.py` (duplicate check) |
| FR-FIN-014 | The system shall split GST into CGST and SGST for intra-state supplies and IGST for inter-state supplies, using the company and party state, and support reverse charge. | Must | Plan | `services/gst.py`, `models/tax_line.py` |
| FR-FIN-015 | The system shall let Finance record debit notes (purchase return, rate difference) and credit notes (sales return, rate difference) that reverse GST and go through approval. | Must | Plan | `services/notes.py`, `routes/party_notes.py` |
| FR-FIN-016 | The system shall record payment, receipt, expense payment, other receipt and contra vouchers, with bill-wise allocation across many invoices and notes, and keep the unallocated part as an advance. | Must | Code | `services/vouchers.py`, `routes/payments.py` |
| FR-FIN-017 | The system shall submit every vendor payment, a customer receipt whose write-offs exceed the limit and an expense payment above its limit to the approval engine. When the `accounts.payment_voucher` workflow is ON, the voucher waits for a Finance approver, then a Partner. When it is OFF (the default, `WORKFLOWS_ON_BY_DEFAULT = False`), the engine approves at once and the voucher posts immediately, with no second person. | Must | Code | `routes/payments.py` `_needs_approval`, `access.py` |
| FR-FIN-018 | The system shall refuse a payment, or allocation of an advance, against a vendor bill to the person who recorded that bill. | Must | Code | `routes/payments.py` |
| FR-FIN-019 | The system shall record deductions on a receipt or payment (LD, penalty, bank charges, short payment, rounding, cash discount, other) against a bill, and require a credit or debit note when the taxable value changes. | Must | Code | `services/vouchers.py` `_deduction_ledger`, `_NOTE_ONLY_REASONS` |
| FR-FIN-020 | The system shall cancel a posted voucher with a reason, reversing its journal and releasing its allocations; vouchers are never edited. | Must | Code | `services/vouchers.py` |
| FR-FIN-021 | The system shall build a payment run from due, unblocked vendor bills, net open debit notes and supplier advances, apply early-payment discount, let a user exclude a bill with a reason or part-pay it, and send the run for approval. Workflow ON: Finance approver, then Partner. Workflow OFF (default): the stages in `access.py` are skipped and the run is approved at once. | Must | Code | `services/payment_runs.py`, `routes/payment_proposals.py` |
| FR-FIN-022 | The system shall freeze each vendor's bank details on the run when it is submitted, post one payment voucher per vendor on execution, and refuse execution if the vendor's bank details changed after approval. | Must | Code (uncommitted at time of writing) | `services/payment_runs.py` |
| FR-FIN-023 | The system shall produce a bank upload file (CSV) for an executed payment run from the frozen bank details. | Must | Code | `routes/payment_proposals.py` `proposal_bank_file` |
| FR-FIN-024 | The system shall import a bank statement file (CSV or XLSX) through a bank template, auto-match its lines to vouchers by reference, cheque number, or amount and date, allow manual match and booking of unmatched lines (bank charges, interest, direct credits). | Must | Code | `services/bank_statements.py`, `services/bank_statement_formats.py` |
| FR-FIN-025 | The system shall complete a bank reconciliation only when the difference is zero and every statement line is matched or booked, and lock it as the record for that statement date. | Must | Code | `service.py` (reconciliation), `routes/bank_reconciliations.py` |
| FR-FIN-026 | The system shall show receivables and payables by party with open bills, ageing and statements as of a key date, with disputed amounts held out of collections. | Must | Code | `services/outstanding.py`, `services/disputes.py` |
| FR-FIN-027 | The system shall log collection contacts and promises to pay, and run dunning at three levels, raising one reminder letter per customer as a managed Word document. | Should | Code | `services/collections.py`, `receivables_access.py` |
| FR-FIN-028 | The system shall compute customer credit exposure (open invoices + delivered not billed + open orders - unapplied credits) and block a Store dispatch when it is over the credit limit or an invoice is overdue beyond credit days plus grace. | Must | Code | `services/credit.py` |
| FR-FIN-029 | The system shall release a credit block only through an approved credit release valid for a set number of days; a release above Rs 25,00,000 excess also needs a Partner. | Must | Code | `receivables_access.py`, `services/credit.py` |
| FR-FIN-030 | The system shall record sales invoices as drafts, issue them with an SI number after approval, raise them from sales-order billing milestones, and store e-invoice IRN, acknowledgement and e-way bill details without calling any government service. | Must | Owner decision 2026-10-06 | `routes/ar_transactions.py`, `routes/sales_billing.py`, `services/billing.py` |
| FR-FIN-031 | The system shall keep a register of bank guarantees, letters of credit and EMD (issued and received) with approval, issue, extension, margin money, commission, invocation and release, and warn before expiry. | Should | Code | `services/guarantees.py`, `routes/bank_guarantees.py` |
| FR-FIN-032 | The system shall keep a fixed-asset register (straight line or written-down value), capitalise from bill lines or internal orders, run monthly depreciation through approval, retire assets in full or part, and show tax depreciation blocks and deferred tax. | Should | Plan, code | `services/assets.py`, `services/asset_accounting.py`, `services/tax_depreciation.py` |
| FR-FIN-033 | The system shall value closing stock monthly from Store (moving average cost, standard cost as fallback), post it with an automatic reversal on the next day, and refuse period close while a valuation is still a draft. | Must | Owner decision (periodic inventory) | `services/inventory.py`, `service.close_period` |
| FR-FIN-034 | The system shall close an accounting month through approval and lock it; closing is refused while any document dated in the month is unposted, a draft valuation exists, a held payment exists or the month has not ended. | Must | Code | `service.close_period`, `routes/period_close.py` |
| FR-FIN-035 | The system shall close a financial year through approval by transferring the year's profit or loss to Retained Earnings and marking the year closed, and shall reopen it only by reversing that entry with a reason. | Must | Code | `services/closing.py` |
| FR-FIN-036 | The system shall support foreign-currency documents at a stored exchange rate, post realised exchange differences on settlement, and post and auto-reverse month-end revaluation of open foreign bills. | Should | Code | `services/fx.py`, `routes/fx.py` |
| FR-FIN-037 | The system shall keep budgets as internal orders (type, dates, budgeted amount, cost centre) with status open, in progress, completed, closed; actual and committed spend are calculated from postings and open POs, not stored. | Must | Code | `routes/internal_orders.py`, `services/controlling.py` |
| FR-FIN-038 | The system shall let a Project Management or R&D project link to one open Finance budget, and refuse a budget already held by another project. | Must | Owner decision 2026-10-27 | `services/project_budget.py` |
| FR-FIN-039 | The system shall provide trial balance, profit and loss, balance sheet, cash flow, ageing, budget variance, cost-centre and internal-order reports, day book, ledger statement and a monthly pack. | Must | Code | `reports.py`, `routes/reports.py` |
| FR-FIN-040 | The system shall provide GST registers, GSTR-1 and GSTR-3B working figures and a monthly input-credit set-off posting. | Should | Plan | `services/gst_returns.py`, `routes/gst.py` |
| FR-FIN-041 | The system shall provide cost estimates from the production BOM that are released to the item's standard price through approval, with a price history, and plan vs actual cost per work order. | Should | Code | `routes/product_costing.py` |
| FR-FIN-042 | The system shall provide profit centres, planning versions, activity rates, allocation cycles and overhead runs, each run reversible. | Could | Code | `routes/profit_centers.py`, `routes/co_controlling.py` |
| FR-FIN-043 | The system shall show MSME vendor bills nearing or past the 45-day limit and the section 43B(h) disallowance. | Should | Code | `services/msme.py` |
| FR-FIN-044 | The system shall attach supporting files to journals, bills, notes, invoices and vouchers, and make them compulsory by setting. | Should | Code | `routes/attachments.py`, `services/proof.py` |
| FR-FIN-045 | The system shall write every posting, reversal, approval, cancellation, period lock and unlock to the audit log. | Must | Code | `routes/_common.py` `write_audit`, `access._audit` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-FIN-001 | `post_journal_entry()` is the only function that creates a journal entry. | `service.py` |
| BR-FIN-002 | Posted vouchers are never edited or deleted: reverse, cancel or raise a note. Only the narration and remark of a posted journal may be changed, and the change is logged. | `service.py`, `routes/journal_entries.py` |
| BR-FIN-003 | A line carries a debit or a credit, never both and never negative. A posting needs total debit equal to total credit. | `service._validate_lines` |
| BR-FIN-004 | A line can only go to an active posting ledger, never a group ledger. | `service._validate_lines` |
| BR-FIN-005 | A manual line on a control account must name the vendor or customer. | `service._validate_lines` |
| BR-FIN-006 | Document lines (bills, invoices) cannot use a party control account; bank and cash ledgers are moved only by a contra voucher. | `service._validate_doc_ledgers`, `services/vouchers.py` |
| BR-FIN-007 | The maker of a journal, bill, invoice or note cannot approve, post or pay it. This applies to admins too. | `service._ensure_not_maker`, `access.approve_now` |
| BR-FIN-008 | An admin never approves by being admin; the matrix tick decides. | Approval engine, decision 2026-11-04 |
| BR-FIN-009 | No posting into a closed or locked period or financial year. | `service._check_period_open`, `services/fiscal.py` |
| BR-FIN-010 | The money columns are `Numeric(18,2)`; books are in INR. | Database dictionary |
| BR-FIN-011 | A bank or cash account without a linked ledger cannot be used for a payment or collection. | `services/vouchers.py` `_bank` |
| BR-FIN-012 | Vendor payments are always submitted to the approval engine (they wait only when the workflow is ON; when OFF they post at once). A customer receipt waits only when its write-offs (bank charges excluded) are above the Write-off approval limit. An expense payment waits only when above the Expense payment approval limit and that limit is above 0. | `routes/payments.py` `_needs_approval` |
| BR-FIN-013 | A cash account cannot go negative; a bank account may overdraw. | `services/vouchers.py` `_check_cash_available` |
| BR-FIN-014 | A bill's payment cannot exceed what is due; cash plus deductions per invoice cannot exceed what is due. | `routes/payments.py`, `services/vouchers.py` |
| BR-FIN-015 | A bill in a live payment run or held payment is not proposed again. A blocked bill or a blocked or bank-less vendor is excluded from a run. | `services/payment_runs.py` |
| BR-FIN-016 | A payment run pays through a bank account, not cash. | `services/payment_runs.py` |
| BR-FIN-017 | Early-payment discount applies only when the vendor has a discount percent, the bill is unpaid and the run date is on or before the due date. | `services/payment_runs.py` |
| BR-FIN-018 | The bank file is built from the bank details frozen at submit, never from the live vendor master. | `services/payment_runs.py` `bank_file_rows` |
| BR-FIN-019 | A deduction that changes taxable value (rate difference, return, quantity difference) must go through a credit or debit note so GST moves too. | `services/vouchers.py` |
| BR-FIN-020 | A credit block is lifted only by a released credit release for that customer, checkpoint and order (or any order), valid until its end date. A disputed amount never blocks. | `services/credit.py` |
| BR-FIN-021 | Credit exposure = open invoices + delivered not billed + open order value - unapplied receipts, advances and credit notes. Customers without a credit limit have no limit check, but overdue invoices still block. | `services/credit.py` |
| BR-FIN-022 | An IRN is exactly 64 characters; an e-way bill number is 12 digits; e-invoice fields may be added to an issued invoice and never change an amount. | `routes/ar_transactions.py` |
| BR-FIN-023 | A month can be closed only after its last day, with every document dated in it posted or cancelled. | `service.close_period` |
| BR-FIN-024 | A financial year can be closed only when no bill, invoice, note or draft journal dated in it is unposted. | `services/closing.py` |
| BR-FIN-025 | Reopening a period needs a reason and the Period Close Approve tick. Reopening a financial year needs a reason and reverses the year-end entry. | `routes/period_close.py`, `services/closing.py` |
| BR-FIN-026 | A bank reconciliation completes only at zero difference and with every statement line matched or booked. | `service.py`, `services/bank_statements.py` |
| BR-FIN-027 | Auto-match needs the same amount and direction and a voucher dated on or before the line's value date; the amount-and-date pass accepts only a unique voucher within 10 days. | `services/bank_statements.py` |
| BR-FIN-028 | An internal order moves open > in progress > completed > closed; completed may go back to in progress; reopening a closed order needs a reason and a Partner's approval. Only open and in-progress orders accept postings. | `services/controlling.py`, `routes/internal_orders.py` |
| BR-FIN-029 | One budget belongs to at most one project; a budget with spend cannot be unlinked. | `services/project_budget.py` |
| BR-FIN-030 | Realised exchange gain or loss is posted on the party's control ledger at settlement; advances are not revalued. | `services/fx.py` |
| BR-FIN-031 | Manual journals, purchase invoices and expense payments must carry a cost object where the ledger requires it. | `services/controlling.py` `requires_cost_object` |
| BR-FIN-032 | Purchases post to the purchase ledger during the period; nothing posts on Store receipt or issue (periodic inventory). | Owner decision, `services/inventory.py` |
| BR-FIN-033 | Vendors are paid gross; there is no TDS or TCS posting. | Owner decision |
| BR-FIN-034 | Every error message states the real reason and the fix. | Project rule 15 |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-FIN-001 | Security | Every route checks module access and the tab or feature action; masters are unscoped, transactional records are scoped by creator (`access.py`). Deny by default. |
| NFR-FIN-002 | Security | Segregation of duties as in [overview, section 5.2](overview.md); bank details of a vendor are a separate feature grant. |
| NFR-FIN-003 | Audit | Every state change writes an audit log entry with the actor and a plain summary. |
| NFR-FIN-004 | Integrity | Number series and approval decisions are taken under row locks; two simultaneous posts or approvals cannot post a document twice. |
| NFR-FIN-005 | Integrity | Money is stored as `Numeric(18,2)`; a ledger must never drift by paise. |
| NFR-FIN-006 | Integrity | Idempotency-Key is honoured app-wide so a double click does not save twice (project decision 2026-10-28). |
| NFR-FIN-007 | Performance | List endpoints are capped (for example sales invoices 500 rows, payment runs 200 rows); aggregate reports read the monthly balance cache, which can be rebuilt from journal lines. |
| NFR-FIN-008 | Usability | Forms use the FormSheet popup standard; lists load sorted by code or number ascending where a code exists; list filters sit behind one filter button. |
| NFR-FIN-009 | Usability | No SAP words or transaction codes in any user-visible text. |
| NFR-FIN-010 | Documents | Generated documents (reminder letters) are managed Word documents; PDF is secondary. |
| NFR-FIN-011 | Compatibility | Local runs on Python 3.14, production on 3.12: lint with `ruff --select F821 --target-version py312` before a push. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-FIN-007, BR-FIN-007 | A draft journal made by user A | User A clicks Post | The request is refused: "You recorded this ... so you can't approve or post it yourself - another finance user must do that (maker-checker)." |
| FR-FIN-007 | A draft journal and a different user B with Journal Vouchers > Approve | B clicks Post | The journal gets a JV number, shows as posted, the audit log shows B as poster |
| FR-FIN-008 | A posted journal | A user with the reversal feature gives a reason | A new mirror entry posts, the original shows reversed, the reason is on both |
| FR-FIN-004 | A date outside every defined financial year | A voucher is posted | Refused, naming the date and "add it under Company Info > Financial Years" |
| FR-FIN-011 | A PO whose approval is incomplete | A bill is recorded | Refused as a hard stop; no approval can override |
| FR-FIN-012 | A bill with quantity above tolerance | The bill is submitted | It carries a variance; the variance stage must be approved before the Posting approver |
| FR-FIN-017 | A vendor payment, `accounts.payment_voucher` workflow ON | It is saved | It waits for a Finance approver and then a Partner; it posts only after the last approval |
| FR-FIN-017 | The same workflow OFF (default) | It is saved | The engine approves at once and the voucher posts immediately (the bill's maker is still refused at save) |
| FR-FIN-018 | A bill recorded by user A | A tries to pay it | Refused: "You recorded invoice ..., so you can't pay it yourself" |
| FR-FIN-022 | An approved payment run | The vendor's bank account is changed, then the run is executed | Execution is refused and nothing is paid; the message says to cancel and rebuild the run |
| FR-FIN-025 | A reconciliation with a difference | Complete is clicked | Refused: "Cannot complete - reconciliation is off by ..." |
| FR-FIN-028 | A customer over the credit limit, check at dispatch on | A Store dispatch is saved | Blocked with the reason and how to request a release |
| FR-FIN-034 | A pending purchase invoice dated in the month | The month is closed | Refused, naming the invoice number |
| FR-FIN-035 | An open financial year with no unposted documents | Year-end close is approved | One year-end entry moves profit to Retained Earnings and the year shows closed |
| FR-FIN-038 | A budget linked to project X | Another project picks it | Refused: the budget is already linked to project X |

## 6. Traceability
Workflow ids are in [workflows.md](workflows.md). Tests are by file; function-level mapping is `verify:`.

| Requirement | Workflow | Screen / API | Test file |
|---|---|---|---|
| FR-FIN-001 to 005 | WF-FIN-01 | Masters; `/accounts/account-groups`, `/gl-accounts`, `/ledger-settings`, `/opening-balances` | `test_accounts_finance.py` |
| FR-FIN-006 to 009 | WF-FIN-02 | Journals > Journal Vouchers; `/accounts/journal-entries` | `test_accounts_finance.py`, `test_accounts_central_approvals.py` |
| FR-FIN-010 to 014 | WF-FIN-03 | Purchase > Purchase Invoices; `/accounts/vendor-invoices` | `test_accounts_finance.py`, `test_accounts_finance_gates.py` |
| FR-FIN-015 | WF-FIN-03, WF-FIN-05 | Purchase > Debit Notes, Sales > Credit Notes; `/accounts/notes` | `test_accounts_finance.py` |
| FR-FIN-016 to 020 | WF-FIN-04 | Payments; `/accounts/payments` | `test_accounts_finance.py`, `test_accounts_payment_differences.py` |
| FR-FIN-021 to 023 | WF-FIN-04 | Payments > Payment runs; `/accounts/payment-proposals` | `test_accounts_treasury.py` (verify:) |
| FR-FIN-024, 025 | WF-FIN-06 | Bank & Cash > Reconciliation (BRS); `/accounts/bank-reconciliations`, `/bank-statements` | `test_accounts_treasury.py` |
| FR-FIN-026 to 029 | WF-FIN-07 | Outstanding; `/accounts/outstanding`, `/collections`, `/credit`, `/disputes` | `test_accounts_receivables_mgmt.py` |
| FR-FIN-030 | WF-FIN-05 | Sales; `/accounts/ar-transactions`, `/sales-billing` | `test_accounts_finance.py` |
| FR-FIN-031 | WF-FIN-08 | Bank & Cash > Guarantees & EMD; `/accounts/bank-guarantees` | `test_accounts_treasury.py` |
| FR-FIN-032 | WF-FIN-09 | Assets; `/accounts/fixed-assets`, `/asset-accounting` | `test_accounts_asset_fx.py` |
| FR-FIN-033, 034, 035 | WF-FIN-10 | Inventory, Journals > Period Close, Reports > Year-end Close | `test_accounts_finance.py`, `test_accounts_central_approvals.py` |
| FR-FIN-036 | WF-FIN-11 | Currencies & FX; `/accounts/fx` | `test_accounts_asset_fx.py` |
| FR-FIN-037, 038 | WF-FIN-12 | Masters > Internal Orders; `/accounts/internal-orders`; project budget card | `test_accounts_controlling.py` |
| FR-FIN-039, 040 | WF-FIN-13 | Reports, GST | `test_accounts_finance.py` |
| FR-FIN-041, 042 | WF-FIN-14 | Costing & Profitability, Controlling | `test_accounts_controlling.py` |
| FR-FIN-044 | all | Supporting documents section | `test_accounts_attachments.py` |
| NFR-FIN-001, 002 | all | Role editor | `test_accounts_rbac.py` |

## Open points
- verify: test coverage by function; the table above maps by file name.
- verify: Idempotency-Key coverage on Finance posting routes (decision recorded in memory; not checked per route).
- verify: that the minimum of 15 requirements is complete for statutory GST filing; the module gives working figures only, and filing is outside the portal.
- verify: whether bank-detail locking (FR-FIN-022) is committed and deployed; files carry uncommitted changes.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference: accounts](../../12-reference/api/accounts.md) · [Database dictionary: accounts](../../12-reference/database/accounts.md) · [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md)
