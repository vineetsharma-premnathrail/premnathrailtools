# Database dictionary: production

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


21 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `production_bom_discipline_merges`

Model: `ProductionBomDisciplineMerge`. CWBPP: one electrical job BOM or hydraulic BOM merged into a Production

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bom_id` | INTEGER | NN |  | production_boms.id |
| `source_type` | VARCHAR(20) | NN |  |  |
| `source_id` | INTEGER | NN |  |  |
| `source_label` | VARCHAR(255) | NN |  |  |
| `quantities` | JSON | NN | fn |  |
| `merged_by_id` | INTEGER |  |  | users.id |
| `merged_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_bom_discipline_merges_bom_id` (bom_id)

## `production_bom_items`

Model: `ProductionBomItem`. One component line — `quantity` of a Store item per `base_quantity`

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bom_id` | INTEGER | NN |  | production_boms.id |
| `component_item_id` | INTEGER |  |  | store_items.id |
| `quantity` | FLOAT | NN |  |  |
| `scrap_percent` | FLOAT | NN | 0.0 |  |
| `remarks` | TEXT |  |  |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `make_buy` | VARCHAR(10) |  |  |  |
| `item_category` | VARCHAR(20) | NN | stock |  |
| `line_text` | TEXT |  |  |  |
| `document_id` | INTEGER |  |  | design_documents.id |
| `source_tag` | VARCHAR(255) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_bom_items_bom_id` (bom_id)

## `production_bom_operations`

Model: `ProductionBomOperation`. One routing step. Planned hours for a work order = setup_hours +

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bom_id` | INTEGER | NN |  | production_boms.id |
| `sequence` | INTEGER | NN |  |  |
| `operation_name` | VARCHAR(150) | NN |  |  |
| `workstation_id` | INTEGER |  |  | production_workstations.id |
| `setup_hours` | FLOAT | NN | 0.0 |  |
| `run_hours_per_unit` | FLOAT | NN | 0.0 |  |
| `requires_inspection` | BOOLEAN | NN | False |  |
| `instructions` | TEXT |  |  |  |
| `control_key` | VARCHAR(20) | NN | internal |  |
| `confirmation` | VARCHAR(20) | NN | optional |  |
| `print_on_job_card` | BOOLEAN | NN | True |  |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `external_cost` | FLOAT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_bom_operations_bom_id` (bom_id)

## `production_boms`

Model: `ProductionBom`. Bill of materials + routing for one product (a Store item). Components

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lock_version` | INTEGER | NN | 1 |  |
| `lock_changed_by_id` | INTEGER |  |  |  |
| `bom_number` | VARCHAR(50) | NN U |  |  |
| `product_item_id` | INTEGER | NN |  | store_items.id |
| `version` | INTEGER | NN | 1 |  |
| `base_quantity` | FLOAT | NN | 1.0 |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `description` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `activated_by_id` | INTEGER |  |  | users.id |
| `activated_at` | DATETIME |  |  |  |
| `design_bom_id` | INTEGER |  |  | design_boms.id |
| `design_bom_revision_id` | INTEGER |  |  | design_bom_revisions.id |
| `design_revision_label` | VARCHAR(10) |  |  |  |
| `transferred_at` | DATETIME |  |  |  |
| `transferred_by_id` | INTEGER |  |  | users.id |
| `valid_from` | DATE |  |  |  |
| `valid_to` | DATE |  |  |  |
| `change_number` | VARCHAR(50) |  |  |  |
| `ecn_id` | INTEGER |  |  | design_change_notices.id |
| `effectivity_type` | VARCHAR(20) |  |  |  |
| `effective_serial` | VARCHAR(100) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_production_boms_bom_number` (bom_number) unique; `ix_production_boms_design_bom_id` (design_bom_id); `ix_production_boms_design_bom_revision_id` (design_bom_revision_id); `ix_production_boms_ecn_id` (ecn_id); `ix_production_boms_product_item_id` (product_item_id)

## `production_cost_estimate_lines`

Model: `ProductionCostEstimateLine`. One itemisation row (CK13N): a component, a routing activity or an

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `estimate_id` | INTEGER | NN |  | production_cost_estimates.id |
| `line_number` | INTEGER | NN |  |  |
| `level` | INTEGER | NN | 1 |  |
| `parent_line_id` | INTEGER |  |  | production_cost_estimate_lines.id |
| `line_type` | VARCHAR(20) | NN |  |  |
| `item_id` | INTEGER |  |  | store_items.id |
| `operation_name` | VARCHAR(150) |  |  |  |
| `workstation_id` | INTEGER |  |  | production_workstations.id |
| `description` | VARCHAR(300) |  |  |  |
| `quantity` | FLOAT | NN | 0.0 |  |
| `uom` | VARCHAR(20) |  |  |  |
| `unit_cost` | FLOAT | NN | 0.0 |  |
| `amount` | FLOAT | NN | 0.0 |  |
| `material_amount` | FLOAT | NN | 0.0 |  |
| `labour_amount` | FLOAT | NN | 0.0 |  |
| `overhead_amount` | FLOAT | NN | 0.0 |  |
| `job_work_amount` | FLOAT | NN | 0.0 |  |
| `cost_source` | VARCHAR(20) | NN |  |  |
| `sub_estimate_id` | INTEGER |  |  | production_cost_estimates.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_cost_estimate_lines_estimate_id` (estimate_id)

## `production_cost_estimates`

Model: `ProductionCostEstimate`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `estimate_number` | VARCHAR(100) | NN U |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `bom_id` | INTEGER | NN |  | production_boms.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `version` | INTEGER | NN |  |  |
| `costing_date` | DATE | NN |  |  |
| `lot_size` | FLOAT | NN | 1.0 |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `material_cost` | FLOAT | NN | 0.0 |  |
| `labour_cost` | FLOAT | NN | 0.0 |  |
| `overhead_cost` | FLOAT | NN | 0.0 |  |
| `job_work_cost` | FLOAT | NN | 0.0 |  |
| `total_cost` | FLOAT | NN | 0.0 |  |
| `unit_cost` | FLOAT | NN | 0.0 |  |
| `material_overhead_pct` | FLOAT | NN | 0.0 |  |
| `labour_overhead_pct` | FLOAT | NN | 0.0 |  |
| `warnings` | JSON | NN | fn |  |
| `valid_from` | DATE |  |  |  |
| `valid_to` | DATE |  |  |  |
| `previous_standard_cost` | FLOAT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `marked_by_id` | INTEGER |  |  | users.id |
| `marked_at` | DATETIME |  |  |  |
| `released_by_id` | INTEGER |  |  | users.id |
| `released_at` | DATETIME |  |  |  |
| `cancelled_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_cost_estimates_bom_id` (bom_id); `ix_production_cost_estimates_estimate_number` (estimate_number) unique; `ix_production_cost_estimates_item_id` (item_id); `ix_production_cost_estimates_status` (status)

## `production_mrp_exceptions`

Model: `ProductionMrpException`. An exception message of a run (MD06 collective list).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `run_id` | INTEGER | NN |  | production_mrp_runs.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `item_id` | INTEGER |  |  | store_items.id |
| `code` | VARCHAR(30) | NN |  |  |
| `message` | TEXT | NN |  |  |
| `element_type` | VARCHAR(30) |  |  |  |
| `element_ref` | VARCHAR(200) |  |  |  |
| `element_date` | DATE |  |  |  |
| `suggested_date` | DATE |  |  |  |
| `quantity` | FLOAT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_mrp_exceptions_code` (code); `ix_production_mrp_exceptions_item_id` (item_id); `ix_production_mrp_exceptions_run_id` (run_id)

## `production_mrp_runs`

Model: `ProductionMrpRun`. One MRP run (MD01N) for a plant — the run log.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `run_number` | VARCHAR(50) | NN U |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `include_unassigned` | BOOLEAN | NN | True |  |
| `status` | VARCHAR(20) | NN | running |  |
| `parameters` | JSON | NN | fn |  |
| `started_at` | DATETIME |  |  |  |
| `finished_at` | DATETIME |  |  |  |
| `run_by_id` | INTEGER |  |  | users.id |
| `items_planned` | INTEGER | NN | 0 |  |
| `planned_orders_created` | INTEGER | NN | 0 |  |
| `make_orders` | INTEGER | NN | 0 |  |
| `buy_orders` | INTEGER | NN | 0 |  |
| `planned_orders_deleted` | INTEGER | NN | 0 |  |
| `exceptions_count` | INTEGER | NN | 0 |  |
| `item_results` | JSON | NN | fn |  |
| `log` | JSON | NN | fn |  |
| `error` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_mrp_runs_branch_id` (branch_id); `ix_production_mrp_runs_run_number` (run_number) unique

## `production_order_cost_postings`

Model: `ProductionOrderCostPosting`. CO line item of a work order (SAP KOB1): one dated, valued material

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `work_order_id` | INTEGER | NN |  | production_work_orders.id |
| `posting_type` | VARCHAR(20) | NN |  |  |
| `posting_date` | DATE | NN |  |  |
| `item_id` | INTEGER |  |  | store_items.id |
| `quantity` | FLOAT | NN | 0.0 |  |
| `unit_cost` | FLOAT | NN | 0.0 |  |
| `amount` | FLOAT | NN | 0.0 |  |
| `cost_source` | VARCHAR(20) |  |  |  |
| `stock_transaction_id` | INTEGER |  |  | store_stock_transactions.id |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_order_cost_postings_posting_date` (posting_date); `ix_production_order_cost_postings_work_order_id` (work_order_id)

## `production_planned_orders`

Model: `ProductionPlannedOrder`. A planned order (MD11-MD13): quantity of an item to make or buy,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `order_number` | VARCHAR(50) | NN U |  |  |
| `run_id` | INTEGER |  |  | production_mrp_runs.id |
| `source` | VARCHAR(10) | NN | mrp |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `procurement` | VARCHAR(10) | NN |  |  |
| `bom_id` | INTEGER |  |  | production_boms.id |
| `quantity` | FLOAT | NN |  |  |
| `start_date` | DATE | NN |  |  |
| `finish_date` | DATE | NN |  |  |
| `firmed` | BOOLEAN | NN | False |  |
| `status` | VARCHAR(20) | NN | open |  |
| `demand_type` | VARCHAR(30) |  |  |  |
| `demand_ref_id` | INTEGER |  |  |  |
| `demand_label` | VARCHAR(200) |  |  |  |
| `parent_planned_order_id` | INTEGER |  |  | production_planned_orders.id |
| `sales_order_id` | INTEGER |  |  | sales_orders.id |
| `sales_schedule_id` | INTEGER |  |  | sales_order_schedules.id |
| `rrv_build_id` | INTEGER |  |  | production_rrv_builds.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `work_order_id` | INTEGER |  |  | production_work_orders.id |
| `converted_type` | VARCHAR(30) |  |  |  |
| `converted_ref_id` | INTEGER |  |  |  |
| `converted_number` | VARCHAR(50) |  |  |  |
| `converted_at` | DATETIME |  |  |  |
| `converted_by_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `changed_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_planned_orders_branch_id` (branch_id); `ix_production_planned_orders_finish_date` (finish_date); `ix_production_planned_orders_item_id` (item_id); `ix_production_planned_orders_order_number` (order_number) unique; `ix_production_planned_orders_order_project_element_id` (order_project_element_id); `ix_production_planned_orders_order_project_id` (order_project_id); `ix_production_planned_orders_rrv_build_id` (rrv_build_id); `ix_production_planned_orders_run_id` (run_id); `ix_production_planned_orders_sales_order_id` (sales_order_id); `ix_production_planned_orders_status` (status)

## `production_rework_orders`

Model: `ProductionReworkOrder`. Corrective work on a build — raised automatically when a vehicle

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rework_number` | VARCHAR(50) | NN U |  |  |
| `build_id` | INTEGER | NN |  | production_rrv_builds.id |
| `source` | VARCHAR(30) | NN | internal |  |
| `source_test_id` | INTEGER |  |  | production_rrv_tests.id |
| `quality_inspection_id` | INTEGER |  |  | quality_inspections.id |
| `work_order_id` | INTEGER |  |  | production_work_orders.id |
| `quality_ncr_id` | INTEGER |  |  | quality_ncrs.id |
| `title` | VARCHAR(255) | NN |  |  |
| `defect_description` | TEXT |  |  |  |
| `root_cause` | TEXT |  |  |  |
| `corrective_action` | TEXT |  |  |  |
| `assigned_to_id` | INTEGER |  |  | users.id |
| `due_date` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `hours_spent` | FLOAT | NN | 0.0 |  |
| `started_at` | DATETIME |  |  |  |
| `done_at` | DATETIME |  |  |  |
| `done_by_id` | INTEGER |  |  | users.id |
| `verified_at` | DATETIME |  |  |  |
| `verified_by_id` | INTEGER |  |  | users.id |
| `verification_remarks` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_production_rework_orders_build_id` (build_id); `ix_production_rework_orders_quality_inspection_id` (quality_inspection_id); `ix_production_rework_orders_rework_number` (rework_number) unique; `ix_production_rework_orders_status` (status)

## `production_rrv_build_stages`

Model: `ProductionRrvBuildStage`. One stage of one build — seeded from PRODUCTION_RRV_STAGES at create.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `build_id` | INTEGER | NN |  | production_rrv_builds.id |
| `stage_key` | VARCHAR(40) | NN |  |  |
| `sequence` | INTEGER | NN |  |  |
| `status` | VARCHAR(20) | NN | not_started |  |
| `assignee_id` | INTEGER |  |  | users.id |
| `planned_start_date` | DATE |  |  |  |
| `planned_end_date` | DATE |  |  |  |
| `started_at` | DATETIME |  |  |  |
| `completed_at` | DATETIME |  |  |  |
| `completed_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_rrv_build_stages_build_id` (build_id)

## `production_rrv_builds`

Model: `ProductionRrvBuild`. One Rail-cum-Road Vehicle being built: ties its work orders, stage

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `build_number` | VARCHAR(50) | NN U |  |  |
| `rrv_model` | VARCHAR(200) | NN |  |  |
| `customer_name` | VARCHAR(255) |  |  |  |
| `customer_po_number` | VARCHAR(100) |  |  |  |
| `customer_po_date` | DATE |  |  |  |
| `order_reference` | VARCHAR(150) |  |  |  |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `sales_order_id` | INTEGER |  |  | sales_orders.id |
| `sales_order_line_id` | INTEGER |  |  | sales_order_lines.id |
| `sales_schedule_id` | INTEGER | U |  | sales_order_schedules.id |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `vehicle_serial_number` | VARCHAR(100) |  |  |  |
| `chassis_number` | VARCHAR(100) |  |  |  |
| `engine_number` | VARCHAR(100) |  |  |  |
| `year_of_manufacture` | VARCHAR(10) |  |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `build_manager_id` | INTEGER |  |  | users.id |
| `priority` | VARCHAR(20) | NN | standard |  |
| `status` | VARCHAR(20) | NN | planned |  |
| `planned_start_date` | DATE |  |  |  |
| `target_completion_date` | DATE |  |  |  |
| `target_handover_date` | DATE |  |  |  |
| `actual_start_at` | DATETIME |  |  |  |
| `completed_at` | DATETIME |  |  |  |
| `completed_by_id` | INTEGER |  |  | users.id |
| `required_tests` | JSON | NN | fn |  |
| `final_inspection_id` | INTEGER |  |  | quality_inspections.id |
| `handover_date` | DATE |  |  |  |
| `commissioning_date` | DATE |  |  |  |
| `handed_over_to_name` | VARCHAR(200) |  |  |  |
| `handed_over_to_organization` | VARCHAR(255) |  |  |  |
| `handover_location` | VARCHAR(255) |  |  |  |
| `customer_acceptance_ref` | VARCHAR(150) |  |  |  |
| `warranty_months` | INTEGER | NN | 12 |  |
| `handover_remarks` | TEXT |  |  |  |
| `handed_over_at` | DATETIME |  |  |  |
| `handed_over_by_id` | INTEGER |  |  | users.id |
| `hold_reason` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_production_rrv_builds_build_manager_id` (build_manager_id); `ix_production_rrv_builds_build_number` (build_number) unique; `ix_production_rrv_builds_customer_id` (customer_id); `ix_production_rrv_builds_erp_project_id` (erp_project_id); `ix_production_rrv_builds_order_project_element_id` (order_project_element_id); `ix_production_rrv_builds_order_project_id` (order_project_id); `ix_production_rrv_builds_sales_order_id` (sales_order_id); `ix_production_rrv_builds_status` (status)

## `production_rrv_events`

Model: `ProductionRrvEvent`. Append-only build timeline ("who completed which stage, why").

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `build_id` | INTEGER | NN |  | production_rrv_builds.id |
| `action` | VARCHAR(40) | NN |  |  |
| `comment` | TEXT |  |  |  |
| `actor_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_rrv_events_build_id` (build_id)

## `production_rrv_tests`

Model: `ProductionRrvTest`. A vehicle-level test (rail/road trial, brakes…). A failure stays on

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `build_id` | INTEGER | NN |  | production_rrv_builds.id |
| `test_type` | VARCHAR(40) | NN |  |  |
| `test_date` | DATE | NN |  |  |
| `result` | VARCHAR(10) | NN |  |  |
| `expected` | TEXT |  |  |  |
| `observed` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `tested_by_id` | INTEGER |  |  | users.id |
| `witnessed_by` | VARCHAR(255) |  |  |  |
| `retest_of_id` | INTEGER |  |  | production_rrv_tests.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_production_rrv_tests_build_id` (build_id)

## `production_time_logs`

Model: `ProductionTimeLog`. A shop-floor booking: hours worked on an operation and the good/scrap

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `work_order_id` | INTEGER | NN |  | production_work_orders.id |
| `operation_id` | INTEGER |  |  | production_work_order_operations.id |
| `workstation_id` | INTEGER |  |  | production_workstations.id |
| `operator_id` | INTEGER |  |  | users.id |
| `log_date` | DATE | NN |  |  |
| `hours` | FLOAT | NN |  |  |
| `qty_good` | FLOAT | NN | 0.0 |  |
| `qty_scrap` | FLOAT | NN | 0.0 |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `activity_rate` | FLOAT |  |  |  |
| `activity_type` | VARCHAR(10) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_time_logs_operation_id` (operation_id); `ix_production_time_logs_work_order_id` (work_order_id)

## `production_work_order_materials`

Model: `ProductionWorkOrderMaterial`. One component the work order needs. `issued_qty - returned_qty` is

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `work_order_id` | INTEGER | NN |  | production_work_orders.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `required_qty` | FLOAT | NN | 0.0 |  |
| `issued_qty` | FLOAT | NN | 0.0 |  |
| `returned_qty` | FLOAT | NN | 0.0 |  |
| `reservation_id` | INTEGER |  |  | store_stock_reservations.id |
| `item_category` | VARCHAR(20) | NN | stock |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_work_order_materials_work_order_id` (work_order_id)

## `production_work_order_operations`

Model: `ProductionWorkOrderOperation`. One routing step of a work order. qty_good/qty_scrap are the running

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `work_order_id` | INTEGER | NN |  | production_work_orders.id |
| `sequence` | INTEGER | NN |  |  |
| `operation_name` | VARCHAR(150) | NN |  |  |
| `workstation_id` | INTEGER |  |  | production_workstations.id |
| `planned_hours` | FLOAT | NN | 0.0 |  |
| `requires_inspection` | BOOLEAN | NN | False |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `qty_good` | FLOAT | NN | 0.0 |  |
| `qty_scrap` | FLOAT | NN | 0.0 |  |
| `started_at` | DATETIME |  |  |  |
| `completed_at` | DATETIME |  |  |  |
| `quality_inspection_id` | INTEGER |  |  | quality_inspections.id |
| `quality_lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `instructions` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `control_key` | VARCHAR(20) | NN | internal |  |
| `confirmation` | VARCHAR(20) | NN | optional |  |
| `print_on_job_card` | BOOLEAN | NN | True |  |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `external_cost` | FLOAT |  |  |  |
| `job_work_issue_id` | INTEGER |  |  | store_material_issues.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_production_work_order_operations_work_order_id` (work_order_id)

## `production_work_orders`

Model: `ProductionWorkOrder`. An order to build `quantity_planned` units of a product from an active

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `wo_number` | VARCHAR(50) | NN U |  |  |
| `product_item_id` | INTEGER | NN |  | store_items.id |
| `bom_id` | INTEGER | NN |  | production_boms.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `quantity_planned` | FLOAT | NN |  |  |
| `quantity_completed` | FLOAT | NN | 0.0 |  |
| `quantity_scrapped` | FLOAT | NN | 0.0 |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `source_location_id` | INTEGER |  |  | store_locations.id |
| `target_location_id` | INTEGER |  |  | store_locations.id |
| `planned_start_date` | DATE |  |  |  |
| `planned_end_date` | DATE |  |  |  |
| `actual_start_at` | DATETIME |  |  |  |
| `actual_end_at` | DATETIME |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `supervisor_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `cancel_reason` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `rrv_build_id` | INTEGER |  |  | production_rrv_builds.id |
| `build_role` | VARCHAR(20) |  |  |  |
| `cost_relieved` | FLOAT | NN | 0.0 |  |
| `sales_order_id` | INTEGER |  |  | sales_orders.id |
| `sales_order_line_id` | INTEGER |  |  | sales_order_lines.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `parent_work_order_id` | INTEGER |  |  | production_work_orders.id |
| `change_flag` | TEXT |  |  |  |
| `change_flag_ecn_id` | INTEGER |  |  | design_change_notices.id |
| `change_flag_at` | DATETIME |  |  |  |
| `change_flag_cleared_by_id` | INTEGER |  |  | users.id |
| `change_flag_cleared_at` | DATETIME |  |  |  |
| `change_flag_resolution` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_production_work_orders_erp_project_id` (erp_project_id); `ix_production_work_orders_order_project_element_id` (order_project_element_id); `ix_production_work_orders_order_project_id` (order_project_id); `ix_production_work_orders_parent_work_order_id` (parent_work_order_id); `ix_production_work_orders_product_item_id` (product_item_id); `ix_production_work_orders_rrv_build_id` (rrv_build_id); `ix_production_work_orders_sales_order_id` (sales_order_id); `ix_production_work_orders_status` (status); `ix_production_work_orders_wo_number` (wo_number) unique

## `production_workstations`

Model: `ProductionWorkstation`. A machine or work center on the shop floor that routing operations run

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `workstation_type` | VARCHAR(30) | NN | machine |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `department_id` | INTEGER |  |  | departments.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `capacity_hours_per_day` | FLOAT | NN | 8.0 |  |
| `hourly_rate` | FLOAT | NN | 0.0 |  |
| `status` | VARCHAR(30) | NN | active |  |
| `description` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_production_workstations_code` (code) unique

## `store_item_standard_price_history`

Model: `StoreItemStandardPrice`. Standard price history of an item: every price the item carried, from

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `standard_cost` | FLOAT | NN |  |  |
| `previous_cost` | FLOAT |  |  |  |
| `valid_from` | DATE | NN |  |  |
| `valid_to` | DATE |  |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `cost_estimate_id` | INTEGER |  |  | production_cost_estimates.id |
| `released_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_store_item_standard_price_history_item_id` (item_id)

