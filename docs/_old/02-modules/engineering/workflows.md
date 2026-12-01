---
doc_id: ERP-WF-ENG-001
title: Engineering BOM: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: 2026-11-25
review_cycle: Monthly
---

# Engineering BOM: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  D[Design BOM release] --> PB[Production BOM draft]
  E[Electrical BOM stage done] -->|merge| PB
  H[Hydraulic BOM released] -->|merge| PB
  PB --> A[Production activates]
  A --> S[Store, Purchase, Work orders]
```
Figure 1: What works today. Sections 2.1 and 2.2 describe it. Section 3 describes the proposed master BOM flow, which is not built.

## 2. Processes that exist today

### 2.1 Design BOM: draft to release
**Trigger:** a product item needs an engineering BOM. **Actors:** BOM author, checker, approver (three different people), owner, admin. **Result:** a released revision.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Author | Design > BOMs: create a BOM for a product item; edit the draft revision and lines (Item Master item, or a new-item request) | Revision R0 as draft | 2 |
| 2 | Author | Submit for check | Revision in review; checker notified | 3 |
| 3 | Checker | Pass or return | Passed moves to approval; returned goes back to draft | 4 |
| 4 | Approver | Release or return | Released revision becomes the one in force; earlier revision is superseded; Store, Purchase and Production are notified | 5 |
| 5 | Author | New revision under an approved ECN that lists the BOM | R1 draft; the ECN link is checked | 2 |

States: draft > in review > in approval > released > superseded. Recall, discard (draft), obsolete and reactivate exist (features Check & release, Revisions & lines, Obsolete & reactivate). Release is blocked while a line has no active item or no released drawing (verify exact wording). Exceptions: "ECN #n wasn't found - it may have been deleted." / "<ECN> isn't open (it's <status>) - BOM revisions can only be raised under an open ECN." / "<ECN> doesn't list <BOM> as an affected BOM. Add it to the ECN first, or pick the right ECN."

### 2.2 Merge electrical and hydraulic BOMs into a Production BOM
**Trigger:** Production prepares the manufacturing BOM of a machine. **Actors:** user with Production BOM feature "Electrical & hydraulic merge" (view, create, delete). **Result:** component lines tagged with their source in a draft Production BOM.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Production planner | Open the draft Production BOM, list discipline sources | Each electrical job and hydraulic BOM shown with line count, unlinked count, and whether it can be merged and why not | 2 |
| 2 | Planner | Merge, with a multiplier | One line per Item Master code, quantity summed with any existing line, tagged (for example `ELEC ELJ-2026-0003`, `HYD HBOM-2026-0001 rev A`); lines arrive as Stock lines (needs the role's right to add Stock lines) | 3 |
| 3 | Planner | Merge the same source again after it was revised | Earlier quantities are taken back first, then the new ones added | 3 |
| 4 | Planner | Remove a merge | The merged quantities are taken back out | end |
| 5 | Production | Activate the BOM as usual | Normal Production BOM rules | end |

**Exceptions:** see the messages in [Electrical workflows 2.10](../electrical/workflows.md) and [Hydraulic workflows 2.8](../hydraulic/workflows.md); also "<source> lists the product itself as a component, so it can't be merged into its own BOM." / "<source>: item(s) ... are inactive in Store. Replace them in the discipline BOM first." / "Unknown discipline '<x>'. Use 'electrical' or 'hydraulic'." / "Merge #n is not part of <BOM>".

Nothing here releases anything: release of the electrical and hydraulic BOMs stays with their own modules.

## 3. Proposed processes (not built)
Source: [plan.md](plan.md) sections 5.1 to 5.7, written 2026-10-06. Shown so the owner can decide; the numbers and rules are the plan's, not verified against code.

```mermaid
flowchart LR
  M[Master BOM R0 per RRV model] --> V[Sections: mechanical, electrical, hydraulic, pneumatic]
  V --> F[Freeze: all released or waived]
  F --> PU[Push to Production with diff]
  F --> SH[Shortage run and PR]
  F -. change .-> EC[ECN, next revision]
```
Figure 2: Proposed master BOM flow. Text equivalent: the table below.

| Step | Actor | Action | System response | Next |
|---|---|---|---|---|
| 1 | Coordinator | Create the master BOM for an RRV model (Item Master finished-good item) with one section line per discipline system | Master R0, number `EBOM-RRV-NNNN` | 2 |
| 2 | Discipline author, checker, approver | Author and release each discipline BOM in the shared engine without needing the Design app | Section state shows Not started, Draft, In review, Released or N/A | 3 |
| 3 | Coordinator | Declare a discipline N/A with a reason; submit for freeze | Blocked until every section is released or waived; all blockers listed | 4 |
| 4 | Freeze approver (Design head by default) | Approve | Master revision released (the "frozen" state); earlier revision superseded; planners, Store, Purchase notified | 5 |
| 5 | Planner | Preview push, then push | Diff against the active Production BOM; draft Production BOMs created; Production activates | 6 |
| 6 | Planner | Shortage run for N vehicles, Raise PR for selected lines | Saved run `ESR-YYYY-NNNN`; PR prefilled in Procurement; a second run counts the open PR | 7 |
| 7 | Discipline owner | Revise a child BOM under an ECN | Master flagged "child revised"; coordinator raises the next master revision under the same ECN | 3 |

**Approvals (proposed):** discipline BOM release by the discipline head; freeze by the Design head; push activation by Production BOM approvers. No Partner step.

**Exceptions (proposed wording from the plan):** "EBOM-RRV-0001 R0 can't be frozen yet: Electrical - BOM-2026-0050 is In review (with checker A. Kumar). Pneumatic - no system line and not marked N/A." / "R1 of EBOM-RRV-0001 is superseded by R2 - push R2." / "Line 50 is marked Make, but electrical items are always bought out (rule R3). Change it to Buy, or move the line to the mechanical BOM if it's a fabricated bracket."

## 4. Notifications raised
| Event | Who | Channel |
|---|---|---|
| Design BOM check or approval needed, released | Checker, approver, Store, Purchase, Production | bell (verify Teams for approval requests; plan says Design notifications must gain Teams) |
| Electrical component selection submitted | Approvers | bell, Teams |
| Hydraulic BOM submitted for release | Approvers | bell, Teams |
| Proposed: master freeze approval, push created, reminders | Freeze approver, Production BOM approvers | bell and Teams for approvals and reminders only (plan 11) |

## Open points
- verify: the Design BOM release wording and its notifications (not read in detail).
- verify: that Production merge adds lines as Stock lines under the "Stock lines" role rule.
- Owner decision needed on the proposed flow in section 3.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md) · [plan.md](plan.md)
