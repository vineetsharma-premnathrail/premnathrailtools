# API reference: electrical

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


70 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/electrical/dashboard` | `get_dashboard` |  | require_app_access(app_name=electrical); login; require_tab_access(module=electrical, subtab=dashboard) |  | ElectricalDashboardResponse |
| DELETE | `/api/v1/electrical/documents/{document_id}` | `delete_document` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=documents, action=delete) |  |  |
| GET | `/api/v1/electrical/documents/{document_id}/content` | `get_document_content` | Raw bytes for in-app viewing via the app-only Graph token — never the | require_app_access(app_name=electrical); login |  |  |
| GET | `/api/v1/electrical/drawings` | `list_drawings` |  | require_app_access(app_name=electrical); login; require_tab_access(module=electrical, subtab=drawings) |  | list |
| DELETE | `/api/v1/electrical/drawings/{drawing_id}` | `delete_drawing` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=drawings, action=delete) |  |  |
| GET | `/api/v1/electrical/drawings/{drawing_id}` | `get_drawing` |  | require_app_access(app_name=electrical); login |  | ElectricalDrawingResponse |
| PATCH | `/api/v1/electrical/drawings/{drawing_id}` | `update_drawing` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=drawings, action=edit) | ElectricalDrawingUpdate | ElectricalDrawingResponse |
| POST | `/api/v1/electrical/drawings/{drawing_id}/revisions` | `create_revision` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=drawings, action=create) | Union, str | ElectricalDrawingResponse |
| GET | `/api/v1/electrical/issues` | `list_issues` |  | require_app_access(app_name=electrical); login; require_tab_access(module=electrical, subtab=troubleshooting) |  | list |
| DELETE | `/api/v1/electrical/issues/{issue_id}` | `delete_issue` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=issues, action=delete) |  |  |
| PATCH | `/api/v1/electrical/issues/{issue_id}` | `update_issue` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=issues, action=edit) | ElectricalIssueUpdate | ElectricalIssueResponse |
| POST | `/api/v1/electrical/issues/{issue_id}/close` | `close_issue` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=issues, action=edit) |  | ElectricalIssueResponse |
| POST | `/api/v1/electrical/issues/{issue_id}/reopen` | `reopen_issue` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=issues, action=edit) |  | ElectricalIssueResponse |
| POST | `/api/v1/electrical/issues/{issue_id}/resolve` | `resolve_issue` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=issues, action=edit) | ElectricalIssueResolvePayload | ElectricalIssueResponse |
| GET | `/api/v1/electrical/jobs` | `list_jobs` |  | require_app_access(app_name=electrical); login; require_tab_access(module=electrical, subtab=jobs) |  | list |
| POST | `/api/v1/electrical/jobs` | `create_job` |  | require_app_access(app_name=electrical); login; require_tab_action(module=electrical, subtab=jobs, action=create) | ElectricalJobCreate | ElectricalJobDetail |
| DELETE | `/api/v1/electrical/jobs/{job_id}` | `delete_job` |  | require_app_access(app_name=electrical); login; require_tab_action(module=electrical, subtab=jobs, action=delete) |  |  |
| GET | `/api/v1/electrical/jobs/{job_id}` | `get_job` |  | require_app_access(app_name=electrical); login |  | ElectricalJobDetail |
| PATCH | `/api/v1/electrical/jobs/{job_id}` | `update_job` |  | require_app_access(app_name=electrical); login; require_tab_action(module=electrical, subtab=jobs, action=edit) | ElectricalJobUpdate | ElectricalJobDetail |
| GET | `/api/v1/electrical/jobs/{job_id}/bom` | `list_bom` |  | require_app_access(app_name=electrical); login |  | list |
| POST | `/api/v1/electrical/jobs/{job_id}/bom` | `create_bom_item` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=bom, action=create) | ElectricalBomItemCreate | ElectricalBomItemResponse |
| DELETE | `/api/v1/electrical/jobs/{job_id}/bom/{item_id}` | `delete_bom_item` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=bom, action=delete) |  |  |
| PATCH | `/api/v1/electrical/jobs/{job_id}/bom/{item_id}` | `update_bom_item` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=bom, action=edit) | ElectricalBomItemUpdate | ElectricalBomItemResponse |
| POST | `/api/v1/electrical/jobs/{job_id}/bom/{item_id}/link-pr` | `link_purchase_requisition` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=bom, action=edit) | ElectricalBomItemLinkPrPayload | ElectricalBomItemResponse |
| POST | `/api/v1/electrical/jobs/{job_id}/bom/{item_id}/submit` | `submit_bom_selection` | Sends a line's component selection (make + part number) for approval | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=bom, action=submit) |  | ElectricalBomItemResponse |
| POST | `/api/v1/electrical/jobs/{job_id}/bom/{item_id}/unlink-pr` | `unlink_purchase_requisition` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=bom, action=edit) |  | ElectricalBomItemResponse |
| GET | `/api/v1/electrical/jobs/{job_id}/cables` | `list_cables` |  | require_app_access(app_name=electrical); login |  | list |
| POST | `/api/v1/electrical/jobs/{job_id}/cables` | `create_cable` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=cables, action=create) | ElectricalCableCreate | ElectricalCableResponse |
| POST | `/api/v1/electrical/jobs/{job_id}/cables/bulk-status` | `bulk_update_status` | Moves several cables to one installation status at once — how the | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=cables, action=edit) | ElectricalCableBulkStatusPayload | list |
| DELETE | `/api/v1/electrical/jobs/{job_id}/cables/{cable_id}` | `delete_cable` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=cables, action=delete) |  |  |
| PATCH | `/api/v1/electrical/jobs/{job_id}/cables/{cable_id}` | `update_cable` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=cables, action=edit) | ElectricalCableUpdate | ElectricalCableResponse |
| POST | `/api/v1/electrical/jobs/{job_id}/cancel` | `cancel_job` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=job_status, action=cancel) | ElectricalJobReasonPayload | ElectricalJobDetail |
| POST | `/api/v1/electrical/jobs/{job_id}/close` | `close_job` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=job_status, action=edit) |  | ElectricalJobDetail |
| GET | `/api/v1/electrical/jobs/{job_id}/documents` | `list_documents` |  | require_app_access(app_name=electrical); login |  | list |
| POST | `/api/v1/electrical/jobs/{job_id}/documents` | `upload_documents` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=documents, action=create) | Union, list, str | list |
| GET | `/api/v1/electrical/jobs/{job_id}/drawings` | `list_job_drawings` |  | require_app_access(app_name=electrical); login |  | list |
| POST | `/api/v1/electrical/jobs/{job_id}/drawings` | `create_drawing` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=drawings, action=create) | Union, bool, str | ElectricalDrawingResponse |
| POST | `/api/v1/electrical/jobs/{job_id}/hold` | `hold_job` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=job_status, action=edit) | ElectricalJobReasonPayload | ElectricalJobDetail |
| GET | `/api/v1/electrical/jobs/{job_id}/issues` | `list_job_issues` |  | require_app_access(app_name=electrical); login |  | list |
| POST | `/api/v1/electrical/jobs/{job_id}/issues` | `create_issue` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=issues, action=create) | ElectricalIssueCreate | ElectricalIssueResponse |
| GET | `/api/v1/electrical/jobs/{job_id}/panels` | `list_panels` |  | require_app_access(app_name=electrical); login |  | list |
| POST | `/api/v1/electrical/jobs/{job_id}/panels` | `create_panel` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=panels, action=create) | ElectricalPanelCreate | ElectricalPanelResponse |
| DELETE | `/api/v1/electrical/jobs/{job_id}/panels/{panel_id}` | `delete_panel` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=panels, action=delete) |  |  |
| PATCH | `/api/v1/electrical/jobs/{job_id}/panels/{panel_id}` | `update_panel` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=panels, action=edit) | ElectricalPanelUpdate | ElectricalPanelResponse |
| POST | `/api/v1/electrical/jobs/{job_id}/request-inspection` | `request_inspection` | Raises a final inspection in Quality for the RRV's electrical system — | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=handover, action=submit) |  | ElectricalJobDetail |
| POST | `/api/v1/electrical/jobs/{job_id}/resume` | `resume_job` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=job_status, action=edit) |  | ElectricalJobDetail |
| PATCH | `/api/v1/electrical/jobs/{job_id}/stages/{stage_key}` | `update_stage` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=stages, action=edit) | ElectricalJobStageUpdate | ElectricalJobDetail |
| POST | `/api/v1/electrical/jobs/{job_id}/stages/{stage_key}/complete` | `complete_stage` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=stages, action=edit) | ElectricalStageActionPayload | ElectricalJobDetail |
| POST | `/api/v1/electrical/jobs/{job_id}/stages/{stage_key}/not-applicable` | `mark_stage_not_applicable` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=stages, action=edit) | ElectricalJobReasonPayload | ElectricalJobDetail |
| POST | `/api/v1/electrical/jobs/{job_id}/stages/{stage_key}/reopen` | `reopen_stage` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=stages, action=edit) |  | ElectricalJobDetail |
| POST | `/api/v1/electrical/jobs/{job_id}/stages/{stage_key}/start` | `start_stage` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=stages, action=edit) |  | ElectricalJobDetail |
| GET | `/api/v1/electrical/jobs/{job_id}/tests` | `list_job_tests` |  | require_app_access(app_name=electrical); login |  | list |
| POST | `/api/v1/electrical/jobs/{job_id}/tests` | `create_test` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=tests, action=create) | ElectricalTestCreate | ElectricalTestResponse |
| GET | `/api/v1/electrical/lookups/approval-target/{entity_type}/{entity_id}` | `approval_target` | Where an approval link (My Approvals, notifications) should open: the | require_app_access(app_name=electrical); login |  |  |
| GET | `/api/v1/electrical/lookups/branches` | `lookup_branches` |  | require_app_access(app_name=electrical); login |  | list |
| GET | `/api/v1/electrical/lookups/items` | `lookup_items` |  | require_app_access(app_name=electrical); login |  | list |
| GET | `/api/v1/electrical/lookups/meta` | `get_meta` |  | require_app_access(app_name=electrical); login |  | ElectricalMetaResponse |
| GET | `/api/v1/electrical/lookups/projects` | `lookup_projects` |  | require_app_access(app_name=electrical); login |  | list |
| GET | `/api/v1/electrical/lookups/purchase-requisitions` | `lookup_purchase_requisitions` | Live PRs to link BOM lines to, newest first — Electrical category first. | require_app_access(app_name=electrical); login |  | list |
| GET | `/api/v1/electrical/lookups/users` | `lookup_users` |  | require_app_access(app_name=electrical); login |  | list |
| GET | `/api/v1/electrical/purchase-requirements` | `list_purchase_requirements` |  | require_app_access(app_name=electrical); login; require_tab_access(module=electrical, subtab=purchase) |  | list |
| DELETE | `/api/v1/electrical/revisions/{revision_id}` | `discard_revision` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=drawings, action=delete) |  | ElectricalDrawingResponse |
| POST | `/api/v1/electrical/revisions/{revision_id}/approve` | `approve_revision` |  | require_app_access(app_name=electrical); login; require_tab_action(module=electrical, subtab=drawings, action=approve) | ElectricalRevisionDecisionPayload | ElectricalDrawingResponse |
| GET | `/api/v1/electrical/revisions/{revision_id}/content` | `get_revision_content` |  | require_app_access(app_name=electrical); login |  |  |
| POST | `/api/v1/electrical/revisions/{revision_id}/file` | `upload_revision_file` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=drawings, action=edit) | UploadFile | ElectricalDrawingResponse |
| POST | `/api/v1/electrical/revisions/{revision_id}/reject` | `reject_revision` |  | require_app_access(app_name=electrical); login; require_tab_action(module=electrical, subtab=drawings, action=approve) | ElectricalRevisionDecisionPayload | ElectricalDrawingResponse |
| POST | `/api/v1/electrical/revisions/{revision_id}/submit` | `submit_revision` |  | require_app_access(app_name=electrical); login; require_feature_action(module=electrical, tab=jobs, feature=drawings, action=submit) |  | ElectricalDrawingResponse |
| GET | `/api/v1/electrical/tests` | `list_tests` |  | require_app_access(app_name=electrical); login; require_tab_access(module=electrical, subtab=testing) |  | list |
| DELETE | `/api/v1/electrical/tests/{test_id}` | `delete_test` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=tests, action=delete) |  |  |
| PATCH | `/api/v1/electrical/tests/{test_id}` | `update_test` |  | require_app_access(app_name=electrical); login; require_job_feature(feature=tests, action=edit) | ElectricalTestUpdate | ElectricalTestResponse |
