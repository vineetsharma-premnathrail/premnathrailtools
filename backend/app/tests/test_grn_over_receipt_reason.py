"""Receiving more than the PO has pending (owner, 2026-12-09): no automatic Before-PO receipt any more - the GRN line takes
the full quantity, but only with the store's reason on that line, and only up to Procurement > Settings >
grn_extra_tolerance_pct of the ordered quantity."""
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.module_setting import ModuleSetting
from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt, P2PGoodsReceiptItem
from app.modules.store.models.pre_po_receipt import StorePrePoReceipt
from app.modules.store.models.stock_balance import StoreStockBalance
from app.tests.p2p_workflow_helpers import master_item
from app.tests.test_p2p_item_master_link import GRN, _po_for, _store
from app.tests.test_p2p_requests import (  # noqa: F401 - _sqlite_number_series is an autouse fixture
    _approve_and_raise_po, _create_pr, _purchaser, _requester, _sqlite_number_series, auth_header, make_user,
)


def _setup(client, db, tag, pct=None, no_limit=False):
    # The "no limit" switch is ON by default since 2026-12-09; these tests check the % rule, so they turn it off.
    db.add(ModuleSetting(module_key="p2p", key="grn_extra_no_limit", value=no_limit))
    db.commit()
    if pct is not None:
        db.add(ModuleSetting(module_key="p2p", key="grn_extra_tolerance_pct", value=pct))
        db.commit()
    item = master_item(db, f"Spring {tag}", code=f"GO-{tag}", uom="NOS")
    loc = _store(db, f"GO{tag}")
    requester = _requester(db, f"go.req.{tag}@premnathrail.com")
    pr = _create_pr(client, requester, items=[{"store_item_id": item.id, "quantity": 5, "project_inhouse": "Project"}])
    buyer = _purchaser(db, f"go.buyer.{tag}@premnathrail.com")
    _approve_and_raise_po(client, db, pr, buyer)  # PO of 5
    po = _po_for(client, buyer, pr["id"])
    admin = make_user(db, f"go.admin.{tag}@premnathrail.com", role="admin")
    return item, loc, po, admin, pr


def _grn(client, user, po, loc, qty, **line):
    return client.post(GRN, json={
        "purchase_order_id": po["id"], "store_location_id": loc.id,
        "vendor_invoice_number": "INV-77", "vendor_invoice_date": po["po_date"],
        "items": [{"po_item_id": po["items"][0]["id"], "received_quantity": qty, "invoice_quantity": qty, **line}],
    }, headers=auth_header(user))


def test_extra_needs_a_reason_and_then_the_grn_takes_it_all(client, db):
    item, loc, po, admin, pr = _setup(client, db, "A", pct=20)
    r = _grn(client, admin, po, loc, 6)
    assert r.status_code == 422 and "reason" in r.json()["detail"] and "5" in r.json()["detail"]
    assert db.query(P2PGoodsReceipt).count() == 0
    r = _grn(client, admin, po, loc, 6, over_receipt_reason="  Vendor sent a spare unit, kept for the build ")
    assert r.status_code == 200, r.text
    line = r.json()["items"][0]
    assert line["received_quantity"] == 6 and line["over_receipt_reason"] == "Vendor sent a spare unit, kept for the build"
    assert db.query(StorePrePoReceipt).count() == 0  # no automatic Before-PO receipt
    assert db.query(P2PGoodsReceiptItem).one().over_receipt_reason == "Vendor sent a spare unit, kept for the build"
    audit = db.query(AuditLog).filter_by(entity_type="p2p_request", entity_id=pr["id"], action="grn_over_receipt").one()
    assert "Vendor sent a spare unit" in audit.summary
    db.expire_all()
    assert db.query(StoreStockBalance).filter_by(item_id=item.id, location_id=loc.id).one().on_hand_qty == 6


def test_up_to_pending_needs_no_reason(client, db):
    _item, loc, po, admin, _pr = _setup(client, db, "B")
    assert _grn(client, admin, po, loc, 5).status_code == 200


def test_above_the_allowed_percent_is_refused_even_with_a_reason(client, db):
    _item, loc, po, admin, _pr = _setup(client, db, "C")  # default 10%: 5.5 at most on 5 ordered
    r = _grn(client, admin, po, loc, 6, over_receipt_reason="Sent extra")
    assert r.status_code == 409 and "10%" in r.json()["detail"] and "5.5" in r.json()["detail"]
    assert db.query(P2PGoodsReceipt).count() == 0


def test_zero_percent_never_takes_extra(client, db):
    _item, loc, po, admin, _pr = _setup(client, db, "D", pct=0)
    r = _grn(client, admin, po, loc, 5.2, over_receipt_reason="Sent extra")
    assert r.status_code == 409 and "switched off" in r.json()["detail"]


def test_no_limit_switch_takes_any_extra_without_a_reason(client, db):
    # Owner, 2026-12-09: "koi rule nahi abhi, sab allow" - the default setting.
    item, loc, po, admin, _pr = _setup(client, db, "E", no_limit=True)
    r = _grn(client, admin, po, loc, 12)  # 12 on a PO of 5, far above 10%, no reason
    assert r.status_code == 200, r.text
    assert r.json()["items"][0]["received_quantity"] == 12
    db.expire_all()
    assert db.query(StoreStockBalance).filter_by(item_id=item.id, location_id=loc.id).one().on_hand_qty == 12
