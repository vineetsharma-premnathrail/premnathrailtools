# Database dictionary: quality

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


36 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `quality_approved_vendors`

Model: `QualityApprovedVendor`. Approved vendor list (AVL): one row per item × vendor. Rows are added

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `vendor_name` | VARCHAR(255) | NN |  |  |
| `vendor_key` | VARCHAR(255) | NN |  |  |
| `vendor_id` | INTEGER |  |  |  |
| `status` | VARCHAR(20) | NN | trial |  |
| `valid_until` | DATE |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `fai_id` | INTEGER |  |  | quality_first_articles.id |
| `sampling_state` | VARCHAR(10) | NN | normal |  |
| `recent_lots` | JSON |  |  |  |
| `consecutive_accepted` | INTEGER | NN | 0 |  |
| `skip_lot_active` | BOOLEAN | NN | False |  |
| `lots_since_inspected` | INTEGER | NN | 0 |  |
| `pending_action` | VARCHAR(10) |  |  |  |
| `pending_reason` | TEXT |  |  |  |
| `pending_requested_by_id` | INTEGER |  |  | users.id |
| `pending_requested_at` | DATETIME |  |  |  |
| `last_score` | FLOAT |  |  |  |
| `last_rated_period` | VARCHAR(20) |  |  |  |
| `status_reason` | TEXT |  |  |  |
| `status_changed_at` | DATETIME |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_approved_vendors_item_id` (item_id); `ix_quality_approved_vendors_status` (status); `ix_quality_approved_vendors_vendor_key` (vendor_key)

## `quality_aql_plans`

Model: `QualityAqlPlan`. ISO 2859-1 Table II-A/B/C single sampling plan for one code letter ×

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code_letter` | VARCHAR(2) | NN |  |  |
| `severity` | VARCHAR(10) | NN |  |  |
| `aql` | FLOAT | NN |  |  |
| `sample_size` | INTEGER | NN |  |  |
| `accept_number` | INTEGER | NN |  |  |
| `reject_number` | INTEGER | NN |  |  |

## `quality_capa_actions`

Model: `QualityCapaAction`. D5 corrective action / D7 preventive item with owner + due date. D6

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `capa_id` | INTEGER | NN |  | quality_capas.id |
| `kind` | VARCHAR(20) | NN | corrective |  |
| `prevention_type` | VARCHAR(30) |  |  |  |
| `description` | TEXT | NN |  |  |
| `owner_id` | INTEGER | NN |  | users.id |
| `due_date` | DATE | NN |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `evidence` | TEXT |  |  |  |
| `evidence_reference` | VARCHAR(200) |  |  |  |
| `done_by_id` | INTEGER |  |  | users.id |
| `done_at` | DATETIME |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `superseded` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_capa_actions_capa_id` (capa_id)

## `quality_capa_ncrs`

Model: `QualityCapaNcr`. D2 — an NCR covered by this CAPA (the repeat-defect trigger links

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `capa_id` | INTEGER | NN |  | quality_capas.id |
| `ncr_id` | INTEGER | NN |  | quality_ncrs.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_capa_ncrs_capa_id` (capa_id); `ix_quality_capa_ncrs_ncr_id` (ncr_id)

## `quality_capa_team`

Model: `QualityCapaTeamMember`. D1 — one member of the 8D team.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `capa_id` | INTEGER | NN |  | quality_capas.id |
| `user_id` | INTEGER | NN |  | users.id |
| `role` | VARCHAR(20) | NN | member |  |
| `department` | VARCHAR(100) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_capa_team_capa_id` (capa_id)

## `quality_capas`

Model: `QualityCapa`. Corrective / preventive action in 8D form. D1 team (+ owner), D2

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `capa_number` | VARCHAR(50) | NN U |  |  |
| `action_type` | VARCHAR(20) | NN | corrective |  |
| `trigger` | VARCHAR(20) | NN | manual |  |
| `severity` | VARCHAR(20) | NN | major |  |
| `ncr_id` | INTEGER |  |  | quality_ncrs.id |
| `complaint_id` | INTEGER |  |  | quality_customer_complaints.id |
| `audit_reference` | VARCHAR(150) |  |  |  |
| `item_id` | INTEGER |  |  | store_items.id |
| `item_name` | VARCHAR(255) |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `defect_code_id` | INTEGER |  |  | quality_defect_codes.id |
| `title` | VARCHAR(255) | NN |  |  |
| `responsible_user_id` | INTEGER |  |  | users.id |
| `due_date` | DATE |  |  |  |
| `problem_statement` | TEXT |  |  |  |
| `containment_actions` | TEXT |  |  |  |
| `containment_done_at` | DATETIME |  |  |  |
| `root_cause_method` | VARCHAR(20) |  |  |  |
| `why_analysis` | JSON |  |  |  |
| `fishbone` | JSON |  |  |  |
| `root_cause` | TEXT |  |  |  |
| `root_cause_found_at` | DATETIME |  |  |  |
| `action_plan` | TEXT |  |  |  |
| `implementation_summary` | TEXT |  |  |  |
| `prevention_not_needed_reason` | TEXT |  |  |  |
| `actions_completed_at` | DATETIME |  |  |  |
| `effectiveness_due_date` | DATE |  |  |  |
| `effectiveness_result` | VARCHAR(20) |  |  |  |
| `effectiveness_remarks` | TEXT |  |  |  |
| `effectiveness_checked_by_id` | INTEGER |  |  | users.id |
| `effectiveness_checked_at` | DATETIME |  |  |  |
| `verification_notes` | TEXT |  |  |  |
| `closure_remarks` | TEXT |  |  |  |
| `status` | VARCHAR(30) | NN | open |  |
| `reopen_count` | INTEGER | NN | 0 |  |
| `report_revision` | INTEGER | NN | 0 |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_capas_capa_number` (capa_number) unique; `ix_quality_capas_item_id` (item_id); `ix_quality_capas_vendor_name` (vendor_name)

## `quality_characteristics`

Model: `QualityCharacteristic`. Inspection characteristic master — the "what" of an inspection plan

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `char_type` | VARCHAR(20) | NN | variable |  |
| `unit` | VARCHAR(30) |  |  |  |
| `method` | VARCHAR(255) |  |  |  |
| `gauge_type` | VARCHAR(120) |  |  |  |
| `classification` | VARCHAR(20) | NN | minor |  |
| `description` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_characteristics_code` (code) unique

## `quality_checklist_items`

Model: `QualityChecklistItem`. A single parameter/method/acceptance-criteria row on a QualityChecklist.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `checklist_id` | INTEGER | NN |  | quality_checklists.id |
| `parameter` | VARCHAR(255) | NN |  |  |
| `method` | VARCHAR(255) |  |  |  |
| `acceptance_criteria` | TEXT |  |  |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `quality_checklists`

Model: `QualityChecklist`. A reusable named checklist (set of parameters/methods/acceptance

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `category` | VARCHAR(100) |  |  |  |
| `status` | VARCHAR(20) | NN | active |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

## `quality_complaint_photos`

Model: `QualityComplaintPhoto`. A photo of the failed part / site, stored in SharePoint like lot photos.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `complaint_id` | INTEGER | NN |  | quality_customer_complaints.id |
| `file_name` | VARCHAR(255) | NN |  |  |
| `file_path` | VARCHAR(1000) | NN |  |  |
| `content_type` | VARCHAR(150) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `caption` | VARCHAR(255) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_complaint_photos_complaint_id` (complaint_id)

## `quality_customer_complaints`

Model: `QualityCustomerComplaint`. A customer complaint against delivered goods: logged with the item and

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `complaint_number` | VARCHAR(50) | NN U |  |  |
| `source` | VARCHAR(30) | NN | email |  |
| `source_reference` | VARCHAR(150) |  |  |  |
| `service_ticket_id` | INTEGER |  |  |  |
| `customer_name` | VARCHAR(255) | NN |  |  |
| `customer_org_id` | INTEGER |  |  |  |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `contact_person` | VARCHAR(150) |  |  |  |
| `item_id` | INTEGER |  |  | store_items.id |
| `item_name` | VARCHAR(255) |  |  |  |
| `item_code` | VARCHAR(100) |  |  |  |
| `serial_number` | VARCHAR(100) |  |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `quantity_affected` | FLOAT |  |  |  |
| `category` | VARCHAR(50) |  |  |  |
| `defect_code_id` | INTEGER |  |  | quality_defect_codes.id |
| `description` | TEXT | NN |  |  |
| `severity` | VARCHAR(20) | NN | minor |  |
| `status` | VARCHAR(30) | NN | open |  |
| `complaint_date` | DATE | NN |  |  |
| `received_by_id` | INTEGER |  |  | users.id |
| `owner_id` | INTEGER |  |  | users.id |
| `ncr_id` | INTEGER |  |  | quality_ncrs.id |
| `capa_id` | INTEGER |  |  |  |
| `investigation_started_at` | DATETIME |  |  |  |
| `containment_notes` | TEXT |  |  |  |
| `repeat_of_id` | INTEGER |  |  |  |
| `response_text` | TEXT |  |  |  |
| `response_sent_at` | DATETIME |  |  |  |
| `response_sent_by_id` | INTEGER |  |  | users.id |
| `customer_accepted_at` | DATETIME |  |  |  |
| `customer_acceptance_reference` | VARCHAR(200) |  |  |  |
| `replacement_cost` | FLOAT |  |  |  |
| `travel_cost` | FLOAT |  |  |  |
| `rework_cost` | FLOAT |  |  |  |
| `other_cost` | FLOAT |  |  |  |
| `resolution_notes` | TEXT |  |  |  |
| `rejection_reason` | TEXT |  |  |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_customer_complaints_batch_number` (batch_number); `ix_quality_customer_complaints_capa_id` (capa_id); `ix_quality_customer_complaints_complaint_number` (complaint_number) unique; `ix_quality_customer_complaints_erp_project_id` (erp_project_id); `ix_quality_customer_complaints_item_id` (item_id)

## `quality_defect_codes`

Model: `QualityDefectCode`. Defect code master. Retired with is_active=false, never deleted.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `category` | VARCHAR(30) | NN |  |  |
| `description` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_defect_codes_code` (code) unique

## `quality_disposition_codes`

Model: `QualityDispositionCode`. Disposition code master — a named disposition mapped to one of the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `disposition_type` | VARCHAR(30) | NN |  |  |
| `description` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_disposition_codes_code` (code) unique

## `quality_documents`

Model: `QualityDocument`. A quality-related file (SOP, specification, certificate, etc.), stored

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `doc_type` | VARCHAR(30) | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `version` | VARCHAR(20) |  |  |  |
| `linked_standard_id` | INTEGER |  |  | quality_standards.id |
| `file_name` | VARCHAR(255) | NN |  |  |
| `file_path` | VARCHAR(1000) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `mime_type` | VARCHAR(255) |  |  |  |
| `description` | TEXT |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `uploaded_by_name` | VARCHAR(150) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

## `quality_first_articles`

Model: `QualityFirstArticle`. First Article Inspection (FAI) for one item × drawing revision ×

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `fai_number` | VARCHAR(50) | NN U |  |  |
| `item_id` | INTEGER | NN |  | store_items.id |
| `item_code` | VARCHAR(100) |  |  |  |
| `item_name` | VARCHAR(255) | NN |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `drawing_ref` | VARCHAR(255) |  |  |  |
| `trigger` | VARCHAR(20) | NN |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `source_type` | VARCHAR(30) | NN |  |  |
| `source_reference` | VARCHAR(100) |  |  |  |
| `lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_remarks` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_first_articles_fai_number` (fai_number) unique; `ix_quality_first_articles_item_id` (item_id); `ix_quality_first_articles_lot_id` (lot_id); `ix_quality_first_articles_status` (status)

## `quality_gauge_calibrations`

Model: `QualityGaugeCalibration`. One calibration done on a gauge (in-house or by an NABL lab).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `gauge_id` | INTEGER | NN |  | quality_gauges.id |
| `calibrated_on` | DATE | NN |  |  |
| `result` | VARCHAR(20) | NN |  |  |
| `next_due_on` | DATE |  |  |  |
| `agency` | VARCHAR(200) |  |  |  |
| `certificate_ref` | VARCHAR(150) |  |  |  |
| `error_found` | FLOAT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `recorded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_gauge_calibrations_gauge_id` (gauge_id)

## `quality_gauges`

Model: `QualityGauge`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(50) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `gauge_type` | VARCHAR(120) |  |  |  |
| `make` | VARCHAR(120) |  |  |  |
| `serial_number` | VARCHAR(120) |  |  |  |
| `measuring_range` | VARCHAR(120) |  |  |  |
| `least_count` | VARCHAR(60) |  |  |  |
| `location` | VARCHAR(150) |  |  |  |
| `custodian_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(30) | NN | active |  |
| `calibration_interval_days` | INTEGER | NN | 365 |  |
| `last_calibrated_on` | DATE |  |  |  |
| `next_due_on` | DATE |  |  |  |
| `certificate_ref` | VARCHAR(150) |  |  |  |
| `calibration_agency` | VARCHAR(200) |  |  |  |
| `maintenance_asset_id` | INTEGER |  |  | maintenance_assets.id |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_gauges_code` (code) unique; `ix_quality_gauges_next_due_on` (next_due_on); `ix_quality_gauges_status` (status)

## `quality_inspection_attachments`

Model: `QualityInspectionAttachment`. A file attached to a QualityInspection. Uses TimestampMixin's

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `inspection_id` | INTEGER | NN |  | quality_inspections.id |
| `filename` | VARCHAR(255) | NN |  |  |
| `file_path` | VARCHAR(500) | NN |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `quality_inspection_calls`

Model: `QualityInspectionCall`. A customer / third-party inspection call (RITES, RDSO, the customer

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `call_number` | VARCHAR(50) | NN U |  |  |
| `status` | VARCHAR(25) | NN | requested |  |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `order_reference` | VARCHAR(150) |  |  |  |
| `customer_name` | VARCHAR(255) |  |  |  |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `item_code` | VARCHAR(100) |  |  |  |
| `item_name` | VARCHAR(255) | NN |  |  |
| `uom` | VARCHAR(20) |  |  |  |
| `quantity` | FLOAT | NN |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `agency` | VARCHAR(50) | NN |  |  |
| `requested_date` | DATE | NN |  |  |
| `call_date` | DATE |  |  |  |
| `inspector_name` | VARCHAR(150) |  |  |  |
| `result_date` | DATE |  |  |  |
| `accepted_qty` | FLOAT |  |  |  |
| `rejected_qty` | FLOAT |  |  |  |
| `certificate_number` | VARCHAR(150) |  |  |  |
| `certificate_file_name` | VARCHAR(255) |  |  |  |
| `certificate_file_path` | VARCHAR(1000) |  |  |  |
| `certificate_content_type` | VARCHAR(150) |  |  |  |
| `result_remarks` | TEXT |  |  |  |
| `ncr_id` | INTEGER |  |  | quality_ncrs.id |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `result_recorded_by_id` | INTEGER |  |  | users.id |
| `result_recorded_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_inspection_calls_call_number` (call_number) unique; `ix_quality_inspection_calls_erp_project_id` (erp_project_id); `ix_quality_inspection_calls_item_id` (item_id); `ix_quality_inspection_calls_order_project_element_id` (order_project_element_id); `ix_quality_inspection_calls_order_project_id` (order_project_id); `ix_quality_inspection_calls_status` (status)

## `quality_inspection_lots`

Model: `QualityInspectionLot`. One inspection of one quantity of one item at one inspection point.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lot_number` | VARCHAR(50) | NN U |  |  |
| `inspection_type` | VARCHAR(20) | NN |  |  |
| `status` | VARCHAR(20) | NN | created |  |
| `source_type` | VARCHAR(20) | NN |  |  |
| `source_id` | INTEGER |  |  |  |
| `source_reference` | VARCHAR(100) |  |  |  |
| `grn_item_id` | INTEGER |  |  | p2p_goods_receipt_items.id |
| `ncr_id` | INTEGER |  |  |  |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `item_id` | INTEGER | NN |  | store_items.id |
| `item_code` | VARCHAR(100) |  |  |  |
| `item_name` | VARCHAR(255) | NN |  |  |
| `uom` | VARCHAR(20) |  |  |  |
| `quantity` | FLOAT | NN |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `location_id` | INTEGER |  |  | store_locations.id |
| `stock_in_quality` | BOOLEAN | NN | False |  |
| `plan_id` | INTEGER |  |  | quality_inspection_plans.id |
| `plan_revision` | INTEGER |  |  |  |
| `sampling_severity` | VARCHAR(10) | NN | normal |  |
| `sample_size` | INTEGER |  |  |  |
| `skip_lot` | BOOLEAN | NN | False |  |
| `test_certificate_required` | BOOLEAN | NN | False |  |
| `test_certificate_received` | BOOLEAN | NN | False |  |
| `test_certificate_reference` | VARCHAR(150) |  |  |  |
| `assigned_to_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `started_at` | DATETIME |  |  |  |
| `results_recorded_by_id` | INTEGER |  |  | users.id |
| `results_recorded_at` | DATETIME |  |  |  |
| `decision` | VARCHAR(30) |  |  |  |
| `accepted_qty` | FLOAT |  |  |  |
| `rejected_qty` | FLOAT |  |  |  |
| `deviation_reference` | VARCHAR(150) |  |  |  |
| `decision_remarks` | TEXT |  |  |  |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `lot_date` | DATE | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_inspection_lots_assigned_to_id` (assigned_to_id); `ix_quality_inspection_lots_grn_item_id` (grn_item_id); `ix_quality_inspection_lots_inspection_type` (inspection_type); `ix_quality_inspection_lots_item_id` (item_id); `ix_quality_inspection_lots_lot_number` (lot_number) unique; `ix_quality_inspection_lots_order_project_element_id` (order_project_element_id); `ix_quality_inspection_lots_order_project_id` (order_project_id); `ix_quality_inspection_lots_status` (status)

## `quality_inspection_plan_lines`

Model: `QualityInspectionPlanLine`. One characteristic to check on a plan: nominal/min/max for variable

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `plan_id` | INTEGER | NN |  | quality_inspection_plans.id |
| `characteristic_id` | INTEGER | NN |  | quality_characteristics.id |
| `sequence` | INTEGER | NN | 10 |  |
| `nominal` | FLOAT |  |  |  |
| `min_value` | FLOAT |  |  |  |
| `max_value` | FLOAT |  |  |  |
| `classification` | VARCHAR(20) |  |  |  |
| `method` | VARCHAR(255) |  |  |  |
| `aql` | FLOAT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_inspection_plan_lines_plan_id` (plan_id)

## `quality_inspection_plans`

Model: `QualityInspectionPlan`. Inspection plan = item × inspection type × revision. Its lines say

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `plan_number` | VARCHAR(50) | NN U |  |  |
| `item_id` | INTEGER |  |  | store_items.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `item_code` | VARCHAR(100) |  |  |  |
| `inspection_type` | VARCHAR(20) | NN |  |  |
| `revision` | INTEGER | NN | 1 |  |
| `supersedes_id` | INTEGER |  |  | quality_inspection_plans.id |
| `title` | VARCHAR(255) |  |  |  |
| `sampling_type` | VARCHAR(10) | NN | aql |  |
| `aql` | FLOAT |  |  |  |
| `inspection_level` | VARCHAR(5) | NN | II |  |
| `fixed_sample_size` | INTEGER |  |  |  |
| `checklist_id` | INTEGER |  |  | quality_checklists.id |
| `standard_id` | INTEGER |  |  | quality_standards.id |
| `sampling_plan` | VARCHAR(255) |  |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `obsoleted_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_inspection_plans_item_id` (item_id); `ix_quality_inspection_plans_plan_number` (plan_number) unique; `uq_quality_plan_one_approved` (item_id, inspection_type) unique

## `quality_inspection_results`

Model: `QualityInspectionResult`. A single parameter/method/acceptance-criteria/observed-value/result

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `inspection_id` | INTEGER | NN |  | quality_inspections.id |
| `parameter` | VARCHAR(255) | NN |  |  |
| `method` | VARCHAR(255) |  |  |  |
| `acceptance_criteria` | TEXT |  |  |  |
| `observed_value` | VARCHAR(255) |  |  |  |
| `result` | VARCHAR(10) |  |  |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `quality_inspections`

Model: `QualityInspection`. A single inspection instance (incoming / in-process / final) raised

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `inspection_number` | VARCHAR(50) | NN U |  |  |
| `inspection_type` | VARCHAR(20) | NN |  |  |
| `inspection_plan_id` | INTEGER |  |  | quality_inspection_plans.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `item_code` | VARCHAR(100) |  |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `quantity_inspected` | FLOAT |  |  |  |
| `quantity_accepted` | FLOAT |  |  |  |
| `quantity_rejected` | FLOAT |  |  |  |
| `vendor_id` | INTEGER |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `p2p_request_id` | INTEGER |  |  | p2p_requests.id |
| `project_label` | VARCHAR(255) |  |  |  |
| `inspected_by_id` | INTEGER |  |  | users.id |
| `inspection_date` | DATE | NN |  |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_inspections_inspection_number` (inspection_number) unique

## `quality_lot_photos`

Model: `QualityLotPhoto`. A photo taken during inspection, stored in SharePoint (same as other

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lot_id` | INTEGER | NN |  | quality_inspection_lots.id |
| `result_id` | INTEGER |  |  | quality_lot_results.id |
| `file_name` | VARCHAR(255) | NN |  |  |
| `file_path` | VARCHAR(1000) | NN |  |  |
| `content_type` | VARCHAR(150) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `caption` | VARCHAR(255) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_lot_photos_lot_id` (lot_id)

## `quality_lot_results`

Model: `QualityLotResult`. One characteristic of the attached plan, copied onto the lot when the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lot_id` | INTEGER | NN |  | quality_inspection_lots.id |
| `plan_line_id` | INTEGER |  |  | quality_inspection_plan_lines.id |
| `characteristic_id` | INTEGER | NN |  | quality_characteristics.id |
| `sequence` | INTEGER | NN | 10 |  |
| `characteristic_name` | VARCHAR(200) | NN |  |  |
| `char_type` | VARCHAR(20) | NN |  |  |
| `classification` | VARCHAR(20) | NN |  |  |
| `unit` | VARCHAR(30) |  |  |  |
| `method` | VARCHAR(255) |  |  |  |
| `nominal` | FLOAT |  |  |  |
| `min_value` | FLOAT |  |  |  |
| `max_value` | FLOAT |  |  |  |
| `aql` | FLOAT |  |  |  |
| `sample_size` | INTEGER | NN |  |  |
| `accept_number` | INTEGER | NN | 0 |  |
| `reject_number` | INTEGER | NN | 1 |  |
| `measured_values` | JSON |  |  |  |
| `defects_found` | INTEGER |  |  |  |
| `result` | VARCHAR(10) |  |  |  |
| `defect_code_id` | INTEGER |  |  | quality_defect_codes.id |
| `gauge_id` | INTEGER |  |  | quality_gauges.id |
| `gauge_reference` | VARCHAR(100) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `recorded_by_id` | INTEGER |  |  | users.id |
| `recorded_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_lot_results_lot_id` (lot_id)

## `quality_master_values`

Model: `QualityMasterValue`. One value of a simple Quality master list (NCR sources, complaint

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `list_key` | VARCHAR(40) | NN |  |  |
| `value` | VARCHAR(60) | NN |  |  |
| `label` | VARCHAR(150) | NN |  |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_master_values_list_key` (list_key)

## `quality_ncr_approvals`

Model: `QualityNcrApproval`. One authority's sign-off on an NCR's proposed disposition. A new

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ncr_id` | INTEGER | NN |  | quality_ncrs.id |
| `role` | VARCHAR(30) | NN |  |  |
| `decision` | VARCHAR(10) | NN |  |  |
| `disposition_type` | VARCHAR(30) | NN |  |  |
| `approved_by_id` | INTEGER | NN |  | users.id |
| `remarks` | TEXT |  |  |  |
| `superseded` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_ncr_approvals_ncr_id` (ncr_id)

## `quality_ncrs`

Model: `QualityNcr`. Non-Conformance Report. Raised automatically for rejected quantity /

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ncr_number` | VARCHAR(50) | NN U |  |  |
| `source` | VARCHAR(30) | NN |  |  |
| `severity` | VARCHAR(20) | NN | minor |  |
| `status` | VARCHAR(20) | NN | open |  |
| `auto_raised` | BOOLEAN | NN | False |  |
| `inspection_id` | INTEGER |  |  | quality_inspections.id |
| `lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `source_reference` | VARCHAR(100) |  |  |  |
| `item_id` | INTEGER |  |  | store_items.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `item_code` | VARCHAR(100) |  |  |  |
| `quantity` | FLOAT |  |  |  |
| `uom` | VARCHAR(20) |  |  |  |
| `batch_number` | VARCHAR(100) |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `location_id` | INTEGER |  |  | store_locations.id |
| `stock_blocked` | BOOLEAN | NN | False |  |
| `defect_code_id` | INTEGER |  |  | quality_defect_codes.id |
| `description` | TEXT | NN |  |  |
| `root_cause` | TEXT |  |  |  |
| `raised_by_id` | INTEGER |  |  | users.id |
| `ncr_date` | DATE | NN |  |  |
| `disposition_code_id` | INTEGER |  |  | quality_disposition_codes.id |
| `disposition_type` | VARCHAR(30) |  |  |  |
| `disposition_status` | VARCHAR(20) | NN | none |  |
| `disposition_remarks` | TEXT |  |  |  |
| `customer_approval_required` | BOOLEAN | NN | False |  |
| `customer_approval_reference` | VARCHAR(150) |  |  |  |
| `disposition_proposed_by_id` | INTEGER |  |  | users.id |
| `disposition_proposed_at` | DATETIME |  |  |  |
| `disposition_decided_at` | DATETIME |  |  |  |
| `estimated_value` | FLOAT |  |  |  |
| `action_reference` | VARCHAR(150) |  |  |  |
| `action_remarks` | TEXT |  |  |  |
| `action_done_by_id` | INTEGER |  |  | users.id |
| `action_done_at` | DATETIME |  |  |  |
| `reinspection_lot_id` | INTEGER |  |  | quality_inspection_lots.id |
| `verified_by_id` | INTEGER |  |  | users.id |
| `verified_at` | DATETIME |  |  |  |
| `verification_remarks` | TEXT |  |  |  |
| `material_cost` | FLOAT |  |  |  |
| `rework_cost` | FLOAT |  |  |  |
| `other_cost` | FLOAT |  |  |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_ncrs_item_id` (item_id); `ix_quality_ncrs_lot_id` (lot_id); `ix_quality_ncrs_ncr_number` (ncr_number) unique

## `quality_rejections`

Model: `QualityRejection`. A rejected batch/item — optionally linked to an NCR and/or the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rejection_number` | VARCHAR(50) | NN U |  |  |
| `ncr_id` | INTEGER |  |  | quality_ncrs.id |
| `inspection_id` | INTEGER |  |  | quality_inspections.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `item_code` | VARCHAR(100) |  |  |  |
| `quantity` | FLOAT |  |  |  |
| `disposition` | VARCHAR(30) | NN |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `vendor_id` | INTEGER |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `rejection_date` | DATE | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_rejections_rejection_number` (rejection_number) unique

## `quality_sample_size_codes`

Model: `QualitySampleSizeCode`. ISO 2859-1 Table I: lot size range → sample size code letter, per

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `inspection_level` | VARCHAR(5) | NN |  |  |
| `lot_size_min` | INTEGER | NN |  |  |
| `lot_size_max` | INTEGER |  |  |  |
| `code_letter` | VARCHAR(2) | NN |  |  |

## `quality_settings`

Model: `QualitySetting`. Quality → Settings single values (numbering prefixes, thresholds, KPI

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `key` | VARCHAR(100) | NN U |  |  |
| `value` | JSONB |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `quality_standards`

Model: `QualityStandard`. A reference quality standard/specification (e.g. an internal SOP or an

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `standard_code` | VARCHAR(50) | NN U |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `category` | VARCHAR(100) |  |  |  |
| `description` | TEXT |  |  |  |
| `effective_date` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | active |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_standards_standard_code` (standard_code) unique

## `quality_supplier_scorecards`

Model: `QualitySupplierScorecard`. Monthly vendor rating, computed automatically (services/supplier_quality

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `vendor_id` | INTEGER |  |  |  |
| `vendor_name` | VARCHAR(255) | NN |  |  |
| `vendor_key` | VARCHAR(255) |  |  |  |
| `period` | VARCHAR(20) | NN |  |  |
| `period_start` | DATE |  |  |  |
| `lots_count` | INTEGER | NN | 0 |  |
| `received_qty` | FLOAT | NN | 0 |  |
| `accepted_qty` | FLOAT | NN | 0 |  |
| `rejected_lots` | INTEGER | NN | 0 |  |
| `quality_score` | FLOAT |  |  |  |
| `ncr_minor` | INTEGER | NN | 0 |  |
| `ncr_major` | INTEGER | NN | 0 |  |
| `ncr_critical` | INTEGER | NN | 0 |  |
| `ncr_score` | FLOAT |  |  |  |
| `deliveries` | INTEGER | NN | 0 |  |
| `on_time_deliveries` | INTEGER | NN | 0 |  |
| `on_time_delivery_score` | FLOAT |  |  |  |
| `overall_score` | FLOAT |  |  |  |
| `weights` | JSON |  |  |  |
| `rating_band` | VARCHAR(20) |  |  |  |
| `rejection_count` | INTEGER | NN | 0 |  |
| `ncr_count` | INTEGER | NN | 0 |  |
| `status` | VARCHAR(10) | NN | draft |  |
| `notes` | TEXT |  |  |  |
| `computed_at` | DATETIME |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_quality_supplier_scorecards_vendor_key` (vendor_key)

## `quality_vendor_audits`

Model: `QualityVendorAudit`. Vendor audit: scheduled, then completed with score / result and

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `audit_number` | VARCHAR(50) | NN U |  |  |
| `vendor_name` | VARCHAR(255) | NN |  |  |
| `vendor_key` | VARCHAR(255) | NN |  |  |
| `scope` | TEXT |  |  |  |
| `planned_date` | DATE | NN |  |  |
| `auditor_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | planned |  |
| `audit_date` | DATE |  |  |  |
| `score` | FLOAT |  |  |  |
| `result` | VARCHAR(20) |  |  |  |
| `findings` | JSON |  |  |  |
| `capa_id` | INTEGER |  |  | quality_capas.id |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `completed_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_vendor_audits_audit_number` (audit_number) unique; `ix_quality_vendor_audits_vendor_key` (vendor_key)

## `quality_vendor_status_events`

Model: `QualityVendorStatusEvent`. History of an AVL row: status changes, block requests and decisions,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `avl_id` | INTEGER | NN |  | quality_approved_vendors.id |
| `event` | VARCHAR(30) | NN |  |  |
| `from_status` | VARCHAR(20) |  |  |  |
| `to_status` | VARCHAR(20) |  |  |  |
| `reason` | TEXT |  |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_quality_vendor_status_events_avl_id` (avl_id)

