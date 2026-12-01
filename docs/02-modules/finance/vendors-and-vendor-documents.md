---
doc_id: ERP-MOD-FIN-005
title: Finance - Vendors and vendor documents
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance users, accounts payable team, approvers, procurement team, developers, administrators
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/vendors.py, backend/app/modules/accounts/models/vendor.py, backend/app/modules/accounts/models/vendor_document.py, backend/app/modules/accounts/models/vendor_catalog_item.py, backend/app/modules/accounts/schemas/vendor.py, backend/app/modules/accounts/services/vendor_referral.py, backend/app/modules/accounts/services/vendor_usage.py, backend/app/modules/accounts/services/msme.py, backend/app/modules/accounts/services/gst.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/services/vouchers.py, backend/app/modules/accounts/services/payment_runs.py, backend/app/core/features/accounts.py, backend/app/core/permission_registry.py, backend/app/core/events/security_alerts.py, backend/app/modules/p2p/routes/vendors.py, frontend/src/app/dashboard/finance/masters/page.tsx, frontend/src/lib/api.ts
---

# Finance - Vendors and vendor documents

This document covers the vendor master as Finance sees it: the vendor record, the fields that drive accounts payable, GSTIN and GST registration rules, the bank details and their two-person change control, the status values, the referral fields, deletion rules, and the two supporting tables (vendor documents and vendor catalog items). The same `vendors` table is also managed from Procurement. The Procurement side (vendor list, import, export, duplicates, documents, catalog screens) is described in [../p2p/vendors.md](../p2p/vendors.md) and is not repeated here.

Related documents: bills booked against a vendor are in [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md). Payments, payment runs and the MSME dues screen are in [payments-and-payment-runs.md](payments-and-payment-runs.md). Ledger roles such as the payables control account are in [general-ledger-and-accounts.md](general-ledger-and-accounts.md). GST rules for the whole module are in [gst-and-tax.md](gst-and-tax.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md), [approval types](../../03-reference/approval-types.md).

## 1. Place in the business flow

The vendor master is a shared master. Procurement picks vendors for RFQ slots and purchase orders from it, and Finance books vendor invoices and payments against it. The model comment states that the table is owned by Accounts and that the same master is managed from Procurement (`backend/app/modules/accounts/models/vendor.py:14`, `backend/app/modules/accounts/models/vendor.py:77`).

In the core business flow the vendor sits in the Store / Purchase step and the Finance step: Procurement creates and maintains the commercial record; Finance adds the tax, bank and posting data that decide how the vendor is paid. Because both modules write to one table, the rules that protect money (GSTIN uniqueness, bank-detail change approval, MSME checks) are placed in shared code so they apply from either screen:

- The GSTIN uniqueness rule is on the model, so every path that saves a vendor is covered (`backend/app/modules/accounts/models/vendor.py:95`).
- The referral rules are in one service used by both routers (`backend/app/modules/accounts/services/vendor_referral.py:1`).
- The tax cleaning and MSME check functions of the Finance router are imported by the Procurement router (`backend/app/modules/p2p/routes/vendors.py:33`).
- The "is the vendor used anywhere" test is shared by both delete routes (`backend/app/modules/accounts/services/vendor_usage.py:1`).

The vendor list endpoint of Finance is also the lookup used by Procurement pickers. Any of the apps `accounts`, `p2p` or `purchase` is enough to read it (`backend/app/modules/accounts/routes/vendors.py:205`, `backend/app/modules/accounts/routes/vendors.py:207`).

## 2. Screens

Finance exposes the vendor master as one sub-tab. There is no separate vendor detail page in Finance. The Procurement module has its own vendor list and a vendor detail page (see [../p2p/vendors.md](../p2p/vendors.md)).

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Masters > Vendors | `/dashboard/finance/masters` (sub-tab "Vendors") | Vendor list with search, create and edit sheet, delete, bank-change approval panel | `frontend/src/app/dashboard/finance/masters/page.tsx:44`, `frontend/src/app/dashboard/finance/masters/page.tsx:1147` |

The Masters page shows its nine sub-tabs on separate permission ticks; the Vendors sub-tab needs View on the Finance tab `vendors` (`frontend/src/app/dashboard/finance/masters/page.tsx:49`).

### 2.1 Vendors list

- Heading "Vendors". The "+ New Vendor" button shows only with Create on `vendors` (`frontend/src/app/dashboard/finance/masters/page.tsx:1329`).
- Search box "Code, name, GSTIN or city", filtered on the browser side over code, name, GSTIN and city (`frontend/src/app/dashboard/finance/masters/page.tsx:1199`, `frontend/src/app/dashboard/finance/masters/page.tsx:1481`).
- Columns: Code, Name, GST type, GSTIN, City / State, Payment days, Referred by, Created by, Status and an action column. A role can hide GST type, GSTIN, City / State, Payment days, Referred by and Created by through role visibility (`frontend/src/app/dashboard/finance/masters/page.tsx:1488`, `backend/app/core/features/accounts.py:164`). Code, Name and Status always show.
- A vendor with a waiting bank change shows a pill "Bank change pending" under its name (`frontend/src/app/dashboard/finance/masters/page.tsx:1500`).
- The Name cell is a link to the Procurement vendor page (signed record link to `/dashboard/p2p/vendors`) (`frontend/src/app/dashboard/finance/masters/page.tsx:1500`, `frontend/src/components/finance/RecordLink.tsx:20`, `frontend/src/components/finance/RecordLink.tsx:41`).
- Row actions: "Edit" (needs Edit on `vendors`) and "Delete" (needs the delete rule of section 12) (`frontend/src/app/dashboard/finance/masters/page.tsx:1510`, `frontend/src/app/dashboard/finance/masters/page.tsx:1511`).
- Empty texts: "No vendors yet — use + New Vendor." and "No vendors match the search — clear it to see all." (`frontend/src/app/dashboard/finance/masters/page.tsx:1496`).

### 2.2 Vendor form

The form opens as a sheet titled "New vendor" or "Edit vendor '<name>'" with the sub-title "Vendors are a sub-ledger: their bills post through the Sundry Creditors control account." Buttons are "Create Vendor" or "Save Changes" (`frontend/src/app/dashboard/finance/masters/page.tsx:1342`, `frontend/src/app/dashboard/finance/masters/page.tsx:1344`, `frontend/src/app/dashboard/finance/masters/page.tsx:1345`).

| Section | Fields | Source |
|---|---|---|
| Vendor | Code (required), Name (required), Status | `frontend/src/app/dashboard/finance/masters/page.tsx:1349` |
| GST & PAN | GST registration, GSTIN (marked required for Regular, Composition and SEZ), PAN. A hint says the GSTIN is checked and fills the PAN | `frontend/src/app/dashboard/finance/masters/page.tsx:1361`, `frontend/src/app/dashboard/finance/masters/page.tsx:1308` |
| Address | Address, City, State (place of supply, picked from the state list of the company setup), PIN (6 characters) | `frontend/src/app/dashboard/finance/masters/page.tsx:1381` |
| Contact | Contact name, Phone, Email (optional) | `frontend/src/app/dashboard/finance/masters/page.tsx:1393` |
| Referred by | Employee, External or Direct, with referrer details (required for a new vendor) | `frontend/src/app/dashboard/finance/masters/page.tsx:1400` |
| Record | Read-only line "Created by ... on ..." on an existing vendor | `frontend/src/app/dashboard/finance/masters/page.tsx:1405` |
| Bank details | Bank name, Account no., IFSC, Account holder, plus the pending-change panel. Shown only to a user who may view bank details | `frontend/src/app/dashboard/finance/masters/page.tsx:1409` |
| Terms & posting | Credit limit (₹), Payment days, Default expense ledger | `frontend/src/app/dashboard/finance/masters/page.tsx:1464` |

The front end checks only two things before saving: code and name must be filled ("Vendor code and name are required."), and the referral choice must be complete when it is required (`frontend/src/app/dashboard/finance/masters/page.tsx:1228`, `frontend/src/app/dashboard/finance/masters/page.tsx:1230`).

The following vendor fields exist in the record and the API, but the Finance form has no input for them: `early_payment_discount_pct`, `gl_reconciliation_account_id`, `website`, `terms_conditions`, `msme_category`, `udyam_number`, `msme_activity`, `msme_valid_from`. The submit payload of the form does not contain them (`frontend/src/app/dashboard/finance/masters/page.tsx:1234`). MSME fields are entered in Procurement (`backend/app/modules/p2p/routes/vendors.py:94`). See "Code observations".

### 2.3 Role visibility of the form and list

A role can narrow the vendor form and list under the visibility entry `accounts:vendors` (`backend/app/modules/accounts/routes/vendors.py:26`, `backend/app/core/features/accounts.py:142`).

| Item | Kind | Detail | Source |
|---|---|---|---|
| Vendor, GST & PAN, Referred by | Sections, locked (cannot be hidden) | The flag after the description is True for these three | `backend/app/core/features/accounts.py:147`, `backend/app/core/features/accounts.py:148`, `backend/app/core/features/accounts.py:151` |
| Address, Contact, Bank details, Terms & posting | Optional sections | May be hidden on screen. For bank details the note says the "Vendor bank details" feature decides whether numbers are sent at all | `backend/app/core/features/accounts.py:149`, `backend/app/core/features/accounts.py:150`, `backend/app/core/features/accounts.py:152`, `backend/app/core/features/accounts.py:154` |
| GST registration | Option list | Registration types a role may give a vendor. A value not allowed is also refused by the server | `backend/app/core/features/accounts.py:157` |
| Vendor status | Option list | Statuses a role may set. The text advises keeping Active allowed for roles that create vendors | `backend/app/core/features/accounts.py:160` |
| Vendors list columns | Table | GST type, GSTIN, City / State, Payment days, Referred by, Created by | `backend/app/core/features/accounts.py:164` |

Server enforcement: on create, `ensure_option_given` and `ensure_option_allowed` are applied to the GST registration type, and `ensure_option_allowed` to the status (`backend/app/modules/accounts/routes/vendors.py:236`, `backend/app/modules/accounts/routes/vendors.py:237`, `backend/app/modules/accounts/routes/vendors.py:238`). On update only a value that changes is checked, so an older vendor keeps a type or status that the role no longer offers (`backend/app/modules/accounts/routes/vendors.py:290`). The text on the form says "Vendors added from Procurement follow their own rules." (`backend/app/core/features/accounts.py:159`).

## 3. Data model

### 3.1 Vendor (`vendors`)

The table is `vendors` (`backend/app/modules/accounts/models/vendor.py:22`).

| Group | Fields | Notes | Source |
|---|---|---|---|
| Identity | `code` (30 characters, unique, required), `name` (200, required), `status` (default `active`) | Code is typed by the user in Finance | `backend/app/modules/accounts/models/vendor.py:25`, `backend/app/modules/accounts/models/vendor.py:26`, `backend/app/modules/accounts/models/vendor.py:65` |
| Tax | `gstin` (20), `pan` (15), `gst_registration_type` (default `regular`) | See section 4 | `backend/app/modules/accounts/models/vendor.py:27`, `backend/app/modules/accounts/models/vendor.py:28`, `backend/app/modules/accounts/models/vendor.py:31` |
| Address and contact | `address`, `city`, `state`, `pin_code`, `contact_name`, `contact_phone`, `contact_email`, `website` | State decides CGST/SGST versus IGST when there is no GSTIN | `backend/app/modules/accounts/models/vendor.py:32`, `backend/app/modules/accounts/models/vendor.py:81` |
| Live bank details | `bank_name`, `bank_account_no`, `ifsc_code`, `account_holder_name` | Hidden from users without the bank-details view | `backend/app/modules/accounts/models/vendor.py:40` |
| Pending bank change | `pending_bank_name`, `pending_bank_account_no`, `pending_ifsc_code`, `pending_account_holder_name`, `pending_bank_requested_by_id`, `pending_bank_requested_at` | All empty means no change is waiting | `backend/app/modules/accounts/models/vendor.py:50` |
| Bank change date | `bank_details_changed_at` | When the live details last changed; payment runs flag accounts changed within 7 days | `backend/app/modules/accounts/models/vendor.py:56`, `backend/app/modules/accounts/services/payment_runs.py:30` |
| Terms | `credit_limit`, `payment_days`, `early_payment_discount_pct`, `terms_conditions` | See "How the fields are used" below | `backend/app/modules/accounts/models/vendor.py:58`, `backend/app/modules/accounts/models/vendor.py:82` |
| Posting | `default_expense_gl_account_id`, `gl_reconciliation_account_id` | Both point to `gl_accounts` | `backend/app/modules/accounts/models/vendor.py:62`, `backend/app/modules/accounts/models/vendor.py:63` |
| MSME | `msme_category`, `udyam_number`, `msme_activity`, `msme_valid_from` | See section 8 | `backend/app/modules/accounts/models/vendor.py:72` |
| Referral | `referral_type`, `referred_by_user_id`, `referred_by_name`, `referred_by_phone` | See section 7 | `backend/app/modules/accounts/models/vendor.py:89` |
| Audit | `created_by_id` (set by the server, never taken from the client), timestamps from `TimestampMixin` | | `backend/app/modules/accounts/models/vendor.py:83`, `backend/app/modules/accounts/routes/vendors.py:241` |

The coded lists are `REFERRAL_TYPES` = employee, external, direct; `VENDOR_STATUSES` = active, inactive, blocked; `GST_REGISTRATION_TYPES` = regular, composition, unregistered, overseas, sez (`backend/app/modules/accounts/models/vendor.py:9`, `backend/app/modules/accounts/models/vendor.py:10`, `backend/app/modules/accounts/models/vendor.py:11`).

### 3.2 How the fields are used by accounts payable

| Field | Used by | Effect | Source |
|---|---|---|---|
| `status` = `blocked` | Vendor invoice creation, payment voucher creation and posting, payment runs | Blocks new bills, payments and run lines. Only `blocked` is tested by Finance; `inactive` is not | `backend/app/modules/accounts/service.py:731`, `backend/app/modules/accounts/services/vouchers.py:257`, `backend/app/modules/accounts/services/vouchers.py:363`, `backend/app/modules/accounts/services/payment_runs.py:111` |
| `gstin`, `state` | Vendor invoice creation | Place of the vendor decides interstate or intrastate GST. A vendor with neither stops the bill | `backend/app/modules/accounts/service.py:750`, `backend/app/modules/accounts/service.py:752` |
| `gst_registration_type` | Vendor invoice creation | Composition and unregistered vendors cannot carry GST input credit | `backend/app/modules/accounts/service.py:754`, `backend/app/modules/accounts/service.py:796` |
| `payment_days` | Vendor invoice creation | Default due date = invoice date + payment days (0 when blank) | `backend/app/modules/accounts/service.py:818` |
| `default_expense_gl_account_id` | Vendor invoice creation | Default ledger of a line that names none, else the purchase default ledger role | `backend/app/modules/accounts/service.py:760` |
| `gl_reconciliation_account_id` | Invoice posting, payment posting, write-off, advance adjustment | The payables control ledger of this vendor, else the `ap_control` ledger role | `backend/app/modules/accounts/service.py:886`, `backend/app/modules/accounts/services/vouchers.py:370`, `backend/app/modules/accounts/services/vouchers.py:489`, `backend/app/modules/accounts/services/vouchers.py:678` |
| `early_payment_discount_pct` | Payment run building | Flat discount on the pre-GST invoice amount when the run date is on or before the due date | `backend/app/modules/accounts/service.py:927`, `backend/app/modules/accounts/services/payment_runs.py:123` |
| `bank_*` fields | Payment run submit and bank file | Copied onto run lines at submit; the bank file is written from that copy | `backend/app/modules/accounts/services/payment_runs.py:346` |
| `contact_email` | Bank file | Written to the `email` column of the bank file | `backend/app/modules/accounts/services/payment_runs.py:392` |
| `credit_limit` | Nothing found | Stored and returned, but no AP code reads it | see "Code observations" |

## 4. GSTIN, PAN and GST registration rules

All rules below run in `_clean_tax_fields` before a vendor is saved from Finance, and also when the Procurement router calls the same function (`backend/app/modules/accounts/routes/vendors.py:29`, `backend/app/modules/p2p/routes/vendors.py:33`).

| Rule | Behaviour | Message | Source |
|---|---|---|---|
| GSTIN format | A non-blank GSTIN is trimmed, upper-cased and must match the 15-character GST pattern | "GSTIN '<typed value, untrimmed>' is not in the GST format — 15 characters: 2-digit state code, 10-character PAN, entity number, 'Z', check character (e.g. 27AAACP1234C1Z5)." | `backend/app/modules/accounts/services/gst.py:46`, `backend/app/modules/accounts/services/gst.py:48` |
| State code | The first two characters must be a known GST state code | "GSTIN '<value>' starts with '<xx>', which is not a GST state code." | `backend/app/modules/accounts/services/gst.py:52`, `backend/app/modules/accounts/services/gst.py:53` |
| Check digit | The last character must pass the GST check-digit test | "GSTIN '<value>' fails the GST check-digit test — it has a typo. Copy it again from the party's GST certificate." | `backend/app/modules/accounts/services/gst.py:54`, `backend/app/modules/accounts/services/gst.py:55` |
| Blank GSTIN | A blank value is stored as null (no error) | none | `backend/app/modules/accounts/services/gst.py:44` |
| PAN fill | If a GSTIN is given and the PAN is blank, the PAN is taken from characters 3 to 12 of the GSTIN | none | `backend/app/modules/accounts/routes/vendors.py:37`, `backend/app/modules/accounts/routes/vendors.py:38` |
| Registration type | Blank becomes `regular`. A value outside the five coded types is refused | "GST registration type must be one of: regular, composition, unregistered, overseas, sez." | `backend/app/modules/accounts/routes/vendors.py:40`, `backend/app/modules/accounts/routes/vendors.py:42` |
| Regular needs GSTIN | A `regular` vendor with a GSTIN key present in the payload and no value is refused | "A regular GST-registered vendor needs its GSTIN. If the vendor isn't registered, set the registration type to 'unregistered'." | `backend/app/modules/accounts/routes/vendors.py:43`, `backend/app/modules/accounts/routes/vendors.py:44` |
| Default type on create | When no type is sent: `regular` if a GSTIN is present, else `unregistered` | none | `backend/app/modules/accounts/routes/vendors.py:239`, `backend/app/modules/accounts/routes/vendors.py:240` |
| One GSTIN, one vendor | On insert, or when the GSTIN changes on update, the GSTIN (trimmed, upper-case) must not exist on another vendor. HTTP 409 | "GSTIN <value> is already on vendor <name> (<code>) — one GSTIN belongs to one vendor. Open that vendor instead, or correct the GSTIN if it was typed wrong." | `backend/app/modules/accounts/models/vendor.py:105`, `backend/app/modules/accounts/models/vendor.py:116`, `backend/app/modules/accounts/models/vendor.py:122`, `backend/app/modules/accounts/models/vendor.py:127` |

Notes on the uniqueness rule:

- It is an ORM event on the `Vendor` model, not a database constraint. A vendor that already shares its GSTIN with another (data from before the rule) can still be edited, because only a new or changed GSTIN is checked (`backend/app/modules/accounts/models/vendor.py:95`). The same PAN may be used on several vendors; nothing checks PAN.
- The comparison is `upper(trim(gstin))` (`backend/app/modules/accounts/models/vendor.py:110`).

How the registration type is used when a bill is booked is in [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md). The front end shows the hint "Input credit is claimable only from regular-registered suppliers; composition and unregistered vendors charge no GST you can take credit for." (`frontend/src/app/dashboard/finance/masters/page.tsx:1376`).

## 5. Bank details and their change control

The bank account of a vendor is the most sensitive field of the record. The code applies three controls: view permission, a two-person approval of every change after the first entry, and a frozen copy on payment runs.

### 5.1 Who can see and enter bank details

| Action | Control | Source |
|---|---|---|
| See bank fields | The four bank fields are blanked in every vendor response unless the user is an admin or holds Vendors > Bank details > View. A caller with no user gets blanks (fail closed) | `backend/app/modules/accounts/routes/vendors.py:71`, `backend/app/modules/accounts/routes/vendors.py:78`, `backend/app/modules/accounts/routes/vendors.py:183`, `backend/app/modules/accounts/routes/vendors.py:184` |
| Enter bank details on a new vendor | Needs the feature `accounts:vendors.bank_details` action create | `backend/app/modules/accounts/routes/vendors.py:137` |
| Change bank details of an existing vendor | Needs the feature action edit | `backend/app/modules/accounts/routes/vendors.py:137` |
| Approve or reject a change | Needs the explicit grant Vendors > Bank details > Edit through a role or an extra permission; being an admin is not enough | `backend/app/modules/accounts/routes/vendors.py:119`, `backend/app/modules/accounts/routes/vendors.py:123` |

The feature "Vendor bank details" (id `bank_details`, a section) has the actions view, create and edit. Its description reads: "See, enter and change a vendor's bank name, account number, IFSC and account holder. Changing them is a classic payment-fraud route, so grant edit carefully." (`backend/app/core/features/accounts.py:110`, `backend/app/core/features/accounts.py:112`, `backend/app/core/features/accounts.py:114`).

A user who cannot see the bank fields is sent blanks. When such a user saves the vendor, the bank fields are dropped from the update, so blanks are not read as a request to clear the account (`backend/app/modules/accounts/routes/vendors.py:271`, `backend/app/modules/accounts/routes/vendors.py:273`, `backend/app/modules/accounts/routes/vendors.py:274`).

### 5.2 Entering and changing bank details

The route `PATCH /accounts/vendors/{id}` treats a bank field as changed only when its trimmed value differs from the live value; re-sending unchanged values is not a change (`backend/app/modules/accounts/routes/vendors.py:126`, `backend/app/modules/accounts/routes/vendors.py:129`).

| Case | Result | Source |
|---|---|---|
| New vendor created with bank details (POST) | Bank details go live at once and `bank_details_changed_at` is set. A security alert is raised ("New vendor <name> added with bank details") | `backend/app/modules/accounts/routes/vendors.py:231`, `backend/app/modules/accounts/routes/vendors.py:233`, `backend/app/modules/accounts/routes/vendors.py:250` |
| First bank entry on an existing vendor with no live bank details, no pending change and no posted or held payment | Applied at once, `bank_details_changed_at` set, alert "Bank details entered for vendor <name>" | `backend/app/modules/accounts/routes/vendors.py:140`, `backend/app/modules/accounts/routes/vendors.py:144`, `backend/app/modules/accounts/routes/vendors.py:149`, `backend/app/modules/accounts/routes/vendors.py:284`, `backend/app/modules/accounts/routes/vendors.py:315` |
| Any later change, or a first entry on a vendor that already has a payment with status `posted` or `pending_approval` | Held in the `pending_*` columns. The live columns and every payment keep using the approved account. Audit action `bank_change_requested`, alert "Bank change asked for vendor <name>" | `backend/app/modules/accounts/routes/vendors.py:146`, `backend/app/modules/accounts/routes/vendors.py:156`, `backend/app/modules/accounts/routes/vendors.py:306`, `backend/app/modules/accounts/routes/vendors.py:319` |
| Second change by the same user while one is pending | Merged over the pending values; the request time is refreshed | `backend/app/modules/accounts/routes/vendors.py:165`, `backend/app/modules/accounts/routes/vendors.py:166`, `backend/app/modules/accounts/routes/vendors.py:171` |
| A change by another user while one is pending | Refused with HTTP 409 | "A bank-detail change for <vendor> requested by <name> is already waiting for approval. Approve or reject it first (Finance > Vendors), then enter your change." | `backend/app/modules/accounts/routes/vendors.py:159`, `backend/app/modules/accounts/routes/vendors.py:161`, `backend/app/modules/accounts/routes/vendors.py:163` |

When a bank change is pending the form shows a message after saving: title "Bank change waiting for approval" and the text "The other details of '<vendor>' are saved, but the new bank details are NOT live yet. A second person with Vendors › Bank details › Edit must approve them (open the vendor and use Approve change). Until then payments still go to the old account, and payment runs for this vendor cannot be sent for approval." (`frontend/src/app/dashboard/finance/masters/page.tsx:1254`, `frontend/src/app/dashboard/finance/masters/page.tsx:1256`, `frontend/src/app/dashboard/finance/masters/page.tsx:1257`).

The vendor is locked with `SELECT ... FOR UPDATE` while a bank change is requested, so a request and an approval cannot interleave (`backend/app/modules/accounts/routes/vendors.py:275`, `backend/app/modules/accounts/routes/vendors.py:276`, `backend/app/modules/accounts/routes/vendors.py:326`).

### 5.3 Approving, rejecting and withdrawing

Both decision routes require View on the `vendors` tab and then run their own checks (`backend/app/modules/accounts/routes/vendors.py:338`, `backend/app/modules/accounts/routes/vendors.py:381`).

| Route | Method and path | Rule | Source |
|---|---|---|---|
| Approve | `POST /accounts/vendors/{vendor_id}/bank-change/approve` | There must be a pending change. The approver must not be the requester. The approver must hold the Edit grant. The approver must carry back the `pending_version` they saw. On success the pending values replace the live ones, `pending_*` is cleared and `bank_details_changed_at` is set to now | `backend/app/modules/accounts/routes/vendors.py:333`, `backend/app/modules/accounts/routes/vendors.py:343`, `backend/app/modules/accounts/routes/vendors.py:346`, `backend/app/modules/accounts/routes/vendors.py:350`, `backend/app/modules/accounts/routes/vendors.py:354`, `backend/app/modules/accounts/routes/vendors.py:356`, `backend/app/modules/accounts/routes/vendors.py:362` |
| Reject or withdraw | `POST /accounts/vendors/{vendor_id}/bank-change/reject` | The requester can withdraw their own request without a reason. Anyone else needs the Edit grant, a reason and the seen `pending_version`. The pending values are discarded and the live details stay | `backend/app/modules/accounts/routes/vendors.py:376`, `backend/app/modules/accounts/routes/vendors.py:389`, `backend/app/modules/accounts/routes/vendors.py:391`, `backend/app/modules/accounts/routes/vendors.py:401` |

Messages that block a user (all exact):

| Situation | Status | Message | Source |
|---|---|---|---|
| Nothing pending | 409 | "<vendor> has no bank-detail change waiting for approval - it may already have been approved or rejected. Refresh the vendor." | `backend/app/modules/accounts/routes/vendors.py:344`, `backend/app/modules/accounts/routes/vendors.py:387` |
| Approver is the requester | 403 | "You asked for this bank-detail change, so you can't approve it yourself - another user with Vendors > Bank details > Edit must (four-eyes). You can reject it to withdraw it." | `backend/app/modules/accounts/routes/vendors.py:347` |
| Approver lacks the explicit grant | 403 | "Approving a vendor bank-detail change needs Vendors > Bank details > Edit given to you through a role or extra permission (Organization > Role & Permissions). Being an admin does not approve it by itself." | `backend/app/modules/accounts/routes/vendors.py:351` |
| Rejecter lacks the explicit grant | 403 | "Rejecting a vendor bank-detail change needs Vendors > Bank details > Edit given to you through a role or extra permission (Organization > Role & Permissions). Being an admin does not reject it by itself." | `backend/app/modules/accounts/routes/vendors.py:393` |
| Reject without a reason | 422 | "Write the reason you reject this bank-detail change - the person who asked needs it to correct the details." | `backend/app/modules/accounts/routes/vendors.py:397` |
| No version sent | 409 | "Open <vendor> again and check the pending bank details before you <approve or reject> them - this request did not say which version of the change you reviewed." | `backend/app/modules/accounts/routes/vendors.py:112` |
| Change edited after the approver opened it | 409 | "The pending bank change was edited after you opened it - reload and check the new account before you <approve or reject> it." | `backend/app/modules/accounts/routes/vendors.py:114` |

The `pending_version` is the first 24 hexadecimal characters of a SHA-256 over the requester id, the request time and the four pending values. It is returned in the vendor response only to a user who may view bank details (`backend/app/modules/accounts/routes/vendors.py:98`, `backend/app/modules/accounts/routes/vendors.py:106`, `backend/app/modules/accounts/routes/vendors.py:196`).

The pending account number is returned only as `pending_bank_account_masked`, which is four bullet characters followed by the last four digits (`backend/app/modules/accounts/routes/vendors.py:81`, `backend/app/modules/accounts/routes/vendors.py:86`, `backend/app/modules/accounts/routes/vendors.py:190`). The live account number is returned in full to users who may view bank details.

### 5.4 Screen behaviour

When a change is pending, the Bank details section shows a panel "Bank change waiting for approval" with the new masked account, IFSC, bank, holder, who asked and when. The panel offers "Withdraw request" to the requester, or "Approve change" and "Reject" to others. The approve and reject buttons are disabled unless the user's permission list contains `accounts:vendors.bank_details:edit` (`frontend/src/app/dashboard/finance/masters/page.tsx:1412`, `frontend/src/app/dashboard/finance/masters/page.tsx:1415`, `frontend/src/app/dashboard/finance/masters/page.tsx:1418`, `frontend/src/app/dashboard/finance/masters/page.tsx:1430`, `frontend/src/app/dashboard/finance/masters/page.tsx:1434`, `frontend/src/app/dashboard/finance/masters/page.tsx:1437`).

Dialogs: approve is a confirmation "Approve this bank change?" with the text "Payments to '<vendor>' will go to <bank>, a/c <masked>, IFSC <ifsc>. Check the new details with the vendor first." and the button "Approve change"; reject is a prompt "Reject this bank change?" that requires a reason with the button "Reject change"; withdraw is "Withdraw your bank change request?" with the button "Withdraw request" (`frontend/src/app/dashboard/finance/masters/page.tsx:1332`, `frontend/src/app/dashboard/finance/masters/page.tsx:1335`, `frontend/src/app/dashboard/finance/masters/page.tsx:1337`).

After approval the screen shows "Bank change approved" with the text "The new bank details of '<vendor>' are now live and will be used for payments. They stay flagged as recently changed for 7 days on payment runs." (`frontend/src/app/dashboard/finance/masters/page.tsx:1286`, `frontend/src/app/dashboard/finance/masters/page.tsx:1287`, `frontend/src/app/dashboard/finance/masters/page.tsx:1145`). For a vendor whose live bank details changed less than 7 days ago and has no pending change, the form shows "Bank details changed on <date>. Confirm with the vendor before large payments." (`frontend/src/app/dashboard/finance/masters/page.tsx:1445`).

### 5.5 Effect on payments

- A vendor with a pending change cannot be in a payment run that is sent for approval (`backend/app/modules/accounts/services/payment_runs.py:311`).
- On submit, each included vendor's live bank details are copied to the run lines; execution and the bank file use that copy only (`backend/app/modules/accounts/services/payment_runs.py:346`, `backend/app/modules/accounts/services/payment_runs.py:368`).
- Execution is refused if the vendor's live account or IFSC no longer equals the copy (`backend/app/modules/accounts/services/payment_runs.py:207`).

The full run behaviour is in [payments-and-payment-runs.md](payments-and-payment-runs.md).

### 5.6 Security alerts and audit

Every first entry, request, approval, rejection and withdrawal raises the direct notification `security_vendor_bank` ("Security alert: vendor bank details") to the portal admin and every Partner, on bell and Teams. The text carries names and field names only, never the account number (`backend/app/core/events/security_alerts.py:31`, `backend/app/core/events/security_alerts.py:35`, `backend/app/core/events/security_alerts.py:48`, `backend/app/core/events/security_alerts.py:51`).

Audit actions written on the vendor: `created`, `updated`, `bank_change_requested`, `bank_change_approved`, `bank_change_withdrawn`, `bank_change_rejected` and `deleted`. Updates log field names only; the account number never enters the log (`backend/app/modules/accounts/routes/vendors.py:245`, `backend/app/modules/accounts/routes/vendors.py:301`, `backend/app/modules/accounts/routes/vendors.py:306`, `backend/app/modules/accounts/routes/vendors.py:364`, `backend/app/modules/accounts/routes/vendors.py:406`, `backend/app/modules/accounts/routes/vendors.py:436`).

## 6. Vendor status and lifecycle

### 6.1 Status values

| Value | Label | Meaning in code | Source |
|---|---|---|---|
| `active` | Active | Default. Usable everywhere | `backend/app/modules/accounts/models/vendor.py:65`, `backend/app/core/features/accounts.py:135` |
| `inactive` | Inactive | Stored. Finance does not test it; no Finance bill, payment or run check refers to it. The Procurement side treats a vendor that is not active as not selectable for quotes and POs | `backend/app/modules/accounts/service.py:731`, `backend/app/modules/p2p/routes/rfq.py:732`, `backend/app/modules/p2p/routes/mm_quotations.py:91` |
| `blocked` | Blocked | Finance refuses new bills, payments and run lines for the vendor | `backend/app/modules/accounts/service.py:731`, `backend/app/modules/accounts/services/vouchers.py:257`, `backend/app/modules/accounts/services/payment_runs.py:111` |

The vendor has no workflow. Status is a plain field changed by an editor. There is no approval for blocking or unblocking in the Finance route. The Procurement edit route has a rule about who may unblock a vendor (`backend/app/modules/p2p/routes/vendors.py:395`); it is described in [../p2p/vendors.md](../p2p/vendors.md).

### 6.2 What `blocked` stops

| Where | Message | Source |
|---|---|---|
| Booking a vendor invoice | "Vendor '<name>' is blocked — unblock it under Finance > Masters > Vendors before booking its bills." | `backend/app/modules/accounts/service.py:732` |
| Recording a vendor payment | "Vendor '<name>' is blocked — payments to it are stopped. Unblock it under Finance > Masters > Vendors first." | `backend/app/modules/accounts/services/vouchers.py:258` |
| Posting a held payment | "Vendor '<name>' was blocked after this payment was recorded — unblock it under Finance > Masters > Vendors, or reject the payment." | `backend/app/modules/accounts/services/vouchers.py:364` |
| Building a payment run | The line is added but excluded with the reason "Vendor is blocked" | `backend/app/modules/accounts/services/payment_runs.py:111`, `backend/app/modules/accounts/services/payment_runs.py:112` |
| Including a run line again | "Vendor '<name>' is blocked — unblock it under Finance > Masters > Vendors first." | `backend/app/modules/accounts/services/payment_runs.py:164` |

Screens also filter: the purchase invoice form lists only vendors that are not blocked, the voucher form lists vendors that are not blocked for a vendor payment, and a vendor picker in another Masters section uses `status !== 'inactive'` (`frontend/src/app/dashboard/finance/purchase/page.tsx:490`, `frontend/src/app/dashboard/finance/payments/page.tsx:277`, `frontend/src/app/dashboard/finance/masters/page.tsx:1784`).

### 6.3 Validation of the status value

The Finance create and update routes do not check that `status` is one of the three coded values; only the role visibility check applies when a role restricts the list (`backend/app/modules/accounts/routes/vendors.py:238`, `backend/app/modules/accounts/routes/vendors.py:291`). The Procurement route does check it ("Status must be one of: active, inactive, blocked.") (`backend/app/modules/p2p/routes/vendors.py:183`, `backend/app/modules/p2p/routes/vendors.py:184`). See "Code observations".

## 7. Referred by

The "Referred by" fields record who brought the vendor to the company. The rules are in `clean_referral`, which both routers call (`backend/app/modules/accounts/services/vendor_referral.py:25`).

| referral_type | Required fields | Cleared fields | Source |
|---|---|---|---|
| `employee` | `referred_by_user_id` of an existing active user (an inactive user is accepted only if it is already the saved referrer) | name, phone | `backend/app/modules/accounts/services/vendor_referral.py:49`, `backend/app/modules/accounts/services/vendor_referral.py:53`, `backend/app/modules/accounts/services/vendor_referral.py:55` |
| `external` | `referred_by_name` (person or company), phone optional | user id | `backend/app/modules/accounts/services/vendor_referral.py:56`, `backend/app/modules/accounts/services/vendor_referral.py:59` |
| `direct` | none (nobody referred; an explicit answer) | user id, name, phone | `backend/app/modules/accounts/services/vendor_referral.py:60`, `backend/app/modules/accounts/services/vendor_referral.py:61` |
| none (NULL) | none. Vendors added before the field existed | all four | `backend/app/modules/accounts/services/vendor_referral.py:9`, `backend/app/modules/accounts/services/vendor_referral.py:45` |

Validation messages (HTTP 422), exact:

- "'Referred by' can't be cleared once set — choose 'Direct (no referral)' if nobody referred this vendor." (`backend/app/modules/accounts/services/vendor_referral.py:42`)
- "Choose how the vendor was referred (Employee, External or Direct) before giving the referrer's details." (`backend/app/modules/accounts/services/vendor_referral.py:44`)
- "'Referred by' type must be one of: employee, external, direct." (`backend/app/modules/accounts/services/vendor_referral.py:48`)
- "Pick the employee who referred this vendor, or choose 'External' / 'Direct'." (`backend/app/modules/accounts/services/vendor_referral.py:51`)
- "The employee you picked as referrer doesn't exist or is inactive — pick them again from the list." (`backend/app/modules/accounts/services/vendor_referral.py:54`)
- "Enter the name (person or company) who referred this vendor, or choose 'Employee' / 'Direct'." (`backend/app/modules/accounts/services/vendor_referral.py:58`)

Display labels: Employee, External, "Direct (no referral)"; a deleted employee shows "Former employee" (`backend/app/modules/accounts/services/vendor_referral.py:18`, `backend/app/modules/accounts/services/vendor_referral.py:81`). The vendor response carries `created_by_name`, `referred_by_user_name` and `referred_by_label` (`backend/app/modules/accounts/schemas/vendor.py:115`, `backend/app/modules/accounts/schemas/vendor.py:118`, `backend/app/modules/accounts/schemas/vendor.py:121`).

"Required for a new vendor" is enforced only by the Finance form. The server accepts a vendor created with no referral fields at all (`backend/app/modules/accounts/services/vendor_referral.py:29`, `backend/app/modules/accounts/services/vendor_referral.py:40`, `frontend/src/app/dashboard/finance/masters/page.tsx:1230`).

## 8. MSME fields on the vendor

The four MSME fields are validated by `clean_msme_fields` and `check_vendor` during every Finance and Procurement save. The reporting that uses them (dues alerts and the 43B(h) statement) is in [payments-and-payment-runs.md](payments-and-payment-runs.md).

| Rule | Message (HTTP 422) | Source |
|---|---|---|
| Udyam number is trimmed, upper-cased, spaces removed and must match `UDYAM-XX-00-0000000` | "Udyam registration number '<value>' is not in the Udyam format UDYAM-XX-00-0000000 (state letters, district code, 7 digits) — copy it from the Udyam certificate." | `backend/app/modules/accounts/services/msme.py:29`, `backend/app/modules/accounts/services/msme.py:36`, `backend/app/modules/accounts/services/msme.py:38` |
| Category is micro, small or medium, or blank. The words none, no and not_msme become blank | "MSME category must be micro, small or medium (or blank when the vendor is not an MSME)." | `backend/app/modules/accounts/services/msme.py:41`, `backend/app/modules/accounts/services/msme.py:46` |
| Activity is manufacturing, services or trader, or blank | "MSME activity must be manufacturing, services or trader." | `backend/app/modules/accounts/services/msme.py:48`, `backend/app/modules/accounts/services/msme.py:51` |
| An MSME category needs an Udyam number | "A <category> enterprise needs its Udyam registration number — the MSMED Act protection applies only to a registered enterprise. Enter it from the vendor's Udyam certificate." | `backend/app/modules/accounts/services/msme.py:58`, `backend/app/modules/accounts/services/msme.py:59` |
| An MSME vendor's payment days may not exceed 45 | "Payment terms of <n> days aren't allowed for an MSME supplier — the MSMED Act caps the credit period at 45 days from acceptance. Set payment days to 45 or less." | `backend/app/modules/accounts/services/msme.py:27`, `backend/app/modules/accounts/services/msme.py:61`, `backend/app/modules/accounts/services/msme.py:62` |

The MSME check runs after the vendor object is built, both on create and on update, so a Finance user who edits payment days of an MSME vendor can be refused by it even though the Finance form has no MSME inputs (`backend/app/modules/accounts/routes/vendors.py:242`, `backend/app/modules/accounts/routes/vendors.py:299`).

## 9. Vendor documents

The table `vendor_documents` keeps files attached to a vendor. The model comment says they are stored in SharePoint like every other upload (`backend/app/modules/accounts/models/vendor_document.py:20`, `backend/app/modules/accounts/models/vendor_document.py:24`).

| Field | Notes | Source |
|---|---|---|
| `vendor_id` | Foreign key to `vendors`, `ON DELETE CASCADE`, indexed | `backend/app/modules/accounts/models/vendor_document.py:27` |
| `doc_type` | Default `other`. One of the fixed types below | `backend/app/modules/accounts/models/vendor_document.py:28` |
| `file_name`, `sharepoint_path`, `sharepoint_url`, `file_size`, `mime_type` | File metadata | `backend/app/modules/accounts/models/vendor_document.py:29` |
| `uploaded_by_id`, `uploaded_by_name` | Who uploaded | `backend/app/modules/accounts/models/vendor_document.py:34` |

Document types are fixed in code and cannot be customised: `catalog` = "Catalog / price list"; `gst_certificate` = "GST certificate"; `pan` = "PAN card"; `msme` = "MSME / Udyam certificate"; `cancelled_cheque` = "Cancelled cheque"; `bank_proof` = "Bank letter / passbook copy"; `iso` = "ISO / quality certificate"; `other` = "Other" (`backend/app/modules/accounts/models/vendor_document.py:7`, `backend/app/modules/accounts/models/vendor_document.py:8`).

There are no Finance routes for vendor documents. The upload, list, download and delete routes are in the Procurement router: `GET /p2p/vendors/{vendor_id}/documents`, `POST /p2p/vendors/{vendor_id}/documents`, `GET /p2p/vendors/{vendor_id}/documents/{doc_id}/content` and `DELETE /p2p/vendors/{vendor_id}/documents/{doc_id}` (`backend/app/modules/p2p/routes/vendors.py:486`, `backend/app/modules/p2p/routes/vendors.py:493`, `backend/app/modules/p2p/routes/vendors.py:528`, `backend/app/modules/p2p/routes/vendors.py:541`). Their behaviour is in [../p2p/vendors.md](../p2p/vendors.md). Other Procurement code reads the same table to check which papers a vendor has before an order is handed to Accounts (`backend/app/modules/p2p/rfq_handoff.py:419`, `backend/app/modules/p2p/rfq_handoff.py:434`). Documents of a vendor are deleted with the vendor row (cascade); they do not block a vendor delete (`backend/app/modules/accounts/services/vendor_usage.py:6`).

Finance has a separate attachment mechanism for supporting documents on bills and vouchers (see the two sibling documents). It does not use `vendor_documents`.

## 10. Vendor catalog items

The table `vendor_catalog_items` holds one item that a vendor sells, with price, unit, specification and lead time. It is typed in or imported from the vendor's sheet in Procurement and is used to choose vendors for an RFQ (`backend/app/modules/accounts/models/vendor_catalog_item.py:10`, `backend/app/modules/accounts/models/vendor_catalog_item.py:15`).

| Field | Notes | Source |
|---|---|---|
| `vendor_id` | `ON DELETE CASCADE`, indexed | `backend/app/modules/accounts/models/vendor_catalog_item.py:18` |
| `item_name` (required), `part_code`, `make`, `unit`, `unit_price`, `currency` (default `INR`), `dimensions`, `technical_spec`, `lead_time_days`, `remarks` | Commercial data | `backend/app/modules/accounts/models/vendor_catalog_item.py:19` |
| `is_active` | Default true | `backend/app/modules/accounts/models/vendor_catalog_item.py:29` |
| `store_item_id` | Link to the Item Master. A line linked to an item is the vendor-and-item price record; PO prices default from it by vendor and item id, never by name | `backend/app/modules/accounts/models/vendor_catalog_item.py:30`, `backend/app/modules/accounts/models/vendor_catalog_item.py:35` |
| `min_order_qty`, `valid_from`, `valid_to` | Vendor terms | `backend/app/modules/accounts/models/vendor_catalog_item.py:36` |
| `last_po_id`, `last_po_number`, `last_po_date`, `last_po_price` | Updated when a PO line for the vendor and item is approved (Procurement code) | `backend/app/modules/accounts/models/vendor_catalog_item.py:39` |

The catalog routes are `GET`, `POST`, `PATCH` and `DELETE` on `/p2p/vendors/{vendor_id}/catalog`, plus template, import and export (`backend/app/modules/p2p/routes/vendors.py:600`, `backend/app/modules/p2p/routes/vendors.py:608`, `backend/app/modules/p2p/routes/vendors.py:620`, `backend/app/modules/p2p/routes/vendors.py:634`, `backend/app/modules/p2p/routes/vendors.py:652`, `backend/app/modules/p2p/routes/vendors.py:660`, `backend/app/modules/p2p/routes/vendors.py:702`). Finance does not read the catalog. Prices and price records are described in [../p2p/pricing-and-price-records.md](../p2p/pricing-and-price-records.md).

## 11. Routes

All Finance vendor routes are under the prefix `/accounts/vendors` (`backend/app/modules/accounts/routes/vendors.py:22`). Paths below are relative to the API root `/api/v1` (`backend/app/main.py:807`). The generated list is in [Finance API](../../03-reference/api/accounts.md).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/vendors` | App access to any of `accounts`, `p2p`, `purchase` | List vendors, ordered by code then id. Query: `status` (exact), `search` (code or name, case-insensitive, LIKE characters escaped). No row limit | `backend/app/modules/accounts/routes/vendors.py:200`, `backend/app/modules/accounts/routes/vendors.py:207`, `backend/app/modules/accounts/routes/vendors.py:213`, `backend/app/modules/accounts/routes/vendors.py:215` |
| `POST /accounts/vendors` | Tab `vendors` action create | Create. 409 "Vendor code '<code>' already exists" on duplicate code | `backend/app/modules/accounts/routes/vendors.py:220`, `backend/app/modules/accounts/routes/vendors.py:224`, `backend/app/modules/accounts/routes/vendors.py:227` |
| `PATCH /accounts/vendors/{vendor_id}` | Tab `vendors` action edit | Update. 404 "Vendor not found". 409 on duplicate code | `backend/app/modules/accounts/routes/vendors.py:257`, `backend/app/modules/accounts/routes/vendors.py:262`, `backend/app/modules/accounts/routes/vendors.py:266`, `backend/app/modules/accounts/routes/vendors.py:269` |
| `POST /accounts/vendors/{vendor_id}/bank-change/approve` | Tab `vendors` view plus the Edit grant of the bank-details feature | Approve a pending bank change | `backend/app/modules/accounts/routes/vendors.py:333`, `backend/app/modules/accounts/routes/vendors.py:338` |
| `POST /accounts/vendors/{vendor_id}/bank-change/reject` | Tab `vendors` view, and for a non-requester the Edit grant | Reject or withdraw | `backend/app/modules/accounts/routes/vendors.py:376`, `backend/app/modules/accounts/routes/vendors.py:381` |
| `DELETE /accounts/vendors/{vendor_id}` | Tab `vendors` view, then the company delete rule | Delete | `backend/app/modules/accounts/routes/vendors.py:420`, `backend/app/modules/accounts/routes/vendors.py:424`, `backend/app/modules/accounts/routes/vendors.py:429` |

The Finance router has no export, import or detail route. The Excel export, import, duplicate finder and per-vendor detail are Procurement routes (`backend/app/modules/p2p/routes/vendors.py:294`, `backend/app/modules/p2p/routes/vendors.py:340`, `backend/app/modules/p2p/routes/vendors.py:381`).

On update, the code of a vendor may be changed to another unused code. Changing it does not alter documents that already named the vendor, because they hold the vendor id (`backend/app/modules/accounts/routes/vendors.py:267`).

## 12. Who can do what

| Action | Permission key | Data scope | Source |
|---|---|---|---|
| Read the vendor list | App access `accounts`, `p2p` or `purchase` | None. Masters are not data-scoped | `backend/app/modules/accounts/routes/vendors.py:207`, `backend/app/modules/accounts/access.py:10` |
| See bank details | `accounts:vendors.bank_details:view`, or admin | None | `backend/app/modules/accounts/routes/vendors.py:78` |
| Create vendor | Tab `accounts` / `vendors` action `create` | None | `backend/app/modules/accounts/routes/vendors.py:224` |
| Enter bank details on a new vendor | `accounts:vendors.bank_details:create` | None | `backend/app/modules/accounts/routes/vendors.py:137` |
| Edit vendor | Tab `vendors` action `edit` | None | `backend/app/modules/accounts/routes/vendors.py:262` |
| Request a bank change | `accounts:vendors.bank_details:edit` | None | `backend/app/modules/accounts/routes/vendors.py:137` |
| Approve or reject a bank change | The explicit grant `accounts:vendors.bank_details:edit`; admin alone is not enough; not the requester | None | `backend/app/modules/accounts/routes/vendors.py:123`, `backend/app/modules/accounts/routes/vendors.py:346` |
| Delete vendor | Tab `vendors` action `delete`, and the vendor must have been created by the user unless the user is an admin. A vendor with no recorded creator can be deleted by any holder of Delete (see below) | None | `backend/app/core/permissions.py:139` |

The tab `vendors` has the actions view, create, edit, delete, export and import (`backend/app/core/permission_registry.py:256`). Export and import of the Finance tab are not used by any Finance vendor route; the Procurement router uses the actions of its own `p2p` tab of the same name (`backend/app/modules/p2p/routes/vendors.py:61`, `backend/app/modules/p2p/routes/vendors.py:62`).

The delete rule ("Delete on the tab and you can only delete what you created yourself; admins can delete anything") gives this message when the vendor belongs to someone else: "You can only delete a vendor you created yourself — this one was created by someone else. Ask its creator or an admin to delete it." (`backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:150`). The check refuses only when the record's owner id is set and differs from the user. `vendors.created_by_id` is `ON DELETE SET NULL`, so a vendor whose creator was removed, or one created without a recorded creator, can be deleted by any user holding Delete on the tab (`backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:146`, `backend/app/core/permissions.py:147`, `backend/app/modules/accounts/models/vendor.py:83`).

## 13. Deleting a vendor

`DELETE /accounts/vendors/{id}` first applies the delete rule above, then asks `vendor_usage` whether the vendor appears anywhere (`backend/app/modules/accounts/routes/vendors.py:429`, `backend/app/modules/accounts/routes/vendors.py:433`).

`vendor_usage` reads the SQLAlchemy metadata. Every column whose name ends in `vendor_id` on any model other than `vendors` is checked, unless it points at another table or its foreign key is `ON DELETE CASCADE` or `ON DELETE SET NULL`. A new table with a `*vendor_id` column is therefore covered without editing the file (`backend/app/modules/accounts/services/vendor_usage.py:45`, `backend/app/modules/accounts/services/vendor_usage.py:55`).

Labels used in the message (a table not in the list shows its table name with underscores replaced by spaces) (`backend/app/modules/accounts/services/vendor_usage.py:15`, `backend/app/modules/accounts/services/vendor_usage.py:66`):

| Table | Label |
|---|---|
| `accounts_bank_guarantees` | a bank guarantee |
| `accounts_party_notes` | a debit / credit note |
| `accounts_payment_proposal_lines` | a payment proposal |
| `journal_entry_lines` | ledger entries |
| `maintenance_assets` | a maintenance asset (supplier / AMC) |
| `maintenance_work_orders` | a maintenance work order |
| `p2p_landed_cost_vouchers` | a landed cost voucher |
| `p2p_po_charges` | a purchase order charge |
| `p2p_purchase_orders` | a purchase order |
| `p2p_source_list` | an item source list |
| `p2p_vendor_quotations` | a vendor quotation |
| `p2p_vendor_returns` | a return to vendor |
| `payment_transactions` | a payment |
| `production_bom_operations` | a BOM operation (job work) |
| `production_work_order_operations` | a production work order operation |
| `quality_approved_vendors` | the Quality approved vendor list |
| `quality_inspections` | a quality inspection |
| `quality_rejections` | a quality rejection |
| `quality_supplier_scorecards` | a supplier scorecard |
| `rfq_vendor_invites` | an RFQ |
| `store_batches` | a stock batch / lot |
| `store_job_work_receipts` | a job work receipt |
| `store_material_issues` | a material issue |
| `store_pre_po_receipts` | a Before-PO receipt |
| `vendor_invoices` | a vendor invoice |

When the vendor is used, the route answers 409 with: "Vendor '<name>' can't be deleted — it is used in <labels>. Set its status to Inactive or Blocked instead, so it stops showing in new RFQs and POs." (`backend/app/modules/accounts/services/vendor_usage.py:72`). The confirmation dialog on the screen reads: "Delete "<name>"? A vendor with invoices or ledger entries can't be deleted — set it to inactive or blocked instead." (`frontend/src/app/dashboard/finance/masters/page.tsx:1339`). A vendor that is not used is deleted for good, with an audit entry `deleted`; its documents and catalog items go with it (`backend/app/modules/accounts/routes/vendors.py:436`, `backend/app/modules/accounts/routes/vendors.py:437`).

## 14. Links to other modules

| Module | Link | Source |
|---|---|---|
| Procurement | Same table. Procurement creates vendors (code generated by the system), imports and exports them, keeps documents and catalog, and finds duplicates | `backend/app/modules/p2p/routes/vendors.py:274`, `backend/app/modules/p2p/routes/vendors.py:367` |
| Procurement | RFQ vendor slots and purchase orders carry `vendor_id`; a vendor bill is matched to the PO's vendor, first by id then by name | `backend/app/modules/accounts/models/vendor.py:77`, `backend/app/modules/accounts/service.py:495` |
| Quality | The approved vendor list, inspections, rejections and scorecards reference vendors and block a delete | `backend/app/modules/accounts/services/vendor_usage.py:31` |
| Store | Batches, job work receipts, material issues and Before-PO receipts reference vendors and block a delete | `backend/app/modules/accounts/services/vendor_usage.py:36` |
| Finance | Bills, payments, payment runs, notes, guarantees and ledger lines reference vendors | `backend/app/modules/accounts/services/vendor_usage.py:16` |

## 15. Rules and limits (summary of blocking messages not listed above)

| Rule | Message | Source |
|---|---|---|
| Duplicate vendor code on create or update | "Vendor code '<code>' already exists" | `backend/app/modules/accounts/routes/vendors.py:227`, `backend/app/modules/accounts/routes/vendors.py:269` |
| Vendor not found on update or delete | "Vendor not found" | `backend/app/modules/accounts/routes/vendors.py:266`, `backend/app/modules/accounts/routes/vendors.py:428` |
| Vendor not found while locking for a bank decision | "Vendor not found - it may have been removed. Refresh the vendor list." | `backend/app/modules/accounts/routes/vendors.py:329` |
| Type or status not allowed for the user's role | Message from `ensure_option_allowed` | `backend/app/modules/accounts/routes/vendors.py:237`, `backend/app/core/visibility.py:371` |
| Role restricts GST type and none is sent | "Pick a GST registration — your role allows: <labels>." | `backend/app/core/visibility.py:368`, `backend/app/modules/accounts/routes/vendors.py:236` |

## 16. Code observations

These are behaviours of the code as read. They are not recommendations.

1. **Two fields that drive payables have no screen.** `early_payment_discount_pct` and `gl_reconciliation_account_id` are accepted by the Finance API but neither the Finance vendor form nor the Procurement vendor payload carries them (`backend/app/modules/accounts/schemas/vendor.py:23`, `backend/app/modules/accounts/schemas/vendor.py:24`, `frontend/src/app/dashboard/finance/masters/page.tsx:1234`, `backend/app/modules/p2p/routes/vendors.py:80`). Unless they are set through the API or a data load, no vendor has an early-payment discount, and every vendor posts to the `ap_control` ledger role.
2. **`credit_limit` is stored but unused for vendors.** The form shows "Credit limit (₹)"; no payables code compares a bill or run against it (`frontend/src/app/dashboard/finance/masters/page.tsx:1466`). The credit checks found in the code are for customers (`backend/app/modules/accounts/services/credit.py:16`).
3. **The Finance vendor form has no MSME, website or terms inputs.** The MSME screen subtitle tells the user to set the category "in Procurement › Vendors" (`frontend/src/app/dashboard/finance/outstanding/msme/page.tsx:62`). The MSME check still runs on Finance saves (section 8).
4. **Status is not validated in the Finance routes.** A value outside active, inactive and blocked can be stored through `POST` or `PATCH /accounts/vendors` (section 6.3).
5. **`inactive` has no Finance effect.** Finance tests only `blocked`; an inactive vendor can still receive a bill or a payment from Finance. Only Procurement checks that a vendor is active (`backend/app/modules/p2p/routes/rfq.py:732`).
6. **GSTIN requirement is weaker on the server than on the form.** The form marks GSTIN as required for Regular, Composition and SEZ (`frontend/src/app/dashboard/finance/masters/page.tsx:1308`). The server requires it only for `regular`, and only when a `gstin` key is sent in the request (`backend/app/modules/accounts/routes/vendors.py:43`).
7. **"Referred by" is required by the form only.** The server accepts a new vendor without it (section 7).
8. **GSTIN uniqueness is an application rule.** It is enforced by ORM events on the model, not by a database constraint; a bulk SQL path would bypass it (`backend/app/modules/accounts/models/vendor.py:122`, `backend/app/modules/accounts/models/vendor.py:127`).
9. **The model docstring is out of date.** It says wiring Procurement's free-text vendor fields to this master is "not done here", but Procurement now links by `vendor_id` (`backend/app/modules/accounts/models/vendor.py:17`, `backend/app/modules/accounts/models/vendor.py:77`).
10. **Bank change by an admin without the grant.** An admin can read the bank fields and can change them (the feature check lets admins through) but cannot approve or reject another person's change; the explicit grant is read from the role and extra permissions only (`backend/app/modules/accounts/routes/vendors.py:78`, `backend/app/modules/accounts/routes/vendors.py:123`).

## 17. Not built or switched off

- No vendor approval workflow (onboarding approval) exists; a vendor is active as soon as it is saved. No approval-engine transaction type is registered for vendors: the type keys are listed at `backend/app/modules/accounts/access.py:73` to `backend/app/modules/accounts/access.py:85` and registered by the `register_transaction` calls between `backend/app/modules/accounts/access.py:496` and `backend/app/modules/accounts/access.py:640`; none names a vendor.
- No vendor merge function exists in the Finance router. Duplicate GSTINs from before the rule are listed by the Procurement duplicate finder (`backend/app/modules/accounts/models/vendor.py:98`).
- No export or import of vendors from Finance; use Procurement.
- No vendor statement or ledger screen in this document; vendor outstanding and statements are on the Outstanding tab (see [receivables-and-collections.md](receivables-and-collections.md) for the shared screen).

## 18. Open questions

1. Which vendors in the live system have `early_payment_discount_pct`, `gl_reconciliation_account_id`, MSME fields or `credit_limit` set, and by which path were they set? The code shows no screen for the first two. The live data was not examined.
2. Is the Finance permission on the `vendors` tab `export` and `import` intended to remain unused in Finance, given the Procurement routes use their own tab? Both exist in the registry (`backend/app/core/permission_registry.py:256`).
3. Should an `inactive` vendor be refused for new Finance bills and payments, as `blocked` is? The code only refuses `blocked`.
4. The live state of the approval and role settings that decide who holds Vendors > Bank details > Edit is not known from the code. Which roles hold it in production?
5. No debit-note document exists in this folder, although the Purchase page has a "Debit Notes" tab. Where is it to be documented?
