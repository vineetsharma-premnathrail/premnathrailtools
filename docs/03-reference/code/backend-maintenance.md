# Code reference (backend): maintenance

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/maintenance/access.py`

Maintenance on the central authorization framework

- `apply_close(db: Session, wo: MaintenanceWorkOrder, verifier: User)`: Completed → Closed: the verifier signs the job off, its cost freezes
- `apply_reopen(db: Session, wo: MaintenanceWorkOrder, reason: str)`: Completed → In Progress (verification refused / completion withdrawn).
- `live_close_out(db: Session, wo_id: int)`: 
- `awaiting_requester(db: Session, wo: MaintenanceWorkOrder)`: 
- `submit_close_out(db: Session, wo: MaintenanceWorkOrder, completer: User \| None=None)`: Send a completed job for close-out verification. Returns the request,
- `withdraw_close_out(db: Session, wo: MaintenanceWorkOrder, actor: User, reason: str)`: Cancel a live close-out request (the job is being reopened). The
- _6 private name(s) not listed_

### `app/modules/maintenance/asset_import.py`

Excel import of the plant's existing machine list into the asset register

- `read_rows(filename: str, raw: bytes)`: 
- `validate_rows(db: Session, rows: list[tuple[int, dict]])`: One result per row: the cleaned values ready for MaintenanceAsset and
- `run_import(db: Session, filename: str, raw: bytes, dry_run: bool, user_id: int)`: 
- `build_template(db: Session)`: 
- _4 private name(s) not listed_

### `app/modules/maintenance/contracts.py`

AMC & warranty tracking (Phase 3) — read-only over the asset register.

- `contract_bucket(expiry: date \| None, today: date, window_days: int=DEFAULT_WINDOW_DAYS)`: (status bucket, days_left). days_left is negative once expired.
- `build_contract_rows(db: Session, today: date, branch_id: int \| None=None, kind: str='all', window_days: int=…`: One row per (asset, kind) for live (not deleted, not decommissioned)
- `summarize(rows: list[dict])`: 
- `reminder_due(expiry: date \| None, today: date, days_before=REMINDER_DAYS_BEFORE, days_after: int=REMINDER_DA…`: days_after = 0 means no after-expiry reminder.
- `reminder_sentence(kind: str, asset: MaintenanceAsset, vendor_name: str \| None, expiry: date, today: date)`: 
- _1 private name(s) not listed_

### `app/modules/maintenance/counters.py`

Measuring documents (SAP IK11 / IK17) and performance-based PM (IP42).

- `last_doc(db: Session, asset_id: int, point_id: int \| None)`: 
- `check_limits(point: MaintenanceMeasuringPoint \| None, reading: float)`: 
- `post_reading(db: Session, asset: MaintenanceAsset, reading: float, user, *, point: MaintenanceMeasuringPoint …`: Validates and books one reading. Flushes, never commits. Returns
- `is_meter_plan(plan)`: 
- `meter_due(db: Session, plan, asset: MaintenanceAsset \| None=None)`: The asset's main counter has reached the plan's next due reading minus
- `meter_state(plan, asset: MaintenanceAsset \| None)`: overdue (counter past the due reading) · due_soon (inside the lead) ·
- `roll_meter_forward(db: Session, plan, wo)`: On closing a PM job: last done = the reading captured at completion
- `validate_meter_plan(asset: MaintenanceAsset, trigger_type: str, meter_interval: float \| None, lead_meter: fl…`: 
- `trigger_meter_plans(db: Session, asset: MaintenanceAsset, user_id: int \| None)`: After a main-counter reading: run every active meter plan of the
- _4 private name(s) not listed_

### `app/modules/maintenance/models/asset.py`

- class `MaintenanceAsset(Base, TimestampMixin, SoftDeleteMixin)`: A piece of plant equipment (machine, crane, compressor, DG set,
- class `MaintenanceAssetSpare(Base, TimestampMixin)`: Bill of spares — which Store items this asset consumes. `is_critical`
- _1 private name(s) not listed_

### `app/modules/maintenance/models/attachment.py`

- class `MaintenanceAttachment(Base, TimestampMixin, SoftDeleteMixin)`: One polymorphic attachment table for assets (manuals, drawings,

### `app/modules/maintenance/models/counters.py`

Measuring points / counters (SAP IK01-IK03) and measuring documents

- class `MaintenanceMeasuringPoint(Base, TimestampMixin)`: One extra measuring point on an asset. `is_counter` points (running
- class `MaintenanceMeasurementDoc(Base, TimestampMixin)`: One reading (measuring document). `measuring_point_id` NULL = the

### `app/modules/maintenance/models/permit.py`

Work permits / safety measures on maintenance work orders (SAP WCM:

- class `MaintenanceWorkPermit(Base, TimestampMixin)`: 

### `app/modules/maintenance/models/pm_plan.py`

- class `MaintenancePmPlan(Base, TimestampMixin, SoftDeleteMixin)`: A preventive-maintenance plan (PM-NNNN) for one asset. The daily
- class `MaintenancePmPlanTask(Base, TimestampMixin)`: Checklist template line — copied into each generated work order.
- class `MaintenancePmPlanSpare(Base, TimestampMixin)`: Spares kit line — copied into each generated work order as qty_planned.
- _1 private name(s) not listed_

### `app/modules/maintenance/models/request.py`

- class `MaintenanceRequest(Base, TimestampMixin)`: A breakdown / maintenance request raised from the shop floor (MRQ-).
- _1 private name(s) not listed_

### `app/modules/maintenance/models/wo_procurement.py`

Purchase requisitions raised from a maintenance work order (SAP IW32

- class `MaintenanceWorkOrderPurchaseRequest(Base, TimestampMixin)`: 

### `app/modules/maintenance/models/work_order.py`

- class `MaintenanceWorkOrder(Base, TimestampMixin)`: A maintenance job (MWO-). `labour_cost` / `spares_cost` / `total_cost`
- class `MaintenanceWorkOrderTask(Base, TimestampMixin)`: One checklist line on a work order.
- class `MaintenanceWorkOrderSpare(Base, TimestampMixin)`: A spare part used on a job. Stock moves only through the Store ledger
- class `MaintenanceLabourLog(Base, TimestampMixin)`: Hours a technician spent on a job. `hourly_rate` is optional — payroll
- _1 private name(s) not listed_

### `app/modules/maintenance/permits.py`

Permit-to-work rules (SAP WCM) shared by routes/permits.py and the work

- `generate_permit_number(db: Session)`: 
- `permits_for(db: Session, wo_id: int)`: 
- `is_expired(permit: MaintenanceWorkPermit, now=None)`: 
- `active_permit(db: Session, wo_id: int)`: 
- `open_permits(db: Session, wo_id: int)`: 
- `ensure_can_start(db: Session, wo: MaintenanceWorkOrder)`: 
- `ensure_can_complete(db: Session, wo: MaintenanceWorkOrder)`: 
- `permit_default(db: Session, criticality: str \| None)`: 

### `app/modules/maintenance/procurement.py`

Work order ↔ purchase requisition link (SAP IW32 external services /

- `links_for(db: Session, wo_id: int)`: 
- `procured_amounts(db: Session, wo_id: int)`: (invoiced = posted vendor-invoice taxable value of the service lines,
- `refresh_procured_cost(db: Session, wo: MaintenanceWorkOrder)`: Pull the posted vendor-invoice value into wo.procured_cost (closed /
- `summary(db: Session, wo_id: int)`: Each linked PR with its status, its POs (number / vendor / status /
- _2 private name(s) not listed_

### `app/modules/maintenance/reporting.py`

Maintenance metrics (plan §6) — downtime, MTTR, MTBF, availability, PM

- `today_ist()`: 
- `filtered_assets(db: Session, branch_id: int \| None=None, asset_id: int \| None=None, category: str \| None=N…`: 
- `available_hours(db: Session, assets: list[MaintenanceAsset], d_from: date, d_to: date)`: Per-asset available hours in [d_from, d_to] (d_to already capped at
- `compute_summary(db: Session, d_from: date, d_to: date, branch_id: int \| None=None, asset_id: int \| None=Non…`: `user` given = only the assets and work orders inside their
- `critical_spares_below_min(db: Session, asset_ids: list[int])`: Store items flagged critical on some asset's bill of spares whose total
- `dashboard_extras(db: Session, assets: list[MaintenanceAsset], wos: list[MaintenanceWorkOrder], branch_id: int…`: 
- _12 private name(s) not listed_

### `app/modules/maintenance/role_events.py`

Role-based Maintenance notifications (core/events/maintenance.py) —

- `can_open(db: Session, record)`: 
- `role_event(db: Session, background_tasks: BackgroundTasks \| None, event: str, *, title: str, message: str, e…`: Send maintenance.<event> to subscribed roles; returns who it reached.

### `app/modules/maintenance/routes/asset_tags.py`

QR asset tags (Maintenance Phase 3).

- `scan_url(asset_code: str)`: The URL the QR encodes — the frontend scan resolver for this code.
- `qr_svg(asset_code: str, *, xmldecl: bool=False)`: SVG markup (no fixed width/height — sized by CSS via the viewBox).
- `async asset_qr_svg(asset_id: int, db: Session=Depends(get_db), _user: User=Depends(require_any_app_access('ma…`: 
- `async asset_by_code(code: str, db: Session=Depends(get_db), user: User=Depends(require_any_app_access('mainte…`: Scan resolver lookup. Case-insensitive on the code so a hand-typed
- `async asset_tag_sheet(ids: str \| None=Query(None, description='Comma-separated asset ids'), branch_id: int \…`: Printable label data for many assets — either explicit ids or a whole
- _2 private name(s) not listed_

### `app/modules/maintenance/routes/assets.py`

- `async asset_import_template(db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('maintenance',…`: 
- `async import_assets(file: UploadFile=File(...), dry_run: bool=Query(True), db: Session=Depends(get_db), user:…`: dry_run=true: validate every row, write nothing. dry_run=false: import
- `async list_assets(branch_id: int \| None=None, category: str \| None=None, status_filter: str \| None=Query(N…`: 
- `async create_asset(payload: MaintenanceAssetCreate, db: Session=Depends(get_db), user: User=Depends(require_t…`: 
- `async get_asset(asset_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('maintenanc…`: 
- `async update_asset(asset_id: int, payload: MaintenanceAssetUpdate, db: Session=Depends(get_db), user: User=De…`: 
- `async delete_asset(asset_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('mainten…`: 
- `async asset_history(asset_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('mainte…`: 
- `async get_asset_spares(asset_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action(…`: 
- `async put_asset_spares(asset_id: int, payload: MaintenanceAssetSparesUpdate, db: Session=Depends(get_db), use…`: Replaces the whole bill of spares for the asset.
- _5 private name(s) not listed_

### `app/modules/maintenance/routes/contracts.py`

AMC & Warranty tracker (Phase 3) — one row per (asset, warranty\|amc)

- `async list_contracts(branch_id: int \| None=None, kind: str='all', window_days: int=DEFAULT_WINDOW_DAYS, stat…`: Summary counts ignore the status filter (so the tiles always show the
- `async export_contracts(branch_id: int \| None=None, kind: str='all', window_days: int=DEFAULT_WINDOW_DAYS, st…`: 
- _2 private name(s) not listed_

### `app/modules/maintenance/routes/dashboard.py`

- `async maintenance_dashboard(branch_id: int \| None=None, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async maintenance_lookups(db: Session=Depends(get_db), user: User=Depends(require_any_app_access('maintenance…`: Enums + picker lists. Readable by requesters too (for the raise form).
- `async lookup_assets(search: str \| None=None, branch_id: int \| None=None, ids: str \| None=Query(None, descr…`: Asset picker for the request form — requesters don't have the assets tab.
- `async lookup_store_items(search: str \| None=None, location_id: int \| None=None, db: Session=Depends(get_db)…`: Spare-part picker for work orders (maintenance users usually don't hold
- _1 private name(s) not listed_

### `app/modules/maintenance/routes/documents.py`

- `async list_attachments(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async upload_attachments(entity_type: str=Form(...), entity_id: int=Form(...), doc_type: str=Form('other'), f…`: 
- `async get_attachment_content(attachment_id: int, db: Session=Depends(get_db), user: User=Depends(require_any_…`: 
- `async delete_attachment(attachment_id: int, db: Session=Depends(get_db), user: User=Depends(require_any_app_a…`: 
- _3 private name(s) not listed_

### `app/modules/maintenance/routes/permits.py`

Work permits (permit-to-work / LOTO) on maintenance work orders.

- class `PermitIssuePayload(BaseModel)`: 
- class `PermitClosePayload(BaseModel)`: 
- class `PermitReasonPayload(BaseModel)`: 
- `async permit_types(_user: User=Depends(require_tab_access('maintenance', 'work_orders')))`: 
- `async list_permits(wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('mainte…`: 
- `async issue_permit(wo_id: int, payload: PermitIssuePayload, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async activate_permit(permit_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action(…`: The technician accepts the permit at site: isolation verified, the
- `async close_permit(permit_id: int, payload: PermitClosePayload, db: Session=Depends(get_db), user: User=Depen…`: 
- `async cancel_permit(permit_id: int, payload: PermitReasonPayload, db: Session=Depends(get_db), user: User=Dep…`: 
- `permit_spec(db: Session, p: MaintenanceWorkPermit)`: 
- `async permit_pdf(permit_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('main…`: 
- _4 private name(s) not listed_

### `app/modules/maintenance/routes/pm_plans.py`

Preventive-maintenance plans (PM-NNNN): CRUD, "Generate now" and the PM

- `frequency_label(unit: str, value: int)`: 
- `async pm_calendar(from_date: date=Query(..., alias='from'), to_date: date=Query(..., alias='to'), branch_id: …`: Projected due dates of active plans in [from, to] (stepping forward by
- `async list_pm_plans(asset_id: int \| None=None, branch_id: int \| None=None, is_active: bool \| None=None, du…`: 
- `async create_pm_plan(payload: MaintenancePmPlanCreate, db: Session=Depends(get_db), user: User=Depends(requir…`: 
- `async get_pm_plan(plan_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('maintenan…`: 
- `async update_pm_plan(plan_id: int, payload: MaintenancePmPlanUpdate, db: Session=Depends(get_db), user: User=…`: 
- `async delete_pm_plan(plan_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('mainte…`: 
- `async generate_now(plan_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('maintena…`: Raise the work order for the plan's next due date right away, ignoring
- _9 private name(s) not listed_

### `app/modules/maintenance/routes/readings.py`

Measuring points (IK01-IK03) and measuring documents (IK11 / IK17) of a

- class `MeasuringPointPayload(BaseModel)`: 
- class `ReadingPayload(BaseModel)`: 
- `async list_points(asset_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('main…`: 
- `async create_point(asset_id: int, payload: MeasuringPointPayload, db: Session=Depends(get_db), user: User=Dep…`: 
- `async update_point(point_id: int, payload: MeasuringPointPayload, db: Session=Depends(get_db), user: User=Dep…`: 
- `async list_readings(asset_id: int, point_id: int \| None=None, main: bool=False, limit: int=Query(200, ge=1, …`: 
- `async post_reading(asset_id: int, payload: ReadingPayload, db: Session=Depends(get_db), user: User=Depends(re…`: 
- _4 private name(s) not listed_

### `app/modules/maintenance/routes/reports.py`

Maintenance reports (plan §6): GET /maintenance/reports/summary and the

- `async report_summary(date_from: date \| None=Query(None, alias='from'), date_to: date \| None=Query(None, ali…`: 
- `async report_export(date_from: date \| None=Query(None, alias='from'), date_to: date \| None=Query(None, alia…`: 
- _3 private name(s) not listed_

### `app/modules/maintenance/routes/requests.py`

- `async list_requests(status_filter: str \| None=Query(None, alias='status'), asset_id: int \| None=None, branc…`: 
- `async create_request(payload: MaintenanceRequestCreate, background_tasks: BackgroundTasks, db: Session=Depend…`: 
- `async get_request(request_id: int, db: Session=Depends(get_db), user: User=Depends(_requests_viewer))`: 
- `async acknowledge_request(request_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), us…`: 
- `async reject_request(request_id: int, payload: MaintenanceRequestRejectPayload, background_tasks: BackgroundT…`: 
- `async convert_request(request_id: int, payload: MaintenanceRequestConvertPayload, background_tasks: Backgroun…`: Turns the request into a work order, carrying machine_down and the
- `async confirm_repair(request_id: int, payload: MaintenanceRequestConfirmPayload, db: Session=Depends(get_db),…`: The requester confirms the machine is OK after repair (ok=True), or
- _6 private name(s) not listed_

### `app/modules/maintenance/routes/settings.py`

GET/PUT /maintenance/settings and POST /maintenance/settings/reset/{key} on

- `read_settings(db: Session=Depends(get_db), user: User=Depends(require_app_access('maintenance')))`: 
- `update_settings(body: dict=Body(...), db: Session=Depends(get_db), user: User=Depends(require_app_access('mai…`: 
- `reset_setting(key: str, db: Session=Depends(get_db), user: User=Depends(require_app_access('maintenance')))`: 
- _2 private name(s) not listed_

### `app/modules/maintenance/routes/spares.py`

Spares page — read-only over the Store. Maintenance owns no stock: the

- `async list_spares(branch_id: int \| None=None, location_id: int \| None=None, search: str \| None=None, below…`: Every Store item that is a spare part or sits on any asset's bill of

### `app/modules/maintenance/routes/wo_procurement.py`

Raise a purchase requisition from a maintenance work order (SAP IW32

- class `WorkOrderPRLine(BaseModel)`: 
- class `WorkOrderRaisePRPayload(BaseModel)`: 
- `async list_wo_purchase_requests(wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_a…`: 
- `async raise_wo_purchase_request(wo_id: int, payload: WorkOrderRaisePRPayload, background_tasks: BackgroundTas…`: 
- _1 private name(s) not listed_

### `app/modules/maintenance/routes/work_orders.py`

- `async list_work_orders(status_filter: str \| None=Query(None, alias='status'), open_only: bool=False, mine: b…`: 
- `async create_work_order(payload: MaintenanceWorkOrderCreate, background_tasks: BackgroundTasks, db: Session=D…`: 
- `async get_work_order(wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('maintena…`: 
- `async update_work_order(wo_id: int, payload: MaintenanceWorkOrderUpdate, db: Session=Depends(get_db), user: U…`: 
- `async assign(wo_id: int, payload: MaintenanceWorkOrderAssignPayload, background_tasks: BackgroundTasks, db: S…`: 
- `async start(wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('maintenance', 'wo…`: 
- `async hold(wo_id: int, payload: MaintenanceWorkOrderReasonPayload, db: Session=Depends(get_db), user: User=De…`: 
- `async resume(wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('maintenance', 'w…`: 
- `async complete(wo_id: int, payload: MaintenanceWorkOrderCompletePayload, background_tasks: BackgroundTasks, d…`: 
- `async reopen(wo_id: int, payload: MaintenanceWorkOrderReasonPayload, db: Session=Depends(get_db), user: User=…`: 
- `async close(wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('maintenance',…`: 
- `async cancel(wo_id: int, payload: MaintenanceWorkOrderReasonPayload, db: Session=Depends(get_db), user: User=…`: 
- `async add_task(wo_id: int, payload: MaintenanceWorkOrderTaskPayload, db: Session=Depends(get_db), user: User=…`: 
- `async update_task(wo_id: int, task_id: int, payload: MaintenanceWorkOrderTaskUpdate, db: Session=Depends(get_…`: 
- `async delete_task(wo_id: int, task_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_a…`: 
- `async plan_spare(wo_id: int, payload: MaintenanceWorkOrderSparePlanPayload, db: Session=Depends(get_db), user…`: 
- `async remove_spare(wo_id: int, spare_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature…`: 
- `async issue_spare(wo_id: int, payload: MaintenanceWorkOrderSpareIssuePayload, db: Session=Depends(get_db), us…`: 
- `async return_spare(wo_id: int, payload: MaintenanceWorkOrderSpareReturnPayload, db: Session=Depends(get_db), …`: 
- `async add_labour(wo_id: int, payload: MaintenanceLabourLogPayload, db: Session=Depends(get_db), user: User=De…`: 
- `async delete_labour(wo_id: int, log_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_…`: 
- _14 private name(s) not listed_

### `app/modules/maintenance/schemas/asset.py`

- class `MaintenanceAssetCreate(BaseModel)`: 
- class `MaintenanceAssetUpdate(BaseModel)`: 
- class `MaintenanceAssetResponse(BaseModel)`: 
- class `MaintenanceAssetHistoryEntry(BaseModel)`: 

### `app/modules/maintenance/schemas/attachment.py`

- class `MaintenanceAttachmentResponse(BaseModel)`: 

### `app/modules/maintenance/schemas/pm_plan.py`

- class `MaintenancePmPlanTaskPayload(BaseModel)`: 
- class `MaintenancePmPlanTaskResponse(BaseModel)`: 
- class `MaintenancePmPlanSparePayload(BaseModel)`: 
- class `MaintenancePmPlanSpareResponse(BaseModel)`: 
- class `MaintenancePmPlanCreate(BaseModel)`: 
- class `MaintenancePmPlanUpdate(BaseModel)`: All optional. `tasks` / `spares`, when sent, replace the whole list.
- class `MaintenancePmPlanWorkOrderSummary(BaseModel)`: 
- class `MaintenancePmPlanResponse(BaseModel)`: 
- class `MaintenancePmCalendarEntry(BaseModel)`: One dot on the PM calendar: either a projected due date of an active

### `app/modules/maintenance/schemas/request.py`

- class `MaintenanceRequestCreate(BaseModel)`: 
- class `MaintenanceRequestRejectPayload(BaseModel)`: 
- class `MaintenanceRequestConvertPayload(BaseModel)`: 
- class `MaintenanceRequestConfirmPayload(BaseModel)`: 
- class `MaintenanceRequestWorkOrderSummary(BaseModel)`: 
- class `MaintenanceRequestResponse(BaseModel)`: 

### `app/modules/maintenance/schemas/spare.py`

- class `MaintenanceAssetSparePayload(BaseModel)`: 
- class `MaintenanceAssetSparesUpdate(BaseModel)`: PUT body — replaces the asset's whole bill of spares.
- class `MaintenanceAssetSpareResponse(BaseModel)`: 
- class `MaintenanceSpareLocationStock(BaseModel)`: 
- class `MaintenanceSpareAssetRef(BaseModel)`: 
- class `MaintenanceSpareResponse(BaseModel)`: One Store item on the Spares page — every number here is read from

### `app/modules/maintenance/schemas/work_order.py`

- class `MaintenanceWorkOrderTaskPayload(BaseModel)`: 
- class `MaintenanceWorkOrderTaskUpdate(BaseModel)`: 
- class `MaintenanceWorkOrderTaskResponse(BaseModel)`: 
- class `MaintenanceWorkOrderSpareIssuePayload(BaseModel)`: Issue a spare from Store. Pass spare_id to issue more against an
- class `MaintenanceWorkOrderSpareReturnPayload(BaseModel)`: 
- class `MaintenanceWorkOrderSparePlanPayload(BaseModel)`: 
- class `MaintenanceWorkOrderSpareResponse(BaseModel)`: 
- class `MaintenanceLabourLogPayload(BaseModel)`: 
- class `MaintenanceLabourLogResponse(BaseModel)`: 
- class `MaintenanceWorkOrderCreate(BaseModel)`: 
- class `MaintenanceWorkOrderUpdate(BaseModel)`: Editable details only — status moves through the action endpoints.
- class `MaintenanceWorkOrderAssignPayload(BaseModel)`: 
- class `MaintenanceWorkOrderReasonPayload(BaseModel)`: 
- class `MaintenanceWorkOrderCompletePayload(BaseModel)`: 
- class `MaintenanceWorkOrderResponse(BaseModel)`: 

### `app/modules/maintenance/sensitive.py`

The Maintenance "Maintenance costs" switch

- `sees_costs(user)`: 
- `mask_work_order(user, resp)`: Blank the money on a MaintenanceWorkOrderResponse (in place); returns it.
- `mask_summary(user, summary: dict)`: Blank the cost KPI and the cost section of a reporting summary.
- `ensure_may_enter(user, data: dict, current, fields, what: str='cost')`: 403 when a user without the switch sends a cost that differs from the

### `app/modules/maintenance/service.py`

Plain-function business rules for the Maintenance module — number

- `generate_request_number(db: Session)`: 
- `generate_work_order_number(db: Session)`: 
- `suggest_asset_code(db: Session)`: EQ-NNNN — only used when the user leaves the asset code blank.
- `now_utc()`: 
- `minutes_between(start: datetime \| None, end: datetime \| None)`: 
- `default_priority(criticality: str, machine_down: bool, db: Session \| None=None)`: Criticality A + machine down is urgent; everything else is standard.
- `user_names(db: Session, ids)`: 
- `sync_asset_status(db: Session, asset: MaintenanceAsset)`: 
- `recompute_costs(wo: MaintenanceWorkOrder)`: 
- `close_downtime(wo: MaintenanceWorkOrder, at: datetime \| None=None)`: Stops the downtime clock (machine handed back) and stores the minutes.
- `maintenance_users_for_branch(db: Session, branch_id: int \| None)`: Active users with the maintenance app for this plant. A user with no
- `notify_many(db: Session, user_ids, title: str, message: str, notification_type: str, entity_type: str, entity…`: 
- `spare_threshold(item)`: 
- `is_below_min(item, on_hand_total: float)`: 
- `suggested_order_qty(item, on_hand_total: float)`: Reorder quantity if the Store item has one, else the shortfall up to
- `on_hand_totals(db: Session, item_ids)`: FREE on-hand per item summed across every Store location.
- `maintenance_planners(db: Session, branch_id: int \| None)`: Planners = maintenance users of the plant who can verify / close work
- `check_spare_below_min(db: Session, item_id: int, wo: MaintenanceWorkOrder \| None=None, exclude_user_id: int …`: After a spares issue: if the item is critical on any asset's bill of
- `generate_pm_plan_code(db: Session)`: PM-NNNN (not yearly — a plan lives for years).
- `add_pm_interval(basis: date, unit: str, value: int)`: 
- `next_due_from(plan, basis_date: date)`: One interval of the plan's frequency after `basis_date`.
- `today_ist()`: 
- `asset_retired(asset)`: A deleted or decommissioned machine gets no PM jobs or reminders.
- `retire_asset_pm(db: Session, asset: MaintenanceAsset, reason: str='Asset decommissioned')`: Decommissioning: deactivate every PM plan on the asset and cancel every
- `open_pm_work_order(db: Session, plan_id: int)`: 
- `generate_pm_work_order(db: Session, plan, due_date: date, user_id: int \| None=None, trigger: str='calendar')`: Creates the work order for (plan, due_date) — or returns the one that
- `run_pm_plan(db: Session, plan, today: date \| None=None, user_id: int \| None=None, force: bool=False)`: One scheduler step for one plan. Returns (outcome, work_order):
- `asset_meter_text(db: Session, plan)`: 
- `advance_pm_plan(db: Session, wo: MaintenanceWorkOrder)`: Call when a PM work order is CLOSED. Records the completion on the plan
- `pm_overdue_recipients(db: Session, wo: MaintenanceWorkOrder, branch_id: int \| None)`: Assignee + the plant's maintenance planners (work_orders:approve).
- _10 private name(s) not listed_

### `app/modules/maintenance/settings.py`

Maintenance → Settings on the shared settings framework

- `get_setting(db, key: str)`: 
- `can_edit_maintenance_settings(user)`: Maintenance › Settings › Edit, like every module. (Before roles,
- `default_pm_lead_days(db)`: 
- `dashboard_pm_window_days(db)`: 
- `priority_for(db, criticality: str \| None, machine_down: bool)`: 
- `requester_confirmation_required(db)`: 
- `contract_reminder_days(db)`: 
- `default_hours_per_day(db)`: 
- `critical_spare_alert_enabled(db)`: 
- `permit_required_default(db, criticality: str \| None)`: 
- _2 private name(s) not listed_

