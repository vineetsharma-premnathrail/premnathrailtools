---
doc_id: ERP-MOD-PUR-001
title: Purchase (service-request linked requisitions): overview
category: Module
status: Deprecated
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers
last_verified: 2026-11-25
review_cycle: On change
---

# Purchase: overview (Deprecated)

**Deprecated. Replaced by [Procurement (P2P) overview](../p2p/overview.md).** The vendor side is covered by [Vendor master](../vendor/overview.md).

## 1. Why this document is deprecated
The earlier text (2026-08-29) described a separate backend module `purchase` with `PurchaseRequisition` and `PurchaseRequisitionItem`, reachable only through the service request action "raise PR", and with its own routes under `/purchase/requisitions`. Checked on 2026-11-25:
- There is no folder `backend/app/modules/purchase/`. The module was removed (the P2P model file records this).
- A requisition raised from a service request is now an ordinary requisition row in `p2p_requests`, created by `POST /erp/service-requests/{id}/raise-pr` in the service-request routes. It is created already `approved` (no PR approval), its lines are routed by the stock check, and it then follows the normal Procurement flow: RFQ, quotes, award, PO upload, PO approval, GRN. The service request keeps the requisition number and status on its Materials tab.
- `purchase` survives only as a module access key: `require_any_app_access("purchase", ...)` appears in some Procurement and Store routes, and the Users page shows "Purchase Team" under Procurement. It is an access level, not a separate area with its own screens.
- The statement that `purchase` has no vendor master, PO document, receiving or invoice tracking no longer applies: all of that is in Procurement and Finance.

## 2. Where to read now
| Topic | Document |
|---|---|
| Requisition, RFQ, PO, receiving | [Procurement overview](../p2p/overview.md), [requirements](../p2p/requirements.md), [workflows](../p2p/workflows.md), [inputs and outputs](../p2p/io.md) |
| Requisition raised from a service request | [Procurement workflows](../p2p/workflows.md) (section 2.1 and 2.3), [Service and commissioning overview](../service-commissioning/overview.md) |
| Vendors | [Vendor master](../vendor/overview.md) |

## Open points
- verify: whether the `purchase` access key should be renamed or merged into the Procurement tab ticks (owner decision; not a documentation change).
- Proposal: keep this file only as a pointer, or delete the folder once links to it are removed (the documentation standard forbids deleting files; reported to the owner).

## Related documents
- [Procurement overview](../p2p/overview.md) · [Vendor master](../vendor/overview.md)
