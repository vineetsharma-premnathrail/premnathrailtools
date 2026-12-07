# Database dictionary: erp

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


12 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `erp_project_attachment_shares`

Model: `ProjectAttachmentShare`. Grants read access to a private ProjectAttachment (in addition to the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `attachment_id` | INTEGER | NN |  | erp_project_attachments.id |
| `user_id` | INTEGER |  |  | users.id |
| `department` | VARCHAR(100) |  |  |  |
| `designation` | VARCHAR(100) |  |  |  |

## `erp_project_attachments`

Model: `ProjectAttachment`. A file uploaded against a Project/machine, stored in SharePoint (only the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER | NN |  | erp_projects.id |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `is_private` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `erp_project_letters`

Model: `ProjectLetter`. A free-form letter written in the portal against a Project/machine

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER | NN |  | erp_projects.id |
| `seq` | INTEGER | NN |  |  |
| `revision` | INTEGER | NN | 0 |  |
| `letter_no` | VARCHAR(150) | NN |  |  |
| `letter_date` | DATE | NN |  |  |
| `recipient` | TEXT | NN |  |  |
| `subject` | VARCHAR(300) | NN |  |  |
| `body` | TEXT | NN |  |  |
| `signatory_name` | VARCHAR(150) |  |  |  |
| `signatory_designation` | VARCHAR(150) |  |  |  |
| `letter_type` | VARCHAR(40) | NN | general |  |
| `data` | JSON |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_erp_project_letters_project_id` (project_id)

## `erp_projects`

Model: `Project`. A deployed machine/vehicle/asset that Service Requests are raised against.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `machine_type` | VARCHAR(100) |  |  |  |
| `model_name` | VARCHAR(200) |  |  |  |
| `serial_number` | VARCHAR(100) | NN U |  |  |
| `engine_number` | VARCHAR(100) |  |  |  |
| `chassis_number` | VARCHAR(100) |  |  |  |
| `application_type` | VARCHAR(100) |  |  |  |
| `status` | VARCHAR(50) | NN | active |  |
| `po_number` | VARCHAR(100) |  |  |  |
| `po_date` | DATE |  |  |  |
| `delivery_date` | DATE |  |  |  |
| `third_party_inspection_required` | BOOLEAN | NN | False |  |
| `inspection_agency` | VARCHAR(50) |  |  |  |
| `commissioning_date` | DATE |  |  |  |
| `handover_date` | DATE |  |  |  |
| `client_company` | VARCHAR(255) |  |  |  |
| `client_name` | VARCHAR(255) |  |  |  |
| `client_designation` | VARCHAR(100) |  |  |  |
| `client_email` | VARCHAR(255) |  |  |  |
| `client_phone` | VARCHAR(50) |  |  |  |
| `client_phone_alt` | VARCHAR(50) |  |  |  |
| `client_address` | TEXT |  |  |  |
| `client_gst` | VARCHAR(50) |  |  |  |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `product_id` | INTEGER |  |  | products.id |
| `site_name` | VARCHAR(255) |  |  |  |
| `site_location` | VARCHAR(255) |  |  |  |
| `site_state` | VARCHAR(100) |  |  |  |
| `site_pincode` | VARCHAR(10) |  |  |  |
| `site_country` | VARCHAR(100) |  | India |  |
| `zone` | VARCHAR(100) |  |  |  |
| `is_export` | BOOLEAN | NN | False |  |
| `warranty_start_date` | DATE |  |  |  |
| `warranty_end_date` | DATE |  |  |  |
| `warranty_override` | VARCHAR(50) |  |  |  |
| `extended_warranty` | BOOLEAN | NN | False |  |
| `extended_warranty_end` | DATE |  |  |  |
| `amc_status` | VARCHAR(50) |  |  |  |
| `amc_end_date` | DATE |  |  |  |
| `operator_name` | VARCHAR(255) |  |  |  |
| `operator_phone` | VARCHAR(50) |  |  |  |
| `operator_email` | VARCHAR(255) |  |  |  |
| `operator_qualification` | VARCHAR(200) |  |  |  |
| `specifications` | TEXT |  |  |  |
| `installed_options` | TEXT |  |  |  |
| `software_version` | VARCHAR(50) |  |  |  |
| `year_of_manufacture` | VARCHAR(50) |  |  |  |
| `notes` | TEXT |  |  |  |
| `tech_notes` | TEXT |  |  |  |
| `warranty_terms` | TEXT |  |  |  |
| `approval_status` | VARCHAR(20) | NN | approved |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `approval_remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `pm_project_id` | INTEGER |  |  | pm_projects.id |
| `lifecycle_stage` | VARCHAR(30) | NN | delivered |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_erp_projects_customer_id` (customer_id); `ix_erp_projects_pm_project_id` (pm_project_id); `ix_erp_projects_product_id` (product_id); `ix_erp_projects_serial_number` (serial_number) unique

## `erp_service_contract_billing`

Model: `ServiceContractBilling`. One billing period of the plan; invoiced = an AR (sales) invoice drafted

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `contract_id` | INTEGER | NN |  | erp_service_contracts.id |
| `sequence` | INTEGER | NN |  |  |
| `period_start` | DATE | NN |  |  |
| `period_end` | DATE | NN |  |  |
| `due_date` | DATE | NN |  |  |
| `amount` | NUMERIC(18, 2) | NN |  |  |
| `status` | VARCHAR(20) | NN | planned |  |
| `ar_transaction_id` | INTEGER |  |  | ar_transactions.id |
| `invoiced_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_erp_service_contract_billing_ar_transaction_id` (ar_transaction_id); `ix_erp_service_contract_billing_contract_id` (contract_id); `ix_erp_service_contract_billing_due_date` (due_date)

## `erp_service_contract_machines`

Model: `ServiceContractMachine`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `contract_id` | INTEGER | NN |  | erp_service_contracts.id |
| `project_id` | INTEGER | NN |  | erp_projects.id |

Indexes: `ix_erp_service_contract_machines_contract_id` (contract_id); `ix_erp_service_contract_machines_project_id` (project_id)

## `erp_service_contracts`

Model: `ServiceContract`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `contract_number` | VARCHAR(40) | NN U |  |  |
| `contract_type` | VARCHAR(30) | NN |  |  |
| `title` | VARCHAR(255) |  |  |  |
| `customer_id` | INTEGER | NN |  | crm_organizations.id |
| `status` | VARCHAR(30) | NN | draft |  |
| `start_date` | DATE | NN |  |  |
| `end_date` | DATE | NN |  |  |
| `contract_value` | NUMERIC(18, 2) | NN | 0 |  |
| `gst_rate` | NUMERIC(7, 3) | NN | 18 |  |
| `sac_code` | VARCHAR(20) |  |  |  |
| `billing_frequency` | VARCHAR(20) | NN | quarterly |  |
| `bill_in_advance` | BOOLEAN | NN | True |  |
| `visits_included` | INTEGER | NN | 0 |  |
| `labour_covered` | BOOLEAN | NN | True |  |
| `spares_covered` | BOOLEAN | NN | False |  |
| `sla_response_hours` | INTEGER |  |  |  |
| `sla_resolution_hours` | INTEGER |  |  |  |
| `customer_po_number` | VARCHAR(100) |  |  |  |
| `customer_po_date` | DATE |  |  |  |
| `terms` | TEXT |  |  |  |
| `renewed_from_id` | INTEGER |  |  | erp_service_contracts.id |
| `submitted_by_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `approval_remarks` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_erp_service_contracts_contract_number` (contract_number) unique; `ix_erp_service_contracts_customer_id` (customer_id); `ix_erp_service_contracts_end_date` (end_date); `ix_erp_service_contracts_status` (status)

## `erp_service_material_attachments`

Model: `ServiceMaterialAttachment`. A photo uploaded against a Service Material, stored in SharePoint (only the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `service_material_id` | INTEGER | NN |  | erp_service_materials.id |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `erp_service_materials`

Model: `ServiceMaterial`. A spare-part / material line item attached to a Service Request.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `service_request_id` | INTEGER | NN |  | erp_service_requests.id |
| `material_name` | VARCHAR(255) | NN |  |  |
| `part_number` | VARCHAR(100) |  |  |  |
| `model_number` | VARCHAR(100) |  |  |  |
| `description` | VARCHAR(500) |  |  |  |
| `estimated_budget` | FLOAT |  |  |  |
| `reason` | VARCHAR(500) |  |  |  |
| `quantity` | FLOAT | NN | 1 |  |
| `unit` | VARCHAR(20) | NN | pcs |  |
| `is_warranty_covered` | BOOLEAN | NN | False |  |
| `phase` | VARCHAR(20) | NN | expected |  |
| `status` | VARCHAR(50) |  | pending |  |
| `pr_id` | INTEGER |  |  | p2p_requests.id |
| `pr_number` | VARCHAR(50) |  |  |  |
| `pr_status` | VARCHAR(30) |  |  |  |
| `received_quantity` | FLOAT | NN | 0 |  |
| `receiving_status` | VARCHAR(20) | NN | pending |  |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `location_id` | INTEGER |  |  | store_locations.id |
| `qty_issued` | FLOAT | NN | 0 |  |
| `qty_returned` | FLOAT | NN | 0 |  |
| `unit_cost` | FLOAT |  |  |  |
| `unit_price` | FLOAT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_erp_service_materials_store_item_id` (store_item_id)

## `erp_service_request_attachments`

Model: `ServiceRequestAttachment`. A file uploaded against a Service Request, stored in SharePoint (only the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `service_request_id` | INTEGER | NN |  | erp_service_requests.id |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `erp_service_requests`

Model: `ServiceRequest`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_number` | VARCHAR(50) | NN U |  |  |
| `legacy_sr_number` | VARCHAR(100) | U |  |  |
| `project_id` | INTEGER | NN |  | erp_projects.id |
| `issue_title` | TEXT | NN |  |  |
| `issue_description` | TEXT |  |  |  |
| `issue_category` | VARCHAR(100) |  |  |  |
| `service_type` | VARCHAR(40) |  |  |  |
| `sub_category` | VARCHAR(100) |  |  |  |
| `status` | VARCHAR(50) | NN | open |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `root_cause` | TEXT |  |  |  |
| `failure_mode` | VARCHAR(200) |  |  |  |
| `warranty_status` | VARCHAR(50) |  |  |  |
| `warranty_claim_number` | VARCHAR(100) |  |  |  |
| `warranty_claim_status` | VARCHAR(50) |  |  |  |
| `warranty_approved_amount` | FLOAT |  |  |  |
| `sla_response_hours` | INTEGER |  |  |  |
| `sla_resolution_hours` | INTEGER |  |  |  |
| `sla_response_met` | BOOLEAN |  |  |  |
| `sla_resolution_met` | BOOLEAN |  |  |  |
| `first_response_at` | DATETIME |  |  |  |
| `resolution_at` | DATETIME |  |  |  |
| `sla_profile` | VARCHAR(30) |  |  |  |
| `sla_response_due_at` | DATETIME |  |  |  |
| `sla_resolution_due_at` | DATETIME |  |  |  |
| `reported_by_name` | VARCHAR(255) |  |  |  |
| `reported_by_phone` | VARCHAR(50) |  |  |  |
| `reported_by_email` | VARCHAR(255) |  |  |  |
| `assigned_service_person_id` | INTEGER |  |  |  |
| `assigned_to_name` | VARCHAR(255) |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `opened_at` | DATETIME |  |  |  |
| `closed_at` | DATETIME |  |  |  |
| `expected_date_to_attend` | DATE |  |  |  |
| `expected_completion_date` | DATE |  |  |  |
| `actual_date_attended` | DATE |  |  |  |
| `actual_completion_date` | DATE |  |  |  |
| `actual_service_duration_hours` | FLOAT |  |  |  |
| `downtime_hours` | FLOAT |  |  |  |
| `resolution_description` | TEXT |  |  |  |
| `service_report_notes` | TEXT |  |  |  |
| `preventive_actions` | TEXT |  |  |  |
| `customer_feedback` | TEXT |  |  |  |
| `customer_satisfaction` | INTEGER |  |  |  |
| `customer_sign_off_name` | VARCHAR(255) |  |  |  |
| `customer_sign_off_date` | DATE |  |  |  |
| `service_cost` | FLOAT | NN | 0 |  |
| `transport_cost` | FLOAT | NN | 0 |  |
| `accommodation_cost` | FLOAT | NN | 0 |  |
| `miscellaneous_cost` | FLOAT | NN | 0 |  |
| `total_material_cost` | FLOAT | NN | 0 |  |
| `tax_percentage` | FLOAT | NN | 18.0 |  |
| `tax_amount` | FLOAT | NN | 0 |  |
| `total_bill` | FLOAT | NN | 0 |  |
| `payment_status` | VARCHAR(50) |  |  |  |
| `invoice_number` | VARCHAR(100) |  |  |  |
| `is_chargeable` | BOOLEAN |  |  |  |
| `chargeable_reason` | TEXT |  |  |  |
| `ar_transaction_id` | INTEGER |  |  | ar_transactions.id |
| `billing_status` | VARCHAR(20) |  |  |  |
| `material_cost_actual` | FLOAT | NN | 0 |  |
| `service_contract_id` | INTEGER |  |  | erp_service_contracts.id |
| `is_locked` | BOOLEAN | NN | False |  |
| `locked_by_id` | INTEGER |  |  |  |
| `lock_reason` | VARCHAR(255) |  |  |  |
| `created_notification_sent` | BOOLEAN | NN | False |  |
| `closed_notification_sent` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_erp_service_requests_ar_transaction_id` (ar_transaction_id); `ix_erp_service_requests_assigned_service_person_id` (assigned_service_person_id); `ix_erp_service_requests_created_by_id` (created_by_id); `ix_erp_service_requests_legacy_sr_number` (legacy_sr_number) unique; `ix_erp_service_requests_project_id` (project_id); `ix_erp_service_requests_request_number` (request_number) unique; `ix_erp_service_requests_service_contract_id` (service_contract_id); `ix_erp_service_requests_service_type` (service_type)

## `erp_service_visits`

Model: `ServiceVisit`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `service_request_id` | INTEGER | NN |  | erp_service_requests.id |
| `engineer_id` | INTEGER | NN |  | users.id |
| `visit_date` | DATE | NN |  |  |
| `travel_start` | DATETIME |  |  |  |
| `arrive_at` | DATETIME |  |  |  |
| `depart_at` | DATETIME |  |  |  |
| `work_hours` | FLOAT | NN | 0.0 |  |
| `travel_hours` | FLOAT | NN | 0.0 |  |
| `km` | FLOAT | NN | 0.0 |  |
| `travel_cost` | FLOAT | NN | 0.0 |  |
| `stay_cost` | FLOAT | NN | 0.0 |  |
| `misc_cost` | FLOAT | NN | 0.0 |  |
| `work_done` | TEXT | NN |  |  |
| `customer_sign_name` | VARCHAR(255) |  |  |  |
| `customer_signed_at` | DATETIME |  |  |  |
| `customer_remarks` | TEXT |  |  |  |
| `report_attachment_id` | INTEGER |  |  | erp_service_request_attachments.id |
| `document_revision` | INTEGER | NN | 0 |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_erp_service_visits_engineer_id` (engineer_id); `ix_erp_service_visits_service_request_id` (service_request_id)

