# Code reference (backend): organization

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/organization/models/approval.py`

Central approval engine tables (Organization › Workflows).

- class `ApprovalWorkflow(Base, TimestampMixin)`: 
- class `ApprovalWorkflowStage(Base)`: 
- class `ApprovalRequest(Base, TimestampMixin)`: 
- class `ApprovalRequestStep(Base)`: One approver slot of one stage. `approver_id` is who the rule resolved
- class `ApprovalDelegation(Base, TimestampMixin)`: While active (today within start..end), the delegate may decide any
- class `OrganizationSetting(Base, TimestampMixin)`: Key/value settings of the Organization admin (security policy etc.).

### `app/modules/organization/models/branch.py`

- class `Branch(Base, TimestampMixin)`: Branch = "Plant" in the UI. Column names stayed as `branch*`/`Branch`

### `app/modules/organization/models/branch_address.py`

- class `BranchAddress(Base, TimestampMixin)`: 

### `app/modules/organization/models/branch_document.py`

- class `BranchDocument(Base, TimestampMixin)`: A license, certificate, registration, or compliance record uploaded

### `app/modules/organization/models/branch_user_assignment.py`

- class `BranchUserAssignment(Base, TimestampMixin)`: Assigns a user to a branch with a role/access level for that

### `app/modules/organization/models/company.py`

- class `Company(Base, TimestampMixin)`: 

### `app/modules/organization/models/company_address.py`

- class `CompanyAddress(Base, TimestampMixin)`: 

### `app/modules/organization/models/company_contact.py`

- class `CompanyContact(Base, TimestampMixin)`: 

### `app/modules/organization/models/company_document.py`

- class `CompanyDocument(Base, TimestampMixin)`: A license, certificate, registration, or compliance record uploaded

### `app/modules/organization/models/company_financial_year.py`

- class `CompanyFinancialYear(Base, TimestampMixin)`: 

### `app/modules/organization/models/company_stamp.py`

- class `CompanyStamp(Base)`: The company stamp image (2026-12-02), set in Organization › Info.

### `app/modules/organization/models/cost_center.py`

- class `CostCenter(Base, TimestampMixin)`: 

### `app/modules/organization/models/department.py`

- class `Department(Base, TimestampMixin)`: Department master. Replaces the free-text `User.department` string as

### `app/modules/organization/models/mobile_app_release.py`

- class `MobileAppRelease(Base, TimestampMixin)`: One published version of the private Android app (APK).

### `app/modules/organization/models/partner_signature.py`

- class `PartnerSignature(Base)`: A Partner's signature image (owner, 2026-12-01), set in Organization › Info › Partners.

### `app/modules/organization/models/profit_center.py`

Profit centre master (SAP KE51 / KE52 / KE53).

- class `ProfitCenter(Base, TimestampMixin)`: 

### `app/modules/organization/routes/approval_mail.py`

Approve / Reject from the approval email (2026-10-27).

- `approval_email_page(t: str=Query(''), d: str \| None=Query(None), db: Session=Depends(get_db))`: 
- `approval_email_decide(t: str=Form(''), decision: str=Form(''), comment: str=Form(''), db: Session=Depends(get…`: 
- _5 private name(s) not listed_

### `app/modules/organization/routes/audit_log.py`

- `async list_audit_logs(module_key: str \| None=Query(None), action: str \| None=Query(None), entity_type: str …`: 
- `async audit_dashboard(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('organization', 'au…`: 
- _4 private name(s) not listed_

### `app/modules/organization/routes/branch.py`

- `async list_branches(db: Session=Depends(get_db), _user: User=Depends(_branch_reader))`: 
- `async create_branch(payload: BranchCreate, db: Session=Depends(get_db), _user: User=Depends(require_tab_actio…`: 
- `async get_branch(branch_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('organiz…`: 
- `async update_branch(branch_id: int, payload: BranchUpdate, db: Session=Depends(get_db), _user: User=Depends(r…`: 
- `async delete_branch(branch_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('orga…`: Hard-deletes a plant only while nothing uses it.
- `async list_branch_addresses(branch_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_acti…`: 
- `async create_branch_address(branch_id: int, payload: BranchAddressCreate, db: Session=Depends(get_db), _user:…`: 
- `async update_branch_address(branch_id: int, address_id: int, payload: BranchAddressUpdate, db: Session=Depend…`: 
- `async delete_branch_address(branch_id: int, address_id: int, db: Session=Depends(get_db), _user: User=Depends…`: 
- `async list_branch_user_assignments(branch_id: int, db: Session=Depends(get_db), _user: User=Depends(_assignme…`: 
- `async create_branch_user_assignment(branch_id: int, payload: BranchUserAssignmentCreate, db: Session=Depends(…`: 
- `async update_branch_user_assignment(branch_id: int, assignment_id: int, payload: BranchUserAssignmentUpdate, …`: 
- `async delete_branch_user_assignment(branch_id: int, assignment_id: int, db: Session=Depends(get_db), _user: U…`: 
- `async list_branch_documents(branch_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_…`: 
- `async upload_branch_document(branch_id: int, file: UploadFile=File(...), document_type: str=Form(...), docume…`: 
- `async get_branch_document_content(branch_id: int, document_id: int, db: Session=Depends(get_db), _user: User=…`: 
- `async delete_branch_document(branch_id: int, document_id: int, db: Session=Depends(get_db), _user: User=Depen…`: 
- _11 private name(s) not listed_

### `app/modules/organization/routes/company.py`

- `async get_company_info(db: Session=Depends(get_db), _user: User=Depends(require_tab_action('organization', 'i…`: Single-tenant deployments keep exactly one companies row — this is the
- `async create_company_info(payload: CompanyUpdate, db: Session=Depends(get_db), _user: User=Depends(require_ta…`: One-time setup: creates the single companies row. Nothing else in this
- `async update_company_info(payload: CompanyUpdate, background_tasks: BackgroundTasks, db: Session=Depends(get_…`: 
- class `PartnersUpdate(BaseModel)`: 
- `async list_partners(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('organization', '…`: 
- `async set_partners(payload: PartnersUpdate, background_tasks: BackgroundTasks, db: Session=Depends(get_db), u…`: 
- class `DirectorLine(BaseModel)`: 
- class `DirectorHierarchyUpdate(BaseModel)`: 
- `async set_director_hierarchy(payload: DirectorHierarchyUpdate, db: Session=Depends(get_db), user: User=Depend…`: 
- `async get_partner_signature(user_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_act…`: 
- `async set_partner_signature(user_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: User…`: 
- `async delete_partner_signature(user_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_…`: 
- `async get_company_stamp_info(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('organiz…`: {has_stamp, width_px, height_px, original_filename, uploaded_at, uploaded_by_name} - no image.
- `async get_company_stamp(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('organization…`: The stamp image (PNG, transparent background) for the preview next to 'Upload stamp'. Only whoever …
- `async set_company_stamp(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(require_f…`: Upload or replace the company stamp (PNG or JPG up to 2 MB; the white background is made transparen…
- `async delete_company_stamp(db: Session=Depends(get_db), user: User=Depends(require_feature_action('organizati…`: 
- `async list_addresses(db: Session=Depends(get_db), _user: User=Depends(require_tab_action('organization', 'inf…`: 
- `async create_address(payload: CompanyAddressCreate, db: Session=Depends(get_db), _user: User=Depends(require_…`: 
- `async update_address(address_id: int, payload: CompanyAddressUpdate, db: Session=Depends(get_db), _user: User…`: 
- `async delete_address(address_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('or…`: 
- `async list_contacts(db: Session=Depends(get_db), _user: User=Depends(require_tab_action('organization', 'info…`: 
- `async create_contact(payload: CompanyContactCreate, db: Session=Depends(get_db), _user: User=Depends(require_…`: 
- `async update_contact(contact_id: int, payload: CompanyContactUpdate, db: Session=Depends(get_db), _user: User…`: 
- `async delete_contact(contact_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('or…`: 
- `async list_financial_years(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('organizat…`: 
- `async create_financial_year(payload: CompanyFinancialYearCreate, background_tasks: BackgroundTasks, db: Sessi…`: 
- `async update_financial_year(fy_id: int, payload: CompanyFinancialYearUpdate, background_tasks: BackgroundTask…`: 
- `async delete_financial_year(fy_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_acti…`: 
- `async list_documents(db: Session=Depends(get_db), _user: User=Depends(require_feature_action('organization', …`: 
- `async upload_document(file: UploadFile=File(...), document_type: str=Form(...), document_name: str=Form(...),…`: 
- `async get_document_content(document_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature…`: 
- `async delete_document(document_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_acti…`: 
- _12 private name(s) not listed_

### `app/modules/organization/routes/cost_center.py`

- `async list_cost_centers(branch_id: int \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(…`: 
- `async create_cost_center(payload: CostCenterCreate, db: Session=Depends(get_db), _user: User=Depends(require_…`: 
- `async update_cost_center(cost_center_id: int, payload: CostCenterUpdate, db: Session=Depends(get_db), _user: …`: 
- `async delete_cost_center(cost_center_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_ac…`: 
- _2 private name(s) not listed_

### `app/modules/organization/routes/delegations.py`

Organization › Delegations: hand your approvals to someone while you're away.

- class `DelegationPayload(BaseModel)`: 
- `async my_delegations(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async list_delegations(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async create_delegation(payload: DelegationPayload, db: Session=Depends(get_db), user: User=Depends(get_curre…`: 
- `async end_delegation(delegation_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _3 private name(s) not listed_

### `app/modules/organization/routes/department.py`

- `async list_departments(branch_id: int \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(_…`: 
- `async create_department(payload: DepartmentCreate, db: Session=Depends(get_db), _user: User=Depends(require_t…`: 
- `async list_department_members(department_id: int, db: Session=Depends(get_db), _user: User=Depends(require_ta…`: Users belonging to this department for the tree view — linked by
- `async add_department_member(department_id: int, payload: DepartmentAddMemberPayload, db: Session=Depends(get_…`: Membership is User.department_id (see list_department_members
- `async set_member_manager(department_id: int, user_id: int, payload: DepartmentMemberManagerPayload, db: Sessi…`: Set who a department member reports to (User.reporting_manager_id). This
- `async remove_department_member(department_id: int, user_id: int, db: Session=Depends(get_db), _user: User=Dep…`: Removes membership by clearing the user's department field — does not
- `async update_department(department_id: int, payload: DepartmentUpdate, db: Session=Depends(get_db), _user: Us…`: 
- `async delete_department(department_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_acti…`: 
- _9 private name(s) not listed_

### `app/modules/organization/routes/desktop_app.py`

Windows app installer: details + download link (any signed-in user), upload

- class `UploadStart(BaseModel)`: 
- class `UploadComplete(BaseModel)`: 
- `info(db: Session=Depends(get_db), _user: User=Depends(get_current_user))`: 
- `async download_link(db: Session=Depends(get_db), _user: User=Depends(get_current_user))`: A short-lived link straight to the file in SharePoint (about 1 hour).
- `async upload_session(payload: UploadStart, _admin_user: User=Depends(_admin))`: 
- `async complete(payload: UploadComplete, db: Session=Depends(get_db), admin: User=Depends(_admin))`: 
- _1 private name(s) not listed_

### `app/modules/organization/routes/mobile_app.py`

Android app versions (Organization › Mobile App) - owner 2026-11-12.

- `require_portal_admin(user: User=Depends(get_current_user))`: 
- `latest(db: Session=Depends(get_db), _user: User=Depends(get_current_user))`: 
- `async download(release_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `list_releases(db: Session=Depends(get_db), _admin: User=Depends(require_portal_admin))`: 
- `async publish(file: UploadFile=File(...), version_name: str=Form(...), version_code: int=Form(...), notes: st…`: 
- `update(release_id: int, payload: MobileAppReleaseUpdate, db: Session=Depends(get_db), admin: User=Depends(req…`: 
- `async delete(release_id: int, db: Session=Depends(get_db), admin: User=Depends(require_portal_admin))`: 
- _1 private name(s) not listed_

### `app/modules/organization/routes/security.py`

Organization › Security & Sessions: session policy, live sessions with

- class `SecuritySettingsPayload(BaseModel)`: 
- `async get_settings(db: Session=Depends(get_db), _user: User=Depends(_can_view))`: 
- `async save_settings(payload: SecuritySettingsPayload, db: Session=Depends(get_db), actor: User=Depends(_can_e…`: 
- `async live_sessions(user_id: int \| None=None, db: Session=Depends(get_db), _user: User=Depends(_can_view))`: Signed-in sessions that are still valid (one row per device/browser).
- `async revoke_session(session_id: int, db: Session=Depends(get_db), actor: User=Depends(_can_edit))`: 
- `async revoke_all(user_id: int, db: Session=Depends(get_db), actor: User=Depends(_can_edit))`: 
- `async send_app_password_reset(user_id: int, request: Request, db: Session=Depends(get_db), actor: User=Depend…`: Admin help for a user who can't reset their app password themselves:
- `async sign_in_events(user_id: int \| None=None, failed_only: bool=False, limit: int=200, db: Session=Depends(…`: 
- _1 private name(s) not listed_

### `app/modules/organization/routes/workflows.py`

Organization › Approval Workflows (definitions) and the central approval

- class `StagePayload(BaseModel)`: 
- class `WorkflowPayload(BaseModel)`: 
- class `PreviewPayload(BaseModel)`: 
- class `DecisionPayload(BaseModel)`: 
- class `CancelPayload(BaseModel)`: 
- class `ReassignPayload(BaseModel)`: 
- `async workflow_meta(db: Session=Depends(get_db), _user: User=Depends(_can_view))`: 
- `async list_workflows(db: Session=Depends(get_db), _user: User=Depends(_can_view))`: 
- `async get_workflow(key: str, db: Session=Depends(get_db), _user: User=Depends(_can_view))`: 
- `async save_workflow(key: str, payload: WorkflowPayload, background_tasks: BackgroundTasks, db: Session=Depend…`: 
- `async reset_workflow(key: str, background_tasks: BackgroundTasks, db: Session=Depends(get_db), actor: User=De…`: 
- `async preview_workflow(key: str, payload: PreviewPayload, db: Session=Depends(get_db), _user: User=Depends(re…`: 
- `async check_workflow(key: str, payload: WorkflowPayload, db: Session=Depends(get_db), user: User=Depends(requ…`: Dry-run the workflow as edited (not yet saved) against everyone who can
- `async workflow_history(key: str, db: Session=Depends(get_db), _user: User=Depends(require_feature_action('org…`: 
- `async approves_in_role(role_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('org…`: Read-only: the workflow stages this role's holders approve in.
- `async approves_in_user(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('org…`: Read-only: the workflow stages this person can approve in, and the
- `async data_scope_models(_user: User=Depends(_can_view))`: Which record tables each module scopes (for the admin's reference).
- `async approval_types(_user: User=Depends(get_current_user))`: Document types that go through approval (labels only) — for delegation pickers.
- `async approval_inbox(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async my_approval_requests(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async returned_to_me(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: My requests returned for changes and not yet submitted again (dashboard › Needs your action).
- `async decided_by_me(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async entity_approval_status(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depend…`: 
- `async decide_request(request_id: int, payload: DecisionPayload, db: Session=Depends(get_db), user: User=Depen…`: 
- `async reassign_request_step(request_id: int, step_id: int, payload: ReassignPayload, db: Session=Depends(get_…`: Admin hands one open approval step to another person; the admin never decides it.
- `async cancel_request(request_id: int, payload: CancelPayload, db: Session=Depends(get_db), user: User=Depends…`: 
- _6 private name(s) not listed_

### `app/modules/organization/schemas/audit_log.py`

- class `AuditLogResponse(BaseModel)`: 
- class `AuditDashboardResponse(BaseModel)`: 

### `app/modules/organization/schemas/branch.py`

- class `BranchCreate(BaseModel)`: 
- class `BranchUpdate(BaseModel)`: 
- class `BranchResponse(BaseModel)`: 
- class `BranchAddressCreate(BaseModel)`: 
- class `BranchAddressUpdate(BaseModel)`: 
- class `BranchAddressResponse(BaseModel)`: 
- class `BranchUserAssignmentCreate(BaseModel)`: 
- class `BranchUserAssignmentUpdate(BaseModel)`: 
- class `BranchUserAssignmentResponse(BaseModel)`: 
- class `BranchDocumentResponse(BaseModel)`: 
- _1 private name(s) not listed_

### `app/modules/organization/schemas/company.py`

- class `CompanyUpdate(BaseModel)`: 
- class `CompanyResponse(BaseModel)`: 
- class `CompanyAddressCreate(BaseModel)`: 
- class `CompanyAddressUpdate(BaseModel)`: 
- class `CompanyAddressResponse(BaseModel)`: 
- class `CompanyContactCreate(BaseModel)`: 
- class `CompanyContactUpdate(BaseModel)`: 
- class `CompanyContactResponse(BaseModel)`: 
- class `CompanyFinancialYearCreate(BaseModel)`: 
- class `CompanyFinancialYearUpdate(BaseModel)`: 
- class `CompanyFinancialYearResponse(BaseModel)`: 
- class `CompanyDocumentResponse(BaseModel)`: 

### `app/modules/organization/schemas/cost_center.py`

- class `CostCenterCreate(BaseModel)`: 
- class `CostCenterUpdate(BaseModel)`: 
- class `CostCenterResponse(BaseModel)`: 

### `app/modules/organization/schemas/department.py`

- class `DepartmentMemberResponse(BaseModel)`: 
- class `DepartmentAddMemberPayload(BaseModel)`: 
- class `DepartmentMemberManagerPayload(BaseModel)`: None clears the reporting manager.
- class `DepartmentCreate(BaseModel)`: 
- class `DepartmentUpdate(BaseModel)`: 
- class `DepartmentResponse(BaseModel)`: 

### `app/modules/organization/schemas/mobile_app.py`

Mobile app (Android APK) releases - see services/mobile_app.py.

- class `MobileAppReleaseUpdate(BaseModel)`: PATCH body - only the fields sent are changed. Version name / code and
- class `MobileAppLatestResponse(BaseModel)`: What the app and the download page need to decide and download.
- class `MobileAppReleaseResponse(MobileAppLatestResponse)`: Admin list / create / update reply.

### `app/modules/organization/services/approval_engine.py`

Central approval engine — the one place approvals are routed and decided.

- class `StageDef()`: 
- class `TransactionType()`: 
- `return_reason_choices(tt: TransactionType \| None)`: [{"key", "label", "help"}] the approver picks from when returning; [] for a type with no return rea…
- `return_reason_label(tt: TransactionType \| None, code: str \| None)`: 
- `register_transaction(tt: TransactionType)`: 
- `transaction_types()`: 
- `get_type(key: str)`: 
- `register_choice_source(key: str, fn: Callable[[Session], list[tuple[str, str]]])`: fn(db) -> [(value, label), ...]; value is stored as text, label is what the admin reads.
- `resolved_context_fields(db: Session, tt: TransactionType)`: The type's context fields with every `choices_from` field filled with its
- `choice_label(db: Session, tt: TransactionType, field_name: str, value: Any)`: A stored choice value in words (a department id -> its name); other values come back as text.
- `ensure_workflow(db: Session, key: str)`: The stored workflow for a type, created from the type's defaults on first use.
- `save_workflow(db: Session, key: str, payload: dict, actor: User)`: 
- `reset_workflow(db: Session, key: str, actor: User)`: 
- `workflow_out(wf: ApprovalWorkflow)`: 
- `permission_holders(db: Session, perm: str)`: Active non-admin users holding `perm`: those who hold it deliberately
- `plan_stages(db: Session, wf: ApprovalWorkflow, *, requester: User \| None, branch_id: int \| None, context: d…`: Which stages apply and who approves each — used by submit and preview.
- `latest_request(db: Session, entity_type: str, entity_id: int)`: 
- `submit(db: Session, key: str, *, entity_id: int, requester: User, title: str, reference: str \| None=None, am…`: Start approval of a record. If the workflow is switched off, or no
- `decide(db: Session, request_id: int, user: User, decision: str, comment: str \| None=None, *, only_step_id: i…`: only_step_id (approval email link): decide exactly that step, never the
- `cancel(db: Session, request_id: int, user: User, reason: str \| None=None, *, force: bool=False)`: Withdraw a pending request. `force=True` is for the module itself when
- `cancel_for_entity(db: Session, entity_type: str, entity_id: int, user: User, reason: str \| None=None, *, for…`: Cancel the live request of a record if there is one (the record itself
- `reassign_pending(db: Session, from_user_id: int, to_user_id: int, actor: User, reason: str='')`: Hand every open approval step of one person to another (HR exit /
- `reassign_step(db: Session, request_id: int, step_id: int, to_user_id: int, actor: User, reason: str)`: Admin only: hand ONE open step of a pending request to another person
- `refresh_open_approvers(db: Session, actor: User \| None=None, *, request_ids: list[int] \| None=None, why: st…`: Re-resolve the approvers of every open stage of pending requests. Returns how many requests changed.
- `can_act_on_entity(db: Session, user: User, entity_type: str, entity_id: int)`: 
- `step_out(s: ApprovalRequestStep)`: 
- `request_out(db: Session, req: ApprovalRequest, user: User \| None=None, cache: dict \| None=None)`: 
- `entity_status(db: Session, entity_type: str, entity_id: int, user: User \| None=None)`: 
- `inbox(db: Session, user: User)`: Every pending request the user can act on now — as approver, delegate or
- `is_approver(db: Session, user: User)`: Shows "My Approvals" in the Sidebar (owner, 2026-11-17): only people who
- `my_requests(db: Session, user: User, limit: int=100)`: 
- `returned_to_me(db: Session, user: User, days: int=90)`: My requests an approver returned for changes that I have not submitted again (no newer request for …
- `decided_by_me(db: Session, user: User, limit: int=100)`: 
- `preview(db: Session, key: str, *, requester: User, context: dict, branch_id: int \| None, draft: dict \| None…`: Who would approve one document. `draft` = the workflow as edited on
- `newly_named_by(db: Session, key: str, payload: dict, actor: User \| None)`: Stage indexes (0-based) where `actor` names themselves as an approver or
- `self_approver_rule_message(idx: int)`: 
- `newly_approver_via_rule(db: Session, key: str, payload: dict, actor: User \| None)`: Stage indexes (0-based) where a NON-admin `actor` becomes an approver
- `check_workflow(db: Session, key: str, payload: dict, actor: User \| None=None)`: Dry-run a (possibly unsaved) workflow against every active user who can
- `approves_in_role(db: Session, role)`: Stages whose approvers come from this role — named directly, or through
- `approves_in_user(db: Session, user: User)`: Every stage this person can approve, how they qualify, whether they are
- `workflow_history(db: Session, key: str, limit: int=50)`: 
- `escalate_overdue(db: Session)`: Escalate every pending step past its due time once. Returns how many.
- `run_escalations()`: 
- _45 private name(s) not listed_

### `app/modules/organization/services/approval_mail.py`

Approval request emails with Approve / Reject links (2026-10-27).

- `make_token(step_id: int, user_id: int, hours: int=TOKEN_HOURS)`: 
- `read_token(token: str)`: (step_id, user_id), or None when the token is forged, altered or expired.
- `page_url(token: str, decision: str \| None=None)`: 
- `link_problem(db: Session, step: ApprovalRequestStep \| None, user: User \| None)`: Why this link can't be used any more, in words for the approver; None = usable.
- `queue(db: Session, step: ApprovalRequestStep, user_ids)`: Email these people about this (pending) step once the session commits.
- `send_now(step_id: int, user_id: int)`: Build and send one approval email in its own session. Never raises.
- `register_email_lines(workflow_key: str, fn: Callable[[Session, ApprovalRequest, User], dict \| None])`: fn(db, request, reader) — reader is the approver the mail is for (hide what they may not see) -> {"…
- `money(v)`: 
- `summary(db: Session, req: ApprovalRequest, step: ApprovalRequestStep, reader: User)`: 
- `details_html(s: dict)`: 
- `build_email(db: Session, step: ApprovalRequestStep, user: User)`: 
- _11 private name(s) not listed_

### `app/modules/organization/services/department_heads.py`

Who may head a department.

- `is_same_unit(db: Session, department: Department, user_id: int \| None)`: 
- `head_users_error(db: Session, head_ids: list[int])`: Why the given people can't be made heads, or None. Every head must be an

### `app/modules/organization/services/department_membership.py`

Which department a user belongs to.

- `set_user_department(user: User, department: Department \| None)`: Point `user` at `department` (None clears it). Does not commit.
- `match_department(db: Session, name: str \| None, branch_id: int \| None)`: The Department a free-text name means: same name at the user's plant,
- `user_department(db: Session, user: User \| None)`: The user's Department: by id, else by name (preferring their plant).
- `members_condition(department: Department)`: SQL condition on User rows: members of `department` — linked by id, or
- `peers_condition(db: Session, user: User)`: SQL condition on User rows: people in the same department as `user`
- `rename_members(db: Session, department: Department)`: Keep members' department text in step after a rename. Does not commit.

### `app/modules/organization/services/desktop_app.py`

Windows app installer: the portal admin uploads it once, every signed-in user

- `current(db: Session)`: 
- `public_info(info: dict \| None)`: 
- `async start_upload(version: str, file_name: str, file_size: int)`: Step 1: check what the browser is about to send and open the SharePoint upload session.
- `async complete_upload(db: Session, user: User, version: str, item_id: str)`: Step 2: check the stored file, then make it the one everyone downloads.
- `async download_link(db: Session)`: 
- _3 private name(s) not listed_

### `app/modules/organization/services/mobile_app.py`

Android app releases: publish (portal admins), latest version, download.

- `download_name(release: MobileAppRelease)`: 
- `download_path(release: MobileAppRelease)`: 
- `latest_release(db: Session)`: 
- `latest_out(release: MobileAppRelease)`: 
- `releases_out(db: Session, releases: list[MobileAppRelease])`: Admin rows; uploader names in one query (no per-row lookups).
- `list_releases(db: Session)`: 
- `get_release(db: Session, release_id: int)`: 
- `check_apk(upload: UploadFile)`: Extension, ZIP signature and size of the uploaded APK; returns
- `async create_release(db: Session, user: User, upload: UploadFile, *, version_name: str, version_code: int, no…`: 
- `update_release(db: Session, user: User, release: MobileAppRelease, payload: MobileAppReleaseUpdate)`: 
- `async delete_release(db: Session, user: User, release: MobileAppRelease)`: 
- `check_download_rate(user_id: int)`: At most DOWNLOAD_LIMIT downloads per user per DOWNLOAD_WINDOW_SECONDS
- `reset_download_rate()`: 
- `async download_response(release: MobileAppRelease)`: Redirect to SharePoint's short-lived pre-authenticated link (big file
- _10 private name(s) not listed_

### `app/modules/organization/services/provisioning.py`

Auto-provisioning of Branch/Department master rows from Azure AD sync.

- `unique_code(db: Session, model, base_name: str)`: Department/Branch `code` is globally unique but derived from a name
- `sync_user_org_links(db: Session, user: User)`: Best-effort: link `user` to a Branch (from office_location) and a
- _4 private name(s) not listed_

### `app/modules/organization/services/security.py`

Organization › Security & Sessions: session policy and login audit.

- `defaults()`: 
- `get_security_settings(db: Session)`: 
- `save_security_settings(db: Session, values: dict, actor)`: 
- `client_ip(request: Request \| None)`: 
- `log_sign_in(db: Session, request: Request \| None, *, user=None, email: str \| None=None, ok: bool, reason: s…`: Write a sign-in / blocked sign-in event to the audit trail (best effort).
- `log_sign_out(db: Session, request: Request \| None, user_id: int \| None)`: 
- `enforce_session_limit(db: Session, user_id: int)`: Keep at most `max_sessions_per_user` live sessions: revoke the oldest
- `session_expiry(db: Session)`: 
- `is_idle(db: Session, session: UserSession)`: 
- `access_token_minutes(db: Session)`: 

