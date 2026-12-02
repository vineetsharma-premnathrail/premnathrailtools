# Findings

## Security review (security-agent)
No Critical / High.
- M1 po_terms.py:477-491 terms_pdf.put() writes a stale terms_pages dict back after the SharePoint upload -> can overwrite frozen terms. FIX: re-read FOR UPDATE and set only the docx item key.
- M2 routes/rfq.py:1636-1658 upload_po_document checks draft before the await, attaches after with no lock/re-check. FIX: lock_pr + re-read PO with_for_update + re-check status/waiting_on after the upload.
- M3 po_signature/po_terms.final_pdf stamp any current Tally file of an approved PO. FIX: store sha256 of the Tally PDF at terms submit (frozen with the terms); refuse to stamp on mismatch with a plain reason.
- M4 SoD "chooser cannot do Accounts steps" removed - OWNER DECISION 2026-12-01 ("the tick decides; the buyer who chose the vendor may check papers and upload too", memory project_permission_tick_decides / feature permissions). Not changed; reported to the owner.
- L1 routes/po_terms.py:70 data-scope skip for PO makers also covers POST vendor-mail. FIX: skip only for GET.
- L2 routes/po_terms.py:134-147 PUT terms not locked vs submit. FIX: lock_pr + FOR UPDATE + re-check.
- L3 approvals.py:739 the PO's buyer not excluded from approving. FIX: add po_buyer_id to excluded ids.
- L4 po_signature.py:62-77 approving Director picked by current is_partner. FIX: filter by the step's stage rule / record the signing Director at final approval.
- L5 company.py:347 GET /stamp image on Directors view. FIX: require edit for the image; info stays on view.
- L6 pdf_signature.py:33 pixel limit global + large decode; stamping sync in async routes. FIX: check img.size before load (25 MP), no global change; run_in_threadpool for stamping/merging.
- verify: buyers need View on Purchase Orders for the terms gate (default_access gives buyers PO view - check); re-date any time = owner decision 2026-12-02; wording sweep running (owner answered the naming question).
