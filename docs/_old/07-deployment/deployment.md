---
doc_id: ERP-DEP-002
title: Deployment guide
category: Deployment
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Project Lead, DevOps, developers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Deployment guide

## 1. Purpose
How the portal is built, started and reached in production, and what is manual. The release steps (what to check before a push, how to verify, how to roll back) are in [Release process](release-process.md) (ERP-DEP-001).

## 2. Architecture
One Docker image holds the Next.js frontend and the FastAPI backend. PostgreSQL runs outside the application container. The frontend is the only process that is reachable; it forwards `/api/*` to the backend, which listens on the loopback address of the same container.

```mermaid
flowchart TD
  U[Users: browser and Microsoft Teams] --> P[Reverse proxy with HTTPS, managed by the host]
  P --> N[Container port 3000: Next.js]
  N -->|/api/*| F[FastAPI, loopback port 8000, same container]
  F --> D[(PostgreSQL, outside the container)]
  F --> M[Microsoft Graph: sign-in, SharePoint, mail, Teams]
```
Caption: production request path.

| Part | Fact | Source |
|---|---|---|
| Image | One image from the root `Dockerfile` (Python 3.12 and Node 22 runtime) | `Dockerfile` |
| Exposed port | 3000 | `Dockerfile` (`EXPOSE 3000`) |
| Backend | `uvicorn app.main:app` on `127.0.0.1:8000` | `docker-entrypoint.sh` |
| Database | PostgreSQL, set by `DATABASE_URL` | [Configuration reference](../12-reference/configuration.md) |
| Hosting | Dokploy builds and runs the image from branch `main` with Autodeploy on push (owner record) | verify: panel settings, only visible in the Dokploy panel |
| Public address | The production portal is served at the public application address `https://erp.premnathrailtools.cloud` | owner record |
| Health | `GET /health` returns status, app name, version and environment. The version value is fixed text and is not a release number; use the commit id | `backend/app/main.py` |
| Container health check | None in the `Dockerfile` | `Dockerfile`; verify: a check in Dokploy |
| Orchestrator, load balancer, CDN | None configured in the repository | repository |
| Staging | None. A push to `main` goes straight to production | owner record |

## 3. What happens on a push to main
1. GitHub receives the push.
2. Dokploy builds the root `Dockerfile` (several minutes; the image includes a full TeX Live for R&D documents).
3. The new container replaces the old one. The API answers 502 for a short time during the swap.
4. `docker-entrypoint.sh` runs, in this order and stops at the first failure (`set -e`), see [Docker](docker.md):
   1. database check (`python -m app.cli.check_db`): in production the start stops when the database has no portal schema or no users;
   2. `alembic upgrade head`;
   3. portal admin from the server environment (`python -m app.cli.set_admin`, never stops the start);
   4. backend start;
   5. frontend start in the foreground.
5. If the backend process exits, the entrypoint ends the container.

If the backend answers, the migrations succeeded.

## 4. Configuration
All configuration is by environment variable, set in the host (Dokploy) for the application, never in the repository. Names, types and public defaults are generated in [Configuration reference](../12-reference/configuration.md); the grouped explanation is in [Server configuration](server-configuration.md). Only variables starting with `NEXT_PUBLIC_` are baked into the frontend at build time; the others are read when the container starts.

Rules:
- Add a new variable in the host before the push that needs it, with a safe default in code.
- `ENVIRONMENT=production` makes the application refuse to start with a missing, placeholder or short `SECRET_KEY` (at least 32 characters). The same refusal applies when the frontend address or allowed origins are not local.
- A first install on an empty database needs `ALLOW_EMPTY_DB=1` for that one deploy only; remove it afterwards. See section 6.

## 5. Prerequisites
| Need | Note |
|---|---|
| Reachable PostgreSQL with the portal database | Not created by the repository |
| Microsoft Entra application registration | Redirect address must match the production address |
| SharePoint site and media folder | For attachments and generated documents |
| Reverse proxy with HTTPS | Terminates TLS; trusted proxy addresses set in `TRUSTED_PROXIES` |
| Dokploy application linked to the repository | Branch `main`, Autodeploy on |

## 6. First install and empty database guard
Production was found with an empty or wrong database on 2026-10-05 and 2026-10-19: migrations quietly built a new empty schema and the portal ran with no data. Since then the entrypoint runs the database check first. For a genuine first install:
1. Set `ALLOW_EMPTY_DB=1` in the host environment.
2. Deploy once; migrations build the schema.
3. Set `PORTAL_ADMIN_EMAIL` to the one administrator's address (the account appears at that person's first Microsoft sign-in).
4. Remove `ALLOW_EMPTY_DB`.

If the check stops a normal deploy, do not clear it blindly: confirm `DATABASE_URL` points at the live database, then see [Backup and restore](backup-restore.md) and [Disaster recovery](../09-operations/disaster-recovery.md).

## 7. Portal administrator
The single portal administrator comes from `PORTAL_ADMIN_EMAIL` (owner decision, 2026-11-12). Changing it and redeploying makes that person the only administrator, writes an audit entry and tells the Partners in the bell and in Teams. An empty value leaves the administrator unchanged. A Microsoft tenant Global Administrator is not made portal administrator automatically.

## 8. Build argument
`NEXT_PUBLIC_API_URL` defaults to `/api/v1` (same origin). Changing it needs a new build.

## 9. Logs and monitoring
Container output carries uvicorn logs, the `[entrypoint]` lines, `[db-check]` and `[portal-admin]` lines, and security middleware events tagged `[A01]` to `[A10]`. The deploy log in Dokploy is the source of truth when a deploy fails. There is no external log aggregation or metrics stack in the repository. See [Monitoring and alerting](../09-operations/monitoring-alerting.md).

## 10. Rollback in short
Revert the commit and push; or redeploy an earlier build in Dokploy (verify: available for this application) only when its migrations are compatible with the current schema; or restore a backup into a new database. An older image does not undo a migration. Full steps: [Release process](release-process.md) section 7.

## 11. Limits
No staging, no orchestrator, no separate frontend and backend images, no Docker Compose file, no external monitoring in the repository, no automated deploy gate yet (see [CI/CD](ci-cd.md)).

## Open points
- verify: Dokploy health check, rollback feature and deployment retention for this application.
- verify: reverse proxy product and its forwarded-header settings (not in the repository).
- verify: whether PostgreSQL runs on the same host as the application and who administers it.
- verify: Teams app package version matches the production address (see `05-integration`).

## Related documents
[Release process](release-process.md) · [Docker](docker.md) · [CI/CD](ci-cd.md) · [Server configuration](server-configuration.md) · [Backup and restore](backup-restore.md) · [Configuration reference](../12-reference/configuration.md) · [Disaster recovery](../09-operations/disaster-recovery.md)
