# API reference: organization

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


103 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/approvals/decided` | `decided_by_me` |  | login |  |  |
| GET | `/api/v1/approvals/email` | `approval_email_page` |  | none declared (check the handler body) |  |  |
| POST | `/api/v1/approvals/email` | `approval_email_decide` |  | none declared (check the handler body) | str |  |
| GET | `/api/v1/approvals/entity/{entity_type}/{entity_id}` | `entity_approval_status` |  | login |  |  |
| GET | `/api/v1/approvals/inbox` | `approval_inbox` |  | login |  |  |
| GET | `/api/v1/approvals/mine` | `my_approval_requests` |  | login |  |  |
| POST | `/api/v1/approvals/requests/{request_id}/cancel` | `cancel_request` |  | login | CancelPayload |  |
| POST | `/api/v1/approvals/requests/{request_id}/decide` | `decide_request` |  | login | DecisionPayload |  |
| POST | `/api/v1/approvals/requests/{request_id}/steps/{step_id}/reassign` | `reassign_request_step` | Admin hands one open approval step to another person; the admin never decides it. | login | ReassignPayload |  |
| GET | `/api/v1/approvals/returned` | `returned_to_me` | My requests returned for changes and not yet submitted again (dashboard › Needs your acti… | login |  |  |
| GET | `/api/v1/approvals/types` | `approval_types` | Document types that go through approval (labels only) — for delegation pickers. | login |  |  |
| GET | `/api/v1/desktop-app` | `info` |  | login |  |  |
| POST | `/api/v1/desktop-app/complete` | `complete` |  | _admin; login | UploadComplete |  |
| GET | `/api/v1/desktop-app/download-link` | `download_link` | A short-lived link straight to the file in SharePoint (about 1 hour). | login |  |  |
| POST | `/api/v1/desktop-app/upload-session` | `upload_session` |  | _admin; login | UploadStart |  |
| GET | `/api/v1/mobile-app/latest` | `latest` |  | login |  | MobileAppLatestResponse |
| GET | `/api/v1/mobile-app/releases` | `list_releases` |  | require_portal_admin; login |  | list |
| POST | `/api/v1/mobile-app/releases` | `publish` |  | require_portal_admin; login | Union, UploadFile, bool, int, str | MobileAppReleaseResponse |
| DELETE | `/api/v1/mobile-app/releases/{release_id}` | `delete` |  | require_portal_admin; login |  |  |
| PATCH | `/api/v1/mobile-app/releases/{release_id}` | `update` |  | require_portal_admin; login | MobileAppReleaseUpdate | MobileAppReleaseResponse |
| GET | `/api/v1/mobile-app/releases/{release_id}/download` | `download` |  | login |  |  |
| GET | `/api/v1/organization/audit-logs` | `list_audit_logs` |  | require_tab_access(module=organization, subtab=audit_logs); login |  | list |
| GET | `/api/v1/organization/audit-logs/dashboard` | `audit_dashboard` |  | require_tab_access(module=organization, subtab=audit_logs); login |  | AuditDashboardResponse |
| GET | `/api/v1/organization/branches` | `list_branches` |  | _branch_reader; login |  | list |
| POST | `/api/v1/organization/branches` | `create_branch` |  | require_tab_action(module=organization, subtab=branches, action=create); login | BranchCreate | BranchResponse |
| DELETE | `/api/v1/organization/branches/{branch_id}` | `delete_branch` | Hard-deletes a plant only while nothing uses it. | require_tab_action(module=organization, subtab=branches, action=delete); login |  |  |
| GET | `/api/v1/organization/branches/{branch_id}` | `get_branch` |  | require_tab_action(module=organization, subtab=branches, action=view); login |  | BranchResponse |
| PATCH | `/api/v1/organization/branches/{branch_id}` | `update_branch` |  | require_tab_action(module=organization, subtab=branches, action=edit); login | BranchUpdate | BranchResponse |
| GET | `/api/v1/organization/branches/{branch_id}/addresses` | `list_branch_addresses` |  | require_tab_action(module=organization, subtab=branches, action=view); login |  | list |
| POST | `/api/v1/organization/branches/{branch_id}/addresses` | `create_branch_address` |  | require_tab_action(module=organization, subtab=branches, action=edit); login | BranchAddressCreate | BranchAddressResponse |
| DELETE | `/api/v1/organization/branches/{branch_id}/addresses/{address_id}` | `delete_branch_address` |  | require_tab_action(module=organization, subtab=branches, action=edit); login |  |  |
| PATCH | `/api/v1/organization/branches/{branch_id}/addresses/{address_id}` | `update_branch_address` |  | require_tab_action(module=organization, subtab=branches, action=edit); login | BranchAddressUpdate | BranchAddressResponse |
| GET | `/api/v1/organization/branches/{branch_id}/documents` | `list_branch_documents` |  | require_feature_action(module=organization, tab=branches, feature=documents, action=view); login |  | list |
| POST | `/api/v1/organization/branches/{branch_id}/documents` | `upload_branch_document` |  | require_feature_action(module=organization, tab=branches, feature=documents, action=create); login | Union, UploadFile, str | BranchDocumentResponse |
| DELETE | `/api/v1/organization/branches/{branch_id}/documents/{document_id}` | `delete_branch_document` |  | require_feature_action(module=organization, tab=branches, feature=documents, action=delete); login |  |  |
| GET | `/api/v1/organization/branches/{branch_id}/documents/{document_id}/content` | `get_branch_document_content` |  | require_feature_action(module=organization, tab=branches, feature=documents, action=export); login |  |  |
| GET | `/api/v1/organization/branches/{branch_id}/user-assignments` | `list_branch_user_assignments` |  | _assignment_access(action=view); login |  | list |
| POST | `/api/v1/organization/branches/{branch_id}/user-assignments` | `create_branch_user_assignment` |  | _assignment_access(action=edit); login | BranchUserAssignmentCreate | BranchUserAssignmentResponse |
| DELETE | `/api/v1/organization/branches/{branch_id}/user-assignments/{assignment_id}` | `delete_branch_user_assignment` |  | _assignment_access(action=edit); login |  |  |
| PATCH | `/api/v1/organization/branches/{branch_id}/user-assignments/{assignment_id}` | `update_branch_user_assignment` |  | _assignment_access(action=edit); login | BranchUserAssignmentUpdate | BranchUserAssignmentResponse |
| GET | `/api/v1/organization/company` | `get_company_info` | Single-tenant deployments keep exactly one companies row — this is the | require_tab_action(module=organization, subtab=info, action=view); login |  | CompanyResponse |
| PATCH | `/api/v1/organization/company` | `update_company_info` |  | require_tab_action(module=organization, subtab=info, action=edit); login | CompanyUpdate | CompanyResponse |
| POST | `/api/v1/organization/company` | `create_company_info` | One-time setup: creates the single companies row. Nothing else in this | require_tab_action(module=organization, subtab=info, action=edit); login | CompanyUpdate | CompanyResponse |
| GET | `/api/v1/organization/company/addresses` | `list_addresses` |  | require_tab_action(module=organization, subtab=info, action=view); login |  | list |
| POST | `/api/v1/organization/company/addresses` | `create_address` |  | require_tab_action(module=organization, subtab=info, action=edit); login | CompanyAddressCreate | CompanyAddressResponse |
| DELETE | `/api/v1/organization/company/addresses/{address_id}` | `delete_address` |  | require_tab_action(module=organization, subtab=info, action=edit); login |  |  |
| PATCH | `/api/v1/organization/company/addresses/{address_id}` | `update_address` |  | require_tab_action(module=organization, subtab=info, action=edit); login | CompanyAddressUpdate | CompanyAddressResponse |
| GET | `/api/v1/organization/company/contacts` | `list_contacts` |  | require_tab_action(module=organization, subtab=info, action=view); login |  | list |
| POST | `/api/v1/organization/company/contacts` | `create_contact` |  | require_tab_action(module=organization, subtab=info, action=edit); login | CompanyContactCreate | CompanyContactResponse |
| DELETE | `/api/v1/organization/company/contacts/{contact_id}` | `delete_contact` |  | require_tab_action(module=organization, subtab=info, action=edit); login |  |  |
| PATCH | `/api/v1/organization/company/contacts/{contact_id}` | `update_contact` |  | require_tab_action(module=organization, subtab=info, action=edit); login | CompanyContactUpdate | CompanyContactResponse |
| GET | `/api/v1/organization/company/documents` | `list_documents` |  | require_feature_action(module=organization, tab=info, feature=documents, action=view); login |  | list |
| POST | `/api/v1/organization/company/documents` | `upload_document` |  | require_feature_action(module=organization, tab=info, feature=documents, action=create); login | Union, UploadFile, str | CompanyDocumentResponse |
| DELETE | `/api/v1/organization/company/documents/{document_id}` | `delete_document` |  | require_feature_action(module=organization, tab=info, feature=documents, action=delete); login |  |  |
| GET | `/api/v1/organization/company/documents/{document_id}/content` | `get_document_content` |  | require_feature_action(module=organization, tab=info, feature=documents, action=export); login |  |  |
| GET | `/api/v1/organization/company/financial-years` | `list_financial_years` |  | require_feature_action(module=organization, tab=info, feature=financial_years, action=view); login |  | list |
| POST | `/api/v1/organization/company/financial-years` | `create_financial_year` |  | require_feature_action(module=organization, tab=info, feature=financial_years, action=edit); login | CompanyFinancialYearCreate | CompanyFinancialYearResponse |
| DELETE | `/api/v1/organization/company/financial-years/{fy_id}` | `delete_financial_year` |  | require_feature_action(module=organization, tab=info, feature=financial_years, action=edit); login |  |  |
| PATCH | `/api/v1/organization/company/financial-years/{fy_id}` | `update_financial_year` |  | require_feature_action(module=organization, tab=info, feature=financial_years, action=edit); login | CompanyFinancialYearUpdate | CompanyFinancialYearResponse |
| GET | `/api/v1/organization/company/partners` | `list_partners` |  | require_feature_action(module=organization, tab=info, feature=partners, action=view); login |  |  |
| PUT | `/api/v1/organization/company/partners` | `set_partners` |  | require_feature_action(module=organization, tab=info, feature=partners, action=edit); login | PartnersUpdate |  |
| PUT | `/api/v1/organization/company/partners/hierarchy` | `set_director_hierarchy` |  | require_feature_action(module=organization, tab=info, feature=partners, action=edit); login | DirectorHierarchyUpdate |  |
| DELETE | `/api/v1/organization/company/partners/{user_id}/signature` | `delete_partner_signature` |  | require_feature_action(module=organization, tab=info, feature=partners, action=edit); login |  |  |
| GET | `/api/v1/organization/company/partners/{user_id}/signature` | `get_partner_signature` |  | require_feature_action(module=organization, tab=info, feature=partners, action=view); login |  |  |
| PUT | `/api/v1/organization/company/partners/{user_id}/signature` | `set_partner_signature` |  | require_feature_action(module=organization, tab=info, feature=partners, action=edit); login | UploadFile |  |
| DELETE | `/api/v1/organization/company/stamp` | `delete_company_stamp` |  | require_feature_action(module=organization, tab=info, feature=partners, action=edit); login |  |  |
| GET | `/api/v1/organization/company/stamp` | `get_company_stamp` | The stamp image (PNG, transparent background) for the preview next to 'Upload stamp'. Onl… | require_feature_action(module=organization, tab=info, feature=partners, action=edit); login |  |  |
| PUT | `/api/v1/organization/company/stamp` | `set_company_stamp` | Upload or replace the company stamp (PNG or JPG up to 2 MB; the white background is made … | require_feature_action(module=organization, tab=info, feature=partners, action=edit); login | UploadFile |  |
| GET | `/api/v1/organization/company/stamp/info` | `get_company_stamp_info` | {has_stamp, width_px, height_px, original_filename, uploaded_at, uploaded_by_name} - no i… | require_feature_action(module=organization, tab=info, feature=partners, action=view); login |  |  |
| GET | `/api/v1/organization/cost-centers` | `list_cost_centers` |  | _cost_center_reader; login |  | list |
| POST | `/api/v1/organization/cost-centers` | `create_cost_center` |  | require_tab_action(module=organization, subtab=branches, action=edit); login | CostCenterCreate | CostCenterResponse |
| DELETE | `/api/v1/organization/cost-centers/{cost_center_id}` | `delete_cost_center` |  | require_tab_action(module=organization, subtab=branches, action=edit); login |  |  |
| PATCH | `/api/v1/organization/cost-centers/{cost_center_id}` | `update_cost_center` |  | require_tab_action(module=organization, subtab=branches, action=edit); login | CostCenterUpdate | CostCenterResponse |
| GET | `/api/v1/organization/delegations` | `list_delegations` |  | login |  |  |
| POST | `/api/v1/organization/delegations` | `create_delegation` |  | login | DelegationPayload |  |
| GET | `/api/v1/organization/delegations/mine` | `my_delegations` |  | login |  |  |
| POST | `/api/v1/organization/delegations/{delegation_id}/end` | `end_delegation` |  | login |  |  |
| GET | `/api/v1/organization/departments` | `list_departments` |  | _department_reader; login |  | list |
| POST | `/api/v1/organization/departments` | `create_department` |  | require_tab_action(module=organization, subtab=department, action=create); login | DepartmentCreate | DepartmentResponse |
| DELETE | `/api/v1/organization/departments/{department_id}` | `delete_department` |  | require_tab_action(module=organization, subtab=department, action=delete); login |  |  |
| PATCH | `/api/v1/organization/departments/{department_id}` | `update_department` |  | require_tab_action(module=organization, subtab=department, action=edit); login | DepartmentUpdate | DepartmentResponse |
| GET | `/api/v1/organization/departments/{department_id}/members` | `list_department_members` | Users belonging to this department for the tree view — linked by | require_tab_action(module=organization, subtab=department, action=view); login |  | list |
| POST | `/api/v1/organization/departments/{department_id}/members` | `add_department_member` | Membership is User.department_id (see list_department_members | require_tab_action(module=organization, subtab=department, action=edit); login | DepartmentAddMemberPayload | DepartmentMemberResponse |
| DELETE | `/api/v1/organization/departments/{department_id}/members/{user_id}` | `remove_department_member` | Removes membership by clearing the user's department field — does not | require_tab_action(module=organization, subtab=department, action=edit); login |  |  |
| PUT | `/api/v1/organization/departments/{department_id}/members/{user_id}/manager` | `set_member_manager` | Set who a department member reports to (User.reporting_manager_id). This | require_tab_action(module=organization, subtab=department, action=edit); login | DepartmentMemberManagerPayload | DepartmentMemberResponse |
| GET | `/api/v1/organization/security/sessions` | `live_sessions` | Signed-in sessions that are still valid (one row per device/browser). | require_tab_action(module=organization, subtab=security, action=view); login |  |  |
| POST | `/api/v1/organization/security/sessions/{session_id}/revoke` | `revoke_session` |  | require_tab_action(module=organization, subtab=security, action=edit); login |  |  |
| GET | `/api/v1/organization/security/settings` | `get_settings` |  | require_tab_action(module=organization, subtab=security, action=view); login |  |  |
| PUT | `/api/v1/organization/security/settings` | `save_settings` |  | require_tab_action(module=organization, subtab=security, action=edit); login | SecuritySettingsPayload |  |
| GET | `/api/v1/organization/security/sign-ins` | `sign_in_events` |  | require_tab_action(module=organization, subtab=security, action=view); login |  |  |
| POST | `/api/v1/organization/security/users/{user_id}/app-password-reset` | `send_app_password_reset` | Admin help for a user who can't reset their app password themselves: | require_tab_action(module=organization, subtab=security, action=edit); login |  |  |
| POST | `/api/v1/organization/security/users/{user_id}/revoke-all` | `revoke_all` |  | require_tab_action(module=organization, subtab=security, action=edit); login |  |  |
| GET | `/api/v1/organization/workflows` | `list_workflows` |  | require_tab_action(module=organization, subtab=workflows, action=view); login |  |  |
| GET | `/api/v1/organization/workflows/-/approves-in/role/{role_id}` | `approves_in_role` | Read-only: the workflow stages this role's holders approve in. | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| GET | `/api/v1/organization/workflows/-/approves-in/user/{user_id}` | `approves_in_user` | Read-only: the workflow stages this person can approve in, and the | require_tab_action(module=organization, subtab=users, action=view); login |  |  |
| GET | `/api/v1/organization/workflows/-/data-scope-models` | `data_scope_models` | Which record tables each module scopes (for the admin's reference). | require_tab_action(module=organization, subtab=workflows, action=view); login |  |  |
| GET | `/api/v1/organization/workflows/meta` | `workflow_meta` |  | require_tab_action(module=organization, subtab=workflows, action=view); login |  |  |
| GET | `/api/v1/organization/workflows/{key}` | `get_workflow` |  | require_tab_action(module=organization, subtab=workflows, action=view); login |  |  |
| PUT | `/api/v1/organization/workflows/{key}` | `save_workflow` |  | require_tab_action(module=organization, subtab=workflows, action=edit); login | WorkflowPayload |  |
| POST | `/api/v1/organization/workflows/{key}/check` | `check_workflow` | Dry-run the workflow as edited (not yet saved) against everyone who can | require_feature_action(module=organization, tab=workflows, feature=simulate, action=view); login | WorkflowPayload |  |
| GET | `/api/v1/organization/workflows/{key}/history` | `workflow_history` |  | require_feature_action(module=organization, tab=workflows, feature=history, action=view); login |  |  |
| POST | `/api/v1/organization/workflows/{key}/preview` | `preview_workflow` |  | require_feature_action(module=organization, tab=workflows, feature=simulate, action=view); login | PreviewPayload |  |
| POST | `/api/v1/organization/workflows/{key}/reset` | `reset_workflow` |  | require_feature_action(module=organization, tab=workflows, feature=reset, action=edit); login |  |  |
