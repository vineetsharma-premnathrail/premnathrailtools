---
doc_id: ERP-IO-ELC-001
title: Electrical: inputs and outputs
category: Input/Output
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Business users, analysts, developers, support
last_verified: 2026-11-25
review_cycle: Monthly
---

# Electrical: inputs and outputs

## 1. Inputs

### 1.1 Forms
Field labels for the job form are as shown in `JobForm.tsx`. For the other forms the names are the model fields; exact on-screen wording is marked `verify:` in the open points.

| Form | Field | Type | Required | Validation / limits | Notes |
|---|---|---|---|---|---|
| New / edit job | Job Title | text | Yes | max 255, trimmed | |
| | Priority | choice Standard / Urgent | No (default Standard) | only values the role offers | |
| | Project / Unit | picker (PM project and element) | No | must be a valid link | fills customer and RRV model when blank |
| | RRV / Machine (ERP) | search picker | No | machine must exist | fills customer, model, serial |
| | RRV Model | text | No | max 150 | e.g. RRV-450 |
| | Vehicle / Serial No. | text | No | max 100 | |
| | Customer | text | No | max 255 | |
| | Plant | picker | No | plant must exist | |
| | Lead Engineer | search picker | No | active user, role "Assign to" rule | notifies the person |
| | Planned Start / Target Handover | date | No | end not before start | |
| | System Voltage | text | Gate 1 | max 50, e.g. 24 V DC | needs Electrical requirement edit |
| | Battery | text | No | max 255 | |
| | Alternator / Charger | text | No | max 255 | |
| | Applicable Standards | text | No | max 500 | |
| | Customer Spec Ref. | text | No | max 255 | |
| | Requirement | long text | Gate 1 | | |
| | Remarks | long text | No | | |
| Stage update | Owner, planned start, planned end | picker, dates | No | end not before start; owner active, role rule | |
| Stage actions | Remarks (complete), Reason (N/A, hold, cancel) | text | Reason required for N/A, hold, cancel | | |
| BOM line (+ Add Component) | Category | choice (Battery, Alternator / Charger, MCB / Fuse / Protection, Relay / Contactor, Switch / Push Button, Lamp / Lighting, Meter / Instrument, Sensor, Controller / PLC, Cable / Wire, Connector / Terminal, Enclosure / Box, Accessory / Hardware, Other) | Yes (default Other) | | |
| | Description | text | Yes | max 255 | |
| | Store item | picker | No | must exist | needed for the Production merge |
| | Make, Part number | text | Yes before Selected | max 150 each | |
| | Rating, Specification | text | Gate 8 | rating max 150 | |
| | Quantity, UOM | number, text | Yes | default 1, NOS | |
| | Estimated unit cost | number | No | only with BOM costs permission | |
| | Panel | picker | No | must be a panel of this job | |
| | Selection status | Proposed / Selected / Approved | Yes | Approved needs approve right | |
| | Procurement status | To Buy / In stock / PR raised / Ordered / Received / Issued | Yes | PR raised and Ordered need a linked PR | |
| Panel (+ Add Panel) | Tag, Name, Type (Main Distribution Panel, Control Panel, Driver Console / Desk, Junction Box, Battery Box, Lighting Panel, Other), Location on vehicle, Enclosure material, IP rating, Dimensions, Status (Designed, In assembly, Assembled, Tested, Installed) | text, choice | Tag and Name | tag max 50 | |
| Cable (+ Add Cable) | Tag, Circuit, From, To, Cable type, Cores, Size (sq mm), Length (m), Voltage rating, Colour code, Harness ref, Status (Designed, Cut, Harnessed, Installed, Terminated, Tested) | text, number, choice | Tag, From, To | | bulk status update available |
| Drawing (+ Add Drawing) | Number, Title, Type (Electrical Schematic, Single Line Diagram, Wiring Diagram, Harness Drawing, Panel GA, Panel Wiring, Cable Schedule, Equipment Layout, Other), As-built, Description | text, choice, flag | Title | number max 80, unique per job; title required | blank number = `<job>-Exx` |
| Revision (New Revision) | Change summary | text | Yes | "Describe what changed in this revision." | one open revision at a time |
| Test | Phase (Factory, Commissioning), Test type (Continuity, Insulation Resistance (IR), Polarity, Earth Continuity, Voltage Drop, Battery & Charging, Lighting, Functional, Load Test, High Voltage (Hi-pot), Other), Circuit, Panel, Cable, Instrument, Expected, Measured, Unit, Result (Pass, Fail), Date, Tested by, Retest of, Remarks | | Phase, type, result, date | result is pass or fail only | |
| Issue | Title, Symptom, Severity (Minor, Major, Critical), linked test, panel, cable, Assigned to; on resolve Root cause and Corrective action | | Title | | |
| Commissioning and handover (QC & Handover) | Commissioning location, Commissioned on, Handed over to (name, organisation), Handover date, Remarks | | Gates 17 and 19 | needs QC & Handover edit | |
| Document upload | Category (Requirement / Customer Spec, Design Calculation, Component Datasheet, Test Report, Inspection Report, Commissioning Report, O&M Manual, Handover Certificate, As-Built Record, Photo, Other), Title, Description, Stage, files | | Title and at least one file | | |

### 1.2 Imports (Excel, CSV, ZIP)
None. The module has no import.

### 1.3 Uploads
- **Drawing files:** one file per revision, attached only while the revision is a draft; stored at `Electrical-media/<job number>/<drawing number>/`.
- **Job documents:** one or more files per upload, stored at `Electrical-media/<job number>/documents`.
- Viewing goes through the backend (`.../content` endpoints, inline, `nosniff`).
- Size and type limits: none in module code; verify global limit.
- Storage missing: 503 "File storage isn't configured on this server (SHAREPOINT_SITE_ID is empty), so ... can't be uploaded or opened. Ask the portal administrator to set the SharePoint site in the backend environment."
- Who can view: anyone who can open the job. Delete: uploader or admin (documents).

## 2. Outputs

### 2.1 Documents (Word first; PDF secondary)
The module generates **no** documents (no Word, no PDF, no managed-document adapter). Drawings and job documents are uploaded files kept as they were uploaded. See open points about the Word-first rule.

### 2.2 Reports and exports
| Report / export | Columns | Filters | Permission |
|---|---|---|---|
| Dashboard | KPIs (draft, in progress, on hold, handed over, overdue, drawings pending approval, open test failures, open and critical issues, purchase pending, awaiting QC); open jobs by phase; recent jobs; due within 14 days | data scope | `electrical:dashboard:view` |
| RRV Jobs list | number, title, status, phase, progress, customer, lead engineer, dates | status (open / specific), priority, phase, project, my jobs, search | `electrical:jobs:view` |
| Drawings register | drawing, job, type, revisions and status | awaiting approval | `electrical:drawings:view` |
| Purchase Req. | open BOM lines with PR link | procurement status | `electrical:purchase:view` |
| Testing register | tests across jobs | needs retest, phase | `electrical:testing:view` |
| Troubleshooting register | open issues across jobs | status, severity | `electrical:troubleshooting:view` |
| Export (Excel / CSV) | none exist | | |

### 2.3 Notifications and emails
See the table in [Workflows](workflows.md) section 3. Approval requests also reach approvers through the approval engine (including the email with Approve / Reject links described in the approval design; details in the platform documents). No other emails are sent by this module.

## 3. Data flow
```mermaid
flowchart LR
  F[Job, BOM, drawing, test forms] --> P[Gates and approval engine]
  P --> D[(electrical_* tables)]
  U[Drawing and job files] --> S[SharePoint Electrical-media]
  D --> Q[Quality inspection]
  D --> R[P2P PR prefill]
  D --> M[Production BOM merge]
  D --> N[Bell and Teams notifications]
```
Figure 1: Where Electrical data goes. Text equivalent: forms feed gates and approvals; results sit in the `electrical_` tables; files go to SharePoint; the job feeds Quality (inspection), Procurement (PR prefill) and Production (BOM merge); events go to bell and Teams.

## Open points
- verify: exact on-screen labels of the BOM, Panel, Cable, Test, Issue and handover forms (taken from model fields and tour ids).
- verify: upload size and type limits.
- Gap for the owner: other modules produce managed Word documents; Electrical produces none (for example no Word electrical BOM or test report). Decide whether a test report and BOM should be generated as Word documents.

## Related documents
- [Overview](overview.md) · [Requirements](requirements.md) · [Workflows](workflows.md)
