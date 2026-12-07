---
doc_id: ERP-MOD-SEC-009
title: Security - Segregation of duties and access reviews
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, Directors, reporting managers, auditors, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/core/sod_rules.py, backend/app/modules/main/routes/grc.py, backend/app/modules/main/services/grc.py, backend/app/modules/main/models/grc.py, backend/app/modules/main/routes/analytics.py, backend/app/modules/main/routes/users.py, backend/app/modules/main/routes/roles.py, backend/app/modules/hr/services/workforce_link.py, backend/app/core/jobs.py, backend/app/core/permission_registry.py, backend/app/core/events/direct_hr_org.py, frontend/src/app/dashboard/organization/access-reviews/page.tsx, frontend/src/app/dashboard/organization/access-risk/page.tsx, frontend/src/app/dashboard/organization/cockpit/page.tsx, frontend/src/components/organization/useSodGuard.tsx, frontend/src/components/organization/AccessGovernancePanel.tsx, frontend/src/lib/basisApi.ts, frontend/src/lib/api.ts
---

# Security - Segregation of duties and access reviews

This document covers the coded Segregation of Duties (SoD) ruleset, the checks that run when access is assigned, the Access Risk report, the mitigations a person can record, temporary access with validity dates, access review campaigns, the denied-access trace, and the Management Cockpit page that sits beside them in the Organization menu. It separates what the system enforces when a change is saved from what it only reports afterwards.

Out of scope here and described elsewhere: the role model and permission matrix ([role-model-and-permissions.md](role-model-and-permissions.md)), sign-in ([authentication-and-sessions.md](authentication-and-sessions.md)), the audit trail ([audit-trail.md](audit-trail.md)), and transaction-level four-eyes inside approvals ([approval-engine-and-workflows.md](approval-engine-and-workflows.md)).

Generated references: [Main API](../../03-reference/api/main.md), [Main tables](../../03-reference/database/main.md), [permissions](../../03-reference/permissions.md), [notification events](../../03-reference/notification-events.md), [scheduled jobs](../../03-reference/scheduled-jobs.md).

## 1. Place in the business flow

Segregation of duties exists so that one person cannot complete both halves of a risky business step, for example change a vendor's bank account and then pay that vendor. The ruleset is coded, not configurable by administrators (project rule: no metadata customisation) (`backend/app/core/sod_rules.py:3`). It is applied to permissions, not to transactions: a rule is violated when one holder has at least one permission from side A and at least one from side B (`backend/app/core/sod_rules.py:4`).

Portal administrators hold every permission by design. They are reported separately as a count and are never treated as violations: an administrator is the emergency account (`backend/app/core/sod_rules.py:13`).

## 2. The ruleset

Rule ids, titles, risk levels and permission ids are fixed in code (`backend/app/core/sod_rules.py:31`). Every permission id is a concrete id of the permission matrix; a test fails on an unknown id (`backend/app/core/sod_rules.py:10`). Risk is `high` or `medium`.

| Id | Title | Risk | Duty A (labelled) | Duty B (labelled) | Source |
|---|---|---|---|---|---|
| SOD-01 | Vendor master edit + vendor payment | high | "Maintain vendor master": `accounts:vendors:create`, `accounts:vendors:edit`, `p2p:vendors:create`, `p2p:vendors:edit` | "Post / approve vendor payments": `accounts:payments:create`, `accounts:payments:approve`, `accounts:payment_runs:approve` | `backend/app/core/sod_rules.py:33` |
| SOD-02 | Purchase order create + goods receipt post | high | "Create / edit purchase orders (incl. the Accounts Upload PO)": `p2p:purchase_orders:create`, `p2p:purchase_orders:edit` | "Post / approve GRN": `store:grn:create`, `store:grn:approve` | `backend/app/core/sod_rules.py:39` |
| SOD-03 | Journal voucher create + approve | high | "Create journal vouchers": `accounts:journal_vouchers:create` | "Approve journal vouchers": `accounts:journal_vouchers:approve` | `backend/app/core/sod_rules.py:45` |
| SOD-04 | Purchase invoice entry + vendor payment | high | "Create purchase invoices": `accounts:purchase_invoices:create` | "Post / approve vendor payments": `accounts:payments:create`, `accounts:payments:approve`, `accounts:payment_runs:approve` | `backend/app/core/sod_rules.py:51` |
| SOD-05 | Role administration + finance posting | high | "Edit roles / user access": `organization:roles:edit`, `organization:roles:create` | "Approve journals / payments": `accounts:journal_vouchers:approve`, `accounts:payments:approve`, `accounts:payment_runs:approve` | `backend/app/core/sod_rules.py:57` |
| SOD-06 | Purchase requisition create + approve | medium | "Create requisitions": `p2p:purchase_requisitions:create` | "Approve requisitions": `p2p:purchase_requisitions:approve` | `backend/app/core/sod_rules.py:63` |
| SOD-07 | Journal voucher create + period close | medium | "Create journal vouchers": `accounts:journal_vouchers:create` | "Open / close periods": `accounts:period_close:edit`, `accounts:period_close:approve` | `backend/app/core/sod_rules.py:69` |
| SOD-09 | Stock adjustment create + approve | medium | "Create stock adjustments": `store:adjustments:create` | "Approve stock adjustments": `store:adjustments:approve` | `backend/app/core/sod_rules.py:75` |
| SOD-10 | Sales invoice create + receipt posting | medium | "Create sales invoices": `accounts:sales_invoices:create` | "Approve receipts / payments": `accounts:payments:approve` | `backend/app/core/sod_rules.py:81` |

The reason texts shown to users ("why") are:

| Id | Why (as shown) | Source |
|---|---|---|
| SOD-01 | One person could create or change a vendor's bank details and then pay that vendor. | `backend/app/core/sod_rules.py:34` |
| SOD-02 | One person could order material and also confirm it arrived, so a fictitious receipt gets paid. | `backend/app/core/sod_rules.py:40` |
| SOD-03 | One person could raise and approve their own journal, so a wrong or fraudulent entry posts unchecked. | `backend/app/core/sod_rules.py:46` |
| SOD-04 | One person could book a vendor invoice and pay it themselves. | `backend/app/core/sod_rules.py:52` |
| SOD-05 | Whoever can change roles can grant themselves any finance power and remove it afterwards. | `backend/app/core/sod_rules.py:58` |
| SOD-06 | A requester approving their own requisition skips the budget owner's check. | `backend/app/core/sod_rules.py:64` |
| SOD-07 | Whoever posts journals can reopen or close the period they are posting into. | `backend/app/core/sod_rules.py:70` |
| SOD-09 | One person could write stock off and approve it, hiding a shortage. | `backend/app/core/sod_rules.py:76` |
| SOD-10 | One person could raise an invoice and record its collection, masking unpaid dues. | `backend/app/core/sod_rules.py:82` |

There is no rule SOD-08; the numbering skips it (`backend/app/core/sod_rules.py:68`, `:74`).

### 2.1 How a rule is evaluated

`conflicts_in(permissions)` takes a set of concrete permission ids and returns one entry per violated rule. A rule is violated when the set contains at least one id from side A and at least one from side B. The entry carries the rule id, title, risk, why, the two labels and the ids actually held on each side (`backend/app/core/sod_rules.py:95`). The ids are exact: holding `p2p:purchase_orders:view` with `store:grn:create` is not a conflict (`backend/app/tests/test_grc_basis.py:79`).

For a person the set is `user.effective_permissions`, that is, the expanded grants from their roles, the "applies to everyone" roles and their extra grants (`backend/app/modules/main/services/grc.py:386`). For a role it is the role's own grants expanded (`backend/app/modules/main/services/grc.py:406`).

## 3. What is enforced when access is assigned

`check_assignment` is the SoD check used by the user, role-holder and HR assignment paths below. One assignment path has no SoD check (the Quality role grant, section 4). It blocks a change that adds a high-risk conflict unless a mitigation reason is given, and passes medium conflicts as warnings (`backend/app/modules/main/services/grc.py:435`).

| Step | Behaviour | Source |
|---|---|---|
| Compute | The permissions the person would hold after the change (`permissions_after`: the planned roles or extra grants, plus every active "applies to everyone" role) | `backend/app/modules/main/services/grc.py:412` |
| New conflicts only | A conflict counts only when the person does not already have it and no active mitigation exists for that rule. Administrators have no new conflicts | `backend/app/modules/main/services/grc.py:425` |
| High, no reason | HTTP 409 "Segregation of Duties conflict for {name}: {id title — why}; … To assign it anyway, enter a mitigation reason (who checks their work, and until when) and save again — or give the conflicting duty to someone else." | `backend/app/modules/main/services/grc.py:445` |
| High, with reason | The change proceeds. For each high conflict a `sod_mitigations` row is written (reason, no end date, `mitigated_by_id` = the person assigning), an audit entry `sod_mitigated` is written ("{actor} accepted SoD risk {id} ({title}) for {name}: {reason}"), and every active Director (a user with the `is_partner` flag, called Director on screen) is notified "SoD risk accepted" ("{actor} gave {name} conflicting duties ({id} {title}). Reason: {reason}", type `sod_mitigated`, bell) | `backend/app/modules/main/services/grc.py:453` |
| Medium | Allowed, returned as a warning. Nothing is written, even when a reason was typed | `backend/app/modules/main/services/grc.py:443`, `:453` |

The check does not look at validity windows: `permissions_after` expands grants without the access validity dates (`backend/app/modules/main/services/grc.py:412`).

### 3.1 Where `check_assignment` runs

| Change | Caller | Source |
|---|---|---|
| Replace a user's roles (`PUT /users/{id}/roles`, feature Role members › Edit) | `update_user_roles` passes `sod_mitigation_reason` | `backend/app/modules/main/routes/users.py:300` |
| Replace a user's extra grants (`PATCH /users/{id}/permissions`, feature Extra permissions › Edit) | `update_user_permissions` | `backend/app/modules/main/routes/users.py:241` |
| Replace the holders of a role (`PUT /roles/{id}/users`) | `set_role_members`, for every user added | `backend/app/modules/main/routes/roles.py:529` |
| Give a role from an HR record (Portal Access = Yes, account already exists) | `_give_role` through `link`, only when an actor exists; no reason is passed | `backend/app/modules/hr/services/workforce_link.py:94`, `:102`, `backend/app/modules/hr/services/employees.py:854` |

### 3.2 Preview

`POST /organization/grc/sod/preview` (permission Role & Permissions › View) takes `user_id`, optional `role_ids` and `granular_permissions`, and returns `new_conflicts` and `needs_reason` (true when any is high). The user page calls it before saving (`backend/app/modules/main/routes/grc.py:207`, `frontend/src/lib/basisApi.ts:88`).

## 4. What is only reported, not enforced

| Situation | Behaviour | Source |
|---|---|---|
| Editing a role's permissions | No SoD check. A role that on its own grants both sides appears under "Roles in conflict" afterwards; people already holding it are not re-checked | `backend/app/modules/main/routes/roles.py:73` (the only SoD references in the file are the payload field and the call at `:529`) |
| Existing conflicts | Listed in the Access Risk report; nothing is removed automatically | `backend/app/modules/main/services/grc.py:394` |
| Transactions | The ruleset never inspects a document. A person who holds both duties can perform both. Document-level four-eyes (requester cannot approve their own document) is a separate control in the approval engine and in module code | `backend/app/core/sod_rules.py:4` |
| Validity windows | Setting or clearing a validity window does not run the check, so a role that becomes valid on its start date can introduce a conflict silently | `backend/app/modules/main/services/grc.py:170` |
| HR first sign-in role | Not applicable now: the automatic link of a new account to an HR record (first sign-in or Azure sync) is switched off, so no role is given at first sign-in (`link_pending_profile` returns false at once). The code that would give a role without an actor is unreachable | `backend/app/modules/hr/services/workforce_link.py:136`, `:143` |
| Admin attaches an account to an HR record | Only an administrator, by hand, from the record; it links the account and gives no role (`give_role=False`), so no SoD check is needed | `backend/app/modules/hr/routes/employees.py:591`, `backend/app/modules/hr/services/workforce_link.py:133` |
| Medium risk | A warning at assignment, nothing recorded | `backend/app/modules/main/services/grc.py:453` |
| Quality role grant | `POST /quality/settings/roles/assign` (administrators only) calls `apply_role`, which appends the matching role or adds extra grants with no SoD check. No rule lists a Quality permission, so these grants alone cannot create a conflict | `backend/app/modules/quality/routes/settings.py:61`, `backend/app/modules/quality/services/access.py:171` |
| Role holders form | The role page's holders call sends only `user_ids`, never `sod_mitigation_reason`, so a high conflict added through it is refused by the 409 with no way to give a reason on that screen | `frontend/src/lib/api.ts:291`, `backend/app/modules/main/routes/roles.py:532` |

## 5. Mitigations

A mitigation is a recorded, reasoned exception for one user and one rule (`backend/app/modules/main/models/grc.py:73`).

| Field | Meaning | Source |
|---|---|---|
| `user_id`, `rule_id` | Whom and which rule (rule id up to 40 characters) | `backend/app/modules/main/models/grc.py:78` |
| `reason` | Required text: the mitigating control | `backend/app/modules/main/models/grc.py:79` |
| `valid_to` | Optional end date | `backend/app/modules/main/models/grc.py:80` |
| `mitigated_by_id` | Who accepted the risk | `backend/app/modules/main/models/grc.py:81` |

A mitigation is active when it has no end date or the end date is today or later, in India time (`backend/app/modules/main/services/grc.py:379`). The report attaches only the active mitigation of each rule. A mitigation whose date has passed stays stored and listed (with `active` false) but the conflict shows as unmitigated again; nothing notifies anyone when it lapses.

Mitigations created automatically by `check_assignment` have no end date; the "until when" asked on screen is free text inside the reason (`backend/app/modules/main/routes/users.py:242`).

Manual mitigation: `POST /organization/grc/sod/mitigations` (Access Risk › Edit) with `user_id`, `rule_id`, `reason`, optional `valid_to`. Checks run in this order: unknown rule gives HTTP 400 "Unknown SoD rule '{id}'."; empty reason gives 400 "Enter the mitigating control — who checks this person's work."; unknown user gives 404 "User not found — they may have been removed. Reload the list." (`backend/app/modules/main/routes/grc.py:44`, `:242`, `:244`, `:246`). The route does not check that the user actually has the conflict, and does not stop a second mitigation for the same user and rule. It writes the audit entry `sod_mitigated` ("{actor} accepted SoD risk {id} for {name}: {reason}") and does not notify the Directors (`backend/app/modules/main/routes/grc.py:238`).

Withdrawal: `DELETE /organization/grc/sod/mitigations/{id}` (Access Risk › Edit) removes the row and writes `sod_mitigation_withdrawn` ("{actor} withdrew the SoD mitigation {id}"); HTTP 404 "Mitigation not found." (`backend/app/modules/main/routes/grc.py:257`).

## 6. Access Risk screen and report

`GET /organization/grc/sod/report` (Access Risk › View) returns, for every active non-admin user with conflicts, the user (id, name, email, department) and the conflicts with the active mitigation (reason, end date, who), for every active role with conflicts, and the count of administrators excluded (`backend/app/modules/main/services/grc.py:394`, `backend/app/modules/main/routes/grc.py:196`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/organization/grc/sod/rules` | Access Risk › View | The ruleset | `backend/app/modules/main/routes/grc.py:191` |
| GET `/organization/grc/sod/report` | Access Risk › View | Users and roles in conflict, administrators excluded | `backend/app/modules/main/routes/grc.py:196` |
| POST `/organization/grc/sod/preview` | Role & Permissions › View | Conflicts a planned change would add | `backend/app/modules/main/routes/grc.py:207` |
| GET `/organization/grc/sod/roles/{role_id}` | Role & Permissions › View | Conflicts of one role; HTTP 404 "Role not found." | `backend/app/modules/main/routes/grc.py:217` |
| GET `/organization/grc/sod/mitigations` | Access Risk › View | Up to 500 mitigations, newest first, with `active` | `backend/app/modules/main/routes/grc.py:225` |
| POST `/organization/grc/sod/mitigations` | Access Risk › Edit | Record a mitigation | `backend/app/modules/main/routes/grc.py:238` |
| DELETE `/organization/grc/sod/mitigations/{id}` | Access Risk › Edit | Withdraw | `backend/app/modules/main/routes/grc.py:257` |

The route `GET /sod/roles/{role_id}` has no caller in the frontend (`frontend/src/lib/basisApi.ts:88`).

**Screen** "Access Risk (Segregation of Duties)", route `/dashboard/organization/access-risk`, tab key `grc` (`frontend/src/app/dashboard/organization/access-risk/page.tsx:35`). Heading text: "Who holds two duties that should be split between people. Assigning a high-risk conflict on the Users page needs a mitigation reason." followed by "{n} admin account(s) hold everything by design and are not listed." Four count cards: Users in conflict, Unmitigated high risk (users with a high conflict and no mitigation), Roles in conflict, Rules. Four tabs:

| Tab | Content | Source |
|---|---|---|
| Users in conflict | Per user and rule: rule id and title with why, risk pill (High, Medium), the duties held on each side in words, and the mitigation (reason, by whom, until) or "None". A row opens the user | `frontend/src/app/dashboard/organization/access-risk/page.tsx:94` |
| Roles in conflict | Role, rule, risk, the permissions that make up both sides, "BUILT-IN" marker for system roles. Empty text "No role on its own combines conflicting duties." | `frontend/src/app/dashboard/organization/access-risk/page.tsx:111` |
| Mitigations | User, rule, mitigating control, valid to ("No end date"), accepted by and date. Inactive rows dimmed. "Withdraw" with Access Risk › Edit, confirmed by "Withdraw this mitigation?" | `frontend/src/app/dashboard/organization/access-risk/page.tsx:126`, `:74` |
| Ruleset | Rule, risk, Duty A and Duty B with the permissions in words | `frontend/src/app/dashboard/organization/access-risk/page.tsx:142` |

Empty states: "No user holds conflicting duties." and "No SoD risk has been accepted yet." (`frontend/src/app/dashboard/organization/access-risk/page.tsx:98`, `:130`).

**Assignment dialog.** The user page (roles and extra permissions) and the member-access panel (extra permissions only) call `useSodGuard`; the Role holders form does not (`frontend/src/app/dashboard/organization/roles/[id]/page.tsx:209`, `frontend/src/components/organization/RoleMemberAccess.tsx:124`). When the preview returns conflicts, a popup opens. High: title "Segregation of Duties conflict — mitigation needed", subtitle "Enter the mitigating control (who reviews their work, until when) to assign it anyway.", a required text "Who checks this person’s work, and until when?", button "Assign anyway" disabled until a reason is typed. Medium: title "Segregation of Duties warning", subtitle "You can save anyway; a reason is recorded if you give one." with an optional reason. Cancel refuses the save with "Not saved — the Segregation of Duties conflict was not accepted. Remove the conflicting role or give a mitigation reason." (`frontend/src/components/organization/useSodGuard.tsx:54`, `:48`). For medium conflicts the screen says a reason is recorded; the server records mitigations only for high conflicts (section 3).

## 7. Validity dates (temporary access)

Roles and extra grants can carry a start and end date. Outside the window the access grants nothing, and a daily job removes it once the end date has passed (`backend/app/modules/main/models/grc.py:24`).

| Rule | Behaviour and message | Source |
|---|---|---|
| Table | `access_validities`: `kind` `role` or `grant`, `role_id` or `permission`, `valid_from`, `valid_to`, `reason`, `assigned_by_id` | `backend/app/modules/main/models/grc.py:24` |
| Set | `PUT /organization/grc/users/{id}/validity` (Role & Permissions › Edit) with `kind`, `role_id` or `permission`, dates, reason. Both dates empty clears the window and the access becomes permanent | `backend/app/modules/main/routes/grc.py:68`, `backend/app/modules/main/services/grc.py:190` |
| Read | `GET /organization/grc/users/{id}/validity` (Role & Permissions › View) | `backend/app/modules/main/routes/grc.py:62` |
| Own access | A non-admin cannot change the validity of their own access: 403 "You can't change the validity of your own access — ask an admin." | `backend/app/modules/main/routes/grc.py:72` |
| Kind | 400 "kind must be 'role' or 'grant'." | `backend/app/modules/main/services/grc.py:175` |
| Role not held | 400 "{name} doesn't hold that role — assign the role first, then set its validity dates." | `backend/app/modules/main/services/grc.py:178` |
| Grant not held | 400 "'{grant in words}' isn't one of {name}'s extra grants — add the grant first, then set its validity dates." | `backend/app/modules/main/services/grc.py:182` |
| Date order | 400 "'Valid to' is before 'Valid from' — pick an end date on or after the start date." | `backend/app/modules/main/services/grc.py:185` |
| Audit | `access_validity_set` ("{actor} set {what} for {name} valid {from} to {to}[ — reason]"), `access_validity_cleared` ("{actor} made {what} permanent for {name}") | `backend/app/modules/main/services/grc.py:193`, `:201` |
| Inactive access | A role or grant outside its window is excluded from the person's access for the day; the result is cached on the user object per day | `backend/app/modules/main/services/grc.py:57` |
| Day | India time (`Asia/Kolkata`), so a window ending today stays open until midnight there | `backend/app/modules/main/services/grc.py:25` |
| Expiry job | `expire_access` removes every role or grant whose `valid_to` is before today, writes the audit entry `access_expired` ("{what} expired for {name} (valid to dd-mm-yyyy)"), and notifies the user and every active administrator: "Access expired", "{What} for {name} ended on {date} and was removed." (type `access_expired`, bell) | `backend/app/modules/main/services/grc.py:250` |

Like every scheduled job, it is retried once after a restart when its run time fell inside the last hour and no run was recorded since (see "Missed runs" in [security-settings-and-device-apps.md](security-settings-and-device-apps.md)). The expiry job is part of `access_governance_daily`, which runs at 00:30 in the scheduler's time zone (`Asia/Kolkata`), together with the review reminders of section 8.6, and is registered in the monitor as "Access expiry + review reminders", idempotent (`backend/app/core/jobs.py:191`, `:213`, `:40`, `backend/app/main.py:925`). The result is `{expired, reminders}`.

The screen is the panel "Access validity (temporary access)" on the user page: a table Access, Valid from, Valid to, Reason, State ("Permanent", "Active", "Not active today") with "Set dates" and a popup "Access validity". Saved text: "Validity saved for {label}. It is removed automatically the day after "valid to"." or "{label} is now permanent." (`frontend/src/components/organization/AccessGovernancePanel.tsx:98`, `:87`). The same panel hosts the denied-access trace (section 9).

## 8. Access review campaigns

An access review (user access review, periodic recertification) asks each reporting manager to confirm or revoke the roles and extra grants their reports hold (`backend/app/modules/main/models/grc.py:40`).

### 8.1 Data

| Table | Fields | Source |
|---|---|---|
| `access_reviews` | `period` (40), `status` (`open` or `closed`), `due_date`, `started_by_id`, `started_at`, `closed_at` | `backend/app/modules/main/models/grc.py:43` |
| `access_review_lines` | `review_id`, `reviewer_id`, `user_id`, `kind` (`role` or `grant`), `role_id`, `permission`, `label` (200), `decision` (`keep` or `revoke`, empty while pending), `comment`, `decided_by_id`, `decided_at` | `backend/app/modules/main/models/grc.py:54` |

### 8.2 Starting a campaign

`POST /organization/grc/reviews` (Access Reviews › Edit) with `period` and optional `due_date` calls `start_review` (`backend/app/modules/main/routes/grc.py:121`, `backend/app/modules/main/services/grc.py:286`).

| Rule | Behaviour and message | Source |
|---|---|---|
| Period name | 400 "Give the review a period name, e.g. '2026-Q4'." | `backend/app/modules/main/services/grc.py:294` |
| One open campaign per period | 409 "An open access review for '{period}' already exists — close it first or use another period name." The check covers only open campaigns | `backend/app/modules/main/services/grc.py:295` |
| Lines | One line per role and one per extra grant of every active non-admin user. Roles that apply to everyone (default roles) are left out. A user with no role and no grant gets no line | `backend/app/modules/main/services/grc.py:280`, `:303` |
| Line label | "Role: {name}" or "Extra grant: {grant in words}" | `backend/app/modules/main/services/grc.py:281`, `:282` |
| Reviewer | The user's reporting manager. No manager, or the user is their own manager, leaves the line unassigned | `backend/app/modules/main/services/grc.py:305` |
| Notice | Each reviewer is notified (bell and Teams): "Access review: confirm your team's access", "Review '{period}': confirm or revoke {n} role(s)/grant(s) your reports hold[ by {due}]." (type `access_review`) | `backend/app/modules/main/services/grc.py:311` |
| Audit | Entity `access_review`, action `started`, "{actor} started access review '{period}'" | `backend/app/modules/main/services/grc.py:316` |

### 8.3 Deciding a line

`POST /organization/grc/review-lines/{id}/decide` (signed in; rules inside the service) with `decision` (`keep` or `revoke`) and `comment` (`backend/app/modules/main/routes/grc.py:165`, `backend/app/modules/main/services/grc.py:328`).

| Rule | Status and message | Source |
|---|---|---|
| Decision value | 400 "Decision must be 'keep' or 'revoke'." | `backend/app/modules/main/services/grc.py:329` |
| Review must be open | 409 "This access review is closed — decisions can no longer be changed." | `backend/app/modules/main/services/grc.py:333` |
| Who | The line's assigned reviewer, or a holder of Access Reviews › Edit; otherwise 403 "Only the user's reporting manager (the assigned reviewer) or an Organization › Access Reviews editor can decide this line." | `backend/app/modules/main/services/grc.py:334` |
| Not own access, even for an admin | 403 "You can't recertify your own access, even as an admin. The user's reporting manager (the assigned reviewer) or another Access Reviews editor must decide it. Ask them to open this review and decide your line." | `backend/app/modules/main/services/grc.py:336` |
| Revoke is final | 409 "This access was already revoked. To give it back, assign the role again in Organization › Users." | `backend/app/modules/main/services/grc.py:338` |
| Revoke needs a reason | 400 "Say why the access is being revoked (e.g. 'moved to Sales, no longer posts GRNs')." | `backend/app/modules/main/services/grc.py:340` |
| Unknown line | 404 "Review line not found — reload the review." | `backend/app/modules/main/routes/grc.py:170` |

A revoke removes the role or the extra grant at once (`remove_access`): the assignment is taken away, any validity row for it is deleted, the person's permission cache is cleared and the audit entry `access_removed` is written ("{role or grant} removed from {name}: revoked in access review '{period}' by {actor}: {comment}"). A keep only records the decision (`backend/app/modules/main/services/grc.py:224`, `:344`).

### 8.4 Line states

| From | To | Trigger | Source |
|---|---|---|---|
| (none) | pending (`decision` empty) | Campaign started | `backend/app/modules/main/services/grc.py:307` |
| pending | `keep` | Reviewer or editor keeps | `backend/app/modules/main/services/grc.py:342` |
| pending | `revoke` | Reviewer or editor revokes with a reason; access removed | `backend/app/modules/main/services/grc.py:344` |
| `keep` | `revoke` | Decision changed while the review is open | `backend/app/modules/main/services/grc.py:338` |
| `keep` | `keep` | Allowed by the service; the screen hides the Keep button once kept | `backend/app/modules/main/services/grc.py:328`, `frontend/src/app/dashboard/organization/access-reviews/page.tsx:57` |
| `revoke` | (final) | Refused by the 409 above | `backend/app/modules/main/services/grc.py:338` |

### 8.5 Campaign states

| From | To | Trigger | Source |
|---|---|---|---|
| (none) | `open` | Start review | `backend/app/modules/main/services/grc.py:297` |
| `open` | `closed` | `POST /organization/grc/reviews/{id}/close` (Access Reviews › Edit), audit "{actor} closed access review '{period}'" | `backend/app/modules/main/routes/grc.py:150` |

Closing an already closed campaign gives 409 "This access review is already closed."; an unknown id gives 404 "Access review not found." Closing does not decide pending lines. They stay as they are and the screen warns "{n} line(s) are still undecided — they stay as they are and are reported as not reviewed." (`backend/app/modules/main/routes/grc.py:155`, `frontend/src/app/dashboard/organization/access-reviews/page.tsx:182`). There is no automatic revocation of undecided access at close and no enforcement of the due date.

### 8.6 Reminders

`remind_reviewers` runs daily inside `access_governance_daily`. For every open campaign with a due date that is due within 3 days or overdue, each reviewer with undecided lines gets one notice (bell and Teams): "Access review reminder", "{n} access line(s) in review '{period}' still need your decision (due {date}).", type `access_review_reminder`. Lines with no reviewer are not reminded, and a campaign without a due date is never reminded (`backend/app/modules/main/services/grc.py:353`). The function keeps no record of earlier reminders; it sends again at every run.

### 8.7 Routes

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/organization/grc/reviews` | Access Reviews › View | Latest 50 campaigns with counts: total, pending, kept, revoked, unassigned | `backend/app/modules/main/routes/grc.py:116`, `:92` |
| POST `/organization/grc/reviews` | Access Reviews › Edit | Start a campaign (HTTP 201) | `backend/app/modules/main/routes/grc.py:121` |
| GET `/organization/grc/reviews/my-lines` | Signed in | Undecided and decided lines of open campaigns where the user is the reviewer | `backend/app/modules/main/routes/grc.py:127` |
| GET `/organization/grc/reviews/{id}` | Access Reviews › View | One campaign with all lines | `backend/app/modules/main/routes/grc.py:139` |
| POST `/organization/grc/reviews/{id}/close` | Access Reviews › Edit | Close a campaign | `backend/app/modules/main/routes/grc.py:150` |
| POST `/organization/grc/review-lines/{id}/decide` | Signed in; service rules | Keep or revoke a line | `backend/app/modules/main/routes/grc.py:165` |

### 8.8 Screen

"Access Reviews", route `/dashboard/organization/access-reviews`, tab key `access_reviews` (`frontend/src/app/dashboard/organization/access-reviews/page.tsx:69`). Any signed-in user sees the card "Waiting for my decision ({n})" with their own review lines (the reporting-manager view); no Organization tab permission is needed. Users with Access Reviews › View also see "Campaigns" (Period, Status, Due, Lines, Pending, Kept, Revoked, Unassigned, and Close) and, after a click on a campaign, "{period} — all lines" with the Reviewer column ("Unassigned (no manager)" in amber). Users with Edit see "Start review" and "Close".

Line buttons: "Keep" and "Revoke", shown only when the review is open, the line is not revoked, the viewer is the reviewer or an editor, and the line is not the viewer's own (the page mirrors the service). "Revoke" opens "Revoke this access?" with the required "Why is this access no longer needed?" and the note that the person "loses "{label}" immediately. The reason is kept in the audit trail." "Start review" opens a popup with "Period" (required, placeholder "e.g. 2026-Q4", hint "The label managers see on their review lines.") and "Due date" (optional, "Reviewers are reminded until every line they own is decided."). Page text: "Periodic recertification: each manager confirms the access their team still needs. A revoke removes the role at once." (`frontend/src/app/dashboard/organization/access-reviews/page.tsx:104`, `:134`, `:147`, `:166`).

Messages in the page: "Enter the period this review covers, e.g. 2026-Q4." and 'Say why the access is being revoked (e.g. "moved to Sales, no longer posts GRNs") — it is kept in the audit trail.' (`frontend/src/app/dashboard/organization/access-reviews/page.tsx:114`, `:120`).

## 9. Denied-access trace

Every refused request is recorded in `permission_denials` with the user, the missing permission key, method, path, a detail text and a repeat counter that folds identical denials (same user, key and path) into one row (`backend/app/modules/main/models/grc.py:85`). The write side folds identical denials only within a window of `DEDUP_WINDOW_S = 600` seconds per process, and stores at most `MAX_NEW_PER_MIN = 120` new rows a minute process-wide; further new denials in that minute are dropped (`backend/app/modules/main/services/basis_log.py:19`, `:20`, `:64`, `:80`). Two routes read it, both needing System Monitor › View (`backend/app/modules/main/routes/grc.py:297`, `:322`).

| Method and path | Parameters | Result | Source |
|---|---|---|---|
| GET `/organization/grc/denials` | `user_id`, `days` (1 to 90, default 7), `permission`, `limit` (1 to 1000, default 300) | Rows newest first, each with the permission in words and up to ten active roles that would grant it | `backend/app/modules/main/routes/grc.py:297`, `:272` |
| GET `/organization/grc/denials/summary` | `days` | Per permission key: count (sum of repeats) and number of distinct users, top 100 | `backend/app/modules/main/routes/grc.py:322` |

The user page shows the last 30 days for that user ("Denied access — last 30 days", columns When, Missing permission, Request, Times, Granted by role) when the viewer holds System Monitor › View (`frontend/src/components/organization/AccessGovernancePanel.tsx:165`, `frontend/src/app/dashboard/users/[id]/page.tsx:453`). The job `basis_log_prune` deletes job runs, errors and denials older than 90 days at 01:15 (`backend/app/core/jobs.py:41`, `:215`). The write side of the denial log (rate limit) belongs to [request-protection-and-headers.md](request-protection-and-headers.md).

## 10. Management Cockpit

The Management Cockpit is a read-only page of cross-module indicators along the core business flow. It sits in the Organization menu with the permission tab `cockpit` (View only) (`backend/app/core/permission_registry.py:77`).

- **Screen:** "Management Cockpit", route `/dashboard/organization/cockpit`. A tile per indicator, numbered by order, with value, a comparison with last month ("▲ n% vs last month"), a secondary line, a 12-month bar trend for the money indicators, and "Open →" to the module page. Text: "The order-to-cash flow at a glance · as of {time} (refreshes every {n} min)." Button "Refresh now". Tiles that are not allowed show "Hidden — {message}" (`frontend/src/app/dashboard/organization/cockpit/page.tsx:91`, `:112`).
- **Who:** administrators, Directors (`is_partner`), and holders of Cockpit › View. The page sends everyone else to the dashboard, and the route answers HTTP 403 "The Management Cockpit is for Directors and holders of Organization › Management Cockpit. Ask an admin to add it to one of your roles." (`backend/app/modules/main/routes/analytics.py:36`, `:205`, `frontend/src/app/dashboard/organization/cockpit/page.tsx:95` for the allowed test and `:100` for the redirect).
- **Route:** GET `/api/v1/analytics/cockpit`, parameter `refresh` (clears the cache) (`backend/app/modules/main/routes/analytics.py:203`).

| Indicator (key) | Stage | Module needed | Drill-down page | What it counts | Source |
|---|---|---|---|---|---|
| `enquiries` "Open enquiries & tenders" | Enquiry | crm | `/dashboard/crm/inquiries` | Inquiries and tenders not deleted whose status is not one of "Closed - Ordered", "Closed - Not Ordered", "Closed – Not Ordered", "Order Received", "Under Production", plus new ones this month and last month | `backend/app/modules/main/routes/analytics.py:33`, `:69`, `:167` |
| `production_wip` "Production WIP (work orders)" | Production | production | `/dashboard/production/work-orders` | Work orders `released` or `in_progress`; secondary "{n} past planned end" | `backend/app/modules/main/routes/analytics.py:85`, `:168` |
| `qc_holds` "Lots in QC hold" | Quality | quality | `/dashboard/quality/lots` | Open inspection lots; secondary "{n} open NCR(s)" | `backend/app/modules/main/routes/analytics.py:94`, `:169` |
| `billing` "Billing (month)" | Billing | accounts | `/dashboard/finance/sales` | Posted sales invoices of the month including GST, 12-month trend | `backend/app/modules/main/routes/analytics.py:104`, `:170` |
| `collections` "Collections (month)" | Collections | accounts | `/dashboard/finance/outstanding` | Posted customer payments of the month, overdue receivables and those over 90 days, 12-month trend | `backend/app/modules/main/routes/analytics.py:121`, `:171` |
| `service_sla` "Open service requests" | Service | erp | `/dashboard/erp/service-requests` | Open service requests, those past the resolution due time, percentage resolved within SLA | `backend/app/modules/main/routes/analytics.py:144`, `:172` |

An indicator from a module the viewer cannot access is returned as `restricted` with "You don't have access to the {module} module."; administrators and Directors see all. An indicator that fails shows `unavailable` with "Could not compute: {exception type}: {message up to 200 characters}" and does not break the others. Results are cached in memory for 300 seconds, keyed only by the set of visible indicators (`backend/app/modules/main/routes/analytics.py:178`, `:188`, `:195`, `:29`).

## 11. Who can do what

| Action | Needs | Data scope | Source |
|---|---|---|---|
| See the Access Risk report, rules, mitigations | Access Risk (SoD) › View | none | `backend/app/modules/main/routes/grc.py:32` |
| Record or withdraw a mitigation | Access Risk (SoD) › Edit | none | `backend/app/modules/main/routes/grc.py:33` |
| Preview SoD for a planned change, read a role's conflicts | Role & Permissions › View | none | `backend/app/modules/main/routes/grc.py:28` |
| Assign a high-risk conflict | The assignment permission plus a mitigation reason | none | `backend/app/modules/main/services/grc.py:445` |
| Set validity dates | Role & Permissions › Edit; not on one's own access unless administrator | none | `backend/app/modules/main/routes/grc.py:29`, `:72` |
| Start and close a review, decide any line | Access Reviews › Edit | none | `backend/app/modules/main/routes/grc.py:31` |
| See campaigns | Access Reviews › View | none | `backend/app/modules/main/routes/grc.py:30` |
| Decide own team's lines | Be the reporting manager recorded on the line; no tab needed | the line | `backend/app/modules/main/services/grc.py:334` |
| See the denied-access trace | System Monitor › View | none | `backend/app/modules/main/routes/grc.py:34` |
| See the Cockpit | Administrator, Director, or Cockpit › View | module access per indicator | `backend/app/modules/main/routes/analytics.py:36` |

The tabs and their actions are in the permission registry: Access Reviews (View, Edit; "edit = start / close a campaign, decide any line"), Access Risk (SoD) (View, Edit; "edit = record / withdraw a mitigation"), System Monitor (View, Edit), Cockpit (View) (`backend/app/core/permission_registry.py:74`, `:75`, `:76`, `:77`).

## 12. Notifications and audit

| Event | Recipients | Channels | Source |
|---|---|---|---|
| `access_review` "Access review: confirm your team's access" | The reporting manager doing the review | Bell and Teams | `backend/app/core/events/direct_hr_org.py:142` |
| `access_review_reminder` "Access review reminder" | The reviewer with undecided lines | Bell and Teams | `backend/app/core/events/direct_hr_org.py:147` |
| `access_expired` "Access expired" | The user whose access ended and every admin | Bell | `backend/app/core/events/direct_hr_org.py:138` |
| `sod_mitigated` "Conflicting duties accepted" | "Every partner" as registered (the active users with the Director flag; assignment path only) | Bell | `backend/app/core/events/direct_hr_org.py:152` |

Audit actions: `started` and `closed` on `access_review`; `access_removed`, `access_expired`, `access_validity_set`, `access_validity_cleared`, `sod_mitigated`, `sod_mitigation_withdrawn` on `user_permissions` (`backend/app/modules/main/services/grc.py:193`, `:246`, `:267`, `backend/app/modules/main/routes/grc.py:262`).

## 13. Rules and limits

- The ruleset is the list in section 2 (ids SOD-01 to SOD-10 without SOD-08); changing it needs a code change.
- Only high-risk conflicts are blocked and recorded; medium risk is a warning.
- Review period names: up to 40 characters (column size); line labels up to 200.
- The reviews list returns the latest 50 campaigns; the mitigation list the latest 500 (`backend/app/modules/main/routes/grc.py:118`, `:227`).
- Reminders start 3 days before the due date.
- Denial and job history older than 90 days is pruned.

## 14. Not built or switched off

- No automatic SoD scan on a schedule and no alert when a conflict appears through a role edit.
- No automatic revocation when a review closes with undecided lines.
- No escalation of unassigned review lines; they wait for an Access Reviews editor.
- No transaction-level SoD monitoring (for example, flagging a payment posted by the person who edited the vendor).

## 15. Code observations

1. **Role edits bypass the check.** Only assignments are checked; editing a role's permissions can create a conflict for all its holders without a warning (`backend/app/modules/main/routes/roles.py:73`).
2. **Medium reasons are not stored but the dialog says they are.** "a reason is recorded if you give one" and "Recorded with the assignment." versus `if high:` in `check_assignment` (`frontend/src/components/organization/useSodGuard.tsx:55`, `:81`, `backend/app/modules/main/services/grc.py:453`).
3. **Role holders page cannot give a reason.** `rolesApi` sends only `user_ids` (`frontend/src/lib/api.ts:291`).
4. **Mitigation without end date.** Mitigations created at assignment never expire; the date promised in the text is not captured (`backend/app/modules/main/routes/users.py:242`).
5. **Reminder de-duplication.** The job registry says reminders de-duplicate per recipient and day (`backend/app/core/jobs.py:13`), but `remind_reviewers` itself has no de-duplication; a manual re-run from the monitor can send the same reminder twice the same day (`backend/app/modules/main/services/grc.py:353`).
6. **Validity ignored by the SoD preview.** `permissions_after` does not apply validity windows (`backend/app/modules/main/services/grc.py:412`).
7. **Revoke when the role is gone.** `role_id` on a review line is set to null if the role is deleted; a revoke then records the decision without removing anything (`backend/app/modules/main/models/grc.py:64`, `backend/app/modules/main/services/grc.py:228`).
8. **Cockpit cache shared across viewers and counts not scoped.** The cache key is the visible-indicator set only, `refresh` clears it for everyone, and the indicators are organisation-wide counts, not limited to the viewer's data scope (`backend/app/modules/main/routes/analytics.py:179`, `:212`).
9. **Cockpit error detail.** An unavailable tile shows the exception class and message (`backend/app/modules/main/routes/analytics.py:195`).
10. **Cockpit naming.** The tab is "Cockpit" in the registry and the page is "Management Cockpit"; the 403 text says "Organization › Management Cockpit" (`backend/app/core/permission_registry.py:77`, `backend/app/modules/main/routes/analytics.py:208`).
11. **Documentation drift in source.** The comments of the governance files use names of another vendor's products for these features; the screens and this document use the plain business words (`backend/app/core/sod_rules.py:1`, `backend/app/modules/main/models/grc.py:1`).

## 16. Open questions

- Whether any production user currently holds a high-risk conflict, and whether campaigns have been run, is live data not verified from code.
- Whether the owner wants SoD enforced on role permission edits and on validity changes is not recorded in code.
- An owner decision of 2026-12-05 (own-record and four-eyes blocks exempt the portal admin) was named when this document was updated. In this module the two own-access blocks differ: validity dates on one's own access exempt an administrator (`backend/app/modules/main/routes/grc.py:72`), while recertifying one's own access is refused "even as an admin" (`backend/app/modules/main/services/grc.py:337`). The code of the access review was not changed for the decision; whether it should be is open.
- Why SOD-08 is absent (reserved or removed) is not recorded; the history was not checked.
