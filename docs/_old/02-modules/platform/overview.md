---
doc_id: ERP-MOD-PLT-001
title: Platform: overview
category: Module
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Platform: overview

## 1. Purpose and place in the business flow
Platform is the foundation every other module stands on. It is not a step of the core flow (Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance). It answers the questions that every step needs answered the same way:

1. **Who is this person?** Microsoft sign-in, plus a portal lock (app password) on top.
2. **What may they do, and on which records?** Roles plus extra grants, deny by default, with a data scope per module.
3. **Who must approve?** One central approval engine for 48 document types, switched off until an admin switches each one on.
4. **Who is told, and how?** Notification channels (portal bell, email, Microsoft Teams) set per role.
5. **What happened and who did it?** One audit trail, a system monitor, and scheduled background jobs.
6. **How is the company itself described?** Company info, plants (branches), departments, Partners, financial years.

Code areas: backend `main` (sign-in, users, roles, audit log, notifications, managed documents, access governance), `organization` (company, plants, departments, approval workflows, delegations, security, mobile and desktop app releases), `typing_assist`, `app/core` (permission registry, data scope, settings framework, jobs, reporting) and `app/middleware`. Frontend: `dashboard/organization`, `dashboard/users`, `dashboard/approvals`.

## 2. Scope
| In scope | Out of scope / deferred |
|---|---|
| Microsoft sign-in (browser and Teams), sessions, app password lock | Local passwords (the columns exist but are unused; ADR 0002) |
| Users, roles, extra grants, data scope, visibility rules, notification channels per role | Payroll, leave and attendance rules (HR module) |
| Central approval engine, workflows, delegations, escalation, approval email | Business status rules of each document (each module owns them in its `on_decided` hook) |
| Company, plants, departments, Partners, financial years, cost centers | Chart of accounts and ledgers (Finance) |
| Audit trail, system monitor, background jobs, access reviews, Access Risk (SoD) | A report builder or admin-defined fields (owner decision: modules, tables and views are coded, not configurable) |
| Idempotency, record locking, signed record links, security middleware | A scheduled-report e-mail feature (not built; see [Reports and documents](../reports-documents/overview.md)) |
| Mobile app and desktop app release pages | The Android app itself (`mobile/`) |

## 3. Screens and navigation
Organization tabs (the admin area; a tab shows only when the Role editor grants it). Names are as in `OrganizationNav.tsx`.

| Tab / screen | Purpose | Main actions |
|---|---|---|
| Info | Company details, addresses, contacts, Legal & Registration and Tax, Financial Year, Partners, documents | Edit company; set Partners; add financial year |
| Branches | Plants, addresses, documents, user assignments, cost centers | Create plant; set Inactive instead of delete when used |
| Department | Departments, members, who each member reports to | Add member; set manager |
| Users | Directory from Microsoft, user detail (details, assignments, documents, login history, activity, permission history) | Sync users; activate or deactivate; set approval flags |
| Role & Permissions | Roles, Permissions matrix, Data access, Notifications, Users, Approves in | Create, copy or edit a role; assign people |
| Approval Workflows | One workflow per document type: stages, rules, escalation, switches | Edit stages; Preview; Check; Reset to default |
| Delegations | Everyone's delegations (own ones are in My Approvals) | Create or end a delegation |
| Security & Sessions | Session policy, live sessions, sign-in log, app password help | Save policy; revoke a session or all sessions of a user |
| Audit Logs | Filterable audit trail and dashboard | Filter by module, action, user, date |
| Access Reviews | Periodic recertification of roles and grants | Start a review; keep or revoke |
| Access Risk (SoD) | Conflicting duties report and recorded mitigations | Review conflicts |
| System Monitor | Background jobs, system errors, refused requests | Run a job now; open an error by reference |
| Cockpit | Admin overview numbers | View |
| Mobile App | Publish Android releases (portal admin only) | Upload APK |

Other Platform screens:
| Screen | Purpose |
|---|---|
| My Approvals (`/dashboard/approvals`) | Tabs: Waiting for me, My submissions, Decided by me, My delegations. Everyone has it. |
| Users (`/dashboard/users`) | Older user pages; the Organization Users tab is the working screen. verify: which of the two the sidebar links to |
| App lock screen | Asks for the app password after sign-in, after idle time or after Lock now |
| Notification bell | Last 30 notifications, mark read, personal on/off switch |

## 4. Roles and access
Permission ids follow `module:tab:action`; features add `module:tab.feature:action`. The full catalogue is in [Permissions](../../12-reference/permissions.md) (Organization section). Detail of the model: [Access and permissions](access-and-permissions.md) and [Authorization architecture](authorization-architecture.md).

| Role / grant | Can do | Data scope |
|---|---|---|
| Portal admin (`role = admin`) | Every tab and action except Approve and Reject, which need a real grant; cannot be made or removed from the portal | Whole organization |
| User with a role | Exactly the ticks of their active roles plus their own extra grants (deny by default) | Widest scope among the roles that open the module, else the default `assigned` |
| Default role (`is_default`) | Applies to every user without assignment | As set on the role |
| Partner (`is_partner`) | Top approver, signatory, escalation target. Set only in Info > Partners | n/a (flag, not a permission) |
| Reporting manager | Reviewer of their reports' access in Access Reviews; first approver for HR documents | n/a |

## 5. Approvals
The engine itself is Platform. Which document types use it is in [Approval types](../../12-reference/approval-types.md) (48 types). Owner decision 2026-11-07: every workflow starts switched off; an admin switches each on in Approval Workflows. Admin is never an approver by being admin (owner decision 2026-11-04); an admin uses Reassign approver.

| Item | Rule | Setting |
|---|---|---|
| Stage approver | reporting manager, department head, plant head, Partner, Director, user flag, specific users, role, permission, person named on the record | Approval Workflows > stage |
| Self approval | Off by default, per workflow switch (admin only) | "Requester may approve own document" |
| Separate person per stage | Per workflow switch (admin only) | "Different person per stage" |
| Approver needs the Approve grant | Per workflow switch (admin only) | "Approver also needs the Approve permission" |

## 6. Data
No numbering series of its own. Main tables (columns in [database reference](../../12-reference/database/main.md) and [organization](../../12-reference/database/organization.md)):
| Area | Tables |
|---|---|
| Identity | `users`, `roles`, `user_roles`, `user_sessions`, `modules` |
| Approval | `approval_workflows`, `approval_workflow_stages`, `approval_requests`, `approval_request_steps`, `approval_delegations` |
| Organization | `companies` and its addresses, contacts, documents, financial years; `branches`, `departments`, `cost_centers`, `profit_centers`, `branch_user_assignments`, `organization_settings` |
| Governance | `access_validities`, `access_reviews`, `access_review_lines`, `sod_mitigations`, `permission_denials`, `job_runs`, `system_error_logs` |
| Cross-cutting | `audit_logs`, `notifications`, `module_settings`, `idempotency_records`, `feedback` |
| Releases | `mobile_app_releases` |

## 7. Interfaces
- API: [main](../../12-reference/api/main.md) (93 operations), [organization](../../12-reference/api/organization.md) (94 operations), [typing_assist](../../12-reference/api/typing_assist.md), [platform-core](../../12-reference/api/platform-core.md).
- Notifications: [events](../../12-reference/notification-events.md) (role-routed events and direct types). Channels: Portal bell, Email, Microsoft Teams.
- Scheduled jobs: [jobs](../../12-reference/scheduled-jobs.md). Platform owns the scheduler wrapper, the monitor, the nightly user sync, approval escalations, access expiry and review reminders, and log pruning.
- Microsoft Graph, Teams and SharePoint: [Graph](../../05-integration/microsoft-graph.md), [Teams](../../05-integration/teams.md), [SharePoint](../../05-integration/sharepoint.md).
- Other modules call Platform through: `get_current_user`, `require_app_access`, `require_tab_action`, `require_feature_action`, `apply_scope`, `approval_engine.submit/decide`, `notify_user`, `notify_event`, `managed_documents.register`.

## 8. Settings (gear icon)
Platform settings live in Organization, not in a module gear.
| Switch | Default | Effect |
|---|---|---|
| Access token lifetime | 15 minutes (allowed 5 to 120) | How long a sign-in token works before it is refreshed |
| Session lifetime | 30 days, sliding (allowed 1 to 30) | Days without opening the portal before sign-in is needed again |
| Idle timeout | 0 = off (up to 10080 minutes) | Signs a session out at refresh time when the current session row is older than this (every refresh creates a new row, so it measures time since the last refresh) |
| Concurrent sessions per user | 0 = unlimited (up to 20) | Oldest session is revoked when the limit is passed |
| App lock | On | Asks for the app password |
| App lock after idle | 15 minutes (1 to 480) | Lock after no real activity |
| App password minimum length | 6 (4 to 32) | Policy for new app passwords |
| Approval workflow switches | Off | See section 5 |

Server environment (names only, values never in documents): `PORTAL_ADMIN_EMAIL`, `DOMAIN_EMAIL`, `SECURE_COOKIES`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, `TRUSTED_PROXIES`, `DEFAULT_DATA_SCOPE`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `SHAREPOINT_SITE_ID`. See [Configuration](../../12-reference/configuration.md).

## 9. Known limits and deferred items
- The one portal admin is fixed by server setting; nobody can promote or demote an admin in the portal.
- Browser sign-in state is a signed cookie (`oauth_state`, 10 minutes) and works with any number of workers. The Teams popup one-time codes (120 seconds) and the Azure key cache still sit in process memory, so a Teams popup hand-off that lands on another worker would fail. verify: production runs one worker. (The Teams token replay check was removed by owner decision 2026-10-27.)
- `data_access_scopes` on a user and `Role.data_scopes` are enforced only for record tables registered with `register_scoped`; masters, settings and lookups are organization-wide by design.
- Some routes check only that the user is signed in (feedback, notifications, directory, modules list); business modules narrow further.
- `JOB_INFO` in `core/jobs.py` labels 16 jobs, but the scheduler starts more (see [Workflows](workflows.md) section 5). Jobs without a label show their id in the System Monitor.
- Settings framework is adopted by Accounts, Procurement, CRM, Maintenance, Service, HR and Store. Quality, Design and others keep their own settings routes. Number series and master lists are not in the framework yet.

## Open points
- verify: whether `/dashboard/users` pages are still linked anywhere or are dead routes.
- verify: production worker count (affects the in-memory Teams one-time codes).
- verify: the `modules` registry `is_active` flag has no effect on access since `get_apps` is derived from grants.
- verify: all Teams app and tenant identifiers are only in code and the Teams manifest, never in documents.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Access and permissions](access-and-permissions.md) · [Authorization architecture](authorization-architecture.md)
- [Reference: API main](../../12-reference/api/main.md) · [API organization](../../12-reference/api/organization.md) · [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md) · [Scheduled jobs](../../12-reference/scheduled-jobs.md)
- [Security](../../04-security/security.md) · [ADR 0002 Microsoft SSO](../../11-decisions/0002-microsoft-sso.md) · [ADR 0005 Role UI visibility](../../11-decisions/0005-role-ui-visibility-rules.md)
