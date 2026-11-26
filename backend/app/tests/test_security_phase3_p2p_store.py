"""Security review 2026-11-26, Phase 3 (Procurement / Store / Quality / Production):

  BIZ-1   PO amendment workflow starts with the PO workflow's on/off state; refused while PO approval is ON and
          the amendment workflow is OFF (the engine would auto-approve it)
  BIZ-7   a service entry can't be accepted by the person who recorded it
  BIZ-10  expected delivery / terms / internal order of a PO that left draft are not edited in place
  FIN-7   Procurement can't lift a block Finance put on a vendor
  AZB-2r  default price reads the PO history inside the caller's data scope
  AZB-9   job-work PO lines: scoped POs, no rate in the label, rate only for price / stock-value holders
  AZB-10  Return-to-Vendor rate / value blanked without PO prices or stock values
  AZB-11  Before-PO receipt rate masked; Procurement-side receipt files follow the receipt's plant / PO scope
  AZB-12  manual NCR "block stock" needs the store's plant in the raiser's Store data access
  AZB-13  batch status / TC and item plant rows need the plant
  AZB-15  work order plant and machine / project are scope-checked
  AZB-8q  Quality inspection-call contract lookups and PUT follow the Projects scope
"""
from datetime import date

import pytest
from fastapi import HTTPException

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.modules.accounts.models.vendor import Vendor
from app.modules.erp.models.project import Project
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.services import approval_engine as engine
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.p2p.models.service_entry import P2PServiceEntry
from app.modules.store.models.batch import StoreBatch
from app.modules.store.models.item import StoreItem
from app.modules.store.models.location import StoreLocation
from app.modules.store.services.stock_ledger import post_stock_transaction
from app.tests.p2p_workflow_helpers import set_po_workflow


def _hdr(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _user(db, email, grants=(), role="user", branch_id=None):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, granular_permissions=list(grants), branch_id=branch_id)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _plants(db):
    a = Branch(name="Plant A", code="SEC3-A")
    b = Branch(name="Plant B", code="SEC3-B")
    db.add_all([a, b])
    db.commit()
    return a, b


def _store(db, code, branch):
    loc = StoreLocation(name=f"Store {code}", code=code, branch_id=branch.id)
    db.add(loc)
    db.commit()
    return loc


def _item(db, code="SEC3-I1"):
    item = StoreItem(item_code=code, item_name=f"Item {code}", uom="Nos", item_type="raw_material")
    db.add(item)
    db.commit()
    return item


def _po(db, number, created_by_id=None, status="issued", source="tally", rate=100.0, service=False):
    vendor = db.query(Vendor).filter_by(code="V-SEC3").first()
    if vendor is None:
        vendor = Vendor(code="V-SEC3", name="Phase3 Vendor", status="active")
        db.add(vendor)
        db.commit()
    item = _item(db, f"SEC3-{number}")
    po = P2PPurchaseOrder(po_number=number, po_date=date.today(), status=status, source=source, vendor_id=vendor.id,
                          vendor_name=vendor.name, created_by_id=created_by_id)
    db.add(po)
    db.flush()
    line = P2PPurchaseOrderItem(purchase_order_id=po.id, store_item_id=item.id, item_name=item.item_name, quantity=10,
                                unit_price=rate, unit="Nos", item_category="service" if service else "stock")
    db.add(line)
    db.commit()
    return po, line


# -- BIZ-1 -------------------------------------------------------------------

def test_amendment_workflow_inherits_the_po_workflow_state_and_is_refused_when_it_differs(db):
    from app.modules.p2p import po_amendments
    from app.modules.p2p.approvals import PO_KEY

    actor = _user(db, "sec3.admin@premnathrail.com", role="admin")
    approver = _user(db, "sec3.approver@premnathrail.com")
    set_po_workflow(db, [approver.id], actor)  # PO approval ON
    assert engine.ensure_workflow(db, PO_KEY).is_active is True

    po_amendments.seed_workflow(db)
    assert engine.ensure_workflow(db, po_amendments.AMEND_KEY).is_active is True  # born ON like the PO workflow
    po_amendments.ensure_matches_po_workflow(db)  # same state: fine

    engine.ensure_workflow(db, po_amendments.AMEND_KEY).is_active = False  # later switched off by hand
    db.commit()
    with pytest.raises(HTTPException) as e:
        po_amendments.ensure_matches_po_workflow(db)
    assert e.value.status_code == 409 and "Purchase order amendment" in e.value.detail and "switch" in e.value.detail

    engine.ensure_workflow(db, PO_KEY).is_active = False  # PO approval off too: nothing to bypass
    db.commit()
    po_amendments.ensure_matches_po_workflow(db)


# -- BIZ-7 -------------------------------------------------------------------

def test_service_entry_creator_cannot_accept_it_but_another_approver_can(client, db):
    grants = ["p2p:purchase_orders:view", "p2p:purchase_orders:approve"]
    maker = _user(db, "sec3.maker@premnathrail.com", grants)
    checker = _user(db, "sec3.checker@premnathrail.com", grants)
    po, line = _po(db, "PO-SEC3-SE", created_by_id=maker.id, service=True)
    entry = P2PServiceEntry(ses_number="SES-SEC3-1", purchase_order_id=po.id, po_item_id=line.id, service_date=date.today(),
                            quantity=2, status="draft", created_by_id=maker.id)
    db.add(entry)
    db.commit()
    r = client.post(f"/api/v1/p2p/service-entries/{entry.id}/accept", headers=_hdr(maker))
    assert r.status_code == 403 and "recorded service entry" in r.json()["detail"] and "another user" in r.json()["detail"]
    db.expire_all()
    assert db.get(P2PServiceEntry, entry.id).status == "draft"
    r = client.post(f"/api/v1/p2p/service-entries/{entry.id}/accept", headers=_hdr(checker))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "accepted"


# -- BIZ-10 ------------------------------------------------------------------

def test_released_po_delivery_fields_are_not_edited_in_place(client, db):
    editor = _user(db, "sec3.poedit@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:edit"])
    po, _ = _po(db, "PO-SEC3-ED", created_by_id=editor.id, status="issued")
    r = client.patch(f"/api/v1/p2p/purchase-orders/{po.id}", json={"delivery_terms": "Ex-works, pay on delivery"}, headers=_hdr(editor))
    assert r.status_code == 409
    assert "delivery terms" in r.json()["detail"] and "amendment" in r.json()["detail"]
    r = client.patch(f"/api/v1/p2p/purchase-orders/{po.id}", json={"expected_delivery": "2030-01-01"}, headers=_hdr(editor))
    assert r.status_code == 409 and "expected delivery" in r.json()["detail"]
    db.expire_all()
    assert db.get(P2PPurchaseOrder, po.id).delivery_terms is None
    # Sending a value that does not change is not an edit.
    r = client.patch(f"/api/v1/p2p/purchase-orders/{po.id}", json={"delivery_terms": None}, headers=_hdr(editor))
    assert r.status_code == 200, r.text
    # A draft is still edited directly.
    draft, _ = _po(db, "PO-SEC3-DR", created_by_id=editor.id, status="draft")
    r = client.patch(f"/api/v1/p2p/purchase-orders/{draft.id}", json={"delivery_terms": "Net 30"}, headers=_hdr(editor))
    assert r.status_code == 200, r.text


# -- FIN-7 -------------------------------------------------------------------

def test_procurement_cannot_lift_a_finance_block_on_a_vendor(client, db):
    buyer = _user(db, "sec3.vbuyer@premnathrail.com", ["p2p:vendors:view", "p2p:vendors:edit"])
    finance = _user(db, "sec3.vfin@premnathrail.com", ["p2p:vendors:view", "p2p:vendors:edit", "accounts:vendors:view", "accounts:vendors:edit"])
    v = Vendor(code="V-SEC3-BLK", name="Blocked Vendor", status="blocked")
    db.add(v)
    db.commit()
    r = client.patch(f"/api/v1/p2p/vendors/{v.id}", json={"status": "active"}, headers=_hdr(buyer))
    assert r.status_code == 403 and "blocked" in r.json()["detail"] and "Finance" in r.json()["detail"]
    db.expire_all()
    assert db.get(Vendor, v.id).status == "blocked"
    # Editing something else on the blocked vendor, or re-sending 'blocked', is fine.
    r = client.patch(f"/api/v1/p2p/vendors/{v.id}", json={"city": "Pune", "status": "blocked"}, headers=_hdr(buyer))
    assert r.status_code == 200, r.text
    r = client.patch(f"/api/v1/p2p/vendors/{v.id}", json={"status": "active"}, headers=_hdr(finance))
    assert r.status_code == 200 and r.json()["status"] == "active"
    # Procurement may still block an active vendor.
    r = client.patch(f"/api/v1/p2p/vendors/{v.id}", json={"status": "blocked"}, headers=_hdr(buyer))
    assert r.status_code == 200


# -- AZB-2r ------------------------------------------------------------------

def test_default_price_reads_only_pos_in_the_callers_scope(client, db, monkeypatch):
    from app.modules.p2p import info_records as svc

    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    grants = ["p2p:vendors:view", "p2p:vendors.prices:view", "p2p:purchase_orders:view", "p2p:purchase_orders.prices:view"]
    a = _user(db, "sec3.dp.a@premnathrail.com", grants)
    b = _user(db, "sec3.dp.b@premnathrail.com", grants)
    item = _item(db, "SEC3-DP")
    vendor = Vendor(code="V-SEC3-DP", name="DP Vendor", status="active")
    db.add(vendor)
    db.commit()
    for owner, number, rate in ((a, "PO-DP-A", 111.0), (b, "PO-DP-B", 222.0)):
        po = P2PPurchaseOrder(po_number=number, po_date=date.today(), status="issued", source="tally", vendor_id=vendor.id,
                              vendor_name=vendor.name, created_by_id=owner.id)
        db.add(po)
        db.flush()
        db.add(P2PPurchaseOrderItem(purchase_order_id=po.id, store_item_id=item.id, item_name=item.item_name, quantity=1,
                                    unit_price=rate, unit="Nos", item_category="stock"))
    db.commit()
    assert svc.default_price(db, vendor.id, item.id) == 222.0  # internal callers see every PO
    assert svc.default_price(db, vendor.id, item.id, user=a) == 111.0
    r = client.get("/api/v1/p2p/info-records/default-price", params={"vendor_id": vendor.id, "store_item_id": item.id}, headers=_hdr(a))
    assert r.status_code == 200 and r.json()["unit_price"] == 111.0


# -- AZB-9 -------------------------------------------------------------------

def test_job_work_po_lines_are_scoped_and_rates_need_a_price_or_stock_value_grant(client, db, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    jw = ["store:issues:view", "store:issues.job_work_receipts:create"]
    plain = _user(db, "sec3.jw.plain@premnathrail.com", jw)
    priced = _user(db, "sec3.jw.priced@premnathrail.com", jw + ["store:items.stock_values:view"])
    po_own, _ = _po(db, "PO-JW-OWN", created_by_id=plain.id, rate=777.0)
    po_other, _ = _po(db, "PO-JW-OTHER", created_by_id=priced.id, rate=888.0)
    vendor_id = po_own.vendor_id
    r = client.get("/api/v1/store/job-work/po-lines", params={"vendor_id": vendor_id}, headers=_hdr(plain))
    assert r.status_code == 200, r.text
    rows = r.json()
    assert [x["po_number"] for x in rows] == ["PO-JW-OWN"]  # the other user's PO is outside the scope
    assert rows[0]["unit_price"] is None and "₹" not in rows[0]["label"] and "777" not in rows[0]["label"]
    r = client.get("/api/v1/store/job-work/po-lines", params={"vendor_id": vendor_id}, headers=_hdr(priced))
    rows = r.json()
    assert [x["po_number"] for x in rows] == ["PO-JW-OTHER"] and rows[0]["unit_price"] == 888.0 and "₹" not in rows[0]["label"]


# -- AZB-10 / AZB-11 ---------------------------------------------------------

def test_return_to_vendor_rates_are_blanked_without_price_or_stock_value_grants(db):
    from app.modules.p2p.routes.vendor_returns import _masked
    from app.modules.p2p.schemas.vendor_return import P2PVendorReturnItemResponse, P2PVendorReturnResponse

    def resp():
        return P2PVendorReturnResponse(
            id=1, rtv_number="RTV-1", purchase_order_id=1, goods_receipt_id=1, return_date=date.today(), reason="damaged", total_value=500.0,
            items=[P2PVendorReturnItemResponse(id=1, grn_item_id=1, item_name="Bar", source="accepted", quantity=5, unit_rate=100.0, value=500.0)])

    nobody = _user(db, "sec3.rtv.none@premnathrail.com", ["store:grn:view"])
    out = _masked(nobody, resp())
    assert out.total_value is None and out.items[0].unit_rate is None and out.items[0].value is None and out.items[0].quantity == 5
    pricey = _user(db, "sec3.rtv.po@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders.prices:view"])
    assert _masked(pricey, resp()).items[0].unit_rate == 100.0
    stocky = _user(db, "sec3.rtv.stock@premnathrail.com", ["store:items.stock_values:view"])
    assert _masked(stocky, resp()).total_value == 500.0


def test_before_po_receipt_rate_is_blanked_without_stock_values(db):
    from app.modules.store.routes.pre_po_receipts import _out
    from app.modules.store.schemas.pre_po_receipt import PrePoReceiptItemResponse, PrePoReceiptResponse

    def resp():
        return PrePoReceiptResponse(
            id=1, receipt_number="BPO-1", vendor_name="V", received_date=date.today(), status="pending_po",
            items=[PrePoReceiptItemResponse(id=1, store_item_id=1, item_name="Bar", quantity=3, unit_rate=42.0)])

    assert _out(_user(db, "sec3.bpo.none@premnathrail.com", ["store:grn:view"]), resp()).items[0].unit_rate is None
    assert _out(_user(db, "sec3.bpo.val@premnathrail.com", ["store:items.stock_values:view"]), resp()).items[0].unit_rate == 42.0


def test_procurement_side_before_po_files_follow_the_receipts_plant_scope(db, monkeypatch):
    from app.modules.p2p.routes.pre_po_receipts import _ensure_receipt_access
    from app.modules.store.models.pre_po_receipt import StorePrePoReceipt

    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "plant")
    a, b = _plants(db)
    store_b = _store(db, "SEC3-SB", b)
    buyer_a = _user(db, "sec3.bpo.a@premnathrail.com", ["p2p:purchase_orders:view"], branch_id=a.id)
    buyer_b = _user(db, "sec3.bpo.b@premnathrail.com", ["p2p:purchase_orders:view"], branch_id=b.id)
    vendor = Vendor(code="V-SEC3-BPO", name="BPO Vendor", status="active")
    db.add(vendor)
    db.commit()
    rec = StorePrePoReceipt(receipt_number="BPO-SEC3-1", vendor_id=vendor.id, vendor_name=vendor.name, received_date=date.today(),
                            store_location_id=store_b.id, status="pending_po", created_by_id=buyer_b.id)
    db.add(rec)
    db.commit()
    _ensure_receipt_access(db, buyer_b, rec)  # same plant: fine
    with pytest.raises(HTTPException) as e:
        _ensure_receipt_access(db, buyer_a, rec)
    assert e.value.status_code == 403 and "BPO-SEC3-1" in e.value.detail and "data access" in e.value.detail


# -- AZB-12 ------------------------------------------------------------------

def test_manual_ncr_block_stock_needs_the_stores_plant(db, monkeypatch):
    from app.modules.quality.services import ncr as ncr_service
    from app.modules.quality.services.settings import active_master_values

    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "plant")
    a, b = _plants(db)
    store_b = _store(db, "SEC3-NB", b)
    item = _item(db, "SEC3-NCR")
    raiser = _user(db, "sec3.ncr@premnathrail.com", ["quality:ncr:view", "quality:ncr:create"], branch_id=a.id)
    data = {"source": active_master_values(db, "ncr_sources")[0], "item_id": item.id, "location_id": store_b.id, "quantity": 2,
            "description": "Cracked", "block_stock": True}
    with pytest.raises(HTTPException) as e:
        ncr_service.create_manual(db, dict(data), raiser)
    assert e.value.status_code == 403 and "store" in e.value.detail.lower()
    db.rollback()
    from app.modules.quality.models.ncr import QualityNcr
    assert db.query(QualityNcr).count() == 0


# -- AZB-13 ------------------------------------------------------------------

def test_batch_status_and_tc_need_a_plant_that_holds_the_batch(db, monkeypatch):
    from app.modules.store.routes.batches import _ensure_batch_plant

    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "plant")
    a, b = _plants(db)
    store_b = _store(db, "SEC3-BB", b)
    item = _item(db, "SEC3-BATCH")
    batch = StoreBatch(item_id=item.id, batch_number="BT-SEC3-1", received_qty=5)
    db.add(batch)
    db.commit()
    post_stock_transaction(db, item_id=item.id, location_id=store_b.id, transaction_type="receipt", quantity=5,
                           transaction_date=date.today(), reference_type="manual", batch_number="BT-SEC3-1")
    db.commit()
    user_a = _user(db, "sec3.batch.a@premnathrail.com", ["store:stock:view"], branch_id=a.id)
    user_b = _user(db, "sec3.batch.b@premnathrail.com", ["store:stock:view"], branch_id=b.id)
    admin = _user(db, "sec3.batch.admin@premnathrail.com", role="admin")
    _ensure_batch_plant(db, user_b, batch)
    _ensure_batch_plant(db, admin, batch)
    with pytest.raises(HTTPException) as e:
        _ensure_batch_plant(db, user_a, batch)
    assert e.value.status_code == 403 and "BT-SEC3-1" in e.value.detail


def test_item_plant_rows_of_another_plant_are_not_changed_or_deleted(client, db, monkeypatch):
    from app.modules.store.models.item_plant import StoreItemPlant

    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "plant")
    a, b = _plants(db)
    item = _item(db, "SEC3-PLANT")
    db.add(StoreItemPlant(item_id=item.id, branch_id=b.id, mrp_type="reorder_point", procurement_type="buy", reorder_level=5))
    db.commit()
    user_a = _user(db, "sec3.plant.a@premnathrail.com", ["store:items:view", "store:items.plant_data:view", "store:items.plant_data:edit"],
                   branch_id=a.id)
    url = f"/api/v1/store/items/{item.id}/plants"
    r = client.put(url, json={"plants": []}, headers=_hdr(user_a))  # would delete plant B's row
    assert r.status_code == 403 and "Plant B" in r.json()["detail"]
    r = client.put(url, json={"plants": [{"branch_id": b.id, "reorder_level": 999}]}, headers=_hdr(user_a))
    assert r.status_code == 403 and "Plant B" in r.json()["detail"]
    db.expire_all()
    assert db.query(StoreItemPlant).filter_by(item_id=item.id, branch_id=b.id).one().reorder_level == 5
    # Own plant is fine.
    r = client.put(url, json={"plants": [{"branch_id": a.id, "reorder_level": 3}, {"branch_id": b.id, "reorder_level": 5}]}, headers=_hdr(user_a))
    assert r.status_code in (200, 422), r.text  # 422 only if a plant field rule rejects the sample; never 403
    assert r.status_code != 403


# -- AZB-15 ------------------------------------------------------------------

def test_work_order_plant_and_machine_must_be_in_the_users_scope(db, monkeypatch):
    from app.modules.production.routes.work_orders import _validate_refs

    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "plant")
    a, b = _plants(db)
    user_a = _user(db, "sec3.wo.a@premnathrail.com", ["production:work_orders:view", "production:work_orders:create"], branch_id=a.id)
    other = _user(db, "sec3.wo.other@premnathrail.com", branch_id=b.id)
    _validate_refs(db, {"branch_id": a.id}, user_a)
    with pytest.raises(HTTPException) as e:
        _validate_refs(db, {"branch_id": b.id}, user_a)
    assert e.value.status_code == 403 and "Plant B" in e.value.detail

    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    mine = Project(serial_number="SEC3-M1", created_by_id=user_a.id)
    theirs = Project(serial_number="SEC3-M2", created_by_id=other.id)
    db.add_all([mine, theirs])
    db.commit()
    _validate_refs(db, {"erp_project_id": mine.id}, user_a)
    with pytest.raises(HTTPException) as e:
        _validate_refs(db, {"erp_project_id": theirs.id}, user_a)
    assert e.value.status_code == 403 and "data access" in e.value.detail


# -- AZB-8q ------------------------------------------------------------------

def test_inspection_call_contract_lookups_and_put_follow_the_projects_scope(client, db, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    grants = ["quality:inspection_calls:view", "quality:inspection_calls:approve"]
    qa = _user(db, "sec3.qa@premnathrail.com", grants)
    other = _user(db, "sec3.qa.other@premnathrail.com")
    mine = Project(serial_number="SEC3-Q1", created_by_id=qa.id)
    theirs = Project(serial_number="SEC3-Q2", created_by_id=other.id)
    db.add_all([mine, theirs])
    db.commit()
    r = client.get("/api/v1/quality/inspection-calls/contracts", headers=_hdr(qa))
    assert r.status_code == 200, r.text
    assert [c["label"] for c in r.json()] == ["SEC3-Q1"]
    body = {"third_party_inspection_required": False, "inspection_agency": None}
    r = client.put(f"/api/v1/quality/inspection-calls/contracts/{theirs.id}", json=body, headers=_hdr(qa))
    assert r.status_code == 403 and "data access" in r.json()["detail"]
    r = client.put(f"/api/v1/quality/inspection-calls/contracts/{mine.id}", json=body, headers=_hdr(qa))
    assert r.status_code == 200, r.text


# -- Production pickers follow the same scopes the saves enforce -------------

def test_production_lookups_list_only_what_the_user_can_post_to(client, db, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "plant")
    a, b = _plants(db)
    _store(db, "SEC3-LA", a)
    _store(db, "SEC3-LB", b)
    user_a = _user(db, "sec3.lk.a@premnathrail.com", ["production:work_orders:view"], branch_id=a.id)
    r = client.get("/api/v1/production/lookups/locations", headers=_hdr(user_a))
    assert r.status_code == 200, r.text
    codes = [x["code"] for x in r.json()]
    assert "SEC3-LA" in codes and "SEC3-LB" not in codes

    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    other = _user(db, "sec3.lk.other@premnathrail.com")
    db.add_all([Project(serial_number="SEC3-LP1", created_by_id=user_a.id), Project(serial_number="SEC3-LP2", created_by_id=other.id)])
    db.commit()
    r = client.get("/api/v1/production/lookups/projects", headers=_hdr(user_a))
    assert r.status_code == 200, r.text
    assert [x["code"] for x in r.json()] == ["SEC3-LP1"]
