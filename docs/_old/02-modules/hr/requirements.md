---
doc_id: ERP-SRS-HR-001
title: HR and Administration: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# HR and Administration: requirements

## 1. Introduction
This document lists what the HR module does today, as verified in `backend/app/modules/hr` and `frontend/src/app/dashboard/hr`. It does not list planned work. Payroll is outside the module (ADP boundary, owner decision 2026-09-29). Screen and number-series facts are in the [overview](overview.md). Counts of routes and tables are generated: [API reference: hr](../../12-reference/api/hr.md), [Database dictionary: hr](../../12-reference/database/hr.md).

Terms: **Worker** = a person with an HR record but no portal login (factory, housekeeping, contract, other). **Account holder** = a person whose HR record is linked to a portal user. **Slice** = one dated row of org assignment. **Locked period** = a month of attendance closed for payroll.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-HR-001 | The system shall keep one HR profile per portal user and one per worker without login, with Worker Category (Office staff, Factory / workshop, Housekeeping / cleaning, Contract labour, Other), Employment Type, Employment Status and Probation Status as separate fields. | Must | Owner scope 2026-09-29 | `models/employee_profile.py` |
| FR-HR-002 | The employee form shall show and require fields according to the record's category, type, status, probation and portal access, and the server shall enforce the same rules on save. Saving as draft skips required checks. | Must | Dynamic form design | `services/workforce_rules.py`, `GET /hr/employees/form-rules` |
| FR-HR-003 | The system shall allow creating a worker with no work email or portal login, and shall link the record to a portal account by work email when Portal Access is Yes (at once if the account exists, otherwise at first sign-in or user sync). | Must | Owner decision (no-login employees, memory note HR module scope) | `services/workforce_link.py`, `routes/employees.py` (workers) |
| FR-HR-004 | The system shall blank statutory IDs (PAN, Aadhaar last four, UAN, ESIC), personal details and HR remarks in responses for viewers without the matching section grant. | Must | Data protection | `routes/employees.py` `_mask` |
| FR-HR-005 | The system shall store only the last four digits of Aadhaar and only the last four characters of a visitor's ID proof. | Must | Data minimisation | `HrEmployeeProfile.aadhaar_last4`, `HrVisitor.id_proof_last4` |
| FR-HR-006 | The system shall keep a dated org assignment history (department, designation, grade, plant, cost center, reporting manager, employment type), allow a change from a chosen date, apply future-dated changes on their date, allow a future change to be withdrawn, and answer "who was where on a date". | Must | Effective-dated master data | `services/assignments.py`, `routes/org_assignments.py` |
| FR-HR-007 | The system shall store employee documents in SharePoint with type, number, issue and expiry date, confidentiality and a verification status; identity and statutory types shall be HR Only; rejection shall need remarks. | Must | Joining paperwork | `routes/employees.py` `_store_document`, `_verify` |
| FR-HR-008 | The system shall publish a PII-free org chart and directory to every user with My HR. | Should | Self-service | `routes/employees.py` |
| FR-HR-009 | The system shall manage leave types, allot balances for a year (pro-rated for joiners, with carry-forward), adjust a balance by a reasoned half-day step, and accept leave requests with a live preview of days and balance. | Must | Leave policy | `services/leave.py`, `routes/leave.py` |
| FR-HR-010 | Approved leave shall write attendance rows (source `leave`) and attendance shall refuse a clash; an approved leave can be cancelled only before it starts. | Must | One record per person per day | `services/leave.py`, `services/attendance.py` |
| FR-HR-011 | Employees shall be able to check in and out, and HR shall be able to mark a day singly or in bulk, import attendance from CSV with a dry run, and see a daily register, an employee month and a monthly summary with CSV export. | Must | Attendance | `routes/attendance.py` |
| FR-HR-012 | Employees shall be able to request correction of a past day within 60 days; approval overwrites the day. | Must | Control over attendance edits | `REGULARIZATION_WINDOW_DAYS` in `routes/attendance.py` |
| FR-HR-013 | HR shall maintain shift patterns, set or generate the roster per employee and day, and import a roster file; an employee shall not roster themself. | Must | Shift working | `services/roster.py`, `routes/roster.py` |
| FR-HR-014 | HR shall import a biometric punch log (CSV or XLSX), skip duplicates, and evaluate punches into attendance without overwriting leave, correction, manual or self rows. | Must | Factory attendance | `services/punches.py`, `routes/punches.py` |
| FR-HR-015 | The system shall compute worked, short, late, early-leaving and overtime minutes from check-in, check-out and shift, store nothing but the overtime approvals, and let employees claim and HR generate overtime requests. | Must | Factories Act s.55, s.59 | `services/time_evaluation.py`, `routes/time_evaluation.py` |
| FR-HR-016 | HR shall lock a month of attendance per plant (or all plants) for payroll; while locked, every attendance write shall be refused; the ADP export shall be released only for a locked period; only a Partner shall unlock, with a reason. | Must | Payroll cut-off control | `services/period_lock.py`, `routes/attendance_periods.py` |
| FR-HR-017 | Employees shall raise travel requests and expense claims with lines and receipts, submit them to approval, and track them to paid. | Must | Admin services | `routes/travel.py`, `routes/expenses.py` |
| FR-HR-018 | An approved expense claim shall post a journal to Finance by category and cost center, and its payment shall be a Finance payment voucher; posting failure shall not block approval. | Must | Finance integration | `services/expense_posting.py` |
| FR-HR-019 | Reception shall register visitors (pre-registered or walk-in), check them in and out, and notify the host. | Should | Gate control | `routes/visitors.py` |
| FR-HR-020 | The system shall issue and return company assets, record condition, and block an exit while an asset is held. | Should | Asset control | `routes/assets.py`, `services/lifecycle.py` |
| FR-HR-021 | Any employee shall be able to report a safety incident; the system shall run investigation, corrective and preventive actions, a closure approval and the statutory (Form 18) details, and keep the accident register. | Must | Factories Act s.88, s.88A | `routes/safety.py`, `services/safety.py` |
| FR-HR-022 | The system shall generate Form 12, Form 25 and Form 14 per plant as managed Word documents with an Excel copy, and bump a revision when data changes. | Must | Statutory registers | `services/registers.py`, `routes/registers.py` |
| FR-HR-023 | The system shall run joining, confirmation, transfer, promotion and exit as events with checklists, before-and-after snapshots, and effective dating (a future-dated transfer, promotion or confirmation is scheduled and applied by a daily job). | Must | Personnel actions | `services/lifecycle.py`, `tasks/hr_lifecycle_apply.py` |
| FR-HR-024 | Completing an exit shall hand over reportees, department-head slots, pending approvals, PR approvals, buyer slots and checklist tasks, clear approval flags, deactivate the account and revoke sessions in one transaction. | Must | Access de-provisioning | `services/lifecycle.py`, `services/exit_guard.py` |
| FR-HR-025 | Leave, correction, travel, claim and overtime requests shall route through the central approval engine with the reporting manager as the default stage. | Must | Approval design principle | `services/approvals.py` |
| FR-HR-026 | The system shall send the daily reminders: documents expiring (30, 7 and 0 days), probation ending within 7 days, and requests pending more than 2 days (`PENDING_APPROVAL_DAYS = 2`, a code constant, not a setting). | Should | Reminders | `tasks/hr_reminders.py` line 45 |
| FR-HR-027 | The system shall maintain masters: designations, grades, shifts, leave types, checklist templates, holidays (with bulk add and copy year). | Must | Master data | `routes/masters.py`, `routes/holidays.py` |
| FR-HR-028 | The system shall offer an HR dashboard of live headcount, attendance, leave, approvals, lifecycle, assets, visitors, expiry and claims figures. | Should | HR oversight | `services/dashboard.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-HR-001 | Reporting manager and date of joining of an account holder live on the user record; the profile copies are used only for workers. | `HrEmployeeProfile` docstring, `services/employees.py` |
| BR-HR-002 | Employment Status `exited` can be set only by completing an Exit event, never by editing the profile. | `services/employees.py` |
| BR-HR-003 | Reporting manager cannot be the person themself, must be active, and must not create a reporting loop. | `services/employees.py` |
| BR-HR-004 | Under 14 years: a factory-side record is refused. 15 to 18 years: Medical Clearance must be Cleared with a date. | `workforce_rules.age_problem` |
| BR-HR-005 | A required joining document counts only when uploaded and verified. A record with open required items shows as Incomplete, not blocked. | `workforce_rules.record_status` |
| BR-HR-006 | Work email must be a company address; one email links to one record; a deactivated account must be re-activated through a Joining event. | `workforce_link.validate_work_email` |
| BR-HR-007 | Weekly off comes from the employee's Weekly Off, else the plant's working days, else Sunday. National and Festival holidays are days off; Restricted and Optional are taken as leave. | `services/calendar.py` |
| BR-HR-008 | Nobody decides, pays, rosters, marks attendance for or completes a lifecycle event about themselves. | `access.can_decide`, `roster.set_cell`, `expense_posting.pay` |
| BR-HR-009 | A leave balance is opening + allotted + adjusted - used; adjustments need a reason and cannot make a balance negative. | `services/leave.py` |
| BR-HR-010 | Sandwich rule is a company setting, default off. | `settings.py` |
| BR-HR-011 | Leave-sourced attendance cannot be edited by hand; `on_leave` cannot be set manually; a future day can only be On duty, Work from home or Absent. | `services/attendance.py` |
| BR-HR-012 | Punch evaluation never overwrites leave, correction, manual or self rows and respects a locked period. | `services/punches.py` |
| BR-HR-013 | Worked minutes deduct the rest interval when the span is over 5 hours; overtime is the larger of the daily and weekly excess, never both; overtime below the minimum is ignored. | `services/time_evaluation.py` |
| BR-HR-014 | Overtime cannot be claimed by an employee marked not Overtime Eligible, for a future day, for a day without check-in and check-out, or for more minutes than computed. | `routes/time_evaluation.py` `claim_overtime` |
| BR-HR-015 | A locked period blocks marking, import, punches, roster, correction, leave and overtime for that month; the lock is per plant or all plants. | `period_lock.assert_open` |
| BR-HR-016 | Only a Partner can unlock a period; a reason is required and kept in the period history. | `period_lock.unlock` |
| BR-HR-017 | A claim line above Rs 500 needs a receipt before submit (`RECEIPT_REQUIRED_ABOVE` in `services/expenses.py`). Receipt limit 10 MB. | `routes/expenses.py` |
| BR-HR-018 | A claim posted to Finance can be paid only by a payment voucher; the HR "Mark paid" action is refused for it. | `routes/expenses.py` `mark_claim_paid` |
| BR-HR-019 | An exit is blocked by pending checklist items and unreturned HR assets unless HR chooses "Complete anyway" with a reason; a handover person is required when anything must be handed over. | `services/lifecycle.py` |
| BR-HR-020 | A safety incident is reportable when fatal, a fatality or dangerous occurrence, flagged by HR, or when a person has lost time of 2 days or more. | `services/safety.is_reportable` |
| BR-HR-021 | A safety incident cannot close while the investigation is incomplete, a corrective action is open, no action was done and no reason is given, a reportable incident has no Form 18 sent date, or lost time has no return-to-work date. | `services/safety.closure_blockers` |
| BR-HR-022 | A closed or closure-pending incident cannot be changed. | `services/safety.ensure_open` |
| BR-HR-023 | Exited people are left off registers for periods after their exit; plant membership on a register comes from the org assignment on the period's last day. | `services/registers.plant_employees` |
| BR-HR-024 | An employee's own HR profile cannot be edited by HR; the employee edits only personal contact fields through My HR. | `routes/employees.py` |
| BR-HR-025 | Delete follows the company rule: the Delete action on the tab and being the creator (admins excepted). | `access.py` docstring, `ensure_can_delete` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-HR-001 | Security | Every HR route requires the HR app and a permission-matrix grant, deny by default; sections and statutory IDs have their own grants. |
| NFR-HR-002 | Security | Data scope limits lists and records to own, assigned, department, plant, multi-plant or organization; record parties keep access to their own record. |
| NFR-HR-003 | Security | Page links use signed record references; `verify:` every HR page uses `useRecordId` (employee and safety detail seen using `params.id` refs). |
| NFR-HR-004 | Privacy | Aadhaar full number is never stored; identity documents are HR Only; files are streamed through the backend. |
| NFR-HR-005 | Audit | Every HR model is audited under module key `hr`; document verification, period lock and unlock, role given at link, and applied slices write audit entries. |
| NFR-HR-006 | Integrity | Employee profile saves use optimistic locking (`lock_version`); a stale save gets 409 naming who changed it. |
| NFR-HR-007 | Integrity | Money-affecting and approval actions run in one transaction with row locks (`with_for_update`). |
| NFR-HR-008 | Usability | Error messages state the reason and the fix; no raw ids or codes. All forms follow the shared form standard; pickers use the shared Select. |
| NFR-HR-009 | Usability | Documents the module generates (statutory registers, Form 18) are managed Word documents; PDF and Excel are secondary. |
| NFR-HR-010 | Performance | Bulk operations are bounded: attendance import 5 MB and 20,000 rows; punch file 15 MB and 100,000 rows; roster import 20,000 rows, range 92 days, 40,000 generated cells; employee list is paged. `verify:` no load test exists. |
| NFR-HR-011 | Reliability | Daily jobs are idempotent (one notification per recipient, record and day); one failed record does not stop the rest of a job. |
| NFR-HR-012 | Compliance | Time evaluation defaults follow the Factories Act, 1948 (s.55 rest interval, s.59 overtime); statutory registers follow Form 12, 14, 25 and the Form 26 accident register layout. `verify:` legal review has not been done by a compliance officer. |
| NFR-HR-013 | Integration | Finance posting is fail-soft and retryable; ADP export is released only for a locked period. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-HR-004 | A viewer without the statutory IDs grant | They open an employee record | PAN, Aadhaar last four, UAN and ESIC come back empty; stored values are unchanged after they save. |
| FR-HR-003 | A worker record with Portal Access Yes and a company work email | The person signs in for the first time | The record links to the new account and the role chosen on the record is given. |
| FR-HR-016 | A locked month for the plant | Anyone marks, imports, evaluates punches, edits the roster or approves leave for that month | The action fails with "... attendance for <plant> is locked for payroll (sent to ADP)... Ask HR to unlock the period". |
| FR-HR-016 | A locked month | A user who is not a Partner unlocks it | 403 "Only a Partner can unlock a closed period". |
| FR-HR-010 | An approved leave | The employee cancels after the start date | Refused; the employee is told to ask HR to correct attendance and adjust the balance. |
| FR-HR-024 | An exit with a handover person | HR completes it | Reportees have the handover person as manager, flags are cleared, the account is inactive, sessions are revoked, Microsoft sign-in is refused naming the exit date. |
| FR-HR-018 | An approved claim with Finance ledgers set | Approval is recorded | A journal is posted; if Finance is not set up the claim stays approved with a posting error shown. |
| FR-HR-021 | A reportable incident with an open corrective action | A user asks for closure | Refused with the list of blockers. |
| FR-HR-015 | A shift of 9 hours worked 10.5 hours | Time evaluation runs | 90 minutes overtime counted at the default thresholds, no double count in the week. `verify:` figure from the rules, not from a test run. |

## 6. Traceability
Test files are under `backend/app/tests/`. `verify:` the mapping of each test to a requirement was by file name and docstring only; tests were not run.

| Requirement | Workflow | Screen / API | Test (file) |
|---|---|---|---|
| FR-HR-001, 002, 004 | WF 2.1 | Employees; `/hr/employees` | `test_hr_wave2_hcm.py`, `test_rbac_hr.py` |
| FR-HR-003 | WF 2.2 | Employees > Add Employee (worker); `/hr/employees/workers` | `test_hr_wave2_hcm.py` |
| FR-HR-006 | WF 2.3 | Employee > Assignment history; `/hr/org-assignments` | `test_hr_wave2_hcm.py` |
| FR-HR-007 | WF 2.1 | Employee > Documents | `test_cov_hr_support.py` |
| FR-HR-009, 010 | WF 2.4 | Leave, My HR > Leave; `/hr/leave` | `test_cov_hr_leave.py` |
| FR-HR-011, 012 | WF 2.5 | Attendance; `/hr/attendance` | `test_cov_hr_attendance.py` |
| FR-HR-013, 014, 015, 016 | WF 2.6 to 2.8 | Attendance > Shift roster, Biometric punches, Payroll periods; Time evaluation | `test_hr_safety_time_eval.py` |
| FR-HR-017, 018 | WF 2.9 | Travel & Claims, My HR; `/hr/travel`, `/hr/expenses` | `test_cov_hr_claims_visitors.py`, `test_hr_central_approvals.py` |
| FR-HR-019 | WF 2.11 | Visitors | `test_cov_hr_claims_visitors.py` |
| FR-HR-020 | WF 2.11 | Assets | `test_cov_hr_support.py` |
| FR-HR-021 | WF 2.10 | Safety; `/hr/safety` | `test_hr_safety_time_eval.py` |
| FR-HR-022 | WF 2.12 | Reports; `/hr/registers` | `test_hr_safety_time_eval.py` (`verify:`) |
| FR-HR-023, 024 | WF 2.13 | Lifecycle; `/hr/lifecycle` | `test_cov_hr_lifecycle.py` |
| FR-HR-025 | all request flows | Approvals | `test_hr_central_approvals.py`, `test_assignee_rules_hr.py` |
| NFR-HR-001, 002 | – | all HR routes | `test_hr_tab_scope.py`, `test_rbac_hr.py`, `test_idor_hr_org_accounts.py` |
| FR-HR-026 | WF 3 | Bell, Teams | `test_hr_review_fixes.py` (`verify:`) |

## Open points
- verify: Finance posting categories (ledger roles per expense category) against the Finance ledger settings screen.
- verify: tests mapped by name only; none run for this document.
- verify: `hr:employees` role visibility rules (hidden columns, allowed dropdown values) are described only in code (`core/features/hr.py`).
- Product gap for owner attention: no leave accrual or Factories Act earned leave; no exit no-dues; retention rules for HR personal data are not defined.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference: hr](../../12-reference/api/hr.md) · [Permissions](../../12-reference/permissions.md) · [Database dictionary: hr](../../12-reference/database/hr.md)
