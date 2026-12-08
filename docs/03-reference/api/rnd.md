# API reference: rnd

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


127 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/rnd/dashboard` | `rnd_dashboard` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=dashboard) |  |  |
| GET | `/api/v1/rnd/documents` | `list_documents` |  | require_app_access(app_name=rnd); login |  | list |
| POST | `/api/v1/rnd/documents` | `upload_documents` |  | require_app_access(app_name=rnd); login | Union, list, str | list |
| DELETE | `/api/v1/rnd/documents/{document_id}` | `delete_document` |  | require_app_access(app_name=rnd); login |  |  |
| GET | `/api/v1/rnd/documents/{document_id}/content` | `get_document_content` | Raw bytes for in-app viewing via the app-only Graph token — never the | require_app_access(app_name=rnd); login |  |  |
| GET | `/api/v1/rnd/documents/{document_id}/preview` | `preview_document` | Short-lived Microsoft-viewer link for the in-portal viewer (Word, Excel, PowerPoint, ...), | require_app_access(app_name=rnd); login |  |  |
| POST | `/api/v1/rnd/documents/{document_id}/replace` | `replace_document` | Swap the file of a document (e.g. a task's drawing after a correction): | require_app_access(app_name=rnd); login | UploadFile | RndDocumentResponse |
| GET | `/api/v1/rnd/history/admin/list` | `admin_list_history` | Admin-only: list all users' history, optionally filtered by user_id or tool_name. | require_app_access(app_name=rnd); login; require_admin |  |  |
| GET | `/api/v1/rnd/history/admin/users` | `admin_list_users_with_history` | Admin-only: list all users who have at least one saved calculation. | require_app_access(app_name=rnd); login; require_admin |  |  |
| DELETE | `/api/v1/rnd/history/delete/{calc_id}` | `delete_history` |  | require_app_access(app_name=rnd); login |  |  |
| GET | `/api/v1/rnd/history/detail/{calc_id}` | `get_history_detail` |  | require_app_access(app_name=rnd); login |  |  |
| GET | `/api/v1/rnd/history/list` | `list_history` | Returns the current user's own history. | require_app_access(app_name=rnd); login |  |  |
| PATCH | `/api/v1/rnd/history/rename/{calc_id}` | `rename_history` |  | require_app_access(app_name=rnd); login | RenameHistoryRequest |  |
| PUT | `/api/v1/rnd/history/rename/{calc_id}` | `rename_history` |  | require_app_access(app_name=rnd); login | RenameHistoryRequest |  |
| POST | `/api/v1/rnd/history/save` | `save_history` |  | require_app_access(app_name=rnd); login | SaveHistoryRequest |  |
| GET | `/api/v1/rnd/machines/{machine_id}/task-access` | `machine_task_access` | Same for a past machine of All Projects (R&D heads, management, admins give tasks): | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| GET | `/api/v1/rnd/machines/{machine_id}/tasks` | `list_machine_tasks` | R&D tasks on a past machine of All Projects — same visibility rule. | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| POST | `/api/v1/rnd/machines/{machine_id}/tasks` | `create_machine_task` | An R&D task on a past machine of All Projects. | require_app_access(app_name=rnd); login; _task_screen_access | Union, int, str |  |
| GET | `/api/v1/rnd/pm-projects/{pm_project_id}/task-access` | `pm_task_access` | Same for a Project Management project: `can_manage` (admin, R&D head, the project's | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| GET | `/api/v1/rnd/pm-projects/{pm_project_id}/tasks` | `list_pm_tasks` | R&D tasks on a Project Management project — same visibility rule. | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| POST | `/api/v1/rnd/pm-projects/{pm_project_id}/tasks` | `create_pm_task` | An R&D task on a Project Management project (from its R&D page). | require_app_access(app_name=rnd); login; _task_screen_access | Union, int, str |  |
| POST | `/api/v1/rnd/project-task-approvals/{approval_id}/decide` | `decide_approval` |  | require_app_access(app_name=rnd); login; _task_screen_access | ApprovalDecision |  |
| POST | `/api/v1/rnd/project-task-approvals/{approval_id}/withdraw` | `withdraw_approval` |  | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| GET | `/api/v1/rnd/project-tasks/mine` | `my_project_tasks` | Tasks assigned to me on any R&D project (open by default) — for R&D › My Tasks. | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| DELETE | `/api/v1/rnd/project-tasks/{task_id}` | `delete_task` | Remove a cancelled task for good (with its sub-tasks, history, approval requests and file… | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| PATCH | `/api/v1/rnd/project-tasks/{task_id}` | `edit_task` | The task's creator (or a lead / admin) changes what, who or when — only while it is open. | require_app_access(app_name=rnd); login; _task_screen_access | TaskEditPayload |  |
| POST | `/api/v1/rnd/project-tasks/{task_id}/approvals` | `request_approval` | Assignee asks whoever created the task (or a lead) to approve something task-related. | require_app_access(app_name=rnd); login; _task_screen_access | Union, str |  |
| POST | `/api/v1/rnd/project-tasks/{task_id}/cancel` | `cancel_task` |  | require_app_access(app_name=rnd); login; _task_screen_access | ReviewPayload |  |
| POST | `/api/v1/rnd/project-tasks/{task_id}/complete` | `complete_task` | The assignee completes the task (remarks + files; a delay reason when late). Whoever revi… | require_app_access(app_name=rnd); login; _task_screen_access | Union, str |  |
| GET | `/api/v1/rnd/project-tasks/{task_id}/detail` | `project_task_detail` | One project task on its own page (R&D › R&D Tasks › task): the task, its main task | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| POST | `/api/v1/rnd/project-tasks/{task_id}/extend` | `extend_task` |  | require_app_access(app_name=rnd); login; _task_screen_access | str |  |
| POST | `/api/v1/rnd/project-tasks/{task_id}/progress` | `task_progress` | Tick / untick a checklist step or change the work status of an open task — | require_app_access(app_name=rnd); login; _task_screen_access | TaskProgressPayload |  |
| POST | `/api/v1/rnd/project-tasks/{task_id}/reopen` | `reopen_task` |  | require_app_access(app_name=rnd); login; _task_screen_access | ReviewPayload |  |
| POST | `/api/v1/rnd/project-tasks/{task_id}/subtasks` | `create_subtask` | The assignee of an open task hands part of it to someone on the project team. `document_i… | require_app_access(app_name=rnd); login; _task_screen_access | Union, bool, int, str |  |
| POST | `/api/v1/rnd/project-tasks/{task_id}/update` | `add_task_update` | Post a note and / or share files on an open task; the task stays open. The assignee's fil… | require_app_access(app_name=rnd); login; _task_screen_access | Union, str |  |
| GET | `/api/v1/rnd/projects` | `list_projects` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects) |  | list |
| POST | `/api/v1/rnd/projects` | `create_project` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects); require_tab_action(module=rnd, subtab=projects, action=crea… | RndProjectCreate | RndProjectResponse |
| GET | `/api/v1/rnd/projects/budget-options` | `budget_options` | Finance budgets a project can link to: Open / In progress, not held by another project. | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects) |  |  |
| GET | `/api/v1/rnd/projects/source-options` | `source_options` | Picker options for a project's origin: [{id, label, sub}] (max 20), only records the user… | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects) |  |  |
| DELETE | `/api/v1/rnd/projects/{project_id}` | `delete_project` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects); require_tab_action(module=rnd, subtab=projects, action=dele… |  |  |
| GET | `/api/v1/rnd/projects/{project_id}` | `get_project` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects) |  | RndProjectDetailResponse |
| PATCH | `/api/v1/rnd/projects/{project_id}` | `update_project` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects); require_tab_action(module=rnd, subtab=projects, action=edit) | RndProjectUpdate | RndProjectResponse |
| GET | `/api/v1/rnd/projects/{project_id}/budget` | `project_budget_spend` | Budget, committed (open POs), actual (posted vouchers) and available for the project. | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects) |  |  |
| GET | `/api/v1/rnd/projects/{project_id}/feasibility` | `get_feasibility` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects) |  | Union |
| PUT | `/api/v1/rnd/projects/{project_id}/feasibility` | `upsert_feasibility` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects); require_tab_action(module=rnd, subtab=projects, action=edit) | RndFeasibilityStudyUpdate | RndFeasibilityStudyResponse |
| GET | `/api/v1/rnd/projects/{project_id}/history` | `project_history` | Everything that happened on the project, newest first: project changes | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects) |  |  |
| POST | `/api/v1/rnd/projects/{project_id}/stage` | `change_stage` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=projects); require_tab_action(module=rnd, subtab=projects, action=edit) | RndProjectStagePayload | RndProjectResponse |
| GET | `/api/v1/rnd/projects/{project_id}/task-access` | `task_access` | Whether the current user can hand out top-level tasks (leads / admins), and | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| GET | `/api/v1/rnd/projects/{project_id}/tasks` | `list_tasks` | Leads / admins: every task on the project. Others: tasks assigned to | require_app_access(app_name=rnd); login; _task_screen_access |  |  |
| POST | `/api/v1/rnd/projects/{project_id}/tasks` | `create_task` |  | require_app_access(app_name=rnd); login; _task_screen_access | Union, int, str |  |
| POST | `/api/v1/rnd/requirement-work/approvals/{approval_id}/decide` | `decide_approval` |  | _require_requirement_side; login | ApprovalDecision |  |
| POST | `/api/v1/rnd/requirement-work/approvals/{approval_id}/withdraw` | `withdraw_approval` |  | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/document-categories` | `document_categories` | The fixed category list for the upload picker (Technical Offer is system-set and not offe… | _require_requirement_side; login |  |  |
| PATCH | `/api/v1/rnd/requirement-work/documents/{document_id}/category` | `set_document_category` | The uploader or the R&D head changes a file's category. | _require_requirement_side; login | CategoryPayload |  |
| GET | `/api/v1/rnd/requirement-work/documents/{document_id}/content` | `document_content` |  | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/documents/{document_id}/download-url` | `document_download_url` |  | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/documents/{document_id}/preview` | `document_preview` | Short-lived Microsoft-viewer link for the in-portal viewer (Word, Excel, PowerPoint, ...), | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/documents/{document_id}/replace` | `replace_requirement_document` | Replace from the requirement's Documents tab: same row, same category and | _require_requirement_side; login | UploadFile |  |
| DELETE | `/api/v1/rnd/requirement-work/documents/{document_id}/share-with-bd` | `unshare_document_with_bd` | Take a one-click share back (the person who shared it, or the R&D head). Files sent as | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/documents/{document_id}/share-with-bd` | `share_document_with_bd` | One click: list this R&D file under the inquiry's / tender's Internal Documents in CRM, f… | _require_requirement_side; login |  |  |
| DELETE | `/api/v1/rnd/requirement-work/task-documents/{document_id}` | `delete_task_document` | Remove a file from a task. The SharePoint file is kept (task files may be shared | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/task-documents/{document_id}/replace` | `replace_task_document` | Put a new file in place of a task file: same task, same place in the list. | _require_requirement_side; login | UploadFile |  |
| GET | `/api/v1/rnd/requirement-work/tasks/mine` | `my_tasks` | Tasks assigned to me across requirements (open + awaiting review by default). | _require_requirement_side; login |  |  |
| DELETE | `/api/v1/rnd/requirement-work/tasks/{task_id}` | `delete_task` | Remove a cancelled task for good (with its sub-tasks, history, approval requests and file… | _require_requirement_side; login |  |  |
| PATCH | `/api/v1/rnd/requirement-work/tasks/{task_id}` | `edit_task` | The person who gave the task (or the R&D head) changes what, who or when — only while it … | _require_requirement_side; login | TaskEditPayload |  |
| POST | `/api/v1/rnd/requirement-work/tasks/{task_id}/approvals` | `request_approval` | Assignee asks the person who gave the task (or the R&D head) to approve something task-re… | _require_requirement_side; login | Union, str |  |
| POST | `/api/v1/rnd/requirement-work/tasks/{task_id}/cancel` | `cancel_task` |  | _require_requirement_side; login | ReviewPayload |  |
| POST | `/api/v1/rnd/requirement-work/tasks/{task_id}/complete` | `complete_task` | The assignee completes the task (remarks + files; a delay reason when late). The person w… | _require_requirement_side; login | Union, str |  |
| GET | `/api/v1/rnd/requirement-work/tasks/{task_id}/detail` | `task_detail` | One requirement task on its own page (R&D › R&D Tasks › task): the task, its | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/tasks/{task_id}/extend` | `extend_task` | Assignee: why it isn't done, and the new completion date (= new due date). | _require_requirement_side; login | str |  |
| POST | `/api/v1/rnd/requirement-work/tasks/{task_id}/progress` | `task_progress` | Tick / untick a checklist step, change the work status or enter the progress | _require_requirement_side; login | TaskProgressPayload |  |
| POST | `/api/v1/rnd/requirement-work/tasks/{task_id}/reopen` | `reopen_task` |  | _require_requirement_side; login | ReviewPayload |  |
| POST | `/api/v1/rnd/requirement-work/tasks/{task_id}/subtasks` | `create_subtask` | The assignee of an open task hands part of it to someone in R&D or an | _require_requirement_side; login | Union, bool, int, str |  |
| POST | `/api/v1/rnd/requirement-work/tasks/{task_id}/update` | `add_task_update` | Post a note and / or share files on an open task; the task stays open. The assignee's fil… | _require_requirement_side; login | Union, str |  |
| DELETE | `/api/v1/rnd/requirement-work/technical-offers/{offer_id}` | `delete_technical_offer` | Delete an upload that was not released yet (pending or returned). | _require_requirement_side; login |  |  |
| PATCH | `/api/v1/rnd/requirement-work/technical-offers/{offer_id}` | `update_technical_offer` | Change the title, offer date or notes — only while the offer isn't released. | _require_requirement_side; login | TechnicalOfferUpdate |  |
| GET | `/api/v1/rnd/requirement-work/technical-offers/{offer_id}/file` | `technical_offer_file` | The offer's uploaded file (offer → requirement → Download access first, so an id can't be… | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/technical-offers/{offer_id}/release` | `release_technical_offer` | R&D head's sign-off: an uploaded offer waiting for release becomes the offer CRM | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/technical-offers/{offer_id}/return` | `return_technical_offer` | R&D head sends an uploaded offer back with the reason; the uploader uploads a corrected f… | _require_requirement_side; login | TechnicalOfferReturn |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/all-documents` | `all_documents` | Every file on the requirement R&D may see, in one list for the | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/assignees` | `list_assignees` | Who can be given a task here: R&D people and the engineers of Design / | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/documents` | `list_documents` |  | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/{source}/{record_id}/documents` | `upload_documents` | Upload files to the requirement under one fixed category (required). | _require_requirement_side; login | Union, list |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/history` | `requirement_history` | The requirement's Timeline, newest first (R&D side only). | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/linkable-projects` | `linkable_projects` | R&D head: existing projects that can still be linked (not cancelled, not already linked). | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/my-access` | `my_access` |  | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/projects` | `linked_projects` | Prototype / Research projects this requirement is linked to. | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/{source}/{record_id}/projects` | `link_project` |  | _require_requirement_side; login | ProjectLinkPayload |  |
| DELETE | `/api/v1/rnd/requirement-work/{source}/{record_id}/projects/{project_id}` | `unlink_project` |  | _require_requirement_side; login |  |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/tasks` | `list_tasks` | Every task on the requirement for the R&D side; someone outside R&D | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/{source}/{record_id}/tasks` | `create_task` | Give a task on the requirement to a person in R&D or in an engineering department. | _require_requirement_side; login | Union, int, str |  |
| GET | `/api/v1/rnd/requirement-work/{source}/{record_id}/technical-offers` | `list_technical_offers` |  | _require_requirement_side; login |  |  |
| POST | `/api/v1/rnd/requirement-work/{source}/{record_id}/technical-offers` | `upload_technical_offer` | Upload R&D's Technical Offer (Word .docx or PDF) on an accepted requirement. It waits for… | _require_requirement_side; login | Union |  |
| GET | `/api/v1/rnd/requirements` | `list_requirements` | Every requirement the user may see — needs-my-review first, then by R&D ID ascending. | _require_requirement_user; login |  |  |
| POST | `/api/v1/rnd/requirements/requests/{request_id}/close` | `close_request` | R&D closes a request without a response (nothing to deliver). Same right as responding | _require_requirement_user; login | ClosePayload |  |
| POST | `/api/v1/rnd/requirements/requests/{request_id}/respond` | `respond_to_request` | `ask_details=true`: R&D asks BD for more details in `remarks` — the request stays open | _require_requirement_user; login | Union, bool |  |
| GET | `/api/v1/rnd/requirements/{source}/{record_id}` | `get_requirement` |  | _require_requirement_user; login |  |  |
| POST | `/api/v1/rnd/requirements/{source}/{record_id}/accept` | `accept_requirement` | Accept the latest revision (R&D head, or R&D › Requirements › Review › Approve; not an ad… | _require_requirement_user; login | Union |  |
| GET | `/api/v1/rnd/settings` | `read_settings` |  | require_app_access(app_name=rnd); login |  |  |
| GET | `/api/v1/rnd/settings/people` | `rnd_people` | Active users with R&D access (granted in Organization) — for the | require_app_access(app_name=rnd); login |  |  |
| GET | `/api/v1/rnd/tasks` | `list_tasks` | Tasks the user may see, parent reference ascending then task id ascending. | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) |  |  |
| POST | `/api/v1/rnd/tasks` | `create_task` | Create Task. Type decides the form: `requirement` (source + record_id of an accepted | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) | Union, int, str |  |
| GET | `/api/v1/rnd/tasks/analytics` | `task_analytics` | Tiles (total / pending / completed / overdue / average progress), by person and by | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) |  |  |
| GET | `/api/v1/rnd/tasks/assignees` | `assignees` | Who the chosen requirement / project can give the task to (after the role's "Assign to" r… | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) |  |  |
| GET | `/api/v1/rnd/tasks/filter-options` | `filter_options` | Values for the Filters popup — only from tasks the user may see. | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) |  |  |
| GET | `/api/v1/rnd/tasks/pm-project-options` | `pm_project_options` | Every All Projects entry the user may give R&D tasks on (the Project picker of Create Tas… | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) |  |  |
| GET | `/api/v1/rnd/tasks/pm-project-options/empty-reason` | `pm_project_options_empty_reason` | Why the Project picker of Create Task is empty, so the form states the real reason: | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) |  |  |
| GET | `/api/v1/rnd/tasks/project-options` | `project_options` | Prototype / Research projects the user may give tasks on: a lead of the project, an admin, | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) |  |  |
| GET | `/api/v1/rnd/tasks/requirement-options` | `requirement_options` | Requirements the user can open whose latest revision is accepted (the Requirement picker … | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tasks) |  |  |
| POST | `/api/v1/rnd/tools/braking/braking_calculate` | `calculate_braking` | Calculate braking performance | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=braking) | BrakingInput |  |
| POST | `/api/v1/rnd/tools/braking/braking_download_docx` | `download_braking_docx` | Generate and download DOCX report with detailed step-by-step calculations | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=braking) | BrakingInput |  |
| POST | `/api/v1/rnd/tools/braking/braking_report_pdf` | `download_braking_pdf` | Generate and download PDF report for braking calculations | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=braking) | BrakingInput |  |
| POST | `/api/v1/rnd/tools/hydraulic/calculate` | `calculate_hydraulic` | Calculate hydraulic motor/pump parameters | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=hydraulic) | Mapping | dict |
| POST | `/api/v1/rnd/tools/hydraulic/download-report` | `download_hydraulic_report` | Download hydraulic calculation report as DOCX | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=hydraulic) | Mapping |  |
| POST | `/api/v1/rnd/tools/hydraulic/hydraulic_report_pdf` | `download_hydraulic_pdf` | Generate and download a PDF report (LaTeX -> PDF) for Pump & Motor (cc) calculations | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=hydraulic) | Mapping |  |
| POST | `/api/v1/rnd/tools/load-distribution/calculate` | `calculate_load_distribution` | Calculate load distribution and return results with formatted report | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=load_distribution) | LoadDistributionInput | Dict |
| POST | `/api/v1/rnd/tools/load-distribution/download-report` | `download_load_distribution_report` | Generate and download DOCX report for load distribution calculation | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=load_distribution) | LoadDistributionInput |  |
| POST | `/api/v1/rnd/tools/qmax/calculate` | `calculate` | Calculate Qmax values | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=qmax) | QmaxInput | Dict |
| POST | `/api/v1/rnd/tools/qmax/download-report` | `download_report` | Download Qmax calculation report as DOCX | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=qmax) | QmaxInput |  |
| GET | `/api/v1/rnd/tools/spline/` | `spline_page` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=spline) |  |  |
| POST | `/api/v1/rnd/tools/spline/calculate` | `calculate` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=spline) | SplineInput |  |
| POST | `/api/v1/rnd/tools/spline/docx` | `docx_report` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=spline) | SplineInput |  |
| POST | `/api/v1/rnd/tools/spline/report` | `report` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=spline) | SplineInput |  |
| POST | `/api/v1/rnd/tools/tractive-effort/calculate` | `calculate_tractive_effort` | Calculate tractive effort and return results with formatted report | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tractive_effort) | TractiveEffortInput | Dict |
| POST | `/api/v1/rnd/tools/tractive-effort/download-report` | `download_tractive_effort_report` | Generate and download DOCX report for tractive effort calculation | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=tractive_effort) | TractiveEffortInput |  |
| POST | `/api/v1/rnd/tools/vehicle-performance/calculate` | `calculate_vehicle_performance` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=vehicle_performance) | VehiclePerformanceInput | Dict |
| POST | `/api/v1/rnd/tools/vehicle-performance/download-report` | `download_vehicle_performance_report` |  | require_app_access(app_name=rnd); login; require_tab_access(module=rnd, subtab=vehicle_performance) | VehiclePerformanceInput |  |
