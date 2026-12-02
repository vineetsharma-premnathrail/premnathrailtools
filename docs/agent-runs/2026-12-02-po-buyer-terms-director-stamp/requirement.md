# Requirement - PO buyer terms step, return reasons, Director stamp and signature

Date: 2026-12-02. Size: L. Core-flow position: Store/Purchase (Procurement: RFQ -> Accounts upload the Tally PO -> buyer terms -> PO approval -> send to vendor).

## Business requirement (owner's words, restated)

1. **Buyer terms step before PO approval.** When Accounts upload the Tally PO it no longer goes for approval at once. It waits for the buyer:
   - the buyer is notified ("PO-xxxx uploaded - add the terms pages");
   - the buyer opens the PO, clicks "Add terms pages", edits the two terms pages (page 2 commercial terms, page 3 terms) in the existing PO terms popup;
   - Save = the terms are stored, the Tally PO + the two terms pages form the PO document, and the PO goes for approval automatically.
   - If the buyer is away, the Purchase head may do this step.
   - No reminder for now.
2. **Terms are locked once the PO is submitted** (in approval and after approval). What the approvers approved is what goes to the vendor; any change goes back through approval.
3. **Return with a reason.** An approver returning a PO picks one reason:
   - **PO mistake** (the Tally PO itself is wrong - price, quantity, vendor, number): back to Accounts to re-upload the Tally PO, then back to the buyer for terms, then approval again.
   - **PR mistake** (the requisition side is wrong, e.g. Project Head): no re-upload; the requisition is fixed, the buyer may adjust terms, and the PO is resubmitted for approval.
   - Both cases: approval starts again.
4. **Prefill** (Manager decision, owner did not know): Payment terms from the awarded vendor quote; Delivery period from the buyer's delivery days (PO date + days); everything else from the Settings template; all editable before Save.
5. **Company "approved" stamp + Director signature on every page.**
   - New upload in Organization > Info: the company stamp image (once for the company).
   - After the PO's final approval, every page of the final PO - all Tally PO pages AND both terms pages - shows the company stamp and the signature of the Director who gave the final approval, together in one spot, with "Approved by <Director>, <date>" under it.
   - Before final approval: no stamp, no signature.
   - Tally PO pages: position from Procurement > Settings (existing po_signature settings). Terms pages: the portal's own fixed sign-off spot.
6. **"Partner" is "Director" in every user-visible text** (approval step "Partner (final approval)", settings "Partner signature on the PO", Organization > Info > Partners, "any one Partner approves", etc.). Wording only; the is_partner flag / final-approver rule stays.

## Earlier open items carried in (decided by the Manager, default)
- Send to vendor: keep the rule (PO's buyer, Purchase head, Accounts with Create/Edit on POs, admin); fix the requisition tracker so it does not offer the actions to a viewer the terms endpoint refuses (data scope mismatch for Accounts).
- Delivery costs: owner has not answered - out of scope for this run.

## Inherited, uncommitted work taken over (other session idle since 2026-12-01 18:45)
- backend/alembic/versions/a7c9e1b3d5f2_partner_signatures.py (current alembic head)
- backend/app/modules/organization/models/partner_signature.py
- backend/app/modules/p2p/po_signature.py, backend/app/utils/pdf_signature.py, backend/app/tests/test_partner_signature.py
- edits in organization/routes/company.py, p2p/po_terms.py, p2p/routes/po_terms.py, p2p/settings.py, rfq.py, CompanyPartnersPanel.tsx, PoVendorActions.tsx, api.ts, orgInfoView tour.

## Files modified before launch by this session (my own earlier work today, safe to extend)
frontend p2p pages/components listed in git status; backend pr_lines.py, rfq.py (late delivery clause line).
