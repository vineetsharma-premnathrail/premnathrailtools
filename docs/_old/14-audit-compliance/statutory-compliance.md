---
doc_id: ERP-AUD-003
title: Statutory compliance
category: Audit and compliance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Finance lead, auditors, the company's CA, project lead
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Statutory compliance

## 1. Purpose
This document states what the Finance and Accounting module does for Indian statutory duties today, what it deliberately leaves out, and where a professional must confirm the position. It describes software behaviour. It is not tax or legal advice. **Every legal point below needs confirmation with the company's CA.**

## 2. Summary
| Area | What the portal does | Position |
|---|---|---|
| GST on documents | Purchase invoices, sales invoices, debit notes and credit notes carry HSN or SAC code, taxable amount, GST rate and the split into CGST, SGST and IGST. The split is computed on the server from the rate and the place of supply, never taken from the browser. | In scope. Confirm rate and place-of-supply rules with the CA. |
| GST reports | GST registers, GSTR-1 and GSTR-3B **working figures**, and a monthly input-credit set-off entry | Working reports for preparing returns. Not filing. |
| Input credit check | The books show the credit the books claim. It must be matched against what suppliers uploaded before filing. | CA to confirm the process |
| E-invoice and e-way bill | **Fields only**: IRN, acknowledgement number and date, e-way bill number and date are captured on the sales invoice. No connection to the government invoice portal. | By owner decision 2026-10-06. Whether e-invoicing is mandatory (turnover threshold) is unconfirmed: confirm with the CA. |
| TDS and TCS | **Out of scope.** Vendors are paid gross. A "TDS Payable" ledger exists and may be used in manual journals. | By owner decision 2026-10-06. Confirm with the CA that the company has no deduction duty that the portal must support. |
| Books | Double-entry ledger; reports sum journal lines; ledgers resolved by ledger role, never fixed codes; periodic inventory with closing-stock valuation posted at period end and reversed next day | By owner decision 2026-10-06 (Tally-like flows). Confirm inventory method with the CA. |
| Financial year | 1 April to 31 March, maintained in Company Info > Financial Year; if none is set the April to March year is derived | In scope |
| Voucher numbering | `<PREFIX>/<FY>/<NNNN>`, for example `JV/2026-27/0001`; one running sequence per prefix per financial year, kept under a lock so two users never get the same number | In scope. Confirm series rules with the CA. |
| Period lock | Closed periods and locked years refuse postings (section 4) | In scope |
| MSME supplier payments | Vendors carry MSME category, activity and Udyam validity; the 45-day (15 days with no written agreement) payment limit and year-end unpaid amounts are reported | In scope. Confirm treatment with the CA. |
| GSTIN | One GSTIN belongs to one vendor; a new or changed GSTIN already used by another vendor is refused with the vendor's name. GSTIN lookup can fill vendor and customer forms from an external lookup service. | By owner decision 2026-11-14. The database-level unique index is pending. |
| Payroll and statutory payroll returns | Outside the portal (payroll runs in ADP) | By owner decision. HR holds PAN, UAN and ESIC numbers as records only. |

## 3. GST details
| Item | Behaviour |
|---|---|
| Line fields | HSN or SAC code, quantity, unit, rate, discount, taxable amount, GST rate, CGST, SGST, IGST, ledger, cost centre, internal order, item link |
| Sales invoice header | Place-of-supply state code, billing and shipping details, IRN, acknowledgement number and date, e-way bill number and date |
| Totals | Computed on the server. A legacy single-amount invoice still trusts the client's GST amount (open review item). |
| GSTR-1 working figures | Rate-wise breakup, HSN summary; inter-state consumer invoices above 1,00,000 reported invoice-wise (threshold in code) |
| GSTR-3B working figures | Outward tax and input credit from the books |
| Set-off | A monthly set-off journal can be computed and posted (permission-controlled) |
| Company registrations | Legal and tax details (CIN, PAN, TAN, GSTIN, registrations) live in Company Info under a separate feature grant |

## 4. Financial year, period close and lock
```mermaid
flowchart TD
  P[Posting date] --> F{Inside a defined financial year?}
  F -- no --> X1[Refused: names the missing year and where to add it]
  F -- yes --> C{Year closed?}
  C -- yes --> X2[Refused: year is closed; admin must reopen]
  C -- no --> L{Date on or before the lock date?}
  L -- yes --> X3[Refused: books locked up to that date]
  L -- no --> K{Accounting period closed?}
  K -- yes --> X4[Refused for locked ledger balances]
  K -- no --> OK[Posted]
```
*Figure 1: checks before a posting. Table equivalent below.*

| Check | Source | Message idea |
|---|---|---|
| A financial year covers the date | `accounts/services/fiscal.py` | "No financial year covers <date>. Ask an admin to add it under Company Info > Financial Years before posting on that date." |
| Year is open | same | "Financial year <code> is closed - nothing can be posted ... An admin must reopen it ... if a correction is genuinely needed." |
| After the lock date | same | "Books for <code> are locked up to <date> - post on a later date, or ask an admin to move the lock date." |
| Period is open | `accounts/models/period_close.py`, journal posting | Closing a period locks the ledger balances for it and stops postings to accounts untouched in that period. A period with no row is open. |

Controls on the controls: closing and reopening periods and years go through approval types ("Accounting period close", "Financial year close") when those workflows are on; reopening records who, when and why; SOD-07 warns when the same person creates journals and closes periods; changes to financial years are audited.

## 5. Books and inventory
- Every system posting resolves its ledger through a ledger role (Account Determination), so changing a ledger is a setting, not a code change.
- Reports sum journal lines, not a cached balance table.
- Inventory is periodic. Perpetual postings from goods receipts are not made (by owner decision). Do not add them without asking.
- Vendors are the vendor master; customers are CRM organizations as sub-ledgers on control accounts.

## 6. Deliberately not in scope (by owner decision)
| Item | Decision | Revisit when |
|---|---|---|
| TDS and TCS deduction | Out of scope, 2026-10-06 | CA says a deduction duty exists |
| E-invoice and e-way bill API | Fields only, 2026-10-06 | Turnover crosses the e-invoicing threshold, or the CA requires it |
| Perpetual inventory | Not built, 2026-10-06 | CA or auditor requires it |
| Payroll | In ADP | Owner decides to bring payroll in |
| Filing of GST returns | Working figures only | |

## 7. What an auditor can inspect
| Need | Where |
|---|---|
| Journals with maker, approver and time | Finance journal entries and the approval history; Audit Logs |
| Vendor master changes | Audit Logs, entity "vendor" |
| Year and period state | Company Info > Financial Year; Finance period close |
| Ledger role mapping | Finance settings (Account Determination), audited |
| GST working reports | Finance GST reports |

## Open points
- Confirm with the company's CA: e-invoice applicability, TDS and TCS position, inventory method, voucher series rules, MSME treatment, retention period for books and records.
- verify: that financial years are defined in production (the derived April to March year is a fallback).
- verify: GST report permissions and ids in the [Permission catalogue](../12-reference/permissions.md) (Finance and Accounting).
- Review items touching this area: payment runs and bank-statement booking bypass approval; legacy invoice trusts a client GST amount; number series use text maximum and break after 9999 (hygiene item).

## Related documents
- [Finance module overview](../02-modules/finance/FINANCE_MODULE_OVERVIEW.md) · [Finance standards plan](../02-modules/finance/FINANCE_STANDARDS_PLAN.md)
- [Controls and segregation of duties](controls-and-segregation-of-duties.md) · [Audit trail](audit-trail.md) · [Compliance register](compliance-register.md)
- [Permission catalogue](../12-reference/permissions.md) · [Approval types](../12-reference/approval-types.md)
