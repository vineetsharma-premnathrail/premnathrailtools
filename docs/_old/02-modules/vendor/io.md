---
doc_id: ERP-IO-VND-001
title: Vendor master: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Vendor master: inputs and outputs

## 1. Inputs

### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Add vendor / Edit | Company name | Text | Yes | up to 200 | |
| | Code | Text | No | unique; blank = next `V-NNNN`; cannot be blank on edit | |
| | Contact person, phone, email | Text | No | 150, 30, 150 | |
| | Address, city, state, PIN | Text | No | 500, 100, 100, 10 | |
| | GSTIN | Text | Regular type | Format and check digit; one GSTIN per vendor | PAN filled from it when blank |
| | PAN | Text | No | 15 | |
| | GST registration type | Choice | No | regular, composition, unregistered, overseas, sez | Default regular with a GSTIN, else unregistered |
| | Website, Terms & Conditions | Text | No | website 255 | Terms print on the RFQ email only |
| | Status | Choice | No | Active, Inactive, Blocked | Default Active |
| | MSME category, Udyam number, activity, valid from, payment days | | No | Checked by the MSME service | |
| | Referred By | Employee, external, direct | No | | |
| Finance only | Bank name, account number, IFSC, account holder | Text | No | Needs Finance `bank_details` | Not shown to roles without it |
| Finance only | Credit limit, payment days, early payment discount, expense and reconciliation accounts | | No | | Finance form |
| Vendor document | Document type, files | Choice, files | Yes | Catalog / price list, GST certificate, PAN card, MSME / Udyam certificate, Cancelled cheque, ISO / quality certificate, Other | "Choose at least one file to upload." |
| Catalog line | Item name | Text | Yes | | |
| | Part code, make, unit, dimensions, technical spec, remarks | Text | No | | |
| | Price, currency | Number, text | No | Price not negative; currency upper-case default INR | |
| | Lead time (days), MOQ | Number | No | Not negative | |
| | Valid from, Valid to | Date | No | To not before From | |
| | Item Master item | Pick | No (needed for price proposals) | Must exist | |

### 1.2 Imports (Excel, CSV)
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| Vendors | `vendor_import_template.csv` | Company Name *, Contact Person, Phone, Email, Address, City, State, PIN, GSTIN, Website, Terms & Conditions, Referred By | Existing company name (spelling-normalised) or GSTIN: reported as existing, not changed | Errors per row | `p2p:vendors:import` |
| Vendor catalog | `vendor_catalog_template.csv` | Item Name *, Part Code, Make, Unit, Price, Currency, Dimensions, Technical Specification, Lead Time (days), Remarks | Same item name and part code on that vendor: updated in place | Errors per row; result shows added, updated, skipped | `p2p:vendors:import` and Catalog import |
"Referred By" in the vendor import: blank = not recorded; Direct, None or No referral = no referrer; an active employee's email = that employee; anything else = external referrer. No emails are sent on import.

### 1.3 Uploads
Vendor documents: any file type chosen by the user, stored in SharePoint under the Procurement media folder for that vendor; viewers need Vendors view and Documents view; delete needs Documents delete and own upload (admin any). If SharePoint is not set up the screen says file storage is not configured and to ask IT (no values shown).

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
The vendor master generates no managed business document. The RFQ email and the PO Word document use vendor fields (see [p2p io](../p2p/io.md)).

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Vendors Excel (`vendors.xlsx`) | Code, Company, Contact Person, Phone, Email, Address, City, State, PIN, GSTIN, PAN, GST Registration, Website, Status, Catalog Items, Documents, Terms & Conditions, Added On, Added By, Referred By | Ticked ids, or search and From to To on creation date | `p2p:vendors:export` |
| Vendor catalog Excel (`<code>_catalog.xlsx`) | Item Name, Part Code, Make, Unit, Price, Currency, Dimensions, Technical Specification, Lead Time (days), Remarks, Active | One vendor | Export, Catalog export, prices switch |
| Find duplicates | Groups with reason | | Anyone who may read the vendor master |
| Item Rates and price history | See [p2p overview](../p2p/overview.md) | | `vendors:info_records` |

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Vendor added | Roles that follow the `vendor_create` rule | Per role notification settings | Vendor, code, GSTIN, city, contact, added by |

## 3. Data flow
```mermaid
flowchart LR
  F[Add form or import] --> V[(vendors)]
  V --> D[Documents in SharePoint]
  V --> C[Catalog and item rates]
  V --> P[RFQ, quote, PO]
  P --> R[GRN, invoice, payment]
```
Figure 1: How the vendor record is created and used.

## Open points
- verify: maximum import file size and row limit (set by the shared import helper in `erp/importing.py`; not read).
- verify: Finance form field labels.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [Procurement inputs and outputs](../p2p/io.md)
