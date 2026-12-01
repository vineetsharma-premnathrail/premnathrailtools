---
doc_id: ERP-MOD-FIN-010
title: Finance - GST and tax
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance users, tax and compliance staff, administrators, developers
last_verified: 2026-11-28
review_cycle: Monthly
source_commit: ff742397 plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/gst.py, backend/app/modules/accounts/services/gst.py, backend/app/modules/accounts/services/gst_returns.py, backend/app/modules/accounts/models/tax_line.py, backend/app/modules/accounts/models/settings.py, backend/app/modules/accounts/models/ar_transaction.py, backend/app/modules/accounts/models/party_note.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/services/notes.py, backend/app/modules/accounts/routes/account_setup.py, backend/app/core/features/accounts_b.py, backend/app/core/permission_registry.py, frontend/src/app/dashboard/finance/gst/page.tsx
---

# Finance - GST and tax

This document describes how the Finance module calculates GST on documents and what the GST screen offers: the sales and purchase registers, the GSTR-1 and GSTR-3B working figures and the monthly input-credit set-off. It states precisely what exists and what is not built. The sales invoice that carries the tax is in [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md). Credit notes are in [receivables-and-collections.md](receivables-and-collections.md). The purchase invoice that carries input tax is in [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md). The GST rate master and the ledger roles are in [general-ledger-and-accounts.md](general-ledger-and-accounts.md). The module-wide permission matrix is in [finance-settings-and-access.md](finance-settings-and-access.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md).

## 1. Place in the business flow

GST is a cross-cutting rule of the Finance step. Every invoice and note of Finance carries GST lines; the GST screen then reads the posted documents and the GST ledgers to prepare the returns. The code states that these are working reports to prepare the returns on the GST portal, not the filing itself (`backend/app/modules/accounts/services/gst_returns.py:1`, `backend/app/modules/accounts/services/gst_returns.py:3`, `backend/app/modules/accounts/services/gst_returns.py:4`).

## 2. Screens and tabs

The GST tab of the Finance navigation opens `/dashboard/finance/gst` and shows when the user may view GST Registers & Returns (`frontend/src/components/finance/FinanceNav.tsx:23`). The page header reads "GST" with the subtitle "GST registers, GSTR-1 / GSTR-3B working figures and the monthly input-credit set-off — prepared from posted invoices and notes." (`frontend/src/app/dashboard/finance/gst/page.tsx:44`).

| Sub-tab | Shown when | Purpose | Source |
|---|---|---|---|
| Registers | The user may view the tab | Sales (output) and purchase (input) registers for a date range | `frontend/src/app/dashboard/finance/gst/page.tsx:20`, `frontend/src/app/dashboard/finance/gst/page.tsx:46` |
| GSTR-1 | GSTR-1 feature (view) | Outward supplies for a return period | `frontend/src/app/dashboard/finance/gst/page.tsx:35`, `frontend/src/app/dashboard/finance/gst/page.tsx:47` |
| GSTR-3B | GSTR-3B feature (view) | Summary return working figures | `frontend/src/app/dashboard/finance/gst/page.tsx:36`, `frontend/src/app/dashboard/finance/gst/page.tsx:48` |
| ITC Set-off | ITC set-off feature (view) | Preview and post the monthly input-credit set-off | `frontend/src/app/dashboard/finance/gst/page.tsx:37`, `frontend/src/app/dashboard/finance/gst/page.tsx:49` |

"Registers is the tab's base view; the returns and set-off are features of it" (`frontend/src/app/dashboard/finance/gst/page.tsx:34`). The return period picker is a month field named "Return period (month)" with a "Refresh" button; the register uses "From" and "To" dates with a "Show" button (`frontend/src/app/dashboard/finance/gst/page.tsx:57`, `frontend/src/app/dashboard/finance/gst/page.tsx:60`, `frontend/src/app/dashboard/finance/gst/page.tsx:100`, `frontend/src/app/dashboard/finance/gst/page.tsx:101`, `frontend/src/app/dashboard/finance/gst/page.tsx:102`). The register opens for the sales kind, the month start to today (`frontend/src/app/dashboard/finance/gst/page.tsx:25`, `frontend/src/app/dashboard/finance/gst/page.tsx:68`, `frontend/src/app/dashboard/finance/gst/page.tsx:69`, `frontend/src/app/dashboard/finance/gst/page.tsx:70`). The page has no export, print or download button; the tab lists the actions Export and Print but no control or route uses them (`backend/app/core/permission_registry.py:275`).

## 3. Tax calculation helpers

These helpers sit in `services/gst.py` and are used by sales invoices, purchase invoices, credit notes and debit notes. The tax split is computed on the server from the document's place of supply and is never taken from the client (`backend/app/modules/accounts/models/tax_line.py:13`, `backend/app/modules/accounts/models/tax_line.py:14`).

### 3.1 The rule

Intra-state supply (supplier state equal to the place-of-supply state): CGST plus SGST, each half the rate. Inter-state supply: IGST at the full rate. On a sale the supplier state is the company's; on a purchase it is the vendor's; the place of supply is the delivery state (`backend/app/modules/accounts/services/gst.py:3`, `backend/app/modules/accounts/services/gst.py:4`, `backend/app/modules/accounts/services/gst.py:5`, `backend/app/modules/accounts/services/gst.py:6`, `backend/app/modules/accounts/services/gst.py:7`).

### 3.2 State codes

The statutory state and union territory codes are fixed in code, not in a master table: `01` to `38` as listed (codes 25 and 28 are not present), plus `96` "Other Country" and `97` "Other Territory" (`backend/app/modules/accounts/services/gst.py:11`, `backend/app/modules/accounts/services/gst.py:13`, `backend/app/modules/accounts/services/gst.py:22`). Name aliases map the older or alternative spellings to a code: "orissa" to 21, "pondicherry" to 34, "nct of delhi" and "new delhi" to 07, "j&k" and "jammu & kashmir" to 01, "andaman & nicobar islands" to 35, "daman and diu", "dadra and nagar haveli", "daman & diu" and "dadra & nagar haveli" to 26, "uttaranchal" to 05 (`backend/app/modules/accounts/services/gst.py:24`, `backend/app/modules/accounts/services/gst.py:25`, `backend/app/modules/accounts/services/gst.py:26`, `backend/app/modules/accounts/services/gst.py:27`).

`state_code_for_name` accepts a numeric string that is a valid code (zero-padded), an alias, or a name equal to a state name (case-insensitive, "&" read as "and"); anything else gives none (`backend/app/modules/accounts/services/gst.py:65`, `backend/app/modules/accounts/services/gst.py:69`, `backend/app/modules/accounts/services/gst.py:72`, `backend/app/modules/accounts/services/gst.py:75`). A party's state is taken from its GSTIN first (authoritative), then from its state name (`backend/app/modules/accounts/services/gst.py:80`, `backend/app/modules/accounts/services/gst.py:82`).

### 3.3 GSTIN validation

`validate_gstin` normalises (trims, upper-cases) and returns none for a blank value. It then checks, in order (`backend/app/modules/accounts/services/gst.py:41`):

| Check | Message (ValueError, shown as 400) | Source |
|---|---|---|
| Format: 2 digits, 5 letters, 4 digits, 1 letter, 1 of 1-9 or A-Z, "Z", 1 alphanumeric | "GSTIN '<value>' is not in the GST format — 15 characters: 2-digit state code, 10-character PAN, entity number, 'Z', check character (e.g. 27AAACP1234C1Z5)." | `backend/app/modules/accounts/services/gst.py:29`, `backend/app/modules/accounts/services/gst.py:47`, `backend/app/modules/accounts/services/gst.py:48` |
| State code is a known code | "GSTIN '<value>' starts with '<code>', which is not a GST state code." | `backend/app/modules/accounts/services/gst.py:52`, `backend/app/modules/accounts/services/gst.py:53` |
| Check character (base-36 weighted checksum over the first 14 characters) | "GSTIN '<value>' fails the GST check-digit test — it has a typo. Copy it again from the party's GST certificate." | `backend/app/modules/accounts/services/gst.py:33`, `backend/app/modules/accounts/services/gst.py:54`, `backend/app/modules/accounts/services/gst.py:55` |

A sales invoice validates the customer's GSTIN at drafting time and refuses a bad one (`backend/app/modules/accounts/service.py:988`, `backend/app/modules/accounts/service.py:991`).

### 3.4 The company's profile

`company_gst_profile` reads the first company record: its GSTIN (trimmed, upper-case, or none) and its state code, taken from the GSTIN or, when unregistered, from the company's default tax region name (`backend/app/modules/accounts/services/gst.py:85`, `backend/app/modules/accounts/services/gst.py:90`, `backend/app/modules/accounts/services/gst.py:93`, `backend/app/modules/accounts/services/gst.py:94`). `require_company_state` stops a document with "The company's GST state isn't known, so CGST/SGST vs IGST can't be decided. Enter the company GSTIN under Company Info > Legal & Tax." (`backend/app/modules/accounts/services/gst.py:98`, `backend/app/modules/accounts/services/gst.py:102`). The Finance set-up call returns a warning with the same advice when the company GSTIN is not set (`backend/app/modules/accounts/routes/account_setup.py:48`, `backend/app/modules/accounts/routes/account_setup.py:50`).

### 3.5 Splitting and totals

| Function | Rule | Source |
|---|---|---|
| `split_tax(taxable, rate, interstate)` | No rate or no taxable gives zero; inter-state: IGST = taxable x rate / 100, rounded to two places; intra-state: CGST = SGST = taxable x rate / 200, each rounded to two places | `backend/app/modules/accounts/services/gst.py:108`, `backend/app/modules/accounts/services/gst.py:110`, `backend/app/modules/accounts/services/gst.py:113`, `backend/app/modules/accounts/services/gst.py:114` |
| `compute_lines(lines, interstate, allowed_rates)` | Fills `taxable_amount` and the split on every line and returns the header totals (`taxable`, `cgst`, `sgst`, `igst`, `tax`), each rounded to two places | `backend/app/modules/accounts/services/gst.py:118`, `backend/app/modules/accounts/services/gst.py:144`, `backend/app/modules/accounts/services/gst.py:149`, `backend/app/modules/accounts/services/gst.py:150` |
| `active_rates(db)` | The rates of the GST rate master that are active; when none is active, 0, 5, 18 and 40 | `backend/app/modules/accounts/services/gst.py:154`, `backend/app/modules/accounts/services/gst.py:157` |
| `check_round_off(value)` | Rounds to two places; 1.00 or more (either way) is refused | `backend/app/modules/accounts/services/gst.py:160`, `backend/app/modules/accounts/services/gst.py:162`, `backend/app/modules/accounts/services/gst.py:163` |

Per line: gross = quantity x rate (rounded to two places); taxable = gross minus the discount (rounded to two places); the discount is before tax (`backend/app/modules/accounts/services/gst.py:134`, `backend/app/modules/accounts/services/gst.py:142`). Rounding is per line and per head; the header totals are the sums of the rounded lines, so there is no header-level rounding of tax. Line errors are listed in [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md), section 5.1 (`backend/app/modules/accounts/services/gst.py:130`, `backend/app/modules/accounts/services/gst.py:132`, `backend/app/modules/accounts/services/gst.py:135`, `backend/app/modules/accounts/services/gst.py:137`).

Sales invoices pass the active rates, so a line with another GST rate is refused. Credit notes and debit notes pass no rates, so any rate is accepted on a note (`backend/app/modules/accounts/service.py:1013`, `backend/app/modules/accounts/services/notes.py:87`).

### 3.6 The GST rate master

The master is the table `gst_rates`: a unique rate (`NUMERIC(7,3)`), a description and an active flag. The comment says the Government-notified rates are data that Finance maintains, and that the 12% and 28% slabs were withdrawn from 22 September 2025 and are seeded inactive (`backend/app/modules/accounts/models/settings.py:93`, `backend/app/modules/accounts/models/settings.py:97`, `backend/app/modules/accounts/models/settings.py:98`, `backend/app/modules/accounts/models/settings.py:103`, `backend/app/modules/accounts/models/settings.py:104`, `backend/app/modules/accounts/models/settings.py:105`). The seeding itself is not in the files covered here.

| Method and path | Permission | Behaviour | Source |
|---|---|---|---|
| `GET /accounts/gst-rates` | Finance app access | All rates, lowest first; open to every Finance user because pickers on many tabs read it | `backend/app/modules/accounts/routes/account_setup.py:180`, `backend/app/modules/accounts/routes/account_setup.py:182`, `backend/app/modules/accounts/routes/account_setup.py:184` |
| `POST /accounts/gst-rates` | GST Rates (create) | 400 "A GST rate must be between 0 and 100%."; 409 "GST rate <r>% already exists — re-activate it instead."; audit "<user> added GST rate <r>%." | `backend/app/modules/accounts/routes/account_setup.py:187`, `backend/app/modules/accounts/routes/account_setup.py:190`, `backend/app/modules/accounts/routes/account_setup.py:192`, `backend/app/modules/accounts/routes/account_setup.py:195` |
| `PATCH /accounts/gst-rates/{id}` | GST Rates (edit) | 404 "GST rate not found"; changes the fields sent; audit "<user> updated GST rate <r>%." | `backend/app/modules/accounts/routes/account_setup.py:201`, `backend/app/modules/accounts/routes/account_setup.py:205`, `backend/app/modules/accounts/routes/account_setup.py:208` |

Deactivating a rate does not change existing documents; it stops new invoices from using it (`backend/app/modules/accounts/services/gst.py:137`). The rate model is registered for change audit (`backend/app/core/audit_registry.py:567`).

## 4. Where tax posts to the ledger

GST posts to ledger roles chosen in Ledger Settings, never to a hard-coded account code (`backend/app/modules/accounts/models/settings.py:8`, `backend/app/modules/accounts/models/settings.py:10`, `backend/app/modules/accounts/models/settings.py:11`). The roles and their seeded default codes:

| Role | Default code | Label | Source |
|---|---|---|---|
| `cgst_input` | 1151 | CGST Input Credit | `backend/app/modules/accounts/models/settings.py:15` |
| `sgst_input` | 1152 | SGST Input Credit | `backend/app/modules/accounts/models/settings.py:16` |
| `igst_input` | 1153 | IGST Input Credit | `backend/app/modules/accounts/models/settings.py:17` |
| `cgst_output` | 2021 | CGST Output | `backend/app/modules/accounts/models/settings.py:18` |
| `sgst_output` | 2022 | SGST Output | `backend/app/modules/accounts/models/settings.py:19` |
| `igst_output` | 2023 | IGST Output | `backend/app/modules/accounts/models/settings.py:20` |
| `rcm_payable` | 2024 | GST Payable under Reverse Charge | `backend/app/modules/accounts/models/settings.py:21` |
| `round_off` | 5800 | Round Off | `backend/app/modules/accounts/models/settings.py:22` |

`tax_journal_lines(kind, side, cgst, sgst, igst, remarks)` produces one journal line per head whose rounded amount is above zero, on the ledger of the role `<head>_<kind>` ("input" or "output"), with the remark "<HEAD> — <reference>" (`backend/app/modules/accounts/service.py:459`, `backend/app/modules/accounts/service.py:462`, `backend/app/modules/accounts/service.py:463`, `backend/app/modules/accounts/service.py:464`). The use per document:

| Document | Tax lines | Source |
|---|---|---|
| Sales invoice | Credit output GST (CGST, SGST, IGST) | `backend/app/modules/accounts/service.py:1098` |
| Credit note | Debit output GST (reduces the output tax) | `backend/app/modules/accounts/services/notes.py:171` |
| Debit note | Credit input GST (reverses input credit); for a note against a reverse-charge bill, debit `rcm_payable` for the tax | `backend/app/modules/accounts/services/notes.py:160`, `backend/app/modules/accounts/services/notes.py:162`, `backend/app/modules/accounts/services/notes.py:163` |
| Purchase invoice | Input GST and, for reverse charge, the RCM payable (see the vendor invoice document) | [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md) |
| GST set-off | Debit output, credit input (section 8) | `backend/app/modules/accounts/services/gst_returns.py:260`, `backend/app/modules/accounts/services/gst_returns.py:261` |

A role with no usable ledger stops the posting with "No ledger is set for '<label>' and the default code <code> doesn't exist. Pick one under Finance > Masters > Ledger Settings." or, when the ledger is inactive, "The ledger set for '<label>' (<code> — <name>) is inactive. Re-activate it or pick another under Finance > Masters > Ledger Settings." (`backend/app/modules/accounts/services/ledgers.py:21`, `backend/app/modules/accounts/services/ledgers.py:26`).

Each document line also stores the GST rate, the head amounts and an HSN/SAC code (up to 20 characters), so GST registers and the HSN summary read one shape (`backend/app/modules/accounts/models/tax_line.py:8`, `backend/app/modules/accounts/models/tax_line.py:19`, `backend/app/modules/accounts/models/tax_line.py:25`, `backend/app/modules/accounts/models/tax_line.py:26`, `backend/app/modules/accounts/models/tax_line.py:27`, `backend/app/modules/accounts/models/tax_line.py:28`). The sales invoice drafting code does not check that an HSN/SAC code is present on a line the user types; only the historic sales-order billing refuses a line with no HSN/SAC, and GSTR-1 warns about a missing HSN (`backend/app/modules/accounts/services/billing.py:396`, `backend/app/modules/accounts/services/gst_returns.py:142`).

## 5. Registers

`GET /accounts/gst/register?kind=sales|purchase&from_date=&to_date=` needs View on GST Registers & Returns. `kind` must be `sales` or `purchase`, else 400 "kind must be 'sales' or 'purchase'." (`backend/app/modules/accounts/routes/gst.py:18`, `backend/app/modules/accounts/routes/gst.py:24`, `backend/app/modules/accounts/routes/gst.py:26`, `backend/app/modules/accounts/routes/gst.py:27`). `from_date` and `to_date` are required (`backend/app/modules/accounts/routes/gst.py:21`, `backend/app/modules/accounts/routes/gst.py:22`).

### 5.1 Sales register

Posted sales invoices dated within the range, excluding opening-balance bills (`reference_type` `opening`), plus posted credit notes dated within the range (`backend/app/modules/accounts/services/gst_returns.py:44`, `backend/app/modules/accounts/services/gst_returns.py:46`, `backend/app/modules/accounts/services/gst_returns.py:48`, `backend/app/modules/accounts/services/opening.py:103`). Each row: document type (`invoice` or `credit_note`), number, date, party name, GSTIN, place of supply as "<code>-<state name>" (or "—"), reverse charge (always `False` for sales), taxable value, CGST, SGST, IGST and total. Credit notes appear as negative amounts (`backend/app/modules/accounts/services/gst_returns.py:37`, `backend/app/modules/accounts/services/gst_returns.py:53`, `backend/app/modules/accounts/services/gst_returns.py:55`, `backend/app/modules/accounts/services/gst_returns.py:57`, `backend/app/modules/accounts/services/gst_returns.py:72`, `backend/app/modules/accounts/services/gst_returns.py:76`).

### 5.2 Purchase register

Posted purchase invoices dated within the range, excluding opening bills (`invoice_type` `opening`), plus posted debit notes. The row's reverse-charge flag is the bill's flag; the total of a bill is taxable plus its GST plus round-off; debit notes appear negative (`backend/app/modules/accounts/services/gst_returns.py:58`, `backend/app/modules/accounts/services/gst_returns.py:60`, `backend/app/modules/accounts/services/gst_returns.py:62`, `backend/app/modules/accounts/services/gst_returns.py:66`, `backend/app/modules/accounts/services/gst_returns.py:68`, `backend/app/modules/accounts/services/gst_returns.py:70`, `backend/app/modules/accounts/services/gst_returns.py:71`).

Rows are sorted by date, then number; the totals are the sums of the rows (`backend/app/modules/accounts/services/gst_returns.py:78`, `backend/app/modules/accounts/services/gst_returns.py:79`). The screen labels document types "Invoice", "Credit note", "Debit note" and shows "Unregistered" for a missing GSTIN and "Yes" for reverse charge; empty text is "No posted documents in this date range." (`frontend/src/app/dashboard/finance/gst/page.tsx:23`, `frontend/src/app/dashboard/finance/gst/page.tsx:121`, `frontend/src/app/dashboard/finance/gst/page.tsx:123`, `frontend/src/app/dashboard/finance/gst/page.tsx:114`). The banner says "Output register: posted sales invoices and credit notes. Credit notes reduce your output tax, so they show as negative." or "Input register: posted purchase bills and debit notes. Debit notes (purchase returns) reverse input credit, so they show as negative." (`frontend/src/app/dashboard/finance/gst/page.tsx:89`, `frontend/src/app/dashboard/finance/gst/page.tsx:90`, `frontend/src/app/dashboard/finance/gst/page.tsx:91`).

## 6. GSTR-1 (outward supplies)

`GET /accounts/gst/gstr1?period=YYYY-MM` needs the GSTR-1 feature (view). The period defaults to the current month; a value that is not a month gives 400 "'<period>' is not a valid period — use YYYY-MM, e.g. 2026-10." (`backend/app/modules/accounts/routes/gst.py:14`, `backend/app/modules/accounts/routes/gst.py:31`, `backend/app/modules/accounts/routes/gst.py:32`, `backend/app/modules/accounts/services/fiscal.py:79`, `backend/app/modules/accounts/services/fiscal.py:85`). Invoices are those posted with an invoice date in the month, excluding opening bills; notes are posted credit notes with a note date in the month (`backend/app/modules/accounts/services/gst_returns.py:84`, `backend/app/modules/accounts/services/gst_returns.py:85`, `backend/app/modules/accounts/services/gst_returns.py:87`, `backend/app/modules/accounts/services/gst_returns.py:90`).

| Section in the response and on screen | What it holds | Source |
|---|---|---|
| `b2b`, screen "4A — B2B invoices" | Invoices to a customer with a GSTIN, invoice-wise: GSTIN, party, number, date, invoice value (total), place of supply, reverse charge "N", and a breakup by GST rate (taxable, CGST, SGST, IGST) | `backend/app/modules/accounts/services/gst_returns.py:98`, `backend/app/modules/accounts/services/gst_returns.py:102`, `backend/app/modules/accounts/services/gst_returns.py:103`, `frontend/src/app/dashboard/finance/gst/page.tsx:278` |
| `b2cl`, "5 — B2C Large (B2CL)" | Invoices with no customer GSTIN, inter-state, with a total above 100,000 | `backend/app/modules/accounts/services/gst_returns.py:19`, `backend/app/modules/accounts/services/gst_returns.py:104`, `backend/app/modules/accounts/services/gst_returns.py:105`, `frontend/src/app/dashboard/finance/gst/page.tsx:281` |
| `b2cs`, "7 — B2C Small (B2CS)" | All other invoices with no GSTIN, summed by place of supply and rate, with type `INTER` or `INTRA` | `backend/app/modules/accounts/services/gst_returns.py:106`, `backend/app/modules/accounts/services/gst_returns.py:107`, `backend/app/modules/accounts/services/gst_returns.py:109`, `frontend/src/app/dashboard/finance/gst/page.tsx:284` |
| `cdnr`, "9B — Credit notes, registered (CDNR)" | Credit notes with a party GSTIN: number, date, note type "C", original invoice number and date, note value, place of supply, rate breakup | `backend/app/modules/accounts/services/gst_returns.py:115`, `backend/app/modules/accounts/services/gst_returns.py:118`, `backend/app/modules/accounts/services/gst_returns.py:122`, `frontend/src/app/dashboard/finance/gst/page.tsx:314` |
| `cdnur`, "9B — Credit notes, unregistered (CDNUR)" | Credit notes with no party GSTIN | `backend/app/modules/accounts/services/gst_returns.py:122`, `frontend/src/app/dashboard/finance/gst/page.tsx:317` |
| `hsn_summary`, "12 — HSN-wise summary" | By HSN/SAC, unit quantity code and rate: quantity, taxable and tax; credit notes subtract; a blank HSN is shown as "—" on the API and "Missing" on screen; a blank unit is "OTH" | `backend/app/modules/accounts/services/gst_returns.py:124`, `backend/app/modules/accounts/services/gst_returns.py:125`, `backend/app/modules/accounts/services/gst_returns.py:127`, `backend/app/modules/accounts/services/gst_returns.py:129`, `frontend/src/app/dashboard/finance/gst/page.tsx:320`, `frontend/src/app/dashboard/finance/gst/page.tsx:331` |
| `documents`, "13 — Documents issued" | Lowest and highest issued `SI/` number, the number issued, and the cancelled count | `backend/app/modules/accounts/services/gst_returns.py:133`, `backend/app/modules/accounts/services/gst_returns.py:135`, `backend/app/modules/accounts/services/gst_returns.py:136`, `frontend/src/app/dashboard/finance/gst/page.tsx:351` |
| `warnings` | "<n> HSN summary row(s) have no HSN/SAC code — HSN is mandatory in GSTR-1 Table 12; add it on the invoice lines' items." | `backend/app/modules/accounts/services/gst_returns.py:138`, `backend/app/modules/accounts/services/gst_returns.py:142` |

Details:

- A customer is "registered" when the invoice carries a GSTIN. B2CL needs the invoice to be inter-state (the stored flag) and the total above the constant `B2CL_THRESHOLD` of 100,000, described in the code as the inter-state B2C value above which an invoice is reported invoice-wise from August 2024 (`backend/app/modules/accounts/services/gst_returns.py:19`, `backend/app/modules/accounts/services/gst_returns.py:104`).
- The rate breakup of a document groups its lines by GST rate and sums taxable, CGST, SGST, IGST per rate, sorted by rate (`backend/app/modules/accounts/services/gst_returns.py:26`, `backend/app/modules/accounts/services/gst_returns.py:34`).
- The documents section counts invoices whose number starts with `SI/`; cancelled invoices counted are those dated in the month whose number does not start with `DRAFT-` (`backend/app/modules/accounts/services/gst_returns.py:133`, `backend/app/modules/accounts/services/gst_returns.py:134`, `backend/app/modules/accounts/services/gst_returns.py:135`). The screen shows "Net issued" as issued minus cancelled (`frontend/src/app/dashboard/finance/gst/page.tsx:366`).
- The screen explains: "GSTR-1 reports your outward supplies for the month. Invoices to registered buyers go invoice-wise in B2B; inter-state invoices to unregistered buyers above ₹1 lakh in B2CL; all other unregistered sales are summed by state and rate in B2CS. These are working figures to key into (or upload to) the GST portal — the filing itself happens there." (`frontend/src/app/dashboard/finance/gst/page.tsx:269`, `frontend/src/app/dashboard/finance/gst/page.tsx:270`, `frontend/src/app/dashboard/finance/gst/page.tsx:271`, `frontend/src/app/dashboard/finance/gst/page.tsx:272`). The first sections B2B and "13 — Documents issued" are open; the others are collapsed (`frontend/src/app/dashboard/finance/gst/page.tsx:278`, `frontend/src/app/dashboard/finance/gst/page.tsx:351`).

## 7. GSTR-3B (summary)

`GET /accounts/gst/gstr3b?period=YYYY-MM` needs the GSTR-3B feature (view) (`backend/app/modules/accounts/routes/gst.py:37`, `backend/app/modules/accounts/routes/gst.py:38`). Each bucket holds taxable, IGST, CGST and SGST. The code builds:

| Response key and screen code | Content | Source |
|---|---|---|
| `outward_taxable_3_1_a`, "3.1(a)" "Outward taxable supplies (other than zero / nil rated / exempt)" | Lines of posted sales invoices of the month with a GST rate above zero, minus the lines of posted credit notes of the month | `backend/app/modules/accounts/services/gst_returns.py:158`, `backend/app/modules/accounts/services/gst_returns.py:163`, `backend/app/modules/accounts/services/gst_returns.py:167`, `frontend/src/app/dashboard/finance/gst/page.tsx:396` |
| `outward_nil_rated_3_1_c`, "3.1(c)" "Other outward supplies (nil rated, exempt)" | The same lines with a GST rate of zero | `backend/app/modules/accounts/services/gst_returns.py:163`, `backend/app/modules/accounts/services/gst_returns.py:167`, `frontend/src/app/dashboard/finance/gst/page.tsx:397` |
| `inward_reverse_charge_3_1_d`, "3.1(d)" "Inward supplies liable to reverse charge" | Taxable value and tax of posted reverse-charge purchase bills of the month | `backend/app/modules/accounts/services/gst_returns.py:172`, `backend/app/modules/accounts/services/gst_returns.py:173`, `frontend/src/app/dashboard/finance/gst/page.tsx:398` |
| `itc_reverse_charge_4_a_3`, "4(A)(3)" | Tax of those reverse-charge bills, as credit | `backend/app/modules/accounts/services/gst_returns.py:174`, `frontend/src/app/dashboard/finance/gst/page.tsx:399` |
| `itc_all_other_4_a_5`, "4(A)(5)" "ITC — all other ITC" | Tax of every other posted purchase bill of the month | `backend/app/modules/accounts/services/gst_returns.py:176`, `frontend/src/app/dashboard/finance/gst/page.tsx:400` |
| `itc_reversed_4_b`, "4(B)" "ITC reversed (debit notes / purchase returns)" | Tax of posted debit notes of the month | `backend/app/modules/accounts/services/gst_returns.py:177`, `backend/app/modules/accounts/services/gst_returns.py:179`, `frontend/src/app/dashboard/finance/gst/page.tsx:401` |
| `net_itc_4_c`, "4(C)" "Net ITC available (A − B)" | 4(A)(3) plus 4(A)(5) minus 4(B), per head | `backend/app/modules/accounts/services/gst_returns.py:180`, `backend/app/modules/accounts/services/gst_returns.py:181`, `backend/app/modules/accounts/services/gst_returns.py:182`, `frontend/src/app/dashboard/finance/gst/page.tsx:402` |
| `note` | "Input credit here is what the books claim. Match it with GSTR-2B on the portal before filing — only ITC appearing in 2B can be claimed." | `backend/app/modules/accounts/services/gst_returns.py:187` |

Opening-balance sales invoices and opening purchase bills are excluded; purchase bills of type `opening` are skipped (`backend/app/modules/accounts/services/gst_returns.py:161`, `backend/app/modules/accounts/services/gst_returns.py:170`). The screen header text reads "GSTR-3B is the monthly summary return on which tax is actually paid. Table 3.1 is your tax liability (outward supplies plus reverse-charge purchases); table 4 is the input credit you claim against it." and the note of the response is shown as a warning above the table (`frontend/src/app/dashboard/finance/gst/page.tsx:408`, `frontend/src/app/dashboard/finance/gst/page.tsx:409`, `frontend/src/app/dashboard/finance/gst/page.tsx:413`).

The figures come from the posted documents of the month, not from the ledger balances. The return can therefore differ from the ledgers when journals are posted directly to the GST ledgers.

## 8. ITC set-off

### 8.1 Preview

`GET /accounts/gst/setoff?period=YYYY-MM` needs the ITC set-off feature (view) and returns the computation without the ledger ids. It reads the balances of the GST ledgers (CGST, SGST and IGST input and output, and the reverse-charge payable) as at the last day of the period, cumulative from the beginning of the books (not only the activity of the month) (`backend/app/modules/accounts/routes/gst.py:43`, `backend/app/modules/accounts/routes/gst.py:44`, `backend/app/modules/accounts/routes/gst.py:47`, `backend/app/modules/accounts/services/gst_returns.py:191`, `backend/app/modules/accounts/services/gst_returns.py:194`):

- Input ledgers: balance = debits minus credits. Output ledgers and the reverse-charge payable ledger: credits minus debits (`backend/app/modules/accounts/services/gst_returns.py:198`).
- Credit = the input balances, never below zero. Liability = the output balances, never below zero (`backend/app/modules/accounts/services/gst_returns.py:213`, `backend/app/modules/accounts/services/gst_returns.py:214`).

The utilisation follows the order the code attributes to rule 88A of the CGST rules (`backend/app/modules/accounts/services/gst_returns.py:202`, `backend/app/modules/accounts/services/gst_returns.py:217`, `backend/app/modules/accounts/services/gst_returns.py:224`):

1. IGST credit against IGST liability, then CGST liability, then SGST liability.
2. CGST credit against CGST liability, then IGST liability.
3. SGST credit against SGST liability, then IGST liability.

Each step uses the smaller of the credit left and the liability left, rounded to two places, and is recorded only when above zero (`backend/app/modules/accounts/services/gst_returns.py:217`, `backend/app/modules/accounts/services/gst_returns.py:218`, `backend/app/modules/accounts/services/gst_returns.py:219`). CGST credit never pays SGST and the reverse. Reverse-charge tax is paid in cash only: `cash_payable.rcm` is the reverse-charge ledger balance (not below zero) (`backend/app/modules/accounts/services/gst_returns.py:208`, `backend/app/modules/accounts/services/gst_returns.py:209`, `backend/app/modules/accounts/services/gst_returns.py:232`).

The response holds `period`, `as_of`, `ledger_balances`, `utilisation` (credit of, paid against, amount), `cash_payable` (IGST, CGST, SGST, RCM), `credit_carried_forward` and `already_posted` (`backend/app/modules/accounts/services/gst_returns.py:230`, `backend/app/modules/accounts/services/gst_returns.py:231`, `backend/app/modules/accounts/services/gst_returns.py:232`, `backend/app/modules/accounts/services/gst_returns.py:233`, `backend/app/modules/accounts/services/gst_returns.py:234`).

### 8.2 Posting

`POST /accounts/gst/setoff?period=YYYY-MM` needs the ITC set-off feature with the action approve (an un-customised role inherits it from GST Registers & Returns > Edit; an administrator needs the grant like everyone else, because approve is a decision action). The period is required (`backend/app/modules/accounts/routes/gst.py:51`, `backend/app/modules/accounts/routes/gst.py:52`, `backend/app/core/features/accounts_b.py:78`, `backend/app/core/features/accounts_b.py:79`, `backend/app/core/permission_registry.py:749`, `backend/app/core/permission_registry.py:759`). `post_setoff` checks:

| Check | Message (400) | Source |
|---|---|---|
| Not already posted for the period (a posted journal of type `gst_setoff` for the period that is not a reversal) | "The GST set-off for <period> is already posted (<entry number>). Reverse it first to redo it." | `backend/app/modules/accounts/services/gst_returns.py:238`, `backend/app/modules/accounts/services/gst_returns.py:248`, `backend/app/modules/accounts/services/gst_returns.py:250` |
| There is something to set off | "Nothing to set off for <period> — there's no input credit and output tax to adjust against each other." | `backend/app/modules/accounts/services/gst_returns.py:252`, `backend/app/modules/accounts/services/gst_returns.py:253` |
| The journal is postable | The financial-year, lock-date and period-close messages of the ledger engine | `backend/app/modules/accounts/service.py:171`, `backend/app/modules/accounts/service.py:172` |

The entry is dated the last day of the period, has posting type `gst_setoff` and the description "GST input credit set off against output tax — <period>" (`backend/app/modules/accounts/services/gst_returns.py:262`, `backend/app/modules/accounts/services/gst_returns.py:263`). It has no source document. Lines (`backend/app/modules/accounts/services/gst_returns.py:255`, `backend/app/modules/accounts/services/gst_returns.py:260`, `backend/app/modules/accounts/services/gst_returns.py:261`):

| Line | Account | Side | Amount |
|---|---|---|---|
| One per head paid | Output ledger of the head paid against (`cgst_output`, `sgst_output`, `igst_output`), remark "<HEAD> output set off <period>" | Debit | Sum of the utilisation steps that paid that head |
| One per head used | Input ledger of the credit used (`cgst_input`, `sgst_input`, `igst_input`), remark "<HEAD> credit utilised <period>" | Credit | Sum of the utilisation steps that used that head |

The route writes the audit entry "<user> posted the GST set-off for <period> (<entry number>)." on the journal entry and returns the journal id, the entry number and the amount (total debit) (`backend/app/modules/accounts/routes/gst.py:54`, `backend/app/modules/accounts/routes/gst.py:55`, `backend/app/modules/accounts/routes/gst.py:57`). The set-off posting does not pay anything to the government. The screen tells the user to "Pay the remaining cash portion via Payments → Expense payment, debiting the output tax ledgers." (`frontend/src/app/dashboard/finance/gst/page.tsx:483`).

To redo a set-off the user reverses the journal. The journals module describes reversals ([journal-entries-and-vouchers.md](journal-entries-and-vouchers.md)). A reversal keeps posting type `gst_setoff` but is not counted as a set-off (`backend/app/modules/accounts/services/gst_returns.py:240`, `backend/app/modules/accounts/services/gst_returns.py:241`, `backend/app/modules/accounts/services/gst_returns.py:242`).

### 8.3 Screen

The ITC Set-off screen shows: a "Return period (month)" field, "Refresh", and a "Post set-off" button (label "Set-off already posted" once posted, "Posting…" while busy; disabled when already posted or when there is nothing to use) for a user with the approve grant. A user without it sees "Posting the set-off needs 'Approve' on Finance & Accounting › GST › ITC set-off — ask an admin to tick it on your role." (`frontend/src/app/dashboard/finance/gst/page.tsx:486`, `frontend/src/app/dashboard/finance/gst/page.tsx:489`, `frontend/src/app/dashboard/finance/gst/page.tsx:492`, `frontend/src/app/dashboard/finance/gst/page.tsx:494`, `frontend/src/app/dashboard/finance/gst/page.tsx:496`). Cards: "Cash payable (as of <date>)" and "Credit carried forward". Tables: "Ledger balances at period end", "Utilisation (in Rule 88A order)", "Cash payable after set-off" and "Credit carried forward" (`frontend/src/app/dashboard/finance/gst/page.tsx:506`, `frontend/src/app/dashboard/finance/gst/page.tsx:507`, `frontend/src/app/dashboard/finance/gst/page.tsx:510`, `frontend/src/app/dashboard/finance/gst/page.tsx:531`, `frontend/src/app/dashboard/finance/gst/page.tsx:551`, `frontend/src/app/dashboard/finance/gst/page.tsx:562`). The confirmation reads "Post GST set-off for <period>?" with a message about the journal date, the ledgers and that the cash portion must still be paid separately via Payments (`frontend/src/app/dashboard/finance/gst/page.tsx:576`, `frontend/src/app/dashboard/finance/gst/page.tsx:577`). After posting the screen says "Set-off for <period> posted as <entry number> (₹<amount>)." (`frontend/src/app/dashboard/finance/gst/page.tsx:467`).

## 9. Routes

All under `/api/v1/accounts/gst`; the generated list is [Finance API](../../03-reference/api/accounts.md) (`backend/app/main.py:825`, `backend/app/modules/accounts/routes/gst.py:11`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /accounts/gst/register` | GST Registers & Returns (view) | Sales or purchase register | `backend/app/modules/accounts/routes/gst.py:18`, `backend/app/modules/accounts/routes/gst.py:24` |
| `GET /accounts/gst/gstr1` | GSTR-1 (view) | GSTR-1 working figures | `backend/app/modules/accounts/routes/gst.py:31`, `backend/app/modules/accounts/routes/gst.py:32` |
| `GET /accounts/gst/gstr3b` | GSTR-3B (view) | GSTR-3B working figures | `backend/app/modules/accounts/routes/gst.py:37`, `backend/app/modules/accounts/routes/gst.py:38` |
| `GET /accounts/gst/setoff` | ITC set-off (view) | Set-off preview | `backend/app/modules/accounts/routes/gst.py:43`, `backend/app/modules/accounts/routes/gst.py:44` |
| `POST /accounts/gst/setoff` | ITC set-off (approve) | Post the set-off | `backend/app/modules/accounts/routes/gst.py:51`, `backend/app/modules/accounts/routes/gst.py:52` |

These reports are not data-scoped: "a scoped total would silently be a wrong total", so they stay gated by the tab and feature permissions (`backend/app/modules/accounts/access.py:10`, `backend/app/modules/accounts/access.py:11`, `backend/app/modules/accounts/access.py:12`).

## 10. Who can do what

| Action | Permission | Source |
|---|---|---|
| Open the GST tab and the registers | GST Registers & Returns > View | `backend/app/modules/accounts/routes/gst.py:24`, `backend/app/core/permission_registry.py:275` |
| Open GSTR-1 | GST Registers & Returns > GSTR-1 (view); inherited from the tab View until the role is customised | `backend/app/core/features/accounts_b.py:74`, `backend/app/core/features/accounts_b.py:75` |
| Open GSTR-3B | GST Registers & Returns > GSTR-3B (view) | `backend/app/core/features/accounts_b.py:76`, `backend/app/core/features/accounts_b.py:77` |
| Preview the set-off | GST Registers & Returns > ITC set-off (view) | `backend/app/core/features/accounts_b.py:78`, `backend/app/core/features/accounts_b.py:79` |
| Post the set-off | GST Registers & Returns > ITC set-off (approve; inherits the tab's Edit) | `backend/app/core/features/accounts_b.py:79`, `backend/app/core/features/accounts_b.py:80` |
| Maintain GST rates | GST Rates > Create, Edit (Masters group) | `backend/app/modules/accounts/routes/account_setup.py:188`, `backend/app/modules/accounts/routes/account_setup.py:202` |

The tab actions of GST Registers & Returns are View, Edit, Export and Print; the tab of GST Rates has View, Create, Edit and Delete (`backend/app/core/permission_registry.py:254`, `backend/app/core/permission_registry.py:275`). There is no notification event for the GST set-off or for the returns.

## 11. What exists and what is not built

### 11.1 Exists

| Item | Status in code | Source |
|---|---|---|
| Sales and purchase GST registers | Built, date-range, documents plus notes | `backend/app/modules/accounts/services/gst_returns.py:41` |
| GSTR-1 working figures: B2B, B2CL, B2CS, credit notes registered and unregistered, HSN summary, documents issued | Built, one month | `backend/app/modules/accounts/services/gst_returns.py:83` |
| GSTR-3B working figures: 3.1(a), 3.1(c), 3.1(d), 4(A)(3), 4(A)(5), 4(B), 4(C) | Built, one month | `backend/app/modules/accounts/services/gst_returns.py:146` |
| Monthly ITC set-off in the order of rule 88A, with a posted journal | Built | `backend/app/modules/accounts/services/gst_returns.py:202`, `backend/app/modules/accounts/services/gst_returns.py:245` |
| GSTIN validation with the check character; place of supply; CGST/SGST vs IGST split | Built | `backend/app/modules/accounts/services/gst.py:33`, `backend/app/modules/accounts/services/gst.py:108` |
| GST rate master | Built | `backend/app/modules/accounts/models/settings.py:93` |
| Credit note GST reduction deadline (30 November after the financial year) | Built | `backend/app/modules/accounts/services/notes.py:24` |
| E-invoice and e-way bill fields on the sales invoice | Captured, shown, not used by the returns | `backend/app/modules/accounts/models/ar_transaction.py:55` |

### 11.2 Not built

Each item below was looked for in the GST service, routes and screen and is not there:

- Filing: no upload to or call of the GST portal, no JSON export in the portal's format and no return acknowledgement. The code calls the output "working figures" (`backend/app/modules/accounts/services/gst_returns.py:1`; no export or download in `frontend/src/app/dashboard/finance/gst/page.tsx`).
- GSTR-2B: no import of the supplier-uploaded data and no matching against the books. The 3B response only warns the user to match by hand (`backend/app/modules/accounts/services/gst_returns.py:187`).
- GSTR-1 tables other than those listed: no table for exports with or without tax, supplies to SEZ, deemed exports, nil-rated, exempt and non-GST outward supplies (table 8), amendments (table 9A), advances received and adjusted (tables 11A and 11B), or e-commerce supplies. Sales to a customer in another country land in B2CL or B2CS like any other unregistered supply (`backend/app/modules/accounts/services/gst_returns.py:95`, `backend/app/modules/accounts/services/gst_returns.py:140`).
- Reverse charge on outward supplies: the register shows no, GSTR-1 writes "N" (`backend/app/modules/accounts/services/gst_returns.py:54`, `backend/app/modules/accounts/services/gst_returns.py:100`).
- GSTR-3B tables other than the rows listed in section 7: no 3.1(b) zero-rated, 3.2 inter-state supplies to unregistered, composition and UIN holders, 4(A)(1), 4(A)(2) and 4(A)(4), 4(D) ineligible ITC, 5 exempt inward, 5.1 interest and late fee, or 6 payment of tax (`backend/app/modules/accounts/services/gst_returns.py:185`, `backend/app/modules/accounts/services/gst_returns.py:186`).
- ITC eligibility: all posted purchase tax that is not reverse charge goes to "all other ITC". The code has no blocked-credit rule, no import of goods or services category, and no proportionate reversal (`backend/app/modules/accounts/services/gst_returns.py:175`, `backend/app/modules/accounts/services/gst_returns.py:176`).
- Payment of the cash tax to the government: not part of the set-off; the user records it as an expense payment (`frontend/src/app/dashboard/finance/gst/page.tsx:483`).
- Tax deducted or collected at source (TDS and TCS): no function or ledger role for it in the files covered; the ledger roles list has no TDS or TCS role (`backend/app/modules/accounts/models/settings.py:12`, `backend/app/modules/accounts/models/settings.py:66`).
- E-invoice generation, QR code and e-way bill generation (see [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md), section 7).
- Export and print of any GST screen: the tab lists the actions, nothing uses them (`backend/app/core/permission_registry.py:275`).
- Notification events for the GST set-off or for return due dates: none declared in the Finance events (`backend/app/core/events/accounts.py:15`, `backend/app/core/events/accounts_b.py:14`).
- Composition-scheme taxation of the company: no switch; the company profile has only a GSTIN and a state (`backend/app/modules/accounts/services/gst.py:85`).

## 12. Code observations

1. GSTR-1 reports the invoice value as the invoice total including tax and round-off, and B2CL compares that total (tax included) with the constant of 100,000; the code does not say whether the threshold is meant with or without tax (`backend/app/modules/accounts/services/gst_returns.py:99`, `backend/app/modules/accounts/services/gst_returns.py:104`, `backend/app/modules/accounts/services/gst_returns.py:19`).
2. GSTR-1 has no row for a foreign-currency (export) invoice; the invoice goes to B2B when the customer has a GSTIN, otherwise to B2CL or B2CS by its inter-state flag. The place-of-supply code `96` exists in the state table only (`backend/app/modules/accounts/services/gst.py:22`, `backend/app/modules/accounts/services/gst_returns.py:102`).
3. The "13 — Documents issued" section counts only sales invoices. Credit-note and debit-note number series are not reported (`backend/app/modules/accounts/services/gst_returns.py:133`, `backend/app/modules/accounts/services/gst_returns.py:136`).
4. The cancelled count of the documents section excludes numbers that start with `DRAFT-`, and a cancelled invoice cannot have a real number (only drafts are cancelled), so the count is non-zero only for legacy rows (`backend/app/modules/accounts/services/gst_returns.py:134`, `backend/app/modules/accounts/service.py:1120`).
5. The set-off reads ledger balances at the period end, cumulative, while GSTR-1 and GSTR-3B read the documents of the month. A journal posted by hand to a GST ledger changes the set-off but not the returns (`backend/app/modules/accounts/services/gst_returns.py:194`, `backend/app/modules/accounts/services/gst_returns.py:84`, `backend/app/modules/accounts/services/gst_returns.py:159`).
6. `POST /accounts/gst/setoff` requires `period` while the GSTR-1, GSTR-3B and set-off preview routes default to the current month (`backend/app/modules/accounts/routes/gst.py:14`, `backend/app/modules/accounts/routes/gst.py:52`).
7. The check "already posted" runs before the journal is created, without a lock, but a partial unique index `uq_je_one_gst_setoff_per_period` allows one live (posted, not reversed) set-off journal per accounting period, so a simultaneous second post fails and the error is mapped to "The GST set-off for <period> is already posted — reload the page. Reverse it first to redo it." (`backend/app/modules/accounts/services/gst_returns.py:248`, `backend/app/modules/accounts/models/journal_entry.py:45`, `backend/app/modules/accounts/models/journal_entry.py:56`, `backend/app/modules/accounts/service.py:83`, `backend/app/modules/accounts/service.py:84`, `backend/alembic/versions/b7d3f1a9c2e4_gl_posting_idempotency.py:52`).
8. GST on a debit note against a reverse-charge bill is posted to the reverse-charge payable ledger, but GSTR-3B 4(B) subtracts the tax of every posted debit note, including those against reverse-charge bills (`backend/app/modules/accounts/services/notes.py:162`, `backend/app/modules/accounts/services/gst_returns.py:177`, `backend/app/modules/accounts/services/gst_returns.py:179`).
9. The GST rate on credit and debit notes is not checked against the active rates (section 3.5).

## Open questions

- Are the GSTR-1 and GSTR-3B figures compared with the portal each month, and which differences does the finance team see? The code gives no reconciliation; the practice is outside the code.
- Is the set-off posted every month, and is the cash portion paid as an expense payment as the screen advises? Only the code path was read.
- Does the company have export, SEZ or advance-receipt transactions that GSTR-1 does not cover? The code has no tables for them.
