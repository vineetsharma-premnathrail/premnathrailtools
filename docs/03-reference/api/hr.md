# API reference: hr

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


267 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/accounts/hr-claims` | `list_claims` | Old (pre-removal) HR expense claims Finance still has to settle. | require_tab_action(module=accounts, subtab=payments, action=view); login |  |  |
| GET | `/api/v1/accounts/hr-claims/{claim_id}` | `get_claim` |  | require_tab_action(module=accounts, subtab=payments, action=view); login |  |  |
| POST | `/api/v1/accounts/hr-claims/{claim_id}/pay` | `pay_claim` |  | require_tab_action(module=accounts, subtab=payments, action=create); login | HrClaimPayPayload |  |
| POST | `/api/v1/accounts/hr-claims/{claim_id}/post` | `post_claim` |  | require_tab_action(module=accounts, subtab=journal_vouchers, action=create); login |  |  |
| GET | `/api/v1/hr/assets` | `list_assets` |  | require_hr_module; login; require_hr_tab(tabs=assets); require_hr |  | list |
| POST | `/api/v1/hr/assets` | `create_asset` |  | require_hr_module; login; require_hr_tab(action=create, tabs=assets); require_hr | HrAssetCreate | HrAssetResponse |
| GET | `/api/v1/hr/assets/by-user/{user_id}` | `list_user_asset_history` | Every issue/return for one employee (open assignments first). | require_hr_module; login; require_hr_tab(tabs=assets\|employees); require_hr |  | list |
| GET | `/api/v1/hr/assets/lookups/branches` | `list_branch_lookup` | Plant list (id/code/name) for HR pickers — the organization branch | require_hr_module; login |  |  |
| GET | `/api/v1/hr/assets/meta` | `asset_meta` |  | require_hr_module; login; require_hr_tab(tabs=assets); require_hr |  |  |
| GET | `/api/v1/hr/assets/mine` | `list_my_assets` | Assets currently issued to the signed-in employee. | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/assets/mine/history` | `list_my_asset_history` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| DELETE | `/api/v1/hr/assets/{asset_id}` | `delete_asset` |  | require_hr_module; login; require_hr_tab(tabs=assets); require_hr |  |  |
| GET | `/api/v1/hr/assets/{asset_id}` | `get_asset` |  | require_hr_module; login; require_hr_tab(tabs=assets); require_hr |  | HrAssetResponse |
| PATCH | `/api/v1/hr/assets/{asset_id}` | `update_asset` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=assets); require_hr | HrAssetUpdate | HrAssetResponse |
| POST | `/api/v1/hr/assets/{asset_id}/issue` | `issue_asset` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=assets); require_hr | HrAssetIssuePayload | HrAssetResponse |
| POST | `/api/v1/hr/assets/{asset_id}/return` | `return_asset` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=assets); require_hr | HrAssetReturnPayload | HrAssetResponse |
| POST | `/api/v1/hr/assets/{asset_id}/status` | `change_asset_status` | Move an asset to in_stock / under_repair / retired / lost. Issuing | require_hr_module; login; require_hr_tab(action=edit, tabs=assets); require_hr | HrAssetStatusPayload | HrAssetResponse |
| GET | `/api/v1/hr/attendance-periods` | `list_periods` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=periods, action=view) |  |  |
| GET | `/api/v1/hr/attendance-periods/adp-export` | `adp_export` | The ADP payroll input, released only for a locked period so the | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=periods, action=export) |  |  |
| POST | `/api/v1/hr/attendance-periods/lock` | `lock_period` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=periods, action=create) | HrPeriodLockPayload |  |
| POST | `/api/v1/hr/attendance-periods/{period_id}/unlock` | `unlock_period` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=periods, action=cancel) | HrPeriodUnlockPayload |  |
| PUT | `/api/v1/hr/attendance/entries` | `mark_attendance` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=attendance); require_hr | HrAttendanceCreate | HrAttendanceResponse |
| DELETE | `/api/v1/hr/attendance/entries/{entry_id}` | `delete_attendance` |  | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr |  |  |
| POST | `/api/v1/hr/attendance/import` | `import_attendance` |  | require_hr_module; login; require_hr_tab(action=import, tabs=attendance); require_hr | UploadFile |  |
| GET | `/api/v1/hr/attendance/import/template` | `import_template` |  | require_hr_module; login; require_hr_tab(action=import, tabs=attendance); require_hr |  |  |
| GET | `/api/v1/hr/attendance/lookups` | `attendance_lookups` | Filters and employee pickers for the HR leave/attendance screens | require_hr_module; login; require_hr |  |  |
| POST | `/api/v1/hr/attendance/me/check-in` | `my_check_in` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=create) | Union |  |
| POST | `/api/v1/hr/attendance/me/check-out` | `my_check_out` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | Union |  |
| GET | `/api/v1/hr/attendance/me/day` | `my_day` | One day of My Attendance: status, shift, every punch (with where and | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  |  |
| POST | `/api/v1/hr/attendance/me/geo-check` | `my_geo_check` | Before a check-in / check-out: is this phone position inside a punch | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) | HrAttendanceCheckPayload |  |
| GET | `/api/v1/hr/attendance/me/month` | `my_month` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  |  |
| GET | `/api/v1/hr/attendance/me/today` | `my_today` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  |  |
| GET | `/api/v1/hr/attendance/month` | `employee_month` |  | require_hr_module; login |  |  |
| GET | `/api/v1/hr/attendance/register` | `date_register` |  | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr |  |  |
| PUT | `/api/v1/hr/attendance/register/bulk` | `bulk_mark` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=attendance); require_hr | HrAttendanceBulkPayload |  |
| GET | `/api/v1/hr/attendance/regularizations` | `list_regularizations` |  | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr |  | list |
| POST | `/api/v1/hr/attendance/regularizations` | `request_regularization` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=create) | HrAttendanceRegularizationCreate | HrAttendanceRegularizationResponse |
| GET | `/api/v1/hr/attendance/regularizations/me` | `my_regularizations` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/attendance/regularizations/pending-for-me` | `regularizations_pending_for_me` |  | require_hr_module; login |  | list |
| POST | `/api/v1/hr/attendance/regularizations/{reg_id}/approve` | `approve_regularization` |  | require_hr_module; login | Union | HrAttendanceRegularizationResponse |
| POST | `/api/v1/hr/attendance/regularizations/{reg_id}/cancel` | `cancel_regularization` |  | require_hr_module; login |  | HrAttendanceRegularizationResponse |
| POST | `/api/v1/hr/attendance/regularizations/{reg_id}/reject` | `reject_regularization` |  | require_hr_module; login | HrAttendanceRegularizationDecisionPayload | HrAttendanceRegularizationResponse |
| GET | `/api/v1/hr/attendance/summary` | `monthly_summary` |  | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr |  |  |
| GET | `/api/v1/hr/attendance/summary/export` | `export_summary` |  | require_hr_module; login; require_hr_tab(action=export, tabs=attendance); require_hr |  |  |
| GET | `/api/v1/hr/biometric/adms-log` | `adms_log` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| GET | `/api/v1/hr/biometric/codes` | `machine_codes` | Every User ID each machine has sent (punches or user records, with the name stored on the | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| POST | `/api/v1/hr/biometric/codes/link` | `link_machine_code` | Give a machine User ID to an employee record as their Attendance ID on that machine, | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) | CodeLink |  |
| GET | `/api/v1/hr/biometric/devices` | `list_devices` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| PATCH | `/api/v1/hr/biometric/devices/{device_id}` | `update_device` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) | DevicePatch |  |
| POST | `/api/v1/hr/biometric/devices/{device_id}/approve` | `approve_device` | Accept a new machine once. Its punches were refused until now (kept in the machine), so it | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| POST | `/api/v1/hr/biometric/devices/{device_id}/test` | `test_connection` | Queue a harmless INFO command; the machine answers on its next heartbeat (about 10 s). | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| GET | `/api/v1/hr/biometric/punches` | `machine_punches` | Every punch the machines sent for one day, read from the raw uploads - linked to an | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| POST | `/api/v1/hr/biometric/reprocess` | `reprocess` | Read every stored machine punch again - after fixing Attendance IDs, or if a batch failed… | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| GET | `/api/v1/hr/biometric/status` | `receiver_status` | Set-up checklist + every machine's live state, for the Biometric machines panel. | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| GET | `/api/v1/hr/dashboard` | `get_hr_dashboard` | Headcount, joiners/exits this month, leave and attendance today, | require_hr_module; login; require_hr_tab(tabs=dashboard); require_hr |  | HrDashboardResponse |
| GET | `/api/v1/hr/employees` | `list_employees` | Every portal user (paged, no fixed cap) left-joined with their HR | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  | HrEmployeeListResponse |
| GET | `/api/v1/hr/employees/by-account/{user_id}/record` | `record_of_account` | The HR record attached to an account, or null (admin only). | require_hr_module; login |  |  |
| GET | `/api/v1/hr/employees/directory` | `employee_directory` | Company directory for everyone: name, designation, department, plant, | require_hr_module; login |  | list |
| GET | `/api/v1/hr/employees/form-rules` | `workforce_form_rules` | Field rules of the dynamic workforce form: sections, per-field | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| POST | `/api/v1/hr/employees/import/commit` | `employee_import_commit` | Save the rows that pass (each through the Add Employee save); rows with a problem are ski… | require_hr_module; login; require_employee_create; require_hr_tab(tabs=employees); require_hr | UploadFile |  |
| POST | `/api/v1/hr/employees/import/preview` | `employee_import_preview` | Check every row exactly as a normal save would — nothing is saved. | require_hr_module; login; require_employee_create; require_hr_tab(tabs=employees); require_hr | UploadFile |  |
| GET | `/api/v1/hr/employees/import/template` | `employee_import_template` | Excel template: one column per field still asked on the Add Employee form, plus an | require_hr_module; login; require_employee_create; require_hr_tab(tabs=employees); require_hr |  |  |
| GET | `/api/v1/hr/employees/linkable-records` | `linkable_records` | HR records with no portal account yet, not exited (admin only). The | require_hr_module; login |  |  |
| GET | `/api/v1/hr/employees/me` | `get_my_profile` | The signed-in employee's own full record, PII included. | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | HrEmployeeProfileResponse |
| PATCH | `/api/v1/hr/employees/me` | `update_my_profile` | Employees may change only their personal contact details, addresses, | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | HrEmployeeSelfUpdate | HrEmployeeProfileResponse |
| GET | `/api/v1/hr/employees/me/documents` | `list_my_documents` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/employees/me/documents/{document_id}/content` | `get_my_document_content` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  |  |
| GET | `/api/v1/hr/employees/org-chart` | `employee_org_chart` | Flat node list with manager_id links; the client builds the tree. | require_hr_module; login; require_hr_tab(tabs=org_chart\|me); require_hr |  | HrOrgChartResponse |
| GET | `/api/v1/hr/employees/profiles/{profile_id}/history` | `employee_record_history` | Every change to one employee record, newest first: record edits | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| GET | `/api/v1/hr/employees/profiles/{profile_id}/induction-certificate.pdf` | `induction_certificate_pdf` | The company Induction certificate as a PDF — the Word document of record | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| POST | `/api/v1/hr/employees/workers` | `create_worker` | Add someone who works for us but has no work email / portal login — | require_hr_module; login; require_hr_tab(tabs=employees); require_hr | HrWorkerCreate | HrEmployeeProfileResponse |
| DELETE | `/api/v1/hr/employees/workers/{profile_id}` | `delete_worker` | Delete an HR record added by mistake (wrong import row, duplicate). | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| GET | `/api/v1/hr/employees/workers/{profile_id}` | `get_worker` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  | HrEmployeeProfileResponse |
| PATCH | `/api/v1/hr/employees/workers/{profile_id}` | `update_worker` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr | HrWorkerUpdate | HrEmployeeProfileResponse |
| POST | `/api/v1/hr/employees/workers/{profile_id}/account` | `attach_account` | Attach a Microsoft account to an HR record that has none (admin only). | require_hr_module; login; require_hr_tab(tabs=employees); require_hr | AttachAccountIn |  |
| GET | `/api/v1/hr/employees/workers/{profile_id}/documents` | `list_worker_documents` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  | list |
| POST | `/api/v1/hr/employees/workers/{profile_id}/documents` | `upload_worker_document` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr | Union, UploadFile | UserDocumentResponse |
| DELETE | `/api/v1/hr/employees/workers/{profile_id}/documents/{document_id}` | `delete_worker_document` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=employees); require_hr |  |  |
| GET | `/api/v1/hr/employees/workers/{profile_id}/documents/{document_id}/content` | `get_worker_document_content` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| POST | `/api/v1/hr/employees/workers/{profile_id}/documents/{document_id}/replace` | `replace_worker_document` | Replace a document's file (HR, any document). The new file is verified again. | require_hr_module; login; require_hr_tab(action=edit, tabs=employees); require_hr | Union, UploadFile | UserDocumentResponse |
| POST | `/api/v1/hr/employees/workers/{profile_id}/documents/{document_id}/verify` | `verify_worker_document` | HR marks a document Verified or Rejected (rejection needs remarks). | require_hr_module; login; require_hr_tab(tabs=employees); require_hr | DocumentVerifyPayload | UserDocumentResponse |
| GET | `/api/v1/hr/employees/{user_id}` | `get_employee` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  | HrEmployeeProfileResponse |
| PATCH | `/api/v1/hr/employees/{user_id}` | `upsert_employee_profile` | Create the HR profile if it doesn't exist yet, otherwise update the | require_hr_module; login; require_hr_tab(tabs=employees); require_hr | HrEmployeeProfileUpdate | HrEmployeeProfileResponse |
| GET | `/api/v1/hr/employees/{user_id}/documents` | `list_employee_documents` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  | list |
| POST | `/api/v1/hr/employees/{user_id}/documents` | `upload_employee_document` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr | Union, UploadFile, str | UserDocumentResponse |
| DELETE | `/api/v1/hr/employees/{user_id}/documents/{document_id}` | `delete_employee_document` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| GET | `/api/v1/hr/employees/{user_id}/documents/{document_id}/content` | `get_employee_document_content` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| POST | `/api/v1/hr/employees/{user_id}/documents/{document_id}/replace` | `replace_employee_document` | Replace a document's file (HR, any document). The new file is verified again. | require_hr_module; login; require_hr_tab(action=edit, tabs=employees); require_hr | Union, UploadFile | UserDocumentResponse |
| POST | `/api/v1/hr/employees/{user_id}/documents/{document_id}/verify` | `verify_employee_document` | HR marks a document Verified or Rejected (rejection needs remarks). | require_hr_module; login; require_hr_tab(tabs=employees); require_hr | DocumentVerifyPayload | UserDocumentResponse |
| GET | `/api/v1/hr/expenses` | `list_claims` |  | require_hr_module; login; require_hr_tab(tabs=travel); require_hr |  | list |
| POST | `/api/v1/hr/expenses` | `create_claim` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=create) | HrExpenseClaimCreate | HrExpenseClaimResponse |
| GET | `/api/v1/hr/expenses/approvals` | `list_claim_approvals` |  | require_hr_module; login |  | list |
| GET | `/api/v1/hr/expenses/meta` | `expense_meta` |  | require_hr_module; login |  |  |
| GET | `/api/v1/hr/expenses/mine` | `list_my_claims` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/expenses/travel-options` | `list_linkable_trips` | The signed-in employee's approved/completed trips a claim can link to. | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  |  |
| GET | `/api/v1/hr/expenses/{claim_id}` | `get_claim` |  | require_hr_module; login |  | HrExpenseClaimResponse |
| PATCH | `/api/v1/hr/expenses/{claim_id}` | `update_claim` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | HrExpenseClaimUpdate | HrExpenseClaimResponse |
| POST | `/api/v1/hr/expenses/{claim_id}/approve` | `approve_claim` |  | require_hr_module; login | HrExpenseClaimDecisionPayload | HrExpenseClaimResponse |
| POST | `/api/v1/hr/expenses/{claim_id}/cancel` | `cancel_claim` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | HrExpenseClaimDecisionPayload | HrExpenseClaimResponse |
| POST | `/api/v1/hr/expenses/{claim_id}/items` | `add_claim_item` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | HrExpenseClaimItemPayload | HrExpenseClaimResponse |
| DELETE | `/api/v1/hr/expenses/{claim_id}/items/{item_id}` | `delete_claim_item` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) |  | HrExpenseClaimResponse |
| PATCH | `/api/v1/hr/expenses/{claim_id}/items/{item_id}` | `update_claim_item` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | HrExpenseClaimItemUpdate | HrExpenseClaimResponse |
| DELETE | `/api/v1/hr/expenses/{claim_id}/items/{item_id}/receipt` | `delete_item_receipt` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) |  | HrExpenseClaimResponse |
| GET | `/api/v1/hr/expenses/{claim_id}/items/{item_id}/receipt` | `get_item_receipt` | Receipt bytes streamed through the backend (never the raw SharePoint | require_hr_module; login |  |  |
| POST | `/api/v1/hr/expenses/{claim_id}/items/{item_id}/receipt` | `upload_item_receipt` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | UploadFile | HrExpenseClaimResponse |
| POST | `/api/v1/hr/expenses/{claim_id}/mark-paid` | `mark_claim_paid` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=travel); require_hr | HrExpenseClaimMarkPaidPayload | HrExpenseClaimResponse |
| POST | `/api/v1/hr/expenses/{claim_id}/reject` | `reject_claim` |  | require_hr_module; login | HrExpenseClaimDecisionPayload | HrExpenseClaimResponse |
| POST | `/api/v1/hr/expenses/{claim_id}/submit` | `submit_claim` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) |  | HrExpenseClaimResponse |
| GET | `/api/v1/hr/holidays` | `list_holidays` |  | require_hr_module; login |  | list |
| POST | `/api/v1/hr/holidays` | `create_holiday` |  | require_hr_module; login; require_hr_tab(action=create, tabs=holidays); require_hr | HrHolidayCreate | HrHolidayResponse |
| GET | `/api/v1/hr/holidays/branches` | `holiday_branches` | Plants for the calendar filter — read by My HR and every HR tab, so | require_hr_module; login |  |  |
| POST | `/api/v1/hr/holidays/bulk` | `bulk_create_holidays` | Adds every valid row; duplicates and bad rows are reported, not fatal. | require_hr_module; login; require_hr_tab(action=create, tabs=holidays); require_hr | HrHolidayBulkPayload |  |
| POST | `/api/v1/hr/holidays/copy` | `copy_year` | Copies a year's holidays to another year on the same day and month | require_hr_module; login; require_hr_tab(action=create, tabs=holidays); require_hr | HrHolidayCopyPayload |  |
| DELETE | `/api/v1/hr/holidays/{holiday_id}` | `delete_holiday` |  | require_hr_module; login; require_hr_tab(tabs=holidays); require_hr |  |  |
| PATCH | `/api/v1/hr/holidays/{holiday_id}` | `update_holiday` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=holidays); require_hr | HrHolidayUpdate | HrHolidayResponse |
| GET | `/api/v1/hr/leave/balances` | `list_balances` |  | require_hr_module; login; require_hr_tab(tabs=leave\|employees); require_hr |  | list |
| POST | `/api/v1/hr/leave/balances/adjust` | `adjust_balance` |  | require_hr_module; login; require_feature_action(module=hr, tab=leave, feature=balance_admin, action=edit) | HrLeaveBalanceAdjustPayload | HrLeaveBalanceResponse |
| POST | `/api/v1/hr/leave/balances/allot` | `allot_balances` |  | require_hr_module; login; require_feature_action(module=hr, tab=leave, feature=balance_admin, action=create) | HrLeaveBalanceAllotPayload |  |
| GET | `/api/v1/hr/leave/balances/me` | `my_balances` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/leave/requests` | `list_requests` |  | require_hr_module; login; require_hr_tab(tabs=leave\|employees); require_hr |  | list |
| POST | `/api/v1/hr/leave/requests` | `apply_leave` |  | require_hr_module; login | Union, date, int, str | HrLeaveRequestResponse |
| POST | `/api/v1/hr/leave/requests/for-employee` | `enter_leave_for_employee` | HR enters leave for an employee who has no portal login (owner, 2026-12-08). There is nob… | require_hr_module; login; require_hr_tab(action=create, tabs=leave); require_hr | Union, date, int, str | HrLeaveRequestResponse |
| GET | `/api/v1/hr/leave/requests/me` | `my_requests` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/leave/requests/pending-for-me` | `pending_for_me` |  | require_hr_module; login |  | list |
| POST | `/api/v1/hr/leave/requests/preview` | `preview_request` |  | require_hr_module; login | HrLeaveRequestPreviewPayload | HrLeaveRequestPreviewResponse |
| GET | `/api/v1/hr/leave/requests/{request_id}` | `get_request` |  | require_hr_module; login |  | HrLeaveRequestResponse |
| POST | `/api/v1/hr/leave/requests/{request_id}/approve` | `approve_request` |  | require_hr_module; login | Union | HrLeaveRequestResponse |
| GET | `/api/v1/hr/leave/requests/{request_id}/attachment` | `download_request_attachment` |  | require_hr_module; login |  |  |
| POST | `/api/v1/hr/leave/requests/{request_id}/attachment` | `upload_request_attachment` |  | require_hr_module; login | UploadFile | HrLeaveRequestResponse |
| POST | `/api/v1/hr/leave/requests/{request_id}/cancel` | `cancel_request` |  | require_hr_module; login | Union | HrLeaveRequestResponse |
| POST | `/api/v1/hr/leave/requests/{request_id}/reject` | `reject_request` |  | require_hr_module; login | HrLeaveRequestDecisionPayload | HrLeaveRequestResponse |
| GET | `/api/v1/hr/leave/types` | `list_leave_types` |  | require_hr_module; login |  | list |
| POST | `/api/v1/hr/leave/types` | `create_leave_type` |  | require_hr_module; login; require_hr_tab(action=create, tabs=masters); require_hr | HrLeaveTypeCreate | HrLeaveTypeResponse |
| PATCH | `/api/v1/hr/leave/types/{type_id}` | `update_leave_type` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=masters); require_hr | HrLeaveTypeUpdate | HrLeaveTypeResponse |
| GET | `/api/v1/hr/lifecycle/events` | `list_events` |  | require_hr_module; login; require_hr_tab(tabs=lifecycle); require_hr |  | list |
| POST | `/api/v1/hr/lifecycle/events` | `create_event` |  | require_hr_module; login; require_hr_tab(action=create, tabs=lifecycle); require_hr | HrLifecycleEventCreate | HrLifecycleEventResponse |
| GET | `/api/v1/hr/lifecycle/events/counts` | `lifecycle_counts` |  | require_hr_module; login; require_hr_tab(tabs=lifecycle); require_hr |  |  |
| GET | `/api/v1/hr/lifecycle/events/{event_id}` | `get_event` |  | require_hr_module; login |  | HrLifecycleEventResponse |
| PATCH | `/api/v1/hr/lifecycle/events/{event_id}` | `update_event` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=lifecycle); require_hr | HrLifecycleEventUpdate | HrLifecycleEventResponse |
| POST | `/api/v1/hr/lifecycle/events/{event_id}/apply-now` | `apply_now` | HR override: apply a scheduled move before its effective date | require_hr_module; login; require_hr_tab(action=approve, tabs=lifecycle); require_hr | HrApplyNowPayload |  |
| POST | `/api/v1/hr/lifecycle/events/{event_id}/cancel` | `cancel_event` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=lifecycle); require_hr | HrLifecycleEventCancelPayload | HrLifecycleEventResponse |
| POST | `/api/v1/hr/lifecycle/events/{event_id}/complete` | `complete_event` |  | require_hr_module; login; require_hr_tab(action=approve, tabs=lifecycle); require_hr | HrLifecycleEventCompletePayload | HrLifecycleEventResponse |
| GET | `/api/v1/hr/lifecycle/events/{event_id}/exit-impact` | `event_impact` | Preview of everything a completion would have to reassign, cancel or | require_hr_module; login; require_hr_tab(tabs=lifecycle); require_hr |  |  |
| GET | `/api/v1/hr/lifecycle/events/{event_id}/impact` | `event_impact` | Preview of everything a completion would have to reassign, cancel or | require_hr_module; login; require_hr_tab(tabs=lifecycle); require_hr |  |  |
| POST | `/api/v1/hr/lifecycle/events/{event_id}/items` | `add_item` |  | require_hr_module; login; require_feature_action(module=hr, tab=lifecycle, feature=checklist, action=edit) | HrChecklistItemCreate | HrChecklistItemResponse |
| POST | `/api/v1/hr/lifecycle/events/{event_id}/link-user` | `link_user` | Retired (owner, 2026-12-04): joinings are not linked to Microsoft accounts. Completing a … | require_hr_module; login; require_hr_tab(action=edit, tabs=lifecycle); require_hr | HrLifecycleEventLinkUserPayload | HrLifecycleEventResponse |
| DELETE | `/api/v1/hr/lifecycle/items/{item_id}` | `delete_item` |  | require_hr_module; login; require_feature_action(module=hr, tab=lifecycle, feature=checklist, action=edit) |  |  |
| PATCH | `/api/v1/hr/lifecycle/items/{item_id}` | `update_item` |  | require_hr_module; login | HrChecklistItemUpdate | HrChecklistItemResponse |
| GET | `/api/v1/hr/lifecycle/meta` | `lifecycle_meta` | Enumerations plus the lookup lists the lifecycle forms need. | require_hr_module; login; require_hr |  |  |
| GET | `/api/v1/hr/lifecycle/my-tasks` | `my_checklist_tasks` | Checklist items assigned to me on open lifecycle events. | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/lifecycle/scheduled` | `scheduled_actions` |  | require_hr_module; login; require_hr_tab(tabs=lifecycle); require_hr |  |  |
| GET | `/api/v1/hr/lifecycle/templates` | `list_templates` |  | require_hr_module; login; require_hr_tab(tabs=masters\|lifecycle); require_hr |  | list |
| POST | `/api/v1/hr/lifecycle/templates` | `create_template` |  | require_hr_module; login; require_hr_tab(action=create, tabs=masters); require_hr | HrChecklistTemplateCreate | HrChecklistTemplateResponse |
| DELETE | `/api/v1/hr/lifecycle/templates/{template_id}` | `delete_template` | Delete a template line. Checklist items already copied from it stay | require_hr_module; login; require_hr_tab(tabs=masters); require_hr |  |  |
| PATCH | `/api/v1/hr/lifecycle/templates/{template_id}` | `update_template` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=masters); require_hr | HrChecklistTemplateUpdate | HrChecklistTemplateResponse |
| GET | `/api/v1/hr/lifecycle/users/{user_id}/events` | `list_user_events` | Lifecycle history of one employee (employee detail > Lifecycle tab). | require_hr_module; login; require_hr_tab(tabs=lifecycle\|employees); require_hr |  | list |
| POST | `/api/v1/hr/masters/departments` | `add_department` | Add a department by name (Add Employee form, "+ Add department" in the Department dropdow… | require_hr_module; login; require_hr_tab(action=create, tabs=employees); require_hr | HrQuickAdd | HrLookupOption |
| GET | `/api/v1/hr/masters/designations` | `list_designations` |  | require_hr_module; login; require_hr_tab(tabs=masters\|employees); require_hr |  | list |
| POST | `/api/v1/hr/masters/designations` | `create_designation` |  | require_hr_module; login; require_hr_tab(action=create, tabs=masters); require_hr | HrDesignationCreate | HrDesignationResponse |
| DELETE | `/api/v1/hr/masters/designations/{designation_id}` | `delete_designation` |  | require_hr_module; login; require_hr_tab(tabs=masters); require_hr |  |  |
| PATCH | `/api/v1/hr/masters/designations/{designation_id}` | `update_designation` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=masters); require_hr | HrDesignationUpdate | HrDesignationResponse |
| GET | `/api/v1/hr/masters/grades` | `list_grades` |  | require_hr_module; login; require_hr_tab(tabs=masters); require_hr |  | list |
| POST | `/api/v1/hr/masters/grades` | `create_grade` |  | require_hr_module; login; require_hr_tab(action=create, tabs=masters); require_hr | HrGradeCreate | HrGradeResponse |
| DELETE | `/api/v1/hr/masters/grades/{grade_id}` | `delete_grade` |  | require_hr_module; login; require_hr_tab(tabs=masters); require_hr |  |  |
| PATCH | `/api/v1/hr/masters/grades/{grade_id}` | `update_grade` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=masters); require_hr | HrGradeUpdate | HrGradeResponse |
| GET | `/api/v1/hr/masters/lookups` | `get_lookups` | Dropdown data for every HR form: departments, plants, designations, | require_hr_module; login; require_hr |  | HrLookupsResponse |
| GET | `/api/v1/hr/masters/punch-locations` | `list_punch_locations` | Every site (with or without a map position), sorted by name. | require_hr_module; login; require_hr_tab(tabs=masters); require_hr |  | list |
| POST | `/api/v1/hr/masters/punch-locations` | `create_punch_location` |  | require_hr_module; login; require_hr_tab(action=create, tabs=masters); require_hr | HrPunchLocationCreate | HrPunchLocationResponse |
| PATCH | `/api/v1/hr/masters/punch-locations/{site_id}` | `update_punch_location` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=masters); require_hr | HrPunchLocationUpdate | HrPunchLocationResponse |
| GET | `/api/v1/hr/masters/shifts` | `list_shifts` |  | require_hr_module; login; require_hr_tab(tabs=masters); require_hr |  | list |
| POST | `/api/v1/hr/masters/shifts` | `create_shift` |  | require_hr_module; login; require_hr_tab(action=create, tabs=masters); require_hr | HrShiftCreate | HrShiftResponse |
| DELETE | `/api/v1/hr/masters/shifts/{shift_id}` | `delete_shift` |  | require_hr_module; login; require_hr_tab(tabs=masters); require_hr |  |  |
| PATCH | `/api/v1/hr/masters/shifts/{shift_id}` | `update_shift` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=masters); require_hr | HrShiftUpdate | HrShiftResponse |
| POST | `/api/v1/hr/masters/work-sites` | `add_work_site` | Add a site by name (Add Employee form, "+ Add site" in the Plant / Site dropdown). The | require_hr_module; login; require_hr_tab(action=create, tabs=employees); require_hr | HrQuickAdd | HrLookupOption |
| GET | `/api/v1/hr/org-assignments/as-of` | `headcount_as_of` | Who was where on a date — from the assignment history; employees with | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| DELETE | `/api/v1/hr/org-assignments/slices/{slice_id}` | `withdraw_future_change` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=employees); require_hr |  |  |
| GET | `/api/v1/hr/org-assignments/{user_id}` | `assignment_history` |  | require_hr_module; login; require_hr_tab(tabs=employees); require_hr |  |  |
| POST | `/api/v1/hr/org-assignments/{user_id}` | `change_assignment` | Record an org change from `valid_from` (IT0001 new validity period). | require_hr_module; login; require_hr_tab(action=edit, tabs=employees); require_hr | HrAssignmentChangePayload |  |
| POST | `/api/v1/hr/org-chart/export-log` | `log_export` | The page exports PNG / PDF in the browser; this records that it happened (audit). | require_hr_module; login; require_hr_tab(action=export, tabs=org_chart); require_hr | ExportLogPayload |  |
| GET | `/api/v1/hr/org-chart/graph` | `get_graph` | Everybody on the chart in one payload: people, their lines, team counts, departments, and… | require_hr_module; login; require_hr_tab(tabs=org_chart\|me); require_hr |  | OrgGraphOut |
| GET | `/api/v1/hr/punches` | `list_punches` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=view) |  |  |
| POST | `/api/v1/hr/punches/evaluate` | `evaluate_punches` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) | HrPunchEvaluatePayload |  |
| GET | `/api/v1/hr/punches/geo/pending-for-me` | `geo_punches_pending_for_me` | Outside-location phone punches waiting for the signed-in user's decision. | require_hr_module; login |  |  |
| POST | `/api/v1/hr/punches/geo/{punch_id}/approve` | `approve_geo_punch` |  | require_hr_module; login | Union |  |
| POST | `/api/v1/hr/punches/geo/{punch_id}/reject` | `reject_geo_punch` |  | require_hr_module; login | HrGeoPunchDecisionPayload |  |
| POST | `/api/v1/hr/punches/import` | `import_punch_log` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) | UploadFile |  |
| GET | `/api/v1/hr/punches/import/template` | `punch_template` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=punches, action=import) |  |  |
| GET | `/api/v1/hr/registers` | `list_registers` |  | require_hr_module; login; require_hr_tab(tabs=reports); require_hr |  |  |
| POST | `/api/v1/hr/registers` | `generate_register` |  | require_hr_module; login; require_hr_tab(action=print, tabs=reports); require_hr | HrRegisterGeneratePayload |  |
| GET | `/api/v1/hr/registers/types` | `register_types` |  | require_hr_module; login; require_hr_tab(tabs=reports); require_hr |  |  |
| GET | `/api/v1/hr/registers/{register_id}/preview` | `preview_register` |  | require_hr_module; login; require_hr_tab(tabs=reports); require_hr |  |  |
| GET | `/api/v1/hr/registers/{register_id}/xlsx` | `register_xlsx` |  | require_hr_module; login; require_hr_tab(action=export, tabs=reports); require_hr |  |  |
| GET | `/api/v1/hr/roster` | `roster_grid` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=roster, action=view) |  |  |
| PUT | `/api/v1/hr/roster/cells` | `set_cells` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=roster, action=edit) | HrRosterCellsPayload |  |
| POST | `/api/v1/hr/roster/generate` | `generate_roster` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=roster, action=edit) | HrRosterGeneratePayload |  |
| POST | `/api/v1/hr/roster/import` | `import_roster` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=roster, action=import) | UploadFile |  |
| GET | `/api/v1/hr/roster/import/template` | `roster_template` |  | require_hr_module; login; require_feature_action(module=hr, tab=attendance, feature=roster, action=import) |  |  |
| GET | `/api/v1/hr/roster/patterns` | `list_patterns` |  | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr |  |  |
| POST | `/api/v1/hr/roster/patterns` | `create_pattern` |  | require_hr_module; login; require_hr_tab(action=create, tabs=masters); require_hr | HrShiftPatternCreate |  |
| PATCH | `/api/v1/hr/roster/patterns/{pattern_id}` | `update_pattern` |  | require_hr_module; login; require_hr_tab(action=edit, tabs=masters); require_hr | HrShiftPatternUpdate |  |
| GET | `/api/v1/hr/safety/actions/mine` | `my_actions` |  | require_hr_module; login |  |  |
| GET | `/api/v1/hr/safety/incidents` | `list_incidents` |  | require_hr_module; login |  |  |
| POST | `/api/v1/hr/safety/incidents` | `create_incident` |  | require_hr_module; login | HrSafetyIncidentCreate | HrSafetyIncidentResponse |
| GET | `/api/v1/hr/safety/incidents/mine` | `my_incidents` | Incidents I reported, investigate, own a CAPA on, or was involved in (My HR). | require_hr_module; login |  |  |
| DELETE | `/api/v1/hr/safety/incidents/{incident_id}` | `delete_incident` |  | require_hr_module; login |  |  |
| GET | `/api/v1/hr/safety/incidents/{incident_id}` | `get_incident` |  | require_hr_module; login |  | HrSafetyIncidentResponse |
| PATCH | `/api/v1/hr/safety/incidents/{incident_id}` | `update_incident` |  | require_hr_module; login | HrSafetyIncidentUpdate | HrSafetyIncidentResponse |
| POST | `/api/v1/hr/safety/incidents/{incident_id}/actions` | `add_action` |  | require_hr_module; login | HrSafetyActionPayload | HrSafetyIncidentResponse |
| PATCH | `/api/v1/hr/safety/incidents/{incident_id}/actions/{action_id}` | `update_action` |  | require_hr_module; login | HrSafetyActionUpdate | HrSafetyIncidentResponse |
| POST | `/api/v1/hr/safety/incidents/{incident_id}/actions/{action_id}/cancel` | `cancel_action` |  | require_hr_module; login | HrSafetyActionCompletePayload | HrSafetyIncidentResponse |
| POST | `/api/v1/hr/safety/incidents/{incident_id}/actions/{action_id}/complete` | `complete_action` |  | require_hr_module; login | HrSafetyActionCompletePayload | HrSafetyIncidentResponse |
| POST | `/api/v1/hr/safety/incidents/{incident_id}/attachments` | `upload_attachment` |  | require_hr_module; login | UploadFile | HrSafetyIncidentResponse |
| DELETE | `/api/v1/hr/safety/incidents/{incident_id}/attachments/{att_id}` | `delete_attachment` |  | require_hr_module; login |  | HrSafetyIncidentResponse |
| GET | `/api/v1/hr/safety/incidents/{incident_id}/attachments/{att_id}` | `get_attachment` |  | require_hr_module; login |  |  |
| GET | `/api/v1/hr/safety/incidents/{incident_id}/form18.pdf` | `form18_pdf` |  | require_hr_module; login |  |  |
| PUT | `/api/v1/hr/safety/incidents/{incident_id}/investigation` | `save_investigation` |  | require_hr_module; login | HrSafetyIncidentInvestigationPayload | HrSafetyIncidentResponse |
| POST | `/api/v1/hr/safety/incidents/{incident_id}/persons` | `add_person` |  | require_hr_module; login | HrSafetyPersonPayload | HrSafetyIncidentResponse |
| DELETE | `/api/v1/hr/safety/incidents/{incident_id}/persons/{person_id}` | `remove_person` |  | require_hr_module; login |  | HrSafetyIncidentResponse |
| PUT | `/api/v1/hr/safety/incidents/{incident_id}/persons/{person_id}` | `update_person` |  | require_hr_module; login | HrSafetyPersonPayload | HrSafetyIncidentResponse |
| POST | `/api/v1/hr/safety/incidents/{incident_id}/start-investigation` | `start_investigation` |  | require_hr_module; login | HrSafetyIncidentInvestigatePayload | HrSafetyIncidentResponse |
| PUT | `/api/v1/hr/safety/incidents/{incident_id}/statutory` | `save_statutory` |  | require_hr_module; login | HrSafetyIncidentStatutoryPayload | HrSafetyIncidentResponse |
| POST | `/api/v1/hr/safety/incidents/{incident_id}/submit-closure` | `submit_closure` |  | require_hr_module; login | HrSafetyIncidentClosePayload | HrSafetyIncidentResponse |
| POST | `/api/v1/hr/safety/incidents/{incident_id}/withdraw-closure` | `withdraw_closure` |  | require_hr_module; login |  | HrSafetyIncidentResponse |
| GET | `/api/v1/hr/safety/meta` | `safety_meta` |  | require_hr_module; login |  |  |
| GET | `/api/v1/hr/safety/register` | `accident_register` | Register of accidents and dangerous occurrences (Factories Rules Form 26 layout). | require_hr_module; login |  |  |
| GET | `/api/v1/hr/safety/register/export` | `export_register` |  | require_hr_module; login |  |  |
| GET | `/api/v1/hr/safety/stats` | `safety_stats` |  | require_hr_module; login |  |  |
| POST | `/api/v1/hr/settings/sandwich-scenario` | `sandwich_scenario` |  | require_hr_module; login; require_hr_tab(tabs=settings); require_hr | ScenarioIn |  |
| GET | `/api/v1/hr/time-evaluation/employee/{user_id}` | `employee_time_evaluation` | Kept for installed apps: the account is resolved to its HR record. | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr; require_feature_action(module=hr, tab=attendance, feature=time_evaluation, act… |  |  |
| GET | `/api/v1/hr/time-evaluation/export` | `export_time_evaluation` |  | require_hr_module; login; require_hr_tab(action=export, tabs=attendance); require_hr; require_feature_action(module=hr, tab=attendance, feature=time_… |  |  |
| GET | `/api/v1/hr/time-evaluation/me` | `my_time_evaluation` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  |  |
| GET | `/api/v1/hr/time-evaluation/month` | `month_time_evaluation` |  | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr; require_feature_action(module=hr, tab=attendance, feature=time_evaluation, act… |  |  |
| GET | `/api/v1/hr/time-evaluation/overtime` | `list_overtime` |  | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr; require_feature_action(module=hr, tab=attendance, feature=time_evaluation, act… |  | list |
| POST | `/api/v1/hr/time-evaluation/overtime/for-employee` | `enter_overtime_for_employee` | HR enters overtime for an employee record that has NO portal login. It is saved approved | require_hr_module; login; require_hr_tab(action=edit, tabs=attendance); require_hr; require_feature_action(module=hr, tab=attendance, feature=time_ev… | HrOvertimeForEmployee | HrOvertimeResponse |
| POST | `/api/v1/hr/time-evaluation/overtime/generate` | `generate_overtime` | Raise an OT approval for every day of the month whose computed OT has no live request, fo… | require_hr_module; login; require_hr_tab(action=edit, tabs=attendance); require_hr; require_feature_action(module=hr, tab=attendance, feature=time_ev… | HrOvertimeGeneratePayload |  |
| GET | `/api/v1/hr/time-evaluation/overtime/me` | `my_overtime` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| POST | `/api/v1/hr/time-evaluation/overtime/me` | `claim_overtime` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=create) | HrOvertimeCreate | HrOvertimeResponse |
| GET | `/api/v1/hr/time-evaluation/overtime/pending-for-me` | `overtime_pending_for_me` |  | require_hr_module; login |  | list |
| POST | `/api/v1/hr/time-evaluation/overtime/{ot_id}/approve` | `approve_overtime` |  | require_hr_module; login | Union | HrOvertimeResponse |
| POST | `/api/v1/hr/time-evaluation/overtime/{ot_id}/cancel` | `cancel_overtime` |  | require_hr_module; login |  | HrOvertimeResponse |
| POST | `/api/v1/hr/time-evaluation/overtime/{ot_id}/reject` | `reject_overtime` |  | require_hr_module; login | HrOvertimeDecisionPayload | HrOvertimeResponse |
| GET | `/api/v1/hr/time-evaluation/record/{profile_id}` | `record_time_evaluation` | One employee's month by HR record — also for people with no portal login. | require_hr_module; login; require_hr_tab(tabs=attendance); require_hr; require_feature_action(module=hr, tab=attendance, feature=time_evaluation, act… |  |  |
| GET | `/api/v1/hr/travel` | `list_travel_requests` |  | require_hr_module; login; require_hr_tab(tabs=travel); require_hr |  | list |
| POST | `/api/v1/hr/travel` | `create_travel_request` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=create) | HrTravelRequestCreate | HrTravelRequestResponse |
| GET | `/api/v1/hr/travel/approvals` | `list_travel_approvals` | Pending requests waiting for the signed-in user: the engine's inbox for | require_hr_module; login |  | list |
| GET | `/api/v1/hr/travel/meta` | `travel_meta` |  | require_hr_module; login |  |  |
| GET | `/api/v1/hr/travel/mine` | `list_my_travel` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/travel/{request_id}` | `get_travel_request` |  | require_hr_module; login |  | HrTravelRequestResponse |
| PATCH | `/api/v1/hr/travel/{request_id}` | `update_travel_request` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | HrTravelRequestUpdate | HrTravelRequestResponse |
| POST | `/api/v1/hr/travel/{request_id}/approve` | `approve_travel_request` |  | require_hr_module; login | HrTravelRequestDecisionPayload | HrTravelRequestResponse |
| POST | `/api/v1/hr/travel/{request_id}/attachments` | `upload_travel_attachments` | Add one or more files. The traveller (hr:me:edit) or the HR travel team | require_hr_module; login | list, str | HrTravelRequestResponse |
| DELETE | `/api/v1/hr/travel/{request_id}/attachments/{attachment_id}` | `delete_travel_attachment` | The person who uploaded a file may remove it while the request is still pending. | require_hr_module; login |  | HrTravelRequestResponse |
| GET | `/api/v1/hr/travel/{request_id}/attachments/{attachment_id}` | `get_travel_attachment` | File bytes through the backend (never the raw SharePoint link), so only | require_hr_module; login |  |  |
| POST | `/api/v1/hr/travel/{request_id}/cancel` | `cancel_travel_request` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=edit) | HrTravelRequestDecisionPayload | HrTravelRequestResponse |
| POST | `/api/v1/hr/travel/{request_id}/complete` | `complete_travel_request` |  | require_hr_module; login; require_feature_action(module=hr, tab=travel, feature=complete_trip, action=edit) | HrTravelRequestDecisionPayload | HrTravelRequestResponse |
| POST | `/api/v1/hr/travel/{request_id}/reject` | `reject_travel_request` |  | require_hr_module; login | HrTravelRequestDecisionPayload | HrTravelRequestResponse |
| GET | `/api/v1/hr/visitors` | `list_visitors` |  | require_hr_module; login; require_hr_tab(tabs=visitors); require_hr |  | list |
| POST | `/api/v1/hr/visitors` | `create_visitor` | Pre-register a visitor. Non-HR users are always the host. Reception | require_hr_module; login | HrVisitorCreate | HrVisitorResponse |
| GET | `/api/v1/hr/visitors/board` | `visitor_board` | Reception board for one day: expected today, everyone still inside | require_hr_module; login; require_hr_tab(tabs=visitors); require_hr |  | HrVisitorBoardResponse |
| GET | `/api/v1/hr/visitors/mine` | `list_my_visitors` |  | require_hr_module; login; require_tab_action(module=hr, subtab=me, action=view) |  | list |
| GET | `/api/v1/hr/visitors/{visitor_id}` | `get_visitor` |  | require_hr_module; login |  | HrVisitorResponse |
| PATCH | `/api/v1/hr/visitors/{visitor_id}` | `update_visitor` |  | require_hr_module; login | HrVisitorUpdate | HrVisitorResponse |
| POST | `/api/v1/hr/visitors/{visitor_id}/cancel` | `cancel_visitor` |  | require_hr_module; login | HrVisitorCancelPayload | HrVisitorResponse |
| POST | `/api/v1/hr/visitors/{visitor_id}/check-in` | `check_in_visitor` |  | require_hr_module; login; require_feature_action(module=hr, tab=visitors, feature=gate_desk, action=edit) | HrVisitorCheckInPayload | HrVisitorResponse |
| POST | `/api/v1/hr/visitors/{visitor_id}/check-out` | `check_out_visitor` |  | require_hr_module; login; require_feature_action(module=hr, tab=visitors, feature=gate_desk, action=edit) | HrVisitorCheckOutPayload | HrVisitorResponse |
| GET | `/iclock/{endpoint}` | `adms_receiver` |  | none declared (check the handler body) |  |  |
| POST | `/iclock/{endpoint}` | `adms_receiver` |  | none declared (check the handler body) |  |  |
