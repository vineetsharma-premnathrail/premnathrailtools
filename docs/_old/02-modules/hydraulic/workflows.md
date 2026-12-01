---
doc_id: ERP-WF-HYD-001
title: Hydraulic and Pneumatic: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Hydraulic and Pneumatic: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  S[System] --> K[Circuit: draft, review, approved]
  S --> C[Calculations]
  K --> B[System BOM: draft, review, released]
  Cm[Component master] --> B
  B --> T[Tests: plan, run, sign off]
  B -. released .-> P[Production BOM merge]
  T -. latest result .-> G[RRV Build Hydraulic Integration gate]
```
Figure 1: Design and test flow of one system. Text equivalent: sections 2.1 to 2.8. Maintenance, service and spares are retired (section 2.7).

## 2. Processes

### 2.1 Register a system
**Trigger:** a new fluid-power system is designed. **Actors:** user with `hydraulic:systems:create`. **Result:** a system `HYS-` or `PNS-YYYY-NNNN`.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Engineer | Systems > New system. Enter name (required), type (hydraulic or pneumatic), application, optional ERP machine or Project / Unit, plant, owner, equipment reference, ratings, fluid, cleanliness target (ISO 4406 for oil, ISO 8573-1 class for air), description, remarks | Validates pressure and temperature ranges; role "Assign to" rule for owner; role visibility for system type | 2 |
| 2 | System | Creates the record with the next number for the medium | Owner notified if different from creator (verify) | 2.3 |

**Exceptions:** "Working pressure (x bar) can't be higher than the maximum pressure (y bar). Check both values." / "Minimum operating temperature is higher than the maximum - swap or correct them." / "Project #n not found (it may have been deleted) - pick the project again." Deleting a system with open retired service records: 409 "<system> has n open service record(s). They're listed on the system page - open each one and Cancel it (...), or set the system to 'Decommissioned' instead of deleting it."

### 2.2 Component master
Engineer creates a component (category decides the code prefix, for example PMP, CYL, DCV; Name required; optional manufacturer, model, part number, Store item, ratings, specifications, datasheet link). Rules: rod diameter smaller than bore; rated pressure not above maximum. Status Active or Obsolete (obsolete instead of deleting). Delete is blocked while the component is on a draft BOM: "<code> is on draft BOM(s) ... Remove it from those BOMs first, or mark the component 'Obsolete' instead of deleting it."

### 2.3 Circuit review
```mermaid
flowchart LR
  D[Draft Rev A] -->|Submit for Review| U[Under review]
  U -->|Approve| A[Approved]
  U -->|Return for Changes| D
  A -->|Raise New Revision| D2[Draft Rev B]
  D2 -. Rev B approved .-> X[Rev A superseded]
```
Figure 2: Circuit states.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Engineer | Circuits > New circuit: title, system, drawing number, symbol standard (default ISO 1219-1), description, change note | `CKT-YYYY-NNNN` Rev A, draft | 2 |
| 2 | Engineer | Upload the circuit drawing (documents panel; only while draft) | File in SharePoint | 3 |
| 3 | Engineer (needs the Submit for review feature) | Submit for Review | 400 if no drawing; approval request to `circuits:approve` holders; approvers notified (bell, Teams) | 4 |
| 4 | Approver (not the submitter) | Approve, or Return for Changes with remarks | Approve: Rev in force, earlier approved revision becomes Superseded, submitter notified. Return: back to draft with remarks | 5 |
| 5 | Engineer (Revision history feature) | Raise New Revision with a change note | Next letter as a draft copy; only one open revision | 2 |

**Approvals:** `hydraulic.circuit`; no self-approval. Circuits already under review before the approval engine have no request and are decided by the old Approve and Return buttons.

**Exceptions:** "Rev B of CKT-... is already open (under review). Finish or delete it before raising another revision." / "Say what changes in the next revision of CKT-... (e.g. 'Relief valve set to 210 bar') - the change note is the revision record." / "Say what needs fixing - review remarks are required when returning a circuit." / "<circuit> is '<status>' - you can only <action> a circuit that is <allowed state>."

### 2.4 System BOM and release
```mermaid
flowchart LR
  D[Draft] -->|Submit for Release Approval| U[Under review]
  U -->|approved| R[Released]
  U -->|rejected| D
  R -->|Raise New Revision| D2[Draft next revision]
  D2 -. next released .-> O[Earlier revision Obsolete]
```
Figure 3: BOM states.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Engineer | BOM > New BOM: title, system, circuit (optional), lines (tag, component, quantity, UOM, remarks) | `HBOM-` (hydraulic) or `PBOM-YYYY-NNNN` (pneumatic), Rev A, draft. Duplicate tags are refused | 2 |
| 2 | Engineer | Submit for Release Approval | At least one line required; approval request to `bom:approve` holders (bell, Teams) | 3 |
| 3 | Approver | Release (or approves in the approvals inbox) | Linked circuit must be approved; BOM locked; earlier released revision becomes Obsolete; roles notified | 4 |
| 4 | Engineer | Raise New Revision on a released BOM | New draft; one open draft at a time | 1 |
| 5 | Any viewer | Export CSV | File `<BOM number>-Rev<x>.csv`; costs only with Prices & costs | end |

An approver sees **Release** directly (one step, recorded as submit plus approve). **Exceptions:** "Add at least one component line before releasing the BOM." / "Tag number(s) P1 are used on more than one line. Each circuit tag should appear once - combine the lines or fix the tag." / "<BOM> Rev A is waiting for release approval - it can't be <action> now. Withdraw the approval request on the BOM page first (or wait for the decision)." / "Circuit <no> belongs to a different system than the one chosen for this BOM."

### 2.5 Calculations
User opens Calculations > Calculate (`/new`), picks a type (hydraulic: Hydraulic Cylinder Force, Cylinder Speed & Cycle Time, Pump Delivery (Flow), Pump Drive Power, Hydraulic Motor Torque & Speed, Pipe / Hose Sizing, Line Pressure Drop, Accumulator Sizing, Reservoir Sizing, Heat Load & Cooler Sizing; pneumatic: Pneumatic Cylinder Force, Air Consumption, Air Receiver Sizing), enters inputs and sees primary and secondary results with design warnings, then saves as `HCALC-YYYY-NNNN`, optionally linked to a system. Saved results are recomputed on the server from the inputs. Invalid inputs return a message naming the field.

### 2.6 Test and sign-off
```mermaid
flowchart LR
  P[Planned] -->|Start Test| I[In progress]
  I -->|Submit Result for Sign-off| U[Under review]
  U -->|approved| C[Completed]
  U -->|rejected| I
  C -->|Raise Re-test| P2[New planned test]
```
Figure 4: Test states.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Tester | Testing > New test: title, type, system and/or component, standard, test pressure, hold time, medium, temperatures, tested by, witnessed by, readings (parameter, unit, specification, min, max, measured value or text) | `HTST-` or `PTST-YYYY-NNNN`, planned. Readings with a measured value and a limit are judged automatically | 2 |
| 2 | Tester | Start Test | In progress | 3 |
| 3 | Tester (`testing:submit`) | Submit Result for Sign-off (Pass, Fail or Conditional) | Checks below; request to `testing:approve` holders (bell, Teams); test locked | 4 |
| 4 | Approver (`testing:approve`) | Complete Test (or approves in the inbox) | Result applied, completed and locked; a Fail notifies roles (bell, Teams) | 5 |
| 5 | Tester | Raise Re-test | New planned test with setup and limits copied | 1 |

**Exceptions:** "Record at least one reading (parameter and measured value) before completing the test." / "Can't complete <test> - reading(s) ... have no measured value. Enter the measured value (or an observation for visual checks) on each reading, or remove readings that weren't tested." / "Can't mark the test passed - reading(s) ... are outside their limits. Mark it Failed, or Conditional with remarks explaining the concession." / "A conditional pass needs remarks saying what the condition or concession is." / "<test> is waiting for sign-off of its '<result>' result, so you can't <action>. Withdraw the approval request on the test page first (or wait for the decision)." / "<test> is completed - its readings are the test record and can't be changed. Raise a re-test instead." / "Pick the system or the component being tested (or both)."

### 2.7 Retired: maintenance, service records, spares
Since 2026-10-07 (owner decision, rule R5) these cannot be created, changed, started or completed. Calls return 410 with: "Hydraulic <what> are retired (plan rule R5) - existing records stay readable but can't be created or changed. Log customer RRV service in Service & Commissioning > Service Requests; spares come from the Engineering BOM recommended-spares list; plant equipment upkeep belongs in the Maintenance module." Read access stays under the Systems tab permission; open service records can still be cancelled (Systems edit). No screens remain for them. The Engineering BOM recommended-spares list does not exist yet (see [Engineering](../engineering/overview.md)).

### 2.8 Hand-over to Production
Production > BOM lists hydraulic BOMs and merges a **Released** one into a draft Production BOM. Requirements: every component linked to a Store item; Store items active. Messages: "<BOM> rev <x> is <status> in Hydraulics. Only a released hydraulic BOM can be merged - ask the Hydraulics head (or the BOM's assignee) to release it." / "<BOM>: component(s) ... are not linked to an Item Master code. Link each component to its Store item in Hydraulics > Components, then merge again." The RRV Build stage Hydraulic Integration checks that each system of the build's machine has a completed test with result pass or conditional.

## 3. Notifications raised
Source: [events](../../12-reference/notification-events.md).

| Event | Who | Channel |
|---|---|---|
| Circuit submitted for review | `circuits:approve` holders | bell, Teams |
| Circuit approved / returned | Submitter and roles with Circuits view | bell |
| BOM submitted for release | `bom:approve` holders | bell, Teams |
| BOM released / new revision raised | Roles with BOM view | bell |
| Test result submitted for sign-off | `testing:approve` holders | bell, Teams |
| Test failed | Roles with Testing view | bell, Teams |

## Open points
- verify: owner notification on system create (not read).
- verify: exact error texts shown by the UI for conditional-pass remarks (page text differs slightly from API text).
- verify: that the Production BOM merge screen is reachable for users who hold the discipline-merge feature only.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
- [Approval types](../../12-reference/approval-types.md) · [Notification events](../../12-reference/notification-events.md)
