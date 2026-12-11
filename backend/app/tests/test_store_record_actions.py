"""Store edit / cancel / reverse (2026-12-10): documents waiting for approval are edited and sent again;
posted ones are reversed only by an admin with a reason, and stock ends where it was."""
from app.modules.main.models.audit_log import AuditLog
from app.modules.store.models.stock_reservation import StoreStockReservation
from app.tests.test_cov_controls_store import API, _adjust, _h, _on_hand, _seed_stock, _user, env  # noqa: F401 — env is a fixture

ADJ = f"{API}/stock-adjustments"
RET = f"{API}/material-returns"


def _admin(db, tag="ra"):
    a = _user(db, f"{tag}.admin@premnathrail.com")
    a.role = "admin"
    db.commit()
    return a


def _overrides(db, action):
    db.expire_all()
    return db.query(AuditLog).filter(AuditLog.action == f"admin_override_{action}").count()


# ── Stock adjustment ────────────────────────────────────────────────────────

def test_pending_adjustment_is_edited_and_sent_again(client, db, env):  # noqa: F811
    _seed_stock(client, env, 20)
    adj = _adjust(client, env, env["keeper"], env["manager"], qty=4).json()
    r = client.put(f"{ADJ}/{adj['id']}", json={
        "location_id": env["loc"].id, "approved_by_id": env["manager"].id, "reason": "Recounted",
        "items": [{"item_id": env["item"].id, "actual_quantity": 15}]}, headers=_h(env["keeper"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "pending_approval" and body["adjustment_number"] == adj["adjustment_number"]
    assert [(ln["existing_quantity"], ln["actual_quantity"], ln["difference"]) for ln in body["items"]] == [(20, 15, -5)]
    assert _on_hand(db, env) == 20  # still nothing posted
    ok = client.post(f"{ADJ}/{adj['id']}/approve", headers=_h(env["manager"]))
    assert ok.status_code == 200, ok.text
    assert _on_hand(db, env) == 15
    # Posted: no more edits.
    again = client.put(f"{ADJ}/{adj['id']}", json={
        "location_id": env["loc"].id, "approved_by_id": env["manager"].id,
        "items": [{"item_id": env["item"].id, "actual_quantity": 1}]}, headers=_h(env["keeper"]))
    assert again.status_code == 409 and "can't be edited" in again.json()["detail"]


def test_pending_adjustment_can_be_cancelled_by_its_creator(client, db, env):  # noqa: F811
    _seed_stock(client, env, 10)
    adj = _adjust(client, env, env["keeper"], env["manager"], qty=4).json()
    r = client.post(f"{ADJ}/{adj['id']}/cancel", json={"reason": "Typed in the wrong store"}, headers=_h(env["keeper"]))
    assert r.status_code == 200 and r.json()["status"] == "cancelled", r.text
    assert client.post(f"{ADJ}/{adj['id']}/approve", headers=_h(env["manager"])).status_code == 409
    assert _on_hand(db, env) == 10


def test_posted_adjustment_reversal_is_admin_only_with_reason_and_restores_stock(client, db, env):  # noqa: F811
    _seed_stock(client, env, 20)
    adj = _adjust(client, env, env["keeper"], env["manager"], qty=4).json()
    assert client.post(f"{ADJ}/{adj['id']}/approve", headers=_h(env["manager"])).status_code == 200
    assert _on_hand(db, env) == 4

    normal = client.post(f"{ADJ}/{adj['id']}/reverse", json={"reason": "Wrong count posted"}, headers=_h(env["keeper"]))
    assert normal.status_code == 403 and "Only a portal admin" in normal.json()["detail"]
    admin = _admin(db)
    short = client.post(f"{ADJ}/{adj['id']}/reverse", json={"reason": "oops"}, headers=_h(admin))
    assert short.status_code == 422
    before = _overrides(db, "reverse")
    r = client.post(f"{ADJ}/{adj['id']}/reverse", json={"reason": "Count was posted on the wrong store"}, headers=_h(admin))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "reversed"
    assert _on_hand(db, env) == 20  # back to before the adjustment
    assert _overrides(db, "reverse") == before + 1
    twice = client.post(f"{ADJ}/{adj['id']}/reverse", json={"reason": "Count was posted on the wrong store"}, headers=_h(admin))
    assert twice.status_code == 409
    assert _on_hand(db, env) == 20


def test_reversal_refused_when_stock_has_moved_on(client, db, env):  # noqa: F811
    _seed_stock(client, env, 5)
    adj = _adjust(client, env, env["keeper"], env["manager"], qty=25).json()  # +20
    assert client.post(f"{ADJ}/{adj['id']}/approve", headers=_h(env["manager"])).status_code == 200
    issued = client.post(f"{API}/material-issues", json={"location_id": env["loc"].id, "issue_type": "production",
                                                         "items": [{"item_id": env["item"].id, "quantity": 15}]}, headers=_h(env["keeper"]))
    assert issued.status_code == 200, issued.text
    assert _on_hand(db, env) == 10
    r = client.post(f"{ADJ}/{adj['id']}/reverse", json={"reason": "Count was posted on the wrong store"}, headers=_h(_admin(db, "rb")))
    assert r.status_code == 409 and "Nothing was changed" in r.json()["detail"], r.text
    assert _on_hand(db, env) == 10


# ── Material return ─────────────────────────────────────────────────────────

def _return(client, env, qty=3, user=None):  # noqa: F811
    return client.post(RET, json={"location_id": env["loc"].id, "source_type": "other", "source_description": "Found on the floor",
                                  "items": [{"item_id": env["item"].id, "quantity": qty, "condition": "good"}]},
                       headers=_h(user or env["keeper"]))


def test_material_return_edit_cancel_and_admin_reverse(client, db, env):  # noqa: F811
    _seed_stock(client, env, 10)
    r = _return(client, env, 3)
    assert r.status_code == 200, r.text
    ret = r.json()
    if ret["status"] == "pending_approval":
        e = client.put(f"{RET}/{ret['id']}", json={"location_id": env["loc"].id, "source_type": "other", "source_description": "Found",
                                                   "items": [{"item_id": env["item"].id, "quantity": 4, "condition": "good"}]},
                       headers=_h(env["keeper"]))
        assert e.status_code == 200, e.text
        assert e.json()["status"] == "pending_approval" and [ln["quantity"] for ln in e.json()["items"]] == [4]
        ok = client.post(f"{RET}/{ret['id']}/approve", json={}, headers=_h(env["manager"]))
        assert ok.status_code == 200, ok.text
        expected = 14
    else:  # no approval stage applies: posted at once
        expected = 13
    assert _on_hand(db, env) == expected
    assert client.post(f"{RET}/{ret['id']}/reverse", json={"reason": "Returned twice"}, headers=_h(env["keeper"])).status_code == 403
    rv = client.post(f"{RET}/{ret['id']}/reverse", json={"reason": "Return entered twice by mistake"}, headers=_h(_admin(db, "rr")))
    assert rv.status_code == 200, rv.text
    assert rv.json()["status"] == "reversed"
    assert _on_hand(db, env) == 10

    second = _return(client, env, 2).json()
    if second["status"] == "pending_approval":
        c = client.post(f"{RET}/{second['id']}/cancel", json={"reason": "not needed"}, headers=_h(env["keeper"]))
        assert c.status_code == 200 and c.json()["status"] == "cancelled", c.text
        assert _on_hand(db, env) == 10


# ── Reservation ─────────────────────────────────────────────────────────────

def test_reservation_quantity_date_and_remarks_can_be_changed(client, db, env):  # noqa: F811
    _seed_stock(client, env, 10)
    r = client.post(f"{API}/stock-reservations", json={"item_id": env["item"].id, "location_id": env["loc"].id, "quantity": 4},
                    headers=_h(env["keeper"]))
    assert r.status_code == 200, r.text
    res = r.json()
    up = client.patch(f"{API}/stock-reservations/{res['id']}", json={"quantity": 6, "required_date": "2030-01-31", "remarks": "PEW-90"},
                      headers=_h(env["keeper"]))
    assert up.status_code == 200, up.text
    assert (up.json()["quantity"], up.json()["required_date"], up.json()["remarks"]) == (6, "2030-01-31", "PEW-90")
    too_much = client.patch(f"{API}/stock-reservations/{res['id']}", json={"quantity": 50}, headers=_h(env["keeper"]))
    assert too_much.status_code == 409
    from app.modules.store.models.stock_balance import StoreStockBalance
    db.expire_all()
    assert db.query(StoreStockBalance).filter_by(item_id=env["item"].id, location_id=env["loc"].id).one().reserved_qty == 6
    assert db.get(StoreStockReservation, res["id"]).quantity == 6


# ── Physical count: remove a line ───────────────────────────────────────────

def test_count_line_can_be_removed_while_counting(client, db, env):  # noqa: F811
    from app.modules.store.models.item import StoreItem
    _seed_stock(client, env, 5)
    other = StoreItem(item_code="MT-GEN-0002", item_name="Washer", uom="NOS", item_type="material")
    db.add(other)
    db.commit()
    c = client.post(f"{API}/physical-counts", json={"location_id": env["loc"].id}, headers=_h(env["keeper"])).json()
    added = client.post(f"{API}/physical-counts/{c['id']}/items", json={"item_id": other.id}, headers=_h(env["keeper"])).json()
    line = next(ln for ln in added["items"] if ln["item_id"] == other.id)
    r = client.delete(f"{API}/physical-counts/{c['id']}/items/{line['id']}", headers=_h(env["keeper"]))
    assert r.status_code == 200, r.text
    assert [ln["item_id"] for ln in r.json()["items"]] == [env["item"].id]
    last = r.json()["items"][0]
    assert client.delete(f"{API}/physical-counts/{c['id']}/items/{last['id']}", headers=_h(env["keeper"])).status_code == 409


# ── Fixed type names: reset to default ──────────────────────────────────────

def test_reset_issue_type_name_to_default_is_admin_only(client, db, env):  # noqa: F811
    admin = _admin(db, "rd")
    rows = client.get(f"{API}/doc-types/issue", headers=_h(admin)).json()
    prod = next(t for t in rows if t["value"] == "production")
    ren = client.put(f"{API}/doc-types/issue/production", json={**prod, "label": "Shop floor"}, headers=_h(admin))
    assert ren.status_code == 200, ren.text
    assert client.post(f"{API}/doc-types/issue/production/reset-default", headers=_h(env["keeper"])).status_code == 403
    r = client.post(f"{API}/doc-types/issue/production/reset-default", headers=_h(admin))
    assert r.status_code == 200 and r.json()["label"] == "Production", r.text


# ── Job work receipt reversal (review H2: a cancelled receipt's number is never given out again) ──

def test_job_work_receipt_reversal_never_reuses_the_number(client, db, monkeypatch):
    import app.middleware.owasp as owasp
    from app.tests.test_p2p_requests import auth_header
    from app.tests.test_store_job_work_batches import JW, _bal, _challan, _jw_env
    from app.modules.store.services import job_work as jw_service

    monkeypatch.setitem(owasp.RATE_CONFIG["write"], "limit", 100000)
    # SQLite has no advisory lock for the number series (the p2p tests stub it the same way).
    import app.modules.store.service as store_service
    monkeypatch.setattr(store_service, "_lock_number_series", lambda db, prefix: None, raising=False)

    keeper, loc, bar, shaft, vendor = _jw_env(db, "RV")
    issue = _challan(client, keeper, loc, bar, vendor, 10)
    line_id = issue["items"][0]["id"]
    admin = _admin(db, "jwrev")

    def receive(qty):
        r = client.post(f"{JW}/receipts", json={"issue_id": issue["id"], "output_item_id": shaft.id, "output_quantity": qty,
                                                "job_charge_rate": 50, "components": [{"issue_item_id": line_id, "consumed_quantity": qty}]},
                        headers=auth_header(keeper))
        assert r.status_code == 200, r.text
        return r.json()

    first = receive(3)
    r = client.post(f"{JW}/receipts/{first['id']}/reverse", json={"reason": "Wrong challan picked on the receipt"}, headers=auth_header(admin))
    assert r.status_code == 200, r.text
    assert _bal(db, shaft, loc).on_hand_qty == 0
    assert _bal(db, bar, loc).vendor_qty == 10

    second = receive(4)
    assert second["receipt_number"] != first["receipt_number"]
    assert jw_service.generate_receipt_number(db) not in (first["receipt_number"], second["receipt_number"])
    r = client.post(f"{JW}/receipts/{second['id']}/reverse", json={"reason": "Counted wrong, receiving it again"}, headers=auth_header(admin))
    assert r.status_code == 200, r.text
    assert _bal(db, shaft, loc).on_hand_qty == 0
    assert _bal(db, bar, loc).vendor_qty == 10
