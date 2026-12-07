# Code reference (backend): platform-cli

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/cli/__init__.py`

Server-only commands, run inside the backend container: `python -m app.cli.<name>`.


### `app/cli/backfill_sr_warranty.py`

One-time: run the warranty check on service requests that never had one.

- `main(apply: bool)`: 

### `app/cli/check_db.py`

Refuse to start production on an empty or wrong database.

- `problem(url: str)`: Why this database must not be served, or None when it looks like the live one.
- `main()`: 

### `app/cli/set_admin.py`

The one portal admin comes from the server environment (owner, 2026-11-12).

- class `SetAdminError(Exception)`: Why the setting can't be applied, written for the person managing the server.
- `env_email()`: PORTAL_ADMIN_EMAIL, lower-cased; '' when not set. One address only.
- `plan(db: Session, email: str)`: The user who becomes admin and the current admins who stop being admin.
- `apply(db: Session, email: str)`: Make `email` the only admin. Returns (admin, demoted, changed). Caller commits.
- `apply_from_env(db: Session, only_for: User \| None=None)`: Make PORTAL_ADMIN_EMAIL the only admin, if set. Never raises: a wrong
- `main()`: Server start (docker-entrypoint.sh). Always exits 0: never stops the container.
- _1 private name(s) not listed_

