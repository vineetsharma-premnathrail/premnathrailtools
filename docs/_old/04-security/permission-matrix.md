---
doc_id: ERP-SEC-005
title: Permission matrix: model and how to read it
category: Security
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, developers, auditors
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Permission matrix: model and how to read it

## 1. Purpose
This document explains how access is decided in the portal and how to read the Permission Matrix (Organization > Role & Permissions). It does **not** repeat the list of permissions. The full, generated catalogue is [Permission catalogue](../12-reference/permissions.md); it changes whenever a screen is added, so read it there.

The earlier version of this document (2026-08-31) described a model of `assigned_apps` plus eight ERP-only permissions. That model has been replaced; nothing in that description applies any more.

## 2. The model in one page
```mermaid
flowchart TD
  U[User] --> R[Roles: active ones + default role]
  U --> X[Extra grants, with optional valid-from / valid-to]
  R --> T[Ticks: module > tab > feature > action]
  X --> T
  T --> Z{Does the tick exist?}
  Z -- no --> D[403 with the permission id and a plain hint]
  Z -- yes --> S[Data scope: which records?]
  S --> E[Edit scope: which records may be changed?]
  E --> A[Action allowed; approvals still go through the approval engine]
```
*Figure 1: how a request is judged. Table equivalent below.*

| Step | Question | Answer comes from |
|---|---|---|
| 1 | Is the person admin? | `role = admin`: every permission is held (admin is the firefighter account and is reported separately in risk checks) |
| 2 | Is there a tick for this action? | Union of active roles, default role and extra grants; time-boxed items count only inside their dates |
| 3 | Which records can they see? | Data scope of the module |
| 4 | Which records can they change? | Edit scope of the module (never wider than view scope) |
| 5 | Does the document need approval? | Approval workflow of that document type |

## 3. Reading the matrix
| Level | Meaning | Example id |
|---|---|---|
| Module | A business area; shown as a group in the Role editor. No phantom modules (owner decision 2026-10-19). | `store` |
| Tab | A screen tab. Actions: view, create, edit, delete, submit, approve, reject, cancel, export, print, import (only those that make sense for the tab). | `store:grn:approve` |
| Feature | A sub-tab, a section of a form or an extra action inside a tab. A feature inherits the tab's action until it is customised. | `organization:roles.data_access:edit` |
| Data scope | Own, Own + assigned, Department, Plant / branch, Multiple plants, Entire organization. Set per module on the role, with an optional personal override. The widest scope among the user's active roles for the module wins. | |
| Edit scope | Same levels, key `<module>:edit` on the role. | |

Rules that surprise people:
1. **The tick decides.** Flags such as "is a Purchase Desk user" only route approvals; they do not give or remove access (owner decision 2026-11-14).
2. **A module appears for a user only if at least one tab is viewable.** The "app" is derived from the ticks; there is no separate application list to maintain.
3. **No tick, no access.** Anything not granted is refused (deny by default). A refusal says which permission is missing, in the form "You don't have '<action>' permission on <Module> > <Tab>", followed by a hint to ask an admin to add it to one of your roles.
4. **Admin is not an approver.** Admin holds every permission but never decides an approval step by being admin (owner decision 2026-11-04).
5. **Partners** are the top approval level and are set only in Company Info > Partners.
6. **Price and personal data have their own switches.** Procurement price fields and HR personal or statutory ID sections are separate features; without them the fields are blanked in the response.
7. **Scoped lists say their scope.** A list narrowed by data scope states it, so people do not think records are missing.

## 4. Where access is enforced
| Check | Code |
|---|---|
| Module, tab, feature, action | `app/core/permissions.py` (`require_app_access`, `require_tab_access`, `require_tab_action`, `require_feature_action`, `ensure_*`) |
| Registry of modules, tabs, features, actions | `app/core/permission_registry.py` |
| Data scope and edit scope | `app/core/data_scope.py` (`apply_scope`, `ensure_in_scope`, `ensure_can_change`) |
| Delete rule | `ensure_can_delete` (record owner vs delete scope) |
| Role-wise screen options | `app/core/visibility.py` (coded dropdowns a role may narrow) |
| Time-boxed access | `main/services/grc.py` (validity, daily expiry) |

Frontend hooks and hidden buttons are convenience only. The backend is the boundary.

## 5. Who can change access
| Action | Permission (Organization) | Extra safeguards |
|---|---|---|
| Edit roles and extra grants | Role & Permissions: edit / create | A change that adds a high-risk segregation-of-duties conflict is refused unless a reason is entered; Partners are told |
| See who holds what | Role & Permissions: view; Access Risk (SoD): view | Admins are listed apart |
| Run access reviews | Access Reviews: edit | A person cannot decide their own access |
| Edit data scope | Role & Permissions > Data access feature | Review finding open: see [ERP-SEC-004](security-review-2026-11.md) |
| Approve changes to approval workflows | Approval Workflows: edit | Review finding open on naming oneself an approver |

All role and permission changes write an audit row (entity `user_permissions`).

## 6. Change process
1. Add the permission in `permission_registry.py` in the same change as the route that uses it. A route without a guard is a defect ([Secure development guidelines](secure-development-guidelines.md)).
2. Check the Role editor shows the new tab in the right module.
3. Add a negative test (no tick gives 403) and a positive test.
4. Regenerate the reference (`python docs/_tools/refresh.py`); do not edit the catalogue by hand.
5. Update the module overview in `docs/02-modules/`.

## 7. Known gaps
Review items that concern the matrix are listed by theme in [Security review 2026-11](security-review-2026-11.md): routes that skip plant or permission scope, edit scope not enforced in some modules, and "not yourself" guards on administrative edits.

## Open points
- verify: current list of non-admin roles that hold Role & Permissions edit, Department edit, Branches edit and Workflows edit (needs production data).
- verify: the earlier Purchase and P2P gate mismatch and the dormant `service_permissions` field; neither was re-checked in this rewrite. Search `require_app_access("purchase")` in `p2p/routes` and the `service_permissions` column on the user model.
- Proposal: add a one-page "who may approve what" report (document-level segregation-of-duties report suggested in the review).

## Related documents
- [Permission catalogue (generated)](../12-reference/permissions.md) · [Approval types (generated)](../12-reference/approval-types.md)
- [Security architecture overview](security.md) · [Threat model](threat-model.md)
- [Platform: access and permissions](../02-modules/platform/access-and-permissions.md) · [Platform: authorization architecture](../02-modules/platform/authorization-architecture.md) · [ADR 0005](../11-decisions/0005-role-ui-visibility-rules.md)
- [Controls and segregation of duties](../14-audit-compliance/controls-and-segregation-of-duties.md)
