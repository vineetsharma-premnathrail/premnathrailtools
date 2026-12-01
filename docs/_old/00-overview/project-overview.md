---
doc_id: ERP-OVR-001
title: Project overview
category: Overview
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Everyone: management, new team members, auditors
last_verified: 2026-11-25
review_cycle: On change
---

# Project overview

## 1. What the portal is
The Premnathrail Portal is the internal ERP of Premnath Rail Tools. One web application, also available inside Microsoft Teams, as a Windows desktop app and as an Android app, connects the departments that design, buy, build, test, deliver and service the company's rail-road vehicles (RRV) and other machines.

It is a custom-built system. It does not replace SharePoint (document storage), Microsoft Entra ID (sign-in) or Outlook (email); it connects to them.

## 2. Why it exists
Before the portal, each department kept its own Excel files, documents and email threads. This gave no single view of a customer inquiry, a machine, a purchase or a service request, and the same data was typed several times. The portal keeps one record per business object, moves it from department to department, controls who can see and approve it, and keeps an audit trail.

## 3. Users
About 200 employees plus a few external parties (vendors who open an emailed link, customers or TOR recipients who receive a signed document link). Sign-in is by Microsoft work account (single sign-on). See [stakeholders-and-roles.md](stakeholders-and-roles.md).

## 4. Core business flow
Every module is judged against this flow (owner rule, recorded in `CLAUDE.md`).

```mermaid
flowchart LR
  C[Customer] --> BD[BD / CRM]
  BD --> RD[R&D]
  RD --> DE[Design / EHP]
  DE --> BOM[BOM]
  BOM --> SP[Store / Purchase]
  SP --> PR[Production]
  PR --> QC[QC]
  QC --> DI[Dispatch]
  DI --> CO[Commissioning]
  CO --> MA[Machine]
  MA --> SV[Service]
  SV --> FI[Finance]
```
*Figure 1. The core business flow, from customer to finance.*

| Step | What happens | Main module (code) | Live? |
|---|---|---|---|
| Customer | Customer organizations and contacts are kept once | CRM | Live |
| BD | Inquiries, tenders, quotations, customer PO | CRM | Live |
| R&D | Customer requirement is studied, prototypes, technical offer, calculators | R&D | Live |
| Design / EHP | Drawings, BOM revisions, change notices for mechanical, Electrical, Hydraulic and Pneumatic work | Design, Electrical, Hydraulic & Pneumatic | Upcoming |
| BOM | Released bill of materials drives buying and building | Design (and discipline BOMs) | Upcoming |
| Store / Purchase | Purchase requisitions, RFQ, PO, GRN, stock, issues | Procurement, Store & Inventory | Live |
| Production | RRV builds, work orders, shop floor | Production | Upcoming |
| QC | Incoming inspection (live), other inspections (not live) | Quality | Live (incoming slice only) |
| Dispatch | Delivery of the machine | Project Management / Service Module | verify: no separate dispatch screen checked |
| Commissioning | Site commissioning and handover | Service Module | Live |
| Machine | Machine register, warranty, projects as sold units | Project Management (All Projects), Service Module | Live |
| Service | Service requests, visits, contracts (AMC / CMC) | Service Module | Live |
| Finance | Ledgers, invoices, payments, GST, period close | Finance & Accounting | Live |

## 5. Modules and live status
"Live" means the module appears in the main sidebar and is in daily use. "Upcoming" modules sit under the folded UPCOMING heading in the sidebar (`frontend/src/components/Sidebar.tsx`). By owner decision on 2026-11-05, upcoming modules are not worked on unless the owner asks, live modules never link to them, and they must never block a live flow. Quality went live on 2026-11-06 with the incoming-inspection slice only.

| Module (sidebar name) | Code key | Status | Notes | Requirements |
|---|---|---|---|---|
| Dashboard | (shared) | Live | Home page for every user | [SRS](SRS.md) |
| My Approvals | `approvals` | Live | Shown only to people named as approver in some workflow | [platform](../02-modules/platform/requirements.md) |
| Service Module | `erp` | Live | Service requests, contracts, recycle bin | [service-commissioning](../02-modules/service-commissioning/requirements.md) |
| R&D | `rnd` | Live | Requirements, tasks, prototypes, documents, engineering calculators (calculators are never edited) | [rnd](../02-modules/rnd/requirements.md) |
| CRM | `crm` | Live | Customers, inquiries and tenders, products, Knowledge Hub | [crm](../02-modules/crm/requirements.md) |
| Procurement | `p2p` | Live | Purchase requisitions, vendors, RFQ, purchase orders, MIS | [p2p](../02-modules/p2p/requirements.md) |
| Store & Inventory | `store` | Live | Item master, stock, GRN, issues, transfers | [store](../02-modules/store/requirements.md) |
| Quality | `quality` | Live (incoming slice) | Dashboard, My Inspections, Inspection Lots, Masters, Reports. Not live: NCR, inspection plans, in-process, final inspection, first article, inspection calls, standards, CAPA, complaints, supplier quality, documents | [quality](../02-modules/quality/requirements.md) |
| Project Management | `projects` | Live | All Projects (includes the machine register), department board, tasks | [projects](../02-modules/projects/requirements.md) |
| Finance & Accounting | `accounts` | Live | Masters, journals, purchase and sales documents, payments, GST, assets, costing | [finance](../02-modules/finance/requirements.md) |
| Organization | `organization` | Live | Admin area: company, branches, departments, users, roles, approval workflows, audit logs | [platform](../02-modules/platform/requirements.md) |
| Production | `production` | Upcoming | RRV builds, work orders, shop floor, planning | [production](../02-modules/production/requirements.md) |
| Maintenance | `maintenance` | Upcoming | Requests, work orders, assets, PM schedule | [maintenance](../02-modules/maintenance/requirements.md) |
| Electrical | `electrical` | Upcoming | RRV electrical jobs, drawings, testing | [electrical](../02-modules/electrical/requirements.md) |
| Hydraulic & Pneumatic | `hydraulic` | Upcoming | Systems, components, circuits, BOM | [hydraulic](../02-modules/hydraulic/requirements.md) |
| HR & Admin | `hr` | Upcoming | Employees, leave, attendance, claims (payroll stays in an external payroll system, owner decision) | [hr](../02-modules/hr/requirements.md) |
| Design | `design` | Upcoming | Drawings, BOMs, reviews, change notices | [design](../02-modules/design/requirements.md) |
| Windows app page | (none) | Utility | Download page for the Windows desktop app | n/a |

Retired: the Sales module was removed on 2026-10-30 (Products moved into CRM; `backend/app/modules/sales` keeps only retired routes and legacy models). The Order Project object was removed on 2026-10-27. Engineering (shared BOM plan) has a plan document only: [engineering](../02-modules/engineering/plan.md).

## 6. Technology summary
| Layer | Technology (verified in `backend/requirements.txt`, `frontend/package.json`, `Dockerfile`) |
|---|---|
| Frontend | Next.js 16, React 19, TypeScript 5, Tailwind CSS 4 with inline styles, Zustand, TanStack Query, Chart.js, Axios, Teams JS SDK |
| Backend | FastAPI, SQLAlchemy 2, Pydantic 2, Alembic, APScheduler, MSAL, python-docx and reportlab for Word and PDF output |
| Database | PostgreSQL |
| Identity | Microsoft Entra ID single sign-on; Teams silent sign-in |
| Integrations | Microsoft Graph, SharePoint documents, Teams notifications, email |
| Clients | Browser, Teams tab, Windows desktop app (Electron, `desktop/`), Android app (Flutter, `mobile/`) |
| Runtime | Docker image (Python 3.12, Node 22); production deploys when `main` is pushed (Dokploy) |
| Style | Modular monolith, one repository: `backend/app/modules/<module>`, `frontend/src/app/dashboard/<module>` |

Details: [architecture](../01-architecture/architecture.md), [deployment](../07-deployment/deployment.md), [reference](../12-reference/README.md).

## 7. Key owner decisions
Decisions below are point-in-time notes from the owner's memory index and `CLAUDE.md`. Confirm in code before relying on one.

| Date | Decision |
|---|---|
| (standing) | The core business flow above is the test for every module |
| 2026-10-08 | Role-based access, deny by default; central approval engine for every module |
| 2026-10-19 | Roles only name approvers; one workflow per document type; workflows start switched off |
| 2026-10-07 and later | Partners (`is_partner`, set in Company Info) are the top approval level; the portal admin never approves by being admin (2026-11-04) |
| 2026-11-14 | The matrix tick alone decides authority; flags only route approvals |
| 2026-10-11 | Purchase lines carry `store_item_id`; items are never matched by name |
| (standing) | Page links use signed record references, never raw ids |
| (standing) | Generated business documents are Word documents ("Save & Edit in Word"), PDF is secondary |
| 2026-10-28 | No double save (Idempotency-Key) and form drafts on every create form |
| 2026-10-30 | Mobile app is Android only (private distribution); Sales module removed |
| 2026-11-05 / 2026-11-06 | Only the listed modules are live; Quality live with incoming inspection only |
| (standing) | R&D calculator pages and formulas are not changed |

## 8. How the documentation is organised
The standard is in [DOCUMENT_CONTROL.md](../DOCUMENT_CONTROL.md).

| Folder | Content |
|---|---|
| `00-overview` | This folder: overview, objectives, SRS, stakeholders, glossary, charter, BRD, PRD, scope |
| `01-architecture` to `09-operations` | Architecture, modules, database, security, integration, setup, deployment, testing, operations |
| `10-user-and-admin` | User and administrator manuals |
| `11-decisions` | Decision records (ADRs) |
| `12-reference` | Generated from code: API, tables, permissions, approvals, jobs, settings |
| `13-ui-ux`, `14-audit-compliance`, `15-api` | UI standard, audit and compliance, API guide |
| `releases` | One file per released version |

Reading order for a newcomer: this file, [objectives-and-scope.md](objectives-and-scope.md), [glossary.md](glossary.md), then the module `overview.md` you work in.

## Open points
- verify: whether Dispatch has its own screen or is covered by the Service Module and Project Management stages.
- verify: pages for upcoming modules may still be reachable by direct permission; live status here follows the sidebar.
- The owner should confirm the live list in section 5 (last owner statement 2026-11-06).

## Related documents
[objectives-and-scope.md](objectives-and-scope.md), [SRS.md](SRS.md), [stakeholders-and-roles.md](stakeholders-and-roles.md), [glossary.md](glossary.md), [../12-reference/permissions.md](../12-reference/permissions.md).
