# Database dictionary: main

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


19 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `access_review_lines`

Model: `AccessReviewLine`. One role (or extra grant) one user holds, for their reviewer to keep or revoke.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `review_id` | INTEGER | NN |  | access_reviews.id |
| `reviewer_id` | INTEGER |  |  | users.id |
| `user_id` | INTEGER | NN |  | users.id |
| `kind` | VARCHAR(10) | NN |  |  |
| `role_id` | INTEGER |  |  | roles.id |
| `permission` | VARCHAR(120) |  |  |  |
| `label` | VARCHAR(200) | NN |  |  |
| `decision` | VARCHAR(10) |  |  |  |
| `comment` | TEXT |  |  |  |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |

Indexes: `ix_access_review_lines_review_id` (review_id); `ix_access_review_lines_reviewer_id` (reviewer_id)

## `access_reviews`

Model: `AccessReview`. One recertification campaign (e.g. "2026-Q4").

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `period` | VARCHAR(40) | NN |  |  |
| `status` | VARCHAR(20) | NN | open |  |
| `due_date` | DATE |  |  |  |
| `started_by_id` | INTEGER |  |  | users.id |
| `started_at` | DATETIME | NN | db: now() |  |
| `closed_at` | DATETIME |  |  |  |

## `access_validities`

Model: `AccessValidity`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `kind` | VARCHAR(10) | NN |  |  |
| `role_id` | INTEGER |  |  | roles.id |
| `permission` | VARCHAR(120) |  |  |  |
| `valid_from` | DATE |  |  |  |
| `valid_to` | DATE |  |  |  |
| `reason` | TEXT |  |  |  |
| `assigned_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_access_validities_user_id` (user_id); `ix_access_validities_valid_to` (valid_to)

## `audit_logs`

Model: `AuditLog`. Generic polymorphic audit trail, shared across ERP entities via `entity_type`/`entity_id`.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entity_type` | VARCHAR(100) | NN |  |  |
| `entity_id` | INTEGER |  |  |  |
| `action` | VARCHAR(50) | NN |  |  |
| `field_name` | VARCHAR(100) |  |  |  |
| `old_value` | TEXT |  |  |  |
| `new_value` | TEXT |  |  |  |
| `summary` | TEXT |  |  |  |
| `performed_by_id` | INTEGER |  |  |  |
| `performed_at` | DATETIME | NN | db: now() |  |
| `module_key` | VARCHAR(50) |  |  |  |
| `subtab_key` | VARCHAR(50) |  |  |  |
| `branch_id` | INTEGER |  |  |  |
| `department` | VARCHAR(100) |  |  |  |
| `status` | VARCHAR(30) |  |  |  |
| `result` | VARCHAR(30) |  |  |  |
| `reason` | TEXT |  |  |  |
| `attachment_url` | VARCHAR(1000) |  |  |  |
| `retention_date` | DATE |  |  |  |
| `ip_address` | VARCHAR(64) |  |  |  |
| `user_agent` | VARCHAR(255) |  |  |  |
| `session_id` | INTEGER |  |  |  |
| `api_source` | VARCHAR(30) |  |  |  |

Indexes: `ix_audit_logs_entity_type` (entity_type); `ix_audit_logs_module_key` (module_key)

## `feedback`

Model: `Feedback`. A free-text feedback/suggestion note submitted by a user from the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `message` | TEXT | NN |  |  |
| `is_read` | BOOLEAN | NN | False |  |
| `read_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_feedback_user_id` (user_id)

## `idempotency_records`

Model: `IdempotencyRecord`. One saving request per Idempotency-Key (app/middleware/idempotency.py).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_key` | VARCHAR(80) | NN |  |  |
| `idem_key` | VARCHAR(100) | NN |  |  |
| `method` | VARCHAR(10) | NN |  |  |
| `path` | VARCHAR(500) | NN |  |  |
| `state` | VARCHAR(20) | NN | in_progress |  |
| `response_status` | INTEGER |  |  |  |
| `response_type` | VARCHAR(150) |  |  |  |
| `response_body` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_idempotency_records_created_at` (created_at)

## `job_runs`

Model: `JobRun`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `job_id` | VARCHAR(80) | NN |  |  |
| `status` | VARCHAR(12) | NN | running |  |
| `started_at` | DATETIME | NN |  |  |
| `finished_at` | DATETIME |  |  |  |
| `duration_ms` | INTEGER |  |  |  |
| `rows` | INTEGER |  |  |  |
| `result_summary` | TEXT |  |  |  |
| `error` | TEXT |  |  |  |
| `triggered_by_id` | INTEGER |  |  |  |

Indexes: `ix_job_runs_job_id` (job_id)

## `managed_document_events`

Model: `ManagedDocumentEvent`. Portal-side actions on a ManagedDocument (generated, regenerated,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `document_id` | INTEGER | NN |  | managed_documents.id |
| `action` | VARCHAR(40) | NN |  |  |
| `sharepoint_version` | VARCHAR(20) |  |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `note` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_managed_document_events_document_id` (document_id)

## `managed_documents`

Model: `ManagedDocument`. A system-generated Word document that people may edit before it goes

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entity_type` | VARCHAR(50) | NN |  |  |
| `entity_id` | INTEGER | NN |  |  |
| `source_revision` | INTEGER | NN | 0 |  |
| `title` | VARCHAR(255) | NN |  |  |
| `docx_item_id` | VARCHAR(200) | NN |  |  |
| `docx_path` | VARCHAR(1000) | NN |  |  |
| `docx_web_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_managed_documents_entity` (entity_type, entity_id)

## `module_settings`

Model: `ModuleSetting`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `module_key` | VARCHAR(50) | NN |  |  |
| `key` | VARCHAR(100) | NN |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `value` | JSON |  |  |  |
| `updated_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_module_settings_module_key` (module_key); `uq_module_settings_global` (module_key, key) unique

## `modules`

Model: `Module`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `key` | VARCHAR(50) | NN U |  |  |
| `label` | VARCHAR(100) | NN |  |  |
| `icon` | VARCHAR(50) |  |  |  |
| `description` | VARCHAR(255) |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `notifications`

Model: `Notification`. An in-app notification for a specific user, generated as a side effect of

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `message` | TEXT | NN |  |  |
| `notification_type` | VARCHAR(50) | NN |  |  |
| `entity_type` | VARCHAR(100) |  |  |  |
| `entity_id` | INTEGER |  |  |  |
| `is_read` | BOOLEAN | NN | False |  |
| `read_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_notifications_user_id` (user_id)

## `permission_denials`

Model: `PermissionDenial`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER |  |  |  |
| `permission_key` | VARCHAR(160) |  |  |  |
| `method` | VARCHAR(10) | NN |  |  |
| `path` | VARCHAR(400) | NN |  |  |
| `detail` | TEXT |  |  |  |
| `repeat_count` | INTEGER | NN | 1 |  |
| `occurred_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_permission_denials_occurred_at` (occurred_at); `ix_permission_denials_permission_key` (permission_key); `ix_permission_denials_user_id` (user_id)

## `roles`

Model: `Role`. A named bundle of Permission Matrix grants ("Store Keeper",

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(120) | NN U |  |  |
| `description` | TEXT |  |  |  |
| `permissions` | JSON | NN | fn |  |
| `data_scopes` | JSON | NN | fn |  |
| `notification_events` | JSON | NN | fn |  |
| `assignee_rules` | JSON | NN | fn |  |
| `visibility_rules` | JSON | NN | fn |  |
| `is_system` | BOOLEAN | NN | False |  |
| `is_default` | BOOLEAN | NN | False |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `sod_mitigations`

Model: `SodMitigation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `rule_id` | VARCHAR(40) | NN |  |  |
| `reason` | TEXT | NN |  |  |
| `valid_to` | DATE |  |  |  |
| `mitigated_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sod_mitigations_user_id` (user_id)

## `system_error_logs`

Model: `SystemErrorLog`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `error_ref` | VARCHAR(36) | NN U |  |  |
| `occurred_at` | DATETIME | NN | db: now() |  |
| `method` | VARCHAR(10) |  |  |  |
| `path` | VARCHAR(400) |  |  |  |
| `query_string` | TEXT |  |  |  |
| `status_code` | INTEGER | NN | 500 |  |
| `exception_type` | VARCHAR(160) |  |  |  |
| `message` | TEXT |  |  |  |
| `traceback` | TEXT |  |  |  |
| `user_id` | INTEGER |  |  |  |
| `ip_address` | VARCHAR(64) |  |  |  |
| `user_agent` | VARCHAR(400) |  |  |  |

Indexes: `ix_system_error_logs_error_ref` (error_ref) unique; `ix_system_error_logs_occurred_at` (occurred_at); `ix_system_error_logs_path` (path); `ix_system_error_logs_user_id` (user_id)

## `user_documents`

Model: `UserDocument`. A document uploaded against a user (ID proof, offer letter, etc.),

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `hr_profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `checklist_key` | VARCHAR(30) |  |  |  |
| `verification_status` | VARCHAR(20) |  |  |  |
| `verified_by_id` | INTEGER |  |  | users.id |
| `verified_at` | DATETIME |  |  |  |
| `document_type` | VARCHAR(50) | NN |  |  |
| `document_name` | VARCHAR(200) | NN |  |  |
| `document_number` | VARCHAR(100) |  |  |  |
| `issue_date` | DATE |  |  |  |
| `expiry_date` | DATE |  |  |  |
| `issuing_authority` | VARCHAR(150) |  |  |  |
| `previous_company` | VARCHAR(200) |  |  |  |
| `period_from` | DATE |  |  |  |
| `period_to` | DATE |  |  |  |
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

Indexes: `ix_user_documents_hr_profile_id` (hr_profile_id)

## `user_sessions`

Model: `UserSession`. A refresh-token session, separate from the short-lived JWT access

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `token_hash` | VARCHAR(64) | NN U |  |  |
| `created_at` | DATETIME | NN | fn |  |
| `expires_at` | DATETIME | NN |  |  |
| `revoked_at` | DATETIME |  |  |  |
| `last_used_at` | DATETIME | NN | fn |  |
| `user_agent` | VARCHAR(255) |  |  |  |
| `ip_address` | VARCHAR(64) |  |  |  |
| `revoked_reason` | VARCHAR(30) |  |  |  |
| `app_lock_state` | VARCHAR(10) | NN | locked |  |
| `app_activity_at` | DATETIME |  |  |  |

Indexes: `ix_user_sessions_token_hash` (token_hash) unique; `ix_user_sessions_user_id` (user_id)

## `users`

Model: `User`. Portal user account. Authentication is Microsoft SSO only — see

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `email` | VARCHAR | NN U |  |  |
| `name` | VARCHAR | NN |  |  |
| `azure_id` | VARCHAR | U |  |  |
| `role` | VARCHAR | NN | user |  |
| `is_active` | BOOLEAN | NN | True |  |
| `designation` | VARCHAR |  |  |  |
| `department` | VARCHAR |  |  |  |
| `department_id` | INTEGER |  |  | departments.id |
| `phone` | VARCHAR |  |  |  |
| `office_location` | VARCHAR |  |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `assigned_apps` | JSON | NN | fn |  |
| `erp_permissions` | JSON | NN | fn |  |
| `is_azure_admin` | BOOLEAN | NN | False |  |
| `is_department_head` | BOOLEAN | NN | False |  |
| `is_project_head` | BOOLEAN | NN | False |  |
| `is_plant_head` | BOOLEAN | NN | False |  |
| `is_purchase_head` | BOOLEAN | NN | False |  |
| `is_director` | BOOLEAN | NN | False |  |
| `is_partner` | BOOLEAN | NN | False |  |
| `is_design_manager` | BOOLEAN | NN | False |  |
| `is_rnd_manager` | BOOLEAN | NN | False |  |
| `is_production_manager` | BOOLEAN | NN | False |  |
| `is_project_manager` | BOOLEAN | NN | False |  |
| `is_store_manager` | BOOLEAN | NN | False |  |
| `is_purchase_manager` | BOOLEAN | NN | False |  |
| `is_finance_manager` | BOOLEAN | NN | False |  |
| `hashed_password` | VARCHAR |  |  |  |
| `azure_display_name` | VARCHAR |  |  |  |
| `profile_photo_url` | VARCHAR |  |  |  |
| `must_change_password` | BOOLEAN | NN | False |  |
| `dismissed_announcements` | JSON | NN | fn |  |
| `encrypted_graph_refresh_token` | VARCHAR |  |  |  |
| `service_permissions` | JSON |  |  |  |
| `reporting_manager_id` | INTEGER |  |  | users.id |
| `date_of_joining` | DATE |  |  |  |
| `notifications_enabled` | BOOLEAN | NN | True |  |
| `granular_permissions` | JSON | NN | fn |  |
| `data_access_scopes` | JSON | NN | fn |  |
| `notification_overrides` | JSON | NN | fn |  |
| `last_login_at` | DATETIME |  |  |  |
| `app_password_hash` | VARCHAR(255) |  |  |  |
| `app_password_set_at` | DATETIME |  |  |  |
| `app_password_failed` | INTEGER | NN | 0 |  |
| `app_password_locked_until` | DATETIME |  |  |  |
| `app_temp_password_hash` | VARCHAR(255) |  |  |  |
| `app_temp_password_expires_at` | DATETIME |  |  |  |
| `app_temp_password_sent_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_users_department_id` (department_id); `ix_users_email` (email) unique

