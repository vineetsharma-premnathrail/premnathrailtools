# Code reference (backend): projects

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/projects/access.py`

Project Management on the central authorization framework.

- `acceptor_ids(db: Session, project: PmProject)`: Who accepted WBS elements before the engine (workflow.is_management +
- `submit_milestone(db: Session, project: PmProject, m: PmProjectMilestone, user: User)`: 
- `cancel_live(db: Session, milestone_id: int, user: User, reason: str)`: Withdraw a WBS's open acceptance request when the WBS is
- _8 private name(s) not listed_

### `app/modules/projects/closure.py`

Project closure: the checklist that gates "Close project" and the Final

- `checklist(db: Session, project: PmProject)`: 
- `require_closable(db: Session, project: PmProject)`: Checks every required item except the archive confirmation, which
- `report_context(db: Session, project: PmProject)`: 
- _4 private name(s) not listed_

### `app/modules/projects/events.py`

Role-based notifications for Project Management (events declared in

- `can_open_project(db: Session, project: PmProject)`: 
- `pm_event(db: Session, background_tasks: BackgroundTasks \| None, event: str, project: PmProject, *, title: st…`: notify_event for one project; `skip` = people who already got a direct notice.

### `app/modules/projects/history.py`

Read-only history lists for a project page and a machine page: what was issued

- `sees_po_values(user: User)`: PO totals show only to people who hold Procurement > Purchase Orders > Prices (or Edit on that tab,
- `store_issues(db: Session, project_id: int, machine_id: int \| None=None)`: Issues charged to PM project `project_id`; for a machine page (`machine_id`) also the issues made
- `purchases(db: Session, project_id: int \| None, show_prices: bool)`: Requisitions charged to the project (header or any line), each with its purchase orders and their
- `task_history(db: Session, project_id: int \| None)`: Every task of the project, read-only: the PM tasks inside its milestones
- _2 private name(s) not listed_

### `app/modules/projects/lifecycle.py`

Project lifecycle stage (Planned -> ... -> Delivered -> Closed, or Cancelled).

- `stage_label(key: str \| None)`: 
- `stage_index(key: str \| None)`: Position in the lifecycle; -1 for an unknown key.
- `is_serviceable(key: str \| None)`: 
- `stage_options()`: 
- `validate_stage(stage: str \| None)`: 
- `mirror_to_machines(db: Session, project: PmProject, stage: str)`: Copies the stage onto every live machine registered with the project.
- `set_stage(db: Session, project: PmProject, stage: str, user: User, reason: str \| None=None, auto: bool=False)`: Moves the project to `stage`. No commit. Returns False when nothing changed.
- `on_units_changed(db: Session, project: PmProject, user: User \| None=None)`: D5: every live unit dispatched / delivered and the stage is earlier than 'dispatched'
- `machine_not_serviceable_message(serial: str \| None, stage: str \| None)`: 
- `require_serviceable(machine)`: 422 when a service document is raised on a machine that has not been dispatched yet.

### `app/modules/projects/models/document.py`

- class `PmProjectDocument(Base, TimestampMixin, SoftDeleteMixin)`: A file uploaded against a Project Management module project, stored in

### `app/modules/projects/models/element.py`

Units of a PM project — one per vehicle (each delivery row of an RRV sales

- class `PmProjectElement(Base, TimestampMixin)`: 

### `app/modules/projects/models/milestone.py`

- class `PmProjectMilestone(Base, TimestampMixin)`: A commitment one department owes the project by a date. Table

### `app/modules/projects/models/project.py`

- class `PmProject(Base, TimestampMixin)`: One customer order (e.g. PEW-39) tracked from creation to handover and

### `app/modules/projects/models/task.py`

- class `PmProjectTask(Base, TimestampMixin)`: One piece of work under a WBS, created by the department head
- class `PmTaskSubtask(Base, TimestampMixin)`: A smaller step the assignee splits their own task into. Table
- class `PmTaskUpdate(Base, TimestampMixin)`: Task comments (kind="comment") and every status change (kind="status")
- class `PmTaskTimeLog(Base, TimestampMixin)`: Hours the assignee spent on a task on one day. Table
- class `PmMilestoneMessage(Base, TimestampMixin)`: Team chat on a WBS — the lead, assistants, department heads,

### `app/modules/projects/reports/closure_report_docx.py`

DOCX builder for the Final Project Report — the closure document of a

- `build_closure_report_docx(ctx: Mapping[str, Any])`: 
- _4 private name(s) not listed_

### `app/modules/projects/routes/documents.py`

- `async store_files(db: Session, project: PmProject, files: list[UploadFile], user: User, *, doc_type: str, tit…`: Uploads to SharePoint and records the pointers — shared by project
- `async file_response(doc: PmProjectDocument)`: Raw bytes for in-app viewing via the app-only Graph token — never the
- `async soft_delete(db: Session, doc: PmProjectDocument, user: User)`: 
- `async list_documents(project_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('pr…`: 
- `async upload_documents(project_id: int, doc_type: str=Form('other'), title: str=Form(''), description: str \|…`: 
- `async get_document_content(project_id: int, document_id: int, db: Session=Depends(get_db), _user: User=Depend…`: 
- `async delete_document(project_id: int, document_id: int, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- _2 private name(s) not listed_

### `app/modules/projects/routes/milestones.py`

Management side of WBS elements: set them per department, move dates (with

- `async list_milestones(project_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('p…`: 
- `async create_milestone(project_id: int, payload: PmMilestoneCreate, db: Session=Depends(get_db), user: User=D…`: 
- `async update_milestone(project_id: int, milestone_id: int, payload: PmMilestoneUpdate, db: Session=Depends(ge…`: 
- `async delete_milestone(project_id: int, milestone_id: int, db: Session=Depends(get_db), user: User=Depends(re…`: 
- `async move_milestone(project_id: int, milestone_id: int, payload: PmMilestoneMovePayload, db: Session=Depends…`: Swap a step with its neighbour in the chain. Only steps nobody has
- `async accept_milestone(project_id: int, milestone_id: int, payload: PmMilestoneAcceptPayload, db: Session=Dep…`: 
- `async reject_milestone(project_id: int, milestone_id: int, payload: PmReasonPayload, db: Session=Depends(get_…`: 
- `async cancel_milestone(project_id: int, milestone_id: int, payload: PmReasonPayload, db: Session=Depends(get_…`: 
- _11 private name(s) not listed_

### `app/modules/projects/routes/project.py`

- `async get_project_meta(user: User=Depends(require_app_access('projects')))`: 
- `async lookup_departments(db: Session=Depends(get_db))`: Departments a WBS can be given to, with their heads (who keep
- `async lookup_department_people(department_id: int, db: Session=Depends(get_db))`: People in a department — offered first when picking a WBS's
- `async list_projects(status_filter: str \| None=Query(None, alias='status'), stage: str \| None=Query(None, de…`: 
- `async projects_dashboard(db: Session=Depends(get_db), user: User=Depends(require_tab_access('projects', 'dash…`: Management view: health of every live project, overdue WBS elements by
- `async department_board(db: Session=Depends(get_db), user: User=Depends(require_tab_access('projects', 'depart…`: Projects × departments grid: each cell lists that department's
- `async budget_options(project_id: int \| None=Query(None, description='The project being edited — its current …`: Finance budgets a project can link to: Open / In progress, not held by another project.
- `async create_project(payload: PmProjectCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_ac…`: 
- `async create_project_with_machine(payload: PmProjectWithMachineCreate, background_tasks: BackgroundTasks, db:…`: 'Add New Project': registers the machine AND the Project Management
- `async get_project(project_id: int, db: Session=Depends(get_db), user: User=Depends(_workspace_reader))`: 
- `async update_project(project_id: int, payload: PmProjectUpdate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async move_project_stage(project_id: int, payload: PmStagePayload, db: Session=Depends(get_db), user: User=De…`: Moves the project's lifecycle stage (Planned to Delivered / Closed, or Cancelled). Forward by any n…
- `async transition_project(project_id: int, payload: PmProjectTransitionPayload, background_tasks: BackgroundTa…`: Moves the project through its lifecycle — one endpoint, one rule
- `async project_budget_spend(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_acces…`: The linked Finance budget: budget, committed (open POs), actual (posted vouchers), available.
- `async project_closure(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('pr…`: Closure checklist: what still stands between this project and Closed.
- `async delete_project(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('pro…`: 
- `async list_project_tasks(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access(…`: 
- `async project_breakdown(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('…`: Project → WBS elements → people → tasks → sub-tasks, files, comments,
- `async project_communications(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_acc…`: Every department's discussion and every file they sent, newest first.
- `async get_project_audit(project_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access(…`: 
- _9 private name(s) not listed_

### `app/modules/projects/routes/project_history.py`

History lists on a project's History tab: Store Issues, Purchases (requisition -> PO -> GRN) and Tasks.

- `async project_store_issues(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_a…`: Material issued from Store to this project, newest first.
- `async project_purchases(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_acti…`: Requisitions charged to this project with their purchase orders and goods receipts, newest first.
- `async project_task_history(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_a…`: Every task of this project: open ones first by due date, then finished ones.
- _1 private name(s) not listed_

### `app/modules/projects/routes/project_tasks.py`

Project milestones (shown as "Milestones" in the UI; stored as department

- class `DeptTaskCreate(BaseModel)`: 
- class `DeptTaskEdit(BaseModel)`: 
- class `TaskStatusPayload(BaseModel)`: 
- class `SubtaskCreate(BaseModel)`: 
- class `SubtaskEdit(BaseModel)`: 
- class `SubtaskStatus(BaseModel)`: 
- class `SubtaskOut(BaseModel)`: 
- class `DeptTaskOut(BaseModel)`: 
- class `RemarkCreate(BaseModel)`: 
- class `RemarkOut(BaseModel)`: 
- class `LogOut(BaseModel)`: 
- class `TaskActivityOut(BaseModel)`: 
- `async list_tasks(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('pro…`: 
- `async create_task(project_id: int, payload: DeptTaskCreate, background_tasks: BackgroundTasks, db: Session=De…`: 
- `async edit_task(project_id: int, task_id: int, payload: DeptTaskEdit, background_tasks: BackgroundTasks, db: …`: 
- `async delete_task(project_id: int, task_id: int, db: Session=Depends(get_db), user: User=Depends(require_feat…`: The project manager removes a milestone outright — with its sub-tasks,
- `async my_work(include_closed: bool=False, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: The viewer's own work only: milestones they own, milestones where one
- `async one_task(task_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: A milestone in full — for its owner, the people on its sub-tasks,
- `async all_people(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Everyone a milestone owner can give a sub-task to (active users the caller's role lets them pick).
- `async department_people(department_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: A department's people (heads first) — whom a milestone can be given to.
- `async change_status(task_id: int, payload: TaskStatusPayload, background_tasks: BackgroundTasks, db: Session=…`: 
- `async add_subtask(task_id: int, payload: SubtaskCreate, db: Session=Depends(get_db), user: User=Depends(get_c…`: 
- class `ChecklistItemCreate(BaseModel)`: 
- `async add_child_subtask(subtask_id: int, payload: ChecklistItemCreate, db: Session=Depends(get_db), user: Use…`: Add a checklist item to a task. A checklist item is only a line to tick
- `async edit_subtask(subtask_id: int, payload: SubtaskEdit, db: Session=Depends(get_db), user: User=Depends(get…`: Change a task's (or sub-task's) name, person or due date — whoever gave
- `async toggle_subtask(subtask_id: int, payload: SubtaskStatus, db: Session=Depends(get_db), user: User=Depends…`: 
- `async delete_subtask(subtask_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async task_activity(task_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async add_remark(task_id: int, payload: RemarkCreate, db: Session=Depends(get_db), user: User=Depends(get_cur…`: 
- `async add_files(task_id: int, files: list[UploadFile]=File(...), title: str=Form(''), db: Session=Depends(get…`: 
- `async subtask_activity(subtask_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async add_subtask_remark(subtask_id: int, payload: RemarkCreate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async add_subtask_files(subtask_id: int, files: list[UploadFile]=File(...), title: str=Form(''), db: Session=…`: 
- `async task_file(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async remove_file(document_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _46 private name(s) not listed_

### `app/modules/projects/routes/units.py`

Units (vehicles / lots) of historic Sales-Order projects, the 360 table for one project and

- `async lookup_units(q: str \| None=None, kind: str \| None=Query(None, description='vehicle / lot — only that …`: Picker rows for the departments (not data-scoped: it only says that a project / unit exists,
- `async project_units(project_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('proj…`: The 360 table of one project, same data scope as the project itself.
- _2 private name(s) not listed_

### `app/modules/projects/routes/work.py`

Department and user side of Project Management.

- `async my_work_context(db: Session=Depends(get_db), user: User=Depends(_work_access(('my_tasks', 'department_w…`: 
- `async department_projects(department_id: int \| None=Query(None), db: Session=Depends(get_db), user: User=Dep…`: Projects the user works on, each with the WBS elements they lead (or
- `async department_milestones(department_id: int \| None=Query(None), include_closed: bool=Query(False), db: Se…`: 
- `async department_tasks(department_id: int \| None=Query(None), status_filter: str \| None=Query(None, alias='…`: 
- `async department_workload(department_id: int \| None=Query(None), db: Session=Depends(get_db), user: User=Dep…`: Open tasks and estimated hours per person, for the head to balance work.
- `async department_people(department_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('de…`: People a task can be assigned to: this department's members (the
- `async milestone_workspace(milestone_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('m…`: 
- `async milestone_breakdown(milestone_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('d…`: The lead's audit view of one WBS: who got how many tasks, and
- `async create_task(milestone_id: int, payload: PmTaskCreate, db: Session=Depends(get_db), user: User=Depends(_…`: 
- `async create_own_task(milestone_id: int, payload: PmSelfTaskCreate, db: Session=Depends(get_db), user: User=D…`: A team member adds a task for themselves — the lead sees it like any
- `async update_team(milestone_id: int, payload: PmMilestoneTeamPayload, db: Session=Depends(get_db), user: User…`: The lead (or a department head) sets who assists on the WBS.
- `async update_task(task_id: int, payload: PmTaskUpdatePayload, db: Session=Depends(get_db), user: User=Depends…`: 
- `async delete_task(task_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('department_wor…`: 
- `async cancel_task(task_id: int, payload: PmTaskReasonPayload, db: Session=Depends(get_db), user: User=Depends…`: 
- `async reopen_task(task_id: int, payload: PmTaskReasonPayload, db: Session=Depends(get_db), user: User=Depends…`: 
- `async submit_milestone(milestone_id: int, payload: PmMilestoneSubmitPayload, db: Session=Depends(get_db), use…`: 
- `async upload_milestone_evidence(milestone_id: int, doc_type: str=Form('other'), title: str=Form(''), files: l…`: 
- `async get_file(document_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('my_tasks', 'd…`: 
- `async delete_file(document_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('my_tasks',…`: 
- `async my_tasks(include_closed: bool=Query(False), db: Session=Depends(get_db), user: User=Depends(_work_acces…`: 
- `async task_detail(task_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('my_tasks', 'de…`: 
- `async start_task(task_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('my_tasks',), 'e…`: 
- `async block_task(task_id: int, payload: PmTaskReasonPayload, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async unblock_task(task_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('my_tasks', 'd…`: 
- `async complete_task(task_id: int, payload: PmTaskCompletePayload \| None=None, db: Session=Depends(get_db), u…`: 
- `async comment_task(task_id: int, payload: PmTaskCommentPayload, db: Session=Depends(get_db), user: User=Depen…`: 
- `async upload_task_files(task_id: int, title: str=Form(''), files: list[UploadFile]=File(...), db: Session=Dep…`: 
- `async log_time(task_id: int, payload: PmTimeLogCreate, db: Session=Depends(get_db), user: User=Depends(_work_…`: The assignee records hours spent on a day — actual effort against the estimate.
- `async delete_time(log_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('my_tasks',), 'e…`: 
- `async list_messages(milestone_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('my_task…`: 
- `async post_message(milestone_id: int, body: str=Form(''), mention_user_ids: str=Form(''), files: list[UploadF…`: Send a message (and/or drawings, files) to the WBS team. Tag
- `async create_subtask(task_id: int, payload: PmSubtaskCreate, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async update_subtask(subtask_id: int, payload: PmSubtaskUpdate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async delete_subtask(subtask_id: int, db: Session=Depends(get_db), user: User=Depends(_work_access(('my_tasks…`: 
- _27 private name(s) not listed_

### `app/modules/projects/schemas/document.py`

- class `PmProjectDocumentResponse(BaseModel)`: 

### `app/modules/projects/schemas/milestone.py`

- class `PmPerson(BaseModel)`: 
- class `PmMilestoneCreate(BaseModel)`: 
- class `PmMilestoneUpdate(BaseModel)`: 
- class `PmMilestoneAcceptPayload(BaseModel)`: 
- class `PmMilestoneMovePayload(BaseModel)`: 
- class `PmMilestoneTeamPayload(BaseModel)`: 
- class `PmReasonPayload(BaseModel)`: 
- class `PmMilestoneSubmitPayload(BaseModel)`: 
- class `PmProjectMilestoneResponse(BaseModel)`: 

### `app/modules/projects/schemas/project.py`

- class `PmProjectCreate(_PoSoCheck)`: 
- class `PmProjectWithMachineCreate(BaseModel)`: 'Add New Project': the PM project and its machine in one save. Client and
- class `PmProjectUpdate(_PoSoCheck)`: 
- class `PmProjectTransitionPayload(BaseModel)`: 
- class `PmStagePayload(BaseModel)`: 
- class `PmClosureCheck(BaseModel)`: 
- class `PmClosureResponse(BaseModel)`: 
- class `PmNextMilestone(BaseModel)`: 
- class `PmProjectResponse(BaseModel)`: 
- _2 private name(s) not listed_

### `app/modules/projects/schemas/task.py`

- class `PmTaskCreate(BaseModel)`: 
- class `PmTaskUpdatePayload(BaseModel)`: 
- class `PmSelfTaskCreate(BaseModel)`: A team member adding a task for themselves.
- class `PmTimeLogCreate(BaseModel)`: 
- class `PmTimeLogResponse(BaseModel)`: 
- class `PmTaskReasonPayload(BaseModel)`: 
- class `PmTaskCompletePayload(BaseModel)`: What was delivered — kept on the task's Done history entry.
- class `PmTaskCommentPayload(BaseModel)`: 
- class `PmSubtaskCreate(BaseModel)`: 
- class `PmSubtaskUpdate(BaseModel)`: 
- class `PmSubtaskResponse(BaseModel)`: 
- class `PmTaskUpdateResponse(BaseModel)`: 
- class `PmProjectTaskResponse(BaseModel)`: 
- class `PmTaskDetailResponse(BaseModel)`: 
- class `PmMilestoneWorkspaceResponse(BaseModel)`: 
- class `PmCommItem(BaseModel)`: One line of a project's correspondence log: a WBS chat message, a
- class `PmMessageResponse(BaseModel)`: 

### `app/modules/projects/schemas/units.py`

Units (vehicles / lots) of a historic Project Management project created from a Sales Order

- class `ProjectUnitResponse(BaseModel)`: 
- class `ProjectWholeRow(BaseModel)`: The single 360 row of a project with no units: what every department has linked to the project itse…
- class `ProjectUnitsResponse(BaseModel)`: 
- class `ProjectUnitLookupItem(BaseModel)`: 

### `app/modules/projects/so_projects.py`

Project linking hub — what Production, Store, Quality, Dispatch, Procurement and

- `register_project_hook(fn: Callable)`: Other modules start their work when a project is created or gains
- `register_element_status_hook(fn: Callable)`: Later phases refine an element's status: fn(db, element, so, status) returns
- `register_department_provider(key: str, fn: Callable)`: fn(db, project, elements) -> {element_id: cell \| None} for one 360-table column.
- `register_project_provider(key: str, fn: Callable)`: fn(db, project) -> cell \| None for ONE department of the "Whole project" row —
- `generate_op_number(db: Session, on: date \| None=None)`: PEW-<N> — one series shared with the PM projects and past machines (core/pew_numbers.py);
- `needs_project(so: SalesOrder)`: Only New Project orders that build RRVs get a project; Service / Rental orders
- `element_display(project: PmProject, element: PmProjectElement)`: 'PEW-78 / 01 · Vehicle 1' — how pickers and chips name an element.
- `project_label(project: PmProject)`: 'PEW-80 — Central Railway — PO 771' — how pickers and chips name a project.
- `ensure_project_for_order(db: Session, so: SalesOrder, actor: User \| None, *, create: bool=False, project_man…`: Syncs the order's existing project: its elements follow the order's lines /
- `sync_elements(db: Session, project: PmProject, so: SalesOrder)`: One vehicle element per RRV delivery row, one lot per spares / other line.
- `refresh_element_status(db: Session, element: PmProjectElement, *, so: SalesOrder \| None=None, events: list[S…`: Re-derive one element's status and store it. Cancelled stays cancelled.
- `refresh_project_status(project: PmProject, so: SalesOrder \| None=None)`: A cancelled Sales Order cancels its project (unless already closed). Every
- `refresh_order_project(db: Session, so: SalesOrder, *, project: PmProject \| None=None)`: Re-derive every element and the project status — called after a delivery
- `project_dispatch_cell(db: Session, project: PmProject)`: Dispatch of a project with no units: the Store dispatch issues booked to the
- `project_level_cells(db: Session, project: PmProject)`: {department: cell \| None} of the "Whole project" row (no units).
- `department_cells(db: Session, project: PmProject, so: SalesOrder \| None, elements: list[PmProjectElement])`: {element_id: {department: cell \| None}} for the 360 table. A project with no
- `project_has_units(db: Session, project_id: int)`: True for a historic sales-order project: it has live (non-cancelled) vehicles / lots, so work
- `project_for_order(db: Session, so_id: int)`: 
- `elements_for_order(db: Session, so_id: int, *, include_cancelled: bool=False)`: 
- `element_for_schedule(db: Session, schedule_id: int)`: The vehicle element of a Sales delivery row (None for a row with no project).
- `resolve_project(db: Session, project_id: int, *, allow_closed: bool=False)`: 
- `resolve_element(db: Session, element_id: int, *, project_id: int \| None=None, allow_cancelled: bool=False)`: Validate an element id another module received (404 unknown, 422 wrong
- `resolve_link(db: Session, project_id: int \| None, element_id: int \| None, *, what: str, allow_closed: bool=…`: The one rule every department uses to validate a project pick (AC-61b).
- `project_machine(db: Session, project: PmProject)`: (machine id, serial) of the project's machine (lowest id), None if none registered yet.
- `project_pick_label(db: Session, project: PmProject)`: 'PEW-82 · Central Railway · machine MC-1042' — how a picker names a project without units.
- `refresh_project_lifecycle(db: Session, project: PmProject, user: User \| None=None)`: Move the lifecycle stage to 'dispatched' when the work is dispatched. With units: every live
- `awaiting_project(db: Session, so: SalesOrder)`: A confirmed-or-later New Project order with an RRV line and no project yet —
- `project_managers(db: Session)`: Active users flagged Project manager who can open Project Management.
- `notify_project_needed(db: Session, so: SalesOrder, actor: User \| None)`: Bell (no Teams — owner rule: Teams only for approvals / reminders) to the
- _11 private name(s) not listed_

### `app/modules/projects/views.py`

Response builders shared by the management-side and department-side

- `names(db: Session)`: 
- `people(cache: _Names, ids)`: 
- `project_response(db: Session, project: PmProject, user: User \| None=None, cache: _Names \| None=None)`: 
- `milestone_response(db: Session, m: PmProjectMilestone, cache: _Names \| None=None, tasks: list[PmProjectTask]…`: 
- `logged_hours(db: Session, task_ids: list[int])`: 
- `task_response(db: Session, t: PmProjectTask, viewer: User \| None=None, cache: _Names \| None=None, counts: d…`: 
- `task_list(db: Session, tasks: list[PmProjectTask], viewer: User \| None=None, cache: _Names \| None=None)`: 
- `document_response(doc: PmProjectDocument, cache: _Names)`: 
- `documents_for(db: Session, cache: _Names, **filters)`: 
- `task_detail(db: Session, t: PmProjectTask, viewer: User)`: 
- `workspace_response(db: Session, m: PmProjectMilestone, viewer: User, role: str)`: role: manage / lead see everything; a member sees the WBS name
- `message_list(db: Session, messages: list[PmMilestoneMessage])`: 
- `communications(db: Session, project: PmProject)`: The project's correspondence log, newest first: every WBS chat
- `breakdown(db: Session, project: PmProject, milestones: list[PmProjectMilestone], viewer: User)`: The whole hierarchy in one read: project → WBS elements (in step order)
- _1 private name(s) not listed_

### `app/modules/projects/workflow.py`

Project → WBS → Task → Sub-task rules shared by the management-side

- `now()`: 
- `user_label(user: User \| None)`: 
- `name_of(db: Session, user_id: int \| None)`: 
- `is_admin(user: User)`: 
- `is_management(user: User)`: 
- `can_manage(project: PmProject, user: User)`: Authority on a project: management or its own project manager.
- `ticked_on(project: PmProject, user: User, tab: str, action: str)`: True when the user holds Project Management › <tab> › <action> AND the
- `may_change(project: PmProject, user: User)`: The project page's `can_manage` flag: authority, or the record is inside
- `can_decide(project: PmProject, user: User)`: May DECIDE (accept / reject a WBS) on the old, pre-engine path: Partners, Directors, holders of
- `require_decision(project: PmProject, user: User, action: str)`: 
- `require_management(user: User, action: str)`: 
- `require_manage(project: PmProject, user: User, action: str, grant: tuple[str, str] \| None=EDIT_GRANT)`: Management / the project manager, OR the role tick `grant` (tab, action)
- `management_ids(db: Session)`: Active Partners/Directors — the escalation level for long-overdue WBS elements.
- `department_head_ids(dept: Department \| None)`: 
- `headed_department_ids(db: Session, user: User)`: 
- `is_department_head(db: Session, user: User, department_id: int \| None)`: 
- `department_member_ids(db: Session, dept: Department)`: People a head can assign tasks to: the department's heads, plus users
- `assistant_ids(milestone: PmProjectMilestone)`: 
- `team_ids(milestone: PmProjectMilestone)`: Lead first, then assistants — the people working the WBS.
- `is_milestone_lead(db: Session, user: User, milestone: PmProjectMilestone)`: Lead rights: the named lead, any head of the department, or an admin.
- `is_team_member(user: User, milestone: PmProjectMilestone)`: 
- `owner_ids(db: Session, milestone: PmProjectMilestone)`: Who answers for a WBS: its lead plus the department's heads.
- `require_head(db: Session, user: User, milestone: PmProjectMilestone, action: str)`: 
- `blocking_milestone(db: Session, milestone: PmProjectMilestone)`: The step this one is waiting for (by its start rule). None means the
- `blocking_reason(db: Session, milestone: PmProjectMilestone)`: 'Waits for step 3 'GA design' to be achieved' — None when unlocked.
- `require_unlocked(db: Session, milestone: PmProjectMilestone, action: str)`: 
- `notify_unlocked_successors(db: Session, project: PmProject, actor: User \| None)`: After a step is achieved or cancelled, tell the team of every step
- `locked_milestone_ids(db: Session, project_id: int)`: Not-started steps currently waiting on something — taken before a
- `notify_newly_unlocked(db: Session, project: PmProject, before: set[int], actor: User \| None)`: 
- `auto_complete(db: Session, project: PmProject, actor: User \| None)`: Active → Technically complete as soon as every WBS that isn't
- `require_project_active(project: PmProject)`: Departments and users can only work while the project is Active —
- `subtask_counts(db: Session, task_ids: list[int])`: task_id → (total, done) sub-tasks.
- `task_progress(task: PmProjectTask, counts: tuple[int, int] \| None)`: 
- `task_is_overdue(task: PmProjectTask, today: date \| None=None)`: 
- `live_tasks(tasks: list[PmProjectTask])`: 
- `milestone_progress(milestone: PmProjectMilestone, tasks: list[PmProjectTask])`: 
- `milestone_flags(milestone: PmProjectMilestone, tasks: list[PmProjectTask], today: date \| None=None)`: Overdue: target date passed and not achieved. At risk: not yet
- `milestone_forecast(milestone: PmProjectMilestone, tasks: list[PmProjectTask], today: date \| None=None)`: Expected finish: the actual date once achieved; otherwise the latest of
- `project_rollup(db: Session, project: PmProject, today: date \| None=None)`: Everything the project list / dashboard shows that is computed.
- `milestone_tasks(db: Session, milestone_id: int)`: 
- `audit(db: Session, project_id: int, user: User, action: str, summary: str, subtab_key: str='milestones', fiel…`: 
- `set_task_status(db: Session, task: PmProjectTask, user: User, new_status: str, comment: str \| None=None)`: Every task status change goes through here so the task history
- `notify_many(db: Session, user_ids, actor: User \| None, title: str, message: str, ntype: str, entity_type: st…`: 
- `notify_department_heads(db: Session, milestone: PmProjectMilestone, actor: User \| None, title: str, message:…`: WBS lead + the department's heads.
- `project_owner_ids(db: Session, project: PmProject)`: Who 'management' means for a notification about one project: its
- _1 private name(s) not listed_

