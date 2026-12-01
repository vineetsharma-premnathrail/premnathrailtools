---
doc_id: ERP-IO-CRM-001
title: CRM: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# CRM: inputs and outputs

Field names are as shown in the application. Column-level detail of the stored data is in [Database dictionary: crm](../../12-reference/database/crm.md).

## 1. Inputs

### 1.1 Forms
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Add / Edit Customer Organization | Organization Scope | Domestic or International | Yes | Chosen first; decides which tax fields apply | Domestic forces Country India |
| | Name | text | Yes | Unique among live organizations | Duplicate shows the existing organization |
| | Customer Organization Type | list | Yes | Domestic: PSU, Government Department, Railway, Private Company, Joint Venture, Other. International: Government Department, Railway, Private Company, Joint Venture, Public Enterprise, Other | Railway zone and division show only for railway-side types |
| | GST number, PAN, GST state code | text | Domestic only | GST format checked; GST unique across all rows including the recycle bin | |
| | Tax / VAT ID, Company Registration Number | text | International only | One Tax / VAT ID per country | |
| | Country, State, City, Pin code, Address | text / list | Country needed for International | India has a State / UT list | |
| | Official phone, Official email, extra phones and emails, Website | text | No | Email and phone format; duplicates inside the entry refused; Official Email unique | Extra values use the icon button in the field row |
| | Credit limit, Credit days, Discount % | number | No | Credit limit 0 or more; Credit days 0 or more; Discount 0 to 100 | Used by Finance |
| Add Contact | Name, Designation, Department, Mobile, Email, extra mobiles and emails, address | text / list | Name | Duplicate mobile or email in the organization refused | Designation and Department are fixed lists with Other |
| New Inquiry | Customer Organization, Contact | picklist | Yes, Yes | Contact must belong to the organization | "+ Add New Contact" inside the field |
| | Lead Source | list | Yes | Website, WhatsApp, Referral, Phone Call, Email, Visiting, LinkedIn, Exhibition/Event, Other | |
| | Inquiry Date | date | No (today) | Not in the future | |
| | Product, Product category, Specification (Customer Requirement), Quantity, more products | text | Product and Specification before sending to R&D | Specification locked after the send | Exact product text is matched to the Product master when it can be |
| | Status, Priority | list | Status default Lead | Priority is Standard or Urgent; role visibility may limit values | |
| | Expected Value, Budget, Probability, Expected order date | number / date | No | Probability 0 to 100; money hidden without Prices & margins | |
| | Required delivery date, Delivery location, Requirement, Project details, Inspection, Warranty | text / date | No | | |
| | Next follow-up date, assignee, priority, remarks | date / text | No | A date creates a follow-up record | |
| | Lost reason, competitor, remarks | list / text | When closing as not ordered | See [Workflows](workflows.md) 2.2 | |
| | BD owner | auto | n/a | Set to the creator; cannot be changed | Sales engineer can be picked within the role's assign-to rule |
| New Tender | Customer Organization, Contact | picklist | Organization | Contact optional | |
| | Tender Number, Tender Name, Publish Date, Tender Closing Date & Time | text / date-time | From status Tender Published on | See [Workflows](workflows.md) 2.2 | Duplicate number in the same zone and division refused |
| | Authority, Portal (GeM, IREPS, CPP Portal, eProcure, Direct, Other), Type (Open, Limited, Single, Global), Category, Value, Currency (INR, USD, EUR) | list / number | No | | |
| | Dates tab: publish, documents downloaded, pre-bid meeting, query submission, submission, opening, financial opening, expected award | date | No | | Participation decision, awarded to, LOI number, contract value, loss reason also stored |
| Create Quote | Quotation type | Domestic or Export | Yes | Export has no GST | |
| | Pricing | Item-wise or Lump sum | Yes | Lump sum needs Total Price; no discount | |
| | Lines: Product, Application (optional), description, model, quantity, unit price, GST % | pick / number | At least one line with a name | Product must be Active or In development; typed one-time items allowed; reason when price differs from Pricing | Totals are always computed by the server |
| | Discount (percent or amount) | number | No | A percent discount cannot exceed 100 | Drives approval level |
| | Quote Date, Valid Until | date | Quote Date to submit | Valid Until not before Quote Date and not in the past | Default validity from Settings |
| | Payment terms, quote conditions (Standard T&C, Ex-works, FOR Destination, FOB, CIF, Other/Custom), terms, notes | list / rich text | No | | Payment terms come from the catalogue |
| | Technical Offer | pick | No | Must be released; BD uploads count at once | |
| Add Follow Up | Type (Call, Email, Meet at Client/Site Office, Meet at Own Office), Subject, Date, Next follow-up, Assigned to, Status (Open, Closed, Hold), Related to (Inquiry, Tender, Customer Organization), contacts, Observation, Action plan, MOM items, photos | mixed | Type and date | Rich text cleaned; photos must be images | MOM items: observation, action plan, responsibility, target date |
| Send Technical Requirement to R&D | Response Due Date, Remarks, client documents | date / text / pick | Due date | Today or later; Product and Specification filled | A re-send also needs a Reason |
| Change requirement (inquiry) | Mode (revision or correction), new Customer Requirement text(s), Reason, note, due date, remarks, documents | mixed | New text | Text must differ; reason "Other" needs at least 10 characters | |
| Reply to R&D | Answer, Channel (Portal, Phone, Email, Meeting), R&D's new due date, files | text / list / date | Yes | Answer at least 10 characters; due date today or later | |
| Export Meeting MOM | Subject, Meeting date, PEW team members, client contacts, follow-ups | mixed | Subject and date | Contacts must belong to the customer | |
| Knowledge Hub folder | Name, description, Confidential, Pricing, linked product | text / switch | Name | Unique under the same parent | |
| Knowledge Hub upload | File, title, description, tags, expiry date, links | file / text | File | Up to 30 tags and 50 links; Pricing folder needs an expiry date | |
| CRM Settings | Quotation limits, BD Head, default validity, notification rules, product categories, payment terms, document categories | number / user / list | n/a | Limits 0 or more; percents 0 to 100; validity 1 to 365 days | See [Overview](overview.md) section 8 |

### 1.2 Imports (CSV)
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| CRM bulk import (Import button on the Customer Organizations and Inquiries & Tenders lists) | Download from the dialog: `crm_bulk_import_template.csv` | Organization: `org_name`, `org_type`, `parent_org`, `railway_zone`, `division_workshop`, `address`, `country`, `state`, `city`, `pin_code`, `gst_number`, `official_phone`, `official_email`, `website`. Contact: `contact_name`, `contact_designation`, `contact_mobile`, `contact_email`, `contact_department`. Inquiry: `inquiry_ref`, `lead_source`, `product`, `product_category`, `product_spec`, `quantity`, `required_delivery_date`, `delivery_location`, `requirement_desc`, `priority`, `budget`, `expected_value`, `expected_order_date`, `bd_owner`, `sales_engineer`, `inquiry_division`. Follow-up: `followup_activity_type`, `followup_subject`, `followup_activity_date`, `followup_next_followup`, `followup_assigned_to`, `followup_status`, `followup_remarks`, `followup_action_plan`. Scope: `scope`, `tax_vat_id`, `company_registration_no` | Organization: by name (case-insensitive, whole database); first row with details updates it. Contact: by mobile inside the organization (else by name). Inquiry: by `inquiry_ref` inside the organization; a later row with the same ref adds a product line (if `product` filled) or a follow-up (if `followup_*` filled); a blank ref always makes a new inquiry | UTF-8 CSV with a header row; dates `YYYY-MM-DD`, `DD-MM-YYYY` or `DD/MM/YYYY`; one failed row never stops the rest; at most 300 failed rows are listed | `crm:organizations:import`; refused when the role limits Organization Scope, Inquiry Status or Priority |

New inquiries from the import get status Lead, lead source "Bulk Import" when blank, and the next free `INQ-<date>-<n>` number. The file sends no emails.

### 1.3 Uploads
| Upload | Allowed content | Size limit | Stored in | Who can view |
|---|---|---|---|---|
| Inquiry or tender Documents | Any business file, category from Settings; HTML and script types are refused for in-browser viewing | Up to 100 GB (direct upload to SharePoint); preview through the portal up to 25 MB | SharePoint | Users who can open the record and hold the Documents feature |
| Follow-up photos | Images only | Not fixed in code (verify) | SharePoint | Users who can open the follow-up |
| BD Technical Offer | Word (.docx) or PDF | verify | SharePoint | Users with the Technical Offers feature |
| Knowledge Hub files | Catalogues, videos, price lists, presentations and similar | Direct upload; preview up to 25 MB | SharePoint folder "Sales Library" | Users with Knowledge Hub View; Confidential folders only with the Confidential folders grant |

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
| Document | Built from | Numbering | Who can generate / edit |
|---|---|---|---|
| Quotation (managed Word document, "Save & Edit in Word"; Download PDF secondary) | The quotation, its lines, terms and Technical Offer | `QT-<...>-NN`, `-rN` per revision | Creator or owner; editable only while Draft or Awaiting approval |
| Meeting MOM (managed Word document; PDF export secondary) | Selected follow-ups, attendees, subject, date | Revision per follow-up edit | Users with Print on Follow-ups |
| Technical Offer (R&D's offers are R&D's; BD uploads its own) | R&D Requirements or BD upload | Offer number | R&D or BD uploader |
| Tender and quotation PDFs (legacy) | Reports in `crm/reports` | n/a | Users with Print |

There is no Technical Offer Request document and no TOR number since 2026-10-30.

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Organizations Excel (`/crm/exports/organizations`) | Organization and contact columns (verify exact list) | Ticked rows, or search, with created From-To (IST days, both ends included) | `crm:organizations:export` |
| Inquiries and Tenders Excel (`/crm/exports/inquiries-tenders`) | One workbook, an Inquiries sheet and a Tenders sheet | Same as above | `crm:inquiries_tenders:export` |
| CRM > Reports > Leads dashboard | KPIs: Leads received, Customers, Still open, Won, Lost, Leads quoted %; charts: by month, by source, received/won/lost, by stage, by product category, by railway zone, top 10 customers | Owner, customer, zone, source, category, stage, priority, period | `crm:reports:view` |
| Explorer: Lead list, Quotation list | Any column | Date field, filters | `crm:reports:view`; money needs Prices & margins; own rows unless the management grant |
| Dashboard | Recently viewed organizations, inquiries, tenders; recent follow-ups | n/a | `crm:dashboard:view` |

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Quotation submitted for approval | Approvers of the current stage | Bell, Teams, email with Approve and Reject links | Quotation number, customer, net value, discount |
| Quotation approved, returned, rejected, expiring, expired | Creator, viewers | Bell (expiring also Teams) | Number, reason or date |
| Send Technical Requirement to R&D | R&D | Email (R&D mailbox setting `RND_EMAIL`) and R&D > Requirements | R&D ID, due date, remarks, customer requirement, link, signed links to chosen documents |
| R&D answers or asks | BD person, BD owner | Bell, Teams for returned | See [Workflows](workflows.md) section 3 |
| Follow-up reminders | Follow-up owner | Bell, Teams | Subject, date, days overdue |
| Tender closing | Creator and BD owner | Bell, Teams | Tender, closing time |
| Knowledge Hub share | Colleague | Bell | File name |
| Record created or deleted | CRM team | Bell | Record id and actor |

## 3. Data flow
```mermaid
flowchart LR
  F[Forms and CSV import] --> P[CRM routes: scope, validation, numbering]
  P --> D[(crm_ tables)]
  P --> S[SharePoint files]
  P --> R[R&D requirement]
  D --> W[Word documents: quotation, MOM]
  D --> X[Excel exports and Reports]
  D --> N[Bell, Teams, email]
  D --> J[Project Management source link]
```
Figure 1: CRM data flow. Inputs enter through forms and the CSV import, pass validation and data-scope checks, are stored in the `crm_` tables and SharePoint, and leave as documents, exports, notifications, the R&D requirement and the project source link.

## Open points
- verify: exact column list of the two Excel exports (`routes/exports.py` after line 80).
- verify: size limit of follow-up photos and of BD Technical Offer uploads.
- verify: "Tender and quotation PDFs (legacy)": `reports/quotation_pdf.py`, `technical_offer_pdf.py` are still served (`/pdf` and `/technical-offer-file` routes), but the Word route is the document of record.
- verify: field list of the Tender Dates tab on screen against `TenderForm.tsx`.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API reference: crm](../../12-reference/api/crm.md) · [Database dictionary: crm](../../12-reference/database/crm.md) · [Notification events](../../12-reference/notification-events.md)
