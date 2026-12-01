---
doc_id: ERP-MOD-PRO-001
title: Products: overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-25
review_cycle: Monthly
---

# Products: overview

## 1. Purpose and place in the business flow
Products is the **finished-product master** of Premnath Rail Tools: the vehicles the company builds and sells, and the add-ons (applications) sold with them. It sits at the start of the core flow, between Customer > BD and R&D: Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance. BD quotes from it, Design, Production and Projects trace back to it through the linked Store item, and Service starts a machine's warranty from its default warranty months.

Products is a **tab of CRM** (tab id `products`, label Products) since 2026-10-30; the pages keep the `/dashboard/products` address and show the CRM navigation. Pricing is a section inside a product, not a separate module.

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Product master: code, name, type, status, model, descriptions, specifications | Bill of materials and engineering drawings (Design and Production) |
| Applications (add-ons) as a product type | Stock quantities (Store) |
| Pricing: list price and country prices, spare and service rates, customer discounts, freight, validity dates, minimum price | Customer-specific prices for finished products (refused by design; spares and discounts may be per customer) |
| Link of one product to one finished-good Store item | Sales Orders (retired 2026-10-30) |
| Exact-match linking of old free-text product names to the master | Fuzzy matching; a person picks the product when nothing matches exactly |
| Role-wise visibility of type and status values | Admin-configurable fields (fields are coded) |

## 3. Screens and navigation
| Tab / screen | Purpose | Main actions |
|---|---|---|
| CRM > Products (`/dashboard/products`) | List of products and applications, ordered by type then code | + New Product; filter by Type and Status; search by code, old code, name or model; open a row |
| Product page (`/dashboard/products/[ref]`) | Summary (status, code, type, created by), Master data (Model number, Unit, HSN code, Warranty, Store item), Description, Technical specifications, Pricing, linked Knowledge Hub documents | Edit, Delete (only while In development), ← Back |
| Add / Edit Product (popup form; `/dashboard/products/new`, `/[ref]/edit`) | Product or Application choice, Code (read-only, given on save), Name, Type, Model number, Status, short and detailed description, Technical specifications (one per line), Pricing, Sales & service defaults (Unit, HSN code, Warranty (months), Finished-good store item) | Save, Cancel |
| Pricing section of a product | Table of price records with filters (type, country, customer, current only) | + New price, edit, delete a price record |

## 4. Roles and access
Permission ids follow `module:tab:action`; Products grants live under module `crm`. Catalogue: [Permissions](../../12-reference/permissions.md).

| Role / grant | Can do | Data scope |
|---|---|---|
| `crm:products:view` | Open the list and pages | Master data, visible to all roles that hold the tick |
| `crm:products:create` / `edit` / `delete` | Add, change, delete products and applications | Delete follows the role's per-module Delete scope; a product can be deleted only while In development |
| `crm:products.specifications:view` (section) | See the Technical specifications block | |
| `crm:products.pricing:view/create/edit/delete` (section) | See, add, change, remove price records | |
| `crm:products.prices:view` (sensitive) | See amounts in Pricing | Without it the section shows, with the amounts blank |
| `crm:inquiries_tenders.quotations:create/edit/approve` | May ask for the one resolved price when pricing a quotation (not the price book) | Customer must be inside the user's CRM scope |

By owner decision on 2026-11-14 the matrix tick alone decides authority.

## 5. Approvals
Products and prices have no approval workflow. A quotation line priced differently from the price book needs a reason on the line; the quotation itself is approved through `crm.quotation` (see [CRM](../crm/overview.md)). The minimum price on a price record is stored so a deviation can be flagged; the check `below_min` exists in `products/pricing.py` (verify: no caller blocks a save on it today).

## 6. Data
Numbering: **one running number per product type** (01, 02 ... 99, 100), given by the system, kept in `accounts_number_series` under `PRODUCTS/<type>`; a deleted product's number is never reused. A code is always read with its type because "Rail-road vehicle 01" and "Application 01" are different products. The earlier hand-typed code is kept in `old_code`.

| Table | Purpose |
|---|---|
| `products` (`FinishedProduct`) | The master. Unique on type and code. Fields include `name`, `product_type`, `status`, `model_number`, `short_description`, `description`, `technical_specification` (free text), `hsn_code`, `uom` (default Nos), `warranty_months`, `store_item_id` |
| `product_specifications` | Old parameter/value/unit rows; kept for history and shown when a product has no free-text specification |
| `product_applications`, `product_application_links` | Old application list and its links to products; still served by the API, no screen uses it (see section 9) |
| `product_price_conditions` | Price, Discount and Freight records |

Product types (coded): Rail-road vehicle, Rail bound vehicle, Application. Statuses: In development, Active, Phased out, Discontinued. Full columns: [Database dictionary: products](../../12-reference/database/products.md).

## 7. Interfaces
- API: [API reference: products](../../12-reference/api/products.md). Code map: [backend-products](../../12-reference/code/backend-products.md).
- CRM: quotation lines, inquiry product lines and the legacy `crm_products` catalogue point to `products.id`; a quotation line takes its price from Pricing.
- Store: `store_item_id` links one product to one finished-good item (one item can represent only one product); spare prices use Item Master items by id, never by name.
- Finance: price currency is any active currency of the Finance currency master; the "Convert" helper shows a price in every active currency at the day's rate.
- Service: `warranty_months` is the starting point for a machine's warranty.
- Knowledge Hub: documents linked to a product show on its page.
- Guided tour: `frontend/src/lib/tour/configs/crmProducts.ts`.

## 8. Settings (gear icon)
None of its own. Role-wise visibility (Organization > Role & Permissions > CRM > Products > Visibility) decides which Type and Status values and which form sections a role sees.

## 9. Known limits and deferred items
- Finished products are priced by country, never by customer. A discount is always agreed with a customer.
- Only three product types exist since 2026-11-12. Machine, equipment, attachment and paid-service types were moved to vehicle or application by a migration.
- An "Application" is now a product of type Application, quoted as its own line. The older application list (`product_applications`) and the `application_ids` field of the API remain but the Add / Edit Product form has no picker for them (verify with the owner whether to remove them).
- The "Product Mapping" screen and its permission were folded into CRM > Products; the matching code (`products/linking.py`) still links new and edited rows, but the screen that listed unmatched texts is not in the code (verify).
- A user-visible error in `products/pricing.py` still says "(Sales > Products)" for the product picker; it should say CRM > Products.

## Open points
- verify: `below_min` has a caller that enforces the minimum price.
- verify: whether the Product Mapping list has moved elsewhere or is no longer reachable.
- verify: use of `product_applications` by any current screen or report.
- verify: Knowledge Hub product links count on the product page.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [CRM overview](../crm/overview.md) · [Store overview](../store/overview.md) · [Service and Commissioning](../service-commissioning/overview.md)
