---
doc_id: ERP-MOD-SEC-003
title: Security - Users and provisioning
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, HR staff, security reviewers, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/main/routes/users.py, backend/app/modules/main/models/user.py, backend/app/modules/main/schemas/user.py, backend/app/modules/main/services/azure_sync.py, backend/app/auth/microsoft.py, backend/app/modules/organization/services/provisioning.py, backend/app/modules/organization/services/department_membership.py, backend/app/modules/organization/routes/security.py, backend/app/modules/hr/services/exit_guard.py, backend/app/modules/hr/services/workforce_link.py, backend/app/modules/hr/routes/employees.py, backend/app/modules/hr/services/employee_sync.py, backend/app/modules/hr/services/lifecycle.py, backend/app/cli/set_admin.py, backend/app/core/features/organization.py, backend/app/core/events/organization.py, backend/app/core/events/security_alerts.py, backend/app/main.py, frontend/src/app/dashboard/organization/users/page.tsx, frontend/src/app/dashboard/users/page.tsx, frontend/src/app/dashboard/users/[id]/page.tsx, frontend/src/components/organization/HrRecordLinkPanel.tsx, frontend/src/components/organization/OrganizationNav.tsx
---

# Security - Users and provisioning

This document covers the portal user account: how it is created, what it holds, how it is changed, deactivated and reactivated, how the Microsoft Entra (Azure AD) directory sync works, how the user is linked to a branch and a department, and the screens and routes of Organization › Users. Sign-in, tokens and the app password lock are in [authentication-and-sessions.md](authentication-and-sessions.md). The role model, the permission matrix and data scope are in [role-model-and-permissions.md](role-model-and-permissions.md) and [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md). The audit trail is in [audit-trail.md](audit-trail.md). Branches and departments as master data are described in a later module; this document mentions them only where the user account depends on them. The HR employee record is also outside this document; only the points where it touches the account are described.

Generated references: [Main API](../../03-reference/api/main.md), [Main tables](../../03-reference/database/main.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md), [permissions](../../03-reference/permissions.md).

All routes are under `/api/v1` and the router prefix `/users` unless stated (`backend/app/modules/main/routes/users.py:42`, `backend/app/main.py:626`).

## 1. Place in the business flow

Everyone who works in the portal is a row of `users`. A user is an identity (email, Microsoft object id) plus approval flags and personal overrides. What the person may open and do comes from roles and extra grants, never from the user row alone (`backend/app/modules/main/models/user.py:13`). The user's department, branch and reporting manager feed approvals, data scope and task teams in other modules.

Accounts are not created by an administrator typing a name. They appear in one of two ways (section 4): the first Microsoft sign-in or the Azure directory sync. Once an account exists, a portal admin may link it to an HR employee record (section 6); a record is never linked automatically. No route in the portal creates a user directly; the only code that does is the sign-in and the sync (a search of `backend/app` for user creation finds `routes/auth.py`, `services/azure_sync.py`, a repository helper used by an unused service, and a transient never-saved object in the Quality module) (`backend/app/modules/main/routes/auth.py:535`, `backend/app/modules/main/routes/auth.py:774`, `backend/app/modules/main/services/azure_sync.py:121`, `backend/app/modules/main/repositories/user.py:13`, `backend/app/modules/quality/services/authz.py:155`).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Users (read-only list) | `/dashboard/organization/users` | The Organization nav tab "Users". Search by name or email; columns User, Email, Department, Branch, Role, Modules, Approval Roles, Status. A row opens the user page. No actions. The Approval Roles column names the flags the person holds, with the screen names "Director" (`is_partner`) and "Senior manager" (`is_director`) | `frontend/src/components/organization/OrganizationNav.tsx:17`, `frontend/src/app/dashboard/organization/users/page.tsx:73`, `frontend/src/app/dashboard/organization/users/page.tsx:101`, `frontend/src/app/dashboard/organization/users/page.tsx:17` |
| Users (working list) | `/dashboard/users` | Heading "Users", text "Manage portal users, roles, and module access". Tabs "All Users", "Active Users", "Inactive Users" with counts; search; the button "Sync from Microsoft (Entra ID)" for users who hold Users › Create; columns User, Email, Designation, Department, Office Location, Role, Apps, Status | `frontend/src/app/dashboard/users/page.tsx:17`, `frontend/src/app/dashboard/users/page.tsx:103`, `frontend/src/app/dashboard/users/page.tsx:162`, `frontend/src/app/dashboard/users/page.tsx:179` |
| User page | `/dashboard/users/[id]` (a signed link) | Seven tabs, section 2.2 | `frontend/src/app/dashboard/users/[id]/page.tsx:56` |

The Organization tab highlights for both `/dashboard/users` and the user pages (`frontend/src/components/organization/OrganizationNav.tsx:64`). Both lists need View on Organization › Users (`frontend/src/app/dashboard/organization/users/page.tsx:37`, `frontend/src/app/dashboard/users/page.tsx:20`). Rows link to the user page through a signed record reference, never a raw id (`frontend/src/app/dashboard/users/[id]/page.tsx:76`). An altered link shows the invalid-link page with "Back to users" (`frontend/src/app/dashboard/users/[id]/page.tsx:114`).

The status shown is "Active" or "Inactive" (`frontend/src/app/dashboard/users/page.tsx:306`). The Role column of the working list shows "Admin", the names of the user's roles, or "No extra role" (`frontend/src/app/dashboard/users/page.tsx:265`). An admin has "All" modules; others have the modules in `apps`, or "None".

The Sync from Microsoft button is on the working list, `/dashboard/users`. The Organization nav "Users" tab opens the read-only list, which has no sync button, and the only link back to the working list in normal use is the "← Back" button of a user page. A second link exists only on the invalid-link page ("Back to users", `frontend/src/app/dashboard/users/[id]/page.tsx:114`). Both lists are routes of the same permission (see Code observations).

### 2.1 The Sync action

The button asks "Sync users from Microsoft (Entra ID)?" with "This pulls the latest names, emails, designations and departments from Microsoft Entra ID and adds new joiners. New people get no module access until you give them a role." and the confirm label "Sync now". While running it shows "Syncing…". A failure shows the title "Microsoft sync failed" with the server's message or "The Microsoft (Entra ID) sync failed — check the app has directory-read permission in Entra and try again." The call allows 120 seconds (`frontend/src/app/dashboard/users/page.tsx:81`, `frontend/src/app/dashboard/users/page.tsx:121`, `frontend/src/lib/api.ts:323`).

### 2.2 The user page

| Tab | Visible with | Content | Source |
|---|---|---|---|
| User Details | always (needs the page's View) | Header with name, status pill, email, designation, department; "Deactivate User" or "Activate User"; read-only work and contact rows (designation, department, office location, branch, reporting manager, date of joining, phone); for a portal admin only, the group "HR employee record" (see below) | `frontend/src/app/dashboard/users/[id]/page.tsx:135`, `frontend/src/app/dashboard/users/[id]/page.tsx:182` |
| Roles & Permissions | Role & Permissions View | Roles (tick list with search and "BUILT-IN" and "Inactive" marks), Approval Roles, Extra permissions, governance panel, Effective access matrix | `frontend/src/app/dashboard/users/[id]/page.tsx:286` |
| Data Access | feature `roles.data_access` view | Personal data scope per module and the plants of "Multiple plants" | `frontend/src/app/dashboard/users/[id]/page.tsx:495` |
| Permission History | feature `users.activity` view | Role, extra-permission and approval-flag changes | `frontend/src/app/dashboard/users/[id]/page.tsx:470` |
| Login History | feature `users.login_history` view | Sessions with state, IP, device; "Sign out everywhere" | `frontend/src/app/dashboard/users/[id]/page.tsx:584` |
| User Activity | feature `users.activity` view | What the user did (audit rows performed by them) | `frontend/src/app/dashboard/users/[id]/page.tsx:627` |
| User Documents | feature `users.documents` view | Uploaded identity and joining documents | `frontend/src/app/dashboard/users/[id]/page.tsx:656` |

**HR employee record (portal admin only).** The group "HR employee record" shows only when the signed-in user's role is `admin` (`frontend/src/app/dashboard/users/[id]/page.tsx:190`, `frontend/src/app/dashboard/users/[id]/page.tsx:253`). Its row "Linked record" shows the HR record of the account as the full name and "ID <employee code>" ("Unnamed record" when the name is empty), or "Loading…", or the load error "Could not load the linked HR record." (`frontend/src/components/organization/HrRecordLinkPanel.tsx:63`, `frontend/src/components/organization/HrRecordLinkPanel.tsx:32`). When there is none it says "Not linked — this account has no attendance, leave or My HR yet." with the button "Link HR employee", disabled with the hint "Activate the user first" for an inactive account (`frontend/src/components/organization/HrRecordLinkPanel.tsx:70`, `frontend/src/components/organization/HrRecordLinkPanel.tsx:72`). The button opens the sheet "Link HR employee" with a searchable list "Employee record" (placeholder "Pick the person's HR record…"; each entry shows name, ID, work email and "(same email)" when it equals the account email), the hint "After linking, machine punches with this record's Employee ID, leave and My HR belong to <name>. Linking gives no role; roles stay under Roles & Permissions.", and the buttons Cancel and Link ("Linking…" while saving). With no free record it says "Every HR record already has a portal account. HR adds a new record in HR › Employees › Add Employee." Saving with nothing picked says "Pick the HR employee record that belongs to this person."; a failed save shows the server's message or "The HR record could not be linked." (`frontend/src/components/organization/HrRecordLinkPanel.tsx:77`, `frontend/src/components/organization/HrRecordLinkPanel.tsx:49`, `frontend/src/components/organization/HrRecordLinkPanel.tsx:56`, `frontend/src/components/organization/HrRecordLinkPanel.tsx:102`, `frontend/src/components/organization/HrRecordLinkPanel.tsx:104`). The routes behind it are in section 6.

The tab visibility rules are `frontend/src/app/dashboard/users/[id]/page.tsx:65`. The profile text says "Name, email, designation, department and office location are synced from Azure AD and aren't editable here." (`frontend/src/app/dashboard/users/[id]/page.tsx:226`).

**User Details actions.** The deactivate or activate button shows only for holders of Users › Edit, is disabled for the person's own account ("You cannot deactivate your own account"), and before deactivating an approver the page asks "Deactivate an approver?" with the warning text built from the approval workflows: the stages where the person is the only approver ("<name> is the only approver of: <module › document (stage n “name”)> — those documents will be refused on submit until another approver is set in Organization › Approval Workflows.") and the count of approvals waiting ("<n> approval(s) are waiting on <name> now. They stay with them until escalation or an admin acts — if they are leaving or moving, complete their exit / transfer in HR › Lifecycle first, which hands them to the handover person."). The confirm label is "Deactivate anyway" (`frontend/src/app/dashboard/users/[id]/page.tsx:198`, `frontend/src/app/dashboard/users/[id]/page.tsx:204`, `frontend/src/app/dashboard/users/[id]/page.tsx:222`, `frontend/src/app/dashboard/users/[id]/page.tsx:232`).

**Roles & Permissions.** For an admin user the tab only says that admins can do everything, so roles do not apply, and that the role can be changed to User on the User Details tab. That tab has no such control and the server refuses a role change (see Code observations). For anyone else:

- Roles: tick the roles; "Save Roles" shows with the permission to edit role holders. The notice after saving is "Roles saved — the user gets the new access on their next page load." Default ("applies to everyone") roles are listed as "Everyone also gets: ..." and cannot be ticked (`frontend/src/app/dashboard/users/[id]/page.tsx:346`, `frontend/src/app/dashboard/users/[id]/page.tsx:374`, `frontend/src/app/dashboard/users/[id]/page.tsx:397`).
- Approval Roles: "Director" (the `is_partner` flag; read-only, shown as "✓ Director" or "Not a Director", set only in Company Info › Directors, with the link "change in Company Info →") plus 12 flags: Senior manager (the `is_director` flag), Department Head, Plant Head, Project Head, Purchase Head, Finance Manager, Purchase Manager, Store Manager, Production Manager, Design Manager, R&D Manager, Project Manager. A flag routes approvals; it is not a permission. The page text reads "Who approvals are routed to — not a permission. ... Directors are set in Company Info › Directors." Saving shows "Approval roles saved." (`frontend/src/app/dashboard/users/[id]/page.tsx:271`, `frontend/src/app/dashboard/users/[id]/page.tsx:405`, `frontend/src/app/dashboard/users/[id]/page.tsx:413`, `frontend/src/app/dashboard/users/[id]/page.tsx:423`).
- Extra permissions (this user only): a permission matrix for exceptions, saved with "Save Extra Permissions"; the notice is "Extra permissions saved." (`frontend/src/app/dashboard/users/[id]/page.tsx:430`, `frontend/src/app/dashboard/users/[id]/page.tsx:443`).
- Role and extra-permission saves go through the segregation-of-duties check, which may ask for a mitigation reason (see [segregation-of-duties-and-access-reviews.md](segregation-of-duties-and-access-reviews.md)) (`frontend/src/app/dashboard/users/[id]/page.tsx:397`).
- A non-admin looking at their own account sees "This is your own account — only an admin can change your roles, extra permissions or approval flags." and cannot save (`frontend/src/app/dashboard/users/[id]/page.tsx:394`).

**Login History.** Shows "Login History · <n> live". Each session shows "Signed in <time>", a pill ("Live", "Expired" or the end reason: "Signed out", "Signed out by admin", "Idle timeout", "Renewed", "Device limit", "Deactivated", else "Revoked"), last used, expiry, IP and device. The "last used" time is stamped only when the session token is renewed, not on each request (`backend/app/modules/main/routes/auth.py:798`, `backend/app/modules/main/routes/auth.py:968`). "Sign out everywhere" shows for holders of Organization › Security & Sessions edit; it asks "End every live session of this user? They will have to sign in again." and then reports "Signed out of <n> session(s)." (`frontend/src/app/dashboard/users/[id]/page.tsx:582`, `frontend/src/app/dashboard/users/[id]/page.tsx:601`, `frontend/src/app/dashboard/users/[id]/page.tsx:606`).

**User Documents.** "+ Add Document" opens a sheet "Add User Document" ("ID proof, offer letter, certificate or agreement — stored in SharePoint"). Document types: ID Proof, Offer Letter, Certificate, Agreement, Other. Confidentiality choices: Public, Internal, Confidential (default Confidential). Required: a file ("Select a file to upload") and the document name ("Document Name is required"). The list offers "Open" (with export permission) and "Delete" (with delete permission); delete asks "Delete this document?" (`frontend/src/app/dashboard/users/[id]/page.tsx:649`, `frontend/src/app/dashboard/users/[id]/page.tsx:670`, `frontend/src/app/dashboard/users/[id]/page.tsx:709`, `frontend/src/app/dashboard/users/[id]/page.tsx:712`).

## 3. The user record

Table `users` (`backend/app/modules/main/models/user.py:21`). Fields that matter to security:

| Field | Meaning | Source |
|---|---|---|
| `email` (unique, indexed), `name` | Identity shown everywhere. Email is the Microsoft address | `backend/app/modules/main/models/user.py:23` |
| `azure_id` (unique, nullable) | Microsoft object id; the identity key at sign-in | `backend/app/modules/main/models/user.py:25` |
| `role` | `user` or `admin` (default `user`). Admin sees and does everything and is set only from the server | `backend/app/modules/main/models/user.py:26`, `backend/app/modules/main/routes/users.py:44` |
| `is_active` | Whether the person can sign in (default true) | `backend/app/modules/main/models/user.py:27` |
| `designation`, `department`, `department_id`, `phone`, `office_location`, `branch_id` | Profile and organization links. `department` is the display text of the Department `department_id` points to | `backend/app/modules/main/models/user.py:28` to `backend/app/modules/main/models/user.py:42` |
| `reporting_manager_id`, `date_of_joining` | Manager and joining date | `backend/app/modules/main/models/user.py:105` |
| `is_azure_admin` | Entra Global Administrator flag, information only | `backend/app/modules/main/models/user.py:49` |
| `is_department_head`, `is_project_head`, `is_plant_head`, `is_purchase_head`, `is_director` (shown as "Senior manager"), `is_partner` (shown as "Director"), `is_design_manager`, `is_rnd_manager`, `is_production_manager`, `is_project_manager`, `is_store_manager`, `is_purchase_manager`, `is_finance_manager` | Approval-routing flags | `backend/app/modules/main/models/user.py:55` to `backend/app/modules/main/models/user.py:78` |
| `granular_permissions` | The user's extra grants on top of roles | `backend/app/modules/main/models/user.py:117` |
| `data_access_scopes` | Personal data-scope overrides per module | `backend/app/modules/main/models/user.py:120` |
| `notification_overrides` | Personal channel overrides per notification event | `backend/app/modules/main/models/user.py:125` |
| `notifications_enabled` | Personal opt-out of bell and Teams notices (default true) | `backend/app/modules/main/models/user.py:112` |
| `last_login_at` | Set at each successful sign-in | `backend/app/modules/main/models/user.py:126` |
| `app_password_*`, `app_temp_password_*` | App lock data (hashes only) | `backend/app/modules/main/models/user.py:131` to `backend/app/modules/main/models/user.py:137` |
| `roles` | Roles held (many to many) | `backend/app/modules/main/models/user.py:138` |
| `assigned_apps`, `erp_permissions` | Legacy; module access no longer reads them | `backend/app/modules/main/models/user.py:43`, `backend/app/modules/main/models/user.py:46` |
| `hashed_password`, `must_change_password`, `encrypted_graph_refresh_token`, `service_permissions` | Dormant columns with no reader | `backend/app/modules/main/models/user.py:84` to `backend/app/modules/main/models/user.py:100` |

`is_partner` has no field in the user update schema: it is set only in Company Info › Directors (the route `PUT /organization/company/partners` sets and clears it) (`backend/app/modules/organization/routes/company.py:186`, `backend/app/modules/organization/routes/company.py:214`, `backend/app/modules/main/schemas/user.py:11`, `backend/app/modules/main/models/user.py:63`).

**Module access of a user.** An admin gets every module in `AVAILABLE_APPS`. Anyone else gets each module in which they hold at least one `:view` grant, from roles or extras; the grant for the buyer desk adds the purchase module (`backend/app/modules/main/models/user.py:10`, `backend/app/modules/main/models/user.py:184`). `AVAILABLE_APPS` lists erp, rnd, crm, p2p, store, purchase, quality, projects, accounts, hr, production, design, electrical, hydraulic and maintenance.

### Statuses of a user

A user has one switch, `is_active`. Who may flip it and when:

| From | To | Trigger | Source |
|---|---|---|---|
| (none) | active | First Microsoft sign-in, Azure sync | `backend/app/modules/main/routes/auth.py:535`, `backend/app/modules/main/services/azure_sync.py:130` |
| active | inactive | Administrator Deactivate | `backend/app/modules/main/routes/users.py:871` |
| active | inactive | Azure sync finds the person gone from the tenant (audit action `azure_deactivated`) | `backend/app/modules/main/services/azure_sync.py:162` |
| active | inactive | HR exit completed (audit "Portal account of <name> deactivated on exit <no>; <n> session(s) revoked") | `backend/app/modules/hr/services/lifecycle.py:1336` |
| active | inactive | Browser sign-in of an exited employee | `backend/app/modules/main/routes/auth.py:548` |
| inactive | active | Administrator Activate (refused for an exited employee) | `backend/app/modules/main/routes/users.py:889` |
| inactive | active | Azure sync, only when it deactivated the person itself or an administrator last activated them, and HR has not exited them | `backend/app/modules/main/services/azure_sync.py:47`, `backend/app/modules/main/services/azure_sync.py:111` |
| inactive | active | HR joining event completed for a rehire | `backend/app/modules/hr/services/lifecycle.py:785` |

## 4. Provisioning

### 4.1 First sign-in

The account is created at the first successful Microsoft sign-in with role `user`, active, and no roles. The details are in [authentication-and-sessions.md](authentication-and-sessions.md) section 3.3. Right after creation the sign-in calls `link_pending_profile`, which is switched off and always answers False, so no HR record is adopted; the call is wrapped so that nothing in it can stop the sign-in (section 6) (`backend/app/modules/main/routes/auth.py:355`, `backend/app/modules/hr/services/workforce_link.py:138`, `backend/app/modules/hr/services/workforce_link.py:143`).

### 4.2 Azure directory sync

One body serves the administrator action and the nightly job (`backend/app/modules/main/services/azure_sync.py:67`).

| Entry point | Who or when | Source |
|---|---|---|
| `POST /users/sync-azure` | Users › Create | `backend/app/modules/main/routes/users.py:924` |
| Job `azure_user_sync` ("Microsoft Entra user sync") | Every night at 02:00 in the scheduler's time zone, Asia/Kolkata | `backend/app/main.py:1060`, `backend/app/main.py:925`, `backend/app/core/jobs.py:39` |

The job skips with a warning when `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` or `AZURE_TENANT_ID` is not set, and on a Graph failure logs the real error without raising (`backend/app/modules/main/services/azure_sync.py:188`). The route answers 503 with a safe message when Graph cannot be read: "Couldn't read the user list from Azure AD." plus the fix text "Check that the portal's Azure app still has directory read permission and its secret has not expired, then try again." and a reference (`backend/app/modules/main/routes/users.py:935`, `backend/app/core/safe_errors.py:16`).

**What it reads.** Every enabled tenant user with id, display name, mail, user principal name, job title, department, mobile phone, office location and account-enabled flag, paged by 999, plus one manager lookup per user; and the members of the Global Administrator role. The Graph calls use an app-only token and need directory read permissions with admin consent. A failed administrator lookup raises, so a failure is never read as "nobody is an administrator" (`backend/app/auth/microsoft.py:106`, `backend/app/auth/microsoft.py:159`, `backend/app/auth/microsoft.py:167`).

**Which people are taken.** Only people whose email is in the company domain (`DOMAIN_EMAIL`, when set) and not one of the shared mailboxes `accounts`, `corporate`, `info`, `prpl`, `pew.research`, `service` (`backend/app/modules/main/services/azure_sync.py:23`, `backend/app/modules/main/services/azure_sync.py:26`). Guests and shared mailboxes are not created. A user already stored who no longer passes the filter is treated like a leaver.

**What it does, in order** (`backend/app/modules/main/services/azure_sync.py:88`):

1. For each person, find the user by email (an exact match) and update the Microsoft id, the name, the phone and the office location. Department and designation are updated only when HR does not own them. The Global Administrator flag is stored. A new person becomes a user with role `user`, active and no roles. The call to `link_pending_profile` after the new row is created does nothing (section 6) (`backend/app/modules/main/services/azure_sync.py:137`, `backend/app/modules/main/services/azure_sync.py:139`).
2. If the user is inactive, the sync reactivates them only when HR has not exited them and the latest activation audit row says the sync deactivated them or an administrator activated them; an administrator-deactivated user, or one with no such row, stays inactive. The audit row is "<name> re-activated by Azure AD sync (back in the tenant)".
3. After all rows exist, the reporting manager is resolved from the Microsoft manager (null when none), except for users whose organization fields HR owns and for a Director (`is_partner`), whose line is set in Company Info › Directors and never from Azure (`backend/app/modules/main/services/azure_sync.py:151`). The browser sign-in applies the same two exceptions (`backend/app/modules/main/routes/auth.py:583`).
4. Each synced user is linked to a branch and a department (section 5).
5. Every stored user with a Microsoft id that is not in the active tenant list is deactivated, their sessions are revoked, and an audit row `azure_deactivated` is written ("<name> deactivated by Azure AD sync (no longer an active member of the tenant)").

The route then returns the whole list, with the same filter as the normal list (`backend/app/modules/main/routes/users.py:940`). The sync gives a new user no module access: roles must be assigned.

**HR ownership.** When the HR employee profile has `org_fields_locked` (true by default on a profile), department, designation, reporting manager and branch are not overwritten by sign-in or sync (`backend/app/modules/hr/services/employee_sync.py:48`, `backend/app/modules/hr/services/employee_sync.py:10`).

### 4.3 Portal admin from the server

The portal admin cannot be created or removed in the portal. `PORTAL_ADMIN_EMAIL` names exactly one address (more than one is rejected). It is applied at every server start by the entrypoint and when that person signs in. The target must exist and be active; every other admin becomes a `user` and keeps their roles; each change is audited and the Directors (users with `is_partner`) and the new admin are told by bell and Teams ("Portal admin changed") (`backend/app/cli/set_admin.py:1`, `backend/app/cli/set_admin.py:37`, `backend/app/cli/set_admin.py:49`, `backend/app/cli/set_admin.py:66`, `backend/app/cli/set_admin.py:87`).

A role change request to `PATCH /users/{id}` with a role different from the current one answers 403 "The portal admin can't be changed from the portal. It is the PORTAL_ADMIN_EMAIL setting on the server — ask the person who manages the server to change it and redeploy." and an unknown role value answers 400 "Invalid role" (`backend/app/modules/main/routes/users.py:765`).

## 5. Branch and department link

`sync_user_org_links` runs at browser sign-in and at the sync (`backend/app/modules/organization/services/provisioning.py:122`). It does nothing for a user whose organization fields HR owns. Otherwise:

- A non-empty `office_location` is matched to a Branch by name (case-insensitive) or a Branch is created (the code is the name, with `-2`, `-3` on collision), and `branch_id` is set.
- A non-empty `department` with a branch is matched to a Department under that branch by name, or created. A new Department's head is seeded from the user's reporting manager only if the manager is posted in the same branch. An existing Department gets a head only when it has no head at all; sync never adds, swaps or re-adds heads once any head exists (`backend/app/modules/organization/services/provisioning.py:49`, `backend/app/modules/organization/services/provisioning.py:137`).
- Without a branch, the department is matched by name (same plant first, else the only one with that name). If none matches and the stored link no longer fits the name, the link is dropped and the name text stays.
- The user's `department_id` and `department` are always set together by `set_user_department` (`backend/app/modules/organization/services/department_membership.py:20`).
- The first time a user is linked to a branch, a branch assignment is created (primary if the user has none), active from today, with the user's designation. It is never touched again, so edits on the Assignments tab stick (`backend/app/modules/organization/services/provisioning.py:85`).

Users without a matched Department keep only the text; readers fall back to a case-insensitive name match, preferring the user's plant (`backend/app/modules/organization/services/department_membership.py:1`, `backend/app/modules/organization/services/department_membership.py:39`). Department membership is read by `members_condition` and `peers_condition` (`backend/app/modules/organization/services/department_membership.py:50`, `backend/app/modules/organization/services/department_membership.py:59`). Renaming a Department updates the text of its members (`backend/app/modules/organization/services/department_membership.py:72`).

## 6. People without a login and the HR link

An HR employee record can exist with no account ("no login"). Accounts still come only from Microsoft sign-in or the sync, because HR cannot create a Microsoft mailbox. Since 2026-12-04 the HR forms no longer provision or link accounts, and since 2026-12-05 only a portal admin links an account to a record, by hand (`backend/app/modules/hr/routes/employees.py:520`).

**What no longer happens.**

- Saving a record without an account forces `portal_access` to false, drops `portal_role_id`, and refuses `link_user_id` with 422 "HR employee records are not linked to Microsoft (portal) accounts any more. Add the person with HR > Employees > Add Employee; their portal login, if any, stays separate." (`backend/app/modules/hr/services/employees.py:764`, `backend/app/modules/hr/services/employees.py:767`, `backend/app/modules/hr/services/employees.py:742`).
- `PATCH /hr/employees/{user_id}` for an account that has no HR record answers 422 with the same text; a Microsoft account is never turned into an HR record (`backend/app/modules/hr/routes/employees.py:733`).
- `link_pending_profile` (first sign-in, sync) returns False at once, so a record is never adopted by work email (`backend/app/modules/hr/services/workforce_link.py:138`, `backend/app/modules/hr/services/workforce_link.py:143`).
- The provisioning block of `upsert_worker` (work email check, role check, link) runs only when `portal_access` is true, which the same function has just forced to false (`backend/app/modules/hr/services/employees.py:847`).

**What an admin can do.** The three routes below are under `/hr/employees`. Each checks `is_admin_user` and answers 403 "Only a portal admin can attach a Microsoft account to an HR record. Ask an admin to do it from the record's Portal account section." to anyone else (`backend/app/modules/hr/routes/employees.py:524`, `backend/app/modules/hr/routes/employees.py:535`).

| Route | Purpose | Source |
|---|---|---|
| GET `/linkable-records` (optional `search`) | HR records with no account whose status is not "exited", matched by name, employee code or work email, sorted by employee code then name, at most 1000; each entry has id, full name, employee code and work email | `backend/app/modules/hr/routes/employees.py:538` |
| GET `/by-account/{user_id}/record` | The HR record attached to an account, or null | `backend/app/modules/hr/routes/employees.py:555` |
| POST `/workers/{profile_id}/account` (body `user_id`) | Attach the account to the record (also needs the HR module access of `require_hr`) | `backend/app/modules/hr/routes/employees.py:563` |

The attach route locks the record row and refuses: 404 "HR record #<id> doesn't exist. Go back to the Employees list and refresh."; 409 "<name> (<code>) already has the portal account <email>."; 409 "<name> (<code>) is marked Exited. Rehire them through HR > Lifecycle first, then attach the account."; 404 "That portal account doesn't exist any more. Refresh the list and pick again."; 409 "<email> is deactivated. Re-activate it in Organization > Users first, or pick another account."; 409 "<email> already has its own HR record: <name> (<code>). One account belongs to one employee. Use that record, or remove the duplicate first." (`backend/app/modules/hr/routes/employees.py:571`). On success `link` runs with `give_role=False`: it sets the record's `user_id` and `portal_access`, moves the record's uploaded documents to the account, copies the joining date and the manager only when the user has none, mirrors department, designation and plant onto the user, and gives no role (`backend/app/modules/hr/services/workforce_link.py:112`, `backend/app/modules/hr/services/workforce_link.py:133`, `backend/app/modules/hr/services/employee_sync.py:25`). The commit writes the audit row (entity `hr_employee_profile`, action `account_attached`) "Portal account <email> attached to HR record <name> (<code>) by <admin>" and returns the profile id, user id, name and email (`backend/app/modules/hr/routes/employees.py:591`). There is no route to detach an account again.

The screen for this is the group "HR employee record" on the User Details tab (section 2.2). The interface calls the three routes through `hrApi.hrRecordOfAccount`, `hrApi.linkableHrRecords` and `hrApi.linkHrRecord` (`frontend/src/lib/api.ts:4157`, `frontend/src/lib/api.ts:4162`, `frontend/src/lib/api.ts:4167`).

Whether a no-login worker has any portal right is decided by the record having no `user_id`: such a person is not a `users` row and cannot sign in. The HR record itself belongs to the HR module.

## 7. Deactivation, exit and reactivation

**Administrator deactivation** `PATCH /users/{id}/deactivate` (Users › Edit): refused for the caller's own account (400 "Cannot deactivate your own account"), 404 "User not found", and for an admin target by a non-admin (403, section 8). It sets inactive, revokes every live session of the user (no end reason is recorded), writes the audit row "<admin> deactivated <name>" (action `deactivated`, entity `user`), and notifies holders of the event "User deactivated / reactivated" with "<admin> deactivated <name> (<email>) — they can no longer sign in and their sessions were ended." (`backend/app/modules/main/routes/users.py:857`, `backend/app/modules/hr/services/exit_guard.py:52`). The audit row is also what stops the Azure sync from reactivating them (`backend/app/modules/main/services/azure_sync.py:47`).

**Administrator activation** `PATCH /users/{id}/activate` (Users › Edit): refused with 409 for an exited employee: "<name> was exited in HR & Administration[ on dd-mm-yyyy], so the account can't be re-activated here. If they have rejoined, complete a joining event for them in HR > Lifecycle — that re-activates the account." Otherwise it sets active, writes "<admin> activated <name>" (action `activated`) and notifies "<name> reactivated" — "<admin> reactivated <name> (<email>) — they can sign in again with their existing roles." (`backend/app/modules/main/routes/users.py:889`).

**HR exit.** The exit event removes module access (roles, extras, legacy permissions, admin role), switches the account off and revokes all sessions, in one step with an audit row. A rehire is re-activated only by a completed joining event (`backend/app/modules/hr/services/lifecycle.py:1325`, `backend/app/modules/hr/services/lifecycle.py:1336`, `backend/app/modules/hr/services/lifecycle.py:785`). An exited employee cannot sign in even if their Entra account is enabled (messages in [authentication-and-sessions.md](authentication-and-sessions.md)).

Deactivation takes effect at once: the access token is refused because the user is inactive, and the sessions are revoked (`backend/app/modules/main/routes/auth.py:417`).

## 8. Who can do what

Tab permission: Organization › Users with actions view, create, edit (no delete) (`backend/app/core/permission_registry.py:67`). Feature permissions of the Users tab: Assignments (view, edit), Documents (view, create, delete, export), Login history (view), Activity & permission history (view); each inherits the tab action until a role customises it (`backend/app/core/features/organization.py:37`). The Roles tab features used here: Role users / user roles (members), Extra permissions (extra_permissions), Data access (data_access), Notifications (notifications) (`backend/app/core/features/organization.py:53`). Admin passes every check; roles are denied by default (`backend/app/core/permissions.py:73`, `backend/app/core/permissions.py:99`).

| Route | Permission | Purpose | Source |
|---|---|---|---|
| GET `/users` | Users view | List (query `skip`, default 0, `limit` default 1000, max 5000). Excludes people who are not syncable (other domains, shared mailboxes). Sorted by name. The filter runs before the page is cut | `backend/app/modules/main/routes/users.py:135` |
| GET `/users/directory` | any signed-in user | Active users: id, name, email, department, designation, branch id, the approval-flag booleans (head, project head, plant head, design, R&D, production, project, store, purchase manager, director) | `backend/app/modules/main/routes/users.py:151` |
| GET `/users/permissions/registry` | Role & Permissions view | The module, tab, action catalogue for the matrix | `backend/app/modules/main/routes/users.py:178` |
| GET `/users/{id}` | Users view | One user; 404 "User not found" | `backend/app/modules/main/routes/users.py:189` |
| GET `/users/{id}/assignments` | feature users.assignments view | The user's branch assignments across branches | `backend/app/modules/main/routes/users.py:201` |
| PATCH `/users/{id}` | Users edit | Name and approval flags (section 9) | `backend/app/modules/main/routes/users.py:744` |
| PATCH `/users/{id}/deactivate`, `/activate` | Users edit | Section 7 | `backend/app/modules/main/routes/users.py:857`, `backend/app/modules/main/routes/users.py:889` |
| POST `/users/sync-azure` | Users create | Section 4.2 | `backend/app/modules/main/routes/users.py:924` |
| PUT `/users/{id}/roles` | feature roles.members edit | Replace the user's roles (section 10) | `backend/app/modules/main/routes/users.py:263` |
| PATCH `/users/{id}/permissions` | feature roles.extra_permissions edit | Replace the user's extra grants | `backend/app/modules/main/routes/users.py:223` |
| GET, PUT `/users/{id}/data-scopes` | feature roles.data_access view, edit | Personal data scope per module | `backend/app/modules/main/routes/users.py:346`, `backend/app/modules/main/routes/users.py:359` |
| GET, PUT `/users/{id}/data-plants` | feature roles.data_access view, edit | Plants of the "Multiple plants" scope | `backend/app/modules/main/routes/users.py:424`, `backend/app/modules/main/routes/users.py:437` |
| GET, PUT `/users/{id}/notification-overrides` | feature roles.notifications view, edit | Personal notification channels | `backend/app/modules/main/routes/users.py:490`, `backend/app/modules/main/routes/users.py:503` |
| GET `/users/{id}/effective-permissions` | Role & Permissions view | Every grant held today and where it comes from | `backend/app/modules/main/routes/users.py:543` |
| GET `/users/{id}/permission-history` | feature users.activity view | Up to 200 audit rows of entity type `user_permissions` for this user, newest first | `backend/app/modules/main/routes/users.py:567` |
| GET `/users/{id}/sessions` | feature users.login_history view | Up to 100 sessions, newest first | `backend/app/modules/main/routes/users.py:580` |
| GET `/users/{id}/activity` | feature users.activity view | Up to 200 audit rows performed by the user | `backend/app/modules/main/routes/users.py:591` |
| GET, POST, DELETE `/users/{id}/documents`, GET `.../documents/{doc}/content` | feature users.documents view, create, delete, export | Section 11 | `backend/app/modules/main/routes/users.py:636` to `backend/app/modules/main/routes/users.py:741` |
| POST `/organization/security/users/{id}/revoke-all`, `.../app-password-reset`, `POST /organization/security/sessions/{id}/revoke` | Security & Sessions edit | Sign a user out everywhere, mail a temporary app password, end one session | `backend/app/modules/organization/routes/security.py:66` to `backend/app/modules/organization/routes/security.py:105` |

The routes `GET /users/{id}` and all `{id}` reads return 404 "User not found" for a missing id (`backend/app/modules/main/routes/users.py:197`). The helper `require_admin` exists in this file (403 "Admin privileges required") and no route here uses it (`backend/app/modules/main/routes/users.py:89`).

### Authority checks above the permission

`_ensure_may_manage` (`backend/app/modules/main/routes/users.py:96`): an admin may do everything. A non-admin may never change an admin account: 403 "<name or email> is an admin — only another admin can change an admin account." Where the change touches roles, extras, data scope, plants, notification overrides or approval flags (`own_access`), a non-admin may not change their own: 403 "You can't change your own roles, extra permissions or approval flags. Ask an admin (or another user with Organization › Role & Permissions 'Edit') to make this change."

## 9. Editing a user (`PATCH /users/{id}`)

The body (`UserUpdate`) may carry `name`, `role` and the 12 approval flags. `assigned_apps` or `erp_permissions` in the body answer 400 "Module access and ERP permissions are now given through roles. Open the user's 'Roles & Permissions' tab (or Organization › Role & Permissions) and assign a role instead." (`backend/app/modules/main/schemas/user.py:11`, `backend/app/modules/main/routes/users.py:777`).

- Any approval flag in the body also requires the own-access rule of section 8.
- A rename: a non-admin may not rename their own account: 403 "You can't rename your own account - the name comes from your Microsoft account and CRM matches records by it. Ask an admin to correct it, or change it in Microsoft 365 and sign in again." (`backend/app/modules/main/routes/users.py:809`).
- The fields audited are `name`, `role` and the 12 flags. A change writes one row, entity `user`, action `updated`, summary "<admin> updated <name>: <fields>", with old and new values as JSON (`backend/app/modules/main/routes/users.py:840`, `backend/app/modules/main/routes/users.py:818`).
- A change to any flag raises a security alert "Approval rights of <name> changed" to the admin and every Director with text "<admin> changed the approval flags of <name>: <flag> ON|off" (`backend/app/modules/main/routes/users.py:831`).
- The sign-in code overwrites the name from Microsoft at each browser sign-in, so a rename in the portal is temporary for a person who signs in through the browser (`backend/app/modules/main/routes/auth.py:554`).

## 10. Role assignment, extras, scope and notifications for a user

These routes are owned by the role model; the user-specific behaviour is:

- **Roles** `PUT /users/{id}/roles` (`role_ids`, optional `sod_mitigation_reason`): unknown ids answer 404 "Role(s) not found: <ids> — reload the page." Non-admins may only give a role whose every grant they hold: 403 "You can't assign the role '<role>' — it grants <n> permission(s) you don't hold yourself (e.g. <three ids>). Ask an admin to assign it." and may not widen data scope beyond their own. The change goes through the segregation-of-duties check, then replaces the roles. If the set changed: audit row (entity `user_permissions`, action `update`, "<admin> set roles for <name>: <list or none>"), the event "Role holders changed" to its subscribers, a direct notice "Your access changed" to the user, and a security alert "Roles of <name> changed" (`backend/app/modules/main/routes/users.py:263`).
- **Extras** `PATCH /users/{id}/permissions`: the grants are validated so a non-admin cannot hand out what they do not hold, the segregation check runs, then the list is replaced. Audit: "<admin> updated extra permissions for <name> (+<added>/-<removed>)"; notice to the user; security alert (`backend/app/modules/main/routes/users.py:223`).
- **Data scope** `PUT /users/{id}/data-scopes` (`overrides`: module key to level): an unknown module or "organization" answers 422 "Unknown module '<key>' — reload the page."; an unknown level 422 "Data access must be one of: <labels>." The widening rule of the role model applies. The audit text is "<admin> set personal data access for <name>: <module = level> or follow roles"; the alert says "WIDENED" when a level went up (`backend/app/modules/main/routes/users.py:359`).
- **Plants** `PUT /users/{id}/data-plants` (`plant_ids`): the user's own branch is always included and not stored; a ticked plant becomes an active branch assignment from today, an unticked one is ended today and kept as inactive; a missing plant answers 422 "One of the picked plants no longer exists — reload the page and pick again." (`backend/app/modules/main/routes/users.py:437`).
- **Notification overrides** `PUT /users/{id}/notification-overrides`: keys are `<module>.<event>` of a registered event (422 "'<key>' is not a notification event any more — reload the page."), channels only `bell`, `email`, `teams` (422 "Unknown channel <names> for <key> — use bell, email or teams."); an empty list switches the event off for this user. Security alert types are always delivered by bell and Teams regardless (`backend/app/modules/main/routes/users.py:503`).

Roles, grants, validity dates and the access reviews are defined in [role-model-and-permissions.md](role-model-and-permissions.md) and [segregation-of-duties-and-access-reviews.md](segregation-of-duties-and-access-reviews.md).

## 11. User documents

Documents of a user (identity copies, joining papers) are stored in SharePoint under the configured folder, `user-documents/<user name>`. They are HR data: besides the tick, the caller needs the owner inside their HR data access (`ensure_employee_in_scope`), and files marked "HR Only" or "Confidential" are opened only by HR with HR › Employees › Documents › View, the uploader and admins; an employee never sees their own "HR Only" file. An employee can open their own "Confidential" file (the code comment at line 626 reads "the employee themself (Confidential only)") (`backend/app/modules/main/routes/users.py:602`, `backend/app/modules/main/routes/users.py:608`, `backend/app/modules/main/routes/users.py:619`, `backend/app/modules/main/routes/users.py:623`, `backend/app/modules/main/routes/users.py:625`).

| Rule | Message | Source |
|---|---|---|
| Hidden or missing document | 404 "Document #<doc> not found on user #<user> (or not available to you) — it may have been deleted, belongs to another user, or is marked HR Only / Confidential (open it from HR › Employees › Documents with that permission). Reload the user's Documents tab." | `backend/app/modules/main/routes/users.py:632` |
| Non-admin uploading to their own record | 403 "You can't upload documents to your own record (identity and joining papers are HR's record) - ask HR, or another user with Users › Documents › Create, to add it." | `backend/app/modules/main/routes/users.py:664` |
| Deleting one's own document | 403 "You can't delete your own documents (identity and joining papers are HR's record) — ask HR, or another user with Users › Documents › Delete, to remove it." | `backend/app/modules/main/routes/users.py:731` |
| SharePoint not configured | 503 "SharePoint site is not configured" | `backend/app/modules/main/routes/users.py:667` |

The upload form fields are `file`, `document_type`, `document_name` (required), `document_number`, `issue_date`, `expiry_date`, `issuing_authority`, `confidentiality`, `tags` (comma separated), `remarks`. The document reply also carries `previous_company`, `period_from` and `period_to` (for the document type "Previous Employment", written by the HR upload route); this form and the upload route of this section never set them (`backend/app/modules/main/schemas/user.py:133`, `backend/app/modules/main/models/user_document.py:34`). The content route sends the file inline. Deleting removes the SharePoint file (a SharePoint failure is ignored) and the row (`backend/app/modules/main/routes/users.py:647`, `backend/app/modules/main/routes/users.py:699`, `backend/app/modules/main/routes/users.py:734`).

## 12. Reset and unlock actions for an administrator

| Action | Where | Effect | Source |
|---|---|---|---|
| Sign a user out everywhere | User page › Login History, and Organization › Security & Sessions | Revokes every live session with reason `admin`; audit "<admin> signed out <name> everywhere (<n> session(s))" | `backend/app/modules/organization/routes/security.py:81` |
| Sign out one session | Organization › Security & Sessions | Reason `admin`; audit "<admin> signed out <name> on one device" | `backend/app/modules/organization/routes/security.py:66` |
| Reset an app password | Organization › Security & Sessions, "Reset app password" | Mails a one-time temporary password to the user; the administrator never sees it | `backend/app/modules/organization/routes/security.py:97` |
| Unlock an app-password lockout | the same reset | Entering the temporary password clears the failures and the 15-minute lock | `backend/app/modules/main/services/app_lock.py:226` |
| Re-link a Microsoft account | "ask the portal admin to re-link it in Users" | The text appears in the sign-in refusal; no route or button changes `azure_id` (a search of `users.py` and the user page finds none) | `backend/app/modules/main/routes/auth.py:247` |

The reset route has no user-page button; the only caller is the Security & Sessions screen (`frontend/src/app/dashboard/organization/security/page.tsx:114`, `frontend/src/lib/api.ts:5310`). The screens are in [security-settings-and-device-apps.md](security-settings-and-device-apps.md).

## 13. Audit and notifications of user changes

| What | Audit row (entity, action) | Notice | Source |
|---|---|---|---|
| Name or flags edited | `user`, `updated` | Security alert for flags | `backend/app/modules/main/routes/users.py:821`, `backend/app/modules/main/routes/users.py:833` |
| Deactivated, activated | `user`, `deactivated` / `activated` | Event "User deactivated / reactivated" (organization, bell by default; permission Users view), the actor and the user are skipped | `backend/app/modules/main/routes/users.py:877`, `backend/app/core/events/organization.py:49` |
| Sync deactivated, sync reactivated | `user`, `azure_deactivated` / `activated` (no actor) | none | `backend/app/modules/main/services/azure_sync.py:114`, `backend/app/modules/main/services/azure_sync.py:169` |
| Roles changed | `user_permissions`, `update` | Event "Role holders changed", direct "Your access changed", security alert | `backend/app/modules/main/routes/users.py:307` |
| Extras, data scope, plants, notification overrides | `user_permissions`, `update` | direct "Your access changed" for extras, data scope and plants (not for notification overrides); security alerts for extras, data scope and plants. The notification-overrides route sends a security alert only when the personal channels of security alert types changed (`security_keys_changed`); other override changes send none | `backend/app/modules/main/routes/users.py:246`, `backend/app/modules/main/routes/users.py:387`, `backend/app/modules/main/routes/users.py:467`, `backend/app/modules/main/routes/users.py:528` |
| Portal admin set from the server | `user`, `role_changed` | Direct "Portal admin changed" to the Directors (`is_partner`) and the new admin, bell and Teams | `backend/app/cli/set_admin.py:66`, `backend/app/cli/set_admin.py:87` |
| Sign-ins, sign-outs, sessions | `login` rows | none | [authentication-and-sessions.md](authentication-and-sessions.md) |

Security alerts go to the portal admin and every Director by bell and Teams, with identical text to the same person within a short window skipped (`backend/app/core/events/security_alerts.py:30`, `backend/app/core/events/security_alerts.py:42`, `backend/app/core/events/security_alerts.py:109`). The audit trail is in [audit-trail.md](audit-trail.md).

## 14. Exports

The Users routes contain no Excel or CSV export and no bulk import. The only file download is a user document (`backend/app/modules/main/routes/users.py:699`). The bulk delete guard in the request middleware names `users` among the collections on which a DELETE without an id is refused; no route deletes a user (`backend/app/middleware/owasp.py:208`).

## 15. Rules and limits

- Email is unique and indexed; the Microsoft id is unique (`backend/app/modules/main/models/user.py:23`, `backend/app/modules/main/models/user.py:25`).
- Users are never deleted. They are deactivated; history stays.
- A sync's deactivation is not limited by a minimum count: every Microsoft-linked user missing from the filtered tenant list is deactivated (`backend/app/modules/main/services/azure_sync.py:162`).
- The list `GET /users` hides non-syncable emails (guests, shared mailboxes) even if a row exists (`backend/app/modules/main/routes/users.py:146`).
- `GET /users/directory` lists every active user, including those hidden from `GET /users`, to any signed-in user (`backend/app/modules/main/routes/users.py:159`).

## 16. Not built or switched off

- No admin screen creates, deletes, renames or re-links a user's Microsoft id; the profile is "synced from Azure AD and aren't editable here".
- Module access and ERP permissions on the user row are legacy and refused by the update route (`backend/app/modules/main/routes/users.py:777`).
- The validity lists `VALID_ERP_PERMISSIONS`, `VALID_P2P_PERMISSIONS` and `VALID_GRANULAR_PERMISSIONS` are defined and not used by any route in this file (`backend/app/modules/main/routes/users.py:54`, `backend/app/modules/main/routes/users.py:64`, `backend/app/modules/main/routes/users.py:71`).
- `UserService` and `UserRepository.create` are not called by any route.
- The wages and contractor side of "no-login" workers is outside this module and not described here.

## Code observations

- **Sync button is hard to reach.** The Organization Users tab opens the read-only list; the list with the sync button is reached only through the "← Back" button of a user page (`frontend/src/components/organization/OrganizationNav.tsx:17`, `frontend/src/app/dashboard/users/[id]/page.tsx:146`, `frontend/src/app/dashboard/users/page.tsx:162`).
- **Admin tab text points to a missing control.** It says to change the role to User on the User Details tab; that tab has no role control and the server refuses any role change (`frontend/src/app/dashboard/users/[id]/page.tsx:357`, `backend/app/modules/main/routes/users.py:770`).
- **Email matching differs.** Sign-in matches email case-insensitively; the sync matches it exactly, so a differently cased address in Microsoft could create a second row if the stored case differs (`backend/app/modules/main/routes/auth.py:261`, `backend/app/modules/main/services/azure_sync.py:96`).
- **Deactivation records no reason.** `revoke_user_sessions` stamps `revoked_at` only; the page's label "Deactivated" and the model comment name a reason that is never written (`backend/app/modules/hr/services/exit_guard.py:61`, `frontend/src/app/dashboard/users/[id]/page.tsx:582`).
- **Document confidentiality choices.** The form offers Public, Internal and Confidential; the rules test "hr only" and "confidential", so "HR Only" cannot be chosen from this form (`frontend/src/app/dashboard/users/[id]/page.tsx:650`, `backend/app/modules/main/routes/users.py:605`).
- **Sync deactivates already-inactive rows too.** The loop sets `is_active = False` for every missing user and writes the audit row only if they were active (`backend/app/modules/main/services/azure_sync.py:163`).
- **Notification of a reactivation reuses the deactivation event.** Both use the event key `user_deactivated` (`backend/app/modules/main/routes/users.py:881`, `backend/app/modules/main/routes/users.py:916`).
- **Unused helpers.** `require_admin` and the three permission-id sets are not used (section 16).
- **Rename is overwritten at sign-in** (section 9).
- **Unused client method.** `usersApi.updateRole` sends `PATCH /users/{id}` with `role`; a search of `frontend/src` finds no caller, and the server refuses any role change (`frontend/src/lib/api.ts:302`, `backend/app/modules/main/routes/users.py:770`).
- **Retired HR provisioning code is still present.** `validate_work_email`, `check_role`, `_give_role` and the role part of `link` belong to the removed "Portal Access" flow and have no reachable caller now: the only caller of the first two is the block that cannot run (section 6) (`backend/app/modules/hr/services/workforce_link.py:29`, `backend/app/modules/hr/services/workforce_link.py:73`, `backend/app/modules/hr/services/workforce_link.py:94`, `backend/app/modules/hr/services/employees.py:848`).
- **Attach refusal points to a section that this document could not confirm.** The 403 text says to use "the record's Portal account section"; the only screen found for linking is the group on the user page (`backend/app/modules/hr/routes/employees.py:524`, `frontend/src/components/organization/HrRecordLinkPanel.tsx:63`).

## Open questions

- Which users are active, which roles they hold, and whether the nightly sync runs successfully live cannot be read from the code. The job is registered unconditionally and skips only when the three Azure settings are empty (`backend/app/main.py:1062`, `backend/app/modules/main/services/azure_sync.py:193`).
- Whether `DOMAIN_EMAIL` is set live decides whether guests and other domains are filtered at sign-in and in the sync (`backend/app/core/config.py:129`, `backend/app/modules/main/services/azure_sync.py:34`).
- The code names no way to re-link a user whose Microsoft id changed (the refusal tells the person to ask the portal admin). Whether this is done directly in the database is not stated in the code.
