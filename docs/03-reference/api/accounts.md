# API reference: accounts

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


283 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/accounts/account-groups` | `list_account_groups` |  | require_app_access(app_name=accounts); login |  | list |
| POST | `/api/v1/accounts/account-groups` | `create_account_group` | A sub-group always inherits its parent's nature (asset/liability/...); | require_tab_action(module=accounts, subtab=account_groups, action=create); login | AccountGroupCreate | AccountGroupResponse |
| DELETE | `/api/v1/accounts/account-groups/{group_id}` | `delete_account_group` |  | require_tab_access(module=accounts, subtab=account_groups); login |  |  |
| PATCH | `/api/v1/accounts/account-groups/{group_id}` | `update_account_group` |  | require_tab_action(module=accounts, subtab=account_groups, action=edit); login | AccountGroupUpdate | AccountGroupResponse |
| GET | `/api/v1/accounts/ar-transactions` | `list_ar_transactions` |  | require_tab_access(module=accounts, subtab=sales_invoices); login |  | list |
| POST | `/api/v1/accounts/ar-transactions` | `create_ar_transaction_route` |  | require_tab_action(module=accounts, subtab=sales_invoices, action=create); login | ARTransactionCreate | ARTransactionResponse |
| GET | `/api/v1/accounts/ar-transactions/{ar_transaction_id}` | `get_ar_transaction` |  | require_tab_access(module=accounts, subtab=sales_invoices); login |  | ARTransactionResponse |
| POST | `/api/v1/accounts/ar-transactions/{ar_transaction_id}/cancel` | `cancel_ar_transaction_route` |  | require_tab_access(module=accounts, subtab=sales_invoices); login | ARTransactionCancelPayload | ARTransactionResponse |
| POST | `/api/v1/accounts/ar-transactions/{ar_transaction_id}/collect` | `collect_ar_transaction_route` |  | require_tab_action(module=accounts, subtab=payments, action=create); login | CollectionCreate | ARTransactionResponse |
| PATCH | `/api/v1/accounts/ar-transactions/{ar_transaction_id}/e-invoice` | `update_e_invoice_route` | IRN / e-way bill details are only known after generating them on the | require_feature_action(module=accounts, tab=sales_invoices, feature=e_invoice, action=edit); login | ARTransactionEInvoicePayload | ARTransactionResponse |
| POST | `/api/v1/accounts/ar-transactions/{ar_transaction_id}/post` | `post_ar_transaction_route` | The approver's one click: approves the invoice's current approval stage | require_tab_action(module=accounts, subtab=sales_invoices, action=approve); login |  | ARTransactionResponse |
| GET | `/api/v1/accounts/ar-transactions/{ar_transaction_id}/settlements` | `ar_transaction_settlements` |  | require_feature_action(module=accounts, tab=sales_invoices, feature=settlements, action=view); login |  |  |
| POST | `/api/v1/accounts/ar-transactions/{ar_transaction_id}/submit` | `submit_ar_transaction_route` | Send a draft sales invoice to its approvers (Organization › Approval | require_tab_action(module=accounts, subtab=sales_invoices, action=submit); login |  | ARTransactionResponse |
| POST | `/api/v1/accounts/asset-accounting/assets/{asset_id}/retire` | `retire_route` |  | require_feature_action(module=accounts, tab=fixed_assets, feature=retirements, action=create); login | AssetRetirementCreate | AssetRetirementResponse |
| PATCH | `/api/v1/accounts/asset-accounting/assets/{asset_id}/tax-block` | `set_tax_block_route` |  | require_tab_action(module=accounts, subtab=tax_depreciation, action=edit); login | AssetTaxBlockPayload | FixedAssetResponse |
| GET | `/api/v1/accounts/asset-accounting/capitalisation-queue` | `capitalisation_queue_route` |  | require_feature_action(module=accounts, tab=fixed_assets, feature=capitalisation, action=view); login |  |  |
| POST | `/api/v1/accounts/asset-accounting/capitalise/internal-order` | `capitalise_order_route` |  | require_feature_action(module=accounts, tab=fixed_assets, feature=capitalisation, action=create); login | AssetFromOrderCreate | FixedAssetResponse |
| POST | `/api/v1/accounts/asset-accounting/capitalise/invoice-line` | `capitalise_invoice_line_route` |  | require_feature_action(module=accounts, tab=fixed_assets, feature=capitalisation, action=create); login | AssetFromInvoiceLineCreate | FixedAssetResponse |
| GET | `/api/v1/accounts/asset-accounting/deferred-tax` | `deferred_tax_route` |  | require_tab_access(module=accounts, subtab=tax_depreciation); login |  |  |
| GET | `/api/v1/accounts/asset-accounting/it-blocks` | `list_blocks` |  | require_tab_access(module=accounts, subtab=tax_depreciation); login |  | list |
| POST | `/api/v1/accounts/asset-accounting/it-blocks` | `create_block` |  | require_tab_action(module=accounts, subtab=tax_depreciation, action=edit); login | ITAssetBlockCreate | ITAssetBlockResponse |
| PATCH | `/api/v1/accounts/asset-accounting/it-blocks/{block_id}` | `update_block` |  | require_tab_action(module=accounts, subtab=tax_depreciation, action=edit); login | ITAssetBlockUpdate | ITAssetBlockResponse |
| PUT | `/api/v1/accounts/asset-accounting/it-blocks/{block_id}/opening` | `set_block_opening` |  | require_tab_action(module=accounts, subtab=tax_depreciation, action=edit); login | ITBlockOpeningPayload |  |
| GET | `/api/v1/accounts/asset-accounting/it-schedule` | `it_schedule_route` |  | require_tab_access(module=accounts, subtab=tax_depreciation); login |  |  |
| GET | `/api/v1/accounts/asset-accounting/reconciliation` | `reconciliation_route` |  | require_feature_action(module=accounts, tab=fixed_assets, feature=asset_reconciliation, action=view); login |  |  |
| GET | `/api/v1/accounts/asset-accounting/retirements` | `list_retirements` |  | require_feature_action(module=accounts, tab=fixed_assets, feature=retirements, action=view); login |  | list |
| GET | `/api/v1/accounts/attachments` | `list_attachments` |  | require_any_accounts_tab(tabs=purchase_invoices\|debit_notes\|sales_invoices\|credit_notes\|journal_vouchers\|payments); login |  | list |
| POST | `/api/v1/accounts/attachments` | `upload_attachments` |  | require_any_accounts_tab(tabs=purchase_invoices\|debit_notes\|sales_invoices\|credit_notes\|journal_vouchers\|payments); login | int, list, str | list |
| GET | `/api/v1/accounts/attachments/counts` | `attachment_counts` | {document id: number of files} for the 📎 marker on a list. | require_any_accounts_tab(tabs=purchase_invoices\|debit_notes\|sales_invoices\|credit_notes\|journal_vouchers\|payments); login |  |  |
| POST | `/api/v1/accounts/attachments/staged` | `stage_payment_attachments` | Upload proof for a payment voucher before it is saved (a voucher posts | require_any_accounts_tab(tabs=purchase_invoices\|debit_notes\|sales_invoices\|credit_notes\|journal_vouchers\|payments); login | list, str | list |
| DELETE | `/api/v1/accounts/attachments/{attachment_id}` | `delete_attachment` |  | require_any_accounts_tab(tabs=purchase_invoices\|debit_notes\|sales_invoices\|credit_notes\|journal_vouchers\|payments); login |  |  |
| GET | `/api/v1/accounts/attachments/{attachment_id}/content` | `get_attachment_content` |  | require_any_accounts_tab(tabs=purchase_invoices\|debit_notes\|sales_invoices\|credit_notes\|journal_vouchers\|payments); login |  |  |
| GET | `/api/v1/accounts/bank-accounts` | `list_bank_accounts` |  | require_app_access(app_name=accounts); login |  | list |
| POST | `/api/v1/accounts/bank-accounts` | `create_bank_account` |  | require_tab_action(module=accounts, subtab=bank_cash_accounts, action=create); login | BankAccountCreate | BankAccountResponse |
| DELETE | `/api/v1/accounts/bank-accounts/{bank_account_id}` | `delete_bank_account` |  | require_tab_access(module=accounts, subtab=bank_cash_accounts); login |  |  |
| PATCH | `/api/v1/accounts/bank-accounts/{bank_account_id}` | `update_bank_account` |  | require_tab_action(module=accounts, subtab=bank_cash_accounts, action=edit); login | BankAccountUpdate | BankAccountResponse |
| GET | `/api/v1/accounts/bank-guarantees` | `list_guarantees` |  | require_tab_access(module=accounts, subtab=guarantees); login |  | list |
| POST | `/api/v1/accounts/bank-guarantees` | `create_guarantee` |  | require_tab_action(module=accounts, subtab=guarantees, action=create); login | BankGuaranteeCreate | BankGuaranteeResponse |
| GET | `/api/v1/accounts/bank-guarantees/meta` | `meta` |  | require_tab_access(module=accounts, subtab=guarantees); login |  |  |
| GET | `/api/v1/accounts/bank-guarantees/{bg_id}` | `get_guarantee` |  | require_tab_access(module=accounts, subtab=guarantees); login |  | BankGuaranteeResponse |
| PATCH | `/api/v1/accounts/bank-guarantees/{bg_id}` | `update_guarantee` |  | require_tab_action(module=accounts, subtab=guarantees, action=edit); login | BankGuaranteeUpdate | BankGuaranteeResponse |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/cancel` | `cancel` |  | require_tab_action(module=accounts, subtab=guarantees, action=cancel); login | BankGuaranteeCancelPayload | BankGuaranteeResponse |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/commission` | `book_commission` |  | require_feature_action(module=accounts, tab=guarantees, feature=bank_postings, action=create); login | BankGuaranteeMoneyPayload | BankGuaranteeResponse |
| GET | `/api/v1/accounts/bank-guarantees/{bg_id}/document` | `download_document` |  | require_feature_action(module=accounts, tab=guarantees, feature=instrument_copy, action=view); login |  |  |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/document` | `upload_document` |  | require_feature_action(module=accounts, tab=guarantees, feature=instrument_copy, action=create); login | UploadFile | BankGuaranteeResponse |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/extend` | `extend` |  | require_feature_action(module=accounts, tab=guarantees, feature=lifecycle, action=edit); login | BankGuaranteeExtendPayload | BankGuaranteeResponse |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/invoke` | `invoke` |  | require_feature_action(module=accounts, tab=guarantees, feature=invocation, action=approve); login | BankGuaranteeInvokePayload | BankGuaranteeResponse |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/issue` | `issue` |  | require_feature_action(module=accounts, tab=guarantees, feature=lifecycle, action=edit); login | BankGuaranteeIssuePayload | BankGuaranteeResponse |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/margin` | `place_margin` |  | require_feature_action(module=accounts, tab=guarantees, feature=bank_postings, action=create); login | BankGuaranteeMoneyPayload | BankGuaranteeResponse |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/release` | `release` |  | require_feature_action(module=accounts, tab=guarantees, feature=lifecycle, action=edit); login | BankGuaranteeReleasePayload | BankGuaranteeResponse |
| POST | `/api/v1/accounts/bank-guarantees/{bg_id}/submit` | `submit_guarantee` |  | require_tab_action(module=accounts, subtab=guarantees, action=submit); login |  | BankGuaranteeResponse |
| GET | `/api/v1/accounts/bank-reconciliations` | `list_bank_reconciliations` |  | require_tab_access(module=accounts, subtab=reconciliation); login |  | list |
| POST | `/api/v1/accounts/bank-reconciliations` | `create_bank_reconciliation_route` |  | require_tab_action(module=accounts, subtab=reconciliation, action=create); login | BankReconciliationCreate | BankReconciliationResponse |
| GET | `/api/v1/accounts/bank-reconciliations/{bank_reconciliation_id}` | `get_bank_reconciliation` |  | require_tab_access(module=accounts, subtab=reconciliation); login |  | BankReconciliationResponse |
| POST | `/api/v1/accounts/bank-reconciliations/{bank_reconciliation_id}/complete` | `complete_bank_reconciliation_route` |  | require_feature_action(module=accounts, tab=reconciliation, feature=completion, action=approve); login |  | BankReconciliationResponse |
| POST | `/api/v1/accounts/bank-reconciliations/{bank_reconciliation_id}/reconcile-payments` | `reconcile_payments_route` |  | require_tab_action(module=accounts, subtab=reconciliation, action=edit); login | ReconcilePaymentsPayload | BankReconciliationResponse |
| GET | `/api/v1/accounts/bank-reconciliations/{bank_reconciliation_id}/unreconciled-payments` | `list_unreconciled_payments` |  | require_tab_access(module=accounts, subtab=reconciliation); login |  | list |
| POST | `/api/v1/accounts/bank-statements` | `import_statement` |  | require_feature_action(module=accounts, tab=reconciliation, feature=bank_statements, action=create); login | UploadFile, bool, int, str | BankStatementImportResponse |
| GET | `/api/v1/accounts/bank-statements/formats` | `list_formats` |  | require_tab_access(module=accounts, subtab=reconciliation); login |  |  |
| POST | `/api/v1/accounts/bank-statements/lines/{line_id}/book` | `book_line` |  | require_feature_action(module=accounts, tab=reconciliation, feature=book_statement_lines, action=create); login | BankStatementLineBookPayload | BankStatementLineResponse |
| GET | `/api/v1/accounts/bank-statements/lines/{line_id}/candidates` | `line_candidates` |  | require_tab_access(module=accounts, subtab=reconciliation); login |  | list |
| POST | `/api/v1/accounts/bank-statements/lines/{line_id}/match` | `match_line` |  | require_tab_action(module=accounts, subtab=reconciliation, action=edit); login | BankStatementLineMatchPayload | BankStatementLineResponse |
| POST | `/api/v1/accounts/bank-statements/lines/{line_id}/unmatch` | `unmatch_line` |  | require_tab_action(module=accounts, subtab=reconciliation, action=edit); login |  | BankStatementLineResponse |
| GET | `/api/v1/accounts/bank-statements/reconciliation/{recon_id}` | `statement_lines` |  | require_feature_action(module=accounts, tab=reconciliation, feature=bank_statements, action=view); login |  |  |
| POST | `/api/v1/accounts/bank-statements/reconciliation/{recon_id}/auto-match` | `run_auto_match` |  | require_tab_action(module=accounts, subtab=reconciliation, action=edit); login |  |  |
| DELETE | `/api/v1/accounts/bank-statements/{statement_id}` | `delete_statement` |  | require_feature_action(module=accounts, tab=reconciliation, feature=bank_statements, action=delete); login |  |  |
| GET | `/api/v1/accounts/cash-position` | `cash_position` |  | require_tab_access(module=accounts, subtab=liquidity); login |  | CashPositionResponse |
| GET | `/api/v1/accounts/cash-position/categories` | `categories` |  | require_tab_access(module=accounts, subtab=liquidity); login |  |  |
| GET | `/api/v1/accounts/cash-position/items` | `list_items` |  | require_tab_access(module=accounts, subtab=liquidity); login |  | list |
| POST | `/api/v1/accounts/cash-position/items` | `create_item` |  | require_tab_action(module=accounts, subtab=liquidity, action=create); login | CashForecastItemCreate | CashForecastItemResponse |
| DELETE | `/api/v1/accounts/cash-position/items/{item_id}` | `delete_item` |  | require_tab_action(module=accounts, subtab=liquidity, action=delete); login |  |  |
| PATCH | `/api/v1/accounts/cash-position/items/{item_id}` | `update_item` |  | require_tab_action(module=accounts, subtab=liquidity, action=edit); login | CashForecastItemUpdate | CashForecastItemResponse |
| GET | `/api/v1/accounts/co/activity-rates` | `list_activity_rates` |  | require_tab_access(module=accounts, subtab=activity_rates); login |  |  |
| POST | `/api/v1/accounts/co/activity-rates` | `create_activity_rate` |  | require_tab_action(module=accounts, subtab=activity_rates, action=create); login | CoActivityRatePayload |  |
| DELETE | `/api/v1/accounts/co/activity-rates/{rate_id}` | `delete_activity_rate` |  | require_tab_action(module=accounts, subtab=activity_rates, action=delete); login |  |  |
| PUT | `/api/v1/accounts/co/activity-rates/{rate_id}` | `update_activity_rate` |  | require_tab_action(module=accounts, subtab=activity_rates, action=edit); login | CoActivityRatePayload |  |
| GET | `/api/v1/accounts/co/activity-types` | `activity_types` |  | require_tab_access(module=accounts, subtab=activity_rates); login |  |  |
| GET | `/api/v1/accounts/co/allocation-cycles` | `list_cycles` |  | require_tab_access(module=accounts, subtab=allocations); login |  |  |
| POST | `/api/v1/accounts/co/allocation-cycles` | `create_cycle` |  | require_tab_action(module=accounts, subtab=allocations, action=create); login | CoAllocationCyclePayload |  |
| DELETE | `/api/v1/accounts/co/allocation-cycles/{cycle_id}` | `delete_cycle` |  | require_tab_action(module=accounts, subtab=allocations, action=delete); login |  |  |
| PUT | `/api/v1/accounts/co/allocation-cycles/{cycle_id}` | `update_cycle` |  | require_tab_action(module=accounts, subtab=allocations, action=edit); login | CoAllocationCyclePayload |  |
| POST | `/api/v1/accounts/co/allocation-cycles/{cycle_id}/run` | `run_cycle` |  | require_tab_access(module=accounts, subtab=allocations); login | CoRunPayload |  |
| GET | `/api/v1/accounts/co/allocation-meta` | `allocation_meta` |  | require_tab_access(module=accounts, subtab=allocations); login |  |  |
| GET | `/api/v1/accounts/co/allocation-runs` | `list_runs` |  | require_tab_access(module=accounts, subtab=allocations); login |  |  |
| POST | `/api/v1/accounts/co/allocation-runs/{run_id}/reverse` | `reverse_run` |  | require_feature_action(module=accounts, tab=allocations, feature=reversal, action=cancel); login | CoReasonPayload |  |
| GET | `/api/v1/accounts/co/costing-sheet` | `list_costing_sheet` |  | require_tab_access(module=accounts, subtab=overhead); login |  |  |
| POST | `/api/v1/accounts/co/costing-sheet` | `create_costing_sheet_rate` |  | require_tab_action(module=accounts, subtab=overhead, action=create); login | CoCostingSheetRatePayload |  |
| DELETE | `/api/v1/accounts/co/costing-sheet/{rate_id}` | `delete_costing_sheet_rate` |  | require_tab_action(module=accounts, subtab=overhead, action=delete); login |  |  |
| PUT | `/api/v1/accounts/co/costing-sheet/{rate_id}` | `update_costing_sheet_rate` |  | require_tab_action(module=accounts, subtab=overhead, action=edit); login | CoCostingSheetRatePayload |  |
| GET | `/api/v1/accounts/co/overhead-runs` | `list_overhead_runs` |  | require_tab_access(module=accounts, subtab=overhead); login |  |  |
| POST | `/api/v1/accounts/co/overhead-runs` | `run_overhead` |  | require_tab_access(module=accounts, subtab=overhead); login | CoRunPayload |  |
| GET | `/api/v1/accounts/co/overhead-runs/{run_id}` | `get_overhead_run` |  | require_tab_access(module=accounts, subtab=overhead); login |  |  |
| POST | `/api/v1/accounts/co/overhead-runs/{run_id}/reverse` | `reverse_overhead_run` |  | require_feature_action(module=accounts, tab=overhead, feature=reversal, action=cancel); login | CoReasonPayload |  |
| GET | `/api/v1/accounts/co/plan-versions` | `list_plan_versions` |  | require_tab_access(module=accounts, subtab=co_planning); login |  |  |
| POST | `/api/v1/accounts/co/plan-versions` | `create_plan_version` |  | require_tab_action(module=accounts, subtab=co_planning, action=create); login | CoPlanVersionCreate |  |
| DELETE | `/api/v1/accounts/co/plan-versions/{version_id}` | `delete_plan_version` |  | require_tab_action(module=accounts, subtab=co_planning, action=delete); login |  |  |
| PATCH | `/api/v1/accounts/co/plan-versions/{version_id}` | `update_plan_version` |  | require_tab_action(module=accounts, subtab=co_planning, action=edit); login | CoPlanVersionUpdate |  |
| GET | `/api/v1/accounts/co/plan-versions/{version_id}/export` | `export_plan` |  | require_tab_action(module=accounts, subtab=co_planning, action=export); login |  |  |
| GET | `/api/v1/accounts/co/plan-versions/{version_id}/grid` | `get_plan_grid` |  | require_tab_access(module=accounts, subtab=co_planning); login |  |  |
| PUT | `/api/v1/accounts/co/plan-versions/{version_id}/grid` | `save_plan_grid` |  | require_tab_action(module=accounts, subtab=co_planning, action=edit); login | CoPlanGridPayload |  |
| POST | `/api/v1/accounts/co/plan-versions/{version_id}/import` | `import_plan` |  | require_tab_action(module=accounts, subtab=co_planning, action=import); login | UploadFile |  |
| POST | `/api/v1/accounts/co/plan-versions/{version_id}/lock` | `lock_plan_version` |  | require_tab_action(module=accounts, subtab=co_planning, action=approve); login |  |  |
| POST | `/api/v1/accounts/co/plan-versions/{version_id}/unlock` | `unlock_plan_version` |  | require_tab_action(module=accounts, subtab=co_planning, action=approve); login | CoReasonPayload |  |
| GET | `/api/v1/accounts/co/plan-vs-actual` | `plan_vs_actual` |  | require_feature_action(module=accounts, tab=co_planning, feature=plan_vs_actual, action=view); login |  |  |
| GET | `/api/v1/accounts/collections/customers/{customer_id}` | `collections_customer` |  | require_tab_access(module=accounts, subtab=collections); login |  |  |
| GET | `/api/v1/accounts/collections/dunning-proposal` | `dunning_proposal` |  | require_feature_action(module=accounts, tab=collections, feature=dunning, action=view); login |  |  |
| POST | `/api/v1/accounts/collections/dunning-run` | `dunning_run` |  | require_feature_action(module=accounts, tab=collections, feature=dunning, action=create); login | AccountsDunningRunPayload | list |
| GET | `/api/v1/accounts/collections/letters` | `list_letters` |  | require_feature_action(module=accounts, tab=collections, feature=dunning, action=view); login |  | list |
| GET | `/api/v1/accounts/collections/letters/{letter_id}` | `get_letter` |  | require_feature_action(module=accounts, tab=collections, feature=dunning, action=view); login |  | AccountsDunningLetterResponse |
| POST | `/api/v1/accounts/collections/letters/{letter_id}/cancel` | `cancel_letter` |  | require_feature_action(module=accounts, tab=collections, feature=dunning, action=cancel); login | AccountsDunningLetterCancelPayload | AccountsDunningLetterResponse |
| GET | `/api/v1/accounts/collections/letters/{letter_id}/letter.pdf` | `letter_pdf` | PDF of the Word document of record once one exists, else rendered fresh. | require_feature_action(module=accounts, tab=collections, feature=dunning, action=print); login |  |  |
| POST | `/api/v1/accounts/collections/notes` | `add_collection_note` |  | require_tab_action(module=accounts, subtab=collections, action=create); login | AccountsCollectionNoteCreate | AccountsCollectionNoteResponse |
| POST | `/api/v1/accounts/collections/notes/{note_id}/cancel-promise` | `cancel_promise` |  | require_tab_action(module=accounts, subtab=collections, action=edit); login |  | AccountsCollectionNoteResponse |
| GET | `/api/v1/accounts/collections/worklist` | `collections_worklist` |  | require_tab_access(module=accounts, subtab=collections); login |  |  |
| GET | `/api/v1/accounts/credit/customers/{customer_id}` | `credit_position` |  | _credit_viewer; login |  |  |
| GET | `/api/v1/accounts/credit/overview` | `credit_overview` | Every customer with a credit limit, open invoices or open orders. | require_tab_access(module=accounts, subtab=credit_management); login |  |  |
| GET | `/api/v1/accounts/credit/releases` | `list_releases` |  | _credit_viewer; login |  | list |
| POST | `/api/v1/accounts/credit/releases` | `request_release` |  | _credit_viewer; login | AccountsCreditReleaseCreate | AccountsCreditReleaseResponse |
| POST | `/api/v1/accounts/credit/releases/{release_id}/withdraw` | `withdraw_release` |  | _credit_viewer; login | AccountsCreditReleaseWithdrawPayload | AccountsCreditReleaseResponse |
| GET | `/api/v1/accounts/disputes` | `list_disputes` |  | require_tab_access(module=accounts, subtab=disputes); login |  | list |
| POST | `/api/v1/accounts/disputes` | `create_dispute` |  | require_tab_action(module=accounts, subtab=disputes, action=create); login | AccountsDisputeCreate | AccountsDisputeResponse |
| GET | `/api/v1/accounts/disputes/{dispute_id}` | `get_dispute` |  | require_tab_access(module=accounts, subtab=disputes); login |  | AccountsDisputeResponse |
| PATCH | `/api/v1/accounts/disputes/{dispute_id}` | `update_dispute` |  | require_tab_action(module=accounts, subtab=disputes, action=edit); login | AccountsDisputeUpdate | AccountsDisputeResponse |
| POST | `/api/v1/accounts/disputes/{dispute_id}/resolve` | `resolve_dispute` |  | require_feature_action(module=accounts, tab=disputes, feature=resolution, action=approve); login | AccountsDisputeResolvePayload | AccountsDisputeResponse |
| GET | `/api/v1/accounts/fixed-assets` | `list_assets` |  | require_tab_access(module=accounts, subtab=fixed_assets); login |  | list |
| POST | `/api/v1/accounts/fixed-assets` | `create_asset_route` |  | require_tab_action(module=accounts, subtab=fixed_assets, action=create); login | FixedAssetCreate | FixedAssetResponse |
| GET | `/api/v1/accounts/fixed-assets/depreciation/preview` | `depreciation_preview_route` |  | require_tab_access(module=accounts, subtab=depreciation); login |  |  |
| GET | `/api/v1/accounts/fixed-assets/depreciation/runs` | `list_runs` |  | require_tab_access(module=accounts, subtab=depreciation); login |  | list |
| POST | `/api/v1/accounts/fixed-assets/depreciation/runs` | `run_depreciation_route` | Running depreciation goes through the approval engine ('Depreciation | require_tab_action(module=accounts, subtab=depreciation, action=approve); login | DepreciationRunCreate | DepreciationRunResponse |
| POST | `/api/v1/accounts/fixed-assets/depreciation/runs/{run_id}/reverse` | `reverse_run_route` |  | require_feature_action(module=accounts, tab=depreciation, feature=reversal, action=cancel); login | DepreciationRunReversePayload | DepreciationRunResponse |
| DELETE | `/api/v1/accounts/fixed-assets/{asset_id}` | `delete_asset_route` |  | require_tab_access(module=accounts, subtab=fixed_assets); login |  |  |
| PATCH | `/api/v1/accounts/fixed-assets/{asset_id}` | `update_asset_route` |  | require_tab_action(module=accounts, subtab=fixed_assets, action=edit); login | FixedAssetUpdate | FixedAssetResponse |
| POST | `/api/v1/accounts/fixed-assets/{asset_id}/dispose` | `dispose_asset_route` |  | require_tab_action(module=accounts, subtab=fixed_assets, action=edit); login | FixedAssetDisposePayload | FixedAssetResponse |
| GET | `/api/v1/accounts/fx/currencies` | `list_currencies` |  | require_any_accounts_tab(tabs=currencies\|purchase_invoices\|sales_invoices\|payments); login |  | list |
| POST | `/api/v1/accounts/fx/currencies` | `create_currency` |  | require_tab_action(module=accounts, subtab=currencies, action=create); login | CurrencyCreate | CurrencyResponse |
| PATCH | `/api/v1/accounts/fx/currencies/{currency_id}` | `update_currency` |  | require_tab_action(module=accounts, subtab=currencies, action=edit); login | CurrencyUpdate | CurrencyResponse |
| GET | `/api/v1/accounts/fx/rate` | `rate_lookup` | The rate in force on a date — the documents' 'fetch rate' helper. | require_any_accounts_tab(tabs=currencies\|purchase_invoices\|sales_invoices\|payments); login |  |  |
| GET | `/api/v1/accounts/fx/rates` | `list_rates` |  | require_tab_access(module=accounts, subtab=currencies); login |  | list |
| POST | `/api/v1/accounts/fx/rates` | `set_rate_route` |  | require_feature_action(module=accounts, tab=currencies, feature=exchange_rates, action=create); login | ExchangeRateCreate | ExchangeRateResponse |
| GET | `/api/v1/accounts/fx/revaluations` | `list_revaluations` |  | require_feature_action(module=accounts, tab=currencies, feature=revaluation, action=view); login |  | list |
| POST | `/api/v1/accounts/fx/revaluations` | `run_revaluation_route` |  | require_feature_action(module=accounts, tab=currencies, feature=revaluation, action=approve); login | FxRevaluationCreate | FxRevaluationResponse |
| GET | `/api/v1/accounts/fx/revaluations/preview` | `revaluation_preview_route` |  | require_feature_action(module=accounts, tab=currencies, feature=revaluation, action=view); login |  |  |
| POST | `/api/v1/accounts/fx/revaluations/{revaluation_id}/cancel` | `cancel_revaluation_route` |  | require_feature_action(module=accounts, tab=currencies, feature=revaluation, action=cancel); login | FxRevaluationCancelPayload | FxRevaluationResponse |
| GET | `/api/v1/accounts/gl-accounts` | `list_gl_accounts` |  | require_app_access(app_name=accounts); login |  | list |
| POST | `/api/v1/accounts/gl-accounts` | `create_gl_account` |  | require_tab_action(module=accounts, subtab=ledgers, action=create); login | GLAccountCreate | GLAccountResponse |
| DELETE | `/api/v1/accounts/gl-accounts/{gl_account_id}` | `delete_gl_account` |  | require_tab_access(module=accounts, subtab=ledgers); login |  |  |
| PATCH | `/api/v1/accounts/gl-accounts/{gl_account_id}` | `update_gl_account` |  | require_tab_action(module=accounts, subtab=ledgers, action=edit); login | GLAccountUpdate | GLAccountResponse |
| GET | `/api/v1/accounts/gl-accounts/{gl_account_id}/balance` | `get_gl_account_balance` |  | require_app_access(app_name=accounts); login |  | GLAccountBalanceResponse |
| GET | `/api/v1/accounts/gst-rates` | `list_gst_rates` |  | require_app_access(app_name=accounts); login |  | list |
| POST | `/api/v1/accounts/gst-rates` | `create_gst_rate` |  | require_tab_action(module=accounts, subtab=gst_rates, action=create); login | GSTRateCreate | GSTRateResponse |
| PATCH | `/api/v1/accounts/gst-rates/{rate_id}` | `update_gst_rate` |  | require_tab_action(module=accounts, subtab=gst_rates, action=edit); login | GSTRateUpdate | GSTRateResponse |
| GET | `/api/v1/accounts/gst/gstr1` | `gstr1_route` |  | require_feature_action(module=accounts, tab=gst, feature=gstr1, action=view); login |  |  |
| GET | `/api/v1/accounts/gst/gstr3b` | `gstr3b_route` |  | require_feature_action(module=accounts, tab=gst, feature=gstr3b, action=view); login |  |  |
| GET | `/api/v1/accounts/gst/register` | `gst_register_route` |  | require_tab_access(module=accounts, subtab=gst); login |  |  |
| GET | `/api/v1/accounts/gst/setoff` | `setoff_preview_route` |  | require_feature_action(module=accounts, tab=gst, feature=itc_setoff, action=view); login |  |  |
| POST | `/api/v1/accounts/gst/setoff` | `setoff_post_route` |  | require_feature_action(module=accounts, tab=gst, feature=itc_setoff, action=approve); login |  |  |
| GET | `/api/v1/accounts/internal-orders` | `list_internal_orders` |  | require_app_access(app_name=accounts); login |  | list |
| POST | `/api/v1/accounts/internal-orders` | `create_internal_order` |  | require_tab_action(module=accounts, subtab=internal_orders, action=create); login | InternalOrderCreate | InternalOrderResponse |
| DELETE | `/api/v1/accounts/internal-orders/{internal_order_id}` | `delete_internal_order` |  | require_tab_access(module=accounts, subtab=internal_orders); login |  |  |
| PATCH | `/api/v1/accounts/internal-orders/{internal_order_id}` | `update_internal_order` |  | require_tab_action(module=accounts, subtab=internal_orders, action=edit); login | InternalOrderUpdate | InternalOrderResponse |
| POST | `/api/v1/accounts/internal-orders/{internal_order_id}/status` | `change_internal_order_status` | open → in_progress → completed → closed; completed → in_progress | require_tab_action(module=accounts, subtab=internal_orders, action=edit); login | InternalOrderStatusPayload |  |
| GET | `/api/v1/accounts/inventory/purchase-sales-impact` | `impact_route` |  | require_feature_action(module=accounts, tab=inventory, feature=purchase_sales_impact, action=view); login |  |  |
| GET | `/api/v1/accounts/inventory/stock-value` | `stock_value_route` |  | require_tab_access(module=accounts, subtab=inventory); login |  |  |
| PATCH | `/api/v1/accounts/inventory/valuation-lines/{line_id}` | `update_valuation_line_route` |  | require_feature_action(module=accounts, tab=inventory, feature=closing_stock, action=edit); login | InventoryValuationLineUpdate | InventoryValuationResponse |
| GET | `/api/v1/accounts/inventory/valuations` | `list_valuations` |  | require_feature_action(module=accounts, tab=inventory, feature=closing_stock, action=view); login |  | list |
| POST | `/api/v1/accounts/inventory/valuations` | `create_valuation_route` |  | require_feature_action(module=accounts, tab=inventory, feature=closing_stock, action=create); login | InventoryValuationCreate | InventoryValuationResponse |
| GET | `/api/v1/accounts/inventory/valuations/{valuation_id}` | `get_valuation` |  | require_feature_action(module=accounts, tab=inventory, feature=closing_stock, action=view); login |  | InventoryValuationResponse |
| POST | `/api/v1/accounts/inventory/valuations/{valuation_id}/cancel` | `cancel_valuation_route` |  | require_feature_action(module=accounts, tab=inventory, feature=closing_stock, action=cancel); login | InventoryValuationCancelPayload | InventoryValuationResponse |
| POST | `/api/v1/accounts/inventory/valuations/{valuation_id}/post` | `post_valuation_route` |  | require_feature_action(module=accounts, tab=inventory, feature=closing_stock, action=approve); login |  | InventoryValuationResponse |
| GET | `/api/v1/accounts/journal-entries` | `list_journal_entries` |  | require_tab_access(module=accounts, subtab=journal_vouchers); login |  | list |
| POST | `/api/v1/accounts/journal-entries` | `create_journal_entry` | Records a manual journal as a draft. A different finance user posts it | require_tab_action(module=accounts, subtab=journal_vouchers, action=create); login | JournalEntryCreate | JournalEntryResponse |
| GET | `/api/v1/accounts/journal-entries/by-number` | `get_journal_entry_by_number` | FB03 lookup: open a voucher by its number (e.g. JV/2026-27/0001). | require_tab_access(module=accounts, subtab=journal_vouchers); login |  | JournalEntryResponse |
| GET | `/api/v1/accounts/journal-entries/{journal_entry_id}` | `get_journal_entry` |  | require_tab_access(module=accounts, subtab=journal_vouchers); login |  | JournalEntryResponse |
| PATCH | `/api/v1/accounts/journal-entries/{journal_entry_id}/details` | `change_journal_entry_details` | FB02: change the permitted fields of a posted voucher — the narration | require_tab_action(module=accounts, subtab=journal_vouchers, action=edit); login | JournalEntryDetailsPayload | JournalEntryResponse |
| POST | `/api/v1/accounts/journal-entries/{journal_entry_id}/discard` | `discard_journal_entry_route` |  | require_tab_access(module=accounts, subtab=journal_vouchers); login |  | JournalEntryResponse |
| GET | `/api/v1/accounts/journal-entries/{journal_entry_id}/history` | `get_journal_entry_history` |  | require_feature_action(module=accounts, tab=journal_vouchers, feature=change_history, action=view); login |  | list |
| POST | `/api/v1/accounts/journal-entries/{journal_entry_id}/post` | `post_journal_entry_route` | The approver's one click: approves the journal's pending approval (or | require_tab_action(module=accounts, subtab=journal_vouchers, action=approve); login |  | JournalEntryResponse |
| POST | `/api/v1/accounts/journal-entries/{journal_entry_id}/reverse` | `reverse_journal_entry_route` |  | require_feature_action(module=accounts, tab=journal_vouchers, feature=reversal, action=cancel); login | JournalEntryReversePayload | JournalEntryResponse |
| POST | `/api/v1/accounts/journal-entries/{journal_entry_id}/submit` | `submit_journal_entry_route` | Send a draft journal to its approvers (Organization › Approval Workflows, | require_tab_action(module=accounts, subtab=journal_vouchers, action=submit); login |  | JournalEntryResponse |
| GET | `/api/v1/accounts/ledger-settings` | `get_ledger_settings` |  | require_tab_access(module=accounts, subtab=ledger_settings); login |  | list |
| PUT | `/api/v1/accounts/ledger-settings` | `update_ledger_setting` |  | require_tab_action(module=accounts, subtab=ledger_settings, action=edit); login | LedgerSettingUpdate | list |
| GET | `/api/v1/accounts/liquidity-forecast` | `liquidity_forecast_route` |  | require_tab_access(module=accounts, subtab=liquidity); login |  | LiquidityForecastResponse |
| POST | `/api/v1/accounts/maintenance/rebuild-balances` | `rebuild_balances_route` | Recomputes the monthly balance cache from journal lines. Admin only; | require_app_access(app_name=accounts); login |  |  |
| GET | `/api/v1/accounts/msme/43bh` | `msme_43bh` |  | require_feature_action(module=accounts, tab=outstanding, feature=msme_dues, action=view); login |  |  |
| GET | `/api/v1/accounts/msme/alerts` | `msme_alerts` |  | require_feature_action(module=accounts, tab=outstanding, feature=msme_dues, action=view); login |  |  |
| GET | `/api/v1/accounts/notes` | `list_notes` |  | require_app_access(app_name=accounts); login |  | list |
| POST | `/api/v1/accounts/notes` | `create_note` |  | require_app_access(app_name=accounts); login | PartyNoteCreate | PartyNoteResponse |
| GET | `/api/v1/accounts/notes/{note_id}` | `get_note` |  | require_app_access(app_name=accounts); login |  | PartyNoteResponse |
| POST | `/api/v1/accounts/notes/{note_id}/cancel` | `cancel_note` |  | require_app_access(app_name=accounts); login | PartyNoteCancelPayload | PartyNoteResponse |
| POST | `/api/v1/accounts/notes/{note_id}/post` | `post_note` | The approver's one click: approves the note's current approval stage | require_app_access(app_name=accounts); login |  | PartyNoteResponse |
| POST | `/api/v1/accounts/notes/{note_id}/submit` | `submit_note` | Send a draft debit/credit note to its approvers (Organization › Approval | require_app_access(app_name=accounts); login |  | PartyNoteResponse |
| POST | `/api/v1/accounts/opening-balances` | `post_opening_balances_route` |  | require_tab_action(module=accounts, subtab=opening_balances, action=edit); login | OpeningBalancesCreate |  |
| GET | `/api/v1/accounts/outstanding` | `party_outstanding_route` | as_of = key date (S_ALR_87012078/87012168): what was open on that date. | require_tab_access(module=accounts, subtab=outstanding); login |  |  |
| GET | `/api/v1/accounts/outstanding/bills` | `open_bills_route` |  | require_tab_access(module=accounts, subtab=outstanding); login |  |  |
| GET | `/api/v1/accounts/outstanding/statement` | `party_statement_route` |  | require_tab_access(module=accounts, subtab=outstanding); login |  |  |
| GET | `/api/v1/accounts/payment-proposals` | `list_proposals` |  | require_tab_access(module=accounts, subtab=payment_runs); login |  | list |
| POST | `/api/v1/accounts/payment-proposals` | `create_proposal` |  | require_tab_action(module=accounts, subtab=payment_runs, action=create); login | PaymentProposalCreate | PaymentProposalResponse |
| GET | `/api/v1/accounts/payment-proposals/{proposal_id}` | `get_proposal` |  | require_tab_access(module=accounts, subtab=payment_runs); login |  | PaymentProposalResponse |
| POST | `/api/v1/accounts/payment-proposals/{proposal_id}/approve` | `approve_proposal` |  | require_tab_action(module=accounts, subtab=payment_runs, action=approve); login |  | PaymentProposalResponse |
| GET | `/api/v1/accounts/payment-proposals/{proposal_id}/bank-file` | `proposal_bank_file` |  | require_feature_action(module=accounts, tab=payment_runs, feature=bank_file, action=export); login |  |  |
| POST | `/api/v1/accounts/payment-proposals/{proposal_id}/cancel` | `cancel_proposal` |  | require_tab_action(module=accounts, subtab=payment_runs, action=cancel); login | PaymentProposalCancelPayload | PaymentProposalResponse |
| POST | `/api/v1/accounts/payment-proposals/{proposal_id}/execute` | `execute_proposal` |  | require_feature_action(module=accounts, tab=payment_runs, feature=execution, action=create); login | PaymentProposalExecutePayload | PaymentProposalResponse |
| PATCH | `/api/v1/accounts/payment-proposals/{proposal_id}/lines/{line_id}` | `update_proposal_line` |  | require_tab_action(module=accounts, subtab=payment_runs, action=edit); login | PaymentProposalLineUpdatePayload | PaymentProposalResponse |
| POST | `/api/v1/accounts/payment-proposals/{proposal_id}/submit` | `submit_proposal` |  | require_tab_action(module=accounts, subtab=payment_runs, action=submit); login |  |  |
| GET | `/api/v1/accounts/payments` | `list_payments` |  | require_tab_access(module=accounts, subtab=payments); login |  | list |
| POST | `/api/v1/accounts/payments` | `create_voucher_route` | Vendor payments must not be made by the same person who booked the | require_tab_action(module=accounts, subtab=payments, action=create); login | VoucherCreate | PaymentResponse |
| GET | `/api/v1/accounts/payments/advances` | `list_open_advances` | Down payments not yet adjusted against an invoice (per SO / PO). | require_any_accounts_tab(tabs=payments\|outstanding); login |  |  |
| POST | `/api/v1/accounts/payments/allocate` | `allocate_route` |  | require_feature_action(module=accounts, tab=payments, feature=allocation, action=edit); login | AllocateCreate |  |
| DELETE | `/api/v1/accounts/payments/allocations/{allocation_id}` | `remove_allocation_route` |  | require_feature_action(module=accounts, tab=payments, feature=allocation, action=edit); login |  |  |
| GET | `/api/v1/accounts/payments/deduction-reasons` | `deduction_reasons` |  | require_tab_access(module=accounts, subtab=payments); login |  |  |
| GET | `/api/v1/accounts/payments/open-items` | `list_open_items` | What can be settled for a party: open invoices, and advances / notes / | require_tab_access(module=accounts, subtab=payments); login |  |  |
| POST | `/api/v1/accounts/payments/pay-invoice` | `pay_invoice_route` | Pay one vendor bill — recorded and sent for payment approval. | require_tab_action(module=accounts, subtab=payments, action=create); login | PaymentCreate | PaymentResponse |
| POST | `/api/v1/accounts/payments/write-off` | `write_off_route` | Clear what is left on one bill without cash (residual paise, an | require_feature_action(module=accounts, tab=payments, feature=write_offs, action=create); login | WriteOffCreate | DeductionResponse |
| GET | `/api/v1/accounts/payments/write-offs` | `list_write_offs` |  | require_feature_action(module=accounts, tab=payments, feature=write_offs, action=view); login |  | list |
| POST | `/api/v1/accounts/payments/write-offs/{adjustment_id}/cancel` | `cancel_write_off_route` |  | require_feature_action(module=accounts, tab=payments, feature=write_offs, action=cancel); login | VoucherCancelPayload | DeductionResponse |
| GET | `/api/v1/accounts/payments/{payment_id}` | `get_payment` |  | require_tab_access(module=accounts, subtab=payments); login |  | PaymentResponse |
| POST | `/api/v1/accounts/payments/{payment_id}/cancel` | `cancel_voucher_route` |  | require_feature_action(module=accounts, tab=payments, feature=cancellation, action=cancel); login | VoucherCancelPayload | PaymentResponse |
| GET | `/api/v1/accounts/period-close` | `list_period_closes` |  | require_tab_access(module=accounts, subtab=period_close); login |  | list |
| POST | `/api/v1/accounts/period-close/{period}/close` | `close_period_route` | Closing a month goes through the approval engine ('Accounting period | require_tab_action(module=accounts, subtab=period_close, action=approve); login | ClosePeriodPayload | PeriodCloseResponse |
| POST | `/api/v1/accounts/period-close/{period}/reopen` | `reopen_period_route` |  | require_tab_action(module=accounts, subtab=period_close, action=approve); login | ReopenPeriodPayload | PeriodCloseResponse |
| GET | `/api/v1/accounts/product-costing/costable-items` | `costable_items` | Items with a draft or active production BOM — what can be costed. | require_costing_view; login |  |  |
| GET | `/api/v1/accounts/product-costing/estimates` | `list_estimates` |  | require_costing_view; login |  |  |
| POST | `/api/v1/accounts/product-costing/estimates` | `run_estimate` |  | require_tab_action(module=accounts, subtab=product_costing, action=create); login | CostEstimateRunPayload |  |
| GET | `/api/v1/accounts/product-costing/estimates/{estimate_id}` | `get_estimate` |  | require_costing_view; login |  |  |
| POST | `/api/v1/accounts/product-costing/estimates/{estimate_id}/cancel` | `cancel_estimate` |  | require_tab_action(module=accounts, subtab=product_costing, action=delete); login | CostEstimateCancelPayload |  |
| POST | `/api/v1/accounts/product-costing/estimates/{estimate_id}/mark` | `mark_estimate` |  | require_tab_action(module=accounts, subtab=product_costing, action=edit); login |  |  |
| POST | `/api/v1/accounts/product-costing/estimates/{estimate_id}/release` | `release_estimate` |  | require_tab_action(module=accounts, subtab=product_costing, action=approve); login | CostEstimateReleasePayload |  |
| POST | `/api/v1/accounts/product-costing/estimates/{estimate_id}/unmark` | `unmark_estimate` |  | require_tab_action(module=accounts, subtab=product_costing, action=edit); login |  |  |
| POST | `/api/v1/accounts/product-costing/preview` | `preview_estimate` |  | require_costing_view; login | CostEstimateRunPayload |  |
| GET | `/api/v1/accounts/product-costing/price-history` | `price_history` |  | require_price_history_view; require_costing_view; login |  |  |
| GET | `/api/v1/accounts/product-costing/work-orders` | `order_variance_list` |  | require_order_variance_view; require_costing_view; login |  |  |
| GET | `/api/v1/accounts/product-costing/work-orders/{work_order_id}` | `order_variance` |  | require_order_variance_view; require_costing_view; login |  |  |
| GET | `/api/v1/accounts/product-costing/workstations` | `workstation_lookup` |  | require_costing_view; login |  |  |
| GET | `/api/v1/accounts/profit-centers` | `list_profit_centers` |  | require_any_accounts_tab(tabs=profit_centers\|financial_reports); login |  |  |
| POST | `/api/v1/accounts/profit-centers` | `create_profit_center` |  | require_tab_action(module=accounts, subtab=profit_centers, action=create); login | ProfitCenterCreate |  |
| POST | `/api/v1/accounts/profit-centers/assign` | `assign_profit_center` |  | require_feature_action(module=accounts, tab=profit_centers, feature=assignment, action=edit); login | ProfitCenterAssignPayload |  |
| GET | `/api/v1/accounts/profit-centers/meta` | `profit_center_meta` |  | require_any_accounts_tab(tabs=profit_centers\|financial_reports); login |  |  |
| POST | `/api/v1/accounts/profit-centers/rederive` | `rederive_profit_centers` |  | require_feature_action(module=accounts, tab=profit_centers, feature=assignment, action=edit); login | ProfitCenterRederivePayload |  |
| GET | `/api/v1/accounts/profit-centers/report/line-items` | `profit_center_line_items` |  | _require_pl_report; login |  |  |
| GET | `/api/v1/accounts/profit-centers/report/pl` | `profit_center_pl` |  | _require_pl_report; login |  |  |
| DELETE | `/api/v1/accounts/profit-centers/{pc_id}` | `delete_profit_center` |  | require_tab_action(module=accounts, subtab=profit_centers, action=delete); login |  |  |
| PATCH | `/api/v1/accounts/profit-centers/{pc_id}` | `update_profit_center` |  | require_tab_action(module=accounts, subtab=profit_centers, action=edit); login | ProfitCenterUpdate |  |
| GET | `/api/v1/accounts/receivables/meta` | `receivables_meta` |  | _receivables_viewer; login |  |  |
| GET | `/api/v1/accounts/reports/ap-aging` | `ap_aging_route` | as_of = key date: bills open on that date, at the amount due then. | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/ar-aging` | `ar_aging_route` | as_of = key date: bills open on that date, at the amount due then. | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/balance-sheet` | `balance_sheet_route` |  | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/cash-flow` | `cash_flow_route` |  | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/cost-center-actuals` | `cost_center_actuals_route` |  | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/cost-center-line-items` | `cost_center_line_items_route` |  | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/day-book` | `day_book_route` |  | require_tab_access(module=accounts, subtab=day_book); login |  |  |
| GET | `/api/v1/accounts/reports/gl-ledger` | `gl_ledger_route` |  | require_any_accounts_tab(tabs=ledger_statement\|bank_book\|financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/internal-orders` | `internal_orders_overview_route` |  | require_any_accounts_tab(tabs=financial_reports\|internal_orders); login |  |  |
| GET | `/api/v1/accounts/reports/internal-orders/{internal_order_id}` | `internal_order_report_route` |  | require_any_accounts_tab(tabs=financial_reports\|internal_orders); login |  |  |
| GET | `/api/v1/accounts/reports/monthly-pack` | `monthly_report_pack_route` |  | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/profit-and-loss` | `profit_and_loss_route` |  | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/profitability` | `profitability_report` |  | require_tab_access(module=accounts, subtab=profitability); login |  |  |
| GET | `/api/v1/accounts/reports/profitability/line-items` | `profitability_line_items` |  | require_feature_action(module=accounts, tab=profitability, feature=line_items, action=view); login |  |  |
| GET | `/api/v1/accounts/reports/trial-balance` | `trial_balance_route` |  | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/variance-analysis` | `variance_analysis_route` |  | require_tab_access(module=accounts, subtab=financial_reports); login |  |  |
| GET | `/api/v1/accounts/reports/year-end` | `year_end_preview_route` |  | require_tab_access(module=accounts, subtab=year_end_close); login |  |  |
| POST | `/api/v1/accounts/reports/year-end/close` | `year_end_close_route` | Closing a financial year goes through the approval engine ('Financial | require_tab_action(module=accounts, subtab=year_end_close, action=approve); login |  |  |
| POST | `/api/v1/accounts/reports/year-end/reopen` | `year_end_reopen_route` |  | require_tab_action(module=accounts, subtab=year_end_close, action=approve); login |  |  |
| POST | `/api/v1/accounts/sales-billing/invoices` | `create_invoice_from_sales_order` |  | require_feature_action(module=accounts, tab=sales_invoices, feature=bill_from_so, action=create); login | SalesBillingInvoiceCreate | ARTransactionResponse |
| GET | `/api/v1/accounts/sales-billing/orders` | `billable_orders` | Confirmed orders with something billable now — the SO picker. | require_feature_action(module=accounts, tab=sales_invoices, feature=bill_from_so, action=create); login; require_feature_action(module=accounts, tab=… |  |  |
| GET | `/api/v1/accounts/sales-billing/orders/{so_id}` | `billable_milestones` |  | require_feature_action(module=accounts, tab=sales_invoices, feature=bill_from_so, action=create); login; require_feature_action(module=accounts, tab=… |  |  |
| GET | `/api/v1/accounts/setup` | `get_setup` |  | require_app_access(app_name=accounts); login |  | AccountsSetupResponse |
| GET | `/api/v1/accounts/vendor-invoices` | `list_vendor_invoices` |  | require_tab_access(module=accounts, subtab=purchase_invoices); login |  | list |
| POST | `/api/v1/accounts/vendor-invoices` | `create_vendor_invoice_route` |  | require_tab_action(module=accounts, subtab=purchase_invoices, action=create); login | VendorInvoiceCreate | VendorInvoiceResponse |
| GET | `/api/v1/accounts/vendor-invoices/match-preview` | `match_preview` |  | require_tab_access(module=accounts, subtab=purchase_invoices); login |  | MatchPreviewResponse |
| POST | `/api/v1/accounts/vendor-invoices/match-preview` | `match_preview_lines` | Line-level 3-way match preview: each bill line (po_item_id, quantity, | require_tab_access(module=accounts, subtab=purchase_invoices); login | MatchPreviewLinesPayload | MatchPreviewResponse |
| PATCH | `/api/v1/accounts/vendor-invoices/{invoice_id}/payment-block` | `set_payment_block` |  | require_tab_action(module=accounts, subtab=payments, action=edit); login | PaymentBlockPayload |  |
| GET | `/api/v1/accounts/vendor-invoices/{vendor_invoice_id}` | `get_vendor_invoice` |  | require_tab_access(module=accounts, subtab=purchase_invoices); login |  | VendorInvoiceResponse |
| POST | `/api/v1/accounts/vendor-invoices/{vendor_invoice_id}/approve-variance` | `approve_variance_route` | Kept for the old button: approves the invoice's current approval stage | require_feature_action(module=accounts, tab=purchase_invoices, feature=variance_approval, action=approve); login | ApproveVariancePayload | VendorInvoiceResponse |
| POST | `/api/v1/accounts/vendor-invoices/{vendor_invoice_id}/cancel` | `cancel_vendor_invoice_route` |  | require_tab_access(module=accounts, subtab=purchase_invoices); login | VendorInvoiceCancelPayload | VendorInvoiceResponse |
| POST | `/api/v1/accounts/vendor-invoices/{vendor_invoice_id}/post` | `post_vendor_invoice_route` | The approver's one click: approves the invoice's current approval stage | require_tab_action(module=accounts, subtab=purchase_invoices, action=approve); login |  | VendorInvoiceResponse |
| GET | `/api/v1/accounts/vendor-invoices/{vendor_invoice_id}/settlements` | `vendor_invoice_settlements` |  | require_feature_action(module=accounts, tab=purchase_invoices, feature=settlements, action=view); login |  |  |
| POST | `/api/v1/accounts/vendor-invoices/{vendor_invoice_id}/submit` | `submit_vendor_invoice_route` | Send a recorded bill to its approvers (Organization › Approval Workflows, | require_tab_action(module=accounts, subtab=purchase_invoices, action=submit); login |  | VendorInvoiceResponse |
| GET | `/api/v1/accounts/vendors` | `list_vendors` |  | require_any_app_access(app_names=accounts\|p2p\|purchase); login |  | list |
| POST | `/api/v1/accounts/vendors` | `create_vendor` |  | require_tab_action(module=accounts, subtab=vendors, action=create); login | VendorCreate | VendorResponse |
| DELETE | `/api/v1/accounts/vendors/{vendor_id}` | `delete_vendor` |  | require_tab_access(module=accounts, subtab=vendors); login |  |  |
| PATCH | `/api/v1/accounts/vendors/{vendor_id}` | `update_vendor` |  | require_tab_action(module=accounts, subtab=vendors, action=edit); login | VendorUpdate | VendorResponse |
| POST | `/api/v1/accounts/vendors/{vendor_id}/bank-change/approve` | `approve_bank_change` | Second person's approval: the pending bank details replace the live ones. Four-eyes: not … | require_tab_access(module=accounts, subtab=vendors); login | Union | VendorResponse |
| POST | `/api/v1/accounts/vendors/{vendor_id}/bank-change/reject` | `reject_bank_change` | Throw the pending bank details away; the live ones stay. The person who asked can withdra… | require_tab_access(module=accounts, subtab=vendors); login | Union | VendorResponse |
