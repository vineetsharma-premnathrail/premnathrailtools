# Code reference (backend): electrical

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/electrical/access.py`

Electrical on the central authorization framework.

- `job_scope_expr(db: Session, user)`: SQL filter on ElectricalJob for the user's scope; None = everything.
- `scope_jobs(query, db: Session, user)`: 
- `scoped_job_ids(db: Session, user)`: Sub-select of job ids in scope (for child lists), or None = all.
- `ensure_job_in_scope(db: Session, user, job: ElectricalJob)`: 
- `notify_job_event(db: Session, background_tasks, event: str, job: ElectricalJob, *, title: str, message: str, …`: Send an Electrical event to subscribed role members who may open the
- `no_engine_approver(db: Session, key: str, perm: str, user: User)`: True when the engine has nobody to route to: the workflow is still the
- `nobody_approves(perm: str)`: 422 for a record that nobody can approve. Admins never approve just
- `live_request(db: Session, entity_type: str, entity_id: int)`: 
- `decide_live(db: Session, req: ApprovalRequest, user: User, decision: str, comment: str \| None)`: Old approve/reject routes on a record with an engine request: decide it
- `submit_and_approve(db: Session, key: str, *, entity_id: int, user: User, title: str, reference: str, context:…`: An approver acting in one step (the pre-engine behaviour): submit to the
- `cancel_live(db: Session, entity_type: str, entity_id: int, user: User, reason: str)`: Withdraw a record's live request when the record goes away. If the
- `apply_revision_approval(db: Session, revision: ElectricalDrawingRevision, actor: User, comment: str \| None, …`: What approving a revision does (old route and engine alike).
- `apply_revision_rejection(db: Session, revision: ElectricalDrawingRevision, actor: User, comment: str, notify_…`: 
- `submit_revision(db: Session, revision: ElectricalDrawingRevision, job: ElectricalJob, user: User)`: Start engine approval of a revision (caller sets status + commits).
- `bom_submission(item: ElectricalBomItem, job: ElectricalJob)`: 
- `submit_bom_item(db: Session, item: ElectricalBomItem, job: ElectricalJob, user: User)`: 
- `approve_bom_item_now(db: Session, item: ElectricalBomItem, job: ElectricalJob, user: User)`: An approver setting a line to 'approved' directly (old one-step flow).
- `can_approve_bom(user: User)`: 
- _6 private name(s) not listed_

### `app/modules/electrical/models/bom.py`

- class `ElectricalBomItem(Base, TimestampMixin, SoftDeleteMixin)`: One component line of a job's electrical BOM. The same row carries

### `app/modules/electrical/models/cable.py`

- class `ElectricalCable(Base, TimestampMixin, SoftDeleteMixin)`: One run in the job's cable schedule: where it goes from and to, what

### `app/modules/electrical/models/document.py`

- class `ElectricalDocument(Base, TimestampMixin, SoftDeleteMixin)`: A file attached to a job — optionally to one of its stages. Bytes

### `app/modules/electrical/models/drawing.py`

- class `ElectricalDrawing(Base, TimestampMixin, SoftDeleteMixin)`: A controlled electrical drawing of one job. Identity only — files
- class `ElectricalDrawingRevision(Base, TimestampMixin, SoftDeleteMixin)`: R0, R1, R2 … of a drawing, each with its own file in SharePoint

### `app/modules/electrical/models/issue.py`

- class `ElectricalIssue(Base, TimestampMixin, SoftDeleteMixin)`: A fault found during assembly, testing or commissioning, and how it

### `app/modules/electrical/models/job.py`

- class `ElectricalJob(Base, TimestampMixin, SoftDeleteMixin)`: The electrical scope of one RRV (rail-road vehicle) build — from the
- class `ElectricalJobStage(Base, TimestampMixin)`: One of the 20 scope stages of a job (see ELECTRICAL_STAGES), seeded

### `app/modules/electrical/models/panel.py`

- class `ElectricalPanel(Base, TimestampMixin, SoftDeleteMixin)`: An electrical panel / enclosure on the RRV — designed in Panel

### `app/modules/electrical/models/test_record.py`

- class `ElectricalTest(Base, TimestampMixin, SoftDeleteMixin)`: One recorded electrical test. A failed test stays on record; fixing

### `app/modules/electrical/routes/bom.py`

A job's electrical BOM, plus the cross-job Purchase Requirements view of

- `async list_bom(job_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- `async create_bom_item(job_id: int, payload: ElectricalBomItemCreate, db: Session=Depends(get_db), user: User=…`: 
- `async update_bom_item(job_id: int, item_id: int, payload: ElectricalBomItemUpdate, db: Session=Depends(get_db…`: 
- `async delete_bom_item(job_id: int, item_id: int, db: Session=Depends(get_db), _perm: User=Depends(_CAN_DELETE…`: 
- `async submit_bom_selection(job_id: int, item_id: int, background_tasks: BackgroundTasks, db: Session=Depends(…`: Sends a line's component selection (make + part number) for approval
- `async link_purchase_requisition(job_id: int, item_id: int, payload: ElectricalBomItemLinkPrPayload, db: Sessi…`: 
- `async unlink_purchase_requisition(job_id: int, item_id: int, db: Session=Depends(get_db), _perm: User=Depends…`: 
- `async list_purchase_requirements(procurement_status: str \| None=Query(None, description='One status, or omit…`: 
- _8 private name(s) not listed_

### `app/modules/electrical/routes/cables.py`

- `async list_cables(job_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- `async create_cable(job_id: int, payload: ElectricalCableCreate, db: Session=Depends(get_db), _perm: User=Depe…`: 
- `async bulk_update_status(job_id: int, payload: ElectricalCableBulkStatusPayload, db: Session=Depends(get_db),…`: Moves several cables to one installation status at once — how the
- `async update_cable(job_id: int, cable_id: int, payload: ElectricalCableUpdate, db: Session=Depends(get_db), _…`: 
- `async delete_cable(job_id: int, cable_id: int, db: Session=Depends(get_db), _perm: User=Depends(_CAN_DELETE))`: 
- _3 private name(s) not listed_

### `app/modules/electrical/routes/dashboard.py`

- `async get_dashboard(db: Session=Depends(get_db), _tab: User=Depends(require_tab_access(ELECTRICAL_APP, 'dashb…`: 

### `app/modules/electrical/routes/documents.py`

- `async list_documents(job_id: int, category: str \| None=None, stage_key: str \| None=None, db: Session=Depend…`: 
- `async upload_documents(job_id: int, title: str=Form(...), category: str=Form('other'), stage_key: str \| None…`: 
- `async get_document_content(document_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: Raw bytes for in-app viewing via the app-only Graph token — never the
- `async delete_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- _2 private name(s) not listed_

### `app/modules/electrical/routes/drawings.py`

Electrical drawing register: drawings per job, each with R0, R1 …

- `async list_drawings(job_id: int \| None=None, drawing_type: str \| None=None, revision_status: str \| None=Qu…`: 
- `async list_job_drawings(job_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- `async create_drawing(job_id: int, title: str=Form(...), drawing_type: str=Form('schematic'), drawing_number: …`: 
- `async get_drawing(drawing_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- `async update_drawing(drawing_id: int, payload: ElectricalDrawingUpdate, db: Session=Depends(get_db), _perm: U…`: 
- `async delete_drawing(drawing_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- `async create_revision(drawing_id: int, change_summary: str=Form(...), file: UploadFile \| None=File(None), db…`: 
- `async upload_revision_file(revision_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: U…`: 
- `async submit_revision(revision_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user:…`: 
- `async approve_revision(revision_id: int, payload: ElectricalRevisionDecisionPayload, db: Session=Depends(get_…`: 
- `async reject_revision(revision_id: int, payload: ElectricalRevisionDecisionPayload, db: Session=Depends(get_d…`: 
- `async discard_revision(revision_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- `async get_revision_content(revision_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- _11 private name(s) not listed_

### `app/modules/electrical/routes/issues.py`

Troubleshooting log — faults found on an RRV's electrical system and how

- `async list_issues(job_id: int \| None=None, status_filter: str \| None=Query(None, alias='status'), severity:…`: 
- `async list_job_issues(job_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- `async create_issue(job_id: int, payload: ElectricalIssueCreate, background_tasks: BackgroundTasks, db: Sessio…`: 
- `async update_issue(issue_id: int, payload: ElectricalIssueUpdate, db: Session=Depends(get_db), user: User=Dep…`: 
- `async resolve_issue(issue_id: int, payload: ElectricalIssueResolvePayload, db: Session=Depends(get_db), user:…`: 
- `async close_issue(issue_id: int, db: Session=Depends(get_db), _perm: User=Depends(_CAN_EDIT))`: 
- `async reopen_issue(issue_id: int, db: Session=Depends(get_db), _perm: User=Depends(_CAN_EDIT))`: 
- `async delete_issue(issue_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- _5 private name(s) not listed_

### `app/modules/electrical/routes/jobs.py`

- `async list_jobs(status_filter: str \| None=Query(None, alias='status'), priority: str \| None=None, phase: st…`: 
- `async create_job(payload: ElectricalJobCreate, background_tasks: BackgroundTasks, db: Session=Depends(get_db)…`: 
- `async get_job(job_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- `async update_job(job_id: int, payload: ElectricalJobUpdate, background_tasks: BackgroundTasks, db: Session=De…`: 
- `async delete_job(job_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- `async hold_job(job_id: int, payload: ElectricalJobReasonPayload, background_tasks: BackgroundTasks, db: Sessi…`: 
- `async resume_job(job_id: int, db: Session=Depends(get_db), _perm: User=Depends(_CAN_HOLD_CLOSE))`: 
- `async cancel_job(job_id: int, payload: ElectricalJobReasonPayload, background_tasks: BackgroundTasks, db: Ses…`: 
- `async close_job(job_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), _perm: User=Depe…`: 
- `async request_inspection(job_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: U…`: Raises a final inspection in Quality for the RRV's electrical system —
- `async update_stage(job_id: int, stage_key: str, payload: ElectricalJobStageUpdate, db: Session=Depends(get_db…`: 
- `async start_stage(job_id: int, stage_key: str, db: Session=Depends(get_db), _perm: User=Depends(_CAN_STAGES))`: 
- `async complete_stage(job_id: int, stage_key: str, payload: ElectricalStageActionPayload, background_tasks: Ba…`: 
- `async mark_stage_not_applicable(job_id: int, stage_key: str, payload: ElectricalJobReasonPayload, db: Session…`: 
- `async reopen_stage(job_id: int, stage_key: str, db: Session=Depends(get_db), _perm: User=Depends(_CAN_STAGES))`: 
- _10 private name(s) not listed_

### `app/modules/electrical/routes/lookups.py`

Picker options and coded lists for Electrical forms. Electrical users

- `async approval_target(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depends(requi…`: Where an approval link (My Approvals, notifications) should open: the
- `async get_meta(user: User=Depends(require_app_access(ELECTRICAL_APP)))`: 
- `async lookup_projects(search: str \| None=None, db: Session=Depends(get_db))`: 
- `async lookup_branches(db: Session=Depends(get_db))`: 
- `async lookup_users(db: Session=Depends(get_db))`: 
- `async lookup_items(search: str \| None=None, limit: int=Query(50, ge=1, le=500), db: Session=Depends(get_db))`: 
- `async lookup_purchase_requisitions(search: str \| None=None, db: Session=Depends(get_db))`: Live PRs to link BOM lines to, newest first — Electrical category first.

### `app/modules/electrical/routes/panels.py`

- `async list_panels(job_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- `async create_panel(job_id: int, payload: ElectricalPanelCreate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async update_panel(job_id: int, panel_id: int, payload: ElectricalPanelUpdate, db: Session=Depends(get_db), u…`: 
- `async delete_panel(job_id: int, panel_id: int, db: Session=Depends(get_db), _perm: User=Depends(_CAN_DELETE))`: 
- _4 private name(s) not listed_

### `app/modules/electrical/routes/testing.py`

Electrical test records — factory tests (Electrical Testing stage) and

- `async list_tests(job_id: int \| None=None, phase: str \| None=None, result: str \| None=None, test_type: str …`: 
- `async list_job_tests(job_id: int, db: Session=Depends(get_db), user: User=Depends(_VIEWER))`: 
- `async create_test(job_id: int, payload: ElectricalTestCreate, background_tasks: BackgroundTasks, db: Session=…`: 
- `async update_test(test_id: int, payload: ElectricalTestUpdate, db: Session=Depends(get_db), _perm: User=Depen…`: 
- `async delete_test(test_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- _4 private name(s) not listed_

### `app/modules/electrical/schemas/bom.py`

- class `ElectricalBomItemCreate(BaseModel)`: 
- class `ElectricalBomItemUpdate(BaseModel)`: 
- class `ElectricalBomItemLinkPrPayload(BaseModel)`: 
- class `ElectricalBomItemResponse(BaseModel)`: 

### `app/modules/electrical/schemas/cable.py`

- class `ElectricalCableCreate(BaseModel)`: 
- class `ElectricalCableUpdate(BaseModel)`: 
- class `ElectricalCableBulkStatusPayload(BaseModel)`: 
- class `ElectricalCableResponse(BaseModel)`: 

### `app/modules/electrical/schemas/document.py`

- class `ElectricalDocumentResponse(BaseModel)`: 

### `app/modules/electrical/schemas/drawing.py`

- class `ElectricalDrawingRevisionResponse(BaseModel)`: 
- class `ElectricalDrawingUpdate(BaseModel)`: 
- class `ElectricalRevisionDecisionPayload(BaseModel)`: 
- class `ElectricalDrawingResponse(BaseModel)`: 

### `app/modules/electrical/schemas/insights.py`

- class `ElectricalLookupOption(BaseModel)`: 
- class `ElectricalStageMeta(BaseModel)`: 
- class `ElectricalMetaResponse(BaseModel)`: Every coded list the Electrical UI needs, served once so labels and
- class `ElectricalPhaseCount(BaseModel)`: 
- class `ElectricalDashboardKpis(BaseModel)`: 
- class `ElectricalDashboardResponse(BaseModel)`: 

### `app/modules/electrical/schemas/issue.py`

- class `ElectricalIssueCreate(BaseModel)`: 
- class `ElectricalIssueUpdate(BaseModel)`: 
- class `ElectricalIssueResolvePayload(BaseModel)`: 
- class `ElectricalIssueResponse(BaseModel)`: 

### `app/modules/electrical/schemas/job.py`

- class `ElectricalJobStageUpdate(BaseModel)`: 
- class `ElectricalJobStageResponse(BaseModel)`: 
- class `ElectricalJobCreate(BaseModel)`: 
- class `ElectricalJobUpdate(BaseModel)`: 
- class `ElectricalJobReasonPayload(BaseModel)`: 
- class `ElectricalStageActionPayload(BaseModel)`: 
- class `ElectricalJobResponse(BaseModel)`: 
- class `ElectricalJobSummary(BaseModel)`: Counters for the detail page's tab badges and QC & Handover panel.
- class `ElectricalJobDetail(ElectricalJobResponse)`: 

### `app/modules/electrical/schemas/panel.py`

- class `ElectricalPanelCreate(BaseModel)`: 
- class `ElectricalPanelUpdate(BaseModel)`: 
- class `ElectricalPanelResponse(BaseModel)`: 

### `app/modules/electrical/schemas/test_record.py`

- class `ElectricalTestCreate(BaseModel)`: 
- class `ElectricalTestUpdate(BaseModel)`: 
- class `ElectricalTestResponse(BaseModel)`: 

### `app/modules/electrical/service.py`

Plain-function helpers for the Electrical module — job numbers, stage

- `generate_job_number(db: Session)`: ELJ-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_test_number(db: Session, job_id: int)`: 
- `generate_issue_number(db: Session, job_id: int)`: 
- `seed_stages(job: ElectricalJob)`: 
- `get_job_or_404(db: Session, job_id: int, lock: bool=False, user: User \| None=None)`: The job, 404 if missing — and, when `user` is given, 403 if it's
- `require_working(job: ElectricalJob, action: str)`: 403-free guard for child-record edits: the job must be open for work.
- `mark_job_started(job: ElectricalJob)`: 
- `project_label(project: Project \| None)`: 
- `user_names(db: Session, ids)`: 
- class `JobFacts()`: 
- `open_failure_ids(db: Session, job_ids: list[int] \| None=None)`: Failed tests with no retest recorded against them. A failed retest is
- `collect_facts(db: Session, job: ElectricalJob)`: 
- `stage_gate_problems(job: ElectricalJob, facts: JobFacts, stage_key: str)`: Everything still standing between `stage_key` and completion, as
- `job_progress(job: ElectricalJob)`: 
- `require_any_tab_action(*pairs: tuple[str, str])`: Dependency factory: passes when the user holds ANY of the given
- `inline_file_headers(file_name: str \| None)`: Content-Disposition for viewing an uploaded file in the browser.
- `outside_jobs_tab(user: User)`: True for someone with Electrical access but no Jobs › View — they open
- `ensure_job_view(user: User, allowed: bool, feature: str)`: 403 unless `allowed` (the caller's feature / alternate-tab check) or
- `can_see_costs(user: User)`: Electrical › RRV Electrical Jobs › BOM costs (sensitive).
- `require_job_feature(feature: str, action: str, *alt_pairs: tuple[str, str])`: Dependency: passes with the job feature action, or ANY of the given
- _3 private name(s) not listed_

