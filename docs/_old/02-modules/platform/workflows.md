---
doc_id: ERP-WF-PLT-001
title: Platform: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-26
review_cycle: Monthly
---

# Platform: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  A[Sign in with Microsoft] --> B[App password]
  B --> C[Roles + extra grants + data scope]
  C --> D[Work in a module]
  D --> E[Submit for approval]
  E --> F[Approve, reject or return]
  F --> G[Audit trail + notifications]
  H[Nightly jobs and monitor] --> C
  H --> E
```
Figure 1: How a person enters the portal, gets access, works and is held to approval and audit. Text equivalent: sections 2.1 to 2.9.

## 2. Processes

### 2.1 Sign in and session
**Trigger:** a person opens the portal, or Teams opens the portal tab. **Actors:** user, Microsoft Entra ID. **Result:** a session with an access token and a refresh token.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | Opens the portal | Browser calls `/auth/microsoft-login`; a random state is put in a signed, HttpOnly, SameSite=Lax cookie `oauth_state` (10 minutes, nothing stored on the server); redirect to Microsoft with the account picker | 2 |
| 2 | User | Signs in at Microsoft | Microsoft returns to `/auth/callback` | 3 |
| 3 | System | Checks state, domain (`DOMAIN_EMAIL`), HR exit, active flag | A new user is created with role `user` and no access; an HR record waiting for that email is linked | 4 |
| 4 | System | Updates name, phone, office location; department and designation unless HR locked them; looks up the manager; links branch and department; applies `PORTAL_ADMIN_EMAIL` | Sign-in event logged | 5 |
| 5 | System | Issues access token (15 minutes default) and refresh token (30 days sliding), starts the session locked | Browser goes to the page asked for | App lock 2.2 |
| 6 | Browser | On a 401 calls `/auth/refresh` once | Old refresh row revoked, new one issued; lock state kept | repeat |
| 7 | User | Signs out | Refresh session revoked, cookies cleared, sign-out logged | end |

**Teams:** the tab sends a Teams token to `/auth/teams-token`; the same domain, exit and active checks apply. The popup flow hands the session back with a one-time code valid 120 seconds.

**States of a session:** live, revoked (rotated, logout, idle, limit, admin revoke, deactivation), expired. A revoked session stops its access token at once.

**Exceptions and controls (messages the user sees):**
| Situation | Message or result | Recovery |
|---|---|---|
| Email outside company domain | `/login?error=unauthorized` | Use the company account |
| Account deactivated | `/login?error=inactive` | Ask an admin to activate it |
| Exited in HR | `/login?error=exited` | HR completes a joining event in HR > Lifecycle |
| Sign-in state missing, expired or from another browser | 400 "The sign-in state could not be verified: the sign-in window expired (10 minutes) or was started in another browser. Open the portal and sign in again." | Start sign-in again |
| Email linked to another Microsoft account | "This email is linked to a different Microsoft account - ask the portal admin to re-link it in Users." (verify: where shown) | Ask admin |
| Refresh cookie reused | 401 "Invalid or expired refresh token" | Sign in again |
| Session revoked | 401 "Your session was signed out - sign in again." | Sign in again |
| Idle timeout passed | 401 "Signed out after inactivity - sign in again." | Sign in again |

### 2.2 App password lock
**Trigger:** every new sign-in, idle time (15 minutes default), Lock now. **Actors:** user. **Result:** the session is unlocked or stays locked (API answers 423).

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User | First time | 423 "Set your app password to continue" and the set-password screen (minimum length from policy) | 3 |
| 2 | User | Next times | 423 "The portal is locked - enter your app password to continue." | 3 |
| 3 | User | Enters the password | Unlocks; 5 wrong tries lock the password for 15 minutes | work |
| 4 | User | Forgot it | Clicks forgot: a temporary password is emailed (valid 15 minutes, resend after 120 seconds); entering it forces a new password (state reset) | 3 |
| 5 | Admin | Helps a user who cannot reset | Security & Sessions sends the reset mail | 4 |

Activity counts only when the browser says the person really used the page (header `X-User-Active`); background polling does not keep a laptop unlocked.

### 2.3 Give a person access
**Trigger:** a new joiner, a job change. **Actors:** admin or a person with Role & Permissions edit. **Result:** the user holds roles, extra grants and a data scope.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Admin | Creates or copies a role (Role & Permissions > Permissions tab), ticks tabs and actions | Unknown grants are refused (422 with the names); built-in presets are copy-only | 2 |
| 2 | Admin | Sets Data access per module (and Edit scope) | Only values from the list; a non-admin cannot give wider access than their own | 3 |
| 3 | Admin | Sets Notifications on the role (events and channels) | Saved on the role | 4 |
| 4 | Admin | Adds people on the role's Users tab or the user's Roles | Checks: not self, not an admin account (non-admin actor), no escalation, Segregation of Duties check | 5 |
| 5 | System | If a high-risk conflict is added without a reason | 409 "Segregation of Duties conflict for <name>: ... enter a mitigation reason ... or give the conflicting duty to someone else." | enter reason |
| 6 | System | Saves, audits, tells the user "Your access changed" (bell) and holders of the role-changed events | Effective permissions cache cleared | end |

**Extra grants and validity:** an admin may give a single grant to one person (Extra permissions) and set valid from and to on a role or grant. The nightly job removes expired access and tells the user and admins.

**Exceptions:** "You can't assign the role '<role>' - it grants N permission(s) you don't hold yourself"; "You can't change your own roles, extra permissions or approval flags"; "'<role>' is still assigned to N user(s). Remove it from them first".

### 2.4 Leaver and deactivation
**Trigger:** HR marks an exit, a person leaves the Microsoft tenant, or an admin deactivates.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | HR | Completes an exit | Sessions revoked; account cannot sign in | 2 |
| 2 | Nightly job (02:00 IST) | Syncs Microsoft users | Users no longer in the tenant, or not company domain, are deactivated and sessions revoked; an exited user is never re-activated | 3 |
| 3 | Admin | Deactivates a user (Users > Edit) | Sessions revoked; audit row `deactivated`; users with the event told | 4 |
| 4 | Admin | Activates a user | Refused 409 for an exited user with the HR instruction; otherwise audit row `activated` | end |
| 5 | Admin | Hands open approvals of the leaver to someone | Reassign approver, or HR handover (`reassign_pending`) | end |

**Re-activation rule:** the sync switches a user on only when its own last audit row for them is `azure_deactivated` or an admin last activated them. A user an admin deactivated stays off.

### 2.5 Approval: submit, decide, cancel
**Trigger:** a module submits a record. **Actors:** requester, approvers, delegates, admin (reassign only). **Result:** the record is approved, rejected, returned or cancelled and the module sets its own status.

```mermaid
flowchart TD
  S[Submit] --> O{Workflow on?}
  O -- no --> AP[Approved at once]
  O -- yes --> P[Plan stages: rule, conditions, approvers]
  P --> N{Nobody for a stage?}
  N -- yes, not skippable --> E[422 reason + where to fix]
  N -- ok --> ST[Stage 1 pending: bell, Teams, email]
  ST --> D{Decision}
  D -- approve --> NX{More stages?}
  NX -- yes --> ST2[Next stage pending]
  NX -- no --> AP
  D -- reject --> RJ[Rejected]
  D -- return --> RT[Returned to requester]
  ST --> LATE[Late: escalate]
  LATE --> D
  ST --> CX[Requester cancels]
```
Figure 2: Approval life of one document. Text equivalent in the table.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Requester | Submits the record in its module | `engine.submit`: one live request per document (409 if one waits); stages planned from the workflow; stage with no approver stops the submit unless skippable | 2 |
| 2 | System | Activates the first stage | Steps become pending; approvers and their active delegates get a bell (and Teams) notice and an approval email | 3 |
| 3 | Approver, delegate or escalation target | Opens My Approvals > Waiting for me, or the email link | Sees details; Approve, Reject or Return | 4 |
| 4 | System | Checks: named approver or delegate or escalation target or "also allowed" holder; different person per stage; four-eyes; Approve grant when required; module rule; comment rules | Refuses with the real reason, or records the decision with the way it was taken (direct, delegation, escalation, authority) | 5 |
| 5 | System | Stage in mode "any" skips the other approvers; mode "all" waits for everyone | Next stage activated, or request finished | 6 |
| 6 | System | Finishes: sets status, calls the module's `on_decided`, tells the requester ("approval_decided", bell only) | Audit rows for each action | end |
| 7 | Requester | Withdraws a pending request | Cancel allowed for requester, admin or holder of Cancel on the tab; module may force-cancel when the record is deleted | end |

**States:** request `pending` > `approved` / `rejected` / `returned` / `cancelled`; step `waiting` > `pending` > `approved` / `rejected` / `returned` / `skipped` / `cancelled`. A resubmission after return or reject is a new request with the next revision number; the old one stays as history.

**Escalation:** a stage may set "escalate after N hours" and a target (the late approver's reporting manager, department head, Partner, Director, specific users). The job `approval_escalations` runs at minute 5 of every hour; it adds the targets (never the requester, the late approver or anyone barred by four-eyes), tells them, mails them and tells the late approver "Overdue approval".

**Delegation:** a person delegates for a date range in My Approvals > My delegations (Delegate my approvals), for all modules, one module or one document type. The delegate may decide steps addressed to the delegator and is notified at activation. End now stops it.

**Email approval:** the mail has details and two buttons. A button opens a page showing details and a comment box; only Confirm (a POST) decides. The link names one step and one person, lasts 72 hours and stops working when that step is no longer pending for that person.

**Reassign approver (admin):** for a stuck step an admin gives a written reason and picks another active person. The admin never decides it. The new approver gets a notice and a mail; the trail records who moved it and why.

**Exceptions and controls (real messages):**
| Situation | Message |
|---|---|
| Document already waiting | 409 "<ref> is already waiting for approval - cancel that request first if you need to change it." |
| No approver found | 422 "Can't submit for approval - Stage '<name>': <reason and where to fix, e.g. Department 'Stores' has no head at <name>'s plant - set one in Organization > Department.>" |
| All stages skipped | 422 "...nobody could be found to approve it, and a document is never approved without an approver." |
| Not the approver | 403 "This request is waiting for <names> at stage '<stage>' - you're not an approver of it (nor their delegate)." Admins also read how to Reassign approver. |
| Own request | 403 "You can't approve your own request - someone else has to (four-eyes rule)." |
| Earlier stage by same person | 403 "You already approved an earlier stage of this request - each stage needs a different person." |
| Missing grant | 403 "You're the approver, but you don't hold the 'Approve' permission on <Module> > <Tab>. Ask an admin to add it to your role" |
| Reject without comment | 422 "Write a comment saying why you reject it - the requester needs it to fix the request." |
| Already decided | 409 "This request is already <status> - nothing left to decide. Reload the page." |
| Old email link | Page "Nothing to decide" or "Link expired" with a link to My Approvals |

### 2.6 Edit an approval workflow
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Admin or editor | Approval Workflows > a document type > edit stages (rule, mode, conditions, escalation) | Pickers show names, not codes | 2 |
| 2 | Editor | Preview as a chosen requester, or Check the edit | Shows who would approve and lists blocking issues (nobody can submit, a stage nobody can pass, editor names themselves) | 3 |
| 3 | Editor | Saves | 422 "Add at least one stage - or switch the workflow off ..."; 422 "Not saved - <issues>"; 403 "Only an admin can change ... these switches remove approval controls" for the four switches | 4 |
| 4 | System | Saves, writes history, tells holders of "Approval workflow changed" | Applies to documents submitted from now on | end |
Reset to default needs the Reset action; it throws away the customisation.

### 2.7 Background jobs and monitoring
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Scheduler (Asia/Kolkata) | Starts a job at its time | A `job_runs` row `running`; a database advisory lock stops a second copy (status `skipped`) | 2 |
| 2 | Job | Runs | Result rows and summary stored; errors logged during the run mark it failed | 3 |
| 3 | System | Two failures in a row | Bell "Background job failing" to every active admin | 4 |
| 4 | Admin | System Monitor > jobs: run now (only jobs that are safe to re-run); open run history | Runs on a background thread, returns at once | end |
| 5 | System | After a restart | A job due in the last hour with no run since is run once a minute after start | end |
| 6 | Job `basis_log_prune` | 01:15 | Deletes job runs, system errors and refused requests older than 90 days | end |

System errors show the user "Something went wrong on the server ... report this error reference to support: <ref>"; the reference opens in System Monitor > System errors with the technical detail. Refused requests (403) are listed with the permission that was missing.

Scheduled jobs started by the application (source `app/main.py` and `core/jobs.py`; times in IST):
| Job id | Time | Purpose |
|---|---|---|
| `approval_escalations` | every hour at :05 | Escalate overdue approval steps |
| `access_governance_daily` | 00:30 | Remove expired access, remind reviewers |
| `hr_lifecycle_apply` | 00:30 | Apply effective-dated HR changes |
| `basis_log_prune` | 01:15 | Prune logs over 90 days |
| `azure_user_sync` | 02:00 | Nightly Microsoft user sync |
| `maintenance_pm_scheduler` | 06:00 | Generate preventive maintenance work orders |
| `maintenance_amc_reminders` | 06:15 | AMC and warranty reminders |
| `erp_contract_scheduler` | 06:20 | Service contract expiry, renewal, billing |
| `accounts_bank_guarantee_reminders` | 07:00 | Bank guarantee reminders |
| `activity_followup_reminders` | 08:00 | CRM follow-up reminders |
| `po_overdue_reminders` | 08:30 | PO overdue reminders |
| `accounts_collection_reminders` | 08:45 | Collection reminders |
| `rfq_reminders`, `hr_reminders` | 09:00 | RFQ quote and HR reminders |
| `pm_reminders` | 09:15 | Project task reminders |
| `design_reminders` | 09:30 | Design reminders |
| `rnd_review_reminders`, `gauge_calibration_reminders` | 09:40 | R&D review and gauge calibration reminders |
| `rnd_task_reminders`, `quality_reminders` | 09:45 | R&D task and quality reminders |
| `store_jobwork_reminders` | 09:50 | Job work reminders |
| `erp_sla_reminders` | every hour at :20 | Service request SLA reminders |

The generated list [Scheduled jobs](../../12-reference/scheduled-jobs.md) shows only the 16 jobs labelled in `JOB_INFO`; the table above is read from `main.py`. verify: the six unlabelled ids appear in System Monitor by id.

### 2.8 Settings change (module gear)
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | User with module access | Opens the module Settings gear | Values with their code default and help text | 2 |
| 2 | Admin or holder of `<module>:settings:edit` | Changes values and saves | All values validated first; one bad value saves nothing (422 naming field, rule and fix); concurrent save gives 409 | 3 |
| 3 | System | Stores only values that differ from the default; audit row "Label: old > new" | Saving the default back deletes the row | end |
Others see 403 "Only admins or users granted Settings > Edit in the <module> permission matrix can change these settings - ask an admin."

### 2.9 Organization setup and Partners
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Admin or Info editor | Creates company info once; edits details; legal, registration and tax fields need the Legal feature grant | 409 "Company info already exists"; 403 for legal fields without the grant | 2 |
| 2 | Info editor | Adds financial years | 400 "End date must be on or after the start date"; further financial-year rules give their own messages (verify: list in `company.py` lines 320-470) | 3 |
| 3 | Branches editor | Creates plants (unique plant code), addresses, user assignments, cost centers | 409 "Plant code '<code>' already exists" | 4 |
| 4 | Department editor | Adds departments, members, who each member reports to (feeds approval rules) | Membership is the user's department field | 5 |
| 5 | Partners editor | Info > Partners: picks active users | Inactive users refused; a non-admin cannot add or remove themselves; audit row; holders of "Partners changed" told | end |
| 6 | Branches editor | Deletes a plant | 409 "Can't delete plant '<name>' - it is used by <counts>. Set the plant to Inactive instead" | set Inactive |

### 2.10 Access review
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Reviews editor | Starts a review with a period name and optional due date | One line per role or extra grant of each active non-admin user, assigned to the reporting manager; managers told (bell, Teams) | 2 |
| 2 | Reviewer | Keep or Revoke each line; a reason is required to revoke | Revoke removes the access and audits it; own line refused | 3 |
| 3 | Daily job | Reminds reviewers of undecided lines due in 3 days or overdue | Teams reminder | 4 |
| 4 | Reviews editor | Closes the review | Decisions frozen | end |
Exceptions: 409 "An open access review for '<period>' already exists"; 403 "You can't recertify your own access, even as an admin."

## 3. Notifications raised
Full list: [Notification events](../../12-reference/notification-events.md).
| Event | Who | Channel |
|---|---|---|
| Approval needed (`approval`) | Approver and active delegates | Bell always; Teams by default; email link |
| Approval decided (`approval_decided`) | Requester (not if they decided) | Bell |
| Escalated and Overdue approval | Escalation targets; the late approver | Bell, Teams, email |
| Your access changed (`access_changed`) | The person whose roles, grants or data access changed | Bell |
| Role permissions changed, Role holders changed, User deactivated or reactivated, Approval workflow changed, Partners changed, Legal or tax details changed, Financial year changed | Holders of the matching view grant (actor excluded) | Role-chosen; default bell (Partners: bell and Teams) |
| Background job failing (`job_failed`) | Active admins | Bell |
| Access expired (`access_expired`) | The user and admins | Bell |
| Access review, SoD risk accepted | Reviewers; Partners | Bell and Teams; bell |

## Open points
- verify: the approval email is sent by the same Graph sender mailbox as other mails (`SENDER_EMAIL`); the content template is in `approval_mail.py` and was not walked line by line.
- verify: the Teams push needs the Teams app catalogue id from the manifest; failures are only logged.
- verify: what the Cockpit screen shows (`analytics/cockpit`) was not documented here.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Authorization architecture](authorization-architecture.md) · [Access and permissions](access-and-permissions.md)
- [Approval types](../../12-reference/approval-types.md) · [Scheduled jobs](../../12-reference/scheduled-jobs.md) · [Monitoring](../../09-operations/monitoring-alerting.md)
