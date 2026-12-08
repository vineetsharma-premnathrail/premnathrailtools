# Code reference (backend): p2p

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/modules/p2p/access.py`

Procurement data scope (app/core/data_scope.py) — the "which records" half

- `is_po_maker(user)`: True for the people who make the PO in Accounts: Create on Procurement > Purchase Orders. Merely vi…
- `approver_expr(user: User)`: Requisitions the user approves / approved, whatever the scope says.
- `notified_expr(user: User)`: Requisitions whose Notify list names the user (pr_notify_people.py): they may open them read-only.
- `handed_off_expr()`: Requisitions with at least one RFQ sent to Accounts (a hand-off, live or withdrawn).
- `desk_expr(user: User)`: Requisitions Accounts may read: Create on Procurement > Purchase Orders and the requisition has a h…
- `desk_can_read_pr(db: Session, user: User, pr: P2PRequest)`: True when the user makes POs in Accounts (Create on Purchase Orders) and the requisition has an RFQ…
- `pr_scope_expr(db: Session, user: User)`: SQL filter for the requisitions the user's Procurement data scope covers
- `scope_prs(query: Query, db: Session, user: User)`: 
- `is_pr_approver_party(db: Session, user: User, pr: P2PRequest)`: True when the user approves (or may act for an approver on) the requisition or one of its POs.
- `ensure_pr_in_scope(db: Session, user: User, pr: P2PRequest, *, read_only: bool=False)`: 403 with the user's scope when the requisition is outside it (approvers,
- _4 private name(s) not listed_

### `app/modules/p2p/account_assignment.py`

PR account assignment (SAP ME51N account assignment category).

- `resolve(db: Session, data: dict, *, required: bool=False)`: {account_assignment, <4 FKs>, label} from a payload dict; raises
- `apply(db: Session, pr, data: dict)`: Sets the account assignment on a PR (raises ValueError).
- `label_for(db: Session, pr)`: 
- `rnd_project_label(db: Session, pr)`: "<number> — <title>" of the R&D project a PR is charged to.
- `options(db: Session, kind: str, search: str \| None=None, limit: int=50)`: Open records a requisition can be charged to, for the PR form picker.
- _1 private name(s) not listed_

### `app/modules/p2p/approval_mail_lines.py`

Line items shown in the approval email for requisitions and purchase

- _4 private name(s) not listed_

### `app/modules/p2p/approvals.py`

Procurement approvals on the central approval engine

- `seed_workflows(db: Session)`: Create the stored Procurement workflows from the old Settings approver
- `migrate_p2p_approval_workflows(bind)`: Data migration for the combined central-authorization migration: turn
- `estimate_pr_value(db: Session, pr: P2PRequest)`: (estimated value of the requisition, whether some line has no known price).
- `non_l1_lines(db: Session, pr: P2PRequest, po: P2PPurchaseOrder)`: How many lines of the PO go to a vendor who is not the lowest (L1) quote for that line in
- `is_single_quotation(db: Session, po: P2PPurchaseOrder)`: True when the PO was not bought on a real competition: no RFQ on record, the RFQ was flagged single…
- `rate_differs_lines(db: Session, po: P2PPurchaseOrder)`: How many lines of a PO Accounts uploaded carry a rate other than the one awarded to the vendor on t…
- `po_risk_flags(db: Session, pr: P2PRequest, po: P2PPurchaseOrder)`: The risk facts a PO approval is judged on: lines above the requisition, lines with a vendor
- `submit_pr(db: Session, pr: P2PRequest, requester: User)`: Send a requisition into approval. If the workflow is off (or no stage
- `po_risk_context(po: P2PPurchaseOrder, risk: dict)`: The PO fields of the approval context (see _PO_CONTEXT_FIELDS).
- `submit_po(db: Session, pr: P2PRequest, po: P2PPurchaseOrder, submitter: User)`: Send a PO into approval (PO → issued; the requisition's header status is
- `preview_po_approvers(db: Session, pr: P2PRequest, po: P2PPurchaseOrder)`: Who will approve this PO, stage by stage, before it is sent for approval (owner, 2026-12-03: shown …
- `pr_request(db: Session, pr_id: int)`: 
- `latest_po(db: Session, pr_id: int, *, live_only: bool=True)`: 
- `pending_po_requests(db: Session, pr_id: int)`: (PO, its pending approval request) for every live PO of the requisition
- `po_request(db: Session, pr_id: int)`: The PR's PO approval to show: a live PO waiting for approval (the newest),
- `pending_approvers(db: Session, req: ApprovalRequest \| None)`: (approver, stage name) for every slot of the request's current stage.
- `approval_info(db: Session, pr: P2PRequest, user: User \| None)`: The engine approval this requisition is at, for lists and the detail
- `engine_party_pr_ids(user: User)`: SELECT of requisition ids the user approves (or approved) through the
- `po_engine_party_pr_ids(user: User)`: Requisition ids whose PO the user approves (or approved) through the engine.
- `pr_engine_party_pr_ids(user: User)`: Requisition ids the user approves (or approved) at PR stage through the engine.
- `pr_engine_approved_by_pr_ids(user: User)`: Requisition ids on which the user APPROVED a PR-stage step through the engine (as approver,
- `can_act_now(db: Session, user: User, pr: P2PRequest)`: Delegate / escalation target / approver of the live PR step or of any live
- `is_approver_user(db: Session, user: User)`: (is_pr_approver, is_po_approver) through the engine — someone with an
- _19 private name(s) not listed_

### `app/modules/p2p/buyer_responsibility.py`

Buyer responsibility (2026-11-06): which buyer owns which Item Master category.

- class `BuyerResponsibilityError(ValueError)`: A save the user must fix; the message says what and how.
- class `BuyerResponsibilityConflict(Exception)`: Someone else saved buyer responsibility after this editor loaded it.
- `load_map(db: Session)`: Saved category_id -> buyer user_id, exactly as stored (not filtered).
- `is_buyer(user: User)`: 
- `eligible_buyers(db: Session)`: 
- `category_buyer_id(db: Session, category: str \| None=None, item_type: str \| None=None, item_id: int \| None=…`: Active buyer who owns the item's category, or None. The category comes
- `buyer_duties(db: Session, user_id: int)`: What a person is buyer of: the Item Master category names they own in
- `current_version(db: Session)`: A fingerprint of the saved map. A PUT may send it back as "version" so an
- `build_payload(db: Session, can_edit: bool)`: 
- `validate(db: Session, body: Any)`: Body {"buyers": [{"user_id", "category_ids"}]} -> clean category_id -> user_id.
- `save(db: Session, user: User, clean: dict[int, int], expected_version: str \| None=None)`: Replace the saved map with `clean` and audit the change. Returns whether
- _9 private name(s) not listed_

### `app/modules/p2p/default_access.py`

Default Procurement roles and PR / PO approval workflows (owner, 2026-11-19).

- `apply_default_procurement_access(conn)`: Create / overwrite the four roles, add their users from data, set the PR and PO
- `apply_po_desk_defaults(conn)`: Create the "Accounts - Purchase Orders" role (no members) and the p2p.rfq_reopen workflow when abse…
- _6 private name(s) not listed_

### `app/modules/p2p/grn_documents.py`

GRN gate entry + vendor document fields (MIGO header / gate register) and

- `generate_gate_entry_number(db: Session)`: 
- `find_duplicate_invoice(db: Session, po, invoice_number: str, exclude_grn_id: int \| None=None)`: Another live GRN of the same vendor carrying this invoice no. (case /
- `validate_grn_documents(db: Session, po, payload)`: The GRN header document fields, cleaned and checked; 422 / 409 with the
- `validate_grn_line_extras(db: Session, store_item, item_payload, location_id: int)`: Invoice quantity, putaway bin and serial numbers of one GRN line;
- _1 private name(s) not listed_

### `app/modules/p2p/grn_posting.py`

GRN stock postings (SAP MIGO 101 into Quality stock, then 321 / 350).

- `receive_into_quality(db: Session, grn, line, user_id: int)`: 101 into Quality stock: the full received quantity, per heat.
- `receive_into_free(db: Session, grn, line, user_id: int, settled: float=0.0)`: Item without the Quality-check flag: the full received quantity goes
- `post_quality_inspection(db: Session, grn, line, user_id: int)`: GRN inspection of a line received into Quality stock: accepted →
- `return_rejected_to_vendor(db: Session, grn, line, qty: float, user_id: int, rtv_number: str, return_date, rem…`: Rejected goods of a Quality-stock line leave Blocked stock (SAP 122
- `reverse_quality_line(db: Session, grn, line, user_id: int, today, reason: str)`: 102 for a line received into Quality stock: take back out whatever of
- `settle_line(db: Session, grn, line, receipt, qty: float, user_id: int)`: Marks `qty` of a GRN line as settled by the receipt's stock: line.pre_po_qty, the receipt line's
- `settle_fully_received(line)`: Every received unit of the line was settled: it is accepted and in Free stock already.
- `release_settlement(db: Session, grn, receipt, lines, user_id: int)`: GRN reversal: the settled part of each line stays in stock (it came in with the Before-PO receipt),
- _5 private name(s) not listed_

### `app/modules/p2p/info_records.py`

ME11/ME13 purchasing info records, ME01 source list, ME1P price history.

- `info_record(db: Session, vendor_id: int \| None, store_item_id: int \| None, on: date \| None=None)`: The vendor's active info record for the item, valid on `on` (today).
- `default_price(db: Session, vendor_id: int \| None, store_item_id: int \| None, on: date \| None=None, user=No…`: ME21N price proposal: the valid info record's price, else the last
- `upsert_from_po(db: Session, po: P2PPurchaseOrder)`: On PO release (final approval) and on an approved amendment: record
- `ensure_source_allowed(db: Session, vendor_id: int \| None, store_item_ids, on: date \| None=None, vendor_name…`: ME01: an item with a source list may only be ordered from a listed,
- `released_po_lines_query(db: Session)`: PO lines whose PO is past approval (issued and not draft/cancelled),
- `price_history(db: Session, store_item_id: int, vendor_id: int \| None=None, limit: int=200, user=None)`: Released PO prices of an item, newest first. With `user` the rows are limited to the POs the
- `last_po_price(db: Session, store_item_id: int \| None, user=None)`: 
- `source_vendors(db: Session, store_item_id: int, on: date \| None=None)`: 
- `search_info_records(db: Session, *, store_item_id: int \| None=None, vendor_id: int \| None=None, unlinked: b…`: 
- `item_overview(db: Session, store_item_id: int, user=None)`: "Who supplies this item, at what rate, and what did we last pay" —
- `tally_by_po_id(db: Session, po_ids)`: po id -> Tally PO number, for the ids that have one (one query). The catalog rows keep only the por…
- _2 private name(s) not listed_

### `app/modules/p2p/item_link.py`

Item Master link for purchase lines.

- `purchasable_item(db: Session, store_item_id: int \| None, label: str)`: The active Item Master row for a purchase line, or a 422 that says
- `item_snapshot(item: StoreItem)`: Fields a purchase line copies from the Item Master when it is raised —
- `item_category_for(db: Session, store_item_id: int \| None)`: PO item category (stock / service / asset) for a line, from its Item
- `manual_line(db: Session, line, label: str)`: A typed PR line (no Item Master item yet) checked and shaped like an

### `app/modules/p2p/landed_cost.py`

Landed cost: delivery costs loaded into stock value (SAP ME21N delivery

- class `LandedCostError(ValueError)`: 
- `apportion(amount: float, weights: dict[int, float])`: Splits `amount` over keys in proportion to weights, to the paisa; the
- `planned_allocation(db: Session, po)`: Planned delivery cost per PO line (₹, whole ordered quantity).
- `landed_uplift(po_item)`: Planned delivery cost per ordered unit of a PO line.
- `landed_rate(po_item)`: GRN valuation rate of a PO line: PO rate (excl. GST) in rupees plus the
- `clean_charge(data: dict)`: 
- `ensure_charges_editable(db: Session, po)`: 
- `charges_view(db: Session, po)`: 
- `voucher_row(v: P2PLandedCostVoucher)`: 
- `received_qty_by_line(db: Session, po)`: Quantity received and still with us per PO line (GRNs not reversed;
- `post_voucher(db: Session, po, data: dict, user_id: int)`: Apportions a delivery cost billed after receipt and loads it into the
- _5 private name(s) not listed_

### `app/modules/p2p/line_progress.py`

Where every line of a requisition stands, derived (never stored).

- `pr_rollup(lines: dict[int, 'LineProgress'])`: (stage, label, note) of a requisition from its lines' progress, or None when it has no lines.
- class `LineProgress()`: 
- `line_progress(db: Session, pr: P2PRequest)`: pr_item_id -> LineProgress for every line of `pr`, a fixed number of queries.
- `line_progress_many(db: Session, prs: list[P2PRequest])`: pr id -> {pr_item_id -> LineProgress} for several requisitions at once. The queries are shared (one…
- `tracker_label(lp: LineProgress)`: The line's stage on the requisition page's Fulfillment column (owner, 2026-12-03), one step further…
- _5 private name(s) not listed_

### `app/modules/p2p/models/goods_receipt.py`

- class `P2PGoodsReceipt(Base, TimestampMixin)`: A goods receipt note against one Purchase Order — the real,
- class `P2PGoodsReceiptItem(Base, TimestampMixin, OrderProjectLineMixin)`: One PO line item's receipt + quality-inspection result. quality_status
  - `item_code(self)`
  - `receipt_variance(self)`
- class `P2PGoodsReceiptAttachment(Base, TimestampMixin)`: The vendor's tax invoice / delivery challan (or another paper) attached to a GRN

### `app/modules/p2p/models/landed_cost.py`

Delivery costs and landed cost (SAP ME21N delivery-cost conditions FRA1 /

- class `P2PPOCharge(Base, TimestampMixin)`: 
- class `P2PLandedCostVoucher(Base, TimestampMixin)`: 
- class `P2PLandedCostAllocation(Base, TimestampMixin)`: 

### `app/modules/p2p/models/order_project_mixin.py`

Read-only display of a line's PM project unit (PR / PO / GRN lines).

- class `OrderProjectLineMixin()`: 
  - `order_project_number(self)`
  - `order_project_element_no(self)`
  - `order_project_element_label(self)`
  - `order_project_display(self)`

### `app/modules/p2p/models/p2p_request.py`

- `default_buyer_id(db)`: Always None. The "Default buyer" setting was removed on 2026-11-14: a
- `resolve_auto_buyer_id(db, category_code: str \| None=None)`: Always None (no Default buyer since 2026-11-14). The buyer of each line
- `resolve_line_buyer_id(db, item_type: str \| None, category: str \| None=None, item_id: int \| None=None)`: The buyer a requisition line goes to: the active buyer of the item's
- class `P2PRequest(Base, TimestampMixin)`: A standalone P2P request raised by any department, tracked and
  - `pending_quantity(self)`
  - `assigned_approver_ids(self)`
  - `pending_approval_roles(self)`
  - `pending_po_approval_roles(self)`

### `app/modules/p2p/models/p2p_request_approval.py`

- class `P2PRequestApproval(Base, TimestampMixin)`: One assigned PR approver slot under the manager-role approval matrix

### `app/modules/p2p/models/p2p_request_attachment.py`

- class `P2PRequestAttachment(Base, TimestampMixin)`: A file uploaded against a P2PRequest, stored in SharePoint (only the

### `app/modules/p2p/models/p2p_request_item.py`

- class `P2PRequestItem(Base, TimestampMixin, OrderProjectLineMixin)`: One item/part line within a P2PRequest — a requester can add multiple.
  - `item_code(self)`

### `app/modules/p2p/models/p2p_request_notify_user.py`

- class `P2PRequestNotifyUser(Base, TimestampMixin)`: A person the requester asked to be told about the requisition (owner,

### `app/modules/p2p/models/p2p_request_po_approver.py`

- class `P2PRequestPOApprover(Base, TimestampMixin)`: A person the requester picked on the New PR form to approve this PR's

### `app/modules/p2p/models/po_amendment.py`

- class `P2PPOAmendment(Base, TimestampMixin)`: ME22N change of a released PO: quantity / price / delivery date edits,

### `app/modules/p2p/models/purchase_order.py`

- `po_item_category_for_type(item_type: str \| None)`: Item Master item type -> PO item category. Only the 'service' and
- class `P2PPurchaseOrder(Base, TimestampMixin)`: A formal Purchase Order, optionally raised against a P2PRequest
- class `P2PPurchaseOrderItem(Base, TimestampMixin, OrderProjectLineMixin)`: 
  - `category(self)`
  - `item_code(self)`

### `app/modules/p2p/models/rfq.py`

- class `RFQ(Base, TimestampMixin)`: A Request-for-Quotation raised against an approved P2PRequest. Carries

### `app/modules/p2p/models/rfq_attachment.py`

- class `RFQAttachment(Base, TimestampMixin)`: A vendor quotation file uploaded against an RFQ, tagged with which

### `app/modules/p2p/models/rfq_handoff.py`

- class `RFQVendorHandoff(Base, TimestampMixin)`: One awarded vendor of an RFQ handed to Accounts ("Send to Accounts"): the PO desk's work item.
- class `RFQSharedDocument(Base, TimestampMixin)`: A vendor-master file (GST certificate, cancelled cheque, ...) the buyer shared with the PO

### `app/modules/p2p/models/rfq_invite.py`

- class `RFQVendorInvite(Base, TimestampMixin)`: A vendor invited to quote on an RFQ by email (2026-10-22). The buyer

### `app/modules/p2p/models/rfq_item.py`

- class `RFQItem(Base, TimestampMixin)`: One purchase-requisition line an RFQ asks quotes for (2026-10-31, multi-buyer split).
  - `is_active(self)`

### `app/modules/p2p/models/rfq_notify_user.py`

- class `RFQNotifyUser(Base, TimestampMixin)`: A person the buyer copied on the RFQ ("CC"). They get one notification when the RFQ is

### `app/modules/p2p/models/rfq_reopen_request.py`

- class `RFQReopenRequest(Base, TimestampMixin)`: A request to take a vendor back from Accounts after Send to Accounts (or after its PO was

### `app/modules/p2p/models/service_entry.py`

- class `P2PServiceEntry(Base, TimestampMixin)`: Service entry sheet (SAP ML81N) — how a service PO line (job work

### `app/modules/p2p/models/source_list.py`

- class `P2PSourceListEntry(Base, TimestampMixin)`: ME01 source list: the vendors approved to supply an Item Master item,

### `app/modules/p2p/models/vendor_quotation.py`

- class `VendorQuotation(Base, TimestampMixin)`: A single vendor's structured quotation recorded against an RFQ —
- class `VendorQuotationItem(Base, TimestampMixin)`: ME47 quotation line: one vendor's price for one PR line. The ME49

### `app/modules/p2p/models/vendor_return.py`

- class `P2PVendorReturn(Base, TimestampMixin)`: Return to Vendor (RTV) — goods sent back against a GRN. Posted when
- class `P2PVendorReturnItem(Base, TimestampMixin)`: 

### `app/modules/p2p/notify.py`

Procurement role events (core/events/p2p.py) — the notify_event calls,

- `pr_opener(db: Session, pr: P2PRequest)`: can_open: the user's Procurement data scope covers the requisition
- `po_opener(db: Session, po: P2PPurchaseOrder)`: 
- `pr_submitted(db: Session, background_tasks, pr: P2PRequest, actor: User, req)`: 
- `pr_decided(db: Session, background_tasks, pr: P2PRequest, actor: User, outcome: str, comment: str \| None=Non…`: 
- `pr_to_procurement(db: Session, background_tasks, pr: P2PRequest, actor: User \| None, lines: list)`: 
- `buyer_assigned(db: Session, background_tasks, pr: P2PRequest, actor: User)`: 
- `rfq_evaluation_waiting(db: Session, background_tasks, rfq, pr: P2PRequest, actor: User, stage: str)`: 
- `vendor_quote_received(db: Session, background_tasks, rfq, pr: P2PRequest, actor: User, vendor_name: str)`: 
- `po_submitted(db: Session, background_tasks, pr: P2PRequest, po: P2PPurchaseOrder, actor: User, req)`: 
- `po_decided(db: Session, background_tasks, pr: P2PRequest, po: P2PPurchaseOrder, actor: User, outcome: str, co…`: 
- `po_amendment_submitted(db: Session, background_tasks, po: P2PPurchaseOrder, am, actor: User, req)`: 
- `service_entry_waiting(db: Session, background_tasks, po: P2PPurchaseOrder, entry, actor: User)`: 
- `po_delivery_overdue(db: Session, po: P2PPurchaseOrder, days_overdue: int, buyer_id: int \| None)`: From the daily job (no background tasks → bell / Teams only). Sent
- _4 private name(s) not listed_

### `app/modules/p2p/order_project_links.py`

Purchase ↔ Project and its Units (2026-10-17; Order Project merged into Project Management 2026-10-27).

- `link_pr_lines(db: Session, pr: P2PRequest, rows: list[tuple], *, draft: bool)`: Set / check the project unit of each PR line.
- `check_saved_pr(db: Session, pr: P2PRequest)`: Re-run the rule on a saved requisition's own lines before a draft /
- `purchase_cells(db: Session, project: PmProject, elements: list[PmProjectElement])`: Per element: open PR lines (not yet on a live PO), open PO lines, fully
- `project_purchase_cell(db: Session, project: PmProject)`: Purchase cell of a project WITHOUT units: the PR / PO / GRN lines tied to the project itself.
- _6 private name(s) not listed_

### `app/modules/p2p/po_amendments.py`

ME22N purchase order amendment with re-release.

- `line_snapshot(i: P2PPurchaseOrderItem)`: 
- `po_snapshot(po: P2PPurchaseOrder)`: 
- `floors(db: Session, po: P2PPurchaseOrder)`: (received per line, invoiced per line, lines with any service entry).
- `build_changes(db: Session, po: P2PPurchaseOrder, pr: P2PRequest \| None, payload)`: Change list + the PO as it would be after the amendment (snapshot).
- `apply_amendment(db: Session, am: P2PPOAmendment, actor: User)`: 
- `seed_workflow(db: Session)`: First use: copy the PO workflow's stages so an amendment re-releases
- `ensure_matches_po_workflow(db: Session)`: Refuse an amendment while the PO workflow is ON and the amendment workflow is OFF: the engine
- `submit(db: Session, po: P2PPurchaseOrder, pr: P2PRequest \| None, payload, user: User)`: 
- _7 private name(s) not listed_

### `app/modules/p2p/po_desk.py`

Accounts makes the PO - Procurement > Purchase Orders (owner, 2026-11-26; merged into Purchase Orders 2026-11-27).

- `queue(db: Session, *, state: str \| None, search: str \| None, vendor_id: int \| None, buyer_id: int \| None,…`: {rows, total, counts}. Live hand-offs of every RFQ the viewer may read (`pr_scope` = the viewer's r…
- `get_handoff_or_404(db: Session, handoff_id: int)`: 
- `po_out(db: Session, po: P2PPurchaseOrder, pr: P2PRequest \| None=None)`: A PO for the Accounts entry: the PO response plus, per line, the quantity received so far and the a…
- `detail(db: Session, h: RFQVendorHandoff)`: The whole Accounts entry in one answer: RFQ terms, requisition, vendor, awarded lines, shared files…
- `ensure_can_upload(db: Session, handoff_id: int, rfq: RFQ, user: User)`: 409 with the reason when this Accounts entry can't take a PO now: taken back, or a request to take …
- `mark_papers_checked(db: Session, handoff_id: int, user: User, note: str \| None)`: KYC of a NEW vendor: an Accounts user (not the person who chose the vendor) confirms they checked i…
- `ensure_no_reopen_pending(db: Session, po: P2PPurchaseOrder)`: 409 while a request to take the PO's vendor back is waiting (move / close wait for its decision).
- `tell_buyer_po_uploaded(db: Session, rfq: RFQ, pr: P2PRequest, po: P2PPurchaseOrder, user: User)`: Owner, 2026-12-02: when Accounts uploads the Tally PO it WAITS for the buyer - the buyer is asked t…
- `tell_buyer_po_reuploaded(db: Session, rfq: RFQ, pr: P2PRequest, po: P2PPurchaseOrder, user: User)`: Accounts uploaded the corrected Tally PO after a PO-mistake return: the buyer is asked again for th…
- `move_to_grn(db: Session, po_id: int, user: User, note: str \| None)`: Send an APPROVED PO Accounts uploaded to the store (the store can receive goods only after this). F…
- `close_po(db: Session, po_id: int, user: User, reason: str)`: Close (short-close) a released PO: the balance (ordered - accepted received) is written off on its …
- _5 private name(s) not listed_

### `app/modules/p2p/po_ref.py`

How a purchase order is named to people (owner, 2026-12-07: "Tally number everywhere").

- `tally_no(po: Any)`: The Tally PO number, or None before Accounts uploaded it. Accepts a PO or None.
- `po_display(po: Any)`: The one number to show where only one fits (Tally first, else the portal number).
- `po_label(po: Any)`: Text for emails, notifications, audit lines and messages: 'Tally PO 1234 (PO-2026-0015)',
- `po_phrase(po: Any)`: 'PO 1234 (PO-2026-0015)' / 'PO PO-2026-0015' -> for sentences: 'PO {x} was approved'.
- `label_from(po_number: str \| None, tally_po_number: str \| None)`: po_label() from two plain values (rows read with a column query).
- `file_safe(po: Any)`: Base for an attachment / file name: the Tally number when there is one, else the portal number.

### `app/modules/p2p/po_signature.py`

Company stamp + the approving Director's signature on the approved PO (owner, 2026-12-01 / 2026-12-02).

- `setting_specs()`: 
- `approving_partner(db: Session, po: P2PPurchaseOrder)`: (User, decided_at) of the Director who gave the final approval of this PO, or None. Only for a fina…
- `signature_status(db: Session, po: P2PPurchaseOrder)`: What the PO page says about the stamp and signature: {"signed_by": name\|None, "note": str\|None}.
- `terms_signoff_spot()`: Where the sign-off block goes on the terms pages: {"x_mm", "y_mm", "width_mm", "max_height_mm"} fro…
- `tally_changed_problem(po: P2PPurchaseOrder)`: 
- `plan(db: Session, po: P2PPurchaseOrder, pdf: bytes, *, terms_pages: bool=False)`: (draw, problem) for a PDF of an approved PO. draw = {"png", "caption", "x_mm", "y_mm", "width_mm", …
- `apply(pdf: bytes, draw: dict)`: Draw the block on EVERY page (pure; no database).
- `sign_checked(db: Session, po: P2PPurchaseOrder, pdf: bytes, *, terms_pages: bool=False)`: (pdf, problem): the PDF with the block drawn on every page, and what stopped a complete sign-off (s…
- `async sign_checked_async(db: Session, po: P2PPurchaseOrder, pdf: bytes, *, terms_pages: bool=False)`: sign_checked with the PDF work in a worker thread (the event loop serves every request): the databa…
- `sign(db: Session, po: P2PPurchaseOrder, pdf: bytes)`: The Tally PO PDF with the stamp + signature block on EVERY page, at the position of Procurement > S…
- `sign_terms(db: Session, po: P2PPurchaseOrder, pdf: bytes)`: The terms pages PDF with the same block on EVERY page, at the portal's fixed sign-off spot.
- _2 private name(s) not listed_

### `app/modules/p2p/po_split.py`

ME21N: one approved requisition, several purchase orders.

- `is_procurement_open(pr: P2PRequest)`: True while the requisition is at procurement stage: approved onward, not
- `effective_buyer_id(item: P2PRequestItem, pr: P2PRequest)`: Who buys this line: its own buyer (set per item type / by the purchase head),
- `can_work_all_lines(user)`: Admin, or the explicit Purchase-head grant p2p > purchase_requisitions >
- `is_purchaser(user)`: A buyer: holds the Purchase Desk AND Create on Procurement > R.F.Q. (the ticks decide, never
- `can_see_all_lines(user)`: Who SEES every buyer's lines, RFQs (quotes, comparison, files) and POs' vendors like the
- `can_claim_line(user)`: A line with no buyer is taken by the buyer who decides it is theirs, by putting it on their
- `lock_pr(db: Session, pr_id: int)`: The requisition row, locked FOR UPDATE NOWAIT and re-read from the database
- `live_pos(db: Session, pr_id: int)`: 
- `po_approval_status(db: Session, po: P2PPurchaseOrder)`: Status of the PO's latest engine approval request, or None.
- `po_is_released(db: Session, po: P2PPurchaseOrder)`: True once the PO itself has its final approval (ME28 release). A PO
- `buy_qty_by_pr_item(pr: P2PRequest)`: What is to be bought per PR line: quantity minus what was issued from stock
- `ordered_qty_by_pr_item(db: Session, pr_id: int, exclude_po_id: int \| None=None)`: 
- `has_legacy_whole_pr_po(db: Session, pr_id: int)`: A live PO whose lines don't name their PR line (raised before
- `open_qty_by_pr_item(db: Session, pr: P2PRequest, exclude_po_id: int \| None=None)`: Quantity per PR line not yet on any live PO.
- `ensure_qty_fits(db: Session, pr: P2PRequest, wanted: dict[int, float], exclude_po_id: int \| None=None)`: 422/409 with the reason when `wanted` (pr_item_id -> qty) would order
- `needs_rollup(db: Session, pr: P2PRequest)`: 
- `rollup_pr_status(db: Session, pr: P2PRequest, actor_id: int \| None=None, *, force: bool=False)`: Re-derive the approved requisition's header status (and PO value /
- _3 private name(s) not listed_

### `app/modules/p2p/po_terms.py`

PO terms pages (owner, 2026-12-01): the two pages of the company's standard PO (PO STD. 1) - page 2 the commercial

- `po_buyer_id(db: Session, po: P2PPurchaseOrder)`: The PO's buyer. A PO Accounts uploaded (store_release_required): the RFQ's buyer, else whoever sent…
- `may_work(user: User, po: P2PPurchaseOrder, buyer_id: int \| None)`: Who may OPEN the terms pages, download the PO with its terms and send it to the vendor: the PO's bu…
- `may_edit_terms(user: User, po: P2PPurchaseOrder, buyer_id: int \| None)`: Who may CHANGE the terms and send the PO for approval: the PO's buyer, the Purchase head (All buyer…
- `is_approved(stage: str)`: Send to vendor opens only for a PO with its final approval (an Accounts PO still to be moved to the…
- `has_document(po: P2PPurchaseOrder)`: 
- `terms_editable(po: P2PPurchaseOrder)`: The state half of 'may the terms change now': only while the PO is a draft the buyer works - an Acc…
- `locked_reason(po: P2PPurchaseOrder, stage: str)`: Why the terms can't change now (plain words, with what to do), or None while the state allows it.
- `can_send_for_approval(user: User)`: Sending a PO for approval (the buyer's 'Add terms pages' > Save): Edit on Procurement > R.F.Q (the …
- `is_po_approver(db: Session, user: User, po: P2PPurchaseOrder)`: True when the user is, or was, an approver (or the one who decided a step) of any approval request …
- `sha256_hex(data: bytes)`: 
- `freeze_terms(db: Session, po: P2PPurchaseOrder, user: User, tally_sha256: str \| None=None, extra: dict \| No…`: The moment a PO is submitted for approval: every field and section as shown is frozen into the PO, …
- `tally_matches(po: P2PPurchaseOrder, tally_bytes: bytes)`: False only when a SHA-256 was frozen at submission and the Tally file now is another one. A PO subm…
- `purchase_head_users(db: Session)`: The Purchase heads: active people holding All buyers' lines (edit) - told when a PO waits for terms…
- `terms_for(db: Session, po: P2PPurchaseOrder)`: {"fields": {key: text}, "sections": {key: text}, "saved": bool, "updated_by": str\|None, "updated_a…
- `clean_payload(fields: dict \| None, sections: dict \| None)`: 
- `build_docx(po: P2PPurchaseOrder, terms: dict, tally_pages: int=1, terms_pages: int=2)`: The two terms pages in the company's own PO format (owner, 2026-12-02): plain A4 with NO letterhead…
- `async terms_pdf(db: Session, po: P2PPurchaseOrder, user: User, tally_pages: int \| None=None)`: The terms pages as PDF (SharePoint renders the Word file). The Word file is kept on the PO and over…
- `async final_pdf(db: Session, po: P2PPurchaseOrder, user: User, with_terms: bool=True, tally_bytes: bytes \| N…`: The ONE builder of the PO file that is opened, downloaded and mailed: the uploaded Tally PO and, be…
- `async merged_pdf(db: Session, po: P2PPurchaseOrder, user: User, strict: bool=False)`: The uploaded Tally PO followed by the two terms pages (final_pdf); 422 when the upload isn't a PDF.
- `vendor_emails(db: Session, po: P2PPurchaseOrder)`: Every email of the vendor's contact people (main contact first) and the main contact's name.
- `vendor_contact_list(db: Session, po: P2PPurchaseOrder)`: [{name, email}] - every email of every contact person on the vendor (Procurement > Vendors), for th…
- `draft_mail(db: Session, po: P2PPurchaseOrder, sender: User)`: 
- `po_line_file_rows(db: Session, po: P2PPurchaseOrder)`: The requisition line files of the lines on this PO.
- `async send_mail(sender: User, to: list[str], cc: list[str], subject: str, body: str, filename: str, pdf: byte…`: extra_files: [{name, content_type, content_bytes}] sent after the PO PDF (the line files).
- `now_iso()`: 
- _5 private name(s) not listed_

### `app/modules/p2p/po_tracking.py`

Purchase Order tracking: the lifecycle stage of every PO, in batches.

- `stage_of(po_status: str, released: bool, pr_status: str \| None, *, store_pending: bool=False, closed: bool=F…`: The tracking stage from the PO's status, whether it is released and its
- class `PoInfo()`: 
- `load_infos(db: Session, pos: list[P2PPurchaseOrder])`: PoInfo for every PO — approval requests, requisitions and short-close flags loaded in batches.
- `stages_for(db: Session, pos: list[P2PPurchaseOrder])`: 
- `bill_status_of(stage: str, p: dict \| None)`: Where Accounts stands on billing a PO, in quantities only (never amounts). `p` is the PO's `_progre…
- `tracking(db: Session, query, *, stage: str \| None=None, search: str \| None=None, vendor_id: int \| None=Non…`: The PO tracking list ("All POs"). `query` is a P2PPurchaseOrder query already limited to the viewer…
- `filter_options(db: Session, query, pr_scope: Any=_SKIP)`: Vendors and buyers that appear on the viewer's POs (and, with `pr_scope`, on the vendors sent to Ac…
- `reminder_pos(db: Session, today: date \| None=None)`: POs the daily reminder may chase, with days overdue: released, delivery date passed, goods still
- _13 private name(s) not listed_

### `app/modules/p2p/pr_export.py`

Purchase Requisitions Excel export with everything about each requisition (owner, 2026-12-01).

- `build_requisitions_xlsx(db: Session, prs: list[P2PRequest], show_prices: bool)`: 
- _3 private name(s) not listed_

### `app/modules/p2p/pr_notify_people.py`

The requisition's Notify list (owner, 2026-11-23): people of other

- `sync_notify_users(db: Session, pr: P2PRequest, user_ids: list[int] \| None, actor: User)`: Make the requisition's Notify list exactly `user_ids` (None = leave it as
- `send_pending(db: Session, pr: P2PRequest, actor: User)`: Tell everyone on the list who hasn't been told yet. Only for a

### `app/modules/p2p/pre_po.py`

Before-PO receipts (goods that arrive before their purchase order) and the

- `generate_receipt_number(db: Session)`: BPO-[YEAR]-[NUMBER], sequence scoped per year.
- `po_line_min_quantity(item: P2PPurchaseOrderItem, db: Session \| None=None, lock: bool=False)`: The least a PO line may be ordered for: what its requisition line still
- `po_line_floor_reason(item: P2PPurchaseOrderItem, db: Session, floor: float)`: Why `floor` is the least a draft PO line may be ordered for, in words for the buyer: the
- `close_receipt_if_po_received(db: Session, po: P2PPurchaseOrder)`: D7: when the PO behind a Before-PO receipt is fully received (its
- `post_receipt_stock(db: Session, receipt: StorePrePoReceipt, user)`: Puts every line of a just-created receipt into stock at the receipt's store, in
- `posted_unit_cost(db: Session, receipt: StorePrePoReceipt, line)`: The rate the receipt's stock of this line went in at (ledger row), or None when it went in unvalued
- `reverse_receipt_stock(db: Session, receipt: StorePrePoReceipt, user, reason: str)`: Cancelling a receipt that put goods into stock takes them back out. Free line: the quantity leaves
- `receipt_for_po(db: Session, po: P2PPurchaseOrder, lock: bool=False)`: The receipt that already put its goods into stock and whose PO this is (open or closed).
- `line_settleable_qty(db: Session, line)`: How much of a receipt line a GRN can still settle: what went into stock less what earlier GRNs
- `settleable_by_item(db: Session, receipt: StorePrePoReceipt \| None)`: {store_item_id: (receipt line, quantity a GRN can still settle)} for a stock-posting receipt.
- `grn_settlement_plan(db: Session, receipt: StorePrePoReceipt \| None, wants: list[tuple[object, int \| None, f…`: For GRN lines [(key, store_item_id, received quantity)] in order, how much of each is settled by the
- `unsettled_for_receipt(db: Session, po: P2PPurchaseOrder, receipt: StorePrePoReceipt \| None)`: (receipt number, {po_item.id: quantity a GRN would settle}) for the GRN form; line order, capped at
- `unsettled_by_po_line(db: Session, po: P2PPurchaseOrder)`: 
- `receipts_for_pos(db: Session, po_ids: list[int])`: {po id: its stock-posting receipt} in one query, with the receipt lines and their Quality lots load…
- `receipt_to_response(db: Session, receipt: StorePrePoReceipt)`: PrePoReceiptResponse with the display names filled in.
- `qty_raised_lines(db: Session, po: P2PPurchaseOrder)`: Number of PO lines ordered above what their requisition line asks for
- `reopen_receipt_for_cancelled_po(db: Session, po: P2PPurchaseOrder, actor)`: A PO made from a Before-PO receipt was cancelled or rejected: the goods
- `notify_receipt_recorded(db: Session, receipt: StorePrePoReceipt, actor)`: Bell notice to Procurement that goods arrived before their PO (event
- `ensure_attachable(receipt: StorePrePoReceipt)`: 
- `async save_attachment(db: Session, receipt: StorePrePoReceipt, user, file, doc_type: str)`: Uploads one file to SharePoint (size / type checks, filename sanitising
- `async attachment_content_response(receipt: StorePrePoReceipt, attachment_id: int)`: 
- _1 private name(s) not listed_

### `app/modules/p2p/pricing.py`

The Procurement "Prices & rates" switch (core/features/p2p.py): blanks

- `sees_prices(user, tab: str)`: True if `user` may see the prices of Procurement › `tab`. A user who
- `sees_prices_strict(user, tab: str)`: Fail-closed twin of sees_prices(): True only when `user` holds View on
- `strip_prices(obj, fields: frozenset[str]=PRICE_FIELDS)`: Blank every `fields` (default PRICE_FIELDS) value in `obj` (a pydantic
- `mask_for(user, tab: str, obj, extra_fields: frozenset[str]=frozenset())`: `obj` with prices blanked when `user` may not see Procurement › `tab`'s
- _1 private name(s) not listed_

### `app/modules/p2p/purpose.py`

Purpose of a purchase requisition (2026-10-23).

- `default_rules(purpose: str)`: The code default rules of one purpose, in the shape the settings store.
- `validate_rules(purpose: str, raw: dict)`: Check an admin's rules for `purpose` and return them cleaned. Raises
- `load_overrides(db)`: The saved override rows, {purpose: rules}. None db = none.
- `derive(code: str, rules: dict)`: Add what the form uses: the pre-filled `category` / `requirement_type`,
- `resolve_purpose_rules(db=None)`: Rules of every purpose: code defaults merged with the saved overrides
- `item_type_problem(purpose: str \| None, line_label: str, item_code: str, item_name: str, item_type: str \| No…`: Why this Item Master item can't be bought for the purpose (None when it
- `category_problem(purpose: str \| None, category_code: str \| None, db=None)`: Why `category_code` doesn't fit the purpose (None when it does).
- `requirement_type_problem(purpose: str \| None, requirement_type: str \| None, db=None)`: Why the requirement type doesn't fit the purpose (None when it does, or
- `line_project_mode(db, purpose: str \| None)`: inherit / inhouse for the purpose (None for a legacy requisition).
- `apply_line_project_mode(db, purpose: str \| None, items)`: Make the lines say what the purpose's mode dictates: inhouse = every line
- `project_type_for(purpose: str \| None)`: The older existing/new project type, still filled on every requisition:
- `header_problems(purpose: str \| None, account_assignment: str \| None, project_label: str \| None, db=None)`: What is missing / wrong on a submitted requisition's header, worded as
- `check_cost_center(db, cost_center_id: int \| None)`: 400 unless the cost centre exists and is active.
- _4 private name(s) not listed_

### `app/modules/p2p/quotation_compare.py`

ME49 price comparison over the ME47 line-level quotations of one RFQ.

- `quote_ineligible_reason(vq: VendorQuotation, rfq: RFQ, today: date \| None=None)`: 
- `awarded_qty_of(qi)`: Quantity awarded on a quote line. An award from before split awards (is_awarded, no
- `rfq_line_ids(rfq: RFQ)`: The requisition lines this RFQ currently asks quotes for (not withdrawn).
- `comparison(db: Session, rfq: RFQ, pr: P2PRequest)`: 
- `line_l1(db: Session, rfq: RFQ, pr: P2PRequest, pr_item_id: int)`: vendor_quotation_item_id of the L1 quote for one PR line.
- _1 private name(s) not listed_

### `app/modules/p2p/reports/purchase_order.py`

Purchase Order — the managed Word document of record `p2p_purchase_order`

- `declaration_points(terms: str \| None)`: The PO's terms box as numbered Declaration points: one point per line (or per
- `po_context(db: Session, po: P2PPurchaseOrder)`: Everything the PO document prints, resolved from the PO, its requisition,
- `build_po_docx(ctx: dict[str, Any])`: 
- `po_document_target(db: Session, po_id: int, user: User, modify: bool)`: 
- _10 private name(s) not listed_

### `app/modules/p2p/reports/purchase_tracking.py`

Purchase tracking Excel (Procurement > M.I.S Report): where every requisition line stands, from the

- `resolve_window(date_from: date \| None, date_to: date \| None, today: date \| None=None)`: The requested PR date window (default: the last 90 days), or 422 with the reason.
- `validate_filters(pr_status: str \| None, line_state: str \| None)`: 
- `build_workbook(db: Session, user: User, *, date_from: date \| None=None, date_to: date \| None=None, pr_statu…`: (xlsx bytes, file name) of the purchase tracking Excel for `user`, or HTTPException 422 with the re…
- _17 private name(s) not listed_

### `app/modules/p2p/rfq_handoff.py`

Send to Accounts (owner, 2026-11-26): once the buyer has quotes and awards, each awarded vendor is HANDED OFF to

- `po_desk_users(db: Session)`: The people the Accounts work goes to: active users whose role (or own extras) has the tick Organiza…
- `po_desk_user_ids(db: Session)`: 
- `no_desk_users_error()`: 
- `user_label(db: Session, user_id: int \| None)`: 
- `live_po_qty_by_quote_line(db: Session, quote_item_ids: list[int])`: vendor_quotation_item_id -> quantity on live (not cancelled) POs.
- `plant_address(db: Session, branch_id: int \| None, location=None)`: A plant's delivery address: the ship-to store's own address, else the plant's primary address (Orga…
- `ship_to_address(db: Session, label: str \| None, cache: dict \| None=None)`: The delivery address of a line's ship-to plant (owner, 2026-12-03), for Accounts to put on the Tall…
- `awarded_lines(db: Session, rfq: RFQ, vq: VendorQuotation)`: The awarded lines of one vendor's quote on this RFQ's active lines, with what is already on live PO…
- `is_new_vendor(db: Session, vendor_id: int \| None)`: True when no PO of this vendor ever reached approval (a draft or cancelled PO does not count) - Acc…
- `short_mail_error(err: str \| None)`: A mail error for the screen: the status code and a short readable message, never a raw response bod…
- `required_doc_types(vendor: Vendor \| None, new: bool)`: What a NEW vendor's hand-off must carry: gst_certificate (unless the vendor is unregistered / overs…
- `live_handoff(db: Session, rfq_id: int, vendor_quotation_id: int)`: 
- `live_handoff_error(db: Session, h: RFQVendorHandoff, what: str)`: 409 for an action on a vendor that is already with Accounts, pointing at the way back.
- `ensure_no_live_handoff(db: Session, rfq_id: int, vendor_quotation_ids, what: str)`: 409 when any of these quotes is already with Accounts (the award / quote may not move under Account…
- `pending_reopen(db: Session, rfq_id: int)`: 
- `reopen_pending_error(db: Session, req: RFQReopenRequest, vendor_name: str \| None=None)`: 
- `po_state(po: P2PPurchaseOrder, released: bool)`: reupload \| draft \| buyer_terms \| in_approval \| approved (released but Accounts has not moved it…
- `live_pos_of(db: Session, rfq_ids: list[int])`: (rfq id, vendor quotation id) -> the live POs made for that vendor on that RFQ, oldest first.
- `state_of(h: RFQVendorHandoff, pos: list[P2PPurchaseOrder], released: dict[int, bool])`: The hand-off's sub-state: withdrawn once taken back, else the EARLIEST state among its live POs
- `states_for(db: Session, handoffs: list[RFQVendorHandoff])`: handoff id -> (state, its live POs), in a fixed number of queries for any number of hand-offs.
- `handoff_views(db: Session, rfqs: list[RFQ])`: rfq id -> {"handoffs": [...], "reopen_request": {...} \| None} for the RFQ responses, batch-loaded.
- `recompute(db: Session, rfq: RFQ)`: The single writer of rfqs.stage - only when the RFQ already has one (NULL = an older RFQ, or Before…
- `stage_label(stage: str \| None)`: 
- `audit(db: Session, rfq: RFQ, action: str, user: User, summary: str, *, pr_action: str \| None=None)`: The same line on the RFQ's and the requisition's history (pr_action = a different word on the requi…
- `preview(db: Session, rfq: RFQ)`: What 'Send to Accounts' would send: the Accounts users, and for each awarded vendor its lines, its …
- `create_handoffs(db: Session, rfq: RFQ, pr: P2PRequest, requested: list[dict], note: str \| None, user: User)`: Validate every requested vendor and create its hand-off + file snapshot (all or nothing). `requeste…
- `tell_desk(db: Session, rfq: RFQ, pr: P2PRequest, handoffs: list[RFQVendorHandoff], user: User)`: Bell + Teams (type p2p_po_desk_new, channels from Role > Notifications) to every Accounts user. Nev…
- `desk_link(handoff: RFQVendorHandoff)`: 
- `build_desk_email(rfq: RFQ, pr: P2PRequest, h: RFQVendorHandoff, vq: VendorQuotation \| None, lines: list[dict…`: (subject, html) - every piece of user text is escaped. `attached` = names of the files on this mail…
- `async send_desk_mail(db: Session, rfq: RFQ, pr: P2PRequest, h: RFQVendorHandoff, sender: User)`: Mail the hand-off to every Accounts user from the sender's own mailbox (replies go to the sender), …
- `mail_message(status: str \| None, error: str \| None)`: The sentence the Send to Accounts answer shows about the mail.
- _5 private name(s) not listed_

### `app/modules/p2p/rfq_mail.py`

The RFQ email a vendor receives (2026-10-22): what we need, how much, by

- `default_subject(quote_due_date)`: The standard subject without the RFQ number (added when the mail goes out).
- `default_intro(quote_due_date)`: 
- `mail_subject(rfq, reminder: bool)`: The purchaser's subject (RFQ form) or the standard one; the RFQ number is always in it so replies c…
- `build_rfq_email(rfq: RFQ, pr: P2PRequest, buyer: User \| None, contact_name: str \| None, reminder: bool, ven…`: 
- `line_attachment_rows(db: Session, pr_id: int, pr_item_ids)`: The requisition files of these lines (drawings, specs), oldest first.
- `async line_files(db: Session, rfq: RFQ, pr: P2PRequest)`: The files on the lines this RFQ asks quotes for (owner, 2026-12-03), read once for every vendor's m…
- `async read_files(rows: list, budget: int=MAX_ATTACH_BYTES)`: Download these requisition files for a mail. Returns (attachments for _send_graph_mail, names left …
- `cc_people(db: Session, rfq: RFQ)`: The people picked under CC on the RFQ (rfq_notify_users): put in CC of every vendor's mail (owner, …
- `async send_invite(db: Session, rfq: RFQ, pr: P2PRequest, invite: RFQVendorInvite, buyer: User \| None, contac…`: Emails one vendor, with the line files attached and the RFQ's CC people in CC. Returns (ok, the rea…
- `quote_due_default(db: Session)`: 
- _3 private name(s) not listed_

### `app/modules/p2p/rfq_notify_people.py`

The RFQ's "CC" list (owner, 2026-11-26): people the buyer wants told that an RFQ went out to vendors -

- `sync_notify_users(db: Session, rfq: RFQ, user_ids: list[int] \| None, actor: User)`: Make the RFQ's CC list exactly `user_ids` (None = leave it as it is - an older client that does not
- `names_of(db: Session, rfqs: list[RFQ])`: user id -> name of everyone copied on any of these RFQs, in one query (a list page).
- `people_out(db: Session, rfq: RFQ, names: dict[int, str] \| None=None)`: [{user_id, name, notified_at}] for the response. `names` = names_of(...) of the page (no query per …
- `send_pending(db: Session, rfq: RFQ, actor: User)`: Tell everyone on the list who has not been told yet. Only for an RFQ that has left draft. Never rai…
- _1 private name(s) not listed_

### `app/modules/p2p/rfq_reopen.py`

Taking a vendor back from Accounts (owner, 2026-11-26): once a vendor is sent to Accounts (and maybe its PO is made), the buyer

- `reopen_blockers(db: Session, po: P2PPurchaseOrder)`: What is booked on this PO, in words ('GRN GRN-2026-0001', 'vendor bill INV-7'); empty = it can be c…
- `ensure_can_be_taken_back(db: Session, pos: list[P2PPurchaseOrder], *, at_approval: bool=False)`: 409 naming the first PO with goods, bills or other bookings on it.
- `covered_handoffs(db: Session, request_id: int)`: 
- `live_pos_of_handoffs(db: Session, handoffs: list[RFQVendorHandoff])`: 
- `can_ask(db: Session, rfq: RFQ, user: User)`: (may ask as the RFQ's owner, may ask as Accounts). Owner = its buyer / the Purchase head AND the fe…
- `request_reopen(db: Session, rfq: RFQ, user: User, vendor_quotation_ids: list[int], reason: str)`: Validate and submit a reopen request into the approval engine. The caller holds the requisition loc…
- `withdraw(db: Session, rfq: RFQ, request_id: int, user: User)`: The person who asked takes the pending request back (the engine request is cancelled, on_decided cl…
- `request_out(db: Session, row: RFQReopenRequest)`: 
- `admin_revert_awards(db: Session, rfq: RFQ, pr, user: User, vendor_quotation_ids: list[int] \| None, reason: s…`: Admin only, no approval: take the awards of these vendors (None = every awarded vendor) back at ANY…
- _5 private name(s) not listed_

### `app/modules/p2p/routes/account_assignment.py`

GET /p2p/account-assignment/options — open sales orders, cost centres,

- `async account_assignment_options(kind: str=Query(...), search: str \| None=Query(None), db: Session=Depends(g…`: 

### `app/modules/p2p/routes/buyer_responsibility.py`

Procurement > Settings > Buyer responsibility: which buyer owns which Item

- `read_buyer_responsibility(db: Session=Depends(get_db), user: User=Depends(_viewer))`: 
- `save_buyer_responsibility(body: dict=Body(...), db: Session=Depends(get_db), user: User=Depends(_editor))`: 
- _2 private name(s) not listed_

### `app/modules/p2p/routes/goods_receipts.py`

- `net_accepted(it: P2PGoodsReceiptItem)`: Accepted quantity still with us — accepted minus what went back to
- `async list_goods_receipts(purchase_order_id: int \| None=Query(None), p2p_request_id: int \| None=Query(None)…`: 
- `async list_pending_purchase_orders(db: Session=Depends(get_db), user: User=Depends(_grn_tab('view')))`: POs that still have quantity outstanding to receive — feeds the
- `async print_gate_inward_register(date_from: date=Query(...), date_to: date=Query(...), location_id: int \| No…`: F/STR/02 Gate Inward Register (owner's ISO format) as Excel: one row per
- `async get_goods_receipt(grn_id: int, db: Session=Depends(get_db), user: User=Depends(_grn_tab('view')))`: 
- `async attach_file_to_goods_receipt(grn_id: int, file: UploadFile=File(...), doc_type: str=Form('invoice'), db…`: Store adds the vendor's tax invoice / delivery challan (photo or PDF) that came with the goods —
- `async get_goods_receipt_attachment(grn_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=D…`: 
- `async preview_goods_receipt_attachment(grn_id: int, attachment_id: int, db: Session=Depends(get_db), user: Us…`: Short-lived Microsoft-viewer link for the in-portal viewer, after the same checks as /content.
- `async create_goods_receipt(payload: P2PGoodsReceiptCreate, db: Session=Depends(get_db), user: User=Depends(_g…`: 
- `async inspect_goods_receipt(grn_id: int, payload: P2PGoodsReceiptInspectPayload, db: Session=Depends(get_db),…`: Records the quality-inspection result per line (accepted/rejected
- `apply_quality_decision(db: Session, *, grn_item_id: int, accepted: float, rejected: float, user_id: int, reas…`: Hook called by Quality (services/lots.decide) when an incoming
- `async reverse_goods_receipt(grn_id: int, payload: P2PGoodsReceiptReversePayload, db: Session=Depends(get_db),…`: Cancels a wrongly entered GRN as a whole (SAP movement 102): the
- _20 private name(s) not listed_

### `app/modules/p2p/routes/info_records.py`

ME11/ME12/ME13 purchasing info records, ME01 source list, ME1P price

- `mask_for(user: User, _tab: str, obj)`: Blank rates unless the caller holds a Procurement prices switch. Fail closed: View on a
- `list_info_records(store_item_id: int \| None=None, vendor_id: int \| None=None, unlinked: bool=False, search:…`: 
- `create_info_record(payload: InfoRecordPayload, db: Session=Depends(get_db), user: User=Depends(_edit))`: 
- `update_info_record(record_id: int, payload: InfoRecordPayload, db: Session=Depends(get_db), user: User=Depend…`: 
- `link_info_record(record_id: int, payload: InfoRecordLinkPayload, db: Session=Depends(get_db), user: User=Depe…`: ME13 clean-up: a catalog line typed before lines were keyed to the
- `info_record_default_price(vendor_id: int, store_item_id: int, on: date \| None=None, db: Session=Depends(get_…`: 
- `item_price_history(store_item_id: int, vendor_id: int \| None=None, db: Session=Depends(get_db), _user: User=…`: 
- `vendors_for_item(store_item_id: int, db: Session=Depends(get_db), _user: User=Depends(_lookup))`: Who can supply an item: its info records (cheapest first), source
- `item_overview(store_item_id: int, db: Session=Depends(get_db), _user: User=Depends(_lookup))`: One lookup per item: every vendor who quoted or supplied it, with the
- `list_source_list(store_item_id: int \| None=None, vendor_id: int \| None=None, db: Session=Depends(get_db), _…`: 
- `add_source(payload: SourceListPayload, db: Session=Depends(get_db), user: User=Depends(_edit))`: 
- `update_source(entry_id: int, payload: SourceListPayload, db: Session=Depends(get_db), user: User=Depends(_edi…`: 
- `delete_source(entry_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _8 private name(s) not listed_

### `app/modules/p2p/routes/landed_cost.py`

PO delivery costs (planned conditions) and landed-cost vouchers.

- class `P2PPOChargePayload(BaseModel)`: 
- class `P2PLandedCostVoucherPayload(P2PPOChargePayload)`: 
- `async get_po_charges(po_id: int, db: Session=Depends(get_db), user: User=Depends(require_tab_access('p2p', 'p…`: 
- `async add_po_charge(po_id: int, payload: P2PPOChargePayload, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async update_po_charge(po_id: int, charge_id: int, payload: P2PPOChargePayload, db: Session=Depends(get_db), …`: 
- `async delete_po_charge(po_id: int, charge_id: int, db: Session=Depends(get_db), user: User=Depends(require_ta…`: 
- `async post_landed_cost_voucher(po_id: int, payload: P2PLandedCostVoucherPayload, db: Session=Depends(get_db),…`: 
- _4 private name(s) not listed_

### `app/modules/p2p/routes/mis.py`

MIS (Management Information System) reporting for P2P Requests — daily/

- `async get_mis_summary(period: str=Query('weekly'), date_param: date \| None=Query(None, alias='date', descrip…`: 
- `async export_mis_report(period: str=Query('weekly'), date_param: date \| None=Query(None, alias='date', descr…`: 
- `async export_purchase_tracking(date_from: date \| None=Query(None, description='First requisition date (defau…`: Purchase tracking Excel: one row per requisition line x PO (reports/purchase_tracking.py). Needs Vi…
- _15 private name(s) not listed_

### `app/modules/p2p/routes/mm_quotations.py`

ME47 line-level quotations, ME49 comparison / award, and the ME21N split

- `list_line_quotations(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'view')))`: 
- `add_line_quotation(rfq_id: int, payload: LineQuotationCreate, background_tasks: BackgroundTasks, db: Session=…`: 
- `replace_line_quotation(rfq_id: int, vq_id: int, payload: LineQuotationCreate, db: Session=Depends(get_db), us…`: 
- `quotation_comparison(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'view')))`: 
- `export_comparison(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'export')))`: 
- `award_lines(rfq_id: int, payload: QuotationAwardPayload, db: Session=Depends(get_db), user: User=Depends(_p2p…`: ME49 selection, per line, BY QUANTITY: the buyer says how much of each line goes to which vendor
- `split_proposal(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('purchase_orders', 'view…`: One proposed PO per vendor from the awarded quote lines (each at the quantity awarded and not yet on
- `update_po_draft_details(rfq_id: int, po_id: int, payload: PODraftDetailsPayload, db: Session=Depends(get_db),…`: 
- _8 private name(s) not listed_

### `app/modules/p2p/routes/my_lines.py`

My Lines: the buyer's worklist (2026-10-31, multi-buyer split).

- `my_lines(buyer_id: int \| None=Query(None, description="Another purchaser's id (0 = lines with no purchaser);…`: 
- _4 private name(s) not listed_

### `app/modules/p2p/routes/p2p_requests.py`

- `async get_meta(db: Session=Depends(get_db), user: User=Depends(_requester_or_purchase))`: 
- `async list_projects_for_picker(search: str \| None=None, include_delivered: bool=True, db: Session=Depends(ge…`: A lightweight project picker for the PR creation form — every
- `async create_p2p_request(payload: P2PRequestCreate, background_tasks: BackgroundTasks, db: Session=Depends(ge…`: 
- `async edit_p2p_request(pr_id: int, payload: P2PRequestEdit, background_tasks: BackgroundTasks, db: Session=De…`: Re-write a requisition's header and lines. Allowed until an RFQ is
- `async stock_availability(item_ids: str=Query(..., description='Comma-separated Item Master ids'), db: Session…`: Free stock of the PR form's items, per plant and store (owner,
- `async list_p2p_requests(queue: str \| None=Query(None, pattern='^(pr-approval\|pr-approved-by-me\|po-approval…`: 
- `async my_approver_flags(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Whether the viewer approves requisitions / POs at all — shows the
- `async get_p2p_request_by_po(po_id: int, db: Session=Depends(get_db), user: User=Depends(_requester_or_purchas…`: The requisition a purchase order belongs to — the approval engine links
- `async get_p2p_request(pr_id: int, db: Session=Depends(get_db), user: User=Depends(_requester_or_purchase))`: 
- `async get_p2p_request_audit(pr_id: int, db: Session=Depends(get_db), user: User=Depends(_requester_or_purchas…`: 
- `async get_p2p_request_audit_document(pr_id: int, log_id: int, db: Session=Depends(get_db), user: User=Depends…`: The Tally PO PDF exactly as uploaded at that point of the requisition's
- class `ProjectHeadPayload(BaseModel)`: 
- `async set_project_head(pr_id: int, payload: ProjectHeadPayload, db: Session=Depends(get_db), user: User=Depen…`: Add or change the Project Head after the requisition was raised (owner, 2026-12-01) — e.g. a
- `async update_p2p_request(pr_id: int, payload: P2PRequestUpdate, db: Session=Depends(get_db), user: User=Depen…`: 
- `async approve_p2p_request(pr_id: int, background_tasks: BackgroundTasks, payload: P2PRequestApprovePayload=P2…`: 
- `async approve_po(pr_id: int, background_tasks: BackgroundTasks, payload: P2PRequestApprovePayload=P2PRequestA…`: 
- `async reject_p2p_request(pr_id: int, payload: P2PRequestActionPayload, background_tasks: BackgroundTasks, db:…`: 
- `async cancel_p2p_request(pr_id: int, payload: P2PRequestActionPayload, db: Session=Depends(get_db), user: Use…`: 
- `async discard_draft(pr_id: int, db: Session=Depends(get_db), user: User=Depends(_requester_or_purchase))`: Throw away a draft. Only drafts — a requisition anyone else has seen
- `async assign_buyer(pr_id: int, payload: P2PRequestAssignBuyerPayload, background_tasks: BackgroundTasks, db: …`: 
- `async check_item_stock(pr_id: int, item_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_…`: Manual, per-item lookup a buyer runs on an approved PR to see whether
- `async issue_item_from_stock(pr_id: int, item_id: int, payload: P2PRequestIssueFromStockPayload, db: Session=D…`: 
- `async send_item_to_procurement(pr_id: int, item_id: int, background_tasks: BackgroundTasks, db: Session=Depen…`: 
- `async resubmit_p2p_request(pr_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: …`: Send a draft, or a returned requisition (sent back by an approver, or
- `async close_p2p_request(pr_id: int, payload: P2PRequestActionPayload \| None=None, db: Session=Depends(get_db…`: Closes a fully received PR, or short-closes a partially received one
- `async upload_attachments(pr_id: int, doc_type: str=Form('supporting'), item_id: int \| None=Form(None), files…`: 
- `async preview_p2p_attachment(pr_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=Depends(…`: Short-lived Microsoft-viewer link for the in-portal viewer (Word, Excel,
- `async get_p2p_attachment_content(pr_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=Depe…`: Raw bytes for in-app preview, fetched via the app-only Graph token —
- `async delete_attachment(pr_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=Depends(_requ…`: 
- _57 private name(s) not listed_

### `app/modules/p2p/routes/po_amendments.py`

ME22N PO amendments and version history.

- `get_amendment(amendment_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `amendment_context(po_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: What the Amend PO form needs: each line with what was received /
- `list_amendments(po_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `create_amendment(po_id: int, payload: POAmendmentCreate, db: Session=Depends(get_db), user: User=Depends(get_…`: 
- `withdraw_amendment(po_id: int, amendment_id: int, payload: POAmendmentWithdrawPayload, db: Session=Depends(ge…`: 
- `po_versions(po_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: Version history: v0 = the PO as first released, then the PO after each
- _2 private name(s) not listed_

### `app/modules/p2p/routes/po_desk.py`

Accounts makes the PO - Procurement > Purchase Orders (owner, 2026-11-26; merged into Purchase Orders 2026-11-27).

- `desk_queue(state: str \| None=None, search: str \| None=None, vendor_id: int \| None=None, buyer_id: int \| N…`: 
- `desk_handoff(handoff_id: int, db: Session=Depends(get_db), user: User=Depends(_desk('view')))`: 
- `async desk_document(handoff_id: int, shared_id: int, db: Session=Depends(get_db), user: User=Depends(get_curr…`: A vendor file the buyer shared. The people who make the PO (Create on Purchase Orders + the 'Vendor…
- `desk_papers_checked(handoff_id: int, payload: PapersCheckedPayload=PapersCheckedPayload(), db: Session=Depend…`: KYC of a NEW vendor: an Accounts user - never the person who chose the vendor - confirms the GST ce…
- `async desk_upload_po(handoff_id: int, background_tasks: BackgroundTasks, tally_po_no: str=Form(...), details:…`: Upload the Tally PO of one vendor sent to Accounts. The vendor is the hand-off's quote - never pick…
- `desk_move_to_grn(po_id: int, payload: MoveToGrnPayload=MoveToGrnPayload(), db: Session=Depends(get_db), user:…`: The PO's purchaser (or the Purchase head / admin) sends the approved PO to the store - checked in p…
- `desk_close_po(po_id: int, payload: ClosePOPayload, db: Session=Depends(get_db), user: User=Depends(_desk('edi…`: 
- _3 private name(s) not listed_

### `app/modules/p2p/routes/po_reports.py`

PO reporting (SAP ME2N by PO / ME2L by vendor / ME2M by material /

- `item_lines(db: Session, pairs: list[tuple[P2PPurchaseOrderItem, P2PPurchaseOrder]], today: date)`: One dict per PO line (ordered / received / delivered / open ...), in the
- `open_items(db: Session, *, vendor_id: int \| None=None, vendor_name: str \| None=None, store_item_id: int \| …`: The line-level report. Only released POs (final approval given) count —
- `async po_tracking_list(stage: str \| None=Query(None, description="awaiting_po (a vendor sent to Accounts wit…`: Every PO with its true lifecycle stage, delivery progress and days to its expected delivery — plus …
- `async po_tracking_filters(db: Session=Depends(get_db), user: User=Depends(get_current_user), _tab: User=Depen…`: Vendors and buyers on the viewer's POs (and on the vendors sent to Accounts with no PO yet), for th…
- `async po_open_items(vendor_id: int \| None=Query(None), vendor_name: str \| None=Query(None), store_item_id: …`: 
- `async po_open_items_export(vendor_id: int \| None=Query(None), vendor_name: str \| None=Query(None), store_it…`: 
- `async po_history(po_id: int, db: Session=Depends(get_db), _user: User=Depends(require_tab_access('p2p', 'purc…`: ME23N PO history: per PO line, every GRN, Return to Vendor, service
- _6 private name(s) not listed_

### `app/modules/p2p/routes/po_terms.py`

PO terms pages + Send to vendor (owner, 2026-12-01). See p2p/po_terms.py.

- class `TermsPayload(BaseModel)`: 
- class `VendorMailPayload(BaseModel)`: 
- `get_terms(po_id: int, db: Session=Depends(get_db), user: User=Depends(_po_terms_gate))`: 
- `save_terms(po_id: int, payload: TermsPayload, db: Session=Depends(get_db), user: User=Depends(_po_terms_gate))`: 
- `remove_terms(po_id: int, db: Session=Depends(get_db), user: User=Depends(_po_terms_gate))`: Remove the saved terms pages (owner, 2026-12-03): the PO goes back to the standard terms text until…
- `async submit_terms(po_id: int, payload: TermsPayload, background_tasks: BackgroundTasks, db: Session=Depends(…`: 'Add terms pages' > Save (owner, 2026-12-02): the buyer's last step on the PO Accounts uploaded. Th…
- `async terms_pdf(po_id: int, db: Session=Depends(get_db), user: User=Depends(_po_terms_gate))`: 
- `approval_preview(po_id: int, db: Session=Depends(get_db), user: User=Depends(_po_terms_gate))`: The PO's approvers before it is sent for approval (owner, 2026-12-03): stages with names, or the sk…
- `vendor_mail_draft(po_id: int, db: Session=Depends(get_db), user: User=Depends(_po_terms_gate))`: 
- `async send_vendor_mail(po_id: int, payload: VendorMailPayload, db: Session=Depends(get_db), user: User=Depend…`: 
- _6 private name(s) not listed_

### `app/modules/p2p/routes/pr_lines.py`

Per-line actions on a requisition and the requester's tracker (2026-10-31, multi-buyer split).

- `reassign_line_buyer(pr_id: int, item_id: int, payload: ReassignBuyerPayload, db: Session=Depends(get_db), use…`: The Purchase head hands the NOT-YET-ORDERED quantity of one line to another buyer. Quantity that is
- `short_close_line(pr_id: int, item_id: int, payload: ShortClosePayload, db: Session=Depends(get_db), user: Use…`: Writes off quantity of ONE line that has not been ordered (the buyer decided not to buy it). The li…
- `change_delivery_date(pr_id: int, po_id: int, payload: DeliveryDatePayload, db: Session=Depends(get_db), user:…`: 
- `get_tracker(pr_id: int, db: Session=Depends(get_db), user: User=Depends(_requester_or_purchase))`: What is happening to this requisition, for the person who raised it and the people who work it: the…
- _17 private name(s) not listed_

### `app/modules/p2p/routes/pr_transfer.py`

Purchase Requisitions — Excel export and CSV/Excel import.

- `export_requisitions(ids: str \| None=None, status: str \| None=None, category_code: str \| None=None, search:…`: 
- `import_template(_user: User=Depends(require_tab_action('p2p', 'purchase_requisitions', 'create')))`: 
- `async import_requisitions(background_tasks: BackgroundTasks, file: UploadFile=File(...), db: Session=Depends(…`: 
- _2 private name(s) not listed_

### `app/modules/p2p/routes/pre_po_receipts.py`

Procurement side of Before-PO receipts: see what Store holds without a PO and

- class `PrePoRequisitionResponse(BaseModel)`: 
- `async list_pending_pre_po_receipts(limit: int=Query(200, ge=1, le=1000), db: Session=Depends(get_db), user: U…`: Receipts Store is holding that still need a PO, oldest number first.
- `async create_requisition_for_pre_po_receipt(receipt_id: int, db: Session=Depends(get_db), user: User=Depends(…`: 
- `cancel_requisition_for_receipt(db: Session, receipt: StorePrePoReceipt, user: User, reason: str \| None)`: Store cancelled a Before-PO receipt that already has a requisition: if no live PO exists yet, the
- `async get_receipt_of_po(po_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('purchase_orders…`: The Before-PO receipt a PO was made from, or null for an ordinary PO.
- `async attach_file_to_pre_po_receipt(receipt_id: int, file: UploadFile=File(...), doc_type: str=Form('other'),…`: Procurement attaches the vendor invoice / challan from the PO page.
- `async get_pre_po_receipt_attachment(receipt_id: int, attachment_id: int, db: Session=Depends(get_db), user: U…`: 
- _2 private name(s) not listed_

### `app/modules/p2p/routes/purchase_orders.py`

- `async list_purchase_orders(status: str \| None=None, search: str \| None=None, p2p_request_id: int \| None=No…`: 
- `pos_to_send_to_vendor(db: Session=Depends(get_db), user: User=Depends(get_current_user))`: My approved POs still to send to the vendor or, for an Accounts PO, to move to GRN (owner, 2026-12-…
- `async get_purchase_order(po_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- `async update_purchase_order(po_id: int, payload: P2PPurchaseOrderUpdate, db: Session=Depends(get_db), user: U…`: 
- `async link_po_item_to_master(po_id: int, item_id: int, payload: P2PPurchaseOrderItemLinkPayload, db: Session=…`: One-time link of an older PO line (raised before lines carried the
- _2 private name(s) not listed_

### `app/modules/p2p/routes/purpose_rules.py`

Procurement > Settings > Purpose rules: GET / PUT / reset of what the

- `res_equal(resolved: dict, default: dict)`: 
- `read_rules(db: Session=Depends(get_db), user: User=Depends(_viewer))`: 
- `save_rules(purpose: str, body: dict=Body(...), db: Session=Depends(get_db), user: User=Depends(_editor))`: 
- `reset_rules(purpose: str, db: Session=Depends(get_db), user: User=Depends(_editor))`: 
- _7 private name(s) not listed_

### `app/modules/p2p/routes/rfq.py`

- `ensure_rfq_owner(db: Session, rfq: RFQ, user: User, action: str='work on')`: Record rule on top of the Procurement permission: an RFQ is worked by its own buyer
- `ensure_po_worker(db: Session, rfq: RFQ, po: P2PPurchaseOrder \| None, user: User, action: str='work on')`: Who may change a PO draft: for a PO Accounts uploaded (store_release_required) only people with Cre…
- `ensure_rfq_readable(db: Session, rfq: RFQ, user: User, pr: P2PRequest \| None=None, *, allow_cc: bool=False)`: Who may open an RFQ's detail (its quotes, comparison, invites, files, PO documents) on top of the
- `active_items(rfq: RFQ)`: The lines an RFQ currently asks quotes for (not withdrawn).
- `rollup(db: Session, pr: P2PRequest, user: User \| None)`: The one writer of an approved requisition's header status (po_split.rollup_pr_status, forced).
- `create_rfq(payload: RFQCreate, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: User=Dep…`: One RFQ = one requisition + one buyer + that buyer's lines. Another buyer of the same
- `set_rfq_lines(rfq_id: int, payload: RFQLinesUpdate, db: Session=Depends(get_db), user: User=Depends(_p2p_tab(…`: Replace the line set of a DRAFT RFQ (same rules as create). A submitted RFQ's lines only
- `async list_rfqs(p2p_request_id: int \| None=None, status: str \| None=None, skip: int=Query(0, ge=0), limit: …`: 
- `async get_rfq(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'view')))`: 
- `async update_rfq(rfq_id: int, payload: RFQUpdate, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('r…`: 
- `set_notify_people(rfq_id: int, payload: RFQNotifyPeoplePayload, db: Session=Depends(get_db), user: User=Depen…`: Replace the people copied on the RFQ (draft or already sent). On a sent RFQ the people added now ar…
- `async upload_rfq_attachments(rfq_id: int, vendor_tier: str=Form(...), vendor_name: str \| None=Form(None), ve…`: 
- `async update_rfq_attachment_vendor(rfq_id: int, attachment_id: int, payload: RFQAttachmentVendorUpdate, db: S…`: 
- `async delete_rfq_attachment(rfq_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=Depends(…`: 
- `async preview_rfq_attachment(rfq_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=Depends…`: Short-lived Microsoft-viewer link for the in-portal viewer, after the same checks as /content.
- `async get_rfq_attachment_content(rfq_id: int, attachment_id: int, db: Session=Depends(get_db), user: User=Dep…`: Raw bytes for in-app preview, fetched via the app-only Graph token —
- `async submit_rfq(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'edit')))`: Locks the RFQ — no further edits except by an admin. Validates the
- `add_vendor_quotation(rfq_id: int, user: User=Depends(_p2p_tab('rfq', 'edit')))`: 
- `list_vendor_quotations(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'view')))`: Read-only list of the quotations recorded against this RFQ (old rows and line quotations),
- `update_vendor_quotation(rfq_id: int, vq_id: int, user: User=Depends(_p2p_tab('rfq', 'edit')))`: 
- `start_technical_evaluation(rfq_id: int, user: User=Depends(_p2p_tab('rfq', 'edit')))`: 
- `evaluate_technical(rfq_id: int, vq_id: int, user: User=Depends(_p2p_tab('rfq', 'view')))`: 
- `start_commercial_evaluation(rfq_id: int, user: User=Depends(_p2p_tab('rfq', 'edit')))`: 
- `evaluate_commercial(rfq_id: int, vq_id: int, user: User=Depends(_p2p_tab('rfq', 'view')))`: 
- `select_vendor_quotation(rfq_id: int, user: User=Depends(_p2p_tab('rfq', 'edit')))`: 
- `build_po_draft(db: Session, rfq: RFQ, pr: P2PRequest, user: User, payload: P2PPurchaseOrderCreate, lines: lis…`: Creates an editable draft PO (status='draft') for ONE vendor and flushes it; the caller
- `async upload_po(rfq_id: int, background_tasks: BackgroundTasks, tally_po_no: str=Form(...), details: str=Form…`: Upload PO on the requisition (owner, 2026-10-30): the PO is made in Tally,
- `parse_upload_details(details: str)`: The `details` JSON of an Upload PO call, 422 naming every missing / wrong field.
- `async update_po_draft(rfq_id: int, po_id: int, payload: P2PPurchaseOrderDraftUpdatePayload, db: Session=Depen…`: 
- `async upload_po_document(rfq_id: int, po_id: int, tally_po_no: str=Form(...), file: UploadFile=File(...), db:…`: The Tally PO (owner, 2026-10-27): every portal PO is also made in Tally,
- `async get_po_document_content(rfq_id: int, po_id: int, with_terms: bool=True, db: Session=Depends(get_db), us…`: 
- `async submit_po_draft(rfq_id: int, po_id: int, background_tasks: BackgroundTasks, db: Session=Depends(get_db)…`: Finalizes the draft PO and sends it into PO approval — the "Purchase
- `discard_po_draft(rfq_id: int, po_id: int, payload: P2PPurchaseOrderDiscardPayload, db: Session=Depends(get_db…`: Discard a DRAFT PO - one returned for changes or withdrawn from approval that the buyer no longer
- _44 private name(s) not listed_

### `app/modules/p2p/routes/rfq_handoff.py`

Send to Accounts, Back to quotes and Ask to reopen (owner, 2026-11-26). Service: p2p/rfq_handoff.py, p2p/rfq_reopen.py.

- `send_to_accounts_preview(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'view')…`: 
- `async send_to_accounts(rfq_id: int, payload: SendToAccountsPayload, db: Session=Depends(get_db), user: User=D…`: Hand the awarded vendors to Accounts. Under the requisition lock (no await between lock and commit)…
- `async resend_handoff_mail(rfq_id: int, handoff_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_…`: 
- `back_to_quotes(rfq_id: int, payload: BackToQuotesPayload, db: Session=Depends(get_db), user: User=Depends(_p2…`: Before Send to Accounts: take the awards of all vendors (or of the given quotes) back to the quotes…
- `admin_revert_awards(rfq_id: int, payload: BackToQuotesPayload, db: Session=Depends(get_db), user: User=Depend…`: Admin only (owner, 2026-12-04): revert the awards at any stage, no approval - also after Send to Ac…
- `list_reopen_requests(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'view')))`: 
- `create_reopen_request(rfq_id: int, payload: ReopenRequestPayload, db: Session=Depends(get_db), user: User=Dep…`: Ask to take vendors back from Accounts. The RFQ's buyer (with the feature) or Accounts (Edit on Pur…
- `withdraw_reopen_request(rfq_id: int, request_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_ta…`: 

### `app/modules/p2p/routes/rfq_invites.py`

Emailed RFQs (2026-10-22): pick the vendors, the system emails each one

- class `InviteSetPayload(BaseModel)`: 
- class `MailPreviewPayload(BaseModel)`: What the RFQ form has now, before anything is saved.
- class `InviteAddPayload(BaseModel)`: 
- `async send_invites(db: Session, rfq: RFQ, invites: list[RFQVendorInvite], user: User \| None, reminder: bool=…`: Email each invite (refreshing its address from the vendor master) and
- `mail_preview(payload: MailPreviewPayload, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'cr…`: The vendor email exactly as it will go (owner, 2026-12-03): To, CC, subject, the full message (HTML…
- `list_invites(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'view')))`: 
- `set_invites(rfq_id: int, payload: InviteSetPayload, db: Session=Depends(get_db), user: User=Depends(_p2p_tab(…`: While the RFQ is a draft: who gets it, the quote-by date and the note.
- `async add_invites(rfq_id: int, payload: InviteAddPayload, db: Session=Depends(get_db), user: User=Depends(_p2…`: After the RFQ went out: ask more vendors (they are emailed at once).
- `async send_pending(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'edit')))`: 
- `async resend_invite(rfq_id: int, invite_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rf…`: 
- `async remind_invites(rfq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'edit')))`: 
- `list_quote_files(rfq_id: int, vq_id: int, db: Session=Depends(get_db), user: User=Depends(_p2p_tab('rfq', 'vi…`: 
- `async upload_quote_files(rfq_id: int, vq_id: int, files: list[UploadFile]=File(...), db: Session=Depends(get_…`: The vendor's quotation (PDF from their email) on their recorded quote.
- _6 private name(s) not listed_

### `app/modules/p2p/routes/service_entries.py`

Service entry sheets (SAP ML81N) for service PO lines.

- `async list_service_entries(po_id: int, db: Session=Depends(get_db), user: User=Depends(_po_tab('view')))`: 
- `async create_service_entry(po_id: int, payload: P2PServiceEntryCreate, background_tasks: BackgroundTasks, db:…`: 
- `async accept_service_entry(entry_id: int, db: Session=Depends(get_db), user: User=Depends(_po_tab('approve')))`: 
- `async cancel_service_entry(entry_id: int, payload: P2PServiceEntryCancelPayload, db: Session=Depends(get_db),…`: 
- _6 private name(s) not listed_

### `app/modules/p2p/routes/settings.py`

GET/PUT /p2p/settings and POST /p2p/settings/reset/{key} — Procurement

- `approval_flow(db: Session=Depends(get_db), user: User=Depends(_procurement_user))`: 
- _2 private name(s) not listed_

### `app/modules/p2p/routes/tally_po_import.py`

POs uploaded from Tally in bulk (Excel) before 2026-10-27.

- `async get_tally_po_document(po_id: int, db: Session=Depends(get_db), user: User=Depends(get_current_user))`: 
- _1 private name(s) not listed_

### `app/modules/p2p/routes/vendor_duplicates.py`

Procurement › Vendors › Find duplicates (owner, 2026-11-14).

- `name_key(name: str \| None)`: Company name without case, punctuation and legal-form words.
- `find_duplicate_groups(db: Session)`: 
- `vendor_duplicates(db: Session=Depends(get_db), _user: User=Depends(require_tab_access('p2p', 'vendors')))`: 
- _1 private name(s) not listed_

### `app/modules/p2p/routes/vendor_returns.py`

Return to Vendor (RTV) — goods sent back against a GRN (SAP movement 122).

- `async list_vendor_returns(goods_receipt_id: int \| None=Query(None), purchase_order_id: int \| None=Query(Non…`: 
- `async get_vendor_return(rtv_id: int, db: Session=Depends(get_db), user: User=Depends(_grn_tab('view')))`: 
- `async create_vendor_return(payload: P2PVendorReturnCreate, db: Session=Depends(get_db), user: User=Depends(_g…`: 
- `record_ncr_return(db: Session, ncr, user: User)`: Quality hook (NCR disposition 'return to vendor'): the NCR has already
- _5 private name(s) not listed_

### `app/modules/p2p/routes/vendors.py`

Procurement → Vendors: the vendor master (owned by Accounts, table

- class `VendorPayload(BaseModel)`: 
- class `CatalogItemPayload(BaseModel)`: 
- `vendor_meta(_user: User=Depends(_lookup))`: 
- `list_vendors(search: str \| None=None, status: str \| None=None, db: Session=Depends(get_db), _user: User=Dep…`: 
- `vendors_for_item(store_item_id: int=Query(...), db: Session=Depends(get_db), _user: User=Depends(_lookup))`: Active vendors with an info record (catalog line linked to the Item
- `create_vendor(payload: VendorPayload, background_tasks: BackgroundTasks, db: Session=Depends(get_db), user: U…`: 
- `export_vendors(search: str \| None=None, ids: str \| None=None, date_from: date \| None=None, date_to: date \…`: 
- `vendor_import_template(_user: User=Depends(_import))`: 
- `async import_vendors(file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depends(_import))`: Adds new vendors; a row whose company name (or GSTIN) is already in the
- `get_vendor(vendor_id: int, db: Session=Depends(get_db), _user: User=Depends(_lookup))`: 
- `update_vendor(vendor_id: int, payload: VendorPayload, db: Session=Depends(get_db), user: User=Depends(_edit))`: 
- `delete_vendor(vendor_id: int, db: Session=Depends(get_db), user: User=Depends(_view))`: Delete a vendor that no document uses yet (e.g. created by mistake or a
- `list_documents(vendor_id: int, db: Session=Depends(get_db), _user: User=Depends(_view))`: 
- `async upload_documents(vendor_id: int, doc_type: str=Form('other'), files: list[UploadFile]=File(...), db: Se…`: 
- `async document_content(vendor_id: int, doc_id: int, db: Session=Depends(get_db), _user: User=Depends(_view))`: 
- `delete_document(vendor_id: int, doc_id: int, db: Session=Depends(get_db), user: User=Depends(_lookup))`: 
- `list_catalog(vendor_id: int, db: Session=Depends(get_db), _user: User=Depends(_lookup))`: 
- `add_catalog_item(vendor_id: int, payload: CatalogItemPayload, db: Session=Depends(get_db), user: User=Depends…`: 
- `update_catalog_item(vendor_id: int, item_id: int, payload: CatalogItemPayload, db: Session=Depends(get_db), u…`: 
- `delete_catalog_item(vendor_id: int, item_id: int, db: Session=Depends(get_db), user: User=Depends(_edit))`: 
- `catalog_template(vendor_id: int, db: Session=Depends(get_db), _user: User=Depends(_import))`: 
- `async import_catalog(vendor_id: int, file: UploadFile=File(...), db: Session=Depends(get_db), user: User=Depe…`: Adds the vendor's items; an item with the same name + part code is updated in place (new price etc.…
- `export_catalog(vendor_id: int, db: Session=Depends(get_db), _user: User=Depends(_export))`: 
- _18 private name(s) not listed_

### `app/modules/p2p/schemas/goods_receipt.py`

- class `P2PGoodsReceiptBatchPayload(BaseModel)`: One vendor heat / batch of a batch-tracked line (Store batches).
- class `P2PGoodsReceiptBatchInspectPayload(BaseModel)`: 
- class `P2PGoodsReceiptItemPayload(BaseModel)`: 
- class `P2PGoodsReceiptItemInspectPayload(BaseModel)`: 
- class `P2PGoodsReceiptItemResponse(BaseModel)`: 
- class `P2PGoodsReceiptCreate(BaseModel)`: 
- class `P2PGoodsReceiptInspectPayload(BaseModel)`: 
- class `P2PGoodsReceiptAttachmentResponse(BaseModel)`: 
- class `P2PGoodsReceiptResponse(BaseModel)`: 
- class `P2PGoodsReceiptReversePayload(BaseModel)`: 

### `app/modules/p2p/schemas/mis.py`

- class `P2PMisKpis(BaseModel)`: 
- class `P2PMisTrendPoint(BaseModel)`: 
- class `P2PMisCategoryBreakdown(BaseModel)`: 
- class `P2PMisApproverPending(BaseModel)`: 
- class `P2PMisSummaryResponse(BaseModel)`: 

### `app/modules/p2p/schemas/mm_purchasing.py`

Schemas for ME47/ME49 line quotations, ME21N PO split, ME22N amendments

- class `VendorQuotationItemPayload(BaseModel)`: 
- class `VendorQuotationItemResponse(BaseModel)`: 
- class `LineQuotationCreate(BaseModel)`: A vendor's full quote: header terms + one price per PR line quoted.
- class `LineQuotationResponse(BaseModel)`: 
- class `QuotationAward(BaseModel)`: 
- class `QuotationAwardPayload(BaseModel)`: 
- class `POSplitLine(BaseModel)`: 
- class `POSplitGroup(BaseModel)`: 
- class `POSplitPayload(BaseModel)`: 
- class `POLineDetailUpdate(BaseModel)`: 
- class `PODraftDetailsPayload(BaseModel)`: Draft-only ME21N fields: plant / ship-to and per-line delivery dates.
- class `POAmendmentLineChange(BaseModel)`: 
- class `POAmendmentLineAdd(BaseModel)`: 
- class `POAmendmentCreate(BaseModel)`: 
- class `POAmendmentWithdrawPayload(BaseModel)`: 
- class `POAmendmentResponse(BaseModel)`: 
- class `InfoRecordPayload(BaseModel)`: 
- class `InfoRecordLinkPayload(BaseModel)`: 
- class `SourceListPayload(BaseModel)`: 

### `app/modules/p2p/schemas/p2p_request.py`

- class `P2PRequestAttachmentResponse(BaseModel)`: 
- class `P2PRequestItemPayload(BaseModel)`: 
- class `P2PRequestItemResponse(BaseModel)`: 
- class `P2PRequestItemStockLocationInfo(BaseModel)`: 
- class `P2PRequestItemStockCheckResponse(BaseModel)`: 
- class `P2PRequestIssueFromStockPayload(BaseModel)`: 
- class `P2PRequestCreate(BaseModel)`: 
- class `P2PRequestEdit(P2PRequestCreate)`: Full re-write of a requisition's header + lines (edit_p2p_request).
- class `P2PRequestUpdate(BaseModel)`: Purchase-team-only free-edit of header fields. Status and the three
- class `P2PRequestActionPayload(BaseModel)`: 
- class `P2PRequestApprovePayload(BaseModel)`: 
- class `P2PRequestAssignBuyerPayload(BaseModel)`: 
- class `P2PRequestCreatePOItemPricing(BaseModel)`: Pricing for one PR line item, keyed by that item's id (P2PRequestItem.id)
- class `P2PRequestCreatePOPayload(BaseModel)`: 
- class `P2PRequestApprovalResponse(BaseModel)`: 
- class `P2PRequestNotifyPerson(BaseModel)`: One person on the requisition's Notify list.
- class `P2PRequestRfqRef(BaseModel)`: 
- class `P2PRequestPoRef(BaseModel)`: 
- class `P2PRequestResponse(BaseModel)`: 

### `app/modules/p2p/schemas/po_desk.py`

Request bodies of the Accounts PO work - Procurement > Purchase Orders. The queue and the handoff detail are

- class `MoveToGrnPayload(BaseModel)`: Send an approved PO to the store. The note is optional and goes on the history.
- class `ClosePOPayload(BaseModel)`: Close a PO (short-close): why, 5+ characters when some quantity was never received (checked in the
- class `PapersCheckedPayload(BaseModel)`: An Accounts user confirms the papers of a NEW vendor (GST certificate, bank proof) match the vendor…

### `app/modules/p2p/schemas/pr_lines.py`

Requisition line actions, the requester tracker and the buyers' My Lines worklist

- class `ReassignBuyerPayload(BaseModel)`: 
- class `ShortClosePayload(BaseModel)`: 
- class `TrackerApprovalStep(BaseModel)`: 
- class `TrackerApproval(BaseModel)`: 
- class `TrackerGrn(BaseModel)`: 
- class `TrackerPo(BaseModel)`: 
- class `DeliveryDatePayload(BaseModel)`: New delivery date of a PO whose date has passed, and why (owner, 2026-12-01).
- class `TrackerRfq(BaseModel)`: 
- class `TrackerLine(BaseModel)`: 
- class `TrackerProgress(BaseModel)`: 
- class `PrTrackerResponse(BaseModel)`: 
- class `MyLineRfq(BaseModel)`: 
- class `MyLinePo(BaseModel)`: 
- class `MyLineRow(BaseModel)`: 
- class `MyLinesResponse(BaseModel)`: 

### `app/modules/p2p/schemas/purchase_order.py`

- class `P2PPurchaseOrderItemPayload(BaseModel)`: 
- class `P2PPurchaseOrderItemResponse(BaseModel)`: 
- class `P2PPurchaseOrderCreate(BaseModel)`: 
- class `P2PUploadPOLine(BaseModel)`: 
- class `P2PUploadPOPayload(BaseModel)`: Details sent with Upload PO on the requisition (the Tally PO PDF and
- class `P2PPurchaseOrderUpdate(BaseModel)`: Delivery-detail edits only. Status is deliberately NOT here — a PO's
- class `P2PPurchaseOrderItemLinkPayload(BaseModel)`: Links an older PO line (raised before lines carried the Item Master id)
- class `P2PPurchaseOrderDiscardPayload(BaseModel)`: Discard a draft PO (one returned for changes or withdrawn): why, 5+ characters (checked in the route
- class `P2PPurchaseOrderItemPricingPayload(BaseModel)`: 
- class `P2PPurchaseOrderDraftUpdatePayload(BaseModel)`: Edits to a still-draft PO from the RFQ screen — delivery details plus
- class `P2PPurchaseOrderResponse(BaseModel)`: 
  - `tally_po_number(self)`

### `app/modules/p2p/schemas/rfq.py`

- class `RFQAttachmentResponse(BaseModel)`: 
- class `RFQAttachmentVendorUpdate(BaseModel)`: 
- class `RFQCreate(BaseModel)`: One RFQ = one requisition + one buyer + an explicit set of that buyer's lines.
- class `RFQLinesUpdate(BaseModel)`: Replace the line set of a DRAFT RFQ (same eligibility as create).
- class `RFQItemResponse(BaseModel)`: One requisition line on an RFQ. open_qty = what is still to order on the line
- class `RFQUpdate(BaseModel)`: Only allowed while status='draft' (or by an admin override) — see
- class `RFQNotifyPeoplePayload(BaseModel)`: Replace the people copied on an RFQ with exactly these users.
- class `SendToAccountsVendorPayload(BaseModel)`: 
- class `SendToAccountsPayload(BaseModel)`: 
- class `BackToQuotesPayload(BaseModel)`: Clear the awards of an RFQ (all vendors, or only these quotes) before it is sent to Accounts.
- class `ReopenRequestPayload(BaseModel)`: Ask to take vendors back from Accounts: the vendors' quotes and why (10+ characters, checked in the…
- class `VendorQuotationCreate(BaseModel)`: 
- class `VendorQuotationUpdate(BaseModel)`: 
- class `VendorQuotationEvaluatePayload(BaseModel)`: 
- class `VendorQuotationSelectPayload(BaseModel)`: 
- class `VendorQuotationResponse(BaseModel)`: 
- class `RFQNotifyPersonOut(BaseModel)`: 
- class `RFQHandoffOut(BaseModel)`: One awarded vendor sent to Accounts. state / state_label / po_numbers are derived from the vendor's…
- class `RFQReopenRequestOut(BaseModel)`: 
- class `RFQResponse(BaseModel)`: 
- class `RFQMailOut(BaseModel)`: How the mail to the PO desk went: status sent \| partial \| failed \| links_only, and a sentence ab…
- class `RFQSendToAccountsResponse(RFQResponse)`: The RFQ after Send to Accounts, plus how the mail to the PO desk went (the hand-off stands whatever…

### `app/modules/p2p/schemas/service_entry.py`

- class `P2PServiceEntryCreate(BaseModel)`: 
- class `P2PServiceEntryCancelPayload(BaseModel)`: 
- class `P2PServiceEntryResponse(BaseModel)`: 
- class `P2PServiceLineSummary(BaseModel)`: 
- class `P2PServiceEntriesOverview(BaseModel)`: 

### `app/modules/p2p/schemas/vendor_return.py`

- class `P2PVendorReturnItemPayload(BaseModel)`: 
- class `P2PVendorReturnItemResponse(BaseModel)`: 
- class `P2PVendorReturnCreate(BaseModel)`: 
- class `P2PVendorReturnResponse(BaseModel)`: 

### `app/modules/p2p/service.py`

Plain-function helpers for the standalone P2P module —

- `generate_p2p_number(db: Session, category_code: str \| None=None)`: P2P-[YEAR]-[NUMBER] for a requisition whose lines decide what is bought
- `generate_po_number(db: Session)`: PO-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_rfq_number(db: Session)`: RFQ-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_grn_number(db: Session)`: GRN-[YEAR]-[NUMBER], sequence scoped per year.
- `generate_rtv_number(db: Session)`: RTV-[YEAR]-[NUMBER] (Return to Vendor), sequence scoped per year.
- `compute_line_total(quantity: float, unit_price: float \| None, tax_rate: float \| None)`: 
- `active_partners(db: Session)`: The company's Partners (Company Info → Partners) — any one gives the final PO approval.
- `generate_ses_number(db: Session)`: SES-[YEAR]-[NUMBER] — service entry sheets, sequence scoped per year.
- `accepted_service_qty_by_po_item(db: Session, po_id: int)`: Accepted service-entry quantity per PO line — what counts as
- _1 private name(s) not listed_

### `app/modules/p2p/settings.py`

Procurement → Settings on the shared settings framework.

- `get_setting(db, key: str)`: 

