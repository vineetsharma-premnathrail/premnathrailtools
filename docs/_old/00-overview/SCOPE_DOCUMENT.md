---
doc_id: ERP-OVR-008
title: Scope document
category: Overview
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Sponsor, project lead, module authors
last_verified: 2026-11-25
review_cycle: On change
---

# Scope document

Version 1.0 (2026-08-31) listed Purchase, P2P, Design, Electrical, Store, Vendor and HR as active and treated Finance as a future direction. Version 1.1 (2026-11-25) follows the code and the owner's live-module decisions. The master list is [objectives-and-scope.md](objectives-and-scope.md); this document keeps the scope boundaries in the Charter style and must agree with it.

## 1. Purpose
This document says what is included, what is excluded, what is planned, which modules are active, and where the portal stops and external systems begin. Detailed requirements are not here.

## 2. Scope principles
1. A custom ERP built around the core business flow.
2. Central, structured data.
3. Do not duplicate systems that already serve a purpose (SharePoint, Entra ID, Outlook).
4. Add modules one by one, on the owner's priority.
5. Live modules never depend on upcoming modules.

## 3. Status model
| Status | Meaning |
|---|---|
| Active (Live) | In the main sidebar and in daily use |
| Upcoming | Built in code, listed under UPCOMING in the sidebar, not in use |
| Not live (tab) | A tab inside a live module that is hidden or not yet in use |
| Under review | Decision pending |
| Out of scope | Excluded |
| Retired | Previously included, removed |

## 4. Module scope
| Module | Status | Boundary |
|---|---|---|
| Platform and Organization | Active | Users, roles, data scope, approval workflows, audit, security, sessions |
| CRM | Active | Customers, inquiries, tenders, quotations, products, Knowledge Hub |
| R&D | Active | Requirements, tasks, prototypes, documents, calculators (calculators never edited) |
| Procurement | Active | Purchase requisitions, vendors, RFQ, purchase orders, MIS |
| Store & Inventory | Active | Item Master, stock, GRN, issues, transfers, adjustments |
| Quality | Active, incoming inspection only | NCR, inspection plans, in-process, final, first article, calls, standards, CAPA, complaints, supplier quality and documents are Not live |
| Project Management | Active | All Projects (with machine register), board, tasks, milestones |
| Service Module | Active | Service requests, contracts, recycle bin, reports |
| Finance & Accounting | Active | Ledgers, vouchers, invoices, payments, bank, GST, assets, costing, period and year close |
| Production | Upcoming | RRV builds, work orders, shop floor |
| Maintenance | Upcoming | Requests, work orders, assets, PM schedule |
| Electrical | Upcoming | RRV electrical jobs, drawings, testing |
| Hydraulic & Pneumatic | Upcoming | Systems, components, circuits, BOM |
| HR & Admin | Upcoming | Employees, leave, attendance, claims |
| Design | Upcoming | Drawings, BOMs, reviews, change notices |
| Sales | Retired (2026-10-30) | Products moved into CRM |
| Order Project | Retired (2026-10-27) | A sales order now creates a project in All Projects |

## 5. External systems
| System | Scope |
|---|---|
| Microsoft Entra ID | In: sign-in and user sync. Portal does roles, permissions, scope |
| SharePoint | In: link and open documents. Out: rebuilding document storage |
| Microsoft Teams | In: app tab, notifications |
| Microsoft Graph and email | In: used by the backend |
| Payroll system | Out: stays external |
| Accounting tool used for PO numbers | Out: its PO number is recorded on the portal PO (Upload PO) |
| Outlook | Out |

## 6. Explicitly out of scope
Email client; document-storage platform; iPhone app and public app stores; payroll; admin-configurable modules, tables and views; unapproved modules; railway zone units, Region and CRM merge tools (built and reverted 2026-11-23, do not rebuild unasked); e-invoice generation and TDS.

## 7. Finance
Version 1.0 contained a history note about a former external system of record for accounting. That is dropped. Finance & Accounting is live in the portal (permission group "Finance & Accounting"; tabs are in the [permission catalogue](../12-reference/permissions.md)). Standards chosen by the owner: periodic inventory, no TDS, e-invoice fields only, ledger roles and a voucher series per financial year.

## 8. HR
HR & Admin is built and upcoming. The portal owns employee records, leave and attendance; payroll stays in the external payroll system; wages and contractor bills are deferred (owner decision). The alternative "lightweight HR" in version 1.0 is closed.

## 9. Future scope
Remaining Quality tabs, the shared engineering BOM plan ([engineering](../02-modules/engineering/plan.md)), the reports and documents plan ([reports-documents](../02-modules/reports-documents/plan.md)), and the upcoming modules. These are possibilities until the owner asks for them.

## 10. Department expansion
A module goes live when the need and requirements are understood, the priority is confirmed, and the owner approves. Then: module definition, development, testing, release.

## 11. What this document does not define
Field-level requirements, UI behaviour, database, API, coding standards, security detail, test cases, deployment.

## 12. Scope change
Review scope when a module is approved, removed, goes live, or changes responsibility; when an external boundary changes; or when an excluded item is approved. Major scope decisions need the sponsor named in the [Project Charter](PROJECT_CHARTER.md).

## 13. Changes from version 1.0
- Module list replaced with the as-built list and live status.
- Purchase (service-linked) and P2P merged under Procurement; Vendor is shared with Finance.
- Finance moved from future to active; Quality, Project Management added.
- Sales and Order Project marked retired.
- Mobile and desktop moved from future to built (Android, Windows).
- Removed the accounting-system history note.

## Open points
- verify: live list against the owner's latest statement (last 2026-11-06).
- verify: Windows and Android app scope and release state.
- Approval block of version 1.0 was unsigned; version 1.1 sign-off pending.

## Related documents
[objectives-and-scope.md](objectives-and-scope.md), [project-overview.md](project-overview.md), [PRD.md](PRD.md), [BRD.md](BRD.md), [PROJECT_CHARTER.md](PROJECT_CHARTER.md).
