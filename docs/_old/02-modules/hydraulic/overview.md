---
doc_id: ERP-MOD-HYD-001
title: Hydraulic and Pneumatic: overview
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Product owner, developers, analysts, administrators
last_verified: 2026-11-25
review_cycle: Monthly
---

# Hydraulic and Pneumatic: overview

## 1. Purpose and place in the business flow
The module (app key `hydraulic`, shown as "Hydraulic & Pneumatic") holds the design side of the fluid-power systems Premnath Rail Tools builds into its machines: the system register, the component master, circuit diagrams under revision control, system BOMs, engineering calculations and pressure, leak and flow tests. Every record is tagged **hydraulic** or **pneumatic**; components can also be tagged **both**.

In the core flow (Customer > BD > R&D > **Design/EHP** > **BOM** > Store/Purchase > Production > **QC** > ...) it sits in Design/EHP (circuits, calculations) and BOM (system BOM), and feeds Production (released BOM merged into a Production BOM; the RRV Build stage "Hydraulic Integration" reads test results) and QC (tests).

Since the owner's plan rule R5 (no monitoring of RRV systems; decided 2026-10-07: export and drop maintenance, service and spares) the module **no longer maintains** systems after sale: maintenance plans, service records and spare parts are retired and read-only. This document describes the code on 2026-11-25. The wider re-scope (Pneumatic as its own app, per-vehicle tests, Design register, shared BOM engine) is a proposal; see [rescope-plan.md](rescope-plan.md).

The hydraulic **calculators of the R&D module** (locomotive hydrostatic drive, `/dashboard/rnd/hydraulic`, table `hydraulic_calculations`) are a different tool, are not documented here and are not to be changed. This module's Calculations tab links to it for R&D users.

## 2. Scope
| In scope (built) | Out of scope / deferred |
|---|---|
| System register (HYS / PNS) with ratings, fluid, cleanliness target, owner, plant, links to ERP machine and Project / Unit | Pneumatic as a separate app key, nav and permission rows (one app today) |
| Component master with category ratings and optional Store item link | Mandatory Item Master link for components (optional today) |
| Circuits with revisions A, B ... and review | Circuits in the Design register |
| System BOMs with circuit tags, release and revisions, CSV export | Shared BOM tables; Engineering module |
| 13 saved calculation types computed on the server (10 hydraulic, 3 pneumatic) | Attach calculation to a drawing |
| Tests with readings, auto-judgement and sign-off; retest | Per-vehicle test link (`rrv_build_id`); required test lists |
| Documents in SharePoint | Reports and Settings tabs |
| **Retired (read-only):** maintenance plans, service records, spare parts, running hours, plant location, commissioned-on | Final drop of those tables and fields after export (not done) |

## 3. Screens and navigation
Tabs exactly as in `HydraulicNav.tsx` (7 tabs). Maintenance, Service Records and Spare Parts pages no longer exist.

| Tab | Route | Purpose | Main actions |
|---|---|---|---|
| Dashboard | `/dashboard/hydraulic` | KPI cards (Hydraulic Systems, Pneumatic Systems, In Service, Tests (30 days), Circuits in Review, Draft BOMs, Component Master) and recent tests | Click a card to open the list |
| Systems | `/systems` | System register (All, Hydraulic, Pneumatic); system page with documents | New system, edit, delete |
| Components | `/components` | Component master | New component, edit, delete |
| Circuits | `/circuits` | Circuit list and circuit page with drawings and revision history | New circuit, Submit for Review, Approve, Return for Changes, Raise New Revision |
| BOM | `/bom` | System BOM list and BOM page | New BOM, Submit for Release Approval, Release, Raise New Revision, Export CSV, Delete |
| Calculations | `/calculations` (`/new` is the calculator) | Saved calculations | Calculate, save |
| Testing | `/testing` | Tests and inspections | New test, Start Test, Complete Test / Submit Result for Sign-off, Raise Re-test |

Settings and Reports tabs do not exist. All pages use signed record references.

## 4. Roles and access
Permission ids `hydraulic:<tab>:<action>`; generated catalogue: [Permissions](../../12-reference/permissions.md), section Hydraulic & Pneumatic.

| Tab | Actions |
|---|---|
| Dashboard | view |
| Systems | view, create, edit, delete |
| Components | view, create, edit, delete |
| Circuits | view, create, edit, delete, approve |
| BOM | view, create, edit, delete, submit, approve, export |
| Calculations | view, create, edit, delete |
| Testing | view, create, edit, delete, submit, approve |

Features: documents panels (Systems, Components, Circuits, Testing), System owner picker, Circuit Revision history and Submit for review, BOM Raise new revision, BOM **Prices & costs** (sensitive), Testing Raise re-test and Tester picker.

| Role / grant | Can do | Data scope (module key `hydraulic`) |
|---|---|---|
| Any user with the app | Reads what the tab grants allow | Systems: own = created by me, assigned = system owner, plant = system's plant. Circuits: own = created or submitted by me. BOMs: own = created by me. Tests: own = created by me, assigned = tester. Components, calculations and lookups are not scoped |
| `circuits:approve` holder | Approves or returns a circuit (never its submitter) | |
| `bom:approve` holder | Releases a BOM | |
| `testing:approve` holder | Signs off a test result | |
| Role visibility `hydraulic:systems` | Limits which system types (hydraulic / pneumatic) a role can pick | |
| Admin | Not an approver by being admin (owner decision 2026-11-04) | |

## 5. Approvals
Generated list: [Approval types](../../12-reference/approval-types.md); all start switched OFF until an admin enables them in Organization > Approval Workflows.

| Document type (key) | Approver rule (default) | Self-approval default | Distinct approvers | Setting |
|---|---|---|---|---|
| Hydraulic / pneumatic circuit (`hydraulic.circuit`) | Stage "Circuit approver": holders of `hydraulic:circuits:approve` | No | No (four-eyes also in code) | Approval Workflows |
| Hydraulic BOM release (`hydraulic.bom_release`) | Stage "BOM approver": holders of `hydraulic:bom:approve` | Yes | No | Approval Workflows |
| Hydraulic test result (`hydraulic.test_result`) | Stage "Test approver": holders of `hydraulic:testing:approve` | Yes | No | Approval Workflows |

An approver using the old Release or Complete Test action approves in one step (submit and approve). A user without the approve permission uses the Submit routes. If nobody but the submitter holds the permission the request cannot be routed and the user gets a 422 naming the permission.

## 6. Data
Tables prefixed `hyd_`. Full columns: [Database dictionary](../../12-reference/database/hydraulic.md).

| Table | Holds | Numbering |
|---|---|---|
| `hyd_systems` | System: type, application, status, ratings, fluid, cleanliness target, owner, plant, ERP machine, Project / Unit. Flow is L/min for oil and Nl/min for air | `HYS-YYYY-NNNN`, `PNS-YYYY-NNNN` |
| `hyd_components` | Component master: category ratings, optional Store item, free label/value specifications | `<CAT>-NNNN` e.g. `PMP-0001` (not year-scoped) |
| `hyd_circuits` | One row per revision; rows share `circuit_number` | `CKT-YYYY-NNNN`, revision A, B ... Z, AA |
| `hyd_boms`, `hyd_bom_items` | System BOM revision and its lines (component, circuit tag, quantity, UOM) | `HBOM-YYYY-NNNN` hydraulic, `PBOM-YYYY-NNNN` pneumatic, revision letter |
| `hyd_calculations` | Saved calculation; `results` recomputed on the server from `inputs` | `HCALC-YYYY-NNNN` |
| `hyd_tests`, `hyd_test_readings` | Test with readings and limits | `HTST-YYYY-NNNN`, `PTST-YYYY-NNNN` |
| `hyd_documents` | SharePoint files attached to a system, component, circuit, test or service record | none |
| `hyd_maintenance_plans`, `hyd_service_records`, `hyd_service_parts`, `hyd_spare_parts` | **Retired**: read-only history | `HMP-`, `HSR-`, `HSP-` |

Soft delete everywhere; all models are in the audit trail.

## 7. Interfaces
- **API:** [Hydraulic API reference](../../12-reference/api/hydraulic.md) (77 operations on 2026-11-25).
- **Store:** components and spares can link a Store item; the Production BOM merge needs every BOM component linked to a Store item.
- **Production:** `production/discipline.py` merges a **released** hydraulic BOM into a draft Production BOM; the RRV Build stage `hydraulic_integration` requires, for every non-decommissioned system of the build's machine, a latest completed test that is pass or conditional (`production/service.py`).
- **ERP / PM:** a system links to an ERP machine and a Project / Unit.
- **R&D:** link from the calculator to the R&D hydrostatic-drive tool (a separate module).
- **Notifications:** [events](../../12-reference/notification-events.md) (section hydraulic): circuit review (bell, Teams), circuit approved or returned (bell), BOM submitted (bell, Teams), BOM released and revised (bell), test result waiting for sign-off (bell, Teams), test failed (bell, Teams).
- **Scheduled jobs:** none in [scheduled jobs](../../12-reference/scheduled-jobs.md). The old maintenance-due reminders are not scheduled.

## 8. Settings (gear icon)
No settings page. Control is through the Role editor (permissions, "Assign to" rules for system owner and tester, system-type visibility) and Approval Workflows.

## 9. Known limits and deferred items
- Pneumatic shares the `hydraulic` app and permission rows; no separate sidebar entry.
- System status still has seven values (Design, Under Build, Testing, Commissioned, In Service, Under Maintenance, Decommissioned); the proposed Active / Obsolete is not built.
- The dashboard API still computes maintenance, service and spare-stock figures from the retired tables, although the screen no longer shows most of them.
- Running hours, commissioned-on and location are rejected on write (422) when non-empty but the columns remain.
- Deleting a system is blocked while it has open retired service records; those can only be cancelled.
- Tests are not tied to a vehicle or RRV Build; Production uses "latest completed test of the system".
- No Word documents are generated; the BOM has a CSV export only.

## Open points
- verify: whether the system form still offers a Status picker and which values it shows.
- verify: button label for BOM "Submit for Release Approval" shown only to users without approve (page logic).
- verify: dashboard UI fields still reading retired KPIs (page lines 116-126 show seven cards only).
- Owner decision needed: proceed with HY-1 to HY-4 of the re-scope plan, or keep the current scope.

## Related documents
- [Requirements](requirements.md) · [Workflows](workflows.md) · [Inputs and outputs](io.md)
- [rescope-plan.md](rescope-plan.md) (proposal) · [Electrical](../electrical/overview.md) · [Engineering](../engineering/overview.md)
- [Permissions](../../12-reference/permissions.md) · [Approval types](../../12-reference/approval-types.md)
