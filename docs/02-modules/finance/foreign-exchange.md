---
doc_id: ERP-MOD-FIN-012
title: Finance - Currencies, exchange rates and foreign-exchange revaluation
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance team, approvers, sales and procurement users who price in a foreign currency, developers, administrators
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/accounts/routes/fx.py, backend/app/modules/accounts/services/fx.py, backend/app/modules/accounts/models/fx.py, backend/app/modules/accounts/schemas/fx.py, backend/app/modules/accounts/service.py, backend/app/modules/accounts/services/vouchers.py, backend/app/modules/accounts/models/vendor_invoice.py, backend/app/modules/accounts/models/ar_transaction.py, backend/app/modules/accounts/models/payment_transaction.py, backend/app/modules/products/pricing.py, backend/app/modules/products/routes/price_conditions.py, backend/app/core/features/accounts_b.py, backend/app/core/permission_registry.py, frontend/src/app/dashboard/finance/currencies/page.tsx, frontend/src/components/finance/DocCurrencyFields.tsx, frontend/src/lib/financeAssetsFxApi.ts
---

# Finance - Currencies, exchange rates and foreign-exchange revaluation

This document covers the currency master, the exchange rates by date, how a foreign-currency purchase bill, sales invoice or party voucher uses a rate, the realised exchange difference posted when a foreign bill is settled, and the month-end revaluation of open foreign-currency bills. The ledger, vouchers, vendor invoices, customer invoices and payments themselves are described in [general-ledger-and-accounts.md](general-ledger-and-accounts.md), [journal-entries-and-vouchers.md](journal-entries-and-vouchers.md), [vendor-invoices-and-three-way-match.md](vendor-invoices-and-three-way-match.md), [customer-invoicing-and-billing.md](customer-invoicing-and-billing.md) and [payments-and-payment-runs.md](payments-and-payment-runs.md). Period locks are described in [period-close-and-fiscal.md](period-close-and-fiscal.md).

Generated references: [Finance API](../../03-reference/api/accounts.md), [Finance tables](../../03-reference/database/accounts.md), [permissions](../../03-reference/permissions.md).

## 1. Place in the business flow

This is part of the Finance step at the end of the core flow. The books are kept in Indian rupees (INR). A document in another currency keeps its own currency, the rate it was booked at and its amount in that currency, and every journal line is in INR (`backend/app/modules/accounts/models/fx.py:1`, `backend/app/modules/accounts/services/fx.py:1`).

The same currency master also decides which currencies may be used on product price conditions in the Products module, and the rate table converts prices between currencies there (section 8).

## 2. Screens and tabs

The page is `/dashboard/finance/currencies`, shown in the Finance navigation as "Currencies & FX" on the permission-matrix tab `currencies`. Its sub-tabs are listed in the table below (`frontend/src/components/finance/FinanceNav.tsx:27`, `frontend/src/app/dashboard/finance/currencies/page.tsx:22`, `frontend/src/app/dashboard/finance/currencies/page.tsx:24`).

| Sub-tab | Permission-matrix key | Purpose | Main actions | Source |
|---|---|---|---|---|
| Currencies & Rates | `currencies` | Currency master with the latest bank rate and date, and the table of rates | "+ Add currency" (create right), "+ Add rate" (feature `exchange_rates`, create), "Deactivate" or "Activate" a currency (edit right) | `frontend/src/app/dashboard/finance/currencies/page.tsx:41`, `frontend/src/app/dashboard/finance/currencies/page.tsx:47` |
| Revaluation | `currencies.revaluation` (the feature `revaluation`) | Preview of the month-end revaluation, posted runs | Month field, "Post revaluation…", "Cancel" on a posted run | `frontend/src/app/dashboard/finance/currencies/page.tsx:42`, `frontend/src/app/dashboard/finance/currencies/page.tsx:161` |

**Currencies & Rates.** A banner explains: "A rate is INR for 1 unit of the currency, in force from its date until the next one. Bills, invoices and vouchers in a foreign currency use the bank rate on their date unless a rate is typed on the document; use the customs rate (CBIC notification) for imports / exports where needed." The currency table shows Code, Name (with "(inactive)"), "Latest bank rate", "From". An empty master shows "No foreign currency yet — use + Add currency." The rate table shows Date, Currency, Type, "Rate (₹)", Source, and the empty text "No rates entered yet." (`frontend/src/app/dashboard/finance/currencies/page.tsx:82`, `frontend/src/app/dashboard/finance/currencies/page.tsx:91`, `frontend/src/app/dashboard/finance/currencies/page.tsx:93`, `frontend/src/app/dashboard/finance/currencies/page.tsx:106`, `frontend/src/app/dashboard/finance/currencies/page.tsx:108`).

The "Add currency" sheet asks for Code (3 letters, uppercased on send), Name and an optional Symbol; its button is disabled until the code has 3 characters and a name exists. The "Add exchange rate" sheet asks for Currency (active currencies only), Date (default today), "Rate (₹)", Type (`Bank` or `Customs`) and an optional Source; its button is disabled until a currency and a rate are filled (`frontend/src/app/dashboard/finance/currencies/page.tsx:65`, `frontend/src/app/dashboard/finance/currencies/page.tsx:118`, `frontend/src/app/dashboard/finance/currencies/page.tsx:133`, `frontend/src/app/dashboard/finance/currencies/page.tsx:141`, `frontend/src/app/dashboard/finance/currencies/page.tsx:149`).

**Revaluation.** A banner explains the posting and the reversal on the 1st and states that advances are not revalued ("non-monetary, AS 11"). The user types a month as YYYY-MM (default the current month); the preview loads for a valid month. Two cards show "Unrealised gain" and "Unrealised loss" and the button "Post revaluation…" is enabled only when the preview has at least one item. The post sheet is titled "Post FX revaluation — <month>" with a "Closing rates" section: one optional field per currency in the preview, "<CUR> closing rate" with the hint "Blank = master rate <rate>". The preview table shows Document ("Bill" or "Invoice" plus number), Party, Currency, "Open (FC)", "Booking rate", "Book value", "Closing rate", Revalued and "Gain / (loss)". A second table, "Posted revaluations", shows Month, Journal (link), Gain, Loss, Status ("Posted" or "Cancelled") and a "Cancel" link for a posted run. The cancel sheet is titled "Cancel FX revaluation <month>" with the message "Posts the mirror journal on the same month end (with the same next-day reversal) so both days net to zero. The month can then be revalued again." and a required reason (`frontend/src/app/dashboard/finance/currencies/page.tsx:162`, `frontend/src/app/dashboard/finance/currencies/page.tsx:174`, `frontend/src/app/dashboard/finance/currencies/page.tsx:197`, `frontend/src/app/dashboard/finance/currencies/page.tsx:207`, `frontend/src/app/dashboard/finance/currencies/page.tsx:210`, `frontend/src/app/dashboard/finance/currencies/page.tsx:214`, `frontend/src/app/dashboard/finance/currencies/page.tsx:232`, `frontend/src/app/dashboard/finance/currencies/page.tsx:245`, `frontend/src/app/dashboard/finance/currencies/page.tsx:258`).

The preview shown on this screen uses the master rates only. The typed closing rates are sent only when posting (`frontend/src/lib/financeAssetsFxApi.ts:168`, `frontend/src/lib/financeAssetsFxApi.ts:170`).

**Document screens.** The purchase, sales and payments screens show a currency selector and a rate field through the shared component `useDocCurrency`. The selector appears only when the currency master has at least one active currency. The rate field is labelled "Rate (₹ per <CUR>)" with the placeholder "From rate master", and the screen suggests the master rate for the document date when the currency is picked. A voucher also asks "Amount (<CUR>)"; its rupee amount is then the foreign amount times the rate and the plain amount field is disabled (`frontend/src/components/finance/DocCurrencyFields.tsx:13`, `frontend/src/components/finance/DocCurrencyFields.tsx:21`, `frontend/src/components/finance/DocCurrencyFields.tsx:31`, `frontend/src/components/finance/DocCurrencyFields.tsx:40`, `frontend/src/app/dashboard/finance/payments/page.tsx:169`, `frontend/src/app/dashboard/finance/payments/page.tsx:564`).

## 3. Master data

### Currency (`accounts_currencies`)

| Field | Rule | Source |
|---|---|---|
| `code` | 3 characters, unique, ISO 4217. The migration that created the table inserts USD, EUR, GBP, JPY, CNY and AED (`backend/alembic/versions/cfbe9f919704_fi_asset_accounting_and_foreign_currency.py:50`, `backend/alembic/versions/cfbe9f919704_fi_asset_accounting_and_foreign_currency.py:78`) | `backend/app/modules/accounts/models/fx.py:31` |
| `name` | Up to 80 characters | `backend/app/modules/accounts/models/fx.py:32` |
| `symbol` | Up to 8 characters, optional | `backend/app/modules/accounts/models/fx.py:33` |
| `is_active` | Default true | `backend/app/modules/accounts/models/fx.py:34` |

INR is the books currency and is not in the master (`BOOKS_CURRENCY = "INR"`) (`backend/app/modules/accounts/models/fx.py:17`).

### Exchange rate (`accounts_exchange_rates`)

One row means: 1 unit of `currency` = `rate` INR, from `rate_date` until the next rate of the same type. The key `(currency, rate_date, rate_type)` is unique (`backend/app/modules/accounts/models/fx.py:37`, `backend/app/modules/accounts/models/fx.py:42`).

| Field | Rule | Source |
|---|---|---|
| `currency` | 3 characters, indexed | `backend/app/modules/accounts/models/fx.py:45` |
| `rate_date` | Date | `backend/app/modules/accounts/models/fx.py:46` |
| `rate_type` | `bank` (the bank's telegraphic-transfer rate, used for payments, receipts and revaluation) or `customs` (the CBIC notified rate, meant for valuing imports and exports) | `backend/app/modules/accounts/models/fx.py:18`, `backend/app/modules/accounts/models/fx.py:20` |
| `rate` | Numeric with 18 digits and 6 decimals | `backend/app/modules/accounts/models/fx.py:24`, `backend/app/modules/accounts/models/fx.py:48` |
| `source` | Free text up to 100 characters | `backend/app/modules/accounts/models/fx.py:49` |
| `created_by_id` | The user who first set the rate | `backend/app/modules/accounts/models/fx.py:50` |

### Revaluation run (`accounts_fx_revaluations`)

| Field | Meaning | Source |
|---|---|---|
| `accounting_period` | `YYYY-MM`, indexed | `backend/app/modules/accounts/models/fx.py:67` |
| `revaluation_date` | The last day of the month | `backend/app/modules/accounts/models/fx.py:68` |
| `rates` | JSON of the closing rate used per currency | `backend/app/modules/accounts/models/fx.py:69` |
| `lines` | JSON snapshot of every open item revalued | `backend/app/modules/accounts/models/fx.py:70` |
| `total_gain`, `total_loss` | Money | `backend/app/modules/accounts/models/fx.py:71` |
| `status` | `posted` or `reversed`; the screen labels `reversed` as "Cancelled" | `backend/app/modules/accounts/models/fx.py:21`, `backend/app/modules/accounts/models/fx.py:73`, `frontend/src/app/dashboard/finance/currencies/page.tsx:27` |
| `journal_entry_id` | The journal that was posted | `backend/app/modules/accounts/models/fx.py:74` |
| `reversal_reason` | The reason typed on cancel | `backend/app/modules/accounts/models/fx.py:75` |

A partial unique index allows only one run in status `posted` per period (`backend/app/modules/accounts/models/fx.py:61`).

## 4. Rate sources and lookup

### Where rates come from

The only source of a rate is a person typing it in the "Add exchange rate" sheet (`POST /accounts/fx/rates`) or typing it on a document. A search of the backend application code for any automatic rate feed or external rate service finds none (`backend/app/modules/accounts/routes/fx.py:84`, `backend/app/modules/accounts/services/fx.py:83`).

Setting a rate for a currency, date and type that already exists overwrites the rate and the source of that row; no history of the old value is kept, apart from the audit entry (`backend/app/modules/accounts/services/fx.py:92`, `backend/app/modules/accounts/services/fx.py:94`). Rates are rounded to 6 decimals (`backend/app/modules/accounts/services/fx.py:95`).

### Which rate applies on a date

`rate_on(currency, date, rate_type)` returns the rate with the latest date on or before the given date, for the given type. INR always returns 1.0. When none exists it fails with: "No <type> exchange rate for <CUR> on or before <dd-Mon-yyyy> — enter the day's rate under Finance › Masters › Currencies & FX, or type the rate on the document." (`backend/app/modules/accounts/services/fx.py:57`).

`resolve_rate(currency, date, typed_rate)` is used by documents. For INR the rate must be empty, 0 or 1, otherwise "An INR document has exchange rate 1 — clear the rate, or pick the foreign currency." For a foreign currency a typed rate is used when given (it must be above 0 or "The exchange rate must be greater than zero (INR for 1 <CUR>)."), rounded to 6 decimals; with no typed rate the master rate on the document date is used (`backend/app/modules/accounts/services/fx.py:70`).

Documents always look up the `bank` rate type: `rate_on` is called with its default and `resolve_rate` passes no type. The `customs` type is stored and listed, but no document, voucher, pricing or revaluation code reads it. Only the lookup endpoint can ask for it (section 5) (`backend/app/modules/accounts/services/fx.py:57`, `backend/app/modules/accounts/services/fx.py:80`, `backend/app/modules/accounts/routes/fx.py:96`).

### Currency checks

`normalise_currency` upper-cases and trims the code (empty means INR). For a foreign code it requires an entry in the master: "Currency '<CUR>' isn't in the currency master — add it under Finance › Masters › Currencies & FX first." and requires it to be active: "Currency '<CUR>' is inactive — re-activate it under Finance › Masters › Currencies & FX." (`backend/app/modules/accounts/services/fx.py:45`).

`set_rate` runs these checks in order: the currency (above), "INR is the books currency — its rate is always 1.", the rate type ("Rate type must be one of: bank, customs."), and a rate above 0 ("The rate must be greater than zero (INR for 1 unit of the currency).") (`backend/app/modules/accounts/services/fx.py:85`, `backend/app/modules/accounts/services/fx.py:86`, `backend/app/modules/accounts/services/fx.py:88`, `backend/app/modules/accounts/services/fx.py:90`).

## 5. Routes

All routes are under `/accounts/fx`. A service `ValueError` becomes 400 with its text (`backend/app/modules/accounts/routes/fx.py:19`, `backend/app/modules/accounts/routes/_common.py:25`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| `GET /currencies` | View on any of the tabs `currencies`, `purchase_invoices`, `sales_invoices`, `payments` | The currency master, each row with `latest_rate` and `latest_rate_date` (latest `bank` rate), ordered by code | `backend/app/modules/accounts/routes/fx.py:34`, `backend/app/modules/accounts/routes/fx.py:22` |
| `POST /currencies` | Tab `currencies`, action `create`. Answers 201 | Add a currency. The code is trimmed and upper-cased | `backend/app/modules/accounts/routes/fx.py:40` |
| `PATCH /currencies/{id}` | Tab `currencies`, action `edit` | Change name, symbol or `is_active` (code cannot change). Audit entry `updated` | `backend/app/modules/accounts/routes/fx.py:58`, `backend/app/modules/accounts/schemas/fx.py:12` |
| `GET /rates` | Tab `currencies` (view) | Rates, filters `currency`, `from_date`, `to_date`; newest date first, then currency; at most 500 rows | `backend/app/modules/accounts/routes/fx.py:71`, `backend/app/modules/accounts/routes/fx.py:81` |
| `POST /rates` | Feature `exchange_rates`, action `create` on tab `currencies`. Answers 201 | Set a rate (create or overwrite). Audit entry `updated` with text "<user> set the <type> rate of <CUR> on <dd-Mon-yyyy> to <rate>." | `backend/app/modules/accounts/routes/fx.py:84`, `backend/app/modules/accounts/routes/fx.py:90` |
| `GET /rate?currency=&on=&rate_type=` | View on any of the tabs `currencies`, `purchase_invoices`, `sales_invoices`, `payments` | The rate in force on a date; `rate_type` defaults to `bank` and is not validated here. Returns `currency`, `on`, `rate_type`, `rate` | `backend/app/modules/accounts/routes/fx.py:96` |
| `GET /revaluations/preview?period=` | Feature `revaluation`, action `view` | Revaluation preview at master rates for a period | `backend/app/modules/accounts/routes/fx.py:105` |
| `GET /revaluations` | Feature `revaluation`, action `view` | All runs, newest period first | `backend/app/modules/accounts/routes/fx.py:112` |
| `POST /revaluations` | Feature `revaluation`, action `approve`. Answers 201 | Post a revaluation (`accounting_period`, optional `rates` map). Audit entry `posted` with "(gain <x>, loss <y>)" | `backend/app/modules/accounts/routes/fx.py:118`, `backend/app/modules/accounts/routes/fx.py:123` |
| `POST /revaluations/{id}/cancel` | Feature `revaluation`, action `cancel` | Cancel a posted run with a reason. Audit entry `reversed` | `backend/app/modules/accounts/routes/fx.py:129`, `backend/app/modules/accounts/routes/fx.py:134` |

The currency-create route returns these refusals (`backend/app/modules/accounts/routes/fx.py:44`).

| Case | Message |
|---|---|
| Code not 3 letters | 400 "'<code>' isn't an ISO currency code — use 3 letters, e.g. USD, EUR, JPY." |
| INR | 400 "INR is the books currency — it needs no entry here." |
| Already present | 400 "Currency <CUR> is already in the master." |
| Unknown id on update | 404 "Currency not found — reload the page." |

The `GET /currencies` and `GET /rate` endpoints let a purchase, sales or payments user read the master and the rate without the currencies tab (`backend/app/modules/accounts/routes/fx.py:36`, `backend/app/modules/accounts/routes/fx.py:98`).

## 6. Who can do what

The matrix tab `currencies` has the actions view, create, edit, approve, export. A comment in the registry says approve means the month-end revaluation (`backend/app/core/permission_registry.py:260`). Two features sit under it (`backend/app/core/features/accounts_b.py:83`).

| Action | Permission | Data scope | Source |
|---|---|---|---|
| See the Currencies & FX page | `accounts:currencies:view` | None | `backend/app/modules/accounts/routes/fx.py:73` |
| Add a currency | `accounts:currencies:create` | None | `backend/app/modules/accounts/routes/fx.py:41` |
| Activate or deactivate a currency | `accounts:currencies:edit` | None | `backend/app/modules/accounts/routes/fx.py:60` |
| Add or change an exchange rate | Feature `exchange_rates`: create (inherits tab create) | None | `backend/app/core/features/accounts_b.py:85`, `backend/app/modules/accounts/routes/fx.py:86` |
| See, preview the revaluation | Feature `revaluation`: view | None | `backend/app/core/features/accounts_b.py:88`, `backend/app/modules/accounts/routes/fx.py:107` |
| Post the revaluation | Feature `revaluation`: approve (inherits tab approve) | None | `backend/app/modules/accounts/routes/fx.py:120` |
| Cancel a revaluation | Feature `revaluation`: cancel (maps to tab approve) | None | `backend/app/core/features/accounts_b.py:89`, `backend/app/modules/accounts/routes/fx.py:131` |
| Use a foreign currency on a bill, invoice or voucher | The permission for that document; the currency list and rate lookup need view on one of the purchase, sales or payments tabs | The document's own | `backend/app/modules/accounts/routes/fx.py:36` |

The role feature file states that the role matrix decides FX revaluation (dated 2026-11-14 in its header) (`backend/app/core/features/accounts_b.py:9`).

## 7. Documents in a foreign currency

### How a purchase bill or sales invoice uses a rate

Both document services call `document_currency` before computing GST (`backend/app/modules/accounts/service.py:756`, `backend/app/modules/accounts/service.py:1004`).

1. The currency is normalised (section 4) and the rate resolved from the typed rate or the master rate on the invoice date (`backend/app/modules/accounts/services/fx.py:133`).
2. INR documents pass through unchanged with rate 1.0 (`backend/app/modules/accounts/services/fx.py:135`).
3. A foreign document must have line items: "A <CUR> document needs line items (quantity x rate in <CUR>) — the single-amount entry is INR only." (`backend/app/modules/accounts/services/fx.py:138`).
4. The totals in the foreign currency are computed on a copy of the lines with the interstate (IGST) basis, giving `fc_taxable` and `fc_tax` (`backend/app/modules/accounts/services/fx.py:141`).
5. Each line's rate is converted to INR (rate times the exchange rate, rounded to 4 decimals) and its discount amount (rounded to 2 decimals). The caller then computes GST and posts in INR in the normal way (`backend/app/modules/accounts/services/fx.py:143`).
6. `stamp` writes currency and exchange rate on the document. For a foreign document `amount_fc` is the taxable amount plus tax (taxable only for a reverse-charge purchase bill) and `amount_due_fc` equals it. For INR both are empty (`backend/app/modules/accounts/services/fx.py:118`, `backend/app/modules/accounts/service.py:837`, `backend/app/modules/accounts/service.py:1055`).

The routes pass `currency` and `exchange_rate` from the purchase-bill payload; the sales invoice route spreads its whole payload, which carries the same two fields (`backend/app/modules/accounts/routes/vendor_invoices.py:157`, `backend/app/modules/accounts/routes/ar_transactions.py:106`, `backend/app/modules/accounts/schemas/ar_transaction.py:31`, `backend/app/modules/accounts/schemas/vendor_invoice.py:25`).

Document columns: `currency` (3 characters, default `INR`), `exchange_rate` (18,6, default 1), `amount_fc` (money, null for INR), and on a purchase bill and a sales invoice `amount_due_fc` as well. On a voucher `currency`, `exchange_rate` and `amount_fc` (`backend/app/modules/accounts/models/vendor_invoice.py:82`, `backend/app/modules/accounts/models/ar_transaction.py:75`, `backend/app/modules/accounts/models/payment_transaction.py:96`).

### How a voucher uses a rate

`voucher_currency` is called by `create_voucher` (`backend/app/modules/accounts/services/vouchers.py:233`). A voucher can be in a foreign currency only when its type is `vendor` or `customer`: "Only a vendor payment or a customer receipt can be in a foreign currency — record expenses, other receipts and contras in INR." The foreign amount is the typed `amount_fc` or, if absent, the INR amount divided by the rate; it must be above 0: "Enter the amount in <CUR> (amount_fc) for a foreign-currency voucher." The INR amount of the voucher is `amount_fc x rate`, rounded to 2 decimals (`backend/app/modules/accounts/services/fx.py:151`, `backend/app/modules/accounts/services/fx.py:159`, `backend/app/modules/accounts/services/fx.py:162`). The voucher stores currency, rate and foreign amount (`backend/app/modules/accounts/services/vouchers.py:313`). The payments route passes the three fields (`backend/app/modules/accounts/routes/payments.py:339`).

## 8. Other users of the rate table

| Where | Use | Source |
|---|---|---|
| Product price conditions | A price may be set in any active currency of the master; `normalise_currency` validates it and a refusal comes back as 422 with the service text | `backend/app/modules/products/pricing.py:193`, `backend/app/modules/products/routes/price_conditions.py:124` |
| Price converter | `GET` convert: a price in one currency is converted to INR at the rate on the day, then to every active currency; a currency with no rate returns no amount and the note "No exchange rate for <CUR> yet — enter it under Finance › Masters › Currencies & FX." | `backend/app/modules/products/routes/price_conditions.py:117`, `backend/app/modules/products/routes/price_conditions.py:138` |
| Purchase, sales and payments screens | Currency selector and suggested rate | `frontend/src/components/finance/DocCurrencyFields.tsx:13` |

The pricing logic belongs to the Products module and is not described further here.

## 9. Money rules: posting entries

### 9.1 Realised exchange difference on settlement

Rule from the module header (AS 11 / Ind AS 21 para 28): when a foreign bill is settled by a voucher in the same currency at a different rate, the bill is cleared at its booking rate and the voucher gives up the INR at its own rate; the gap is an exchange gain or loss posted on the party's control ledger (`backend/app/modules/accounts/services/fx.py:1`).

`allocate` (the settlement of a bill by a voucher or advance) calls `split_settlement` when the source is a posted voucher or advance (`backend/app/modules/accounts/services/vouchers.py:574`, `backend/app/modules/accounts/services/vouchers.py:581`).

| Step | Rule | Source |
|---|---|---|
| Both INR | No FX handling; returns nothing | `backend/app/modules/accounts/services/fx.py:183` |
| Currencies differ | Refused: "Invoice '<no>' is in <CUR> but voucher '<no>' is in <CUR2> — settle a foreign bill with a voucher in the same currency (enter the <CUR> amount and the bank's rate on the voucher), so the exchange difference is worked out and booked." (This applies also when one side is INR and the other is foreign.) | `backend/app/modules/accounts/services/fx.py:186` |
| Foreign amount settled | The typed `amount_fc`, otherwise the INR amount divided by the voucher rate, rounded to 2 decimals | `backend/app/modules/accounts/services/fx.py:191` |
| Over the open foreign amount of the bill | "Invoice '<no>' has only <CUR> <x> open; can't settle <CUR> <y>." (tolerance 0.005) | `backend/app/modules/accounts/services/fx.py:194` |
| Over what the voucher has left | "Voucher '<no>' has only <CUR> <x> left to allocate." | `backend/app/modules/accounts/services/fx.py:196` |
| INR that clears the bill | The whole open INR amount if the whole foreign amount is settled, otherwise foreign amount x the bill's booking rate (capped at the open INR amount) | `backend/app/modules/accounts/services/fx.py:198` |
| INR the voucher gives up | The whole unallocated INR of the voucher if all of it is used, otherwise foreign amount x the voucher's rate (capped) | `backend/app/modules/accounts/services/fx.py:199` |
| Difference (positive = gain) | Vendor bill: bill INR minus voucher INR. Customer invoice: voucher INR minus invoice INR | `backend/app/modules/accounts/services/fx.py:200` |

After the allocation, `reduce_open_fc` lowers the bill's open foreign amount: to 0 when the INR due reaches 0, otherwise by the foreign amount (for notes and write-offs the foreign amount is the INR amount at the booking rate). `restore_open_fc` does the reverse, capped at the bill's foreign total (`backend/app/modules/accounts/services/vouchers.py:658`, `backend/app/modules/accounts/services/fx.py:204`, `backend/app/modules/accounts/services/fx.py:214`).

`post_fx_difference` stamps the allocation with `source_amount`, `amount_fc` and `fx_difference` and then posts a journal when the absolute difference is at least 0.01 (below that, nothing is posted but the figures are kept) (`backend/app/modules/accounts/services/fx.py:222`, `backend/app/modules/accounts/services/fx.py:226`, `backend/app/modules/accounts/services/fx.py:227`).

| Case | Debit | Credit | Source |
|---|---|---|---|
| Vendor bill, gain | Accounts payable control of the vendor (the vendor's own reconciliation ledger, else the `ap_control` role), tagged with the vendor | Ledger role `fx_gain` | `backend/app/modules/accounts/services/fx.py:235`, `backend/app/modules/accounts/services/fx.py:246` |
| Vendor bill, loss | Ledger role `fx_loss` | Accounts payable control of the vendor | `backend/app/modules/accounts/services/fx.py:245` |
| Customer invoice, gain | Accounts receivable control of the customer (the customer's reconciliation ledger, else `ar_control`), tagged with the customer | `fx_gain` | `backend/app/modules/accounts/services/fx.py:240` |
| Customer invoice, loss | `fx_loss` | Accounts receivable control of the customer | `backend/app/modules/accounts/services/fx.py:245` |

The journal is posted by the general posting function with the posting type `fx_difference`, voucher type `journal`, dated the latest of the allocation date, the voucher date and the bill's invoice date. Its reference is `payment_allocation_fx` with the allocation id. The description reads "Exchange gain|loss on <fc> <CUR> — <invoice no> booked @ <rate> settled by <voucher no> @ <rate>". The journal id is stored on the allocation (`backend/app/modules/accounts/services/fx.py:228`, `backend/app/modules/accounts/services/fx.py:248`, `backend/app/modules/accounts/services/vouchers.py:687`, `backend/app/modules/accounts/models/journal_entry.py:17`). The default ledgers of the roles are `fx_gain` "4150 Foreign exchange gain — realised" and `fx_loss` "5650 Foreign exchange loss — realised" (`backend/app/modules/accounts/models/settings.py:48`).

When a settlement is released, the journal is reversed through `reverse_journal_entry` with the reason "Settlement removed — exchange difference undone" (or the given reason), dated the later of today and the journal's date, if it is still `posted` (`backend/app/modules/accounts/services/fx.py:256`, `backend/app/modules/accounts/services/vouchers.py:753`, `backend/app/modules/accounts/services/vouchers.py:762`).

Period locks apply: the journal goes through `post_journal_entry`, which refuses a date in a closed period or outside a postable financial year (`backend/app/modules/accounts/service.py:171`, `backend/app/modules/accounts/service.py:139`).

### 9.2 Month-end revaluation (unrealised difference)

Open foreign bills (monetary items) are restated at the closing rate on the last day of the month. The unrealised difference is posted on that day and reversed on the 1st of the next month. Advances are non-monetary and are not revalued: the preview reads only posted purchase bills and posted sales invoices (`backend/app/modules/accounts/services/fx.py:15`, `backend/app/modules/accounts/services/fx.py:290`).

**Preview** (`backend/app/modules/accounts/services/fx.py:286`).

1. The month end comes from the period bounds of `YYYY-MM`.
2. For each posted vendor bill and each posted sales invoice in a foreign currency, dated on or before the month end, the open amount at the month end is worked out from the allocations dated on or before it. The open INR is the INR total less settled INR; the open foreign amount is the foreign total less the foreign amount settled (an allocation without a foreign amount counts as INR divided by the booking rate). A bill with 0.009 or less INR open is skipped (`backend/app/modules/accounts/services/fx.py:269`, `backend/app/modules/accounts/services/fx.py:281`).
3. The closing rate per currency is the typed rate, otherwise the master `bank` rate on or before the month end. A currency with no rate makes the whole preview fail: "No closing rate for <CURs> on or before <dd-Mon-yyyy> — enter the month-end rate under Finance › Masters › Currencies & FX (or on the revaluation form)." (`backend/app/modules/accounts/services/fx.py:298`, `backend/app/modules/accounts/services/fx.py:326`).
4. `revalued_inr` = open foreign amount x closing rate; `difference` = revalued minus book INR. The gain or loss effect is the difference for a receivable and its negative for a payable (a receivable worth more is a gain, a payable that grew is a loss) (`backend/app/modules/accounts/services/fx.py:306`, `backend/app/modules/accounts/services/fx.py:309`).
5. The result lists each item (document type, id, number, party, currency, booking rate, open foreign amount, book INR, closing rate, revalued INR, difference, gain or loss) with `total_gain` and `total_loss`, rounded to 2 decimals.

**Posting** (`backend/app/modules/accounts/services/fx.py:343`).

| Step | Rule and message | Source |
|---|---|---|
| One run per period | "Foreign-currency revaluation for <period> is already posted — cancel it first to run it again." | `backend/app/modules/accounts/services/fx.py:346` |
| Items | Only items whose difference is 0.01 or more in absolute value are posted. If none: "Nothing to revalue for <period> — no open foreign-currency bill differs from its booking value at the closing rate." The run row stores all preview items, including the small ones | `backend/app/modules/accounts/services/fx.py:351`, `backend/app/modules/accounts/services/fx.py:353`, `backend/app/modules/accounts/services/fx.py:357` |
| Race | If two users post together: "The revaluation for <period> was just posted by someone else — reload the page." (the unique index decides) | `backend/app/modules/accounts/services/fx.py:363` |

Journal lines, one per item plus one summary line per direction (`backend/app/modules/accounts/services/fx.py:364`).

| Line | Debit | Credit | Source |
|---|---|---|---|
| Receivable item, value up | Customer control ledger (tagged with the customer) | | `backend/app/modules/accounts/services/fx.py:369`, `backend/app/modules/accounts/services/fx.py:371` |
| Receivable item, value down | | Customer control ledger | `backend/app/modules/accounts/services/fx.py:371` |
| Payable item, value up | | Vendor control ledger (tagged with the vendor) | `backend/app/modules/accounts/services/fx.py:373` |
| Payable item, value down | Vendor control ledger | | `backend/app/modules/accounts/services/fx.py:373` |
| Total gains | | Ledger role `fx_unrealised_gain` for the sum of gains | `backend/app/modules/accounts/services/fx.py:380` |
| Total losses | Ledger role `fx_unrealised_loss` for the sum of losses | | `backend/app/modules/accounts/services/fx.py:382` |

The party control ledger is the party's own reconciliation ledger or else `ap_control` or `ar_control` (`backend/app/modules/accounts/services/fx.py:333`). Each line carries the remark "FX revaluation <period> — <invoice no> <open fc> <CUR> @ <rate>". The default ledgers of the roles are `fx_unrealised_gain` "4151 Foreign exchange gain — unrealised (month-end revaluation)" and `fx_unrealised_loss` "5651 Foreign exchange loss — unrealised (month-end revaluation)" (`backend/app/modules/accounts/services/fx.py:367`, `backend/app/modules/accounts/models/settings.py:50`).

The entry is posted dated the month end with the posting type `fx_revaluation`, voucher type `journal`, the description "Foreign-currency revaluation <period> (reverses <dd-Mon-yyyy>)", the reference `fx_revaluation` with the run id, and `auto_reverse_on` the next day (`backend/app/modules/accounts/services/fx.py:383`).

**How the reversal works.** The posting function accepts an `auto_reverse_on` date, which must be after the posting date ("The auto-reverse date must be after the posting date (an accrual reverses in the next period)."). Immediately after posting, it creates the reversing entry in the same transaction, dated `auto_reverse_on`. The original is set to `reversed` at once and the reversal carries the next day's date. No scheduled job is involved. Posting the revaluation therefore also needs the next day's period and financial year to be postable at the time of posting (`backend/app/modules/accounts/service.py:173`, `backend/app/modules/accounts/service.py:194`, `backend/app/modules/accounts/service.py:359`, `backend/app/modules/accounts/service.py:366`).

**Cancel** (`backend/app/modules/accounts/services/fx.py:392`).

| Rule | Message | Source |
|---|---|---|
| Only a posted run | "Only a posted revaluation can be cancelled." | `backend/app/modules/accounts/services/fx.py:399` |
| A reason is required | "Give a reason for cancelling the revaluation — it goes on the audit trail." (the request schema also requires the field) | `backend/app/modules/accounts/services/fx.py:401`, `backend/app/modules/accounts/schemas/fx.py:32` |
| Newest first | "Cancel the later revaluation for <period> first — revaluations are undone newest first." | `backend/app/modules/accounts/services/fx.py:405` |

The cancel posts the mirror of the original journal (debits and credits swapped) on the same month-end date with the posting type `fx_revaluation`, the description "Cancellation of FX revaluation <period>: <reason>", the reference `fx_revaluation_cancel` and the same next-day auto-reversal, so both days net to zero. The run becomes `reversed` with the reason stored. The month can then be revalued again (`backend/app/modules/accounts/services/fx.py:409`, `backend/app/modules/accounts/services/fx.py:413`, `backend/app/modules/accounts/services/fx.py:417`).

### 9.3 Rounding

| Item | Rounding | Source |
|---|---|---|
| Exchange rate | 6 decimals | `backend/app/modules/accounts/services/fx.py:79`, `backend/app/modules/accounts/services/fx.py:95` |
| Line rate converted to INR | 4 decimals | `backend/app/modules/accounts/services/fx.py:145` |
| Discount converted to INR | 2 decimals | `backend/app/modules/accounts/services/fx.py:146` |
| Foreign and INR amounts | 2 decimals (`_r`) | `backend/app/modules/accounts/services/fx.py:39` |
| Tolerance on foreign amounts | 0.005 (`FC_TOL`) | `backend/app/modules/accounts/services/fx.py:36` |
| Smallest posted difference | 0.01 | `backend/app/modules/accounts/services/fx.py:227`, `backend/app/modules/accounts/services/fx.py:351` |

### 9.4 Tax

GST on a foreign-currency document is computed on the INR lines after conversion, in the normal way, so the tax amounts are in INR. The foreign-currency tax shown in `amount_fc` is computed separately on an interstate basis (`backend/app/modules/accounts/services/fx.py:141`, `backend/app/modules/accounts/service.py:1013`). GST rules are described in [gst-and-tax.md](gst-and-tax.md).

## 10. Numbering

| Item | Format | Source |
|---|---|---|
| Currency, rate, revaluation run | Database ids; the run is identified by its month | `backend/app/modules/accounts/models/fx.py:28`, `backend/app/modules/accounts/models/fx.py:66` |
| Journals of an exchange difference or a revaluation | Normal journal numbers, voucher type `journal` | `backend/app/modules/accounts/services/fx.py:248`, `backend/app/modules/accounts/services/fx.py:383` |

## 11. Approvals

The approval engine is not used here. Posting a revaluation needs the feature permission `revaluation: approve`, and one person with that permission posts and also may cancel; there is no second approver and no maker-checker rule in the revaluation code (`backend/app/modules/accounts/routes/fx.py:118`, `backend/app/modules/accounts/services/fx.py:343`).

## 12. Links to other modules

| Reads from or writes to | What | Source |
|---|---|---|
| Vendor invoices | Foreign bills get currency, rate and foreign amounts; revaluation reads their open amounts | `backend/app/modules/accounts/service.py:756`, `backend/app/modules/accounts/services/fx.py:290` |
| Customer invoices | Foreign invoices (export invoices) likewise | `backend/app/modules/accounts/service.py:1004`, `backend/app/modules/accounts/models/ar_transaction.py:74` |
| Payments | Foreign vouchers and the exchange difference on settlement | `backend/app/modules/accounts/services/vouchers.py:233`, `backend/app/modules/accounts/services/vouchers.py:574` |
| General ledger | Journals of the two kinds; the party control ledgers; the four FX ledger roles | `backend/app/modules/accounts/services/fx.py:222`, `backend/app/modules/accounts/services/fx.py:343` |
| Vendors, CRM organizations | The party's reconciliation ledger and name | `backend/app/modules/accounts/services/fx.py:236`, `backend/app/modules/accounts/services/fx.py:241` |
| Products | Price currencies and the price converter | `backend/app/modules/products/pricing.py:193`, `backend/app/modules/products/routes/price_conditions.py:117` |

## 13. Rules and limits (summary)

- The currency code must be exactly 3 letters and cannot be INR (`backend/app/modules/accounts/routes/fx.py:44`).
- A rate is above 0 and has 6 decimals (`backend/app/modules/accounts/services/fx.py:90`).
- A foreign document needs line items (`backend/app/modules/accounts/services/fx.py:138`).
- Only vendor payments and customer receipts can be in a foreign currency (`backend/app/modules/accounts/services/fx.py:159`).
- A foreign bill is settled only by a voucher in the same currency (`backend/app/modules/accounts/services/fx.py:185`).
- One posted revaluation per month; cancel newest first (`backend/app/modules/accounts/services/fx.py:346`, `backend/app/modules/accounts/services/fx.py:403`).
- The rate list endpoint returns at most 500 rows (`backend/app/modules/accounts/routes/fx.py:81`).

## 14. Code observations

- **Customs rate is stored but never used.** The type `customs` can be saved and listed, the screen banner mentions it, but no valuation, document, revaluation or price code requests it; every lookup defaults to `bank` (`backend/app/modules/accounts/models/fx.py:19`, `backend/app/modules/accounts/services/fx.py:57`).
- **Messages name a place that is not where the screen is.** Many messages say "Finance › Masters › Currencies & FX". The Currencies & FX page is its own item in the Finance navigation, not under Masters (`backend/app/modules/accounts/services/fx.py:51`, `frontend/src/components/finance/FinanceNav.tsx:27`).
- **The preview endpoint ignores typed rates.** The route takes only `period`, though the service accepts a rates map. The screen therefore previews at master rates and the typed closing rates apply only on posting, so the total posted can differ from the total shown (`backend/app/modules/accounts/routes/fx.py:106`, `backend/app/modules/accounts/services/fx.py:286`).
- **Automatic reversal is immediate.** The entry that "reverses on the 1st" is created at posting time with the date of the 1st and the original is marked `reversed` at once (section 9.2) (`backend/app/modules/accounts/service.py:194`).
- **The rate-type query parameter is not validated** on `GET /rate`; an unknown type simply finds no rate and answers the "No <type> exchange rate ..." message (`backend/app/modules/accounts/routes/fx.py:97`).
- **Mixed INR and foreign settlement is refused.** Settling an INR bill with a foreign-currency voucher, or the reverse, is refused by `split_settlement` (`backend/app/modules/accounts/services/fx.py:185`).
- **No delete of rates or currencies.** No route deletes a currency or a rate; a currency can only be deactivated. An inactive currency still keeps its existing documents, but `normalise_currency` refuses it on new ones (`backend/app/modules/accounts/routes/fx.py:58`, `backend/app/modules/accounts/services/fx.py:52`).
- **Revaluation reads only two document types.** Credit notes, debit notes, advances and unallocated foreign vouchers are not revalued (`backend/app/modules/accounts/services/fx.py:290`).
- **The currency selector on documents is hidden when the master is empty**, so a foreign document cannot be started from the screen until a currency exists (`frontend/src/components/finance/DocCurrencyFields.tsx:31` returns nothing when `currencies.length === 0`).

## 15. Not built or switched off

- No automatic download or import of rates (section 4).
- No rate history screen beyond the list of rates; an overwritten rate keeps only the audit entry text (`backend/app/modules/accounts/routes/fx.py:90`).
- No export of rates or revaluations: the tab lists `export` among its actions, and no route here produces a file (`backend/app/core/permission_registry.py:260`).
- No foreign-currency expense, other-receipt or contra voucher (`backend/app/modules/accounts/services/fx.py:159`).
- No revaluation of bank accounts held in a foreign currency; the bank account's `currency` field is not read by this code (`backend/app/modules/accounts/models/bank_account.py:33`).

## Open questions

- Which currencies, rates and revaluation runs exist in the live database cannot be read from the code. The creating migration seeds USD, EUR, GBP, JPY, CNY and AED as active currencies, with no rates (`backend/alembic/versions/cfbe9f919704_fi_asset_accounting_and_foreign_currency.py:50`, `backend/alembic/versions/cfbe9f919704_fi_asset_accounting_and_foreign_currency.py:78`).
- The live Ledger Settings mapping of the roles `fx_gain`, `fx_loss`, `fx_unrealised_gain` and `fx_unrealised_loss` cannot be read from the code. The code defaults are 4150, 5650, 4151 and 5651 (`backend/app/modules/accounts/models/settings.py:48`).
- Whether the customs rate is meant to be used by a future import or export valuation is not stated in the code beyond the comment on the type (`backend/app/modules/accounts/models/fx.py:19`).
- Whether a revaluation should need a second approver is not stated; the code lets one holder of the permission post and cancel (`backend/app/modules/accounts/routes/fx.py:118`).
