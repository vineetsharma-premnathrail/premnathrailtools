# Scheduled jobs

> **GENERATED FILE. Do not edit by hand.** Source: `add_job(...)` calls in `app/main.py` and `app/core/jobs.py`, plus `JOB_INFO`. Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Jobs run in APScheduler inside the API process, guarded by a database lock so only one run happens at a time. A repeated failure notifies the admins. Jobs listed in `JOB_INFO` appear in Monitor and can be run now; the others are scheduled only. **23 scheduled jobs found**, 17 in the Monitor list.

| Job id | Function | Schedule (trigger) | In Monitor list | Safe to re-run |
|---|---|---|---|---|
| `access_governance_daily` | `access_governance_daily` | `CronTrigger(hour=0, minute=30)` | yes: Access expiry + review reminders | yes |
| `accounts_bank_guarantee_reminders` | `send_bank_guarantee_reminders` | `CronTrigger(hour=7, minute=0)` | no | - |
| `accounts_collection_reminders` | `run_collection_reminders_job` | `CronTrigger(hour=8, minute=45)` | no | - |
| `activity_followup_reminders` | `send_activity_followup_reminders` | `CronTrigger(hour=8, minute=0)` | yes: CRM follow-up reminders | yes |
| `approval_escalations` | `run_escalations` | `CronTrigger(minute=5)` | yes: Approval escalations | yes |
| `azure_user_sync` | `run_azure_sync_job` | `CronTrigger(hour=2, minute=0)` | yes: Microsoft Entra user sync | yes |
| `basis_log_prune` | `basis_log_prune` | `CronTrigger(hour=1, minute=15)` | yes: Prune job runs, errors, denials > 90 days | yes |
| `design_reminders` | `send_design_reminders` | `CronTrigger(hour=9, minute=30)` | yes: Design reminders | yes |
| `erp_contract_scheduler` | `run_erp_contract_scheduler` | `CronTrigger(hour=6, minute=20)` | no | - |
| `erp_sla_reminders` | `run_erp_sla_reminders` | `CronTrigger(minute=20)` | no | - |
| `gauge_calibration_reminders` | `send_gauge_reminders` | `CronTrigger(hour=9, minute=40)` | no | - |
| `hr_attendance_close_days` | `close_attendance_days` | `CronTrigger(minute=20)` | yes: Attendance: judge finished days | yes |
| `hr_lifecycle_apply` | `run_hr_lifecycle_apply` | `CronTrigger(hour=0, minute=30)` | no | - |
| `hr_reminders` | `send_hr_reminders` | `CronTrigger(hour=9, minute=0)` | yes: HR reminders | yes |
| `maintenance_amc_reminders` | `send_maintenance_amc_reminders` | `CronTrigger(hour=6, minute=15)` | yes: AMC / warranty reminders | yes |
| `maintenance_pm_scheduler` | `run_maintenance_pm_scheduler` | `CronTrigger(hour=6, minute=0)` | yes: Maintenance PM work-order generator | no |
| `pm_reminders` | `send_pm_reminders` | `CronTrigger(hour=9, minute=15)` | yes: Project task reminders | yes |
| `po_overdue_reminders` | `send_po_overdue_reminders` | `CronTrigger(hour=8, minute=30)` | yes: PO overdue reminders | yes |
| `quality_reminders` | `send_quality_reminders` | `CronTrigger(hour=9, minute=45)` | yes: Quality reminders | yes |
| `rfq_reminders` | `send_rfq_reminders` | `CronTrigger(hour=9, minute=0)` | yes: RFQ quote reminders | yes |
| `rnd_review_reminders` | `send_review_reminders` | `CronTrigger(hour=9, minute=40)` | yes: R&D requirement review reminders | yes |
| `rnd_task_reminders` | `send_task_reminders` | `CronTrigger(hour=9, minute=45)` | yes: R&D task due / overdue reminders | yes |
| `store_jobwork_reminders` | `send_jobwork_reminders` | `CronTrigger(hour=9, minute=50)` | yes: Job work reminders | yes |
