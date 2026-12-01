---
doc_id: ERP-MOD-HR-001
title: HR and Administration: overview
category: Module
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators, HR team
last_verified: 2026-11-25
review_cycle: Monthly
---

# HR and Administration: overview

Version 2.0 replaces the 2026-10-07 overview. That version described a smaller module: it said the module had no Finance link, a single approver per request, one shift per person and no statutory registers. All of that has changed in the code. The old screen-by-screen file `end-to-end-overview.md` is now Deprecated (see section 10).

## 1. Purpose and place in the business flow
HR owns the people record of the company: who works here, where they sit, who they report to, when they are at work, what they hold, and what happens when they join, move or leave. In the core flow (Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance) HR is a **supporting module** under every step. Other modules read it for three things: the active person and plant, the reporting line (approval routing), and the working calendar. Finance receives approved staff expense claims. Maintenance and Service read safety and plant facts only by reference.

**ADP boundary (owner decision, 2026-09-29, recorded in the memory note "HR module scope").** The portal owns HR master data, leave, attendance, time evaluation, expense claims, safety and statutory registers. **Payroll lives outside the portal, in ADP.** The portal gives ADP the locked-period attendance and overtime CSV. It does not calculate salary, payslips, PF, ESI, professional tax, TDS, loss of pay or full-and-final settlement. Wages, contractor bills and a payroll interface are deferred.

## 2. Scope
| In scope (built, verified in code) | Out of scope or deferred |
|---|---|
| Employee master and profile with sections, masking and a dynamic form by worker category | Payroll, payslips, PF/ESI/PT/TDS returns, loss of pay, full and final settlement (ADP) |
| Workers without a work email or portal login (factory, housekeeping, contract, other) | Wages and contractor bills (deferred) |
| Dated org assignment history (department, designation, grade, plant, cost center, manager, employment type) | Recruitment pipeline and offer letters |
| Employee documents with verification (SharePoint) | Performance, appraisal, training records |
| Leave types, yearly allotment, balances, requests | Monthly leave accrual and Factories Act earned-leave computation |
| Attendance: self check-in, daily register, import, corrections, monthly summary | Geo-fenced or device check-in (web click only) |
| Shift roster, shift patterns, biometric punch import and evaluation | Direct biometric device integration (file import only) |
| Time evaluation (worked hours, short hours, late, overtime) and overtime approval | Overtime payment calculation (ADP) |
| Payroll period lock and ADP export | Automatic upload to ADP |
| Travel requests and expense claims; posting to Finance | Travel advance disbursement and settlement |
| Visitors, gate desk | Visitor badge printing and photo |
| Safety incidents, investigation, corrective actions, Form 18, accident register | Other safety tabs (permits, audits) are not in this module |
| Statutory registers: Form 12, Form 25, Form 14 as managed Word documents with Excel copy | Other statutory forms |
| Lifecycle: joining, confirmation, transfer, promotion, exit with checklists and effective dating | Exit no-dues across Store, Finance and tool crib |
| Assets issued to employees | Asset depreciation and attachments |
| Holidays, org chart, directory, dashboard, daily reminders | |

## 3. Screens and navigation
Tabs below are the navigation tabs in `frontend/src/components/hr/HrNav.tsx`, which match the Role editor tab ids (see [Permissions](../../12-reference/permissions.md), section "HR & Admin"). Settings is the gear icon next to the bell, not a tab.

| Tab (route under `/dashboard/hr`) | Purpose | Main actions |
|---|---|---|
| Dashboard (``) | Headcount, joiners, exits, leave and attendance today, pending approvals, open lifecycle events, assets issued, visitors inside, documents and probation ending, claims to pay | View, click through |
| My HR (`/me`) | Self-service: Profile (Edit My Details), Leave, Attendance, Travel, Expense Claims, My Assets, Visitors, overtime, own time evaluation | Apply leave, check in and out, request correction, raise travel and claims, claim overtime |
| Approvals (`/approvals`) | One inbox for leave, attendance corrections, travel, expense claims, overtime and checklist tasks | Approve, reject with reason |
| Employees (`/employees`) | Employee list with filters (including worker category); detail tabs Profile, Assignment history, Documents, Lifecycle, Leave, Attendance, Assets; **+ Add Employee** (account holders and workers without login) | Create or edit profile, upload and verify documents, record org change |
| Org Chart (`/org-chart`) | Reporting tree without personal data | Search, expand |
| Lifecycle (`/lifecycle`) | Events: Joining, Confirmation, Transfer, Promotion, Exit with checklists | Create, start, complete, schedule, cancel |
| Leave (`/leave`) | Requests and Balances (HR view) | Allot year, adjust balance, apply on behalf |
| Attendance (`/attendance`) | Daily register, Employee month, Monthly summary, Import, Corrections, Shift roster, Biometric punches, Payroll periods; link to Time evaluation and overtime (`/attendance/time-evaluation`) | Mark, import, generate roster, import punches, lock period, export for ADP |
| Holidays (`/holidays`) | Holiday calendar by plant | Add, bulk add, copy year |
| Assets (`/assets`) | Register, issue, return | Issue, return, change status |
| Visitors (`/visitors`) | HR: gate board and register; others: My Visitors | Pre-register, check in, check out |
| Travel & Claims (`/travel`) | Travel requests and expense claims for HR | Complete trip, mark paid |
| Safety (`/safety`) | Incident register, new incident, incident detail, accident register | Report, investigate, add corrective action, request closure |
| Reports (`/reports`) | Statutory registers per plant | Generate, open Word document, export Excel |
| Masters (`/masters`) | Designations, Grades, Shifts, Leave Types, Checklist Templates, shift patterns | Add, edit, deactivate |
| Settings (gear) | Leave sandwich rule, time evaluation and punch thresholds | Edit |

## 4. Roles and access
Authority comes from the **permission matrix tick**, by owner decision (see ADR notes in `../../11-decisions/`; memory note "Permission: tick decides"). Permission ids follow `module:tab:action`; the full catalogue is generated in [Permissions](../../12-reference/permissions.md).

| Gate | Where | Effect |
|---|---|---|
| Module gate | `require_hr_module` on every HR router (`backend/app/modules/hr/services/access.py`, wired in `main.py`) | A user without the `hr` app gets 403 on every `/hr/*` route, self-service included. The message names the fix: ask an admin to grant the "HR & Administration" app. |
| Self-service gate | `hr:me:view`, `hr:me:create`, `hr:me:edit` (`require_me_*`) | Own profile, leave, attendance, travel, claims, assets, visitors, overtime. Applying own leave needs `hr:me:create`, not `hr:leave:create`. |
| HR-team gate | `require_hr_tab(tab, action)` per route | HR-team screens need the tab and the action. A user given only some HR tabs is limited to them in the API as well as the menu. |
| Feature gate | `require_feature_action` / `can_feature` | Finer grants: statutory IDs, personal section, HR remarks, assignment history, documents, balance admin, roster, punches, payroll periods, time evaluation, claim payment, complete trip, gate desk, safety investigation, CAPA and statutory, checklist items. |
| Data scope | `employee_scope_filter`, `worker_scope_filter`, `register_scoped` in `services/approvals.py` | Own, assigned (direct reports), department, plant, multi-plant or organization, from the role's Data access column. Parties to a record (the employee, the approver, the host, the CAPA owner) keep access to their own record. |
| Segregation | In route code | Nobody decides, pays, rosters, marks attendance for or completes a lifecycle event about themselves. |
| Partner rule | `period_lock.unlock` | Only a Partner (`is_partner`) can unlock a locked attendance month; being admin is not enough. |

Approval authority: the requester's reporting manager is the routed approver and needs no HR approve grant. Anyone else needs `hr:approvals:approve` (or the request's tab action). **Admins do not approve by being admin** (owner decision 2026-11-04); they reassign.

## 5. Approvals
Five HR request types and one safety type run on the central approval engine (Organization > Approval workflows). **Workflows start switched off** (owner decision); the generated list is [Approval types](../../12-reference/approval-types.md).

| Document type (key) | Approver rule (default stage) | Setting that controls it |
|---|---|---|
| Leave request (`hr.leave`) | Reporting manager, plus holders of `hr:approvals:approve` and `hr:leave:approve` | Organization > Approval workflows |
| Attendance regularization (`hr.attendance_regularisation`) | Reporting manager, plus `hr:approvals:approve` | same |
| Travel request (`hr.travel`) | Reporting manager, plus `hr:approvals:approve` and `hr:travel:approve` | same |
| Expense claim (`hr.expense`) | Reporting manager, plus `hr:approvals:approve` and `hr:travel:approve` | same |
| Overtime (`hr.overtime`) | Reporting manager, plus `hr:approvals:approve` | same |
| Safety incident closure (`hr.safety_closure`) | Plant head or EHS approver, then a Partner | same |

Requests raised before the engine cut-over have no engine request and are decided by the old rule in `can_decide`. The record still stores `approver_id` (the manager at submission) for display. Lifecycle events, assets and visitors have no approval engine step.

## 6. Data
Number series (all yearly unless stated). Table detail is generated: [Database dictionary: hr](../../12-reference/database/hr.md) (30 tables).

| Series | Format | Table |
|---|---|---|
| Lifecycle event | `LC-YYYY-NNNN` | `hr_lifecycle_events` |
| Leave request | `LV-YYYY-NNNN` | `hr_leave_requests` |
| Attendance correction | `AR-YYYY-NNNN` | `hr_attendance_regularizations` |
| Overtime | `OT-YYYY-NNNN` | `hr_overtime` |
| Travel request | `TR-YYYY-NNNN` | `hr_travel_requests` |
| Expense claim | `EXP-YYYY-NNNN` | `hr_expense_claims` |
| Visitor | `VIS-YYYY-NNNN` | `hr_visitors` |
| Safety incident | `INC-<FY>-NNNN` (financial year, April start) | `hr_safety_incidents` |
| Asset | `AST-NNNN`, never restarts, can be overridden | `hr_assets` |
| Workforce ID | `WF-` number assigned when Workforce ID is left blank | `hr_employee_profiles.employee_code` |

Main table groups:

| Group | Tables |
|---|---|
| People | `hr_employee_profiles`, `hr_employee_assignments` (dated org slices), `user_documents` (platform table, employee documents) |
| Masters | `hr_grades`, `hr_designations`, `hr_shifts`, `hr_shift_patterns`, `hr_leave_types`, `hr_checklist_templates`, `hr_holidays` |
| Time | `hr_attendance`, `hr_attendance_regularizations`, `hr_shift_roster`, `hr_punches`, `hr_overtime`, `hr_attendance_periods`, `hr_leave_balances`, `hr_leave_requests` |
| Lifecycle | `hr_lifecycle_events`, `hr_checklist_items` |
| Admin services | `hr_assets`, `hr_asset_assignments`, `hr_travel_requests`, `hr_expense_claims`, `hr_expense_claim_items`, `hr_visitors` |
| Safety and statutory | `hr_safety_incidents`, `hr_safety_incident_persons`, `hr_safety_actions`, `hr_safety_attachments`, `hr_statutory_registers` |

### 6.1 Personal data held (factual)
| Data | Where | Handling |
|---|---|---|
| PAN | `hr_employee_profiles.pan_number` | Stored as typed (up to 20 characters). Reference for ADP. Blanked in responses unless the viewer has `hr:employees:statutory_ids:view`. |
| UAN, ESIC number | `uan_number`, `esic_number` | Same as PAN. |
| Aadhaar | `aadhaar_last4` only (4 characters) | The full Aadhaar number is never stored. Same masking as PAN. |
| Gender, date of birth, blood group, marital status, personal email and phone, emergency contact, addresses | Profile PII fields | Blanked unless the viewer has the "Personal details and contact" section grant. The employee sees their own. |
| HR remarks (`notes`) | Profile | Never shown to the employee; needs the "HR remarks" section grant. |
| ID and statutory documents (identity proof, PAN, UAN/PF, ESIC, bank, medical, police) | `user_documents`, file in SharePoint | Marked confidentiality "HR Only" automatically and hidden from the employee's My HR list. Each file has a verification status (Pending, Verified, Rejected; a rejection needs remarks). Upload limit 25 MB. |
| Visitor ID proof | `hr_visitors.id_proof_last4` | Only the last 4 characters. |
| Expense receipts, leave attachments, safety attachments | SharePoint | Streamed through the backend, never as a raw SharePoint link. |

Masking affects the response only; a save from a role without edit on a section leaves that section's stored values unchanged (`_mask`, `_drop_ungranted` in `routes/employees.py`). Every HR model is audited (`module_key="hr"`). `verify:` retention and deletion periods for HR personal data are not set in code; see Open points.

## 7. Interfaces
- API: [API reference: hr](../../12-reference/api/hr.md). The same file lists the Finance routes `/accounts/hr-claims*`.
- Notifications: [Notification events](../../12-reference/notification-events.md), group `hr`. Channels are set per role in Role > Notifications.
- Jobs: `hr_reminders` daily 09:00 IST is in [Scheduled jobs](../../12-reference/scheduled-jobs.md). `hr_lifecycle_apply` daily 00:30 IST is registered in `backend/app/main.py` (`verify:` it is not yet in the generated jobs list).

| Other module | What flows |
|---|---|
| Platform (users, sign-in) | HR reads name, email and active flag. HR writes manager, joining date, department, designation and plant mirrors, `is_active`, and clears approval flags on exit. An exited person cannot sign in and Azure sync cannot revive them (`services/exit_guard.py`). Sign-in or user sync links a waiting HR record by work email (`services/workforce_link.py`). See [Platform overview](../platform/overview.md). |
| Organization | Departments, plants (`branches`), cost centers, approval workflows, Partners flag. Plant working days drive weekly offs. |
| P2P | Exit and transfer move pending PR head approvals and assigned-buyer slots to the successor. P2P routing matches `User.department` text, which HR keeps in sync. See [P2P overview](../p2p/overview.md). |
| Finance | Approved expense claims post a journal (expense by category, employee payable) and are paid by a Finance payment voucher. Posting is fail-soft: if it fails, the claim stays approved and `posting_error` explains why; Finance retries with "Post to accounts". See [API reference: accounts](../../12-reference/api/accounts.md). |
| Maintenance, Service (ERP) | A safety incident can reference a plant machine or a customer machine. HR assets are separate from plant equipment. See [Maintenance overview](../maintenance/overview.md). |
| Projects | `projects/routes/work.py` reads `HrEmployeeProfile`. |
| SharePoint and managed documents | Employee documents, receipts, attachments; statutory registers and Form 18 are managed Word documents. |
| ADP | Manual: locked-period CSV export; wages and full and final settlement stay outside. |

## 8. Settings (gear icon)
HR > Settings uses the shared settings framework (`backend/app/modules/hr/settings.py`). Defaults for overtime follow the Factories Act, 1948.

| Switch | Default | Effect |
|---|---|---|
| Sandwich rule | Off | On: weekly offs and holidays between two leave days of one request are charged as leave. Off: only working days are charged. |
| Overtime after (minutes worked in a day) | 540 | Work beyond 9 hours in a day is overtime. |
| Overtime after (minutes worked in a week) | 2880 | Work beyond 48 hours in a week (Monday to Sunday) is overtime. The larger of the daily and weekly figure is used, never both. |
| Ignore overtime below (minutes per day) | 15 | Shorter overtime is not counted. |
| Rest interval deducted (minutes) | 30 | Deducted when check-in to check-out is over 5 hours. |
| Planned minutes for an employee without a shift | 480 | Used for short hours. |
| Punches: full day from (minutes worked) | 360 | Present when worked minutes reach this. |
| Punches: half day from (minutes worked) | 240 | Half day below full day and at or above this; less is Absent and listed as an exception. |
| Punches: ignore repeats within (minutes) | 2 | A second swipe inside this window is a duplicate. |

## 9. Known limits and deferred items
1. **No leave accrual engine.** Leave is allotted once a year by a manual "Allot year". Earned leave under the Factories Act (1 day per 20 days worked, 240-day eligibility) is not computed.
2. Attendance capture is a web click or a file import. No geo-fence, no device integration.
3. The `attendance_policy` field is stored and shown but the attendance screens do not use it yet (the field text says so).
4. Exit checks HR assets and checklist items only. Store issues, advances, Finance dues and tool-crib items are not checked and there is no no-dues certificate.
5. A manager change through a plain edit does not move pending requests; the lifecycle exit handover and a dated assignment change that applies a new manager do (`reroute_pending_requests`, `hr_approval_rerouted`). `verify:` whether a plain profile edit of the manager also reroutes.
6. Editing a holiday does not recalculate approved leave.
7. Travel advance is a number only. Approval is single stage; there are no grade-wise expense limits or per-diem. The only claim rule in code is a receipt for lines above Rs 500.
8. Azure / Microsoft 365 account disabling on exit is a manual IT task.
9. Statutory register fields not held: father's or husband's name and relay number are left for filling in Word.
10. The Form 18 and accident register screens also offer a PDF download; the Word document is the document of record.

## Open points
- verify: `hr_lifecycle_apply` missing from the generated scheduled-jobs list (`backend/app/core/jobs.py` `JOB_INFO` lists only `hr_reminders`).
- verify: retention and deletion rules for HR personal data and exited employees (no code found).
- verify: leave allotment and validation order are carried over from the previous overview; `services/leave.py` shows the pro-rating formula (joining month counts on or before the 15th) but the validation order was not re-read line by line.
- verify: role-wise screen visibility for Employees (`hr:employees` visibility entry hides list columns and restricts dropdown values per role); the exact column and dropdown lists are in `core/features/hr.py`, not re-read.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference: hr](../../12-reference/api/hr.md) · [Database dictionary: hr](../../12-reference/database/hr.md) · [Permissions](../../12-reference/permissions.md) · [Notification events](../../12-reference/notification-events.md) · [Approval types](../../12-reference/approval-types.md) · [Scheduled jobs](../../12-reference/scheduled-jobs.md)
- [Platform overview](../platform/overview.md) · [P2P overview](../p2p/overview.md) · [Maintenance overview](../maintenance/overview.md)
- [end-to-end-overview.md](end-to-end-overview.md) (Deprecated)
