# Database dictionary: sales

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


13 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `sales_approvals`

Model: `SalesApproval`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entity_type` | VARCHAR(30) | NN |  |  |
| `entity_id` | INTEGER | NN |  |  |
| `revision` | INTEGER | NN | 1 |  |
| `level` | VARCHAR(20) | NN |  |  |
| `approver_id` | INTEGER | NN |  | users.id |
| `decision` | VARCHAR(20) | NN |  |  |
| `comment` | TEXT |  |  |  |
| `stand_in` | BOOLEAN | NN | False |  |
| `decided_at` | DATETIME | NN |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_approvals_entity_id` (entity_id); `ix_sales_approvals_entity_type` (entity_type)

## `sales_attachments`

Model: `SalesAttachment`. Polymorphic attachments for orders, amendments and DP extensions.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `entity_type` | VARCHAR(30) | NN |  |  |
| `entity_id` | INTEGER | NN |  |  |
| `doc_type` | VARCHAR(30) | NN | other |  |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_by_name` | VARCHAR(150) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_sales_attachments_entity_id` (entity_id); `ix_sales_attachments_entity_type` (entity_type)

## `sales_billing_plan_lines`

Model: `SalesBillingPlanLine`. One payment / billing milestone. Percentages of an SO must add up to 100.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `sequence` | INTEGER | NN | 1 |  |
| `milestone_type` | VARCHAR(30) | NN |  |  |
| `description` | VARCHAR(255) |  |  |  |
| `percent` | NUMERIC(7, 3) | NN | 0 |  |
| `amount` | NUMERIC(18, 2) | NN | 0 |  |
| `per_unit` | BOOLEAN | NN | False |  |
| `due_days` | INTEGER |  |  |  |
| `recovers_advance_percent` | NUMERIC(7, 3) |  |  |  |
| `status` | VARCHAR(20) | NN | not_due |  |
| `triggered_at` | DATETIME |  |  |  |
| `invoiced_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `invoice_requested_at` | DATETIME |  |  |  |
| `invoice_requested_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_billing_plan_lines_so_id` (so_id)

## `sales_delivery_events`

Model: `SalesDeliveryEvent`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `schedule_id` | INTEGER | NN |  | sales_order_schedules.id |
| `so_line_id` | INTEGER | NN |  | sales_order_lines.id |
| `event` | VARCHAR(20) | NN |  |  |
| `quantity` | NUMERIC(18, 4) | NN | 1 |  |
| `event_date` | DATE | NN |  |  |
| `reference` | VARCHAR(150) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `source` | VARCHAR(20) | NN | manual |  |
| `material_issue_id` | INTEGER |  |  | store_material_issues.id |
| `rrv_build_id` | INTEGER |  |  | production_rrv_builds.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `reversed_at` | DATETIME |  |  |  |
| `reversed_by_id` | INTEGER |  |  | users.id |
| `reverse_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_delivery_events_material_issue_id` (material_issue_id); `ix_sales_delivery_events_schedule_id` (schedule_id); `ix_sales_delivery_events_so_id` (so_id)

## `sales_delivery_extensions`

Model: `SalesDeliveryExtension`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `schedule_ids` | JSON | NN | fn |  |
| `requested_on` | DATE | NN |  |  |
| `requested_new_date` | DATE | NN |  |  |
| `reason_category` | VARCHAR(20) | NN |  |  |
| `reason` | TEXT | NN |  |  |
| `customer_letter_ref` | VARCHAR(150) |  |  |  |
| `customer_letter_date` | DATE |  |  |  |
| `granted_new_date` | DATE |  |  |  |
| `with_ld` | BOOLEAN |  |  |  |
| `token_penalty_amount` | NUMERIC(18, 2) |  |  |  |
| `status` | VARCHAR(20) | NN | requested |  |
| `decision_remarks` | TEXT |  |  |  |
| `decided_at` | DATETIME |  |  |  |
| `decided_by_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_delivery_extensions_so_id` (so_id); `ix_sales_delivery_extensions_status` (status)

## `sales_invoice_links`

Model: `SalesInvoiceLink`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ar_transaction_id` | INTEGER | NN |  | ar_transactions.id |
| `ar_transaction_line_id` | INTEGER |  |  | ar_transaction_lines.id |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `so_line_id` | INTEGER | NN |  | sales_order_lines.id |
| `billing_plan_line_id` | INTEGER | NN |  | sales_billing_plan_lines.id |
| `schedule_id` | INTEGER |  |  | sales_order_schedules.id |
| `quantity` | NUMERIC(18, 4) | NN | 0 |  |
| `taxable_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_invoice_links_ar_transaction_id` (ar_transaction_id); `ix_sales_invoice_links_billing_plan_line_id` (billing_plan_line_id); `ix_sales_invoice_links_schedule_id` (schedule_id); `ix_sales_invoice_links_so_id` (so_id); `ix_sales_invoice_links_so_line_id` (so_line_id)

## `sales_order_amendments`

Model: `SalesOrderAmendment`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `amendment_no` | INTEGER | NN |  |  |
| `customer_amendment_ref` | VARCHAR(150) |  |  |  |
| `customer_amendment_date` | DATE |  |  |  |
| `reason` | TEXT | NN |  |  |
| `proposed` | JSON | NN | fn |  |
| `changes` | JSON | NN | fn |  |
| `value_change` | NUMERIC(18, 2) | NN | 0 |  |
| `new_grand_total` | NUMERIC(18, 2) | NN | 0 |  |
| `deviation_flags` | JSON | NN | fn |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `required_approval_level` | VARCHAR(20) |  |  |  |
| `approval_round` | INTEGER | NN | 0 |  |
| `submitted_at` | DATETIME |  |  |  |
| `submitted_by_id` | INTEGER |  |  | users.id |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `rejection_reason` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_order_amendments_so_id` (so_id); `ix_sales_order_amendments_status` (status)

## `sales_order_crm_documents`

Model: `SalesOrderCrmDocument`. A CRM document (of the order's source inquiry / tender) linked to a sales

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `sales_order_id` | INTEGER | NN |  | sales_orders.id |
| `crm_document_id` | INTEGER | NN |  | crm_documents.id |
| `linked_by_id` | INTEGER |  |  | users.id |
| `linked_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_order_crm_documents_crm_document_id` (crm_document_id); `ix_sales_order_crm_documents_sales_order_id` (sales_order_id)

## `sales_order_lines`

Model: `SalesOrderLine`. What was sold. `qty_*` progress columns are maintained by the service.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `line_number` | INTEGER | NN |  |  |
| `line_type` | VARCHAR(20) | NN | rrv |  |
| `crm_product_id` | INTEGER |  |  | crm_products.id |
| `product_id` | INTEGER |  |  | products.id |
| `list_price` | NUMERIC(18, 4) |  |  |  |
| `price_condition_id` | INTEGER |  |  | product_price_conditions.id |
| `price_override_reason` | TEXT |  |  |  |
| `product_item_id` | INTEGER |  |  | store_items.id |
| `rrv_model` | VARCHAR(200) |  |  |  |
| `description` | TEXT | NN |  |  |
| `specification` | TEXT |  |  |  |
| `customer_line_ref` | VARCHAR(150) |  |  |  |
| `hsn_sac_code` | VARCHAR(20) |  |  |  |
| `uom` | VARCHAR(20) | NN | NOS |  |
| `quantity` | NUMERIC(18, 4) | NN | 1 |  |
| `unit_price` | NUMERIC(18, 4) | NN | 0 |  |
| `discount_percent` | NUMERIC(7, 3) | NN | 0 |  |
| `discount_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `taxable_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `gst_rate` | NUMERIC(7, 3) | NN | 18 |  |
| `gst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `line_total` | NUMERIC(18, 2) | NN | 0 |  |
| `qty_scheduled` | NUMERIC(18, 4) | NN | 0 |  |
| `qty_dispatched` | NUMERIC(18, 4) | NN | 0 |  |
| `qty_delivered` | NUMERIC(18, 4) | NN | 0 |  |
| `qty_invoiced` | NUMERIC(18, 4) | NN | 0 |  |
| `qty_cancelled` | NUMERIC(18, 4) | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_order_lines_product_id` (product_id); `ix_sales_order_lines_so_id` (so_id)

## `sales_order_schedules`

Model: `SalesOrderSchedule`. One delivery lot — for `rrv` lines one row per vehicle (qty 1), each with

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `so_line_id` | INTEGER | NN |  | sales_order_lines.id |
| `sequence` | INTEGER | NN | 1 |  |
| `quantity` | NUMERIC(18, 4) | NN | 1 |  |
| `consignee_name` | VARCHAR(255) |  |  |  |
| `consignee_address` | TEXT |  |  |  |
| `consignee_gstin` | VARCHAR(30) |  |  |  |
| `consignee_state_code` | VARCHAR(10) |  |  |  |
| `consignee_contact_name` | VARCHAR(150) |  |  |  |
| `consignee_contact_phone` | VARCHAR(50) |  |  |  |
| `ship_to_address_id` | INTEGER |  |  | crm_org_addresses.id |
| `contract_delivery_date` | DATE |  |  |  |
| `current_delivery_date` | DATE |  |  |  |
| `committed_date` | DATE |  |  |  |
| `rrv_build_id` | INTEGER |  |  | production_rrv_builds.id |
| `erp_project_id` | INTEGER |  |  | erp_projects.id |
| `status` | VARCHAR(20) | NN | open |  |
| `dispatched_on` | DATE |  |  |  |
| `delivered_on` | DATE |  |  |  |
| `commissioned_on` | DATE |  |  |  |
| `qty_dispatched` | NUMERIC(18, 4) | NN | 0 |  |
| `qty_delivered` | NUMERIC(18, 4) | NN | 0 |  |
| `dispatch_reference` | VARCHAR(150) |  |  |  |
| `delivery_reference` | VARCHAR(150) |  |  |  |
| `commissioning_reference` | VARCHAR(150) |  |  |  |
| `ld_weeks` | INTEGER |  |  |  |
| `ld_amount` | NUMERIC(18, 2) |  |  |  |
| `ld_computed_at` | DATETIME |  |  |  |
| `ld_waived` | BOOLEAN | NN | False |  |
| `ld_free_until` | DATE |  |  |  |
| `risk_flag` | VARCHAR(20) |  |  |  |
| `warranty_start` | DATE |  |  |  |
| `warranty_end` | DATE |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_order_schedules_current_delivery_date` (current_delivery_date); `ix_sales_order_schedules_rrv_build_id` (rrv_build_id); `ix_sales_order_schedules_so_id` (so_id); `ix_sales_order_schedules_so_line_id` (so_line_id); `ix_sales_order_schedules_status` (status); `uq_sales_schedule_live_build` (rrv_build_id) unique

## `sales_order_service_requests`

Model: `SalesOrderServiceRequest`. The service requests (SRs) a Service order bills for — one order, one or

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `service_request_id` | INTEGER | NN |  | erp_service_requests.id |

Indexes: `ix_sales_order_service_requests_service_request_id` (service_request_id); `ix_sales_order_service_requests_so_id` (so_id)

## `sales_orders`

Model: `SalesOrder`. One customer contract (one PO / LOA). `so_number` is issued only at

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lock_version` | INTEGER | NN | 1 |  |
| `lock_changed_by_id` | INTEGER |  |  |  |
| `so_number` | VARCHAR(50) | U |  |  |
| `status` | VARCHAR(30) | NN | draft |  |
| `order_type` | VARCHAR(20) | NN | road_rail_vehicle |  |
| `order_category` | VARCHAR(20) | NN | new_project |  |
| `service_machine_id` | INTEGER |  |  | erp_projects.id |
| `customer_id` | INTEGER | NN |  | crm_organizations.id |
| `customer_contact_id` | INTEGER |  |  | crm_org_contacts.id |
| `source_type` | VARCHAR(20) | NN | direct |  |
| `source_inquiry_id` | INTEGER |  |  | crm_inquiries.id |
| `source_tender_id` | INTEGER |  |  | crm_tenders.id |
| `source_quotation_id` | INTEGER |  |  | crm_quotations.id |
| `source_quotation_number` | VARCHAR(100) |  |  |  |
| `customer_po_number` | VARCHAR(100) |  |  |  |
| `customer_po_date` | DATE |  |  |  |
| `customer_po_received_date` | DATE |  |  |  |
| `loa_number` | VARCHAR(100) |  |  |  |
| `loa_date` | DATE |  |  |  |
| `contract_reference` | VARCHAR(150) |  |  |  |
| `purchaser_name` | VARCHAR(255) |  |  |  |
| `paying_authority` | VARCHAR(255) |  |  |  |
| `customer_name` | VARCHAR(255) |  |  |  |
| `billing_address` | TEXT |  |  |  |
| `customer_gstin` | VARCHAR(30) |  |  |  |
| `place_of_supply_state_code` | VARCHAR(10) |  |  |  |
| `customer_state` | VARCHAR(100) |  |  |  |
| `currency` | VARCHAR(3) | NN | INR |  |
| `price_basis` | VARCHAR(20) | NN | for_destination |  |
| `freight_terms` | VARCHAR(255) |  |  |  |
| `insurance_terms` | VARCHAR(255) |  |  |  |
| `payment_terms_label` | VARCHAR(255) |  |  |  |
| `subtotal` | NUMERIC(18, 2) | NN | 0 |  |
| `discount_total` | NUMERIC(18, 2) | NN | 0 |  |
| `taxable_total` | NUMERIC(18, 2) | NN | 0 |  |
| `gst_total` | NUMERIC(18, 2) | NN | 0 |  |
| `grand_total` | NUMERIC(18, 2) | NN | 0 |  |
| `inspection_agency` | VARCHAR(30) |  |  |  |
| `third_party_inspection_required` | BOOLEAN | NN | False |  |
| `ld_applicable` | BOOLEAN | NN | True |  |
| `ld_rate_percent` | NUMERIC(7, 3) |  |  |  |
| `ld_rate_period` | VARCHAR(10) |  |  |  |
| `ld_basis` | VARCHAR(20) |  |  |  |
| `ld_max_percent` | NUMERIC(7, 3) |  |  |  |
| `warranty_months_from_delivery` | INTEGER |  |  |  |
| `warranty_months_from_commissioning` | INTEGER |  |  |  |
| `warranty_rule` | VARCHAR(30) |  |  |  |
| `warranty_terms_text` | TEXT |  |  |  |
| `pbg_required` | BOOLEAN | NN | False |  |
| `pbg_percent` | NUMERIC(7, 3) |  |  |  |
| `pbg_due_days` | INTEGER |  |  |  |
| `delivery_terms_text` | TEXT |  |  |  |
| `special_conditions` | TEXT |  |  |  |
| `hire_start_date` | DATE |  |  |  |
| `hire_end_date` | DATE |  |  |  |
| `hire_rate_basis` | VARCHAR(20) |  |  |  |
| `hire_site` | TEXT |  |  |  |
| `security_deposit` | NUMERIC(18, 2) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `sales_owner_id` | INTEGER |  |  | users.id |
| `branch_id` | INTEGER |  |  | branches.id |
| `deviation_flags` | JSON | NN | fn |  |
| `required_approval_level` | VARCHAR(20) |  |  |  |
| `approval_round` | INTEGER | NN | 0 |  |
| `submitted_at` | DATETIME |  |  |  |
| `submitted_by_id` | INTEGER |  |  | users.id |
| `confirmed_at` | DATETIME |  |  |  |
| `confirmed_by_id` | INTEGER |  |  | users.id |
| `oa_issued_at` | DATETIME |  |  |  |
| `oa_issued_by_id` | INTEGER |  |  | users.id |
| `amendment_no` | INTEGER | NN | 0 |  |
| `held_from_status` | VARCHAR(30) |  |  |  |
| `hold_reason` | TEXT |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `short_close_reason` | TEXT |  |  |  |
| `close_reason` | TEXT |  |  |  |
| `return_comment` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |
| `is_deleted` | BOOLEAN | NN | False |  |
| `deleted_at` | DATETIME |  |  |  |

Indexes: `ix_sales_orders_customer_id` (customer_id); `ix_sales_orders_customer_po_number` (customer_po_number); `ix_sales_orders_service_machine_id` (service_machine_id); `ix_sales_orders_so_number` (so_number) unique; `ix_sales_orders_source_inquiry_id` (source_inquiry_id); `ix_sales_orders_source_tender_id` (source_tender_id); `ix_sales_orders_status` (status)

## `sales_proforma_invoices`

Model: `SalesProformaInvoice`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `pi_number` | VARCHAR(50) | NN U |  |  |
| `so_id` | INTEGER | NN |  | sales_orders.id |
| `billing_line_id` | INTEGER | NN |  | sales_billing_plan_lines.id |
| `pi_date` | DATE | NN |  |  |
| `valid_until` | DATE |  |  |  |
| `place_of_supply_state_code` | VARCHAR(10) |  |  |  |
| `interstate` | BOOLEAN | NN | False |  |
| `taxable_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `cgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `sgst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `igst_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `total_amount` | NUMERIC(18, 2) | NN | 0 |  |
| `lines` | JSON |  |  |  |
| `remarks` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | issued |  |
| `cancel_reason` | TEXT |  |  |  |
| `cancelled_at` | DATETIME |  |  |  |
| `cancelled_by_id` | INTEGER |  |  | users.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_sales_proforma_invoices_billing_line_id` (billing_line_id); `ix_sales_proforma_invoices_pi_number` (pi_number) unique; `ix_sales_proforma_invoices_so_id` (so_id); `ix_sales_proforma_invoices_status` (status)

