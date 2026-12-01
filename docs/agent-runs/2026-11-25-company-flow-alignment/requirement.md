# Requirement: make the portal follow the company's own flow

Date: 2026-11-25 · Size: **L** (3+ modules, approvals, new tables, cross-module links) · Status: plan only, nothing built.

## Request (business words)
The owner shared the company's end-to-end flowchart (customer order to project closure) and asked what in the portal does not match the organization, then asked for a plan. Sources used:
- Company flowchart: order / project creation, project planning, multidisciplinary engineering and R&D, four design disciplines (mechanical, electrical, hydraulic, pneumatic), design coordination and review, revision-based and continuous design release, BOM release, production planning and scheduling, material requirement identification, procurement and inventory, issue, production execution, assembly, inspection and testing, a "design change / new requirement?" decision, final quality approval, completion, dispatch and closure. Loops: new BOM revisions feed material requirement; production feedback feeds engineering.
- Company SOP set (Control Documents): BOM release, long-lead register, PO acknowledgement, vendor MTC register, inspection and test plan, NCR, job card, packing list and loading record, handover and warranty record. Each has a hard stop and a gate (G0 to G8).
- R&D sign-off matrix and monthly plan workbook.
- This session's audits: workflow mismatch list, Production module review, R&D task and Design BOM comparison.

## Place in the core flow
Customer, BD, R&D, Design/EHP, BOM, Store/Purchase, Production, QC, Dispatch, Commissioning, Machine, Service, Finance. This requirement touches every step from BOM to Dispatch/Service, plus the BOM to Purchase link that is missing today.

## Module status (owner list, 2026-11-05/06)
Live: Dashboard, My Approvals, Service, R&D, CRM, Procurement, Store and Inventory, Quality (incoming inspection only), Project Management, Finance, Organization.
Upcoming: Design, Production, Electrical, Hydraulic and Pneumatic, HR, Maintenance.
Rule: new fields on live screens are optional; no live screen may need data from an upcoming module; links from live to upcoming modules go through nullable ids only.

## Protected files at start (modified by other sessions, not ours)
`git status --short` at intake showed uncommitted work, mainly Procurement (PR form with typed items, PR notifications and file drop) and Store (items, material issues, ISO registers):
backend: `alembic/env.py`, `app/main.py`, `app/core/jobs.py`, `app/core/features/p2p.py`, `app/core/events/direct_supply_finance.py`, p2p `access.py`, `models/p2p_request.py`, `notify.py`, `routes/p2p_requests.py`, `routes/pr_lines.py`, `schemas/p2p_request.py`, store `routes/items.py`, `routes/material_issues.py`, `services/iso_registers.py`, plus a new alembic file and others.
frontend: `dashboard/p2p/new/page.tsx`, `dashboard/p2p/[id]/page.tsx`, store `issues/[id]/page.tsx`, store `page.tsx`, `lib/storePrintApi.ts`, `types/index.ts`, three tour configs.
Other: `docker-entrypoint.sh`.
Consequence: the Procurement phase must wait until that PR/Store work is committed, or touch only its own hunks.
Alembic head at intake: `b7e2d4a9c1f3` (single head).

## Open decisions (recommendation first)
| # | Decision | Recommendation |
|---|---|---|
| D1 | One BOM with discipline sections, or separate Design, Hydraulic, Electrical BOMs | One authoritative Design BOM with discipline sections (the SOP says one authoritative BOM). Component masters stay. |
| D2 | Where the sign-off matrix lives and who edits it | A table in Organization, edited by the admin, each change approved through the approval engine by the Director-Engineering role. |
| D3 | PR lines typed by hand (2026-11-18) versus Item Master items (rule 19) | Keep typing for now, but link each line to an Item Master item at buyer or GRN time, and let MRP read only linked lines. Needs the owner's call. |
| D4 | Where gates G0 to G8 live | Inside Project Management, on the project, not a new module. |
| D5 | Sales leftovers in Production | Keep tables and nullable links until production data is audited; no deletion now. |
| D6 | Who authorises NCR use-as-is and repair | The company says only the Director-Engineering, not delegated. Needs the owner to say whether that person is a Partner in the portal, or a role to add. |
| D7 | Department "Reports to" data versus the real reporting table | Fix the data first; approval routes depend on it. |

## Genuinely open for the owner
D3, D6 and the choice of the first phase. The rest follow the recommendations unless changed.
