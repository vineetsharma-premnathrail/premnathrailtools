# Final report - PO Desk merged into Purchase Orders (2026-11-27)

Status: built, reviewed, fixed. NOT committed, NOT pushed. NOT seen live (Playwright check pending owner sign-in).

## Outcome
- Procurement > Purchase Orders: tabs All POs (default) + Before PO. Approvals tab removed (My Approvals). PO Desk page, nav tab and permission module removed.
- All POs: every PO + one "Awaiting PO (with Accounts)" row per vendor sent from the RFQ without a PO; stages split rejected / returned from cancelled; status shows sent to store / GRN done.
- PO row -> side detail (Items, Receipts, Approval, Documents, Timeline) + Accounts tab (Move to GRN, Close, reopen). Awaiting row -> /dashboard/p2p/purchase-orders/sent/<ref>.
- Permissions: Purchase Orders tick only (view; create+submit+po_document create = papers + Upload PO; edit = Move to GRN / Close). Vendor papers = explicit feature purchase_orders.documents. Purchaser preset view-only; Accounts preset adds store:grn:view.

## Checks
- backend: 204 targeted + 1131 wider p2p/store tests passed; ruff F821 py312 clean; alembic heads = 1 (no new migration).
- frontend: tsc clean; test:ui 0 errors.
- security + reviewer: findings in findings.md, all fixed except H1 (owner risk-accept: owner edits prod buyer roles) and L3 (follow-up).

## Owner actions
- After deploy: Role editor - remove Purchase Orders Create/Edit/Submit from buyer roles (Purchaser, Purchase Head); give the Accounts role Purchase Orders view/create/edit/submit + PO document create + Vendor papers + Store > GRN view.
- Local dev DB: the old "PO Desk (Accounts)" role holds dead p2p:po_desk keys - re-save it.
- Note: the whole RFQ -> Send to Accounts feature (run 2026-11-26) is uncommitted and ships with this change.
