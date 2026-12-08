# Database dictionary: maintenance

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


15 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `maintenance_asset_spares`

Model: `MaintenanceAssetSpare`. Bill of spares — which Store items this asset consumes. `is_critical`

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `asset_id` | INTEGER | NN |  | maintenance_assets.id |
| `store_item_id` | INTEGER | NN |  | store_items.id |
| `qty_per_replacement` | FLOAT | NN | 1.0 |  |
| `is_critical` | BOOLEAN | NN | False |  |
| `remarks` | VARCHAR(255) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_asset_spares_asset_id` (asset_id); `ix_maintenance_asset_spares_store_item_id` (store_item_id)

## `maintenance_assets`

Model: `MaintenanceAsset`. A piece of plant equipment (machine, crane, compressor, DG set,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `asset_code` | VARCHAR(50) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `description` | TEXT |  |  |  |
| `category` | VARCHAR(30) | NN | production_machine |  |
| `parent_asset_id` | INTEGER |  |  | maintenance_assets.id |
| `branch_id` | INTEGER | NN |  | branches.id |
| `department_id` | INTEGER |  |  | departments.id |
| `location_text` | VARCHAR(200) |  |  |  |
| `workstation_id` | INTEGER | U |  | production_workstations.id |
| `make` | VARCHAR(100) |  |  |  |
| `model` | VARCHAR(100) |  |  |  |
| `serial_number` | VARCHAR(100) |  |  |  |
| `year_of_manufacture` | INTEGER |  |  |  |
| `supplier_vendor_id` | INTEGER |  |  | vendors.id |
| `purchase_date` | DATE |  |  |  |
| `purchase_cost` | FLOAT |  |  |  |
| `warranty_expiry` | DATE |  |  |  |
| `amc_vendor_id` | INTEGER |  |  | vendors.id |
| `amc_expiry` | DATE |  |  |  |
| `criticality` | VARCHAR(1) | NN | B |  |
| `status` | VARCHAR(20) | NN | operational |  |
| `meter_unit` | VARCHAR(20) |  |  |  |
| `current_meter_reading` | FLOAT |  |  |  |
| `meter_updated_at` | DATETIME |  |  |  |
| `commissioned_on` | DATE |  |  |  |
| `decommissioned_on` | DATE |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_maintenance_assets_asset_code` (asset_code) unique; `ix_maintenance_assets_branch_id` (branch_id)

## `maintenance_attachments`

Model: `MaintenanceAttachment`. One polymorphic attachment table for assets (manuals, drawings,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entity_type` | VARCHAR(20) | NN |  |  |
| `entity_id` | INTEGER | NN |  |  |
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

Indexes: `ix_maintenance_attachments_entity_id` (entity_id); `ix_maintenance_attachments_entity_type` (entity_type)

## `maintenance_labour_logs`

Model: `MaintenanceLabourLog`. Hours a technician spent on a job. `hourly_rate` is optional — payroll

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `work_order_id` | INTEGER | NN |  | maintenance_work_orders.id |
| `technician_id` | INTEGER | NN |  | users.id |
| `start_time` | DATETIME |  |  |  |
| `end_time` | DATETIME |  |  |  |
| `hours` | FLOAT | NN |  |  |
| `hourly_rate` | FLOAT | NN | 0.0 |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_labour_logs_work_order_id` (work_order_id)

## `maintenance_measurement_docs`

Model: `MaintenanceMeasurementDoc`. One reading (measuring document). `measuring_point_id` NULL = the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `asset_id` | INTEGER | NN |  | maintenance_assets.id |
| `measuring_point_id` | INTEGER |  |  | maintenance_measuring_points.id |
| `reading` | FLOAT | NN |  |  |
| `previous_reading` | FLOAT |  |  |  |
| `difference` | FLOAT |  |  |  |
| `read_at` | DATETIME | NN |  |  |
| `read_by_id` | INTEGER |  |  | users.id |
| `source` | VARCHAR(20) | NN | manual |  |
| `work_order_id` | INTEGER |  |  | maintenance_work_orders.id |
| `limit_breach` | VARCHAR(10) |  |  |  |
| `request_id` | INTEGER |  |  | maintenance_requests.id |
| `override_reason` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_measurement_docs_asset_id` (asset_id); `ix_maintenance_measurement_docs_measuring_point_id` (measuring_point_id); `ix_maintenance_measurement_docs_read_at` (read_at)

## `maintenance_measuring_points`

Model: `MaintenanceMeasuringPoint`. One extra measuring point on an asset. `is_counter` points (running

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `asset_id` | INTEGER | NN |  | maintenance_assets.id |
| `name` | VARCHAR(120) | NN |  |  |
| `unit` | VARCHAR(20) | NN |  |  |
| `is_counter` | BOOLEAN | NN | False |  |
| `lower_limit` | FLOAT |  |  |  |
| `upper_limit` | FLOAT |  |  |  |
| `target_value` | FLOAT |  |  |  |
| `current_reading` | FLOAT |  |  |  |
| `last_read_at` | DATETIME |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_measuring_points_asset_id` (asset_id)

## `maintenance_pm_plan_spares`

Model: `MaintenancePmPlanSpare`. Spares kit line — copied into each generated work order as qty_planned.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `plan_id` | INTEGER | NN |  | maintenance_pm_plans.id |
| `store_item_id` | INTEGER | NN |  | store_items.id |
| `qty` | FLOAT | NN | 1.0 |  |
| `remarks` | VARCHAR(255) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_pm_plan_spares_plan_id` (plan_id)

## `maintenance_pm_plan_tasks`

Model: `MaintenancePmPlanTask`. Checklist template line — copied into each generated work order.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `plan_id` | INTEGER | NN |  | maintenance_pm_plans.id |
| `sequence` | INTEGER | NN | 1 |  |
| `description` | TEXT | NN |  |  |
| `expected_value` | VARCHAR(200) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_pm_plan_tasks_plan_id` (plan_id)

## `maintenance_pm_plans`

Model: `MaintenancePmPlan`. A preventive-maintenance plan (PM-NNNN) for one asset. The daily

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `plan_code` | VARCHAR(50) | NN U |  |  |
| `asset_id` | INTEGER | NN |  | maintenance_assets.id |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `wo_type` | VARCHAR(20) | NN | preventive |  |
| `trigger_type` | VARCHAR(20) | NN | calendar |  |
| `frequency_unit` | VARCHAR(10) | NN | month |  |
| `frequency_value` | INTEGER | NN | 1 |  |
| `meter_interval` | FLOAT |  |  |  |
| `last_done_meter` | FLOAT |  |  |  |
| `next_due_meter` | FLOAT |  |  |  |
| `lead_meter` | FLOAT |  |  |  |
| `schedule_basis` | VARCHAR(10) | NN | fixed |  |
| `lead_days` | INTEGER | NN | 3 |  |
| `next_due_date` | DATE | NN |  |  |
| `last_done_date` | DATE |  |  |  |
| `last_work_order_id` | INTEGER |  |  | maintenance_work_orders.id |
| `estimated_hours` | FLOAT |  |  |  |
| `default_assignee_id` | INTEGER |  |  | users.id |
| `requires_shutdown` | BOOLEAN | NN | False |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_maintenance_pm_plans_asset_id` (asset_id); `ix_maintenance_pm_plans_next_due_date` (next_due_date); `ix_maintenance_pm_plans_plan_code` (plan_code) unique

## `maintenance_requests`

Model: `MaintenanceRequest`. A breakdown / maintenance request raised from the shop floor (MRQ-).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_number` | VARCHAR(50) | NN U |  |  |
| `asset_id` | INTEGER | NN |  | maintenance_assets.id |
| `request_type` | VARCHAR(20) | NN | breakdown |  |
| `machine_down` | BOOLEAN | NN | False |  |
| `reported_at` | DATETIME | NN |  |  |
| `problem_description` | TEXT | NN |  |  |
| `priority` | VARCHAR(10) | NN | standard |  |
| `status` | VARCHAR(20) | NN | open |  |
| `raised_by_id` | INTEGER |  |  | users.id |
| `acknowledged_by_id` | INTEGER |  |  | users.id |
| `acknowledged_at` | DATETIME |  |  |  |
| `rejection_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_requests_asset_id` (asset_id); `ix_maintenance_requests_request_number` (request_number) unique

## `maintenance_wo_purchase_requests`

Model: `MaintenanceWorkOrderPurchaseRequest`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `work_order_id` | INTEGER | NN |  | maintenance_work_orders.id |
| `p2p_request_id` | INTEGER | NN |  | p2p_requests.id |
| `purpose` | VARCHAR(20) | NN | spares |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_wo_purchase_requests_work_order_id` (work_order_id)

## `maintenance_work_order_spares`

Model: `MaintenanceWorkOrderSpare`. A spare part used on a job. Stock moves only through the Store ledger

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `work_order_id` | INTEGER | NN |  | maintenance_work_orders.id |
| `store_item_id` | INTEGER | NN |  | store_items.id |
| `location_id` | INTEGER | NN |  | store_locations.id |
| `qty_planned` | FLOAT | NN | 0.0 |  |
| `qty_issued` | FLOAT | NN | 0.0 |  |
| `qty_returned` | FLOAT | NN | 0.0 |  |
| `unit_cost` | FLOAT | NN | 0.0 |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_work_order_spares_work_order_id` (work_order_id)

## `maintenance_work_order_tasks`

Model: `MaintenanceWorkOrderTask`. One checklist line on a work order.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `work_order_id` | INTEGER | NN |  | maintenance_work_orders.id |
| `sequence` | INTEGER | NN | 10 |  |
| `description` | VARCHAR(500) | NN |  |  |
| `expected_value` | VARCHAR(100) |  |  |  |
| `result` | VARCHAR(10) |  |  |  |
| `measured_value` | VARCHAR(100) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `done_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_work_order_tasks_work_order_id` (work_order_id)

## `maintenance_work_orders`

Model: `MaintenanceWorkOrder`. A maintenance job (MWO-). `labour_cost` / `spares_cost` / `total_cost`

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `wo_number` | VARCHAR(50) | NN U |  |  |
| `asset_id` | INTEGER | NN |  | maintenance_assets.id |
| `request_id` | INTEGER |  |  | maintenance_requests.id |
| `pm_plan_id` | INTEGER |  |  | maintenance_pm_plans.id |
| `pm_due_date` | DATE |  |  |  |
| `wo_type` | VARCHAR(20) | NN | breakdown |  |
| `priority` | VARCHAR(10) | NN | standard |  |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `machine_down` | BOOLEAN | NN | False |  |
| `assigned_to_id` | INTEGER |  |  | users.id |
| `planned_start` | DATE |  |  |  |
| `planned_end` | DATE |  |  |  |
| `estimated_hours` | FLOAT |  |  |  |
| `actual_start` | DATETIME |  |  |  |
| `actual_end` | DATETIME |  |  |  |
| `downtime_start` | DATETIME |  |  |  |
| `downtime_end` | DATETIME |  |  |  |
| `downtime_minutes` | INTEGER |  |  |  |
| `failure_category` | VARCHAR(30) |  |  |  |
| `root_cause` | TEXT |  |  |  |
| `action_taken` | TEXT |  |  |  |
| `hold_reason` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `external_vendor_id` | INTEGER |  |  | vendors.id |
| `external_cost` | FLOAT | NN | 0.0 |  |
| `labour_cost` | FLOAT | NN | 0.0 |  |
| `spares_cost` | FLOAT | NN | 0.0 |  |
| `total_cost` | FLOAT | NN | 0.0 |  |
| `procured_cost` | FLOAT | NN | 0.0 |  |
| `permit_required` | BOOLEAN | NN | False |  |
| `meter_reading_at_completion` | FLOAT |  |  |  |
| `pm_trigger` | VARCHAR(10) |  |  |  |
| `requester_confirmed_at` | DATETIME |  |  |  |
| `requester_comment` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `completed_by_id` | INTEGER |  |  | users.id |
| `verified_by_id` | INTEGER |  |  | users.id |
| `verified_at` | DATETIME |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_work_orders_asset_id` (asset_id); `ix_maintenance_work_orders_pm_plan_id` (pm_plan_id); `ix_maintenance_work_orders_wo_number` (wo_number) unique

## `maintenance_work_permits`

Model: `MaintenanceWorkPermit`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `permit_number` | VARCHAR(50) | NN U |  |  |
| `work_order_id` | INTEGER | NN |  | maintenance_work_orders.id |
| `permit_type` | VARCHAR(30) | NN |  |  |
| `status` | VARCHAR(20) | NN | issued |  |
| `work_description` | TEXT |  |  |  |
| `hazards` | TEXT |  |  |  |
| `isolation_points` | TEXT |  |  |  |
| `precautions` | TEXT |  |  |  |
| `ppe_required` | TEXT |  |  |  |
| `issued_by_id` | INTEGER |  |  | users.id |
| `issued_at` | DATETIME |  |  |  |
| `valid_from` | DATETIME |  |  |  |
| `valid_to` | DATETIME | NN |  |  |
| `accepted_by_id` | INTEGER |  |  | users.id |
| `accepted_at` | DATETIME |  |  |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `isolation_removed` | BOOLEAN | NN | False |  |
| `close_remarks` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `document_revision` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_maintenance_work_permits_permit_number` (permit_number) unique; `ix_maintenance_work_permits_work_order_id` (work_order_id)

