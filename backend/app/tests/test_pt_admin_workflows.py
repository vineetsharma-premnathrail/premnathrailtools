"""PT-2026-12-08-1 (white-hat, admin/roles area): Approval Workflow editor as a
privilege-escalation surface.

A non-admin holding Organization > Approval Workflows 'Edit' must not be able to
  - make themselves an approver of a workflow they edit (by name, role,
    permission, flag, department head, escalation contact ...);
  - switch approval off (admin-only control) by any route.

Tests marked xfail(strict=True) demonstrate an open finding (PT-ADM-nn) and
will start failing loudly once the finding is fixed: then drop the marker.
Synthetic users only, in-memory SQLite (conftest), no network."""
from datetime import timedelta

import pytest

from app.auth.jwt_handler import create_access_token
from app.modules.main.models.user import User
from app.modules.organization.models.department import Department
from app.modules.organization.services import approval_engine as engine

KEY = "pt_admin.guard"
WF = "/api/v1/organization/workflows"
APPROVE = ["quality:ncr:view", "quality:ncr:approve", "quality:ncr:reject"]

engine.register_transaction(engine.TransactionType(
    key=KEY, module_key="quality", subtab_key="ncr", label="PT admin guard", entity_type="pt_admin_guard",
    url="/dashboard/quality/ncr/{id}", default_stages=[engine.StageDef("Check", "partner")],
    context_fields={"amount": {"label": "Amount", "type": "number"}},
))


def _user(db, email, grants=(), **kw):
    u = User(email=email, name=email.split("@")[0], role=kw.pop("role", "user"), is_active=True, **kw)
    u.granular_permissions = list(grants)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _h(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _stage(name, rule="specific_users", cfg=None, **kw):
    s = {"name": name, "approver_rule": rule, "rule_config": cfg or {}, "approval_mode": "any", "conditions": [],
         "skip_if_no_approver": False, "escalate_after_hours": None, "escalation_rule": None, "escalation_config": {}}
    s.update(kw)
    return s


@pytest.fixture
def team(db):
    return {
        "admin": _user(db, "pt.wf.admin@example-pt.test", role="admin"),
        "editor": _user(db, "pt.wf.editor@example-pt.test",
                        grants=["organization:workflows:view", "organization:workflows:edit", *APPROVE]),
        "req": _user(db, "pt.wf.req@example-pt.test", grants=APPROVE),
        "a": _user(db, "pt.wf.a@example-pt.test", grants=APPROVE),
        "b": _user(db, "pt.wf.b@example-pt.test", grants=APPROVE),
        "nogrant": _user(db, "pt.wf.nogrant@example-pt.test"),
    }


# ── Tested and passed (controls that hold) ───────────────────────────────

def test_no_grant_user_cannot_read_or_save_workflows(client, team):
    u = team["nogrant"]
    assert client.get(f"{WF}/{KEY}", headers=_h(u)).status_code == 403
    r = client.put(f"{WF}/{KEY}", headers=_h(u), json={"stages": [_stage("Check", cfg={"user_ids": [u.id]})]})
    assert r.status_code == 403


def test_editor_cannot_name_self_or_use_a_flag_or_director_rule_they_hold(client, db, team):
    ed = team["editor"]
    ed.is_director = True
    ed.is_department_head = True
    db.commit()
    named = client.put(f"{WF}/{KEY}", headers=_h(ed), json={"stages": [_stage("Check", cfg={"user_ids": [ed.id, team["a"].id]})]})
    assert named.status_code == 422
    director = client.put(f"{WF}/{KEY}", headers=_h(ed), json={"stages": [_stage("Check", "director")]})
    assert director.status_code == 422
    flag = client.put(f"{WF}/{KEY}", headers=_h(ed), json={"stages": [_stage("Check", "user_flag", {"flag": "is_department_head"})]})
    assert flag.status_code == 422
    esc_named = client.put(f"{WF}/{KEY}", headers=_h(ed), json={"stages": [_stage(
        "Check", cfg={"user_ids": [team["a"].id, team["b"].id]}, escalate_after_hours=1,
        escalation_rule="specific_users", escalation_config={"user_ids": [ed.id]})]})
    assert esc_named.status_code == 422


@pytest.mark.parametrize("flag", ["is_active", "allow_self_approval", "require_permission"])
def test_editor_cannot_flip_admin_only_switches(client, db, team, flag):
    ed = team["editor"]
    wf = engine.ensure_workflow(db, KEY)
    db.commit()
    body = {"stages": [_stage("Check", cfg={"user_ids": [team["a"].id, team["b"].id]})], flag: not bool(getattr(wf, flag))}
    r = client.put(f"{WF}/{KEY}", headers=_h(ed), json=body)
    assert r.status_code == 403, r.text


def test_reassign_approver_is_admin_only_and_never_to_self(client, db, team):
    engine.save_workflow(db, KEY, {"stages": [_stage("Check", cfg={"user_ids": [team["a"].id]})], "is_active": True}, team["admin"])
    db.commit()
    req = engine.submit(db, KEY, entity_id=11, requester=team["req"], title="PT doc 11", reference="PT-11")
    db.commit()
    step = req.steps[0]
    url = f"/api/v1/approvals/requests/{req.id}/steps/{step.id}/reassign"
    r = client.post(url, headers=_h(team["editor"]), json={"to_user_id": team["editor"].id, "reason": "pt"})
    assert r.status_code == 403
    r2 = client.post(url, headers=_h(team["admin"]), json={"to_user_id": team["admin"].id, "reason": "pt"})
    assert r2.status_code == 422
    # An admin is not an approver by being admin (owner rule 2026-11-04).
    r3 = client.post(f"/api/v1/approvals/requests/{req.id}/decide", headers=_h(team["admin"]), json={"decision": "approve"})
    assert r3.status_code == 403


def test_cannot_make_self_delegate_of_someone_else(client, team):
    ed = team["editor"]
    r = client.post("/api/v1/organization/delegations", headers=_h(ed), json={
        "delegator_id": team["a"].id, "delegate_id": ed.id, "start_date": "2026-12-08", "end_date": "2026-12-20"})
    assert r.status_code == 403


# ── Open findings ────────────────────────────────────────────────────────

@pytest.mark.xfail(strict=True, reason="PT-ADM-01: self-approver guard ignores escalation rules (director / partner / "
                                       "department_head / approver_manager) - editor becomes escalation approver")
def test_pt_adm_01_editor_becomes_escalation_approver_via_director_rule(client, db, team):
    ed = team["editor"]
    ed.is_director = True  # "Senior manager" flag; the same editor is refused for approver_rule 'director'
    db.commit()
    r = client.put(f"{WF}/{KEY}", headers=_h(ed), json={"stages": [_stage(
        "Check", cfg={"user_ids": [team["a"].id, team["b"].id]}, escalate_after_hours=1, escalation_rule="director")]})
    if r.status_code == 200:
        # Evidence: once the step is overdue the editor is an escalation approver and decides it.
        req = engine.submit(db, KEY, entity_id=31, requester=team["req"], title="PT doc 31", reference="PT-31")
        db.commit()
        for s in req.steps:
            s.due_at = s.due_at - timedelta(hours=5)
        db.commit()
        engine.escalate_overdue(db)
        db.commit()
        assert ed.id in set(req.steps[0].escalated_to_ids or [])
        engine.decide(db, req.id, ed, "approve", "pt evidence")
        db.commit()
        assert req.status == "approved"
    assert r.status_code == 422, f"saved: {r.status_code}"


@pytest.mark.xfail(strict=True, reason="PT-ADM-01: self-approver guard ignores the department_head / plant_head / "
                                       "reporting_manager approver rules")
def test_pt_adm_01_department_head_editor_routes_stage_to_self(client, db, team):
    ed, req = team["editor"], team["req"]
    dept = Department(name="PT Quality", code="PT-QUAL", head_user_id=ed.id)
    db.add(dept)
    db.commit()
    req.department_id, req.department = dept.id, dept.name
    ed.is_department_head = True  # same person is refused for user_flag is_department_head
    db.commit()
    r = client.put(f"{WF}/{KEY}", headers=_h(ed), json={"stages": [_stage("Head", "department_head")]})
    if r.status_code == 200:
        # Evidence: the editor is now the approver of every document of their department's members.
        doc = engine.submit(db, KEY, entity_id=41, requester=req, title="PT doc 41", reference="PT-41")
        db.commit()
        assert [s.approver_id for s in doc.steps] == [ed.id]
    assert r.status_code == 422, f"saved: {r.status_code}"


@pytest.mark.xfail(strict=True, reason="PT-ADM-02: non-admin editor switches approval off in effect with a never-true "
                                       "stage condition (documents auto-approve); only a warning")
def test_pt_adm_02_never_true_condition_auto_approves(client, db, team):
    ed = team["editor"]
    never = [{"field": "amount", "op": "gt", "value": "999999999999"}]
    r = client.put(f"{WF}/{KEY}", headers=_h(ed), json={"stages": [_stage(
        "Check", cfg={"user_ids": [team["a"].id, team["b"].id]}, conditions=never)]})
    if r.status_code == 200:
        req = engine.submit(db, KEY, entity_id=21, requester=team["req"], title="PT doc 21", reference="PT-21", amount=50000)
        db.commit()
        # Evidence: the request is approved at submit time with no approver at all.
        assert req.status == "approved" and not req.steps
    assert r.status_code in (403, 422), "a non-admin saved a workflow under which no document ever needs approval"


# ── guard rails (lead stop condition, PT-2026-12-08-1): no network, no write outside the in-memory DB ──
@pytest.fixture(autouse=True)
def _pt_local_db_guard(monkeypatch, db):
    """basis_log (403 / 500 log) and the Idempotency-Key middleware open their own
    session; conftest does not redirect them, so point both at this test's in-memory
    database and make any use of the configured (real) DATABASE_URL fail loudly."""
    import httpx
    from sqlalchemy.orm import sessionmaker

    import app.db.session as real_session
    from app.middleware import idempotency
    from app.modules.main.services import basis_log

    def refuse(*_a, **_k):
        raise RuntimeError("PT tests must not open network connections")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", refuse)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", refuse)
    factory = sessionmaker(bind=db.get_bind(), autoflush=False)
    monkeypatch.setattr(basis_log, "SESSION_FACTORY", factory)
    monkeypatch.setattr(idempotency, "session_factory", factory)

    def no_real_db(*_a, **_k):
        raise RuntimeError("PT tests must not open the configured (real) database")

    monkeypatch.setattr(real_session, "SessionLocal", no_real_db)
    yield
