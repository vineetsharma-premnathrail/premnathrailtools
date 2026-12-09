"""Procurement > Purchase Orders > "All POs" (owner, 2026-11-27): the PO tracking list also carries one row for every vendor sent to
Accounts that has no PO yet (kind "awaiting_po"), and an approval-rejected / approval-returned PO has its own stage (not "cancelled").
Same data scope as the PO rows (through the requisition), same filters, masked values, rows without a PO number last."""
from app.core.record_ref import decode_ref
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.tests.p2p_desk_helpers import DESK, approve_po, check_papers, desk_upload, h, mail_stub, plain_user, send, set_desk_users, world
from app.tests.test_p2p_requests import _sqlite_number_series  # noqa: F401 - autouse fixture

TRACKING = "/api/v1/p2p/po-reports/tracking"
FILTERS = "/api/v1/p2p/po-reports/tracking/filters"


def _sent(client, db, tag):
    w = world(client, db, tag)
    with mail_stub():
        r = send(client, w)
    assert r.status_code == 200, r.text
    w["hid"] = r.json()["handoffs"][0]["id"]
    return w


def _rows(client, user, **params):
    r = client.get(TRACKING, params=params, headers=h(user))
    assert r.status_code == 200, r.text
    return r.json()


def _line(w, key, qty_price):
    return {"pr_item_id": w[key], "unit_price": qty_price, "tax_rate": 18}


def test_a_vendor_sent_to_accounts_shows_as_an_awaiting_po_row_until_its_po_is_uploaded(client, db):
    w = _sent(client, db, "t1")
    body = _rows(client, w["d1"])
    assert body["total"] == 1 and body["counts"]["awaiting_po"] == 1 and body["all"] == 1
    row = body["rows"][0]
    assert row["kind"] == "awaiting_po" and row["stage"] == "awaiting_po" and row["stage_label"] == "Awaiting PO (with Accounts)"
    assert row["po_id"] is None and row["po_id_ref"] is None and row["po_number"] is None and row["po_status"] is None
    assert row["handoff_id"] == w["hid"] and decode_ref(row["handoff_id_ref"]) == w["hid"]
    assert row["rfq_number"] and row["reopen_pending"] is False and row["sent_to_store"] is False
    assert row["vendor_name"] == w["v1"].name and row["vendor_id"] == w["v1"].id and row["p2p_number"] == w["pr"]["p2p_number"]
    assert row["lines"] == 2 and row["lines_complete"] == 0 and row["total_value"] == round((10 * 100 + 4 * 50) * 1.18, 2)
    assert row["received_pct"] == 0.0 and row["open_value"] == 0.0 and row["expected_delivery"] is None and row["is_overdue"] is False
    assert row["buyer_id"] == w["buyer"].id and row["buyer_name"] and row["last_activity"] and row["po_date"]
    # The buyer who sent it sees it too (their requisition); counts of the other stages stay zero.
    assert _rows(client, w["buyer"])["total"] == 1
    assert all(v == 0 for k, v in body["counts"].items() if k != "awaiting_po")
    # Upload PO for both lines: the awaiting row is replaced by the PO row, which remembers its hand-off.
    r = desk_upload(client, db, w["hid"], w["d1"], w, tally="TALLY-T1")
    assert r.status_code == 200, r.text
    body = _rows(client, w["d1"])
    assert body["total"] == 1 and body["counts"]["awaiting_po"] == 0 and body["counts"]["in_approval"] == 1
    po_row = body["rows"][0]
    assert po_row["kind"] == "po" and po_row["po_id"] == r.json()["id"] and decode_ref(po_row["po_id_ref"]) == r.json()["id"]
    assert po_row["stage"] == "in_approval" and po_row["handoff_id"] == w["hid"] and decode_ref(po_row["handoff_id_ref"]) == w["hid"]
    assert po_row["rfq_number"] == row["rfq_number"] and po_row["sent_to_store"] is False and po_row["reopen_pending"] is False
    # Final approval sends it to the store by itself (owner, 2026-12-09): the tracking row is "with_vendor" (released, nothing delivered) straight away; the "approved - not yet sent to store" stage is skipped.
    approve_po(client, w, r.json()["id"])
    moved = _rows(client, w["d1"])["rows"][0]
    assert moved["sent_to_store"] is True and moved["stage"] == "with_vendor" and moved["stage"] != "approved"
    # The old Move to GRN fallback now only says the PO is already with the store.
    again = client.post(f"{DESK}/purchase-orders/{r.json()['id']}/move-to-grn", json={}, headers=h(w["buyer"]))
    assert again.status_code == 409 and "already with the store" in again.json()["detail"]
    assert _rows(client, w["d1"])["rows"][0]["stage"] == "with_vendor"


def test_a_partly_placed_vendor_keeps_an_awaiting_row_for_the_rest_and_rows_without_a_po_number_sort_last(client, db):
    w = _sent(client, db, "t2")
    r = desk_upload(client, db, w["hid"], w["d1"], w, tally="TALLY-T2", lines=[_line(w, "l1", 100)])
    assert r.status_code == 200, r.text
    body = _rows(client, w["d1"])
    kinds = sorted(x["kind"] for x in body["rows"])
    assert kinds == ["awaiting_po", "po"] and body["counts"]["awaiting_po"] == 1 and body["counts"]["in_approval"] == 1 and body["total"] == 2
    waiting = next(x for x in body["rows"] if x["kind"] == "awaiting_po")
    assert waiting["lines"] == 1 and waiting["total_value"] == round(4 * 50 * 1.18, 2)  # only the quantity that has no PO yet
    for desc in (False, True):
        ordered = _rows(client, w["d1"], sort="code", desc=desc)["rows"]
        assert [x["kind"] for x in ordered] == ["po", "awaiting_po"]  # no PO number: always last, whatever the direction
    # Every other sort still lists both; paging and totals stay real.
    for sort in ("urgency", "due", "date", "vendor", "stage", "value", "progress"):
        got = _rows(client, w["d1"], sort=sort)
        assert got["total"] == 2 and {x["kind"] for x in got["rows"]} == {"po", "awaiting_po"}
    page = _rows(client, w["d1"], limit=1, skip=1)
    assert page["total"] == 2 and len(page["rows"]) == 1 and page["rows"][0]["kind"] == "awaiting_po"
    # The second PO takes the rest: no awaiting row is left.
    again = desk_upload(client, db, w["hid"], w["d1"], w, tally="TALLY-T2B", papers=False, lines=[_line(w, "l2", 50)])
    assert again.status_code == 200, again.text
    final = _rows(client, w["d1"])
    assert final["counts"]["awaiting_po"] == 0 and {x["kind"] for x in final["rows"]} == {"po"} and final["total"] == 2


def test_awaiting_rows_obey_the_same_filters_as_the_po_rows(client, db):
    w = _sent(client, db, "t3")
    d1 = w["d1"]
    assert _rows(client, d1, stage="awaiting_po")["total"] == 1
    assert _rows(client, d1, stage="in_approval")["total"] == 0
    assert _rows(client, d1, stage="rejected")["total"] == 0
    assert _rows(client, d1, search="Alpha")["total"] == 1
    assert _rows(client, d1, search=w["pr"]["p2p_number"])["total"] == 1
    assert _rows(client, d1, search="Desk bolt t3 1")["total"] == 1  # an awarded line's item name
    assert _rows(client, d1, search="zzz-nothing")["total"] == 0
    assert _rows(client, d1, vendor_id=w["v1"].id)["total"] == 1 and _rows(client, d1, vendor_id=w["v1"].id + 99)["total"] == 0
    assert _rows(client, d1, buyer_id=w["buyer"].id)["total"] == 1 and _rows(client, d1, buyer_id=w["buyer"].id + 99)["total"] == 0
    assert _rows(client, d1, date_from="2999-01-01")["total"] == 0 and _rows(client, d1, date_to="2000-01-01")["total"] == 0
    assert _rows(client, d1, date_from="2000-01-01", date_to="2999-01-01")["total"] == 1
    # A vendor with no PO has no delivery date: never overdue / due soon.
    assert _rows(client, d1, overdue_only=True)["total"] == 0 and _rows(client, d1, due_soon_only=True)["total"] == 0
    # The chips (counts) ignore the stage choice.
    assert _rows(client, d1, stage="draft")["counts"]["awaiting_po"] == 1
    # The filter pickers list the vendor and buyer even though no PO exists yet.
    f = client.get(FILTERS, headers=h(d1)).json()
    assert [v["id"] for v in f["vendors"]] == [w["v1"].id] and [b["id"] for b in f["buyers"]] == [w["buyer"].id]
    bad = client.get(TRACKING, params={"stage": "nonsense"}, headers=h(d1))
    assert bad.status_code == 422 and "awaiting_po" in bad.json()["detail"] and "rejected" in bad.json()["detail"] and "returned" in bad.json()["detail"]


def test_awaiting_rows_follow_the_data_scope_and_the_prices_switch(client, db):
    w = _sent(client, db, "t4")
    # A Purchase Orders viewer whose scope is "own" sees nothing of someone else's requisition ...
    viewer = plain_user(db, "t4.viewer@premnathrail.com", ["p2p:purchase_orders:view"])
    viewer.data_access_scopes = {"p2p": "own"}
    db.commit()
    got = _rows(client, viewer)
    assert got["total"] == 0 and got["counts"]["awaiting_po"] == 0
    assert client.get(FILTERS, headers=h(viewer)).json() == {"vendors": [], "buyers": []}
    # ... no tick, no list ...
    nobody = plain_user(db, "t4.nobody@premnathrail.com", ["p2p:rfq:view"])
    denied = client.get(TRACKING, headers=h(nobody))
    assert denied.status_code == 403 and "Purchase Orders" in denied.json()["detail"]
    # ... the requester sees the vendors waiting for a PO on their own requisition ...
    w["requester"].granular_permissions = [*(w["requester"].granular_permissions or []), "p2p:purchase_orders:view"]
    w["requester"].data_access_scopes = {"p2p": "own"}
    db.commit()
    assert _rows(client, w["requester"])["counts"]["awaiting_po"] == 1
    # ... and a person who makes the PO (Create) reads every one, whatever their scope.
    maker = plain_user(db, "t4.maker@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:create"])
    maker.data_access_scopes = {"p2p": "own"}
    db.commit()
    assert _rows(client, maker)["counts"]["awaiting_po"] == 1
    # Money is masked by the Purchase Orders Prices switch like on the PO rows (a role that names a section customised the tab).
    blind = plain_user(db, "t4.blind@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:create", "p2p:purchase_orders.documents:view"])
    row = _rows(client, blind)["rows"][0]
    assert row["kind"] == "awaiting_po" and row["total_value"] is None and row["vendor_name"] == w["v1"].name


def test_a_reopen_request_waiting_for_a_decision_is_flagged_on_the_row(client, db):
    w = _sent(client, db, "t5")
    r = client.post(f"/api/v1/p2p/rfqs/{w['rfq_id']}/reopen-requests", json={"vendor_quotation_ids": [w["q1"]["id"]], "reason": "Vendor quoted again, price is lower now"},
                    headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    row = _rows(client, w["d1"])["rows"][0]
    assert row["kind"] == "awaiting_po" and row["reopen_pending"] is True


def test_a_rejected_po_is_rejected_not_cancelled_and_a_returned_one_is_returned(client, db):
    w = _sent(client, db, "t6")
    up = desk_upload(client, db, w["hid"], w["d1"], w, tally="TALLY-T6")
    assert up.status_code == 200, up.text
    pid = up.json()["id"]
    rej = client.post(f"/api/v1/p2p/requests/{w['pr_id']}/reject", json={"reason": "Rates differ from the quote", "po_id": pid}, headers=h(w["approver"]))
    assert rej.status_code == 200, rej.text
    body = _rows(client, w["d1"])
    po_row = next(x for x in body["rows"] if x["kind"] == "po")
    assert po_row["stage"] == "rejected" and po_row["stage_label"] == "Rejected" and po_row["po_status"] == "cancelled"
    assert body["counts"]["rejected"] == 1 and body["counts"]["cancelled"] == 0
    assert body["counts"]["awaiting_po"] == 1  # its quantity is free again: the vendor waits for a new PO
    assert [x["po_id"] for x in _rows(client, w["d1"], stage="rejected")["rows"]] == [pid]
    # A plainly cancelled PO (no rejected approval) stays "cancelled".
    po = db.get(P2PPurchaseOrder, pid)
    db.query(ApprovalRequest).filter_by(entity_type="p2p_purchase_order", entity_id=pid).update({"status": "cancelled"})
    db.commit()
    assert _rows(client, w["d1"], stage="cancelled")["total"] == 1 and po.status == "cancelled"
    # Returned for changes: the PO is a draft again and its latest approval was returned.
    po.status = "draft"
    db.query(ApprovalRequest).filter_by(entity_type="p2p_purchase_order", entity_id=pid).update({"status": "returned"})
    db.commit()
    got = _rows(client, w["d1"], stage="returned")
    assert got["total"] == 1 and got["rows"][0]["stage_label"] == "Returned for changes" and got["counts"]["returned"] == 1


def test_the_desk_queue_hands_over_the_same_vendor_through_the_purchase_orders_ticks(client, db):
    """The hand-off id on an awaiting row opens the Accounts entry (GET /p2p/po-desk/handoffs/{id}) for the people who make the PO."""
    w = _sent(client, db, "t7")
    row = _rows(client, w["d1"])["rows"][0]
    detail = client.get(f"{DESK}/handoffs/{row['handoff_id']}", headers=h(w["d1"]))
    assert detail.status_code == 200 and detail.json()["vendor"]["name"] == row["vendor_name"]
    set_desk_users(db, [w["d1"], w["d2"]])
    assert check_papers(client, row["handoff_id"], w["d2"]).status_code == 200
