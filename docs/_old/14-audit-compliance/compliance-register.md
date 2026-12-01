---
doc_id: ERP-AUD-006
title: Compliance register (control matrix)
category: Audit and compliance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Auditors, project lead, finance and HR leads
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Compliance register (control matrix)

## 1. Purpose
One table of controls: the requirement or standard behind each, the portal feature that meets it, where an auditor finds the evidence, who owns it and how often it is checked. Statuses come from the code on 2026-11-25 and the security review of the same date.

How to read it:
- **Status:** Operating (works as designed), Partial (works with known gaps), Gap (not met), Policy (needs a company decision), Check (depends on a production setting not visible from code).
- **Owner:** the role that answers for the control. Named people are to be assigned by the project lead; until then the owner is the project lead.
- Standards named are references the company or auditor may use. Which ones apply is for the company to decide: **confirm with the company's CA** for tax and books, **confirm with counsel** for privacy.

## 2. Register
| ID | Control | Requirement or standard | Portal feature | Evidence location | Owner | Review | Status |
|---|---|---|---|---|---|---|---|
| C-01 | Sign-in only through the company identity provider; MFA set in Entra | Access control, OWASP A07 | Microsoft single sign-on, no passwords in the portal | Audit Logs entity `login`; Entra configuration | Project lead | Quarterly | Operating; MFA in Entra: Check |
| C-02 | Company mail domain restriction | Access control | `DOMAIN_EMAIL` setting | Server settings | Project lead | Quarterly | Check |
| C-03 | Short sessions, revocable, with idle and device limits | Access control, OWASP A07 | 15-minute access token, 30-day sliding refresh with rotation, Security & Sessions settings | Security & Sessions; user Login history | Administrator | Quarterly | Operating; idle timeout and cap default off: Policy |
| C-04 | Lock on shared laptops | Access control, ISO 27001 style physical access | App password lock | Audit Logs entity `login` (lock, unlock, reset) | Administrator | Quarterly | Operating |
| C-05 | Deny by default permission tick on every route | Least privilege, OWASP A01 | Permission matrix and `require_*` guards | Role & Permissions; [Permission catalogue](../12-reference/permissions.md); refused-request log | Project lead | Quarterly | Partial: some routes skip scope (review themes 4 to 7) |
| C-06 | Data scope: see and change only own or permitted records | Least privilege, need to know | Data scope and edit scope per module and role | Role & Permissions > Data access | Administrator | Quarterly | Partial: edit scope not enforced in Design, Electrical, Hydraulic, R&D |
| C-07 | Approval before documents post or release | Internal control, Companies Act internal financial controls (confirm with the company's CA) | Central approval engine (document types listed in the generated reference) | [Approval types](../12-reference/approval-types.md); My Approvals; Audit Logs | Finance lead and project lead | Monthly | Check: workflows start off; confirm which are on |
| C-08 | Maker cannot approve own document | Segregation of duties | Four-eyes in the approval engine; maker exclusion | Approval history | Finance lead | Quarterly | Partial: some documents let the maker decide (review theme 8) |
| C-09 | Admin never approves by being admin | Segregation of duties | Reassign approver only | Approval history marks reassignments | Project lead | Quarterly | Operating |
| C-10 | Top-level approval by Partners | Governance | Partner flag set only in Company Info > Partners | Company Info > Partners | Project lead | Quarterly | Operating |
| C-11 | Conflicting duties blocked or justified | Segregation of duties | Coded rules, accepted-risk reasons, Partner notice | Access Risk (SoD); Audit Logs `sod_mitigated` | Project lead | Monthly | Operating |
| C-12 | Periodic access recertification | Access governance | Access Reviews with manager decisions | Access Reviews; Audit Logs entity `access_review` | Project lead | Quarterly | Policy: run the first review; verify it has been run |
| C-13 | Expired access removed automatically | Access governance | Valid-to dates and the daily governance job | Job runs in System Monitor; Audit Logs `access_expired` | Administrator | Monthly | Operating |
| C-14 | Complete trail of changes with who, when, where | Audit trail, accountability | Automatic ORM audit trail plus explicit rows | Audit Logs; [Audit trail](audit-trail.md) | Project lead | Quarterly | Partial: some masters and ledgers lack a trail |
| C-15 | Sensitive values masked in the trail | Data protection | Mask of identity, bank account and password fields | Audit Logs; [Audit trail](audit-trail.md) | Project lead | Quarterly | Operating; by field name only |
| C-16 | Audit rows cannot be edited in the application | Evidence integrity | No edit or delete route for audit rows | Code; database rights | Project lead | Annual | Check: database rights |
| C-17 | Financial year, period close and lock | Books of account (confirm with the company's CA) | Financial year status, lock date, period close | Company Info > Financial Year; period close screen | Finance lead | Monthly | Operating |
| C-18 | Voucher numbers unique per financial year | Books of account | `<PREFIX>/<FY>/<NNNN>` series under lock | Voucher numbers; [Statutory compliance](statutory-compliance.md) | Finance lead | Quarterly | Operating |
| C-19 | GST computed on the server with place of supply | GST law (confirm with the company's CA) | Tax lines and GST service | Sales and purchase documents; GST working reports | Finance lead | Monthly | Operating; legacy single-amount invoice open |
| C-20 | E-invoice and e-way bill details captured | GST law (confirm with the company's CA) | Fields on sales invoice, no portal link | Sales invoice | Finance lead | Quarterly | Policy: fields only by owner decision |
| C-21 | TDS and TCS | Income-tax law (confirm with the company's CA) | Out of scope by owner decision | [Statutory compliance](statutory-compliance.md) | Finance lead | Annual | Policy |
| C-22 | MSME supplier payment limits tracked | MSMED Act (confirm with the company's CA) | MSME fields and ageing | Finance MSME view (verify screen name) | Finance lead | Monthly | Operating |
| C-23 | Vendor bank changes controlled | Fraud prevention | Vendor master audit; SOD-01; GSTIN uniqueness | Audit Logs entity "vendor" | Finance lead | Monthly | Partial: bank file uses live vendor details (review theme 2) |
| C-24 | Payments follow approval | Internal control | Payment voucher and payment run approvals | Approval history | Finance lead | Monthly | Partial: payment runs and statement booking bypass approval (theme 9) |
| C-25 | Stock moves only through ledger documents; no negative stock | Inventory control | Stock ledger with row locks | Store ledger; Audit Logs | Store lead | Monthly | Partial: plant check missing on some postings |
| C-26 | Quality records traceable | ISO 9001 / ISO 22163 (the company decides applicability) | Audit trail on NCR, CAPA, inspections | Audit Logs module Quality | Quality lead | Quarterly | Operating |
| C-27 | Engineering document control | ISO 9001 document control | Revisions, change notices, distinct approvers | Audit Logs module Design | Design head | Quarterly | Partial: change-request steps lack a maker check |
| C-28 | Personal data limited by grant | DPDP Act 2023 (confirm with counsel) | HR personal and statutory ID feature grants; Aadhaar last four only | [Data protection](data-protection.md); Role & Permissions | HR lead | Quarterly | Partial: two routes skip HR scope |
| C-29 | Retention and erasure of personal data | DPDP Act 2023 (confirm with counsel) | None built | [Data protection](data-protection.md) | HR lead and counsel | Annual | Gap / Policy |
| C-30 | Breach response | DPDP Act 2023 (confirm with counsel) | Error log, audit trail, incident runbook | [Incident runbook](../09-operations/incident-runbook.md) | Project lead | Annual | Gap: no documented breach procedure |
| C-31 | Secrets never in code or documents | Secure development | Environment variables; start-up refuses weak key; secret scan on commit | [Secure development guidelines](../04-security/secure-development-guidelines.md) | Project lead | Each release | Operating; CI scanning not committed |
| C-32 | Files cannot run in the browser | OWASP A03, A05 | File-type hardening on every download | Code | Project lead | Quarterly | Operating |
| C-33 | Request protection and rate limits | OWASP A04, A07 | Middleware limits, bans, record-guess pause | Application log; System Monitor | Project lead | Quarterly | Operating |
| C-34 | Software free of known advisories | OWASP A06 | Version pins | Dependency audit output | Project lead | Monthly | Gap: advisories open (review theme 13) |
| C-35 | Encrypted, restorable backups | Business continuity | Scheduled encrypted backups, restore tests | [Backup and restore](../07-deployment/backup-restore.md) | Project lead | Monthly | Check: confirm restore test date |
| C-36 | Documented independent security review | Assurance | Reviews with scores and a tracked remediation list | [Security review 2026-11](../04-security/security-review-2026-11.md) | Project lead | Annual and after major change | Operating: score 50 of 100, grade D |
| C-37 | Real error messages with an error reference | Usability, supportability | Error handler, System Monitor | System Monitor | Project lead | Quarterly | Partial: a few responses echo exception text |
| C-38 | Documents of record are managed Word documents | Record quality | Managed document service ("Save & Edit in Word") | Document panels | Module leads | Quarterly | Operating |

## 3. Using the register
1. Each quarter, the project lead updates the Status and Review date columns and attaches evidence (screenshot or export) to the review record.
2. A Gap or Partial row must link to the review theme or an open point that tracks it.
3. When a new control is added to the portal, add a row in the same change.

## Open points
- Owners are roles, not names; the project lead assigns names.
- verify: which approval workflows are on in production (C-07).
- Backup restore test passed on 2026-11-26 (C-35); verify database rights (C-16).
- verify: applicability of ISO 9001, ISO 22163 and ISO 27001 style references; the company has not stated a certification target in the documents reviewed.
- Confirm with the company's CA: C-07, C-17 to C-22. Confirm with counsel: C-28 to C-30.

## Related documents
- [Audit and compliance folder guide](README.md) · [Audit trail](audit-trail.md) · [Controls and segregation of duties](controls-and-segregation-of-duties.md) · [Statutory compliance](statutory-compliance.md) · [Data protection](data-protection.md) · [Access review and governance](access-review-and-grc.md)
- [Security architecture overview](../04-security/security.md) · [Security review 2026-11](../04-security/security-review-2026-11.md)
