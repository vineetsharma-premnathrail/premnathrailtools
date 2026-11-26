"""Security phase 2 (2026-11-25), Organization: nobody may give themselves power
through department / plant / workflow editing.

AZA-1  a Department / Branches 'Edit' holder cannot name themselves head, nor make
       themselves anyone's reporting manager, nor change their own reporting line.
AZA-2  plant user assignments cannot be added / changed / removed for oneself.
AZC-4  a workflow stage using a role / permission rule the editor alone satisfies
       is refused at save time.
Admins keep full power in all three."""
from app.modules.main.models.role import Role
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.branch_user_assignment import BranchUserAssignment
from app.modules.organization.models.department import Department
from app.modules.organization.services import approval_engine as engine
from app.tests.test_approval_save_guards import KEY, WF, _h, _stage, _user
from app.tests.test_cov_org_structure import ORG, admin, auth, make_user  # noqa: F401 (fixture)

DEPT_EDIT = ["organization:department:view", "organization:department:edit"]
BRANCH_EDIT = ["organization:branches:view", "organization:branches:edit"]


def _editor(db, email, grants):
    u = make_user(db, email, apps=("erp",))
    u.granular_permissions = list(grants)
    db.commit()
    db.refresh(u)
    return u


# ── AZA-1: department ────────────────────────────────────────────────────

def _dept_with(client, db, admin, *members):  # noqa: F811
    d = client.post(f"{ORG}/departments", json={"name": "Assembly"}, headers=auth(admin)).json()
    for u in members:
        assert client.post(f"{ORG}/departments/{d['id']}/members", json={"user_id": u.id}, headers=auth(admin)).status_code == 201
    return d


def test_non_admin_cannot_name_self_department_head(client, db, admin):  # noqa: F811
    me = _editor(db, "p2.me@premnathrail.com", DEPT_EDIT)
    d = _dept_with(client, db, admin, me)
    r = client.patch(f"{ORG}/departments/{d['id']}", json={"head_user_id": me.id}, headers=auth(me))
    assert r.status_code == 403 and "head of a department" in r.json()["detail"]
    r = client.patch(f"{ORG}/departments/{d['id']}", json={"additional_head_user_ids": [me.id]}, headers=auth(me))
    assert r.status_code == 403
    db.expire_all()
    dept = db.get(Department, d["id"])
    assert dept.head_user_id is None and not dept.additional_head_user_ids
    # Creating a department with yourself as head is refused too.
    r = client.post(f"{ORG}/departments", json={"name": "Paint", "head_user_id": me.id}, headers=auth(me))
    assert r.status_code == 403


def test_non_admin_may_name_someone_else_head_and_admin_may_name_self(client, db, admin):  # noqa: F811
    me = _editor(db, "p2.me2@premnathrail.com", DEPT_EDIT)
    other = make_user(db, "p2.other@premnathrail.com")
    d = _dept_with(client, db, admin, me, other)
    assert client.patch(f"{ORG}/departments/{d['id']}", json={"head_user_id": other.id}, headers=auth(me)).status_code == 200
    # Unrelated edit while already head is not blocked (nothing newly granted).
    assert client.patch(f"{ORG}/departments/{d['id']}", json={"head_user_id": other.id, "name": "Assembly 2"}, headers=auth(me)).status_code == 200
    assert client.patch(f"{ORG}/departments/{d['id']}", json={"head_user_id": admin.id}, headers=auth(admin)).status_code == 200


def test_non_admin_cannot_become_anyones_manager_or_change_own_manager(client, db, admin):  # noqa: F811
    me = _editor(db, "p2.me3@premnathrail.com", DEPT_EDIT)
    partner = make_user(db, "p2.partner@premnathrail.com")
    partner.is_partner = True
    db.commit()
    boss = make_user(db, "p2.boss@premnathrail.com")
    d = _dept_with(client, db, admin, me, partner, boss)
    url = f"{ORG}/departments/{d['id']}/members"
    r = client.put(f"{url}/{partner.id}/manager", json={"reporting_manager_id": me.id}, headers=auth(me))
    assert r.status_code == 403 and "reporting manager" in r.json()["detail"]
    r = client.put(f"{url}/{me.id}/manager", json={"reporting_manager_id": boss.id}, headers=auth(me))
    assert r.status_code == 403 and "who you report to" in r.json()["detail"]
    db.expire_all()
    assert db.get(User, partner.id).reporting_manager_id is None and db.get(User, me.id).reporting_manager_id is None
    # Naming a third person as someone's manager is still allowed.
    assert client.put(f"{url}/{partner.id}/manager", json={"reporting_manager_id": boss.id}, headers=auth(me)).status_code == 200
    # Admin keeps full power, including over themselves being a manager.
    assert client.put(f"{url}/{partner.id}/manager", json={"reporting_manager_id": admin.id}, headers=auth(admin)).status_code == 200


def test_department_edit_still_needs_permission(client, db, admin):  # noqa: F811
    plain = make_user(db, "p2.plain@premnathrail.com", apps=("erp",))
    d = _dept_with(client, db, admin)
    assert client.patch(f"{ORG}/departments/{d['id']}", json={"head_user_id": plain.id}, headers=auth(plain)).status_code == 403


# ── AZA-1 / AZA-2: plant ─────────────────────────────────────────────────

def test_non_admin_cannot_name_self_plant_head_or_manager(client, db, admin):  # noqa: F811
    me = _editor(db, "p2.me4@premnathrail.com", BRANCH_EDIT)
    other = make_user(db, "p2.other2@premnathrail.com")
    b = client.post(f"{ORG}/branches", json={"code": "P2A", "name": "Plant A"}, headers=auth(admin)).json()
    r = client.patch(f"{ORG}/branches/{b['id']}", json={"head_user_id": me.id}, headers=auth(me))
    assert r.status_code == 403 and "plant head" in r.json()["detail"]
    r = client.patch(f"{ORG}/branches/{b['id']}", json={"manager_user_id": me.id}, headers=auth(me))
    assert r.status_code == 403 and "plant manager" in r.json()["detail"]
    r = client.post(f"{ORG}/branches", json={"code": "P2B", "name": "Plant B", "head_user_id": me.id}, headers=auth(me))
    assert r.status_code == 403
    db.expire_all()
    assert db.get(Branch, b["id"]).head_user_id is None
    assert client.patch(f"{ORG}/branches/{b['id']}", json={"head_user_id": other.id}, headers=auth(me)).status_code == 200
    assert client.patch(f"{ORG}/branches/{b['id']}", json={"head_user_id": admin.id}, headers=auth(admin)).status_code == 200


def test_non_admin_cannot_assign_self_to_a_plant(client, db, admin):  # noqa: F811
    me = _editor(db, "p2.me5@premnathrail.com", BRANCH_EDIT)
    other = make_user(db, "p2.other3@premnathrail.com")
    b = client.post(f"{ORG}/branches", json={"code": "P2C", "name": "Plant C"}, headers=auth(admin)).json()
    url = f"{ORG}/branches/{b['id']}/user-assignments"
    r = client.post(url, json={"user_id": me.id}, headers=auth(me))
    assert r.status_code == 403 and "own plant assignments" in r.json()["detail"]
    assert db.query(BranchUserAssignment).filter(BranchUserAssignment.user_id == me.id).count() == 0
    # Assigning someone else works; so does an admin assigning the editor.
    ok = client.post(url, json={"user_id": other.id}, headers=auth(me))
    assert ok.status_code == 200, ok.text
    mine = client.post(url, json={"user_id": me.id}, headers=auth(admin))
    assert mine.status_code == 200, mine.text
    # Own assignment cannot be edited or removed by the non-admin, and another row cannot be repointed to self.
    assert client.patch(f"{url}/{mine.json()['id']}", json={"access_level": "all"}, headers=auth(me)).status_code == 403
    assert client.delete(f"{url}/{mine.json()['id']}", headers=auth(me)).status_code == 403
    assert client.patch(f"{url}/{ok.json()['id']}", json={"user_id": me.id}, headers=auth(me)).status_code == 403


# ── AZC-4: workflow stage satisfied only by the editor ───────────────────

def _perm_stage(perm):
    return _stage("Quality check", [], approver_rule="permission", rule_config={"permission": perm})


def _wf_editor(db, grants=()):
    return _user(db, "p2.wfeditor@premnathrail.com",
                 grants=["organization:workflows:view", "organization:workflows:edit", *grants])


def test_editor_cannot_become_approver_through_permission_rule(client, db):
    perm = "quality:ncr:approve"
    editor = _wf_editor(db, [perm])
    other = _user(db, "p2.wfother@premnathrail.com")
    payload = {"stages": [_perm_stage(perm)], "is_active": True}
    out = engine.check_workflow(db, KEY, payload, editor)
    hit = [i for i in out["issues"] if i["blocking"] and "become an approver of this stage" in i["message"]]
    assert hit and hit[0]["stage"] == 0
    r = client.put(f"{WF}/{KEY}", headers=_h(editor), json=payload)
    assert r.status_code == 422 and "become an approver of this stage" in r.json()["detail"]
    # A stage the editor does not satisfy is fine.
    other_payload = {"stages": [_stage("Partner", [other.id], approver_rule="partner", rule_config={})], "is_active": True}
    assert not [i for i in engine.check_workflow(db, KEY, other_payload, editor)["issues"] if "role or permission" in i["message"]]


def test_editor_cannot_become_approver_through_role_or_plus_permission(client, db):
    editor = _wf_editor(db)
    role = Role(name="P2 Approvers", is_active=True)
    db.add(role)
    db.commit()
    editor.roles.append(role)
    editor.granular_permissions = [*(editor.granular_permissions or []), "quality:ncr:reject"]
    db.commit()
    role_stage = _stage("By role", [], approver_rule="role", rule_config={"role_id": role.id})
    out = engine.check_workflow(db, KEY, {"stages": [role_stage], "is_active": True}, editor)
    assert [i for i in out["issues"] if i["blocking"] and "become an approver of this stage" in i["message"]]
    plus_stage = _stage("Partner plus", [], approver_rule="partner", rule_config={"plus_permission": "quality:ncr:reject"})
    out = engine.check_workflow(db, KEY, {"stages": [plus_stage], "is_active": True}, editor)
    assert [i for i in out["issues"] if i["blocking"] and "become an approver of this stage" in i["message"]]


def test_admin_editor_is_not_blocked_by_role_permission_check(db):
    admin_user = _user(db, "p2.wfadmin@premnathrail.com", role="admin")
    stage = _perm_stage("quality:ncr:approve")
    out = engine.check_workflow(db, KEY, {"stages": [stage], "is_active": True}, admin_user)
    assert not [i for i in out["issues"] if "become an approver of this stage" in i["message"]]


def test_reset_refused_when_default_stage_would_make_editor_approver(client, db):
    key = "test.p2_reset"
    perm = "quality:ncr:approve"
    engine.register_transaction(engine.TransactionType(
        key=key, module_key="quality", subtab_key="ncr", label="Test p2 reset", entity_type="test_p2_reset",
        url="/dashboard/quality/ncr/{id}",
        default_stages=[engine.StageDef("Check", "permission", {"permission": perm})],
    ))
    editor = _user(db, "p2.reseteditor@premnathrail.com",
                   grants=["organization:workflows:view", "organization:workflows:edit", perm])
    boss = _user(db, "p2.resetadmin@premnathrail.com", role="admin")
    # An admin customises the workflow first (a Partner stage); resetting would hand the editor the default stage.
    other = _user(db, "p2.resetother@premnathrail.com", grants=[perm])
    custom = {"stages": [_stage("Named", [other.id])], "is_active": True}
    r = client.put(f"{WF}/{key}", headers=_h(boss), json=custom)
    assert r.status_code == 200, r.text
    r = client.post(f"{WF}/{key}/reset", headers=_h(editor))
    assert r.status_code == 422 and "Not reset" in r.json()["detail"] and "become an approver of this stage" in r.json()["detail"]
    # An admin can still reset.
    assert client.post(f"{WF}/{key}/reset", headers=_h(boss)).status_code == 200


# ── M-1: department add / remove member ──────────────────────────────────

def test_non_admin_cannot_add_or_remove_self_in_department(client, db, admin):  # noqa: F811
    me = _editor(db, "p2.me6@premnathrail.com", DEPT_EDIT)
    d = _dept_with(client, db, admin, me)
    other_d = client.post(f"{ORG}/departments", json={"name": "Elsewhere"}, headers=auth(admin)).json()
    r = client.post(f"{ORG}/departments/{other_d['id']}/members", json={"user_id": me.id}, headers=auth(me))
    assert r.status_code == 403 and "move yourself" in r.json()["detail"]
    r = client.delete(f"{ORG}/departments/{d['id']}/members/{me.id}", headers=auth(me))
    assert r.status_code == 403 and "remove yourself" in r.json()["detail"]
    db.expire_all()
    assert db.get(User, me.id).department_id == d["id"]
    # Admin may still do both.
    assert client.post(f"{ORG}/departments/{other_d['id']}/members", json={"user_id": admin.id}, headers=auth(admin)).status_code == 201


def test_department_head_cannot_pull_people_into_own_department(client, db, admin):  # noqa: F811
    head = _editor(db, "p2.head@premnathrail.com", DEPT_EDIT)
    other = make_user(db, "p2.pulled@premnathrail.com")
    d = _dept_with(client, db, admin, head)
    assert client.patch(f"{ORG}/departments/{d['id']}", json={"head_user_id": head.id}, headers=auth(admin)).status_code == 200
    r = client.post(f"{ORG}/departments/{d['id']}/members", json={"user_id": other.id}, headers=auth(head))
    assert r.status_code == 403 and "department head approver" in r.json()["detail"]
    db.expire_all()
    assert db.get(User, other.id).department_id is None
    # Admin can add; a non-head editor can add to a department they do not head.
    assert client.post(f"{ORG}/departments/{d['id']}/members", json={"user_id": other.id}, headers=auth(admin)).status_code == 201
    third = make_user(db, "p2.third@premnathrail.com")
    d2 = client.post(f"{ORG}/departments", json={"name": "Stores"}, headers=auth(admin)).json()
    assert client.post(f"{ORG}/departments/{d2['id']}/members", json={"user_id": third.id}, headers=auth(head)).status_code == 201


# ── L-2: Partner / Director / flag rules and conditions ──────────────────

def test_partner_director_flag_editor_cannot_newly_become_approver(db):
    editor = _wf_editor(db)
    editor.is_partner = True
    editor.is_director = True
    db.commit()
    blocked = "become an approver of this stage"
    for st in (_stage("Directors", [], approver_rule="director", rule_config={}),
               _stage("Flag", [], approver_rule="user_flag", rule_config={"flag": "is_director"}),
               _stage("Flag2", [], approver_rule="user_flag", rule_config={"flag": "is_partner"})):
        out = engine.check_workflow(db, KEY, {"stages": [st], "is_active": True}, editor)
        assert [i for i in out["issues"] if i["blocking"] and blocked in i["message"]], st["approver_rule"]
    # The test type's saved (default) stage is a Partner stage the editor already satisfies:
    # re-saving it unchanged is fine, but the same rule under a different condition is a new stage.
    saved = [s for s in engine.ensure_workflow(db, KEY).stages if s.approver_rule == "partner"][0]
    same = {"approver_rule": "partner", "rule_config": saved.rule_config or {}, "conditions": saved.conditions or []}
    assert engine.newly_approver_via_rule(db, KEY, {"stages": [same]}, editor) == []
    changed = {**same, "conditions": [{"field": "amount", "op": "gt", "value": 5}]}
    assert engine.newly_approver_via_rule(db, KEY, {"stages": [changed]}, editor) == [0]
    # Admins are skipped, as before.
    boss = _user(db, "p2.wfadmin2@premnathrail.com", role="admin")
    boss.is_partner = True
    db.commit()
    assert engine.newly_approver_via_rule(db, KEY, {"stages": [changed]}, boss) == []


def test_removing_a_condition_counts_as_a_change(db, monkeypatch):
    from types import SimpleNamespace

    perm = "quality:ncr:approve"
    editor = _wf_editor(db, [perm])
    cond = [{"field": "amount", "op": "gt", "value": 1000}]
    saved_stage = {"approver_rule": "permission", "rule_config": {"permission": perm}, "conditions": cond}
    assert engine._stage_signature(saved_stage) != engine._stage_signature({**saved_stage, "conditions": []})
    monkeypatch.setattr(engine, "ensure_workflow", lambda db_, key_: SimpleNamespace(stages=[SimpleNamespace(**saved_stage)]))
    # The same conditional stage re-saved is fine; the same stage with its condition removed is a change.
    assert engine.newly_approver_via_rule(db, KEY, {"stages": [saved_stage]}, editor) == []
    assert engine.newly_approver_via_rule(db, KEY, {"stages": [{**saved_stage, "conditions": []}]}, editor) == [0]
