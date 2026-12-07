---
doc_id: ERP-MOD-SEC-005
title: Security and Roles - Feature-level permissions
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, role managers, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/core/permission_registry.py, backend/app/core/permissions.py, backend/app/core/features/, backend/app/core/assignee_rules.py, backend/app/core/reporting/features.py, backend/app/modules/p2p/pricing.py, backend/app/modules/design/features.py, backend/app/modules/crm/routes/inquiries.py, backend/app/modules/p2p/routes/p2p_requests.py, backend/app/modules/main/routes/roles.py, frontend/src/components/organization/PermissionMatrixEditor.tsx, frontend/src/lib/permissions.ts, frontend/src/app/dashboard/p2p/page.tsx
---

# Security and Roles - Feature-level permissions

A feature is the third level of the permission model: module, tab, feature. This document describes how features are declared, how a role gets them (including inheritance from the tab until a role is customised), the kinds of feature, how routes and screens consume them, and how the role editor shows them. The first two levels and the evaluation of a check are in [role-model-and-permissions.md](role-model-and-permissions.md). Data scope, visibility rules and signed links are in [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md). The full list of features is the generated [permission catalogue](../../03-reference/permissions.md); it is not copied here.

## 1. Definition

A tab is a navigation page. A feature is something inside it that a role may or may not get: a sub-tab of a record page, a block of a page, one specific action, or a sensitive switch such as prices (`backend/app/core/permission_registry.py:317`). The id is `module:tab.feature:action`, for example `crm:inquiries_tenders.quotations:create` (`backend/app/core/permission_registry.py:322`, `backend/app/core/permission_registry.py:447`). A popup needs no entry of its own: it opens from an action, so the action's feature grant gates it (`backend/app/core/permission_registry.py:324`).

## 2. Declaring features

| Element | Behaviour | Source |
|---|---|---|
| `_feature(key, label, kind, inherit, hint)` | Returns the tuple. `kind` must be one of the feature kinds; every key of `inherit` must be a known action | `backend/app/core/permission_registry.py:344`, `backend/app/core/permission_registry.py:352`, `backend/app/core/permission_registry.py:353` |
| `register_features(module, tab, *features)` | Stores the features of one tab and rebuilds the registry; called at import time | `backend/app/core/permission_registry.py:382` |
| `_attach_features()` | For each feature builds `{label, kind, hint, actions, inherit}` under `MODULES[module]["features"][tab][key]`; asserts the tab exists | `backend/app/core/permission_registry.py:362`, `backend/app/core/permission_registry.py:368`, `backend/app/core/permission_registry.py:371` |
| One file per module | `core/features/__init__.py` imports every module file of the package; `permission_registry` imports the package last | `backend/app/core/features/__init__.py:7`, `backend/app/core/permission_registry.py:919` |
| Feature actions | `actions` is the registry action list restricted to the keys of `inherit`, so a feature has only the actions it declares | `backend/app/core/permission_registry.py:373` |
| Valid feature grant | `is_valid_grant` accepts `module:tab.feature:action` when the feature declares the action, and the marker `module:tab.*:none` when the tab has features | `backend/app/core/permission_registry.py:490`, `backend/app/core/permission_registry.py:494`, `backend/app/core/permission_registry.py:497` |
| Retired features | `RETIRED_GRANT_PREFIXES` lists retired tabs and features; stored ids are dropped on save | `backend/app/core/permission_registry.py:522`, `backend/app/core/permission_registry.py:629` |

Feature files exist for these modules: accounts (`accounts.py`, `accounts_b.py`), crm, design, electrical, erp, hr, hydraulic, maintenance, organization, p2p, production, products, projects, quality, rnd, store (`backend/app/core/features/`). Note that the `crm` module's Products tab features sit in `products.py` and register against `crm` (`backend/app/core/features/products.py:11`).

### 2.1 Kinds of feature

| Kind | Label in the editor | Meaning | Source |
|---|---|---|---|
| `subtab` | Sub-tab | A tab inside a record page | `backend/app/core/permission_registry.py:336` |
| `section` | Section | A block of a page or record | `backend/app/core/permission_registry.py:337` |
| `action` | Action | One button or operation | `backend/app/core/permission_registry.py:338` |
| `sensitive` | Sensitive data | Prices, costs, margins; the editor draws the label in red | `backend/app/core/permission_registry.py:339`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:387` |
| `picker` | Assign-to rule | Carries only the "Assign to" rule of a picker (owner, lead, approver) | `backend/app/core/permission_registry.py:340` |

### 2.2 Declared shape

Examples read from the files: the Roles tab declares the features `members`, `extra_permissions`, `data_access` and `notifications`, with `view` inheriting `view` and `edit` inheriting `edit` (`backend/app/core/features/organization.py:53`, `backend/app/core/features/organization.py:55`). The Quotations feature of CRM declares `create` and `edit` and `submit` inheriting the tab's `edit`, `delete` inheriting `delete`, `approve` inheriting `approve`, `reject` inheriting `reject` and `print` inheriting `print` (`backend/app/core/features/crm.py:32`, `backend/app/core/features/crm.py:33`, `backend/app/core/features/crm.py:34`). The Organization Info tab's `documents` feature maps feature `create` and `delete` to the tab's `edit`, and `export` to `view` (`backend/app/core/features/organization.py:21`).

## 3. Inheritance and customisation

The rule is stated in the registry: each feature action names the tab action that guarded it before features existed (`inherit`). Until a role is customised for that tab, the feature follows the tab. A role is customised for a tab when its grant list holds at least one `module:tab.<feature>:…` id for it. Once customised, only that role's explicit feature ids count for that tab (deny by default). Inheritance is worked out per role and per grant list, so customising one role never changes what another role inherits (`backend/app/core/permission_registry.py:327`, `backend/app/core/permission_registry.py:333`).

### 3.1 Resolution

`expand_grants` (`backend/app/core/permission_registry.py:671`) resolves one grant list:

1. A feature id marks `(module, tab)` as customised and adds the feature id, the feature's `view` and the tab's `view` (`backend/app/core/permission_registry.py:702`, `backend/app/core/permission_registry.py:708`).
2. A module wildcard adds every feature action except those with an `inherit` of `None` and except tabs in `EXPLICIT_ONLY_TABS` (`backend/app/core/permission_registry.py:696`, `backend/app/core/permission_registry.py:701`).
3. For every tab that is not customised in this list and whose tab `view` is held, each feature action whose `inherit` names a tab action in the list is added, with the feature's `view` (`backend/app/core/permission_registry.py:713`, `backend/app/core/permission_registry.py:721`).
4. `expand_grant_sources` unites the expansion of each list, so inheritance is per list (`backend/app/core/permission_registry.py:726`).

Consequence: a role holding `crm:inquiries_tenders:edit` and nothing under `crm:inquiries_tenders.*` creates quotations. The moment the role holds any `crm:inquiries_tenders.<feature>:…` id, Quotations create is available only if `crm:inquiries_tenders.quotations:create` is itself in the list.

### 3.2 Explicit-only feature actions

An `inherit` value of `None` makes the action explicit-only: never inherited from the tab and never granted by a module wildcard or by the presets No access, View only, Contributor, Full access. Only ticking it on a role or as an extra grant gives it (`backend/app/core/permission_registry.py:344`, `backend/app/core/permission_registry.py:347`). Explicit-only entries found in the feature files:

| Feature id (without module wildcard coverage) | Action | Purpose in the hint | Source |
|---|---|---|---|
| `crm:sales_library.confidential` | view | See folders marked Confidential in the Knowledge Hub | `backend/app/core/features/crm.py:88`, `backend/app/core/features/crm.py:91` |
| `p2p:purchase_requisitions.all_requisitions` | view | The All segment: every requisition the data access allows | `backend/app/core/features/p2p.py:29` |
| `p2p:purchase_requisitions.all_lines` | view, edit | See and work every purchaser's lines | `backend/app/core/features/p2p.py:44` |
| `p2p:purchase_orders.accounts_desk` | view, edit | "Accounts: make the PO": this person is an Accounts user, so vendors a purchaser sends to Accounts come to them and they upload the Tally PO; an admin is not an Accounts user by being admin | `backend/app/core/features/p2p.py:107` |
| `p2p:purchase_orders.documents` | view | Vendor papers sent to Accounts (identity and bank papers) | `backend/app/core/features/p2p.py:100` |
| `rnd:requirements.review` | approve | Review (accept) | `backend/app/core/features/rnd.py:41` |
| `rnd:requirements.offer_team` | view, create | Technical Offer team (every requirement) | `backend/app/core/features/rnd.py:50` |
| `rnd:tasks.analytics` | view | All R&D tasks and analytics | `backend/app/core/features/rnd.py:88` |
| `<module>:reports.management` | view | People and performance figures (declared through `management_feature` for the CRM and Service Reports tabs only) | `backend/app/core/reporting/features.py:5`, `backend/app/core/features/crm.py:84`, `backend/app/core/features/erp.py:52` |

The R&D features sit on the Requirements tab (review, offer_team) and on the R&D Tasks tab (analytics, registered only if that tab is declared) (`backend/app/core/features/rnd.py:21`, `backend/app/core/features/rnd.py:84`). Procurement Purchase Desk is a whole tab that wildcards skip (`backend/app/core/permission_registry.py:423`).

### 3.3 The "customised, none" marker

A role may be customised for a tab and hold none of its features. The marker `module:tab.*:none` records that, so the features stop following the tab. It is valid only when the tab has features (`backend/app/core/permission_registry.py:490`, `backend/app/core/permission_registry.py:494`). The editor writes it when the last feature id of a customised tab is unticked, and removes it as soon as a feature id exists again (`frontend/src/components/organization/PermissionMatrixEditor.tsx:204`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:206`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:208`).

### 3.4 Implied ticks

Any action on a feature implies the feature's `view`, the tab's `view`, and (through the tab) the module (`backend/app/core/permission_registry.py:706`, `backend/app/core/permission_registry.py:710`). The editor mirrors this when ticking: a feature tick adds `module:tab.feature:view` and `module:tab:view` (`frontend/src/components/organization/PermissionMatrixEditor.tsx:195`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:199`).

## 4. Feature inventory by module

The exact features, their kinds, actions and hints are in the generated [permission catalogue](../../03-reference/permissions.md). The table maps each module to its declaring file and records the kinds the file uses; it does not restate the list.

| Module | File | Notable feature kinds in the file | Source |
|---|---|---|---|
| Organization | `organization.py` | sub-tabs of Company Info, Branches, Users, Roles; actions of Workflows (Preview and check, Reset to default, Change history) | `backend/app/core/features/organization.py:8`, `backend/app/core/features/organization.py:70` |
| CRM | `crm.py`, `products.py` | Quotations, Documents, Technical Offers, Follow-ups, Timeline, Send TOR, Move pipeline stage, two pickers, Prices and margins (sensitive) | `backend/app/core/features/crm.py:30` |
| Procurement | `p2p.py` | segments, purchaser assignment (feature key `buyer`, label "Assign purchaser"), the Accounts desk, close, attachments, history, per-tab Prices switches | `backend/app/core/features/p2p.py:23` |
| Design | `design.py` | check and release, revisions, files, ECR and ECN actions, Cost impact (sensitive), pickers | `backend/app/core/features/design.py:36` |
| Store | `store.py` | items, stock, issues, adjustments, transfers, GRN; Stock value and rates (sensitive) | `backend/app/core/features/store.py:13`, `backend/app/core/features/store.py:21` |
| Finance | `accounts.py`, `accounts_b.py` | proof documents, payments, vendors, reconciliation, guarantees, assets, GST, costing, planning | `backend/app/core/features/accounts.py:27`, `backend/app/core/features/accounts_b.py:19` |
| CRM Organizations, Products, Knowledge Hub, Reports | `crm.py`, `products.py` | Organizations: Contacts, Inquiries and Tenders tabs, Audit trail; Products: Technical specifications, Prices and sales values (sensitive), Pricing; Knowledge Hub: Confidential folders (explicit-only); Reports: People and performance (explicit-only) | `backend/app/core/features/crm.py:14`, `backend/app/core/features/crm.py:88`, `backend/app/core/features/products.py:13`, `backend/app/core/features/products.py:16`, `backend/app/core/features/products.py:19` |
| Other modules | `electrical.py`, `erp.py`, `hr.py`, `hydraulic.py`, `maintenance.py`, `production.py`, `projects.py`, `quality.py`, `rnd.py` | costs (sensitive), statutory IDs (sensitive in HR), record sections and actions | `backend/app/core/features/hr.py:20`, `backend/app/core/features/production.py:35` |

## 5. Sections and the price switch

Sensitive features switch money and personal data off for a role. The "sensitive" features found in the files are: CRM Prices and margins, Design Cost impact of changes, Electrical BOM costs, Service Charges costs and billing amounts, HR Statutory IDs (PAN, Aadhaar, UAN, ESIC), CRM and Service Reports People and performance (`crm:reports.management`, `erp:reports.management`; `backend/app/core/reporting/features.py:10`, `backend/app/core/features/crm.py:84`, `backend/app/core/features/erp.py:52`), Hydraulic Prices and costs, Maintenance costs, Procurement Prices on several tabs, Production costs on several tabs, Products Prices and sales values, Quality costs on several tabs, R&D Budget and costs and Store Stock value and rates (`backend/app/core/features/crm.py:71`, `backend/app/core/features/design.py:95`, `backend/app/core/features/electrical.py:49`, `backend/app/core/features/erp.py:36`, `backend/app/core/features/hr.py:20`, `backend/app/core/features/hydraulic.py:50`, `backend/app/core/features/maintenance.py:40`, `backend/app/core/features/p2p.py:53`, `backend/app/core/features/production.py:35`, `backend/app/core/features/products.py:16`, `backend/app/core/features/quality.py:22`, `backend/app/core/features/rnd.py:69`, `backend/app/core/features/store.py:21`).

### 5.1 Procurement prices as the worked example

Each Procurement tab that shows money has its own "Prices & rates" feature, because a feature belongs to one tab and one module-wide switch would have to inherit from one tab's View (`backend/app/core/features/p2p.py:9`). The tabs are Purchase Requisitions ("Prices & PO values"), R.F.Q, Purchase Orders and Vendors (`backend/app/core/features/p2p.py:53`, `backend/app/core/features/p2p.py:71`, `backend/app/core/features/p2p.py:103`, `backend/app/core/features/p2p.py:122`). The hint reads: "Unit prices, tax, line totals and order values. Off = those figures are blanked on screen and in the API. Holders of Edit on this tab always see them (they enter the rates)." (`backend/app/core/features/p2p.py:20`).

`modules/p2p/pricing.py` applies it:

| Function | Behaviour | Source |
|---|---|---|
| `sees_prices(user, tab)` | True when the user lacks View on the tab (a lookup caller keeps prices); true with feature `prices` View; true for Edit on rfq, purchase_orders or vendors | `backend/app/modules/p2p/pricing.py:41`, `backend/app/modules/p2p/pricing.py:46`, `backend/app/modules/p2p/pricing.py:48`, `backend/app/modules/p2p/pricing.py:50` |
| `sees_prices_strict` | Fail-closed: View on the tab and the switch, or Edit on an editor tab | `backend/app/modules/p2p/pricing.py:54` |
| `strip_prices(obj, fields)` | Sets every named money field to `None` in pydantic models, dicts and lists, in place; non-nullable model fields are left alone; PO amendment `old` and `new` are blanked when the changed field is a price | `backend/app/modules/p2p/pricing.py:73`, `backend/app/modules/p2p/pricing.py:85`, `backend/app/modules/p2p/pricing.py:93` |
| `mask_for(user, tab, obj, extra_fields)` | Returns `obj` unchanged when the user sees prices, else the blanked object | `backend/app/modules/p2p/pricing.py:100` |

`PRICE_FIELDS` is a fixed set of money field names (for example `unit_price`, `line_total`, `po_value`, `tax_amount`) and `LANDED_COST_FIELDS` adds the landed-cost fields (`backend/app/modules/p2p/pricing.py:19`, `backend/app/modules/p2p/pricing.py:31`). The blanking changes the response only, never the database (`backend/app/modules/p2p/pricing.py:1`). The requisition route applies it with `mask_for` (`backend/app/modules/p2p/routes/p2p_requests.py:383`).

For CRM, the Prices and margins feature covers quotation prices, discounts and totals, an inquiry's Expected Value and a tender's Tender or Contract Value on screen, in exports and in revision history. People who can create, edit or approve quotations still see quotation prices; without the switch, quotation PDF and Word cannot be opened. The CRM Dashboard pipeline values are not covered (`backend/app/core/features/crm.py:71`).

## 6. How routes consume features

| Helper | Use | Source |
|---|---|---|
| `require_feature_action(module, tab, feature, action)` | Route dependency | `backend/app/core/permissions.py:99` |
| `ensure_feature_action(user, module, tab, feature, action)` | Inline check, for rules that depend on the record | `backend/app/core/permissions.py:111` |
| `can_feature(user, module, tab, feature, action)` | Boolean test used in business logic | `backend/app/core/permission_registry.py:774` |

`can_feature` calls `has_grant` on the feature id. If the feature or action is not declared it logs an error "Permission check on undeclared feature … — declare it in app/core/features/<module>.py" and the check then denies everyone but admins, because the id is in nobody's set (`backend/app/core/permission_registry.py:779`, `backend/app/core/permission_registry.py:782`, `backend/app/core/permission_registry.py:785`). The 403 text is `You don't have '<Action>' permission on <Module> › <Tab> › <Feature label>. <GRANT_HINT>` with the permission key `module:tab.feature:action` (`backend/app/core/permissions.py:115`, `backend/app/core/permissions.py:118`).

Examples:

- CRM inquiry routes require the Timeline feature View, Send TOR Create, Stage Edit and Follow-ups Print (`backend/app/modules/crm/routes/inquiries.py:348`, `backend/app/modules/crm/routes/inquiries.py:458`, `backend/app/modules/crm/routes/inquiries.py:557`, `backend/app/modules/crm/routes/inquiries.py:698`, `backend/app/modules/crm/routes/inquiries.py:790`).
- The role routes require the Roles-tab features `data_access`, `notifications` and `members` (`backend/app/modules/main/routes/roles.py:322`, `backend/app/modules/main/routes/roles.py:324`, `backend/app/modules/main/routes/roles.py:497`).
- Procurement: whether a person may open any requisition in the data scope depends on Purchase Desk or View on the All segment feature (`backend/app/modules/p2p/routes/p2p_requests.py:210`, `backend/app/modules/p2p/routes/p2p_requests.py:213`). The Purchase Desk grant is a data-scope right only and never gates a tab, page or button (`backend/app/modules/p2p/routes/p2p_requests.py:203`).
- Record-level rules stay on top of features (named approvers, the Store Manager of a requisition, requester-only uploads, the data scope) (`backend/app/core/features/p2p.py:5`).

### 6.1 Design: a gate only for holders of the tab

Design maps the allowed actions of a record to a feature action (`ACTION_FEATURES`). The feature gate applies only to a user who holds the tab's View (`gated`); a person without the tab (a change-board voter, an ECN acknowledger, a named checker reaching a record from a notification) keeps the earlier behaviour, where only the record-level rules apply (`backend/app/modules/design/features.py:1`, `backend/app/modules/design/features.py:88`, `backend/app/modules/design/features.py:93`, `backend/app/modules/design/features.py:109`). Most Design feature actions inherit the tab's `view`, so a role with View and no customisation holds them and the record-level rules decide (`backend/app/core/features/design.py:5`, `backend/app/core/features/design.py:85`).

## 7. How screens consume features

The frontend hides what the server would refuse. `canFeature(user, module, tab, feature, action)` is `can` with the tab key `tab.feature` and reads `user.permissions`, which the server sends already resolved with inheritance (`frontend/src/lib/permissions.ts:34`, `backend/app/modules/main/routes/auth.py:906`). The Procurement list shows its segments on feature ticks: `canApprove` (PR approver flag plus the `approvals` View feature) gives the segments Waiting for me and Approved by me; `canMine` (`my_requisitions` View) gives Mine, Approved and Rejected; All needs `all_requisitions` View (`frontend/src/app/dashboard/p2p/page.tsx:66`, `frontend/src/app/dashboard/p2p/page.tsx:67`, `frontend/src/app/dashboard/p2p/page.tsx:68`). The role detail page uses `canFeature` for the Data access, Notifications and Users tabs (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:257`).

## 8. Assign-to rules on picker features

A feature may carry an assign-to rule: who the holder may pick in an "Assign to" field. The rule is stored per role under `<module>:<tab>.<feature>` (`backend/app/modules/main/models/role.py:42`). Modules declare their pickers with `register_pickers(module, tab, (feature, label, hint), …)`; the feature must exist (`backend/app/core/assignee_rules.py:28`, `backend/app/core/assignee_rules.py:31`). Example: `register_pickers("crm", "inquiries_tenders", ("bd_owner", …), ("sales_engineer", …))` and the Procurement `buyer` picker (`backend/app/core/features/crm.py:79`, `backend/app/core/features/p2p.py:128`).

| Mode | Meaning | Source |
|---|---|---|
| `self` | Only themselves | `backend/app/core/assignee_rules.py:9`, `backend/app/core/assignee_rules.py:114` |
| `team` | Themselves and everyone reporting to them at any depth (follows `reporting_manager_id`) | `backend/app/core/assignee_rules.py:10`, `backend/app/core/assignee_rules.py:90`, `backend/app/core/assignee_rules.py:116` |
| `department` | People of their own department (matched by `department_id`) | `backend/app/core/assignee_rules.py:11`, `backend/app/core/assignee_rules.py:118` |
| `custom` | Selected departments, roles and people | `backend/app/core/assignee_rules.py:12`, `backend/app/core/assignee_rules.py:122` |

Evaluation: an admin is never restricted; only roles that open the picker's feature (hold its `view`) count; if no role counts, or any counted role has no rule, there is no restriction; otherwise the person may pick anyone any counted role allows (`backend/app/core/assignee_rules.py:100`, `backend/app/core/assignee_rules.py:106`, `backend/app/core/assignee_rules.py:109`). `clean_rules` refuses an unknown key (`'<key>' isn't an assign-to field that takes a rule — reload the page to get the current matrix.`), a mode outside the four (`Assign-to rule must be one of: <labels>.`) and a custom rule with nothing picked (`'<label>' is set to selected departments / roles / people but none are picked — pick at least one, or choose another option.`) (`backend/app/core/assignee_rules.py:48`, `backend/app/core/assignee_rules.py:56`, `backend/app/core/assignee_rules.py:59`, `backend/app/core/assignee_rules.py:65`). The server check is `ensure_allowed`: 403 `Your role doesn't let you assign this to <name>. Pick someone from the list, or ask an admin to widen '<label>' for your role (Organization › Role & Permissions › the feature's row).` (`backend/app/core/assignee_rules.py:147`, `backend/app/core/assignee_rules.py:153`). In `department` mode a user with no `department_id` gets only themselves; `custom` mode does not add the actor (`backend/app/core/assignee_rules.py:118`, `backend/app/core/assignee_rules.py:122`). `GET /assignee-rules/allowed` returns 404 `'<key>' isn't an assign-to field that takes a rule — reload the page.` for an unknown key (`backend/app/core/assignee_rules.py:136`). Screens fed by a generic user list ask `GET /assignee-rules/allowed?key=` and filter (`backend/app/modules/main/routes/assignee_rules.py:15`, `frontend/src/hooks/useAssigneeFilter.ts:18`). The rule is edited from the "Assign to" chip on the feature row (`frontend/src/components/organization/PermissionMatrixEditor.tsx:390`).

## 9. The role editor for features

In the Permission matrix every tab row that has features shows a button "▸ n feature(s)" (with " · customised" when the role is customised for the tab); it opens one row per feature under the tab, with a pill of the feature kind and the hint as a tooltip (`frontend/src/components/organization/PermissionMatrixEditor.tsx:343`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:347`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:385`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:387`).

| Element | Text or behaviour | Source |
|---|---|---|
| Not customised header | "Following the tab: each feature gets the tab action shown on hover. Tick or untick one to customise." | `frontend/src/components/organization/PermissionMatrixEditor.tsx:379` |
| Customised header | "Customised for this role — only the ticks below count." with the button "Reset to follow the tab" | `frontend/src/components/organization/PermissionMatrixEditor.tsx:378` |
| Customised badge on the tab | "customised — features no longer follow the tab automatically" with a tooltip that ticking a tab action also ticks the features that follow that action, and that unticking does not untick features | `frontend/src/components/organization/PermissionMatrixEditor.tsx:350`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:352` |
| Cell tooltips | "Follows the tab's <Action>" when not customised; "Given only when ticked — no preset or tab gives it" for an explicit-only action | `frontend/src/components/organization/PermissionMatrixEditor.tsx:408` |
| Follows-tab cells | Drawn faded while the tab is uncustomised | `frontend/src/components/organization/PermissionMatrixEditor.tsx:406`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:411` |
| Ticking a feature | Turns the module's wildcards into ids; the tab becomes customised with its current values (`concretize` with the feature tab) | `frontend/src/components/organization/PermissionMatrixEditor.tsx:163`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:184` |
| Ticking a tab action on a customised tab | Also ticks the features whose `inherit` is that action (and View when new) | `frontend/src/components/organization/PermissionMatrixEditor.tsx:202`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:214` |
| Reset to follow the tab | Removes every `module:tab.…` id | `frontend/src/components/organization/PermissionMatrixEditor.tsx:229` |
| Visibility chip | "Visibility: <summary>" on a tab or feature that has a visibility catalogue entry; see [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md) | `frontend/src/components/organization/PermissionMatrixEditor.tsx:137` |

The presets (No access, View only, Contributor, Full access) write module wildcards, so they never grant an explicit-only feature action and never touch a customised tab's explicit ids beyond replacing the module's grants (`frontend/src/components/organization/PermissionMatrixEditor.tsx:98`, `frontend/src/components/organization/PermissionMatrixEditor.tsx:246`). The module badge counts tab and feature ids together (`frontend/src/components/organization/PermissionMatrixEditor.tsx:281`).

## 10. Not built or switched off

- No role-independent feature switches exist: a feature is always evaluated per role (`backend/app/core/permission_registry.py:332`).
- The Design feature gate is skipped for people without the tab (section 6.1).

## 11. Code observations

1. The editor mirrors the backend inheritance algorithm in TypeScript. Backend and frontend must be changed together; the frontend copy only decides what the editor shows (`frontend/src/components/organization/PermissionMatrixEditor.tsx:47`, `backend/app/core/permission_registry.py:671`).
2. Customisation is silent: unticking a tab action on a customised tab does not untick the features that followed it, as the editor's own tooltip says (`frontend/src/components/organization/PermissionMatrixEditor.tsx:352`).
3. In Design, features such as `ecr_decision` approve inherit the tab's `view`, so an uncustomised role that can view the Changes tab holds the feature action; the restriction to the Design head is a record-level rule, not a grant (`backend/app/core/features/design.py:85`, `backend/app/core/features/design.py:86`).
4. A permission check on an undeclared feature is logged as an error and denies everyone except admins instead of raising at start-up (`backend/app/core/permission_registry.py:779`). Design's own helper `_declared` raises a `RuntimeError` for an undeclared id (`backend/app/modules/design/features.py:79`).
5. The `sees_prices` function returns True for a user who does not hold the tab's View, so a caller that reaches prices through another tab is not governed by the switch; `sees_prices_strict` exists for cross-tab lookups (`backend/app/modules/p2p/pricing.py:41`, `backend/app/modules/p2p/pricing.py:54`).

## 12. Open questions

1. Which roles in the live database are customised for which tabs is not shown by the code and is not stated here.
2. Whether Design feature actions that inherit `view` (observation 3) are meant to stay that way is a decision for the owner.
