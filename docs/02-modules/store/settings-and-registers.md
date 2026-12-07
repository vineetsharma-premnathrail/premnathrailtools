---
doc_id: ERP-MOD-STO-009
title: Store - Settings, role visibility, document types and ISO registers
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, store managers, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/p2p/po_ref.py, backend/app/modules/store/settings.py, backend/app/modules/store/routes/settings.py, backend/app/modules/store/routes/doc_types.py, backend/app/modules/store/models/doc_type.py, backend/app/modules/store/services/iso_registers.py, backend/app/core/features/store.py, frontend/src/components/store/StoreSettingsNav.tsx
---

# Store - Settings, role visibility, document types and ISO registers

This document covers the Store Settings area, the per-role screen visibility, the document type lists and the ISO store registers. The module overview is in [README.md](README.md). Generated references: [permissions](../../03-reference/permissions.md), [Store API](../../03-reference/api/store.md), [Store database](../../03-reference/database/store.md).

## 1. Screens

Settings opens from a gear next to the notification bell, not from a tab. Active on every settings sub-page, including the categories and stores routes that keep their older URLs (`frontend/src/components/store/StoreNav.tsx:57`, `frontend/src/components/store/StoreNav.tsx:114`).

| Section | Route | Purpose | Detail document | Source |
|---|---|---|---|---|
| Item Types | `/dashboard/store/settings/item-types` | Item type master | [item-master.md](item-master.md) | `frontend/src/components/store/StoreSettingsNav.tsx:12` |
| Units of Measure | `/dashboard/store/settings/uoms` | Unit master | [item-master.md](item-master.md) | `frontend/src/components/store/StoreSettingsNav.tsx:13` |
| Categories | `/dashboard/store/categories` | Category and subcategory master | [item-master.md](item-master.md) | `frontend/src/components/store/StoreSettingsNav.tsx:14` |
| Stores | `/dashboard/store/locations` | Store (location) master | [batches-serials-bins.md](batches-serials-bins.md) | `frontend/src/components/store/StoreSettingsNav.tsx:15` |
| Issue Types | `/dashboard/store/settings/issue-types` | Rename the fixed issue types | [issues-and-returns.md](issues-and-returns.md) | `frontend/src/components/store/StoreSettingsNav.tsx:16` |

`/dashboard/store/settings` redirects to the first section the user may view, and falls back to Item Types (`frontend/src/app/dashboard/store/settings/page.tsx:16`). The section list is filtered by the role's tab access (`frontend/src/components/store/StoreSettingsNav.tsx:25`).

## 2. What the Store settings contain

| Setting | Where | Behaviour | Source |
|---|---|---|---|
| Valuation switch and rate rules | Module settings of the settings framework (`store`) | Four keys: `valuation_enabled`, `valuation_cutover_date`, `require_rate_on_manual_receipt`, `allow_negative_stock`. See [stock-control.md](stock-control.md) section 9 | `backend/app/modules/store/settings.py:16`, `backend/app/modules/store/settings.py:29` |
| Plant label | `GET /store/settings/plant-access/me` | The text "Showing stock of: <plant>" on stock pages. The old Plant Access list is gone; plant visibility is the central data scope | `backend/app/modules/store/routes/settings.py:21`, `backend/app/modules/store/routes/settings.py:17` |
| Issue rules | Retired | What each issue type asks for is now fixed in code | `backend/app/modules/store/routes/settings.py:1`, `backend/app/modules/store/issue_forms.py:1` |
| Document type lists | `store_doc_types` | See section 4 | `backend/app/modules/store/models/doc_type.py:71` |

There is no mounted settings endpoint for the Store module. The settings docstring says so, and the generated API reference lists no `/store/settings` route other than the plant label (`backend/app/modules/store/settings.py:5`, see [api/store.md](../../03-reference/api/store.md)). Other modules mount the shared settings router (`backend/app/core/settings_framework.py:554`, `backend/app/modules/accounts/routes/settings.py:7`).

The table `store_settings` (model `StoreSetting`) holds single values by key. The model comments list the keys `adjustment_approver_ids`, `challan_rules`, `vendor_issue_types`, `return_date_issue_types` and `plant_access` (`backend/app/modules/store/models/setting.py:9`, `backend/app/modules/store/models/setting.py:21`). The code comment on adjustment approvers says the setting `adjustment_approver_ids` "was never read by any route" (`backend/app/modules/store/services/approvals.py:181`). The remaining keys belong to features that were retired (Issue Rules, Plant Access) (`backend/app/modules/store/routes/settings.py:1`, `backend/app/modules/store/services/plant_access.py:1`).

## 3. Who can do what

| Action | Permission | Source |
|---|---|---|
| Open the settings gear | `store` / `settings` view or any settings sub-tab view | `backend/app/core/permission_registry.py:202`, `frontend/src/app/dashboard/store/settings/page.tsx:15` |
| Item Types | View-only in the matrix; changes are portal admin only | `backend/app/core/permission_registry.py:206`, `backend/app/modules/store/routes/item_types.py:87` |
| Units of Measure | `uoms` view, create, edit, delete | `backend/app/core/permission_registry.py:207` |
| Categories | `categories` view, create, edit, delete | `backend/app/core/permission_registry.py:208` |
| Stores | `warehouses` view, create, edit, delete | `backend/app/core/permission_registry.py:209` |
| Issue Types | View-only in the matrix; rename is admin only | `backend/app/core/permission_registry.py:210`, `backend/app/modules/store/routes/doc_types.py:182` |
| Read the document type lists | `store` module access | `backend/app/modules/store/routes/doc_types.py:256` |

The tab `settings` has the actions view and edit (`backend/app/core/permission_registry.py:202`). The routes of the document type lists reach the tab `settings` Edit check only for the list `stock_entry` and only after the retired-list refusal, so the check cannot succeed in practice. The other lists are fixed and never reach it (`backend/app/modules/store/routes/doc_types.py:98`, `backend/app/modules/store/routes/doc_types.py:110`, `backend/app/modules/store/routes/doc_types.py:293`).

## 4. Document type lists

`store_doc_types` carries these lists, by `kind` (`backend/app/modules/store/models/doc_type.py:17`). Each row has `value` (stored on documents, never changes), `label`, `stock_effect`, `requires_issue`, `approver_rule`, `approver_user_ids` and `is_active` (`backend/app/modules/store/models/doc_type.py:71`). The kind and value pair is unique (`backend/app/modules/store/models/doc_type.py:73`).

| Kind | Status | Rows (default) | Source |
|---|---|---|---|
| `issue` | Fixed in code; rename only | The issue types listed in [issues-and-returns.md](issues-and-returns.md) | `backend/app/modules/store/models/doc_type.py:42` |
| `return_source` | Fixed in code; rename only | `issue`, `other` | `backend/app/modules/store/models/doc_type.py:59` |
| `return_condition` | Fixed in code; rename only | `good`, `damaged`, `rejected` | `backend/app/modules/store/models/doc_type.py:63` |
| `stock_entry` | History only; add and change return 410 | `receipt`, `issue`, `damage` | `backend/app/modules/store/models/doc_type.py:36`, `backend/app/modules/store/routes/doc_types.py:110` |

Rules:

- Create returns 409 for the fixed lists, and 410 for `stock_entry` (`backend/app/modules/store/routes/doc_types.py:270`, `backend/app/modules/store/routes/doc_types.py:170`).
- Update is allowed to an admin only, for a rename. A change of the approval rule, the active flag, "needs an issue" or the designated approvers is refused (409) (`backend/app/modules/store/routes/doc_types.py:179`).
- Delete: an `issue` row returns the fixed-list refusal; other fixed rows return "can't be deleted — deactivate it instead"; the `stock_entry` list is retired (`backend/app/modules/store/routes/doc_types.py:326`, `backend/app/modules/store/routes/doc_types.py:346`).
- The label must be unique within the list, at most 100 characters (`backend/app/modules/store/routes/doc_types.py:200`, `backend/app/modules/store/routes/doc_types.py:202`, `backend/app/modules/store/routes/doc_types.py:206`).
- The last active row of a list cannot be deactivated (409) (`backend/app/modules/store/routes/doc_types.py:317`).
- The approver rules a row can hold are `none`, `warehouse_manager`, `department_head`, `specific_users` (`backend/app/modules/store/models/doc_type.py:29`). The effective approval now comes from the central workflow "Material return" (see [issues-and-returns.md](issues-and-returns.md)).
- The list of issue types returned to a user carries an `allowed` flag per row from the role visibility (`backend/app/modules/store/routes/doc_types.py:263`).
- An empty list is seeded from the code defaults on first read (`backend/app/modules/store/routes/doc_types.py:41`).

## 5. Role visibility

The Role editor can hide parts of Store screens for a role. The registrations are in `backend/app/core/features/store.py`. Only coded dropdowns are offered (item type, issue type, MRP type, make or buy). Sections that hold a required field are always shown. Money and status columns are not offered, and money stays behind the `stock_values` feature (`backend/app/core/features/store.py:112`, `backend/app/core/features/store.py:118`).

| Screen group | Registration | Source |
|---|---|---|
| Item Master form, item page, list | Sections, the Item Type option, hideable list columns | `backend/app/core/features/store.py:127` |
| Plant data block | MRP type and make-or-buy options | `backend/app/core/features/store.py:165` |
| Material Issues form and list | Sections, the Issue Type option, hideable columns | `backend/app/core/features/store.py:177` |
| Goods Receipt form and list | Sections and list columns | `backend/app/core/features/store.py:204` |
| Stock Adjustments form and list | Sections and columns. Hiding Existing Qty makes a blind count for that role | `backend/app/core/features/store.py:224` |

The server also refuses a value that a role does not allow for item type, issue type, MRP type and make or buy (`backend/app/core/features/store.py:114`).

Assign-to rules for the approver pickers: "Send stock adjustments to" and "Send count differences to" limit whom a role may name as approver (`backend/app/core/features/store.py:108`).

## 6. ISO registers (F/STR/02 to F/STR/06)

The registers are the owner's own Excel formats filled from portal data. The owner's workbooks are kept untouched in `backend/app/modules/store/print_templates/` and only read. Logos, headers, merges, borders, landscape layout and the Prepared and Approved By rows come from the template. The code writes the data rows only. When there are more rows than the blank grid, rows are inserted inside the grid so the closing border and footer stay below the data (`backend/app/modules/store/services/iso_registers.py:4`, `backend/app/modules/store/services/iso_registers.py:85`).

| Format | Content | Endpoint | Permission | Source |
|---|---|---|---|---|
| F/STR/02 Gate Inward Register | One row per received line: GRN lines and Before PO receipt lines. A GRN line that only settles goods already received on a Before PO receipt is not a second gate entry. The Remarks cell lists the GRN number and the PO as "Tally PO 1234 (PO-2026-0015)" once the Tally PO is uploaded, otherwise "PO PO-2026-0015" (`po_phrase`) | `GET /p2p/goods-receipts/print-inward-register` | `store` / `grn` / `print` | `backend/app/modules/store/services/iso_registers.py:14`, `backend/app/modules/store/services/iso_registers.py:453`, `backend/app/modules/store/services/iso_registers.py:495`, `backend/app/modules/p2p/po_ref.py:46`, `backend/app/modules/p2p/routes/goods_receipts.py:594`, `backend/app/modules/p2p/routes/goods_receipts.py:600` |
| F/STR/03 Gate Outward Register | Challan issues, returns to vendor, transfers to another plant | `GET /store/material-issues/print-outward-register` | `issues` / `print` or `transfers` / `print` | `backend/app/modules/store/services/iso_registers.py:16`, `backend/app/modules/store/routes/material_issues.py:337` |
| F/STR/04 Store Requisition Slip | One material issue; Excel, and a print-ready A4 landscape PDF | `GET /store/material-issues/{id}/print-slip` | `store` / `issues` / `print` | `backend/app/modules/store/services/iso_registers.py:12`, `backend/app/modules/store/services/iso_registers.py:265`, `backend/app/modules/store/services/iso_registers.py:310` |
| F/STR/05 Material Issue Register | Issues in a date range | `GET /store/material-issues/print-register` | `store` / `issues` / `print` | `backend/app/modules/store/services/iso_registers.py:13`, `backend/app/modules/store/services/iso_registers.py:424`, `backend/app/modules/store/routes/material_issues.py:318` |
| F/STR/06 Inventory Register | Rack-wise bin card for one store and one month | `GET /store/bin-stock/print-inventory-register` | `store` / `stock` / `print` | `backend/app/modules/store/services/iso_registers.py:15`, `backend/app/modules/store/services/iso_registers.py:841`, `backend/app/modules/store/routes/bin_stock.py:107` |

Rules:

- A date range cannot exceed 366 days (`backend/app/modules/store/services/iso_registers.py:46`, `backend/app/modules/store/services/iso_registers.py:156`).
- A request the register cannot be made for returns 422 with a message that says how to fix it. The error class is `RegisterError` (`backend/app/modules/store/services/iso_registers.py:49`, `backend/app/modules/store/routes/material_issues.py:327`).
- Who sees which rows is decided by the route (permission and store scope) and passed to the builder as the permitted store ids. The text written to a cell that starts with `=`, `+`, `-` or `@` stays text, never an Excel formula (`backend/app/modules/store/services/iso_registers.py:19`, `backend/app/modules/store/services/iso_registers.py:129`).
- The issue slip description is the item name plus its technical details, without the item code (`backend/app/modules/store/services/iso_registers.py:205`).
- "Qty required" on the slip is the quantity requested for that item on the issue's linked requisition (summed over the requisition lines with that Item Master id). When the issue has no requisition, or the item is not on it, the slip shows the issued quantity instead (`backend/app/modules/store/services/iso_registers.py:290`, `backend/app/modules/store/services/iso_registers.py:305`).
- The PDF version of the slip is A4 landscape, has at least 12 line rows (blank rows left for hand entries), and takes the logo, format box and signature pictures from the Excel template (`backend/app/modules/store/services/iso_registers.py:310`, `backend/app/modules/store/services/iso_registers.py:385`).
- The Print Register screen collects a store (optional) and a date range or month and downloads the file (`frontend/src/components/store/PrintRegisterSheet.tsx:16`).

## 7. Notifications

Store raises these role-routed events (`backend/app/core/events/store.py`). The generated list with channels and access is in [notification-events.md](../../03-reference/notification-events.md).

| Event | Raised when | Source |
|---|---|---|
| `adjustment_submitted`, `adjustment_decided` | A stock adjustment is raised, or decided | `backend/app/core/events/store.py:8` |
| `count_submitted` | A physical count's differences are submitted | `backend/app/core/events/store.py:13` |
| `grn_awaiting_inspection`, `grn_inspected` | A GRN has lines waiting for a decision, or the decision is done | `backend/app/core/events/store.py:28` |
| `return_submitted`, `return_decided` | A material return needs approval, or is decided | `backend/app/modules/store/routes/material_returns.py:411` |
| `transfer_submitted`, `transfer_dispatched`, `transfer_received` | Transfer steps | `backend/app/modules/store/routes/stock_transfers.py:328` |
| `stock_below_reorder`, `stock_blocked` | A movement crosses the reorder level, or posts to Blocked stock | `backend/app/core/events/store.py:56`, `backend/app/core/events/store.py:60` |
| `jobwork_due_back` | Daily job-work reminder | `backend/app/tasks/store_jobwork_reminders.py:67` |

Each event reaches only members whose Store data scope covers the store involved (`backend/app/modules/store/services/store_events.py:5`).

## 8. Approvals

Settings has no approval type. The Store approval types are listed in [README.md](README.md).

## 9. Links to other modules

| Module | What | Source |
|---|---|---|
| Organization | Role editor (permissions, data scope, visibility, Assign-to rules); approval workflows; plants | `backend/app/core/features/store.py:1`, `backend/app/modules/store/services/approvals.py:1` |
| Finance | Ledgers on categories; GST rate master; posting periods | `backend/app/modules/store/routes/categories.py:75` |
| Procurement | The GRN print and the vendor master | `backend/app/modules/p2p/routes/goods_receipts.py:594`, `backend/app/modules/p2p/routes/goods_receipts.py:600` |

## 10. Not built or switched off

- The Store has no settings screen and no settings endpoint beyond the sub-lists above (`backend/app/modules/store/routes/settings.py:13`).
- Issue Rules (mandatory vendor, return date and challan per type) were retired and replaced by the fixed form standard (`backend/app/modules/store/routes/settings.py:1`).
- The Plant Access list was retired and replaced by the central data scope (`backend/app/modules/store/routes/settings.py:18`).
- The list `stock_entry` is read-only history (`backend/app/modules/store/routes/doc_types.py:110`).

## Open questions

- The tab `settings` (view, edit) exists in the permission matrix, but no Store route enforces a `settings` Edit check that can succeed (section 3). Checked `backend/app/modules/store/routes/doc_types.py` and `backend/app/modules/store/routes/settings.py`. The owner should confirm the tab is kept only for the gear and for the Role editor.
