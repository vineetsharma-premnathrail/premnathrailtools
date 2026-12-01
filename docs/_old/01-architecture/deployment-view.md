---
doc_id: ERP-ARC-004
title: Deployment view
category: Architecture
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: IT administrators, developers, technical reviewers
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Deployment view

## 1. Purpose
This document shows what runs where in production: the topology, the processes inside the application container, ports, what is reachable from outside and what is internal. It is the architecture view. Step-by-step procedures are in [../07-deployment/deployment.md](../07-deployment/deployment.md) and [docker.md](../07-deployment/docker.md); backup and restore are in [backup-restore.md](../07-deployment/backup-restore.md). No addresses, hostnames or secret values appear here. The public name of the application is set by `FRONTEND_URL`.

## 2. Runtime topology
```mermaid
flowchart LR
  subgraph Internet
    CL[Browsers, Teams, Android app, Windows app]
    MSF[Microsoft 365 and Entra ID]
    GST[GST lookup service]
  end
  subgraph Host[Deployment platform host]
    PX[Reverse proxy<br/>TLS termination]
    subgraph CT[Application container]
      FE[Next.js server :3000]
      BE[uvicorn + FastAPI 127.0.0.1:8000]
    end
    DBS[(PostgreSQL)]
  end
  CL -->|HTTPS 443| PX
  PX -->|HTTP 3000| FE
  FE -->|loopback| BE
  BE -->|SQL| DBS
  BE -->|HTTPS| MSF
  BE -->|HTTPS| GST
  CL -.->|large file upload, HTTPS| MSF
```
*Figure 1. Production topology.* The dashed line is the direct browser-to-SharePoint upload used for files over 20 MB after the backend opens an upload session.

| Element | Where | Reachable from outside | Notes |
|---|---|---|---|
| Reverse proxy | Deployment platform (Dokploy autodeploys the `main` branch; the proxy is Traefik, verify: configuration is not in the repository) | Yes, public HTTPS | Terminates TLS; forwards to container port 3000 |
| Next.js server | Application container, port 3000 | Only through the proxy | `node /app/frontend/server.js`, standalone build |
| FastAPI backend | Same container, `127.0.0.1:8000` | No | Binds to loopback only; reached by the Next.js rewrite of `/api/*` |
| PostgreSQL | Separate service on the platform | No (platform network) | Connection string only in the server environment (`DATABASE_URL`) |
| Microsoft 365, Entra ID | Microsoft cloud | n/a (outbound) | Graph for files, mail, Teams alerts, user sync |
| GST lookup | Third-party service | n/a (outbound) | Optional, key in `GSTINAPI_KEY` |

## 3. Processes in the container
| Process | Started by | Count | Purpose |
|---|---|---|---|
| `docker-entrypoint.sh` | image entrypoint | 1 | Runs checks, starts both servers, watches the backend |
| `python -m app.cli.check_db` | entrypoint, before anything else | runs once, exits | Refuses to start on an empty or wrong database |
| `alembic upgrade head` | entrypoint | runs once, exits | Applies migrations |
| `python -m app.cli.set_admin` | entrypoint | runs once, exits | Applies `PORTAL_ADMIN_EMAIL` as the one admin; failure only logs and never stops the start |
| `uvicorn app.main:app --host 127.0.0.1 --port 8000` | entrypoint, in background | 1 process, no `--workers` option | Backend; the scheduler runs as a thread inside it |
| `node /app/frontend/server.js` | entrypoint `exec "$@"` (image `CMD`) | 1 | Frontend, port 3000 on all interfaces of the container |

Start-up order: database check, migrations, admin setting, backend in background, frontend in foreground. If the backend exits, the entrypoint stops the container so a frontend with no API never keeps serving. The container runs as a non-root user (uid 10001). Python 3.12 and Node 22 are in the same runtime image, with TeX Live packages installed (verify: purpose).

## 4. Network and ports
| Port | Protocol | Bound to | Exposed | Used for |
|---|---|---|---|---|
| 3000 | HTTP | all container interfaces (`HOSTNAME=0.0.0.0`) | Yes (`EXPOSE 3000`), only via the proxy | Pages and `/api/*` proxy |
| 8000 | HTTP | `127.0.0.1` | No | FastAPI backend, `/health`, `/static`, `/api/v1/*` |
| PostgreSQL port | TCP | platform network | No | Backend only |

What is internal: port 8000, the scheduler, the database, the Graph credentials, `SECRET_KEY`, the SharePoint site identifier. The browser never receives Graph tokens or raw SharePoint addresses. API documentation pages (`/docs`, `/redoc`, `/openapi.json`) are off when `ENVIRONMENT=production`.

Because `/health` lives on the backend, it is not reachable through port 3000 (the proxy only sees Next.js, which rewrites `/api/*` only). verify: which health check the platform uses.

## 5. Configuration by name
Values are never stored in the repository. Names only; descriptions are in the generated [configuration reference](../12-reference/configuration.md) and in [environment-variables.md](../06-setup-and-development/environment-variables.md).

| Group | Variables |
|---|---|
| Mode and URLs | `ENVIRONMENT`, `FRONTEND_URL`, `APP_BASE_URL`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, `TRUSTED_PROXIES`, `TRUSTED_LOCAL_DEV` (never in production) |
| Database | `DATABASE_URL` (plain `postgresql://` is rewritten to the psycopg v3 driver) |
| Sign-in | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_REDIRECT_URI`, `AZURE_API_AUDIENCES`, `DOMAIN_EMAIL`, `PORTAL_ADMIN_EMAIL` |
| Sessions | `SECRET_KEY` (32 or more characters; the application refuses to start with a weak key when production or a public URL is detected), `SECURE_COOKIES`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `DEFAULT_DATA_SCOPE` |
| Files | `SHAREPOINT_SITE_ID`, `SHAREPOINT_FOLDER` |
| Mail | `SENDER_EMAIL`, `TEAM_EMAIL`, `PURCHASE_EMAIL`, `RND_EMAIL` |
| Other | `GSTINAPI_KEY`, `GSTINAPI_BASE_URL`, `REDIS_URL` (optional, shared rate limit store) |
| Build time | `NEXT_PUBLIC_API_URL` (default `/api/v1`, baked into the frontend bundle) |

## 6. Release path
1. A push to `main` is a production deploy (owner rule); the platform builds the `Dockerfile` (multi-stage: backend dependencies, frontend dependencies, frontend build, runtime image).
2. The new container starts; the entrypoint checks the database, applies migrations and starts both servers.
3. Missed scheduled jobs (due in the last hour) run once a minute after start.
4. Users with open sessions continue: session state is in the database, not in the container.

Rollback and incident steps: [incident-runbook.md](../09-operations/incident-runbook.md), [disaster-recovery.md](../09-operations/disaster-recovery.md).

## 7. State and persistence
| Data | Where it lives | Survives a redeploy |
|---|---|---|
| Business data, sessions, audit, job history, idempotency keys | PostgreSQL | Yes |
| Uploaded and generated files, Android and Windows installers | SharePoint (through Graph) | Yes |
| Rate-limit counters and bans | Memory of the backend process (or Redis if `REDIS_URL` works) | No, reset on restart |
| Scheduler schedule | Memory; rebuilt at start | Rebuilt; catch-up covers the last hour |
| JWKS and share-state caches | Memory | No |
| Container file system | Image only, no volume mounts in the repository | Not relied upon |

## 8. Single points of failure
| Component | Effect when down | Mitigation today |
|---|---|---|
| Application container | Portal unavailable | Platform restart (verify policy) |
| PostgreSQL | Backend answers 503 with a plain message | Backups: [backup-restore.md](../07-deployment/backup-restore.md) |
| Microsoft Graph | No new sign-in, files, mail or Teams alerts; existing sessions continue because refresh uses the database (verify: `/auth/refresh` makes no Microsoft call) | Errors state the reason; mail and Teams are best effort |
| Reverse proxy | Portal unreachable | Platform-level (verify) |

## Open points
- verify: reverse proxy product, TLS settings, request time-out and body limits on the proxy, and the `TRUSTED_PROXIES` value in production.
- verify: platform health check target, restart policy, container memory and CPU limits.
- verify: whether production runs a single container instance only. The code is written for one instance (see [performance-and-scalability.md](performance-and-scalability.md)).
- verify: whether PostgreSQL runs on the same host as the container.
- The previous architecture text named Nginx; the recorded platform is Traefik on Dokploy (not visible in the repository).

## Related documents
- [Architecture](architecture.md), [HLD](hld.md), [Performance and scalability](performance-and-scalability.md)
- [Deployment](../07-deployment/deployment.md), [Docker](../07-deployment/docker.md), [Server configuration](../07-deployment/server-configuration.md), [CI/CD](../07-deployment/ci-cd.md)
