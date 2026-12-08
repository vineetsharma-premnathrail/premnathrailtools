# API reference: hydraulic

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


77 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/hydraulic/boms` | `list_boms` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=bom) |  | list |
| POST | `/api/v1/hydraulic/boms` | `create_bom` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=bom, action=create) | HydBomCreate | HydBomResponse |
| DELETE | `/api/v1/hydraulic/boms/{bom_id}` | `delete_bom` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=bom, action=delete) |  |  |
| GET | `/api/v1/hydraulic/boms/{bom_id}` | `get_bom` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=bom) |  | HydBomResponse |
| PATCH | `/api/v1/hydraulic/boms/{bom_id}` | `update_bom` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=bom, action=edit) | HydBomUpdate | HydBomResponse |
| GET | `/api/v1/hydraulic/boms/{bom_id}/export` | `export_bom_csv` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=bom, action=export) |  |  |
| POST | `/api/v1/hydraulic/boms/{bom_id}/release` | `release_bom` | An approver releasing a BOM: approves its pending release request, or | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=bom, action=approve) |  | HydBomResponse |
| POST | `/api/v1/hydraulic/boms/{bom_id}/revise` | `revise_bom` | Copies a released BOM into its next revision as a new draft. | require_app_access(app_name=hydraulic); login; require_feature_action(module=hydraulic, tab=bom, feature=revise, action=create) |  | HydBomResponse |
| POST | `/api/v1/hydraulic/boms/{bom_id}/submit` | `submit_bom` | Sends a draft BOM for release approval through the central approval | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=bom, action=submit) |  | HydBomResponse |
| GET | `/api/v1/hydraulic/calculations` | `list_calculations` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=calculations) |  | list |
| POST | `/api/v1/hydraulic/calculations` | `save_calculation` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=calculations, action=create) | HydCalculationCreate | HydCalculationResponse |
| POST | `/api/v1/hydraulic/calculations/compute` | `compute` | Runs a calculation without saving it (live calculator). | require_app_access(app_name=hydraulic); login | HydCalculationComputePayload | HydCalculationComputeResponse |
| GET | `/api/v1/hydraulic/calculations/types` | `list_calc_types` | Every calculation with its input fields, units and defaults — the | require_app_access(app_name=hydraulic); login |  |  |
| DELETE | `/api/v1/hydraulic/calculations/{calc_id}` | `delete_calculation` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=calculations, action=delete) |  |  |
| GET | `/api/v1/hydraulic/calculations/{calc_id}` | `get_calculation` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=calculations) |  | HydCalculationResponse |
| PATCH | `/api/v1/hydraulic/calculations/{calc_id}` | `update_calculation` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=calculations, action=edit) | HydCalculationUpdate | HydCalculationResponse |
| GET | `/api/v1/hydraulic/circuits` | `list_circuits` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=circuits) |  | list |
| POST | `/api/v1/hydraulic/circuits` | `create_circuit` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=circuits, action=create) | HydCircuitCreate | HydCircuitResponse |
| DELETE | `/api/v1/hydraulic/circuits/{circuit_id}` | `delete_circuit` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=circuits, action=delete) |  |  |
| GET | `/api/v1/hydraulic/circuits/{circuit_id}` | `get_circuit` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=circuits) |  | HydCircuitResponse |
| PATCH | `/api/v1/hydraulic/circuits/{circuit_id}` | `update_circuit` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=circuits, action=edit) | HydCircuitUpdate | HydCircuitResponse |
| POST | `/api/v1/hydraulic/circuits/{circuit_id}/approve` | `approve_circuit` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=circuits, action=approve) | HydCircuitReviewPayload | HydCircuitResponse |
| POST | `/api/v1/hydraulic/circuits/{circuit_id}/return` | `return_circuit` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=circuits, action=approve) | HydCircuitReviewPayload | HydCircuitResponse |
| POST | `/api/v1/hydraulic/circuits/{circuit_id}/revise` | `revise_circuit` | Raises the next revision of an approved circuit as a new draft. The | require_app_access(app_name=hydraulic); login; require_feature_action(module=hydraulic, tab=circuits, feature=revisions, action=create) | HydCircuitRevisePayload | HydCircuitResponse |
| POST | `/api/v1/hydraulic/circuits/{circuit_id}/submit` | `submit_circuit` |  | require_app_access(app_name=hydraulic); login; require_feature_action(module=hydraulic, tab=circuits, feature=submit_review, action=submit) |  | HydCircuitResponse |
| GET | `/api/v1/hydraulic/components` | `list_components` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=components) |  | list |
| POST | `/api/v1/hydraulic/components` | `create_component` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=components, action=create) | HydComponentCreate | HydComponentResponse |
| DELETE | `/api/v1/hydraulic/components/{component_id}` | `delete_component` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=components, action=delete) |  |  |
| GET | `/api/v1/hydraulic/components/{component_id}` | `get_component` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=components) |  | HydComponentResponse |
| PATCH | `/api/v1/hydraulic/components/{component_id}` | `update_component` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=components, action=edit) | HydComponentUpdate | HydComponentResponse |
| GET | `/api/v1/hydraulic/dashboard` | `get_dashboard` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=dashboard) |  | HydDashboardResponse |
| GET | `/api/v1/hydraulic/documents` | `list_documents` |  | require_app_access(app_name=hydraulic); login |  | list |
| POST | `/api/v1/hydraulic/documents` | `upload_documents` |  | require_app_access(app_name=hydraulic); login | Union, int, list, str | list |
| DELETE | `/api/v1/hydraulic/documents/{document_id}` | `delete_document` |  | require_app_access(app_name=hydraulic); login |  |  |
| GET | `/api/v1/hydraulic/documents/{document_id}/content` | `get_document_content` |  | require_app_access(app_name=hydraulic); login |  |  |
| GET | `/api/v1/hydraulic/lookups/branches` | `lookup_branches` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/circuits` | `lookup_circuits` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/components` | `lookup_components` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/maintenance-plans` | `lookup_plans` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/projects` | `lookup_projects` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/spare-parts` | `lookup_spares` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/store-items` | `lookup_store_items` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/store-locations` | `lookup_store_locations` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/systems` | `lookup_systems` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/lookups/users` | `lookup_users` |  | require_app_access(app_name=hydraulic); login |  | list |
| GET | `/api/v1/hydraulic/maintenance-plans` | `list_plans` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=systems) |  | list |
| POST | `/api/v1/hydraulic/maintenance-plans` | `create_plan` | Retired (plan rule R5) — maintenance plans are no longer raised here. | require_app_access(app_name=hydraulic); login |  |  |
| DELETE | `/api/v1/hydraulic/maintenance-plans/{plan_id}` | `delete_plan` | Retired (plan rule R5) — existing plans are read-only history, kept for the export. | require_app_access(app_name=hydraulic); login |  |  |
| GET | `/api/v1/hydraulic/maintenance-plans/{plan_id}` | `get_plan` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=systems) |  | HydMaintenancePlanResponse |
| PATCH | `/api/v1/hydraulic/maintenance-plans/{plan_id}` | `update_plan` | Retired (plan rule R5) — existing plans are read-only. | require_app_access(app_name=hydraulic); login |  |  |
| GET | `/api/v1/hydraulic/service-records` | `list_service_records` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=systems) |  | list |
| POST | `/api/v1/hydraulic/service-records` | `create_service_record` | Retired (plan rule R5): service records are read-only. Use Service & Commissioning instea… | require_app_access(app_name=hydraulic); login |  |  |
| DELETE | `/api/v1/hydraulic/service-records/{record_id}` | `delete_service_record` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=systems, action=delete) |  |  |
| GET | `/api/v1/hydraulic/service-records/{record_id}` | `get_service_record` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=systems) |  | HydServiceRecordResponse |
| PATCH | `/api/v1/hydraulic/service-records/{record_id}` | `update_service_record` | Retired (plan rule R5): service records are read-only. Use Service & Commissioning instea… | require_app_access(app_name=hydraulic); login |  |  |
| POST | `/api/v1/hydraulic/service-records/{record_id}/cancel` | `cancel_service_record` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=systems, action=edit) | HydServiceRecordCancelPayload | HydServiceRecordResponse |
| POST | `/api/v1/hydraulic/service-records/{record_id}/complete` | `complete_service_record` | Retired (plan rule R5). Completion used to issue spares from Store | require_app_access(app_name=hydraulic); login |  |  |
| POST | `/api/v1/hydraulic/service-records/{record_id}/start` | `start_service_record` | Retired (plan rule R5): service records are read-only. Use Service & Commissioning instea… | require_app_access(app_name=hydraulic); login |  |  |
| GET | `/api/v1/hydraulic/spare-parts` | `list_spares` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=systems) |  | list |
| POST | `/api/v1/hydraulic/spare-parts` | `create_spare` | Retired (plan rule R5): spares come from the Engineering BOM recommended-spares list. | require_app_access(app_name=hydraulic); login |  |  |
| DELETE | `/api/v1/hydraulic/spare-parts/{spare_id}` | `delete_spare` | Retired (plan rule R5) — existing spares are read-only history, kept for the export. | require_app_access(app_name=hydraulic); login |  |  |
| GET | `/api/v1/hydraulic/spare-parts/{spare_id}` | `get_spare` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=systems) |  | HydSparePartResponse |
| PATCH | `/api/v1/hydraulic/spare-parts/{spare_id}` | `update_spare` | Retired (plan rule R5): spares come from the Engineering BOM recommended-spares list. | require_app_access(app_name=hydraulic); login |  |  |
| GET | `/api/v1/hydraulic/systems` | `list_systems` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=systems) |  | list |
| POST | `/api/v1/hydraulic/systems` | `create_system` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=systems, action=create) | HydSystemCreate | HydSystemResponse |
| DELETE | `/api/v1/hydraulic/systems/{system_id}` | `delete_system` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=systems, action=delete) |  |  |
| GET | `/api/v1/hydraulic/systems/{system_id}` | `get_system` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=systems) |  | HydSystemResponse |
| PATCH | `/api/v1/hydraulic/systems/{system_id}` | `update_system` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=systems, action=edit) | HydSystemUpdate | HydSystemResponse |
| GET | `/api/v1/hydraulic/tests` | `list_tests` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=testing) |  | list |
| POST | `/api/v1/hydraulic/tests` | `create_test` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=testing, action=create) | HydTestCreate | HydTestResponse |
| DELETE | `/api/v1/hydraulic/tests/{test_id}` | `delete_test` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=testing, action=delete) |  |  |
| GET | `/api/v1/hydraulic/tests/{test_id}` | `get_test` |  | require_app_access(app_name=hydraulic); login; require_tab_access(module=hydraulic, subtab=testing) |  | HydTestResponse |
| PATCH | `/api/v1/hydraulic/tests/{test_id}` | `update_test` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=testing, action=edit) | HydTestUpdate | HydTestResponse |
| POST | `/api/v1/hydraulic/tests/{test_id}/complete` | `complete_test` | An approver completing a test: approves its pending sign-off, or — | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=testing, action=approve) | HydTestCompletePayload | HydTestResponse |
| POST | `/api/v1/hydraulic/tests/{test_id}/retest` | `retest` | Copies a completed test's setup and reading limits into a new planned test. | require_app_access(app_name=hydraulic); login; require_feature_action(module=hydraulic, tab=testing, feature=retest, action=create) |  | HydTestResponse |
| POST | `/api/v1/hydraulic/tests/{test_id}/start` | `start_test` |  | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=testing, action=edit) |  | HydTestResponse |
| POST | `/api/v1/hydraulic/tests/{test_id}/submit` | `submit_test_result` | The tester proposes the result; a holder of Testing › Approve signs it | require_app_access(app_name=hydraulic); login; require_tab_action(module=hydraulic, subtab=testing, action=submit) | HydTestCompletePayload | HydTestResponse |
