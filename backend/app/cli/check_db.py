"""Refuse to start production on an empty or wrong database.

Twice (2026-10-05 and 2026-10-19) the production container came up pointed at an
empty database: `alembic upgrade head` quietly built a brand-new schema and the
portal ran with no data until someone noticed. docker-entrypoint.sh now runs this
check BEFORE migrations; in production it stops the start when

- the database has no `alembic_version` table (a fresh, empty database), or
- it has tables but not one user (data missing / wrong database).

A real first install sets ALLOW_EMPTY_DB=1 in the server's environment for that one
deploy, then removes it. Outside production the check only reports.
Exit code: 0 = start, 1 = stop the container.
"""
from __future__ import annotations

import os
import sys

from sqlalchemy import create_engine, inspect, text

FIX = ("Check DATABASE_URL in the server's environment (Dokploy) points at the live portal database. "
       "If this really is a first install, set ALLOW_EMPTY_DB=1 for one deploy, then remove it.")


def problem(url: str) -> str | None:
    """Why this database must not be served, or None when it looks like the live one."""
    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            tables = set(inspect(conn).get_table_names())
            if "alembic_version" not in tables:
                return f"the database has no portal schema ({len(tables)} tables, no alembic_version) — it is empty or not the portal's database."
            if "users" not in tables:
                return "the database has an alembic_version table but no users table — it is not the portal's database."
            count = conn.execute(text("SELECT COUNT(*) FROM users")).scalar() or 0
            if count == 0:
                return "the users table is empty — the portal data is missing from this database."
    finally:
        engine.dispose()
    return None


def main() -> int:
    from app.core.config import settings

    production = (settings.environment or "").lower() == "production"
    allow = os.environ.get("ALLOW_EMPTY_DB", "").strip() == "1"
    try:
        why = problem(settings.database_url)
    except Exception as e:  # noqa: BLE001 — unreachable DB: let alembic show the real connection error
        print(f"[db-check] could not inspect the database ({type(e).__name__}); migrations will report the reason.")
        return 0
    if why is None:
        print("[db-check] database has portal data, continuing.")
        return 0
    if not production or allow:
        print(f"[db-check] WARNING: {why} Continuing ({'ALLOW_EMPTY_DB=1' if allow else 'not production'}).")
        return 0
    print(f"[db-check] STOPPED: {why} {FIX}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
