import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from fastapi.testclient import TestClient

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.middleware.owasp import get_rate_store
from app.core.permission_registry import (
    ONGOING_PROJECTS_ROWS, expand_grant_sources, expand_grants, legacy_access, standard_module_grants,
)
from app.modules.main.models.user import User


def _legacy_effective_permissions(self) -> set[str]:
    """Test shim: most fixtures build users the pre-roles way
    (`assigned_apps=[...]`, optional opt-in matrix grants, `erp_permissions`).
    Translate that exactly as the c4e8a1f3b7d2 roles migration does, so the
    whole suite keeps asserting that access is unchanged after it. Users
    built without `assigned_apps` get the real roles + deny-by-default
    behaviour (test_roles_permissions.py)."""
    if not (self.assigned_apps or []):
        # Real behaviour: each role (and the extra grants) expands on its own —
        # features inherit per role (permission_registry.expand_grants).
        return expand_grant_sources(list(self.granular_permissions or []), *self.role_grant_lists())
    keep, standard = legacy_access(self.assigned_apps, self.erp_permissions, self.granular_permissions)
    apps = set(self.assigned_apps)
    other = [g for g in (self.granular_permissions or []) if g.split(":", 1)[0] not in apps]
    eff = expand_grants(keep + other + self.role_grants())
    for mk in standard:
        eff |= standard_module_grants(mk)
        if f"{mk}:project_work" in ONGOING_PROJECTS_ROWS or f"{mk}:ongoing_projects" in ONGOING_PROJECTS_ROWS:
            # The migrated Standard role held that module's (removed) Ongoing Projects row, which
            # aliases to Project Management › My Tasks + Department Work (legacy_grant_aliases).
            eff |= expand_grants([f"projects:{t}:{a}" for t in ("my_tasks", "department_work") for a in ("view", "edit")])
    return eff


User.effective_permissions = property(_legacy_effective_permissions)

# The suite predates DEFAULT_DATA_SCOPE="assigned" and builds users without role
# data scopes; keep their organization-wide reads. test_default_data_scope.py
# covers the production default.
from app.core.config import settings as _settings  # noqa: E402
_settings.DEFAULT_DATA_SCOPE = "organization"


@pytest.fixture(autouse=True)
def _no_approval_emails(monkeypatch):
    """Approval emails go out after every commit that activates a step
    (organization/services/approval_mail.py). With SENDER_EMAIL set in a
    developer's .env, a test run would open the real database and mail real
    people — blank it; test_approval_mail.py sets it back where it needs it."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "SENDER_EMAIL", "")
    yield


@pytest.fixture(autouse=True)
def _reset_rate_store():
    """The OWASP middleware's rate limiter is a module-level singleton shared
    by every test in the session — without resetting it, tests run later in
    the suite start failing with false 429s once earlier tests have used up
    that IP's request budget. Reset before every test instead."""
    store = get_rate_store()
    if hasattr(store, "reset"):
        store.reset()
    yield


@pytest.fixture(autouse=True)
def _approval_workflows_on(request, monkeypatch):
    """Approval workflows start OFF in the app (owner 2026-11-07). Tests written
    before that exercise the approval flow, so a new workflow starts ON here
    unless a test is marked `approvals_default_off`."""
    if request.node.get_closest_marker("approvals_default_off"):
        yield
        return
    from app.modules.organization.services import approval_engine
    monkeypatch.setattr(approval_engine, "WORKFLOWS_ON_BY_DEFAULT", True)
    yield


@pytest.fixture(autouse=True)
def _buyer_by_category_on(request, monkeypatch):
    """Buyer by category is OFF in the app for now (owner 2026-11-18). Tests written
    before that cover the routing, so it is ON here unless a test is marked
    `buyer_by_category_off`."""
    if request.node.get_closest_marker("buyer_by_category_off"):
        yield
        return
    from app.modules.p2p.models import p2p_request
    monkeypatch.setattr(p2p_request, "BUYER_BY_CATEGORY_ENABLED", True)
    yield


@pytest.fixture(autouse=True)
def _finance_proof_rules_off(request, monkeypatch):
    """Finance › Settings › Supporting documents makes a vendor bill / journal
    working compulsory by default. Tests written before that rule post bills
    and journals with no file, so the rules are off unless a test is marked
    `finance_proof` (test_accounts_attachments.py covers them)."""
    if request.node.get_closest_marker("finance_proof"):
        yield
        return
    from app.modules.accounts.services import proof
    real = proof.get_setting
    off = {"proof_required_purchase_invoice", "proof_required_journal", "proof_required_payment"}
    monkeypatch.setattr(proof, "get_setting", lambda db, key: False if key in off else real(db, key))
    yield


# Postgres-only JSONB columns (e.g. departments.additional_head_user_ids)
# otherwise make create_all() fail on SQLite before any test runs.
@compiles(JSONB, "sqlite")
def _compile_jsonb_for_sqlite(type_, compiler, **kw):
    return "JSON"


# Use in-memory SQLite for testing. StaticPool keeps a single shared
# connection alive so the in-memory database persists across the
# multiple connections FastAPI's threadpool opens during a request,
# instead of each one seeing a fresh empty database.
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


_schema_tables = 0  # how many tables the in-memory schema was built with
_tables: list = []  # every table, emptied after each test


def _ensure_schema() -> None:
    """Build the schema once per test process (it used to be built and dropped for
    every test: ~1.1 s x 3500 tests). Built again only when a test module has
    registered more models since (create_all skips the tables that exist)."""
    global _schema_tables, _tables
    if len(Base.metadata.tables) != _schema_tables:
        Base.metadata.create_all(bind=engine)
        _schema_tables = len(Base.metadata.tables)
        _tables = list(Base.metadata.tables.values())


def _empty_all_tables() -> None:
    """Delete every row so the next test starts from an empty database, as it did
    when the schema was dropped. Foreign keys off: rows go in any order."""
    with engine.begin() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
        for table in _tables:
            conn.execute(table.delete())
        if conn.exec_driver_sql("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").first():
            conn.exec_driver_sql("DELETE FROM sqlite_sequence")


@pytest.fixture(scope="function")
def db():
    """An empty test database for each test (schema kept, rows deleted after)."""
    _ensure_schema()
    session = TestingSessionLocal()
    yield session
    session.close()
    _empty_all_tables()


@pytest.fixture(scope="function")
def client(db):
    """Override FastAPI dependency to use test database."""
    def override_get_db():
        return db

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
