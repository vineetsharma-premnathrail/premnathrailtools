# Specification: the HR record is the employee master (2026-12-05)

Status: draft for owner review. Size L. Run folder: docs/agent-runs/2026-12-05-hr-record-employee-master/
Alembic head at launch: b3e9d1f7a5c2. Protected (uncommitted, not to be touched): frontend/src/components/hr/attendance/AttendanceCalendar.tsx
Author: ba-agent (saved by the Manager; the agent is read-only).

## 0. Teaching note: why "employee master"

In an ERP, master data is the stable record that every transaction points to. The employee master is the HR record. A portal or Microsoft account is only a login, a key to the building. It is not the person. Attendance, leave, overtime, roster and payroll export must point to the person (the HR record), never to the login.

If transactions point to the login:
- anyone without a login (factory workers without email) can never have attendance;
- a person with two logins, or a changed login, splits their history;
- every Microsoft account looks like an employee.

All three problems were reported by the owner on 2026-12-05. So the design is:
1. one HR record per person;
2. an optional login attached to it, by an admin only;
3. all HR transactions keyed on the record.

## 1. Request restated and assumptions

The owner decided that the HR module (Employees list, Daily register, Employee month, Monthly summary, Org chart, pickers in HR forms) lists HR records only. A Microsoft sign-in or "Sync Azure Users" never creates an HR record, and nothing links an account to a record automatically (not by work email, not at first sign-in). Only an admin attaches or detaches an account on a record. Attendance, biometric punches, phone punches, corrections, overtime, roster, leave and the rest of HR attendance work for every record, including people with no login. A machine User ID equals the record's Employee ID. My HR is shown only to holders of the My HR permission and shows the record attached to their account.

Assumptions:
- A1. "Admin" means the portal admin (is_admin_user), not an Azure Global Admin and not a Partner by virtue of being a Partner. Admins do not approve things merely by being admin. Attach and detach are not approvals.
- A2. The Work Email on a record is contact data only. It is never used to match an account.
- A3. Phone (GPS) punches need a login, so only linked employees can self-punch. Everyone else is covered by machines or by HR entering the data.
- A4. Production holds the 82 Microsoft accounts and an unknown number of HR records. Counts must be measured before migration (verify: query both counts).

## 2. Position in the core business flow

This is a support function (HR). It feeds Production (manpower and attendance) and Finance (monthly attendance export to the external payroll system). It is not on the Customer-to-Service chain. Upstream: Organization (plants, departments), HR masters (shift, grade, designation), Company Info. Downstream: HR Approvals, Notifications, the attendance summary export, Lifecycle (joining and exit), and Safety/Assets/Travel (they also reference users: see OP-7).

## 3. Decisions relied on or reversed

- Reverses 2026-12-04 "HR records are never linked to Microsoft accounts" (workforce_link.link_pending_profile returns False; employees.NO_ACCOUNT_LINK).
- Keeps the 2026-12-04 rule that HR never creates a login or Microsoft account, and keeps the Work Email as contact data.
- Keeps: geo + eSSL attendance (machine ADMS plus web GPS punch into hr_punches; HR approves a new machine once; outside punches go to the manager).
- Keeps: HR Add Employee form (typed Employee ID, supervisor picked from HR records).
- Keeps: Org chart = Hierarchy only (manager set on the employee record).
- Keeps: RBAC deny-by-default and central approval engine; admin-only precedent (Admin reverts RFQ awards).
- Keeps: signed record links (recordPath/useRecordId), real error messages, no browser dialogs (ConfirmDialog/PromptDialog), popups via portal, form drafts and Idempotency-Key on create forms, filters behind the shared FilterMenu, clickable count chips, tables sorted by code ascending, Teams only for approvals and reminders (everything else bell).
- Check: "the matrix tick alone decides". Attach/detach being admin-only is an explicit owner decision, so it uses a hard admin check, not a matrix tick. This is written in the Role editor help text so nobody searches for a tick that does not exist.

## 4. What exists today (verified in code by ba-agent)

1. `employees.list_employees` builds a full outer join of ALL users plus all profiles, filtered by `people_filter()` (company domain and not a shared mailbox). So every Microsoft account in the company domain is listed as an employee, with `has_profile=False` and a "Create profile" link.
2. `hr_attendance.user_id`, `hr_punches.user_id`, and the leave balance/request, overtime, roster and regularization tables all hold `user_id` as NOT NULL FK to users. Unique keys are per (user_id, date) or (user_id, punched_at). Across the HR models there are 74 `ForeignKey("users.id")` columns in 17 model files (verify the exact list per table).
3. `biometric.code_map` maps machine User ID to user_id and only reads profiles where `user_id IS NOT NULL`. A punch from a no-login worker is counted as an "unlinked code" and dropped. This is the factory-worker bug.
4. `attendance.py`: `_employees()`, `active_employees()` (calendar.py) and the register, summary, lookups, summary export all iterate active Users, not records. `GET /hr/attendance/month` takes `user_id`. `/me/*` endpoints take the signed-in user.
5. `upsert_worker` handles records with no account: forces `portal_access=False`, drops `portal_role_id`, raises NO_ACCOUNT_LINK if `link_user_id` is sent. `get_worker` returns 409 for records that have an account. So there are two record pages: `employees/[id]` (by account) and `employees/workers/[id]` (by record).
6. `workforce_link.py` has validate_work_email, check_role, link and link_pending_profile (disabled). link copies join date and manager onto the User only if the User is empty, mirrors department, designation and plant onto the User, and hands over the record's documents to the account.
7. `HrEmployeeProfile.user_id` is already unique and nullable. `employee_code` is unique but nullable. `biometric_code` is unique. `reporting_profile_id` already exists.
8. My HR: `/hr/me` calls `get_profile(user.id)`. The update route already answers 404 "no HR record" when there is none (verify GET). Nav item `My HR` is `hrOnly:false` (verify whether the default role grants hr:me to everyone, see OP-6).

## 5. Scope

In scope:
- S1. HR lists and pickers read HR records only (Employees list, Daily register, Employee month, Monthly summary + export, attendance lookups, Org chart, supervisor pickers, leave/overtime/roster pickers).
- S2. Remove every path that creates an HR record from an account (Create HR Profile on the account page, "Create profile" link, Sync Azure Users and first sign-in hooks).
- S3. Admin-only attach and detach of an account on a record (new endpoints plus a "Portal account" section on the record page).
- S4. Re-key the attendance family and leave to the HR record: attendance days, punches, corrections, overtime, roster, leave balances and requests, attendance period locks. Machine ingest resolves Employee ID to a record.
- S5. My HR gated by the My HR permission; the record resolved through the attached account; clear empty state.
- S6. Migration with back-fill and a report of what could not be assigned.
- S7. One record page (by record ref), replacing the account page versus workers page split.
- S8. Audit, notifications, tests, help text.

Out of scope:
- Creating Microsoft accounts or logins from HR; password or SSO changes.
- Payroll calculation (stays in the external payroll system; only the export continues).
- Wages and contractor bills (deferred).
- Other HR modules that hold user_id (assets, safety, travel, expenses, lifecycle, org structure, visitors): inventoried in Wave 1, re-keyed in later waves (OP-7).
- R&D calculator pages. The mobile app changes only if its HR screens call changed endpoints (verify).
- Changing any role's grants silently.

## 6. Actors and permissions

| Actor | Can | Cannot |
|---|---|---|
| Admin (portal admin) | Everything HR can, plus attach/detach an account on a record. | Approve requests because they are admin. |
| HR user with HR > Employees | Create and edit records, see "Portal login: Linked / No login". | Attach or detach an account; create a login; see an account's roles. |
| HR user with HR > Attendance | Register, Employee month, Monthly summary, mark/bulk-mark, import, export, for every record in their data scope, with or without a login. | Mark their own attendance. |
| Employee with My HR permission and an attached record | My HR pages for their own record. | Anything for another person. |
| Employee with My HR permission, no record attached | My HR empty state (7.5). | Self-punch, request leave, etc. |
| Employee without My HR permission | No My HR nav item; URL/API gives 403 with a plain reason. | n/a |
| Person with no login (factory worker) | Attendance from machine punches; HR enters leave, overtime and corrections on their behalf. | Sign in, phone-punch, receive notifications. |
| Microsoft-only account (no record) | Signs in and uses other modules per role. Appears nowhere in HR. | See My HR data. |

Data scope: evaluated on the record (department, plant, reporting line), one rule for linked and no-login records (employee_scope_filter and worker_scope_filter merge). Unset scope = own + assigned, where "own" = the record attached to the viewer's account.

New permission entry: none for attach/detach (admin hard check). Help text in Role & Permissions under HR > Employees: "Linking a portal account to an employee is limited to administrators."

## 7. Screen behaviour

### 7.1 HR > Employees list
- Source: HR records only.
- Columns: Employee ID, Name, Department, Designation, Plant, Employment status, Portal login (Linked / No login), Record status.
- Filters (FilterMenu): department, plant, designation, employment status, employment type, worker type, Portal login, manager.
- Count chips (clickable toggles): Total records, Linked, No login.
- Default sort: Employee ID ascending (nulls last).
- Search: name, Employee ID, work email, attached account's email.
- Removed: "has profile" filter, "Create profile" row action.
- Row click opens the record page by signed record ref (profile id). Old account-ref links redirect to the record if attached; otherwise "This account has no HR record" (AC-9).

### 7.2 Record page (one page for every record)
- Header: name, Employee ID, status, "Portal login: Linked to <account name>" or "No portal login".
- Attendance tab reads the record.
- Section "Portal account" (controls only for admin):
  - No account: "No portal account is attached. This person cannot sign in to My HR or punch from a phone." Button "Attach portal account".
  - Attached: account name, email, active/deactivated, "My HR: yes/no". Button "Detach account".
- Attach = FormSheet popup (portal to body): searchable picker of active accounts without a record; hint if email differs from Work Email; shows earlier attendance that will move (OP-1). Closes only via Cancel or X.
- Detach = PromptDialog with required reason, stating consequences.
- HR form keeps Work Email as contact data. "Portal Access" and "Application Role" leave the HR form.

### 7.3 Daily register, Employee month, Monthly summary
- Rows = HR records not exited, linked or not. A deactivated account does not remove a still-employed record.
- Employee month takes a record ref. Viewers: the person, the reporting manager, HR in scope.
- Summary CSV: first column Employee ID; Email blank for no-login people; "Portal login" column.
- Lookups return records with profile id; display name plus Employee ID.
- Mark/bulk-mark/import work on records; import matches by Employee ID.

### 7.4 Org chart
- Nodes = HR records; edges from reporting_profile_id. No-login supervisors appear (verify HrDirectoryEntry consumers before changing the id field).

### 7.5 My HR
- Nav item and pages only with the hr:me permission.
- With permission and no record attached, every My HR page shows:
  - Title: "No HR record is linked to your account yet"
  - Body: "Your portal account is not attached to an employee record, so there is nothing to show here yet. Ask an administrator to attach your account to your record under HR > Employees. HR can add your record, but only an administrator can link your account."
  - No posting buttons, no phone-punch controls.
- API: 404 with that message.
- Without permission: 403 "My HR isn't switched on for your role. Ask an administrator to give your role the My HR permission."

## 8. Data rules

| Rule | Why |
|---|---|
| DR-1. One account attaches to at most one record. | One login cannot be two people. |
| DR-2. One record has at most one account at a time; change = detach then attach. | Clear audit trail. |
| DR-3. Employee ID unique and mandatory on new records (OP-3). | The machine sends only this ID. |
| DR-4. Machine User ID = Employee ID, case-insensitive, trimmed. Old Biometric Code stays a hidden alias (OP-4). | One identifier. |
| DR-5. Employee ID cannot take a value used as another record's Employee ID or Biometric Code; changing it shows a notice to change the machine too. | No shared machine IDs. |
| DR-6. Attendance family and leave carry `profile_id` (FK). `user_id` becomes nullable and is no longer written. Unique keys (profile_id, date) and (profile_id, punched_at). Expand now, drop `user_id` later. | Transactions point to the person. |
| DR-7. Attach/detach never change `profile_id` on history rows. | History belongs to the person. |
| DR-8. Record is master for joining date, supervisor, department, designation, plant; the account mirrors them; the dialog warns if the account differs (OP-2). | One source of truth. |
| DR-9. Exited records stay in lists, leave the register after exit date, keep history. | Never delete history. |
| DR-10. Phone punch needs an attached active account on a non-exited record; stored on the record. | Phone knows only the account. |
| DR-11. No-login person's leave, correction, overtime entered by HR on their behalf, shown "Entered by <HR user> for the employee" (OP-5). | Nobody else can raise it. |
| DR-12. Pending approvals addressed to an account stay with the account on detach. | Admin can reassign. |
| DR-13. Rows of Microsoft-only accounts keep `profile_id` NULL, hidden from HR screens and exports, shown in an admin report, claimed on later attach if no date clash (OP-1). | Never delete or silently re-assign history. |

Migration (expand phase):
1. Add nullable indexed `profile_id` FK to the attendance-family and leave tables; make `user_id` nullable; partial unique indexes on profile_id.
2. Back-fill `profile_id` from the profile whose user_id = row.user_id; print rows filled and rows left NULL per table.
3. Duplicate check before constraints.
4. No data deleted; rollback = ignore `profile_id`.
5. Code reads/writes `profile_id`; drop `user_id` in a later release.
6. Manager re-chains the migration and checks heads first.

## 9. Acceptance criteria

Lists and sources
- AC-1. A Microsoft account with no HR record is not in the Employees list or its counts.
- AC-2. Such an account does not appear in Daily register, Employee month picker, Monthly summary, Org chart, leave/overtime/roster pickers.
- AC-3. First sign-in or "Sync Azure Users" leaves the number of HR records unchanged and attaches nothing.
- AC-4. 5 records, 2 linked: chips read Total 5, Linked 2, No login 3; clicking "No login" filters to 3, clicking again clears.
- AC-5. Employees list loads in Employee ID ascending order.
- AC-6. A record with a deactivated account and active employment still appears in the register.
- AC-7. An exited record is absent from the register after its exit date and still listed under Exited.
- AC-8. Search finds a record by Employee ID, name, work email, or attached account email.
- AC-9. Old account-ref link for an account without a record shows "This account has no HR record" with next steps; a tampered link shows "Invalid link".

Creating records
- AC-10. HR saves a record with name and Employee ID and no account: "No portal login", nothing sent to the account system.
- AC-11. Save without Employee ID is refused: "Employee ID is needed: the attendance machine uses it to recognise this person. Enter the same ID that is set on the machine."
- AC-12. Duplicate Employee ID is refused naming the other record.
- AC-13. Work email equal to an account's email attaches nothing.
- AC-14. `link_user_id` / `portal_access` / `portal_role_id` from a non-admin on create/edit are ignored or refused with a pointer to the admin-only section.
- AC-15. The account page has no "Create HR Profile" button and no automatic creation.

Attach and detach
- AC-16. Admin attaches an active account without a record: record shows "Linked to <name>", audit event written, employee gets a bell notification.
- AC-17. Non-admin calling attach/detach gets 403 "Only an administrator can attach or detach a portal account".
- AC-18. Non-admin sees no Attach/Detach buttons.
- AC-19. An account already on another record is refused ("This account is already attached to <name> (<Employee ID>). Detach it there first.") and not listed.
- AC-20. A record with an account refuses a second ("Detach <current account> first.").
- AC-21. A deactivated account is refused with how to re-activate.
- AC-22. Email mismatch: attach succeeds with a note; Work Email unchanged.
- AC-23. Different joining date/manager on the account: dialog says the record's values will be used; afterwards the account shows them.
- AC-24. Double submit with the same Idempotency-Key attaches once.
- AC-25. Detach with reason clears the link, audits the reason, leaves the account, roles and attendance history untouched.
- AC-26. Detach without reason is refused: "Enter the reason for detaching".
- AC-27. Detach shows the count of approvals waiting on the account; they stay with the account.

Attendance for people without a login
- AC-28. Record with Employee ID 2041 and no account: machine punch for 2041 is stored with that profile_id, attendance built, register shows Present with in/out.
- AC-29. A repeated punch (same minute) is a duplicate, not stored twice.
- AC-30. A User ID matching no record is listed under unlinked codes; no attendance created.
- AC-31. Owner's record 1008: after the admin attaches the owner's account, machine punches for 1008 show in that person's My HR > Attendance.
- AC-32. HR mark/bulk-mark/import on a no-login record saves on the record; an import row with an unknown Employee ID is rejected with "Employee ID 'X' is not an HR record" and the row number.
- AC-33. HR-entered leave/correction/overtime for a no-login record saved "Entered by <HR user> for the employee", affects balances/attendance, manager gets a bell.
- AC-34. Monthly summary and CSV include no-login people with Employee ID, blank email, "No login".
- AC-35. Plant-scoped HR user sees linked and no-login records of their plant only.

Phone punch and My HR
- AC-36. Linked employee with My HR punches by phone inside a location: stored on the record, counts at once, shows in register.
- AC-37. Outside a location: waits for manager approval, on the record.
- AC-38. My HR permission, no record: empty state, no punch/request buttons, API 404 with the same text.
- AC-39. No My HR permission: 403 with the reason; no nav item.
- AC-40. Detached while signed in: next use shows the empty state.
- AC-41. Two linked accounts each see only their own record.

Data and migration
- AC-42. Migration sets profile_id on every row of accounts with a record; row counts match; rows left without a record are printed per table.
- AC-43. Rows of Microsoft-only accounts are excluded from HR screens and exports; an admin-only report lists each account with days and first/last date.
- AC-44. Later attach with no clashing dates claims those rows (dialog showed counts); clashing dates refuse the attach with the list and how to resolve.
- AC-45. (profile_id, date) and (profile_id, punched_at) cannot repeat.
- AC-46. Reprocess-machine-logs after fixing Employee IDs recognises no-login punches and rebuilds only the touched days.

Quality and compliance
- AC-47. Every error states the reason and how to fix it; no raw codes, no SAP words.
- AC-48. Attach/detach/confirm popups close only via Cancel or X, render via portal, no browser dialogs.
- AC-49. Hand-edited HR record URL shows "Invalid link".
- AC-50. Attach, detach, row claim, Employee ID change, record creation each write an audit event (actor, before/after, detach reason).
- AC-51. Role editor help text states attach/detach is administrator-only.
- AC-52. `npm run test:ui` stays at 0; backend tests cover AC-3, 14, 17, 19, 25, 28, 30, 38, 39, 42, 44.

## 10. Workflow and states

Record account state (admin-only transitions):
- No account -> Attached: admin Attach (AC-19 to 23). Event "account attached".
- Attached -> No account: admin Detach with reason. Event "account detached".
- Employment status is separate (Lifecycle); exit does not auto-detach (verify the current exit flow).

No approval workflow for attach/detach (admin-only plus audit). Leave, correction, overtime keep the central approval engine.

Notifications (bell only): attach and detach to the employee; HR-entered on-behalf requests to the reporting manager. No email.

Audit events: hr_record.account_attached, hr_record.account_detached (reason), hr_record.employee_id_changed, hr_attendance.old_rows_claimed (counts), hr_record.created.

## 11. Open points (each with the ba-agent recommendation)

- OP-1 (owner). Attendance of Microsoft-only accounts with no HR record. Recommended: keep rows, profile_id NULL, hidden from HR screens and exports, admin-only report, claimed on later attach (clashing dates block). Not recommended: auto-create records (breaks the owner's rule) or delete (loses evidence).
- OP-2. Account vs record on attach (joining date, manager). Recommended: the record wins, with a visible warning.
- OP-3. Employee ID mandatory for new records. Recommended: yes; list existing records without one for HR to fill.
- OP-4. Old Biometric Code. Recommended: keep resolving it as a hidden alias, remove from the form, refuse values equal to another record's Employee ID.
- OP-5. HR-entered leave/correction/overtime for no-login people. Recommended: no approval step, recorded as "entered by HR", manager bell.
- OP-6. Who holds My HR. Recommended: change no grants silently; report roles and account counts to the owner.
- OP-7. Wave 1 scope. Recommended: attendance family, leave, overtime, roster, period locks plus pages; other HR tables with user_id later.
- OP-8. Roles at attach time. Recommended: attach grants no role; Portal Access / Application Role leave the HR form.

## 12. Dependencies, impact, risks

Impacted: HR, Organization, Users/Roles (account page loses "Create HR Profile"), Approvals engine (requester may be a record), Notifications, Finance export, Production (verify), mobile app (verify /hr/me/* calls).

Risks:
- R1. Large migration (about 17 model files): expand/contract, back-fill with counts, nothing destructive.
- R2. History loss for Microsoft-only accounts if back-fill is wrong: counts printed, NULL rows retained.
- R3. Approvals assume a requester account; for no-login people HR enters (OP-5); test the engine with requester = record.
- R4. Old links use account refs: AC-9 redirect.
- R5. Scope-filter merge can widen or narrow visibility: test AC-35 and AC-41.
- R6. Parallel sessions edit shared registries and the alembic chain: re-read and check heads.
- R7. Wrong Employee ID typed on a record leaves punches unlinked: the unlinked-codes report is the safety net.

## 13. Suggested role split

1. database: migration (expand, back-fill, counts), table inventory for OP-7, unique indexes.
2. backend: code_map and ingest on records; attendance family keyed on profile_id; list_employees from records; remove link_pending_profile hooks and NO_ACCOUNT_LINK; admin attach/detach with audit and notifications; admin report; My HR 404/403; one scope filter; tests.
3. uiux: Portal account section, Attach popup, Detach prompt, My HR empty state, list columns and chips.
4. frontend: one record page by signed ref (redirect old refs), list, register, month, summary, pickers, org chart, My HR gating, removal of Create HR Profile / Create profile, `npm run test:ui` at 0.
5. qa and reviewer: live AC walk-through incl. a no-login worker end to end and the record 1008 attach case.
