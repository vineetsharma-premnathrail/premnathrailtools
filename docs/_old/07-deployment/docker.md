---
doc_id: ERP-DEP-003
title: Docker image and container
category: Deployment
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: DevOps, developers
last_verified: 2026-11-25
review_cycle: Monthly
---

# Docker image and container

## 1. Purpose
What the root `Dockerfile` and `docker-entrypoint.sh` do, as read from the files on 2026-11-25. For the release steps see [Release process](release-process.md).

## 2. Files
| File | Role |
|---|---|
| `Dockerfile` (repository root) | Multi-stage build of one image holding backend and frontend |
| `docker-entrypoint.sh` | Start sequence inside the container |
| `.dockerignore` | Keeps `node_modules`, `.next`, `venv`, caches, `.env*`, logs, `.git`, `backend/scripts`, `backend/migrations`, one local CSV and `mobile/` out of the build |

There is no Docker Compose file and no separate backend or frontend Dockerfile. `infra/` contains only `infra/backup`; there are no files for `infra/ci` or `infra/docker`.

## 3. Build stages
| Stage | Base image | Purpose |
|---|---|---|
| `backend-deps` | `python:3.12-slim` | Install `backend/requirements.txt` into an isolated prefix |
| `frontend-deps` | `node:22-alpine` | `npm ci` from `package.json` and `package-lock.json` |
| `frontend-builder` | `node:22-alpine` | `npm run build` (Next.js standalone output) |
| `node-runtime` | `node:22-slim` (pinned by digest) | Supplies only the `node` binary that is copied into the final image |
| `production` | `python:3.12-slim` (pinned by digest) | Final runtime image |

The production stage adds `curl`, `ca-certificates`, `gnupg`, `libpq5`, Node.js 22 (the `node` binary copied from the pinned `node-runtime` stage; this replaced a download-and-run install script) and TeX Live packages (`texlive-latex-base`, `texlive-latex-recommended`, `texlive-latex-extra`, `texlive-fonts-recommended`, `texlive-science`, `lmodern`). TeX Live is needed for R&D document generation; do not trim it without testing R&D documents. It makes the build slow.

Copied into the image: `backend/alembic.ini`, `backend/alembic/`, `backend/app/`, the frontend `public`, standalone output and static files, and the entrypoint script. The application runs as the non-root user `appuser` (uid 10001).

## 4. Variables
| Kind | Names | Notes |
|---|---|---|
| Build argument | `NEXT_PUBLIC_API_URL` (default `/api/v1`) | Baked into the browser bundle; a change needs a rebuild |
| Fixed in the image | `PYTHONUNBUFFERED=1`, `PYTHONDONTWRITEBYTECODE=1`, `PORT=3000`, `HOSTNAME=0.0.0.0`, `NEXT_TELEMETRY_DISABLED=1` (build) | |
| Runtime, from the host | all application settings | Names and defaults: [Configuration reference](../12-reference/configuration.md); grouped notes: [Server configuration](server-configuration.md) |
| Runtime, read only by the entrypoint tools | `ALLOW_EMPTY_DB`, `PORTAL_ADMIN_EMAIL` | `ALLOW_EMPTY_DB` is read directly from the environment by the database check; set it only for a first install |

No secret is baked into the image; `.env*` files are excluded by `.dockerignore`.

## 5. Start sequence
`docker-entrypoint.sh` uses `set -e`. In order:

| Step | Command (inside `/app/backend`) | On failure |
|---|---|---|
| 1 | `python -m app.cli.check_db` | In production, container stops: the database has no portal schema, or no users. Message starts with `[db-check] STOPPED` and says what to check. Outside production it only warns. If the database cannot be reached the check passes and the migration step reports the real connection error |
| 2 | `alembic upgrade head` | Container stops. Causes: two heads, an error in a migration on real data, a broken model import in `alembic/env.py`, database unreachable, rejected `SECRET_KEY` |
| 3 | `python -m app.cli.set_admin` | Never stops the start; prints a line and continues. Applies `PORTAL_ADMIN_EMAIL` when set |
| 4 | `uvicorn app.main:app --host 127.0.0.1 --port 8000` in the background | A watcher ends the container if it exits |
| 5 | `node /app/frontend/server.js` (container command), in the foreground | Container ends |

## 6. Run locally (example, no real values)
```bash
docker build -t premnathrail-portal:test .
docker run --rm -p 3000:3000 \
  -e DATABASE_URL="<database url>" \
  -e SECRET_KEY="<random value of 32 or more characters>" \
  -e ENVIRONMENT=development \
  premnathrail-portal:test
```
Use a throwaway database. Never point a test container at the production database.

## 7. Health check and logs
The `Dockerfile` defines no `HEALTHCHECK`. The backend has `GET /health` (it is on the public-path list of the security middleware, `backend/app/middleware/owasp.py`). verify: whether the frontend forwards that path from outside and how Dokploy checks the container. Read logs with the host panel or `docker logs <container>`. Lines to look for: `[entrypoint]`, `[db-check]`, `[portal-admin]`.

## 8. Image tags and rollback
Dokploy builds from the repository on each push; tags are managed by the host. The git commit id is the version identifier (the `version` shown by `/health` and in `frontend/package.json` is not maintained). Running an older image does not undo database changes; see [Release process](release-process.md) section 7.

## 9. Limits
No Compose, no orchestrator, no image registry flow in the repository, no automated image tests, a large image because of TeX Live, one process group per container (frontend and backend together).

## Open points
- verify: whether Dokploy keeps previous images and for how long.
- verify: Dokploy health check settings.
- verify: whether `ALLOW_EMPTY_DB` and `PORTAL_ADMIN_EMAIL` should appear in the generated configuration reference (they are not in the application settings class for `ALLOW_EMPTY_DB`).

## Related documents
[Deployment guide](deployment.md) · [Release process](release-process.md) · [CI/CD](ci-cd.md) · [Server configuration](server-configuration.md) · [Configuration reference](../12-reference/configuration.md)
