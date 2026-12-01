---
doc_id: ERP-ARC-005
title: Architecture folder guide
category: Architecture
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, technical reviewers, IT administrators
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Architecture

Premnathrail Portal is a modular monolith: one FastAPI backend, one Next.js frontend, one PostgreSQL database, shipped as one container. Core flow: **Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance.**

## Documents
| Document | doc_id | Read it for |
|---|---|---|
| [architecture.md](architecture.md) | ERP-ARC-001 | Style, context and container views, request lifecycle, technology and versions, module rules, shared services |
| [hld.md](hld.md) | ERP-ARC-002 | Components, authentication flow, main data flows, integrations |
| [lld.md](lld.md) | ERP-ARC-003 | How shared mechanisms are built: middleware order, sessions, permissions, data scope, approvals, jobs, audit, idempotency, locking, references |
| [deployment-view.md](deployment-view.md) | ERP-ARC-004 | Production topology, processes, ports, what is internal, configuration names |
| [performance-and-scalability.md](performance-and-scalability.md) | ERP-PRF-001 | Process model, limits, hot spots, scaling options, load-test plan, budgets |

## Reading order
1. New developer: architecture, then LLD, then the module document of the area you will change.
2. IT administrator: deployment view, then [../07-deployment](../07-deployment/deployment.md).
3. Reviewer: architecture, HLD, performance and scalability.

## Where related facts live
| Topic | Document |
|---|---|
| Integrations (Microsoft Graph, SharePoint, Teams, e-mail, Android, Windows) | [../05-integration/README.md](../05-integration/README.md) |
| Security model and permission matrix | [../04-security](../04-security/security.md) |
| Tables and columns | [../03-database/schema.md](../03-database/schema.md), generated [../12-reference](../12-reference/README.md) |
| Decisions | [../11-decisions](../11-decisions/0001-modular-monolith.md) |
| Operations | [../09-operations/runbook.md](../09-operations/runbook.md) |

## Maintenance
Review every quarter and when a module is added, a middleware or shared service changes, or the deployment changes. Statements that cannot be proved from the repository are marked `verify:` and listed under "Open points" in each document.

## Open points
- verify: reverse proxy, database server and container limits are outside the repository; see the Open points of the deployment view.

## Related documents
- [Documentation standard](../DOCUMENT_CONTROL.md)
- [Integration catalogue](../05-integration/integration-catalogue.md)
