---
doc_id: ERP-ARC-002
title: High-level design
category: Architecture
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Developers, technical reviewers
last_verified: 2026-11-25
review_cycle: Quarterly
---

# High-level design

## 1. Purpose
This document shows the major components of Premnathrail Portal, how they talk to each other, and the main data flows. [Architecture](architecture.md) gives the style and context; the [LLD](lld.md) goes down to code level. Component facts were checked in `backend/app/main.py`, `backend/app/core`, `backend/app/middleware`, `frontend/next.config.ts`, the `Dockerfile` and `docker-entrypoint.sh`.

## 2. Component view
```mermaid
flowchart TB
  subgraph Clients
    BR[Browser]
    TE[Teams tab]
    AN[Android app]
    WI[Windows app]
  end
  subgraph FE[Frontend: Next.js 16]
    PG[Pages: src/app/dashboard/area]
    LIB[API client, idempotency, lock version,<br/>record refs, tours, drafts]
  end
  subgraph BE[Backend: FastAPI]
    MW[Middleware chain]
    AUTH[Sign-in, sessions, app lock]
    MOD[Business modules: 19 packages]
    CORE[Core services: permissions, data scope,<br/>approvals, notifications, audit,<br/>managed documents, reporting]
    SCH[Scheduler: 22 jobs]
    UT[Integrations: SharePoint, mail, Teams push, GST lookup]
  end
  DB[(PostgreSQL)]
  MS[Microsoft Entra ID and Microsoft 365]
  BR --> PG
  TE --> PG
  WI --> PG
  PG --> LIB
  LIB -->|/api/v1 via Next rewrite| MW
  AN -->|/api/v1| MW
  MW --> AUTH
  MW --> MOD
  MOD --> CORE
  MOD --> DB
  CORE --> DB
  SCH --> MOD
  SCH --> CORE
  MOD --> UT
  CORE --> UT
  AUTH --> MS
  UT --> MS
```
*Figure 1. Components.*

| Component | Responsibility | Code |
|---|---|---|
| Frontend pages | Screens per module, forms as pop-up sheets, role-aware menus | `frontend/src/app/dashboard/*`, `frontend/src/components` |
| Frontend libraries | One axios client (10 s default timeout) that adds `X-Record-Refs`, `X-Lock-Version`, `Idempotency-Key`; Teams sign-in; form drafts; guided tours | `frontend/src/lib` (`api.ts`, `idempotency.ts`, `lockVersion.ts`, `recordRef.ts`, `teamsAuth.ts`, `formDraft.ts`, `tour/configs`) |
| Middleware chain | Protection and request services before any route runs | `backend/app/middleware`, `core/optimistic_lock.py`, `core/audit_context.py` |
| Sign-in | Microsoft code flow, Teams and mobile token sign-in, refresh, logout, app lock | `modules/main/routes/auth.py`, `app_lock.py` |
| Business modules | Routes, schemas, models, services per area | `backend/app/modules/*` |
| Core services | Shared rules used by all modules | `backend/app/core` |
| Scheduler | In-process jobs with run history | `main.py`, `core/jobs.py`, `tasks/` |
| Integration helpers | Graph token, SharePoint, mail, Teams activity push, GSTIN lookup | `auth/microsoft.py`, `utils/sharepoint.py`, `utils/email.py`, `utils/notifications.py`, `utils/gstin.py` |
| Database | System of record, schema by Alembic migrations | `backend/alembic`, `backend/app/db` |

## 3. Business modules and the core flow
```mermaid
flowchart LR
  C[Customer] --> BD[BD: crm] --> RD[R&D: rnd] --> DS[Design/EHP: design, electrical, hydraulic] --> BM[BOM: design, production]
  BM --> SP[Store/Purchase: store, p2p] --> PR[Production: production] --> QC[QC: quality]
  QC --> DI[Dispatch] --> CO[Commissioning] --> MA[Machine: erp, projects] --> SE[Service: erp] --> FI[Finance: accounts]
```
*Figure 2. Core flow mapped to backend packages.* Dispatch and Commissioning are handled inside `erp`, `projects` and `accounts` billing; there is no separate package. The supporting packages are `main` and `organization` (platform), `hr`, `maintenance`, `products`, `typing_assist`.

| Core step | Package(s) | Module document |
|---|---|---|
| Customer, BD | `crm` | `../02-modules/crm/` |
| R&D | `rnd` | `../02-modules/rnd/` |
| Design/EHP | `design`, `electrical`, `hydraulic` | `../02-modules/design/` and siblings |
| BOM | `design` (design BOM), `production` (production BOM) | `../02-modules/design/`, `../02-modules/production/` |
| Store/Purchase | `store`, `p2p`, vendor master in `accounts` | `../02-modules/store/`, `../02-modules/p2p/` |
| Production | `production` | `../02-modules/production/` |
| QC | `quality` (incoming inspection live) | `../02-modules/quality/` |
| Machine, Service, Commissioning | `erp`, `projects` | `../02-modules/service-commissioning/`, `../02-modules/projects/` |
| Finance | `accounts` | `../02-modules/finance/` |

## 4. Authentication and authorization
```mermaid
sequenceDiagram
  participant U as User
  participant P as Portal
  participant E as Microsoft Entra ID
  U->>P: open portal
  P->>E: redirect to Microsoft sign-in
  E-->>P: authorization code
  P->>E: exchange code (server side)
  P-->>U: session cookie (15 min) and refresh cookie (30 days sliding)
  U->>P: API call with session
  P->>P: app lock, role permission, data scope
  P-->>U: result or a plain 401/403/423 message
```
*Figure 3. Sign-in and request authorization.*

1. Identity comes from Microsoft Entra ID. The portal keeps no user passwords. Separately, each user has a short **app password** (app lock) enforced on the server.
2. Browser, Teams and mobile all end in the same session model. Teams and the Android app send a Microsoft token to `POST /api/v1/auth/teams-token`; the backend checks signature, audience, issuer and tenant, then issues the portal session.
3. Authorization is the role matrix (module, tab, feature, action) plus the data scope. Admin is the one person set by `PORTAL_ADMIN_EMAIL`; admin status alone never approves (owner decision 2026-11-04).
4. Approvals go through the central approval engine; Partners are the top approvers (owner decision).

## 5. Main data flows
### 5.1 Save a record (all modules)
```mermaid
flowchart LR
  A[Form Save] --> B[Idempotency-Key and X-Lock-Version added by API client]
  B --> C[Middleware: limits, CSRF, idempotency claim, lock target]
  C --> D[Route: permission and data scope]
  D --> E[Validate and write]
  E --> F[Audit row, approval submit, notifications queued]
  F --> G[Commit]
  G --> H[Reply stored for replay, 24 h]
```
*Figure 4. Save flow.* A failed save (4xx or 5xx) frees the key, so fixing the data and saving again works.

### 5.2 Documents and files
1. Files up to 20 MB go browser to backend, are validated (extension and type allow-list, size, magic bytes), then sent to SharePoint through Graph.
2. Files over 20 MB go browser to SharePoint directly in 10 MB chunks after the backend opens an upload session, then the backend verifies the stored file.
3. Downloads and previews are proxied by the backend after a permission check. The database stores references only.
4. System-generated documents are managed Word documents: generate, open in Word Online, save, version, compare. PDF is a secondary download. See [sharepoint.md](../05-integration/sharepoint.md).

### 5.3 Notifications
Business event, database notification (bell), then optional Teams activity push and email on background threads after the transaction commits. A Teams or email failure never cancels the bell notification or the save. Create, update and delete events are not notified by themselves; only approvals, assignments, results and reminders are (see `utils/notifications.py`). Channels per event come from the role editor (Notifications) and personal overrides.

### 5.4 Approvals
Record submitted, approval request created from the configured workflow stages, approver notified (bell, email with Approve and Reject links, Teams), decision recorded, the module callback updates the record, all in one transaction. Escalation runs hourly at minute 5.

### 5.5 Service request to purchase (still present)
A service request material list can raise a purchase request in `p2p` (`modules/p2p/routes/pr_transfer.py` and `utils/email.py` purchase-requisition mail). The purchase flow itself is the P2P flow (request, approval, RFQ, vendor award, PO, goods receipt). See [ADR 0003](../11-decisions/0003-independent-p2p-module.md).

## 6. Integrations
| System | Used for | Detail |
|---|---|---|
| Microsoft Entra ID | Sign-in, token validation, nightly user sync | [microsoft-graph.md](../05-integration/microsoft-graph.md) |
| SharePoint (Graph) | All stored files and managed Word documents | [sharepoint.md](../05-integration/sharepoint.md) |
| Exchange mail (Graph sendMail) | Notifications, approval mails, customer mails | [email.md](../05-integration/email.md) |
| Teams | Tab with silent sign-in, activity-feed alerts | [teams.md](../05-integration/teams.md) |
| Android app, Windows app | Native clients | [mobile-app.md](../05-integration/mobile-app.md), [desktop-app.md](../05-integration/desktop-app.md) |
| GST lookup | GSTIN autofill | [integration-catalogue.md](../05-integration/integration-catalogue.md) |

## 7. Error and failure handling
- Errors return a plain reason and a fix, never a generic message (owner rule). Examples from the code: lock conflicts, idempotency states, rate-limit and pause messages, Graph network failures (503 with the reason).
- Errors are logged; a system error log table exists (`SystemErrorLog`, pruned after 90 days by a job). verify: which error paths write to it.
- External calls (Graph, GST lookup) have time-outs. A mail failure is logged and recorded in the record's audit trail; a Teams push failure is only logged. Neither rolls back the business change.
- A failed scheduled job is recorded; two failures in a row raise a bell notification to admins.

## 8. Non-functional summary
| Area | Position |
|---|---|
| Security | Server-side authorization on every route, deny by default; see [security](../04-security/security.md) |
| Performance | One backend process; see [performance-and-scalability.md](performance-and-scalability.md) |
| Availability | One container and one database; the scheduler catches up jobs missed in the last hour after a restart |
| Scalability | Vertical first; horizontal needs the changes listed as proposed in the performance document |
| Maintainability | Module packages, linear migration chain, generated reference |

## Open points
- verify: whether Dispatch and Commissioning need their own module rows in the module documents.
- verify: the exact count of modules shown to users (Role editor) against the 19 backend packages (one, `sales`, is retired; `main` and `organization` are platform).
- verify: that the platform restarts the container automatically after a crash. The entrypoint stops the container when the backend exits, but the restart policy is outside the repository.
- The earlier HLD listed a separate Purchase component and a basic HR directory; both were removed as they do not match the code.

## Related documents
- [Architecture](architecture.md), [LLD](lld.md), [Deployment view](deployment-view.md), [Performance and scalability](performance-and-scalability.md)
- [Integration catalogue](../05-integration/integration-catalogue.md)
- [Generated API reference](../12-reference/README.md)
