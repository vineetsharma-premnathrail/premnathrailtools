# Database dictionary: p2p

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata (`app.db.base.Base`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


29 tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.

## `p2p_goods_receipt_attachments`

Model: `P2PGoodsReceiptAttachment`. The vendor's tax invoice / delivery challan (or another paper) attached to a GRN

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `goods_receipt_id` | INTEGER | NN |  | p2p_goods_receipts.id |
| `doc_type` | VARCHAR(20) | NN | other |  |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `uploaded_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_goods_receipt_attachments_goods_receipt_id` (goods_receipt_id)

## `p2p_goods_receipt_items`

Model: `P2PGoodsReceiptItem`. One PO line item's receipt + quality-inspection result. quality_status

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `goods_receipt_id` | INTEGER | NN |  | p2p_goods_receipts.id |
| `po_item_id` | INTEGER | NN |  | p2p_purchase_order_items.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `unit` | VARCHAR(20) |  |  |  |
| `ordered_quantity` | FLOAT | NN |  |  |
| `received_quantity` | FLOAT | NN |  |  |
| `invoice_quantity` | FLOAT |  |  |  |
| `bin_id` | INTEGER |  |  | store_bins.id |
| `serial_numbers` | JSONB |  |  |  |
| `accepted_quantity` | FLOAT |  |  |  |
| `rejected_quantity` | FLOAT |  |  |  |
| `returned_quantity` | FLOAT | NN | 0 |  |
| `rejected_returned_quantity` | FLOAT | NN | 0 |  |
| `quality_status` | VARCHAR(20) | NN | pending |  |
| `receipt_posting` | VARCHAR(10) |  |  |  |
| `pre_po_qty` | FLOAT | NN | 0 |  |
| `rejection_reason` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_goods_receipt_items_order_project_element_id` (order_project_element_id); `ix_p2p_goods_receipt_items_order_project_id` (order_project_id); `ix_p2p_goods_receipt_items_store_item_id` (store_item_id)

## `p2p_goods_receipts`

Model: `P2PGoodsReceipt`. A goods receipt note against one Purchase Order — the real,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `grn_number` | VARCHAR(50) | NN U |  |  |
| `purchase_order_id` | INTEGER | NN |  | p2p_purchase_orders.id |
| `store_location_id` | INTEGER |  |  | store_locations.id |
| `status` | VARCHAR(20) | NN | draft |  |
| `received_date` | DATE | NN |  |  |
| `received_by_id` | INTEGER |  |  | users.id |
| `remarks` | TEXT |  |  |  |
| `inspected_by_id` | INTEGER |  |  | users.id |
| `inspected_at` | DATETIME |  |  |  |
| `reversed_by_id` | INTEGER |  |  | users.id |
| `reversed_at` | DATETIME |  |  |  |
| `reversal_reason` | TEXT |  |  |  |
| `gate_entry_number` | VARCHAR(50) |  |  |  |
| `gate_entry_at` | DATETIME |  |  |  |
| `vendor_invoice_number` | VARCHAR(100) |  |  |  |
| `vendor_invoice_date` | DATE |  |  |  |
| `delivery_challan_number` | VARCHAR(100) |  |  |  |
| `delivery_challan_date` | DATE |  |  |  |
| `eway_bill_number` | VARCHAR(30) |  |  |  |
| `vehicle_number` | VARCHAR(30) |  |  |  |
| `transporter_name` | VARCHAR(150) |  |  |  |
| `lr_number` | VARCHAR(50) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_goods_receipts_gate_entry_number` (gate_entry_number); `ix_p2p_goods_receipts_grn_number` (grn_number) unique; `ix_p2p_goods_receipts_purchase_order_id` (purchase_order_id); `ix_p2p_goods_receipts_vendor_invoice_number` (vendor_invoice_number)

## `p2p_landed_cost_allocations`

Model: `P2PLandedCostAllocation`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `voucher_id` | INTEGER | NN |  | p2p_landed_cost_vouchers.id |
| `po_item_id` | INTEGER | NN |  | p2p_purchase_order_items.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `basis_qty` | FLOAT | NN | 0 |  |
| `basis_value` | FLOAT | NN | 0 |  |
| `allocated_amount` | FLOAT | NN | 0 |  |
| `to_stock` | FLOAT | NN | 0 |  |
| `to_consumption` | FLOAT | NN | 0 |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_landed_cost_allocations_voucher_id` (voucher_id)

## `p2p_landed_cost_vouchers`

Model: `P2PLandedCostVoucher`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `voucher_number` | VARCHAR(50) | NN U |  |  |
| `purchase_order_id` | INTEGER | NN |  | p2p_purchase_orders.id |
| `voucher_date` | DATE | NN |  |  |
| `charge_type` | VARCHAR(20) | NN |  |  |
| `description` | VARCHAR(200) |  |  |  |
| `basis` | VARCHAR(10) | NN | value |  |
| `amount` | FLOAT | NN |  |  |
| `gst_rate` | FLOAT |  |  |  |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `bill_reference` | VARCHAR(100) |  |  |  |
| `value_to_stock` | FLOAT | NN | 0 |  |
| `value_to_consumption` | FLOAT | NN | 0 |  |
| `status` | VARCHAR(20) | NN | posted |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_landed_cost_vouchers_purchase_order_id` (purchase_order_id); `ix_p2p_landed_cost_vouchers_voucher_number` (voucher_number) unique

## `p2p_po_amendments`

Model: `P2PPOAmendment`. ME22N change of a released PO: quantity / price / delivery date edits,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `purchase_order_id` | INTEGER | NN |  | p2p_purchase_orders.id |
| `amendment_no` | INTEGER | NN |  |  |
| `reason` | TEXT | NN |  |  |
| `status` | VARCHAR(20) | NN | pending_approval |  |
| `changes` | JSON | NN | fn |  |
| `before` | JSON | NN | fn |  |
| `after` | JSON | NN | fn |  |
| `old_total` | FLOAT |  |  |  |
| `new_total` | FLOAT |  |  |  |
| `requested_by_id` | INTEGER |  |  | users.id |
| `decided_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decision_comment` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_po_amendments_purchase_order_id` (purchase_order_id)

## `p2p_po_charges`

Model: `P2PPOCharge`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `purchase_order_id` | INTEGER | NN |  | p2p_purchase_orders.id |
| `charge_type` | VARCHAR(20) | NN |  |  |
| `description` | VARCHAR(200) |  |  |  |
| `basis` | VARCHAR(10) | NN | value |  |
| `amount` | FLOAT | NN |  |  |
| `gst_rate` | FLOAT |  |  |  |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_po_charges_purchase_order_id` (purchase_order_id)

## `p2p_purchase_order_items`

Model: `P2PPurchaseOrderItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `purchase_order_id` | INTEGER | NN |  | p2p_purchase_orders.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `make` | VARCHAR(100) |  |  |  |
| `part_code` | VARCHAR(100) |  |  |  |
| `specification` | TEXT |  |  |  |
| `unit` | VARCHAR(20) |  |  |  |
| `quantity` | FLOAT | NN | 1 |  |
| `unit_price` | FLOAT |  |  |  |
| `tax_rate` | FLOAT |  |  |  |
| `line_total` | FLOAT |  |  |  |
| `item_category` | VARCHAR(10) |  |  |  |
| `pr_item_id` | INTEGER |  |  | p2p_request_items.id |
| `delivery_date` | DATE |  |  |  |
| `ship_to_location_id` | INTEGER |  |  | store_locations.id |
| `vendor_quotation_item_id` | INTEGER |  |  | p2p_vendor_quotation_items.id |
| `price_source` | VARCHAR(20) |  |  |  |
| `price_override_reason` | TEXT |  |  |  |
| `closed_short_qty` | FLOAT | NN | 0 |  |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_purchase_order_items_order_project_element_id` (order_project_element_id); `ix_p2p_purchase_order_items_order_project_id` (order_project_id); `ix_p2p_purchase_order_items_pr_item_id` (pr_item_id); `ix_p2p_purchase_order_items_store_item_id` (store_item_id)

## `p2p_purchase_orders`

Model: `P2PPurchaseOrder`. A formal Purchase Order, optionally raised against a P2PRequest

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `lock_version` | INTEGER | NN | 1 |  |
| `lock_changed_by_id` | INTEGER |  |  |  |
| `po_number` | VARCHAR(50) | NN U |  |  |
| `p2p_request_id` | INTEGER |  |  | p2p_requests.id |
| `vendor_id` | INTEGER |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `status` | VARCHAR(30) | NN | draft |  |
| `po_date` | DATE | NN |  |  |
| `expected_delivery` | DATE |  |  |  |
| `delivery_terms` | TEXT |  |  |  |
| `terms_conditions` | TEXT |  |  |  |
| `revision` | INTEGER | NN | 0 |  |
| `total_value` | FLOAT |  |  |  |
| `internal_order_id` | INTEGER |  |  | internal_orders.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `created_by_id` | INTEGER |  |  | users.id |
| `document_filename` | VARCHAR(255) |  |  |  |
| `document_content_type` | VARCHAR(255) |  |  |  |
| `document_size` | INTEGER |  |  |  |
| `document_sharepoint_path` | VARCHAR(1000) |  |  |  |
| `document_sharepoint_url` | VARCHAR(1000) |  |  |  |
| `document_uploaded_by_id` | INTEGER |  |  |  |
| `document_uploaded_at` | DATETIME |  |  |  |
| `terms_pages` | JSON |  |  |  |
| `sent_to_vendor_at` | DATETIME |  |  |  |
| `sent_to_vendor_by_id` | INTEGER |  |  | users.id |
| `plant_branch_id` | INTEGER |  |  | branches.id |
| `ship_to_location_id` | INTEGER |  |  | store_locations.id |
| `vendor_quotation_id` | INTEGER |  |  | p2p_vendor_quotations.id |
| `rfq_id` | INTEGER |  |  | rfqs.id |
| `amendment_no` | INTEGER | NN | 0 |  |
| `source` | VARCHAR(20) |  |  |  |
| `external_ref` | VARCHAR(100) |  |  |  |
| `store_release_required` | BOOLEAN | NN | False |  |
| `released_to_store_at` | DATETIME |  |  |  |
| `released_to_store_by_id` | INTEGER |  |  | users.id |
| `waiting_on` | VARCHAR(20) |  |  |  |
| `terms_submitted_at` | DATETIME |  |  |  |
| `terms_submitted_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `close_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_purchase_orders_cost_center_id` (cost_center_id); `ix_p2p_purchase_orders_internal_order_id` (internal_order_id); `ix_p2p_purchase_orders_po_number` (po_number) unique; `ix_p2p_purchase_orders_rfq_id` (rfq_id); `ix_p2p_purchase_orders_waiting_on` (waiting_on); `uq_p2p_purchase_orders_source_external_ref` (source, external_ref) unique

## `p2p_request_approvals`

Model: `P2PRequestApproval`. One assigned PR approver slot under the manager-role approval matrix

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `p2p_request_id` | INTEGER | NN |  | p2p_requests.id |
| `role` | VARCHAR(30) | NN |  |  |
| `approver_id` | INTEGER | NN |  | users.id |
| `approver_name` | VARCHAR(150) |  |  |  |
| `approved_at` | DATETIME |  |  |  |
| `comment` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_request_approvals_p2p_request_id` (p2p_request_id)

## `p2p_request_attachments`

Model: `P2PRequestAttachment`. A file uploaded against a P2PRequest, stored in SharePoint (only the

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `p2p_request_id` | INTEGER | NN |  | p2p_requests.id |
| `item_id` | INTEGER |  |  | p2p_request_items.id |
| `doc_type` | VARCHAR(20) | NN | supporting |  |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `p2p_request_items`

Model: `P2PRequestItem`. One item/part line within a P2PRequest — a requester can add multiple.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `p2p_request_id` | INTEGER | NN |  | p2p_requests.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `make` | VARCHAR(100) |  |  |  |
| `part_code` | VARCHAR(100) |  |  |  |
| `unit` | VARCHAR(20) |  |  |  |
| `quantity` | FLOAT | NN | 1 |  |
| `project_inhouse` | VARCHAR(100) |  |  |  |
| `category` | VARCHAR(100) |  |  |  |
| `ship_to` | VARCHAR(255) |  |  |  |
| `buyer_id` | INTEGER |  |  | users.id |
| `fulfillment_status` | VARCHAR(30) | NN | pending |  |
| `stock_status` | VARCHAR(20) |  |  |  |
| `stock_available_qty` | FLOAT |  |  |  |
| `stock_checked_at` | DATETIME |  |  |  |
| `issued_from_location_id` | INTEGER |  |  | store_locations.id |
| `issued_qty` | FLOAT |  |  |  |
| `material_issue_id` | INTEGER |  |  | store_material_issues.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `order_project_element_id` | INTEGER |  |  | pm_project_elements.id |
| `short_closed_qty` | FLOAT | NN | 0 |  |
| `short_closed_reason` | TEXT |  |  |  |
| `short_closed_by_id` | INTEGER |  |  | users.id |
| `short_closed_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_request_items_buyer_id` (buyer_id); `ix_p2p_request_items_order_project_element_id` (order_project_element_id); `ix_p2p_request_items_order_project_id` (order_project_id); `ix_p2p_request_items_store_item_id` (store_item_id)

## `p2p_request_notify_users`

Model: `P2PRequestNotifyUser`. A person the requester asked to be told about the requisition (owner,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `p2p_request_id` | INTEGER | NN |  | p2p_requests.id |
| `user_id` | INTEGER | NN |  | users.id |
| `added_by_id` | INTEGER |  |  | users.id |
| `notified_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_request_notify_users_p2p_request_id` (p2p_request_id); `ix_p2p_request_notify_users_user_id` (user_id)

## `p2p_request_po_approvers`

Model: `P2PRequestPOApprover`. A person the requester picked on the New PR form to approve this PR's

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `p2p_request_id` | INTEGER | NN |  | p2p_requests.id |
| `role` | VARCHAR(30) | NN |  |  |
| `approver_id` | INTEGER | NN |  | users.id |
| `approver_name` | VARCHAR(150) |  |  |  |
| `approved_at` | DATETIME |  |  |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_by_name` | VARCHAR(150) |  |  |  |
| `comment` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_request_po_approvers_approver_id` (approver_id); `ix_p2p_request_po_approvers_p2p_request_id` (p2p_request_id)

## `p2p_requests`

Model: `P2PRequest`. A standalone P2P request raised by any department, tracked and

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `p2p_number` | VARCHAR(50) | NN U |  |  |
| `category_code` | VARCHAR(10) | NN |  |  |
| `project_label` | VARCHAR(255) |  |  |  |
| `account_assignment` | VARCHAR(20) |  |  |  |
| `sales_order_id` | INTEGER |  |  | sales_orders.id |
| `cost_center_id` | INTEGER |  |  | cost_centers.id |
| `work_order_id` | INTEGER |  |  | production_work_orders.id |
| `internal_order_id` | INTEGER |  |  | internal_orders.id |
| `rnd_project_id` | INTEGER |  |  | rnd_projects.id |
| `order_project_id` | INTEGER |  |  | pm_projects.id |
| `project_type` | VARCHAR(10) |  |  |  |
| `purpose` | VARCHAR(20) |  |  |  |
| `approval_scheme` | VARCHAR(20) |  |  |  |
| `required_date` | DATE |  |  |  |
| `requirement_type` | VARCHAR(50) |  |  |  |
| `request_date` | DATE | NN |  |  |
| `department` | VARCHAR(100) |  |  |  |
| `requested_by_id` | INTEGER |  |  | users.id |
| `priority` | VARCHAR(10) | NN | standard |  |
| `approver_id` | INTEGER |  |  | users.id |
| `approver_name` | VARCHAR(150) |  |  |  |
| `department_head_approved_at` | DATETIME |  |  |  |
| `department_head_comment` | TEXT |  |  |  |
| `project_head_id` | INTEGER |  |  | users.id |
| `project_head_name` | VARCHAR(150) |  |  |  |
| `project_head_approved_at` | DATETIME |  |  |  |
| `project_head_comment` | TEXT |  |  |  |
| `plant_head_id` | INTEGER |  |  | users.id |
| `plant_head_name` | VARCHAR(150) |  |  |  |
| `plant_head_approved_at` | DATETIME |  |  |  |
| `plant_head_comment` | TEXT |  |  |  |
| `purchase_head_approved_at` | DATETIME |  |  |  |
| `purchase_head_approved_by_name` | VARCHAR(150) |  |  |  |
| `purchase_head_comment` | TEXT |  |  |  |
| `director_approved_at` | DATETIME |  |  |  |
| `director_approved_by_name` | VARCHAR(150) |  |  |  |
| `director_comment` | TEXT |  |  |  |
| `partner_approved_at` | DATETIME |  |  |  |
| `partner_approved_by_name` | VARCHAR(150) |  |  |  |
| `partner_comment` | TEXT |  |  |  |
| `director_po_approved_at` | DATETIME |  |  |  |
| `director_po_approved_by_id` | INTEGER |  |  | users.id |
| `director_po_approved_by_name` | VARCHAR(150) |  |  |  |
| `director_po_comment` | TEXT |  |  |  |
| `po_approved_by_id` | INTEGER |  |  | users.id |
| `po_approved_by_name` | VARCHAR(150) |  |  |  |
| `po_approved_role` | VARCHAR(30) |  |  |  |
| `po_approved_at` | DATETIME |  |  |  |
| `po_approval_comment` | TEXT |  |  |  |
| `rejected_by_role` | VARCHAR(30) |  |  |  |
| `rejected_by_name` | VARCHAR(150) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `status` | VARCHAR(30) | NN | submitted |  |
| `approved_by_id` | INTEGER |  |  | users.id |
| `approved_at` | DATETIME |  |  |  |
| `rejected_reason` | TEXT |  |  |  |
| `cancelled_reason` | TEXT |  |  |  |
| `closed_by_id` | INTEGER |  |  | users.id |
| `closed_at` | DATETIME |  |  |  |
| `assigned_buyer_id` | INTEGER |  |  | users.id |
| `assignment_date` | DATE |  |  |  |
| `vendor` | VARCHAR(255) |  |  |  |
| `rfq_number` | VARCHAR(100) |  |  |  |
| `quotation` | VARCHAR(255) |  |  |  |
| `quotation_date` | DATE |  |  |  |
| `vendor_comparison` | TEXT |  |  |  |
| `selected_vendor` | VARCHAR(255) |  |  |  |
| `po_number` | VARCHAR(100) |  |  |  |
| `po_date` | DATE |  |  |  |
| `po_value` | FLOAT |  |  |  |
| `expected_delivery` | DATE |  |  |  |
| `ordered_quantity` | FLOAT |  |  |  |
| `received_quantity` | FLOAT |  |  |  |
| `receipt_status` | VARCHAR(20) |  |  |  |
| `grn_number` | VARCHAR(100) |  |  |  |
| `receipt_date` | DATE |  |  |  |
| `receiving_remarks` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_requests_order_project_id` (order_project_id); `ix_p2p_requests_p2p_number` (p2p_number) unique; `ix_p2p_requests_rnd_project_id` (rnd_project_id)

## `p2p_service_entries`

Model: `P2PServiceEntry`. Service entry sheet (SAP ML81N) — how a service PO line (job work

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `ses_number` | VARCHAR(50) | NN U |  |  |
| `purchase_order_id` | INTEGER | NN |  | p2p_purchase_orders.id |
| `po_item_id` | INTEGER | NN |  | p2p_purchase_order_items.id |
| `period_from` | DATE |  |  |  |
| `period_to` | DATE |  |  |  |
| `service_date` | DATE | NN |  |  |
| `quantity` | FLOAT | NN |  |  |
| `description` | TEXT |  |  |  |
| `status` | VARCHAR(20) | NN | draft |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `accepted_by_id` | INTEGER |  |  | users.id |
| `accepted_at` | DATETIME |  |  |  |
| `cancelled_by_id` | INTEGER |  |  | users.id |
| `cancelled_at` | DATETIME |  |  |  |
| `cancel_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_service_entries_po_item_id` (po_item_id); `ix_p2p_service_entries_purchase_order_id` (purchase_order_id); `ix_p2p_service_entries_ses_number` (ses_number) unique

## `p2p_source_list`

Model: `P2PSourceListEntry`. ME01 source list: the vendors approved to supply an Item Master item,

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `store_item_id` | INTEGER | NN |  | store_items.id |
| `vendor_id` | INTEGER | NN |  | vendors.id |
| `valid_from` | DATE |  |  |  |
| `valid_to` | DATE |  |  |  |
| `is_fixed` | BOOLEAN | NN | False |  |
| `is_blocked` | BOOLEAN | NN | False |  |
| `remarks` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_source_list_store_item_id` (store_item_id); `ix_p2p_source_list_vendor_id` (vendor_id)

## `p2p_vendor_quotation_items`

Model: `VendorQuotationItem`. ME47 quotation line: one vendor's price for one PR line. The ME49

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `vendor_quotation_id` | INTEGER | NN |  | p2p_vendor_quotations.id |
| `pr_item_id` | INTEGER | NN |  | p2p_request_items.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `quantity` | FLOAT |  |  |  |
| `unit_price` | FLOAT | NN |  |  |
| `discount_pct` | FLOAT |  |  |  |
| `gst_rate` | FLOAT |  |  |  |
| `delivery_days` | INTEGER |  |  |  |
| `make_offered` | VARCHAR(150) |  |  |  |
| `remarks` | TEXT |  |  |  |
| `is_awarded` | BOOLEAN | NN | False |  |
| `awarded_qty` | FLOAT |  |  |  |
| `award_reason` | TEXT |  |  |  |
| `awarded_by_id` | INTEGER |  |  | users.id |
| `awarded_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_vendor_quotation_items_pr_item_id` (pr_item_id); `ix_p2p_vendor_quotation_items_store_item_id` (store_item_id); `ix_p2p_vendor_quotation_items_vendor_quotation_id` (vendor_quotation_id)

## `p2p_vendor_quotations`

Model: `VendorQuotation`. A single vendor's structured quotation recorded against an RFQ —

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rfq_id` | INTEGER | NN |  | rfqs.id |
| `p2p_request_id` | INTEGER | NN |  | p2p_requests.id |
| `vendor_id` | INTEGER |  |  |  |
| `vendor_name` | VARCHAR(255) | NN |  |  |
| `quoted_price` | FLOAT |  |  |  |
| `delivery_time` | VARCHAR(100) |  |  |  |
| `payment_terms` | TEXT |  |  |  |
| `remarks` | TEXT |  |  |  |
| `technical_status` | VARCHAR(15) | NN | pending |  |
| `technical_remarks` | TEXT |  |  |  |
| `technical_evaluated_by_id` | INTEGER |  |  | users.id |
| `technical_evaluated_at` | DATETIME |  |  |  |
| `commercial_status` | VARCHAR(15) | NN | pending |  |
| `commercial_remarks` | TEXT |  |  |  |
| `commercial_evaluated_by_id` | INTEGER |  |  | users.id |
| `commercial_evaluated_at` | DATETIME |  |  |  |
| `is_selected` | BOOLEAN | NN | False |  |
| `submitted_at` | DATE |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `quote_ref` | VARCHAR(100) |  |  |  |
| `valid_until` | DATE |  |  |  |
| `freight_total` | FLOAT |  |  |  |
| `packing_total` | FLOAT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

## `p2p_vendor_return_items`

Model: `P2PVendorReturnItem`. 

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `vendor_return_id` | INTEGER | NN |  | p2p_vendor_returns.id |
| `grn_item_id` | INTEGER | NN |  | p2p_goods_receipt_items.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `item_name` | VARCHAR(255) | NN |  |  |
| `unit` | VARCHAR(20) |  |  |  |
| `source` | VARCHAR(20) | NN |  |  |
| `quantity` | FLOAT | NN |  |  |
| `unit_rate` | FLOAT |  |  |  |
| `tax_rate` | FLOAT |  |  |  |
| `value` | FLOAT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_vendor_return_items_grn_item_id` (grn_item_id); `ix_p2p_vendor_return_items_vendor_return_id` (vendor_return_id)

## `p2p_vendor_returns`

Model: `P2PVendorReturn`. Return to Vendor (RTV) — goods sent back against a GRN. Posted when

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rtv_number` | VARCHAR(50) | NN U |  |  |
| `purchase_order_id` | INTEGER | NN |  | p2p_purchase_orders.id |
| `goods_receipt_id` | INTEGER | NN |  | p2p_goods_receipts.id |
| `vendor_id` | INTEGER |  |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `store_location_id` | INTEGER |  |  | store_locations.id |
| `return_date` | DATE | NN |  |  |
| `reason` | VARCHAR(30) | NN |  |  |
| `remarks` | TEXT |  |  |  |
| `vehicle_number` | VARCHAR(50) |  |  |  |
| `ncr_id` | INTEGER |  |  | quality_ncrs.id |
| `stock_posted` | BOOLEAN | NN | True |  |
| `debit_note_id` | INTEGER |  |  | accounts_party_notes.id |
| `debit_note_message` | TEXT |  |  |  |
| `total_value` | FLOAT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_p2p_vendor_returns_goods_receipt_id` (goods_receipt_id); `ix_p2p_vendor_returns_purchase_order_id` (purchase_order_id); `ix_p2p_vendor_returns_rtv_number` (rtv_number) unique

## `rfq_attachments`

Model: `RFQAttachment`. A vendor quotation file uploaded against an RFQ, tagged with which

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rfq_id` | INTEGER | NN |  | rfqs.id |
| `vendor_tier` | VARCHAR(2) | NN |  |  |
| `vendor_name` | VARCHAR(255) |  |  |  |
| `vendor_contact` | VARCHAR(50) |  |  |  |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `filename` | VARCHAR(255) | NN |  |  |
| `content_type` | VARCHAR(255) |  |  |  |
| `size` | INTEGER |  |  |  |
| `sharepoint_path` | VARCHAR(1000) |  |  |  |
| `sharepoint_url` | VARCHAR(1000) |  |  |  |
| `created_by_id` | INTEGER |  |  |  |
| `vendor_quotation_id` | INTEGER |  |  | p2p_vendor_quotations.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rfq_attachments_vendor_id` (vendor_id); `ix_rfq_attachments_vendor_quotation_id` (vendor_quotation_id)

## `rfq_items`

Model: `RFQItem`. One purchase-requisition line an RFQ asks quotes for (2026-10-31, multi-buyer split).

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rfq_id` | INTEGER | NN |  | rfqs.id |
| `pr_item_id` | INTEGER | NN |  | p2p_request_items.id |
| `store_item_id` | INTEGER |  |  | store_items.id |
| `quantity` | FLOAT | NN |  |  |
| `withdrawn_at` | DATETIME |  |  |  |
| `withdrawn_reason` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rfq_items_pr_item_id` (pr_item_id); `ix_rfq_items_store_item_id` (store_item_id)

## `rfq_notify_users`

Model: `RFQNotifyUser`. A person the buyer copied on the RFQ ("CC"). They get one notification when the RFQ is

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rfq_id` | INTEGER | NN |  | rfqs.id |
| `user_id` | INTEGER | NN |  | users.id |
| `added_by_id` | INTEGER |  |  | users.id |
| `notified_at` | DATETIME |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rfq_notify_users_rfq_id` (rfq_id); `ix_rfq_notify_users_user_id` (user_id)

## `rfq_reopen_requests`

Model: `RFQReopenRequest`. A request to take a vendor back from Accounts after Send to Accounts (or after its PO was

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rfq_id` | INTEGER | NN |  | rfqs.id |
| `reason` | TEXT | NN |  |  |
| `status` | VARCHAR(20) | NN | pending |  |
| `requested_by_id` | INTEGER |  |  | users.id |
| `decided_at` | DATETIME |  |  |  |
| `decided_summary` | TEXT |  |  |  |
| `approval_request_id` | INTEGER |  |  | approval_requests.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rfq_reopen_requests_approval_request_id` (approval_request_id); `ix_rfq_reopen_requests_rfq_id` (rfq_id); `uq_rfq_reopen_pending` (rfq_id) unique

## `rfq_shared_documents`

Model: `RFQSharedDocument`. A vendor-master file (GST certificate, cancelled cheque, ...) the buyer shared with the PO

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `handoff_id` | INTEGER | NN |  | rfq_vendor_handoffs.id |
| `vendor_document_id` | INTEGER |  |  | vendor_documents.id |
| `doc_type` | VARCHAR(30) | NN |  |  |
| `file_name` | VARCHAR(255) | NN |  |  |
| `file_size` | INTEGER |  |  |  |
| `shared_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rfq_shared_documents_handoff_id` (handoff_id); `ix_rfq_shared_documents_vendor_document_id` (vendor_document_id)

## `rfq_vendor_handoffs`

Model: `RFQVendorHandoff`. One awarded vendor of an RFQ handed to Accounts ("Send to Accounts"): the PO desk's work item.

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rfq_id` | INTEGER | NN |  | rfqs.id |
| `vendor_quotation_id` | INTEGER | NN |  | p2p_vendor_quotations.id |
| `vendor_id` | INTEGER |  |  | vendors.id |
| `vendor_name` | VARCHAR(255) | NN |  |  |
| `is_new_vendor` | BOOLEAN | NN | False |  |
| `sent_by_id` | INTEGER |  |  | users.id |
| `sent_at` | DATETIME | NN |  |  |
| `note` | TEXT |  |  |  |
| `delivery_days` | INTEGER |  |  |  |
| `mail_status` | VARCHAR(20) |  |  |  |
| `mail_error` | TEXT |  |  |  |
| `withdrawn_at` | DATETIME |  |  |  |
| `withdrawn_reason` | TEXT |  |  |  |
| `reopen_request_id` | INTEGER |  |  | rfq_reopen_requests.id |
| `papers_checked_by_id` | INTEGER |  |  | users.id |
| `papers_checked_at` | DATETIME |  |  |  |
| `papers_check_note` | TEXT |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rfq_vendor_handoffs_reopen_request_id` (reopen_request_id); `ix_rfq_vendor_handoffs_rfq_id` (rfq_id); `ix_rfq_vendor_handoffs_vendor_quotation_id` (vendor_quotation_id); `uq_rfq_vendor_handoffs_live` (rfq_id, vendor_quotation_id) unique

## `rfq_vendor_invites`

Model: `RFQVendorInvite`. A vendor invited to quote on an RFQ by email (2026-10-22). The buyer

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rfq_id` | INTEGER | NN |  | rfqs.id |
| `vendor_id` | INTEGER | NN |  | vendors.id |
| `vendor_name` | VARCHAR(255) | NN |  |  |
| `email` | VARCHAR(150) |  |  |  |
| `email_status` | VARCHAR(10) | NN | pending |  |
| `sent_at` | DATETIME |  |  |  |
| `send_error` | TEXT |  |  |  |
| `reminder_sent_at` | DATETIME |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rfq_vendor_invites_rfq_id` (rfq_id); `ix_rfq_vendor_invites_vendor_id` (vendor_id)

## `rfqs`

Model: `RFQ`. A Request-for-Quotation raised against an approved P2PRequest. Carries

| Column | Type | Flags | Default | References |
|---|---|---|---|---|
| `id` | INTEGER | PK NN |  |  |
| `rfq_number` | VARCHAR(50) | NN U |  |  |
| `p2p_request_id` | INTEGER | NN |  | p2p_requests.id |
| `status` | VARCHAR(10) | NN | draft |  |
| `source` | VARCHAR(20) |  |  |  |
| `is_single_quotation` | BOOLEAN | NN | False |  |
| `single_quotation_reason` | TEXT |  |  |  |
| `comments` | TEXT |  |  |  |
| `requires_technical_evaluation` | BOOLEAN | NN | False |  |
| `payment_terms` | TEXT |  |  |  |
| `delivery_lead_time` | VARCHAR(100) |  |  |  |
| `late_delivery_clause` | TEXT |  |  |  |
| `terms_conditions` | TEXT |  |  |  |
| `quote_due_date` | DATE |  |  |  |
| `invite_message` | TEXT |  |  |  |
| `mail_subject` | VARCHAR(250) |  |  |  |
| `mail_intro` | TEXT |  |  |  |
| `created_by_id` | INTEGER |  |  | users.id |
| `buyer_id` | INTEGER |  |  | users.id |
| `locked_by_id` | INTEGER |  |  | users.id |
| `locked_at` | DATETIME |  |  |  |
| `stage` | VARCHAR(20) |  |  |  |
| `created_at` | DATETIME | NN | db: now() |  |
| `updated_at` | DATETIME | NN | db: now() |  |

Indexes: `ix_rfqs_buyer_id` (buyer_id); `ix_rfqs_p2p_request_id_buyer_id` (p2p_request_id, buyer_id); `ix_rfqs_rfq_number` (rfq_number) unique; `ix_rfqs_stage` (stage)

