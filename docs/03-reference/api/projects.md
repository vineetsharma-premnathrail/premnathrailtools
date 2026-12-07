# API reference: projects

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


93 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/pm-ongoing/departments/{department_id}/people` | `department_people` | A department's people (heads first) — whom a milestone can be given to. | login |  |  |
| DELETE | `/api/v1/pm-ongoing/files/{document_id}` | `remove_file` |  | login |  | TaskActivityOut |
| GET | `/api/v1/pm-ongoing/files/{document_id}/content` | `task_file` |  | login |  |  |
| GET | `/api/v1/pm-ongoing/my` | `my_work` | The viewer's own work only: milestones they own, milestones where one | login |  | list |
| GET | `/api/v1/pm-ongoing/people` | `all_people` | Everyone a milestone owner can give a sub-task to (active users the caller's role lets th… | login |  |  |
| DELETE | `/api/v1/pm-ongoing/subtasks/{subtask_id}` | `delete_subtask` |  | login |  | DeptTaskOut |
| PATCH | `/api/v1/pm-ongoing/subtasks/{subtask_id}` | `edit_subtask` | Change a task's (or sub-task's) name, person or due date — whoever gave | login | SubtaskEdit | DeptTaskOut |
| GET | `/api/v1/pm-ongoing/subtasks/{subtask_id}/activity` | `subtask_activity` |  | login |  | TaskActivityOut |
| POST | `/api/v1/pm-ongoing/subtasks/{subtask_id}/files` | `add_subtask_files` |  | login | list, str | TaskActivityOut |
| POST | `/api/v1/pm-ongoing/subtasks/{subtask_id}/remarks` | `add_subtask_remark` |  | login | RemarkCreate | TaskActivityOut |
| POST | `/api/v1/pm-ongoing/subtasks/{subtask_id}/status` | `toggle_subtask` |  | login | SubtaskStatus | DeptTaskOut |
| POST | `/api/v1/pm-ongoing/subtasks/{subtask_id}/subtasks` | `add_child_subtask` | Add a checklist item to a task. A checklist item is only a line to tick | login | ChecklistItemCreate | DeptTaskOut |
| GET | `/api/v1/pm-ongoing/tasks/{task_id}` | `one_task` | A milestone in full — for its owner, the people on its sub-tasks, | login |  | DeptTaskOut |
| GET | `/api/v1/pm-ongoing/tasks/{task_id}/activity` | `task_activity` |  | login |  | TaskActivityOut |
| POST | `/api/v1/pm-ongoing/tasks/{task_id}/files` | `add_files` |  | login | list, str | TaskActivityOut |
| POST | `/api/v1/pm-ongoing/tasks/{task_id}/remarks` | `add_remark` |  | login | RemarkCreate | TaskActivityOut |
| POST | `/api/v1/pm-ongoing/tasks/{task_id}/status` | `change_status` |  | login | TaskStatusPayload | DeptTaskOut |
| POST | `/api/v1/pm-ongoing/tasks/{task_id}/subtasks` | `add_subtask` |  | login | SubtaskCreate | DeptTaskOut |
| GET | `/api/v1/pm-work/department/milestones` | `department_milestones` |  | _work_access(action=view, pm_tabs=department_work); login |  | list |
| GET | `/api/v1/pm-work/department/projects` | `department_projects` | Projects the user works on, each with the WBS elements they lead (or | _work_access(action=view, pm_tabs=my_tasks\|department_work); login |  |  |
| GET | `/api/v1/pm-work/department/tasks` | `department_tasks` |  | _work_access(action=view, pm_tabs=department_work); login |  | list |
| GET | `/api/v1/pm-work/department/workload` | `department_workload` | Open tasks and estimated hours per person, for the head to balance work. | _work_access(action=view, pm_tabs=department_work); login |  |  |
| GET | `/api/v1/pm-work/departments/{department_id}/people` | `department_people` | People a task can be assigned to: this department's members (the | _work_access(action=view, pm_tabs=department_work); login |  |  |
| DELETE | `/api/v1/pm-work/files/{document_id}` | `delete_file` |  | _work_access(action=edit, pm_tabs=my_tasks\|department_work); login |  |  |
| GET | `/api/v1/pm-work/files/{document_id}/content` | `get_file` |  | _work_access(action=view, pm_tabs=my_tasks\|department_work); login |  |  |
| GET | `/api/v1/pm-work/me` | `my_work_context` |  | _work_access(action=view, pm_tabs=my_tasks\|department_work); login |  |  |
| GET | `/api/v1/pm-work/milestones/{milestone_id}` | `milestone_workspace` |  | _work_access(action=view, pm_tabs=my_tasks\|department_work); login |  | PmMilestoneWorkspaceResponse |
| GET | `/api/v1/pm-work/milestones/{milestone_id}/breakdown` | `milestone_breakdown` | The lead's audit view of one WBS: who got how many tasks, and | _work_access(action=view, pm_tabs=department_work); login |  |  |
| POST | `/api/v1/pm-work/milestones/{milestone_id}/files` | `upload_milestone_evidence` |  | _work_access(action=edit, pm_tabs=department_work); login | list, str | list |
| GET | `/api/v1/pm-work/milestones/{milestone_id}/messages` | `list_messages` |  | _work_access(action=view, pm_tabs=my_tasks\|department_work); login |  | list |
| POST | `/api/v1/pm-work/milestones/{milestone_id}/messages` | `post_message` | Send a message (and/or drawings, files) to the WBS team. Tag | _work_access(action=edit, pm_tabs=my_tasks\|department_work); login | Union, str | PmMessageResponse |
| POST | `/api/v1/pm-work/milestones/{milestone_id}/my-tasks` | `create_own_task` | A team member adds a task for themselves — the lead sees it like any | _work_access(action=edit, pm_tabs=my_tasks); login | PmSelfTaskCreate | PmProjectTaskResponse |
| POST | `/api/v1/pm-work/milestones/{milestone_id}/submit` | `submit_milestone` |  | _work_access(action=edit, pm_tabs=department_work); login | PmMilestoneSubmitPayload | PmProjectMilestoneResponse |
| POST | `/api/v1/pm-work/milestones/{milestone_id}/tasks` | `create_task` |  | _work_access(action=edit, pm_tabs=department_work); login | PmTaskCreate | PmProjectTaskResponse |
| PUT | `/api/v1/pm-work/milestones/{milestone_id}/team` | `update_team` | The lead (or a department head) sets who assists on the WBS. | _work_access(action=edit, pm_tabs=department_work); login | PmMilestoneTeamPayload | PmProjectMilestoneResponse |
| GET | `/api/v1/pm-work/my-tasks` | `my_tasks` |  | _work_access(action=view, pm_tabs=my_tasks); login |  | list |
| DELETE | `/api/v1/pm-work/subtasks/{subtask_id}` | `delete_subtask` |  | _work_access(action=edit, pm_tabs=my_tasks); login |  |  |
| PATCH | `/api/v1/pm-work/subtasks/{subtask_id}` | `update_subtask` |  | _work_access(action=edit, pm_tabs=my_tasks); login | PmSubtaskUpdate | PmSubtaskResponse |
| DELETE | `/api/v1/pm-work/tasks/{task_id}` | `delete_task` |  | _work_access(action=edit, pm_tabs=department_work); login |  |  |
| GET | `/api/v1/pm-work/tasks/{task_id}` | `task_detail` |  | _work_access(action=view, pm_tabs=my_tasks\|department_work); login |  | PmTaskDetailResponse |
| PATCH | `/api/v1/pm-work/tasks/{task_id}` | `update_task` |  | _work_access(action=edit, pm_tabs=department_work); login | PmTaskUpdatePayload | PmProjectTaskResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/block` | `block_task` |  | _work_access(action=edit, pm_tabs=my_tasks); login | PmTaskReasonPayload | PmTaskDetailResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/cancel` | `cancel_task` |  | _work_access(action=edit, pm_tabs=department_work); login | PmTaskReasonPayload | PmProjectTaskResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/comments` | `comment_task` |  | _work_access(action=edit, pm_tabs=my_tasks\|department_work); login | PmTaskCommentPayload | PmTaskDetailResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/complete` | `complete_task` |  | _work_access(action=edit, pm_tabs=my_tasks); login | Union | PmTaskDetailResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/files` | `upload_task_files` |  | _work_access(action=edit, pm_tabs=my_tasks\|department_work); login | list, str | PmTaskDetailResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/reopen` | `reopen_task` |  | _work_access(action=edit, pm_tabs=department_work); login | PmTaskReasonPayload | PmProjectTaskResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/start` | `start_task` |  | _work_access(action=edit, pm_tabs=my_tasks); login |  | PmTaskDetailResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/subtasks` | `create_subtask` |  | _work_access(action=edit, pm_tabs=my_tasks); login | PmSubtaskCreate | PmSubtaskResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/time` | `log_time` | The assignee records hours spent on a day — actual effort against the estimate. | _work_access(action=edit, pm_tabs=my_tasks); login | PmTimeLogCreate | PmTaskDetailResponse |
| POST | `/api/v1/pm-work/tasks/{task_id}/unblock` | `unblock_task` |  | _work_access(action=edit, pm_tabs=my_tasks\|department_work); login |  | PmTaskDetailResponse |
| DELETE | `/api/v1/pm-work/time/{log_id}` | `delete_time` |  | _work_access(action=edit, pm_tabs=my_tasks); login |  | PmTaskDetailResponse |
| GET | `/api/v1/projects` | `list_projects` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=all_projects) |  | list |
| POST | `/api/v1/projects` | `create_project` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=all_projects) | PmProjectCreate | PmProjectResponse |
| GET | `/api/v1/projects/board` | `department_board` | Projects × departments grid: each cell lists that department's | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=department_board) |  |  |
| GET | `/api/v1/projects/budget-options` | `budget_options` | Finance budgets a project can link to: Open / In progress, not held by another project. | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=all_projects) |  |  |
| GET | `/api/v1/projects/dashboard` | `projects_dashboard` | Management view: health of every live project, overdue WBS elements by | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=dashboard) |  |  |
| GET | `/api/v1/projects/lookups/departments` | `lookup_departments` | Departments a WBS can be given to, with their heads (who keep | require_app_access(app_name=projects); login |  |  |
| GET | `/api/v1/projects/lookups/departments/{department_id}/people` | `lookup_department_people` | People in a department — offered first when picking a WBS's | require_app_access(app_name=projects); login |  |  |
| GET | `/api/v1/projects/meta` | `get_project_meta` |  | require_app_access(app_name=projects); login |  |  |
| GET | `/api/v1/projects/units/lookup` | `lookup_units` | Picker rows for the departments (not data-scoped: it only says that a project / unit exis… | require_any_app_access(app_names=projects\|design\|electrical\|hydraulic\|p2p\|purchase\|store\|production\|quality); login |  | list |
| POST | `/api/v1/projects/with-machine` | `create_project_with_machine` | 'Add New Project': registers the machine AND the Project Management | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=all_projects) | PmProjectWithMachineCreate | PmProjectResponse |
| DELETE | `/api/v1/projects/{project_id}` | `delete_project` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=all_projects) |  |  |
| GET | `/api/v1/projects/{project_id}` | `get_project` |  | require_app_access(app_name=projects); login; _workspace_reader |  | PmProjectResponse |
| PATCH | `/api/v1/projects/{project_id}` | `update_project` |  | require_app_access(app_name=projects); login; require_tab_action(module=projects, subtab=overview, action=edit) | PmProjectUpdate | PmProjectResponse |
| GET | `/api/v1/projects/{project_id}/audit` | `get_project_audit` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=project_history) |  |  |
| GET | `/api/v1/projects/{project_id}/breakdown` | `project_breakdown` | Project → WBS elements → people → tasks → sub-tasks, files, comments, | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) |  |  |
| GET | `/api/v1/projects/{project_id}/budget` | `project_budget_spend` | The linked Finance budget: budget, committed (open POs), actual (posted vouchers), availa… | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=overview) |  |  |
| GET | `/api/v1/projects/{project_id}/closure` | `project_closure` | Closure checklist: what still stands between this project and Closed. | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=overview) |  | PmClosureResponse |
| GET | `/api/v1/projects/{project_id}/communications` | `project_communications` | Every department's discussion and every file they sent, newest first. | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) |  | list |
| GET | `/api/v1/projects/{project_id}/documents` | `list_documents` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=documents) |  | list |
| POST | `/api/v1/projects/{project_id}/documents` | `upload_documents` |  | require_app_access(app_name=projects); login; require_tab_action(module=projects, subtab=documents, action=create) | Union, list, str | list |
| DELETE | `/api/v1/projects/{project_id}/documents/{document_id}` | `delete_document` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=documents) |  |  |
| GET | `/api/v1/projects/{project_id}/documents/{document_id}/content` | `get_document_content` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=documents) |  |  |
| GET | `/api/v1/projects/{project_id}/milestones` | `list_milestones` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) |  | list |
| POST | `/api/v1/projects/{project_id}/milestones` | `create_milestone` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) | PmMilestoneCreate | PmProjectMilestoneResponse |
| DELETE | `/api/v1/projects/{project_id}/milestones/{milestone_id}` | `delete_milestone` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) |  |  |
| PATCH | `/api/v1/projects/{project_id}/milestones/{milestone_id}` | `update_milestone` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) | PmMilestoneUpdate | PmProjectMilestoneResponse |
| POST | `/api/v1/projects/{project_id}/milestones/{milestone_id}/accept` | `accept_milestone` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) | PmMilestoneAcceptPayload | PmProjectMilestoneResponse |
| POST | `/api/v1/projects/{project_id}/milestones/{milestone_id}/cancel` | `cancel_milestone` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) | PmReasonPayload | PmProjectMilestoneResponse |
| POST | `/api/v1/projects/{project_id}/milestones/{milestone_id}/move` | `move_milestone` | Swap a step with its neighbour in the chain. Only steps nobody has | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) | PmMilestoneMovePayload | list |
| POST | `/api/v1/projects/{project_id}/milestones/{milestone_id}/reject` | `reject_milestone` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) | PmReasonPayload | PmProjectMilestoneResponse |
| GET | `/api/v1/projects/{project_id}/project-tasks` | `list_tasks` |  | require_feature_action(module=projects, tab=overview, feature=milestones, action=view); login |  | list |
| POST | `/api/v1/projects/{project_id}/project-tasks` | `create_task` |  | require_feature_action(module=projects, tab=overview, feature=milestones, action=create); login | DeptTaskCreate | DeptTaskOut |
| DELETE | `/api/v1/projects/{project_id}/project-tasks/{task_id}` | `delete_task` | The project manager removes a milestone outright — with its sub-tasks, | require_feature_action(module=projects, tab=overview, feature=milestones, action=delete); login |  |  |
| PATCH | `/api/v1/projects/{project_id}/project-tasks/{task_id}` | `edit_task` |  | require_feature_action(module=projects, tab=overview, feature=milestones, action=edit); login | DeptTaskEdit | DeptTaskOut |
| GET | `/api/v1/projects/{project_id}/purchases` | `project_purchases` | Requisitions charged to this project with their purchase orders and goods receipts, newes… | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=project_history); require_feature_action(module=projects, ta… |  |  |
| POST | `/api/v1/projects/{project_id}/stage` | `move_project_stage` | Moves the project's lifecycle stage (Planned to Delivered / Closed, or Cancelled). Forwar… | require_app_access(app_name=projects); login; require_tab_action(module=projects, subtab=overview, action=edit) | PmStagePayload | PmProjectResponse |
| GET | `/api/v1/projects/{project_id}/store-issues` | `project_store_issues` | Material issued from Store to this project, newest first. | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=project_history); require_feature_action(module=projects, ta… |  |  |
| GET | `/api/v1/projects/{project_id}/task-history` | `project_task_history` | Every task of this project: open ones first by due date, then finished ones. | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=project_history); require_feature_action(module=projects, ta… |  |  |
| GET | `/api/v1/projects/{project_id}/tasks` | `list_project_tasks` |  | require_app_access(app_name=projects); login; require_tab_access(module=projects, subtab=milestones) |  | list |
| POST | `/api/v1/projects/{project_id}/transition` | `transition_project` | Moves the project through its lifecycle — one endpoint, one rule | require_app_access(app_name=projects); login; require_tab_action(module=projects, subtab=overview, action=edit) | PmProjectTransitionPayload | PmProjectResponse |
| GET | `/api/v1/projects/{project_id}/units` | `project_units` | The 360 table of one project, same data scope as the project itself. | require_tab_access(module=projects, subtab=all_projects); login |  | ProjectUnitsResponse |
