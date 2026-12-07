# Code reference (backend): store

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/store/access.py`

Store permission helpers on top of app.core.permissions.

- `require_store_lookup()`: Cross-module lookup gate: any user who can open at least one module.
- `ensure_any_store_action(user: User, *grants: tuple[str, str])`: 403 unless `user` holds at least one of the (tab, action) pairs on
- `store_plant_column(location_col)`: Deferred `plant_id` column for a record that only carries a store id —
- _3 private name(s) not listed_

### `app/modules/store/issue_forms.py`

Material Issue form standard — what each issue type asks for (2026-10-12).

- `public_standard()`: The standard for the form: per type, its fields with label / kind /
- `validate_issue(db: Session, issue_type: str, issue_label: str, data: dict, issue_date: date)`: Checks `data` (the payload fields) against the standard for
- _3 private name(s) not listed_

### `app/modules/store/models/_types.py`

Exact numeric column types for Store valuation (foundation plan §4).


### `app/modules/store/models/batch.py`

- class `StoreBatch(Base, TimestampMixin)`: 

### `app/modules/store/models/bin.py`

- class `StoreBin(Base, TimestampMixin)`: 

### `app/modules/store/models/bin_move.py`

- class `StoreBinMove(Base, TimestampMixin)`: Bin-to-bin move inside ONE store (SAP LT10 / LS-transfer): the stock

### `app/modules/store/models/category.py`

- class `StoreItemCategory(Base, TimestampMixin)`: Item category master. Self-referencing via parent_id so the same

### `app/modules/store/models/doc_type.py`

- class `StoreDocType(Base, TimestampMixin)`: 

### `app/modules/store/models/item.py`

- class `StoreItem(Base, TimestampMixin)`: Item Master. category/subcategory are free-text (not FK'd to
- class `StoreItemType(Base, TimestampMixin)`: Item type master (Material, Service, ...). `value` is what items and
- class `StoreUom(Base, TimestampMixin)`: Unit of measure master — the UOM dropdown on Store items and PR lines.

### `app/modules/store/models/item_plant.py`

Material master plant views (SAP MM01 Plant / MRP 1-2 / Purchasing views).

- class `StoreItemPlant(Base, TimestampMixin)`: 

### `app/modules/store/models/job_work.py`

- class `StoreJobWorkReceipt(Base, TimestampMixin)`: 
- class `StoreJobWorkReceiptOutput(Base, TimestampMixin)`: One processed item received on the receipt. `cost_share_pct` is the
- class `StoreJobWorkReceiptComponent(Base, TimestampMixin)`: One challan line's material used up at the vendor for this receipt:

### `app/modules/store/models/location.py`

- class `StoreLocation(Base, TimestampMixin)`: 

### `app/modules/store/models/material_issue.py`

- class `StoreMaterialIssue(Base, TimestampMixin)`: Material issued out of a warehouse to a department/project — posts an
- class `StoreMaterialIssueItem(Base, TimestampMixin)`: 

### `app/modules/store/models/material_return.py`

- class `StoreMaterialReturn(Base, TimestampMixin)`: 
- class `StoreMaterialReturnItem(Base, TimestampMixin)`: 
- class `StoreMaterialReturnApproval(Base, TimestampMixin)`: One approver group a return needs (e.g. "Department head — Damaged").

### `app/modules/store/models/physical_count.py`

- class `StorePhysicalCount(Base, TimestampMixin)`: 
- class `StorePhysicalCountItem(Base, TimestampMixin)`: 
  - `difference(self)`

### `app/modules/store/models/pre_po_receipt.py`

- class `StorePrePoReceipt(Base, TimestampMixin)`: Goods that physically arrived before their purchase order exists.
- class `StorePrePoReceiptItem(Base, TimestampMixin)`: One Item Master line of a Before-PO receipt (always by store_item_id).
- class `StorePrePoReceiptAttachment(Base, TimestampMixin)`: A file (vendor invoice, delivery challan, ...) attached to a Before-PO
- class `StoreItemVendorName(Base, TimestampMixin)`: The name a vendor's bill gives an Item Master item (owner, 2026-11-13). Learnt from the
- `bill_name_key(name: str \| None)`: 

### `app/modules/store/models/serial_number.py`

- class `StoreSerialNumber(Base, TimestampMixin)`: 
- class `StoreSerialEvent(Base, TimestampMixin)`: Serial history: one row per movement of one serialised unit.

### `app/modules/store/models/setting.py`

- class `StoreSetting(Base, TimestampMixin)`: Store → Settings single values that aren't a list of types.

### `app/modules/store/models/stock_adjustment.py`

- class `StoreStockAdjustment(Base, TimestampMixin)`: A stock-count correction at one warehouse — once approved, posts an
- class `StoreStockAdjustmentItem(Base, TimestampMixin)`: 

### `app/modules/store/models/stock_balance.py`

- class `StoreStockBalance(Base, TimestampMixin)`: One row per (item, location) — kept current by

### `app/modules/store/models/stock_entry.py`

- class `StoreStockEntry(Base, TimestampMixin)`: A manual stock entry document (Store › Stock › Record Stock Entry):
- class `StoreStockEntryAttachment(Base, TimestampMixin)`: Supporting document of a stock entry, stored in SharePoint.

### `app/modules/store/models/stock_reservation.py`

- class `StoreStockReservation(Base, TimestampMixin)`: 

### `app/modules/store/models/stock_transaction.py`

- class `StoreStockTransaction(Base, TimestampMixin)`: 

### `app/modules/store/models/stock_transfer.py`

- class `StoreStockTransfer(Base, TimestampMixin)`: Movement of stock between two stores. Approved first, then the sending
- class `StoreStockTransferItem(Base, TimestampMixin)`: 

### `app/modules/store/models/valuation.py`

Weighted-average stock valuation (Store foundation plan §3.1, §3.4, §4.1, §4.2).

- class `StoreItemValuation(Base, TimestampMixin)`: Running company-wide quantity and value of one item. Not audited row by
- class `StoreValuationEvent(Base, TimestampMixin)`: A change in an item's value that moves no quantity. Audited.

### `app/modules/store/order_project_links.py`

Store ↔ project Units wiring (imported at startup from

- `store_department_cells(db: Session, project, elements)`: 
- _1 private name(s) not listed_

### `app/modules/store/reports/job_work_challan.py`

Job work delivery challan — the managed Word document of record

- `challan_context(db: Session, issue: StoreMaterialIssue)`: 
- `build_challan_docx(ctx: dict[str, Any])`: 
- `new_doc()`: 
- `challan_document_target(db: Session, issue_id: int, user: User, modify: bool)`: 

### `app/modules/store/routes/batches.py`

Batch management — batch list / stock by batch, batch pick for issues,

- `async list_batches(item_id: int \| None=Query(None), q: str \| None=Query(None), location_id: int \| None=Que…`: Batches with their stock per store and stock type (from the ledger).
- `async available_for_issue(item_id: int=Query(...), location_id: int=Query(...), quantity: float \| None=Query…`: Batch pick for an issue line: batches with Free stock at the store in
- `async get_batch_trace(batch_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('stor…`: Traceability: batch → GRN / vendor / mill TC → movements → issues
- `async set_batch_status(batch_id: int, payload: StoreBatchStatusPayload, db: Session=Depends(get_db), user: Us…`: Block a batch (e.g. its TC doesn't match the spec) so issues refuse
- `async upload_tc(batch_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(re…`: Attach (or replace) the mill test certificate scan of a batch.
- `async download_tc(batch_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('store', …`: 
- _3 private name(s) not listed_

### `app/modules/store/routes/bin_stock.py`

WM bin stock (SAP LS24 per material / LS26 per bin) and bin-to-bin moves

- class `StoreBinMoveCreate(BaseModel)`: 
- `async bin_stock(location_id: int \| None=Query(None), item_id: int \| None=Query(None), bin_id: int \| None=Q…`: Stock per item × store × bin; the row with bin_id null is what is in
- `async export_bin_stock(location_id: int \| None=Query(None), item_id: int \| None=Query(None), bin_id: int \|…`: 
- `async inventory_register_racks(location_id: int=Query(...), db: Session=Depends(get_db), user: User=Depends(r…`: Racks of a store as the Inventory Register groups its bins (rack filter options).
- `async print_inventory_register(location_id: int=Query(..., description='Store whose racks are printed'), mont…`: F/STR/06 Inventory Register (owner's rack-wise bin card) for one store
- `async list_bin_moves(location_id: int \| None=Query(None), item_id: int \| None=Query(None), db: Session=Depe…`: 
- `async create_bin_move(payload: StoreBinMoveCreate, db: Session=Depends(get_db), user: User=Depends(require_fe…`: 
- _3 private name(s) not listed_

### `app/modules/store/routes/bins.py`

- `async list_bins(location_id: int \| None=Query(None), parent_id: int \| None=Query(None), db: Session=Depends…`: 
- `async create_bin(payload: StoreBinCreate, db: Session=Depends(get_db), _user: User=Depends(require_tab_action…`: 
- `async update_bin(bin_id: int, payload: StoreBinUpdate, db: Session=Depends(get_db), _user: User=Depends(requi…`: 
- `async delete_bin(bin_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('store', 'b…`: 
- _4 private name(s) not listed_

### `app/modules/store/routes/categories.py`

- `async list_categories(parent_id: int \| None=Query(None), item_type: str \| None=Query(None), db: Session=Dep…`: 
- `async create_category(payload: StoreItemCategoryCreate, db: Session=Depends(get_db), _user: User=Depends(requ…`: 
- `async update_category(category_id: int, payload: StoreItemCategoryUpdate, db: Session=Depends(get_db), _user:…`: 
- `async delete_category(category_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('s…`: 
- _3 private name(s) not listed_

### `app/modules/store/routes/doc_types.py`

- class `DocTypeIn(BaseModel)`: 
- `doc_types(db: Session, kind: str, active_only: bool=False)`: All rows of one kind, seeding the defaults on an empty kind (fresh
- `get_doc_type(db: Session, kind: str, value: str \| None, *, field: str)`: Resolves a submitted value to its active master row, or raises a 422
- `doc_type_labels(db: Session, kind: str)`: 
- `async list_doc_types(kind: str, include_inactive: bool=Query(False), db: Session=Depends(get_db), user: User=…`: 
- `async create_doc_type(kind: str, payload: DocTypeIn, db: Session=Depends(get_db), user: User=Depends(require_…`: 
- `async update_doc_type(kind: str, value: str, payload: DocTypeIn, db: Session=Depends(get_db), user: User=Depe…`: Edits label / approval / active flag. The stored value never changes,
- `async delete_doc_type(kind: str, value: str, db: Session=Depends(get_db), user: User=Depends(require_app_acce…`: Removes a stock entry / issue type that no document has used yet. One
- _8 private name(s) not listed_

### `app/modules/store/routes/in_transit.py`

GET /store/in-transit-stock — stock dispatched between stores / plants and

- `async in_transit_stock(db: Session=Depends(get_db), user: User=Depends(require_tab_access('store', 'transfers…`: 

### `app/modules/store/routes/item_import.py`

Bulk import / Excel export for the Store Item Master.

- `file_columns(units)`: 
- `async import_template(db: Session=Depends(get_db), _user: User=Depends(require_tab_action('store', 'items', '…`: 
- `async import_items(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(require_tab_ac…`: 
- `async export_items(item_type: str \| None=Query(None), search: str \| None=Query(None), category: str \| None…`: Excel of the Item Master with the same filters as the list page.
- _7 private name(s) not listed_

### `app/modules/store/routes/item_photo.py`

One photo per Store item, stored in SharePoint (same as other attachments)

- `async upload_item_photo(item_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), _user: User=De…`: 
- `async get_item_photo(item_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('store…`: 
- `async delete_item_photo(item_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('st…`: 
- _2 private name(s) not listed_

### `app/modules/store/routes/item_plants.py`

Material master plant views (MM01 Plant / MRP views) —

- class `StoreItemPlantPayload(BaseModel)`: 
- class `StoreItemPlantsUpdatePayload(BaseModel)`: 
- `async get_item_plants(item_id: int, db: Session=Depends(get_db), user: User=Depends(require_store_lookup()))`: 
- `async put_item_plants(item_id: int, payload: StoreItemPlantsUpdatePayload, db: Session=Depends(get_db), user:…`: 
- _2 private name(s) not listed_

### `app/modules/store/routes/item_types.py`

- class `ItemTypeIn(BaseModel)`: 
- `item_types(db: Session)`: All item types, seeding the standard five on an empty table (fresh
- `type_options(db: Session, user: User \| None=None)`: Every item type; when `user`'s roles restrict the Item Type dropdown
- `check_item_type(db: Session, item_type: str \| None)`: 
- `async list_item_types(db: Session=Depends(get_db), user: User=Depends(require_store_lookup()))`: 
- `async create_item_type(payload: ItemTypeIn, db: Session=Depends(get_db), _user: User=Depends(require_tab_acce…`: 
- `async update_item_type(value: str, payload: ItemTypeIn, db: Session=Depends(get_db), _user: User=Depends(requ…`: 
- `async delete_item_type(value: str, db: Session=Depends(get_db), user: User=Depends(require_tab_access('store'…`: Removes an item type no item or category uses yet.
- _2 private name(s) not listed_

### `app/modules/store/routes/items.py`

- `apply_item_search(query, search: str \| None)`: Word-by-word search: every word (any order, extra spaces ignored) must
- `item_search_order(search: str \| None)`: ORDER BY for the item list: by item code in NUMERIC series order
- `check_lead_time(value)`: Purchase lead time in calendar days, 0–730 (None = not set). Raises
- `check_legacy_code(db: Session, value, item_id: int \| None=None)`: Trimmed v3 / Tally code, unique (case-insensitive) when set. Raises
- `check_hsn_sac(value, item_type: str \| None)`: HSN (goods: 4, 6 or 8 digits) / SAC (services: 6 digits starting 99).
- `list_items(category: str \| None=Query(None), subcategory: str \| None=Query(None), item_type: str \| None=Qu…`: 
- `async item_meta(db: Session=Depends(get_db), user: User=Depends(require_store_lookup()))`: Dropdown options for the item master form. Item types carry `allowed`
- `async next_item_code(db: Session=Depends(get_db), _user: User=Depends(require_tab_action('store', 'items', 'c…`: Preview of the code the next item would get (one global running number).
- `async item_units(db: Session=Depends(get_db), _user: User=Depends(require_store_lookup()))`: Units / plants an item can carry its own name at (Add / Edit Item form).
- `store_units(db: Session)`: Active units that run an active store — the units an item can carry its
- `async similar_items(name: str=Query(..., min_length=1, max_length=200), spec: str \| None=Query(None, max_len…`: Items that look like the one about to be added (quick add at inward):
- `async item_duplicates(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('store', 'items')))`: Item Master › Find duplicates: groups of items with the same name and
- `async mark_item_reviewed(item_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_action('st…`: Clears 'Added at inward - needs review' once the Item Master owner has
- `async get_item(item_id: int, db: Session=Depends(get_db), user: User=Depends(require_store_lookup()))`: 
- `async item_vendor_suggestions(item_id: int, db: Session=Depends(get_db), _user: User=Depends(require_feature_…`: Who can supply this item, best first: the preferred vendor, vendors
- `async create_item(payload: StoreItemCreate, db: Session=Depends(get_db), user: User=Depends(require_tab_actio…`: 
- `async update_item(item_id: int, payload: StoreItemUpdate, db: Session=Depends(get_db), user: User=Depends(req…`: 
- `async delete_item(item_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('store', '…`: 
- _10 private name(s) not listed_

### `app/modules/store/routes/job_work.py`

Job work / subcontracting — challans out at vendors, stock with vendor

- `async list_challans(status: str=Query('open'), vendor_id: int \| None=Query(None), db: Session=Depends(get_db…`: Job-work challans with what is still at the vendor, per line, and the
- `async get_challan(issue_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('stor…`: 
- `async vendor_stock(vendor_id: int \| None=Query(None), db: Session=Depends(get_db), user: User=Depends(requir…`: Stock with vendors (SAP ME2O / special stock O): still ours, still
- `async itc04_report(date_from: date=Query(..., alias='from'), date_to: date=Query(..., alias='to'), format: st…`: GST ITC-04: goods sent to job workers (table 4) and received back
- `async job_work_po_lines(vendor_id: int=Query(...), db: Session=Depends(get_db), user: User=Depends(require_fe…`: The vendor's issued PO lines a job charge can be taken from. Only POs inside the caller's Procureme…
- `async list_receipts(db: Session=Depends(get_db), user: User=Depends(require_feature_action('store', 'issues',…`: 
- `async receipt_outputs_template(_user: User=Depends(require_feature_action('store', 'issues', 'job_work_receip…`: Excel template for the processed items on a job work receipt.
- `async import_receipt_outputs(file: UploadFile=File(...), db: Session=Depends(get_db), _user: User=Depends(req…`: Reads processed-item lines (item_code, quantity, job_charge_rate,
- `async get_receipt(receipt_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('st…`: 
- `async create_receipt(payload: StoreJobWorkReceiptCreate, db: Session=Depends(get_db), user: User=Depends(requ…`: Processed item back from the job worker: the challan material used is
- _1 private name(s) not listed_

### `app/modules/store/routes/locations.py`

- `async list_locations(branch_id: int \| None=Query(None), all_plants: bool=Query(False, description="Every pla…`: 
- `async create_location(payload: StoreLocationCreate, db: Session=Depends(get_db), user: User=Depends(require_t…`: 
- `async update_location(location_id: int, payload: StoreLocationUpdate, db: Session=Depends(get_db), user: User…`: 
- `async delete_location(location_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('s…`: 
- _1 private name(s) not listed_

### `app/modules/store/routes/material_issues.py`

- `async list_material_issues(location_id: int \| None=Query(None), department_id: int \| None=Query(None), db: …`: 
- `async item_bill_names(item_ids: str=Query(..., description='Comma-separated Item Master ids'), db: Session=De…`: Names the vendors' bills give these items, latest first (learnt from goods receipts) - the
- `async issue_form_standard(_user: User=Depends(require_tab_action('store', 'issues', 'create')))`: What each issue type asks for — the New Issue form renders from this.
- `async issue_lookups(kind: str, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('store', '…`: Pick-lists for the "against" fields, readable by Store users without
- `async dispatch_project_options(db: Session=Depends(get_db), _user: User=Depends(require_tab_action('store', '…`: Customer machines / orders (ERP) a dispatch issue can go against,
- `async issue_lines_template(_user: User=Depends(require_tab_action('store', 'issues', 'create')))`: Excel template for loading a material issue's item lines.
- `async import_issue_lines(file: UploadFile=File(...), db: Session=Depends(get_db), _user: User=Depends(require…`: Reads item lines (item_code, quantity, batch_number, remarks) from an
- `async print_issue_register(date_from: date=Query(..., description='First issue date (inclusive)'), date_to: d…`: F/STR/05 Material Issue Register (owner's ISO format) as Excel: every
- `async print_gate_outward_register(date_from: date=Query(...), date_to: date=Query(...), location_id: int \| N…`: F/STR/03 Gate Outward Register as Excel: challan issues (job work,
- `async print_issue_slip(issue_id: int, format: str=Query('xlsx', pattern='^(xlsx\|pdf)$'), db: Session=Depends…`: F/STR/04 Store Requisition Slip of one issue (owner's ISO format) as Excel,
- `async get_material_issue(issue_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('s…`: 
- `async create_material_issue(payload: StoreMaterialIssueCreate, db: Session=Depends(get_db), user: User=Depend…`: 
- _5 private name(s) not listed_

### `app/modules/store/routes/material_returns.py`

- class `RejectPayload(BaseModel)`: 
- class `ApprovePayload(BaseModel)`: 
- `async list_material_returns(location_id: int \| None=Query(None), status: str \| None=Query(None), db: Sessio…`: 
- `async get_material_return(return_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Store users within their data scope, plus anyone who is (or was) an
- `async create_material_return(payload: StoreMaterialReturnCreate, background_tasks: BackgroundTasks, db: Sessi…`: 
- `async approve_material_return(return_id: int, payload: ApprovePayload \| None=None, db: Session=Depends(get_d…`: Approves the caller's pending step. When it was the last one, the
- `async reject_material_return(return_id: int, payload: RejectPayload, db: Session=Depends(get_db), user: User=…`: 
- _11 private name(s) not listed_

### `app/modules/store/routes/physical_counts.py`

Physical stock count (SAP MI01 → MI04 → MI07).

- `async list_counts(status: str \| None=Query(None), location_id: int \| None=Query(None), db: Session=Depends(…`: 
- `async get_count(count_id: int, db: Session=Depends(get_db), user: User=Depends(require_feature_action('store'…`: 
- `async create_count(payload: StorePhysicalCountCreate, db: Session=Depends(get_db), user: User=Depends(require…`: 
- `async enter_counts(count_id: int, payload: StorePhysicalCountCountsPayload, db: Session=Depends(get_db), user…`: 
- `async add_item(count_id: int, payload: StorePhysicalCountAddItemPayload, db: Session=Depends(get_db), user: U…`: An item found on the shelf that wasn't on the count list (book stock
- `async submit_count(count_id: int, payload: StorePhysicalCountSubmitPayload, background_tasks: BackgroundTasks…`: 
- `async cancel_count(count_id: int, payload: StorePhysicalCountCancelPayload, db: Session=Depends(get_db), user…`: 
- _5 private name(s) not listed_

### `app/modules/store/routes/pre_po_receipts.py`

Store > Inward > Before PO: goods that arrived before their purchase order.

- `async list_bill_names(vendor_id: int \| None=None, store_item_id: int \| None=None, db: Session=Depends(get_d…`: Remembered names on vendor bills: for one vendor (fills the item while recording a receipt)
- `async list_pre_po_receipts(status: str \| None=None, limit: int=Query(200, ge=1, le=1000), db: Session=Depend…`: 
- `async create_pre_po_receipt(payload: PrePoReceiptCreate, db: Session=Depends(get_db), user: User=Depends(requ…`: 
- `async get_pre_po_receipt(receipt_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access(…`: 
- `async cancel_pre_po_receipt(receipt_id: int, payload: PrePoReceiptCancel, db: Session=Depends(get_db), user: …`: 
- `async attach_file_to_pre_po_receipt(receipt_id: int, file: UploadFile=File(...), doc_type: str=Form('other'),…`: Attach the vendor invoice / delivery challan (doc_type invoice \| challan \| other).
- `async get_pre_po_receipt_attachment(receipt_id: int, attachment_id: int, db: Session=Depends(get_db), user: U…`: 
- `async delete_pre_po_receipt_attachment(receipt_id: int, attachment_id: int, db: Session=Depends(get_db), user…`: Only the person who uploaded a file (or an admin) can remove it, and only
- _5 private name(s) not listed_

### `app/modules/store/routes/reorder.py`

GET /store/reorder — items at or below their reorder point, net of what

- `async reorder_list(category: str \| None=Query(None), due_only: bool=Query(True, description='Only items at /…`: 

### `app/modules/store/routes/serials.py`

Serial numbers (SAP IQ01/IQ03 + serial history) — read side and the one

- class `StoreSerialQualityResultPayload(BaseModel)`: 
- `async serial_statuses(_user: User=Depends(require_store_lookup()))`: 
- `async list_serials(response: Response, item_id: int \| None=Query(None), status: str \| None=Query(None), loc…`: 
- `async available_serials(item_id: int=Query(...), location_id: int=Query(...), bin_id: int \| None=Query(None)…`: Units that can be picked for an issue / transfer at this store (In
- `async issued_serials(item_id: int=Query(...), issue_id: int \| None=Query(None), db: Session=Depends(get_db),…`: Units out on issue — feeds the serial picker of a material return.
- `async get_serial(serial_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('store', …`: 
- `async set_quality_result(serial_id: int, payload: StoreSerialQualityResultPayload, db: Session=Depends(get_db…`: 
- _2 private name(s) not listed_

### `app/modules/store/routes/settings.py`

Store settings endpoints.

- `async my_plant_access(db: Session=Depends(get_db), user: User=Depends(require_app_access('store')))`: What the Stock pages show as "Showing stock of: <plant>".

### `app/modules/store/routes/stock.py`

- `async list_balances(item_id: int \| None=Query(None), location_id: int \| None=Query(None), db: Session=Depen…`: 
- `async list_transactions(response: Response, item_id: int \| None=Query(None), location_id: int \| None=Query(…`: MB51 material document list. The total row count (for paging) is in
- `async transaction_users(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('store', 'movemen…`: Users who have posted stock movements — the MB51 'User' filter.
- `async export_transactions(item_id: int \| None=Query(None), location_id: int \| None=Query(None), transaction…`: MB51 to Excel — the same filters as the list, every matching row
- `async create_transaction(_user: User=Depends(require_tab_action('store', 'adjustments', 'create')))`: Removed — see MANUAL_ENTRY_REMOVED.
- `async vendor_options(db: Session=Depends(get_db), _user: User=Depends(require_app_access('store')))`: Vendor names for the stock-entry Vendor field: the Accounts vendor
- `async list_transaction_types(_user: User=Depends(require_app_access('store')))`: 
- `async clear_quarantine(payload: StoreQuarantineClear, db: Session=Depends(get_db), user: User=Depends(require…`: Takes damaged/rejected material out of a warehouse's quarantine
- `async stock_as_of_date(date: str \| None=Query(None, description='Closing date (YYYY-MM-DD), default today'),…`: 
- `async export_stock_as_of_date(date: str \| None=Query(None), from_date: str \| None=Query(None), location_id:…`: 
- _5 private name(s) not listed_

### `app/modules/store/routes/stock_adjustments.py`

- `async list_stock_adjustments(location_id: int \| None=Query(None), db: Session=Depends(get_db), user: User=De…`: 
- `async list_adjustment_approvers(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: The Approver picker of a new adjustment / a count's differences: the
- `async get_stock_adjustment(adjustment_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_ac…`: 
- `async create_stock_adjustment(payload: StoreStockAdjustmentCreate, background_tasks: BackgroundTasks, db: Ses…`: 
- `async approve_stock_adjustment(adjustment_id: int, db: Session=Depends(get_db), user: User=Depends(require_ta…`: Posts the adjustment (see _post_adjustment). Adjustments on the central
- `async reject_stock_adjustment(adjustment_id: int, payload: StoreStockAdjustmentRejectPayload, db: Session=Dep…`: 
- _5 private name(s) not listed_

### `app/modules/store/routes/stock_entries.py`

Manual stock entry documents (SE-…) — read-only history since 2026-10-12.

- class `StockEntryLine(BaseModel)`: 
- class `StockEntryCreate(BaseModel)`: 
- `async get_stock_entry_by_number(entry_number: str, db: Session=Depends(get_db), user: User=Depends(require_ap…`: Old entries stay viewable (Movements links here by SE number).
- `async get_stock_entry(entry_id: int, db: Session=Depends(get_db), user: User=Depends(require_app_access('stor…`: 
- `async create_stock_entry(_user: User=Depends(require_tab_action('store', 'adjustments', 'create')))`: Record Stock Entry is removed (2026-10-12) — see stock.MANUAL_ENTRY_REMOVED.
- `async add_stock_entry_attachments(entry_id: int, files: list[UploadFile]=File(...), db: Session=Depends(get_d…`: Add a document that came later (e.g. the supplier's invoice). Files
- `async download_stock_entry_attachment(entry_id: int, attachment_id: int, db: Session=Depends(get_db), user: U…`: 
- _6 private name(s) not listed_

### `app/modules/store/routes/stock_import.py`

Bulk import of stock entries and Excel export of the Stock page.

- `async import_template(db: Session=Depends(get_db), _user: User=Depends(_require_import))`: 
- `async import_stock(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(_require_impor…`: 
- `async export_stock(search: str \| None=Query(None), location_id: int \| None=Query(None), category: str \| No…`: Excel with two sheets — Balances and Movements — using the same filters as the Stock page.
- _3 private name(s) not listed_

### `app/modules/store/routes/stock_reservations.py`

- `async list_stock_reservations(item_id: int \| None=Query(None), location_id: int \| None=Query(None), status:…`: 
- `async get_stock_reservation(reservation_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_…`: 
- `async create_stock_reservation(payload: StoreStockReservationCreate, db: Session=Depends(get_db), user: User=…`: 
- `async create_stock_reservations_bulk(payload: StoreStockReservationBulkCreate, db: Session=Depends(get_db), u…`: Reserve several items in one go from the same store for the same
- `async reservation_lines_template(_user: User=Depends(require_tab_action('store', 'reservations', 'create')))`: Excel template for loading a reservation's item lines.
- `async import_reservation_lines(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(re…`: Reads item lines (item_code, quantity, remarks) from Excel / CSV into
- `async cancel_stock_reservation(reservation_id: int, db: Session=Depends(get_db), user: User=Depends(require_t…`: 
- `async fulfill_stock_reservation(reservation_id: int, db: Session=Depends(get_db), user: User=Depends(require_…`: Marks the reservation as consumed and releases its earmark. Does NOT
- `async list_statuses(_user: User=Depends(require_app_access('store')))`: 
- _2 private name(s) not listed_

### `app/modules/store/routes/stock_transfers.py`

Stock transfers between stores — transfer order → approval → dispatch →

- `async list_stock_transfers(from_location_id: int \| None=Query(None), to_location_id: int \| None=Query(None)…`: 
- `async get_stock_transfer(transfer_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access…`: 
- `async create_stock_transfer(payload: StoreStockTransferCreate, background_tasks: BackgroundTasks, db: Session…`: 
- `async cancel_stock_transfer(transfer_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_acc…`: 
- `async dispatch_stock_transfer(transfer_id: int, payload: StoreStockTransferDispatch, background_tasks: Backgr…`: 
- `async receive_stock_transfer(transfer_id: int, payload: StoreStockTransferReceive, background_tasks: Backgrou…`: 
- `async transfer_note_pdf(transfer_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access(…`: 
- _11 private name(s) not listed_

### `app/modules/store/routes/uoms.py`

- class `UomIn(BaseModel)`: 
- `uom_options(db: Session)`: Dropdown options for every UOM picker. Seeds the default list on an
- `async list_uoms(db: Session=Depends(get_db), _user: User=Depends(get_current_user))`: 
- `async create_uom(payload: UomIn, db: Session=Depends(get_db), _user: User=Depends(require_tab_action('store',…`: 
- `async update_uom(code: str, payload: UomIn, db: Session=Depends(get_db), _user: User=Depends(require_tab_acti…`: 
- `async delete_uom(code: str, db: Session=Depends(get_db), user: User=Depends(require_tab_access('store', 'uoms…`: Removes a unit nobody has used yet. A unit already on an item, PR,
- _2 private name(s) not listed_

### `app/modules/store/schemas/bin.py`

- class `StoreBinCreate(BaseModel)`: 
- class `StoreBinUpdate(BaseModel)`: 
- class `StoreBinResponse(BaseModel)`: 

### `app/modules/store/schemas/category.py`

- class `StoreItemCategoryCreate(BaseModel)`: 
- class `StoreItemCategoryUpdate(BaseModel)`: 
- class `StoreItemCategoryResponse(BaseModel)`: 

### `app/modules/store/schemas/item.py`

- class `StoreItemUnitName(BaseModel)`: The item's own name at one unit / plant (branch).
- class `StoreItemCreate(BaseModel)`: 
- class `StoreItemUpdate(BaseModel)`: 
- class `StoreItemResponse(BaseModel)`: 

### `app/modules/store/schemas/job_work.py`

- class `StoreJobWorkReceiptComponentPayload(BaseModel)`: 
- class `StoreJobWorkReceiptOutputPayload(BaseModel)`: 
- class `StoreJobWorkReceiptCreate(BaseModel)`: 
- class `StoreBatchStatusPayload(BaseModel)`: 

### `app/modules/store/schemas/location.py`

- class `StoreLocationCreate(BaseModel)`: 
- class `StoreLocationUpdate(BaseModel)`: 
- class `StoreLocationResponse(BaseModel)`: 

### `app/modules/store/schemas/material_issue.py`

- class `StoreMaterialIssueItemPayload(BaseModel)`: 
- class `StoreMaterialIssueItemResponse(BaseModel)`: 
- class `StoreReceiveBackItem(BaseModel)`: Job work: an item expected back from the vendor (quantity optional).
- class `StoreMaterialIssueCreate(BaseModel)`: 
- class `StoreMaterialIssueResponse(BaseModel)`: 

### `app/modules/store/schemas/material_return.py`

- class `StoreMaterialReturnItemPayload(BaseModel)`: 
- class `StoreMaterialReturnItemResponse(BaseModel)`: 
- class `StoreMaterialReturnApprovalResponse(BaseModel)`: 
- class `StoreMaterialReturnCreate(BaseModel)`: 
- class `StoreMaterialReturnResponse(BaseModel)`: 

### `app/modules/store/schemas/physical_count.py`

- class `StorePhysicalCountItemResponse(BaseModel)`: 
- class `StorePhysicalCountCreate(BaseModel)`: 
- class `StorePhysicalCountLine(BaseModel)`: 
- class `StorePhysicalCountCountsPayload(BaseModel)`: 
- class `StorePhysicalCountAddItemPayload(BaseModel)`: 
- class `StorePhysicalCountSubmitPayload(BaseModel)`: 
- class `StorePhysicalCountCancelPayload(BaseModel)`: 
- class `StorePhysicalCountResponse(BaseModel)`: 

### `app/modules/store/schemas/pre_po_receipt.py`

- class `PrePoReceiptItemCreate(BaseModel)`: 
- class `PrePoReceiptCreate(BaseModel)`: 
- class `PrePoReceiptCancel(BaseModel)`: 
- class `PrePoReceiptItemResponse(BaseModel)`: 
- class `PrePoReceiptAttachmentResponse(BaseModel)`: 
- class `PrePoReceiptResponse(BaseModel)`: 

### `app/modules/store/schemas/stock.py`

- class `StoreStockTransactionCreate(BaseModel)`: 
- class `StoreStockTransactionResponse(BaseModel)`: 
- class `StoreStockBalanceResponse(BaseModel)`: 
- class `StoreQuarantineClear(BaseModel)`: 

### `app/modules/store/schemas/stock_adjustment.py`

- class `StoreStockAdjustmentItemPayload(BaseModel)`: 
- class `StoreStockAdjustmentItemResponse(BaseModel)`: 
- class `StoreStockAdjustmentCreate(BaseModel)`: 
- class `StoreStockAdjustmentRejectPayload(BaseModel)`: 
- class `StoreStockAdjustmentResponse(BaseModel)`: 

### `app/modules/store/schemas/stock_reservation.py`

- class `StoreStockReservationCreate(BaseModel)`: 
- class `StoreStockReservationLine(BaseModel)`: 
- class `StoreStockReservationBulkCreate(BaseModel)`: One reservation document: the header (store, reserved for, required
- class `StoreStockReservationResponse(BaseModel)`: 

### `app/modules/store/schemas/stock_transfer.py`

- class `StoreStockTransferItemPayload(BaseModel)`: 
- class `StoreStockTransferItemResponse(BaseModel)`: 
- class `StoreStockTransferCreate(BaseModel)`: 
- class `StoreStockTransferResponse(BaseModel)`: 
- class `StoreStockTransferDispatch(BaseModel)`: 
- class `StoreStockTransferDispatchLine(BaseModel)`: 
- class `StoreStockTransferReceiveBin(BaseModel)`: 
- class `StoreStockTransferReceive(BaseModel)`: 

### `app/modules/store/service.py`

Plain-function helpers for the Store module — document number

- `generate_material_issue_number(db: Session)`: MI-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_stock_transfer_number(db: Session)`: ST-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_stock_adjustment_number(db: Session)`: SA-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_physical_count_number(db: Session)`: PC-[YEAR]-[NUMBER] (physical stock count), sequence scoped per year.
- `generate_stock_reservation_number(db: Session)`: RES-[YEAR]-[NUMBER], sequence scoped per year. (Not "SR-" — that
- `generate_material_return_number(db: Session)`: MR-[YEAR]-[NUMBER], sequence scoped per year.
- `fixed_length_code(name: str, length: int, taken)`: A code of exactly `length` letters/digits made from `name`, not in use
- `preview_item_code(db: Session)`: The code the next item would get (not reserved).
- `generate_item_code(db: Session)`: Next global item number, at least 2 digits (01 … 99, 100 …). Serialized
- `generate_stock_entry_number(db: Session)`: SE-[YEAR]-[NUMBER], sequence scoped per year.
- _2 private name(s) not listed_

### `app/modules/store/services/approvals.py`

Store approvals on the central approval engine

- `return_context_fields()`: 
- `return_default_stages(rows: list[dict] \| None=None)`: Default stages from the code-fixed return sources/conditions. `rows`
- `adjustment_default_stages()`: 
- `holds_adjustment_approve(user)`: Who may approve a stock adjustment / count differences: the Role
- `adjustment_approver_ids(db: Session)`: Active users who can be named as the approver of an adjustment.
- `ensure_adjustment_approver(approver, what: str='stock adjustments')`: 400 with the reason when the named approver lacks the Approve tick.
- `transfer_default_stages()`: The manager of the sending store answers for the stock leaving it and
- `ensure_return_workflow(db: Session)`: The stored Material Return workflow — on first use it is created from
- `migrate_store_approval_workflows(bind)`: One-off: create the Store approval workflows from today's config
- _2 private name(s) not listed_

### `app/modules/store/services/batches.py`

Batch management (SAP MSC1N / MMBE batch stock / batch determination).

- `is_batch_managed(item: StoreItem \| None)`: 
- `generate_batch_number(db: Session)`: BT-[YEAR]-[NUMBER], sequence scoped per year (same locking as the other Store numbers).
- `validate_grn_line_batches(item: StoreItem, received_qty: float, batches: list)`: Batch-managed item: the vendor's heats must be listed and add up to the
- `create_grn_batches(db: Session, *, grn, line, item: StoreItem, vendor_id: int \| None, vendor_name: str \| No…`: 
- `line_batches(db: Session, grn_item_id: int)`: 
- `grn_line_splits(db: Session, line, qty: float)`: How a GRN line's accepted quantity is posted: one row per heat for a
- `apply_line_inspection(db: Session, line, entries: list \| None)`: GRN store inspection of a batch-managed line. One heat, or the whole line
- `batches_for_lines(db: Session, line_ids: list[int])`: 
- `batch_stock(db: Session, *, item_id: int \| None=None, location_id: int \| None=None, batch_numbers: list[str…`: {(item_id, batch_number, location_id): {free, quality, blocked, vendor}}
- `available_batches(db: Session, item: StoreItem, location_id: int)`: Batches of the item with Free stock at the store, in pick order
- `allocate_issue(db: Session, item: StoreItem, location_id: int, qty: float, batch_number: str \| None, taken: …`: Batch determination for an issue line. Not batch-managed → as given.
- `batch_dict(db: Session, b: StoreBatch, stock: dict \| None=None)`: 
- `trace(db: Session, b: StoreBatch)`: Batch → GRN / vendor / TC → every movement → issues (work order,
- _1 private name(s) not listed_

### `app/modules/store/services/bins.py`

WM bin stock (SAP LS24 stock per material / LS26 stock per bin, LT10 bin

- class `BinError(ValueError)`: A bin rule broken — the message says what to do.
- `physical_sign(transaction_type: str)`: +1 when the movement brings material into the store, −1 when it takes
- `bin_quantities(db: Session, *, location_id: int \| None=None, item_id: int \| None=None, bin_id: int \| None=…`: {(item_id, location_id, bin_id[, batch_number]): qty} for every bin
- `bin_qty(db: Session, item_id: int, location_id: int, bin_id: int, batch_number: str \| None=None)`: 
- `physical_qty(db: Session, item_id: int, location_id: int)`: 
- `unassigned_qty(db: Session, item_id: int, location_id: int)`: 
- `bin_label(b: StoreBin \| None)`: 
- `validate_bin(db: Session, bin_id: int \| None, location_id: int, *, what: str='this line')`: The bin must exist, be active and belong to the SAME store.
- `ensure_pick_possible(db: Session, *, item: StoreItem, location_id: int, qty: float, bin_id: int \| None, batc…`: Outbound from a bin: the bin must hold the quantity. Outbound without a
- `bin_if_covered(db: Session, item_id: int, location_id: int, bin_id: int \| None, qty: float)`: For corrections that must never be blocked (GRN reversal, vendor
- `generate_bin_move_number(db: Session)`: 
- `move_between_bins(db: Session, *, item: StoreItem, location_id: int, from_bin_id: int \| None, to_bin_id: int…`: 
- `stock_by_bin(db: Session, *, location_ids: set[int] \| None, location_id: int \| None=None, item_id: int \| N…`: LS24 / LS26 rows: item × store × bin (with an 'Unassigned' row per
- _1 private name(s) not listed_

### `app/modules/store/services/iso_registers.py`

The owner's ISO store formats (F/STR/02-06) filled from portal data and

- class `RegisterError(ValueError)`: A request the register can't be made for — the message says how to fix it.
- `load_template(name: str)`: 
- `to_bytes(wb: Workbook)`: 
- `make_room(ws: Worksheet, first_row: int, last_row: int, needed: int, style_row: int \| None=None)`: Grow the blank grid first_row..last_row to `needed` rows. New rows go in
- `build_issue_slip(db: Session, issue)`: Store Requisition Slip for one Material Issue. QTY. REQUIRED is the
- `build_issue_slip_pdf(db: Session, issue)`: The same F/STR/04 Store Requisition Slip as a print-ready A4 landscape PDF
- `build_issue_register(db: Session, user, *, date_from: date, date_to: date, location_ids: set[int] \| None)`: 
- `inward_rows(db: Session, user, *, date_from: date, date_to: date, location_ids: set[int] \| None, include_grn…`: One row per received line. A GRN line that only settles goods already
- `build_inward_register(db: Session, user, *, date_from: date, date_to: date, location_ids: set[int] \| None, i…`: 
- `outward_rows(db: Session, user, *, date_from: date, date_to: date, location_ids: set[int] \| None, include_is…`: Goods that left through the gate, one row per line:
- `build_outward_register(db: Session, user, *, date_from: date, date_to: date, location_ids: set[int] \| None, …`: 
- `rack_of(bin_row: StoreBin, by_id: dict[int, StoreBin])`: Rack (sheet) a bin is printed on:
- `natural_key(s: str)`: 
- `inventory_data(db: Session, *, location_id: int, month_start: date, rack: str \| None=None)`: {rack: [row]} for one store and month. A row is an item in a bin with
- `build_inventory_register(db: Session, *, location_id: int, month_start: date, rack: str \| None=None)`: 
- `stream_name(prefix: str, *parts)`: 
- _20 private name(s) not listed_

### `app/modules/store/services/item_accounts.py`

Which ledger a purchase / sale of an item books to (account determination).

- `check_item_ledger(db: Session, purpose: str, account_id: int \| None)`: Validate a ledger picked for an item or category. Raises ValueError
- `item_ledger(db: Session, item: StoreItem, purpose: str)`: (ledger, source) for `purpose` ('purchase' / 'sales'). source is
- `ledger_label(db: Session, account_id: int \| None)`: '5001 — Purchases' for display, None when unset / missing.

### `app/modules/store/services/item_duplicates.py`

Store › Item Master › Find duplicates (owner, 2026-11-23).

- `spelling_variant(a: str, b: str)`: Two name keys that differ only by a spelling slip in one or two words
- `spec_key(text: str \| None)`: Specification with case, spaces and the size separator ignored but the
- `find_duplicate_groups(db: Session)`: 
- _3 private name(s) not listed_

### `app/modules/store/services/item_similar.py`

'Is it already in the Item Master?' (owner, 2026-11-14).

- `words(text: str \| None)`: Lower-case words and numbers; 'M-12' and 'M12' both give 'm12'.
- `name_key(text: str \| None)`: Same words in any order -> same key.
- `similar_items(db: Session, name: str, spec: str \| None=None, vendor_id: int \| None=None)`: 
- _1 private name(s) not listed_

### `app/modules/store/services/job_work.py`

Job work / subcontracting (SAP item category L + ME2O stock at vendor,

- `is_job_work(issue: StoreMaterialIssue \| None)`: 
- `posted_to_vendor(db: Session, issue: StoreMaterialIssue \| None)`: True when the challan's stock went to With-vendor stock (jobwork_out).
- `is_capital(item: StoreItem \| None)`: 
- `limit_days(item: StoreItem \| None)`: 
- `generate_receipt_number(db: Session)`: JWR-[YEAR]-[NUMBER].
- `challan_lines(db: Session, *, issue_ids: list[int] \| None=None, vendor_id: int \| None=None, location_ids: s…`: One row per job-work challan line with what is still at the vendor.
- `outstanding_for_receipt(db: Session, issue_item: StoreMaterialIssueItem)`: What can still be consumed from a challan line: sent − returned
- `vendor_stock(db: Session, *, location_ids: set[int] \| None=None, vendor_id: int \| None=None)`: ME2O: what each vendor holds of ours, per item.
- `itc04(db: Session, *, date_from: date, date_to: date, location_ids: set[int] \| None=None)`: ITC-04 (goods sent to / received back from a job worker) for a period.
- `itc04_workbook(data: dict)`: 
- `cost_shares(outputs: list[tuple[StoreItem, float, float \| None]])`: Share (%) of the component value each processed item carries.
- `create_receipt(db: Session, payload, user)`: Posts: jobwork_consume per component (With vendor → used up, at the
- `receipt_outputs(rec: StoreJobWorkReceipt)`: Output rows; a receipt saved before outputs existed reads its header.
- `receipt_dict(db: Session, rec: StoreJobWorkReceipt)`: 
- `reminder_step(days_out: int, capital: bool, already: int \| None)`: The highest reminder step reached and not yet sent, else None.
- _1 private name(s) not listed_

### `app/modules/store/services/plant_access.py`

Plant-wise (unit-wise) stock visibility for the Store module — now a thin

- `is_unrestricted_user(user: User)`: 
- `user_plant_ids(db: Session, user: User, config: dict \| None=None)`: Plant (branch) ids whose stores the user may see, or None for every plant.
- `visible_location_ids(db: Session, user: User)`: Store (StoreLocation) ids the user may see, or None for all.
- `filter_by_location(query: Query, column, allowed: set[int] \| None)`: Narrows a list query to the allowed stores (no-op when unrestricted).
- `ensure_location_allowed(db: Session, user: User, location_id: int \| None, allowed: set[int] \| None=None)`: 403s when the user's Store data scope doesn't cover this store — used
- `migrate_store_plant_access(bind)`: One-off conversion of the old Store › Settings › Plant Access list into

### `app/modules/store/services/plant_data.py`

Material master plant views — the one reader every planner uses.

- `plant_view(db: Session, item: StoreItem \| int, branch_id: int \| None)`: Planning data of one item at one plant (branch_id None = company-wide).
- `plant_views(db: Session, item_ids, branch_id: int \| None)`: plant_view for many items in two queries — {item_id: view}.
- `plant_rows(db: Session, item_id: int)`: 
- `branch_of_location(db: Session, location_id: int \| None)`: 
- `purchasing_block_message(db: Session, item: StoreItem, branch_id: int \| None)`: Real reason when the item is blocked for purchasing at this plant.
- `validate_plant_payload(db: Session, item: StoreItem, data: dict)`: Cleans one plant-view payload; raises ValueError with what to fix.
- _1 private name(s) not listed_

### `app/modules/store/services/posting_period.py`

MM posting period (SAP MMPV / OMSY) for goods movements.

- `stock_posting_block_reason(db: Session, d: date)`: Why a goods movement can't be dated `d`, or None if it can.
- `assert_stock_postable(db: Session, d: date \| None)`: Raises ValueError (real reason + fix) if `d` is in a closed period /
- _1 private name(s) not listed_

### `app/modules/store/services/project_stock.py`

Project stock — material held for a project (or, for a historic sales-order project, its vehicle / lot).

- `is_store_manager(user, location=None)`: Store Manager authority: the user flag, the store's own manager, or an admin.
- `element_label(db: Session, element_id: int \| None)`: 'PEW-80 / 01 · Vehicle 1' for messages and responses.
- `scope_label(db: Session, project_id: int \| None, element_id: int \| None)`: 'PEW-80 / 01 · Vehicle 1' for a unit, 'PEW-82 (whole project)' for project-level stock.
- `element_info(db: Session, element_id: int \| None, project_id: int \| None=None)`: Display fields for responses / chips (empty dict when unlinked). A project-level record
- `element_for_schedule_row(db: Session, schedule_id: int \| None)`: The element a Sales delivery row ships: its vehicle element, or the lot
- `work_order_context(db: Session, ref: str \| None)`: What a 'Work order no.' on an issue points at: a Production work order
- `resolve_issue_project(db: Session, issue_type: str \| None, payload)`: Decide the project link of a new material issue.
- `active_holds(db: Session, item_id: int, location_id: int, *, lock: bool=True)`: 
- `consume_element_holds(db: Session, *, item_id: int, location_id: int, qty: float, element_id: int \| None, pr…`: Before issuing `qty` to `element_id` (or, with no element, to the whole `project_id`), hand
- `secure_issue_qty(db: Session, *, item_id: int, location_id: int, qty: float, element_id: int \| None, user, l…`: Make `qty` issuable for `element_id` / `project_id` (both None = a non-project issue; a
- `reserve_for_element(db: Session, *, item_id: int, location_id: int, qty: float, element_id: int \| None, user…`: Hold `qty` of free stock for an element — or, with no element, for the whole `project_id` (a
- `hold_settled_for_project(db: Session, ln, qty: float, *, location_id: int, user_id: int \| None, grn_no: str)`: A GRN line settled `qty` that a Before-PO receipt had already put into Free stock (no posting, so no
- `release_line_holds(db: Session, line_id: int, grn_no: str)`: GRN reversal: release every active project hold the GRN line created (for the part that was settled…
- `on_free_stock_in(db: Session, txn)`: Stock-ledger posting hook: when material of a project PO line reaches
- `before_outbound(db: Session, *, item_id: int, location_id: int, transaction_type: str, quantity: float, refer…`: Stock-ledger pre-posting hook: a GRN reversal takes its stock back out —
- `project_level_store_cell(db: Session, project)`: Store cell of a project without units: material held for the project itself and material
- _11 private name(s) not listed_

### `app/modules/store/services/reorder.py`

Reorder-point planning (SAP "VB" consumption-based planning).

- `on_order(db: Session, item_ids: set[int])`: Quantity on order per item and the document numbers behind it.
- `suggest(item: StoreItem, projected: float)`: Top up to maximum stock when set; else the reorder quantity; else the
- `reorder_rows(db: Session, *, category: str \| None=None, due_only: bool=True, branch_id: int \| None=None)`: 
- _2 private name(s) not listed_

### `app/modules/store/services/serials.py`

Serial number management (SAP IQ01 / serial profile on GR and GI).

- class `SerialError(ValueError)`: A serial-number rule broken — the message says what to do.
- `is_serialised(item: StoreItem \| None)`: 
- `normalise(serials: list[str] \| None)`: 
- `check_list(item: StoreItem, qty: float, serials: list[str] \| None, *, action: str)`: The serial list for `qty` units of a serialised item: required, one per
- `move(db: Session, units: list[StoreSerialNumber], to_status: str, event: str, *, user_id: int \| None, refere…`: Moves units to `to_status` (setting any extra fields first, so the
- `check_new_for_grn(db: Session, item: StoreItem, qty: float, serials: list[str] \| None)`: 
- `receive_on_grn(db: Session, *, grn, line, item: StoreItem, serials: list[str], vendor_name: str \| None, user…`: 
- `line_units(db: Session, grn_item_id: int, statuses: tuple[str, ...] \| None=None)`: 
- `inspect_grn_line(db: Session, *, grn, line, item: StoreItem, rejected_serials: list[str] \| None, user_id: in…`: GRN inspection of a serialised line: the rejected units must be named
- `lot_decided(db: Session, *, line, accepted: float, rejected: float, user_id: int, reason: str \| None)`: Quality lot usage decision on a serialised GRN line. All accepted / all
- `set_quality_result(db: Session, unit: StoreSerialNumber, to_status: str, user_id: int, reason: str)`: Store names which unit of a partly-accepted lot passed / failed.
- `reverse_grn_line(db: Session, *, grn, line, user_id: int, reason: str)`: 
- `return_to_vendor(db: Session, *, line, item: StoreItem, source: str, qty: float, serials: list[str] \| None, …`: RTV of a serialised GRN line: named units, or — when only that many are
- `pick(db: Session, item: StoreItem, location_id: int, qty: float, serials: list[str] \| None, *, statuses: tup…`: The units named for an outbound move — each must be In stock at that
- `issue_units(db: Session, units: list[StoreSerialNumber], *, issue, line, against: str \| None, user_id: int)`: 
- `check_return(db: Session, item: StoreItem, qty: float, serials: list[str] \| None, source_issue_id: int \| No…`: 
- `return_units(db: Session, item_id: int, serials: list[str] \| None, *, location_id: int, bin_id: int \| None,…`: 
- `book_on_transfer(db: Session, units: list[StoreSerialNumber], transfer_item_id: int)`: 
- `transfer_units(db: Session, transfer_item_id: int)`: 
- `dispatch_transfer(db: Session, line, transfer_number: str, user_id: int)`: 
- `receive_transfer(db: Session, line, to_location_id: int, to_bin_id: int \| None, transfer_number: str, user_i…`: 
- `release_transfer(db: Session, line)`: 
- `serial_dict(db: Session, u: StoreSerialNumber, *, items=None, locs=None, bins=None)`: 
- `history(db: Session, u: StoreSerialNumber)`: 
- _1 private name(s) not listed_

### `app/modules/store/services/stock_asof.py`

Stock on a posting date (SAP MB5B) — rebuilt from the stock ledger.

- `external_sign(transaction_type: str)`: +1 for a row that brings stock into the company's stores, -1 for one
- `check_not_future(as_of: date)`: 
- `quantities_as_of(db: Session, as_of: date, *, location_ids: set[int] \| None=None, item_id: int \| None=None)`: {(item_id, location_id): {"free", "quality", "blocked", "vendor", "total"}} as on
- `movements_between(db: Session, from_date: date, to_date: date, *, location_ids: set[int] \| None=None, item_i…`: {(item, store): {"receipts", "issues"}} — quantity that came into /
- `rates_as_of(db: Session, item_ids: set[int], as_of: date)`: {item_id: (rate, rate_source)} — the weighted average after the last
- `unvalued_items_in_range(db: Session, from_date: date, to_date: date)`: Items with a stock movement in the range that carries no valuation
- `closing_stock_rows(db: Session, as_of: date)`: Per item, all stores and every stock type (Free + Quality + Blocked +
- `stock_on_date_report(db: Session, *, from_date: date, to_date: date, location_ids: set[int] \| None=None, loc…`: MB5B: per item and store — opening (end of the day before from_date),
- _1 private name(s) not listed_

### `app/modules/store/services/stock_ledger.py`

- `register_pre_posting_hook(fn)`: 
- `register_posting_hook(fn)`: 
- `get_locked_balance(db: Session, item_id: int, location_id: int)`: Row-locks (or creates) the (item, location) balance row. Callers that
- `post_stock_transaction(db: Session, *, item_id: int, location_id: int, transaction_type: str, quantity: float…`: Writes one immutable ledger row and applies its effect to the
- `adjust_reserved_qty(db: Session, *, item_id: int, location_id: int, delta: float)`: Moves stock between "available" and "reserved" without touching
- _3 private name(s) not listed_

### `app/modules/store/services/stock_values.py`

Store › Items › "Stock value & rates" (a sensitive feature): who sees money

- `sees_stock_values(user)`: 
- `sees_standard_cost(user)`: Standard cost is an editable item field: whoever edits items sees it
- `mask_values(data, keys=VALUE_KEYS)`: Copy of a dict / list tree with `keys` set to None (in place for
- `mask_for(user, data, keys=VALUE_KEYS)`: `data` unchanged for users who see stock values, masked otherwise.
- `blank_model(user, model, fields)`: Pydantic model copy with `fields` set to None for users without the switch.

### `app/modules/store/services/store_events.py`

Helpers for Store role-based notifications (events: app/core/events/store.py).

- `location_opener(db: Session, *location_ids: int \| None)`: can_open for notify_event: the member's Store data scope covers at
- `pending_approvers(req)`: Approvers the approval engine just notified directly (skip them).
- `user_by_id(db: Session, user_id: int \| None)`: 

### `app/modules/store/services/transfer_gst.py`

GST on stock transport between plants (SAP STO / MIGO 303-305 with an

- `plant_gst(db: Session, location_id: int)`: GST identity of the plant a store belongs to: branch, GSTIN, state.
- `classify(db: Session, transfer: StoreStockTransfer)`: Which document the transfer needs. Raises ValueError (what to fix).
- `next_tax_invoice_number(db: Session, state_code: str, d: date)`: BT<state>/<FY>/<NNNN> — one consecutive series per GSTIN (state) and
- `validate_eway(number: str \| None, needed: bool, cls: dict)`: 
- `apply_tax(db: Session, transfer: StoreStockTransfer, cls: dict, rates: dict[int, float])`: Fills the GST data on a dispatched transfer. `rates` = transfer price
- `decorate_note(db: Session, transfer: StoreStockTransfer, spec: dict)`: Turns the Stock Transfer Note spec into the GST document the transfer
- `in_transit_rows(db: Session, allowed_locations: set[int] \| None=None)`: Stock in transit between stores (dispatched, not yet received) — owned
- _1 private name(s) not listed_

### `app/modules/store/services/valuation.py`

Weighted (moving) average valuation engine — Store foundation plan §5.1.

- `valuation_enabled(db: Session)`: 
- `ledger_sort_key(item_id: int \| None, location_id: int \| None=None)`: Sort key for posting a multi-line document: (item, store). Every
- `lock_valuation(db: Session, item_id: int)`: Row-locks (or creates) the item's valuation row. Taken BEFORE the
- class `PricedMovement()`: Result of pricing one ledger row against the item's valuation. Pure —
- `price_movement(db: Session, val: StoreItemValuation, *, item_id: int, transaction_type: str, quantity: float,…`: Applies §5.1.1 / §5.1.2 to one row. Raises ValueError (user-readable)
- `commit_valuation(db: Session, val: StoreItemValuation, priced: PricedMovement, *, item_id: int, reference_typ…`: Writes the priced result: events, the valuation row, and the
- `mirror_average(db: Session, item_id: int, avg_rate: float)`: store_items.moving_average_cost follows the average for the readers
- `current_rate(db: Session, item_id: int)`: The item's current weighted-average rate: the valuation row's average,
- _10 private name(s) not listed_

### `app/modules/store/settings.py`

Store → valuation settings (foundation plan §5.2) on the shared settings

- `get_setting(db, key: str)`: 

