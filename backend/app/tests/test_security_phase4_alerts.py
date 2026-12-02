"""Security fixes 2026-11-25/26, phase 4 - alerts to the portal admin and the Partners, and one small fix.

ALERT-1  role created / edited / copied / deleted, holders changed, data access widened  -> admin + Partners
ALERT-2  a person's roles, extra permissions, personal data access, plants, approval flags -> admin + Partners
ALERT-3  vendor bank details entered / change asked / approved / rejected (never the account number)
ALERT-4  department head, reporting manager, plant head / manager, plant user assignment
ALERT-5  approval workflow saved with stages removed or switched off, or reset
ECN      the person who raised the change cannot mark it implemented (another Design head must)
A failed alert never fails the user's action; Teams is used as well as the bell by default.
"""
# ruff: noqa: F811 - fixtures imported from other test modules are used as arguments
import pytest

from app.core.events import security_alerts as sa
from app.modules.main.models.notification import Notification
from app.modules.main.models.role import Role
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.tests.test_accounts_finance import books  # noqa: F401 - fixture used by `fi`
from app.tests.test_accounts_payment_differences import fi, partner, _h  # noqa: F401 - fixtures
from app.tests.test_cov_design_changes import team  # noqa: F401 - a fixture
from app.tests.test_cov_design_support import API, auth, fake_sharepoint, make_user, released_doc, set_team  # noqa: F401
from app.tests.test_security_phase3_finance import LIVE, NEW_ACCOUNT, VURL, _change, _decide_bank, _vendor_with_bank

ROLES = "/api/v1/roles"
USERS = "/api/v1/users"
DEPTS = "/api/v1/organization/departments"
BRANCHES = "/api/v1/organization/branches"
WFS = "/api/v1/organization/workflows"


def _mk(db, email, **kw):
    u = User(email=email, name=email.split("@")[0], role=kw.pop("role", "user"), is_active=kw.pop("is_active", True),
             assigned_apps=kw.pop("assigned_apps", []), **kw)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture
def seats(db):
    """The portal admin, two active Partners, an inactive Partner and an ordinary user."""
    return {
        "admin": _mk(db, "sec.admin@premnathrail.com", role="admin"),
        "p1": _mk(db, "sec.partner1@premnathrail.com", is_partner=True),
        "p2": _mk(db, "sec.partner2@premnathrail.com", is_partner=True),
        "gone": _mk(db, "sec.gone@premnathrail.com", is_partner=True, is_active=False),
        "plain": _mk(db, "sec.plain@premnathrail.com"),
    }


@pytest.fixture
def teams_calls(monkeypatch):
    calls: list[tuple[int, str]] = []
    monkeypatch.setattr("app.utils.notifications._notify_teams", lambda user, title, message: calls.append((user.id, title)))
    return calls


def _alerts(db, type_=None):
    q = db.query(Notification).filter(Notification.entity_type == "security_alert")
    if type_:
        q = q.filter(Notification.notification_type == type_)
    db.expire_all()
    return q.order_by(Notification.id).all()


def _got(db, type_, *users):
    """Every one of `users` has exactly the alerts of this type; returns the rows."""
    rows = _alerts(db, type_)
    assert {r.user_id for r in rows} == {u.id for u in users}, [r.user_id for r in rows]
    return rows


# ── the helper ────────────────────────────────────────────────────────────

def test_alert_goes_to_admin_and_active_partners_on_bell_and_teams(db, seats, teams_calls):
    n = sa.alert_security(db, sa.ROLE_CHANGE, "Role 'X' changed", "Asha changed role 'X'.", link="/dashboard/organization/roles",
                          actor=seats["p1"])
    assert n == 3
    rows = _got(db, sa.ROLE_CHANGE, seats["admin"], seats["p1"], seats["p2"])  # the acting Partner is told too
    assert "Done by sec.partner1." in rows[0].message and "/dashboard/organization/roles" in rows[0].message
    assert {uid for uid, _ in teams_calls} == {seats["admin"].id, seats["p1"].id, seats["p2"].id}
    assert seats["gone"].id not in {r.user_id for r in rows} and seats["plain"].id not in {r.user_id for r in rows}


def test_admin_who_is_also_a_partner_is_told_once(db, seats):
    seats["admin"].is_partner = True
    db.commit()
    assert sa.alert_security(db, sa.ORG_CHANGE, "T", "B") == 3
    assert len(_alerts(db, sa.ORG_CHANGE)) == 3


def test_channels_default_to_bell_and_teams_and_follow_role_settings():
    from app.core.notification_events import direct_spec

    for t in (sa.ROLE_CHANGE, sa.USER_ACCESS, sa.VENDOR_BANK, sa.ORG_CHANGE, sa.WORKFLOW_CHANGE):
        key, spec = direct_spec(t)
        assert spec["default_channels"] == ["bell", "teams"] and spec["audience"] == "direct" and spec["kind"] == "security"
        assert len(t) <= 50 and not t.endswith(("_created", "_updated", "_deleted"))


def test_long_digit_runs_are_masked_in_title_and_body(db, seats):
    sa.alert_security(db, sa.VENDOR_BANK, "Bank 123456789012 changed", "New account 999988887777 for Pune Steels.")
    row = _alerts(db, sa.VENDOR_BANK)[0]
    assert "123456789012" not in row.title and "999988887777" not in row.message
    assert "****9012" in row.title and "****7777" in row.message


def test_notify_failure_never_raises(db, seats, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("teams is down")

    monkeypatch.setattr("app.utils.notifications.notify_user", boom)
    assert sa.alert_security(db, sa.ROLE_CHANGE, "T", "B") == 0  # swallowed, logged
    assert db.query(User).count() == 5  # the session is still usable


def test_unregistered_type_is_refused_without_raising(db, seats):
    assert sa.alert_security(db, "security_made_up", "T", "B") == 0
    assert _alerts(db) == []


# ── roles and users ───────────────────────────────────────────────────────

def test_role_created_edited_copied_deleted_and_holders(client, db, seats, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.DEFAULT_DATA_SCOPE", "assigned")  # what an unset module gets
    admin = seats["admin"]
    r = client.post(ROLES, headers=_h(admin), json={"name": "Store Lead", "permissions": []})
    assert r.status_code == 200, r.text
    role_id = r.json()["id"]
    _got(db, sa.ROLE_CHANGE, admin, seats["p1"], seats["p2"])
    assert "created the role 'Store Lead'" in _alerts(db, sa.ROLE_CHANGE)[0].message

    db.query(Notification).delete()
    db.commit()
    body = {"name": "Store Lead", "permissions": [], "data_scopes": {"store": "organization"}}
    r = client.patch(f"{ROLES}/{role_id}", headers=_h(admin), json=body)
    assert r.status_code == 200, r.text
    rows = _alerts(db, sa.ROLE_CHANGE)
    assert len(rows) == 3 and "data access WIDENED" in rows[0].message and "Entire organization" in rows[0].message

    db.query(Notification).delete()
    db.commit()
    again = client.patch(f"{ROLES}/{role_id}", headers=_h(admin), json=body)  # nothing changed -> no alert
    assert again.status_code == 200 and _alerts(db, sa.ROLE_CHANGE) == []

    r = client.post(f"{ROLES}/{role_id}/copy", headers=_h(admin), json={"name": "Store Lead 2"})
    assert r.status_code == 200, r.text
    assert "as a copy of 'Store Lead'" in _alerts(db, sa.ROLE_CHANGE)[0].message

    db.query(Notification).delete()
    db.commit()
    r = client.put(f"{ROLES}/{role_id}/users", headers=_h(admin), json={"user_ids": [seats["plain"].id]})
    assert r.status_code == 200, r.text
    rows = [x for x in _alerts(db, sa.ROLE_CHANGE)]
    assert len(rows) == 3 and "added sec.plain" in rows[0].message

    db.query(Notification).delete()
    db.commit()
    client.put(f"{ROLES}/{role_id}/users", headers=_h(admin), json={"user_ids": []})
    assert client.delete(f"{ROLES}/{role_id}", headers=_h(admin)).status_code == 200
    msgs = " | ".join(x.message for x in _alerts(db, sa.ROLE_CHANGE))
    assert "changed who holds the role 'Store Lead'" in msgs and "deleted the role 'Store Lead'" in msgs


def test_role_change_without_permission_is_refused_and_not_alerted(client, db, seats):
    r = client.post(ROLES, headers=_h(seats["plain"]), json={"name": "Sneaky", "permissions": []})
    assert r.status_code == 403
    assert _alerts(db) == []


def test_role_action_still_succeeds_when_the_alert_fails(client, db, seats, monkeypatch):
    monkeypatch.setattr("app.utils.notifications.notify_user", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    r = client.post(ROLES, headers=_h(seats["admin"]), json={"name": "Quiet Role", "permissions": []})
    assert r.status_code == 200 and db.query(Role).filter(Role.name == "Quiet Role").count() == 1


def test_user_roles_and_personal_data_access_alert(client, db, seats, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.DEFAULT_DATA_SCOPE", "assigned")
    admin, plain = seats["admin"], seats["plain"]
    role = Role(name="Buyer", permissions=[], created_by_id=admin.id)
    db.add(role)
    db.commit()
    r = client.put(f"{USERS}/{plain.id}/roles", headers=_h(admin), json={"role_ids": [role.id]})
    assert r.status_code == 200, r.text
    rows = _got(db, sa.USER_ACCESS, admin, seats["p1"], seats["p2"])
    assert "Roles of sec.plain changed" in rows[0].title and "Buyer" in rows[0].message

    db.query(Notification).delete()
    db.commit()
    r = client.put(f"{USERS}/{plain.id}/data-scopes", headers=_h(admin), json={"overrides": {"store": "organization"}})
    assert r.status_code == 200, r.text
    rows = _alerts(db, sa.USER_ACCESS)
    assert len(rows) == 3 and "WIDENED" in rows[0].message

    db.query(Notification).delete()
    db.commit()
    r = client.patch(f"{USERS}/{plain.id}", headers=_h(admin), json={"is_plant_head": True})
    assert r.status_code == 200, r.text
    assert "plant head ON" in _alerts(db, sa.USER_ACCESS)[0].message

    db.query(Notification).delete()
    db.commit()
    r = client.patch(f"{USERS}/{plain.id}", headers=_h(admin), json={"name": "Plain Person"})  # not a power change
    assert r.status_code == 200 and _alerts(db, sa.USER_ACCESS) == []


def test_user_role_change_by_a_user_without_the_grant_is_refused(client, db, seats):
    r = client.put(f"{USERS}/{seats['p1'].id}/roles", headers=_h(seats["plain"]), json={"role_ids": []})
    assert r.status_code == 403 and _alerts(db) == []


# ── vendor bank details ───────────────────────────────────────────────────

def test_vendor_bank_request_approve_reject_alert_without_numbers(fi, partner, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    admin = _mk(db, "sec.admin@premnathrail.com", role="admin")
    r = _change(client, fi["checker"], v)
    assert r.status_code == 200, r.text
    rows = _got(db, sa.VENDOR_BANK, admin, partner)
    assert "Bank change asked" in rows[0].title and "account number" in rows[0].message
    assert rows[0].message.startswith("Checker asked")  # the actor is named once

    ok = _decide_bank(client, fi["maker"], v, "approve")
    assert ok.status_code == 200, ok.text
    assert any("approved the change" in x.message for x in _alerts(db, sa.VENDOR_BANK))

    _change(client, fi["checker"], v, bank_account_no="555566667777")
    rej = _decide_bank(client, fi["maker"], v, "reject", reason="Letter says a different bank")
    assert rej.status_code == 200, rej.text
    texts = " | ".join(x.title + " " + x.message for x in _alerts(db, sa.VENDOR_BANK))
    assert "rejected the bank-detail change" in texts
    for number in (LIVE[1], NEW_ACCOUNT, "555566667777", "a different bank"):
        assert number not in texts, f"'{number}' must not be in an alert"


def test_first_vendor_bank_entry_alerts_and_refused_approval_does_not(fi, partner, client):
    db, v = fi["db"], fi["v_local"]
    admin = _mk(db, "sec.admin@premnathrail.com", role="admin")
    r = client.patch(f"{VURL}/{v.id}", headers=_h(fi["checker"]),
                     json={"bank_name": "HDFC Bank", "bank_account_no": NEW_ACCOUNT, "ifsc_code": "HDFC0000123",
                           "account_holder_name": "Pune Steels"})
    assert r.status_code == 200, r.text
    rows = _got(db, sa.VENDOR_BANK, admin, partner)
    assert "first bank details" in rows[0].message and NEW_ACCOUNT not in rows[0].message

    db.query(Notification).delete()
    db.commit()
    _change(client, fi["checker"], v, bank_account_no="555566667777")
    db.query(Notification).delete()
    db.commit()
    own = _decide_bank(client, fi["checker"], v, "approve")  # four-eyes: refused, so nobody is alerted
    assert own.status_code == 403 and _alerts(db) == []


# ── departments, plants, assignments ──────────────────────────────────────

def test_department_heads_and_reporting_manager_alert(client, db, seats):
    admin, plain = seats["admin"], seats["plain"]
    boss = _mk(db, "sec.boss@premnathrail.com")
    r = client.post(DEPTS, headers=_h(admin), json={"name": "Stores", "head_user_id": plain.id})
    assert r.status_code == 200, r.text
    dept_id = r.json()["id"]
    _got(db, sa.ORG_CHANGE, admin, seats["p1"], seats["p2"])

    db.query(Notification).delete()
    db.commit()
    r = client.patch(f"{DEPTS}/{dept_id}", headers=_h(admin), json={"head_user_id": boss.id})
    assert r.status_code == 200, r.text
    msg = _alerts(db, sa.ORG_CHANGE)[0].message
    assert "sec.boss" in msg and "was: sec.plain" in msg

    db.query(Notification).delete()
    db.commit()
    r = client.patch(f"{DEPTS}/{dept_id}", headers=_h(admin), json={"name": "Stores & Spares"})  # no head change
    assert r.status_code == 200 and _alerts(db, sa.ORG_CHANGE) == []

    r = client.post(f"{DEPTS}/{dept_id}/members", headers=_h(admin), json={"user_id": seats["p1"].id})
    assert r.status_code == 201, r.text
    db.query(Notification).delete()
    db.commit()
    r = client.put(f"{DEPTS}/{dept_id}/members/{seats['p1'].id}/manager", headers=_h(admin),
                   json={"reporting_manager_id": boss.id})
    assert r.status_code == 200, r.text
    rows = _alerts(db, sa.ORG_CHANGE)
    assert len(rows) == 3 and "reports to" in rows[0].message and "sec.boss" in rows[0].message


def test_department_change_without_permission_is_refused(client, db, seats):
    r = client.post(DEPTS, headers=_h(seats["plain"]), json={"name": "Sneaky", "head_user_id": seats["plain"].id})
    assert r.status_code == 403 and _alerts(db) == []


def test_plant_head_manager_and_user_assignment_alert(client, db, seats):
    admin, plain = seats["admin"], seats["plain"]
    r = client.post(BRANCHES, headers=_h(admin), json={"name": "Pune Plant", "code": "PUN", "head_user_id": plain.id})
    assert r.status_code == 201, r.text
    bid = r.json()["id"]
    assert "plant head sec.plain" in _alerts(db, sa.ORG_CHANGE)[0].message

    db.query(Notification).delete()
    db.commit()
    r = client.patch(f"{BRANCHES}/{bid}", headers=_h(admin), json={"manager_user_id": seats["p1"].id})
    assert r.status_code == 200, r.text
    rows = _got(db, sa.ORG_CHANGE, admin, seats["p1"], seats["p2"])
    assert "plant manager sec.partner1 (was: nobody)" in rows[0].message

    db.query(Notification).delete()
    db.commit()
    r = client.patch(f"{BRANCHES}/{bid}", headers=_h(admin), json={"description": "Main plant"})  # no head change
    assert r.status_code == 200 and _alerts(db, sa.ORG_CHANGE) == []

    r = client.post(f"{BRANCHES}/{bid}/user-assignments", headers=_h(admin), json={"user_id": plain.id})
    assert r.status_code == 200, r.text
    assert "assigned sec.plain" in _alerts(db, sa.ORG_CHANGE)[0].message
    aid = r.json()["id"]

    db.query(Notification).delete()
    db.commit()
    assert client.delete(f"{BRANCHES}/{bid}/user-assignments/{aid}", headers=_h(admin)).status_code == 200
    assert "removed the assignment of sec.plain" in _alerts(db, sa.ORG_CHANGE)[0].message
    assert db.query(Branch).filter(Branch.id == bid).count() == 1


# ── approval workflows ────────────────────────────────────────────────────

def test_workflow_switched_off_or_reset_alerts(client, db, seats):
    admin, key = seats["admin"], "accounts.payment_voucher"
    r = client.put(f"{WFS}/{key}", headers=_h(admin), json={"stages": [], "is_active": False})
    assert r.status_code == 200, r.text
    rows = _got(db, sa.WORKFLOW_CHANGE, admin, seats["p1"], seats["p2"])
    assert "weakened" in rows[0].title and "switched OFF" in rows[0].message and "stages removed" in rows[0].message

    db.query(Notification).delete()
    db.commit()
    r = client.post(f"{WFS}/{key}/reset", headers=_h(admin))
    assert r.status_code == 200, r.text
    rows = _alerts(db, sa.WORKFLOW_CHANGE)
    assert len(rows) == 3 and "reset the approval workflow" in rows[0].message


def _stage(name, **kw):
    base = {"name": name, "approver_rule": "permission", "rule_config": {"permission": "a:b:approve"}, "approval_mode": "any",
            "conditions": [], "skip_if_no_approver": False, "escalate_after_hours": None, "escalation_rule": None,
            "escalation_config": {}}
    return {**base, **kw}


def _wf(*stages, **kw):
    return {"key": "k", "name": "Voucher", "is_active": True, "allow_self_approval": False, "distinct_approvers": True,
            "require_permission": True, "stages": list(stages), **kw}


def test_workflow_save_that_only_edits_or_adds_stages_is_not_a_weakening(db, seats):
    from app.modules.organization.routes.workflows import _alert_workflow_weakened

    base = _wf(_stage("Finance approver"))
    _alert_workflow_weakened(db, seats["admin"], base, _wf(_stage("Finance approver"), _stage("Partner")))
    _alert_workflow_weakened(db, seats["admin"], base, _wf(_stage("Finance approver")))
    assert _alerts(db, sa.WORKFLOW_CHANGE) == []
    _alert_workflow_weakened(db, seats["admin"], base, {**base, "allow_self_approval": True})
    rows = _alerts(db, sa.WORKFLOW_CHANGE)
    assert len(rows) == 3 and "approve their own documents" in rows[0].message


@pytest.mark.parametrize("change, expect", [
    ({"approver_rule": "partner", "rule_config": {}}, "stage 'Finance approver': approver changed"),
    ({"rule_config": {"permission": "x:y:approve"}}, "approver changed"),
    ({"conditions": [{"field": "amount", "op": "gte", "value": 99999999}]}, "conditions changed (the stage may be skipped)"),
    ({"skip_if_no_approver": True}, "now skipped when nobody can approve"),
    ({"approval_mode": "all"}, "approval mode changed"),
    ({"escalate_after_hours": 1, "escalation_rule": "partner"}, "escalation changed"),
])
def test_workflow_stage_changes_alert(db, seats, change, expect):
    from app.modules.organization.routes.workflows import _alert_workflow_weakened

    _alert_workflow_weakened(db, seats["admin"], _wf(_stage("Finance approver")), _wf(_stage("Finance approver", **change)))
    rows = _alerts(db, sa.WORKFLOW_CHANGE)
    assert len(rows) == 3 and expect in rows[0].message
    assert "99999999" not in rows[0].message  # values are not in the text, only what kind of change


@pytest.mark.parametrize("flag, expect", [("distinct_approvers", "more than one stage"), ("require_permission", "Approve permission")])
def test_workflow_safeguards_switched_off_alert(db, seats, flag, expect):
    from app.modules.organization.routes.workflows import _alert_workflow_weakened

    _alert_workflow_weakened(db, seats["admin"], _wf(_stage("A")), _wf(_stage("A"), **{flag: False}))
    assert expect in _alerts(db, sa.WORKFLOW_CHANGE)[0].message


def test_workflow_save_without_permission_is_refused_and_not_alerted(client, db, seats):
    r = client.put(f"{WFS}/accounts.payment_voucher", headers=_h(seats["plain"]), json={"stages": [], "is_active": False})
    assert r.status_code == 403 and _alerts(db) == []


# ── ECN: the raiser cannot mark it implemented ────────────────────────────

@pytest.fixture
def two_heads(client, team):
    """author designs, checker reviews, approver and other are Design heads; prod is not on the team."""
    set_team(client, team, {"author": "designer", "checker": "reviewer", "approver": "head", "other": "head"})
    return team


@pytest.mark.usefixtures("fake_sharepoint")
def test_ecn_creator_and_ecr_raiser_cannot_mark_it_implemented(client, db, two_heads):
    team = two_heads
    doc = released_doc(client, team)
    # `other` (a Design head) raises the ECR; `approver` decides it and creates the ECN.
    body = {"title": "Hole misaligned", "source": "production", "reason": "Bolt holes 2 mm off",
            "proposed_change": "Move holes", "items": [{"document_id": doc["id"]}]}
    ecr = client.post(f"{API}/change-requests", json=body, headers=auth(team["other"]))
    assert ecr.status_code == 201, ecr.text
    ecr = ecr.json()
    assert client.post(f"{API}/change-requests/{ecr['id']}/impact", headers=auth(team["author"]),
                       json={"impact_summary": "Two frames", "board_member_ids": [team["prod"].id]}).status_code == 200
    assert client.post(f"{API}/change-requests/{ecr['id']}/vote", json={"vote": "approve"}, headers=auth(team["prod"])).status_code == 200
    assert client.post(f"{API}/change-requests/{ecr['id']}/decide", json={"decision": "approved"},
                       headers=auth(team["approver"])).status_code == 200
    r = client.post(f"{API}/change-requests/{ecr['id']}/ecn", json={}, headers=auth(team["approver"]))
    assert r.status_code == 200, r.text
    ecn_id = r.json()["id"]
    url = f"{API}/change-notices/{ecn_id}/implement"

    msg = "You raised this change, so someone else must confirm it is implemented - ask another Design head."
    creator = client.post(url, headers=auth(team["approver"]))
    assert creator.status_code == 403 and creator.json()["detail"] == msg
    raiser = client.post(url, headers=auth(team["other"]))  # raised the source ECR
    assert raiser.status_code == 403 and raiser.json()["detail"] == msg

    # Someone who did not raise it is not stopped by this rule (here the documents are not released yet, so 409).
    third = _mk_head(db, client, team)
    r = client.post(url, headers=auth(third))
    assert r.status_code == 409 and "can't be marked implemented yet" in r.json()["detail"]

    # Admin is not an approver: being admin never lets anyone mark an ECN implemented.
    admin = client.post(url, headers=auth(team["admin"]))
    assert admin.status_code == 403 and "An admin is not an approver" in admin.json()["detail"]

    # The screen follows the rule: no "implement" for the creator or the ECR raiser, yes for another head.
    def actions(who):
        return client.get(f"{API}/change-notices/{ecn_id}", headers=auth(who)).json()["allowed_actions"]
    assert "implement" not in actions(team["approver"]) and "implement" not in actions(team["other"])
    assert "implement" in actions(third) and "implement" not in actions(team["admin"])


def _mk_head(db, client, crew):
    third = make_user(db, "cov.third@premnathrail.com", apps=("design",))
    crew["third"] = third
    set_team(client, crew, {"author": "designer", "checker": "reviewer", "approver": "head", "other": "head", "third": "head"})
    return third


# ── Company Info > Partners ───────────────────────────────────────────────

def test_partner_list_change_alerts_admin_and_partners(client, db, seats):
    r = client.put("/api/v1/organization/company/partners", headers=_h(seats["admin"]),
                   json={"user_ids": [seats["p1"].id, seats["p2"].id, seats["plain"].id]})
    assert r.status_code == 200, r.text
    rows = _got(db, sa.USER_ACCESS, seats["admin"], seats["p1"], seats["p2"], seats["plain"])  # the new Partner is told too
    assert "Company Directors changed" in rows[0].title and "added sec.plain" in rows[0].message

    db.query(Notification).delete()
    db.commit()
    again = client.put("/api/v1/organization/company/partners", headers=_h(seats["admin"]),
                       json={"user_ids": [seats["p1"].id, seats["p2"].id, seats["plain"].id]})
    assert again.status_code == 200 and _alerts(db, sa.USER_ACCESS) == []  # nothing changed


def test_partner_list_change_without_permission_is_refused(client, db, seats):
    r = client.put("/api/v1/organization/company/partners", headers=_h(seats["plain"]), json={"user_ids": [seats["plain"].id]})
    assert r.status_code == 403 and _alerts(db) == []


# ── M1: alerts cannot be silenced ─────────────────────────────────────────

def test_alert_ignores_role_channels_personal_override_and_notifications_off(db, seats, teams_calls):
    key = f"organization.direct:{sa.ROLE_CHANGE}"
    db.add(Role(name="Quiet", permissions=[], is_default=True, notification_events={key: []}))  # everyone: off
    p1 = seats["p1"]
    p1.notification_overrides = {key: []}
    seats["p2"].notifications_enabled = False
    db.commit()
    assert sa.alert_security(db, sa.ROLE_CHANGE, "T", "B") == 3
    assert {r.user_id for r in _alerts(db, sa.ROLE_CHANGE)} == {seats["admin"].id, p1.id, seats["p2"].id}
    assert {uid for uid, _ in teams_calls} == {seats["admin"].id, p1.id, seats["p2"].id}


def test_changing_security_alert_channels_on_a_role_or_user_is_itself_alerted(client, db, seats):
    admin, plain = seats["admin"], seats["plain"]
    key = f"organization.direct:{sa.ROLE_CHANGE}"
    r = client.post(ROLES, headers=_h(admin), json={"name": "Loud", "permissions": []})
    role_id = r.json()["id"]
    db.query(Notification).delete()
    db.commit()
    r = client.patch(f"{ROLES}/{role_id}", headers=_h(admin), json={"name": "Loud", "permissions": [], "notification_events": {key: []}})
    assert r.status_code == 200, r.text
    rows = _alerts(db, sa.ROLE_CHANGE)
    assert len(rows) == 3 and "Security alert settings of role 'Loud' changed" in rows[0].title

    r = client.put(f"{USERS}/{seats['p1'].id}/notification-overrides", headers=_h(admin), json={"overrides": {key: []}})
    assert r.status_code == 200, r.text
    assert any("Security alert settings of sec.partner1 changed" in x.title for x in _alerts(db, sa.USER_ACCESS))

    db.query(Notification).delete()
    db.commit()
    other = "organization.direct:access_changed"
    r = client.put(f"{USERS}/{plain.id}/notification-overrides", headers=_h(admin), json={"overrides": {other: []}})
    assert r.status_code == 200 and _alerts(db, sa.USER_ACCESS) == []  # a non-security setting is not alerted


# ── M3: a new vendor with bank details ────────────────────────────────────

def test_new_vendor_with_bank_details_alerts_without_the_number(fi, partner, client):
    db = fi["db"]
    admin = _mk(db, "sec.admin@premnathrail.com", role="admin")
    body = {"code": "V-FAKE-1", "name": "Quick Traders", "bank_name": "HDFC Bank", "bank_account_no": "112233445566",
            "ifsc_code": "HDFC0000999", "account_holder_name": "Quick Traders"}
    r = client.post(VURL, headers=_h(fi["checker"]), json=body)
    assert r.status_code == 201, r.text
    rows = _got(db, sa.VENDOR_BANK, admin, partner)
    assert "New vendor Quick Traders added with bank details" in rows[0].title
    text = rows[0].title + rows[0].message
    assert "112233445566" not in text and "HDFC0000999" not in text and "account number" in text

    db.query(Notification).delete()
    db.commit()
    r = client.post(VURL, headers=_h(fi["checker"]), json={"code": "V-NOBANK", "name": "No Bank Ltd"})
    assert r.status_code == 201 and _alerts(db, sa.VENDOR_BANK) == []


# ── L1: a removed Partner hears about it ──────────────────────────────────

def test_removed_partner_is_told_too(client, db, seats):
    r = client.put("/api/v1/organization/company/partners", headers=_h(seats["admin"]), json={"user_ids": [seats["p1"].id]})
    assert r.status_code == 200, r.text
    got = {x.user_id for x in _alerts(db, sa.USER_ACCESS)}
    assert seats["p2"].id in got and seats["p1"].id in got and seats["admin"].id in got  # p2 was removed, still told
    assert "removed sec.partner2" in _alerts(db, sa.USER_ACCESS)[0].message


# ── L2: a request / withdraw loop does not flood ──────────────────────────

def test_same_alert_text_within_ten_minutes_is_sent_once(db, seats):
    assert sa.alert_security(db, sa.VENDOR_BANK, "Bank change asked for vendor X", "Checker asked to change X.") == 3
    assert sa.alert_security(db, sa.VENDOR_BANK, "Bank change asked for vendor X", "Checker asked to change X.") == 0
    assert len(_alerts(db, sa.VENDOR_BANK)) == 3
    # a different text (another field, another change) is never merged
    assert sa.alert_security(db, sa.VENDOR_BANK, "Bank change asked for vendor X", "Checker asked to change X (IFSC).") == 3
    assert len(_alerts(db, sa.VENDOR_BANK)) == 6


def test_alert_is_sent_again_after_the_window(db, seats):
    from datetime import datetime, timedelta, timezone

    sa.alert_security(db, sa.ORG_CHANGE, "T", "B")
    for n in db.query(Notification).all():
        n.created_at = datetime.now(timezone.utc) - timedelta(minutes=sa.COALESCE_MINUTES + 1)
    db.commit()
    assert sa.alert_security(db, sa.ORG_CHANGE, "T", "B") == 3


# ── L3: Design team / head changes ────────────────────────────────────────

def test_design_team_and_head_changes_alert(client, db, team):
    boss = _mk(db, "sec.dadmin@premnathrail.com", role="admin")
    set_team(client, team, {"author": "designer", "approver": "head"})
    rows = _alerts(db, sa.ORG_CHANGE)
    assert rows and "Design team changed" in rows[0].title and "HEAD changed" in rows[0].message
    assert "cov.approver: not in team to head" in rows[0].message
    assert boss.id in {r.user_id for r in rows}
    db.query(Notification).delete()
    db.commit()
    set_team(client, team, {"author": "designer", "approver": "head"})  # same team saved again: nothing changed
    assert _alerts(db, sa.ORG_CHANGE) == []
    set_team(client, team, {"author": "reviewer", "approver": "head", "other": "head"})
    msg = _alerts(db, sa.ORG_CHANGE)[0].message
    assert "cov.author: designer to reviewer" in msg and "cov.other: not in team to head" in msg
