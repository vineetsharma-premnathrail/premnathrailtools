# Code reference (backend): production

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/production/authz.py`

Production on the central authorization framework

- `scope_path_record(model, param: str)`: Router dependency: every route with `{param}` in its path checks the
- `pending_request(db: Session, entity_type: str, entity_id: int)`: 
- `ensure_not_pending(db: Session, entity_type: str, entity_id: int, what: str, action: str)`: 
- `submit_and_self_approve(db: Session, key: str, *, entity_id: int, requester: User, title: str, reference: str…`: Submit to the engine; when the requester is themselves an approver of
- _1 private name(s) not listed_

### `app/modules/production/cost_estimating.py`

Product costing: CK11N cost estimate, CK13N itemisation, CK24 mark &

- `costing_sheet(db: Session, branch_id: int \| None, on: date \| None=None)`: (material_overhead_pct, labour_overhead_pct) from the CO costing sheet
- `active_bom(db: Session, item_id: int)`: 
- `released_estimate(db: Session, item_id: int, on: date, bom_id: int \| None=None)`: The released (or since superseded) estimate whose validity covers `on`.
- `preview(db: Session, *, item_id: int \| None=None, bom_id: int \| None=None, costing_date: date \| None=None,…`: Costs the BOM without saving anything. Returns header + lines.
- `run_estimate(db: Session, *, user_id: int \| None, remarks: str \| None=None, **kw)`: 
- `mark(db: Session, est: ProductionCostEstimate, user_id: int \| None)`: 
- `unmark(db: Session, est: ProductionCostEstimate)`: 
- `release(db: Session, est: ProductionCostEstimate, user_id: int \| None, valid_from: date \| None=None, remark…`: Writes the estimate's unit cost to the item's standard price, valid
- `cancel(db: Session, est: ProductionCostEstimate, reason: str \| None)`: 
- `standard_price_on(db: Session, item_id: int, on: date)`: Standard price valid on `on` from the history, else the item's current one.
- `order_plan_actual(db: Session, wo: ProductionWorkOrder)`: Plan (released estimate × planned qty), target (× completed qty) and
- `order_variance_list(db: Session, *, status: str \| None=None, limit: int=200)`: 
- _7 private name(s) not listed_

### `app/modules/production/costing.py`

Work-order actual cost, goods receipt at actual cost and period-end WIP.

- `record_material_issue(db: Session, wo: ProductionWorkOrder, txn, quantity: float, user_id: int \| None)`: `txn` is the Store ledger row just posted for the issue.
- `order_issue_rate(db: Session, wo_id: int, item_id: int)`: Average rate the order was charged for an item (Σ issue value ÷ Σ issue qty).
- `return_rate(db: Session, wo: ProductionWorkOrder, item_id: int)`: 
- `record_material_return(db: Session, wo: ProductionWorkOrder, txn, quantity: float, rate: float, source: str, …`: 
- `record_goods_receipt(db: Session, wo: ProductionWorkOrder, txn, quantity: float, value: float, user_id: int \…`: Moves `value` out of the order (WIP) into FG stock. When Store valued
- `labour_cost(db: Session, wo: ProductionWorkOrder, as_of: date \| None=None)`: (hours, cost) booked on the order, up to `as_of` when given.
- `order_cost(db: Session, wo: ProductionWorkOrder, as_of: date \| None=None)`: 
- `material_actuals_by_item(db: Session, wo_id: int)`: Net material cost per item from the order's cost postings.
- `receipt_cost(db: Session, wo: ProductionWorkOrder, quantity: float)`: (unit_cost, value) for receiving `quantity` finished units now.
- `wip_snapshot(db: Session, as_of: date)`: Work in progress at the end of `as_of`: for every work order (incl.
- `wip_valuation_lines(db: Session, as_of: date)`: WIP as closing-stock lines for Finance (accounts/services/inventory.py):
- _4 private name(s) not listed_

### `app/modules/production/design_transfer.py`

eBOM -> mBOM transfer (SAP PLM BOM handover / CS20-style transfer).

- class `DesignComponent()`: 
- `released_revision(bom: DesignBom)`: 
- `live_design_boms(db: Session, product_item_id: int \| None=None)`: 
- `released_design_for_product(db: Session, product_item_id: int)`: 
- `design_components(rev: DesignBomRevision)`: The revision's lines as mBOM components, one per Item Master code (the
- `diff_rows(db: Session, mbom: ProductionBom, rev: DesignBomRevision)`: Component-by-component comparison of the mBOM with an eBOM revision.

### `app/modules/production/discipline.py`

Discipline BOMs into the manufacturing BOM (SAP CWBPP / engineering

- class `DisciplineError(Exception)`: 
- class `DisciplineLines()`: 
- `load_source(db: Session, source_type: str, source_id: int)`: 
- `list_sources(db: Session, search: str \| None=None)`: 
- `merge_into(db: Session, bom: ProductionBom, source_type: str, source_id: int, multiplier: float, user_id: int…`: Adds the source's lines to the draft (per base_quantity of the
- `carry_merges(db: Session, source: ProductionBom, target: ProductionBom)`: A new version copied from `source` keeps the record of what was merged.
- `reapply_merges(db: Session, bom: ProductionBom)`: After the Design components of a draft were replaced (eBOM refresh /
- _2 private name(s) not listed_

### `app/modules/production/ecm.py`

CC01/ECM: what an implemented ECN does to Production.

- `on_ecn_implemented(db: Session, ecn, user)`: 
- `affected_orders(db: Session, ecn)`: Open work orders of the products on the ECN, and the Production BOMs
- _1 private name(s) not listed_

### `app/modules/production/effectivity.py`

BOM validity and engineering-change effectivity (SAP CS02 validity +

- class `EffectivityError(Exception)`: 
- `serial_before(serial: str \| None, effective_serial: str \| None)`: Natural comparison: "RRV-9" is before "RRV-10".
- `validate_window(valid_from: date \| None, valid_to: date \| None)`: 
- `apply_due_effectivity(db: Session, product_item_id: int \| None=None, today: date \| None=None)`: Scheduled versions whose valid_from has come take over from the active
- `activate_version(db: Session, bom: ProductionBom, user_id: int \| None)`: Approved draft -> active (or scheduled when valid_from is in the
- `check_bom_for_order(db: Session, bom: ProductionBom, start: date \| None, erp_project_id: int \| None)`: The version a new work order may use on its planned start date
- `flag_open_orders(db: Session, product_item_id: int, message: str, ecn_id: int \| None, exclude_bom_id: int \|…`: Marks every open order of the product built to another BOM version
- _3 private name(s) not listed_

### `app/modules/production/explosion.py`

Multi-level BOM explosion (SAP CS11 indented / CS12 multi-level) and

- `effective_bom(db: Session, item_id: int, on: date \| None=None, cache: dict \| None=None)`: 
- class `ExplodedRow()`: 
- `explode_multi_level(db: Session, bom: ProductionBom, quantity: float, max_depth: int=MAX_DEPTH, on: date \| N…`: Depth-first rows (parent before its children) for `quantity` units of
- `explosion_payload(db: Session, bom: ProductionBom, quantity: float, max_depth: int=MAX_DEPTH)`: 
- `create_dependent_orders(db: Session, wo, user, levels: int=MAX_DEPTH, net_free_stock: bool=False)`: CS11 -> CO01 for each make item in the order's tree: a draft work order
- `dependent_tree(db: Session, wo)`: (level, order) for every dependent order below `wo`, depth first.

### `app/modules/production/models/bom.py`

- class `ProductionBom(Base, TimestampMixin, SoftDeleteMixin)`: Bill of materials + routing for one product (a Store item). Components
- class `ProductionBomItem(Base, TimestampMixin)`: One component line — `quantity` of a Store item per `base_quantity`
- class `ProductionBomOperation(Base, TimestampMixin)`: One routing step. Planned hours for a work order = setup_hours +
- class `ProductionBomDisciplineMerge(Base, TimestampMixin)`: CWBPP: one electrical job BOM or hydraulic BOM merged into a Production

### `app/modules/production/models/cost_estimate.py`

Product cost estimates (SAP CK11N / CK13N) and the standard price they

- class `ProductionCostEstimate(Base, TimestampMixin)`: 
- class `ProductionCostEstimateLine(Base, TimestampMixin)`: One itemisation row (CK13N): a component, a routing activity or an
- class `StoreItemStandardPrice(Base, TimestampMixin)`: Standard price history of an item: every price the item carried, from

### `app/modules/production/models/mrp.py`

Material Requirements Planning (SAP PP-MRP: MD01N run, MD11-MD13 planned

- class `ProductionMrpRun(Base, TimestampMixin)`: One MRP run (MD01N) for a plant — the run log.
- class `ProductionPlannedOrder(Base, TimestampMixin)`: A planned order (MD11-MD13): quantity of an item to make or buy,
- class `ProductionMrpException(Base, TimestampMixin)`: An exception message of a run (MD06 collective list).

### `app/modules/production/models/rrv_build.py`

- class `ProductionRrvBuild(Base, TimestampMixin, SoftDeleteMixin)`: One Rail-cum-Road Vehicle being built: ties its work orders, stage
- class `ProductionRrvBuildStage(Base, TimestampMixin)`: One stage of one build — seeded from PRODUCTION_RRV_STAGES at create.
- class `ProductionRrvTest(Base, TimestampMixin, SoftDeleteMixin)`: A vehicle-level test (rail/road trial, brakes…). A failure stays on
- class `ProductionReworkOrder(Base, TimestampMixin, SoftDeleteMixin)`: Corrective work on a build — raised automatically when a vehicle
- class `ProductionRrvEvent(Base)`: Append-only build timeline ("who completed which stage, why").

### `app/modules/production/models/work_order.py`

- class `ProductionWorkOrder(Base, TimestampMixin, SoftDeleteMixin)`: An order to build `quantity_planned` units of a product from an active
- class `ProductionWorkOrderMaterial(Base, TimestampMixin)`: One component the work order needs. `issued_qty - returned_qty` is
- class `ProductionWorkOrderOperation(Base, TimestampMixin)`: One routing step of a work order. qty_good/qty_scrap are the running
- class `ProductionTimeLog(Base, TimestampMixin)`: A shop-floor booking: hours worked on an operation and the good/scrap
- class `ProductionOrderCostPosting(Base, TimestampMixin)`: CO line item of a work order (SAP KOB1): one dated, valued material

### `app/modules/production/models/workstation.py`

- class `ProductionWorkstation(Base, TimestampMixin, SoftDeleteMixin)`: A machine or work center on the shop floor that routing operations run

### `app/modules/production/mrp.py`

MRP engine (SAP MD01N multi-level, sales-order driven, ETO).

- class `MrpError(Exception)`: A real, user-facing reason the request can't be done (route → 4xx).
- class `Scope()`: The plant being planned. branch_id None = company-wide.
  - `has(self, branch_id: int \| None)`
- class `Element()`: 
- class `NetResult()`: 
- `net_item(*, stock: float, safety: float, reqs: list[Element], receipts: list[Element], today: date, params: d…`: Lot-for-lot netting of one item. `lot_size(qty) -> order qty` creates
- class `Planning()`: The planning parameters MRP uses for one item: the plant view
  - `planned_by_mrp(self)`
- `planning_for(item: StoreItem, bom: ProductionBom \| None, view: dict \| None=None)`: Item Master values, overridden by the plant row when the run is for a
- `lot_size_for(item: StoreItem, make: bool, min_order_qty: float \| None=None)`: 
- `lead_days(item: StoreItem, bom: ProductionBom \| None, qty: float, params: dict, plan: Planning \| None=None)`: 
- `active_boms(db: Session)`: product item id -> its active Production BOM (highest version).
- `low_level_codes(boms: dict[int, ProductionBom], max_depth: int=15)`: Deepest level each item appears at in any BOM structure (0 = top),
- `stock_by_item(db: Session, scope: Scope, item_ids: set[int] \| None=None)`: 
- `planned_order_peg(po: ProductionPlannedOrder)`: 
- `dependent_elements(po: ProductionPlannedOrder, bom: ProductionBom \| None)`: The components a make planned order needs, on its start date.
- `collect_elements(db: Session, scope: Scope, params: dict, today: date, boms: dict[int, ProductionBom], item_i…`: 
- `planned_order_series(db: Session)`: 
- `run_mrp(db: Session, *, branch_id: int \| None, include_unassigned: bool, user_id: int \| None, overrides: di…`: Plan one plant. Flushes; the caller commits.
- `stock_requirements(db: Session, item: StoreItem, scope: Scope, params: dict \| None=None)`: 
- _12 private name(s) not listed_

### `app/modules/production/notify.py`

Role-based Production notifications (core/events/production.py): a thin

- `pending_approver_ids(req)`: Approvers the approval engine has just notified directly.
- `fire(db: Session, event: str, *, record, title: str, message: str, entity_type: str, actor: User \| None=None…`: 

### `app/modules/production/order_project_links.py`

Production ↔ project (projects/so_projects.py). One project = one machine

- `resolve_build_element(db: Session, build, *, persist: bool=False)`: The vehicle element a build makes: the element of its delivery row when
- `build_project(db: Session, build)`: The project a build is linked to: its unit's project, else its project-level link.
- `build_projects(db: Session, builds: list)`: {build_id: project} for builds linked at PROJECT level (no unit) — list responses.
- `ensure_build_link_free(db: Session, project: PmProject, *, exclude_build_id: int \| None=None)`: One project is one machine: a project without units has at most one live build.
- `build_elements(db: Session, builds: list)`: Bulk resolve_build_element for list responses: {build_id: (project, element)}.
- `sync_build_element(db: Session, build)`: After a build changes state: re-attach its element and re-derive the
- `element_status_hook(db: Session, element: PmProjectElement, so, status: str)`: 
- `project_production_cell(db: Session, project: PmProject)`: Production cell of a project WITHOUT units: its build (one project = one machine) and the
- `production_cells(db: Session, project: PmProject, elements: list[PmProjectElement])`: 
- `apply_wo_element(db: Session, data: dict, product_item_id: int)`: Validate / fill the project link of a work order. Mutates
- `inherit_element(target: dict, source)`: Copy the project (and unit, when it has one) of a build / parent order onto new work-order data.
- `element_maps(db: Session)`: ({schedule_id: vehicle element}, {so_line_id: lot element}) of live elements.
- `element_labels(db: Session, element_ids: set[int])`: {element_id: (display, op_number, project_id)} for list responses.
- `project_labels(db: Session, project_ids: set[int])`: {project_id: 'PEW-82 — name'} for project-level rows in list responses.
- _4 private name(s) not listed_

### `app/modules/production/reports/job_card_pdf.py`

PDF builder for the Production work-order job card (shop-floor traveler).

- `build_job_card_pdf(ctx: Mapping[str, Any])`: ctx keys: wo_number, status, priority, product, quantity, uom, bom,
- _1 private name(s) not listed_

### `app/modules/production/reports/rrv_handover_docx.py`

DOCX builder for the RRV Production Handover Certificate — same content

- `build_rrv_handover_docx(ctx: Mapping[str, Any])`: Same ctx keys as rrv_handover_pdf.build_rrv_handover_pdf (printed_at /
- _2 private name(s) not listed_

### `app/modules/production/reports/rrv_handover_pdf.py`

PDF builder for the RRV Production Handover Certificate.

- `build_rrv_handover_pdf(ctx: Mapping[str, Any])`: ctx keys: build_number, rrv_model, customer, po, serial, chassis,
- _2 private name(s) not listed_

### `app/modules/production/routes/boms.py`

- `async list_boms(status_filter: str \| None=Query(None, alias='status'), product_item_id: int \| None=None, se…`: 
- `async create_bom(payload: ProductionBomCreate, db: Session=Depends(get_db), user: User=Depends(require_app_ac…`: 
- `async list_design_sources(search: str \| None=None, db: Session=Depends(get_db), _tab: User=Depends(require_f…`: Released Design BOM revisions Production can build from, with the
- `async transfer_from_design(payload: ProductionBomFromDesignPayload, db: Session=Depends(get_db), user: User=D…`: Takes the components of a released Design BOM revision into a draft
- `transfer_revision(db: Session, design: DesignBom, rev: DesignBomRevision, user: User)`: eBOM -> mBOM for one released revision (no commit). Also used when an
- `async get_bom(bom_id: int, db: Session=Depends(get_db), _tab: User=Depends(_can_read_bom))`: 
- `async bom_explosion(bom_id: int, qty: float \| None=Query(None, gt=0), levels: int=Query(explosion.MAX_DEPTH,…`: CS11/CS12: multi-level (indented) explosion through each sub-assembly's
- `async list_discipline_sources(search: str \| None=None, db: Session=Depends(get_db), _tab: User=Depends(requi…`: Electrical job BOMs and hydraulic BOMs, with whether each can be merged
- `async merge_discipline_bom(bom_id: int, payload: ProductionBomMergeDisciplinePayload, db: Session=Depends(get…`: CWBPP: merge an electrical / hydraulic BOM into this draft, tagged with
- `async remove_discipline_merge(bom_id: int, merge_id: int, db: Session=Depends(get_db), _perm: User=Depends(re…`: Takes a merged electrical / hydraulic BOM back out of the draft.
- `async design_diff(bom_id: int, revision_id: int \| None=None, db: Session=Depends(get_db), _tab: User=Depends…`: This BOM's components against its Design BOM — the latest released
- `async update_bom(bom_id: int, payload: ProductionBomUpdate, db: Session=Depends(get_db), _perm: User=Depends(…`: 
- `async activate_bom(bom_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: User=De…`: Submits the draft for activation through the central approval engine
- `async obsolete_bom(bom_id: int, db: Session=Depends(get_db), _perm: User=Depends(require_feature_action('prod…`: 
- `async new_bom_version(bom_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('produc…`: 
- `async delete_bom(bom_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- _22 private name(s) not listed_

### `app/modules/production/routes/dashboard.py`

- `async get_dashboard(db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('production', 'dashboa…`: 

### `app/modules/production/routes/engineering_change.py`

CC01/ECM read-out shared by Design (ECN page) and Production: open work

- `async ecn_affected_orders(ecn_id: int, db: Session=Depends(get_db), _user: User=Depends(_design_or_production…`: 
- _1 private name(s) not listed_

### `app/modules/production/routes/engineering_lookups.py`

Picker options for the PP wave-2 fields (job-work vendors on external

- `async lookup_vendors(search: str \| None=None, limit: int=Query(200, ge=1, le=2000), db: Session=Depends(get_…`: 
- `async lookup_sales_order_lines(product_item_id: int \| None=None, db: Session=Depends(get_db), user: User=Dep…`: Lines of open sales orders (confirmed / in execution / partly delivered).
- `async lookup_job_work_challans(vendor_id: int \| None=None, db: Session=Depends(get_db), user: User=Depends(r…`: Job-work issues from the caller's own stores / Store data scope only.
- `async lookup_design_documents(search: str \| None=None, db: Session=Depends(get_db), user: User=Depends(requi…`: Drawings / documents inside the caller's Design data scope only.

### `app/modules/production/routes/integrations.py`

Read-only Production data other modules show on their own pages — e.g.

- `async work_orders_for_project(project_id: int, db: Session=Depends(get_db), _user=Depends(require_any_app_acc…`: 

### `app/modules/production/routes/lookups.py`

Picker options for Production forms. Production users pick Store items,

- `async lookup_items(search: str \| None=None, item_type: str \| None=None, limit: int=Query(_LIMIT, ge=1, le=5…`: 
- `async lookup_locations(db: Session=Depends(get_db), user: User=Depends(require_app_access('production')))`: 
- `async lookup_projects(search: str \| None=None, db: Session=Depends(get_db), user: User=Depends(require_app_a…`: 
- `async lookup_branches(db: Session=Depends(get_db))`: 
- `async lookup_departments(db: Session=Depends(get_db))`: 
- `async lookup_users(db: Session=Depends(get_db))`: 
- `async lookup_workstations(db: Session=Depends(get_db))`: 
- `async lookup_active_boms(db: Session=Depends(get_db))`: 

### `app/modules/production/routes/mrp.py`

MRP (SAP PP-MRP) endpoints — /production/mrp.

- `suggest_category(item: StoreItem \| None)`: 
- `async get_parameters(_user: User=Depends(_CAN_VIEW))`: 
- `async run_mrp(payload: ProductionMrpRunCreate, db: Session=Depends(get_db), user: User=Depends(require_featur…`: 
- `async list_runs(branch_id: int \| None=None, limit: int=Query(50, ge=1, le=500), db: Session=Depends(get_db),…`: 
- `async get_run(run_id: int, db: Session=Depends(get_db), _user: User=Depends(_CAN_VIEW))`: 
- `async list_exceptions(run_id: int \| None=None, code: str \| None=None, item_id: int \| None=None, branch_id:…`: MD06. Without run_id: the latest completed run (of the plant, when given).
- `async stock_requirements(item_id: int, branch_id: int \| None=None, include_unassigned: bool=True, db: Sessio…`: 
- `async list_planned_orders(status: str \| None=Query('open'), procurement: str \| None=None, branch_id: int \|…`: 
- `async create_planned_order(payload: ProductionPlannedOrderCreate, db: Session=Depends(get_db), user: User=Dep…`: 
- `async update_planned_order(po_id: int, payload: ProductionPlannedOrderUpdate, db: Session=Depends(get_db), us…`: 
- `async firm_planned_orders(payload: ProductionPlannedOrderBulkPayload, db: Session=Depends(get_db), user: User…`: 
- `async delete_planned_order(po_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action…`: 
- `async convert_to_work_order(po_id: int, payload: ProductionPlannedOrderConvertWoPayload, db: Session=Depends(…`: Make planned order → draft work order through create_work_order (its
- `async convert_to_requisition(payload: ProductionPlannedOrderConvertPrPayload, background_tasks: BackgroundTas…`: Buy planned orders → purchase requisitions through the P2P create
- _12 private name(s) not listed_

### `app/modules/production/routes/planning.py`

- `async get_planning(include_draft: bool=True, db: Session=Depends(get_db), _tab: User=Depends(require_tab_acce…`: 
- _1 private name(s) not listed_

### `app/modules/production/routes/reports.py`

- `async get_report(date_from: date \| None=None, date_to: date \| None=None, db: Session=Depends(get_db), _tab:…`: 
- `async get_wip(as_of: date \| None=None, db: Session=Depends(get_db), _tab: User=Depends(require_feature_actio…`: Work in progress at the end of `as_of` (default today): cost issued to
- _1 private name(s) not listed_

### `app/modules/production/routes/rrv_builds.py`

RRV Builds — one record per Rail-cum-Road Vehicle, from planning to

- `async list_builds(status_filter: str \| None=Query(None, alias='status'), search: str \| None=None, overdue: …`: 
- `async list_rework_orders(status_filter: str \| None=Query(None, alias='status'), mine: bool=False, db: Sessio…`: 
- `async create_build(payload: _BuildCreate, db: Session=Depends(get_db), user: User=Depends(require_app_access(…`: 
- `async get_build(build_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('production…`: 
- `async update_build(build_id: int, payload: _BuildUpdate, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async hold_build(build_id: int, payload: ProductionRrvReasonPayload, db: Session=Depends(get_db), user: User=…`: 
- `async resume_build(build_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('product…`: 
- `async cancel_build(build_id: int, payload: ProductionRrvReasonPayload, db: Session=Depends(get_db), user: Use…`: 
- `async delete_build(build_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('product…`: 
- `async link_work_order(build_id: int, wo_id: int, payload: ProductionRrvLinkWorkOrderPayload, db: Session=Depe…`: 
- `async unlink_work_order(build_id: int, wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_ap…`: 
- `async material_consumption(build_id: int, db: Session=Depends(get_db), _t: User=Depends(require_tab_access('p…`: What the vehicle has actually consumed across all its work orders —
- `async update_stage(build_id: int, stage_key: str, payload: ProductionRrvStageUpdatePayload, db: Session=Depen…`: 
- `async start_stage(build_id: int, stage_key: str, db: Session=Depends(get_db), user: User=Depends(require_app_…`: 
- `async complete_stage(build_id: int, stage_key: str, payload: ProductionRrvStageCompletePayload, db: Session=D…`: Completes a stage. A sign-off stage (RRV Completion, Handover) goes
- `async stage_not_applicable(build_id: int, stage_key: str, payload: ProductionRrvReasonPayload, db: Session=De…`: 
- `async reopen_stage(build_id: int, stage_key: str, payload: ProductionRrvReasonPayload, db: Session=Depends(ge…`: 
- `async request_final_inspection(build_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acc…`: 
- `async record_test(build_id: int, payload: ProductionRrvTestCreate, db: Session=Depends(get_db), user: User=De…`: 
- `async delete_test(build_id: int, test_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_ac…`: 
- `async create_rework(build_id: int, payload: ProductionReworkOrderCreate, db: Session=Depends(get_db), user: U…`: 
- `async start_rework(rework_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('produc…`: 
- `async finish_rework(rework_id: int, payload: ProductionReworkDonePayload, db: Session=Depends(get_db), user: …`: 
- `async verify_rework(rework_id: int, payload: ProductionReworkVerifyPayload, db: Session=Depends(get_db), user…`: 
- `async reject_rework(rework_id: int, payload: ProductionRrvReasonPayload, db: Session=Depends(get_db), user: U…`: 
- `async cancel_rework(rework_id: int, payload: ProductionRrvReasonPayload, db: Session=Depends(get_db), user: U…`: 
- `async handover_certificate(build_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access(…`: 
- _21 private name(s) not listed_

### `app/modules/production/routes/shop_floor.py`

- `async shop_floor_queue(workstation_id: int \| None=None, include_pending: bool=True, db: Session=Depends(get_…`: Every not-yet-completed operation on a released / in-progress work
- `async list_time_logs(work_order_id: int \| None=None, workstation_id: int \| None=None, operator_id: int \| N…`: 
- `async create_time_log(payload: ProductionTimeLogCreate, db: Session=Depends(get_db), user: User=Depends(requi…`: 
- `async delete_time_log(log_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('produc…`: 
- _1 private name(s) not listed_

### `app/modules/production/routes/work_orders.py`

- `ensure_workstation_available(db: Session, op: ProductionWorkOrderOperation)`: 
- `async list_work_orders(status_filter: str \| None=Query(None, alias='status'), priority: str \| None=None, er…`: 
- `async create_work_order(payload: ProductionWorkOrderCreate, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async get_work_order(wo_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access('producti…`: 
- `async update_work_order(wo_id: int, payload: ProductionWorkOrderUpdate, db: Session=Depends(get_db), user: Us…`: 
- `async delete_work_order(wo_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_DELETE))`: 
- `async release_work_order(wo_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: Us…`: Submits the release through the central approval engine (workflow
- `async complete_work_order(wo_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: U…`: 
- `async close_work_order(wo_id: int, db: Session=Depends(get_db), _perm: User=Depends(require_feature_action('p…`: 
- `async cancel_work_order(wo_id: int, payload: ProductionWorkOrderCancelPayload, db: Session=Depends(get_db), _…`: 
- `async issue_materials(wo_id: int, payload: ProductionWorkOrderIssuePayload, db: Session=Depends(get_db), user…`: 
- `async reserve_work_order_materials(wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_ac…`: Re-try holding stock for lines that were short at release — e.g.
- `async return_materials(wo_id: int, payload: ProductionWorkOrderIssuePayload, db: Session=Depends(get_db), use…`: 
- `async receive_output(wo_id: int, payload: ProductionWorkOrderReceivePayload, db: Session=Depends(get_db), use…`: 
- `async list_stock_movements(wo_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_feature_action…`: 
- `async download_job_card(wo_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('produ…`: Printable A4 traveler for the shop floor: pick list + routing with
- `async get_costing(wo_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_feature_action('product…`: 
- `async start_operation(wo_id: int, op_id: int, db: Session=Depends(get_db), _perm: User=Depends(_CAN_RUN_FLOOR…`: 
- `async complete_operation(wo_id: int, op_id: int, payload: ProductionOperationCompletePayload, db: Session=Dep…`: 
- `async request_inspection(wo_id: int, op_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_…`: 
- `async link_operation_job_work(wo_id: int, op_id: int, payload: ProductionOperationJobWorkPayload, db: Session…`: Ties an external (subcontracted) step to the Store job-work challan its
- `async create_sub_orders(wo_id: int, payload: ProductionSubOrdersPayload, db: Session=Depends(get_db), user: U…`: CS11 -> CO01: draft dependent work orders for every make item
- `async list_dependents(wo_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_feature_action('pro…`: 
- `async clear_change_flag(wo_id: int, payload: ProductionChangeFlagClearPayload, db: Session=Depends(get_db), u…`: Production records what it did about an engineering change on this
- _14 private name(s) not listed_

### `app/modules/production/routes/workstations.py`

- `async list_workstations(status_filter: str \| None=Query(None, alias='status'), workstation_type: str \| None…`: 
- `async create_workstation(payload: ProductionWorkstationCreate, db: Session=Depends(get_db), _perm: User=Depen…`: 
- `async get_workstation(workstation_id: int, db: Session=Depends(get_db), _tab: User=Depends(require_tab_access…`: 
- `async update_workstation(workstation_id: int, payload: ProductionWorkstationUpdate, db: Session=Depends(get_d…`: 
- `async delete_workstation(workstation_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_act…`: 
- _5 private name(s) not listed_

### `app/modules/production/routing_control.py`

Routing control keys (SAP CA01 control key: internal / external

- class `RoutingError(Exception)`: 
- `validate_sales_assignment(db: Session, data: dict, product_item_id: int)`: The line must belong to the order and the order must be open. A line
- `sales_order_labels(db: Session, orders: list)`: 
- `child_counts(db: Session, ids: list[int])`: 
- `job_work_returned(db: Session, issue_id: int \| None)`: Has anything come back against the challan — the same item (Material
- `link_job_work(db: Session, wo, op, issue_id: int)`: 
- `decorate_operations(db: Session, op_responses: list)`: 
- `start_problem(db: Session, wo, op)`: 
- `yield_problem(wo, op, qty_good: float)`: A step can't confirm more good units than the step before it
- `completion_problem(db: Session, wo, op, no_yield_reason: str \| None)`: 
- `on_complete(wo, op, no_yield_reason: str \| None)`: 
- _2 private name(s) not listed_

### `app/modules/production/schemas/bom.py`

- class `ProductionBomItemPayload(BaseModel)`: 
- class `ProductionBomItemResponse(BaseModel)`: 
- class `ProductionBomOperationPayload(BaseModel)`: 
- class `ProductionBomOperationResponse(BaseModel)`: 
- class `ProductionBomCreate(BaseModel)`: 
- class `ProductionBomUpdate(BaseModel)`: Draft-only. `items` / `operations`, when sent, replace the full list.
- class `ProductionBomFromDesignPayload(BaseModel)`: eBOM -> mBOM transfer: the released Design BOM revision to take the
- class `ProductionBomDiffRow(BaseModel)`: 
- class `ProductionBomDesignDiff(BaseModel)`: 
- class `ProductionDesignSource(BaseModel)`: A released Design BOM revision and where Production stands on it.
- class `ProductionBomResponse(BaseModel)`: 
- class `ProductionBomDisciplineMergeResponse(BaseModel)`: 
- class `ProductionBomMergeDisciplinePayload(BaseModel)`: CWBPP: merge an electrical job's BOM or a released hydraulic BOM into
- class `ProductionDisciplineSource(BaseModel)`: 
- class `ProductionExplosionRow(BaseModel)`: One row of the multi-level (indented) explosion (CS11/CS12).
- class `ProductionExplosion(BaseModel)`: 

### `app/modules/production/schemas/insights.py`

Read-only response models for the shop-floor queue, planning, dashboard,

- class `ProductionQueueEntry(BaseModel)`: 
- class `ProductionRequirementOrder(BaseModel)`: 
- class `ProductionMaterialRequirement(BaseModel)`: 
- class `ProductionWorkstationLoad(BaseModel)`: 
- class `ProductionScheduleEntry(BaseModel)`: 
- class `ProductionPlanningResponse(BaseModel)`: 
- class `ProductionDashboardKpis(BaseModel)`: 
- class `ProductionDashboardResponse(BaseModel)`: 
- class `ProductionOutputRow(BaseModel)`: 
- class `ProductionCostRow(BaseModel)`: 
- class `ProductionUtilizationRow(BaseModel)`: 
- class `ProductionReportResponse(BaseModel)`: 
- class `ProductionLookupOption(BaseModel)`: 
- class `ProductionWipRow(BaseModel)`: One open work order's cost at the as-of date (KKAX).
- class `ProductionWipBuildTotal(BaseModel)`: 
- class `ProductionWipResponse(BaseModel)`: 

### `app/modules/production/schemas/mrp.py`

- class `ProductionMrpRunCreate(BaseModel)`: 
- class `ProductionPlannedOrderCreate(BaseModel)`: MD11 — a manual planned order (always firmed).
- class `ProductionPlannedOrderUpdate(BaseModel)`: MD12 — changing quantity or dates firms the order.
- class `ProductionPlannedOrderConvertWoPayload(BaseModel)`: 
- class `ProductionPlannedOrderConvertPrPayload(BaseModel)`: 
- class `ProductionPlannedOrderBulkPayload(BaseModel)`: 
- class `ProductionPlannedOrderResponse(BaseModel)`: 
- class `ProductionMrpRunResponse(BaseModel)`: 
- class `ProductionMrpRunDetail(ProductionMrpRunResponse)`: 
- class `ProductionMrpExceptionResponse(BaseModel)`: 

### `app/modules/production/schemas/rrv_build.py`

- class `ProductionRrvBuildStageResponse(BaseModel)`: 
- class `ProductionRrvTestResponse(BaseModel)`: 
- class `ProductionReworkOrderResponse(BaseModel)`: 
- class `ProductionRrvWorkOrderSummary(BaseModel)`: 
- class `ProductionRrvConsumptionRow(BaseModel)`: 
- class `ProductionRrvConsumption(BaseModel)`: 
- class `ProductionRrvIntegration(BaseModel)`: Status of the machine's Electrical job(s) and Hydraulic system(s) —
- class `ProductionRrvEventResponse(BaseModel)`: 
- class `ProductionRrvBuildCreate(BaseModel)`: 
- class `ProductionRrvBuildUpdate(BaseModel)`: Partial update; only fields sent are applied. Identity and handover
- class `ProductionRrvReasonPayload(BaseModel)`: 
- class `ProductionRrvLinkWorkOrderPayload(BaseModel)`: 
- class `ProductionRrvStageUpdatePayload(BaseModel)`: 
- class `ProductionRrvStageCompletePayload(BaseModel)`: 
- class `ProductionRrvTestCreate(BaseModel)`: 
- class `ProductionReworkOrderCreate(BaseModel)`: 
- class `ProductionReworkDonePayload(BaseModel)`: 
- class `ProductionReworkVerifyPayload(BaseModel)`: 
- class `ProductionRrvBuildResponse(BaseModel)`: 
- class `ProductionRrvBuildDetail(ProductionRrvBuildResponse)`: 

### `app/modules/production/schemas/time_log.py`

- class `ProductionTimeLogCreate(BaseModel)`: 
- class `ProductionTimeLogResponse(BaseModel)`: 

### `app/modules/production/schemas/work_order.py`

- class `ProductionWorkOrderMaterialResponse(BaseModel)`: 
- class `ProductionWorkOrderOperationResponse(BaseModel)`: 
- class `ProductionWorkOrderCreate(BaseModel)`: 
- class `ProductionWorkOrderUpdate(BaseModel)`: quantity_planned can only change while the order is a draft (it
- class `ProductionMaterialLinePayload(BaseModel)`: 
- class `ProductionWorkOrderIssuePayload(BaseModel)`: Issue (or return) components. location_id defaults to the work
- class `ProductionWorkOrderReceivePayload(BaseModel)`: Receive finished goods into Store. location_id defaults to the work
- class `ProductionWorkOrderCancelPayload(BaseModel)`: 
- class `ProductionOperationCompletePayload(BaseModel)`: 
- class `ProductionOperationJobWorkPayload(BaseModel)`: Link an external step to the Store job-work challan its material went out on.
- class `ProductionSubOrdersPayload(BaseModel)`: CS11: raise dependent work orders for the make items in the order's
- class `ProductionChangeFlagClearPayload(BaseModel)`: 
- class `ProductionWorkOrderResponse(BaseModel)`: 
- class `ProductionDependentOrder(BaseModel)`: 
- class `ProductionStockMovementResponse(BaseModel)`: A Store ledger row posted by this work order.
- class `ProductionCostLine(BaseModel)`: 
- class `ProductionWorkOrderCostingResponse(BaseModel)`: 

### `app/modules/production/schemas/workstation.py`

- class `ProductionWorkstationCreate(BaseModel)`: 
- class `ProductionWorkstationUpdate(BaseModel)`: 
- class `ProductionWorkstationResponse(BaseModel)`: 

### `app/modules/production/sensitive.py`

The Production "costs" sensitive switch (core/features/production.py):

- `sees_costs(user: User, *tabs: str)`: True if `user` holds the costs switch on any of `tabs`.
- `mask_bom(resp)`: 
- `mask_explosion(payload)`: Explosion payload (dict or model) — rows' unit / extended cost and the total.
- `mask_work_order(resp)`: 
- `mask_movement(resp)`: 
- `mask_consumption(resp)`: 

### `app/modules/production/service.py`

Plain-function helpers for the Production module — document numbers, BOM

- `generate_bom_number(db: Session)`: BOM-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_work_order_number(db: Session)`: WO-[YEAR]-[NUMBER], sequence scoped per year.
- `explode_bom(bom: ProductionBom, quantity: float)`: Scales the BOM's components (with their scrap allowance) and routing to
- `item_unit_cost(item: StoreItem \| None)`: Standard cost, falling back to moving-average cost; 0 when neither is set.
- `available_qty(db: Session, item_ids: list[int], location_id: int \| None=None)`: on_hand − reserved per item, at one location or summed across all.
- `outstanding_qty(material: ProductionWorkOrderMaterial)`: What's still to be issued for a line (never negative).
- `workstation_rates(db: Session, workstation_ids: set[int])`: 
- `work_order_costing(db: Session, wo: ProductionWorkOrder)`: Estimated (from the planned requirement and planned hours) vs actual
- `bom_standard_cost(db: Session, bom: ProductionBom, items: dict[int, StoreItem] \| None=None, rates: dict[int,…`: (material, labour) standard cost for `base_quantity` units of the
- `project_label(project: Project \| None)`: 
- `mark_started(wo: ProductionWorkOrder)`: First shop-floor activity (operation start, material issue or time
- `material_requirements(db: Session, include_draft: bool=True)`: Outstanding component demand of every open work order, netted per item
- `schedule_entry(wo: ProductionWorkOrder, product: StoreItem \| None)`: 
- `reserved_by_line(db: Session, materials: list[ProductionWorkOrderMaterial])`: material line id -> quantity its Store reservation still holds (0 once
- `reserve_materials(db: Session, wo: ProductionWorkOrder, user_id: int \| None)`: Reserve each line's outstanding quantity (up to what's free) at the
- `consume_reservation(db: Session, material: ProductionWorkOrderMaterial, quantity: float, location_id: int)`: Before issuing `quantity` of a line from `location_id`, hand back the
- `release_reservations(db: Session, wo: ProductionWorkOrder, status: str='cancelled')`: Give back everything a work order still holds (on cancel, complete, or
- `notify_inspection_result(db: Session, inspection, actor_id: int \| None=None)`: Called by Quality when an inspection's status changes: tells the
- `generate_rrv_build_number(db: Session, element=None)`: A vehicle is known by its project number everywhere (owner 2026-10-27), never
- `generate_rework_number(db: Session)`: RW-[YEAR]-[NUMBER], sequence scoped per year.
- `seed_rrv_stages(build: ProductionRrvBuild)`: 
- `rrv_log(db: Session, build_id: int, action: str, actor: User \| None, comment: str \| None=None)`: 
- `rrv_work_orders(db: Session, build_id: int)`: 
- `rrv_latest_tests(db: Session, build_id: int)`: Latest (by date, then id) live test record per test type.
- `rrv_open_rework(db: Session, build_id: int)`: 
- `rrv_stage_gate_problems(db: Session, build: ProductionRrvBuild, key: str, wos: list[ProductionWorkOrder] \| N…`: Everything that still blocks completing stage `key`, as sentences the
- `rrv_can_sign_off(user: User, build: ProductionRrvBuild)`: Who may DECIDE an RRV sign-off: the build manager or a production manager.
- `rrv_can_manage(user: User, build: ProductionRrvBuild)`: Management actions on a build (cancel, reopen a stage, cancel rework): the
- `rrv_notify(db: Session, build: ProductionRrvBuild, title: str, message: str, notification_type: str, actor_id…`: 
- `raise_rework(db: Session, build: ProductionRrvBuild, *, source: str, title: str, defect: str \| None, actor_i…`: 
- `rrv_on_inspection_result(db: Session, inspection, actor_id: int \| None=None)`: Quality → RRV: a failed build final inspection, or a failed
- `rework_verification_problem(db: Session, rw: ProductionReworkOrder, build: ProductionRrvBuild)`: The failed check must pass again before rework can be verified.
- `register_rrv_machine(db: Session, build: ProductionRrvBuild)`: RRV Completion: create the ERP machine for the vehicle if the build
- `apply_rrv_handover(db: Session, build: ProductionRrvBuild)`: Handover: the machine goes live — dates and warranty written to the
- `check_rrv_link(db: Session, build: ProductionRrvBuild, role: str \| None, wo: ProductionWorkOrder \| None=Non…`: Rules for tying a work order to a build (create-time or later link):
- _5 private name(s) not listed_

