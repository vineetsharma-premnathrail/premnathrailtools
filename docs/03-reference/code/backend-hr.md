# Code reference (backend): hr

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/hr/approval_mail_lines.py`

Details shown in the approval email / confirm page of an HR leave request

- `leave_dates_text(lr: HrLeaveRequest)`: '05-11-2026 (first half)' or '02-11-2026 (from the second half) to 04-11-2026 (till the first half)…
- _2 private name(s) not listed_

### `app/modules/hr/models/asset.py`

- class `HrAsset(Base, TimestampMixin)`: Company asset issued to employees (laptops, SIMs, ID cards...).
- class `HrAssetAssignment(Base, TimestampMixin)`: 

### `app/modules/hr/models/assignment.py`

Time-sliced organizational assignment (SAP PA30 infotype 0001).

- class `HrEmployeeAssignment(Base, TimestampMixin)`: 

### `app/modules/hr/models/attendance.py`

- class `HrAttendance(Base, TimestampMixin)`: One row per user per day.
- class `HrAttendanceRegularization(Base, TimestampMixin)`: AR-YYYY-NNNN — employee's request to correct a day's attendance.

### `app/modules/hr/models/attendance_period.py`

Attendance period lock before the ADP payroll cut-off (SAP PA03 control

- class `HrAttendancePeriod(Base, TimestampMixin)`: 

### `app/modules/hr/models/biometric.py`

eSSL / ZKTeco biometric machines that push punches to the portal (ADMS "PUSH" protocol).

- class `HrBiometricDevice(Base, TimestampMixin)`: 
- class `HrBiometricCode(Base, TimestampMixin)`: Attendance ID: the User ID / PIN a person has on one machine (owner, 2026-12-08).
- class `HrAdmsRequest(Base)`: 

### `app/modules/hr/models/employee_profile.py`

- class `HrEmployeeProfile(Base, TimestampMixin)`: HR-owned workforce record: one per portal user, plus people with no

### `app/modules/hr/models/expense.py`

- class `HrExpenseClaim(Base, TimestampMixin)`: EXP-YYYY-NNNN reimbursement claim. The reimbursement itself is paid
- class `HrExpenseClaimItem(Base, TimestampMixin)`: 

### `app/modules/hr/models/holiday.py`

- class `HrHoliday(Base, TimestampMixin)`: Holiday calendar entry. `branch_id` NULL means it applies at every plant.

### `app/modules/hr/models/leave.py`

- class `HrLeaveType(Base, TimestampMixin)`: 
- class `HrLeaveBalance(Base, TimestampMixin)`: Per user / leave type / calendar year. available = opening + allotted
  - `available(self)`
- class `HrLeaveRequest(Base, TimestampMixin)`: LV-YYYY-NNNN. approver_id is captured at submission from the

### `app/modules/hr/models/lifecycle.py`

- class `HrLifecycleEvent(Base, TimestampMixin)`: Joiner / mover / leaver event (LC-YYYY-NNNN). The person is the HR
- class `HrChecklistTemplate(Base, TimestampMixin)`: Default checklist line copied into every new lifecycle event of the
- class `HrChecklistItem(Base, TimestampMixin)`: 

### `app/modules/hr/models/masters.py`

- class `HrGrade(Base, TimestampMixin)`: Employee grade/band (e.g. M1, E2). `level` orders grades for display
- class `HrDesignation(Base, TimestampMixin)`: Job title master. Its `name` is mirrored onto User.designation by
- class `HrShift(Base, TimestampMixin)`: Work shift. `branch_id` NULL means the shift applies at every plant.
- class `HrWorkSite(Base, TimestampMixin)`: A work site (e.g. a customer's yard where contract labour is deployed).

### `app/modules/hr/models/org_structure.py`

HR Org Chart structure: positions, dated position holders, reporting-change

- class `HrPosition(Base, TimestampMixin)`: 
- class `HrPositionAssignment(Base, TimestampMixin)`: 
- class `HrReportingChange(Base, TimestampMixin)`: 
- class `HrOrgChange(Base)`: Append-only business log; never updated or deleted by the app.
- class `HrOrgSnapshot(Base, TimestampMixin)`: 

### `app/modules/hr/models/overtime.py`

Overtime (OT) approvals from time evaluation (SAP PT60 equivalent).

- class `HrOvertime(Base, TimestampMixin)`: OT-YYYY-NNNN.

### `app/modules/hr/models/punch.py`

Raw time events from biometric terminals (SAP PT_ERL00 / CC1 upload).

- class `HrPunch(Base, TimestampMixin)`: 

### `app/modules/hr/models/roster.py`

Shift planning (SAP PT01 / OP4A work schedule + PEM-style shift roster).

- class `HrShiftPattern(Base, TimestampMixin)`: 
- class `HrShiftRoster(Base, TimestampMixin)`: 

### `app/modules/hr/models/safety.py`

HR › Safety (EHS incident management — SAP EHS CBIH equivalent).

- class `HrSafetyIncident(Base, TimestampMixin)`: INC-<FY>-NNNN.
- class `HrSafetyIncidentPerson(Base, TimestampMixin)`: A person injured / involved: an employee (user link) or an outsider
- class `HrSafetyAction(Base, TimestampMixin)`: A corrective / preventive action (CAPA) from the investigation.
- class `HrSafetyAttachment(Base, TimestampMixin)`: Photos, medical reports, witness statements — stored in SharePoint,

### `app/modules/hr/models/statutory_register.py`

Generated statutory registers (Factories Act 1948 + State Factories Rules).

- class `HrStatutoryRegister(Base, TimestampMixin)`: 

### `app/modules/hr/models/travel.py`

- class `HrTravelRequest(Base, TimestampMixin)`: TR-YYYY-NNNN business travel request.
- class `HrTravelAttachment(Base)`: A file on a travel request (ticket, hotel booking, approval letter...).

### `app/modules/hr/models/visitor.py`

- class `HrVisitor(Base, TimestampMixin)`: Gate visitor log (VIS-YYYY-NNNN). Only the last 4 characters of the

### `app/modules/hr/routes/adms.py`

HR — eSSL / ZKTeco biometric machines (ADMS "PUSH" protocol), Phase 0: raw receiver.

- `handshake_options(serial_no: str, stamp: str \| None)`: Settings returned on the machine's handshake.
- `async adms_receiver(endpoint: str, request: Request, db: Session=Depends(get_db))`: 
- `list_devices(db: Session=Depends(get_db), _user: User=Depends(require_punch_import))`: 
- `receiver_status(request: Request, db: Session=Depends(get_db), _user: User=Depends(require_punch_import))`: Set-up checklist + every machine's live state, for the Biometric machines panel.
- `test_connection(device_id: int, db: Session=Depends(get_db), user: User=Depends(require_punch_import))`: Queue a harmless INFO command; the machine answers on its next heartbeat (about 10 s).
- `approve_device(device_id: int, db: Session=Depends(get_db), user: User=Depends(require_punch_import))`: Accept a new machine once. Its punches were refused until now (kept in the machine), so it
- class `DevicePatch(BaseModel)`: 
- `update_device(device_id: int, payload: DevicePatch, db: Session=Depends(get_db), user: User=Depends(require_p…`: 
- `reprocess(db: Session=Depends(get_db), user: User=Depends(require_punch_import))`: Read every stored machine punch again - after fixing Attendance IDs, or if a batch failed to conver…
- `machine_codes(db: Session=Depends(get_db), _user: User=Depends(require_punch_import))`: Every User ID each machine has sent (punches or user records, with the name stored on the
- class `CodeLink(BaseModel)`: 
- `link_machine_code(payload: CodeLink, db: Session=Depends(get_db), user: User=Depends(require_punch_import))`: Give a machine User ID to an employee record as their Attendance ID on that machine,
- `machine_punches(punch_date: date=Query(..., alias='date'), db: Session=Depends(get_db), _user: User=Depends(r…`: Every punch the machines sent for one day, read from the raw uploads - linked to an
- `adms_log(serial_no: str \| None=Query(None, max_length=40), table: str \| None=Query(None, max_length=30), sk…`: 
- _6 private name(s) not listed_

### `app/modules/hr/routes/assets.py`

HR & Administration — company assets and assignments.

- `async list_branch_lookup(db: Session=Depends(get_db), _user: User=Depends(get_current_user))`: Plant list (id/code/name) for HR pickers — the organization branch
- `async list_my_assets(db: Session=Depends(get_db), user: User=Depends(require_me_view))`: Assets currently issued to the signed-in employee.
- `async list_my_asset_history(db: Session=Depends(get_db), user: User=Depends(require_me_view))`: 
- `async asset_meta(_user: User=Depends(require_hr))`: 
- `async list_user_asset_history(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr_asset…`: Every issue/return for one employee (open assignments first).
- `async list_assets(category: str \| None=None, status_filter: str \| None=Query(None, alias='status'), branch_…`: 
- `async get_asset(asset_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async create_asset(payload: HrAssetCreate, db: Session=Depends(get_db), user: User=Depends(require_hr_create))`: 
- `async update_asset(asset_id: int, payload: HrAssetUpdate, db: Session=Depends(get_db), _user: User=Depends(re…`: 
- `async delete_asset(asset_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async issue_asset(asset_id: int, payload: HrAssetIssuePayload, db: Session=Depends(get_db), user: User=Depend…`: 
- `async return_asset(asset_id: int, payload: HrAssetReturnPayload, db: Session=Depends(get_db), user: User=Depe…`: 
- `async change_asset_status(asset_id: int, payload: HrAssetStatusPayload, db: Session=Depends(get_db), user: Us…`: Move an asset to in_stock / under_repair / retired / lost. Issuing
- _7 private name(s) not listed_

### `app/modules/hr/routes/attendance.py`

HR & Administration — attendance register, self check-in/out and regularizations.

- `async attendance_lookups(db: Session=Depends(get_db), _user: User=Depends(require_hr_app))`: Filters and employee pickers for the HR leave/attendance screens
- `async my_today(db: Session=Depends(get_db), user: User=Depends(require_me_view))`: 
- `async my_geo_check(payload: HrAttendanceCheckPayload, request: Request, db: Session=Depends(get_db), user: Us…`: Before a check-in / check-out: is this phone position inside a punch
- `async my_check_in(request: Request, payload: HrAttendanceCheckPayload \| None=None, db: Session=Depends(get_d…`: 
- `async my_check_out(request: Request, payload: HrAttendanceCheckPayload \| None=None, db: Session=Depends(get_…`: 
- `async my_day(attendance_date: date=Query(..., alias='date'), db: Session=Depends(get_db), user: User=Depends(…`: One day of My Attendance: status, shift, every punch (with where and
- `async my_month(year: int \| None=Query(None), month: int \| None=Query(None), db: Session=Depends(get_db), us…`: 
- `async employee_month(profile_id: int \| None=Query(None), user_id: int \| None=Query(None), year: int \| None…`: 
- `async date_register(attendance_date: date \| None=Query(None, alias='date'), branch_id: int \| None=Query(Non…`: 
- `async mark_attendance(payload: HrAttendanceCreate, db: Session=Depends(get_db), user: User=Depends(require_hr…`: 
- `async delete_attendance(entry_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async bulk_mark(payload: HrAttendanceBulkPayload, db: Session=Depends(get_db), user: User=Depends(require_hr_…`: 
- `async import_template(_user: User=Depends(require_hr_import))`: 
- `async import_attendance(file: UploadFile=File(...), dry_run: bool=Query(False), db: Session=Depends(get_db), …`: 
- `async monthly_summary(year: int \| None=Query(None), month: int \| None=Query(None), branch_id: int \| None=Q…`: 
- `async export_summary(year: int \| None=Query(None), month: int \| None=Query(None), branch_id: int \| None=Qu…`: 
- `async request_regularization(payload: HrAttendanceRegularizationCreate, db: Session=Depends(get_db), user: Us…`: 
- `async my_regularizations(db: Session=Depends(get_db), user: User=Depends(require_me_view))`: 
- `async regularizations_pending_for_me(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async list_regularizations(status: str \| None=Query(None), user_id: int \| None=Query(None), profile_id: int…`: 
- `async approve_regularization(reg_id: int, payload: HrAttendanceRegularizationDecisionPayload \| None=None, db…`: 
- `async reject_regularization(reg_id: int, payload: HrAttendanceRegularizationDecisionPayload, db: Session=Depe…`: 
- `async cancel_regularization(reg_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _21 private name(s) not listed_

### `app/modules/hr/routes/attendance_periods.py`

HR — attendance period lock before the ADP payroll cut-off.

- class `HrPeriodLockPayload(BaseModel)`: 
- class `HrPeriodUnlockPayload(BaseModel)`: 
- `async list_periods(year: int \| None=Query(None), db: Session=Depends(get_db), _user: User=Depends(require_pe…`: 
- `async lock_period(payload: HrPeriodLockPayload, db: Session=Depends(get_db), user: User=Depends(require_perio…`: 
- `async unlock_period(period_id: int, payload: HrPeriodUnlockPayload, db: Session=Depends(get_db), user: User=D…`: 
- `async adp_export(year: int=Query(...), month: int=Query(..., ge=1, le=12), branch_id: int \| None=Query(None)…`: The ADP payroll input, released only for a locked period so the
- _2 private name(s) not listed_

### `app/modules/hr/routes/dashboard.py`

HR & Administration — HR dashboard.

- `get_hr_dashboard(db: Session=Depends(get_db), _user: User=Depends(require_hr))`: Headcount, joiners/exits this month, leave and attendance today,

### `app/modules/hr/routes/employee_import.py`

HR › Employees › Import from Excel: template, preview (nothing saved) and commit.

- `require_employee_create(user: User=Depends(require_hr))`: HR › Employees + the Create action (what + Add Employee needs).
- `async employee_import_template(db: Session=Depends(get_db), _user: User=Depends(require_employee_create))`: Excel template: one column per field still asked on the Add Employee form, plus an
- `async employee_import_preview(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(req…`: Check every row exactly as a normal save would — nothing is saved.
- `async employee_import_commit(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(requ…`: Save the rows that pass (each through the Add Employee save); rows with a problem are skipped and l…

### `app/modules/hr/routes/employees.py`

HR & Administration — employee directory and profiles.

- class `DocumentVerifyPayload(BaseModel)`: 
- `async list_employees(search: str \| None=Query(None, description='Name, email or employee code'), department_…`: Every portal user (paged, no fixed cap) left-joined with their HR
- `async get_my_profile(db: Session=Depends(get_db), user: User=Depends(require_me_view))`: The signed-in employee's own full record, PII included.
- `async update_my_profile(payload: HrEmployeeSelfUpdate, db: Session=Depends(get_db), user: User=Depends(requir…`: Employees may change only their personal contact details, addresses,
- `async list_my_documents(db: Session=Depends(get_db), user: User=Depends(require_me_view))`: 
- `async get_my_document_content(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_me_vi…`: 
- `async employee_directory(search: str \| None=Query(None), department: str \| None=Query(None), db: Session=De…`: Company directory for everyone: name, designation, department, plant,
- `async employee_org_chart(db: Session=Depends(get_db), _user: User=Depends(require_org_chart))`: Flat node list with manager_id links; the client builds the tree.
- `async workforce_form_rules(db: Session=Depends(get_db), _user: User=Depends(require_hr))`: Field rules of the dynamic workforce form: sections, per-field
- `async create_worker(payload: HrWorkerCreate, db: Session=Depends(get_db), user: User=Depends(require_hr))`: Add someone who works for us but has no work email / portal login —
- `async get_worker(profile_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async update_worker(profile_id: int, payload: HrWorkerUpdate, db: Session=Depends(get_db), user: User=Depends…`: 
- `async delete_worker(profile_id: int, db: Session=Depends(get_db), user: User=Depends(require_hr))`: Delete an HR record added by mistake (wrong import row, duplicate).
- class `AttachAccountIn(BaseModel)`: 
- `async linkable_records(search: str \| None=Query(None), db: Session=Depends(get_db), user: User=Depends(get_c…`: HR records with no portal account yet, not exited (admin only). The
- `async record_of_account(user_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: The HR record attached to an account, or null (admin only).
- `async attach_account(profile_id: int, payload: AttachAccountIn, db: Session=Depends(get_db), user: User=Depen…`: Attach a Microsoft account to an HR record that has none (admin only).
- `async list_worker_documents(profile_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async verify_worker_document(profile_id: int, document_id: int, payload: DocumentVerifyPayload, db: Session=D…`: HR marks a document Verified or Rejected (rejection needs remarks).
- `async upload_worker_document(profile_id: int, file: UploadFile=File(...), document_type: str \| None=Form(Non…`: 
- `async replace_worker_document(profile_id: int, document_id: int, file: UploadFile=File(...), remarks: str \| …`: Replace a document's file (HR, any document). The new file is verified again.
- `async get_worker_document_content(profile_id: int, document_id: int, db: Session=Depends(get_db), _user: User…`: 
- `async delete_worker_document(profile_id: int, document_id: int, db: Session=Depends(get_db), user: User=Depen…`: 
- `async get_employee(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async upsert_employee_profile(user_id: int, payload: HrEmployeeProfileUpdate, db: Session=Depends(get_db), us…`: Create the HR profile if it doesn't exist yet, otherwise update the
- `async list_employee_documents(user_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async verify_employee_document(user_id: int, document_id: int, payload: DocumentVerifyPayload, db: Session=De…`: HR marks a document Verified or Rejected (rejection needs remarks).
- `async upload_employee_document(user_id: int, file: UploadFile=File(...), document_type: str=Form(...), docume…`: 
- `async replace_employee_document(user_id: int, document_id: int, file: UploadFile=File(...), remarks: str \| N…`: Replace a document's file (HR, any document). The new file is verified again.
- `async get_employee_document_content(user_id: int, document_id: int, db: Session=Depends(get_db), _user: User=…`: 
- `async delete_employee_document(user_id: int, document_id: int, db: Session=Depends(get_db), user: User=Depend…`: 
- `async employee_record_history(profile_id: int, db: Session=Depends(get_db), user: User=Depends(require_hr))`: Every change to one employee record, newest first: record edits
- `async induction_certificate_pdf(profile_id: int, db: Session=Depends(get_db), user: User=Depends(require_hr))`: The company Induction certificate as a PDF — the Word document of record
- _15 private name(s) not listed_

### `app/modules/hr/routes/expense_posting.py`

Finance side of HR expense claims (PR05 posting).

- class `HrClaimPayPayload(BaseModel)`: 
- `async list_claims(status: str=Query('approved'), paid_within_days: int=Query(90, ge=1, le=3650), db: Session=…`: Old (pre-removal) HR expense claims Finance still has to settle.
- `async get_claim(claim_id: int, db: Session=Depends(get_db), _user: User=Depends(require_view))`: 
- `async post_claim(claim_id: int, db: Session=Depends(get_db), user: User=Depends(require_post))`: 
- `async pay_claim(claim_id: int, payload: HrClaimPayPayload, db: Session=Depends(get_db), user: User=Depends(re…`: 
- _2 private name(s) not listed_

### `app/modules/hr/routes/expenses.py`

HR & Administration — expense claims (EXP-YYYY-NNNN) with line items and

- `async expense_meta(_user: User=Depends(get_current_user))`: 
- `async list_my_claims(status_filter: str \| None=Query(None, alias='status'), db: Session=Depends(get_db), use…`: 
- `async list_linkable_trips(db: Session=Depends(get_db), user: User=Depends(require_me_view))`: The signed-in employee's approved/completed trips a claim can link to.
- `async list_claim_approvals(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async create_claim(payload: HrExpenseClaimCreate, db: Session=Depends(get_db), user: User=Depends(require_me_…`: 
- `async list_claims(status_filter: str \| None=Query(None, alias='status'), user_id: int \| None=None, date_fro…`: 
- `async get_claim(claim_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async update_claim(claim_id: int, payload: HrExpenseClaimUpdate, db: Session=Depends(get_db), user: User=Depe…`: 
- `async add_claim_item(claim_id: int, payload: HrExpenseClaimItemPayload, db: Session=Depends(get_db), user: Us…`: 
- `async update_claim_item(claim_id: int, item_id: int, payload: HrExpenseClaimItemUpdate, db: Session=Depends(g…`: 
- `async delete_claim_item(claim_id: int, item_id: int, db: Session=Depends(get_db), user: User=Depends(require_…`: 
- `async upload_item_receipt(claim_id: int, item_id: int, file: UploadFile=File(...), db: Session=Depends(get_db…`: 
- `async delete_item_receipt(claim_id: int, item_id: int, db: Session=Depends(get_db), user: User=Depends(requir…`: 
- `async get_item_receipt(claim_id: int, item_id: int, db: Session=Depends(get_db), user: User=Depends(get_curre…`: Receipt bytes streamed through the backend (never the raw SharePoint
- `async submit_claim(claim_id: int, db: Session=Depends(get_db), user: User=Depends(require_me_edit), backgroun…`: 
- `async approve_claim(claim_id: int, payload: HrExpenseClaimDecisionPayload, db: Session=Depends(get_db), user:…`: 
- `async reject_claim(claim_id: int, payload: HrExpenseClaimDecisionPayload, db: Session=Depends(get_db), user: …`: 
- `async cancel_claim(claim_id: int, payload: HrExpenseClaimDecisionPayload, db: Session=Depends(get_db), user: …`: 
- `async mark_claim_paid(claim_id: int, payload: HrExpenseClaimMarkPaidPayload, db: Session=Depends(get_db), use…`: 
- _14 private name(s) not listed_

### `app/modules/hr/routes/holidays.py`

HR & Administration — holiday calendar.

- `async holiday_branches(db: Session=Depends(get_db), _user: User=Depends(get_current_user))`: Plants for the calendar filter — read by My HR and every HR tab, so
- `async list_holidays(year: int \| None=Query(None), branch_id: int \| None=Query(None, description='Holidays t…`: 
- `async create_holiday(payload: HrHolidayCreate, db: Session=Depends(get_db), _user: User=Depends(require_hr_cr…`: 
- `async bulk_create_holidays(payload: HrHolidayBulkPayload, db: Session=Depends(get_db), _user: User=Depends(re…`: Adds every valid row; duplicates and bad rows are reported, not fatal.
- `async copy_year(payload: HrHolidayCopyPayload, db: Session=Depends(get_db), _user: User=Depends(require_hr_cr…`: Copies a year's holidays to another year on the same day and month
- `async update_holiday(holiday_id: int, payload: HrHolidayUpdate, db: Session=Depends(get_db), _user: User=Depe…`: 
- `async delete_holiday(holiday_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- _4 private name(s) not listed_

### `app/modules/hr/routes/leave.py`

HR & Administration — leave types, balances and requests.

- `async list_leave_types(include_inactive: bool=Query(False), db: Session=Depends(get_db), user: User=Depends(g…`: 
- `async create_leave_type(payload: HrLeaveTypeCreate, db: Session=Depends(get_db), _user: User=Depends(require_…`: 
- `async update_leave_type(type_id: int, payload: HrLeaveTypeUpdate, db: Session=Depends(get_db), _user: User=De…`: 
- `async my_balances(year: int \| None=Query(None), db: Session=Depends(get_db), user: User=Depends(require_me_v…`: 
- `async list_balances(year: int \| None=Query(None), profile_id: int \| None=Query(None), user_id: int \| None=…`: 
- `async allot_balances(payload: HrLeaveBalanceAllotPayload, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async adjust_balance(payload: HrLeaveBalanceAdjustPayload, db: Session=Depends(get_db), user: User=Depends(re…`: 
- `async my_requests(status: str \| None=Query(None), year: int \| None=Query(None), db: Session=Depends(get_db)…`: 
- `async pending_for_me(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async list_requests(status: str \| None=Query(None), profile_id: int \| None=Query(None), user_id: int \| Non…`: 
- `async preview_request(payload: HrLeaveRequestPreviewPayload, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async apply_leave(leave_type_id: int=Form(...), from_date: date=Form(...), to_date: date=Form(...), from_sess…`: 
- `async enter_leave_for_employee(profile_id: int=Form(...), leave_type_id: int=Form(...), from_date: date=Form(…`: HR enters leave for an employee who has no portal login (owner, 2026-12-08). There is nobody to app…
- `async get_request(request_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async upload_request_attachment(request_id: int, attachment: UploadFile=File(...), db: Session=Depends(get_db…`: 
- `async download_request_attachment(request_id: int, db: Session=Depends(get_db), user: User=Depends(get_curren…`: 
- `async approve_request(request_id: int, payload: HrLeaveRequestDecisionPayload \| None=None, db: Session=Depen…`: 
- `async reject_request(request_id: int, payload: HrLeaveRequestDecisionPayload, db: Session=Depends(get_db), us…`: 
- `async cancel_request(request_id: int, payload: HrLeaveRequestDecisionPayload \| None=None, db: Session=Depend…`: 
- _21 private name(s) not listed_

### `app/modules/hr/routes/lifecycle.py`

HR & Administration — joiner / mover / leaver events, checklist items and templates.

- `async lifecycle_meta(include_user_id: int \| None=None, include_profile_id: int \| None=None, db: Session=Dep…`: Enumerations plus the lookup lists the lifecycle forms need.
- `async my_checklist_tasks(status_filter: str \| None=Query('pending', alias='status'), db: Session=Depends(get…`: Checklist items assigned to me on open lifecycle events.
- `async lifecycle_counts(db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async list_events(event_type: str \| None=None, status_filter: str \| None=Query(None, alias='status'), user_…`: 
- `async list_user_events(user_id: int, db: Session=Depends(get_db), user: User=Depends(require_hr_lifecycle_rea…`: Lifecycle history of one employee (employee detail > Lifecycle tab).
- `async create_event(payload: HrLifecycleEventCreate, db: Session=Depends(get_db), user: User=Depends(require_h…`: 
- `async get_event(event_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async update_event(event_id: int, payload: HrLifecycleEventUpdate, db: Session=Depends(get_db), user: User=De…`: 
- `async cancel_event(event_id: int, payload: HrLifecycleEventCancelPayload, db: Session=Depends(get_db), user: …`: 
- `async link_user(event_id: int, payload: HrLifecycleEventLinkUserPayload, db: Session=Depends(get_db), user: U…`: Retired (owner, 2026-12-04): joinings are not linked to Microsoft accounts. Completing a joining
- `async event_impact(event_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: Preview of everything a completion would have to reassign, cancel or
- `async complete_event(event_id: int, payload: HrLifecycleEventCompletePayload, db: Session=Depends(get_db), us…`: 
- `async add_item(event_id: int, payload: HrChecklistItemCreate, db: Session=Depends(get_db), user: User=Depends…`: 
- `async update_item(item_id: int, payload: HrChecklistItemUpdate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async delete_item(item_id: int, db: Session=Depends(get_db), _user: User=Depends(require_checklist_edit))`: 
- `async list_templates(event_type: str \| None=None, include_inactive: bool=True, db: Session=Depends(get_db), …`: 
- `async create_template(payload: HrChecklistTemplateCreate, db: Session=Depends(get_db), _user: User=Depends(re…`: 
- `async update_template(template_id: int, payload: HrChecklistTemplateUpdate, db: Session=Depends(get_db), _use…`: 
- `async delete_template(template_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr_templates…`: Delete a template line. Checklist items already copied from it stay
- _14 private name(s) not listed_

### `app/modules/hr/routes/masters.py`

HR & Administration — designations, grades and shifts masters.

- `async get_lookups(include_inactive: bool=Query(False, description='Also return inactive masters and deactivat…`: Dropdown data for every HR form: departments, plants, designations,
- `async add_work_site(payload: HrQuickAdd, db: Session=Depends(get_db), user: User=Depends(require_employee_cre…`: Add a site by name (Add Employee form, "+ Add site" in the Plant / Site dropdown). The
- `async list_punch_locations(db: Session=Depends(get_db), _user: User=Depends(require_hr))`: Every site (with or without a map position), sorted by name.
- `async create_punch_location(payload: HrPunchLocationCreate, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async update_punch_location(site_id: int, payload: HrPunchLocationUpdate, db: Session=Depends(get_db), _user:…`: 
- `async add_department(payload: HrQuickAdd, db: Session=Depends(get_db), _user: User=Depends(require_employee_c…`: Add a department by name (Add Employee form, "+ Add department" in the Department dropdown),
- `async list_grades(include_inactive: bool=Query(True), search: str \| None=Query(None), db: Session=Depends(ge…`: 
- `async create_grade(payload: HrGradeCreate, db: Session=Depends(get_db), _user: User=Depends(require_hr_create…`: 
- `async update_grade(grade_id: int, payload: HrGradeUpdate, db: Session=Depends(get_db), _user: User=Depends(re…`: 
- `async delete_grade(grade_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async list_designations(include_inactive: bool=Query(True), department_id: int \| None=Query(None), search: s…`: 
- `async create_designation(payload: HrDesignationCreate, db: Session=Depends(get_db), _user: User=Depends(requi…`: 
- `async update_designation(designation_id: int, payload: HrDesignationUpdate, db: Session=Depends(get_db), _use…`: 
- `async delete_designation(designation_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- `async list_shifts(include_inactive: bool=Query(True), branch_id: int \| None=Query(None), search: str \| None…`: 
- `async create_shift(payload: HrShiftCreate, db: Session=Depends(get_db), _user: User=Depends(require_hr_create…`: 
- `async update_shift(shift_id: int, payload: HrShiftUpdate, db: Session=Depends(get_db), _user: User=Depends(re…`: 
- `async delete_shift(shift_id: int, db: Session=Depends(get_db), _user: User=Depends(require_hr))`: 
- _15 private name(s) not listed_

### `app/modules/hr/routes/org_assignments.py`

HR — time-sliced org assignment (PA30 IT0001) and effective-dated actions (PA40).

- class `HrAssignmentChangePayload(BaseModel)`: 
- class `HrApplyNowPayload(BaseModel)`: 
- `async headcount_as_of(on: date=Query(..., alias='date'), branch_id: int \| None=Query(None), department_id: i…`: Who was where on a date — from the assignment history; employees with
- `async assignment_history(user_id: int, db: Session=Depends(get_db), user: User=Depends(require_view))`: 
- `async change_assignment(user_id: int, payload: HrAssignmentChangePayload, db: Session=Depends(get_db), user: …`: Record an org change from `valid_from` (IT0001 new validity period).
- `async withdraw_future_change(slice_id: int, db: Session=Depends(get_db), user: User=Depends(require_edit))`: 
- `async scheduled_actions(db: Session=Depends(get_db), user: User=Depends(require_lc_view))`: 
- `async apply_now(event_id: int, payload: HrApplyNowPayload, db: Session=Depends(get_db), user: User=Depends(re…`: HR override: apply a scheduled move before its effective date
- _4 private name(s) not listed_

### `app/modules/hr/routes/org_chart.py`

HR › Org Chart — the reporting tree only (owner, 2026-12-04: Positions,

- `get_graph(include_workers: bool=True, include_contract: bool=False, db: Session=Depends(get_db), user: User=D…`: Everybody on the chart in one payload: people, their lines, team counts, departments, and what the …
- `log_export(payload: ExportLogPayload, db: Session=Depends(get_db), user: User=Depends(require_export))`: The page exports PNG / PDF in the browser; this records that it happened (audit).

### `app/modules/hr/routes/punches.py`

HR — biometric punch log import and evaluation (time events).

- class `HrPunchEvaluatePayload(BaseModel)`: 
- `async punch_template(_user: User=Depends(require_punch_import))`: 
- `async import_punch_log(file: UploadFile=File(...), dry_run: bool=Query(False), db: Session=Depends(get_db), u…`: 
- `async list_punches(profile_id: int \| None=Query(None), user_id: int \| None=Query(None), from_date: date=Que…`: 
- `async evaluate_punches(payload: HrPunchEvaluatePayload, db: Session=Depends(get_db), user: User=Depends(requi…`: 
- class `HrGeoPunchDecisionPayload(BaseModel)`: 
- `async geo_punches_pending_for_me(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Outside-location phone punches waiting for the signed-in user's decision.
- `async approve_geo_punch(punch_id: int, payload: HrGeoPunchDecisionPayload \| None=None, db: Session=Depends(g…`: 
- `async reject_geo_punch(punch_id: int, payload: HrGeoPunchDecisionPayload, db: Session=Depends(get_db), user: …`: 
- _6 private name(s) not listed_

### `app/modules/hr/routes/registers.py`

HR — statutory registers (Factories Act Form 12, Form 25 muster roll,

- class `HrRegisterGeneratePayload(BaseModel)`: 
- `allowed_branch_ids(db: Session, user: User)`: Plants whose registers `user` may open: None = every plant (organization-wide HR data access); the …
- `ensure_branch_allowed(db: Session, user: User, branch_id: int)`: 403 with the reason when a register of plant `branch_id` is outside the user's HR data access.
- `async register_types(_user: User=Depends(require_view))`: 
- `async list_registers(branch_id: int \| None=Query(None), register_type: str \| None=Query(None), db: Session=…`: 
- `async generate_register(payload: HrRegisterGeneratePayload, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async preview_register(register_id: int, db: Session=Depends(get_db), _user: User=Depends(require_view))`: 
- `async register_xlsx(register_id: int, db: Session=Depends(get_db), user: User=Depends(require_export))`: 
- _5 private name(s) not listed_

### `app/modules/hr/routes/roster.py`

HR — shift roster (PT01): patterns, roster grid, generation and CSV upload.

- class `HrShiftPatternCreate(BaseModel)`: 
- class `HrShiftPatternUpdate(BaseModel)`: 
- class `HrRosterCell(BaseModel)`: 
- class `HrRosterCellsPayload(BaseModel)`: 
- class `HrRosterGeneratePayload(BaseModel)`: 
- `async list_patterns(db: Session=Depends(get_db), _user: User=Depends(require_view))`: 
- `async create_pattern(payload: HrShiftPatternCreate, db: Session=Depends(get_db), user: User=Depends(require_m…`: 
- `async update_pattern(pattern_id: int, payload: HrShiftPatternUpdate, db: Session=Depends(get_db), _user: User…`: 
- `async roster_grid(from_date: date=Query(..., alias='from'), to_date: date=Query(..., alias='to'), branch_id: …`: 
- `async set_cells(payload: HrRosterCellsPayload, db: Session=Depends(get_db), user: User=Depends(require_roster…`: 
- `async generate_roster(payload: HrRosterGeneratePayload, db: Session=Depends(get_db), user: User=Depends(requi…`: 
- `async roster_template(_user: User=Depends(require_roster_import))`: 
- `async import_roster(file: UploadFile=File(...), dry_run: bool=Query(False), db: Session=Depends(get_db), user…`: 
- _2 private name(s) not listed_

### `app/modules/hr/routes/safety.py`

HR & Administration › Safety — EHS incident register (SAP EHS CBIH).

- `async safety_meta(db: Session=Depends(get_db), _user: User=Depends(get_current_user))`: 
- `async list_incidents(status: str \| None=Query(None), incident_type: str \| None=Query(None), severity: str \…`: 
- `async my_incidents(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Incidents I reported, investigate, own a CAPA on, or was involved in (My HR).
- `async my_actions(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async create_incident(payload: HrSafetyIncidentCreate, db: Session=Depends(get_db), user: User=Depends(get_cu…`: 
- `async get_incident(incident_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async update_incident(incident_id: int, payload: HrSafetyIncidentUpdate, db: Session=Depends(get_db), user: U…`: 
- `async delete_incident(incident_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async add_person(incident_id: int, payload: HrSafetyPersonPayload, db: Session=Depends(get_db), user: User=De…`: 
- `async update_person(incident_id: int, person_id: int, payload: HrSafetyPersonPayload, db: Session=Depends(get…`: 
- `async remove_person(incident_id: int, person_id: int, db: Session=Depends(get_db), user: User=Depends(get_cur…`: 
- `async start_investigation(incident_id: int, payload: HrSafetyIncidentInvestigatePayload, db: Session=Depends(…`: 
- `async save_investigation(incident_id: int, payload: HrSafetyIncidentInvestigationPayload, db: Session=Depends…`: 
- `async add_action(incident_id: int, payload: HrSafetyActionPayload, db: Session=Depends(get_db), user: User=De…`: 
- `async update_action(incident_id: int, action_id: int, payload: HrSafetyActionUpdate, db: Session=Depends(get_…`: 
- `async complete_action(incident_id: int, action_id: int, payload: HrSafetyActionCompletePayload, db: Session=D…`: 
- `async cancel_action(incident_id: int, action_id: int, payload: HrSafetyActionCompletePayload, db: Session=Dep…`: 
- `async save_statutory(incident_id: int, payload: HrSafetyIncidentStatutoryPayload, db: Session=Depends(get_db)…`: 
- `async submit_closure(incident_id: int, payload: HrSafetyIncidentClosePayload, db: Session=Depends(get_db), us…`: 
- `async withdraw_closure(incident_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async upload_attachment(incident_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: User…`: 
- `async get_attachment(incident_id: int, att_id: int, db: Session=Depends(get_db), user: User=Depends(get_curre…`: 
- `async delete_attachment(incident_id: int, att_id: int, db: Session=Depends(get_db), user: User=Depends(get_cu…`: 
- `async accident_register(date_from: date \| None=Query(None), date_to: date \| None=Query(None), branch_id: in…`: Register of accidents and dangerous occurrences (Factories Rules Form 26 layout).
- `async export_register(date_from: date \| None=Query(None), date_to: date \| None=Query(None), branch_id: int …`: 
- `async safety_stats(date_from: date \| None=Query(None), date_to: date \| None=Query(None), branch_id: int \| …`: 
- `async form18_pdf(incident_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _25 private name(s) not listed_

### `app/modules/hr/routes/settings.py`

GET/PUT /hr/settings and POST /hr/settings/reset/{key} — the shared

- class `ScenarioDay(BaseModel)`: 
- class `ScenarioIn(BaseModel)`: 
- `async sandwich_scenario(payload: ScenarioIn, db: Session=Depends(get_db), _user: User=Depends(require_hr_tab(…`: 

### `app/modules/hr/routes/time_evaluation.py`

HR & Administration — time evaluation (SAP PT60) and overtime approvals.

- `ot_used_in_quarter(db: Session, profile_id: int, d: date, *, with_pending: bool, exclude_id: int \| None=None)`: Overtime minutes already taken in d's quarter by an HR record: approved, plus
- `async my_time_evaluation(year: int \| None=Query(None), month: int \| None=Query(None), db: Session=Depends(g…`: 
- `async record_time_evaluation(profile_id: int, year: int \| None=Query(None), month: int \| None=Query(None), …`: One employee's month by HR record — also for people with no portal login.
- `async employee_time_evaluation(user_id: int, year: int \| None=Query(None), month: int \| None=Query(None), d…`: Kept for installed apps: the account is resolved to its HR record.
- `async month_time_evaluation(year: int \| None=Query(None), month: int \| None=Query(None), branch_id: int \| …`: 
- `async export_time_evaluation(year: int \| None=Query(None), month: int \| None=Query(None), branch_id: int \|…`: 
- `async claim_overtime(payload: HrOvertimeCreate, db: Session=Depends(get_db), user: User=Depends(require_me_cr…`: 
- `async enter_overtime_for_employee(payload: HrOvertimeForEmployee, db: Session=Depends(get_db), user: User=Dep…`: HR enters overtime for an employee record that has NO portal login. It is saved approved
- `async generate_overtime(payload: HrOvertimeGeneratePayload, db: Session=Depends(get_db), user: User=Depends(r…`: Raise an OT approval for every day of the month whose computed OT has no live request, for people w…
- `async my_overtime(db: Session=Depends(get_db), user: User=Depends(require_me_view))`: 
- `async overtime_pending_for_me(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async list_overtime(status: str \| None=Query(None), profile_id: int \| None=Query(None), user_id: int \| Non…`: 
- `async approve_overtime(ot_id: int, payload: HrOvertimeDecisionPayload \| None=None, db: Session=Depends(get_d…`: 
- `async reject_overtime(ot_id: int, payload: HrOvertimeDecisionPayload, db: Session=Depends(get_db), user: User…`: 
- `async cancel_overtime(ot_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _20 private name(s) not listed_

### `app/modules/hr/routes/travel.py`

HR & Administration — business travel requests (TR-YYYY-NNNN).

- `async list_my_travel(status_filter: str \| None=Query(None, alias='status'), db: Session=Depends(get_db), use…`: 
- `async list_travel_approvals(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Pending requests waiting for the signed-in user: the engine's inbox for
- `async create_travel_request(payload: HrTravelRequestCreate, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async travel_meta(_user: User=Depends(get_current_user))`: 
- `async list_travel_requests(status_filter: str \| None=Query(None, alias='status'), user_id: int \| None=None,…`: 
- `async get_travel_request(request_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async update_travel_request(request_id: int, payload: HrTravelRequestUpdate, db: Session=Depends(get_db), use…`: 
- `async approve_travel_request(request_id: int, payload: HrTravelRequestDecisionPayload, db: Session=Depends(ge…`: 
- `async reject_travel_request(request_id: int, payload: HrTravelRequestDecisionPayload, db: Session=Depends(get…`: 
- `async cancel_travel_request(request_id: int, payload: HrTravelRequestDecisionPayload, db: Session=Depends(get…`: 
- `async complete_travel_request(request_id: int, payload: HrTravelRequestDecisionPayload, db: Session=Depends(g…`: 
- `async upload_travel_attachments(request_id: int, files: list[UploadFile]=File(...), doc_type: str=Form('other…`: Add one or more files. The traveller (hr:me:edit) or the HR travel team
- `async get_travel_attachment(request_id: int, attachment_id: int, download: bool=Query(False), db: Session=Dep…`: File bytes through the backend (never the raw SharePoint link), so only
- `async delete_travel_attachment(request_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=D…`: The person who uploaded a file may remove it while the request is still pending.
- _17 private name(s) not listed_

### `app/modules/hr/routes/visitors.py`

HR & Administration — visitor / gate management.

- `async list_my_visitors(status_filter: str \| None=Query(None, alias='status'), db: Session=Depends(get_db), u…`: 
- `async create_visitor(payload: HrVisitorCreate, db: Session=Depends(get_db), user: User=Depends(get_current_us…`: Pre-register a visitor. Non-HR users are always the host. Reception
- `async visitor_board(on_date: date \| None=Query(None, alias='date'), branch_id: int \| None=None, db: Session…`: Reception board for one day: expected today, everyone still inside
- `async list_visitors(date_from: date \| None=None, date_to: date \| None=None, branch_id: int \| None=None, ho…`: 
- `async get_visitor(visitor_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async update_visitor(visitor_id: int, payload: HrVisitorUpdate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async check_in_visitor(visitor_id: int, payload: HrVisitorCheckInPayload, db: Session=Depends(get_db), _user:…`: 
- `async check_out_visitor(visitor_id: int, payload: HrVisitorCheckOutPayload, db: Session=Depends(get_db), _use…`: 
- `async cancel_visitor(visitor_id: int, payload: HrVisitorCancelPayload, db: Session=Depends(get_db), user: Use…`: 
- _8 private name(s) not listed_

### `app/modules/hr/schemas/asset.py`

- class `HrAssetAssignmentResponse(BaseModel)`: 
- class `HrAssetCreate(BaseModel)`: 
- class `HrAssetUpdate(BaseModel)`: 
- class `HrAssetIssuePayload(BaseModel)`: 
- class `HrAssetReturnPayload(BaseModel)`: 
- class `HrAssetStatusPayload(BaseModel)`: 
- class `HrAssetResponse(BaseModel)`: 

### `app/modules/hr/schemas/attendance.py`

- class `HrAttendanceCreate(BaseModel)`: Upsert one employee's attendance for one date (HR). The employee is the HR record
- class `HrAttendanceBulkPayload(BaseModel)`: 
- class `HrAttendanceCheckPayload(BaseModel)`: My HR check-in / check-out: the phone's position at that moment
- class `HrAttendanceResponse(BaseModel)`: 
- class `HrAttendanceRegularizationCreate(BaseModel)`: 
- class `HrAttendanceRegularizationDecisionPayload(BaseModel)`: 
- class `HrAttendanceRegularizationResponse(BaseModel)`: 

### `app/modules/hr/schemas/checklist_template.py`

Schemas for lifecycle checklist templates (HR > Masters).

- class `HrChecklistTemplateCreate(BaseModel)`: 
- class `HrChecklistTemplateUpdate(BaseModel)`: 
- class `HrChecklistTemplateResponse(BaseModel)`: 

### `app/modules/hr/schemas/dashboard.py`

HR dashboard response DTOs (Integration agent).

- class `HrDashboardCount(BaseModel)`: 
- class `HrDashboardHeadcount(BaseModel)`: 
- class `HrDashboardPerson(BaseModel)`: 
- class `HrDashboardOnLeave(BaseModel)`: 
- class `HrDashboardAttendance(BaseModel)`: 
- class `HrDashboardPending(BaseModel)`: 
- class `HrDashboardApprovals(BaseModel)`: 
- class `HrDashboardEvent(BaseModel)`: 
- class `HrDashboardLifecycle(BaseModel)`: 
- class `HrDashboardAssets(BaseModel)`: 
- class `HrDashboardVisitor(BaseModel)`: 
- class `HrDashboardVisitors(BaseModel)`: 
- class `HrDashboardProbationItem(BaseModel)`: 
- class `HrDashboardProbation(BaseModel)`: 
- class `HrDashboardResponse(BaseModel)`: 

### `app/modules/hr/schemas/employee_profile.py`

Schemas for HR employee profiles, the employee list, the directory and

- `aadhaar_checksum_ok(number: str)`: 
- `clean_aadhaar(v: str \| None)`: 12 digits, not starting with 0 or 1, valid check digit; else a plain-words error.
- class `HrFamilyMember(BaseModel)`: One family member on the employee record (stored in hr_employee_profiles.family_members).
- class `HrAttendanceCodeIn(BaseModel)`: Attendance ID: the person's User ID on one biometric machine (blank = remove).
- class `HrEmployeeProfileUpdate(_PersonalFields)`: HR create-or-update payload (PATCH /hr/employees/{user_id}); partial —
- class `HrWorkerUpdate(HrEmployeeProfileUpdate)`: PATCH /hr/employees/workers/{profile_id} — an employee with no portal
- `compose_name(m)`: full_name <-> first / middle / last. Parts win when any is sent.
- class `HrWorkerCreate(HrWorkerUpdate)`: POST /hr/employees/workers — add someone who works for us but has no
- class `HrEmployeeSelfUpdate(_PersonalFields)`: PATCH /hr/employees/me — personal fields only, never org fields.
- class `HrEmployeeProfileResponse(BaseModel)`: Full employee record (user + profile), PII included. Only returned to
- class `HrEmployeeListItem(BaseModel)`: One row of the HR employee list. No PII. Rows without a portal
- class `HrEmployeeListResponse(BaseModel)`: 
- class `HrDirectoryEntry(BaseModel)`: Directory / org-chart row — deliberately minimal and PII-free.
- class `HrOrgChartResponse(BaseModel)`: 
- _2 private name(s) not listed_

### `app/modules/hr/schemas/expense.py`

- class `HrExpenseClaimItemPayload(BaseModel)`: 
- class `HrExpenseClaimItemUpdate(BaseModel)`: 
- class `HrExpenseClaimItemResponse(BaseModel)`: 
- class `HrExpenseClaimCreate(BaseModel)`: 
- class `HrExpenseClaimUpdate(BaseModel)`: 
- class `HrExpenseClaimDecisionPayload(BaseModel)`: 
- class `HrExpenseClaimMarkPaidPayload(BaseModel)`: 
- class `HrExpenseClaimResponse(BaseModel)`: 

### `app/modules/hr/schemas/geo_punch.py`

HR › Masters › Punch Locations (hr_work_sites with a map position).

- class `HrPunchLocationBase(BaseModel)`: 
- class `HrPunchLocationCreate(HrPunchLocationBase)`: 
- class `HrPunchLocationUpdate(HrPunchLocationBase)`: 
- class `HrPunchLocationResponse(BaseModel)`: 

### `app/modules/hr/schemas/holiday.py`

- class `HrHolidayCreate(BaseModel)`: 
- class `HrHolidayUpdate(BaseModel)`: 
- class `HrHolidayBulkPayload(BaseModel)`: 
- class `HrHolidayCopyPayload(BaseModel)`: 
- class `HrHolidayResponse(BaseModel)`: 

### `app/modules/hr/schemas/leave.py`

- class `HrLeaveTypeCreate(BaseModel)`: 
- class `HrLeaveTypeUpdate(BaseModel)`: 
- class `HrLeaveTypeResponse(BaseModel)`: 
- class `HrLeaveBalanceAllotPayload(BaseModel)`: 
- class `HrLeaveBalanceAdjustPayload(BaseModel)`: 
- class `HrLeaveBalanceResponse(BaseModel)`: 
- class `HrLeaveRequestPreviewPayload(BaseModel)`: 
- class `HrLeaveRequestDecisionPayload(BaseModel)`: 
- class `HrLeaveDayPortion(BaseModel)`: 
- class `HrLeaveRequestPreviewResponse(BaseModel)`: 
- class `HrLeaveRequestResponse(BaseModel)`: 

### `app/modules/hr/schemas/lifecycle.py`

Schemas for HR lifecycle events (joiner / mover / leaver) and their

- class `HrChecklistItemCreate(BaseModel)`: 
- class `HrChecklistItemUpdate(BaseModel)`: HR may change every field; an item owner without the hr app may
- class `HrChecklistItemResponse(BaseModel)`: 
- class `HrChecklistTaskResponse(HrChecklistItemResponse)`: A checklist item shown in "my tasks", with its event context.
- class `HrLifecycleEventCreate(BaseModel)`: 
- class `HrLifecycleEventUpdate(BaseModel)`: 
- class `HrLifecycleEventCancelPayload(BaseModel)`: 
- class `HrLifecycleEventLinkUserPayload(BaseModel)`: Either an explicit portal user id, or leave both empty to look the
- class `HrLifecycleEventCompletePayload(BaseModel)`: 
- class `HrLifecycleEventResponse(BaseModel)`: 

### `app/modules/hr/schemas/masters.py`

Schemas for the HR masters: grades, designations and shifts.

- class `HrGradeCreate(_CodeNameClean)`: 
- class `HrGradeUpdate(_CodeNameClean)`: 
- class `HrGradeResponse(BaseModel)`: 
- class `HrDesignationCreate(_CodeNameClean)`: 
- class `HrDesignationUpdate(_CodeNameClean)`: 
- class `HrDesignationResponse(BaseModel)`: 
- class `HrShiftCreate(_CodeNameClean)`: 
- class `HrShiftUpdate(_CodeNameClean)`: 
- class `HrShiftResponse(BaseModel)`: 
- class `HrLookupOption(BaseModel)`: 
- class `HrLookupUser(BaseModel)`: 
- class `HrLookupsResponse(BaseModel)`: Everything the HR forms need for their dropdowns in one call. The
- class `HrLookupPerson(BaseModel)`: One HR employee record, with or without a portal login.
- class `HrQuickAdd(BaseModel)`: Add a site / department by name, from the employee form. branch_id: the plant it falls
- _3 private name(s) not listed_

### `app/modules/hr/schemas/org_chart.py`

HR › Org Chart — request and response schemas.

- class `OrgInfo(BaseModel)`: 
- class `OrgCounts(BaseModel)`: 
- class `OrgNodeHr(BaseModel)`: Only returned to HR editors (HR › Org Chart › Edit).
- class `OrgNodeOut(BaseModel)`: 
- class `OrgEdgeOut(BaseModel)`: 
- class `OrgDeptOut(BaseModel)`: 
- class `OrgCan(BaseModel)`: 
- class `OrgDataCheck(BaseModel)`: HR editors only: what the chart had to repair to draw itself.
- class `OrgGraphOut(BaseModel)`: 
- class `ExportLogPayload(_Strict)`: 
- _1 private name(s) not listed_

### `app/modules/hr/schemas/overtime.py`

- class `HrOvertimeCreate(BaseModel)`: Employee claims the overtime time evaluation computed for one day.
- class `HrOvertimeGeneratePayload(BaseModel)`: HR raises OT approvals for every computed-OT day of a month that has
- class `HrOvertimeForEmployee(BaseModel)`: HR enters overtime for an employee record that has no portal login (saved approved at once).
- class `HrOvertimeDecisionPayload(BaseModel)`: 
- class `HrOvertimeResponse(BaseModel)`: 

### `app/modules/hr/schemas/safety.py`

- class `HrSafetyAttachmentResponse(BaseModel)`: 
- class `HrSafetyWitness(BaseModel)`: 
- class `HrSafetyPersonPayload(BaseModel)`: 
- class `HrSafetyPersonResponse(BaseModel)`: 
- class `HrSafetyActionPayload(BaseModel)`: 
- class `HrSafetyActionUpdate(BaseModel)`: 
- class `HrSafetyActionCompletePayload(BaseModel)`: 
- class `HrSafetyActionResponse(BaseModel)`: 
- class `HrSafetyIncidentCreate(BaseModel)`: 
- class `HrSafetyIncidentUpdate(BaseModel)`: 
- class `HrSafetyIncidentInvestigatePayload(BaseModel)`: 
- class `HrSafetyIncidentInvestigationPayload(BaseModel)`: 
- class `HrSafetyIncidentStatutoryPayload(BaseModel)`: 
- class `HrSafetyIncidentClosePayload(BaseModel)`: 
- class `HrSafetyIncidentResponse(BaseModel)`: 

### `app/modules/hr/schemas/travel.py`

- class `HrTravelRequestCreate(BaseModel)`: 
- class `HrTravelRequestUpdate(BaseModel)`: 
- class `HrTravelRequestDecisionPayload(BaseModel)`: 
- class `HrTravelRequestResponse(BaseModel)`: 
- class `HrTravelAttachmentResponse(BaseModel)`: 

### `app/modules/hr/schemas/visitor.py`

- class `HrVisitorCreate(BaseModel)`: 
- class `HrVisitorUpdate(BaseModel)`: 
- class `HrVisitorCheckInPayload(BaseModel)`: 
- class `HrVisitorCheckOutPayload(BaseModel)`: 
- class `HrVisitorCancelPayload(BaseModel)`: 
- class `HrVisitorResponse(BaseModel)`: 
- class `HrVisitorBoardResponse(BaseModel)`: 

### `app/modules/hr/services/access.py`

Access helpers shared by every HR route file.

- `require_hr(user: User=Depends(get_current_user))`: FastAPI dependency: `user: User = Depends(require_hr)`.
- `require_hr_module(user: User=Depends(get_current_user))`: Router-level gate on every HR route (wired in main.py): only users who
- `require_hr_tab(subtab: str \| tuple[str, ...], action: str \| None=None)`: Dependency factory for HR-team endpoints: `require_hr` plus the HR
- `is_hr(user: User \| None)`: True if `user` has the hr app (admins always do).
- `is_hr_for(user: User \| None, subtab: str \| tuple[str, ...])`: `is_hr` narrowed by the HR Permission Matrix for one tab, or any of a
- `ensure_self_or_hr(user: User, owner_id: int \| None, me_action: str, hr_tab: str, hr_action: str)`: One endpoint serving both the record's owner (self-service, needs
- `can_hr(user: User \| None, tab: str, action: str)`: User may do `action` on HR › `tab` (deny by default; admins pass).
- `can_decide(user: User, approver_id: int \| None, requester_id: int, action: str='approve', tabs: tuple[str, .…`: Whether `user` may approve/reject a request raised by `requester_id`.
- `ensure_can_decide(user: User, approver_id: int \| None, requester_id: int, what: str='request', action: str='…`: Raise a 403 explaining why `user` can't decide this `what`.
- _2 private name(s) not listed_

### `app/modules/hr/services/admin_common.py`

Shared helpers for the HR administration services (assets, visitors,

- `users_by_id(db: Session, ids: Iterable[int \| None])`: One query for every user id referenced by a page of records.
- `branches_by_id(db: Session, ids: Iterable[int \| None])`: 
- `employee_codes(db: Session, ids: Iterable[int \| None])`: Work ID (HR employee code) per user id, one query for a whole page of
- `work_id_user_ids(db: Session, term: str)`: Sub-query of user ids whose Work ID matches an escaped ILIKE term, for
- `user_ids_matching(db: Session, term: str)`: User ids whose name, email or Work ID matches an escaped ILIKE term.
- `display_name(user: User \| None)`: 
- `require_active_user(db: Session, user_id: int, role: str='employee')`: Fetch a user that a record is being pointed at (holder, host...).
- `require_branch(db: Session, branch_id: int \| None)`: 
- `require_choice(value: str \| None, allowed: tuple[str, ...], field: str)`: 
- `require_sharepoint(site_id: str \| None)`: 

### `app/modules/hr/services/approvals.py`

HR approvals on the central approval engine, and HR's data-scope tables.

- `ensure_scope_unless_party(db: Session, user: User, record, *party_ids: int \| None)`: `ensure_in_scope` for HR-side access. The record's own parties (the
- `row_scope_filter(db: Session, viewer: User, model)`: SQL filter on rows of a record-keyed table (`model.profile_id`): the rows of every HR record inside…
- `ensure_row_in_scope(db: Session, viewer: User, record)`: 403 with the reason when a record-keyed row (leave request, correction, overtime ...) belongs to so…
- `employee_scope_filter(db: Session, viewer: User)`: SQL filter on User rows for HR's employee screens (the employee list
- `ensure_employee_in_scope(db: Session, viewer: User, target: User)`: 
- `worker_scope_filter(db: Session, viewer: User)`: employee_scope_filter for people WITHOUT a portal account, as a SQL
- `record_scope_filter(db: Session, viewer: User)`: The viewer's HR data access as ONE SQL filter on HrEmployeeProfile rows,
- `ensure_record_in_scope(db: Session, viewer: User, profile: HrEmployeeProfile)`: 403 with the reason when an HR record is outside the viewer's HR data access.
- `ensure_worker_in_scope(db: Session, viewer: User, profile: HrEmployeeProfile)`: 
- `default_stages(subtab_key: str \| None=None)`: Reporting manager; HR approvers (hr:approvals:approve, or the request's
- `check_decider_scope(db: Session, req: ApprovalRequest, step: ApprovalRequestStep, user: User, decision: str)`: Engine validate_decision for every HR type (security review 2026-12-07).
- `register_hr_type(key: str, subtab_key: str, label: str, entity_type: str, url: str, on_decided: Callable, des…`: 
- `submit(db: Session, key: str, *, entity_id: int, requester: User, title: str, reference: str, amount: float \…`: engine.submit with the requester's plant. Raises the engine's 422 when
- `open_request(db: Session, entity_type: str, entity_id: int)`: 
- `is_engine_routed(db: Session, entity_type: str, entity_id: int)`: 
- `latest_by_entity(db: Session, entity_type: str, ids)`: 
- `engine_tracked_ids(entity_type: str)`: Sub-select of record ids that have (or had) an engine request.
- `inbox_ids(db: Session, user: User, entity_type: str)`: Records of this type waiting for `user` in the engine (as approver,
- `can_decide_engine(db: Session, user: User, req: ApprovalRequest \| None)`: 
- `decide(db: Session, entity_type: str, entity_id: int, user: User, approve: bool, comment: str \| None, *, wha…`: Decide through the engine when the record has a live engine request.
- `decision_comment(req: ApprovalRequest, actor: User)`: The comment `actor` left on the step that finished `req`.
- `withdraw(db: Session, entity_type: str, entity_id: int, actor: User, reason: str \| None=None)`: Close the record's live engine request because the record itself was
- `reroute_requester_steps(db: Session, requester_id: int, old_mgr_id: int, new_mgr_id: int \| None, actor: User…`: A requester's manager changed: their open HR approval steps addressed
- `pending_steps_of(db: Session, user_id: int)`: Every open engine approval step (any module) addressed to `user_id` —
- `hand_over_engine_steps(db: Session, from_user: User, to_user: User, actor: User, reason: str)`: engine.reassign_pending for an exit / mover handover. Steps of requests
- _5 private name(s) not listed_

### `app/modules/hr/services/assignments.py`

Time-sliced org assignment (SAP PA30 IT0001) — see models/assignment.py.

- `current_values(user: User, profile: HrEmployeeProfile \| None)`: 
- `slices(db: Session, user_id: int)`: 
- `slice_on(db: Session, user_id: int, d: date)`: 
- `validate_cost_center(db: Session, cost_center_id: int \| None, branch_id: int \| None)`: A cost center must be active and, when the plant is set, belong to it
- `record_slice(db: Session, *, user_id: int, valid_from: date, values: dict, source: str, actor_id: int \| None…`: Write the slice starting `valid_from`. Returns it, or None when the
- `ensure_baseline(db: Session, user: User, values: dict, actor_id: int \| None)`: First slice for an employee with no history: their values as they
- `sync_from_profile(db: Session, user: User, before: dict \| None, after: dict, *, valid_from: date \| None=Non…`: Record an applied change: `before` = values before the edit (None =
- `apply_slice(db: Session, row: HrEmployeeAssignment, actor: User \| None)`: Write a slice's values onto the profile and User (current data).
- `apply_due(db: Session, today: date \| None=None, actor: User \| None=None)`: Apply every future-dated slice whose date has come (latest per
- `close_on_exit(db: Session, user_id: int, exit_date: date)`: 
- `delete_future(db: Session, row: HrEmployeeAssignment)`: 
- `as_of(db: Session, d: date)`: 
- _2 private name(s) not listed_

### `app/modules/hr/services/attendance.py`

Attendance helpers: upserts, computed day statuses, late detection,

- `my_record(db: Session, user)`: The HR record of the signed-in account (the person attendance is kept on), or 404 with the fix.
- `month_bounds(year: int, month: int)`: 
- `combine_ist(d: date, t: time \| None)`: 
- `resolve_check_times(d: date, check_in: time \| None, check_out: time \| None, shift: HrShift \| None)`: 
- `late_minutes(check_in: datetime \| None, shift: HrShift \| None)`: Minutes after (shift start + grace). None when there is no check-in or
- `fmt_time(dt: datetime \| None)`: 
- `upsert_attendance(db: Session, *, profile_id: int, attendance_date: date, status: str, source: str, actor_id:…`: Returns (row, created). The person is the HR record (`profile_id`); `user_id`
- class `DayView()`: 
  - `as_dict(self)`
- `day_view(cache: CalendarCache, ctx: EmployeeContext, d: date, row: HrAttendance \| None, today: date \| None=…`: 
- `rows_for(db: Session, profile_ids: list[int], start: date, end: date)`: Stored attendance rows keyed (HR record id, date).
- `month_days(cache: CalendarCache, ctx: EmployeeContext, start: date, end: date, rows: dict[tuple[int, date], H…`: 
- `summarize(days: list[DayView])`: 
- `parse_date_cell(value: str)`: 
- `parse_time_cell(value: str)`: time, None for empty, or 'invalid'.
- `read_csv(content: bytes)`: 

### `app/modules/hr/services/biometric.py`

eSSL / ZKTeco machines (ADMS push) — punches into attendance, connection state.

- class `IngestResult()`: 
- `code_map(db: Session)`: (machine serial, User ID upper-case) -> HR employee record id (with or without a portal login), from
- `ingest_attlog(db: Session, device: HrBiometricDevice, body: str, codes: dict[tuple[str, str], int] \| None=No…`: Store an ATTLOG batch as punches (flush only; the caller commits).
- `evaluate(db: Session, days: set)`: Re-build attendance for the touched (HR record id, date) days; returns days changed.
- `reprocess_all(db: Session, serial_no: str \| None=None)`: Read every stored machine punch batch again (e.g. after Employee IDs were fixed).
- `connection_state(d: HrBiometricDevice, now: datetime \| None=None)`: Plain status for one machine: online / offline / switched off, and the last test.
- _1 private name(s) not listed_

### `app/modules/hr/services/biometric_codes.py`

Attendance IDs: an employee's User ID / PIN on each biometric machine (owner, 2026-12-08).

- `clean_code(raw: str \| None)`: 
- `device_label(d: HrBiometricDevice)`: 
- `code_map(db: Session)`: (machine serial, User ID upper-case) -> HR employee record id, for EVERY record -
- `profile_map(db: Session)`: (machine serial, User ID upper-case) -> employee record (with or without a login).
- `codes_of(db: Session, profile_id: int \| None)`: 
- `save_codes(db: Session, profile: HrEmployeeProfile, items: list[dict], actor: User)`: Replace the record's Attendance IDs with `items` ({device_id, code}); a blank code removes
- `link_code(db: Session, device_id: int, code: str, profile_id: int, actor: User)`: HR › Attendance › Biometric punches: give a machine User ID to an employee record.
- `reread(db: Session, serials: set[str])`: Re-read the stored punches of the machines whose codes changed (approved machines only).
- _2 private name(s) not listed_

### `app/modules/hr/services/calendar.py`

Working-calendar helpers shared by leave and attendance.

- `now_ist()`: 
- `today_ist()`: 
- `parse_working_days(text: str \| None)`: Weekday numbers (Mon=0 … Sun=6) that are working days.
- `parse_weekly_off(text: str \| None)`: Weekday numbers named in a profile's weekly_off ("sun", "sat,sun").
- class `EmployeeContext()`: One employee as attendance / leave / roster see them. The person is the
  - `pid(self)`
  - `user_id(self)`
  - `name(self)`
  - `email(self)`
- class `CalendarCache()`: Per-request cache of plant working days and holidays.
  - `prefetch_pending_leave(self, profile_ids)`
  - `leave_pending(self, profile_id: int \| None, d: date)`
  - `working_days(self, branch_id: int \| None)`
  - `holidays(self, branch_id: int \| None, start: date, end: date)`
  - `departments(self)`
  - `department_by_name(self, name: str \| None)`
  - `shift(self, shift_id: int \| None)`
  - `prefetch_roster(self, profile_ids, start: date, end: date)`
  - `roster_row(self, profile_id: int \| None, d: date)`
  - `shift_on(self, ctx: 'EmployeeContext', d: date)`
  - `context(self, user: User \| None, profile: HrEmployeeProfile \| None=None, *, load_profile: bool=True)`
  - `day_kind(self, ctx: EmployeeContext, d: date)`
- `daterange(start: date, end: date)`: 
- `person_name(profile: HrEmployeeProfile \| None, user: User \| None)`: Display name of an employee: the account's name when one is attached, else the record's.
- `active_employees(db: Session)`: Every HR record that is not exited, with its attached account (or None).
- `login_active(user: User \| None)`: The person can sign in and act for themself: an attached, active account.
- `is_own_record(actor: User, profile: HrEmployeeProfile \| None)`: True when `profile` is the acting user's own HR record — attached to their
- `profile_of_user(db: Session, user_id: int)`: The HR record attached to a portal account (My HR, approvals), or None.
- _1 private name(s) not listed_

### `app/modules/hr/services/dashboard.py`

HR dashboard aggregates (Integration agent).

- `build_dashboard(db: Session, today: date \| None=None, user: User \| None=None)`: `user`: limit every number to that user's HR data access (Organization ›
- _5 private name(s) not listed_

### `app/modules/hr/services/employee_history.py`

History section of an employee record (owner, 2026-12-04): every change

- `employee_history(db: Session, profile: HrEmployeeProfile, hidden_fields: set[str])`: Newest first. `hidden_fields` = columns the viewer's role blanks.
- _6 private name(s) not listed_

### `app/modules/hr/services/employee_import.py`

Bulk add of HR employee records (no portal login) from an Excel file.

- `import_fields()`: The form fields the file carries, in form order.
- `always_required(field: dict)`: Required for every record without a login, whatever the category.
- `only_for_categories(field: dict)`: Worker categories a column applies to, when that depends on the category alone and is not every
- `header_of(field: dict)`: 
- `header_map()`: Normalised header (label or field key) -> field key.
- `required_by_category()`: Worker category -> labels of the columns a normal save requires (with the file's defaults applied).
- `read_rows(filename: str \| None, raw: bytes)`: (field keys found, [(excel row number, {field key: raw cell value})], unknown headers).
- class `Masters()`: Plants, departments, grades, shifts and managers, loaded once per file.
  - `plant(self, raw: str)`
  - `department(self, raw: str, plant_id: int \| None)`
  - `grade(self, raw: str)`
  - `shift(self, raw: str)`
  - `manager(self, raw: str)`
- `build_payload(cells: dict[str, Any], m: Masters)`: Cell values -> HrWorkerCreate data (ids resolved, category defaults applied) + per-column errors.
- `run_import(db: Session, filename: str \| None, raw: bytes, actor: User, commit: bool)`: Validate (and on commit, save) every row. Each row runs the real Add Employee save in a savepoint.
- `build_template(db: Session)`: 
- _8 private name(s) not listed_

### `app/modules/hr/services/employee_sync.py`

Keeps the User row in step with the HR-owned employee profile.

- `apply_org_fields(db: Session, user: User, profile: HrEmployeeProfile)`: Mirror the profile's org fields onto `user`. Does not commit.
- `is_org_locked(db: Session, user_id: int \| None)`: True if HR owns this user's org fields, so Azure sync must not touch

### `app/modules/hr/services/employees.py`

Business logic for the HR employee master: list/query, profile upsert,

- `people_filter()`: SQL filter that keeps real employees: our own tenant domain (when
- `list_employees(db: Session, *, search: str \| None, department_id: int \| None, branch_id: int \| None, desig…`: Every portal user left-joined with their HR profile, plus the people
- `get_profile(db: Session, user_id: int)`: 
- `uploaded_documents(db: Session, pairs: list[tuple[int \| None, int \| None]])`: Per (user_id, profile_id) owner: document type → best verification
- `build_profile_response(db: Session, user: User, profile: HrEmployeeProfile \| None, *, include_hr_fields: boo…`: `include_hr_fields=False` (the employee's own /me view) drops the
- `build_worker_response(db: Session, profile: HrEmployeeProfile)`: Full record of an employee with no portal account (HR only).
- `sync_probation(profile: HrEmployeeProfile)`: Probation end date and confirmation date are one date (owner, 2026-12-04): once the end
- `fill_exit_date(profile: HrEmployeeProfile)`: Status Exited with no Last Working Day: today is used (owner, 2026-12-04). A Lifecycle Exit event
- `check_aadhaar_unique(db: Session, profile: HrEmployeeProfile)`: One Aadhaar number belongs to one person: a second record with it is refused, naming the first.
- `check_code_unique(db: Session, code: str, own_profile_id: int \| None)`: 
- `check_biometric_code_unique(db: Session, code: str, own_profile_id: int \| None)`: One biometric machine User ID belongs to one person, or punches would land on the wrong employee.
- `check_work_site(db: Session, site_id: int \| None, branch_id: int \| None)`: The work site must exist; one tied to a plant can't go with another plant.
- `resolve_supervisor(db: Session, profile: HrEmployeeProfile \| None, supervisor_profile_id: int, name: str \| …`: The supervisor picked from HR's own records: must exist, not be the person, not have exited.
- `validate_manager(db: Session, employee: User, manager_id: int, actor: User \| None=None)`: Reject self-management and reporting loops, explaining the chain. A non-admin `actor` can't name th…
- `prefill_new_profile(db: Session, user: User, profile: HrEmployeeProfile)`: Seed a brand-new profile from the legacy User fields so creating it
- `upsert_profile(db: Session, target: User, payload: HrEmployeeProfileUpdate, actor: User)`: Create or partially update `target`'s HR profile. Does not commit.
- `finalize_record(db: Session, profile: HrEmployeeProfile, name: str \| None, user: User \| None=None, enforce:…`: Checks every save runs once the payload is applied. `user` = the
- `get_worker(db: Session, profile_id: int)`: 
- `worker_delete_blockers(db: Session, profile: HrEmployeeProfile)`: What keeps an HR record from being deleted: history that must stay.
- `claim_account_rows(db: Session, profile: HrEmployeeProfile, account: User)`: When an account is attached to a record, its earlier attendance / punches /
- `delete_unused_balances(db: Session, profile: HrEmployeeProfile)`: Leave balances allotted to a record that is being deleted (allotment covers
- `refuse_retired_worker_type(data: dict, profile: HrEmployeeProfile \| None)`: Contract labour is no longer a category (owner, 2026-12-04: no labour through contractors). An olde…
- `upsert_worker(db: Session, profile: HrEmployeeProfile \| None, payload, actor: User, skip_required: frozenset…`: Create (profile None) or partially update an employee with no portal
- `directory_entries(db: Session, search: str \| None=None, department: str \| None=None)`: 
- `org_chart(db: Session)`: 
- _7 private name(s) not listed_

### `app/modules/hr/services/exit_guard.py`

Leaver protection shared by HR lifecycle, Azure login and Azure sync.

- `get_exit_info(db: Session, user_id: int \| None)`: (is_exited, date_of_exit) from the user's HR employee profile.
- `is_exited(db: Session, user_id: int \| None)`: 
- `exited_login_message(db: Session, user_id: int \| None)`: The sign-in refusal text for an exited employee.
- `revoke_user_sessions(db: Session, user_id: int)`: Revoke every live refresh session of `user_id`. Does not commit.

### `app/modules/hr/services/expense_posting.py`

Expense claim posting to Finance (SAP PR05 → FI, PRRW equivalent).

- `default_cost_center(db: Session, claim: HrExpenseClaim)`: 
- `journal_lines(db: Session, claim: HrExpenseClaim)`: 
- `post_liability(db: Session, claim: HrExpenseClaim, actor: User, posting_date: date \| None=None)`: Post the approval journal. Raises ValueError with Finance's reason.
- `post_on_approval(db: Session, claim: HrExpenseClaim, actor: User)`: Fail-soft wrapper used by the approval path.
- `pay(db: Session, claim: HrExpenseClaim, actor: User, *, bank_account_id: int, payment_mode: str, paid_on: dat…`: Payment voucher clearing the payable. Raises ValueError (real reason).

### `app/modules/hr/services/expenses.py`

Expense-claim rules shared by the claim routes.

- `receipt_required(item: HrExpenseClaimItem)`: 
- `recompute_total(claim: HrExpenseClaim)`: 
- `fmt_inr(amount: Decimal \| int \| float)`: ₹1,23,456.00 — Indian digit grouping.
- `ensure_owner_can_edit(claim: HrExpenseClaim, user_id: int)`: 
- `validate_for_submit(claim: HrExpenseClaim)`: 

### `app/modules/hr/services/geo_punch.py`

Phone (GPS) check-in / check-out — My HR › Attendance (owner, 2026-12-04).

- `haversine_m(lat1: float, lng1: float, lat2: float, lng2: float)`: Great-circle distance in metres.
- `map_url(lat: Any, lng: Any)`: 
- `punch_locations(db: Session)`: Active sites that have a map position.
- `punch_client(request: Request \| None)`: 
- `ensure_phone(client: str, is_mocked: bool \| None)`: Refuse a punch from a computer, or from a phone whose fake-location app is on.
- `validate_fix(latitude: float \| None, longitude: float \| None, accuracy_m: float \| None)`: 
- `check_position(db: Session, latitude: float, longitude: float)`: Where the position is against the punch locations.
- `outside_message(chk: dict)`: 
- `day_of(p: HrPunch)`: 
- `record_punch(db: Session, user: User, direction: str, now: datetime, *, latitude: float \| None, longitude: f…`: Store the punch (verified or pending) and, when pending, send it for
- `apply_verified(db: Session, p: HrPunch, actor: User)`: Put a verified punch into the day's attendance.
- `day_punches(db: Session, profile_id: int, d: date)`: The HR record's punches of calendar day `d` (IST).
- `punch_out(p: HrPunch, sites: dict[int, str])`: 
- `site_names(db: Session)`: 
- `on_decided(db: Session, areq, outcome: str, actor: User)`: Approval engine callback (hr.geo_punch).
- _1 private name(s) not listed_

### `app/modules/hr/services/induction_certificate.py`

HR › Employees — company Induction certificate.

- `load_profile(db: Session, profile_id: int, viewer: User)`: The employee record, after the viewer's data-scope check (portal account or record without one).
- `employee_name(db: Session, profile: HrEmployeeProfile)`: 
- `ensure_completed(db: Session, profile: HrEmployeeProfile)`: The induction date — or a 409 saying what HR must record first.
- `revision(profile: HrEmployeeProfile)`: Changes when the induction date changes, so a Word copy made for an older
- `certificate_spec(db: Session, profile: HrEmployeeProfile)`: Spec for quality/reports/render (render_docx / render_pdf).
- `certificate_filename(profile: HrEmployeeProfile)`: 
- _1 private name(s) not listed_

### `app/modules/hr/services/leave.py`

Leave business rules: day counting, application checks, balance

- `fmt_days(value: Decimal \| float \| int)`: 
- `fmt_date(d: date)`: 
- class `DayPortion()`: 
- class `LeaveEvaluation()`: 
- `count_leave_days(cache: CalendarCache, ctx: EmployeeContext, from_date: date, to_date: date, from_session: st…`: `sandwich=True` applies the sandwich rule (see module docstring).
- `account_of_record(db: Session, profile_id: int)`: The portal account attached to an HR record, or None (no-login person).
- `supervisor_account_id(db: Session, profile: HrEmployeeProfile)`: The portal account that supervises an HR record: its reporting manager's account, else the account …
- `get_balance(db: Session, profile_id: int, leave_type_id: int, year: int)`: Leave balance of an HR record (the person is the record, not the login).
- `get_or_create_balance(db: Session, profile_id: int, leave_type_id: int, year: int, actor_id: int \| None, loc…`: `lock=True` takes a row lock (SELECT ... FOR UPDATE) so two concurrent
- `ensure_paid_leave(db: Session)`: The company uses one leave type, "Paid Leave" (owner, 2026-12-04).
- `pending_days(db: Session, profile_id: int, leave_type_id: int, year: int, exclude_id: int \| None=None)`: 
- `evaluate_application(db: Session, cache: CalendarCache, ctx: EmployeeContext, leave_type: HrLeaveType \| None…`: `third_person=True`: HR is entering leave for someone else, so the messages name the employee
- class `SandwichDay()`: One day of a sandwich check. `am` / `pm` = on leave in that half; `worked` = attendance shows they
- `sandwich_charged(days: list[SandwichDay], scope: str='both_sides', half: str='adjacent_half')`: Indexes of the non-working days the sandwich rule turns into leave. Pure: the leave screens and the
- `working_portions(ev_breakdown: list[DayPortion])`: 
- `leave_attendance_conflicts(db: Session, req: HrLeaveRequest, portions: list[DayPortion])`: Days in `portions` that already have a non-leave attendance entry
- `apply_leave_to_attendance(db: Session, req: HrLeaveRequest, leave_type: HrLeaveType, portions: list[DayPortio…`: Upsert hr_attendance for each leave day. Returns rows touched.
- `remove_leave_attendance(db: Session, req: HrLeaveRequest)`: 
- `allot_year(db: Session, year: int, actor: User, leave_type_ids: list[int] \| None=None, prorate_joiners: bool…`: Idempotent: re-running sets the same opening/allotted values again;
- _4 private name(s) not listed_

### `app/modules/hr/services/lifecycle.py`

Joiner / mover / leaver business logic for HR lifecycle events.

- `user_label(u: User \| None)`: 
- `next_event_no(db: Session)`: 
- `get_profile(db: Session, user_id: int \| None)`: 
- `event_profile(db: Session, event: HrLifecycleEvent)`: The HR employee record an event is about: its profile_id, else the
- `profile_label(db: Session, profile: HrEmployeeProfile \| None)`: Name of an HR record: the account holder's name, else the record's full name.
- `validate_department_plant(db: Session, department_id: int \| None, branch_id: int \| None, profile: HrEmploye…`: A department tied to one plant can't be given to someone at another
- `match_department_id(db: Session, department_name: str \| None)`: Department whose name equals the free-text User.department
- `match_designation_id(db: Session, designation_name: str \| None)`: 
- `snapshot_from_fields(db: Session, event: HrLifecycleEvent, user: User)`: Capture where the employee is today into the from_* columns.
- `snapshot_from_profile(event: HrLifecycleEvent, profile: HrEmployeeProfile)`: from_* columns for a person without a portal login (all on the HR record).
- `seed_checklist(db: Session, event: HrLifecycleEvent)`: Copy every active template for this event type onto the event.
- `notify_item_owners(db: Session, event: HrLifecycleEvent, items: list[HrChecklistItem], actor_id: int \| None)`: 
- `subject_name(db: Session, event: HrLifecycleEvent)`: 
- `departments_headed(db: Session, user_id: int)`: 
- `replace_department_head(dept: Department, old_id: int, new_id: int \| None)`: Swap `old_id` out of every head slot of `dept` for `new_id` (or
- `pending_p2p_approvals(db: Session, user_id: int)`: PRs still waiting on `user_id` in a Department/Project/Plant Head slot.
- `reroute_pending_requests(db: Session, requester_id: int, old_mgr_id: int \| None, new_mgr_id: int \| None, ac…`: Move `requester_id`'s pending leave / regularization / travel requests
- `compute_impact(db: Session, event: HrLifecycleEvent)`: Everything the person holds that a leaver (or mover) completion
- `load_active_user(db: Session, user_id: int, role: str)`: 
- `ensure_not_self_manager(db: Session, actor: User \| None, manager_id: int \| None, employee: User \| int \| N…`: A non-admin may not make themself someone's reporting manager: that person's leave / expense / docu…
- `ensure_not_self_handover(actor: User \| None, handover_id: int \| None)`: A non-admin may not name themself the handover person on an exit or move: the leaver's reportees,
- `validate_refs(db: Session, *, department_id=None, branch_id=None, designation_id=None, grade_id=None, manager…`: 
- `ensure_joining_can_activate(user: User, profile: HrEmployeeProfile \| None)`: A joining may re-activate an account only for an exited rehire.
- `complete_worker_joining(db: Session, event: HrLifecycleEvent, payload, actor: User)`: Joining (rehire) of an HR record without a portal login: everything
- `complete_joining(db: Session, event: HrLifecycleEvent, payload, actor: User)`: 
- `complete_confirmation(db: Session, event: HrLifecycleEvent, payload, actor: User)`: 
- `complete_worker_move(db: Session, event: HrLifecycleEvent, payload, actor: User)`: Transfer or promotion of an HR record without a portal login. Such a
- `complete_move(db: Session, event: HrLifecycleEvent, payload, actor: User)`: Transfer or promotion: apply the to_* fields to profile + user.
- `complete_worker_exit(db: Session, event: HrLifecycleEvent, payload, actor: User)`: Exit of an HR record without a portal login: no account, approvals or
- `complete_exit(db: Session, event: HrLifecycleEvent, payload, actor: User)`: The leaver path. Everything happens in the caller's single
- `schedule_event(db: Session, event: HrLifecycleEvent, payload, actor: User)`: PA40 effective dating: a transfer / promotion / confirmation completed
- `complete_event(db: Session, event: HrLifecycleEvent, payload, actor: User, *, apply_scheduled: bool=False)`: 
- _18 private name(s) not listed_

### `app/modules/hr/services/lookup.py`

Small batch lookups used to fill display names on HR responses without

- `users_by_id(db: Session, ids: Iterable[int \| None])`: 
- `profiles_by_user(db: Session, user_ids: Iterable[int \| None])`: 
- `branch_names(db: Session)`: 
- `department_names(db: Session)`: 
- `user_department_name(user: User \| None, profile: HrEmployeeProfile \| None, depts: dict[int, str])`: 

### `app/modules/hr/services/org_chart.py`

HR › Org Chart — the chart itself (one payload). Snapshots, positions screens and

- `people_filter_portable()`: services.employees.people_filter() without Postgres-only split_part, so the same rule runs on SQLite
- `node_key(user_id: int \| None, profile_id: int \| None)`: 
- `viewer_can(user: User)`: 
- `build_graph(db: Session, viewer: User \| None=None, *, include_vacant: bool=True, include_workers: bool=True,…`: The whole chart. `viewer` None = the public shape used for snapshots (no HR block, no `can`).
- `record_export(db: Session, user: User, *, fmt: str, view: str, node_count: int)`: 
- _5 private name(s) not listed_

### `app/modules/hr/services/period_lock.py`

Attendance period lock (see models/attendance_period.py).

- `label(year: int, month: int)`: 
- `locked_period(db: Session, year: int, month: int, branch_id: int \| None)`: The lock row covering (year, month, plant): the plant's own row or the
- `clear_cache(db: Session)`: 
- `is_locked(db: Session, profile_id: int, d: date)`: 
- `lock_message(db: Session, period: HrAttendancePeriod, who: str \| None=None)`: 
- `assert_open(db: Session, profile_id: int, d: date)`: 
- `assert_range_open(db: Session, profile_id: int, start: date, end: date)`: 
- `lock(db: Session, year: int, month: int, branch_id: int \| None, user: User)`: 
- `unlock(db: Session, period: HrAttendancePeriod, user: User, reason: str)`: 
- _3 private name(s) not listed_

### `app/modules/hr/services/punches.py`

Biometric punch import and day evaluation (SAP PT_ERL00 / time events).

- class `PunchRules()`: 
  - `day_start(self)`
  - `load(cls, db: Session)`
- `parse_timestamp(value)`: 
- `read_rows(filename: str, content: bytes)`: 
- class `ImportResult()`: 
- `import_punches(db: Session, rows: list[dict], actor: User, *, dry_run: bool, in_scope: set[int] \| None)`: `in_scope`: HR record ids the importer may touch (None = all). Rows identify the HR record by
- class `DayResult()`: 
- `derive_day(db: Session, cache: CalendarCache, profile: HrEmployeeProfile, d: date, rules: PunchRules, trules:…`: 
- `derive_days(db: Session, pairs, actor: User \| None)`: Re-build attendance for (HR record id, date) pairs.
- `close_finished_days(db: Session)`: Hourly job: judge the days whose window has ended since the last punch
- _3 private name(s) not listed_

### `app/modules/hr/services/registers.py`

Statutory registers per plant (Factories Act 1948 + State Factories Rules).

- `plant_employees(db: Session, branch_id: int, start: date, end: date)`: (account or None, HR record) of everyone on the plant's rolls in start..end.
- `form12(db: Session, branch_id: int, as_of: date, show_personal: bool=True)`: `show_personal=False` leaves date of birth, age, sex and address blank — the caller lacks HR › Empl…
- `muster_data(db: Session, branch_id: int, year: int, month: int)`: 
- `form25(db: Session, branch_id: int, year: int, month: int)`: 
- `leave_data(db: Session, branch_id: int, year: int)`: 
- `leave_register(db: Session, branch_id: int, year: int)`: 
- `build_spec(db: Session, register_type: str, branch_id: int, year: int, month: int, show_personal: bool=True)`: 
- `spec_to_xlsx(spec: dict)`: Excel soft copy: one sheet per section with the facts on top.
- _5 private name(s) not listed_

### `app/modules/hr/services/role_events.py`

Role-based HR notifications (core/events/hr.py): notify_event plus the HR

- `approver_ids(req)`: Everyone the approval engine already pinged on `req` (step approvers
- `employee_opener(db: Session, employee: User \| None)`: can_open: the member's HR data access covers `employee`.
- `record_opener(db: Session, record)`: can_open: the record is inside the member's data scope.
- `fire(db: Session, background_tasks: BackgroundTasks \| None, event: str, *, title: str, message: str, entity_…`: 

### `app/modules/hr/services/roster.py`

Shift roster (SAP PT01) — patterns, generation, CSV upload, grid.

- `shifts_by_code(db: Session)`: 
- `validate_pattern(db: Session, pattern: list, branch_id: int \| None)`: 
- `set_cell(db: Session, cache: CalendarCache, prof: HrEmployeeProfile, d: date, shift: HrShift \| None, weekly_…`: Create / update / clear one employee-day of an HR record. Does not commit.
- `check_range(start: date, end: date, limit: int=MAX_RANGE_DAYS)`: 
- `generate(db: Session, pattern: HrShiftPattern, profiles: list[HrEmployeeProfile], start: date, end: date, *, …`: Lay the pattern over start..end for each HR record. Cycle day of date d =
- `grid(db: Session, records: list[tuple[User \| None, HrEmployeeProfile]], start: date, end: date)`: Rows of employees × days with the effective plan per day. `records` = (account or None, HR record).
- `parse_bool(v: str)`: 
- `next_cycle_day(pattern: HrShiftPattern, anchor: date, d: date, offset: int=0)`: 
- `week_start(d: date)`: 
- _2 private name(s) not listed_

### `app/modules/hr/services/safety.py`

HR › Safety (EHS incidents) — rules shared by routes/safety.py.

- `incident_fy(d: date)`: 
- `is_reportable(inc: HrSafetyIncident)`: 
- `reportable_reasons(inc: HrSafetyIncident)`: 
- `lost_days(inc: HrSafetyIncident)`: 
- `lti_count(inc: HrSafetyIncident)`: 
- `check_choice(value: str \| None, allowed: dict, field: str)`: 
- `ensure_open(inc: HrSafetyIncident, what: str='changed')`: 
- `bump_document(inc: HrSafetyIncident)`: Facts on the Form 18 changed — the next Word draft is a new revision.
- `closure_blockers(inc: HrSafetyIncident)`: 
- `engine_comment(areq, actor: User)`: 
- `form18_spec(db: Session, inc: HrSafetyIncident)`: Report of accident / dangerous occurrence (Factories Act s.88/88A,
- _3 private name(s) not listed_

### `app/modules/hr/services/time_evaluation.py`

Time evaluation (SAP PT60 equivalent) — worked hours, short hours,

- class `TimeRules()`: 
  - `load(cls, db: Session)`
- `quarter_bounds(d: date)`: Factories Act quarter: Jan–Mar, Apr–Jun, Jul–Sep, Oct–Dec.
- `quarter_label(d: date)`: 
- `as_ist(dt: datetime \| None)`: Timestamps are stored tz-aware; SQLite hands them back naive (as the
- `shift_span_minutes(shift: HrShift)`: 
- `shift_planned_minutes(shift: HrShift \| None, rules: TimeRules)`: 
- `worked_minutes(check_in: datetime \| None, check_out: datetime \| None, rules: TimeRules)`: 
- `late_by(check_in: datetime \| None, shift: HrShift \| None, work_date: date)`: 
- `early_by(check_out: datetime \| None, shift: HrShift \| None, work_date: date)`: 
- class `DayEval()`: 
  - `as_dict(self)`
- `evaluate_day(d: date, status: str \| None, day_kind: str, row: HrAttendance \| None, shift: HrShift \| None, …`: 
- `evaluate_range(cache: CalendarCache, ctx: EmployeeContext, start: date, end: date, rows: dict[tuple[int, date…`: Days start..end evaluated, with the weekly limit applied from the
- `evaluation_rows(db: Session, profile_ids: list[int], start: date, end: date)`: Attendance rows of HR records (ids) from the Monday of start's week to end, keyed (profile_id, date…
- `attach_overtime(days: list[DayEval], requests: dict[date, object])`: 
- `totals(days: list[DayEval])`: 
- `man_minutes(db: Session, start: date, end: date, branch_id: int \| None=None)`: Total minutes worked by everyone (or one plant) in start..end — the
- `supervisor_account_id(db: Session, profile)`: Portal account that supervises an HR record: the record's reporting manager account, else the
- `fmt_hours(minutes: int \| None)`: 475 -> '7.92' (decimal hours, the ADP input format).
- _3 private name(s) not listed_

### `app/modules/hr/services/workforce_link.py`

Portal provisioning for HR records created without an account.

- `validate_work_email(db: Session, profile: HrEmployeeProfile)`: Check the work email and return the existing account it belongs to
- `check_role(db: Session, role_id: int \| None, actor: User)`: The application role HR picked for the account — it must exist and be
- `link(db: Session, profile: HrEmployeeProfile, user: User, role=None, actor: User \| None=None, give_role: boo…`: Attach a no-login record to `user` and give it the record's
- `link_pending_profile(db: Session, user: User)`: Called when a User row is first created (sign-in, Azure sync): adopt
- _1 private name(s) not listed_

### `app/modules/hr/services/workforce_rules.py`

Dynamic workforce form — field rules (SAP "screen modification" for the HR

- `matches(cond: list[dict] \| None, ctx: dict)`: 
- `context(profile, has_login: bool)`: 
- `applies(cond: list[dict] \| None, ctx: dict)`: A required/complete condition: None = always, [] = never.
- `missing(profile, has_login: bool, level: str, user=None, skip: frozenset[str]=frozenset())`: Labels of fields that are visible, required at `level` ('required' or
- `required_document_keys(profile, has_login: bool)`: 
- `missing_documents(profile, has_login: bool, uploaded: dict[str, str])`: Required documents not yet uploaded AND verified. `uploaded` = document
- `pending_checks(profile, has_login: bool)`: Statuses that are filled in but still Pending.
- `record_status(profile, has_login: bool, user=None, uploaded: dict[str, str] \| None=None)`: ('draft' \| 'incomplete' \| 'complete', what is missing).
- `age_problem(profile, today: date)`: Factories Act: under 14 can't be employed; 15–18 needs a medical fitness certificate.
- `rules_payload(roles: list[dict] \| None=None)`: Everything the form needs, for GET /hr/employees/form-rules.
- _2 private name(s) not listed_

### `app/modules/hr/settings.py`

HR → Settings on the shared settings framework

- `get_setting(db, key: str)`: 

