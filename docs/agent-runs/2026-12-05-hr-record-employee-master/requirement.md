# Requirement: the HR record is the employee master (2026-12-05)

## Business words
The HR employee record (HR > Employees) is the one and only "employee". A Microsoft / portal account is optional and belongs to a record only when an admin attaches it.

1. The HR module (Employees list, Daily register, Employee month, Monthly summary, Org chart, pickers in HR forms) shows HR records only. A Microsoft account with no HR record does not appear anywhere in HR. Microsoft sign-in or "Sync Azure Users" never creates an HR record.
2. Only an admin attaches a portal account to an HR record (manual pick on the record). No automatic linking by work email - not when HR saves, not at first sign-in. HR types the Work Email; it is contact data only. Detaching is admin-only too.
3. Attendance belongs to the HR record. Biometric machine punches (ADMS), phone GPS punches, attendance days, corrections, overtime, roster, leave balances and everything else in HR attendance work for every HR record, including people with no portal login (factory workers without email). A machine User ID matches the record's Employee ID.
4. My HR (self-service) is shown only to users who hold the My HR permission, and shows the HR record attached to that account; with no record attached it says so.

## Why (owner, chat 2026-12-05)
- Owner's own HR record (Employee ID 1008, "No portal login") and his Microsoft account were separate, so his machine punches never reached his attendance.
- HR lists showed all 82 Microsoft accounts as employees.
- Factory workers without email could never get machine attendance (hr_attendance.user_id / hr_punches.user_id are NOT NULL foreign keys to users).

## Core-flow position
Support function (HR) feeding Production (manpower) and Finance (payroll export to ADP). Not on the Customer -> Service chain.

## Reverses
2026-12-04 rule "HR records are never linked to Microsoft accounts" (backend/app/modules/hr/services/workforce_link.py link_pending_profile, services/employees.py NO_ACCOUNT_LINK).

## Launch state
- alembic head at launch: b3e9d1f7a5c2
- Files modified before launch (protected): frontend/src/components/hr/attendance/AttendanceCalendar.tsx
- Size: L
