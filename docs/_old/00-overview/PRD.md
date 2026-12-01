---
doc_id: ERP-OVR-006
title: Product requirements document (PRD)
category: Overview
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Sponsor, product owner, module authors, testers
last_verified: 2026-11-25
review_cycle: On change
---

# Product requirements document (PRD)

Version 1.0 was approved on 2026-08-31 and described a web-only product with a basic module list. Version 1.1 (2026-11-25) describes the product as built, checked against the code. Changes are in section 16.

## 1. Purpose
The PRD turns the [BRD](BRD.md) into product capabilities. Detailed requirements are in the [SRS](SRS.md) and each module's `requirements.md`.

## 2. Product vision
One interconnected internal platform for Premnath Rail Tools that follows the core business flow (Customer, BD, R&D, Design/EHP, BOM, Store/Purchase, Production, QC, Dispatch, Commissioning, Machine, Service, Finance), with controlled access and an audit trail. SharePoint stays the document store; the portal gives business context and controlled access.

## 3. Product goals
1. One record per business object, passed from department to department.
2. Role, tab, action and data-scope based access, deny by default.
3. One approval engine for every module.
4. Documents in SharePoint, generated documents as Word.
5. Audit of important actions.
6. Modules added one by one; live modules never depend on upcoming ones.
7. Clients: web, Teams tab, Windows desktop app, Android app.

## 4. Target users
About 200 employees. User classes and roles: [stakeholders-and-roles.md](stakeholders-and-roles.md).

## 5. Platform strategy
| Client | Status |
|---|---|
| Web application | Live, primary |
| Microsoft Teams tab | Live (silent sign-in; notifications) |
| Windows desktop app | Built (Electron, `desktop/`); download from the portal's Windows app page |
| Android app | Built (Flutter, `mobile/`); private distribution only; no iPhone app (owner decision 2026-10-30) |

Version 1.0 listed desktop and mobile as future. They now exist; verify: release state and coverage of the mobile app.

## 6. Authentication and authorization
Microsoft Entra ID single sign-on authenticates. The portal authorizes with roles (ticks per module, tab, feature and action), per-person extra grants and data scope per module. Details: [permissions](../12-reference/permissions.md).

## 7. Modules as built
Live status follows the sidebar and the owner's decisions of 2026-11-05 and 2026-11-06 (see [project-overview.md](project-overview.md)).

| Module | Status | Product capabilities (high level) | Requirements |
|---|---|---|---|
| Platform and Organization | Live | Sign-in, users, roles, data scope, approval workflows, delegations, security and sessions, audit logs, access reviews, SoD, system monitor, cockpit, notifications, search | [platform](../02-modules/platform/requirements.md) |
| CRM | Live | Customer organizations, inquiries and tenders (stages, quotations, TOR to R&D, approvals), products and applications, Knowledge Hub, reports, bulk import | [crm](../02-modules/crm/requirements.md) |
| R&D | Live | Requirements, tasks, prototype and research projects, documents, engineering calculators with history and Word/PDF reports | [rnd](../02-modules/rnd/requirements.md) |
| Procurement | Live | Purchase requisitions (purpose, per-line buyer), vendors, RFQ, Upload PO, purchase orders, MIS report | [p2p](../02-modules/p2p/requirements.md) |
| Store & Inventory | Live | Item Master, stock, bins, movements, adjustments, GRN with quality-check flag, returns, issues, transfers, reservations | [store](../02-modules/store/requirements.md) |
| Quality | Live (incoming slice) | Dashboard, My Inspections, Inspection Lots, Masters, Reports, Quality Settings | [quality](../02-modules/quality/requirements.md) |
| Project Management | Live | All Projects (with machine register), department board, my tasks, milestones, documents, history | [projects](../02-modules/projects/requirements.md) |
| Service Module | Live | Service requests, contracts (AMC / CMC), reports, recycle bin, settings | [service-commissioning](../02-modules/service-commissioning/requirements.md) |
| Finance & Accounting | Live | Masters, journals, purchase and sales documents, payments, bank, GST, receivables and payables, assets, costing, planning, period and year-end close | [finance](../02-modules/finance/requirements.md) |
| Design | Upcoming | Drawings, BOMs, reviews, change notices, library | [design](../02-modules/design/requirements.md) |
| Electrical | Upcoming | RRV electrical jobs, drawings, testing, troubleshooting | [electrical](../02-modules/electrical/requirements.md) |
| Hydraulic & Pneumatic | Upcoming | Systems, components, circuits, BOM, calculations, testing | [hydraulic](../02-modules/hydraulic/requirements.md) |
| Production | Upcoming | RRV builds, work orders, shop floor, planning, BOM and routing | [production](../02-modules/production/requirements.md) |
| Maintenance | Upcoming | Requests, work orders, assets, PM schedule, spares | [maintenance](../02-modules/maintenance/requirements.md) |
| HR & Admin | Upcoming | Employees, leave, attendance, claims, safety, self-service | [hr](../02-modules/hr/requirements.md) |

Retired: Sales module (2026-10-30), Order Project (2026-10-27).

## 8. Cross-cutting product features
| Feature | Behaviour |
|---|---|
| Approvals | One workflow per document type, start OFF, admin switches on; Partners are the top level; approval emails with Approve and Reject on a confirm page |
| Notifications | Bell, Teams, email by role and event: [events](../12-reference/notification-events.md) |
| Scheduled jobs | Reminders, escalations, user sync, log pruning: [jobs](../12-reference/scheduled-jobs.md) |
| Documents | Word first ("Save & Edit in Word"), PDF second; SharePoint storage; signed share links |
| Record links | Signed record references; edited links show Invalid link |
| Safe saving | Idempotency-Key against double save; form drafts; edit conflict check |
| Recycle Bin | Where a module has one, deleted records are restorable |
| Guided tours | Per-screen tours (for example CRM) kept current before each push |
| Search and dashboards | Role-based dashboards per module; list filters behind one funnel button; count chips filter lists |

## 9. Non-goals
The portal does not replace Outlook, SharePoint or Microsoft Entra ID. It has no iPhone app. Admins cannot add modules, tables or views by configuration. Payroll stays in the external payroll system.

## 10. Data migration
Import with templates and duplicate rules per module; existing data is cleaned first. See the module `io.md` files.

## 11. Product constraints
See [objectives-and-scope.md](objectives-and-scope.md) section 6.

## 12. Product risks
See [objectives-and-scope.md](objectives-and-scope.md) section 8.

## 13. Success metrics
Same criteria as [objectives-and-scope.md](objectives-and-scope.md) section 1. Adoption 80%, 1 hour per user per week, satisfaction above 4 of 5, availability above 99.5% and page load under 2 seconds are directional targets with no baseline yet.

## 14. Documentation relationship
Charter, BRD, PRD, SRS, architecture, module documentation, testing, deployment, operations. Map: [project-overview.md](project-overview.md) section 8.

## 15. Approval
Sign-off of version 1.1 by the sponsor and the project lead is pending (version 1.0 table was unsigned in the source).

## 16. Changes from version 1.0
- Platform: desktop and mobile are no longer future; Windows and Android clients exist.
- Module list: added Finance, Quality, Project Management, Production, Maintenance, Hydraulic & Pneumatic; removed the separate Purchase and Vendor product modules (Procurement holds both; the vendor master is shared with Finance).
- Replaced "Design = document upload" and "Electrical = work orders" with the current capabilities.
- HR is no longer only a directory.
- Dropped the sentence that only a web app exists; added the live and upcoming split.
- Removed "Finance, Production, Quality, Maintenance as potential future modules": Finance and Quality (incoming) are live, the others are built and upcoming.

## Open points
- verify: Windows and Android app release state and feature coverage.
- verify: global search scope; no search page was checked for this version.
- verify: Hydraulic and Pneumatic, Design, Electrical capabilities are summarised from the permission catalogue, not tested.

## Related documents
[BRD.md](BRD.md), [objectives-and-scope.md](objectives-and-scope.md), [SRS.md](SRS.md), [SCOPE_DOCUMENT.md](SCOPE_DOCUMENT.md), [PROJECT_CHARTER.md](PROJECT_CHARTER.md).
