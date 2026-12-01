---
doc_id: ERP-OVR-007
title: Project charter
category: Overview
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Sponsor, project lead, management
last_verified: 2026-11-25
review_cycle: On change
---

# Project charter

Version 1.0 was prepared on 2026-08-29 (project approval date recorded as 2026-02-24). Version 1.1 (2026-11-25) re-checks the statements against the product and aligns with [objectives-and-scope.md](objectives-and-scope.md). Changes are in section 19.

## 1. Introduction
The Premnathrail Portal is a custom ERP for Premnath Rail Tools: one connected system for departments, teams, projects, workflows, documents and information. It is built around the company's own processes, not a third-party ERP product.

**Project Sponsor and final approver:** Madhav Arora Sir (as recorded in version 1.0; verify: still current).
**Project Lead, product and technical owner, application owner:** Vineet Sharma.

## 2. Business need
Departments kept separate Excel files, documents and emails, so there was no complete view of customers, machines, purchases and service. The portal centralizes data, standardizes workflows, reduces duplicate entry, controls cross-department access and gives management a connected view.

## 3. Vision
A single, secure, scalable platform that follows the core business flow: Customer, BD, R&D, Design/EHP, BOM, Store/Purchase, Production, QC, Dispatch, Commissioning, Machine, Service, Finance.

## 4. Objectives
Objectives and measurable success criteria are in [objectives-and-scope.md](objectives-and-scope.md) section 1 (OBJ-01 to OBJ-12).

## 5. Scope
In scope, out of scope and deferred: [objectives-and-scope.md](objectives-and-scope.md) sections 2 and 3, and [SCOPE_DOCUMENT.md](SCOPE_DOCUMENT.md).

## 6. Rollout approach
Modules are rolled out one by one by business priority and readiness, with no fixed dates. As of 2026-11-25 the live modules are CRM, R&D, Procurement, Store & Inventory, Quality (incoming inspection), Project Management, Service Module, Finance & Accounting and Organization. Production, Maintenance, Electrical, Hydraulic & Pneumatic, HR & Admin and Design are built and upcoming ([project-overview.md](project-overview.md)).

## 7. User and organization model
About 200 users (version 1.0 said fewer than 150). The model: organization, branches, departments with "Reports to", users, roles, permissions, data scope, workflows. The sponsor can set up teams at organization level. Administrators manage departments, users and access. Department heads receive specific authority through role ticks. Roles: [stakeholders-and-roles.md](stakeholders-and-roles.md).

## 8. Authentication and authorization
Microsoft Entra ID authenticates (single sign-on, Teams silent sign-in). The portal authorizes: roles, ticks, features, extra grants and data scope. Authentication and authorization are separate duties.

## 9. Cross-department access
Users do not see other departments' data by default. Access comes from ticks and data scope. See [permissions](../12-reference/permissions.md).

## 10. Document management
SharePoint remains the document store. The portal links records to documents, generates business documents as Word ("Save & Edit in Word", PDF second) and uses signed share links for external recipients.

## 11. Central data
One PostgreSQL database holds users, departments, customers, vendors, items, projects and machines, orders, stock, ledgers, tasks, workflows, approvals, documents and audit records. Tables: [database reference](../12-reference/README.md).

## 12. Existing data
The portal is new. Existing Excel and document data is cleaned and imported with duplicate rules per module.

## 13. Microsoft Teams
The portal runs as a Teams tab and sends notifications to Teams by role setting.

## 14. Platform strategy
Web application first. Since version 1.0 a Windows desktop app (Electron) and an Android app (Flutter, private distribution) were added; there is no iPhone app (owner decision 2026-10-30). Version 1.0 listed both as future.

## 15. Development approach
Iterative: requirement, design, build, test, feedback, deploy, improve. No fixed deadlines. A push to `main` deploys to production and needs the owner's explicit approval. Daily build work is done by the project lead with AI-assisted agents under a Manager session.

## 16. Governance and security ownership
| Role | Responsibility |
|---|---|
| Sponsor | Strategy, major scope, business priorities, production decisions, final approvals |
| Project Lead | Development, architecture, requirements, database, integration, security, authorization, audit controls |

## 17. Audit, assumptions, constraints, risks
Audit: [SRS](SRS.md) NFR-SYS-004. Assumptions, constraints, dependencies and risks: [objectives-and-scope.md](objectives-and-scope.md) sections 5 to 8.

## 18. Deliverables and sign-off
Requirements, process documents, architecture, database design, UI design, web app and modules, user and role management, permission system, workflow system, SharePoint and Teams integration, reporting, audit logging, test documents, deployment documents, user documents. The documentation set is described in [project-overview.md](project-overview.md) section 8.

| Name | Role | Approval |
|---|---|---|
| Sponsor | Project sponsor and final approver | pending |
| Vineet Sharma | Project Lead | pending |

## 19. Changes from version 1.0
- User count corrected to about 200.
- Desktop and mobile moved from out of scope to built.
- Objectives, scope, risks and success criteria now point to one source, [objectives-and-scope.md](objectives-and-scope.md).
- Department list replaced by the live and upcoming module list.

## Open points
- verify: sponsor name and sign-off (kept from version 1.0).
- verify: project start date 2026-02-24 against the document date 2026-08-29 (recorded in version 1.0; not re-checked).
- verify: Windows and Android app release state.

## Related documents
[objectives-and-scope.md](objectives-and-scope.md), [BRD.md](BRD.md), [PRD.md](PRD.md), [SCOPE_DOCUMENT.md](SCOPE_DOCUMENT.md), [stakeholders-and-roles.md](stakeholders-and-roles.md).
