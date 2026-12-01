---
doc_id: ERP-WF-PRO-001
title: Products: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Products: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  A[Add product] --> B[Active]
  B --> C[Add list and country prices]
  C --> D[Quotation line picks the product]
  D --> E[Price read from Pricing]
  B --> F[Phased out]
  F --> G[Discontinued]
  A --> H[In development]
  H --> B
```
Figure 1: Product life and its use in quotations. Text equivalent in sections 2.1 to 2.4.

## 2. Processes

### 2.1 Process: add and maintain a product
**Trigger:** a new vehicle or add-on is defined. **Actors:** a user with Create or Edit on CRM > Products. **Result:** a product with a code of its type.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Product user | Clicks + New Product | Opens the form popup; Code shows the next number of the type | 2 |
| 2 | Product user | Chooses Product or Application; enters Name; picks Type (products), Model number and Status | Type and Status lists show the values the role may pick | 3 |
| 3 | Product user | Writes the short and detailed description and the Technical specifications, one per line | Prints the same way on quotations | 4 |
| 4 | Product user | Optional: enters a list price and currency in Pricing | Currency conversions show for the day's rates | 5 |
| 5 | Product user | Sets Unit, HSN code, Warranty (months) and searches the finished-good store item | Warning if the Store item is taken | 6 |
| 6 | Product user | Clicks Save | Takes the next code of the type under a lock; saves; the first list price record is created if one was typed | done |

**States:** In development, Active, Phased out, Discontinued. Only Active (and In development for quoting) products can be quoted; Phased out is still serviced but not sold new; Discontinued is closed except for history. A product may be deleted only in In development.

**Approvals:** none.

**Exceptions and controls:**
| Situation | Message |
|---|---|
| Name empty | "Product name is required, e.g. RRB Sanding Vehicle." |
| Warranty out of range | "Warranty must be between 0 and 240 months - leave it empty if there is no standard warranty." |
| Store item missing | "Store item #<n> not found - pick the finished-good item again from the list." |
| Store item already used | "That store item is already linked to product <code> (<name>) - one stock item can represent only one product." |
| Delete of a live product | "<code> is <status> - only a product still in development can be deleted. Set its status to Discontinued instead so its history is kept." |
| Product not found | "Product #<n> not found - it may have been deleted; go back to the product list." |
| Role does not offer the value | The save is refused with the reason from role-wise visibility; the form already hides those values |

### 2.2 Process: maintain prices (Pricing)
**Trigger:** a price, discount or freight is agreed. **Actors:** a user with Pricing Create, Edit or Delete. **Result:** price records valid for dates.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Pricing user | On the product page, in Pricing, clicks + New price | Opens the price form locked to the product | 2 |
| 2 | Pricing user | Chooses Type (Price, Discount, Freight), item, country or customer (not both), currency, amount or percent, minimum price, unit, Valid from, Valid to, remarks | Picking a country suggests its currency (still changeable) | 3 |
| 3 | Pricing user | Saves | Checks the rules and overlap; writes an audit entry | 4 |
| 4 | Pricing user | To change a rate later, edits the record; to change item, customer or country, ends the record and adds a new one | Key fields cannot change | done |

Rules in short: finished products carry price records with no customer (list, or one country). A Discount is agreed with a customer. Freight is for All items. Spare prices use Item Master items. Service rates use the coded list (Service engineer labour (per hour), Visit charge (per visit), Transport (per km), Stay / boarding (per day)). Only one record may apply to the same key on a day.

**Exceptions and controls:**
| Situation | Message |
|---|---|
| Product priced for a customer | "A product is priced by country, not by customer - add a list price (blank country) or a price for one country." |
| Discount without customer | "A discount is agreed with a customer - pick the customer. (For everyone, lower the list price instead.)" |
| Price for no item | "A price is always for one item - pick the product, spare or service rate." |
| Freight for an item | "Freight is charged per order, not per item - set 'For' to All items." |
| Customer and country together | "Pick a customer or a country, not both - a customer price already applies to that one customer wherever it is." |
| Minimum above rate | "Minimum price Rs <min> is above the rate Rs <rate> - the floor must be at or below the price." |
| Overlap | "This overlaps price record #<id> (valid <from> to <to>) for the same item, customer and country - only one record may apply on a day. End the old record the day before the new one starts (set its 'valid to'), then save this one." |
| Amounts hidden | "Prices are hidden for your role - ask an admin to switch on CRM > Products > Prices & sales values in Organization > Role & Permissions." |
| Missing rate in Convert | "No exchange rate for <code> yet - enter it under Finance > Masters > Currencies & FX." |
| Record gone | "Price condition #<n> not found - it may have been deleted; reload the list." |

### 2.3 Process: price on a quotation line
**Trigger:** a BD user adds a line to a quotation. **Actors:** quotation creator. **Result:** a line with the price-book price or a typed price with a reason.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | BD user | Picks a product (and optionally an Application) on a quotation line | Offers only Active and In-development products | 2 |
| 2 | System | Reads the price | Customer price (none for products), else the country price of the customer's organization, else the list price; discount of the customer | 3 |
| 3 | BD user | Keeps or types another price | A different price needs a reason on the line | 4 |
| 4 | System | Saves the line | Stores the list price on the line and the override reason | done |

With no price in the book the line is priced per quotation.

### 2.4 Process: link text to the product master
**Trigger:** an inquiry, an inquiry line, a quotation line or a legacy catalogue row is saved with free text. **Actors:** the system. **Result:** `product_id` filled when exactly one product matches.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | System | On save compares the text with the old code or the model number | One hit links it; several hits leave it unlinked | 2 |
| 2 | System | Else compares the text with the product name (and the model number when given) | One product links it; otherwise unlinked | done |

Matching ignores case and outer spaces and is never fuzzy. A text that matches nothing stays as typed. A person who wants it linked picks the product from the list on the form.

## 3. Notifications raised
| Event | Who | Channel |
|---|---|---|
| none | Products raises no notification of its own | n/a |

## Open points
- verify: where unmatched texts are listed now that the Product Mapping screen is not in the code.
- verify: whether a Knowledge Hub link to a product is changed when a product is deleted.
- verify: the exact on-screen label of the Products filter menu (Type and Status filters seen in `page.tsx`).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [CRM workflows](../crm/workflows.md)
