"""Edit a GRN - also a completed one (owner, 2026-12-10): permission from Role & Permissions (Store > GRN > 'Edit a GRN' > Edit),
reason required, stock corrected at the PO rate (difference only, or moved whole on a store change), locked lines say why."""
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.module_setting import ModuleSetting
from app.modules.store.models.stock_transaction import StoreStockTransaction
from app.tests.test_grn_quality_check_flag import GRN, _bal, _grn
from app.tests.test_grn_quality_check_flag import _setup as _base_setup
from app.tests.test_p2p_item_master_link import _store
from app.tests.test_p2p_requests import _sqlite_number_series, auth_header  # noqa: F401 - autouse fixture
from app.tests.p2p_desk_helpers import plain_user


def _body(grn, reason="Store counted wrongly at the gate", **over):
    lines = over.pop("lines", None) or {}
    body = {k: grn.get(k) for k in ("store_location_id", "received_date", "remarks", "gate_entry_number", "gate_entry_at",
                                    "vendor_invoice_number", "vendor_invoice_date", "delivery_challan_number", "delivery_challan_date",
                                    "eway_bill_number", "vehicle_number", "transporter_name", "lr_number")}
    body["reason"] = reason
    body["items"] = [{"item_id": i["id"], "received_quantity": i["received_quantity"], "invoice_quantity": i["invoice_quantity"],
                      "bin_id": i["bin_id"], "remarks": i["remarks"], **lines.get(n, {})} for n, i in enumerate(grn["items"])]
    body.update(over)
    return body


def _setup(client, db, tag, items):
    """The shared GRN set-up, with the purchaser given Edit on Store > GRN (Role & Permissions decide who edits)."""
    out = _base_setup(client, db, tag, items)
    buyer = out[2]
    buyer.granular_permissions = list(buyer.granular_permissions or []) + ["store:grn:edit"]
    db.commit()
    return out


def _edit(client, user, grn, **kw):
    return client.put(f"{GRN}/{grn['id']}", json=_body(grn, **kw), headers=auth_header(user))


def test_completed_grn_quantity_lowered_and_raised_posts_only_the_difference(client, db):
    db.add(ModuleSetting(module_key="store", key="valuation_enabled", value=True))  # stock is valued at the PO rate
    db.commit()
    (item,), loc, buyer, po, pr = _setup(client, db, "E1", [("Washer", 10, False, False)])
    grn = _grn(client, buyer, po, loc, [8]).json()
    assert grn["status"] == "completed" and grn["items"][0]["qty_locked_reason"] is None
    r = _edit(client, buyer, grn, lines={0: {"received_quantity": 5}})
    assert r.status_code == 200, r.text
    assert r.json()["items"][0]["received_quantity"] == 5 and r.json()["items"][0]["accepted_quantity"] == 5
    assert _bal(db, item.id, loc.id).on_hand_qty == 5
    r = _edit(client, buyer, r.json(), lines={0: {"received_quantity": 7}})
    assert r.status_code == 200, r.text
    assert _bal(db, item.id, loc.id).on_hand_qty == 7
    rows = [(t.transaction_type, t.quantity, t.unit_cost) for t in db.query(StoreStockTransaction).filter_by(item_id=item.id).order_by(StoreStockTransaction.id)]
    assert rows == [("receipt", 8, 100), ("return_out", 3, 100), ("receipt", 2, 100)]
    audit = db.query(AuditLog).filter_by(entity_type="p2p_request", entity_id=pr["id"], action="grn_edited").all()
    assert len(audit) == 2 and "received 8 -> 5" in audit[0].summary and "Store counted wrongly" in audit[0].summary


def test_header_fields_and_store_change_move_the_stock(client, db):
    (item,), loc, buyer, po, _pr = _setup(client, db, "E2", [("Washer", 4, False, False)])
    grn = _grn(client, buyer, po, loc, [4]).json()
    other = _store(db, "E2B")
    r = _edit(client, buyer, grn, store_location_id=other.id, vehicle_number="mh12 ab 1234", lr_number="LR-9")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["store_location_id"] == other.id and out["vehicle_number"] == "MH12AB1234" and out["lr_number"] == "LR-9"
    assert _bal(db, item.id, loc.id).on_hand_qty == 0 and _bal(db, item.id, other.id).on_hand_qty == 4


def test_reason_is_required_and_nothing_changed_is_refused(client, db):
    _items, loc, buyer, po, _pr = _setup(client, db, "E3", [("Washer", 4, False, False)])
    grn = _grn(client, buyer, po, loc, [4]).json()
    r = _edit(client, buyer, grn, reason="", lines={0: {"received_quantity": 3}})
    assert r.status_code == 422 and "reason" in r.json()["detail"]
    r = _edit(client, buyer, grn)
    assert r.status_code == 422 and "Nothing was changed" in r.json()["detail"]


def test_without_the_edit_permission_it_is_refused(client, db):
    _items, loc, buyer, po, _pr = _setup(client, db, "E4", [("Washer", 4, False, False)])
    grn = _grn(client, buyer, po, loc, [4]).json()
    viewer = plain_user(db, "grn.viewer.e4@x.com", grants=("store:grn:view",))
    viewer.assigned_apps = ["store", "purchase"]
    db.commit()
    r = _edit(client, viewer, grn, lines={0: {"received_quantity": 3}})
    assert r.status_code == 403, r.text
    assert "Edit a GRN" in r.json()["detail"]
    editor = plain_user(db, "grn.editor.e4@x.com", grants=("store:grn:view", "store:grn:edit"))
    editor.assigned_apps = ["store", "purchase"]
    db.commit()
    r = _edit(client, editor, grn, lines={0: {"received_quantity": 3}})
    assert r.status_code == 200, r.text  # the tab's Edit carries the feature until the role customises it


def test_quality_lot_line_quantity_is_locked_with_the_reason(client, db):
    _items, loc, buyer, po, _pr = _setup(client, db, "E5", [("Brake block", 5, True, False)])
    grn = _grn(client, buyer, po, loc, [5]).json()
    assert "Quality inspection lot" in grn["items"][0]["qty_locked_reason"]
    r = _edit(client, buyer, grn, lines={0: {"received_quantity": 4}})
    assert r.status_code == 409 and "Quality inspection lot" in r.json()["detail"]
    ok = _edit(client, buyer, grn, lines={0: {"invoice_quantity": 5}})  # other fields stay editable
    assert ok.status_code == 200, ok.text


def test_over_the_po_needs_a_reason_and_issued_stock_cant_be_taken_back(client, db):
    db.add(ModuleSetting(module_key="p2p", key="grn_extra_no_limit", value=False))
    db.add(ModuleSetting(module_key="p2p", key="grn_extra_tolerance_pct", value=10))
    db.commit()
    (item,), loc, buyer, po, _pr = _setup(client, db, "E6", [("Washer", 10, False, False)])
    grn = _grn(client, buyer, po, loc, [10]).json()
    r = _edit(client, buyer, grn, lines={0: {"received_quantity": 50}})
    assert r.status_code == 409 and "more than the ordered" in r.json()["detail"]
    r = _edit(client, buyer, grn, lines={0: {"received_quantity": 11}})
    assert r.status_code == 422 and "reason for the extra" in r.json()["detail"]
    r = _edit(client, buyer, grn, lines={0: {"received_quantity": 11, "over_receipt_reason": "Vendor sent one spare"}})
    assert r.status_code == 200, r.text
    grn = r.json()
    # Take the stock out (issued) - then lowering the GRN can't take it back out.
    bal = _bal(db, item.id, loc.id)
    bal.on_hand_qty = 0
    db.commit()
    r = _edit(client, buyer, grn, lines={0: {"received_quantity": 2}})
    assert r.status_code == 409 and "can't be corrected" in r.json()["detail"]
    assert _bal(db, item.id, loc.id).on_hand_qty == 0


def test_pending_po_lines_carry_rates_only_for_those_who_may_see_them(client, db):
    _items, _loc, buyer, po, _pr = _setup(client, db, "E8", [("Washer", 5, False, False)])
    admin = plain_user(db, "grn.admin.e8@x.com")
    admin.role = "admin"
    keeper = plain_user(db, "grn.keeper.e8@x.com", grants=("store:grn:view",))
    keeper.assigned_apps = ["store"]
    db.commit()
    rows = client.get(f"{GRN}/pending-purchase-orders", headers=auth_header(admin)).json()
    line = next(p for p in rows if p["id"] == po["id"])["items"][0]
    assert line["net_price"] == 100 and line["rate"] == 100 and line["discount_pct"] is None
    rows = client.get(f"{GRN}/pending-purchase-orders", headers=auth_header(keeper)).json()
    for p in rows:
        for it in p["items"]:
            assert it["rate"] is None and it["net_price"] is None and it["discount_pct"] is None


def test_reversed_grn_cannot_be_edited(client, db):
    _items, loc, buyer, po, _pr = _setup(client, db, "E7", [("Washer", 5, False, False)])
    grn = _grn(client, buyer, po, loc, [5]).json()
    client.post(f"{GRN}/{grn['id']}/reverse", json={"reason": "wrong PO"}, headers=auth_header(buyer))
    got = client.get(f"{GRN}/{grn['id']}", headers=auth_header(buyer)).json()
    assert "reversed" in got["edit_blocked_reason"]
    r = _edit(client, buyer, got, lines={0: {"received_quantity": 4}})
    assert r.status_code == 409 and "reversed" in r.json()["detail"]
