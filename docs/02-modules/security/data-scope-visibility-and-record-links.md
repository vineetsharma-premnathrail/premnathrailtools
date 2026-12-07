---
doc_id: ERP-MOD-SEC-006
title: Security and Roles - Data scope, visibility and signed record links
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, role managers, developers, auditors
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/core/data_scope.py, backend/app/core/visibility.py, backend/app/core/record_ref.py, backend/app/middleware/record_refs.py, backend/app/modules/main/routes/refs.py, backend/app/core/config.py, backend/app/main.py, backend/app/modules/main/models/user.py, backend/app/modules/main/models/role.py, backend/app/modules/main/routes/roles.py, backend/app/modules/main/routes/users.py, backend/app/modules/main/routes/auth.py, backend/app/modules/crm/access.py, backend/app/modules/p2p/access.py, backend/app/modules/crm/routes/inquiries.py, backend/app/core/features/p2p.py, frontend/src/lib/recordRef.ts, frontend/src/lib/permissions.ts, frontend/src/lib/visibility.ts, frontend/src/components/organization/VisibilityRuleDialog.tsx, frontend/src/components/erp/InvalidRecordLink.tsx, frontend/src/lib/api.ts
---

# Security and Roles - Data scope, visibility and signed record links

Permissions answer what a person may do on a tab or feature ([role-model-and-permissions.md](role-model-and-permissions.md), [feature-level-permissions.md](feature-level-permissions.md)). This document covers three other controls: the data scope (which records a person sees and may change), role-wise visibility (what a screen shows), and signed record links (page URLs that carry a tamper-proof reference instead of the record id). The audit trail is in [audit-trail.md](audit-trail.md); the optimistic lock is described by another document and is not covered here.

Generated references: [permission catalogue](../../03-reference/permissions.md), [Platform main API](../../03-reference/api/platform-main.md), [main tables](../../03-reference/database/main.md).

## 1. Place in the business flow

An authorised request still has to pass the data scope: list endpoints filter by it and record endpoints refuse a record outside it. The default scope in code is "own + assigned", so changing a record id in the URL never opens a colleague's record unless an administrator widened the role (`backend/app/core/config.py:60`, `backend/app/core/config.py:63`). The signed link is the second guard on that URL: an edited link resolves to "invalid link" instead of the next record (`backend/app/core/record_ref.py:1`).

## 2. Data scope

### 2.1 Levels

| Level | Label | Covers | Source |
|---|---|---|---|
| `own` | Own records | Records the person created, requested or owns | `backend/app/core/data_scope.py:4`, `backend/app/core/data_scope.py:38` |
| `assigned` | Own + assigned | Plus records assigned to them, and anything they are an approver on | `backend/app/core/data_scope.py:7`, `backend/app/core/data_scope.py:39` |
| `department` | Department | Plus records owned by people of their department (same plant) | `backend/app/core/data_scope.py:8`, `backend/app/core/data_scope.py:40` |
| `plant` | Plant / branch | Plus records of their plant | `backend/app/core/data_scope.py:9`, `backend/app/core/data_scope.py:41` |
| `multi_plant` | Multiple plants | Plus records of every plant they are assigned to (Organization › Branches › user assignments) | `backend/app/core/data_scope.py:10`, `backend/app/core/data_scope.py:42` |
| `organization` | Entire organization | Everything | `backend/app/core/data_scope.py:11`, `backend/app/core/data_scope.py:43` |

The order is narrow to wide: `SCOPE_LEVELS = ("own", "assigned", "department", "plant", "multi_plant", "organization")` (`backend/app/core/data_scope.py:36`). `wider(a, b)` returns the wider of two levels (`backend/app/core/data_scope.py:99`).

### 2.2 The default and the unset case

`default_scope()` returns `settings.DEFAULT_DATA_SCOPE` if it is a valid level, else `assigned` (`backend/app/core/data_scope.py:91`). The default in code is `assigned` (`backend/app/core/config.py:63`). The live value is an environment setting and is not stated here (see Open questions). A role that stores no scope for a module gets this default for that module (`backend/app/core/data_scope.py:150`, `backend/app/modules/main/models/role.py:35`).

### 2.3 Resolving a user's scope for a module

`user_scope(user, module)` calls `_scope_for(user, module, module, None)` (`backend/app/core/data_scope.py:103`). `_scope_for(user, module_key, key, fallback)` (`backend/app/core/data_scope.py:127`):

1. No user gives `own` (`backend/app/core/data_scope.py:131`).
2. An admin (`role == "admin"`) gives `organization` (`backend/app/core/data_scope.py:133`).
3. A personal override in `User.data_access_scopes[key]` wins over every role, if it is a valid level (`backend/app/core/data_scope.py:135`, `backend/app/modules/main/models/user.py:120`).
4. Otherwise the candidate roles are the user's own active roles plus every active "applies to everyone" role (`backend/app/core/data_scope.py:141`, `backend/app/core/data_scope.py:144`).
5. A role counts only if its expanded grants contain at least one id that starts with `<module>:` (it opens the module) (`backend/app/core/data_scope.py:146`, `backend/app/core/data_scope.py:148`).
6. For each counted role the level is `role.data_scopes[key]`, else the `fallback`, else `default_scope()`; an invalid stored level also falls back (`backend/app/core/data_scope.py:150`, `backend/app/core/data_scope.py:152`).
7. The widest level among the counted roles wins (`backend/app/core/data_scope.py:153`).
8. No counted role gives `fallback` or `default_scope()` (`backend/app/core/data_scope.py:154`).

The editor text states the same: "When a user holds several roles, the widest access wins; a personal override on the user page beats all roles." (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:419`).

### 2.4 View scope and Edit scope

The View scope decides which records appear in lists and may be opened. The Edit scope decides which of those records the person may change (edit, stage, upload on someone else's record). It is stored in `Role.data_scopes` under the key `<module>:edit` (`backend/app/core/data_scope.py:108`, `backend/app/core/data_scope.py:113`).

| Rule | Behaviour | Source |
|---|---|---|
| Admin | `organization` | `backend/app/core/data_scope.py:120` |
| A role with no Edit scope | The caller's `default` (each caller passes the level that matched the old behaviour; the generic default is `assigned`) | `backend/app/core/data_scope.py:113`, `backend/app/core/data_scope.py:122` |
| Never wider than View | The Edit level is clamped to the View level | `backend/app/core/data_scope.py:123`, `backend/app/core/data_scope.py:124` |
| Rule source | "see others' data, change only your own" is set per role, never coded (owner decision 2026-11-03) | `backend/app/core/data_scope.py:116` |

The role editor shows two selects per module the role opens: "Which records they see" and "Which records may they change?". The Edit select offers only levels no wider than the View level, shows "Default (<label>)" for the unset value, and narrowing the View level narrows a wider Edit level with it (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:429`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:437`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:450`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:463`). Choosing the default level for View removes the key from the saved map (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:447`). Only modules the role opens are listed, and "organization" is never listed (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:144`). If the role opens none, the tab says "This role doesn't open any module yet — tick permissions first." (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:424`).

### 2.5 Registering a record table

A module opts its record table in once with `register_scoped(model, module_key, owner=…, assigned=…, branch=…, department=…, entity_type=…, label=…, shared=…)` (`backend/app/core/data_scope.py:68`).

| Field | Meaning | Source |
|---|---|---|
| `owner` | Columns holding the creating or owning user id; decide "own" and, through the owner's user row, department and plant when the record has no plant column | `backend/app/core/data_scope.py:51`, `backend/app/core/data_scope.py:70` |
| `assigned` | Column names with a user id, or callables `(user) -> SQL expression` for many-to-many assignments | `backend/app/core/data_scope.py:53` |
| `branch` | Plant column of the record | `backend/app/core/data_scope.py:56` |
| `department` | Free-text department column of the record | `backend/app/core/data_scope.py:57` |
| `entity_type` | The approval-engine entity type, so approvers see what they approve | `backend/app/core/data_scope.py:58` |
| `label` | Word used in the 403 message ("record" by default) | `backend/app/core/data_scope.py:59` |
| `shared` | Shared master data: visible to everyone who can open the module, whatever their scope; the View filter is skipped, but an Edit filter still applies | `backend/app/core/data_scope.py:61`, `backend/app/core/data_scope.py:212` |

The registrations are written next to each module (for example `backend/app/modules/crm/access.py:90`, `backend/app/modules/p2p/access.py:48`, `backend/app/modules/store/access.py:123`, `backend/app/modules/projects/access.py:116`); the registry is filled at import time. Asking for a scope filter on a model that is not registered raises `RuntimeError("<Model> is not registered with core.data_scope.register_scoped")` (`backend/app/core/data_scope.py:209`, `backend/app/core/data_scope.py:211`). Child records (quotations, contacts, line items, documents) are not registered in CRM; their routes check the parent (`backend/app/modules/crm/access.py:60`).

#### Shared registrations

A shared registration lists every record to anyone who can open the module. CRM customer organizations are shared: "every CRM user may add contacts, inquiries / tenders, quotations, R&D discussion and documents on any organization; only its creator or an admin deletes it" (`backend/app/modules/crm/access.py:88`, `backend/app/modules/crm/access.py:90`). For a shared model `scope_filter` returns no restriction when no explicit level is given, but with an explicit `level` (an Edit scope check) the owner and assigned rules apply (`backend/app/core/data_scope.py:212`).

### 2.6 The filter

`scope_filter(db, user, model, level=None)` builds a SQL condition (`backend/app/core/data_scope.py:206`):

1. `level` defaults to the user's View scope for the model's module; `organization` returns no restriction (`backend/app/core/data_scope.py:214`, `backend/app/core/data_scope.py:215`).
2. Always: the owner columns equal the user id (`backend/app/core/data_scope.py:220`).
3. For models registered with an `entity_type` (`_approver_expr` returns nothing otherwise, `backend/app/core/data_scope.py:191`): records the user approves or approved, through `ApprovalRequestStep.approver_id` or `decided_by_id` for the registered `entity_type` (`backend/app/core/data_scope.py:190`, `backend/app/core/data_scope.py:222`).
4. From `assigned` upward: the assigned columns or callables (`backend/app/core/data_scope.py:225`).
5. `department`: owner is in the user's department peers (`peers_condition`), and, if the model has a department column and the user has a department, the column equals the user's department case-insensitively (`backend/app/core/data_scope.py:228`, `backend/app/core/data_scope.py:239`).
6. `plant` and `multi_plant`: the branch column is in the user's plant set, or, with no branch column, the owner belongs to a user of those plants (`backend/app/core/data_scope.py:240`, `backend/app/core/data_scope.py:247`).
7. `user_branch_ids`: the user's own branch; for `multi_plant` also every active `BranchUserAssignment` whose effective dates include today, with the assignment's additional branch ids (`backend/app/core/data_scope.py:157`, `backend/app/core/data_scope.py:160`, `backend/app/core/data_scope.py:172`, `backend/app/core/data_scope.py:177`).
8. If no condition could be built the filter is false: nothing is visible (`backend/app/core/data_scope.py:249`).

A level of `plant` or `multi_plant` with no plant ids known adds no plant condition, so only the owner, approver and assigned parts apply (`backend/app/core/data_scope.py:242`).

### 2.7 Checks the routes call

| Function | Behaviour | Source |
|---|---|---|
| `apply_scope(query, user, model)` | Adds the filter to a list query | `backend/app/core/data_scope.py:252` |
| `in_scope(db, user, record)` | True if the record matches the filter; otherwise also true for a delegate or escalation target of a live approval step (`can_act_on_entity`) | `backend/app/core/data_scope.py:258`, `backend/app/core/data_scope.py:265` |
| `ensure_in_scope(db, user, record)` | 403 outside the scope | `backend/app/core/data_scope.py:313` |
| `can_change(db, user, record, default)` | True if the record is inside the Edit scope (`organization` returns true at once); the tab or feature grant is checked separately | `backend/app/core/data_scope.py:274` |
| `ensure_can_change(db, user, record, default, action)` | 403 outside the Edit scope | `backend/app/core/data_scope.py:288` |
| `effective_scopes(user, modules)` | `{module: view level, "module:edit": edit level}` for `/auth/me` | `backend/app/core/data_scope.py:302` |

Messages:

- Outside the View scope: `This <label> is outside your data access — your scope for this module is '<scope label>'. Ask an admin to widen it in Organization › Role & Permissions (Data access column of your role) if you need it.` (`backend/app/core/data_scope.py:319`, `backend/app/core/data_scope.py:321`).
- Outside the Edit scope: `You can see this <label> but can't <action> it — your Edit scope for this module is '<scope label>'. Ask an admin to widen the Edit scope of your role in Organization › Role & Permissions (Data access › Edit).` The default action word is "change" (`backend/app/core/data_scope.py:288`, `backend/app/core/data_scope.py:296`).

Usage example in CRM inquiries: the list applies `apply_scope`; every record route calls `ensure_in_scope`; changing calls `ensure_can_change` with an action word such as "edit", "change the requirement of" or "change the stage of" (`backend/app/modules/crm/routes/inquiries.py:172`, `backend/app/modules/crm/routes/inquiries.py:296`, `backend/app/modules/crm/routes/inquiries.py:311`, `backend/app/modules/crm/routes/inquiries.py:586`, `backend/app/modules/crm/routes/inquiries.py:704`). A follow-up (activity) is open to whoever its own scope covers or whoever can see the inquiry, tender or organization it is logged against (`backend/app/modules/crm/access.py:138`). Uploading a file onto an inquiry or tender counts as changing it; organizations (shared master) need only the View scope (`backend/app/modules/crm/access.py:126`, `backend/app/modules/crm/access.py:135`).

Procurement shows how a module composes its own rules on top: requisitions register `owner=("requested_by_id",)` and assigned purchasers (the header `assigned_buyer_id` and the line `buyer_id`), purchase orders add the purchaser of the RFQ and a read-only pass for the people who make the PO in Accounts on GET and HEAD requests only, and RFQs register their purchaser (`buyer_id`) (`backend/app/modules/p2p/access.py:48`, `backend/app/modules/p2p/access.py:63`, `backend/app/modules/p2p/access.py:69`, `backend/app/modules/p2p/access.py:74`, `backend/app/modules/p2p/access.py:80`). The Purchase Desk grant widens the requisitions a person works to every requisition, while "the role's Data access still applies on top" is stated in code (`backend/app/modules/p2p/routes/p2p_requests.py:203`, `backend/app/modules/p2p/routes/p2p_requests.py:217`). Acting on someone else's requisition needs Purchase Desk or the record to be inside the Procurement Edit scope with default `assigned` (`backend/app/modules/p2p/routes/p2p_requests.py:217`, `backend/app/modules/p2p/routes/p2p_requests.py:224`).

### 2.8 Who may set a scope

| Action | Rule | Source |
|---|---|---|
| Set a role's data scopes | Feature `organization:roles.data_access` Edit, only when the saved map changes | `backend/app/modules/main/routes/roles.py:367`, `backend/app/modules/main/routes/roles.py:368` |
| Key validation | Keys are `<module>` or `<module>:edit` of a registered module other than `organization`; levels must be known | `backend/app/modules/main/routes/roles.py:163`, `backend/app/modules/main/routes/roles.py:172`, `backend/app/modules/main/routes/roles.py:174` |
| No wider than own | A non-admin may not set or widen to a level wider than their own for that module (View key against `user_scope`, Edit key against `user_edit_scope`); unchanged levels are not re-checked | `backend/app/modules/main/routes/roles.py:180`, `backend/app/modules/main/routes/roles.py:190`, `backend/app/modules/main/routes/roles.py:193` |
| Personal override | `PUT /users/{id}/data-scopes`: feature `data_access` Edit, `_ensure_may_manage(own_access=True)`, module keys only (not `organization`), the same escalation rule, an audit row, a bell "<admin> changed which records you can see (data access)." and a security alert that says whether access was widened | `backend/app/modules/main/routes/users.py:359`, `backend/app/modules/main/routes/users.py:371`, `backend/app/modules/main/routes/users.py:376`, `backend/app/modules/main/routes/users.py:384`, `backend/app/modules/main/routes/users.py:394` |
| Personal override messages | `Unknown module '<key>' — reload the page.` and `Data access must be one of: <labels>.` (status 422) | `backend/app/modules/main/routes/users.py:377`, `backend/app/modules/main/routes/users.py:379` |
| Multiple plants | `PUT /users/{id}/data-plants` writes branch assignments: a ticked plant gets an active row from today, an unticked one is ended today; the home branch is always included | `backend/app/modules/main/routes/users.py:437`, `backend/app/modules/main/routes/users.py:444`, `backend/app/modules/main/routes/users.py:451` |
| Adding a holder | For a non-admin, adding a person to a role requires that the role's scopes are not wider than the actor's | `backend/app/modules/main/routes/roles.py:527` |
| Role data-scope change alert | A role save that widens a module's scope raises an alert naming "data access WIDENED" and each module | `backend/app/modules/main/routes/roles.py:255`, `backend/app/modules/main/routes/roles.py:421`, `backend/app/modules/main/routes/roles.py:423` |

The "Widened" test counts an unset scope as the configured default (`default_scope()`; code default `assigned`), so setting the default level where nothing was set is not a widening, and setting a wider one is (`backend/app/modules/main/routes/roles.py:255`, `backend/app/modules/main/routes/roles.py:260`).

### 2.9 What the browser knows

`/auth/me` returns `data_scopes`: for each module the user can open (not organization) the View level under the module key and the Edit level under `<module>:edit` (`backend/app/modules/main/routes/auth.py:910`, `backend/app/core/data_scope.py:302`). The frontend reads them with `viewScope` (default `assigned`), `editScope` and `canChangeRecord`. `canChangeRecord` returns true for a level of department or wider; otherwise it needs the person to be an owner id of the record, or the level to be `assigned` and the person to be an assignee. Department and plant Edit scopes cannot be resolved in the browser, so the button shows and the server decides (`frontend/src/lib/permissions.ts:74`, `frontend/src/lib/permissions.ts:80`, `frontend/src/lib/permissions.ts:85`, `frontend/src/lib/permissions.ts:99`, `frontend/src/lib/permissions.ts:101`). The admin shows `organization` (`frontend/src/lib/permissions.ts:75`). The server computes the Edit level for `/auth/me` with the generic default `assigned` (`backend/app/core/data_scope.py:302`), while some callers pass another default, for example `default="organization"` in Design BOM and ECN routes (`backend/app/modules/design/routes/boms.py:602`, `backend/app/modules/design/routes/change_notices.py:401`); `editScope` and `canChangeRecord` in the browser can therefore differ from what the server decides.

## 3. Visibility

Visibility narrows what a screen shows per role without touching the data rules: which form sections appear, which values a dropdown offers, and which table columns exist. A feature grant says whether a person may use a screen; visibility says what that screen shows (`backend/app/core/visibility.py:1`).

### 3.1 Storage and catalogue

- Rules are stored on `Role.visibility_rules` as `"<module>:<tab>"` or `"<module>:<tab>.<feature>"` mapped to `{"hidden_sections": […], "options": {dropdown: [allowed values]}, "hidden_columns": {table: […]}}`. Only overrides are stored; no rule means everything is visible (`backend/app/modules/main/models/role.py:45`, `backend/app/core/visibility.py:8`).
- The catalogue of what can be hidden is declared in code with `register_visibility(module, tab, feature=None, label=…, sections=…, options=…, tables=…, section_defaults=…, screens=…)` next to the permission features. The tab or feature must exist; an administrator never invents a field, an option or a column (`backend/app/core/visibility.py:55`, `backend/app/core/visibility.py:75`, `backend/app/core/visibility.py:77`). The files that register entries are in `backend/app/core/features/` (accounts, crm, design, electrical, erp, hr, hydraulic, maintenance, p2p, production, products, projects, quality, rnd, store).
- A `screens` map names the screens an entry covers (for example the New Requisition form, the Requisition page, the Requisitions list); an item without a screen belongs to the first (`backend/app/core/visibility.py:58`, `backend/app/core/visibility.py:80`, `backend/app/core/visibility.py:84`).
- Sections carry a `locked` flag. A section that holds a required field is locked and can never be hidden, so a form cannot become impossible to submit (`backend/app/core/visibility.py:19`, `backend/app/core/visibility.py:99`). Example: on the requisition form, "Purpose & Charging" and "Item Details" are locked (`backend/app/core/features/p2p.py:143`, `backend/app/core/features/p2p.py:145`).
- `section_defaults` links a section to a dropdown value sent when the section is hidden, so a role cannot hide the section while leaving that value out (`backend/app/core/visibility.py:66`, `backend/app/core/visibility.py:92`). Example: hiding "Request Details" makes the form send the default priority Standard (`backend/app/core/features/p2p.py:178`, `backend/app/core/features/p2p.py:180`).
- `GET /roles/catalog` returns the catalogue under `visibility` (`backend/app/modules/main/routes/roles.py:274`, `backend/app/core/visibility.py:111`).

### 3.2 Validation of a rule (`clean_rules`)

`clean_rules` drops empty rules and rules for an entry no longer in the catalogue (with a warning in the log), and raises `ValueError` with a user-facing message that the route turns into 422 (`backend/app/core/visibility.py:141`, `backend/app/core/visibility.py:149`, `backend/app/core/visibility.py:152`, `backend/app/modules/main/routes/roles.py:47`).

| Condition | Message | Source |
|---|---|---|
| Rule set is not an object | `The visibility rules is malformed — reload the page and set it again.` | `backend/app/core/visibility.py:121`, `backend/app/core/visibility.py:133` |
| Hidden section not in the catalogue | `Section '<key>' of '<label>' isn't in the current catalogue — reload the page to get the current options.` | `backend/app/core/visibility.py:117`, `backend/app/core/visibility.py:162` |
| Hiding a locked section | `'<section label>' holds a required field, so it can't be hidden. Leave it visible.` | `backend/app/core/visibility.py:163`, `backend/app/core/visibility.py:164` |
| Dropdown or value not in the catalogue | `Dropdown '<key>' of '<label>' isn't in the current catalogue — …` or `<Dropdown label> value '<v>' isn't in the current catalogue — …` | `backend/app/core/visibility.py:172`, `backend/app/core/visibility.py:176` |
| No value picked | `Pick at least one <label> value, or reset it to all values.` | `backend/app/core/visibility.py:177`, `backend/app/core/visibility.py:178` |
| All values ticked | Counts as no restriction and is not stored | `backend/app/core/visibility.py:179` |
| Table or column not in the catalogue | `Table '<t>' of '<label>' …` or `Column '<c>' of '<table label>' …` | `backend/app/core/visibility.py:187`, `backend/app/core/visibility.py:192` |
| Section hidden while its default value is not allowed | `<Section> can't be hidden while <Dropdown> leaves out <Value>: the form could never be submitted. Show the section, or allow <Value>.` | `backend/app/core/visibility.py:198`, `backend/app/core/visibility.py:202` |
| Non-admin changes a role they hold or an everyone role | 403 `You can't change the visibility of a role you hold yourself or of a role that applies to everyone — ask an admin.` | `backend/app/modules/main/routes/roles.py:204`, `backend/app/modules/main/routes/roles.py:223` |

The route compares old and new rules after cleaning the old ones, so an unchanged save of a role with a stale rule is not refused (`backend/app/modules/main/routes/roles.py:212`, `backend/app/modules/main/routes/roles.py:216`).

### 3.3 Combining several roles

Only roles that open the key, that is, whose expanded grants contain `<module>:<tab[.feature]>:view`, count (`backend/app/core/visibility.py:22`, `backend/app/core/visibility.py:226`, `backend/app/core/visibility.py:232`, `backend/app/core/visibility.py:240`). The role set is the user's assigned active roles inside their validity window plus every active "applies to everyone" role (`backend/app/core/visibility.py:210`, `backend/app/core/visibility.py:217`, `backend/app/core/visibility.py:221`). `_resolve_key` combines them (`backend/app/core/visibility.py:245`):

| Part | Rule | Source |
|---|---|---|
| No relevant role, or any relevant role with no rule | No restriction | `backend/app/core/visibility.py:248` |
| Hidden sections | Hidden only if every relevant role hides it; locked sections are never hidden | `backend/app/core/visibility.py:251`, `backend/app/core/visibility.py:252` |
| Dropdown | Restricted only if every relevant role restricts it; the allowed values are the union of what the roles allow; roles add access, never take it away | `backend/app/core/visibility.py:256`, `backend/app/core/visibility.py:260` |
| Stale values | If the union leaves no existing value, the dropdown allows nothing (fail closed) and an error is logged once | `backend/app/core/visibility.py:261`, `backend/app/core/visibility.py:265` |
| Columns | Hidden only if every relevant role hides the column | `backend/app/core/visibility.py:272` |

`effective(user)` returns the restrictions for the user, `{}` for an admin and for a Director (`is_partner`; the code comments still say "Partner"), cached on the user instance under a key made of each role's id, permissions and visibility rules (`backend/app/core/visibility.py:280`, `backend/app/core/visibility.py:289`, `backend/app/core/visibility.py:292`, `backend/app/core/visibility.py:295`). `/auth/me` returns it as `visibility` (`backend/app/modules/main/routes/auth.py:909`).

### 3.4 What is enforced

| Element | Enforcement | Source |
|---|---|---|
| Dropdown values | Server and screen: a value outside the allowed set is refused with 422 | `backend/app/core/visibility.py:28`, `backend/app/core/visibility.py:371` |
| Sections | On screen only; they hold optional data the other screens already carry | `backend/app/core/visibility.py:29`, `backend/app/core/visibility.py:31` |
| Columns | On screen only | `backend/app/core/visibility.py:30` |

Server helpers: `allowed_values`, `section_hidden`, `filter_options`, `ensure_option_given` and `ensure_option_allowed` (`backend/app/core/visibility.py:308`, `backend/app/core/visibility.py:314`, `backend/app/core/visibility.py:318`, `backend/app/core/visibility.py:357`, `backend/app/core/visibility.py:371`).

| Check | Message (status 422) | Source |
|---|---|---|
| Empty value while the role restricts the dropdown | `Pick a <label> — your role allows: <labels>.` | `backend/app/core/visibility.py:368` |
| Value outside the allowed set | `<Label> '<value label>' isn't available to your role — you can pick: <labels>. Ask an admin to widen it in Organization › Role & Permissions › <Module> › <Tab>[ › <Feature>] › Visibility.` | `backend/app/core/visibility.py:388`, `backend/app/core/visibility.py:391`, `backend/app/core/visibility.py:333` |
| Non-string value | `<Label> must be one of: <labels>.` | `backend/app/core/visibility.py:383` |
| Stored values no longer exist | `Your role's <label> visibility points at values that no longer exist — ask an admin to open the role and save its Visibility again.` | `backend/app/core/visibility.py:340`, `backend/app/core/visibility.py:343` |

An empty value is the caller's own validation, unless `ensure_option_given` is used (`backend/app/core/visibility.py:371`, `backend/app/core/visibility.py:373`). A dropdown or key that no code registered is logged once and the check is skipped, so a coding slip never becomes a 500 (`backend/app/core/visibility.py:347`, `backend/app/core/visibility.py:352`, `backend/app/core/visibility.py:354`). Routes that call it include CRM inquiries (priority and status), CRM organizations (organization scope), Finance vendors (GST registration type and status) and Finance payments (payment type and mode) (`backend/app/modules/crm/routes/inquiries.py:225`, `backend/app/modules/crm/routes/organizations.py:280`, `backend/app/modules/accounts/routes/vendors.py:244`, `backend/app/modules/accounts/routes/payments.py:316`).

### 3.5 The frontend

`useVisibility('<module>:<tab>')` gives screens `showSection`, `anySection`, `showColumn` and `options`; admins and screens with no rule see everything. The `options` helper returns all values when the stored rule matches nothing, so a stale rule never leaves the form without a choice; the server still enforces (`frontend/src/lib/visibility.ts:141`, `frontend/src/lib/visibility.ts:145`, `frontend/src/lib/visibility.ts:157`, `frontend/src/lib/visibility.ts:163`). Inside the role editor, "Preview & choose" opens the real screen where the administrator clicks what shows (`frontend/src/lib/visibility.ts:14`, `frontend/src/lib/visibility.ts:97`).

The editor opens from the "Visibility: <summary>" chip of a tab or feature row. The summary is "shows everything" or a list such as "1 section hidden", "<Dropdown>: n of m values" and "n column(s) hidden", per screen when the entry has several (`frontend/src/lib/visibility.ts:84`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:137`). In the dialog: sections can be ticked to hide (locked ones cannot), each dropdown has an "All values" switch and a value list, columns can be hidden per table, and Apply returns no rule when nothing is customised (`frontend/src/components/organization/VisibilityRuleDialog.tsx:14`, `frontend/src/components/organization/VisibilityRuleDialog.tsx:90`, `frontend/src/components/organization/VisibilityRuleDialog.tsx:94`, `frontend/src/components/organization/VisibilityRuleDialog.tsx:122`). A dropdown switched off "All values" starts with every value ticked (`frontend/src/components/organization/VisibilityRuleDialog.tsx:98`).

## 4. Signed record links

### 4.1 Purpose and construction

Page URLs carry a signed reference instead of the record id. The reference hides the id (XOR with a key-derived mask) and carries an HMAC tag over it; neither can be produced without `SECRET_KEY`. References are not tied to a user, so links still work when shared in Teams or email; what a person may open is still decided by permissions and data scope on every API call (`backend/app/core/record_ref.py:1`).

| Element | Detail | Source |
|---|---|---|
| Key | `HMAC-SHA256(SECRET_KEY, "record-ref/v1")` | `backend/app/core/record_ref.py:32`, `backend/app/core/record_ref.py:34` |
| Id size | 6 bytes, so ids up to 2^48 | `backend/app/core/record_ref.py:27` |
| Tag | First 8 bytes of `HMAC-SHA256(key, "id:" + id)` | `backend/app/core/record_ref.py:28`, `backend/app/core/record_ref.py:44` |
| Mask | First 6 bytes of `HMAC-SHA256(key, "mask:" + tag)` read as an integer | `backend/app/core/record_ref.py:47` |
| Encoding | `base64url(id XOR mask (6 bytes) + tag (8 bytes))` without padding; 19 characters | `backend/app/core/record_ref.py:58`, `backend/app/core/record_ref.py:59`, `backend/app/core/record_ref.py:29` |
| Cache | `_encode` is cached for up to 200,000 ids | `backend/app/core/record_ref.py:55` |

### 4.2 Decoding

`decode_ref(ref)` returns the id or `None` (`backend/app/core/record_ref.py:62`):

1. A non-string or a string that does not match `^[A-Za-z0-9_-]{19}$` gives `None` (`backend/app/core/record_ref.py:29`, `backend/app/core/record_ref.py:63`).
2. Base64 failure or a length other than 14 bytes gives `None` (`backend/app/core/record_ref.py:65`, `backend/app/core/record_ref.py:69`).
3. The id is recovered by XOR with the mask derived from the tag; the tag is recomputed and compared in constant time (`hmac.compare_digest`) (`backend/app/core/record_ref.py:73`, `backend/app/core/record_ref.py:74`).
4. Only the canonical spelling is valid: the re-encoded id must equal the input, so an edit of the spare low bits of the last base64 character is refused (`backend/app/core/record_ref.py:76`, `backend/app/core/record_ref.py:78`).

### 4.3 References in API responses

`add_refs(data)` walks decoded JSON and adds `<key>_ref` beside every integer `id` or `*_id` field that is a positive integer and not a boolean; lists of ids are not touched; an existing `_ref` key is kept (`setdefault`) (`backend/app/core/record_ref.py:81`, `backend/app/core/record_ref.py:92`, `backend/app/core/record_ref.py:95`).

`RecordRefMiddleware` applies it (`backend/app/middleware/record_refs.py:11`):

| Rule | Behaviour | Source |
|---|---|---|
| Only when asked | Requests to a path starting with `/api/` that carry the header `X-Record-Refs: 1`; everything else passes through unchanged (scripts, tests, integrations) | `backend/app/middleware/record_refs.py:8`, `backend/app/middleware/record_refs.py:16` |
| Only JSON | A response whose content type does not start with `application/json` passes through | `backend/app/middleware/record_refs.py:28`, `backend/app/middleware/record_refs.py:29` |
| Buffering | The whole JSON body is collected, rewritten, and sent with a new `content-length` | `backend/app/middleware/record_refs.py:36`, `backend/app/middleware/record_refs.py:44` |
| Bad JSON | A body that cannot be parsed is sent unchanged | `backend/app/middleware/record_refs.py:42` |
| Registration | The middleware is added to the app in `main.py` | `backend/app/main.py:563`, `backend/app/main.py:564` |

Other request-protection middleware is described in [request-protection-and-headers.md](request-protection-and-headers.md).

### 4.4 Resolving a link: `GET /api/v1/refs/{ref}`

The route needs a signed-in user and nothing else. It returns `{"id": <id>}`, or 404 with the message `This link is invalid — it was changed or copied incompletely. Open the record from its list, or ask the sender for the link again.` (`backend/app/modules/main/routes/refs.py:11`, `backend/app/modules/main/routes/refs.py:14`, `backend/app/modules/main/routes/refs.py:18`). The router is mounted under `/api/v1` (`backend/app/main.py:632`). The docstring states the position: a reference only proves the link was not edited; the record's own API still checks permission and data scope (`backend/app/modules/main/routes/refs.py:1`). The route does not check that a record with that id exists.

### 4.5 The frontend

| Helper | Behaviour | Source |
|---|---|---|
| `apiClient` header | Every request sends `X-Record-Refs: 1` | `frontend/src/lib/api.ts:25` |
| `rememberRefs(data)` | Called on every response; stores every `<key>_ref` to the number in `<key>`, to a depth of 8; clears the map above 50,000 entries | `frontend/src/lib/api.ts:68`, `frontend/src/lib/recordRef.ts:25`, `frontend/src/lib/recordRef.ts:35` |
| `refOf(row, key='id')` | Returns `row[key + '_ref']`; throws `Record link missing: the API response has no "<key>_ref" for "<key>". The request must go through apiClient (it asks the server for signed links).` when absent | `frontend/src/lib/recordRef.ts:39`, `frontend/src/lib/recordRef.ts:42` |
| `recordHref(base, row, key, extra, param='id')` | `base?id=<ref>&…` for pages that select a record in the query string | `frontend/src/lib/recordRef.ts:49` |
| `recordPath(base, row, key)` | `base/<ref>` for dynamic routes | `frontend/src/lib/recordRef.ts:57` |
| `resolveRecordRef(ref)` | Uses the remembered pair when present; else a ref that does not match the 19-character pattern throws at once; else calls `GET /refs/<ref>` and remembers the result | `frontend/src/lib/recordRef.ts:64`, `frontend/src/lib/recordRef.ts:66`, `frontend/src/lib/recordRef.ts:67`, `frontend/src/lib/recordRef.ts:68` |
| `useRecordId(ref)` | Returns `{ id, error, loading }`; `error` is `INVALID_LINK` when resolution fails; accepts a string or the first of an array | `frontend/src/lib/recordRef.ts:75`, `frontend/src/lib/recordRef.ts:76`, `frontend/src/lib/recordRef.ts:89` |
| `INVALID_LINK` | `This link is invalid — it was changed or copied incompletely. Open the record from its list, or ask the sender for the link again.` (same text as the server) | `frontend/src/lib/recordRef.ts:61` |

A page shows the failure with `InvalidRecordLink`: the heading "Invalid link", the message, and a button "← <list label>" (default "Back to list") (`frontend/src/components/erp/InvalidRecordLink.tsx:8`, `frontend/src/components/erp/InvalidRecordLink.tsx:12`, `frontend/src/components/erp/InvalidRecordLink.tsx:14`). The role pages are one example: the list builds the link with `recordPath('/dashboard/organization/roles', r)` and the detail page resolves it with `useRecordId`, showing "Back to roles" on failure (`frontend/src/app/dashboard/organization/roles/page.tsx:98`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:41`, `frontend/src/app/dashboard/organization/roles/[id]/page.tsx:139`).

## 5. Rules and limits

| Rule | Behaviour | Source |
|---|---|---|
| Unset data scope | Default in code `assigned` | `backend/app/core/config.py:63` |
| Edit scope clamp | Never wider than View | `backend/app/core/data_scope.py:124` |
| Personal data-scope override | Beats all roles for the module key | `backend/app/core/data_scope.py:135` |
| Approvers | For models registered with an `entity_type`, see every record they approve or decided, whatever the scope | `backend/app/core/data_scope.py:222` |
| Visibility dropdown | Enforced on the server | `backend/app/core/visibility.py:28` |
| Visibility sections and columns | Screen only | `backend/app/core/visibility.py:29` |
| Admin and Director (`is_partner`) | Never restricted by visibility | `backend/app/core/visibility.py:289` |
| Link | Valid only while the same `SECRET_KEY` is configured, because key, mask and tag derive from it | `backend/app/core/record_ref.py:34`, `backend/app/core/record_ref.py:40` |

## 6. Not built or switched off

- A personal Edit-scope override cannot be set from the portal (observation 3).
- Department and plant Edit scopes are not resolved in the browser; the server decides (section 2.9).
- References are not bound to a user; there is no expiry in the code read (`backend/app/core/record_ref.py:8`).

## 7. Code observations

1. The data scope and the assign-to rules do not apply access validity windows, while permissions and visibility do: `_scope_for` selects roles with `r.is_active` only, and `visibility._roles_of` drops roles listed by `inactive_access` (`backend/app/core/data_scope.py:141`, `backend/app/core/visibility.py:216`, `backend/app/core/visibility.py:217`). A role outside its validity window therefore gives no permission but can still set the data scope of a module another role opens. Role notification subscriptions ignore validity windows in the same way (`backend/app/core/notification_events.py:119`, `backend/app/core/notification_events.py:227`).
2. Only roles are counted in `_scope_for`, never a user's extra grants: a user who reaches a module only through extra grants gets `default_scope()`. A role counts toward a module's scope only if its grants contain an id that starts with `<module>:`. A role that stores a scope for a module it does not open is ignored for that module (`backend/app/core/data_scope.py:148`).
3. `validate_scopes` on a role accepts the key `<module>:edit`, and `_scope_for` would read the same key from a personal override, but `PUT /users/{id}/data-scopes` accepts only module keys, so a personal Edit override cannot be created (`backend/app/modules/main/routes/roles.py:172`, `backend/app/core/data_scope.py:135`, `backend/app/modules/main/routes/users.py:376`).
4. The visibility module docstring says admins, Azure admins and Partners are never restricted (the people the screens call Directors); the function tests `is_admin_user` and `is_partner` (`backend/app/core/visibility.py:284`, `backend/app/core/visibility.py:289`).
5. For a shared registration the View filter is skipped, so any person who can open the module sees every record of the model, for example every CRM customer organization (`backend/app/core/data_scope.py:212`, `backend/app/modules/crm/access.py:90`).
6. `GET /refs/{ref}` decodes any validly signed reference for any signed-in user, without checking that the record exists or that the person may open it; protection rests on the record's own endpoint (`backend/app/modules/main/routes/refs.py:14`, `backend/app/modules/main/routes/refs.py:23`).
7. The record-reference middleware buffers the whole JSON response of every request that sends the header, which the portal frontend always does (`backend/app/middleware/record_refs.py:36`, `frontend/src/lib/api.ts:25`).
8. In the browser `canChangeRecord` treats department and wider Edit scopes as allowed without checking the record, so the button can show for a record the server then refuses (`frontend/src/lib/permissions.ts:99`).

## 8. Open questions

1. The live value of `DEFAULT_DATA_SCOPE` is an environment setting; the code default is `assigned`. The live value is not known from the code.
2. Whether data scope should respect validity windows (observation 1) is not decided in the code.
3. Whether the personal Edit-scope override is meant to be settable (observation 3) is not stated.
4. Whether signed links should expire or be bound to the person is not decided; the code has neither.
