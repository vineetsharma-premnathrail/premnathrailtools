"""Security review 2026-11-25, Phase 2 (Procurement prices):

  AZB-2  item-rate lookups (info-records price-history / for-item / item-overview / default-price) blank every rate
         unless the caller holds a Procurement prices switch; View on a tab without its switch, or a lookup
         reached with no tab View at all (Purchase desk), fails closed; price-history follows the PO data scope
  AZB-6  PO delivery costs (GET /purchase-orders/{id}/charges) blank po_rate / landed_rate / allocated and the
         cost amounts without Purchase Orders > Prices & rates > View; a PO outside the data scope is refused
"""
from datetime import date

import pytest

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.core.permission_registry import PURCHASE_DESK_GRANT
from app.modules.accounts.models.vendor import Vendor
from app.modules.main.models.user import User
from app.modules.p2p.models.landed_cost import P2PPOCharge
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.store.models.item import StoreItem

IR = "/api/v1/p2p/info-records"
PO_URL = "/api/v1/p2p/purchase-orders"


def _hdr(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _user(db, email, grants, role="user"):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, granular_permissions=list(grants))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture
def world(db, monkeypatch):
    """Two buyers, each with one issued PO for the same item at a different rate."""
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    item = StoreItem(item_code="SEC2-01", item_name="Bearing", uom="Nos", item_type="raw_material")
    vendor = Vendor(code="V-SEC2", name="Rate Vendor", status="active")
    db.add_all([item, vendor])
    db.commit()
    buyers = {k: _user(db, f"sec2.buyer.{k}@premnathrail.com", ["p2p:purchase_orders.delivery_costs:view", "p2p:purchase_orders.prices:view"])
              for k in ("a", "b")}
    pos = {}
    for k, rate in (("a", 111.0), ("b", 222.0)):
        po = P2PPurchaseOrder(po_number=f"PO-SEC2-{k.upper()}", po_date=date.today(), status="issued", source="tally",
                              vendor_id=vendor.id, vendor_name=vendor.name, created_by_id=buyers[k].id)
        db.add(po)
        db.flush()
        db.add(P2PPurchaseOrderItem(purchase_order_id=po.id, store_item_id=item.id, item_name=item.item_name, quantity=10,
                                    unit_price=rate, unit="Nos", item_category="stock"))
        pos[k] = po
    db.commit()
    return {"item": item, "vendor": vendor, "buyers": buyers, "pos": pos}


# A Procurement tab's Prices & rates switch inherits the tab's View until the role is customised, so a role
# "without prices" is one that names another feature of the tab (here the delivery-costs section) but not prices.
_PO_NO_PRICES = ["p2p:purchase_orders.delivery_costs:view"]


def _own_pos(db, world, user):
    """Make both POs the user's own, so they are inside the data scope and only the masking is under test."""
    for po in world["pos"].values():
        po.created_by_id = user.id
    db.commit()


def _rates(resp):
    assert resp.status_code == 200, resp.text
    return [r["unit_price"] for r in resp.json()["rows"]]


# -- AZB-2 -------------------------------------------------------------------

def test_po_view_without_prices_switch_sees_no_rate_in_price_history(client, db, world):
    # Both POs are made the viewer's own so they are in scope: only the masking is under test.
    viewer = _user(db, "sec2.noprice@premnathrail.com", _PO_NO_PRICES)
    for k in ("a", "b"):
        world["pos"][k].created_by_id = viewer.id
    db.commit()
    r = client.get(f"{IR}/price-history", params={"store_item_id": world["item"].id}, headers=_hdr(viewer))
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["rows"]) == 2 and _rates(r) == [None, None]
    assert (body["last_price"], body["min_price"], body["max_price"], body["avg_price"]) == (None, None, None, None)


def test_price_holder_sees_rates_only_for_pos_inside_their_scope(client, db, world):
    a, b = world["buyers"]["a"], world["buyers"]["b"]
    r = client.get(f"{IR}/price-history", params={"store_item_id": world["item"].id}, headers=_hdr(a))
    assert _rates(r) == [111.0]
    assert {x["po_number"] for x in r.json()["rows"]} == {"PO-SEC2-A"}
    assert _rates(client.get(f"{IR}/price-history", params={"store_item_id": world["item"].id}, headers=_hdr(b))) == [222.0]
    admin = _user(db, "sec2.admin@premnathrail.com", [], role="admin")
    full = client.get(f"{IR}/price-history", params={"store_item_id": world["item"].id}, headers=_hdr(admin))
    assert sorted(_rates(full)) == [111.0, 222.0]


def test_view_on_a_tab_without_its_prices_switch_is_masked_but_the_lookup_still_works(client, db, world):
    for grants in (["p2p:vendors.documents:view"], ["p2p:rfq.vendor_quotes:view"], _PO_NO_PRICES):
        u = _user(db, f"sec2.v.{grants[0].split(':')[1].replace('.', '-')}@premnathrail.com", grants)
        for url, params in ((f"{IR}/for-item", {"store_item_id": world["item"].id}),
                            (f"{IR}/item-overview", {"store_item_id": world["item"].id}),
                            (f"{IR}/default-price", {"store_item_id": world["item"].id, "vendor_id": world["vendor"].id})):
            r = client.get(url, params=params, headers=_hdr(u))
            assert r.status_code == 200, (grants, url, r.text)
            assert "111" not in r.text and "222" not in r.text, (grants, url, r.text)


def test_purchase_desk_with_no_tab_view_is_masked(client, db, world):
    desk = _user(db, "sec2.desk@premnathrail.com", [PURCHASE_DESK_GRANT])
    _own_pos(db, world, desk)
    r = client.get(f"{IR}/for-item", params={"store_item_id": world["item"].id}, headers=_hdr(desk))
    assert r.status_code == 200, r.text
    assert r.json()["last_po"]["unit_price"] is None and r.json()["last_po"]["po_number"]
    assert client.get(f"{IR}/default-price", params={"store_item_id": world["item"].id, "vendor_id": world["vendor"].id},
                      headers=_hdr(desk)).json()["unit_price"] is None


def test_vendors_view_with_prices_switch_sees_rates(client, db, world):
    u = _user(db, "sec2.vp@premnathrail.com", ["p2p:vendors.documents:view", "p2p:vendors.prices:view"])
    _own_pos(db, world, u)
    r = client.get(f"{IR}/for-item", params={"store_item_id": world["item"].id}, headers=_hdr(u))
    assert r.status_code == 200, r.text
    assert r.json()["last_po"]["unit_price"] in (111.0, 222.0)


def test_edit_on_the_rfq_tab_counts_as_holding_the_prices_switch(client, db, world):
    """Edit holders enter rates, so they always see them (core/features/p2p.py)."""
    u = _user(db, "sec2.rfqedit@premnathrail.com", ["p2p:rfq.vendor_quotes:view", "p2p:rfq:edit"])
    _own_pos(db, world, u)
    r = client.get(f"{IR}/for-item", params={"store_item_id": world["item"].id}, headers=_hdr(u))
    assert r.status_code == 200, r.text
    assert r.json()["last_po"]["unit_price"] in (111.0, 222.0)


def test_a_user_with_no_lookup_access_is_refused(client, db, world):
    nobody = _user(db, "sec2.none@premnathrail.com", ["crm:organizations:view"])
    r = client.get(f"{IR}/price-history", params={"store_item_id": world["item"].id}, headers=_hdr(nobody))
    assert r.status_code == 403 and "Vendors" in r.json()["detail"]


# -- AZB-6 -------------------------------------------------------------------

def _charge(db, po):
    db.add(P2PPOCharge(purchase_order_id=po.id, charge_type="freight", basis="value", amount=500.0))
    db.commit()


def test_charges_blank_rates_without_the_po_prices_switch(client, db, world):
    po = world["pos"]["a"]
    _charge(db, po)
    viewer = _user(db, "sec2.chg.np@premnathrail.com", _PO_NO_PRICES)
    po.created_by_id = viewer.id
    db.commit()
    r = client.get(f"{PO_URL}/{po.id}/charges", headers=_hdr(viewer))
    assert r.status_code == 200, r.text
    body = r.json()
    line = body["lines"][0]
    assert (line["po_rate"], line["landed_rate"], line["allocated"]) == (None, None, None)
    assert body["total_planned"] is None and body["charges"][0]["amount"] is None
    assert line["item_name"] == "Bearing" and line["quantity"] == 10  # the rest of the page still works


def test_charges_show_rates_to_a_price_holder_in_scope(client, db, world):
    po = world["pos"]["a"]
    _charge(db, po)
    r = client.get(f"{PO_URL}/{po.id}/charges", headers=_hdr(world["buyers"]["a"]))
    assert r.status_code == 200, r.text
    line = r.json()["lines"][0]
    assert line["po_rate"] == 111.0 and line["allocated"] == 500.0 and line["landed_rate"] == pytest.approx(161.0)


def test_charges_of_another_buyers_po_are_refused_with_the_scope_reason(client, db, world):
    r = client.get(f"{PO_URL}/{world['pos']['b'].id}/charges", headers=_hdr(world["buyers"]["a"]))
    assert r.status_code == 403
    assert "outside your data access" in r.json()["detail"] and "Role & Permissions" in r.json()["detail"]


def test_strip_prices_masks_nested_model_lists_and_keeps_other_fields():
    """Regression (Phase 2 review H-1): a pydantic response with a nested
    non-nullable list of line models must have the line prices blanked, and
    non-price fields must survive."""
    from pydantic import BaseModel, Field
    from app.modules.p2p.pricing import strip_prices

    class Line(BaseModel):
        description: str | None = None
        unit_price: float | None = None

    class Doc(BaseModel):
        title: str | None = None
        total_amount: float | None = None
        items: list[Line] = Field(default_factory=list)

    d = Doc(title="PO-1", total_amount=500.0, items=[Line(description="Bolt", unit_price=5.0)])
    strip_prices(d)
    assert d.title == "PO-1" and d.items[0].description == "Bolt"
    assert d.items[0].unit_price is None


def test_for_item_and_item_overview_show_only_pos_inside_the_callers_scope(client, db, world):
    """M-4: last PO / PO count in the item-rate lookups follow the Procurement data scope like price-history."""
    a = world["buyers"]["a"]
    params = {"store_item_id": world["item"].id}
    last = client.get(f"{IR}/for-item", params=params, headers=_hdr(a)).json()["last_po"]
    assert last["po_number"] == "PO-SEC2-A" and last["unit_price"] == 111.0
    rows = client.get(f"{IR}/item-overview", params=params, headers=_hdr(a)).json()["vendors"]
    assert [(r["last_po"]["po_number"], r["po_count"]) for r in rows] == [("PO-SEC2-A", 1)]
    assert "PO-SEC2-B" not in client.get(f"{IR}/item-overview", params=params, headers=_hdr(a)).text
    admin = _user(db, "sec2.m4admin@premnathrail.com", [], role="admin")
    all_rows = client.get(f"{IR}/item-overview", params=params, headers=_hdr(admin)).json()["vendors"]
    assert [r["po_count"] for r in all_rows] == [2]
