---
doc_id: ERP-COD-002
title: Setup: first run on a developer machine
category: Code
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Setup: first run on a developer machine

## 1. Purpose
Get the backend and the frontend running locally against a local PostgreSQL database. Daily work (tests, checks, migrations, push preparation) is in [Development setup](development-setup.md).

## 2. What you need
| Tool | Version | Why | Source of the version |
|---|---|---|---|
| Python | 3.12 or newer. The current local virtual environment uses 3.14; production runs 3.12 | Backend | `Dockerfile` (`python:3.12-slim`), `backend/venv/pyvenv.cfg` |
| Node.js | 22 (the production image uses 22) | Frontend | `Dockerfile` (`node:22-alpine`) |
| PostgreSQL | A local server and an empty or restored database | Data | `psycopg[binary]` in `backend/requirements.txt` |
| Git | Current | Source | n/a |

Not needed locally: Docker, Redis (see [Environment variables](environment-variables.md), `REDIS_URL`), TeX Live. TeX Live is installed in the production image only; it is needed for the R&D calculators that build PDFs through LaTeX. verify: which calculator PDFs still need TeX locally.

## 3. Backend
1. Open a terminal in the `backend` folder.
2. Create the virtual environment once: `python -m venv venv`.
3. Activate it (Windows PowerShell): `.\venv\Scripts\Activate.ps1`.
4. Install packages: `pip install -r requirements.txt`.
5. Create `backend/.env` (never commit it) and set at least the database URL and the Microsoft sign-in values. Names and meaning are in [Environment variables](environment-variables.md). Every other variable has a local default.
6. Apply the schema to your local database: `alembic upgrade head` (run from `backend`, with the virtual environment active). The application does not create tables by itself.
7. Start the backend (command in section 5).

If `alembic upgrade head` fails with a missing module such as `psycopg2`, the database URL uses a plain `postgresql://` prefix and something bypassed the settings class. The settings class rewrites `postgresql://` and `postgres://` to the installed driver (`postgresql+psycopg://`); use the settings, not a hand-built engine.

## 4. Frontend
1. Open a terminal in the `frontend` folder.
2. Install packages once: `npm install` (production builds use `npm ci` with `package-lock.json`).
3. Optional: `frontend/.env.local` may set `NEXT_PUBLIC_API_URL`. Without it the browser calls `http://localhost:8000/api/v1`.
4. Start the frontend (command in section 5).

## 5. The two dev commands
These are the same commands as in `start.md` at the repository root. Run them in two terminals.

| Terminal | Folder | Command |
|---|---|---|
| 1 Backend | `backend` (virtual environment active) | `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000` |
| 2 Frontend | `frontend` | `npm run dev` |

- Frontend: `http://localhost:3000`. Backend: `http://localhost:8000`.
- The interactive API pages (`/docs`, `/redoc`, `/openapi.json`) are on only when `environment` is not `production` (`backend/app/main.py`).
- Before starting, check that ports 3000 and 8000 are free. Two servers on one port is the most common cause of "my change does not show".
- Never stop a server that another person started in their own terminal without asking them.

## 6. First sign-in
The portal signs in with Microsoft only (see [Authentication and sessions](../04-security/authentication-and-sessions.md)). You need the Microsoft app registration values in `backend/.env`. The one portal administrator is set by `PORTAL_ADMIN_EMAIL` (owner decision on 2026-11-12); it is applied when the backend starts and when that person signs in (`backend/app/cli/set_admin.py`).

## 7. Check that it works
1. Open `http://localhost:3000` and sign in.
2. Open the backend `/docs` page and confirm it loads.
3. Run one test file, for example `python -m pytest app/tests/test_record_refs.py -q` from `backend`.

## 8. Common problems
| Problem | Reason | Fix |
|---|---|---|
| Backend refuses to start with a message about `SECRET_KEY` | The key is empty, shorter than 32 characters or the placeholder, and the frontend URL or an allowed origin is not local (`backend/app/core/config.py`) | Set a strong key in `backend/.env`, or keep the local URLs |
| Browser shows a sign-in redirect loop | The redirect URL in the Microsoft app registration does not match `AZURE_REDIRECT_URI` | Make both the same |
| Changes do not appear | A second server runs on the same port, or the frontend `.next` cache is damaged | Ask the owner of the old server to stop it; for a damaged cache, stop the dev server, delete `frontend/.next`, start again |
| Request fails with a database error about a missing table or column | The local database is behind the code | Run `alembic upgrade head` |
| Upload fails or hangs | Browser timeout is 10 seconds by default; long calls set their own limit | Check the call in `frontend/src/lib/api.ts` |

## Open points
- verify: the lowest Python and Node versions that work locally (only the production versions are fixed in the image).
- verify: whether any local run still needs TeX Live for calculator PDFs.
- verify: `start.md` is a plain text file at the repository root without a heading; the owner may want it deprecated in favour of this document.

## Related documents
- [Development setup](development-setup.md) · [Environment variables](environment-variables.md) · [Configuration](configuration.md)
- [Docker and image build](../07-deployment/docker.md) · [Deployment](../07-deployment/deployment.md)
