# API reference: design

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


139 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/design/boms` | `list_boms` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=boms) |  | list |
| POST | `/api/v1/design/boms` | `create_bom` |  | require_app_access(app_name=design); login | DesignBomCreate | DesignBomDetail |
| POST | `/api/v1/design/boms/import-lines` | `import_bom_lines` | Reads BOM lines from Excel / CSV into the form — nothing is saved; the | require_app_access(app_name=design); login | UploadFile |  |
| GET | `/api/v1/design/boms/import-lines/template` | `bom_lines_template` | Excel template for loading BOM lines into the New BOM / draft revision form. | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/boms/new-item-requests` | `new_item_requests` | Open BOM lines still waiting for an Item Master code. | require_app_access(app_name=design); login |  | list |
| DELETE | `/api/v1/design/boms/revisions/{revision_id}` | `discard_bom_revision` |  | require_app_access(app_name=design); login |  | DesignBomDetail |
| PATCH | `/api/v1/design/boms/revisions/{revision_id}` | `update_bom_revision` |  | require_app_access(app_name=design); login | DesignBomRevisionUpdate | DesignBomDetail |
| POST | `/api/v1/design/boms/revisions/{revision_id}/approve` | `approve_bom_revision` |  | require_app_access(app_name=design); login | DesignBomDecisionPayload | DesignBomDetail |
| POST | `/api/v1/design/boms/revisions/{revision_id}/recall` | `recall_bom_revision` |  | require_app_access(app_name=design); login |  | DesignBomDetail |
| POST | `/api/v1/design/boms/revisions/{revision_id}/review` | `review_bom_revision` |  | require_app_access(app_name=design); login | DesignBomDecisionPayload | DesignBomDetail |
| POST | `/api/v1/design/boms/revisions/{revision_id}/submit` | `submit_bom_revision` |  | require_app_access(app_name=design); login | DesignBomSubmitPayload | DesignBomDetail |
| DELETE | `/api/v1/design/boms/{bom_id}` | `delete_bom` |  | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/boms/{bom_id}` | `get_bom_detail` |  | require_app_access(app_name=design); login |  | DesignBomDetail |
| PATCH | `/api/v1/design/boms/{bom_id}` | `update_bom` |  | require_app_access(app_name=design); login | DesignBomUpdate | DesignBomDetail |
| POST | `/api/v1/design/boms/{bom_id}/comments` | `comment_bom` |  | require_app_access(app_name=design); login | DesignCommentPayload | DesignBomDetail |
| GET | `/api/v1/design/boms/{bom_id}/explosion` | `explode_bom` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/boms/{bom_id}/export` | `export_bom` | Multi-level BOM sheet (CSV, opens in Excel) — the hand-over to Store/Purchase. | require_app_access(app_name=design); login |  |  |
| POST | `/api/v1/design/boms/{bom_id}/obsolete` | `obsolete_bom` |  | require_app_access(app_name=design); login | DesignBomObsoletePayload | DesignBomDetail |
| POST | `/api/v1/design/boms/{bom_id}/reactivate` | `reactivate_bom` |  | require_app_access(app_name=design); login |  | DesignBomDetail |
| POST | `/api/v1/design/boms/{bom_id}/revisions` | `start_bom_revision` | Next revision, starting as a copy of the released lines. | require_app_access(app_name=design); login | DesignBomRevisionCreate | DesignBomDetail |
| GET | `/api/v1/design/change-notices` | `list_change_notices` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=change_notices) |  | list |
| POST | `/api/v1/design/change-notices` | `create_change_notice` |  | require_app_access(app_name=design); login | DesignChangeNoticeCreate | DesignChangeNoticeDetail |
| DELETE | `/api/v1/design/change-notices/{ecn_id}` | `delete_change_notice` |  | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/change-notices/{ecn_id}` | `get_change_notice` |  | require_app_access(app_name=design); login |  | DesignChangeNoticeDetail |
| PATCH | `/api/v1/design/change-notices/{ecn_id}` | `update_change_notice` |  | require_app_access(app_name=design); login | DesignChangeNoticeUpdate | DesignChangeNoticeDetail |
| POST | `/api/v1/design/change-notices/{ecn_id}/acknowledge` | `acknowledge_change_notice` | A department confirms it has acted on the released ECN; the last | require_app_access(app_name=design); login | DesignEcnAcknowledgePayload | DesignChangeNoticeDetail |
| POST | `/api/v1/design/change-notices/{ecn_id}/approve` | `approve_change_notice` |  | require_app_access(app_name=design); login | DesignChangeNoticeDecisionPayload | DesignChangeNoticeDetail |
| POST | `/api/v1/design/change-notices/{ecn_id}/cancel` | `cancel_change_notice` |  | require_app_access(app_name=design); login | DesignChangeNoticeCancelPayload | DesignChangeNoticeDetail |
| POST | `/api/v1/design/change-notices/{ecn_id}/comments` | `comment_change_notice` |  | require_app_access(app_name=design); login | DesignCommentPayload | DesignChangeNoticeDetail |
| PATCH | `/api/v1/design/change-notices/{ecn_id}/effectivity` | `update_effectivity` | Effectivity and stock/WIP disposition — settable until release. | require_app_access(app_name=design); login | DesignEcnEffectivityPayload | DesignChangeNoticeDetail |
| POST | `/api/v1/design/change-notices/{ecn_id}/implement` | `implement_change_notice` |  | require_app_access(app_name=design); login |  | DesignChangeNoticeDetail |
| POST | `/api/v1/design/change-notices/{ecn_id}/reject` | `reject_change_notice` |  | require_app_access(app_name=design); login | DesignChangeNoticeDecisionPayload | DesignChangeNoticeDetail |
| POST | `/api/v1/design/change-notices/{ecn_id}/submit` | `submit_change_notice` |  | require_app_access(app_name=design); login |  | DesignChangeNoticeDetail |
| GET | `/api/v1/design/change-requests` | `list_change_requests` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=change_notices) |  | list |
| POST | `/api/v1/design/change-requests` | `create_change_request` | Anyone with the Design app may raise an ECR (plan: Production, Quality, | require_app_access(app_name=design); login | DesignChangeRequestCreate | DesignChangeRequestDetail |
| GET | `/api/v1/design/change-requests/{ecr_id}` | `get_change_request` |  | require_app_access(app_name=design); login |  | DesignChangeRequestDetail |
| PATCH | `/api/v1/design/change-requests/{ecr_id}` | `update_change_request` |  | require_app_access(app_name=design); login | DesignChangeRequestUpdate | DesignChangeRequestDetail |
| POST | `/api/v1/design/change-requests/{ecr_id}/comments` | `comment` |  | require_app_access(app_name=design); login | DesignCommentPayload | DesignChangeRequestDetail |
| POST | `/api/v1/design/change-requests/{ecr_id}/decide` | `decide` |  | require_app_access(app_name=design); login | DesignEcrDecisionPayload | DesignChangeRequestDetail |
| POST | `/api/v1/design/change-requests/{ecr_id}/ecn` | `create_ecn` | Turns an approved ECR into its ECN — already approved (the board | require_app_access(app_name=design); login | DesignEcrToEcnPayload |  |
| POST | `/api/v1/design/change-requests/{ecr_id}/impact` | `record_impact` |  | require_app_access(app_name=design); login | DesignEcrImpactPayload | DesignChangeRequestDetail |
| POST | `/api/v1/design/change-requests/{ecr_id}/reopen` | `reopen` |  | require_app_access(app_name=design); login |  | DesignChangeRequestDetail |
| POST | `/api/v1/design/change-requests/{ecr_id}/vote` | `vote` |  | require_app_access(app_name=design); login | DesignEcrVotePayload | DesignChangeRequestDetail |
| POST | `/api/v1/design/change-requests/{ecr_id}/withdraw` | `withdraw` |  | require_app_access(app_name=design); login | DesignCommentPayload | DesignChangeRequestDetail |
| GET | `/api/v1/design/dashboard` | `dashboard` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=dashboard) |  | DesignDashboard |
| GET | `/api/v1/design/documents` | `list_documents` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=documents) |  | list |
| POST | `/api/v1/design/documents` | `create_document` |  | require_app_access(app_name=design); login | DesignDocumentCreate | DesignDocumentDetail |
| DELETE | `/api/v1/design/documents/{document_id}` | `delete_document` |  | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/documents/{document_id}` | `get_document_detail` |  | require_app_access(app_name=design); login |  | DesignDocumentDetail |
| PATCH | `/api/v1/design/documents/{document_id}` | `update_document` |  | require_app_access(app_name=design); login | DesignDocumentUpdate | DesignDocumentDetail |
| POST | `/api/v1/design/documents/{document_id}/comments` | `add_comment` |  | require_app_access(app_name=design); login | DesignCommentPayload | DesignDocumentDetail |
| POST | `/api/v1/design/documents/{document_id}/obsolete` | `obsolete_document` |  | require_app_access(app_name=design); login | DesignDocumentObsoletePayload | DesignDocumentDetail |
| POST | `/api/v1/design/documents/{document_id}/reactivate` | `reactivate_document` |  | require_app_access(app_name=design); login |  | DesignDocumentDetail |
| POST | `/api/v1/design/documents/{document_id}/revisions` | `start_revision` |  | require_app_access(app_name=design); login | DesignRevisionCreate | DesignDocumentDetail |
| GET | `/api/v1/design/library/approved-makes` | `list_makes` |  | require_app_access(app_name=design); login |  | list |
| POST | `/api/v1/design/library/approved-makes` | `create_make` |  | require_app_access(app_name=design); login | DesignApprovedMakeCreate | DesignApprovedMakeResponse |
| DELETE | `/api/v1/design/library/approved-makes/{make_id}` | `delete_make` |  | require_app_access(app_name=design); login |  |  |
| PATCH | `/api/v1/design/library/approved-makes/{make_id}` | `update_make` |  | require_app_access(app_name=design); login | DesignApprovedMakeUpdate | DesignApprovedMakeResponse |
| GET | `/api/v1/design/library/checklists` | `list_checklists` |  | require_app_access(app_name=design); login |  | list |
| POST | `/api/v1/design/library/checklists` | `create_checklist` |  | require_app_access(app_name=design); login | DesignChecklistCreate | DesignChecklistResponse |
| DELETE | `/api/v1/design/library/checklists/{checklist_id}` | `delete_checklist` |  | require_app_access(app_name=design); login |  |  |
| PATCH | `/api/v1/design/library/checklists/{checklist_id}` | `update_checklist` |  | require_app_access(app_name=design); login | DesignChecklistUpdate | DesignChecklistResponse |
| GET | `/api/v1/design/library/standard-parts` | `list_parts` |  | require_app_access(app_name=design); login |  | list |
| POST | `/api/v1/design/library/standard-parts` | `create_part` |  | require_app_access(app_name=design); login | DesignStandardPartCreate | DesignStandardPartResponse |
| DELETE | `/api/v1/design/library/standard-parts/{part_id}` | `delete_part` |  | require_app_access(app_name=design); login |  |  |
| PATCH | `/api/v1/design/library/standard-parts/{part_id}` | `update_part` |  | require_app_access(app_name=design); login | DesignStandardPartUpdate | DesignStandardPartResponse |
| GET | `/api/v1/design/library/standards` | `list_standards` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=library) |  | list |
| POST | `/api/v1/design/library/standards` | `create_standard` |  | require_app_access(app_name=design); login | DesignStandardCreate | DesignStandardResponse |
| DELETE | `/api/v1/design/library/standards/{standard_id}` | `delete_standard` |  | require_app_access(app_name=design); login |  |  |
| PATCH | `/api/v1/design/library/standards/{standard_id}` | `update_standard` |  | require_app_access(app_name=design); login | DesignStandardUpdate | DesignStandardResponse |
| GET | `/api/v1/design/library/standards/{standard_id}/file` | `get_standard_file` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=library) |  |  |
| POST | `/api/v1/design/library/standards/{standard_id}/file` | `upload_standard_file` |  | require_app_access(app_name=design); login | UploadFile | DesignStandardResponse |
| GET | `/api/v1/design/library/templates` | `list_templates` |  | require_app_access(app_name=design); login |  | list |
| POST | `/api/v1/design/library/templates` | `upload_template` |  | require_app_access(app_name=design); login | Union, UploadFile, str | DesignTemplateResponse |
| DELETE | `/api/v1/design/library/templates/{template_id}` | `delete_template` |  | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/library/templates/{template_id}/file` | `get_template_file` |  | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/lookups/awaiting-customer` | `lookup_awaiting_customer` | Revisions approved internally and waiting for the customer — the | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/boms` | `lookup_boms` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/crm-records` | `lookup_crm_records` | BD inquiries/tenders a design request can reference. | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/customers` | `lookup_customers` | CRM organizations — the customers drawings and submissions are for. | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/departments` | `lookup_departments` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/documents` | `lookup_documents` | Active documents for the ECN "affected documents" picker. | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/items` | `lookup_items` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/machines` | `lookup_machines` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/milestones` | `lookup_milestones` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/projects` | `lookup_projects` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/quality-records` | `lookup_quality_records` | NCRs / CAPAs an ECR can come from. | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/released-documents` | `lookup_released_documents` | Drawings with a released revision — what an ECR can be raised against. | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/standards` | `lookup_standards` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/lookups/users` | `lookup_users` | Only people who can actually open a revision — checker/approver | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/milestones` | `design_milestones` | Project WBS elements owned by the Design department, with what Design | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/milestones/{milestone_id}/evidence` | `milestone_evidence` |  | require_app_access(app_name=design); login |  | DesignMilestoneEvidence |
| GET | `/api/v1/design/my-tasks` | `my_tasks` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=tasks) |  | DesignMyTasks |
| GET | `/api/v1/design/my-work` | `my_work` |  | require_app_access(app_name=design); login |  | list |
| GET | `/api/v1/design/reports/change-register` | `change_register` | ECR → ECN register with the time from request to release. | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reports) |  |  |
| GET | `/api/v1/design/reports/customer-approvals` | `customer_approvals` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reports) |  |  |
| GET | `/api/v1/design/reports/first-time-right` | `first_time_right` | Drawings sent to a customer: share released without any customer | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reports) |  |  |
| GET | `/api/v1/design/reports/master-document-list` | `master_document_list` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reports); require_tab_action(module=design, subtab=reports, acti… |  |  |
| GET | `/api/v1/design/reports/milestones` | `milestone_status` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reports) |  |  |
| GET | `/api/v1/design/reports/revision-history` | `revision_history` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reports) |  |  |
| GET | `/api/v1/design/reports/summary` | `report_summary` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reports) |  | DesignReportSummary |
| GET | `/api/v1/design/reports/workload` | `workload` | Per team member: open/overdue PM tasks, tasks completed and how many on time. | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reports) |  |  |
| GET | `/api/v1/design/requests` | `list_requests` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=project_work) |  | list |
| POST | `/api/v1/design/requests` | `create_request` | Anyone with the Design app (BD included) can bring work to Design. | require_app_access(app_name=design); login | DesignRequestCreate | DesignRequestDetail |
| GET | `/api/v1/design/requests/{request_id}` | `get_request` |  | require_app_access(app_name=design); login |  | DesignRequestDetail |
| PATCH | `/api/v1/design/requests/{request_id}` | `update_request` |  | require_app_access(app_name=design); login | DesignRequestUpdate | DesignRequestDetail |
| POST | `/api/v1/design/requests/{request_id}/acknowledge` | `acknowledge_requirement` |  | require_app_access(app_name=design); login |  | DesignRequestDetail |
| POST | `/api/v1/design/requests/{request_id}/comments` | `comment_request` |  | require_app_access(app_name=design); login | DesignCommentPayload | DesignRequestDetail |
| POST | `/api/v1/design/requests/{request_id}/revise` | `revise_requirement` |  | require_app_access(app_name=design); login | DesignRequestRevisePayload | DesignRequestDetail |
| POST | `/api/v1/design/requests/{request_id}/status` | `change_status` |  | require_app_access(app_name=design); login | DesignRequestStatusPayload | DesignRequestDetail |
| POST | `/api/v1/design/requests/{request_id}/waiting` | `set_waiting` |  | require_app_access(app_name=design); login | DesignRequestWaitingPayload | DesignRequestDetail |
| GET | `/api/v1/design/revisions/files/{file_id}/content` | `get_file_content` | Streams a revision file through the app-only Graph token — never the | require_app_access(app_name=design); login |  |  |
| DELETE | `/api/v1/design/revisions/{revision_id}` | `discard_revision` |  | require_app_access(app_name=design); login |  | DesignDocumentDetail |
| PATCH | `/api/v1/design/revisions/{revision_id}` | `update_revision` |  | require_app_access(app_name=design); login | DesignRevisionUpdate | DesignDocumentDetail |
| POST | `/api/v1/design/revisions/{revision_id}/approve` | `approve_revision` |  | require_app_access(app_name=design); login | DesignRevisionDecisionPayload | DesignDocumentDetail |
| POST | `/api/v1/design/revisions/{revision_id}/files` | `upload_files` |  | require_app_access(app_name=design); login | list, str | DesignDocumentDetail |
| DELETE | `/api/v1/design/revisions/{revision_id}/files/{file_id}` | `remove_file` |  | require_app_access(app_name=design); login |  | DesignDocumentDetail |
| POST | `/api/v1/design/revisions/{revision_id}/recall` | `recall_revision` |  | require_app_access(app_name=design); login | DesignRevisionRecallPayload | DesignDocumentDetail |
| POST | `/api/v1/design/revisions/{revision_id}/release` | `release_customer_approved` | Releases a revision that waited at `approved` for the customer. Needs | require_app_access(app_name=design); login | DesignRevisionReleasePayload | DesignDocumentDetail |
| POST | `/api/v1/design/revisions/{revision_id}/review` | `review_revision` |  | require_app_access(app_name=design); login | DesignRevisionDecisionPayload | DesignDocumentDetail |
| POST | `/api/v1/design/revisions/{revision_id}/submit` | `submit_revision` |  | require_app_access(app_name=design); login | DesignRevisionSubmitPayload | DesignDocumentDetail |
| GET | `/api/v1/design/settings` | `read_settings` |  | require_app_access(app_name=design); login |  | DesignSettingsResponse |
| PUT | `/api/v1/design/settings` | `update_settings` |  | require_app_access(app_name=design); login | DesignSettingsUpdate | DesignSettingsResponse |
| GET | `/api/v1/design/settings/me` | `my_role` | The caller's Design role — the frontend uses it to hide team-only buttons. | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/submissions` | `list_submissions` |  | require_app_access(app_name=design); login; require_tab_access(module=design, subtab=reviews) |  | list |
| POST | `/api/v1/design/submissions` | `create_submission` |  | require_app_access(app_name=design); login | DesignCustomerSubmissionCreate | DesignCustomerSubmissionDetail |
| POST | `/api/v1/design/submissions/comments/{comment_id}/close` | `close_action` |  | require_app_access(app_name=design); login | DesignSubmissionCommentClosePayload | DesignCustomerSubmissionDetail |
| DELETE | `/api/v1/design/submissions/{submission_id}` | `delete_submission` |  | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/submissions/{submission_id}` | `get_submission` |  | require_app_access(app_name=design); login |  | DesignCustomerSubmissionDetail |
| PATCH | `/api/v1/design/submissions/{submission_id}` | `update_submission` |  | require_app_access(app_name=design); login | DesignCustomerSubmissionUpdate | DesignCustomerSubmissionDetail |
| POST | `/api/v1/design/submissions/{submission_id}/cancel` | `cancel_submission` |  | require_app_access(app_name=design); login | DesignSubmissionCancelPayload | DesignCustomerSubmissionDetail |
| POST | `/api/v1/design/submissions/{submission_id}/comments` | `add_action` | A customer comment as an action item for a designer. | require_app_access(app_name=design); login | DesignSubmissionCommentCreate | DesignCustomerSubmissionDetail |
| GET | `/api/v1/design/submissions/{submission_id}/letter` | `get_letter` |  | require_app_access(app_name=design); login |  |  |
| POST | `/api/v1/design/submissions/{submission_id}/letter` | `upload_letter` |  | require_app_access(app_name=design); login | UploadFile | DesignCustomerSubmissionDetail |
| POST | `/api/v1/design/submissions/{submission_id}/response` | `record_response` |  | require_app_access(app_name=design); login | DesignSubmissionResponsePayload | DesignCustomerSubmissionDetail |
| POST | `/api/v1/design/submissions/{submission_id}/send` | `send_submission` |  | require_app_access(app_name=design); login | DesignSubmissionSendPayload | DesignCustomerSubmissionDetail |
| POST | `/api/v1/design/task-deliverables` | `link_deliverable` |  | require_app_access(app_name=design); login | DesignTaskDeliverableCreate |  |
| DELETE | `/api/v1/design/task-deliverables/{link_id}` | `unlink_deliverable` |  | require_app_access(app_name=design); login |  |  |
| GET | `/api/v1/design/where-used` | `where_used` | For an item: BOMs using it + its drawings. For a drawing: BOMs whose | require_app_access(app_name=design); login |  |  |
