# Final report: HR time on the HR record (2026-12-08)

Status: built and verified locally; NOT committed, NOT pushed.

## Outcome
Attendance, machine punches, corrections, overtime, roster and leave are keyed on the HR employee record
(`profile_id`). People with no portal login appear in the Daily register, Employee month, Monthly summary/CSV,
roster, time evaluation, leave allotment, dashboard and statutory registers; their machine punches reach attendance.
HR enters leave and overtime for people with no login (or a deactivated login), saved approved at once, "Entered by".
Also today: employee Delete for records added by mistake; attaching an account claims its older orphan rows.

## Checks
- Backend full suite: 4450 passed, 56 xfailed, 0 failed (excluding another session's untracked test_pt_* files).
- ruff F821/E9 py312 on app + alembic: clean. `import app.main`: ok.
- Alembic: one head. Our migration f3b8c2d6a9e1 (applied to the local DB; back-fill: 2710 attendance, 4975 punches,
  50 corrections, 38 balances, 113 leave requests, 0 rows without a record). Another session's untracked
  a7c4e2f9b1d3 now chains on it.
- Frontend: tsc clean; `npm run test:ui` 1294 files, 0 errors.
- Mobile: `flutter analyze lib/modules/hr` no issues.
- Local Postgres read-only run: dashboard, Form 12, Form 25, leave register, register rows (47 records) all ok.

## Reviews
Security: 0 Critical; 2 High (four-eyes when the HR user's own record has no login; HR-entered OT not bounded by
worked time), 2 Medium, 4 Low. Code review: 0 Critical; 2 High (assignment picker "null" value; bulk generate
auto-approving no-login OT), 2 Medium, 4 Low. All fixed except: L4 (record-scope callable uses the view scope —
documented, not used with can_change).

## Decisions taken
D1-D6 in requirement.md; plus: generate OT no longer auto-approves no-login people (listed for HR to enter one by one);
HR-entered OT needs attendance that day and is capped at that day's computed OT; four-eyes also matches the actor's
e-mail as the record's Work Email; admins exempt; `login_active` added next to `has_login`.

## Not seen live
No screen was opened (no running server). Check: attendance register/month with a no-login person, time evaluation
Overtime tab + Enter overtime sheet + generate notice list, Leave page "+ Leave for employee", worker page tabs +
Delete, My HR without a record, mobile HR screens.

## Release notes for the owner
Push = production deploy; the entrypoint runs `alembic upgrade head`, which runs f3b8c2d6a9e1 (expand-only,
back-fill, unique keys moved to profile_id; nothing deleted). Take/confirm a fresh backup first.
