# Requirement - RFQ CC, Send to Accounts, PO Desk, backward flow, purchase tracking Excel

Date: 2026-11-26. Size: **L** (Procurement + Accounts vendor documents, approvals, permissions, one migration).
Core-flow position: Store/Purchase (Procurement) -> Finance (Accounts makes the PO) -> Store (GRN).

## Request (owner, business words)
1. **RFQ CC** - when the RFQ is sent, the buyer can add CC users (like PR "Notify people"); they get told about the RFQ along with the vendors.
2. **Send to Accounts** - after vendor selection the buyer sends the RFQ to the Accounts team. Accounts users get mail + bell/Teams: "create and upload the PO for this vendor". If the vendor is new, the buyer shares vendor files (GST certificate, bank copy / cancelled cheque, others) and they go with the mail.
3. **Accounts uploads the PO** - PO number, PDF, details; then "move to GRN" or "close PO".
4. **Backward** - from the PO back to the RFQ to select the vendor again; needs approval by Accounts AND the buyer. Vendor selection itself can also go back.
5. **Purchase tracking Excel** - full trace per item: PR no., requester, project, items, approvers, status, buyer, RFQ yes/no, vendor, rate per item, PO no., PO uploaded yes/no, GRN yes/no.

## Decisions taken (owner said "jo aapko thik lagta hai karo")
- PO approval stays (PO approvers -> any one Partner) after Accounts uploads; released PO -> GRN.
- "Move to GRN" (release to store) and "Close PO" (done / short-close balance with reason) are two separate actions.
- RFQ CC users get a separate internal mail + bell/Teams; they are NOT put on the vendor's email (vendor would see internal addresses / reply-all).
- Accounts team = a Procurement setting "PO desk users" (Settings gear), not a hardcoded department.
- Vendor files are stored on the vendor master (`vendor_documents`), shared per RFQ by reference. New vendor (no PO yet) = GST certificate + bank proof mandatory before Send to Accounts.
- Backward inside selection (before Send to Accounts) = no approval. Backward after Send to Accounts / PO = central approval engine workflow "RFQ reopen": PO desk user + RFQ buyer. Blocked once any GRN or vendor invoice exists on that PO (balance only via short close).
- Excel grain = one row per PR line x PO (lines without RFQ/PO also appear). Data scope + price-visibility masking apply.

## Files already modified at launch (protected - do not stage / revert)
238 entries in `git status` at launch (other sessions). Procurement-relevant ones: `docs/02-modules/p2p/overview.md`, `docs/02-modules/purchase/overview.md`, untracked `docs/02-modules/p2p/{io,requirements,workflows}.md`, store routes/items.py, material_issues.py. No p2p backend/frontend source file was modified at launch.

Alembic head at launch: `f4b8d2a6c0e1`.
