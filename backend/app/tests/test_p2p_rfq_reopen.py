"""Ask to reopen after Send to Accounts (owner, 2026-11-26), decided on the central approval engine (workflow p2p.rfq_reopen: the PO
desk, then the RFQ's buyer; the person who asks is one of the two). On approval the vendor's PO is cancelled, its awards cleared and the
RFQ goes back to Vendor selection; a PO with goods, bills or other bookings on it can't be taken back. Spec acceptance 6."""
from datetime import date

from app.modules.main.models.notification import Notification
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.models.rfq_reopen_request import RFQReopenRequest
from app.tests.p2p_desk_helpers import DESK, RFQS, desk_upload, h, mail_stub, plain_user, send, world
from app.tests.test_p2p_requests import _sqlite_number_series  # noqa: F401 - autouse fixture

REASON = "Vendor quoted again, price is lower now"


def _sent(client, db, tag):
    w = world(client, db, tag)
    with mail_stub():
        r = send(client, w)
    assert r.status_code == 200, r.text
    w["hid"] = r.json()["handoffs"][0]["id"]
    return w


def _ask(client, w, who, reason=REASON, ids=None):
    return client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests", headers=h(who),
                       json={"vendor_quotation_ids": ids or [w["q1"]["id"]], "reason": reason})


def _decide(client, db, w, who, decision="approve", comment="Checked"):
    db.expire_all()
    req = db.query(ApprovalRequest).filter_by(entity_type="p2p_rfq_reopen", entity_id=w["rfq_id"], status="pending").one()
    return client.post(f"/api/v1/approvals/requests/{req.id}/decide", json={"decision": decision, "comment": comment}, headers=h(who))


def _pending_names(db, w):
    db.expire_all()
    req = db.query(ApprovalRequest).filter_by(entity_type="p2p_rfq_reopen", entity_id=w["rfq_id"], status="pending").one()
    return req.current_sequence, sorted(s.approver.name for s in req.steps if s.status == "pending")


def test_buyer_asks_the_desk_decides_and_the_vendor_is_taken_back(client, db):
    w = _sent(client, db, "r1")
    r = _ask(client, w, w["buyer"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "pending" and body["reason"] == REASON and body["requested_by_id"] == w["buyer"].id
    assert body["vendor_names"] == [w["v1"].name]
    # The buyer asked, so the buyer's own stage is skipped: the PO desk decides.
    assert _pending_names(db, w) == (1, sorted([w["d1"].name, w["d2"].name]))
    rfq = client.get(f"{RFQS}/{w['rfq_id']}", headers=h(w["buyer"])).json()
    assert rfq["handoffs"][0]["reopen_pending"] is True and rfq["reopen_request"]["status"] == "pending"
    assert client.get(f"{DESK}/queue", headers=h(w["d1"])).json()["counts"]["reopen_pending"] == 1
    # Nothing moves while it waits: the desk cannot upload a PO for the vendor.
    blocked = desk_upload(client, db, w["hid"], w["d1"], w)
    assert blocked.status_code == 409 and "waiting for approval" in blocked.json()["detail"] and w["buyer"].name in blocked.json()["detail"]
    approved = _decide(client, db, w, w["d2"])
    assert approved.status_code == 200, approved.text
    db.expire_all()
    handoff = db.query(RFQVendorHandoff).one()
    assert handoff.withdrawn_at is not None and "approved by" in handoff.withdrawn_reason
    row = db.query(RFQReopenRequest).one()
    assert row.status == "approved" and row.decided_at and "taken back from Accounts" in row.decided_summary
    rfq = client.get(f"{RFQS}/{w['rfq_id']}", headers=h(w["buyer"])).json()
    assert rfq["stage"] == "selection" and rfq["awarded_line_count"] == 0 and rfq["handoffs"][0]["state"] == "withdrawn"
    assert client.get(f"{DESK}/queue", headers=h(w["d1"])).json()["total"] == 0
    for uid in (w["buyer"].id, w["d1"].id, w["requester"].id):
        assert db.query(Notification).filter_by(user_id=uid, notification_type="p2p_rfq_reopen_decided").count() == 1
    # The buyer can award and send again.
    qi = next(i["id"] for i in w["q1"]["items"] if i["pr_item_id"] == w["l1"])
    again = client.post(f"{RFQS}/{w['rfq_id']}/awards", json={"awards": [{"pr_item_id": w["l1"], "vendor_quotation_item_id": qi}]}, headers=h(w["buyer"]))
    assert again.status_code == 200, again.text


def test_rejection_leaves_the_vendor_with_accounts_and_tells_the_asker(client, db):
    w = _sent(client, db, "r2")
    assert _ask(client, w, w["buyer"]).status_code == 200
    no_comment = _decide(client, db, w, w["d1"], "reject", "")
    assert no_comment.status_code == 422 and "comment" in no_comment.json()["detail"].lower()
    db.rollback()
    r = _decide(client, db, w, w["d1"], "reject", "Tally PO already prepared")
    assert r.status_code == 200, r.text
    db.expire_all()
    handoff = db.query(RFQVendorHandoff).one()
    assert handoff.withdrawn_at is None and handoff.reopen_request_id is None
    assert db.query(RFQReopenRequest).one().status == "rejected"
    note = db.query(Notification).filter_by(user_id=w["buyer"].id, notification_type="p2p_rfq_reopen_decided").one()
    assert "rejected" in note.title and "Tally PO already prepared" in note.message
    # A new request can be made after a rejection.
    assert _ask(client, w, w["buyer"]).status_code == 200


def test_a_desk_user_asks_and_the_buyer_decides(client, db):
    w = _sent(client, db, "r3")
    r = _ask(client, w, w["d1"], reason="Wrong vendor was awarded by mistake")
    assert r.status_code == 200, r.text
    # The asker is a PO desk user, so the desk stage is their own agreement: the buyer approves.
    assert _pending_names(db, w) == (2, [w["buyer"].name])
    assert _decide(client, db, w, w["d2"]).status_code == 403  # not an approver of this stage
    assert _decide(client, db, w, w["buyer"]).status_code == 200
    db.expire_all()
    assert db.query(RFQVendorHandoff).one().withdrawn_at is not None


def test_taking_back_a_vendor_with_a_po_cancels_the_po_and_names_the_tally_po(client, db):
    w = _sent(client, db, "r4")
    up = desk_upload(client, db, w["hid"], w["d1"], w, tally="TALLY-R4")
    assert up.status_code == 200, up.text
    po_id = up.json()["id"]
    assert _ask(client, w, w["buyer"]).status_code == 200
    assert _decide(client, db, w, w["d2"]).status_code == 200
    db.expire_all()
    assert db.get(P2PPurchaseOrder, po_id).status == "cancelled"
    po_request = db.query(ApprovalRequest).filter_by(entity_type="p2p_purchase_order", entity_id=po_id).one()
    assert po_request.status == "cancelled"
    assert db.get(RFQ, w["rfq_id"]).stage == "selection"
    assert db.get(P2PRequest, w["pr_id"]).status != "po_raised"
    note = db.query(Notification).filter_by(user_id=w["d1"].id, notification_type="p2p_rfq_reopen_decided").one()
    assert "Cancel Tally PO TALLY-R4 in Tally too" in note.message
    from app.modules.main.models.audit_log import AuditLog
    assert db.query(AuditLog).filter_by(entity_type="p2p_request", entity_id=w["pr_id"], action="po_cancelled_reopen").count() == 1


def test_goods_on_the_po_block_the_request_and_the_approval(client, db):
    w = _sent(client, db, "r5")
    up = desk_upload(client, db, w["hid"], w["d1"], w, tally="TALLY-R5")
    po_id = up.json()["id"]
    po = db.get(P2PPurchaseOrder, po_id)
    db.add(P2PGoodsReceipt(grn_number="GRN-R5-1", purchase_order_id=po_id, received_date=date.today(), status="draft"))
    db.commit()
    blocked = _ask(client, w, w["buyer"])
    assert blocked.status_code == 409 and po.po_number in blocked.json()["detail"] and "GRN-R5-1" in blocked.json()["detail"]
    assert "short-close" in blocked.json()["detail"] and "Accounts" in blocked.json()["detail"] and "PO desk" not in blocked.json()["detail"]
    # A GRN booked AFTER the request was made blocks the approval again.
    grn = db.query(P2PGoodsReceipt).one()
    db.delete(grn)
    db.commit()
    assert _ask(client, w, w["buyer"]).status_code == 200
    db.add(P2PGoodsReceipt(grn_number="GRN-R5-2", purchase_order_id=po_id, received_date=date.today(), status="draft"))
    db.commit()
    late = _decide(client, db, w, w["d1"])
    assert late.status_code == 409 and "GRN-R5-2" in late.json()["detail"] and "after the request was made" in late.json()["detail"]
    db.rollback()
    db.expire_all()
    assert db.get(P2PPurchaseOrder, po_id).status == "issued"
    assert db.query(RFQReopenRequest).one().status == "pending"


def test_who_may_ask_and_what_a_request_needs(client, db):
    w = _sent(client, db, "r6")
    stranger = plain_user(db, "r6.stranger@premnathrail.com", ["p2p:rfq:view"])
    r = _ask(client, w, stranger)
    assert r.status_code == 403 and "Ask to reopen" in r.json()["detail"]
    view_only = plain_user(db, "r6.viewonly@premnathrail.com", ["p2p:rfq:view", "p2p:purchase_orders:view"])
    assert _ask(client, w, view_only).status_code == 403
    short = _ask(client, w, w["buyer"], reason="too short")
    assert short.status_code == 422 and "at least 10 characters" in short.json()["detail"]
    assert client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests", json={"vendor_quotation_ids": [], "reason": REASON},
                       headers=h(w["buyer"])).status_code == 422
    unknown = _ask(client, w, w["buyer"], ids=[999999])
    assert unknown.status_code == 422 and "not on RFQ" in unknown.json()["detail"]
    assert _ask(client, w, w["buyer"]).status_code == 200
    twice = _ask(client, w, w["buyer"])
    assert twice.status_code == 409 and "waiting for approval" in twice.json()["detail"]


def test_a_vendor_that_is_not_with_accounts_has_nothing_to_reopen(client, db):
    w = world(client, db, "r7")
    r = _ask(client, w, w["buyer"])
    assert r.status_code == 409 and "not with Accounts" in r.json()["detail"] and "Back to quotes" in r.json()["detail"]


def test_without_desk_users_or_with_the_workflow_off_the_request_is_refused_with_the_fix(client, db):
    from app.modules.organization.models.approval import ApprovalWorkflow
    from app.tests.p2p_desk_helpers import set_desk_users
    w = _sent(client, db, "r8")
    set_desk_users(db, [])
    r = _ask(client, w, w["buyer"])
    assert r.status_code == 409 and "Accounts: make the PO" in r.json()["detail"] and "PO desk" not in r.json()["detail"]
    set_desk_users(db, [w["d1"], w["d2"]])
    from app.modules.organization.services import approval_engine as engine
    engine.ensure_workflow(db, "p2p.rfq_reopen")
    db.query(ApprovalWorkflow).filter_by(key="p2p.rfq_reopen").update({"is_active": False})
    db.commit()
    off = _ask(client, w, w["buyer"])
    assert off.status_code == 409 and "switched off" in off.json()["detail"] and "Approval Workflows" in off.json()["detail"]


def test_the_asker_withdraws_and_nobody_else_can(client, db):
    w = _sent(client, db, "r9")
    rid = _ask(client, w, w["buyer"]).json()["id"]
    others = client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests/{rid}/withdraw", headers=h(w["d1"]))
    assert others.status_code == 403 and w["buyer"].name in others.json()["detail"]
    r = client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests/{rid}/withdraw", headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "withdrawn"
    db.expire_all()
    handoff = db.query(RFQVendorHandoff).one()
    assert handoff.withdrawn_at is None and handoff.reopen_request_id is None
    listed = client.get(f"{RFQS}/{w['rfq_id']}/reopen-requests", headers=h(w["buyer"])).json()
    assert [x["status"] for x in listed] == ["withdrawn"]
    again = client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests/{rid}/withdraw", headers=h(w["buyer"]))
    assert again.status_code == 409 and "already withdrawn" in again.json()["detail"]


# ── Admin revert of awards at any stage (owner, 2026-12-04) ──────────────────

def _admin_revert(client, w, who, reason=REASON, ids=None):
    return client.post(f"{RFQS}/{w['rfq_id']}/admin-revert-awards", headers=h(who),
                       json={"reason": reason, "vendor_quotation_ids": ids})


def test_only_an_admin_reverts_awards_and_needs_a_reason(client, db):
    w = _sent(client, db, "ar1")
    r = _admin_revert(client, w, w["buyer"])
    assert r.status_code == 403 and "Only a portal admin" in r.json()["detail"]
    r = _admin_revert(client, w, w["d1"])
    assert r.status_code == 403
    short = _admin_revert(client, w, w["head"], reason="oops")
    assert short.status_code == 422 and "at least 10 characters" in short.json()["detail"]
    db.expire_all()
    assert db.query(RFQVendorHandoff).one().withdrawn_at is None


def test_admin_reverts_after_send_and_po_and_the_purchaser_awards_again(client, db):
    w = _sent(client, db, "ar2")
    up = desk_upload(client, db, w["hid"], w["d1"], w, tally="TALLY-AR2")
    assert up.status_code == 200, up.text
    po_id = up.json()["id"]
    assert _ask(client, w, w["buyer"]).status_code == 200  # a pending reopen is overtaken by the admin
    r = _admin_revert(client, w, w["head"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["stage"] == "selection" and body["awarded_line_count"] == 0
    db.expire_all()
    assert db.get(P2PPurchaseOrder, po_id).status == "cancelled"
    assert db.query(RFQVendorHandoff).one().withdrawn_at is not None
    assert db.query(RFQReopenRequest).one().status != "pending"
    assert db.query(ApprovalRequest).filter_by(entity_type="p2p_rfq_reopen", status="pending").count() == 0
    note = db.query(Notification).filter_by(user_id=w["buyer"].id, notification_type="p2p_rfq_awards_cleared").one()
    assert "Cancel Tally PO TALLY-AR2 in Tally too" in note.message
    # The purchaser records a quote again and awards again.
    again_quote = client.put(f"{RFQS}/{w['rfq_id']}/line-quotations/{w['q1']['id']}", headers=h(w["buyer"]), json={
        "vendor_id": w["v1"].id, "items": [{"pr_item_id": w["l1"], "unit_price": 90, "gst_rate": 18},
                                           {"pr_item_id": w["l2"], "unit_price": 45, "gst_rate": 18}]})
    assert again_quote.status_code == 200, again_quote.text
    qi = next(i["id"] for i in again_quote.json()["items"] if i["pr_item_id"] == w["l1"])
    again = client.post(f"{RFQS}/{w['rfq_id']}/awards", json={"awards": [{"pr_item_id": w["l1"], "vendor_quotation_item_id": qi}]},
                        headers=h(w["buyer"]))
    assert again.status_code == 200, again.text


def test_admin_revert_is_blocked_by_goods_on_the_po(client, db):
    w = _sent(client, db, "ar3")
    up = desk_upload(client, db, w["hid"], w["d1"], w, tally="TALLY-AR3")
    po_id = up.json()["id"]
    db.add(P2PGoodsReceipt(grn_number="GRN-AR3-1", purchase_order_id=po_id, received_date=date.today(), status="draft"))
    db.commit()
    r = _admin_revert(client, w, w["head"])
    assert r.status_code == 409 and "GRN-AR3-1" in r.json()["detail"] and "short-close" in r.json()["detail"]


def test_admin_reverts_awards_before_send(client, db):
    w = world(client, db, "ar4")
    r = _admin_revert(client, w, w["head"])
    assert r.status_code == 200, r.text
    assert r.json()["awarded_line_count"] == 0
    nothing = _admin_revert(client, w, w["head"])
    assert nothing.status_code == 409 and "nothing to revert" in nothing.json()["detail"]
