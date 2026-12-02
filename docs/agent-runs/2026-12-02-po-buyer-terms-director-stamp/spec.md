# Spec - PO buyer terms step, return reasons, Director stamp and signature

Source: architecture-agent report (2026-12-02), saved by the Manager. Decisions on its open questions are at the end.

## 1. Current flow
- Accounts' upload: routes/po_desk.py:134 -> rfq._perform_upload (routes/rfq.py:1229); PO built :1274, Tally file :1300, approval starts :1301 (_send_po_for_approval :1803 -> approvals.submit_po :641); buyer told :1321 (po_desk.tell_buyer_po_uploaded :280); approval emails queued :1334.
- Buyer's older upload: rfq.upload_po :1184 (RFQs with stage IS NULL), same _perform_upload with desk=False.
- Return today: engine.decide (approval_engine.py:881) carries a comment only; approvals._split_po_decided :304 puts the PO back to draft and bells "back in draft with its buyer".
- Resubmit today: POST /rfq/{rfq}/po-draft/{po}/document (:1608) replaces the file; submit_po_draft (:1691) sends again; ensure_po_worker (:147) limits Accounts POs to Create-on-Purchase-Orders holders.
- Return is offered only in ApprovalPanel.tsx:113; approval email has Approve / Reject only.

## 2. New stage
- PO stays status='draft'; new column p2p_purchase_orders.waiting_on: 'buyer_terms' | 'accounts_reupload' | NULL.
- po_tracking STAGES: buyer_terms = "Waiting for buyer's terms", reupload = "Returned - Accounts to upload a corrected Tally PO"; stage_of reads waiting_on before 'returned'.
- rfq_handoff STATE_ORDER: awaiting_po, reupload, draft, buyer_terms, in_approval, ...; both map to RFQ stage po_uploaded. po_desk.queue counts gain the keys.
- po_terms.is_approved becomes an allow-list (RELEASED_STAGES + 'approved') so the new stages never open Send to vendor.

## 3. Buyer step
- _perform_upload(desk=True): no approval submit / emails; sets waiting_on='buyer_terms'; rollup + recompute; tells the buyer.
- Notification: reuse p2p_po_desk_uploaded, relabel "PO uploaded - add the terms pages", kind assignment. Purchase head bell p2p_po_terms_waiting_head only when the PO has no buyer (decision Q2).
- Buyer of an Accounts PO: rfq.buyer_id -> handoff.sent_by_id -> rfq.created_by_id; never po.created_by_id.
- POST /p2p/purchase-orders/{id}/terms/submit (TermsPayload): scope check; may_edit_terms = PO's buyer (is_purchaser) or can_work_all_lines or admin, never Accounts; lock_pr + re-read PO for update; require draft and waiting_on='buyer_terms' (Accounts PO); freeze all fields/sections in terms_pages + submitted_at/by; set terms_submitted_at/_by_id; clear waiting_on; _send_po_for_approval; commit; queue emails.
- submit_po excludes the uploader (document_uploaded_by_id, created_by_id) from approving.
- PUT /terms: same may-edit rule + same state rule, else 409 "Terms of PO X are locked - it is {stage}. What the approvers approve is what goes to the vendor."
- GET terms/PDF/vendor mail keep may_work (incl. Accounts); a PO maker skips the requisition data-scope check for an Accounts PO; pr_lines.can_work_terms uses the same function (fixes the tracker mismatch).
- GET /terms adds can_edit, can_submit, waiting_on, locked_reason, terms_submitted_at, terms_submitted_by_name.
- submit_po_draft refuses Accounts POs (409, "its buyer sends it for approval from 'Add terms pages'").

## 4. Return reasons
- Engine: TransactionType.return_reasons {key: (label, help)}; decide(..., reason_code); return without a valid code on a type with reasons -> 422 with the choices; stored on approval_requests.return_reason; audit line carries the label; DecisionPayload.reason_code; request_out adds return_reasons[], return_reason, return_reason_label.
- PO type: po_mistake ("PO mistake - Accounts upload a corrected Tally PO"), pr_mistake ("PR mistake - the buyer fixes and resubmits, same Tally PO").
- Accounts PO after return: po_mistake -> waiting_on='accounts_reupload', Accounts assignment bell p2p_po_desk_reupload, buyer info bell; re-upload via /document keeps the PO number, replaces external_ref + file (old file stays in the audit trail); then waiting_on='buyer_terms' and the buyer is told. pr_mistake / buyer withdraw / no reason -> waiting_on='buyer_terms', terms unlocked, buyer + requester bells with the reason.
- Buyer-uploaded (legacy) POs: reason recorded only.

## 5. Prefill
- Payment terms: awarded quote payment_terms -> RFQ payment_terms -> blank. Delivery: handoff delivery_days -> "Within N days of the PO date (by dd/mm/yyyy)", else expected delivery.

## 6. Stamp + signature
- New table company_stamps; GET/PUT/DELETE /organization/company/stamp (same gate as partner signatures, security alert + audit); reuse clean_signature with what=.
- pdf_signature.compose_signoff(stamp, signature) -> one block; stamp_pdf(..., pages='all', caption='Approved by <name>, <dd/mm/yyyy>') after final approval only (approving_partner()); missing image -> print what exists + note.
- Tally pages: settings x/y/width; remove po_sign_page and po_sign_caption (always all pages, caption on).
- Terms pages: build_docx always reserves a ~35 mm band above the footer; after approval the block is drawn at terms_signoff_spot().
- po_terms.final_pdf(db, po, user, with_terms) used by rfq.get_po_document_content and merged_pdf.

## 7. Partner -> Director wording
- Labels only (~143 frontend / ~131 backend hits). BLOCKED: is_director already exists ("Any Director" approver rule). Waits for the owner.

## 8. Migration (one file, down_revision a7c9e1b3d5f2, idempotent guards)
- p2p_purchase_orders.waiting_on String(20) null + index; terms_submitted_at timestamptz null; terms_submitted_by_id int FK users SET NULL null.
- approval_requests.return_reason String(30) null.
- company_stamps: id, company_id FK companies CASCADE unique, image_png LargeBinary not null, width_px/height_px int not null, original_filename String(255), uploaded_by_id FK users SET NULL, uploaded_at timestamptz not null.
- Backfill: store_release_required AND status='draft' -> waiting_on='buyer_terms'; in-approval/approved POs untouched.

## 9. Ownership
- database-agent: the migration, p2p/models/purchase_order.py, organization/models/approval.py, organization/models/company_stamp.py (new).
- backend-agent: approval_engine.py, organization/routes/workflows.py, p2p approvals.py, routes/rfq.py, routes/po_desk.py, po_desk.py, rfq_handoff.py, po_tracking.py, po_terms.py, routes/po_terms.py, po_signature.py, settings.py, routes/pr_lines.py, schemas/purchase_order.py, utils/pdf_signature.py, organization/routes/company.py, tests.
- frontend-agent: ApprovalPanel.tsx, PoTermsDialog.tsx, PoVendorActions.tsx, PoDeskUploadDialog.tsx, POTrackingList/Detail, PrTracker, CompanyPartnersPanel.tsx, tours.
- Manager: main.py, alembic/env.py, core/events/direct_supply_finance.py, lib/api.ts, types/index.ts.

## 10. Tests
Breaking: test_desk_upload_makes_the_po...goes_into_approval, test_desk_upload_tells_the_buyer..., test_partner_signature (page/caption settings).
New: test_desk_upload_waits_for_buyer_terms_not_approval, test_terms_submit_by_buyer_starts_approval_and_freezes_terms, test_accounts_cannot_edit_or_submit_terms, test_terms_locked_in_approval_and_after, test_return_needs_reason_for_po_type, test_po_mistake_return_goes_to_accounts_then_buyer, test_pr_mistake_return_back_to_buyer_same_file, test_withdraw_unlocks_terms, test_submit_po_draft_refuses_desk_po, test_send_to_vendor_refused_in_new_stages, test_uploader_excluded_from_po_approval, test_stamp_block_on_every_tally_and_terms_page_only_after_approval, test_backfill_leaves_issued_pos_alone, test_prefill_payment_from_quote_delivery_from_days.

## Manager decisions on the open questions
1. Partner -> Director naming clash: ASKED the owner; item 7 waits.
2. Purchase head bell only when the PO has no buyer (the head can still act on any PO).
3. Terms stay locked after approval (owner: no change after Save).
4. Legacy buyer-upload path keeps going straight to approval.
5. Accounts' upload keeps its submit tick requirement.
6. Mobile app generic PO return: check before release (release-gate item).
