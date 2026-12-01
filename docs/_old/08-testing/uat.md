---
doc_id: ERP-QA-003
title: User acceptance testing (UAT)
category: Testing
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Business testers, product owner, developers
last_verified: 2026-11-25
review_cycle: Monthly
---

# User acceptance testing (UAT)

## 1. Purpose
UAT shows that the portal supports the real business flow for the people who use it. It is done by business users, after the technical checks in the [QA process](qa-process.md) are green. This document is the reusable process and scenario set. Each completed cycle is kept as its own record (section 9).

## 2. Principles
1. A business user decides pass or fail, not the developer who wrote the feature.
2. Scenarios follow the core flow, not the code: Customer, BD, R&D, Design/EHP, BOM, Store/Purchase, Production, QC, Dispatch, Commissioning, Machine, Service, Finance.
3. There is no staging environment. Run UAT on a developer machine with synthetic data, or on production with read-only checks and clearly marked test records agreed with the owner. Never create or delete real business data without the owner's say-so.
4. Test with the permissions of the real role, not with the administrator account. Administrator access hides permission defects.
5. Every failure becomes a defect in the [register](bug-tracking.md) before the cycle goes on.

## 3. Roles
| Role | Duty |
|---|---|
| Business tester (department user) | Runs the scenarios for the own department and records Pass or Fail |
| Department head | Confirms the scenario matches the real process; accepts or rejects for the department |
| Product owner (Project Lead) | Prepares data and permissions, triages defects, gives technical verification |
| Project sponsor | Final acceptance when the owner asks for it |
| Developer | Fixes defects; is not the acceptor of own work |

## 4. Process
1. Prepare: release scope, scenario list, test users with the right roles, test data. Check the entry criteria.
2. Brief testers: what changed, where to find it, how to report (screen, steps, expected, actual, screenshot, error reference if shown).
3. Execute scenarios; record the result in the sheet (section 6).
4. Log each failure as a defect; the owner triages severity and priority.
5. Fix, then retest the failed scenario and the scenarios next to it.
6. Sign off (section 8).

Entry criteria: feature complete and deployed to the agreed environment; QA release gate passed; test users and data ready; no open Blocker.
Exit criteria: all scenarios in scope run; every core-flow scenario passed; no open Blocker or Major defect, or each one accepted in writing by the owner with a reason; failed scenarios retested; sign-off recorded.

## 5. Result values
| Result | Meaning |
|---|---|
| Pass | Works as expected |
| Pass with notes | Works; a non-blocking difference is written down |
| Fail | Does not work; defect number required |
| Blocked | Cannot run (missing data, permission or dependency); reason required |
| Not applicable | Not part of this release |

## 6. Scenarios by core-flow stage
Use the scenarios that match the release. Stage status follows the owner's list of live modules (2026-11-05, 2026-11-06). For stages marked "upcoming" run a scenario only when the owner asks. Button and tab names must be copied from the screen when the cycle is prepared (verify: names change with the UI).

| ID | Stage and module | Scenario | Expected |
|---|---|---|---|
| UAT-BASE-01 | All | Sign in with a company Microsoft account | Dashboard opens; no second sign-in prompt |
| UAT-BASE-02 | All | Sign in with an account outside the company domain, and with a deactivated user | Access refused with a clear reason |
| UAT-BASE-03 | All | Open a record, then change one character in the address | "Invalid link" message; record does not open |
| UAT-BASE-04 | All | Open the module list for a role without access | Module not shown; typed address is refused with the missing permission named |
| UAT-CUS-01 | Customer (CRM, live) | Add an organization; try a duplicate | Saved; duplicate is flagged with the reason |
| UAT-BD-01 | BD (CRM, live) | Create an inquiry, add an activity with a follow-up date | Activity shows on the inquiry; follow-up reminder is raised |
| UAT-BD-02 | BD (CRM, live) | Move an inquiry stage back | Reason is asked; history shows the move |
| UAT-BD-03 | BD (CRM, live) | Create a quotation for an inquiry | Quotation Word document opens with "Save & Edit in Word"; PDF is the second option |
| UAT-RND-01 | R&D (live) | Send a requirement to R&D, respond, accept or return | Status and revision history are correct; the right people are notified |
| UAT-RND-02 | R&D (live) | Open a calculator and run one saved example | Result equals the known value (read-only check; formulas are never edited) |
| UAT-DSN-01 | Design/EHP (upcoming) | Release a drawing set | run only when asked |
| UAT-BOM-01 | BOM (upcoming) | Create a BOM revision | run only when asked |
| UAT-PRJ-01 | Project Management (live) | Create a project from a sold order; add a milestone and task | Project number follows the PEW series; task appears in My Tasks of the assignee |
| UAT-PUR-01 | Store/Purchase (Procurement, live) | Raise a purchase request with Purpose first; lines picked from the item master | Charged-to follows Purpose; each line has an item from the master |
| UAT-PUR-02 | Procurement | Submit, approve, reject (with reason) | Status changes; approver is the one set in Settings; requester sees the result |
| UAT-PUR-03 | Procurement | Quotation round, award, upload PO, receive goods in part, then in full | Remaining quantity correct; stock increases at the order rate |
| UAT-STO-01 | Store (live) | Issue material; try to issue more than stock | Issue saved; over-issue refused with the available quantity |
| UAT-STO-02 | Store (live) | Receive a flagged item for quality check | Lot waits for inspection; unflagged item goes straight to free stock |
| UAT-PRD-01 | Production (upcoming) | Release a work order | run only when asked |
| UAT-QC-01 | QC (Quality incoming inspection, live) | Inspect an incoming lot with the checklist; accept and reject | Result recorded; stock status follows |
| UAT-DSP-01 | Dispatch (upcoming) | Create a dispatch note | run only when asked |
| UAT-COM-01 | Commissioning (Service Module, live) | Record commissioning for a sold machine | Record linked to the machine |
| UAT-MCH-01 | Machine (Service Module, live) | Open a machine from the project list; check status and stage | Stage shown; history intact |
| UAT-SVC-01 | Service (live) | Raise a service request on a machine; add material need | Request linked to machine; material need splits into store stock and purchase request |
| UAT-FIN-01 | Finance (live) | Post a vendor bill with supporting document; post a payment | Ledger entries balance; bill without the required document is refused with the reason |
| UAT-FIN-02 | Finance (live) | Open a financial-year-end or period report | Totals agree with the listed documents |
| UAT-ORG-01 | Organization (live) | Change a role permission; sign in as that role | New access is effective; matrix tick alone decides |
| UAT-APR-01 | My Approvals (live) | Open the inbox as an approver and as a user with nothing pending | Only own pending items; approve, reject, reassign work; administrator cannot approve by being administrator |
| UAT-DOC-01 | Documents (all) | Upload, view and delete an attachment | Stored in the document library; visible only to permitted users |

Rows marked "run only when asked" are placeholders so the full core flow stays visible; they are not part of a standard cycle.

### Layout checks for every screen
Popup centred and not clipped; dropdown fully visible; no horizontal page scroll at laptop and phone width; no browser dialogs; double-click on Save creates one record; a wrong value gives an error that names the reason and the fix.

## 7. Defect handling
Fail, then register entry ([Bug tracking](bug-tracking.md)), then fix, then retest, then Pass. A scenario linked to an open defect cannot be signed off.

## 8. Sign-off template
Copy this block into the cycle record.

```
UAT record: UAT_<module>_<release>_<YYYYMMDD>
Release / commits:           ______________________
Environment:                 developer machine | production read-only
Cycle start / end:           ____-__-__  /  ____-__-__
Testers and roles:           ______________________

| Scenario ID | Result | Defect no. | Tester | Date | Notes |
|---|---|---|---|---|---|

Summary: run ___  passed ___  pass with notes ___  failed ___  blocked ___
Open defects accepted by the owner (number and reason): ______________________

Decision:  Accept | Accept with exceptions | Reject
Department head:   name ________  signature ________  date ________
Business tester:   name ________  signature ________  date ________
Technical verification (Project Lead): name ________  signature ________  date ________
Final acceptance (project sponsor, when required): ________  date ________
```

## 9. Records
One file or sheet per cycle, never overwritten. Suggested name `UAT_<module>_<release>_<YYYYMMDD>`. verify: where the owner wants signed records stored (no folder exists in the repository for them).

## Open points
- verify: current button and tab names for each scenario at the start of every cycle.
- verify: owner decision on running UAT directly on production (no staging exists).
- verify: which departments name the business testers.

## Related documents
[Test plan](test-plan.md) · [QA process](qa-process.md) · [Bug tracking](bug-tracking.md) · [Release process](../07-deployment/release-process.md) · [Glossary](../00-overview/glossary.md)
