---
doc_id: ERP-MOD-SEC-008
title: Security - Approval emails and delegation
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Approvers, administrators, security reviewers, developers
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/modules/organization/routes/approval_mail.py, backend/app/modules/organization/services/approval_mail.py, backend/app/modules/organization/routes/delegations.py, backend/app/modules/organization/models/approval.py, backend/app/modules/organization/services/approval_engine.py, backend/app/modules/hr/approval_mail_lines.py, backend/app/modules/p2p/approvals.py, backend/app/auth/jwt_handler.py, backend/app/middleware/owasp.py, backend/app/main.py, frontend/src/app/dashboard/organization/delegations/page.tsx, frontend/src/app/dashboard/approvals/page.tsx, frontend/src/components/organization/DelegationForm.tsx, frontend/src/lib/api.ts
---

# Security - Approval emails and delegation

This document covers two ways an approval reaches a person other than the portal inbox: the approval email with Approve and Reject links (and the confirm page it opens), and delegation of approvals while the approver is away. The engine that creates the steps, decides them and enforces four-eyes is in [approval-engine-and-workflows.md](approval-engine-and-workflows.md). Sessions and sign-in are in [authentication-and-sessions.md](authentication-and-sessions.md). Headers and public-path handling are in [request-protection-and-headers.md](request-protection-and-headers.md). The audit trail is in [audit-trail.md](audit-trail.md).

Generated references: [Organization API](../../03-reference/api/organization.md), [Organization tables](../../03-reference/database/organization.md), [notification events](../../03-reference/notification-events.md).

## 1. Place in the business flow

Every time a step of the approval engine becomes someone's turn (first stage, next stage, hand-over by an administrator, escalation, active delegate), that person receives an email with the document's details and two buttons (`backend/app/modules/organization/services/approval_mail.py:1`). A button opens a short page showing the same details and a comment box. The decision is taken only when the approver presses Approve or Reject on that page, which sends a POST (`backend/app/modules/organization/routes/approval_mail.py:1`). The page needs no portal sign-in: the signed token in the link is the gate (owner decision of 2026-10-27, `backend/app/modules/organization/services/approval_mail.py:11`).

A link that approved on GET would be approved by a mail scanner that opens every link before the person sees it, so GET never changes anything (`backend/app/modules/organization/services/approval_mail.py:7`).

## 2. When an email is queued

The engine calls `_queue_mail` in these situations (`backend/app/modules/organization/services/approval_engine.py:749`).

| Situation | Recipients | Source |
|---|---|---|
| A stage is activated (submission or the stage before it passed) | Each approver of the stage and each delegate whose delegation is active today for that approver | `backend/app/modules/organization/services/approval_engine.py:762` |
| An administrator reassigns one step and the step is pending | The new approver | `backend/app/modules/organization/services/approval_engine.py:1208` |
| A handover of all open steps (HR exit or move) reaches a pending step | The new approver | `backend/app/modules/organization/services/approval_engine.py:1138` |
| A step escalates | The escalation targets | `backend/app/modules/organization/services/approval_engine.py:2138` |
| Open approvals are refreshed after a change to roles, permissions, flags, heads or managers, and a person is added to a stage that is already open | The added approver and the delegates whose delegation is active today | `backend/app/modules/organization/services/approval_engine.py:1328` |

Nobody who the four-eyes rule bars gets a link: the requester and every user in the document's `_excluded_user_ids` are removed from the recipient list, so a delegate who is also the requester is not mailed a link that `decide()` would refuse (`backend/app/modules/organization/services/approval_engine.py:754`).

When the caller submits with `notify=False` (a one-click decision of the first stage in the same request), no mail is queued for that activation (`backend/app/modules/organization/services/approval_engine.py:776`).

## 3. Queueing and sending

Mails are queued on the database session and sent only after the session commits, from a background thread pool. A rolled-back submission sends nothing, and a slow mailbox never holds up the request (`backend/app/modules/organization/services/approval_mail.py:18`).

| Step | Behaviour | Source |
|---|---|---|
| Queue | `queue()` adds (step id, user id) pairs to the session and registers commit and rollback hooks once per session. A rollback clears the queue | `backend/app/modules/organization/services/approval_mail.py:108`, `:120` |
| De-duplicate | On commit, repeated (step, user) pairs are collapsed | `backend/app/modules/organization/services/approval_mail.py:125` |
| Sender configured | When `SENDER_EMAIL` is not configured nothing is sent and the log records "Approval emails not sent: SENDER_EMAIL is not configured (N queued)." | `backend/app/modules/organization/services/approval_mail.py:128` |
| Pool | A thread pool of 4 workers, thread name prefix `approval-mail` | `backend/app/modules/organization/services/approval_mail.py:52` |
| Send | `send_now` opens its own session and returns without sending when the link is already unusable (section 5), the user has no email, or the user has notifications switched off (`notifications_enabled`). Otherwise it sends through the Graph mail sender with the sender name "Premnathrail ERP". It never raises; a failure is logged | `backend/app/modules/organization/services/approval_mail.py:139` |

The unusable-link test runs again at send time, so a mail for a step that was decided between commit and send is dropped (`backend/app/modules/organization/services/approval_mail.py:148`). There is no retry, no delivery record and no "resend" route.

## 4. The email

`build_email` produces the subject and HTML body (`backend/app/modules/organization/services/approval_mail.py:335`).

| Part | Content | Source |
|---|---|---|
| Subject | "Approval needed: {reference or title}", cut to 250 characters | `backend/app/modules/organization/services/approval_mail.py:357` |
| Greeting | "Hello {name}," then "{type label} {reference or title} is waiting for your approval." | `backend/app/modules/organization/services/approval_mail.py:345` |
| Acting notice | When the recipient is not the step's named approver: "You are deciding on behalf of {name} (delegation / escalation)." | `backend/app/modules/organization/services/approval_mail.py:341` |
| Details table | Document, Reference, Title, Amount (when set), Requested by, Submitted (India time, "%d %b %Y, %I:%M %p"), Your stage, Decide by (when the step has a due time), then every non-empty context field of the type; empty values are dropped. Formatting: amounts as "₹ 1,234.00" (`money`), booleans Yes or No, choices in words, users by name, numbers with thousands separators; the "Amount" row comes from the request amount and the context field `amount` is skipped (`backend/app/modules/organization/services/approval_mail.py:197`, `:204`, `:240`) | `backend/app/modules/organization/services/approval_mail.py:219`, `:189` |
| Lines table | Optional, from a provider registered for the document type. At most 25 rows; more shows "+ N more line(s) — open the document in the portal to see all." Providers are the Procurement, Accounts and HR modules (HR supplies the leave request lines) | `backend/app/modules/organization/services/approval_mail.py:50`, `:167`, `:290` |
| Earlier decisions | One line per approved, rejected or returned step: stage, status, decider and comment | `backend/app/modules/organization/services/approval_mail.py:247`, `:314` |
| Buttons | "Approve" (green) and "Reject" (red), each a link to the confirm page with `d=approve` or `d=reject` | `backend/app/modules/organization/services/approval_mail.py:349` |
| Footer | "The button opens a short page where you can add a comment and confirm. A reason is needed to reject. The link works for 72 hours and only for you — please don't forward this email." and a link "Open the document in the portal". The link is the type's page template with the signed record reference, or `/dashboard/approvals` for a type without a page. A purchase requisition's template carries `?from=approval`, and the requisition page then opens on its Details tab (not on the lines or the Procurement tab) with the approval buttons and a Back link to the requisition approval list | `backend/app/modules/organization/services/approval_mail.py:269`, `:351`, `backend/app/modules/p2p/approvals.py:439`, `frontend/src/app/dashboard/p2p/[id]/page.tsx:269`, `:326`, `:639` |

A line provider receives the reader (the approver the mail is for) so it can hide what that person may not see. A provider that raises is logged and the mail is sent without lines (`backend/app/modules/organization/services/approval_mail.py:173`, `:258`). The email has no Return button: returning for changes (which now asks for a reason on some types and where the document goes afterwards) is available only in the portal (`backend/app/modules/organization/routes/approval_mail.py:111`).

## 5. The token

| Property | Value | Source |
|---|---|---|
| Content | `sid` (step id), `uid` (user id), `purpose` = `approval_mail`, `iat`, `exp` | `backend/app/modules/organization/services/approval_mail.py:57`, `backend/app/auth/jwt_handler.py:62` |
| Signing | HS256 with a key derived per purpose from the application secret by HMAC-SHA256, so a token of one purpose is not valid for another | `backend/app/auth/jwt_handler.py:54`, `:59` |
| Lifetime | `TOKEN_HOURS = 72` hours from the moment the mail is built | `backend/app/modules/organization/services/approval_mail.py:47` |
| Verification | `read_token` accepts a token only when it decodes with purpose `approval_mail` and both `sid` and `uid` are integers; a forged, altered, expired, wrong-purpose or malformed token returns nothing | `backend/app/modules/organization/services/approval_mail.py:65` |
| Older tokens | Tokens signed with the raw secret before the per-purpose keys are accepted until `LEGACY_KEY_ACCEPT_UNTIL` (`backend/app/auth/jwt_handler.py:43`), when issued before `LEGACY_KEY_ISSUED_BEFORE` (`:46`), so no mailed link dies early | `backend/app/auth/jwt_handler.py:40`, `:43`, `:46` |

**The token is not single-use.** The code keeps no table of used tokens. The link stops working by itself when the step is no longer pending for that person: decided, skipped, moved to someone else, request cancelled or finished. A repeated click after a decision shows the reason instead of deciding again (`backend/app/modules/organization/services/approval_mail.py:11`).

The same person can open the same token again until one of the conditions in `link_problem` becomes true. The messages are the following (`backend/app/modules/organization/services/approval_mail.py:83`).

| Condition | Message | Source |
|---|---|---|
| Step or user not found | "This approval no longer exists. Open My Approvals in the portal to see what is waiting for you." | `backend/app/modules/organization/services/approval_mail.py:88` |
| User inactive | "Your portal account is inactive, so this link can't be used. Ask an admin to reactivate it." | `backend/app/modules/organization/services/approval_mail.py:90` |
| Request not pending | "{ref} is already {status} — nothing left to decide." | `backend/app/modules/organization/services/approval_mail.py:94` |
| Step decided | "{ref} was already {status} at stage '{stage}' by {name}[ on {date}]." | `backend/app/modules/organization/services/approval_mail.py:97` |
| Step not current or not pending | "Stage '{stage}' of {ref} is no longer waiting for a decision." | `backend/app/modules/organization/services/approval_mail.py:99` |
| The user is no longer approver, delegate or escalation target | "{ref} is no longer waiting for you — it was moved to someone else or your delegation ended. Open My Approvals in the portal to see what is waiting for you." | `backend/app/modules/organization/services/approval_mail.py:100` |

The last condition uses the engine's `_via` test, so a delegate's link dies the moment the delegation ends (section 9).

## 6. The confirm page

The route is `/api/v1/approvals/email` (prefix `/approvals/email`, mounted under `/api/v1`) (`backend/app/modules/organization/routes/approval_mail.py:30`, `backend/app/main.py:865`).

| Method | Parameters | Behaviour | Source |
|---|---|---|---|
| GET | `t` (token), `d` (optional `approve` or `reject`) | Verifies the token, shows the form. Never changes data. `d` only highlights a button; any other value is ignored | `backend/app/modules/organization/routes/approval_mail.py:117` |
| POST | form fields `t`, `decision` (`approve` or `reject`), `comment` | Takes the decision (below) | `backend/app/modules/organization/routes/approval_mail.py:125` |

The token travels in the query string on GET and in a hidden form field `t` on POST, which posts to the bare path `/api/v1/approvals/email`, never in the URL path (`backend/app/modules/organization/routes/approval_mail.py:9`, `:104`).

**Page content.** Title "{Approve|Reject|Decide} {reference or title}", the line "Deciding as {name} (from your approval email).", the acting notice "You are deciding on behalf of {name}." when the recipient is not the named approver, the same details, lines and earlier decisions as the mail, a comment box (up to 2000 characters), the hint "A reason is required to reject." plus " A comment is required to approve this document type." when the type sets `comment_required_on_approve`, the buttons Approve and Reject, and the link "Open the document in the portal" with the text "to see everything, or return it for changes." (`backend/app/modules/organization/routes/approval_mail.py:81`).

**Decision (POST).**

1. The token and link are re-verified. An invalid or expired token gives HTTP 410 with the title "Link expired" and "This approval link is not valid or is older than 72 hours. Open My Approvals in the portal to decide it there." A link the step no longer allows gives HTTP 410 "Nothing to decide" with the section 5 message (`backend/app/modules/organization/routes/approval_mail.py:69`).
2. A decision other than approve or reject re-shows the form with "Press Approve or Reject." (`backend/app/modules/organization/routes/approval_mail.py:131`).
3. The comment is trimmed and cut to 2000 characters. The audit source is set to `email_link` and the acting user to the token's user, so the audit trail attributes the change to the approver, not to the request's user (`backend/app/modules/organization/routes/approval_mail.py:133`, `:137`).
4. `engine.decide` runs with `only_step_id` set to the one step in the token, so a second click of the same link can never approve the next stage after the first click activated it. Everything the portal enforces applies: named approver or delegate, four-eyes, Approve permission, distinct approvers, module rules, comment requirements and audit (`backend/app/modules/organization/routes/approval_mail.py:140`, `backend/app/modules/organization/services/approval_mail.py:14`).
5. On success the approver receives a notification (bell and Teams): "You approved|rejected {ref} from your email" with "You approved|rejected {ref} using the link in your approval email. If this wasn't you, tell an ERP admin now." This is the safeguard against a forwarded mail: whoever holds the mail can decide as that person, and the person is told of every email decision (`backend/app/modules/organization/routes/approval_mail.py:141`).
6. An engine refusal (HTTP exception) rolls back and re-shows the form with the engine's own message, for example the reject-without-comment message of [approval-engine-and-workflows.md](approval-engine-and-workflows.md) section 8. If the refusal made the link unusable, the "Nothing to decide" page is shown instead (`backend/app/modules/organization/routes/approval_mail.py:148`).
7. An unexpected error rolls back, is logged, and shows HTTP 500 "Could not save your decision": "Something failed on our side and nothing was changed. Open My Approvals in the portal and decide it there; if that fails too, tell the ERP admin." (`backend/app/modules/organization/routes/approval_mail.py:156`).
8. The success page states what follows: "It now goes to the next stage ({stage})." or "It now waits for the other approvers of this stage." or "That was the last stage — the document is fully approved." for approve, and "The requester has been told, with your reason." for reject. It links to the document (`backend/app/modules/organization/routes/approval_mail.py:162`).

The email link cannot return a document for changes. Only approve and reject are accepted (`backend/app/modules/organization/routes/approval_mail.py:131`).

### 6.1 Protection of the page

| Control | Behaviour | Source |
|---|---|---|
| No portal session | The path is added to the public paths of the request-protection middleware; the signed token is the gate | `backend/app/middleware/owasp.py:188`, `:190`, `:191` |
| Content security policy | The page sets `default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; base-uri 'none'`: inline styles only, no scripts, forms post back to the same site only, no framing | `backend/app/modules/organization/routes/approval_mail.py:39` |
| Page meta | `referrer` set to `no-referrer`, `robots` set to `noindex,nofollow` | `backend/app/modules/organization/routes/approval_mail.py:45` |
| No caching | The response carries `Cache-Control: no-store, no-cache, must-revalidate, private` and `Pragma: no-cache` | `backend/app/middleware/owasp.py:411`, `:412`, `:413` |
| Token and the injection scan | The `t=` value is removed from the URL before the injection scan, because a random token can match a pattern; the token is not logged | `backend/app/middleware/owasp.py:547`, `:550` |
| Log redaction | The token is blanked in the server access log by the shared redaction filter | `backend/app/modules/organization/routes/approval_mail.py:9`, `:35` |
| Escaping | Every dynamic value is HTML-escaped before it is placed in the page or the mail | `backend/app/modules/organization/routes/approval_mail.py:47`, `backend/app/modules/organization/services/approval_mail.py:280` |

How the middleware treats public paths in general is in [request-protection-and-headers.md](request-protection-and-headers.md).

## 7. Mail line providers

A module adds line items to the mail and the page with `register_email_lines(workflow_key, fn)`. `fn(db, request, reader)` returns `{"columns", "rows", "align"}` or nothing, and an optional `title` (default "Lines"). The provider modules are `app.modules.p2p.approval_mail_lines`, `app.modules.accounts.approval_mail_lines` and `app.modules.hr.approval_mail_lines` (the leave request type, `backend/app/modules/hr/approval_mail_lines.py:48`, `:70`); they are imported on first use and a provider that fails to import is logged (`backend/app/modules/organization/services/approval_mail.py:166`, `:172`, `:177`).

## 8. Delegation: the data

`approval_delegations` holds one row per hand-over (`backend/app/modules/organization/models/approval.py:168`).

| Field | Meaning | Source |
|---|---|---|
| `delegator_id` | The person whose approvals are handed over | `backend/app/modules/organization/models/approval.py:176` |
| `delegate_id` | The person who may decide in their place | `backend/app/modules/organization/models/approval.py:177` |
| `start_date`, `end_date` | Inclusive dates. Active while today is within both | `backend/app/modules/organization/models/approval.py:178` |
| `module_key` | Optional: only one module's approvals | `backend/app/modules/organization/models/approval.py:180` |
| `workflow_key` | Optional: only one document type | `backend/app/modules/organization/models/approval.py:181` |
| `reason` | Optional free text, at most 300 characters | `backend/app/modules/organization/models/approval.py:182` |
| `is_active` | False once ended | `backend/app/modules/organization/models/approval.py:183` |
| `created_by_id` | Who set it up | `backend/app/modules/organization/models/approval.py:184` |

When both module and type are empty the delegation covers all approvals. When both are set both filters apply (`backend/app/modules/organization/services/approval_engine.py:696`).

### 8.1 Delegation state

| From | To | Trigger | Source |
|---|---|---|---|
| (none) | `upcoming` | Created with a start date after today | `backend/app/modules/organization/routes/delegations.py:34` |
| (none) | `active` | Created with today within the dates | `backend/app/modules/organization/routes/delegations.py:34` |
| `upcoming` | `active` | The start date arrives (computed, no job) | `backend/app/modules/organization/routes/delegations.py:34` |
| `active` | `ended` | The end date passes (computed) | `backend/app/modules/organization/routes/delegations.py:34` |
| `upcoming` or `active` | `ended` | "End now" sets `is_active` false | `backend/app/modules/organization/routes/delegations.py:132` |

The state is computed on read: `ended` when not active or past the end date, `upcoming` when the start is after today, otherwise `active`. No job changes delegations. The date used is the server's local date (`date.today()`) (`backend/app/modules/organization/routes/delegations.py:33`, `backend/app/modules/organization/services/approval_engine.py:690`).

## 9. Delegation: effect on approvals

| Effect | Behaviour | Source |
|---|---|---|
| Deciding | A user may decide a pending step addressed to the delegator when an active delegation (today within the dates, matching module and type) names the user as delegate. The step's `via` is `delegation` and the audit text reads "(on behalf of {delegator})" | `backend/app/modules/organization/services/approval_engine.py:703`, `:718`, `:1055` |
| Inbox | Pending requests of every delegator with an active delegation to the user appear in the user's "Waiting for me" | `backend/app/modules/organization/services/approval_engine.py:1538` |
| Notification and mail at activation | When a stage activates, each active delegate of each approver is notified and mailed together with the approver | `backend/app/modules/organization/services/approval_engine.py:773` |
| Already pending steps | Notifications and mails are queued only when a stage activates, a step escalates or is reassigned. A delegation created after the step became pending therefore sends no notification and no mail, but while it is active the step shows in the delegate's "Waiting for me" list. A mail link works only for a person `_via` accepts, so a delegate's link works only while the delegation is active | `backend/app/modules/organization/services/approval_engine.py:773`, `:1538`, `:718` |
| Sidebar | A user who is a delegate today sees My Approvals | `backend/app/modules/organization/services/approval_engine.py:1600` |
| Panel | The panel shows "You are deciding on behalf of {name}." | `frontend/src/components/shared/ApprovalPanel.tsx:194` |

A delegation does not widen authority. The delegate is still held to every check of the engine (`backend/app/modules/organization/services/approval_engine.py:1008`):

- the Approve permission of the tab, when the workflow requires it (the screens say "They still need the module's Approve permission where the workflow requires it.");
- four-eyes: a delegate who raised or prepared the document cannot approve it;
- "Different person per stage".

Delegation is not transitive. `_via` looks only at delegations from the step's own approver, so a delegate's own delegate cannot act, and the delegations of an escalation target or an "also allowed" holder are not consulted (`backend/app/modules/organization/services/approval_engine.py:711`).

Delegation never lets an administrator decide through the back door. An administrator who sets up another person's delegation may not make themselves the delegate (section 11), and `reassign_step` refuses a target who has delegated to the acting administrator (`backend/app/modules/organization/services/approval_engine.py:1178`).

## 10. Delegation routes

All paths are under `/api/v1`. Router prefix `/organization/delegations` (`backend/app/modules/organization/routes/delegations.py:19`, `backend/app/main.py:866`).

| Method and path | Permission | Purpose | Source |
|---|---|---|---|
| GET `/organization/delegations/mine` | Signed in | Delegations where the user is delegator or delegate, newest start first | `backend/app/modules/organization/routes/delegations.py:76` |
| GET `/organization/delegations` | Delegations › View | Everyone's delegations. Otherwise HTTP 403 "You need Organization › Delegations › View to see everyone's delegations — your own are under My Approvals." | `backend/app/modules/organization/routes/delegations.py:86` |
| POST `/organization/delegations` | Signed in for the user's own; Delegations › Create for someone else's | Create a delegation | `backend/app/modules/organization/routes/delegations.py:94` |
| POST `/organization/delegations/{id}/end` | The delegator, the creator, or Delegations › Edit | End a delegation | `backend/app/modules/organization/routes/delegations.py:125` |

There is no delete route. A delegation can only be ended; the row and its audit entries stay.

The tab `delegations` carries the actions View, Create, Edit and Delete in the permission registry (`backend/app/core/permission_registry.py:70`). Delete is not used by any route in this file.

## 11. Who can delegate, and the rules

| Rule | Status and message | Source |
|---|---|---|
| Anyone signed in may delegate their own approvals; no tab permission is needed | none | `backend/app/modules/organization/routes/delegations.py:96` |
| Setting up someone else's delegation needs Delegations › Create | 403 "You can only delegate your own approvals. Setting up someone else's needs Organization › Delegations › Create." | `backend/app/modules/organization/routes/delegations.py:97` |
| The delegator must exist | 404 "The person whose approvals are being delegated was not found." | `backend/app/modules/organization/routes/delegations.py:100` |
| When setting up someone else's delegation, you cannot name yourself as delegate | 403 "You can't make yourself the delegate when setting up someone else's delegation. Pick another person, or ask them to delegate to you themselves in My Approvals." | `backend/app/modules/organization/routes/delegations.py:102` |
| End date on or after start date | 422 "The end date ({dd-mm-yyyy}) is before the start date ({dd-mm-yyyy}). Pick an end date on or after the start date." | `backend/app/modules/organization/routes/delegations.py:47` |
| Not to yourself | 422 "Pick someone else — you can't delegate to yourself." | `backend/app/modules/organization/routes/delegations.py:50` |
| Delegate must be an active user | 422 "The person picked to approve in your place is not an active user. Pick an active colleague as the delegate." | `backend/app/modules/organization/routes/delegations.py:53` |
| Module must exist | 422 "Unknown module '{key}'. Pick a module from the list, or leave it empty for all modules." | `backend/app/modules/organization/routes/delegations.py:56` |
| Type must exist | 422 "Unknown approval type '{key}'. Pick a document type from the list, or leave it empty for all types." | `backend/app/modules/organization/routes/delegations.py:58` |
| No mutual delegation for overlapping dates | 409 "{name} has already delegated to this person for overlapping dates — two people can't delegate to each other at the same time." Checked for any active reverse delegation whose dates overlap, whatever its scope | `backend/app/modules/organization/routes/delegations.py:60` |
| Ending: delegator, creator or Delegations › Edit | 403 "Only the person who delegated (or someone with Delegations › Edit) can end it." | `backend/app/modules/organization/routes/delegations.py:130` |
| Unknown delegation | 404 "Delegation not found — reload the page." | `backend/app/modules/organization/routes/delegations.py:129` |

There is no limit on the length of a delegation, on how many delegations one person may have, or on a start date in the past. The module and type values are not checked against each other: a type from a different module than the chosen module is accepted and simply matches nothing beyond the type.

Audit entries: entity `approval_delegation`, action `created` ("{user} delegated approvals of {delegator} to {delegate} from {start} to {end}") and `ended` ("{user} ended the delegation of {delegator}'s approvals to {delegate}"), tab `delegations` (`backend/app/modules/organization/routes/delegations.py:116`, `:133`). The delegate is not notified when a delegation is created.

## 12. Screens

| Screen | Route | Purpose | Source |
|---|---|---|---|
| My Approvals › My delegations | `/dashboard/approvals` (tab "My delegations") | A user's own delegations. Card "Delegate my approvals" and "+ New delegation". Each row shows "You → {delegate}" or "{delegator} → you", dates, scope ("All approvals", "{module} (all)" or the document type), reason, state (active, upcoming, ended) and "End now" for the delegator while not ended | `frontend/src/app/dashboard/approvals/page.tsx:142`, `:164`, `:170` |
| Delegations | `/dashboard/organization/delegations` | Everyone's delegations in a table: Away, Delegate, From, To, For, Reason, Status. "Show ended" checkbox. "+ New delegation" with Create; "End now" with Edit | `frontend/src/app/dashboard/organization/delegations/page.tsx:72`, `:83`, `:87`, `:100` |
| New delegation popup | Popup | Fields below | `frontend/src/components/organization/DelegationForm.tsx:20` |

The My delegations card text: "While you're away, the delegate can decide anything waiting for you in the chosen dates. They still need the module's Approve permission where the workflow requires it. Every decision records that it was made on your behalf." (`frontend/src/app/dashboard/approvals/page.tsx:149`). The Organization page text: "While a delegation is active, the delegate can decide every approval addressed to the person who is away (all modules, one module, or one document type). Decisions show “as delegate” in the approval history." (`frontend/src/app/dashboard/organization/delegations/page.tsx:68`).

**New delegation popup.** Title "New delegation"; subtitle "Someone else decides your approvals while you are away" (own) or "Someone else decides a person’s approvals while they are away" (for others). Fields: "Whose approvals" (only for others, one user), "Approved by (delegate)" (one user, hint "The delegate still needs the module's Approve permission where the workflow requires it."), "From" and "To" (default today), "For" (All approvals, "{module} — all", or "{module} — {type}"), "Reason" (placeholder "e.g. On leave"). Buttons Cancel and "Add delegation". The form keeps a draft per variant (`org-delegation-new-others` or `org-delegation-new-self`) (`frontend/src/components/organization/DelegationForm.tsx:36`, `:60`, `:73`, `:84`). The Organization page adds the client messages "Pick whose approvals are being delegated." and "Pick the delegate." (`frontend/src/app/dashboard/organization/delegations/page.tsx:52`).

Client calls: `/organization/delegations/mine`, `/organization/delegations`, POST `/organization/delegations`, POST `/organization/delegations/{id}/end`, `/approvals/types` for the type picker (`frontend/src/lib/api.ts:5295`).

## 13. Who can do what

| Action | Needs | Source |
|---|---|---|
| Open an approval link from a mail | The token only (mailed to one person, 72 hours) | `backend/app/modules/organization/routes/approval_mail.py:69` |
| Decide through the link | Be a current approver, delegate or escalation target of that step, plus every engine check | `backend/app/modules/organization/services/approval_mail.py:100` |
| Delegate own approvals | Signed in | `backend/app/modules/organization/routes/delegations.py:96` |
| Delegate for another person | Delegations › Create (not to oneself as delegate) | `backend/app/modules/organization/routes/delegations.py:97`, `:102` |
| See all delegations | Delegations › View | `backend/app/modules/organization/routes/delegations.py:88` |
| End a delegation | Delegator, creator, or Delegations › Edit | `backend/app/modules/organization/routes/delegations.py:130` |

Data scope does not apply to delegations; they are people-to-people records.

## 14. Rules and limits

- Token lifetime 72 hours; token not single-use; usability is re-evaluated on every request.
- Comment on the confirm page: 2000 characters (`backend/app/modules/organization/routes/approval_mail.py:107`, `:133`).
- At most 25 line rows in a mail (`backend/app/modules/organization/services/approval_mail.py:50`).
- Delegation reason at most 300 characters (model column); the form and route apply no explicit length check.
- A delegation is mutual-free only for direct reverses; longer chains (A to B, B to C, C to A) are not detected.

## 15. Code observations

1. **"One-time use" is by state, not by token.** A leaked mail can be opened repeatedly for 72 hours, and a second device can decide as long as the step is still pending for the person. The notification "You approved … from your email" is the detection control (`backend/app/modules/organization/routes/approval_mail.py:141`).
2. **No resend and no delivery record.** A failed or filtered mail is only logged; the approver can still use My Approvals (`backend/app/modules/organization/services/approval_mail.py:154`).
3. **Silent when the sender is not configured.** Without `SENDER_EMAIL` no approval mail is sent and only an info log line is written (`backend/app/modules/organization/services/approval_mail.py:128`).
4. **Two base URLs.** The confirm-page link uses `APP_BASE_URL` and the portal links use `FRONTEND_URL` (`backend/app/modules/organization/services/approval_mail.py:79`, `:272`). Their live values are not recorded here.
5. **Server-local date for delegations.** Delegation activity uses `date.today()` of the server, whereas the access-governance code uses India time explicitly (`backend/app/modules/organization/services/approval_engine.py:690`, `backend/app/modules/main/services/grc.py:25`). Around midnight in another server time zone, the day on which a delegation starts or ends can differ from the company's day.
6. **No notification on creation.** The delegate learns of a delegation only when a stage activates or by opening the inbox (`backend/app/modules/organization/routes/delegations.py:109`).
7. **Delete permission unused.** The tab offers Delete but no route uses it (`backend/app/core/permission_registry.py:70`).
8. **Mail module imports engine privates.** `link_problem` calls `engine._via` (`backend/app/modules/organization/services/approval_mail.py:100`).

## 16. Open questions

- Whether `SENDER_EMAIL`, `APP_BASE_URL` and `FRONTEND_URL` are set correctly in production is a live setting not verifiable from code.
- Whether the Defender link scanner or the mail gateway in use rewrites or pre-fetches the links (harmless by design for GET) was not tested.
- Whether a delegation maximum period is wanted by the owner is not recorded in code.
