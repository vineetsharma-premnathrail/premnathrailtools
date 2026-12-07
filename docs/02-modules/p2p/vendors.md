---
doc_id: ERP-MOD-P2P-005
title: Procurement - Vendors (vendor master, GSTIN and PAN rules, duplicates, documents, bank details)
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Purchase team, Accounts team, product owner, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/p2p/routes/vendors.py, backend/app/modules/p2p/routes/vendor_duplicates.py, backend/app/modules/accounts/routes/vendors.py, backend/app/modules/accounts/models/vendor.py, backend/app/modules/accounts/models/vendor_document.py, backend/app/modules/accounts/services/gst.py, backend/app/modules/accounts/services/msme.py, frontend/src/app/dashboard/p2p/vendors/, frontend/src/components/p2p/VendorFormDialog.tsx, frontend/src/components/p2p/VendorDuplicatesDialog.tsx
---

# Procurement - Vendors

This document covers the vendor master as Procurement uses it: how a vendor is created and edited, the rules for GSTIN and PAN, how duplicates are found, the vendor documents, and who may see bank details. The vendor master is one table shared with Finance. This document describes the Procurement side and states what Procurement relies on from the Finance side. RFQ use of vendors is in [rfq-and-quotations.md](rfq-and-quotations.md). The vendor catalog, price records and approved-vendor lists are in [pricing-and-price-records.md](pricing-and-price-records.md). Generated references: [Procurement API](../../03-reference/api/p2p.md), [Procurement tables](../../03-reference/database/p2p.md), [permissions](../../03-reference/permissions.md).

## 1. Place in the business flow

The vendor master supports the Store/Purchase step: RFQ invitations, quotations, purchase orders and goods receipts all point to a vendor record, and Finance matches the vendor invoice to the purchase order through the same record. The vendor table is owned by Accounts and managed from Procurement as well (`backend/app/modules/accounts/models/vendor.py:14`, `backend/app/modules/p2p/routes/vendors.py:43`). A vendor must be `active` before it can be invited to an RFQ, quoted, sent to Accounts, or receive a purchase order (see section 3).

## 2. Screens

| Screen | Route | Purpose | Main actions | Source |
|---|---|---|---|---|
| Vendors list | `/dashboard/p2p/vendors` | Table with the columns Code, Company, Contact, City, GSTIN, Referred by / Added by, Catalog, Status. The Status filter defaults to Active | + Add Vendor, search, Status filter, Find duplicates, Export, Import | `frontend/src/app/dashboard/p2p/vendors/page.tsx:90`, `frontend/src/app/dashboard/p2p/vendors/page.tsx:95`, `frontend/src/app/dashboard/p2p/vendors/page.tsx:115` |
| Vendor detail | `/dashboard/p2p/vendors/[id]` | Contact, Address, GST & website, MSME & payment, Referral & record, the vendor's terms, then Documents and Catalog | Edit, Delete, upload and remove documents, catalog actions | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:171`, `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:205`, `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:242` |
| Add or edit vendor | Form on the list and detail pages | Company, contacts (a main contact and more), address with State and City pickers, GSTIN, PAN, website, MSME fields, payment days, the vendor's terms, referral, status | Save | `frontend/src/components/p2p/VendorFormDialog.tsx:20`, `frontend/src/components/p2p/VendorFormDialog.tsx:216` |
| Find duplicate vendors | Dialog on the list page | Groups of vendors that look like the same company | Read only | `frontend/src/components/p2p/VendorDuplicatesDialog.tsx:51` |

The list page is open to a user with `p2p:vendors:view`, to an admin, and to a user with the Accounts app (`frontend/src/app/dashboard/p2p/vendors/page.tsx:34`). The vendor form has no input for bank details, credit limit or ledger accounts: its field list holds name, address, PIN, GSTIN, PAN and website, the State and City pickers, the contact blocks, plus the sections for MSME, terms, referral and status (`frontend/src/components/p2p/VendorFormDialog.tsx:38`, `frontend/src/components/p2p/VendorFormDialog.tsx:46`). State is picked from a list of Indian states and City from the cities of that state (a city can also be typed; City stays disabled until a State is picked). Typing a 15-character GSTIN fills the PAN (characters 3 to 12) and the State (first two digits) when they are blank or still hold the value an earlier GSTIN filled in, and the form says so: "Typing the GSTIN fills the PAN and the State automatically." (`frontend/src/components/p2p/VendorFormDialog.tsx:121`, `frontend/src/components/p2p/VendorFormDialog.tsx:238`).

Controls and the permission tick they need:

| Control | Needs | Source |
|---|---|---|
| + Add Vendor | `p2p:vendors:create` | `frontend/src/app/dashboard/p2p/vendors/page.tsx:90` |
| Export, Import (list page) | `p2p:vendors:export`, `p2p:vendors:import` | `frontend/src/app/dashboard/p2p/vendors/page.tsx:101`, `frontend/src/app/dashboard/p2p/vendors/page.tsx:102` |
| Find duplicates | No tick is checked on the button; the data call needs `p2p:vendors:view` | `frontend/src/app/dashboard/p2p/vendors/page.tsx:100`, `backend/app/modules/p2p/routes/vendor_duplicates.py:123` |
| Upload document | `p2p:vendors:edit` and `p2p:vendors.documents:create` | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:207` |
| Delete a document | The company delete rule for `p2p:vendors` and `p2p:vendors.documents:delete` | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:229` |
| Delete vendor | The company delete rule for `p2p:vendors` | `frontend/src/app/dashboard/p2p/vendors/[id]/page.tsx:144` |

## 3. Statuses and codes

### Vendor status

The vendor status is `active`, `inactive` or `blocked` (`backend/app/modules/accounts/models/vendor.py:10`). A vendor created in Procurement is `active` unless a status is sent (`backend/app/modules/p2p/routes/vendors.py:278`). A value outside the three gives 422 "Status must be one of: ..." (`backend/app/modules/p2p/routes/vendors.py:184`).

Where the status is enforced:

| Use | Rule | Source |
|---|---|---|
| Invite to an RFQ | Only `active`; otherwise 400 | `backend/app/modules/p2p/routes/rfq_invites.py:73` |
| Record a quotation | Only `active`; otherwise 409 | `backend/app/modules/p2p/routes/mm_quotations.py:91` |
| Send to Accounts, PO draft | Only `active` and present in the master; otherwise 409 | `backend/app/modules/p2p/routes/rfq.py:723`, `backend/app/modules/p2p/rfq_handoff.py:554` |
| Attach a quotation file to a vendor from the master | Only `active`; otherwise 400 | `backend/app/modules/p2p/routes/rfq.py:734` |
| `GET /p2p/vendors/for-item` | Lists only `active` vendors that have an active catalog line linked to the item. The price-record list and `GET /p2p/info-records/for-item` do not filter by vendor status: they list vendors of any status and return `vendor_status` | `backend/app/modules/p2p/routes/vendors.py:263`, `backend/app/modules/p2p/routes/vendors.py:264`, `backend/app/modules/p2p/info_records.py:167`, `backend/app/modules/p2p/routes/info_records.py:212` |

A vendor with status `blocked` can be set to another status in Procurement only by a user who also holds `accounts:vendors:edit`. The refusal is 403 "Vendor ... is blocked (by Finance), and only Finance can lift the block. ..." (`backend/app/modules/p2p/routes/vendors.py:395`). The list page uses a Blocked count chip and a Status filter with the options Active, Inactive, Blocked and All statuses (`frontend/src/app/dashboard/p2p/vendors/page.tsx:85`, `frontend/src/app/dashboard/p2p/vendors/page.tsx:95`).

### GST registration type

The values are `regular`, `composition`, `unregistered`, `overseas` and `sez` (`backend/app/modules/accounts/models/vendor.py:11`). On create, a missing type becomes `regular` when a GSTIN is sent and `unregistered` otherwise (`backend/app/modules/p2p/routes/vendors.py:185`). The Procurement vendor form does not send the type, so it is set by this default on create and is not changed from Procurement afterwards (`frontend/src/components/p2p/VendorFormDialog.tsx:95`). The type matters at Send to Accounts: a new vendor of type other than `unregistered` or `overseas` needs a valid GSTIN on the master, and a GST certificate is listed among its papers, but the papers are optional at Send (`backend/app/modules/p2p/rfq_handoff.py:75`, `backend/app/modules/p2p/rfq_handoff.py:565`, `backend/app/modules/p2p/rfq_handoff.py:577`).

### Vendor code

The code is `V-` followed by a number with at least four digits. The next code is the highest numeric tail among codes that start with `V-`, plus one (`backend/app/modules/p2p/routes/vendors.py:134`). The code can be typed on create; a blank code takes the next free one, and a code already in use gives 409 "Vendor code '...' is already used — leave it blank for the next free code." (`backend/app/modules/p2p/routes/vendors.py:277`, `backend/app/modules/p2p/routes/vendors.py:209`). On update, a blank code gives 422 "Vendor code can't be blank." (`backend/app/modules/p2p/routes/vendors.py:392`). The code column is unique (`backend/app/modules/accounts/models/vendor.py:25`).

## 4. Vendor master rules

### 4.1 Create and edit

| Rule | HTTP | Source |
|---|---|---|
| Company name is required on create, and when it is sent on update | 422 "Vendor company name is required." | `backend/app/modules/p2p/routes/vendors.py:180`, `backend/app/modules/p2p/routes/vendors.py:182` |
| Text fields are trimmed; a blank string becomes empty | none | `backend/app/modules/p2p/routes/vendors.py:177` |
| GSTIN is validated (see 4.2) | 400 | `backend/app/modules/accounts/routes/vendors.py:33` |
| A regular GST vendor must have a GSTIN when the type is sent with a blank GSTIN | 400 "A regular GST-registered vendor needs its GSTIN. If the vendor isn't registered, set the registration type to 'unregistered'." | `backend/app/modules/accounts/routes/vendors.py:52` |
| MSME fields are validated (see 4.4) | 422 | `backend/app/modules/p2p/routes/vendors.py:402` |
| Code and GSTIN must not belong to another vendor | 409 | `backend/app/modules/p2p/routes/vendors.py:205` |
| Referral fields (see 4.5) | 422 | `backend/app/modules/p2p/routes/vendors.py:188` |

Procurement edits only the fields in its payload: code, name, contact name, phone and email, address, city, state, PIN, GSTIN, PAN, GST registration type, website, vendor's terms and conditions, status, payment days, the MSME fields and the referral fields (`backend/app/modules/p2p/routes/vendors.py:78`). The payload has no bank, credit-limit or ledger fields, and the vendor responses of Procurement carry none (`backend/app/modules/p2p/routes/vendors.py:150`).

Create writes an audit row `created` ("Vendor ... added by ...") and calls the notification rule `vendor_create` ("New Vendor Added"). Procurement settings define no such rule, so the call is forwarded to the role event `vendor_added` (`backend/app/modules/p2p/routes/vendors.py:284`, `backend/app/modules/p2p/routes/vendors.py:285`, `backend/app/core/notify_rules.py:74`, `backend/app/core/notify_rules.py:98`, `backend/app/core/notify_rules.py:102`). Update writes `updated` with the names of the changed fields (`backend/app/modules/p2p/routes/vendors.py:405`).

The vendor's terms and conditions are used on the RFQ email only, never on the purchase order (`backend/app/modules/p2p/rfq_mail.py:89`, `backend/app/modules/p2p/rfq_mail.py:193`, `backend/app/modules/p2p/routes/rfq.py:1906`).

### 4.2 GSTIN rules

The GSTIN is normalised to upper case and validated in three steps (`backend/app/modules/accounts/services/gst.py:41`):

| Step | Error text begins | Source |
|---|---|---|
| 15-character format: two digits, five letters, four digits, a letter, one of 1-9 or A-Z, the letter Z, a check character | "GSTIN '...' is not in the GST format — 15 characters: ..." | `backend/app/modules/accounts/services/gst.py:29`, `backend/app/modules/accounts/services/gst.py:47` |
| The first two digits must be a GST state code | "GSTIN '...' starts with '..', which is not a GST state code." | `backend/app/modules/accounts/services/gst.py:52` |
| The check digit must be correct | "GSTIN '...' fails the GST check-digit test — it has a typo. ..." | `backend/app/modules/accounts/services/gst.py:54` |

A blank GSTIN is accepted (it returns none) (`backend/app/modules/accounts/services/gst.py:44`). A failure answers 400 (`backend/app/modules/accounts/routes/vendors.py:37`). The vendor form also refuses a GSTIN that is not 15 characters before it calls the server (`frontend/src/components/p2p/VendorFormDialog.tsx:86`).

One GSTIN belongs to one vendor:

| Check | Where | Behaviour | Source |
|---|---|---|---|
| Route check | Procurement create and update | 409 "GSTIN ... is already on vendor ... (...) — open that vendor instead." whenever the payload carries a GSTIN that another vendor holds | `backend/app/modules/p2p/routes/vendors.py:211`, `backend/app/modules/p2p/routes/vendors.py:214` |
| Model check | Every path that saves a vendor (Procurement, Finance, Excel import) | 409 "GSTIN ... is already on vendor ... — one GSTIN belongs to one vendor. ..." only for a new or changed GSTIN. Comparison ignores case and surrounding spaces | `backend/app/modules/accounts/models/vendor.py:105`, `backend/app/modules/accounts/models/vendor.py:122`, `backend/app/modules/accounts/models/vendor.py:127` |

A vendor that already shares its GSTIN with another (older data) can still be edited through a path that does not resend the GSTIN, because the model check looks only at changes. The Procurement route check applies whenever the GSTIN is in the payload (`backend/app/modules/p2p/routes/vendors.py:211`). The database has no unique index on the GSTIN column in the model definition (`backend/app/modules/accounts/models/vendor.py:27`).

### 4.3 PAN rules

The vendor table stores a PAN of up to 15 characters (`backend/app/modules/accounts/models/vendor.py:28`). The code derives, checks and uses it as follows:

| Rule | Source |
|---|---|
| When a payload has a valid GSTIN and no PAN, the PAN is set to characters 3 to 12 of the GSTIN. This also happens on update: a Procurement update that carries a GSTIN and no PAN sets the PAN from the GSTIN | `backend/app/modules/accounts/routes/vendors.py:38`, `backend/app/modules/accounts/routes/vendors.py:39` |
| A PAN typed by the caller is cleaned of spaces, upper-cased and must be 5 letters, 4 digits, 1 letter, otherwise 422 "PAN '...' is not valid - a PAN is 10 characters: 5 letters, 4 digits, 1 letter (e.g. AAACP1234C)." When a GSTIN is also present, characters 3 to 12 of the GSTIN must equal the PAN, otherwise 422 "PAN ... does not match GSTIN ... (its characters 3-12 are ...). Correct the PAN or the GSTIN." The Procurement vendor routes call this same function | `backend/app/modules/accounts/routes/vendors.py:40`, `backend/app/modules/accounts/routes/vendors.py:42`, `backend/app/modules/accounts/routes/vendors.py:44`, `backend/app/modules/p2p/routes/vendors.py:34`, `backend/app/modules/p2p/routes/vendors.py:194` |
| The vendor form has a PAN input (up to 10 characters, upper-cased) and checks the same two rules before it calls the server, with the same texts (the form uses an en dash after "GSTIN" in the second one: "PAN ... does not match the GSTIN — characters 3 to 12 of GSTIN ... are ..."); the PAN is also in the Excel export | `frontend/src/components/p2p/VendorFormDialog.tsx:161`, `frontend/src/components/p2p/VendorFormDialog.tsx:231`, `backend/app/modules/p2p/routes/vendors.py:321` |
| The same PAN on vendors with different GSTINs is not refused by any check in the vendor routes. The Find duplicates tool lists such groups as `same_pan` with the reason "often one company in several states" | `backend/app/modules/p2p/routes/vendor_duplicates.py:114`, `backend/app/modules/p2p/routes/vendor_duplicates.py:115` |

### 4.4 MSME and payment days

| Rule | Error | Source |
|---|---|---|
| `udyam_number` is trimmed, upper-cased and must match `UDYAM-XX-00-0000000` (two letters, two digits, seven digits) | 422 "Udyam registration number '...' is not in the Udyam format ..." | `backend/app/modules/accounts/services/msme.py:29`, `backend/app/modules/accounts/services/msme.py:37` |
| `msme_category` is micro, small or medium, or blank | 422 "MSME category must be micro, small or medium ..." | `backend/app/modules/accounts/services/msme.py:46` |
| `msme_activity` is manufacturing, services or trader | 422 | `backend/app/modules/accounts/services/msme.py:51` |
| A vendor with an MSME category needs its Udyam number | 422 "... enterprise needs its Udyam registration number ..." | `backend/app/modules/accounts/services/msme.py:58` |
| A vendor with an MSME category may not have payment days above 45 | 422 "Payment terms of N days aren't allowed for an MSME supplier ..." | `backend/app/modules/accounts/services/msme.py:27`, `backend/app/modules/accounts/services/msme.py:61` |

The vendor form repeats the 45-day limit with the text "MSME vendors must be paid within 45 days — enter 45 or less." (`frontend/src/components/p2p/VendorFormDialog.tsx:88`).

### 4.5 Referral

The referral type is `employee`, `external` or `direct` (`backend/app/modules/accounts/models/vendor.py:9`). Rules (`backend/app/modules/accounts/services/vendor_referral.py:25`): an employee referral needs an active employee; an external referral needs a name; a direct referral clears the other fields; once a type is set it cannot be cleared (422 "'Referred by' can't be cleared once set — choose 'Direct (no referral)' if nobody referred this vendor."). The creator of the vendor is stored automatically as `created_by_id` and never taken from the request (`backend/app/modules/p2p/routes/vendors.py:280`).

### 4.6 Deleting a vendor

The delete route needs `p2p:vendors:view` for the route and then the company delete rule: `p2p:vendors:delete`, and only a vendor you created yourself unless you are an admin (`backend/app/modules/p2p/routes/vendors.py:412`, `backend/app/modules/p2p/routes/vendors.py:417`, `backend/app/core/permissions.py:139`). A vendor that any record uses is kept. Usage is found from every column named `*vendor_id` on every table, except columns that cascade or set null on delete (`backend/app/modules/accounts/services/vendor_usage.py:50`, `backend/app/modules/accounts/services/vendor_usage.py:42`). The refusal is 409 "Vendor '...' can't be deleted — it is used in .... Set its status to Inactive or Blocked instead, so it stops showing in new RFQs and POs." (`backend/app/modules/p2p/routes/vendors.py:421`, `backend/app/modules/accounts/services/vendor_usage.py:72`). A deleted vendor's catalog lines and document rows are removed with it, because those tables cascade on delete (`backend/app/modules/accounts/models/vendor_document.py:27`). Files already stored in SharePoint are not deleted by this route (`backend/app/modules/p2p/routes/vendors.py:422`).

## 5. Duplicate detection

Duplicates are prevented on save (section 4.2) and listed by the Find duplicates tool. The tool is `GET /p2p/vendor-duplicates` (`backend/app/modules/p2p/routes/vendor_duplicates.py:123`). It needs View on `p2p:vendors`. The wider cross-module lookup is not enough, because the result lists GSTIN, PAN and purchase order counts of every vendor (`backend/app/modules/p2p/routes/vendor_duplicates.py:52`). It changes nothing. It checks every vendor on each call and returns the groups, the count per kind and the number of vendors checked (`backend/app/modules/p2p/routes/vendor_duplicates.py:124`, `backend/app/modules/p2p/routes/vendor_duplicates.py:126`).

| Kind | Rule | Source |
|---|---|---|
| `same_gstin` | The same GSTIN (trimmed, upper case) on two or more vendors | `backend/app/modules/p2p/routes/vendor_duplicates.py:74`, `backend/app/modules/p2p/routes/vendor_duplicates.py:81` |
| `same_name` | The same company name after case, punctuation and these words are removed: m, s, ms, messrs, the, pvt, private, ltd, limited, llp, co, company, inc, corp, corporation, and. The text "m/s" and "&" are also normalised | `backend/app/modules/p2p/routes/vendor_duplicates.py:39`, `backend/app/modules/p2p/routes/vendor_duplicates.py:46`, `backend/app/modules/p2p/routes/vendor_duplicates.py:84` |
| `similar_name` | Cleaned names whose text similarity ratio is 0.88 or more, compared only inside buckets of the first two letters | `backend/app/modules/p2p/routes/vendor_duplicates.py:41`, `backend/app/modules/p2p/routes/vendor_duplicates.py:91`, `backend/app/modules/p2p/routes/vendor_duplicates.py:103` |
| `same_pan` | One PAN with more than one distinct GSTIN | `backend/app/modules/p2p/routes/vendor_duplicates.py:114` |

Groups are sorted by kind (`same_gstin`, `same_name`, `similar_name`, `same_pan`) and then by the first vendor's name (`backend/app/modules/p2p/routes/vendor_duplicates.py:118`). The dialog hints say, for the same GSTIN, "keep one, block the other" (`frontend/src/components/p2p/VendorDuplicatesDialog.tsx:23`). The tool has no merge function (section 9).

The Excel import has its own rule: a row whose company name (compared without case and noise) or GSTIN already exists is reported as existing and left unchanged (`backend/app/modules/p2p/routes/vendors.py:359`). The import returns three lists: `created`, `existing` and `errors` (`backend/app/modules/p2p/routes/vendors.py:378`).

## 6. Documents

A vendor can hold files of these types: `catalog` (Catalog / price list), `gst_certificate` (GST certificate), `pan` (PAN card), `msme` (MSME / Udyam certificate), `cancelled_cheque` (Cancelled cheque), `bank_proof` (Bank letter / passbook copy), `iso` (ISO / quality certificate) and `other` (Other) (`backend/app/modules/accounts/models/vendor_document.py:8`).

| Rule | Value | Source |
|---|---|---|
| Allowed extensions | pdf, jpg, jpeg, png, docx, xlsx | `backend/app/modules/p2p/routes/vendors.py:432` |
| Maximum size per file | 10 MB, counted from the bytes read, not the declared size | `backend/app/modules/p2p/routes/vendors.py:433`, `backend/app/modules/p2p/routes/vendors.py:460` |
| Maximum files per upload | 10 | `backend/app/modules/p2p/routes/vendors.py:434`, `backend/app/modules/p2p/routes/vendors.py:508` |
| The first bytes must match the extension (for example `%PDF` for pdf, the PNG signature for png, `PK` for docx and xlsx) | 422 "'...' is not a real .xxx file - its contents do not match its extension. ..." | `backend/app/modules/p2p/routes/vendors.py:438`, `backend/app/modules/p2p/routes/vendors.py:474` |
| An empty file | 422 "'...' is empty. Pick the right file and upload again." | `backend/app/modules/p2p/routes/vendors.py:472` |
| A type outside the list | 422 "Document type must be one of: ..." | `backend/app/modules/p2p/routes/vendors.py:503` |
| Storage | SharePoint, folder root `Procurement-media`; without the site setting the upload answers 503 "File storage (SharePoint) isn't configured on the server — ask IT to set SHAREPOINT_SITE_ID." | `backend/app/modules/p2p/routes/vendors.py:512`, `backend/app/modules/p2p/routes/vendors.py:514` |
| Download | Content type and name come from the file extension, never from the uploader; the file opens inline | `backend/app/modules/p2p/routes/vendors.py:538` |

Access:

| Action | Permission | Source |
|---|---|---|
| List and open documents | `p2p:vendors:view` and `p2p:vendors.documents:view` | `backend/app/modules/p2p/routes/vendors.py:487`, `backend/app/modules/p2p/routes/vendors.py:488` |
| Upload | `p2p:vendors:edit` and `p2p:vendors.documents:create` | `backend/app/modules/p2p/routes/vendors.py:499`, `backend/app/modules/p2p/routes/vendors.py:501` |
| Delete | `p2p:vendors.documents:delete`, then the company delete rule (`p2p:vendors:delete`, own uploads only, admins any) | `backend/app/modules/p2p/routes/vendors.py:543`, `backend/app/modules/p2p/routes/vendors.py:549` |

A document that was shared with Accounts through Send to Accounts cannot be deleted while a hand-off points to it. The refusal is 409 "'...' was shared with Accounts on RFQ ... (Send to Accounts), so it is kept as the record of what Accounts checked. Upload the corrected file as a new document instead of deleting this one." (`backend/app/modules/p2p/routes/vendors.py:554`, `backend/app/modules/p2p/routes/vendors.py:557`). Each upload writes `document_added` and each removal `document_removed` (`backend/app/modules/p2p/routes/vendors.py:523`, `backend/app/modules/p2p/routes/vendors.py:561`).

When a vendor is sent to Accounts, the documents named `cancelled_cheque`, `bank_proof` and `pan` are never attached to the email. Accounts opens them in the portal (`backend/app/modules/p2p/rfq_handoff.py:79`).

## 7. Bank details and who may see them

Bank details are not part of the Procurement vendor routes: the payload and the row of `/p2p/vendors` have no bank fields (`backend/app/modules/p2p/routes/vendors.py:78`, `backend/app/modules/p2p/routes/vendors.py:150`). They exist on the shared vendor table and are managed from Finance (`backend/app/modules/accounts/models/vendor.py:40`).

A Procurement or Purchase user can still reach the Finance vendor list, because it accepts users of the Accounts, Procurement or Purchase apps (`backend/app/modules/accounts/routes/vendors.py:215`). The rules that protect the bank fields there are:

| Rule | Source |
|---|---|
| The bank fields (bank name, account number, IFSC, account holder) are blanked for everybody except an admin and a user holding `accounts:vendors.bank_details:view`. The check fails closed: with no user the fields are hidden | `backend/app/modules/accounts/routes/vendors.py:72`, `backend/app/modules/accounts/routes/vendors.py:79` |
| Entering bank details needs `accounts:vendors.bank_details:create` on a new vendor and `:edit` on an existing one | `backend/app/modules/accounts/routes/vendors.py:141`, `backend/app/modules/accounts/routes/vendors.py:145` |
| A change to live bank details waits for a second person. Only the first entry on a vendor that has no bank details, no change waiting and no payment applies at once | `backend/app/modules/accounts/routes/vendors.py:148`, `backend/app/modules/accounts/routes/vendors.py:297` |
| Approving or rejecting needs `accounts:vendors.bank_details:edit` granted through a role or extra; being an admin is not enough. The person who asked cannot approve the change | `backend/app/modules/accounts/routes/vendors.py:127`, `backend/app/modules/accounts/routes/vendors.py:354`, `backend/app/modules/accounts/routes/vendors.py:358` |
| A pending account number is shown only as the last four digits after four dots | `backend/app/modules/accounts/routes/vendors.py:89` |
| Audit lines name the changed fields only and never the account number | `backend/app/modules/accounts/routes/vendors.py:310` |

Documents of type `cancelled_cheque` and `bank_proof` are vendor files and follow the document rules in section 6.

## 8. Who can do what

Procurement vendor routes use the tab `vendors` (labelled "Vendors") with the actions view, create, edit, delete, export and import (`backend/app/core/permission_registry.py:101`). The features under `vendors` are `documents`, `catalog`, `info_records` ("Item Rates tab") and `prices` ("Prices & rates") (`backend/app/core/features/p2p.py:112`).

| Action | Permission | Data scope | Source |
|---|---|---|---|
| Read the list, a vendor, `/meta`, `/for-item` | `p2p:vendors:view`, or `p2p:rfq:view`, or `p2p:purchase_orders:view`, or the Purchase app, or the Accounts app (a cross-module lookup) | None. The vendor master has no data scope | `backend/app/modules/p2p/routes/vendors.py:46`, `backend/app/modules/p2p/routes/vendors.py:53` |
| Create a vendor | `p2p:vendors:create` | None | `backend/app/modules/p2p/routes/vendors.py:59`, `backend/app/modules/p2p/routes/vendors.py:275` |
| Edit a vendor | `p2p:vendors:edit` | None. Lifting `blocked` also needs `accounts:vendors:edit` | `backend/app/modules/p2p/routes/vendors.py:60`, `backend/app/modules/p2p/routes/vendors.py:395` |
| Delete a vendor | `p2p:vendors:view` plus the company delete rule | Only vendors you created, admins any | `backend/app/modules/p2p/routes/vendors.py:412`, `backend/app/modules/p2p/routes/vendors.py:417` |
| Export vendors | `p2p:vendors:export` | None | `backend/app/modules/p2p/routes/vendors.py:61`, `backend/app/modules/p2p/routes/vendors.py:301` |
| Import vendors, download the template | `p2p:vendors:import` | None | `backend/app/modules/p2p/routes/vendors.py:62`, `backend/app/modules/p2p/routes/vendors.py:334` |
| Find duplicates | `p2p:vendors:view` | None | `backend/app/modules/p2p/routes/vendor_duplicates.py:123` |
| Documents | See section 6 | None | `backend/app/modules/p2p/routes/vendors.py:486` |
| Catalog lines | `p2p:vendors.catalog:*`, see [pricing-and-price-records.md](pricing-and-price-records.md) | None | `backend/app/modules/p2p/routes/vendors.py:600` |

A feature action that a role never customised is inherited from a tab action: `documents` view from view, create from edit, delete from delete (`backend/app/core/features/p2p.py:114`). A feature check on the Vendors tab applies only to holders of `p2p:vendors:view`; the Purchase desk and Accounts, who read the master as a lookup, are not affected (`backend/app/modules/p2p/routes/vendors.py:66`, `backend/app/modules/p2p/routes/vendors.py:70`).

The Excel export has the columns Code, Company, Contact Person, Phone, Email, Address, City, State, PIN, GSTIN, PAN, GST Registration, Website, Status, Catalog Items, Documents, Terms & Conditions, Added On, Added By, Referred By. It accepts a search text, a list of ids, and a date range on the creation date (`backend/app/modules/p2p/routes/vendors.py:295`, `backend/app/modules/p2p/routes/vendors.py:316`). The import template has the columns Company Name *, Contact Person, Phone, Email, Address, City, State, PIN, GSTIN, Website, Terms & Conditions, Referred By. A new vendor from the import gets the next code and the status `active`. A row error is returned with its row number, starting at 2 (`backend/app/modules/p2p/routes/vendors.py:325`, `backend/app/modules/p2p/routes/vendors.py:349`, `backend/app/modules/p2p/routes/vendors.py:367`). The "Referred By" cell is read as: blank means not recorded; "Direct", "none" or "no referral" means direct; an active employee's email means that employee; anything else is an external referrer (`backend/app/modules/p2p/routes/vendors.py:192`).

## 9. Not built or switched off

| Item | What the code shows | Source |
|---|---|---|
| Merge of duplicate vendors | The Find duplicates tool is a GET route that only reads and returns groups. No merge route exists in the vendor routes | `backend/app/modules/p2p/routes/vendor_duplicates.py:122`, `backend/app/modules/p2p/routes/vendors.py:228` |
| Approval of a new vendor or of a Procurement vendor edit | No approval step in the Procurement vendor routes. Only the bank-detail change on the Finance side needs a second person | `backend/app/modules/p2p/routes/vendors.py:274`, `backend/app/modules/accounts/routes/vendors.py:148` |
| Bank, credit limit and ledger fields in Procurement | Not in the Procurement payload or response | `backend/app/modules/p2p/routes/vendors.py:78`, `backend/app/modules/p2p/routes/vendors.py:150` |
| Unique database index on GSTIN | The rule is enforced in code on save, not by an index in the model | `backend/app/modules/accounts/models/vendor.py:105`, `backend/app/modules/accounts/models/vendor.py:27` |
| Vendor sign-in | The code has no vendor-facing portal. A search for `vendor_portal`, `vendor_token` and `vendor_access` in `backend/app` and `frontend/src` found no match. Vendors only receive RFQ emails. See [rfq-and-quotations.md](rfq-and-quotations.md) | Search result, no source line; the vendor email is built in `backend/app/modules/p2p/rfq_mail.py:73` |

## 10. Links to other modules

| Reads from / writes to | What | Source |
|---|---|---|
| Finance (Accounts) | The `vendors` table is shared. Finance owns bank, credit, ledger and approval of bank changes. Finance's vendor list is open to users of the Accounts, Procurement and Purchase apps | `backend/app/modules/accounts/models/vendor.py:14`, `backend/app/modules/accounts/routes/vendors.py:215` |
| Procurement RFQ and quotations | Invitations, quotes, hand-off use the vendor id | `backend/app/modules/p2p/routes/rfq_invites.py:67`, `backend/app/modules/p2p/routes/mm_quotations.py:88` |
| Procurement purchase orders | A blocked or inactive vendor gets no new PO | `backend/app/modules/p2p/routes/rfq.py:723` |
| Quality | The approved vendor list of Quality and supplier scorecards use the vendor id; a vendor used there cannot be deleted | `backend/app/modules/accounts/services/vendor_usage.py:31`, `backend/app/modules/accounts/services/vendor_usage.py:34` |
| Store | Before-PO receipts, batches, material issues and job work receipts use the vendor id; a vendor used there cannot be deleted | `backend/app/modules/accounts/services/vendor_usage.py:36`, `backend/app/modules/accounts/services/vendor_usage.py:39` |
| SharePoint | Vendor documents are stored in SharePoint | `backend/app/modules/p2p/routes/vendors.py:514` |
| Notifications | The call `vendor_create` is forwarded to the role event `vendor_added` | `backend/app/modules/p2p/routes/vendors.py:285`, `backend/app/core/notify_rules.py:74`, `backend/app/core/events/p2p.py:78` |

See [receipts.md](../store/receipts.md) for how the Store uses the vendor on a receipt.

## Open questions

1. GSTIN uniqueness for older data. The model check ignores an unchanged GSTIN, and the Procurement route check refuses any payload that carries a GSTIN another vendor holds (`backend/app/modules/p2p/routes/vendors.py:211`). The vendor form sends all form fields, so editing an older duplicate vendor from Procurement may be refused. Looked at the form payload build in `frontend/src/components/p2p/VendorFormDialog.tsx:95` and the two checks. The code does not show whether the owner wants this.
2. PAN overwrite on update. A Procurement update that carries a GSTIN and no PAN sets the PAN from the GSTIN, replacing a PAN stored earlier (`backend/app/modules/accounts/routes/vendors.py:38`). Looked at `_clean_tax_fields` and the Procurement update route. The code does not say whether this is intended.
3. Vendor statuses on import. An imported vendor is always `active` (`backend/app/modules/p2p/routes/vendors.py:367`). The code does not show whether imported vendors must be checked before use.
4. Existing data. The code cannot show how many vendors in the live system share a GSTIN or a PAN. The Find duplicates tool lists them.
