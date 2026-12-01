---
doc_id: ERP-IO-HYD-001
title: Hydraulic and Pneumatic: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Hydraulic and Pneumatic: inputs and outputs

## 1. Inputs

### 1.1 Forms
Placeholders and limits are from the form components and schemas read on 2026-11-25. Category and type lists use the stored keys in readable form; exact on-screen label wording is in the open points.

| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| System | Name | text | Yes | 1 to 200 | e.g. "Tamping unit hydraulic power pack" or "Coach door pneumatic unit" |
| | System type | Hydraulic / Pneumatic | Yes (default Hydraulic) | role visibility | decides number prefix and units |
| | Application | text | No | max 200 | |
| | Project (ERP machine), Project / Unit, Plant, System owner | pickers | No | must exist; owner follows the role's "Assign to" rule | |
| | Equipment reference | text | No | max 150 | |
| | Working pressure, Maximum pressure (bar) | number | No | not below 0; working not above maximum | |
| | Flow rate | number | No | not below 0 | L/min (oil) or Nl/min (free air) |
| | Reservoir capacity (L) / air receiver, Prime mover (kW), Filtration (micron) | number | No | not below 0 | |
| | Fluid medium | text | No | max 150 | e.g. ISO VG 46 mineral oil, Compressed air |
| | Cleanliness target | text | No | max 30 | 18/16/13 (ISO 4406) or 1.4.1 (ISO 8573-1) |
| | Operating temperature min / max (C) | number | No | min not above max | |
| | Status | choice | Yes (default Design) | seven values | verify: shown in the form |
| | Description, Remarks | long text | No | | |
| | Running hours, Commissioned on, Location | - | - | **rejected (422) when filled** | retired fields |
| Component | Category | choice (pump, motor, cylinder, directional valve, pressure valve, flow valve, check valve, proportional valve, accumulator, filter, reservoir, cooler, hose, fitting, manifold, compressor, air receiver, FRL unit, air dryer, pneumatic actuator, solenoid valve, sensor, gauge, seal, other) | Yes | decides code prefix | |
| | Name | text | Yes | max 200 | |
| | Medium (hydraulic / pneumatic / both), Status (active / obsolete) | choice | Yes | | |
| | Manufacturer, Model, Part number | text | No | 150 / 100 / 100 | |
| | Store item | search picker | No | must exist | "Not stocked in Store" when empty |
| | Ratings: rated and max pressure, flow, displacement, bore, rod, stroke, port size, mounting, media, seal material, temperatures, weight, unit cost | number, text | No | rod below bore; rated not above maximum | |
| | Specifications | repeating label / value | No | | |
| | Datasheet link, Description | text | No | datasheet max 1000 | |
| Circuit | Title | text | Yes | max 255 | e.g. "Main press circuit" |
| | System | search picker | No | | |
| | Drawing number | text | No | max 100 | e.g. PRL-HYD-0012 |
| | Symbol standard | text | No | max 100, default ISO 1219-1 | |
| | Description, Change note | long text | Change note required for a new revision | | "Initial issue" for Rev A |
| BOM header | Title | text | Yes | max 255 | |
| | System, Circuit | search pickers | No | circuit must be on the same system | |
| | Remarks | long text | No | | |
| BOM line | Tag number | text | No | max 30, upper-cased, unique in the BOM | e.g. P1, V3 |
| | Component | search picker (code, name, make) | Yes | must exist | |
| | Quantity, UOM | number, text | Yes | UOM default NOS | |
| | Remarks | text | No | | |
| Calculation | Type, inputs per type, system (optional), remarks | form built from `/hydraulic/calculations/types` | Inputs per type | validated with a user message | live compute before save |
| Test | Title | text | Yes | max 255 | |
| | Type | choice (pressure test, proof test, leak test, flow test, functional test, performance test, cleanliness test, relief valve setting, cylinder drift, endurance test, air quality test, other) | Yes | | |
| | System, Component, Component serial | pickers, text | One of system or component | | |
| | Test standard, Test medium | text | No | 150 / 100 | e.g. ISO 10100, ISO 4413 |
| | Test pressure (bar), Hold time (min), Ambient and fluid temperature (C) | number | No | | |
| | Tested by, Witnessed by | picker, text | No | witness max 200 | tester follows the "Assign to" rule |
| | Readings: Parameter (200), Unit (30), Specification (255), Min, Max, Measured value or text, Result (pass, fail, n/a) | repeating rows | Parameter | min not above max; result judged automatically when value and limit exist | |
| | Observations, Remarks | long text | Remarks needed for a conditional pass | | |
| Sign-off | Result (Pass, Fail, Conditional), Remarks | choice, text | Yes | see workflows 2.6 | |
| Document upload | Entity (system, component, circuit, test), Type, Title, Description, files | | Title and at least one file | circuit files only on a draft revision; test files only until completed | |

### 1.2 Imports (Excel, CSV, ZIP)
None.

### 1.3 Uploads
- Files go to SharePoint under `Hydraulic-media/...` and are streamed through the backend. Size and type limits are not set in module code (verify the global limit).
- Circuit drawings: PDF, image or CAD file per the submit message.
- Uploads to the retired entity `service_record` are still accepted by the entity list in code (verify and decide).
- Storage not configured: 503 with the administrator action.
- Delete: uploader or admin; controlled circuit drawings and completed-test certificates cannot be removed.

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
No document is generated. The only generated file is the BOM CSV. No managed Word document, no PDF.

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Dashboard | systems by medium, in service, tests in 30 days with failures, circuits in review, draft BOMs, active components, recent tests | data scope | `hydraulic:dashboard:view` |
| Systems list | number, name, medium, status, application, project, owner | All / Hydraulic / Pneumatic | `hydraulic:systems:view` |
| Components list | code, name, category, medium, manufacturer, status | category, medium, status | `hydraulic:components:view` |
| Circuits list | circuit number, revision, title, system, status | status, medium | `hydraulic:circuits:view` |
| BOM list and CSV | BOM number, revision, title, system, status. CSV columns: #, Tag, Code, Component, Category, Manufacturer, Model, Qty, UOM, Unit cost, Line cost, Remarks, with a total row | status, medium | `hydraulic:bom:view`, `bom:export` for the CSV |
| Calculations list | calculation number, type, medium, system | type, medium | `hydraulic:calculations:view` |
| Tests list | test number, title, type, status, result, date | status, result, medium | `hydraulic:testing:view` |
| Retired lists (API only) | maintenance plans, service records, spare parts | | read through the Systems tab permission |

### 2.3 Notifications and emails
See [Workflows](workflows.md) section 3. Approval requests also reach approvers through the approval engine, including its email described in the platform documents. No other emails.

## 3. Data flow
```mermaid
flowchart LR
  F[System, circuit, BOM, test forms] --> G[Validation and approval engine]
  G --> D[(hyd_* tables)]
  U[Drawings and certificates] --> S[SharePoint Hydraulic-media]
  D --> E[BOM CSV]
  D --> P[Production BOM merge]
  D --> N[Bell and Teams]
  CA[Calculation inputs] --> V[Server formulas] --> D
```
Figure 1: Hydraulic data flow. Text equivalent: forms and calculation inputs pass validation and (for circuits, BOMs, tests) the approval engine; results land in `hyd_` tables; files go to SharePoint; released BOMs can be exported or merged into a Production BOM; events go to bell and Teams.

## Open points
- verify: on-screen labels for test types, component categories and system statuses.
- verify: upload size limit and whether `service_record` uploads should be blocked.
- Gap for the owner: no Word documents (for example a Word test certificate or BOM sheet) exist, against the Word-first rule.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
