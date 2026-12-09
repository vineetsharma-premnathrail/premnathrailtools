"""HR › Org Chart backend (2026-12-04): the one-payload graph (PII-free, contract labour hidden, loops broken, few
queries), export log and the permission refusals. Positions, reporting-change requests, the change log and
snapshots were removed the same day (owner) — their endpoints must stay gone.

The router is mounted on the test app here when main.py does not include it yet."""
from datetime import date

import pytest
from sqlalchemy import event, text

from app.core.permission_registry import ACTIONS, MODULES
from app.db.base import Base
from app.main import app
from app.modules.hr.models.employee_profile import PII_FIELDS, HrEmployeeProfile
from app.modules.hr.models.leave import HrLeaveRequest
from app.modules.hr.models.masters import HrDesignation
from app.modules.hr.routes import org_chart as org_chart_routes
from app.tests.test_cov_hr_support import *  # noqa: F401,F403

OC = f"{HR}/org-chart"
FULL_TAB = ["view", "edit", "export"]


# ── Test-process set-up that mirrors the final registry / models ────────────

def _mirror_final_registry() -> None:
    """The Org Chart tab has view / edit / export (permission_registry). Idempotent."""
    actions = MODULES["hr"]["actions"]["org_chart"]
    actions[:] = [a for a in ACTIONS if a in set(actions) | set(FULL_TAB)]


def _sqlite_partial_indexes() -> None:
    """SQLite ignores postgresql_where, which would make the 'one open holding' / 'one pending request' indexes unique
    across ALL rows. Give them the same WHERE for SQLite. Idempotent; becomes a no-op once the models carry sqlite_where."""
    wanted = {
        "hr_position_assignments": ("uq_hr_position_assignment_open_primary", "valid_to IS NULL AND is_primary"),
        "hr_reporting_changes": ("uq_hr_reporting_change_one_pending", "status = 'pending'"),
        "hr_org_snapshots": ("uq_hr_org_snapshot_auto_period", "kind = 'auto'"),
    }
    for table, (name, where) in wanted.items():
        idx = next(i for i in Base.metadata.tables[table].indexes if i.name == name)
        if idx.dialect_kwargs.get("sqlite_where") is None:
            idx.dialect_kwargs["sqlite_where"] = text(where)


_mirror_final_registry()
_sqlite_partial_indexes()
if not any(getattr(r, "path", "").startswith("/api/v1/hr/org-chart") for r in app.routes):
    app.include_router(org_chart_routes.router, prefix="/api/v1")


@pytest.fixture(autouse=True)
def _no_domain_filter(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "DOMAIN_EMAIL", "")
    yield


# ── World ───────────────────────────────────────────────────────────────────

EDITOR = ["hr:org_chart:view", "hr:org_chart:edit", "hr:org_chart:export"]


def _u(db, email, perms, **fields):
    return make_user(db, email, apps=(), granular_permissions=perms, **fields)


def _prof(db, user, plant, dept, desig, code, **kw):
    p = make_profile(db, user, branch_id=plant.id, department_id=dept.id, designation_id=desig.id, employee_code=code, **kw)
    return p


@pytest.fixture
def w(db):
    plant = make_branch(db, "P1")
    dept = make_dept(db, "ENG", "Engineering", branch_id=plant.id)
    other_plant = make_branch(db, "P2")
    desig = HrDesignation(name="Engineer", code="ENGR")
    db.add(desig)
    db.commit()
    hr1 = _u(db, "hr.one@premnathrail.com", EDITOR)
    hr2 = _u(db, "hr.two@premnathrail.com", EDITOR)
    ptn1 = _u(db, "partner.one@premnathrail.com", ["hr:org_chart:view"], is_partner=True)
    ptn2 = _u(db, "partner.two@premnathrail.com", ["hr:org_chart:view"], is_partner=True)
    emp_only = _u(db, "plain.employee@premnathrail.com", ["hr:me:view", "hr:org_chart:view"])
    ceo = _u(db, "ceo.boss@premnathrail.com", ["hr:me:view", "hr:org_chart:view"])
    m1 = _u(db, "manager.one@premnathrail.com", ["hr:me:view", "hr:org_chart:view"], reporting_manager_id=ceo.id)
    m2 = _u(db, "manager.two@premnathrail.com", ["hr:me:view", "hr:org_chart:view"], reporting_manager_id=ceo.id)
    e1 = _u(db, "emp.one@premnathrail.com", ["hr:me:view", "hr:org_chart:view"], reporting_manager_id=m1.id, profile_photo_url="https://x/photo.png")
    e2 = _u(db, "emp.two@premnathrail.com", ["hr:me:view", "hr:org_chart:view"], reporting_manager_id=m1.id)
    p = {}
    for key, user, code in (("ceo", ceo, "E001"), ("m1", m1, "E002"), ("m2", m2, "E003"), ("e1", e1, "E004"), ("e2", e2, "E005")):
        p[key] = _prof(db, user, plant, dept, desig, code)
    p["e1"].pan_number = "ABCDE1234F"
    p["e1"].personal_phone = "9999911111"
    p["e1"].date_of_birth = date(1990, 1, 1)
    db.commit()
    worker = HrEmployeeProfile(full_name="Ravi Welder", worker_type="factory", employment_status="active", branch_id=plant.id,
                               department_id=dept.id, designation_id=desig.id, reporting_profile_id=p["m1"].id, reporting_manager_id=m1.id,
                               personal_phone="8888822222")
    contract = HrEmployeeProfile(full_name="Contract Cutter", worker_type="contract", employment_status="active", branch_id=plant.id,
                                 department_id=dept.id, reporting_profile_id=p["m1"].id, reporting_manager_id=m1.id)
    db.add_all([worker, contract])
    gone = _u(db, "gone.person@premnathrail.com", ["hr:me:view", "hr:org_chart:view"], reporting_manager_id=m1.id)
    make_profile(db, gone, employment_status="exited", department_id=dept.id)
    off = _u(db, "off.person@premnathrail.com", ["hr:me:view", "hr:org_chart:view"], is_active=False, reporting_manager_id=m1.id)
    db.commit()
    db.refresh(worker)
    db.refresh(contract)
    return dict(plant=plant, other_plant=other_plant, dept=dept, desig=desig, hr1=hr1, hr2=hr2, ptn1=ptn1, ptn2=ptn2, emp_only=emp_only,
                ceo=ceo, m1=m1, m2=m2, e1=e1, e2=e2, p=p, worker=worker, contract=contract, gone=gone, off=off)


def _graph(client, user, **params):
    r = client.get(f"{OC}/graph", params=params, headers=hdr(user))
    assert r.status_code == 200, r.text
    return r.json()


def _node(g, name):
    return next(n for n in g["nodes"] if n["name"] == name)


def _leave(db, w, requester, approver, no="LV-2026-0801"):
    lt = make_leave_type(db, "CL", "Casual Leave", 12)
    req = HrLeaveRequest(request_no=no, user_id=requester.id, profile_id=pid(db, requester), leave_type_id=lt.id, from_date=date(2026, 11, 2), to_date=date(2026, 11, 2),
                         days=Decimal("1"), status="pending", approver_id=approver.id)
    db.add(req)
    db.commit()
    return req


# ── Graph: access, privacy, shape ──────────────────────────────────────────

def test_graph_is_pii_free_and_has_no_hr_block_for_an_employee(client, db, w):
    r = client.get(f"{OC}/graph", headers=hdr(w["emp_only"]))
    assert r.status_code == 200, r.text
    body = r.text
    for field in PII_FIELDS:
        assert f'"{field}"' not in body, field
    for secret in ("ABCDE1234F", "9999911111", "8888822222", "1990-01-01"):
        assert secret not in body
    g = r.json()
    assert all(n["hr"] is None for n in g["nodes"]) and g["data_check"] is None
    assert '"grade"' not in body
    assert g["can"]["view_hr_extras"] is False and g["can"]["propose"] is False and g["can"]["export"] is False
    e1 = _node(g, "Emp One")
    assert e1["employee_code"] == "E004" and e1["manager_key"] == f"u{w['m1'].id}" and e1["has_login"] is True
    assert e1["work_email"] == "emp.one@premnathrail.com"


def test_graph_counts_tree_and_hides_contract_labour(client, db, w):
    g = _graph(client, w["emp_only"])
    names = {n["name"] for n in g["nodes"]}
    assert "Contract Cutter" not in names and "Gone Person" not in names and "Off Person" not in names
    assert "Ravi Welder" in names  # a worker without a login is shown by default
    c = g["counts"]
    # Only HR records + Directors (owner, 2026-12-04): 5 profiled people, 2 partners, 1 worker. Portal accounts with no HR record are off.
    assert "Hr One" not in names and "Plain Employee" not in names and "Partner One" in names
    assert c["contract_labour"] == 1 and c["employees"] == 8 and c["workers"] == 1 and c["levels"] == 3
    assert _node(g, "Ceo Boss")["total_count"] == 5 and _node(g, "Manager One")["direct_count"] == 3
    shown = _graph(client, w["emp_only"], include_contract="true")
    assert "Contract Cutter" in {n["name"] for n in shown["nodes"]}
    assert shown["counts"]["contract_labour"] == 1 and shown["counts"]["employees"] == 8
    hidden_workers = _graph(client, w["emp_only"], include_workers="false")
    assert "Ravi Welder" not in {n["name"] for n in hidden_workers["nodes"]}
    # The worker hangs under the supervisor on the HR record.
    assert _node(g, "Ravi Welder")["manager_key"] == f"u{w['m1'].id}"


def test_loner_adds_no_level_and_manager_who_left_leaves_a_root(client, db, w):
    make_profile(db, _u(db, "alone.person@premnathrail.com", ["hr:me:view", "hr:org_chart:view"]), department_id=w["dept"].id)
    w["e2"].reporting_manager_id = w["gone"].id  # manager has exited
    db.commit()
    g = _graph(client, w["emp_only"])
    assert g["counts"]["levels"] == 3 and g["counts"]["no_reporting_line"] == 4  # the two Directors, the loner, and Emp Two
    assert _node(g, "Emp Two")["manager_key"] is None
    hr = _graph(client, w["hr1"])
    assert _node(hr, "Emp Two")["hr"]["manager_left"] is True and "Emp Two" in hr["data_check"]["manager_left"]


def test_reporting_loop_is_broken_for_drawing_and_listed_for_hr_only(client, db, w):
    w["ceo"].reporting_manager_id = w["e1"].id  # ceo -> e1 -> m1 -> ceo
    db.commit()
    plain = _graph(client, w["emp_only"])
    assert plain["data_check"] is None
    ids = {n["key"] for n in plain["nodes"]}
    parents = {n["key"]: n["manager_key"] for n in plain["nodes"]}
    for k in ids:  # every chain ends: no cycle left
        seen, cur = set(), k
        while cur and cur not in seen:
            seen.add(cur)
            cur = parents.get(cur)
        assert cur is None
    hr = _graph(client, w["hr1"])
    assert len(hr["data_check"]["loops"]) == 1 and {"Ceo Boss", "Emp One", "Manager One"} <= set(hr["data_check"]["loops"][0])


def test_graph_runs_in_few_queries(db, w):
    from app.modules.hr.services import org_chart as chart
    from app.tests.conftest import engine as test_engine

    statements = []

    def _count(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(test_engine, "before_cursor_execute", _count)
    try:
        db.refresh(w["hr1"])
        statements.clear()
        chart.build_graph(db, w["hr1"])
    finally:
        event.remove(test_engine, "before_cursor_execute", _count)
    assert len(statements) <= 6, f"{len(statements)} queries: {statements}"


def test_graph_access_refusals(client, db, w):
    no_hr = _u(db, "no.hr@premnathrail.com", ["crm:dashboard:view"])
    r = client.get(f"{OC}/graph", headers=hdr(no_hr))
    assert r.status_code == 403 and "HR & Administration module isn't assigned" in r.json()["detail"]
    leave_only = _u(db, "leave.only@premnathrail.com", ["hr:leave:view"])
    r = client.get(f"{OC}/graph", headers=hdr(leave_only))
    assert r.status_code == 403 and "Org Chart" in r.json()["detail"] and "Ask an admin" in r.json()["detail"]
    # 2026-12-09 owner, tick decides: My HR alone no longer opens the Org Chart.
    me_only = _u(db, "me.only@premnathrail.com", ["hr:me:view", "hr:me:create"])
    assert client.get(f"{OC}/graph", headers=hdr(me_only)).status_code == 403


def test_reading_the_chart_never_writes(client, db, w):
    from app.modules.organization.models.approval import ApprovalWorkflow
    before = db.query(ApprovalWorkflow).count()
    _graph(client, w["hr1"])
    assert db.query(ApprovalWorkflow).count() == before


def test_removed_parts_are_gone(client, db, w):
    """Owner, 2026-12-04: positions, reporting-change requests, change log and snapshots removed."""
    for path in ("positions", "vacancies", "reporting-changes", "changes", "snapshots"):
        assert client.get(f"{OC}/{path}", headers=hdr(w["hr1"])).status_code in (404, 405), path
    from app.core.jobs import JOB_INFO
    from app.core.permission_registry import MODULES
    from app.modules.organization.services import approval_engine as engine

    assert "hr_org_snapshot" not in JOB_INFO
    assert "hr.org_reporting_change" not in engine.transaction_types()
    assert not MODULES["hr"].get("features", {}).get("org_chart")
    assert MODULES["hr"]["actions"]["org_chart"] == ["view", "edit", "export"]



def test_hr_extras_and_can_flags_for_the_editor(client, db, w):
    g = _graph(client, w["hr1"])
    n = _node(g, "Emp One")
    assert n["hr"]["worker_type"] == "office" and n["hr"]["employment_status"] == "active" and n["hr"]["structure_mismatch"] is False
    assert g["can"]["export"] and g["can"]["view_hr_extras"]
    assert not any(g["can"][k] for k in ("propose", "manage_positions", "view_log", "view_snapshots", "create_snapshot", "approve"))
    assert g["reporting_change_enabled"] is None and not any(n["kind"] == "vacant" for n in g["nodes"])


def test_export_log_needs_export_and_writes_audit(client, db, w):
    r = client.post(f"{OC}/export-log", json={"format": "png", "view": "hierarchy", "node_count": 6}, headers=hdr(w["ptn1"]))
    assert r.status_code == 403 and "Export" in r.json()["detail"]
    assert client.post(f"{OC}/export-log", json={"format": "png", "view": "hierarchy", "node_count": 6}, headers=hdr(w["emp_only"])).status_code == 403
    r = client.post(f"{OC}/export-log", json={"format": "pdf", "view": "hierarchy", "node_count": 6}, headers=hdr(w["hr1"]))
    assert r.status_code == 204
    from app.modules.main.models.audit_log import AuditLog
    assert db.query(AuditLog).filter_by(entity_type="hr_org_chart", action="exported").count() == 1


def test_the_old_flat_org_chart_endpoint_is_unchanged(client, db, w):
    r = client.get(f"{HR}/employees/org-chart", headers=hdr(w["emp_only"]))
    # split_part (Postgres only) powers the old list, so SQLite may refuse it; the route itself must still exist.
    assert r.status_code != 404


def test_manager_without_hr_record_is_looked_through_and_flagged(client, db, w):
    boss = _u(db, "nohr.boss@premnathrail.com", ["hr:me:view", "hr:org_chart:view"], reporting_manager_id=w["ceo"].id)  # active, no HR record
    w["e2"].reporting_manager_id = boss.id
    db.commit()
    g = _graph(client, w["emp_only"])
    assert "Nohr Boss" not in {n["name"] for n in g["nodes"]}
    assert _node(g, "Emp Two")["manager_key"] == f"u{w['ceo'].id}" and _node(g, "Emp Two")["hr"] is None
    hr = _graph(client, w["hr1"])
    n = _node(hr, "Emp Two")
    assert n["manager_key"] == f"u{w['ceo'].id}" and n["hr"]["manager_not_in_hr"] is True and n["hr"]["manager_left"] is False
    assert hr["data_check"]["manager_not_in_hr"] == ["Emp Two"] and "Emp Two" not in hr["data_check"]["manager_left"]
    # Nothing above the manager on the chart: the person is at the top, still flagged as 'not in HR' (not 'left').
    boss.reporting_manager_id = None
    db.commit()
    n = _node(_graph(client, w["hr1"]), "Emp Two")
    assert n["manager_key"] is None and n["hr"]["manager_not_in_hr"] is True and n["hr"]["manager_left"] is False
    # A manager who left is still 'left'.
    w["e2"].reporting_manager_id = w["gone"].id
    db.commit()
    n = _node(_graph(client, w["hr1"]), "Emp Two")
    assert n["hr"]["manager_left"] is True and n["hr"]["manager_not_in_hr"] is False
