---
doc_id: ERP-AUD-000
title: Audit and compliance: folder guide
category: Audit and compliance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Auditors, finance and HR leads, administrators, project lead
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Audit and compliance: folder guide

## 1. Purpose
This folder shows how the Premnathrail Portal supports audit, internal control, statutory duties and data protection, and where an auditor finds the evidence. It describes what the portal does today. Where the law decides, the text says **confirm with the company's CA** (finance and tax) or **confirm with counsel** (data protection). Nothing here is legal or tax advice.

## 2. Documents
| Doc id | File | Question it answers |
|---|---|---|
| ERP-AUD-001 | [Audit trail](audit-trail.md) | What is recorded, where, how long, who can read it, what it cannot see |
| ERP-AUD-002 | [Controls and segregation of duties](controls-and-segregation-of-duties.md) | Who can do what, who checks whom, how conflicts are blocked |
| ERP-AUD-003 | [Statutory compliance](statutory-compliance.md) | GST, e-invoice fields, books, financial-year numbering, period lock, what is out of scope |
| ERP-AUD-004 | [Data protection](data-protection.md) | Which personal data is held, where, who reads it, DPDP Act 2023 mapping |
| ERP-AUD-005 | [Access review and governance](access-review-and-grc.md) | Access reviews, time-boxed access, risk checks, daily governance job |
| ERP-AUD-006 | [Compliance register](compliance-register.md) | One control matrix: requirement, portal feature, evidence, owner, frequency |

## 3. How an auditor should read this
1. Start with the [Compliance register](compliance-register.md); every row names the screen and the evidence location.
2. Read the [Audit trail](audit-trail.md) to learn what the log proves and its limits.
3. Read [Controls and segregation of duties](controls-and-segregation-of-duties.md) for maker-checker and the approval engine.
4. Read the latest [Security review summary](../04-security/security-review-2026-11.md) for known weaknesses. Several controls in this folder have open findings there; the register says which.

## 4. Where the evidence lives in the portal
| Evidence | Screen (Organization unless stated) | Permission tab |
|---|---|---|
| Audit trail of changes | Audit Logs | `organization:audit_logs` |
| Sign-in history | Security & Sessions, and a user's Login history | `organization:security`, `organization:users` feature `login_history` |
| Who holds which access | Role & Permissions, Users | `organization:roles`, `organization:users` |
| Access reviews | Access Reviews | `organization:access_reviews` |
| Conflicting duties | Access Risk (SoD) | `organization:grc` |
| Refused requests, errors, job runs | System Monitor | `organization:monitor` |
| Approval history | My Approvals, and each document's approval panel | per document type |
| Financial-year and period state | Company Info > Financial Year; Finance period close | `organization:info` feature `financial_years`; `accounts:period_close` |

Permission ids come from the generated [Permission catalogue](../12-reference/permissions.md).

## 5. Limits that apply to the whole folder
- The portal is the system of record for operations, stock and books. Payroll runs outside it (in ADP; owner decision, HR scope).
- Approval workflows start switched off and are switched on per document type by an admin. An auditor must check which are on.
- Production settings (for example the company mail domain and proxy list) are not visible from code; the register marks them `verify:`.

## Open points
- verify: the owner of each control in the register is the project lead until the company assigns named owners.
- verify: whether the company needs ISO 9001 or ISO 22163 evidence mapped here; the Quality and Design modules reference those standards in code comments only.

## Related documents
- [Security architecture overview](../04-security/security.md) · [Permission matrix](../04-security/permission-matrix.md) · [Threat model](../04-security/threat-model.md)
- [Documentation standard](../DOCUMENT_CONTROL.md)
