---
doc_id: ERP-SEC-PLT-001
title: Platform: access and permissions, end to end
category: Security
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, administrators, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Platform: access and permissions, end to end

This page replaces the 2026-10-07 version, which described a model that has since changed (opt-in matrix, module lists on the user, no cross-site request check, no scheduled user sync). It states how a person signs in, how the portal decides which modules, tabs, actions and records they get, and where each rule is enforced. If code and this page disagree, the code is right and this page needs an update. The design guide for module developers is [Authorization architecture](authorization-architecture.md).

## 1. The layers
A request passes these checks in this order.

| # | Layer | Where | Question it answers |
|---|---|---|---|
| 1 | Security middleware | `middleware/owasp.py` | Is the request well formed and not abusive? Does an `/api/` call carry any credential? |
| 2 | Cross-site check | `middleware/csrf.py` | For cookie-authenticated POST, PUT, PATCH, DELETE: does the Origin (or Referer) belong to the portal? |
| 3 | Authentication | `get_current_user` in `main/routes/auth.py` | Who is this? Is the token valid, the session live, the user active? |
| 4 | App lock | `main/services/app_lock.py` (called from `get_current_user`) | Has this session been unlocked with the app password? |
| 5 | Module access | `require_app_access`, `require_any_app_access` in `core/permissions.py` | Can the user view at least one tab of the module? (`User.get_apps`) |
| 6 | Tab, action and feature grant | `require_tab_access`, `require_tab_action`, `require_feature_action` | Does a role or an extra grant give exactly this `module:tab:action`? |
| 7 | Authority flags | `is_partner`, `is_director`, `is_*_manager`, `is_*_head`, approver slots | May they act as approver or signatory? Routing only; they do not give permission. |
| 8 | Data scope | `core/data_scope.py` (`apply_scope`, `ensure_in_scope`) | Which records of the module may they see or change? |
| 9 | Visibility rules | `core/visibility.py` | Which sections, columns and dropdown values show on a screen? Dropdown values are also enforced on the server; sections and columns are screen-only. |
| 10 | Frontend gating | `useAuth`, `filterTabsByAccess`, `useCan` | What does the UI show? Convenience only, never a security control. |

Middleware order, outermost first (from `main.py`, where the last `add_middleware` call is outermost): gzip, OWASP, audit context, logging, trusted host, CORS, cross-site check, idempotency, optimistic lock, signed record references.

## 2. Sign-in
The portal has no local passwords (`hashed_password` and `must_change_password` are unused columns; ADR 0002). Browser flow and Teams flow are in [Workflows](workflows.md) section 2.1. Points that matter for access:

- **Domain list.** When `DOMAIN_EMAIL` is set, other domains are refused. When it is empty every domain passes. Production must set it.
- **First sign-in.** A new user gets `role = user` and no roles, so sees nothing until an admin gives a role. A waiting HR record for the same email is linked.
- **Leaver guard.** A user HR has marked exited is forced inactive and refused in both flows; only a new HR joining event re-activates.
- **Portal admin.** Set only by the server setting `PORTAL_ADMIN_EMAIL`, applied when that person signs in and at start (`cli/set_admin.py`). Owner decision 2026-11-12. The portal refuses role changes (403). An Azure Global Administrator is stored as `is_azure_admin` for information only and grants nothing (owner decision 2026-11-04).
- **Manager, branch, department.** Read from Microsoft and linked to Organization records (`organization/services/provisioning.py`) unless HR has locked the fields.

## 3. Sessions
| Cookie | Content | Default life | Scope |
|---|---|---|---|
| `session_token` | HS256 token with user id, email, role and session id (`sid`) | 15 minutes (policy 5 to 120) | all paths |
| `refresh_token` | 64-character random value; only its hash is stored in `user_sessions` | 30 days, sliding (policy 1 to 30) | `/api/v1/auth` only |
| `ms_access_token` | Microsoft Graph token | 1 hour | all paths |

All are `httponly`; with `SECURE_COOKIES` they are `Secure` and `SameSite=None` (Teams iframe), else `SameSite=Lax`.

- `get_current_user` reads the cookie, then the `Authorization: Bearer` header; reloads the user on every request (401 if inactive); in production refuses a token without a session id; and refuses a token whose session row is revoked ("Your session was signed out - sign in again."). Revoking a session therefore cuts its access token at once.
- `/auth/refresh` rotates the refresh token (old row revoked, new row issued; lock state kept) and refuses revoked, expired or idle sessions.
- `/auth/logout` does not need a valid access token: it revokes the session found by the refresh cookie, or by the bearer token in Teams, and clears the cookies. (Gap C-11 of the old page is closed.)
- `revoke_user_sessions` signs a person out everywhere. It is called on deactivation, HR exit and sync deactivation.

## 4. Module access, roles and extra grants
- A **role** is a named set of grants with data scopes, notification channels, assignee rules and visibility rules (`roles` table). Built-in presets (`is_system`) are copy-only. A role with `is_default` applies to everybody.
- A **grant** is `module:tab:action`, or `module:tab.feature:action` for a feature (sub-tab, section, action). Wildcards (`store:*:*`, `store:*:view`) are allowed in roles; authority grants and the Purchase Desk are never covered by a wildcard (`AUTHORITY_GRANTS`, `EXPLICIT_ONLY_TABS`). Actions: view, create, edit, delete, submit, approve, reject, cancel, export, print, import.
- A user's effective grants = own extra grants (`granular_permissions`) plus every active role (assigned plus default roles), minus access that expired or was switched off (`main/services/grc.py` `inactive_access`).
- **Deny by default.** `can_view_tab` and `can_perform` are true only when the exact grant exists or the user is admin. Owner decision 2026-11-14: the matrix tick alone decides; flags only route approvals. An uncustomised feature inherits its tab's grant.
- **Admins** hold every grant except `approve` and `reject` (`DECISION_ACTIONS`); approval needs a real grant.
- **Modules the user sees** = modules where they can view at least one tab, intersected with `AVAILABLE_APPS` (`User.get_apps`). The legacy `assigned_apps` column is no longer read. `GET /auth/me` returns apps, all effective permissions, role names, `tab_access`, visibility and data scopes.
- **Legacy ERP ids** (`project_edit`, `sr_delete`) are mapped onto `projects:all_projects:*` and `erp:service_requests:*` (`has_erp_permission`).
- Who may change access: Organization > Role & Permissions and Users grants. A non-admin cannot grant what they do not hold, cannot change their own roles, extra grants or flags, and cannot change an admin (`users.py` `_ensure_may_manage`).

### Authority flags
`is_department_head`, `is_project_head`, `is_plant_head`, `is_purchase_head`, `is_director`, `is_finance_manager`, and the manager flags for design, R&D, production, project, store and purchase are edited in Organization > Users. `is_partner` is set only in Info > Partners (`PUT /organization/company/partners`); the user update route has no such field. Partners are the top approval level, the escalation target and the signatory (owner decision). The approval engine reads flags through the `user_flag`, `partner` and `director` stage rules.

## 5. Data scope
Levels: own, assigned, department, plant, multiple plants, organization (`SCOPE_LEVELS`).
- A role stores a scope per module; a user's scope is the widest among their active roles that open that module, unless the user has a personal override. No scope set gives `DEFAULT_DATA_SCOPE` (`assigned`: own, assigned and anything they approve). Admins are organization-wide.
- Edit scope: `<module>:edit` in the role's scopes limits which records a user may change on someone else's record (owner decision 2026-11-03: "change only your own" is set per role, never hard-coded). It is never wider than the View scope.
- Plant is the user's branch; multiple plants adds their branch assignments. Department is the same department name at the same plant.
- Modules register record tables once with `register_scoped` and use `apply_scope` on lists and `ensure_in_scope` on single records. Masters, settings and lookups are not scoped. Store plant access has its own setting layered on top (`store/services/plant_access.py`).

## 6. Enforcement helpers (`core/permissions.py`)
| Helper | Rule | Refusal |
|---|---|---|
| `require_app_access(app)` | `app in user.get_apps()` | 403 "You can't open the <Module> module - none of your roles lets you view any of its tabs." plus how to ask |
| `require_any_app_access(...)` | any one | 403 "You need access to <A> or <B> for this." |
| `require_tab_access(m, t)` | `can_view_tab` | 403 "You don't have 'View' permission on <Module> > <Tab>." |
| `require_tab_action(m, t, a)` | `can_perform` | 403 with the action word |
| `require_feature_action(m, t, f, a)` | `can_feature` | 403 naming the feature |
| `ensure_can_delete` | Delete grant and own record (admin any) | 403 "You can only delete a <thing> you created yourself" |
Every refused 403 carries the permission id; it is written (rate-limited) to refused requests and shown in System Monitor.

## 7. Leavers (joiner, mover, leaver)
HR owns employment status (owner decision). The portal checks its own record because an account is often left enabled in Microsoft during handover. See [Workflows](workflows.md) section 2.4. The nightly sync (`azure_user_sync`, 02:00 IST) removes the gap that the 2026-10-07 page listed as C-10; re-activation by the sync is opt-in (`azure_may_reactivate`).

## 8. Security middleware (`middleware/owasp.py`, `csrf.py`)
- **Credential check:** `/api/` paths outside the public list with no bearer header and no `session_token` cookie get 401 before routing. Validation happens in `get_current_user`.
- **Injection patterns** in URL, query, some headers and JSON bodies up to 512 KB; method allow-list; content-type allow-list on writes; bulk DELETE by id list is blocked; private or loopback URLs in parameters are blocked.
- **Headers:** HSTS, nosniff, strict content security policy on the API, no-store caching, server fingerprint headers removed.
- **Rate limits per IP per minute:** auth 5, sign-in and refresh 600, delete 10, write 40, other 200. Ten violations ban the IP 10 minutes. Company users (a valid portal token for the company domain) and sign-in paths are exempt from the ban because the office shares one public IP. `X-Forwarded-For` is trusted only from `TRUSTED_PROXIES`.
- **Record guessing:** 25 different records answered 403 or 404 within 5 minutes pauses that signed-in user 10 minutes.
- **Cross-site requests:** a cookie-authenticated unsafe request whose Origin or Referer host is not in `ALLOWED_ORIGINS` (or the API's own host) gets 403 "Request blocked: it came from <origin>, which is not an allowed portal origin." Requests without cookies or without Origin and Referer (non-browser clients) pass. Gap C-07 of the old page is closed.
- **Approval email page:** its own content security policy; the token in the link is redacted from the server access log.

## 9. Known gaps and what changed since 2026-10-07
| Old finding | State on 2026-11-25 |
|---|---|
| C-06 matrix hides tabs only, opt-in default | Closed in design: deny by default and `data_scope` exist. verify: a per-module audit that every route has a tab or action guard (the generated API reference has an Access column per route) |
| C-07 no CSRF control | Closed: `CSRFOriginMiddleware` |
| C-10 leaver access (no scheduled sync, sync re-activation) | Closed: nightly job and opt-in re-activation |
| C-11 logout after token expiry | Closed: logout works from the refresh cookie |
| Azure admin one-way promotion | Removed: Azure admin grants nothing; admin is `PORTAL_ADMIN_EMAIL` only |
| Module visibility lock | The 2026-10-07 page recorded it as deleted. verify: not re-checked today (`core/module_visibility.py` is not in the `core` file list) |
| Empty `DOMAIN_EMAIL` allows any account | Still true; production must set it |
| OAuth state, Teams one-time codes and replay cache in memory | Changed: browser state is now a signed cookie `oauth_state` (10 minutes). Teams one-time codes (120 seconds) are still in memory (fine for one worker); the replay check no longer exists |
| `get_apps` ignores the `modules` registry `is_active` flag | Still true (apps come from grants) |
| Frontend app-key union in `useRequireApp` is hard-coded | verify: not re-checked |
| Settings framework not adopted | Adopted by Accounts, Procurement, CRM, Maintenance, Service, HR, Store |

## Open points
- verify: per-module enforcement audit (the old table of grep counts was removed because it was stale).
- verify: routes that accept any signed-in user in otherwise gated modules (CRM documents, Store returns and units, Projects work, HR self-service).
- verify: whether production runs one API worker.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md) · [Authorization architecture](authorization-architecture.md)
- [Permissions](../../12-reference/permissions.md) · [Permission matrix](../../04-security/permission-matrix.md) · [Security](../../04-security/security.md) · [Threat model](../../04-security/threat-model.md)
- [ADR 0002](../../11-decisions/0002-microsoft-sso.md) · [ADR 0005](../../11-decisions/0005-role-ui-visibility-rules.md)
