"""Home screen summary cards: shown only when the user may open the list
behind them, counted with the same scope as that list, and one failing card
never breaks the home screen."""
from app.modules.main.routes import home
from app.tests.test_notifications import auth_header, make_user

URL = "/api/v1/home/summary"


def _keys(resp):
    return {c["key"] for c in resp.json()["cards"]}


def test_user_without_modules_gets_no_cards(client, db):
    user = make_user(db, "home1@premnathrail.com", assigned_apps=())
    resp = client.get(URL, headers=auth_header(user))
    assert resp.status_code == 200
    assert resp.json() == {"cards": [], "unavailable": []}


def test_requires_login(client, db):
    assert client.get(URL).status_code == 401


def test_admin_sees_every_card(client, db):
    admin = make_user(db, "home2@premnathrail.com", role="admin")
    resp = client.get(URL, headers=auth_header(admin))
    assert resp.status_code == 200, resp.text
    assert _keys(resp) == {"service_new", "crm_followups_overdue", "quality_lots_waiting", "store_reorder_due"}
    for card in resp.json()["cards"]:
        assert isinstance(card["count"], int)
        assert card["href"].startswith("/dashboard/")


def test_service_card_matches_the_list_it_opens(client, db):
    creator = make_user(db, "home3@premnathrail.com", erp_permissions=("project_create", "sr_create"))
    project = client.post("/api/v1/erp/projects", json={"serial_number": "SN-H1"}, headers=auth_header(creator)).json()
    for title in ("Hydraulic leak", "Brake fault"):
        r = client.post("/api/v1/erp/service-requests",
                        json={"project_id": project["id"], "issue_title": title, "service_type": "repair_breakdown"},
                        headers=auth_header(creator))
        assert r.status_code in (200, 201), r.text
    card = next(c for c in client.get(URL, headers=auth_header(creator)).json()["cards"] if c["key"] == "service_new")
    listed = client.get("/api/v1/erp/service-requests", params={"status": "open"}, headers=auth_header(creator)).json()
    assert card["count"] == len(listed) == 2
    assert card["href"] == "/dashboard/erp/service-requests?status=open"


def test_one_failing_card_is_skipped(client, db, monkeypatch):
    def _broken(db, user):
        raise RuntimeError("boom")

    def _fine(db, user):
        return {"key": "fine", "app": "erp", "label": "Fine", "count": 1, "hint": "", "href": "/dashboard/erp"}

    monkeypatch.setattr(home, "CARDS", [("broken", _broken), ("fine", _fine)])
    user = make_user(db, "home4@premnathrail.com")
    resp = client.get(URL, headers=auth_header(user))
    assert resp.status_code == 200
    assert _keys(resp) == {"fine"}
    assert resp.json()["unavailable"] == ["broken"]


def test_card_shown_only_when_its_list_opens(client, db):
    """No access to the Service Requests list: the card is absent, not 0 - and the other way round."""
    crm_only = make_user(db, "home5@premnathrail.com", assigned_apps=("crm",))
    service = make_user(db, "home8@premnathrail.com", assigned_apps=("erp",))
    for user in (crm_only, service):
        list_opens = client.get("/api/v1/erp/service-requests", headers=auth_header(user)).status_code == 200
        assert ("service_new" in _keys(client.get(URL, headers=auth_header(user)))) == list_opens
    assert client.get("/api/v1/erp/service-requests", headers=auth_header(crm_only)).status_code == 403


def test_service_card_counts_only_the_users_scope(client, db):
    """Two people each raise one SR; under own + assigned scope each card counts only their own,
    exactly like the list."""
    a = make_user(db, "home6@premnathrail.com", erp_permissions=("project_create", "sr_create"))
    b = make_user(db, "home7@premnathrail.com", erp_permissions=("project_create", "sr_create"))
    for i, u in enumerate((a, b)):
        project = client.post("/api/v1/erp/projects", json={"serial_number": f"SN-H2{i}"}, headers=auth_header(u)).json()
        r = client.post("/api/v1/erp/service-requests",
                        json={"project_id": project["id"], "issue_title": f"Fault {i}", "service_type": "repair_breakdown"},
                        headers=auth_header(u))
        assert r.status_code in (200, 201), r.text
    for u in (a, b):
        listed = client.get("/api/v1/erp/service-requests", params={"status": "open"}, headers=auth_header(u)).json()
        card = next(c for c in client.get(URL, headers=auth_header(u)).json()["cards"] if c["key"] == "service_new")
        assert card["count"] == len(listed)

