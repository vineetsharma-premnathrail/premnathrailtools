---
doc_id: ERP-SEC-004
title: Security review 2026-11 (category summary)
category: Security
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Project lead, sponsor, auditors
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Security review 2026-11 (category summary)

## 1. Purpose
This is the shareable summary of the independent security review done on 2026-11-25. It holds scores, counts, themes and priorities only. The detailed reports contain attack steps and stay outside the shared documents. This summary has no payloads, code, addresses or secret values.

## 2. Scope and method
| Item | Detail |
|---|---|
| Date | 2026-11-25 (second independent full review) |
| Method | Read-only code review by module reviewers; the lead re-read every High finding in code. No exploit was run and no secret value was printed. |
| Standards used | OWASP Top 10 (2021); DPDP Act 2023 assumed as the privacy reference |
| Surface | About 2,000 API routes; the Next.js front end; Microsoft sign-in, Teams silent sign-in and the Android app; no-login email approval links; 7-day document share links; Excel, CSV and ZIP imports; SharePoint through an application identity |
| Not reviewed | R&D calculators (out of scope by project rule); Quality modules that are not live; depth of costing, currency and voucher-series internals; most mobile code beyond sign-in and update; parts of HR leave and attendance |
| Not scored | Production settings, owner decisions and hygiene items |

## 3. Score and grade
**50 out of 100, grade D (weak).** Verdict: the foundations (sessions, approval engine, stock ledger) are solid, but money-and-data controls have gaps.

Scoring rubric: each category starts at 10 and loses 4 per Critical, 2.5 per High, 1 per Medium and 0.25 per Low finding. No Critical finding exists, so the cap that applies to a High finding (74) does not limit the score.

| Category | Weight | Score out of 10 | Status |
|---|---|---|---|
| Authentication and sessions | 15 | 4.0 | Red |
| Authorization and data access | 20 | 0.0 | Red |
| Input handling and injection | 15 | 6.5 | Amber |
| Secrets and cryptography | 10 | 9.8 | Green |
| File upload, download and exports | 10 | 7.8 | Amber |
| Business logic and approvals | 10 | 0.0 | Red |
| Configuration and headers | 5 | 9.0 | Green |
| Dependencies | 5 | 5.3 | Amber |
| Logging, audit and error handling | 5 | 9.0 | Green |
| Infrastructure and CI/CD | 5 | 9.8 | Green |

Expected score after the "fix now" group in section 6: about 60 out of 100, grade C (just). Authorization and Business logic stay at 0 until their Medium findings are closed.

## 4. Finding counts
| Critical | High | Medium | Low | Total |
|---|---|---|---|---|
| 0 | 6 | 28 | 26 | 60 |

## 4a. Re-review of 2026-11-26 (third review)
The code was reviewed again the next day by six independent reviewers, after the first security fixes were made in the working tree. **Those fixes are not pushed: production still runs the older code (score 50).** Source: the 2026-11-26 scorecard and report files in the repository root (read-only; they hold the detail, including steps, and must stay inside the team).

| Item | 2026-11-25 (production code) | 2026-11-26 (local code with fixes) |
|---|---|---|
| Score and grade | 50 / 100, D | 59 / 100, D (just under C) |
| Findings | 0 Critical, 6 High, 28 Medium, 26 Low | 0 Critical, 0 High (one item needs verification), 24 Medium, 45 Low |
| Authentication & sessions | 4.0 | 5.3 |
| Authorization & data access | 0.0 | 3.0 |
| Input handling & injection | 6.5 | 6.8 |
| Secrets & cryptography | 9.8 | 9.5 |
| File upload/download & exports | 7.8 | 8.3 |
| Business logic & approvals | 0.0 | 0.0 |
| Configuration & headers | 9.0 | 8.8 |
| Dependencies | 5.3 | 9.0 |
| Logging, audit & error handling | 9.0 | 8.3 |
| Infra & CI/CD | 9.8 | 8.0 |

**What improved:** all six High findings are closed locally; more than twenty Medium findings are closed (sign-in audience check, sign-in state in a signed cookie, no self-promotion to approver or plant access, plant scope on stock postings, HR registers, PO reports and item rates, bank details snapshot on payment runs, package upgrades).

**What remains (themes):** vendor bank-detail changes without a second person; finance maker-checker and payment approvals; data still visible to the wrong roles (vendor bank numbers, job-work and return rates, HR leaver hand-over); sign-in that matches people by email and accepts tokens from other apps in the company tenant; one web-framework component with advisories and an SVG preview issue; the scores of Infra and Logging fell only because the second look went deeper.

**Owner questions that come before any score:** is a database credential found in an old commit still valid anywhere, and is the database port reachable from the internet? Rotate the credential and close the port if either answer is yes.

**Expected after the "fix now" list of that review:** about 74 / 100 (Grade C).

The theme table below is the 2026-11-25 view; where a later fix is known the status text says so.

## 5. Themes (status of each theme)
Owner is left blank for the project lead to assign. Finding ids are those of the detailed report.

| # | Theme | Category | Severity range | Findings (ids) | Status | Owner |
|---|---|---|---|---|---|---|
| 1 | Teams and mobile sign-in accepts tokens meant for another app | Authentication | High | AUTH-1 | Open (fix present in working tree; confirm released) | |
| 2 | Approved bank payments follow the vendor's current bank details | Business logic | High | FIN-1 | Open | |
| 3 | Rich-text notes can carry active content; pages have no script policy | Input handling and configuration | High, Medium | INP-1, CFG-1 | Open | |
| 4 | Screens and reports that ignore buyer, plant or role scope (purchase reports, price book, item rates, stock reports, production and maintenance postings, opening-stock import) | Authorization | High, Medium, Low | AZB-1 to AZB-8, AZA-3, AZA-6, AZA-7, AZB-8 | Open | |
| 5 | HR data outside HR scope (identity documents, statutory registers) | Authorization | Medium | AZA-4, AZA-5 | Open | |
| 6 | Administrative edits with no "not yourself" guard (department head, reporting manager, plant assignment, workflow approvers, Design team) | Authorization | Medium | AZA-1, AZA-2, AZC-1, AZC-4 | Open | |
| 7 | Edit scope not enforced in some engineering modules; bulk import overwrites outside edit scope | Authorization | Medium | AZC-6, FIN-4 | Open | |
| 8 | Maker can approve or release their own work (finance documents, R&D task approvals, change requests) | Business logic | Medium | BIZ-4, AZC-2, AZC-3, BIZ-7 | Open | |
| 9 | Money moves without the approval workflow (payment runs, bank-statement booking, credit release amounts, journal reversal, amendments of approved orders) | Business logic | Medium, Low | BIZ-1, BIZ-3, BIZ-5, BIZ-6, BIZ-9, BIZ-10 | Open | |
| 10 | Exports and generated PDFs accept unsafe text | Input handling | Medium | INP-2, INP-3 | Open | |
| 11 | Uploads and imports: silent replacement, no byte cap | File handling | Medium, Low | INP-5, INP-6 | Open | |
| 12 | Sign-in robustness (shared state pool, email-based account matching, reuse of rotated refresh tokens, expired-token exemption, unused Graph cookie, token in browser storage) | Authentication | Medium, Low | AUTH-2 to AUTH-7, AUTH-9 | Open. AUTH-2 (shared state pool) and AUTH-3 (login CSRF) are fixed in an uncommitted change (signed state cookie in `auth.py`); the rest is open | |
| 13 | Outdated software with published advisories (front-end framework and HTTP client, upload parser, PDF library, token library) | Dependencies | High, Medium, Low | SEC-1, DEP-1, DEP-2, DEP-3 | Open. Backend pins were raised in an uncommitted change (Starlette, python-multipart, pypdf, cryptography, msal); front-end packages unchanged; re-run `npm audit` and `pip-audit` after the change is committed | |
| 14 | Audit and logging gaps (no trail on some finance masters, submitted values and raw exception text in logs and responses, share token in access log) | Logging | Low | FIN-8, LOG-1 to LOG-4, SEC-IP | Open | |
| 15 | Mobile release signing | Infrastructure | Low | SEC-8 | Open | |
| 16 | Old session token found in repository history (expired; development key) | Secrets | Low | SEC-HIST | Closed 2026-11-25: the owner confirmed that production uses a different key | |

Several files behind themes 1, 3, 4, 8 and 9 show uncommitted changes in the working tree on 2026-11-25. A theme stays Open until the change is released and re-tested.

## 6. Remediation priorities
**Fix now**
1. Teams and mobile sign-in: accept only exact audiences and check the issuing app.
2. Bank payment file: store the beneficiary account on each payment line when submitted; refuse the file if the vendor's bank details changed; send bank-detail changes through approval.
3. Purchase reports and price list: add buyer and procurement scope and price masking.
4. Rich text: sanitise on load and on save; add a script policy to pages.
5. Upgrade the front-end framework, HTTP client, upload parser and PDF library; rebuild and run `npm run test:ui`.

**This month**
1. Plant scope on production and maintenance postings, stock import, in-transit stock and reorder; scope HR registers and HR documents.
2. "Not yourself" guards on department head, manager, plant assignment, workflow, change request and R&D approvals; exclude the maker when someone else submits a finance document.
3. Payment runs, bank-statement booking and amended orders go through approval.
4. Spreadsheet-safe exports, PDF text escaping, no-overwrite uploads, byte caps on imports.
5. Production settings check: approvals switched on, `DOMAIN_EMAIL`, `TRUSTED_PROXIES`, `ENVIRONMENT`, Design team and R&D head set.

**Later**
Keep the Teams token in memory only; move off the unmaintained token library; commit CI with dependency audit and secret scanning; release signing key for the Android app; keep personal data out of logs.

**Improvements suggested beyond fixes**
Multi-factor and conditional access in Entra for admins, Partners and finance approvers; alerts on every auto-approval and on role, department-head, plant-assignment and vendor-bank changes; restrict app registration and user consent in the tenant; scheduled restore tests; separate signing keys per purpose; a verified proxy chain with per-IP limits; periodic access review of approve, edit-department, settings-edit and data-access ticks; a document-level segregation-of-duties report; an annual external penetration test with a retest after "fix now".

## 7. What is good now
- Sessions: random hashed refresh tokens, rotated on use; access tokens carry a session id so logout, revoke and HR exit cut access at once.
- Central approval engine: row lock, four-eyes when on, admin never approves by role, email links decide one step only.
- A weak or missing `SECRET_KEY` stops the app in public deployments; page links are signed.
- Uploaded web pages and scripts are neutralised on download; no dynamic code evaluation or shell execution found; the audit trail masks identity and bank numbers and has no edit path.
- Stock ledger locks rows and refuses negative stock; tax and totals are computed on the server; backups are encrypted and test-restored.

## 8. Production settings to check first (not scored)
Approval workflows start off, so while they are off the requester is recorded as approver (owner decision 2026-11-07). Also check: `DOMAIN_EMAIL` (empty lets any tenant guest create an account), `TRUSTED_PROXIES` matching the real proxy chain, `ENVIRONMENT=production`, `SECURE_COOKIES` on, allowed origins and hosts, `TRUSTED_LOCAL_DEV` unset, a production-only `SECRET_KEY`, the Design team and R&D department head set, the expense payment approval limit, and the idle timeout and session cap (default off).

## 9. Owner decisions recorded by the review (accepted risk)
Purchase requisition self-approval waiver (2026-09-30); scrap issue without an approver (2026-11-14); stock import by the store team (2026-11-02); no-login email approval links, 72 hours; document share links 7 days and not revocable; no one-time-use check on Teams tokens (2026-10-27); "Save & Edit in Word" write grant to SharePoint; mobile app-lock password kept for fingerprint unlock; CRM organizations as a shared master.

## Open points
- Owner column is empty: the project lead assigns each theme.
- verify: which "fix now" items are already in released code; several related files carry uncommitted changes.
- verify: items the review did not re-examine (assigned-scope matching by display name in CRM, direct-upload completion, technical-offer release by its uploader, about 35 attachment download routes, mass-assignment on about 75 update loops).
- Detailed findings with locations are in the repository-root review files, which contain attack steps and must not be committed or shared.

## Related documents
- [Security architecture overview](security.md) · [Threat model](threat-model.md) · [Secure development guidelines](secure-development-guidelines.md) · [Authentication and sessions](authentication-and-sessions.md)
- [Compliance register](../14-audit-compliance/compliance-register.md) · [Data protection](../14-audit-compliance/data-protection.md)
