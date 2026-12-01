---
doc_id: ERP-AUD-005
title: Access review and governance
category: Audit and compliance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, department heads, reporting managers, auditors
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Access review and governance

## 1. Purpose
Access that is right on the day it is given drifts as people change jobs. This document describes the features that keep access under control: time-boxed access, periodic access reviews, the Access Risk (SoD) screen, the refused-request log and the daily governance job. Code: `backend/app/modules/main/services/grc.py`, `backend/app/modules/main/routes/grc.py`, `backend/app/core/jobs.py`.

## 2. Features at a glance
| Feature | Screen (Organization) | Tab permission | Purpose |
|---|---|---|---|
| Time-boxed access | Users, a user's Roles & Permissions | `organization:roles` (edit) | Give a role or extra grant for a period; it ends by itself |
| Access reviews | Access Reviews | `organization:access_reviews` | Managers confirm or revoke their team's roles and grants |
| My review lines | Shown to every reporting manager with open lines | none beyond sign-in | A manager decides their own reports' lines without the Organization tab |
| Access Risk (SoD) | Access Risk (SoD) | `organization:grc` | See conflicts per person and role, preview a change, record accepted risks |
| Refused requests | System Monitor | `organization:monitor` | Every refused (403) request with the permission that was missing |
| Role change history | Users, Activity and permission history | `organization:users` features | Who gave or removed access |
| Audit Logs | Audit Logs | `organization:audit_logs` | Evidence for all of the above |

## 3. Time-boxed access
| Rule | Behaviour |
|---|---|
| What can have dates | A role assignment or an extra grant, with valid-from, valid-to and a reason |
| Effect | Outside the dates the role or grant gives nothing |
| Who sets it | A holder of Role & Permissions edit. A person cannot change the validity of their own access unless they are the admin. |
| Daily removal | The job removes every role or grant whose valid-to date has passed, writes an audit row (`access_expired`), and sends a bell notice to the person and the admins |
| Day boundary | India time: an access ending today stays open until midnight |

## 4. Access reviews
```mermaid
flowchart TD
  S[Editor starts a review: period name and due date] --> L[One line per role or extra grant of every active non-admin user]
  L --> R{Has a reporting manager?}
  R -- yes --> M[Line goes to the manager; bell and Teams notice]
  R -- no --> U[Unassigned: decided by an Access Reviews editor]
  M --> D[Keep or Revoke with a comment]
  U --> D
  D -->|Revoke| X[Access removed at once and audited]
  D -->|Keep| K[Recorded]
  X --> C[Editor closes the review]
  K --> C
```
*Figure 1: access review cycle. Table equivalent below.*

| Step | Who | What happens |
|---|---|---|
| Start | Access Reviews editor | Gives a period name such as "2026-Q4" and an optional due date. A second open review with the same period name is refused. Default roles (applied to everyone) get no line. |
| Assign | System | The reviewer is the person's reporting manager. Admins are not reviewed. A person is never their own reviewer. |
| Decide | Reviewer, or an Access Reviews editor | Keep, or Revoke. Revoke needs a reason, for example "moved to Sales, no longer posts GRNs". A revoked item is removed immediately and audited. |
| Rules | System | A person cannot recertify their own access, even as admin. An already revoked line cannot be changed. A closed review cannot be changed. |
| Remind | Daily job | Reviewers with undecided lines get a reminder (bell and Teams) when a review is due within 3 days or overdue |
| Close | Access Reviews editor | Closing marks the review closed and is audited. Closing does not force undecided lines (the screen shows pending and unassigned counts). |

Evidence kept: the review, each line with decision, comment, decider and time, and audit rows for start, close and every revoke.

## 5. Access Risk (SoD)
- The rules are coded (see [Controls and segregation of duties](controls-and-segregation-of-duties.md)); they cannot be edited by admins.
- **Report:** every active non-admin user with conflicts, with the rule, both sides held and any accepted mitigation; the same for each active role. The count of admins excluded is shown.
- **Preview:** before saving a role change, an editor sees which new conflicts it would create.
- **Block or warn:** a new high-risk conflict is refused unless a reason is entered; medium risk is a warning.
- **Mitigations:** each accepted risk stores the reason, an end date and who accepted it; Partners are told; the list can be reviewed and an entry removed.

## 6. Daily governance job
| Item | Value |
|---|---|
| Job id | `access_governance_daily` |
| Time | 00:30 (server schedule) |
| Does | Removes expired access; sends access-review reminders |
| Re-run safe | Yes |
| Tracking | Each run is recorded with its result (expired count, reminders sent); a repeated failure notifies admins; System Monitor can run it now |
| Related | `basis_log_prune` at 01:15 removes refused-request, error and job-run rows older than 90 days |

The generated list of jobs is [Scheduled jobs](../12-reference/scheduled-jobs.md).

## 7. How often to run each control
| Control | Frequency proposed | Owner |
|---|---|---|
| Access review of all roles and grants | Quarterly (period "YYYY-Qn") | Project lead starts; reporting managers decide |
| Access Risk report read-through | Monthly and before every role change | Project lead and finance lead |
| Refused-request review | Monthly | Administrator |
| Admin list check (one admin) | Quarterly | Project lead |
| Partners list check (Company Info > Partners) | Quarterly | Project lead |

These frequencies are proposals; the company sets the final policy.

## 8. Limits
1. Reporting managers must be set. People without one are unassigned and fall to editors.
2. Default roles (applied to everyone) are not listed in a review.
3. An admin is never reviewed. The admin list is a separate check.
4. Reviews cover roles and extra grants, not data scope or approver flags (`is_partner`, director). Check those in Role & Permissions and Company Info.
5. Review findings in [ERP-SEC-004](../04-security/security-review-2026-11.md) concern who may edit departments, plant assignments and workflows, which change who reviews whom. Treat those ticks as sensitive.

## Open points
- verify: whether reviews have been run in production (no data in code).
- verify: whether managers see the "My review lines" entry on a dashboard (frontend page not read here).
- Proposal: include data scope and approver flags in review lines.
- Proposal: alerts on role, department-head and plant-assignment changes (review suggestion).

## Related documents
- [Controls and segregation of duties](controls-and-segregation-of-duties.md) · [Audit trail](audit-trail.md) · [Compliance register](compliance-register.md)
- [Permission matrix](../04-security/permission-matrix.md) · [Scheduled jobs](../12-reference/scheduled-jobs.md) · [Notification events](../12-reference/notification-events.md)
