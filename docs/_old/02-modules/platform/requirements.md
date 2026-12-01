---
doc_id: ERP-SRS-PLT-001
title: Platform: requirements (SRS)
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, analysts, developers, testers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Platform: requirements

## 1. Introduction
This document lists what Platform must do: sign-in, users and roles, the central approval engine, notifications, jobs and monitoring, settings, audit, idempotency and locking, organization setup, Partners, app lock and access governance (GRC). Terms: see the [glossary](../../00-overview/glossary.md). Behaviour is described as it is in the code on 2026-11-25; "by owner decision" marks recorded decisions.

## 2. Functional requirements
| ID | Requirement | Priority | Source | Verified in |
|---|---|---|---|---|
| FR-PLT-001 | The system shall sign users in only through Microsoft Entra ID (browser redirect or Teams silent token). No local password exists. | Must | ADR 0002 | `main/routes/auth.py` `/auth/microsoft-login`, `/auth/callback`, `/auth/teams-token` |
| FR-PLT-002 | The system shall refuse sign-in for an email outside `DOMAIN_EMAIL` (when set), for an inactive user and for a user HR has exited. | Must | Security finding S-10 | `auth.py` `oauth_callback`, `teams_token_login` |
| FR-PLT-003 | The system shall create a user on first sign-in with role `user` and no access, and link a waiting HR record for the same email. | Must | | `auth.py` `_adopt_hr_record` |
| FR-PLT-004 | The system shall issue a short-lived access token and a rotating, revocable refresh token stored only as a hash, and end a session at once when it is revoked. | Must | | `auth.py` `_issue_tokens`, `/auth/refresh`, `get_current_user` |
| FR-PLT-005 | Sign-out shall revoke the refresh session even when the access token has expired. | Must | Gap C-11 closed | `auth.py` `logout` |
| FR-PLT-006 | The system shall ask for a personal app password after every sign-in, after idle time and on Lock now, and refuse every API call except `/auth/*` with status 423 while locked. | Must | | `main/services/app_lock.py` |
| FR-PLT-007 | An admin shall set session policy (token minutes, session days, idle timeout, concurrent sessions, app lock policy), see live sessions, and revoke one session or all sessions of a user. | Must | | `organization/services/security.py`, `routes/security.py` |
| FR-PLT-008 | The system shall record every sign-in, blocked sign-in and sign-out in the audit trail with IP and device. | Must | | `security.py` `log_sign_in`, `log_sign_out` |
| FR-PLT-009 | Access shall be given only through roles plus a user's extra grants; a user without a grant is refused (deny by default). | Must | Owner: matrix tick alone decides | `core/permission_registry.py` `has_grant`, `core/permissions.py` |
| FR-PLT-010 | A user's modules shall be derived from the tabs they can view; admins get every module. | Must | | `User.get_apps` |
| FR-PLT-011 | The Role editor shall manage roles (create, copy, edit, delete when unassigned), their permissions, data access, notifications and holders; built-in presets are copy-only. | Must | | `main/routes/roles.py` |
| FR-PLT-012 | A non-admin shall not hand out a grant or a role beyond what they hold, shall not change their own roles, extra grants or approval flags, and shall not change an admin. | Must | | `users.py` `_ensure_may_manage`, `roles.py` `validate_grants` |
| FR-PLT-013 | Each module shall have a data scope per role (own, assigned, department, plant, multiple plants, organization) with a personal override; lists and single records of registered tables shall be limited to it. | Must | Owner 2026-10-08, default reset 2026-10-10 | `core/data_scope.py` |
| FR-PLT-014 | The portal admin shall be set only by the server setting `PORTAL_ADMIN_EMAIL`; the portal shall refuse any change of the account type field `role` (user or admin), for everyone including admins. Access roles (RBAC) are separate and still change through Role & Permissions (`PUT /users/{id}/roles`). | Must | Owner 2026-11-12 | `users.py` `update_user`, `auth.py` `_apply_env_admin` |
| FR-PLT-015 | Deactivating a user shall end all their sessions; activating an exited user shall be refused with the HR instruction. | Must | S-10 | `users.py` `deactivate_user`, `activate_user` |
| FR-PLT-016 | The nightly Microsoft user sync shall add new members, update details, deactivate users who left the tenant (revoking sessions) and never re-activate a user unless the sync itself deactivated them or an admin last activated them. | Must | Gap C-10 | `main/services/azure_sync.py`, job `azure_user_sync` |
| FR-PLT-017 | Every document type with approval shall go through one engine: submit resolves stages into steps, decide moves them, cancel withdraws, and the module's status is set in `on_decided` in the same transaction. | Must | | `organization/services/approval_engine.py` |
| FR-PLT-018 | Workflows shall start switched off; a switched-off workflow shall approve a submission at once. Switching approval off or relaxing four-eyes, distinct-approver or permission rules shall be admin only. | Must | Owner 2026-11-07 | `engine.WORKFLOWS_ON_BY_DEFAULT`, `routes/workflows.py` `_ensure_may_change_flags` |
| FR-PLT-019 | A stage shall support approver rules, any-or-all mode, conditions on fields, skip when no approver, and escalation after N hours to a configured target. | Must | | `models/approval.py`, `engine.escalate_overdue` |
| FR-PLT-020 | Only the named approver, their active delegate, an escalation target or an "also allowed" permission holder shall decide a step; being admin shall not be enough. | Must | Owner 2026-11-04 | `engine._via`, `engine.decide` |
| FR-PLT-021 | An admin shall be able to Reassign approver for one open step, with a written reason, never to themselves. | Must | Owner 2026-11-04 | `engine.reassign_step` |
| FR-PLT-022 | A person shall be able to delegate their approvals for a date range, for all modules, one module or one document type; two people shall not delegate to each other at once. | Must | | `organization/routes/delegations.py` |
| FR-PLT-023 | Each approval step shall mail the approver details and Approve and Reject links that open a confirm page; the decision shall be taken only by a POST. | Must | Owner 2026-10-27 | `approval_mail.py`, `routes/approval_mail.py` |
| FR-PLT-024 | The workflow editor shall let an admin Preview a workflow as a chosen requester and Check an edited one, and shall refuse to save a workflow nobody can pass. | Should | | `routes/workflows.py` `check_workflow`, `preview_workflow` |
| FR-PLT-025 | Roles shall choose, per event, the channels (bell, email, Teams); a user may override per event; an approval request shall always reach the bell. | Must | Owner 2026-11-03 | `core/notification_events.py`, `utils/notifications.py` `_deliver` |
| FR-PLT-026 | Background jobs shall run in one scheduler, each run recorded with status, duration, rows and error; a job still running shall not start twice; a missed run in the last hour shall run once after restart. | Must | | `core/jobs.py` |
| FR-PLT-027 | The System Monitor shall list jobs (run now for idempotent jobs), system errors by reference, and refused requests. Admins shall be told when a job fails twice in a row. | Must | | `routes/grc.py`, `core/jobs.py` |
| FR-PLT-028 | Every module setting declared in code shall be edited through the shared settings framework with typed validation, audit and an explicit edit grant. | Should | Owner: no metadata customization | `core/settings_framework.py` |
| FR-PLT-029 | Changes to audited records shall write an audit row with who, when, IP, device and the change; the Audit Logs tab shall filter by module, action, user and date. | Must | | `core/audit.py`, `organization/routes/audit_log.py` |
| FR-PLT-030 | A save retried with the same `Idempotency-Key` shall return the stored reply instead of saving twice. | Must | Owner 2026-10-28 | `middleware/idempotency.py` |
| FR-PLT-031 | A save of a locked document opened earlier than the last change shall be refused with who changed it and when. | Must | | `core/optimistic_lock.py` |
| FR-PLT-032 | Page URLs shall carry signed record references; an edited reference shall be refused as an invalid link. | Must | Owner | `core/record_ref.py`, `middleware/record_refs.py` |
| FR-PLT-033 | Company info, plants, departments, financial years and cost centers shall be maintained in Organization; a plant that is in use shall be set Inactive, not deleted. | Must | | `organization/routes/*.py` |
| FR-PLT-034 | Partners shall be set only in Info > Partners; a non-admin shall not add or remove themselves; Partners are the top approval level. | Must | Owner | `organization/routes/company.py` `set_partners` |
| FR-PLT-035 | Access shall be time-limited on request (valid from and to), expired access removed daily, and reviewers reminded. | Should | | `main/services/grc.py` |
| FR-PLT-036 | Access Reviews shall let a reporting manager keep or revoke each role and grant of their reports, never their own, with a reason to revoke. | Should | | `grc.py` `start_review`, `decide_line` |
| FR-PLT-037 | Assigning conflicting duties (9 coded rules, 5 high and 4 medium) shall be refused for high risk unless a mitigation reason is given; Partners are told. | Should | | `core/sod_rules.py`, `grc.py` `check_assignment` |
| FR-PLT-038 | The system shall block abusive requests (injection patterns, oversize bodies, rate bursts, record-id guessing) and send security headers. | Must | | `middleware/owasp.py` |
| FR-PLT-039 | Cookie-authenticated unsafe requests from a non-portal origin shall be refused. | Must | Gap C-07 closed | `middleware/csrf.py` |
| FR-PLT-040 | Admins shall publish Android releases and users shall download the latest through the portal. | Could | Owner 2026-11-12 | `organization/routes/mobile_app.py` |

## 3. Business rules
| ID | Rule | Enforced by |
|---|---|---|
| BR-PLT-001 | Admin never approves by being admin. An admin hands a stuck step to someone else. Azure Global Administrator is information only and grants nothing. | `engine.decide`, `is_admin_user`, `_refresh_azure_admin` |
| BR-PLT-002 | Approve and Reject are not given to admins by role; they need a real grant. | `permission_registry.has_grant` (`DECISION_ACTIONS`) |
| BR-PLT-003 | Four-eyes: the requester, and anyone named as preparer or owner of the document, cannot approve it unless the workflow allows self approval. | `engine.decide`, `submit(exclude_user_ids)` |
| BR-PLT-004 | One live approval request per document; a second submit gets 409. | `engine.submit` (row lock on workflow) |
| BR-PLT-005 | A document is never approved without an approver: if every stage was skipped for want of an approver, the submit is refused (except types that allow it). | `engine.submit`, `TransactionType.allow_all_skipped` |
| BR-PLT-006 | Reject and Return need a comment; some types also need a comment on Approve. | `engine.decide` |
| BR-PLT-007 | A Partner is set only in Info > Partners. | `company.py`; `PATCH /users` has no partner field |
| BR-PLT-008 | Admins always get the whole organization. For others a personal override on the user is applied first; otherwise the scope is the widest among the user's active roles that open the module; a role that sets none for the module gets `DEFAULT_DATA_SCOPE` (`assigned`, in `core/config.py`). | `data_scope._scope_for` |
| BR-PLT-009 | An authority grant (settings edit, quality approvals, Projects management) is never covered by a module wildcard and is left out of migrated "Standard access" roles. | `permission_registry.AUTHORITY_GRANTS` |
| BR-PLT-010 | The Purchase Desk grant is given only by an explicit tick, never by a wildcard. | `PURCHASE_DESK_GRANT`, `EXPLICIT_ONLY_TABS` |
| BR-PLT-011 | A user cannot delete a record created by someone else unless admin. | `permissions.ensure_can_delete` |
| BR-PLT-012 | Delegation: the delegate must be active; no mutual delegation for overlapping dates; setting up someone else's delegation never makes you the delegate. | `delegations.py` |
| BR-PLT-013 | Reassign approver: not to an exited, inactive or already-in-stage person, not to the requester or preparer under four-eyes, and the new person must hold Approve when the workflow requires it. | `engine.reassign_step` |
| BR-PLT-014 | A non-admin cannot change an admin account, and cannot change their own roles, extra grants or approval flags. | `users._ensure_may_manage` |
| BR-PLT-015 | A role that is still assigned cannot be deleted. | `roles.py` `delete_role` |
| BR-PLT-016 | Notification: event notifications go only to holders of the event's grant who can open the record; the actor is never told; record created, updated or deleted notifications are suppressed. | `notification_events.py`, `utils/notifications.py` |
| BR-PLT-017 | A used plant, department or master is deactivated, not hard-deleted. | `branch.py` `delete_branch` |
| BR-PLT-018 | App password: 5 wrong tries lock it for 15 minutes; a temporary password lasts 15 minutes and can be resent after 120 seconds. | `app_lock.py` |

## 4. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-PLT-001 | Security | Access tokens, refresh cookies and the Microsoft token cookie are `httponly`; `Secure` and `SameSite=None` when `SECURE_COOKIES` is on (needed for Teams). |
| NFR-PLT-002 | Security | Refresh tokens are random, stored as SHA-256 hash, single-use (rotated), path-scoped to `/api/v1/auth`. |
| NFR-PLT-003 | Security | The server refuses to start with a missing, placeholder or short (under 32 characters) `SECRET_KEY` when `ENVIRONMENT=production` or when `FRONTEND_URL` or `ALLOWED_ORIGINS` point to a non-local address. |
| NFR-PLT-004 | Security | Rate limits per IP per minute: auth 5, sign-in and refresh 600, delete 10, write 40, other 200. Ten violations ban an IP for 10 minutes. Company users and sign-in paths are not banned. |
| NFR-PLT-005 | Security | Signed-in users are paused for 10 minutes after probing 25 different records they cannot open within 5 minutes. |
| NFR-PLT-006 | Security | JSON bodies up to 512 KB; uploads up to 10 GB at the gateway (individual features set smaller limits). |
| NFR-PLT-007 | Audit | Password-like and sensitive fields are masked in audit rows; each row carries IP, user agent, session id and auth source. |
| NFR-PLT-008 | Audit | The engine writes an audit row for submit, every decision, reassign and cancel. |
| NFR-PLT-009 | Reliability | The approval engine flushes but never commits; the calling route commits so status and approval land together. |
| NFR-PLT-010 | Reliability | Jobs use a database advisory lock and `max_instances=1`; misfire grace is 1 hour with coalescing. |
| NFR-PLT-011 | Retention | Job runs, system errors and refused-request rows older than 90 days are deleted daily; idempotency records live 24 hours. |
| NFR-PLT-012 | Usability | Every refusal states the reason and the fix; unexpected errors show an error reference that opens in System Monitor. |
| NFR-PLT-013 | Usability | Permission words are plain business words in messages and pickers (no ids). |
| NFR-PLT-014 | Performance | Replies over 2 KB are gzip-compressed; the user's effective permissions are cached on the user object until roles or grants change. |
| NFR-PLT-015 | Privacy | Notification and email links carry no raw record ids; the approval mail link carries a signed token valid 72 hours and names one step and one person. |

## 5. Acceptance criteria
| Requirement | Given | When | Then |
|---|---|---|---|
| FR-PLT-002 | `DOMAIN_EMAIL` is set | A Microsoft user from another domain signs in | Browser goes to `/login?error=unauthorized` and a blocked sign-in is logged |
| FR-PLT-004 | A valid refresh cookie | The cookie is used twice | The second use fails with 401 "Invalid or expired refresh token" |
| FR-PLT-005 | Expired access token | The user clicks Sign out | The refresh session is revoked and all cookies are cleared |
| FR-PLT-006 | App lock is on | A locked session calls any non-auth API | 423 "The portal is locked - enter your app password to continue." |
| FR-PLT-009 | A user holds no role | They open a module page API | 403 naming the missing tab and action and how to get it |
| FR-PLT-018 | An approval type never saved | A document is submitted | It is approved at once; nobody is asked |
| FR-PLT-020 | An admin without a delegation | Decides a step addressed to another person | 403 "waiting for <name> ... Being an admin does not let you decide it" |
| FR-PLT-021 | Open step, reason missing | Admin presses Reassign | 422 "Write why you are reassigning this approval" |
| FR-PLT-023 | An approval email | The link is opened by a mail scanner (GET) | The page shows details and changes nothing |
| FR-PLT-030 | Same key twice | The second request arrives | The first reply is replayed; one record exists |
| FR-PLT-031 | Two people open one PO | The second saves after the first | 409 "This purchase order was changed by <name> ... Reload the page" |
| FR-PLT-034 | A non-admin Partner editor | Adds themselves | 403 "You can't add or remove yourself as a Partner" |
| FR-PLT-037 | Role gives a high-risk conflict | Saved without a mitigation reason | 409 "Segregation of Duties conflict ... enter a mitigation reason" |

## 6. Traceability
| Requirement | Workflow step | Screen / API | Test (file under `backend/app/tests/`) |
|---|---|---|---|
| FR-PLT-001, 002, 003 | Sign-in | `/auth/*` | `test_auth.py`, `test_microsoft_oauth.py`, `test_teams_sso.py` |
| FR-PLT-004, 005 | Sessions | `/auth/refresh`, `/auth/logout` | `test_auth.py`, `test_auth_logout_csrf.py` |
| FR-PLT-006 | App lock | `/auth/app-lock/*` | `test_app_lock.py` |
| FR-PLT-007, 008 | Security policy | Security & Sessions | `test_security_hardening_nov.py`, `test_audit_logs.py` |
| FR-PLT-009, 010, 011, 012 | Grant access | Role & Permissions | `test_permission_registry.py`, `test_roles_permissions.py`, `test_role_access_truth.py`, `test_users.py` |
| FR-PLT-013 | Data scope | Role > Data access | `test_default_data_scope.py`, `test_crm_data_scope.py`, `test_user_data_plants.py` |
| FR-PLT-014, 015, 016 | Leaver | Users, nightly sync | `test_users.py`, `test_user_model.py`; verify: a sync test for re-activation |
| FR-PLT-017 to 024 | Approval | Approval Workflows, My Approvals | `test_central_authorization.py`, `test_approval_workflow_controls.py`, `test_approval_save_guards.py`, `test_approval_inbox_permission.py`, `test_approvals_default_off.py`, `test_admin_no_approvals_pqm.py`, `test_admin_no_approvals_finance_hr_grc.py` |
| FR-PLT-023 | Approval email | `/approvals/email` | `test_approval_mail.py` |
| FR-PLT-025 | Notification channels | Role > Notifications | `test_notification_events.py`, `test_direct_notification_channels.py`, `test_notifications.py` |
| FR-PLT-026, 027 | Jobs | System Monitor | `test_jobs_catchup.py`, `test_grc_basis.py` |
| FR-PLT-028 | Settings | module gear | `test_settings_framework.py` |
| FR-PLT-029 | Audit | Audit Logs | `test_audit_trail.py`, `test_audit_logs.py` |
| FR-PLT-030 | Idempotency | all saves | `test_idempotency.py` |
| FR-PLT-031 | Locking | PO, BOM, journal, invoice, employee | verify: no dedicated test file found |
| FR-PLT-032 | Record links | all pages | `test_record_refs.py` |
| FR-PLT-033, 034 | Organization setup | Info, Branches, Department | `test_cov_org_company.py` |
| FR-PLT-035, 036, 037 | Access governance | Access Reviews, Access Risk | `test_grc_basis.py` |
| FR-PLT-038, 039 | Middleware | all routes | `test_security_middleware.py`, `test_security_audit_fixes.py`, `test_auth_logout_csrf.py` |

## Open points
- verify: a test for FR-PLT-016 re-activation guard and for FR-PLT-031 locking.
- verify: FR-PLT-040 release flow end to end (the APK limits are 250 MB and a ZIP signature check in `services/mobile_app.py`).
- Item ids are never reused; FR-PLT-040 is Could until the owner confirms the mobile feature as released.

## Related documents
- [Overview](overview.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md) · [Testing inventory](../../12-reference/testing-inventory.md)
