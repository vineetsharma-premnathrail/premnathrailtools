---
doc_id: ERP-MOD-ENG-001
title: Engineering BOM: overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Engineering BOM: overview

## 1. Purpose and place in the business flow
**Finding on 2026-11-25: the Engineering module does not exist in the code.** There is no backend package `app/modules/engineering`, no `engineering` app key, no permission rows, no route in the API, no sidebar entry, no landing card, and no files under `frontend/src/app/dashboard/engineering` (the empty scaffold folders named in the plan hold no files). The only thing called "Engineering" in the product today is the heading "Engineering Document Control" on the Design page, the "Engineering Tools" feature name inside R&D (calculators), and text such as "Engineering BOMs" on the Design BOM list. None of these is a module called Engineering.

What exists is the **engineering BOM function spread over three modules**, which this document describes together with the plan for a thin Engineering module on top ([plan.md](plan.md), written 2026-10-06 by the owner, status Draft, nothing built):

| Piece | Where it lives | State |
|---|---|---|
| Design BOM: one BOM per product item, revisions R0, R1 ..., check and release by different people, tied to an engineering change, explosion and where-used | Design module (`backend/app/modules/design/models/bom.py`, `bom_service.py`, `routes/boms.py`, `whereused.py`; screens `dashboard/design/boms`) | Built |
| Electrical BOM (lines per job, own tables) | Electrical module ([overview](../electrical/overview.md)) | Built, separate tables |
| Hydraulic / pneumatic BOM (own tables, component master) | Hydraulic module ([overview](../hydraulic/overview.md)) | Built, separate tables |
| Hand-off of electrical and hydraulic BOMs into the Production BOM | Production BOM > "Electrical & hydraulic merge" (`production/discipline.py`, table `production_bom_discipline_merges`) | Built |
| RRV master BOM across all disciplines, freeze, push to Production, shortage run, long-lead and cost reports | Planned Engineering module | **Not built** |

In the core flow (Customer > BD > R&D > **Design/EHP** > **BOM** > Store/Purchase > Production > ...) this is the BOM step: one agreed parts list per RRV that Store, Purchase and Production can build and buy from.

## 2. Scope
| In scope (built today, across modules) | Out of scope / not built (proposal only) |
|---|---|
| Design BOM with release control and ECN link | `engineering` app key, nav, permissions |
| Merge of released hydraulic BOM and completed electrical BOM into a draft Production BOM | RRV master BOM, section waivers, freeze |
| | Discipline column and kind on Design BOM tables (`discipline`, `bom_kind`, `tag_number`, `make`, `part_number`, `long_lead`) |
| | Push to Production with diff, shortage runs, "Raise PR for shortage", long-lead and cost reports |
| | Migration of electrical and hydraulic BOM tables into the shared tables |

## 3. Screens and navigation
There are no Engineering screens. Where users work today:

| Tab / screen | Module | Purpose | Main actions |
|---|---|---|---|
| Design > BOMs | Design | Engineering BOMs, one per product item, released BOMs are what Store and Purchase build from | Create, revise, submit for check, check, release, explosion, where-used |
| Production > BOM & Routing | Production | Manufacturing BOM with routing | Merge electrical / hydraulic BOM, link to Design BOM, activate |
| Electrical > RRV Jobs > BOM | Electrical | Job component list | see [Electrical](../electrical/overview.md) |
| Hydraulic & Pneumatic > BOM | Hydraulic | System BOM | see [Hydraulic](../hydraulic/overview.md) |

## 4. Roles and access
No `engineering:*` permission exists in [Permissions](../../12-reference/permissions.md). Access is the permission of the module where the work happens: Design `boms` (view, delete, submit, approve; features Check & release, Revisions & lines, Explosion & export, Obsolete & reactivate, Where used, Timeline & comments, Owner), Production `bom` (view, create, edit, delete, approve, print; features include Electrical & hydraulic merge, Multi-level explosion, Design BOM link), Electrical `jobs.bom` and Hydraulic `bom`. The planned Engineering roles (discipline author, checker, approver, master coordinator, freeze approver, planner, viewer) are in [plan.md](plan.md) section 3 and are not implemented.

## 5. Approvals
No approval type is registered for Engineering. Related types in [Approval types](../../12-reference/approval-types.md): `design.change_notice` (engineering change notice), `electrical.bom_selection`, `hydraulic.bom_release`. Design BOM release is an engine type, `design.bom_revision` ("BOM revision release", stages Check then Approval, distinct approvers required, permission required).

## 6. Data
Built tables: `design_boms`, `design_bom_revisions`, `design_bom_lines`, `production_boms`, `production_bom_discipline_merges`, `electrical_bom_items`, `hyd_boms`, `hyd_bom_items`. Planned and not created: `engineering_section_waivers`, `engineering_production_pushes` (`EPP-YYYY-NNNN`), `engineering_shortage_runs` (`ESR-YYYY-NNNN`), `engineering_settings`, `engineering_cost_snapshots`; master BOM numbering `EBOM-RRV-NNNN` was planned. Database detail: [Design](../../12-reference/database/design.md), [Electrical](../../12-reference/database/electrical.md), [Hydraulic](../../12-reference/database/hydraulic.md).

## 7. Interfaces
- Design BOM release broadcasts to Store, P2P and Production (per the plan's reading of the Design code; verify).
- Production merge reads `ElectricalBomItem` and `HydBom` (`production/discipline.py`).
- Planned: prefilled multi-line PR from shortage; managed Word document for the master BOM; reminders and notifications (plan section 11). None exist.
- Scheduled jobs and notification events for Engineering: none in the generated references.

## 8. Settings (gear icon)
None. The planned settings (sections enabled, freeze approver, mandatory line fields, long-lead threshold of 45 days, shortage switches, cost basis) are listed in [plan.md](plan.md) section 9 and are not built.

## 9. Known limits and deferred items
- No cross-discipline BOM: electrical and hydraulic BOMs sit in their own tables; electrical lines may be free text; hydraulic lines point to the hydraulic component master, not the Item Master. Both must be mapped to Store items before they can be merged.
- No freeze gate and no cost roll-up or long-lead list.
- No where-used across all disciplines (Design where-used covers Design BOMs).
- Owner decisions that apply to the plan (2026-10-07): discipline heads, or a user the head assigns, release their own drawings in the Design register; the BOM approver stays as in the plan until the owner says otherwise.
- Word documents, reports: none.

## Open points
- Owner decision needed: build the Engineering module (plan phases 1 to 3), or keep the current Design BOM plus Production merge.
- verify: whether the empty scaffold folders `bom`, `calculations`, `change-requests`, `drawings`, `projects`, `reports` still exist on disk (git tracks no files in them).

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [plan.md](plan.md) · [Electrical](../electrical/overview.md) · [Hydraulic](../hydraulic/overview.md)
