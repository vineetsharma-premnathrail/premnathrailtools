# Code reference (backend): quality

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/quality/models/capa.py`

- class `QualityCapa(Base, TimestampMixin, SoftDeleteMixin)`: Corrective / preventive action in 8D form. D1 team (+ owner), D2
- class `QualityCapaTeamMember(Base, TimestampMixin)`: D1 — one member of the 8D team.
- class `QualityCapaNcr(Base, TimestampMixin)`: D2 — an NCR covered by this CAPA (the repeat-defect trigger links
- class `QualityCapaAction(Base, TimestampMixin)`: D5 corrective action / D7 preventive item with owner + due date. D6

### `app/modules/quality/models/characteristic.py`

- class `QualityCharacteristic(Base, TimestampMixin)`: Inspection characteristic master — the "what" of an inspection plan

### `app/modules/quality/models/customer_complaint.py`

- class `QualityCustomerComplaint(Base, TimestampMixin, SoftDeleteMixin)`: A customer complaint against delivered goods: logged with the item and
- class `QualityComplaintPhoto(Base, TimestampMixin)`: A photo of the failed part / site, stored in SharePoint like lot photos.

### `app/modules/quality/models/first_article.py`

- class `QualityFirstArticle(Base, TimestampMixin)`: First Article Inspection (FAI) for one item × drawing revision ×

### `app/modules/quality/models/gauge.py`

Test equipment / gauge management (SAP QM-IM: equipment as test

- class `QualityGauge(Base, TimestampMixin, SoftDeleteMixin)`: 
- class `QualityGaugeCalibration(Base, TimestampMixin)`: One calibration done on a gauge (in-house or by an NABL lab).

### `app/modules/quality/models/inspection.py`

- class `QualityInspection(Base, TimestampMixin, SoftDeleteMixin)`: A single inspection instance (incoming / in-process / final) raised
- class `QualityInspectionResult(Base, TimestampMixin)`: A single parameter/method/acceptance-criteria/observed-value/result
- class `QualityInspectionAttachment(Base, TimestampMixin)`: A file attached to a QualityInspection. Uses TimestampMixin's

### `app/modules/quality/models/inspection_call.py`

- class `QualityInspectionCall(Base, TimestampMixin)`: A customer / third-party inspection call (RITES, RDSO, the customer

### `app/modules/quality/models/inspection_lot.py`

- class `QualityInspectionLot(Base, TimestampMixin)`: One inspection of one quantity of one item at one inspection point.
- class `QualityLotResult(Base, TimestampMixin)`: One characteristic of the attached plan, copied onto the lot when the

### `app/modules/quality/models/inspection_plan.py`

- class `QualityInspectionPlan(Base, TimestampMixin, SoftDeleteMixin)`: Inspection plan = item × inspection type × revision. Its lines say
- class `QualityInspectionPlanLine(Base, TimestampMixin)`: One characteristic to check on a plan: nominal/min/max for variable

### `app/modules/quality/models/lot_attachment.py`

- class `QualityLotPhoto(Base, TimestampMixin)`: A photo taken during inspection, stored in SharePoint (same as other

### `app/modules/quality/models/masters.py`

- class `QualityDefectCode(Base, TimestampMixin)`: Defect code master. Retired with is_active=false, never deleted.
- class `QualityDispositionCode(Base, TimestampMixin)`: Disposition code master — a named disposition mapped to one of the
- class `QualityMasterValue(Base, TimestampMixin)`: One value of a simple Quality master list (NCR sources, complaint
- class `QualitySetting(Base, TimestampMixin)`: Quality → Settings single values (numbering prefixes, thresholds, KPI

### `app/modules/quality/models/ncr.py`

- class `QualityNcr(Base, TimestampMixin, SoftDeleteMixin)`: Non-Conformance Report. Raised automatically for rejected quantity /
- class `QualityNcrApproval(Base, TimestampMixin)`: One authority's sign-off on an NCR's proposed disposition. A new

### `app/modules/quality/models/quality_checklist.py`

- class `QualityChecklist(Base, TimestampMixin, SoftDeleteMixin)`: A reusable named checklist (set of parameters/methods/acceptance
- class `QualityChecklistItem(Base, TimestampMixin)`: A single parameter/method/acceptance-criteria row on a QualityChecklist.

### `app/modules/quality/models/quality_document.py`

- class `QualityDocument(Base, TimestampMixin, SoftDeleteMixin)`: A quality-related file (SOP, specification, certificate, etc.), stored

### `app/modules/quality/models/quality_standard.py`

- class `QualityStandard(Base, TimestampMixin, SoftDeleteMixin)`: A reference quality standard/specification (e.g. an internal SOP or an

### `app/modules/quality/models/rejection.py`

- class `QualityRejection(Base, TimestampMixin, SoftDeleteMixin)`: A rejected batch/item — optionally linked to an NCR and/or the

### `app/modules/quality/models/sampling.py`

- class `QualitySampleSizeCode(Base)`: ISO 2859-1 Table I: lot size range → sample size code letter, per
- class `QualityAqlPlan(Base)`: ISO 2859-1 Table II-A/B/C single sampling plan for one code letter ×

### `app/modules/quality/models/supplier_quality.py`

- class `QualitySupplierScorecard(Base, TimestampMixin, SoftDeleteMixin)`: Monthly vendor rating, computed automatically (services/supplier_quality
- class `QualityApprovedVendor(Base, TimestampMixin)`: Approved vendor list (AVL): one row per item × vendor. Rows are added
- class `QualityVendorStatusEvent(Base, TimestampMixin)`: History of an AVL row: status changes, block requests and decisions,
- class `QualityVendorAudit(Base, TimestampMixin)`: Vendor audit: scheduled, then completed with score / result and

### `app/modules/quality/order_project_links.py`

Quality's column on the project Units 360 (Project Management › All Projects › Units).

- `quality_cells(db: Session, project, elements)`: 
- `project_quality_cell(db: Session, project)`: Quality cell of a project without units: its calls and final inspection lots (order_project_id =
- _3 private name(s) not listed_

### `app/modules/quality/reports/documents.py`

Quality documents of record, generated from the lot / NCR data and

- class `DocumentNotReady(ValueError)`: 
- `inspection_report_spec(db: Session, lot: QualityInspectionLot)`: 
- `test_certificate_spec(db: Session, lot: QualityInspectionLot)`: 
- `deviation_spec(db: Session, ncr: QualityNcr)`: 
- `capa_8d_spec(db: Session, capa)`: 8D report of a CAPA (also the customer response to a complaint). The
- _7 private name(s) not listed_

### `app/modules/quality/reports/render.py`

Two renderers for one quality document "spec" — the managed Word

- `render_docx(spec: dict)`: 
- `render_pdf(spec: dict, printed: str)`: 
- _1 private name(s) not listed_

### `app/modules/quality/routes/__init__.py`

Quality routes. Importing the package registers Quality's project


### `app/modules/quality/routes/analysis.py`

Quality analysis reports (Phase 3: defect Pareto). Phase 4 adds the

- `async get_defect_pareto(basis: str='ncr', date_from: date \| None=None, date_to: date \| None=None, item_id: …`: 

### `app/modules/quality/routes/capa.py`

CAPA (8D) register and workflow endpoints. Rules live in services/capa.py.

- `async capa_meta(user: User=Depends(require_app_access('quality')))`: 
- `async list_capas(status_filter: str \| None=Query(None, alias='status'), trigger: str \| None=None, open_only…`: 
- `async create_capa(payload: QualityCapaCreate, db: Session=Depends(get_db), user: User=Depends(_CAN_CREATE))`: 
- `async get_capa(capa_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async update_capa(capa_id: int, payload: QualityCapaUpdate, db: Session=Depends(get_db), user: User=Depends(_…`: 
- `async set_team(capa_id: int, payload: QualityCapaTeamPayload, db: Session=Depends(get_db), user: User=Depends…`: 
- `async link_ncr(capa_id: int, payload: QualityCapaLinkNcrPayload, db: Session=Depends(get_db), user: User=Depe…`: 
- `async add_action(capa_id: int, payload: QualityCapaActionPayload, db: Session=Depends(get_db), user: User=Dep…`: 
- `async complete_action(capa_id: int, action_id: int, payload: QualityCapaActionDonePayload, db: Session=Depend…`: 
- `async cancel_action(capa_id: int, action_id: int, payload: QualityCapaReasonPayload, db: Session=Depends(get_…`: 
- `async advance(capa_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_EDIT))`: 
- `async effectiveness(capa_id: int, payload: QualityCapaEffectivenessPayload, db: Session=Depends(get_db), user…`: The D8 verdict — a Quality head's one-click decision, recorded in
- `async reopen(capa_id: int, payload: QualityCapaReasonPayload, db: Session=Depends(get_db), user: User=Depends…`: 
- _4 private name(s) not listed_

### `app/modules/quality/routes/complaints.py`

Customer complaint register, workflow, traceability and containment.

- `async complaint_meta(db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async complaint_stats(db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: Register KPIs: count, open, average response time, repeats, cost.
- `async traceability(item_id: int \| None=None, batch: str \| None=None, serial: str \| None=None, db: Session=…`: 
- `async list_complaints(status_filter: str \| None=Query(None, alias='status'), severity: str \| None=None, ope…`: 
- `async create_complaint(payload: QualityCustomerComplaintCreate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async get_complaint(complaint_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('qu…`: 
- `async containment(complaint_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('qual…`: 
- `async update_complaint(complaint_id: int, payload: QualityCustomerComplaintUpdate, db: Session=Depends(get_db…`: 
- `async investigate(complaint_id: int, payload: QualityComplaintInvestigatePayload, db: Session=Depends(get_db)…`: 
- `async record_response(complaint_id: int, payload: QualityComplaintResponsePayload, db: Session=Depends(get_db…`: 
- `async feedback(complaint_id: int, payload: QualityComplaintFeedbackPayload, db: Session=Depends(get_db), user…`: 
- `async close(complaint_id: int, payload: QualityComplaintClosePayload, db: Session=Depends(get_db), user: User…`: 
- `async reject(complaint_id: int, payload: QualityComplaintRejectPayload, db: Session=Depends(get_db), user: Us…`: 
- `async upload_photos(complaint_id: int, files: list[UploadFile]=File(...), caption: str \| None=Form(None), db…`: 
- `async get_photo(complaint_id: int, photo_id: int, db: Session=Depends(get_db), user: User=Depends(require_app…`: 
- `async delete_photo(complaint_id: int, photo_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_EDI…`: 
- _9 private name(s) not listed_

### `app/modules/quality/routes/dashboard.py`

- `async get_dashboard(db: Session=Depends(get_db), user: User=Depends(require_tab_access('quality', 'dashboard'…`: KPIs over the records inside the user's data scope.

### `app/modules/quality/routes/documents.py`

- `async list_documents(doc_type: str \| None=None, linked_standard_id: int \| None=None, db: Session=Depends(ge…`: 
- `async upload_documents(doc_type: str=Form(...), title: str=Form(...), version: str \| None=Form(None), linked…`: 
- `async get_document_content(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acce…`: Raw bytes for in-app viewing (img/pdf tags, or a same-origin
- `async delete_document(document_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('q…`: 

### `app/modules/quality/routes/first_articles.py`

First Article Inspection (FAI) register — rule 9. FAIs open

- `async meta()`: 
- `async list_fais(status_filter: str \| None=Query(None, alias='status'), search: str \| None=None, db: Session…`: 
- `async fai_requirement(item_id: int, vendor_name: str \| None=None, db: Session=Depends(get_db))`: Is this item + source released for regular lots? (Shown on the FAI
- `async create_fai(payload: QualityFirstArticleCreate, db: Session=Depends(get_db), user: User=Depends(_CAN_CRE…`: 
- `async get_fai(fai_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async decide_fai(fai_id: int, payload: QualityFirstArticleDecisionPayload, db: Session=Depends(get_db), user:…`: 
- _2 private name(s) not listed_

### `app/modules/quality/routes/gauges.py`

Quality › Gauges — test equipment register and calibration history

- class `QualityGaugeCreate(BaseModel)`: 
- class `QualityGaugeUpdate(BaseModel)`: 
- class `QualityGaugeCalibrationPayload(BaseModel)`: 
- class `QualityGaugeCalibrationResponse(BaseModel)`: 
- class `QualityGaugeResponse(BaseModel)`: 
- `async list_gauges(status: str \| None=None, gauge_type: str \| None=None, usable_only: bool=False, search: st…`: 
- `async get_gauge(gauge_id: int, db: Session=Depends(get_db), _user: User=Depends(_can_read))`: 
- `async create_gauge(payload: QualityGaugeCreate, db: Session=Depends(get_db), user: User=Depends(_CAN_CREATE))`: 
- `async update_gauge(gauge_id: int, payload: QualityGaugeUpdate, db: Session=Depends(get_db), _user: User=Depen…`: 
- `async add_calibration(gauge_id: int, payload: QualityGaugeCalibrationPayload, db: Session=Depends(get_db), us…`: 
- _3 private name(s) not listed_

### `app/modules/quality/routes/inspection_calls.py`

Customer / third-party inspection calls (RITES / RDSO / Customer / Other),

- `async meta(db: Session=Depends(get_db))`: 
- `async list_contracts(search: str \| None=None, required_only: bool=False, db: Session=Depends(get_db), user: …`: 
- `async set_contract_requirement(project_id: int, payload: QualityContractRequirementPayload, db: Session=Depen…`: Flag + agency on the contract. Only a Quality head (inspection calls
- `async order_project_requirement(element_id: int \| None=None, project_id: int \| None=None, db: Session=Depen…`: What the Sales Order of a project says about inspection - shown
- `async dispatch_check(payload: QualityDispatchCheckPayload, db: Session=Depends(get_db))`: Can this quantity be dispatched? Same check the Store dispatch issue
- `async list_calls(status_filter: str \| None=Query(None, alias='status'), erp_project_id: int \| None=None, or…`: 
- `async create_call(payload: QualityInspectionCallCreate, db: Session=Depends(get_db), user: User=Depends(_CAN_…`: 
- `async get_call(call_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async schedule_call(call_id: int, payload: QualityInspectionCallSchedulePayload, db: Session=Depends(get_db),…`: 
- `async record_result(call_id: int, payload: QualityInspectionCallResultPayload, db: Session=Depends(get_db), u…`: 
- `async cancel_call(call_id: int, payload: QualityInspectionCallCancelPayload, db: Session=Depends(get_db), use…`: 
- `async upload_certificate(call_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), _user: User=D…`: The agency's certificate / release note (PDF or scan). Can be attached
- `async download_certificate(call_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('…`: 
- _5 private name(s) not listed_

### `app/modules/quality/routes/inspection_lots.py`

Inspection lots: list / My Inspections, manual creation, results,

- `async lots_meta(user: User=Depends(require_app_access('quality')))`: 
- `async list_lots(status_filter: str \| None=Query(None, alias='status'), inspection_type: str \| None=None, mi…`: 
- `async create_manual_lot(payload: QualityInspectionLotCreate, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async get_lot(lot_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async lot_report_xlsx(lot_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('qualit…`: Inspection report of the lot in the ISO format F/STR/01 (Excel). Needs Print on Quality › Inspectio…
- `async refresh_plan(lot_id: int, db: Session=Depends(get_db), _user: User=Depends(require_app_access('quality'…`: 
- `async set_sampling(lot_id: int, payload: QualityLotSeverityPayload, db: Session=Depends(get_db), _user: User=…`: 
- `async assign_lot(lot_id: int, payload: QualityLotAssignPayload, db: Session=Depends(get_db), user: User=Depen…`: 
- `async start_lot(lot_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async record_results(lot_id: int, payload: QualityLotRecordResultsPayload, db: Session=Depends(get_db), user:…`: 
- `async submit_results(lot_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality…`: 
- `async set_certificate(lot_id: int, payload: QualityLotCertificatePayload, db: Session=Depends(get_db), _user:…`: 
- `async usage_decision(lot_id: int, payload: QualityLotDecisionPayload, db: Session=Depends(get_db), user: User…`: 
- `async close_lot(lot_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_EDIT))`: 
- `async cancel_lot(lot_id: int, payload: QualityLotCancelPayload, db: Session=Depends(get_db), user: User=Depen…`: 
- `async upload_photos(lot_id: int, files: list[UploadFile]=File(...), result_id: int \| None=Form(None), captio…`: 
- `async get_photo(lot_id: int, photo_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: 
- `async delete_photo(lot_id: int, photo_id: int, db: Session=Depends(get_db), user: User=Depends(require_featur…`: 
- _12 private name(s) not listed_

### `app/modules/quality/routes/inspection_plans.py`

Inspection plans: item × inspection type × revision, draft → approved →

- `async plans_meta()`: 
- `async list_inspection_plans(status_filter: str \| None=Query(None, alias='status'), inspection_type: str \| N…`: 
- `async create_inspection_plan(payload: QualityInspectionPlanCreate, db: Session=Depends(get_db), user: User=De…`: 
- `async get_inspection_plan(plan_id: int, db: Session=Depends(get_db))`: 
- `async update_inspection_plan(plan_id: int, payload: QualityInspectionPlanUpdate, db: Session=Depends(get_db),…`: 
- `async submit_inspection_plan(plan_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action…`: Draft → waiting for approval (Organization › Approval Workflows ›
- `async approve_inspection_plan(plan_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: One-click approval by a plan approver: submits a draft and approves
- `async revise_inspection_plan(plan_id: int, db: Session=Depends(get_db), user: User=Depends(_CAN_CREATE))`: 
- `async obsolete_inspection_plan(plan_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acce…`: 
- `async delete_inspection_plan(plan_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action…`: 
- _6 private name(s) not listed_

### `app/modules/quality/routes/inspections.py`

- `async list_inspections(inspection_type: str \| None=None, status_filter: str \| None=Query(None, alias='statu…`: 
- `async create_inspection(payload: QualityInspectionCreate, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async get_inspection(inspection_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('…`: 
- `async update_inspection(inspection_id: int, payload: QualityInspectionUpdate, db: Session=Depends(get_db), us…`: 
- `async delete_inspection(inspection_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_acces…`: 
- _2 private name(s) not listed_

### `app/modules/quality/routes/masters.py`

Quality masters: inspection characteristics, defect codes, disposition

- `ensure_disposition_codes(db: Session)`: 
- `async masters_meta(db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async list_characteristics(include_inactive: bool=False, search: str \| None=None, db: Session=Depends(get_db…`: 
- `async create_characteristic(payload: QualityCharacteristicCreate, db: Session=Depends(get_db), user: User=Dep…`: 
- `async update_characteristic(char_id: int, payload: QualityCharacteristicUpdate, db: Session=Depends(get_db), …`: 
- `async list_defect_codes(include_inactive: bool=False, db: Session=Depends(get_db))`: 
- `async create_defect_code(payload: QualityDefectCodeCreate, db: Session=Depends(get_db), _user: User=Depends(_…`: 
- `async update_defect_code(row_id: int, payload: QualityDefectCodeUpdate, db: Session=Depends(get_db), _user: U…`: 
- `async list_disposition_codes(include_inactive: bool=False, db: Session=Depends(get_db))`: 
- `async create_disposition_code(payload: QualityDispositionCodeCreate, db: Session=Depends(get_db), _user: User…`: 
- `async update_disposition_code(row_id: int, payload: QualityDispositionCodeUpdate, db: Session=Depends(get_db)…`: 
- `async list_master_values(list_key: str \| None=Query(None), include_inactive: bool=False, db: Session=Depends…`: 
- `async create_master_value(payload: QualityMasterValueCreate, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async update_master_value(row_id: int, payload: QualityMasterValueUpdate, db: Session=Depends(get_db), user: …`: 
- `async list_code_letters(db: Session=Depends(get_db))`: 
- `async list_aql_plans(severity: str='normal', db: Session=Depends(get_db))`: 
- `async calculate_sample(lot_size: float, aql: float, level: str='II', severity: str='normal', db: Session=Depe…`: 
- `async lookup_items(search: str \| None=None, limit: int=50, db: Session=Depends(get_db))`: 
- `async lookup_locations(db: Session=Depends(get_db))`: 
- `async lookup_users(db: Session=Depends(get_db))`: Every active user — CAPA teams and action owners come from any
- _5 private name(s) not listed_

### `app/modules/quality/routes/ncr.py`

NCR register and workflow endpoints. Rules live in services/ncr.py.

- `async ncr_meta(user: User=Depends(require_app_access('quality')))`: 
- `async list_ncrs(status_filter: str \| None=Query(None, alias='status'), severity: str \| None=None, open_only…`: 
- `async create_ncr(payload: QualityNcrCreate, db: Session=Depends(get_db), user: User=Depends(_CAN_CREATE))`: 
- `async get_ncr(ncr_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async update_ncr(ncr_id: int, payload: QualityNcrUpdate, db: Session=Depends(get_db), _user: User=Depends(req…`: 
- `async propose(ncr_id: int, payload: QualityNcrProposePayload, db: Session=Depends(get_db), user: User=Depends…`: 
- `async approve(ncr_id: int, payload: QualityNcrApprovePayload, db: Session=Depends(get_db), user: User=Depends…`: 
- `async action(ncr_id: int, payload: QualityNcrActionPayload, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async verify(ncr_id: int, payload: QualityNcrVerifyPayload, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async close(ncr_id: int, payload: QualityNcrClosePayload, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async cancel(ncr_id: int, payload: QualityNcrCancelPayload, db: Session=Depends(get_db), user: User=Depends(r…`: 
- `async delete_ncr(ncr_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- _5 private name(s) not listed_

### `app/modules/quality/routes/records.py`

Quality documents of record — inspection report, test certificate

- `async inspection_report_pdf(lot_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('…`: 
- `async test_certificate_pdf(lot_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('q…`: 
- `async deviation_pdf(ncr_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality'…`: 
- `async eight_d_pdf(capa_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')…`: 
- _8 private name(s) not listed_

### `app/modules/quality/routes/settings.py`

Quality → Settings (data only) and Quality role permission sets.

- `async get_settings(db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async update_settings(payload: QualitySettingsUpdatePayload, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async list_roles(db: Session=Depends(get_db), _user: User=Depends(require_app_access('quality')))`: 
- `async assign_role(payload: QualityRoleAssignPayload, db: Session=Depends(get_db), user: User=Depends(require_…`: 

### `app/modules/quality/routes/standards.py`

- `async list_quality_standards(status_filter: str \| None=Query(None, alias='status'), category: str \| None=No…`: 
- `async create_quality_standard(payload: QualityStandardCreate, db: Session=Depends(get_db), user: User=Depends…`: 
- `async get_quality_standard(standard_id: int, db: Session=Depends(get_db))`: 
- `async update_quality_standard(standard_id: int, payload: QualityStandardUpdate, db: Session=Depends(get_db), …`: 
- `async delete_quality_standard(standard_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_a…`: 
- _3 private name(s) not listed_

### `app/modules/quality/routes/supplier_quality.py`

Supplier quality: approved vendor list, monthly vendor rating, escalation

- `async meta(db: Session=Depends(get_db))`: 
- `async list_avl(status_filter: str \| None=Query(None, alias='status'), item_id: int \| None=None, vendor: str…`: 
- `async create_avl(payload: QualityApprovedVendorCreate, db: Session=Depends(get_db), user: User=Depends(_CAN_C…`: 
- `async get_avl(avl_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: 
- `async approve(avl_id: int, payload: QualityApprovedVendorReasonPayload, db: Session=Depends(get_db), user: Us…`: Trial → Approved: a Quality head's one-click decision, recorded in
- `async watch(avl_id: int, payload: QualityApprovedVendorReasonPayload, db: Session=Depends(get_db), user: User…`: 
- `async release_watch(avl_id: int, payload: QualityApprovedVendorReasonPayload, db: Session=Depends(get_db), us…`: 
- `async request_block(avl_id: int, payload: QualityApprovedVendorReasonPayload, db: Session=Depends(get_db), us…`: 
- `async request_unblock(avl_id: int, payload: QualityApprovedVendorReasonPayload, db: Session=Depends(get_db), …`: 
- `async partner_decision(avl_id: int, payload: QualityApprovedVendorDecisionPayload, db: Session=Depends(get_db…`: 
- `async list_ratings(period: str \| None=None, vendor: str \| None=None, db: Session=Depends(get_db))`: 
- `async run_ratings(payload: QualityRatingRunPayload, db: Session=Depends(get_db), user: User=Depends(_CAN_EDIT…`: 
- `async vendor_summary(db: Session=Depends(get_db), user: User=Depends(require_app_access('quality')))`: One row per vendor: items on the AVL by status, latest score, open vendor CAPA.
- `async list_audits(vendor: str \| None=None, status_filter: str \| None=Query(None, alias='status'), db: Sessi…`: 
- `async schedule_audit(payload: QualityVendorAuditCreate, db: Session=Depends(get_db), user: User=Depends(_CAN_…`: 
- `async complete_audit(audit_id: int, payload: QualityVendorAuditCompletePayload, db: Session=Depends(get_db), …`: 
- _5 private name(s) not listed_

### `app/modules/quality/sampling_tables.py`

ISO 2859-1 / IS 2500 Part 1 single-sampling tables, as plain data.

- `build_aql_rows()`: 
- `build_code_letter_rows()`: 
- _2 private name(s) not listed_

### `app/modules/quality/schemas/capa.py`

- class `QualityCapaTeamMemberPayload(BaseModel)`: 
- class `QualityCapaTeamMemberResponse(BaseModel)`: 
- class `QualityCapaActionPayload(BaseModel)`: 
- class `QualityCapaActionResponse(BaseModel)`: 
- class `QualityCapaCreate(BaseModel)`: 
- class `QualityCapaUpdate(BaseModel)`: 
- class `QualityCapaTeamPayload(BaseModel)`: 
- class `QualityCapaLinkNcrPayload(BaseModel)`: 
- class `QualityCapaActionDonePayload(BaseModel)`: 
- class `QualityCapaReasonPayload(BaseModel)`: 
- class `QualityCapaEffectivenessPayload(BaseModel)`: 
- class `QualityCapaResponse(BaseModel)`: 

### `app/modules/quality/schemas/customer_complaint.py`

- class `QualityCustomerComplaintPhotoResponse(BaseModel)`: 
- class `QualityCustomerComplaintCreate(BaseModel)`: 
- class `QualityCustomerComplaintUpdate(BaseModel)`: 
- class `QualityComplaintInvestigatePayload(BaseModel)`: 
- class `QualityComplaintResponsePayload(BaseModel)`: 
- class `QualityComplaintFeedbackPayload(BaseModel)`: 
- class `QualityComplaintClosePayload(BaseModel)`: 
- class `QualityComplaintRejectPayload(BaseModel)`: 
- class `QualityCustomerComplaintResponse(BaseModel)`: 

### `app/modules/quality/schemas/dashboard.py`

- class `QualityDashboardKpis(BaseModel)`: 
- class `QualityDashboardResponse(BaseModel)`: 

### `app/modules/quality/schemas/first_article.py`

- class `QualityFirstArticleCreate(BaseModel)`: 
- class `QualityFirstArticleDecisionPayload(BaseModel)`: 
- class `QualityFirstArticleResponse(BaseModel)`: 

### `app/modules/quality/schemas/inspection.py`

- class `QualityInspectionResultPayload(BaseModel)`: 
- class `QualityInspectionResultResponse(BaseModel)`: 
- class `QualityInspectionAttachmentResponse(BaseModel)`: 
- class `QualityInspectionCreate(BaseModel)`: 
- class `QualityInspectionUpdate(BaseModel)`: 
- class `QualityInspectionResponse(BaseModel)`: 

### `app/modules/quality/schemas/inspection_call.py`

- class `QualityInspectionCallCreate(BaseModel)`: 
- class `QualityInspectionCallSchedulePayload(BaseModel)`: 
- class `QualityInspectionCallResultPayload(BaseModel)`: 
- class `QualityInspectionCallCancelPayload(BaseModel)`: 
- class `QualityContractRequirementPayload(BaseModel)`: 
- class `QualityDispatchCheckPayload(BaseModel)`: 
- class `QualityInspectionCallResponse(BaseModel)`: 

### `app/modules/quality/schemas/inspection_lot.py`

- class `QualityLotResultPayload(BaseModel)`: 
- class `QualityLotResultResponse(BaseModel)`: 
- class `QualityInspectionLotCreate(BaseModel)`: Manual lot (stock re-inspection, sales return, or a check with no
- class `QualityLotRecordResultsPayload(BaseModel)`: 
- class `QualityLotAssignPayload(BaseModel)`: 
- class `QualityLotSeverityPayload(BaseModel)`: 
- class `QualityLotCertificatePayload(BaseModel)`: 
- class `QualityLotDecisionPayload(BaseModel)`: 
- class `QualityLotCancelPayload(BaseModel)`: 
- class `QualityInspectionLotResponse(BaseModel)`: 

### `app/modules/quality/schemas/inspection_plan.py`

- class `QualityInspectionPlanLinePayload(BaseModel)`: 
- class `QualityInspectionPlanLineResponse(QualityInspectionPlanLinePayload)`: 
- class `QualityInspectionPlanCreate(BaseModel)`: 
- class `QualityInspectionPlanUpdate(BaseModel)`: 
- class `QualityInspectionPlanResponse(BaseModel)`: 

### `app/modules/quality/schemas/masters.py`

- class `QualityCharacteristicCreate(BaseModel)`: 
- class `QualityCharacteristicUpdate(BaseModel)`: 
- class `QualityCharacteristicResponse(BaseModel)`: 
- class `QualityDefectCodeCreate(BaseModel)`: 
- class `QualityDefectCodeUpdate(BaseModel)`: 
- class `QualityDefectCodeResponse(BaseModel)`: 
- class `QualityDispositionCodeCreate(BaseModel)`: 
- class `QualityDispositionCodeUpdate(BaseModel)`: 
- class `QualityDispositionCodeResponse(BaseModel)`: 
- class `QualityMasterValueCreate(BaseModel)`: 
- class `QualityMasterValueUpdate(BaseModel)`: 
- class `QualityMasterValueResponse(BaseModel)`: 
- class `QualitySettingsUpdatePayload(BaseModel)`: 
- class `QualityRoleAssignPayload(BaseModel)`: 
- class `QualityAqlPlanResponse(BaseModel)`: 
- class `QualitySampleSizeCodeResponse(BaseModel)`: 
- class `QualitySamplingCalcResponse(BaseModel)`: 

### `app/modules/quality/schemas/ncr.py`

- class `QualityNcrApprovalResponse(BaseModel)`: 
- class `QualityNcrCreate(BaseModel)`: 
- class `QualityNcrUpdate(BaseModel)`: Only while the NCR is open — descriptive fields, never quantity/stock.
- class `QualityNcrProposePayload(BaseModel)`: 
- class `QualityNcrApprovePayload(BaseModel)`: 
- class `QualityNcrActionPayload(BaseModel)`: 
- class `QualityNcrVerifyPayload(BaseModel)`: 
- class `QualityNcrClosePayload(BaseModel)`: 
- class `QualityNcrCancelPayload(BaseModel)`: 
- class `QualityNcrResponse(BaseModel)`: 

### `app/modules/quality/schemas/quality_document.py`

- class `QualityDocumentResponse(BaseModel)`: 

### `app/modules/quality/schemas/quality_standard.py`

- class `QualityStandardCreate(BaseModel)`: 
- class `QualityStandardUpdate(BaseModel)`: 
- class `QualityStandardResponse(BaseModel)`: 

### `app/modules/quality/schemas/supplier_quality.py`

- class `QualityVendorStatusEventResponse(BaseModel)`: 
- class `QualityApprovedVendorCreate(BaseModel)`: 
- class `QualityApprovedVendorReasonPayload(BaseModel)`: 
- class `QualityApprovedVendorDecisionPayload(BaseModel)`: 
- class `QualityApprovedVendorResponse(BaseModel)`: 
- class `QualityRatingRunPayload(BaseModel)`: 
- class `QualitySupplierScorecardResponse(BaseModel)`: 
- class `QualityVendorAuditCreate(BaseModel)`: 
- class `QualityVendorAuditFinding(BaseModel)`: 
- class `QualityVendorAuditCompletePayload(BaseModel)`: 
- class `QualityVendorAuditResponse(BaseModel)`: 

### `app/modules/quality/service.py`

Plain-function helpers for the Quality module — inspection plan and

- `generate_inspection_plan_number(db: Session)`: IP-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_ncr_number(db: Session)`: <prefix>-[YEAR]-[NUMBER], sequence scoped per year. Prefix from
- `generate_rejection_number(db: Session)`: REJ-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_capa_number(db: Session)`: <prefix>-[YEAR]-[NUMBER] (prefix from Quality → Settings, default CAPA).
- `generate_complaint_number(db: Session)`: <prefix>-[YEAR]-[NUMBER] (prefix from Quality → Settings, default COMP).
- `generate_vendor_audit_number(db: Session)`: <prefix>-[YEAR]-[NUMBER] (prefix from Quality → Settings, default VA).
- `generate_inspection_number(db: Session, type_code: str)`: INSP-[TYPE]-[YEAR]-[NUMBER], sequence scoped per type_code+year.
- `generate_lot_number(db: Session)`: <prefix>-[YEAR]-[NUMBER] inspection lot number, sequence scoped per
- `generate_fai_number(db: Session)`: <prefix>-[YEAR]-[NUMBER] first article number (prefix from Quality → Settings, default FAI).
- `generate_call_number(db: Session)`: <prefix>-[YEAR]-[NUMBER] inspection call number (prefix from Quality → Settings, default IC).
- _2 private name(s) not listed_

### `app/modules/quality/services/access.py`

Quality roles as Permission Matrix permission sets, and the authority

- `is_quality_head(user: User)`: 
- `is_quality_engineer(user: User)`: Engineer authority (heads hold it too).
- `can_decide_lot(user: User)`: 
- `can_approve_fai(user: User)`: First article approval releases an item / revision / vendor for
- `can_record_call_result(user: User)`: Recording a third-party inspection result (it releases dispatch).
- `can_approve_plan(user: User)`: 
- `can_close_capa(user: User)`: D8 effectiveness verdict / closure / reopen of a CAPA — Quality head.
- `can_edit_capa(user: User)`: Working a CAPA's 8D steps (Quality engineer or head).
- `can_close_complaint(user: User)`: Reject (not valid) / close a customer complaint — Quality head.
- `can_approve_vendor(user: User)`: Approve a vendor for an item, request a block, recompute ratings —
- `can_edit_settings(user: User)`: 
- `is_design_authority(user: User)`: 
- `is_purchase_authority(user: User)`: 
- `is_partner(user: User)`: 
- `users_with_grant(db: Session, tab: str, action: str)`: Active users holding an explicit quality grant (JSON column, so
- `quality_heads(db: Session)`: 
- `quality_engineers(db: Session)`: 
- `partners(db: Session)`: 
- `purchase_contacts(db: Session)`: Purchase heads (User.is_purchase_head); when nobody is flagged, every
- `apply_role(user: User, role: str, db: Session \| None=None)`: Give `user` the Quality role — the matching Role row (seeded as e.g.
- `user_quality_roles(user: User)`: 
- _3 private name(s) not listed_

### `app/modules/quality/services/authz.py`

Quality on the central authorization framework

- `ensure_may_assign(db: Session, user: User, key: str, person_id: int \| None, current_id: int \| None=None)`: 403 when `user`'s role may not pick `person_id` in this field. Checked
- `system_requester(name: str)`: A transient (never saved) requester for submissions the system makes
- `pending_request(db: Session, entity_type: str, entity_id: int)`: 
- `one_click(db: Session, key: str, *, entity_id: int, actor: User, title: str, reference: str \| None=None, pro…`: Submit `proposal` for approval and approve every stage the actor can
- `approve_as(db: Session, req, actor: User, comment: str \| None=None)`: Approve every consecutive stage of `req` the actor is an approver of.
- `stored_scrap_limit(db: Session)`: The scrap value limit Quality → Settings held before the engine
- `ncr_default_stages(scrap_limit: float)`: Sequential stages; the authorities used to sign in any order, so the
- `ensure_ncr_workflow(db: Session)`: Create the stored NCR workflow on first use, seeding the Partner
- `scrap_partner_limit(db: Session)`: The scrap value above which the Partner stage applies, read from the
- `submit_ncr_disposition(db: Session, ncr: QualityNcr, user: User)`: 
- `ncr_engine_roles(req)`: (required, pending) role keys of an engine request (stage names an
- `submit_plan(db: Session, plan: QualityInspectionPlan, user: User)`: 
- `submit_vendor_block(db: Session, avl: QualityApprovedVendor, *, action: str, reason: str, user: User \| None,…`: 
- `migrate_quality_ncr_workflow(bind)`: Create the stored 'quality.ncr_disposition' workflow with the Partner
- `migrate_quality_plan_submit_grants(bind)`: Give 'quality:inspection_plans:submit' + ':cancel' to every role / user
- _14 private name(s) not listed_

### `app/modules/quality/services/capa.py`

CAPA (8D) workflow and its automatic triggers.

- class `CapaError(ValueError)`: 
- `covering_capas(db: Session, ncr: QualityNcr)`: 
- `linked_ncrs(db: Session, capa: QualityCapa)`: 
- `ncr_closure_problem(db: Session, ncr: QualityNcr)`: Rule 6: a Major / Critical NCR needs a CAPA that has its root cause and
- `link_ncr(db: Session, capa: QualityCapa, ncr: QualityNcr)`: 
- `create_manual(db: Session, data: dict, user: User)`: 
- `on_ncr_raised(db: Session, ncr: QualityNcr, user_id: int \| None)`: Automatic CAPA triggers for a new NCR:
- `raise_for_complaint(db: Session, complaint, ncr: QualityNcr \| None, user_id: int \| None)`: 
- `raise_for_vendor(db: Session, *, vendor_name: str, reason: str, user_id: int \| None, item_id: int \| None=No…`: Vendor rejection trend (rating below the On-watch limit): one open
- `raise_for_audit_finding(db: Session, *, audit_reference: str, finding: str, severity: str='major', user_id: i…`: Hook for Phase 4 audits (and vendor audits now): a Major / Minor audit
- `update(db: Session, capa: QualityCapa, data: dict, user: User)`: 
- `set_team(db: Session, capa: QualityCapa, members: list[dict], user: User)`: 
- `add_ncr(db: Session, capa: QualityCapa, ncr_id: int, user: User)`: 
- `active_actions(capa: QualityCapa)`: 
- `add_action(db: Session, capa: QualityCapa, data: dict, user: User)`: 
- `complete_action(db: Session, capa: QualityCapa, action: QualityCapaAction, *, evidence: str \| None, evidence…`: 
- `cancel_action(db: Session, capa: QualityCapa, action: QualityCapaAction, *, reason: str \| None, user: User)`: 
- `advance(db: Session, capa: QualityCapa, user: User)`: Moves the CAPA to its next 8D stage after checking the stage is complete.
- `recurrences(db: Session, capa: QualityCapa)`: NCRs of the same item + defect code raised after the actions were
- `check_effectiveness(db: Session, capa: QualityCapa, *, effective: bool, remarks: str \| None, user: User, tod…`: 
- `reopen(db: Session, capa: QualityCapa, *, reason: str \| None, user: User)`: 
- `overdue_actions(db: Session, today: date \| None=None)`: 
- `effectiveness_due(db: Session, today: date \| None=None)`: 
- `is_overdue(capa: QualityCapa, today: date \| None=None)`: 
- _10 private name(s) not listed_

### `app/modules/quality/services/complaints.py`

Customer complaints: log → investigate (NCR + CAPA, traceability,

- class `ComplaintError(ValueError)`: 
- `create(db: Session, data: dict, user: User)`: 
- `update(db: Session, c: QualityCustomerComplaint, data: dict, user: User)`: 
- `start_investigation(db: Session, c: QualityCustomerComplaint, *, owner_id: int \| None, user: User)`: Raises the complaint NCR (source complaint) and the CAPA (trigger
- `record_response(db: Session, c: QualityCustomerComplaint, *, response_text: str \| None, user: User)`: 
- `customer_feedback(db: Session, c: QualityCustomerComplaint, *, accepted: bool, reference: str \| None, remark…`: 
- `close(db: Session, c: QualityCustomerComplaint, *, resolution_notes: str \| None, user: User)`: 
- `reject(db: Session, c: QualityCustomerComplaint, *, reason: str \| None, user: User)`: 
- `total_cost(c: QualityCustomerComplaint)`: 
- `response_days(c: QualityCustomerComplaint)`: 
- `traceability(db: Session, *, item_id: int \| None, batch: str \| None, serial: str \| None)`: Serial / batch → inspection lots (with their GRN / vendor or work order
- `dispatches_of(db: Session, *, item_id: int \| None, keys: list[str])`: 
- `batch_stock(db: Session, *, item_id: int, keys: list[str])`: Quantity of the batch still in each store by stock type, from the
- `containment(db: Session, c: QualityCustomerComplaint)`: Other units of the same batch: still in stock (by store and stock type)
- `related_open(db: Session, c: QualityCustomerComplaint)`: 
- _7 private name(s) not listed_

### `app/modules/quality/services/dispatch.py`

Dispatch release — rule 8: finished goods are not dispatched without a

- class `DispatchBlocked(ValueError)`: 
- `final_inspection_needed(db: Session, item: StoreItem)`: 
- `check(db: Session, *, item_id: int, quantity: float, batch_number: str \| None=None, erp_project_id: int \| N…`: Every reason this quantity can't be dispatched yet (empty = allowed).
- `ensure_dispatch_allowed(db: Session, *, lines: list[dict], erp_project_id: int \| None, exclude_issue_id: int…`: lines: [{item_id, quantity, batch_number}]. Raises DispatchBlocked
- _3 private name(s) not listed_

### `app/modules/quality/services/first_article.py`

First Article Inspection (FAI) — rule 9: new items, new drawing

- class `FaiError(ValueError)`: 
- `source_label(vendor: str \| None)`: 
- `current_drawing_ref(db: Session, item_id: int)`: The item's released drawing revision(s) in the Design module, e.g.
- `applies(db: Session, item: StoreItem \| None, base_type: str)`: 
- `requirement(db: Session, item: StoreItem, vendor: str \| None, base_type: str)`: None when the item + current drawing + source is released for regular
- `start_for_receipt(db: Session, *, item: StoreItem, vendor_name: str \| None, base_type: str, source_type: str…`: Decides whether the lot about to be created is the first article.
- `link_lot(fai: QualityFirstArticle \| None, lot: QualityInspectionLot)`: 
- `base_type_for_lot(lot: QualityInspectionLot)`: 
- `ensure_released(db: Session, lot: QualityInspectionLot)`: Rule 9 at the usage decision: a regular incoming / job-work / final
- `check_production_release(db: Session, item: StoreItem \| None, wo_number: str)`: Rule 9 for production: while the product's in-house first article is
- `create_manual(db: Session, *, item: StoreItem, vendor_name: str \| None, quantity: float, location_id: int \|…`: A first article that didn't come through a GRN / production output
- `approve(db: Session, fai: QualityFirstArticle, *, remarks: str \| None, user: User)`: 
- `reject(db: Session, fai: QualityFirstArticle, *, remarks: str \| None, user: User)`: 
- _7 private name(s) not listed_

### `app/modules/quality/services/gauges.py`

Gauge / test-equipment calibration control (QM-IM, ISO 9001 7.1.5).

- class `GaugeError(Exception)`: 
- `calibration_state(g: QualityGauge, today: date \| None=None)`: ok / due_soon (within 15 days) / overdue / never_calibrated / blocked.
- `usable_problem(g: QualityGauge \| None, gauge_id: int \| None=None, today: date \| None=None)`: 
- `check_usable(db: Session, gauge_id: int)`: 
- `record_calibration(db: Session, g: QualityGauge, *, calibrated_on: date, result: str, user_id: int \| None, n…`: 
- `due_soon(db: Session, within_days: int, today: date \| None=None)`: 

### `app/modules/quality/services/inspection_calls.py`

Customer / third-party inspection calls (RITES, RDSO, customer, other).

- class `CallError(ValueError)`: 
- `create(db: Session, data: dict, user: User)`: 
- `schedule(db: Session, call: QualityInspectionCall, *, call_date: date, inspector_name: str \| None, remarks: …`: 
- `record_result(db: Session, call: QualityInspectionCall, *, result: str, accepted_qty: float \| None, rejected…`: 
- `cancel(db: Session, call: QualityInspectionCall, *, reason: str, user: User)`: 
- `due_for_reminder(db: Session, days: int, today: date \| None=None)`: 
- `notify_scheduled(db: Session, call: QualityInspectionCall, actor: User)`: Bell-only notice that a call was raised / scheduled (the Teams
- _3 private name(s) not listed_

### `app/modules/quality/services/inspection_report.py`

Inspection report of one lot as an Excel sheet in the owner's ISO format F/STR/01

- class `ReportRow()`: 
- class `ReportData()`: 
- `collect(db: Session, lot: QualityInspectionLot)`: 
- `build_xlsx(data: ReportData)`: 
- `report_filename(lot_number: str)`: 
- _7 private name(s) not listed_

### `app/modules/quality/services/lots.py`

Inspection lot lifecycle and the hooks other modules call.

- class `LotError(ValueError)`: User-facing rule violation; `status` is the HTTP status to use.
- `needs_inspection_on_receipt(db: Session, item: StoreItem \| None, inspection_type: str='incoming')`: Incoming: the Item Master flag decides. Final (production output):
- `attach_plan(db: Session, lot: QualityInspectionLot)`: Copies the item's approved current plan onto the lot as result rows,
- `order_project_link_of(obj)`: {order_project_id, order_project_element_id} copied from a source
- `create_lot(db: Session, *, inspection_type: str, source_type: str, item: StoreItem, quantity: float, location…`: receive_into_quality: post a quality_in receipt now (material arriving
- `create_lot_for_grn_line(db: Session, grn, line, item: StoreItem, vendor_name: str \| None, user_id: int, unit…`: quantity / batch_number: a batch-managed line gets one lot per heat
- `create_lot_for_production_output(db: Session, *, work_order, item: StoreItem, quantity: float, location_id: i…`: `unit_cost`: the work order's actual cost per unit (GR at actual cost,
- `needs_job_work_inspection(db: Session, item: StoreItem \| None)`: Job work receipt: the item is inspection-controlled, or has an approved
- `create_lot_for_job_work_receipt(db: Session, *, material_return, line, item: StoreItem, vendor_name: str \| N…`: Store: material coming back from a job-work vendor (a material return
- `refresh_plan(db: Session, lot: QualityInspectionLot)`: 
- `set_sampling_severity(db: Session, lot: QualityInspectionLot, severity: str)`: 
- `assign(db: Session, lot: QualityInspectionLot, user_id: int, actor: User)`: 
- `start(db: Session, lot: QualityInspectionLot, user: User)`: 
- `record_results(db: Session, lot: QualityInspectionLot, entries: list[dict], user: User)`: 
- `submit_results(db: Session, lot: QualityInspectionLot, user: User)`: 
- `set_test_certificate(db: Session, lot: QualityInspectionLot, received: bool, reference: str \| None)`: 
- `worst_failed_class(lot: QualityInspectionLot)`: 
- `decide(db: Session, lot: QualityInspectionLot, *, decision: str, user: User, accepted_qty: float \| None=None…`: Lot decision. Posts stock QUALITY→FREE / QUALITY→BLOCKED, writes the
- `close(db: Session, lot: QualityInspectionLot, user: User)`: 
- `cancel(db: Session, lot: QualityInspectionLot, user: User, reason: str)`: 
- `lot_age_days(lot: QualityInspectionLot, today: date \| None=None)`: 
- `ceil_qty(q: float)`: 
- _7 private name(s) not listed_

### `app/modules/quality/services/ncr.py`

NCR workflow: raise (auto from a lot decision, or manual) → propose a

- class `NcrError(ValueError)`: 
- `raise_from_lot(db: Session, lot: QualityInspectionLot, *, quantity: float, user: User, deviation: bool)`: 
- `create_manual(db: Session, data: dict, user: User)`: 
- `required_roles(db: Session, ncr: QualityNcr)`: Pre-engine role table — only for dispositions proposed before Quality
- `active_approvals(ncr: QualityNcr)`: 
- `pending_roles(db: Session, ncr: QualityNcr)`: 
- `engine_request(db: Session, ncr: QualityNcr)`: The NCR's latest central approval request (None for dispositions
- `uses_legacy_approval(db: Session, ncr: QualityNcr)`: 
- `propose_disposition(db: Session, ncr: QualityNcr, *, disposition_code_id: int, remarks: str \| None, customer…`: 
- `approve_disposition(db: Session, ncr: QualityNcr, *, role: str, approve: bool, remarks: str \| None, user: Us…`: 
- `on_return_to_vendor(db: Session, ncr: QualityNcr, user: User)`: Hook: records the P2P Return to Vendor (RTV) document against the GRN
- `execute_action(db: Session, ncr: QualityNcr, *, action_reference: str, remarks: str \| None, user: User)`: 
- `on_reinspection_decided(db: Session, lot: QualityInspectionLot)`: A re-inspection lot got its decision — nothing to post (the lot did
- `verify(db: Session, ncr: QualityNcr, *, remarks: str \| None, user: User)`: 
- `close(db: Session, ncr: QualityNcr, *, material_cost: float \| None, rework_cost: float \| None, other_cost: …`: 
- `cancel(db: Session, ncr: QualityNcr, *, reason: str, user: User)`: 
- `held_in_blocked(db: Session, item_id: int, location_id: int)`: Blocked stock that open NCRs hold at a store — only the NCR's
- `cost_of_non_quality(ncr: QualityNcr)`: 
- _11 private name(s) not listed_

### `app/modules/quality/services/order_project_inspection.py`

Quality against PM projects and their units (Project Management › All Projects).

- class `LinkError(ValueError)`: 
- `agency_label(db: Session, value: str \| None)`: 
- `resolve_link(db: Session, project_id: int \| None, element_id: int \| None, *, allow_cancelled: bool=False)`: Validate a project pick from a form. Element given → it must
- `so_requirement(db: Session, element: PmProjectElement \| None, project: PmProject \| None=None)`: 
- `apply_to_call(db: Session, data: dict, project: PmProject, element: PmProjectElement \| None)`: The SO decides the agency: fill it in, refuse a different one, and
- `calls_for_element(db: Session, element_id: int)`: 
- `cleared_qty(calls: list[QualityInspectionCall], item_id: int \| None=None)`: 
- `inspection_required_for_element(db: Session, element: PmProjectElement)`: (required, agency, cleared) from the element's Sales Order. Not
- `trigger_inspection_milestone(db: Session, call: QualityInspectionCall)`: Accepted / partly accepted call: the 'inspection' billing milestone of
- `element_dispatch_problems(db: Session, *, element_id: int, item_id: int, item_name: str, quantity: float, dis…`: Rule 8b against the element's Sales Order (used by dispatch.check when
- `link_display(db: Session, rows: list)`: {row.id: {op_number, element_no, element_label, so_id, so_number}} for
- _2 private name(s) not listed_

### `app/modules/quality/services/pareto.py`

Defect Pareto: defect codes ranked by occurrences with cumulative %.

- `defect_pareto(db: Session, *, basis: str='ncr', date_from: date \| None=None, date_to: date \| None=None, ite…`: `user` limits the NCRs / lots to that user's data scope.

### `app/modules/quality/services/plans.py`

Inspection plan lifecycle: draft → approved → obsolete, one approved

- class `PlanError(ValueError)`: User-facing rule violation (route maps it to 409/422).
- `current_plan(db: Session, item_id: int, inspection_type: str)`: 
- `validate_for_approval(db: Session, plan: QualityInspectionPlan)`: 
- `approve_plan(db: Session, plan: QualityInspectionPlan, user_id: int)`: 
- `new_revision(db: Session, plan: QualityInspectionPlan, plan_number: str, user_id: int)`: 
- `obsolete_plan(db: Session, plan: QualityInspectionPlan)`: 

### `app/modules/quality/services/production_gates.py`

In-process inspection — Production routing operations marked

- class `GateError(ValueError)`: 
- class `GateState()`: 
  - `requested(self)`
- `gate_state(db: Session, op, lots: dict \| None=None, legacy: dict \| None=None)`: lots / legacy: optional prefetched {id: row} maps (list views).
- `completion_problem(db: Session, op)`: Why this gated operation can't be completed yet (None = it can).
- `start_problem(db: Session, wo, op)`: The next operation is held while an earlier quality gate is undecided
- `request_gate_lot(db: Session, wo, op, user: User)`: 
- `on_gate_lot_decided(db: Session, lot: QualityInspectionLot, ncrs: list, user: User)`: Tells the work order's supervisor / creator the gate result, and for
- _1 private name(s) not listed_

### `app/modules/quality/services/role_events.py`

Role-based Quality notifications (core/events/quality.py): notify_event

- `pending_approver_ids(req)`: Approvers the approval engine has just notified directly.
- `fire(db: Session, event: str, *, record, title: str, message: str, entity_type: str, actor: User \| None=None…`: 
- _1 private name(s) not listed_

### `app/modules/quality/services/sampling.py`

Sample size and accept/reject numbers for an inspection lot.

- class `SamplingResult()`: 
- `ensure_sampling_tables(db: Session)`: Seeds the AQL tables on a fresh database (the migration seeds
- `nearest_aql(aql: float)`: Snaps a typed AQL (e.g. 1) to the table's preferred value (1.0).
- `code_letter_for(db: Session, lot_size: float, level: str='II')`: 
- `aql_plan(db: Session, lot_size: float, aql: float, level: str='II', severity: str='normal')`: 
- `sampling_for_line(db: Session, *, lot_size: float, classification: str, sampling_type: str, aql: float \| Non…`: 

### `app/modules/quality/services/settings.py`

Quality → Settings: data-only values (numbering prefixes, thresholds,

- `coerce_setting(key: str, value)`: Validates and normalizes one setting value; raises ValueError with a
- `get_setting(db: Session, key: str)`: 
- `setting_on(db: Session, key: str)`: An on / off Quality setting (stored as the choice 'on' or 'off').
- `get_all_settings(db: Session)`: 
- `save_settings(db: Session, values: dict)`: Validates every value first, then writes — a bad value saves nothing.
- `ensure_master_lists(db: Session)`: Inserts any missing seed value (never re-activates a retired one).
- `active_master_values(db: Session, list_key: str)`: 

### `app/modules/quality/services/standard_checklist.py`

The default incoming inspection checklist = the ISO format F/STR/01

- `ensure_standard_incoming_plan(db: Session)`: Creates the F/STR/01 characteristics and plan when missing; returns the plan.
- `is_standard_plan(plan: QualityInspectionPlan \| None)`: 
- _2 private name(s) not listed_

### `app/modules/quality/services/supplier_quality.py`

Supplier quality: approved vendor list (item × vendor), ISO 2859-1

- class `SupplierError(ValueError)`: 
- `vendor_key(name: str \| None)`: 
- `get_avl(db: Session, item_id: int, vendor_name: str \| None)`: 
- `ensure_avl(db: Session, item: StoreItem, vendor_name: str \| None, user_id: int \| None, vendor_id: int \| No…`: The AVL row for item × vendor, created on first supply: Trial for a new
- `create_manual(db: Session, *, item_id: int, vendor_name: str, vendor_id: int \| None, remarks: str \| None, u…`: 
- `approve(db: Session, avl: QualityApprovedVendor, *, remarks: str \| None, user: User)`: Trial → Approved by a Quality head — only for items without first-article
- `on_fai_approved(db: Session, fai, user: User)`: Rule 9 ↔ AVL: an approved first article from a vendor approves that
- `put_on_watch(db: Session, avl: QualityApprovedVendor, *, reason: str \| None, user: User)`: 
- `release_watch(db: Session, avl: QualityApprovedVendor, *, reason: str \| None, user: User)`: 
- `request_block(db: Session, avl: QualityApprovedVendor, *, reason: str \| None, user: User \| None, action: st…`: Block (or unblock) needs a Partner — this records the request and asks them.
- `decide_pending(db: Session, avl: QualityApprovedVendor, *, approve: bool, remarks: str \| None, user: User)`: Old 'Partner decision' endpoint: decides the engine request when there
- `apply_pending_decision(db: Session, avl: QualityApprovedVendor, *, approve: bool, note: str \| None, user: Us…`: Carry out a decided block / unblock request.
- `lot_sampling(db: Session, item: StoreItem, vendor_name: str \| None, user_id: int \| None, inspection_type: s…`: Sampling state + skip-lot for a new vendor lot. Returns (None, False)
- `on_lot_decided(db: Session, lot: QualityInspectionLot)`: ISO 2859-1 switching per item × vendor (simplified): normal → tightened
- `blocked_problem(db: Session, item_id: int, vendor_name: str \| None)`: 
- `ensure_po_allowed(db: Session, vendor_name: str \| None, item_ids: list[int \| None])`: P2P hook: a Blocked vendor gets no new PO lines for the blocked items.
- `previous_period(today: date \| None=None)`: 
- `compute_monthly_ratings(db: Session, period: str, user_id: int \| None=None, escalate: bool=True)`: 
- `ensure_period_rated(db: Session, period: str)`: Monthly job: rate the period once (re-runs only by a Quality head).
- `schedule_audit(db: Session, *, vendor_name: str, planned_date: date, scope: str \| None, auditor_id: int \| N…`: 
- `complete_audit(db: Session, audit: QualityVendorAudit, *, audit_date: date, score: float \| None, result: str…`: 
- _9 private name(s) not listed_

