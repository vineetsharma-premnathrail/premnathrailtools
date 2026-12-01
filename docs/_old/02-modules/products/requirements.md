---
doc_id: ERP-SRS-PRO-001
title: Products: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Products: requirements

## 1. Introduction
**Purpose.** State what the Products tab of CRM must do (finished-product master, applications, pricing, product linking), as verified in the code on 2026-11-25. **Scope boundary.** Quotation use of products is in [CRM requirements](../crm/requirements.md); stock and BOM are outside. Tests are under `backend/app/tests/`.

**Terms.** *Product*: a finished vehicle. *Application*: an add-on sold with a product when the customer asks; a product of type Application. *Price record* (price condition): one row of type Price, Discount or Freight. *List price*: a price with no customer and no country.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-PRO-001 | The system shall let a user with Create add a product with a name, type, status and optional model number, descriptions, specifications, HSN code, unit, warranty months and Store item. | Must | Core flow | `routes/products.py` `create_product` |
| FR-PRO-002 | The system shall give each product a code that is the next running number of its type (01, 02 ...), never typed, never reused. | Must | Owner, 2026-11-12 | `numbering.py` |
| FR-PRO-003 | The system shall offer only the types Rail-road vehicle, Rail bound vehicle and Application, and the statuses In development, Active, Phased out, Discontinued. | Must | Owner, 2026-11-12 | `models/product.py` |
| FR-PRO-004 | The system shall give a product a new code of the new type when its type is changed. | Must | | `update_product` |
| FR-PRO-005 | The system shall list products ordered by type then code ascending, and filter by search (code, old code, name, model), type, status and application. | Must | Tables sort by code | `list_products` |
| FR-PRO-006 | The system shall store technical specifications as free text, one per line, and still show the old parameter rows for a product that has no free text. | Should | 2026-10-28 | `ProductForm.tsx`, `[id]/page.tsx` |
| FR-PRO-007 | The system shall let a user change a product and refuse a blank name. | Must | | `update_product` |
| FR-PRO-008 | The system shall delete a product only while its status is In development, and tell the user to set Discontinued instead otherwise. | Must | | `delete_product` |
| FR-PRO-009 | The system shall link a product to at most one Store item and a Store item to at most one product. | Must | Item Master by id | `_store_item` |
| FR-PRO-010 | The system shall let a user add, change and remove Price, Discount and Freight records with a valid-from date and an optional valid-to date. | Must | | `routes/price_conditions.py` |
| FR-PRO-011 | The system shall price a finished product by list price (no country) or by country, in any active currency of the Finance currency master, never per customer. | Must | Owner, 2026-10-29 | `pricing.validate` |
| FR-PRO-012 | The system shall refuse two live records with the same type, item, customer and country whose dates overlap and say which record to end. | Must | | `pricing.check_overlap` |
| FR-PRO-013 | The system shall resolve a price for an item, customer and day: customer price, else country price (customer's country), else list price; a customer discount (item-specific, else customer-wide); freight (customer, else list). | Must | | `pricing.resolve` |
| FR-PRO-014 | The system shall price spares by Item Master item and service rates by a coded list (labour per hour, visit charge, transport per km, stay per day). | Should | Item code rule | `models/price_condition.py` |
| FR-PRO-015 | The system shall show a price in every active currency at Finance's rate for the day and name the missing rate where one is absent. | Could | | `GET /products/price-conditions/convert` |
| FR-PRO-016 | The system shall blank amounts in price responses for a user without Prices & sales values and give a quotation user only the one resolved price. | Must | Permission model | `price_conditions._out`, `resolve_price` |
| FR-PRO-017 | The system shall record the list price on a quotation line from the price book and require a reason when the entered price or discount differs. | Must | | `linking._price_quotation_line` |
| FR-PRO-018 | The system shall link a new or edited inquiry, quotation line or legacy catalogue row to a product by exact match of code, old code, model number or name (with model), and leave it unlinked when no single product matches. | Should | Product merge | `linking.py` |
| FR-PRO-019 | The system shall write an audit entry (field names only, no amounts) for every price record change. | Must | Audit | `price_conditions._audit` |
| FR-PRO-020 | The system shall let a role limit which Type and Status values it may pick, and still allow editing a product that already holds a value the role no longer offers. | Should | Visibility rules | `update_product`, `product_meta` |
| FR-PRO-021 | The system shall keep application records retired (inactive), never deleted, with a unique code. | Could | | `routes/applications.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-PRO-001 | Product name is required. | `create_product`, `update_product` |
| BR-PRO-002 | Warranty is 0 to 240 months or empty. | `_check_numbers` |
| BR-PRO-003 | A product is priced by country, not by customer; a discount needs a customer; freight is per order or percent and is for All items; a price is always for one item. | `pricing.validate` |
| BR-PRO-004 | A country and a customer cannot both be set on one record; a country applies to prices only. | `pricing.validate` |
| BR-PRO-005 | Minimum price cannot be negative or above the rate. | `pricing.validate` |
| BR-PRO-006 | A discount is above 0 and up to 100 percent; a freight percent is above 0 and up to 100; a freight amount is above 0. | `pricing.validate` |
| BR-PRO-007 | "Valid to" cannot be before "valid from". | `pricing.validate` |
| BR-PRO-008 | Only an Active or In-development product can be quoted. | `routes/workflow.py` (CRM) |
| BR-PRO-009 | Deleting a price record never changes a document line already priced from it (the rate is copied to the line). | `delete_condition` |
| BR-PRO-010 | The key of a price record (type, item, customer) cannot be changed; end the record and create a new one. | `update_condition` |
| BR-PRO-011 | Application codes are unique, upper-case, up to 30 characters. | `routes/applications.py` |
| BR-PRO-012 | Matching to the product master is exact only; a bare running number like "04" never links a product. | `linking.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-PRO-001 | Security | Every route needs View on CRM > Products; writes need the matching action; pricing routes need the Pricing feature actions. |
| NFR-PRO-002 | Security | Prices are hidden without Prices & sales values; the resolve route returns blank amounts to a user who may see the section but not the amounts. |
| NFR-PRO-003 | Audit | Price record changes are audited with field names and the item kind. |
| NFR-PRO-004 | Reliability | Code numbers are taken under an advisory lock and a row lock; two saves never draw the same number. |
| NFR-PRO-005 | Usability | Errors give the reason and the fix; the form is a popup with a draft banner; the code field is read-only. |
| NFR-PRO-006 | Performance | Price list returns up to 2000 records; the item picker returns up to 200 products or 40 spares. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-PRO-002 | Rail-road vehicles 01 to 03 exist and 03 was deleted | A new Rail-road vehicle is saved | It gets 04 |
| FR-PRO-008 | A product is Active | A user deletes it | 409 "<code> is Active - only a product still in development can be deleted. Set its status to Discontinued instead so its history is kept." |
| FR-PRO-009 | A Store item is linked to product A | Another product links it | 409 "That store item is already linked to product <code> (<name>) - one stock item can represent only one product." |
| FR-PRO-011 | A user adds a Price on a product with a customer | The record is saved | 422 "A product is priced by country, not by customer - add a list price (blank country) or a price for one country." |
| FR-PRO-012 | A list price is valid from 2026-01-01 with no end | Another list price starting 2026-06-01 is saved | 409 naming the old record; end it the day before |
| FR-PRO-013 | List price 100, Bangladesh price 120, customer in Bangladesh | A quotation line is priced | 120 (country) is used; a customer elsewhere gets 100 |
| FR-PRO-016 | A user lacks Prices & sales values | Opens Pricing | The section shows and the amounts are blank, with a hint to ask an admin |
| FR-PRO-017 | The list price is 100 | A quotation line enters 90 without a reason | 422 naming the list price and the entered price; enter a reason or use the list price |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file) |
|---|---|---|---|
| FR-PRO-001 to 009, 020 | [Workflows](workflows.md) 2.1 | Add / Edit Product, `/products` | `test_products.py`, `test_products_scope.py` |
| FR-PRO-010 to 016, 019 | 2.2 | Pricing section, `/products/price-conditions` | `test_products.py` (verify: pricing cases) |
| FR-PRO-017 | 2.3 | Quotation lines, `/crm/inquiries/{id}/quotation-products/{pid}/price` | `test_crm_quotations.py` (verify) |
| FR-PRO-018 | 2.4 | automatic on save | `test_products.py` (verify) |
| FR-PRO-021 | n/a | `/products/applications` | none found |

## Open points
- verify: which test file covers pricing overlap and resolve rules.
- verify: whether the Excel or any export lists products (none found).
- verify: FR-PRO-015 test coverage.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [API reference: products](../../12-reference/api/products.md) · [Permissions](../../12-reference/permissions.md)
