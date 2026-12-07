---
doc_id: ERP-MOD-CRM-003
title: CRM - Bulk import from CSV
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: CRM administrators, BD users who load history, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/crm/routes/bulk_import.py, backend/app/core/import_limits.py, backend/app/core/priority.py, backend/app/core/visibility.py, backend/app/modules/crm/schemas/organization.py, backend/app/modules/crm/services/org_scope.py, backend/app/modules/crm/services/user_ref.py, backend/app/modules/crm/models/inquiry.py, backend/app/modules/crm/routes/inquiries.py, frontend/src/components/crm/CrmImportDialog.tsx, frontend/src/app/dashboard/crm/bulk-import/page.tsx, frontend/src/app/dashboard/crm/organizations/page.tsx, frontend/src/app/dashboard/crm/inquiries/page.tsx, frontend/src/lib/api.ts
---

# CRM - Bulk import from CSV

This document describes the one CSV import of the CRM module. A single file creates or updates customer organizations, their contact persons, inquiries, additional product lines of an inquiry, and follow-ups together. The organization rules that the import partly repeats are in [organizations-and-customer-master.md](organizations-and-customer-master.md). The inquiry that the import creates is described in [inquiries.md](inquiries.md), and the follow-ups in [activities-and-followups.md](activities-and-followups.md). The shared import size limits are the same as for the other Excel and CSV imports of the portal.

Generated reference: [CRM API](../../03-reference/api/crm.md).

## 1. Place in the business flow

The import is a loading tool for the first step of the flow (Customer, then BD). It lets a user bring in the customer list and the inquiry history that existed before the portal, or add volume in one pass (`backend/app/modules/crm/routes/bulk_import.py:1`). It does not create tenders, quotations or documents.

## 2. Screens

There is no import page. The old route `/dashboard/crm/bulk-import` only redirects to `/dashboard/crm/organizations` (`frontend/src/app/dashboard/crm/bulk-import/page.tsx:8`, `frontend/src/app/dashboard/crm/bulk-import/page.tsx:9`). The CRM navigation comment records that the old Bulk Import tab was folded into the Import button of the lists (`frontend/src/components/crm/CrmNav.tsx:25`).

| Screen | How it opens | Source |
|---|---|---|
| Customer Organizations list | Button "Import", shown with `crm:organizations:import` | `frontend/src/app/dashboard/crm/organizations/page.tsx:284`, `frontend/src/app/dashboard/crm/organizations/page.tsx:293` |
| Inquiries & Tenders list | Button "Import", shown with the same permission `crm:organizations:import` (not an Inquiries permission) | `frontend/src/app/dashboard/crm/inquiries/page.tsx:382`, `frontend/src/app/dashboard/crm/inquiries/page.tsx:399` |

Both open the dialog `CrmImportDialog`. After a finished import the list that opened it reloads (`frontend/src/components/crm/CrmImportDialog.tsx:61`).

### 2.1 The import dialog

| Element | Text or behaviour | Source |
|---|---|---|
| Title and subtitle | "Import from CSV"; "One CSV covers Customer Organizations, Contacts, Inquiries and Follow-ups together." | `frontend/src/components/crm/CrmImportDialog.tsx:72` |
| Section "How the file works" | Four lines: "Repeat the same org_name to add more contacts / inquiries under one customer organization (created once)."; "A new contact_mobile under an org adds a contact; repeating one reuses that contact."; "Give each inquiry an inquiry_ref; later rows with the same ref add products or follow-ups to it."; "Only org_name is required. Safe to re-upload — existing records are updated, not duplicated." | `frontend/src/components/crm/CrmImportDialog.tsx:82` |
| Section "CSV File" | Button "Download CSV Template"; a file picker that accepts `.csv` and `text/csv`; hint "Download the template, fill it in a spreadsheet, save as CSV and pick it here." | `frontend/src/components/crm/CrmImportDialog.tsx:91`, `frontend/src/components/crm/CrmImportDialog.tsx:92`, `frontend/src/components/crm/CrmImportDialog.tsx:94` |
| Footer | "Cancel" (becomes "Done" after a result); "Import" (becomes "Importing…"), disabled until a file is chosen and while uploading. The dialog cannot be closed while it uploads | `frontend/src/components/crm/CrmImportDialog.tsx:36`, `frontend/src/components/crm/CrmImportDialog.tsx:74`, `frontend/src/components/crm/CrmImportDialog.tsx:75` |
| Result line | "Rows in file", "Customer Organizations: N new" (", N updated" is added only when above 0), "Contacts: ..." and "Inquiries: ..." in the same form, "Product lines", "Follow-ups", "Rows skipped" | `frontend/src/components/crm/CrmImportDialog.tsx:99` |
| Error table | Columns "Row" and "Reason skipped", one line per skipped row; below it "+N more error(s) not shown." | `frontend/src/components/crm/CrmImportDialog.tsx:112`, `frontend/src/components/crm/CrmImportDialog.tsx:125` |
| Failure of the whole call | Shown in the banner: the server's reason, or "Import failed — check the file and try again."; template failure "Could not download the template — try again." | `frontend/src/components/crm/CrmImportDialog.tsx:63`, `frontend/src/components/crm/CrmImportDialog.tsx:49` |

The upload call has a timeout of 180,000 ms (`frontend/src/lib/api.ts:825`). The file picker is cleared after every attempt (`frontend/src/components/crm/CrmImportDialog.tsx:66`).

## 3. Routes

Both routes are under `/api/v1/crm/bulk-import` (`backend/app/modules/crm/routes/bulk_import.py:77`, `backend/app/main.py:802`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/crm/bulk-import/template` | `crm:organizations:import` | Downloads `crm_bulk_import_template.csv` | `backend/app/modules/crm/routes/bulk_import.py:205`, `backend/app/modules/crm/routes/bulk_import.py:206` |
| POST `/crm/bulk-import` | `crm:organizations:import` | Runs the import of one uploaded file (form field `file`) | `backend/app/modules/crm/routes/bulk_import.py:222`, `backend/app/modules/crm/routes/bulk_import.py:226` |

The permission is the Import action of the Customer Organizations tab. The code comment says the role matrix decides, decision of 2026-11-14 (`backend/app/modules/crm/routes/bulk_import.py:1`). The route checks no Inquiries & Tenders permission even though it creates inquiries and follow-ups (see Code observations).

## 4. The file

### 4.1 Format

- The file is read as text in UTF-8; a byte-order mark is accepted (`backend/app/modules/crm/routes/bulk_import.py:86`). If it is not valid UTF-8 the answer is 422 "Could not read the file as UTF-8 text — save it as CSV (UTF-8) from Excel and try again." (`backend/app/modules/crm/routes/bulk_import.py:88`). An .xlsx file is therefore not accepted; only CSV.
- The first line must be the header row. Without one: 422 "The CSV file has no header row." (`backend/app/modules/crm/routes/bulk_import.py:90`).
- Header names and values are trimmed of surrounding spaces (`backend/app/modules/crm/routes/bulk_import.py:92`, `backend/app/modules/crm/routes/bulk_import.py:95`). Column names are case-sensitive. A column that is missing is read as blank; a column that is not known is ignored; no message is shown for either (`backend/app/modules/crm/routes/bulk_import.py:101`).
- A file with a header and no data rows: 422 "The CSV file has no data rows." (`backend/app/modules/crm/routes/bulk_import.py:242`).
- Row numbers in messages count the header as row 1, so the first data row is 2 (`backend/app/modules/crm/routes/bulk_import.py:289`).

### 4.2 Limits

| Limit | Value | Message | Source |
|---|---|---|---|
| File size | 10 MB (`MAX_IMPORT_BYTES`), read in 1 MB chunks and refused with status 413 as soon as it passes the limit | "'<file name>' is larger than 10 MB, the most one import can take. Split it into smaller files (fewer rows each) and import them one by one." | `backend/app/core/import_limits.py:16`, `backend/app/core/import_limits.py:25`, `backend/app/core/import_limits.py:36` |
| Rows | 5,000 data rows (`MAX_ROWS`); the reader stops at 5,001 | "The file has more than 5,000 rows — import at most 5,000 at a time by splitting it." (status 422) | `backend/app/modules/crm/routes/bulk_import.py:80`, `backend/app/modules/crm/routes/bulk_import.py:94`, `backend/app/core/import_limits.py:68` |
| Errors returned | 300 (`MAX_ERRORS_RETURNED`); the answer carries the number not shown in `more_errors_not_shown` | n/a | `backend/app/modules/crm/routes/bulk_import.py:79`, `backend/app/modules/crm/routes/bulk_import.py:710` |
| Zip content of a file that starts with "PK" | 200 MB unpacked | "'<name>' unpacks to <size>, more than the 200 MB an import can take. Remove images or unused sheets, or split it into smaller files." | `backend/app/core/import_limits.py:17`, `backend/app/core/import_limits.py:54` |

### 4.3 Columns of the template

The header row of the template is fixed (`backend/app/modules/crm/routes/bulk_import.py:131`). The template file also contains the example rows of `_EXAMPLE_ROWS`, with `domestic` in the scope column of the first example row only (`backend/app/modules/crm/routes/bulk_import.py:153`, `backend/app/modules/crm/routes/bulk_import.py:210`, `backend/app/modules/crm/routes/bulk_import.py:211`).

**Organization columns.** Used when the organization is created, and as updates when the organization exists (section 5.2).

| Column | Rule | Source |
|---|---|---|
| `org_name` | Required on every row: "org_name is required on every row". Matched to live organizations by name, case-insensitive after trimming | `backend/app/modules/crm/routes/bulk_import.py:303`, `backend/app/modules/crm/routes/bulk_import.py:306` |
| `org_type` | Required the first time the name appears: "org_type is required the first time '<name>' appears". Old short names are mapped to the current names (the alias map of the organization schema). The value is not checked against the type lists | `backend/app/modules/crm/routes/bulk_import.py:308`, `backend/app/modules/crm/routes/bulk_import.py:310`, `backend/app/modules/crm/schemas/organization.py:95` |
| `parent_org`, `railway_zone`, `division_workshop`, `address`, `state`, `city`, `pin_code`, `official_phone`, `website` | Free text, stored as typed; no format check | `backend/app/modules/crm/routes/bulk_import.py:336` |
| `country` | Stored as typed; "India" when blank | `backend/app/modules/crm/routes/bulk_import.py:340` |
| `gst_number` | Checked with the GSTIN format ("Enter a valid 15-character GSTIN (e.g. 27ABCDE1234F1Z5)."), upper-cased; must not equal the GSTIN of another live organization | `backend/app/modules/crm/routes/bulk_import.py:328`, `backend/app/core/validators.py:19` |
| `official_email` | Checked with the email format ("Enter a valid email address (e.g. name@company.com)."); must not equal the official email of another live organization | `backend/app/modules/crm/routes/bulk_import.py:331`, `backend/app/core/validators.py:10` |

**Scope columns** (last in the header so older files keep working) (`backend/app/modules/crm/routes/bulk_import.py:145`).

| Column | Rule | Source |
|---|---|---|
| `scope` (also read from a column named `org_scope`) | `domestic` or `international`, any case; blank means `domestic`. Otherwise "scope '<value>' isn't valid — use 'domestic' or 'international' (or leave it empty for domestic)". Used only when the organization is new | `backend/app/modules/crm/routes/bulk_import.py:311`, `backend/app/modules/crm/routes/bulk_import.py:313` |
| `tax_vat_id` | International only; 2 to 50 characters with letters, digits, spaces, "-", "." or "/" | `backend/app/modules/crm/routes/bulk_import.py:314`, `backend/app/modules/crm/services/org_scope.py:35` |
| `company_registration_no` | International only; same format | `backend/app/modules/crm/routes/bulk_import.py:315` |

**Contact columns.**

| Column | Rule | Source |
|---|---|---|
| `contact_name` | Required the first time a new contact appears: "contact_name is required the first time a new contact_mobile appears" | `backend/app/modules/crm/routes/bulk_import.py:441` |
| `contact_mobile` | The key that finds the contact inside the organization (exact text after trimming). No format check | `backend/app/modules/crm/routes/bulk_import.py:437` |
| `contact_designation`, `contact_department` | Free text | `backend/app/modules/crm/routes/bulk_import.py:448` |
| `contact_email` | Email format; must not equal the email of another contact of the same organization: "contact email '<email>' is already used by another contact on '<organization>'" | `backend/app/modules/crm/routes/bulk_import.py:443`, `backend/app/modules/crm/routes/bulk_import.py:445` |

**Inquiry columns.**

| Column | Rule | Source |
|---|---|---|
| `inquiry_ref` | A reference the user makes up, scoped to the organization. Blank means the row's inquiry is never matched or reused | `backend/app/modules/crm/routes/bulk_import.py:495`, `backend/app/modules/crm/routes/bulk_import.py:496` |
| `lead_source` | Free text; "Bulk Import" when blank on a new inquiry | `backend/app/modules/crm/routes/bulk_import.py:533` |
| `product`, `product_category`, `product_spec` | Free text; `product_spec` is the Customer Requirement | `backend/app/modules/crm/routes/bulk_import.py:505` |
| `quantity`, `budget`, `expected_value` | Numbers. Error: "'<column>' value '<value>' is not a valid number" | `backend/app/modules/crm/routes/bulk_import.py:105`, `backend/app/modules/crm/routes/bulk_import.py:112` |
| `required_delivery_date`, `expected_order_date` | Dates in `YYYY-MM-DD`, `DD-MM-YYYY` or `DD/MM/YYYY`. Error: "'<column>' value '<value>' is not a valid date — use YYYY-MM-DD" | `backend/app/modules/crm/routes/bulk_import.py:115`, `backend/app/modules/crm/routes/bulk_import.py:124` |
| `delivery_location`, `requirement_desc` | Free text | `backend/app/modules/crm/routes/bulk_import.py:510` |
| `priority` | "urgent", "critical" or "high" (any case) become `urgent`; anything else, including blank, becomes `standard` | `backend/app/modules/crm/routes/bulk_import.py:512`, `backend/app/core/priority.py:30` |
| `bd_owner`, `sales_engineer` | Free text names, stored as text; not matched to users | `backend/app/modules/crm/routes/bulk_import.py:503` |
| `inquiry_division` | Stored in the inquiry's `division` | `backend/app/modules/crm/routes/bulk_import.py:501` |

**Follow-up columns.**

| Column | Rule | Source |
|---|---|---|
| `followup_activity_type` | Free text; "Follow-up" when blank | `backend/app/modules/crm/routes/bulk_import.py:643` |
| `followup_subject` | Free text | `backend/app/modules/crm/routes/bulk_import.py:644` |
| `followup_activity_date` | Date; today when blank | `backend/app/modules/crm/routes/bulk_import.py:632` |
| `followup_next_followup` | Date | `backend/app/modules/crm/routes/bulk_import.py:648` |
| `followup_assigned_to` | Name stored as text; also matched to the one active user with that name or email, and the user id stored when exactly one matches | `backend/app/modules/crm/routes/bulk_import.py:649`, `backend/app/modules/crm/services/user_ref.py:15` |
| `followup_status` | Free text; "Open" when blank | `backend/app/modules/crm/routes/bulk_import.py:651` |
| `followup_remarks`, `followup_action_plan` | Rich text, cleaned of scripts, event handlers, unknown tags and unsafe links | `backend/app/modules/crm/routes/bulk_import.py:633`, `backend/app/modules/crm/routes/bulk_import.py:653`, `backend/app/modules/crm/schemas/activity.py:80` |

## 5. How a file is processed

### 5.1 Before the first row

1. The user needs `crm:organizations:import` (`backend/app/modules/crm/routes/bulk_import.py:226`).
2. Role limits: if the role's visibility settings limit Organization Scope, Inquiry Status or Priority, the import is refused for that role, because the file sets those values row by row and would skip the restriction. 422 "Your role limits <list>, and the import file sets it row by row — add the customer organizations and inquiries from their forms, or ask an admin to widen it for your role in Organization › Role & Permissions › CRM › Visibility." (the text uses "them" when more than one is limited) (`backend/app/modules/crm/routes/bulk_import.py:230`, `backend/app/modules/crm/routes/bulk_import.py:237`, `backend/app/core/visibility.py:308`).
3. The file is read with the limits of section 4.2 (`backend/app/modules/crm/routes/bulk_import.py:241`).
4. The server loads once: every live organization by lower-cased name, the set of their GSTINs and official emails, every contact grouped by organization, and every live inquiry that carries an import reference, keyed by organization and reference (`backend/app/modules/crm/routes/bulk_import.py:248`, `backend/app/modules/crm/routes/bulk_import.py:249`, `backend/app/modules/crm/routes/bulk_import.py:250`, `backend/app/modules/crm/routes/bulk_import.py:252`, `backend/app/modules/crm/routes/bulk_import.py:260`). These are held in memory and grown as rows create records, so a later row of the same file reuses an earlier row's organization, contact and inquiry.

### 5.2 One row

Every row runs inside its own savepoint. If any step of the row fails, the whole row is rolled back, including organization or contact changes it made earlier, and the row is reported with its number and reason. Valid rows stay (`backend/app/modules/crm/routes/bulk_import.py:43`, `backend/app/modules/crm/routes/bulk_import.py:290`, `backend/app/modules/crm/routes/bulk_import.py:678`, `backend/app/modules/crm/routes/bulk_import.py:696`). The in-memory lookups and the counters are undone too (`backend/app/modules/crm/routes/bulk_import.py:298`, `backend/app/modules/crm/routes/bulk_import.py:680`).

**Step 1: organization.**

New organization (name not found among live organizations):

1. `org_type` is required; `scope` is read and checked; the foreign tax ids are format-checked; a field that belongs to the other scope gives the message of the scope rules ("<label> (<key>) is only for ... organizations. ...") (`backend/app/modules/crm/routes/bulk_import.py:308`, `backend/app/modules/crm/routes/bulk_import.py:316`, `backend/app/modules/crm/services/org_scope.py:47`).
2. International with a `tax_vat_id`: the ID must not belong to another live International organization of the same country: "Tax / VAT ID '<id>' is already used by customer organization '<name>' in the same country" (`backend/app/modules/crm/routes/bulk_import.py:320`, `backend/app/modules/crm/routes/bulk_import.py:327`).
3. GSTIN format and "GST number '<gstin>' is already used by another customer organization"; official email format and "official email '<email>' is already used by another customer organization" (`backend/app/modules/crm/routes/bulk_import.py:328`, `backend/app/modules/crm/routes/bulk_import.py:330`, `backend/app/modules/crm/routes/bulk_import.py:333`).
4. The organization is created with a new code `ORG-<year>-<number>` and the importing user as creator (`backend/app/modules/crm/routes/bulk_import.py:334`, `backend/app/modules/crm/routes/bulk_import.py:349`, `backend/app/modules/crm/routes/bulk_import.py:350`).

Existing organization (name found):

1. The scope column is not used. The scope of the stored organization applies, and a value that belongs to the other scope is refused with the message prefixed "'<name>' is a <scope> organization: " (`backend/app/modules/crm/routes/bulk_import.py:374`, `backend/app/modules/crm/routes/bulk_import.py:377`).
2. A GSTIN or email that belongs to another organization is refused (`backend/app/modules/crm/routes/bulk_import.py:378`, `backend/app/modules/crm/routes/bulk_import.py:382`).
3. Every non-blank value of the row replaces the stored value, for `org_type`, `parent_org`, `railway_zone`, `division_workshop`, `address`, `country`, `state`, `city`, `pin_code`, `official_phone`, `website`, the tax ids, the GSTIN and the official email. Blank cells never clear anything (`backend/app/modules/crm/routes/bulk_import.py:385`, `backend/app/modules/crm/routes/bulk_import.py:403`).
4. When the row would change the stored organization, the importing user's Edit scope for Customer Organizations must cover it, otherwise the row is refused: "Organization '<name>' is outside your Edit scope for Customer Organizations, so the import can't change its address, GST or email — ask an admin to widen the Edit scope of your role (Organization › Role & Permissions › Data access), ask its owner to update it, or clear those columns in this row to import only the inquiry." A row that carries no organization change is not subject to this check (`backend/app/modules/crm/routes/bulk_import.py:389`, `backend/app/modules/crm/routes/bulk_import.py:397`).

**Step 2: contact** (only when `contact_mobile` or `contact_name` is filled).

1. The contact is looked up among the organization's contacts by mobile, or by name (case-insensitive) when no mobile is given (`backend/app/modules/crm/routes/bulk_import.py:436`, `backend/app/modules/crm/routes/bulk_import.py:438`).
2. Not found: `contact_name` is required; the email is validated and must be new for the organization; the contact is created with designation, mobile, email, department and the user as creator (`backend/app/modules/crm/routes/bulk_import.py:440`, `backend/app/modules/crm/routes/bulk_import.py:446`).
3. Found: only `contact_designation`, `contact_department` and `contact_email` are refreshed, and only with non-blank values. The name and the mobile of a found contact are never changed. Changing these needs the Edit scope on the organization: "Contact '<name>' belongs to '<organization>', which is outside your Edit scope for Customer Organizations, so the import can't change the contact's details — ask an admin to widen the Edit scope of your role (Organization › Role & Permissions › Data access), or clear the contact columns in this row." (`backend/app/modules/crm/routes/bulk_import.py:462`, `backend/app/modules/crm/routes/bulk_import.py:472`, `backend/app/modules/crm/routes/bulk_import.py:474`).

**Step 3: inquiry.** The key is the organization plus `inquiry_ref`.

- No stored inquiry with that key, or no reference on the row: a new inquiry is created. The inquiry has the organization, the contact of the row (if any), the import reference, the lead source (default "Bulk Import"), the priority, the other columns of section 4.3, and the user as creator. The status and the stage take the database defaults, "Lead" and "Requirement Received" (`backend/app/modules/crm/routes/bulk_import.py:518`, `backend/app/modules/crm/routes/bulk_import.py:529`, `backend/app/modules/crm/models/inquiry.py:53`, `backend/app/modules/crm/models/inquiry.py:54`).
- The inquiry number is `INQ-<YYYYMMDD>-<NNNN>`. The number starts from the count of all inquiries in the table (deleted ones included) plus one, and is raised by one on every attempt; on a clash it retries up to five times and then fails the row with "Could not allocate an inquiry ID after 5 attempts — please retry the import" (`backend/app/modules/crm/routes/bulk_import.py:270`, `backend/app/modules/crm/routes/bulk_import.py:527`, `backend/app/modules/crm/routes/bulk_import.py:530`, `backend/app/modules/crm/routes/bulk_import.py:548`).
- A stored inquiry from an earlier upload, first time the file touches it: it is updated in place with every non-blank value of the row, and the contact is re-linked when the row names one. The importing user's Edit scope for Inquiries & Tenders must cover the inquiry: "Inquiry <number> is outside your Edit scope for Inquiries & Tenders, so the import can't update it — ask an admin to widen the Edit scope of your role (Organization › Role & Permissions › Data access), or ask its owner to update it." (`backend/app/modules/crm/routes/bulk_import.py:556`, `backend/app/modules/crm/routes/bulk_import.py:562`, `backend/app/modules/crm/routes/bulk_import.py:574`, `backend/app/modules/crm/routes/bulk_import.py:578`).
- If the Customer Requirement text would change and the requirement is already with R&D, the row is refused: "Customer Requirement of <number> is already with R&D — use Change requirement on the inquiry (R&D tab) so R&D gets the change as a new revision; nothing in this row was imported." (`backend/app/modules/crm/routes/bulk_import.py:567`, `backend/app/modules/crm/routes/bulk_import.py:570`).
- A later row of the same file with the same reference ("more about the same inquiry"): a filled `product` is added as an additional product line, unless it equals the inquiry's main product or an existing additional line; the line takes the next sort order and carries product, category, specification and quantity. If the new line has a specification and the requirement is already with R&D, the row is refused: "Customer Requirement of <number> is already with R&D — a new product line with a specification can't be added by import. Use Change requirement on the inquiry (R&D tab); nothing in this row was imported." (`backend/app/modules/crm/routes/bulk_import.py:589`, `backend/app/modules/crm/routes/bulk_import.py:598`, `backend/app/modules/crm/routes/bulk_import.py:604`, `backend/app/modules/crm/routes/bulk_import.py:608`).

**Step 4: follow-up.** Created only when at least one `followup_*` column is filled. The follow-up belongs to the inquiry, carries the organization and the contact of the row, and has the date (today when blank), the next follow-up date, status (default "Open"), type (default "Follow-up"), remarks and action plan (`backend/app/modules/crm/routes/bulk_import.py:627`, `backend/app/modules/crm/routes/bulk_import.py:631`, `backend/app/modules/crm/routes/bulk_import.py:642`).

- Duplicate guard: no new follow-up is created when the inquiry already has one with the same date and the same remarks (`backend/app/modules/crm/routes/bulk_import.py:637`).
- The inquiry's running note "current status note" is set to the remarks of this follow-up when this follow-up is the latest by date on the inquiry (`backend/app/modules/crm/routes/bulk_import.py:667`, `backend/app/modules/crm/routes/bulk_import.py:671`).

### 5.3 After the last row

1. When anything was created or updated, one audit entry is written: entity type "organization", no entity id, action `bulk_imported`, summary "<user> bulk-imported/updated N new + N updated customer organization(s), N new + N updated contact(s), N new + N updated inquiry(ies), N additional product line(s) and N follow-up(s) from a CSV file." (`backend/app/modules/crm/routes/bulk_import.py:698`, `backend/app/modules/crm/routes/bulk_import.py:699`).
2. The transaction is committed once (`backend/app/modules/crm/routes/bulk_import.py:708`).
3. The answer carries `total_rows`, `organizations_created`, `organizations_updated`, `contacts_created`, `contacts_updated`, `inquiries_created`, `inquiries_updated`, `product_lines_added`, `followups_created`, `rows_skipped`, `errors` (the first 300, each with `row` and `message`) and `more_errors_not_shown` (`backend/app/modules/crm/routes/bulk_import.py:710`, `backend/app/modules/crm/routes/bulk_import.py:724`).

A rejected row appears only in the errors list. There is no error file to download.

## 6. What is created and what is not

| Created or changed | Detail | Source |
|---|---|---|
| Organizations | New rows with a code `ORG-<year>-<number>`, or updated fields | `backend/app/modules/crm/routes/bulk_import.py:349` |
| Contacts | New rows, or refreshed designation, department, email | `backend/app/modules/crm/routes/bulk_import.py:446` |
| Inquiries | New rows with number `INQ-<YYYYMMDD>-<NNNN>`, or updated fields | `backend/app/modules/crm/routes/bulk_import.py:529` |
| Additional product lines | Rows of the inquiry's extra products | `backend/app/modules/crm/routes/bulk_import.py:610` |
| Follow-ups | Rows of the inquiry's follow-up history | `backend/app/modules/crm/routes/bulk_import.py:642` |
| One audit entry | The summary above | `backend/app/modules/crm/routes/bulk_import.py:699` |

Not done by the import, although the single-record screens do them:

| Not done | Where the screen does it | Source |
|---|---|---|
| PAN and GST state code are not derived from the GSTIN | `apply_to_org` on the organization screen | `backend/app/modules/crm/routes/organizations.py:294`, `backend/app/modules/crm/routes/bulk_import.py:334` |
| No audit entry `created` per organization, no organization notification, no CRM Settings rule `organization_create` | organization create route | `backend/app/modules/crm/routes/organizations.py:302`, `backend/app/modules/crm/routes/organizations.py:303`, `backend/app/modules/crm/routes/organizations.py:314` |
| No inquiry audit entry, no stage log "Inquiry created", no notification, no `inquiry_create` rule, `inquiry_date` is left empty | inquiry create route | `backend/app/modules/crm/routes/inquiries.py:230`, `backend/app/modules/crm/routes/inquiries.py:251`, `backend/app/modules/crm/routes/inquiries.py:258`, `backend/app/modules/crm/routes/inquiries.py:261` (role event), `backend/app/modules/crm/routes/inquiries.py:269` (broadcast), `backend/app/modules/crm/routes/inquiries.py:277` (rule) |
| BD owner and sales engineer are stored as text only; the user ids are not set | inquiry create route (ids kept in step with names) | `backend/app/modules/crm/routes/bulk_import.py:503`, `backend/app/modules/crm/models/inquiry.py:50` |
| Domestic must be in India and International must not be: not checked | organization schema and route | `backend/app/modules/crm/schemas/organization.py:180`, `backend/app/modules/crm/schemas/organization.py:185` |
| Contact additional phones and emails, contact address | organization form | `backend/app/modules/crm/routes/bulk_import.py:446` |
| Credit limit, credit days, receivables ledger | Finance | `backend/app/modules/crm/routes/organizations.py:46` |

## 7. Who can do what

| Action | Permission | Data scope | Source |
|---|---|---|---|
| Download the template | `crm:organizations:import` | none | `backend/app/modules/crm/routes/bulk_import.py:206` |
| Run the import | `crm:organizations:import`; the role must not limit Organization Scope, Inquiry Status or Priority | creating records: none; changing an existing organization, contact or inquiry: the Edit scope (`can_change`) | `backend/app/modules/crm/routes/bulk_import.py:226`, `backend/app/modules/crm/routes/bulk_import.py:230`, `backend/app/modules/crm/routes/bulk_import.py:397`, `backend/app/modules/crm/routes/bulk_import.py:562` |

The Edit scope check is `can_change`, described in [organizations-and-customer-master.md](organizations-and-customer-master.md) (section 7.2). Imported records are owned by the importing user (`created_by_id`), which gives that user the "own" scope on them (`backend/app/modules/crm/routes/bulk_import.py:350`, `backend/app/modules/crm/routes/bulk_import.py:537`).

## 8. Duplicate handling (summary)

| Record | Matched by | Behaviour on a match | Source |
|---|---|---|---|
| Organization | Name, case-insensitive, live rows only | Reused; non-blank fields refreshed (needs the Edit scope) | `backend/app/modules/crm/routes/bulk_import.py:306`, `backend/app/modules/crm/routes/bulk_import.py:365` |
| GSTIN | Set of GSTINs of live organizations | The row is refused when it belongs to another organization | `backend/app/modules/crm/routes/bulk_import.py:329`, `backend/app/modules/crm/routes/bulk_import.py:379` |
| Official email | Set of official emails of live organizations | The row is refused when it belongs to another organization | `backend/app/modules/crm/routes/bulk_import.py:332`, `backend/app/modules/crm/routes/bulk_import.py:382` |
| Contact | Mobile inside the organization, or name when no mobile | Reused; designation, department, email refreshed | `backend/app/modules/crm/routes/bulk_import.py:437`, `backend/app/modules/crm/routes/bulk_import.py:459` |
| Inquiry | Organization plus `inquiry_ref`, including inquiries from earlier uploads | Updated in place (first touch), or extended with a product line or follow-up (later rows) | `backend/app/modules/crm/routes/bulk_import.py:260`, `backend/app/modules/crm/routes/bulk_import.py:497` |
| Additional product line | Same product name as the main product or an existing line | Skipped | `backend/app/modules/crm/routes/bulk_import.py:598` |
| Follow-up | Same inquiry, date and remarks | Skipped | `backend/app/modules/crm/routes/bulk_import.py:637` |
| Inquiry without a reference | Never matched | A new inquiry on every row and on every re-upload | `backend/app/modules/crm/routes/bulk_import.py:39`, `backend/app/modules/crm/routes/bulk_import.py:518` |

## 9. Not built or switched off

- There is no preview or dry-run: the import writes at once and commits at the end (`backend/app/modules/crm/routes/bulk_import.py:708`).
- There is no import of tenders, quotations, documents or Excel files; only CSV (`backend/app/modules/crm/routes/bulk_import.py:83`).
- There is no undo or batch id. The only trace is the single audit entry without an entity id and the `bulk_import_ref` stored on imported inquiries (`backend/app/modules/crm/models/inquiry.py:38`).

## Code observations

1. Every row creates an inquiry unless its `inquiry_ref` already points at a stored one. A row that carries only organization or contact data therefore also creates an inquiry with no product. There is no way to import organizations or contacts alone. The dialog does not say this (`backend/app/modules/crm/routes/bulk_import.py:518`, `backend/app/modules/crm/routes/bulk_import.py:529`).
2. Re-importing resets priority. On an update of a stored inquiry the code copies every value that is not empty, and `priority` is never empty because a blank maps to `standard`. A file with a blank priority column therefore sets a stored `urgent` inquiry back to `standard` on re-upload (`backend/app/modules/crm/routes/bulk_import.py:512`, `backend/app/modules/crm/routes/bulk_import.py:575`, `backend/app/core/priority.py:30`).
3. A GSTIN held by a deleted organization is not in the duplicate set, because the set is built from live rows only, while the database constraint covers all rows. The row then fails at the database and the raw database error text becomes the "Reason skipped" (`backend/app/modules/crm/routes/bulk_import.py:248`, `backend/app/modules/crm/routes/bulk_import.py:249`, `backend/app/modules/crm/models/organization.py:33`, `backend/app/modules/crm/routes/bulk_import.py:696`). The organization screen gives a clear message for this case (`backend/app/modules/crm/routes/organizations.py:228`).
4. An International organization with a blank country is saved with country "India", and the country is never checked against the scope. The Tax / VAT clash check also reads a blank country as India (`backend/app/modules/crm/routes/bulk_import.py:321`, `backend/app/modules/crm/routes/bulk_import.py:340`).
5. The import checks no Inquiries & Tenders permission. A user with only `crm:organizations:import` can create inquiries and follow-ups, which the Inquiries & Tenders tab would require Create for (`backend/app/modules/crm/routes/bulk_import.py:226`).
6. The dialog says "Only org_name is required". The code also requires `org_type` for a new organization, and `contact_name` for a new contact (`frontend/src/components/crm/CrmImportDialog.tsx:86`, `backend/app/modules/crm/routes/bulk_import.py:310`, `backend/app/modules/crm/routes/bulk_import.py:441`).
7. The dialog says "Safe to re-upload — existing records are updated, not duplicated". That holds only for organizations, contacts and inquiries that carry an `inquiry_ref`. Rows with a blank reference create a new inquiry each time (`frontend/src/components/crm/CrmImportDialog.tsx:86`, `backend/app/modules/crm/routes/bulk_import.py:39`).
8. The comment at the top of `CrmImportDialog` says "Admin only (the API checks)". The route checks the Import tick of the Organizations tab, not admin (`frontend/src/components/crm/CrmImportDialog.tsx:5`, `backend/app/modules/crm/routes/bulk_import.py:226`).
9. The template's own example rows do not match the lists of the screens: the organization type "Government" is not a listed type (the list has "Government Department"), and the railway zone "Northern" is not a listed zone (the list has "Northern Railway"). The import accepts both because it checks neither list (`backend/app/modules/crm/routes/bulk_import.py:156`, `frontend/src/components/crm/constants.ts:45`, `frontend/src/components/crm/constants.ts:4`).
10. On an update of an existing organization the alias map for `org_type` is not applied (it is applied only on create), so an old short name such as "Private" would be stored as typed (`backend/app/modules/crm/routes/bulk_import.py:308`, `backend/app/modules/crm/routes/bulk_import.py:403`).
11. The module comment says that only the first row of a file with organization details updates the organization and that later rows "just reuse it untouched". The code refreshes the organization on every row that carries a non-blank value that differs from the stored one (`backend/app/modules/crm/routes/bulk_import.py:10`, `backend/app/modules/crm/routes/bulk_import.py:385`).
12. The import's inquiry numbers start from the total number of inquiries, not from the highest number of the day. The single-inquiry screen starts each day at 0001 from the highest number of that date (`backend/app/modules/crm/routes/bulk_import.py:270`, `backend/app/core/sequential_id.py:26`, `backend/app/modules/crm/routes/inquiries.py:149`).
13. The default follow-up type "Follow-up" and status text are not checked against the lists used by the follow-up form (`Call`, `Email`, `Meet at Client/Site Office`, `Meet at Own Office`; `Open`, `Closed`, `Hold`) (`backend/app/modules/crm/routes/bulk_import.py:643`, `frontend/src/components/crm/constants.ts:31`, `frontend/src/components/crm/constants.ts:33`).
14. When the follow-up step succeeds and a later step of the same row fails, the counter `followups_created` is not reduced, while the other counters are (`backend/app/modules/crm/routes/bulk_import.py:657`, `backend/app/modules/crm/routes/bulk_import.py:682`).
15. The audit entry has no entity id, so the Audit Trail tab of an organization never shows it (`backend/app/modules/crm/routes/bulk_import.py:700`, `backend/app/modules/crm/routes/organizations.py:504`).

16. Comments in the route contradict the code. The header comment of the follow-up columns says "one is created for every single row", but a follow-up is created only when at least one `followup_*` column is filled. The comments on the organization, contact and inquiry columns say they are "ignored on later rows", but an existing organization or contact is refreshed on any row that carries a non-blank value that differs from the stored one (`backend/app/modules/crm/routes/bulk_import.py:142`, `backend/app/modules/crm/routes/bulk_import.py:132`, `backend/app/modules/crm/routes/bulk_import.py:135`, `backend/app/modules/crm/routes/bulk_import.py:137`, `backend/app/modules/crm/routes/bulk_import.py:631`, `backend/app/modules/crm/routes/bulk_import.py:385`, `backend/app/modules/crm/routes/bulk_import.py:477`).

## Open questions

1. Whether the import should create an inquiry for rows that carry organization or contact data only (observation 1).
2. Whether the Import tick should also require the Inquiries & Tenders Create tick (observation 5).
3. Whether a blank priority should leave a stored inquiry unchanged (observation 2).
4. Live state: who holds `crm:organizations:import` in the running system is not in the code.
