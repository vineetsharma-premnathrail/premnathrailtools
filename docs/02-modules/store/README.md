---
doc_id: ERP-MOD-STO-001
title: Store
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, store team, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/store/, frontend/src/app/dashboard/store/, frontend/src/components/store/, backend/app/core/features/store.py, backend/app/modules/p2p/routes/goods_receipts.py
---

# Store

The Store module holds the Item Master and every stock movement of the company's stores. It owns the stock ledger, the stock balances in four stock types (Free, Quality, Blocked, With vendor), and the documents that change them. This page is the overview. The sub-documents below hold the detail. These documents describe the working tree, which includes uncommitted changes on top of commit `ff742397`. They must be re-verified after the code is committed.

## 0. Sub-documents

| Document | Content |
|---|---|
| [item-master.md](item-master.md) | Items, categories, units of measure, item types, item import and export, item codes, plant data |
| [receipts.md](receipts.md) | GRN and quality check, Before PO receipts, return to vendor, opening stock import |
| [issues-and-returns.md](issues-and-returns.md) | Material issues, issue types, material returns and their approval |
| [transfers.md](transfers.md) | Store-to-store transfers, in-transit stock, GST on transfers |
| [stock-control.md](stock-control.md) | Stock ledger, stock and movement screens, adjustments, physical counts, quarantine, reservations, reorder, valuation |
| [batches-serials-bins.md](batches-serials-bins.md) | Batches and mill certificates, serial numbers, stores, racks, shelves and bins |
| [job-work.md](job-work.md) | Job work challans, receipts, stock with vendors, ITC-04, reminders |
| [settings-and-registers.md](settings-and-registers.md) | Settings, role visibility, document types, ISO registers F/STR/02 to F/STR/06, notifications |

Generated references (code-derived, not edited by hand): [API](../../03-reference/api/store.md), [database](../../03-reference/database/store.md), [permissions](../../03-reference/permissions.md), [approval types](../../03-reference/approval-types.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

Store sits at the "Store/Purchase" step. It receives material from Procurement (GRN), gives it to Production and projects (issues), releases finished goods to customers (dispatch issues), sends spares to service sites, and feeds Finance with stock value. The code shows these links as follows.

| Link | What the code does | Source |
|---|---|---|
| Procurement to Store | A goods receipt against a purchase order posts stock into a store | `backend/app/modules/p2p/routes/goods_receipts.py:953`, `backend/app/modules/p2p/routes/goods_receipts.py:972` |
| Store to Production | Issue type `production`; a Production work order also posts to the ledger | `backend/app/modules/store/issue_forms.py:64`, `backend/app/modules/production/routes/work_orders.py:730` |
| Store to Quality | Items flagged "Quality check on receipt" go to Quality stock with an inspection lot; dispatch issues are checked by Quality | `backend/app/modules/quality/services/lots.py:81`, `backend/app/modules/store/routes/material_issues.py:480` |
| Store to Dispatch | Issue type `dispatch`, with a Finance credit check | `backend/app/modules/store/issue_forms.py:84`, `backend/app/modules/store/routes/material_issues.py:488` |
| Store to Service | Issue type `service` books spares on a service request | `backend/app/modules/store/issue_forms.py:89`, `backend/app/modules/erp/spares.py:132` |
| Store to Finance | Weighted-average valuation; posting period lock; ledgers on categories and items | `backend/app/modules/store/services/valuation.py:1`, `backend/app/modules/store/services/posting_period.py:23`, `backend/app/modules/store/services/item_accounts.py:3` |
| Store and Projects | Material held for a project; dispatch moves the project's lifecycle stage | `backend/app/modules/store/services/project_stock.py:1`, `backend/app/modules/store/routes/material_issues.py:613` |

## 2. Screens and tabs

The Store navigation has the groups Inventory, Inward and Outward plus a Settings gear (`frontend/src/components/store/StoreNav.tsx:19`). A user sees only the pages the role grants. A page that is a feature of its tab also needs the feature's view tick (`frontend/src/components/store/StoreNav.tsx:100`).

| Group | Page (route) | Purpose | Detail | Source |
|---|---|---|---|---|
| Inventory | Item Master (`/dashboard/store`) | Item list, import, export, duplicates | [item-master.md](item-master.md) | `frontend/src/app/dashboard/store/page.tsx:145` |
| Inventory | Add Item (`/dashboard/store/new`) | Create an item | [item-master.md](item-master.md) | `frontend/src/app/dashboard/store/new/page.tsx:137` |
| Inventory | Item page (`/dashboard/store/[id]`) | View and edit an item | [item-master.md](item-master.md) | `frontend/src/app/dashboard/store/[id]/page.tsx:296` |
| Inventory | Stock (`/dashboard/store/stock`) | Balances, overview, stock on a date, quarantine clearing | [stock-control.md](stock-control.md) | `frontend/src/app/dashboard/store/stock/page.tsx:298` |
| Inventory | Batches (`/dashboard/store/batches`, `/batches/[id]`) | Batch list and trace | [batches-serials-bins.md](batches-serials-bins.md) | `frontend/src/components/store/StoreNav.tsx:25` |
| Inventory | Bins (`/dashboard/store/bins`; `/dashboard/store/bin-stock` redirects here) | Racks, shelves, bins, bin stock, moves | [batches-serials-bins.md](batches-serials-bins.md) | `frontend/src/components/store/StoreNav.tsx:27`, `frontend/src/app/dashboard/store/bin-stock/page.tsx:1` |
| Inventory | Serial Nos. (`/dashboard/store/serials`) | Unit history | [batches-serials-bins.md](batches-serials-bins.md) | `frontend/src/components/store/StoreNav.tsx:28` |
| Inventory | Movements (`/dashboard/store/movements`) | Ledger list | [stock-control.md](stock-control.md) | `frontend/src/components/store/StoreNav.tsx:29` |
| Inventory | Adjustments (`/dashboard/store/adjustments`, `/new`, `/[id]`) | Stock adjustments | [stock-control.md](stock-control.md) | `frontend/src/components/store/StoreNav.tsx:31` |
| Inventory | Reorder (`/dashboard/store/reorder`) | Items due for reorder | [stock-control.md](stock-control.md) | `frontend/src/components/store/StoreNav.tsx:32` |
| Inventory | Physical Count (`/dashboard/store/cycle-count`, `/[id]`) | Counts | [stock-control.md](stock-control.md) | `frontend/src/components/store/StoreNav.tsx:33` |
| Inward | GRN & Quality check (`/dashboard/store/grn`, `/new`, `/[id]`) | Goods receipts | [receipts.md](receipts.md) | `frontend/src/components/store/StoreNav.tsx:41` |
| Inward | Before PO (`/dashboard/store/before-po`) | Goods before their PO | [receipts.md](receipts.md) | `frontend/src/components/store/StoreNav.tsx:43` |
| Inward | Returns (`/dashboard/store/returns`, `/new`, `/[id]`) | Material returns | [issues-and-returns.md](issues-and-returns.md) | `frontend/src/components/store/StoreNav.tsx:44` |
| Outward | Issues (`/dashboard/store/issues`, `/new`, `/[id]`) | Material issues | [issues-and-returns.md](issues-and-returns.md) | `frontend/src/components/store/StoreNav.tsx:50` |
| Outward | Job Work (`/dashboard/store/job-work`, `/new`) | Challans, receipts, ITC-04 | [job-work.md](job-work.md) | `frontend/src/components/store/StoreNav.tsx:51` |
| Outward | Transfers (`/dashboard/store/transfers`, `/new`, `/[id]`) | Store-to-store transfers | [transfers.md](transfers.md) | `frontend/src/components/store/StoreNav.tsx:52` |
| Outward | Reservations (`/dashboard/store/reservations`) | Earmarked stock | [stock-control.md](stock-control.md) | `frontend/src/components/store/StoreNav.tsx:53` |
| Settings gear | Item Types, Units of Measure, Categories (`/dashboard/store/categories`), Stores (`/dashboard/store/locations`), Issue Types; `/dashboard/store/settings` redirects to the first allowed section | [settings-and-registers.md](settings-and-registers.md) | `frontend/src/components/store/StoreNav.tsx:58`, `frontend/src/app/dashboard/store/settings/page.tsx:16` |

The page files under `frontend/src/app/dashboard/store/` are the routes above. These directories exist with no page file and serve no screen: `item-master/new`, `item-master/[id]/edit`, `items/new`, `stock-items`, `transactions`, `warehouses`, `reports`. The directories `item-master`, `item-master/[id]` and `items` contain only subdirectories.

The Settings gear sits next to the bell and is not a tab (`frontend/src/components/store/StoreNav.tsx:114`). The module's tab keys are used by the Role editor and by `filterTabsByAccess` (`frontend/src/components/store/StoreNav.tsx:11`).

## 3. Core concepts

| Concept | Definition | Source |
|---|---|---|
| Stock ledger | One append-only table of movements. Direction comes from the movement type. The only code path that changes a balance | `backend/app/modules/store/models/stock_transaction.py:9`, `backend/app/modules/store/services/stock_ledger.py:117` |
| Stock types | Free (`on_hand_qty`), Quality (`quality_qty`), Blocked (`quarantine_qty`), With vendor (`vendor_qty`). Only Free stock can be issued, transferred, reserved or dispatched | `backend/app/modules/store/models/stock_balance.py:21`, `backend/app/modules/store/models/stock_balance.py:27` |
| Store | A warehouse that belongs to a plant. Stock and documents carry the plant of their store | `backend/app/modules/store/models/location.py:8`, `backend/app/modules/store/access.py:54` |
| No free-form stock entry | Every movement has its own document; manual add and remove return 410 | `backend/app/modules/store/routes/stock.py:43`, `backend/app/modules/store/routes/stock.py:283` |
| Posting period lock | No movement may be dated in a period Finance closed | `backend/app/modules/store/services/posting_period.py:1` |

## 4. Roles and permissions

### Tabs

The Store module is registered with these tabs and actions (`backend/app/core/permission_registry.py:187`). The action sets are `CRUD` (view, create, edit, delete), `WORKFLOW` (view, create, edit, delete, approve, reject, export, print), `SETTINGS` (view, edit) and `V` (view) (`backend/app/core/permission_registry.py:31`).

| Tab | Tab id | Actions | Source |
|---|---|---|---|
| Item Master | `items` | CRUD plus export, import | `backend/app/core/permission_registry.py:189` |
| Stock | `stock` | view, export, print | `backend/app/core/permission_registry.py:190` |
| Bins | `bins` | CRUD | `backend/app/core/permission_registry.py:193` |
| Movements | `movements` | view, export, print | `backend/app/core/permission_registry.py:194` |
| Adjustments | `adjustments` | WORKFLOW | `backend/app/core/permission_registry.py:195` |
| GRN & Quality check | `grn` | WORKFLOW | `backend/app/core/permission_registry.py:196` |
| Returns | `returns` | WORKFLOW | `backend/app/core/permission_registry.py:197` |
| Issues | `issues` | view, create, edit, delete, export, print (no approve or reject) | `backend/app/core/permission_registry.py:199` |
| Transfers | `transfers` | WORKFLOW | `backend/app/core/permission_registry.py:200` |
| Reservations | `reservations` | CRUD | `backend/app/core/permission_registry.py:201` |
| Settings gear | `settings` | view, edit | `backend/app/core/permission_registry.py:202` |
| Item Types | `item_types` | view | `backend/app/core/permission_registry.py:206` |
| Units of Measure | `uoms` | CRUD | `backend/app/core/permission_registry.py:207` |
| Categories | `categories` | CRUD | `backend/app/core/permission_registry.py:208` |
| Stores | `warehouses` | CRUD | `backend/app/core/permission_registry.py:209` |
| Issue Types | `issue_types` | view | `backend/app/core/permission_registry.py:210` |

### Features (sub-tabs, sections and extra actions)

| Tab | Feature id | Kind | Actions | Source |
|---|---|---|---|---|
| `items` | `plant_data` | section | view, edit | `backend/app/core/features/store.py:15` |
| `items` | `vendor_suggestions` | section | view | `backend/app/core/features/store.py:18` |
| `items` | `stock_values` | sensitive | view | `backend/app/core/features/store.py:21` |
| `stock` | `as_of` | section | view, export | `backend/app/core/features/store.py:30` |
| `stock` | `batches` | sub-tab | view | `backend/app/core/features/store.py:34` |
| `stock` | `serials` | sub-tab | view | `backend/app/core/features/store.py:36` |
| `stock` | `reorder` | sub-tab | view | `backend/app/core/features/store.py:38` |
| `issues` | `job_work` | sub-tab | view, create, export | `backend/app/core/features/store.py:45` |
| `issues` | `job_work_receipts` | action | view, create | `backend/app/core/features/store.py:49` |
| `adjustments` | `approver` | picker | view, create | `backend/app/core/features/store.py:57` |
| `adjustments` | `cycle_count` | sub-tab | view, create, edit, submit, cancel | `backend/app/core/features/store.py:61` |
| `adjustments` | `quarantine_clear` | action | view, create | `backend/app/core/features/store.py:65` |
| `adjustments` | `batch_status` | action | view, edit | `backend/app/core/features/store.py:68` |
| `transfers` | `dispatch` | action | view, edit | `backend/app/core/features/store.py:75` |
| `transfers` | `receive` | action | view, edit | `backend/app/core/features/store.py:78` |
| `transfers` | `bin_moves` | action | view, create | `backend/app/core/features/store.py:81` |
| `grn` | `inspection` | action | view, approve | `backend/app/core/features/store.py:88` |
| `grn` | `return_to_vendor` | action | view, create | `backend/app/core/features/store.py:91` |
| `grn` | `reverse` | action | view, approve | `backend/app/core/features/store.py:94` |
| `grn` | `mill_tc` | action | view, create | `backend/app/core/features/store.py:97` |
| `grn` | `before_po` | sub-tab | view, create | `backend/app/core/features/store.py:100` |

Labels and hints for every tab and feature are in the generated [permissions.md](../../03-reference/permissions.md). A feature action may inherit the tab action that guarded it before features existed, so roles never customised keep their access (`backend/app/core/features/store.py:3`).

### Rules that apply across the module

| Rule | Source |
|---|---|
| The matrix tick decides. The "Store Manager" user flag is not a gate for adjustments or issues. Admin status alone does not approve a document | `backend/app/modules/store/services/approvals.py:108`, `backend/app/modules/store/routes/material_issues.py:442`, `backend/app/modules/store/routes/stock_adjustments.py:154` |
| Master data lookups (items, categories, units, stores, balances, bins, serials available, item types) are open to any user who can open at least one portal module | `backend/app/modules/store/access.py:16`, `backend/app/modules/store/access.py:19` |
| Documents are filtered by the user's data scope: the creator, plant, or an assigned role in the document (for transfers: sending plant, receiving plant, receiving manager, approvers) | `backend/app/modules/store/access.py:123`, `backend/app/modules/store/access.py:130` |
| Store data scope: `organization` sees every store; `multi_plant` sees their plant and assigned plants; `plant`, `department`, `assigned` and `own` see the stores of their own plant; a user with no plant sees no store; a store with no plant is visible to organization-wide users only | `backend/app/modules/store/services/plant_access.py:1` |
| A store manager may be set or changed by an admin only. A non-admin cannot make themselves the manager, and can create a store only in their own plant | `backend/app/modules/store/routes/locations.py:23`, `backend/app/modules/store/routes/locations.py:76` |
| Money fields (rates, values, stock value, job work values) are blanked without the `stock_values` feature | `backend/app/modules/store/services/stock_values.py:8` |
| A role can restrict item type, issue type, MRP type and make-or-buy values. The server refuses a value not allowed | `backend/app/core/features/store.py:127`, `backend/app/modules/store/routes/items.py:525` |
| Cancel, edit, and delete scope: "change only own" is the role's Delete scope, not a fixed rule. Items, stores, categories and units use `ensure_can_delete` | `backend/app/modules/store/routes/items.py:613`, `backend/app/modules/store/routes/locations.py:122` |

## 5. Approvals

Store documents use the central approval engine. The workflows start off by default, and an admin switches each on. While a workflow is off, a submitted document is approved at once and posts (`backend/app/modules/organization/services/approval_engine.py:52`, `backend/app/modules/organization/services/approval_engine.py:789`).

| Document | Approval type | Approver | Source |
|---|---|---|---|
| Material return | `store.material_return` | Store in-charge for source "Other"; department head for condition "Damaged"; designated users for condition "Rejected (quality)". No approver for source "issue" with condition "good" | `backend/app/modules/store/services/approvals.py:77`, `docs/03-reference/approval-types.md:56` |
| Stock adjustment (including physical count differences) | `store.stock_adjustment` | The Store manager named on the adjustment | `backend/app/modules/store/services/approvals.py:101`, `docs/03-reference/approval-types.md:57` |
| Stock transfer | `store.stock_transfer` | Manager of the sending store, plus any holder of `store:transfers:approve` | `backend/app/modules/store/services/approvals.py:137`, `docs/03-reference/approval-types.md:58` |

The only `engine.submit` calls in the Store routes are for returns, adjustments, physical counts (which raise an adjustment) and transfers (`backend/app/modules/store/routes/material_returns.py:399`, `backend/app/modules/store/routes/stock_adjustments.py:295`, `backend/app/modules/store/routes/physical_counts.py:287`, `backend/app/modules/store/routes/stock_transfers.py:317`). Material issues post at once (`backend/app/modules/store/services/approvals.py:27`). The Store routes for GRNs, Before PO receipts, job work, reservations and the Item Master call no approval engine. The creator never approves their own document (`backend/app/modules/store/routes/stock_adjustments.py:126`, `backend/app/modules/store/routes/material_returns.py:436`, `backend/app/modules/store/routes/stock_transfers.py:192`).

## 6. Numbering and generated documents

| Item | Format | Source |
|---|---|---|
| Item code | Global running number 01, 02, ... 99, 100 | `backend/app/modules/store/service.py:164` |
| Material issue | `MI-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:22` |
| Material return | `MR-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:92` |
| Stock transfer | `ST-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:36` |
| Stock adjustment | `SA-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:50` |
| Physical count | `PC-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:64` |
| Reservation | `RES-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:75` |
| Stock entry (history) | `SE-[YEAR]-[NNNN]` | `backend/app/modules/store/service.py:179` |
| Batch | `BT-[YEAR]-[NNNN]` | `backend/app/modules/store/services/batches.py:38` |
| Bin move | `BM-[YEAR]-[NNNN]` | `backend/app/modules/store/services/bins.py:174` |
| Job work receipt | `JWR-[YEAR]-[NNNN]` | `backend/app/modules/store/services/job_work.py:59` |
| Tax invoice on a transfer | `BT<state>/<FY>/<NNNN>` | `backend/app/modules/store/services/transfer_gst.py:88` |
| GRN, Before PO receipt, return to vendor | `GRN-`, `BPO-`, `RTV-` with year and number (Procurement code) | `backend/app/modules/p2p/service.py:76`, `backend/app/modules/p2p/pre_po.py:32`, `backend/app/modules/p2p/service.py:90` |

Year sequences are scoped per year and generated under a database advisory lock (`backend/app/modules/store/service.py:17`, `backend/app/modules/store/service.py:19`). Generated documents are the Stock Transfer Note, the job work delivery challan (managed Word documents) and the ISO registers F/STR/02 to F/STR/06 (Excel). See [transfers.md](transfers.md), [job-work.md](job-work.md) and [settings-and-registers.md](settings-and-registers.md).

## 7. Links to other modules

| Module | Reads from or writes to | Source |
|---|---|---|
| Procurement | GRN, Before PO receipt, return to vendor, issue from stock, PR and PO lines carry the Item Master id, vendor master, reorder on-order quantities. A PO is shown to Store users by its Tally number first, with the portal number small beside it, once Accounts have uploaded the Tally PO (see [receipts.md](receipts.md), section 6) | `backend/app/modules/p2p/routes/goods_receipts.py:724`, `backend/app/modules/store/services/reorder.py:34`, `backend/app/modules/p2p/po_ref.py:3` |
| Quality | Inspection lots, NCR dispositions, dispatch release, job work inspection lots | `backend/app/modules/quality/services/lots.py:81`, `backend/app/modules/store/routes/stock.py:330` |
| Finance | GST rate master, ledgers, credit check on dispatch, debit note on return to vendor, posting periods | `backend/app/modules/store/routes/items.py:224`, `backend/app/modules/store/routes/material_issues.py:488`, `backend/app/modules/p2p/routes/vendor_returns.py:86` |
| Production | Work order issues and output post to the ledger | `backend/app/modules/production/routes/work_orders.py:730` |
| Maintenance | Work order spares post to the ledger; maintenance issue type | `backend/app/modules/maintenance/routes/work_orders.py:726`, `backend/app/modules/store/issue_forms.py:65` |
| ERP (service) | Spares issue booked on a service request | `backend/app/modules/erp/spares.py:132` |
| Projects | Project holds, project reservations, dispatch lifecycle | `backend/app/modules/store/services/project_stock.py:1` |
| Organization | Plants, departments, approval engine, roles and data scope | `backend/app/modules/store/access.py:114`, `backend/app/modules/store/services/approvals.py:1` |

## 8. Rules and limits

| Rule | Source |
|---|---|
| Stock never goes negative; allow-negative-stock is locked off | `backend/app/modules/store/services/stock_ledger.py:244`, `backend/app/modules/store/settings.py:25` |
| Stock cannot move in a closed period, into an inactive store, or for an item under an open physical count | `backend/app/modules/store/services/stock_ledger.py:156`, `backend/app/modules/store/services/stock_ledger.py:178`, `backend/app/modules/store/services/stock_ledger.py:188` |
| Issue, return, adjustment, transfer and issue-related dates cannot be in the future | `backend/app/modules/store/routes/material_issues.py:437`, `backend/app/modules/store/routes/material_returns.py:278`, `backend/app/modules/store/routes/stock_adjustments.py:237`, `backend/app/modules/store/routes/stock_transfers.py:244` |
| Import and export limits: item import 5000 rows; opening stock import 5000 rows; issue lines 1000; reservation lines 1000; job work output lines 200; movement export 50,000 rows; register range 366 days; item photo 5 MB; mill certificate 15 MB; stock entry attachments 10 files of 15 MB | `backend/app/modules/store/routes/item_import.py:80`, `backend/app/modules/store/routes/stock_import.py:41`, `backend/app/modules/store/routes/material_issues.py:266`, `backend/app/modules/store/routes/stock_reservations.py:145`, `backend/app/modules/store/routes/job_work.py:178`, `backend/app/modules/store/routes/stock.py:247`, `backend/app/modules/store/services/iso_registers.py:46`, `backend/app/modules/store/routes/item_photo.py:20`, `backend/app/modules/store/routes/batches.py:28`, `backend/app/modules/store/routes/stock_entries.py:32` |
| Multi-line documents post in a fixed item and store order to avoid deadlocks | `backend/app/modules/store/services/valuation.py:75`, `backend/app/modules/store/routes/stock_transfers.py:363` |
| A document that already moved stock cannot be silently edited. Issues have no edit or cancel; corrections are returns and adjustments | `backend/app/modules/store/services/approvals.py:27` |
| Files (photos, certificates, attachments) are stored in SharePoint. Without SharePoint storage configured, the upload returns 503 | `backend/app/modules/store/routes/item_photo.py:31`, `backend/app/modules/store/routes/batches.py:191` |
| An approval request that cannot find an approver is refused with a 422 and hints | `backend/app/modules/store/routes/material_returns.py:165`, `backend/app/modules/store/routes/material_returns.py:405` |

## 9. Not built or switched off

| Item | State | Source |
|---|---|---|
| Free-form stock entry and manual transactions | Removed; return 410 | `backend/app/modules/store/routes/stock.py:283`, `backend/app/modules/store/routes/stock_entries.py:158` |
| Weighted-average valuation | Off by default; no mounted settings endpoint to switch it | `backend/app/modules/store/settings.py:5`, `backend/app/modules/store/settings.py:16` |
| In-transit stock list | The endpoint exists; no screen calls it | `backend/app/modules/store/routes/in_transit.py:18`, `frontend/src/lib/mmLogisticsApi.ts:125` |
| Approval of material issues | Not present | `backend/app/modules/store/services/approvals.py:27` |
| Issue Rules and Plant Access settings | Retired and replaced by the issue form standard and the central data scope | `backend/app/modules/store/routes/settings.py:1`, `backend/app/modules/store/services/plant_access.py:1` |
| Approval workflows | Off by default until an admin switches each on | `backend/app/modules/organization/services/approval_engine.py:52` |
| Item photo and batch or serial fields in the item import | Not supported | `backend/app/modules/store/routes/item_import.py:46` |
| Batch-tracked and serial-numbered items on a Before PO receipt | Refused | `backend/app/modules/store/routes/pre_po_receipts.py:221` |
| Edit or re-submit of a transfer; reversal of a job work receipt | No endpoint in the Store API | [api/store.md](../../03-reference/api/store.md) |
| Empty route directories | See section 2 | `frontend/src/app/dashboard/store/` |

## Open questions

Each question lists what was checked. The detail is in the sub-document named.

1. Is the approval workflow for material returns, stock adjustments and stock transfers switched on in the live system? The engine default is off (`backend/app/modules/organization/services/approval_engine.py:52`). The live database state cannot be read from the code. See [issues-and-returns.md](issues-and-returns.md).
2. How is `valuation_enabled` switched on? The setting defaults to false, and the Store settings docstring says no settings router is mounted (`backend/app/modules/store/settings.py:5`). Checked `backend/app/main.py` router includes and the migration that introduced it. See [stock-control.md](stock-control.md).
3. Screen and message texts that no longer match the code:
   - The Add Item subtitle says the code is "from type + category" (`frontend/src/app/dashboard/store/new/page.tsx:137`), while the code is one global number (`backend/app/modules/store/service.py:142`).
   - The fixed-list error mentions "Store › Settings › Issue Rules" (`backend/app/modules/store/routes/doc_types.py:175`), a screen that was retired (`backend/app/modules/store/routes/settings.py:1`).
   - The 410 message says opening stock is loaded "by an admin" (`backend/app/modules/store/routes/stock.py:47`), while the route needs `store` / `adjustments` / `create` (`backend/app/modules/store/routes/stock_import.py:64`).
   - A comment on the store route says the manager may post manual stock entries (`backend/app/modules/store/routes/locations.py:21`), a feature that no longer exists.
4. The `status` column defaults differ between the application and the database for transfers and adjustments: the application default is `pending_approval`, the server default is `received` or `approved` (`backend/app/modules/store/models/stock_transfer.py:39`, `backend/app/modules/store/models/stock_adjustment.py:38`). Checked the models only. The owner should confirm the database defaults are only for rows that existed before approval was added.
5. Does the tab `settings` (view, edit) enforce anything? No Store route reaches a successful `settings` Edit check (`backend/app/modules/store/routes/doc_types.py:98`). See [settings-and-registers.md](settings-and-registers.md).
6. The inspection and reversal endpoints of a GRN depend on both the GRN view tick and the feature tick. See [receipts.md](receipts.md).
