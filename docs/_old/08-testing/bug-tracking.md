---
doc_id: ERP-QA-004
title: Defect management (bug tracking)
category: Testing
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Developers, testers, product owner, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Defect management (bug tracking)

## 1. Purpose
How a defect is reported, classified, fixed, verified and closed, so that no defect lives only in someone's memory or a commit message.

## 2. Current state
No issue tracker is confirmed in use (no issue template or board exists in the repository). Until the owner picks a tool, defects are kept in one register: a shared sheet or file kept by the Project Lead. The fix is recorded in the commit message and, for a user-visible fix, in the "What's New" entry. verify: owner to name the tool and register location.

Production problems that stop work are incidents, not only bugs: follow the [Incident runbook](../09-operations/incident-runbook.md) first, then log the defect.

## 3. Lifecycle
```mermaid
flowchart LR
  A[New] --> B[Triaged]
  B -->|not a bug / duplicate / needs info| X[Closed without fix]
  B -->|change request| CR[Change request list]
  B --> C[Assigned]
  C --> D[In progress]
  D --> E[Fixed, test added]
  E --> F[Ready to verify]
  F -->|pass| G[Verified]
  F -->|fail| H[Reopened]
  H --> D
  G --> I[Closed after release]
```
Caption: defect states. Text equivalent in the table below.

| State | Meaning | Who moves it |
|---|---|---|
| New | Reported, not yet looked at | Reporter |
| Triaged | Confirmed or rejected, severity and priority set | Project Lead |
| Assigned | Owner named | Project Lead |
| In progress | Cause being found or fix written | Owner |
| Fixed | Fix written with a test that failed before it | Owner |
| Ready to verify | Fix is on the test environment or released | Owner |
| Verified | Reporter or QA repeated the steps; fixed | QA or reporter |
| Reopened | Problem still there | QA or reporter |
| Closed | Verified and released, or closed without fix with a reason | Project Lead |

Closed defects are never deleted; they are the history.

## 4. Severity (impact) and priority (urgency)
Record both; they are different.

| Severity | Meaning | Examples |
|---|---|---|
| Blocker | A core flow stops, data is lost or wrong, or access control is broken | Cannot sign in; stock or ledger posts wrongly; a user sees records outside their scope; production starts on an empty database |
| Major | An important function is badly affected, with no easy workaround | Approval cannot be completed; a Word document cannot be generated |
| Minor | A function is affected but a workaround exists | Filter does not clear; wrong sort |
| Cosmetic | Appearance only | Spacing, wording, colour |

| Priority | Meaning | Target |
|---|---|---|
| Critical | Stop other work | Start now; fix forward or roll back the same day |
| High | Next release | Fixed in the next push |
| Medium | Planned | Within the current month |
| Low | When convenient | Backlog |

Security defects: severity is set by impact, and details are kept in summarised form only (see `04-security`); no exploit steps in the register.

## 5. What a report contains
| Field | Note |
|---|---|
| Defect number | Use `BUG-YYYY-NNN`, numbered from 001 each year |
| Title | Symptom in user words |
| Module and screen | Module names as in the sidebar and Role editor |
| Environment | Developer machine or production |
| Browser or device | For layout defects, the screen width |
| Release or commit | Date of deploy or commit short id |
| Steps to reproduce | Numbered, with the role used |
| Expected and actual result | Quote the message shown, including the error reference if there is one |
| Evidence | Screenshot, log excerpt without secrets or personal data |
| Severity and priority | Section 4 |
| Found during | Development, QA, UAT, production |
| Related scenario or requirement | UAT id, FR or BR id |
| Fix | Commit and test file |
| Verification | Who, when, result |

## 6. Triage
The Project Lead decides within one working day for Blocker and Major, weekly for the rest. Possible outcomes: valid bug; duplicate (link to the first); not a bug (explain the rule); cannot reproduce (ask for steps); needs more information; change request (a new wish is not a bug, it goes to the change list). Check the owner decisions before calling something a bug: many behaviours are decisions (for example approval workflows start switched off; the matrix tick alone decides authority).

## 7. Fix rules
1. Reproduce as a failing test first, using the real role and scope.
2. Fix the cause, not the symptom. Check the neighbour flows (regression pack in the [QA process](qa-process.md)).
3. Keep the test; name it after the symptom; note the date in its docstring.
4. If the cause is environmental (for example a local database behind migrations), add a guard to the gate instead of a test.
5. If a UI mistake repeats, extend the static audit with a rule.
6. Never change R&D calculator formulas or their expected values to make a test pass.
7. If a fix is the Project Lead's decision (money, approvals, permissions) the owner approves before the push.

## 8. Production defects
1. Assess impact. If users cannot work, treat it as an incident ([Incident runbook](../09-operations/incident-runbook.md)).
2. Fix forward with a small commit, or revert the commit and push ([Release process](../07-deployment/release-process.md) section 7).
3. Tell the owner what users saw, what is fixed and whether data was affected.
4. After a Blocker, write a short post-incident review (what, why, fix, guard).

## 9. UAT defects
Link the defect to the UAT scenario id. A Blocker or Major linked to a scenario stops sign-off until fixed or accepted in writing by the owner ([UAT](uat.md)).

## 10. Labels and metrics
Labels for a future tracker: `module:<name>`, `severity:<level>`, `priority:<level>`, `found:uat|qa|prod`. When enough data exists the owner may track open defects by severity, reopened count, defects by module and release, production defects, and defects found per stage. Do not report metrics before the data is reliable.

## Open points
- verify: tool and location of the register.
- verify: owner decision on triage time limits in section 6.
- verify: whether support users outside the team may report directly (the portal has a Feedback feature; confirm how its entries reach the register).

## Related documents
[Test plan](test-plan.md) · [QA process](qa-process.md) · [UAT](uat.md) · [Incident runbook](../09-operations/incident-runbook.md) · [Release process](../07-deployment/release-process.md)
