# API reference: quality

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


152 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/quality/analysis/defect-pareto` | `get_defect_pareto` |  | require_app_access(app_name=quality); login; require_tab_access(module=quality, subtab=reports) |  |  |
| GET | `/api/v1/quality/capa` | `list_capas` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/capa` | `create_capa` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=capa, action=create) | QualityCapaCreate | QualityCapaResponse |
| GET | `/api/v1/quality/capa/meta` | `capa_meta` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/capa/{capa_id}` | `get_capa` |  | require_app_access(app_name=quality); login |  | QualityCapaResponse |
| PATCH | `/api/v1/quality/capa/{capa_id}` | `update_capa` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=capa, action=edit) | QualityCapaUpdate | QualityCapaResponse |
| POST | `/api/v1/quality/capa/{capa_id}/actions` | `add_action` |  | require_app_access(app_name=quality); login; require_feature_action(module=quality, tab=capa, feature=actions, action=create) | QualityCapaActionPayload | QualityCapaResponse |
| POST | `/api/v1/quality/capa/{capa_id}/actions/{action_id}/cancel` | `cancel_action` |  | require_app_access(app_name=quality); login; require_feature_action(module=quality, tab=capa, feature=actions, action=cancel) | QualityCapaReasonPayload | QualityCapaResponse |
| POST | `/api/v1/quality/capa/{capa_id}/actions/{action_id}/done` | `complete_action` |  | require_app_access(app_name=quality); login | QualityCapaActionDonePayload | QualityCapaResponse |
| POST | `/api/v1/quality/capa/{capa_id}/advance` | `advance` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=capa, action=edit) |  | QualityCapaResponse |
| POST | `/api/v1/quality/capa/{capa_id}/effectiveness` | `effectiveness` | The D8 verdict — a Quality head's one-click decision, recorded in | require_app_access(app_name=quality); login | QualityCapaEffectivenessPayload | QualityCapaResponse |
| POST | `/api/v1/quality/capa/{capa_id}/ncrs` | `link_ncr` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=capa, action=edit) | QualityCapaLinkNcrPayload | QualityCapaResponse |
| POST | `/api/v1/quality/capa/{capa_id}/reopen` | `reopen` |  | require_app_access(app_name=quality); login | QualityCapaReasonPayload | QualityCapaResponse |
| PUT | `/api/v1/quality/capa/{capa_id}/team` | `set_team` |  | require_app_access(app_name=quality); login; require_feature_action(module=quality, tab=capa, feature=team, action=edit) | QualityCapaTeamPayload | QualityCapaResponse |
| GET | `/api/v1/quality/complaints` | `list_complaints` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/complaints` | `create_complaint` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=complaints, action=create) | QualityCustomerComplaintCreate | QualityCustomerComplaintResponse |
| GET | `/api/v1/quality/complaints/meta` | `complaint_meta` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/complaints/stats` | `complaint_stats` | Register KPIs: count, open, average response time, repeats, cost. | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/complaints/traceability` | `traceability` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/complaints/{complaint_id}` | `get_complaint` |  | require_app_access(app_name=quality); login |  | QualityCustomerComplaintResponse |
| PATCH | `/api/v1/quality/complaints/{complaint_id}` | `update_complaint` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=complaints, action=edit) | QualityCustomerComplaintUpdate | QualityCustomerComplaintResponse |
| POST | `/api/v1/quality/complaints/{complaint_id}/close` | `close` |  | require_app_access(app_name=quality); login | QualityComplaintClosePayload | QualityCustomerComplaintResponse |
| GET | `/api/v1/quality/complaints/{complaint_id}/containment` | `containment` |  | require_app_access(app_name=quality); login |  |  |
| POST | `/api/v1/quality/complaints/{complaint_id}/feedback` | `feedback` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=complaints, action=edit) | QualityComplaintFeedbackPayload | QualityCustomerComplaintResponse |
| POST | `/api/v1/quality/complaints/{complaint_id}/investigate` | `investigate` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=complaints, action=edit) | QualityComplaintInvestigatePayload | QualityCustomerComplaintResponse |
| POST | `/api/v1/quality/complaints/{complaint_id}/photos` | `upload_photos` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=complaints, action=edit) | Union, list | QualityCustomerComplaintResponse |
| DELETE | `/api/v1/quality/complaints/{complaint_id}/photos/{photo_id}` | `delete_photo` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=complaints, action=edit) |  | QualityCustomerComplaintResponse |
| GET | `/api/v1/quality/complaints/{complaint_id}/photos/{photo_id}` | `get_photo` |  | require_app_access(app_name=quality); login |  |  |
| POST | `/api/v1/quality/complaints/{complaint_id}/reject` | `reject` |  | require_app_access(app_name=quality); login | QualityComplaintRejectPayload | QualityCustomerComplaintResponse |
| POST | `/api/v1/quality/complaints/{complaint_id}/response` | `record_response` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=complaints, action=edit) | QualityComplaintResponsePayload | QualityCustomerComplaintResponse |
| GET | `/api/v1/quality/dashboard` | `get_dashboard` | KPIs over the records inside the user's data scope. | require_app_access(app_name=quality); login; require_tab_access(module=quality, subtab=dashboard) |  | QualityDashboardResponse |
| GET | `/api/v1/quality/documents` | `list_documents` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/documents` | `upload_documents` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=documents, action=create) | Union, list, str | list |
| DELETE | `/api/v1/quality/documents/{document_id}` | `delete_document` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/documents/{document_id}/content` | `get_document_content` | Raw bytes for in-app viewing (img/pdf tags, or a same-origin | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/first-articles` | `list_fais` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/first-articles` | `create_fai` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=first_article, action=create) | QualityFirstArticleCreate | QualityFirstArticleResponse |
| GET | `/api/v1/quality/first-articles/meta` | `meta` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/first-articles/requirement` | `fai_requirement` | Is this item + source released for regular lots? (Shown on the FAI | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/first-articles/{fai_id}` | `get_fai` |  | require_app_access(app_name=quality); login |  | QualityFirstArticleResponse |
| POST | `/api/v1/quality/first-articles/{fai_id}/decision` | `decide_fai` |  | require_app_access(app_name=quality); login | QualityFirstArticleDecisionPayload | QualityFirstArticleResponse |
| GET | `/api/v1/quality/gauges` | `list_gauges` |  | require_app_access(app_name=quality); login; _can_read |  | list |
| POST | `/api/v1/quality/gauges` | `create_gauge` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=masters, action=create) | QualityGaugeCreate | QualityGaugeResponse |
| GET | `/api/v1/quality/gauges/{gauge_id}` | `get_gauge` |  | require_app_access(app_name=quality); login; _can_read |  | QualityGaugeResponse |
| PATCH | `/api/v1/quality/gauges/{gauge_id}` | `update_gauge` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=masters, action=edit) | QualityGaugeUpdate | QualityGaugeResponse |
| POST | `/api/v1/quality/gauges/{gauge_id}/calibrations` | `add_calibration` |  | require_app_access(app_name=quality); login; require_feature_action(module=quality, tab=masters, feature=calibration, action=create) | QualityGaugeCalibrationPayload | QualityGaugeResponse |
| GET | `/api/v1/quality/inspection-calls` | `list_calls` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/inspection-calls` | `create_call` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_calls, action=create) | QualityInspectionCallCreate | QualityInspectionCallResponse |
| GET | `/api/v1/quality/inspection-calls/contracts` | `list_contracts` |  | require_app_access(app_name=quality); login |  |  |
| PUT | `/api/v1/quality/inspection-calls/contracts/{project_id}` | `set_contract_requirement` | Flag + agency on the contract. Only a Quality head (inspection calls | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_calls, action=approve) | QualityContractRequirementPayload |  |
| POST | `/api/v1/quality/inspection-calls/dispatch-check` | `dispatch_check` | Can this quantity be dispatched? Same check the Store dispatch issue | require_app_access(app_name=quality); login | QualityDispatchCheckPayload |  |
| GET | `/api/v1/quality/inspection-calls/meta` | `meta` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/inspection-calls/order-project-requirement` | `order_project_requirement` | What the Sales Order of a project says about inspection - shown | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/inspection-calls/{call_id}` | `get_call` |  | require_app_access(app_name=quality); login |  | QualityInspectionCallResponse |
| POST | `/api/v1/quality/inspection-calls/{call_id}/cancel` | `cancel_call` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_calls, action=edit) | QualityInspectionCallCancelPayload | QualityInspectionCallResponse |
| GET | `/api/v1/quality/inspection-calls/{call_id}/certificate` | `download_certificate` |  | require_app_access(app_name=quality); login |  |  |
| POST | `/api/v1/quality/inspection-calls/{call_id}/certificate` | `upload_certificate` | The agency's certificate / release note (PDF or scan). Can be attached | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_calls, action=edit) | UploadFile | QualityInspectionCallResponse |
| POST | `/api/v1/quality/inspection-calls/{call_id}/result` | `record_result` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_calls, action=edit) | QualityInspectionCallResultPayload | QualityInspectionCallResponse |
| POST | `/api/v1/quality/inspection-calls/{call_id}/schedule` | `schedule_call` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_calls, action=edit) | QualityInspectionCallSchedulePayload | QualityInspectionCallResponse |
| GET | `/api/v1/quality/inspection-lots` | `list_lots` |  | login; require_app_access(app_name=quality) |  | list |
| POST | `/api/v1/quality/inspection-lots` | `create_manual_lot` |  | login; require_tab_action(module=quality, subtab=inspection_lots, action=create) | QualityInspectionLotCreate | QualityInspectionLotResponse |
| GET | `/api/v1/quality/inspection-lots/meta` | `lots_meta` |  | login; require_app_access(app_name=quality) |  |  |
| GET | `/api/v1/quality/inspection-lots/{lot_id}` | `get_lot` |  | login; require_app_access(app_name=quality) |  | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/assign` | `assign_lot` |  | login; require_feature_action(module=quality, tab=inspection_lots, feature=assign, action=edit) | QualityLotAssignPayload | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/cancel` | `cancel_lot` |  | login; require_tab_action(module=quality, subtab=inspection_lots, action=edit) | QualityLotCancelPayload | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/close` | `close_lot` |  | login; require_tab_action(module=quality, subtab=inspection_lots, action=edit) |  | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/decision` | `usage_decision` |  | login; require_app_access(app_name=quality) | QualityLotDecisionPayload | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/photos` | `upload_photos` |  | login; require_feature_action(module=quality, tab=inspection_lots, feature=photos, action=create) | Union, list | QualityInspectionLotResponse |
| DELETE | `/api/v1/quality/inspection-lots/{lot_id}/photos/{photo_id}` | `delete_photo` |  | login; require_feature_action(module=quality, tab=inspection_lots, feature=photos, action=delete) |  | QualityInspectionLotResponse |
| GET | `/api/v1/quality/inspection-lots/{lot_id}/photos/{photo_id}` | `get_photo` |  | login; require_app_access(app_name=quality) |  |  |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/refresh-plan` | `refresh_plan` |  | login; require_app_access(app_name=quality) |  | QualityInspectionLotResponse |
| GET | `/api/v1/quality/inspection-lots/{lot_id}/report.xlsx` | `lot_report_xlsx` | Inspection report of the lot in the ISO format F/STR/01 (Excel). Needs Print on Quality ›… | login; require_app_access(app_name=quality) |  |  |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/results` | `record_results` |  | login; require_app_access(app_name=quality) | QualityLotRecordResultsPayload | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/sampling` | `set_sampling` |  | login; require_app_access(app_name=quality) | QualityLotSeverityPayload | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/start` | `start_lot` |  | login; require_app_access(app_name=quality) |  | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/submit-results` | `submit_results` |  | login; require_app_access(app_name=quality) |  | QualityInspectionLotResponse |
| POST | `/api/v1/quality/inspection-lots/{lot_id}/test-certificate` | `set_certificate` |  | login; require_app_access(app_name=quality) | QualityLotCertificatePayload | QualityInspectionLotResponse |
| GET | `/api/v1/quality/inspection-plans` | `list_inspection_plans` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/inspection-plans` | `create_inspection_plan` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_plans, action=create) | QualityInspectionPlanCreate | QualityInspectionPlanResponse |
| GET | `/api/v1/quality/inspection-plans/meta` | `plans_meta` |  | require_app_access(app_name=quality); login |  |  |
| DELETE | `/api/v1/quality/inspection-plans/{plan_id}` | `delete_inspection_plan` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_plans, action=delete) |  |  |
| GET | `/api/v1/quality/inspection-plans/{plan_id}` | `get_inspection_plan` |  | require_app_access(app_name=quality); login |  | QualityInspectionPlanResponse |
| PATCH | `/api/v1/quality/inspection-plans/{plan_id}` | `update_inspection_plan` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_plans, action=edit) | QualityInspectionPlanUpdate | QualityInspectionPlanResponse |
| POST | `/api/v1/quality/inspection-plans/{plan_id}/approve` | `approve_inspection_plan` | One-click approval by a plan approver: submits a draft and approves | require_app_access(app_name=quality); login |  | QualityInspectionPlanResponse |
| POST | `/api/v1/quality/inspection-plans/{plan_id}/new-revision` | `revise_inspection_plan` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_plans, action=create) |  | QualityInspectionPlanResponse |
| POST | `/api/v1/quality/inspection-plans/{plan_id}/obsolete` | `obsolete_inspection_plan` |  | require_app_access(app_name=quality); login |  | QualityInspectionPlanResponse |
| POST | `/api/v1/quality/inspection-plans/{plan_id}/submit` | `submit_inspection_plan` | Draft → waiting for approval (Organization › Approval Workflows › | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=inspection_plans, action=submit) |  | QualityInspectionPlanResponse |
| GET | `/api/v1/quality/inspections` | `list_inspections` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/inspections` | `create_inspection` |  | require_app_access(app_name=quality); login | QualityInspectionCreate | QualityInspectionResponse |
| DELETE | `/api/v1/quality/inspections/{inspection_id}` | `delete_inspection` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/inspections/{inspection_id}` | `get_inspection` |  | require_app_access(app_name=quality); login |  | QualityInspectionResponse |
| PATCH | `/api/v1/quality/inspections/{inspection_id}` | `update_inspection` |  | require_app_access(app_name=quality); login | QualityInspectionUpdate | QualityInspectionResponse |
| GET | `/api/v1/quality/masters/characteristics` | `list_characteristics` |  | require_app_access(app_name=quality); login; _require_any_view(tabs=masters\|inspection_plans\|settings) |  | list |
| POST | `/api/v1/quality/masters/characteristics` | `create_characteristic` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=masters, action=create) | QualityCharacteristicCreate | QualityCharacteristicResponse |
| PATCH | `/api/v1/quality/masters/characteristics/{char_id}` | `update_characteristic` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=masters, action=edit) | QualityCharacteristicUpdate | QualityCharacteristicResponse |
| GET | `/api/v1/quality/masters/defect-codes` | `list_defect_codes` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/masters/defect-codes` | `create_defect_code` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=masters, action=create) | QualityDefectCodeCreate | QualityDefectCodeResponse |
| PATCH | `/api/v1/quality/masters/defect-codes/{row_id}` | `update_defect_code` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=masters, action=edit) | QualityDefectCodeUpdate | QualityDefectCodeResponse |
| GET | `/api/v1/quality/masters/disposition-codes` | `list_disposition_codes` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/masters/disposition-codes` | `create_disposition_code` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=masters, action=create) | QualityDispositionCodeCreate | QualityDispositionCodeResponse |
| PATCH | `/api/v1/quality/masters/disposition-codes/{row_id}` | `update_disposition_code` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=masters, action=edit) | QualityDispositionCodeUpdate | QualityDispositionCodeResponse |
| GET | `/api/v1/quality/masters/items` | `lookup_items` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/masters/locations` | `lookup_locations` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/masters/meta` | `masters_meta` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/masters/sampling/aql-plans` | `list_aql_plans` |  | require_app_access(app_name=quality); login |  | list |
| GET | `/api/v1/quality/masters/sampling/calculate` | `calculate_sample` |  | require_app_access(app_name=quality); login |  | QualitySamplingCalcResponse |
| GET | `/api/v1/quality/masters/sampling/code-letters` | `list_code_letters` |  | require_app_access(app_name=quality); login |  | list |
| GET | `/api/v1/quality/masters/users` | `lookup_users` | Every active user — CAPA teams and action owners come from any | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/masters/values` | `list_master_values` |  | require_app_access(app_name=quality); login; _require_any_view(tabs=settings\|masters\|ncr) |  | list |
| POST | `/api/v1/quality/masters/values` | `create_master_value` |  | require_app_access(app_name=quality); login | QualityMasterValueCreate | QualityMasterValueResponse |
| PATCH | `/api/v1/quality/masters/values/{row_id}` | `update_master_value` |  | require_app_access(app_name=quality); login | QualityMasterValueUpdate | QualityMasterValueResponse |
| GET | `/api/v1/quality/ncr` | `list_ncrs` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/ncr` | `create_ncr` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=ncr, action=create) | QualityNcrCreate | QualityNcrResponse |
| GET | `/api/v1/quality/ncr/meta` | `ncr_meta` |  | require_app_access(app_name=quality); login |  |  |
| DELETE | `/api/v1/quality/ncr/{ncr_id}` | `delete_ncr` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/ncr/{ncr_id}` | `get_ncr` |  | require_app_access(app_name=quality); login |  | QualityNcrResponse |
| PATCH | `/api/v1/quality/ncr/{ncr_id}` | `update_ncr` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=ncr, action=edit) | QualityNcrUpdate | QualityNcrResponse |
| POST | `/api/v1/quality/ncr/{ncr_id}/action` | `action` |  | require_app_access(app_name=quality); login | QualityNcrActionPayload | QualityNcrResponse |
| POST | `/api/v1/quality/ncr/{ncr_id}/approve-disposition` | `approve` |  | require_app_access(app_name=quality); login | QualityNcrApprovePayload | QualityNcrResponse |
| POST | `/api/v1/quality/ncr/{ncr_id}/cancel` | `cancel` |  | require_app_access(app_name=quality); login | QualityNcrCancelPayload | QualityNcrResponse |
| POST | `/api/v1/quality/ncr/{ncr_id}/close` | `close` |  | require_app_access(app_name=quality); login | QualityNcrClosePayload | QualityNcrResponse |
| POST | `/api/v1/quality/ncr/{ncr_id}/propose-disposition` | `propose` |  | require_app_access(app_name=quality); login | QualityNcrProposePayload | QualityNcrResponse |
| POST | `/api/v1/quality/ncr/{ncr_id}/verify` | `verify` |  | require_app_access(app_name=quality); login | QualityNcrVerifyPayload | QualityNcrResponse |
| GET | `/api/v1/quality/records/capa/{capa_id}/8d-report.pdf` | `eight_d_pdf` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/records/lots/{lot_id}/inspection-report.pdf` | `inspection_report_pdf` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/records/lots/{lot_id}/test-certificate.pdf` | `test_certificate_pdf` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/records/ncr/{ncr_id}/deviation-approval.pdf` | `deviation_pdf` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/settings` | `get_settings` |  | require_app_access(app_name=quality); login |  |  |
| PUT | `/api/v1/quality/settings` | `update_settings` |  | require_app_access(app_name=quality); login | QualitySettingsUpdatePayload |  |
| GET | `/api/v1/quality/settings/roles` | `list_roles` |  | require_app_access(app_name=quality); login |  |  |
| POST | `/api/v1/quality/settings/roles/assign` | `assign_role` |  | require_app_access(app_name=quality); login | QualityRoleAssignPayload |  |
| GET | `/api/v1/quality/standards` | `list_quality_standards` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/standards` | `create_quality_standard` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=standards, action=create) | QualityStandardCreate | QualityStandardResponse |
| DELETE | `/api/v1/quality/standards/{standard_id}` | `delete_quality_standard` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/standards/{standard_id}` | `get_quality_standard` |  | require_app_access(app_name=quality); login |  | QualityStandardResponse |
| PATCH | `/api/v1/quality/standards/{standard_id}` | `update_quality_standard` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=standards, action=edit) | QualityStandardUpdate | QualityStandardResponse |
| GET | `/api/v1/quality/supplier-quality/audits` | `list_audits` |  | require_app_access(app_name=quality); login; require_feature_action(module=quality, tab=supplier_quality, feature=audits, action=view) |  | list |
| POST | `/api/v1/quality/supplier-quality/audits` | `schedule_audit` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=create); require_feature_action(modul… | QualityVendorAuditCreate | QualityVendorAuditResponse |
| POST | `/api/v1/quality/supplier-quality/audits/{audit_id}/complete` | `complete_audit` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=edit); require_feature_action(module=… | QualityVendorAuditCompletePayload | QualityVendorAuditResponse |
| GET | `/api/v1/quality/supplier-quality/avl` | `list_avl` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/supplier-quality/avl` | `create_avl` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=create) | QualityApprovedVendorCreate | QualityApprovedVendorResponse |
| GET | `/api/v1/quality/supplier-quality/avl/{avl_id}` | `get_avl` |  | require_app_access(app_name=quality); login |  | QualityApprovedVendorResponse |
| POST | `/api/v1/quality/supplier-quality/avl/{avl_id}/approve` | `approve` | Trial → Approved: a Quality head's one-click decision, recorded in | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=edit) | QualityApprovedVendorReasonPayload | QualityApprovedVendorResponse |
| POST | `/api/v1/quality/supplier-quality/avl/{avl_id}/decision` | `partner_decision` |  | require_app_access(app_name=quality); login | QualityApprovedVendorDecisionPayload | QualityApprovedVendorResponse |
| POST | `/api/v1/quality/supplier-quality/avl/{avl_id}/release-watch` | `release_watch` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=edit) | QualityApprovedVendorReasonPayload | QualityApprovedVendorResponse |
| POST | `/api/v1/quality/supplier-quality/avl/{avl_id}/request-block` | `request_block` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=edit) | QualityApprovedVendorReasonPayload | QualityApprovedVendorResponse |
| POST | `/api/v1/quality/supplier-quality/avl/{avl_id}/request-unblock` | `request_unblock` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=edit) | QualityApprovedVendorReasonPayload | QualityApprovedVendorResponse |
| POST | `/api/v1/quality/supplier-quality/avl/{avl_id}/watch` | `watch` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=edit) | QualityApprovedVendorReasonPayload | QualityApprovedVendorResponse |
| GET | `/api/v1/quality/supplier-quality/meta` | `meta` |  | require_app_access(app_name=quality); login |  |  |
| GET | `/api/v1/quality/supplier-quality/ratings` | `list_ratings` |  | require_app_access(app_name=quality); login |  | list |
| POST | `/api/v1/quality/supplier-quality/ratings/run` | `run_ratings` |  | require_app_access(app_name=quality); login; require_tab_action(module=quality, subtab=supplier_quality, action=edit) | QualityRatingRunPayload | list |
| GET | `/api/v1/quality/supplier-quality/vendors` | `vendor_summary` | One row per vendor: items on the AVL by status, latest score, open vendor CAPA. | require_app_access(app_name=quality); login |  |  |
