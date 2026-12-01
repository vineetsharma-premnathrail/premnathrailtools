# Database dictionary: hydraulic

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


13 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `hyd_bom_items`

Model: `HydBomItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bom_id` | INTEGER | NN |  | hyd_boms.id |
| `component_id` | INTEGER | NN |  | hyd_components.id |
| `tag_number` | VARCHAR(30) |  |  |  |
| `quantity` | FLOAT | NN |  |  |
| `uom` | VARCHAR(20) | NN | NOS |  |
| `remarks` | TEXT |  |  |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hyd_bom_items_bom_id` (bom_id); `ix_hyd_bom_items_component_id` (component_id)

## `hyd_boms`

Model: `HydBom`. Bill of materials for a hydraulic/pneumatic system — the component

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `bom_number` | VARCHAR(50) | NN |  |  |
| `revision` | VARCHAR(10) | NN | A |  |
| `title` | VARCHAR(255) | NN |  |  |
| `system_type` | VARCHAR(20) | NN | hydraulic |  |
| `system_id` | INTEGER |  |  | hyd_systems.id |
| `circuit_id` | INTEGER |  |  | hyd_circuits.id |
| `status` | VARCHAR(20) | NN | draft |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `released_by_id` | INTEGER |  |  | users.id |
| `released_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_boms_bom_number` (bom_number); `ix_hyd_boms_system_id` (system_id)

## `hyd_calculations`

Model: `HydCalculation`. A saved engineering calculation (cylinder force, pump power, pipe

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `calc_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `calc_type` | VARCHAR(50) | NN |  |  |
| `system_type` | VARCHAR(20) | NN |  |  |
| `system_id` | INTEGER |  |  | hyd_systems.id |
| `inputs` | JSON | NN | fn |  |
| `results` | JSON | NN | fn |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_calculations_calc_number` (calc_number) unique; `ix_hyd_calculations_calc_type` (calc_type); `ix_hyd_calculations_system_id` (system_id)

## `hyd_circuits`

Model: `HydCircuit`. A hydraulic or pneumatic circuit diagram (ISO 1219 schematic) for a

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `circuit_number` | VARCHAR(50) | NN |  |  |
| `revision` | VARCHAR(10) | NN | A |  |
| `title` | VARCHAR(255) | NN |  |  |
| `system_type` | VARCHAR(20) | NN | hydraulic |  |
| `system_id` | INTEGER |  |  | hyd_systems.id |
| `status` | VARCHAR(20) | NN | draft |  |
| `drawing_number` | VARCHAR(100) |  |  |  |
| `symbol_standard` | VARCHAR(100) |  | ISO 1219-1 |  |
| `description` | TEXT |  |  |  |
| `change_note` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `submitted_by_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `review_remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_circuits_circuit_number` (circuit_number); `ix_hyd_circuits_system_id` (system_id)

## `hyd_components`

Model: `HydComponent`. Component master — one catalog entry per fluid-power component model

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `category` | VARCHAR(30) | NN |  |  |
| `system_type` | VARCHAR(20) | NN | hydraulic |  |
| `status` | VARCHAR(20) | NN | active |  |
| `manufacturer` | VARCHAR(150) |  |  |  |
| `model_number` | VARCHAR(100) |  |  |  |
| `part_number` | VARCHAR(100) |  |  |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `rated_pressure_bar` | FLOAT |  |  |  |
| `max_pressure_bar` | FLOAT |  |  |  |
| `flow_rate_lpm` | FLOAT |  |  |  |
| `displacement_cc` | FLOAT |  |  |  |
| `bore_mm` | FLOAT |  |  |  |
| `rod_mm` | FLOAT |  |  |  |
| `stroke_mm` | FLOAT |  |  |  |
| `port_size` | VARCHAR(50) |  |  |  |
| `mounting` | VARCHAR(100) |  |  |  |
| `media` | VARCHAR(100) |  |  |  |
| `seal_material` | VARCHAR(50) |  |  |  |
| `temp_min_c` | FLOAT |  |  |  |
| `temp_max_c` | FLOAT |  |  |  |
| `weight_kg` | FLOAT |  |  |  |
| `unit_cost` | FLOAT | NN | 0.0 |  |
| `specifications` | JSON | NN | fn |  |
| `datasheet_url` | VARCHAR(1000) |  |  |  |
| `description` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_components_category` (category); `ix_hyd_components_code` (code) unique; `ix_hyd_components_store_item_id` (store_item_id); `ix_hyd_components_system_type` (system_type)

## `hyd_documents`

Model: `HydDocument`. A file attached to a Hydraulic & Pneumatic record — circuit diagrams,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entity_type` | VARCHAR(30) | NN |  |  |
| `entity_id` | INTEGER | NN |  |  |
| `doc_type` | VARCHAR(30) | NN | other |  |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `mime_type` | VARCHAR(255) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `uploaded_by_name` | VARCHAR(150) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_documents_entity` (entity_type, entity_id)

## `hyd_maintenance_plans`

Model: `HydMaintenancePlan`. A recurring maintenance task on a system — every N days and/or every

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `plan_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `system_id` | INTEGER | NN |  | hyd_systems.id |
| `maintenance_type` | VARCHAR(30) | NN | preventive |  |
| `frequency_days` | INTEGER |  |  |  |
| `frequency_hours` | FLOAT |  |  |  |
| `start_date` | DATE |  |  |  |
| `last_done_date` | DATE |  |  |  |
| `last_done_hours` | FLOAT |  |  |  |
| `next_due_date` | DATE |  |  |  |
| `assigned_to_id` | INTEGER |  |  | users.id |
| `checklist` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_maintenance_plans_next_due_date` (next_due_date); `ix_hyd_maintenance_plans_plan_number` (plan_number) unique; `ix_hyd_maintenance_plans_system_id` (system_id)

## `hyd_service_parts`

Model: `HydServicePart`. A spare used on a service job. `issued_location_id` is set once the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `record_id` | INTEGER | NN |  | hyd_service_records.id |
| `spare_part_id` | INTEGER | NN |  | hyd_spare_parts.id |
| `quantity` | FLOAT | NN |  |  |
| `unit_cost` | FLOAT | NN | 0.0 |  |
| `remarks` | TEXT |  |  |  |
| `issued_location_id` | INTEGER |  |  | store_locations.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hyd_service_parts_record_id` (record_id); `ix_hyd_service_parts_spare_part_id` (spare_part_id)

## `hyd_service_records`

Model: `HydServiceRecord`. One maintenance / service job actually carried out on a system —

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `record_number` | VARCHAR(50) | NN U |  |  |
| `system_id` | INTEGER | NN |  | hyd_systems.id |
| `plan_id` | INTEGER |  |  | hyd_maintenance_plans.id |
| `service_type` | VARCHAR(30) | NN | preventive |  |
| `status` | VARCHAR(20) | NN | open |  |
| `service_date` | DATE | NN |  |  |
| `completed_on` | DATE |  |  |  |
| `reported_problem` | TEXT |  |  |  |
| `root_cause` | TEXT |  |  |  |
| `work_done` | TEXT |  |  |  |
| `checklist` | TEXT |  |  |  |
| `performed_by_id` | INTEGER |  |  | users.id |
| `external_agency` | VARCHAR(200) |  |  |  |
| `running_hours` | FLOAT |  |  |  |
| `downtime_hours` | FLOAT | NN | 0.0 |  |
| `fluid_added_l` | FLOAT | NN | 0.0 |  |
| `oil_condition` | VARCHAR(100) |  |  |  |
| `labour_cost` | FLOAT | NN | 0.0 |  |
| `other_cost` | FLOAT | NN | 0.0 |  |
| `next_service_date` | DATE |  |  |  |
| `remarks` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `completed_by_id` | INTEGER |  |  | users.id |
| `completed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_service_records_plan_id` (plan_id); `ix_hyd_service_records_record_number` (record_number) unique; `ix_hyd_service_records_system_id` (system_id)

## `hyd_spare_parts`

Model: `HydSparePart`. A spare part the module tracks for its systems — seal kits, filter

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `part_code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `category` | VARCHAR(30) | NN | other |  |
| `system_type` | VARCHAR(20) | NN | hydraulic |  |
| `status` | VARCHAR(20) | NN | active |  |
| `criticality` | VARCHAR(20) | NN | essential |  |
| `component_id` | INTEGER |  |  | hyd_components.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `manufacturer` | VARCHAR(150) |  |  |  |
| `part_number` | VARCHAR(100) |  |  |  |
| `uom` | VARCHAR(20) | NN | NOS |  |
| `unit_cost` | FLOAT | NN | 0.0 |  |
| `min_stock_qty` | FLOAT | NN | 0.0 |  |
| `reorder_qty` | FLOAT | NN | 0.0 |  |
| `lead_time_days` | INTEGER |  |  |  |
| `shelf_life_months` | INTEGER |  |  |  |
| `interchangeable_with` | VARCHAR(255) |  |  |  |
| `storage_notes` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_spare_parts_component_id` (component_id); `ix_hyd_spare_parts_part_code` (part_code) unique; `ix_hyd_spare_parts_store_item_id` (store_item_id)

## `hyd_systems`

Model: `HydSystem`. One hydraulic or pneumatic system — a power pack, a brake circuit, a

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `system_number` | VARCHAR(50) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `system_type` | VARCHAR(20) | NN | hydraulic |  |
| `application` | VARCHAR(200) |  |  |  |
| `status` | VARCHAR(30) | NN | design |  |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `equipment_ref` | VARCHAR(150) |  |  |  |
| `location` | VARCHAR(200) |  |  |  |
| `working_pressure_bar` | FLOAT |  |  |  |
| `max_pressure_bar` | FLOAT |  |  |  |
| `flow_rate` | FLOAT |  |  |  |
| `reservoir_capacity_l` | FLOAT |  |  |  |
| `prime_mover_kw` | FLOAT |  |  |  |
| `fluid_medium` | VARCHAR(150) |  |  |  |
| `filtration_micron` | FLOAT |  |  |  |
| `cleanliness_target` | VARCHAR(30) |  |  |  |
| `operating_temp_min_c` | FLOAT |  |  |  |
| `operating_temp_max_c` | FLOAT |  |  |  |
| `commissioned_on` | DATE |  |  |  |
| `running_hours` | FLOAT | NN | 0.0 |  |
| `owner_id` | INTEGER |  |  | users.id |
| `description` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_systems_erp_project_id` (erp_project_id); `ix_hyd_systems_order_project_element_id` (order_project_element_id); `ix_hyd_systems_order_project_id` (order_project_id); `ix_hyd_systems_system_number` (system_number) unique; `ix_hyd_systems_system_type` (system_type)

## `hyd_test_readings`

Model: `HydTestReading`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `test_id` | INTEGER | NN |  | hyd_tests.id |
| `parameter` | VARCHAR(200) | NN |  |  |
| `unit` | VARCHAR(30) |  |  |  |
| `specification` | VARCHAR(255) |  |  |  |
| `min_value` | FLOAT |  |  |  |
| `max_value` | FLOAT |  |  |  |
| `measured_value` | FLOAT |  |  |  |
| `measured_text` | VARCHAR(255) |  |  |  |
| `result` | VARCHAR(10) | NN | na |  |
| `remarks` | TEXT |  |  |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hyd_test_readings_test_id` (test_id)

## `hyd_tests`

Model: `HydTest`. A test or inspection on a system or a single component — pressure /

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `test_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `test_type` | VARCHAR(30) | NN |  |  |
| `system_type` | VARCHAR(20) | NN | hydraulic |  |
| `system_id` | INTEGER |  |  | hyd_systems.id |
| `component_id` | INTEGER |  |  | hyd_components.id |
| `component_serial` | VARCHAR(100) |  |  |  |
| `status` | VARCHAR(20) | NN | planned |  |
| `result` | VARCHAR(20) | NN | pending |  |
| `test_date` | DATE |  |  |  |
| `test_standard` | VARCHAR(150) |  |  |  |
| `test_pressure_bar` | FLOAT |  |  |  |
| `hold_time_min` | FLOAT |  |  |  |
| `test_medium` | VARCHAR(100) |  |  |  |
| `ambient_temp_c` | FLOAT |  |  |  |
| `fluid_temp_c` | FLOAT |  |  |  |
| `tested_by_id` | INTEGER |  |  | users.id |
| `witnessed_by` | VARCHAR(200) |  |  |  |
| `observations` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `completed_by_id` | INTEGER |  |  | users.id |
| `completed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_hyd_tests_component_id` (component_id); `ix_hyd_tests_system_id` (system_id); `ix_hyd_tests_test_number` (test_number) unique; `ix_hyd_tests_test_type` (test_type)

