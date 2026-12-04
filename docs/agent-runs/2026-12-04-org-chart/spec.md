# Specification: HR › Org Chart, rebuilt as an interactive organisation-structure application

Date: 2026-12-04 | Size: L | Author: BA agent | Status: ready for build
Owner decisions (final, from requirement.md): approval-first reporting changes; every employee can view; full position master with vacancies; automatic monthly plus manual snapshots.

## 0. Request restated and assumptions

Replace today's tree page with an application that shows who reports to whom (Hierarchy), how people group by department (Department) and who is in the company (Directory). It must be searchable and exportable. HR can keep a position master with vacant seats. HR can propose a reporting-line change by drag-and-drop, and the change takes effect only after approval. All changes are logged. Point-in-time snapshots can be saved and viewed.

Assumptions:
- A1. The tab stays at `/dashboard/hr/org-chart` (HR › Org Chart).
- A2. Payroll stays in ADP and no money data is stored (project_hr_scope). Positions carry no salary or budget.
- A3. The ~300-person scale is the design size. 1,000 people must still work.
- A4. Dates display as dd-mm-yyyy, times in IST.

Core-flow placement: HR master data. It is not a step of Customer → … → Finance. Every approval in those modules routes through "Requester's reporting manager" or "department head" (approval_engine `_resolve_rule`), so a wrong reporting line misroutes approvals across HR, Procurement, Design and others. Upstream: Employees master, Departments, Designations and Grades, Lifecycle (joiners, movers, leavers). Downstream: the approval engine, HR leave, expense, travel and regularisation routing, task team scope, department-head rules.

## 1. What exists today (verified in code)

- Page `frontend/src/app/dashboard/hr/org-chart/page.tsx`: an indented tree, search, a department filter, Expand/Collapse all, a "No reporting line" list, and a team-size pill. The tour is `lib/tour/configs/hrOrgChart.ts`.
- API `GET /hr/employees/org-chart` (`routes/employees.py`), gated by `require_hr_tab(("org_chart","me"))`. It returns `HrDirectoryEntry` rows (id = users.id, name, employee_code, designation, department, branch, manager_id, photo) and `root_ids`.
- Service `services/employees.py::directory_entries/org_chart`:
  - It starts from `User` rows only: active, tenant domain, no shared mailboxes, not exited.
  - HR records with no login (profile.user_id NULL) are NOT included. This is a defect against "people included".
  - A manager who is not in the list turns the person into a root silently.
  - Loops are broken silently.
- Permission registry: `hr › org_chart` has actions `view` only. There are no org_chart features.
- Reporting-line storage:
  - Account holder: `User.reporting_manager_id` is the single source of truth.
  - No-login person: `HrEmployeeProfile.reporting_manager_id` (a users.id, set when the supervisor has a login) and `reporting_profile_id` (the supervisor's HR record).
  - Department, designation, grade, plant and work site live on `HrEmployeeProfile`.
- Existing helpers to reuse:
  - Loop and self checks: `employees.validate_manager`, `resolve_supervisor`, `lifecycle.ensure_not_self_manager`.
  - Pending-approval reroute: `lifecycle.reroute_pending_requests` (leave, regularisation, travel, expense, plus engine steps via `approvals.reroute_requester_steps`).
  - Dated org history: `HrEmployeeAssignment` (`record_slice`, `apply_slice`, `as_of`), keyed by user_id and therefore account holders only.
  - Scheduler: APScheduler in `main.py` (hr_lifecycle_apply at 00:30 IST).
  - Audit: `core.audit.record_audit`. Security alert: `alert_security(ORG_CHANGE)`.
- Writers of the reporting line today (8 paths, none with approval): Employee form upsert, Department "Reports to" screen, Lifecycle (3 places plus leaver handover), Assignment apply, workforce_link, Azure sync, login sync. Only the Employee form, Lifecycle and Assignment apply reroute pending requests. The Department screen does not.

## 2. Challenges to the brief (what is wrong or non-standard)

1. **Identity.** A node keyed by `users.id` cannot represent a worker with no login. Use a person key: the HR record if one exists, else the user.
2. **Approval is bypassable.** Four existing screens change the manager directly. The owner's "approval first" is only true for the chart unless those screens go through the same service (open point O-1).
3. **Engine fails open.** All workflows are OFF by default and an OFF workflow auto-approves at once. A reporting change would then apply with no approval. Fix: refuse to propose while the workflow is off (AC-45).
4. **Position versus designation.** A designation is a job title class (HrDesignation master). A position is one numbered seat with a reporting place. Position title must come from the designation master, not free text.
5. **Two sources of truth.** If both person-manager and position-parent are editable, they drift. Section 7 fixes one rule.
6. **"FY in the header"** has no meaning for a point-in-time structure. Show "As of dd-mm-yyyy". Show the financial-year label only when Company financial-year data exists.
7. **PDF/PNG export** versus "generated documents are Word-first": a chart picture is not a document. Keep PNG/PDF and flag to the owner.
8. **Stale memory** project_reporting_hierarchy (2026-11-03: "do not couple to HR leave/claims"). The code and this brief do reroute pending requests. Confirm and update that memory.
9. **Change log completeness** needs one service for all writers (section 12).
10. **Dependencies.** React Flow, ELK, image and PDF export libraries are not installed.

## 3. Scope

In scope, Phase 1 (read-only):
- Unified person data contract.
- Hierarchy view (zoom, pan, expand and collapse, highlight team, focus team).
- Employee cards and a right-side profile panel.
- Department view and Directory view.
- Search, filters, header counts.
- Export of the current view to PNG and PDF.
- States, performance, permissions registered.

In scope, Phase 2:
- 2a: position master, vacancies, back-fill from current people.
- 2b: central reporting-line service, reporting-change requests (drag-and-drop) through the approval engine, pending-request reroute on apply, change log, approval email details, notifications.

In scope, Phase 3: snapshots (automatic monthly plus manual), snapshot list and read-only history viewer.

Out of scope:
- Salary, budget and payroll data.
- Recruitment pipeline or candidate names on vacancies.
- Multi-seat positions (headcount above 1).
- Dated (future) effective reporting changes. Use Lifecycle › Transfer.
- Comparing two snapshots side by side.
- A dotted-line or matrix reporting line.
- Editing employee personal data from the chart.
- The Android app (whole-ERP native work is separate).
- Changing the R&D calculators.

Recommended re-cut (Open points 7 and 8): the central reporting-line service and the log table land at the start of Phase 2b, before drag-and-drop. Phase 1 shows no drag handle.

## 4. Actors, roles and permissions

| Actor | Who | What they do |
|---|---|---|
| Viewer | Every employee holding `hr:me:view` or `hr:org_chart:view` | View all three views, search, export, open the profile panel (non-HR subset), view vacancies and snapshots |
| HR editor | Roles ticked for the features below | Manage positions, assign people, propose reporting changes, save snapshots, see HR details and the change log |
| Approver | Named by workflow `hr.org_reporting_change` (default: any one Partner, `is_partner`) | Approve, reject or return a request |
| Admin | Portal admin | Configures roles and the workflow, may Reassign an approver. An admin never approves by being admin (project_admin_not_approver) |
| Subject | The person whose line changes | Cannot approve or propose their own change. Gets a notice when it is applied |

Permission tree (module → tab → feature → action). Tab: HR & Admin › Org Chart. Tab actions become view, create, edit, delete, approve, reject, export (today: view only).

| Feature (key) | Kind | Actions and inheritance | Default |
|---|---|---|---|
| (tab) | view | `view`; the page also accepts `hr:me:view` (as today) | Every employee keeps access |
| `export` | action | `export` inherits tab `view` | Everyone who can view |
| `positions` | subtab | `view` inherits tab `view`; `create` and `edit` inherit tab `edit`; `delete` inherits tab `delete` | Vacancies visible to all; edit by tick only |
| `reporting_change` | action | `create` (propose, cancel own) inherits tab `create`; `approve` and `reject` inherit tab `approve` and `reject` | By tick only |
| `snapshots` | subtab | `view` inherits tab `view`; `create` inherits tab `create`; `delete` inherits tab `delete` | View for all; save by tick |
| `change_log` | subtab | `view` inherits tab `edit` | HR only |
| `hr_details` | sensitive | `view` inherits tab `edit` | HR only |

Rules:
- Nobody holds tab edit, create or approve today, so no role gains write power automatically (deny by default). The owner ticks them in Role & Permissions.
- `hr_details` unlocks grade, joining date, employment type and status, "No HR record" and "No portal login" markers, the link to the full employee record, and drift badges.
- Data scope: the chart is org-wide by owner decision, because it carries no PII. The change-log and request lists show only the proposer's own requests plus all for holders of `change_log:view`.
- Server enforces every action (the matrix tick decides, no hidden second gate). The UI hides buttons the server would refuse.
- The page gate stays `require_hr_tab(("org_chart","me"))`. Verify the Standard access role holds `hr:me:view`. If not, the migration grants `hr:org_chart:view` to it so "every employee" is true.

## 5. People on the chart (decisions)

Included:
- Account holders: active, tenant domain, not shared mailboxes (the same `people_filter` as today), with or without an HR record.
- HR records without a login: every one not exited. Today's chart drops them, which is a defect.
- Statuses onboarding, active and notice are included. Onboarding and notice get a small badge (HR-only badge on notice).

Excluded: exited, deactivated accounts, shared mailboxes.

Contract labour (`worker_type = contract`, a contractor's worker) is hidden by default in Hierarchy and Department views and visible in Directory under the people-type filter. Justification: not on our establishment, and counting them inflates headcount and levels. The header shows "+N contract labour"; clicking includes them. Factory, housekeeping, pantry and office staff are included as employees. A fixed-term contract employee (`employment_type = contract`) is an employee and is included.

Reporting edges (parent of a person):
- Account holder: `User.reporting_manager_id`.
- No-login person: `reporting_manager_id` if set, else the supervisor's HR record via `reporting_profile_id`.
- A manager who has exited: the person shows as a top-level card. Non-HR see no badge; HR see "Manager left".
- Existing loops: break for display, and list in the HR data-check panel.

## 6. Header, counts and definitions

Header: organisation name (Company), "As of dd-mm-yyyy" (or "Snapshot of …"), clickable count chips (every chip filters or switches the view on click, toggling).

- **Employees** = included people (contract labour excluded unless included). Click → Directory.
- **Departments** = active departments with at least one included person or active position. A person with no department is not a department. Click → Department view.
- **Levels** = depth of the reporting tree. A person with no manager (a root) is Level 1, and everyone else is the manager's level + 1. Levels is the largest level among people attached to a tree. People with no manager and nobody reporting to them are listed under "No reporting line" and do not count as a level. Vacant cards are not counted.
- **Vacancies** (Phase 2) = active, unfilled, not frozen positions. Click filters to vacant cards.
- **Pending changes** (Phase 2) = open reporting-change requests the viewer may see. Click → pending panel.

## 7. Views and behaviour

### 7.1 Hierarchy
- Zoom and pan; fit-to-screen; mini-map when more than 100 cards; layout runs in a worker. The chart starts open to Level 2.
- Card chevron and double-click expand or collapse a team. "Expand all", "Collapse all", "Expand to level N".
- Click a card: selects it and opens the profile panel. The selected card's chain up is highlighted, direct reports are ringed, and indirect reports are tinted. Everything else dims.
- "Focus on this team" re-roots the view on that person with a breadcrumb "Whole company › Name". The panel lists direct reports (n) and total team (m).
- Search matches get highlighted, the view zooms to the first match, Enter steps to the next, and the match count shows.
- Pending-change badge on a card whose subject has an open request. The chart itself does not move until approval.
- Phase 2: vacant cards drawn dashed under the nearest filled ancestor position's holder.
- Phase 2, HR with `reporting_change:create` only: a drag handle. Drop a card on another card → the propose sheet (7.4).
- Keyboard: cards are focusable. Enter opens the panel and Space toggles the team. The Directory view is the accessible alternative.

### 7.2 Department
- One container per department: the head(s) from the Department master (`head_user_id`, `secondary_head_user_id`, `additional_head_user_ids`) marked "Head", then members as cards, with the manager line drawn only among members of that department.
- A member whose manager is in another department shows a chip "Reports to Name · Dept". Membership never changes reporting. They are separate things.
- Single click selects the department (panel: heads, headcount, vacancies, plant). Double-click toggles expand or collapse.
- People with no department go to a "No department" container, not counted in the header.

### 7.3 Directory
- A table with default sort by Work ID ascending (blanks last). Columns: photo and name, Work ID, designation, department, plant, manager, direct reports, (Phase 2) position code.
- One FilterMenu button (department, plant, people type, no reporting line, vacant). One shared search box. The same panel opens on row click. The default view is not paginated at 300 rows and uses TableScroll.

### 7.4 Profile panel (right side)
Everyone sees: photo, name, Work ID, designation, department, plant, work site, manager (clickable), direct and total team counts, team list, work email (account holders; not in `PII_FIELDS`), "Pending change" notice, (Phase 2) position code and title.
HR with `hr_details:view` also sees: grade, date of joining, employment type, employment status, probation, markers ("No HR record", "No portal login", "Manager left", "Not in line with position"), the last 5 changes (if `change_log:view`), and the button "Open full record" (`recordPath('/dashboard/hr/employees', …)` or `/workers`).
Never shown to anyone on the chart: any field in `employee_profile.PII_FIELDS` (gender, date of birth, father's name, blood group, marital status, personal email and phone, emergency contact, addresses, PAN, Aadhaar, UAN, ESIC, family members), and no phone numbers.
The panel closes only with its X button. Clicking another card switches it; clicking the canvas does not close it.

### 7.5 Export
PNG and PDF of the current view as shown: the expanded or collapsed state and any filter. The file includes a header (organisation, view name, "As of" date or snapshot date, filter text). The file name is `org-chart-<view>-<yyyy-mm-dd>`. Requires `export:export`. An audit event is written for each export. Export is client-side (lazy-loaded libraries), A3 landscape for PDF.

## 8. Data

### 8.1 Person node (API contract, Phase 1; read-only, built from existing tables)
| Field | Type | Req | Source | Why |
|---|---|---|---|---|
| `person_key` | string | Y | "p{profile_id}" or "u{user_id}" | One stable node id for users with and without HR record and for people with no login |
| `user_id`, `profile_id` | int, nullable (with signed `_ref`) | one at least | User, HrEmployeeProfile | Links to the full record; signed refs because page URLs never carry raw ids |
| `name`, `employee_code` | string | name Y | User.name / profile.full_name | Card and search |
| `designation`, `department`, `branch`, `work_site` | string | N | HrDesignation, Department, Branch, HrWorkSite | Card and filter |
| `manager_key` | string | N | Section 5 edges | Draws the line |
| `worker_type`, `employment_status` | string | Y | profile | Contract-labour toggle and badges |
| `photo_url` | string | N | User.profile_photo_url | Avatar |
| `grade` and the HR markers | | N | profile | Returned only when the viewer holds `hr_details:view` |
| `position_ref` | | N | Phase 2 | Link to the position |

Response also carries: `generated_at`, `org_name`, counts, `reporting_change_enabled` (boolean with reason), departments list (with heads), (Phase 2) positions and pending changes.

### 8.2 Position (`hr_positions`, Phase 2a). Single incumbent; vacancy is derived, not stored.
| Field | Type | Req | Source | Why |
|---|---|---|---|---|
| `id`, signed ref | int | Y | system | Stable record |
| `position_code` | string "POS-0001" | Y, unique, never reused | system number series | Stable key for the log, snapshots and search |
| `designation_id` | FK HrDesignation | Y | Designation master | The title. No free text, and no second title list |
| `department_id` | FK Department | Y | Department master | Planned home of the seat |
| `branch_id` | FK Branch (plant) | Y | Plant master | Department is picked within a plant (existing rule `_check_department_plant`) |
| `work_site_id` | FK HrWorkSite | N | Work sites | Seats at customer yards |
| `grade_id` | FK HrGrade | N | defaults from the designation's grade | Seniority band; HR-only on the chart |
| `reports_to_position_id` | self-FK | N (null = top) | position master | The planned structure. Loops refused. Several tops are allowed (Partners) |
| `status` | active / frozen / closed | Y | HR | Frozen = vacant but not to be filled (excluded from the vacancy count). Closed = retired, hidden, kept in history |
| `opened_on` | date | Y | system | Anchor for "vacant since" |
| `note` | text | N | HR | Internal context (HR only) |
| `lock_version` | int | Y | system | Two HR editors do not overwrite each other (same pattern as the profile, 409) |
| `created_by_id`, `updated_by_id`, timestamps | | Y | system | Audit |

Holder: new nullable column `hr_employee_profiles.position_id`. Unique, so one person per position. Cleared automatically when the person exits. "Vacant since" = the holder's exit or vacate date, else `opened_on`.
Considered and rejected: salary or budget (payroll in ADP), cost centre (belongs to the person's assignment), multi-seat headcount (open point O-6), job description file (later).

### 8.3 Reporting-change request (`hr_org_change_requests` + `hr_org_change_lines`, Phase 2b)
Header:
| Field | Type | Req | Why |
|---|---|---|---|
| `request_no` "RCH-YYYY-NNNN" | string | Y | Reference shown in approvals, email, log |
| `proposed_by_id`, `proposed_at` | | Y | Who and when |
| `reason` | text | Y, min 10 characters | Approvers decide on a reason; it lands in the log |
| `status` | pending / returned / approved_applied / rejected / cancelled | Y | State machine, section 9 |
| `approval_request_id` | link | Y | Central engine request |
| `impact` | JSON | Y | Frozen preview (pending requests to move, team size) for the approver |
Line (1 to 50 per request):
| `subject_person_key`, `from_manager_key`, `to_manager_key` (nullable = no manager) | | Y | What changes. From is captured to detect a stale proposal |

### 8.4 Change log (`hr_org_change_log`, append-only, Phase 2b)
`occurred_at`, `event_type` (reporting_changed, position_assigned, position_vacated, position_created, position_moved, position_frozen, position_closed), `subject_person_key` and display name and Work ID, `before` and `after` (manager or position), `source` (org chart request, HR record edit, Lifecycle, Department screen, Assignment, Azure sync, login sync, back-fill), `request_no` (link), `reason`, `proposed_by`, `decided_by`, `decision_comment`, `pending_requests_moved` (count), `actor_id`. No update or delete endpoint exists for the log.

### 8.5 Snapshot (`hr_org_snapshots`, Phase 3)
| Field | Type | Why |
|---|---|---|
| `id`, signed ref | | Link |
| `kind` auto / manual; `period` "YYYY-MM" (auto only; unique) | | Idempotent monthly job |
| `label` | string; required for manual | Humans recognise it ("Before April re-org") |
| `taken_at`, `taken_by_id` (null for auto) | | Audit |
| `payload` JSON | | Full structure: every included person (key, name, Work ID, designation, department, plant, grade, worker type, manager key, position code), every position incl. vacant, departments with heads, counts. NEVER any `PII_FIELDS` value, and no photo URL |
| `person_count`, `vacancy_count` | int | List display |
Immutable: no edit. Auto snapshots cannot be deleted. A manual one is deletable only by a holder of `snapshots:delete` who created it.
Retention: keep all (about 12 per year, well under 1 MB each at 300 people). No auto-purge. Revisit at 5 years.

## 9. Workflows and states

### 9.1 Position
active ⇄ frozen → closed (closed is final). Vacant is derived.
- Create: HR (`positions:create`). Edit: HR (`positions:edit`).
- Assign person to a vacant position: HR, direct (no approval), audited. A person who already holds another position is moved, and the old position becomes vacant.
- If the holder's actual manager differs from the position's parent holder, the person is flagged "Not in line with position" (HR). The panel offers "Align reporting line", which opens a reporting-change request. Nothing is changed silently.
- Move a vacant position under another: HR direct and logged (nobody's approver changes).
- Move a FILLED position's parent: converts to a reporting-change request for the holder.
- Close: refused while filled or while it has active child positions (error names them).
- Delete: only if never held and without children; else Close.

### 9.2 Source-of-truth rule (reporting versus positions versus departments)
| Concern | Truth | Used for |
|---|---|---|
| Who approves a person | Person's manager (`User.reporting_manager_id`; no-login: profile fields) | Approvals, task team, reroute |
| Planned structure and vacancies | Position `reports_to_position_id` | Vacant cards, drift flags, planning |
| Department membership | `HrEmployeeProfile.department_id` | Grouping in Department view only |
Hierarchy lines come from the person's manager. A vacant card hangs under the holder of the nearest filled ancestor position. The reporting line is never derived from the position (rejected: the approval engine and all HR routing read the User field; a vacant parent would leave nobody to route to). A position's department differing from the holder's department is a soft warning, not a block.

### 9.3 Reporting-change request
States and transitions:
| From | To | By | How |
|---|---|---|---|
| (new) | pending | HR editor with `reporting_change:create` | Submit through the approval engine |
| pending | approved_applied | Named approver | Engine decision, final stage |
| pending | rejected | Approver | Engine decision with comment |
| pending | returned | Approver | Engine decision; proposer gets Teams "returned for changes" |
| returned | pending | Proposer | Edit and resubmit (new engine revision) |
| pending / returned | cancelled | Proposer or an authorised canceller | Engine cancel |

- Workflow key `hr.org_reporting_change`, module hr, tab org_chart, feature `reporting_change`. Default stage "Director": rule `partner` (any one Partner, the top approval). Admins may add stages, a department-head stage, escalation or delegation in Organization › Approval Workflows. Roles only identify approvers. One workflow serves this document type.
- Four-eyes: the proposer and every subject are excluded from approving (`exclude_user_ids`). An admin cannot approve.
- Fail closed: if the workflow is switched off, proposing is refused (AC-45).
- Apply rules, in one transaction when the final stage is approved:
  1. Re-validate (stale proposal, loop, exited or inactive subject or new manager). If invalid, the approval is refused with the real reason (`validate_decision`), and the approver may return or reject it.
  2. Set the new manager for each line.
  3. Record an assignment slice (source "org_chart") for account holders. No-login people have no slice and are written directly.
  4. Call `reroute_pending_requests` for each account-holder subject.
  5. Move the subject's position under the new manager's position if both hold positions. If the new manager holds none, the position stays and the subject is flagged out-of-line.
  6. Write the change-log row and audit events.
  7. Notify (bell) the subject, the old manager, the new manager and the proposer. Teams only for the approval request and reminders, per the notification rule.
- Pending approvals on apply: the subject's own pending leave, regularisation, travel and expense approvals move from the old manager to the new one. If the new manager is none, they go to the HR queue. The subject's reportees are not affected (they still report to the subject).
- Loop and self prevention (client and server): a card cannot be dropped on itself or on its own team (descendants). A proposer who is not an admin cannot name themself as the new manager, and cannot change their own line (same rule and wording as `ensure_not_self_manager`). The new manager must be active. For an account holder, the new manager must have a portal login because approvals go to them.
- One open request per person (409 naming the existing reference).

### 9.4 Snapshot
Auto: the daily 00:30 IST scheduler job creates the current month's snapshot if it does not exist (unique `period`), so a missed 1st is caught up on the next run. The label is "Month YYYY (auto)". Failure: bell to HR editors, audit event, no Teams. Manual: HR with `snapshots:create` and a label. View: read-only with a banner "Snapshot of dd-mm-yyyy. Read-only." No drag handle, no propose, no position edit while a snapshot is open.

## 10. Acceptance criteria

### Phase 1: view
1. Given an employee holding `hr:me:view`, When they open HR › Org Chart, Then the Hierarchy view loads with cards and the payload contains no `PII_FIELDS` key and no grade.
2. Given a user with the HR app but neither `hr:org_chart:view` nor `hr:me:view`, When they call the chart API, Then 403 says "You don't have access to HR › Org Chart. Ask an admin to grant 'View' in Users › Permission Matrix."
3. Given a user with no HR app, When they request the chart, Then 403 says the HR & Administration module is not assigned and to ask an admin; the nav tab is hidden.
4. Given 200 account holders (some without an HR record) and 20 no-login records, plus 5 exited and 3 deactivated people, When the chart loads, Then it returns 220 people and none of the 8 excluded.
5. Given 14 people with worker type contract labour, When the chart loads, Then they are hidden and the header shows "+14 contract labour"; clicking it includes them; Directory shows them under the people-type filter.
6. Given a tree of depth 4 with a no-manager person who has no reports, When the header renders, Then Levels = 4 and the loner is under "No reporting line" and does not add a level.
7. Given two people whose managers form a loop in the data, When the chart loads, Then it renders without error and lists the loop in the HR data-check panel only.
8. Given a person whose manager exited, When a non-HR viewer opens the chart, Then the person shows as a top-level card with no badge; an HR viewer sees "Manager left".
9. Given a card, When rendered, Then it shows photo (or initials), name and Work ID, designation, department, plant, and direct and total team counts, and no other personal data.
10. Given a viewer clicks a card, When the panel opens, Then a non-HR viewer sees only the fields in 7.4 "Everyone sees", and an HR viewer with `hr_details:view` also sees the HR block and "Open full record".
11. Given a card is selected, When highlighting applies, Then the manager chain is highlighted, direct reports are ringed, indirect reports tinted, and others dimmed; the panel counts equal the actual descendants.
12. Given the chart is open to Level 2, When the user clicks the chevron or double-clicks a card, Then that team expands or collapses in under 300 ms; "Expand all", "Collapse all" and "Expand to level 3" work.
13. Given the user selects "Focus on this team", When applied, Then the view shows only that person and their total team with a breadcrumb; clicking "Whole company" restores it.
14. Given the user types "weld", When matches exist, Then matches are highlighted, the match count shows, the view zooms to the first match and Enter steps through; with no match, "Nobody matches your search." shows.
15. Given the FilterMenu, When the user filters by department and plant, Then only matching people plus their manager chain show; each header count chip toggles its filter.
16. Given the Department view, When it loads, Then each department shows head(s) marked "Head"; a person whose manager is in another department shows the chip "Reports to Name · Dept"; double-click toggles a department.
17. Given the Directory view, When it loads, Then rows are sorted by Work ID ascending with blanks last, and the filters and search match the other views.
18. Given a user with `export:export`, When they choose PNG or PDF, Then the file contains the header (organisation, view, "As of" date, active filter) and the current expanded state, is named `org-chart-<view>-<yyyy-mm-dd>`, and an audit event is written. Given a user without export, Then the Export control is not shown and the API refuses with a plain message.
19. Given the data is loading, When the page opens, Then a skeleton shows. Given no people, Then "No people to show yet." Given all people lack reporting lines, Then "No reporting lines are set yet" with a CTA for HR only. Given the API fails, Then the real reason and a Retry button show (never a generic message).
20. Given 300 seeded people, When the page loads with warm API, Then first paint of the chart is under 2 s, API p95 under 600 ms, and one request returns all data (no per-card requests).
21. Given a user with department-only data access, When they open the chart, Then they still see the whole chart (the chart is exempt from data scope by owner decision).
22. Given the URL `?person=<signed ref>`, When it opens, Then the card is selected; a hand-edited ref shows the "invalid link" message; no raw id is in any URL.
23. Given Phase 1 only, When an HR user views the chart, Then no drag handle or edit tool appears.

### Phase 2a: positions and vacancies
24. Given an HR editor with `positions:create`, When they save a position with designation, department and plant, Then it gets the next code POS-nnnn that is never reused, and it appears as a vacant card.
25. Given a missing designation, department or plant, When saving, Then 422 names the missing field and where to set it.
26. Given a department that belongs to another plant, When saving, Then 422 says which plant the department belongs to and to change one of them.
27. Given a position placed under its own descendant, When saving, Then 422 shows the chain and refuses.
28. Given a person already holds POS-0012, When HR assigns them to POS-0020, Then a ConfirmDialog says POS-0012 becomes vacant; on confirm, POS-0012 is vacant and the log records both events.
29. Given an exited or deactivated person, When assigning, Then 422 says they have exited and to pick someone who still works here.
30. Given a holder exits through Lifecycle, When the exit completes, Then their position becomes vacant with "vacant since" = exit date and appears as a vacant card.
31. Given a frozen position, When counted, Then it is not in the Vacancies count; assigning into it is refused until it is unfrozen.
32. Given a filled position or one with active children, When Close is attempted, Then it is refused and the message names the holder or the children.
33. Given a position that was ever filled, When Delete is attempted, Then it is refused with "Close it instead".
34. Given two HR editors open the same position, When the second saves after the first, Then 409 says who changed it and when.
35. Given a user without `positions:create/edit`, When they call the API, Then 403 names the permission; the UI hides "Add position".
36. Given a vacancy, When any viewer opens its card, Then it shows title, department, plant, "Vacant since dd-mm-yyyy (N days)" and the reports-to name, with no candidate data and no grade (grade only with `hr_details:view`).
37. Given a person's actual manager differs from the holder of their position's parent, When HR opens the panel, Then it shows "Not in line with position" and an "Align reporting line" button; non-HR see nothing.
38. Given the back-fill is run twice, When completed, Then the second run creates no duplicates; people lacking designation or department are listed and skipped; contract labour gets no position.

### Phase 2b: reporting change
39. Given HR with `reporting_change:create` drags card A onto B, When the propose sheet opens (portal, closes only by Cancel or X), Then it shows A, current manager, new manager, impact ("N pending requests will move; A's team of M moves with A"), and a required reason.
40. Given an empty or too short reason, When submitting, Then 422 says "Enter the reason for this change (at least 10 characters)."
41. Given B is in A's own team, When dropping, Then the drop is blocked client-side and, if sent by hand, refused server-side with the chain "B → … → A".
42. Given a non-admin proposer names themself as the new manager or proposes their own line, When submitting, Then 403 with the existing "cannot make yourself … reporting manager" wording and who to ask.
43. Given the proposed manager equals the current one, When submitting, Then 422 says the person already reports to them.
44. Given the new manager is exited or deactivated, When submitting, Then 422 says so and to pick an active person.
45. Given the workflow `hr.org_reporting_change` is switched off, When anyone proposes, Then 422 says approvals for reporting changes are off and to ask an admin to switch them on in Organization › Approval Workflows; the page payload `reporting_change_enabled=false` disables drag and shows an admin banner. No change is ever applied without an approval.
46. Given the workflow resolves no approver, When submitting, Then the engine's 422 reason is shown unchanged.
47. Given a valid proposal, When submitted, Then RCH-yyyy-nnnn is created, status pending, every active Partner except the proposer and the subject gets bell, Teams and email with the details (subject, from, to, reason, impact, proposer) and Approve/Reject links via the confirm page; the chart is unchanged and A shows "Change pending".
48. Given an approver without the `reporting_change:approve` tick, When they decide, Then 403 names the permission. Given a portal admin who is not a named approver, Then they cannot approve and may only Reassign approver.
49. Given an approver approves, When applied, Then in one transaction: the manager is updated; an assignment slice with source "org_chart" is recorded (account holders); the position parent is moved if applicable; the log row and audit events exist; and the subject, old manager, new manager and proposer receive bell notices.
50. Given the subject has a pending leave, expense, travel or regularisation approval with the old manager, When the change applies, Then each moves to the new manager (rows and engine steps); with no new manager they go to the HR queue; the moved references are in the audit summary.
51. Given the subject has reportees, When the change applies, Then the reportees still report to the subject.
52. Given the subject's manager changed (by another path) or a loop now exists or someone exited since the proposal, When the approver clicks Approve, Then the approval is refused with the real reason and the request stays pending for return or reject.
53. Given the approver rejects, When done, Then nothing changes, the proposer gets a bell notice with the comment, and a new request may be raised.
54. Given the approver returns it, When done, Then the proposer receives bell, Teams and email "returned for changes", edits and resubmits (new revision).
55. Given the proposer cancels a pending request, When confirmed, Then status is cancelled, the badge disappears and the chart is unchanged.
56. Given a request with lines for A and B, When a line is invalid at apply, Then nothing is applied (all or nothing) and the reason names the line.
57. Given a second open request for the same person, When proposing, Then 409 names the existing RCH reference.
58. Given HR changes the Reporting Manager on the Employee form (or the Department screen, Lifecycle, Assignments), When saved, Then a change-log row exists with the matching source and the same loop and self checks apply (see O-1).
59. Given a viewer without `change_log:view`, When they request the log, Then 403 names the permission. Given a holder, Then they see: date, event type, person, before to after, source, request link, reason, proposer, approver and comment, requests moved. There is no endpoint that edits or deletes a log row.

### Phase 3: snapshots
60. Given HR with `snapshots:create`, When they save a snapshot without a label, Then 422 asks for a label; with a label it is saved and listed with date, kind, label, creator and counts.
61. Given the 1st of the month at 00:30 IST, When the job runs, Then one auto snapshot "Month YYYY (auto)" exists; running it again the same month creates none; if the 1st was missed, the next run creates it.
62. Given the job fails, When it ends, Then HR editors get a bell notice with the reason, an audit event exists, and no Teams message is sent.
63. Given a snapshot payload, When inspected, Then it contains none of the `PII_FIELDS` values and no photo URL.
64. Given a snapshot is open, When viewing, Then a banner reads "Snapshot of dd-mm-yyyy. Read-only.", and drag, propose, position edit and Save snapshot are disabled; export still works and its header shows the snapshot date.
65. Given a person is renamed, moved or exits after the snapshot, When the snapshot is opened, Then it still shows the old state.
66. Given an auto snapshot, When Delete is attempted, Then it is refused; given a manual one, Then only a holder of `snapshots:delete` who created it may delete it.
67. Given a hand-edited snapshot ref, When opened, Then the "invalid link" message shows.
68. Given 300 people, When a snapshot opens, Then it renders in under 2 s and the stored payload is under 1 MB.

### General
69. Given any failure, When shown, Then the message gives the reason and how to fix it (no "Something went wrong"); no `window.confirm/alert/prompt` is used; every popup uses a portal and closes only by Cancel or X; create forms use `useFormDraft` with `DraftBanner`; double submission is blocked by the idempotency key.
70. Given Role & Permissions, When the registry is deployed, Then the HR › Org Chart features appear; existing roles keep today's view access; an HR role without the new ticks cannot propose, edit positions or see the log; the CRM tour is not affected and `hrOrgChart.ts` is rewritten to the new page.

## 11. Dependencies, impacts, migration

- New npm packages (verify licence and size; lazy import): `@xyflow/react` (React Flow), `elkjs` (layout in a worker), `html-to-image`, `jspdf`. Read the Next.js 16 docs first.
- Backend: new `hr/models/org_chart.py`, `hr/services/org_chart.py`, `hr/routes/org_chart.py`, `hr/org_chart_mail_lines.py`. Suggested API: `GET /hr/org-chart`, positions CRUD plus assign, freeze and close, changes (propose, list, get, cancel; decisions through the central approval endpoints), `GET /hr/org-chart/log`, snapshots (list, create, get, delete). Keep `/hr/employees/org-chart` working until the frontend switches.
- Register: transaction type `hr.org_reporting_change` through `register_hr_type`; notification events (kind approval for the request, results bell); permission features in `core/features/hr.py` and tab actions in `permission_registry.py`; an approval-email lines provider; the scheduler job in `main.py`; audit entries.
- Migration: new tables, `hr_employee_profiles.position_id` (unique, nullable), number series for RCH and POS, `ASSIGNMENT_SOURCES` gains "org_chart". Seed the workflow row (default stage Partner). Verify that no migration conflicts with the duplicate revision `b3d9f1a7c5e2`. Do not run `alembic upgrade` on prod without the owner.
- Back-fill: one position per included person (not contract labour), parent = the manager's position, run once after HR reviews a dry-run list. Idempotent.
- Impacted modules: HR Employees (position column, markers), Lifecycle (exit clears position; mover calls the service), Approvals (new type), Organization › Department (should call the service), Assignments, My Approvals, Teams notifications.
- Audit events: org_position_created/updated/frozen/closed/assigned/vacated; org_change_proposed/returned/approved/rejected/cancelled/applied/apply_refused; org_snapshot_created (auto/manual)/deleted; org_chart_exported.
- Notifications: Teams only for approval steps and reminders. Results (applied, rejected, snapshot failure) are bell. Approval email shows the details in AC-47.

## 12. Central reporting-line service (Phase 2b)
One function applies a reporting change (loop check, self rule, set, slice, reroute, position move, log). These writers must call it or log through it: Employee form upsert, Department "Reports to", Lifecycle (move, joining, completion, leaver handover), Assignment apply, workforce_link. Azure sync and login sync respect `org_fields_locked` and are logged with source "sync".

## 13. Risks and conflicts with recorded decisions
- Conflict: project_reporting_hierarchy (2026-11-03). See challenge 8.
- Consistent with: project_approval_design_principle (one workflow, roles name approvers), project_partners_top_approval, project_admin_not_approver, project_permission_tick_decides, project_feature_permissions (explicit features), project_signed_record_links, feedback_popup_close_only_buttons, feedback_filter_icon_menu, feedback_clickable_counts, feedback_table_sort_code_asc, feedback_real_error_messages, feedback_no_sap_words_in_ui, project_live_modules_only (no link to upcoming modules).
- Risks: parallel sessions editing HR files; duplicate Alembic revision; new libraries; wide refactor of the writers; engine fail-open; back-fill data quality; stale tour.

## 14. Open questions for the owner
O-1 direct-edit paths; O-2 approve tick; O-3 default approvers; O-4 contract labour; O-5 work email; O-6 multi-seat positions; O-7 mobile app; O-8 export format versus Word-first; O-9 snapshot visibility and retention; O-10 header FY.

## 15. Suggested role split (in order)
1. database: tables, `position_id`, number series, seeds, back-fill script (dry-run first); coordinate the Alembic chain and `alembic/env.py` imports.
2. backend: Phase 1 payload and permissions; then positions; then the service, requests, approval type, mail lines, log; then snapshots and the job. Tests per section 10.
3. uiux: the three views, cards, panel, propose sheet, empty and error states; check against the real screen (visual gate).
4. frontend: install packages, build the views phase by phase, wire signed refs, update the tour, run `npm run test:ui`.
5. qa: Playwright live check, the 300-person performance mark, permission and IDOR tests on the panel and request endpoints.
