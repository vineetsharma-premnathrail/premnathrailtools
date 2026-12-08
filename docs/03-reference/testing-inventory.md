# Test inventory

> **GENERATED FILE. Do not edit by hand.** Source: `backend/app/tests` and `frontend/e2e`. Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


**4286 backend test functions** in 405 files; 1 browser (Playwright) spec files. 

## accounts (152 tests)

| File | Tests |
|---|---|
| `test_accounts_asset_fx.py` | 11 |
| `test_accounts_attachments.py` | 5 |
| `test_accounts_central_approvals.py` | 9 |
| `test_accounts_controlling.py` | 12 |
| `test_accounts_finance.py` | 22 |
| `test_accounts_finance_gates.py` | 9 |
| `test_accounts_payment_differences.py` | 14 |
| `test_accounts_rbac.py` | 4 |
| `test_accounts_receivables_mgmt.py` | 9 |
| `test_accounts_treasury.py` | 7 |
| `test_idor_hr_org_accounts.py` | 9 |
| `test_p2p_send_to_accounts.py` | 15 |
| `test_pt_hr_accounts_leavers.py` | 7 |
| `test_visibility_hr_accounts.py` | 19 |

## approval (51 tests)

| File | Tests |
|---|---|
| `test_admin_no_approvals_pqm.py` | 10 |
| `test_approval_inbox_permission.py` | 6 |
| `test_approval_live_approvers.py` | 3 |
| `test_approval_mail.py` | 16 |
| `test_approval_save_guards.py` | 7 |
| `test_approval_workflow_controls.py` | 7 |
| `test_approvals_default_off.py` | 2 |

## audit (23 tests)

| File | Tests |
|---|---|
| `test_audit_logs.py` | 5 |
| `test_audit_trail.py` | 9 |
| `test_security_audit_fixes.py` | 9 |

## auth (97 tests)

| File | Tests |
|---|---|
| `test_auth.py` | 4 |
| `test_auth_logout_csrf.py` | 6 |
| `test_central_authorization.py` | 11 |
| `test_pt_auth_tokens.py` | 33 |
| `test_security_phase3_auth.py` | 43 |

## crm (288 tests)

| File | Tests |
|---|---|
| `test_assignee_rules_crm_sales_products.py` | 2 |
| `test_cov_crm_documents_access.py` | 16 |
| `test_cov_crm_lifecycle.py` | 51 |
| `test_cov_crm_quotations_rnd.py` | 20 |
| `test_crm.py` | 20 |
| `test_crm_activities.py` | 2 |
| `test_crm_activity_attachments.py` | 5 |
| `test_crm_data_scope.py` | 4 |
| `test_crm_direct_upload.py` | 4 |
| `test_crm_documents.py` | 6 |
| `test_crm_erp_edit_scope.py` | 10 |
| `test_crm_features.py` | 4 |
| `test_crm_org_scope.py` | 28 |
| `test_crm_quotation_documents.py` | 4 |
| `test_crm_quotation_rich_terms.py` | 6 |
| `test_crm_quotations.py` | 19 |
| `test_crm_reports.py` | 3 |
| `test_crm_sales_library.py` | 25 |
| `test_crm_settings_exports.py` | 3 |
| `test_crm_take_back_from_rnd.py` | 6 |
| `test_crm_tender_quotations.py` | 20 |
| `test_crm_tor_no_document.py` | 2 |
| `test_idor_crm_p2p_store.py` | 8 |
| `test_rbac_crm.py` | 5 |
| `test_security_phase5_crm_id_scope.py` | 4 |
| `test_visibility_crm.py` | 11 |

## cross-cutting (1140 tests)

| File | Tests |
|---|---|
| `test_ai_assistant.py` | 21 |
| `test_app_lock.py` | 11 |
| `test_assignee_rules.py` | 6 |
| `test_check_db.py` | 4 |
| `test_co_planning_allocation_overhead.py` | 10 |
| `test_co_product_costing_copa.py` | 9 |
| `test_cov_controls_finance.py` | 15 |
| `test_cov_org_company.py` | 14 |
| `test_cov_org_structure.py` | 17 |
| `test_department_member_manager.py` | 3 |
| `test_desktop_app.py` | 3 |
| `test_direct_notification_channels.py` | 8 |
| `test_director_hierarchy.py` | 2 |
| `test_docx_diff.py` | 3 |
| `test_eam_wave2.py` | 10 |
| `test_feedback.py` | 12 |
| `test_file_safety.py` | 5 |
| `test_finance_role_matrix_gates.py` | 11 |
| `test_followup_reminders.py` | 12 |
| `test_gl_posting_concurrency_pg.py` | 7 |
| `test_gl_posting_idempotency.py` | 8 |
| `test_grc_basis.py` | 18 |
| `test_grn_attachments.py` | 2 |
| `test_home_summary.py` | 7 |
| `test_idempotency.py` | 6 |
| `test_idor_enumeration.py` | 2 |
| `test_jobs_catchup.py` | 4 |
| `test_lifecycle_delivered_cancelled.py` | 3 |
| `test_like_escape.py` | 2 |
| `test_managed_documents_generic.py` | 3 |
| `test_master_data_delete_guards.py` | 12 |
| `test_microsoft_oauth.py` | 19 |
| `test_mm_grn_serials_bins.py` | 6 |
| `test_mm_plant_landed_sto_msme.py` | 12 |
| `test_mm_po_split_amend_quotes.py` | 5 |
| `test_mobile_app_releases.py` | 17 |
| `test_module_access.py` | 6 |
| `test_notification_events.py` | 6 |
| `test_notifications.py` | 6 |
| `test_org_rbac.py` | 11 |
| `test_partner_signature.py` | 9 |
| `test_payment_run_bank_snapshot.py` | 9 |
| `test_pew_number_series.py` | 5 |
| `test_pm_department_workflow.py` | 7 |
| `test_pm_lifecycle_stage.py` | 14 |
| `test_pm_project_create_rules.py` | 5 |
| `test_pm_project_po_so.py` | 7 |
| `test_pm_project_with_machine.py` | 21 |
| `test_pm_review_fixes.py` | 8 |
| `test_pm_start_rules.py` | 3 |
| `test_pm_team_sequence_chat.py` | 10 |
| `test_pm_wbs_delete_dependents.py` | 2 |
| `test_po_draft_quantity.py` | 5 |
| `test_pp_bom_routing_wave2.py` | 9 |
| `test_pre_po_receipts.py` | 16 |
| `test_pre_po_stock.py` | 28 |
| `test_presence.py` | 4 |
| `test_price_country_currency.py` | 2 |
| `test_priority_api.py` | 2 |
| `test_priority_two_values.py` | 8 |
| `test_project_budget_link.py` | 5 |
| `test_project_history_tabs.py` | 13 |
| `test_project_level_links.py` | 13 |
| `test_pt_admin_leavers.py` | 6 |
| `test_pt_admin_org.py` | 8 |
| `test_pt_admin_roles.py` | 9 |
| `test_pt_admin_workflows.py` | 8 |
| `test_pt_input_ai.py` | 11 |
| `test_pt_input_files.py` | 14 |
| `test_pt_input_injection.py` | 8 |
| `test_pt_money_finance.py` | 7 |
| `test_pt_ops_matrix.py` | 17 |
| `test_qa_hardening_nov.py` | 5 |
| `test_quotation_with_technical_offer.py` | 3 |
| `test_rbac_delete_own.py` | 4 |
| `test_record_refs.py` | 3 |
| `test_reporting_dashboards.py` | 16 |
| `test_reporting_framework.py` | 23 |
| `test_role_access_truth.py` | 8 |
| `test_route_gates.py` | 4 |
| `test_rrv_builds.py` | 7 |
| `test_sd_customer_quotation_proforma.py` | 8 |
| `test_sd_pricing_contracts.py` | 8 |
| `test_security_hardening_nov.py` | 7 |
| `test_security_middleware.py` | 16 |
| `test_security_phase2_org.py` | 14 |
| `test_security_phase2_stock.py` | 14 |
| `test_security_phase3_finance.py` | 38 |
| `test_security_phase3_input.py` | 29 |
| `test_security_phase3_selfapproval.py` | 14 |
| `test_security_phase4_alerts.py` | 31 |
| `test_security_phase4_tokens.py` | 29 |
| `test_security_phase5_business_gates.py` | 15 |
| `test_security_phase5_mass_assignment.py` | 13 |
| `test_security_phase5_platform_gates.py` | 16 |
| `test_security_phase5_pm_gates.py` | 10 |
| `test_settings_framework.py` | 13 |
| `test_settings_required_buyers.py` | 3 |
| `test_tally_po_number_downstream.py` | 5 |
| `test_teams_sso.py` | 16 |
| `test_tender_deadline_reminders.py` | 2 |
| `test_typing_assist.py` | 24 |
| `test_user_data_plants.py` | 2 |
| `test_user_model.py` | 7 |
| `test_users.py` | 24 |
| `test_value_diff.py` | 6 |
| `test_vendor_contacts.py` | 3 |
| `test_vendor_created_referred.py` | 4 |
| `test_vendor_delete.py` | 3 |
| `test_vendor_duplicates.py` | 6 |
| `test_vendor_list_sort_by_code.py` | 1 |
| `test_visibility_rules.py` | 55 |

## design (126 tests)

| File | Tests |
|---|---|
| `test_assignee_rules_design_electrical_hydraulic.py` | 3 |
| `test_cov_design_changes.py` | 13 |
| `test_cov_design_documents.py` | 24 |
| `test_cov_design_support.py` | 0 |
| `test_design.py` | 22 |
| `test_design_bom_import_lines.py` | 2 |
| `test_design_central_approvals.py` | 10 |
| `test_design_features.py` | 5 |
| `test_design_phases.py` | 9 |
| `test_design_review_fixes.py` | 10 |
| `test_design_review_fixes_2.py` | 4 |
| `test_idor_design_hydraulic.py` | 5 |
| `test_order_project_design.py` | 5 |
| `test_visibility_design_ehp.py` | 14 |

## electrical (56 tests)

| File | Tests |
|---|---|
| `test_cov_electrical_bom_cables_tests.py` | 15 |
| `test_cov_electrical_jobs_drawings.py` | 19 |
| `test_electrical.py` | 6 |
| `test_electrical_access_gates.py` | 7 |
| `test_electrical_central_authz.py` | 6 |
| `test_idor_rnd_electrical.py` | 3 |

## erp (239 tests)

| File | Tests |
|---|---|
| `test_assignee_rules_pm_erp.py` | 3 |
| `test_cov_erp_machines_letters.py` | 12 |
| `test_cov_erp_service_requests.py` | 28 |
| `test_erp_bulk_import.py` | 7 |
| `test_erp_export_filters.py` | 3 |
| `test_erp_pm_central_authz.py` | 10 |
| `test_erp_projects.py` | 27 |
| `test_erp_service_hardening.py` | 19 |
| `test_erp_service_reports.py` | 40 |
| `test_erp_service_requests.py` | 36 |
| `test_erp_service_sap_gaps.py` | 11 |
| `test_erp_settings.py` | 9 |
| `test_idor_erp_maintenance.py` | 7 |
| `test_rbac_erp.py` | 5 |
| `test_store_item_erp_fields.py` | 9 |
| `test_visibility_projects_erp.py` | 13 |

## hr (402 tests)

| File | Tests |
|---|---|
| `test_admin_no_approvals_finance_hr_grc.py` | 8 |
| `test_assignee_rules_hr.py` | 2 |
| `test_cov_hr_attendance.py` | 36 |
| `test_cov_hr_claims_visitors.py` | 6 |
| `test_cov_hr_leave.py` | 50 |
| `test_cov_hr_lifecycle.py` | 22 |
| `test_cov_hr_support.py` | 0 |
| `test_hr_adms_receiver.py` | 22 |
| `test_hr_attach_account.py` | 4 |
| `test_hr_central_approvals.py` | 8 |
| `test_hr_delete_worker.py` | 5 |
| `test_hr_employee_fields_2026_12_04.py` | 3 |
| `test_hr_employee_history.py` | 3 |
| `test_hr_employee_import.py` | 6 |
| `test_hr_family_aadhaar.py` | 4 |
| `test_hr_geo_punch.py` | 14 |
| `test_hr_leave_paid_only.py` | 6 |
| `test_hr_lifecycle_workers.py` | 6 |
| `test_hr_multi_punch_day.py` | 2 |
| `test_hr_org_chart.py` | 12 |
| `test_hr_org_review_2026_10_13.py` | 7 |
| `test_hr_overnight_and_ot_cap.py` | 6 |
| `test_hr_previous_employment_docs.py` | 5 |
| `test_hr_probation_auto_confirm.py` | 2 |
| `test_hr_review_fixes.py` | 10 |
| `test_hr_safety_time_eval.py` | 13 |
| `test_hr_tab_scope.py` | 9 |
| `test_hr_time_on_record_attendance.py` | 21 |
| `test_hr_time_on_record_leave.py` | 28 |
| `test_hr_time_on_record_ot_roster.py` | 18 |
| `test_hr_travel_times_attachments.py` | 4 |
| `test_hr_wave2_hcm.py` | 13 |
| `test_pt_hr_approvals.py` | 6 |
| `test_pt_hr_attendance.py` | 12 |
| `test_pt_hr_personal_data.py` | 9 |
| `test_rbac_hr.py` | 5 |
| `test_security_phase2_hr_users.py` | 15 |

## hydraulic (76 tests)

| File | Tests |
|---|---|
| `test_cov_hydraulic_calculations.py` | 15 |
| `test_cov_hydraulic_flows.py` | 21 |
| `test_cov_rnd_calc_hydraulic.py` | 11 |
| `test_hydraulic.py` | 16 |
| `test_hydraulic_access_rules.py` | 8 |
| `test_hydraulic_central_authz.py` | 5 |

## maintenance (68 tests)

| File | Tests |
|---|---|
| `test_assignee_rules_production_quality_maintenance.py` | 4 |
| `test_maintenance.py` | 10 |
| `test_maintenance_central_authz.py` | 5 |
| `test_maintenance_contracts.py` | 3 |
| `test_maintenance_pm.py` | 14 |
| `test_maintenance_reports.py` | 14 |
| `test_maintenance_settings.py` | 10 |
| `test_maintenance_spares.py` | 3 |
| `test_maintenance_tags.py` | 5 |

## p2p (731 tests)

| File | Tests |
|---|---|
| `test_assignee_rules_store_p2p.py` | 3 |
| `test_cov_controls_p2p.py` | 17 |
| `test_cov_store_open_p2p.py` | 13 |
| `test_mm_standards_p2p_store.py` | 14 |
| `test_order_project_p2p.py` | 6 |
| `test_p2p_all_pos_tracking.py` | 7 |
| `test_p2p_approval_controls_nov.py` | 28 |
| `test_p2p_bill_tracking.py` | 5 |
| `test_p2p_buyer_responsibility.py` | 13 |
| `test_p2p_central_approvals.py` | 14 |
| `test_p2p_default_access.py` | 4 |
| `test_p2p_desk_fixes.py` | 19 |
| `test_p2p_grn_store_release.py` | 16 |
| `test_p2p_item_master_link.py` | 3 |
| `test_p2p_line_buyers.py` | 10 |
| `test_p2p_manual_pr_lines.py` | 4 |
| `test_p2p_multi_buyer_core.py` | 41 |
| `test_p2p_multi_buyer_e2e.py` | 17 |
| `test_p2p_multi_buyer_fixes_lines.py` | 21 |
| `test_p2p_multi_buyer_fixes_rfq.py` | 16 |
| `test_p2p_multi_buyer_receiving.py` | 16 |
| `test_p2p_multi_buyer_rfq.py` | 22 |
| `test_p2p_po_buyer_terms.py` | 36 |
| `test_p2p_po_desk.py` | 23 |
| `test_p2p_po_flow_qa_2026_12_02.py` | 21 |
| `test_p2p_po_terms.py` | 4 |
| `test_p2p_po_tracking.py` | 9 |
| `test_p2p_pr_draft_edit.py` | 11 |
| `test_p2p_pr_export_details.py` | 1 |
| `test_p2p_pr_lines.py` | 36 |
| `test_p2p_pr_list_buying_refs.py` | 1 |
| `test_p2p_pr_notify_people.py` | 4 |
| `test_p2p_pr_progress_rollup.py` | 4 |
| `test_p2p_pr_purpose.py` | 6 |
| `test_p2p_pr_purpose_item_types.py` | 3 |
| `test_p2p_project_head_later.py` | 2 |
| `test_p2p_purchase_tracking_export.py` | 16 |
| `test_p2p_purpose_rules.py` | 9 |
| `test_p2p_rbac.py` | 6 |
| `test_p2p_requests.py` | 60 |
| `test_p2p_review_fixes.py` | 14 |
| `test_p2p_rfq_cc.py` | 7 |
| `test_p2p_rfq_email.py` | 5 |
| `test_p2p_rfq_reopen.py` | 13 |
| `test_p2p_settings_cleanup_2026_11_14.py` | 5 |
| `test_p2p_settings_vendors.py` | 6 |
| `test_p2p_store_sap_review.py` | 7 |
| `test_p2p_submit_response.py` | 2 |
| `test_p2p_tally_number_everywhere.py` | 11 |
| `test_p2p_tally_po_required.py` | 4 |
| `test_p2p_tick_decides.py` | 4 |
| `test_p2p_upload_po.py` | 18 |
| `test_p2p_vendor_doc_upload.py` | 8 |
| `test_p2p_vendor_returns.py` | 5 |
| `test_pt_money_p2p.py` | 15 |
| `test_security_phase2_p2p.py` | 12 |
| `test_security_phase3_p2p_store.py` | 15 |
| `test_security_phase5_p2p_gaps.py` | 19 |

## permission (21 tests)

| File | Tests |
|---|---|
| `test_permission_editor_not_live.py` | 2 |
| `test_permission_registry.py` | 8 |
| `test_roles_permissions.py` | 11 |

## production (121 tests)

| File | Tests |
|---|---|
| `test_cov_production_bom.py` | 21 |
| `test_cov_production_execution.py` | 45 |
| `test_idor_production_projects_sales.py` | 6 |
| `test_order_project_production.py` | 8 |
| `test_production.py` | 10 |
| `test_production_costing_ebom.py` | 5 |
| `test_production_mrp.py` | 9 |
| `test_production_review_fixes.py` | 6 |
| `test_visibility_production.py` | 11 |

## products (29 tests)

| File | Tests |
|---|---|
| `test_idor_quality_main_products.py` | 7 |
| `test_products.py` | 3 |
| `test_products_scope.py` | 4 |
| `test_visibility_maint_products_rnd.py` | 15 |

## projects (46 tests)

| File | Tests |
|---|---|
| `test_cov_projects_lifecycle.py` | 24 |
| `test_rbac_projects.py` | 4 |
| `test_rnd_projects.py` | 11 |
| `test_sales_order_projects.py` | 7 |

## quality (113 tests)

| File | Tests |
|---|---|
| `test_grn_quality_check_flag.py` | 8 |
| `test_order_project_quality.py` | 5 |
| `test_quality_central_authorization.py` | 12 |
| `test_quality_incoming_live.py` | 30 |
| `test_quality_phase1.py` | 12 |
| `test_quality_phase2.py` | 14 |
| `test_quality_phase3.py` | 13 |
| `test_store_quality_matrix_tick.py` | 3 |
| `test_visibility_quality.py` | 16 |

## rnd (271 tests)

| File | Tests |
|---|---|
| `test_cov_rnd_calc_braking.py` | 13 |
| `test_cov_rnd_calc_load_distribution.py` | 6 |
| `test_cov_rnd_calc_qmax.py` | 7 |
| `test_cov_rnd_calc_spline.py` | 9 |
| `test_cov_rnd_calc_tractive_effort.py` | 7 |
| `test_cov_rnd_calc_vehicle_performance.py` | 10 |
| `test_pm_rnd_tick_decides.py` | 6 |
| `test_rnd.py` | 15 |
| `test_rnd_assignee_rules.py` | 2 |
| `test_rnd_audit_fixes_2026_11_17.py` | 13 |
| `test_rnd_bd_file_share.py` | 3 |
| `test_rnd_bd_query_and_change.py` | 29 |
| `test_rnd_experiments_prototypes_removed.py` | 10 |
| `test_rnd_history_security.py` | 8 |
| `test_rnd_intake.py` | 30 |
| `test_rnd_latex_escaping.py` | 6 |
| `test_rnd_project_charge.py` | 9 |
| `test_rnd_project_origin.py` | 6 |
| `test_rnd_requirement_scope.py` | 1 |
| `test_rnd_requirement_work.py` | 13 |
| `test_rnd_review_fixes.py` | 10 |
| `test_rnd_subtask_share_main.py` | 3 |
| `test_rnd_task_board.py` | 13 |
| `test_rnd_task_file_change.py` | 2 |
| `test_rnd_task_reminders.py` | 4 |
| `test_rnd_tasks_on_past_machines.py` | 9 |
| `test_rnd_technical_offers.py` | 14 |
| `test_rnd_tool_errors.py` | 4 |
| `test_rnd_tool_snapshots.py` | 9 |

## sales (7 tests)

| File | Tests |
|---|---|
| `test_historic_sales_billing.py` | 7 |

## scope (26 tests)

| File | Tests |
|---|---|
| `test_default_data_scope.py` | 4 |
| `test_security_phase1_scope.py` | 14 |
| `test_security_phase2_edit_scope.py` | 8 |

## store (203 tests)

| File | Tests |
|---|---|
| `test_cov_controls_store.py` | 9 |
| `test_cov_store_open_store.py` | 10 |
| `test_order_project_store.py` | 7 |
| `test_pt_money_store.py` | 7 |
| `test_store_access_controls.py` | 14 |
| `test_store_bins_master.py` | 4 |
| `test_store_iso_registers.py` | 8 |
| `test_store_issue_dc_name.py` | 2 |
| `test_store_issue_form_standard.py` | 9 |
| `test_store_issue_import_lines.py` | 1 |
| `test_store_item_duplicates.py` | 2 |
| `test_store_item_import_masters.py` | 3 |
| `test_store_item_quick_add.py` | 6 |
| `test_store_item_unit_names.py` | 6 |
| `test_store_items.py` | 18 |
| `test_store_job_work_batches.py` | 9 |
| `test_store_location_delete.py` | 3 |
| `test_store_manual_entry_removed.py` | 3 |
| `test_store_master_delete.py` | 3 |
| `test_store_physical_count.py` | 3 |
| `test_store_plant_access.py` | 6 |
| `test_store_rbac.py` | 5 |
| `test_store_reorder.py` | 2 |
| `test_store_reservation_bulk.py` | 4 |
| `test_store_returns_approval.py` | 12 |
| `test_store_stock_entries.py` | 3 |
| `test_store_stock_import.py` | 8 |
| `test_store_transfer_flow.py` | 2 |
| `test_store_valuation.py` | 19 |
| `test_visibility_store.py` | 15 |

## Browser specs

| File |
|---|
| `layout.spec.ts` |
