# Requirement - PO Desk merged into Purchase Orders (2026-11-27)

Owner's words: Purchase Orders par Approvals tab nahi chahiye. Tracking ki jagah ek "All POs" list ho jisme saare POs dikhe, aur status se pata chale ki kaunsa approved hai, kaunsa rejected, aur GRN hua ya nahi. PO par click karte hi full PO detail khule. RFQ se "Send to Accounts" se PO create aur submit ho. PO Desk ka alag tab nahi chahiye; Accounts team ko Purchase Orders ka access de do.

Core flow: Store/Purchase (PR -> RFQ -> Send to Accounts -> PO (Tally upload) -> approval -> Move to GRN -> Store GRN).

## Decisions (owner, AskUserQuestion)
- The other session's uncommitted PO Desk work (run 2026-11-26-rfq-accounts-po-desk) may be changed; that session is closed.
- Clicking a row opens the full PO detail (not the PR page).
- The "Before PO" tab stays as its own tab.

## Decisions (Manager, ERP standard)
- Purchase Orders gets two tabs: All POs (default) and Before PO. The Approvals tab is removed; PO approvals happen in My Approvals (central engine) and on the PR page.
- All POs = the tracking list plus a row for every vendor sent to Accounts that has no PO yet (stage "Awaiting PO"). New stages: "rejected" and "returned" are split out of "cancelled".
- Permission module po_desk is removed. Its routes are gated on Procurement > Purchase Orders: view = view, papers check and Upload PO = create, Move to GRN and Close = edit. Feature po_desk.documents becomes purchase_orders.documents; prices uses purchase_orders.prices. Old grants are mapped through LEGACY_GRANT_RENAMES "p2p:po_desk:" -> "p2p:purchase_orders:".
- Read access to a handed-off PR/RFQ (access.py) is given to holders of purchase_orders:create (the people who make the PO), not to every PO viewer.
- Backend URL paths /p2p/po-desk/* are kept (internal, not user-visible); the user-visible words "PO desk" become "Accounts".
- The settings list "PO desk users" is kept as "Accounts users (make the PO)" (notification recipients + record_field data scope) and moves to the Purchase Orders tab settings.
