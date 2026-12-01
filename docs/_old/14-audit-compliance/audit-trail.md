---
doc_id: ERP-AUD-001
title: Audit trail
category: Audit and compliance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Auditors, administrators, developers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Audit trail

## 1. Purpose
The audit trail answers: who changed what, when, from where, and what the value was before and after. This document describes what is recorded, how it is recorded, how sensitive values are masked, how long rows are kept, who can read them and where the trail has limits.

## 2. How rows are written
There are four ways, all landing in one table, `audit_logs` (model `AuditLog`, `backend/app/modules/main/models/audit_log.py`).

| Way | Code | When used |
|---|---|---|
| Automatic ORM trail | `app/core/audit.py` with the model list in `app/core/audit_registry.py` | Every create, update and delete of a registered model, from any code path (routes, background jobs, provisioning). Nothing in the route has to remember. |
| Explicit row from a route | `AuditLog(...)` or `record_audit(...)` | CRM, ERP projects and service requests, P2P, vendor and invoice routes, user and permission changes, access governance |
| Sign-in log | `organization/services/security.py`, `main/services/app_lock.py` | Sign-in, blocked sign-in with reason, sign-out, app-lock events (entity `login`) |
| Security settings | `save_security_settings` | A change to session policy lists each setting, old value and new value |

### 2.1 What the automatic trail stores
| Event | Stored |
|---|---|
| Created | New values (a snapshot of the row) |
| Updated | Only the changed fields, old and new, with a one-line summary such as "Item X updated: field (old to new), +2 more" |
| Deleted (hard) | Full snapshot of the row in the old value, so a removed record can be rebuilt; summary says "permanently deleted" |
| Soft delete and restore | Logged as deleted (record retained) or restored |
| Child rows (lines, results, revisions) | Logged against the parent document, actions like `line_added`, `line_updated`, `line_removed`, so one document's history reads as one trail |
| Ignored | Created and updated timestamps, delete timestamp, lock version and lock-changed-by (they change on every save) |

### 2.2 Columns on every row
Entity type and id, action, field name (when one field changed), old and new value, summary, performed by, performed at, module key and tab key, plant, department, status, result, reason, attachment pointer, **IP address, device (user agent), session id, and API source** (`web_app` or `bearer_token`). The last four are filled automatically from the request (`app/core/audit_context.py`). Background jobs have no request, so those fields are empty and the user is empty.

## 3. What is covered
`audit_registry.py` registers models by module. Read the file for the exact list; it changes with the code. In summary on 2026-11-25:

| Module | Coverage |
|---|---|
| Quality | NCR, CAPA, complaints, inspections and plans, lots, first-article, rejections, standards, checklists, supplier records, documents, masters |
| Store | Items, categories, locations, bins, material issue, return, transfer, adjustment, reservation, ledger entries, valuation events, before-PO receipts |
| Organization | Company info and children, plants and their user assignments, departments, cost centres |
| HR | Masters, employee profiles, lifecycle events, leave, attendance, assets, visitors, travel, expense, overtime, safety |
| R&D | Projects, feasibility, documents, requirements and revisions |
| Production, Electrical, Hydraulic, Maintenance | Boms, work orders, builds, jobs, drawings, systems, plans, requests, labour and spares |
| Design | Documents, revisions, change notices, change requests, BOMs, submissions, settings, team, libraries |
| Finance | Vendor master, bank accounts, ledger accounts, internal orders, account groups, GST rates, ledger roles, bank guarantees, planned cash items, credit releases, collection notes, reminder letters, disputes. The first set is registered in `audit_registry.py` (vendor, bank account, ledger account, internal order, account group, GST rate, ledger role, bank guarantee, planned cash item, credit release, collection note, reminder letter, dispute). The registry comment says journals, invoices and vouchers are not registered because their routes write explicit rows; verify: those route rows. |
| Products and CRM | Products, specifications, applications, Knowledge Hub folders and files; CRM inquiries, organizations and tenders write explicit rows (verify: CRM activities and notes) |
| Sales (retired) | Kept so historic orders still read |
| Security | Sign-ins, roles and permissions, access reviews, risk acceptances, access expiry |

Not covered by the automatic trail (review item; some have explicit rows): CRM notes and workflow detail, some finance ledgers and price conditions, and anything changed by bulk update or bulk delete.

## 4. Masking
Identity numbers, bank account numbers and passwords never enter the trail in clear text. The rule (`core/audit.py`, `_is_sensitive` and `mask_value`) applies to text values only. The field name is split on underscores; if any whole word equals `pan`, `uan`, `esic`, `aadhaar`, `aadhar`, `password`, `passwd` or `ssn`, the value is masked. Separately, a name that contains `account_no` or `account_number` as a substring is masked. Masked values show `••••` plus the last four characters. Examples: `pan_number` is masked (word `pan`); `bank_account_no` is masked (substring); `company` is not masked (not a whole word `pan`), and a true/false flag such as `must_change_password` keeps its real value because it is not text. A change stays visible (the last four differ) but the number cannot be read or searched. Flags and timestamps that happen to share a word (for example "must change password") keep their real value.

Limits: masking is by field name. A new sensitive field with another name is stored in clear. Developers must name sensitive fields accordingly or add them to the mask list ([Secure development guidelines](../04-security/secure-development-guidelines.md)). Free-text summaries and notes are not masked.

## 5. Retention
| Item | Rule in code |
|---|---|
| `audit_logs` | No automatic deletion job exists. The table has a `retention_date` column; verify whether any writer sets it. Rows are kept until someone removes them from the database. |
| Refused-request log, error log, job-run log | Pruned after 90 days by the scheduled job `basis_log_prune` ([Scheduled jobs](../12-reference/scheduled-jobs.md)) |
| Sign-in history | Stored as audit rows with entity `login`; same rule as `audit_logs` |
| Sessions | Revoked rows stay in `user_sessions` |
| Soft-deleted records | Kept (Recycle Bin) with the delete flag; the trail records the delete and restore |

Statutory retention of books and records is set by company policy and law: **confirm with the company's CA** (see [Statutory compliance](statutory-compliance.md)).

## 6. Who can see it
| Reader | How |
|---|---|
| Anyone holding View on Organization > Audit Logs (`organization:audit_logs:view`) | Audit Logs screen: filter by module, action, entity, person, date range and summary text; up to 1,000 rows per page; a dashboard of totals, actions by module and the five most active people in the last 7 days |
| A user's own sign-ins and sessions | Users > Login history (feature grant) |
| Admin | Holds every permission |

The Audit Logs screen is read-only. The application has no edit or delete path for audit rows. Newest rows appear first. The audit permission is **view only**: there is no export action on this tab.

## 7. Evidence examples
| Question | Where to look |
|---|---|
| Who changed a vendor's bank details, and from what to what (last four only)? | Audit Logs, module Finance, entity "vendor" or "bank_account" |
| Who gave a user a finance role, and was a conflict accepted? | Audit Logs, entity `user_permissions`, actions for role changes and `sod_mitigated` |
| Did someone sign in from a new device? | Users > Login history; Audit Logs, entity `login` |
| Who opened and reviewed access last quarter? | Audit Logs, entity `access_review` |

## 8. Limits
1. Bulk `Query.update()` and `Query.delete()` bypass the automatic trail; audited models must be changed through loaded objects.
2. Reads are not logged. The trail records changes, sign-ins and refused requests, not who viewed a record.
3. The trail has no database-level lock; whoever has direct database rights could alter rows. Database access is a control outside the portal (verify: database role rights).
4. The client address in some logs is the first forwarded address, which depends on the proxy chain being set correctly (review item).
5. Older rows may have no module key; the screen infers it from the entity type.
6. Submitted values can appear in validation-error logs (review item), outside the audit trail.

## Open points
- verify: whether any code sets `audit_logs.retention_date`; whether a retention policy for audit rows is wanted.
- verify: database rights on `audit_logs` for the application account.
- Proposal: add an export action and a read-access log for HR identity documents.

## Related documents
- [Controls and segregation of duties](controls-and-segregation-of-duties.md) · [Data protection](data-protection.md) · [Compliance register](compliance-register.md)
- [Security architecture overview](../04-security/security.md) · [Scheduled jobs](../12-reference/scheduled-jobs.md)
