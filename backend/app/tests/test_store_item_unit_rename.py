"""Item Master unit rename (owner, 2026-12-10): changing an item's unit shows everywhere.

Only a rename, same quantity (NOS to PCS): every PR / PO / GRN line of the item that still says the old unit takes the new
one; quantities and stock never move. Permission: Store > Items > 'Change an item's unit everywhere' (inherits Items Edit)."""
from app.modules.main.models.audit_log import AuditLog
from app.modules.p2p.models.goods_receipt import P2PGoodsReceiptItem
from app.modules.p2p.models.p2p_request_item import P2PRequestItem
from app.modules.p2p.models.purchase_order import P2PPurchaseOrderItem
from app.modules.store.models.item import StoreItem
from app.tests.test_grn_quality_check_flag import _bal, _grn
from app.tests.test_grn_quality_check_flag import _setup as _base_setup
from app.tests.test_p2p_requests import _sqlite_number_series, auth_header  # noqa: F401 - autouse fixture
from app.tests.p2p_desk_helpers import plain_user

ITEMS = "/api/v1/store/items"


def _units(db, item_id):
    db.expire_all()
    return (
        {r.unit for r in db.query(P2PRequestItem).filter_by(store_item_id=item_id)},
        {r.unit for r in db.query(P2PPurchaseOrderItem).filter_by(store_item_id=item_id)},
        {r.unit for r in db.query(P2PGoodsReceiptItem).filter_by(store_item_id=item_id)},
    )


def _editor(db, tag):
    u = plain_user(db, f"items.editor.{tag}@x.com", grants=("store:items:view", "store:items:edit"))
    u.assigned_apps = ["store"]
    db.commit()
    return u


def test_rename_updates_every_document_line_and_keeps_the_stock(client, db):
    (item,), loc, buyer, po, _pr = _base_setup(client, db, "U1", [("Washer", 6, False, False)])
    assert _grn(client, buyer, po, loc, [6]).status_code in (200, 201)
    db.query(P2PRequestItem).filter_by(store_item_id=item.id).update({"unit": "nos"})  # old typed case is still matched
    db.commit()
    user = _editor(db, "u1")

    # The plain edit refuses a unit change once stock exists, and says where to go.
    r = client.patch(f"{ITEMS}/{item.id}", json={"uom": "PCS"}, headers=auth_header(user))
    assert r.status_code == 409 and "Change unit" in r.json()["detail"]

    usage = client.get(f"{ITEMS}/{item.id}/unit-usage", headers=auth_header(user)).json()
    assert usage["uom"] == "NOS" and usage["has_stock_history"] is True
    assert {x["label"] for x in usage["lines"]} >= {"purchase requisition line", "PO line", "GRN line"}

    r = client.post(f"{ITEMS}/{item.id}/rename-unit", json={"new_uom": "pcs", "reason": "Vendor and store both count pieces"},
                    headers=auth_header(user))
    assert r.status_code == 200, r.text
    assert r.json()["uom"] == "PCS"
    assert _units(db, item.id) == ({"PCS"}, {"PCS"}, {"PCS"})
    assert _bal(db, item.id, loc.id).on_hand_qty == 6
    log = db.query(AuditLog).filter_by(entity_type="store_item", entity_id=item.id, action="unit_renamed").one()
    assert log.old_value == "NOS" and log.new_value == "PCS" and "GRN line" in log.summary and "pieces" in log.summary


def test_rename_needs_reason_a_new_unit_and_a_listed_unit(client, db):
    (item,), *_ = _base_setup(client, db, "U2", [("Bolt", 2, False, False)])
    user = _editor(db, "u2")
    url = f"{ITEMS}/{item.id}/rename-unit"
    r = client.post(url, json={"new_uom": "PCS", "reason": ""}, headers=auth_header(user))
    assert r.status_code == 422 and "why" in r.json()["detail"]
    r = client.post(url, json={"new_uom": "NOS", "reason": "Same unit again"}, headers=auth_header(user))
    assert r.status_code == 422 and "already in NOS" in r.json()["detail"]
    r = client.post(url, json={"new_uom": "BUCKETS", "reason": "Not a listed unit"}, headers=auth_header(user))
    assert r.status_code == 400 and "UOM dropdown" in r.json()["detail"]
    db.expire_all()
    assert db.get(StoreItem, item.id).uom == "NOS"


def test_rename_needs_items_edit_and_a_line_in_another_unit_is_left_alone(client, db):
    (item,), *_ = _base_setup(client, db, "U3", [("Nut", 3, False, False)])
    viewer = plain_user(db, "items.viewer.u3@x.com", grants=("store:items:view",))
    viewer.assigned_apps = ["store"]
    db.commit()
    r = client.post(f"{ITEMS}/{item.id}/rename-unit", json={"new_uom": "PCS", "reason": "Pieces, not numbers"},
                    headers=auth_header(viewer))
    assert r.status_code == 403
    db.query(P2PPurchaseOrderItem).filter_by(store_item_id=item.id).update({"unit": "BOX"})  # kept in another unit
    db.commit()
    r = client.post(f"{ITEMS}/{item.id}/rename-unit", json={"new_uom": "PCS", "reason": "Pieces, not numbers"},
                    headers=auth_header(_editor(db, "u3")))
    assert r.status_code == 200, r.text
    pr_units, po_units, _ = _units(db, item.id)
    assert pr_units == {"PCS"} and po_units == {"BOX"}


def test_unit_change_before_any_stock_also_updates_open_lines(client, db):
    (item,), *_ = _base_setup(client, db, "U4", [("Pin", 1, False, False)])
    r = client.patch(f"{ITEMS}/{item.id}", json={"uom": "PCS"}, headers=auth_header(_editor(db, "u4")))
    assert r.status_code == 200, r.text
    pr_units, po_units, _ = _units(db, item.id)
    assert pr_units == {"PCS"} and po_units == {"PCS"}
