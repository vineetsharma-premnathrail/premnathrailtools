---
doc_id: ERP-MOD-P2P-001
title: Procurement (P2P): overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Procurement (P2P): overview

Replaces the earlier overview of 2026-10-07. That text described the older approval matrix, RFQ vendor tiers, technical and commercial evaluation and a legacy "create PO" route. Removed: the header-level technical and commercial evaluation steps (their routes answer 410) and the legacy `create-po` route. Changed: approvers now come from the approval engine. Still present: L1 to L4 vendor tiers on RFQ quote-file attachments (`vendor_tier` is validated against `RFQ_VENDOR_TIERS` in `rfq.py`); they sit beside the newer emailed invites and line quotes. This document describes the code as verified on 2026-11-26.

## 1. Purpose and place in the business flow
Procurement is the Store/Purchase step of the core flow: Customer > BD > R&D > Design/EHP > BOM > **Store/Purchase** > Production > QC > Dispatch > Commissioning > Machine > Service > Finance. Every purchase starts as a purchase requisition (PR, table `p2p_requests`) and ends with goods in store (or a service accepted) and a vendor invoice matched in Finance.

```mermaid
flowchart LR
  PR[Requisition] --> AP[PR approval] --> ST[Stock check] --> RFQ[RFQ per buyer] --> Q[Quotes and comparison]
  Q --> AW[Award by quantity] --> UP[Upload PO with Tally number and prices] --> PA[PO approval]
  PA --> GRN[GRN or service entry] --> INV[Invoice match in Finance]
```
Figure 1: Procurement pipeline. Text equivalent: the step table in [workflows](workflows.md) section 2.

The old separate `purchase` and `vendor` backend modules no longer exist (no folders under `backend/app/modules/`). Their documents are now [purchase](../purchase/overview.md) (deprecated) and [vendor](../vendor/overview.md) (the shared vendor master, now served by Procurement and Finance).

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Requisition with purpose, lines carrying the Item Master id, per-line buyer, notify list, drafts, edit until an RFQ exists | PO creation inside the portal: the PO is made in Tally and uploaded (owner decision 2026-10-30) |
| Stock check and issue from store stock; auto-routing of lines | Vendor invoice entry and 3-way match (Finance, see [finance](../finance/overview.md)) |
| RFQ per requisition and buyer, emailed or by quote files, line quotes, comparison, award by quantity | Technical/commercial evaluation steps (routes answer 410, replaced by line quotes and comparison) |
| PO upload, PO approval, return for changes, discard, amendments with re-release | Payment (Finance) |
| GRN, before-PO receipt, reversal, return to vendor, service entries, landed cost | Stock valuation and posting rules (Store) |
| Short-close (line and requisition), close, cancel | Buyer routing by Item Master category: built but switched off, see section 9 |
| PO tracking, open items, PO history, M.I.S report, item rates and price history, requester tracker, My Lines | Vendor qualification workflow (Quality module, supplier quality) |

## 3. Screens and navigation
Tabs come from `frontend/src/components/p2p/P2PNav.tsx`. Settings is the gear next to the bell.
| Tab / screen | Purpose | Main actions |
|---|---|---|
| Purchase Requisitions (`/dashboard/p2p`) | List with segments Waiting for me, Approved, Rejected, All; PR detail | New requisition, Approve, Reject, Submit for Approval, Resubmit for Approval, Cancel Requisition, Raise RFQ, Upload PO, Close, short-close, Issue from stock, Assign buyer, tracker |
| My Lines | Buyer worklist: lines to quote, order or chase | Filter by state, urgent, overdue; open RFQ or requisition |
| Vendors | Shared vendor master, documents, catalog | Add, edit, import, export, delete unused vendor, upload documents, catalog lines |
| R.F.Q | RFQ list, RFQ page, quotations, comparison | Create RFQ, invite vendors by email, record quotes, award, split-proposal |
| Purchase Orders | Views Before PO, Approvals, Tracking; PO detail | Receive-pending list, PO approve or reject, amendments, delivery costs, service entries, history |
| Item Rates | Saved vendor rate per item, approved vendors, price history | Add or edit rate, link older catalog line to an item |
| M.I.S Report | Procurement summary and Excel export | View, export |
| Settings (gear) | Purpose rules, company terms, RFQ switches | Edit and reset |

GRN, return to vendor and goods-receipt print pages live under Store (`dashboard/store/grn`) but their API is in this module (`/p2p/goods-receipts`, `/p2p/vendor-returns`).

## 4. Roles and access
Permission ids follow `module:tab:action`; the full catalogue is in [Permissions](../../12-reference/permissions.md) (section Procurement `p2p`). The matrix tick alone decides authority (owner decision 2026-11-14, tests `test_p2p_tick_decides.py`).
| Role / grant | Can do | Data scope |
|---|---|---|
| `p2p:purchase_requisitions` view, create, edit, submit, cancel | Raise, edit, submit and cancel requisitions | Own requisitions (requester); department or all as set in the role |
| `p2p:purchase_requisitions:buyer` | Assign or change a buyer | Within the role's assign-to rule |
| `p2p:purchase_requisitions:fulfilment` | Stock check and issue from stock (only the named Store Manager or an admin may issue, see BR-P2P-010) | PR scope |
| `p2p:purchase_requisitions:all_lines` (purchase head) | See and work every buyer's lines, reassign a line, short-close another buyer's line | All lines |
| `p2p:purchase_desk` view plus `rfq:create` | Counts as a buyer: sees every buyer's lines and POs, may claim an unassigned line | Same view as the purchase head; working another buyer's line still needs `all_lines` edit |
| `p2p:rfq` view, create, edit, export; features `vendor_quotes`, `comparison`, `award` | RFQ, quotes, comparison, award | RFQ: own or the RFQ's buyer |
| `p2p:purchase_orders` view, create, edit, submit, approve, cancel; features `amendments`, `delivery_costs`, `service_entries`, `po_document`, `link_item`, `history` | PO upload, send, amend, cost, service entries | PO: own (who drafted) or the RFQ's buyer |
| `p2p:vendors` view, create, edit, delete, export, import; features `documents`, `catalog`, `info_records` (Item Rates tab) | Vendor master and item rates | All vendors (shared master) |
| `p2p:settings` view, edit | Procurement settings | n/a |
| `store:grn` and feature `inspection`, `reverse`, `return_to_vendor` | GRN, inspection, reversal, return to vendor | Store plant access |
| Price switches `prices` on requisitions, RFQ, purchase orders, vendors | Off blanks unit prices and values on screen and in exports | n/a |
| Admin | Always passes tab checks; cannot decide approvals by being admin (see platform) | All |

Approvers always see what they approve, and people on a requisition's Notify list may open it read-only (`backend/app/modules/p2p/access.py`).

## 5. Approvals
Facts from [Approval types](../../12-reference/approval-types.md), verified in `backend/app/modules/p2p/approvals.py` and `po_amendments.py`. All workflows start switched off; an admin switches each on in Organization > Approval workflows. With a workflow off, a submitted requisition is approved at once.
| Document type | Approver rule | Setting that controls it |
|---|---|---|
| `p2p.purchase_requisition` | Stages in the workflow; default seeded from the old Procurement settings "PR approvers" (all must approve); static default "PR approvers" (permission `p2p:purchase_requisitions:approve`). Self-approval allowed, approvers need not be distinct. Comment mandatory on approve. Stage conditions can test estimated value, unpriced lines, project type, purpose, category, priority, requirement type, requester's department, and a "Project head" picked on the form | Organization > Approval workflows |
| `p2p.purchase_order` | Static default (what "Reset to default" gives): one stage, "Partner (final approval)" (any one Partner). The two-level form (every "PO approvers" person, then a Partner) exists only where `seed_workflows` copied old Settings approver values into a stored workflow. Self-approval not allowed, approvers must be distinct. Conditions: PO value, quantity above requisition, vendor not lowest quote (L1), single or limited quotation, vendor, requisition fields | Same screen |
| `p2p.po_amendment` | Seeded from the PO workflow stages, default Partner (final approval) | Same screen |
Approvers decide through the central Approvals page or the compatibility endpoints `/p2p/requests/{id}/approve`, `/approve-po`, `/reject`. Outcomes: approved, rejected, returned for changes, withdrawn.

Approvers fixed in Settings: this was true from 2026-10-07 to 2026-10-08. Since 2026-10-08 the Procurement settings page no longer shows or edits approvers; the old values stay in `module_settings` only as the seed for the two workflows (`seed_workflows`). See open point OP-1.

## 6. Data
Numbering (`backend/app/modules/p2p/service.py`, Postgres advisory lock per prefix, series run per year):
| Document | Format |
|---|---|
| Requisition | `P2P-YYYY-NNNN`; category-based ones raised from Service or Maintenance `P2P-<CAT>-YYYY-NNNN` |
| RFQ / PO number | `RFQ-YYYY-NNNN`; PO number is the portal number `PO-YYYY-NNNN`, plus the Tally PO number stored as `external_ref` (unique) |
| GRN / Return to vendor / Service entry sheet | `GRN-YYYY-NNNN`, `RTV-YYYY-NNNN`, `SES-YYYY-NNNN` |
| Before-PO receipt | `BPO-YYYY-NNNN` (Store table) |
| Vendor code | `V-NNNN` |

Main tables (purpose only; columns in [Database dictionary: p2p](../../12-reference/database/p2p.md)):
| Table | Purpose |
|---|---|
| `p2p_requests`, `p2p_request_items`, `p2p_request_attachments`, `p2p_request_notify_users` | Requisition, lines (with `store_item_id`, `buyer_id`, `short_closed_qty`), files, notify list |
| `p2p_request_approvals`, `p2p_request_po_approvers` | Old approval rows, read only as history |
| `rfqs`, `rfq_items`, `rfq_attachments`, `rfq_vendor_invites` | RFQ per requisition and buyer |
| `p2p_vendor_quotations`, `p2p_vendor_quotation_items` | Line quotes and awards |
| `p2p_purchase_orders`, `p2p_purchase_order_items`, `p2p_po_amendments`, `p2p_po_charges` | PO, lines, amendments, planned delivery costs |
| `p2p_goods_receipts` (+ `_items`, `_attachments`), `p2p_vendor_returns` (+ items), `p2p_service_entries` | Receiving and returns |
| `p2p_landed_cost_vouchers`, `p2p_landed_cost_allocations` | Delivery costs billed later |
| `p2p_source_list` | Approved vendors per item |
| `vendors`, `vendor_documents`, `vendor_catalog_items` (Finance-owned tables) | Shared vendor master, documents and item rates |

Requisition status is a roll-up written only by `po_split.rollup_pr_status` after approval: `draft`, `submitted`, `returned`, `approved`, `vendor_quotations`, `vendor_selected`, `po_drafted`, `po_raised`, `po_approved`, `partially_received`, `received`, `closed`, `rejected`, `cancelled` (`technical_evaluation` and `commercial_evaluation` remain in the list but nothing sets them now). Only `is_procurement_open(pr)` may gate on it. Per-line progress is derived, never stored (`line_progress.py`).

## 7. Interfaces
- API: [API reference: p2p](../../12-reference/api/p2p.md) (161 operations). Behaviour not in the schema: signed record links, optimistic locking and the requisition row lock (`po_split.lock_pr`, 409 "Another buyer is changing this requisition right now").
- Raised from other modules: Service request Materials tab (`POST /erp/service-requests/{id}/raise-pr`, see [service-commissioning](../service-commissioning/overview.md)); Maintenance spares and Store low-stock links pre-fill the New PR form; PM projects and Finance internal orders as charged-to targets; Production work orders can raise a PR.
- Store: stock check, material issue from a requisition, GRN stock posting, before-PO receipt, Item Master flags (Quality check on receipt) see [store](../store/overview.md).
- Quality: incoming inspection lot for flagged items and the vendor block check on PO (`quality/services/supplier_quality.ensure_po_allowed`).
- Finance: shared vendor master, invoice match, debit note from return to vendor, landed-cost value. See [finance](../finance/overview.md).
- Notifications: [events](../../12-reference/notification-events.md). Teams only for approval requests and reminders; everything else is bell. Jobs: `po_overdue_reminders`, `rfq_reminders` in [scheduled jobs](../../12-reference/scheduled-jobs.md).

## 8. Settings (gear icon)
Procurement settings (`backend/app/modules/p2p/settings.py`, page `dashboard/p2p/settings`):
| Switch | Default | Effect |
|---|---|---|
| Standard terms & conditions | Six standing clauses (Haryana jurisdiction, 45-day payment) | Printed on every new PO; a vendor's own terms appear on the RFQ only |
| Days vendors get to quote (`rfq_quote_days`) | 3 (1 to 60) | Default quote-by date on a new RFQ |
| Minimum vendors per RFQ (`rfq_min_vendors`) | 3 (1 to 10) | Fewer vendors needs a written reason; also drives the "single or limited quotation" flag on PO approval |
| Remind vendors a day before the quote-by date (`rfq_auto_reminder`) | On | Daily job re-sends the RFQ to vendors who have not quoted |
| Purpose rules card | Code defaults per purpose | Allowed categories, requirement types, item types, charged-to kinds, line project mode per purpose |
| Buyer responsibility card | Hidden (switched off) | See section 9 |
Removed on 2026-11-14 (owner): approval-chain preview, notification rules (now Organization > Roles > Notifications) and invoice match tolerances (now Finance settings).

## 9. Known limits and deferred items
- Buyer routing by Item Master category is switched off: `BUYER_BY_CATEGORY_ENABLED = False` in `models/p2p_request.py` and the card is hidden in the settings page (owner, 2026-11-18, "future use karenge"). Every requisition line is saved without a buyer; a buyer takes a line by putting it on their RFQ, or the purchase head assigns it.
- The New PR form currently lets a line be typed by hand (category, item name, technical details, unit) when the item is not in the Item Master (owner, 2026-11-18, "for now"). Such a line has no `store_item_id` until Store gives it an item code on the GRN (`item_link.manual_line`). See open point OP-2.
- Charged To is hidden on the PR form (`CHARGE_ON_PR = False`, owner 2026-10-28); a blank charge is accepted for every purpose.
- Control findings (ERP review ids) and their state in the code are in [requirements](requirements.md) section 7.
- Plant access: issue from stock and GRN receiving respect Store plant access only for GRN (`ensure_location_allowed`); verify: issue-from-stock.

## Open points
- OP-1 (inconsistency): memory note "Procurement redesign" (2026-10-07) still says PR and PO approvers are fixed in Settings. The code moved them to the approval engine on 2026-10-08. The memory index entry should be refreshed (not editable by documentation).
- OP-2 (inconsistency): rule "PR/PO/GRN lines carry `store_item_id`, never match by name" versus the typed manual lines allowed since 2026-11-18. The GRN links them to an item before stock posts, so stock is never name-matched, but the PR and RFQ stage carry name text only.
- OP-3 (inconsistency): the brief and memory (2026-11-14) say the buyer per line comes from the Item Master category; the code has this off since 2026-11-18.
- OP-4: verify: whether Store plant access is enforced on issue-from-stock.
- OP-5: verify: `vendor_id` on `p2p_purchase_orders` is an integer with no foreign key to `vendors`; confirm on `p2p_vendor_quotations` and `rfq_attachments`.
- OP-6: verify the Role editor tab names against the live Role editor (taken from permissions.md, not from the screen).

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Vendor master](../vendor/overview.md) · [Purchase (deprecated)](../purchase/overview.md) · [Store](../store/overview.md) · [Finance](../finance/overview.md)
- [API reference: p2p](../../12-reference/api/p2p.md) · [Database dictionary: p2p](../../12-reference/database/p2p.md) · [Approval types](../../12-reference/approval-types.md) · [Permissions](../../12-reference/permissions.md)
- Decision ADR 0003 independent P2P module (`docs/11-decisions/`)
