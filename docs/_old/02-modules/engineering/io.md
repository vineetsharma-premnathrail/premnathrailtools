---
doc_id: ERP-IO-ENG-001
title: Engineering BOM: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Engineering BOM: inputs and outputs

The Engineering module has no screens, forms or endpoints (see [overview](overview.md)). This document lists the inputs and outputs of the engineering-BOM functions that exist today in other modules, and the proposed ones, clearly separated.

## 1. Inputs

### 1.1 Forms (built, in other modules)
| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| Design BOM (Design > BOMs) | Product item | Item Master picker | Yes | one BOM per product item | |
| | Revision lines: item or new-item name and spec, quantity, UOM, drawing and revision, make or buy | | per line | line must have an active item and a released drawing to release (verify exact rule) | |
| | ECN | picker | For a new revision of a released BOM | ECN approved and listing the BOM | |
| Production BOM merge (Production > BOM) | Source (electrical job or hydraulic BOM), Multiplier | picker, number | Yes | source must be mergeable | quantities scaled by multiplier and the BOM's base quantity |
| Electrical BOM line, Hydraulic BOM line | see [Electrical io](../electrical/io.md), [Hydraulic io](../hydraulic/io.md) | | | | |

### 1.2 Imports (Excel, CSV, ZIP)
None exist. Proposed: admin-run migration of electrical and hydraulic BOM data with a dry-run report and a re-importable mapping file (plan section 12); not built.

### 1.3 Uploads
None in this area.

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
None exist. Proposed: the frozen master BOM as a managed Word document ("Save & Edit in Word"), PDF as secondary download.

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Design BOM explosion and CSV (hand-over sheet for Store and Purchase) | multi-level lines with cumulative quantities | BOM, revision | Design `boms` feature Explosion & export |
| Design where-used | parent BOMs and projects using a product | item | Design `boms` feature Where used |
| Production BOM explosion | indented explosion through sub-assembly BOMs | quantity, levels | Production `bom` feature Multi-level explosion |
| Production BOM merge list | source label, title, status, line count, unmapped count, mergeable, problem | search | Production feature Electrical & hydraulic merge (view) |
| Hydraulic BOM CSV | see [Hydraulic io](../hydraulic/io.md) | | `hydraulic:bom:export` |
| Proposed: master BOM indented report, compare revisions, where-used across disciplines, long-lead list, cost roll-up, discipline status | per plan section 6 | | none yet |

### 2.3 Notifications and emails
See [Workflows](workflows.md) section 4. Proposed events and reminders are in plan section 11; none are registered.

## 3. Data flow
```mermaid
flowchart LR
  DB[Design BOM] --> PB[Production BOM]
  EB[Electrical BOM] --> PB
  HB[Hydraulic BOM] --> PB
  PB --> ST[Store, Purchase, Work orders]
```
Figure 1: Built flow. Text equivalent: the Design BOM, the electrical job BOM and the released hydraulic BOM each feed the Production BOM (the Design BOM through the existing Design link, the other two through the merge); Production hands on to Store, Purchase and work orders. The proposed master BOM, freeze, push and shortage flow is in [Workflows](workflows.md) section 3.

## Open points
- verify: Design BOM line validation text and the exact hand-over (Design link) behaviour into the Production BOM.
- Owner decision needed on the proposed imports and Word output.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md) · [plan.md](plan.md)
