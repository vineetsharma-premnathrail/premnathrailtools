---
doc_id: ERP-COD-003
title: Development setup: daily workflow, tests and checks
category: Code
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Development setup: daily workflow, tests and checks

## 1. Purpose
What a developer does every day after the first run ([Setup](setup.md)): the two dev commands, the Python version difference between local and production, how to run tests, which checks must pass before a push, and how migrations are handled.

## 2. The two dev commands
| Part | Folder | Command |
|---|---|---|
| Backend | `backend`, virtual environment active | `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000` |
| Frontend | `frontend` | `npm run dev` |

Rules (owner decisions, recorded 2026-10-30): a developer or agent may start the servers in the background when asked, after checking that ports 3000 and 8000 are free. A server that someone started in their own terminal is never stopped or restarted without asking.

## 3. Python 3.14 locally, 3.12 in production
| Where | Version | Effect |
|---|---|---|
| Local virtual environment | 3.14 | Annotations are evaluated lazily. A type name that was never imported does not fail |
| Production image | 3.12 | Annotations on Pydantic and SQLAlchemy classes are evaluated at import. A missing import stops `import app.main`, which stops the deploy at the migration step |

This happened on 2026-10-19 (a missing `date` import in a CRM schema; production was down until fixed). Rules:
- Import every type you use in an annotation, even if the code runs locally without it.
- Do not use syntax newer than 3.12.
- Do not change the `numpy` pin in `backend/requirements.txt` casually. It exists because older numpy versions have no ready-made package for Python 3.14.

## 4. Backend checks before a push
Run from `backend` with the virtual environment active.

| # | Check | Command | Pass condition |
|---|---|---|---|
| 1 | One migration head | `alembic heads` | Exactly one head |
| 2 | Undefined names for Python 3.12 | `ruff check --select F821 --target-version py312 app alembic` | No findings. verify: `ruff` is not installed in the project virtual environment; use a global or pipx install |
| 3 | Import check (optional, strongest) | In a scratch environment on Python 3.11 or 3.12: `pip install -r requirements.txt`, then `python -c "import app.main"` | No error |
| 4 | Tests of the area you changed | `python -m pytest app/tests/test_<area>.py -q` | All pass |

## 5. Running backend tests
- Tests are in `backend/app/tests`, one file per topic: `test_<module>_<topic>.py` (current count and list: [Testing inventory](../12-reference/testing-inventory.md)).
- `backend/pytest.ini` sets `asyncio_mode = auto` and three markers: `finance_proof` (Finance supporting-document rules on), `approvals_default_off` (new approval workflows start switched off, as in the application), `buyer_by_category_off`.
- `conftest.py` gives every test an in-memory SQLite database and a `client` with the database dependency replaced, so no server and no PostgreSQL are needed. Features that exist only in PostgreSQL (advisory locks, `with_for_update`) do nothing on SQLite; do not assert on them. One test file needs a real PostgreSQL server (`test_gl_posting_concurrency_pg.py`, row locks on GL posting); it skips itself when no server is reachable through `DATABASE_URL`.
- The tests pin the data scope to `organization`; `test_default_data_scope.py` covers the real default (`assigned`).
- Run a single file while you work, the whole folder before a larger push: `python -m pytest app/tests -q`.
- R&D calculator discrepancy tests are expected failures (`xfail`). Do not "fix" them.
- Tests never call the real network. Replace the module-level function that calls Graph, SharePoint or the GSTIN service with `monkeypatch.setattr`.

For each new endpoint test at least: an allowed role, a denied role (real message), an out-of-scope record, a validation failure (message names the field and the fix), and the audit or notification side effect. Details: [Coding standards](coding-standards.md).

## 6. Frontend checks before a push
Run from `frontend`, in this order.

| # | Command | Pass condition |
|---|---|---|
| 1 | `npx tsc --noEmit` | Zero errors |
| 2 | `npm run lint` | Clean for the files you touched |
| 3 | `npm run test:ui` | Zero errors (static audit of UI rules in `frontend/scripts/ui-audit.mjs`). `npm run test:ui -- <path>` audits only some folders; `npm run test:ui:warn` also lists warnings |
| 4 | `npm run build` | Needed when you change routing, config or `Suspense`; it is slow, and it shares the `.next` folder with a running dev server, so ask first |

Browser layout checks (`npm run test:ui:login` once, then `npm run test:ui:layout`) use Playwright, need the app already running and a Microsoft sign-in by the owner. Nobody types or stores a password for it. Variables for these runs are in [Environment variables](environment-variables.md).

## 7. Migrations
- Every table or column change is one Alembic migration in `backend/alembic/versions/`, forming one linear chain. Check `alembic heads` before writing `down_revision` and again before the push, because other sessions work in the same repository.
- Migrations check whether a column or table exists before adding it, because the production schema grew from an older database.
- Use `op.batch_alter_table` for changes on existing tables; never drop and recreate a table to rename it; always write a working `downgrade()`.
- After deleting or renaming a model, fix its import in `backend/alembic/env.py` and `backend/app/main.py`. A stale import stops the container at `alembic upgrade head` (happened 2026-10, commit 0be1d8d).
- Running `alembic upgrade head` on your own local database is allowed without asking (owner decision 2026-10-29). Running it on production or restoring a dump needs the owner's yes.
- The production start script (`docker-entrypoint.sh`) runs, in order: `python -m app.cli.check_db`, `alembic upgrade head`, `python -m app.cli.set_admin`, then the backend and the frontend. `check_db` stops the start in production when the database has no portal schema or no users (first install needs `ALLOW_EMPTY_DB=1` for one deploy).

## 8. Before you push (summary)
1. `git status`: only your own files are staged; files that were already modified when your session started are not yours.
2. Stage by exact path. Never `git add -A` or `git add .`.
3. Run the backend checks (section 4) when you touched backend code and the frontend checks (section 6) when you touched the frontend.
4. If you changed CRM screens (`frontend/src/components/crm/**` or `frontend/src/app/dashboard/crm/**`), update `frontend/src/lib/tour/configs/crm*.ts` before the push (owner rule).
5. Read `git diff --cached` and look for passwords, connection strings, tokens, keys and addresses. If any appear, unstage and stop.
6. A push to `main` is a production deploy (Dokploy builds from `main`). Push only after the owner's explicit yes. Do not push documentation alone to production without approval ([Documentation standard](../DOCUMENT_CONTROL.md)).

## 9. Documentation refresh (Friday)
`python docs/_tools/refresh.py` regenerates `docs/12-reference/` and checks all documents. Do not edit generated files by hand.

## Open points
- verify: `ruff` installation path for the team (no `ruff` section in any project config; only `alembic.ini` has commented hooks).
- verify: Node.js lower bound for local development.

## Related documents
- [Setup](setup.md) · [Coding standards](coding-standards.md) · [Code documentation guide](code-documentation-guide.md)
- [Release process](../07-deployment/release-process.md) · [CI/CD](../07-deployment/ci-cd.md) · [Test plan](../08-testing/test-plan.md) · [Migrations](../03-database/migrations.md)
