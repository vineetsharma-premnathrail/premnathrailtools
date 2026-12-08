# Database dictionary: hr

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


40 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `hr_adms_requests`

Model: `HrAdmsRequest`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `received_at` | DATETIME | NN | db: now() |  |
| `serial_no` | VARCHAR(40) |  |  |  |
| `method` | VARCHAR(8) | NN |  |  |
| `endpoint` | VARCHAR(40) | NN |  |  |
| `table_name` | VARCHAR(30) |  |  |  |
| `query_string` | TEXT |  |  |  |
| `remote_ip` | VARCHAR(64) |  |  |  |
| `content_type` | VARCHAR(100) |  |  |  |
| `body` | TEXT |  |  |  |
| `body_bytes` | INTEGER | NN | 0 |  |
| `line_count` | INTEGER | NN | 0 |  |
| `reply` | TEXT |  |  |  |

Indexes: `ix_hr_adms_requests_received_at` (received_at); `ix_hr_adms_requests_serial_no` (serial_no); `ix_hr_adms_requests_table_name` (table_name)

## `hr_asset_assignments`

Model: `HrAssetAssignment`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `asset_id` | INTEGER | NN |  | hr_assets.id |
| `user_id` | INTEGER | NN |  | users.id |
| `issued_on` | DATE | NN |  |  |
| `issued_by_id` | INTEGER |  |  | users.id |
| `expected_return_on` | DATE |  |  |  |
| `condition_on_issue` | VARCHAR(20) |  |  |  |
| `returned_on` | DATE |  |  |  |
| `received_by_id` | INTEGER |  |  | users.id |
| `condition_on_return` | VARCHAR(20) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_asset_assignments_asset_id` (asset_id); `ix_hr_asset_assignments_user_id` (user_id)

## `hr_assets`

Model: `HrAsset`. Company asset issued to employees (laptops, SIMs, ID cards...).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `asset_code` | VARCHAR(50) | NN U |  |  |
| `name` | VARCHAR(200) | NN |  |  |
| `category` | VARCHAR(20) | NN |  |  |
| `make` | VARCHAR(100) |  |  |  |
| `model` | VARCHAR(100) |  |  |  |
| `serial_number` | VARCHAR(100) |  |  |  |
| `purchase_date` | DATE |  |  |  |
| `purchase_cost` | NUMERIC(12, 2) |  |  |  |
| `vendor_name` | VARCHAR(200) |  |  |  |
| `invoice_no` | VARCHAR(100) |  |  |  |
| `warranty_until` | DATE |  |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `status` | VARCHAR(20) | NN | in_stock |  |
| `condition` | VARCHAR(20) |  |  |  |
| `current_holder_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_assets_asset_code` (asset_code) unique; `ix_hr_assets_branch_id` (branch_id); `ix_hr_assets_category` (category); `ix_hr_assets_current_holder_id` (current_holder_id); `ix_hr_assets_serial_number` (serial_number); `ix_hr_assets_status` (status)

## `hr_attendance`

Model: `HrAttendance`. One row per user per day.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `attendance_date` | DATE | NN |  |  |
| `status` | VARCHAR(20) | NN |  |  |
| `check_in` | DATETIME |  |  |  |
| `check_out` | DATETIME |  |  |  |
| `shift_id` | INTEGER |  |  | hr_shifts.id |
| `source` | VARCHAR(20) | NN | manual |  |
| `remarks` | TEXT |  |  |  |
| `marked_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_attendance_attendance_date` (attendance_date); `ix_hr_attendance_profile_id` (profile_id); `ix_hr_attendance_status` (status); `ix_hr_attendance_user_id` (user_id)

## `hr_attendance_periods`

Model: `HrAttendancePeriod`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `year` | INTEGER | NN |  |  |
| `month` | INTEGER | NN |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `status` | VARCHAR(10) | NN | open |  |
| `locked_by_id` | INTEGER |  |  | users.id |
| `locked_at` | DATETIME |  |  |  |
| `unlocked_by_id` | INTEGER |  |  | users.id |
| `unlocked_at` | DATETIME |  |  |  |
| `unlock_reason` | TEXT |  |  |  |
| `history` | JSON |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_attendance_periods_branch_id` (branch_id); `ix_hr_attendance_periods_year` (year)

## `hr_attendance_regularizations`

Model: `HrAttendanceRegularization`. AR-YYYY-NNNN — employee's request to correct a day's attendance.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_no` | VARCHAR(30) | NN U |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `attendance_date` | DATE | NN |  |  |
| `requested_status` | VARCHAR(20) | NN |  |  |
| `check_in` | DATETIME |  |  |  |
| `check_out` | DATETIME |  |  |  |
| `reason` | TEXT |  |  |  |
| `entered_by_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | pending |  |
| `approver_id` | INTEGER |  |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_attendance_regularizations_approver_id` (approver_id); `ix_hr_attendance_regularizations_profile_id` (profile_id); `ix_hr_attendance_regularizations_request_no` (request_no) unique; `ix_hr_attendance_regularizations_status` (status); `ix_hr_attendance_regularizations_user_id` (user_id)

## `hr_biometric_codes`

Model: `HrBiometricCode`. Attendance ID: the User ID / PIN a person has on one machine (owner, 2026-12-08).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `profile_id` | INTEGER | NN |  | hr_employee_profiles.id |
| `device_id` | INTEGER | NN |  | hr_biometric_devices.id |
| `code` | VARCHAR(20) | NN |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_biometric_codes_device_id` (device_id); `ix_hr_biometric_codes_profile_id` (profile_id)

## `hr_biometric_devices`

Model: `HrBiometricDevice`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `serial_no` | VARCHAR(40) | NN U |  |  |
| `name` | VARCHAR(100) |  |  |  |
| `direction` | VARCHAR(10) | NN | both |  |
| `is_active` | BOOLEAN | NN | True |  |
| `first_seen_at` | DATETIME |  |  |  |
| `last_seen_at` | DATETIME |  |  |  |
| `last_ip` | VARCHAR(64) |  |  |  |
| `last_info` | TEXT |  |  |  |
| `last_attlog_stamp` | VARCHAR(40) |  |  |  |
| `approved_at` | DATETIME |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `test_cmd_id` | INTEGER |  |  |  |
| `test_requested_at` | DATETIME |  |  |  |
| `test_sent_at` | DATETIME |  |  |  |
| `test_answered_at` | DATETIME |  |  |  |
| `test_reply` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_biometric_devices_serial_no` (serial_no) unique

## `hr_checklist_items`

Model: `HrChecklistItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `event_id` | INTEGER | NN |  | hr_lifecycle_events.id |
| `template_id` | INTEGER |  |  | hr_checklist_templates.id |
| `category` | VARCHAR(20) | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `owner_user_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | pending |  |
| `done_by_id` | INTEGER |  |  | users.id |
| `done_at` | DATETIME |  |  |  |
| `remarks` | TEXT |  |  |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_checklist_items_event_id` (event_id); `ix_hr_checklist_items_owner_user_id` (owner_user_id); `ix_hr_checklist_items_status` (status)

## `hr_checklist_templates`

Model: `HrChecklistTemplate`. Default checklist line copied into every new lifecycle event of the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `event_type` | VARCHAR(20) | NN |  |  |
| `category` | VARCHAR(20) | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `default_owner_user_id` | INTEGER |  |  | users.id |
| `sort_order` | INTEGER | NN | 0 |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_checklist_templates_event_type` (event_type)

## `hr_designations`

Model: `HrDesignation`. Job title master. Its `name` is mirrored onto User.designation by

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `name` | VARCHAR(150) | NN U |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `department_id` | INTEGER |  |  | departments.id |
| `grade_id` | INTEGER |  |  | hr_grades.id |
| `description` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_designations_code` (code) unique; `ix_hr_designations_department_id` (department_id); `ix_hr_designations_grade_id` (grade_id)

## `hr_employee_assignments`

Model: `HrEmployeeAssignment`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `valid_from` | DATE | NN |  |  |
| `valid_to` | DATE |  |  |  |
| `department_id` | INTEGER |  |  | departments.id |
| `designation_id` | INTEGER |  |  | hr_designations.id |
| `grade_id` | INTEGER |  |  | hr_grades.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `reporting_manager_id` | INTEGER |  |  | users.id |
| `employment_type` | VARCHAR(20) |  |  |  |
| `source` | VARCHAR(20) | NN | manual |  |
| `source_event_id` | INTEGER |  |  | hr_lifecycle_events.id |
| `reason` | TEXT |  |  |  |
| `applied_at` | DATETIME |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_employee_assignments_branch_id` (branch_id); `ix_hr_employee_assignments_user_id` (user_id); `ix_hr_employee_assignments_valid_from` (valid_from); `ix_hr_employee_assignments_valid_to` (valid_to)

## `hr_employee_profiles`

Model: `HrEmployeeProfile`. HR-owned workforce record: one per portal user, plus people with no

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lock_version` | INTEGER | NN | 1 |  |
| `lock_changed_by_id` | INTEGER |  |  |  |
| `user_id` | INTEGER | U |  | users.id |
| `employee_code` | VARCHAR(30) | U |  |  |
| `biometric_code` | VARCHAR(20) | U |  |  |
| `worker_type` | VARCHAR(20) | NN | office |  |
| `worker_type_other` | VARCHAR(100) |  |  |  |
| `full_name` | VARCHAR(150) |  |  |  |
| `first_name` | VARCHAR(60) |  |  |  |
| `middle_name` | VARCHAR(60) |  |  |  |
| `last_name` | VARCHAR(60) |  |  |  |
| `date_of_joining` | DATE |  |  |  |
| `reporting_manager_id` | INTEGER |  |  | users.id |
| `reporting_profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `work_site_id` | INTEGER |  |  | hr_work_sites.id |
| `contractor_name` | VARCHAR(150) |  |  |  |
| `contractor_worker_id` | VARCHAR(50) |  |  |  |
| `contractor_contact_person` | VARCHAR(150) |  |  |  |
| `contractor_contact_phone` | VARCHAR(30) |  |  |  |
| `contractor_agreement_ref` | VARCHAR(100) |  |  |  |
| `contractor_verification` | VARCHAR(20) |  |  |  |
| `contract_start_date` | DATE |  |  |  |
| `contract_end_date` | DATE |  |  |  |
| `portal_access` | BOOLEAN | NN | False |  |
| `work_email` | VARCHAR(255) |  |  |  |
| `portal_role_id` | INTEGER |  |  | roles.id |
| `attendance_policy` | VARCHAR(20) |  |  |  |
| `weekly_off` | VARCHAR(30) |  |  |  |
| `ot_eligible` | BOOLEAN |  |  |  |
| `medical_clearance_status` | VARCHAR(20) |  |  |  |
| `medical_fitness_date` | DATE |  |  |  |
| `safety_induction_status` | VARCHAR(20) |  |  |  |
| `safety_induction_date` | DATE |  |  |  |
| `exit_clearance_done` | BOOLEAN | NN | False |  |
| `is_draft` | BOOLEAN | NN | False |  |
| `department_id` | INTEGER |  |  | departments.id |
| `designation_id` | INTEGER |  |  | hr_designations.id |
| `grade_id` | INTEGER |  |  | hr_grades.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `shift_id` | INTEGER |  |  | hr_shifts.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `employment_type` | VARCHAR(20) |  |  |  |
| `employment_status` | VARCHAR(20) | NN | active |  |
| `probation_status` | VARCHAR(20) | NN | not_applicable |  |
| `probation_end_date` | DATE |  |  |  |
| `confirmation_date` | DATE |  |  |  |
| `date_of_exit` | DATE |  |  |  |
| `exit_reason` | TEXT |  |  |  |
| `gender` | VARCHAR(20) |  |  |  |
| `gender_other` | VARCHAR(50) |  |  |  |
| `date_of_birth` | DATE |  |  |  |
| `father_name` | VARCHAR(150) |  |  |  |
| `blood_group` | VARCHAR(10) |  |  |  |
| `marital_status` | VARCHAR(20) |  |  |  |
| `marital_status_other` | VARCHAR(50) |  |  |  |
| `personal_email` | VARCHAR(255) |  |  |  |
| `personal_phone` | VARCHAR(30) |  |  |  |
| `emergency_contact_name` | VARCHAR(150) |  |  |  |
| `emergency_contact_phone` | VARCHAR(30) |  |  |  |
| `emergency_contact_relation` | VARCHAR(50) |  |  |  |
| `current_address` | TEXT |  |  |  |
| `permanent_address` | TEXT |  |  |  |
| `pan_number` | VARCHAR(20) |  |  |  |
| `aadhaar_number` | VARCHAR(12) |  |  |  |
| `aadhaar_last4` | VARCHAR(4) |  |  |  |
| `uan_number` | VARCHAR(20) |  |  |  |
| `esic_number` | VARCHAR(20) |  |  |  |
| `pf_applicable` | BOOLEAN |  |  |  |
| `esic_applicable` | BOOLEAN |  |  |  |
| `family_members` | JSON |  |  |  |
| `work_location` | VARCHAR(150) |  |  |  |
| `org_fields_locked` | BOOLEAN | NN | True |  |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `updated_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_employee_profiles_biometric_code` (biometric_code) unique; `ix_hr_employee_profiles_branch_id` (branch_id); `ix_hr_employee_profiles_cost_center_id` (cost_center_id); `ix_hr_employee_profiles_department_id` (department_id); `ix_hr_employee_profiles_designation_id` (designation_id); `ix_hr_employee_profiles_employee_code` (employee_code) unique; `ix_hr_employee_profiles_employment_status` (employment_status); `ix_hr_employee_profiles_grade_id` (grade_id); `ix_hr_employee_profiles_reporting_manager_id` (reporting_manager_id); `ix_hr_employee_profiles_reporting_profile_id` (reporting_profile_id); `ix_hr_employee_profiles_shift_id` (shift_id); `ix_hr_employee_profiles_user_id` (user_id) unique; `ix_hr_employee_profiles_work_email` (work_email); `ix_hr_employee_profiles_work_site_id` (work_site_id); `ix_hr_employee_profiles_worker_type` (worker_type)

## `hr_expense_claim_items`

Model: `HrExpenseClaimItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `claim_id` | INTEGER | NN |  | hr_expense_claims.id |
| `expense_date` | DATE | NN |  |  |
| `category` | VARCHAR(20) | NN |  |  |
| `description` | TEXT |  |  |  |
| `amount` | NUMERIC(12, 2) | NN |  |  |
| `receipt_url` | VARCHAR(1000) |  |  |  |
| `receipt_path` | VARCHAR(1000) |  |  |  |
| `receipt_filename` | VARCHAR(255) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_expense_claim_items_claim_id` (claim_id)

## `hr_expense_claims`

Model: `HrExpenseClaim`. EXP-YYYY-NNNN reimbursement claim. The reimbursement itself is paid

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `claim_no` | VARCHAR(30) | NN U |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `travel_request_id` | INTEGER |  |  | hr_travel_requests.id |
| `title` | VARCHAR(255) | NN |  |  |
| `claim_date` | DATE | NN |  |  |
| `total_amount` | NUMERIC(12, 2) | NN | 0 |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `approver_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_remarks` | TEXT |  |  |  |
| `paid_on` | DATE |  |  |  |
| `payment_reference` | VARCHAR(100) |  |  |  |
| `paid_by_id` | INTEGER |  |  | users.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `posted_je_id` | INTEGER |  |  | journal_entries.id |
| `payment_voucher_id` | INTEGER |  |  | payment_transactions.id |
| `posting_error` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_expense_claims_approver_id` (approver_id); `ix_hr_expense_claims_claim_no` (claim_no) unique; `ix_hr_expense_claims_status` (status); `ix_hr_expense_claims_travel_request_id` (travel_request_id); `ix_hr_expense_claims_user_id` (user_id)

## `hr_grades`

Model: `HrGrade`. Employee grade/band (e.g. M1, E2). `level` orders grades for display

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(100) | NN |  |  |
| `level` | INTEGER | NN | 0 |  |
| `description` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_grades_code` (code) unique

## `hr_holidays`

Model: `HrHoliday`. Holiday calendar entry. `branch_id` NULL means it applies at every plant.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `holiday_date` | DATE | NN |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `holiday_type` | VARCHAR(20) | NN | national |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `year` | INTEGER | NN |  |  |
| `description` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_holidays_branch_id` (branch_id); `ix_hr_holidays_holiday_date` (holiday_date); `ix_hr_holidays_year` (year)

## `hr_leave_balances`

Model: `HrLeaveBalance`. Per user / leave type / calendar year. available = opening + allotted

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `leave_type_id` | INTEGER | NN |  | hr_leave_types.id |
| `year` | INTEGER | NN |  |  |
| `opening` | NUMERIC(5, 1) | NN | 0 |  |
| `allotted` | NUMERIC(5, 1) | NN | 0 |  |
| `adjusted` | NUMERIC(5, 1) | NN | 0 |  |
| `used` | NUMERIC(5, 1) | NN | 0 |  |
| `updated_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_leave_balances_leave_type_id` (leave_type_id); `ix_hr_leave_balances_profile_id` (profile_id); `ix_hr_leave_balances_user_id` (user_id); `ix_hr_leave_balances_year` (year)

## `hr_leave_requests`

Model: `HrLeaveRequest`. LV-YYYY-NNNN. approver_id is captured at submission from the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_no` | VARCHAR(30) | NN U |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `leave_type_id` | INTEGER | NN |  | hr_leave_types.id |
| `from_date` | DATE | NN |  |  |
| `to_date` | DATE | NN |  |  |
| `from_session` | VARCHAR(20) | NN | full |  |
| `to_session` | VARCHAR(20) | NN | full |  |
| `days` | NUMERIC(5, 1) | NN |  |  |
| `reason` | TEXT |  |  |  |
| `contact_during_leave` | VARCHAR(255) |  |  |  |
| `attachment_url` | VARCHAR(1000) |  |  |  |
| `attachment_path` | VARCHAR(1000) |  |  |  |
| `entered_by_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | pending |  |
| `approver_id` | INTEGER |  |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_remarks` | TEXT |  |  |  |
| `cancelled_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_leave_requests_approver_id` (approver_id); `ix_hr_leave_requests_from_date` (from_date); `ix_hr_leave_requests_leave_type_id` (leave_type_id); `ix_hr_leave_requests_profile_id` (profile_id); `ix_hr_leave_requests_request_no` (request_no) unique; `ix_hr_leave_requests_status` (status); `ix_hr_leave_requests_user_id` (user_id)

## `hr_leave_types`

Model: `HrLeaveType`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(20) | NN U |  |  |
| `name` | VARCHAR(100) | NN |  |  |
| `annual_quota` | NUMERIC(5, 1) | NN | 0 |  |
| `is_paid` | BOOLEAN | NN | True |  |
| `carry_forward` | BOOLEAN | NN | False |  |
| `max_carry_forward` | NUMERIC(5, 1) | NN | 0 |  |
| `allow_half_day` | BOOLEAN | NN | True |  |
| `requires_document_after_days` | INTEGER |  |  |  |
| `gender_restriction` | VARCHAR(10) |  |  |  |
| `max_consecutive_days` | INTEGER |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_leave_types_code` (code) unique

## `hr_lifecycle_events`

Model: `HrLifecycleEvent`. Joiner / mover / leaver event (LC-YYYY-NNNN). The person is the HR

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `event_no` | VARCHAR(30) | NN U |  |  |
| `event_type` | VARCHAR(20) | NN |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `candidate_name` | VARCHAR(150) |  |  |  |
| `candidate_email` | VARCHAR(255) |  |  |  |
| `worker_type` | VARCHAR(20) |  |  |  |
| `status` | VARCHAR(20) | NN | in_progress |  |
| `effective_date` | DATE |  |  |  |
| `from_department_id` | INTEGER |  |  | departments.id |
| `to_department_id` | INTEGER |  |  | departments.id |
| `from_branch_id` | INTEGER |  |  | branches.id |
| `to_branch_id` | INTEGER |  |  | branches.id |
| `from_designation_id` | INTEGER |  |  | hr_designations.id |
| `to_designation_id` | INTEGER |  |  | hr_designations.id |
| `from_grade_id` | INTEGER |  |  | hr_grades.id |
| `to_grade_id` | INTEGER |  |  | hr_grades.id |
| `from_manager_id` | INTEGER |  |  | users.id |
| `to_manager_id` | INTEGER |  |  | users.id |
| `resignation_date` | DATE |  |  |  |
| `last_working_day` | DATE |  |  |  |
| `exit_type` | VARCHAR(20) |  |  |  |
| `exit_reason` | TEXT |  |  |  |
| `notice_period_days` | INTEGER |  |  |  |
| `handover_to_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `completion_summary` | JSON |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `completed_by_id` | INTEGER |  |  | users.id |
| `completed_at` | DATETIME |  |  |  |
| `cancelled_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_lifecycle_events_event_no` (event_no) unique; `ix_hr_lifecycle_events_event_type` (event_type); `ix_hr_lifecycle_events_profile_id` (profile_id); `ix_hr_lifecycle_events_status` (status); `ix_hr_lifecycle_events_user_id` (user_id)

## `hr_org_changes`

Model: `HrOrgChange`. Append-only business log; never updated or deleted by the app.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | BIGINT | PK NN |  |  |
| `occurred_at` | DATETIME | NN | db: now() |  |
| `change_type` | VARCHAR(30) | NN |  |  |
| `subject_profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `subject_user_id` | INTEGER |  |  | users.id |
| `position_id` | INTEGER |  |  | hr_positions.id |
| `request_id` | INTEGER |  |  | hr_reporting_changes.id |
| `old_value` | JSON |  |  |  |
| `new_value` | JSON |  |  |  |
| `summary` | TEXT | NN |  |  |
| `source` | VARCHAR(30) |  |  |  |
| `actor_id` | INTEGER |  |  | users.id |

Indexes: `ix_hr_org_changes_change_type` (change_type); `ix_hr_org_changes_occurred_at` (occurred_at); `ix_hr_org_changes_position_id` (position_id); `ix_hr_org_changes_request_id` (request_id); `ix_hr_org_changes_subject_occurred` (subject_profile_id, occurred_at); `ix_hr_org_changes_subject_profile_id` (subject_profile_id); `ix_hr_org_changes_subject_user_id` (subject_user_id)

## `hr_org_snapshots`

Model: `HrOrgSnapshot`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `kind` | VARCHAR(10) | NN | manual |  |
| `period` | VARCHAR(7) |  |  |  |
| `title` | VARCHAR(150) | NN |  |  |
| `as_of_date` | DATE | NN |  |  |
| `taken_at` | DATETIME | NN | db: now() |  |
| `schema_version` | INTEGER | NN | 1 |  |
| `payload` | JSON | NN |  |  |
| `node_count` | INTEGER | NN | 0 |  |
| `position_count` | INTEGER | NN | 0 |  |
| `vacant_count` | INTEGER | NN | 0 |  |
| `department_count` | INTEGER | NN | 0 |  |
| `level_count` | INTEGER | NN | 0 |  |
| `notes` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_org_snapshots_taken_at` (taken_at); `uq_hr_org_snapshot_auto_period` (period) unique

## `hr_overtime`

Model: `HrOvertime`. OT-YYYY-NNNN.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_no` | VARCHAR(30) | NN U |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `work_date` | DATE | NN |  |  |
| `computed_minutes` | INTEGER | NN |  |  |
| `claimed_minutes` | INTEGER | NN |  |  |
| `approved_minutes` | INTEGER |  |  |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `source` | VARCHAR(20) | NN | self |  |
| `reason` | TEXT |  |  |  |
| `approver_id` | INTEGER |  |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_overtime_approver_id` (approver_id); `ix_hr_overtime_profile_id` (profile_id); `ix_hr_overtime_request_no` (request_no) unique; `ix_hr_overtime_status` (status); `ix_hr_overtime_user_id` (user_id); `ix_hr_overtime_work_date` (work_date)

## `hr_position_assignments`

Model: `HrPositionAssignment`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `position_id` | INTEGER | NN |  | hr_positions.id |
| `profile_id` | INTEGER | NN |  | hr_employee_profiles.id |
| `valid_from` | DATE | NN |  |  |
| `valid_to` | DATE |  |  |  |
| `is_primary` | BOOLEAN | NN | True |  |
| `source` | VARCHAR(20) | NN | manual |  |
| `reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_position_assignments_position_id` (position_id); `ix_hr_position_assignments_position_valid_to` (position_id, valid_to); `ix_hr_position_assignments_profile_id` (profile_id); `uq_hr_position_assignment_open_primary` (profile_id) unique

## `hr_positions`

Model: `HrPosition`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `title` | VARCHAR(150) | NN |  |  |
| `designation_id` | INTEGER |  |  | hr_designations.id |
| `department_id` | INTEGER |  |  | departments.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `grade_id` | INTEGER |  |  | hr_grades.id |
| `reports_to_position_id` | INTEGER |  |  | hr_positions.id |
| `headcount` | INTEGER | NN | 1 |  |
| `status` | VARCHAR(20) | NN | active |  |
| `sort_order` | INTEGER | NN | 0 |  |
| `notes` | TEXT |  |  |  |
| `lock_version` | INTEGER | NN | 1 |  |
| `lock_changed_by_id` | INTEGER |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `updated_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_positions_branch_id` (branch_id); `ix_hr_positions_code` (code) unique; `ix_hr_positions_department_id` (department_id); `ix_hr_positions_designation_id` (designation_id); `ix_hr_positions_reports_to_position_id` (reports_to_position_id); `ix_hr_positions_status` (status)

## `hr_punches`

Model: `HrPunch`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `punched_at` | DATETIME | NN |  |  |
| `direction` | VARCHAR(5) |  |  |  |
| `device_id` | VARCHAR(50) |  |  |  |
| `source` | VARCHAR(20) | NN | biometric |  |
| `import_batch` | VARCHAR(40) |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `status` | VARCHAR(20) | NN | verified |  |
| `latitude` | NUMERIC(10, 7) |  |  |  |
| `longitude` | NUMERIC(10, 7) |  |  |  |
| `accuracy_m` | NUMERIC(8, 1) |  |  |  |
| `location_id` | INTEGER |  |  | hr_work_sites.id |
| `distance_m` | INTEGER |  |  |  |
| `reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_punches_import_batch` (import_batch); `ix_hr_punches_location_id` (location_id); `ix_hr_punches_profile_id` (profile_id); `ix_hr_punches_punched_at` (punched_at); `ix_hr_punches_status` (status); `ix_hr_punches_user_id` (user_id)

## `hr_reporting_changes`

Model: `HrReportingChange`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `change_no` | VARCHAR(30) | NN U |  |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `subject_profile_id` | INTEGER | NN |  | hr_employee_profiles.id |
| `subject_user_id` | INTEGER |  |  | users.id |
| `from_manager_user_id` | INTEGER |  |  | users.id |
| `from_supervisor_profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `to_manager_user_id` | INTEGER |  |  | users.id |
| `to_supervisor_profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `move_position` | BOOLEAN | NN | True |  |
| `from_reports_to_position_id` | INTEGER |  |  | hr_positions.id |
| `to_reports_to_position_id` | INTEGER |  |  | hr_positions.id |
| `reason` | TEXT | NN |  |  |
| `source` | VARCHAR(20) |  |  |  |
| `requested_by_id` | INTEGER | NN |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `applied_at` | DATETIME |  |  |  |
| `failure_note` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_reporting_changes_change_no` (change_no) unique; `ix_hr_reporting_changes_requested_by_id` (requested_by_id); `ix_hr_reporting_changes_status` (status); `ix_hr_reporting_changes_subject_profile_id` (subject_profile_id); `ix_hr_reporting_changes_subject_user_id` (subject_user_id); `uq_hr_reporting_change_one_pending` (subject_profile_id) unique

## `hr_safety_actions`

Model: `HrSafetyAction`. A corrective / preventive action (CAPA) from the investigation.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `incident_id` | INTEGER | NN |  | hr_safety_incidents.id |
| `action_type` | VARCHAR(15) | NN | corrective |  |
| `description` | TEXT | NN |  |  |
| `owner_id` | INTEGER | NN |  | users.id |
| `due_date` | DATE | NN |  |  |
| `status` | VARCHAR(15) | NN | open |  |
| `completion_remarks` | TEXT |  |  |  |
| `completed_on` | DATE |  |  |  |
| `completed_by_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_safety_actions_incident_id` (incident_id); `ix_hr_safety_actions_owner_id` (owner_id); `ix_hr_safety_actions_status` (status)

## `hr_safety_attachments`

Model: `HrSafetyAttachment`. Photos, medical reports, witness statements — stored in SharePoint,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `incident_id` | INTEGER | NN |  | hr_safety_incidents.id |
| `filename` | VARCHAR(255) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) | NN |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `size_bytes` | INTEGER |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_safety_attachments_incident_id` (incident_id)

## `hr_safety_incident_persons`

Model: `HrSafetyIncidentPerson`. A person injured / involved: an employee (user link) or an outsider

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `incident_id` | INTEGER | NN |  | hr_safety_incidents.id |
| `person_type` | VARCHAR(20) | NN | employee |  |
| `user_id` | INTEGER |  |  | users.id |
| `external_name` | VARCHAR(150) |  |  |  |
| `external_company` | VARCHAR(150) |  |  |  |
| `age` | INTEGER |  |  |  |
| `occupation` | VARCHAR(120) |  |  |  |
| `outcome` | VARCHAR(25) | NN | no_injury |  |
| `injury_nature` | VARCHAR(200) |  |  |  |
| `body_part` | VARCHAR(120) |  |  |  |
| `treatment` | TEXT |  |  |  |
| `lost_days` | INTEGER | NN | 0 |  |
| `return_to_work_date` | DATE |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_safety_incident_persons_incident_id` (incident_id); `ix_hr_safety_incident_persons_user_id` (user_id)

## `hr_safety_incidents`

Model: `HrSafetyIncident`. INC-<FY>-NNNN.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `incident_no` | VARCHAR(30) | NN U |  |  |
| `title` | VARCHAR(200) | NN |  |  |
| `incident_type` | VARCHAR(30) | NN |  |  |
| `severity` | VARCHAR(10) | NN |  |  |
| `status` | VARCHAR(25) | NN | reported |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `department_id` | INTEGER |  |  | departments.id |
| `location_text` | VARCHAR(200) |  |  |  |
| `occurred_at` | DATETIME | NN |  |  |
| `reported_at` | DATETIME | NN |  |  |
| `reported_by_id` | INTEGER |  |  | users.id |
| `description` | TEXT | NN |  |  |
| `immediate_action` | TEXT |  |  |  |
| `asset_id` | INTEGER |  |  | maintenance_assets.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `witnesses` | JSON |  |  |  |
| `investigation_lead_id` | INTEGER |  |  | users.id |
| `investigation_started_at` | DATETIME |  |  |  |
| `root_cause` | TEXT |  |  |  |
| `root_cause_category` | VARCHAR(30) |  |  |  |
| `contributing_factors` | TEXT |  |  |  |
| `investigation_completed_at` | DATETIME |  |  |  |
| `no_action_reason` | TEXT |  |  |  |
| `reportable_manual` | BOOLEAN | NN | False |  |
| `form18_submitted_on` | DATE |  |  |  |
| `authority_ref` | VARCHAR(100) |  |  |  |
| `document_revision` | INTEGER | NN | 0 |  |
| `closure_remarks` | TEXT |  |  |  |
| `closure_submitted_by_id` | INTEGER |  |  | users.id |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_safety_incidents_branch_id` (branch_id); `ix_hr_safety_incidents_department_id` (department_id); `ix_hr_safety_incidents_incident_no` (incident_no) unique; `ix_hr_safety_incidents_incident_type` (incident_type); `ix_hr_safety_incidents_investigation_lead_id` (investigation_lead_id); `ix_hr_safety_incidents_occurred_at` (occurred_at); `ix_hr_safety_incidents_reported_by_id` (reported_by_id); `ix_hr_safety_incidents_severity` (severity); `ix_hr_safety_incidents_status` (status)

## `hr_shift_patterns`

Model: `HrShiftPattern`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(150) | NN |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `cycle_days` | INTEGER | NN |  |  |
| `pattern` | JSON | NN |  |  |
| `description` | TEXT |  |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_shift_patterns_branch_id` (branch_id); `ix_hr_shift_patterns_code` (code) unique

## `hr_shift_roster`

Model: `HrShiftRoster`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `user_id` | INTEGER |  |  | users.id |
| `profile_id` | INTEGER |  |  | hr_employee_profiles.id |
| `roster_date` | DATE | NN |  |  |
| `shift_id` | INTEGER |  |  | hr_shifts.id |
| `is_weekly_off` | BOOLEAN | NN | False |  |
| `source` | VARCHAR(20) | NN | manual |  |
| `pattern_id` | INTEGER |  |  | hr_shift_patterns.id |
| `remarks` | VARCHAR(255) |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_shift_roster_profile_id` (profile_id); `ix_hr_shift_roster_roster_date` (roster_date); `ix_hr_shift_roster_user_id` (user_id)

## `hr_shifts`

Model: `HrShift`. Work shift. `branch_id` NULL means the shift applies at every plant.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `code` | VARCHAR(30) | NN U |  |  |
| `name` | VARCHAR(100) | NN |  |  |
| `start_time` | TIME | NN |  |  |
| `end_time` | TIME | NN |  |  |
| `grace_minutes` | INTEGER | NN | 10 |  |
| `working_hours` | NUMERIC(4, 2) |  |  |  |
| `is_night` | BOOLEAN | NN | False |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `is_active` | BOOLEAN | NN | True |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_shifts_branch_id` (branch_id); `ix_hr_shifts_code` (code) unique

## `hr_statutory_registers`

Model: `HrStatutoryRegister`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `register_type` | VARCHAR(20) | NN |  |  |
| `branch_id` | INTEGER | NN |  | branches.id |
| `year` | INTEGER | NN |  |  |
| `month` | INTEGER | NN | 0 |  |
| `revision` | INTEGER | NN | 0 |  |
| `generated_by_id` | INTEGER |  |  | users.id |
| `generated_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_statutory_registers_branch_id` (branch_id); `ix_hr_statutory_registers_register_type` (register_type)

## `hr_travel_attachments`

Model: `HrTravelAttachment`. A file on a travel request (ticket, hotel booking, approval letter...).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `travel_request_id` | INTEGER | NN |  | hr_travel_requests.id |
| `doc_type` | VARCHAR(30) | NN | other |  |
| `filename` | VARCHAR(255) | NN |  |  |
| `file_path` | VARCHAR(1000) | NN |  |  |
| `file_url` | VARCHAR(1000) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME |  | db: now() |  |

Indexes: `ix_hr_travel_attachments_travel_request_id` (travel_request_id)

## `hr_travel_requests`

Model: `HrTravelRequest`. TR-YYYY-NNNN business travel request.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `request_no` | VARCHAR(30) | NN U |  |  |
| `user_id` | INTEGER | NN |  | users.id |
| `purpose` | TEXT | NN |  |  |
| `from_city` | VARCHAR(100) | NN |  |  |
| `to_city` | VARCHAR(100) | NN |  |  |
| `depart_date` | DATE | NN |  |  |
| `return_date` | DATE |  |  |  |
| `depart_time` | TIME |  |  |  |
| `return_time` | TIME |  |  |  |
| `travel_mode` | VARCHAR(20) | NN |  |  |
| `accommodation_required` | BOOLEAN | NN | False |  |
| `advance_required` | NUMERIC(12, 2) | NN | 0 |  |
| `estimated_cost` | NUMERIC(12, 2) |  |  |  |
| `project_reference` | VARCHAR(200) |  |  |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `approver_id` | INTEGER |  |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_travel_requests_approver_id` (approver_id); `ix_hr_travel_requests_request_no` (request_no) unique; `ix_hr_travel_requests_status` (status); `ix_hr_travel_requests_user_id` (user_id)

## `hr_visitors`

Model: `HrVisitor`. Gate visitor log (VIS-YYYY-NNNN). Only the last 4 characters of the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `visit_no` | VARCHAR(30) | NN U |  |  |
| `visitor_name` | VARCHAR(150) | NN |  |  |
| `visitor_company` | VARCHAR(200) |  |  |  |
| `visitor_phone` | VARCHAR(30) |  |  |  |
| `visitor_email` | VARCHAR(255) |  |  |  |
| `id_proof_type` | VARCHAR(50) |  |  |  |
| `id_proof_last4` | VARCHAR(4) |  |  |  |
| `purpose` | TEXT |  |  |  |
| `host_user_id` | INTEGER | NN |  | users.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `expected_at` | DATETIME |  |  |  |
| `check_in_at` | DATETIME |  |  |  |
| `check_out_at` | DATETIME |  |  |  |
| `badge_no` | VARCHAR(50) |  |  |  |
| `vehicle_no` | VARCHAR(50) |  |  |  |
| `items_carried` | TEXT |  |  |  |
| `number_of_persons` | INTEGER | NN | 1 |  |
| `status` | VARCHAR(20) | NN | expected |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_visitors_branch_id` (branch_id); `ix_hr_visitors_host_user_id` (host_user_id); `ix_hr_visitors_status` (status); `ix_hr_visitors_visit_no` (visit_no) unique

## `hr_work_sites`

Model: `HrWorkSite`. A work site (e.g. a customer's yard where contract labour is deployed).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `branch_id` | INTEGER |  |  | branches.id |
| `name` | VARCHAR(150) | NN |  |  |
| `is_active` | BOOLEAN | NN | True |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `latitude` | NUMERIC(10, 7) |  |  |  |
| `longitude` | NUMERIC(10, 7) |  |  |  |
| `radius_m` | INTEGER | NN | 200 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_hr_work_sites_branch_id` (branch_id)

