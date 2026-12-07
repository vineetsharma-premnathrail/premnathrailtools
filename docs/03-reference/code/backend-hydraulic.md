# Code reference (backend): hydraulic

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/hydraulic/access.py`

Hydraulic & Pneumatic on the central authorization framework.

- `notify_hyd_event(db: Session, background_tasks, event: str, record, entity_type: str, *, title: str, message:…`: Send a Hydraulic event to subscribed role members who may open
- `approver_ids(req: ApprovalRequest \| None)`: 
- `no_engine_approver(db: Session, key: str, perm: str, user: User)`: True when the engine has nobody to route to: the workflow is still the
- `live_request(db: Session, entity_type: str, entity_id: int)`: 
- `live_request_ids(db: Session, entity_type: str, ids)`: record id → pending request id, for list responses.
- `nobody_approves(perm: str)`: 422 for a record that nobody can approve. Admins never approve just
- `decide_live(db: Session, req: ApprovalRequest, user: User, decision: str, comment: str \| None)`: Old approve/return routes on a record with an engine request: decide it
- `submit(db: Session, key: str, perm: str, *, entity_id: int, user: User, title: str, reference: str, context: …`: engine.submit; None when the engine has no approver to route to.
- `submit_and_approve(db: Session, key: str, perm: str, *, entity_id: int, user: User, title: str, reference: st…`: An approver acting in one step (the pre-engine behaviour): submit and
- `cancel_live(db: Session, entity_type: str, entity_id: int, user: User, reason: str)`: 
- `apply_circuit_approval(db: Session, circuit: HydCircuit, actor: User, remarks: str \| None)`: 
- `notify_circuit_returned(db: Session, background_tasks, circuit: HydCircuit, actor: User)`: 
- `submit_circuit(db: Session, circuit: HydCircuit, user: User)`: 
- `check_bom_circuit(db: Session, bom: HydBom)`: Plan §11 stage order: circuit drawing approved → HBOM → HBOM release.
- `apply_bom_release(db: Session, bom: HydBom, actor: User, skip: set \| None=None)`: 
- `bom_submission(bom: HydBom, total_cost: float \| None=None)`: 
- `apply_test_completion(test: HydTest, actor: User, result: str, remarks: str \| None, db: Session \| None=None…`: 
- `test_submission(test: HydTest, result: str, remarks: str \| None)`: 
- _4 private name(s) not listed_

### `app/modules/hydraulic/calculations.py`

Fluid-power engineering calculations for the Hydraulic & Pneumatic

- class `CalculationError(ValueError)`: Raised for inputs that make a calculation meaningless — the message
- `cylinder_force(i: dict)`: 
- `cylinder_speed(i: dict)`: 
- `pump_flow(i: dict)`: 
- `pump_power(i: dict)`: 
- `motor_output(i: dict)`: 
- `pipe_sizing(i: dict)`: 
- `pressure_drop(i: dict)`: 
- `accumulator_sizing(i: dict)`: 
- `reservoir_sizing(i: dict)`: 
- `heat_load(i: dict)`: 
- `pneumatic_cylinder_force(i: dict)`: 
- `air_consumption(i: dict)`: 
- `air_receiver_sizing(i: dict)`: 
- `calc_type_catalog()`: 
- `run_calculation(calc_type: str, raw_inputs: dict)`: Validates and coerces `raw_inputs` against the calculation's declared
- _8 private name(s) not listed_

### `app/modules/hydraulic/models/bom.py`

- class `HydBom(Base, TimestampMixin, SoftDeleteMixin)`: Bill of materials for a hydraulic/pneumatic system — the component
- class `HydBomItem(Base, TimestampMixin)`: 

### `app/modules/hydraulic/models/calculation.py`

- class `HydCalculation(Base, TimestampMixin, SoftDeleteMixin)`: A saved engineering calculation (cylinder force, pump power, pipe

### `app/modules/hydraulic/models/circuit.py`

- class `HydCircuit(Base, TimestampMixin, SoftDeleteMixin)`: A hydraulic or pneumatic circuit diagram (ISO 1219 schematic) for a

### `app/modules/hydraulic/models/component.py`

- class `HydComponent(Base, TimestampMixin, SoftDeleteMixin)`: Component master — one catalog entry per fluid-power component model

### `app/modules/hydraulic/models/document.py`

- class `HydDocument(Base, TimestampMixin, SoftDeleteMixin)`: A file attached to a Hydraulic & Pneumatic record — circuit diagrams,

### `app/modules/hydraulic/models/maintenance.py`

- class `HydMaintenancePlan(Base, TimestampMixin, SoftDeleteMixin)`: A recurring maintenance task on a system — every N days and/or every
- class `HydServiceRecord(Base, TimestampMixin, SoftDeleteMixin)`: One maintenance / service job actually carried out on a system —
- class `HydServicePart(Base, TimestampMixin)`: A spare used on a service job. `issued_location_id` is set once the

### `app/modules/hydraulic/models/spare_part.py`

- class `HydSparePart(Base, TimestampMixin, SoftDeleteMixin)`: A spare part the module tracks for its systems — seal kits, filter

### `app/modules/hydraulic/models/system.py`

- class `HydSystem(Base, TimestampMixin, SoftDeleteMixin)`: One hydraulic or pneumatic system — a power pack, a brake circuit, a

### `app/modules/hydraulic/models/testing.py`

- class `HydTest(Base, TimestampMixin, SoftDeleteMixin)`: A test or inspection on a system or a single component — pressure /
- class `HydTestReading(Base, TimestampMixin)`: 

### `app/modules/hydraulic/routes/boms.py`

- `async list_boms(system_id: int \| None=None, system_type: str \| None=None, status_filter: str \| None=Query(…`: 
- `async create_bom(payload: HydBomCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_action('h…`: 
- `async get_bom(bom_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('hydraulic', 'b…`: 
- `async export_bom_csv(bom_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_action('hydraul…`: 
- `async update_bom(bom_id: int, payload: HydBomUpdate, db: Session=Depends(get_db), _perm: User=Depends(_CAN_ED…`: 
- `async submit_bom(bom_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: User=Depe…`: Sends a draft BOM for release approval through the central approval
- `async release_bom(bom_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('hydraulic'…`: An approver releasing a BOM: approves its pending release request, or
- `async revise_bom(bom_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: User=Depe…`: Copies a released BOM into its next revision as a new draft.
- `async delete_bom(bom_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('hydraulic',…`: 
- _7 private name(s) not listed_

### `app/modules/hydraulic/routes/calculations.py`

- `async list_calc_types()`: Every calculation with its input fields, units and defaults — the
- `async compute(payload: HydCalculationComputePayload)`: Runs a calculation without saving it (live calculator).
- `async list_calculations(calc_type: str \| None=None, system_type: str \| None=None, system_id: int \| None=No…`: 
- `async save_calculation(payload: HydCalculationCreate, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async get_calculation(calc_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('hydra…`: 
- `async update_calculation(calc_id: int, payload: HydCalculationUpdate, db: Session=Depends(get_db), _perm: Use…`: 
- `async delete_calculation(calc_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('hy…`: 
- _3 private name(s) not listed_

### `app/modules/hydraulic/routes/circuits.py`

- `async list_circuits(system_id: int \| None=None, system_type: str \| None=None, status_filter: str \| None=Qu…`: 
- `async create_circuit(payload: HydCircuitCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_a…`: 
- `async get_circuit(circuit_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('hydrau…`: 
- `async update_circuit(circuit_id: int, payload: HydCircuitUpdate, db: Session=Depends(get_db), _perm: User=Dep…`: 
- `async submit_circuit(circuit_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: U…`: 
- `async approve_circuit(circuit_id: int, payload: HydCircuitReviewPayload, db: Session=Depends(get_db), user: U…`: 
- `async return_circuit(circuit_id: int, payload: HydCircuitReviewPayload, background_tasks: BackgroundTasks, db…`: 
- `async revise_circuit(circuit_id: int, payload: HydCircuitRevisePayload, db: Session=Depends(get_db), user: Us…`: Raises the next revision of an approved circuit as a new draft. The
- `async delete_circuit(circuit_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('hyd…`: 
- _3 private name(s) not listed_

### `app/modules/hydraulic/routes/components.py`

- `async list_components(category: str \| None=None, system_type: str \| None=None, status_filter: str \| None=Q…`: 
- `async create_component(payload: HydComponentCreate, db: Session=Depends(get_db), user: User=Depends(require_t…`: 
- `async get_component(component_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('hy…`: 
- `async update_component(component_id: int, payload: HydComponentUpdate, db: Session=Depends(get_db), _perm: Us…`: 
- `async delete_component(component_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action(…`: 
- _2 private name(s) not listed_

### `app/modules/hydraulic/routes/dashboard.py`

- `async get_dashboard(db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('hydraulic', 'dashboar…`: 

### `app/modules/hydraulic/routes/documents.py`

- `async list_documents(entity_type: str, entity_id: int, db: Session=Depends(get_db), user: User=Depends(requir…`: 
- `async upload_documents(entity_type: str=Form(...), entity_id: int=Form(...), doc_type: str=Form('other'), tit…`: 
- `async get_document_content(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acce…`: 
- `async delete_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('h…`: 
- _5 private name(s) not listed_

### `app/modules/hydraulic/routes/lookups.py`

Picker options for Hydraulic & Pneumatic forms. Users here pick Store

- `async lookup_systems(system_type: str \| None=None, db: Session=Depends(get_db))`: 
- `async lookup_components(system_type: str \| None=None, include_obsolete: bool=False, db: Session=Depends(get_…`: 
- `async lookup_spares(db: Session=Depends(get_db))`: 
- `async lookup_circuits(system_id: int \| None=None, db: Session=Depends(get_db))`: 
- `async lookup_plans(system_id: int \| None=None, db: Session=Depends(get_db))`: 
- `async lookup_store_items(search: str \| None=None, limit: int=Query(5000, ge=1, le=5000), db: Session=Depends…`: 
- `async lookup_store_locations(db: Session=Depends(get_db))`: 
- `async lookup_projects(db: Session=Depends(get_db))`: 
- `async lookup_branches(db: Session=Depends(get_db))`: 
- `async lookup_users(db: Session=Depends(get_db))`: 

### `app/modules/hydraulic/routes/maintenance.py`

- `to_plan_responses(db: Session, plans: list[HydMaintenancePlan])`: 
- `async list_plans(system_id: int \| None=None, system_type: str \| None=None, maintenance_type: str \| None=No…`: 
- `async create_plan()`: Retired (plan rule R5) — maintenance plans are no longer raised here.
- `async get_plan(plan_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('hydraulic', …`: 
- `async update_plan(plan_id: int)`: Retired (plan rule R5) — existing plans are read-only.
- `async delete_plan(plan_id: int)`: Retired (plan rule R5) — existing plans are read-only history, kept for the export.
- _1 private name(s) not listed_

### `app/modules/hydraulic/routes/service_records.py`

- `async list_service_records(system_id: int \| None=None, plan_id: int \| None=None, service_type: str \| None=…`: 
- `async create_service_record()`: Retired (plan rule R5): service records are read-only. Use Service & Commissioning instead.
- `async get_service_record(record_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('…`: 
- `async update_service_record(record_id: int)`: Retired (plan rule R5): service records are read-only. Use Service & Commissioning instead.
- `async start_service_record(record_id: int)`: Retired (plan rule R5): service records are read-only. Use Service & Commissioning instead.
- `async complete_service_record(record_id: int)`: Retired (plan rule R5). Completion used to issue spares from Store
- `async cancel_service_record(record_id: int, payload: HydServiceRecordCancelPayload, db: Session=Depends(get_d…`: 
- `async delete_service_record(record_id: int, db: Session=Depends(get_db), _perm: User=Depends(require_tab_acti…`: 
- _5 private name(s) not listed_

### `app/modules/hydraulic/routes/spare_parts.py`

- `to_spare_responses(db: Session, spares: list[HydSparePart], with_usage: bool=False)`: 
- `async list_spares(category: str \| None=None, system_type: str \| None=None, criticality: str \| None=None, c…`: 
- `async create_spare()`: Retired (plan rule R5): spares come from the Engineering BOM recommended-spares list.
- `async get_spare(spare_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('hydraulic'…`: 
- `async update_spare(spare_id: int)`: Retired (plan rule R5): spares come from the Engineering BOM recommended-spares list.
- `async delete_spare(spare_id: int)`: Retired (plan rule R5) — existing spares are read-only history, kept for the export.
- _2 private name(s) not listed_

### `app/modules/hydraulic/routes/systems.py`

- `async list_systems(system_type: str \| None=None, status_filter: str \| None=Query(None, alias='status'), erp…`: 
- `async create_system(payload: HydSystemCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_act…`: 
- `async get_system(system_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('hydrauli…`: 
- `async update_system(system_id: int, payload: HydSystemUpdate, db: Session=Depends(get_db), _perm: User=Depend…`: 
- `async delete_system(system_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('hydra…`: 
- _4 private name(s) not listed_

### `app/modules/hydraulic/routes/testing.py`

- `judge_reading(r: dict)`: Numeric limits + a measured value decide pass/fail on their own; a
- `async list_tests(system_id: int \| None=None, component_id: int \| None=None, system_type: str \| None=None, …`: 
- `async create_test(payload: HydTestCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_action(…`: 
- `async get_test(test_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('hydraulic', …`: 
- `async update_test(test_id: int, payload: HydTestUpdate, db: Session=Depends(get_db), _perm: User=Depends(_CAN…`: 
- `async start_test(test_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_EDIT))`: 
- `async submit_test_result(test_id: int, payload: HydTestCompletePayload, background_tasks: BackgroundTasks, db…`: The tester proposes the result; a holder of Testing › Approve signs it
- `async complete_test(test_id: int, payload: HydTestCompletePayload, db: Session=Depends(get_db), user: User=De…`: An approver completing a test: approves its pending sign-off, or —
- `async retest(test_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('hydraulic'…`: Copies a completed test's setup and reading limits into a new planned test.
- `async delete_test(test_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('hydraulic…`: 
- _7 private name(s) not listed_

### `app/modules/hydraulic/schemas/bom.py`

- class `HydBomItemPayload(BaseModel)`: 
- class `HydBomItemResponse(BaseModel)`: 
- class `HydBomCreate(BaseModel)`: 
- class `HydBomUpdate(BaseModel)`: Draft-only. `items`, when sent, replaces the full list.
- class `HydBomResponse(BaseModel)`: 

### `app/modules/hydraulic/schemas/calculation.py`

- class `HydCalculationComputePayload(BaseModel)`: 
- class `HydCalculationComputeResponse(BaseModel)`: 
- class `HydCalculationCreate(BaseModel)`: 
- class `HydCalculationUpdate(BaseModel)`: Title/system/remarks only — change inputs by saving a new calculation.
- class `HydCalculationResponse(BaseModel)`: 

### `app/modules/hydraulic/schemas/circuit.py`

- class `HydCircuitCreate(BaseModel)`: 
- class `HydCircuitUpdate(BaseModel)`: Draft-only.
- class `HydCircuitReviewPayload(BaseModel)`: 
- class `HydCircuitRevisePayload(BaseModel)`: 
- class `HydCircuitRevisionSummary(BaseModel)`: 
- class `HydCircuitResponse(BaseModel)`: 

### `app/modules/hydraulic/schemas/component.py`

- class `HydComponentSpecPayload(BaseModel)`: 
- class `HydComponentCreate(BaseModel)`: 
- class `HydComponentUpdate(BaseModel)`: `category` is fixed after creation — its prefix is part of the code.
- class `HydComponentResponse(BaseModel)`: 
- _1 private name(s) not listed_

### `app/modules/hydraulic/schemas/insights.py`

- class `HydLookupOption(BaseModel)`: 
- class `HydDocumentResponse(BaseModel)`: 
- class `HydDashboardKpis(BaseModel)`: 
- class `HydDashboardPlanRow(BaseModel)`: 
- class `HydDashboardTestRow(BaseModel)`: 
- class `HydDashboardSpareRow(BaseModel)`: 
- class `HydDashboardServiceRow(BaseModel)`: 
- class `HydDashboardResponse(BaseModel)`: 

### `app/modules/hydraulic/schemas/maintenance.py`

- class `HydMaintenancePlanCreate(BaseModel)`: 
- class `HydMaintenancePlanUpdate(BaseModel)`: 
- class `HydMaintenancePlanResponse(BaseModel)`: 

### `app/modules/hydraulic/schemas/service_record.py`

- class `HydServicePartPayload(BaseModel)`: 
- class `HydServicePartResponse(BaseModel)`: 
- class `HydServiceRecordCreate(BaseModel)`: 
- class `HydServiceRecordUpdate(BaseModel)`: Open / in-progress only. `parts`, when sent, replaces the full list.
- class `HydServiceRecordCompletePayload(BaseModel)`: 
- class `HydServiceRecordCancelPayload(BaseModel)`: 
- class `HydServiceRecordResponse(BaseModel)`: 

### `app/modules/hydraulic/schemas/spare_part.py`

- class `HydSparePartCreate(BaseModel)`: 
- class `HydSparePartUpdate(BaseModel)`: 
- class `HydSparePartSystemUsage(BaseModel)`: 
- class `HydSparePartResponse(BaseModel)`: 

### `app/modules/hydraulic/schemas/system.py`

- class `HydSystemCreate(BaseModel)`: 
- class `HydSystemUpdate(BaseModel)`: 
- class `HydSystemResponse(BaseModel)`: 

### `app/modules/hydraulic/schemas/testing.py`

- class `HydTestReadingPayload(BaseModel)`: 
- class `HydTestReadingResponse(BaseModel)`: 
- class `HydTestCreate(BaseModel)`: 
- class `HydTestUpdate(BaseModel)`: Not allowed once completed. `readings`, when sent, replaces the full list.
- class `HydTestCompletePayload(BaseModel)`: 
- class `HydTestResponse(BaseModel)`: 

### `app/modules/hydraulic/service.py`

Plain-function helpers for the Hydraulic & Pneumatic module — document

- `generate_system_number(db: Session, system_type: str)`: HYS-[YEAR]-[NUMBER] for hydraulic, PNS-[YEAR]-[NUMBER] for pneumatic.
- `generate_component_code(db: Session, category: str)`: [CATEGORY PREFIX]-[NUMBER], e.g. PMP-0001 — not year-scoped, it's a master.
- `generate_circuit_number(db: Session)`: 
- `generate_bom_number(db: Session, system_type: str \| None=None)`: HBOM-[YEAR]-[NUMBER] for hydraulic, PBOM-[YEAR]-[NUMBER] for pneumatic (plan §37).
- `generate_calc_number(db: Session)`: 
- `generate_test_number(db: Session, system_type: str \| None=None)`: HTST-[YEAR]-[NUMBER] for hydraulic, PTST-[YEAR]-[NUMBER] for pneumatic (plan §37).
- `generate_plan_number(db: Session)`: 
- `generate_service_number(db: Session)`: 
- `generate_spare_code(db: Session)`: 
- `next_revision(revision: str)`: A → B → … → Z → AA → AB. Numeric revisions (1, 2…) just increment.
- `raise_retired(what: str)`: 
- `circuit_approvers(db: Session)`: Active users deliberately given hydraulic › circuits › approve (a role
- `check_choice(value: str \| None, choices, label: str)`: 
- `check_system_type(value: str \| None, allow_both: bool=False)`: 
- `get_system_or_404(db: Session, system_id: int)`: 
- `get_component_or_404(db: Session, component_id: int)`: 
- `check_store_item(db: Session, store_item_id: int \| None)`: 
- `check_user(db: Session, user_id: int \| None, label: str)`: 
- `ensure_assignee_rule(db: Session, user: User, key: str, person_id: int \| None, current_id: int \| None=None)`: The role's "Assign to" rule for this field (core/assignee_rules.py,
- `user_names(db: Session, ids: set)`: 
- `systems_by_id(db: Session, ids: set)`: 
- `components_by_id(db: Session, ids: set)`: 
- `compute_next_due_date(plan: HydMaintenancePlan)`: last done + frequency; if never done, the start date (or today) is
- `plan_due_state(plan: HydMaintenancePlan, system_hours: float \| None, today: date \| None=None)`: {'due_status', 'days_to_due', 'next_due_hours'} — the worse of the
- `mark_plan_done(plan: HydMaintenancePlan, done_on: date, running_hours: float \| None)`: 
- `store_stock(db: Session, item_ids: set)`: store item id → (on_hand, available) summed over every location.
- `stock_status(spare: HydSparePart, available: float \| None)`: 
- `spare_unit_cost(spare: HydSparePart, item: StoreItem \| None)`: The spare's own unit cost, falling back to the Store item's standard
- `can_see_costs(user: User)`: Hydraulic & Pneumatic › BOM › Prices & costs (sensitive,
- _3 private name(s) not listed_

