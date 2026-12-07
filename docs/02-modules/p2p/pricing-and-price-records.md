---
doc_id: ERP-MOD-P2P-006
title: Procurement - Pricing and price records (vendor catalog, Item Rates, approved vendors, rate visibility)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, Accounts team, product owner, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/p2p/info_records.py, backend/app/modules/p2p/routes/info_records.py, backend/app/modules/p2p/pricing.py, backend/app/modules/p2p/item_link.py, backend/app/modules/p2p/routes/vendors.py, backend/app/modules/accounts/models/vendor_catalog_item.py, backend/app/modules/p2p/models/source_list.py, frontend/src/app/dashboard/p2p/info-records/, frontend/src/app/dashboard/p2p/vendors/
---

# Procurement - Pricing and price records

This document covers how rates are recorded, proposed and shown in Procurement: the vendor catalog, the price records behind the Item Rates screen, the approved-vendor list, the price proposal on a purchase order, and the rules that hide rates from users who may not see them. The code module that holds price records is named `info_records`. This document calls its records "price records". Related documents: [rfq-and-quotations.md](rfq-and-quotations.md) for quoted prices and the comparison, [vendors.md](vendors.md) for the vendor master. Generated references: [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [permissions](../../03-reference/permissions.md).

## 1. Place in the business flow

Rates are used in the Store/Purchase step: the purchaser reads the last paid rate and the vendors of an item while quoting, the comparison shows the last purchase order rate beside each quote, and each approved purchase order feeds its rates back into the price records. The Item Master item is the key: every price record, approved-vendor entry and purchase line is linked by the Item Master item id (`store_item_id`), never by item name or part code (`backend/app/modules/p2p/info_records.py:33`, `backend/app/modules/accounts/models/vendor_catalog_item.py:35`). See [item-master.md](../store/item-master.md) for the item master itself.

## 2. Screens

| Screen | Route | Purpose | Main actions | Source |
|---|---|---|---|---|
| Item Rates | `/dashboard/p2p/info-records` | Pick an Item Master item to see who supplies it: rate today, last PO, last quotation, rate contract, lead time. Count chips: Vendors, Rate contracts, Approved vendors, PO lines | + Rate contract, Approved vendors, link old catalog lines | `frontend/src/app/dashboard/p2p/info-records/page.tsx:180`, `frontend/src/app/dashboard/p2p/info-records/page.tsx:223`, `frontend/src/app/dashboard/p2p/info-records/page.tsx:168` |
| Vendor detail, Catalog section | `/dashboard/p2p/vendors/[id]` | The items a vendor sells, with price, lead time and technical specification | Add, edit, delete, import, export catalog lines | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:242` |

The Item Rates tab appears in the Procurement navigation only for a user who holds the feature `p2p:vendors.info_records:view` (`frontend/src/components/p2p/P2PNav.tsx:63`). The page itself checks the same feature and otherwise shows "You can't open Item Rates: your role has no 'View' on Procurement › Vendors › Item Rates tab. ..." (`frontend/src/app/dashboard/p2p/info-records/page.tsx:62`, `frontend/src/app/dashboard/p2p/info-records/page.tsx:116`).

Controls and the permission tick they need:

| Control | Needs | Source |
|---|---|---|
| + Rate contract, Approved vendors (n), link old lines | `p2p:vendors:edit` and `p2p:vendors.info_records:edit` | `frontend/src/app/dashboard/p2p/info-records/page.tsx:66`, `frontend/src/app/dashboard/p2p/info-records/page.tsx:180`, `frontend/src/app/dashboard/p2p/info-records/page.tsx:186` |
| Remove from approved vendors | `p2p:vendors:delete` and `p2p:vendors.info_records:delete` | `frontend/src/app/dashboard/p2p/info-records/page.tsx:421` |
| Open a PO or an RFQ from a row | `p2p:purchase_orders:view`, `p2p:rfq:view` | `frontend/src/app/dashboard/p2p/info-records/page.tsx:64`, `frontend/src/app/dashboard/p2p/info-records/page.tsx:65` |
| Catalog export (vendor detail) | `p2p:vendors:export`, `p2p:vendors.catalog:export`, and rates visible | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:244` |
| Catalog import (vendor detail) | `p2p:vendors:import` and `p2p:vendors.catalog:import` | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:245` |

The Item Rates page says that rates fill in automatically from approved purchase orders and vendor quotations, and that rate contracts and the approved-vendor list are the only manual entries (`frontend/src/app/dashboard/p2p/info-records/page.tsx:228`).

## 3. Core concepts

| Concept | Definition | Source |
|---|---|---|
| Vendor catalog line | One item a vendor sells, with name, part code, make, unit, price, currency (default INR), dimensions, specification, lead time, remarks, and an active flag | `backend/app/modules/accounts/models/vendor_catalog_item.py:10`, `backend/app/modules/p2p/routes/vendors.py:107` |
| Price record | A vendor catalog line that is linked to an Item Master item. It carries the vendor's price, lead time, minimum order quantity, validity dates and the last PO (id, number, date, price) | `backend/app/modules/p2p/info_records.py:28`, `backend/app/modules/accounts/models/vendor_catalog_item.py:35` |
| Rate contract | The screen name for a price record that someone set by hand: a rate with no purchase order behind it, a rate different from the last PO, or one with a validity date, minimum order quantity or lead time | `backend/app/modules/p2p/info_records.py:237` |
| Approved vendors (source list) | The vendors allowed to supply an item, each with validity dates, a "fixed" mark (preferred) and a "blocked" mark | `backend/app/modules/p2p/models/source_list.py:24`, `backend/app/modules/p2p/models/source_list.py:27` |
| Price history | Rates of released purchase order lines for an item, newest first | `backend/app/modules/p2p/info_records.py:115`, `backend/app/modules/p2p/info_records.py:123` |

A price record counts as valid on a date when `valid_from` is empty or not after that date, and `valid_to` is empty or not before it (`backend/app/modules/p2p/info_records.py:24`). When a vendor has several active price records for an item, the code takes the most recently updated record that is valid on the date (`backend/app/modules/p2p/info_records.py:28`, `backend/app/modules/p2p/info_records.py:33`).

## 4. Pricing logic

### 4.1 Price proposal on a purchase order

`default_price` proposes the unit price for a vendor and item in this order (`backend/app/modules/p2p/info_records.py:40`):

1. the unit price of the vendor's valid price record, when it has a price (`backend/app/modules/p2p/info_records.py:45`, `backend/app/modules/p2p/info_records.py:46`);
2. otherwise the latest released purchase order price for the same vendor and item. It is read from the purchase orders themselves, so orders released before price records existed count too (`backend/app/modules/p2p/info_records.py:50`, `backend/app/modules/p2p/info_records.py:51`);
3. otherwise the `last_po_price` stored on the price record, if any.

No proposal is made when the vendor or the item is missing (`backend/app/modules/p2p/info_records.py:48`). The HTTP lookup `GET /p2p/info-records/default-price` returns the proposed price, the lead time and the minimum order quantity of the record, and limits the purchase order history to the orders the caller's data scope allows (`backend/app/modules/p2p/routes/info_records.py:183`, `backend/app/modules/p2p/routes/info_records.py:190`).

When the PO draft is built from an RFQ, a line without a price takes this proposal, and the line's `price_source` is `info_record` when a price was found (`backend/app/modules/p2p/routes/rfq.py:1101`, `backend/app/modules/p2p/routes/rfq.py:1103`, `backend/app/modules/p2p/routes/rfq.py:1104`). In the Upload PO flow, every line is then given the Tally price and tax typed by the user, and `price_source` is set to `manual` (`backend/app/modules/p2p/routes/rfq.py:1291`, `backend/app/modules/p2p/routes/rfq.py:1293`). A line added by a PO amendment also gets `manual` (`backend/app/modules/p2p/po_amendments.py:273`). The PO value is always the sum of its line totals, and stays empty while any line has no price (`backend/app/modules/p2p/routes/rfq.py:970`, `backend/app/modules/p2p/routes/rfq.py:1131`).

### 4.2 Quoted prices

A vendor's quote is entered per requisition line with unit price, discount, GST and delivery days. The comparison ranks by landed unit cost without GST. The formulas, the rank rules and the award rules are in [rfq-and-quotations.md](rfq-and-quotations.md) (`backend/app/modules/p2p/quotation_compare.py:31`, `backend/app/modules/p2p/quotation_compare.py:91`). Each comparison row also shows the last released PO price of the item. That lookup runs without a user, so it ignores the data scope, and the response is then masked by the R.F.Q prices switch (`backend/app/modules/p2p/quotation_compare.py:122`, `backend/app/modules/p2p/routes/mm_quotations.py:223`).

### 4.3 Rates coming back from purchase orders

On the final approval of a purchase order, and on an approved amendment, `upsert_from_po` writes each priced line into the price record of the vendor and item. It sets the unit price and the last PO fields. It creates a price record (active, currency INR, remark "Created from PO <number>") when the vendor has no active record valid on the PO date for that item. An expired or future-dated record does not count, so a second active record for the same vendor and item can result (`backend/app/modules/p2p/info_records.py:28`, `backend/app/modules/p2p/info_records.py:65`, `backend/app/modules/p2p/info_records.py:66`). Lines without an Item Master id or without a price are skipped, and a PO without a vendor writes nothing (`backend/app/modules/p2p/info_records.py:54`, `backend/app/modules/p2p/approvals.py:280`, `backend/app/modules/p2p/approvals.py:281`, `backend/app/modules/p2p/po_amendments.py:299`).

### 4.4 Price history

Price history uses PO lines of purchase orders with status `issued`, `acknowledged`, `partially_fulfilled` or `fulfilled`, and then keeps only orders that have their final approval (`backend/app/modules/p2p/info_records.py:120`, `backend/app/modules/p2p/info_records.py:137`). Rows carry PO number and date, vendor, quantity, unit, unit price, tax rate, amendment number and the requisition number (`backend/app/modules/p2p/info_records.py:140`). With a user, rows are limited to the purchase orders in that user's Procurement data scope. Internal callers (PO approval, quotation comparison, default price without user) read every released order (`backend/app/modules/p2p/info_records.py:130`).

`GET /p2p/info-records/price-history` returns the rows with the last, minimum, maximum and average price of the rows returned (`backend/app/modules/p2p/routes/info_records.py:194`, `backend/app/modules/p2p/routes/info_records.py:198`).

### 4.5 Who supplies an item (Item Rates screen)

`GET /p2p/info-records/item-overview` builds one row per vendor from four sources: released PO history (last PO, PO count), received quotations (last quote with net price after discount, validity and whether it was awarded), rate contracts, and the approved-vendor list (`backend/app/modules/p2p/info_records.py:186`, `backend/app/modules/p2p/info_records.py:204`, `backend/app/modules/p2p/info_records.py:211`, `backend/app/modules/p2p/info_records.py:228`, `backend/app/modules/p2p/info_records.py:244`). Quotations are limited by the caller's RFQ data scope (`backend/app/modules/p2p/info_records.py:215`).

The "rate today" of a vendor is the first that applies of:

| Order | Source | Condition | Source |
|---|---|---|---|
| 1 | `contract` | The rate contract is valid today and has a price | `backend/app/modules/p2p/info_records.py:259` |
| 2 | `quote` | The last quotation is valid today (no validity date counts as valid) and has a net price | `backend/app/modules/p2p/info_records.py:261` |
| 3 | `last_po` | The vendor has a released PO line for the item | `backend/app/modules/p2p/info_records.py:263` |

A price record that only mirrors the last PO is not shown as a rate contract. It is a mirror when it has a last PO, its price equals the last PO price, and it has no validity dates, minimum order quantity or lead time (`backend/app/modules/p2p/info_records.py:237`). The rows are sorted: blocked vendors last, vendors without a rate after those with one, then by rate ascending, then by vendor name (`backend/app/modules/p2p/info_records.py:269`). The summary holds the last PO, the lowest, highest and average PO price, the best current rate among vendors that are not blocked, and whether an approved-vendor list exists for the item (`backend/app/modules/p2p/info_records.py:271`).

### 4.6 Vendors for an item (RFQ vendor picking)

Two lookups list the vendors that can supply an item, both keyed by the Item Master id only:

| Lookup | Content | Source |
|---|---|---|
| `GET /p2p/vendors/for-item` | Active vendors with an active catalog line linked to the item, cheapest price first, lines without a price last | `backend/app/modules/p2p/routes/vendors.py:256`, `backend/app/modules/p2p/routes/vendors.py:264`, `backend/app/modules/p2p/routes/vendors.py:267` |
| `GET /p2p/info-records/for-item` | The price records of the item (valid-today first, then price), the approved-vendor list and the last released PO price | `backend/app/modules/p2p/routes/info_records.py:205`, `backend/app/modules/p2p/routes/info_records.py:214`, `backend/app/modules/p2p/routes/info_records.py:217` |

The Raise RFQ page shows, for each picked line, vendor suggestions from the vendor lookup and marks a suggested vendor that is not active (`frontend/src/app/dashboard/p2p/rfq/new/page.tsx:448`).

## 5. Price records and catalog lines

### 5.1 Vendor catalog

Catalog lines are changed from the vendor detail page. The routes are under `/p2p/vendors/{id}/catalog` (`backend/app/modules/p2p/routes/vendors.py:600`, `backend/app/modules/p2p/routes/vendors.py:608`, `backend/app/modules/p2p/routes/vendors.py:620`, `backend/app/modules/p2p/routes/vendors.py:634`).

| Rule | HTTP | Source |
|---|---|---|
| Item name is required | 422 "Item name is required." | `backend/app/modules/p2p/routes/vendors.py:589` |
| Price may not be negative | 422 "Price can't be negative." | `backend/app/modules/p2p/routes/vendors.py:591` |
| Lead time may not be negative | 422 "Lead time can't be negative." | `backend/app/modules/p2p/routes/vendors.py:593` |
| Currency is upper-cased and defaults to INR | none | `backend/app/modules/p2p/routes/vendors.py:595` |
| "Valid to" may not be before "Valid from" | 422 | `backend/app/modules/p2p/routes/vendors.py:596` |
| A given Item Master item must exist | 422 "That Item Master item doesn't exist — pick the item again." | `backend/app/modules/p2p/routes/vendors.py:577` |
| Catalog line not found on that vendor | 404 "Catalog item not found — refresh the page." | `backend/app/modules/p2p/routes/vendors.py:625` |

Catalog import (`POST /p2p/vendors/{id}/catalog/import`) takes the columns Item Name *, Part Code, Make, Unit, Price, Currency, Dimensions, Technical Specification, Lead Time (days), Remarks. A row with the same item name and part code (compared without case) as an existing line updates that line in place; other rows are added. The import does not set an Item Master item, so imported lines stay unlinked until someone links them (`backend/app/modules/p2p/routes/vendors.py:645`, `backend/app/modules/p2p/routes/vendors.py:667`, `backend/app/modules/p2p/routes/vendors.py:682`). Each import writes the audit action `catalog_imported` (`backend/app/modules/p2p/routes/vendors.py:696`). The catalog export is refused for a user who does not see prices on Vendors: 403 "The catalog export carries the vendor's prices, and your role doesn't show prices on Vendors (p2p:vendors.prices:view). ..." (`backend/app/modules/p2p/routes/vendors.py:705`).

Two more catalog routes:

| Route | Permission and behaviour | Source |
|---|---|---|
| `GET /p2p/vendors/{id}/catalog/template` | Needs `p2p:vendors:import` and `p2p:vendors.catalog:import`. Returns the CSV file `vendor_catalog_template.csv` with the import columns and one sample row. 404 when the vendor does not exist | `backend/app/modules/p2p/routes/vendors.py:652`, `backend/app/modules/p2p/routes/vendors.py:654`, `backend/app/modules/p2p/routes/vendors.py:656` |
| `GET /p2p/vendors/{id}/catalog/export` | Needs `p2p:vendors:export`, `p2p:vendors.catalog:export` and visible rates (403 otherwise, text above). Returns an Excel sheet of all lines of the vendor, active or not, sorted by item name, with the import columns and a column "Active" (Yes or No) | `backend/app/modules/p2p/routes/vendors.py:702`, `backend/app/modules/p2p/routes/vendors.py:704`, `backend/app/modules/p2p/routes/vendors.py:710`, `backend/app/modules/p2p/routes/vendors.py:711`, `backend/app/modules/p2p/routes/vendors.py:714` |

Catalog lines have no audit rows for single add, edit or remove in the Procurement catalog routes (`backend/app/modules/p2p/routes/vendors.py:608`, `backend/app/modules/p2p/routes/vendors.py:634`).

### 5.2 Price records (Item Rates)

| Action | Rule | Source |
|---|---|---|
| Create a rate contract | The vendor and the item must exist (422 "Pick the vendor from the vendor master ..." and "Pick the item from the Item Master — add it in Store › Item Master first if it's new."). Validity dates in order. The create route refuses a second active price record for the same vendor and item, but a PO release can still add one (section 4.3): 409 "... already has a saved rate for <item> — edit that one." Fields taken from the form: unit price, lead time, minimum order quantity, validity dates, make, remarks | `backend/app/modules/p2p/routes/info_records.py:116`, `backend/app/modules/p2p/routes/info_records.py:119`, `backend/app/modules/p2p/routes/info_records.py:122`, `backend/app/modules/p2p/routes/info_records.py:125` |
| Change a record | Price, lead time, minimum order quantity, validity dates, make, remarks and the active flag can change. The item and the vendor cannot (422). Each change is written to the audit log | `backend/app/modules/p2p/routes/info_records.py:138`, `backend/app/modules/p2p/routes/info_records.py:144`, `backend/app/modules/p2p/routes/info_records.py:146`, `backend/app/modules/p2p/routes/info_records.py:155` |
| End a rate contract | The page sets `is_active` to false. The next PO then takes the last PO rate instead. Past POs are not changed | `frontend/src/app/dashboard/p2p/info-records/page.tsx:449` |
| Link an old catalog line | Once, by a person, to an Item Master item. A line that already has an item gives 409 "This catalog line is already linked ... — a link can't be changed." A second active record of the same vendor and item gives 409 asking to deactivate one first | `backend/app/modules/p2p/routes/info_records.py:160`, `backend/app/modules/p2p/routes/info_records.py:168`, `backend/app/modules/p2p/routes/info_records.py:173` |

Field limits (`backend/app/modules/p2p/schemas/mm_purchasing.py:202`): `unit_price` 0 or more; `lead_time_days` 0 to 3650; `min_order_qty` 0 or more. The Rate contract form needs a vendor and an agreed rate above 0 (`frontend/src/app/dashboard/p2p/info-records/page.tsx:138`, `frontend/src/app/dashboard/p2p/info-records/page.tsx:139`).

The API list `GET /p2p/info-records` accepts `store_item_id`, `vendor_id`, `unlinked`, `search` (item name, part code or vendor name) and a `limit` of 1 to 2000, default 500 (`backend/app/modules/p2p/routes/info_records.py:106`, `backend/app/modules/p2p/info_records.py:167`).

### 5.3 Approved vendors (source list)

| Rule | Source |
|---|---|
| An item with at least one source-list entry may be ordered only from a listed vendor that is not blocked and whose entry is valid on the PO date. An item with no entry is not restricted | `backend/app/modules/p2p/info_records.py:81`, `backend/app/modules/p2p/info_records.py:96` |
| The refusal is 409 "<item> can't be ordered from <vendor>: <reason>. Approved sources: <names>. Order from an approved source, or ask Procurement to add the vendor in Procurement › Item Rates › Approved vendors." The reason is one of: blocked in its approved-vendor list; entry not valid on the date; not in the approved-vendor list | `backend/app/modules/p2p/info_records.py:102`, `backend/app/modules/p2p/info_records.py:110` |
| The check runs when a PO draft is built from an RFQ and when a PO amendment adds lines | `backend/app/modules/p2p/routes/rfq.py:1100`, `backend/app/modules/p2p/po_amendments.py:432` |
| One entry per item and vendor (database constraint and 409 "... is already an approved vendor for ... — edit that entry.") | `backend/app/modules/p2p/models/source_list.py:19`, `backend/app/modules/p2p/routes/info_records.py:258` |
| At most one entry per item is "fixed": marking one clears the mark on the others of that item | `backend/app/modules/p2p/routes/info_records.py:245` |
| The list for an item is shown with fixed entries first, then by vendor name; `valid_today` is true when the entry is not blocked and valid today | `backend/app/modules/p2p/info_records.py:157`, `backend/app/modules/p2p/info_records.py:164` |
| Each add, change and removal is written to the audit log (`source_added`, `source_updated`, `source_removed`) | `backend/app/modules/p2p/routes/info_records.py:265`, `backend/app/modules/p2p/routes/info_records.py:282`, `backend/app/modules/p2p/routes/info_records.py:295` |

### 5.4 Item Master link for purchase lines

A requisition line is picked from the Item Master, and its id is copied to the PO line and used on the goods receipt (`backend/app/modules/p2p/routes/p2p_requests.py:832`, `backend/app/modules/p2p/routes/p2p_requests.py:892`, `backend/app/modules/p2p/routes/goods_receipts.py:720`). Rules:

| Rule | Source |
|---|---|
| A purchasable item must exist and be `active`; otherwise 422 "<line>: pick the item from the Item Master. If it's a new item, add it first in Store › Item Master, then select it here." or "... is <status> in the Item Master, so it can't be purchased. Pick another item, or ask Store to make it active again." | `backend/app/modules/p2p/item_link.py:23`, `backend/app/modules/p2p/item_link.py:33` |
| A requisition line copies the item name, part code (part number or manufacturer part number), unit and category from the item when it is raised | `backend/app/modules/p2p/item_link.py:42` |
| The PO item category is `service` for item type `service`, `asset` for type `asset`, otherwise `stock` | `backend/app/modules/p2p/models/purchase_order.py:25`, `backend/app/modules/p2p/item_link.py:54` |
| A line may instead be typed by hand when the item is not in the Item Master yet. It needs a name, a category (up to 100 characters) and a unit (up to 20 characters, kept upper case). The name and technical details together may not exceed 255 characters. A typed category that matches an active Item Master category takes that category's name and type. The line has no Item Master id until Store links it on the goods receipt | `backend/app/modules/p2p/item_link.py:66`, `backend/app/modules/p2p/item_link.py:80`, `backend/app/modules/p2p/item_link.py:87`, `backend/app/modules/p2p/item_link.py:98`, `backend/app/modules/p2p/item_link.py:104` |

The functions are called when a requisition is saved, when a PO amendment adds a line, when a PO line is linked, and on goods receipt (`backend/app/modules/p2p/routes/p2p_requests.py:832`, `backend/app/modules/p2p/po_amendments.py:160`, `backend/app/modules/p2p/routes/purchase_orders.py:204`, `backend/app/modules/p2p/routes/goods_receipts.py:720`).

## 6. Rate visibility rules

Rates are hidden in the API response, not in the database. The function `mask_for` blanks every money field in a response for a user who may not see rates (`backend/app/modules/p2p/pricing.py:100`).

| Rule | Source |
|---|---|
| The fields blanked are listed in `PRICE_FIELDS`, for example `unit_price`, `line_total`, `total_value`, `quoted_price`, `freight_total`, `packing_total`, `discount_pct`, `landed_total`, `landed_unit`, `default_price`, `avg_price`, `last_price`. A model field that cannot be empty is left alone, so the response stays valid | `backend/app/modules/p2p/pricing.py:19`, `backend/app/modules/p2p/pricing.py:64`, `backend/app/modules/p2p/pricing.py:73` |
| Landed-cost fields (`po_rate`, `landed_rate`, `allocated` and others) are blanked by the landed-cost routes through the same function | `backend/app/modules/p2p/pricing.py:31`, `backend/app/modules/p2p/routes/landed_cost.py:68` |
| Each tab has its own switch: `p2p:rfq.prices:view`, `p2p:purchase_orders.prices:view`, `p2p:vendors.prices:view` ("Prices & rates"). The requisition tab has `p2p:purchase_requisitions.prices:view` ("Prices & PO values") | `backend/app/core/features/p2p.py:71`, `backend/app/core/features/p2p.py:103`, `backend/app/core/features/p2p.py:122`, `backend/app/core/features/p2p.py:53` |
| A holder of Edit on R.F.Q, Purchase Orders or Vendors always sees that tab's rates, because they type them and a blanked rate sent back would wipe the stored one | `backend/app/modules/p2p/pricing.py:37`, `backend/app/modules/p2p/pricing.py:50`, `backend/app/modules/p2p/pricing.py:51` |
| A user who reaches a tab's data without View on that tab (for example the Purchase desk reading the vendor master) is not governed by that tab's switch and keeps seeing rates | `backend/app/modules/p2p/pricing.py:46`, `backend/app/modules/p2p/pricing.py:47` |
| For cross-tab lookups the strict form applies: View on the tab and its switch (or Edit on an editor tab). A caller who only reaches the lookup gets rates blanked | `backend/app/modules/p2p/pricing.py:54`, `backend/app/modules/p2p/pricing.py:59` |
| The vendor catalog lookup, `/for-item` and every Item Rates endpoint use the strict form. Any one of the Vendors, R.F.Q or Purchase Orders switches is enough | `backend/app/modules/p2p/routes/vendors.py:248`, `backend/app/modules/p2p/routes/vendors.py:251`, `backend/app/modules/p2p/routes/info_records.py:62`, `backend/app/modules/p2p/routes/info_records.py:67` |
| RFQ responses are masked with the R.F.Q switch (the RFQ list, detail, quotes, comparison). The split proposal is masked with the Purchase Orders switch | `backend/app/modules/p2p/routes/rfq.py:552`, `backend/app/modules/p2p/routes/mm_quotations.py:223`, `backend/app/modules/p2p/routes/mm_quotations.py:440` |
| The comparison export and the catalog export are refused outright without rates | `backend/app/modules/p2p/routes/mm_quotations.py:229`, `backend/app/modules/p2p/routes/vendors.py:705` |
| The email to Accounts has a blank rate column for a recipient who does not see rates on Purchase Orders | `backend/app/modules/p2p/rfq_handoff.py:633`, `backend/app/modules/p2p/rfq_handoff.py:741` |
| On the vendor detail page, rates in the catalog show only when the user does not reach the page through the Vendors tab, or holds Edit or the Vendors prices switch | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:50` |
| In the RFQ detail page, the PO value column shows only with `p2p:purchase_orders.prices:view` or `p2p:purchase_orders:edit` | `frontend/src/app/dashboard/p2p/rfq/[id]/page.tsx:83` |

## 7. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| Open the Item Rates lookups (list, default price, price history, for-item, item overview) | One of: `p2p:vendors:view`, `p2p:rfq:view`, `p2p:purchase_orders:view`, or the Purchase app. The list and the source list also need `p2p:vendors.info_records:view` when the caller holds `p2p:vendors:view` | PO and quotation history follow the caller's Procurement data scope where a user is passed | `backend/app/modules/p2p/routes/info_records.py:49`, `backend/app/modules/p2p/routes/info_records.py:110` |
| Create a rate contract or approved-vendor entry | `p2p:vendors:edit` and `p2p:vendors.info_records:create` | None | `backend/app/modules/p2p/routes/info_records.py:38`, `backend/app/modules/p2p/routes/info_records.py:118`, `backend/app/modules/p2p/routes/info_records.py:254` |
| Change a rate contract, an entry, or link a line | `p2p:vendors:edit` and `p2p:vendors.info_records:edit` | None | `backend/app/modules/p2p/routes/info_records.py:140`, `backend/app/modules/p2p/routes/info_records.py:164`, `backend/app/modules/p2p/routes/info_records.py:272` |
| Remove an approved-vendor entry | `p2p:vendors.info_records:delete`, then the company delete rule for `p2p:vendors` | An entry you created, admins any | `backend/app/modules/p2p/routes/info_records.py:292`, `backend/app/modules/p2p/routes/info_records.py:293` |
| Catalog lines | `p2p:vendors.catalog:view`, `create`, `edit`, `delete`, `import`, `export` with the matching `p2p:vendors` tab action | None | `backend/app/modules/p2p/routes/vendors.py:602`, `backend/app/modules/p2p/routes/vendors.py:610`, `backend/app/modules/p2p/routes/vendors.py:622`, `backend/app/modules/p2p/routes/vendors.py:636` |

The feature `info_records` is labelled "Item Rates tab" and inherits view from the Vendors tab view, create and edit from edit, and delete from delete (`backend/app/core/features/p2p.py:119`). The feature `catalog` is labelled "Vendor catalog" and inherits create, edit and delete from edit, and import and export from import and export (`backend/app/core/features/p2p.py:116`).

## 8. Approvals

Price records, rate contracts, catalog lines and the approved-vendor list have no approval step in the code (`backend/app/modules/p2p/routes/info_records.py:116`, `backend/app/modules/p2p/routes/info_records.py:138`). A rate reaches the price records through an approved purchase order (section 4.3). See the [approval types reference](../../03-reference/approval-types.md) for the documents that use the approval engine.

## 9. Numbering and generated documents

Price records and source-list entries have no document number. The generated outputs are the catalog export `<vendor code>_catalog.xlsx` and the catalog import template `vendor_catalog_template.csv` (`backend/app/modules/p2p/routes/vendors.py:715`, `backend/app/modules/p2p/routes/vendors.py:656`).

## 10. Links to other modules

| Reads from / writes to | What | Source |
|---|---|---|
| Store, Item Master | The item id, code, name, unit, part numbers and type | `backend/app/modules/p2p/routes/info_records.py:75`, `backend/app/modules/p2p/item_link.py:42` |
| Procurement RFQ | Quotation lines feed "last quotation"; the comparison shows the last PO price; PO drafts take the price proposal | `backend/app/modules/p2p/info_records.py:211`, `backend/app/modules/p2p/quotation_compare.py:122`, `backend/app/modules/p2p/routes/rfq.py:1103` |
| Procurement purchase orders | Released PO lines are the price history; approval and amendments write rates back | `backend/app/modules/p2p/info_records.py:115`, `backend/app/modules/p2p/approvals.py:281` |
| Vendors | Catalog lines and source-list entries point to the vendor | `backend/app/modules/accounts/models/vendor_catalog_item.py:20`, `backend/app/modules/p2p/models/source_list.py:19` |
| Finance | The vendor catalog table belongs to the shared vendor master of Accounts | `backend/app/modules/accounts/models/vendor_catalog_item.py:10` |

See [receipts.md](../store/receipts.md) for how a goods receipt posts stock at the purchase order rate.

## 11. Not built or switched off

| Item | What the code shows | Source |
|---|---|---|
| Approval of rate contracts | None | `backend/app/modules/p2p/routes/info_records.py:116` |
| Automatic price proposal in the Upload PO flow | The proposal is computed at draft time and then replaced by the typed Tally price (`price_source` `manual`) | `backend/app/modules/p2p/routes/rfq.py:1103`, `backend/app/modules/p2p/routes/rfq.py:1291` |
| Linking by name or part code | Not done. Old lines typed by name are linked once by a person; a link cannot be changed | `backend/app/modules/p2p/routes/info_records.py:168` |
| Currency conversion | The code stores a currency per catalog line and does no conversion; rates are shown with the rupee sign on the Item Rates page | `backend/app/modules/p2p/routes/vendors.py:595` |
| Audit rows for single catalog line changes | Not written in the catalog routes | `backend/app/modules/p2p/routes/vendors.py:608` |

## Open questions

1. Catalog imports and Item Master links. Imported catalog lines have no Item Master item, so their prices do not take part in the price proposal until they are linked (`backend/app/modules/p2p/routes/vendors.py:682`, `backend/app/modules/p2p/info_records.py:33`). Looked at the import route and `info_record`. The code does not say whether the owner wants the import to match items.
2. Last PO price in the comparison. The lookup is not limited by the data scope of the user (`backend/app/modules/p2p/quotation_compare.py:122`); only the prices switch masks it. Looked at `comparison` and `last_po_price`. The code does not say whether this is intended.
3. Price record choice with several active lines. The code picks the most recently updated valid record. The create route refuses a second active record for one vendor and item, the model has no unique index for it, and `upsert_from_po` creates a record whenever none is valid on the PO date (`backend/app/modules/p2p/routes/info_records.py:122`, `backend/app/modules/accounts/models/vendor_catalog_item.py:35`). Whether duplicates exist in live data cannot be read from the code.
