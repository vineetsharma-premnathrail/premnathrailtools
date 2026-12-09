"""A main project carries no work (owner, 2026-12-09): Purchase, Store, Production, Quality and the
Finance budget link never offer it in a picker and refuse it on save with the main-project reason
(projects/main_guard.py). A normal project keeps working in the same calls."""
import pytest
from fastapi import HTTPException

from app.auth.jwt_handler import create_access_token
from app.modules.accounts.models.internal_order import InternalOrder
from app.modules.accounts.services import project_budget
from app.modules.main.models.user import User
from app.modules.p2p.account_assignment import options as aa_options
from app.modules.projects.models.project import PmProject
from app.modules.quality.services import order_project_inspection as opi
from app.modules.store.models.item import StoreItem
from app.modules.store.models.location import StoreLocation
from app.tests._stock_seed import seed_opening_stock
from app.tests.p2p_workflow_helpers import link_items, set_pr_workflow
from app.tests.test_p2p_requests import (  # noqa: F401 — _sqlite_number_series is an autouse fixture
    BASE, _create_payload, _pr_approvers, _requester, _sqlite_number_series, auth_header,
)
from app.tests.test_production_mrp import MRP, m  # noqa: F401 — fixture
from app.tests.test_production_mrp import _sqlite_p2p_numbers  # noqa: F401 — autouse fixture
from app.tests.test_cov_production_execution import API as PROD_API, _sqlite_document_numbers  # noqa: F401 — autouse fixture

API = "/api/v1"
RES = f"{API}/store/stock-reservations"
ISS = f"{API}/store/material-issues"
MAIN_REASON = "is a main project - it only groups its sub projects"


def _user(db, email, apps, **flags):
    flags.setdefault("is_active", True)
    u = User(email=email, name=email.split("@")[0], role="user", assigned_apps=list(apps), **flags)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


@pytest.fixture
def pair(db):
    """A main project MP-2026-01 with one sub project PEW-950 under it."""
    main = PmProject(project_code="MP-2026-01", name="Metro corridor", client_name="Metro", status="active",
                     lifecycle_stage="planned", project_kind="main")
    db.add(main)
    db.flush()
    sub = PmProject(project_code="PEW-950", name="Metro tamper", client_name="Metro", status="active",
                    lifecycle_stage="planned", project_kind="project", parent_project_id=main.id)
    db.add(sub)
    db.commit()
    return main, sub


# ---------------------------------------------------------------- Purchase

def test_pr_picker_hides_main_and_pr_on_main_is_refused(client, db, pair):
    main, sub = pair
    requester = _requester(db)
    # Picker: the sub is offered, the main is not.
    r = client.get(f"{API}/p2p/account-assignment/options", params={"kind": "order_project"}, headers=auth_header(requester))
    assert r.status_code == 200, r.text
    labels = [o["label"] for o in r.json()["options"]]
    assert any(x.startswith("PEW-950") for x in labels) and not any(x.startswith("MP-2026-01") for x in labels)
    assert all(o["id"] != main.id for o in aa_options(db, "order_project", "MP-2026"))

    set_pr_workflow(db, [u.id for u in _pr_approvers(db).values()], requester)
    body = link_items(db, _create_payload(account_assignment="order_project", order_project_id=main.id))
    r = client.post(BASE, json=body, headers=auth_header(requester))
    assert r.status_code == 422, r.text
    assert "MP-2026-01" in r.json()["detail"] and MAIN_REASON in r.json()["detail"] and "a purchase request" in r.json()["detail"]
    assert "Pick one of its sub projects instead" in r.json()["detail"]
    # The same requisition on the sub project is accepted.
    body = link_items(db, _create_payload(account_assignment="order_project", order_project_id=sub.id))
    r = client.post(BASE, json=body, headers=auth_header(requester))
    assert r.status_code == 200, r.text
    # Permission: a user without Procurement access is denied before any project check.
    outsider = _user(db, "mg.hr@x.com", ("hr",))
    r = client.get(f"{API}/p2p/account-assignment/options", params={"kind": "order_project"}, headers=auth_header(outsider))
    assert r.status_code == 403


# ---------------------------------------------------------------- Store

@pytest.fixture
def store_env(db):
    keeper = _user(db, "mg.keeper@x.com", ("store",))
    manager = _user(db, "mg.mgr@x.com", ("store",), is_store_manager=True)
    outsider = _user(db, "mg.out@x.com", ("hr",))
    loc = StoreLocation(name="MG Store", code="MGS")
    item = StoreItem(item_code="MT-MG-0001", item_name="Hose", uom="NOS", item_type="material")
    db.add_all([loc, item])
    db.commit()
    seed_opening_stock(db, item.id, loc.id, 10, created_by_id=manager.id)
    return {"keeper": keeper, "outsider": outsider, "loc": loc, "item": item}


def test_material_issue_and_reservation_on_main_are_refused(client, db, pair, store_env):
    main, sub = pair
    keeper, loc, item = store_env["keeper"], store_env["loc"], store_env["item"]
    r = client.post(ISS, json={"location_id": loc.id, "issue_type": "production", "order_project_id": main.id,
                               "items": [{"item_id": item.id, "quantity": 1}]}, headers=_auth(keeper))
    assert r.status_code == 422, r.text
    assert MAIN_REASON in r.json()["detail"] and "a material issue" in r.json()["detail"] and "MP-2026-01" in r.json()["detail"]
    # Same issue against the sub project works.
    r = client.post(ISS, json={"location_id": loc.id, "issue_type": "production", "order_project_id": sub.id,
                               "items": [{"item_id": item.id, "quantity": 1}]}, headers=_auth(keeper))
    assert r.status_code == 200, r.text

    r = client.post(RES, json={"item_id": item.id, "location_id": loc.id, "quantity": 2, "order_project_id": main.id},
                    headers=_auth(keeper))
    assert r.status_code == 422 and MAIN_REASON in r.json()["detail"] and "a stock reservation" in r.json()["detail"], r.text
    r = client.post(RES, json={"item_id": item.id, "location_id": loc.id, "quantity": 2, "order_project_id": sub.id},
                    headers=_auth(keeper))
    assert r.status_code == 200, r.text
    # Permission: no Store access, denied.
    assert client.post(RES, json={"item_id": item.id, "location_id": loc.id, "quantity": 1, "order_project_id": sub.id},
                       headers=_auth(store_env["outsider"])).status_code == 403


# ---------------------------------------------------------------- Production

def test_work_order_on_main_is_refused(client, db, m, pair):  # noqa: F811
    main, sub = pair
    base = {"bom_id": m["m_bom"]["id"], "quantity_planned": 1}
    r = client.post(f"{PROD_API}/work-orders", json={**base, "order_project_id": main.id}, headers=m["h"])
    assert r.status_code == 422, r.text
    assert MAIN_REASON in r.json()["detail"] and "a work order" in r.json()["detail"]
    r = client.post(f"{PROD_API}/work-orders", json={**base, "order_project_id": sub.id}, headers=m["h"])
    assert r.status_code == 200, r.text
    # Permission: a user without Production access is denied.
    outsider = _user(db, "mg.noprod@x.com", ("hr",))
    assert client.post(f"{PROD_API}/work-orders", json={**base, "order_project_id": sub.id}, headers=_auth(outsider)).status_code == 403


def test_rrv_build_on_main_is_refused(client, db, m, pair):  # noqa: F811
    main, sub = pair
    r = client.post(f"{PROD_API}/rrv-builds", json={"rrv_model": "RRV 10T", "order_project_id": main.id}, headers=m["h"])
    assert r.status_code == 422 and MAIN_REASON in r.json()["detail"] and "an RRV build" in r.json()["detail"], r.text


# ---------------------------------------------------------------- Quality

def test_inspection_link_on_main_is_refused(db, pair):
    main, sub = pair
    with pytest.raises(opi.LinkError) as e:
        opi.resolve_link(db, main.id, None)
    assert e.value.status == 422 and MAIN_REASON in str(e.value) and "an inspection" in str(e.value)
    project, element = opi.resolve_link(db, sub.id, None)
    assert project.id == sub.id and element is None


# ---------------------------------------------------------------- Finance budget link

def test_budget_link_on_main_is_refused(db, pair):
    main, sub = pair
    io = InternalOrder(code="IO-MG-01", name="Budget", order_type="capital", budgeted_amount=1000, status="open")
    db.add(io)
    db.commit()
    with pytest.raises(HTTPException) as e:
        project_budget.check_linkable(db, io.id, project_id=main.id)
    assert e.value.status_code == 422 and MAIN_REASON in e.value.detail and "a Finance budget" in e.value.detail
    assert project_budget.check_linkable(db, io.id, project_id=sub.id).id == io.id
    # Without a project id (R&D callers) nothing changes.
    assert project_budget.check_linkable(db, io.id).id == io.id
