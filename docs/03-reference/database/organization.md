# Database dictionary: organization

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


21 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `approval_delegations`

Model: `ApprovalDelegation`. While active (today within start..end), the delegate may decide any

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `delegator_id` | INTEGER | NN |  | users.id |
| `delegate_id` | INTEGER | NN |  | users.id |
| `start_date` | DATE | NN |  |  |
| `end_date` | DATE | NN |  |  |
| `module_key` | VARCHAR(40) |  |  |  |
| `workflow_key` | VARCHAR(80) |  |  |  |
| `reason` | VARCHAR(300) |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_approval_delegations_delegate_id` (delegate_id); `ix_approval_delegations_delegator_id` (delegator_id)

## `approval_request_steps`

Model: `ApprovalRequestStep`. One approver slot of one stage. `approver_id` is who the rule resolved

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_id` | INTEGER | NN |  | approval_requests.id |
| `sequence` | INTEGER | NN |  |  |
| `stage_name` | VARCHAR(120) | NN |  |  |
| `approval_mode` | VARCHAR(10) | NN | any |  |
| `approver_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | waiting |  |
| `escalated_to_ids` | JSON | NN | fn |  |
| `activated_at` | DATETIME |  |  |  |
| `due_at` | DATETIME |  |  |  |
| `escalated_at` | DATETIME |  |  |  |
| `escalate_after_hours` | INTEGER |  |  |  |
| `escalation_rule` | VARCHAR(30) |  |  |  |
| `escalation_config` | JSON | NN | fn |  |
| `decided_by_id` | INTEGER |  |  | users.id |
| `via` | VARCHAR(20) |  |  |  |
| `decided_at` | DATETIME |  |  |  |
| `comment` | TEXT |  |  |  |

Indexes: `ix_approval_request_steps_approver_id` (approver_id); `ix_approval_request_steps_decided_by_id` (decided_by_id); `ix_approval_request_steps_request_id` (request_id)

## `approval_requests`

Model: `ApprovalRequest`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `workflow_key` | VARCHAR(80) | NN |  |  |
| `module_key` | VARCHAR(40) | NN |  |  |
| `entity_type` | VARCHAR(60) | NN |  |  |
| `entity_id` | INTEGER | NN |  |  |
| `title` | VARCHAR(300) | NN |  |  |
| `reference` | VARCHAR(100) |  |  |  |
| `amount` | NUMERIC(18, 2) |  |  |  |
| `context` | JSON | NN | fn |  |
| `requester_id` | INTEGER |  |  | users.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `status` | VARCHAR(20) | NN | pending |  |
| `current_sequence` | INTEGER |  |  |  |
| `revision` | INTEGER | NN | 1 |  |
| `return_reason` | VARCHAR(30) |  |  |  |
| `submitted_at` | DATETIME | NN |  |  |
| `completed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_approval_requests_requester_id` (requester_id); `ix_approval_requests_status` (status); `ix_approval_requests_workflow_key` (workflow_key)

## `approval_workflow_stages`

Model: `ApprovalWorkflowStage`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `workflow_id` | INTEGER | NN |  | approval_workflows.id |
| `sequence` | INTEGER | NN |  |  |
| `name` | VARCHAR(120) | NN |  |  |
| `approver_rule` | VARCHAR(30) | NN |  |  |
| `rule_config` | JSON | NN | fn |  |
| `approval_mode` | VARCHAR(10) | NN | any |  |
| `conditions` | JSON | NN | fn |  |
| `skip_if_no_approver` | BOOLEAN | NN | False |  |
| `escalate_after_hours` | INTEGER |  |  |  |
| `escalation_rule` | VARCHAR(30) |  |  |  |
| `escalation_config` | JSON | NN | fn |  |

Indexes: `ix_approval_workflow_stages_workflow_id` (workflow_id)

## `approval_workflows`

Model: `ApprovalWorkflow`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `key` | VARCHAR(80) | NN U |  |  |
| `module_key` | VARCHAR(40) | NN |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `allow_self_approval` | BOOLEAN | NN | False |  |
| `distinct_approvers` | BOOLEAN | NN | False |  |
| `require_permission` | BOOLEAN | NN | True |  |
| `updated_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_approval_workflows_key` (key) unique

## `branch_addresses`

Model: `BranchAddress`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `branch_id` | INTEGER | NN |  | branches.id |
| `address_type` | VARCHAR(50) |  |  |  |
| `address_line1` | TEXT | NN |  |  |
| `address_line2` | TEXT |  |  |  |
| `landmark` | VARCHAR(150) |  |  |  |
| `country` | VARCHAR(100) |  |  |  |
| `state` | VARCHAR(100) |  |  |  |
| `city` | VARCHAR(100) |  |  |  |
| `district` | VARCHAR(100) |  |  |  |
| `pincode` | VARCHAR(10) |  |  |  |
| `is_primary` | BOOLEAN | NN | False |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `branch_documents`

Model: `BranchDocument`. A license, certificate, registration, or compliance record uploaded

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `branch_id` | INTEGER | NN |  | branches.id |
| `document_type` | VARCHAR(50) | NN |  |  |
| `document_name` | VARCHAR(200) | NN |  |  |
| `document_number` | VARCHAR(100) |  |  |  |
| `issue_date` | DATE |  |  |  |
| `expiry_date` | DATE |  |  |  |
| `issuing_authority` | VARCHAR(150) |  |  |  |
| `version` | VARCHAR(30) |  |  |  |
| `status` | VARCHAR(30) |  |  |  |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `confidentiality` | VARCHAR(30) |  |  |  |
| `tags` | JSON |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `branch_user_assignments`

Model: `BranchUserAssignment`. Assigns a user to a branch with a role/access level for that

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `branch_id` | INTEGER | NN |  | branches.id |
| `user_id` | INTEGER | NN |  | users.id |
| `employee_id` | VARCHAR(50) |  |  |  |
| `department_id` | INTEGER |  |  | departments.id |
| `designation` | VARCHAR(100) |  |  |  |
| `role` | VARCHAR(100) |  |  |  |
| `access_level` | VARCHAR(50) |  |  |  |
| `is_primary_branch` | BOOLEAN | NN | False |  |
| `additional_branch_access` | JSON |  |  |  |
| `effective_from` | DATE |  |  |  |
| `effective_to` | DATE |  |  |  |
| `status` | VARCHAR(30) | NN | active |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `branches`

Model: `Branch`. Branch = "Plant" in the UI. Column names stayed as `branch*`/`Branch`

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `company_id` | INTEGER |  |  | companies.id |
| `plant_type` | VARCHAR(100) |  |  |  |
| `status` | VARCHAR(30) | NN | active |  |
| `industry_function` | VARCHAR(100) |  |  |  |
| `description` | TEXT |  |  |  |
| `head_user_id` | INTEGER |  |  | users.id |
| `manager_user_id` | INTEGER |  |  | users.id |
| `established_date` | DATE |  |  |  |
| `active_from` | DATE |  |  |  |
| `default_warehouse_id` | INTEGER |  |  | store_locations.id |
| `default_cost_center_id` | INTEGER |  |  | cost_centers.id |
| `default_profit_center` | VARCHAR(100) |  |  |  |
| `default_profit_center_id` | INTEGER |  |  | profit_centers.id |
| `working_calendar` | VARCHAR(100) |  |  |  |
| `working_days` | VARCHAR(100) |  |  |  |
| `working_hours` | VARCHAR(100) |  |  |  |
| `timezone` | VARCHAR(60) |  |  |  |
| `currency` | VARCHAR(10) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `gstin` | VARCHAR(15) |  |  |  |
| `state_code` | VARCHAR(2) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `companies`

Model: `Company`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `legal_name` | VARCHAR(200) |  |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `short_name` | VARCHAR(100) |  |  |  |
| `company_type` | VARCHAR(50) |  |  |  |
| `industry` | VARCHAR(100) |  |  |  |
| `business_nature` | VARCHAR(100) |  |  |  |
| `website` | VARCHAR(200) |  |  |  |
| `description` | TEXT |  |  |  |
| `date_of_incorporation` | DATE |  |  |  |
| `country` | VARCHAR(100) |  |  |  |
| `currency` | VARCHAR(10) |  |  |  |
| `default_language` | VARCHAR(50) |  |  |  |
| `timezone` | VARCHAR(60) |  |  |  |
| `legal_entity_type` | VARCHAR(100) |  |  |  |
| `legal_status` | VARCHAR(50) |  |  |  |
| `cin` | VARCHAR(21) |  |  |  |
| `pan` | VARCHAR(10) |  |  |  |
| `tan` | VARCHAR(20) |  |  |  |
| `gstin` | VARCHAR(15) |  |  |  |
| `udyam_registration_no` | VARCHAR(50) |  |  |  |
| `iec` | VARCHAR(50) |  |  |  |
| `msme_registration_no` | VARCHAR(50) |  |  |  |
| `pf_registration_no` | VARCHAR(50) |  |  |  |
| `esic_registration_no` | VARCHAR(50) |  |  |  |
| `other_registration_type` | VARCHAR(100) |  |  |  |
| `other_registration_number` | VARCHAR(100) |  |  |  |
| `other_registration_date` | DATE |  |  |  |
| `issuing_authority` | VARCHAR(150) |  |  |  |
| `expiry_date` | DATE |  |  |  |
| `authorized_capital` | NUMERIC(18, 2) |  |  |  |
| `paid_up_capital` | NUMERIC(18, 2) |  |  |  |
| `legal_representative` | VARCHAR(150) |  |  |  |
| `gst_registration_type` | VARCHAR(50) |  |  |  |
| `tds_applicable` | BOOLEAN | NN | False |  |
| `tcs_applicable` | BOOLEAN | NN | False |  |
| `default_tax_region` | VARCHAR(100) |  |  |  |
| `tax_deductibility` | VARCHAR(100) |  |  |  |
| `tax_registration_status` | VARCHAR(50) |  |  |  |
| `tax_effective_date` | DATE |  |  |  |
| `logo_path` | VARCHAR(1000) |  |  |  |
| `logo_url` | VARCHAR(1000) |  |  |  |
| `primary_brand_color` | VARCHAR(20) |  |  |  |
| `secondary_brand_color` | VARCHAR(20) |  |  |  |
| `accent_color` | VARCHAR(20) |  |  |  |
| `company_header` | TEXT |  |  |  |
| `company_footer` | TEXT |  |  |  |
| `watermark` | VARCHAR(500) |  |  |  |
| `email_signature` | TEXT |  |  |  |
| `default_tax` | VARCHAR(100) |  |  |  |
| `default_plant_id` | INTEGER |  |  | branches.id |
| `default_warehouse_id` | INTEGER |  |  | store_locations.id |
| `default_cost_center` | VARCHAR(100) |  |  |  |
| `default_profit_center` | VARCHAR(100) |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_companies_code` (code) unique; `ix_companies_name` (name)

## `company_addresses`

Model: `CompanyAddress`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `company_id` | INTEGER | NN |  | companies.id |
| `address_type` | VARCHAR(50) |  |  |  |
| `address_line1` | TEXT | NN |  |  |
| `address_line2` | TEXT |  |  |  |
| `landmark` | VARCHAR(150) |  |  |  |
| `country` | VARCHAR(100) |  |  |  |
| `state` | VARCHAR(100) |  |  |  |
| `city` | VARCHAR(100) |  |  |  |
| `district` | VARCHAR(100) |  |  |  |
| `pincode` | VARCHAR(10) |  |  |  |
| `is_primary` | BOOLEAN | NN | False |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `company_contacts`

Model: `CompanyContact`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `company_id` | INTEGER | NN |  | companies.id |
| `contact_type` | VARCHAR(50) |  |  |  |
| `contact_person` | VARCHAR(150) | NN |  |  |
| `designation` | VARCHAR(100) |  |  |  |
| `department` | VARCHAR(100) |  |  |  |
| `mobile` | VARCHAR(20) |  |  |  |
| `phone` | VARCHAR(20) |  |  |  |
| `email` | VARCHAR(150) |  |  |  |
| `alternate_email` | VARCHAR(150) |  |  |  |
| `communication_preference` | VARCHAR(50) |  |  |  |
| `is_primary` | BOOLEAN | NN | False |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `company_documents`

Model: `CompanyDocument`. A license, certificate, registration, or compliance record uploaded

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `company_id` | INTEGER | NN |  | companies.id |
| `document_type` | VARCHAR(50) | NN |  |  |
| `document_name` | VARCHAR(200) | NN |  |  |
| `document_number` | VARCHAR(100) |  |  |  |
| `issue_date` | DATE |  |  |  |
| `expiry_date` | DATE |  |  |  |
| `issuing_authority` | VARCHAR(150) |  |  |  |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `description` | TEXT |  |  |  |
| `confidentiality` | VARCHAR(30) |  |  |  |
| `tags` | JSON |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `company_financial_years`

Model: `CompanyFinancialYear`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `company_id` | INTEGER | NN |  | companies.id |
| `name` | VARCHAR(50) | NN |  |  |
| `start_date` | DATE | NN |  |  |
| `end_date` | DATE | NN |  |  |
| `fiscal_year_code` | VARCHAR(30) |  |  |  |
| `status` | VARCHAR(30) | NN | open |  |
| `lock_date` | DATE |  |  |  |
| `period_closing_rule` | VARCHAR(150) |  |  |  |
| `number_series_reset` | BOOLEAN | NN | False |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `company_stamps`

Model: `CompanyStamp`. The company stamp image (2026-12-02), set in Organization › Info.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `company_id` | INTEGER | NN U |  | companies.id |
| `image_png` | BLOB | NN |  |  |
| `width_px` | INTEGER | NN |  |  |
| `height_px` | INTEGER | NN |  |  |
| `original_filename` | VARCHAR(255) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `uploaded_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_company_stamps_company_id` (company_id) unique

## `cost_centers`

Model: `CostCenter`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `cost_center_type` | VARCHAR(100) |  |  |  |
| `department_id` | INTEGER |  |  | departments.id |
| `head_user_id` | INTEGER |  |  | users.id |
| `parent_cost_center_id` | INTEGER |  |  | cost_centers.id |
| `effective_from` | DATE |  |  |  |
| `effective_to` | DATE |  |  |  |
| `status` | VARCHAR(30) | NN | active |  |
| `annual_budget` | FLOAT |  |  |  |
| `budget_period` | VARCHAR(7) |  |  |  |
| `gl_account_id` | INTEGER |  |  | gl_accounts.id |
| `profit_center_id` | INTEGER |  |  | profit_centers.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `departments`

Model: `Department`. Department master. Replaces the free-text `User.department` string as

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `name` | VARCHAR(150) | NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `head_user_id` | INTEGER |  |  | users.id |
| `secondary_head_user_id` | INTEGER |  |  | users.id |
| `additional_head_user_ids` | JSONB |  | fn |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `mobile_app_releases`

Model: `MobileAppRelease`. One published version of the private Android app (APK).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `version_name` | VARCHAR(50) | NN |  |  |
| `version_code` | INTEGER | NN |  |  |
| `notes` | TEXT |  |  |  |
| `required` | BOOLEAN | NN | False |  |
| `min_supported_version_code` | INTEGER |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `file_size` | BIGINT | NN |  |  |
| `sha256` | VARCHAR(64) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) | NN |  |  |
| `sharepoint_item_id` | VARCHAR(200) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `released_at` | DATETIME | NN | db: now() |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `uq_mobile_app_releases_version_code` (version_code) unique

## `organization_settings`

Model: `OrganizationSetting`. Key/value settings of the Organization admin (security policy etc.).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `key` | VARCHAR(80) | NN |  |  |
| `value` | JSON |  |  |  |
| `updated_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `partner_signatures`

Model: `PartnerSignature`. A Partner's signature image (owner, 2026-12-01), set in Organization › Info › Partners.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN U |  | users.id |
| `image_png` | BLOB | NN |  |  |
| `width_px` | INTEGER | NN |  |  |
| `height_px` | INTEGER | NN |  |  |
| `original_filename` | VARCHAR(255) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `uploaded_at` | DATETIME | NN |  |  |

Indexes: `ix_partner_signatures_user_id` (user_id) unique

## `profit_centers`

Model: `ProfitCenter`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `segment` | VARCHAR(20) | NN | corporate |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `parent_id` | INTEGER |  |  | profit_centers.id |
| `person_responsible_id` | INTEGER |  |  | users.id |
| `valid_from` | DATE |  |  |  |
| `valid_to` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | active |  |
| `is_default` | BOOLEAN | NN | False |  |
| `description` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_profit_centers_branch_id` (branch_id); `ix_profit_centers_code` (code) unique

