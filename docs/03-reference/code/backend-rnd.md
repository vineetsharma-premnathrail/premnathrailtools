# Code reference (backend): rnd

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/rnd/internal_order_link.py`

The Finance internal order behind an R&D project (2026-10-26).

- `project_label(project: RndProject)`: 
- `closed_reason(project: RndProject)`: Why nothing can be charged to the project any more (None = open).
- `ensure_internal_order_for_rnd_project(db: Session, project: RndProject)`: The project's internal order id; opens it on first use (idempotent).
- `is_auto_order(io: InternalOrder \| None)`: True for the order the system opened for the project; False for a budget
- `sync_internal_order(db: Session, project: RndProject)`: Keep the project's internal order budget / dates / name in step with the
- _1 private name(s) not listed_

### `app/modules/rnd/models/calculation_history.py`

- class `CalculationHistory(Base)`: Cross-tool save/rename/list/delete log — one row per named save,

### `app/modules/rnd/models/document.py`

- class `RndDocument(Base, TimestampMixin, SoftDeleteMixin)`: A file attached to an R&D project. Bytes live in SharePoint; only the pointer and

### `app/modules/rnd/models/feasibility.py`

- class `RndFeasibilityStudy(Base, TimestampMixin)`: The single feasibility study for an R&D project — the four checks

### `app/modules/rnd/models/project.py`

- class `RndProject(Base, TimestampMixin, SoftDeleteMixin)`: An R&D project (SAP PS CJ20 equivalent) — the parent record the

### `app/modules/rnd/models/project_task.py`

- class `RndProjectTask(Base, TimestampMixin)`: Work a project lead hands to a project team member — same flow as the
- class `RndProjectTaskEvent(Base)`: History line on a project task (created / extended / submitted / closed / reopened / cancelled).

### `app/modules/rnd/models/requirement.py`

R&D intake: the formal record of a CRM requirement (Inquiry / Tender) that BD

- class `RndRequirement(Base, TimestampMixin)`: Header of one requirement in R&D: the R&D ID and the current state.
- class `RndRequirementRevision(Base)`: One send of the requirement (R0 first). Carries the review decision.

### `app/modules/rnd/models/requirement_work.py`

R&D work on a CRM requirement (Inquiry / Tender sent via "Send Technical

- class `RndTeamMember(Base, TimestampMixin)`: R&D › Settings: who may create Technical Offers and who may only see
- class `RndRequirementAccess(Base, TimestampMixin)`: What one person may do on one requirement, granted by the R&D head.
- class `RndRequirementTask(Base, TimestampMixin)`: A piece of work the R&D head assigns on a requirement.
- class `RndTaskEvent(Base)`: Everything that happened to a task, in order: created, extended
- class `RndRequirementProjectLink(Base)`: An existing R&D (Prototype / Research) project linked to a CRM
- class `RndRequirementDocVisibility(Base, TimestampMixin)`: One row per requirement document: its category (`category`, see

### `app/modules/rnd/models/task_approval.py`

- class `RndTaskApproval(Base)`: An approval the assignee asks for *while working* on an R&D task — e.g.

### `app/modules/rnd/models/technical_offer.py`

R&D's Technical Offer on a requirement (the answer to CRM's Technical Offer

- class `RndTechnicalOffer(Base, TimestampMixin)`: 

### `app/modules/rnd/models/tool_calculations.py`

Per-tool calculation snapshots — one table per R&D tool, populated

- class `BrakingCalculation(Base)`: 
- class `HydraulicCalculation(Base)`: 
- class `LoadDistributionCalculation(Base)`: 
- class `QmaxCalculation(Base)`: 
- class `SplineCalculation(Base)`: 
- class `TractiveEffortCalculation(Base)`: 
- class `VehiclePerformanceCalculation(Base)`: 

### `app/modules/rnd/routes/dashboard.py`

- `async rnd_dashboard(db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('rnd', 'dashboard')))`: 

### `app/modules/rnd/routes/documents.py`

- `async list_documents(project_id: int \| None=None, doc_type: str \| None=None, search: str \| None=None, limi…`: 
- `async upload_documents(project_id: int \| None=Form(None), pm_project_id: int \| None=Form(None), machine_id:…`: 
- `async preview_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('…`: Short-lived Microsoft-viewer link for the in-portal viewer (Word, Excel, PowerPoint, ...),
- `async get_document_content(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acce…`: Raw bytes for in-app viewing via the app-only Graph token — never the
- `async delete_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('r…`: 
- `async replace_document(document_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: User=…`: Swap the file of a document (e.g. a task's drawing after a correction):
- _9 private name(s) not listed_

### `app/modules/rnd/routes/history.py`

- class `SaveHistoryRequest(BaseModel)`: 
- class `RenameHistoryRequest(BaseModel)`: 
- `require_admin(user: User=Depends(get_current_user))`: 
- `async save_history(body: SaveHistoryRequest, current_user: User=Depends(get_current_user), db: Session=Depend…`: 
- `async list_history(tool_name: ToolName \| None=None, current_user: User=Depends(get_current_user), db: Sessio…`: Returns the current user's own history.
- `async admin_list_history(user_id: int \| None=None, tool_name: ToolName \| None=None, current_user: User=Depe…`: Admin-only: list all users' history, optionally filtered by user_id or tool_name.
- `async admin_list_users_with_history(current_user: User=Depends(require_admin), db: Session=Depends(get_db))`: Admin-only: list all users who have at least one saved calculation.
- `async get_history_detail(calc_id: int, current_user: User=Depends(get_current_user), db: Session=Depends(get_…`: 
- `async rename_history(calc_id: int, body: RenameHistoryRequest, current_user: User=Depends(get_current_user), …`: 
- `async delete_history(calc_id: int, current_user: User=Depends(get_current_user), db: Session=Depends(get_db))`: 
- _6 private name(s) not listed_

### `app/modules/rnd/routes/project_milestones.py`

History (Timeline) of an R&D (Prototype / Research) project.

- `task_event_text(e, t, users: dict)`: One task event as a sentence for a Timeline (project or requirement).
- `async project_history(project_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Everything that happened on the project, newest first: project changes
- _2 private name(s) not listed_

### `app/modules/rnd/routes/project_tasks.py`

Tasks on an R&D (Prototype / Research) project.

- class `TaskParent()`: What a task hangs on: a Prototype / Research project (`rnd`) or a Project
  - `member_ids(self)`
  - `entity_type(self)`
  - `can_manage(self, user: User)`
  - `can_decide(self, user: User)`
  - `fk(self)`
  - `task_filter(self)`
  - `source(self)`
- `pm_manages(db: Session, user: User, p: PmProject, *, decision: bool=False)`: Who gives / reviews R&D tasks on a PM project: admins, the R&D department head(s)
- `machine_manages(db: Session, user: User, *, decision: bool=False)`: Who gives / reviews R&D tasks on a past machine: the R&D head(s), management
- `machine_pickable(db: Session, machine_id: int)`: A past machine: not deleted and not linked to a Project Management project (those are
- `machine_title(m: ErpMachine)`: 
- `async task_access(project_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Whether the current user can hand out top-level tasks (leads / admins), and
- `async pm_task_access(pm_project_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Same for a Project Management project: `can_manage` (admin, R&D head, the project's
- `async machine_task_access(machine_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Same for a past machine of All Projects (R&D heads, management, admins give tasks):
- `async my_project_tasks(include_done: bool=False, db: Session=Depends(get_db), user: User=Depends(get_current_…`: Tasks assigned to me on any R&D project (open by default) — for R&D › My Tasks.
- `async project_task_detail(task_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: One project task on its own page (R&D › R&D Tasks › task): the task, its main task
- `async list_tasks(project_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Leads / admins: every task on the project. Others: tasks assigned to
- `async list_pm_tasks(pm_project_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: R&D tasks on a Project Management project — same visibility rule.
- `async list_machine_tasks(machine_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: R&D tasks on a past machine of All Projects — same visibility rule.
- `async create_project_task(db: Session, user: User, *, project_id: int \| None=None, pm_project_id: int \| Non…`: Create a task on a Prototype / Research project (`project_id`) or on a Project
- `async create_task(project_id: int, title: str=Form(...), assigned_to_id: int=Form(...), due_date: str=Form(..…`: 
- `async create_pm_task(pm_project_id: int, title: str=Form(...), assigned_to_id: int=Form(...), due_date: str=F…`: An R&D task on a Project Management project (from its R&D page).
- `async create_machine_task(machine_id: int, title: str=Form(...), assigned_to_id: int=Form(...), due_date: str…`: An R&D task on a past machine of All Projects.
- `async create_subtask(task_id: int, title: str=Form(...), assigned_to_id: int=Form(...), due_date: str=Form(..…`: The assignee of an open task hands part of it to someone on the project team. `document_ids`:
- class `TaskEditPayload(BaseModel)`: 
- class `TaskProgressPayload(BaseModel)`: A new work status, one checklist step ticked / unticked, or the progress
- `async edit_task(task_id: int, payload: TaskEditPayload, db: Session=Depends(get_db), user: User=Depends(get_c…`: The task's creator (or a lead / admin) changes what, who or when — only while it is open.
- class `ReviewPayload(BaseModel)`: 
- `async extend_task(task_id: int, reason: str=Form(...), new_due_date: str=Form(...), db: Session=Depends(get_d…`: 
- `async complete_task(task_id: int, remarks: str=Form(...), delay_reason: str \| None=Form(None), files: list[U…`: The assignee completes the task (remarks + files; a delay reason when late). Whoever reviews it (its
- `async task_progress(task_id: int, payload: TaskProgressPayload, db: Session=Depends(get_db), user: User=Depen…`: Tick / untick a checklist step or change the work status of an open task —
- `async request_approval(task_id: int, request: str=Form(...), files: list[UploadFile] \| None=File(None), db: …`: Assignee asks whoever created the task (or a lead) to approve something task-related.
- class `ApprovalDecision(BaseModel)`: 
- `async decide_approval(approval_id: int, payload: ApprovalDecision, db: Session=Depends(get_db), user: User=De…`: 
- `async withdraw_approval(approval_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async add_task_update(task_id: int, remarks: str=Form(''), files: list[UploadFile] \| None=File(None), docume…`: Post a note and / or share files on an open task; the task stays open. The assignee's files
- `async reopen_task(task_id: int, payload: ReviewPayload, db: Session=Depends(get_db), user: User=Depends(get_c…`: 
- `async delete_task(task_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Remove a cancelled task for good (with its sub-tasks, history, approval requests and files on the
- `async cancel_task(task_id: int, payload: ReviewPayload, db: Session=Depends(get_db), user: User=Depends(get_c…`: 
- _30 private name(s) not listed_

### `app/modules/rnd/routes/projects.py`

- `async list_projects(stage: str \| None=None, status_filter: str \| None=Query(None, alias='status'), priority…`: 
- `async source_options(kind: str=Query(..., description='product \| inquiry \| tender \| quality_complaint \| n…`: Picker options for a project's origin: [{id, label, sub}] (max 20), only records the user may see.
- `async budget_options(project_id: int \| None=Query(None, description='The project being edited — its current …`: Finance budgets a project can link to: Open / In progress, not held by another project.
- `async create_project(payload: RndProjectCreate, db: Session=Depends(get_db), user: User=Depends(require_app_a…`: 
- `async get_project(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('rnd')))`: 
- `async update_project(project_id: int, payload: RndProjectUpdate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async project_budget_spend(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: Budget, committed (open POs), actual (posted vouchers) and available for the project.
- `async change_stage(project_id: int, payload: RndProjectStagePayload, db: Session=Depends(get_db), user: User=…`: 
- `async delete_project(project_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- `async get_feasibility(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('rn…`: 
- `async upsert_feasibility(project_id: int, payload: RndFeasibilityStudyUpdate, db: Session=Depends(get_db), us…`: 
- _14 private name(s) not listed_

### `app/modules/rnd/routes/requirement_milestones.py`

Timeline of an R&D requirement (a CRM Inquiry / Tender sent to R&D).

- `async requirement_history(source: Source, record_id: int, db: Session=Depends(get_db), user: User=Depends(get…`: The requirement's Timeline, newest first (R&D side only).

### `app/modules/rnd/routes/requirement_work.py`

R&D work on a requirement: tasks the head hands out, linked projects and the

- `async my_access(source: Source, record_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_u…`: 
- `async linked_projects(source: Source, record_id: int, db: Session=Depends(get_db), user: User=Depends(get_cur…`: Prototype / Research projects this requirement is linked to.
- `async linkable_projects(source: Source, record_id: int, db: Session=Depends(get_db), user: User=Depends(get_c…`: R&D head: existing projects that can still be linked (not cancelled, not already linked).
- class `ProjectLinkPayload(BaseModel)`: 
- `async link_project(source: Source, record_id: int, payload: ProjectLinkPayload, db: Session=Depends(get_db), …`: 
- `async unlink_project(source: Source, record_id: int, project_id: int, db: Session=Depends(get_db), user: User…`: 
- `async document_categories(user: User=Depends(get_current_user))`: The fixed category list for the upload picker (Technical Offer is system-set and not offered).
- `async list_documents(source: Source, record_id: int, category: str \| None=None, db: Session=Depends(get_db),…`: 
- `async upload_documents(source: Source, record_id: int, files: list[UploadFile]=File(...), category: str \| No…`: Upload files to the requirement under one fixed category (required).
- class `CategoryPayload(BaseModel)`: 
- `async set_document_category(document_id: int, payload: CategoryPayload, db: Session=Depends(get_db), user: Us…`: The uploader or the R&D head changes a file's category.
- `async share_document_with_bd(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_us…`: One click: list this R&D file under the inquiry's / tender's Internal Documents in CRM, for
- `async unshare_document_with_bd(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_…`: Take a one-click share back (the person who shared it, or the R&D head). Files sent as
- `async all_documents(source: Source, record_id: int, category: str \| None=None, db: Session=Depends(get_db), …`: Every file on the requirement R&D may see, in one list for the
- `async document_content(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async document_preview(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Short-lived Microsoft-viewer link for the in-portal viewer (Word, Excel, PowerPoint, ...),
- `async document_download_url(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_use…`: 
- `async replace_requirement_document(document_id: int, file: UploadFile=File(...), db: Session=Depends(get_db),…`: Replace from the requirement's Documents tab: same row, same category and
- `async delete_task_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user…`: Remove a file from a task. The SharePoint file is kept (task files may be shared
- `async replace_task_document(document_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: …`: Put a new file in place of a task file: same task, same place in the list.
- `async my_tasks(include_done: bool=False, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Tasks assigned to me across requirements (open + awaiting review by default).
- `async list_tasks(source: Source, record_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_…`: Every task on the requirement for the R&D side; someone outside R&D
- `async task_detail(task_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: One requirement task on its own page (R&D › R&D Tasks › task): the task, its
- `async list_assignees(source: Source, record_id: int, db: Session=Depends(get_db), user: User=Depends(get_curr…`: Who can be given a task here: R&D people and the engineers of Design /
- `async create_requirement_task(db: Session, user: User, *, source: str, record_id: int, title: str, assigned_t…`: Create a task on a requirement (shared by this router and POST /rnd/tasks).
- `async create_task(source: Source, record_id: int, title: str=Form(...), assigned_to_id: int=Form(...), due_da…`: Give a task on the requirement to a person in R&D or in an engineering department.
- `async extend_task(task_id: int, reason: str=Form(...), new_due_date: str=Form(...), db: Session=Depends(get_d…`: Assignee: why it isn't done, and the new completion date (= new due date).
- `async complete_task(task_id: int, remarks: str=Form(...), delay_reason: str \| None=Form(None), files: list[U…`: The assignee completes the task (remarks + files; a delay reason when late). The person who gave it
- `async request_approval(task_id: int, request: str=Form(...), files: list[UploadFile] \| None=File(None), back…`: Assignee asks the person who gave the task (or the R&D head) to approve something task-related.
- class `ApprovalDecision(BaseModel)`: 
- `async decide_approval(approval_id: int, payload: ApprovalDecision, db: Session=Depends(get_db), user: User=De…`: 
- `async withdraw_approval(approval_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async create_subtask(task_id: int, title: str=Form(...), assigned_to_id: int=Form(...), due_date: str=Form(..…`: The assignee of an open task hands part of it to someone in R&D or an
- class `TaskEditPayload(BaseModel)`: 
- class `TaskProgressPayload(BaseModel)`: A new work status, one checklist step ticked / unticked, or the progress
- `async edit_task(task_id: int, payload: TaskEditPayload, db: Session=Depends(get_db), user: User=Depends(get_c…`: The person who gave the task (or the R&D head) changes what, who or when — only while it is open.
- `async task_progress(task_id: int, payload: TaskProgressPayload, db: Session=Depends(get_db), user: User=Depen…`: Tick / untick a checklist step, change the work status or enter the progress
- `async add_task_update(task_id: int, remarks: str=Form(''), files: list[UploadFile] \| None=File(None), docume…`: Post a note and / or share files on an open task; the task stays open. The assignee's files
- class `ReviewPayload(BaseModel)`: 
- `async reopen_task(task_id: int, payload: ReviewPayload, db: Session=Depends(get_db), user: User=Depends(get_c…`: 
- `async delete_task(task_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Remove a cancelled task for good (with its sub-tasks, history, approval requests and files on the
- `async cancel_task(task_id: int, payload: ReviewPayload, db: Session=Depends(get_db), user: User=Depends(get_c…`: 
- _31 private name(s) not listed_

### `app/modules/rnd/routes/requirements.py`

R&D › Requirements — the R&D side of CRM's "Send Technical Requirement to R&D".

- `async list_requirements(search: str \| None=None, source: Source \| None=None, mine: bool=False, needs_my_rev…`: Every requirement the user may see — needs-my-review first, then by R&D ID ascending.
- `requirement_summary(db: Session, source: str, record)`: The requirement as R&D received it — header, customer, contact and the
- `async get_requirement(source: Source, record_id: int, db: Session=Depends(get_db), user: User=Depends(get_cur…`: 
- `dropped_snapshot_fields(hidden_sections: list[str])`: Snapshot fields (revision diffs) that belong to the hidden sections.
- `hidden_sections_for(user: User)`: 
- class `AcceptPayload(BaseModel)`: 
- `async accept_requirement(source: Source, record_id: int, payload: AcceptPayload \| None=None, db: Session=Dep…`: Accept the latest revision (R&D head, or R&D › Requirements › Review › Approve; not an admin just b…
- `async respond_to_request(request_id: int, remarks: str \| None=Form(None), delay_reason: str \| None=Form(Non…`: `ask_details=true`: R&D asks BD for more details in `remarks` — the request stays open
- class `ClosePayload(BaseModel)`: 
- `async close_request(request_id: int, payload: ClosePayload, db: Session=Depends(get_db), user: User=Depends(g…`: R&D closes a request without a response (nothing to deliver). Same right as responding
- _8 private name(s) not listed_

### `app/modules/rnd/routes/settings.py`

R&D Settings — read-only: who the R&D head is, and whether the current user

- `async read_settings(db: Session=Depends(get_db), user: User=Depends(require_app_access('rnd')))`: 
- `async rnd_people(db: Session=Depends(get_db), _user: User=Depends(require_app_access('rnd')))`: Active users with R&D access (granted in Organization) — for the
- _2 private name(s) not listed_

### `app/modules/rnd/routes/tasks.py`

R&D › R&D Tasks — one board over requirement tasks, Prototype / Research

- `async list_tasks(filters: dict=Depends(_filters), page: int=1, page_size: int=50, db: Session=Depends(get_db)…`: Tasks the user may see, parent reference ascending then task id ascending.
- `async task_analytics(filters: dict=Depends(_filters), db: Session=Depends(get_db), user: User=Depends(get_cur…`: Tiles (total / pending / completed / overdue / average progress), by person and by
- `async filter_options(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Values for the Filters popup — only from tasks the user may see.
- `async requirement_options(q: str \| None=None, db: Session=Depends(get_db), user: User=Depends(get_current_us…`: Requirements the user can open whose latest revision is accepted (the Requirement picker of Create …
- `async project_options(q: str \| None=None, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Prototype / Research projects the user may give tasks on: a lead of the project, an admin,
- `async pm_project_options(q: str \| None=None, db: Session=Depends(get_db), user: User=Depends(get_current_use…`: Every All Projects entry the user may give R&D tasks on (the Project picker of Create Task):
- `async pm_project_options_empty_reason(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Why the Project picker of Create Task is empty, so the form states the real reason:
- `async assignees(type: Literal['requirement', 'prototype', 'project'], source: Literal['inquiry', 'tender'] \|…`: Who the chosen requirement / project can give the task to (after the role's "Assign to" rule).
- `async create_task(type: str \| None=Form(None), source: str \| None=Form(None), record_id: int \| None=Form(N…`: Create Task. Type decides the form: `requirement` (source + record_id of an accepted
- _2 private name(s) not listed_

### `app/modules/rnd/routes/technical_offers.py`

R&D › Requirements › Technical Offers: R&D UPLOADS the Technical Offer for a

- class `TechnicalOfferUpdate(BaseModel)`: 
- class `TechnicalOfferReturn(BaseModel)`: 
- `serialize(db: Session, offers: list[RndTechnicalOffer], user: User \| None=None)`: 
- `async list_technical_offers(source: Source, record_id: int, db: Session=Depends(get_db), user: User=Depends(g…`: 
- `async upload_technical_offer(source: Source, record_id: int, background_tasks: BackgroundTasks, file: UploadF…`: Upload R&D's Technical Offer (Word .docx or PDF) on an accepted requirement. It waits for the
- `async update_technical_offer(offer_id: int, payload: TechnicalOfferUpdate, db: Session=Depends(get_db), user:…`: Change the title, offer date or notes — only while the offer isn't released.
- `async delete_technical_offer(offer_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Delete an upload that was not released yet (pending or returned).
- `async technical_offer_file(offer_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: The offer's uploaded file (offer → requirement → Download access first, so an id can't be walked).
- `async release_technical_offer(offer_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), …`: R&D head's sign-off: an uploaded offer waiting for release becomes the offer CRM
- `async return_technical_offer(offer_id: int, payload: TechnicalOfferReturn, db: Session=Depends(get_db), user:…`: R&D head sends an uploaded offer back with the reason; the uploader uploads a corrected file (next …
- _6 private name(s) not listed_

### `app/modules/rnd/schemas/document.py`

- class `RndDocumentResponse(BaseModel)`: 

### `app/modules/rnd/schemas/feasibility.py`

- class `RndFeasibilityStudyUpdate(BaseModel)`: Upsert payload — the project has at most one study, so create and
- class `RndFeasibilityStudyResponse(BaseModel)`: 

### `app/modules/rnd/schemas/project.py`

- class `RndProjectMember(BaseModel)`: 
- class `RndProjectCreate(BaseModel)`: 
- class `RndProjectUpdate(BaseModel)`: 
- class `RndProjectStagePayload(BaseModel)`: 
- class `RndProjectResponse(BaseModel)`: 
- class `RndProjectDetailResponse(RndProjectResponse)`: 

### `app/modules/rnd/scope.py`

R&D records on the central data scope (core/data_scope.py).

- `team_project_ids(user)`: Projects the user leads or is a team member of.
- _2 private name(s) not listed_

### `app/modules/rnd/service.py`

Plain-function helpers for the R&D module — project number generation and

- `hide_costs(user)`: True when a project's budget / spend must be blanked for `user`: their
- `generate_project_number(db: Session)`: 
- `user_names(db: Session, ids)`: id -> display name for a batch of user ids (None/missing ids skipped).
- `check_stage_gate(db: Session, project: RndProject, target: str)`: Returns a user-facing reason the project can't move to `target`, or
- _2 private name(s) not listed_

### `app/modules/rnd/services/events.py`

Role-based R&D notifications (events declared in app/core/events/rnd.py).

- `requirement_event(db: Session, event: str, source: str, record_id: int, *, title: str, message: str, actor: U…`: 
- `tor_received(db: Session, *, source: str, record, offer_number: str, due_date, actor: User \| None, skip_user…`: CRM sent / re-sent a requirement to R&D. Call from CRM's send flow
- `project_event(db: Session, event: str, project, *, title: str, message: str, actor: User \| None, skip_user_i…`: An event about a data-scoped R&D record (project, prototype): reaches

### `app/modules/rnd/services/project_origin.py`

R&D project origin + source — WHY a Prototype / Research project exists and

- `load_source(db: Session, user: User, kind: str, source_id: int)`: The linked record + its option dict; 400/403/404 with what to do.
- `machine_label(m)`: 
- `resolve(db: Session, user: User, data: dict, *, creating: bool, attachment_count: int=0)`: Validate the origin fields in `data` (the merged final values) and
- `origin_touched(updates: dict)`: 
- `link_requirement(db: Session, user: User, project: RndProject)`: Add the customer requirement to the requirement's Linked projects (no duplicate).
- `display_many(db: Session, projects: list[RndProject])`: Denormalized origin fields for a whole list: project id -> the fields `display` returns.
- `display(db: Session, project: RndProject)`: Denormalized origin fields for responses.
- `source_options(db: Session, user: User, kind: str, q: str \| None)`: Up to 20 pickable records of `kind` matching `q` that the user may see (machines: all of them).
- _9 private name(s) not listed_

### `app/modules/rnd/services/project_roles.py`

Who is who on an R&D project: leads (lead_ids, falling back to the old

- `lead_ids(project: RndProject)`: 
- `member_ids(project: RndProject)`: 
- `is_lead(user, project: RndProject)`: 
- `can_manage(user, project: RndProject)`: Leads and admins manage tasks and files on the project.
- `ticks_task_create(user)`: The role tick that lets a person give tasks: Prototype / Research ›
- `can_give_tasks(db, user, project: RndProject)`: Who may hand out top-level tasks on a Prototype / Research project

### `app/modules/rnd/services/requirement_access.py`

Who may do what on an R&D requirement (a CRM Inquiry / Tender sent to R&D).

- `org_head_ids(db: Session)`: Active heads of the R&D department(s) in Organization › Department.
- `team_roles(db: Session)`: {user_id: "head"} for the R&D heads from Organization (labels in pickers).
- `is_head(db: Session, user: User, roles: dict[int, str] \| None=None)`: 
- `is_head_for_decision(db: Session, user: User, roles: dict[int, str] \| None=None)`: Head for DECISIONS (accept / return a requirement, review a task, release or
- `can_create_technical_offer(db: Session, user: User)`: Heads always; others with R&D › Requirements › Technical Offer team ›
- `can_share_with_bd(db: Session, user: User)`: 'Share with BD' on the Documents tab: the R&D head, admin, or R&D › Requirements ›
- `can_view_technical_offer(db: Session, user: User)`: Creators, plus Technical Offer team › View — they see every requirement
- `can_accept(db: Session, user: User)`: Accept a requirement: the R&D head, or R&D › Requirements › Review › Approve. Not an
- `rnd_users(db: Session)`: 
- `heads(db: Session)`: Who receives new requirements from CRM and every "R&D head" notice: the
- `head_ids(db: Session)`: 
- `is_rnd_side(user: User)`: Works in R&D › Requirements (admins count everywhere).
- `has_task(db: Session, user: User, source: str, record_id: int)`: 
- `has_any_task(db: Session, user: User)`: 
- `rnd_scope(user: User)`: The user's R&D data scope (Organization › Role & Permissions › Data access).
- `sees_every_requirement(db: Session, user: User)`: Every requirement and every task on it: admins, the R&D head(s), the
- `has_requirement_side(db: Session, user: User)`: May reach the requirement routes at all: the R&D side, or someone who
- `side_label(department: str \| None)`: 
- `check_assignee(db: Session, assignee_id: int)`: The person a requirement task goes to: any active user. R&D people and
- `assignee_heads(db: Session, assignee: User)`: The assignee's department head(s), from Organization › Department
- `link_for(db: Session, user: User, source: str, record_id: int)`: Where a notification opens the requirement: R&D's requirement page.
- `is_assigned_engineer(db: Session, user: User, source: str, record_id: int)`: True when `user` is the engineer named on the CURRENT open CRM request for this record
- `access_for(db: Session, user: User, source: str, record_id: int)`: {view, download, upload, respond, is_head, is_rnd_side, can_review,
- `ensure(db: Session, user: User, source: str, record_id: int, perm: str)`: 
- `ensure_head(db: Session, user: User, what: str)`: 
- `ensure_head_for_decision(db: Session, user: User, what: str)`: Like ensure_head, but an admin passes only as a named R&D head.
- `ensure_can_review(db: Session, user: User, action: str)`: 403 with who can accept a requirement (AC-14). Return to BD no longer exists, so `action` is "accep…
- `visible_keys(db: Session, user: User)`: (source, record_id) pairs the user may see; None = all (head, Technical
- _5 private name(s) not listed_

### `app/modules/rnd/services/requirements.py`

R&D requirement intake: the R&D ID, revisions, and Accept / Return.

- `get(db: Session, source: str, record_id: int, *, lock: bool=False)`: 
- `revisions_of(db: Session, req: RndRequirement)`: 
- `latest_revision(db: Session, req: RndRequirement, *, lock: bool=False)`: 
- `state_map(db: Session, source: str, record_ids: list[int])`: record id -> (requirement, latest revision) for list views.
- `revision_for_request(db: Session, crm_request_id: int)`: 
- `on_bd_submit(db: Session, *, source: str, record, user: User, crm_request: CrmRndRequest, movement_log: Audit…`: BD sent / re-sent the requirement (same transaction as the send).
- `accept_first_message(rev: RndRequirementRevision, what: str)`: 
- `require_accepted(db: Session, source: str, record_id: int, what: str)`: 409 until the latest revision is accepted (or already responded to). A
- `require_accepted_for_request(db: Session, crm_request: CrmRndRequest)`: The respond gate: only an accepted revision can be answered. A superseded
- `require_closable(db: Session, crm_request: CrmRndRequest, user: User)`: The close gate. An accepted revision can be closed by whoever may respond; one still
- `on_closed(db: Session, crm_request: CrmRndRequest, user: User)`: R&D closed the request without a response: revision + requirement become "closed".
- `on_withdrawn(db: Session, crm_request: CrmRndRequest, user: User)`: BD moved the CRM record back before R&D started: revision + requirement become "withdrawn".
- `on_responded(db: Session, crm_request: CrmRndRequest, user: User)`: 
- `accept(db: Session, *, source: str, record, user: User, remarks: str \| None, revision_no: int \| None)`: 
- `changed_flags(db: Session, tasks: list)`: task id -> "requirement changed since the task was created": a newer
- `requirement_out(db: Session, req: RndRequirement \| None, rev: RndRequirementRevision \| None)`: 
- `revisions_out(db: Session, req: RndRequirement \| None, movements: list[dict] \| None=None, *, mask: set[str]…`: Revisions newest first, each with who sent / reviewed it and the fields
- `working_days_between(start: date, end: date)`: Mon–Fri days elapsed from `start` (exclusive) up to `end` (inclusive).
- _8 private name(s) not listed_

### `app/modules/rnd/services/task_approvals.py`

Task approval requests, shared by requirement tasks and project tasks.

- `pending(db: Session, kind: str, task_id: int)`: 
- `get(db: Session, kind: str, approval_id: int)`: 
- `create(db: Session, kind: str, task_id: int, user: User, request: str)`: 
- `decide(row: RndTaskApproval, user: User, decision: str, remarks: str \| None)`: 
- `withdraw(row: RndTaskApproval, user: User)`: 
- `ensure_task_open(task, what: str='decide this approval request')`: Approval requests belong to an open task — once the task is completed
- `withdraw_pending(db: Session, kind: str, task_ids: list[int])`: A task was cancelled: its pending approval requests are withdrawn so
- `ensure_none_pending(db: Session, kind: str, task_id: int)`: 
- `serialize(db: Session, kind: str, task_ids: list[int], docs_by_id: dict[int, dict])`: task id -> its approval requests (newest last). docs_by_id: document id -> serialized document.

### `app/modules/rnd/services/task_board.py`

R&D Tasks board: one list + analytics over the two task tables

- `sees_all(db: Session, user: User)`: Analytics feature, R&D head or admin.
- `natural_key(text: str \| None)`: Sort key that reads numbers as numbers: PEW-2 < PEW-10 < PEW-77 < PEW-77-1 < PEW-78.
- `with_refs(parent: dict)`: Signed references for the page URLs (never raw ids): `id_ref` for a project / requirement
- `collect(db: Session, user: User, filters: dict[str, Any])`: Every task row the user may see that matches `filters`, in board order
- `analytics(rows: list[dict])`: Tiles, per-person and per-project/requirement views from the same filtered rows.
- `paginate(rows: list[dict], page: int, page_size: int)`: 
- _6 private name(s) not listed_

### `app/modules/rnd/services/task_fields.py`

Planning fields shared by R&D requirement tasks and R&D project tasks:

- `parse_priority(value: str \| None)`: Standard or Urgent (any case); anything else is a 422 — "Priority must be Standard or Urgent.".
- `priority_label(value: str \| None)`: Label of a stored value; a legacy value that survived the migration reads as its mapped value.
- `parse_progress(value)`: A whole number 0-100 (a string from a form is fine); anything else is a 422.
- `checklist_progress(task)`: Progress implied by the checklist (ticked / total, rounded), None without a checklist.
- `sync_progress(task)`: A checklist task's progress follows its ticked steps.
- `set_progress(task, value)`: The assignee enters progress on a task without a checklist. Returns the activity-log line.
- `mark_complete(task)`: 
- `on_reopen(task)`: Reopening a completed task: at most 99 (the work is not done any more).
- `parse_work_status(value: str \| None)`: 
- `parse_start_date(value: str \| date \| None, due: date)`: 
- `build_checklist(raw_items: list, existing: list \| None=None, actor_name: str \| None=None)`: Normalise a checklist sent by the form: a list of strings or
- `parse_checklist_form(raw: str \| None)`: Checklist sent as a JSON string in a multipart form (create / sub-task).
- `fields_out(task)`: 
- `apply_create(task, *, priority: str \| None, start_date: str \| None, work_status: str \| None, checklist: st…`: 
- `apply_edit(task, data: dict, actor_name: str, user)`: Edit-form changes to the planning fields; returns lines for the activity log.
- `main_task_details(db, model, tasks: list, name_of)`: Sub-task id → a read-only summary of its main task, for the sub-tasks whose giver chose
- `apply_progress(task, *, work_status: str \| None, item_id: str \| None, done: bool \| None, actor_name: str, …`: Assignee / reviewer ticks a checklist step, changes the work status or
- `ensure_checklist_done(task)`: 
- _1 private name(s) not listed_

### `app/modules/rnd/services/technical_offers.py`

Technical Offers (see models/technical_offer.py): numbering, the uploaded

- `record_for(db: Session, source: str, record_id: int)`: 
- `number_base(source: str, record, prefix: str=RND_PREFIX)`: INQ-2026-0042 → TO-INQ-2026-0042 (BD uploads: BTO-INQ-2026-0042). The source
- `number_for(base: str, revision: int)`: 
- `status_label(offer: RndTechnicalOffer)`: 
- `ensure_creator(db: Session, user: User)`: Uploading R&D's Technical Offer is R&D's formal answer: R&D heads, and the
- `ensure_can_prepare(db: Session, user: User, source: str, record_id: int)`: 
- class `OfferFile()`: 
  - `mime(self)`
- `async read_upload(file: UploadFile \| None)`: Validate an uploaded offer: Word (.docx) or PDF, not empty, within the size limit.
- `async store_file(db: Session, *, source: str, record, offer: RndTechnicalOffer, file: OfferFile, user: User)`: Put the file in SharePoint and link it to the offer (CrmDocument, folder "rnd").
- `flush_offer(db: Session)`: Flush a new offer row; a clash on the number (two uploads at once) is a 409 that says what to do.
- `next_revision(db: Session, source: str, record_id: int, origin: str)`: (latest offer of this origin, revision number the next upload takes).
- `async offer_file(db: Session, offer: RndTechnicalOffer)`: (bytes, file name, mime type) of an offer — its uploaded file, or for an offer written in
- `has_file(db: Session, offer: RndTechnicalOffer)`: 
- _2 private name(s) not listed_

### `app/modules/rnd/tasks/review_reminders.py`

Teams reminder for a requirement nobody in R&D has reviewed yet.

- `run_review_reminders(db: Session, now: datetime \| None=None)`: Remind the heads of every latest revision still waiting for review. Returns how many revisions were…
- `send_review_reminders()`: 
- _1 private name(s) not listed_

### `app/modules/rnd/tasks/task_reminders.py`

Daily due / overdue reminders for R&D tasks (owner, 2026-11-05).

- `run_task_reminders(db: Session, today: date \| None=None)`: Send every due reminder for open R&D tasks. Returns how many notifications went out.
- `send_task_reminders()`: 
- _5 private name(s) not listed_

### `app/modules/rnd/tools/braking/api.py`

- `async calculate_braking(raw: BrakingInput)`: Calculate braking performance
- `async download_braking_pdf(raw: BrakingInput)`: Generate and download PDF report for braking calculations
- `async download_braking_docx(raw: BrakingInput)`: Generate and download DOCX report with detailed step-by-step calculations

### `app/modules/rnd/tools/braking/core.py`

- `calculate_max_rail_force(mass_kg: float, reaction_time: float)`: Calculate the maximum braking force required for rail mode
- `calculate_rail_scenario_forces(max_braking_force: float, weight_n: float, angle_deg: float, scenario: str)`: Calculate net force and effective gravity for a rail scenario
- `calculate_deceleration_and_distances(f_net: float, mass_kg: float, v_ms: float, reaction_time: float)`: Calculate deceleration, braking distance, reaction distance, total distance
- `calculate_road_forces(weight_n: float, angle_deg: float, mu: float, scenario: str)`: Calculate forces for road mode
- `calculate_gbr(max_braking_force: float, mass_kg: float)`: Calculate Gross Braking Ratio

### `app/modules/rnd/tools/braking/reports/pdf_builder.py`

- `generate_braking_pdf_report(context: Dict[str, Any])`: Generate PDF report using LaTeX template + Jinja2.
- `create_braking_docx_report(results_table_rows: List[Any], context: Dict[str, Any])`: Detailed DOCX report with step-by-step formulas for Rail and Rail+Road modes.

### `app/modules/rnd/tools/braking/schemas.py`

- class `BrakingInput(BaseModel)`: 

### `app/modules/rnd/tools/braking/service.py`

- class `RailCalcDict(TypedDict)`: 
- class `RoadCalcDict(TypedDict)`: 
- class `ResultsRowDict(TypedDict)`: 
- class `ContextDict(TypedDict)`: 
- `perform_braking_calculation(inputs: Dict[str, Any])`: Main orchestration function for braking calculations.

### `app/modules/rnd/tools/braking/units.py`

- `parse_list(input_str: str)`: Parse comma-separated string into list of floats
- `calculate_angle(gradient_val: float, gradient_type: str)`: Convert gradient to angle in degrees
- `get_compliance(speed: float, total_dist: float)`: Check if stopping distance complies with EN standard

### `app/modules/rnd/tools/braking/validation.py`

- `validate_braking_inputs(raw: BrakingInput)`: Validate and process braking inputs

### `app/modules/rnd/tools/hydraulic/api.py`

- `async calculate_hydraulic(raw: Mapping[str, Any])`: Calculate hydraulic motor/pump parameters
- `async download_hydraulic_report(raw: Mapping[str, Any])`: Download hydraulic calculation report as DOCX
- `async download_hydraulic_pdf(raw: Mapping[str, Any])`: Generate and download a PDF report (LaTeX -> PDF) for Pump & Motor (cc) calculations
- _3 private name(s) not listed_

### `app/modules/rnd/tools/hydraulic/core.py`

- `calculate_displacement_mode(inputs: Dict[str, Any])`: Calculate hydraulic motor displacement and pump requirements (displacement / cc mode).
- `calculate_gear_ratio_mode(inputs: Dict[str, Any])`: Dedicated Gear Ratio mode — compute required gear ratio from motor speed.
- `calculate_motor_pressure_mode(inputs: Dict[str, Any])`: Dedicated Motor Pressure mode — compute required pressure from motor displacement.
- `calculate_speed_mode(inputs: Dict[str, Any])`: Torque-match speed mode – scans 1–120 km/h and finds the

### `app/modules/rnd/tools/hydraulic/reports/pdf_builder.py`

- `create_hydraulic_docx_report(inputs: Mapping[str, Any], results: Mapping[str, Any], inputs_raw: Mapping[str, …`: Creates a .docx report and returns it as an in-memory stream.
- `generate_hydraulic_pdf_report(context: Mapping[str, Any])`: Render LaTeX Jinja2 template (services/templates/hydraulic_cc_template.tex) and compile to PDF.
- _6 private name(s) not listed_

### `app/modules/rnd/tools/hydraulic/schemas.py`

- class `HydraulicInput(BaseModel)`: 

### `app/modules/rnd/tools/hydraulic/service.py`

- `perform_hydraulic_calculation(inputs: Dict[str, Any], inputs_raw: Optional[Dict[str, Any]]=None)`: Main orchestration function for hydraulic calculations.
- `format_gear_report(inputs: Dict[str, Any], results: Dict[str, Any], inputs_raw: Dict[str, Any])`: Simple report for Gear Ratio mode
- `format_motor_pressure_report(inputs: Dict[str, Any], results: Dict[str, Any], inputs_raw: Dict[str, Any])`: Report for Motor Pressure mode — shows required pressure + traction outputs.
- `format_displacement_report(inputs: Dict[str, Any], results: Dict[str, Any], inputs_raw: Dict[str, Any])`: Format displacement calculation report
- `format_speed_report(inputs: Dict[str, Any], results: Dict[str, Any], inputs_raw: Dict[str, Any])`: Format speed calculation report

### `app/modules/rnd/tools/hydraulic/validation.py`

- `validate_hydraulic_inputs(raw: HydraulicInput)`: Validate and process hydraulic inputs

### `app/modules/rnd/tools/latex_utils.py`

- `escape_latex(s: str)`: Escape special LaTeX characters.

### `app/modules/rnd/tools/load_distribution/api.py`

- `async calculate_load_distribution(raw_input: LoadDistributionInput)`: Calculate load distribution and return results with formatted report
- `async download_load_distribution_report(raw_input: LoadDistributionInput)`: Generate and download DOCX report for load distribution calculation
- `format_load_distro_steps(inputs: Dict[str, Any], results: Dict[str, Any])`: Format load distribution calculation steps (imported from service for compatibility)

### `app/modules/rnd/tools/load_distribution/core.py`

- `calculate_front_rear_loads(total_load: float, front_percent: float)`: Calculate front and rear axle loads
- `calculate_wheel_loads(front_load: float, rear_load: float, q1_percent: float, q3_percent: float)`: Calculate individual wheel loads (Q values)
- `find_min_max_q_values(q_values: Dict[str, float])`: Find the lowest and highest Q values
- `calculate_average_heavy_axle_load(q_values: Dict[str, float], front_load: float, rear_load: float)`: Calculate Q (Average load on heavier axle)
- `calculate_safety_metrics(q_value: float, ql_value: float, config_type: str)`: Calculate safety metrics and determine pass/fail status
- `perform_load_distribution_calculation(config_type: str, total_load: float, front_percent: float, q1_percent: …`: Main calculation function for load distribution

### `app/modules/rnd/tools/load_distribution/reports/pdf_builder.py`

- `create_load_distro_docx(inputs: Dict[str, Any], results: Dict[str, Any])`: 

### `app/modules/rnd/tools/load_distribution/schemas.py`

- class `LoadDistributionInput(BaseModel)`: 
  - `validate_positive(cls, v: float)`
  - `validate_percentage(cls, v: float)`
  - `validate_q_percentage(cls, v: float)`

### `app/modules/rnd/tools/load_distribution/service.py`

- `perform_load_distro_calculation(config_type: str, total_load: float, front_percent: float, q1_percent: float,…`: Legacy function for backward compatibility - calls the new core function
- `perform_load_distro_calc(config_type: str, total_load: float, front_percent: float, q1_percent: float, q3_per…`: Main orchestration function for load distribution calculations
- `format_load_distro_steps(inputs: Dict[str, Any], results: Dict[str, Any])`: Format load distribution calculation steps

### `app/modules/rnd/tools/load_distribution/validation.py`

- `validate_load_distribution_inputs(raw: LoadDistributionInput)`: Validate and process load distribution inputs

### `app/modules/rnd/tools/qmax/api.py`

- `async calculate(raw: QmaxInput)`: Calculate Qmax values
- `async download_report(raw: QmaxInput)`: Download Qmax calculation report as DOCX

### `app/modules/rnd/tools/qmax/core.py`

- `calculate_qmax(d: float, sigma_b: float, v_head: float)`: Calculate Qmax values using the formula:

### `app/modules/rnd/tools/qmax/reports/pdf_builder.py`

- `create_qmax_docx_report(results: Dict[str, Any], inputs_raw: Dict[str, Any])`: 

### `app/modules/rnd/tools/qmax/schemas.py`

- class `QmaxInput(BaseModel)`: 

### `app/modules/rnd/tools/qmax/service.py`

- `perform_qmax_calculation(inputs: Dict[str, Any], inputs_raw: Optional[Dict[str, Any]]=None)`: Main orchestration function for qmax calculations.
- `format_qmax_detailed_steps(results: Dict[str, Any], inputs_raw: Dict[str, Any])`: Formats the step-by-step calculation into a readable string.

### `app/modules/rnd/tools/qmax/validation.py`

- `validate_qmax_inputs(raw: QmaxInput)`: Validate and process qmax inputs

### `app/modules/rnd/tools/spline/api.py`

- `spline_page(request: Request)`: 
- `calculate(data: SplineInput)`: 
- `report(data: SplineInput)`: 
- `docx_report(data: SplineInput)`: 
- _1 private name(s) not listed_

### `app/modules/rnd/tools/spline/calculate.py`

- `calculate(data: dict)`: 

### `app/modules/rnd/tools/spline/core.py`

- `calculate_spline_mode(data: Dict[str, Any])`: Perform spline design calculations.

### `app/modules/rnd/tools/spline/docx_builder.py`

DOCX report builder for Spline tool — mirrors the LaTeX PDF structure exactly.

- `create_spline_docx(data: Mapping[str, Any], result: Mapping[str, Any])`: Generate a DOCX report matching the spline PDF structure.
- _1 private name(s) not listed_

### `app/modules/rnd/tools/spline/reports/pdf_builder.py`

- `create_spline_docx(data: Mapping[str, Any], result: Mapping[str, Any])`: 
- `generate_spline_pdf(data: Mapping[str, Any], result: Mapping[str, Any])`: 

### `app/modules/rnd/tools/spline/schemas.py`

- class `SplineInput(BaseModel)`: 

### `app/modules/rnd/tools/spline/validation.py`

- `validate_spline_inputs(raw: SplineInput)`: Validate and convert spline inputs into plain dict for calculation.

### `app/modules/rnd/tools/tractive_effort/api.py`

- `async calculate_tractive_effort(raw_input: TractiveEffortInput)`: Calculate tractive effort and return results with formatted report
- `async download_tractive_effort_report(raw_input: TractiveEffortInput)`: Generate and download DOCX report for tractive effort calculation

### `app/modules/rnd/tools/tractive_effort/calculate.py`

- `calculate(data: dict)`: 

### `app/modules/rnd/tools/tractive_effort/core.py`

- `calculate_gradient_resistance(gradient: float, grad_type: str)`: Calculate gradient resistance per ton
- `calculate_curvature_resistance(curvature: float, curvature_unit: str)`: Calculate curvature resistance per ton
- `get_rolling_resistances(mode: str)`: Get rolling resistance coefficients and speed for power calculation
- `calculate_resistance_components(inputs: Dict[str, Any])`: Calculate all resistance components
- `calculate_tractive_effort(components: Dict[str, float])`: Calculate final tractive effort, power, and current
- `perform_tractive_effort_calculation(inputs: Dict[str, Any])`: Main calculation function for tractive effort

### `app/modules/rnd/tools/tractive_effort/reports/pdf_builder.py`

- `create_te_docx_report(inputs: Dict[str, Any], results: Dict[str, Any], inputs_raw: Optional[Dict[str, Any]]=N…`: 

### `app/modules/rnd/tools/tractive_effort/schemas.py`

- class `TractiveEffortInput(BaseModel)`: 
  - `validate_positive(cls, v: float)`

### `app/modules/rnd/tools/tractive_effort/service.py`

- `perform_te_calculation(inputs: Dict[str, Any], inputs_raw: Optional[Dict[str, Any]]=None)`: Main orchestration function for tractive effort calculations.
- `format_te_report(inputs: Dict[str, Any], results: Dict[str, Any], inputs_raw: Dict[str, Any])`: Format tractive effort calculation report

### `app/modules/rnd/tools/tractive_effort/validation.py`

- `validate_tractive_effort_inputs(raw: TractiveEffortInput)`: Validate and process tractive effort inputs

### `app/modules/rnd/tools/vehicle_performance/api.py`

- `async calculate_vehicle_performance(raw_input: VehiclePerformanceInput)`: 
- `async download_vehicle_performance_report(raw_input: VehiclePerformanceInput)`: 

### `app/modules/rnd/tools/vehicle_performance/calculate.py`

- `calculate(data: dict)`: 

### `app/modules/rnd/tools/vehicle_performance/core.py`

- `calculate_resistive_forces(mass_kg: float, speed_kmh: float, slope_percent: float, curve_radius_m: float, fri…`: Calculate all resistive forces acting on the vehicle
- `calculate_torque_from_power(power_kw: float, rpm: float)`: Calculate torque from power and RPM
- `calculate_wheel_force(torque_nm: float, wheel_radius_m: float, gear_ratio: float, mechanical_efficiency: floa…`: Calculate tractive force at wheels
- `calculate_max_speed_for_conditions(mass_kg: float, available_power_kw: float, slope_percent: float, curve_rad…`: Calculate maximum achievable speed for given conditions
- `calculate_traction_snapshot(inputs: Dict[str, Any])`: Calculate traction performance snapshot for given inputs
- `calculate_speed_vs_slope_table(inputs: Dict[str, Any])`: Calculate speed vs slope performance table
- `calculate_max_traction_without_slipping(mass_kg: float, friction_mu: float, num_axles: int)`: Calculate maximum tractive force without slipping
- `calculate_max_traction_force(inputs: Dict[str, Any])`: Calculate maximum tractive force the locomotive can generate

### `app/modules/rnd/tools/vehicle_performance/reports/pdf_builder.py`

- `create_vehicle_performance_docx_report(inputs: Dict[str, Any], results: Any)`: 
- _11 private name(s) not listed_

### `app/modules/rnd/tools/vehicle_performance/schemas.py`

- class `VehiclePerformanceInput(BaseModel)`: 

### `app/modules/rnd/tools/vehicle_performance/service.py`

- `rolling_resistance_loco(speed_kmh: float, weight_ton: float, num_axles: int)`: Rolling resistance for locomotive in Newtons.
- `rolling_resistance_wagon(speed_kmh: float, weight_ton: float)`: Rolling resistance for wagon in Newtons.
- `gradient_resistance(weight_ton: float, slope_percent: float)`: Gradient (grade) resistance in Newtons.
- `curvature_resistance(weight_ton: float, curve_degree: float)`: Curvature resistance in Newtons.
- `starting_resistance_loco(weight_ton: float)`: Starting resistance for locomotive in Newtons.
- `starting_resistance_wagon(weight_ton: float)`: Starting resistance for wagon in Newtons.
- `interpolate_torque(engine_rpm: float, curve: Dict[int, float])`: Interpolate engine torque (Nm) at a given RPM from a discrete curve.
- class `VehiclePerformanceCalculator()`: Handles all business logic for Vehicle Performance calculations.
  - `run_tractive_calculation(self)`
  - `calculate_plot_data(self)`
  - `calculate_speed_for_shunting_load(self)`
  - `create_report_docx(self)`
- `perform_vehicle_performance_calculation(inputs: Dict[str, Any])`: Main calculation function for vehicle performance

### `app/modules/rnd/tools/vehicle_performance/validation.py`

- `validate_vehicle_performance_inputs(raw: VehiclePerformanceInput)`: Validate and process vehicle performance inputs

