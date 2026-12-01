---
doc_id: ERP-DB-006
title: Database migrations policy (Alembic)
category: Database
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, release managers, database administrators
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Database migrations policy (Alembic)

## 1. Purpose
The schema changes only through Alembic migrations in `backend/alembic/versions/`. This document is the policy and the checklist. The list of migrations, their order and the head check are generated: [Migration history](../12-reference/database/migrations-history.md). Do not copy that list here.

## 2. Facts (verified 2026-11-26)
| Fact | Value | Source |
|---|---|---|
| Script location | `backend/alembic` (`script_location = %(here)s/alembic`) | `backend/alembic.ini` |
| Database URL | read from the application settings (`DATABASE_URL`), not from `alembic.ini` | `backend/alembic/env.py` (`config.set_main_option("sqlalchemy.url", settings.database_url)`) |
| First migration | `ea1db0867f03_baseline.py` (`down_revision = None`) | versions folder |
| Head | Run `alembic heads`: exactly one head. The [generated history](../12-reference/database/migrations-history.md) shows the head at the last Friday refresh. | generated |
| Python | Local development machines run a newer Python (3.14) than production (3.12, `python:3.12-slim` in `Dockerfile`). CI uses 3.12. | `Dockerfile`, `.github/workflows/ci.yml` |
| Deploy | The container entrypoint runs `python -m app.cli.check_db`, then `alembic upgrade head`, then starts the backend; all under `set -e`, so a failed migration keeps the new version from serving traffic | `docker-entrypoint.sh` |

## 3. Policy
1. **Exactly one head and a linear chain.** No branches, no merge migrations unless the owner asks. CI fails the build if `alembic heads` shows more than one `(head)`.
2. **One migration per change.** Name it `<12 hex>_<snake_description>.py`. Set `down_revision` to the head that exists when you write it.
3. **Re-check just before you finish and before every push.** Parallel sessions add migrations to the same chain. If a second head appears, change your own `down_revision` to the other head. Never edit someone else's migration.
4. **Never edit a migration that was pushed.** Production has run it. Add a new one.
5. **Idempotent.** The first migration builds the schema from the models with `create_all()`. On a fresh database every later migration then meets tables that are already final. Check with `sa.inspect(...)` (`get_table_names`, `get_columns`, `get_indexes`) before creating or adding. `alembic/env.py` has a "fresh install" mode (`_is_fresh_database`, `_make_schema_ops_idempotent`, `_give_python_defaults_a_server_default`); it helps only when the database has no `alembic_version` and must not be relied on for normal upgrades.
6. **Every migration has a working `downgrade()`** that reverses only what `upgrade()` did.
7. **No destructive change without explicit owner approval**: drop table or column, narrowing a type, deleting rows, changing a unique key. State what data is lost and which backup exists.
8. **New NOT NULL column on a table with rows**: add nullable (or with `server_default`), backfill, then tighten, in one migration. A default that exists only in Python (`default=`) does not exist for raw SQL inserts; give the column a `server_default`.
9. **Renames** use `rename_table` or `alter_column`, never drop and recreate.
10. **Unique index on data that may hold duplicates**: detect duplicates first and stop with a plain message that lists them and says how to fix. A bare `IntegrityError` during deploy keeps production down.
11. **Access-preserving data steps**: when permissions or features are added, grant existing holders the equivalent grant in the same migration so nobody loses access on day 1.
12. **Backfills** are idempotent (`WHERE new_col IS NULL`) and never assume production ids match local ids.
13. **No secrets, hosts or connection strings** in a migration, docs or commit.

## 4. Model import lists (a deploy-breaking detail)
Alembic builds `Base.metadata` from explicit imports. For every model you **add, rename, move or delete**, update all of:

| File | What |
|---|---|
| `backend/alembic/env.py` | explicit import list |
| `backend/app/main.py` | explicit import list |
| `backend/app/modules/<module>/models/__init__.py` | import and `__all__` |

Re-read each shared file immediately before editing (several sessions edit them). A stale import in `env.py` crashed a deploy once (CRM workflow models removed, `InquiryTask` left in `env.py`; recorded in the `database-engineering` skill). It is invisible locally because normal development never imports `env.py`. After a delete or rename, search the backend for the old class name; there must be no hits outside the deleted files.

## 5. Python 3.12 versus the local Python
Local Python evaluates annotations lazily; production (3.12) evaluates them when the class is defined. A type used in a Pydantic or SQLAlchemy annotation but never imported works locally and breaks `import app.main` in production, which stops the migration step and the deploy (happened 2026-10-19 in a CRM schema, per the `backend-development` skill). Before a push run, from `backend/`:

1. `alembic heads` must show one head.
2. `ruff check --select F821 --target-version py312 app alembic` (CI runs it).
3. Optionally import the app under Python 3.11 or 3.12.

CI (`.github/workflows/ci.yml`) runs on Python 3.12: undefined-name check, `import app.main`, exactly one head, the test suite, and `alembic upgrade head` on a fresh PostgreSQL 16 container.

## 6. Procedure to add a migration
1. Run `alembic heads`; note the single head `H`.
2. Create the file with the header (docstring: what and why, revision id, `Revises: H`, create date) and `revision`, `down_revision = "H"`.
3. Write `upgrade()` with inspector checks and `downgrade()`.
4. Change the models and the three import lists in the same change.
5. Run `alembic heads` again. Tell the other sessions your revision id.
6. Do not run `upgrade` on a shared or production database without the owner's go-ahead and a backup. Upgrading the local database to your own revision is allowed (`alembic upgrade <your revision>`); do not upgrade blindly to `head` when other sessions have unfinished revisions.

## 7. When it goes wrong
| Symptom | Likely cause | Action |
|---|---|---|
| Page shows an error mentioning a missing column or table | Local database is behind the code | Compare `alembic current` with `alembic heads`; back up; upgrade after approval |
| Deploy never serves traffic, log shows `alembic` error | Two heads, a failing migration, or an import error in `env.py` | Fix the chain or the import; see [Deployment](../07-deployment/deployment.md) |
| Container stops with "[db-check] STOPPED" | Production database is empty or missing users (see `backend/app/cli/check_db.py`) | Check the database address in the server environment; for a real first install set `ALLOW_EMPTY_DB=1` for one deploy, then remove it |
| `psycopg2` not found | A plain `postgresql://` URL | The settings class rewrites it to the installed driver; check `DATABASE_URL` is read |

Never drop or re-create a database or schema to "fix" migrations.

## Open points
- verify: baseline migration behaviour on a database that already has all tables (it uses `create_all()`; confirmed by the `database-engineering` skill, not re-read in the file).
- Migration descriptions in the generated history use some legacy standards wording in developer text. It is not user-visible; no change requested.

## Related documents
- [Migration history (generated)](../12-reference/database/migrations-history.md) · [Database design](schema.md) · [Indexes](indexes.md)
- [Deployment](../07-deployment/deployment.md) · [CI/CD](../07-deployment/ci-cd.md) · [Backup and restore](../07-deployment/backup-restore.md)
