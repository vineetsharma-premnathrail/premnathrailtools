---
doc_id: ERP-DB-003
title: Entity-relationship diagrams by area
category: Database
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, analysts, technical reviewers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Entity-relationship diagrams by area

## 1. Purpose and how to read
One diagram per area shows the **main entities** and the relationships that are **declared as foreign keys** in the models. Every relationship was taken from the generated dictionary ([Database dictionary](../12-reference/database/README.md)) and cross-checked against the model files, not drawn from memory. Small child tables (attachments, events, logs) are left out; open the dictionary page of the area for the full set.

Reading the lines (Mermaid notation):

| Symbol | Meaning |
|---|---|
| `||--o{` | exactly one parent, zero or more children; the foreign key is **required** |
| `|o--o{` | zero or one parent, zero or more children; the foreign key is **optional** (nullable) |
| `||--o|` or `|o--o|` | at most one child per parent (the foreign key column is unique) |
| Label | the foreign key column on the child table |

Every diagram has a table below it with the same facts in text form. Columns that look like foreign keys but are plain integers (many `created_by_id` columns, polymorphic `entity_id` columns) are **not** drawn; see [Relationships](relationships.md), section 4.

## 2. The spine of the core business flow
Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance. This diagram keeps only the foreign keys that carry a record from one step to the next.

```mermaid
erDiagram
  crm_organizations ||--o{ crm_inquiries : org_id
  crm_inquiries |o--o{ crm_quotations : inquiry_id
  crm_quotations |o--o{ sales_orders : source_quotation_id
  crm_inquiries |o--o{ sales_orders : source_inquiry_id
  sales_orders |o--o| pm_projects : sales_order_id
  pm_projects |o--o{ design_boms : order_project_id
  design_boms |o--o{ production_boms : design_bom_id
  production_boms ||--o{ production_work_orders : bom_id
  pm_projects |o--o{ production_work_orders : order_project_id
  production_work_orders |o--o{ p2p_requests : work_order_id
  p2p_requests ||--o{ p2p_request_items : p2p_request_id
  p2p_purchase_orders ||--o{ p2p_goods_receipts : purchase_order_id
  p2p_goods_receipts ||--o{ p2p_goods_receipt_items : goods_receipt_id
  p2p_goods_receipt_items |o--o{ quality_inspection_lots : grn_item_id
  erp_projects |o--o{ production_work_orders : erp_project_id
  erp_projects ||--o{ erp_service_requests : project_id
  ar_transactions |o--o{ erp_service_requests : ar_transaction_id
  crm_organizations ||--o{ ar_transactions : customer_id
```
*Figure 1. Foreign keys that carry the core flow from customer to finance.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `crm_organizations` | `crm_inquiries` | `org_id` | no |
| `crm_inquiries` | `crm_quotations` | `inquiry_id` | yes |
| `crm_quotations` | `sales_orders` | `source_quotation_id` | yes |
| `crm_inquiries` | `sales_orders` | `source_inquiry_id` | yes |
| `sales_orders` | `pm_projects` | `sales_order_id` (unique) | yes |
| `pm_projects` | `design_boms` | `order_project_id` | yes |
| `design_boms` | `production_boms` | `design_bom_id` | yes |
| `production_boms` | `production_work_orders` | `bom_id` | no |
| `pm_projects` | `production_work_orders` | `order_project_id` | yes |
| `production_work_orders` | `p2p_requests` | `work_order_id` | yes |
| `p2p_requests` | `p2p_request_items` | `p2p_request_id` | no |
| `p2p_purchase_orders` | `p2p_goods_receipts` | `purchase_order_id` | no |
| `p2p_goods_receipts` | `p2p_goods_receipt_items` | `goods_receipt_id` | no |
| `p2p_goods_receipt_items` | `quality_inspection_lots` | `grn_item_id` | yes |
| `erp_projects` | `production_work_orders` | `erp_project_id` | yes |
| `erp_projects` | `erp_service_requests` | `project_id` | no |
| `ar_transactions` | `erp_service_requests` | `ar_transaction_id` | yes |
| `crm_organizations` | `ar_transactions` | `customer_id` | no |

Note: the R&D step is joined to this spine by application logic (`rnd_requirements.source` and `record_id` point to an inquiry or a tender with no foreign key). See section 5.

## 3. Platform: identity, organisation, approvals
```mermaid
erDiagram
  companies |o--o{ branches : company_id
  branches |o--o{ departments : branch_id
  branches |o--o{ users : branch_id
  departments |o--o{ users : department_id
  users ||--o{ user_roles : user_id
  roles ||--o{ user_roles : role_id
  branches ||--o{ branch_user_assignments : branch_id
  users ||--o{ branch_user_assignments : user_id
  branches |o--o{ cost_centers : branch_id
  departments |o--o{ cost_centers : department_id
  profit_centers |o--o{ cost_centers : profit_center_id
  branches |o--o{ profit_centers : branch_id
  approval_workflows ||--o{ approval_workflow_stages : workflow_id
  approval_requests ||--o{ approval_request_steps : request_id
  branches |o--o{ approval_requests : branch_id
  managed_documents ||--o{ managed_document_events : document_id
  access_reviews ||--o{ access_review_lines : review_id
  roles |o--o{ access_review_lines : role_id
```
*Figure 2. Platform tables in the `main`, `organization` and `platform-shared` areas.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `companies` | `branches` | `company_id` | yes |
| `branches` | `departments`, `users`, `cost_centers`, `profit_centers`, `approval_requests` | `branch_id` | yes |
| `departments` | `users`, `cost_centers` | `department_id` | yes |
| `users` and `roles` | `user_roles` | `user_id`, `role_id` (composite primary key) | no |
| `branches`, `users` | `branch_user_assignments` | `branch_id`, `user_id` | no |
| `profit_centers` | `cost_centers` | `profit_center_id` | yes |
| `approval_workflows` | `approval_workflow_stages` | `workflow_id` | no |
| `approval_requests` | `approval_request_steps` | `request_id` | no |
| `managed_documents` | `managed_document_events` | `document_id` | no |
| `access_reviews` | `access_review_lines` | `review_id` | no |
| `roles` | `access_review_lines` | `role_id` | yes |

Not drawn because they are plain integers: `user_sessions.user_id`, `notifications.user_id`, `audit_logs.performed_by_id`, and the link from `approval_requests` to the document being approved (`entity_type`, `entity_id`).

## 4. CRM, products and sales orders
```mermaid
erDiagram
  crm_organizations ||--o{ crm_org_contacts : org_id
  crm_organizations ||--o{ crm_org_addresses : org_id
  crm_organizations ||--o{ crm_inquiries : org_id
  crm_organizations ||--o{ crm_tenders : org_id
  crm_org_contacts |o--o{ crm_inquiries : org_contact_id
  crm_inquiries ||--o{ crm_inquiry_line_items : inquiry_id
  crm_inquiries |o--o{ crm_quotations : inquiry_id
  crm_tenders |o--o{ crm_quotations : tender_id
  crm_quotations ||--o{ crm_quotation_line_items : quotation_id
  crm_organizations |o--o{ crm_activities : org_id
  crm_activities ||--o{ crm_activity_attachments : activity_id
  products |o--o{ crm_inquiries : product_id
  products |o--o{ crm_quotation_line_items : product_id
  products ||--o{ product_specifications : product_id
  products |o--o{ product_price_conditions : product_id
  products }o--o{ product_applications : product_application_links
  store_items |o--o{ products : store_item_id
  crm_organizations ||--o{ sales_orders : customer_id
  sales_orders ||--o{ sales_order_lines : so_id
  sales_order_lines ||--o{ sales_order_schedules : so_line_id
  sales_orders ||--o{ sales_billing_plan_lines : so_id
  sales_billing_plan_lines ||--o{ sales_proforma_invoices : billing_line_id
  sales_orders ||--o{ sales_order_amendments : so_id
  sales_orders ||--o{ sales_delivery_events : so_id
```
*Figure 3. Customer master, pipeline, quotations, product master and sales orders.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `crm_organizations` | `crm_org_contacts`, `crm_org_addresses`, `crm_inquiries`, `crm_tenders` | `org_id` | no |
| `crm_org_contacts` | `crm_inquiries` | `org_contact_id` | yes |
| `crm_inquiries` | `crm_inquiry_line_items` | `inquiry_id` | no |
| `crm_inquiries`, `crm_tenders` | `crm_quotations` | `inquiry_id`, `tender_id` | yes |
| `crm_quotations` | `crm_quotation_line_items` | `quotation_id` | no |
| `crm_organizations` | `crm_activities` | `org_id` | yes |
| `products` | `crm_inquiries`, `crm_quotation_line_items`, `product_price_conditions` | `product_id` | yes |
| `products` | `product_specifications` | `product_id` | no |
| `products` and `product_applications` | `product_application_links` | composite key | no |
| `store_items` | `products` | `store_item_id` | yes |
| `crm_organizations` | `sales_orders` | `customer_id` | no |
| `sales_orders` | `sales_order_lines`, `sales_billing_plan_lines`, `sales_order_amendments`, `sales_delivery_events` | `so_id` | no |
| `sales_order_lines` | `sales_order_schedules` | `so_line_id` | no |
| `sales_billing_plan_lines` | `sales_proforma_invoices` | `billing_line_id` | no |

Not drawn: `crm_documents`, `crm_stage_logs` (polymorphic `related_module` and `related_id`), the sales order sources (`source_inquiry_id`, `source_tender_id`, `source_quotation_id`; see Figure 1).

## 5. R&D
```mermaid
erDiagram
  rnd_requirements ||--o{ rnd_requirement_revisions : requirement_id
  rnd_projects ||--o| rnd_feasibility_studies : project_id
  rnd_projects ||--o{ rnd_requirement_project_links : project_id
  rnd_projects |o--o{ rnd_project_tasks : project_id
  rnd_project_tasks |o--o{ rnd_project_tasks : parent_task_id
  rnd_project_tasks ||--o{ rnd_project_task_events : task_id
  rnd_requirement_tasks |o--o{ rnd_requirement_tasks : parent_task_id
  rnd_requirement_tasks ||--o{ rnd_task_events : task_id
  rnd_projects |o--o{ rnd_documents : project_id
  rnd_project_tasks |o--o{ rnd_documents : task_id
  products |o--o{ rnd_projects : product_id
  erp_projects |o--o{ rnd_projects : machine_id
  pm_projects |o--o{ rnd_project_tasks : pm_project_id
  crm_documents |o--o{ rnd_technical_offers : document_id
```
*Figure 4. R&D requirements, R&D projects and tasks. The calculator tables are not drawn: they are standalone result tables.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `rnd_requirements` | `rnd_requirement_revisions` | `requirement_id` | no |
| `rnd_projects` | `rnd_feasibility_studies` | `project_id` (unique) | no |
| `rnd_projects` | `rnd_requirement_project_links` | `project_id` | no |
| `rnd_projects` | `rnd_project_tasks`, `rnd_documents` | `project_id` | yes |
| `rnd_project_tasks` | itself | `parent_task_id` | yes |
| `rnd_project_tasks` | `rnd_project_task_events` | `task_id` | no |
| `rnd_requirement_tasks` | itself, `rnd_task_events` | `parent_task_id`, `task_id` | yes, no |
| `products` | `rnd_projects` | `product_id` | yes |
| `erp_projects` | `rnd_projects`, `rnd_project_tasks`, `rnd_documents` | `machine_id` | yes |
| `pm_projects` | `rnd_project_tasks`, `rnd_documents` | `pm_project_id` | yes |
| `crm_documents` | `rnd_technical_offers` | `document_id` | yes |

Important: a requirement is tied to an inquiry or tender only through `rnd_requirements.source` and `record_id`. There is no foreign key; uniqueness comes from `uq_rnd_requirement_source_record`. The calculator tables (`rnd_braking_calculations`, `rnd_qmax_calculations`, and the others in the [R&D dictionary page](../12-reference/database/rnd.md)) are saved inputs and results per user and are not changed by documentation work.

## 6. Project Management
```mermaid
erDiagram
  sales_orders |o--o| pm_projects : sales_order_id
  pm_projects ||--o{ pm_project_elements : project_id
  sales_order_lines ||--o{ pm_project_elements : sales_order_line_id
  pm_projects ||--o{ pm_project_milestones : project_id
  pm_projects ||--o{ pm_project_tasks : project_id
  pm_project_milestones |o--o{ pm_project_tasks : milestone_id
  pm_project_tasks ||--o{ pm_task_subtasks : task_id
  pm_project_tasks ||--o{ pm_task_updates : task_id
  pm_project_tasks ||--o{ pm_task_time_logs : task_id
  pm_projects ||--o{ pm_project_documents : project_id
  pm_project_milestones ||--o{ pm_milestone_messages : milestone_id
  departments |o--o{ pm_project_milestones : department_id
  crm_organizations |o--o{ pm_projects : customer_id
  branches |o--o{ pm_projects : branch_id
  pm_projects |o--o{ erp_projects : pm_project_id
```
*Figure 5. Project Management (PEW series) and its link to sales orders and machines.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `sales_orders` | `pm_projects` | `sales_order_id` (unique) | yes |
| `pm_projects` | `pm_project_elements`, `pm_project_milestones`, `pm_project_tasks`, `pm_project_documents` | `project_id` | no |
| `sales_order_lines` | `pm_project_elements` | `sales_order_line_id` | no |
| `pm_project_milestones` | `pm_project_tasks` | `milestone_id` | yes |
| `pm_project_tasks` | `pm_task_subtasks`, `pm_task_updates`, `pm_task_time_logs` | `task_id` | no |
| `pm_project_milestones` | `pm_milestone_messages` | `milestone_id` | no |
| `pm_projects` | `erp_projects` | `pm_project_id` | yes |

## 7. Design, BOM and engineering change
```mermaid
erDiagram
  design_documents ||--o{ design_document_revisions : document_id
  design_document_revisions ||--o{ design_revision_files : revision_id
  design_boms ||--o{ design_bom_revisions : bom_id
  design_bom_revisions ||--o{ design_bom_lines : revision_id
  store_items ||--o{ design_boms : product_item_id
  store_items |o--o{ design_bom_lines : store_item_id
  design_documents |o--o{ design_bom_lines : document_id
  design_requests |o--o{ design_documents : design_request_id
  design_requests |o--o{ design_boms : design_request_id
  design_change_requests ||--o{ design_change_request_items : ecr_id
  design_change_requests |o--o{ design_change_notices : ecr_id
  design_change_notices ||--o{ design_change_notice_documents : ecn_id
  design_change_notices ||--o{ design_change_notice_boms : ecn_id
  design_change_notices |o--o{ design_document_revisions : ecn_id
  design_change_notices |o--o{ design_bom_revisions : ecn_id
  design_customer_submissions ||--o{ design_submission_lines : submission_id
  design_documents ||--o{ design_submission_lines : document_id
  design_checklists ||--o{ design_checklist_items : checklist_id
  quality_ncrs |o--o{ design_change_requests : quality_ncr_id
```
*Figure 6. Design documents, design BOMs and the change workflow.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `design_documents` | `design_document_revisions`, `design_submission_lines` | `document_id` | no |
| `design_document_revisions` | `design_revision_files` | `revision_id` | no |
| `design_boms` | `design_bom_revisions` | `bom_id` | no |
| `design_bom_revisions` | `design_bom_lines` | `revision_id` | no |
| `store_items` | `design_boms` | `product_item_id` | no |
| `store_items` | `design_bom_lines` | `store_item_id` | yes |
| `design_requests` | `design_documents`, `design_boms` | `design_request_id` | yes |
| `design_change_requests` | `design_change_request_items` | `ecr_id` | no |
| `design_change_requests` | `design_change_notices` | `ecr_id` | yes |
| `design_change_notices` | `design_change_notice_documents`, `design_change_notice_boms` | `ecn_id` | no |
| `design_change_notices` | `design_document_revisions`, `design_bom_revisions` | `ecn_id` | yes |
| `design_customer_submissions` | `design_submission_lines` | `submission_id` | no |
| `quality_ncrs` | `design_change_requests` | `quality_ncr_id` | yes |

Electrical and hydraulic work attach to the same projects: `electrical_jobs` and `hyd_systems` carry optional `erp_project_id`, `order_project_id` and `branch_id`. See Figure 12.

## 8. Store
```mermaid
erDiagram
  store_items ||--o{ store_stock_balances : item_id
  store_locations ||--o{ store_stock_balances : location_id
  store_items ||--o{ store_stock_transactions : item_id
  store_locations ||--o{ store_stock_transactions : location_id
  store_locations ||--o{ store_bins : location_id
  store_items ||--o| store_item_valuations : item_id
  store_items ||--o{ store_item_plants : item_id
  branches ||--o{ store_item_plants : branch_id
  store_items ||--o{ store_batches : item_id
  store_items ||--o{ store_serial_numbers : item_id
  store_material_issues ||--o{ store_material_issue_items : issue_id
  store_items ||--o{ store_material_issue_items : item_id
  store_material_issues |o--o{ store_material_returns : source_issue_id
  store_material_returns ||--o{ store_material_return_items : return_id
  store_stock_transfers ||--o{ store_stock_transfer_items : transfer_id
  store_stock_adjustments ||--o{ store_stock_adjustment_items : adjustment_id
  store_physical_counts ||--o{ store_physical_count_items : count_id
  store_pre_po_receipts ||--o{ store_pre_po_receipt_items : receipt_id
  store_items ||--o{ store_pre_po_receipt_items : store_item_id
  store_item_categories |o--o{ store_item_categories : parent_id
```
*Figure 7. Store: item master, locations, stock balance and ledger, documents.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `store_items` | `store_stock_balances`, `store_stock_transactions`, `store_batches`, `store_serial_numbers`, `store_material_issue_items`, `store_item_plants`, `store_pre_po_receipt_items` | `item_id` or `store_item_id` | no |
| `store_items` | `store_item_valuations` | `item_id` (primary key) | no |
| `store_locations` | `store_stock_balances`, `store_stock_transactions`, `store_bins` | `location_id` | no |
| `branches` | `store_item_plants` | `branch_id` | no |
| `store_material_issues` | `store_material_issue_items` | `issue_id` | no |
| `store_material_issues` | `store_material_returns` | `source_issue_id` | yes |
| `store_material_returns` | `store_material_return_items` | `return_id` | no |
| `store_stock_transfers` | `store_stock_transfer_items` | `transfer_id` | no |
| `store_stock_adjustments` | `store_stock_adjustment_items` | `adjustment_id` | no |
| `store_physical_counts` | `store_physical_count_items` | `count_id` | no |
| `store_pre_po_receipts` | `store_pre_po_receipt_items` | `receipt_id` | no |
| `store_item_categories` | itself | `parent_id` | yes |

`store_stock_transactions` is the append-only ledger every store document posts to (model comment in `backend/app/modules/store/models/stock_transaction.py`). A stock balance row exists per item and location.

## 9. Procure to pay (P2P)
```mermaid
erDiagram
  p2p_requests ||--o{ p2p_request_items : p2p_request_id
  store_items |o--o{ p2p_request_items : store_item_id
  p2p_requests ||--o{ p2p_request_attachments : p2p_request_id
  p2p_requests ||--o{ rfqs : p2p_request_id
  rfqs ||--o{ rfq_items : rfq_id
  p2p_request_items ||--o{ rfq_items : pr_item_id
  rfqs ||--o{ rfq_vendor_invites : rfq_id
  vendors ||--o{ rfq_vendor_invites : vendor_id
  rfqs ||--o{ p2p_vendor_quotations : rfq_id
  p2p_vendor_quotations ||--o{ p2p_vendor_quotation_items : vendor_quotation_id
  p2p_requests |o--o{ p2p_purchase_orders : p2p_request_id
  rfqs |o--o{ p2p_purchase_orders : rfq_id
  p2p_purchase_orders ||--o{ p2p_purchase_order_items : purchase_order_id
  p2p_request_items |o--o{ p2p_purchase_order_items : pr_item_id
  store_items |o--o{ p2p_purchase_order_items : store_item_id
  p2p_purchase_orders ||--o{ p2p_goods_receipts : purchase_order_id
  p2p_goods_receipts ||--o{ p2p_goods_receipt_items : goods_receipt_id
  p2p_purchase_order_items ||--o{ p2p_goods_receipt_items : po_item_id
  p2p_goods_receipts ||--o{ p2p_vendor_returns : goods_receipt_id
  p2p_vendor_returns ||--o{ p2p_vendor_return_items : vendor_return_id
  p2p_purchase_orders ||--o{ p2p_po_amendments : purchase_order_id
  p2p_purchase_orders ||--o{ p2p_service_entries : purchase_order_id
  p2p_purchase_orders ||--o{ p2p_landed_cost_vouchers : purchase_order_id
```
*Figure 8. Purchase request, RFQ, quotation, purchase order, goods receipt and vendor return.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `p2p_requests` | `p2p_request_items`, `p2p_request_attachments`, `rfqs` | `p2p_request_id` | no |
| `p2p_requests` | `p2p_purchase_orders` | `p2p_request_id` | yes |
| `store_items` | `p2p_request_items`, `p2p_purchase_order_items` | `store_item_id` | yes |
| `rfqs` | `rfq_items`, `rfq_vendor_invites`, `p2p_vendor_quotations` | `rfq_id` | no |
| `rfqs` | `p2p_purchase_orders` | `rfq_id` | yes |
| `p2p_request_items` | `rfq_items` | `pr_item_id` | no |
| `p2p_request_items` | `p2p_purchase_order_items` | `pr_item_id` | yes |
| `vendors` | `rfq_vendor_invites` | `vendor_id` | no |
| `p2p_vendor_quotations` | `p2p_vendor_quotation_items` | `vendor_quotation_id` | no |
| `p2p_purchase_orders` | `p2p_purchase_order_items`, `p2p_goods_receipts`, `p2p_po_amendments`, `p2p_service_entries`, `p2p_landed_cost_vouchers` | `purchase_order_id` | no |
| `p2p_goods_receipts` | `p2p_goods_receipt_items`, `p2p_vendor_returns` | `goods_receipt_id` | no |
| `p2p_purchase_order_items` | `p2p_goods_receipt_items` | `po_item_id` | no |
| `p2p_vendor_returns` | `p2p_vendor_return_items` | `vendor_return_id` | no |

Lines carry `store_item_id`. The column is optional in the schema because a line can exist before an item is created in the item master; the application rules decide when it must be filled (see [P2P module](../02-modules/p2p/overview.md)).

## 10. Production
```mermaid
erDiagram
  store_items ||--o{ production_boms : product_item_id
  design_boms |o--o{ production_boms : design_bom_id
  production_boms ||--o{ production_bom_items : bom_id
  production_boms ||--o{ production_bom_operations : bom_id
  store_items |o--o{ production_bom_items : component_item_id
  production_boms ||--o{ production_work_orders : bom_id
  production_work_orders ||--o{ production_work_order_operations : work_order_id
  production_work_orders ||--o{ production_work_order_materials : work_order_id
  production_work_orders |o--o{ production_work_orders : parent_work_order_id
  production_workstations |o--o{ production_work_order_operations : workstation_id
  production_work_orders ||--o{ production_time_logs : work_order_id
  production_mrp_runs |o--o{ production_planned_orders : run_id
  production_work_orders |o--o{ production_planned_orders : work_order_id
  production_rrv_builds |o--o{ production_work_orders : rrv_build_id
  production_rrv_builds ||--o{ production_rrv_tests : build_id
  production_rrv_builds ||--o{ production_rrv_build_stages : build_id
  production_cost_estimates ||--o{ production_cost_estimate_lines : estimate_id
  production_boms ||--o{ production_cost_estimates : bom_id
  sales_order_schedules |o--o| production_rrv_builds : sales_schedule_id
```
*Figure 9. Production BOMs, work orders, planning and vehicle builds.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `store_items` | `production_boms` | `product_item_id` | no |
| `store_items` | `production_bom_items` | `component_item_id` | yes |
| `design_boms` | `production_boms` | `design_bom_id` | yes |
| `production_boms` | `production_bom_items`, `production_bom_operations`, `production_work_orders`, `production_cost_estimates` | `bom_id` | no |
| `production_work_orders` | `production_work_order_operations`, `production_work_order_materials`, `production_time_logs` | `work_order_id` | no |
| `production_work_orders` | itself | `parent_work_order_id` | yes |
| `production_workstations` | `production_work_order_operations` | `workstation_id` | yes |
| `production_mrp_runs` | `production_planned_orders` | `run_id` | yes |
| `production_work_orders` | `production_planned_orders` | `work_order_id` | yes |
| `production_rrv_builds` | `production_work_orders` | `rrv_build_id` | yes |
| `production_rrv_builds` | `production_rrv_tests`, `production_rrv_build_stages` | `build_id` | no |
| `production_cost_estimates` | `production_cost_estimate_lines` | `estimate_id` | no |
| `sales_order_schedules` | `production_rrv_builds` | `sales_schedule_id` (unique) | yes |

## 11. Quality
```mermaid
erDiagram
  quality_inspection_plans ||--o{ quality_inspection_plan_lines : plan_id
  quality_characteristics ||--o{ quality_inspection_plan_lines : characteristic_id
  quality_inspection_plans |o--o{ quality_inspection_lots : plan_id
  p2p_goods_receipt_items |o--o{ quality_inspection_lots : grn_item_id
  store_items ||--o{ quality_inspection_lots : item_id
  quality_inspection_lots ||--o{ quality_lot_results : lot_id
  quality_inspections ||--o{ quality_inspection_results : inspection_id
  quality_inspections |o--o{ quality_ncrs : inspection_id
  quality_inspection_lots |o--o{ quality_ncrs : lot_id
  quality_ncrs ||--o{ quality_ncr_approvals : ncr_id
  quality_ncrs |o--o{ quality_capas : ncr_id
  quality_customer_complaints |o--o{ quality_capas : complaint_id
  quality_capas ||--o{ quality_capa_actions : capa_id
  quality_gauges ||--o{ quality_gauge_calibrations : gauge_id
  quality_gauges |o--o{ quality_lot_results : gauge_id
  erp_projects |o--o{ quality_customer_complaints : erp_project_id
  store_items ||--o{ quality_first_articles : item_id
```
*Figure 10. Quality: inspection plans, lots, NCR, CAPA, complaints, gauges. By owner decision (2026-11-06) only the incoming-inspection slice is live; the other tables exist for later.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `quality_inspection_plans` | `quality_inspection_plan_lines` | `plan_id` | no |
| `quality_inspection_plans` | `quality_inspection_lots` | `plan_id` | yes |
| `quality_characteristics` | `quality_inspection_plan_lines` | `characteristic_id` | no |
| `p2p_goods_receipt_items` | `quality_inspection_lots` | `grn_item_id` | yes |
| `store_items` | `quality_inspection_lots`, `quality_first_articles` | `item_id` | no |
| `quality_inspection_lots` | `quality_lot_results` | `lot_id` | no |
| `quality_inspections` | `quality_inspection_results` | `inspection_id` | no |
| `quality_inspections`, `quality_inspection_lots` | `quality_ncrs` | `inspection_id`, `lot_id` | yes |
| `quality_ncrs` | `quality_ncr_approvals` | `ncr_id` | no |
| `quality_ncrs` | `quality_capas` | `ncr_id` | yes |
| `quality_customer_complaints` | `quality_capas` | `complaint_id` | yes |
| `quality_capas` | `quality_capa_actions` | `capa_id` | no |
| `quality_gauges` | `quality_gauge_calibrations` | `gauge_id` | no |
| `quality_gauges` | `quality_lot_results` | `gauge_id` | yes |
| `erp_projects` | `quality_customer_complaints` | `erp_project_id` | yes |

## 12. Machines, service and contracts (erp area)
```mermaid
erDiagram
  crm_organizations |o--o{ erp_projects : customer_id
  products |o--o{ erp_projects : product_id
  erp_projects ||--o{ erp_service_requests : project_id
  erp_service_requests ||--o{ erp_service_materials : service_request_id
  erp_service_requests ||--o{ erp_service_visits : service_request_id
  erp_service_requests ||--o{ erp_service_request_attachments : service_request_id
  erp_service_materials ||--o{ erp_service_material_attachments : service_material_id
  erp_projects ||--o{ erp_project_attachments : project_id
  erp_project_attachments ||--o{ erp_project_attachment_shares : attachment_id
  erp_projects ||--o{ erp_project_letters : project_id
  crm_organizations ||--o{ erp_service_contracts : customer_id
  erp_service_contracts ||--o{ erp_service_contract_machines : contract_id
  erp_projects ||--o{ erp_service_contract_machines : project_id
  erp_service_contracts ||--o{ erp_service_contract_billing : contract_id
  erp_service_contracts |o--o{ erp_service_requests : service_contract_id
  p2p_requests |o--o{ erp_service_materials : pr_id
  store_items |o--o{ erp_service_materials : store_item_id
  erp_projects |o--o{ sales_order_schedules : erp_project_id
```
*Figure 11. Machines sold, service requests, visits, materials, contracts.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `crm_organizations` | `erp_projects` | `customer_id` | yes |
| `crm_organizations` | `erp_service_contracts` | `customer_id` | no |
| `products` | `erp_projects` | `product_id` | yes |
| `erp_projects` | `erp_service_requests`, `erp_project_attachments`, `erp_project_letters`, `erp_service_contract_machines` | `project_id` | no |
| `erp_service_requests` | `erp_service_materials`, `erp_service_visits`, `erp_service_request_attachments` | `service_request_id` | no |
| `erp_service_materials` | `erp_service_material_attachments` | `service_material_id` | no |
| `erp_project_attachments` | `erp_project_attachment_shares` | `attachment_id` | no |
| `erp_service_contracts` | `erp_service_contract_machines`, `erp_service_contract_billing` | `contract_id` | no |
| `erp_service_contracts` | `erp_service_requests` | `service_contract_id` | yes |
| `p2p_requests` | `erp_service_materials` | `pr_id` | yes |
| `store_items` | `erp_service_materials` | `store_item_id` | yes |
| `erp_projects` | `sales_order_schedules` | `erp_project_id` (on the schedule) | yes |

In the application a machine is called a "machine" or "project" (serial number such as `PEW-78`). The table keeps the older name `erp_projects`. Serial number is unique, including soft-deleted rows.

## 13. Maintenance, electrical and hydraulic
```mermaid
erDiagram
  maintenance_assets ||--o{ maintenance_requests : asset_id
  maintenance_assets ||--o{ maintenance_work_orders : asset_id
  maintenance_assets ||--o{ maintenance_pm_plans : asset_id
  maintenance_assets ||--o{ maintenance_measuring_points : asset_id
  maintenance_requests |o--o{ maintenance_work_orders : request_id
  maintenance_pm_plans |o--o{ maintenance_work_orders : pm_plan_id
  maintenance_work_orders ||--o{ maintenance_work_order_tasks : work_order_id
  maintenance_work_orders ||--o{ maintenance_work_order_spares : work_order_id
  store_items ||--o{ maintenance_work_order_spares : store_item_id
  maintenance_work_orders ||--o{ maintenance_wo_purchase_requests : work_order_id
  p2p_requests ||--o{ maintenance_wo_purchase_requests : p2p_request_id
  electrical_jobs ||--o{ electrical_panels : job_id
  electrical_jobs ||--o{ electrical_cables : job_id
  electrical_jobs ||--o{ electrical_tests : job_id
  electrical_jobs ||--o{ electrical_drawings : job_id
  electrical_jobs ||--o{ electrical_bom_items : job_id
  electrical_jobs ||--o{ electrical_issues : job_id
  hyd_systems |o--o{ hyd_circuits : system_id
  hyd_systems |o--o{ hyd_tests : system_id
  hyd_systems ||--o{ hyd_service_records : system_id
  hyd_systems ||--o{ hyd_maintenance_plans : system_id
  hyd_boms ||--o{ hyd_bom_items : bom_id
  hyd_components ||--o{ hyd_bom_items : component_id
```
*Figure 12. Maintenance (plant assets), electrical jobs, hydraulic systems.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `maintenance_assets` | `maintenance_requests`, `maintenance_work_orders`, `maintenance_pm_plans`, `maintenance_measuring_points` | `asset_id` | no |
| `maintenance_requests` | `maintenance_work_orders` | `request_id` | yes |
| `maintenance_pm_plans` | `maintenance_work_orders` | `pm_plan_id` | yes |
| `maintenance_work_orders` | `maintenance_work_order_tasks`, `maintenance_work_order_spares`, `maintenance_wo_purchase_requests` | `work_order_id` | no |
| `store_items` | `maintenance_work_order_spares` | `store_item_id` | no |
| `p2p_requests` | `maintenance_wo_purchase_requests` | `p2p_request_id` | no |
| `electrical_jobs` | panels, cables, tests, drawings, BOM items, issues | `job_id` | no |
| `hyd_systems` | `hyd_circuits`, `hyd_tests` | `system_id` | yes |
| `hyd_systems` | `hyd_service_records`, `hyd_maintenance_plans` | `system_id` | no |
| `hyd_boms` | `hyd_bom_items` | `bom_id` | no |
| `hyd_components` | `hyd_bom_items` | `component_id` | no |

## 14. Finance
```mermaid
erDiagram
  account_groups |o--o{ gl_accounts : group_id
  journal_entries ||--o{ journal_entry_lines : journal_entry_id
  gl_accounts ||--o{ journal_entry_lines : gl_account_id
  cost_centers |o--o{ journal_entry_lines : cost_center_id
  vendors |o--o{ journal_entry_lines : vendor_id
  crm_organizations |o--o{ journal_entry_lines : customer_id
  journal_entries |o--o{ journal_entries : reverses_journal_entry_id
  vendors ||--o{ vendor_invoices : vendor_id
  vendor_invoices ||--o{ vendor_invoice_lines : vendor_invoice_id
  p2p_purchase_orders |o--o{ vendor_invoices : purchase_order_id
  journal_entries |o--o{ vendor_invoices : journal_entry_id
  crm_organizations ||--o{ ar_transactions : customer_id
  ar_transactions ||--o{ ar_transaction_lines : ar_transaction_id
  journal_entries |o--o{ ar_transactions : journal_entry_id
  bank_accounts ||--o{ payment_transactions : bank_account_id
  vendor_invoices |o--o{ payment_transactions : vendor_invoice_id
  ar_transactions |o--o{ payment_transactions : ar_transaction_id
  accounts_payment_proposals ||--o{ accounts_payment_proposal_lines : proposal_id
  bank_accounts ||--o{ accounts_bank_statements : bank_account_id
  accounts_bank_statements ||--o{ accounts_bank_statement_lines : statement_id
  gl_accounts |o--o{ bank_accounts : gl_account_id
  accounts_fixed_assets ||--o{ accounts_depreciation_run_lines : fixed_asset_id
  accounts_depreciation_runs ||--o{ accounts_depreciation_run_lines : depreciation_run_id
```
*Figure 13. Finance: ledger, vendor invoices, customer invoices, payments, bank statements, fixed assets.*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `account_groups` | `gl_accounts` | `group_id` | yes |
| `journal_entries` | `journal_entry_lines` | `journal_entry_id` | no |
| `journal_entries` | itself (reversal) | `reverses_journal_entry_id` | yes |
| `gl_accounts` | `journal_entry_lines` | `gl_account_id` | no |
| `cost_centers`, `vendors`, `crm_organizations` | `journal_entry_lines` | `cost_center_id`, `vendor_id`, `customer_id` | yes |
| `vendors` | `vendor_invoices` | `vendor_id` | no |
| `vendor_invoices` | `vendor_invoice_lines` | `vendor_invoice_id` | no |
| `p2p_purchase_orders` | `vendor_invoices` | `purchase_order_id` | yes |
| `journal_entries` | `vendor_invoices`, `ar_transactions` | `journal_entry_id` | yes |
| `crm_organizations` | `ar_transactions` | `customer_id` | no |
| `ar_transactions` | `ar_transaction_lines` | `ar_transaction_id` | no |
| `bank_accounts` | `payment_transactions`, `accounts_bank_statements` | `bank_account_id` | no |
| `vendor_invoices`, `ar_transactions` | `payment_transactions` | `vendor_invoice_id`, `ar_transaction_id` | yes |
| `accounts_payment_proposals` | `accounts_payment_proposal_lines` | `proposal_id` | no |
| `accounts_bank_statements` | `accounts_bank_statement_lines` | `statement_id` | no |
| `gl_accounts` | `bank_accounts` | `gl_account_id` | yes |
| `accounts_fixed_assets`, `accounts_depreciation_runs` | `accounts_depreciation_run_lines` | `fixed_asset_id`, `depreciation_run_id` | no |

`vendors` lives in the `accounts` area and is the single vendor master shared by Finance, Purchase, Store and Quality (by owner decision, procurement redesign 2026-10-07).

## 15. HR
```mermaid
erDiagram
  users |o--o| hr_employee_profiles : user_id
  departments |o--o{ hr_employee_profiles : department_id
  hr_designations |o--o{ hr_employee_profiles : designation_id
  hr_grades |o--o{ hr_designations : grade_id
  hr_grades |o--o{ hr_employee_profiles : grade_id
  branches |o--o{ hr_employee_profiles : branch_id
  hr_shifts |o--o{ hr_employee_profiles : shift_id
  hr_lifecycle_events |o--o{ hr_employee_assignments : source_event_id
  hr_lifecycle_events ||--o{ hr_checklist_items : event_id
  hr_leave_types ||--o{ hr_leave_requests : leave_type_id
  hr_leave_types ||--o{ hr_leave_balances : leave_type_id
  hr_expense_claims ||--o{ hr_expense_claim_items : claim_id
  hr_travel_requests |o--o{ hr_expense_claims : travel_request_id
  hr_safety_incidents ||--o{ hr_safety_actions : incident_id
  hr_safety_incidents ||--o{ hr_safety_incident_persons : incident_id
  hr_shifts |o--o{ hr_attendance : shift_id
  hr_shift_patterns |o--o{ hr_shift_roster : pattern_id
  hr_assets ||--o{ hr_asset_assignments : asset_id
```
*Figure 14. HR: profile, structure, leave, expenses, safety, shifts. Payroll is outside the portal (by owner decision, HR scope note).*

| Parent | Child | Column | Optional |
|---|---|---|---|
| `users` | `hr_employee_profiles` | `user_id` (unique) | yes |
| `departments`, `branches`, `hr_designations`, `hr_grades`, `hr_shifts` | `hr_employee_profiles` | `department_id`, `branch_id`, `designation_id`, `grade_id`, `shift_id` | yes |
| `hr_grades` | `hr_designations` | `grade_id` | yes |
| `hr_lifecycle_events` | `hr_checklist_items`, `hr_employee_assignments` | `event_id`, `source_event_id` | no, yes |
| `hr_leave_types` | `hr_leave_requests`, `hr_leave_balances` | `leave_type_id` | no |
| `hr_expense_claims` | `hr_expense_claim_items` | `claim_id` | no |
| `hr_travel_requests` | `hr_expense_claims` | `travel_request_id` | yes |
| `hr_safety_incidents` | `hr_safety_actions`, `hr_safety_incident_persons` | `incident_id` | no |
| `hr_shifts` | `hr_attendance` | `shift_id` | yes |
| `hr_shift_patterns` | `hr_shift_roster` | `pattern_id` | yes |
| `hr_assets` | `hr_asset_assignments` | `asset_id` | no |

## Open points
- verify: Mermaid renders in the Git host and in the PDF pack. If a diagram is too large for the PDF page, split it by sub-area.
- verify: the R&D to CRM link has no foreign key. Decide whether to keep it application-only (see [Relationships](relationships.md)).
- The diagrams are drawn from the dictionary of 2026-11-25. Models changed in uncommitted work at that date (P2P, accounts payment proposals, store routes) may add columns that are not shown here.
- Finance diagram omits controlling (`co_*`), credit, dunning and dispute tables; see the [accounts dictionary page](../12-reference/database/accounts.md).

## Related documents
- [Database design](schema.md) · [Relationships](relationships.md) · [Indexes](indexes.md)
- [Database dictionary (generated)](../12-reference/database/README.md)
