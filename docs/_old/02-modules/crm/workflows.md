---
doc_id: ERP-WF-CRM-001
title: CRM: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# CRM: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  A[Customer Organization] --> B[Inquiry or Tender]
  B --> C[Send requirement to R&D]
  C --> D[Technical Offer]
  B --> E[Quotation]
  D --> E
  E --> F[Approval]
  F --> G[Sent to customer]
  G --> H{Customer decision}
  H -->|Accepted| I[Order received]
  H -->|Lost| J[Closed - Not Ordered]
  I --> K[Project in Project Management]
```
Figure 1: CRM from customer to the hand-off to Project Management. Text equivalent: sections 2.1 to 2.9.

| Process | Section |
|---|---|
| Customer Organization and contacts | 2.1 |
| Inquiry and Tender life, stage back, reopen | 2.2 |
| Quotation, revision and approval | 2.3 |
| Follow-ups, reminders and MOM | 2.4 |
| Requirement to R&D | 2.5 |
| Documents and share links | 2.6 |
| Knowledge Hub | 2.7 |
| Import and export | 2.8 |
| Order hand-off, sales order categories (historic) | 2.9 |

## 2. Processes

### 2.1 Process: Customer Organization and contacts
**Trigger:** BD meets a new customer. **Actors:** any CRM user with Create on Customer Organizations. **Result:** a customer with a code `ORG-<year>-<NNNN>` and contacts.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | BD user | Types a name in the search-by-name lookup | Shows up to 10 existing organizations with a similar name | 2 (if none fits) |
| 2 | BD user | Opens Add Customer Organization, picks Organization Scope (Domestic or International), type, address, GST number (Domestic) or Tax / VAT ID and registration number (International) | Validates GST, email and phone format; for International needs a Country | 3 |
| 3 | BD user | Saves | Refuses a duplicate name, GST number, Official Email or Tax / VAT ID; issues the `ORG-` code; raises the "Organization created" rule | 4 |
| 4 | Any CRM user | On the organization, opens Contacts and clicks + Add Contact | Refuses a duplicate mobile or email inside the organization | done |

**States:** an organization is live or in the recycle bin (soft delete). Only its creator or an admin may delete it; deleting is refused while it still has inquiries or tenders, or while a historic sales order names it as customer.

**Approvals:** none.

**Exceptions and controls:**
| Situation | Message the user sees |
|---|---|
| GST number held by a live organization | "A customer organization with this GST number already exists: '<name>' - use that customer organization, or correct the GST number." |
| GST number held by a recycle-bin organization | "GST number <number> belongs to '<name>', which is in the recycle bin. Restore that customer organization instead of creating a new one (or correct the GST number)." |
| Same name | "A customer organization with this name already exists" |
| Delete with open records | "<name> can't be deleted: it still has inquiries / tenders (<ids>). Delete them one by one first ..." |
| No Create on Contacts | "You can't add contacts - you need 'Create' on CRM > Customer Organizations > Contacts ..." |

### 2.2 Process: Inquiry and Tender life
**Trigger:** a customer request or a published tender. **Actors:** BD owner, sales engineer, anyone with the Move pipeline stage action. **Result:** a record that ends as ordered, not ordered or cancelled.

```mermaid
flowchart LR
  L[Lead] --> RR[Requirement Received] --> RD[R&D / Technical Review] --> QI[Qualified Inquiry] --> QS[Quotation Sent] --> OR[Order Received]
  OR --> CO[Closed - Ordered]
  QS --> CN[Closed - Not Ordered]
  CN -. reopen .-> L
  CO -. reopen .-> QS
```
Figure 2: Inquiry status path. Any status may be chosen again, including going back or reopening a closed inquiry. Text equivalent in the table below.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | BD user | Creates an inquiry (organization, contact, Lead Source, product, specification) | Issues `INQ-<date>-<n>`; BD owner = creator; timeline "Inquiry created"; notifies "New inquiry received" and the Organization rule | 2 |
| 2 | BD owner | Edits status or details | Stage follows the status; every changed field goes into one "Info Update" timeline entry | 3 |
| 3 | BD owner | Moves status or stage forward | Timeline "Stage updated"; bell to the CRM team | 4 |
| 4 | BD owner | Moves status or stage back | Needs a stage reason; timeline "Stage moved back"; if R&D still holds the requirement and has not started, it is taken back (timeline "Taken back from R&D") | 3 |
| 5 | BD owner | Closes as Closed - Not Ordered | Needs a lost reason (Price too high, Technical / specification not met, Delivery period too long, Budget dropped / requirement cancelled, Lost to a competitor, No response from the customer, Other); competitor name or remarks when the reason needs them; closed date set | 6 |
| 6 | BD owner | Reopens by choosing an open status | Closed date cleared; the inquiry works again | 3 |
| 7 | Owner | Deletes | Refused while a project, R&D request or task, R&D project or historic sales order points to it; otherwise soft delete with its follow-ups and documents | done |

**Tender path.** A tender has a status (Waiting for Future Tender, Tender Published, Tender Participation, Tender Submitted, LOA / Order Received, Closed - Ordered, Closed - Not Ordered, Tender Cancelled) and a 12-step stage (Tender Published, Documents Downloaded, Participate Decision, Design Started, Costing Completed, Technical Offer Prepared, Commercial Offer Prepared, Management Approval, Bid Submitted, Technical Qualified, Financial Opened, Awarded / Lost). Stages are logged through the stage action (`POST /crm/tenders/{id}/stages`); a stage move back needs a reason. From Tender Published onward the tender needs Tender Number, Tender Name, Publish Date and Tender Closing Date & Time.

**States and who may change them:** status and stage need Edit on Inquiries & Tenders inside the user's Edit scope; changing the stage also needs the Move pipeline stage action. Role-wise visibility may hide some statuses or priorities for a role.

**Approvals:** none on the record itself (quotations have their own).

**Exceptions and controls:**
| Situation | Message |
|---|---|
| Stage back without reason | "Moving this inquiry back from '<old>' to '<new>' needs a reason - enter why the stage is being reversed." |
| Lost without reason | "Closing this inquiry as not ordered needs a lost reason - pick why it was lost (...)" |
| Move back after R&D started | "This inquiry can't move back: R&D has already started on <R&D ID> (<n> R&D tasks ...). Let R&D finish and respond, or ask the R&D head to close the request without a response - then move the inquiry back." |
| Change BD owner | "The BD owner of inquiry <id> is the person who created it (<name>) and can't be changed." |
| Delete linked record | "This inquiry can't be deleted: it is linked to <project / R&D / order>. Remove or unlink those first ..." |
| Tender missing published details | "A tender with status '<status>' needs <fields>. Fill these in, or keep the status at 'Waiting for Future Tender' until the tender is published." |
| Duplicate tender number | "A tender with this number already exists for this zone/division" |

**Notifications:** see section 3.

### 2.3 Process: Quotation, revision and approval
**Trigger:** the customer needs a price. **Actors:** quotation creator, BD Head, Director, Partner, quotation owner. **Result:** an Accepted, Lost or Expired quotation.

```mermaid
flowchart LR
  D[Draft] -->|Submit for approval| S[Awaiting approval]
  S -->|all stages approve| A[Approved]
  S -->|return / reject / withdraw| D
  D -->|within limit or switched off| A
  A -->|Mark as sent to customer| T[Sent to customer]
  T -->|Customer accepted| AC[Accepted]
  A -->|Customer rejected / lost| L[Lost]
  T -->|Customer rejected / lost| L
  A -->|Valid Until passed| E[Expired]
  T -->|Valid Until passed| E
  A -->|revise| D
  T -->|revise| D
```
Figure 3: Quotation status path. Text equivalent in the table.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Creator | On the Quotations sub-tab clicks + Create Quote; picks lines from the Product master (optionally an Application line), prices, discount, validity, payment terms, an optional Technical Offer | Issues `QT-...-NN`; each new line records the list price and asks for a reason if the typed price differs | 2 |
| 2 | Creator | Clicks Submit for approval (button reads Finalise quotation when no approval is needed) | Checks lines, value above zero, Quote Date, Valid Until; computes the level; refuses when a needed level has nobody to approve | 3 |
| 3 | BD Head, then Director, then Partner as needed | Approve, Return (reason), or Reject (reason) | On the last approval status Approved and event "Quotation approved"; Return or Reject sends it back to Draft with the reason | 4 |
| 4 | Creator or owner | Mark as sent to customer | Needs Approved and a Valid Until on or after the send date (default validity added if blank); status Sent to customer | 5 |
| 5 | Creator or owner | Customer accepted (optional remarks) or Customer rejected / lost (reason) | One Accepted per record; outcome is final | done |
| 6 | System | Daily job | Reminder three days before Valid Until; Expired after it | done |
| 7 | Creator | Create revision from this quotation, or edits a Draft | A content change adds `-rN`, returns the quotation to Draft and withdraws a pending approval; approval is needed again | 2 |

**Word and PDF.** The quotation is a managed Word document of record (Word is primary; Download PDF is secondary) while it is Draft or Awaiting approval; after that it is final.

**Approvals:** document type `crm.quotation`; stages BD Head, Director, Partner; limits in CRM > Settings. Workflows start OFF; when the workflow is off every quotation is approved on submit.

**Exceptions and controls:**
| Situation | Message |
|---|---|
| Not submittable | "Can't submit quotation <no>: it has no line item - add at least one item; its value is Rs 0 - enter the unit prices (or the lump-sum price); Quote Date is empty; Valid Until (...) is already past - edit the quotation and set a later date." |
| No approver for the level | "Can't submit quotation <no> for <BD Head / Director / Partner> approval: No <role> ..." with the setting and grant to fix |
| Edit after approval | "Quotation <no> is finalised (<status>) and can't be edited by anyone. To offer different prices or terms, use 'Create revision from this quotation' ..." |
| Wrong status | "Quotation <no> is <status> - it can only be <action> when it is <allowed statuses>. Reload the inquiry." |
| Second acceptance | "Quotation <other> of this inquiry is already accepted - one accepted offer per inquiry. Mark <other> as lost first ..." |
| Undo an outcome | "Quotation <no> is <status> and a quotation status can't be undone. If the customer came back, create a revision from this quotation (it starts as a new draft)." |
| Inactive product | "Line <n>: <product> is <status> and can't be quoted. Pick an active or in-development product, or ask Products to reactivate it." |
| Price differs from list | "Quotation line '<item>': the list price on <date> is Rs <x> but Rs <y> was entered - enter a reason for the manual price on the line, or use the price-list price." |
| Revising with a historic order | "Quotation <no> can't be revised: historic sales order <no> was raised from it - make a new quotation instead." |
| Technical Offer not released | "Technical Offer <no> isn't released yet (...). Ask R&D to release it (R&D > Requirements), then pick it again." |

### 2.4 Process: Follow-ups, reminders and MOM
**Trigger:** a call, meeting or promised call-back. **Actors:** any user who can see the record. **Result:** a logged follow-up and an optional Word MOM.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | On an inquiry, tender or organization clicks + Add Follow Up; sets type, date, next follow-up date, assignee, status (Open, Closed, Hold), observations and action plan; may attach photos | Saves; rich text is cleaned; photos go to SharePoint | 2 |
| 2 | System | Daily job `activity_followup_reminders` | Tells the owner one day before, on the day and after an Open follow-up is due; tells the CRM role "Follow-up overdue" the day after | 3 |
| 3 | User | Clicks Export Meeting MOM; picks a subject, meeting date, PEW team members, client contacts and the follow-ups | Builds a managed Word document ("Save & Edit in Word"); PDF is a secondary export | done |
| 4 | User | Opens one follow-up and uses the one-click MOM | Same managed Word document, one revision per follow-up edit (`mom_revision`) | done |

**Exceptions:** "'<file>' is not an image - only photos can be attached to an activity." / "SharePoint site is not configured" (503; ask an administrator to set the SharePoint site) / "A picked client contact doesn't belong to this tender's customer organization (or was deleted) - reopen the MoM dialog and pick the contacts again."

### 2.5 Process: Requirement to R&D (hand-off)
**Trigger:** the customer requirement needs a technical answer. **Actors:** BD user with Send Technical Requirement (TOR) to R&D, R&D head and engineer. **Result:** an R&D ID, R&D's response and, optionally, a released Technical Offer.

```mermaid
flowchart LR
  B[BD fills Product and Specification] --> S[Send Technical Requirement to R&D]
  S --> R[R&D head gets email and R&D > Requirements]
  R -->|accept| A[Accepted]
  R -->|return| X[Returned to BD to fix]
  R -->|ask details| Q[BD replies on same request]
  Q --> R
  A --> T[Technical Offer released]
  T --> Quo[Quotation quotes the offer]
  S -->|BD moves status back, R&D not started| W[Taken back]
```
Figure 4: Requirement round trip. Text equivalent in the table.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | BD user | Fills Product and Specification (Customer Requirement); clicks Send Technical Requirement to R&D; sets Response Due Date, remarks, picks client documents to share | Checks the fields, the due date and that an active R&D head exists; opens the R&D ID (revision R0), emails R&D with an Open link; shares chosen documents by signed link; sets the sent date | 2 |
| 2 | R&D | Accepts, returns, asks for details, responds or closes without a response (see [R&D](../rnd/overview.md)) | Notifies the BD person and the record's BD owner | 3 |
| 3 | BD user | If R&D asks for details: Reply to R&D (at least 10 characters, a channel of Portal, Phone, Email or Meeting, R&D's new due date) | Answer stays on the same request; R&D is notified; no re-send | 2 |
| 4 | BD user | If the customer changes the requirement: inquiry, Change requirement as a revision (reason Customer changed the requirement, BD corrected what was sent, or Other with a note) or as a correction while R&D has not accepted; tender, Edit then send again | New revision R1, R2 and so on; R&D is told | 2 |
| 5 | BD user | Moves status or stage back | Takes the request back (status withdrawn) only if R&D has no tasks, documents or offer | done |
| 6 | BD user | Quotation | Quotes a released R&D Technical Offer or BD's own uploaded Word or PDF offer | done |

**States of the R&D request:** open, responded, closed, withdrawn, returned (R&D side). There is no Technical Offer document and no TOR number since 2026-10-30; R&D receives the requirement in R&D > Requirements.

**Exceptions and controls:**
| Situation | Message |
|---|---|
| Product or Specification empty | "Fill Product and Specification on inquiry <id> (click Edit) before sending the Technical Requirement to R&D - otherwise R&D gets a document with no requirement details." |
| No due date | "Set the Response Due Date - the date R&D must reply by." |
| Due date in the past | "Response Due Date <date> is in the past - pick today or a later date." |
| No R&D head | "Nobody could receive this request: no active R&D head is set (Organization > Department, R&D department > Head) ..." |
| Requirement unchanged | "R&D already has this Customer Requirement (sent as <ID> on <date>). Send it again only after the customer's requirement changes ..." |
| Re-send without a reason | "Say why this requirement goes to R&D again - pick 'Customer changed the requirement', 'BD corrected what was sent' or 'Other' as the reason ..." |
| Email fails | "Failed to email the requirement to R&D - nothing was sent or opened. <error> Check the R&D email setting (RND_EMAIL) and try again." |
| Change requirement before any send | "Inquiry <id> has not been sent to R&D yet - use Edit to change the Customer Requirement, then Send Technical Requirement to R&D." |
| Edit locked text | "Sent to R&D - to change a Customer Requirement, cancel this edit and use Change requirement at the top of the inquiry. R&D then gets a new revision." |

### 2.6 Process: Documents and share links
**Trigger:** a file belongs to an inquiry or tender. **Actors:** users with the Documents feature. **Result:** a file in SharePoint, visible in the Client or Internal folder.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Documents sub-tab, uploads a file with a category (Settings > document categories) | Files up to 100 GB go straight from the browser to SharePoint; the portal records the file after the upload | 2 |
| 2 | User | Opens a file | Preview through the portal up to 25 MB; larger files open through a short-lived direct link | 3 |
| 3 | BD user | Sends a Technical Requirement with chosen client documents | Each chosen file gets a signed link (valid 168 hours, one file only) so an outside recipient with no portal account can open it | done |

**Exceptions:** an expired or edited link is refused; "SharePoint site is not configured" (503). See [ADR 0004](../../11-decisions/0004-signed-document-share-links.md).

### 2.7 Process: Knowledge Hub
**Trigger:** the team keeps catalogues, videos, price lists and presentations. **Actors:** users with Knowledge Hub grants. **Result:** shared, versioned files in nested folders.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Clicks + New folder, names it, may mark it Confidential or Pricing and link a product | Folder names are unique under one parent | 2 |
| 2 | User | Clicks + Upload, adds title, tags (up to 30), expiry date, links to products, projects, customers (up to 50) | A Pricing folder needs an expiry date | 3 |
| 3 | User | Upload new version | Keeps older versions with a change note | 4 |
| 4 | User | Share | Bell "Knowledge Hub file shared with you" to colleagues who can open it | done |

**Exceptions:** "This file or folder was not found, or it is in a Confidential folder you can't open. Ask an admin for CRM > Knowledge Hub > Confidential folders if you need it." / "That name can't be used here - pick another name." / "Pricing documents need an expiry date so outdated prices are flagged ..."

### 2.8 Process: Import and export
**Actors:** users with Import or Export on Customer Organizations (Import) or Inquiries & Tenders (Export).

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Clicks Import on the organizations or inquiries list; downloads the template | CSV with the standard columns (see [Inputs and outputs](io.md)) | 2 |
| 2 | User | Uploads the filled CSV (UTF-8) | Each row is processed alone; reports created and updated counts and up to 300 failed rows with row number and reason | 3 |
| 3 | User | Clicks Export | Excel workbook for the ticked rows, or for the search with an optional created From-To date | done |

**Exceptions:** "Could not read the file as UTF-8 text - save it as CSV (UTF-8) from Excel and try again." / "The CSV file has no header row." / "The CSV file has no data rows." / "Your role limits <Organization Scope / Inquiry Status / Priority>, and the import file sets it row by row - add the customer organizations and inquiries from their forms, or ask an admin to widen it ..."

### 2.9 Process: Order hand-off and sales order categories (historic)
**Status:** sales orders can no longer be raised (retired 2026-10-30). This section records what exists today and what is historic.

| Item | Today |
|---|---|
| Create Sales Order from an inquiry or tender | Not possible. `/api/v1/sales/...` answers 410 Gone: "Sales Orders were removed on 2026-10-30. Projects are created in Project Management > All Projects > + Create Project." |
| Order categories New Project, Service, Rental (decision 2026-10-28) and the rental order form | Existed in the retired module (`sales_orders.order_category`, default New Project). Historic orders keep the field. Only New Project orders with a vehicle line ever got a project. |
| Closing the source as ordered | The retired confirm step moved the inquiry to "Closed - Ordered" (stage Order Received) and the tender to "Closed - Ordered" (stage Awarded / Lost). `crm/services/won.py` (`mark_won`) stays but has no caller anywhere in the backend (grep 2026-11-26); only docstrings mention it. Users now set the status themselves. |
| New work after an order | Project Management > All Projects > + Create Project; the form may name an inquiry or tender as its CRM source. A linked inquiry or tender cannot be deleted. |
| Historic orders | Read-only; Finance bills them; they block delete of their source, customer and quotation. |

## 3. Notifications raised
Names are from [Notification events](../../12-reference/notification-events.md), group `crm`. Channels are the defaults; roles change them in Role > Notifications.

| Event | Who | Channel |
|---|---|---|
| New inquiry received (`inquiry_received`) | Roles with View on Inquiries & Tenders; the creator also gets "Inquiry Created" | bell |
| New tender added (`tender_received`) | Roles with View on Inquiries & Tenders | bell |
| Organization, inquiry or tender created (rules) | People named in CRM > Settings notification rules | per rule |
| Inquiry stage updated / deleted | CRM team and the actor | bell |
| Quotation sent for approval (`quotation_submitted`) | Approvers | bell, Teams |
| Quotation approved, returned, rejected | Quotation creator and viewers | bell |
| Quotation validity ending soon (`quotation_expiring`) | Viewers | bell, Teams |
| Quotation expired (`quotation_expired`) | Viewers | bell |
| Tender submission date approaching (`tender_submission_due`, 7, 3, 1 days) and Tender closing soon | Tender creator and BD owner; role subscribers | bell, Teams |
| Follow-up due tomorrow, due today, overdue | Follow-up owner | bell, Teams |
| Follow-up overdue (`followup_overdue`) | CRM role with Follow-ups View | bell |
| Knowledge Hub file shared with you | The colleague | bell |
| R&D accepted, returned, responded, closed, needs more details | The BD person who sent it (accepted and returned also the BD owner) | bell (returned: bell, Teams, email) |
| Approval emails | Approvers get Approve and Reject links without login (confirm page, never a direct GET approve) | email |

## Open points
- verify: the bell recipients of "Inquiry Stage Updated" (`app_name="crm"` broadcast) against the role notification rules.
- verify: the Tender stage action button on the Tender detail page (the API and feature `stage` exist; the exact button label was not read).
- verify: R&D request status names (open, closed, withdrawn seen in code; "responded" and "returned" inferred from events).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [R&D overview](../rnd/overview.md) · [Projects overview](../projects/overview.md) · [Products workflows](../products/workflows.md)
