---
doc_id: ERP-WF-VND-001
title: Vendor master: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Vendor master: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  A[Add or import vendor] --> B[Documents and catalog]
  B --> C[Used in RFQ, quote, PO]
  C --> D[GRN, invoice, payment]
  A --> E[Find duplicates]
  C --> F{Problem vendor?}
  F -->|yes| G[Set Inactive or Blocked]
  F -->|never used| H[Delete]
```
Figure 1: Vendor life cycle. Text equivalent: section 2.

## 2. Processes

### 2.1 Add a vendor
**Trigger:** a new supplier. **Actors:** Procurement or Finance user with Create. **Result:** vendor with code `V-NNNN`.
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Procurement > Vendors > + Add Vendor (or Finance > Masters) | The Add vendor form opens | 2 |
| 2 | User | Enter Company name, contact, address, GSTIN, PAN, registration type, terms, MSME, Referred By | Fields are cleaned; GSTIN checked | 3 |
| 3 | User | Click Add vendor | Code assigned; saved; audit line; "New Vendor Added" notification | 4 |
| 4 | User | Open the vendor page and upload documents, add catalog lines | Documents go to SharePoint | End |
**Exceptions (real messages):** "Vendor company name is required."; GSTIN format error from the checker; "A regular GST-registered vendor needs its GSTIN. If the vendor isn't registered, set the registration type to 'unregistered'."; "GSTIN X is already on vendor <name> (<code>) - ..."; "Vendor code '<code>' is already used - leave it blank for the next free code."; MSME errors (422) from the MSME check.

### 2.2 Import vendors
**Actors:** user with Import. Steps: Vendors > Import > download the template > fill > upload. Each row: empty Company Name is reported as an error; a name or GSTIN already present is listed under existing and left unchanged; other rows are added with the next code and status Active. The result shows created, existing and errors per row.

### 2.3 Catalog and item rates
| Step | Actor | Action | System response |
|---|---|---|---|
| 1 | User | Vendor page > catalog > Add, or Import the template | Line saved (item name required) |
| 2 | User | Link the line to its Item Master item (Item Rates > link) | Rate becomes usable as a price proposal |
| 3 | System | On PO release or an approved amendment | Rate and last PO details are updated, and the line is created when the vendor had none for the item |
**Messages:** "Item name is required."; "Price can't be negative."; "'Valid to' is before 'Valid from' - fix the validity dates."; "That Item Master item doesn't exist - pick the item again."; "The catalog export carries the vendor's prices, and your role doesn't show prices on Vendors ...".

### 2.4 Find duplicates
Vendors > Find duplicates lists groups: same GSTIN, same name once noise words (M/s, Pvt, Ltd, Limited, LLP, Co, Company ...) are removed, similar name, and same PAN with different GSTIN (allowed, for a look). Nothing is changed; the team sets the extra ones Inactive or Blocked.

### 2.5 Change status or delete
| Action | Rule |
|---|---|
| Set Inactive or Blocked | Edit the vendor; the vendor then stops appearing for new RFQs and refuses new POs |
| Delete | Only if unused anywhere; own record or admin; otherwise the message names the places |
| Delete a document | Needs Delete on Vendors and the Documents feature delete; only own uploads unless admin |

### 2.6 Vendor in the purchase flow
A quote can only be recorded for a vendor from the master. A PO upload checks that the vendor is Active and not blocked by Quality for the item. The GRN, return to vendor, invoice, debit note and payment all point to the same vendor row.

## 3. Notifications raised
| Event | Who | Channel |
|---|---|---|
| New vendor added (`vendor_create` rule) | Roles set in Organization > Roles > Notifications | As configured (bell by default for info) |

## Open points
- verify: the default channel of the `vendor_create` notification.
- verify: Finance form fields shown to a Finance-only user (bank details section).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Procurement workflows](../p2p/workflows.md)
