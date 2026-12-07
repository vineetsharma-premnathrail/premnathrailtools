---
doc_id: ERP-MOD-SEC-007
title: Security - Approval engine and workflows
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, workflow editors, approvers, developers, auditors
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/hr/routes/leave.py, backend/app/modules/hr/routes/settings.py, backend/app/modules/hr/settings.py, backend/app/modules/hr/services/leave.py, backend/app/core/settings_framework.py, frontend/src/components/hr/SandwichScenarioTester.tsx, frontend/src/components/shared/ModuleSettingsPage.tsx, backend/app/modules/organization/services/approval_engine.py, backend/app/modules/organization/routes/workflows.py, backend/app/modules/organization/models/approval.py, backend/app/modules/organization/services/approval_mail.py, backend/app/core/events/organization.py, backend/app/core/events/security_alerts.py, backend/app/core/events/direct_hr_org.py, backend/app/modules/p2p/approvals.py, backend/app/core/features/organization.py, backend/app/core/permission_registry.py, backend/app/core/jobs.py, backend/app/main.py, backend/app/modules/main/routes/auth.py, frontend/src/app/dashboard/organization/workflows/page.tsx, frontend/src/app/dashboard/organization/workflows/[key]/page.tsx, frontend/src/app/dashboard/approvals/page.tsx, frontend/src/app/dashboard/organization/approvals/page.tsx, frontend/src/components/shared/ApprovalPanel.tsx, frontend/src/components/shared/ApprovalStages.tsx, frontend/src/components/shared/ReassignApproverForm.tsx, frontend/src/components/organization/ApprovesInPanel.tsx, frontend/src/lib/api.ts
---

# Security - Approval engine and workflows

This document describes the central approval engine: how a module declares a document type that needs approval, how an administrator configures who approves it, how a submitted document moves through stages, and how the engine records and enforces the decision. Approval emails with Approve and Reject links and delegations are in [approval-email-and-delegation.md](approval-email-and-delegation.md). The segregation-of-duties ruleset and access reviews are in [segregation-of-duties-and-access-reviews.md](segregation-of-duties-and-access-reviews.md). Roles and the permission matrix are in [role-model-and-permissions.md](role-model-and-permissions.md). The audit trail itself is in [audit-trail.md](audit-trail.md).

The list of document types that go through the engine, with their default stages, is generated and is not repeated here: [approval types](../../03-reference/approval-types.md). Other generated references: [Organization API](../../03-reference/api/organization.md), [Organization tables](../../03-reference/database/organization.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

Every module that needs a sign-off (purchase requisition, journal voucher, leave, quotation, drawing release and so on) does not keep its own approver logic. It registers a transaction type once, calls `submit()` when the record is submitted and receives the final outcome through a callback (`backend/app/modules/organization/services/approval_engine.py:1`). The engine decides who approves, in which order, notifies them, enforces the four-eyes rule and the Approve permission, and records every step.

The engine flushes but never commits. The calling route commits, so the module's own status change and the approval land in one transaction (`backend/app/modules/organization/services/approval_engine.py:21`).

## 2. Data model

The definition and the live approvals are held in these tables (`backend/app/modules/organization/models/approval.py:60`, `:83`, `:105`, `:136`). A fifth table, `approval_delegations`, is described in [approval-email-and-delegation.md](approval-email-and-delegation.md).

| Table | Purpose | Notable fields | Source |
|---|---|---|---|
| `approval_workflows` | One row per document type (`key` is unique, 80 characters) | `is_active`, `allow_self_approval`, `distinct_approvers`, `require_permission`, `updated_by_id` | `backend/app/modules/organization/models/approval.py:60` |
| `approval_workflow_stages` | Ordered stages of a workflow | `sequence`, `name` (120), `approver_rule`, `rule_config` (JSON), `approval_mode` (`any` or `all`), `conditions` (JSON list), `skip_if_no_approver`, `escalate_after_hours`, `escalation_rule`, `escalation_config` | `backend/app/modules/organization/models/approval.py:83` |
| `approval_requests` | One submission of one record | `workflow_key`, `module_key`, `entity_type`, `entity_id`, `title` (300), `reference`, `amount`, `context` (JSON copy of the values the conditions test), `requester_id`, `branch_id`, `status`, `current_sequence`, `revision`, `return_reason` (code chosen when the approver returned the request, up to 30 characters, empty otherwise), `submitted_at`, `completed_at` | `backend/app/modules/organization/models/approval.py:105`, `:126` |
| `approval_request_steps` | One approver slot of one stage | `approver_id` (who the rule resolved to), `decided_by_id` (who acted), `status`, `via`, `activated_at`, `due_at`, `escalated_at`, `escalated_to_ids`, `comment` | `backend/app/modules/organization/models/approval.py:136` |

Request statuses are `pending`, `approved`, `rejected`, `returned`, `cancelled`. Step statuses are `waiting`, `pending`, `approved`, `rejected`, `returned`, `skipped`, `cancelled` (`backend/app/modules/organization/models/approval.py:56`, `:57`).

A resubmission after Return or Reject is a new request with `revision` plus one. The earlier request stays as history (`backend/app/modules/organization/models/approval.py:121`, `backend/app/modules/organization/services/approval_engine.py:849`). When the approver who returned it chose "Back to me only", the resubmission keeps the earlier approvals instead of starting again (section 6.1).

The model column default of `approval_workflows.is_active` is true (`backend/app/modules/organization/models/approval.py:67`), but the engine creates a row with `is_active` set from `WORKFLOWS_ON_BY_DEFAULT`, which is false (section 4).

## 3. Registering a document type

A module calls `register_transaction(TransactionType(...))` at import time. The registration is refused at start-up with a `RuntimeError` when the tab is not in the permission registry ("Approval type {key}: {module}:{tab} is not a registered tab") or when the named feature is not declared (`backend/app/modules/organization/services/approval_engine.py:139`).

| Field | Meaning | Source |
|---|---|---|
| `key` | Stable id such as `hr.leave`. Workflows, delegations and requests refer to it | `backend/app/modules/organization/services/approval_engine.py:72` |
| `module_key`, `subtab_key` | The permission tab that owns the approval. The Approve and Reject permission of that tab (or of `feature_key`) decides who may decide | `backend/app/modules/organization/services/approval_engine.py:73`, `:104` |
| `label`, `description`, `entity_type`, `url` | Shown in screens; `entity_type` ties a request to the module's record; `url` is the page template with a signed record link | `backend/app/modules/organization/services/approval_engine.py:75`, `:1473` |
| `context_fields` | The values a stage condition may test: `{name: {label, type, choices}}`. Types are `number`, `text`, `bool`, `choice`, `user`. An `amount` field (label "Amount (₹)", type `number`) is always added | `backend/app/modules/organization/services/approval_engine.py:79`, `:145` |
| `default_stages` | The stages a new workflow starts with, and the stages "Reset to default" restores | `backend/app/modules/organization/services/approval_engine.py:81` |
| `on_decided(db, request, outcome, actor)` | Completion hook. Outcome is `approved`, `rejected`, `returned` or `cancelled` | `backend/app/modules/organization/services/approval_engine.py:82`, `:793` |
| `on_stage_passed(db, request, sequence, actor)` | Called when a stage is fully approved and the request moves to the next stage (not on the final stage) | `backend/app/modules/organization/services/approval_engine.py:89`, `:1076` |
| `validate_decision(db, request, step, user, decision)` | Module rule checked before every decision; raises `HTTPException` to refuse (for example a module's own separation of duties) | `backend/app/modules/organization/services/approval_engine.py:85`, `:1032` |
| `allow_self_approval`, `distinct_approvers`, `require_permission` | Defaults copied into the workflow row when it is first created | `backend/app/modules/organization/services/approval_engine.py:90`, `:366` |
| `comment_required_on_approve` | Approving, not only rejecting, needs a comment | `backend/app/modules/organization/services/approval_engine.py:94`, `:1034` |
| `allow_all_skipped` | When every applicable stage is skipped for want of an approver, the document may still pass. True only for "approval if anyone is configured" types | `backend/app/modules/organization/services/approval_engine.py:99`, `:861` |
| `return_reasons` | Optional reasons an approver must pick when returning a document: `{code: (label, help text)}`. Only the purchase order type declares them (`po_mistake`, `pr_mistake`). The chosen code is stored on `approval_requests.return_reason` | `backend/app/modules/organization/services/approval_engine.py:108`, `backend/app/modules/p2p/approvals.py:468` |
| `still_returned(db, entity_id)` | Optional: whether a returned document still waits for its requester (not cancelled or deleted since). Read by `returned_to_me` (section 14). Declared by the requisition and purchase order types | `backend/app/modules/organization/services/approval_engine.py:111`, `backend/app/modules/p2p/approvals.py:452`, `:470` |
| `feature_key` | A feature of the tab that owns the approval. When set, the decision permission is the feature's approve or reject, which inherits the tab's until a role is customised | `backend/app/modules/organization/services/approval_engine.py:104`, `:131` |

A context field may carry `choices_from` instead of fixed `choices`. The only registered source is `departments`: every Department as (id, name), with the plant name added when a name is used at more than one plant (`backend/app/modules/organization/services/approval_engine.py:174`, `:205`, `:221`). A choice list is shown to the administrator in words: a module's own `choice_labels`, otherwise each code humanized (`backend/app/modules/organization/services/approval_engine.py:148`).

## 4. Workflow definitions

### 4.1 Default behaviour: approval is off

`WORKFLOWS_ON_BY_DEFAULT = False`. A workflow row is created from the type's defaults the first time the type is opened in the editor or a document of that type is submitted, and it starts inactive. The comment in code records the owner's decision of 2026-11-07: every approval is off until an administrator switches it on in Organization › Approval workflows or uses "Reset to default" (`backend/app/modules/organization/services/approval_engine.py:49`, `:52`, `:366`).

When the workflow is inactive, or when it is active but no stage's conditions hold, `submit()` builds no steps and the request is approved at once: `_finish(..., "approved", ...)` runs, so the module's `on_decided` hook fires with `approved` (`backend/app/modules/organization/services/approval_engine.py:856`, `:883`). "Reset to default" also writes `is_active = False` (`backend/app/modules/organization/services/approval_engine.py:407`).

The row is created inside a savepoint, so two first-ever requests at the same moment do not fail: the loser reads the winner's row (`backend/app/modules/organization/services/approval_engine.py:372`).

### 4.2 Workflow-level switches

| Switch (label in the editor) | Field | Meaning | Source |
|---|---|---|---|
| "Approval required" | `is_active` | Off means documents are approved as soon as they are submitted | `frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:481` |
| "Requester may approve own document" | `allow_self_approval` | Off means the person who raised it can never approve it. Recommended off | `frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:482` |
| "Different person per stage" | `distinct_approvers` | One person can approve only one stage of the same document | `frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:483` |
| "Approver also needs the Approve permission" | `require_permission` | The approver must also hold Approve on the tab. Off means being the stage's approver is enough | `frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:484` |

These four switches are changed only by an administrator (section 12).

### 4.3 Stage fields

Each stage has the following fields, validated by `_validate_stage_def` at registration and at every save (`backend/app/modules/organization/services/approval_engine.py:224`).

| Field | Rule | Validation message | Source |
|---|---|---|---|
| `name` | Required, trimmed | "Every stage needs a name, e.g. 'Department head'." | `backend/app/modules/organization/services/approval_engine.py:231` |
| `approver_rule` | One of the approver rules in 4.4 | "Stage '{name}': pick who approves — one of: {rules}." | `backend/app/modules/organization/services/approval_engine.py:234` |
| `rule_config` | Required content depends on the rule (4.4) | see 4.4 | `backend/app/modules/organization/services/approval_engine.py:236` |
| `approval_mode` | `any` (one of them approves) or `all` (every one must approve) | "Stage '{name}': mode must be 'any' (one of them) or 'all' (every one)." | `backend/app/modules/organization/services/approval_engine.py:252` |
| `conditions` | List of `{field, op, value}`; all must hold; empty means always | see 4.6 | `backend/app/modules/organization/services/approval_engine.py:254` |
| `skip_if_no_approver` | When nobody resolves, skip the stage instead of refusing the submission | none | `backend/app/modules/organization/models/approval.py:97` |
| `escalate_after_hours` | Integer 1 to 1440, or empty for none | "Stage '{name}': escalate after must be 1–1440 hours, or empty for no escalation." | `backend/app/modules/organization/services/approval_engine.py:263` |
| `escalation_rule` | One of the escalation rules in 4.7; required when hours are set | "Stage '{name}': pick who the request escalates to." | `backend/app/modules/organization/services/approval_engine.py:265` |
| `escalation_config` | `user_ids` required for `specific_users` | "Stage '{name}': pick the users it escalates to." | `backend/app/modules/organization/services/approval_engine.py:267` |

When hours are empty the saved stage carries no escalation rule or config (`backend/app/modules/organization/services/approval_engine.py:355`). Stage sequence is the position in the saved list, starting at 1 (`backend/app/modules/organization/services/approval_engine.py:352`). Saving a workflow replaces the whole stage list.

### 4.4 Approver rules and how they resolve

The rules are in `APPROVER_RULES` (`backend/app/modules/organization/models/approval.py:25`). The rule keys `partner` and `director` and the user flags `is_partner` and `is_director` are unchanged; only the words shown to people changed (a Partner is now called a Director, and the former Director flag is now called Senior manager). Resolution is in `_resolve_rule` (`backend/app/modules/organization/services/approval_engine.py:489`). Only active users are ever returned for the rules that use `_active`.

| Rule key | Label in the editor | Resolves to | `rule_config` | If nobody resolves (message to the submitter) | Source |
|---|---|---|---|---|---|
| `reporting_manager` | Requester's reporting manager | The requester's `reporting_manager_id`, if active | none | "{who} has no reporting manager — set one in Organization › Users ({who} › User Details)." | `backend/app/modules/organization/services/approval_engine.py:490`, `:525` |
| `department_head` | Requester's department head | Head, secondary head and additional heads of the requester's department (department found through the membership service, else by department name, first match) | none | "{who} has no department — set it in Organization › Users." or "Department '{dept}' has no head at {who}'s plant — set one in Organization › Department." | `backend/app/modules/organization/services/approval_engine.py:440`, `:494`, `:527` |
| `plant_head` | Plant head (the record's plant, else the requester's) | The branch head of the document's plant, else the requester's branch | none | "The plant has no head — set one in Organization › Branches." | `backend/app/modules/organization/services/approval_engine.py:495`, `:532` |
| `partner` | Any company Director | Every active user with `is_partner` | none | "No active Director is set — add directors in Organization › Info › Directors." | `backend/app/modules/organization/services/approval_engine.py:500`, `:534` |
| `director` | Any Senior manager | Every active user with `is_director` | none | "No active user is marked Senior manager — set the Senior manager flag in Organization › Users." | `backend/app/modules/organization/services/approval_engine.py:500`, `:536` |
| `user_flag` | Users with an approval flag | Every active user whose boolean flag is set | `flag` (one of the flags in 4.5) | "No active user has the '{flag label}' flag — set it in Organization › Users." | `backend/app/modules/organization/services/approval_engine.py:500`, `:537` |
| `specific_users` | Specific users | The listed active users | `user_ids` | none specific (generic) | `backend/app/modules/organization/services/approval_engine.py:504` |
| `role` | Holders of a role | Active users holding the role | `role_id` | "Nobody active holds the approver role of this stage — assign it in Organization › Role & Permissions." | `backend/app/modules/organization/services/approval_engine.py:506`, `:540` |
| `permission` | Holders of a permission | Active non-admin users holding the permission (see below) | `permission` (`module:tab:action`) | "Nobody holds '{permission in words}' — grant it through a role in Organization › Role & Permissions." | `backend/app/modules/organization/services/approval_engine.py:512`, `:542` |
| `record_field` | Person named on the record | The user id(s) in the document's context field of type `user` | `field` | The module's own `missing` text for that field; else "{label} isn't set on this document — set it, then submit again."; else "The approver wasn't chosen on the record — pick the approver before submitting." | `backend/app/modules/organization/services/approval_engine.py:514`, `:544` |

For any other case the generic message is "No approver could be found — check this stage in Organization › Workflows." (`backend/app/modules/organization/services/approval_engine.py:554`).

Validation messages for `rule_config` at save: "Stage '{name}': pick at least one user." (`specific_users`), "Stage '{name}': pick the role whose holders approve." (`role`), "Stage '{name}': pick the permission whose holders approve." (`permission`), "Stage '{name}': pick which approval flag (e.g. Finance manager)." (`user_flag`), and for `record_field` "Stage '{name}': '{type label}' can name the approver only from: {person fields}." (`backend/app/modules/organization/services/approval_engine.py:236`, `:238`, `:240`, `:242`, `:244`).

**Holders of a permission.** `permission_holders` returns active users who are not portal admins and hold the permission deliberately (through a real role or an extra grant). When nobody holds it deliberately it falls back to everyone who holds it at all, for example through a migrated "Standard access" role (`backend/app/modules/organization/services/approval_engine.py:458`). Administrators are therefore never resolved as approvers through this rule.

**Optional `rule_config` keys on any rule.**

| Key | Effect | Source |
|---|---|---|
| `plus_permission` | One permission id or a list. Holders may also decide the stage ("also allowed"). They are not notified and do not become approver slots; they see the request in My Approvals and can act. If the main rule finds nobody, they become the approvers | `backend/app/modules/organization/services/approval_engine.py:475`, `:667` |
| `same_plant` | Keep only approvers whose branch is the document's plant (else the requester's). If nobody matches the plant, or plants are not filled in, everyone is kept rather than blocking the document | `backend/app/modules/organization/services/approval_engine.py:645`, `:650` |

The editor offers `plus_permission` as one picker ("Also allow holders of (optional)") and stores a single string; the engine also accepts a list (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:600`).

### 4.5 Approval flags

`user_flag` accepts these user flags (`backend/app/modules/organization/models/approval.py:38`): `is_department_head` (Department head), `is_project_head` (Project head), `is_plant_head` (Plant head), `is_purchase_head` (Purchase head), `is_director` (Senior manager), `is_partner` (Director), `is_design_manager` (Design manager), `is_rnd_manager` (R&D manager), `is_production_manager` (Production manager), `is_project_manager` (Project manager), `is_store_manager` (Store manager), `is_purchase_manager` (Purchase manager), `is_finance_manager` (Finance manager).

### 4.6 Conditions

A stage applies only when every condition holds (`_holds`). The operators are in `CONDITION_OPS` (`backend/app/modules/organization/models/approval.py:52`).

| Operator key | Shown as | Meaning | Source |
|---|---|---|---|
| `eq`, `ne` | `=`, `≠` | Case-insensitive text comparison; an empty value matches an empty or missing field | `backend/app/modules/organization/services/approval_engine.py:565` |
| `gt`, `gte`, `lt`, `lte` | `>`, `≥`, `<`, `≤` | Numeric. A missing value makes the condition false | `backend/app/modules/organization/services/approval_engine.py:574` |
| `in`, `not_in` | is one of, is not one of | Comma-separated text or a list | `backend/app/modules/organization/services/approval_engine.py:569` |
| `true`, `false` | is yes, is no | Boolean | `backend/app/modules/organization/services/approval_engine.py:561` |

A condition that raises `TypeError` or `ValueError` while evaluating counts as not holding, so its stage silently does not apply (`backend/app/modules/organization/services/approval_engine.py:580`). To prevent this, `_validate_condition` refuses at save time a condition that could never be evaluated:

| Case | Message | Source |
|---|---|---|
| Unknown field | "Stage '{name}': a condition uses '{field}', which {type label} doesn't have — remove that condition and pick the field again." | `backend/app/modules/organization/services/approval_engine.py:256` |
| Unknown operator | "Stage '{name}': pick how a condition compares — one of: {operators}." | `backend/app/modules/organization/services/approval_engine.py:259` |
| Numeric operator on a non-number field | "Stage '{stage}', condition on {label}: '{op}' only works on numbers — use '=', '≠' or 'is one of'." | `backend/app/modules/organization/services/approval_engine.py:278` |
| Non-numeric comparison value | "…: enter a number to compare with (got '{value}')." | `backend/app/modules/organization/services/approval_engine.py:282` |
| `true` or `false` on a non-boolean field | "…: 'is yes / is no' only works on yes/no fields." | `backend/app/modules/organization/services/approval_engine.py:284` |
| Empty comparison value (not a list) | "…: enter the value to compare with." | `backend/app/modules/organization/services/approval_engine.py:290` |
| Value not among the field's choices | "…: '{values}' isn't a valid value — pick from {choices}." For a data-driven list: "…: '{values}' is not one of the current options (it may have been deleted) — pick again from {choices}." | `backend/app/modules/organization/services/approval_engine.py:298`, `:300` |

A stage saved before 2026-11-06 that tested the department name (field `department`) is converted on save to "Requester's department" (`department_id`) by matching names to Department rows; a name matching none or several departments is refused with the name so the administrator picks again (`backend/app/modules/organization/services/approval_engine.py:305`).

### 4.7 Escalation rules

| Key | Label | Targets | Source |
|---|---|---|---|
| `approver_manager` | The late approver's reporting manager | The approver's active reporting manager | `backend/app/modules/organization/models/approval.py:45`, `backend/app/modules/organization/services/approval_engine.py:2103` |
| `department_head` | Requester's department head | Department heads of the requester | `backend/app/modules/organization/services/approval_engine.py:2106` |
| `partner` | Any company Director | Every active Director (`is_partner`) | `backend/app/modules/organization/services/approval_engine.py:2108` |
| `director` | Any Senior manager | Every active Senior manager (`is_director`) | `backend/app/modules/organization/services/approval_engine.py:2108` |
| `specific_users` | Specific users | The listed active users | `backend/app/modules/organization/services/approval_engine.py:2110` |

## 5. Planning the stages of a document

`plan_stages` is used by submit, by Preview and by the setup check. For each stage of the workflow, in order (`backend/app/modules/organization/services/approval_engine.py:618`):

1. A stage whose conditions do not hold for the document's context is left out.
2. Two groups are resolved: the main approvers (the rule) and the "also allowed" holders (`plus_permission`).
3. `same_plant` narrows each group (4.4).
4. Four-eyes: when `allow_self_approval` is off, the requester and every user in `exclude_user_ids` (for example whoever prepared or owns the document) are removed from both groups.
5. When the workflow requires the Approve permission, approvers without it are dropped from a group that has someone who holds it. If nobody of the group holds it, the approvers are kept (an administrator can still reassign, and giving the role the permission unsticks it) and the plan carries a `warning` naming who lacks which permission.
6. If the main group is empty, the "also allowed" group becomes the approvers.
7. If nobody is left, the plan carries a `problem`. The problem text is the "only person who matches" four-eyes message when the only match was barred ("the only person who matches this stage is {names}, who can't approve their own document (four-eyes). Add another approver for this stage, or have someone else submit it."), otherwise the "nobody resolved" message of 4.4.

The warning text is "{names} is set as approver but doesn't hold Approve on {Module} › {Tab}[ › {Feature}]" (singular) or "…are set as approvers but don't hold Approve on…", followed by "; give the role that permission (Organization › Role & Permissions) or pick someone else." (`backend/app/modules/organization/services/approval_engine.py:609`). Up to three names are listed, then "and N more".

## 6. Submission

`submit(db, key, entity_id, requester, title, reference, amount, context, branch_id, notify, exclude_user_ids)` (`backend/app/modules/organization/services/approval_engine.py:822`):

1. Locks the type's workflow row (`SELECT ... FOR UPDATE`) so two simultaneous submits of the same document serialize.
2. Refuses when a `pending` request already exists for the same entity: HTTP 409 "{reference or title} is already waiting for approval — cancel that request first if you need to change it." (`backend/app/modules/organization/services/approval_engine.py:841`).
3. Copies the context (plus `amount`) into the request. `_excluded_user_ids` is stored in the context so `decide()` can stop the preparer from approving later.
4. Plans the stages when the workflow is active. Any stage with a problem that is not `skip_if_no_approver` raises HTTP 422 "Can't submit for approval — Stage '{name}': {problem}" (`backend/app/modules/organization/services/approval_engine.py:858`).
5. When stages applied but none has an approver and the type does not set `allow_all_skipped`, raises HTTP 422 "Can't submit for approval — nobody could be found to approve it, and a document is never approved without an approver. {reasons}". A document is never approved merely because every stage was skipped (`backend/app/modules/organization/services/approval_engine.py:861`).
6. Creates one step per approver per stage with status `waiting`. A stage with no approver (and `skip_if_no_approver`) gets one step with status `skipped` and the comment "Skipped — {problem}" (`backend/app/modules/organization/services/approval_engine.py:869`).
7. Writes an audit entry "{name} submitted {reference or title} for approval", with " - back to {name} only, the earlier approvals stand" added when approvals were carried over (6.1) (`backend/app/modules/organization/services/approval_engine.py:881`).
8. Activates the lowest `waiting` sequence, or approves at once when there is none. `notify=False` is used by callers that decide the first stage in the same request (a one-click authority decision) so the whole stage is not pinged first (`backend/app/modules/organization/services/approval_engine.py:887`).

Activation (`_activate`) sets `current_sequence`, flips that stage's `waiting` steps to `pending`, stamps `activated_at`, sets `due_at = now + escalate_after_hours` when configured, and notifies each approver and each delegate whose delegation is active today: bell and Teams, title "Approval needed: {title}", message "{reference or title} is waiting for your approval ({stage})." An approval email is queued for the same people (`backend/app/modules/organization/services/approval_engine.py:762`). Notification and mail failures are swallowed so they never block the approval (`backend/app/modules/organization/services/approval_engine.py:745`, `:757`).

### 6.1 Resubmission after a return ("Back to me only")

When the approver returns a document they choose where it goes after the fix: "Back to me only" (`returner`) or "All approvers again" (`all`, the default for any caller that does not ask) (`backend/app/modules/organization/services/approval_engine.py:1047`, `:1050`). The choice is stored in the returned request's context as `_resubmit_to`. On the next `submit()` for the same document, `_carry_over_returned` reads the latest earlier request (`backend/app/modules/organization/services/approval_engine.py:878`, `:896`):

- It applies only when that request is `returned` and its choice was `returner`. Otherwise every stage approves again (`backend/app/modules/organization/services/approval_engine.py:903`).
- Every earlier stage that still needs someone must have approved last time; if one never approved, the full round runs.
- The approvals of the stages before the returning stage are copied onto the new request, marked as approved in the earlier submission (comment "{comment or Approved} (approved in submission #{n})"); the other waiting steps of those stages become `skipped` with "Skipped - this stage was approved in submission #{n}" (`backend/app/modules/organization/services/approval_engine.py:918`, `:927`).
- The returning stage goes to the person who returned it (and, when they were a delegate or escalation holder, the named approver) only; the other approvers of that stage are skipped with "Skipped - returned by {name}, so it goes back to them", and the stage is pinned (section 9.4) (`backend/app/modules/organization/services/approval_engine.py:931`, `:937`).
- The type's `on_stage_passed` hook is called for the last carried stage (`backend/app/modules/organization/services/approval_engine.py:890`).

## 7. State machine

### 7.1 Request

| From | To | Trigger | Source |
|---|---|---|---|
| (none) | `pending` | `submit()` with at least one approver step | `backend/app/modules/organization/services/approval_engine.py:851` |
| (none) | `approved` | `submit()` when the workflow is off, or no stage applies, or every applicable stage is skipped on a type with `allow_all_skipped` | `backend/app/modules/organization/services/approval_engine.py:883` |
| `pending` | `pending` (next stage) | Last step of the current stage approved and a later stage is waiting | `backend/app/modules/organization/services/approval_engine.py:1071` |
| `pending` | `approved` | Last step of the last stage approved | `backend/app/modules/organization/services/approval_engine.py:1073` |
| `pending` | `rejected` | Any approver chooses Reject | `backend/app/modules/organization/services/approval_engine.py:1061` |
| `pending` | `returned` | Any approver chooses Return | `backend/app/modules/organization/services/approval_engine.py:1061` |
| `pending` | `cancelled` | `cancel()` by the requester, an administrator, a holder of the tab's Cancel, or the module with `force` | `backend/app/modules/organization/services/approval_engine.py:1097` |

A request in any state other than `pending` cannot be decided, cancelled or reassigned: the engine answers HTTP 409 "This request is already {status} — nothing left to decide. Reload the page." (decide), "This request is already {status} — it can't be cancelled." (cancel) or "This request is already {status} — there is nothing left to reassign. Reload the page." (reassign) (`backend/app/modules/organization/services/approval_engine.py:986`, `:1088`, `:1156`).

### 7.2 Step

| From | To | Trigger | Source |
|---|---|---|---|
| (none) | `waiting` | Created by `submit()` | `backend/app/modules/organization/services/approval_engine.py:874` |
| (none) | `skipped` | Stage had nobody and `skip_if_no_approver` is on | `backend/app/modules/organization/services/approval_engine.py:869` |
| `waiting` | `pending` | The stage becomes current | `backend/app/modules/organization/services/approval_engine.py:769` |
| `pending` | `approved` | The step's approver, a delegate, an escalation target or an "also allowed" holder approves | `backend/app/modules/organization/services/approval_engine.py:1052` |
| `pending` | `rejected` | The same people reject | `backend/app/modules/organization/services/approval_engine.py:1052` |
| `pending` | `returned` | The same people return | `backend/app/modules/organization/services/approval_engine.py:1052` |
| `pending` | `skipped` | Another approver of an `any` stage approved first | `backend/app/modules/organization/services/approval_engine.py:1066` |
| `waiting` or `pending` | `skipped` | The request finished as `approved` | `backend/app/modules/organization/services/approval_engine.py:791` |
| `waiting` or `pending` | `cancelled` | The request finished as rejected, returned or cancelled | `backend/app/modules/organization/services/approval_engine.py:791` |

In an `all` stage the request moves on only when every step of the stage is `approved` or `skipped` (`backend/app/modules/organization/services/approval_engine.py:1070`). The `via` of a decided step is `direct`, `delegation`, `escalation` or `authority` ("also allowed" holder before escalation) (`backend/app/modules/organization/services/approval_engine.py:706`, `:710`, `:719`).

## 8. Deciding

`decide(db, request_id, user, decision, comment, only_step_id, reason_code, resubmit_to)` (`backend/app/modules/organization/services/approval_engine.py:964`). `decision` is `approve`, `reject` or `return`; anything else gives HTTP 422 "Decision must be approve, reject or return.". The checks run in this order; the first failure stops the decision.

| # | Check | Result when it fails | Source |
|---|---|---|---|
| 1 | The request is re-read with a row lock (`FOR UPDATE`) so two approvers clicking together are serialized; the second sees the first one's decision | 409 (status) | `backend/app/modules/organization/services/approval_engine.py:941`, `:986` |
| 2 | `only_step_id` (approval email link): only that step may be decided | 409 "This step was already decided or moved on — nothing left for this link to decide. Open My Approvals in the portal to see what is waiting." | `backend/app/modules/organization/services/approval_engine.py:990` |
| 3 | The user is the step's approver, an escalation or "also allowed" holder, or the delegate of the approver | 403 "This request is waiting for {names} at stage '{stage}' — you're not an approver of it (nor their delegate)." plus, for an administrator, " Being an admin does not let you decide it. If the approver is away or has left, use 'Reassign approver' to hand this step to someone else." | `backend/app/modules/organization/services/approval_engine.py:995` |
| 4 | `distinct_approvers`: the user has not approved an earlier stage | 403 "You already approved an earlier stage of this request — each stage needs a different person." | `backend/app/modules/organization/services/approval_engine.py:1009` |
| 5 | Four-eyes (on approve only, and only when `allow_self_approval` is off): the user is not the requester and not an excluded preparer or owner | 403 "You can't approve your own request — someone else has to (four-eyes rule)." or "You prepared or own this document, so you can't approve it — someone else has to (four-eyes rule)." | `backend/app/modules/organization/services/approval_engine.py:1015` |
| 6 | `require_permission`: the user holds the tab's (or feature's) Approve, or Reject for reject and return when the tab has a Reject action | 403 "You're the approver, but you don't hold the '{action}' permission on {Module} › {Tab}[ › {Feature}]. Ask an admin to add it to your role (Organization › Role & Permissions)." | `backend/app/modules/organization/services/approval_engine.py:957`, `:1021` |
| 7 | The type's `validate_decision` hook | Whatever the module raises | `backend/app/modules/organization/services/approval_engine.py:1032` |
| 8 | A comment on approve when the type sets `comment_required_on_approve` | 422 "Write a comment with your approval — {type label} approvals need one (e.g. what you checked)." | `backend/app/modules/organization/services/approval_engine.py:1034` |
| 9 | Return only, for a type that declares `return_reasons`: one of its reason codes in `reason_code` | 422 "Pick why you are returning {reference or title}: '{code}' = {label}; …. Send one of these as reason_code (the Return dialog asks for it)." A `reason_code` is ignored for approve and reject, and for a type with no reasons | `backend/app/modules/organization/services/approval_engine.py:1038`, `:1045` |
| 10 | A comment on reject and return | 422 "Write a comment saying why you {decision} it — the requester needs it to fix the request." | `backend/app/modules/organization/services/approval_engine.py:1043` |
| 11 | Return only: `resubmit_to` is empty, `returner` or `all` | 422 "resubmit_to must be 'returner' (back to you only) or 'all' (every approval again)." | `backend/app/modules/organization/services/approval_engine.py:1048` |

Four-eyes is checked on approve only. The requester can reject or return their own request.

After the checks the step takes its status, `decided_by_id`, `decided_at`, `comment` and `via`, and an audit entry is written: "{name} approved|rejected|returned for changes {reference or title} at stage '{stage}'[ (on behalf of {approver})][: {comment}]", with action `approval_approved`, `approval_rejected` or `approval_returned` (`backend/app/modules/organization/services/approval_engine.py:1052`); when a return reason was given, " [{reason label}]" follows the stage name (`backend/app/modules/organization/services/approval_engine.py:1058`). Reject and return finish the request at once. Approve in an `any` stage skips the other pending steps of the stage, then advances or finishes as in 7.1.

`_finish` sets the request status and `completed_at`, clears `current_sequence`, settles the open steps (7.2), calls the type's `on_decided`, and when the actor is not the requester notifies the requester (`backend/app/modules/organization/services/approval_engine.py:785`):

- approved or rejected: title "{reference or title} {outcome}", message "Your {type label} {reference or title} was {outcome} by {actor name}.", notification type `approval_decided`, bell only (`backend/app/modules/organization/services/approval_engine.py:809`);
- returned: title "{reference or title} returned for changes", message "Your {type label} {reference or title} was returned for changes by {actor name}." followed by " Reason: {reason label}." and " Comment: {comment}" when present and " Open it, make the changes and submit it again.", notification type `approval_returned`, bell and Teams. The event is registered as a direct notification "Your request was returned for changes" (kind approval) whose default channels are bell, Teams and email (`backend/app/modules/organization/services/approval_engine.py:797`, `:803`, `backend/app/core/events/direct_hr_org.py:129`).

## 9. Cancelling, reassigning

### 9.1 Cancel

`cancel(db, request_id, user, reason, force)` is allowed when `force` is set (the module itself, after it authorised the deletion or cancellation of its record), or the user is the requester, an administrator, or holds the tab's Cancel permission. Otherwise HTTP 403 "Only the person who submitted it (or someone with the Cancel permission on this tab) can cancel this approval request." (`backend/app/modules/organization/services/approval_engine.py:1090`). The audit action is `approval_cancelled`. `cancel_for_entity` cancels the live request of a record, forced, when there is one (`backend/app/modules/organization/services/approval_engine.py:1102`).

### 9.2 Reassign one step (administrator only)

`reassign_step` hands one `waiting` or `pending` step to another person. The administrator never decides it. Each refusal has its own message (`backend/app/modules/organization/services/approval_engine.py:1143`).

| Rule | Status and message | Source |
|---|---|---|
| Actor must be a portal admin | 403 "Only a portal admin can reassign an approval step. Ask an admin, or ask the approver to set up a delegation in My Approvals." | `backend/app/modules/organization/services/approval_engine.py:1148` |
| A reason is required | 422 "Write why you are reassigning this approval (e.g. 'approver on leave till 20 Nov') — it goes on the approval trail." | `backend/app/modules/organization/services/approval_engine.py:1152` |
| The admin raised or prepared the document | 403 "You raised or prepared this document, so you can't choose who approves it. Ask another admin to reassign it." | `backend/app/modules/organization/services/approval_engine.py:1158` |
| Step already decided or moved | 409 "This step was already decided or moved on — reload the page to see who it waits for now." | `backend/app/modules/organization/services/approval_engine.py:1162` |
| Target is the admin | 422 "You can't reassign an approval to yourself — an admin hands it to someone else and never decides it. Pick another person." | `backend/app/modules/organization/services/approval_engine.py:1164` |
| Target inactive or unknown | 422 "That person is not an active portal user. Pick someone who can sign in." | `backend/app/modules/organization/services/approval_engine.py:1168` |
| Target already holds the step | 422 "{name} is already the approver of this step. Pick someone else." | `backend/app/modules/organization/services/approval_engine.py:1170` |
| Target exited in HR | 422 "{name} has been exited in HR. Pick someone who is still with the company." | `backend/app/modules/organization/services/approval_engine.py:1173` |
| Target already holds another place in the same stage | 422 "{name} already holds another approval in the '{stage}' stage — one person can't fill two places of the same stage. Pick someone else." | `backend/app/modules/organization/services/approval_engine.py:1174` |
| Target has delegated to the admin | 422 "{name} has delegated their approvals to you, so the step would come back to you. Pick someone else." | `backend/app/modules/organization/services/approval_engine.py:1178` |
| Target raised or prepared the document (when four-eyes applies) | 422 "{name} raised or prepared this document, so they can't approve it (four-eyes rule). Pick someone else." | `backend/app/modules/organization/services/approval_engine.py:1182` |
| `distinct_approvers` and target approved an earlier stage | 422 "{name} already approved an earlier stage of this request and each stage needs a different person. Pick someone else." | `backend/app/modules/organization/services/approval_engine.py:1187` |
| Target lacks Approve on the tab (when `require_permission`) | 422 "{name} doesn't hold Approve on {Module} › {Tab}, so they could not decide it. Give them that permission in Organization › Role & Permissions first, or pick someone who has it." | `backend/app/modules/organization/services/approval_engine.py:1193` |

The step's stage is pinned (section 9.4). The move is audited with action `approval_reassigned` ("{admin} (admin) moved the '{stage}' approval of {ref} from {old} to {new}: {reason}"). When the step is pending, the new approver gets a bell and Teams notification and an approval email (`backend/app/modules/organization/services/approval_engine.py:1201`, `:1204`).

### 9.3 Hand over every open step (HR exit or transfer)

`reassign_pending(db, from_user_id, to_user_id, actor, reason)` moves every `waiting` or `pending` step of one person to another and returns the number moved. It skips a step when the target is the request's requester, is a barred preparer or owner, or already holds a place in the same stage. It is called by the HR approvals service when an exit or move handover asks for it (`backend/app/modules/organization/services/approval_engine.py:1111`, `backend/app/modules/hr/services/approvals.py:424`). Each moved step is audited with action `approval_reassigned` and the text "{actor} moved the '{stage}' approval of {ref} to user #{id}[ ({reason})]" (the target is shown by id, not by name); a pending step also notifies and mails the new approver (`backend/app/modules/organization/services/approval_engine.py:1132`, `:1135`). Each stage involved is pinned (`backend/app/modules/organization/services/approval_engine.py:1131`). This differs from section 9.2, which names both people, is restricted to administrators, and requires a reason.

### 9.4 Open approvals follow the current setup

A stage that is still open follows the setup as it is now, not as it was at submission. The code names this "live approvers" and dates the owner decision 2026-12-07 (`backend/app/modules/organization/services/approval_engine.py:1214`); three tests cover it (`backend/app/tests/test_approval_live_approvers.py:1`). `refresh_open_approvers` re-resolves the approvers of every open stage of every `pending` request (`backend/app/modules/organization/services/approval_engine.py:1229`):

- A person who no longer qualifies (role, permission, flag, department or plant head, reporting manager, deactivated) is removed from the waiting step; a person who now qualifies is added and, when the stage is already open, receives the bell and Teams notice "Approval needed: {title}" and an approval email (`backend/app/modules/organization/services/approval_engine.py:1302`, `:1304`, `:1328`).
- Stages already decided never change. A stage named by `specific_users` keeps its people unless one is deactivated (a workflow edit applies to new submissions only). A stage an administrator reassigned by hand, or one sent back to the person who returned it, is pinned in the request context (`_pinned_seqs`) and left alone (`backend/app/modules/organization/services/approval_engine.py:1221`, `:1261`).
- When nobody holds a stage any more, the step is kept so the request is not lost, and every active administrator is told "No approver left: {title}" ("… Open it and use 'Reassign approver', or fix the setup."), once per stage (`backend/app/modules/organization/services/approval_engine.py:1279`, `:1285`).
- In an "every one must approve" stage whose remaining approvers all left, the stage counts as complete and the request moves on (`backend/app/modules/organization/services/approval_engine.py:1337`).
- Every change writes an audit entry (action `approvers_updated`): "Approvers of {ref} updated because {why}: stage '{name}': removed {names} and added {names}" (`backend/app/modules/organization/services/approval_engine.py:1344`).

The refresh runs by itself inside the transaction that changed the setup, just before it commits. A session hook detects a change to a role, to a user's active state, roles, permissions, assigned apps, reporting manager, branch, department or any `is_` flag (except `is_azure_admin`), or to a department head or plant head, and then runs the refresh in a savepoint; a failure is logged and never blocks the save that triggered it (`backend/app/modules/organization/services/approval_engine.py:1351`, `:1380`, `:1390`, `:1415`). Editing a workflow is not a trigger. The refresh has no route and no screen of its own.

## 10. Escalation and reminders

An escalation is configured per stage (`escalate_after_hours`, `escalation_rule`). The scheduler job `approval_escalations` runs `run_escalations` at minute 5 of every hour, in the scheduler time zone `Asia/Kolkata` (`backend/app/main.py:938`, `:940`). The job is registered in the job monitor as "Approval escalations", idempotent (`backend/app/core/jobs.py:27`).

`escalate_overdue` selects every `pending` step of a `pending` request with `due_at` in the past and `escalated_at` empty, and for each one, once (`backend/app/modules/organization/services/approval_engine.py:2115`):

- removes from the targets the late approver, the requester and any excluded preparer or owner, so nobody is escalated to who could not decide;
- stamps `escalated_at` and adds the targets to `escalated_to_ids`, so they can now decide through the "escalation" door (7.2). The late approver keeps the right to decide;
- notifies the targets (bell and Teams): "Escalated: {title}" and "{reference or title} has waited {N}h for {approver} ({stage}). You can now decide it.", and queues an approval email for them;
- notifies the late approver: "Overdue approval: {title}" and "{reference or title} is overdue and was escalated.".

When the resolved target list is empty, the step is still stamped as escalated and the late approver is still told, but nobody gains the right to decide. The engine sends no repeated reminder for a waiting approval. Modules send their own reminders (see [notification events](../../03-reference/notification-events.md)).

## 11. Who may act: the admin rule

Being a portal administrator never lets a person decide an approval. This is the owner's decision of 2026-11-04, stated in the code (`backend/app/modules/organization/services/approval_engine.py:978`).

| Question | Answer | Source |
|---|---|---|
| Can an administrator approve, reject or return? | Only as the named approver, a delegate, an escalation target or an "also allowed" holder, like anyone else | `backend/app/modules/organization/services/approval_engine.py:995` |
| Is an administrator resolved by `permission` rules? | No: `permission_holders` excludes administrators | `backend/app/modules/organization/services/approval_engine.py:463` |
| What can an administrator do? | Reassign one open step to someone else (9.2) and cancel a pending request | `backend/app/modules/organization/services/approval_engine.py:1090`, `:1147` |
| Does the administrator see My Approvals? | Yes. `is_approver` returns true for an administrator, so the sidebar entry shows (for Reassign approver) | `backend/app/modules/organization/services/approval_engine.py:1592` |
| Can an administrator reassign a document they raised or prepared? | No (9.2) | `backend/app/modules/organization/services/approval_engine.py:1157` |

`request_out` reports `can_reassign` true for an administrator who is not the requester and not an excluded preparer. `can_stand_in` is always false and remains only "for older clients" (`backend/app/modules/organization/services/approval_engine.py:1494`).

## 12. Controls on editing a workflow

Editing a workflow is itself a control, because a person who writes the rules could write themselves in. The code applies these controls.

| Control | Behaviour | Source |
|---|---|---|
| Admin-only switches | Only an administrator may change Approval required, Requester may approve own document, Different person per stage, Approver also needs the Approve permission. A workflow editor who tries gets HTTP 403 "Only an admin can change {“labels”} — these switches remove approval controls. Leave them as they are and save the stages, or ask an admin to change them." | `backend/app/modules/organization/routes/workflows.py:94` |
| No naming yourself | Any editor, administrators included (`newly_named_by` has no administrator exemption), who adds themselves as `specific_users` approver or escalation contact (when the saved workflow did not already name them) is blocked with "Stage {n}: you named yourself as an approver (or escalation contact) of a workflow you are editing. Nobody approves under rules they wrote for themselves — remove yourself and ask another workflow editor or an admin to add you." | `backend/app/modules/organization/services/approval_engine.py:1748`, `:1839` |
| No approving through a rule you wrote | A non-administrator who would become an approver through a role, permission, Director, Senior manager or flag rule that the saved workflow did not already give them is blocked with "Stage {n}: you would become an approver of this stage through a role, permission or Director / Senior manager flag you hold. Nobody approves under rules they wrote for themselves — pick a different rule, or ask an admin or another workflow editor to save this stage." An unchanged stage is never flagged | `backend/app/modules/organization/services/approval_engine.py:1792`, `:1798` |
| Blocking check on save | `PUT` runs the setup check again on the server and refuses with HTTP 422 "Not saved — {messages}" when any issue is marked `blocking` (nobody at all could submit, a stage nobody can ever pass, the editor naming themselves) | `backend/app/modules/organization/routes/workflows.py:227` |
| No empty workflow while on | HTTP 422 "Add at least one stage — or switch the workflow off if this transaction should not need approval." | `backend/app/modules/organization/routes/workflows.py:219` |
| Reset respects the same rules | Reset is refused with "Not reset — …" when a default stage would make a non-admin editor an approver, and the admin-only switches are checked against the defaults | `backend/app/modules/organization/routes/workflows.py:242`, `:247` |
| Audit | Every save writes an audit entry (entity `approval_workflow`, action `updated`, old and new JSON) "{name} changed the approval workflow '{workflow}' ({n} stage(s))" | `backend/app/modules/organization/services/approval_engine.py:398` |
| Notification | Event `organization.workflow_changed` (bell) "Approval workflow changed: {Module} › {Type}": "{name} saved with new settings|switched off (no approval needed)|reset to the module default the approval workflow for {label}. It applies to documents submitted from now on." | `backend/app/modules/organization/routes/workflows.py:111`, `backend/app/core/events/organization.py:54` |
| Security alert | A save that weakens or re-points the workflow alerts the portal admin and every Director (bell and Teams, kind security): "Approval workflow '{name}' weakened". A reset sends "Approval workflow '{name}' reset". A save that only adds stages is not alerted | `backend/app/modules/organization/routes/workflows.py:205`, `:255`, `backend/app/core/events/security_alerts.py:59` |

What counts as weakening (`_workflow_problems`): stages removed; approval switched off; people may now approve their own documents; the same person may now approve more than one stage; approvers no longer need the Approve permission; and per stage, a changed approver rule or people, changed conditions ("the stage may be skipped"), "now skipped when nobody can approve", a changed approval mode, or a changed escalation. The alert lists stage names only, not values (`backend/app/modules/organization/routes/workflows.py:165`).

A workflow edit applies to documents submitted afterwards: the stages of a request already waiting are the ones created at submission (`backend/app/modules/organization/services/approval_engine.py:872`, `frontend/src/app/dashboard/organization/workflows/page.tsx:58`). Who fills an open stage is a different matter: it follows changes to people, roles and heads (section 9.4).

## 13. Setup check (dry run)

`check_workflow` dry-runs a workflow, possibly unsaved, against every active user who could raise the document (administrators, and users whose assigned applications include the type's module) and returns issues ranked error, warning, info. An issue with `blocking: True` stops a save (`backend/app/modules/organization/services/approval_engine.py:1818`).

| Level | Issue (text abbreviated) | Blocking | Source |
|---|---|---|---|
| error | Editor named themselves; editor would become an approver through a rule they hold | Yes | `backend/app/modules/organization/services/approval_engine.py:1839`, `:1844` |
| error | "There are no stages. Add one, or switch 'Approval required' off." (workflow on, no stages) | No | `backend/app/modules/organization/services/approval_engine.py:1851` |
| error | "Stage {n} '{name}': {count} people ({sample}) couldn't submit — {reason}" (stage not skippable and nobody found). Reason is replaced by "They are the only approver of this stage for their own documents (four-eyes) — add a second approver." when only the requester matches | Only when it applies to every checked user | `backend/app/modules/organization/services/approval_engine.py:1886`, `:1896` |
| error | "…documents of {count} people ({sample}) would get stuck — {reason}" (approvers exist but none holds Approve) | Only when it applies to every checked user | `backend/app/modules/organization/services/approval_engine.py:1900` |
| error or warning | "Stage {n} '{name}' can never be passed for {count} people …" with "Different person per stage" on and everyone who could approve a later stage must approve an earlier one. Error when no condition can skip the stage | When always and for every user | `backend/app/modules/organization/services/approval_engine.py:1914`, `:1939` |
| warning | Approval is switched off — every document is approved the moment it is submitted | No | `backend/app/modules/organization/services/approval_engine.py:1848` |
| warning | "Stage … is skipped for {count} people … — their documents get one approval less." | No | `backend/app/modules/organization/services/approval_engine.py:1893` |
| warning | "up to {n} people must ALL approve" when an `all` stage has more than three possible approvers | No | `backend/app/modules/organization/services/approval_engine.py:1902` |
| warning | The requester may approve their own document | No | `backend/app/modules/organization/services/approval_engine.py:1940` |
| warning | Every stage has a condition, so a document matching none is approved straight away | No | `backend/app/modules/organization/services/approval_engine.py:1943` |
| info | Every Director or Senior manager must approve (usually any one is enough) | No | `backend/app/modules/organization/services/approval_engine.py:1905` |
| info | Stage has no escalation | No | `backend/app/modules/organization/services/approval_engine.py:1907` |
| info | Every stage may be skipped; a document whose stages are all skipped is refused | No | `backend/app/modules/organization/services/approval_engine.py:1946` |
| info | One person may approve more than one stage; switch on "Different person per stage" | No | `backend/app/modules/organization/services/approval_engine.py:1948` |

Stages that use `record_field` are not checked up front, because the approver is chosen on each document (`backend/app/modules/organization/services/approval_engine.py:1870`).

## 14. Read side

| Function | Returns | Source |
|---|---|---|
| `inbox` | Every pending request the user can act on now: as approver, delegate (of a delegator with an active delegation) or escalation or "also allowed" target, and, where the workflow requires it, holding Approve. Ordered by submission time | `backend/app/modules/organization/services/approval_engine.py:1534` |
| `returned_to_me` | The user's own requests returned for changes in the last 90 days (up to 100) that have not been submitted again (no newer request for the same document) and that the type still reports as waiting (`still_returned`). Each row carries `returned_by_name` and `return_comment`. Feeds the dashboard "Needs your action" | `backend/app/modules/organization/services/approval_engine.py:1666`, `backend/app/modules/organization/routes/workflows.py:346` |
| `my_requests` | The user's own submissions, newest first, limit 100 | `backend/app/modules/organization/services/approval_engine.py:1657` |
| `decided_by_me` | Requests where the user decided a step, limit 100 | `backend/app/modules/organization/services/approval_engine.py:1700` |
| `entity_status` | The current request of a record and its history of earlier submissions | `backend/app/modules/organization/services/approval_engine.py:1509` |
| `request_out` | One request with its steps, `can_decide`, `acting_for`, `can_cancel`, `can_reassign`, `return_reasons` (the choices for the Return dialog), `return_reason` and `return_reason_label`, and the signed page link (never the raw id) | `backend/app/modules/organization/services/approval_engine.py:1461` |
| `is_approver` | Whether to show My Approvals: an administrator; a user who has ever been an approver or decider; a delegate today; or a user named by any stage of a switched-on workflow (role, specific user, permission, flag, reporting manager, department or plant head, "also allowed" permission). Record-field approvers qualify after their first step | `backend/app/modules/organization/services/approval_engine.py:1584` |
| `preview` | Who would approve one document, for a chosen requester and context, using either the saved workflow or the draft on screen | `backend/app/modules/organization/services/approval_engine.py:1708` |
| `approves_in_role`, `approves_in_user` | The "Approves in" rows for the Role and User screens: stage, how the role or person qualifies, whether they are the only approver, and for a user the number of steps waiting on them | `backend/app/modules/organization/services/approval_engine.py:2003`, `:2024` |
| `workflow_history` | The audit entries of the workflow, newest first, limit 50 | `backend/app/modules/organization/services/approval_engine.py:2090` |

`can_act_on_entity` answers whether a user can act on the live request of a record now (a pending step of the current stage reachable through `_via`); the history visibility rule below uses it (`backend/app/modules/organization/services/approval_engine.py:1429`, `backend/app/modules/organization/routes/workflows.py:379`). The Approves in panel marks each row with the badge "Approver", "May also decide" or "Escalation" (`frontend/src/components/organization/ApprovesInPanel.tsx:13`).

`/auth/me` returns `is_approver` for the sidebar. A failure while computing it is logged and treated as false so a bad workflow row never breaks sign-in (`backend/app/modules/main/routes/auth.py:867`). The sidebar entry "My Approvals" shows when `user.is_approver` is true (`frontend/src/components/Sidebar.tsx:89`).

Approval history carries the document's title, amount and approver comments, so `GET /approvals/entity/...` is limited to the approval's own parties (requester, approvers, deciders, escalation targets), anyone who can currently act on it, administrators, and users who hold View on a tab of the module (self-service tabs such as `me` excluded) with the record inside their data scope. Anyone else gets HTTP 403 "You can't see the approval history of this document: you are not its requester or one of its approvers, and you have no view access to the {Module} module. Ask an admin to grant view on the relevant tab in Organization › Role & Permissions if you need it." (`backend/app/modules/organization/routes/workflows.py:357`).

**Effect on data scope.** For scoped record types, a user's data scope also includes records whose approval request names the user as approver or decider (`_approver_expr`), so an approver can open a document they are asked to approve even when it is outside their scope (`backend/app/core/data_scope.py:186`). The data-scope model is in [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md).

## 15. Routes

All paths are under `/api/v1`. The generated list is in [Organization API](../../03-reference/api/organization.md). Permissions use the tab keys of `organization` (`backend/app/core/permission_registry.py:62`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/organization/workflows/meta` | Approval Workflows View | Rule lists, flags, escalation rules, operators, approval permissions in words, active roles | `backend/app/modules/organization/routes/workflows.py:120` |
| GET `/organization/workflows` | Approval Workflows View | Every registered type with `is_active`, `customised`, stage names, `updated_at` | `backend/app/modules/organization/routes/workflows.py:138` |
| GET `/organization/workflows/{key}` | Approval Workflows View | One type and its workflow; creates the row from defaults when missing | `backend/app/modules/organization/routes/workflows.py:157` |
| PUT `/organization/workflows/{key}` | Approval Workflows Edit | Save stages and switches (section 12) | `backend/app/modules/organization/routes/workflows.py:216` |
| POST `/organization/workflows/{key}/reset` | Feature `workflows.reset` Edit | Restore default stages and switch approval off | `backend/app/modules/organization/routes/workflows.py:238` |
| POST `/organization/workflows/{key}/preview` | Feature `workflows.simulate` View | Who would approve, for a requester and context; rolled back | `backend/app/modules/organization/routes/workflows.py:263` |
| POST `/organization/workflows/{key}/check` | Feature `workflows.simulate` View | Setup check (section 13); rolled back | `backend/app/modules/organization/routes/workflows.py:275` |
| GET `/organization/workflows/{key}/history` | Feature `workflows.history` View | Change history | `backend/app/modules/organization/routes/workflows.py:285` |
| GET `/organization/workflows/-/approves-in/role/{role_id}` | Role & Permissions View | Stages this role's holders approve in | `backend/app/modules/organization/routes/workflows.py:293` |
| GET `/organization/workflows/-/approves-in/user/{user_id}` | Users View | Stages this person can approve in, and waiting approvals | `backend/app/modules/organization/routes/workflows.py:303` |
| GET `/organization/workflows/-/data-scope-models` | Approval Workflows View | Which record tables each module scopes (reference for the administrator) | `backend/app/modules/organization/routes/workflows.py:314` |
| GET `/approvals/types` | Signed in | Types with labels only, for delegation pickers | `backend/app/modules/organization/routes/workflows.py:325` |
| GET `/approvals/inbox` | Signed in | `inbox` | `backend/app/modules/organization/routes/workflows.py:336` |
| GET `/approvals/mine` | Signed in | `my_requests` | `backend/app/modules/organization/routes/workflows.py:341` |
| GET `/approvals/returned` | Signed in | `returned_to_me` | `backend/app/modules/organization/routes/workflows.py:346` |
| GET `/approvals/decided` | Signed in | `decided_by_me` | `backend/app/modules/organization/routes/workflows.py:352` |
| GET `/approvals/entity/{entity_type}/{entity_id}` | Signed in, plus the visibility rule of section 14 | Approval status and history of one record | `backend/app/modules/organization/routes/workflows.py:398` |
| POST `/approvals/requests/{request_id}/decide` | Signed in; the engine enforces who may decide | Approve, reject or return; body `decision`, `comment`, and for a return `reason_code` and `resubmit_to` | `backend/app/modules/organization/routes/workflows.py:405` |
| POST `/approvals/requests/{request_id}/steps/{step_id}/reassign` | Signed in; administrators only inside the engine | Reassign one step; body `to_user_id`, `reason` (maximum 500 characters) | `backend/app/modules/organization/routes/workflows.py:414`, `:70` |
| POST `/approvals/requests/{request_id}/cancel` | Signed in; the engine enforces who may cancel | Withdraw a pending request; body `reason` | `backend/app/modules/organization/routes/workflows.py:423` |

The approval email routes (`/approvals/email`) are in [approval-email-and-delegation.md](approval-email-and-delegation.md). The `workflows` tab has the actions View and Edit only (`SETTINGS`). The features `simulate` (View), `reset` (View, Edit) and `history` (View) are declared on that tab (`backend/app/core/features/organization.py:70`).

## 16. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Approval Workflows list | `/dashboard/organization/workflows` | Every registered type grouped by module, with its stage names joined by " → ", a pill "⏻ Off" when approval is off and "Custom" or "Standard". Filter "Show": All, Customised, Approval off. Search | `frontend/src/app/dashboard/organization/workflows/page.tsx:23`, `:64`, `:96` |
| Workflow editor | `/dashboard/organization/workflows/{key}` | Sections 1 to 4 below, plus a flow diagram and an "In plain words" summary | `frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:87` |
| My Approvals | `/dashboard/approvals` | Tabs "Waiting for me", "My submissions", "Decided by me", "My delegations". Open to every signed-in user; each row expands to the approval panel | `frontend/src/app/dashboard/approvals/page.tsx:27`, `:86` |
| Old My Approvals address | `/dashboard/organization/approvals` | Redirects to `/dashboard/approvals` so old emails and bookmarks still work | `frontend/src/app/dashboard/organization/approvals/page.tsx:6` |
| Approval panel | Embedded on record pages | Status, stage stepper, comment box, Approve, Return for changes (opens the Return popup), Reject, Reassign approver, Withdraw approval request, earlier submissions. A page may pass its own content for a viewer who gets HTTP 403 on the history (`forbiddenContent`), otherwise the page's note is shown | `frontend/src/components/shared/ApprovalPanel.tsx:129`, `:137`, `:158` |
| Return popup | Popup "Return for changes" from the panel | Radio list "Why is it being returned?" (only for a type with return reasons, one choice required: "Choose a reason: it decides who fixes what."), the comment "What is wrong" (required: "Write a comment saying what is wrong, so the person who fixes it knows what to change."), and, when an earlier stage has approved, "After the fix, send it to" with "Back to me only" ("The approvals already given stay. After the change it comes straight to you.", the default) and "All approvers again" ("Every stage approves again from the start - use it when the change affects what they approved."). Buttons Cancel and "Return for changes"; it closes only through Cancel or the close button | `frontend/src/components/shared/ApprovalPanel.tsx:36`, `:56`, `:73`, `:96` |
| Dashboard "Returned to you for changes" | Section of the home page | Lists the user's returned requests (section 14, `returned_to_me`) with who returned them and when | `frontend/src/app/dashboard/page.tsx:409`, `frontend/src/lib/api.ts:5302` |
| Reassign approver | Popup from the panel | Step picker, new approver, reason (maximum 500 characters) | `frontend/src/components/shared/ReassignApproverForm.tsx:14` |
| Approves in | Panel on the role and user screens | Read-only list derived from the workflows, with "Only approver of this stage — nobody else can approve it." | `frontend/src/components/organization/ApprovesInPanel.tsx:18`, `:39` |

### 16.1 Workflow editor sections

- **Flow diagram and plain words.** Nodes "Submitted", one per stage, and "Approved". The "In plain words" card states each stage as a sentence and ends with the workflow-level rules, for example "Nobody approves their own document." (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:444`, `:468`).
- **1. General settings.** The four switches of 4.2. The switches are disabled for anyone who is not an administrator, with the note "Only an administrator can change this." (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:477`, `:494`).
- **2. Approval stages.** "Start from a template (optional)" with these templates: Department head; Department head, then a Director above an amount; Purchase head, then a Director above an amount; Reporting manager, then department head; Any one Director. The two "above an amount" templates ask "Director above (₹)" and name the stage "Director (final approval)". A template replaces the stages on screen only, switches approval on, switches self-approval off, and turns on "Different person per stage" when it has more than one stage. Nothing is saved until "Save workflow". Each stage has "Who approves" (name, approver rule, mode, rule-specific picker, "Also allow holders of (optional)", "Same plant only"), "Applies when" (conditions with "+ Add condition"), and "If nobody matches · if nobody acts" ("Skip this stage if nobody matches", "Escalate after (hours)", "Escalate to"). Stages can be moved up and down or removed (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:42`, `:298`, `:524`).
- **3. Check & preview.** Visible with the `simulate` feature. The setup check re-runs after 700 ms of inactivity and labels issues "Must fix", "Weak control", "Suggestion". "Try it" previews the draft for a chosen requester and context values (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:31`, `:176`, `:718`).
- **4. History.** Visible with the `history` feature; "Show change history" lists who, when and the summary; empty text "Not changed since it was set up — it runs on the module default." (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:789`, `:797`).

Footer: "Reset to default" (with the `reset` feature) and "Save workflow" (button text "Save workflow ({n} to fix)" while errors exist). A user without Edit sees "You can view this workflow; changing it needs Organization › Approval Workflows › Edit." The page warns on unsaved changes when the tab closes or an in-app link is clicked ("Leave without saving?", "Your changes to this workflow have not been saved.") (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:401`, `:418`).

Save sequence in the page: the check is run on the draft first. A blocking issue stops the save ("Not saved — fix these first"). Otherwise, errors ask "Save with problems?" and warnings ask "Save with weak controls?", each with "Save anyway" (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:232`). After a reset the page says the workflow was reset "and switched OFF (approval is off by default)" (`frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:269`).

### 16.2 Approval panel and My Approvals

The panel shows the request status pill with the labels "Waiting for approval", "Approved", "Rejected", "Returned for changes", "Cancelled" and the line "Submitted by {name} on {date}[ · submission #{n}]" (`frontend/src/components/shared/ApprovalPanel.tsx:15`, `:187`). A returned request whose type asked for a reason shows "Returned: {reason label}" instead of "Returned for changes" in the pill, in the panel and in the earlier submissions (`frontend/src/components/shared/ApprovalPanel.tsx:29`, `:185`, `:241`). Decide buttons appear only when `can_decide` is true, with the text "Comment (required to reject or return)" (`frontend/src/components/shared/ApprovalPanel.tsx:204`). When acting for someone: "You are deciding on behalf of {name}." The Withdraw confirmation is "Withdraw approval request?" - "The approvers will no longer see it. You can submit it again later." (`frontend/src/components/shared/ApprovalPanel.tsx:252`). The stepper labels are Approved, Rejected, Returned, Waiting, Not yet, Skipped, Cancelled, and a step decided through another door is tagged "as delegate", "after escalation" or "admin stand-in" (`frontend/src/components/shared/ApprovalStages.tsx:34`, `:38`). A skipped stage shows "Skipped: {the engine's reason}" (the step comment without its "Skipped —" prefix), or "Not needed for this record (its condition does not apply)" when there is no comment (`frontend/src/components/shared/ApprovalStages.tsx:141`, `:144`).

My Approvals status labels are Waiting, Approved, Rejected, Returned, Cancelled; a row shows "{type} · from {requester} · {date} · ₹{amount}[ · on behalf of {name}]"; an empty inbox shows "You are all caught up" and "Approvals sent to you appear here." (`frontend/src/app/dashboard/approvals/page.tsx:26`, `:110`, `:111`).

## 17. Who can do what

| Action | Needs | Data scope | Source |
|---|---|---|---|
| See the workflows list and editor | Organization › Approval Workflows › View | none (configuration) | `backend/app/modules/organization/routes/workflows.py:24` |
| Edit stages | Approval Workflows › Edit, plus the controls of section 12 | none | `backend/app/modules/organization/routes/workflows.py:25` |
| Change the four switches | Administrator | none | `backend/app/modules/organization/routes/workflows.py:99` |
| Reset to default | Feature Reset to default › Edit | none | `backend/app/modules/organization/routes/workflows.py:240` |
| Preview and check | Feature Preview & check a workflow › View | none | `backend/app/modules/organization/routes/workflows.py:265` |
| View change history | Feature Change history › View | none | `backend/app/modules/organization/routes/workflows.py:287` |
| Approve, reject, return | Be a named approver, delegate, escalation target or "also allowed" holder, and (when `require_permission`) hold the tab's or feature's Approve or Reject | Records the user is approver or decider of are added to their scope for scoped models (`backend/app/core/data_scope.py:186`); the module's own rules apply when its hook enforces them | `backend/app/modules/organization/services/approval_engine.py:995`, `:1021` |
| Cancel | Requester, administrator, or the tab's Cancel | none | `backend/app/modules/organization/services/approval_engine.py:1090` |
| Reassign a step | Administrator who did not raise or prepare the document | none | `backend/app/modules/organization/services/approval_engine.py:1147` |

The permission model itself (roles, matrix, features) is in [role-model-and-permissions.md](role-model-and-permissions.md) and [feature-level-permissions.md](feature-level-permissions.md).

## 18. Notifications and audit

| Event | Recipients | Channels | Source |
|---|---|---|---|
| "Approval needed: {title}" | Approver and active delegates, at stage activation | Bell and Teams, plus email | `backend/app/modules/organization/services/approval_engine.py:781` |
| "{reference or title} {outcome}" (`approval_decided`, approved or rejected) | Requester, unless the requester acted | Bell |
| "{reference or title} returned for changes" (`approval_returned`) | Requester, unless the requester acted | Bell and Teams (default channels bell, Teams, email; the channels come from the role's Notifications tab) | `backend/app/modules/organization/services/approval_engine.py:803`, `backend/app/core/events/direct_hr_org.py:129` |
| "No approver left: {title}" | Every active administrator, once per stage | Bell and Teams | `backend/app/modules/organization/services/approval_engine.py:1285` |
| "Approval needed: {title}" to an approver added while the stage was open (9.4) | The added approver and active delegates | Bell and Teams, plus email | `backend/app/modules/organization/services/approval_engine.py:1328` | `backend/app/modules/organization/services/approval_engine.py:809` |
| "Escalated: {title}" and "Overdue approval: {title}" | Escalation targets; the late approver | Bell and Teams | `backend/app/modules/organization/services/approval_engine.py:2135`, `:2139` |
| Handover notices | New approver | Bell and Teams, plus email | `backend/app/modules/organization/services/approval_engine.py:1136`, `:1205` |
| `organization.workflow_changed` | Holders of Approval Workflows View who subscribe | Bell by default | `backend/app/core/events/organization.py:54` |
| `security_workflow_change` | Portal admin and every Director | Bell and Teams | `backend/app/core/events/security_alerts.py:59` |

Audit entries written by the engine (the handover of section 9.3 uses the same action as 9.2 with the shorter text given there): `submitted`, `approval_approved`, `approval_rejected`, `approval_returned`, `approval_cancelled`, `approval_reassigned` (on the record's entity), `approvers_updated` (section 9.4) and `updated` on `approval_workflow` (`backend/app/modules/organization/services/approval_engine.py:814`, `:398`). The audit trail mechanism is described in [audit-trail.md](audit-trail.md).

## 19. Rules and limits

- One live request per document: a second submit while one is `pending` is refused (409).
- An administrator never decides by being an administrator.
- Four-eyes is checked on approve only and can be switched off per workflow by an administrator.
- A document is never approved because every stage was skipped, unless the type sets `allow_all_skipped`.
- Escalation hours: 1 to 1440 (`backend/app/modules/organization/services/approval_engine.py:263`).
- Request title is cut to 300 characters (`backend/app/modules/organization/services/approval_engine.py:853`).
- Reassign reason: at most 500 characters (`backend/app/modules/organization/routes/workflows.py:72`).
- A request whose workflow type was removed from code still shows with its key as label; `get_type` answers 404 "Unknown approval type '{key}'. It may have been renamed — reload the page." (`backend/app/modules/organization/services/approval_engine.py:164`).

## 20. Leave approvals: the sandwich rule and its scenario tester

These two items were released together with live approvers (section 9.4) on 2026-12-07 and are easy to mistake for approval-engine features. They are not. The sandwich rule and the scenario tester belong to HR › Settings; they matter here only because the engine's `hr.leave` document type calls the leave code when a leave is approved. The approval engine has no scenario tester of its own: the only "scenario" screen in the code is the HR one below (search of `backend/app` and `frontend/src` for "scenario").

**What the sandwich rule does.** With the rule on, weekly offs and plant holidays that fall between two days of leave are counted as leave, inside one request and between two separate requests of the same employee (pending or approved). Example from the setting's help text: Saturday leave, Sunday off, Monday leave counts 3 days. The off days are charged to the request that completes the gap, once. A gap day the employee actually worked (attendance shows worked, source not leave) breaks the sandwich. A run of offs and holidays is looked through up to 15 days (`backend/app/modules/hr/settings.py:11`, `backend/app/modules/hr/services/leave.py:266`, `:327`, `:339`, `:409`).

| Setting (label in HR › Settings, group "Leave") | Key | Default | Choices | Source |
|---|---|---|---|---|
| Sandwich rule | `leave_sandwich_rule` | Off | Yes or No. Off means only working days are charged | `backend/app/modules/hr/settings.py:11` |
| Sandwich rule: which off days count | `leave_sandwich_scope` | "Only between two leaves" (`both_sides`) | "Only between two leaves (Sat leave + Sun off + Mon leave)"; "Also a leave between non-working days (Fri holiday + Sat leave + Sun off)" (`flanked`); "Any weekly off / holiday next to a leave" (`either_side`) | `backend/app/modules/hr/settings.py:18` |
| Sandwich rule: half-day leave | `leave_sandwich_half_day` | "Counts when it is the half next to the off days" (`adjacent_half`) | "Any half day counts" (`any_half`); "Only full-day leave counts" (`full_only`) | `backend/app/modules/hr/settings.py:28` |

The two "Sandwich rule:" settings are used only when the rule is on (help text). Present and half-day-present days never bring an off day in: only leave does (`backend/app/modules/hr/services/leave.py:339`).

**How it meets approval.** Day counting runs when the employee applies and again when the leave is approved. The engine calls `_on_leave_decided` with `approved`, which runs `_approve_pending`; that recounts the request against the current calendar and the current settings, with the request's own id excluded so that only requests made before it count as "already there" (`backend/app/modules/hr/routes/leave.py:664`, `:670`, `:580`, `:590`; `backend/app/modules/hr/services/leave.py:427`). The setting's help text states the same: it applies to new requests and to pending requests when they are approved. Consequences an administrator should know:

- The number of days an approver sees on a pending leave can differ from the number charged at approval, if the setting was switched or a holiday was added in between.
- If the recount no longer fits the balance, approval is refused with the balance message of `_approve_pending` (for example "{name}'s {leave type} balance is now {x} but this leave needs {y}. Reject it and ask them to re-apply for fewer days, or ask HR to adjust the balance first.") (`backend/app/modules/hr/routes/leave.py:597`).
- The leave document type has `require_permission` and `allow_self_approval` off and its default stage is the requester's reporting manager, with HR approvers also allowed (`backend/app/modules/hr/services/approvals.py:201`, `:217`). The sandwich rule changes none of this.

**The scenario tester ("Try a sandwich scenario").** A panel under the settings on HR › Settings (`frontend/src/app/dashboard/hr/settings/page.tsx:15`, `frontend/src/components/hr/SandwichScenarioTester.tsx:79`). The administrator lays out 1 to 31 days, gives each day a status, optionally overrides the two policy choices, and sees at once which off days the rule would charge. Nothing is saved.

| Part | Behaviour | Source |
|---|---|---|
| Day statuses | Leave — full day; Leave — first half; Leave — second half; Present; Half-day present; Holiday; Weekly off; Holiday — worked; Weekly off — worked | `frontend/src/components/hr/SandwichScenarioTester.tsx:16`, `backend/app/modules/hr/routes/settings.py:27` |
| Ready scenarios (buttons) | Seven: "1. Sat leave, Sun off, Mon leave" to "7. Half-day present"; "+ Add day" and a remove button on each day | `frontend/src/components/hr/SandwichScenarioTester.tsx:41`, `:131` |
| Policy dropdowns | "Which off days count" and "Half-day leave", each with "Saved setting" as the first choice (use the saved policy) | `frontend/src/components/hr/SandwichScenarioTester.tsx:27`, `:33` |
| Result | A card per day ("Counted as leave (sandwich)", "Leave: {n} day" or "Not counted") and a verdict line, for example "Sandwich applies: {n} weekly off / holiday day(s) counted as leave. Total {x} leave day(s)." or "No sandwich: only the leave itself is counted ({x} day(s))." | `frontend/src/components/hr/SandwichScenarioTester.tsx:112`, `backend/app/modules/hr/routes/settings.py:81` |
| Rule-off notice | When the Sandwich rule is off the verdict adds "The Sandwich rule is OFF in Leave settings, so real leave requests are not charged this way until it is turned on." | `frontend/src/components/hr/SandwichScenarioTester.tsx:141` |
| Call | POST `/hr/settings/sandwich-scenario` (under `/api/v1`); the page calls it 200 ms after the last change. A value outside the lists is refused with 422 "Pick the sandwich options from the lists in the tester." The route needs the HR Settings tab (`require_hr_tab("settings")`); it writes nothing | `backend/app/modules/hr/routes/settings.py:54`, `:63`, `frontend/src/components/hr/SandwichScenarioTester.tsx:64` |

The tester runs the same pure function (`sandwich_charged`) as real leave requests, so its result matches what approval will charge for the same day pattern (`backend/app/modules/hr/services/leave.py:339`). Editing the policy itself needs an administrator or an explicit `hr:settings:edit` grant (docstring of `backend/app/modules/hr/routes/settings.py:4`).

**Time settings in hours and minutes.** The shared module settings framework gained a duration type: an integer setting with `unit="minutes"` is stored as minutes but shown and typed as hours plus minutes. The framework refuses any other unit (`backend/app/core/settings_framework.py:77`, `:86`). On the settings page the value shows as "9 h", "9 h 30 min" or "15 min", and is edited in two boxes labelled h and min (only the minutes box when the largest allowed value is under an hour; minutes limited to 59 when hours are shown) (`frontend/src/components/shared/ModuleSettingsPage.tsx:65`, `:325`, `:337`, `:347`). A value outside the limits is refused with "{label} must be between {min} and {max} — enter hours and minutes in that range." in the page, and "{label} must be between {min} and {max} — enter a time in that range." from the server (`frontend/src/components/shared/ModuleSettingsPage.tsx:199`, `backend/app/core/settings_framework.py:143`). Only HR uses it today: twelve settings in the group "Time evaluation & overtime" (defaults include overtime after 9 h in a day, rest interval 30 min, planned working time 8 h, punch full day from 6 h) (`backend/app/modules/hr/settings.py:36`). The Organization session policy (Security & Sessions) is not on this framework and still takes plain minutes and days (`frontend/src/app/dashboard/organization/security/page.tsx:160`).

## 21. Not built or switched off

- The engine sends no repeated reminders for a waiting approval; only the single escalation (section 10).
- There is no route to delete a workflow or a request; a workflow can only be reset or switched off.
- The `via` value `admin` and the flag `can_stand_in` are legacy: no code path sets them (section Code observations).

## 22. Code observations

1. **Default state differs between screens.** The engine creates workflows off (`backend/app/modules/organization/services/approval_engine.py:52`, `:369`), the list shows `WORKFLOWS_ON_BY_DEFAULT` for a type with no row (`backend/app/modules/organization/routes/workflows.py:147`), but `_all_stages`, which feeds "Approves in", reports a type with no stored row as active (`backend/app/modules/organization/services/approval_engine.py:1971`). The model column default is also true (`backend/app/modules/organization/models/approval.py:67`). An "Approves in" row can therefore show `workflow_active` true for a type that is off.
2. **Unused `via` value.** The model comment lists `direct | delegation | escalation | admin` (`backend/app/modules/organization/models/approval.py:159`), the engine sets `direct`, `delegation`, `escalation` and `authority` (`backend/app/modules/organization/services/approval_engine.py:706`, `:710`, `:719`). `admin` is only referenced in the on-behalf-of text and the stepper label (`backend/app/modules/organization/services/approval_engine.py:1055`, `frontend/src/components/shared/ApprovalStages.tsx:41`). `authority` has no stepper label.
3. **`can_stand_in` is a constant.** Always false (`backend/app/modules/organization/services/approval_engine.py:1496`).
4. **Four-eyes does not apply to reject and return.** A requester can reject or return their own request (`backend/app/modules/organization/services/approval_engine.py:1015`).
5. **Single `plus_permission` in the editor.** The engine accepts a list, the editor writes one string (`backend/app/modules/organization/services/approval_engine.py:480`, `frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:602`).
6. **Condition errors hide a stage.** A condition that fails to evaluate counts as not holding and its stage is skipped silently (`backend/app/modules/organization/services/approval_engine.py:580`); the save-time validation exists to prevent this, but conditions already stored from earlier versions are not re-validated on submit.
7. **Fallback for permission rules.** When nobody holds a permission deliberately, everyone who holds it through any role becomes an approver (`backend/app/modules/organization/services/approval_engine.py:467`). This widens the approver set silently.
8. **Backend check ignores the `simulate` feature.** The server always runs the blocking check on save, even for an editor who lacks the Preview & check feature and therefore cannot see the issues the page would show (`backend/app/modules/organization/routes/workflows.py:227`, `frontend/src/app/dashboard/organization/workflows/[key]/page.tsx:234`). The page then saves without the check, and the server may refuse with the message "Not saved — …".
9. **Permission check on the list route versus type labels.** `GET /approvals/types` is open to every signed-in user and returns labels only (`backend/app/modules/organization/routes/workflows.py:325`).
10. **`is_approver` considers only stored, active workflows.** A type whose workflow has never been opened has no row and therefore no named approvers in the sidebar test (`backend/app/modules/organization/services/approval_engine.py:1605`).
11. **Own-document blocks still apply to an administrator.** An administrator who raised or prepared a document cannot reassign its steps: 403 "You raised or prepared this document, so you can't choose who approves it. Ask another admin to reassign it." and `can_reassign` is false (`backend/app/modules/organization/services/approval_engine.py:1157`, `:1497`). Four-eyes on approve has no administrator exemption either, but an administrator only decides when named as an approver (section 11). See Open questions.
12. **The refresh can leave a stage without an approver.** When nobody holds a stage any more, the step is kept and only the administrators are told; the request then waits until an administrator reassigns the step (`backend/app/modules/organization/services/approval_engine.py:1279`).
13. **Refresh failures are only logged.** A failed refresh is rolled back to its savepoint and logged as "approver refresh failed"; the user who made the change sees nothing, so a request may keep an approver who no longer qualifies until the next trigger (`backend/app/modules/organization/services/approval_engine.py:1404`).

## 23. Open questions

- Which of the document types in [approval types](../../03-reference/approval-types.md) are switched on in production is a live setting and was not verified from code. Default in code is off for every type.
- Whether Teams delivery of "Approval needed" is enabled for each recipient depends on notification settings outside this module.
- An owner decision of 2026-12-05 (own-record and four-eyes blocks exempt the portal admin, who is still not an approver by being admin) was named when this document was updated. In this module's code the approval engine still blocks an administrator who raised or prepared a document from reassigning its steps (`backend/app/modules/organization/services/approval_engine.py:1157`), and the access-review code blocks an administrator from recertifying their own access (`backend/app/modules/main/services/grc.py:337`). Whether these two blocks are to be relaxed was not decided in code and is open.
- Whether the legacy values (`admin` via, `can_stand_in`) are still read by any shipped mobile or desktop client was not checked.
- verify: whether the HR approval screen shows the approver the recounted days (with the sandwich days) before approving, or only the days stored at application time. The code recounts at approval (section 20) but the approver-side display was not traced.
- The state of the three Sandwich rule settings in production (rule on or off, which policy) is a live setting; the code default is rule off.
