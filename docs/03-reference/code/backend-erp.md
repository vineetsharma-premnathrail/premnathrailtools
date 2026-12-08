# Code reference (backend): erp

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/erp/access.py`

Service (ERP) on the central authorization framework.

- `legacy_approver_ids(db: Session, key: str)`: User ids stored in the retired Service → Settings approver list.
- `legacy_is_approver(db: Session, user: User, key: str)`: Old rule for in-flight items: a user in the old setting list. An admin is not an
- `legacy_approver_names(db: Session, key: str)`: 
- `seed_workflow(db: Session, key: str)`: Create the stored workflow from the old approver setting the first time,
- `migrate_erp_approval_workflows(bind)`: Data migration: create the erp.machine / erp.sr_closure workflows from
- `cancel_live(db: Session, entity_type: str, entity_id: int, user: User, reason: str)`: Withdraw the record's live approval request when the record itself is
- `decision_comment(req, actor: User)`: The comment the deciding person wrote on their (latest) step.
- `run_after_commit(db: Session, tasks: BackgroundTasks)`: Run FastAPI-style background tasks once the caller commits. on_decided
- `submit_machine(db: Session, project: Project, user: User)`: 
- `submit_sr_closure(db: Session, sr: ServiceRequest, user: User)`: Returns the ApprovalRequest (its steps name the approvers asked).
- _4 private name(s) not listed_

### `app/modules/erp/billing.py`

Service billing (SAP CS resource-related billing → SD invoice).

- `ensure_billing_enabled()`: 
- `linked_invoice(db: Session, sr: ServiceRequest)`: 
- `sync_invoice(db: Session, sr: ServiceRequest)`: Refresh the SR's invoice number / payment status / billing status
- `invoice_summary(db: Session, sr: ServiceRequest)`: 
- `reported_day_of(sr: ServiceRequest)`: 
- `build_invoice_lines(db: Session, sr: ServiceRequest)`: 
- `create_sr_invoice(db: Session, sr: ServiceRequest, user, *, invoice_date: date \| None=None, customer_po_numb…`: 
- _1 private name(s) not listed_

### `app/modules/erp/contracts.py`

Customer AMC / CMC service contracts (SAP VA41–VA43) — business rules.

- `ensure_contracts_enabled()`: 
- `add_months(d: date, months: int)`: 
- `audit(db: Session, c: ServiceContract, action: str, summary: str, user_id: int \| None)`: 
- `label(c: ServiceContract)`: 
- `visits_used(db: Session, contract_id: int, exclude_sr_id: int \| None=None)`: 
- `contracts_on(db: Session, project_id: int, day: date)`: 
- `covering_contract(db: Session \| None, project: Project, day: date, exclude_sr_id: int \| None=None)`: 
- `exhausted_contract(db: Session, project: Project, day: date, exclude_sr_id: int \| None=None)`: An active contract on the machine whose included visits are used up.
- `apply_entitlement(db: Session, sr: ServiceRequest, project: Project, day: date, status: str)`: Links the SR to the covering contract (or unlinks it) and copies the
- `entitlement_view(db: Session, project: Project, day: date \| None=None)`: 
- `validate(db: Session, c: ServiceContract, machine_ids: list[int])`: 
- `check_overlap(db: Session, c: ServiceContract)`: 
- `build_billing_plan(c: ServiceContract)`: 
- `replan(db: Session, c: ServiceContract)`: 
- `activate(db: Session, c: ServiceContract, actor: User \| None, remarks: str \| None=None)`: 
- `submit(db: Session, c: ServiceContract, user: User)`: 
- `cancel(db: Session, c: ServiceContract, user: User, reason: str)`: 
- `renew(db: Session, c: ServiceContract, user: User)`: 
- `expire_due(db: Session, today: date)`: 
- `sync_billing(db: Session, c: ServiceContract)`: 
- `invoice_line(db: Session, c: ServiceContract, b: ServiceContractBilling, user_id: int \| None, *, invoice_dat…`: 
- `billing_view(db: Session, b: ServiceContractBilling)`: 
- `register()`: Registers the approval type once (imported by the routes module).
- _3 private name(s) not listed_

### `app/modules/erp/importing.py`

Shared helpers for the ERP bulk import / Excel export (Machines and

- `parse_export_ids(ids: str \| None, what: str)`: `ids` query param ("3,7,12") for "export the rows I ticked".
- `check_date_range(date_from: date \| None, date_to: date \| None)`: 
- `ist_date(ts: datetime \| None)`: A stored timestamp as the calendar day in India (what users see).
- `in_range(d: date \| None, date_from: date \| None, date_to: date \| None)`: Inclusive on both ends. A row with no date is outside any range.
- `norm_header(h: object)`: 
- `norm_key(v: str \| None)`: Comparison key for identifiers: case- and whitespace-insensitive, so
- `read_rows(filename: str, raw: bytes)`: Rows as {normalised header: cell}. Excel dates stay `datetime`, every
- `check_rows(rows: list[dict], required: list[str])`: 
- `text(r: dict, key: str)`: 
- `parse_date(r: dict, key: str, label: str)`: 
- `parse_bool(r: dict, key: str, label: str)`: 
- `parse_number(r: dict, key: str, label: str, *, minimum: float=0, maximum: float \| None=None)`: 
- `enum_label(value: str)`: 
- `parse_choice(r: dict, key: str, label: str, choices: dict[str, str], default: str \| None=None)`: Accepts the stored value (repair_breakdown) or its label (Repair / Breakdown).
- `validation_reason(exc: ValidationError, labels: dict[str, str])`: Pydantic errors as one readable sentence, using column titles.
- `csv_template(columns: list[tuple[str, str]], samples: list[list[str]], filename: str)`: 
- `xlsx_response(sheet: str, headers: list[str], rows: list[list], filename: str, widths: list[int] \| None=None)`: 

### `app/modules/erp/models/project.py`

- class `Project(Base, TimestampMixin, SoftDeleteMixin)`: A deployed machine/vehicle/asset that Service Requests are raised against.
  - `customer_name(self)`
  - `product_name(self)`

### `app/modules/erp/models/project_attachment.py`

- class `ProjectAttachment(Base, TimestampMixin)`: A file uploaded against a Project/machine, stored in SharePoint (only the
  - `shared_with_user_ids(self)`
  - `shared_departments(self)`
  - `shared_designations(self)`
- class `ProjectAttachmentShare(Base)`: Grants read access to a private ProjectAttachment (in addition to the

### `app/modules/erp/models/project_letter.py`

- class `ProjectLetter(Base, TimestampMixin, SoftDeleteMixin)`: A free-form letter written in the portal against a Project/machine

### `app/modules/erp/models/service_contract.py`

Customer service contracts — AMC / CMC / extended warranty (SAP VA41–VA43

- class `ServiceContract(Base, TimestampMixin, SoftDeleteMixin)`: 
- class `ServiceContractMachine(Base)`: 
- class `ServiceContractBilling(Base, TimestampMixin)`: One billing period of the plan; invoiced = an AR (sales) invoice drafted

### `app/modules/erp/models/service_material.py`

- class `ServiceMaterial(Base, TimestampMixin, SoftDeleteMixin)`: A spare-part / material line item attached to a Service Request.
  - `net_issued(self)`

### `app/modules/erp/models/service_material_attachment.py`

- class `ServiceMaterialAttachment(Base, TimestampMixin)`: A photo uploaded against a Service Material, stored in SharePoint (only the

### `app/modules/erp/models/service_request.py`

- class `ServiceRequest(Base, TimestampMixin, SoftDeleteMixin)`: 
  - `sla_response_state(self)`
  - `sla_resolution_state(self)`

### `app/modules/erp/models/service_request_attachment.py`

- class `ServiceRequestAttachment(Base, TimestampMixin)`: A file uploaded against a Service Request, stored in SharePoint (only the

### `app/modules/erp/models/service_visit.py`

Service confirmations (SAP IW41 for customer service orders): one row per

- class `ServiceVisit(Base, TimestampMixin)`: 

### `app/modules/erp/notify.py`

Service (ERP) notification rules, driven by Service → Settings

- `fire_event(db: Session, background_tasks: BackgroundTasks \| None, event: str, title: str, message: str, enti…`: Apply the admin's Service rule for `event` (see app/core/notify_rules.py).
- `can_open(db: Session, record)`: can_open callback for notify_event: the member must have `record`
- `role_event(db: Session, background_tasks: BackgroundTasks \| None, event: str, *, title: str, message: str, e…`: notify_event for an erp event (or a machine event of `module` "projects"), scoped to `record`. Retu…
- `approver_ids(req)`: Who the approval engine already asked directly (so a role event skips them).
- `broadcast_except(db: Session, skip: set[int], *, title: str, message: str, notification_type: str, entity_typ…`: The old "every Service user" bell, minus whoever a role event already

### `app/modules/erp/reporting.py`

Service & Commissioning reports (Reports tab) for the shared reports framework

- `load_sr_rows(ctx: Any, window: Any=None)`: Dataset `sr` loader: every SR in the viewer's scope (the engine applies the
- `load_visit_rows(ctx: Any, window: Any=None)`: Dataset `visit` loader: visits of scoped SRs only.
- `filter_rows(filters: tuple, rows: list[dict], values: dict[str, Any])`: AND the chosen filters over `rows` (used by composite reports; the engine
- `perf_figures(srs: list[dict], visits: list[dict], d_from: date, d_to: date, snapshot: Callable[[dict], bool] …`: Figures of one engineer (or one engineer-month) over [d_from, d_to].
- `engineer_performance(ctx: ReportCtx)`: One row per engineer plus "Not assigned" (optionally with month children, or
- `register_datasets()`: 
- `register_reports()`: 
- `register_dashboard_datasets()`: 
- `register_service_dashboard()`: 
- _43 private name(s) not listed_

### `app/modules/erp/reports/letter.py`

PDF + Word builders for a machine's free-form letter (ERP Projects →

- `letterhead_pdf_doc(buf: io.BytesIO, title: str)`: A4 doc whose frame clears the letterhead header/footer banners; build it
- `letterhead_docx()`: New A4 python-docx Document with the letterhead banners and Calibri body.
- `build_letter_pdf(ctx: Mapping[str, Any])`: Expected keys: letter_no, letter_date (display string), recipient, subject,
- `build_letter_docx(ctx: Mapping[str, Any])`: Same layout and keys as build_letter_pdf, as an editable .docx.
- _2 private name(s) not listed_

### `app/modules/erp/reports/letter_templates.py`

Fixed-format delivery documents for a machine (ERP Projects → Documents →

- `build_template_pdf(ctx: Mapping[str, Any])`: 
- `build_template_docx(ctx: Mapping[str, Any])`: 
- _7 private name(s) not listed_

### `app/modules/erp/routes/machine_history.py`

History lists on a machine page: Store Issues, Purchases (requisition -> PO -> GRN) and Tasks.

- `async machine_store_issues(machine_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_a…`: Material issued to the machine, to its service requests or to its project, newest first.
- `async machine_purchases(machine_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_acti…`: Requisitions charged to the machine's project with their POs and goods receipts, newest first.
- `async machine_task_history(machine_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_a…`: Every task of the machine's project: open ones first by due date, then finished ones.
- _1 private name(s) not listed_

### `app/modules/erp/routes/project_import.py`

Bulk import / Excel export for Machines (the Projects asset register).

- `async import_template(_user: User=Depends(require_any_app_access('erp', 'projects')), _tab: User=Depends(requ…`: 
- `async import_projects(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(require_any…`: 
- `async export_projects(search: str \| None=Query(None), status: str \| None=Query(None), application_type: str…`: Excel of the asset register with the same filters as the list page.
- _4 private name(s) not listed_

### `app/modules/erp/routes/projects.py`

- `link_machine_by_number(db: Session, machine: Project, user: User)`: link_machine_to_project plus an audit row on the Project Management project it joined.
- `async list_projects(search: str \| None=None, status: str \| None=None, application_type: str \| None=None, c…`: List active (non-deleted) machines/vehicles, optionally filtered by a text search
- `async get_project_filter_options(db: Session=Depends(get_db), _user: User=Depends(require_any_app_access('erp…`: Distinct values for the registry's filter dropdowns, so the UI only ever
- `async get_installed_base_link_options(db: Session=Depends(get_db), _user: User=Depends(require_any_app_access…`: Customer (CRM organizations) and product (Product master) pick-lists
- `async get_installed_base(customer_id: int \| None=None, db: Session=Depends(get_db), _user: User=Depends(requ…`: Customer-wise installed base (SAP IB51/IH01): per customer, its
- `async create_project(payload: ProjectCreate, background_tasks: BackgroundTasks, db: Session=Depends(get_db), …`: 
- `register_machine(db: Session, background_tasks: BackgroundTasks, values: dict, user: User)`: Creates a machine (serial check, approval, audit, events, notifications)
- `rename_machine_serial(db: Session, machine: Project, new_serial: str, user: User)`: Changes a machine's serial when its Project Management project is
- `async get_project(project_id: int, db: Session=Depends(get_db), _user: User=Depends(require_any_app_access('e…`: 
- `async update_project(project_id: int, payload: ProjectUpdate, background_tasks: BackgroundTasks, db: Session=…`: 
- `async set_machine_lifecycle_stage(project_id: int, payload: MachineStagePayload, db: Session=Depends(get_db),…`: Sets the stage of a machine that has no Project Management project (a past project).
- `async approve_project(project_id: int, payload: ProjectApprovalPayload, db: Session=Depends(get_db), user: Us…`: 
- `async reject_project(project_id: int, payload: ProjectApprovalPayload, db: Session=Depends(get_db), user: Use…`: 
- `async delete_project(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_any_app_access(…`: Soft delete a machine, and cascade the soft-delete to all of its Service Requests
- `async restore_project(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_any_app_access…`: 
- `async list_deleted_projects(db: Session=Depends(get_db), _user: User=Depends(require_any_app_access('erp', 'p…`: 
- `async get_project_audit(project_id: int, db: Session=Depends(get_db), _user: User=Depends(require_any_app_acc…`: 
- `async list_project_attachments(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_any_a…`: 
- `async preview_project_attachment(project_id: int, attachment_id: int, db: Session=Depends(get_db), user: User…`: 
- `async get_project_attachment_content(project_id: int, attachment_id: int, db: Session=Depends(get_db), user: …`: Raw file bytes for in-app preview (img/pdf/video tags on our own
- `async upload_project_attachments(project_id: int, files: list[UploadFile]=File(...), is_private: bool=Form(Fa…`: 
- `async update_project_attachment_permissions(project_id: int, attachment_id: int, payload: ProjectAttachmentPe…`: 
- `async delete_project_attachment(project_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=…`: 
- `async project_letter_defaults(project_id: int, db: Session=Depends(get_db), _user: User=Depends(require_any_a…`: Default signatory for a new document: a company Partner (Organization →
- `async list_project_letters(project_id: int, db: Session=Depends(get_db), _user: User=Depends(require_any_app_…`: 
- `async create_project_letter(project_id: int, payload: ProjectLetterCreate, db: Session=Depends(get_db), user:…`: 
- `async update_project_letter(project_id: int, letter_id: int, payload: ProjectLetterUpdate, db: Session=Depend…`: 
- `async delete_project_letter(project_id: int, letter_id: int, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async download_project_letter(project_id: int, letter_id: int, format: str='pdf', db: Session=Depends(get_db)…`: 
- _36 private name(s) not listed_

### `app/modules/erp/routes/service_contracts.py`

Service contracts — AMC / CMC (SAP VA41 create, VA42 change, VA43 display).

- `async meta(_user: User=Depends(_VIEW))`: 
- `async entitlement(project_id: int, on: date \| None=None, db: Session=Depends(get_db), _user: User=Depends(re…`: What the SR form shows: is the machine covered by a contract today.
- `async list_contracts(status: str \| None=None, customer_id: int \| None=None, project_id: int \| None=None, e…`: 
- `async create_contract(payload: ServiceContractCreate, db: Session=Depends(get_db), user: User=Depends(_CREATE…`: 
- `async get_contract(cid: int, db: Session=Depends(get_db), user: User=Depends(_VIEW))`: 
- `async contract_service_requests(cid: int, db: Session=Depends(get_db), user: User=Depends(require_feature_act…`: 
- `async update_contract(cid: int, payload: ServiceContractUpdate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async submit_contract(cid: int, db: Session=Depends(get_db), user: User=Depends(_SUBMIT))`: 
- `async cancel_contract(cid: int, payload: ServiceContractReasonPayload, db: Session=Depends(get_db), user: Use…`: 
- `async renew_contract(cid: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('erp', …`: 
- `async invoice_period(cid: int, bid: int, payload: ServiceContractInvoicePayload, db: Session=Depends(get_db),…`: Drafts the AR (sales) invoice of one billing period; Finance approves
- `async delete_contract(cid: int, db: Session=Depends(get_db), user: User=Depends(_DELETE))`: 
- _3 private name(s) not listed_

### `app/modules/erp/routes/service_request_import.py`

Bulk import / Excel export for Service Requests.

- `async import_template(_user: User=Depends(require_app_access('erp')), _tab: User=Depends(require_tab_action('…`: 
- `async import_service_requests(request: Request, file: UploadFile=File(...), db: Session=Depends(get_db), user…`: 
- `async export_service_requests(search: str \| None=Query(None), status: str \| None=Query(None), priority: str…`: Excel of the SR registry with the same filters as the list page. SR
- _4 private name(s) not listed_

### `app/modules/erp/routes/service_requests.py`

- class `RaisePurchaseRequestItem(BaseModel)`: One line of the New-PR-style form on the SR Materials tab — same
- class `RaisePurchaseRequestPayload(BaseModel)`: Payload for raising a P2P request out of this SR's Materials tab. Field
- class `SRCloseDecisionPayload(BaseModel)`: 
- `async list_service_requests(search: str \| None=None, status: str \| None=None, priority: str \| None=None, s…`: 
- `async create_service_request(request: Request, background_tasks: BackgroundTasks, data: ServiceRequestCreate,…`: 
- `async list_deleted_service_requests(db: Session=Depends(get_db), _user: User=Depends(require_app_access('erp'…`: 
- `async get_pr_form_meta(db: Session=Depends(get_db), _user: User=Depends(require_app_access('erp')), _tab: Use…`: Dropdown options for the New-PR-style form on the Materials tab —
- `async warranty_check(project_id: int, service_type: str \| None=None, db: Session=Depends(get_db), _user: Use…`: What the SR form shows before saving: the machine's cover today and
- `async get_service_request(sr_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_access('er…`: 
- `async update_service_request(sr_id: int, request: Request, background_tasks: BackgroundTasks, data: ServiceRe…`: 
- `async approve_sr_close(sr_id: int, payload: SRCloseDecisionPayload, background_tasks: BackgroundTasks, db: Se…`: 
- `async reject_sr_close(sr_id: int, payload: SRCloseDecisionPayload, db: Session=Depends(get_db), user: User=De…`: 
- `async delete_service_request(sr_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('…`: 
- `async restore_service_request(sr_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access(…`: 
- `async get_service_request_audit(sr_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_acce…`: 
- `async upload_service_request_attachments(sr_id: int, request: Request, files: list[UploadFile]=File(...), db:…`: 
- `async get_service_request_attachment_content(sr_id: int, attachment_id: int, db: Session=Depends(get_db), _us…`: Raw bytes for in-app preview (img/pdf/video tags on our own origin),
- `async preview_service_request_attachment(sr_id: int, attachment_id: int, db: Session=Depends(get_db), _user: …`: Fallback for formats the browser can't render natively (Office docs) —
- `async get_service_request_attachment_thumbnail(sr_id: int, attachment_id: int, db: Session=Depends(get_db), _…`: Small preview image for the Attachments list (photo, video frame, first
- `async delete_service_request_attachment(sr_id: int, attachment_id: int, db: Session=Depends(get_db), user: Us…`: 
- `async list_materials(sr_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_access('erp')),…`: 
- `async add_material(sr_id: int, payload: ServiceMaterialCreate, db: Session=Depends(get_db), user: User=Depend…`: 
- `async update_material(sr_id: int, mat_id: int, payload: ServiceMaterialUpdate, db: Session=Depends(get_db), u…`: 
- `async delete_material(sr_id: int, mat_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_ac…`: 
- `async upload_material_attachments(sr_id: int, mat_id: int, request: Request, files: list[UploadFile]=File(...…`: 
- `async get_material_attachment_content(sr_id: int, mat_id: int, attachment_id: int, db: Session=Depends(get_db…`: 
- `async preview_material_attachment(sr_id: int, mat_id: int, attachment_id: int, db: Session=Depends(get_db), _…`: 
- `async delete_material_attachment(sr_id: int, mat_id: int, attachment_id: int, db: Session=Depends(get_db), us…`: 
- `async raise_purchase_requisition(sr_id: int, payload: RaisePurchaseRequestPayload, background_tasks: Backgrou…`: Raise a P2P request from this SR's materials that aren't already linked
- class `MaterialRequestLine(BaseModel)`: 
- class `MaterialRequestPayload(BaseModel)`: The SR's one "Material Request": the engineer only says what and how
- `async material_request_stock(sr_id: int, item_ids: str=Query('', description='Comma-separated Item Master ids…`: Free store stock (on hand − reserved, all stores) per item, shown live
- `async material_request(sr_id: int, payload: MaterialRequestPayload, background_tasks: BackgroundTasks, db: Se…`: 
- `async receive_material(sr_id: int, mat_id: int, payload: MaterialReceivePayload, db: Session=Depends(get_db),…`: Mark a (possibly partial) physical receipt of a material at the service
- `async issue_material_from_store(sr_id: int, mat_id: int, payload: ServiceMaterialIssuePayload, db: Session=De…`: Store issues the spare to site against this SR: a Material Issue of
- `async return_material_to_store(sr_id: int, mat_id: int, payload: ServiceMaterialReturnPayload, db: Session=De…`: Unused spare back from site into the store it was issued from.
- `async list_sr_store_issues(sr_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_access('e…`: Store Material Issues (type Service) posted against this SR.
- `async list_issue_locations(sr_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_access('e…`: Stores the spare can be issued from (active, within the user's Store scope).
- `async get_sr_invoice(sr_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_access('erp')),…`: The SR's AR invoice (GST split, amounts, collection state) and, while
- `async create_sr_invoice(sr_id: int, payload: ServiceInvoiceCreatePayload, request: Request, db: Session=Depen…`: Drafts the GST sales invoice of a chargeable SR in Finance (CGST/SGST
- `async resend_client_email(sr_id: int, event_type: str=Query('created', pattern='^(created\|closed)$'), db: Se…`: 
- `async test_email(user: User=Depends(require_app_access('erp')))`: Send a diagnostic test email via Graph, to verify Mail.Send configuration.
- `async upload_sr_pr_attachments(sr_id: int, pr_id: int, doc_type: str=Form('supporting'), files: list[UploadFi…`: Documents for a PR raised from this SR's Materials tab. Lives on the SR
- _28 private name(s) not listed_

### `app/modules/erp/routes/service_visits.py`

Service visits (SAP IW41 service confirmation) on a service request:

- class `ServiceVisitPayload(BaseModel)`: 
- `async list_visits(sr_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('erp', '…`: 
- `async add_visit(sr_id: int, payload: ServiceVisitPayload, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async update_visit(sr_id: int, visit_id: int, payload: ServiceVisitPayload, db: Session=Depends(get_db), user…`: 
- `async delete_visit(sr_id: int, visit_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature…`: 
- `visit_report_spec(db: Session, v: ServiceVisit)`: 
- `async visit_report_pdf(sr_id: int, visit_id: int, db: Session=Depends(get_db), user: User=Depends(require_fea…`: 
- _10 private name(s) not listed_

### `app/modules/erp/routes/settings.py`

Service (ERP) → Settings.


### `app/modules/erp/schemas/project.py`

- `validate_project_status(v: str \| None)`: 
- class `ProjectAttachmentResponse(BaseModel)`: 
- class `ProjectAttachmentPermissionUpdate(BaseModel)`: 
- class `ProjectCreate(BaseModel)`: 
- class `ProjectCreateOptionalSerial(ProjectCreate)`: Machine part of 'Add New Project': the serial may be left blank, and
- class `ProjectUpdate(BaseModel)`: Every field optional — only supplied fields are patched.
- class `ProjectApprovalPayload(BaseModel)`: 
- class `ProjectResponse(BaseModel)`: 
- class `MachineStagePayload(BaseModel)`: 
- class `ProjectLetterCreate(BaseModel)`: 
- class `ProjectLetterUpdate(ProjectLetterCreate)`: 
- class `ProjectLetterResponse(BaseModel)`: 
- _1 private name(s) not listed_

### `app/modules/erp/schemas/service_contract.py`

- class `ServiceContractBillingResponse(BaseModel)`: 
- class `ServiceContractMachineResponse(BaseModel)`: 
- class `ServiceContractCreate(BaseModel)`: 
- class `ServiceContractUpdate(BaseModel)`: 
- class `ServiceContractReasonPayload(BaseModel)`: 
- class `ServiceContractInvoicePayload(BaseModel)`: 
- class `ServiceContractResponse(BaseModel)`: 

### `app/modules/erp/schemas/service_request.py`

- class `ServiceMaterialAttachmentResponse(BaseModel)`: 
- class `ServiceMaterialCreate(BaseModel)`: 
- class `ServiceMaterialUpdate(BaseModel)`: 
- class `ServiceMaterialResponse(BaseModel)`: 
- class `MaterialReceivePayload(BaseModel)`: 
- class `ServiceMaterialIssuePayload(BaseModel)`: Issue an SR spare from Store (Material Issue type Service).
- class `ServiceMaterialReturnPayload(BaseModel)`: Unused spare coming back to the store it was issued from.
- class `ServiceInvoiceCreatePayload(BaseModel)`: Draft the AR invoice of a chargeable SR (Finance approves / posts it).
- class `ServiceRequestAttachmentResponse(BaseModel)`: 
- class `ServiceRequestCreate(BaseModel)`: 
- class `ServiceRequestUpdate(BaseModel)`: 
- class `ServiceRequestResponse(BaseModel)`: 
- _8 private name(s) not listed_

### `app/modules/erp/sensitive.py`

The Service "Charges, costs & billing amounts" switch

- `sees_charges(user)`: 
- `material_out(user, mat, sees: bool \| None=None)`: 
- `materials_out(user, mats)`: 
- `sr_out(user, sr, sees: bool \| None=None)`: 
- `srs_out(user, srs)`: 
- `mask_dict(user, data)`: Blank money keys anywhere in a plain dict / list answer.
- `ensure_may_change(user, changes: dict, current, fields, what: str='charge fields')`: 403 when a user without the switch sends a money value that differs

### `app/modules/erp/settings.py`

Service (ERP) → Settings on the shared settings framework

- `get_setting(db, key: str)`: 

### `app/modules/erp/sla.py`

Service-level clock for service requests (SAP CS response profile /

- `now_utc()`: 
- `apply_profile(sr, *, force: bool=False)`: At SR create (and on a priority change, force=True): hours from the
- `record_response(sr, at: datetime)`: 
- `on_status_change(sr, old_status: str \| None, new_status: str \| None, at: datetime \| None=None)`: 
- `clock_state(due: datetime \| None, done_at: datetime \| None, met: bool \| None, start: datetime \| None, sto…`: met · breached · at_risk · running · stopped · None (no SLA).
- `response_state(sr, now: datetime \| None=None)`: 
- `resolution_state(sr, now: datetime \| None=None)`: 
- `sla_filter(query, model, state: str, now: datetime \| None=None)`: SR list filter: breached \| at_risk \| met (both clocks met).
- _4 private name(s) not listed_

### `app/modules/erp/spares.py`

Spare consumption on service requests (SAP goods issue 261 to a service

- `ensure_store_issuer(user)`: Goods leave Store only by a Store user (Store › Material Issues ›
- `ensure_sr_open(sr: ServiceRequest, action: str)`: 
- `item_unit_cost(item)`: 
- `book_issue_on_sr(mat: ServiceMaterial, *, quantity: float, location_id: int, unit_cost: float)`: Adds an issued quantity to an SR material line with a weighted cost.
- `issue_spare(db: Session, sr: ServiceRequest, mat: ServiceMaterial, user, *, location_id: int, quantity: float…`: Creates a "service" Material Issue for one SR line and posts it.
- `return_spare(db: Session, sr: ServiceRequest, mat: ServiceMaterial, user, *, quantity: float, remarks: str \|…`: 
- `book_store_issue(db: Session, issue)`: Hook for Store › Material Issue type "service": fills the SR's machine
- _1 private name(s) not listed_

### `app/modules/erp/visits.py`

Service confirmations (SAP IW41 for customer service): visit log rules

- `visits_for(db: Session, sr_id: int)`: 
- `rates(db: Session)`: 
- `labour_from_visits(db: Session)`: 
- `apply_visit_rollup(db: Session, sr)`: Roll the visits into the SR. Returns False (SR untouched) when it has
- `hours_summary(db: Session, sr_id: int)`: 

### `app/modules/erp/warranty.py`

Warranty check for service requests (SAP CS warranty check / BGM1).

- `add_months(d: date, months: int)`: 
- `warranty_months(db: Session, project: Project)`: 
- `warranty_window(db: Session, project: Project)`: 
- `warranty_status_on(db: Session, project: Project, day: date, exclude_sr_id: int \| None=None)`: 
- `default_chargeable(service_type: str \| None, warranty_status: str)`: 
- `reported_day(sr: ServiceRequest \| None)`: 
- `apply_warranty_check(db: Session, sr: ServiceRequest, project: Project, *, chargeable: bool \| None, reason: …`: Sets sr.warranty_status / is_chargeable / chargeable_reason. Returns an
- `fill_unchecked(db: Session, sr: ServiceRequest, project: Project)`: Warranty check for an SR that never had one (Excel import, or raised
- `on_sr_closed(db: Session, sr: ServiceRequest, actor_id: int \| None=None)`: Closing an Installation & Commissioning SR is the commissioning event:
- _1 private name(s) not listed_

