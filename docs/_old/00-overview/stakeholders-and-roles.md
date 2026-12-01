---
doc_id: ERP-OVR-003
title: Stakeholders and roles
category: Overview
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Management, administrators, auditors, module authors
last_verified: 2026-11-25
review_cycle: On change
---

# Stakeholders and roles

## 1. Project stakeholders
| Stakeholder | Interest | Role in the project |
|---|---|---|
| Project sponsor (named in the [Project Charter](PROJECT_CHARTER.md)) | Strategy, priorities, final approval of major scope | Approves scope and production decisions |
| Vineet Sharma | Delivery of the portal | Project Lead, product and technical owner, application owner; owns security and authorization design |
| Partners | Business control | Top approvers in the portal (set in Company Info > Partners) |
| Department heads | Their department's process in the portal | Supply process knowledge, test, approve and release |
| Employees (about 200) | Daily work | End users |
| IT and Microsoft 365 administrators | Entra ID, Teams, SharePoint, email, devices | Provide identity, app registration, Teams package, Android and Windows distribution |
| External parties | Receive links | Vendors (approval or RFQ mails), customers and technical recipients (signed document links) |
| Auditors and reviewers | Evidence | Read audit logs, access reviews, documents |

Project team roles (descriptions in `docs/TECH_ROLES.md`): frontend developer, backend developer, product manager, business analyst, QA, DevOps, UI/UX. The Manager session and specialised agents under `.claude/agents/` do the daily build work; only the owner approves a push.

## 2. Business roles in the portal
Authority in the portal comes from ticked grants (`module:tab:action`) in a role plus the person's extra grants. A role name alone gives nothing. Data scope (which records) is set separately per module. Details: [permissions reference](../12-reference/permissions.md), [approval types](../12-reference/approval-types.md).

| Business role | How a person gets it | What they can do at a high level |
|---|---|---|
| Portal admin | User role `admin` | Passes permission checks and sees the whole organization; manages company info, users, roles, workflows. Cannot approve a document just by being admin (Reassign approver only; owner decision 2026-11-04) |
| Partner | `is_partner` set in Company Info > Partners (needs the Partners feature) | Top approval level and final signatory or escalation; named as a stage in many default workflows |
| Department head | Department record and "Reports to" structure; granted release and approval ticks | Approves or releases within the department; the department hierarchy drives approval flow and task team (owner decision 2026-11-03) |
| Role holder (for example Store keeper, Buyer, BD executive, Finance approver) | One or more roles from Organization > Role & Permissions | Works on the tabs and actions the role ticks, for the records the data scope allows |
| Buyer / Purchase Desk | Tick `p2p:purchase_desk:view` (never granted by a wildcard) | Sees and works every purchase requisition, not only own or assigned |
| Approver | Named in an approval workflow stage; sees My Approvals | Approves or rejects the steps given to them; may receive email links with Approve and Reject |
| Assignee | Given a task, requirement, work item or approval step | Acts on that one record; scope widens to include it |
| Employee | Any signed-in user | Dashboard, My HR self-service (when HR is live), own records |
| Delegate | Delegation record by an approver | Acts for the approver for a period (Organization > Delegations) |
| External party | Link only | Opens one document or answers one approval; no portal account |

## 3. Who administers what
| Area | Administered by | Where |
|---|---|---|
| Company, branches, departments, financial years | Admin or role with Organization ticks | Organization > Info, Branches, Department |
| Users and sign-in | Admin or role with Users tick; Entra sync job | Organization > Users |
| Roles, scopes, notifications per role | Admin or role with Roles tick | Organization > Role & Permissions |
| Approval workflows | Admin or role with Approval Workflows tick | Organization > Approval Workflows (all start OFF) |
| Module settings | Role with that module's Settings edit tick | Gear icon next to the bell |
| Access reviews, risk (SoD), system monitor | Governance roles | Organization tabs |

## 4. Segregation of duties (summary)
- The requester of a document does not approve it unless the document type allows self-approval by default (see the "Self-approval default" column in [approval types](../12-reference/approval-types.md)).
- Some types demand distinct approvers.
- Authority grants such as settings edit and Quality NCR approve are left out of migrated standard roles and are given on purpose.

## Open points
- verify: the sponsor's current name and title (shown in the Project Charter); the charter text is not re-verified here.
- verify: which named people hold Partner status; this is data, not documented here.
- Role templates used in production are data in the database; they are not listed in this file.

## Related documents
[../12-reference/permissions.md](../12-reference/permissions.md), [../04-security/permission-matrix.md](../04-security/permission-matrix.md), [project-overview.md](project-overview.md), [SRS.md](SRS.md), [glossary.md](glossary.md).
