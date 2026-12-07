---
doc_id: ERP-MOD-P2P-010
title: Procurement - PO reports, MIS and tracking views
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, management, Finance team, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/routes/po_reports.py, backend/app/modules/p2p/po_tracking.py, backend/app/modules/p2p/routes/mis.py, backend/app/modules/p2p/reports/purchase_tracking.py, backend/app/modules/p2p/pricing.py, frontend/src/components/p2p/POTrackingList.tsx, frontend/src/components/p2p/POTrackingDetail.tsx, frontend/src/app/dashboard/p2p/mis/page.tsx, frontend/src/components/p2p/PurchaseTrackingExportDialog.tsx
---

# Procurement - PO reports, MIS and tracking views

This document describes the views built on purchase orders and requisitions: the PO tracking list (All POs), the PO line view (open items), the PO history, the M.I.S Report with its Excel export, and the Purchase tracking Excel. For each one it states the permission, the data scope, the filters, the limits and the figures.

Related documents: [Purchase orders](purchase-orders.md) (PO statuses and tracking stages), [PO amendments](po-amendments.md), [Service entries and landed cost](service-entries-and-landed-cost.md). Generated references: [Procurement API](../../03-reference/api/p2p.md), [permissions](../../03-reference/permissions.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

These views follow a requisition from approval through RFQ, PO, goods receipt and invoice. They read records of Procurement, Store (goods receipts) and Finance (vendor invoice lines). They write nothing: every route of the reporting files is a GET (`backend/app/modules/p2p/routes/mis.py:261`, `backend/app/modules/p2p/routes/mis.py:483`, `backend/app/modules/p2p/routes/mis.py:691`, `backend/app/modules/p2p/routes/po_reports.py:210`, `backend/app/modules/p2p/routes/po_reports.py:335`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| All POs | `/dashboard/p2p/purchase-orders` (view "All POs") | Tracking list of every PO with stage, delivery, progress and value. A PO row opens the side detail. A link `?po=<signed reference>` on the page opens that PO (searching for its number when it is on another page) | `frontend/src/app/dashboard/p2p/purchase-orders/page.tsx:64`, `frontend/src/components/p2p/POTrackingList.tsx:80`, `frontend/src/components/p2p/POTrackingList.tsx:107`, `frontend/src/components/p2p/POTrackingList.tsx:126` |
| PO side detail | opens from a row | Items, Receipts, Approval, Accounts, Documents, Timeline. The delivery figures and the Timeline use the PO history. The header also carries the PO actions of [Purchase orders](purchase-orders.md) (terms pages, Download PO + terms, Send to vendor) and, in the stage `reupload`, the button "Upload corrected Tally PO" for a user with `create` and `edit` on Purchase Orders | `frontend/src/components/p2p/POTrackingDetail.tsx:79`, `frontend/src/components/p2p/POTrackingDetail.tsx:147`, `frontend/src/components/p2p/POTrackingDetail.tsx:72`, `frontend/src/components/p2p/POTrackingDetail.tsx:178`, `frontend/src/components/p2p/POTrackingDetail.tsx:180` |
| M.I.S Report | `/dashboard/p2p/mis` | KPI chips, charts, period filter, Export and Purchase tracking Excel buttons | `frontend/src/app/dashboard/p2p/mis/page.tsx:119`, `frontend/src/app/dashboard/p2p/mis/page.tsx:150`, `frontend/src/app/dashboard/p2p/mis/page.tsx:158` |
| Purchase tracking Excel dialog | opens from the M.I.S page | Dates, requisition status, purchaser and vendor filters for the Excel | `frontend/src/components/p2p/PurchaseTrackingExportDialog.tsx:55`, `frontend/src/components/p2p/PurchaseTrackingExportDialog.tsx:102` |
| My Lines | `/dashboard/p2p/my-lines` | Reads the purchaser list from the tracking filters API | `frontend/src/app/dashboard/p2p/my-lines/page.tsx:142` |

The PO line view (open items) has an API and a client library, but no screen mounts it. The component `POOpenItems.tsx` exists and is imported nowhere (`frontend/src/lib/api.ts:2216`, `frontend/src/components/p2p/POOpenItems.tsx:128`). See section 9.

## 3. Catalogue

| View | Route | Permission | Data scope | Source |
|---|---|---|---|---|
| PO tracking list | `GET /api/v1/p2p/po-reports/tracking` | `view` on Purchase Orders | PO data scope for PO rows; requisition scope for the "awaiting PO" rows | `backend/app/modules/p2p/routes/po_reports.py:210`, `backend/app/modules/p2p/routes/po_reports.py:228`, `backend/app/modules/p2p/routes/po_reports.py:239`, `backend/app/modules/p2p/routes/po_reports.py:244` |
| Tracking filter options | `GET /api/v1/p2p/po-reports/tracking/filters` | `view` on Purchase Orders | Vendors and purchasers on the viewer's POs and awaiting vendors | `backend/app/modules/p2p/routes/po_reports.py:248`, `backend/app/modules/p2p/routes/po_reports.py:252`, `backend/app/modules/p2p/routes/po_reports.py:257` |
| PO line view | `GET /api/v1/p2p/po-reports/open-items` | `view` on Purchase Orders | PO data scope | `backend/app/modules/p2p/routes/po_reports.py:260`, `backend/app/modules/p2p/routes/po_reports.py:271`, `backend/app/modules/p2p/routes/po_reports.py:144` |
| PO line Excel | `GET /api/v1/p2p/po-reports/open-items/export` | `export` on Purchase Orders, and the Purchase Orders prices switch | PO data scope | `backend/app/modules/p2p/routes/po_reports.py:283`, `backend/app/modules/p2p/routes/po_reports.py:294`, `backend/app/modules/p2p/routes/po_reports.py:296` |
| PO history | `GET /api/v1/p2p/po-reports/{po_id}/history` | `view` on Purchase Orders and feature `p2p:purchase_orders.history:view` | The PO must be in the user's scope | `backend/app/modules/p2p/routes/po_reports.py:335`, `backend/app/modules/p2p/routes/po_reports.py:336`, `backend/app/modules/p2p/routes/po_reports.py:339`, `backend/app/modules/p2p/routes/po_reports.py:343` |
| MIS summary | `GET /api/v1/p2p/mis/summary` | `view` on M.I.S Report | Requisitions in the user's scope | `backend/app/modules/p2p/routes/mis.py:261`, `backend/app/modules/p2p/routes/mis.py:43`, `backend/app/modules/p2p/routes/mis.py:47`, `backend/app/modules/p2p/routes/mis.py:126` |
| MIS Excel | `GET /api/v1/p2p/mis/export` | `view` and `export` on M.I.S Report | Same | `backend/app/modules/p2p/routes/mis.py:483`, `backend/app/modules/p2p/routes/mis.py:492`, `backend/app/modules/p2p/routes/mis.py:494` |
| Purchase tracking Excel | `GET /api/v1/p2p/mis/purchase-tracking/export` | `view` on M.I.S Report and feature `p2p:mis.purchase_tracking:export` | Same | `backend/app/modules/p2p/routes/mis.py:691`, `backend/app/modules/p2p/routes/mis.py:700`, `backend/app/modules/p2p/routes/mis.py:705`, `backend/app/modules/p2p/reports/purchase_tracking.py:530` |

The Purchase Orders tab has the actions view, create, edit, delete, approve, reject, export, print, submit and cancel. The M.I.S Report tab has view and export (`backend/app/core/permission_registry.py:103`, `backend/app/core/permission_registry.py:106`). The feature `purchase_tracking` has the actions view and export, and the feature `history` has the action view (`backend/app/core/features/p2p.py:76`, `backend/app/core/features/p2p.py:95`).

The M.I.S rule is stated in the code: `view` on M.I.S Report decides alone, with no Purchase desk or approver-flag gate. Every figure is limited to the requisitions in the viewer's data scope (`backend/app/modules/p2p/routes/mis.py:47`, `backend/app/modules/p2p/routes/mis.py:126`).

The requisition data scope covers the user's own, assigned, department, plant or organization records according to the role, plus requisitions the user approves, is notified of, or (for Accounts PO makers) were sent to Accounts (`backend/app/modules/p2p/access.py:136`, `backend/app/modules/p2p/access.py:140`). A role with no scope set for the module gets the default scope `assigned` (`backend/app/core/config.py:63`).

## 4. PO tracking list (All POs)

### 4.1 What a row is

There is one row per PO, each with its own vendor, stage, delivery date, progress and value. A requisition with several POs has several rows. One extra row of `kind` "awaiting_po" exists per live hand-off (a vendor sent to Accounts, not taken back) that still has awarded quantity with no live PO (`backend/app/modules/p2p/po_tracking.py:313`, `backend/app/modules/p2p/po_tracking.py:326`, `backend/app/modules/p2p/po_tracking.py:368`, `backend/app/modules/p2p/po_tracking.py:385`). The stages and their rules are in [Purchase orders](purchase-orders.md), section 4.4. Two stages belong to a draft PO that Accounts uploaded: `buyer_terms` ("Waiting for purchaser's terms") while its purchaser adds the terms pages, and `reupload` ("Returned - Accounts to upload a corrected Tally PO") after an approver found a mistake in the Tally PO itself. The PO column `waiting_on` decides, and the stage is read before `returned` (`backend/app/modules/p2p/po_tracking.py:53`, `backend/app/modules/p2p/po_tracking.py:54`, `backend/app/modules/p2p/po_tracking.py:91`, `backend/app/modules/p2p/po_tracking.py:93`, `backend/app/modules/p2p/po_tracking.py:176`, `backend/app/modules/p2p/models/purchase_order.py:127`). The screen shows no progress bar for these two stages, and the Approval tab shows the earlier approval instead of an open request (`frontend/src/components/p2p/POTrackingList.tsx:63`, `frontend/src/components/p2p/POTrackingDetail.tsx:97`, `frontend/src/components/p2p/POTrackingDetail.tsx:264`).

A PO row carries the PO number, date, status, stage, amendment number, requisition number and status, purpose, charged-to project, vendor, purchaser, expected delivery, days to due, overdue and due-soon flags, line counts, ordered and delivered quantity (only when all lines share one unit), delivered percent, total value, open value, last receipt date and last activity (`backend/app/modules/p2p/po_tracking.py:523`, `backend/app/modules/p2p/po_tracking.py:537`, `backend/app/modules/p2p/po_tracking.py:541`). Each PO row also carries the Tally PO number next to the portal number (see [Purchase orders](purchase-orders.md), section 10).

**Billed column (2026-12-07).** Each PO row carries `bill_status`, `invoiced_qty` and `to_invoice_qty`, in quantities only, never amounts. It shows Accounts how far billing has gone up to the vendor bill (`backend/app/modules/p2p/po_tracking.py:271`, `backend/app/modules/p2p/po_tracking.py:276`, `frontend/src/components/p2p/POTrackingList.tsx:41`).

| Value | Label on screen | Meaning |
|---|---|---|
| null | (empty) | The PO has no final approval yet (draft, in approval, returned, rejected, cancelled) or no lines; also every "awaiting PO" row |
| `not_billed` | Not billed | Nothing invoiced and nothing delivered yet |
| `received_not_billed` | Received, not billed | Goods delivered but nothing invoiced against the PO yet |
| `part_billed` | Part billed | Something is invoiced, but some delivered goods are still to invoice or ordered goods are not yet delivered and invoiced |
| `billed` | Billed | Every line invoiced for its full ordered quantity; for a short-closed or closed PO, for what was actually delivered |

Delivered means accepted less returned once inspected, or received while still in quality check, plus accepted service entries. Invoiced counts vendor invoices that are not cancelled (`backend/app/modules/p2p/po_tracking.py:276`, `frontend/src/components/p2p/POTrackingShared.tsx:82`).

### 4.2 Filters, sort and paging

Filtering, sorting and paging run on the server over everything the viewer may see (`backend/app/modules/p2p/po_tracking.py:399`, `backend/app/modules/p2p/po_tracking.py:433`). The parameters are `stage`, `search`, `vendor_id`, `buyer_id`, `overdue_only`, `due_soon_only`, `date_from`, `date_to` (PO date), `order_project_id`, `order_project_element_id`, `bill_status`, `sort`, `desc`, `skip` and `limit` (1 to 200, default 50) (`backend/app/modules/p2p/routes/po_reports.py:212`, `backend/app/modules/p2p/routes/po_reports.py:225`). The `stage` description lists the stages `buyer_terms` and `reupload` as well (`backend/app/modules/p2p/routes/po_reports.py:212`)..

| Rule | Source |
|---|---|
| A `stage` that is not a tracking stage gives 422 listing the valid stages | `backend/app/modules/p2p/routes/po_reports.py:235`, `backend/app/modules/p2p/routes/po_reports.py:236` |
| A `sort` outside `code`, `urgency`, `due`, `date`, `vendor`, `stage`, `value`, `progress` gives 422 | `backend/app/modules/p2p/routes/po_reports.py:237`, `backend/app/modules/p2p/routes/po_reports.py:238`, `backend/app/modules/p2p/po_tracking.py:261` |
| A `bill_status` other than `not_billed`, `part_billed`, `billed`, `received_not_billed` gives 422 listing them. With it set, awaiting rows are left out | `backend/app/modules/p2p/routes/po_reports.py:240`, `backend/app/modules/p2p/po_tracking.py:502` |
| A date that is not `YYYY-MM-DD` gives 422 | `backend/app/modules/p2p/routes/po_reports.py:195`, `backend/app/modules/p2p/routes/po_reports.py:201` |
| Search matches the PO number, the Tally PO number, vendor name, requisition number, project label, and any line's item name, part code or Item Master code (case-insensitive, wildcard characters escaped) | `backend/app/modules/p2p/po_tracking.py:424`, `backend/app/modules/p2p/po_tracking.py:427` |
| The purchaser of a PO (the filter `buyer_id`) is the RFQ's purchaser, else the PO's creator, else the requisition's assigned purchaser | `backend/app/modules/p2p/po_tracking.py:264`, `backend/app/modules/p2p/po_tracking.py:270` |
| The project filter matches POs with at least one line for the project or unit | `backend/app/modules/p2p/po_tracking.py:420`, `backend/app/modules/p2p/po_tracking.py:422` |
| The default order is the PO number in natural order (A to Z). Rows with no PO number (awaiting) come last | `backend/app/modules/p2p/po_tracking.py:491`, `backend/app/modules/p2p/po_tracking.py:494` |
| An awaiting row is never overdue or due soon. With a stage other than `awaiting_po` chosen, or with an overdue or due-soon filter, awaiting rows are left out | `backend/app/modules/p2p/po_tracking.py:462`, `backend/app/modules/p2p/po_tracking.py:463` |

### 4.3 Counters

The response gives the count per stage, `all`, `overdue`, `due_soon`, `open_value` and `due_soon_days` (`backend/app/modules/p2p/po_tracking.py:545`).

- The stage counts ignore the stage, overdue and due-soon choice and follow the other filters (`backend/app/modules/p2p/po_tracking.py:433`, `backend/app/modules/p2p/po_tracking.py:439`, `backend/app/modules/p2p/po_tracking.py:442`).
- Days to due is the expected delivery date minus today, only for POs in `with_vendor` or `partly_received` that have a balance and a delivery date. Overdue is below 0. Due soon is 0 to 7 days (`backend/app/modules/p2p/po_tracking.py:72`, `backend/app/modules/p2p/po_tracking.py:447`, `backend/app/modules/p2p/po_tracking.py:451`, `backend/app/modules/p2p/po_tracking.py:453`, `backend/app/modules/p2p/po_tracking.py:454`).
- Open value is the value still awaited from vendors: the balance of released POs in `with_vendor` and `partly_received`. Short-closed and closed POs are not counted (`backend/app/modules/p2p/po_tracking.py:443`, `backend/app/modules/p2p/po_tracking.py:455`).
- The delivered percent is weighted by line value, and by equal weight when nothing is priced (`backend/app/modules/p2p/po_tracking.py:215`, `backend/app/modules/p2p/po_tracking.py:222`).

The screen shows two count chips, All and "Awaiting PO (with Accounts)", and the Open value figure, on one row with the search box and the Filter button. Clicking a chip filters the list. The other statuses, Overdue and "Due in 7 days" are choices inside the Filter menu: Status, Delivery, Vendor, Purchaser, Bill status and Sort by, plus a PO date range ("PO from", "PO to") and a Project filter inside the same menu (`frontend/src/components/p2p/POTrackingList.tsx:214`, `frontend/src/components/p2p/POTrackingList.tsx:216`, `frontend/src/components/p2p/POTrackingList.tsx:217`, `frontend/src/components/p2p/POTrackingList.tsx:226`, `frontend/src/components/p2p/POTrackingList.tsx:229`, `frontend/src/components/p2p/POTrackingList.tsx:230`, `frontend/src/components/p2p/POTrackingList.tsx:232`, `frontend/src/components/p2p/POTrackingList.tsx:249`, `frontend/src/components/p2p/POTrackingList.tsx:257`). In the list the vendor and the requisition number are plain text; they open from inside the PO (`frontend/src/components/p2p/POTrackingList.tsx:313`, `frontend/src/components/p2p/POTrackingList.tsx:314`, `frontend/src/components/p2p/POTrackingList.tsx:317`). The list shows a scope note (`frontend/src/components/p2p/POTrackingList.tsx:268`).

### 4.4 Prices

The response passes through the Purchase Orders price mask, so `total_value` and `open_value` are blanked for a user who may not see PO prices (`backend/app/modules/p2p/routes/po_reports.py:245`, `backend/app/modules/p2p/pricing.py:30`).

## 5. PO line view (open items)

The view is one row per PO line, computed from the PO lines, their GRN lines that are not reversed, accepted service entries and vendor invoice lines that are not cancelled (`backend/app/modules/p2p/routes/po_reports.py:82`).

| Figure per line | Rule | Source |
|---|---|---|
| Ordered | The PO line quantity | `backend/app/modules/p2p/routes/po_reports.py:109` |
| Received, rejected, returned | Sums over GRN lines of GRNs that are not reversed | `backend/app/modules/p2p/routes/po_reports.py:96`, `backend/app/modules/p2p/routes/po_reports.py:99`, `backend/app/modules/p2p/routes/po_reports.py:100`, `backend/app/modules/p2p/routes/po_reports.py:101` |
| Delivered | For a line with a quality decision (`passed`, `failed`, `partial`): accepted minus returned, not below 0. Otherwise the received quantity. For a service line, accepted service entries are added to delivered and received | `backend/app/modules/p2p/routes/po_reports.py:45`, `backend/app/modules/p2p/routes/po_reports.py:102`, `backend/app/modules/p2p/routes/po_reports.py:103`, `backend/app/modules/p2p/routes/po_reports.py:105`, `backend/app/modules/p2p/routes/po_reports.py:106` |
| Invoiced | Sum of vendor invoice line quantity on invoices that are not cancelled | `backend/app/modules/p2p/routes/po_reports.py:49`, `backend/app/modules/p2p/routes/po_reports.py:55`, `backend/app/modules/p2p/routes/po_reports.py:56` |
| Open quantity and value | Ordered minus delivered, not below 0; value at the PO rate before GST | `backend/app/modules/p2p/routes/po_reports.py:110`, `backend/app/modules/p2p/routes/po_reports.py:111`, `backend/app/modules/p2p/routes/po_reports.py:121` |
| To invoice | Delivered minus invoiced, not below 0 | `backend/app/modules/p2p/routes/po_reports.py:122` |
| Days overdue | Days past the PO's expected delivery date while something is open | `backend/app/modules/p2p/routes/po_reports.py:112` |

Rules of the view (`open_items`):

- Only POs in the statuses `issued`, `acknowledged`, `partially_fulfilled` and `fulfilled` are read. Drafts and cancelled POs are not (`backend/app/modules/p2p/routes/po_reports.py:46`, `backend/app/modules/p2p/routes/po_reports.py:143`).
- By default only released POs count, because a PO still in approval is not an order yet. The tracking stage decides (`backend/app/modules/p2p/routes/po_reports.py:160`, `backend/app/modules/p2p/routes/po_reports.py:161`).
- A PO that is not in `with_vendor` or `partly_received` has no open balance. A short-closed PO shows the written-off quantity as `short_closed_qty`, and its open quantity, open value and days overdue become 0 (`backend/app/modules/p2p/routes/po_reports.py:168`, `backend/app/modules/p2p/routes/po_reports.py:170`, `backend/app/modules/p2p/routes/po_reports.py:171`).
- Filters: `vendor_id`, `vendor_name` (partial), `store_item_id`, `po_number` (partial), a PO date range, `overdue_only`, and `open_only` (default true; false lists every PO line) (`backend/app/modules/p2p/routes/po_reports.py:146`, `backend/app/modules/p2p/routes/po_reports.py:172`, `backend/app/modules/p2p/routes/po_reports.py:174`, `backend/app/modules/p2p/routes/po_reports.py:267`).
- The response adds `by_vendor` and `by_item` summaries (lines, open quantity, open value, overdue lines, longest delay), the total open value and the count of overdue lines. Summaries are sorted by open value, largest first (`backend/app/modules/p2p/routes/po_reports.py:180`, `backend/app/modules/p2p/routes/po_reports.py:192`, `backend/app/modules/p2p/routes/po_reports.py:274`).

The Excel export has the sheets "PO lines", "By vendor" and "By item", and is named `po_open_items.xlsx`. Cells pass through the spreadsheet-safe row writer (`backend/app/modules/p2p/routes/po_reports.py:305`, `backend/app/modules/p2p/routes/po_reports.py:309`, `backend/app/modules/p2p/routes/po_reports.py:315`, `backend/app/modules/p2p/routes/po_reports.py:332`). The export is refused with 403 when the user's role does not show Purchase Orders prices ("Use the on-screen report instead"), because it carries rates and values (`backend/app/modules/p2p/routes/po_reports.py:296`, `backend/app/modules/p2p/routes/po_reports.py:297`).

## 6. PO history

`GET /api/v1/p2p/po-reports/{po_id}/history` returns, per PO line, its summary figures and an event list sorted by date. The events are goods receipts, returns to vendor, service entries and vendor invoices booked against the line (`backend/app/modules/p2p/routes/po_reports.py:356`, `backend/app/modules/p2p/routes/po_reports.py:361`, `backend/app/modules/p2p/routes/po_reports.py:367`, `backend/app/modules/p2p/routes/po_reports.py:371`, `backend/app/modules/p2p/routes/po_reports.py:377`, `backend/app/modules/p2p/routes/po_reports.py:382`). A goods-receipt event carries the GRN number, received, accepted and rejected quantity, the vendor invoice number and delivery challan number, and the quality status. An invoice event carries the invoice number, quantity, taxable amount and match status (`backend/app/modules/p2p/routes/po_reports.py:362`, `backend/app/modules/p2p/routes/po_reports.py:378`).

The summary figures come from the line view with `released_only` off, and that view reads only POs in the statuses `issued`, `acknowledged`, `partially_fulfilled` and `fulfilled`. A draft or cancelled PO therefore has no summary in its history (`backend/app/modules/p2p/routes/po_reports.py:46`, `backend/app/modules/p2p/routes/po_reports.py:356`, `backend/app/modules/p2p/routes/po_reports.py:143`).

A service-entry event reads the attributes `entry_number` and `entry_date`, which the service entry model does not have (it has `ses_number` and `service_date`). The history therefore shows the document number as "SE #<id>" and the date as the creation date of the entry, not its SES number and service date (`backend/app/modules/p2p/routes/po_reports.py:373`, `backend/app/modules/p2p/routes/po_reports.py:375`, `backend/app/modules/p2p/models/service_entry.py:23`, `backend/app/modules/p2p/models/service_entry.py:29`).

The PO side detail uses this history for the delivery figures of each line and for the Timeline tab, together with the approval steps and the requisition history (`frontend/src/components/p2p/POTrackingDetail.tsx:79`, `frontend/src/components/p2p/POTrackingDetail.tsx:109`, `frontend/src/components/p2p/POTrackingDetail.tsx:131`).

## 7. M.I.S Report

### 7.1 Period

The period is `daily`, `weekly`, `monthly`, `yearly` or `custom`. The reference date defaults to today. A weekly period starts on Monday. A custom period needs `date_from` and `date_to`, with `date_from` not after `date_to`. The errors are 400 (`backend/app/modules/p2p/routes/mis.py:37`, `backend/app/modules/p2p/routes/mis.py:53`, `backend/app/modules/p2p/routes/mis.py:56`, `backend/app/modules/p2p/routes/mis.py:58`, `backend/app/modules/p2p/routes/mis.py:63`). The default period is `weekly` (`backend/app/modules/p2p/routes/mis.py:263`).

### 7.2 Figures

The MIS counts requisitions, not POs. A requisition with several POs counts once in each figure.

| KPI | Rule | Source |
|---|---|---|
| PRs created | Requisitions created in the period | `backend/app/modules/p2p/routes/mis.py:145` |
| PRs approved | Not `rejected` or `cancelled`, with `approved_at` in the period | `backend/app/modules/p2p/routes/mis.py:146` |
| PRs rejected | Status `rejected` with `updated_at` in the period | `backend/app/modules/p2p/routes/mis.py:147` |
| PRs pending approval | All requisitions now in status `submitted` (not limited to the period) | `backend/app/modules/p2p/routes/mis.py:133`, `backend/app/modules/p2p/routes/mis.py:148` |
| POs raised | Requisitions whose `po_date` is in the period | `backend/app/modules/p2p/routes/mis.py:149` |
| POs approved | Requisitions in status `po_approved` whose latest PO approval time is in the period | `backend/app/modules/p2p/routes/mis.py:150`, `backend/app/modules/p2p/routes/mis.py:81` |
| PO pending approval | All requisitions now in status `po_raised` | `backend/app/modules/p2p/routes/mis.py:134`, `backend/app/modules/p2p/routes/mis.py:151` |

The trend gives, per day (per month for a yearly report), the requisitions created, approved and with a PO date. The category breakdown counts requisitions created per category. The approver-pending list counts, per approver and stage (the PO stages are named "Purchase Head", "Senior manager" and "Director" on the screen and in the Excel), the requisitions waiting for that person: from the engine request when there is one, from the older approval rows or flags otherwise, and every pending PO request of a requisition (`backend/app/modules/p2p/routes/mis.py:86`, `backend/app/modules/p2p/routes/mis.py:154`, `backend/app/modules/p2p/routes/mis.py:167`, `backend/app/modules/p2p/routes/mis.py:173`, `backend/app/modules/p2p/routes/mis.py:183`, `backend/app/modules/p2p/routes/mis.py:222`, `backend/app/modules/p2p/routes/mis.py:39`, `backend/app/modules/p2p/routes/mis.py:243`).

The summary route also accepts `category_code` and `department` filters. The screen sends only the period and, for a custom period, the two dates (`backend/app/modules/p2p/routes/mis.py:267`, `backend/app/modules/p2p/routes/mis.py:268`, `frontend/src/app/dashboard/p2p/mis/page.tsx:69`).

### 7.3 Excel export

`GET /api/v1/p2p/mis/export` builds one workbook with the sheets Summary (KPI scorecard with a chart), PR Details, PR Items, PO Approval Details, Trend, Category Breakdown and Approver Pending. The file is named `P2P_MIS_<period>_<start>_to_<end>.xlsx` (`backend/app/modules/p2p/routes/mis.py:434`, `backend/app/modules/p2p/routes/mis.py:585`, `backend/app/modules/p2p/routes/mis.py:610`, `backend/app/modules/p2p/routes/mis.py:622`, `backend/app/modules/p2p/routes/mis.py:630`, `backend/app/modules/p2p/routes/mis.py:647`, `backend/app/modules/p2p/routes/mis.py:664`, `backend/app/modules/p2p/routes/mis.py:683`).

- PR Details and PR Items carry the column "Purchaser" (the assigned purchaser, "Not assigned" when none). PR Details and PR Items list the requisitions created in the period. PO Approval Details lists requisitions that have a PO number and a PO date in the period (`backend/app/modules/p2p/routes/mis.py:563`, `backend/app/modules/p2p/routes/mis.py:568`, `backend/app/modules/p2p/routes/mis.py:576`, `backend/app/modules/p2p/routes/mis.py:611`, `backend/app/modules/p2p/routes/mis.py:620`).
- The PO value column is blank, and its heading says "hidden - no price access", for a user without view of the Purchase Orders tab and its prices switch. The check is the strict one, so a user without `view` on Purchase Orders is also blanked (`backend/app/modules/p2p/routes/mis.py:498`, `backend/app/modules/p2p/routes/mis.py:569`, `backend/app/modules/p2p/routes/mis.py:580`, `backend/app/modules/p2p/pricing.py:54`, `backend/app/modules/p2p/pricing.py:59`).
- The PO Approval Details sheet has the columns "Purchase Head Approved", "Senior manager Approved" and "Director Approved". The PO Approvers text of a requisition on the current approval scheme ends with "Director: ...", which reads "Any Director — Pending" while the final approval is open. For the project types with their own PO role sets it ends with "Senior manager: ..." ("Any Senior manager — Pending"), and older requisitions list the three role stamps Purchase Head, Senior manager and Director (`backend/app/modules/p2p/routes/mis.py:536`, `backend/app/modules/p2p/routes/mis.py:537`, `backend/app/modules/p2p/routes/mis.py:542`, `backend/app/modules/p2p/routes/mis.py:543`, `backend/app/modules/p2p/routes/mis.py:624`).
- Where a requisition has several POs, the PO number in these sheets comes from the requisition header, which holds the PO numbers joined together (`backend/app/modules/p2p/po_split.py:307`).

The page buttons follow the same ticks: Export needs `export` on M.I.S Report, and "Purchase tracking Excel" needs the feature `purchase_tracking` export (`frontend/src/app/dashboard/p2p/mis/page.tsx:150`, `frontend/src/app/dashboard/p2p/mis/page.tsx:158`).

## 8. Purchase tracking Excel

Purpose: where every requisition line stands, from the requisition to the goods receipt, in one workbook (`backend/app/modules/p2p/reports/purchase_tracking.py:1`).

### 8.1 Grain and rows

There is one row per requisition line and live (not cancelled) PO line. A line with no PO is one row: its vendor and quoted rate come from the awarded quotation, and its current stage says "With Accounts - PO not uploaded yet" when the vendor was sent to Accounts (`backend/app/modules/p2p/reports/purchase_tracking.py:194`, `backend/app/modules/p2p/reports/purchase_tracking.py:380`, `backend/app/modules/p2p/reports/purchase_tracking.py:387`, `backend/app/modules/p2p/reports/purchase_tracking.py:410`). Draft requisitions are not tracked (`backend/app/modules/p2p/reports/purchase_tracking.py:529`).

The sheets are Summary (counts, by line status, by purchaser) and "Purchase tracking" (the rows). The Summary counts are per requisition line, so a line on two POs counts once. The Summary figures are: requisition lines, with RFQ, sent to Accounts, PO uploaded, PO approved, sent to store, goods received in full, and closed short (`backend/app/modules/p2p/reports/purchase_tracking.py:568`, `backend/app/modules/p2p/reports/purchase_tracking.py:572`, `backend/app/modules/p2p/reports/purchase_tracking.py:573`, `backend/app/modules/p2p/reports/purchase_tracking.py:574`, `backend/app/modules/p2p/reports/purchase_tracking.py:575`, `backend/app/modules/p2p/reports/purchase_tracking.py:578`, `backend/app/modules/p2p/reports/purchase_tracking.py:587`).

The columns of the rows are: PR no., PR date, Required by, Requester, Department, Purpose, Project / charged to, Line #, Item code, Item, Qty, Unit, Line status, Purchaser, PR approval status, PR approvers, RFQ, RFQ no., RFQ stage, Sent to Accounts, Vendor, Quoted rate, PO no., Tally PO no., PO date, PO qty, PO rate, PO line value (excl. GST), PO uploaded, PO uploaded by, PO uploaded on, PO approval status, PO approvers, Sent to store, GRN, GRN nos., Received qty, Balance, Closed short qty, Current stage, Days in stage, and PR link (`backend/app/modules/p2p/reports/purchase_tracking.py:82`, `backend/app/modules/p2p/reports/purchase_tracking.py:85`). The Summary tables are headed "By line status" and "By purchaser" (`backend/app/modules/p2p/reports/purchase_tracking.py:500`). A line whose RFQ has no stage and is not a draft shows the RFQ stage "Legacy RFQ (purchaser uploads the PO)" (`backend/app/modules/p2p/reports/purchase_tracking.py:333`).

Rules for the figures:

| Figure | Rule | Source |
|---|---|---|
| Received qty | Accepted minus returned once decided, otherwise received, over GRNs that are not reversed | `backend/app/modules/p2p/reports/purchase_tracking.py:209`, `backend/app/modules/p2p/reports/purchase_tracking.py:211`, `backend/app/modules/p2p/reports/purchase_tracking.py:212` |
| GRN | "Full" when received covers ordered, "Partial" when anything or any GRN exists, otherwise "No" | `backend/app/modules/p2p/reports/purchase_tracking.py:438` |
| Balance | Ordered minus received minus closed short, not below 0 | `backend/app/modules/p2p/reports/purchase_tracking.py:439` |
| Sent to store | For an Accounts PO: the Move to GRN date. For another released PO: the approval completion date, else the PO date | `backend/app/modules/p2p/reports/purchase_tracking.py:428`, `backend/app/modules/p2p/reports/purchase_tracking.py:430`, `backend/app/modules/p2p/reports/purchase_tracking.py:431` |
| PO approval status | "Not sent for approval" for a draft; the approval request status; "Approved outside the portal" for a `tally` PO; "Approved (before approval workflows)" or "Waiting for approval" when there is no request | `backend/app/modules/p2p/reports/purchase_tracking.py:320`, `backend/app/modules/p2p/reports/purchase_tracking.py:322`, `backend/app/modules/p2p/reports/purchase_tracking.py:326`, `backend/app/modules/p2p/reports/purchase_tracking.py:327` |
| Days in stage | Days since the stage began: for `buyer_terms` since Accounts uploaded the Tally PO, for `reupload` since the approvers returned it. Empty for the stages `received`, `closed`, `short_closed`, `cancelled`, `rejected`, `issued_from_stock` and the requisition states rejected and cancelled | `backend/app/modules/p2p/reports/purchase_tracking.py:74`, `backend/app/modules/p2p/reports/purchase_tracking.py:445`, `backend/app/modules/p2p/reports/purchase_tracking.py:447`, `backend/app/modules/p2p/reports/purchase_tracking.py:459` |

### 8.2 Window, filters and limits

| Rule | Status | Source |
|---|---|---|
| The window is the requisition creation date. The default is the 90 days before `date_to`, and `date_to` defaults to today (Indian time) | | `backend/app/modules/p2p/reports/purchase_tracking.py:55`, `backend/app/modules/p2p/reports/purchase_tracking.py:103`, `backend/app/modules/p2p/reports/purchase_tracking.py:106`, `backend/app/modules/p2p/reports/purchase_tracking.py:107` |
| From date after To date | 422 | `backend/app/modules/p2p/reports/purchase_tracking.py:108`, `backend/app/modules/p2p/reports/purchase_tracking.py:109` |
| The window is at most 366 days | 422 | `backend/app/modules/p2p/reports/purchase_tracking.py:51`, `backend/app/modules/p2p/reports/purchase_tracking.py:112`, `backend/app/modules/p2p/reports/purchase_tracking.py:113` |
| `pr_status` must be a requisition status other than draft; `line_state` must be a known line status | 422 | `backend/app/modules/p2p/reports/purchase_tracking.py:119`, `backend/app/modules/p2p/reports/purchase_tracking.py:120`, `backend/app/modules/p2p/reports/purchase_tracking.py:123` |
| Too many lines before the rows are built (more than three times the row limit) | 422 | `backend/app/modules/p2p/reports/purchase_tracking.py:54`, `backend/app/modules/p2p/reports/purchase_tracking.py:535`, `backend/app/modules/p2p/reports/purchase_tracking.py:536` |
| At most 20,000 rows after the purchaser, vendor and line-status filters | 422 | `backend/app/modules/p2p/reports/purchase_tracking.py:52`, `backend/app/modules/p2p/reports/purchase_tracking.py:548`, `backend/app/modules/p2p/reports/purchase_tracking.py:549` |

The filters are `pr_status`, `line_state`, `buyer_id` (the purchaser) and `vendor_id`. The vendor filter matches any vendor on the line's POs or awards (`backend/app/modules/p2p/reports/purchase_tracking.py:531`, `backend/app/modules/p2p/reports/purchase_tracking.py:542`, `backend/app/modules/p2p/reports/purchase_tracking.py:544`, `backend/app/modules/p2p/reports/purchase_tracking.py:546`). The dialog offers the filters Requisition status, Purchaser ("All purchasers") and Vendor, and checks the dates and the 366-day span before it asks the server (`frontend/src/components/p2p/PurchaseTrackingExportDialog.tsx:55`, `frontend/src/components/p2p/PurchaseTrackingExportDialog.tsx:108`, `frontend/src/components/p2p/PurchaseTrackingExportDialog.tsx:109`).

### 8.3 Prices

The quoted rate needs the R.F.Q prices switch. The PO rate and PO line value need the Purchase Orders prices switch. Both use the strict check: the user must hold `view` on the tab and its switch, or `edit` on the tab. A cell without access is blank and the heading says "(hidden - no price access)" (`backend/app/modules/p2p/reports/purchase_tracking.py:58`, `backend/app/modules/p2p/reports/purchase_tracking.py:87`, `backend/app/modules/p2p/reports/purchase_tracking.py:89`, `backend/app/modules/p2p/reports/purchase_tracking.py:525`, `backend/app/modules/p2p/reports/purchase_tracking.py:526`, `backend/app/modules/p2p/pricing.py:59`).

### 8.4 Data scope

Only requisitions in the viewer's Procurement data scope appear (`backend/app/modules/p2p/reports/purchase_tracking.py:530`). The route needs `view` on M.I.S Report and the feature `purchase_tracking` export (`backend/app/modules/p2p/routes/mis.py:700`, `backend/app/modules/p2p/routes/mis.py:705`).

## 9. Not built or switched off

- The PO line view has no screen. The component `POOpenItems.tsx` is not imported anywhere, and the API methods are defined (`frontend/src/components/p2p/POOpenItems.tsx:128`, `frontend/src/lib/api.ts:2216`).
- The MIS screen sends no category or department filter, although the API accepts them (section 7.2).
- The M.I.S load error text on the screen says "Purchase module or PO approver access is required", while the server rule is `view` on M.I.S Report (`frontend/src/app/dashboard/p2p/mis/page.tsx:78`, `backend/app/modules/p2p/routes/mis.py:47`).
- The status `acknowledged` is read by the views and set by no code found (see [Purchase orders](purchase-orders.md), section 4.1) (`backend/app/modules/p2p/routes/po_reports.py:46`).

## 10. Validations and errors

| Case | Status and text | Source |
|---|---|---|
| Tracking `stage` unknown | 422 "'<stage>' is not a PO stage — use one of: ..." | `backend/app/modules/p2p/routes/po_reports.py:236` |
| Tracking `sort` unknown | 422 "Cannot sort by '<sort>' — use one of: ..." | `backend/app/modules/p2p/routes/po_reports.py:238` |
| Bad date in a filter | 422 "'<date>' is not a valid <field> — use YYYY-MM-DD." | `backend/app/modules/p2p/routes/po_reports.py:201` |
| Open-items export without prices | 403 "The open-items export carries PO rates and values ..." | `backend/app/modules/p2p/routes/po_reports.py:297` |
| PO history for an unknown PO | 404 "Purchase order #<id> not found — it may have been deleted. Reload the list." | `backend/app/modules/p2p/routes/po_reports.py:342` |
| MIS invalid period | 400 | `backend/app/modules/p2p/routes/mis.py:53` |
| MIS custom period without both dates, or reversed | 400 | `backend/app/modules/p2p/routes/mis.py:56`, `backend/app/modules/p2p/routes/mis.py:58` |
| Purchase tracking window or size | 422 with what to change | section 8.2 |

## 11. Links to other modules

| Reads from | What | Source |
|---|---|---|
| Store | GRN lines (received, accepted, rejected, returned, quality status), Return to Vendor lines, GRN dates | `backend/app/modules/p2p/routes/po_reports.py:70`, `backend/app/modules/p2p/routes/po_reports.py:350` |
| Finance | Vendor invoice lines by PO line (invoiced quantity, taxable amount, match status) | `backend/app/modules/p2p/routes/po_reports.py:49`, `backend/app/modules/p2p/routes/po_reports.py:378`, `backend/app/modules/p2p/routes/po_reports.py:381` |
| Approval engine | The status and steps of the PR and PO requests | `backend/app/modules/p2p/reports/purchase_tracking.py:144`, `backend/app/modules/p2p/po_tracking.py:126` |
| RFQ and hand-offs | Awards, vendors sent to Accounts, reopen requests | `backend/app/modules/p2p/po_tracking.py:303`, `backend/app/modules/p2p/po_tracking.py:313` |

## Open questions

- The tracking list screen comment says the counters follow the active filters, while the server ignores the stage, overdue and due-soon choice for the stage counts (`frontend/src/components/p2p/POTrackingList.tsx:210`, `backend/app/modules/p2p/po_tracking.py:439`). Which behaviour is intended?
- Should the PO line view get a screen? The API, the Excel export and an unmounted component exist. Looked at: every import of `POOpenItems` and every call of `poReportsApi.openItems` under `frontend/src`.
- The MIS counts requisitions and reads the older approval stamps (Purchase Head, Senior manager, Director) as well as the engine's final approval time (`backend/app/modules/p2p/routes/mis.py:81`). With several POs per requisition, "POs approved" and "POs raised" count requisitions, not POs. Is a PO-level MIS wanted? Looked at: the figure code and the export sheets.
