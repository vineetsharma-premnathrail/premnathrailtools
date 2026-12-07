# Code reference (backend): platform-tasks

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/tasks/bank_guarantee_reminders.py`

Daily bank guarantee / LC / EMD expiry reminders (wired up in app/main.py,

- `run_bank_guarantee_reminders(db: Session, today: date \| None=None)`: 
- `send_bank_guarantee_reminders()`: 
- _2 private name(s) not listed_

### `app/tasks/design_reminders.py`

Daily Design reminders (wired up in app/main.py's scheduler block).

- `run_design_reminders(db: Session, today: date)`: 
- `send_design_reminders()`: 
- _1 private name(s) not listed_

### `app/tasks/erp_contract_scheduler.py`

Daily Service-contract job (wired up in app/main.py, 06:20 IST).

- `run_contract_jobs(db: Session, today: date \| None=None)`: 
- `run_erp_contract_scheduler()`: 
- _2 private name(s) not listed_

### `app/tasks/erp_sla_reminders.py`

Hourly service-request SLA check (wired up in app/main.py).

- `service_heads(db: Session)`: 
- `check_sla(db: Session, now: datetime \| None=None)`: 
- `run_erp_sla_reminders()`: 
- _2 private name(s) not listed_

### `app/tasks/followup_reminders.py`

Daily reminder notifications for CRM Activity follow-ups.

- `send_activity_followup_reminders()`: Scheduler entry point (see app/main.py) — opens its own DB session
- _4 private name(s) not listed_

### `app/tasks/gauge_calibration_reminders.py`

Daily gauge calibration reminders (wired up in app/main.py).

- `send_gauge_reminders_db(db: Session)`: 
- `send_gauge_reminders()`: 
- _1 private name(s) not listed_

### `app/tasks/hr_attendance_close.py`

Hourly: judge attendance days whose window has ended (owner, 2026-12-05).

- `close_attendance_days()`: 

### `app/tasks/hr_lifecycle_apply.py`

Daily 00:30 IST (wired in app/main.py): effective-dated HR actions (SAP PA40).

- `apply_scheduled_event(db: Session, ev: HrLifecycleEvent, actor: User \| None=None, *, reason: str \| None=Non…`: Apply one scheduled event now. `actor` = who applies it ('Apply now'),
- `run_once(db: Session, today: date \| None=None)`: 
- `run_hr_lifecycle_apply()`: 

### `app/tasks/hr_reminders.py`

Daily HR reminders (wired up in app/main.py's scheduler block).

- `run_hr_reminders(db: Session, today: date \| None=None)`: Pure logic over an open session (tests call this directly).
- `send_hr_reminders()`: Scheduler entry point — opens its own DB session.
- _8 private name(s) not listed_

### `app/tasks/maintenance_amc_reminders.py`

Daily Maintenance warranty / AMC expiry reminders (wired up in

- `send_maintenance_amc_reminders()`: 
- _3 private name(s) not listed_

### `app/tasks/maintenance_pm_scheduler.py`

Daily Maintenance PM scheduler (wired up in app/main.py, 06:00 IST).

- `generate_due_pm_work_orders(db: Session, today: date \| None=None)`: Step 1. Each plan is committed on its own so one bad plan can't stop
- `send_pm_overdue_reminders(db: Session, today: date \| None=None)`: Step 2.
- `run_maintenance_pm_scheduler()`: 
- _1 private name(s) not listed_

### `app/tasks/pm_reminders.py`

Daily Project Management reminders and escalations (wired up in

- `run_pm_reminders(db: Session, today: date)`: 
- `send_pm_reminders()`: 
- _4 private name(s) not listed_

### `app/tasks/po_overdue_reminders.py`

Daily reminder notifications for overdue Purchase Orders.

- `send_po_overdue_reminders()`: Scheduler entry point (see app/main.py) — opens its own DB session
- _3 private name(s) not listed_

### `app/tasks/quality_reminders.py`

Daily Quality reminders (wired up in app/main.py).

- `send_quality_reminders()`: 
- _5 private name(s) not listed_

### `app/tasks/rfq_reminders.py`

Daily RFQ follow-up (emailed RFQs, 2026-10-22).

- `send_rfq_reminders()`: Scheduler entry point (see app/main.py).
- _3 private name(s) not listed_

### `app/tasks/store_jobwork_reminders.py`

Daily job-work (GST Rule 45) reminders (wired up in app/main.py).

- `send_jobwork_reminders()`: 
- _2 private name(s) not listed_

### `app/tasks/tender_deadline_reminders.py`

Tender last-date reminders (called from the daily CRM job, tasks/followup_reminders.py).

- `last_date(t: Tender)`: 
- `run_tender_deadline_reminders(db: Session, today: date \| None=None, send_email: bool=True)`: 
- _3 private name(s) not listed_

