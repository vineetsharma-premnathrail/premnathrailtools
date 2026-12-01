"""Requisition list carries its RFQ and PO numbers (owner, 2026-11-30): the requester sees whether an RFQ went out and a PO
was made, per line, without the Purchase Orders tab - numbers, vendor, dates and status only, never prices."""
from app.tests.p2p_desk_helpers import desk_upload, h, mail_stub, send, world
from app.tests.test_p2p_requests import _sqlite_number_series  # noqa: F401 - autouse fixture


def _row(client, user, pr_id):
    r = client.get("/api/v1/p2p/requests", headers=h(user))
    assert r.status_code == 200, r.text
    return next(x for x in r.json() if x["id"] == pr_id)


def test_requester_sees_rfq_then_po_numbers_on_the_list_without_prices(client, db):
    w = world(client, db, "refs")
    row = _row(client, w["requester"], w["pr_id"])
    rfq_no = row["rfq_refs"][0]["rfq_number"]
    assert row["po_refs"] == []
    assert any(rfq_no in it["rfq_numbers"] for it in row["items"])

    with mail_stub():
        sent = send(client, w)
    assert sent.status_code == 200, sent.text
    up = desk_upload(client, db, sent.json()["handoffs"][0]["id"], w["d1"], w, tally="TALLY-REFS-1")
    assert up.status_code == 200, up.text

    row = _row(client, w["requester"], w["pr_id"])
    assert len(row["po_refs"]) == 1
    po = row["po_refs"][0]
    assert po["po_number"] and po["vendor_name"] and po["status"]
    assert not {"total_amount", "unit_price", "line_total", "grand_total"} & set(po)
    assert any(po["po_number"] in it["po_numbers"] for it in row["items"])
