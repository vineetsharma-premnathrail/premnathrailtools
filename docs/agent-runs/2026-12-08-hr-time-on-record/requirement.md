# HR time on the HR record (no portal login needed)

Date: 2026-12-08. Size: L. Alembic head at launch: e0014b8d8be4 (new head f3b8c2d6a9e1, written by the Manager, applied locally).

## Requirement (owner, 2026-12-08)
"all karo please, not needed to portal": attendance, machine punches, corrections, overtime, roster and leave
must work for every HR employee record, including the 48 records that have no portal (Microsoft) login.
Today the Daily register shows only people with a login, and machine punches of no-login people never reach attendance.

Spec: `docs/agent-runs/2026-12-05-hr-record-employee-master/spec.md` sections 8 (DR-6..DR-13), 9 (AC-28..AC-46), 11 (OP-5, OP-7).
Since 2026-12-08 the machine User ID is the record's **Attendance ID per machine** (`hr_biometric_codes`,
services/biometric_codes.py), not the Employee ID; spec DR-4 is superseded by that.

## Decisions (Manager, per spec recommendations)
- D1. The person is the HR record (`hr_employee_profiles.id`, called `profile_id`). Every per-person read and write in the
  attendance family and leave keys on `profile_id`. `user_id` stays on rows as the account attached when the row was
  written (informational; NULL for no-login people). Deviation from DR-6 ("user_id no longer written"): kept filled so
  approvals/notifications that need an account keep working; never used as the key.
- D2. Tables: hr_attendance, hr_attendance_regularizations, hr_punches, hr_overtime, hr_shift_roster, hr_leave_balances,
  hr_leave_requests (+ period locks resolve the plant from the record). Unique keys are on profile_id.
- D3. OP-5: leave, correction and overtime for a record **without a login** are entered by HR and saved as approved at
  once (no approval step), `entered_by_id` = the HR user (leave requests, corrections; overtime uses created_by_id),
  shown "Entered by <HR user> for the employee"; the record's supervisor gets a bell (account of
  `reporting_manager_id`, else of `reporting_profile_id`'s record; nobody if none). Records WITH a login keep today's
  flow unchanged.
- D4. Phone (GPS) punches still need a login (the phone only knows the account); stored on the account's record.
- D5. A deactivated account does not remove an employed record from the register; exited records leave it.
- D6. API compatibility: endpoints that took `user_id` for an employee now take `profile_id`; for one release they still
  accept `user_id` (resolved to the attached record) so installed mobile apps keep working.

## Foundation already on disk (Manager) - build on it, do not redo
- Models: `profile_id` (nullable, RESTRICT FK, indexed) on the 7 tables; `user_id` nullable; `entered_by_id` on
  HrLeaveRequest and HrAttendanceRegularization. Migration `backend/alembic/versions/f3b8c2d6a9e1_hr_time_on_record.py`.
- `services/calendar.py`: `EmployeeContext.user` may be None; new `ctx.pid` (record id), `ctx.user_id`, `ctx.name`,
  `ctx.email`; `person_name(profile, user)`; `active_employees(db)` returns `(user_or_None, profile)` for every
  non-exited record; `profile_of_user(db, user_id)`; `CalendarCache.prefetch_pending_leave/leave_pending/prefetch_roster/
  roster_row` take record ids; `cache.context(user_or_None, profile)`.
- `services/period_lock.py`: `assert_open / assert_range_open / is_locked` take `profile_id`.
- `services/approvals.py`: `record_scope_filter(db, viewer)` (SQL filter on HrEmployeeProfile, linked + no-login) and
  `ensure_record_in_scope(db, viewer, profile)`.

## API contract (backend and frontend/mobile build to this)
- Every employee row returned by attendance / punches / time evaluation / roster / leave / summary / register /
  lookups carries: `profile_id` (int), `user_id` (int|null), `has_login` (bool), `employee_code`, and the existing name
  field(s) (`user_name` / `employee_name` …) filled with `person_name()`. Keep existing field names; add, don't rename.
- Query params and bodies that identify an employee: `profile_id` (new, preferred). `user_id` still accepted (D6).
- Lookups for pickers list HR records (with and without login), value = `profile_id`.
- `/me/*` endpoints: same shapes; the record is `profile_of_user(signed-in user)`; no record -> 404
  "No HR employee record is attached to your account, so there is nothing to show here. Ask HR to attach your account
  to your employee record (Organization > Users > your name > Link HR employee)."
- Errors: real reason + how to fix; no SAP words.

## Acceptance (from the spec, adapted)
AC-28 (machine punch of a no-login record -> attendance, Present in register), AC-29, AC-30, AC-32, AC-33 (D3), AC-34,
AC-35, AC-42, AC-45, AC-46; plus: the Daily register for 2026-12-08 lists all non-exited records (48 + linked), and a
linked employee's My HR attendance/leave still works.

## Endpoint changes (fixed - backend implements, frontend/mobile call)
- `GET /hr/attendance/month?profile_id=&year=&month=` (user_id still accepted).
- `GET /hr/attendance/register`, `/summary`, `/summary/export`, `/lookups`: rows/pickers for every non-exited record; each row has `profile_id`, `user_id|null`, `has_login`.
- `PUT /hr/attendance/entries` body `profile_id` (user_id still accepted); `PUT /hr/attendance/register/bulk` items/ids by `profile_id`; `POST /hr/attendance/import` rows identify by Employee ID (unknown -> "Employee ID 'X' is not an HR record (row N)").
- HR corrections for a no-login person = HR marks the day (`PUT /entries`); no correction request is raised for them.
- `GET /hr/time-evaluation/record/{profile_id}?year=&month=` (new; `/employee/{user_id}` kept, resolves to the record).
- `POST /hr/time-evaluation/overtime/for-employee` (new, HR with time-evaluation approve/edit right): `{profile_id, work_date, claimed_minutes, reason}`; no-login record -> saved approved at once (approved_minutes = claimed, created_by_id = HR user), supervisor bell; linked record -> 409 "<name> has a portal login, so they claim overtime themselves from My HR > Attendance (or their manager approves the generated request)."
- `GET /hr/leave/balances?profile_id=`; `POST /hr/leave/balances/adjust` body `profile_id`; allot covers every non-exited record.
- `POST /hr/leave/requests/for-employee` (new, HR with leave create right): same body as `POST /hr/leave/requests` plus `profile_id`; no-login record -> saved approved at once, balance deducted, attendance days marked as today, `entered_by_id` = HR user, supervisor bell; linked record -> 409 "<name> has a portal login, so they apply from My HR > Leave."
- Leave / OT / correction responses add `profile_id`, `employee_name` (person_name), `has_login`, `entered_by_name` (null unless entered by HR).
- `GET /hr/roster?...` rows by `profile_id`; `PUT /hr/roster/cells` cells `{profile_id, date, ...}`.
- Biometric `GET /hr/biometric/codes` and `/punches`: employee given as `profile_id` + name; `POST /hr/biometric/codes/link` already takes the record.

## Final notes (documentation, after review, 2026-12-08)
Behaviour as finally built, beyond the contract above:
- Every list (Daily register, Employee month, Monthly summary + CSV, roster, time evaluation, leave allotment, dashboard,
  statutory registers) shows every non-exited record; a deactivated account does not remove an employed person. Tags "No login" / "Login deactivated".
- Machine User ID = the person's Attendance ID per machine (not the Employee ID). Linking is under Attendance > Biometric punches > Link or on the record.
- Leave page has one button "+ Leave for employee": no login or deactivated login -> approved at once, "Entered by <HR user> for the employee", balance deducted, supervisor bell "Leave entered for <name>"; active login -> goes to the approver.
- Time evaluation: "Enter overtime for employee" (no login / deactivated only), needs a day with attendance and at most that day's computed overtime, approved at once, HR can cancel while the payroll month is open. "Raise OT for approval" raises only for people with an active login and lists the rest with an Enter button.
- Four-eyes: HR cannot mark, enter or approve their own attendance, leave or overtime, also when their own record has no login but carries their e-mail as Work Email; admins exempt.
- Employees: Delete only for a record added by mistake (no account, no history, not anyone's supervisor); documents and unused leave balances go with it; audit kept. Otherwise Exited.
- Attaching an account moves its older attendance/leave rows onto the record; clashing days refuse the attach and name the dates.
- Documentation updated: `docs/module-guides/md/15-hr.md`, What's New entry. Generated references (`docs/03-reference/api/hr.md`, `database/hr.md`, `database/migrations-history.md`) are produced by `python docs/_tools/refresh.py` and need a regeneration run, not a hand edit.
- Code text still to correct (outside the documentation boundary): `frontend/src/app/dashboard/hr/me/attendance/page.tsx` line 513 still says the machine's User ID "must be exactly your Employee ID".
