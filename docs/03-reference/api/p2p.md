# API reference: p2p

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


190 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/p2p/account-assignment/options` | `account_assignment_options` |  | require_app_access(app_name=p2p); login |  |  |
| GET | `/api/v1/p2p/approval-flow` | `approval_flow` |  | login |  |  |
| GET | `/api/v1/p2p/buyer-responsibility` | `read_buyer_responsibility` |  | _viewer; login |  |  |
| PUT | `/api/v1/p2p/buyer-responsibility` | `save_buyer_responsibility` |  | _editor; _viewer; login | dict |  |
| GET | `/api/v1/p2p/goods-receipts` | `list_goods_receipts` |  | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login |  | list |
| POST | `/api/v1/p2p/goods-receipts` | `create_goods_receipt` |  | _grn_tab(action=create); require_any_app_access(app_names=purchase\|store); login | P2PGoodsReceiptCreate | P2PGoodsReceiptResponse |
| GET | `/api/v1/p2p/goods-receipts/pending-purchase-orders` | `list_pending_purchase_orders` | POs that still have quantity outstanding to receive — feeds the | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login |  |  |
| GET | `/api/v1/p2p/goods-receipts/print-inward-register` | `print_gate_inward_register` | F/STR/02 Gate Inward Register (owner's ISO format) as Excel: one row per | _grn_tab(action=print); require_any_app_access(app_names=purchase\|store); login |  |  |
| GET | `/api/v1/p2p/goods-receipts/{grn_id}` | `get_goods_receipt` |  | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login |  | P2PGoodsReceiptResponse |
| POST | `/api/v1/p2p/goods-receipts/{grn_id}/attachments` | `attach_file_to_goods_receipt` | Store adds the vendor's tax invoice / delivery challan (photo or PDF) that came with the … | _grn_tab(action=create); require_any_app_access(app_names=purchase\|store); login | UploadFile, str | P2PGoodsReceiptResponse |
| GET | `/api/v1/p2p/goods-receipts/{grn_id}/attachments/{attachment_id}/content` | `get_goods_receipt_attachment` |  | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login |  |  |
| GET | `/api/v1/p2p/goods-receipts/{grn_id}/attachments/{attachment_id}/preview` | `preview_goods_receipt_attachment` | Short-lived Microsoft-viewer link for the in-portal viewer, after the same checks as /con… | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login |  |  |
| POST | `/api/v1/p2p/goods-receipts/{grn_id}/inspect` | `inspect_goods_receipt` | Records the quality-inspection result per line (accepted/rejected | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login | P2PGoodsReceiptInspectPayload | P2PGoodsReceiptResponse |
| POST | `/api/v1/p2p/goods-receipts/{grn_id}/reverse` | `reverse_goods_receipt` | Cancels a wrongly entered GRN as a whole (SAP movement 102): the | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login | P2PGoodsReceiptReversePayload | P2PGoodsReceiptResponse |
| GET | `/api/v1/p2p/info-records` | `list_info_records` |  | _lookup; login |  |  |
| POST | `/api/v1/p2p/info-records` | `create_info_record` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login | InfoRecordPayload |  |
| GET | `/api/v1/p2p/info-records/default-price` | `info_record_default_price` |  | _lookup; login |  |  |
| GET | `/api/v1/p2p/info-records/for-item` | `vendors_for_item` | Who can supply an item: its info records (cheapest first), source | _lookup; login |  |  |
| GET | `/api/v1/p2p/info-records/item-overview` | `item_overview` | One lookup per item: every vendor who quoted or supplied it, with the | _lookup; login |  |  |
| GET | `/api/v1/p2p/info-records/price-history` | `item_price_history` |  | _lookup; login |  |  |
| GET | `/api/v1/p2p/info-records/source-list` | `list_source_list` |  | _lookup; login |  |  |
| POST | `/api/v1/p2p/info-records/source-list` | `add_source` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login | SourceListPayload |  |
| DELETE | `/api/v1/p2p/info-records/source-list/{entry_id}` | `delete_source` |  | login |  |  |
| PATCH | `/api/v1/p2p/info-records/source-list/{entry_id}` | `update_source` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login | SourceListPayload |  |
| PATCH | `/api/v1/p2p/info-records/{record_id}` | `update_info_record` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login | InfoRecordPayload |  |
| POST | `/api/v1/p2p/info-records/{record_id}/link` | `link_info_record` | ME13 clean-up: a catalog line typed before lines were keyed to the | require_tab_action(module=p2p, subtab=vendors, action=edit); login | InfoRecordLinkPayload |  |
| GET | `/api/v1/p2p/mis/export` | `export_mis_report` |  | _require_mis_access; login |  |  |
| GET | `/api/v1/p2p/mis/purchase-tracking/export` | `export_purchase_tracking` | Purchase tracking Excel: one row per requisition line x PO (reports/purchase_tracking.py)… | _require_mis_access; login |  |  |
| GET | `/api/v1/p2p/mis/summary` | `get_mis_summary` |  | _require_mis_access; login |  | P2PMisSummaryResponse |
| GET | `/api/v1/p2p/my-lines` | `my_lines` |  | login |  | MyLinesResponse |
| GET | `/api/v1/p2p/po-desk/handoffs/{handoff_id}` | `desk_handoff` |  | login |  |  |
| GET | `/api/v1/p2p/po-desk/handoffs/{handoff_id}/documents/{shared_id}/content` | `desk_document` | A vendor file the buyer shared. The people who make the PO (Create on Purchase Orders + t… | login |  |  |
| POST | `/api/v1/p2p/po-desk/handoffs/{handoff_id}/papers-checked` | `desk_papers_checked` | KYC of a NEW vendor: an Accounts user - never the person who chose the vendor - confirms … | login | PapersCheckedPayload |  |
| POST | `/api/v1/p2p/po-desk/handoffs/{handoff_id}/upload-po` | `desk_upload_po` | Upload the Tally PO of one vendor sent to Accounts. The vendor is the hand-off's quote - … | login | UploadFile, str | P2PPurchaseOrderResponse |
| POST | `/api/v1/p2p/po-desk/purchase-orders/{po_id}/close` | `desk_close_po` |  | login | ClosePOPayload |  |
| POST | `/api/v1/p2p/po-desk/purchase-orders/{po_id}/move-to-grn` | `desk_move_to_grn` | The PO's purchaser (or the Purchase head / admin) sends the approved PO to the store - ch… | login | MoveToGrnPayload | P2PPurchaseOrderResponse |
| GET | `/api/v1/p2p/po-desk/queue` | `desk_queue` |  | login |  |  |
| GET | `/api/v1/p2p/po-reports/open-items` | `po_open_items` |  | require_tab_access(module=p2p, subtab=purchase_orders); login |  |  |
| GET | `/api/v1/p2p/po-reports/open-items/export` | `po_open_items_export` |  | require_tab_action(module=p2p, subtab=purchase_orders, action=export); login |  |  |
| GET | `/api/v1/p2p/po-reports/tracking` | `po_tracking_list` | Every PO with its true lifecycle stage, delivery progress and days to its expected delive… | login; require_tab_access(module=p2p, subtab=purchase_orders) |  |  |
| GET | `/api/v1/p2p/po-reports/tracking/filters` | `po_tracking_filters` | Vendors and buyers on the viewer's POs (and on the vendors sent to Accounts with no PO ye… | login; require_tab_access(module=p2p, subtab=purchase_orders) |  |  |
| GET | `/api/v1/p2p/po-reports/{po_id}/history` | `po_history` | ME23N PO history: per PO line, every GRN, Return to Vendor, service | require_tab_access(module=p2p, subtab=purchase_orders); login |  |  |
| GET | `/api/v1/p2p/pre-po-receipts/by-po/{po_id}` | `get_receipt_of_po` | The Before-PO receipt a PO was made from, or null for an ordinary PO. | _p2p_tab(tab=purchase_orders, action=view); login |  | Union |
| GET | `/api/v1/p2p/pre-po-receipts/pending` | `list_pending_pre_po_receipts` | Receipts Store is holding that still need a PO, oldest number first. | _p2p_tab(tab=purchase_orders, action=view); login |  | list |
| POST | `/api/v1/p2p/pre-po-receipts/{receipt_id}/attachments` | `attach_file_to_pre_po_receipt` | Procurement attaches the vendor invoice / challan from the PO page. | _p2p_tab(tab=purchase_orders, action=view); login | UploadFile, str | PrePoReceiptResponse |
| GET | `/api/v1/p2p/pre-po-receipts/{receipt_id}/attachments/{attachment_id}/content` | `get_pre_po_receipt_attachment` |  | _p2p_tab(tab=purchase_orders, action=view); login |  |  |
| POST | `/api/v1/p2p/pre-po-receipts/{receipt_id}/create-requisition` | `create_requisition_for_pre_po_receipt` |  | _p2p_tab(tab=purchase_orders, action=create); login |  | PrePoRequisitionResponse |
| GET | `/api/v1/p2p/purchase-orders` | `list_purchase_orders` |  | require_tab_access(module=p2p, subtab=purchase_orders); login |  | list |
| GET | `/api/v1/p2p/purchase-orders/amendments/{amendment_id}` | `get_amendment` |  | require_tab_access(module=p2p, subtab=purchase_orders); login |  | POAmendmentResponse |
| GET | `/api/v1/p2p/purchase-orders/to-send-to-vendor` | `pos_to_send_to_vendor` | My approved POs still to send to the vendor or, for an Accounts PO, to move to GRN (owner… | login |  |  |
| GET | `/api/v1/p2p/purchase-orders/{po_id}` | `get_purchase_order` |  | require_tab_access(module=p2p, subtab=purchase_orders); login |  | P2PPurchaseOrderResponse |
| PATCH | `/api/v1/p2p/purchase-orders/{po_id}` | `update_purchase_order` |  | require_tab_action(module=p2p, subtab=purchase_orders, action=edit); login | P2PPurchaseOrderUpdate | P2PPurchaseOrderResponse |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/amendment-context` | `amendment_context` | What the Amend PO form needs: each line with what was received / | require_tab_access(module=p2p, subtab=purchase_orders); login |  |  |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/amendments` | `list_amendments` |  | require_tab_access(module=p2p, subtab=purchase_orders); login |  | list |
| POST | `/api/v1/p2p/purchase-orders/{po_id}/amendments` | `create_amendment` |  | require_tab_action(module=p2p, subtab=purchase_orders, action=edit); login | POAmendmentCreate | POAmendmentResponse |
| POST | `/api/v1/p2p/purchase-orders/{po_id}/amendments/{amendment_id}/withdraw` | `withdraw_amendment` |  | require_tab_action(module=p2p, subtab=purchase_orders, action=edit); login | POAmendmentWithdrawPayload | POAmendmentResponse |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/approval-preview` | `approval_preview` | The PO's approvers before it is sent for approval (owner, 2026-12-03): stages with names,… | require_app_access(app_name=p2p); login |  |  |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/charges` | `get_po_charges` |  | require_tab_access(module=p2p, subtab=purchase_orders); login |  |  |
| POST | `/api/v1/p2p/purchase-orders/{po_id}/charges` | `add_po_charge` |  | require_tab_action(module=p2p, subtab=purchase_orders, action=edit); login | P2PPOChargePayload |  |
| DELETE | `/api/v1/p2p/purchase-orders/{po_id}/charges/{charge_id}` | `delete_po_charge` |  | require_tab_action(module=p2p, subtab=purchase_orders, action=edit); login |  |  |
| PATCH | `/api/v1/p2p/purchase-orders/{po_id}/charges/{charge_id}` | `update_po_charge` |  | require_tab_action(module=p2p, subtab=purchase_orders, action=edit); login | P2PPOChargePayload |  |
| POST | `/api/v1/p2p/purchase-orders/{po_id}/items/{item_id}/link-item` | `link_po_item_to_master` | One-time link of an older PO line (raised before lines carried the | require_tab_action(module=p2p, subtab=purchase_orders, action=edit); login | P2PPurchaseOrderItemLinkPayload | P2PPurchaseOrderResponse |
| POST | `/api/v1/p2p/purchase-orders/{po_id}/landed-cost-vouchers` | `post_landed_cost_voucher` |  | require_tab_action(module=p2p, subtab=purchase_orders, action=edit); login | P2PLandedCostVoucherPayload |  |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/service-entries` | `list_service_entries` |  | _po_tab(action=view); require_any_app_access(app_names=p2p\|purchase); login |  | P2PServiceEntriesOverview |
| POST | `/api/v1/p2p/purchase-orders/{po_id}/service-entries` | `create_service_entry` |  | _po_tab(action=create); require_any_app_access(app_names=p2p\|purchase); login | P2PServiceEntryCreate | P2PServiceEntryResponse |
| DELETE | `/api/v1/p2p/purchase-orders/{po_id}/terms` | `remove_terms` | Remove the saved terms pages (owner, 2026-12-03): the PO goes back to the standard terms … | require_app_access(app_name=p2p); login |  |  |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/terms` | `get_terms` |  | require_app_access(app_name=p2p); login |  |  |
| PUT | `/api/v1/p2p/purchase-orders/{po_id}/terms` | `save_terms` |  | require_app_access(app_name=p2p); login | TermsPayload |  |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/terms/pdf` | `terms_pdf` |  | require_app_access(app_name=p2p); login |  |  |
| POST | `/api/v1/p2p/purchase-orders/{po_id}/terms/submit` | `submit_terms` | 'Add terms pages' > Save (owner, 2026-12-02): the buyer's last step on the PO Accounts up… | require_app_access(app_name=p2p); login | TermsPayload |  |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/vendor-mail` | `vendor_mail_draft` |  | require_app_access(app_name=p2p); login |  |  |
| POST | `/api/v1/p2p/purchase-orders/{po_id}/vendor-mail` | `send_vendor_mail` |  | require_app_access(app_name=p2p); login | VendorMailPayload |  |
| GET | `/api/v1/p2p/purchase-orders/{po_id}/versions` | `po_versions` | Version history: v0 = the PO as first released, then the PO after each | require_tab_access(module=p2p, subtab=purchase_orders); login |  |  |
| GET | `/api/v1/p2p/purpose-rules` | `read_rules` |  | _viewer; login |  |  |
| PUT | `/api/v1/p2p/purpose-rules/{purpose}` | `save_rules` |  | _editor; _viewer; login | dict |  |
| POST | `/api/v1/p2p/purpose-rules/{purpose}/reset` | `reset_rules` |  | _editor; _viewer; login |  |  |
| GET | `/api/v1/p2p/requests` | `list_p2p_requests` |  | login |  | list |
| POST | `/api/v1/p2p/requests` | `create_p2p_request` |  | require_app_access(app_name=p2p); login | P2PRequestCreate | P2PRequestResponse |
| GET | `/api/v1/p2p/requests/approver-flags` | `my_approver_flags` | Whether the viewer approves requisitions / POs at all — shows the | login |  |  |
| GET | `/api/v1/p2p/requests/by-po/{po_id}` | `get_p2p_request_by_po` | The requisition a purchase order belongs to — the approval engine links | login |  | P2PRequestResponse |
| GET | `/api/v1/p2p/requests/export` | `export_requisitions` |  | login |  |  |
| POST | `/api/v1/p2p/requests/import` | `import_requisitions` |  | require_app_access(app_name=p2p); login | UploadFile |  |
| GET | `/api/v1/p2p/requests/import/template` | `import_template` |  | require_tab_action(module=p2p, subtab=purchase_requisitions, action=create); login |  |  |
| GET | `/api/v1/p2p/requests/meta` | `get_meta` |  | login |  |  |
| GET | `/api/v1/p2p/requests/projects` | `list_projects_for_picker` | A lightweight project picker for the PR creation form — every | login |  |  |
| GET | `/api/v1/p2p/requests/stock-availability` | `stock_availability` | Free stock of the PR form's items, per plant and store (owner, | require_app_access(app_name=p2p); login |  |  |
| DELETE | `/api/v1/p2p/requests/{pr_id}` | `discard_draft` | Throw away a draft. Only drafts — a requisition anyone else has seen | login |  |  |
| GET | `/api/v1/p2p/requests/{pr_id}` | `get_p2p_request` |  | login |  | P2PRequestResponse |
| PATCH | `/api/v1/p2p/requests/{pr_id}` | `update_p2p_request` |  | login | P2PRequestUpdate | P2PRequestResponse |
| PUT | `/api/v1/p2p/requests/{pr_id}` | `edit_p2p_request` | Re-write a requisition's header and lines. Allowed until an RFQ is | login | P2PRequestEdit | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/approve` | `approve_p2p_request` |  | login | P2PRequestApprovePayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/approve-po` | `approve_po` |  | login | P2PRequestApprovePayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/assign-buyer` | `assign_buyer` |  | login | P2PRequestAssignBuyerPayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/attachments` | `upload_attachments` |  | login | Union, list, str | list |
| DELETE | `/api/v1/p2p/requests/{pr_id}/attachments/{attachment_id}` | `delete_attachment` |  | login |  |  |
| GET | `/api/v1/p2p/requests/{pr_id}/attachments/{attachment_id}/content` | `get_p2p_attachment_content` | Raw bytes for in-app preview, fetched via the app-only Graph token — | login |  |  |
| GET | `/api/v1/p2p/requests/{pr_id}/attachments/{attachment_id}/preview` | `preview_p2p_attachment` | Short-lived Microsoft-viewer link for the in-portal viewer (Word, Excel, | login |  |  |
| GET | `/api/v1/p2p/requests/{pr_id}/audit` | `get_p2p_request_audit` |  | login |  |  |
| GET | `/api/v1/p2p/requests/{pr_id}/audit/{log_id}/document` | `get_p2p_request_audit_document` | The Tally PO PDF exactly as uploaded at that point of the requisition's | login |  |  |
| POST | `/api/v1/p2p/requests/{pr_id}/cancel` | `cancel_p2p_request` |  | login | P2PRequestActionPayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/close` | `close_p2p_request` | Closes a fully received PR, or short-closes a partially received one | login | Union | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/items/{item_id}/issue-from-stock` | `issue_item_from_stock` |  | login | P2PRequestIssueFromStockPayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/items/{item_id}/send-to-procurement` | `send_item_to_procurement` |  | login |  | P2PRequestResponse |
| GET | `/api/v1/p2p/requests/{pr_id}/items/{item_id}/stock-check` | `check_item_stock` | Manual, per-item lookup a buyer runs on an approved PR to see whether | login |  | P2PRequestItemStockCheckResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/lines/{item_id}/reassign-buyer` | `reassign_line_buyer` | The Purchase head hands the NOT-YET-ORDERED quantity of one line to another buyer. Quanti… | login | ReassignBuyerPayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/lines/{item_id}/short-close` | `short_close_line` | Writes off quantity of ONE line that has not been ordered (the buyer decided not to buy i… | login | ShortClosePayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/pos/{po_id}/delivery-date` | `change_delivery_date` |  | login | DeliveryDatePayload |  |
| PUT | `/api/v1/p2p/requests/{pr_id}/project-head` | `set_project_head` | Add or change the Project Head after the requisition was raised (owner, 2026-12-01) — e.g… | login | ProjectHeadPayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/reject` | `reject_p2p_request` |  | login | P2PRequestActionPayload | P2PRequestResponse |
| POST | `/api/v1/p2p/requests/{pr_id}/submit` | `resubmit_p2p_request` | Send a draft, or a returned requisition (sent back by an approver, or | login |  | P2PRequestResponse |
| GET | `/api/v1/p2p/requests/{pr_id}/tracker` | `get_tracker` | What is happening to this requisition, for the person who raised it and the people who wo… | login |  | PrTrackerResponse |
| GET | `/api/v1/p2p/rfqs` | `list_rfqs` |  | _p2p_tab(tab=rfq, action=view); login |  | list |
| POST | `/api/v1/p2p/rfqs` | `create_rfq` | One RFQ = one requisition + one buyer + that buyer's lines. Another buyer of the same | _p2p_tab(tab=rfq, action=create); login | RFQCreate | RFQResponse |
| POST | `/api/v1/p2p/rfqs/mail-preview` | `mail_preview` | The vendor email exactly as it will go (owner, 2026-12-03): To, CC, subject, the full mes… | _p2p_tab(tab=rfq, action=create); login | MailPreviewPayload |  |
| GET | `/api/v1/p2p/rfqs/{rfq_id}` | `get_rfq` |  | _p2p_tab(tab=rfq, action=view); login |  | RFQResponse |
| PATCH | `/api/v1/p2p/rfqs/{rfq_id}` | `update_rfq` |  | _p2p_tab(tab=rfq, action=edit); login | RFQUpdate | RFQResponse |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/admin-revert-awards` | `admin_revert_awards` | Admin only (owner, 2026-12-04): revert the awards at any stage, no approval - also after … | _p2p_tab(tab=rfq, action=view); login | BackToQuotesPayload | RFQResponse |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/attachments` | `upload_rfq_attachments` |  | _p2p_tab(tab=rfq, action=edit); login | Union, list, str | list |
| DELETE | `/api/v1/p2p/rfqs/{rfq_id}/attachments/{attachment_id}` | `delete_rfq_attachment` |  | _p2p_tab(tab=rfq, action=view); login |  |  |
| PATCH | `/api/v1/p2p/rfqs/{rfq_id}/attachments/{attachment_id}` | `update_rfq_attachment_vendor` |  | _p2p_tab(tab=rfq, action=edit); login | RFQAttachmentVendorUpdate | RFQAttachmentResponse |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/attachments/{attachment_id}/content` | `get_rfq_attachment_content` | Raw bytes for in-app preview, fetched via the app-only Graph token — | _p2p_tab(tab=rfq, action=view); login |  |  |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/attachments/{attachment_id}/preview` | `preview_rfq_attachment` | Short-lived Microsoft-viewer link for the in-portal viewer, after the same checks as /con… | _p2p_tab(tab=rfq, action=view); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/awards` | `award_lines` | ME49 selection, per line, BY QUANTITY: the buyer says how much of each line goes to which… | _p2p_tab(tab=rfq, action=edit); login | QuotationAwardPayload |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/back-to-quotes` | `back_to_quotes` | Before Send to Accounts: take the awards of all vendors (or of the given quotes) back to … | _p2p_tab(tab=rfq, action=edit); login | BackToQuotesPayload | RFQResponse |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/comparison` | `quotation_comparison` |  | _p2p_tab(tab=rfq, action=view); login |  |  |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/comparison/export` | `export_comparison` |  | _p2p_tab(tab=rfq, action=export); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/handoffs/{handoff_id}/resend-mail` | `resend_handoff_mail` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/invites` | `list_invites` |  | _p2p_tab(tab=rfq, action=view); login |  |  |
| PUT | `/api/v1/p2p/rfqs/{rfq_id}/invites` | `set_invites` | While the RFQ is a draft: who gets it, the quote-by date and the note. | _p2p_tab(tab=rfq, action=edit); login | InviteSetPayload |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/invites/add` | `add_invites` | After the RFQ went out: ask more vendors (they are emailed at once). | _p2p_tab(tab=rfq, action=edit); login | InviteAddPayload |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/invites/remind` | `remind_invites` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/invites/send` | `send_pending` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/invites/{invite_id}/resend` | `resend_invite` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/line-quotations` | `list_line_quotations` |  | _p2p_tab(tab=rfq, action=view); login |  | list |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/line-quotations` | `add_line_quotation` |  | _p2p_tab(tab=rfq, action=edit); login | LineQuotationCreate | LineQuotationResponse |
| PUT | `/api/v1/p2p/rfqs/{rfq_id}/line-quotations/{vq_id}` | `replace_line_quotation` |  | _p2p_tab(tab=rfq, action=edit); login | LineQuotationCreate | LineQuotationResponse |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/line-quotations/{vq_id}/files` | `list_quote_files` |  | _p2p_tab(tab=rfq, action=view); login |  | list |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/line-quotations/{vq_id}/files` | `upload_quote_files` | The vendor's quotation (PDF from their email) on their recorded quote. | _p2p_tab(tab=rfq, action=edit); login | list | list |
| PATCH | `/api/v1/p2p/rfqs/{rfq_id}/lines` | `set_rfq_lines` | Replace the line set of a DRAFT RFQ (same rules as create). A submitted RFQ's lines only | _p2p_tab(tab=rfq, action=edit); login | RFQLinesUpdate | RFQResponse |
| PUT | `/api/v1/p2p/rfqs/{rfq_id}/notify-people` | `set_notify_people` | Replace the people copied on the RFQ (draft or already sent). On a sent RFQ the people ad… | _p2p_tab(tab=rfq, action=edit); login | RFQNotifyPeoplePayload | RFQResponse |
| PATCH | `/api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}` | `update_po_draft` |  | _p2p_tab(tab=purchase_orders, action=edit); login | P2PPurchaseOrderDraftUpdatePayload | P2PPurchaseOrderResponse |
| PATCH | `/api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}/details` | `update_po_draft_details` |  | _p2p_tab(tab=purchase_orders, action=edit); login | PODraftDetailsPayload | P2PPurchaseOrderResponse |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}/discard` | `discard_po_draft` | Discard a DRAFT PO - one returned for changes or withdrawn from approval that the buyer n… | _p2p_tab(tab=purchase_orders, action=edit); login | P2PPurchaseOrderDiscardPayload | P2PPurchaseOrderResponse |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}/document` | `upload_po_document` | The Tally PO (owner, 2026-10-27): every portal PO is also made in Tally, | _p2p_tab(tab=purchase_orders, action=edit); login | UploadFile, str | P2PPurchaseOrderResponse |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}/document/content` | `get_po_document_content` |  | _p2p_tab(tab=purchase_orders, action=view); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/po-draft/{po_id}/submit` | `submit_po_draft` | Finalizes the draft PO and sends it into PO approval — the "Purchase | _p2p_tab(tab=purchase_orders, action=submit); login |  | P2PPurchaseOrderResponse |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/reopen-requests` | `list_reopen_requests` |  | _p2p_tab(tab=rfq, action=view); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/reopen-requests` | `create_reopen_request` | Ask to take vendors back from Accounts. The RFQ's buyer (with the feature) or Accounts (E… | _p2p_tab(tab=rfq, action=view); login | ReopenRequestPayload |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/reopen-requests/{request_id}/withdraw` | `withdraw_reopen_request` |  | _p2p_tab(tab=rfq, action=view); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/select-vendor-quotation` | `select_vendor_quotation` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/send-to-accounts` | `send_to_accounts` | Hand the awarded vendors to Accounts. Under the requisition lock (no await between lock a… | _p2p_tab(tab=rfq, action=edit); login | SendToAccountsPayload | RFQSendToAccountsResponse |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/send-to-accounts/preview` | `send_to_accounts_preview` |  | _p2p_tab(tab=rfq, action=view); login |  |  |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/split-proposal` | `split_proposal` | One proposed PO per vendor from the awarded quote lines (each at the quantity awarded and… | _p2p_tab(tab=purchase_orders, action=view); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/start-commercial-evaluation` | `start_commercial_evaluation` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/start-technical-evaluation` | `start_technical_evaluation` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/submit` | `submit_rfq` | Locks the RFQ — no further edits except by an admin. Validates the | _p2p_tab(tab=rfq, action=edit); login |  | RFQResponse |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/upload-po` | `upload_po` | Upload PO on the requisition (owner, 2026-10-30): the PO is made in Tally, | _p2p_tab(tab=purchase_orders, action=create); login | UploadFile, str | P2PPurchaseOrderResponse |
| GET | `/api/v1/p2p/rfqs/{rfq_id}/vendor-quotations` | `list_vendor_quotations` | Read-only list of the quotations recorded against this RFQ (old rows and line quotations), | _p2p_tab(tab=rfq, action=view); login |  | list |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/vendor-quotations` | `add_vendor_quotation` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| PATCH | `/api/v1/p2p/rfqs/{rfq_id}/vendor-quotations/{vq_id}` | `update_vendor_quotation` |  | _p2p_tab(tab=rfq, action=edit); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/vendor-quotations/{vq_id}/commercial-evaluation` | `evaluate_commercial` |  | _p2p_tab(tab=rfq, action=view); login |  |  |
| POST | `/api/v1/p2p/rfqs/{rfq_id}/vendor-quotations/{vq_id}/technical-evaluation` | `evaluate_technical` |  | _p2p_tab(tab=rfq, action=view); login |  |  |
| POST | `/api/v1/p2p/service-entries/{entry_id}/accept` | `accept_service_entry` |  | _po_tab(action=approve); require_any_app_access(app_names=p2p\|purchase); login |  | P2PServiceEntryResponse |
| POST | `/api/v1/p2p/service-entries/{entry_id}/cancel` | `cancel_service_entry` |  | _po_tab(action=cancel); require_any_app_access(app_names=p2p\|purchase); login | P2PServiceEntryCancelPayload | P2PServiceEntryResponse |
| GET | `/api/v1/p2p/tally-po-import/{po_id}/document/content` | `get_tally_po_document` |  | login |  |  |
| GET | `/api/v1/p2p/vendor-duplicates` | `vendor_duplicates` |  | require_tab_access(module=p2p, subtab=vendors); login |  |  |
| GET | `/api/v1/p2p/vendor-returns` | `list_vendor_returns` |  | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login |  | list |
| POST | `/api/v1/p2p/vendor-returns` | `create_vendor_return` |  | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login | P2PVendorReturnCreate | P2PVendorReturnResponse |
| GET | `/api/v1/p2p/vendor-returns/{rtv_id}` | `get_vendor_return` |  | _grn_tab(action=view); require_any_app_access(app_names=purchase\|store); login |  | P2PVendorReturnResponse |
| GET | `/api/v1/p2p/vendors` | `list_vendors` |  | _lookup; login |  |  |
| POST | `/api/v1/p2p/vendors` | `create_vendor` |  | require_tab_action(module=p2p, subtab=vendors, action=create); login | VendorPayload |  |
| GET | `/api/v1/p2p/vendors/export` | `export_vendors` |  | require_tab_action(module=p2p, subtab=vendors, action=export); login |  |  |
| GET | `/api/v1/p2p/vendors/for-item` | `vendors_for_item` | Active vendors with an info record (catalog line linked to the Item | _lookup; login |  |  |
| POST | `/api/v1/p2p/vendors/import` | `import_vendors` | Adds new vendors; a row whose company name (or GSTIN) is already in the | require_tab_action(module=p2p, subtab=vendors, action=import); login | UploadFile |  |
| GET | `/api/v1/p2p/vendors/import/template` | `vendor_import_template` |  | require_tab_action(module=p2p, subtab=vendors, action=import); login |  |  |
| GET | `/api/v1/p2p/vendors/meta` | `vendor_meta` |  | _lookup; login |  |  |
| DELETE | `/api/v1/p2p/vendors/{vendor_id}` | `delete_vendor` | Delete a vendor that no document uses yet (e.g. created by mistake or a | require_tab_action(module=p2p, subtab=vendors, action=view); login |  |  |
| GET | `/api/v1/p2p/vendors/{vendor_id}` | `get_vendor` |  | _lookup; login |  |  |
| PATCH | `/api/v1/p2p/vendors/{vendor_id}` | `update_vendor` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login | VendorPayload |  |
| GET | `/api/v1/p2p/vendors/{vendor_id}/catalog` | `list_catalog` |  | _lookup; login |  |  |
| POST | `/api/v1/p2p/vendors/{vendor_id}/catalog` | `add_catalog_item` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login | CatalogItemPayload |  |
| GET | `/api/v1/p2p/vendors/{vendor_id}/catalog/export` | `export_catalog` |  | require_tab_action(module=p2p, subtab=vendors, action=export); login |  |  |
| POST | `/api/v1/p2p/vendors/{vendor_id}/catalog/import` | `import_catalog` | Adds the vendor's items; an item with the same name + part code is updated in place (new … | require_tab_action(module=p2p, subtab=vendors, action=import); login | UploadFile |  |
| GET | `/api/v1/p2p/vendors/{vendor_id}/catalog/template` | `catalog_template` |  | require_tab_action(module=p2p, subtab=vendors, action=import); login |  |  |
| DELETE | `/api/v1/p2p/vendors/{vendor_id}/catalog/{item_id}` | `delete_catalog_item` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login |  |  |
| PATCH | `/api/v1/p2p/vendors/{vendor_id}/catalog/{item_id}` | `update_catalog_item` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login | CatalogItemPayload |  |
| GET | `/api/v1/p2p/vendors/{vendor_id}/documents` | `list_documents` |  | require_tab_action(module=p2p, subtab=vendors, action=view); login |  |  |
| POST | `/api/v1/p2p/vendors/{vendor_id}/documents` | `upload_documents` |  | require_tab_action(module=p2p, subtab=vendors, action=edit); login | list, str |  |
| DELETE | `/api/v1/p2p/vendors/{vendor_id}/documents/{doc_id}` | `delete_document` |  | _lookup; login |  |  |
| GET | `/api/v1/p2p/vendors/{vendor_id}/documents/{doc_id}/content` | `document_content` |  | require_tab_action(module=p2p, subtab=vendors, action=view); login |  |  |
