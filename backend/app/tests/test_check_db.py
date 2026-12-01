"""docker-entrypoint's database check: production must not start on an empty/wrong DB."""
from sqlalchemy import create_engine, text

from app.cli import check_db


def _db(tmp_path, *sql):
    url = f"sqlite:///{tmp_path / 'c.db'}"
    eng = create_engine(url)
    with eng.begin() as c:
        for s in sql:
            c.execute(text(s))
    eng.dispose()
    return url


def test_empty_database_is_refused(tmp_path):
    assert "no portal schema" in check_db.problem(_db(tmp_path))


def test_schema_without_users_is_refused(tmp_path):
    url = _db(tmp_path, "CREATE TABLE alembic_version (version_num VARCHAR(32))",
              "CREATE TABLE users (id INTEGER PRIMARY KEY)")
    assert "users table is empty" in check_db.problem(url)


def test_live_database_passes(tmp_path):
    url = _db(tmp_path, "CREATE TABLE alembic_version (version_num VARCHAR(32))",
              "CREATE TABLE users (id INTEGER PRIMARY KEY)", "INSERT INTO users (id) VALUES (1)")
    assert check_db.problem(url) is None


def test_production_stops_but_allow_flag_continues(tmp_path, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "database_url", _db(tmp_path))
    monkeypatch.delenv("ALLOW_EMPTY_DB", raising=False)
    assert check_db.main() == 1
    monkeypatch.setenv("ALLOW_EMPTY_DB", "1")
    assert check_db.main() == 0
