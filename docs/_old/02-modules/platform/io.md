---
doc_id: ERP-IO-PLT-001
title: Platform: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Platform: inputs and outputs

## 1. Inputs

### 1.1 Forms
Field names are those of the request bodies in the code; screen labels follow the application. Ranges come from `organization/services/security.py`.

| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| App password (set) | `new_password`, `current_password` | text | new: yes | At least the policy minimum (6 default, 4 to 32) | Current password needed when one is already set |
| App password (unlock) | `password` | text | yes | 5 wrong tries lock it 15 minutes | |
| Security & Sessions | Access token lifetime | whole number | no | 5 to 120 minutes | 422 "Access token lifetime must be 5-120 minutes. You entered N." |
| Security & Sessions | Session lifetime | whole number | no | 1 to 30 days | |
| Security & Sessions | Idle timeout | whole number | no | 0 (off) to 10080 minutes | |
| Security & Sessions | Concurrent sessions | whole number | no | 0 (unlimited) to 20 | Oldest revoked first |
| Security & Sessions | App lock on or off, after idle, minimum length | switch, numbers | no | 1 to 480 minutes; 4 to 32 characters | |
| Role | Name, description | text | name yes | Name unique, 2 to 120 characters | 409 "A role named '<name>' already exists" |
| Role | Permissions | list of grants | no | Each grant must exist in the registry; a non-admin may only give grants they hold | 422 "Unknown permission(s): ..." |
| Role | Data access per module | choice | no | Own records, Own + assigned, Department, Plant / branch, Multiple plants, Entire organization | 400 if module unknown; non-admin cannot widen beyond own |
| Role | Notifications | event > channels | no | Channels Portal bell, Email, Microsoft Teams | Per event; empty switches the event off for the role |
| Role | Visibility rules | sections, dropdown values, columns | no | Locked sections cannot be hidden; empty value list refused | See ADR 0005 |
| Role | Active, applies to everyone | switches | no | | Cannot change a role you hold or an everyone role (visibility) |
| Role members | `user_ids`, `sod_mitigation_reason` | list, text | reason when a high-risk conflict is added | | Cannot add or remove yourself |
| User | Name, approval flags (department head, project head, plant head, purchase head, Director, finance manager, design, R&D, production, project, store, purchase manager) | text, switches | no | No `is_partner` field; no `role` change; no `assigned_apps` (400 "Module access ... are now given through roles") | Non-admin cannot edit own flags |
| User | Extra permissions, `sod_mitigation_reason` | list, text | no | As role grants | Audited with added and removed |
| User | Data access override, Multiple plants list | choice, list | no | As role data access | Plants stored as branch assignments |
| User | Notification overrides | event > channels | no | Empty list switches the event off for this user only | |
| User document | type, name, number, issue and expiry date, authority, confidentiality, tags, remarks, file | mixed | type, name, file | Stored in SharePoint under `user-documents/<name>` | 503 "SharePoint site is not configured" when unset |
| Delegation | `delegate_id`, `start_date`, `end_date`, module, document type, reason | mixed | delegate, dates | End not before start; active delegate; not yourself; no mutual overlap | Module and type empty = all |
| Approval decision | `decision` (approve, reject, return), `comment` | choice, text | decision | Comment needed for reject and return; for approve on some types | |
| Reassign approver | `to_user_id`, `reason` | pick, text | both | Reason up to 500 characters | Admin only |
| Workflow | Stages: name, approver rule, rule details, any or all, conditions, skip if nobody, escalate after hours, escalation target | mixed | at least one stage unless switched off | Condition operators: = , not =, >, >=, <, <=, is one of, is not one of, is yes, is no | Four switches are admin only |
| Company info | Name, code, legal, registration and tax details, addresses, contacts | text | name, code | Legal fields need the Legal feature grant | |
| Financial year | Start, end, status | date, date, choice | yes | End not before start | |
| Partners | list of users | list | no | Active users only; not yourself unless admin | Audited |
| Plant (branch) | Name, code, status, addresses, documents, user assignments | text, choice | name, code | Code unique (409); status Active or Inactive | Delete refused while used |
| Department | Name, plant, head, members, manager per member | text, pick | name | | Feeds department head and reporting manager rules |
| Access review | Period name, due date | text, date | period | Open review with same period refused (409) | |
| Review line | keep or revoke, comment | choice, text | decision | Reason needed to revoke; not your own line | |
| SoD mitigation | rule, reason, valid to | choice, text, date | rule, reason | | Visible to Partners by notice |
| Feedback | `message` | text | yes | 1 to 4000 characters | Unread count for admins |
| Mobile app release | file (APK), version, notes, flag | file, text | file | Extension and ZIP signature checked; at most 250 MB; SHA-256 stored | Portal admin only |

Request headers the browser sends (CORS allows them): `Idempotency-Key` (every POST, PUT, PATCH), `X-Lock-Version` (saves of locked documents), `X-Record-Refs: 1` (asks the API to add signed references next to ids), `X-User-Active: 1` (real use for the app lock), `X-Requested-With`.

### 1.2 Imports (Excel, CSV, ZIP)
Platform has no import of its own. Users arrive by the Microsoft sync (nightly 02:00 IST, or Users > Sync).
| Import | Template | Columns | Duplicate rule | Limits | Who can run it |
|---|---|---|---|---|---|
| Microsoft user sync | none | name, mail, department, job title, phone, office location, manager, Global Administrator flag (information only) | Match by email; accounts outside `DOMAIN_EMAIL` and the shared mailboxes `accounts`, `corporate`, `info`, `prpl`, `pew.research`, `service` are skipped and, if present, deactivated | Needs Graph permission; 503 "Azure sync failed: <reason>" | Users > Create, or the nightly job |

### 1.3 Uploads
| Upload | Allowed content | Limit | Stored | Who can view |
|---|---|---|---|---|
| Company, plant and user documents | Files with type and metadata; the file's real byte signature must match its extension | 2 GB per file (`MAX_FILE_SIZE` in `utils/sharepoint.py`); over 4 MB goes in 10 MB chunks | SharePoint, `<root folder>/user-documents/<name>` and equivalents | Holders of the Documents feature (View, Export) of that tab |
| Android release | `.apk` | 250 MB | SharePoint, served only through the portal after login | Any signed-in user can download the latest |

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
Platform generates no business documents. It provides the engine that Word documents of other modules use; see [Reports and documents: inputs and outputs](../reports-documents/io.md).

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Audit Logs list and dashboard | When, who, module, action, record, change, IP, device | Module, action, record type, record, user, search, date from and to | Organization > Audit Logs > View |
| Sign-in log | Who, event (login, login_failed, logout), IP, device, channel | Security & Sessions page | Organization > Security & Sessions > View |
| User login history, activity, permission history | Sessions and audit rows of one user | | Organization > Users > Login history / Activity features |
| Effective permissions of a user | Every grant held and where it comes from | | Organization > Role & Permissions > View |
| Access Risk report | Conflicts per user and role, mitigations | | Organization > Access Risk (SoD) > View |
| System Monitor | Job runs, system errors, refused requests with counts | Job, error reference, user | Organization > System Monitor > View |
| My Approvals | Waiting for me, My submissions, Decided by me, My delegations | | Every signed-in user |
Export to Excel of these lists: verify: none of the Platform lists has an export button; Excel export is a feature of module reports (see Reports and documents).

### 2.3 Notifications and emails
| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| A step becomes pending | Approver and delegates | Bell, Teams, email | Title "Approval needed: <title>", reference, stage; mail has Approve and Reject buttons |
| Request finished | Requester | Bell | "<ref> approved / rejected / returned / cancelled", by whom |
| Step overdue | Escalation targets; late approver | Bell, Teams, email | "Escalated: <title>" / "Overdue approval: <title>" |
| Step handed over | New approver | Bell, Teams, email | Who handed it over and the reason |
| Forgot app password | The user's Microsoft mailbox | Email | One-time temporary password (15 minutes) |
| Role, access or user changes | The person; holders of the matching event | Bell by default | "Your access changed", "Roles of <name> changed" |
| Job failed twice | Admins | Bell | "<job> failed twice in a row. Open Organization > System Monitor > Background jobs for the error." |
| Access expired | The user and admins | Bell | What ended and when |
Notification list in the bell: last 30 per user, mark one or all read, unread count, personal switch (Notifications on or off). A user who switched notifications off in the bell gets no bell, Teams or email notification at all, not even an approval request (the personal switch is checked first in `utils/notifications.py` `_deliver`); the approval email queued by the engine goes through its own path (verify: whether `approval_mail.queue` respects the personal switch). The "approval can never be fully switched off" rule applies to the role and user channel settings only.

## 3. Data flow
```mermaid
flowchart LR
  MS[Microsoft Entra ID] --> AUTH[Sign-in and sessions]
  AUTH --> ACC[Roles, grants, scope]
  ACC --> MOD[Business modules]
  MOD --> ENG[Approval engine]
  ENG --> NOTE[Bell, Teams, email]
  MOD --> AUD[Audit trail]
  ENG --> AUD
  JOBS[Scheduled jobs] --> ENG
  JOBS --> MON[System Monitor]
```
Figure 1: Data flow of Platform. Inputs: Microsoft identity and admin set-up. Processing: access checks and the approval engine. Outputs: notifications, audit rows and monitor records.

## Open points
- verify: whether any Platform list offers Excel export.
- verify: exact fields of the Company, Plant and Department forms (only their rules were read; field lists are in the Pydantic schemas under `organization/schemas/`).

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
- [API main](../../12-reference/api/main.md) · [API organization](../../12-reference/api/organization.md) · [Configuration](../../12-reference/configuration.md) · [SharePoint](../../05-integration/sharepoint.md)
