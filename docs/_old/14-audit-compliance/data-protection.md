---
doc_id: ERP-AUD-004
title: Data protection and personal data inventory
category: Audit and compliance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: HR lead, project lead, auditors, the company's counsel
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Data protection and personal data inventory

## 1. Purpose
This document lists the personal data the portal holds, where it is stored, who can read it, how it is masked and how long it is kept, and maps these facts to the main duties of India's Digital Personal Data Protection Act, 2023 (DPDP Act). It describes the software as it is. The company has not named a data protection officer or a privacy notice in the code or documents reviewed. **Every legal statement below needs confirmation with counsel.**

## 2. Inventory
| Data | Examples | Where stored | Who can read (by grant) | Masking and protection | Retention in code |
|---|---|---|---|---|---|
| Account identity | Name, work email, phone, designation, department, office location, Azure object id, reporting manager, last sign-in | `users` table, refreshed from Microsoft at sign-in | Anyone with View on the Users tab; names appear across screens | Authorization and scope | Kept; an exited person is deactivated, not erased |
| Staff personal details | Gender, date of birth, blood group, marital status, personal email and phone, emergency contact, current and permanent address | `hr_employee_profiles` | HR Employees tab plus the "personal" feature grant, and the employee themselves | Section is blanked in the response without the grant | Kept |
| Statutory identity numbers | PAN, UAN, ESIC number, **Aadhaar last four digits only** (the full number is never stored) | `hr_employee_profiles` | HR Employees tab plus the "statutory IDs" feature grant | Blanked in the response without the grant; masked to last four in the audit trail | Kept |
| ID and joining documents | ID proofs, offer letters, certificates, with document number, issue and expiry date, confidentiality label | File in SharePoint; pointer and details in `user_documents` | HR (Employees edit) and Users > Documents feature | Streamed through the backend; no raw SharePoint address leaves the server. Review item: the Users > Documents route does not apply HR plant scope or the confidentiality label. | Kept |
| Bank details of vendors | Bank name, account number, IFSC | `vendors` (Finance and Procurement vendor master) | Finance and Procurement vendor tabs | Changes audited; account number masked in the audit trail | Kept |
| Company bank accounts | Bank, account number | `bank_accounts` | Finance bank tab | Audited, masked in the trail | Kept |
| Customer and vendor contacts | Contact names, emails, phones, GSTIN, PAN | CRM organizations and contacts; vendor master | Per module and data scope | Authorization only; no field encryption | Kept; soft delete with Recycle Bin |
| Visitors and incident persons | Visitor names, people involved in safety incidents | HR visitor and safety tables | HR tabs | Authorization; audited | Kept |
| App password | A short password the person sets for the app lock | `users` (hash only: PBKDF2-SHA256, 260,000 rounds) | Nobody; the value is never returned. Android devices may store it in the Keystore-backed secure storage if the person opts in for fingerprint unlock | Hashed | Replaced on change |
| Session and device data | IP address, device (user agent), session id, sign-in time | `user_sessions`, `audit_logs` | Security & Sessions, user Login history, Audit Logs | Refresh token stored only as a hash | Kept; sessions revoked, not deleted |
| Error and refusal logs | Path, user id, address, device; validation errors may log submitted values (review item) | `system_error_logs`, `permission_denials` | System Monitor | Pruned after 90 days | 90 days |

Not found in the code reviewed: staff bank account details (payroll runs outside the portal, in ADP), full Aadhaar numbers, biometric data, health records other than blood group and safety incidents. verify: HR expense and travel records for bank details.

## 3. Access controls for personal data
1. **Deny by default.** HR screens need the HR Employees tab grant; personal and statutory sections need their own feature grants (owner decision, role-wise visibility).
2. **Employee self-view.** An employee may see their own record.
3. **Scope.** Data scope (own, department, plant, organization) applies to HR lists; two review items show routes that do not apply it (HR statutory registers and Users > Documents).
4. **Masking in the audit trail.** Identity numbers, bank account numbers and passwords are stored as the last four characters only.
5. **Transport.** Everything over HTTPS; cookies are `HttpOnly`.
6. **At rest.** The database and files rely on access control and encrypted backups (see [Backup and restore](../07-deployment/backup-restore.md)). There is no field-level encryption. The owner has not decided whether to add it.
7. **Admin.** The portal admin holds every permission; the single admin is named by a server setting.

## 4. DPDP Act 2023 mapping
The table summarises the duties in plain words. It is not a legal reading; section numbers and the status of the Rules must be checked by counsel.

| Duty (summary) | What the portal offers | Gap or action |
|---|---|---|
| Lawful basis and notice: say what data is used and why; employment-related use is a recognised ground | Data used is limited to HR and business needs | No privacy notice or consent record in the portal. **Confirm with counsel** which ground applies and publish a notice. |
| Purpose limitation and data minimisation | Aadhaar is stored as last four only; payroll bank data is not held | Review fields held by HR against purpose |
| Accuracy | Staff and HR edit records; HR verifies documents (pending, verified, rejected) | None |
| Security safeguards | Permission model, data scope, masking, HTTPS, hashed refresh tokens and app password, audit trail, encrypted backups | Open review items: some routes skip scope; logs may hold submitted values; no field encryption decision |
| Breach handling: report to the regulator and affected people | Error log with error references, audit trail, sign-in log | No documented breach procedure. Write one in the incident runbook; **confirm duties and time limits with counsel**. |
| Storage limitation and erasure when purpose ends | Exited staff are deactivated; soft-deleted records stay in the Recycle Bin | No retention schedule and no erase or anonymise function. Needs a policy: **confirm periods with counsel**, then build or script it. |
| Rights of the person: access, correction, erasure, grievance | Employee can see their own record; HR can correct | No request log or grievance contact in the portal |
| Data processors | Microsoft (sign-in, mail, Graph, SharePoint, Teams); hosting provider; GSTIN lookup service (business identifiers) | Confirm contracts and data location with counsel |
| Children's data | Not applicable to the portal's purpose | None |
| Cross-border transfer | Depends on Microsoft tenant and hosting regions | verify regions |
| Significant data fiduciary duties | Depend on a government notification | Counsel to confirm if applicable |

## 5. Retention
| Class | Today | Proposal (for counsel and the company) |
|---|---|---|
| Staff HR records | Kept indefinitely; exit deactivates the account | Fixed retention after exit, then erase or anonymise |
| ID documents in SharePoint | Kept | Delete with the record at the end of the period |
| Audit trail | Kept; no deletion job | Define a period per class; masking already reduces exposure |
| Logs with personal data | 90 days for refusal, error and job logs | Keep; add redaction of submitted values |
| Vendor and customer data | Kept; soft delete | Books and tax records follow statutory periods: **confirm with the company's CA** |

## 6. Operating rules
1. Give the Employees personal and statutory ID grants only to HR roles that need them. Review them in each [access review](access-review-and-grc.md).
2. Do not paste identity numbers into free-text fields, notes or file names. The audit trail masks by field name only.
3. Export of personal data needs the export action on the screen and follows the same scope.
4. Never send identity documents by email; use the Documents tab.
5. Report suspected exposure to the project lead immediately; the incident runbook applies.

## Open points
- Confirm with counsel: lawful ground and notice for staff and contact data, retention periods, breach duties, grievance process, data location, whether any data fiduciary duty is notified for the company.
- verify: whether HR expense, travel or visitor records hold bank or identity details.
- verify: how files in SharePoint are protected for HR documents (library permissions are outside the code).
- Decision pending: field-level encryption for PAN, UAN, ESIC and bank numbers.
- Review items to close: Users > Documents scope, HR statutory register scope and personal data, submitted values in logs, PII in logs.

## Related documents
- [Audit trail](audit-trail.md) · [Controls and segregation of duties](controls-and-segregation-of-duties.md) · [Compliance register](compliance-register.md)
- [Security architecture overview](../04-security/security.md) · [Threat model](../04-security/threat-model.md) · [Security review 2026-11](../04-security/security-review-2026-11.md)
- [HR module overview](../02-modules/hr/overview.md) · [Backup and restore](../07-deployment/backup-restore.md) · [Incident runbook](../09-operations/incident-runbook.md)
