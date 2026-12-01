#!/bin/sh
set -e

# Production must never come up on an empty / wrong database (2026-10-05, 2026-10-19).
echo "[entrypoint] checking the database holds the portal data..."
(cd /app/backend && python -m app.cli.check_db)

echo "[entrypoint] applying database migrations..."
(cd /app/backend && alembic upgrade head)

# The one portal admin = PORTAL_ADMIN_EMAIL (server env). Never stops the start.
(cd /app/backend && python -m app.cli.set_admin) || echo "[entrypoint] portal admin setting not applied (see log)"

echo "[entrypoint] starting backend (uvicorn, internal only on 127.0.0.1:8000)..."
(cd /app/backend && exec uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACKEND_PID=$!

# If the backend dies, bring the whole container down with it instead of
# silently serving a frontend with no working API.
trap 'kill $BACKEND_PID 2>/dev/null' EXIT
(wait $BACKEND_PID; echo "[entrypoint] backend exited, stopping container"; kill $$) &

echo "[entrypoint] starting frontend: $*"
exec "$@"
