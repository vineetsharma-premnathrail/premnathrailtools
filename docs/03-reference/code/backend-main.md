# Code reference (backend): main

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/main/models/audit_log.py`

- class `AuditLog(Base)`: Generic polymorphic audit trail, shared across ERP entities via `entity_type`/`entity_id`.
- `request_context_fields(connection)`: ip_address/user_agent/api_source/session_id for the current request
- _1 private name(s) not listed_

### `app/modules/main/models/feedback.py`

- class `Feedback(Base)`: A free-text feedback/suggestion note submitted by a user from the

### `app/modules/main/models/grc.py`

Access governance (SAP PFUD / GRC equivalents) and Basis monitor tables.

- class `AccessValidity(Base)`: 
- class `AccessReview(Base)`: One recertification campaign (e.g. "2026-Q4").
- class `AccessReviewLine(Base)`: One role (or extra grant) one user holds, for their reviewer to keep or revoke.
- class `SodMitigation(Base)`: 
- class `PermissionDenial(Base)`: 
- class `JobRun(Base)`: 
- class `SystemErrorLog(Base)`: 

### `app/modules/main/models/idempotency_record.py`

- class `IdempotencyRecord(Base)`: One saving request per Idempotency-Key (app/middleware/idempotency.py).

### `app/modules/main/models/managed_document.py`

- class `ManagedDocument(Base, TimestampMixin)`: A system-generated Word document that people may edit before it goes
- class `ManagedDocumentEvent(Base)`: Portal-side actions on a ManagedDocument (generated, regenerated,

### `app/modules/main/models/module.py`

- class `Module(Base, TimestampMixin)`: 

### `app/modules/main/models/module_setting.py`

One admin-tuned value of a module setting (see app/core/settings_framework.py).

- class `ModuleSetting(Base, TimestampMixin)`: 

### `app/modules/main/models/notification.py`

- class `Notification(Base)`: An in-app notification for a specific user, generated as a side effect of

### `app/modules/main/models/role.py`

- class `Role(Base, TimestampMixin)`: A named bundle of Permission Matrix grants ("Store Keeper",

### `app/modules/main/models/user.py`

- class `User(Base, TimestampMixin)`: Portal user account. Authentication is Microsoft SSO only — see
  - `role_grants(self)`
  - `role_grant_lists(self)`
  - `effective_permissions(self)`
  - `invalidate_permissions(self)`
  - `get_apps(self)`

### `app/modules/main/models/user_document.py`

- class `UserDocument(Base, TimestampMixin)`: A document uploaded against a user (ID proof, offer letter, etc.),

### `app/modules/main/models/user_session.py`

- class `UserSession(Base)`: A refresh-token session, separate from the short-lived JWT access

### `app/modules/main/repositories/user.py`

- class `UserRepository()`: Database access layer for User model. No business logic here.
  - `create(self, email: str, name: str, azure_id: str \| None=None)`
  - `get_by_email(self, email: str)`
  - `get_by_id(self, user_id: int)`
  - `get_all(self, skip: int=0, limit: int=100)`
  - `update(self, user_id: int, **kwargs)`
  - `delete(self, user_id: int)`

### `app/modules/main/routes/analytics.py`

Management cockpit (SAP SAC / BW equivalent): cross-module KPIs along the

- `can_view_cockpit(user: User)`: 
- `compute_cockpit(db: Session, user: User)`: 
- `async cockpit(refresh: bool=False, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _11 private name(s) not listed_

### `app/modules/main/routes/app_lock.py`

App password lock screen (services/app_lock.py).

- class `SetPasswordPayload(BaseModel)`: 
- class `UnlockPayload(BaseModel)`: 
- `lock_status(request: Request, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `set_app_password(payload: SetPasswordPayload, request: Request, db: Session=Depends(get_db), user: User=Depen…`: 
- `unlock(payload: UnlockPayload, request: Request, db: Session=Depends(get_db), user: User=Depends(get_current_…`: 
- `lock_now(request: Request, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `heartbeat(request: Request, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async forgot(request: Request, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _1 private name(s) not listed_

### `app/modules/main/routes/assignee_rules.py`

Assign-to rules (core/assignee_rules.py): what the current user may pick

- `async allowed(key: str, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 

### `app/modules/main/routes/auth.py`

- `get_current_user(request: Request, db: Session=Depends(get_db))`: Dependency: authenticate via the session_token httponly cookie, then a
- `async microsoft_login(request: Request)`: Redirect to Microsoft login.
- `async oauth_callback(request: Request, code: str, state: str, db: Session=Depends(get_db))`: Handle Microsoft OAuth callback. The `state` must match the signed cookie
- `async teams_token_login(request: Request, db: Session=Depends(get_db))`: Validate a Teams getAuthToken() SSO token and start a session directly
- `async teams_exchange(request: Request)`: Exchange a one-time Teams auth code (issued by /callback for the popup
- `async get_current_user_info(user: User=Depends(get_current_user), db: Session=Depends(get_db))`: Get current logged-in user info.
- `async refresh_session(request: Request, db: Session=Depends(get_db))`: Mints a fresh short-lived access token from the long-lived refresh
- `async logout(request: Request, db: Session=Depends(get_db))`: Logout: revoke the refresh session server-side (so the refresh cookie
- _23 private name(s) not listed_

### `app/modules/main/routes/basis.py`

Organization › System Monitor: background jobs (SM37) and system errors

- `async list_jobs(db: Session=Depends(get_db), _user: User=Depends(_view))`: 
- `async job_runs(job_id: str, limit: int=50, db: Session=Depends(get_db), _user: User=Depends(_view))`: 
- `async run_job(job_id: str, db: Session=Depends(get_db), actor: User=Depends(_edit))`: 
- `async list_errors(days: int=7, path: str \| None=None, user_id: int \| None=None, q: str \| None=None, limit:…`: 
- `async error_summary(days: int=7, db: Session=Depends(get_db), _user: User=Depends(_view))`: 
- `async error_detail(error_ref: str, db: Session=Depends(get_db), _user: User=Depends(_view))`: 
- _3 private name(s) not listed_

### `app/modules/main/routes/documents.py`

Generic routes for editable Word documents of record (generate → edit in

- `async get_document(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depends(get_curr…`: 
- `async create_document(entity_type: str, entity_id: int, regenerate: bool=False, db: Session=Depends(get_db), …`: 
- `async get_document_changes(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async open_document_for_edit(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depend…`: 
- `async download_document_docx(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depend…`: 
- `async upload_document_docx(entity_type: str, entity_id: int, file: UploadFile=File(...), db: Session=Depends(…`: 
- _2 private name(s) not listed_

### `app/modules/main/routes/feedback.py`

- `async submit_feedback(payload: FeedbackCreate, db: Session=Depends(get_db), user: User=Depends(get_current_us…`: 
- `async get_unread_count(db: Session=Depends(get_db), _admin: User=Depends(require_admin))`: 
- `async list_feedback(db: Session=Depends(get_db), _admin: User=Depends(require_admin))`: 
- `async mark_as_read(feedback_id: int, db: Session=Depends(get_db), _admin: User=Depends(require_admin))`: 
- _1 private name(s) not listed_

### `app/modules/main/routes/grc.py`

Organization › Access Reviews / Access Risk (SoD) / denied-access trace,

- class `ValidityPayload(BaseModel)`: 
- `async get_validity(user_id: int, db: Session=Depends(get_db), _user: User=Depends(_roles_view))`: 
- `async put_validity(user_id: int, payload: ValidityPayload, db: Session=Depends(get_db), actor: User=Depends(_…`: 
- class `ReviewCreate(BaseModel)`: 
- class `LineDecision(BaseModel)`: 
- `async list_reviews(db: Session=Depends(get_db), _user: User=Depends(_review_view))`: 
- `async create_review(payload: ReviewCreate, db: Session=Depends(get_db), actor: User=Depends(_review_edit))`: 
- `async my_lines(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Lines waiting for the signed-in reviewer (a reporting manager) — no
- `async review_detail(review_id: int, db: Session=Depends(get_db), _user: User=Depends(_review_view))`: 
- `async close_review(review_id: int, db: Session=Depends(get_db), actor: User=Depends(_review_edit))`: 
- `async decide(line_id: int, payload: LineDecision, db: Session=Depends(get_db), user: User=Depends(get_current…`: 
- class `SodPreview(BaseModel)`: 
- class `MitigationCreate(BaseModel)`: 
- `async sod_rules(_user: User=Depends(_grc_view))`: 
- `async sod_report(db: Session=Depends(get_db), _user: User=Depends(_grc_view))`: 
- `async sod_preview(payload: SodPreview, db: Session=Depends(get_db), _user: User=Depends(_roles_view))`: Conflicts the planned roles / extra grants would ADD for the user — the
- `async sod_role(role_id: int, db: Session=Depends(get_db), _user: User=Depends(_roles_view))`: 
- `async list_mitigations(db: Session=Depends(get_db), _user: User=Depends(_grc_view))`: 
- `async add_mitigation(payload: MitigationCreate, db: Session=Depends(get_db), actor: User=Depends(_grc_edit))`: 
- `async delete_mitigation(mitigation_id: int, db: Session=Depends(get_db), actor: User=Depends(_grc_edit))`: 
- `async denials(user_id: int \| None=None, days: int=7, permission: str \| None=None, limit: int=300, db: Sessi…`: 
- `async denial_summary(days: int=7, db: Session=Depends(get_db), _user: User=Depends(_monitor_view))`: 
- _6 private name(s) not listed_

### `app/modules/main/routes/home.py`

GET /home/summary - the home screen's "needs attention" cards.

- `async home_summary(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _4 private name(s) not listed_

### `app/modules/main/routes/modules.py`

- `async list_modules(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Any authenticated user can read the registry (used to render the
- `async create_module(payload: ModuleCreate, db: Session=Depends(get_db), _admin: User=Depends(require_admin))`: 
- `async update_module(module_id: int, payload: ModuleUpdate, db: Session=Depends(get_db), _admin: User=Depends(…`: 

### `app/modules/main/routes/notifications.py`

- class `NotificationPreferences(BaseModel)`: 
- `async get_unread_count(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async list_notifications(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async mark_as_read(notification_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async mark_all_read(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async update_notification_preferences(payload: NotificationPreferences, db: Session=Depends(get_db), user: Us…`: Turn the in-app bell + Teams activity push on/off for the current user.

### `app/modules/main/routes/presence.py`

- class `HeartbeatPayload(BaseModel)`: 
- `async heartbeat(payload: HeartbeatPayload, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async get_viewers(resource_type: str, resource_id: int, db: Session=Depends(get_db), user: User=Depends(get_c…`: 
- _3 private name(s) not listed_

### `app/modules/main/routes/refs.py`

Turns a signed record reference from a page URL back into the record id

- `async resolve_ref(ref: str, _user: User=Depends(get_current_user))`: 

### `app/modules/main/routes/roles.py`

Organization › Role & Permissions: roles (named bundles of Permission

- class `RolePayload(BaseModel)`: 
- class `RoleMembersPayload(BaseModel)`: 
- class `RoleCopyPayload(BaseModel)`: 
- `validate_grants(grants: list[str], actor: User, dropped: list[str] \| None=None)`: Reject unknown ids, and stop a non-admin role manager from handing out
- `notify_access_changed(db: Session, users, actor: User \| None, why: str)`: Bell to each person whose access just changed (direct notification
- `validate_scopes(scopes: dict[str, str])`: Keep the scopes set for real modules. A module left blank gets
- `validate_scope_escalation(scopes: dict[str, str], actor: User, old: dict[str, str] \| None=None)`: No privilege escalation through data access either: a non-admin may
- `ensure_visibility_not_self_loosened(actor: User, role: Role \| None, is_default: bool, old: dict, new: dict)`: A non-admin may not change the visibility rules of a role they hold
- `async get_catalog(_user: User=Depends(_can_view))`: Every module, its tabs (with group headings) and the actions each tab
- `async notification_event_catalog(_user: User=Depends(_can_view))`: Every notifiable event per module (label, trigger, permission needed to
- `async list_roles(db: Session=Depends(get_db), _user: User=Depends(_can_view))`: 
- `async get_role(role_id: int, db: Session=Depends(get_db), _user: User=Depends(_can_view))`: 
- `async create_role(payload: RolePayload, db: Session=Depends(get_db), actor: User=Depends(_can_create))`: 
- `async update_role(role_id: int, payload: RolePayload, background_tasks: BackgroundTasks, db: Session=Depends(…`: 
- `async copy_role(role_id: int, payload: RoleCopyPayload, db: Session=Depends(get_db), actor: User=Depends(_can…`: 
- `async delete_role(role_id: int, db: Session=Depends(get_db), actor: User=Depends(_can_view))`: 
- `async set_role_members(role_id: int, payload: RoleMembersPayload, background_tasks: BackgroundTasks, db: Sess…`: Replace who holds this role.
- _12 private name(s) not listed_

### `app/modules/main/routes/users.py`

- `require_admin(user: User=Depends(get_current_user))`: Dependency: only allow admin roles through.
- `to_response(user: User, db: Session \| None=None)`: Serialize a User row, computing `apps` from role + assigned_apps
- `async list_users(skip: int=Query(0, ge=0), limit: int=Query(1000, ge=1, le=5000), db: Session=Depends(get_db)…`: List all users (admin only) — excludes shared mailboxes / external-domain
- `async list_user_directory(db: Session=Depends(get_db), _user: User=Depends(get_current_user))`: Minimal active-user list (id/name/email) any signed-in user can read —
- `async get_permission_registry(_user: User=Depends(require_tab_action('organization', 'roles', 'view')))`: The full module/tab/action catalog the Permission Matrix UI renders —
- `async get_user(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('organizatio…`: 
- `async list_user_branch_assignments(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_fea…`: All of this user's branch assignments, across every branch — the
- `async update_user_permissions(user_id: int, payload: UserPermissionsUpdate, db: Session=Depends(get_db), admi…`: Replace this user's EXTRA grants — the ones on top of their roles.
- `async update_user_roles(user_id: int, payload: UserRolesUpdate, background_tasks: BackgroundTasks, db: Sessio…`: Replace the roles this user holds.
- class `UserDataScopesUpdate(BaseModel)`: 
- `async get_user_data_scopes(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_act…`: Per module: the user's personal override (if any) and the scope that applies.
- `async update_user_data_scopes(user_id: int, payload: UserDataScopesUpdate, db: Session=Depends(get_db), admin…`: 
- class `UserDataPlantsUpdate(BaseModel)`: 
- `async get_user_data_plants(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_act…`: Plants a "Multiple plants" data scope covers for this user, besides their own branch (always includ…
- `async update_user_data_plants(user_id: int, payload: UserDataPlantsUpdate, db: Session=Depends(get_db), admin…`: Set the plants of the "Multiple plants" scope from the Data Access tab. Stored as branch assignments
- class `UserNotificationOverridesUpdate(BaseModel)`: 
- `async get_user_notification_overrides(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_…`: The user's personal notification overrides (replace their roles' channels per event).
- `async update_user_notification_overrides(user_id: int, payload: UserNotificationOverridesUpdate, db: Session=…`: 
- `async get_user_effective_permissions(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_t…`: Every grant this user effectively holds TODAY and where it comes from
- `async list_user_permission_history(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_fea…`: 
- `async list_user_sessions(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_actio…`: 
- `async list_user_activity(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_actio…`: 
- `async list_user_documents(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_acti…`: 
- `async upload_user_document(user_id: int, file: UploadFile=File(...), document_type: str=Form(...), document_n…`: 
- `async get_user_document_content(user_id: int, document_id: int, db: Session=Depends(get_db), _user: User=Depe…`: 
- `async delete_user_document(user_id: int, document_id: int, db: Session=Depends(get_db), _user: User=Depends(r…`: 
- `async update_user(user_id: int, payload: UserUpdate, db: Session=Depends(get_db), admin: User=Depends(require…`: Update a user's name / approval flags (Users 'Edit'); the admin role itself stays admin-only.
- `async deactivate_user(user_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), admin: Us…`: Deactivate a user account (Organization › Users 'Edit').
- `async activate_user(user_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), admin: User…`: Reactivate a user account (Organization › Users 'Edit').
- `async sync_azure_users(db: Session=Depends(get_db), _user: User=Depends(require_tab_action('organization', 'u…`: Pull every member from the Azure AD tenant into the local users table,
- _8 private name(s) not listed_

### `app/modules/main/schemas/auth.py`

- class `TokenResponse(BaseModel)`: Response after successful login.
- class `CurrentUserResponse(BaseModel)`: Current logged-in user info.

### `app/modules/main/schemas/feedback.py`

- class `FeedbackCreate(BaseModel)`: Schema for submitting feedback/a suggestion (POST request body).
  - `strip_and_require_content(cls, value: str)`
- class `FeedbackResponse(BaseModel)`: Schema for feedback API response, as seen by an admin. Always built

### `app/modules/main/schemas/module.py`

- class `ModuleCreate(BaseModel)`: 
- class `ModuleUpdate(BaseModel)`: 
- class `ModuleResponse(BaseModel)`: 

### `app/modules/main/schemas/user.py`

- class `UserCreate(BaseModel)`: Schema for creating a new user (POST request body).
- class `UserUpdate(BaseModel)`: Schema for updating user details (PUT request body).
- class `UserHRUpdate(BaseModel)`: HR-owned profile fields — separate from UserUpdate since these are
- class `UserResponse(BaseModel)`: Schema for user API response (what the API returns).
- class `UserPermissionsUpdate(BaseModel)`: 
- class `UserRolesUpdate(BaseModel)`: 
- class `UserSessionResponse(BaseModel)`: 
- class `UserActivityResponse(BaseModel)`: 
- class `UserDocumentResponse(BaseModel)`: 

### `app/modules/main/services/app_lock.py`

App password — a portal lock on top of Microsoft sign-in.

- `hash_password(raw: str)`: 
- `verify_password(raw: str, stored: str \| None)`: 
- `policy(db: Session)`: 
- `session_state(db: Session, session: UserSession, pol: dict \| None=None)`: The session's lock state, applying the idle lock: an unlocked session
- `enforce(request: Request, db: Session, user: User, session: UserSession)`: Called by get_current_user for every sign-in session: 423 while the
- `heartbeat(db: Session, session: UserSession)`: The page reports real activity (mouse / keys) even when the person makes
- `status(db: Session, user: User, session: UserSession \| None)`: 
- `mask_email(email: str \| None)`: 
- `set_password(db: Session, user: User, session: UserSession, new: str, current: str \| None, request: Request)`: First-time set, a reset after the emailed temporary password, or a
- `unlock(db: Session, user: User, session: UserSession, password: str, request: Request)`: Unlock with the app password, or with the emailed temporary password
- `lock(db: Session, session: UserSession)`: 
- `issue_temp_password(db: Session, user: User, request: Request \| None, *, by: User \| None=None)`: Make a one-time temporary password (valid TEMP_VALID_MINUTES) and
- `temp_password_email(user: User, temp: str)`: 
- `async send_temp_password(db: Session, user: User, request: Request \| None, *, by: User \| None=None)`: Issue + email a temporary password. Returns the masked address; raises
- _5 private name(s) not listed_

### `app/modules/main/services/azure_sync.py`

Azure AD (Entra) → local users sync.

- `is_syncable_azure_user(email: str)`: False for accounts outside our own tenant domain (guests/partners) or
- `azure_may_reactivate(db: Session, user_id: int)`: Re-activation by the Azure sync is opt-in (C-10): an inactive user is
- `apply_azure_sync(db: Session, azure_users: list[dict], admin_ids: set \| list)`: Upsert Graph users into `users`, resolve managers, link branch/department,
- `async run_azure_sync(db: Session)`: Fetch the tenant from Microsoft Graph and apply it. Raises on Graph errors.
- `run_azure_sync_job()`: APScheduler entry point (nightly, see app/main.py). Logs the real Graph

### `app/modules/main/services/basis_log.py`

Basis logs: SU53 denied-request trace and SM21/ST22 system error log.

- `permission_key_from_detail(detail)`: 
- `reset_rate_limiter()`: 
- `record_denial(method: str, path: str, detail, user_id: int \| None, permission_key: str \| None=None)`: 
- `new_error_ref()`: 
- `record_error(error_ref: str, request, exc: Exception, user_id: int \| None)`: 
- `prune(days: int=90)`: Delete denials and system errors older than `days`; returns rows removed.
- _1 private name(s) not listed_

### `app/modules/main/services/grc.py`

Access governance: validity dates (PFUD), access recertification (GRC UAR)

- `today()`: Today in India (the company's day), whatever timezone the server runs in —
- `inactive_access(user)`: (role ids, extra grants) of `user` that are outside their validity
- `active_role_names(db: Session, user)`: Names of the roles that really give `user` something today: their own
- `access_sources(db: Session, user)`: Every place `user`'s access comes from, with whether it gives anything
- `validity_rows(db: Session, user_id: int)`: 
- `set_validity(db: Session, target: User, actor: User, kind: str, role_id: int \| None, permission: str \| None…`: Set (or clear, when both dates are empty) the validity window of one of
- `remove_access(db: Session, target: User, kind: str, role_id: int \| None, permission: str \| None, actor: Use…`: Take one role / extra grant away from `target` (expiry or review revoke).
- `expire_access(db: Session)`: Daily (PFUD): remove every role / extra grant whose valid_to has
- `start_review(db: Session, actor: User, period: str, due_date: date \| None)`: Create a campaign: one line per role / extra grant of every active
- `can_manage_reviews(user: User)`: 
- `decide_line(db: Session, line: AccessReviewLine, actor: User, decision: str, comment: str \| None)`: 
- `remind_reviewers(db: Session)`: Daily: remind reviewers of undecided lines in an open review that is
- `active_mitigations(db: Session, user_id: int)`: 
- `user_conflicts(db: Session, user: User)`: 
- `sod_report(db: Session)`: 
- `permissions_after(db: Session, role_ids: list[int] \| None, extras: list[str] \| None, target: User)`: 
- `new_conflicts(db: Session, target: User, after: set[str])`: Conflicts the change would introduce that the user doesn't already have
- `check_assignment(db: Session, target: User, actor: User, after: set[str], reason: str \| None, valid_to: date…`: Block a change that adds a HIGH-risk SoD conflict unless a mitigation
- `rule_title(rule_id: str)`: 
- _4 private name(s) not listed_

### `app/modules/main/services/managed_documents.py`

Generate → edit in Word Online workflow for system-generated documents

- class `DocumentTarget()`: One record's document, as its module describes it.
- class `DocumentAdapter()`: 
- `register(adapter: DocumentAdapter)`: 
- `adapter_for(entity_type: str)`: 
- `sharepoint_folder(*parts: str)`: 
- `safe_filename(value: str)`: 
- `active_for_revision(db: Session, entity_type: str, entity_id: int, revision: int)`: The Word document that is the document of record for this revision, if any.
- `async pdf_of_record(db: Session, entity_type: str, entity_id: int, revision: int, render: Callable[[], bytes])`: For a module's own "Download PDF": the Word document (edits included)
- `async docx_of_record(db: Session, entity_type: str, entity_id: int, revision: int, render: Callable[[], bytes…`: 
- `async build_bytes(target: DocumentTarget)`: 
- `get_active(db: Session, entity_type: str, entity_id: int)`: 
- `async generate(db: Session, *, entity_type: str, entity_id: int, source_revision: int, title: str, folder: st…`: Create the Word draft for the entity's current revision. With
- `async open_for_edit(db: Session, doc: ManagedDocument, user: User)`: Grant this user edit rights on the file (once) and return the Word
- `async upload_revision(db: Session, doc: ManagedDocument, data: bytes, user: User)`: Offline fallback: someone edited a downloaded copy — it goes back in
- `async current_pdf(doc: ManagedDocument)`: The latest Word version rendered to PDF by SharePoint.
- `async changes(doc: ManagedDocument)`: What people changed in Word since the system last built the file
- `async current_docx(doc: ManagedDocument)`: 
- `async state(db: Session, doc: ManagedDocument \| None, current_revision: int)`: Everything the UI needs: staleness and one merged history —
- _3 private name(s) not listed_

### `app/modules/main/services/user.py`

- class `UserService()`: Business logic layer for User. Uses repository for database access.
  - `create_user(self, user_data: UserCreate, azure_id: str \| None=None)`
  - `get_user_by_id(self, user_id: int)`
  - `get_user_by_email(self, email: str)`
  - `list_users(self, skip: int=0, limit: int=100)`
  - `update_user(self, user_id: int, user_data: UserUpdate)`
  - `delete_user(self, user_id: int)`

