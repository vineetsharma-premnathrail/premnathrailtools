---
doc_id: ERP-MOD-CRM-002
title: CRM - Customer organizations and customer master
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: BD and sales users, CRM administrators, Finance users, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/organizations.py, backend/app/modules/crm/routes/exports.py, backend/app/modules/crm/schemas/organization.py, backend/app/modules/crm/models/organization.py, backend/app/modules/crm/services/customer_master.py, backend/app/modules/crm/services/org_code.py, backend/app/modules/crm/services/org_scope.py, backend/app/modules/crm/services/user_ref.py, backend/app/modules/crm/services/cascade.py, backend/app/modules/crm/access.py, backend/app/modules/crm/settings.py, backend/app/core/features/crm.py, backend/app/core/data_scope.py, backend/app/core/permissions.py, backend/app/core/notify_rules.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/services/credit.py, frontend/src/app/dashboard/crm/organizations/, frontend/src/components/crm/OrganizationForm.tsx, frontend/src/components/crm/OrganizationDetailPanel.tsx, frontend/src/components/crm/RecordLink.tsx, frontend/src/components/crm/constants.ts, frontend/src/components/crm/changeRights.ts
---

# CRM - Customer organizations and customer master

This document covers the customer organization: the record of a customer, railway unit or partner that every inquiry, tender, quotation and sales order points to. It also covers the contact persons of an organization, the tax data kept on it, the fields that Finance owns on the same row, the rules that prevent duplicates, and the access rules that decide who may see, change and delete it. Importing organizations from a file is described in [bulk-import.md](bulk-import.md). The lists that CRM forms pick from (payment terms, document categories) are in [crm-masters.md](crm-masters.md). Inquiries and tenders, which hang off an organization, are described in [inquiries.md](inquiries.md) and [tenders.md](tenders.md). The role editor settings that decide access are summarised in [crm-settings-and-access.md](crm-settings-and-access.md).

Generated references: [CRM API](../../03-reference/api/crm.md), [CRM tables](../../03-reference/database/crm.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

The customer organization is the first step of the business flow (Customer, then BD). It is the shared customer master of the whole ERP: Inquiries, Tenders and Sales orders reference it by id, and Finance posts sales invoices and receipts to it as the customer (`backend/app/modules/crm/models/organization.py:15`, `backend/app/modules/sales/models/order.py:116`, `backend/app/modules/accounts/service.py:983`).

The table is `crm_organizations`. A row is soft deleted through `is_deleted` and `deleted_at` (`backend/app/modules/crm/models/organization.py:15`, `backend/app/db/mixins.py:11`). Contact persons are in `crm_org_contacts` and are removed with a hard delete (`backend/app/modules/crm/models/organization.py:67`, `backend/app/modules/crm/routes/organizations.py:612`). Extra addresses are modelled in `crm_org_addresses` but have no screen or route (section 9).

## 2. Screens

All screens are in the CRM module, under the tab "Customer Organizations" (`frontend/src/components/crm/CrmNav.tsx:17`).

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Customer Organizations list | `/dashboard/crm/organizations` | Count chips, search, filter menu, column sort, pin to top, Add, Export, Import, duplicate-names review | `frontend/src/app/dashboard/crm/organizations/page.tsx:61`, `frontend/src/app/dashboard/crm/organizations/page.tsx:244` |
| Customer organization page (inside the list route) | `/dashboard/crm/organizations?id=<ref>` | The same detail panel as the detail route, opened over the list | `frontend/src/app/dashboard/crm/organizations/page.tsx:441`, `frontend/src/app/dashboard/crm/organizations/page.tsx:454` |
| Customer organization page | `/dashboard/crm/organizations/[id]` | Tabs Overview, Contacts, Inquiries, Tenders, Audit Trail; Back, Edit, Delete | `frontend/src/app/dashboard/crm/organizations/[id]/page.tsx:10`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:29` |
| Add Customer Organization | `/dashboard/crm/organizations/new` | One form for the organization and its contact persons. Submit label "Save Customer Organization" | `frontend/src/app/dashboard/crm/organizations/new/page.tsx:17`, `frontend/src/app/dashboard/crm/organizations/new/page.tsx:21` |
| Edit Customer Organization | `/dashboard/crm/organizations/[id]/edit` | The same form filled with the saved record. Submit label "Save Changes" | `frontend/src/app/dashboard/crm/organizations/[id]/edit/page.tsx:46`, `frontend/src/app/dashboard/crm/organizations/[id]/edit/page.tsx:51` |
| Old company routes | `/dashboard/crm/companies/...` | An empty folder structure (`new`, `[id]` and `[id]/edit`) with no page file | see Code observations |

The pages check only the CRM app in the browser: the list, the detail page, `/organizations/new` and `/organizations/[id]/edit` all use `useRequireApp('crm')` and none tests the tab tick (`frontend/src/app/dashboard/crm/organizations/new/page.tsx:11`, `frontend/src/app/dashboard/crm/organizations/[id]/edit/page.tsx:15`, `frontend/src/app/dashboard/crm/organizations/[id]/page.tsx:11`). Anyone with the CRM app can therefore open the new and edit forms; the server then enforces Create (POST) and Edit plus the Edit scope (PATCH), and the save fails with the server's reason. The Edit button on the detail page is what hides the edit route from users who may not change the record.

The `<id>` and `[id]` in the page routes is a signed record reference, not the raw database id. The list builds it with `recordHref` and the detail page resolves it with `useRecordId`. An edited link shows an "invalid link" page with the text "Back to customer organizations" (`frontend/src/app/dashboard/crm/organizations/page.tsx:154`, `frontend/src/app/dashboard/crm/organizations/page.tsx:451`, `frontend/src/app/dashboard/crm/organizations/[id]/page.tsx:17`). The signing is in `backend/app/core/record_ref.py`.

### 2.1 List

- Count chips "Organizations", "Domestic" and "International". A chip click sets or clears the Scope filter. The chips count the rows left after the search and the other column filters, but not the Scope filter (`frontend/src/app/dashboard/crm/organizations/page.tsx:235`, `frontend/src/app/dashboard/crm/organizations/page.tsx:249`, `frontend/src/app/dashboard/crm/organizations/page.tsx:250`, `frontend/src/app/dashboard/crm/organizations/page.tsx:251`).
- The search box has the placeholder "Search name, type, zone, city, state...". It reloads the list from the server 300 ms after typing stops (`frontend/src/app/dashboard/crm/organizations/page.tsx:266`, `frontend/src/app/dashboard/crm/organizations/page.tsx:144`).
- The list asks for up to 10,000 rows in one call (`frontend/src/app/dashboard/crm/organizations/page.tsx:119`). All sorting and filtering after that happens in the browser.
- The filter menu has the fields Scope, Type, Railway Zone, City, State and Created By. The same Scope, Type, Railway Zone, City and Created By filters also sit in the column headers; State has a filter only in the menu. The "Clear" button resets the search and all filters (`frontend/src/app/dashboard/crm/organizations/page.tsx:269`, `frontend/src/app/dashboard/crm/organizations/page.tsx:281`, `frontend/src/app/dashboard/crm/organizations/page.tsx:149`).
- Columns: Name (with the organization code under it, sortable A-Z / Z-A), Scope, Type, Railway Zone, City, Created Date (sortable, default newest first) and Created By (a link to the user when the user may open the user pages). A role can hide every column except Name (`frontend/src/app/dashboard/crm/organizations/page.tsx:194`, `frontend/src/app/dashboard/crm/organizations/page.tsx:159`, `frontend/src/app/dashboard/crm/organizations/page.tsx:160`, `frontend/src/app/dashboard/crm/organizations/page.tsx:66`, `backend/app/core/features/crm.py:142`).
- Pin: each row has a pin button that keeps the organization at the top of the list. The pins are stored in the browser local storage under the key `crm_pinned_org_ids` and are therefore per browser, not per user (`frontend/src/app/dashboard/crm/organizations/page.tsx:32`, `frontend/src/app/dashboard/crm/organizations/page.tsx:100`).
- Button "Add Customer Organization" shows with Create on the tab. "Export" shows with Export. "Import" shows with Import (`frontend/src/app/dashboard/crm/organizations/page.tsx:255`, `frontend/src/app/dashboard/crm/organizations/page.tsx:283`, `frontend/src/app/dashboard/crm/organizations/page.tsx:284`). Export is described in section 4.9; Import in [bulk-import.md](bulk-import.md).
- Duplicate review: a person with Edit on the tab sees a warning button "N duplicate customer organization name(s) found — review" when the server reports groups. It opens the sheet "Duplicate Customer Organizations" that lists each group with id, code, city, state, GST and the counts of inquiries and tenders. Nothing is merged or deleted by this sheet (`frontend/src/app/dashboard/crm/organizations/page.tsx:77`, `frontend/src/app/dashboard/crm/organizations/page.tsx:294`, `frontend/src/app/dashboard/crm/organizations/page.tsx:306`, `frontend/src/app/dashboard/crm/organizations/page.tsx:307`).
- Empty list text: "No customer organizations found." Load failure dialog title: "Failed to Load Customer Organizations" (`frontend/src/app/dashboard/crm/organizations/page.tsx:401`, `frontend/src/app/dashboard/crm/organizations/page.tsx:337`).

- Export dialog: the button opens a dialog with the list of the organizations currently shown (name, code, type, city) for row selection and a "Created date" range, and downloads `organizations` through `GET /crm/exports/organizations` with the current search text (`frontend/src/app/dashboard/crm/organizations/page.tsx:287`, `frontend/src/app/dashboard/crm/organizations/page.tsx:288`, `frontend/src/app/dashboard/crm/organizations/page.tsx:290`, `frontend/src/app/dashboard/crm/organizations/page.tsx:291`).

### 2.2 Customer organization page

The header shows the type, the code and the name, with the buttons "← Back", "Edit" and "Delete" (`frontend/src/components/crm/OrganizationDetailPanel.tsx:112`). The Overview card opens with a strip showing the name, "Code: <code>" and "Added <date> by <name>" (`frontend/src/components/crm/OrganizationDetailPanel.tsx:178`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:183`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:184`).

| Tab | Content | Shown when | Source |
|---|---|---|---|
| Overview | One card: Customer Organization Details (Scope, Type, Railway zone and Division / Workshop for railway-side types), Address (Address, City / State, PIN code or "ZIP / Postal code", Country), Contact & Registration (Official phone and email with the additional values, Website, and for Domestic GSTIN, PAN, "GST state code (place of supply)", for International "Tax / VAT ID" and "Company registration number") | always | `frontend/src/components/crm/OrganizationDetailPanel.tsx:171` |
| Contacts | Contact person cards with designation and department pills, phones, emails, and the inquiry and tender ids the contact is used on. "+ Add Contact" and per-contact "Edit" | feature `crm:organizations.contacts:view` | `frontend/src/components/crm/OrganizationDetailPanel.tsx:90`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:220` |
| Inquiries | The inquiries of this organization with ID, Product, Contact Person, Status, Priority, Follow-up. "+ Add Inquiry" opens the new inquiry page for this organization | feature `crm:organizations.linked_records:view` and View on `crm:inquiries_tenders` | `frontend/src/components/crm/OrganizationDetailPanel.tsx:92`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:509` |
| Tenders | The tenders of this organization with ID, Tender No., Name, Status, Submission. "+ Add Tender" | same as Inquiries | `frontend/src/components/crm/OrganizationDetailPanel.tsx:92`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:567` |
| Audit Trail | Entries with the person, the time and the summary text. Empty text: "No audit history yet." | feature `crm:organizations.audit_trail:view` | `frontend/src/components/crm/OrganizationDetailPanel.tsx:93`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:629` |

Tab counts: Inquiries and Tenders show the counts returned by the detail endpoint; Contacts shows the number of contacts (`frontend/src/components/crm/OrganizationDetailPanel.tsx:128`). The inquiry and tender counts are limited to what the user's data scope allows (`backend/app/modules/crm/routes/organizations.py:351`, `backend/app/modules/crm/routes/organizations.py:352`).

Edit button: shown when the organization is inside the user's CRM Edit scope and the user has Edit on the tab. The page takes the Edit-scope answer from the field `can_change` of the detail response (`frontend/src/components/crm/OrganizationDetailPanel.tsx:82`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:83`, `frontend/src/components/crm/changeRights.ts:28`, `backend/app/modules/crm/routes/organizations.py:357`).

Delete button: shown when `canDelete('crm','organizations', created_by_id)` is true, that is Delete on the tab and, unless admin, the person created the record (`frontend/src/components/crm/OrganizationDetailPanel.tsx:94`). The confirmation dialog is titled "Delete this customer organization?" and says "Its inquiries and tenders will also be deleted. This action cannot be undone." The server does not do that; see Code observations (`frontend/src/components/crm/OrganizationDetailPanel.tsx:161`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:162`).

The failure dialog for any action is titled "Customer Organization Action Failed" (`frontend/src/components/crm/OrganizationDetailPanel.tsx:166`).

### 2.3 Organization form

One page, two columns. The left column has three sections; the right column has the contact persons (`frontend/src/components/crm/OrganizationForm.tsx:596`).

| Section | Fields | Source |
|---|---|---|
| Customer Organization Details | Organization Scope (two choices, Domestic or International, required, chosen first), Customer Organization Type (required), Customer Organization Name (required), Railway Zone and Division / Workshop (Domestic and railway-side types only), GSTIN and PAN (Domestic), Tax / VAT ID and Company Registration Number (International) | `frontend/src/components/crm/OrganizationForm.tsx:598` |
| Address | Address, Country, State / UT (a list for India) or State / Province (text), City, PIN Code (6 characters) or ZIP / Postal Code (20 characters) | `frontend/src/components/crm/OrganizationForm.tsx:695` |
| Contact & Registration | Official Phone, Official Email, Website, with an add-another button for extra phones and emails | `frontend/src/components/crm/OrganizationForm.tsx:740` |
| Contact Persons | Cards with Name (required), Designation, Department, Phone, Email, extra phones and emails; "Add Contact" | `frontend/src/components/crm/OrganizationForm.tsx:812` |

Behaviour:

- Until a scope is chosen, every field below it is disabled and the hint reads "Choose Domestic or International first. The fields below unlock once you do." (`frontend/src/components/crm/OrganizationForm.tsx:170`, `frontend/src/components/crm/OrganizationForm.tsx:607`).
- Switching the scope when the other scope's tax fields hold values opens a confirmation: "Switching to International clears GSTIN and PAN. Continue?" or "Switching to Domestic clears Tax / VAT ID and Company Registration Number. Continue?" with the button "Switch and clear" (`frontend/src/components/crm/OrganizationForm.tsx:326`, `frontend/src/components/crm/OrganizationForm.tsx:586`, `frontend/src/components/crm/OrganizationForm.tsx:589`).
- Domestic fixes the country to India and disables the field. International offers every country except India. A country that is not on the list is entered under "Other" (`frontend/src/components/crm/OrganizationForm.tsx:700`, `frontend/src/components/crm/OrganizationForm.tsx:705`).
- Changing the country clears the state and changes the dialling code prefilled in the phone boxes. A number the user typed is not touched (`frontend/src/components/crm/OrganizationForm.tsx:282`, `frontend/src/components/crm/OrganizationForm.tsx:294`).
- A complete valid GSTIN fills the PAN with characters 3 to 12. The GST state code is not asked on the form; the server derives it (`frontend/src/components/crm/OrganizationForm.tsx:334`, `frontend/src/components/crm/OrganizationForm.tsx:482`).
- Railway Zone and Division / Workshop show only when the scope is Domestic and the type is "Railway", "Govt Department" or "Government Department" (`frontend/src/components/crm/OrganizationForm.tsx:66`, `frontend/src/components/crm/constants.ts:60`).
- Duplicate phone numbers and emails are highlighted across the organization's own values and all contact values together, and block the save with "Remove the duplicate phone numbers / email addresses highlighted in the form before saving." (`frontend/src/components/crm/OrganizationForm.tsx:251`, `frontend/src/components/crm/OrganizationForm.tsx:464`).
- A new organization's typed data is kept as a draft in the browser under the key `crm-organization-new` and offered back after a refresh (`frontend/src/components/crm/OrganizationForm.tsx:235`).
- Saving runs the organization call first, then deletes the contacts the user removed, then updates or creates each contact one by one. A contact that cannot be removed (still used on a record) is put back and listed with its reason; the organization and the other contacts stay saved (`frontend/src/components/crm/OrganizationForm.tsx:497`, `frontend/src/components/crm/OrganizationForm.tsx:534`). The error text then starts with "Customer Organization "<name>" and the other contact changes were saved, but this contact was kept:" (`frontend/src/components/crm/OrganizationForm.tsx:540`).
- Contact rows with an empty name are skipped on save (`frontend/src/components/crm/OrganizationForm.tsx:514`).
- Success dialog: title "Customer Organization Saved", message "Customer Organization "<name>" saved successfully." (`frontend/src/components/crm/OrganizationForm.tsx:548`).

Form-side validation messages (all listed together in a banner, nothing is sent until all pass) (`frontend/src/components/crm/OrganizationForm.tsx:404`):

| Condition | Message | Source |
|---|---|---|
| No scope | "Choose Domestic or International. This decides which tax details are asked." | `frontend/src/components/crm/OrganizationForm.tsx:404` |
| No type | "Customer Organization Type is required. Pick one from the list." | `frontend/src/components/crm/OrganizationForm.tsx:405` |
| Type "Other" without text | "Please specify the customer organization type." | `frontend/src/components/crm/OrganizationForm.tsx:406` |
| No name | "Customer Organization name is required." | `frontend/src/components/crm/OrganizationForm.tsx:407` |
| GSTIN malformed | "GSTIN must be 15 characters in the standard format, e.g. 07AABCU9603R1ZW." | `frontend/src/components/crm/OrganizationForm.tsx:411` |
| PAN malformed | "PAN must be 10 characters like AABCU9603R (5 letters, 4 digits, 1 letter)." | `frontend/src/components/crm/OrganizationForm.tsx:412` |
| PAN differs from GSTIN | "PAN must match characters 3 to 12 of the GSTIN (<chars>). Correct it or clear it to fill from the GSTIN." | `frontend/src/components/crm/OrganizationForm.tsx:414` |
| Tax / VAT ID malformed | "Tax / VAT ID must be 2 to 50 characters: letters, digits, spaces, - . /" | `frontend/src/components/crm/OrganizationForm.tsx:418` |
| Registration number malformed | "Company Registration Number must be 2 to 50 characters: letters, digits, spaces, - . /" | `frontend/src/components/crm/OrganizationForm.tsx:419` |
| International without country | "Choose the country of this international organization." | `frontend/src/components/crm/OrganizationForm.tsx:420` |
| International with India | "An international organization is outside India — pick its country, or switch Organization Scope to Domestic for an Indian organization." | `frontend/src/components/crm/OrganizationForm.tsx:421` |
| Invalid phone, website or email (only checked when the section is visible to the role) | "Please enter a valid phone number before saving.", "Please enter a valid website address before saving.", "Please enter a valid official email before saving.", "Please enter a valid additional phone number before saving.", "Please enter a valid additional email before saving." | `frontend/src/components/crm/OrganizationForm.tsx:433`, `frontend/src/components/crm/OrganizationForm.tsx:437`, `frontend/src/components/crm/OrganizationForm.tsx:441`, `frontend/src/components/crm/OrganizationForm.tsx:445`, `frontend/src/components/crm/OrganizationForm.tsx:449` |
| Invalid contact email or phone | "Please enter a valid email for each contact before saving." and "Please enter a valid phone number for each contact before saving." | `frontend/src/components/crm/OrganizationForm.tsx:453`, `frontend/src/components/crm/OrganizationForm.tsx:461` |

The contact phone check is "7-15 digits, with the country code" as shown under the phone box (`frontend/src/components/crm/OrganizationForm.tsx:127`).

Option lists used by the form (fixed in code):

| List | Values | Source |
|---|---|---|
| Types, Domestic | PSU, Government Department, Railway, Private Company, Joint Venture, Other. The dropdown shows PSU as "Public Sector Undertaking (PSU)" but stores "PSU" | `frontend/src/components/crm/constants.ts:45`, `frontend/src/components/crm/constants.ts:54` |
| Types, International | Government Department, Railway, Private Company, Joint Venture, Public Enterprise, Other | `frontend/src/components/crm/constants.ts:46` |
| Railway zones | Northern Railway, Southern Railway, Eastern Railway, Western Railway, Central Railway, South Eastern Railway, North Eastern Railway, Northeast Frontier Railway, South Central Railway, East Central Railway, East Coast Railway, West Central Railway, North Central Railway, North Western Railway, South Western Railway, Metro Railway Kolkata, Not Applicable, Other | `frontend/src/components/crm/constants.ts:3` |
| Contact designations | The constant `CONTACT_DESIGNATIONS`, ending with Other (for example Plant Head, Purchase Manager, Design Head, Service Manager) | `frontend/src/components/crm/constants.ts:11` |
| Contact departments | The constant `CONTACT_DEPARTMENTS`, ending with Other (for example Sales, Purchase / Procurement, Service & Commissioning) | `frontend/src/components/crm/constants.ts:23` |

"Other" opens a free-text box for the type, the zone, the country, the designation and the department. The server accepts any text in these columns; it does not check the type against the lists (`backend/app/modules/crm/schemas/organization.py:164`).

## 3. Data model

### 3.1 Organization (`crm_organizations`)

| Field | Type and rule | Source |
|---|---|---|
| `id` | integer key | `backend/app/modules/crm/models/organization.py:21` |
| `org_code` | text 30, unique, indexed, may be empty on old rows | `backend/app/modules/crm/models/organization.py:22` |
| `name` | text 255, required, indexed, not unique | `backend/app/modules/crm/models/organization.py:23` |
| `org_type` | text 50 | `backend/app/modules/crm/models/organization.py:24` |
| `parent_org` | text 255, free text, no screen asks for it | `backend/app/modules/crm/models/organization.py:25` |
| `railway_zone`, `division_workshop` | text 100 and 150 | `backend/app/modules/crm/models/organization.py:26` |
| `address`, `country`, `state`, `city`, `pin_code` | address text; country default "India" | `backend/app/modules/crm/models/organization.py:28` |
| `gst_number` | text 30, unique across all rows including deleted ones | `backend/app/modules/crm/models/organization.py:33` |
| `pan` (10), `gst_state_code` (2) | derived from the GSTIN or entered | `backend/app/modules/crm/models/organization.py:37` |
| `org_scope` | `domestic` or `international`, required, default `domestic`, database check constraint | `backend/app/modules/crm/models/organization.py:17`, `backend/app/modules/crm/models/organization.py:40` |
| `tax_vat_id`, `company_registration_no` | text 50, International only | `backend/app/modules/crm/models/organization.py:41` |
| `official_phone`, `official_email`, `additional_phones`, `additional_emails`, `website` | contact data; the additional values are JSON lists | `backend/app/modules/crm/models/organization.py:43` |
| `created_by_id` | the creator, indexed; drives "own" scope and the delete rule | `backend/app/modules/crm/models/organization.py:48` |
| `credit_limit`, `credit_days`, `discount_percentage`, `gl_reconciliation_account_id` | customer master data for Finance (section 5) | `backend/app/modules/crm/models/organization.py:52` |

### 3.2 Contact person (`crm_org_contacts`)

`name` (required), `designation`, `mobile`, `email`, `additional_mobiles`, `additional_emails`, `department`, `address_id` (a link to `crm_org_addresses`, empty means head office), `created_by_id`, `created_at`. A contact has no soft-delete flag (`backend/app/modules/crm/models/organization.py:67`).

### 3.3 Address (`crm_org_addresses`)

Type `ship_to`, `consignee`, `bill_to` or `payer`; name, address, city, state, state code, PIN, GSTIN, phone, `is_default`, `is_active` (`backend/app/modules/crm/models/organization.py:88`, `backend/app/modules/crm/models/organization.py:91`). No route creates or reads these rows (section 9).

## 4. Backend behaviour

All routes are under `/api/v1/crm/organizations` (`backend/app/modules/crm/routes/organizations.py:32`, `backend/app/main.py:791`). The full route list with schemas is in the generated [CRM API reference](../../03-reference/api/crm.md); the table below states the permission each one checks.

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/crm/organizations` | app access `crm` or `accounts` (no tab permission) | List, with `search`, `railway_zone`, `org_scope`, `skip`, `limit` (default 200), `picker` | `backend/app/modules/crm/routes/organizations.py:102`, `backend/app/modules/crm/routes/organizations.py:117` |
| GET `/crm/organizations/duplicates` | `crm:organizations:edit` | Groups of live organizations with the same name | `backend/app/modules/crm/routes/organizations.py:161`, `backend/app/modules/crm/routes/organizations.py:165` |
| GET `/crm/organizations/search-name?q=` | app access `crm` | Up to 10 names that contain the text, for the duplicate hint on forms | `backend/app/modules/crm/routes/organizations.py:206`, `backend/app/modules/crm/routes/organizations.py:215` |
| POST `/crm/organizations` | `crm:organizations:create` | Create | `backend/app/modules/crm/routes/organizations.py:267`, `backend/app/modules/crm/routes/organizations.py:272` |
| GET `/crm/organizations/{org_id}` | View on `crm:organizations` or on `crm:inquiries_tenders` | Header fields of one organization (lookup used by inquiry and tender screens) | `backend/app/modules/crm/routes/organizations.py:323`, `backend/app/modules/crm/access.py:46` |
| GET `/crm/organizations/{org_id}/detail` | View on `crm:organizations` | Header, contacts, counts, `can_change` | `backend/app/modules/crm/routes/organizations.py:339`, `backend/app/modules/crm/routes/organizations.py:343` |
| PATCH `/crm/organizations/{org_id}` | `crm:organizations:edit` and the Edit scope | Update | `backend/app/modules/crm/routes/organizations.py:361`, `backend/app/modules/crm/routes/organizations.py:366` |
| DELETE `/crm/organizations/{org_id}` | View on the tab, then Delete on the tab and creator-or-admin | Soft delete | `backend/app/modules/crm/routes/organizations.py:439`, `backend/app/modules/crm/routes/organizations.py:443`, `backend/app/modules/crm/routes/organizations.py:452` |
| GET `/crm/organizations/{org_id}/audit` | feature `crm:organizations.audit_trail:view` | Audit entries | `backend/app/modules/crm/routes/organizations.py:497`, `backend/app/modules/crm/routes/organizations.py:501` |
| GET `/crm/organizations/contacts/all` | View on the Organizations or Inquiries & Tenders tab | Every contact of every organization, for list screens that resolve contact ids | `backend/app/modules/crm/routes/organizations.py:524`, `backend/app/modules/crm/routes/organizations.py:527` |
| GET `/crm/organizations/{org_id}/contacts` | same | Contacts of one organization, newest first | `backend/app/modules/crm/routes/organizations.py:534` |
| POST `/crm/organizations/{org_id}/contacts` | app access `crm`, then the rule in 4.5 | Add a contact | `backend/app/modules/crm/routes/organizations.py:543` |
| PATCH `/crm/organizations/{org_id}/contacts/{contact_id}` | feature `crm:organizations.contacts:edit` | Edit a contact | `backend/app/modules/crm/routes/organizations.py:573`, `backend/app/modules/crm/routes/organizations.py:579` |
| DELETE `/crm/organizations/{org_id}/contacts/{contact_id}` | feature `crm:organizations.contacts:delete` | Delete a contact | `backend/app/modules/crm/routes/organizations.py:596`, `backend/app/modules/crm/routes/organizations.py:601` |
| GET `/crm/exports/organizations` | app access `crm` and `crm:organizations:export` | Excel export | `backend/app/modules/crm/routes/exports.py:71`, `backend/app/modules/crm/routes/exports.py:78`, `backend/app/modules/crm/routes/exports.py:79` |

### 4.1 List and search

The list returns rows newest first by id. With `picker=true` it returns every row in one answer, ignoring the data scope and the page size; without it, the data scope and `skip` / `limit` apply (`backend/app/modules/crm/routes/organizations.py:120`, `backend/app/modules/crm/routes/organizations.py:146`, `backend/app/modules/crm/routes/organizations.py:147`). The picker is used by the inquiry and tender forms and by many Finance screens (`frontend/src/components/crm/InquiryForm.tsx:254`, `frontend/src/components/crm/TenderForm.tsx:195`, `frontend/src/app/dashboard/finance/sales/page.tsx:169`).

The `org_scope` filter accepts `domestic` or `international` (case-insensitive) and otherwise answers 422 "Organization Scope filter '<value>' isn't valid. Use 'domestic' or 'international'." (`backend/app/modules/crm/routes/organizations.py:124`, `backend/app/modules/crm/routes/organizations.py:127`).

The text search is a contains match, case-insensitive, with the LIKE characters escaped. It looks in name, type, parent organization, railway zone, division / workshop, address, country, state, city, PIN, website, Tax / VAT ID, company registration number, the created-at text, and the name or email of the creator (`backend/app/modules/crm/routes/organizations.py:129`). The list search does not look in the organization code or the GSTIN; the export search does (`backend/app/modules/crm/routes/exports.py:91`).

Each row carries `created_by_name`, resolved from the creator's name or, if empty, email (`backend/app/modules/crm/routes/organizations.py:148`).

### 4.2 Create

`POST /crm/organizations` runs these steps in order.

1. The user needs Create on the Organizations tab (`backend/app/modules/crm/routes/organizations.py:272`).
2. The payload schema checks the scope rules (section 4.4). Scope, name and type are mandatory.
3. A live organization with the same name, compared case-insensitively after trimming the new name, refuses the save with 409 "A customer organization with this name already exists" (`backend/app/modules/crm/routes/organizations.py:274`).
4. The role's visibility list must allow the chosen scope; otherwise the request is refused with the real reason (`backend/app/modules/crm/routes/organizations.py:280`, `backend/app/core/features/crm.py:139`).
5. Domestic with a GSTIN: the GSTIN must be free (section 4.6). International with a Tax / VAT ID: the ID must be free for that country (`backend/app/modules/crm/routes/organizations.py:281`, `backend/app/modules/crm/routes/organizations.py:283`).
6. A live organization with the same official email, compared case-insensitively, refuses the save with 409 "Official Email is already used by another customer organization" (`backend/app/modules/crm/routes/organizations.py:285`).
7. Finance-owned fields are checked (section 5.2).
8. The row is built from the payload with a new organization code (section 6) and the creator. For Domestic the PAN and the GST state code are derived and validated (section 4.3) (`backend/app/modules/crm/routes/organizations.py:293`, `backend/app/modules/crm/routes/organizations.py:294`).
9. The row is flushed. A database integrity error is turned into 409 "A customer organization with this name already exists", whatever constraint failed (`backend/app/modules/crm/routes/organizations.py:297`).
10. One audit entry `created` is written: "Customer Organization <name> created by <user> (Scope: <scope>; Tax / VAT ID: ...; Company Registration Number: ...)." (`backend/app/modules/crm/routes/organizations.py:302`, `backend/app/modules/crm/routes/organizations.py:258`).
11. Notifications (section 8) and commit (`backend/app/modules/crm/routes/organizations.py:303`).

### 4.3 Tax data and customer master rules

The rules are in `customer_master.py` and `org_scope.py` and are shared by the schemas, the routes and the Finance invoice screens.

- PAN: 10 characters, pattern 5 letters, 4 digits, 1 letter. A PAN that does not match gives 422 "PAN '<pan>' isn't valid. A PAN has 10 characters: 5 letters, 4 digits, 1 letter (e.g. AAACP1234C)." (`backend/app/modules/crm/services/customer_master.py:21`, `backend/app/modules/crm/services/customer_master.py:46`).
- When a GSTIN of 15 characters is present, its characters 3 to 12 are the PAN. A typed PAN that differs gives 422 "PAN <pan> doesn't match GSTIN <gstin> (its characters 3-12 are <chars>). Correct the PAN, or clear it and it will be taken from the GSTIN." A blank PAN is filled from the GSTIN when those characters form a valid PAN (`backend/app/modules/crm/services/customer_master.py:49`).
- The GST state code is the first two digits of the GSTIN when they are a known code, otherwise the code typed, otherwise the code looked up from the state name. A typed code that disagrees with the GSTIN gives 422 "GST state code <code> doesn't match GSTIN <gstin> (state <code> — <name>). The GSTIN decides the state; clear the state code or correct the GSTIN." (`backend/app/modules/crm/services/customer_master.py:56`, `backend/app/modules/crm/services/customer_master.py:62`, `backend/app/modules/accounts/services/gst.py:59`).
- A state code that is not on the GST list gives 422 "'<code>' isn't a valid GST state code. Use the 2-digit GST state code (e.g. 07 Delhi, 27 Maharashtra) — it is the first two digits of a GSTIN." A one-digit code is padded with a zero (`backend/app/modules/crm/services/customer_master.py:30`).
- The GSTIN format check on the schema gives "Enter a valid 15-character GSTIN (e.g. 27ABCDE1234F1Z5)." The GSTIN is upper-cased and trimmed (`backend/app/core/validators.py:19`).
- The derived state code is the default place of supply on the customer's sales orders and invoices (`backend/app/modules/crm/services/customer_master.py:7`).
- International: the Tax / VAT ID and the Company Registration Number are checked for format only: 2 to 50 characters, letters, digits, spaces, "-", "." or "/". The message is "<label> must be 2-50 characters using only letters, digits, spaces, '-', '.' or '/' (e.g. GB 123 4567 89). Remove any other symbols and check the length." No country-specific rule exists (`backend/app/modules/crm/services/org_scope.py:24`, `backend/app/modules/crm/services/org_scope.py:35`).

### 4.4 Scope rules (Domestic and International)

The user picks the scope; the country never decides it. Domestic must be in India; International must not be in India (`backend/app/modules/crm/services/org_scope.py:3`, `backend/app/modules/crm/services/org_scope.py:9`).

| Rule | Message | Source |
|---|---|---|
| Scope empty on create | "Organization Scope is required. Choose Domestic or International first." | `backend/app/modules/crm/schemas/organization.py:174` |
| Scope not `domestic` / `international` | "Organization Scope '<value>' isn't valid. Choose Domestic or International." | `backend/app/modules/crm/schemas/organization.py:110` |
| Scope emptied on update | 422 "Organization Scope can't be empty. Choose Domestic or International, or leave it unchanged." | `backend/app/modules/crm/routes/organizations.py:386` |
| International-only field on a Domestic record | "<label> (<key>) is only for International organizations. Switch Organization Scope to International, or clear <label>." where label is Tax / VAT ID or Company Registration Number | `backend/app/modules/crm/services/org_scope.py:49` |
| Domestic-only field on an International record | "<label> (<key>) is only for Domestic organizations. Switch Organization Scope to Domestic, or clear <label>." where label is GSTIN, PAN or GST State Code | `backend/app/modules/crm/services/org_scope.py:54` |
| Domestic with a country other than India | "A Domestic organization is in India. Choose International for a customer outside India, or set the country to India." | `backend/app/modules/crm/services/org_scope.py:62` |
| International with India | "An International organization is outside India, so its country can't be India. Pick its country, or switch Organization Scope to Domestic for an Indian organization." | `backend/app/modules/crm/services/org_scope.py:76` |
| International without a country on create or update | "Country is required for an International organization — pick its country in the Address section." | `backend/app/modules/crm/schemas/organization.py:187`, `backend/app/modules/crm/routes/organizations.py:404` |

A blank country on a Domestic create is set to "India" by the schema (`backend/app/modules/crm/schemas/organization.py:184`). Blank text in GSTIN, PAN, state code, Tax / VAT ID and registration number is turned into "no value" before the checks (`backend/app/modules/crm/schemas/organization.py:156`, `backend/app/modules/crm/services/org_scope.py:27`).

The type value goes through an alias map: "private" becomes "Private Company" and "govt department" becomes "Government Department", so an older mobile app or file still saves under the current names (`backend/app/modules/crm/schemas/organization.py:95`, `backend/app/modules/crm/schemas/organization.py:98`). Create refuses an empty type with "Customer Organization Type is required." (`backend/app/modules/crm/schemas/organization.py:168`).

### 4.5 Update

`PATCH /crm/organizations/{org_id}` needs Edit on the tab, then checks the data scope (section 7) and the Edit scope. Only the fields sent are changed (`backend/app/modules/crm/routes/organizations.py:366`, `backend/app/modules/crm/routes/organizations.py:371`, `backend/app/modules/crm/routes/organizations.py:372`, `backend/app/modules/crm/routes/organizations.py:383`).

- A new name that matches another live organization gives 409 "A customer organization named '<name>' already exists (<code or #id>) — pick a different name, or use that customer organization instead." (`backend/app/modules/crm/routes/organizations.py:374`).
- A CHANGE of scope must be allowed by the role's visibility list; a record keeps its old scope without a check (`backend/app/modules/crm/routes/organizations.py:389`).
- Fields that belong to the other scope are refused with the messages of section 4.4. On a scope change the other scope's tax fields are cleared on the row (`backend/app/modules/crm/services/org_scope.py:90`, `backend/app/modules/crm/routes/organizations.py:423`).
- On Domestic, a country other than India is refused; an emptied country becomes "India". On International, an emptied country is refused and India is refused (`backend/app/modules/crm/routes/organizations.py:394`, `backend/app/modules/crm/routes/organizations.py:402`).
- A changed GSTIN must be free; a changed or newly applicable Tax / VAT ID, or a changed country or scope with an existing ID, is checked for the country (`backend/app/modules/crm/routes/organizations.py:400`, `backend/app/modules/crm/routes/organizations.py:408`).
- A new official email that another live organization uses gives 409 "Official Email is already used by another customer organization" (`backend/app/modules/crm/routes/organizations.py:411`).
- PAN and state code are recomputed when the scope changed or any of GSTIN, PAN, state or state code was sent (`backend/app/modules/crm/routes/organizations.py:425`).
- One audit entry `updated` is written when at least one tracked field changed. The summary is "<user> updated: <Scope: old -> new>, <Tax / VAT ID ...>, <Company Registration Number ...>, then up to five other field names in alphabetical order." Only the scope and the foreign tax ids carry their values; the other fields are named without values (`backend/app/modules/crm/routes/organizations.py:419`, `backend/app/modules/crm/routes/organizations.py:427`, `backend/app/modules/crm/routes/organizations.py:433`).

### 4.6 Duplicate rules

| What | Rule | Source |
|---|---|---|
| Name | One live organization per name, case-insensitive. Checked on create and on a name change. Deleted organizations are ignored. There is no database constraint on the name | `backend/app/modules/crm/routes/organizations.py:274`, `backend/app/modules/crm/routes/organizations.py:374`, `backend/app/modules/crm/models/organization.py:23` |
| GSTIN | Unique across all rows, including the recycle bin (database constraint). A clash with a deleted row gives 409 "GST number <gstin> belongs to '<name>', which is in the recycle bin. Restore that customer organization instead of creating a new one (or correct the GST number)." A clash with a live row gives 409 "A customer organization with this GST number already exists: '<name>' — use that customer organization, or correct the GST number." | `backend/app/modules/crm/models/organization.py:33`, `backend/app/modules/crm/routes/organizations.py:219` |
| Tax / VAT ID | Unique per country among live International organizations, case-insensitive. 409 "A customer organization with this Tax / VAT ID already exists in <country>: '<name>' (<code or #id>) — use that customer organization, or correct the Tax / VAT ID." | `backend/app/modules/crm/routes/organizations.py:236` |
| Official email | One live organization per official email, case-insensitive. Additional emails are not compared with other organizations | `backend/app/modules/crm/routes/organizations.py:285`, `backend/app/modules/crm/routes/organizations.py:411` |
| Organization code | Unique (database constraint), generated by the server | `backend/app/modules/crm/models/organization.py:22` |
| Contact mobile or email inside one organization | A new or edited contact whose mobile or email equals another contact of the same organization is refused with 409 "Contact Person Mobile is duplicated" or "Contact Person Email is duplicated". The mobile is compared after trimming; the email after trimming and lower-casing; the additional phones and emails are not compared | `backend/app/modules/crm/routes/organizations.py:85`, `backend/app/modules/crm/routes/organizations.py:97`, `backend/app/modules/crm/routes/organizations.py:99` |
| Duplicates already in the data | `GET /crm/organizations/duplicates` groups live organizations by trimmed, lower-cased name and returns each group with inquiry and tender counts. It changes nothing | `backend/app/modules/crm/routes/organizations.py:171`, `backend/app/modules/crm/routes/organizations.py:174` |
| Within one request | The schema refuses the same email twice in a list ("Duplicate email entered: <email>") and the same phone twice ("Duplicate phone number entered: <number>") | `backend/app/modules/crm/schemas/organization.py:18`, `backend/app/modules/crm/schemas/organization.py:33` |

In the contacts sub-tab a phone or email already used by another contact is a hard stop with "This phone number is already used by another contact on this customer organization." and "This email address is already used by another contact on this customer organization."; the same name with different details asks "Possible duplicate contact" / "A contact with the same name, phone, or email already exists for this customer organization. Save anyway?" (`frontend/src/components/crm/OrganizationDetailPanel.tsx:314`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:316`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:321`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:487`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:488`).

The create forms look up similar names through `GET /crm/organizations/search-name`; this route is the only name hint (`backend/app/modules/crm/routes/organizations.py:206`).

### 4.7 Contacts

Contact payload checks: the main email must be a valid address ("Enter a valid email address (e.g. name@company.com)."); the additional emails are validated and must not repeat; the additional phones must not repeat (`backend/app/modules/crm/schemas/organization.py:49`, `backend/app/modules/crm/schemas/organization.py:50`, `backend/app/modules/crm/schemas/organization.py:51`, `backend/app/core/validators.py:10`). The contact name is required on create and has no minimum length, so an empty text is not rejected by the schema (`backend/app/modules/crm/schemas/organization.py:40`).

- Add: the user needs app access `crm` and one of the following: feature `crm:organizations.contacts:create`, or Create or Edit on `crm:inquiries_tenders`. Otherwise 403 "You can't add contacts — you need 'Create' on CRM › Customer Organizations › Contacts or 'Create'/'Edit' on CRM › Inquiries & Tenders. Ask an admin to add it to one of your roles (Organization › Role & Permissions)." The organization must exist (404 "Customer Organization not found"). No data scope check is made, so anyone with the grant may add a contact to any organization (`backend/app/modules/crm/routes/organizations.py:548`, `backend/app/modules/crm/routes/organizations.py:552`, `backend/app/modules/crm/routes/organizations.py:554`, `backend/app/modules/crm/routes/organizations.py:560`).
- A contact's `address_id`, if sent, must be an address of the same organization; otherwise 422 "Address #<id> isn't an address of this customer organization — pick one from its Addresses list, or leave it empty for the head office." (`backend/app/modules/crm/services/customer_master.py:94`).
- Adding a contact writes the audit entry `contact_added`: "<user> added contact person <name> to <organization>." Editing or deleting a contact writes no audit entry (`backend/app/modules/crm/routes/organizations.py:567`, `backend/app/modules/crm/routes/organizations.py:591`, `backend/app/modules/crm/routes/organizations.py:613`).
- Edit: feature `crm:organizations.contacts:edit`, the organization in the user's data scope, and either the person added the contact or the organization is inside the Edit scope (`backend/app/modules/crm/routes/organizations.py:76`).
- Delete: feature `crm:organizations.contacts:delete`, and the user must be the creator of the contact or an admin; otherwise 403 "You can only delete a contact you added yourself — this one was added by someone else. Ask the person who added it or an admin to delete it." (`backend/app/modules/crm/routes/organizations.py:71`, `backend/app/modules/crm/routes/organizations.py:607`).
- A contact that an inquiry, a tender, a follow-up or a sales order still refers to cannot be deleted. The 409 reads "Contact '<name>' is still used on <list>. Change the contact on those records first, then remove it." The list names up to five inquiries, tenders or sales orders each, adds "and N more" and "(N in the recycle bin)", and counts follow-ups (`backend/app/modules/crm/routes/organizations.py:617`, `backend/app/modules/crm/routes/organizations.py:653`).

Feature inheritance: until a role is customised, Contacts create, edit and delete follow the tab action Edit, and Contacts view follows tab View (`backend/app/core/features/crm.py:16`).

The contacts sub-tab form (title "Add Contact" / "Edit Contact") has Name (required), Designation, Department, Phone and Email with extra values. Its own checks: "Enter the contact person's name — it is required.", "Enter a valid email address for this contact.", and "Fill in the main Phone / Email first — the extra rows are for a second or third number/address." (`frontend/src/components/crm/OrganizationDetailPanel.tsx:301`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:303`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:309`). The Edit button of a contact shows when the user has the Contacts Edit feature and either added the contact or the organization is inside the Edit scope (`frontend/src/components/crm/OrganizationDetailPanel.tsx:85`).

The contact forms never send `address_id`, so the head-office default always applies in the shipped screens (`frontend/src/components/crm/OrganizationForm.tsx:515`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:280`).

### 4.8 Delete

`DELETE /crm/organizations/{org_id}` runs these checks (`backend/app/modules/crm/routes/organizations.py:439`).

1. The organization must exist and not be deleted, else 404 "Customer Organization not found".
2. The data scope check (section 7).
3. `ensure_can_delete`: Delete on the tab, and the user must be the creator or an admin; otherwise 403 "You can only delete a customer organization you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (`backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:148`).
4. Any live inquiry or tender of the organization blocks the delete. 409 "<name> can't be deleted: it still has inquiries / tenders (<up to five ids> and more). Delete them one by one first (Inquiries & Tenders) — one that is linked to Sales or R&D can't be deleted, and then the organization stays." (`backend/app/modules/crm/routes/organizations.py:459`, `backend/app/modules/crm/routes/organizations.py:465`).
5. Any live sales order that names the organization as customer blocks the delete. 409 "<name> can't be deleted: it is the customer on sales order(s) <up to three numbers> and more, so it stays as their customer record." (`backend/app/modules/crm/routes/organizations.py:470`).
6. The row is soft deleted. The cascade then marks as deleted the follow-ups and documents that were logged directly against the organization or against its inquiries and tenders; because step 4 already refuses while a live inquiry or tender exists, only the follow-ups and documents attached directly to the organization are left for it to mark (`backend/app/modules/crm/routes/organizations.py:477`, `backend/app/modules/crm/services/cascade.py:43`).
7. The audit entry `deleted` is written, the CRM users are told and the person gets a confirmation (section 8).

Contacts are not deleted with the organization. The GSTIN of a deleted organization stays reserved (section 4.6).

### 4.9 Export

`GET /crm/exports/organizations` returns an Excel file `organizations.xlsx` with one sheet "Customer Organizations". It accepts `search`, `ids` (only these), `date_from` and `date_to` (days in IST, both ends inclusive). With ids, it exports exactly those rows; if none can be exported the answer is 404 "None of the selected customer organizations can be exported — they were deleted, or are outside your CRM data access. Refresh the list." Without ids it applies the search and the date range, ordered by name (`backend/app/modules/crm/routes/exports.py:71`, `backend/app/modules/crm/routes/exports.py:81`, `backend/app/modules/crm/routes/exports.py:87`, `backend/app/modules/crm/routes/exports.py:94`).

Columns: Org Code, Customer Organization, Type, Parent, Railway Zone, Division / Workshop, Address, City, State, PIN, Country, Scope, GST No., PAN, GST State Code, Tax / VAT ID, Company Registration No, Phone, Email, Website, Contacts (a count), Primary Contact, Primary Contact Mobile, Credit Limit, Credit Days, Created On, Created By (`backend/app/modules/crm/routes/exports.py:101`). The "primary contact" is the contact with the lowest id (`backend/app/modules/crm/routes/exports.py:98`, `backend/app/modules/crm/routes/exports.py:107`).

## 5. Link to Finance and Sales

### 5.1 How Finance uses the organization

There is no separate customer table. The organization row is the customer master that Finance reads (`backend/app/modules/accounts/service.py:983`).

| Finance use | What it reads | Source |
|---|---|---|
| Sales invoice draft | A blank GSTIN is accepted (the customer is then treated as unregistered); an entered GSTIN must be valid (`backend/app/modules/accounts/services/gst.py:44`): "Customer '<name>': <reason> Fix it under CRM > Organizations before invoicing." The place of supply is the one given on the invoice, else the GSTIN state, else the state name; without any, the draft is refused with "Customer '<name>' has no GSTIN or state, so the place of supply (and CGST/SGST vs IGST) can't be decided. Add it under CRM > Organizations, or enter the place of supply on the invoice." The billing address defaults to the organization's address | `backend/app/modules/accounts/service.py:989`, `backend/app/modules/accounts/service.py:993`, `backend/app/modules/accounts/service.py:995`, `backend/app/modules/accounts/service.py:1045` |
| Due date | Invoice date plus `credit_days`; 30 days when `credit_days` is empty | `backend/app/modules/accounts/service.py:1028`, `backend/app/modules/accounts/service.py:1034` |
| Posting a sales invoice | The receivable line is debited to the organization's `gl_reconciliation_account_id`, or to the ledger with the key `ar_control` when it is empty, tagged with the customer | `backend/app/modules/accounts/service.py:1087`, `backend/app/modules/accounts/service.py:1094` |
| Credit check | Exposure above `credit_limit` blocks an order or a dispatch; no limit set means no limit check; a limit of 0 is read as no limit. An invoice overdue past the credit days plus the grace also blocks | `backend/app/modules/accounts/services/credit.py:14`, `backend/app/modules/accounts/services/credit.py:118`, `backend/app/modules/accounts/services/credit.py:120` |
| Credit overview | The overview lists every customer with a credit limit above 0, open invoices or open orders | `backend/app/modules/accounts/routes/receivables.py:140`, `backend/app/modules/accounts/routes/receivables.py:147` |
| Ledger guard | A ledger account that an organization uses as its receivables ledger cannot be deleted: 409 "Cannot delete — this GL account is referenced elsewhere. Set it to inactive instead." | `backend/app/modules/accounts/routes/gl_accounts.py:193`, `backend/app/modules/accounts/routes/gl_accounts.py:196` |
| Other postings | Payments, receipts, credit and debit notes, opening balances, foreign exchange revaluation and vouchers read the same ledger id with the same fallback | `backend/app/modules/accounts/services/vouchers.py:385`, `backend/app/modules/accounts/services/notes.py:169`, `backend/app/modules/accounts/services/opening.py:78`, `backend/app/modules/accounts/services/fx.py:243` |

The accounting entries, the period lock and reversals of these postings are described in [../finance/customer-invoicing-and-billing.md](../finance/customer-invoicing-and-billing.md), [../finance/receivables-and-collections.md](../finance/receivables-and-collections.md) and [../finance/gst-and-tax.md](../finance/gst-and-tax.md). CRM itself posts nothing to the ledger.

### 5.2 Finance-owned fields

The fields `credit_limit`, `credit_days` and `gl_reconciliation_account_id` are on the CRM form payload but only Finance may change them (security review of 2026-11-27) (`backend/app/modules/crm/routes/organizations.py:42`).

| Field | Label in the message | Grant needed | Source |
|---|---|---|---|
| `credit_limit` | Credit limit | `accounts:credit_management:approve` ("Accounts > Credit Management > Approve") | `backend/app/modules/crm/routes/organizations.py:47` |
| `credit_days` | Credit days | `accounts:credit_management:approve` | `backend/app/modules/crm/routes/organizations.py:48` |
| `gl_reconciliation_account_id` | Receivables ledger | `accounts:ledgers:edit` ("Accounts > Ledgers > Edit") | `backend/app/modules/crm/routes/organizations.py:49` |

A value that equals the stored one, or an empty value when nothing is stored, is ignored, so a form that sends the unchanged field back does not fail. Otherwise the request is refused with 403 "<labels> can only be changed by Finance (<grants>). Leave these fields out of this save, or ask someone from Finance to set them." (`backend/app/modules/crm/routes/organizations.py:57`, `backend/app/modules/crm/routes/organizations.py:60`, `backend/app/modules/crm/routes/organizations.py:66`). The check runs on create and on update (`backend/app/modules/crm/routes/organizations.py:292`, `backend/app/modules/crm/routes/organizations.py:384`). The values are bounded: `credit_limit` at least 0, `credit_days` at least 0, `discount_percentage` between 0 and 100 (`backend/app/modules/crm/schemas/organization.py:149`).

No portal screen sets these fields. The CRM form does not send them (`frontend/src/components/crm/OrganizationForm.tsx:470`), the Finance screens only read them (`frontend/src/app/dashboard/finance/sales/page.tsx:591`, `frontend/src/app/dashboard/finance/outstanding/credit/page.tsx:86`), and the `credit_limit` inputs of the Finance masters page and of the mobile Finance masters belong to the vendor forms (`frontend/src/app/dashboard/finance/masters/page.tsx:1472`, `mobile/lib/modules/finance/fin_masters.dart:967`). They can be written only through POST or PATCH `/crm/organizations` by a holder of the Accounts grants above (see Code observations).

### 5.3 Link to Sales

A sales order carries `customer_id` (required, a foreign key to `crm_organizations`) and `customer_contact_id` (a foreign key to `crm_org_contacts`) (`backend/app/modules/sales/models/order.py:116`, `backend/app/modules/sales/models/order.py:117`). It also has `ship_to_address_id`, a foreign key to `crm_org_addresses` (`backend/app/modules/sales/models/order.py:291`). A sales order therefore blocks the deletion of its customer organization (section 4.8) and of its contact person (section 4.7). The Sales order screens are described with the Sales documents; they are not part of CRM.

## 6. Numbering

| Item | Format | Source |
|---|---|---|
| Organization code | `ORG-<year>-<number>`, the number is four digits starting at 0001 and counting from the highest code of the same year. The year is the server date year, not IST | `backend/app/modules/crm/services/org_code.py:8`, `backend/app/modules/crm/services/org_code.py:10`, `backend/app/modules/crm/services/org_code.py:25` |

The generation takes a database advisory lock on the year prefix for the length of the transaction, so two requests cannot get the same number; the lock is skipped on SQLite (`backend/app/modules/crm/services/org_code.py:18`). The code is assigned only by create and by the bulk import (`backend/app/modules/crm/routes/organizations.py:293`, `backend/app/modules/crm/routes/bulk_import.py:349`). An organization has no approval and no status.

## 7. Who can do what

### 7.1 Permission keys

The CRM module has the tab `organizations` with the actions view, create, edit, delete, export, import (`backend/app/core/permission_registry.py:91`). Contacts, linked records and audit trail are features of the tab (`backend/app/core/features/crm.py:14`).

| Action | Permission | Data scope | Source |
|---|---|---|---|
| Open the list | app access `crm` or `accounts` only | none applied (see below) | `backend/app/modules/crm/routes/organizations.py:117` |
| Open the page | `crm:organizations:view` | none applied | `backend/app/modules/crm/routes/organizations.py:343` |
| Create | `crm:organizations:create` | none | `backend/app/modules/crm/routes/organizations.py:272` |
| Edit | `crm:organizations:edit` | Edit scope | `backend/app/modules/crm/routes/organizations.py:366`, `backend/app/modules/crm/routes/organizations.py:372` |
| Delete | `crm:organizations:delete` and creator-or-admin | none beyond creator | `backend/app/modules/crm/routes/organizations.py:452` |
| Export | `crm:organizations:export` | `apply_scope` is called, but it restricts nothing because organizations are registered `shared=True` (`backend/app/modules/crm/routes/exports.py:83`) | `backend/app/modules/crm/routes/exports.py:79` |
| Import | `crm:organizations:import` | Edit scope for changing existing rows | `backend/app/modules/crm/routes/bulk_import.py:226` |
| Review duplicates | `crm:organizations:edit` | none | `backend/app/modules/crm/routes/organizations.py:165` |
| Contacts | features `contacts` view, create, edit, delete | see 4.7 | `backend/app/core/features/crm.py:16` |
| Inquiries and Tenders tabs on the page | feature `linked_records:view` and `crm:inquiries_tenders:view` | inquiry and tender scope | `backend/app/core/features/crm.py:20` |
| Audit trail | feature `audit_trail:view` | none | `backend/app/core/features/crm.py:23` |
| Change Finance fields | Accounts grants of section 5.2 | none | `backend/app/modules/crm/routes/organizations.py:46` |

### 7.2 Data scope

The Organization table is registered with the owner column `created_by_id` and the "assigned" rule `_org_worked`: the organizations on which the user has an inquiry as BD owner or sales engineer, or created the inquiry, or has a tender as BD owner or creator (`backend/app/modules/crm/access.py:77`, `backend/app/modules/crm/access.py:90`). The registration is marked `shared=True` with the comment "Shared customer master (owner, 2026-10-27): every CRM user may add contacts, inquiries / tenders, quotations, R&D discussion and documents on any organization; only its creator or an admin deletes it." (`backend/app/modules/crm/access.py:88`).

The effect of `shared=True`: the view scope filter returns no restriction, so every user who can open the module sees every organization, whatever view scope the role carries. The record check `ensure_in_scope` therefore always passes (`backend/app/core/data_scope.py:61`, `backend/app/core/data_scope.py:212`, `backend/app/core/data_scope.py:213`, `backend/app/core/data_scope.py:258`).

The Edit scope still applies: `can_change` asks whether the record is inside the user's Edit scope (`crm:edit` in the role's data scopes). The default for a role without an Edit scope is "Own + assigned", which for organizations means the records the user created plus the organizations the user works through inquiries and tenders (`backend/app/core/data_scope.py:113`, `backend/app/core/data_scope.py:274`, `backend/app/core/data_scope.py:283`). A user whose Edit scope does not cover the record gets 403 "You can see this CRM customer organization but can't edit it — your Edit scope for this module is '<level>'. Ask an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit)." (`backend/app/core/data_scope.py:294`). An admin has the whole organization (`backend/app/core/data_scope.py:120`).

The scope levels are Own records, Own + assigned, Department, Plant / branch, Multiple plants, Entire organization (`backend/app/core/data_scope.py:37`). The default for a role with no entry is the setting `DEFAULT_DATA_SCOPE` (`backend/app/core/data_scope.py:91`).

### 7.3 Role-wise visibility

The role editor can hide parts of the screens and limit the options without removing the permission. The key is `crm:organizations` (`backend/app/modules/crm/routes/organizations.py:35`).

| Kind | Items | Source |
|---|---|---|
| Form sections | details, address, contact_registration, contact_persons | `backend/app/core/features/crm.py:113` |
| Detail sections | detail_header, detail_details, detail_address, detail_contact_registration, detail_contacts, detail_inquiries, detail_tenders, detail_audit | `backend/app/core/features/crm.py:124` |
| Option | `org_scope` (Domestic, International); a value not allowed is also refused by the server on create and on a scope change | `backend/app/core/features/crm.py:139`, `backend/app/modules/crm/routes/organizations.py:280` |
| List columns | org_scope, org_type, railway_zone, city, created_at, created_by_name | `backend/app/core/features/crm.py:143` |

Visibility is a display layer. The permission ticks still decide who may read the data (`backend/app/core/features/crm.py:121`).

## 8. Notifications and audit

| Event | What is sent | Source |
|---|---|---|
| Create | A bell notification "New Customer Organization Added" to every active user who has the CRM app, except the creator; a bell notification "Customer Organization Added" to the creator; the settings rule `organization_create` (below) | `backend/app/modules/crm/routes/organizations.py:303`, `backend/app/modules/crm/routes/organizations.py:309`, `backend/app/modules/crm/routes/organizations.py:314`, `backend/app/utils/notifications.py:169` |
| Delete | A bell notification "Customer Organization Deleted" to every CRM user except the actor; "Customer Organization Deleted" to the actor | `backend/app/modules/crm/routes/organizations.py:483`, `backend/app/modules/crm/routes/organizations.py:489` |

The notification types are `organization_created` and `organization_deleted`; the delivery channel depends on the type's registration and the person's settings (`backend/app/utils/notifications.py:194`).

The CRM Settings rule "Customer Organization created" (event `organization_create`, trigger "a new customer organization is added in CRM") has the settings `notify_organization_create_enabled` (default off), `notify_organization_create_users` (default none), `notify_organization_create_channels` (default `bell`) and `notify_organization_create_emails` (default none). The person who created the organization is not notified by the rule. Saving the rule with the switch on and no recipient is refused with "Customer Organization created is switched on but nobody would receive it — add people or email addresses, or switch it off." (`backend/app/modules/crm/settings.py:15`, `backend/app/core/notify_rules.py:40`, `backend/app/core/notify_rules.py:59`, `backend/app/core/notify_rules.py:112`). The mail details are Customer Organization, Code, Type, City / State and Added by (`backend/app/modules/crm/routes/organizations.py:316`).

Audit entries are rows of the shared audit log with `entity_type` "organization". The actions written by this module are `created`, `updated`, `deleted` and `contact_added`; the bulk import writes `bulk_imported` with an empty entity id (`backend/app/modules/crm/routes/organizations.py:38`, `backend/app/modules/crm/routes/bulk_import.py:699`). The Audit Trail tab lists the entries of one organization in time order, oldest first, with the performer or "System" (`backend/app/modules/crm/routes/organizations.py:504`, `backend/app/modules/crm/routes/organizations.py:515`).

## 9. Links to other modules

| Module | Link | Source |
|---|---|---|
| CRM inquiries and tenders | Each carries `org_id` and `org_contact_id`; the organization page lists them and offers "+ Add Inquiry" and "+ Add Tender" | `frontend/src/components/crm/OrganizationDetailPanel.tsx:530`, `frontend/src/components/crm/OrganizationDetailPanel.tsx:587` |
| Finance | Customer, credit, ledger and place of supply (section 5) | `backend/app/modules/accounts/service.py:983` |
| Sales | Customer, contact and ship-to references (section 5.3) | `backend/app/modules/sales/models/order.py:116` |
| R&D, Design, Projects, Store | Read the organization as customer or as the requester's organization in several routes, for example `design/routes/requests.py`, `rnd/routes/requirements.py`, `erp/routes/projects.py`, `store/routes/material_issues.py` | `backend/app/modules/rnd/routes/requirements.py:36`, `backend/app/modules/erp/routes/projects.py:261`, `backend/app/modules/store/routes/material_issues.py:77` |
| Products pricing | Price conditions can be tied to a customer organization (the price conditions screen picks from the organization list), and the quotation line price is resolved for the organization of the inquiry or tender | `frontend/src/components/products/PriceConditionsPanel.tsx:140`, `backend/app/modules/products/linking.py:158` |
| Users | The "Created By" link opens the user page when the viewer may open the Users tab | `frontend/src/components/crm/RecordLink.tsx:32` |

### Record links

`RecordLink` draws a real link for a cell that points at another record inside a clickable table row. It stops the click from reaching the row, honours Ctrl / Cmd / Shift click, and falls back to plain text when the row carries no signed reference or the user may not open the destination page (`frontend/src/components/crm/RecordLink.tsx:14`, `frontend/src/components/crm/RecordLink.tsx:25`, `frontend/src/components/crm/RecordLink.tsx:57`). The helpers `useOrgPath` (needs View on `crm:organizations`), `useUserPath`, `useBranchPath` and `useRolePath` gate the destination by tab View (`frontend/src/components/crm/RecordLink.tsx:32`, `frontend/src/components/crm/RecordLink.tsx:38`, `frontend/src/components/crm/RecordLink.tsx:44`, `frontend/src/components/crm/RecordLink.tsx:50`).

`user_ref.resolve_user_id` is used by other CRM records, not by organizations: it maps a typed person name to the id of the one active user with that name or email, or to nothing when zero or several users match. The BD owner, follow-up assignee and similar fields use it so the data scope can match by id (`backend/app/modules/crm/services/user_ref.py:15`, `backend/app/modules/crm/services/user_ref.py:20`).

## 10. Rules and limits (summary)

| Rule | Value | Source |
|---|---|---|
| Duplicate name | refused (live rows only) | `backend/app/modules/crm/routes/organizations.py:274` |
| Duplicate GSTIN | refused across all rows | `backend/app/modules/crm/routes/organizations.py:219` |
| Duplicate Tax / VAT ID | refused per country | `backend/app/modules/crm/routes/organizations.py:236` |
| Duplicate official email | refused | `backend/app/modules/crm/routes/organizations.py:285` |
| Duplicate contact mobile or email in one organization | refused | `backend/app/modules/crm/routes/organizations.py:97` |
| Credit limit, credit days | 0 or more; Finance grant to change | `backend/app/modules/crm/schemas/organization.py:149`, `backend/app/modules/crm/routes/organizations.py:46` |
| Discount percentage | 0 to 100 | `backend/app/modules/crm/schemas/organization.py:151` |
| Foreign tax id length | 2 to 50 characters | `backend/app/modules/crm/services/org_scope.py:24` |
| List page size (server default) | 200 rows; the screen asks for 10,000 | `backend/app/modules/crm/routes/organizations.py:108`, `frontend/src/app/dashboard/crm/organizations/page.tsx:119` |
| Name lookup | 10 rows | `backend/app/modules/crm/routes/organizations.py:215` |
| Delete | blocked by live inquiries, tenders or sales orders | `backend/app/modules/crm/routes/organizations.py:465`, `backend/app/modules/crm/routes/organizations.py:472` |

## 11. Not built or switched off

- Extra addresses (ship-to, consignee, bill-to, payer): the model, the schemas, the type check `check_address_type`, the validation `apply_to_address` and the text helper `address_text` exist, but no route creates, lists, edits or deletes an address and no screen shows one (`backend/app/modules/crm/models/organization.py:91`, `backend/app/modules/crm/schemas/organization.py:281`, `backend/app/modules/crm/services/customer_master.py:70`, `backend/app/modules/crm/services/customer_master.py:77`, `backend/app/modules/crm/services/customer_master.py:90`). The only users are the contact address check and the sales order column `ship_to_address_id`.
- Restore of a deleted organization: the GSTIN message tells the user to restore the organization from the recycle bin, but no route in the CRM module sets `is_deleted` back to false (see Open questions) (`backend/app/modules/crm/routes/organizations.py:229`).
- Merge of duplicate organizations: the duplicate sheet says to merge or delete manually; no merge function exists in the module (`frontend/src/app/dashboard/crm/organizations/page.tsx:307`).
- Parent organization: `parent_org` is stored, searched and exported, but no screen asks for it (`backend/app/modules/crm/models/organization.py:25`, `backend/app/modules/crm/routes/exports.py:108`).

## Code observations

1. The list endpoint has no tab permission. `GET /crm/organizations` needs only app access `crm` or `accounts`, and returns `OrganizationResponse`, which includes `credit_limit`, `credit_days`, `discount_percentage` and `gl_reconciliation_account_id`. A user with the CRM app but without View on the Organizations tab can therefore read the whole customer list with Finance fields (`backend/app/modules/crm/routes/organizations.py:117`, `backend/app/modules/crm/schemas/organization.py:233`, `backend/app/modules/crm/schemas/organization.py:259`). The list page itself only requires the CRM app (`frontend/src/app/dashboard/crm/organizations/page.tsx:62`).
2. The comment on the list route says the Organizations page "sees only its data scope", but the organization is registered `shared=True`, so no view scope is applied to organizations, to the picker or to the list (`backend/app/modules/crm/routes/organizations.py:109`, `backend/app/modules/crm/routes/organizations.py:121`, `backend/app/core/data_scope.py:212`). The role editor's View data scope for CRM therefore has no effect on organizations, only on inquiries, tenders and follow-ups.
3. The delete confirmation text says the organization's inquiries and tenders "will also be deleted", but the server refuses the delete while any live inquiry or tender exists (`frontend/src/components/crm/OrganizationDetailPanel.tsx:162`, `backend/app/modules/crm/routes/organizations.py:465`). The comment above the route also describes the cascade as the way inquiries and tenders go (`backend/app/modules/crm/routes/organizations.py:445`).
4. Create turns any database integrity error into "A customer organization with this name already exists". There is no unique constraint on the name; a clash on the organization code or the GSTIN under a race would show the wrong message (`backend/app/modules/crm/routes/organizations.py:297`, `backend/app/modules/crm/models/organization.py:22`).
5. The create and update schemas do not reject an empty or blank name, and the update schema does not reject an empty type. The browser form does (`backend/app/modules/crm/schemas/organization.py:129`, `backend/app/modules/crm/schemas/organization.py:196`, `backend/app/modules/crm/schemas/organization.py:230`).
6. `discount_percentage` is validated and returned but no screen edits it, the export omits it, and no code outside the CRM schemas reads it. It is also missing from the Finance-owned field list, so a CRM editor could set it through the API (`backend/app/modules/crm/schemas/organization.py:151`, `backend/app/modules/crm/routes/organizations.py:46`).
7. The export writes Credit Limit and Credit Days to the file for anyone with the Export tick, without the Finance grant that the edit route asks for (`backend/app/modules/crm/routes/exports.py:113`).
8. `GET /crm/organizations/contacts/all` returns every contact of every organization in one answer and `GET /crm/organizations/{org_id}/contacts` does not check that the organization exists or is in scope (`backend/app/modules/crm/routes/organizations.py:531`, `backend/app/modules/crm/routes/organizations.py:540`).
9. The organization code is the highest code by text comparison. After `ORG-<year>-9999` the next code `ORG-<year>-10000` sorts lower than `ORG-<year>-9999` as text, so the generator would offer 10000 again (`backend/app/modules/crm/services/org_code.py:20`, `backend/app/modules/crm/services/org_code.py:25`).
10. The company-wide delete rule for a contact (creator or admin) is coded in the route, while the edit rule uses the Edit scope; the code comment states this difference is deliberate for edit (`backend/app/modules/crm/routes/organizations.py:71`, `backend/app/modules/crm/routes/organizations.py:76`).
11. The folder `frontend/src/app/dashboard/crm/companies` contains the sub-folders `new`, `[id]` and `[id]/edit` but no page file, so it renders nothing.
12. The inquiry and tender lists on the organization page do not check View on the Organizations tab beyond the feature `linked_records`; the records themselves are filtered by their own data scope (`frontend/src/components/crm/OrganizationDetailPanel.tsx:92`, `backend/app/modules/crm/routes/organizations.py:351`).
13. The list route accepts `railway_zone` and `org_scope` filters that the screen never sends; the screen filters in the browser (`backend/app/modules/crm/routes/organizations.py:105`, `frontend/src/lib/api.ts:446`).
14. A unique name check compares with `func.lower(Organization.name)` on the stored name without trimming it, while the new name is trimmed; an old row whose stored name has leading or trailing spaces would not be found by this check, though the duplicates report trims (`backend/app/modules/crm/routes/organizations.py:275`, `backend/app/modules/crm/routes/organizations.py:174`).

15. No portal screen sets `credit_limit`, `credit_days` or `gl_reconciliation_account_id`; they can be written only through the generic create and update calls (`backend/app/modules/crm/routes/organizations.py:293`, `backend/app/modules/crm/routes/organizations.py:421`) by a holder of the Accounts grants. The credit check of Finance therefore has no data-entry screen for the limit (`backend/app/modules/accounts/services/credit.py:118`).

## Open questions

1. Live state of the role settings: which roles carry the Organizations tab, the Contacts feature and the Edit scope in the running system is not in the code. The code default for a role with no Edit scope is "Own + assigned" (`backend/app/core/data_scope.py:113`).
2. Restore of a deleted organization: the GSTIN message promises a restore from the recycle bin. I searched `backend/app/modules/crm/`, `backend/app/modules/main/routes/` and the permission registry for a route that undoes an organization delete and found none. The owner should confirm whether a restore exists elsewhere or the message should change.
3. (closed: see Code observation 15)
4. Whether the missing tab permission on `GET /crm/organizations` is intended, because the comment names Finance and CRM forms as readers (`backend/app/modules/crm/routes/organizations.py:115`).
5. Whether the empty folder `frontend/src/app/dashboard/crm/companies` should be removed.
6. The address master (ship-to, consignee, bill-to, payer): the sales order already has `ship_to_address_id`. Whether the address screens are planned or the table should be dropped is not stated in the code.
