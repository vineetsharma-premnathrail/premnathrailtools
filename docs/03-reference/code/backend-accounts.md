# Code reference (backend): accounts

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/accounts/access.py`

Finance & Accounting on the central authorization framework

- `role_event(db: Session, event: str, *, title: str, message: str, entity_type: str, entity_id: int \| None, ac…`: Send a Finance role event; for data-scoped documents a member must be
- `period_entity_id(period: str)`: '2026-10' → 202610 (the period-end processes have no row of their own
- `fy_entity_id(fy_code: str)`: 
- `approval_states(db: Session, entity_type: str, ids)`: Latest approval request per record, for list screens:
- `approval_state(db: Session, entity_type: str, entity_id: int)`: 
- `pending_request(db: Session, entity_type: str, entity_id: int)`: 
- `submit_document(db: Session, key: str, *, entity_id: int, requester: User, title: str, reference: str \| None…`: Start (or restart, after a return / rejection / withdrawal) approval of a document.
- `approve_now(db: Session, key: str, *, entity_id: int, maker_id: int \| None, actor: User, title: str, referen…`: The approver's one click (the old Post / Approve buttons): decide the
- `submit_process(db: Session, key: str, *, entity_id: int, actor: User, title: str, reference: str, context: di…`: Period-end processes (close a month, run depreciation, close a year):
- `cancel_live(db: Session, entity_type: str, entity_id: int, actor: User, reason: str \| None)`: The record itself was discarded / cancelled — close its live approval.
- `pending_response(req: ApprovalRequest, what: str)`: 
- `sync_variance_approval(db: Session, invoice: VendorInvoice, req: ApprovalRequest \| None)`: Once the variance stage of an invoice's approval is approved, record
- _19 private name(s) not listed_

### `app/modules/accounts/approval_mail_lines.py`

Line items shown in the approval email / confirm page of a payment run: who each vendor's money goes to.

- _1 private name(s) not listed_

### `app/modules/accounts/migrations.py`

Data migrations for Finance & Accounting's move onto the central

- `migrate_accounts_submit_cancel_grants(bind)`: Grant accounts submit+cancel to every role and user extra-grant list
- `migrate_finance_flag_stages(bind)`: Re-point the untouched Finance Manager default stages to the Approve
- _2 private name(s) not listed_

### `app/modules/accounts/models/_types.py`

Column types shared by every Accounts model.


### `app/modules/accounts/models/account_group.py`

- class `AccountGroup(Base, TimestampMixin)`: A node in the chart-of-accounts tree (Tally's "group", SAP's account

### `app/modules/accounts/models/ar_transaction.py`

- class `ARTransaction(Base, TimestampMixin)`: A sales (tax) invoice we raise to a customer (CRM Organization).
- class `ARTransactionLine(Base, TimestampMixin, TaxLineMixin)`: 

### `app/modules/accounts/models/asset_accounting.py`

Asset accounting beyond the register itself: retirements (ABAVN scrap /

- class `AssetRetirement(Base, TimestampMixin)`: One retirement of all or part of an asset. The journal (Dr accumulated
- class `ITAssetBlock(Base, TimestampMixin)`: A block of assets under the Income-tax Act (Sec 2(11), Rule 5 /
- class `ITBlockBalance(Base, TimestampMixin)`: Opening tax WDV of a block for a financial year, entered once (from

### `app/modules/accounts/models/attachment.py`

- class `FinanceAttachment(Base, TimestampMixin, SoftDeleteMixin)`: A supporting document (voucher proof) on a Finance document: the

### `app/modules/accounts/models/bank_account.py`

- class `BankAccount(Base, TimestampMixin)`: A company bank or cash account, always linked to its own GL ledger.

### `app/modules/accounts/models/bank_guarantee.py`

- class `BankGuarantee(Base, TimestampMixin)`: 
- class `BankGuaranteeEvent(Base, TimestampMixin)`: History of one instrument: issue, each extension (old -> new expiry),

### `app/modules/accounts/models/bank_reconciliation.py`

- class `BankReconciliation(Base, TimestampMixin)`: A point-in-time comparison of a bank statement against this book's

### `app/modules/accounts/models/bank_statement.py`

- class `BankStatement(Base, TimestampMixin)`: One uploaded statement file for one bank account, read through a coded
- class `BankStatementLine(Base, TimestampMixin)`: One row of a bank statement. debit = money out of our account,
  - `amount(self)`
  - `direction(self)`

### `app/modules/accounts/models/cash_forecast_item.py`

- class `CashForecastItem(Base, TimestampMixin)`: A planned cash flow entered by Finance (salaries, GST, loan EMIs...).

### `app/modules/accounts/models/co_activity.py`

CO activity types and activity prices (SAP KL01 / KP26).

- class `CoActivityRate(Base, TimestampMixin)`: 
  - `rate(self)`

### `app/modules/accounts/models/co_allocation.py`

CO assessment and distribution cycles (SAP KSU5 / KSV5).

- class `CoAllocationCycle(Base, TimestampMixin)`: 
- class `CoAllocationSegment(Base, TimestampMixin)`: 
- class `CoAllocationRun(Base, TimestampMixin)`: 

### `app/modules/accounts/models/co_overhead.py`

CO overhead calculation (SAP KGI2 / KGI4) with a costing sheet.

- class `CoCostingSheetRate(Base, TimestampMixin)`: 
- class `CoOverheadRun(Base, TimestampMixin)`: 
- class `CoOverheadRunLine(Base, TimestampMixin)`: 

### `app/modules/accounts/models/co_planning.py`

CO cost-centre planning (SAP KP06): plan by cost centre x ledger x month,

- class `CoPlanVersion(Base, TimestampMixin)`: 
- class `CoPlanLine(Base, TimestampMixin)`: 

### `app/modules/accounts/models/collections.py`

Receivables management (SAP FSCM): credit management, collections /

- class `AccountsCreditRelease(Base, TimestampMixin)`: 
- class `AccountsCollectionNote(Base, TimestampMixin)`: 
- class `AccountsDunningLetter(Base, TimestampMixin)`: 
- class `AccountsDispute(Base, TimestampMixin)`: 

### `app/modules/accounts/models/fixed_asset.py`

- class `FixedAsset(Base, TimestampMixin)`: Fixed-asset register entry. The purchase itself is booked through a
- class `DepreciationRun(Base, TimestampMixin)`: One month's depreciation across every active asset. At most one
- class `DepreciationRunLine(Base, TimestampMixin)`: 

### `app/modules/accounts/models/fx.py`

Foreign currency: currency master, exchange rates by date, and the

- class `Currency(Base, TimestampMixin)`: 
- class `ExchangeRate(Base, TimestampMixin)`: 1 unit of `currency` = `rate` INR, from `rate_date` until the next
- class `FxRevaluation(Base, TimestampMixin)`: One month-end revaluation (F.05). Its journal is posted on the last

### `app/modules/accounts/models/gl_account.py`

- class `GLAccount(Base, TimestampMixin)`: A ledger in the chart of accounts — the only thing a journal line can

### `app/modules/accounts/models/gl_balance.py`

- class `GLBalance(Base, TimestampMixin)`: One row per (gl_account, accounting_period) — kept current by

### `app/modules/accounts/models/internal_order.py`

- class `InternalOrder(Base, TimestampMixin)`: A budgeted, time-bound spend tracker (capital project, maintenance

### `app/modules/accounts/models/inventory_valuation.py`

- class `InventoryValuation(Base, TimestampMixin)`: Periodic inventory: the closing-stock figure for one period end.
- class `InventoryValuationLine(Base, TimestampMixin)`: 

### `app/modules/accounts/models/journal_entry.py`

- class `JournalEntry(Base, TimestampMixin)`: The only unit of double-entry posting in this module. Every later
- class `JournalEntryLine(Base, TimestampMixin)`: 

### `app/modules/accounts/models/party_note.py`

- class `PartyNote(Base, TimestampMixin)`: A debit note (vendor side) or credit note (customer side). Posts the
- class `PartyNoteLine(Base, TimestampMixin, TaxLineMixin)`: 

### `app/modules/accounts/models/payment_proposal.py`

- class `PaymentProposal(Base, TimestampMixin)`: SAP F110-style payment run: the vendor bills due by `pay_by_date`,
- class `PaymentProposalLine(Base, TimestampMixin)`: One due vendor bill in a run. amount = cash to pay; discount_amount =

### `app/modules/accounts/models/payment_transaction.py`

- class `PaymentTransaction(Base, TimestampMixin)`: A payment / receipt / contra voucher — every movement of money through
- class `PaymentLine(Base, TimestampMixin)`: Ledger split for expense payments and other receipts.
- class `PaymentAllocation(Base, TimestampMixin)`: Bill-wise settlement: `amount` of a source (a payment/receipt voucher,

### `app/modules/accounts/models/period_close.py`

- class `PeriodClose(Base, TimestampMixin)`: One row per accounting period that's ever been closed — a period

### `app/modules/accounts/models/settings.py`

- class `AccountDetermination(Base, TimestampMixin)`: Which ledger the system uses for one LEDGER_ROLES role. One row per
- class `NumberSeries(Base, TimestampMixin)`: Last number issued per series key ("JV/2026-27", "SI/2026-27", ...).
- class `GSTRate(Base, TimestampMixin)`: GST rate master. The total rate is stored; intra-state supplies split

### `app/modules/accounts/models/settlement_adjustment.py`

- class `SettlementAdjustment(Base, TimestampMixin)`: A deduction or write-off that settles part of one invoice without cash.

### `app/modules/accounts/models/tax_line.py`

- class `TaxLineMixin()`: Columns every GST document line carries — purchase invoice, sales

### `app/modules/accounts/models/vendor.py`

- class `Vendor(Base, TimestampMixin)`: Vendor master, owned by Accounts. Not an extension of an existing
- _5 private name(s) not listed_

### `app/modules/accounts/models/vendor_catalog_item.py`

- class `VendorCatalogItem(Base, TimestampMixin)`: One item a vendor sells, at what price, with its size / technical

### `app/modules/accounts/models/vendor_document.py`

- class `VendorDocument(Base, TimestampMixin)`: A file kept on a vendor (catalog PDF, GST certificate, …), stored in

### `app/modules/accounts/models/vendor_invoice.py`

- class `VendorInvoice(Base, TimestampMixin)`: A purchase invoice (vendor bill). PO invoices are matched 3-way (PO
- class `VendorInvoiceLine(Base, TimestampMixin, TaxLineMixin)`: 

### `app/modules/accounts/receivables_access.py`

Central-engine wiring for receivables management (credit release) and

- `letter_or_404(db: Session, letter_id: int)`: 
- _3 private name(s) not listed_

### `app/modules/accounts/reports.py`

Read-only financial statements. Nothing here writes to the database.

- `get_trial_balance(db: Session, *, from_date: date \| None=None, to_date: date \| None=None, period: str \| No…`: 
- `get_gl_ledger(db: Session, *, gl_account_id: int, from_date: date \| None=None, to_date: date \| None=None)`: 
- `get_day_book(db: Session, *, from_date: date, to_date: date, voucher_type: str \| None=None, user=None)`: A voucher listing, so the viewer's data scope applies (`user`); its
- `get_profit_and_loss(db: Session, *, from_date: date \| None=None, to_date: date \| None=None, period: str \| …`: 
- `get_balance_sheet(db: Session, *, as_of: date \| None=None, period: str \| None=None)`: Cumulative balances to `as_of`. Income/expense ledgers not yet closed
- `get_cash_flow(db: Session, *, from_date: date \| None=None, to_date: date \| None=None)`: Derived entirely from movements in Balance Sheet heads, so it always
- `get_ap_aging(db: Session, as_of: date \| None=None)`: 
- `get_ar_aging(db: Session, as_of: date \| None=None)`: 
- `get_variance_analysis(db: Session, *, from_date: date \| None=None, to_date: date \| None=None)`: Budget vs actual. A cost centre's annual budget is pro-rated to the
- `get_monthly_report_pack(db: Session, *, period: str)`: 
- _8 private name(s) not listed_

### `app/modules/accounts/role_events_b.py`

Finance part B role events (core/events/accounts_b.py): one helper the

- `fire(db: Session, event: str, *, title: str, message: str, entity_type: str \| None, entity_id: int \| None, …`: Send a Finance (part B) role event. When `record` is data-scoped, a
- `step_approvers(req)`: Everyone the approval engine already told directly.

### `app/modules/accounts/routes/_common.py`

Small helpers shared by the Accounts routers.

- `write_audit(db: Session, entity_type: str, entity_id: int \| None, action: str, user: User, summary: str \| N…`: 
- `who(user: User)`: 
- `service_errors(db: Session)`: Maps service exceptions to HTTP: ValueError -> 400 (the message is the
- `user_names(db: Session, ids)`: 
- `gl_labels(db: Session, ids)`: 
- `parse_date(value: str \| None, name: str)`: 
- `tax_lines_response(db: Session, lines)`: 
- `require_any_accounts_tab(*tabs: str)`: Dependency: lets through a user who can view ANY of these Finance tabs —

### `app/modules/accounts/routes/account_setup.py`

Company & financial-year view, chart-of-accounts groups, ledger

- `async get_setup(db: Session=Depends(get_db), _user: User=Depends(require_app_access('accounts')))`: 
- `async list_account_groups(db: Session=Depends(get_db), _user: User=Depends(require_app_access('accounts')))`: 
- `async create_account_group(payload: AccountGroupCreate, db: Session=Depends(get_db), user: User=Depends(requi…`: A sub-group always inherits its parent's nature (asset/liability/...);
- `async update_account_group(group_id: int, payload: AccountGroupUpdate, db: Session=Depends(get_db), user: Use…`: 
- `async delete_account_group(group_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access(…`: 
- `async get_ledger_settings(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'le…`: 
- `async update_ledger_setting(payload: LedgerSettingUpdate, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async list_gst_rates(db: Session=Depends(get_db), _user: User=Depends(require_app_access('accounts')))`: 
- `async create_gst_rate(payload: GSTRateCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_act…`: 
- `async update_gst_rate(rate_id: int, payload: GSTRateUpdate, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async post_opening_balances_route(payload: OpeningBalancesCreate, db: Session=Depends(get_db), user: User=Dep…`: 
- `async rebuild_balances_route(db: Session=Depends(get_db), user: User=Depends(require_app_access('accounts')))`: Recomputes the monthly balance cache from journal lines. Admin only;
- _2 private name(s) not listed_

### `app/modules/accounts/routes/ar_transactions.py`

- `async list_ar_transactions(status: str \| None=Query(None), collection_status: str \| None=Query(None), custo…`: 
- `async get_ar_transaction(ar_transaction_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_…`: 
- `async ar_transaction_settlements(ar_transaction_id: int, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async create_ar_transaction_route(payload: ARTransactionCreate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async submit_ar_transaction_route(ar_transaction_id: int, background_tasks: BackgroundTasks, db: Session=Depe…`: Send a draft sales invoice to its approvers (Organization › Approval
- `async post_ar_transaction_route(ar_transaction_id: int, db: Session=Depends(get_db), user: User=Depends(requi…`: The approver's one click: approves the invoice's current approval stage
- `async cancel_ar_transaction_route(ar_transaction_id: int, payload: ARTransactionCancelPayload, db: Session=De…`: 
- `async update_e_invoice_route(ar_transaction_id: int, payload: ARTransactionEInvoicePayload, db: Session=Depen…`: IRN / e-way bill details are only known after generating them on the
- `async collect_ar_transaction_route(ar_transaction_id: int, payload: CollectionCreate, db: Session=Depends(get…`: 
- _5 private name(s) not listed_

### `app/modules/accounts/routes/asset_accounting.py`

Asset accounting: capitalisation from purchase invoices and capital

- `async capitalisation_queue_route(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('acc…`: 
- `async capitalise_invoice_line_route(payload: AssetFromInvoiceLineCreate, db: Session=Depends(get_db), user: U…`: 
- `async capitalise_order_route(payload: AssetFromOrderCreate, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async reconciliation_route(as_of: date \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(…`: 
- `async list_retirements(fixed_asset_id: int \| None=Query(None), db: Session=Depends(get_db), _user: User=Depe…`: 
- `async retire_route(asset_id: int, payload: AssetRetirementCreate, db: Session=Depends(get_db), user: User=Dep…`: 
- `async set_tax_block_route(asset_id: int, payload: AssetTaxBlockPayload, db: Session=Depends(get_db), user: Us…`: 
- `async list_blocks(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'tax_deprec…`: 
- `async create_block(payload: ITAssetBlockCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_a…`: 
- `async update_block(block_id: int, payload: ITAssetBlockUpdate, db: Session=Depends(get_db), user: User=Depend…`: 
- `async set_block_opening(block_id: int, payload: ITBlockOpeningPayload, db: Session=Depends(get_db), user: Use…`: 
- `async it_schedule_route(fy: str=Query(...), db: Session=Depends(get_db), _user: User=Depends(require_tab_acce…`: 
- `async deferred_tax_route(fy: str=Query(...), tax_rate_pct: float \| None=Query(None), db: Session=Depends(get…`: 
- _4 private name(s) not listed_

### `app/modules/accounts/routes/attachments.py`

Finance › supporting documents (voucher proof) on purchase invoices, debit /

- `async list_attachments(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async attachment_counts(entity_type: str, ids: str=Query('', description='Comma-separated document ids'), db:…`: {document id: number of files} for the 📎 marker on a list.
- `async upload_attachments(entity_type: str=Form(...), entity_id: int=Form(...), doc_type: str=Form('other'), f…`: 
- `async stage_payment_attachments(doc_type: str=Form('other'), files: list[UploadFile]=File(...), db: Session=D…`: Upload proof for a payment voucher before it is saved (a voucher posts
- `async get_attachment_content(attachment_id: int, db: Session=Depends(get_db), user: User=Depends(require_any_…`: 
- `async delete_attachment(attachment_id: int, db: Session=Depends(get_db), user: User=Depends(require_any_accou…`: 
- _7 private name(s) not listed_

### `app/modules/accounts/routes/bank_accounts.py`

- `async list_bank_accounts(status: str \| None=Query(None), account_kind: str \| None=Query(None), db: Session=…`: 
- `async create_bank_account(payload: BankAccountCreate, db: Session=Depends(get_db), _user: User=Depends(requir…`: 
- `async update_bank_account(bank_account_id: int, payload: BankAccountUpdate, db: Session=Depends(get_db), _use…`: 
- `async delete_bank_account(bank_account_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_a…`: 
- _2 private name(s) not listed_

### `app/modules/accounts/routes/bank_guarantees.py`

Bank guarantee / LC / EMD / security deposit register (Finance > Bank &

- `async meta(_user: User=Depends(require_tab_access('accounts', TAB)))`: 
- `async list_guarantees(status: str \| None=Query(None), direction: str \| None=Query(None), open_only: bool=Qu…`: 
- `async get_guarantee(bg_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('accounts'…`: 
- `async create_guarantee(payload: BankGuaranteeCreate, db: Session=Depends(get_db), user: User=Depends(require_…`: 
- `async update_guarantee(bg_id: int, payload: BankGuaranteeUpdate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async submit_guarantee(bg_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: User…`: 
- `async issue(bg_id: int, p: BankGuaranteeIssuePayload, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async place_margin(bg_id: int, p: BankGuaranteeMoneyPayload, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async book_commission(bg_id: int, p: BankGuaranteeMoneyPayload, db: Session=Depends(get_db), user: User=Depen…`: 
- `async extend(bg_id: int, p: BankGuaranteeExtendPayload, db: Session=Depends(get_db), user: User=Depends(requi…`: 
- `async release(bg_id: int, p: BankGuaranteeReleasePayload, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async invoke(bg_id: int, p: BankGuaranteeInvokePayload, background_tasks: BackgroundTasks, db: Session=Depend…`: 
- `async cancel(bg_id: int, p: BankGuaranteeCancelPayload, db: Session=Depends(get_db), user: User=Depends(requi…`: 
- `async upload_document(bg_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends…`: 
- `async download_document(bg_id: int, download: bool=Query(False), db: Session=Depends(get_db), user: User=Depe…`: 
- _4 private name(s) not listed_

### `app/modules/accounts/routes/bank_reconciliations.py`

- `async list_bank_reconciliations(bank_account_id: int \| None=Query(None), db: Session=Depends(get_db), user: …`: 
- `async get_bank_reconciliation(bank_reconciliation_id: int, db: Session=Depends(get_db), user: User=Depends(re…`: 
- `async list_unreconciled_payments(bank_reconciliation_id: int, db: Session=Depends(get_db), user: User=Depends…`: 
- `async create_bank_reconciliation_route(payload: BankReconciliationCreate, db: Session=Depends(get_db), user: …`: 
- `async reconcile_payments_route(bank_reconciliation_id: int, payload: ReconcilePaymentsPayload, db: Session=De…`: 
- `async complete_bank_reconciliation_route(bank_reconciliation_id: int, db: Session=Depends(get_db), user: User…`: 
- _3 private name(s) not listed_

### `app/modules/accounts/routes/bank_statements.py`

Electronic bank statement import & matching (FF67 / FEBAN) — rides on the

- `async list_formats(_user: User=Depends(require_tab_access('accounts', 'reconciliation')))`: 
- `async statement_lines(recon_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('…`: 
- `async import_statement(bank_reconciliation_id: int=Form(...), statement_format: str=Form(...), auto_match: bo…`: 
- `async run_auto_match(recon_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('accou…`: 
- `async line_candidates(line_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('accou…`: 
- `async match_line(line_id: int, payload: BankStatementLineMatchPayload, db: Session=Depends(get_db), user: Use…`: 
- `async unmatch_line(line_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('accounts…`: 
- `async book_line(line_id: int, payload: BankStatementLineBookPayload, db: Session=Depends(get_db), user: User=…`: 
- `async delete_statement(statement_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_act…`: 
- _4 private name(s) not listed_

### `app/modules/accounts/routes/cash_position.py`

Cash position & liquidity forecast (FF7A / FF7B) and the planned cash

- `async cash_position(weeks: int=Query(13, ge=1, le=52), db: Session=Depends(get_db), _user: User=Depends(requi…`: 
- `async categories(_user: User=Depends(require_tab_access('accounts', 'liquidity')))`: 
- `async list_items(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'liquidity')…`: 
- `async create_item(payload: CashForecastItemCreate, db: Session=Depends(get_db), user: User=Depends(require_ta…`: 
- `async update_item(item_id: int, payload: CashForecastItemUpdate, db: Session=Depends(get_db), _user: User=Dep…`: 
- `async delete_item(item_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('accounts…`: 
- _2 private name(s) not listed_

### `app/modules/accounts/routes/co_controlling.py`

Finance › Controlling — KP06 cost-centre planning + plan vs actual,

- `async list_plan_versions(financial_year: str \| None=Query(None), db: Session=Depends(get_db), _user: User=De…`: 
- `async create_plan_version(payload: CoPlanVersionCreate, db: Session=Depends(get_db), user: User=Depends(requi…`: 
- `async update_plan_version(version_id: int, payload: CoPlanVersionUpdate, db: Session=Depends(get_db), user: U…`: 
- `async delete_plan_version(version_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action…`: 
- `async lock_plan_version(version_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('…`: 
- `async unlock_plan_version(version_id: int, payload: CoReasonPayload, db: Session=Depends(get_db), user: User=…`: 
- `async get_plan_grid(version_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('acc…`: 
- `async save_plan_grid(version_id: int, payload: CoPlanGridPayload, db: Session=Depends(get_db), user: User=Dep…`: 
- `async export_plan(version_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('accou…`: 
- `async import_plan(version_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depend…`: 
- `async plan_vs_actual(version_id: int \| None=Query(None), financial_year: str \| None=Query(None), from_perio…`: 
- `async activity_types(_user: User=Depends(require_tab_access('accounts', 'activity_rates')))`: 
- `async list_activity_rates(financial_year: str \| None=Query(None), workstation_id: int \| None=Query(None), c…`: 
- `async create_activity_rate(payload: CoActivityRatePayload, db: Session=Depends(get_db), user: User=Depends(re…`: 
- `async update_activity_rate(rate_id: int, payload: CoActivityRatePayload, db: Session=Depends(get_db), user: U…`: 
- `async delete_activity_rate(rate_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('…`: 
- `async allocation_meta(_user: User=Depends(require_tab_access('accounts', 'allocations')))`: 
- `async list_cycles(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'allocation…`: 
- `async create_cycle(payload: CoAllocationCyclePayload, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async update_cycle(cycle_id: int, payload: CoAllocationCyclePayload, db: Session=Depends(get_db), user: User=…`: 
- `async delete_cycle(cycle_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('account…`: 
- `async run_cycle(cycle_id: int, payload: CoRunPayload, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async list_runs(cycle_id: int \| None=Query(None), period: str \| None=Query(None), db: Session=Depends(get_d…`: 
- `async reverse_run(run_id: int, payload: CoReasonPayload, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async list_costing_sheet(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'ove…`: 
- `async create_costing_sheet_rate(payload: CoCostingSheetRatePayload, db: Session=Depends(get_db), user: User=D…`: 
- `async update_costing_sheet_rate(rate_id: int, payload: CoCostingSheetRatePayload, db: Session=Depends(get_db)…`: 
- `async delete_costing_sheet_rate(rate_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_act…`: 
- `async run_overhead(payload: CoRunPayload, db: Session=Depends(get_db), user: User=Depends(require_tab_access(…`: 
- `async list_overhead_runs(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'ove…`: 
- `async get_overhead_run(run_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('acco…`: 
- `async reverse_overhead_run(run_id: int, payload: CoReasonPayload, db: Session=Depends(get_db), user: User=Dep…`: 

### `app/modules/accounts/routes/controlling.py`

Controlling reports — KSB1 cost-centre line items, cost centre x ledger

- `async cost_center_actuals_route(from_date: date \| None=Query(None), to_date: date \| None=Query(None), cost_…`: 
- `async cost_center_line_items_route(cost_center_id: int=Query(...), from_date: date \| None=Query(None), to_da…`: 
- `async internal_orders_overview_route(to_date: date \| None=Query(None), status: str \| None=Query(None), db: …`: 
- `async internal_order_report_route(internal_order_id: int, from_date: date \| None=Query(None), to_date: date …`: 

### `app/modules/accounts/routes/fixed_assets.py`

- `async list_assets(status: str \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(require_t…`: 
- `async create_asset_route(payload: FixedAssetCreate, db: Session=Depends(get_db), user: User=Depends(require_t…`: 
- `async update_asset_route(asset_id: int, payload: FixedAssetUpdate, db: Session=Depends(get_db), user: User=De…`: 
- `async delete_asset_route(asset_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('a…`: 
- `async dispose_asset_route(asset_id: int, payload: FixedAssetDisposePayload, db: Session=Depends(get_db), user…`: 
- `async depreciation_preview_route(period: str=Query(...), db: Session=Depends(get_db), _user: User=Depends(req…`: 
- `async list_runs(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'depreciation…`: 
- `async run_depreciation_route(payload: DepreciationRunCreate, background_tasks: BackgroundTasks, db: Session=D…`: Running depreciation goes through the approval engine ('Depreciation
- `async reverse_run_route(run_id: int, payload: DepreciationRunReversePayload, db: Session=Depends(get_db), use…`: 
- _2 private name(s) not listed_

### `app/modules/accounts/routes/fx.py`

Currencies, exchange rates by date (OB08) and the month-end revaluation

- `async list_currencies(db: Session=Depends(get_db), _user: User=Depends(require_any_accounts_tab('currencies',…`: 
- `async create_currency(payload: CurrencyCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_ac…`: 
- `async update_currency(currency_id: int, payload: CurrencyUpdate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async list_rates(currency: str \| None=Query(None), from_date: date \| None=Query(None), to_date: date \| Non…`: 
- `async set_rate_route(payload: ExchangeRateCreate, db: Session=Depends(get_db), user: User=Depends(require_fea…`: 
- `async rate_lookup(currency: str=Query(...), on: date=Query(...), rate_type: str=Query('bank'), db: Session=De…`: The rate in force on a date — the documents' 'fetch rate' helper.
- `async revaluation_preview_route(period: str=Query(...), db: Session=Depends(get_db), _user: User=Depends(requ…`: 
- `async list_revaluations(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('accounts', '…`: 
- `async run_revaluation_route(payload: FxRevaluationCreate, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async cancel_revaluation_route(revaluation_id: int, payload: FxRevaluationCancelPayload, db: Session=Depends(…`: 
- _2 private name(s) not listed_

### `app/modules/accounts/routes/gl_accounts.py`

- `async list_gl_accounts(account_type: str \| None=Query(None), status: str \| None=Query(None), search: str \|…`: 
- `async get_gl_account_balance(gl_account_id: int, period: str \| None=Query(None, description='YYYY-MM, defaul…`: 
- `async create_gl_account(payload: GLAccountCreate, db: Session=Depends(get_db), _user: User=Depends(require_ta…`: 
- `async update_gl_account(gl_account_id: int, payload: GLAccountUpdate, db: Session=Depends(get_db), _user: Use…`: 
- `async delete_gl_account(gl_account_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_acces…`: 
- _4 private name(s) not listed_

### `app/modules/accounts/routes/gst.py`

- `async gst_register_route(kind: str=Query('sales', description='sales \| purchase'), from_date: date=Query(...…`: 
- `async gstr1_route(period: str \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(require_f…`: 
- `async gstr3b_route(period: str \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(require_…`: 
- `async setoff_preview_route(period: str \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(…`: 
- `async setoff_post_route(period: str=Query(...), db: Session=Depends(get_db), user: User=Depends(require_featu…`: 
- _1 private name(s) not listed_

### `app/modules/accounts/routes/internal_orders.py`

- `async list_internal_orders(status: str \| None=Query(None), cost_center_id: int \| None=Query(None), db: Sess…`: 
- `async create_internal_order(payload: InternalOrderCreate, db: Session=Depends(get_db), _user: User=Depends(re…`: 
- `async update_internal_order(internal_order_id: int, payload: InternalOrderUpdate, db: Session=Depends(get_db)…`: 
- `async delete_internal_order(internal_order_id: int, db: Session=Depends(get_db), user: User=Depends(require_t…`: 
- `async change_internal_order_status(internal_order_id: int, payload: InternalOrderStatusPayload, db: Session=D…`: open → in_progress → completed → closed; completed → in_progress
- _3 private name(s) not listed_

### `app/modules/accounts/routes/inventory_accounting.py`

- `async stock_value_route(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'inve…`: 
- `async impact_route(from_date: date \| None=Query(None), to_date: date \| None=Query(None), db: Session=Depend…`: 
- `async list_valuations(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('accounts', 'in…`: 
- `async get_valuation(valuation_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_actio…`: 
- `async create_valuation_route(payload: InventoryValuationCreate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async update_valuation_line_route(line_id: int, payload: InventoryValuationLineUpdate, db: Session=Depends(ge…`: 
- `async post_valuation_route(valuation_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db),…`: 
- `async cancel_valuation_route(valuation_id: int, payload: InventoryValuationCancelPayload, db: Session=Depends…`: 

### `app/modules/accounts/routes/journal_entries.py`

- `async list_journal_entries(accounting_period: str \| None=Query(None), status: str \| None=Query(None), vouch…`: 
- `async get_journal_entry_by_number(entry_number: str=Query(..., min_length=1), db: Session=Depends(get_db), us…`: FB03 lookup: open a voucher by its number (e.g. JV/2026-27/0001).
- `async get_journal_entry(journal_entry_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_ac…`: 
- `async get_journal_entry_history(journal_entry_id: int, db: Session=Depends(get_db), user: User=Depends(requir…`: 
- `async change_journal_entry_details(journal_entry_id: int, payload: JournalEntryDetailsPayload, db: Session=De…`: FB02: change the permitted fields of a posted voucher — the narration
- `async create_journal_entry(payload: JournalEntryCreate, db: Session=Depends(get_db), user: User=Depends(requi…`: Records a manual journal as a draft. A different finance user posts it
- `async submit_journal_entry_route(journal_entry_id: int, background_tasks: BackgroundTasks, db: Session=Depend…`: Send a draft journal to its approvers (Organization › Approval Workflows,
- `async post_journal_entry_route(journal_entry_id: int, db: Session=Depends(get_db), user: User=Depends(require…`: The approver's one click: approves the journal's pending approval (or
- `async discard_journal_entry_route(journal_entry_id: int, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async reverse_journal_entry_route(journal_entry_id: int, payload: JournalEntryReversePayload, background_task…`: 
- _6 private name(s) not listed_

### `app/modules/accounts/routes/liquidity_forecast.py`

- `async liquidity_forecast_route(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts'…`: 

### `app/modules/accounts/routes/msme.py`

MSME supplier dues: 45-day payment-limit alerts on open bills and the

- `async msme_alerts(as_of: date \| None=Query(None), warn_days: int=Query(7, ge=0, le=45), db: Session=Depends(…`: 
- `async msme_43bh(fy_start_year: int \| None=Query(None, description='e.g. 2025 for FY 2025-26'), db: Session=D…`: 

### `app/modules/accounts/routes/outstanding.py`

- `async party_outstanding_route(party_type: str=Query(...), as_of: date \| None=Query(None), db: Session=Depend…`: as_of = key date (S_ALR_87012078/87012168): what was open on that date.
- `async open_bills_route(party_type: str=Query(...), party_id: int \| None=Query(None), as_of: date \| None=Que…`: 
- `async party_statement_route(party_type: str=Query(...), party_id: int=Query(...), from_date: date \| None=Que…`: 
- _1 private name(s) not listed_

### `app/modules/accounts/routes/party_notes.py`

- `async list_notes(note_type: str \| None=Query(None), status: str \| None=Query(None), vendor_id: int \| None=…`: 
- `async get_note(note_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('accounts')))`: 
- `async create_note(payload: PartyNoteCreate, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: 
- `async submit_note(note_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('accounts'…`: Send a draft debit/credit note to its approvers (Organization › Approval
- `async post_note(note_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('accounts')))`: The approver's one click: approves the note's current approval stage
- `async cancel_note(note_id: int, payload: PartyNoteCancelPayload, db: Session=Depends(get_db), user: User=Depe…`: 
- _6 private name(s) not listed_

### `app/modules/accounts/routes/payment_proposals.py`

F110-style payment runs (Finance > Payments > Payment runs) and the

- `async list_proposals(status: str \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(requir…`: 
- `async create_proposal(payload: PaymentProposalCreate, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async get_proposal(proposal_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('acc…`: 
- `async update_proposal_line(proposal_id: int, line_id: int, payload: PaymentProposalLineUpdatePayload, db: Ses…`: 
- `async submit_proposal(proposal_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user:…`: 
- `async approve_proposal(proposal_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('…`: 
- `async execute_proposal(proposal_id: int, payload: PaymentProposalExecutePayload, background_tasks: Background…`: 
- `async cancel_proposal(proposal_id: int, payload: PaymentProposalCancelPayload, db: Session=Depends(get_db), u…`: 
- `async proposal_bank_file(proposal_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_ac…`: 
- `async set_payment_block(invoice_id: int, payload: PaymentBlockPayload, db: Session=Depends(get_db), user: Use…`: 
- _3 private name(s) not listed_

### `app/modules/accounts/routes/payments.py`

- `async list_payments(payment_type: str \| None=Query(None), vendor_id: int \| None=Query(None), customer_id: i…`: 
- `async list_open_items(party_type: str=Query(..., description='vendor \| customer'), party_id: int=Query(...),…`: What can be settled for a party: open invoices, and advances / notes /
- `async list_open_advances(party_type: str \| None=Query(None, description='vendor \| customer'), sales_order_i…`: Down payments not yet adjusted against an invoice (per SO / PO).
- `async deduction_reasons(_user: User=Depends(require_tab_access('accounts', 'payments')))`: 
- `async list_write_offs(target_type: str \| None=Query(None), target_id: int \| None=Query(None), db: Session=D…`: 
- `async write_off_route(payload: WriteOffCreate, db: Session=Depends(get_db), user: User=Depends(require_featur…`: Clear what is left on one bill without cash (residual paise, an
- `async cancel_write_off_route(adjustment_id: int, payload: VoucherCancelPayload, db: Session=Depends(get_db), …`: 
- `async get_payment(payment_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('accoun…`: 
- `async create_voucher_route(payload: VoucherCreate, db: Session=Depends(get_db), user: User=Depends(require_ta…`: Vendor payments must not be made by the same person who booked the
- `async pay_invoice_route(payload: PaymentCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_a…`: Pay one vendor bill — recorded and sent for payment approval.
- `async allocate_route(payload: AllocateCreate, db: Session=Depends(get_db), user: User=Depends(require_feature…`: 
- `async remove_allocation_route(allocation_id: int, db: Session=Depends(get_db), user: User=Depends(require_fea…`: 
- `async cancel_voucher_route(payment_id: int, payload: VoucherCancelPayload, db: Session=Depends(get_db), user:…`: 
- _9 private name(s) not listed_

### `app/modules/accounts/routes/period_close.py`

- `async list_period_closes(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'per…`: 
- `async close_period_route(period: str, payload: ClosePeriodPayload, background_tasks: BackgroundTasks, db: Ses…`: Closing a month goes through the approval engine ('Accounting period
- `async reopen_period_route(period: str, payload: ReopenPeriodPayload, db: Session=Depends(get_db), user: User=…`: 
- _2 private name(s) not listed_

### `app/modules/accounts/routes/product_costing.py`

Product costing — CK11N run / CK13N display / CK24 mark & release, the

- `require_costing_view(user: User=Depends(get_current_user))`: 
- `require_order_variance_view(user: User=Depends(require_costing_view))`: 
- `require_price_history_view(user: User=Depends(require_costing_view))`: 
- class `CostEstimateRunPayload(BaseModel)`: 
- class `CostEstimateReleasePayload(BaseModel)`: 
- class `CostEstimateCancelPayload(BaseModel)`: 
- `async list_estimates(item_id: int \| None=Query(None), status: str \| None=Query(None), search: str \| None=Q…`: 
- `async costable_items(db: Session=Depends(get_db), _user: User=Depends(require_costing_view))`: Items with a draft or active production BOM — what can be costed.
- `async preview_estimate(payload: CostEstimateRunPayload, db: Session=Depends(get_db), _user: User=Depends(requ…`: 
- `async run_estimate(payload: CostEstimateRunPayload, db: Session=Depends(get_db), user: User=Depends(require_t…`: 
- `async get_estimate(estimate_id: int, db: Session=Depends(get_db), _user: User=Depends(require_costing_view))`: 
- `async mark_estimate(estimate_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: U…`: 
- `async unmark_estimate(estimate_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('a…`: 
- `async release_estimate(estimate_id: int, payload: CostEstimateReleasePayload, background_tasks: BackgroundTas…`: 
- `async cancel_estimate(estimate_id: int, payload: CostEstimateCancelPayload, db: Session=Depends(get_db), user…`: 
- `async price_history(item_id: int=Query(...), db: Session=Depends(get_db), _user: User=Depends(require_price_h…`: 
- `async order_variance_list(status: str \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(r…`: 
- `async order_variance(work_order_id: int, db: Session=Depends(get_db), _user: User=Depends(require_order_varia…`: 
- `async workstation_lookup(db: Session=Depends(get_db), _user: User=Depends(require_costing_view))`: 
- _4 private name(s) not listed_

### `app/modules/accounts/routes/profit_centers.py`

Profit centres — KE51/KE52/KE53 master, cost-centre / plant assignment,

- class `ProfitCenterCreate(BaseModel)`: 
- class `ProfitCenterUpdate(BaseModel)`: 
- class `ProfitCenterAssignPayload(BaseModel)`: Point a cost centre (or a plant's default) at a profit centre; null clears it.
- class `ProfitCenterRederivePayload(BaseModel)`: 
- `async list_profit_centers(db: Session=Depends(get_db), _user: User=Depends(require_any_accounts_tab(TAB, 'fin…`: 
- `async profit_center_meta(db: Session=Depends(get_db), _user: User=Depends(require_any_accounts_tab(TAB, 'fina…`: 
- `async create_profit_center(payload: ProfitCenterCreate, db: Session=Depends(get_db), user: User=Depends(requi…`: 
- `async update_profit_center(pc_id: int, payload: ProfitCenterUpdate, db: Session=Depends(get_db), user: User=D…`: 
- `async delete_profit_center(pc_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('ac…`: 
- `async assign_profit_center(payload: ProfitCenterAssignPayload, db: Session=Depends(get_db), user: User=Depend…`: 
- `async rederive_profit_centers(payload: ProfitCenterRederivePayload, db: Session=Depends(get_db), user: User=D…`: 
- `async profit_center_pl(from_date: date \| None=Query(None), to_date: date \| None=Query(None), group_by: str=…`: 
- `async profit_center_line_items(profit_center_id: int \| None=Query(None), from_date: date \| None=Query(None)…`: 
- _3 private name(s) not listed_

### `app/modules/accounts/routes/profitability.py`

Profitability (CO-PA KE30 / KE24) — contribution margin per sales order,

- `async profitability_report(group_by: str=Query('sales_order'), from_date: date \| None=Query(None), to_date: …`: 
- `async profitability_line_items(group_by: str=Query(...), key: str \| None=Query(None), from_date: date \| Non…`: 

### `app/modules/accounts/routes/receivables.py`

Receivables management (FSCM): credit management (/accounts/credit),

- `async receivables_meta(_user: User=Depends(_receivables_viewer))`: 
- `async credit_position(customer_id: int, checkpoint: str=Query('so_confirmation'), sales_order_id: int \| None…`: 
- `async credit_overview(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accounts', 'credit…`: Every customer with a credit limit, open invoices or open orders.
- `async list_releases(status: str \| None=Query(None), customer_id: int \| None=Query(None), db: Session=Depend…`: 
- `async request_release(payload: AccountsCreditReleaseCreate, background_tasks: BackgroundTasks, db: Session=De…`: 
- `async withdraw_release(release_id: int, payload: AccountsCreditReleaseWithdrawPayload, db: Session=Depends(ge…`: 
- `async collections_worklist(as_of: date \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(…`: 
- `async collections_customer(customer_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_acce…`: 
- `async add_collection_note(payload: AccountsCollectionNoteCreate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async cancel_promise(note_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('accoun…`: 
- `async dunning_proposal(as_of: date \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(requ…`: 
- `async dunning_run(payload: AccountsDunningRunPayload, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async list_letters(customer_id: int \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(req…`: 
- `async get_letter(letter_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_action('acc…`: 
- `async cancel_letter(letter_id: int, payload: AccountsDunningLetterCancelPayload, db: Session=Depends(get_db),…`: 
- `async letter_pdf(letter_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('acco…`: PDF of the Word document of record once one exists, else rendered fresh.
- `async list_disputes(status: str \| None=Query(None, description="a status, or 'open_all' for open + under rev…`: 
- `async create_dispute(payload: AccountsDisputeCreate, background_tasks: BackgroundTasks, db: Session=Depends(g…`: 
- `async get_dispute(dispute_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('accou…`: 
- `async update_dispute(dispute_id: int, payload: AccountsDisputeUpdate, db: Session=Depends(get_db), user: User…`: 
- `async resolve_dispute(dispute_id: int, payload: AccountsDisputeResolvePayload, background_tasks: BackgroundTa…`: 
- _10 private name(s) not listed_

### `app/modules/accounts/routes/reports.py`

- `async trial_balance_route(from_date: date \| None=Query(None), to_date: date \| None=Query(None), period: str…`: 
- `async gl_ledger_route(gl_account_id: int=Query(...), from_date: date \| None=Query(None), to_date: date \| No…`: 
- `async day_book_route(from_date: date \| None=Query(None), to_date: date \| None=Query(None), voucher_type: st…`: 
- `async profit_and_loss_route(from_date: date \| None=Query(None), to_date: date \| None=Query(None), period: s…`: 
- `async balance_sheet_route(as_of: date \| None=Query(None), period: str \| None=Query(None), db: Session=Depen…`: 
- `async cash_flow_route(from_date: date \| None=Query(None), to_date: date \| None=Query(None), db: Session=Dep…`: 
- `async ap_aging_route(as_of: date \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(requir…`: as_of = key date: bills open on that date, at the amount due then.
- `async ar_aging_route(as_of: date \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(requir…`: as_of = key date: bills open on that date, at the amount due then.
- `async variance_analysis_route(from_date: date \| None=Query(None), to_date: date \| None=Query(None), db: Ses…`: 
- `async monthly_report_pack_route(period: str \| None=Query(None), db: Session=Depends(get_db), _user: User=Dep…`: 
- `async year_end_preview_route(fy_code: str=Query(...), db: Session=Depends(get_db), _user: User=Depends(requir…`: 
- `async year_end_close_route(background_tasks: BackgroundTasks, fy_code: str=Query(...), db: Session=Depends(ge…`: Closing a financial year goes through the approval engine ('Financial
- `async year_end_reopen_route(fy_code: str=Query(...), reason: str=Query(...), db: Session=Depends(get_db), use…`: 

### `app/modules/accounts/routes/sales_billing.py`

Finance › Sales Invoices › "Create from Sales Order": pick a confirmed

- class `SalesBillingInvoiceCreate(BaseModel)`: 
- `async billable_orders(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('accounts', 'sa…`: Confirmed orders with something billable now — the SO picker.
- `async billable_milestones(so_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_action…`: 
- `async create_invoice_from_sales_order(payload: SalesBillingInvoiceCreate, db: Session=Depends(get_db), user: …`: 

### `app/modules/accounts/routes/settings.py`

GET/PUT /accounts/settings and POST /accounts/settings/reset/{key} — the


### `app/modules/accounts/routes/vendor_invoices.py`

- `async match_preview(purchase_order_id: int=Query(...), invoice_qty: float=Query(...), invoice_amount: float=Q…`: 
- `async match_preview_lines(payload: MatchPreviewLinesPayload, db: Session=Depends(get_db), _user: User=Depends…`: Line-level 3-way match preview: each bill line (po_item_id, quantity,
- `async list_vendor_invoices(status: str \| None=Query(None), matching_status: str \| None=Query(None), payment…`: 
- `async get_vendor_invoice(vendor_invoice_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_…`: 
- `async vendor_invoice_settlements(vendor_invoice_id: int, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async create_vendor_invoice_route(payload: VendorInvoiceCreate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async submit_vendor_invoice_route(vendor_invoice_id: int, background_tasks: BackgroundTasks, db: Session=Depe…`: Send a recorded bill to its approvers (Organization › Approval Workflows,
- `async approve_variance_route(vendor_invoice_id: int, payload: ApproveVariancePayload, db: Session=Depends(get…`: Kept for the old button: approves the invoice's current approval stage
- `async post_vendor_invoice_route(vendor_invoice_id: int, db: Session=Depends(get_db), user: User=Depends(requi…`: The approver's one click: approves the invoice's current approval stage
- `async cancel_vendor_invoice_route(vendor_invoice_id: int, payload: VendorInvoiceCancelPayload, db: Session=De…`: 
- _6 private name(s) not listed_

### `app/modules/accounts/routes/vendors.py`

- `check_msme(v: Vendor)`: 
- `async list_vendors(status: str \| None=Query(None), search: str \| None=Query(None), db: Session=Depends(get_…`: 
- `async create_vendor(payload: VendorCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_action…`: 
- `async update_vendor(vendor_id: int, payload: VendorUpdate, db: Session=Depends(get_db), user: User=Depends(re…`: 
- `async approve_bank_change(vendor_id: int, payload: BankChangeDecisionPayload \| None=None, db: Session=Depend…`: Second person's approval: the pending bank details replace the live ones. Four-eyes: not the person…
- `async reject_bank_change(vendor_id: int, payload: BankChangeDecisionPayload \| None=None, db: Session=Depends…`: Throw the pending bank details away; the live ones stay. The person who asked can withdraw their ow…
- `async delete_vendor(vendor_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('accou…`: 
- _15 private name(s) not listed_

### `app/modules/accounts/schemas/ar_transaction.py`

- class `ARTransactionCreate(BaseModel)`: 
- class `ARTransactionEInvoicePayload(BaseModel)`: E-invoice / e-way bill details captured after generating them on the portal.
- class `ARTransactionCancelPayload(BaseModel)`: 
- class `CollectionCreate(BaseModel)`: 
- class `ARTransactionResponse(BaseModel)`: 

### `app/modules/accounts/schemas/asset_accounting.py`

- class `AssetMasterFields(BaseModel)`: The register fields of a new asset whose cost comes from elsewhere
- class `AssetFromInvoiceLineCreate(AssetMasterFields)`: 
- class `AssetFromOrderCreate(AssetMasterFields)`: 
- class `AssetRetirementCreate(BaseModel)`: 
- class `AssetTaxBlockPayload(BaseModel)`: 
- class `ITAssetBlockCreate(BaseModel)`: 
- class `ITAssetBlockUpdate(BaseModel)`: 
- class `ITBlockOpeningPayload(BaseModel)`: 
- class `AssetRetirementResponse(BaseModel)`: 
- class `ITAssetBlockResponse(BaseModel)`: 

### `app/modules/accounts/schemas/attachment.py`

- class `FinanceAttachmentResponse(BaseModel)`: 

### `app/modules/accounts/schemas/bank_account.py`

- class `BankAccountCreate(BaseModel)`: 
- class `BankAccountUpdate(BaseModel)`: 
- class `BankAccountResponse(BaseModel)`: 

### `app/modules/accounts/schemas/bank_guarantee.py`

- class `BankGuaranteeEventResponse(BaseModel)`: 
- class `BankGuaranteeCreate(BaseModel)`: 
- class `BankGuaranteeUpdate(BaseModel)`: 
- class `BankGuaranteeIssuePayload(BaseModel)`: 
- class `BankGuaranteeMoneyPayload(BaseModel)`: 
- class `BankGuaranteeExtendPayload(BaseModel)`: 
- class `BankGuaranteeReleasePayload(BaseModel)`: 
- class `BankGuaranteeInvokePayload(BaseModel)`: 
- class `BankGuaranteeCancelPayload(BaseModel)`: 
- class `BankGuaranteeResponse(BaseModel)`: 

### `app/modules/accounts/schemas/bank_reconciliation.py`

- class `BankReconciliationCreate(BaseModel)`: 
- class `ReconcilePaymentsPayload(BaseModel)`: 
- class `UnreconciledPaymentResponse(BaseModel)`: 
- class `BankReconciliationResponse(BaseModel)`: 

### `app/modules/accounts/schemas/bank_statement.py`

- class `BankStatementLineMatchPayload(BaseModel)`: 
- class `BankStatementLineBookPayload(BaseModel)`: 
- class `BankStatementLineResponse(BaseModel)`: 
- class `BankStatementResponse(BaseModel)`: 
- class `BankStatementImportResponse(BaseModel)`: 
- class `StatementCandidateResponse(BaseModel)`: 

### `app/modules/accounts/schemas/cash_position.py`

- class `CashForecastItemCreate(BaseModel)`: 
- class `CashForecastItemUpdate(BaseModel)`: 
- class `CashForecastItemResponse(BaseModel)`: 
- class `CashPositionRow(BaseModel)`: 
- class `CashPositionColumn(BaseModel)`: 
- class `CashPositionWeek(BaseModel)`: 
- class `CashPositionBank(BaseModel)`: 
- class `CashPositionItem(BaseModel)`: 
- class `CashPositionResponse(BaseModel)`: 

### `app/modules/accounts/schemas/co.py`

Payloads for Finance › Controlling (CO planning, activity rates,

- class `CoPlanVersionCreate(BaseModel)`: 
- class `CoPlanVersionUpdate(BaseModel)`: 
- class `CoPlanGridRow(BaseModel)`: 
- class `CoPlanGridPayload(BaseModel)`: 
- class `CoReasonPayload(BaseModel)`: 
- class `CoActivityRatePayload(BaseModel)`: 
- class `CoAllocationReceiver(BaseModel)`: 
- class `CoAllocationSegmentPayload(BaseModel)`: 
- class `CoAllocationCyclePayload(BaseModel)`: 
- class `CoRunPayload(BaseModel)`: 
- class `CoCostingSheetRatePayload(BaseModel)`: 

### `app/modules/accounts/schemas/fixed_asset.py`

- class `FixedAssetCreate(BaseModel)`: 
- class `FixedAssetUpdate(BaseModel)`: Only descriptive fields — cost, dates and method drive depreciation
- class `FixedAssetDisposePayload(BaseModel)`: 
- class `DepreciationRunCreate(BaseModel)`: 
- class `DepreciationRunReversePayload(BaseModel)`: 
- class `FixedAssetResponse(BaseModel)`: 
- class `DepreciationRunLineResponse(BaseModel)`: 
- class `DepreciationRunResponse(BaseModel)`: 

### `app/modules/accounts/schemas/fx.py`

- class `CurrencyCreate(BaseModel)`: 
- class `CurrencyUpdate(BaseModel)`: 
- class `ExchangeRateCreate(BaseModel)`: 
- class `FxRevaluationCreate(BaseModel)`: 
- class `FxRevaluationCancelPayload(BaseModel)`: 
- class `CurrencyResponse(BaseModel)`: 
- class `ExchangeRateResponse(BaseModel)`: 
- class `FxRevaluationResponse(BaseModel)`: 

### `app/modules/accounts/schemas/gl_account.py`

- class `GLAccountCreate(BaseModel)`: 
- class `GLAccountUpdate(BaseModel)`: 
- class `GLAccountResponse(BaseModel)`: 

### `app/modules/accounts/schemas/internal_order.py`

- class `InternalOrderCreate(BaseModel)`: 
- class `InternalOrderUpdate(BaseModel)`: 
- class `InternalOrderStatusPayload(BaseModel)`: 
- class `InternalOrderResponse(BaseModel)`: 

### `app/modules/accounts/schemas/inventory_valuation.py`

- class `InventoryValuationCreate(BaseModel)`: 
- class `InventoryValuationLineUpdate(BaseModel)`: 
- class `InventoryValuationCancelPayload(BaseModel)`: 
- class `InventoryValuationLineResponse(BaseModel)`: 
- class `InventoryValuationResponse(BaseModel)`: 

### `app/modules/accounts/schemas/journal_entry.py`

- class `JournalEntryLinePayload(BaseModel)`: 
- class `JournalEntryLineResponse(BaseModel)`: 
- class `JournalEntryCreate(BaseModel)`: 
- class `JournalEntryReversePayload(BaseModel)`: 
- class `JournalEntryLineTextChange(BaseModel)`: 
- class `JournalEntryDetailsPayload(BaseModel)`: FB02-style change of a posted voucher: only text that moves no amount,
- class `JournalEntryHistoryRow(BaseModel)`: 
- class `OpeningLedgerLine(BaseModel)`: 
- class `OpeningVendorBill(BaseModel)`: 
- class `OpeningCustomerBill(BaseModel)`: 
- class `OpeningBalancesCreate(BaseModel)`: 
- class `JournalEntryResponse(BaseModel)`: 
- class `GLAccountBalanceResponse(BaseModel)`: 

### `app/modules/accounts/schemas/liquidity_forecast.py`

- class `LiquidityForecastBucket(BaseModel)`: 
- class `LiquidityForecastResponse(BaseModel)`: 

### `app/modules/accounts/schemas/party_note.py`

- class `PartyNoteCreate(BaseModel)`: 
- class `PartyNoteCancelPayload(BaseModel)`: 
- class `PartyNoteResponse(BaseModel)`: 

### `app/modules/accounts/schemas/payment.py`

- class `PaymentLinePayload(BaseModel)`: 
- class `AllocationPayload(BaseModel)`: 
- class `DeductionPayload(BaseModel)`: Part of one bill settled without cash (LD, penalty, bank charges...).
- class `PaymentLineResponse(BaseModel)`: 
- class `PaymentCreate(BaseModel)`: Legacy: pay one vendor invoice in full or part.
- class `VoucherCreate(BaseModel)`: 
- class `WriteOffCreate(BaseModel)`: Standalone write-off of what is left on one invoice (no cash).
- class `AllocateCreate(BaseModel)`: Set off an advance / unadjusted note / manual JV line against invoices later.
- class `VoucherCancelPayload(BaseModel)`: 
- class `AllocationResponse(BaseModel)`: 
- class `DeductionResponse(BaseModel)`: 
- class `PaymentResponse(BaseModel)`: 

### `app/modules/accounts/schemas/payment_proposal.py`

- class `PaymentProposalLineResponse(BaseModel)`: 
- class `PaymentProposalCreate(BaseModel)`: 
- class `PaymentProposalLineUpdatePayload(BaseModel)`: 
- class `PaymentProposalExecutePayload(BaseModel)`: 
- class `PaymentProposalCancelPayload(BaseModel)`: 
- class `PaymentBlockPayload(BaseModel)`: 
- class `PaymentProposalResponse(BaseModel)`: 

### `app/modules/accounts/schemas/period_close.py`

- class `ClosePeriodPayload(BaseModel)`: 
- class `ReopenPeriodPayload(BaseModel)`: 
- class `PeriodCloseResponse(BaseModel)`: 

### `app/modules/accounts/schemas/receivables.py`

Receivables management — credit releases, collection notes, dunning

- class `AccountsCreditReleaseCreate(BaseModel)`: 
- class `AccountsCreditReleaseWithdrawPayload(BaseModel)`: 
- class `AccountsCreditReleaseResponse(BaseModel)`: 
- class `AccountsCollectionNoteCreate(BaseModel)`: 
- class `AccountsCollectionNoteResponse(BaseModel)`: 
- class `AccountsDunningRunPayload(BaseModel)`: 
- class `AccountsDunningLetterCancelPayload(BaseModel)`: 
- class `AccountsDunningLetterResponse(BaseModel)`: 
- class `AccountsDisputeCreate(BaseModel)`: 
- class `AccountsDisputeUpdate(BaseModel)`: 
- class `AccountsDisputeResolvePayload(BaseModel)`: 
- class `AccountsDisputeResponse(BaseModel)`: 

### `app/modules/accounts/schemas/settings.py`

- class `AccountGroupCreate(BaseModel)`: 
- class `AccountGroupUpdate(BaseModel)`: 
- class `AccountGroupResponse(BaseModel)`: 
- class `LedgerSettingUpdate(BaseModel)`: 
- class `LedgerSettingResponse(BaseModel)`: 
- class `GSTRateCreate(BaseModel)`: 
- class `GSTRateUpdate(BaseModel)`: 
- class `GSTRateResponse(BaseModel)`: 
- class `FinancialYearInfo(BaseModel)`: 
- class `CompanyGSTInfo(BaseModel)`: 
- class `AccountsSetupResponse(BaseModel)`: 

### `app/modules/accounts/schemas/tax_line.py`

- class `TaxLinePayload(BaseModel)`: 
- class `TaxLineResponse(BaseModel)`: 

### `app/modules/accounts/schemas/vendor.py`

- class `VendorCreate(BaseModel)`: 
- class `VendorUpdate(BaseModel)`: 
- class `BankChangeDecisionPayload(BaseModel)`: 
- class `VendorResponse(BaseModel)`: 

### `app/modules/accounts/schemas/vendor_invoice.py`

- class `VendorInvoiceCreate(BaseModel)`: 
- class `VendorInvoiceCancelPayload(BaseModel)`: 
- class `ApproveVariancePayload(BaseModel)`: 
- class `VendorInvoiceResponse(BaseModel)`: 
- class `MatchPreviewResponse(BaseModel)`: 
- class `MatchPreviewLinesPayload(BaseModel)`: 

### `app/modules/accounts/service.py`

The Ledger Engine — post_journal_entry() (and post_draft_journal(), which

- `lock_row(db: Session, model, row_id: int, *options)`: SELECT ... FOR UPDATE on the document about to be posted/reversed.
- `post_journal_entry(db: Session, *, posting_date: date, lines: list[dict], posting_type: str='adjustment', vou…`: Validates and posts a balanced double-entry journal entry, updating
- `create_draft_journal(db: Session, *, posting_date: date, lines: list[dict], posting_type: str='adjustment', d…`: A manual journal waiting for a second person to post it (maker-
- `post_draft_journal(db: Session, *, journal_entry_id: int, posted_by_id: int)`: 
- `discard_draft_journal(db: Session, *, journal_entry_id: int, user_id: int)`: 
- `reverse_journal_entry(db: Session, *, journal_entry_id: int, reason: str, reversed_by_id: int \| None, revers…`: Never edits/deletes the original — posts a brand new entry with every
- `create_reversal_draft(db: Session, *, journal_entry_id: int, reason: str, requested_by_id: int \| None, rever…`: BIZ-9: reversing a posted manual journal is a new journal like any other, so it is a DRAFT (every l…
- `complete_reversal(db: Session, reversal: JournalEntry)`: Called when an approved reversal draft has posted: the original it reverses is now 'reversed'.
- `tax_journal_lines(db: Session, *, kind: str, side: str, cgst: float, sgst: float, igst: float, remarks: str)`: GST ledger lines. kind = 'input' \| 'output'; side = 'debit' \| 'credit'.
- `round_off_line(db: Session, round_off: float, *, party_side: str, remarks: str)`: party_side is the side the party's total sits on. A positive round-off
- `check_three_way_match(db: Session, *, purchase_order_id: int, invoice_qty: float, invoice_amount: float, line…`: Read-only — matches an incoming vendor invoice against the approved PO
- `create_vendor_invoice(db: Session, *, invoice_number: str, invoice_date: date, created_by_id: int \| None, pu…`: Records a purchase invoice (pending — posting is a separate step by
- `approve_variance(db: Session, *, vendor_invoice_id: int, approved_by_id: int, note: str \| None)`: 
- `post_vendor_invoice(db: Session, *, vendor_invoice_id: int, created_by_id: int)`: Dr purchase/expense ledgers (taxable value, per line ledger)
- `cancel_vendor_invoice(db: Session, *, vendor_invoice_id: int, reason: str, user_id: int)`: 
- `compute_early_payment_discount(vendor: Vendor, invoice_amount: float)`: Flat suggested discount amount from the vendor's
- `post_payment(db: Session, *, vendor_invoice_id: int, bank_account_id: int, amount: float, payment_mode: str, …`: Pay one vendor invoice — a payment voucher allocated entirely to it.
- `create_ar_transaction(db: Session, *, customer_id: int, invoice_date: date, created_by_id: int \| None, lines…`: Records a sales invoice as a draft. The tax-invoice number
- `post_customer_invoice(db: Session, *, ar_transaction_id: int, created_by_id: int)`: Issues the SI/<FY>/<NNNN> number and posts:
- `cancel_ar_transaction(db: Session, *, ar_transaction_id: int, reason: str, user_id: int)`: 
- `post_collection(db: Session, *, ar_transaction_id: int, bank_account_id: int, amount: float, payment_mode: st…`: Collect against one invoice — a receipt voucher allocated entirely to it.
- `compute_days_outstanding(ar_transaction: ARTransaction)`: Read-time only — never stored, per the design doc's rule.
- `close_period(db: Session, *, accounting_period: str, closed_by_id: int, notes: str \| None)`: Refuses while anything dated in the period is still unposted — a
- `reopen_period(db: Session, *, accounting_period: str, reopened_by_id: int, reason: str)`: 
- `bank_book_balance(db: Session, bank_account: BankAccount, as_of: date \| None=None)`: The bank/cash account's balance per our books = its GL ledger.
- `voucher_sides(db: Session, bank_account_id: int, *, as_of: date, include_cleared: bool=False)`: Every voucher side that touches this bank account up to `as_of`:
- `compute_reconciliation_summary(db: Session, bank_reconciliation_id: int)`: Read-only. outstanding_cheques/deposits_in_transit are always derived
- `create_bank_reconciliation(db: Session, *, bank_account_id: int, statement_date: date, statement_balance: flo…`: 
- `mark_payments_reconciled(db: Session, *, bank_reconciliation_id: int, payment_transaction_ids: list[int], cle…`: 
- `complete_bank_reconciliation(db: Session, *, bank_reconciliation_id: int, completed_by_id: int)`: 
- `get_liquidity_forecast(db: Session)`: Read-only projection, no stored table — see Phase 6 plan for why.
- _15 private name(s) not listed_

### `app/modules/accounts/services/asset_accounting.py`

Integrated asset acquisition, settlement of capital orders, register-to-

- `accumulated_ledger_ids(db: Session)`: 
- `asset_cost_ledgers(db: Session)`: Posting ledgers under a 'Property, Plant and Equipment' group, other
- `capitalisation_queue(db: Session)`: Purchase lines waiting to become register entries (ABZON queue) and
- `received_asset_lines_not_invoiced(db: Session)`: Asset-category PO lines accepted on a completed GRN whose vendor bill
- `create_asset_from_invoice_line(db: Session, *, vendor_invoice_line_id: int, data: dict, user_id: int)`: ABZON: a register entry whose cost comes from a posted purchase line.
- `order_balance_by_ledger(db: Session, internal_order_id: int, as_of: date \| None=None)`: Debit-minus-credit of every journal line tagged with the order, per ledger.
- `settle_internal_order(db: Session, *, internal_order_id: int, settlement_date: date, data: dict, amount: floa…`: AIBU: settle (all or part of) a capital order's spend into a new asset.
- `reconciliation(db: Session, *, as_of: date \| None=None)`: Register vs ledger, per fixed-asset ledger (cost) and per accumulated-
- `retire_asset(db: Session, *, asset_id: int, retirement_date: date, retirement_type: str, retire_percent: floa…`: 
- _6 private name(s) not listed_

### `app/modules/accounts/services/assets.py`

Fixed-asset register, depreciation and disposal (Companies Act 2013, Sch. II).

- `charge_for(a: FixedAsset, from_date: date, to_date: date)`: (amount, days) of depreciation for from_date..to_date inclusive.
- `validate_asset_fields(db: Session, data: dict)`: 
- `create_asset(db: Session, *, data: dict, created_by_id: int)`: 
- `run_depreciation(db: Session, *, accounting_period: str, created_by_id: int)`: 
- `reverse_depreciation_run(db: Session, *, run_id: int, reason: str, user_id: int)`: 
- `dispose_asset(db: Session, *, asset_id: int, disposal_date: date, proceeds: float, proceeds_gl_account_id: in…`: 
- `depreciation_preview(db: Session, *, accounting_period: str)`: 
- _1 private name(s) not listed_

### `app/modules/accounts/services/balances.py`

Ledger balances.

- `apply_to_gl_balances(db: Session, gl_account_id: int, period: str, debit: float, credit: float)`: 
- `rebuild_gl_balances(db: Session)`: Recompute every GLBalance row from posted journal lines. Safe to run
- `account_totals(db: Session, *, to_date: date, from_date: date \| None=None, account_ids: list[int] \| None=No…`: {gl_account_id: (total_debit, total_credit)} over posted lines dated
- `account_balance(db: Session, gl_account_id: int, as_of: date)`: Debit-minus-credit balance of one ledger as of a date (inclusive).
- `party_balance(db: Session, *, as_of: date, vendor_id: int \| None=None, customer_id: int \| None=None)`: Debit-minus-credit of a party across every journal line tagged with it

### `app/modules/accounts/services/bank_statement_formats.py`

Coded column-mapping templates for bank statement files (CSV / XLSX).

- class `StatementFormat()`: 
- `format_options()`: 
- `norm_ref(s)`: Upper-case alphanumerics only — for comparing UTRs / cheque numbers.
- `norm_cheque(s)`: 
- class `ParsedLine()`: 
  - `dedup_key(self, bank_account_id: int)`
- `parse_statement(content: bytes, file_name: str, format_key: str)`: 
- _5 private name(s) not listed_

### `app/modules/accounts/services/bank_statements.py`

Electronic bank statement (SAP FF67 / FEBAN) on top of the bank

- `last_format_for(db: Session, bank_account_id: int)`: 
- `import_statement(db: Session, *, bank_reconciliation_id: int, content: bytes, file_name: str, format_key: str…`: 
- `delete_statement(db: Session, *, statement_id: int)`: 
- `auto_match(db: Session, *, bank_reconciliation_id: int, user_id: int \| None)`: 
- `candidates(db: Session, *, line_id: int)`: Uncleared vouchers in the line's direction dated on/before its value
- `match_line(db: Session, *, line_id: int, payment_ids: list[int], user_id: int \| None)`: 
- `unmatch_line(db: Session, *, line_id: int)`: Undo a match. A booked line's voucher stays posted (it is real money
- `book_line(db: Session, *, line_id: int, kind: str, gl_account_id: int \| None, cost_center_id: int \| None, n…`: Posts the voucher the statement line implies (Dr expense / Cr bank for
- `open_line_count(db: Session, bank_reconciliation_id: int)`: 
- _7 private name(s) not listed_

### `app/modules/accounts/services/billing.py`

Sales Order billing (SAP VF01 / VF04): the AR sales invoice raised with

- class `BillingError(ValueError)`: A business-rule failure; the message is shown to the user as is.
- `net_unit(line)`: 
- `milestones_with_invoices(db: Session, billing_line_ids)`: 
- `invoiced_units_for_row(db: Session, schedule_id: int, event: str)`: Units of a delivery row billed (draft or posted) on a milestone of the
- `reached(row, kind: str, events)`: (units of the row that reached dispatch / delivery / commissioning, first date).
- `milestone_views(db: Session, so, *, as_of: date \| None=None)`: Per live milestone: amounts invoiced (posted) / reserved (drafts), when
- `sync_order(db: Session, so, as_of: date \| None=None)`: 
- `trigger_event(db: Session, so, milestone_type: str, *, on: date, user_id: int \| None=None)`: Marks the order-level milestones of a type due (drawing approval,
- `on_inspection_accepted(db: Session, *, erp_project_id: int \| None, on: date \| None)`: Quality hook: an accepted (or partly accepted) third-party inspection
- `on_ar_changed(db: Session, ar_transaction_id: int \| None)`: Accounts hook: an SO invoice was posted / cancelled, or a credit note
- `open_billing_problems(db: Session, so)`: What still stands between a delivered order and closing it.
- `advance_adjustment_hook(db: Session, so, milestone, invoice)`: Hook for the advance-recovery set-off (Finance › receipts & advances):
- `create_invoice_from_so(db: Session, *, so_id: int, billing_plan_line_id: int, schedule_ids: list[int] \| None…`: 
- _8 private name(s) not listed_

### `app/modules/accounts/services/cash_position.py`

Cash position and liquidity forecast (SAP FF7A / FF7B) — read-only.

- `expand_item(item: CashForecastItem, until: date)`: Dates a planned item falls on up to `until` (inclusive).
- `get_cash_position(db: Session, *, weeks: int=13, as_of: date \| None=None)`: 
- _3 private name(s) not listed_

### `app/modules/accounts/services/closing.py`

Year-end close.

- `year_end_preview(db: Session, *, fy_code: str)`: 
- `close_financial_year(db: Session, *, fy_code: str, user_id: int)`: 
- `reopen_financial_year(db: Session, *, fy_code: str, reason: str, user_id: int)`: 
- _2 private name(s) not listed_

### `app/modules/accounts/services/co_activity.py`

CO activity prices (SAP KP26) — maintenance and the rate lookup used by

- `activity_type_options()`: 
- `validate_rate(db: Session, data: dict, *, rate_id: int \| None=None)`: Checks a rate before it is saved; returns the cleaned values.
- `find_rate(db: Session, workstation, activity_type: str, on: date)`: The CO rate for one activity type of a workstation, valid on `on`.
- `workstation_hour_rate(db: Session, workstation, on: date \| None=None, activity_type: str \| None=None)`: (rate per hour, source) for booking or costing an hour on `workstation`.
- `workstation_rate_map(db: Session, workstation_ids: set[int], on: date \| None=None)`: {workstation_id: plain-hour rate on `on`} — CO rates where maintained,
- `rate_rows(db: Session, *, financial_year: str \| None=None, workstation_id: int \| None=None, cost_center_id:…`: 
- _3 private name(s) not listed_

### `app/modules/accounts/services/co_allocation.py`

CO assessment / distribution cycles (SAP KSU5 / KSV5) — definitions,

- `validate_cycle(db: Session, data: dict, *, cycle_id: int \| None=None)`: 
- `save_cycle(db: Session, data: dict, *, cycle_id: int \| None=None, user_id: int \| None=None)`: 
- `delete_cycle(db: Session, cycle_id: int)`: 
- `cycle_row(db: Session, cycle: CoAllocationCycle)`: 
- `compute(db: Session, cycle: CoAllocationCycle, period: str)`: The test run: what the cycle would post for `period`, without writing.
- `run_cycle(db: Session, cycle_id: int, period: str, *, test_run: bool=True, user_id: int \| None=None)`: 
- `reverse_run(db: Session, run_id: int, *, reason: str, user_id: int \| None=None)`: 
- `run_rows(db: Session, *, cycle_id: int \| None=None, period: str \| None=None)`: 
- _8 private name(s) not listed_

### `app/modules/accounts/services/co_overhead.py`

CO overhead calculation (SAP KGI2 / KGI4) — costing sheet maintenance,

- `validate_sheet_rate(db: Session, data: dict, *, rate_id: int \| None=None)`: 
- `sheet_for(db: Session, branch_id: int \| None, on: date)`: 
- `overhead_for(db: Session, branch_id: int \| None, on: date \| None, material: float, labour: float)`: Overhead the costing sheet puts on `material` and `labour` — used by
- `sheet_rows(db: Session)`: 
- `compute_run(db: Session, period: str)`: 
- `run_overhead(db: Session, period: str, *, test_run: bool=True, user_id: int \| None=None)`: 
- `reverse_overhead_run(db: Session, run_id: int, *, reason: str, user_id: int \| None=None)`: 
- `overhead_runs(db: Session)`: 
- `overhead_run_detail(db: Session, run_id: int)`: 
- `applied_overhead(db: Session, wo_id: int, as_of: date \| None=None)`: Net overhead applied to a work order (overhead - reversals).
- _3 private name(s) not listed_

### `app/modules/accounts/services/co_planning.py`

CO cost-centre planning (SAP KP06) and plan vs actual (S_ALR_87013611).

- `fy_bounds(db: Session, financial_year: str)`: '2026-27' -> (start, end) of that FY (Company Info FYs, else Apr-Mar).
- `fy_periods(db: Session, financial_year: str)`: 
- `version_row(db: Session, v: CoPlanVersion)`: 
- `list_versions(db: Session, financial_year: str \| None=None)`: 
- `create_version(db: Session, *, code: str, name: str, financial_year: str, version_type: str='original', is_pr…`: 
- `update_version(db: Session, version_id: int, *, name: str \| None=None, notes: str \| None=None, version_type…`: 
- `delete_version(db: Session, version_id: int)`: 
- `set_locked(db: Session, version_id: int, *, locked: bool, user_id: int \| None)`: 
- `grid(db: Session, version_id: int)`: 
- `save_grid(db: Session, version_id: int, rows: list[dict])`: Replaces the whole plan of a draft version with `rows`:
- `export_xlsx(db: Session, version_id: int)`: The version's grid as an .xlsx; an empty version gives a template.
- `import_xlsx(db: Session, version_id: int, content: bytes)`: Reads an .xlsx in the export layout and replaces the version's plan.
- `plan_vs_actual(db: Session, *, version_id: int \| None=None, financial_year: str \| None=None, from_period: s…`: Plan (the version) vs actual (posted lines) per cost centre x ledger
- _7 private name(s) not listed_

### `app/modules/accounts/services/collections.py`

Collections & dunning (SAP F150 dunning run + FSCM Collections Management).

- `level_thresholds(db: Session)`: 
- `level_for(days_overdue: int, thresholds: list[int])`: 
- `overdue_items(db: Session, *, as_of: date \| None=None, customer_id: int \| None=None)`: Overdue posted sales invoices with their undisputed amount (> 0 only).
- `refresh_promises(db: Session, *, customer_id: int \| None=None, today: date \| None=None)`: Settle open promises whose date has passed. Returns the newly broken ones.
- `add_note(db: Session, *, customer_id: int, note_type: str, remarks: str, created_by_id: int \| None, note_dat…`: 
- `cancel_promise(db: Session, note: AccountsCollectionNote)`: 
- `worklist(db: Session, *, as_of: date \| None=None)`: 
- `dunning_proposal(db: Session, *, as_of: date \| None=None, customer_ids: list[int] \| None=None)`: Per customer, the invoices whose reminder level goes up today.
- `run_dunning(db: Session, *, user_id: int \| None, as_of: date \| None=None, customer_ids: list[int] \| None=N…`: 
- `cancel_letter(db: Session, letter: AccountsDunningLetter, reason: str)`: Withdraw a letter that was not sent: each invoice goes back to the
- `letter_spec(db: Session, letter: AccountsDunningLetter)`: The reminder letter as a spec for the letterhead renderer
- `send_collection_reminders(db: Session, today: date \| None=None)`: Daily job: settle promises; remind the collector (bell + Teams — a
- `run_collection_reminders_job()`: APScheduler entry point (main.py).
- _4 private name(s) not listed_

### `app/modules/accounts/services/controlling.py`

Controlling (CO) — account assignment and cost-object reporting.

- `requires_cost_object(posting_type: str, voucher_type: str \| None)`: Which postings enforce GLAccount.cost_object_required: manual
- `check_internal_order_postable(io: InternalOrder, posting_date: date, where: str)`: 
- `check_cost_center_postable(cc: CostCenter, posting_date: date, where: str)`: 
- `apply_account_assignment(db: Session, lines: list[dict], *, posting_date: date, enforce_required: bool, label…`: Fills default cost centres into `lines` (mutated in place) and checks
- `default_cost_center_for_department(db: Session, department_name: str \| None)`: The one active cost centre of a department, matched by the PR's
- `default_purchase_assignment(db: Session, lines: list[dict], po)`: Purchase-invoice line defaults (before apply_account_assignment): the
- `cost_center_tree_ids(db: Session, cost_center_id: int, include_children: bool)`: 
- `cost_object_line_items(db: Session, *, object_type: str, object_id: int, include_children: bool=False, from_d…`: KSB1 (cost centre) / KOB1 (internal order) actual line items, oldest
- `cost_center_actuals(db: Session, *, from_date: date \| None=None, to_date: date \| None=None, cost_center_id:…`: Cost centre x ledger actuals (debit minus credit) for P&L ledgers over
- `io_commitments(db: Session, io_ids: list[int])`: {io_id: [open PO rows]} — issued POs carrying the order, valued pre-GST
- `internal_orders_overview(db: Session, *, to_date: date \| None=None, status: str \| None=None)`: Plan / actual (life to date) / commitment / available for every order.
- `internal_order_report(db: Session, *, internal_order_id: int, from_date: date \| None=None, to_date: date \| …`: KOB1 for one order: summary (plan / actual life to date / commitment /
- `journal_line_filter(db: Session, query, *, cost_center_id: int \| None=None, internal_order_id: int \| None=N…`: Restricts a JournalEntry query to entries with a line on the cost
- _8 private name(s) not listed_

### `app/modules/accounts/services/credit.py`

Credit management (SAP FD32 / UKM): credit exposure, the credit block on

- class `CreditBlocked(Exception)`: The credit check stops this order / dispatch. str() = the real reason + how to get past it.
- `credit_exposure(db: Session, customer_id: int, *, sales_order=None, as_of: date \| None=None)`: Credit position of one customer. `sales_order` — an order being
- `active_release(db: Session, customer_id: int, checkpoint: str, sales_order_id: int \| None, current_exposure:…`: The released block that lifts this checkpoint now: valid, for this customer / checkpoint / order, a…
- `credit_check(db: Session, customer_id: int, checkpoint: str, *, sales_order=None)`: Position + whether this checkpoint is blocked now (a released block passes).
- `block_message(pos: dict, what: str)`: 
- `ensure_credit_ok(db: Session, customer_id: int, checkpoint: str, *, sales_order=None, what: str)`: 
- `dispatch_orders(db: Session, *, sales_order_id: int \| None, items: list[dict], erp_project_id: int \| None)`: The sales order(s) a Store dispatch goes against — named on the issue,
- `ensure_dispatch_credit_ok(db: Session, *, sales_order_id: int \| None, items: list[dict], erp_project_id: int…`: 
- `request_release(db: Session, *, customer_id: int, checkpoint: str, sales_order_id: int \| None, reason: str, …`: 
- `excess_amount(rel: AccountsCreditRelease)`: 
- `decide_release(db: Session, rel: AccountsCreditRelease, outcome: str, actor_id: int, comment: str \| None)`: 
- _6 private name(s) not listed_

### `app/modules/accounts/services/disputes.py`

FSCM Dispute Management (UDM_DISPUTE) — a disputed amount on a posted

- `disputed_by_invoice(db: Session, invoice_ids, as_of: date \| None=None)`: Open disputed amount per sales invoice (on the key date when given).
- `create_dispute(db: Session, *, ar_transaction_id: int, disputed_amount: float, reason: str, description: str,…`: 
- `get_dispute(db: Session, dispute_id: int)`: 
- `update_dispute(db: Session, d: AccountsDispute, *, disputed_amount: float \| None=None, reason: str \| None=N…`: 
- `resolve_dispute(db: Session, d: AccountsDispute, *, resolution: str, note: str, user, party_note_id: int \| N…`: 
- _4 private name(s) not listed_

### `app/modules/accounts/services/fiscal.py`

Financial years, accounting periods and voucher number series.

- class `FiscalYear()`: 
- `fy_code(start: date, end: date)`: 
- `derived_fiscal_year(d: date)`: 
- `fiscal_year_for(db: Session, d: date)`: The FY a date falls in. Raises ValueError (with the fix) if FYs are
- `assert_postable(db: Session, d: date)`: Every posting date passes through here: inside a defined FY, that FY
- `period_of(d: date)`: 
- `period_bounds(period: str)`: '2026-10' -> (2026-10-01, 2026-10-31).
- `next_number(db: Session, prefix: str, d: date, *, width: int=4)`: <PREFIX>/<FY>/<NNNN> — e.g. JV/2026-27/0001. Sequence per prefix per
- _2 private name(s) not listed_

### `app/modules/accounts/services/fx.py`

Foreign currency (SAP OB08 rates, document currency, realised exchange

- `normalise_currency(db: Session, currency: str \| None)`: 
- `rate_on(db: Session, currency: str, on: date, rate_type: str='bank')`: The rate in force on a date: the latest one dated on or before it.
- `resolve_rate(db: Session, currency: str, on: date, exchange_rate: float \| None)`: 
- `set_rate(db: Session, *, currency: str, rate_date: date, rate: float, rate_type: str='bank', source: str \| N…`: 
- class `DocCurrency()`: 
  - `foreign(self)`
  - `stamp(self, doc, *, exclude_tax: bool=False)`
- `document_currency(db: Session, lines: list[dict] \| None, *, currency: str \| None, exchange_rate: float \| N…`: For an invoice entered in a foreign currency: returns its lines with
- `voucher_currency(db: Session, *, payment_type: str, currency: str \| None, exchange_rate: float \| None, amou…`: (currency, rate, amount_fc, INR amount) for a voucher. A foreign
- class `FxSplit()`: 
- `split_settlement(src, target, target_type: str, amount: float, amount_fc: float \| None=None)`: None for an INR settlement. Raises when the currencies don't match.
- `reduce_open_fc(target, inr_amount: float, fc: float \| None)`: Keeps a foreign bill's open FC amount in step with its INR settlement
- `restore_open_fc(target, inr_amount: float, fc: float \| None)`: 
- `post_fx_difference(db: Session, *, alloc: PaymentAllocation, src, target, target_type: str, split: FxSplit, o…`: 
- `reverse_fx_difference(db: Session, alloc: PaymentAllocation, *, reason: str \| None, user_id: int \| None)`: 
- `revaluation_preview(db: Session, *, accounting_period: str, rates: dict[str, float] \| None=None)`: 
- `run_revaluation(db: Session, *, accounting_period: str, rates: dict[str, float] \| None, user_id: int \| None)`: 
- `cancel_revaluation(db: Session, *, revaluation_id: int, reason: str, user_id: int \| None)`: Undoes a revaluation that was wrong (e.g. a bad closing rate): posts
- _3 private name(s) not listed_

### `app/modules/accounts/services/gst.py`

GST: state codes, GSTIN validation, place of supply and tax split.

- `gstin_checksum_ok(gstin: str)`: 
- `validate_gstin(gstin: str \| None)`: Normalises and validates a GSTIN; returns None for blank. Raises
- `state_code_from_gstin(gstin: str \| None)`: 
- `state_code_for_name(state: str \| None)`: 
- `party_state_code(gstin: str \| None, state: str \| None)`: A party's state: from its GSTIN (authoritative), else its state name.
- `company_gst_profile(db: Session)`: (our GSTIN, our state code). The state code comes from the GSTIN, or
- `require_company_state(db: Session)`: 
- `split_tax(taxable: float, rate: float, interstate: bool)`: (cgst, sgst, igst) for one line, each rounded to the paisa.
- `compute_lines(lines: list[dict], *, interstate: bool, allowed_rates: set[float] \| None=None)`: Fills taxable_amount and the tax split on each line dict (in place) and
- `active_rates(db: Session)`: 
- `check_round_off(round_off: float)`: 

### `app/modules/accounts/services/gst_returns.py`

GST registers, GSTR-1 / GSTR-3B working figures and the monthly ITC set-off.

- `gst_register(db: Session, *, kind: str, from_date: date, to_date: date)`: kind: 'sales' (invoices + credit notes) or 'purchase' (bills + debit notes).
- `gstr1(db: Session, *, period: str)`: 
- `gstr3b(db: Session, *, period: str)`: 
- `compute_setoff(db: Session, *, period: str)`: Utilises input credit against output tax as at period end, in the
- `post_setoff(db: Session, *, period: str, user_id: int)`: 
- _5 private name(s) not listed_

### `app/modules/accounts/services/guarantees.py`

Bank guarantee / LC / EMD / security deposit register (treasury-lite).

- `get(db: Session, bg_id: int, *, lock: bool=False)`: 
- `label(bg: BankGuarantee)`: 
- `create(db: Session, data: dict, user: User)`: 
- `update(db: Session, bg: BankGuarantee, data: dict, user: User)`: 
- `submit(db: Session, bg: BankGuarantee, user: User)`: 
- `mark_issued(db: Session, bg: BankGuarantee, *, instrument_number: str, issue_date: date, expiry_date: date \|…`: 
- `place_margin(db: Session, bg: BankGuarantee, *, posting_date: date, payment_mode: str, reference_no: str \| N…`: 
- `book_commission(db: Session, bg: BankGuarantee, *, amount: float, posting_date: date, payment_mode: str, refe…`: 
- `extend(db: Session, bg: BankGuarantee, *, new_expiry_date: date, new_claim_expiry_date: date \| None, reason:…`: 
- `release(db: Session, bg: BankGuarantee, *, release_date: date, reason: str, payment_mode: str, reference_no: …`: 
- `invoke(db: Session, bg: BankGuarantee, *, invoke_date: date, amount: float, reason: str, gl_account_id: int \…`: 
- `cancel(db: Session, bg: BankGuarantee, *, reason: str, user: User)`: 
- `reminder_reasons(bg: BankGuarantee, today: date)`: Sentences for today's reminder, or [] — 30/15/7/1 days before expiry
- `due_for_reminder(db: Session, today: date)`: 
- `default_claim_expiry(expiry: date \| None, claim_days: int \| None)`: 
- _9 private name(s) not listed_

### `app/modules/accounts/services/inventory.py`

Inventory accounting — periodic method (see FINANCE_STANDARDS_PLAN.md).

- `store_stock_snapshot(db: Session)`: Current on-hand quantity (incl. quarantine — it's still our stock) per
- `stock_value_summary(db: Session)`: 
- `create_valuation(db: Session, *, accounting_period: str, created_by_id: int, notes: str \| None=None)`: 
- `update_valuation_line(db: Session, *, line_id: int, quantity: float \| None, rate: float \| None)`: Physical-count correction on a draft.
- `post_valuation(db: Session, *, valuation_id: int, posted_by_id: int)`: 
- `cancel_valuation(db: Session, *, valuation_id: int, user_id: int, reason: str)`: Undoing a posted valuation needs two entries, because the original (on
- `load_valuation(db: Session, valuation_id: int)`: 
- `purchase_sales_impact(db: Session, *, from_date: date, to_date: date)`: Per item: quantity and value bought (posted purchase invoices) and sold

### `app/modules/accounts/services/key_date.py`

Key-date open items (SAP S_ALR_87012078 / 87012168 run for a past key date).

- `documents_as_of(db: Session, *, party_type: str, party_id: int \| None, as_of: date)`: Bills open on the key date, with the amount that was due then (no
- `credits_as_of(db: Session, *, party_type: str, party_id: int \| None, as_of: date)`: Receipts / payments on account, advances, unadjusted notes and JV
- _5 private name(s) not listed_

### `app/modules/accounts/services/ledgers.py`

Automatic account determination — which ledger a system posting uses.

- `ledger_for(db: Session, role: str)`: The ledger configured for `role`, else the seeded default code.
- `ledger_id_for(db: Session, role: str)`: 

### `app/modules/accounts/services/msme.py`

MSME supplier payments (MSMED Act 2006 sec. 15-16; Income-tax Act sec. 43B(h)).

- `clean_msme_fields(data: dict)`: Normalises / validates the MSME fields present in a vendor payload (in
- `check_vendor(v: Vendor)`: Cross-field MSME rules on the vendor as it will be saved.
- `limit_days(v: Vendor)`: Statutory payment limit: the agreed days (capped at 45), or 15 days
- `covered_by_43bh(v: Vendor)`: 
- `open_bill_alerts(db: Session, *, as_of: date \| None=None, warn_days: int=7)`: Open bills of MSME suppliers with the statutory pay-by date:
- `fy_end_for(fy_start_year: int)`: 
- `report_43bh(db: Session, *, fy_start_year: int)`: Sec. 43B(h) statement for the financial year starting 1 April
- _2 private name(s) not listed_

### `app/modules/accounts/services/notes.py`

Debit notes (to vendors — purchase returns) and credit notes (to

- `credit_note_deadline(invoice_date: date)`: CGST Act s.34(2): GST on a credit note can be reduced only if it's
- `create_party_note(db: Session, *, note_type: str, note_date: date, lines: list[dict], created_by_id: int \| N…`: 
- `post_party_note(db: Session, *, party_note_id: int, posted_by_id: int)`: 
- `cancel_party_note(db: Session, *, party_note_id: int, reason: str)`: 
- _1 private name(s) not listed_

### `app/modules/accounts/services/opening.py`

Opening balances — how figures from the previous system enter the books.

- `post_opening_balances(db: Session, *, as_of: date, ledger_lines: list[dict], vendor_bills: list[dict], custom…`: ledger_lines: [{gl_account_id, debit_amount, credit_amount}] for non-party ledgers.
- `release_opening_documents(db: Session, *, journal_entry_id: int, reason: str)`: Called when an Opening Balance voucher is reversed: its bill-wise open

### `app/modules/accounts/services/outstanding.py`

Accounts receivable / payable — party-wise outstanding, aging, statements.

- `aging_bucket(days_overdue: int)`: 
- `open_documents(db: Session, *, party_type: str, party_id: int \| None=None, as_of: date \| None=None)`: Unsettled posted invoices, oldest due first. With a past `as_of` (key
- `open_credits(db: Session, *, party_type: str, party_id: int \| None=None, as_of: date \| None=None)`: Advances and unadjusted notes waiting to be allocated (as they stood
- `open_advances(db: Session, *, party_type: str \| None=None, sales_order_id: int \| None=None, purchase_order_…`: Down payments (F-29 / F-48) not yet adjusted against an invoice, with
- `party_outstanding(db: Session, *, party_type: str, as_of: date \| None=None)`: 
- `party_statement(db: Session, *, party_type: str, party_id: int, from_date: date, to_date: date)`: Ledger of one party from journal lines tagged with it, with running
- `allocation_history(db: Session, *, target_type: str, target_id: int)`: 
- _2 private name(s) not listed_

### `app/modules/accounts/services/payment_runs.py`

F110-style payment runs: proposal -> approval -> execution -> bank file.

- `load(db: Session, proposal_id: int)`: 
- `build_proposal(db: Session, *, pay_by_date: date, bank_account_id: int, payment_mode: str, created_by_id: int…`: 
- `recompute_total(pp: PaymentProposal)`: 
- `update_line(db: Session, *, proposal_id: int, line_id: int, excluded: bool \| None=None, exclusion_reason: st…`: 
- `execute_proposal(db: Session, *, proposal_id: int, user_id: int, payment_date: date \| None=None)`: 
- `mask_account(account: str \| None)`: Last 4 digits only - enough to compare with the vendor's letter, never the number itself.
- `recently_changed(vendor: Vendor \| None, now: datetime \| None=None)`: 
- `has_pending_bank_change(vendor: Vendor \| None)`: 
- `ensure_no_pending_bank_change(db: Session, pp: PaymentProposal)`: FIN-11: a vendor whose bank details are waiting for approval can't be in a run going to approval - …
- `approval_context(db: Session, pp: PaymentProposal)`: What the approver must see about WHO gets paid (FIN-11): per vendor the account holder, masked acco…
- `snapshot_bank_details(db: Session, pp: PaymentProposal)`: Copy each vendor's bank details onto the run's non-excluded lines (called on every submit,
- `bank_file_rows(db: Session, pp: PaymentProposal)`: 
- _6 private name(s) not listed_

### `app/modules/accounts/services/po_match.py`

Line-level 3-way match (SAP MIRO per item: PO line / GR / invoice line).

- `tolerances(db: Session)`: 
- `received_by_po_item(db: Session, po)`: Accepted-and-kept quantity per PO line (stock / asset lines from the
- `invoiced_by_po_item(db: Session, po_item_ids: set[int], exclude_invoice_id: int \| None=None)`: 
- `assign_po_lines(po, lines: list[dict])`: Every line of a PO invoice must name its PO line. On a single-line PO
- `match_lines(db: Session, po, lines: list[dict], *, exclude_invoice_id: int \| None=None)`: Per-PO-line match of invoice `lines` (dicts with po_item_id, quantity,
- _2 private name(s) not listed_

### `app/modules/accounts/services/profit_centers.py`

Profit centre accounting (SAP EC-PCA: KE51-KE53 master, KE5Z line items,

- `label(pc: ProfitCenter \| None)`: 
- `is_valid_on(pc: ProfitCenter, on: date)`: 
- `check_postable(pc: ProfitCenter \| None, on: date, where: str, pc_id: int \| None=None)`: 
- `derive_for_lines(db: Session, entry: JournalEntry, lines: list[dict])`: Profit centre per line, in order. Explicit ids are validated (ValueError
- `validate_master(db: Session, data: dict, existing: ProfitCenter \| None=None)`: 
- `set_default(db: Session, pc: ProfitCenter)`: Only one company default.
- `usage_count(db: Session, pc_id: int)`: 
- `rederive(db: Session, *, from_date: date \| None=None, to_date: date \| None=None)`: Fills the profit centre on posted lines that have none (lines posted
- `profit_center_pl(db: Session, *, from_date: date \| None=None, to_date: date \| None=None, group_by: str='pro…`: P&L by profit centre, by plant or by business line. Columns are the
- `profit_center_line_items(db: Session, *, profit_center_id: int \| None, from_date: date \| None=None, to_date…`: KE5Z: posted lines of one profit centre (None = unassigned).
- _3 private name(s) not listed_

### `app/modules/accounts/services/profitability.py`

Profitability analysis (SAP CO-PA KE30 report / KE24 line items):

- `order_profitability(db: Session, *, group_by: str='sales_order', from_date: date \| None=None, to_date: date …`: 
- `profitability_line_items(db: Session, *, group_by: str, key: str \| None, from_date: date \| None=None, to_da…`: KE24: the revenue and cost items behind one report row.
- _8 private name(s) not listed_

### `app/modules/accounts/services/project_budget.py`

Finance budgets linked to projects (2026-10-27).

- `budget_options(db: Session, *, keep_id: int \| None=None)`: Open Finance budgets no other project holds (plus `keep_id`, the
- `check_linkable(db: Session, internal_order_id: int, *, keep_id: int \| None=None)`: The budget to link, or ValueError with the reason and the fix.
- `can_see_ledger(user)`: Ledger accounts and voucher lines behind a budget are Finance data: shown only to users
- `check_unlinkable(db: Session, io: InternalOrder)`: ValueError when spend is already booked on the budget — moving the
- `budget_spend(db: Session, internal_order_id: int \| None, *, ledger_detail: bool=True)`: Budget / committed / actual / available for the project's budget, its
- _1 private name(s) not listed_

### `app/modules/accounts/services/proof.py`

Supporting documents (voucher proof) on Finance documents.

- `proof_count(db: Session, entity_type: str, entity_id: int)`: 
- `proof_counts(db: Session, entity_type: str, ids: list[int])`: 
- `ensure_vendor_invoice_proof(db: Session, inv)`: A purchase invoice can't be submitted or posted without the vendor's
- `ensure_journal_proof(db: Session, entry)`: A manual journal can't be submitted or posted without its working /
- `payment_proof_required(db: Session, payment_type: str, amount: float)`: 
- `staged_payment_files(db: Session, ids: list[int], user_id: int)`: The files this user staged for a payment voucher they are about to

### `app/modules/accounts/services/tax_depreciation.py`

Parallel tax depreciation (Income-tax Act 1961, Sec 32 + Rule 5) and the

- `fy_bounds(db: Session, fy_code: str)`: 
- `original_cost(db: Session, a: FixedAsset)`: 
- `block_schedule(db: Session, block: ITAssetBlock, fy: fiscal.FiscalYear)`: Walks forward from the earliest year the block has a stored opening
- `it_depreciation_schedule(db: Session, *, fy_code: str)`: 
- `book_value_as_of(db: Session, a: FixedAsset, as_of: date)`: Schedule II net book value of one asset on a date, from the posted
- `deferred_tax(db: Session, *, fy_code: str, tax_rate_pct: float \| None=None)`: Timing difference per block at FY end: book WDV (Schedule II) minus
- _6 private name(s) not listed_

### `app/modules/accounts/services/vendor_contacts.py`

A vendor's contact people (owner, 2026-12-01): several people, each with several phones and emails.

- `clean_contacts(raw)`: Trimmed contacts with blank rows dropped; 422 with the contact, the reason and the fix on bad input.
- `apply_contacts(data: dict)`: Payload with "contacts": clean them and copy the main (first) contact into the single-value columns.
- `contacts_of(v)`: The vendor's contacts; a vendor saved before the field shows its single contact as one entry.
- `main_contact_changed_alone(v)`: contact_* were edited where only the single values are shown (Finance › Vendors, import): put them …
- _2 private name(s) not listed_

### `app/modules/accounts/services/vendor_referral.py`

Vendor 'Referred by' rules and creator/referrer display names — one place,

- `clean_referral(db: Session, data: dict, current: Vendor \| None=None)`: Validate + normalise the referral fields inside `data` (in place).
- `user_names(db: Session, ids)`: 
- `vendor_people(db: Session, vendors: list[Vendor])`: created_by_name / referred_by_label per vendor id, in one user query.
- `people_for(v: Vendor, names: dict[int, str])`: 
- _1 private name(s) not listed_

### `app/modules/accounts/services/vendor_usage.py`

Is a vendor used anywhere? Decides whether the shared vendor master row

- `vendor_usage(db: Session, vendor_id: int)`: Where the vendor is used, as plain labels (empty = safe to delete).
- `vendor_in_use_message(name: str, used_in: list[str])`: 
- _1 private name(s) not listed_

### `app/modules/accounts/services/vouchers.py`

Payment, receipt and contra vouchers, and bill-wise allocation.

- `create_voucher(db: Session, *, payment_type: str, bank_account_id: int, amount: float, payment_mode: str, pay…`: Records a voucher. Posted at once, or — hold_for_approval — kept as
- `voucher_deductions(db: Session, payment_id: int)`: 
- `deduction_total(db: Session, payment_id: int, *, exclude_reasons: tuple[str, ...]=())`: 
- `post_held_voucher(db: Session, *, payment_id: int, posted_by_id: int \| None, approved_by_id: int \| None=Non…`: Posts a recorded voucher: builds its journal from the stored row
- `reject_held_voucher(db: Session, *, payment_id: int, reason: str, user_id: int)`: 
- `write_off(db: Session, *, target_type: str, target_id: int, amount: float, reason: str, write_off_date: date,…`: Standalone write-off of what is left on one invoice (no cash) — the
- `cancel_write_off(db: Session, *, adjustment_id: int, reason: str, user_id: int)`: 
- `journal_line_available(db: Session, line_id: int)`: A manual JV line that can clear a party's bill: (line, amount still
- `allocate(db: Session, *, source_type: str, source_id: int, target_type: str, target_id: int, amount: float, a…`: amount is INR. For a foreign bill settled by a voucher in the same
- `apply_so_advance_recovery(db: Session, *, ar_transaction_id: int, user_id: int \| None=None)`: F-39 down-payment clearing proposed by the SO: when a posted invoice
- `remove_allocation(db: Session, *, allocation_id: int, user_id: int \| None=None)`: 
- `cancel_voucher(db: Session, *, payment_id: int, reason: str, user_id: int, cancel_date: date \| None=None)`: 
- `allocations_for(db: Session, *, source_type: str \| None=None, source_id: int \| None=None, target_type: str …`: 
- `load_voucher(db: Session, payment_id: int)`: 
- _12 private name(s) not listed_

### `app/modules/accounts/settings.py`

Finance → Settings on the shared settings framework

- `get_setting(db, key: str)`: 

