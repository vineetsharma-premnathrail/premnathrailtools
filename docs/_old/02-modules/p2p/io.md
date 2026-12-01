---
doc_id: ERP-IO-P2P-001
title: Procurement (P2P): inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Procurement (P2P): inputs and outputs

Field names below are the labels on the screens or, where the screen was not read, the request field names (marked as such). Vendor master forms, vendor import and the catalog import are in [vendor inputs and outputs](../vendor/io.md).

## 1. Inputs

### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| New requisition (Purpose & Charging) | Purpose | Choice (6) | Yes to submit | Must be one of Project, Service, New development, Department running cost, Asset / capital purchase, Store stock refill; limited by the role's Visibility options | Asked first; decides the rest |
| | Project | Text or pick | Project and Service | "Pick the machine project this requisition is for." | Typed, for example PEW-17A |
| | Project Head | User pick | Project and Service on the web form | Must be an active user | Used by the approval stage "Project head" |
| New requisition (Request Details) | Required Date | Date | No | | |
| | Priority | Choice | Yes | Standard or Urgent only | Role visibility may narrow it |
| | Notify | Up to 50 users | No | | Informed only, not approvers |
| New requisition (Item Details) | Item | Item Master pick, or typed Category + Item name + Technical details | Yes | Typed: category up to 100 characters; name plus details up to 255; item name 200 on the form | Typed line: Store links an item code on the GRN |
| | Make, Part Code | Text | No | up to 100 | Make comes from the Item Master for a picked item |
| | UOM | Text | Yes (typed line) | up to 20, upper-case | Picked item: from the Item Master |
| | Qty | Number | Yes | More than 0 | |
| | Ship To | Plant or address | No | | |
| | Files | Attachments | No | supporting, specification, po_document | Saved to SharePoint |
| | Project / Inhouse | Choice | Yes | Set by the purpose's line project mode | Overhead purposes are all Inhouse |
| Remarks | Remarks | Text | No | | |
| Buttons | Save as Draft, Save & Submit, Cancel | | | | The edit form says Save & Submit sends it for approval again |
| Approve / reject / return | Comment or reason | Text | Comment on approve, reason on reject | | |
| Issue from stock (request fields) | warehouse, quantity, comment | | Yes | Quantity at most the line; comment mandatory | Field names from the API; verify screen labels |
| RFQ (create) | requisition, lines, buyer | | Lines optional (default all ready lines) | | Request fields `p2p_request_id`, `pr_item_ids`, `buyer_id` |
| RFQ (details) | Vendors, quote-by date, note, late delivery clause, payment terms, delivery lead time, single quotation reason, comments | | Late delivery clause always; others per route | Quote-by date today or later; minimum vendors per settings | |
| Vendor quote | Vendor, quote ref, valid until, freight, packing, delivery time, payment terms, remarks, per line price | | Vendor from the master | Freight and packing not negative | Request fields from `LineQuotationCreate` |
| Award | line, quote line, quantity, reason | | Reason when not L1 | 5+ characters; 0 withdraws | |
| Upload PO | Tally PO number | Text | Yes | up to 100 characters, unique | |
| | Tally PO PDF | File | Yes | PDF only; size limit shown in the message | Stored in SharePoint |
| | Vendor | Quote, tier file or vendor master | Yes | One way only; master only when the RFQ has no quotes; vendor Active | |
| | Ship to store | Store | Yes | Active store | |
| | Expected delivery, delivery terms | Date, text | No | | |
| | Cost centre | Pick | Department running cost | Active cost centre | |
| | Lines | per line quantity, unit price, GST % | Price and GST yes | Price above 0; GST 0 to 100 (0 allowed) | One row per line |
| PO draft details | Plant, ship-to, per-line delivery dates | | No | | Returned or draft PO |
| Discard draft PO | Reason | Text | Yes | At least 5 characters | |
| Amendment | Line changes, new lines (Add line), delivery date, delivery terms, reason | | Reason | Floors in workflows 2.6 | PO value shown including GST |
| GRN | PO, Store, received date, remarks, gate entry number and time, vendor invoice number and date, delivery challan number and date, e-way bill number, vehicle number, transporter, LR number, per line received quantity, bin, batches, serials, invoice quantity | | PO, per line received quantity | Received above 0 and at most outstanding; vendor invoice number unique per vendor; invoice date with number | Messages in the screens, for example "Enter the vendor invoice date too" |
| Inspection | per line Passed, Failed or Partial with accepted and rejected | | Yes | accepted + rejected = received | Needs `store:grn` Approve |
| Reverse GRN | Reason | Text | Yes | | |
| Return to vendor | GRN, return date, reason, remarks, vehicle number, per line quantity and source (accepted or rejected) | | Reason | Reasons: Rejected in inspection, Damaged in transit / on receipt, Wrong item supplied, Excess quantity supplied, Other | |
| Service entry | PO line, quantity, service date, period from and to, description | | PO line, quantity | PO released; cancel needs a reason | |
| Delivery costs | type, amount before GST, basis (By line value or By quantity) | | Yes | | Also a landed-cost voucher billed later |
| Short-close line | quantity (blank = all not on a PO), reason | | Reason | | |
| Move to another buyer | buyer, reason | | Yes | | Purchase head |
| Close requisition | reason | Text | Only when partly received | | |
| Cancel requisition | reason | Text | Only for an approved PO | | |
| Item rate | vendor, item, price, validity, MOQ | | | Price not negative | Item Rates tab |
| Settings | Standard terms & conditions, Days vendors get to quote, Minimum vendors per RFQ, Remind vendors a day before the quote-by date, Purpose rules | | | Days 1 to 60; minimum 1 to 10 | Defaults in [overview](overview.md) section 8 |

### 1.2 Imports (Excel, CSV)
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| Requisitions (`POST /p2p/requests/import`) | CSV template (`GET .../import/template`) | PR Ref *, Category Code *, Project Type *, Project *, Required By, Requirement Type, Priority, Remarks, Item Code *, Make, Quantity *, Project / Inhouse *, Ship To (the template header list also has columns not shown here: verify) | Rows with the same PR Ref become one requisition, created through the same path as the form (so approval applies) | Errors reported per row | `p2p` access and Create on Purchase Requisitions |
| Vendors and vendor catalog | See [vendor io](../vendor/io.md) | | | | `p2p:vendors:import` |
The import still asks for Item Code and Category Code, the older form; whether it matches the current typed-line form: verify.

### 1.3 Uploads
| Upload | Allowed content | Where stored | Who can view |
|---|---|---|---|
| Requisition and line files | supporting, specification, po_document | SharePoint, per requisition | People in the requisition's scope, approvers, notified people |
| RFQ files and vendor quote files | Vendor quotes (L1 to L4 tier) and quote PDFs | SharePoint | RFQ buyer; purchase head and buyers (see all lines) |
| Tally PO | PDF only | SharePoint; kept per audit step | Holders of `purchase_orders:po_document` view |
| GRN files | Vendor tax invoice, delivery challan (photo or PDF) | SharePoint | Store and Procurement viewers |
| Vendor documents | Catalog, GST certificate, PAN card, MSME / Udyam, cancelled cheque, ISO, other | SharePoint folder `Procurement-media` | See [vendor io](../vendor/io.md) |
If SharePoint is not set up the screens say "File storage (SharePoint) isn't configured on the server - ask the administrator to set SHAREPOINT_SITE_ID." (value names only, no secrets).

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Purchase Order Word document (managed document of record `p2p_purchase_order`, "Save & Edit in Word", versioned, rebuilt as "Amendment N") | The PO: boxed header like the company's official PO, goods grid with GST, totals, amount in words, PAN, numbered terms and declaration, authorised signatory | `PO-YYYY-NNNN` plus the Tally number | Holders of `purchase_orders:po_document` (view) and Edit on the PO tab (modify). verify: when the document is first generated |
| Tally PO PDF | The buyer's upload | Tally number | Buyer; viewers of the PO document |
| Quotation comparison | RFQ comparison | | `rfq:comparison` with export |
| RFQ email to vendors | RFQ lines, quote-by date, note, vendor terms | RFQ number | Buyer |
| Gate Inward Register (Excel, owner's ISO format F/STR/02) | GRNs | | `store:grn` print |
The Tally PO PDF and the vendor quote files are uploaded files, not generated documents.

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Requisitions Excel | One row per item line | Ticked ids, or From to To on the request date | Requisition view |
| PO open items (+ export) | PO, vendor, item, ordered, delivered, open, open value, overdue days | Overdue only, include fully delivered lines | `purchase_orders` view, export |
| PO tracking | PO, date, stage, vendor, requisition, charged to, buyer, delivery, delivered percent, value, last activity | Stage, delivery, vendor, buyer, sort | `purchase_orders` view |
| PO history | Per PO line: GRNs, returns, service entries, invoices | | `purchase_orders:history` |
| Quotation comparison export | Lines by vendors | | `rfq` export |
| M.I.S summary and Excel | Procurement summary | | `mis` view, export |
| Vendors and vendor catalog Excel | See [vendor io](../vendor/io.md) | | `vendors` export |
Prices are blanked in screens and exports for users without the relevant `prices` switch.

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Requisition or PO sent for approval | Approvers | Bell, Teams, email | Details and Approve or Reject |
| RFQ submitted or invites added | Invited vendors | Email | RFQ lines, quote-by date |
| Quote-by date tomorrow | Vendors without a quote | Email | RFQ again |
| Quote-by date passed | Buyer | Bell | Number of quotes in |
| PO overdue | PO buyer | Bell, email | Daily while overdue |
| Everything else | See [workflows](workflows.md) section 3 | Bell | |

## 3. Data flow
```mermaid
flowchart LR
  F[Requisition form or import or Service request] --> R[Requisition]
  R --> E[Approval engine]
  E --> S[Store stock check]
  S --> RQ[RFQ and quotes]
  RQ --> PO[Tally PO upload]
  PO --> E
  PO --> G[GRN to Store stock and Quality lot]
  G --> FIN[Finance invoice match and debit note]
  PO --> W[Word PO document]
```
Figure 1: Main data flow of Procurement.

## Open points
- verify: screen labels of the Issue from stock dialog, RFQ detail and Upload PO dialog (read from API fields, not from screens).
- verify: full column list of the requisition import template.
- verify: when the PO Word document is first created (on release or on first open).
- verify: whether the vendor quote email and RFQ email are Word or HTML (emails are not documents of record).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [Vendor inputs and outputs](../vendor/io.md)
- [API reference: p2p](../../12-reference/api/p2p.md)
