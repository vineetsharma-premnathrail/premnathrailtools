---
doc_id: ERP-OVR-005
title: Business requirements document (BRD)
category: Overview
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Sponsor, management, department heads, business analysts
last_verified: 2026-11-25
review_cycle: On change
---

# Business requirements document (BRD)

Version 1.0 was approved on 2026-08-31. Version 1.1 (2026-11-25) re-checks every statement against the code and aligns the document with [objectives-and-scope.md](objectives-and-scope.md). Changes from 1.0 are listed in section 17.

**Project Lead:** Vineet Sharma. **Sponsor and final approver:** as named in the [Project Charter](PROJECT_CHARTER.md).

## 1. Purpose
This document states the business needs the portal meets. It stays at business level. Screens, APIs and tables are in the module documents and the [SRS](SRS.md).

## 2. Business context
Premnath Rail Tools designs and builds rail-road vehicles (RRV) and related machines. Departments used to keep information in Excel files, documents and email. The portal is a custom ERP that connects them. It uses Microsoft Entra ID for sign-in, SharePoint for documents and Teams for notifications and access; it does not replace them.

## 3. Business objectives
| ID | Objective | Status in the product |
|---|---|---|
| BR-O-01 | Centralize business information | Met for live modules |
| BR-O-02 | Connect departments through controlled workflows | Met along the live part of the core flow |
| BR-O-03 | Give management and authorized staff a view of relevant activity | Dashboards and reports per module |
| BR-O-04 | Standardize processes with workflows | Central approval engine, 48 document types ([list](../12-reference/approval-types.md)) |
| BR-O-05 | Reduce duplicate and disconnected records | Item Master ids, shared vendor master |
| BR-O-06 | Access by responsibility | Roles, ticks, data scope |
| BR-O-07 | Link records to SharePoint documents | Implemented; see [sharepoint](../05-integration/sharepoint.md) |
| BR-O-08 | Add modules without rebuilding | Modular monolith |

## 4. Core business flow
Customer, BD, R&D, Design/EHP, BOM, Store/Purchase, Production, QC, Dispatch, Commissioning, Machine, Service, Finance. Diagram and live status: [project-overview.md](project-overview.md).

## 5. Business scope
Scope and live status are in [objectives-and-scope.md](objectives-and-scope.md). Live: CRM, R&D, Procurement, Store & Inventory, Quality (incoming inspection), Project Management, Service Module, Finance & Accounting, Organization. Upcoming: Production, Maintenance, Electrical, Hydraulic & Pneumatic, HR & Admin, Design.

## 6. Business requirements
| ID | Requirement | Priority | Where it lives |
|---|---|---|---|
| BR-01 | Track every service request on a machine from creation to closure, with status, owner, materials, documents, audit | Critical | [service-commissioning](../02-modules/service-commissioning/requirements.md) |
| BR-02 | Service material need becomes a purchase requisition without retyping (item and quantity; the server splits store stock from purchase need) | Critical | [service-commissioning](../02-modules/service-commissioning/requirements.md), [p2p](../02-modules/p2p/requirements.md) |
| BR-03 | Track a customer opportunity from inquiry or tender to quotation and customer PO | Critical | [crm](../02-modules/crm/requirements.md) |
| BR-04 | Run approved engineering calculations and produce reports (calculators are not changed) | High | [rnd](../02-modules/rnd/requirements.md) |
| BR-05 | Access follows responsibility: module, tab, action and data scope | Critical | [platform](../02-modules/platform/requirements.md) |
| BR-06 | Deleted records are recoverable where a Recycle Bin exists | High | Service Module and others |
| BR-07 | Staff sign in with their Microsoft work account | Critical | [platform](../02-modules/platform/requirements.md) |
| BR-08 | Engineering documents have revisions, review and approval | High | [design](../02-modules/design/requirements.md) (upcoming) |
| BR-09 | Electrical work on each RRV is tracked as a job with stages | High | [electrical](../02-modules/electrical/requirements.md) (upcoming) |
| BR-10 | Stock is tracked centrally: items, stores, bins, movements | High | [store](../02-modules/store/requirements.md) |
| BR-11 | Vendors are structured master data shared by Procurement and Finance | High | [vendor](../02-modules/vendor/requirements.md) |
| BR-12 | Employee records, leave and attendance are held in the portal; payroll stays elsewhere | Medium | [hr](../02-modules/hr/requirements.md) (upcoming) |
| BR-13 | Purchasing runs requisition, approval, buyer, RFQ, award, PO, receipt, with items matched by id | Critical | [p2p](../02-modules/p2p/requirements.md) |
| BR-14 | Finance keeps ledgers, invoices, payments, GST and period close in the portal | High | [finance](../02-modules/finance/requirements.md) |
| BR-15 | Incoming material is inspected before use when the item is flagged for quality check | High | [quality](../02-modules/quality/requirements.md) |
| BR-16 | A confirmed New Project sales order creates a project; machines are registered once | High | [projects](../02-modules/projects/requirements.md) |
| BR-17 | Generated business documents are Word documents first, PDF second | High | [reports-documents](../02-modules/reports-documents/requirements.md) |

## 7. Business processes
Main processes (each has a Mermaid flow in its module `workflows.md`):
1. Service request: raise, assign, schedule, work, materials, complete, review, close.
2. CRM: inquiry or tender, quotation (approval), customer PO, sales order, project handover for a New Project.
3. Procurement: requisition, approval, buyer per line, RFQ, award, PO (Upload PO on the requisition), receipt (GRN), close.
4. Store: item, stock, movement, issue, transfer, adjustment, count.
5. Finance: documents, approval, posting, payment, bank, GST, period close.

## 8. Stakeholder needs
See [stakeholders-and-roles.md](stakeholders-and-roles.md).

## 9. Business rules
| ID | Rule |
|---|---|
| BR-RULE-01 | Microsoft Entra ID authenticates; the portal authorizes |
| BR-RULE-02 | A person gets only the access their role ticks and data scope give; the tick alone decides authority |
| BR-RULE-03 | Cross-department access needs an explicit grant or scope |
| BR-RULE-04 | Structured business data is in one central database |
| BR-RULE-05 | SharePoint stays the document store; records link to it |
| BR-RULE-06 | Important actions, approvals and administration are audited |
| BR-RULE-07 | Where deletion is supported, it is recoverable |
| BR-RULE-08 | Modules go live one by one on the owner's priority |
| BR-RULE-09 | Partners are the top approval level; admin does not approve by being admin |
| BR-RULE-10 | Approval workflows are per document type and start switched off |

## 10. Data and migration
Major data areas: users, departments, branches, customers, vendors, items, projects and machines, service requests, requisitions and orders, stock, ledgers and vouchers, tasks, documents, approvals, audit records. Existing Excel data is moved by import with duplicate rules per module (for example machines are duplicates by serial). Migration steps: identify, collect, review, clean, map, validate, migrate, verify. The production database was found fresh twice (2026-10-05 and 2026-10-19); see [backup-restore](../07-deployment/backup-restore.md).

## 11. External systems
| System | Purpose |
|---|---|
| Microsoft Entra ID | Sign-in and user sync |
| SharePoint | Document storage |
| Microsoft Teams | App tab and notifications |
| Microsoft Graph | Access to the Microsoft services above |
| Email | Approval mails, reminders |

## 12. Constraints and assumptions
See [objectives-and-scope.md](objectives-and-scope.md) sections 5 and 6. About 200 users (version 1.0 said fewer than 150; corrected).

## 13. Risks
See [objectives-and-scope.md](objectives-and-scope.md) section 8.

## 14. Open business questions
| ID | Question | Status |
|---|---|---|
| Q-01 | HR depth | Decided in part: leave, attendance and employee records in the portal; payroll elsewhere; wages and contractor bills deferred |
| Q-02 | CRM to project handover | Decided: a New Project order creates a project; Service and Rental orders do not |
| Q-03 | One purchase path | Decided in practice: one requisition flow in Procurement; service material feeds it |
| Q-04 | Next department after the live ones | Open: owner to say |

## 15. Success criteria
Measurable criteria are in [objectives-and-scope.md](objectives-and-scope.md) section 1.

## 16. Traceability and change control
Need, BRD, PRD, SRS, module requirements, design, code, tests, acceptance. Update the BRD when a business requirement or a business process changes, not for technical changes. History is in Git.

## 17. Changes from version 1.0
- Removed the claim of fewer than 150 users; the figure is about 200.
- Removed the separate "service-linked purchase" path; Procurement is one flow.
- Replaced "basic employee directory" for HR with the current HR direction.
- Added Finance, Quality, Project Management and Production-side requirements (BR-13 to BR-17).
- Removed the stale mention of Sales as a module (retired 2026-10-30).
- Resolved questions Q-01 to Q-03.

## Open points
- verify: approval sign-off table of version 1.0 was blank in the source; sign-off for 1.1 is pending.
- verify: BR-09 and BR-12 are for upcoming modules and are not in daily use.
- Owner to answer Q-04.

## Related documents
[PRD.md](PRD.md), [objectives-and-scope.md](objectives-and-scope.md), [PROJECT_CHARTER.md](PROJECT_CHARTER.md), [SCOPE_DOCUMENT.md](SCOPE_DOCUMENT.md), [SRS.md](SRS.md).
