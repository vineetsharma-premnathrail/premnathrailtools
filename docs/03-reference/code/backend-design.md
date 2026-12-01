# Code reference (backend): design

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/design/access.py`

Who is who in Design: team roles from Settings, the Design head(s), and

- `get_settings(db: Session)`: 
- `team_roles(db: Session)`: 
- `team_configured(db: Session)`: 
- `role_of(db: Session, user: User, roles: dict[int, str] \| None=None)`: admin \| head \| reviewer \| designer \| viewer.
- `is_team(db: Session, user: User)`: 
- `is_head(db: Session, user: User)`: Design head or admin. With no team set up nobody but an admin is head
- `is_head_for_decision(db: Session, user: User)`: The Design head for DECISIONS (ECR approve/reject/defer, releasing a
- `require_head_for_decision(db: Session, user: User, what: str)`: 
- `head_ids(db: Session)`: Who gets "Design head" alerts: heads on the team, else the default
- `require_team(db: Session, user: User, what: str)`: 
- `require_head(db: Session, user: User, what: str)`: 
- `check_signatory_role(db: Session, user_id: int \| None, role: str, label: str)`: With a team set up: checkers must be reviewers or heads, approvers
- `next_number(db: Session, column, prefix: str)`: 
- `year_prefix(code: str)`: 

### `app/modules/design/approvals.py`

Design approvals on the central approval engine.

- `pending_request(db: Session, entity_type: str, entity_id: int)`: The live engine request of a record, or None — None means the open
- `can_decide(db: Session, user: User, entity_type: str, entity_id: int)`: The user is an approver (or delegate / escalation target) of the
- `mark_checklist_done(db: Session, revision_id: int)`: 
- `stage_status(req: ApprovalRequest)`: Design status for a pending request: the request's first stage is
- `migrate_design_submit_cancel_grants(bind)`: design:{documents,boms,change_notices}:{submit,cancel} became
- _13 private name(s) not listed_

### `app/modules/design/bom_service.py`

Engineering BOM rules — the BOM counterpart of service.py's document

- `bom_ref(bom: DesignBom, rev: DesignBomRevision \| None=None)`: 
- `live_bom_revisions(bom: DesignBom)`: 
- `open_bom_revision(bom: DesignBom)`: 
- `released_bom_revision(bom: DesignBom)`: 
- `bom_ever_released(bom: DesignBom)`: 
- `bom_display_status(bom: DesignBom)`: 
- `check_bom_edit(user: User, bom: DesignBom)`: 
- `check_bom_manage_draft(user: User, bom: DesignBom, rev: DesignBomRevision)`: 
- `check_bom_recall(user: User, bom: DesignBom, rev: DesignBomRevision)`: 
- `check_bom_review(user: User, bom: DesignBom, rev: DesignBomRevision)`: 
- `check_bom_approve(user: User, bom: DesignBom, rev: DesignBomRevision)`: 
- `check_bom_new_revision(user: User, bom: DesignBom)`: 
- `check_bom_discard(user: User, bom: DesignBom, rev: DesignBomRevision)`: 
- `check_bom_obsolete(user: User, bom: DesignBom)`: 
- `check_bom_delete(user: User, bom: DesignBom)`: 
- `allowed_bom_actions(user: User, bom: DesignBom, *, viewer: bool=False)`: 
- `line_blockers(db: Session, lines: list[DesignBomLine])`: line id → why it blocks release. Empty dict = releasable.
- `snapshot_drawing_revisions(db: Session, lines: list[DesignBomLine])`: At release, freeze which drawing revision each line was built to.
- _2 private name(s) not listed_

### `app/modules/design/checklists.py`

Review checklists: which checklist applies to a document/BOM, and

- `active_checklist(db: Session, document_type: str, discipline: str \| None)`: The discipline-specific checklist for this type if there is one,
- `record_answers(db: Session, checklist: DesignChecklist \| None, answers: list, *, decision: str, reviewer: Us…`: Saves the answers. Passing needs every item answered and none

### `app/modules/design/events.py`

Role-based Design notifications (events declared in app/core/events/design.py).

- `notify_design_event(db: Session, background_tasks, event: str, record, *, entity_type: str, title: str, messa…`: 

### `app/modules/design/features.py`

Role-level feature gates for Design (declared in core/features/design.py).

- `gated(user, tab: str)`: True when the feature gate applies: the user holds the tab's View.
- `gate_actions(user, key: str, actions: list[str])`: `actions` minus those whose feature the user's roles don't grant
- `has(user, tab: str, feature: str, action: str='view')`: May `user` see / do this feature? Always True without the tab's View.
- `ensure_design_feature(user, tab: str, feature: str, action: str)`: 403 (with the real reason) when the user holds the tab but their role
- _2 private name(s) not listed_

### `app/modules/design/files.py`

Single-file SharePoint storage for Design records other than drawing

- `async store_file(folder: str, upload: UploadFile)`: Uploads one file; returns {name, path, size}. Raises a readable 4xx/5xx.
- `async remove_file(path: str \| None)`: 
- `async stream_file(path: str \| None, file_name: str, download: bool=False)`: 

### `app/modules/design/models/bom.py`

- class `DesignBom(Base, TimestampMixin, SoftDeleteMixin)`: Engineering BOM of one product/assembly (an Item Master code).
- class `DesignBomRevision(Base, TimestampMixin, SoftDeleteMixin)`: 
- class `DesignBomLine(Base, TimestampMixin)`: One child of the assembly. Until Store creates the item code, a line

### `app/modules/design/models/change_notice.py`

- class `DesignChangeNotice(Base, TimestampMixin, SoftDeleteMixin)`: Engineering Change Notice — the authorisation to change one or more
- class `DesignChangeNoticeDocument(Base, TimestampMixin)`: One affected document on an ECN, with what has to change in it.
- class `DesignChangeNoticeBom(Base, TimestampMixin)`: An affected BOM on an ECN — its next BOM revision is raised under it.
- class `DesignEcnAcknowledgement(Base, TimestampMixin)`: One department's confirmation that it has acted on a released ECN

### `app/modules/design/models/change_request.py`

- class `DesignChangeRequest(Base, TimestampMixin, SoftDeleteMixin)`: Engineering Change Request — anyone asks for a change to released
- class `DesignChangeRequestItem(Base, TimestampMixin)`: An affected drawing or BOM (exactly one of document_id / bom_id).
- class `DesignEcrVote(Base, TimestampMixin)`: 

### `app/modules/design/models/document.py`

- class `DesignDocument(Base, TimestampMixin, SoftDeleteMixin)`: One controlled engineering document (drawing, spec, calculation…).
- class `DesignDocumentRevision(Base, TimestampMixin, SoftDeleteMixin)`: R0, R1, R2… of a document. `created_by_id` is the author; the
- class `DesignRevisionFile(Base, TimestampMixin, SoftDeleteMixin)`: A file on one revision, stored in SharePoint under

### `app/modules/design/models/event.py`

- class `DesignEvent(Base)`: Human-readable workflow timeline + comment thread for a document

### `app/modules/design/models/library.py`

- class `DesignStandard(Base, TimestampMixin, SoftDeleteMixin)`: A standard the drawings are made to (RDSO spec, IS, EN, customer
- class `DesignStandardPart(Base, TimestampMixin, SoftDeleteMixin)`: A reusable part designers should pick before drawing a new one —
- class `DesignTemplate(Base, TimestampMixin, SoftDeleteMixin)`: Title block, drawing sheet, BOM sheet, transmittal, ECN notice
- class `DesignItemApprovedMake(Base, TimestampMixin)`: Technically approved make/model for an Item Master code — Design's
- class `DesignChecklist(Base, TimestampMixin, SoftDeleteMixin)`: Review checklist for one document type (or `bom`), optionally one
- class `DesignChecklistItem(Base, TimestampMixin)`: 
- class `DesignReviewResult(Base, TimestampMixin)`: One checklist answer from one check of a revision (document or BOM).

### `app/modules/design/models/request.py`

- class `DesignRequest(Base, TimestampMixin, SoftDeleteMixin)`: Incoming design work. The technical requirement is revisable: each
- class `DesignRequirementRevision(Base, TimestampMixin)`: History of a request's requirement text — revision 0 is the original.
- class `DesignTaskDeliverable(Base, TimestampMixin)`: Links a Project Management task (pm_project_tasks) to the drawing or

### `app/modules/design/models/setting.py`

- class `DesignSetting(Base, TimestampMixin)`: Single-row Design configuration (row id 1). Plain values the Design
- class `DesignTeamMember(Base, TimestampMixin)`: Who is on the Design team and in what role. Empty team = not set up

### `app/modules/design/models/submission.py`

- class `DesignCustomerSubmission(Base, TimestampMixin, SoftDeleteMixin)`: A transmittal of drawing revisions to a customer for approval.
- class `DesignSubmissionLine(Base, TimestampMixin)`: One drawing revision on a submission and the customer's verdict on it.
- class `DesignSubmissionComment(Base, TimestampMixin)`: A customer comment turned into an action for a designer.

### `app/modules/design/order_project_links.py`

Design / Electrical / Hydraulic <-> PM projects and their Units (projects/so_projects.py).

- `clean_op_link(db: Session, data: dict, *, current_project_id: int \| None=None, current_element_id: int \| No…`: Validate the project and unit fields in `data` (a create payload, or the
- `op_label_maps(db: Session, rows)`: 
- `fill_op_labels(db: Session, rows, responses)`: Sets order_project_number / _element_no / _element_label / _display on
- `set_op_label(resp, row, maps)`: 
- `line_item_id(db: Session, line: SalesOrderLine)`: The Item Master code of the RRV a line sells: the line's own product
- `line_model(db: Session, line: SalesOrderLine)`: (key, display name) of a line's RRV model — lines of the same model
- `released_bom_for_item(db: Session, item_id: int \| None)`: (bom, released revision) of an item's released Design BOM — the
- `on_order_project(db: Session, project: PmProject, so: SalesOrder, actor: User \| None, new_elements: list[PmP…`: register_project_hook: design requests for new models, repeat models noted.
- `project_drawings(db: Session, request_ids: list[int])`: 
- `design_cells(db: Session, project: PmProject, elements: list[PmProjectElement])`: 
- `project_design_cell(db: Session, project: PmProject)`: Design cell of a project WITHOUT units: requests, BOMs, drawings and engineering jobs linked to
- `on_customer_approval(db: Session, document_ids: list[int], *, on: date, actor: User \| None)`: After customer approvals were recorded: for every project whose
- _9 private name(s) not listed_

### `app/modules/design/routes/boms.py`

Engineering BOMs: register, R0 draft with lines, check → release with

- `get_bom(db: Session, bom_id: int, lock: bool=False, user: User \| None=None)`: 
- `bom_detail(db: Session, bom: DesignBom, user: User)`: 
- `async list_boms(status_filter: str \| None=Query(None, alias='status'), product_item_id: int \| None=None, pm…`: 
- `async bom_lines_template(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: Excel template for loading BOM lines into the New BOM / draft revision form.
- `async import_bom_lines(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(require_ap…`: Reads BOM lines from Excel / CSV into the form — nothing is saved; the
- `async new_item_requests(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: Open BOM lines still waiting for an Item Master code.
- `async create_bom(payload: DesignBomCreate, db: Session=Depends(get_db), user: User=Depends(require_app_access…`: 
- `async get_bom_detail(bom_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('design'…`: 
- `async update_bom(bom_id: int, payload: DesignBomUpdate, db: Session=Depends(get_db), user: User=Depends(requi…`: 
- `async delete_bom(bom_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: 
- `async obsolete_bom(bom_id: int, payload: DesignBomObsoletePayload, db: Session=Depends(get_db), user: User=De…`: 
- `async reactivate_bom(bom_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('design'…`: 
- `async start_bom_revision(bom_id: int, payload: DesignBomRevisionCreate, db: Session=Depends(get_db), user: Us…`: Next revision, starting as a copy of the released lines.
- `async comment_bom(bom_id: int, payload: DesignCommentPayload, db: Session=Depends(get_db), user: User=Depends…`: 
- `async update_bom_revision(revision_id: int, payload: DesignBomRevisionUpdate, db: Session=Depends(get_db), us…`: 
- `async discard_bom_revision(revision_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acce…`: 
- `async submit_bom_revision(revision_id: int, payload: DesignBomSubmitPayload, background_tasks: BackgroundTask…`: 
- `async recall_bom_revision(revision_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: 
- `async review_bom_revision(revision_id: int, payload: DesignBomDecisionPayload, db: Session=Depends(get_db), u…`: 
- `async approve_bom_revision(revision_id: int, payload: DesignBomDecisionPayload, db: Session=Depends(get_db), …`: 
- `release_bom_revision(db: Session, bom: DesignBom, rev: DesignBomRevision, user: User, comment: str \| None, a…`: Makes `rev` the released BOM (release blockers checked first — 409
- `async explode_bom(bom_id: int, revision_id: int \| None=None, db: Session=Depends(get_db), user: User=Depends…`: 
- `async export_bom(bom_id: int, revision_id: int \| None=None, db: Session=Depends(get_db), user: User=Depends(…`: Multi-level BOM sheet (CSV, opens in Excel) — the hand-over to Store/Purchase.
- `async where_used(store_item_id: int \| None=None, document_id: int \| None=None, db: Session=Depends(get_db),…`: For an item: BOMs using it + its drawings. For a drawing: BOMs whose
- _13 private name(s) not listed_

### `app/modules/design/routes/change_notices.py`

Engineering Change Notices. Normally created from an approved ECR (the

- `released_under_ecn(db: Session, ecn: DesignChangeNotice)`: 'DOC-NO R1' / 'BOM-NO R2' for every drawing or BOM revision raised
- `in_flight_under_ecn(db: Session, ecn: DesignChangeNotice)`: 'DOC-NO R1 is in review' etc. for every drawing revision under this ECN
- `can_acknowledge(db: Session, user: User, department: str)`: 
- `set_documents(db: Session, ecn: DesignChangeNotice, rows: list[DesignChangeNoticeDocumentPayload])`: 
- `set_boms(db: Session, ecn: DesignChangeNotice, rows: list[DesignChangeNoticeBomPayload])`: 
- `async list_change_notices(status_filter: str \| None=Query(None, alias='status'), priority: str \| None=None,…`: 
- `async create_change_notice(payload: DesignChangeNoticeCreate, db: Session=Depends(get_db), user: User=Depends…`: 
- `async get_change_notice(ecn_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('desi…`: 
- `async update_change_notice(ecn_id: int, payload: DesignChangeNoticeUpdate, db: Session=Depends(get_db), user:…`: 
- `async submit_change_notice(ecn_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('d…`: 
- `async approve_change_notice(ecn_id: int, payload: DesignChangeNoticeDecisionPayload, db: Session=Depends(get_…`: 
- `async reject_change_notice(ecn_id: int, payload: DesignChangeNoticeDecisionPayload, db: Session=Depends(get_d…`: 
- `async implement_change_notice(ecn_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), us…`: 
- `async cancel_change_notice(ecn_id: int, payload: DesignChangeNoticeCancelPayload, db: Session=Depends(get_db)…`: 
- `async comment_change_notice(ecn_id: int, payload: DesignCommentPayload, db: Session=Depends(get_db), user: Us…`: 
- `async delete_change_notice(ecn_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('d…`: 
- `async update_effectivity(ecn_id: int, payload: DesignEcnEffectivityPayload, db: Session=Depends(get_db), user…`: Effectivity and stock/WIP disposition — settable until release.
- `async acknowledge_change_notice(ecn_id: int, payload: DesignEcnAcknowledgePayload, db: Session=Depends(get_db…`: A department confirms it has acted on the released ECN; the last
- _9 private name(s) not listed_

### `app/modules/design/routes/change_requests.py`

Engineering Change Requests: anyone with the Design app (including

- `check_edit(user: User, ecr: DesignChangeRequest, head: bool)`: 
- `check_impact(user: User, ecr: DesignChangeRequest, head: bool, team: bool)`: 
- `check_vote(user: User, ecr: DesignChangeRequest)`: 
- `check_decide(user: User, ecr: DesignChangeRequest, head: bool)`: 
- `check_withdraw(user: User, ecr: DesignChangeRequest)`: 
- `allowed_actions(db: Session, user: User, ecr: DesignChangeRequest, ecn_id: int \| None)`: 
- `async list_change_requests(status_filter: str \| None=Query(None, alias='status'), source: str \| None=None, …`: 
- `async create_change_request(payload: DesignChangeRequestCreate, background_tasks: BackgroundTasks, db: Sessio…`: Anyone with the Design app may raise an ECR (plan: Production, Quality,
- `async get_change_request(ecr_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('des…`: 
- `async update_change_request(ecr_id: int, payload: DesignChangeRequestUpdate, db: Session=Depends(get_db), use…`: 
- `async record_impact(ecr_id: int, payload: DesignEcrImpactPayload, db: Session=Depends(get_db), user: User=Dep…`: 
- `async vote(ecr_id: int, payload: DesignEcrVotePayload, background_tasks: BackgroundTasks, db: Session=Depends…`: 
- `async decide(ecr_id: int, payload: DesignEcrDecisionPayload, background_tasks: BackgroundTasks, db: Session=D…`: 
- `async reopen(ecr_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: 
- `async withdraw(ecr_id: int, payload: DesignCommentPayload, db: Session=Depends(get_db), user: User=Depends(re…`: 
- `async comment(ecr_id: int, payload: DesignCommentPayload, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async create_ecn(ecr_id: int, payload: DesignEcrToEcnPayload, db: Session=Depends(get_db), user: User=Depends…`: Turns an approved ECR into its ECN — already approved (the board
- _6 private name(s) not listed_

### `app/modules/design/routes/dashboard.py`

Design landing page KPIs and the "My Tasks" queue.

- `build_my_tasks(db: Session, user: User)`: 
- `async my_tasks(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')), _tab: User=Depe…`: 
- `async dashboard(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')), _tab: User=Dep…`: 
- _6 private name(s) not listed_

### `app/modules/design/routes/documents.py`

Design document register: create (with its R0 draft), list, detail,

- `get_document(db: Session, document_id: int, lock: bool=False, user: User \| None=None)`: 
- `machine_label(project: Project \| None)`: 
- `standard_label(standard: DesignStandard \| None)`: 
- `document_responses(db: Session, docs: list[DesignDocument])`: 
- `document_detail(db: Session, doc: DesignDocument, user: User)`: 
- `validate_links(db: Session, *, pm_project_id=None, erp_project_id=None, store_item_id=None, department_id=Non…`: 
- `validate_ecn_link(db: Session, doc: DesignDocument, ecn_id: int \| None)`: A revision can only be raised under an approved ECN that lists this document.
- `list_documents_query(db: Session, *, status: str \| None=None, document_type: str \| None=None, discipline: s…`: Shared by the register and the Master Document List export. `status`
- `async list_documents(status_filter: str \| None=Query(None, alias='status'), document_type: str \| None=None,…`: 
- `async create_document(payload: DesignDocumentCreate, db: Session=Depends(get_db), user: User=Depends(require_…`: 
- `async get_document_detail(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: 
- `async update_document(document_id: int, payload: DesignDocumentUpdate, db: Session=Depends(get_db), user: Use…`: 
- `async delete_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('d…`: 
- `async obsolete_document(document_id: int, payload: DesignDocumentObsoletePayload, db: Session=Depends(get_db)…`: 
- `async reactivate_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: 
- `async start_revision(document_id: int, payload: DesignRevisionCreate, db: Session=Depends(get_db), user: User…`: 
- `async add_comment(document_id: int, payload: DesignCommentPayload, db: Session=Depends(get_db), user: User=De…`: 
- _4 private name(s) not listed_

### `app/modules/design/routes/insights.py`

Phase-4 Design reports (alongside reports.py's summary and MDL):

- `async revision_history(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('…`: 
- `async customer_approvals(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: 
- `async change_register(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: ECR → ECN register with the time from request to release.
- `async milestone_status(db: Session=Depends(get_db))`: 
- `async workload(db: Session=Depends(get_db))`: Per team member: open/overdue PM tasks, tasks completed and how many on time.
- `async first_time_right(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: Drawings sent to a customer: share released without any customer
- _1 private name(s) not listed_

### `app/modules/design/routes/library.py`

Design Library — standards, standard parts, templates, approved makes —

- `async list_standards(current_only: bool=False, search: str \| None=None, db: Session=Depends(get_db), _tab: U…`: 
- `async create_standard(payload: DesignStandardCreate, db: Session=Depends(get_db), user: User=Depends(require_…`: 
- `async update_standard(standard_id: int, payload: DesignStandardUpdate, db: Session=Depends(get_db), user: Use…`: 
- `async delete_standard(standard_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('d…`: 
- `async upload_standard_file(standard_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: U…`: 
- `async get_standard_file(standard_id: int, download: bool=False, db: Session=Depends(get_db), _tab: User=Depen…`: 
- `async list_makes(store_item_id: int \| None=None, search: str \| None=None, db: Session=Depends(get_db), _use…`: 
- `async create_make(payload: DesignApprovedMakeCreate, db: Session=Depends(get_db), user: User=Depends(require_…`: 
- `async update_make(make_id: int, payload: DesignApprovedMakeUpdate, db: Session=Depends(get_db), user: User=De…`: 
- `async delete_make(make_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: 
- `async list_parts(discipline: str \| None=None, search: str \| None=None, db: Session=Depends(get_db), _user: …`: 
- `async create_part(payload: DesignStandardPartCreate, db: Session=Depends(get_db), user: User=Depends(require_…`: 
- `async update_part(part_id: int, payload: DesignStandardPartUpdate, db: Session=Depends(get_db), user: User=De…`: 
- `async delete_part(part_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: 
- `async list_templates(db: Session=Depends(get_db), _user: User=Depends(require_app_access('design')))`: 
- `async upload_template(kind: str=Form(...), name: str=Form(...), description: str \| None=Form(None), file: Up…`: 
- `async get_template_file(template_id: int, download: bool=True, db: Session=Depends(get_db))`: 
- `async delete_template(template_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('d…`: 
- `async list_checklists(db: Session=Depends(get_db), _user: User=Depends(require_app_access('design')))`: 
- `async create_checklist(payload: DesignChecklistCreate, db: Session=Depends(get_db), user: User=Depends(requir…`: 
- `async update_checklist(checklist_id: int, payload: DesignChecklistUpdate, db: Session=Depends(get_db), user: …`: 
- `async delete_checklist(checklist_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access(…`: 
- _10 private name(s) not listed_

### `app/modules/design/routes/lookups.py`

Picker options for Design forms. Design engineers link documents to

- `async lookup_users(db: Session=Depends(get_db))`: Only people who can actually open a revision — checker/approver
- `async lookup_projects(search: str \| None=None, db: Session=Depends(get_db))`: 
- `async lookup_machines(search: str \| None=None, db: Session=Depends(get_db))`: 
- `async lookup_items(search: str \| None=None, limit: int=Query(50, ge=1, le=500), db: Session=Depends(get_db))`: 
- `async lookup_departments(db: Session=Depends(get_db))`: 
- `async lookup_documents(search: str \| None=None, limit: int=Query(100, ge=1, le=1000), db: Session=Depends(ge…`: Active documents for the ECN "affected documents" picker.
- `async lookup_customers(search: str \| None=None, db: Session=Depends(get_db))`: CRM organizations — the customers drawings and submissions are for.
- `async lookup_crm_records(source: str='inquiry', search: str \| None=None, db: Session=Depends(get_db))`: BD inquiries/tenders a design request can reference.
- `async lookup_standards(db: Session=Depends(get_db))`: 
- `async lookup_quality_records(kind: str='ncr', search: str \| None=None, db: Session=Depends(get_db))`: NCRs / CAPAs an ECR can come from.
- `async lookup_boms(search: str \| None=None, released_only: bool=False, db: Session=Depends(get_db))`: 
- `async lookup_released_documents(search: str \| None=None, db: Session=Depends(get_db))`: Drawings with a released revision — what an ECR can be raised against.
- `async lookup_awaiting_customer(customer_id: int \| None=None, db: Session=Depends(get_db), user: User=Depends…`: Revisions approved internally and waiting for the customer — the
- `async lookup_milestones(pm_project_id: int, db: Session=Depends(get_db))`: 

### `app/modules/design/routes/reports.py`

Design reports: register summary and the Master Document List (MDL) —

- `async report_summary(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: 
- `async master_document_list(status_filter: str \| None=Query(None, alias='status'), document_type: str \| None…`: 

### `app/modules/design/routes/requests.py`

Incoming design work and the designer's day:

- `design_department_ids(db: Session)`: Departments whose WBS elements are Design's: the department master's
- `async list_requests(status_filter: str \| None=Query(None, alias='status'), source: str \| None=None, waiting…`: 
- `async create_request(payload: DesignRequestCreate, background_tasks: BackgroundTasks, db: Session=Depends(get…`: Anyone with the Design app (BD included) can bring work to Design.
- `async get_request(request_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('design…`: 
- `async update_request(request_id: int, payload: DesignRequestUpdate, db: Session=Depends(get_db), user: User=D…`: 
- `async revise_requirement(request_id: int, payload: DesignRequestRevisePayload, db: Session=Depends(get_db), u…`: 
- `async acknowledge_requirement(request_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_ac…`: 
- `async change_status(request_id: int, payload: DesignRequestStatusPayload, background_tasks: BackgroundTasks, …`: 
- `async set_waiting(request_id: int, payload: DesignRequestWaitingPayload, db: Session=Depends(get_db), user: U…`: 
- `async comment_request(request_id: int, payload: DesignCommentPayload, db: Session=Depends(get_db), user: User…`: 
- `async design_milestones(include_closed: bool=False, db: Session=Depends(get_db), _user: User=Depends(require_…`: Project WBS elements owned by the Design department, with what Design
- `async milestone_evidence(milestone_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_acce…`: 
- `async my_work(include_done: bool=False, db: Session=Depends(get_db), user: User=Depends(require_app_access('d…`: 
- `async link_deliverable(payload: DesignTaskDeliverableCreate, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async unlink_deliverable(link_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('de…`: 
- _10 private name(s) not listed_

### `app/modules/design/routes/revisions.py`

Revision workflow: draft edits and files, submit → check → approve/release,

- `async update_revision(revision_id: int, payload: DesignRevisionUpdate, db: Session=Depends(get_db), user: Use…`: 
- `async discard_revision(revision_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('…`: 
- `async upload_files(revision_id: int, files: list[UploadFile]=File(...), file_role: str=Form('primary'), db: S…`: 
- `async remove_file(revision_id: int, file_id: int, db: Session=Depends(get_db), user: User=Depends(require_app…`: 
- `async get_file_content(file_id: int, download: bool=Query(False), db: Session=Depends(get_db), user: User=Dep…`: Streams a revision file through the app-only Graph token — never the
- `async submit_revision(revision_id: int, payload: DesignRevisionSubmitPayload, background_tasks: BackgroundTas…`: 
- `async recall_revision(revision_id: int, payload: DesignRevisionRecallPayload, db: Session=Depends(get_db), us…`: 
- `async review_revision(revision_id: int, payload: DesignRevisionDecisionPayload, db: Session=Depends(get_db), …`: 
- `async approve_revision(revision_id: int, payload: DesignRevisionDecisionPayload, db: Session=Depends(get_db),…`: 
- `release_revision(db: Session, doc: DesignDocument, rev: DesignDocumentRevision, user: User, comment: str \| N…`: Makes `rev` the controlled revision: the previous released one is
- `async release_customer_approved(revision_id: int, payload: DesignRevisionReleasePayload, db: Session=Depends(…`: Releases a revision that waited at `approved` for the customer. Needs
- _4 private name(s) not listed_

### `app/modules/design/routes/settings.py`

Design Settings — plain values the Design head maintains (team roles,

- `async read_settings(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: 
- `async my_role(db: Session=Depends(get_db), user: User=Depends(require_app_access('design')))`: The caller's Design role — the frontend uses it to hide team-only buttons.
- `async update_settings(payload: DesignSettingsUpdate, db: Session=Depends(get_db), user: User=Depends(require_…`: 
- _3 private name(s) not listed_

### `app/modules/design/routes/submissions.py`

Customer drawing approval: a submission (transmittal) of approved drawing

- `check_edit(user: User, sub: DesignCustomerSubmission, head: bool)`: 
- `check_send(user: User, sub: DesignCustomerSubmission, head: bool)`: 
- `check_record(user: User, sub: DesignCustomerSubmission, head: bool)`: 
- `check_cancel(user: User, sub: DesignCustomerSubmission, head: bool)`: 
- `allowed_actions(user: User, sub: DesignCustomerSubmission, head: bool, decision_head: bool \| None=None)`: `head` = Design head or admin (management); `decision_head` = a real Design head
- `async list_submissions(status_filter: str \| None=Query(None, alias='status'), customer_id: int \| None=None,…`: 
- `async create_submission(payload: DesignCustomerSubmissionCreate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async get_submission(submission_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('…`: 
- `async update_submission(submission_id: int, payload: DesignCustomerSubmissionUpdate, db: Session=Depends(get_…`: 
- `async delete_submission(submission_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: 
- `async send_submission(submission_id: int, payload: DesignSubmissionSendPayload, db: Session=Depends(get_db), …`: 
- `async record_response(submission_id: int, payload: DesignSubmissionResponsePayload, background_tasks: Backgro…`: 
- `async cancel_submission(submission_id: int, payload: DesignSubmissionCancelPayload, db: Session=Depends(get_d…`: 
- `async upload_letter(submission_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: User=D…`: 
- `async get_letter(submission_id: int, download: bool=False, db: Session=Depends(get_db), user: User=Depends(re…`: 
- `async add_action(submission_id: int, payload: DesignSubmissionCommentCreate, background_tasks: BackgroundTask…`: A customer comment as an action item for a designer.
- `async close_action(comment_id: int, payload: DesignSubmissionCommentClosePayload, db: Session=Depends(get_db)…`: 
- _7 private name(s) not listed_

### `app/modules/design/schemas/bom.py`

- class `DesignBomLinePayload(BaseModel)`: 
- class `DesignBomLineResponse(BaseModel)`: 
- class `DesignBomCreate(BaseModel)`: Creates the BOM and its R0 draft with the given lines.
- class `DesignBomUpdate(BaseModel)`: 
- class `DesignBomRevisionUpdate(BaseModel)`: 
- class `DesignBomRevisionCreate(BaseModel)`: 
- class `DesignBomSubmitPayload(BaseModel)`: 
- class `DesignBomDecisionPayload(BaseModel)`: 
- class `DesignBomObsoletePayload(BaseModel)`: 
- class `DesignBomRevisionResponse(BaseModel)`: 
- class `DesignBomResponse(BaseModel)`: 
- class `DesignBomDetail(DesignBomResponse)`: 
- class `DesignBomExplosionRow(BaseModel)`: One row of the multi-level explosion of the released BOM.
- class `DesignNewItemRequest(BaseModel)`: A BOM line still waiting for Store to create its item code.

### `app/modules/design/schemas/change_notice.py`

- class `DesignChangeNoticeDocumentPayload(BaseModel)`: 
- class `DesignChangeNoticeDocumentResponse(BaseModel)`: 
- class `DesignChangeNoticeBomPayload(BaseModel)`: 
- class `DesignChangeNoticeBomResponse(BaseModel)`: 
- class `DesignEcnAcknowledgementResponse(BaseModel)`: 
- class `DesignEcnAcknowledgePayload(BaseModel)`: 
- class `DesignEcnEffectivityPayload(BaseModel)`: Effectivity and stock/WIP disposition — editable until release.
- class `DesignChangeNoticeCreate(BaseModel)`: 
- class `DesignChangeNoticeUpdate(BaseModel)`: Draft-only partial update; `documents`, when sent, replaces the list.
- class `DesignChangeNoticeDecisionPayload(BaseModel)`: 
- class `DesignChangeNoticeCancelPayload(BaseModel)`: 
- class `DesignChangeNoticeResponse(BaseModel)`: 
- class `DesignChangeNoticeDetail(DesignChangeNoticeResponse)`: 

### `app/modules/design/schemas/change_request.py`

- class `DesignChangeRequestItemPayload(BaseModel)`: 
- class `DesignChangeRequestItemResponse(BaseModel)`: 
- class `DesignEcrVoteResponse(BaseModel)`: 
- class `DesignChangeRequestCreate(BaseModel)`: 
- class `DesignChangeRequestUpdate(BaseModel)`: 
- class `DesignEcrImpactPayload(BaseModel)`: 
- class `DesignEcrVotePayload(BaseModel)`: 
- class `DesignEcrDecisionPayload(BaseModel)`: 
- class `DesignEcrToEcnPayload(BaseModel)`: Creates the ECN from an approved ECR.
- class `DesignChangeRequestResponse(BaseModel)`: 
- class `DesignChangeRequestDetail(DesignChangeRequestResponse)`: 

### `app/modules/design/schemas/dashboard.py`

- class `DesignLookupOption(BaseModel)`: 
- class `DesignTaskItem(BaseModel)`: One row of "waiting on me" — a revision (kind review/approve/returned/
- class `DesignMyTasks(BaseModel)`: 
- class `DesignRecentRelease(BaseModel)`: 
- class `DesignDashboard(BaseModel)`: 
- class `DesignCountRow(BaseModel)`: 
- class `DesignMonthRow(BaseModel)`: 
- class `DesignReportSummary(BaseModel)`: 

### `app/modules/design/schemas/document.py`

- class `DesignDocumentCreate(BaseModel)`: Creates the document and its R0 draft. Files are uploaded afterwards
- class `DesignDocumentUpdate(BaseModel)`: Partial update of the document's identity/associations. Only fields
- class `DesignDocumentObsoletePayload(BaseModel)`: 
- class `DesignDocumentEcnRef(BaseModel)`: 
- class `DesignDocumentResponse(BaseModel)`: 
- class `DesignDocumentSubmissionRef(BaseModel)`: This document on a customer submission.
- class `DesignWhereUsedRow(BaseModel)`: One BOM (and its project) that uses an item or drawing.
- class `DesignDocumentDetail(DesignDocumentResponse)`: 

### `app/modules/design/schemas/event.py`

- class `DesignCommentPayload(BaseModel)`: 
- class `DesignEventResponse(BaseModel)`: 

### `app/modules/design/schemas/library.py`

- class `DesignChecklistItemPayload(BaseModel)`: 
- class `DesignChecklistItemResponse(BaseModel)`: 
- class `DesignChecklistCreate(BaseModel)`: 
- class `DesignChecklistUpdate(BaseModel)`: 
- class `DesignChecklistResponse(BaseModel)`: 
- class `DesignChecklistAnswer(BaseModel)`: 
- class `DesignReviewResultResponse(BaseModel)`: 
- class `DesignStandardCreate(BaseModel)`: 
- class `DesignStandardUpdate(BaseModel)`: 
- class `DesignStandardResponse(BaseModel)`: 
- class `DesignStandardPartCreate(BaseModel)`: 
- class `DesignStandardPartUpdate(BaseModel)`: 
- class `DesignStandardPartResponse(BaseModel)`: 
- class `DesignTemplateResponse(BaseModel)`: 
- class `DesignApprovedMakeCreate(BaseModel)`: 
- class `DesignApprovedMakeUpdate(BaseModel)`: 
- class `DesignApprovedMakeResponse(BaseModel)`: 

### `app/modules/design/schemas/request.py`

- class `DesignRequirementRevisionResponse(BaseModel)`: 
- class `DesignRequestCreate(BaseModel)`: 
- class `DesignRequestUpdate(BaseModel)`: 
- class `DesignRequestRevisePayload(BaseModel)`: New version of the technical requirement (BD revised it).
- class `DesignRequestStatusPayload(BaseModel)`: accept \| start \| hold \| resume \| complete \| cancel \| reopen.
- class `DesignRequestWaitingPayload(BaseModel)`: 
- class `DesignRequestDeliverable(BaseModel)`: A drawing or BOM produced for the request.
- class `DesignRequestResponse(BaseModel)`: 
- class `DesignRequestDetail(DesignRequestResponse)`: 
- class `DesignMilestoneEvidence(BaseModel)`: What Design has released for a project WBS — the evidence the
- class `DesignTaskDeliverableCreate(BaseModel)`: 
- class `DesignWorkTask(BaseModel)`: One of my Project Management tasks, with the deliverable it produces.

### `app/modules/design/schemas/revision.py`

- class `DesignRevisionFileResponse(BaseModel)`: 
- class `DesignRevisionCreate(BaseModel)`: Starts the next revision of a released document.
- class `DesignRevisionUpdate(BaseModel)`: Draft-only edits. Send `ecn_id: null` explicitly to unlink an ECN.
- class `DesignRevisionSubmitPayload(BaseModel)`: Optional last-minute checker/approver override at submission.
- class `DesignRevisionDecisionPayload(BaseModel)`: Checker (review) or approver (approve) decision. `return` sends the
- class `DesignRevisionReleasePayload(BaseModel)`: 
- class `DesignRevisionRecallPayload(BaseModel)`: 
- class `DesignDocumentRevisionResponse(BaseModel)`: 

### `app/modules/design/schemas/setting.py`

- class `DesignTeamMemberPayload(BaseModel)`: 
- class `DesignTeamMemberResponse(BaseModel)`: 
- class `DesignSettingsUpdate(BaseModel)`: 
- class `DesignSettingsResponse(BaseModel)`: 

### `app/modules/design/schemas/submission.py`

- class `DesignSubmissionLinePayload(BaseModel)`: 
- class `DesignSubmissionLineResponse(BaseModel)`: 
- class `DesignSubmissionCommentResponse(BaseModel)`: 
- class `DesignCustomerSubmissionCreate(BaseModel)`: 
- class `DesignCustomerSubmissionUpdate(BaseModel)`: 
- class `DesignSubmissionSendPayload(BaseModel)`: 
- class `DesignSubmissionLineResponsePayload(BaseModel)`: 
- class `DesignSubmissionResponsePayload(BaseModel)`: The customer's answer — per drawing — and optional action items.
- class `DesignSubmissionCommentCreate(BaseModel)`: 
- class `DesignSubmissionCommentClosePayload(BaseModel)`: 
- class `DesignSubmissionCancelPayload(BaseModel)`: 
- class `DesignCustomerSubmissionResponse(BaseModel)`: 
- class `DesignCustomerSubmissionDetail(DesignCustomerSubmissionResponse)`: 

### `app/modules/design/scope.py`

Design records on the central data scope (core/data_scope.py).

- _5 private name(s) not listed_

### `app/modules/design/service.py`

Plain-function helpers for the Design module: document/ECN numbers, the

- `generate_document_number(db: Session, document_type: str)`: <TYPE>-[YEAR]-[NUMBER], e.g. DWG-2026-0001 — sequence per type per year.
- `generate_ecn_number(db: Session)`: ECN-[YEAR]-[NUMBER], sequence scoped per year.
- `revision_label(index: int)`: 
- `utcnow()`: 
- `as_aware(value: datetime \| None)`: SQLite hands timestamps back naive; Postgres hands them back aware.
- `days_since(value: datetime \| None)`: 
- `is_admin(user: User)`: 
- `may_delete(user: User, record, tab: str)`: The company delete rule (see app.core.permissions.ensure_can_delete)
- `user_name(user: User \| None)`: 
- `users_by_id(db: Session, ids)`: 
- `ref(doc: DesignDocument, rev: DesignDocumentRevision \| None=None)`: 
- `live_revisions(doc: DesignDocument)`: 
- `open_revision(doc: DesignDocument)`: 
- `released_revision(doc: DesignDocument)`: 
- `latest_revision(doc: DesignDocument)`: 
- `ever_released(doc: DesignDocument)`: 
- `display_status(doc: DesignDocument)`: One status for the register: obsolete, released, revising (released
- `add_event(db: Session, action: str, actor: User \| None, *, document_id: int \| None=None, revision_id: int \…`: 
- `notify(db: Session, user_id: int \| None, actor: User, title: str, message: str, notification_type: str, enti…`: notify_user, minus the self-notification when the actor is the
- `get_workflow_user(db: Session, user_id: int, role: str)`: Loads a person being named as checker/approver and makes sure they
- `ensure_assignee_rule(db: Session, user: User, key: str, person_id: int \| None, current_id: int \| None=None)`: The role's "Assign to" rule for this field (core/assignee_rules.py,
- `validate_signatories(db: Session, author_id: int \| None, reviewer_id: int \| None, approver_id: int \| None)`: Four-eyes rule for whatever is set: checker and approver are two
- class `Denied(NamedTuple)`: 
- `ensure(denied: 'Denied \| None')`: 
- `check_edit_document(user: User, doc: DesignDocument)`: 
- `check_manage_draft(user: User, doc: DesignDocument, rev: DesignDocumentRevision)`: Editing a revision's summary/signatories/files, or submitting it.
- `check_recall(user: User, doc: DesignDocument, rev: DesignDocumentRevision)`: 
- `check_review(user: User, doc: DesignDocument, rev: DesignDocumentRevision, reviewer: User \| None)`: 
- `check_approve(user: User, doc: DesignDocument, rev: DesignDocumentRevision, approver: User \| None)`: 
- `check_new_revision(user: User, doc: DesignDocument)`: 
- `check_release(user: User, doc: DesignDocument, rev: DesignDocumentRevision, can_release: bool)`: Releasing a revision that stopped at `approved` because the customer
- `check_discard_revision(user: User, doc: DesignDocument, rev: DesignDocumentRevision)`: 
- `check_obsolete(user: User, doc: DesignDocument)`: 
- `check_reactivate(user: User, doc: DesignDocument)`: 
- `check_delete_document(user: User, doc: DesignDocument)`: 
- `allowed_document_actions(user: User, doc: DesignDocument, *, viewer: bool=False, head: bool=False)`: What the detail page may offer `user` right now. Revision-level
- `check_ecn_edit(user: User, ecn: DesignChangeNotice)`: 
- `check_ecn_decide(user: User, ecn: DesignChangeNotice, approver: User \| None)`: 
- `check_ecn_implement(user: User, ecn: DesignChangeNotice, *, raiser_id: int \| None=None, head_for_decision: b…`: Four-eyes on "implemented": whoever created the ECN or raised the ECR it came from can never confir…
- `check_ecn_cancel(user: User, ecn: DesignChangeNotice, *, head: bool=False, released_refs=(), in_flight_refs=(…`: Draft/submitted ECNs can always be cancelled. An approved ECN can be
- `check_ecn_delete(user: User, ecn: DesignChangeNotice)`: 
- `allowed_ecn_actions(user: User, ecn: DesignChangeNotice, *, head: bool=False, released_refs=(), in_flight_ref…`: 
- _4 private name(s) not listed_

### `app/modules/design/whereused.py`

Where-used: every BOM (and through it, every project) that uses an Item

- `where_used_document(db: Session, document_id: int)`: 
- `where_used_item(db: Session, store_item_id: int)`: 
- `drawings_for_item(db: Session, store_item_id: int)`: 
- _1 private name(s) not listed_

