# Database dictionary: electrical

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


10 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `electrical_bom_items`

Model: `ElectricalBomItem`. One component line of a job's electrical BOM. The same row carries

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | INTEGER | NN |  | electrical_jobs.id |
| `line_no` | INTEGER | NN |  |  |
| `category` | VARCHAR(30) | NN | other |  |
| `description` | VARCHAR(255) | NN |  |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `make` | VARCHAR(150) |  |  |  |
| `part_number` | VARCHAR(150) |  |  |  |
| `rating` | VARCHAR(150) |  |  |  |
| `specification` | TEXT |  |  |  |
| `quantity` | FLOAT | NN | 1.0 |  |
| `uom` | VARCHAR(20) | NN | NOS |  |
| `estimated_unit_cost` | FLOAT |  |  |  |
| `panel_id` | INTEGER |  |  | electrical_panels.id |
| `selection_status` | VARCHAR(20) | NN | proposed |  |
| `procurement_status` | VARCHAR(20) | NN | required |  |
| `p2p_request_id` | INTEGER |  |  | p2p_requests.id |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_bom_items_job_id` (job_id); `ix_electrical_bom_items_p2p_request_id` (p2p_request_id)

## `electrical_cables`

Model: `ElectricalCable`. One run in the job's cable schedule: where it goes from and to, what

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | INTEGER | NN |  | electrical_jobs.id |
| `cable_tag` | VARCHAR(50) | NN |  |  |
| `circuit` | VARCHAR(150) |  |  |  |
| `from_point` | VARCHAR(150) | NN |  |  |
| `to_point` | VARCHAR(150) | NN |  |  |
| `cable_type` | VARCHAR(100) |  |  |  |
| `cores` | INTEGER |  |  |  |
| `size_sqmm` | FLOAT |  |  |  |
| `length_m` | FLOAT |  |  |  |
| `voltage_rating` | VARCHAR(50) |  |  |  |
| `color_code` | VARCHAR(50) |  |  |  |
| `harness_ref` | VARCHAR(50) |  |  |  |
| `status` | VARCHAR(20) | NN | designed |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_cables_job_id` (job_id)

## `electrical_documents`

Model: `ElectricalDocument`. A file attached to a job — optionally to one of its stages. Bytes

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | INTEGER | NN |  | electrical_jobs.id |
| `stage_key` | VARCHAR(40) |  |  |  |
| `category` | VARCHAR(30) | NN | other |  |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(2000) |  |  |  |
| `file_size` | BIGINT |  |  |  |
| `mime_type` | VARCHAR(150) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_documents_job_id` (job_id)

## `electrical_drawing_revisions`

Model: `ElectricalDrawingRevision`. R0, R1, R2 … of a drawing, each with its own file in SharePoint

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `drawing_id` | INTEGER | NN |  | electrical_drawings.id |
| `revision_index` | INTEGER | NN | 0 |  |
| `revision_label` | VARCHAR(10) | NN |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `change_summary` | TEXT |  |  |  |
| `file_name` | VARCHAR(255) |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(2000) |  |  |  |
| `file_size` | BIGINT |  |  |  |
| `mime_type` | VARCHAR(150) |  |  |  |
| `prepared_by_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_comment` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_drawing_revisions_drawing_id` (drawing_id); `ix_electrical_drawing_revisions_status` (status)

## `electrical_drawings`

Model: `ElectricalDrawing`. A controlled electrical drawing of one job. Identity only — files

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | INTEGER | NN |  | electrical_jobs.id |
| `drawing_number` | VARCHAR(80) | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `drawing_type` | VARCHAR(30) | NN | schematic |  |
| `is_as_built` | BOOLEAN | NN | False |  |
| `description` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_drawings_drawing_number` (drawing_number); `ix_electrical_drawings_job_id` (job_id)

## `electrical_issues`

Model: `ElectricalIssue`. A fault found during assembly, testing or commissioning, and how it

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | INTEGER | NN |  | electrical_jobs.id |
| `issue_number` | VARCHAR(30) | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `symptom` | TEXT |  |  |  |
| `severity` | VARCHAR(20) | NN | major |  |
| `status` | VARCHAR(20) | NN | open |  |
| `test_id` | INTEGER |  |  | electrical_tests.id |
| `panel_id` | INTEGER |  |  | electrical_panels.id |
| `cable_id` | INTEGER |  |  | electrical_cables.id |
| `root_cause` | TEXT |  |  |  |
| `corrective_action` | TEXT |  |  |  |
| `reported_by_id` | INTEGER |  |  | users.id |
| `assigned_to_id` | INTEGER |  |  | users.id |
| `resolved_by_id` | INTEGER |  |  | users.id |
| `resolved_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_issues_assigned_to_id` (assigned_to_id); `ix_electrical_issues_job_id` (job_id); `ix_electrical_issues_status` (status)

## `electrical_job_stages`

Model: `ElectricalJobStage`. One of the 20 scope stages of a job (see ELECTRICAL_STAGES), seeded

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | INTEGER | NN |  | electrical_jobs.id |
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

Indexes: `ix_electrical_job_stages_assignee_id` (assignee_id); `ix_electrical_job_stages_job_id` (job_id)

## `electrical_jobs`

Model: `ElectricalJob`. The electrical scope of one RRV (rail-road vehicle) build — from the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `rrv_model` | VARCHAR(150) |  |  |  |
| `vehicle_number` | VARCHAR(100) |  |  |  |
| `customer_name` | VARCHAR(255) |  |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `lead_engineer_id` | INTEGER |  |  | users.id |
| `priority` | VARCHAR(20) | NN | standard |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `planned_start_date` | DATE |  |  |  |
| `target_handover_date` | DATE |  |  |  |
| `started_at` | DATETIME |  |  |  |
| `system_voltage` | VARCHAR(50) |  |  |  |
| `battery_spec` | VARCHAR(255) |  |  |  |
| `alternator_spec` | VARCHAR(255) |  |  |  |
| `applicable_standards` | VARCHAR(500) |  |  |  |
| `customer_spec_ref` | VARCHAR(255) |  |  |  |
| `requirement_notes` | TEXT |  |  |  |
| `quality_inspection_id` | INTEGER |  |  | quality_inspections.id |
| `commissioning_location` | VARCHAR(255) |  |  |  |
| `commissioned_on` | DATE |  |  |  |
| `handover_to_name` | VARCHAR(150) |  |  |  |
| `handover_to_organization` | VARCHAR(255) |  |  |  |
| `handover_date` | DATE |  |  |  |
| `handover_remarks` | TEXT |  |  |  |
| `handed_over_at` | DATETIME |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `hold_reason` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_jobs_erp_project_id` (erp_project_id); `ix_electrical_jobs_job_number` (job_number) unique; `ix_electrical_jobs_lead_engineer_id` (lead_engineer_id); `ix_electrical_jobs_order_project_element_id` (order_project_element_id); `ix_electrical_jobs_order_project_id` (order_project_id); `ix_electrical_jobs_status` (status)

## `electrical_panels`

Model: `ElectricalPanel`. An electrical panel / enclosure on the RRV — designed in Panel

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | INTEGER | NN |  | electrical_jobs.id |
| `panel_tag` | VARCHAR(50) | NN |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `panel_type` | VARCHAR(30) | NN | control |  |
| `location_on_vehicle` | VARCHAR(150) |  |  |  |
| `enclosure_material` | VARCHAR(100) |  |  |  |
| `ip_rating` | VARCHAR(20) |  |  |  |
| `dimensions` | VARCHAR(100) |  |  |  |
| `status` | VARCHAR(20) | NN | designed |  |
| `assembled_by_id` | INTEGER |  |  | users.id |
| `assembled_at` | DATETIME |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_panels_job_id` (job_id)

## `electrical_tests`

Model: `ElectricalTest`. One recorded electrical test. A failed test stays on record; fixing

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | INTEGER | NN |  | electrical_jobs.id |
| `test_number` | VARCHAR(30) | NN |  |  |
| `phase` | VARCHAR(20) | NN | factory |  |
| `test_type` | VARCHAR(30) | NN |  |  |
| `circuit` | VARCHAR(150) |  |  |  |
| `panel_id` | INTEGER |  |  | electrical_panels.id |
| `cable_id` | INTEGER |  |  | electrical_cables.id |
| `instrument` | VARCHAR(150) |  |  |  |
| `expected_value` | VARCHAR(100) |  |  |  |
| `measured_value` | VARCHAR(100) |  |  |  |
| `unit` | VARCHAR(20) |  |  |  |
| `result` | VARCHAR(10) | NN |  |  |
| `test_date` | DATE | NN |  |  |
| `tested_by_id` | INTEGER |  |  | users.id |
| `retest_of_id` | INTEGER |  |  | electrical_tests.id |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_electrical_tests_job_id` (job_id); `ix_electrical_tests_retest_of_id` (retest_of_id)

