# Migration history

> **GENERATED FILE. Do not edit by hand.** Source: `backend/alembic/versions`. Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


**377 migrations.** Heads found: **2** (a7c4e2f9b1d3, f3b8c2d6a9e1). The release rule is exactly one head and a linear chain.

| Created | Revision | Previous | Description | File |
|---|---|---|---|---|
|  | `03d6fe4998ba` | `d8a4f6b2c0e7` | HR employee profile: PF / ESIC applicable flags (owner, 2026-12-04). | `03d6fe4998ba_hr_pf_esic_applicable.py` |
|  | `293359aef091` | `adb76064413c` | Employee documents - previous employment (owner, 2026-12-04) | `293359aef091_user_documents_previous_employment.py` |
|  | `31f14474d1f5` | `cb6d3cd292f9` | EAM wave 2: measuring points + measuring documents (IK01/IK11), counter- | `31f14474d1f5_eam_counters_permits_visits_sla.py` |
|  | `4815a1529592` | `8259348ce2e6` | FI treasury: electronic bank statement (FF67/FEBAN), cash position | `4815a1529592_fi_treasury_bank_statements_cash_position_guarantees.py` |
|  | `574fa59bee73` | `9f550ec8b661` | MM purchasing (2026-10-14): ME21N PO split by vendor (line PR link, | `574fa59bee73_mm_po_split_amendments_quotations_info_records.py` |
|  | `5750cffe0886` | `80d6cf71a66d` | Controlling: account-assignment rules (OKB9-like) and internal orders on every voucher line (2026-10-13). | `5750cffe0886_co_account_assignment_internal_orders.py` |
|  | `66ffe56a1a42` | `7523fd99f61e` | SD: delivery events against the SO schedule (VL01N/PGI/POD), SO <-> AR | `66ffe56a1a42_sd_delivery_events_invoice_links.py` |
|  | `6c15dcfd5695` | `e46e81bc28ca` | PP-MRP: MRP runs (run log + MD05 MRP list), planned orders (MD11-MD13) | `6c15dcfd5695_pp_mrp_runs_planned_orders.py` |
|  | `7141cbad5438` | `95a3518f0dcd` | HR: Safety (EHS incident register — accidents, near misses, dangerous | `7141cbad5438_hr_safety_incidents_and_overtime.py` |
|  | `7523fd99f61e` | `8388ea52812f` | Production: eBOM -> mBOM transfer link, GR at actual order cost, period-end WIP (2026-10-13). | `7523fd99f61e_production_ebom_transfer_actual_cost_wip.py` |
|  | `80d6cf71a66d` | `e6b4d2a8c1f9` | FI: payment differences (F-28/F-32), down payments (F-29/F-48), payment | `80d6cf71a66d_fi_payment_differences_advances_payment_runs.py` |
|  | `8259348ce2e6` | `7141cbad5438` | FI receivables management (FSCM): credit releases (FD32/UKM credit | `8259348ce2e6_fi_receivables_credit_collections_disputes.py` |
|  | `8388ea52812f` | `f4b92c6a05de` | Store: job work / subcontracting (stock with vendor, job work receipts, | `8388ea52812f_store_job_work_and_batches.py` |
|  | `85d34135438d` | `31f14474d1f5` | HCM wave 2: time-sliced org assignment (PA30), shift roster (PT01), | `85d34135438d_hcm_assignments_roster_punches_period_lock.py` |
|  | `95a3518f0dcd` | `66ffe56a1a42` | ERP service: installed base customer/product links, spare consumption | `95a3518f0dcd_erp_installed_base_service_billing.py` |
|  | `9e4b2c7a1d38` | `c175e66a5e75` | R&D Settings: "Can see Technical Offers" (view-only) on the R&D | `9e4b2c7a1d38_rnd_technical_offer_viewers.py` |
|  | `9f550ec8b661` | `abc1fc700df1` | MM wave 2 (2026-10-14): material master plant views (MM01 plant / MRP | `9f550ec8b661_mm_plant_views_landed_cost_sto_msme_pr_acct.py` |
|  | `a3c7e9b1d5f2` | `e5a1c8d3f7b2` | R&D project milestones (Project Plan & Milestones, same as Project | `a3c7e9b1d5f2_rnd_project_milestones.py` |
|  | `a3c8e1f5d7b4` | `f2b7d4a9c3e1` | Before-PO receipt line: the item's name as printed on the vendor's invoice / challan (owner, 2026-11-07). | `a3c8e1f5d7b4_pre_po_item_invoice_name.py` |
|  | `a3d5e7f9c1b2` | `f1a7c3e9b2d4` | Quotation line application: a quotation line may add an application (add-on) to its product. | `a3d5e7f9c1b2_quotation_line_application.py` |
|  | `a3d7f2c9e815` | `f5b1d8c3a926` | Project Plan: milestone start date, colour and icon; task description, | `a3d7f2c9e815_pm_milestone_task_detail_fields.py` |
|  | `a3e7c1f9d4b6` | `f1c8a4e6b2d9` | Drop CRM customer engagements: the Engagements tab on a customer organization is removed. | `a3e7c1f9d4b6_drop_crm_engagements.py` |
|  | `a4c9e1d7b2f6` | `f3b8d6c1a9e4` | Sales order number typed on a Project Management project. | `a4c9e1d7b2f6_pm_project_sales_order_ref.py` |
|  | `a4e7c1b9d306` | `b8d2f6a1c3e5` | Roles: UI visibility rules (roles.visibility_rules) — which sections, | `a4e7c1b9d306_role_visibility_rules.py` |
|  | `a6c2e8f4b1d7` | `f3b7d1a9c5e2` | Procurement: emailed RFQs — vendors invited by email with a quote-by date, | `a6c2e8f4b1d7_rfq_vendor_email_invites.py` |
|  | `a7c2e4f6b8d1` | `f2b4d6f8a0c3` | HR employee record: Father's name (owner, 2026-12-03) | `a7c2e4f6b8d1_hr_profile_father_name.py` |
|  | `a7c3e91f2b40` | `9e4b2c7a1d38` | App lock: app password on users (hash, lockout, emailed temporary | `a7c3e91f2b40_app_password_lock.py` |
|  | `a7c4e2f9b1d3` | `e0014b8d8be4` | R&D sub-tasks: the person who splits a task decides whether the sub-task's | `a7c4e2f9b1d3_rnd_subtask_share_main_details.py` |
|  | `a7c9e1b3d5f2` | `f3c5e7a9b1d4` | Partner signatures: one signature image per Partner, stamped on the documents they approve (first: the Tally P | `a7c9e1b3d5f2_partner_signatures.py` |
|  | `a7c9e1f3b5d8` | `41292e2c20ef` | Rental sales orders get their own hire terms (owner, 2026-10-28). | `a7c9e1f3b5d8_sales_order_rental_hire_terms.py` |
|  | `a7c9e2f4b6d1` | `a1c5e8d3f7b2` | add PO approval roles and fields | `a7c9e2f4b6d1_add_po_approval_roles.py` |
|  | `a7d3e9c1b5f2` | `f2c8a4d6b913` | One PEW number series for every project (2026-10-19). | `a7d3e9c1b5f2_pew_project_numbers.py` |
|  | `a7e3c9d1f5b8` | `c2f7a1d9e4b3` | Inquiries closed as not ordered also close their pipeline stage. | `a7e3c9d1f5b8_inquiry_lost_status_closes_stage.py` |
|  | `a8d3f5b7c9e1` | `f3a7c9e1b5d2` | Drop the R&D tables of features the owner removed on 2026-10-30. | `a8d3f5b7c9e1_drop_rnd_milestones_and_shares.py` |
|  | `a8f3c5e7b291` | `d7a3c9e1f548` | Purchase (P2P): Order Project links — PR header project, and the | `a8f3c5e7b291_p2p_order_project_links.py` |
|  | `a9d3f5b7c1e2` | `c4e8b2a6d9f1` | Store Before-PO receipts: goods that arrive before their purchase order exists. | `a9d3f5b7c1e2_store_pre_po_receipts.py` |
|  | `abc1fc700df1` | `ffa8e3c9cc68` | CO-PC / EC-PCA: CK11N product cost estimates (+ itemisation lines), CK24 | `abc1fc700df1_co_product_costing_profit_centers.py` |
|  | `adb76064413c` | `e6a8c0d2f4b9` | HR biometric machines - ADMS push receiver, Phase 0 (owner, 2026-12-04) | `adb76064413c_hr_biometric_adms_receiver.py` |
|  | `b2e6c4a8d1f7` | `a8d3f5b7c9e1` | CRM customer organization type: one name per type in both scopes. | `b2e6c4a8d1f7_crm_org_type_one_name.py` |
|  | `b3e9d1f7a5c2` | `03d6fe4998ba` | HR biometric machines: approval + connection test columns (owner, 2026-12-04). | `b3e9d1f7a5c2_hr_biometric_connection_test.py` |
|  | `b4d6f8a0c2e5` | `a7c9e1b3d5f2` | PO buyer-terms step, approval return reason, company stamp image | `b4d6f8a0c2e5_po_buyer_terms_return_reason_company_stamp.py` |
|  | `b4d8e2f6a1c3` | `a6c2e8f4b1d7` | Procurement: purpose of a purchase requisition — customer order, machine | `b4d8e2f6a1c3_pr_purpose.py` |
|  | `b4e1c7a9d2f6` | `a7d3e9c1b5f2` | Purchase Team is not a module (2026-10-19). | `b4e1c7a9d2f6_purchase_team_into_procurement.py` |
|  | `b4e8d2f61c97` | `a7c3e91f2b40` | HR workforce master: worker type (office / factory / contract) on the | `b4e8d2f61c97_hr_worker_type_no_login_employees.py` |
|  | `b5d1e8a2c7f6` | `14846051039c` | Goods receipt with a PO that is not in the portal's PO list (owner, 2026-11-13): the store types the | `b5d1e8a2c7f6_pre_po_receipt_manual_po.py` |
|  | `b6c8d0e2f4a7` | `a3d5e7f9c1b2` | Service sales orders: the machine and its SRs. | `b6c8d0e2f4a7_sales_order_service_machine.py` |
|  | `b6e2d8f4a1c7` | `e5b1d7c3a9f2` | Machine linked to its Project Management project. | `b6e2d8f4a1c7_machine_linked_to_pm_project.py` |
|  | `b7d2f4a8c1e5` | `a4c9e1d7b2f6` | Sales order types remapped to the new list (data-only). | `b7d2f4a8c1e5_sales_order_type_new_list.py` |
|  | `b7d3f1a9c5e8` | `e9c4b2a7d1f6` | Item Master codes start at 01 (owner, 2026-11-05). | `b7d3f1a9c5e8_renumber_item_codes_from_01.py` |
|  | `b7e3c9a1d5f4` | `b7d2f4a8c1e5` | P2P purchase orders made outside the portal (Tally) and uploaded. | `b7e3c9a1d5f4_p2p_po_external_source.py` |
|  | `b8d0f2a4c6e9` | `a7c9e1f3b5d8` | Item codes are always <TYPE 2>-<CATEGORY 3>-<NNNN> (owner, 2026-10-28). | `b8d0f2a4c6e9_store_fixed_length_codes.py` |
|  | `b8d4f2a6c1e7` | `f6c2a8d4e1b9` | Order Projects merged into Project Management projects. | `b8d4f2a6c1e7_order_projects_into_pm_projects.py` |
|  | `b8d4f2a6c1e9` | `a3c7e9b1d5f2` | R&D Technical Offer team moves from R&D › Settings to Role & Permissions. | `b8d4f2a6c1e9_rnd_offer_team_to_permissions.py` |
|  | `b8e4c1d6f372` | `a3d7f2c9e815` | HR workforce form v2: probation status as its own field (no more | `b8e4c1d6f372_hr_form_probation_portal_doc_verification.py` |
|  | `c175e66a5e75` | `85d34135438d` | GRC / Basis: access validity + reviews, SoD mitigations, denied-access | `c175e66a5e75_grc_basis_governance_locks.py` |
|  | `c2f7a1d9e4b3` | `b8d4f2a6c1e7` | Inquiries and tenders get their own document date. | `c2f7a1d9e4b3_crm_inquiry_tender_document_date.py` |
|  | `c3b9e5a1f7d4` | `f1a7c3e9b5d2` | Before-PO receipt posts stock (owner, 2026-11-06): goods booked before their PO go | `c3b9e5a1f7d4_pre_po_receipt_posts_stock.py` |
|  | `c3d9e7a1b452` | `b4e8d2f6a915` | Design / Electrical / Hydraulic: link engineering work to the Order Project | `c3d9e7a1b452_design_order_project_links.py` |
|  | `c4e8a1d3f5b7` | `a7c2e4f6b8d1` | HR lifecycle events target HR employee records (2026-12-03) | `c4e8a1d3f5b7_hr_lifecycle_event_profile_id.py` |
|  | `c4e8a2f6b1d3` | `f2a6c8e0d4b1` | HR phone (GPS) attendance + General shift (owner, 2026-12-04) | `c4e8a2f6b1d3_hr_geo_punch_locations.py` |
|  | `c4e8a2f6b913` | `f1b6d3a8c472` | R&D projects: origin + source — why the project exists (customer | `c4e8a2f6b913_rnd_project_origin.py` |
|  | `c4e8b2a6d9f1` | `f7c3a9e1d5b2` | Project numbers continue the old machine series: PEW-78, PEW-79 ... (2026-10-26). | `c4e8b2a6d9f1_pew_number_series_continues.py` |
|  | `c4f1a7d9e2b3` | `b2e6c4a8d1f7` | R&D questions to BD (own table) and the reason on each requirement revision. | `c4f1a7d9e2b3_rnd_bd_queries_and_revision_reason.py` |
|  | `c4f2a8e6d1b9` | `b3e9d1f7a5c2` | HR lifecycle: worker category on a joining (owner, 2026-12-07). | `c4f2a8e6d1b9_hr_lifecycle_worker_type.py` |
|  | `c6d2e8a4f190` | `e3b9f2a6c814` | Project Plan: tasks lose the manual progress % and dependencies (depends on | `c6d2e8a4f190_pm_drop_task_progress_dependencies.py` |
|  | `c6e8a0b2d4f7` | `b4d6f8a0c2e5` | Approval stage names: Partners are now called Directors, the old Director flag "Senior manager" | `c6e8a0b2d4f7_partner_stages_renamed_director.py` |
|  | `c7e1a3f9d2b5` | `b4d8e2f6a1c3` | Procurement: cost centre on the purchase order — picked by Purchase, not on | `c7e1a3f9d2b5_po_cost_center.py` |
|  | `c7e2a9d4b1f8` | `b5d1e8a2c7f6` | Item names on vendor bills (owner, 2026-11-13): vendor + "Name on invoice" -> Item Master item, learnt | `c7e2a9d4b1f8_store_item_vendor_names.py` |
|  | `c7e3a9d1f2b4` | `a4e7c1b9d306` | R&D tasks on Project Management projects: rnd_project_tasks and rnd_documents | `c7e3a9d1f2b4_rnd_tasks_on_pm_projects.py` |
|  | `c8d2f6a1e9b3` | `a3e7c1f9d4b6` | Sales orders link CRM documents of their source inquiry / tender (link only, no copy). | `c8d2f6a1e9b3_sales_order_crm_documents.py` |
|  | `c8e2a4f6b9d1` | `b6d8f0a2c4e7` | Send to Accounts: the buyer's delivery time in days after the PO on each vendor hand-off (rfq_vendor_handoffs. | `c8e2a4f6b9d1_handoff_delivery_days.py` |
|  | `c8f2a5d3e7b1` | `b4e1c7a9d2f6` | Product Management is not a module; it lives inside Sales (2026-10-19). | `c8f2a5d3e7b1_product_management_into_sales.py` |
|  | `c9e1f3a5b7d8` | `b6c8d0e2f4a7` | Product technical specifications as one free-text field. | `c9e1f3a5b7d8_product_technical_specification_text.py` |
|  | `c9e4a7d1f3b8` | `a3c8e1f5d7b4` | CRM Sales Library: nested folders, documents, versions, links, favourites; seeds the 7 root folders. | `c9e4a7d1f3b8_crm_sales_library.py` |
|  | `c9e5a3b7d2f4` | `b8d4f2a6c1e9` | Per-user notification overrides (Role editor › Notifications › for one user). | `c9e5a3b7d2f4_user_notification_overrides.py` |
|  | `cb6d3cd292f9` | `e33654e2b478` | SD: pricing conditions (VK11), product master merge (COMMPR01), customer | `cb6d3cd292f9_sd_pricing_product_merge_service_contracts.py` |
|  | `cfbe9f919704` | `4815a1529592` | FI: integrated asset acquisition / capital-order settlement, partial | `cfbe9f919704_fi_asset_accounting_and_foreign_currency.py` |
|  | `d1f3a5c7e9b2` | `c8e2a4f6b9d1` | Vendors: several contact people, each with several phones and emails (vendors.contacts, JSON) | `d1f3a5c7e9b2_vendor_contacts.py` |
|  | `d1f6b4a8c3e5` | `c9e5a3b7d2f4` | Charge New development purchases to an R&D project. | `d1f6b4a8c3e5_rnd_project_charge.py` |
|  | `d2f4a6c8e0b1` | `c9e1f3a5b7d8` | Applications become products of type 'application' (one master, one form). | `d2f4a6c8e0b1_applications_into_products.py` |
|  | `d2f7b9c4e8a1` | `c7e1a3f9d2b5` | Order Projects move from Sales to Project Management (2026-10-23). | `d2f7b9c4e8a1_order_projects_into_pm.py` |
|  | `d3f8b2e6a9c1` | `c7e2a9d4b1f8` | Material Issue line: "Name on DC" (owner, 2026-11-13) - the item's name as on the vendor's bill, | `d3f8b2e6a9c1_issue_line_dc_name.py` |
|  | `d4e8a2c6b1f9` | `c3b9e5a1f7d4` | Before-PO receipt: vendor invoice date (owner, 2026-11-06) - the bill's date next to its number, | `d4e8a2c6b1f9_pre_po_receipt_invoice_date.py` |
|  | `d4f8b2c6e913` | `c6d2e8a4f190` | Store job work: the processed item expected back on a job-work challan | `d4f8b2c6e913_store_job_work_output_item.py` |
|  | `d5b9e2c7a4f1` | `a7e3c9d1f5b8` | R&D 'Improvement of existing product' names the existing project (machine). | `d5b9e2c7a4f1_rnd_project_improves_existing_machine.py` |
|  | `d5f1b7a3c9e2` | `c7e3a9d1f2b4` | Matrix cleanup (2026-11-03): screens that rode on another tab's permission became their own features | `d5f1b7a3c9e2_matrix_cleanup_new_features.py` |
|  | `d5f7b9c1e3a2` | `c4e8a1d3f5b7` | HR employee record: full Aadhaar number and family members (owner, 2026-12-03) | `d5f7b9c1e3a2_hr_profile_aadhaar_family.py` |
|  | `d6f1b3a5c7e9` | `b7e2d4f6a8c1` | R&D tasks on past machines of All Projects (owner, 2026-11-17: every project shows | `d6f1b3a5c7e9_rnd_tasks_on_past_machines.py` |
|  | `d7a1c5e93b20` | `b4e8d2f61c97` | PM: sub-tasks inside a milestone task — pm_task_subtasks.parent_id. | `d7a1c5e93b20_pm_subtask_parent.py` |
|  | `d7a2c5e9b1f4` | `c9e4a7d1f3b8` | Product codes = running number per type; only three product types. | `d7a2c5e9b1f4_product_codes_per_type.py` |
|  | `d7a3c9e1f548` | `c4e8a2f6b913` | Sales: Order Projects (OP-YYYY-NNN) — the execution project of a confirmed | `d7a3c9e1f548_sales_order_projects.py` |
|  | `d7f2a4c8e1b5` | `b6e2d8f4a1c7` | Before-PO receipt files (invoice / challan) and p2p_rfqs.source. | `d7f2a4c8e1b5_pre_po_receipt_attachments_rfq_source.py` |
|  | `d8a4f6b2c0e7` | `c4e8a2f6b1d3` | HR Org Chart: positions, position holders, reporting changes, org change log, snapshots | `d8a4f6b2c0e7_hr_org_chart_positions_snapshots.py` |
|  | `d8f0b2c4e6a8` | `c6e8a0b2d4f7` | Stored labels: "buyer" is now called "purchaser" (owner, 2026-12-02) | `d8f0b2c4e6a8_buyer_labels_to_purchaser.py` |
|  | `ddd3283b1071` | `574fa59bee73` | MM: GRN gate entry + vendor document fields, blind receipt (invoice qty), | `ddd3283b1071_mm_grn_gate_entry_serials_bins.py` |
|  | `e0014b8d8be4` | `d7a3e5b9c1f4` | HR: Attendance ID per biometric machine (owner, 2026-12-08). | `e0014b8d8be4_hr_biometric_codes.py` |
|  | `e1a3c5e7f9b1` | `d8f0b2c4e6a8` | RFQ vendor email as edited on the RFQ form: rfqs.mail_subject, rfqs.mail_intro (owner, 2026-12-03) | `e1a3c5e7f9b1_rfq_mail_subject_intro.py` |
|  | `e2a7c5b9d1f3` | `d1f6b4a8c3e5` | Milestones on an R&D requirement. | `e2a7c5b9d1f3_rnd_requirement_milestones.py` |
|  | `e2b4d6f8a0c3` | `d1f3a5c7e9b2` | Purchase orders: the two terms pages sent behind the Tally PO, and when the PO was mailed to the vendor | `e2b4d6f8a0c3_po_terms_pages.py` |
|  | `e2c9a4b7d351` | `d7a1c5e93b20` | HR dynamic workforce form: contractor details, contract period, portal | `e2c9a4b7d351_hr_dynamic_workforce_form.py` |
|  | `e33654e2b478` | `6c15dcfd5695` | SD: customer master (PAN, GST state, ship-to / consignee addresses), quotation | `e33654e2b478_sd_bp_master_quotation_status_proforma.py` |
|  | `e3a9c1f7b2d4` | `d7f2a4c8e1b5` | Finance budget linked to a Project Management project. | `e3a9c1f7b2d4_pm_project_finance_budget.py` |
|  | `e3b9f2a6c814` | `b8e4c1d6f372` | PM: more than one responsible person on a milestone — | `e3b9f2a6c814_pm_milestone_co_owners.py` |
|  | `e46e81bc28ca` | `ddd3283b1071` | PP wave 2 (2026-10-14): BOM validity + change number + item categories | `e46e81bc28ca_pp_bom_validity_routing_keys_gauges.py` |
|  | `e4b9a2c7d1f3` | `c8d2f6a1e9b3` | Idempotency keys for saves: a save retried after a network failure is not saved twice. | `e4b9a2c7d1f3_idempotency_records.py` |
|  | `e4b9d2f7a1c3` | `d3f8b2e6a9c1` | Item Master: needs_review (owner, 2026-11-14) - an item added from the Before-PO | `e4b9d2f7a1c3_store_item_needs_review.py` |
|  | `e5a1c8d3f7b2` | `d2f7b9c4e8a1` | Vendor 'Referred by' (employee / external / direct) + creator backfill. | `e5a1c8d3f7b2_vendor_referred_by.py` |
|  | `e5a1c9d3f7b2` | `c8f2a5d3e7b1` | R&D Technical Offer: maker-checker + revision requests (2026-10-22). | `e5a1c9d3f7b2_rnd_technical_offer_approval.py` |
|  | `e5a7c9e1d3f6` | `d2f4a6c8e0b1` | Country prices: a price record may apply to every customer in one country. | `e5a7c9e1d3f6_price_condition_country.py` |
|  | `e5b1d7c3a9f2` | `a9d3f5b7c1e2` | Purchase requisition lines carry their own buyer. | `e5b1d7c3a9f2_p2p_line_buyer.py` |
|  | `e5b1f7c3a924` | `c3d9e7a1b452` | Quality: link inspection calls and inspection lots to the Order Project | `e5b1f7c3a924_quality_order_project_links.py` |
|  | `e6a8c0d2f4b9` | `d5f7b9c1e3a2` | HR Add Employee form rework (owner, 2026-12-04) | `e6a8c0d2f4b9_hr_employee_form_rework.py` |
|  | `e6b4d2a8c1f9` | `f3a8c1d5e7b2` | Product Management: seed the finished products published on premnathrail.com (2026-10-13). | `e6b4d2a8c1f9_seed_website_products.py` |
|  | `e6f1a3c8b2d5` | `d4e8a2c6b1f9` | Item Master: the item's own name at each unit / plant (owner, 2026-11-07). | `e6f1a3c8b2d5_store_item_unit_names.py` |
|  | `e7a3c9d1f582` | `d4f8b2c6e913` | Roles: notification subscriptions (roles.notification_events) — which | `e7a3c9d1f582_role_notification_events.py` |
|  | `e9c4b2a7d1f6` | `d5f1b7a3c9e2` | Department "Ongoing Projects" rows removed (2026-11-03): a role (or user extra grants) that held a | `e9c4b2a7d1f6_ongoing_projects_wildcards_to_pm_tasks.py` |
|  | `f1a7c3e9b2d4` | `e4b9a2c7d1f3` | Sales order category: New Project / Service / Rental, asked first on a new order. | `f1a7c3e9b2d4_sales_order_category.py` |
|  | `f1a7c3e9b5d2` | `b7d3f1a9c5e8` | Built-in role presets removed (owner, 2026-11-03): the seeded per-module "<Module> – Full Access" / | `f1a7c3e9b5d2_remove_builtin_role_presets.py` |
|  | `f1b6d3a8c472` | `e7a3c9d1f582` | Roles: assign-to rules (roles.assignee_rules) — who a role's members may | `f1b6d3a8c472_role_assignee_rules.py` |
|  | `f1c8a4e6b2d9` | `d5b9e2c7a4f1` | CRM customer engagements (meetings, calls, visits, discussions) on an organization. | `f1c8a4e6b2d9_crm_customer_engagements.py` |
|  | `f2a6c8e0d4b1` | `293359aef091` | HR travel - departure/return time + attachments (owner, 2026-12-04) | `f2a6c8e0d4b1_hr_travel_times_attachments.py` |
|  | `f2b4d6f8a0c3` | `e1a3c5e7f9b1` | Accounts users come from Role & Permissions (owner, 2026-12-03) | `f2b4d6f8a0c3_accounts_users_by_permission.py` |
|  | `f2b7d4a9c3e1` | `e6f1a3c8b2d5` | Before-PO receipt: delivery challan date (owner, 2026-11-07) - the challan's date next to its number, | `f2b7d4a9c3e1_pre_po_receipt_challan_date.py` |
|  | `f2c8a4d6b913` | `e5b1f7c3a924` | Store: link stock reservations and material issues to the Order Project | `f2c8a4d6b913_store_order_project_links.py` |
|  | `f3a7c9e1b5d2` | `d6f1b3a5c7e9` | CRM quotations can belong to a tender (price bid) as well as an inquiry: crm_quotations | `f3a7c9e1b5d2_crm_quotations_tender_parent.py` |
|  | `f3a8c1d5e7b2` | `b7d3f1a9c2e4` | Organization: users.department_id — department membership by key (2026-10-13). | `f3a8c1d5e7b2_user_department_fk.py` |
|  | `f3b5d7e9a1c2` | `e2a4c6e8f0b1` | add p2p_request_po_approvers (PO approvers picked per PR) | `f3b5d7e9a1c2_add_p2p_request_po_approvers.py` |
|  | `f3b7d1a9c5e2` | `e5a1c9d3f7b2` | Finance: supporting documents (voucher proof) on purchase invoices, debit / | `f3b7d1a9c5e2_finance_attachments.py` |
|  | `f3b8c2d6a9e1` | `e0014b8d8be4` | HR: attendance, punches, corrections, overtime, roster and leave belong to the | `f3b8c2d6a9e1_hr_time_on_record.py` |
|  | `f3b8d6c1a9e4` | `e2a7c5b9d1f3` | Customer scope (Domestic / International) and international tax fields. | `f3b8d6c1a9e4_crm_org_scope.py` |
|  | `f3c5e7a9b1d4` | `e2b4d6f8a0c3` | CRM documents: R&D files shared with the BD team | `f3c5e7a9b1d4_crm_doc_shared_with_bd.py` |
|  | `f4b92c6a05de` | `5750cffe0886` | MM standards (2026-10-13): PO item categories, service entry sheets, GRN | `f4b92c6a05de_mm_item_categories_service_entries_line_match.py` |
|  | `f5b1d8c3a926` | `e2c9a4b7d351` | HR employee documents: files for employees without a portal account | `f5b1d8c3a926_hr_employee_documents_upload.py` |
|  | `f6b8d0a2c4e7` | `b30482f9e048` | Inquiry status 'Qualified' renamed to 'Qualified Inquiry' (owner, 2026-10-28). | `f6b8d0a2c4e7_rename_qualified_inquiry_status.py` |
|  | `f6c2a8d4e1b9` | `e3a9c1f7b2d4` | Vehicle builds take their Order Project vehicle number (PEW-80/01). | `f6c2a8d4e1b9_rrv_builds_take_project_number.py` |
|  | `ffa8e3c9cc68` | `cfbe9f919704` | CO: KP06 cost-centre plan versions + lines, KL01/KP26 activity rates, | `ffa8e3c9cc68_co_planning_activity_allocation_overhead.py` |
| 2026-07-29 | `6f8a8c6a60c7` | `ea1db0867f03` | extend user model with remote-parity columns | `6f8a8c6a60c7_extend_user_model_with_remote_parity_.py` |
| 2026-07-29 | `ea1db0867f03` |  | baseline | `ea1db0867f03_baseline.py` |
| 2026-07-30 | `96f882353283` | `6f8a8c6a60c7` | add purchase requisitions module | `96f882353283_add_purchase_requisitions.py` |
| 2026-07-30 | `9b88ecb3688b` | `96f882353283` | remove material pricing fields | `9b88ecb3688b_remove_material_pricing.py` |
| 2026-08-01 | `c4d8f2a91b6e` | `9b88ecb3688b` | repair crm_activities schema drift and add action_plan | `c4d8f2a91b6e_repair_crm_activities_schema_drift.py` |
| 2026-08-03 | `a1c3e7f92b48` | `c4d8f2a91b6e` | add feedback table | `a1c3e7f92b48_add_feedback.py` |
| 2026-08-04 | `d3f6b1c9a2e4` | `a1c3e7f92b48` | add activity_date to crm_activities | `d3f6b1c9a2e4_add_activity_date_to_crm_activities.py` |
| 2026-08-04 | `e7a2c4d8f1b6` | `d3f6b1c9a2e4` | add mom_items to crm_activities | `e7a2c4d8f1b6_add_mom_items_to_crm_activities.py` |
| 2026-08-04 | `f4b8d2e6c9a1` | `e7a2c4d8f1b6` | add contact_ids to crm_activities | `f4b8d2e6c9a1_add_contact_ids_to_crm_activities.py` |
| 2026-08-05 | `a2d5e8f1c3b7` | `c9d4f7b2e8a1` | add remarks to purchase requisition items | `a2d5e8f1c3b7_add_pr_item_remarks.py` |
| 2026-08-05 | `b7c1e5a9d3f2` | `f4b8d2e6c9a1` | add service material attachments | `b7c1e5a9d3f2_add_service_material_attachments.py` |
| 2026-08-05 | `c9d4f7b2e8a1` | `b7c1e5a9d3f2` | drop unused service material columns (supplier, availability) | `c9d4f7b2e8a1_drop_unused_service_material_columns.py` |
| 2026-08-05 | `d8e4b2f6a9c1` | `a2d5e8f1c3b7` | add crm activity attachments | `d8e4b2f6a9c1_add_crm_activity_attachments.py` |
| 2026-08-07 | `e1f6a3c9b2d4` | `d8e4b2f6a9c1` | add priority, required_by_date, purchase_reason to purchase requisitions | `e1f6a3c9b2d4_add_pr_priority_required_by_reason.py` |
| 2026-08-12 | `a5d2f8c1e4b7` | `f2a7c5e9d1b3` | make attachment share user_id nullable, add department/designation columns | `a5d2f8c1e4b7_add_department_designation_shares.py` |
| 2026-08-12 | `f2a7c5e9d1b3` | `e1f6a3c9b2d4` | add is_private + attachment shares for project attachments | `f2a7c5e9d1b3_add_private_project_attachments.py` |
| 2026-08-13 | `c3d9a1f6b8e2` | `a5d2f8c1e4b7` | add standalone purchase requisition (pr_requests) tables | `c3d9a1f6b8e2_add_pr_requests.py` |
| 2026-08-14 | `d4e8b2c7a913` | `c3d9a1f6b8e2` | add item_id to pr_request_attachments (per-item attachments) | `d4e8b2c7a913_add_pr_request_attachment_item_id.py` |
| 2026-08-14 | `e7c1a9d4f256` | `d4e8b2c7a913` | add category/requirement type/approver to purchase_requisitions (SR-raised PRs) | `e7c1a9d4f256_add_pr_category_requirement_approver.py` |
| 2026-08-14 | `f9a3c6e1b8d4` | `e7c1a9d4f256` | add model_number/estimated_budget/reason to erp_service_materials | `f9a3c6e1b8d4_add_material_model_budget_reason.py` |
| 2026-08-17 | `a3c7d9e5f1b6` | `f2a6b8c4d0e5` | add modules table (display-metadata registry, admin extension Phase 1) + seed existing app keys | `a3c7d9e5f1b6_add_modules_registry.py` |
| 2026-08-17 | `a4b1e6c8d2f3` | `f9a3c6e1b8d4` | rename standalone purchase requisition (pr_requests) tables/columns to p2p_requests | `a4b1e6c8d2f3_rename_pr_requests_to_p2p_requests.py` |
| 2026-08-17 | `b4d8e0f6a2c7` | `a3c7d9e5f1b6` | add HR profile fields to users (reporting_manager_id, date_of_joining) + seed hr module | `b4d8e0f6a2c7_add_hr_profile_fields.py` |
| 2026-08-17 | `b7c2f4d9e1a6` | `a4b1e6c8d2f3` | restructure p2p_request_items columns to item description/make/part code/uom/qty/project-inhouse/category/ship | `b7c2f4d9e1a6_p2p_item_columns.py` |
| 2026-08-17 | `c5e9f1a7b3d8` | `b4d8e0f6a2c7` | add engineering_documents table (shared Design/Electrical/Fluids/R&D document repository) + seed design module | `c5e9f1a7b3d8_add_engineering_documents.py` |
| 2026-08-17 | `c8d3e5f1a7b2` | `b7c2f4d9e1a6` | add vendors table (shared master: Purchase transactional + Vendor Development qualification) | `c8d3e5f1a7b2_add_vendors_table.py` |
| 2026-08-17 | `d6f0a2b8c4e9` | `c5e9f1a7b3d8` | add electrical_work_orders table + seed electrical module | `d6f0a2b8c4e9_add_electrical_work_orders.py` |
| 2026-08-17 | `d9e4f6a2b8c3` | `c8d3e5f1a7b2` | add p2p_purchase_orders and p2p_purchase_order_items tables | `d9e4f6a2b8c3_add_p2p_purchase_orders.py` |
| 2026-08-17 | `e1f5a7b3c9d4` | `d9e4f6a2b8c3` | add store module tables: store_locations, stock_items, stock_balances, stock_transactions | `e1f5a7b3c9d4_add_store_module_tables.py` |
| 2026-08-17 | `f2a6b8c4d0e5` | `e1f5a7b3c9d4` | add stock_item_id link to p2p_request_items (Purchase GRN -> Store integration) | `f2a6b8c4d0e5_add_stock_item_link_to_p2p_items.py` |
| 2026-08-19 | `e7a1b9c5d2f4` | `d6f0a2b8c4e9` | add rfqs + rfq_attachments tables | `e7a1b9c5d2f4_add_rfq_tables.py` |
| 2026-08-21 | `ba8c1f32d2d3` | `e7a1b9c5d2f4` | add quotation details and line items | `ba8c1f32d2d3_add_quotation_details_and_line_items.py` |
| 2026-08-24 | `a1c3d9f7e2b4` | `ba8c1f32d2d3` | add subject to crm_activities | `a1c3d9f7e2b4_add_subject_to_crm_activities.py` |
| 2026-08-24 | `c7e4a2f91b6d` | `a1c3d9f7e2b4` | add is_department_head to users | `c7e4a2f91b6d_add_is_department_head_to_users.py` |
| 2026-08-24 | `d3f6b8a2c1e9` | `c7e4a2f91b6d` | add is_project_head and is_plant_head to users | `d3f6b8a2c1e9_add_project_plant_head_to_users.py` |
| 2026-08-24 | `e1a9c4d7f3b2` | `d3f6b8a2c1e9` | add project/plant head approval fields to p2p_requests | `e1a9c4d7f3b2_add_multi_head_approval_to_p2p_requests.py` |
| 2026-08-24 | `f4b7d2e8a9c1` | `e1a9c4d7f3b2` | add per-role approval comments to p2p_requests | `f4b7d2e8a9c1_add_approval_comments_to_p2p_requests.py` |
| 2026-08-25 | `a1c5e8d3f7b2` | `f4b7d2e8a9c1` | add gst_type to crm_quotations | `a1c5e8d3f7b2_add_gst_type_to_crm_quotations.py` |
| 2026-08-25 | `b2f5d8a1c6e3` | `a7c9e2f4b6d1` | add project_details to crm_inquiries | `b2f5d8a1c6e3_add_project_details_to_crm_inquiries.py` |
| 2026-08-25 | `c3d7e9a2f5b8` | `b2f5d8a1c6e3` | add discount, discount_type, quote_conditions to crm_quotations | `c3d7e9a2f5b8_add_discount_conditions_to_crm_quotations.py` |
| 2026-08-25 | `d4e8f1a3b6c9` | `c3d7e9a2f5b8` | add crm_products and crm_payment_terms tables | `d4e8f1a3b6c9_add_crm_products_and_payment_terms.py` |
| 2026-08-26 | `a1b2c3d4e5f6` | `d4e8f1a3b6c9` | add quot_number_base to crm_quotations | `a1b2c3d4e5f6_add_quot_number_base_to_quotations.py` |
| 2026-08-26 | `b2c3d4e5f6a7` | `a1b2c3d4e5f6` | add technical offer request fields to crm_inquiries and crm_tenders | `b2c3d4e5f6a7_add_technical_offer_request_fields.py` |
| 2026-08-27 | `c4d5e6f7a8b9` | `b2c3d4e5f6a7` | add technical offer number/date fields to crm_quotations | `c4d5e6f7a8b9_add_technical_offer_fields_to_quotations.py` |
| 2026-08-31 | `1a5662abf9e6` | `7194d06da32c` | add org_code to crm_organizations | `1a5662abf9e6_add_org_code_to_crm_organizations.py` |
| 2026-08-31 | `7194d06da32c` | `c4d5e6f7a8b9` | add vendor quotations and PO-draft pipeline stages | `7194d06da32c_add_vendor_quotations_and_po_draft_pipeline.py` |
| 2026-09-01 | `5ff1b53842a1` | `6322bc0e7ac7` | add items table | `5ff1b53842a1_add_items_table.py` |
| 2026-09-01 | `6322bc0e7ac7` | `fa07f572e8d9` | add supplier_group column to vendors | `6322bc0e7ac7_add_supplier_group_to_vendors.py` |
| 2026-09-01 | `a8c2e4f6d0b1` | `f6b8d0a2c4e6` | add branch_id to users (auto-linked from Azure officeLocation) | `a8c2e4f6d0b1_add_branch_id_to_users.py` |
| 2026-09-01 | `b3d5f7a9c1e2` | `a8c2e4f6d0b1` | add secondary_head_user_id to departments | `b3d5f7a9c1e2_add_secondary_head_to_departments.py` |
| 2026-09-01 | `b6f1c8a3d5e7` | `1a5662abf9e6` | add organization module tables: companies, branches, departments | `b6f1c8a3d5e7_add_organization_module_tables.py` |
| 2026-09-01 | `c1e3a5f7d9b2` | `b6f1c8a3d5e7` | add office_location to users (Azure AD officeLocation) | `c1e3a5f7d9b2_add_office_location_to_users.py` |
| 2026-09-01 | `c4e6a8b0d2f3` | `b3d5f7a9c1e2` | drop is_active from departments (status column not needed) | `c4e6a8b0d2f3_drop_is_active_from_departments.py` |
| 2026-09-01 | `d2f4b6a8e0c3` | `c1e3a5f7d9b2` | add company master fields (ERPNext Company-doctype style) | `d2f4b6a8e0c3_add_company_master_fields.py` |
| 2026-09-01 | `d5f7b9c1e3a4` | `c4e6a8b0d2f3` | drop is_active from branches (status column not needed) | `d5f7b9c1e3a4_drop_is_active_from_branches.py` |
| 2026-09-01 | `e5a7c9b1f3d4` | `d2f4b6a8e0c3` | drop unused company fields: code, is_group, default_holiday_list, default_letter_head | `e5a7c9b1f3d4_drop_unused_company_fields.py` |
| 2026-09-01 | `e7a9c1b3d5f6` | `d5f7b9c1e3a4` | add manufacturing module tables: materials, boms, bom_items, work_orders, stock_entries | `e7a9c1b3d5f6_add_manufacturing_module_tables.py` |
| 2026-09-01 | `f6b8d0a2c4e6` | `e5a7c9b1f3d4` | drop parent_company from companies | `f6b8d0a2c4e6_drop_parent_company_from_companies.py` |
| 2026-09-01 | `fa07f572e8d9` | `e7a9c1b3d5f6` | add p2p supplier quick-create fields to vendors | `fa07f572e8d9_add_p2p_supplier_fields_to_vendors.py` |
| 2026-09-02 | `28f1795d8875` | `ae4ebdb39302` | p2p category rework fields | `28f1795d8875_p2p_category_rework_fields.py` |
| 2026-09-02 | `9baa7b342e68` | `5ff1b53842a1` | expand item master fields | `9baa7b342e68_expand_item_master_fields.py` |
| 2026-09-02 | `ae4ebdb39302` | `9baa7b342e68` | add vendor pan | `ae4ebdb39302_add_vendor_pan.py` |
| 2026-09-03 | `b7c3f9a1d2e4` | `28f1795d8875` | unify manufacturing materials into shared item master | `b7c3f9a1d2e4_unify_manufacturing_materials_into_items.py` |
| 2026-09-03 | `c2a6e8f4b1d9` | `b7c3f9a1d2e4` | link p2p request/PO items to shared item master | `c2a6e8f4b1d9_link_p2p_items_to_item_master.py` |
| 2026-09-03 | `d3f8a1c6b2e7` | `c2a6e8f4b1d9` | rename rfqs.ld_clause to late_delivery_clause | `d3f8a1c6b2e7_rename_rfq_ld_clause.py` |
| 2026-09-04 | `a9c2e5f8d1b3` | `d3f8a1c6b2e7` | add asset management module tables: asset_categories, asset_locations, assets, asset_events | `a9c2e5f8d1b3_add_asset_management_module_tables.py` |
| 2026-09-04 | `b1d4f7a9e2c5` | `a9c2e5f8d1b3` | simplify asset register form: add item_code/asset_type/location_text, relax required columns on assets | `b1d4f7a9e2c5_simplify_asset_register_form.py` |
| 2026-09-04 | `c3e6a8b1d9f2` | `b1d4f7a9e2c5` | add l1_vendor_name/l1_vendor_contact to rfqs | `c3e6a8b1d9f2_add_l1_vendor_fields_to_rfq.py` |
| 2026-09-04 | `d4f7b0c3e6a9` | `c3e6a8b1d9f2` | move l1_vendor fields from rfqs to per-tier vendor_name/vendor_contact on rfq_attachments | `d4f7b0c3e6a9_move_vendor_fields_to_rfq_attachments.py` |
| 2026-09-05 | `a6b3d9e1c4f7` | `d4f7b0c3e6a9` | drop organization company entity: company_id from branches/departments, drop companies table | `a6b3d9e1c4f7_drop_organization_company.py` |
| 2026-09-05 | `b8e2f4a6c1d9` | `a6b3d9e1c4f7` | migrate purchase_requisitions data into p2p_requests and drop the purchase module's tables | `b8e2f4a6c1d9_migrate_purchase_requisitions_to_p2p.py` |
| 2026-09-05 | `c6d8f1a3b5e7` | `b8e2f4a6c1d9` | expand stock_items table fields | `c6d8f1a3b5e7_expand_stock_item_fields.py` |
| 2026-09-05 | `d1e3f5a7b9c2` | `c6d8f1a3b5e7` | drop item master and stock ledger tables | `d1e3f5a7b9c2_drop_item_master_and_stock_tables.py` |
| 2026-09-07 | `053a62eb41e3` | `d1e3f5a7b9c2` | add po document fields | `053a62eb41e3_add_po_document_fields.py` |
| 2026-09-07 | `3827c9b60917` | `053a62eb41e3` | drop detailed_requirement from crm_inquiries | `3827c9b60917_drop_detailed_requirement_from_inquiry.py` |
| 2026-09-07 | `bfa7f72cc784` | `3827c9b60917` | drop unit from crm_inquiries | `bfa7f72cc784_drop_unit_from_inquiry.py` |
| 2026-09-08 | `7a2f9c4e1b6d` | `bfa7f72cc784` | add user_sessions table | `7a2f9c4e1b6d_add_user_sessions_table.py` |
| 2026-09-08 | `9c3d5f7a1e2b` | `7a2f9c4e1b6d` | add p2p goods receipt tables | `9c3d5f7a1e2b_add_p2p_goods_receipt_tables.py` |
| 2026-09-09 | `0341293a0ba6` | `0758f489c867` | add lead_source, priority, bd_owner to crm tenders | `0341293a0ba6_add_lead_source_priority_bd_owner_to_tenders.py` |
| 2026-09-09 | `0758f489c867` | `da6baf65c39d` | add crm product categories catalog | `0758f489c867_add_crm_product_categories.py` |
| 2026-09-09 | `81646567ab2b` | `9c3d5f7a1e2b` | add additional phones/emails to crm organizations | `81646567ab2b_add_additional_phones_emails_to_organizations.py` |
| 2026-09-09 | `c3a9e5f21d47` | `0341293a0ba6` | add case-insensitive unique index on crm_organizations.name (live rows only) | `c3a9e5f21d47_add_unique_org_name_index.py` |
| 2026-09-09 | `c57afa1b908f` | `d7f1a4c8e932` | add crm inquiry line items | `c57afa1b908f_add_crm_inquiry_line_items.py` |
| 2026-09-09 | `d7f1a4c8e932` | `c3a9e5f21d47` | add unique index on crm_products (name, model_number) for live rows | `d7f1a4c8e932_add_unique_product_name_model_index.py` |
| 2026-09-09 | `da6baf65c39d` | `81646567ab2b` | add additional mobiles/emails to crm org contacts | `da6baf65c39d_add_additional_mobiles_emails_to_org_contacts.py` |
| 2026-09-12 | `a1e6c8b3d5f9` | `c57afa1b908f` | add shared_via_tor to crm documents | `a1e6c8b3d5f9_add_shared_via_tor_to_crm_documents.py` |
| 2026-09-12 | `ae88c635814e` | `a1e6c8b3d5f9` | drop dead legacy tables | `ae88c635814e_drop_dead_legacy_tables.py` |
| 2026-09-14 | `e8138b471609` | `ae88c635814e` | add current_status_note to crm inquiries and tenders | `e8138b471609_add_current_status_note_to_inquiry_and_tender.py` |
| 2026-09-15 | `b3d9f1a7c5e2` | `e8138b471609` | add PO approver and rejecter names to p2p_requests | `b3d9f1a7c5e2_add_po_approver_and_rejecter_names_to_p2p_requests.py` |
| 2026-09-17 | `b3c9f1d47e20` | `e5a1c7d93f42` | widen erp_service_requests.issue_title to text | `b3c9f1d47e20_widen_service_request_issue_title.py` |
| 2026-09-17 | `c2f7a4b9e310` | `b3d9f1a7c5e2` | backfill CRM follow-ups/documents orphaned by an earlier delete | `c2f7a4b9e310_backfill_crm_orphan_followups.py` |
| 2026-09-17 | `d8a1c3e5f7b9` | `c2f7a4b9e310` | drop hr/design/electrical from the modules registry | `d8a1c3e5f7b9_drop_unbuilt_modules_from_registry.py` |
| 2026-09-17 | `e5a1c7d93f42` | `d8a1c3e5f7b9` | drop the CRM workflow tables no UI ever reached | `e5a1c7d93f42_drop_unused_crm_workflow_tables.py` |
| 2026-09-22 | `c7d9e1b3f5a8` | `b3c9f1d47e20` | add additional_head_user_ids to departments (support more than 2 heads) | `c7d9e1b3f5a8_add_additional_department_heads.py` |
| 2026-09-22 | `d8e0f2c4a6b9` | `c7d9e1b3f5a8` | expand branches (plants) with company link, status, manager, defaults | `d8e0f2c4a6b9_expand_plant_fields.py` |
| 2026-09-23 | `a1c3e5f7b9d2` | `d8e0f2c4a6b9` | expand company master with legal/tax/branding/defaults fields and add | `a1c3e5f7b9d2_expand_company_master.py` |
| 2026-09-23 | `b2d4f6a8c0e3` | `a1c3e5f7b9d2` | expand branch (plant) master with address/user/document lists, a new cost | `b2d4f6a8c0e3_expand_branch_master.py` |
| 2026-09-23 | `c3e5a7b9d1f4` | `b2d4f6a8c0e3` | add user_documents table | `c3e5a7b9d1f4_add_user_documents.py` |
| 2026-09-23 | `d4f6b8a0c2e5` | `c3e5a7b9d1f4` | add granular_permissions and data_access_scopes to users | `d4f6b8a0c2e5_add_granular_permissions.py` |
| 2026-09-23 | `e6a8c0d2f4b7` | `d4f6b8a0c2e5` | expand audit_logs with module/branch/status/reason classification and | `e6a8c0d2f4b7_expand_audit_log.py` |
| 2026-09-23 | `f7b9d1e3a5c8` | `e6a8c0d2f4b7` | add api_source to audit_logs | `f7b9d1e3a5c8_add_audit_log_api_source.py` |
| 2026-09-24 | `101e320829cb` | `180186fddf01` | add store stock ledger and balances | `101e320829cb_add_store_stock_ledger.py` |
| 2026-09-24 | `180186fddf01` | `f7b9d1e3a5c8` | add store item master, categories, and bins | `180186fddf01_add_store_item_master_and_bins.py` |
| 2026-09-24 | `3efe4570e8bf` | `101e320829cb` | add store material issue and material return | `3efe4570e8bf_add_store_material_issue_and_return.py` |
| 2026-09-24 | `4e0a5e85cfb5` | `3efe4570e8bf` | add store stock transfer and adjustment | `4e0a5e85cfb5_add_store_stock_transfer_and_adjustment.py` |
| 2026-09-24 | `d1f9f0541e2a` | `4e0a5e85cfb5` | add store stock reservation | `d1f9f0541e2a_add_store_stock_reservation.py` |
| 2026-09-25 | `1224c89b0740` | `1da47fa70f0e` | add quality module phase2 | `1224c89b0740_add_quality_module_phase2.py` |
| 2026-09-25 | `1da47fa70f0e` | `d1f9f0541e2a` | add quality module phase1 | `1da47fa70f0e_add_quality_module_phase1.py` |
| 2026-09-25 | `2d964a9b3fa4` | `820d29910012` | add project management phase1 | `2d964a9b3fa4_add_project_management_phase1.py` |
| 2026-09-25 | `51378ba59e9a` | `babf5e1cadcf` | add project management phase3 | `51378ba59e9a_add_project_management_phase3.py` |
| 2026-09-25 | `820d29910012` | `bc9bd9ce0076` | add quality module phase4 | `820d29910012_add_quality_module_phase4.py` |
| 2026-09-25 | `babf5e1cadcf` | `2d964a9b3fa4` | add project management phase2 | `babf5e1cadcf_add_project_management_phase2.py` |
| 2026-09-25 | `bc9bd9ce0076` | `1224c89b0740` | add quality module phase3 | `bc9bd9ce0076_add_quality_module_phase3.py` |
| 2026-09-25 | `f69e88802329` | `51378ba59e9a` | add project management phase4 | `f69e88802329_add_project_management_phase4.py` |
| 2026-09-26 | `9b3d7e1c4a52` | `f69e88802329` | add p2p item stock-issue fulfillment fields | `9b3d7e1c4a52_add_p2p_stock_issue_fulfillment.py` |
| 2026-09-26 | `a3b4c5d6e7f8` | `f2a3b4c5d6e7` | add accounts module phase 2 (ledger engine) | `a3b4c5d6e7f8_add_accounts_module_phase2.py` |
| 2026-09-26 | `b4c5d6e7f8a9` | `a3b4c5d6e7f8` | add accounts module phase 3 (accounts payable) | `b4c5d6e7f8a9_add_accounts_module_phase3.py` |
| 2026-09-26 | `c1a2b3d4e5f6` | `9b3d7e1c4a52` | drop api_keys table (feature removed — no real consumers, zero rows) | `c1a2b3d4e5f6_drop_api_keys_table.py` |
| 2026-09-26 | `c5d6e7f8a9b0` | `b4c5d6e7f8a9` | add accounts module phase 4 (accounts receivable) | `c5d6e7f8a9b0_add_accounts_module_phase4.py` |
| 2026-09-26 | `d6e7f8a9b0c1` | `c5d6e7f8a9b0` | add accounts module phase 5 (period closing) | `d6e7f8a9b0c1_add_accounts_module_phase5.py` |
| 2026-09-26 | `e1f2a3b4c5d6` | `c1a2b3d4e5f6` | add accounts module phase 1 (master data) | `e1f2a3b4c5d6_add_accounts_module_phase1.py` |
| 2026-09-26 | `e7f8a9b0c1d2` | `d6e7f8a9b0c1` | add accounts module phase 6 (cash management) | `e7f8a9b0c1d2_add_accounts_module_phase6.py` |
| 2026-09-26 | `f2a3b4c5d6e7` | `e1f2a3b4c5d6` | seed standard indian-manufacturing chart of accounts | `f2a3b4c5d6e7_seed_standard_chart_of_accounts.py` |
| 2026-09-28 | `a4c8f1d3b7e2` | `e7f8a9b0c1d2` | add bulk_import_ref to crm inquiries | `a4c8f1d3b7e2_add_bulk_import_ref_to_inquiry.py` |
| 2026-09-29 | `284fe3a833c2` | `b7d2e4f6a8c1` | add rnd module: projects, experiments, prototypes, feasibility | `284fe3a833c2_add_rnd_module_projects_experiments_prototypes.py` |
| 2026-09-29 | `a7c3e5f9b2d6` | `284fe3a833c2` | add HR & Administration module tables + seed module row, leave types and checklist templates | `a7c3e5f9b2d6_add_hr_administration_module.py` |
| 2026-09-29 | `a9691d4d422a` | `a7c3e5f9b2d6` | add rnd documents and prototype release-to-production tracking | `a9691d4d422a_add_rnd_documents_and_prototype_release.py` |
| 2026-09-29 | `b7d2e4f6a8c1` | `f3a5c7e9b1d4` | add production module (workstations, BOM + routing, work orders, time logs) | `b7d2e4f6a8c1_add_production_module.py` |
| 2026-09-29 | `c9d1e3f5a7b8` | `a4c8f1d3b7e2` | add plant_type, description, head_user_id to branches | `c9d1e3f5a7b8_add_plant_type_description_head_to_branches.py` |
| 2026-09-29 | `d0e2f4a6b8c1` | `c9d1e3f5a7b8` | add notifications_enabled to users | `d0e2f4a6b8c1_add_notifications_enabled_to_users.py` |
| 2026-09-29 | `d4f6a8c0e2b5` | `c5d7e9f1a3b6` | add design module (engineering document control: documents, revisions, files, ECNs, events) | `d4f6a8c0e2b5_add_design_module.py` |
| 2026-09-29 | `e1f3a5b7c9d2` | `d0e2f4a6b8c1` | add soft delete to quality records | `e1f3a5b7c9d2_add_soft_delete_to_quality_records.py` |
| 2026-09-29 | `f3a5c7e9b1d4` | `e1f3a5b7c9d2` | add approval status to stock adjustments | `f3a5c7e9b1d4_add_approval_status_to_stock_adjustments.py` |
| 2026-09-30 | `9b88b67d6fcb` | `b8e2d4f6a1c3` | add maintenance module (assets, requests, work orders + tasks / spares / | `9b88b67d6fcb_add_maintenance_module.py` |
| 2026-09-30 | `a7c9e1b3d5f0` | `9b88b67d6fcb` | add manager-role approval matrix for P2P | `a7c9e1b3d5f0_add_manager_role_approval_matrix.py` |
| 2026-09-30 | `b5d7f9a1c3e6` | `f1b3d5e7a9c2` | add store-stock snapshot to P2P request items | `b5d7f9a1c3e6_add_stock_snapshot_to_pr_items.py` |
| 2026-09-30 | `b8e2d4f6a1c3` | `e8b0c2d4f6a1` | add hydraulic & pneumatic module (systems, component master, circuits, BOM, | `b8e2d4f6a1c3_add_hydraulic_pneumatic_module.py` |
| 2026-09-30 | `c5d7e9f1a3b6` | `a9691d4d422a` | add store reservation link to production work order materials | `c5d7e9f1a3b6_add_reservation_to_work_order_materials.py` |
| 2026-09-30 | `e2a4c6e8f0b1` | `b5d7f9a1c3e6` | seed common Store item categories (codes feed auto item codes) | `e2a4c6e8f0b1_seed_common_store_item_categories.py` |
| 2026-09-30 | `e8b0c2d4f6a1` | `d4f6a8c0e2b5` | add electrical module (RRV electrical jobs, stages, BOM, panels, cables, | `e8b0c2d4f6a1_add_electrical_module.py` |
| 2026-09-30 | `f1b3d5e7a9c2` | `a7c9e1b3d5f0` | add production RRV builds (vehicle build record, stages, vehicle tests, rework orders, timeline) | `f1b3d5e7a9c2_add_production_rrv_builds.py` |
| 2026-10-01 | `a2b3c4d5e6f7` | `f3b5d7e9a1c2` | PO approval tracking columns (per-role stamps + director stamp) | `a2b3c4d5e6f7_po_approval_all_roles_required.py` |
| 2026-10-01 | `a96b01f8d752` | `a2b3c4d5e6f7` | Give every branch a default warehouse | `a96b01f8d752_backfill_branch_default_warehouses.py` |
| 2026-10-03 | `a1b2c3d4e5f7` | `f0a1b2c3d4e5` | Add photo to store items | `a1b2c3d4e5f7_store_item_photo.py` |
| 2026-10-03 | `c7d8e9f0a1b2` | `a96b01f8d752` | Add store_uoms master (user-editable UOM dropdown) | `c7d8e9f0a1b2_add_store_uoms.py` |
| 2026-10-03 | `d8e9f0a1b2c3` | `c7d8e9f0a1b2` | Item types -> Material/Service/Asset/Consumable/Tool & Equipment; categories per type | `d8e9f0a1b2c3_item_types_and_type_categories.py` |
| 2026-10-03 | `e9f0a1b2c3d4` | `d8e9f0a1b2c3` | Move items off the old store categories onto the standard per-type ones | `e9f0a1b2c3d4_map_old_store_categories.py` |
| 2026-10-03 | `f0a1b2c3d4e5` | `e9f0a1b2c3d4` | Add store_item_types master (editable Item Type dropdown) | `f0a1b2c3d4e5_add_store_item_types.py` |
| 2026-10-05 | `a2b3c4d5e6f8` | `f1a2b3c4d5e7` | Material issue vendor name | `a2b3c4d5e6f8_issue_vendor_name.py` |
| 2026-10-05 | `b2c3d4e5f6a8` | `a1b2c3d4e5f7` | Store configurable doc types, material return approval, quarantine bucket | `b2c3d4e5f6a8_store_doc_types_return_approval.py` |
| 2026-10-05 | `b3c4d5e6f7a9` | `a2b3c4d5e6f8` | Material issue expected return date | `b3c4d5e6f7a9_issue_expected_return_date.py` |
| 2026-10-05 | `c3d4e5f6a7b9` | `b2c3d4e5f6a8` | Store settings key/value table (adjustment approvers) | `c3d4e5f6a7b9_store_settings.py` |
| 2026-10-05 | `c7d8e9f0a1b3` | `b3c4d5e6f7a9` | Drop department heads posted in another unit | `c7d8e9f0a1b3_department_heads_same_unit.py` |
| 2026-10-05 | `d4e5f6a7b8c0` | `c3d4e5f6a7b9` | Store category: part_code_mode (off / optional / required) | `d4e5f6a7b8c0_category_part_code_mode.py` |
| 2026-10-05 | `e5f6a7b8c9d1` | `d4e5f6a7b8c0` | Store stock transactions: vendor_name | `e5f6a7b8c9d1_stock_txn_vendor_name.py` |
| 2026-10-05 | `f1a2b3c4d5e7` | `e5f6a7b8c9d1` | Material issue challan number | `f1a2b3c4d5e7_issue_challan_number.py` |
| 2026-10-06 | `3b7d9e1f5a2c` | `e4a7c1d9b2f3` | design module phases 1-4: requests, BOMs, customer submissions, ECR, | `3b7d9e1f5a2c_design_module_phases.py` |
| 2026-10-06 | `4f7b2c9e1d58` | `9c4e2a7f1b36` | quality phase 2 — production & dispatch: first article inspections, | `4f7b2c9e1d58_quality_phase2_production_dispatch.py` |
| 2026-10-06 | `9c4e2a7f1b36` | `a8c3e5f7b9d1` | quality phase 1 — core inspection: stock types, item flags, characteristics, | `9c4e2a7f1b36_quality_phase1_core_inspection.py` |
| 2026-10-06 | `a7b8c9d0e1f2` | `f6a7b8c9d0e1` | Managed documents: generated Word drafts edited in Word Online | `a7b8c9d0e1f2_managed_documents.py` |
| 2026-10-06 | `a8c3e5f7b9d1` | `3b7d9e1f5a2c` | accounts standards upgrade — FY vouchers, groups, GST lines, vouchers, notes, assets, closing stock | `a8c3e5f7b9d1_accounts_standards_upgrade.py` |
| 2026-10-06 | `b6e3d8f1a4c7` | `d0e1f2a3b4c5` | Replace the MD approval flag with Partner | `b6e3d8f1a4c7_md_to_partner.py` |
| 2026-10-06 | `b8c9d0e1f2a3` | `a7b8c9d0e1f2` | Project Management: department milestones → plans → tasks workflow | `b8c9d0e1f2a3_pm_department_workflow.py` |
| 2026-10-06 | `c2d4e6f8a0b1` | `b6e3d8f1a4c7` | Project Management: drop the plan step — milestone → task flow | `c2d4e6f8a0b1_pm_milestone_task_flow.py` |
| 2026-10-06 | `c9d0e1f2a3b4` | `b8c9d0e1f2a3` | CRM follow-ups: mom_revision, so a Word MoM made from an older version of | `c9d0e1f2a3b4_crm_activity_mom_revision.py` |
| 2026-10-06 | `d0e1f2a3b4c5` | `c9d0e1f2a3b4` | ERP project letters: templated delivery documents | `d0e1f2a3b4c5_erp_letter_templates.py` |
| 2026-10-06 | `d4e5f6a7b8c9` | `c7d8e9f0a1b3` | Service request priority: Standard / Urgent | `d4e5f6a7b8c9_sr_priority_standard_urgent.py` |
| 2026-10-06 | `e4a7c1d9b2f3` | `c2d4e6f8a0b1` | CRM ↔ R&D channel: assignee, due date and response per Technical Offer Request | `e4a7c1d9b2f3_crm_rnd_requests.py` |
| 2026-10-06 | `e5f6a7b8c9d0` | `d4e5f6a7b8c9` | Service request: add service_type | `e5f6a7b8c9d0_sr_service_type.py` |
| 2026-10-06 | `e7c4a1b9d2f5` | `4f7b2c9e1d58` | maintenance phase 2: PM plans (+ checklist / spares kit), asset bill of | `e7c4a1b9d2f5_maintenance_phase2_pm_spares.py` |
| 2026-10-06 | `f6a7b8c9d0e1` | `e5f6a7b8c9d0` | ERP projects: free-form letters on company letterhead | `f6a7b8c9d0e1_erp_project_letters.py` |
| 2026-10-07 | `5d8a3c6e2f71` | `e7c4a1b9d2f5` | quality phase 3 — improvement: CAPA 8D (team, linked NCRs, actions), | `5d8a3c6e2f71_quality_phase3_improvement.py` |
| 2026-10-07 | `a6c2e8f4b1d9` | `f3a9c1e7b5d2` | Service request: add legacy_sr_number | `a6c2e8f4b1d9_sr_legacy_number.py` |
| 2026-10-07 | `b3d8f1a6c2e9` | `5d8a3c6e2f71` | module_settings: shared admin-tunable settings for every module | `b3d8f1a6c2e9_module_settings.py` |
| 2026-10-07 | `b4e7d2a9c6f1` | `a6c2e8f4b1d9` | Requirement Discussion: crm_requirement_comments — the shared CRM ↔ R&D | `b4e7d2a9c6f1_crm_requirement_discussion.py` |
| 2026-10-07 | `c5e8a2d4f7b1` | `b3d8f1a6c2e9` | sales module phase 1: sales orders (lines, delivery schedule, billing | `c5e8a2d4f7b1_add_sales_module_phase1.py` |
| 2026-10-07 | `c7d1e9a3f5b2` | `b4e7d2a9c6f1` | Procurement redesign: settings-based approvals, vendor master extension, | `c7d1e9a3f5b2_procurement_settings_vendors.py` |
| 2026-10-07 | `d4a7c9e1f3b6` | `c5e8a2d4f7b1` | store valuation foundation (Phase A): store_item_valuations, | `d4a7c9e1f3b6_store_valuation_foundation.py` |
| 2026-10-07 | `e7b2c4f9a1d3` | `d4a7c9e1f3b6` | sales review fixes: sales_order_schedules.ld_free_until (DP extension | `e7b2c4f9a1d3_sales_review_fixes.py` |
| 2026-10-07 | `f3a9c1e7b5d2` | `e7b2c4f9a1d3` | Service settings: machine approval columns on erp_projects | `f3a9c1e7b5d2_erp_settings_machine_approval.py` |
| 2026-10-08 | `a1d7e3c9f5b2` | `f3a9c2e7b5d1` | users.last_login_at + roles.data_scopes — columns the models declare | `a1d7e3c9f5b2_users_last_login_roles_data_scopes.py` |
| 2026-10-08 | `a4d8f2b6c9e1` | `f2c6e8a4b1d7` | Store: multi-line stock entry documents with attachments. | `a4d8f2b6c9e1_store_stock_entries.py` |
| 2026-10-08 | `a7e3c5d9b1f4` | `e8b2f4c6a1d3` | Project Management: milestone team + strict order, chat, time logs. | `a7e3c5d9b1f4_pm_milestone_team_sequence_chat.py` |
| 2026-10-08 | `a9d3e5f7b1c2` | `f4b8d2c6a1e9` | R&D projects: multiple project leads (lead_ids JSON list), backfilled | `a9d3e5f7b1c2_rnd_project_multiple_leads.py` |
| 2026-10-08 | `b4e6c8d0a2f3` | `a9d3e5f7b1c2` | R&D project tasks: leads assign work to project team members (assignees | `b4e6c8d0a2f3_rnd_project_tasks.py` |
| 2026-10-08 | `b7e3c1d9f4a2` | `a4d8f2b6c9e1` | CRM: document categories master (managed in CRM › Settings › Lists). | `b7e3c1d9f4a2_crm_document_categories.py` |
| 2026-10-08 | `b8e4d1a6c3f9` | `a1d7e3c9f5b2` | Central authorization: approval engine, delegations, organization settings, | `b8e4d1a6c3f9_central_authorization_engine.py` |
| 2026-10-08 | `c4e8a1f3b7d2` | `d9f2b6a4c8e1` | Roles (named bundles of Permission Matrix grants) + user_roles, and the | `c4e8a1f3b7d2_roles_and_deny_by_default.py` |
| 2026-10-08 | `c7f9a1b3d5e8` | `b4e6c8d0a2f3` | R&D requirement tasks: sub-tasks (parent_task_id). | `c7f9a1b3d5e8_rnd_requirement_subtasks.py` |
| 2026-10-08 | `c9a4e2f7b1d3` | `b7e3c1d9f4a2` | R&D tasks: priority, start date, work status and checklist. | `c9a4e2f7b1d3_rnd_task_planning_fields.py` |
| 2026-10-08 | `d2f6a9c4e1b7` | `b8e4d1a6c3f9` | Central authorization cut-over (data only). | `d2f6a9c4e1b7_central_authorization_cutover.py` |
| 2026-10-08 | `d5f1a7c3e9b2` | `c9a4e2f7b1d3` | PM milestones: start rule (parallel / overlapping steps) instead of a | `d5f1a7c3e9b2_pm_milestone_start_rule.py` |
| 2026-10-08 | `d8a2c4e6f1b3` | `c7f9a1b3d5e8` | R&D tasks: the assignee completes a task themselves; "ask for approval" | `d8a2c4e6f1b3_rnd_task_self_complete_approvals.py` |
| 2026-10-08 | `d9f2b6a4c8e1` | `a7e3c5d9b1f4` | p2p_purchase_orders.revision — bumped on each draft edit so the managed | `d9f2b6a4c8e1_po_revision.py` |
| 2026-10-08 | `e3b7d1f9a2c4` | `d8a2c4e6f1b3` | Store stock transfers: approval (central engine) + two-step dispatch / | `e3b7d1f9a2c4_store_transfer_approval_dispatch.py` |
| 2026-10-08 | `e7c3a9f1b2d4` | `d2f6a9c4e1b7` | Technical Offer Request goes to the whole R&D team queue. | `e7c3a9f1b2d4_tor_rnd_team_queue.py` |
| 2026-10-08 | `e8b2d4f6a1c3` | `d5f1a7c3e9b2` | PM project closure: technically-complete date, documents-archived | `e8b2d4f6a1c3_pm_project_closure.py` |
| 2026-10-08 | `e8b2f4c6a1d3` | `c7d1e9a3f5b2` | Item Master ERP fields: GST rate, preferred vendor (vendor master link), | `e8b2f4c6a1d3_store_item_erp_fields.py` |
| 2026-10-08 | `f2c6e8a4b1d7` | `e3b7d1f9a2c4` | Link existing R&D (Prototype / Research) projects to CRM requirements. | `f2c6e8a4b1d7_rnd_requirement_project_links.py` |
| 2026-10-08 | `f3a9c2e7b5d1` | `c4e8a1f3b7d2` | Product Management module: product master, applications, specifications. | `f3a9c2e7b5d1_add_product_management_module.py` |
| 2026-10-08 | `f4b8d2c6a1e9` | `e7c3a9f1b2d4` | R&D requirement work: R&D team (head / member), per-requirement access | `f4b8d2c6a1e9_rnd_requirement_tasks_access.py` |
| 2026-10-09 | `a4d1e7c3f9b2` | `f3c9d5a2b7e1` | P2P purchase order line specification: free-text lines printed under the item | `a4d1e7c3f9b2_p2p_po_item_specification.py` |
| 2026-10-09 | `b8e2f4a6c1d3` | `a4d1e7c3f9b2` | R&D Technical Offers on a requirement, and the quotation's link to the | `b8e2f4a6c1d3_rnd_technical_offers.py` |
| 2026-10-09 | `c3f7a9d1e5b8` | `b8e2f4a6c1d3` | R&D Settings › Team: which members may create Technical Offers | `c3f7a9d1e5b8_rnd_technical_offer_creators.py` |
| 2026-10-09 | `c4e9a2f7d3b8` | `e8b2d4f6a1c3` | R&D requirement shared with Design / Electrical / Hydraulic & Pneumatic | `c4e9a2f7d3b8_rnd_requirement_shares.py` |
| 2026-10-09 | `d7a3f1c9e5b2` | `c4e9a2f7d3b8` | R&D requirement worked on together with the departments it is shared with: | `d7a3f1c9e5b2_rnd_requirement_departments_work.py` |
| 2026-10-09 | `e2b8c4f1a6d9` | `d7a3f1c9e5b2` | CRM quotation lump-sum pricing: a quotation is priced either item-wise | `e2b8c4f1a6d9_crm_quotation_lump_sum_pricing.py` |
| 2026-10-09 | `f3c9d5a2b7e1` | `e2b8c4f1a6d9` | CRM quotation line details: free-text sub-lines printed under the item name | `f3c9d5a2b7e1_crm_quotation_line_details.py` |
| 2026-10-10 | `e5f9c3a7b2d4` | `c3f7a9d1e5b8` | Project Management Tasks tab: department tasks (pm_project_tasks.department_id) | `e5f9c3a7b2d4_pm_department_tasks.py` |
| 2026-10-10 | `f6a1d4b8c3e2` | `e5f9c3a7b2d4` | Project Management: remarks and attachments on a sub-task | `f6a1d4b8c3e2_pm_subtask_remarks_files.py` |
| 2026-10-11 | `a7c2e9f41b3d` | `f6a1d4b8c3e2` | P2P: PR / PO / GRN lines carry the Item Master id (store_item_id). | `a7c2e9f41b3d_p2p_lines_store_item_link.py` |
| 2026-10-11 | `b8d3f1a2c4e5` | `a7c2e9f41b3d` | P2P: Return to Vendor documents + GRN reversal. | `b8d3f1a2c4e5_p2p_vendor_returns_grn_reversal.py` |
| 2026-10-11 | `c9e4a2b5d6f7` | `b8d3f1a2c4e5` | Store: physical inventory count documents (freeze → count → recount → adjustment). | `c9e4a2b5d6f7_store_physical_counts.py` |
| 2026-10-12 | `d1f5b3c7e8a9` | `c9e4a2b5d6f7` | Store: Material Issue types become a fixed list (user decision 2026-10-12). | `d1f5b3c7e8a9_store_issue_types_fixed_list.py` |
| 2026-10-12 | `e2a6c4d8f9b1` | `d1f5b3c7e8a9` | Store: Material Issue fields per issue type (dynamic form standard, 2026-10-12). | `e2a6c4d8f9b1_store_issue_type_form_fields.py` |
| 2026-10-13 | `b7d3f1a9c2e4` | `e2a6c4d8f9b1` | Finance: GL posting idempotency backstops (2026-10-13). | `b7d3f1a9c2e4_gl_posting_idempotency.py` |
| 2026-10-17 | `b4e8d2f6a915` | `a8f3c5e7b291` | Production ↔ Order Project links: order_project_id + order_project_element_id | `b4e8d2f6a915_production_order_project_links.py` |
| 2026-10-26 | `e4b8c2d6f1a3` | `b7e3c9a1d5f4` | Link imported service requests to their engineer's user account (2026-10-26). | `e4b8c2d6f1a3_link_sr_engineer_names_to_users.py` |
| 2026-10-26 | `f7c3a9e1d5b2` | `e4b8c2d6f1a3` | Service Projects (machine register) move from Service to Project Management (2026-10-26). | `f7c3a9e1d5b2_service_projects_into_pm.py` |
| 2026-10-28 | `41292e2c20ef` | `f6b8d0a2c4e7` | Job work receipt: several processed items back on one receipt. | `41292e2c20ef_job_work_receipt_multiple_outputs.py` |
| 2026-10-28 | `c3e5a7b9d1f2` | `b8d0f2a4c6e9` | Job work challan: several items to receive back. | `c3e5a7b9d1f2_job_work_challan_multiple_receive_back.py` |
| 2026-10-29 | `b30482f9e048` | `e5a7c9b1d3f6` | Tender: free-text Tender Details (scope, items, eligibility). | `b30482f9e048_tender_details_text.py` |
| 2026-10-29 | `d4f6a8c0e2b4` | `e5a7c9e1d3f6` | Tender: closing date and time; status 'Requirement Received' renamed. | `d4f6a8c0e2b4_tender_closing_and_waiting_status.py` |
| 2026-10-29 | `e5a7c9b1d3f6` | `d4f6a8c0e2b4` | Tender: Technical Evaluation, Commercial Evaluation and Negotiation statuses removed. | `e5a7c9b1d3f6_tender_drop_evaluation_statuses.py` |
| 2026-10-30 | `d0f4d65f9d55` | `c3e5a7b9d1f2` | R&D intake, Sales retired (Stage 1), priority Standard / Urgent. | `d0f4d65f9d55_rnd_intake_sales_retired_priority.py` |
| 2026-10-31 | `e7a1c3d5b9f2` | `d0f4d65f9d55` | P2P multi-buyer split: RFQ per buyer with its own line set, qty-split awards, short-close, several POs per RFQ | `e7a1c3d5b9f2_p2p_multi_buyer_rfq_lines.py` |
| 2026-11-02 | `b8d2f6a1c3e5` | `e7a1c3d5b9f2` | Past Projects (machines) tab merged into All Projects (2026-11-02). | `b8d2f6a1c3e5_past_projects_into_all_projects.py` |
| 2026-11-12 | `14846051039c` | `d7a2c5e9b1f4` | Android app versions published by portal admins (mobile app self-update). | `14846051039c_mobile_app_releases.py` |
| 2026-11-14 | `c5a8e2f4b6d9` | `e4b9d2f7a1c3` | Finance approval stages follow the role matrix, not the Finance Manager flag | `c5a8e2f4b6d9_finance_stages_to_grants.py` |
| 2026-11-17 | `b7e2d4f6a8c1` | `c5a8e2f4b6d9` | drop R&D Experiments & Tests and Prototypes (owner, 2026-11-17) | `b7e2d4f6a8c1_drop_rnd_experiments_prototypes.py` |
| 2026-11-18 | `d7a3e5c1f9b4` | `c4f1a7d9e2b3` | CRM quotation: Terms & Conditions from the rich-text editor (terms_html) | `d7a3e5c1f9b4_crm_quotation_terms_html.py` |
| 2026-11-19 | `a3d9f1c7e5b8` | `f5c1a9e3d7b2` | GRN attachments: the vendor's invoice / delivery challan file added when goods are received | `a3d9f1c7e5b8_grn_attachments.py` |
| 2026-11-19 | `e8b4c2d6f1a3` | `d7a3e5c1f9b4` | Default Procurement roles (PR Requester, Procurement – Approver, Purchaser, Purchase Head) | `e8b4c2d6f1a3_default_procurement_roles_workflows.py` |
| 2026-11-19 | `f5c1a9e3d7b2` | `e8b4c2d6f1a3` | PR workflow "Purchase team" stage: holders of the Purchase Desk instead of R.F.Q › Create | `f5c1a9e3d7b2_pr_purchase_team_stage_desk.py` |
| 2026-11-23 | `b7e2d4a9c1f3` | `d4e8b2f6a1c9` | PR notify list: people the requester asks to be told that the requisition was raised | `b7e2d4a9c1f3_p2p_request_notify_users.py` |
| 2026-11-23 | `d4e8b2f6a1c9` | `a3d9f1c7e5b8` | lifecycle stage: Closed / Delivered split into Delivered, Closed, Cancelled; machine statuses | `d4e8b2f6a1c9_lifecycle_delivered_closed_cancelled.py` |
| 2026-11-25 | `e3a9c5d7b1f2` | `b7e2d4a9c1f3` | Payment run lines remember the vendor bank details that were approved (security finding FIN-1) | `e3a9c5d7b1f2_payment_run_line_bank_snapshot.py` |
| 2026-11-26 | `a5c7e9b1d3f6` | `f4b8d2a6c0e1` | RFQ CC, Send to Accounts handoffs, RFQ reopen requests, PO desk release / close fields | `a5c7e9b1d3f6_rfq_handoff_po_desk.py` |
| 2026-11-26 | `f4b8d2a6c0e1` | `e3a9c5d7b1f2` | Vendor bank-detail change waits for a second person's approval (security finding FIN-11) | `f4b8d2a6c0e1_vendor_pending_bank_change.py` |
| 2026-11-27 | `b6d8f0a2c4e7` | `a5c7e9b1d3f6` | CRM scope by user id: crm_tenders.bd_owner_id, crm_inquiries.followup_assigned_to_id, crm_activities.assigned_ | `b6d8f0a2c4e7_crm_scope_by_user_id.py` |
| 2026-12-07 | `d7a3e5b9c1f4` | `c4f2a8e6d1b9` | Accounts role: "Accounts: make the PO" tick + organization-wide Procurement scope (owner, 2026-12-07) | `d7a3e5b9c1f4_accounts_role_accounts_desk_tick.py` |
