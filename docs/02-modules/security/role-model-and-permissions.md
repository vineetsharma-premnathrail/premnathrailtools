---
doc_id: ERP-MOD-SEC-004
title: Security and Roles - Role model and permissions
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, role managers, auditors, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/main/routes/roles.py, backend/app/modules/main/routes/users.py, backend/app/modules/main/routes/assignee_rules.py, backend/app/modules/main/models/role.py, backend/app/modules/main/models/user.py, backend/app/modules/main/services/grc.py, backend/app/core/permissions.py, backend/app/core/permission_registry.py, backend/app/core/permission_words.py, backend/app/core/notification_events.py, backend/app/core/events/organization.py, backend/app/core/features/organization.py, backend/app/modules/main/routes/auth.py, frontend/src/app/dashboard/organization/roles/page.tsx, frontend/src/app/dashboard/organization/roles/[id]/page.tsx, frontend/src/components/organization/PermissionMatrixEditor.tsx, frontend/src/components/organization/RoleMemberAccess.tsx, frontend/src/components/organization/RoleNotificationsEditor.tsx, frontend/src/lib/permissions.ts, frontend/src/hooks/useAuth.ts, frontend/src/store/authStore.ts
---

# Security and Roles - Role model and permissions

This document describes how the portal decides what a person may do: the role, the permission id, the wildcard forms, deny-by-default resolution, the special position of the admin, the rules for creating, changing, copying and deleting a role, the Notifications tab of a role, and the Role & Permissions screens. It follows one permission check from the HTTP request to the 403 message.

The third level of the model (the feature under a tab) is in [feature-level-permissions.md](feature-level-permissions.md). The "which records" half of authorization (data scope), the visibility rules and the signed record links are in [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md). Sign-in and sessions are in [authentication-and-sessions.md](authentication-and-sessions.md). The user screens and provisioning are in [users-and-provisioning.md](users-and-provisioning.md). The approval engine is in [approval-engine-and-workflows.md](approval-engine-and-workflows.md). Segregation-of-duties checks on role assignment and access validity windows are in [segregation-of-duties-and-access-reviews.md](segregation-of-duties-and-access-reviews.md). The audit log is in [audit-trail.md](audit-trail.md).

Generated references: the full list of modules, tabs, actions and features is the generated [permission catalogue](../../03-reference/permissions.md) and is not copied here. See also [Organization API](../../03-reference/api/organization.md), [Platform main API](../../03-reference/api/platform-main.md), [main tables](../../03-reference/database/main.md), [notification events](../../03-reference/notification-events.md) and [approval types](../../03-reference/approval-types.md).

## 1. Place in the business flow

Every request that reaches a protected route passes two questions in order: may this person do this action on this tab or feature (the role model, this document), and may this person touch this record (data scope, [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md)). The registry file states the rule: a permission id is `module:tab:action`, roles hold these ids and two wildcard forms, a user's effective set is the union of the grants of the roles and of the user's own extra grants, and a user may view a tab or do an action only when it is in that set, admins excepted (`backend/app/core/permission_registry.py:1`, `backend/app/core/permission_registry.py:13`).

Roles are named bundles of grants, set up once per job instead of once per person. The role holds permissions, a data scope per module, notification subscriptions, assign-to rules, visibility rules and two flags (`backend/app/modules/main/models/role.py:18`, `backend/app/modules/main/models/role.py:34`, `backend/app/modules/main/models/role.py:51`). The data model is in [main tables](../../03-reference/database/main.md).

## 2. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| Role & Permissions list | `/dashboard/organization/roles` | Table of roles with columns Role, Description, Type, Users; search box "Search roles…"; "+ New Role" when the person holds Create; a row opens the role | `frontend/src/app/dashboard/organization/roles/page.tsx:30`, `frontend/src/app/dashboard/organization/roles/page.tsx:68`, `frontend/src/app/dashboard/organization/roles/page.tsx:85` |
| New Role | `/dashboard/organization/roles/new` | The role page in create mode; needs Create | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:36`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:38` |
| Role detail | `/dashboard/organization/roles/<signed reference>` | Role details and the tabs Permissions, Data access, Notifications, Users, Approves in | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:32`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:353` |

The list page opens only for a person who may view the Roles tab (`useRequireOrgTab('roles')`); a person without it is sent to the first Organization tab they can see, or to the dashboard (`frontend/src/app/dashboard/organization/_lib/useRequireOrgTab.ts:41`, `frontend/src/app/dashboard/organization/_lib/useRequireOrgTab.ts:46`). The role link carries a signed reference, never the raw id, and an edited link shows "Invalid link" with the button "← Back to roles" (`frontend/src/app/dashboard/organization/roles/page.tsx:98`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:139`, `frontend/src/components/erp/InvalidRecordLink.tsx:12`).

### 2.1 List page

- The Type column shows "Everyone" (green) for a role that applies to everyone and "Inactive" for an inactive one; the Users column shows "All" for an everyone role, otherwise the holder count. Inactive rows are dimmed (`frontend/src/app/dashboard/organization/roles/page.tsx:99`, `frontend/src/app/dashboard/organization/roles/page.tsx:105`, `frontend/src/app/dashboard/organization/roles/page.tsx:109`).
- The search matches the role name and the description (`frontend/src/app/dashboard/organization/roles/page.tsx:47`).
- Empty states: "No roles yet — click “+ New Role”." and "No role matches." (`frontend/src/app/dashboard/organization/roles/page.tsx:94`).
- The server returns the roles ordered by `is_system`, then name (`backend/app/modules/main/routes/roles.py:299`).
- The page text states that users can delete only records they created themselves and admins can delete anything (`frontend/src/app/dashboard/organization/roles/page.tsx:62`). The rule is `ensure_can_delete` (section 4.8).

### 2.2 Role detail page

Role details: Role name (required), Description (optional), the checkbox "Active" with the note "(an inactive role gives nobody anything)", and the checkbox "Applies to everyone" with the note "(every user gets it without being assigned — e.g. Employee self-service)" (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:330`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:340`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:344`).

Tabs and who sees them. The tab list is filtered by `seeRoleTab` (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:257`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:353`).

| Tab | Content | Shown when | Source |
|---|---|---|---|
| Permissions | The Permission matrix (section 7) | Always | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:391` |
| Data access | Per module: "Which records they see" and "Which records may they change?" | Feature `organization:roles.data_access` View | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:257`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:412` |
| Notifications | The role's notification subscriptions (section 9) | Feature `organization:roles.notifications` View | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:258`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:481` |
| Users | Who holds the role; add by name or email, Remove | Feature `organization:roles.members` View | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:259`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:509` |
| Approves in | Read-only list of the approval stages that name this role | Saved role only (not on New Role) | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:260`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:497` |

The tab button labels show "Users (n)" with the holder count or "Users (everyone)", and "Approves in (n)". A dot marks unsaved changes (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:356`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:357`).

Buttons in the footer: Copy (when the person holds Create and the role is saved), Delete (when the role is not a built-in preset and `canDelete('organization', 'roles')`), "Save Users" on the Users tab, and "Save Role" or "Create Role" on the other tabs when the person may save (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:279`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:282`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:286`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:291`). A person who can view but not save sees the notice "You can view this role; changing it needs Organization › Role & Permissions › Edit." (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:322`). A built-in preset shows "Built-in preset — you can assign it to users but not change it." (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:317`).

Two separate saves. "Save Role" saves the name, flags, permissions, data access, notifications, assign-to rules and visibility rules. "Save Users" saves only who holds the role. The page warns when one side has unsaved changes and keeps the unsaved picks of the other side (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:82`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:366`). On creation the people picked on the Users tab are saved right after the role is created; if that second call fails, the page shows "The role “<name>” was created, but its users couldn't be added: …" and opens the role afterwards (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:177`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:183`).

Confirmation dialogs on the page:

| Dialog | Text of the title | When | Source |
|---|---|---|---|
| Delete role | "Delete role" | Delete clicked; the message says it cannot be undone and that a role held by users cannot be deleted | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:302` |
| Deactivate a role that approves | "Deactivate a role that approves?" with button "Deactivate anyway" | Saving an active role as inactive while it is named in approval stages (other than escalation) | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:168`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:305` |
| Remove every holder | "Remove every holder?" with button "Save anyway" | Saving the Users tab with nobody left while the role is the named approver of a stage | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:205`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:308` |
| Copy role | "Copy role" (asks for the new name) | Copy clicked | `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:300` |

The Users tab saves with the notice "Users updated — the people added or removed are told by a bell notification." (plus a warning when other tabs have unsaved changes) (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:210`). The Copy dialog confirm button is "Create copy" (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:301`). A draft banner (`DraftBanner`) appears on the page so an unsaved New Role form can be restored (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:313`). The "Settings for" holder list comes from `role.users`, which is empty without `organization:roles.members` View (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:263`, `backend/app/modules/main/routes/roles.py:312`). The footer Delete button uses `canDelete('organization', 'roles')` without an owner id, so a non-admin holding Delete sees it on roles created by others and the server then refuses (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:282`, `frontend/src/lib/permissions.ts:44`, `backend/app/core/permissions.py:147`).

After "Save Role" the page shows "Role saved. Its holders are told by a bell notification, and their open pages pick up the new access within a minute (or on reload)." and appends the list of old permissions that were removed because their screens no longer exist (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:193`). The one-minute figure is the refresh throttle of the signed-in user's own `/auth/me` reload, which also runs when the browser tab regains focus (`frontend/src/store/authStore.ts:63`, `frontend/src/store/authStore.ts:97`, `frontend/src/hooks/useAuth.ts:36`). See section 12.

### 2.3 "Settings for" a single holder

On every tab except Users, a saved role that has holders shows the selector "Settings for" with "This role — all N holder(s)" and one entry per holder. Picking a holder replaces the role's own editor with that user's real access and lets the signed-in person change that user only: the user's extra permissions on the Permissions tab, personal data-scope overrides on Data access, personal notification overrides on Notifications, and a read-only "Approves in" (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:374`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:387`, `frontend/src/components/organization/RoleMemberAccess.tsx:19`).

The picked-user view shows the grants that come from roles as faded and locked, and lets only the "Extra" grants be changed. A person who is not an admin cannot change their own access there (`frontend/src/components/organization/RoleMemberAccess.tsx:46`, `frontend/src/components/organization/RoleMemberAccess.tsx:48`, `frontend/src/components/organization/RoleMemberAccess.tsx:69`, `frontend/src/components/organization/RoleMemberAccess.tsx:106`). The backing routes are in section 6.2.

## 3. Concepts

### 3.1 Permission ids

| Form | Meaning | Source |
|---|---|---|
| `module:tab:action` | One action on one tab, for example `store:issues:approve` | `backend/app/core/permission_registry.py:5`, `backend/app/core/permission_registry.py:443` |
| `module:tab.feature:action` | One action on a feature of a tab | `backend/app/core/permission_registry.py:447` |
| `module:*:*` | Every action on every tab of the module | `backend/app/core/permission_registry.py:7` |
| `module:*:<action>` | That action on every tab that has it | `backend/app/core/permission_registry.py:8` |
| `module:tab.*:none` | Marker that a role was customised for the tab and holds none of its features | `backend/app/core/permission_registry.py:494` |

A wildcard keeps covering tabs added later (`backend/app/core/permission_registry.py:8`). A grant is valid when it is a concrete id the registry declares or one of the wildcard forms (`backend/app/core/permission_registry.py:479`). The module wildcard never grants the Procurement tab Purchase Desk (`EXPLICIT_ONLY_TABS`) and never grants a feature action whose `inherit` entry is `None` (`backend/app/core/permission_registry.py:416`, `backend/app/core/permission_registry.py:423`, `backend/app/core/permission_registry.py:693`, `backend/app/core/permission_registry.py:701`).

### 3.2 Actions

The action list, in code order: view, create, edit, delete, submit, approve, reject, cancel, export, print, import. The labels are the same words with a capital letter (`backend/app/core/permission_registry.py:23`, `backend/app/core/permission_registry.py:25`).

Each tab lists only the actions that exist on it, so the matrix never offers a box that does nothing. The bundles used to declare tabs are V (view), VE (view, edit), REPORT (view, export, print), SETTINGS (view, edit), CRUD (view, create, edit, delete), DOC (CRUD plus export, print) and WORKFLOW (CRUD plus approve, reject, export, print) (`backend/app/core/permission_registry.py:17`, `backend/app/core/permission_registry.py:31`, `backend/app/core/permission_registry.py:37`). A tab is declared as (key, label, actions[, group]) and `_module` builds the per-module `subtabs`, `actions` and `groups` maps (`backend/app/core/permission_registry.py:45`).

### 3.3 Modules and the Organization module

`MODULES` is the single source for the matrix, the route checks and the frontend `can()` (`backend/app/core/permission_registry.py:1`, `backend/app/core/permission_registry.py:61`). The list of modules, tabs and actions is the generated [permission catalogue](../../03-reference/permissions.md). The Organization module is the administration area; it is not a portal app (`NON_APP_MODULES`) and its tabs are the ones that govern roles, users and security (`backend/app/core/permission_registry.py:62`, `backend/app/core/permission_registry.py:416`).

| Organization tab | Id | Actions | Source |
|---|---|---|---|
| Info | `info` | view, edit | `backend/app/core/permission_registry.py:64` |
| Branches | `branches` | view, create, edit, delete | `backend/app/core/permission_registry.py:65` |
| Department | `department` | view, create, edit, delete | `backend/app/core/permission_registry.py:66` |
| Users | `users` | view, create, edit | `backend/app/core/permission_registry.py:67` |
| Role & Permissions | `roles` | view, create, edit, delete | `backend/app/core/permission_registry.py:68` |
| Approval Workflows | `workflows` | view, edit | `backend/app/core/permission_registry.py:69` |
| Delegations | `delegations` | view, create, edit, delete | `backend/app/core/permission_registry.py:70` |
| Security & Sessions | `security` | view, edit | `backend/app/core/permission_registry.py:71` |
| Audit Logs | `audit_logs` | view | `backend/app/core/permission_registry.py:72` |
| Access Reviews | `access_reviews` | view, edit | `backend/app/core/permission_registry.py:74` |
| Access Risk (SoD) | `grc` | view, edit | `backend/app/core/permission_registry.py:75` |
| System Monitor | `monitor` | view, edit | `backend/app/core/permission_registry.py:76` |
| Cockpit | `cockpit` | view | `backend/app/core/permission_registry.py:77` |

The tabs in the navigation order of the frontend guard are the same Organization tab keys (`frontend/src/app/dashboard/organization/_lib/useRequireOrgTab.ts:10`).

### 3.4 A module is "assigned" when one tab can be viewed

`User.get_apps()` returns every module for a portal admin. For anyone else it returns each module whose `:view` grant (tab or feature) the user holds, limited to `AVAILABLE_APPS`, and adds the internal app `purchase` when the user holds `p2p:purchase_desk:view` (`backend/app/modules/main/models/user.py:184`, `backend/app/modules/main/models/user.py:188`, `backend/app/modules/main/models/user.py:193`, `backend/app/modules/main/models/user.py:197`). `can_access_module` applies the same rule to the effective grants (`backend/app/core/permission_registry.py:788`).

### 3.5 Retired and renamed grants

Roles that still hold an id of a retired module or renamed tab keep saving, because every id first goes through `legacy_grant_aliases` (`backend/app/modules/main/routes/roles.py:105`, `backend/app/core/permission_registry.py:637`).

| Old grant | Result | Source |
|---|---|---|
| `purchase:*` (retired Purchase Team) | `p2p:purchase_desk:view` | `backend/app/core/permission_registry.py:643`, `backend/app/core/permission_registry.py:421` |
| `products:*` and `sales:*` | CRM Products ids through `_crm_products_alias`; other Sales grants grant nothing | `backend/app/core/permission_registry.py:645`, `backend/app/core/permission_registry.py:502` |
| `projects:order_projects…` | nothing | `backend/app/core/permission_registry.py:647` |
| `erp:projects…`, `projects:service_projects…` | `projects:all_projects…` | `backend/app/core/permission_registry.py:652` |
| The "Ongoing Projects" rows of the departments listed in `ONGOING_PROJECTS_ROWS` | `projects:my_tasks` and `projects:department_work` with the same action | `backend/app/core/permission_registry.py:623`, `backend/app/core/permission_registry.py:658`, `backend/app/core/permission_registry.py:664` |
| Ids in `RETIRED_GRANT_PREFIXES` | nothing (dropped) | `backend/app/core/permission_registry.py:522`, `backend/app/core/permission_registry.py:629`, `backend/app/core/permission_registry.py:666` |

An id that maps to nothing is dropped, not refused; the role editor lists what was dropped in its saved notice (`backend/app/modules/main/routes/roles.py:109`, `backend/app/modules/main/routes/roles.py:443`, `backend/app/modules/main/routes/roles.py:444`). `LEGACY_GRANT_RENAMES` maps old Procurement tab names to the current ones, used by the one-time migration helper `legacy_access` (`backend/app/core/permission_registry.py:821`, `backend/app/core/permission_registry.py:845`).

`AUTHORITY_GRANTS` lists the grants that, before roles existed, needed an explicit grant (every `settings:edit`; the Quality approve grants and the Quality edit grants `quality:ncr:edit`, `quality:capa:edit` and `quality:inspection_calls:edit`; and `projects:all_projects:create`). The migration left them out of the "Standard access (migrated)" roles so nobody silently became an approver or settings editor (`backend/app/core/permission_registry.py:429`, `backend/app/core/permission_registry.py:434`, `backend/app/core/permission_registry.py:839`). `MIGRATED_ROLE_SUFFIX` and `holds_deliberately` let callers ignore those blanket roles when asking who really is the reviewer, approver or manager; they are used by notification fan-outs, the approval engine (`backend/app/modules/organization/services/approval_engine.py:464`, `backend/app/modules/organization/services/approval_engine.py:1581`), Hydraulic (`backend/app/modules/hydraulic/service.py:130`) and Projects (`backend/app/modules/projects/access.py:139`) (`backend/app/core/permission_registry.py:900`, `backend/app/core/permission_registry.py:903`).

### 3.6 Tabs that exist in code but are not live

`NOT_LIVE_TABS` lists Quality tabs (ncr, inspection_plans, in_process_inspection, final_inspection, first_article, inspection_calls, standards, capa, complaints, supplier_quality, documents). The role editor lists them under the group heading `NOT_LIVE_GROUP` ("Not live yet (kept for later — NCR approve = Quality head)") instead of removing them, because the editor rebuilds a module's grants from the catalogue on save and a removed tab would strip its grants silently (`backend/app/core/permission_registry.py:388`, `backend/app/core/permission_registry.py:393`, `backend/app/core/permission_registry.py:397`, `backend/app/core/permission_registry.py:400`).

## 4. How a permission check is evaluated, end to end

Example: a user calls `PATCH /api/v1/roles/{id}`. The route declares `_can_edit = require_tab_action("organization", "roles", "edit")` (`backend/app/modules/main/routes/roles.py:28`).

### 4.1 Steps

1. FastAPI resolves the dependency `get_current_user` (authentication, section 1 of [authentication-and-sessions.md](authentication-and-sessions.md)). `require_tab_action` returns a dependency that depends on it (`backend/app/core/permissions.py:73`, `backend/app/core/permissions.py:77`).
2. The dependency calls `ensure_tab_action(user, module_key, subtab_key, action)` (`backend/app/core/permissions.py:78`).
3. `ensure_tab_action` calls `can_perform(user, module, tab, action)` (`backend/app/core/permissions.py:87`).
4. `can_perform` builds the id `module:tab:action` with `permission_id` and calls `has_grant` (`backend/app/core/permission_registry.py:768`, `backend/app/core/permission_registry.py:771`).
5. `has_grant` returns True when the id is in the user's grant set. The grant set is `user.effective_permissions` (or, for an object without that property, `expand_grants(user.granular_permissions)`) (`backend/app/core/permission_registry.py:735`, `backend/app/core/permission_registry.py:757`).
6. If the id is not in the set, `has_grant` returns True only when the user is a portal admin and the action is not `approve` or `reject` (`backend/app/core/permission_registry.py:759`).
7. `effective_permissions` builds the set from `expand_grant_sources`: first the user's own extra grants (`granular_permissions`), minus the ones outside their validity window, then one grant list per role (`backend/app/modules/main/models/user.py:177`).
8. `role_grant_lists` returns one list per role. It includes a role only when `role.is_active` and the role id is not outside its validity window for this user; it then adds every active role with `is_default` ("applies to everyone") whether or not the user holds it (`backend/app/modules/main/models/user.py:145`, `backend/app/modules/main/models/user.py:150`, `backend/app/modules/main/models/user.py:152`, `backend/app/modules/main/models/user.py:156`).
9. The validity window comes from `inactive_access(user)`, which reads the `AccessValidity` rows of the user and treats a row as inactive when `valid_from` is in the future or `valid_to` is in the past (`backend/app/modules/main/services/grc.py:57`, `backend/app/modules/main/services/grc.py:72`). It is cached on the user instance for the day (`backend/app/modules/main/services/grc.py:64`). The windows are defined in [segregation-of-duties-and-access-reviews.md](segregation-of-duties-and-access-reviews.md).
10. `expand_grants` turns each list into concrete ids (section 4.2). Each list is expanded on its own and the results are united, so one role's customisation of a tab never switches off another role's inheritance (`backend/app/core/permission_registry.py:671`, `backend/app/core/permission_registry.py:726`).
11. The result is cached on the user instance under a key made of the extra grants, the inactive role and grant sets, and each held role's id, `is_active` and permissions (`backend/app/modules/main/models/user.py:170`, `backend/app/modules/main/models/user.py:174`). `invalidate_permissions()` drops the cache (`backend/app/modules/main/models/user.py:181`).
12. If `can_perform` is False, `ensure_tab_action` raises `PermissionDenied`, an HTTP 403 that also carries the permission id in `permission_key` for the refused-request trace. The message is `You don't have '<Action>' permission on <Module> › <Tab>. Ask an admin to add it to one of your roles (Organization › Role & Permissions — the Permission Matrix).` (`backend/app/core/permissions.py:8`, `backend/app/core/permissions.py:17`, `backend/app/core/permissions.py:88`). The words come from `action_word` and `module_word` ([section 4.6](#46-messages-in-plain-words)).

```mermaid
flowchart TD
    A[Route dependency<br/>require_tab_action] --> B[get_current_user]
    B --> C[can_perform -> has_grant]
    C --> D{id in effective_permissions?}
    D -- yes --> OK[Allowed]
    D -- no --> E{portal admin<br/>and action not approve/reject?}
    E -- yes --> OK
    E -- no --> F[403 PermissionDenied<br/>with permission_key]
    D -.built from.-> G[extra grants + each active role in window<br/>+ every active applies-to-everyone role]
    G -.-> H[expand_grants per list, then union]
```

### 4.2 `expand_grants` in detail

For one grant list (`backend/app/core/permission_registry.py:671`):

1. Each grant is first mapped through `legacy_grant_aliases`; ids that map to nothing are skipped; ids that do not have three parts or name an unknown module are skipped (`backend/app/core/permission_registry.py:683`, `backend/app/core/permission_registry.py:684`, `backend/app/core/permission_registry.py:690`).
2. Wildcard `module:*:<a>`: adds every tab action equal to `a` (all actions when `a` is `*`) for every tab except explicit-only tabs, and adds feature actions the same way except actions whose `inherit` entry is `None` (`backend/app/core/permission_registry.py:691`, `backend/app/core/permission_registry.py:701`).
3. A feature id `module:tab.feature:action`: marks the tab as customised for this list, and, if the feature declares that action, adds the id, the feature's `view` and the tab's `view` (`backend/app/core/permission_registry.py:702`, `backend/app/core/permission_registry.py:708`).
4. A tab id `module:tab:action`: adds the id and the tab's `view` ("any action on a tab implies viewing it; no edit without view") (`backend/app/core/permission_registry.py:710`, `backend/app/core/permission_registry.py:712`).
5. Inheritance: for every tab that is not customised in this list and whose `view` is in the result, each feature action whose `inherit` names a tab action the list holds is added, together with the feature's `view` (`backend/app/core/permission_registry.py:713`, `backend/app/core/permission_registry.py:721`). Details in [feature-level-permissions.md](feature-level-permissions.md).

### 4.3 Variants of the route gate

| Dependency or helper | What it checks | 403 message | Source |
|---|---|---|---|
| `require_app_access(app)` | The app is in `user.get_apps()` | `You can't open the <Module> module — none of your roles lets you view any of its tabs. <GRANT_HINT>`; permission key `<app>:*:view` | `backend/app/core/permissions.py:28`, `backend/app/core/permissions.py:36` |
| `require_any_app_access(*apps)` | At least one of the apps is in `get_apps()` | `You need access to <A> or <B> for this. <GRANT_HINT>` (a plain HTTPException, no permission key) | `backend/app/core/permissions.py:43`, `backend/app/core/permissions.py:52` |
| `require_tab_access(module, tab)` | `can_view_tab` | `You don't have 'View' permission on <Module> › <Tab>. <GRANT_HINT>` | `backend/app/core/permissions.py:59`, `backend/app/core/permissions.py:65` |
| `require_tab_action` / `ensure_tab_action` | `can_perform` | `You don't have '<Action>' permission on <Module> › <Tab>. <GRANT_HINT>` | `backend/app/core/permissions.py:73`, `backend/app/core/permissions.py:84` |
| `require_feature_action` / `ensure_feature_action` | `can_feature`, see [feature-level-permissions.md](feature-level-permissions.md) | `You don't have '<Action>' permission on <Module> › <Tab> › <Feature>. <GRANT_HINT>` | `backend/app/core/permissions.py:99`, `backend/app/core/permissions.py:111` |
| `ensure_can_delete(user, record, module, tab, what)` | Delete on the tab and, for a non-admin, that the record was created by the caller | `You can only delete a <what> you created yourself — this one was created by someone else. Ask its creator or an admin to delete it.` (status 403) | `backend/app/core/permissions.py:139`, `backend/app/core/permissions.py:148` |
| `has_erp_permission(user, "project_edit")` | Legacy ids mapped to `projects:all_projects:<action>` and `erp:service_requests:<action>`; any other prefix is true only for an admin | not raised by the helper | `backend/app/core/permissions.py:158`, `backend/app/core/permissions.py:161` |

`GRANT_HINT` is `Ask an admin to add it to one of your roles (Organization › Role & Permissions — the Permission Matrix).` (`backend/app/core/permissions.py:17`). In the delete message the article is "an" when the noun starts with a vowel (`backend/app/core/permissions.py:150`).

`record_owner_id` finds the creator by reading the first of these fields that holds an integer or an object with an integer `id`: `created_by_id`, `created_by`, `raised_by_id`, `requested_by_id`, `requester_id`, `submitted_by_id`, `owner_id`, `uploaded_by_id`, `user_id`. A record with none of them is deletable by anyone who holds Delete (`backend/app/core/permissions.py:121`, `backend/app/core/permissions.py:127`, `backend/app/core/permissions.py:141`).

### 4.4 View checks and the sidebar

`can_view_tab` is `has_grant` on the `view` id (`backend/app/core/permission_registry.py:762`). `restricted_subtabs(user)` returns, for every module, the tabs the user may view; admins get an empty map and the frontend treats a missing module as unrestricted only for them (`backend/app/core/permission_registry.py:796`). `/auth/me` returns `tab_access`, the full sorted `permissions` list (also for admins), the role names, the merged visibility and the data scopes ([section 12](#12-the-frontend-mirror)).

### 4.5 Notification fan-out uses the same test

An event is delivered to a role member only when `is_admin_user(u) or has_grant(u, spec["access"])` is true, so a user without the event's permission never receives it (`backend/app/core/notification_events.py:259`).

### 4.6 Messages in plain words

`core/permission_words.py` turns ids into words for anything a user reads. `words("p2p:purchase_requisitions:approve")` gives "Procurement › Purchase Requisitions — Approve"; a wildcard tab gives "any tab"; the action `*` gives "any action"; a feature id adds the feature label as a third part (`backend/app/core/permission_words.py:1`, `backend/app/core/permission_words.py:25`, `backend/app/core/permission_words.py:41`, `backend/app/core/permission_words.py:57`). `module_word` falls back to `Sales › Products` for the app key `products`, `Procurement › Purchase Desk` for `purchase`, and otherwise to a humanised key (`backend/app/core/permission_words.py:33`, `backend/app/core/permission_words.py:36`). `place()` returns the part before the action (`backend/app/core/permission_words.py:68`). The frontend has a mirror in `frontend/src/lib/permissionWords.ts`, used by the Notifications editor to name the permission an event needs (`frontend/src/components/organization/RoleNotificationsEditor.tsx:99`).

## 5. The admin

| Rule | Behaviour | Source |
|---|---|---|
| Who is an admin | `user.role == "admin"`. Being Global Administrator of the Microsoft tenant (`is_azure_admin`) grants nothing | `backend/app/core/permission_registry.py:740`, `backend/app/core/permission_registry.py:743` |
| Grants | An admin holds every grant except the decision actions `approve` and `reject` | `backend/app/core/permission_registry.py:749`, `backend/app/core/permission_registry.py:759` |
| Decisions | Approving or rejecting someone's document needs a real grant (role or extra), like everyone else | `backend/app/core/permission_registry.py:746` |
| Modules | `get_apps()` returns every module | `backend/app/modules/main/models/user.py:188` |
| Tab map | `restricted_subtabs` returns `{}` | `backend/app/core/permission_registry.py:801` |
| Frontend | `can()` returns true for an admin unless the action is `approve` or `reject` | `frontend/src/lib/permissions.ts:23` |
| Role assignment | Only an admin may change an admin's roles, extra grants, personal data scope or role membership | `backend/app/modules/main/routes/users.py:96`, `backend/app/modules/main/routes/roles.py:521` |
| Role grants | An admin may grant any valid permission; a non-admin may not grant what they do not hold | `backend/app/modules/main/routes/roles.py:133` |
| Delete | An admin may delete a role created by another person | `backend/app/core/permissions.py:144` |
| Visibility, assign-to, data scope | An admin is never restricted (`{}` visibility, `None` assignee list, organization-wide scope) | `backend/app/core/visibility.py:289`, `backend/app/core/assignee_rules.py:106`, `backend/app/core/data_scope.py:133` |

The admin is not an approver by being admin; the approval engine rules are in [approval-engine-and-workflows.md](approval-engine-and-workflows.md).

## 6. Routes

All routes are under `/api/v1` (`backend/app/main.py:627`, `backend/app/main.py:628`, `backend/app/main.py:626`). The generated list is [Platform main API](../../03-reference/api/platform-main.md).

### 6.1 Roles (`/roles`)

The role router declares the gates View, Create and Edit on `organization:roles` (`backend/app/modules/main/routes/roles.py:26`, `backend/app/modules/main/routes/roles.py:27`, `backend/app/modules/main/routes/roles.py:28`).

| Method and path | Gate | Purpose | Source |
|---|---|---|---|
| GET `/roles/catalog` | `organization:roles:view` | Everything the editor renders: modules (through `editor_modules()`), actions, action labels, scope levels and labels, `default_scope`, assign-to catalogue, visibility catalogue | `backend/app/modules/main/routes/roles.py:268` |
| GET `/roles/notification-events` | View | The notifiable events per module and the channels | `backend/app/modules/main/routes/roles.py:288` |
| GET `/roles` | View | All roles, ordered `is_system`, then name, each with `user_count` | `backend/app/modules/main/routes/roles.py:296` |
| GET `/roles/{role_id}` | View | One role; the `users` list is empty unless the caller holds feature `organization:roles.members` View | `backend/app/modules/main/routes/roles.py:303`, `backend/app/modules/main/routes/roles.py:312` |
| POST `/roles` | `organization:roles:create` | Create a role | `backend/app/modules/main/routes/roles.py:318` |
| PATCH `/roles/{role_id}` | `organization:roles:edit` | Replace the role's fields | `backend/app/modules/main/routes/roles.py:355` |
| POST `/roles/{role_id}/copy` | Create | Copy a role under a new name | `backend/app/modules/main/routes/roles.py:448` |
| DELETE `/roles/{role_id}` | The dependency is View; Delete is enforced inside by `ensure_can_delete` | Delete a role that has no holders | `backend/app/modules/main/routes/roles.py:473`, `backend/app/modules/main/routes/roles.py:474`, `backend/app/modules/main/routes/roles.py:477` |
| PUT `/roles/{role_id}/users` | Feature `organization:roles.members` Edit | Replace who holds the role | `backend/app/modules/main/routes/roles.py:495` |

`GET /roles/{role_id}` also returns the `permissions` sorted, `data_scopes`, `notification_events`, `assignee_rules`, `visibility_rules`, `is_system`, `is_default`, `is_active`, `user_count`, `created_at` and `updated_at` (`backend/app/modules/main/routes/roles.py:81`). Note that the role list and the single role return every role's content to any holder of View on the Roles tab, including the visibility and assign-to rules.

The request body of create and update is `RolePayload`: `name` (2 to 120 characters), `description`, `permissions` (list of ids), `data_scopes` (module key to level), `is_default`, `is_active`, and three optional objects `notification_events`, `assignee_rules`, `visibility_rules` where `None` means "leave unchanged" (`backend/app/modules/main/routes/roles.py:31`). `RoleMembersPayload` carries `user_ids` and an optional `sod_mitigation_reason`; `RoleCopyPayload` carries `name` (2 to 120) (`backend/app/modules/main/routes/roles.py:71`, `backend/app/modules/main/routes/roles.py:77`).

### 6.2 Routes of other writers that change access

These are documented in [users-and-provisioning.md](users-and-provisioning.md); only the access-related facts are given here.

| Method and path | Gate | Purpose | Source |
|---|---|---|---|
| GET `/users/permissions/registry` | `organization:roles:view` | The module, tab and action catalogue (`editor_modules()`) | `backend/app/modules/main/routes/users.py:178` |
| PATCH `/users/{user_id}/permissions` | Feature `organization:roles.extra_permissions` Edit | Replace the user's extra grants. Checked with `_ensure_may_manage(own_access=True)`, `validate_grants`, and the SoD check `check_assignment` | `backend/app/modules/main/routes/users.py:223`, `backend/app/modules/main/routes/users.py:228`, `backend/app/modules/main/routes/users.py:236`, `backend/app/modules/main/routes/users.py:238`, `backend/app/modules/main/routes/users.py:242` |
| PUT `/users/{user_id}/roles` | Feature `organization:roles.members` Edit | Replace the roles a user holds; a non-admin may hand out only a role whose every grant they hold and whose data scope is not wider than theirs | `backend/app/modules/main/routes/users.py:263`, `backend/app/modules/main/routes/users.py:269`, `backend/app/modules/main/routes/users.py:281` |
| GET and PUT `/users/{user_id}/data-scopes` | Feature `organization:roles.data_access` View and Edit | Personal data-scope overrides | `backend/app/modules/main/routes/users.py:346`, `backend/app/modules/main/routes/users.py:359` |
| GET and PUT `/users/{user_id}/data-plants` | Same feature | Plants of the "Multiple plants" scope | `backend/app/modules/main/routes/users.py:424`, `backend/app/modules/main/routes/users.py:437` |
| GET and PUT `/users/{user_id}/notification-overrides` | Feature `organization:roles.notifications` View and Edit | Personal notification channels | `backend/app/modules/main/routes/users.py:490`, `backend/app/modules/main/routes/users.py:503` |
| GET `/users/{user_id}/effective-permissions` | `organization:roles:view` | Every grant the user holds today and where it comes from | `backend/app/modules/main/routes/users.py:543` |
| GET `/assignee-rules/allowed?key=` | Signed-in user | What the caller may pick in one "Assign to" field | `backend/app/modules/main/routes/assignee_rules.py:15` |
| GET `/auth/me` | Signed-in user | Returns `tab_access`, `permissions`, `roles`, `visibility`, `data_scopes` | `backend/app/modules/main/routes/auth.py:861`, `backend/app/modules/main/routes/auth.py:904`, `backend/app/modules/main/routes/auth.py:910` |

## 7. The Permission matrix editor

The matrix is `PermissionMatrixEditor`: one card per module, one row per tab (grouped sub-tabs under their group heading), one column per action, with a dash where the action does not exist on that tab (`frontend/src/components/organization/PermissionMatrixEditor.tsx:13`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:361`). The value is a list of raw grants, not the expanded set (`frontend/src/components/organization/PermissionMatrixEditor.tsx:18`).

| Behaviour | Detail | Source |
|---|---|---|
| Search | "Search module or tab…" filters modules by module label, tab label or feature label | `frontend/src/components/organization/PermissionMatrixEditor.tsx:259`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:272` |
| Expand all, Collapse all | Opens or closes every module card | `frontend/src/components/organization/PermissionMatrixEditor.tsx:275` |
| Module badge | "No access", "Full", or "n / total" ticked ids of the module (tab and feature ids) | `frontend/src/components/organization/PermissionMatrixEditor.tsx:281`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:298` |
| Presets | "No access", "View only", "Full access", "Contributor". They write wildcards: Full access = `module:*:*`; View only = `module:*:view`; Contributor = view, create and edit wildcards; No access = nothing | `frontend/src/components/organization/PermissionMatrixEditor.tsx:33`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:98` |
| Preset hints | "Remove every permission in this module"; "See every tab; cannot create, change, delete or approve"; "View, create and edit on every tab — no delete, approve or settings"; "Every tab and every action, including approvals and settings" | `frontend/src/components/organization/PermissionMatrixEditor.tsx:34` |
| Ticking a box | Turns the module's wildcards into concrete ids first (`concretize`) so one box can be changed | `frontend/src/components/organization/PermissionMatrixEditor.tsx:163`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:179` |
| View implies the rest | Ticking any action also ticks View of that tab; unticking View removes every action of the tab and its features | `frontend/src/components/organization/PermissionMatrixEditor.tsx:187`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:195` |
| Row click | Clicking the tab name ticks or unticks every action of the tab | `frontend/src/components/organization/PermissionMatrixEditor.tsx:234`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:339` |
| Inherited grants | For a picked holder, grants that come from roles are shown ticked and locked with "From: <role names>" | `frontend/src/components/organization/PermissionMatrixEditor.tsx:23`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:366` |
| Client mirror | `expandGrants` in the editor mirrors the backend function, including wildcard skips and inheritance | `frontend/src/components/organization/PermissionMatrixEditor.tsx:47` |

The editor's `EXPLICIT_ONLY_TABS` constant duplicates the backend value `p2p:purchase_desk` by hand (`frontend/src/components/organization/PermissionMatrixEditor.tsx:41`, `backend/app/core/permission_registry.py:423`). Feature rows, the "customised" state and the Visibility and Assign-to chips are described in [feature-level-permissions.md](feature-level-permissions.md).

The Permissions tab shows a hint "Pick a preset per module, then fine-tune tabs and actions. A dash (—) means that action doesn’t exist on that tab. Ticking any action also ticks View; unticking View clears the row." (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:394`). When the role opens a module whose data access is not set, the tab shows an amber summary naming the default scope for those modules (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:398`).

## 8. Who can do what

| Action | Permission needed | Extra conditions | Source |
|---|---|---|---|
| See the role list and roles | `organization:roles:view` | The holder list needs `organization:roles.members` View | `backend/app/modules/main/routes/roles.py:26`, `backend/app/modules/main/routes/roles.py:312` |
| Create a role | `organization:roles:create` | Cannot grant permissions not held (non-admin); data-access and notification content need their feature Edit; section 9 | `backend/app/modules/main/routes/roles.py:318`, `backend/app/modules/main/routes/roles.py:321` |
| Edit a role | `organization:roles:edit` | Not a built-in preset; same escalation rules | `backend/app/modules/main/routes/roles.py:355`, `backend/app/modules/main/routes/roles.py:359` |
| Copy a role | `organization:roles:create` | Copy is subject to the same grant-hold rule | `backend/app/modules/main/routes/roles.py:448` |
| Delete a role | `organization:roles:delete` (checked in `ensure_can_delete`) | Not a built-in preset; creator or admin; no holders | `backend/app/modules/main/routes/roles.py:476`, `backend/app/modules/main/routes/roles.py:477` |
| Change who holds a role | Feature `organization:roles.members` Edit | A non-admin cannot add or remove themselves or an admin | `backend/app/modules/main/routes/roles.py:497`, `backend/app/modules/main/routes/roles.py:510` |
| Give a user extra permissions | Feature `organization:roles.extra_permissions` Edit | A non-admin cannot change their own; grants limited to what they hold | `backend/app/modules/main/routes/users.py:228`, `backend/app/modules/main/routes/users.py:236` |
| Set data access of a role | Feature `organization:roles.data_access` Edit | Not wider than the actor's own scope (non-admin) | `backend/app/modules/main/routes/roles.py:322`, `backend/app/modules/main/routes/roles.py:335` |
| Set notifications of a role | Feature `organization:roles.notifications` Edit | none | `backend/app/modules/main/routes/roles.py:324` |

Who "may edit roles" in effect: the features of the Roles tab are declared with `inherit` entries `view` to `view` and `edit` to `edit`, so a role that has never been customised for the Roles tab gets its features (Users, Extra permissions, Data access, Notifications) from the tab's View and Edit; once a role is customised for the tab, only its explicit feature ticks count (`backend/app/core/features/organization.py:53`, `backend/app/core/features/organization.py:55`, `backend/app/core/features/organization.py:59`, `backend/app/core/features/organization.py:62`, `backend/app/core/features/organization.py:65`). See [feature-level-permissions.md](feature-level-permissions.md) for the rule.

## 9. Rules and limits of a role

### 9.1 Validation on create and update

| Rule | Message or behaviour | Source |
|---|---|---|
| Name length | 2 to 120 characters (pydantic validation); the page checks first: `Give the role a name (at least 2 characters), e.g. "Store Keeper".` | `backend/app/modules/main/routes/roles.py:32`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:167` |
| Unique name, case-insensitive, trimmed | 409 `A role named '<name>' already exists — pick a different name.` | `backend/app/modules/main/routes/roles.py:228`, `backend/app/modules/main/routes/roles.py:234` |
| Built-in preset | 400 `'<name>' is a built-in preset and can't be changed. Use 'Copy' to make an editable role from it.` (update and delete) | `backend/app/modules/main/routes/roles.py:238`, `backend/app/modules/main/routes/roles.py:242` |
| Role not found | 404 `Role #<id> not found — it may have been deleted. Reload the list.` | `backend/app/modules/main/routes/roles.py:98`, `backend/app/modules/main/routes/roles.py:101` |
| Unknown permission id | 400 `Unknown permission(s): <up to five ids>. The tab or action may have been renamed — reload the page to get the current matrix.` | `backend/app/modules/main/routes/roles.py:126`, `backend/app/modules/main/routes/roles.py:130` |
| No privilege escalation (permissions) | 403 `You can't grant permissions you don't hold yourself (<n> of them, e.g. <up to three ids>). Ask an admin to make this change.` The comparison is `expand_grants(grants) - actor.effective_permissions`; admins skip it | `backend/app/modules/main/routes/roles.py:133`, `backend/app/modules/main/routes/roles.py:138` |
| Data-scope keys | 400 `Unknown module '<module>' in data access — reload the page.` where `<module>` is the part of the key before the colon; raised for a module that is not in the registry, for `organization`, and also for a suffix other than `:edit` | `backend/app/modules/main/routes/roles.py:172`, `backend/app/modules/main/routes/roles.py:173` |
| Data-scope level | 400 `Data access must be one of: <labels>.` | `backend/app/modules/main/routes/roles.py:174`, `backend/app/modules/main/routes/roles.py:175` |
| No privilege escalation (data access) | 403 `You can't give '<level>' data access for <module> — your own access there is '<own level>', and you can't grant wider access than you hold. Pick '<own level>' or narrower, or ask an admin to make this change.` Levels left as before are not re-checked | `backend/app/modules/main/routes/roles.py:180`, `backend/app/modules/main/routes/roles.py:196` |
| Visibility rules cannot loosen the actor | 403 `You can't change the visibility of a role you hold yourself or of a role that applies to everyone — ask an admin.` | `backend/app/modules/main/routes/roles.py:204`, `backend/app/modules/main/routes/roles.py:223` |
| Malformed rule sets | 422 with the message from `clean_rules` of visibility, assign-to rules or notification subscriptions | `backend/app/modules/main/routes/roles.py:47`, `backend/app/modules/main/routes/roles.py:55`, `backend/app/modules/main/routes/roles.py:63` |
| Feature Edit for data access | When the saved data scopes change, the actor needs feature `organization:roles.data_access` Edit; sending them back unchanged is fine | `backend/app/modules/main/routes/roles.py:367`, `backend/app/modules/main/routes/roles.py:368` |
| Feature Edit for notifications | The same for `organization:roles.notifications` when `notification_events` is sent and differs | `backend/app/modules/main/routes/roles.py:369`, `backend/app/modules/main/routes/roles.py:370` |

On create the same two feature checks apply to non-empty data scopes and to non-empty notification subscriptions (`backend/app/modules/main/routes/roles.py:321`, `backend/app/modules/main/routes/roles.py:323`). The data-access check on create is made when `validate_scopes` returns a non-empty map.

`validate_scope_escalation` ranks the levels in the order `own`, `assigned`, `department`, `plant`, `multi_plant`, `organization` (`backend/app/core/data_scope.py:36`, `backend/app/modules/main/routes/roles.py:188`). The actor's own level is `user_scope` or, for an Edit key, `user_edit_scope` (`backend/app/modules/main/routes/roles.py:193`).

### 9.2 Create

1. Check the data-access and notification feature Edit when those are set.
2. Clean the visibility rules and check they do not loosen a role the actor holds or an everyone role (`backend/app/modules/main/routes/roles.py:325`, `backend/app/modules/main/routes/roles.py:326`).
3. Build the role with a unique name, validated grants, the flags, `created_by_id = actor.id`, cleaned scopes, subscriptions and rules (`backend/app/modules/main/routes/roles.py:327`).
4. Check the scope escalation, add, flush, write an audit row `created` with the summary `<actor> created role '<name>' (<n> grant(s))` (`backend/app/modules/main/routes/roles.py:335`, `backend/app/modules/main/routes/roles.py:338`).
5. After commit, raise the security alerts: one when security alert types were given channels, and always `Role '<name>' created` (`backend/app/modules/main/routes/roles.py:343`, `backend/app/modules/main/routes/roles.py:348`).

### 9.3 Update

1. Load the role and refuse a built-in preset.
2. Remember the old values, then check the feature Edit for data access and notifications when they changed (`backend/app/modules/main/routes/roles.py:360`, `backend/app/modules/main/routes/roles.py:367`).
3. Set name (unique excluding itself), description, permissions (with the dropped list), scopes, flags. The scope escalation check runs with the old scopes, `validate_scope_escalation(role.data_scopes, actor, old["data_scopes"])` (`backend/app/modules/main/routes/roles.py:376`). Changes to `assignee_rules` (`backend/app/modules/main/routes/roles.py:382`) and `visibility_rules` (`backend/app/modules/main/routes/roles.py:386`) need only `organization:roles:edit`: there is no feature gate for them, and visibility has only the self-loosening guard of section 9.1. `notification_events`, `assignee_rules` and `visibility_rules` change only when sent (`backend/app/modules/main/routes/roles.py:371`, `backend/app/modules/main/routes/roles.py:379`).
4. Compute added and removed grants and the list of changed keys. The keys that count as an access change are `permissions`, `data_scopes`, `assignee_rules`, `visibility_rules`, `is_default`, `is_active` (`backend/app/modules/main/routes/roles.py:392`, `backend/app/modules/main/routes/roles.py:395`).
5. When access changed: raise the role event `organization.role_changed` to role members subscribed to it, and send the direct bell "Your access changed" to the affected people (`backend/app/modules/main/routes/roles.py:399`, `backend/app/modules/main/routes/roles.py:410`). The affected people are: nobody when the role is inactive before and after; every active user when the role is or was "applies to everyone"; otherwise the holders (`backend/app/modules/main/routes/roles.py:404`, `backend/app/modules/main/routes/roles.py:409`). The actor and inactive users are never told (`backend/app/modules/main/routes/roles.py:155`).
6. Write the audit row `updated` with the changed keys, old and new values (`backend/app/modules/main/routes/roles.py:411`).
7. After commit, raise a security alert `Role '<name>' changed` that lists the permission count change, whether data access was WIDENED (naming each module and the change), "now applies to everyone" / "no longer applies to everyone", "switched on" / "switched off", and rule changes (`backend/app/modules/main/routes/roles.py:417`, `backend/app/modules/main/routes/roles.py:433`). A separate alert is raised when the channels of security alert types changed (`backend/app/modules/main/routes/roles.py:436`).
8. Return the role with `dropped_permissions` (`backend/app/modules/main/routes/roles.py:442`).

The holders' open pages pick up the new access when `/auth/me` is read again (section 12). The cache of `effective_permissions` is keyed on role id, `is_active` and the permission list, so a changed role changes the key on the next load of the user (`backend/app/modules/main/models/user.py:170`).

### 9.4 Copy

A copy keeps description, permissions (re-validated against the actor with `validate_grants`), data scopes, notification events, assign-to rules and visibility rules. It does not carry `is_default` or `is_active`; the new role is created with the model defaults (`is_default` false, `is_active` true). It runs `validate_scope_escalation` on the copied scopes, writes an audit row `created` with the summary `<actor> created role '<name>' as a copy of '<source>'` and raises the security alert `Role '<name>' created` (`backend/app/modules/main/routes/roles.py:448`, `backend/app/modules/main/routes/roles.py:451`, `backend/app/modules/main/routes/roles.py:459`, `backend/app/modules/main/routes/roles.py:462`, `backend/app/modules/main/routes/roles.py:467`). A built-in preset can be copied (the source is not checked with `_ensure_editable`).

### 9.5 Delete

Order of checks: the role exists, it is not a built-in preset, `ensure_can_delete` (Delete on the Roles tab, and for a non-admin the role's `created_by_id` must be theirs, or empty), then the holder count (`backend/app/modules/main/routes/roles.py:475`, `backend/app/modules/main/routes/roles.py:476`, `backend/app/modules/main/routes/roles.py:477`, `backend/app/modules/main/routes/roles.py:478`). A role with holders is refused with 409 `'<name>' is still assigned to <n> user(s). Remove it from them first (Users tab of this role), or mark the role inactive instead.` (`backend/app/modules/main/routes/roles.py:480`, `backend/app/modules/main/routes/roles.py:482`). A successful delete writes the audit row `deleted`, deletes the role and raises the alert `Role '<name>' deleted` (`backend/app/modules/main/routes/roles.py:485`, `backend/app/modules/main/routes/roles.py:489`). The `user_roles` link rows are removed by `ON DELETE CASCADE` on both foreign keys (`backend/app/modules/main/models/role.py:13`).

An "applies to everyone" role normally has no rows in `user_roles`, so the holder-count check does not stop its deletion. Nothing in the code forbids such rows: `set_role_members` has no `is_default` check and `update_role` can switch `is_default` on for a role that already has holder rows (`backend/app/modules/main/routes/roles.py:371`, `backend/app/modules/main/routes/roles.py:496`); the delete is refused only while rows exist.

### 9.6 Role holders

`PUT /roles/{id}/users` replaces the holders (`backend/app/modules/main/routes/roles.py:495`).

| Rule | Behaviour | Source |
|---|---|---|
| Grant hold | A non-admin may change holders only of a role whose permissions they hold (`validate_grants` on the role's grants) | `backend/app/modules/main/routes/roles.py:500` |
| Unknown user | 404 `User(s) not found: <ids>` | `backend/app/modules/main/routes/roles.py:504`, `backend/app/modules/main/routes/roles.py:506` |
| Self change | 403 `You can't add yourself to or remove yourself from '<name>'. Ask an admin (or another user with Organization › Role & Permissions 'Edit') to change your roles.` | `backend/app/modules/main/routes/roles.py:515`, `backend/app/modules/main/routes/roles.py:518` |
| Admin holder | 403 `<name or email> is an admin — only another admin can change an admin's roles. Leave them out of this change.` | `backend/app/modules/main/routes/roles.py:521`, `backend/app/modules/main/routes/roles.py:524` |
| Wider data access | For added users, the role's data scopes may not be wider than the actor's | `backend/app/modules/main/routes/roles.py:527`, `backend/app/modules/main/routes/roles.py:528` |
| Segregation of duties | For every added user `check_assignment` is run with the permissions the user would hold after the change and the optional `sod_mitigation_reason` | `backend/app/modules/main/routes/roles.py:529`, `backend/app/modules/main/routes/roles.py:530` |
| Audit | A row on the role (`members_updated`) and one `user_permissions` row per added or removed user | `backend/app/modules/main/routes/roles.py:538`, `backend/app/modules/main/routes/roles.py:541` |
| Notifications | Event `organization.role_members_changed`, and a direct bell to the added and removed people | `backend/app/modules/main/routes/roles.py:548`, `backend/app/modules/main/routes/roles.py:552` |
| Alert | Security alert `Holders of role '<name>' changed` | `backend/app/modules/main/routes/roles.py:556` |

The user page route `PUT /users/{id}/roles` repeats the same authority rules from the user side (`backend/app/modules/main/routes/users.py:281`). The shared helper `_ensure_may_manage` refuses a non-admin who changes an admin account (`<name or email> is an admin — only another admin can change an admin account.`) or their own roles, extra grants or approval flags (`You can't change your own roles, extra permissions or approval flags. Ask an admin (or another user with Organization › Role & Permissions 'Edit') to make this change.`) (`backend/app/modules/main/routes/users.py:96`, `backend/app/modules/main/routes/users.py:107`, `backend/app/modules/main/routes/users.py:111`).

### 9.7 Flags: active and applies to everyone

- An inactive role gives nobody anything: `role_grant_lists` skips it, `_scope_for` skips it, and visibility and notification fan-out skip it (`backend/app/modules/main/models/user.py:152`, `backend/app/core/data_scope.py:141`, `backend/app/core/visibility.py:217`, `backend/app/core/notification_events.py:119`).
- An "applies to everyone" role is added to every user's grant lists without a `user_roles` row. `/auth/me` shows it as `<role name> (everyone)` (`backend/app/modules/main/models/user.py:156`, `backend/app/modules/main/services/grc.py:81`, `backend/app/modules/main/services/grc.py:88`).
- A non-admin cannot loosen the visibility of such a role (section 9.1).
- The page offers no holder list for an everyone role (the API does not forbid holder rows, section 9.5): the Users tab shows "This role applies to every user automatically — untick “Applies to everyone” and save to assign it to specific people instead." (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:513`).

## 10. The Notifications tab of a role

The tab is the second half of the "who is told what" model; the catalogue of events and the delivery mechanics belong to the notification layer ([notification events](../../03-reference/notification-events.md)). This section covers only what the role stores and how it is evaluated.

- Storage: `Role.notification_events` maps `<module>.<event>` to a list of channels (`bell`, `email`, `teams`) (`backend/app/modules/main/models/role.py:38`, `backend/app/core/notification_events.py:32`).
- Two kinds of event. A role event (audience "watchers") is sent to every member of a role subscribed to it, for records the member may open; its `access` is a tab or feature permission that the member must hold. A direct event (audience "direct") names the recipient in code (the assignee, the requester, the approver); the role picks only the channels (`backend/app/core/notification_events.py:39`, `backend/app/core/notification_events.py:63`, `backend/app/core/notification_events.py:74`, `backend/app/core/notification_events.py:90`).
- Event kind values shown in the editor: approval, assignment, reminder, info; a direct notification may also be kind security (always delivered by bell and Teams, never silenced) (`backend/app/core/notification_events.py:45`).
- Validation: `RolePayload` types `notification_events` as `dict[str, list[str]] | None` and `assignee_rules` as `dict[str, dict] | None`, so a non-object is rejected by request validation (422) before the cleaning functions run; the message `Notification subscriptions must be an object of event → channels.` in `clean_subscriptions` is therefore not reachable through the roles API (`backend/app/modules/main/routes/roles.py:40`, `backend/app/modules/main/routes/roles.py:42`). `clean_subscriptions` rejects an unknown key with `Unknown notification event '<key>' — reload the page; the event list may have changed.` Channels are filtered to the known three. A direct event keeps an empty entry (meaning "off for this role"); a role event with no channels is removed (`backend/app/core/notification_events.py:179`, `backend/app/core/notification_events.py:184`, `backend/app/core/notification_events.py:190`, `backend/app/core/notification_events.py:194`).
- Role event delivery: `notify_event` collects the channels from every active role that has the event, expands an "applies to everyone" role to all active users, applies personal overrides (an empty personal entry removes the user), drops the actor and anyone who lacks the `access` permission (admins are exempt from the permission test through `is_admin_user`), applies the optional `can_open` test, then writes a bell row, a Teams message or queues an email per channel. Bell and Teams respect `notifications_enabled` of the user (`backend/app/core/notification_events.py:199`, `backend/app/core/notification_events.py:227`, `backend/app/core/notification_events.py:241`, `backend/app/core/notification_events.py:259`, `backend/app/core/notification_events.py:268`).
- Direct event channels: `resolve_direct_channels` takes the personal override first (an empty list is off), then the union of the channels of the user's active roles and the everyone roles that set the key, otherwise the default channels of the event (`backend/app/core/notification_events.py:135`, `backend/app/core/notification_events.py:153`, `backend/app/core/notification_events.py:156`).
- Roles with no notification content are skipped when the subscription list is built (`backend/app/core/notification_events.py:119`).
- Editor behaviour: events are grouped under "Sent to a person directly" and "Watch everyone’s activity (supervisors)". A role event shows "+ Subscribe" until it has channels. An approval direct event keeps the bell ticked and locked ("The portal bell is always on for approvals."). A warning appears when the role does not grant the permission an event needs ("This role doesn't grant that permission — members get it only if another role or an extra grant gives it.") (`frontend/src/components/organization/RoleNotificationsEditor.tsx:158`, `frontend/src/components/organization/RoleNotificationsEditor.tsx:183`, `frontend/src/components/organization/RoleNotificationsEditor.tsx:170`, `frontend/src/components/organization/RoleNotificationsEditor.tsx:207`, `frontend/src/components/organization/RoleNotificationsEditor.tsx:212`). A security-kind event shows "Always on (bell + Teams) for the admin and Directors" (`frontend/src/components/organization/RoleNotificationsEditor.tsx:179`).
- The tab text on the page: "Pick the events this role's members are told about, and how (portal bell, email, Microsoft Teams). A member only gets an event for a record they can open — they need the permission shown under the event and data access to that record — and nobody is notified of what they did themselves. The people named in each module's own Settings › Notifications still get those notices too." (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:484`).
- Changing it needs feature `organization:roles.notifications` Edit; the tab is hidden without View (`backend/app/core/features/organization.py:65`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:258`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:491`).

### 10.1 Events raised by access changes

| Event or notification | Type | Trigger | Access needed to receive | Source |
|---|---|---|---|---|
| `organization.role_changed` "Role permissions changed" | Role event, default channel bell | A role's permissions, data access or active / everyone flags change | `organization:roles:view` | `backend/app/core/events/organization.py:31` |
| `organization.role_members_changed` "Role holders changed" | Role event, default channel bell | People are given or removed from a role | `organization:roles.members:view` | `backend/app/core/events/organization.py:36` |
| `organization.access_changed` "Your access changed" | Direct, default channel bell | A role the person holds changed, they were given or removed from a role, or their extra permissions or data access changed | none (the person concerned) | `backend/app/core/events/organization.py:45` |

The direct notice is sent under the title "Your access changed" with the message `<why> Open the page again (or reload it) to see the new access.` (`backend/app/modules/main/routes/roles.py:144`, `backend/app/modules/main/routes/roles.py:158`).

## 11. Audit and alerts

| What | Record | Source |
|---|---|---|
| Role created, updated, deleted, holders changed | An `AuditLog` row with `entity_type` "role", `module_key` "organization", `subtab_key` "roles", the action `created`, `updated`, `deleted` or `members_updated`, the summary, old and new values | `backend/app/modules/main/routes/roles.py:246` |
| Role given to or taken from a user | An `AuditLog` row with `entity_type` "user_permissions" per user | `backend/app/modules/main/routes/roles.py:542` |
| Extra permissions, personal data access, notification overrides | `user_permissions` rows from the user routes | `backend/app/modules/main/routes/users.py:246`, `backend/app/modules/main/routes/users.py:387`, `backend/app/modules/main/routes/users.py:528` |
| Security alerts | `alert_security(db, ROLE_CHANGE, …)` for every role create, update, copy, delete and holder change | `backend/app/modules/main/routes/roles.py:344`, `backend/app/modules/main/routes/roles.py:348`, `backend/app/modules/main/routes/roles.py:433`, `backend/app/modules/main/routes/roles.py:489`, `backend/app/modules/main/routes/roles.py:556` |

The audit log screens and rules are in [audit-trail.md](audit-trail.md). Security alert delivery is in [request-protection-and-headers.md](request-protection-and-headers.md) and [security-settings-and-device-apps.md](security-settings-and-device-apps.md).

## 12. The frontend mirror

- `can(user, module, tab, action)` returns true when `user.permissions` contains the id; otherwise true for an admin unless the action is approve or reject (`frontend/src/lib/permissions.ts:18`).
- `canFeature` is `can` with the tab key `tab.feature` (`frontend/src/lib/permissions.ts:34`).
- `canDelete(user, module, tab, ownerId)` needs Delete and, for a non-admin, an owner id that is empty or the user's own; an admin always passes (`frontend/src/lib/permissions.ts:44`).
- `useCan()` binds these to the signed-in user (`frontend/src/lib/permissions.ts:51`).
- The comment on `can` states the rule: the helper only hides buttons the server would refuse; the server enforces every check (`frontend/src/lib/permissions.ts:13`).
- `permissions` come from `/auth/me` (`user.permissions`), computed by the server from `effective_permissions` (inheritance already resolved) (`backend/app/modules/main/routes/auth.py:906`, `frontend/src/lib/permissions.ts:30`).
- Module access: `useRequireApp`, `useRequireAnyApp` read `user.apps` (from `get_apps()`); `useRequireAdmin` sends non-admins to `/dashboard` (`frontend/src/hooks/useAuth.ts:65`, `frontend/src/hooks/useAuth.ts:81`, `frontend/src/hooks/useAuth.ts:98`).
- Refresh: the signed-in user is re-read from `/auth/me` when the browser tab regains focus or becomes visible, at most once per 60 seconds (`REFRESH_EVERY_MS`), and after certain API responses (`frontend/src/hooks/useAuth.ts:34`, `frontend/src/store/authStore.ts:63`, `frontend/src/store/authStore.ts:97`, `frontend/src/lib/api.ts:169`, `frontend/src/lib/api.ts:209`).

## 13. Not built or switched off

- Built-in preset roles: the model and the routes protect a role with `is_system`, and the list page comment says "There are no built-in presets (removed 2026-11-03): every role is made here." Application code never creates a role with `is_system` true; the migration `c4e8a1f3b7d2_roles_and_deny_by_default.py` created "<Module> – Full Access" and "<Module> – View Only" roles with `system=True` (`backend/alembic/versions/c4e8a1f3b7d2_roles_and_deny_by_default.py:92`, `backend/alembic/versions/c4e8a1f3b7d2_roles_and_deny_by_default.py:94`), and `f1a7c3e9b5d2_remove_builtin_role_presets.py` later set `is_system` false on those still in use and deleted the rest (`backend/alembic/versions/f1a7c3e9b5d2_remove_builtin_role_presets.py:29`, `backend/alembic/versions/f1a7c3e9b5d2_remove_builtin_role_presets.py:32`) (`backend/app/modules/main/models/role.py:49`, `backend/app/modules/main/routes/roles.py:238`, `frontend/src/app/dashboard/organization/roles/page.tsx:18`).
- Tabs of the not-live Quality group are grantable but listed as not live (section 3.6).

## 14. Code observations

1. Role delete is gated by View, not Delete, at the route dependency. Delete is enforced inside the function by `ensure_can_delete` (`backend/app/modules/main/routes/roles.py:474`, `backend/app/modules/main/routes/roles.py:477`). The outcome is correct, but a reader of the route signature alone would miss the check.
2. `ensure_can_delete` compares the role's `created_by_id` with the caller. A role with an empty `created_by_id` (for example one created by a migration) is deletable by anyone who holds Delete on the Roles tab, because `record_owner_id` returns `None` and the check passes (`backend/app/core/permissions.py:146`, `backend/app/core/permissions.py:147`).
3. An "applies to everyone" role normally has no `user_roles` rows, so the holder check does not protect it from deletion; nothing forbids holder rows on such a role (`set_role_members` and `update_role` have no check), and a non-admin with Create can create one (the grant-hold rule still limits what it carries) (`backend/app/modules/main/routes/roles.py:327`, `backend/app/modules/main/routes/roles.py:371`, `backend/app/modules/main/routes/roles.py:496`).
4. Data scope and assign-to rules do not apply access validity windows. `User.role_grant_lists` and the visibility role set drop roles outside their window through `inactive_access`; `_scope_for` in data scope and `_relevant_rules` in assign-to rules use only `role.is_active` (`backend/app/modules/main/models/user.py:150`, `backend/app/core/visibility.py:216`, `backend/app/core/data_scope.py:141`, `backend/app/core/assignee_rules.py:79`). A role outside its window therefore gives no permission but can still determine the data scope for a module when another role opens it. Role notification subscriptions also ignore validity windows: `_role_subscriptions` and `notify_event` filter on `Role.is_active` and `user_roles` only (`backend/app/core/notification_events.py:119`, `backend/app/core/notification_events.py:227`). Both functions also select a role only when it opens the module (data scope) or the feature (assign-to) with its own grants.
5. The cache key of `effective_permissions` is built from the user's own roles and extra grants, not from "applies to everyone" roles, although those are included in the grant lists (`backend/app/modules/main/models/user.py:170`, `backend/app/modules/main/models/user.py:156`). The cache lives on the user instance (`self.__dict__`), so its life is the life of that instance.
6. The personal data-scope route accepts only module keys, not the `<module>:edit` key. A role can store an Edit scope per module (`validate_scopes` accepts `:edit`), and `_scope_for` reads a personal override for any key, but `PUT /users/{id}/data-scopes` rejects a key that is not a module name with `Unknown module '<key>' — reload the page.` So a personal override of the Edit scope cannot be set from the portal (`backend/app/modules/main/routes/roles.py:172`, `backend/app/core/data_scope.py:135`, `backend/app/modules/main/routes/users.py:376`).
7. The visibility docstring says "Admins, Azure admins and Partners get {}". The code returns `{}` for an admin user and a Director (`is_partner`; the screens call this flag "Director") and does not test `is_azure_admin` separately; the admin test already excludes Azure tenant admins by design (`backend/app/core/visibility.py:284`, `backend/app/core/visibility.py:289`).
8. `require_any_app_access` raises a plain HTTPException without the permission key, so the refused-request trace for it has no key; the other dependencies use `PermissionDenied` (`backend/app/core/permissions.py:50`, `backend/app/core/permissions.py:8`).
9. The frontend duplicates backend rules by hand: the explicit-only tab constant and the `expandGrants` algorithm (`frontend/src/components/organization/PermissionMatrixEditor.tsx:41`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:47`). The backend is the authority; the frontend copy only drives the editor display.
10. `copy_role` copies from any role including a built-in preset and re-validates the grants against the copying actor, so a non-admin cannot copy a role that holds grants they do not hold (`backend/app/modules/main/routes/roles.py:453`).
11. The role editor message "their open pages pick up the new access within a minute (or on reload)" depends on the 60-second throttle and on a focus or visibility event; a tab that stays focused and makes no request that triggers `refreshUser` reads the old access until then (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:193`, `frontend/src/store/authStore.ts:100`).
12. `GET /roles` and `GET /roles/{id}` return the full content of every role (permissions, data scopes, visibility and assign-to rules) to any holder of View on the Roles tab (`backend/app/modules/main/routes/roles.py:81`, `backend/app/modules/main/routes/roles.py:296`).

## 15. Open questions

1. Which roles exist in the live database, and whether any still carries `is_system` true, is data that this document does not show. The live state is not stated here.
2. Whether any role in the live database has an empty `created_by_id` (observation 2) is not known from the code.
3. Whether the holders of "applies to everyone" roles should be protected from deletion by a different check (observation 3) is a design decision for the owner.
4. Whether data scope and assign-to rules should apply validity windows like permissions do (observation 4) is not decided in the code.
5. Whether the personal Edit-scope override is intended to be settable (observation 6) is not stated in the code.
