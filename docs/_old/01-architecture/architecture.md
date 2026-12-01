---
doc_id: ERP-ARC-001
title: System architecture
category: Architecture
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Developers, technical reviewers, IT administrators
last_verified: 2026-11-26
review_cycle: Quarterly
---

# System architecture

## 1. Purpose and scope
This document describes how Premnathrail Portal is built today: the style, the parts, how a request travels, how modules relate, which shared services every module uses, and the technology versions. It describes the code as it is on `last_verified`, not a plan.

Related views: [HLD](hld.md) (components and data flow), [LLD](lld.md) (code level), [Deployment view](deployment-view.md) (runtime), [Performance and scalability](performance-and-scalability.md). Numbers that change often (routes, tables, permissions, jobs, settings) live in the generated [reference](../12-reference/README.md) and are linked, not copied.

## 2. Architecture style
Premnathrail Portal is a **modular monolith**: one FastAPI application and one Next.js application, shipped in **one container image**, backed by **one PostgreSQL database**. Business areas are separate packages inside the backend (`backend/app/modules/<area>`) and separate route folders in the frontend (`frontend/src/app/dashboard/<area>`). This is the decision recorded in [ADR 0001](../11-decisions/0001-modular-monolith.md).

Core business flow every module is judged against: **Customer > BD > R&D > Design/EHP > BOM > Store/Purchase > Production > QC > Dispatch > Commissioning > Machine > Service > Finance.**

## 3. Context view
Who and what the portal talks to.

```mermaid
flowchart LR
  U[Employees and external parties<br/>web browser] -->|HTTPS| P[Premnathrail Portal]
  T[Microsoft Teams tab] -->|HTTPS iframe| P
  M[Android app] -->|HTTPS API| P
  W[Windows app<br/>Electron shell] -->|HTTPS| P
  X[Approvers and vendors<br/>signed links, no login] -->|HTTPS| P
  P -->|OAuth, token checks| E[Microsoft Entra ID]
  P -->|Graph: files, mail, Teams alerts, user sync| G[Microsoft 365<br/>SharePoint, Exchange, Teams]
  P -->|SQL| D[(PostgreSQL)]
  P -->|GSTIN lookup| S[GST lookup service]
```
*Figure 1. System context.*

| Actor or system | Direction | Purpose | Detail |
|---|---|---|---|
| Browser users | in | Main way to use the portal | Next.js pages calling `/api/v1` |
| Teams tab | in | Same portal inside Microsoft Teams | [teams.md](../05-integration/teams.md) |
| Android app | in | Native phone client, same API | [mobile-app.md](../05-integration/mobile-app.md) |
| Windows app | in | Electron shell around the live portal | [desktop-app.md](../05-integration/desktop-app.md) |
| Signed-link visitors | in | Approve or reject from an email; open a shared document | no portal session; the signed token is the gate |
| Microsoft Entra ID | out | Sign-in and token validation | [microsoft-graph.md](../05-integration/microsoft-graph.md) |
| Microsoft 365 | out | SharePoint files, mail, Teams activity alerts, nightly user sync | [sharepoint.md](../05-integration/sharepoint.md), [email.md](../05-integration/email.md) |
| PostgreSQL | out | All business data | [database design](../03-database/schema.md) |
| GST lookup service | out | Fills Vendor and Organization forms from a GSTIN | [integration catalogue](../05-integration/integration-catalogue.md) |

## 4. Container view
What runs inside the single production container and what is outside it.

```mermaid
flowchart TB
  subgraph Outside
    RP[Reverse proxy<br/>TLS, public name]
    DB[(PostgreSQL)]
    MS[Microsoft 365]
  end
  subgraph Container[Application container, non-root user]
    EP[docker-entrypoint.sh]
    FE[Next.js server<br/>port 3000, public]
    BE[FastAPI via uvicorn<br/>127.0.0.1:8000, internal only]
    SCH[APScheduler<br/>inside the backend process]
  end
  RP --> FE
  FE -->|rewrite /api/* | BE
  BE --> DB
  BE --> MS
  SCH --- BE
  EP -.starts.-> BE
  EP -.starts.-> FE
```
*Figure 2. Containers and processes.*

| Part | Technology | Port and exposure | Role |
|---|---|---|---|
| Reverse proxy | Traefik on the Dokploy platform (verify: not in the repository) | public, TLS | Terminates HTTPS and forwards to port 3000 |
| Frontend server | Next.js 16 standalone (`node server.js`) | 3000, the only exposed port | Serves pages and proxies `/api/*` to the backend |
| Backend | FastAPI on uvicorn, one process | 127.0.0.1:8000, not reachable from outside | All business logic and data access |
| Scheduler | APScheduler `BackgroundScheduler`, timezone Asia/Kolkata | inside the backend process | Reminders, escalations, syncs |
| Database | PostgreSQL | outside the container | System of record |

See [Deployment view](deployment-view.md) for start-up order and what is internal.

## 5. Request lifecycle
```mermaid
sequenceDiagram
  participant B as Browser
  participant R as Reverse proxy
  participant N as Next.js (3000)
  participant A as FastAPI (8000)
  participant D as PostgreSQL
  B->>R: HTTPS request /api/v1/...
  R->>N: forward
  N->>A: rewrite to 127.0.0.1:8000/api/...
  A->>A: middleware chain
  A->>A: authenticate, permission, data scope
  A->>D: query / transaction
  D-->>A: rows
  A-->>N: JSON (gzip) + security headers
  N-->>B: response
```
*Figure 3. Request lifecycle for an API call.*

Steps, in order:
1. The browser calls a same-origin `/api/v1/...` URL (`NEXT_PUBLIC_API_URL` is baked in as `/api/v1` at build time). There is no CORS in production traffic because the browser only ever talks to one origin.
2. The reverse proxy terminates TLS and forwards to the frontend server.
3. Next.js rewrites `/api/:path*` to the backend on the loopback address. The rewrite accepts request bodies up to 200 MB and waits up to 10 minutes (`frontend/next.config.ts`).
4. The backend middleware chain runs (outermost first): gzip, OWASP protections (rate limits, bans, body limits, injection and SSRF checks, security headers), audit context, request logging, trusted-host check, CORS, CSRF origin check, idempotency, optimistic lock, signed record references.
5. The route dependency authenticates the user (`get_current_user`, session cookie or Bearer token), checks the app lock, then the permission (`require_tab_access` / `require_tab_action` and feature checks) and the data scope.
6. The route reads or writes through a SQLAlchemy session; the request commits once.
7. The reply goes back with security headers; JSON over 2 KB is gzip-compressed.

## 6. Technology
Versions are read from `backend/requirements.txt`, `frontend/package.json`, `Dockerfile` and `mobile/pubspec.yaml`.

| Layer | Technology | Version |
|---|---|---|
| Backend runtime | Python | 3.12 in production image (local development uses a newer Python; see ADR/memory note on version gap) |
| Web framework | FastAPI (with Starlette 1.10.0) | 0.165.0 |
| ASGI server | uvicorn (standard) | 0.30.6 |
| Validation | pydantic / pydantic-settings | 2.12.5 / 2.7.1 |
| ORM and migrations | SQLAlchemy / Alembic | 2.0.41 / 1.18.1 |
| Database driver | psycopg (v3, binary) | >= 3.2.10 |
| Sign-in and tokens | msal / python-jose (cryptography 50.0.2) | 1.39.0 / 3.4.0 |
| HTTP client | httpx | 0.28.1 |
| Scheduler | APScheduler | >= 3.10, < 4 |
| Documents | python-docx, docxcompose, reportlab, pypdf, jinja2 | 1.1.2, 2.2.0, 4.4.7, 6.21.4, 3.1.6 |
| Spreadsheets and codes | openpyxl, segno | 3.1.5, 1.6.6 |
| Numerics | numpy | >= 2.2.6 |
| Frontend framework | Next.js (App Router) | 16.4.6 |
| UI library | React / React DOM | 19.2.4 |
| Language | TypeScript | ^5 |
| Data fetching and state | TanStack Query, zustand, axios | ^5.101.4, ^5.0.14, ^1.21.1 |
| Charts and icons | chart.js + react-chartjs-2, Phosphor icons | ^4.5.1 + ^5.3.1, ^2.1.7 |
| Teams SDK | @microsoft/teams-js | ^2.54.0 |
| Frontend runtime | Node.js | 22 (image `node:22-alpine` for build, NodeSource 22 in runtime) |
| Database | PostgreSQL | verify: server version is not recorded in the repository |
| Android app | Flutter, Dart SDK | ^3.13.7 (app version 1.0.0+1 in `pubspec.yaml`) |
| Windows app | Electron / electron-builder | ^38.0.0 / ^26.0.0 (app version 1.0.2) |
| Image extras | TeX Live packages | installed in the runtime image (verify: used by R&D report PDFs) |

There is no Redis in `requirements.txt`. The OWASP rate store uses Redis only when `REDIS_URL` is set and the `redis` package is installed; otherwise it is in memory (see [performance-and-scalability.md](performance-and-scalability.md)).

## 7. Module structure and rules between modules
Backend packages under `backend/app/modules/`:

| Package | Area (core flow position) |
|---|---|
| `crm` | Customer, BD: organizations, contacts, inquiries, tenders, quotations, activities |
| `sales` | Retired; only `retired_routes` stays registered. Sales orders are handled in Projects and Finance billing |
| `products` | Finished-product master, applications, price conditions |
| `rnd` | R&D: requirements, tasks, technical offers, calculator tools |
| `design`, `electrical`, `hydraulic` | Design/EHP and BOMs |
| `p2p`, `store` | Store/Purchase: purchase requests, RFQ, PO, goods receipt, stock |
| `production` | Production: BOMs, work orders, MRP, shop floor |
| `quality` | QC: incoming inspection live; other tabs not live |
| `erp` | Machines, service requests, visits, contracts, commissioning |
| `projects` | Project management and sold units |
| `maintenance` | Plant maintenance |
| `accounts` | Finance: vendors, invoices, payments, GL, reports |
| `hr` | HR: employees, leave, attendance, expenses, safety |
| `main` | Sign-in, users, roles, notifications, audit, managed documents |
| `organization` | Company, plants, departments, workflows (approvals), security, mobile and desktop app files |
| `typing_assist` | Word suggestions and similar-record lookups |

Shared code lives in `backend/app/core` (permissions, data scope, audit, approval hooks, notification events, reporting, jobs, record references), `backend/app/middleware`, `backend/app/auth`, `backend/app/utils` (SharePoint, email, notifications) and `backend/app/tasks` (scheduled jobs).

Rules between modules:
1. A module owns its tables. Another module reads them only through an explicit link such as a foreign key or a shared helper; it does not rewrite them.
2. Shared platform services (permissions, data scope, approvals, notifications, audit, managed documents) are reused, never re-implemented per module.
3. Purchase and Store lines carry `store_item_id`; items are never matched by name (owner decision 2026-10-11).
4. Only modules that are live are linked from other flows (owner decision 2026-11-05/06, see the live-modules note in the memory index).
5. Shared registries (`main.py`, `alembic/env.py`, permission registry, notification events) are edited by one person at a time because every module registers into them.
6. Calculator pages under R&D are not changed by documentation or refactoring work (owner rule).

Layering inside a module varies. `main`, `store`, `hr`, `accounts`, `organization`, `quality`, `rnd`, `crm` have a `services` folder; only `main` has `repositories`. Other modules are route plus model plus schema. This is accepted; see [LLD](lld.md).

## 8. Cross-cutting services
| Service | What it does | Where (code) |
|---|---|---|
| Sign-in and sessions | Microsoft sign-in (authorization code), Teams and mobile token sign-in; 15-minute access cookie, 30-day sliding refresh token stored hashed | `modules/main/routes/auth.py`, `auth/microsoft.py`, `core/config.py` |
| App lock | Per-user app password on top of sign-in; locked sessions get HTTP 423 | `modules/main/services/app_lock.py` |
| Permissions | Role matrix by module, tab, feature and action; deny by default; the tick alone decides (owner decision 2026-11-14) | `core/permissions.py`, `core/permission_registry.py` |
| Data scope | Which records: own, assigned, department, plant, multi-plant, organization; default `assigned` | `core/data_scope.py` |
| Approval engine | One engine for every approval type; workflows configured in Organization; delegation, escalation, e-mail approve links; every approval starts switched off (owner decision 2026-11-07) | `modules/organization/services/approval_engine.py` |
| Notifications | Bell (database), email and Teams per role and per event; module rules; direct notifications | `utils/notifications.py`, `core/notification_events.py`, `core/notify_rules.py`, `core/events/` |
| Scheduled jobs | 22 jobs in process, run history, advisory lock, catch-up after restart | `main.py`, `core/jobs.py`, `tasks/` |
| Audit | Automatic ORM audit for registered models plus older per-route audit rows; request IP and agent captured | `core/audit.py`, `core/audit_registry.py`, `core/audit_context.py` |
| Managed documents | Generated Word document, edited in Word Online on SharePoint, with versions and compare; PDF secondary | `modules/main/services/managed_documents.py`, `utils/sharepoint.py` |
| Idempotency | `Idempotency-Key` on saves; a retried save replays the first reply for 24 hours | `middleware/idempotency.py` |
| Optimistic locking | `X-Lock-Version` stops a stale form overwriting a newer save (six document types) | `core/optimistic_lock.py` |
| Signed record references | Page URLs carry a signed 19-character reference, never a raw id | `core/record_ref.py`, `middleware/record_refs.py` |
| Reporting | Report registry, dashboards, Excel export | `core/reporting/` |
| Security middleware | Rate limits, IP bans, record-guessing pause, body and content-type checks, CSRF origin check, response headers | `middleware/owasp.py`, `middleware/csrf.py`, `middleware/file_safety.py` |

Details: [security](../04-security/security.md), [permission matrix](../04-security/permission-matrix.md), [approval types](../12-reference/approval-types.md), [notification events](../12-reference/notification-events.md), [scheduled jobs](../12-reference/scheduled-jobs.md).

## 9. Data flow summary
| Flow | Path |
|---|---|
| Read a list | Browser, `/api/v1/<area>`, permission and data scope applied to the query, JSON back |
| Save a record | Browser sends `Idempotency-Key` (and `X-Lock-Version` for locked documents), route validates, writes, audit row written, notifications queued, commit |
| Upload a file up to 20 MB | Browser, backend validation (type, size, magic bytes), Graph, SharePoint; the database keeps the reference |
| Upload a file over 20 MB | Browser asks the backend for an upload session, sends the file straight to SharePoint in chunks, backend verifies it (`frontend/src/lib/largeUpload.ts`, `utils/sharepoint.py`) |
| Download or preview | Browser, backend authorizes, backend fetches from Graph and streams; raw SharePoint addresses are not sent to the browser |
| Notification | Event, bell row in database, optional Teams push and email on background threads after commit |
| Scheduled job | APScheduler, tracked run with advisory lock, reminders to bell, email and Teams |

## 10. Quality attributes in one table
| Attribute | How it is met today | Where to read more |
|---|---|---|
| Security | Deny-by-default permissions, data scope, OWASP middleware, CSRF origin check, signed references, backend-only Graph credentials | [security](../04-security/security.md) |
| Auditability | ORM audit trail, approval history, job and sign-in logs | [audit and compliance](../14-audit-compliance/README.md) |
| Performance | Single process, gzip, a few unpaginated lists | [performance-and-scalability.md](performance-and-scalability.md) |
| Availability | One container, one database; restart rebuilds scheduler state and catches up missed jobs | [deployment view](deployment-view.md) |
| Maintainability | Module packages, generated reference, migrations in a linear Alembic chain | [project structure](../06-setup-and-development/project-structure.md) |

## Open points
- verify: the reverse proxy product (Traefik on Dokploy) and its forwarding settings; the repository holds no proxy configuration.
- verify: the PostgreSQL server version and its parameters.
- verify: whether production sets `TRUSTED_PROXIES`. The backend sees the loopback address as the TCP peer because Next.js forwards the call, so per-IP limits and bans depend on this setting.
- verify: the purpose of TeX Live in the runtime image.
- The older text in this file described a separate Purchase module, a Nginx proxy and a basic HR directory. None of these match the code; they were removed.
- `14-audit-compliance/README.md` is linked but may not exist yet; verify when that folder is written.

## Related documents
- [High-level design](hld.md), [Low-level design](lld.md), [Deployment view](deployment-view.md), [Performance and scalability](performance-and-scalability.md)
- [Integration catalogue](../05-integration/integration-catalogue.md)
- [ADR 0001 Modular monolith](../11-decisions/0001-modular-monolith.md), [ADR 0002 Microsoft SSO](../11-decisions/0002-microsoft-sso.md), [ADR 0003 Independent P2P](../11-decisions/0003-independent-p2p-module.md), [ADR 0004 Signed document share links](../11-decisions/0004-signed-document-share-links.md)
- [Generated reference](../12-reference/README.md)
