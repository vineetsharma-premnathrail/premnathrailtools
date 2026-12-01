---
doc_id: ERP-WF-XXX-001
title: <Module name>: business processes and workflows
category: Workflow
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, auditors
last_verified: YYYY-MM-DD
review_cycle: Monthly
---

# <Module name>: business processes and workflows

## 1. Process map
```mermaid
flowchart LR
  A[Start] --> B[Step] --> C[End]
```
Figure 1: <caption>. Text equivalent in section 2.

## 2. Process: <name>
**Trigger:** ... **Actors:** ... **Result:** ...
| Step | Actor | Action | System response | Next |
|---|---|---|---|---|

**States:** Draft > Submitted > Approved > ... (who can move it, what it blocks).

**Approvals:** document type, stages, who approves, what happens on reject.

**Exceptions and controls:** what can go wrong, the message the user sees, how to recover.

(Repeat section 2 for each process.)

## 3. Notifications raised
| Event | Who | Channel |
|---|---|---|

## Open points
- verify: ...

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Inputs and outputs](io.md)
