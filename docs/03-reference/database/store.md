# Database dictionary: store

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


38 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `store_batches`

Model: `StoreBatch`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `batch_number` | VARCHAR(100) | NN |  |  |
| `heat_number` | VARCHAR(100) |  |  |  |
| `vendor_id` | INTEGER |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `grn_id` | INTEGER |  |  | p2p_goods_receipts.id |
| `grn_item_id` | INTEGER |  |  | p2p_goods_receipt_items.id |
| `location_id` | INTEGER |  |  | store_locations.id |
| `received_qty` | FLOAT | NN | 0 |  |
| `accepted_qty` | FLOAT |  |  |  |
| `received_date` | DATE |  |  |  |
| `mfg_date` | DATE |  |  |  |
| `expiry_date` | DATE |  |  |  |
| `tc_number` | VARCHAR(100) |  |  |  |
| `tc_file_name` | VARCHAR(255) |  |  |  |
| `tc_file_path` | VARCHAR(1000) |  |  |  |
| `tc_content_type` | VARCHAR(150) |  |  |  |
| `tc_uploaded_by_id` | INTEGER |  |  | users.id |
| `tc_uploaded_at` | DATETIME |  |  |  |
| `status` | VARCHAR(20) | NN | active |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_batches_batch_number` (batch_number); `ix_store_batches_grn_id` (grn_id); `ix_store_batches_grn_item_id` (grn_item_id); `ix_store_batches_heat_number` (heat_number); `ix_store_batches_item_id` (item_id)

## `store_bin_moves`

Model: `StoreBinMove`. Bin-to-bin move inside ONE store (SAP LT10 / LS-transfer): the stock

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `move_number` | VARCHAR(50) | NN U |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `from_bin_id` | INTEGER |  |  | store_bins.id |
| `to_bin_id` | INTEGER |  |  | store_bins.id |
| `quantity` | FLOAT | NN |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `move_date` | DATE | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_bin_moves_from_bin_id` (from_bin_id); `ix_store_bin_moves_item_id` (item_id); `ix_store_bin_moves_location_id` (location_id); `ix_store_bin_moves_move_number` (move_number) unique; `ix_store_bin_moves_to_bin_id` (to_bin_id)

## `store_bins`

Model: `StoreBin`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `parent_id` | INTEGER |  |  | store_bins.id |
| `bin_type` | VARCHAR(10) | NN |  |  |
| `code` | VARCHAR(30) | NN |  |  |
| `name` | VARCHAR(150) |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_bins_location_id` (location_id)

## `store_doc_types`

Model: `StoreDocType`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `kind` | VARCHAR(30) | NN |  |  |
| `value` | VARCHAR(50) | NN |  |  |
| `label` | VARCHAR(100) | NN |  |  |
| `stock_effect` | VARCHAR(20) |  |  |  |
| `requires_issue` | BOOLEAN | NN | False |  |
| `approver_rule` | VARCHAR(30) | NN | none |  |
| `approver_user_ids` | JSONB |  | fn |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_doc_types_kind` (kind)

## `store_item_categories`

Model: `StoreItemCategory`. Item category master. Self-referencing via parent_id so the same

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `item_type` | VARCHAR(50) |  |  |  |
| `parent_id` | INTEGER |  |  | store_item_categories.id |
| `is_active` | BOOLEAN | NN | True |  |
| `purchase_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `sales_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `part_code_mode` | VARCHAR(20) | NN | off |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_item_plants`

Model: `StoreItemPlant`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `branch_id` | INTEGER | NN |  | branches.id |
| `mrp_type` | VARCHAR(20) | NN | reorder_point |  |
| `procurement_type` | VARCHAR(10) | NN | buy |  |
| `reorder_level` | FLOAT |  |  |  |
| `safety_stock` | FLOAT |  |  |  |
| `minimum_stock` | FLOAT |  |  |  |
| `maximum_stock` | FLOAT |  |  |  |
| `reorder_quantity` | FLOAT |  |  |  |
| `lead_time_days` | INTEGER |  |  |  |
| `inhouse_production_days` | INTEGER |  |  |  |
| `default_location_id` | INTEGER |  |  | store_locations.id |
| `purchasing_blocked` | BOOLEAN | NN | False |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_item_plants_branch_id` (branch_id); `ix_store_item_plants_item_id` (item_id)

## `store_item_types`

Model: `StoreItemType`. Item type master (Material, Service, ...). `value` is what items and

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `value` | VARCHAR(50) | NN U |  |  |
| `label` | VARCHAR(100) | NN |  |  |
| `prefix` | VARCHAR(6) | NN U |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_item_valuations`

Model: `StoreItemValuation`. Running company-wide quantity and value of one item. Not audited row by

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `item_id` | INTEGER | PK NN |  | store_items.id |
| `qty` | NUMERIC(18, 4) | NN | 0 |  |
| `value` | NUMERIC(18, 2) | NN | 0 |  |
| `avg_rate` | NUMERIC(18, 4) |  |  |  |
| `last_receipt_rate` | NUMERIC(18, 4) |  |  |  |
| `last_receipt_date` | DATE |  |  |  |
| `last_receipt_ref` | VARCHAR(100) |  |  |  |
| `unvalued_qty` | NUMERIC(18, 4) | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_item_vendor_names`

Model: `StoreItemVendorName`. The name a vendor's bill gives an Item Master item (owner, 2026-11-13). Learnt from the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `vendor_id` | INTEGER | NN |  | vendors.id |
| `store_item_id` | INTEGER | NN |  | store_items.id |
| `invoice_name` | VARCHAR(255) | NN |  |  |
| `name_key` | VARCHAR(255) | NN |  |  |
| `times_used` | INTEGER | NN | 1 |  |
| `last_used_on` | DATE |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_item_vendor_names_store_item_id` (store_item_id)

## `store_items`

Model: `StoreItem`. Item Master. category/subcategory are free-text (not FK'd to

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_code` | VARCHAR(50) | NN U |  |  |
| `item_name` | VARCHAR(200) | NN |  |  |
| `item_type` | VARCHAR(50) |  |  |  |
| `category` | VARCHAR(100) |  |  |  |
| `subcategory` | VARCHAR(100) |  |  |  |
| `description` | TEXT |  |  |  |
| `uom` | VARCHAR(20) |  |  |  |
| `secondary_uom` | VARCHAR(20) |  |  |  |
| `conversion_factor` | FLOAT |  |  |  |
| `manufacturer` | VARCHAR(150) |  |  |  |
| `manufacturer_part_number` | VARCHAR(100) |  |  |  |
| `part_number` | VARCHAR(100) |  |  |  |
| `hsn_sac_code` | VARCHAR(20) |  |  |  |
| `material_grade` | VARCHAR(100) |  |  |  |
| `specification` | TEXT |  |  |  |
| `make` | VARCHAR(100) |  |  |  |
| `model` | VARCHAR(100) |  |  |  |
| `batch_controlled` | BOOLEAN | NN | False |  |
| `serial_controlled` | BOOLEAN | NN | False |  |
| `expiry_controlled` | BOOLEAN | NN | False |  |
| `shelf_life_days` | INTEGER |  |  |  |
| `inspection_on_receipt` | BOOLEAN | NN | False |  |
| `test_certificate_required` | BOOLEAN | NN | False |  |
| `minimum_stock` | FLOAT |  |  |  |
| `maximum_stock` | FLOAT |  |  |  |
| `reorder_level` | FLOAT |  |  |  |
| `safety_stock` | FLOAT |  |  |  |
| `reorder_quantity` | FLOAT |  |  |  |
| `standard_cost` | FLOAT |  |  |  |
| `moving_average_cost` | FLOAT |  |  |  |
| `lead_time_days` | INTEGER |  |  |  |
| `legacy_code` | VARCHAR(50) | U |  |  |
| `unit_names` | JSONB |  |  |  |
| `min_order_qty` | FLOAT |  |  |  |
| `gst_rate` | NUMERIC(7, 3) |  |  |  |
| `preferred_vendor_id` | INTEGER |  |  | vendors.id |
| `purchase_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `sales_gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `status` | VARCHAR(20) | NN | active |  |
| `needs_review` | BOOLEAN | NN | False |  |
| `photo_path` | VARCHAR(500) |  |  |  |
| `photo_content_type` | VARCHAR(100) |  |  |  |
| `plant` | VARCHAR(100) |  |  |  |
| `preferred_warehouse_id` | INTEGER |  |  | store_locations.id |
| `preferred_supplier` | VARCHAR(150) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_items_legacy_code` (legacy_code) unique

## `store_job_work_receipt_components`

Model: `StoreJobWorkReceiptComponent`. One challan line's material used up at the vendor for this receipt:

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `receipt_id` | INTEGER | NN |  | store_job_work_receipts.id |
| `issue_item_id` | INTEGER | NN |  | store_material_issue_items.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `consumed_quantity` | FLOAT | NN | 0 |  |
| `scrap_quantity` | FLOAT | NN | 0 |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `value` | NUMERIC(18, 2) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_job_work_receipt_components_issue_item_id` (issue_item_id); `ix_store_job_work_receipt_components_receipt_id` (receipt_id)

## `store_job_work_receipt_outputs`

Model: `StoreJobWorkReceiptOutput`. One processed item received on the receipt. `cost_share_pct` is the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `receipt_id` | INTEGER | NN |  | store_job_work_receipts.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `quantity` | FLOAT | NN |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `purchase_order_item_id` | INTEGER |  |  | p2p_purchase_order_items.id |
| `job_charge_rate` | NUMERIC(18, 4) |  |  |  |
| `cost_share_pct` | FLOAT |  |  |  |
| `component_value` | NUMERIC(18, 2) |  |  |  |
| `unit_cost` | NUMERIC(18, 4) |  |  |  |
| `inspection_lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_job_work_receipt_outputs_item_id` (item_id); `ix_store_job_work_receipt_outputs_receipt_id` (receipt_id)

## `store_job_work_receipts`

Model: `StoreJobWorkReceipt`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `receipt_number` | VARCHAR(50) | NN U |  |  |
| `issue_id` | INTEGER | NN |  | store_material_issues.id |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `receipt_date` | DATE | NN |  |  |
| `vendor_challan_number` | VARCHAR(50) |  |  |  |
| `output_item_id` | INTEGER | NN |  | store_items.id |
| `output_quantity` | FLOAT | NN |  |  |
| `output_batch_number` | VARCHAR(100) |  |  |  |
| `purchase_order_id` | INTEGER |  |  | p2p_purchase_orders.id |
| `purchase_order_item_id` | INTEGER |  |  | p2p_purchase_order_items.id |
| `job_charge_rate` | NUMERIC(18, 4) |  |  |  |
| `component_value` | NUMERIC(18, 2) |  |  |  |
| `output_unit_cost` | NUMERIC(18, 4) |  |  |  |
| `inspection_lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_job_work_receipts_issue_id` (issue_id); `ix_store_job_work_receipts_receipt_number` (receipt_number) unique

## `store_locations`

Model: `StoreLocation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `name` | VARCHAR(150) | NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `warehouse_type` | VARCHAR(100) |  |  |  |
| `manager_user_id` | INTEGER |  |  | users.id |
| `address` | TEXT |  |  |  |
| `storage_type` | VARCHAR(100) |  |  |  |
| `inventory_type` | VARCHAR(100) |  |  |  |
| `operating_hours` | VARCHAR(150) |  |  |  |
| `status` | VARCHAR(30) | NN | active |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_material_issue_items`

Model: `StoreMaterialIssueItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `issue_id` | INTEGER | NN |  | store_material_issues.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `quantity` | FLOAT | NN |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `dc_name` | VARCHAR(255) |  |  |  |
| `bin_id` | INTEGER |  |  | store_bins.id |
| `serial_numbers` | JSONB |  |  |  |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_material_issue_items_order_project_element_id` (order_project_element_id)

## `store_material_issues`

Model: `StoreMaterialIssue`. Material issued out of a warehouse to a department/project — posts an

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `issue_number` | VARCHAR(50) | NN U |  |  |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `requested_by_id` | INTEGER |  |  | users.id |
| `department_id` | INTEGER |  |  | departments.id |
| `project_or_work_order` | VARCHAR(150) |  |  |  |
| `p2p_request_id` | INTEGER |  |  | p2p_requests.id |
| `issue_type` | VARCHAR(50) |  |  |  |
| `challan_number` | VARCHAR(50) |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `expected_return_date` | DATE |  |  |  |
| `jobwork_reminded_days` | INTEGER |  |  |  |
| `maintenance_work_order_id` | INTEGER |  |  | maintenance_work_orders.id |
| `asset_id` | INTEGER |  |  | maintenance_assets.id |
| `ncr_id` | INTEGER |  |  | quality_ncrs.id |
| `inspection_lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `process` | VARCHAR(30) |  |  |  |
| `output_item_id` | INTEGER |  |  | store_items.id |
| `output_items` | JSONB |  |  |  |
| `purpose` | VARCHAR(20) |  |  |  |
| `returnable` | BOOLEAN |  |  |  |
| `destructive` | BOOLEAN |  |  |  |
| `site_address` | TEXT |  |  |  |
| `vehicle_number` | VARCHAR(50) |  |  |  |
| `transporter` | VARCHAR(150) |  |  |  |
| `lr_number` | VARCHAR(50) |  |  |  |
| `scrap_buyer` | VARCHAR(255) |  |  |  |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `service_request_id` | INTEGER |  |  | erp_service_requests.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `project_stock_override_reason` | TEXT |  |  |  |
| `issue_date` | DATE | NN |  |  |
| `issued_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_material_issues_issue_number` (issue_number) unique; `ix_store_material_issues_order_project_element_id` (order_project_element_id); `ix_store_material_issues_order_project_id` (order_project_id); `ix_store_material_issues_service_request_id` (service_request_id)

## `store_material_return_approvals`

Model: `StoreMaterialReturnApproval`. One approver group a return needs (e.g. "Department head — Damaged").

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `return_id` | INTEGER | NN |  | store_material_returns.id |
| `rule` | VARCHAR(30) | NN |  |  |
| `label` | VARCHAR(200) | NN |  |  |
| `approver_user_ids` | JSONB | NN | fn |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `acted_by_id` | INTEGER |  |  | users.id |
| `acted_at` | DATETIME |  |  |  |
| `comment` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_material_return_approvals_return_id` (return_id)

## `store_material_return_items`

Model: `StoreMaterialReturnItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `return_id` | INTEGER | NN |  | store_material_returns.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `quantity` | FLOAT | NN |  |  |
| `condition` | VARCHAR(50) | NN | good |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `bin_id` | INTEGER |  |  | store_bins.id |
| `serial_numbers` | JSONB |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_material_returns`

Model: `StoreMaterialReturn`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `return_number` | VARCHAR(50) | NN U |  |  |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `source_type` | VARCHAR(50) | NN | issue |  |
| `source_issue_id` | INTEGER |  |  | store_material_issues.id |
| `source_description` | VARCHAR(255) |  |  |  |
| `reason` | TEXT |  |  |  |
| `return_date` | DATE | NN |  |  |
| `returned_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `department_id` | INTEGER |  |  | departments.id |
| `status` | VARCHAR(20) | NN | approved |  |
| `decided_at` | DATETIME |  |  |  |
| `rejected_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_material_returns_return_number` (return_number) unique

## `store_physical_count_items`

Model: `StorePhysicalCountItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `count_id` | INTEGER | NN |  | store_physical_counts.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `book_quantity` | FLOAT | NN |  |  |
| `first_counted_quantity` | FLOAT |  |  |  |
| `counted_quantity` | FLOAT |  |  |  |
| `count_rounds` | INTEGER | NN | 0 |  |
| `counted_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_physical_count_items_count_id` (count_id); `ix_store_physical_count_items_item_id` (item_id)

## `store_physical_counts`

Model: `StorePhysicalCount`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `count_number` | VARCHAR(50) | NN U |  |  |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `count_date` | DATE | NN |  |  |
| `scope` | VARCHAR(255) |  |  |  |
| `bin_id` | INTEGER |  |  | store_bins.id |
| `blind` | BOOLEAN | NN | True |  |
| `status` | VARCHAR(20) | NN | counting |  |
| `remarks` | TEXT |  |  |  |
| `adjustment_id` | INTEGER |  |  | store_stock_adjustments.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `submitted_by_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_physical_counts_count_number` (count_number) unique; `ix_store_physical_counts_location_id` (location_id); `ix_store_physical_counts_status` (status)

## `store_pre_po_receipt_attachments`

Model: `StorePrePoReceiptAttachment`. A file (vendor invoice, delivery challan, ...) attached to a Before-PO

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `receipt_id` | INTEGER | NN |  | store_pre_po_receipts.id |
| `doc_type` | VARCHAR(20) | NN | other |  |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_pre_po_receipt_attachments_receipt_id` (receipt_id)

## `store_pre_po_receipt_items`

Model: `StorePrePoReceiptItem`. One Item Master line of a Before-PO receipt (always by store_item_id).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `receipt_id` | INTEGER | NN |  | store_pre_po_receipts.id |
| `store_item_id` | INTEGER | NN |  | store_items.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `invoice_item_name` | VARCHAR(255) |  |  |  |
| `unit` | VARCHAR(20) |  |  |  |
| `quantity` | FLOAT | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `unit_rate` | FLOAT |  |  |  |
| `receipt_posting` | VARCHAR(10) |  |  |  |
| `inspection_lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `settled_qty` | FLOAT | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_pre_po_receipt_items_receipt_id` (receipt_id); `ix_store_pre_po_receipt_items_store_item_id` (store_item_id)

## `store_pre_po_receipts`

Model: `StorePrePoReceipt`. Goods that physically arrived before their purchase order exists.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `receipt_number` | VARCHAR(50) | NN U |  |  |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `vendor_name` | VARCHAR(255) | NN |  |  |
| `received_date` | DATE | NN |  |  |
| `store_location_id` | INTEGER |  |  | store_locations.id |
| `delivery_challan_number` | VARCHAR(100) |  |  |  |
| `delivery_challan_date` | DATE |  |  |  |
| `manual_po_number` | VARCHAR(100) |  |  |  |
| `manual_po_date` | DATE |  |  |  |
| `vendor_invoice_number` | VARCHAR(100) |  |  |  |
| `vendor_invoice_date` | DATE |  |  |  |
| `remarks` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | pending_po |  |
| `p2p_request_id` | INTEGER |  |  | p2p_requests.id |
| `purchase_order_id` | INTEGER |  |  | p2p_purchase_orders.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `cancelled_by_id` | INTEGER |  |  | users.id |
| `cancelled_at` | DATETIME |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `stock_posted` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_pre_po_receipts_p2p_request_id` (p2p_request_id); `ix_store_pre_po_receipts_purchase_order_id` (purchase_order_id); `ix_store_pre_po_receipts_receipt_number` (receipt_number) unique; `ix_store_pre_po_receipts_vendor_id` (vendor_id)

## `store_serial_events`

Model: `StoreSerialEvent`. Serial history: one row per movement of one serialised unit.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `serial_id` | INTEGER | NN |  | store_serial_numbers.id |
| `event` | VARCHAR(30) | NN |  |  |
| `from_status` | VARCHAR(20) |  |  |  |
| `to_status` | VARCHAR(20) | NN |  |  |
| `location_id` | INTEGER |  |  | store_locations.id |
| `bin_id` | INTEGER |  |  | store_bins.id |
| `reference_type` | VARCHAR(30) |  |  |  |
| `reference_number` | VARCHAR(100) |  |  |  |
| `event_date` | DATE | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_serial_events_serial_id` (serial_id)

## `store_serial_numbers`

Model: `StoreSerialNumber`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `serial_no` | VARCHAR(100) | NN |  |  |
| `status` | VARCHAR(20) | NN | quality |  |
| `location_id` | INTEGER |  |  | store_locations.id |
| `bin_id` | INTEGER |  |  | store_bins.id |
| `batch_number` | VARCHAR(100) |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `grn_id` | INTEGER |  |  | p2p_goods_receipts.id |
| `grn_item_id` | INTEGER |  |  | p2p_goods_receipt_items.id |
| `received_date` | DATE |  |  |  |
| `vendor_warranty_until` | DATE |  |  |  |
| `issue_id` | INTEGER |  |  | store_material_issues.id |
| `issue_item_id` | INTEGER |  |  | store_material_issue_items.id |
| `issued_to` | VARCHAR(255) |  |  |  |
| `work_order` | VARCHAR(150) |  |  |  |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `service_request_id` | INTEGER |  |  | erp_service_requests.id |
| `transfer_item_id` | INTEGER |  |  | store_stock_transfer_items.id |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_serial_numbers_erp_project_id` (erp_project_id); `ix_store_serial_numbers_grn_id` (grn_id); `ix_store_serial_numbers_grn_item_id` (grn_item_id); `ix_store_serial_numbers_issue_id` (issue_id); `ix_store_serial_numbers_item_id` (item_id); `ix_store_serial_numbers_location_id` (location_id); `ix_store_serial_numbers_serial_no` (serial_no); `ix_store_serial_numbers_service_request_id` (service_request_id); `ix_store_serial_numbers_status` (status)

## `store_settings`

Model: `StoreSetting`. Store → Settings single values that aren't a list of types.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `key` | VARCHAR(100) | NN U |  |  |
| `value` | JSONB |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_stock_adjustment_items`

Model: `StoreStockAdjustmentItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `adjustment_id` | INTEGER | NN |  | store_stock_adjustments.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `existing_quantity` | FLOAT | NN |  |  |
| `actual_quantity` | FLOAT | NN |  |  |
| `difference` | FLOAT | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `bin_id` | INTEGER |  |  | store_bins.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_stock_adjustments`

Model: `StoreStockAdjustment`. A stock-count correction at one warehouse — once approved, posts an

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `adjustment_number` | VARCHAR(50) | NN U |  |  |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `adjustment_date` | DATE | NN |  |  |
| `reason` | TEXT |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | pending_approval |  |
| `decided_at` | DATETIME |  |  |  |
| `rejected_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_stock_adjustments_adjustment_number` (adjustment_number) unique

## `store_stock_balances`

Model: `StoreStockBalance`. One row per (item, location) — kept current by

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `on_hand_qty` | FLOAT | NN | 0 |  |
| `reserved_qty` | FLOAT | NN | 0 |  |
| `quarantine_qty` | FLOAT | NN | 0 |  |
| `quality_qty` | FLOAT | NN | 0 |  |
| `vendor_qty` | FLOAT | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_stock_balances_item_id` (item_id); `ix_store_stock_balances_location_id` (location_id)

## `store_stock_entries`

Model: `StoreStockEntry`. A manual stock entry document (Store › Stock › Record Stock Entry):

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entry_number` | VARCHAR(50) | NN U |  |  |
| `entry_type` | VARCHAR(50) | NN |  |  |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `entry_date` | DATE | NN |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `invoice_number` | VARCHAR(100) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_stock_entries_entry_number` (entry_number) unique

## `store_stock_entry_attachments`

Model: `StoreStockEntryAttachment`. Supporting document of a stock entry, stored in SharePoint.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entry_id` | INTEGER | NN |  | store_stock_entries.id |
| `file_name` | VARCHAR(255) | NN |  |  |
| `file_path` | VARCHAR(1000) | NN |  |  |
| `content_type` | VARCHAR(150) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_stock_entry_attachments_entry_id` (entry_id)

## `store_stock_reservations`

Model: `StoreStockReservation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `reservation_number` | VARCHAR(50) | NN U |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `quantity` | FLOAT | NN |  |  |
| `project` | VARCHAR(150) |  |  |  |
| `production_order` | VARCHAR(150) |  |  |  |
| `reserved_by_id` | INTEGER |  |  | users.id |
| `required_date` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | active |  |
| `remarks` | TEXT |  |  |  |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `source_type` | VARCHAR(30) |  |  |  |
| `source_id` | INTEGER |  |  |  |
| `source_reference` | VARCHAR(100) |  |  |  |
| `original_qty` | FLOAT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_stock_reservations_item_id` (item_id); `ix_store_stock_reservations_location_id` (location_id); `ix_store_stock_reservations_order_project_element_id` (order_project_element_id); `ix_store_stock_reservations_order_project_id` (order_project_id); `ix_store_stock_reservations_reservation_number` (reservation_number) unique; `ix_store_stock_reservations_source_id` (source_id)

## `store_stock_transactions`

Model: `StoreStockTransaction`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `bin_id` | INTEGER |  |  | store_bins.id |
| `transaction_type` | VARCHAR(20) | NN |  |  |
| `entry_type` | VARCHAR(50) |  |  |  |
| `quantity` | FLOAT | NN |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `reference_type` | VARCHAR(30) |  |  |  |
| `reference_number` | VARCHAR(100) |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `transaction_date` | DATE | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `unit_cost` | NUMERIC(18, 4) |  |  |  |
| `value` | NUMERIC(18, 2) |  |  |  |
| `cost_source` | VARCHAR(20) |  |  |  |
| `valuation_qty_after` | NUMERIC(18, 4) |  |  |  |
| `valuation_value_after` | NUMERIC(18, 2) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_stock_transactions_item_id` (item_id); `ix_store_stock_transactions_location_id` (location_id)

## `store_stock_transfer_items`

Model: `StoreStockTransferItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `transfer_id` | INTEGER | NN |  | store_stock_transfers.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `quantity` | FLOAT | NN |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `dispatch_value` | FLOAT |  |  |  |
| `transfer_rate` | FLOAT |  |  |  |
| `gst_rate` | FLOAT |  |  |  |
| `taxable_value` | FLOAT |  |  |  |
| `tax_amount` | FLOAT |  |  |  |
| `from_bin_id` | INTEGER |  |  | store_bins.id |
| `to_bin_id` | INTEGER |  |  | store_bins.id |
| `serial_numbers` | JSONB |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_stock_transfers`

Model: `StoreStockTransfer`. Movement of stock between two stores. Approved first, then the sending

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `transfer_number` | VARCHAR(50) | NN U |  |  |
| `from_location_id` | INTEGER | NN |  | store_locations.id |
| `to_location_id` | INTEGER | NN |  | store_locations.id |
| `transfer_date` | DATE | NN |  |  |
| `reason` | TEXT |  |  |  |
| `transferred_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | pending_approval |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `rejected_reason` | TEXT |  |  |  |
| `dispatched_by_id` | INTEGER |  |  | users.id |
| `dispatched_at` | DATETIME |  |  |  |
| `vehicle_number` | VARCHAR(30) |  |  |  |
| `transporter_name` | VARCHAR(150) |  |  |  |
| `driver_name` | VARCHAR(100) |  |  |  |
| `driver_phone` | VARCHAR(20) |  |  |  |
| `eway_bill_number` | VARCHAR(30) |  |  |  |
| `received_by_id` | INTEGER |  |  | users.id |
| `received_at` | DATETIME |  |  |  |
| `receipt_remarks` | TEXT |  |  |  |
| `document_type` | VARCHAR(20) |  |  |  |
| `inter_state` | BOOLEAN | NN | False |  |
| `tax_invoice_number` | VARCHAR(30) |  |  |  |
| `from_gstin` | VARCHAR(15) |  |  |  |
| `to_gstin` | VARCHAR(15) |  |  |  |
| `taxable_value` | FLOAT |  |  |  |
| `cgst_amount` | FLOAT |  |  |  |
| `sgst_amount` | FLOAT |  |  |  |
| `igst_amount` | FLOAT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_stock_transfers_transfer_number` (transfer_number) unique

## `store_uoms`

Model: `StoreUom`. Unit of measure master — the UOM dropdown on Store items and PR lines.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(20) | NN U |  |  |
| `label` | VARCHAR(100) | NN |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `store_valuation_events`

Model: `StoreValuationEvent`. A change in an item's value that moves no quantity. Audited.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `event_type` | VARCHAR(30) | NN |  |  |
| `value_delta` | NUMERIC(18, 2) | NN | 0 |  |
| `qty_basis` | NUMERIC(18, 4) |  |  |  |
| `rate_before` | NUMERIC(18, 4) |  |  |  |
| `rate_after` | NUMERIC(18, 4) |  |  |  |
| `reference_type` | VARCHAR(30) |  |  |  |
| `reference_number` | VARCHAR(100) |  |  |  |
| `reason` | TEXT | NN |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `approved_by_id` | INTEGER |  |  | users.id |
| `event_date` | DATE | NN |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_valuation_events_item_id` (item_id)

