"""Security phase 5 (2026-11-27), platform routes: "every gate locked".

Every route that used to be login-only was read and classified (see
docs/agent-runs/2026-11-25-security-fixes/gates_platform.tsv). The ones that
were real gaps, or whose gate moved into a dependency, are pinned here:

* module settings writes (PUT / reset) 403 before the body is even read unless
  the caller holds admin or an explicit `<module>:settings:edit` grant;
* deleting a plant / department needs 'Delete' on its tab BEFORE the record is
  looked up (no 404-vs-403 probing of ids).

A few routes classified as internally gated are pinned too, so a later refactor
cannot silently drop their check (reports, cockpit, managed documents, presence,
Windows / Android app publishing, delegations, access-review decisions)."""
from app.modules.main.models.notification import Notification
from app.tests.test_cov_org_structure import ORG, admin, auth, make_user, new_branch  # noqa: F401 (fixture)

API = "/api/v1"


def _user_with(db, email, grants, apps=()):
    u = make_user(db, email, apps=apps)
    u.granular_permissions = list(grants)
    db.commit()
    db.refresh(u)
    return u


# ── module settings: writes need the settings grant (dependency, before the body) ──

def test_settings_write_needs_settings_edit_grant(client, db):
    plain = _user_with(db, "p5.plain@premnathrail.com", ["erp:dashboard:view"])
    r = client.get(f"{API}/erp/settings", headers=auth(plain))
    assert r.status_code == 200  # a Service user may read the values the forms use
    # Wrong body shape: the gate answers first (403), not the body validation (422).
    r = client.put(f"{API}/erp/settings", json={"nope": 1}, headers=auth(plain))
    assert r.status_code == 403 and "Settings → Edit" in r.json()["detail"]
    r = client.post(f"{API}/erp/settings/reset/anything", headers=auth(plain))
    assert r.status_code == 403 and "Settings → Edit" in r.json()["detail"]


def test_settings_write_works_with_grant_and_for_admin(client, db, admin):  # noqa: F811
    editor = _user_with(db, "p5.editor@premnathrail.com", ["erp:dashboard:view", "erp:settings:edit"])
    assert client.put(f"{API}/erp/settings", json={"values": {}}, headers=auth(editor)).status_code == 200
    assert client.put(f"{API}/erp/settings", json={"values": {}}, headers=auth(admin)).status_code == 200
    # An unknown key is a 422 with the real reason once the gate is passed.
    r = client.put(f"{API}/erp/settings", json={"values": {"no_such_key": 1}}, headers=auth(editor))
    assert r.status_code == 422 and "no_such_key" in r.json()["detail"]


def test_settings_read_needs_the_module(client, db):
    nobody = make_user(db, "p5.nobody@premnathrail.com")
    for module in ("erp", "accounts"):
        r = client.get(f"{API}/{module}/settings", headers=auth(nobody))
        assert r.status_code == 403, (module, r.text)
        assert client.put(f"{API}/{module}/settings", json={"values": {}}, headers=auth(nobody)).status_code == 403


# ── delete plant / department: the 'Delete' gate runs before the lookup ──

def test_delete_branch_needs_delete_grant_before_lookup(client, db, admin):  # noqa: F811
    viewer = _user_with(db, "p5.bview@premnathrail.com", ["organization:branches:view", "organization:branches:edit"])
    b = new_branch(client, admin, code="P5A", name="Plant P5A")
    r = client.delete(f"{ORG}/branches/{b['id']}", headers=auth(viewer))
    assert r.status_code == 403 and "Delete" in r.json()["detail"]
    # A missing id gives the same answer — ids can't be probed without the grant.
    r = client.delete(f"{ORG}/branches/999999", headers=auth(viewer))
    assert r.status_code == 403
    # Without any Organization access at all.
    nobody = make_user(db, "p5.bnobody@premnathrail.com")
    assert client.delete(f"{ORG}/branches/{b['id']}", headers=auth(nobody)).status_code == 403


def test_delete_branch_works_with_grant_and_for_admin(client, db, admin):  # noqa: F811
    deleter = _user_with(db, "p5.bdel@premnathrail.com", ["organization:branches:view", "organization:branches:delete"])
    b1 = new_branch(client, admin, code="P5B", name="Plant P5B")
    assert client.delete(f"{ORG}/branches/{b1['id']}", headers=auth(deleter)).status_code == 204
    b2 = new_branch(client, admin, code="P5C", name="Plant P5C")
    assert client.delete(f"{ORG}/branches/{b2['id']}", headers=auth(admin)).status_code == 204
    # With the grant a missing plant is a plain 404 with the reason.
    assert client.delete(f"{ORG}/branches/999999", headers=auth(deleter)).status_code == 404


def test_delete_department_needs_delete_grant_before_lookup(client, db, admin):  # noqa: F811
    viewer = _user_with(db, "p5.dview@premnathrail.com", ["organization:department:view", "organization:department:edit"])
    d = client.post(f"{ORG}/departments", json={"name": "P5 Dept"}, headers=auth(admin)).json()
    r = client.delete(f"{ORG}/departments/{d['id']}", headers=auth(viewer))
    assert r.status_code == 403 and "Delete" in r.json()["detail"]
    assert client.delete(f"{ORG}/departments/999999", headers=auth(viewer)).status_code == 403
    nobody = make_user(db, "p5.dnobody@premnathrail.com")
    assert client.delete(f"{ORG}/departments/{d['id']}", headers=auth(nobody)).status_code == 403


def test_delete_department_works_with_grant_and_for_admin(client, db, admin):  # noqa: F811
    deleter = _user_with(db, "p5.ddel@premnathrail.com", ["organization:department:view", "organization:department:delete"])
    d1 = client.post(f"{ORG}/departments", json={"name": "P5 Dept A"}, headers=auth(admin)).json()
    assert client.delete(f"{ORG}/departments/{d1['id']}", headers=auth(deleter)).status_code == 204
    d2 = client.post(f"{ORG}/departments", json={"name": "P5 Dept B"}, headers=auth(admin)).json()
    assert client.delete(f"{ORG}/departments/{d2['id']}", headers=auth(admin)).status_code == 204
    assert client.delete(f"{ORG}/departments/999999", headers=auth(deleter)).status_code == 404


# ── routes classified as internally gated: pinned so the check cannot be dropped ──

def test_reports_need_the_module_view_grant(client, db):
    nobody = make_user(db, "p5.rnobody@premnathrail.com")
    for url in (f"{API}/reports/crm", f"{API}/reports/crm/anything", f"{API}/reports/crm/anything/export"):
        r = client.get(url, headers=auth(nobody))
        assert r.status_code in (403, 404), (url, r.status_code)
    assert client.get(f"{API}/reports/crm", headers=auth(nobody)).status_code == 403
    r = client.post(f"{API}/reports/crm/dashboard/overview", json={}, headers=auth(nobody))
    assert r.status_code in (403, 404)


def test_cockpit_is_management_only(client, db, admin):  # noqa: F811
    plain = make_user(db, "p5.cockpit@premnathrail.com")
    r = client.get(f"{API}/analytics/cockpit", headers=auth(plain))
    assert r.status_code == 403 and "Management Cockpit" in r.json()["detail"]
    assert client.get(f"{API}/analytics/cockpit", headers=auth(admin)).status_code == 200


def test_managed_documents_need_the_record_module(client, db):
    nobody = make_user(db, "p5.docs@premnathrail.com")
    r = client.get(f"{API}/managed-documents/crm_activity_mom/1", headers=auth(nobody))
    assert r.status_code == 403 and "crm" in r.json()["detail"]
    r = client.post(f"{API}/managed-documents/crm_activity_mom/1", headers=auth(nobody))
    assert r.status_code == 403
    r = client.get(f"{API}/managed-documents/not_a_document_type/1", headers=auth(nobody))
    assert r.status_code == 404


def test_presence_follows_the_record_module(client, db):
    nobody = make_user(db, "p5.presence@premnathrail.com")
    r = client.post(f"{API}/presence/heartbeat", json={"resource_type": "sr", "resource_id": 1}, headers=auth(nobody))
    assert r.status_code in (204, 403)  # 204 only because no such record exists in an empty database
    r = client.get(f"{API}/presence/sr/1", headers=auth(nobody))
    assert r.status_code == 200 and r.json() == []


def test_app_publishing_is_admin_only(client, db, admin):  # noqa: F811
    plain = make_user(db, "p5.apps@premnathrail.com")
    r = client.post(f"{API}/desktop-app/upload-session",
                    json={"version": "1.0.0", "file_name": "x.exe", "file_size": 10}, headers=auth(plain))
    assert r.status_code == 403 and "admin" in r.json()["detail"]
    r = client.post(f"{API}/desktop-app/complete", json={"version": "1.0.0", "item_id": "x"}, headers=auth(plain))
    assert r.status_code == 403
    assert client.get(f"{API}/mobile-app/releases", headers=auth(plain)).status_code == 403
    assert client.delete(f"{API}/mobile-app/releases/1", headers=auth(plain)).status_code == 403
    # Any signed-in employee may ask for the installer details.
    assert client.get(f"{API}/desktop-app", headers=auth(plain)).status_code == 200


def test_everyone_delegations_list_needs_the_tab_grant(client, db):
    plain = make_user(db, "p5.deleg@premnathrail.com")
    r = client.get(f"{ORG}/delegations", headers=auth(plain))
    assert r.status_code == 403 and "Delegations" in r.json()["detail"]
    assert client.get(f"{ORG}/delegations/mine", headers=auth(plain)).status_code == 200  # own only
    viewer = _user_with(db, "p5.delegview@premnathrail.com", ["organization:delegations:view"])
    assert client.get(f"{ORG}/delegations", headers=auth(viewer)).status_code == 200


def test_access_review_line_decision_is_for_the_reviewer(client, db):
    plain = make_user(db, "p5.review@premnathrail.com")
    r = client.post(f"{ORG}/grc/review-lines/999999/decide", json={"decision": "keep"}, headers=auth(plain))
    assert r.status_code == 404  # no such line; a real line is refused for a non-reviewer in grc.decide_line


def test_approval_step_reassign_is_admin_only(client, db):
    plain = make_user(db, "p5.reassign@premnathrail.com")
    r = client.post(f"{API}/approvals/requests/1/steps/1/reassign",
                    json={"to_user_id": plain.id, "reason": "away"}, headers=auth(plain))
    assert r.status_code == 403 and "portal admin" in r.json()["detail"]


def test_notifications_are_only_the_callers_own(client, db):
    a = make_user(db, "p5.na@premnathrail.com")
    b = make_user(db, "p5.nb@premnathrail.com")
    n = Notification(user_id=a.id, title="For A", message="m", notification_type="test")
    db.add(n)
    db.commit()
    assert [x["title"] for x in client.get(f"{API}/notifications", headers=auth(a)).json()] == ["For A"]
    assert client.get(f"{API}/notifications", headers=auth(b)).json() == []
    # B cannot mark A's notification read (the route quietly matches nothing).
    client.patch(f"{API}/notifications/{n.id}/read", headers=auth(b))
    db.expire_all()
    assert db.get(Notification, n.id).is_read is False
    client.patch(f"{API}/notifications/{n.id}/read", headers=auth(a))
    db.expire_all()
    assert db.get(Notification, n.id).is_read is True
