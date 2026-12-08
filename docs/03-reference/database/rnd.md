# Database dictionary: rnd

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


23 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `rnd_braking_calculations`

Model: `BrakingCalculation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `calculation_name` | VARCHAR(255) |  |  |  |
| `mass_kg` | FLOAT |  |  |  |
| `reaction_time` | FLOAT |  |  |  |
| `num_wheels` | INTEGER |  |  |  |
| `calc_mode` | VARCHAR(20) |  |  |  |
| `mu` | FLOAT |  |  |  |
| `rail_speed_input` | VARCHAR(200) |  |  |  |
| `rail_gradient_input` | VARCHAR(200) |  |  |  |
| `rail_gradient_type` | VARCHAR(50) |  |  |  |
| `max_braking_force_n` | FLOAT |  |  |  |
| `gbr_percent` | FLOAT |  |  |  |
| `inputs_json` | JSON | NN | fn |  |
| `results_json` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_braking_calculations_user_id` (user_id)

## `rnd_calculation_history`

Model: `CalculationHistory`. Cross-tool save/rename/list/delete log — one row per named save,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `tool_name` | VARCHAR(100) | NN |  |  |
| `calculation_name` | VARCHAR(255) |  |  |  |
| `inputs_json` | JSON | NN | fn |  |
| `results_json` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_calculation_history_tool_name` (tool_name); `ix_rnd_calculation_history_user_id` (user_id)

## `rnd_documents`

Model: `RndDocument`. A file attached to an R&D project. Bytes live in SharePoint; only the pointer and

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER |  |  | rnd_projects.id |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `machine_id` | INTEGER |  |  | erp_projects.id |
| `task_id` | INTEGER |  |  | rnd_project_tasks.id |
| `task_doc_role` | VARCHAR(10) |  |  |  |
| `doc_type` | VARCHAR(30) | NN | other |  |
| `category` | VARCHAR(40) |  |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `version` | VARCHAR(20) |  |  |  |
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

Indexes: `ix_rnd_documents_machine_id` (machine_id); `ix_rnd_documents_pm_project_id` (pm_project_id); `ix_rnd_documents_project_id` (project_id); `ix_rnd_documents_task_id` (task_id)

## `rnd_feasibility_studies`

Model: `RndFeasibilityStudy`. The single feasibility study for an R&D project — the four checks

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER | NN U |  | rnd_projects.id |
| `material_cost` | FLOAT |  |  |  |
| `labour_cost` | FLOAT |  |  |  |
| `overhead_cost` | FLOAT |  |  |  |
| `target_selling_price` | FLOAT |  |  |  |
| `costing_rating` | VARCHAR(20) |  |  |  |
| `costing_notes` | TEXT |  |  |  |
| `sourcing_rating` | VARCHAR(20) |  |  |  |
| `sourcing_notes` | TEXT |  |  |  |
| `process_rating` | VARCHAR(20) |  |  |  |
| `process_notes` | TEXT |  |  |  |
| `quality_rating` | VARCHAR(20) |  |  |  |
| `quality_notes` | TEXT |  |  |  |
| `recommendation` | VARCHAR(20) |  |  |  |
| `decision_notes` | TEXT |  |  |  |
| `reviewed_by_id` | INTEGER |  |  | users.id |
| `reviewed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_feasibility_studies_project_id` (project_id) unique

## `rnd_hydraulic_calculations`

Model: `HydraulicCalculation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `calculation_name` | VARCHAR(255) |  |  |  |
| `calc_mode` | VARCHAR(50) |  |  |  |
| `weight` | FLOAT |  |  |  |
| `axles` | INTEGER |  |  |  |
| `speed` | FLOAT |  |  |  |
| `pressure` | FLOAT |  |  |  |
| `wheel_diameter` | FLOAT |  |  |  |
| `slope_percent` | FLOAT |  |  |  |
| `suggested_motor_cc` | FLOAT |  |  |  |
| `suggested_pump_cc` | FLOAT |  |  |  |
| `inputs_json` | JSON | NN | fn |  |
| `results_json` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_hydraulic_calculations_user_id` (user_id)

## `rnd_load_distribution_calculations`

Model: `LoadDistributionCalculation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `calculation_name` | VARCHAR(255) |  |  |  |
| `config_type` | VARCHAR(20) |  |  |  |
| `total_load` | FLOAT |  |  |  |
| `front_percent` | FLOAT |  |  |  |
| `q1_percent` | FLOAT |  |  |  |
| `q3_percent` | FLOAT |  |  |  |
| `delta_q_ratio_pct` | FLOAT |  |  |  |
| `status` | VARCHAR(10) |  |  |  |
| `inputs_json` | JSON | NN | fn |  |
| `results_json` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_load_distribution_calculations_user_id` (user_id)

## `rnd_project_task_events`

Model: `RndProjectTaskEvent`. History line on a project task (created / extended / submitted / closed / reopened / cancelled).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `task_id` | INTEGER | NN |  | rnd_project_tasks.id |
| `action` | VARCHAR(20) | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `old_due_date` | DATE |  |  |  |
| `new_due_date` | DATE |  |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN |  |  |

Indexes: `ix_rnd_project_task_events_task_id` (task_id)

## `rnd_project_tasks`

Model: `RndProjectTask`. Work a project lead hands to a project team member — same flow as the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER |  |  | rnd_projects.id |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `machine_id` | INTEGER |  |  | erp_projects.id |
| `parent_task_id` | INTEGER |  |  | rnd_project_tasks.id |
| `share_main_details` | BOOLEAN | NN | False |  |
| `title` | VARCHAR(200) | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `assigned_to_id` | INTEGER | NN |  | users.id |
| `created_by_id` | INTEGER | NN |  | users.id |
| `original_due_date` | DATE | NN |  |  |
| `due_date` | DATE | NN |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `submitted_at` | DATETIME |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `priority` | VARCHAR(10) | NN | standard |  |
| `start_date` | DATE |  |  |  |
| `work_status` | VARCHAR(20) | NN | not_started |  |
| `checklist` | JSON |  |  |  |
| `progress_percent` | SMALLINT | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_project_tasks_assigned_to_id` (assigned_to_id); `ix_rnd_project_tasks_machine_id` (machine_id); `ix_rnd_project_tasks_parent_task_id` (parent_task_id); `ix_rnd_project_tasks_pm_project_id` (pm_project_id); `ix_rnd_project_tasks_project_id` (project_id)

## `rnd_projects`

Model: `RndProject`. An R&D project (SAP PS CJ20 equivalent) — the parent record the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_number` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `project_type` | VARCHAR(30) | NN | new_product |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `stage` | VARCHAR(20) | NN | initiation |  |
| `status` | VARCHAR(20) | NN | active |  |
| `objective` | TEXT | NN |  |  |
| `scope` | TEXT |  |  |  |
| `lead_id` | INTEGER |  |  | users.id |
| `lead_ids` | JSON | NN | fn |  |
| `team_member_ids` | JSON | NN | fn |  |
| `start_date` | DATE |  |  |  |
| `target_end_date` | DATE |  |  |  |
| `actual_end_date` | DATE |  |  |  |
| `budget_amount` | FLOAT |  |  |  |
| `handover_specs_final` | BOOLEAN | NN | False |  |
| `handover_bom_approved` | BOOLEAN | NN | False |  |
| `handover_process_documented` | BOOLEAN | NN | False |  |
| `handover_quality_standards` | BOOLEAN | NN | False |  |
| `handover_notes` | TEXT |  |  |  |
| `handed_over_at` | DATETIME |  |  |  |
| `origin` | VARCHAR(30) |  |  |  |
| `source_kind` | VARCHAR(30) |  |  |  |
| `source_id` | INTEGER |  |  |  |
| `source_ref` | VARCHAR(255) |  |  |  |
| `improvement_reason` | VARCHAR(30) |  |  |  |
| `internal_order_id` | INTEGER | U |  | internal_orders.id |
| `product_id` | INTEGER |  |  | products.id |
| `machine_id` | INTEGER |  |  | erp_projects.id |
| `origin_note` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_rnd_projects_origin` (origin); `ix_rnd_projects_project_number` (project_number) unique

## `rnd_qmax_calculations`

Model: `QmaxCalculation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `calculation_name` | VARCHAR(255) |  |  |  |
| `d_mm` | FLOAT |  |  |  |
| `sigma_b` | FLOAT |  |  |  |
| `v_head` | FLOAT |  |  |  |
| `qmax_kn` | FLOAT |  |  |  |
| `qmax_tonnes` | FLOAT |  |  |  |
| `inputs_json` | JSON | NN | fn |  |
| `results_json` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_qmax_calculations_user_id` (user_id)

## `rnd_requirement_access`

Model: `RndRequirementAccess`. What one person may do on one requirement, granted by the R&D head.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `record_id` | INTEGER | NN |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `can_view` | BOOLEAN | NN | True |  |
| `can_download` | BOOLEAN | NN | False |  |
| `can_upload` | BOOLEAN | NN | False |  |
| `can_respond` | BOOLEAN | NN | False |  |
| `granted_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_requirement_access_record_id` (record_id); `ix_rnd_requirement_access_user_id` (user_id)

## `rnd_requirement_doc_visibility`

Model: `RndRequirementDocVisibility`. One row per requirement document: its category (`category`, see

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `document_id` | INTEGER | PK NN |  | crm_documents.id |
| `department` | VARCHAR(20) | NN |  |  |
| `shared_with_all` | BOOLEAN | NN | True |  |
| `updated_by_id` | INTEGER |  |  | users.id |
| `category` | VARCHAR(40) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `rnd_requirement_project_links`

Model: `RndRequirementProjectLink`. An existing R&D (Prototype / Research) project linked to a CRM

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `record_id` | INTEGER | NN |  |  |
| `project_id` | INTEGER | NN |  | rnd_projects.id |
| `linked_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN |  |  |

Indexes: `ix_rnd_requirement_project_links_project_id` (project_id); `ix_rnd_requirement_project_links_record_id` (record_id)

## `rnd_requirement_revisions`

Model: `RndRequirementRevision`. One send of the requirement (R0 first). Carries the review decision.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `requirement_id` | INTEGER | NN |  | rnd_requirements.id |
| `revision_no` | INTEGER | NN |  |  |
| `revision_code` | VARCHAR(30) | NN |  |  |
| `status` | VARCHAR(20) | NN | submitted |  |
| `crm_rnd_request_id` | INTEGER |  |  | crm_rnd_requests.id |
| `movement_log_id` | INTEGER |  |  | audit_logs.id |
| `changed_fields` | JSON |  |  |  |
| `submitted_by_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME | NN |  |  |
| `reviewed_by_id` | INTEGER |  |  | users.id |
| `reviewed_at` | DATETIME |  |  |  |
| `review_remarks` | TEXT |  |  |  |
| `return_reason` | TEXT |  |  |  |
| `responded_at` | DATETIME |  |  |  |
| `change_reason` | VARCHAR(30) |  |  |  |
| `change_note` | TEXT |  |  |  |
| `corrected_at` | DATETIME |  |  |  |
| `corrected_by_id` | INTEGER |  |  | users.id |
| `last_reminded_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_requirement_revisions_crm_rnd_request_id` (crm_rnd_request_id); `ix_rnd_requirement_revisions_requirement_id` (requirement_id)

## `rnd_requirement_tasks`

Model: `RndRequirementTask`. A piece of work the R&D head assigns on a requirement.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `record_id` | INTEGER | NN |  |  |
| `parent_task_id` | INTEGER |  |  | rnd_requirement_tasks.id |
| `share_main_details` | BOOLEAN | NN | False |  |
| `title` | VARCHAR(200) | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `assigned_to_id` | INTEGER | NN |  | users.id |
| `created_by_id` | INTEGER | NN |  | users.id |
| `original_due_date` | DATE | NN |  |  |
| `due_date` | DATE | NN |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `submitted_at` | DATETIME |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `priority` | VARCHAR(10) | NN | standard |  |
| `start_date` | DATE |  |  |  |
| `work_status` | VARCHAR(20) | NN | not_started |  |
| `checklist` | JSON |  |  |  |
| `progress_percent` | SMALLINT | NN | 0 |  |
| `revision_no` | INTEGER |  |  |  |
| `department` | VARCHAR(20) | NN | rnd |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_requirement_tasks_assigned_to_id` (assigned_to_id); `ix_rnd_requirement_tasks_parent_task_id` (parent_task_id); `ix_rnd_requirement_tasks_record_id` (record_id)

## `rnd_requirements`

Model: `RndRequirement`. Header of one requirement in R&D: the R&D ID and the current state.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rd_number` | VARCHAR(20) | NN |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `record_id` | INTEGER | NN |  |  |
| `status` | VARCHAR(20) | NN | submitted |  |
| `current_revision` | INTEGER | NN | 0 |  |
| `first_received_at` | DATETIME | NN |  |  |
| `last_received_at` | DATETIME | NN |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_requirements_record_id` (record_id); `ix_rnd_requirements_status` (status)

## `rnd_spline_calculations`

Model: `SplineCalculation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `calculation_name` | VARCHAR(255) |  |  |  |
| `doc_no` | VARCHAR(100) |  |  |  |
| `number_teeth` | INTEGER |  |  |  |
| `diametral_pitch` | FLOAT |  |  |  |
| `pressure_angle` | FLOAT |  |  |  |
| `outer_diameter` | FLOAT |  |  |  |
| `inner_diameter` | FLOAT |  |  |  |
| `length_engagement` | FLOAT |  |  |  |
| `yield_strength` | FLOAT |  |  |  |
| `material_type` | VARCHAR(100) |  |  |  |
| `safety_factor` | FLOAT |  |  |  |
| `verdict` | VARCHAR(20) |  |  |  |
| `inputs_json` | JSON | NN | fn |  |
| `results_json` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_spline_calculations_doc_no` (doc_no); `ix_rnd_spline_calculations_user_id` (user_id)

## `rnd_task_approvals`

Model: `RndTaskApproval`. An approval the assignee asks for *while working* on an R&D task — e.g.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `task_kind` | VARCHAR(20) | NN |  |  |
| `task_id` | INTEGER | NN |  |  |
| `request` | TEXT | NN |  |  |
| `document_ids` | JSON | NN | fn |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `requested_by_id` | INTEGER | NN |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN |  |  |

Indexes: `ix_rnd_task_approvals_task_id` (task_id)

## `rnd_task_events`

Model: `RndTaskEvent`. Everything that happened to a task, in order: created, extended

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `task_id` | INTEGER | NN |  | rnd_requirement_tasks.id |
| `action` | VARCHAR(20) | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `old_due_date` | DATE |  |  |  |
| `new_due_date` | DATE |  |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN |  |  |

Indexes: `ix_rnd_task_events_task_id` (task_id)

## `rnd_team_members`

Model: `RndTeamMember`. R&D › Settings: who may create Technical Offers and who may only see

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `role` | VARCHAR(20) | NN | member |  |
| `can_create_technical_offer` | BOOLEAN | NN | False |  |
| `can_view_technical_offer` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `rnd_technical_offers`

Model: `RndTechnicalOffer`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `record_id` | INTEGER | NN |  |  |
| `offer_number_base` | VARCHAR(60) | NN |  |  |
| `revision` | INTEGER | NN | 0 |  |
| `offer_number` | VARCHAR(80) | NN |  |  |
| `offer_date` | DATE | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `scope` | TEXT |  |  |  |
| `technical_details` | TEXT |  |  |  |
| `deviations` | TEXT |  |  |  |
| `exclusions` | TEXT |  |  |  |
| `revision_reason` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `created_by_id` | INTEGER | NN |  | users.id |
| `released_by_id` | INTEGER |  |  | users.id |
| `released_at` | DATETIME |  |  |  |
| `submitted_by_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `returned_reason` | TEXT |  |  |  |
| `revision_request_reason` | TEXT |  |  |  |
| `revision_requested_by_id` | INTEGER |  |  | users.id |
| `revision_requested_at` | DATETIME |  |  |  |
| `origin` | VARCHAR(10) | NN | rnd |  |
| `document_id` | INTEGER |  |  | crm_documents.id |
| `requirement_revision_no` | INTEGER |  |  |  |
| `notes` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_technical_offers_record_id` (record_id); `ix_rnd_technical_offers_source_record` (source, record_id)

## `rnd_tractive_effort_calculations`

Model: `TractiveEffortCalculation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `calculation_name` | VARCHAR(255) |  |  |  |
| `mode` | VARCHAR(20) |  |  |  |
| `load` | FLOAT |  |  |  |
| `loco_weight` | FLOAT |  |  |  |
| `speed` | FLOAT |  |  |  |
| `gradient` | FLOAT |  |  |  |
| `grad_type` | VARCHAR(20) |  |  |  |
| `curvature` | FLOAT |  |  |  |
| `curvature_unit` | VARCHAR(20) |  |  |  |
| `te_kg` | FLOAT |  |  |  |
| `power_hp` | FLOAT |  |  |  |
| `ohe_current_a` | FLOAT |  |  |  |
| `inputs_json` | JSON | NN | fn |  |
| `results_json` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_tractive_effort_calculations_user_id` (user_id)

## `rnd_vehicle_performance_calculations`

Model: `VehiclePerformanceCalculation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `calculation_name` | VARCHAR(255) |  |  |  |
| `loco_gvw_kg` | FLOAT |  |  |  |
| `max_speed_kmh` | FLOAT |  |  |  |
| `num_axles` | INTEGER |  |  |  |
| `rear_axle_ratio` | FLOAT |  |  |  |
| `shunting_load_t` | FLOAT |  |  |  |
| `peak_power_kw` | FLOAT |  |  |  |
| `max_traction_n` | FLOAT |  |  |  |
| `traction_no_slip_n` | FLOAT |  |  |  |
| `traction_status` | VARCHAR(50) |  |  |  |
| `inputs_json` | JSON | NN | fn |  |
| `results_json` | JSON | NN | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rnd_vehicle_performance_calculations_user_id` (user_id)

