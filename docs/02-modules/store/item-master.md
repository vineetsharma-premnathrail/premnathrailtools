---
doc_id: ERP-MOD-STO-002
title: Store - Item Master, categories, units of measure and item types
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Store team, Item Master owners, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 95038938
sources: backend/app/modules/store/routes/items.py, backend/app/modules/store/routes/item_import.py, backend/app/modules/store/routes/categories.py, backend/app/modules/store/routes/uoms.py, backend/app/modules/store/routes/item_types.py, backend/app/modules/store/routes/item_plants.py, frontend/src/app/dashboard/store/
---

# Store - Item Master, categories, units of measure and item types

This document describes the Item Master and the three master lists it depends on. The module overview is in [README.md](README.md). Generated references: [API](../../03-reference/api/store.md), [database](../../03-reference/database/store.md), [permissions](../../03-reference/permissions.md).

## 1. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Item Master list | `/dashboard/store` | Lists items; search, filters, Add Item, Import, Export, Find duplicates | `frontend/src/app/dashboard/store/page.tsx:145` |
| Add Item | `/dashboard/store/new` | Creates an item; the code is read-only and assigned on save | `frontend/src/app/dashboard/store/new/page.tsx:209` |
| Item page and edit sheet | `/dashboard/store/[id]` | Shows and edits one item, its photo, plant data and vendor suggestions | `frontend/src/app/dashboard/store/[id]/page.tsx:296` |
| Categories | `/dashboard/store/categories` | Category and subcategory master | `frontend/src/components/store/StoreSettingsNav.tsx:14` |
| Units of Measure | `/dashboard/store/settings/uoms` | Unit master | `frontend/src/components/store/StoreSettingsNav.tsx:13` |
| Item Types | `/dashboard/store/settings/item-types` | Item type master (view for most users, change for portal admins only) | `frontend/src/components/store/StoreSettingsNav.tsx:12` |
| Import Items dialog | Dialog on the list | CSV or Excel bulk add, with a result grid (created, existing, errors) | `frontend/src/components/store/ItemImportDialog.tsx:82` |
| Find duplicate items dialog | Dialog on the list | Read-only list of probable duplicate groups | `frontend/src/components/store/ItemDuplicatesDialog.tsx:54` |

The Item page also shows a "Names on vendor bills" panel (what each vendor's bill calls the item, learnt from goods receipts). It shows only with `store` / `grn` / `view` and the feature `before_po` / `view` (`frontend/src/components/store/ItemBillNames.tsx:27`, `frontend/src/app/dashboard/store/[id]/page.tsx:359`).

The list shows a "Needs review (added at inward)" count chip that filters the list to items added from a Before PO receipt (`frontend/src/app/dashboard/store/page.tsx:140`).

## 2. Item fields and statuses

The item is stored in `store_items` (`backend/app/modules/store/models/item.py:64`). Field groups:

| Group | Fields | Source |
|---|---|---|
| Identity | `item_code` (unique, 50 characters), `item_name` (200), `item_type`, `category`, `subcategory`, `description` (shown as "Technical Specification") | `backend/app/modules/store/models/item.py:67` |
| Units | `uom`, `secondary_uom`, `conversion_factor` | `backend/app/modules/store/models/item.py:74` |
| Technical | `manufacturer`, `manufacturer_part_number`, `part_number`, `hsn_sac_code`, `material_grade`, `specification`, `make`, `model` | `backend/app/modules/store/models/item.py:78` |
| Tracking | `batch_controlled`, `serial_controlled`, `expiry_controlled`, `shelf_life_days` | `backend/app/modules/store/models/item.py:87` |
| Quality | `inspection_on_receipt`, `test_certificate_required` | `backend/app/modules/store/models/item.py:96` |
| Stock levels | `minimum_stock`, `maximum_stock`, `reorder_level`, `safety_stock`, `reorder_quantity`, `min_order_qty` | `backend/app/modules/store/models/item.py:99` |
| Cost | `standard_cost`, `moving_average_cost` (read-only mirror of the valuation average, not accepted by the create or update API) | `backend/app/modules/store/models/item.py:104` |
| Planning | `lead_time_days`, `legacy_code` (unique when set), `unit_names` (JSON list of unit-wise names) | `backend/app/modules/store/models/item.py:111` |
| Tax and accounts | `gst_rate`, `preferred_vendor_id`, `purchase_gl_account_id`, `sales_gl_account_id` | `backend/app/modules/store/models/item.py:123` |
| State | `status`, `needs_review`, `photo_path`, `photo_content_type`, `preferred_warehouse_id`, `preferred_supplier` (legacy free text), `remarks` | `backend/app/modules/store/models/item.py:132` |

Status values: `active`, `inactive`, `discontinued` (`backend/app/modules/store/models/item.py:56`). The edit sheet offers the three values with the labels Active, Inactive and Discontinued (`frontend/src/app/dashboard/store/[id]/page.tsx:33`). An update with any other value is refused with the text "Status '<value>' isn't valid — choose one of: ..." (`backend/app/modules/store/routes/items.py:563`).

The model keeps `category` and `subcategory` as free text, not as foreign keys to the category master (`backend/app/modules/store/models/item.py:60`).

| Rule | Behaviour | Source |
|---|---|---|
| Unit change | The unit of measure cannot change once the item has any stock movement (409) | `backend/app/modules/store/routes/items.py:565` |
| Unit required | An update that blanks the unit is refused (400) | `backend/app/modules/store/routes/items.py:569` |
| Quality flags audited | Every change of "Quality check on receipt" or "Test certificate required" writes an audit row `quality_flag_changed` with the old and new value | `backend/app/modules/store/routes/items.py:585` |
| Code fixed | The item code is read-only on the edit sheet ("Fixed once created") | `frontend/src/app/dashboard/store/[id]/page.tsx:251` |
| Add at inward | A quick add from a Before PO receipt sets batch, serial and expiry control off and `needs_review` on, and writes the audit action `item_added_at_inward` | `backend/app/modules/store/routes/items.py:514` |
| Mark reviewed | "Mark reviewed" clears `needs_review` and writes the audit action `item_reviewed` | `backend/app/modules/store/routes/items.py:394` |

## 3. Workflow

The Item Master has no approval and no document workflow. An item is created, edited, set to a status and, if never used, deleted.

```mermaid
stateDiagram-v2
    [*] --> active: create
    active --> inactive: edit status
    active --> discontinued: edit status
    inactive --> active: edit status
    discontinued --> active: edit status
    active --> [*]: delete (only when unused)
```

The status can be set to any of the three values at any time (`backend/app/modules/store/routes/items.py:563`). The diagram shows the values the code accepts, not a guarded sequence.

## 4. Who can do what

| Action | Permission or gate | Data scope | Source |
|---|---|---|---|
| List items, read one item, read the item meta lists, item types, categories, units, locations | Any user who can open at least one portal module | None. Items are not data-scoped | `backend/app/modules/store/routes/items.py:283`, `backend/app/modules/store/access.py:16` |
| Create an item, preview the next code, find similar items | `store` / `items` / `create` | None | `backend/app/modules/store/routes/items.py:343` |
| Edit an item, mark reviewed, upload or delete a photo | `store` / `items` / `edit` | None | `backend/app/modules/store/routes/items.py:557`, `backend/app/modules/store/routes/item_photo.py:40` |
| Delete an item | `store` / `items` tab access plus `ensure_can_delete` (the Delete scope of the role) | None | `backend/app/modules/store/routes/items.py:608` |
| Find duplicates, open the photo | `store` / `items` tab access | None | `backend/app/modules/store/routes/items.py:383` |
| Export to Excel | `store` / `items` / `export` | None | `backend/app/modules/store/routes/item_import.py:336` |
| Import, download the import template | `store` / `items` / `import` | None | `backend/app/modules/store/routes/item_import.py:151` |
| See stock value and rate fields | Feature `store` / `items` / `stock_values` / `view` | None | `backend/app/modules/store/services/stock_values.py:15` |
| See and edit the plant data (MRP) block | Feature `store` / `items` / `plant_data` / `view`, `edit` | The user's plant data access | `backend/app/modules/store/routes/item_plants.py:106` |
| See vendor suggestions for an item | Feature `store` / `items` / `vendor_suggestions` / `view` | None | `backend/app/modules/store/routes/items.py:436` |
| Create, edit, delete a category | `store` / `categories` / `create`, `edit`, tab access with Delete scope | None | `backend/app/modules/store/routes/categories.py:61` |
| Create, edit, delete a unit | `store` / `uoms` / `create`, `edit`, tab access with Delete scope | None | `backend/app/modules/store/routes/uoms.py:67` |
| Create, change, delete an item type | `store` / `item_types` tab access and portal admin role | None | `backend/app/modules/store/routes/item_types.py:87` |

The permission matrix for the Item Master has the actions view, create, edit, delete, export and import (`backend/app/core/permission_registry.py:189`). The tabs Item Types and Issue Types are view-only in the matrix (`backend/app/core/permission_registry.py:205`). The three features are registered in `backend/app/core/features/store.py:15`.

Money fields are blanked for users without the `stock_values` feature: `moving_average_cost` and `last_receipt_rate` are set to null in the response, and `standard_cost` is hidden unless the user can edit items (`backend/app/modules/store/routes/items.py:147`, `backend/app/modules/store/services/stock_values.py:19`).

### Role visibility

A role can restrict which Item Type values a member may pick on the item form. The server refuses a value the role does not allow, requires a type from a restricted role, and checks only a changed type on update (`backend/app/modules/store/routes/items.py:525`, `backend/app/modules/store/routes/items.py:575`). The Excel import is refused for a restricted role because it is not checked line by line (`backend/app/modules/store/routes/item_import.py:153`). The visibility sections and the hideable list columns are defined in `backend/app/core/features/store.py:127` and `frontend/src/app/dashboard/store/page.tsx:24`.

## 5. Approvals

The Item Master has no approval type. The registered Store approval types are listed in [README.md](README.md) and in [approval-types.md](../../03-reference/approval-types.md).

## 6. Numbering

| Item | Format | Source |
|---|---|---|
| Item code | One global running number, at least two digits: 01, 02, ... 99, 100. No type or category part. The last number is kept in the number series `STORE/ITEM`, so a deleted item's number is never issued again | `backend/app/modules/store/service.py:142`, `backend/app/modules/store/service.py:164` |
| Code preview | `GET /store/items/next-code` shows the next code without reserving it | `backend/app/modules/store/routes/items.py:340` |
| Typed code | The create API accepts a typed code. It is upper-cased, and an existing code returns 409 | `backend/app/modules/store/routes/items.py:530` |
| Item type prefix | Exactly two letters or digits per item type, unique; made from the name when left blank | `backend/app/modules/store/service.py:108`, `backend/app/modules/store/routes/item_types.py:73` |
| Category code | Exactly three letters or digits, unique; made from the name when left blank | `backend/app/modules/store/service.py:109`, `backend/app/modules/store/routes/categories.py:86` |

The Add Item screen shows the code as read-only (`frontend/src/app/dashboard/store/new/page.tsx:209`). Its subtitle still says the code is assigned "from type + category" (`frontend/src/app/dashboard/store/new/page.tsx:137`), which no longer matches the global running number. See the open questions in [README.md](README.md).

## 7. Validations and errors

All texts below are copied from the code.

| Field or action | Rule | Error text (start) | Source |
|---|---|---|---|
| Item name | Required on create | "Enter the item name." | `backend/app/modules/store/routes/items.py:519` |
| Unit of measure | Required on create; must be in the unit list; stored upper-case | "Pick the unit of measure (UOM) for this item."; "'<uom>' isn't a unit in the list. ..." | `backend/app/modules/store/routes/items.py:521`, `backend/app/modules/store/routes/items.py:316` |
| Item type | Must exist in the item type master | "'<type>' isn't a valid item type. Choose one of: ..." | `backend/app/modules/store/routes/item_types.py:55` |
| Purchase lead time | Whole calendar days from 0 to 730 | "Purchase lead time must be between 0 and 730 calendar days ..." | `backend/app/modules/store/routes/items.py:156`, `backend/app/modules/store/routes/items.py:170` |
| Legacy code | At most 50 characters; unique, ignoring case (409) | "Legacy code '<code>' is already used by ..." | `backend/app/modules/store/routes/items.py:181`, `backend/app/modules/store/routes/items.py:188` |
| HSN or SAC | Digits only; goods 4, 6 or 8 digits; services 6 digits starting 99 | "HSN code '<code>' has <n> digits ..." | `backend/app/modules/store/routes/items.py:199` |
| GST rate | Must be an active rate in the Finance GST rate master | "GST <rate>% isn't an active rate in Finance's GST rate master. ..." | `backend/app/modules/store/routes/items.py:224` |
| Preferred vendor | Must exist; must be active unless already the item's vendor | "Vendor '<name>' is <status>, so it can't be the preferred vendor. ..." | `backend/app/modules/store/routes/items.py:230` |
| Ledgers | Must exist, be active, be a posting ledger and have the right account type (purchase: expense or asset; sales: revenue) | "Ledger <label> is inactive ..." | `backend/app/modules/store/services/item_accounts.py:17`, `backend/app/modules/store/services/item_accounts.py:36` |
| Stock levels | Not negative; minimum not above maximum; reorder level not above maximum; safety stock not above reorder level | "Minimum stock (...) is more than maximum stock (...) ..." | `backend/app/modules/store/routes/items.py:192`, `backend/app/modules/store/routes/items.py:245` |
| Test certificate | Requires "Quality check on receipt" | "'Test certificate required' only works with 'Quality check on receipt' ..." | `backend/app/modules/store/routes/items.py:254` |
| Expiry control | Requires a shelf life in days | "Expiry-controlled items need a shelf life ..." | `backend/app/modules/store/routes/items.py:256` |
| Unit-wise names | One name per unit; the unit must exist; at most 200 characters | "<unit> has two names — keep one name per unit." | `backend/app/modules/store/routes/items.py:102` |
| Delete | Refused when the item has stock movements, issue, return, transfer or adjustment lines or reservations (409), or when another module links to it | "'<name>' can't be deleted — it has ... Set its status to Inactive instead ..." | `backend/app/modules/store/routes/items.py:620`, `backend/app/modules/store/routes/items.py:629` |
| Photo | Image content type only; at most 5 MB; needs SharePoint storage configured (503 otherwise) | "'<file>' isn't an image — upload a JPG, PNG or WEBP photo." | `backend/app/modules/store/routes/item_photo.py:20`, `backend/app/modules/store/routes/item_photo.py:44` |

Search and list order: every word of the search must appear in the name, code, legacy code, part code, description, category, subcategory, specification, make, model, grade, manufacturer, manufacturer part number or unit-wise names (`backend/app/modules/store/routes/items.py:30`). The list sorts by numeric code order, and with a search puts name matches first (`backend/app/modules/store/routes/items.py:50`).

### Plant data (MRP per plant)

One row per item and plant in `store_item_plants`, unique on item and plant (`backend/app/modules/store/models/item_plant.py:33`). Fields: `mrp_type`, `procurement_type`, `reorder_level`, `safety_stock`, `minimum_stock`, `maximum_stock`, `reorder_quantity`, `lead_time_days`, `inhouse_production_days`, `default_location_id`, `purchasing_blocked`, `remarks` (`backend/app/modules/store/models/item_plant.py:35`).

- MRP type values: `reorder_point`, `mrp`, `none` (`backend/app/modules/store/models/item_plant.py:18`).
- Procurement type values: `buy`, `make`, `both` (`backend/app/modules/store/models/item_plant.py:24`).
- A plant without a row falls back to the company-wide item fields (`backend/app/modules/store/models/item_plant.py:6`).
- The save replaces the item's plant rows with the list sent. A plant left out is removed (`backend/app/modules/store/routes/item_plants.py:4`, `backend/app/modules/store/routes/item_plants.py:145`).
- A user with a plant-limited Store data scope cannot change or remove a row of another plant (403) (`backend/app/modules/store/routes/item_plants.py:117`).
- Validation: the plant must exist; maximum below minimum and reorder level below safety stock are refused; the default store must belong to the same plant (`backend/app/modules/store/services/plant_data.py:110`, `backend/app/modules/store/services/plant_data.py:124`, `backend/app/modules/store/services/plant_data.py:135`).

### Vendor suggestions

`GET /store/items/{id}/vendors` lists the preferred vendor first, then vendors whose catalog lists the item, then vendors the item was bought from (last PO rate and date). It matches PO lines by item id, and older lines without an item id by part code or exact name (`backend/app/modules/store/routes/items.py:432`). The PO line query is limited to 2000 lines (`backend/app/modules/store/routes/items.py:488`). The "Last PO" column of the vendor table shows that PO's Tally number first with the portal number small beside it once Accounts have uploaded the Tally PO. The response carries `last_po_number` and `last_tally_po_number` (null when there is none) (`backend/app/modules/store/routes/items.py:462`, `backend/app/modules/store/routes/items.py:498`, `backend/app/modules/store/routes/items.py:499`, `frontend/src/components/store/ItemErpSections.tsx:349`).

## 8. Excel import and export

| Topic | Behaviour | Source |
|---|---|---|
| File types | `.csv` (UTF-8) and `.xlsx` / `.xlsm`; at most 5000 data rows | `backend/app/modules/store/routes/item_import.py:80`, `backend/app/modules/store/routes/item_import.py:97` |
| Required columns | `item_name` and `uom` | `backend/app/modules/store/routes/item_import.py:165` |
| Columns | `item_type`, `category`, `subcategory`, `item_name`, one "Name at <unit>" column per unit that runs an active store, `uom`, `technical_specification`, `lead_time_days`, `legacy_code`, `part_code`, `hsn_sac_code`, `gst_rate`, `preferred_vendor`, `standard_cost`, `min_order_qty`, `reorder_level` | `backend/app/modules/store/routes/item_import.py:46` |
| Item code | Always generated; a column named `item_code` is ignored | `backend/app/modules/store/routes/item_import.py:3`, `backend/app/modules/store/routes/item_import.py:308` |
| Duplicate rule | A row whose name and technical specification both match an existing item, or an earlier row, is not saved. It is reported in `existing`. Unit-wise names in such a row are merged into the existing item | `backend/app/modules/store/routes/item_import.py:203` |
| Item type | Blank means `material`; the code or the label is accepted | `backend/app/modules/store/routes/item_import.py:121` |
| New masters | An unknown unit, category or subcategory is created from the file and reported in `new_units` and `new_categories` | `backend/app/modules/store/routes/item_import.py:240`, `backend/app/modules/store/routes/item_import.py:258` |
| Row errors | A row with a problem is not saved and comes back in `errors` with the reason; valid rows are still saved | `backend/app/modules/store/routes/item_import.py:299` |
| Export | Same filters as the list, same columns as the import template, so the file imports back. Standard cost is blank for users who may not see it | `backend/app/modules/store/routes/item_import.py:362`, `backend/app/modules/store/routes/item_import.py:375` |

## 9. Categories, units and item types

### Categories

- One table serves categories and subcategories; a row with `parent_id` is a subcategory (`backend/app/modules/store/models/category.py:8`).
- Fields: `name`, `code` (unique), `item_type`, `parent_id`, `is_active`, `purchase_gl_account_id`, `sales_gl_account_id` (`backend/app/modules/store/models/category.py:15`).
- A subcategory takes its item type from its parent. Ledgers can be set on a top-level category only (400 on a subcategory) (`backend/app/modules/store/routes/categories.py:73`).
- A name must be unique at its level, ignoring case (409) (`backend/app/modules/store/routes/categories.py:81`).
- Delete is refused while the category has subcategories or items in it (409). The text advises unticking Active instead (`backend/app/modules/store/routes/categories.py:164`, `backend/app/modules/store/routes/categories.py:173`).
- The ledger used for an item resolves in the order item, category, Finance default (`backend/app/modules/store/services/item_accounts.py:3`, `backend/app/modules/store/services/item_accounts.py:45`).
- The column `part_code_mode` is kept only for the migration chain and nothing reads it (`backend/app/modules/store/models/category.py:27`).
- Standard categories per item type are defined in code as a seed list (`backend/app/modules/store/models/item.py:26`).

### Units of measure

- The unit code is stored upper-case, at most 20 characters; the name at most 100 (`backend/app/modules/store/routes/uoms.py:37`, `backend/app/modules/store/routes/uoms.py:39`).
- The list endpoint is open to any signed-in user (`backend/app/modules/store/routes/uoms.py:62`).
- A unit used on an item, PR line, PO line or GRN line keeps its code; only its name can change (409) (`backend/app/modules/store/routes/uoms.py:45`, `backend/app/modules/store/routes/uoms.py:92`). The same usage blocks delete (`backend/app/modules/store/routes/uoms.py:113`).
- The last remaining unit cannot be deleted (`backend/app/modules/store/routes/uoms.py:115`).
- A seed list of units is defined in code (`backend/app/modules/store/models/item.py:45`).

### Item types

- The seeded values are `material`, `service`, `asset`, `consumable`, `tool_equipment` (`backend/app/modules/store/models/item.py:12`). The table is seeded on first read when empty (`backend/app/modules/store/routes/item_types.py:25`).
- Only a portal admin can add, change or delete a type, even if the matrix grants the tab (403) (`backend/app/modules/store/routes/item_types.py:87`).
- The stored `value` never changes; a rename changes the label (`backend/app/modules/store/routes/item_types.py:113`). A new type gets a value made from its label (`backend/app/modules/store/routes/item_types.py:104`).
- Delete is refused for `material` (the default type), for a type used by items or categories, and for the last remaining type (409) (`backend/app/modules/store/routes/item_types.py:137`, `backend/app/modules/store/routes/item_types.py:144`, `backend/app/modules/store/routes/item_types.py:146`).

## 10. Find duplicates and similar items

- Find duplicates groups items in two kinds: `same_name_spec` and `similar_name`. The same name with a different specification is never listed (`backend/app/modules/store/services/item_duplicates.py:7`, `backend/app/modules/store/services/item_duplicates.py:33`). A word pair counts as a spelling slip at a similarity ratio of 0.7 (`backend/app/modules/store/services/item_duplicates.py:32`). The check is read-only.
- Similar items for the quick add (same name on the vendor's earlier bill, same name, similar name) use a similarity threshold of 0.78 (`backend/app/modules/store/services/item_similar.py:23`). The endpoint needs `store` / `items` / `create` (`backend/app/modules/store/routes/items.py:371`).

## 11. Links to other modules

| Module | What | Source |
|---|---|---|
| Finance | GST rate master, general ledger accounts (purchase and sales), Finance default ledgers | `backend/app/modules/store/routes/items.py:224`, `backend/app/modules/store/services/item_accounts.py:17` |
| Procurement | Vendor master (preferred vendor), vendor catalog, PO lines for suggestions; unit usage on PR, PO and GRN lines | `backend/app/modules/store/routes/items.py:443`, `backend/app/modules/store/routes/uoms.py:45` |
| Organization | Plants (branches) for unit-wise names and plant data | `backend/app/modules/store/routes/items.py:92`, `backend/app/modules/store/models/item_plant.py:37` |
| Quality | The item flag `inspection_on_receipt` decides whether a receipt creates an inspection lot | `backend/app/modules/quality/services/lots.py:81` |
| Reorder planning | Reorder level and plant data feed the Reorder page | `backend/app/modules/store/services/reorder.py:124` |

## 12. Not built or switched off

- The item import has no photo upload; the photo is added one item at a time (`backend/app/modules/store/routes/item_photo.py:35`). The item import template does not carry batch, serial, expiry or quality flag columns (`backend/app/modules/store/routes/item_import.py:46`).
- The item model keeps `preferred_supplier` as a legacy free-text field, documented as kept for display only (`backend/app/modules/store/models/item.py:124`).
- Empty route directories exist under `frontend/src/app/dashboard/store/` with no page file: `item-master/new`, `item-master/[id]/edit`, `items/new`, `stock-items`, `transactions`, `warehouses` and `reports`. They serve no screen (a directory listing of `frontend/src/app/dashboard/store/` shows no `page.tsx` in them).

## Open questions

- The Add Item subtitle says the code comes "from type + category" while the code uses one global number. Checked `frontend/src/app/dashboard/store/new/page.tsx:137` and `backend/app/modules/store/service.py:142`. The owner should confirm the screen text is to be corrected.
- The create API accepts a typed `item_code`, but the Add Item screen shows the code as read-only. Checked `backend/app/modules/store/routes/items.py:530` and `frontend/src/app/dashboard/store/new/page.tsx:209`. The owner should confirm whether the typed code is meant for API callers only.
