"""Security review 2026-11-25, Phase 2 (stock / plant scope):

  AZB-3  Production and Maintenance stock postings (issue, return, receive output, reserve, release, spares) and the
         work order's issue-from / receive-into stores refuse a store outside the user's Store data access
  AZB-4  Opening-stock import refuses, row by row, a store of another plant (nothing is posted)
  AZB-5  In-transit stock shows only transfers touching the user's stores, and blanks values without
         Store > Items > Stock value & rates
  AZB-7  Reorder list is limited to the user's plants (company-wide totals would add other plants' stock)
  AZB-8  The sales-order picker under Production lists only orders inside the user's Projects scope
"""
from datetime import date, datetime, timezone

from app.modules.crm.models.organization import Organization
from app.modules.design.models.document import DesignDocument
from app.modules.main.models.user import User
from app.modules.maintenance.models.work_order import MaintenanceWorkOrderSpare
from app.modules.organization.models.branch import Branch
from app.modules.projects.models.project import PmProject
from app.modules.sales.models.order import SalesOrder, SalesOrderLine
from app.modules.store.models.item import StoreItem
from app.modules.store.models.item_plant import StoreItemPlant
from app.modules.store.models.material_issue import StoreMaterialIssue
from app.modules.store.models.location import StoreLocation
from app.modules.store.models.stock_transfer import StoreStockTransfer, StoreStockTransferItem
from app.modules.store.services.stock_ledger import post_stock_transaction
from app.tests import test_maintenance as maint
from app.tests.test_cov_production_execution import API as PROD, _sqlite_document_numbers, auth, new_wo, s  # noqa: F401 — fixtures

STORE = "/api/v1/store"


def _plants(db):
    a, b = Branch(name="Plant A", code="PA"), Branch(name="Plant B", code="PB")
    db.add_all([a, b])
    db.commit()
    return a, b


def _restrict(db, user, plant, **scopes):
    user.branch_id = plant.id
    user.data_access_scopes = {"store": "plant", **scopes}
    db.commit()


def _store_user(db, email, role="user", **extra):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, assigned_apps=["store"], **extra)
    db.add(u)
    db.commit()
    return u


# ── AZB-3: production work orders ───────────────────────────────────────────

def _prod_setup(db, s):
    a, b = _plants(db)
    s["raw"].branch_id, s["fg"].branch_id, s["alt"].branch_id = a.id, a.id, b.id
    db.commit()
    return a, b


def test_production_issue_from_another_plants_store_is_refused(client, db, s):
    a, b = _prod_setup(db, s)
    wo = new_wo(client, s)
    _restrict(db, s["user"], a)
    body = {"location_id": s["alt"].id, "lines": [{"item_id": s["rod"].id, "quantity": 1}]}
    r = client.post(f"{PROD}/work-orders/{wo['id']}/issue-materials", json=body, headers=s["h"])
    assert r.status_code == 403, r.text
    assert "Satellite Store" in r.json()["detail"] and "Role & Permissions" in r.json()["detail"]
    ok = client.post(f"{PROD}/work-orders/{wo['id']}/issue-materials",
                     json={"lines": [{"item_id": s["rod"].id, "quantity": 1}]}, headers=s["h"])
    assert ok.status_code == 200, ok.text  # own plant's store (the order's issue-from) still works


def test_production_return_and_receive_into_another_plants_store_are_refused(client, db, s):
    a, b = _prod_setup(db, s)
    wo = new_wo(client, s)
    assert client.post(f"{PROD}/work-orders/{wo['id']}/issue-materials",
                       json={"lines": [{"item_id": s["rod"].id, "quantity": 2}]}, headers=s["h"]).status_code == 200
    _restrict(db, s["user"], a)
    back = client.post(f"{PROD}/work-orders/{wo['id']}/return-materials",
                       json={"location_id": s["alt"].id, "lines": [{"item_id": s["rod"].id, "quantity": 1}]}, headers=s["h"])
    assert back.status_code == 403 and "Satellite Store" in back.json()["detail"]
    out = client.post(f"{PROD}/work-orders/{wo['id']}/receive-output", json={"location_id": s["alt"].id, "quantity": 1}, headers=s["h"])
    assert out.status_code == 403 and "Satellite Store" in out.json()["detail"]
    own = client.post(f"{PROD}/work-orders/{wo['id']}/return-materials",
                      json={"lines": [{"item_id": s["rod"].id, "quantity": 1}]}, headers=s["h"])
    assert own.status_code == 200, own.text


def test_production_work_order_cannot_be_pointed_at_another_plants_store(client, db, s):
    a, b = _prod_setup(db, s)
    _restrict(db, s["user"], a)
    bom = s["bom"]["id"]
    created = client.post(f"{PROD}/work-orders", json={"bom_id": bom, "quantity_planned": 1, "source_location_id": s["alt"].id}, headers=s["h"])
    assert created.status_code == 403 and "Satellite Store" in created.json()["detail"]
    mine = client.post(f"{PROD}/work-orders", json={"bom_id": bom, "quantity_planned": 1, "source_location_id": s["raw"].id}, headers=s["h"])
    assert mine.status_code == 200, mine.text
    patched = client.patch(f"{PROD}/work-orders/{mine.json()['id']}", json={"target_location_id": s["alt"].id}, headers=s["h"])
    assert patched.status_code == 403 and "Satellite Store" in patched.json()["detail"]
    same = client.patch(f"{PROD}/work-orders/{mine.json()['id']}", json={"source_location_id": s["raw"].id}, headers=s["h"])
    assert same.status_code == 200, same.text  # an unchanged store is not re-checked


def test_production_release_and_reserve_need_access_to_the_issue_from_store(client, db, s):
    a, b = _prod_setup(db, s)
    wo = new_wo(client, s, release=False, source_location_id=s["alt"].id)  # created while the planner could see both plants
    _restrict(db, s["user"], a)
    rel = client.post(f"{PROD}/work-orders/{wo['id']}/release", headers=s["h"])
    assert rel.status_code == 403 and "Satellite Store" in rel.json()["detail"]
    s["user"].data_access_scopes = {"store": "organization"}
    db.commit()
    assert client.post(f"{PROD}/work-orders/{wo['id']}/release", headers=s["h"]).status_code == 200
    _restrict(db, s["user"], a)
    res = client.post(f"{PROD}/work-orders/{wo['id']}/reserve-materials", headers=s["h"])
    assert res.status_code == 403 and "Satellite Store" in res.json()["detail"]


# ── AZB-3: maintenance spares ───────────────────────────────────────────────

def test_maintenance_spares_in_another_plants_store_are_refused(client, db):
    a, b = _plants(db)
    loc_a = StoreLocation(name="Store A", code="SA", branch_id=a.id)
    loc_b = StoreLocation(name="Store B", code="SB", branch_id=b.id)
    item = StoreItem(item_code="SP-X", item_name="Bearing X", uom="NOS", item_type="spare_part", standard_cost=10)
    db.add_all([loc_a, loc_b, item])
    db.commit()
    for loc in (loc_a, loc_b):
        post_stock_transaction(db, item_id=item.id, location_id=loc.id, transaction_type="receipt", quantity=5)
    db.commit()
    planner = maint.make_user(db, "sec2.planner@premnathrail.com")
    h = maint.hdr(planner)
    asset = maint.create_asset(client, h, a)
    wo = client.post(f"{maint.BASE}/work-orders", json={"asset_id": asset["id"], "title": "Fix", "wo_type": "corrective",
                                                          "assigned_to_id": planner.id}, headers=h).json()
    assert client.post(f"{maint.BASE}/work-orders/{wo['id']}/start", headers=h).status_code == 200
    _restrict(db, planner, a, maintenance="organization")

    issue = f"{maint.BASE}/work-orders/{wo['id']}/spares/issue"
    denied = client.post(issue, json={"store_item_id": item.id, "location_id": loc_b.id, "quantity": 1}, headers=h)
    assert denied.status_code == 403 and "Store B" in denied.json()["detail"]
    plan = client.post(f"{maint.BASE}/work-orders/{wo['id']}/spares", json={"store_item_id": item.id, "location_id": loc_b.id, "qty_planned": 1}, headers=h)
    assert plan.status_code == 403 and "Store B" in plan.json()["detail"]
    ok = client.post(issue, json={"store_item_id": item.id, "location_id": loc_a.id, "quantity": 1}, headers=h)
    assert ok.status_code == 200, ok.text
    spare_id = ok.json()["spares"][0]["id"]
    # a line sitting at a store of another plant can't be returned into it
    line = db.query(MaintenanceWorkOrderSpare).filter_by(id=spare_id).first()
    line.location_id = loc_b.id
    db.commit()
    back = client.post(f"{maint.BASE}/work-orders/{wo['id']}/spares/return", json={"spare_id": spare_id, "quantity": 1}, headers=h)
    assert back.status_code == 403 and "Store B" in back.json()["detail"]
    line.location_id = loc_a.id
    db.commit()
    assert client.post(f"{maint.BASE}/work-orders/{wo['id']}/spares/return", json={"spare_id": spare_id, "quantity": 1}, headers=h).status_code == 200


# ── AZB-4: opening-stock import ─────────────────────────────────────────────

def test_opening_stock_import_refuses_a_row_for_another_plants_store(client, db):
    a, b = _plants(db)
    db.add_all([StoreLocation(name="Store A", code="SA", branch_id=a.id), StoreLocation(name="Store B", code="SB", branch_id=b.id),
                StoreItem(item_code="MT-IMP-1", item_name="Bolt", item_type="material", uom="NOS")])
    db.commit()
    keeper = _store_user(db, "sec2.keeper@premnathrail.com")
    admin = _store_user(db, "sec2.admin@premnathrail.com", role="admin")
    _restrict(db, keeper, a)
    head = "item_code,warehouse,quantity,rate,batch_number,reference_number,transaction_date,remarks\n"
    mixed = head + "MT-IMP-1,SA,5,10,,OPEN-1,,Count\nMT-IMP-1,SB,7,10,,OPEN-1,,Count\n"

    def up(user, text):
        return client.post(f"{STORE}/stock/import", files={"file": ("s.csv", text, "text/csv")}, headers=auth(user))

    r = up(keeper, mixed)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["posted"] == [] and [e["row"] for e in body["errors"]] == [3]  # all-or-nothing: the plant-A row is not posted either
    assert "Store B" in body["errors"][0]["reason"] and "own plant" in body["errors"][0]["reason"]
    assert up(keeper, head + "MT-IMP-1,SA,5,10,,OPEN-1,,Count\n").json()["errors"] == []
    assert up(admin, mixed).json()["errors"] == []  # organization-wide users still load any store


# ── AZB-5: in-transit stock ─────────────────────────────────────────────────

def _transit_env(db):
    a, b = _plants(db)
    locs = {k: StoreLocation(name=f"Store {k}", code=k, branch_id=(a if k.startswith("A") else b).id) for k in ("A1", "A2", "B1", "B2")}
    item = StoreItem(item_code="MT-TR-1", item_name="Plate", item_type="material", uom="NOS")
    db.add_all([*locs.values(), item])
    db.commit()
    for n, (src, dst) in enumerate((("A1", "A2"), ("B1", "B2"), ("B1", "A1")), start=1):
        t = StoreStockTransfer(transfer_number=f"STO-SEC-{n}", from_location_id=locs[src].id, to_location_id=locs[dst].id,
                               transfer_date=date.today(), status="in_transit", dispatched_at=datetime.now(timezone.utc))
        db.add(t)
        db.flush()
        db.add(StoreStockTransferItem(transfer_id=t.id, item_id=item.id, quantity=2, dispatch_value=100 * n))
    db.commit()
    return a, b


def test_in_transit_lists_only_transfers_touching_the_users_stores(client, db):
    a, b = _transit_env(db)
    keeper = _store_user(db, "sec2.transit@premnathrail.com")
    admin = _store_user(db, "sec2.transit.admin@premnathrail.com", role="admin")
    _restrict(db, keeper, a)
    mine = client.get(f"{STORE}/in-transit-stock", headers=auth(keeper))
    assert mine.status_code == 200, mine.text
    assert {r["transfer_number"] for r in mine.json()["rows"]} == {"STO-SEC-1", "STO-SEC-3"}  # B1 > B2 is another plant's
    assert mine.json()["lines"] == 2 and mine.json()["total_value"] == 400
    everything = client.get(f"{STORE}/in-transit-stock", headers=auth(admin)).json()
    assert {r["transfer_number"] for r in everything["rows"]} == {"STO-SEC-1", "STO-SEC-2", "STO-SEC-3"}


def test_in_transit_values_are_blank_without_the_stock_value_switch(client, db):
    a, b = _transit_env(db)
    reader = _store_user(db, "sec2.transit.ro@premnathrail.com", granular_permissions=["store:transfers:view"])
    _restrict(db, reader, a)
    r = client.get(f"{STORE}/in-transit-stock", headers=auth(reader))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["rows"] and body["total_value"] is None and all(row["value"] is None for row in body["rows"])


# ── AZB-7: reorder list ─────────────────────────────────────────────────────

def test_reorder_list_is_limited_to_the_users_plants(client, db):
    a, b = _plants(db)
    loc_a = StoreLocation(name="Store A", code="SA", branch_id=a.id)
    loc_b = StoreLocation(name="Store B", code="SB", branch_id=b.id)
    item = StoreItem(item_code="MT-RO-1", item_name="Washer", item_type="material", uom="NOS", status="active", reorder_level=50)
    db.add_all([loc_a, loc_b, item])
    db.commit()
    db.add_all([StoreItemPlant(item_id=item.id, branch_id=a.id, mrp_type="reorder_point", reorder_level=50),
                StoreItemPlant(item_id=item.id, branch_id=b.id, mrp_type="reorder_point", reorder_level=50)])
    db.commit()
    post_stock_transaction(db, item_id=item.id, location_id=loc_a.id, transaction_type="receipt", quantity=10)
    post_stock_transaction(db, item_id=item.id, location_id=loc_b.id, transaction_type="receipt", quantity=7)
    db.commit()
    keeper = _store_user(db, "sec2.reorder@premnathrail.com")
    admin = _store_user(db, "sec2.reorder.admin@premnathrail.com", role="admin")
    _restrict(db, keeper, a)
    rows = client.get(f"{STORE}/reorder", params={"due_only": False}, headers=auth(keeper))
    assert rows.status_code == 200, rows.text
    assert [(r["plant_name"], r["on_hand"]) for r in rows.json() if r["item_id"] == item.id] == [("Plant A", 10)]
    other = client.get(f"{STORE}/reorder", params={"branch_id": b.id}, headers=auth(keeper))
    assert other.status_code == 403 and "Plant B" in other.json()["detail"] and "Store data access" in other.json()["detail"]
    own = client.get(f"{STORE}/reorder", params={"branch_id": a.id, "due_only": False}, headers=auth(keeper))
    assert own.status_code == 200 and [r["on_hand"] for r in own.json() if r["item_id"] == item.id] == [10]
    both = client.get(f"{STORE}/reorder", params={"due_only": False}, headers=auth(admin)).json()
    assert {(r["plant_name"], r["on_hand"]) for r in both if r["item_id"] == item.id} == {("Plant A", 10), ("Plant B", 7)}


# ── AZB-8: sales-order picker ───────────────────────────────────────────────

def test_sales_order_picker_follows_the_projects_scope(client, db):
    org = Organization(name="Customer Org")
    db.add(org)
    db.commit()
    users = {}
    for key in ("me", "other", "boss"):
        users[key] = User(email=f"sec2.so.{key}@premnathrail.com", name=key, role="user", is_active=True, assigned_apps=["production"])
    db.add_all(users.values())
    db.commit()
    for key in ("me", "other"):
        owner = users[key]
        so = SalesOrder(so_number=f"SO-SEC-{key}", status="confirmed", customer_id=org.id, customer_name=f"Cust {key}", created_by_id=None)
        db.add(so)
        db.flush()
        db.add(SalesOrderLine(so_id=so.id, line_number=1, description=f"Line {key}", quantity=1, uom="NOS"))
        db.add(PmProject(project_code=f"PEW-SEC-{key}", name=f"Project {key}", sales_order_id=so.id, project_manager_id=owner.id,
                         created_by_id=owner.id))
    users["me"].data_access_scopes = {"projects": "assigned"}
    users["boss"].data_access_scopes = {"projects": "organization"}
    db.commit()

    def labels(user):
        r = client.get(f"{PROD}/lookups/sales-order-lines", headers=auth(user))
        assert r.status_code == 200, r.text
        return [o["label"] for o in r.json()]

    mine = labels(users["me"])
    assert len(mine) == 1 and "Cust me" in mine[0] and not any("Cust other" in x for x in mine)
    assert len(labels(users["boss"])) == 2


# ── L-4: job-work challan and design-document pickers ───────────────────────

def test_job_work_challan_picker_lists_only_the_users_stores(client, db):
    a, b = _plants(db)
    loc_a = StoreLocation(name="Store A", code="SA", branch_id=a.id)
    loc_b = StoreLocation(name="Store B", code="SB", branch_id=b.id)
    db.add_all([loc_a, loc_b])
    db.commit()
    for n, loc in (("ISS-SEC-A", loc_a), ("ISS-SEC-B", loc_b)):
        db.add(StoreMaterialIssue(issue_number=n, location_id=loc.id, issue_type="job_work", issue_date=date.today(), vendor_name=f"Vendor {n}"))
    db.commit()
    keeper = User(email="sec2.jw@premnathrail.com", name="jw", role="user", is_active=True, assigned_apps=["production"])
    admin = User(email="sec2.jw.admin@premnathrail.com", name="jwa", role="admin", is_active=True, assigned_apps=["production"])
    db.add_all([keeper, admin])
    db.commit()
    _restrict(db, keeper, a)
    got = client.get(f"{PROD}/lookups/job-work-challans", headers=auth(keeper))
    assert got.status_code == 200, got.text
    assert [o["code"] for o in got.json()] == ["ISS-SEC-A"]
    assert {o["code"] for o in client.get(f"{PROD}/lookups/job-work-challans", headers=auth(admin)).json()} == {"ISS-SEC-A", "ISS-SEC-B"}


def test_design_document_picker_follows_the_design_scope(client, db):
    me = User(email="sec2.dd.me@premnathrail.com", name="me", role="user", is_active=True, assigned_apps=["production"],
              data_access_scopes={"design": "assigned"})
    boss = User(email="sec2.dd.boss@premnathrail.com", name="boss", role="user", is_active=True, assigned_apps=["production"],
                data_access_scopes={"design": "organization"})
    db.add_all([me, boss])
    db.commit()
    db.add_all([DesignDocument(doc_number="DWG-SEC-1", title="Mine", document_type="drawing", owner_id=me.id, created_by_id=me.id),
                DesignDocument(doc_number="DWG-SEC-2", title="Theirs", document_type="drawing", owner_id=boss.id, created_by_id=boss.id)])
    db.commit()
    assert [o["code"] for o in client.get(f"{PROD}/lookups/design-documents", headers=auth(me)).json()] == ["DWG-SEC-1"]
    assert {o["code"] for o in client.get(f"{PROD}/lookups/design-documents", headers=auth(boss)).json()} == {"DWG-SEC-1", "DWG-SEC-2"}


# ── M-5: nobody makes themselves a store manager / approver ─────────────────

def test_a_non_admin_cannot_make_themselves_store_manager(client, db):
    a, b = _plants(db)
    loc = StoreLocation(name="Store A", code="SA", branch_id=a.id)
    db.add(loc)
    db.commit()
    keeper = _store_user(db, "sec2.mgr@premnathrail.com")
    other = _store_user(db, "sec2.mgr.other@premnathrail.com")
    admin = _store_user(db, "sec2.mgr.admin@premnathrail.com", role="admin")
    _restrict(db, keeper, a)
    me = client.patch(f"{STORE}/locations/{loc.id}", json={"manager_user_id": keeper.id}, headers=auth(keeper))
    assert me.status_code == 403 and "cannot make yourself the store manager" in me.json()["detail"]
    them = client.patch(f"{STORE}/locations/{loc.id}", json={"manager_user_id": other.id}, headers=auth(keeper))
    assert them.status_code == 403 and "admin" in them.json()["detail"]
    new = client.post(f"{STORE}/locations", json={"name": "Store A2", "code": "SA2", "branch_id": a.id, "manager_user_id": keeper.id}, headers=auth(keeper))
    assert new.status_code == 403 and "cannot make yourself the store manager" in new.json()["detail"]
    ok = client.patch(f"{STORE}/locations/{loc.id}", json={"manager_user_id": other.id}, headers=auth(admin))
    assert ok.status_code == 200, ok.text
    db.expire_all()
    assert db.get(StoreLocation, loc.id).manager_user_id == other.id


def test_a_non_admin_cannot_newly_add_themselves_as_a_document_approver(db):
    import pytest
    from fastapi import HTTPException

    from app.modules.store.models.doc_type import StoreDocType
    from app.modules.store.routes.doc_types import DocTypeIn, _clean

    me = _store_user(db, "sec2.dt@premnathrail.com")
    boss = _store_user(db, "sec2.dt.admin@premnathrail.com", role="admin")
    t = StoreDocType(kind="return_source", value="sec2_type", label="Sec2 type", approver_rule="specific_users",
                     approver_user_ids=[boss.id], requires_issue=False, is_active=True)
    db.add(t)
    db.commit()
    payload = DocTypeIn(label="Sec2 type", approver_rule="specific_users", approver_user_ids=[boss.id, me.id])
    with pytest.raises(HTTPException) as err:
        _clean(db, "return_source", payload, t, user=me)
    assert err.value.status_code == 403 and "cannot make yourself an approver" in err.value.detail
    assert _clean(db, "return_source", payload, t, user=boss)["approver_user_ids"] == sorted([boss.id, me.id])
    # keeping an approver who is already on the list is not "adding yourself"
    t.approver_user_ids = [boss.id, me.id]
    db.commit()
    assert _clean(db, "return_source", payload, t, user=me)["approver_user_ids"] == sorted([boss.id, me.id])
