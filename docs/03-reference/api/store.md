# API reference: store

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


147 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/store/batches` | `list_batches` | Batches with their stock per store and stock type (from the ledger). | require_tab_access(module=store, subtab=stock); login; require_feature_action(module=store, tab=stock, feature=batches, action=view) |  |  |
| GET | `/api/v1/store/batches/available` | `available_for_issue` | Batch pick for an issue line: batches with Free stock at the store in | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/batches/{batch_id}` | `get_batch_trace` | Traceability: batch → GRN / vendor / mill TC → movements → issues | require_tab_access(module=store, subtab=stock); login |  |  |
| POST | `/api/v1/store/batches/{batch_id}/status` | `set_batch_status` | Block a batch (e.g. its TC doesn't match the spec) so issues refuse | require_feature_action(module=store, tab=adjustments, feature=batch_status, action=edit); login | StoreBatchStatusPayload |  |
| GET | `/api/v1/store/batches/{batch_id}/tc` | `download_tc` |  | require_tab_access(module=store, subtab=stock); login |  |  |
| POST | `/api/v1/store/batches/{batch_id}/tc` | `upload_tc` | Attach (or replace) the mill test certificate scan of a batch. | require_feature_action(module=store, tab=grn, feature=mill_tc, action=create); login | UploadFile |  |
| GET | `/api/v1/store/bin-stock` | `bin_stock` | Stock per item × store × bin; the row with bin_id null is what is in | _stock_or_bins_viewer; login |  |  |
| GET | `/api/v1/store/bin-stock/export` | `export_bin_stock` |  | require_tab_action(module=store, subtab=stock, action=export); login |  |  |
| GET | `/api/v1/store/bin-stock/moves` | `list_bin_moves` |  | _stock_or_bins_viewer; login |  |  |
| POST | `/api/v1/store/bin-stock/moves` | `create_bin_move` |  | require_feature_action(module=store, tab=transfers, feature=bin_moves, action=create); login | StoreBinMoveCreate |  |
| GET | `/api/v1/store/bin-stock/print-inventory-register` | `print_inventory_register` | F/STR/06 Inventory Register (owner's rack-wise bin card) for one store | require_tab_action(module=store, subtab=stock, action=print); login |  |  |
| GET | `/api/v1/store/bin-stock/register-racks` | `inventory_register_racks` | Racks of a store as the Inventory Register groups its bins (rack filter options). | require_tab_action(module=store, subtab=stock, action=print); login |  |  |
| GET | `/api/v1/store/bins` | `list_bins` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  | list |
| POST | `/api/v1/store/bins` | `create_bin` |  | require_tab_action(module=store, subtab=bins, action=create); login | StoreBinCreate | StoreBinResponse |
| DELETE | `/api/v1/store/bins/{bin_id}` | `delete_bin` |  | require_tab_action(module=store, subtab=bins, action=delete); login |  |  |
| PATCH | `/api/v1/store/bins/{bin_id}` | `update_bin` |  | require_tab_action(module=store, subtab=bins, action=edit); login | StoreBinUpdate | StoreBinResponse |
| GET | `/api/v1/store/categories` | `list_categories` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  | list |
| POST | `/api/v1/store/categories` | `create_category` |  | require_tab_action(module=store, subtab=categories, action=create); login | StoreItemCategoryCreate | StoreItemCategoryResponse |
| DELETE | `/api/v1/store/categories/{category_id}` | `delete_category` |  | require_tab_access(module=store, subtab=categories); login |  |  |
| PATCH | `/api/v1/store/categories/{category_id}` | `update_category` |  | require_tab_action(module=store, subtab=categories, action=edit); login | StoreItemCategoryUpdate | StoreItemCategoryResponse |
| GET | `/api/v1/store/doc-types/{kind}` | `list_doc_types` |  | require_app_access(app_name=store); login |  |  |
| POST | `/api/v1/store/doc-types/{kind}` | `create_doc_type` |  | require_app_access(app_name=store); login | DocTypeIn |  |
| DELETE | `/api/v1/store/doc-types/{kind}/{value}` | `delete_doc_type` | Removes a stock entry / issue type that no document has used yet. One | require_app_access(app_name=store); login |  |  |
| PUT | `/api/v1/store/doc-types/{kind}/{value}` | `update_doc_type` | Edits label / approval / active flag. The stored value never changes, | require_app_access(app_name=store); login | DocTypeIn |  |
| GET | `/api/v1/store/in-transit-stock` | `in_transit_stock` |  | require_tab_access(module=store, subtab=transfers); login |  |  |
| GET | `/api/v1/store/item-types` | `list_item_types` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  |  |
| POST | `/api/v1/store/item-types` | `create_item_type` |  | require_tab_access(module=store, subtab=item_types); login | ItemTypeIn |  |
| DELETE | `/api/v1/store/item-types/{value}` | `delete_item_type` | Removes an item type no item or category uses yet. | require_tab_access(module=store, subtab=item_types); login |  |  |
| PUT | `/api/v1/store/item-types/{value}` | `update_item_type` |  | require_tab_access(module=store, subtab=item_types); login | ItemTypeIn |  |
| GET | `/api/v1/store/items` | `list_items` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  | list |
| POST | `/api/v1/store/items` | `create_item` |  | require_tab_action(module=store, subtab=items, action=create); login | StoreItemCreate | StoreItemResponse |
| GET | `/api/v1/store/items/duplicates` | `item_duplicates` | Item Master › Find duplicates: groups of items with the same name and | require_tab_access(module=store, subtab=items); login |  |  |
| GET | `/api/v1/store/items/export` | `export_items` | Excel of the Item Master with the same filters as the list page. | require_tab_action(module=store, subtab=items, action=export); login |  |  |
| POST | `/api/v1/store/items/import` | `import_items` |  | require_tab_action(module=store, subtab=items, action=import); login | UploadFile |  |
| GET | `/api/v1/store/items/import/template` | `import_template` |  | require_tab_action(module=store, subtab=items, action=import); login |  |  |
| GET | `/api/v1/store/items/meta` | `item_meta` | Dropdown options for the item master form. Item types carry `allowed` | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  |  |
| GET | `/api/v1/store/items/next-code` | `next_item_code` | Preview of the code the next item would get (one global running number). | require_tab_action(module=store, subtab=items, action=create); login |  |  |
| GET | `/api/v1/store/items/similar` | `similar_items` | Items that look like the one about to be added (quick add at inward): | require_tab_action(module=store, subtab=items, action=create); login |  |  |
| GET | `/api/v1/store/items/units` | `item_units` | Units / plants an item can carry its own name at (Add / Edit Item form). | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  |  |
| DELETE | `/api/v1/store/items/{item_id}` | `delete_item` |  | require_tab_access(module=store, subtab=items); login |  |  |
| GET | `/api/v1/store/items/{item_id}` | `get_item` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  | StoreItemResponse |
| PATCH | `/api/v1/store/items/{item_id}` | `update_item` |  | require_tab_action(module=store, subtab=items, action=edit); login | StoreItemUpdate | StoreItemResponse |
| POST | `/api/v1/store/items/{item_id}/mark-reviewed` | `mark_item_reviewed` | Clears 'Added at inward - needs review' once the Item Master owner has | require_tab_action(module=store, subtab=items, action=edit); login |  | StoreItemResponse |
| DELETE | `/api/v1/store/items/{item_id}/photo` | `delete_item_photo` |  | require_tab_action(module=store, subtab=items, action=edit); login |  |  |
| GET | `/api/v1/store/items/{item_id}/photo` | `get_item_photo` |  | require_tab_access(module=store, subtab=items); login |  |  |
| POST | `/api/v1/store/items/{item_id}/photo` | `upload_item_photo` |  | require_tab_action(module=store, subtab=items, action=edit); login | UploadFile |  |
| GET | `/api/v1/store/items/{item_id}/plants` | `get_item_plants` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  |  |
| PUT | `/api/v1/store/items/{item_id}/plants` | `put_item_plants` |  | require_feature_action(module=store, tab=items, feature=plant_data, action=edit); login | StoreItemPlantsUpdatePayload |  |
| GET | `/api/v1/store/items/{item_id}/vendors` | `item_vendor_suggestions` | Who can supply this item, best first: the preferred vendor, vendors | require_feature_action(module=store, tab=items, feature=vendor_suggestions, action=view); login |  |  |
| GET | `/api/v1/store/job-work/challans` | `list_challans` | Job-work challans with what is still at the vendor, per line, and the | require_feature_action(module=store, tab=issues, feature=job_work, action=view); login |  |  |
| GET | `/api/v1/store/job-work/challans/{issue_id}` | `get_challan` |  | require_feature_action(module=store, tab=issues, feature=job_work, action=view); login |  |  |
| GET | `/api/v1/store/job-work/itc04` | `itc04_report` | GST ITC-04: goods sent to job workers (table 4) and received back | require_feature_action(module=store, tab=issues, feature=job_work, action=view); login |  |  |
| GET | `/api/v1/store/job-work/po-lines` | `job_work_po_lines` | The vendor's issued PO lines a job charge can be taken from. Only POs inside the caller's… | require_feature_action(module=store, tab=issues, feature=job_work_receipts, action=create); login |  |  |
| GET | `/api/v1/store/job-work/receipts` | `list_receipts` |  | require_feature_action(module=store, tab=issues, feature=job_work_receipts, action=view); login |  |  |
| POST | `/api/v1/store/job-work/receipts` | `create_receipt` | Processed item back from the job worker: the challan material used is | require_feature_action(module=store, tab=issues, feature=job_work_receipts, action=create); login | StoreJobWorkReceiptCreate |  |
| POST | `/api/v1/store/job-work/receipts/import-outputs` | `import_receipt_outputs` | Reads processed-item lines (item_code, quantity, job_charge_rate, | require_feature_action(module=store, tab=issues, feature=job_work_receipts, action=create); login | UploadFile |  |
| GET | `/api/v1/store/job-work/receipts/import-outputs/template` | `receipt_outputs_template` | Excel template for the processed items on a job work receipt. | require_feature_action(module=store, tab=issues, feature=job_work_receipts, action=create); login |  |  |
| GET | `/api/v1/store/job-work/receipts/{receipt_id}` | `get_receipt` |  | require_feature_action(module=store, tab=issues, feature=job_work_receipts, action=view); login |  |  |
| GET | `/api/v1/store/job-work/vendor-stock` | `vendor_stock` | Stock with vendors (SAP ME2O / special stock O): still ours, still | require_feature_action(module=store, tab=issues, feature=job_work, action=view); login |  |  |
| GET | `/api/v1/store/locations` | `list_locations` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  | list |
| POST | `/api/v1/store/locations` | `create_location` |  | require_tab_action(module=store, subtab=warehouses, action=create); login | StoreLocationCreate | StoreLocationResponse |
| DELETE | `/api/v1/store/locations/{location_id}` | `delete_location` |  | require_tab_access(module=store, subtab=warehouses); login |  |  |
| PATCH | `/api/v1/store/locations/{location_id}` | `update_location` |  | require_tab_action(module=store, subtab=warehouses, action=edit); login | StoreLocationUpdate | StoreLocationResponse |
| GET | `/api/v1/store/material-issues` | `list_material_issues` |  | require_app_access(app_name=store); login |  | list |
| POST | `/api/v1/store/material-issues` | `create_material_issue` |  | require_tab_action(module=store, subtab=issues, action=create); login | StoreMaterialIssueCreate | StoreMaterialIssueResponse |
| GET | `/api/v1/store/material-issues/bill-names` | `item_bill_names` | Names the vendors' bills give these items, latest first (learnt from goods receipts) - the | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/material-issues/dispatch-projects` | `dispatch_project_options` | Customer machines / orders (ERP) a dispatch issue can go against, | require_tab_action(module=store, subtab=issues, action=create); login |  |  |
| GET | `/api/v1/store/material-issues/form-standard` | `issue_form_standard` | What each issue type asks for — the New Issue form renders from this. | require_tab_action(module=store, subtab=issues, action=create); login |  |  |
| POST | `/api/v1/store/material-issues/import-lines` | `import_issue_lines` | Reads item lines (item_code, quantity, batch_number, remarks) from an | require_tab_action(module=store, subtab=issues, action=create); login | UploadFile |  |
| GET | `/api/v1/store/material-issues/import-lines/template` | `issue_lines_template` | Excel template for loading a material issue's item lines. | require_tab_action(module=store, subtab=issues, action=create); login |  |  |
| GET | `/api/v1/store/material-issues/lookups/{kind}` | `issue_lookups` | Pick-lists for the "against" fields, readable by Store users without | require_tab_action(module=store, subtab=issues, action=create); login |  |  |
| GET | `/api/v1/store/material-issues/print-outward-register` | `print_gate_outward_register` | F/STR/03 Gate Outward Register as Excel: challan issues (job work, | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/material-issues/print-register` | `print_issue_register` | F/STR/05 Material Issue Register (owner's ISO format) as Excel: every | require_tab_action(module=store, subtab=issues, action=print); login |  |  |
| GET | `/api/v1/store/material-issues/{issue_id}` | `get_material_issue` |  | require_app_access(app_name=store); login |  | StoreMaterialIssueResponse |
| GET | `/api/v1/store/material-issues/{issue_id}/print-slip` | `print_issue_slip` | F/STR/04 Store Requisition Slip of one issue (owner's ISO format) as Excel, | require_tab_action(module=store, subtab=issues, action=print); login |  |  |
| GET | `/api/v1/store/material-returns` | `list_material_returns` |  | require_tab_access(module=store, subtab=returns); login |  | list |
| POST | `/api/v1/store/material-returns` | `create_material_return` |  | require_tab_action(module=store, subtab=returns, action=create); login | StoreMaterialReturnCreate | StoreMaterialReturnResponse |
| GET | `/api/v1/store/material-returns/{return_id}` | `get_material_return` | Store users within their data scope, plus anyone who is (or was) an | login |  | StoreMaterialReturnResponse |
| POST | `/api/v1/store/material-returns/{return_id}/approve` | `approve_material_return` | Approves the caller's pending step. When it was the last one, the | login | Union | StoreMaterialReturnResponse |
| POST | `/api/v1/store/material-returns/{return_id}/reject` | `reject_material_return` |  | login | RejectPayload | StoreMaterialReturnResponse |
| GET | `/api/v1/store/physical-counts` | `list_counts` |  | require_feature_action(module=store, tab=adjustments, feature=cycle_count, action=view); login |  | list |
| POST | `/api/v1/store/physical-counts` | `create_count` |  | require_feature_action(module=store, tab=adjustments, feature=cycle_count, action=create); login | StorePhysicalCountCreate | StorePhysicalCountResponse |
| GET | `/api/v1/store/physical-counts/{count_id}` | `get_count` |  | require_feature_action(module=store, tab=adjustments, feature=cycle_count, action=view); login |  | StorePhysicalCountResponse |
| POST | `/api/v1/store/physical-counts/{count_id}/cancel` | `cancel_count` |  | require_feature_action(module=store, tab=adjustments, feature=cycle_count, action=cancel); login | StorePhysicalCountCancelPayload | StorePhysicalCountResponse |
| PUT | `/api/v1/store/physical-counts/{count_id}/counts` | `enter_counts` |  | require_feature_action(module=store, tab=adjustments, feature=cycle_count, action=edit); login | StorePhysicalCountCountsPayload | StorePhysicalCountResponse |
| POST | `/api/v1/store/physical-counts/{count_id}/items` | `add_item` | An item found on the shelf that wasn't on the count list (book stock | require_feature_action(module=store, tab=adjustments, feature=cycle_count, action=edit); login | StorePhysicalCountAddItemPayload | StorePhysicalCountResponse |
| POST | `/api/v1/store/physical-counts/{count_id}/submit` | `submit_count` |  | require_feature_action(module=store, tab=adjustments, feature=cycle_count, action=submit); login | StorePhysicalCountSubmitPayload | StorePhysicalCountResponse |
| GET | `/api/v1/store/pre-po-receipts` | `list_pre_po_receipts` |  | require_tab_access(module=store, subtab=grn); login; require_feature_action(module=store, tab=grn, feature=before_po, action=view) |  | list |
| POST | `/api/v1/store/pre-po-receipts` | `create_pre_po_receipt` |  | require_tab_action(module=store, subtab=grn, action=create); login; require_feature_action(module=store, tab=grn, feature=before_po, action=create) | PrePoReceiptCreate | PrePoReceiptResponse |
| GET | `/api/v1/store/pre-po-receipts/bill-names` | `list_bill_names` | Remembered names on vendor bills: for one vendor (fills the item while recording a receip… | require_tab_access(module=store, subtab=grn); login; require_feature_action(module=store, tab=grn, feature=before_po, action=view) |  | list |
| GET | `/api/v1/store/pre-po-receipts/{receipt_id}` | `get_pre_po_receipt` |  | require_tab_access(module=store, subtab=grn); login; require_feature_action(module=store, tab=grn, feature=before_po, action=view) |  | PrePoReceiptResponse |
| POST | `/api/v1/store/pre-po-receipts/{receipt_id}/attachments` | `attach_file_to_pre_po_receipt` | Attach the vendor invoice / delivery challan (doc_type invoice \| challan \| other). | require_tab_action(module=store, subtab=grn, action=create); login; require_feature_action(module=store, tab=grn, feature=before_po, action=create) | UploadFile, str | PrePoReceiptResponse |
| DELETE | `/api/v1/store/pre-po-receipts/{receipt_id}/attachments/{attachment_id}` | `delete_pre_po_receipt_attachment` | Only the person who uploaded a file (or an admin) can remove it, and only | require_tab_action(module=store, subtab=grn, action=create); login; require_feature_action(module=store, tab=grn, feature=before_po, action=create) |  | PrePoReceiptResponse |
| GET | `/api/v1/store/pre-po-receipts/{receipt_id}/attachments/{attachment_id}/content` | `get_pre_po_receipt_attachment` |  | require_tab_access(module=store, subtab=grn); login; require_feature_action(module=store, tab=grn, feature=before_po, action=view) |  |  |
| POST | `/api/v1/store/pre-po-receipts/{receipt_id}/cancel` | `cancel_pre_po_receipt` |  | require_tab_action(module=store, subtab=grn, action=create); login; require_feature_action(module=store, tab=grn, feature=before_po, action=create) | PrePoReceiptCancel | PrePoReceiptResponse |
| GET | `/api/v1/store/reorder` | `reorder_list` |  | require_tab_access(module=store, subtab=stock); login; require_feature_action(module=store, tab=stock, feature=reorder, action=view) |  |  |
| GET | `/api/v1/store/serials` | `list_serials` |  | require_tab_access(module=store, subtab=stock); login; require_feature_action(module=store, tab=stock, feature=serials, action=view) |  |  |
| GET | `/api/v1/store/serials/available` | `available_serials` | Units that can be picked for an issue / transfer at this store (In | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  |  |
| GET | `/api/v1/store/serials/issued` | `issued_serials` | Units out on issue — feeds the serial picker of a material return. | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  |  |
| GET | `/api/v1/store/serials/statuses` | `serial_statuses` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  |  |
| GET | `/api/v1/store/serials/{serial_id}` | `get_serial` |  | require_tab_access(module=store, subtab=stock); login |  |  |
| POST | `/api/v1/store/serials/{serial_id}/quality-result` | `set_quality_result` |  | require_feature_action(module=store, tab=grn, feature=inspection, action=approve); login | StoreSerialQualityResultPayload |  |
| GET | `/api/v1/store/settings/plant-access/me` | `my_plant_access` | What the Stock pages show as "Showing stock of: <plant>". | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/stock-adjustments` | `list_stock_adjustments` |  | require_tab_access(module=store, subtab=adjustments); login |  | list |
| POST | `/api/v1/store/stock-adjustments` | `create_stock_adjustment` |  | require_tab_action(module=store, subtab=adjustments, action=create); login | StoreStockAdjustmentCreate | StoreStockAdjustmentResponse |
| GET | `/api/v1/store/stock-adjustments/approvers` | `list_adjustment_approvers` | The Approver picker of a new adjustment / a count's differences: the | login |  |  |
| GET | `/api/v1/store/stock-adjustments/{adjustment_id}` | `get_stock_adjustment` |  | require_tab_access(module=store, subtab=adjustments); login |  | StoreStockAdjustmentResponse |
| POST | `/api/v1/store/stock-adjustments/{adjustment_id}/approve` | `approve_stock_adjustment` | Posts the adjustment (see _post_adjustment). Adjustments on the central | require_tab_action(module=store, subtab=adjustments, action=approve); login |  | StoreStockAdjustmentResponse |
| POST | `/api/v1/store/stock-adjustments/{adjustment_id}/reject` | `reject_stock_adjustment` |  | require_tab_action(module=store, subtab=adjustments, action=reject); login | StoreStockAdjustmentRejectPayload | StoreStockAdjustmentResponse |
| GET | `/api/v1/store/stock-reservations` | `list_stock_reservations` |  | require_tab_access(module=store, subtab=reservations); login |  | list |
| POST | `/api/v1/store/stock-reservations` | `create_stock_reservation` |  | require_tab_action(module=store, subtab=reservations, action=create); login | StoreStockReservationCreate | StoreStockReservationResponse |
| POST | `/api/v1/store/stock-reservations/bulk` | `create_stock_reservations_bulk` | Reserve several items in one go from the same store for the same | require_tab_action(module=store, subtab=reservations, action=create); login | StoreStockReservationBulkCreate | list |
| POST | `/api/v1/store/stock-reservations/import-lines` | `import_reservation_lines` | Reads item lines (item_code, quantity, remarks) from Excel / CSV into | require_tab_action(module=store, subtab=reservations, action=create); login | UploadFile |  |
| GET | `/api/v1/store/stock-reservations/import-lines/template` | `reservation_lines_template` | Excel template for loading a reservation's item lines. | require_tab_action(module=store, subtab=reservations, action=create); login |  |  |
| GET | `/api/v1/store/stock-reservations/meta/statuses` | `list_statuses` |  | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/stock-reservations/{reservation_id}` | `get_stock_reservation` |  | require_tab_access(module=store, subtab=reservations); login |  | StoreStockReservationResponse |
| POST | `/api/v1/store/stock-reservations/{reservation_id}/cancel` | `cancel_stock_reservation` |  | require_tab_action(module=store, subtab=reservations, action=edit); login |  | StoreStockReservationResponse |
| POST | `/api/v1/store/stock-reservations/{reservation_id}/fulfill` | `fulfill_stock_reservation` | Marks the reservation as consumed and releases its earmark. Does NOT | require_tab_action(module=store, subtab=reservations, action=edit); login |  | StoreStockReservationResponse |
| GET | `/api/v1/store/stock-transfers` | `list_stock_transfers` |  | require_tab_access(module=store, subtab=transfers); login |  | list |
| POST | `/api/v1/store/stock-transfers` | `create_stock_transfer` |  | require_tab_action(module=store, subtab=transfers, action=create); login | StoreStockTransferCreate | StoreStockTransferResponse |
| GET | `/api/v1/store/stock-transfers/{transfer_id}` | `get_stock_transfer` |  | require_tab_access(module=store, subtab=transfers); login |  | StoreStockTransferResponse |
| POST | `/api/v1/store/stock-transfers/{transfer_id}/cancel` | `cancel_stock_transfer` |  | require_tab_access(module=store, subtab=transfers); login |  | StoreStockTransferResponse |
| POST | `/api/v1/store/stock-transfers/{transfer_id}/dispatch` | `dispatch_stock_transfer` |  | require_feature_action(module=store, tab=transfers, feature=dispatch, action=edit); login | StoreStockTransferDispatch | StoreStockTransferResponse |
| POST | `/api/v1/store/stock-transfers/{transfer_id}/receive` | `receive_stock_transfer` |  | require_feature_action(module=store, tab=transfers, feature=receive, action=edit); login | StoreStockTransferReceive | StoreStockTransferResponse |
| GET | `/api/v1/store/stock-transfers/{transfer_id}/transfer-note.pdf` | `transfer_note_pdf` |  | require_tab_access(module=store, subtab=transfers); login |  |  |
| GET | `/api/v1/store/stock/as-of` | `stock_as_of_date` |  | require_feature_action(module=store, tab=stock, feature=as_of, action=view); login |  |  |
| GET | `/api/v1/store/stock/as-of/export` | `export_stock_as_of_date` |  | require_feature_action(module=store, tab=stock, feature=as_of, action=export); login |  |  |
| GET | `/api/v1/store/stock/balances` | `list_balances` |  | require_any_app_access(app_names=organization\|erp\|crm\|p2p\|rnd\|design\|electrical\|hydraulic\|maintenance\|production\|store\|quality\|projects\|… |  | list |
| POST | `/api/v1/store/stock/entries` | `create_stock_entry` | Record Stock Entry is removed (2026-10-12) — see stock.MANUAL_ENTRY_REMOVED. | require_tab_action(module=store, subtab=adjustments, action=create); login |  |  |
| GET | `/api/v1/store/stock/entries/by-number/{entry_number}` | `get_stock_entry_by_number` | Old entries stay viewable (Movements links here by SE number). | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/stock/entries/{entry_id}` | `get_stock_entry` |  | require_app_access(app_name=store); login |  |  |
| POST | `/api/v1/store/stock/entries/{entry_id}/attachments` | `add_stock_entry_attachments` | Add a document that came later (e.g. the supplier's invoice). Files | require_tab_action(module=store, subtab=adjustments, action=create); login | list |  |
| GET | `/api/v1/store/stock/entries/{entry_id}/attachments/{attachment_id}` | `download_stock_entry_attachment` |  | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/stock/export` | `export_stock` | Excel with two sheets — Balances and Movements — using the same filters as the Stock page. | require_tab_action(module=store, subtab=stock, action=export); login |  |  |
| POST | `/api/v1/store/stock/import` | `import_stock` |  | _require_import; require_tab_action(module=store, subtab=adjustments, action=create); login | UploadFile |  |
| GET | `/api/v1/store/stock/import/template` | `import_template` |  | _require_import; require_tab_action(module=store, subtab=adjustments, action=create); login |  |  |
| POST | `/api/v1/store/stock/quarantine/clear` | `clear_quarantine` | Takes damaged/rejected material out of a warehouse's quarantine | require_feature_action(module=store, tab=adjustments, feature=quarantine_clear, action=create); login | StoreQuarantineClear | list |
| GET | `/api/v1/store/stock/transaction-types` | `list_transaction_types` |  | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/stock/transactions` | `list_transactions` | MB51 material document list. The total row count (for paging) is in | require_tab_access(module=store, subtab=movements); login |  | list |
| POST | `/api/v1/store/stock/transactions` | `create_transaction` | Removed — see MANUAL_ENTRY_REMOVED. | require_tab_action(module=store, subtab=adjustments, action=create); login |  |  |
| GET | `/api/v1/store/stock/transactions/export` | `export_transactions` | MB51 to Excel — the same filters as the list, every matching row | require_tab_action(module=store, subtab=movements, action=export); login |  |  |
| GET | `/api/v1/store/stock/transactions/posted-by` | `transaction_users` | Users who have posted stock movements — the MB51 'User' filter. | require_tab_access(module=store, subtab=movements); login |  |  |
| GET | `/api/v1/store/stock/vendor-options` | `vendor_options` | Vendor names for the stock-entry Vendor field: the Accounts vendor | require_app_access(app_name=store); login |  |  |
| GET | `/api/v1/store/uoms` | `list_uoms` |  | login |  |  |
| POST | `/api/v1/store/uoms` | `create_uom` |  | require_tab_action(module=store, subtab=uoms, action=create); login | UomIn |  |
| DELETE | `/api/v1/store/uoms/{code}` | `delete_uom` | Removes a unit nobody has used yet. A unit already on an item, PR, | require_tab_access(module=store, subtab=uoms); login |  |  |
| PUT | `/api/v1/store/uoms/{code}` | `update_uom` |  | require_tab_action(module=store, subtab=uoms, action=edit); login | UomIn |  |
