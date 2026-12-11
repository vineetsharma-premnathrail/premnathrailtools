"""Quality (live incoming-inspection slice) record actions, 2026-12-10: edit lot details, unassign,
clear a result row, send results back, admin reopen / cancel with reason, photo edit, settings reset,
master edits. Normal users keep the ERP locks; an admin may override them with a reason (audited)."""
import pytest

from app.modules.main.models.audit_log import AuditLog
from app.modules.quality.models.characteristic import QualityCharacteristic
from app.modules.quality.models.lot_attachment import QualityLotPhoto
from app.modules.quality.models.masters import QualityMasterValue
from app.modules.quality.services.lots import create_lot
from app.modules.store.services.stock_ledger import post_stock_transaction
from app.tests.test_quality_phase1 import Q, approved_plan, balance, defect, hdr, make_user, setup_item

L = f"{Q}/inspection-lots"


@pytest.fixture(autouse=True)
def _sqlite_number_series(monkeypatch):
    monkeypatch.setattr("app.modules.p2p.service._lock_number_series", lambda db, prefix: None)


@pytest.fixture
def people(db):
    defect(db)
    return {
        "insp": make_user(db, "qra.insp@x.com", quality_role="inspector"),
        "eng": make_user(db, "qra.eng@x.com", quality_role="engineer"),
        "head": make_user(db, "qra.head@x.com", quality_role="head"),
        "admin": make_user(db, "qra.admin@x.com", role="admin"),
        "viewer": make_user(db, "qra.viewer@x.com", apps=(), granular_permissions=["quality:dashboard:view", "quality:inspection_lots:view",
                                                                                   "quality:settings:view"]),
    }


def _manual_lot(client, db, people, qty=10, plan=True):
    item, loc = setup_item(db)
    if plan:
        approved_plan(client, db, item, people["eng"], people["head"], inspection_type="stock_reinspection")
    post_stock_transaction(db, item_id=item.id, location_id=loc.id, transaction_type="receipt", quantity=qty + 10)
    db.commit()
    r = client.post(L, json={"inspection_type": "stock_reinspection", "item_id": item.id, "quantity": qty,
                             "location_id": loc.id, "take_from_free": True, "vendor_name": None}, headers=hdr(people["eng"]))
    assert r.status_code == 200, r.text
    return r.json(), item, loc


def _record_and_submit(client, lot, user, submit=True):
    entries = []
    for res in lot["results"]:
        if res["char_type"] == "variable":
            entries.append({"result_id": res["id"], "measured_values": [50.0] * min(res["sample_size"], 2)})
        else:
            entries.append({"result_id": res["id"], "defects_found": 0})
    r = client.post(f"{L}/{lot['id']}/results", json={"entries": entries}, headers=hdr(user))
    assert r.status_code == 200, r.text
    if submit:
        r = client.post(f"{L}/{lot['id']}/submit-results", headers=hdr(user))
        assert r.status_code == 200, r.text
    return r.json()


def _audits(db, action):
    db.expire_all()
    return db.query(AuditLog).filter(AuditLog.action == action).all()


# --- B: lot details ----------------------------------------------------------

def test_manual_lot_details_edit_moves_stock_and_is_audited(client, db, people):
    lot, item, loc = _manual_lot(client, db, people)
    r = client.patch(f"{L}/{lot['id']}", json={"quantity": 14, "vendor_name": "Acme", "remarks": "recount"}, headers=hdr(people["insp"]))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["quantity"] == 14 and d["vendor_name"] == "Acme" and d["remarks"] == "recount"
    b = balance(db, item, loc)
    assert (b.quality_qty, b.on_hand_qty) == (14, 6)
    r = client.patch(f"{L}/{lot['id']}", json={"quantity": 8}, headers=hdr(people["insp"]))
    assert r.status_code == 200, r.text
    b = balance(db, item, loc)
    assert (b.quality_qty, b.on_hand_qty) == (8, 12)
    assert _audits(db, "update")
    # Batch can't change while stock is held under the old batch.
    r = client.patch(f"{L}/{lot['id']}", json={"batch_number": "H-9"}, headers=hdr(people["insp"]))
    assert r.status_code == 409 and "batch" in r.json()["detail"]
    # Viewer: no Edit.
    r = client.patch(f"{L}/{lot['id']}", json={"remarks": "x"}, headers=hdr(people["viewer"]))
    assert r.status_code == 403


def test_grn_lot_details_are_refused_with_reason(client, db, people):
    item, loc = setup_item(db)
    lot = create_lot(db, inspection_type="incoming", source_type="grn", item=item, quantity=5, location_id=loc.id,
                     user_id=people["eng"].id, receive_into_quality=True, source_reference="GRN-RA-1")
    db.commit()
    r = client.patch(f"{L}/{lot.id}", json={"quantity": 4}, headers=hdr(people["eng"]))
    assert r.status_code == 409 and "GRN-RA-1" in r.json()["detail"]


def test_quantity_locked_once_results_are_recorded(client, db, people):
    lot, _, _ = _manual_lot(client, db, people)
    _record_and_submit(client, lot, people["insp"], submit=False)
    r = client.patch(f"{L}/{lot['id']}", json={"quantity": 9}, headers=hdr(people["insp"]))
    assert r.status_code == 409 and "Clear the recorded rows" in r.json()["detail"]


# --- C: unassign ---------------------------------------------------------------

def test_inspector_can_be_unassigned(client, db, people):
    lot, _, _ = _manual_lot(client, db, people)
    r = client.post(f"{L}/{lot['id']}/assign", json={"user_id": people["insp"].id}, headers=hdr(people["eng"]))
    assert r.status_code == 200 and r.json()["assigned_to_id"] == people["insp"].id
    r = client.post(f"{L}/{lot['id']}/assign", json={"user_id": None}, headers=hdr(people["eng"]))
    assert r.status_code == 200 and r.json()["assigned_to_id"] is None


# --- B: clear a row, send results back ---------------------------------------------

def test_clear_row_and_recall_results(client, db, people):
    lot, _, _ = _manual_lot(client, db, people)
    d = _record_and_submit(client, lot, people["insp"], submit=False)
    rid = d["results"][0]["id"]
    r = client.post(f"{L}/{lot['id']}/results/{rid}/clear", headers=hdr(people["insp"]))
    assert r.status_code == 200, r.text
    row = next(x for x in r.json()["results"] if x["id"] == rid)
    assert row["result"] is None and row["measured_values"] is None
    cleared = _audits(db, "clear_result")
    assert len(cleared) == 1 and cleared[0].performed_by_id == people["insp"].id
    assert '"result": "pass"' in cleared[0].old_value and f'"result_id": {rid}' in cleared[0].old_value
    d = _record_and_submit(client, lot, people["insp"])
    assert d["status"] == "results_recorded"
    # Inspector holds no Approve: can't send it back.
    r = client.post(f"{L}/{lot['id']}/recall-results", json={"reason": "wrong gauge"}, headers=hdr(people["insp"]))
    assert r.status_code == 403
    r = client.post(f"{L}/{lot['id']}/recall-results", json={"reason": "wrong gauge"}, headers=hdr(people["eng"]))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "in_inspection" and "wrong gauge" in r.json()["remarks"]
    assert _audits(db, "recall_results")
    # Admin may also send back.
    r = client.post(f"{L}/{lot['id']}/submit-results", headers=hdr(people["insp"]))
    assert r.status_code == 200, r.text
    r = client.post(f"{L}/{lot['id']}/recall-results", json={"reason": "admin check"}, headers=hdr(people["admin"]))
    assert r.status_code == 200, r.text


# --- L: admin reopen a decided lot ---------------------------------------------------

def test_admin_reopens_decided_manual_lot_and_stock_is_reversed(client, db, people):
    lot, item, loc = _manual_lot(client, db, people)
    _record_and_submit(client, lot, people["insp"])
    r = client.post(f"{L}/{lot['id']}/decision", json={"decision": "accept"}, headers=hdr(people["head"]))
    assert r.status_code == 200, r.text
    b = balance(db, item, loc)
    assert (b.quality_qty, b.on_hand_qty) == (0, 20)
    # Normal user: the ERP lock stands.
    r = client.post(f"{L}/{lot['id']}/admin-reopen", json={"override_reason": "wrong decision recorded"}, headers=hdr(people["head"]))
    assert r.status_code == 403 and "re-inspection" in r.json()["detail"]
    # Admin without a real reason.
    r = client.post(f"{L}/{lot['id']}/admin-reopen", json={"override_reason": "oops"}, headers=hdr(people["admin"]))
    assert r.status_code == 422
    r = client.post(f"{L}/{lot['id']}/admin-reopen", json={"override_reason": "Wrong lot was accepted by mistake"}, headers=hdr(people["admin"]))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "results_recorded" and d["decision"] is None and d["accepted_qty"] is None
    b = balance(db, item, loc)
    assert (b.quality_qty, b.on_hand_qty) == (10, 10)
    assert _audits(db, "admin_override_reopen")
    # A fresh decision works again.
    r = client.post(f"{L}/{lot['id']}/decision", json={"decision": "reject"}, headers=hdr(people["head"]))
    assert r.status_code == 200, r.text
    b = balance(db, item, loc)
    assert (b.quality_qty, b.quarantine_qty) == (0, 10)


def test_admin_reopen_refused_when_no_clean_reversal(client, db, people):
    item, loc = setup_item(db)
    lot = create_lot(db, inspection_type="incoming", source_type="grn", item=item, quantity=5, location_id=loc.id,
                     user_id=people["eng"].id, receive_into_quality=True, source_reference="GRN-RA-2")
    lot.status, lot.decision, lot.accepted_qty, lot.rejected_qty = "decision_made", "accept", 5, 0
    db.commit()
    r = client.post(f"{L}/{lot.id}/admin-reopen", json={"override_reason": "Wrong lot was accepted by mistake"}, headers=hdr(people["admin"]))
    assert r.status_code == 409 and "GRN-RA-2" in r.json()["detail"]


# --- L: admin cancel of a non-manual lot ------------------------------------------------

def test_admin_cancels_gate_lot_without_stock_only(client, db, people):
    item, loc = setup_item(db)
    gate = create_lot(db, inspection_type="in_process", source_type="work_order_operation", item=item, quantity=2, location_id=None,
                      user_id=people["eng"].id, source_reference="WO-1 op 20")
    stocked = create_lot(db, inspection_type="incoming", source_type="grn", item=item, quantity=5, location_id=loc.id,
                         user_id=people["eng"].id, receive_into_quality=True, source_reference="GRN-RA-3")
    from app.modules.production.models.work_order import ProductionWorkOrderOperation
    op = ProductionWorkOrderOperation(work_order_id=1, sequence=20, operation_name="Weld", requires_inspection=True, quality_lot_id=gate.id)
    db.add(op)
    db.commit()
    r = client.post(f"{L}/{gate.id}/cancel", json={"reason": "Operation was re-planned"}, headers=hdr(people["eng"]))
    assert r.status_code == 403
    r = client.post(f"{L}/{gate.id}/cancel", json={"reason": "Operation was re-planned", "override_reason": "Operation was re-planned"},
                    headers=hdr(people["admin"]))
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert _audits(db, "admin_override_cancel")
    # The gate is released (not left "rejected"): Production can request a fresh inspection.
    db.expire_all()
    assert db.get(ProductionWorkOrderOperation, op.id).quality_lot_id is None
    # A no-stock lot whose source record waits for its decision (e.g. a Before-PO line) is never cancelled, admin included.
    waiting = create_lot(db, inspection_type="incoming", source_type="pre_po_receipt", item=item, quantity=3, location_id=None,
                         user_id=people["eng"].id, receive_into_quality=True, source_reference="BPO-RA-1")
    db.commit()
    r = client.post(f"{L}/{waiting.id}/cancel", json={"reason": "Received twice", "override_reason": "Received twice by mistake"},
                    headers=hdr(people["admin"]))
    assert r.status_code == 409 and "BPO-RA-1" in r.json()["detail"] and "waits for this lot's decision" in r.json()["detail"]
    r = client.post(f"{L}/{stocked.id}/cancel", json={"reason": "Received twice", "override_reason": "Received twice by mistake"},
                    headers=hdr(people["admin"]))
    assert r.status_code == 409 and "stock" in r.json()["detail"]


# --- B: photo caption / characteristic --------------------------------------------------

def test_photo_caption_edit_by_uploader_only(client, db, people):
    lot, _, _ = _manual_lot(client, db, people)
    ph = QualityLotPhoto(lot_id=lot["id"], file_name="a.jpg", file_path="x/a.jpg", uploaded_by_id=people["insp"].id)
    db.add(ph)
    db.commit()
    rid = lot["results"][0]["id"]
    r = client.patch(f"{L}/{lot['id']}/photos/{ph.id}", json={"caption": "Crack at weld", "result_id": rid}, headers=hdr(people["insp"]))
    assert r.status_code == 200, r.text
    p = r.json()["photos"][0]
    assert p["caption"] == "Crack at weld" and p["result_id"] == rid
    r = client.patch(f"{L}/{lot['id']}/photos/{ph.id}", json={"caption": "x"}, headers=hdr(people["eng"]))
    assert r.status_code == 403
    r = client.patch(f"{L}/{lot['id']}/photos/{ph.id}", json={"result_id": 999999}, headers=hdr(people["insp"]))
    assert r.status_code == 422


# --- D: settings reset -------------------------------------------------------------------

def test_settings_reset_to_default(client, db, people):
    r = client.put(f"{Q}/settings", json={"values": {"lot_waiting_days": 7}}, headers=hdr(people["head"]))
    assert r.status_code == 200 and r.json()["values"]["lot_waiting_days"] == 7
    r = client.post(f"{Q}/settings/reset", json={"keys": ["lot_waiting_days"]}, headers=hdr(people["viewer"]))
    assert r.status_code == 403
    r = client.post(f"{Q}/settings/reset", json={"keys": ["nope"]}, headers=hdr(people["head"]))
    assert r.status_code == 422
    r = client.post(f"{Q}/settings/reset", json={"keys": ["lot_waiting_days"]}, headers=hdr(people["head"]))
    assert r.status_code == 200 and r.json()["values"]["lot_waiting_days"] == 2


# --- A: master edits ---------------------------------------------------------------------

def test_master_edits(client, db, people):
    ch = QualityCharacteristic(code="RA-DIA", name="Dia", char_type="variable", classification="minor")
    db.add(ch)
    db.commit()
    r = client.patch(f"{Q}/masters/characteristics/{ch.id}", json={"name": "Bore dia", "description": "As per drawing", "unit": "mm"},
                     headers=hdr(people["eng"]))
    assert r.status_code == 200 and r.json()["description"] == "As per drawing"
    r = client.patch(f"{Q}/masters/characteristics/{ch.id}", json={"name": "x"}, headers=hdr(people["insp"]))
    assert r.status_code == 403
    v = QualityMasterValue(list_key="inspection_agencies", value="rites", label="RITES", sort_order=10)
    db.add(v)
    db.commit()
    r = client.patch(f"{Q}/masters/values/{v.id}", json={"label": "  "}, headers=hdr(people["head"]))
    assert r.status_code == 422
    r = client.patch(f"{Q}/masters/values/{v.id}", json={"label": "RITES Ltd", "sort_order": 5}, headers=hdr(people["head"]))
    assert r.status_code == 200 and r.json()["label"] == "RITES Ltd" and r.json()["sort_order"] == 5
    r = client.patch(f"{Q}/masters/values/{v.id}", json={"label": "Other"}, headers=hdr(people["eng"]))
    assert r.status_code == 403
