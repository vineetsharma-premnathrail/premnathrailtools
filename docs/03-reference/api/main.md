# API reference: main

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


94 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/analytics/cockpit` | `cockpit` |  | login |  |  |
| GET | `/api/v1/assignee-rules/allowed` | `allowed` |  | login |  |  |
| POST | `/api/v1/auth/app-lock/forgot` | `forgot` |  | login |  |  |
| POST | `/api/v1/auth/app-lock/heartbeat` | `heartbeat` |  | login |  |  |
| POST | `/api/v1/auth/app-lock/lock` | `lock_now` |  | login |  |  |
| POST | `/api/v1/auth/app-lock/set` | `set_app_password` |  | login | SetPasswordPayload |  |
| GET | `/api/v1/auth/app-lock/status` | `lock_status` |  | login |  |  |
| POST | `/api/v1/auth/app-lock/unlock` | `unlock` |  | login | UnlockPayload |  |
| GET | `/api/v1/auth/callback` | `oauth_callback` | Handle Microsoft OAuth callback. The `state` must match the signed cookie | none declared (check the handler body) |  |  |
| POST | `/api/v1/auth/logout` | `logout` | Logout: revoke the refresh session server-side (so the refresh cookie | none declared (check the handler body) |  |  |
| GET | `/api/v1/auth/me` | `get_current_user_info` | Get current logged-in user info. | login |  | CurrentUserResponse |
| GET | `/api/v1/auth/microsoft-login` | `microsoft_login` | Redirect to Microsoft login. | none declared (check the handler body) |  |  |
| POST | `/api/v1/auth/refresh` | `refresh_session` | Mints a fresh short-lived access token from the long-lived refresh | none declared (check the handler body) |  |  |
| POST | `/api/v1/auth/teams-exchange` | `teams_exchange` | Exchange a one-time Teams auth code (issued by /callback for the popup | none declared (check the handler body) |  |  |
| POST | `/api/v1/auth/teams-token` | `teams_token_login` | Validate a Teams getAuthToken() SSO token and start a session directly | none declared (check the handler body) |  |  |
| GET | `/api/v1/feedback` | `list_feedback` |  | require_admin; login |  | list |
| POST | `/api/v1/feedback` | `submit_feedback` |  | login | FeedbackCreate | FeedbackResponse |
| GET | `/api/v1/feedback/unread-count` | `get_unread_count` |  | require_admin; login |  |  |
| PATCH | `/api/v1/feedback/{feedback_id}/read` | `mark_as_read` |  | require_admin; login |  | FeedbackResponse |
| GET | `/api/v1/home/summary` | `home_summary` |  | login |  |  |
| GET | `/api/v1/managed-documents/{entity_type}/{entity_id}` | `get_document` |  | login |  |  |
| POST | `/api/v1/managed-documents/{entity_type}/{entity_id}` | `create_document` |  | login |  |  |
| GET | `/api/v1/managed-documents/{entity_type}/{entity_id}/changes` | `get_document_changes` |  | login |  |  |
| GET | `/api/v1/managed-documents/{entity_type}/{entity_id}/docx` | `download_document_docx` |  | login |  |  |
| POST | `/api/v1/managed-documents/{entity_type}/{entity_id}/edit` | `open_document_for_edit` |  | login |  |  |
| POST | `/api/v1/managed-documents/{entity_type}/{entity_id}/upload` | `upload_document_docx` |  | login | UploadFile |  |
| GET | `/api/v1/modules` | `list_modules` | Any authenticated user can read the registry (used to render the | login |  | list |
| POST | `/api/v1/modules` | `create_module` |  | require_admin; login | ModuleCreate | ModuleResponse |
| PATCH | `/api/v1/modules/{module_id}` | `update_module` |  | require_admin; login | ModuleUpdate | ModuleResponse |
| GET | `/api/v1/notifications` | `list_notifications` |  | login |  |  |
| PATCH | `/api/v1/notifications/preferences` | `update_notification_preferences` | Turn the in-app bell + Teams activity push on/off for the current user. | login | NotificationPreferences |  |
| PATCH | `/api/v1/notifications/read-all` | `mark_all_read` |  | login |  |  |
| GET | `/api/v1/notifications/unread-count` | `get_unread_count` |  | login |  |  |
| PATCH | `/api/v1/notifications/{notification_id}/read` | `mark_as_read` |  | login |  |  |
| GET | `/api/v1/organization/grc/denials` | `denials` |  | require_tab_action(module=organization, subtab=monitor, action=view); login |  |  |
| GET | `/api/v1/organization/grc/denials/summary` | `denial_summary` |  | require_tab_action(module=organization, subtab=monitor, action=view); login |  |  |
| POST | `/api/v1/organization/grc/review-lines/{line_id}/decide` | `decide` |  | login | LineDecision |  |
| GET | `/api/v1/organization/grc/reviews` | `list_reviews` |  | require_tab_action(module=organization, subtab=access_reviews, action=view); login |  |  |
| POST | `/api/v1/organization/grc/reviews` | `create_review` |  | require_tab_action(module=organization, subtab=access_reviews, action=edit); login | ReviewCreate |  |
| GET | `/api/v1/organization/grc/reviews/my-lines` | `my_lines` | Lines waiting for the signed-in reviewer (a reporting manager) — no | login |  |  |
| GET | `/api/v1/organization/grc/reviews/{review_id}` | `review_detail` |  | require_tab_action(module=organization, subtab=access_reviews, action=view); login |  |  |
| POST | `/api/v1/organization/grc/reviews/{review_id}/close` | `close_review` |  | require_tab_action(module=organization, subtab=access_reviews, action=edit); login |  |  |
| GET | `/api/v1/organization/grc/sod/mitigations` | `list_mitigations` |  | require_tab_action(module=organization, subtab=grc, action=view); login |  |  |
| POST | `/api/v1/organization/grc/sod/mitigations` | `add_mitigation` |  | require_tab_action(module=organization, subtab=grc, action=edit); login | MitigationCreate |  |
| DELETE | `/api/v1/organization/grc/sod/mitigations/{mitigation_id}` | `delete_mitigation` |  | require_tab_action(module=organization, subtab=grc, action=edit); login |  |  |
| POST | `/api/v1/organization/grc/sod/preview` | `sod_preview` | Conflicts the planned roles / extra grants would ADD for the user — the | require_tab_action(module=organization, subtab=roles, action=view); login | SodPreview |  |
| GET | `/api/v1/organization/grc/sod/report` | `sod_report` |  | require_tab_action(module=organization, subtab=grc, action=view); login |  |  |
| GET | `/api/v1/organization/grc/sod/roles/{role_id}` | `sod_role` |  | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| GET | `/api/v1/organization/grc/sod/rules` | `sod_rules` |  | require_tab_action(module=organization, subtab=grc, action=view); login |  |  |
| GET | `/api/v1/organization/grc/users/{user_id}/validity` | `get_validity` |  | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| PUT | `/api/v1/organization/grc/users/{user_id}/validity` | `put_validity` |  | require_tab_action(module=organization, subtab=roles, action=edit); login | ValidityPayload |  |
| GET | `/api/v1/organization/monitor/errors` | `list_errors` |  | require_tab_action(module=organization, subtab=monitor, action=view); login |  |  |
| GET | `/api/v1/organization/monitor/errors/summary` | `error_summary` |  | require_tab_action(module=organization, subtab=monitor, action=view); login |  |  |
| GET | `/api/v1/organization/monitor/errors/{error_ref}` | `error_detail` |  | require_tab_action(module=organization, subtab=monitor, action=view); login |  |  |
| GET | `/api/v1/organization/monitor/jobs` | `list_jobs` |  | require_tab_action(module=organization, subtab=monitor, action=view); login |  |  |
| POST | `/api/v1/organization/monitor/jobs/{job_id}/run` | `run_job` |  | require_tab_action(module=organization, subtab=monitor, action=edit); login |  |  |
| GET | `/api/v1/organization/monitor/jobs/{job_id}/runs` | `job_runs` |  | require_tab_action(module=organization, subtab=monitor, action=view); login |  |  |
| POST | `/api/v1/presence/heartbeat` | `heartbeat` |  | login | HeartbeatPayload |  |
| GET | `/api/v1/presence/{resource_type}/{resource_id}` | `get_viewers` |  | login |  |  |
| GET | `/api/v1/refs/{ref}` | `resolve_ref` |  | login |  |  |
| GET | `/api/v1/roles` | `list_roles` |  | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| POST | `/api/v1/roles` | `create_role` |  | require_tab_action(module=organization, subtab=roles, action=create); login | RolePayload |  |
| GET | `/api/v1/roles/catalog` | `get_catalog` | Every module, its tabs (with group headings) and the actions each tab | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| GET | `/api/v1/roles/notification-events` | `notification_event_catalog` | Every notifiable event per module (label, trigger, permission needed to | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| DELETE | `/api/v1/roles/{role_id}` | `delete_role` |  | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| GET | `/api/v1/roles/{role_id}` | `get_role` |  | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| PATCH | `/api/v1/roles/{role_id}` | `update_role` |  | require_tab_action(module=organization, subtab=roles, action=edit); login | RolePayload |  |
| POST | `/api/v1/roles/{role_id}/copy` | `copy_role` |  | require_tab_action(module=organization, subtab=roles, action=create); login | RoleCopyPayload |  |
| PUT | `/api/v1/roles/{role_id}/users` | `set_role_members` | Replace who holds this role. | require_feature_action(module=organization, tab=roles, feature=members, action=edit); login | RoleMembersPayload |  |
| GET | `/api/v1/users` | `list_users` | List all users (admin only) — excludes shared mailboxes / external-domain | require_tab_action(module=organization, subtab=users, action=view); login |  | list |
| GET | `/api/v1/users/directory` | `list_user_directory` | Minimal active-user list (id/name/email) any signed-in user can read — | login |  | list |
| GET | `/api/v1/users/permissions/registry` | `get_permission_registry` | The full module/tab/action catalog the Permission Matrix UI renders — | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| POST | `/api/v1/users/sync-azure` | `sync_azure_users` | Pull every member from the Azure AD tenant into the local users table, | require_tab_action(module=organization, subtab=users, action=create); login |  | list |
| GET | `/api/v1/users/{user_id}` | `get_user` |  | require_tab_action(module=organization, subtab=users, action=view); login |  | UserResponse |
| PATCH | `/api/v1/users/{user_id}` | `update_user` | Update a user's name / approval flags (Users 'Edit'); the admin role itself stays admin-o… | require_tab_action(module=organization, subtab=users, action=edit); login | UserUpdate | UserResponse |
| PATCH | `/api/v1/users/{user_id}/activate` | `activate_user` | Reactivate a user account (Organization › Users 'Edit'). | require_tab_action(module=organization, subtab=users, action=edit); login |  | UserResponse |
| GET | `/api/v1/users/{user_id}/activity` | `list_user_activity` |  | require_feature_action(module=organization, tab=users, feature=activity, action=view); login |  | list |
| GET | `/api/v1/users/{user_id}/assignments` | `list_user_branch_assignments` | All of this user's branch assignments, across every branch — the | require_feature_action(module=organization, tab=users, feature=assignments, action=view); login |  | list |
| GET | `/api/v1/users/{user_id}/data-plants` | `get_user_data_plants` | Plants a "Multiple plants" data scope covers for this user, besides their own branch (alw… | require_feature_action(module=organization, tab=roles, feature=data_access, action=view); login |  |  |
| PUT | `/api/v1/users/{user_id}/data-plants` | `update_user_data_plants` | Set the plants of the "Multiple plants" scope from the Data Access tab. Stored as branch … | require_feature_action(module=organization, tab=roles, feature=data_access, action=edit); login | UserDataPlantsUpdate |  |
| GET | `/api/v1/users/{user_id}/data-scopes` | `get_user_data_scopes` | Per module: the user's personal override (if any) and the scope that applies. | require_feature_action(module=organization, tab=roles, feature=data_access, action=view); login |  |  |
| PUT | `/api/v1/users/{user_id}/data-scopes` | `update_user_data_scopes` |  | require_feature_action(module=organization, tab=roles, feature=data_access, action=edit); login | UserDataScopesUpdate |  |
| PATCH | `/api/v1/users/{user_id}/deactivate` | `deactivate_user` | Deactivate a user account (Organization › Users 'Edit'). | require_tab_action(module=organization, subtab=users, action=edit); login |  | UserResponse |
| GET | `/api/v1/users/{user_id}/documents` | `list_user_documents` |  | require_feature_action(module=organization, tab=users, feature=documents, action=view); login |  | list |
| POST | `/api/v1/users/{user_id}/documents` | `upload_user_document` |  | require_feature_action(module=organization, tab=users, feature=documents, action=create); login | Union, UploadFile, str | UserDocumentResponse |
| DELETE | `/api/v1/users/{user_id}/documents/{document_id}` | `delete_user_document` |  | require_feature_action(module=organization, tab=users, feature=documents, action=delete); login |  |  |
| GET | `/api/v1/users/{user_id}/documents/{document_id}/content` | `get_user_document_content` |  | require_feature_action(module=organization, tab=users, feature=documents, action=export); login |  |  |
| GET | `/api/v1/users/{user_id}/effective-permissions` | `get_user_effective_permissions` | Every grant this user effectively holds TODAY and where it comes from | require_tab_action(module=organization, subtab=roles, action=view); login |  |  |
| GET | `/api/v1/users/{user_id}/notification-overrides` | `get_user_notification_overrides` | The user's personal notification overrides (replace their roles' channels per event). | require_feature_action(module=organization, tab=roles, feature=notifications, action=view); login |  |  |
| PUT | `/api/v1/users/{user_id}/notification-overrides` | `update_user_notification_overrides` |  | require_feature_action(module=organization, tab=roles, feature=notifications, action=edit); login | UserNotificationOverridesUpdate |  |
| GET | `/api/v1/users/{user_id}/permission-history` | `list_user_permission_history` |  | require_feature_action(module=organization, tab=users, feature=activity, action=view); login |  | list |
| PATCH | `/api/v1/users/{user_id}/permissions` | `update_user_permissions` | Replace this user's EXTRA grants — the ones on top of their roles. | require_feature_action(module=organization, tab=roles, feature=extra_permissions, action=edit); login | UserPermissionsUpdate | UserResponse |
| PUT | `/api/v1/users/{user_id}/roles` | `update_user_roles` | Replace the roles this user holds. | require_feature_action(module=organization, tab=roles, feature=members, action=edit); login | UserRolesUpdate | UserResponse |
| GET | `/api/v1/users/{user_id}/sessions` | `list_user_sessions` |  | require_feature_action(module=organization, tab=users, feature=login_history, action=view); login |  | list |
