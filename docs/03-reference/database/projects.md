# Database dictionary: projects

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


9 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `pm_milestone_messages`

Model: `PmMilestoneMessage`. Team chat on a WBS — the lead, assistants, department heads,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `milestone_id` | INTEGER | NN |  | pm_project_milestones.id |
| `user_id` | INTEGER |  |  | users.id |
| `body` | TEXT |  |  |  |
| `mention_user_ids` | JSON |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_pm_milestone_messages_milestone_id` (milestone_id)

## `pm_project_documents`

Model: `PmProjectDocument`. A file uploaded against a Project Management module project, stored in

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER | NN |  | pm_projects.id |
| `milestone_id` | INTEGER |  |  | pm_project_milestones.id |
| `task_id` | INTEGER |  |  | pm_project_tasks.id |
| `subtask_id` | INTEGER |  |  | pm_task_subtasks.id |
| `message_id` | INTEGER |  |  | pm_milestone_messages.id |
| `doc_type` | VARCHAR(30) | NN |  |  |
| `title` | VARCHAR(255) | NN |  |  |
| `version` | VARCHAR(20) |  |  |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `file_path` | VARCHAR(1000) | NN |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `file_size` | INTEGER |  |  |  |
| `mime_type` | VARCHAR(255) |  |  |  |
| `description` | TEXT |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `uploaded_by_name` | VARCHAR(150) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_pm_project_documents_message_id` (message_id); `ix_pm_project_documents_milestone_id` (milestone_id); `ix_pm_project_documents_project_id` (project_id); `ix_pm_project_documents_subtask_id` (subtask_id); `ix_pm_project_documents_task_id` (task_id)

## `pm_project_elements`

Model: `PmProjectElement`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER | NN |  | pm_projects.id |
| `element_no` | VARCHAR(40) | NN |  |  |
| `kind` | VARCHAR(10) | NN |  |  |
| `label` | VARCHAR(255) | NN |  |  |
| `sales_order_line_id` | INTEGER | NN |  | sales_order_lines.id |
| `sales_schedule_id` | INTEGER |  |  | sales_order_schedules.id |
| `quantity` | NUMERIC(18, 4) | NN | 1 |  |
| `contractual_date` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | planned |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_pm_project_elements_element_no` (element_no); `ix_pm_project_elements_project_id` (project_id); `ix_pm_project_elements_sales_order_line_id` (sales_order_line_id); `ix_pm_project_elements_sales_schedule_id` (sales_schedule_id); `ix_pm_project_elements_status` (status)

## `pm_project_milestones`

Model: `PmProjectMilestone`. A commitment one department owes the project by a date. Table

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER | NN |  | pm_projects.id |
| `department_id` | INTEGER |  |  | departments.id |
| `sequence` | INTEGER | NN | 0 |  |
| `lead_user_id` | INTEGER |  |  | users.id |
| `assistant_user_ids` | JSON |  | fn |  |
| `title` | VARCHAR(255) | NN |  |  |
| `deliverable` | TEXT |  |  |  |
| `depends_on_milestone_id` | INTEGER |  |  | pm_project_milestones.id |
| `start_rule` | VARCHAR(20) | NN | after_previous |  |
| `target_date` | DATE | NN |  |  |
| `original_target_date` | DATE |  |  |  |
| `actual_date` | DATE |  |  |  |
| `status` | VARCHAR(20) | NN | not_started |  |
| `submitted_by_id` | INTEGER |  |  | users.id |
| `submitted_at` | DATETIME |  |  |  |
| `submission_note` | TEXT |  |  |  |
| `achieved_by_id` | INTEGER |  |  | users.id |
| `achieved_at` | DATETIME |  |  |  |
| `return_reason` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_pm_project_milestones_department_id` (department_id); `ix_pm_project_milestones_lead_user_id` (lead_user_id); `ix_pm_project_milestones_project_id` (project_id)

## `pm_project_tasks`

Model: `PmProjectTask`. One piece of work under a WBS, created by the department head

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_id` | INTEGER | NN |  | pm_projects.id |
| `milestone_id` | INTEGER |  |  | pm_project_milestones.id |
| `department_id` | INTEGER |  |  | departments.id |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `assignee_id` | INTEGER |  |  | users.id |
| `co_owner_ids` | JSON |  |  |  |
| `status` | VARCHAR(20) | NN | todo |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `due_date` | DATE |  |  |  |
| `start_date` | DATE |  |  |  |
| `color` | VARCHAR(9) |  |  |  |
| `icon` | VARCHAR(20) |  |  |  |
| `estimated_hours` | FLOAT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `started_at` | DATETIME |  |  |  |
| `completed_at` | DATETIME |  |  |  |
| `blocker_reason` | TEXT |  |  |  |
| `reopen_reason` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_pm_project_tasks_assignee_id` (assignee_id); `ix_pm_project_tasks_department_id` (department_id); `ix_pm_project_tasks_milestone_id` (milestone_id); `ix_pm_project_tasks_project_id` (project_id)

## `pm_projects`

Model: `PmProject`. One customer order (e.g. PEW-39) tracked from creation to handover and

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `project_code` | VARCHAR(50) | NN U |  |  |
| `name` | VARCHAR(255) | NN |  |  |
| `client_name` | VARCHAR(255) |  |  |  |
| `customer_po_ref` | VARCHAR(100) |  |  |  |
| `sales_order_ref` | VARCHAR(100) |  |  |  |
| `description` | TEXT |  |  |  |
| `project_manager_id` | INTEGER |  |  | users.id |
| `start_date` | DATE |  |  |  |
| `target_handover_date` | DATE |  |  |  |
| `status` | VARCHAR(30) | NN | planning |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `released_by_id` | INTEGER |  |  | users.id |
| `released_at` | DATETIME |  |  |  |
| `hold_reason` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `closure_date` | DATE |  |  |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closure_note` | TEXT |  |  |  |
| `technically_completed_on` | DATE |  |  |  |
| `documents_archived_at` | DATETIME |  |  |  |
| `documents_archived_by_id` | INTEGER |  |  | users.id |
| `lessons_learned` | TEXT |  |  |  |
| `internal_order_id` | INTEGER | U |  | internal_orders.id |
| `sales_order_id` | INTEGER | U |  | sales_orders.id |
| `customer_id` | INTEGER |  |  | crm_organizations.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `lifecycle_stage` | VARCHAR(30) | NN | planned |  |
| `source_kind` | VARCHAR(20) |  |  |  |
| `source_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_pm_projects_customer_id` (customer_id); `ix_pm_projects_project_code` (project_code) unique; `ix_pm_projects_source` (source_kind, source_id)

## `pm_task_subtasks`

Model: `PmTaskSubtask`. A smaller step the assignee splits their own task into. Table

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `task_id` | INTEGER | NN |  | pm_project_tasks.id |
| `parent_id` | INTEGER |  |  | pm_task_subtasks.id |
| `title` | VARCHAR(255) | NN |  |  |
| `description` | TEXT |  |  |  |
| `assignee_id` | INTEGER |  |  | users.id |
| `collaborator_ids` | JSON |  |  |  |
| `start_date` | DATE |  |  |  |
| `due_date` | DATE |  |  |  |
| `priority` | VARCHAR(20) | NN | standard |  |
| `status` | VARCHAR(20) | NN | todo |  |
| `labels` | JSON |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `completed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_pm_task_subtasks_assignee_id` (assignee_id); `ix_pm_task_subtasks_parent_id` (parent_id); `ix_pm_task_subtasks_task_id` (task_id)

## `pm_task_time_logs`

Model: `PmTaskTimeLog`. Hours the assignee spent on a task on one day. Table

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `task_id` | INTEGER | NN |  | pm_project_tasks.id |
| `user_id` | INTEGER | NN |  | users.id |
| `work_date` | DATE | NN |  |  |
| `hours` | FLOAT | NN |  |  |
| `note` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_pm_task_time_logs_task_id` (task_id); `ix_pm_task_time_logs_user_id` (user_id)

## `pm_task_updates`

Model: `PmTaskUpdate`. Task comments (kind="comment") and every status change (kind="status")

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `task_id` | INTEGER | NN |  | pm_project_tasks.id |
| `subtask_id` | INTEGER |  |  | pm_task_subtasks.id |
| `user_id` | INTEGER |  |  | users.id |
| `kind` | VARCHAR(20) | NN | comment |  |
| `from_status` | VARCHAR(20) |  |  |  |
| `to_status` | VARCHAR(20) |  |  |  |
| `comment` | TEXT |  |  |  |
| `mention_user_ids` | JSON |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_pm_task_updates_subtask_id` (subtask_id); `ix_pm_task_updates_task_id` (task_id)

