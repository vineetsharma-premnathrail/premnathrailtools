---
doc_id: ERP-MOD-P2P-001
title: Procurement (P2P) - module overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, procurement team, store team, administrators, developers
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/p2p/, frontend/src/app/dashboard/p2p/, frontend/src/components/p2p/, backend/app/core/features/p2p.py, backend/app/core/permission_registry.py
---

# Procurement (P2P) - module overview

The Procurement module takes a request to buy from the requisition to the goods receipt and the vendor invoice check. This page is the overview and the map of the other documents of the module. These documents describe the working tree, which includes uncommitted changes made by other sessions on top of commit `ff742397`. They must be re-verified after the code is committed.

Generated references (never edited by hand): [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md).

## 0. Sub-documents

| Document | Content |
|---|---|
| [requisitions.md](requisitions.md) | Purchase requisitions: create, edit, submit, approval, stock check, issue from stock, close, cancel, My Lines, notify people, export and import |
| [purpose-and-buyers.md](purpose-and-buyers.md) | Purpose rules, what a requisition is charged to, buyers, Purchase Desk, default roles |
| [rfq-and-quotations.md](rfq-and-quotations.md) | RFQ, vendor invitations, quotations, comparison, award, send to Accounts, reopen |
| [vendors.md](vendors.md) | Vendor master, GSTIN and PAN rules, duplicates, documents, bank details |
| [pricing-and-price-records.md](pricing-and-price-records.md) | Vendor catalog, Item Rates, approved vendors, price proposal, rate visibility |
| [purchase-orders.md](purchase-orders.md) | Purchase orders: Accounts work, approval, tracking, closing, goods receipt link |
| [po-amendments.md](po-amendments.md) | Amendments of released purchase orders |
| [service-entries-and-landed-cost.md](service-entries-and-landed-cost.md) | Service entries and delivery costs |
| [reports-and-mis.md](reports-and-mis.md) | PO tracking, M.I.S Report, purchase tracking Excel |

The Store side of goods receipt is in [../store/receipts.md](../store/receipts.md). The Store side of an issue from stock is in [../store/issues-and-returns.md](../store/issues-and-returns.md).

## 1. Place in the business flow

Procurement is the Store / Purchase step. What comes before it: a requisition is raised by a user, or by a service request, a maintenance work order, a Store low-stock alert or a Before-PO receipt (`backend/app/modules/p2p/routes/p2p_requests.py:654`, `backend/app/modules/erp/routes/service_requests.py:1663`, `backend/app/modules/maintenance/routes/wo_procurement.py:146`, `frontend/src/app/dashboard/p2p/new/page.tsx:296`, `backend/app/modules/p2p/routes/pre_po_receipts.py:108`). A requisition can be charged to a sales order, a project, an R&D project, a production work order, an internal order or a cost centre (`backend/app/modules/p2p/account_assignment.py:25`). What comes after it: goods are received into Store stock by a goods receipt (GRN) against the purchase order, and the vendor invoice is matched in Finance (`backend/app/modules/p2p/routes/goods_receipts.py:709`, `backend/app/modules/p2p/po_amendments.py:80`).

## 2. End-to-end flow

```mermaid
flowchart TD
    A[Purchase requisition raised] --> B{PR approval workflow}
    B -->|approved| C[Stock check of every line]
    B -->|returned| A
    B -->|rejected| X[Requisition ends as rejected]
    C -->|line in stock| D[Issue from store stock]
    C -->|line to buy| E[RFQ raised by the buyer]
    E --> F[Vendors invited, quotations recorded]
    F --> G[Comparison and award by quantity]
    G --> H[Send awarded vendors to Accounts]
    H --> I[Accounts upload the Tally PO]
    I --> J{PO approval workflow}
    J -->|approved| K[Move to GRN: PO sent to the store]
    K --> L[Goods receipt in Store]
    L --> M[Vendor invoice matched in Finance]
    J -->|returned| R1[PO back to draft with its buyer]
    R1 --> J
    J -->|rejected| R2[PO cancelled, quantity back to the buyer]
    R2 --> G
```

Each step is backed by:

| Step | What the code does | Source |
|---|---|---|
| Requisition raised | `POST /p2p/requests`; status `draft` or `submitted` | `backend/app/modules/p2p/routes/p2p_requests.py:654`, `backend/app/modules/p2p/routes/p2p_requests.py:690` |
| PR approval | The engine type `p2p.purchase_requisition`. A rejection sets `rejected`, which is final. A return sets `returned`, and the requester resubmits it. When the workflow is off the requisition is approved at once | `backend/app/modules/p2p/approvals.py:589`, `backend/app/modules/p2p/approvals.py:199`, `backend/app/modules/organization/services/approval_engine.py:849`, `backend/app/modules/p2p/models/p2p_request.py:57`, `backend/app/modules/p2p/routes/p2p_requests.py:2136` |
| Stock check | On approval every pending line is checked. Lines not in stock go to procurement; lines in stock wait for an issue from stock | `backend/app/modules/p2p/routes/p2p_requests.py:1814`, `backend/app/modules/p2p/routes/p2p_requests.py:1829` |
| Issue from stock | Creates a Store material issue and a ledger movement | `backend/app/modules/p2p/routes/p2p_requests.py:1994`, `backend/app/modules/p2p/routes/p2p_requests.py:2008` |
| RFQ | `POST /p2p/rfqs`, sent with `POST /p2p/rfqs/{id}/submit` | `backend/app/modules/p2p/routes/rfq.py:427`, `backend/app/modules/p2p/routes/rfq.py:811` |
| Vendors invited, quotations recorded | Invites are sent by email. A vendor quotation is recorded line by line | `backend/app/modules/p2p/routes/rfq_invites.py:176`, `backend/app/modules/p2p/routes/mm_quotations.py:170` |
| Award | `POST /p2p/rfqs/{id}/awards` | `backend/app/modules/p2p/routes/mm_quotations.py:266` |
| Send to Accounts | The buyer hands the awarded vendors to Accounts. The Send to Accounts feature (Edit) is required | `backend/app/modules/p2p/routes/rfq_handoff.py:48`, `backend/app/core/features/p2p.py:66` |
| Accounts create the PO | Accounts upload the Tally PO on the hand-off (`upload-po`). The portal does not create the PO. The upload carries a Tally PO reference | `backend/app/modules/p2p/routes/po_desk.py:131`, `backend/app/modules/p2p/routes/rfq.py:1584`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:7` |
| PO approval | The engine type `p2p.purchase_order`. Each PO has its own approval request. A returned PO becomes `draft` with its buyer. A rejected PO is cancelled and its quantity goes back to the buyer to upload a PO again or pick another vendor | `backend/app/modules/p2p/approvals.py:620`, `backend/app/modules/p2p/approvals.py:254`, `backend/app/modules/p2p/approvals.py:276`, `backend/app/modules/p2p/approvals.py:283`, `backend/app/modules/p2p/approvals.py:335` |
| Move to GRN | Accounts send an approved PO to the store. Goods can be received only after that, for a PO that Accounts uploaded | `backend/app/modules/p2p/po_desk.py:296`, `backend/app/modules/p2p/routes/goods_receipts.py:88` |
| Goods receipt | `POST /p2p/goods-receipts`. The PO status must be `issued`, `acknowledged` or `partially_fulfilled` | `backend/app/modules/p2p/routes/goods_receipts.py:709`, `backend/app/modules/p2p/routes/goods_receipts.py:57`, `backend/app/modules/p2p/routes/goods_receipts.py:747` |
| Invoice and Finance (Procurement side) | Finance previews a vendor bill against the PO and the goods received, line by line (three-way match). An amendment cannot go below what is received or invoiced. A reopen request is refused while the PO has goods received, a vendor bill, a service entry, a payment, a bank guarantee, a Before-PO receipt, a landed-cost voucher or a pending amendment. A GRN reversal is refused when it would leave less accepted stock than is invoiced | `backend/app/modules/accounts/routes/vendor_invoices.py:79`, `backend/app/modules/accounts/routes/vendor_invoices.py:95`, `backend/app/modules/p2p/po_amendments.py:80`, `backend/app/modules/p2p/rfq_reopen.py:49`, `backend/app/modules/p2p/rfq_reopen.py:80`, `backend/app/modules/p2p/routes/goods_receipts.py:1219` |

After the roll-up, the requisition status summarises all of this (see [requisitions.md](requisitions.md)) (`backend/app/modules/p2p/po_split.py:258`).

## 3. Screens and routes

Pages under `frontend/src/app/dashboard/p2p/`. The module navigation shows a tab on its own permission tick, with these exceptions: Vendors also shows for any user of the Finance (accounts) app; My Lines needs View on Purchase Requisitions and the My Lines feature; Item Rates needs the Vendors feature `info_records` (View); and Settings is the gear icon next to the bell, not a tab (`frontend/src/components/p2p/P2PNav.tsx:17`, `frontend/src/components/p2p/P2PNav.tsx:59`, `frontend/src/components/p2p/P2PNav.tsx:61`, `frontend/src/components/p2p/P2PNav.tsx:63`).

| Route | Purpose | Source |
|---|---|---|
| `/dashboard/p2p` | Purchase Requisitions list | `frontend/src/app/dashboard/p2p/page.tsx:43` |
| `/dashboard/p2p/new` | New or edit requisition (`?edit=`) | `frontend/src/app/dashboard/p2p/new/page.tsx:138` |
| `/dashboard/p2p/[id]` | Requisition detail | `frontend/src/app/dashboard/p2p/[id]/page.tsx:143` |
| `/dashboard/p2p/my-lines` | The buyer's worklist | `frontend/src/app/dashboard/p2p/my-lines/page.tsx:87` |
| `/dashboard/p2p/approval` | Redirect to the list with `view=approvals` | `frontend/src/app/dashboard/p2p/approval/page.tsx:12` |
| `/dashboard/p2p/project-work` | Redirect to Ongoing Projects | `frontend/src/app/dashboard/p2p/project-work/page.tsx:7` |
| `/dashboard/p2p/vendors` | Vendor list | `frontend/src/app/dashboard/p2p/vendors/page.tsx:29` |
| `/dashboard/p2p/vendors/[id]` | Vendor detail | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:38` |
| `/dashboard/p2p/rfq` | Quotation requests (RFQ) list | `frontend/src/app/dashboard/p2p/rfq/page.tsx:32` |
| `/dashboard/p2p/rfq/new` | Raise RFQ | `frontend/src/app/dashboard/p2p/rfq/new/page.tsx:29` |
| `/dashboard/p2p/rfq/[id]` | RFQ detail | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:73` |
| `/dashboard/p2p/rfq/[id]/comparison` | Record quotes, comparison grid, award by quantity | `frontend/src/app/dashboard/p2p/rfq/[id]/comparison/page.tsx:60` |
| `/dashboard/p2p/purchase-orders` | All POs, Before PO, and the vendors sent to Accounts | `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:19` |
| `/dashboard/p2p/purchase-orders/new` | View a requisition's PO and correct a draft PO | `frontend/src/app/dashboard/p2p/purchase-orders/new/page.tsx:3` |
| `/dashboard/p2p/purchase-orders/[id]` | Redirect from an approval link to the requisition page of the PO | `frontend/src/app/dashboard/p2p/purchase-orders/[id]/page.tsx:14` |
| `/dashboard/p2p/purchase-orders/sent/[id]` | One vendor sent to Accounts: Upload PO, Move to GRN, Close PO, Ask to reopen | `frontend/src/app/dashboard/p2p/purchase-orders/sent/[id]/page.tsx:46` |
| `/dashboard/p2p/purchase-orders/amendments/[id]` | One PO amendment and its approval | `frontend/src/app/dashboard/p2p/purchase-orders/amendments/[id]/page.tsx:38` |
| `/dashboard/p2p/po-approval` | Redirect to Purchase Orders; the old `view=approvals` / `view=tracking` links open All POs | `frontend/src/app/dashboard/p2p/po-approval/page.tsx:11`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:33` |
| `/dashboard/p2p/po-tracking` | Redirect to Purchase Orders; the old `view=approvals` / `view=tracking` links open All POs | `frontend/src/app/dashboard/p2p/po-tracking/page.tsx:11`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:33` |
| `/dashboard/p2p/info-records` | Item Rates | `frontend/src/app/dashboard/p2p/info-records/page.tsx:58` |
| `/dashboard/p2p/mis` | M.I.S Report | `frontend/src/app/dashboard/p2p/mis/page.tsx:53` |
| `/dashboard/p2p/settings` | Procurement settings (Purpose rules, settings list) | `frontend/src/app/dashboard/p2p/settings/page.tsx:15` |

The vendor pages are `/dashboard/p2p/vendors` (list) and `/dashboard/p2p/vendors/[id]` (detail). The separate folder `frontend/src/app/dashboard/vendors` holds only empty folders and no page. The backend routers are mounted under `/api/v1/p2p/...`; the full list is in the [Procurement API reference](../../03-reference/api/p2p.md) (`backend/app/main.py:632-662`).

## 4. Permissions and data scope

### Tabs

The Procurement module has these tabs, each with the listed actions (`backend/app/core/permission_registry.py:98`). Ids are `p2p:<tab>:<action>`.

| Tab id | Label | Actions | Source |
|---|---|---|---|
| `purchase_requisitions` | Purchase Requisitions | view, create, edit, delete, approve, reject, export, print, submit, cancel | `backend/app/core/permission_registry.py:100`, `backend/app/core/permission_registry.py:37` |
| `vendors` | Vendors | view, create, edit, delete, export, import | `backend/app/core/permission_registry.py:101` |
| `rfq` | R.F.Q | view, create, edit, delete, export | `backend/app/core/permission_registry.py:102` |
| `purchase_orders` | Purchase Orders | view, create, edit, delete, approve, reject, export, print, submit, cancel | `backend/app/core/permission_registry.py:103` |
| `mis` | M.I.S Report | view, export | `backend/app/core/permission_registry.py:106` |
| `purchase_desk` | Purchase Desk | view | `backend/app/core/permission_registry.py:111` |
| `settings` | Settings | view, edit | `backend/app/core/permission_registry.py:112` |

The Purchase Desk is an explicit tick only. A module wildcard never grants it. It is a data-scope right, not a tab gate (`backend/app/core/permission_registry.py:421`, `backend/app/core/permission_registry.py:423`, `backend/app/modules/p2p/routes/p2p_requests.py:200`).

### Features

Feature ids are `p2p:<tab>.<feature>:<action>` (`backend/app/core/features/p2p.py:23`).

| Tab | Features | Source |
|---|---|---|
| `purchase_requisitions` | `my_requisitions`, `all_requisitions` (explicit tick), `approvals`, `purchase_order`, `fulfilment`, `buyer`, `my_lines`, `all_lines` (explicit tick), `attachments`, `close`, `history`, `prices` | `backend/app/core/features/p2p.py:25`, `backend/app/core/features/p2p.py:29`, `backend/app/core/features/p2p.py:44`, `backend/app/core/features/p2p.py:53` |
| `rfq` | `vendor_quotes`, `comparison`, `award`, `send_to_accounts`, `reopen`, `prices` | `backend/app/core/features/p2p.py:59`, `backend/app/core/features/p2p.py:71` |
| `mis` | `purchase_tracking` | `backend/app/core/features/p2p.py:76` |
| `purchase_orders` | `amendments`, `delivery_costs`, `service_entries`, `po_document`, `link_item`, `history`, `documents` (explicit tick), `prices` | `backend/app/core/features/p2p.py:83`, `backend/app/core/features/p2p.py:100`, `backend/app/core/features/p2p.py:103` |
| `vendors` | `documents`, `catalog`, `info_records`, `prices` | `backend/app/core/features/p2p.py:108`, `backend/app/core/features/p2p.py:116` |

Each feature action inherits a tab action until a role is customised (`backend/app/core/permission_registry.py:344`). The prices features blank unit prices, tax, line totals and order values when not held (`backend/app/core/features/p2p.py:20`). A role's Visibility rule can limit purposes and priorities and hide form sections (`backend/app/core/features/p2p.py:131`). An "Assign buyer to" rule applies per role (`backend/app/core/features/p2p.py:122`).

### Data scope

| Record | Own | Assigned | Source |
|---|---|---|---|
| Requisition | requester | the main buyer, or the buyer of any line; department column for the department scope | `backend/app/modules/p2p/access.py:48` |
| Purchase order | who drafted it | the buyer of the RFQ it was ordered on; for a PO with no RFQ, the header buyer of its requisition; Accounts PO makers read every PO Accounts uploaded (GET only) | `backend/app/modules/p2p/access.py:63`, `backend/app/modules/p2p/access.py:74`, `backend/app/modules/p2p/access.py:76` |
| RFQ | who started it | the RFQ's own buyer; the approvers of a reopen request also see the RFQ they decide | `backend/app/modules/p2p/access.py:80`, `backend/app/modules/p2p/access.py:81` |
| Goods receipt | who received it (Store scope) | who inspected it | `backend/app/modules/p2p/access.py:91` |

Approvers always see what they approve. People on a requisition's notify list read it read-only. Accounts PO makers (Create on Purchase Orders) read the requisitions that have an RFQ sent to Accounts, and never change them (`backend/app/modules/p2p/access.py:120`, `backend/app/modules/p2p/access.py:133`). A role that sets no scope gets "Own + assigned" (`backend/app/modules/p2p/access.py:136`, `backend/app/modules/p2p/access.py:158`, `backend/app/core/config.py:63`). The default Procurement roles that the code defines are in [purpose-and-buyers.md](purpose-and-buyers.md) (`backend/app/modules/p2p/default_access.py:118`).

## 5. Approval types

| Key | Label | Tab | Default stage in code | Source |
|---|---|---|---|---|
| `p2p.purchase_requisition` | Purchase requisition | `purchase_requisitions` | "PR approvers": holders of `p2p:purchase_requisitions:approve` | `backend/app/modules/p2p/approvals.py:347` |
| `p2p.purchase_order` | Purchase order | `purchase_orders` | "Partner (final approval)" | `backend/app/modules/p2p/approvals.py:364` |
| `p2p.po_amendment` | Purchase order amendment | `purchase_orders` | see [po-amendments.md](po-amendments.md) | `backend/app/modules/p2p/po_amendments.py:352` |
| `p2p.rfq_reopen` | RFQ reopen after Send to Accounts | `rfq` | see [rfq-and-quotations.md](rfq-and-quotations.md) | `backend/app/modules/p2p/rfq_reopen.py:347` |

The engine creates a workflow inactive the first time it is needed, and an inactive PR or PO workflow approves at once (`backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/organization/services/approval_engine.py:348`, `backend/app/modules/organization/services/approval_engine.py:823`). The amendment workflow is created with the on or off state of the PO workflow (`backend/app/modules/p2p/po_amendments.py:385`). A reopen request is refused with 409 while its workflow is off (`backend/app/modules/p2p/rfq_reopen.py:166`). The default setup migration activates the PR and PO workflows and inserts the reopen workflow active (`backend/app/modules/p2p/default_access.py:206`, `backend/app/modules/p2p/default_access.py:291`). The generated list is in the [approval types reference](../../03-reference/approval-types.md). The admin never decides a step by being admin (`backend/app/modules/organization/services/approval_engine.py:915`).

## 6. Numbering

| Item | Format | Source |
|---|---|---|
| Requisition | `P2P-[YEAR]-[NUMBER]`; `P2P-[CATEGORY]-[YEAR]-[NUMBER]` for a category other than `ITM` | `backend/app/modules/p2p/service.py:31`, `backend/app/modules/p2p/service.py:37` |
| RFQ | `RFQ-[YEAR]-[NUMBER]` | `backend/app/modules/p2p/service.py:62`, `backend/app/modules/p2p/routes/rfq.py:463` |
| Purchase order | `PO-[YEAR]-[NUMBER]`. The Tally PO reference of an uploaded PO is kept in `external_ref` | `backend/app/modules/p2p/service.py:48`, `backend/app/modules/p2p/routes/rfq.py:1058`, `backend/app/modules/p2p/routes/rfq.py:1584` |
| Goods receipt | `GRN-[YEAR]-[NUMBER]` | `backend/app/modules/p2p/service.py:76`, `backend/app/modules/p2p/routes/goods_receipts.py:830` |
| Return to vendor | `RTV-[YEAR]-[NUMBER]` | `backend/app/modules/p2p/service.py:90` |
| Service entry | `SES-[YEAR]-[NUMBER]` | `backend/app/modules/p2p/service.py:121` |

Each series runs per year; a requisition series with a category prefix runs per category and year (`backend/app/modules/p2p/service.py:37`).  An advisory lock on the prefix serialises generation on PostgreSQL (`backend/app/modules/p2p/service.py:14`, `backend/app/modules/p2p/service.py:27`).

## 7. Links to other modules

| Module | What | Source |
|---|---|---|
| Store | A line is an Item Master item, or, for now, a typed line: the web form types every new line by hand, and a typed line has no `store_item_id` until Store links it on the GRN; stock balances drive the stock check; issue from stock creates a Store issue; the GRN posts stock | `backend/app/modules/p2p/item_link.py:3`, `backend/app/modules/p2p/item_link.py:42`, `frontend/src/app/dashboard/p2p/new/page.tsx:286`, `backend/app/modules/p2p/routes/p2p_requests.py:1764`, `backend/app/modules/p2p/routes/p2p_requests.py:1994`, `backend/app/modules/p2p/routes/goods_receipts.py:709` |
| Finance (Accounts) | Vendors are a shared master; internal orders and cost centres are charges; vendor invoices and payments block a reopen; invoiced quantity limits an amendment | `backend/app/modules/p2p/routes/vendors.py:367`, `backend/app/modules/p2p/account_assignment.py:189`, `backend/app/modules/p2p/rfq_reopen.py:65`, `backend/app/modules/p2p/po_amendments.py:80` |
| Projects | A project is a charge. A project line of a requisition is tied to the project. A PO line copies the project of its requisition line, and a GRN line copies it from its PO line, when one is set; Inhouse lines never carry one | `backend/app/modules/p2p/account_assignment.py:174`, `backend/app/modules/p2p/order_project_links.py:83`, `backend/app/modules/p2p/order_project_links.py:150`, `backend/app/modules/p2p/order_project_links.py:160` |
| R&D | A New development requisition is charged to an open R&D project; Finance's internal order for it is opened on first use | `backend/app/modules/p2p/account_assignment.py:121`, `backend/app/modules/p2p/account_assignment.py:180` |
| Service requests, Maintenance | Raise requisitions (a service request raises one already approved) | `backend/app/modules/erp/routes/service_requests.py:1678`, `backend/app/modules/maintenance/routes/wo_procurement.py:172` |
| Organization | Approval engine and workflows, role data scopes, departments, cost centres | `backend/app/modules/p2p/approvals.py:589`, `backend/app/modules/p2p/access.py:48` |
| HR | The exit checklist lists a person's buyer duties | `backend/app/modules/hr/services/lifecycle.py:422` |

## 8. Settings and switches

| Switch | Default in code | Effect | Source |
|---|---|---|---|
| Approval workflows | inactive when first created | An inactive PR or PO workflow approves at once. The amendment workflow takes the state of the PO workflow. A reopen request is refused while its workflow is off | `backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/p2p/po_amendments.py:385`, `backend/app/modules/p2p/rfq_reopen.py:166` |
| `BUYER_BY_CATEGORY_ENABLED` | `False` | Lines get no buyer from the Item Master category | `backend/app/modules/p2p/models/p2p_request.py:107` |
| `CHARGE_ON_PR` | `False` | A blank charge is accepted for every purpose | `backend/app/modules/p2p/purpose.py:347` |
| `company_terms` | the standard clause list of the company PO declaration | Standard terms printed on every new PO | `backend/app/modules/p2p/settings.py:33` |
| `rfq_quote_days` | 3 | Default quote-by date on a new RFQ | `backend/app/modules/p2p/settings.py:36` |
| `rfq_min_vendors` | 3 | An RFQ sent to fewer vendors needs a written reason | `backend/app/modules/p2p/settings.py:39` |
| `rfq_auto_reminder` | on | A morning reminder a day before the quote-by date | `backend/app/modules/p2p/settings.py:41` |
| `po_desk_users` | empty | The Accounts users who make the PO | `backend/app/modules/p2p/settings.py:49` |
| Purpose rules | code defaults per purpose | What the form offers and locks | `backend/app/modules/p2p/purpose.py:121` |

## 9. Retired, switched off or not built

- **POs are not created in the portal.** The PO is made in Tally and uploaded by Accounts (`frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:7`).
- **Old RFQ evaluation routes and the vendor-quotation write routes answer 410.** They stay only to point to the line quotations. `GET /p2p/rfqs/{id}/vendor-quotations` still reads (`backend/app/modules/p2p/routes/rfq.py:922`, `backend/app/modules/p2p/routes/rfq.py:949`, `backend/app/modules/p2p/routes/rfq.py:930`).
- **The old requisition approval code is gone.** The compatibility routes `/approve`, `/approve-po` and `/reject` still exist and call the engine; an item still on the old route moves into the workflow on first use (`backend/app/modules/p2p/approvals.py:27`, `backend/app/modules/p2p/routes/p2p_requests.py:1407`, `backend/app/modules/p2p/routes/p2p_requests.py:1457`, `backend/app/modules/p2p/routes/p2p_requests.py:1519`, `backend/app/modules/p2p/routes/p2p_requests.py:483`).
- **The bulk Tally PO upload option was removed** (`backend/app/modules/p2p/routes/tally_po_import.py:3`).
- **The buyer's own Upload PO is refused for an RFQ that has a stage.** Accounts upload the PO for such an RFQ (`backend/app/modules/p2p/routes/rfq.py:1211`).
- **The code states that the PO is made in Tally, not in the portal.** The manual PO creation form is not offered (`backend/app/modules/p2p/routes/rfq.py:1191`, `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:7`).
- **Page redirects.** `approval`, `po-approval`, `po-tracking`, `project-work` and `purchase-orders/[id]` only forward (see section 3).
- **Buyer by category, and the Buyer responsibility card, are off** (`frontend/src/app/dashboard/p2p/settings/page.tsx:13`).
- **The PO status `acknowledged` is read and never written in Procurement** (`backend/app/modules/p2p/routes/goods_receipts.py:57`; no assignment of it exists under `backend/app/modules/p2p`).
- **`technical_evaluation` and `commercial_evaluation` requisition statuses are never assigned** (`backend/app/modules/p2p/po_split.py:291`).
- The detail of each item is in section "Not built or switched off" of the sub-documents.

## Open questions

Collected from the nine sub-documents. Each names its document, which holds what was looked at.

- **requisitions.md.** Is the PR approval workflow on in the live system, and with which stages? Who may issue from stock, given that no code creates the `store_manager` approval rows (`backend/app/modules/p2p/routes/p2p_requests.py:1883`)? The cancel route does not refuse a `draft` (`backend/app/modules/p2p/routes/p2p_requests.py:1630`): is a cancelled draft wanted? The detail page maps priority to low, medium and high while stored values are standard and urgent, and a Before-PO requisition stores `medium` (`frontend/src/app/dashboard/p2p/[id]/page.tsx:132`, `backend/app/modules/p2p/routes/pre_po_receipts.py:112`). The import dialog says "Item Name" while the file needs "Item Code" (`frontend/src/app/dashboard/p2p/page.tsx:145`, `backend/app/modules/p2p/routes/pr_transfer.py:113`). A schema comment says 400 for an approval without a comment, and the engine answers 422 (`backend/app/modules/p2p/schemas/p2p_request.py:197`, `backend/app/modules/organization/services/approval_engine.py:944`).
- **purpose-and-buyers.md.** Do the default roles and workflows exist live, and how were they changed? Will buyer by category return? The Purpose rules screen still says Charged To is "required" for `development` and `capital`, while the server accepts a blank charge (`frontend/src/components/p2p/PurposeRulesCard.tsx:164`, `backend/app/modules/p2p/purpose.py:362`). A Purchaser holds Create on the Stock check & issue feature, but issuing needs the Store Manager picked on the requisition or an admin (`backend/app/modules/p2p/default_access.py:80`, `backend/app/modules/p2p/routes/p2p_requests.py:1887`).
- **rfq-and-quotations.md.** Reminder timing (the day before or on the quote-by date); older RFQs with stage NULL; the single-quotation reason is copied into `comments` as well (`frontend/src/app/dashboard/p2p/rfq/new/page.tsx:231`); quote-file upload on an RFQ that is not locked (`backend/app/modules/p2p/routes/rfq_invites.py:230`); the live setting of the reopen workflow and of the Accounts users list.
- **vendors.md.** GSTIN uniqueness for older data (`backend/app/modules/p2p/routes/vendors.py:211`); PAN overwrite on update (`backend/app/modules/accounts/routes/vendors.py:37`); imported vendors are always `active` (`backend/app/modules/p2p/routes/vendors.py:367`); how many live vendors share a GSTIN or a PAN.
- **pricing-and-price-records.md.** Imported catalog lines have no Item Master item; the last PO price in the comparison is not limited by data scope (`backend/app/modules/p2p/quotation_compare.py:122`); duplicates of active price records.
- **purchase-orders.md.** Is the PO workflow on live? Should the PO be sent to the vendor from the portal? Should the status `acknowledged` be removed or built? Should the counters of the Purchase Orders page follow the active filters (`backend/app/modules/p2p/po_tracking.py:396`)?
- **po-amendments.md.** What happens to the approval request when applying an amendment fails at decision time? Is the amendment workflow on live?
- **service-entries-and-landed-cost.md.** Does Finance post a ledger entry for a voucher or an accepted service entry? Can a voucher posted in error be reversed? Should the accept route repeat the PO checks (`backend/app/modules/p2p/routes/service_entries.py:155`)?
- **reports-and-mis.md.** Counter behaviour of the tracking list (as above); should the PO line view get a screen; the MIS counts requisitions, not POs (`backend/app/modules/p2p/routes/mis.py:81`).

## Inconsistencies in the code

Re-verified against the working tree on 2026-11-28.

- Cancelling or editing a `submitted` requisition withdraws its engine request while the status is still `submitted`. The decision handler treats every outcome other than `approved` and `rejected` as a return: it sets `returned`, writes the audit entry `returned` and calls `p2p_notify.pr_decided` with the outcome "cancelled". The route then overwrites the status. The history therefore shows a `returned` entry first, and the followers get a notice (`backend/app/modules/p2p/routes/p2p_requests.py:1008`, `backend/app/modules/p2p/routes/p2p_requests.py:1658`, `backend/app/modules/organization/services/approval_engine.py:764`, `backend/app/modules/organization/services/approval_engine.py:977`, `backend/app/modules/p2p/approvals.py:203`).
- Free stock is fetched on the requisition form and never shown; the "In Stock" column key has no header; the project list is loaded and unused (`frontend/src/app/dashboard/p2p/new/page.tsx:419`, `frontend/src/app/dashboard/p2p/new/page.tsx:648`, `frontend/src/app/dashboard/p2p/new/page.tsx:337`).
- The detail page maps priority to low, medium and high, but stored values are `standard` and `urgent`. A Before-PO requisition stores `medium` (`frontend/src/app/dashboard/p2p/[id]/page.tsx:132`, `backend/app/core/priority.py:8`, `backend/app/modules/p2p/routes/pre_po_receipts.py:112`).
- The import dialog says "Item Name" is required, and the file needs "Item Code". The template sample uses priority `medium` (`frontend/src/app/dashboard/p2p/page.tsx:145`, `backend/app/modules/p2p/routes/pr_transfer.py:113`, `backend/app/modules/p2p/routes/pr_transfer.py:125`).
- The notification type `p2p_request_approved` is registered and never sent (`backend/app/core/events/direct_supply_finance.py:25`).
- `fire_rule` calls for `pr_create`, `pr_approved` and `pr_rejected` send nothing (`backend/app/modules/p2p/routes/p2p_requests.py:724`, `backend/app/core/notify_rules.py:99`).
- `PRApprovalQueue` is unused (`frontend/src/components/p2p/PRApprovalQueue.tsx:26`).
- `PATCH /p2p/requests/{id}`, `assign-buyer` and the attachment delete route have client methods and no screen (`frontend/src/lib/api.ts:1255`, `frontend/src/lib/api.ts:1325`, `frontend/src/lib/api.ts:1373`).
- The cancel route does not refuse a `draft` (`backend/app/modules/p2p/routes/p2p_requests.py:1630`).
- The notify schema allows 50 people and the server limit is 25 (`backend/app/modules/p2p/schemas/p2p_request.py:155`, `backend/app/modules/p2p/pr_notify_people.py:23`).
- A schema comment says approving without a comment answers 400, and the engine answers 422 (`backend/app/modules/p2p/schemas/p2p_request.py:197`, `backend/app/modules/organization/services/approval_engine.py:944`).
- The web form requires an R&D project for `development`, and the server does not (`frontend/src/app/dashboard/p2p/new/page.tsx:513`, `backend/app/modules/p2p/purpose.py:362`).
- The category and requirement type purpose rules do not stop anything on the web form, because it sends neither (`frontend/src/app/dashboard/p2p/new/page.tsx:548`, `backend/app/modules/p2p/routes/p2p_requests.py:850`).
- The Store Manager gate for issue from stock reads rows that no application code creates (`backend/app/modules/p2p/routes/p2p_requests.py:1883`).
