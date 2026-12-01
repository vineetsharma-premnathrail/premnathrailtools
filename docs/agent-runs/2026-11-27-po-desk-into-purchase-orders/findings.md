# Findings - review wave 1 (security, reviewer)

| ID | Source | Severity | Finding | Status |
|---|---|---|---|---|
| H1 / MAJOR2 | security + reviewer | High | Existing prod Purchaser / Purchase Head roles still hold purchase_orders create/edit/submit, so every buyer can do Accounts' work (papers check, Upload PO, Close write-off) for vendors they did not choose | Owner decision 2026-11-27: owner fixes the buyer roles in the Role editor after deploy; no data migration. Fresh-install Purchaser preset is view-only. Risk accepted until the roles are edited |
| MAJOR1 | reviewer | Major | Rejected PO counted as live in UploadPODialog / PrTracker after the stage split | fixed (wave 2) |
| M1 | security | Medium | Move to GRN / Close skipped data scope for any Edit holder on Accounts POs | fixed (wave 2) |
| M2 | security | Medium | purchase_orders.documents (vendor bank proof) inherited from tab View | fixed: explicit-only |
| L1 | security | Low | Accounts Upload PO lacked submit + po_document create checks | fixed (wave 2) |
| L2 | security | Low | Move to GRN had no chose-vendor SoD check | fixed (wave 2) |
| L3 | security | Low | No static SoD rule pairing vendor award with PO creation | open, follow-up |
| L4 | security | Low | LEGACY_GRANT_RENAMES only used by an old migration, not at runtime | harmless; local dev role must be re-saved |
| L5 | security | Low | _desk_pos read pass when there is no request method | fixed (wave 2) |
| MINOR1-4 | reviewer | Minor | stale allowlist text, "Cancelled" for rejected, dead tours, po_status type | fixed (wave 2) |
| verify-2 | reviewer | - | Accounts role lacked GRN view for the Receipts tab | fixed: store:grn:view in Accounts preset + UI message |
