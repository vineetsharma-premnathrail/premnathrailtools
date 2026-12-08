# Database dictionary: accounts

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


57 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `account_determinations`

Model: `AccountDetermination`. Which ledger the system uses for one LEDGER_ROLES role. One row per

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `role` | VARCHAR(40) | NN U |  |  |
| `gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `account_groups`

Model: `AccountGroup`. A node in the chart-of-accounts tree (Tally's "group", SAP's account

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(20) | NN U |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `parent_id` | INTEGER |  |  | account_groups.id |
| `nature` | VARCHAR(20) | NN |  |  |
| `schedule_iii_head` | VARCHAR(40) | NN |  |  |
| `affects_gross_profit` | BOOLEAN | NN | False |  |
| `sequence` | INTEGER | NN | 0 |  |
| `is_system` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `accounts_asset_retirements`

Model: `AssetRetirement`. One retirement of all or part of an asset. The journal (Dr accumulated

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `fixed_asset_id` | INTEGER | NN |  | accounts_fixed_assets.id |
| `retirement_date` | DATE | NN |  |  |
| `retirement_type` | VARCHAR(10) | NN |  |  |
| `retire_percent` | NUMERIC(7, 3) | NN |  |  |
| `retire_quantity` | NUMERIC(18, 4) |  |  |  |
| `catch_up_depreciation` | NUMERIC(18, 2) | NN | 0 |  |
| `retired_cost` | NUMERIC(18, 2) | NN |  |  |
| `retired_accumulated_depreciation` | NUMERIC(18, 2) | NN | 0 |  |
| `sale_value` | NUMERIC(18, 2) | NN | 0 |  |
| `gain_loss` | NUMERIC(18, 2) | NN | 0 |  |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `gst_rate` | NUMERIC(7, 3) |  |  |  |
| `hsn_sac_code` | VARCHAR(10) |  |  |  |
| `ar_transaction_id` | INTEGER |  |  | ar_transactions.id |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `reason` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | posted |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_asset_retirements_fixed_asset_id` (fixed_asset_id)

## `accounts_attachments`

Model: `FinanceAttachment`. A supporting document (voucher proof) on a Finance document: the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entity_type` | VARCHAR(20) | NN |  |  |
| `entity_id` | INTEGER |  |  |  |
| `doc_type` | VARCHAR(20) | NN | other |  |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_by_name` | VARCHAR(150) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_accounts_attachments_entity_id` (entity_id); `ix_accounts_attachments_entity_type` (entity_type)

## `accounts_bank_guarantee_events`

Model: `BankGuaranteeEvent`. History of one instrument: issue, each extension (old -> new expiry),

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `guarantee_id` | INTEGER | NN |  | accounts_bank_guarantees.id |
| `event_type` | VARCHAR(20) | NN |  |  |
| `event_date` | DATE | NN |  |  |
| `amount` | NUMERIC(18, 2) |  |  |  |
| `old_expiry_date` | DATE |  |  |  |
| `new_expiry_date` | DATE |  |  |  |
| `old_claim_expiry_date` | DATE |  |  |  |
| `new_claim_expiry_date` | DATE |  |  |  |
| `payment_transaction_id` | INTEGER |  |  | payment_transactions.id |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_bank_guarantee_events_guarantee_id` (guarantee_id)

## `accounts_bank_guarantees`

Model: `BankGuarantee`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bg_number` | VARCHAR(40) | NN U |  |  |
| `direction` | VARCHAR(10) | NN | issued |  |
| `instrument_type` | VARCHAR(20) | NN |  |  |
| `instrument_form` | VARCHAR(20) | NN | bank_guarantee |  |
| `instrument_number` | VARCHAR(80) |  |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `bank_account_id` | INTEGER |  |  | bank_accounts.id |
| `issuing_bank_name` | VARCHAR(150) |  |  |  |
| `issuing_bank_branch` | VARCHAR(150) |  |  |  |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `sales_order_id` | INTEGER |  |  | sales_orders.id |
| `tender_id` | INTEGER |  |  | crm_tenders.id |
| `purchase_order_id` | INTEGER |  |  | p2p_purchase_orders.id |
| `counterparty_name` | VARCHAR(255) |  |  |  |
| `amount` | NUMERIC(18, 2) | NN |  |  |
| `currency` | VARCHAR(10) | NN | INR |  |
| `issue_date` | DATE |  |  |  |
| `expiry_date` | DATE |  |  |  |
| `claim_expiry_date` | DATE |  |  |  |
| `margin_percent` | NUMERIC(7, 3) |  |  |  |
| `margin_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `margin_status` | VARCHAR(20) | NN | none |  |
| `margin_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `commission_rate` | NUMERIC(7, 3) |  |  |  |
| `commission_total` | NUMERIC(18, 2) | NN | 0 |  |
| `purpose` | VARCHAR(300) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `document_name` | VARCHAR(255) |  |  |  |
| `document_path` | VARCHAR(1000) |  |  |  |
| `closed_on` | DATE |  |  |  |
| `invoked_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `closure_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `approved_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_bank_guarantees_bg_number` (bg_number) unique; `ix_accounts_bank_guarantees_customer_id` (customer_id); `ix_accounts_bank_guarantees_sales_order_id` (sales_order_id); `ix_accounts_bank_guarantees_status` (status); `ix_accounts_bank_guarantees_tender_id` (tender_id); `ix_accounts_bank_guarantees_vendor_id` (vendor_id)

## `accounts_bank_statement_lines`

Model: `BankStatementLine`. One row of a bank statement. debit = money out of our account,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `statement_id` | INTEGER | NN |  | accounts_bank_statements.id |
| `bank_account_id` | INTEGER | NN |  | bank_accounts.id |
| `bank_reconciliation_id` | INTEGER | NN |  | bank_reconciliations.id |
| `line_number` | INTEGER | NN |  |  |
| `txn_date` | DATE |  |  |  |
| `value_date` | DATE | NN |  |  |
| `description` | TEXT |  |  |  |
| `reference` | VARCHAR(120) |  |  |  |
| `cheque_number` | VARCHAR(50) |  |  |  |
| `debit` | NUMERIC(18, 2) | NN | 0 |  |
| `credit` | NUMERIC(18, 2) | NN | 0 |  |
| `balance` | NUMERIC(18, 2) |  |  |  |
| `dedup_key` | VARCHAR(64) | NN |  |  |
| `match_status` | VARCHAR(20) | NN | unmatched |  |
| `match_method` | VARCHAR(20) |  |  |  |
| `matched_payments` | JSON |  |  |  |
| `booked_payment_id` | INTEGER |  |  | payment_transactions.id |
| `matched_by_id` | INTEGER |  |  | users.id |
| `matched_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_bank_statement_lines_bank_account_id` (bank_account_id); `ix_accounts_bank_statement_lines_bank_reconciliation_id` (bank_reconciliation_id); `ix_accounts_bank_statement_lines_dedup_key` (dedup_key); `ix_accounts_bank_statement_lines_statement_id` (statement_id)

## `accounts_bank_statements`

Model: `BankStatement`. One uploaded statement file for one bank account, read through a coded

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bank_account_id` | INTEGER | NN |  | bank_accounts.id |
| `bank_reconciliation_id` | INTEGER | NN |  | bank_reconciliations.id |
| `statement_format` | VARCHAR(30) | NN |  |  |
| `file_name` | VARCHAR(255) |  |  |  |
| `from_date` | DATE |  |  |  |
| `to_date` | DATE |  |  |  |
| `opening_balance` | NUMERIC(18, 2) |  |  |  |
| `closing_balance` | NUMERIC(18, 2) |  |  |  |
| `line_count` | INTEGER | NN | 0 |  |
| `skipped_duplicates` | INTEGER | NN | 0 |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_bank_statements_bank_account_id` (bank_account_id); `ix_accounts_bank_statements_bank_reconciliation_id` (bank_reconciliation_id)

## `accounts_cash_forecast_items`

Model: `CashForecastItem`. A planned cash flow entered by Finance (salaries, GST, loan EMIs...).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `direction` | VARCHAR(10) | NN |  |  |
| `category` | VARCHAR(30) | NN |  |  |
| `description` | VARCHAR(255) | NN |  |  |
| `amount` | NUMERIC(18, 2) | NN |  |  |
| `expected_date` | DATE | NN |  |  |
| `recurrence` | VARCHAR(10) | NN | none |  |
| `end_date` | DATE |  |  |  |
| `bank_account_id` | INTEGER |  |  | bank_accounts.id |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `accounts_collection_notes`

Model: `AccountsCollectionNote`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `customer_id` | INTEGER | NN |  | crm_organizations.id |
| `ar_transaction_id` | INTEGER |  |  | ar_transactions.id |
| `note_type` | VARCHAR(20) | NN |  |  |
| `note_date` | DATE | NN |  |  |
| `contact_person` | VARCHAR(150) |  |  |  |
| `remarks` | TEXT | NN |  |  |
| `promised_date` | DATE |  |  |  |
| `promised_amount` | NUMERIC(18, 2) |  |  |  |
| `promise_status` | VARCHAR(20) |  |  |  |
| `promise_received` | NUMERIC(18, 2) |  |  |  |
| `follow_up_date` | DATE |  |  |  |
| `follow_up_reminded_on` | DATE |  |  |  |
| `dunning_letter_id` | INTEGER |  |  | accounts_dunning_letters.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_collection_notes_ar_transaction_id` (ar_transaction_id); `ix_accounts_collection_notes_customer_id` (customer_id); `ix_accounts_collection_notes_follow_up_date` (follow_up_date)

## `accounts_credit_releases`

Model: `AccountsCreditRelease`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `release_number` | VARCHAR(30) | NN U |  |  |
| `customer_id` | INTEGER | NN |  | crm_organizations.id |
| `sales_order_id` | INTEGER |  |  | sales_orders.id |
| `checkpoint` | VARCHAR(20) | NN |  |  |
| `status` | VARCHAR(20) | NN | pending_approval |  |
| `credit_limit` | NUMERIC(18, 2) |  |  |  |
| `exposure` | NUMERIC(18, 2) | NN | 0 |  |
| `overdue_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `max_days_overdue` | INTEGER | NN | 0 |  |
| `block_reasons` | TEXT | NN |  |  |
| `request_reason` | TEXT | NN |  |  |
| `requested_by_id` | INTEGER |  |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_comment` | TEXT |  |  |  |
| `valid_until` | DATE |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_credit_releases_customer_id` (customer_id); `ix_accounts_credit_releases_release_number` (release_number) unique; `ix_accounts_credit_releases_sales_order_id` (sales_order_id)

## `accounts_currencies`

Model: `Currency`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(3) | NN U |  |  |
| `name` | VARCHAR(80) | NN |  |  |
| `symbol` | VARCHAR(8) |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `accounts_depreciation_run_lines`

Model: `DepreciationRunLine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `depreciation_run_id` | INTEGER | NN |  | accounts_depreciation_runs.id |
| `fixed_asset_id` | INTEGER | NN |  | accounts_fixed_assets.id |
| `amount` | NUMERIC(18, 2) | NN |  |  |
| `book_value_before` | NUMERIC(18, 2) | NN |  |  |
| `days` | INTEGER | NN | 0 |  |
| `previous_depreciated_up_to` | DATE |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_depreciation_run_lines_depreciation_run_id` (depreciation_run_id); `ix_accounts_depreciation_run_lines_fixed_asset_id` (fixed_asset_id)

## `accounts_depreciation_runs`

Model: `DepreciationRun`. One month's depreciation across every active asset. At most one

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `accounting_period` | VARCHAR(7) | NN |  |  |
| `run_date` | DATE | NN |  |  |
| `total_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `status` | VARCHAR(20) | NN | posted |  |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_depreciation_runs_accounting_period` (accounting_period); `uq_depreciation_run_one_posted_per_period` (accounting_period) unique

## `accounts_disputes`

Model: `AccountsDispute`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `dispute_number` | VARCHAR(30) | NN U |  |  |
| `customer_id` | INTEGER | NN |  | crm_organizations.id |
| `ar_transaction_id` | INTEGER | NN |  | ar_transactions.id |
| `disputed_amount` | NUMERIC(18, 2) | NN |  |  |
| `reason` | VARCHAR(20) | NN |  |  |
| `description` | TEXT | NN |  |  |
| `status` | VARCHAR(30) | NN | open |  |
| `raised_on` | DATE | NN |  |  |
| `owner_user_id` | INTEGER |  |  | users.id |
| `customer_complaint_id` | INTEGER |  |  |  |
| `resolved_on` | DATE |  |  |  |
| `resolved_by_id` | INTEGER |  |  | users.id |
| `resolution_note` | TEXT |  |  |  |
| `party_note_id` | INTEGER |  |  | accounts_party_notes.id |
| `settlement_adjustment_id` | INTEGER |  |  | accounts_settlement_adjustments.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_disputes_ar_transaction_id` (ar_transaction_id); `ix_accounts_disputes_customer_id` (customer_id); `ix_accounts_disputes_dispute_number` (dispute_number) unique; `ix_accounts_disputes_status` (status)

## `accounts_dunning_letters`

Model: `AccountsDunningLetter`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `letter_number` | VARCHAR(30) | NN U |  |  |
| `customer_id` | INTEGER | NN |  | crm_organizations.id |
| `letter_date` | DATE | NN |  |  |
| `as_of` | DATE | NN |  |  |
| `dunning_level` | INTEGER | NN |  |  |
| `total_overdue` | NUMERIC(18, 2) | NN | 0 |  |
| `items` | JSON | NN | fn |  |
| `status` | VARCHAR(20) | NN | issued |  |
| `cancelled_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_dunning_letters_customer_id` (customer_id); `ix_accounts_dunning_letters_letter_number` (letter_number) unique

## `accounts_exchange_rates`

Model: `ExchangeRate`. 1 unit of `currency` = `rate` INR, from `rate_date` until the next

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `currency` | VARCHAR(3) | NN |  |  |
| `rate_date` | DATE | NN |  |  |
| `rate_type` | VARCHAR(10) | NN | bank |  |
| `rate` | NUMERIC(18, 6) | NN |  |  |
| `source` | VARCHAR(100) |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_exchange_rates_currency` (currency)

## `accounts_fixed_assets`

Model: `FixedAsset`. Fixed-asset register entry. The purchase itself is booked through a

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `asset_code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `description` | TEXT |  |  |  |
| `asset_gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `accumulated_depreciation_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `depreciation_expense_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `vendor_invoice_id` | INTEGER |  |  | vendor_invoices.id |
| `location` | VARCHAR(150) |  |  |  |
| `purchase_date` | DATE | NN |  |  |
| `put_to_use_date` | DATE | NN |  |  |
| `cost` | NUMERIC(18, 2) | NN |  |  |
| `residual_value` | NUMERIC(18, 2) | NN | 0 |  |
| `depreciation_method` | VARCHAR(10) | NN | slm |  |
| `useful_life_months` | INTEGER |  |  |  |
| `wdv_rate_pct` | NUMERIC(7, 3) |  |  |  |
| `opening_accumulated_depreciation` | NUMERIC(18, 2) | NN | 0 |  |
| `accumulated_depreciation` | NUMERIC(18, 2) | NN | 0 |  |
| `depreciated_up_to` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | active |  |
| `disposal_date` | DATE |  |  |  |
| `disposal_proceeds` | NUMERIC(18, 2) |  |  |  |
| `disposal_journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `vendor_invoice_line_id` | INTEGER |  |  | vendor_invoice_lines.id |
| `internal_order_id` | INTEGER |  |  | internal_orders.id |
| `capitalisation_journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `quantity` | NUMERIC(18, 4) | NN | 1 |  |
| `original_cost` | NUMERIC(18, 2) |  |  |  |
| `it_block_id` | INTEGER |  |  | accounts_it_asset_blocks.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_fixed_assets_internal_order_id` (internal_order_id); `ix_accounts_fixed_assets_it_block_id` (it_block_id); `ix_accounts_fixed_assets_vendor_invoice_line_id` (vendor_invoice_line_id)

## `accounts_fx_revaluations`

Model: `FxRevaluation`. One month-end revaluation (F.05). Its journal is posted on the last

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `accounting_period` | VARCHAR(7) | NN |  |  |
| `revaluation_date` | DATE | NN |  |  |
| `rates` | JSON |  |  |  |
| `lines` | JSON |  |  |  |
| `total_gain` | NUMERIC(18, 2) | NN | 0 |  |
| `total_loss` | NUMERIC(18, 2) | NN | 0 |  |
| `status` | VARCHAR(20) | NN | posted |  |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `reversal_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_fx_revaluations_accounting_period` (accounting_period); `uq_fx_revaluation_one_posted_per_period` (accounting_period) unique

## `accounts_it_asset_blocks`

Model: `ITAssetBlock`. A block of assets under the Income-tax Act (Sec 2(11), Rule 5 /

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(20) | NN U |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `rate_pct` | NUMERIC(7, 3) | NN |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `accounts_it_block_balances`

Model: `ITBlockBalance`. Opening tax WDV of a block for a financial year, entered once (from

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `block_id` | INTEGER | NN |  | accounts_it_asset_blocks.id |
| `fy_code` | VARCHAR(20) | NN |  |  |
| `opening_wdv` | NUMERIC(18, 2) | NN | 0 |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_it_block_balances_block_id` (block_id)

## `accounts_number_series`

Model: `NumberSeries`. Last number issued per series key ("JV/2026-27", "SI/2026-27", ...).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `series_key` | VARCHAR(40) | NN U |  |  |
| `last_number` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `accounts_party_note_lines`

Model: `PartyNoteLine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `party_note_id` | INTEGER | NN |  | accounts_party_notes.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `line_number` | INTEGER | NN |  |  |
| `description` | VARCHAR(300) | NN |  |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `hsn_sac_code` | VARCHAR(20) |  |  |  |
| `quantity` | NUMERIC(18, 4) | NN | 1 |  |
| `uom` | VARCHAR(20) |  |  |  |
| `rate` | NUMERIC(18, 4) | NN | 0 |  |
| `discount_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `taxable_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gst_rate` | NUMERIC(7, 3) | NN | 0 |  |
| `cgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `sgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `igst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `internal_order_id` | INTEGER |  |  | internal_orders.id |

Indexes: `ix_accounts_party_note_lines_internal_order_id` (internal_order_id); `ix_accounts_party_note_lines_party_note_id` (party_note_id)

## `accounts_party_notes`

Model: `PartyNote`. A debit note (vendor side) or credit note (customer side). Posts the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `note_number` | VARCHAR(50) | NN U |  |  |
| `note_type` | VARCHAR(20) | NN |  |  |
| `note_date` | DATE | NN |  |  |
| `reason` | VARCHAR(30) | NN | return |  |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `vendor_invoice_id` | INTEGER |  |  | vendor_invoices.id |
| `ar_transaction_id` | INTEGER |  |  | ar_transactions.id |
| `party_gstin` | VARCHAR(20) |  |  |  |
| `place_of_supply_state_code` | VARCHAR(2) |  |  |  |
| `is_interstate` | BOOLEAN | NN | False |  |
| `taxable_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `cgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `sgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `igst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `round_off` | NUMERIC(18, 2) | NN | 0 |  |
| `total_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `unadjusted_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `narration` | TEXT |  |  |  |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `status` | VARCHAR(20) | NN | pending |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_party_notes_note_number` (note_number) unique

## `accounts_payment_proposal_lines`

Model: `PaymentProposalLine`. One due vendor bill in a run. amount = cash to pay; discount_amount =

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `proposal_id` | INTEGER | NN |  | accounts_payment_proposals.id |
| `vendor_id` | INTEGER | NN |  | vendors.id |
| `vendor_invoice_id` | INTEGER | NN |  | vendor_invoices.id |
| `due_date` | DATE |  |  |  |
| `amount_due` | NUMERIC(18, 2) | NN | 0 |  |
| `credit_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `discount_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `amount` | NUMERIC(18, 2) | NN | 0 |  |
| `excluded` | BOOLEAN | NN | False |  |
| `exclusion_reason` | VARCHAR(300) |  |  |  |
| `payment_transaction_id` | INTEGER |  |  | payment_transactions.id |
| `beneficiary_name` | VARCHAR(200) |  |  |  |
| `beneficiary_account` | VARCHAR(50) |  |  |  |
| `beneficiary_ifsc` | VARCHAR(20) |  |  |  |
| `beneficiary_bank` | VARCHAR(200) |  |  |  |
| `bank_snapshot_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_payment_proposal_lines_proposal_id` (proposal_id)

## `accounts_payment_proposals`

Model: `PaymentProposal`. SAP F110-style payment run: the vendor bills due by `pay_by_date`,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `proposal_number` | VARCHAR(50) | NN U |  |  |
| `run_date` | DATE | NN |  |  |
| `pay_by_date` | DATE | NN |  |  |
| `bank_account_id` | INTEGER | NN |  | bank_accounts.id |
| `payment_mode` | VARCHAR(20) | NN | neft |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `total_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `approved_by_id` | INTEGER |  |  | users.id |
| `executed_by_id` | INTEGER |  |  | users.id |
| `executed_at` | DATETIME |  |  |  |
| `rejection_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_payment_proposals_proposal_number` (proposal_number) unique

## `accounts_settlement_adjustments`

Model: `SettlementAdjustment`. A deduction or write-off that settles part of one invoice without cash.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `payment_transaction_id` | INTEGER |  |  | payment_transactions.id |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `target_type` | VARCHAR(20) | NN |  |  |
| `target_id` | INTEGER | NN |  |  |
| `reason` | VARCHAR(30) | NN |  |  |
| `gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `amount` | NUMERIC(18, 2) | NN |  |  |
| `adjustment_date` | DATE | NN |  |  |
| `remarks` | VARCHAR(300) |  |  |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_accounts_settlement_adjustments_payment_transaction_id` (payment_transaction_id); `ix_accounts_settlement_adjustments_target_id` (target_id)

## `ar_transaction_lines`

Model: `ARTransactionLine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ar_transaction_id` | INTEGER | NN |  | ar_transactions.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `line_number` | INTEGER | NN |  |  |
| `description` | VARCHAR(300) | NN |  |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `hsn_sac_code` | VARCHAR(20) |  |  |  |
| `quantity` | NUMERIC(18, 4) | NN | 1 |  |
| `uom` | VARCHAR(20) |  |  |  |
| `rate` | NUMERIC(18, 4) | NN | 0 |  |
| `discount_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `taxable_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gst_rate` | NUMERIC(7, 3) | NN | 0 |  |
| `cgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `sgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `igst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `internal_order_id` | INTEGER |  |  | internal_orders.id |

Indexes: `ix_ar_transaction_lines_ar_transaction_id` (ar_transaction_id); `ix_ar_transaction_lines_internal_order_id` (internal_order_id)

## `ar_transactions`

Model: `ARTransaction`. A sales (tax) invoice we raise to a customer (CRM Organization).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `invoice_number` | VARCHAR(50) | NN U |  |  |
| `customer_id` | INTEGER | NN |  | crm_organizations.id |
| `invoice_date` | DATE | NN |  |  |
| `due_date` | DATE | NN |  |  |
| `customer_gstin` | VARCHAR(20) |  |  |  |
| `place_of_supply_state_code` | VARCHAR(2) |  |  |  |
| `is_interstate` | BOOLEAN | NN | False |  |
| `cgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `sgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `igst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `invoice_amount` | NUMERIC(18, 2) | NN |  |  |
| `gst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `discount_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `round_off` | NUMERIC(18, 2) | NN | 0 |  |
| `total_amount` | NUMERIC(18, 2) | NN |  |  |
| `revenue_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `billing_address` | TEXT |  |  |  |
| `shipping_address` | TEXT |  |  |  |
| `customer_po_number` | VARCHAR(100) |  |  |  |
| `customer_po_date` | DATE |  |  |  |
| `narration` | TEXT |  |  |  |
| `irn` | VARCHAR(64) |  |  |  |
| `ack_no` | VARCHAR(30) |  |  |  |
| `ack_date` | DATE |  |  |  |
| `eway_bill_no` | VARCHAR(20) |  |  |  |
| `eway_bill_date` | DATE |  |  |  |
| `vehicle_no` | VARCHAR(20) |  |  |  |
| `reference_type` | VARCHAR(30) |  |  |  |
| `reference_id` | INTEGER |  |  |  |
| `amount_received` | NUMERIC(18, 2) | NN | 0 |  |
| `amount_due` | NUMERIC(18, 2) | NN | 0 |  |
| `collection_status` | VARCHAR(20) | NN | pending |  |
| `dunning_level` | INTEGER | NN | 0 |  |
| `currency` | VARCHAR(3) | NN | INR |  |
| `exchange_rate` | NUMERIC(18, 6) | NN | 1 |  |
| `amount_fc` | NUMERIC(18, 2) |  |  |  |
| `amount_due_fc` | NUMERIC(18, 2) |  |  |  |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `status` | VARCHAR(20) | NN | pending |  |
| `cancelled_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_ar_transactions_invoice_number` (invoice_number) unique

## `bank_accounts`

Model: `BankAccount`. A company bank or cash account, always linked to its own GL ledger.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `account_kind` | VARCHAR(10) | NN | bank |  |
| `bank_name` | VARCHAR(150) | NN |  |  |
| `account_no` | VARCHAR(50) | U |  |  |
| `account_holder_name` | VARCHAR(150) |  |  |  |
| `branch_name` | VARCHAR(150) |  |  |  |
| `ifsc_code` | VARCHAR(20) |  |  |  |
| `currency` | VARCHAR(10) |  | INR |  |
| `opening_balance` | NUMERIC(18, 2) | NN | 0 |  |
| `current_balance` | NUMERIC(18, 2) | NN | 0 |  |
| `gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `status` | VARCHAR(20) | NN | active |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `bank_reconciliations`

Model: `BankReconciliation`. A point-in-time comparison of a bank statement against this book's

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bank_account_id` | INTEGER | NN |  | bank_accounts.id |
| `statement_date` | DATE | NN |  |  |
| `statement_balance` | NUMERIC(18, 2) | NN |  |  |
| `book_balance` | NUMERIC(18, 2) | NN |  |  |
| `status` | VARCHAR(20) | NN | in_progress |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `completed_by_id` | INTEGER |  |  | users.id |
| `completed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `co_activity_rates`

Model: `CoActivityRate`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `activity_type` | VARCHAR(10) | NN |  |  |
| `workstation_id` | INTEGER |  |  | production_workstations.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `financial_year` | VARCHAR(10) | NN |  |  |
| `valid_from` | DATE | NN |  |  |
| `valid_to` | DATE |  |  |  |
| `fixed_rate` | NUMERIC(18, 4) | NN | 0 |  |
| `variable_rate` | NUMERIC(18, 4) | NN | 0 |  |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_co_activity_rates_activity_type` (activity_type); `ix_co_activity_rates_cost_center_id` (cost_center_id); `ix_co_activity_rates_workstation_id` (workstation_id)

## `co_allocation_cycles`

Model: `CoAllocationCycle`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `method` | VARCHAR(20) | NN | distribution |  |
| `assessment_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `valid_from` | DATE |  |  |  |
| `valid_to` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | active |  |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `co_allocation_runs`

Model: `CoAllocationRun`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `cycle_id` | INTEGER | NN |  | co_allocation_cycles.id |
| `accounting_period` | VARCHAR(7) | NN |  |  |
| `status` | VARCHAR(20) | NN | posted |  |
| `total_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `reversal_journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `result` | JSON |  |  |  |
| `run_by_id` | INTEGER |  |  | users.id |
| `reversed_by_id` | INTEGER |  |  | users.id |
| `reversed_at` | DATETIME |  |  |  |
| `reversal_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_co_allocation_runs_accounting_period` (accounting_period); `ix_co_allocation_runs_cycle_id` (cycle_id)

## `co_allocation_segments`

Model: `CoAllocationSegment`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `cycle_id` | INTEGER | NN |  | co_allocation_cycles.id |
| `sequence` | INTEGER | NN | 1 |  |
| `name` | VARCHAR(150) | NN |  |  |
| `sender_cost_center_id` | INTEGER | NN |  | cost_centers.id |
| `sender_gl_account_ids` | JSON |  |  |  |
| `basis` | VARCHAR(20) | NN | fixed_percent |  |
| `activity_type` | VARCHAR(10) |  |  |  |
| `receivers` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_co_allocation_segments_cycle_id` (cycle_id)

## `co_costing_sheet_rates`

Model: `CoCostingSheetRate`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `valid_from` | DATE | NN |  |  |
| `valid_to` | DATE |  |  |  |
| `material_overhead_pct` | NUMERIC(7, 3) | NN | 0 |  |
| `labour_overhead_pct` | NUMERIC(7, 3) | NN | 0 |  |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_co_costing_sheet_rates_branch_id` (branch_id)

## `co_overhead_run_lines`

Model: `CoOverheadRunLine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `run_id` | INTEGER | NN |  | co_overhead_runs.id |
| `work_order_id` | INTEGER | NN |  | production_work_orders.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `costing_sheet_rate_id` | INTEGER |  |  | co_costing_sheet_rates.id |
| `material_base` | NUMERIC(18, 2) | NN | 0 |  |
| `labour_base` | NUMERIC(18, 2) | NN | 0 |  |
| `material_overhead_pct` | NUMERIC(7, 3) | NN | 0 |  |
| `labour_overhead_pct` | NUMERIC(7, 3) | NN | 0 |  |
| `material_overhead` | NUMERIC(18, 2) | NN | 0 |  |
| `labour_overhead` | NUMERIC(18, 2) | NN | 0 |  |
| `amount` | NUMERIC(18, 2) | NN | 0 |  |
| `cost_posting_id` | INTEGER |  |  | production_order_cost_postings.id |
| `reversal_posting_id` | INTEGER |  |  | production_order_cost_postings.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_co_overhead_run_lines_run_id` (run_id); `ix_co_overhead_run_lines_work_order_id` (work_order_id)

## `co_overhead_runs`

Model: `CoOverheadRun`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `accounting_period` | VARCHAR(7) | NN |  |  |
| `status` | VARCHAR(20) | NN | posted |  |
| `total_overhead` | NUMERIC(18, 2) | NN | 0 |  |
| `run_by_id` | INTEGER |  |  | users.id |
| `reversed_by_id` | INTEGER |  |  | users.id |
| `reversed_at` | DATETIME |  |  |  |
| `reversal_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_co_overhead_runs_accounting_period` (accounting_period)

## `co_plan_lines`

Model: `CoPlanLine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `version_id` | INTEGER | NN |  | co_plan_versions.id |
| `cost_center_id` | INTEGER | NN |  | cost_centers.id |
| `gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `accounting_period` | VARCHAR(7) | NN |  |  |
| `amount` | NUMERIC(18, 2) | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_co_plan_lines_cost_center_id` (cost_center_id); `ix_co_plan_lines_version_id` (version_id)

## `co_plan_versions`

Model: `CoPlanVersion`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(20) | NN |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `financial_year` | VARCHAR(10) | NN |  |  |
| `version_type` | VARCHAR(20) | NN | original |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `is_primary` | BOOLEAN | NN | False |  |
| `copied_from_version_id` | INTEGER |  |  | co_plan_versions.id |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `locked_by_id` | INTEGER |  |  | users.id |
| `locked_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_co_plan_versions_financial_year` (financial_year)

## `gl_accounts`

Model: `GLAccount`. A ledger in the chart of accounts — the only thing a journal line can

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(20) | NN U |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `account_type` | VARCHAR(20) | NN |  |  |
| `group_id` | INTEGER |  |  | account_groups.id |
| `account_sub_type` | VARCHAR(100) |  |  |  |
| `currency` | VARCHAR(10) |  | INR |  |
| `status` | VARCHAR(20) | NN | active |  |
| `opening_balance` | NUMERIC(18, 2) |  | 0 |  |
| `is_posting_account` | BOOLEAN | NN | True |  |
| `is_control_account` | BOOLEAN | NN | False |  |
| `cost_object_required` | BOOLEAN | NN | False |  |
| `default_cost_center_id` | INTEGER |  |  | cost_centers.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_gl_accounts_group_id` (group_id)

## `gl_balances`

Model: `GLBalance`. One row per (gl_account, accounting_period) — kept current by

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `accounting_period` | VARCHAR(7) | NN |  |  |
| `opening_balance` | NUMERIC(18, 2) | NN | 0 |  |
| `total_debits` | NUMERIC(18, 2) | NN | 0 |  |
| `total_credits` | NUMERIC(18, 2) | NN | 0 |  |
| `closing_balance` | NUMERIC(18, 2) | NN | 0 |  |
| `is_locked` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_gl_balances_accounting_period` (accounting_period); `ix_gl_balances_gl_account_id` (gl_account_id)

## `gst_rates`

Model: `GSTRate`. GST rate master. The total rate is stored; intra-state supplies split

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rate` | NUMERIC(7, 3) | NN U |  |  |
| `description` | VARCHAR(200) |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `internal_orders`

Model: `InternalOrder`. A budgeted, time-bound spend tracker (capital project, maintenance

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `description` | TEXT |  |  |  |
| `order_type` | VARCHAR(20) | NN |  |  |
| `start_date` | DATE |  |  |  |
| `end_date` | DATE |  |  |  |
| `budgeted_amount` | NUMERIC(18, 2) |  |  |  |
| `gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `status` | VARCHAR(20) | NN | open |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `inventory_valuation_lines`

Model: `InventoryValuationLine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `inventory_valuation_id` | INTEGER | NN |  | inventory_valuations.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `item_code` | VARCHAR(50) |  |  |  |
| `item_name` | VARCHAR(300) | NN |  |  |
| `category` | VARCHAR(150) |  |  |  |
| `uom` | VARCHAR(20) |  |  |  |
| `quantity` | NUMERIC(18, 4) | NN | 0 |  |
| `rate` | NUMERIC(18, 4) | NN | 0 |  |
| `value` | NUMERIC(18, 2) | NN | 0 |  |
| `rate_source` | VARCHAR(20) | NN | moving_average |  |
| `line_kind` | VARCHAR(10) | NN | stock |  |
| `work_order_id` | INTEGER |  |  | production_work_orders.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_inventory_valuation_lines_inventory_valuation_id` (inventory_valuation_id)

## `inventory_valuations`

Model: `InventoryValuation`. Periodic inventory: the closing-stock figure for one period end.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `accounting_period` | VARCHAR(7) | NN |  |  |
| `valuation_date` | DATE | NN |  |  |
| `total_value` | NUMERIC(18, 2) | NN | 0 |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `notes` | TEXT |  |  |  |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `posted_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_inventory_valuations_accounting_period` (accounting_period)

## `journal_entries`

Model: `JournalEntry`. The only unit of double-entry posting in this module. Every later

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lock_version` | INTEGER | NN | 1 |  |
| `lock_changed_by_id` | INTEGER |  |  |  |
| `entry_number` | VARCHAR(50) | NN U |  |  |
| `voucher_type` | VARCHAR(20) | NN | journal |  |
| `financial_year` | VARCHAR(20) |  |  |  |
| `posting_date` | DATE | NN |  |  |
| `accounting_period` | VARCHAR(7) | NN |  |  |
| `posting_type` | VARCHAR(30) | NN | adjustment |  |
| `reference_document_type` | VARCHAR(50) |  |  |  |
| `reference_document_id` | INTEGER |  |  |  |
| `description` | TEXT |  |  |  |
| `total_debit` | NUMERIC(18, 2) | NN | 0 |  |
| `total_credit` | NUMERIC(18, 2) | NN | 0 |  |
| `status` | VARCHAR(20) | NN | posted |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `posted_by_id` | INTEGER |  |  | users.id |
| `reversal_date` | DATE |  |  |  |
| `reversal_reason` | TEXT |  |  |  |
| `reversed_by_id` | INTEGER |  |  | users.id |
| `auto_reverse_on` | DATE |  |  |  |
| `reverses_journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_journal_entries_accounting_period` (accounting_period); `ix_journal_entries_entry_number` (entry_number) unique; `ix_journal_entries_financial_year` (financial_year); `uq_je_one_gst_setoff_per_period` (accounting_period) unique; `uq_je_one_opening` (posting_type) unique; `uq_je_one_posting_per_document` (reference_document_type, reference_document_id) unique; `uq_je_one_reversal_per_entry` (reverses_journal_entry_id) unique; `uq_je_one_year_end_per_fy` (posting_date) unique

## `journal_entry_lines`

Model: `JournalEntryLine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `journal_entry_id` | INTEGER | NN |  | journal_entries.id |
| `line_number` | INTEGER | NN |  |  |
| `gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `internal_order_id` | INTEGER |  |  | internal_orders.id |
| `profit_center_id` | INTEGER |  |  | profit_centers.id |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `debit_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `credit_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `due_date` | DATE |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_journal_entry_lines_profit_center_id` (profit_center_id)

## `payment_allocations`

Model: `PaymentAllocation`. Bill-wise settlement: `amount` of a source (a payment/receipt voucher,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `source_type` | VARCHAR(20) | NN |  |  |
| `source_id` | INTEGER | NN |  |  |
| `target_type` | VARCHAR(20) | NN |  |  |
| `target_id` | INTEGER | NN |  |  |
| `amount` | NUMERIC(18, 2) | NN |  |  |
| `allocation_date` | DATE | NN |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `source_amount` | NUMERIC(18, 2) |  |  |  |
| `amount_fc` | NUMERIC(18, 2) |  |  |  |
| `fx_difference` | NUMERIC(18, 2) |  |  |  |
| `fx_journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_payment_allocations_source_id` (source_id); `ix_payment_allocations_target_id` (target_id)

## `payment_lines`

Model: `PaymentLine`. Ledger split for expense payments and other receipts.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `payment_transaction_id` | INTEGER | NN |  | payment_transactions.id |
| `line_number` | INTEGER | NN |  |  |
| `gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `internal_order_id` | INTEGER |  |  | internal_orders.id |
| `amount` | NUMERIC(18, 2) | NN |  |  |
| `remarks` | VARCHAR(300) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_payment_lines_internal_order_id` (internal_order_id); `ix_payment_lines_payment_transaction_id` (payment_transaction_id)

## `payment_transactions`

Model: `PaymentTransaction`. A payment / receipt / contra voucher — every movement of money through

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `payment_number` | VARCHAR(50) | NN U |  |  |
| `payment_type` | VARCHAR(20) | NN | vendor |  |
| `payment_mode` | VARCHAR(20) | NN |  |  |
| `payment_date` | DATE | NN |  |  |
| `amount` | NUMERIC(18, 2) | NN |  |  |
| `bank_account_id` | INTEGER | NN |  | bank_accounts.id |
| `counter_bank_account_id` | INTEGER |  |  | bank_accounts.id |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `vendor_invoice_id` | INTEGER |  |  | vendor_invoices.id |
| `ar_transaction_id` | INTEGER |  |  | ar_transactions.id |
| `cheque_number` | VARCHAR(50) |  |  |  |
| `cheque_date` | DATE |  |  |  |
| `reference_no` | VARCHAR(100) |  |  |  |
| `narration` | TEXT |  |  |  |
| `unallocated_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `status` | VARCHAR(20) | NN | posted |  |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `is_advance` | BOOLEAN | NN | False |  |
| `sales_order_id` | INTEGER |  |  | sales_orders.id |
| `billing_line_id` | INTEGER |  |  | sales_billing_plan_lines.id |
| `purchase_order_id` | INTEGER |  |  | p2p_purchase_orders.id |
| `advance_reason` | VARCHAR(300) |  |  |  |
| `pending_allocations` | JSON |  |  |  |
| `payment_proposal_id` | INTEGER |  |  | accounts_payment_proposals.id |
| `approved_by_id` | INTEGER |  |  | users.id |
| `rejection_reason` | TEXT |  |  |  |
| `currency` | VARCHAR(3) | NN | INR |  |
| `exchange_rate` | NUMERIC(18, 6) | NN | 1 |  |
| `amount_fc` | NUMERIC(18, 2) |  |  |  |
| `reconciliation_status` | VARCHAR(20) | NN | pending |  |
| `bank_reconciliation_id` | INTEGER |  |  | bank_reconciliations.id |
| `cleared_date` | DATE |  |  |  |
| `counter_reconciliation_status` | VARCHAR(20) | NN | pending |  |
| `counter_bank_reconciliation_id` | INTEGER |  |  | bank_reconciliations.id |
| `counter_cleared_date` | DATE |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_payment_transactions_payment_number` (payment_number) unique

## `period_close`

Model: `PeriodClose`. One row per accounting period that's ever been closed — a period

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `accounting_period` | VARCHAR(7) | NN U |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `close_notes` | TEXT |  |  |  |
| `reopened_by_id` | INTEGER |  |  | users.id |
| `reopened_at` | DATETIME |  |  |  |
| `reopen_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `vendor_catalog_items`

Model: `VendorCatalogItem`. One item a vendor sells, at what price, with its size / technical

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `vendor_id` | INTEGER | NN |  | vendors.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `part_code` | VARCHAR(100) |  |  |  |
| `make` | VARCHAR(150) |  |  |  |
| `unit` | VARCHAR(30) |  |  |  |
| `unit_price` | NUMERIC(18, 2) |  |  |  |
| `currency` | VARCHAR(10) | NN | INR |  |
| `dimensions` | VARCHAR(255) |  |  |  |
| `technical_spec` | TEXT |  |  |  |
| `lead_time_days` | INTEGER |  |  |  |
| `remarks` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `min_order_qty` | FLOAT |  |  |  |
| `valid_from` | DATE |  |  |  |
| `valid_to` | DATE |  |  |  |
| `last_po_id` | INTEGER |  |  |  |
| `last_po_number` | VARCHAR(50) |  |  |  |
| `last_po_date` | DATE |  |  |  |
| `last_po_price` | FLOAT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_vendor_catalog_items_store_item_id` (store_item_id); `ix_vendor_catalog_items_vendor_id` (vendor_id)

## `vendor_documents`

Model: `VendorDocument`. A file kept on a vendor (catalog PDF, GST certificate, …), stored in

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `vendor_id` | INTEGER | NN |  | vendors.id |
| `doc_type` | VARCHAR(30) | NN | other |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `mime_type` | VARCHAR(150) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `uploaded_by_name` | VARCHAR(150) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_vendor_documents_vendor_id` (vendor_id)

## `vendor_invoice_lines`

Model: `VendorInvoiceLine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `vendor_invoice_id` | INTEGER | NN |  | vendor_invoices.id |
| `po_item_id` | INTEGER |  |  | p2p_purchase_order_items.id |
| `match_status` | VARCHAR(20) |  |  |  |
| `qty_variance` | NUMERIC(18, 4) |  |  |  |
| `price_variance` | NUMERIC(18, 2) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `line_number` | INTEGER | NN |  |  |
| `description` | VARCHAR(300) | NN |  |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `hsn_sac_code` | VARCHAR(20) |  |  |  |
| `quantity` | NUMERIC(18, 4) | NN | 1 |  |
| `uom` | VARCHAR(20) |  |  |  |
| `rate` | NUMERIC(18, 4) | NN | 0 |  |
| `discount_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `taxable_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gst_rate` | NUMERIC(7, 3) | NN | 0 |  |
| `cgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `sgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `igst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gl_account_id` | INTEGER | NN |  | gl_accounts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `internal_order_id` | INTEGER |  |  | internal_orders.id |

Indexes: `ix_vendor_invoice_lines_internal_order_id` (internal_order_id); `ix_vendor_invoice_lines_vendor_invoice_id` (vendor_invoice_id)

## `vendor_invoices`

Model: `VendorInvoice`. A purchase invoice (vendor bill). PO invoices are matched 3-way (PO

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lock_version` | INTEGER | NN | 1 |  |
| `lock_changed_by_id` | INTEGER |  |  |  |
| `invoice_type` | VARCHAR(10) | NN | po |  |
| `purchase_order_id` | INTEGER |  |  | p2p_purchase_orders.id |
| `vendor_id` | INTEGER | NN |  | vendors.id |
| `invoice_number` | VARCHAR(100) | NN |  |  |
| `invoice_date` | DATE | NN |  |  |
| `due_date` | DATE |  |  |  |
| `vendor_gstin` | VARCHAR(20) |  |  |  |
| `place_of_supply_state_code` | VARCHAR(2) |  |  |  |
| `is_interstate` | BOOLEAN | NN | False |  |
| `is_reverse_charge` | BOOLEAN | NN | False |  |
| `cgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `sgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `igst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `invoice_amount` | NUMERIC(18, 2) | NN |  |  |
| `invoice_gst` | NUMERIC(18, 2) | NN | 0 |  |
| `round_off` | NUMERIC(18, 2) | NN | 0 |  |
| `invoice_total` | NUMERIC(18, 2) | NN |  |  |
| `expense_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `narration` | TEXT |  |  |  |
| `qty_po` | NUMERIC(18, 4) |  |  |  |
| `qty_gr` | NUMERIC(18, 4) |  |  |  |
| `qty_invoice` | NUMERIC(18, 4) |  |  |  |
| `matching_status` | VARCHAR(20) | NN | matched |  |
| `payment_status` | VARCHAR(20) | NN | pending |  |
| `amount_paid` | NUMERIC(18, 2) | NN | 0 |  |
| `amount_due` | NUMERIC(18, 2) | NN | 0 |  |
| `payment_block` | BOOLEAN | NN | False |  |
| `payment_block_reason` | VARCHAR(300) |  |  |  |
| `currency` | VARCHAR(3) | NN | INR |  |
| `exchange_rate` | NUMERIC(18, 6) | NN | 1 |  |
| `amount_fc` | NUMERIC(18, 2) |  |  |  |
| `amount_due_fc` | NUMERIC(18, 2) |  |  |  |
| `journal_entry_id` | INTEGER |  |  | journal_entries.id |
| `status` | VARCHAR(20) | NN | pending |  |
| `variance_approved_by_id` | INTEGER |  |  | users.id |
| `variance_approved_at` | DATETIME |  |  |  |
| `variance_note` | TEXT |  |  |  |
| `cancelled_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `vendors`

Model: `Vendor`. Vendor master, owned by Accounts. Not an extension of an existing

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `gstin` | VARCHAR(20) |  |  |  |
| `pan` | VARCHAR(15) |  |  |  |
| `gst_registration_type` | VARCHAR(20) | NN | regular |  |
| `address` | VARCHAR(500) |  |  |  |
| `city` | VARCHAR(100) |  |  |  |
| `state` | VARCHAR(100) |  |  |  |
| `pin_code` | VARCHAR(10) |  |  |  |
| `contact_name` | VARCHAR(150) |  |  |  |
| `contact_phone` | VARCHAR(30) |  |  |  |
| `contact_email` | VARCHAR(150) |  |  |  |
| `contacts` | JSON |  |  |  |
| `bank_name` | VARCHAR(150) |  |  |  |
| `bank_account_no` | VARCHAR(50) |  |  |  |
| `ifsc_code` | VARCHAR(20) |  |  |  |
| `account_holder_name` | VARCHAR(150) |  |  |  |
| `pending_bank_name` | VARCHAR(150) |  |  |  |
| `pending_bank_account_no` | VARCHAR(50) |  |  |  |
| `pending_ifsc_code` | VARCHAR(20) |  |  |  |
| `pending_account_holder_name` | VARCHAR(150) |  |  |  |
| `pending_bank_requested_by_id` | INTEGER |  |  | users.id |
| `pending_bank_requested_at` | DATETIME |  |  |  |
| `bank_details_changed_at` | DATETIME |  |  |  |
| `credit_limit` | NUMERIC(18, 2) |  |  |  |
| `payment_days` | INTEGER |  |  |  |
| `early_payment_discount_pct` | NUMERIC(7, 3) |  |  |  |
| `default_expense_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `gl_reconciliation_account_id` | INTEGER |  |  | gl_accounts.id |
| `status` | VARCHAR(20) | NN | active |  |
| `msme_category` | VARCHAR(10) |  |  |  |
| `udyam_number` | VARCHAR(25) |  |  |  |
| `msme_activity` | VARCHAR(15) |  |  |  |
| `msme_valid_from` | DATE |  |  |  |
| `website` | VARCHAR(255) |  |  |  |
| `terms_conditions` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `referral_type` | VARCHAR(10) |  |  |  |
| `referred_by_user_id` | INTEGER |  |  | users.id |
| `referred_by_name` | VARCHAR(150) |  |  |  |
| `referred_by_phone` | VARCHAR(30) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

