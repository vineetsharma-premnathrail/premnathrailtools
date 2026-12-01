---
doc_id: ERP-IO-PRO-001
title: Products: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Products: inputs and outputs

## 1. Inputs

### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Add / Edit Product | Product or Application | choice | Yes | Fixed once the record is saved | Decides the type list |
| | Code | read-only | n/a | Next running number of the type, given on save | The earlier code shows on hover when there was one |
| | Name | text | Yes | Up to 200 characters; not blank | e.g. RRB Sanding Vehicle |
| | Type | list | Yes (products) | Rail-road vehicle or Rail bound vehicle; role may limit values | Changing it gives a new code |
| | Model number | text | No | Up to 100 | Used to match old text |
| | Status | list | Yes | In development, Active, Phased out, Discontinued | Default Active |
| | Short description (one line, for quotations) | text | No | Up to 300 | |
| | Detailed description | text | No | | |
| | Technical specifications | text | No | One specification per line | Prints on quotations and the product page |
| | List price and Currency (new product only) | number / list | No | 0 or more; any active currency | Creates the first list price record after Save |
| | Unit | text | No | Up to 20; default Nos | |
| | HSN code | text | No | Up to 20 | Filled from the Store item when empty |
| | Warranty (months) | number | No | 0 to 240 | Starting point for a machine's warranty |
| | Finished-good store item | search | No | Active Store item; one item per product | "x" unlinks |
| Price form (Pricing section) | Type | list | Yes | Price, Discount, Freight | |
| | For (item) | list | Yes | Product (locked on the product page), Spare (Item Master), Service rate, All items | Price is never All items; Freight is only All items |
| | Customer / Country | pick | No | Not both; country on prices only; products are priced by country | "All customers (list)" and "All countries (list price)" are the defaults |
| | Currency | list | Yes | INR or any active Finance currency | Country suggests a currency |
| | Amount or Percent | number | Yes | Price: 0 or more; Discount: above 0 to 100; Freight: amount above 0 or percent above 0 to 100 | |
| | Freight basis | list | Freight | Per order (Rs) or % of order value | |
| | Minimum price | number | No | Not negative, not above the rate | |
| | Unit of measure | text | No | | Service rates have a fixed unit |
| | Valid from, Valid to | date | Valid from | Valid to not before Valid from | Open-ended when Valid to is empty |
| | Remarks | text | No | | |

### 1.2 Imports
None. Products and prices are keyed in on screen. (Item Master import is a Store function.)

### 1.3 Uploads
None on the Product form. Product documents, catalogues and price lists are kept in the CRM Knowledge Hub and linked to a product; see [CRM inputs and outputs](../crm/io.md).

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| None of its own | Product name, model, short description and specifications print on the quotation (managed Word document, "Save & Edit in Word"; PDF secondary) | Quotation number `QT-...` | Quotation creator (see [CRM](../crm/io.md)) |

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Products list (screen) | Code, Name, Type, Model, Status and more (columns can be hidden by role) | Type, Status, search | `crm:products:view` |
| Price records (screen) | Type, item, customer, country, value, validity, current | Type, country, customer, current only | `crm:products.pricing:view` (amounts need `crm:products.prices:view`) |
| Price in other currencies | Currency, rate, amount | Day | `crm` or `erp` app access |
| Resolved price (API) | Price, source (customer, country, list), unit, currency, discount | Product or spare or service rate, customer, day | Pricing View, or quotation Create / Edit / Approve for the one price |

There is no Excel export of products or prices (verify).

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| None | n/a | n/a | n/a |

## 3. Data flow
```mermaid
flowchart LR
  F[Product and price forms] --> V[Validation: codes, overlap, country rule]
  V --> D[(products, product_price_conditions)]
  D --> R[resolve price]
  R --> Q[Quotation line]
  D --> L[Exact-match linking]
  L --> I[Inquiry and quotation lines]
  D --> S[Store item link]
```
Figure 1: Products data flow. Forms are validated and stored; prices are read by quotation lines; saved text on inquiries and quotations is linked back to the master; one product links one Store item.

## Open points
- verify: columns of the Products list and which can be hidden (`VisTh`, `HIDEABLE` in `page.tsx`).
- verify: whether any export of the price book exists in Reports or Finance.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API reference: products](../../12-reference/api/products.md) · [Database dictionary: products](../../12-reference/database/products.md)
