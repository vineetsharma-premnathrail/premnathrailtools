"""Editing a posted Material Issue (owner, 2026-12-10): the old lines' stock goes back and the new
lines are issued again under the same number; types that drive another module are refused."""
from app.modules.store.models.stock_balance import StoreStockBalance
from app.modules.store.models.stock_transaction import StoreStockTransaction
from app.tests.test_store_issue_form_standard import _h, _post, env  # noqa: F401 - env is a fixture

API = "/api/v1/store/material-issues"


def _on_hand(db, env) -> float:
    db.expire_all()
    return db.query(StoreStockBalance).filter_by(item_id=env["item"].id, location_id=env["loc"].id).one().on_hand_qty


def test_edit_quantity_moves_stock_and_keeps_number(client, db, env):
    r = _post(client, env, issue_type="production", project_text="PEW-83")
    assert r.status_code == 200, r.text
    issue = r.json()
    assert _on_hand(db, env) == 499
    got = client.get(f"{API}/{issue['id']}", headers=_h(env["keeper"])).json()
    assert got["edit_blocked_reason"] is None

    r = client.put(f"{API}/{issue['id']}", headers=_h(env["keeper"]), json={
        "project_text": "PEW-84", "remarks": "corrected", "reason": "Wrong quantity typed",
        "items": [{"item_id": env["item"].id, "quantity": 3, "remarks": "PEW-84"}]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["issue_number"] == issue["issue_number"]
    assert body["project_text"] == "PEW-84" and body["remarks"] == "corrected"
    assert [(ln["quantity"], ln["remarks"]) for ln in body["items"]] == [(3, "PEW-84")]
    assert _on_hand(db, env) == 497  # 500 - 3: the old 1 came back, 3 went out
    back = db.query(StoreStockTransaction).filter_by(reference_type="material_issue_edit", reference_number=issue["issue_number"]).all()
    assert [(t.transaction_type, t.quantity) for t in back] == [("return_in", 1)]


def test_edit_needs_a_reason_and_enough_stock(client, db, env):
    issue = _post(client, env, issue_type="production").json()
    r = client.put(f"{API}/{issue['id']}", headers=_h(env["keeper"]), json={
        "reason": "", "items": [{"item_id": env["item"].id, "quantity": 2}]})
    assert r.status_code == 422
    r = client.put(f"{API}/{issue['id']}", headers=_h(env["keeper"]), json={
        "reason": "more", "items": [{"item_id": env["item"].id, "quantity": 10_000}]})
    assert r.status_code == 409, r.text
    assert _on_hand(db, env) == 499  # nothing changed


def test_job_work_issue_cannot_be_edited(client, db, env):
    from datetime import date, timedelta
    r = _post(client, env, issue_type="job_work", vendor_id=env["vendor"].id, process="plating",
              expected_return_date=(date.today() + timedelta(days=10)).isoformat(), challan_number="JW-1")
    assert r.status_code == 200, r.text
    got = client.get(f"{API}/{r.json()['id']}", headers=_h(env["keeper"])).json()
    assert "job work" in got["edit_blocked_reason"]
    r = client.put(f"{API}/{got['id']}", headers=_h(env["keeper"]), json={
        "reason": "x", "items": [{"item_id": env["item"].id, "quantity": 2}]})
    assert r.status_code == 409
