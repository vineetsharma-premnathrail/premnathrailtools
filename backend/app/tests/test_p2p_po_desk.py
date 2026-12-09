"""Accounts makes the PO - queue, detail, shared files, Upload PO, Close PO (owner, 2026-11-26; merged into
Procurement > Purchase Orders 2026-11-27). Spec acceptance 3 (Accounts side), 5, 8: Accounts uploads the Tally PO of a vendor the buyer
sent, the PO goes through the normal PO approval, its final approval sends it to the store by itself (owner, 2026-12-09), Close PO writes off the balance;
authority = the Purchase Orders ticks (view / create / edit) + being on the Accounts users list, the buyer cannot upload the PO of
their own RFQ when the role has the tick (no separation-of-duties block since 2026-12-01), older RFQs keep the buyer's upload."""
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.notification import Notification
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.tests.p2p_desk_helpers import (
    DESK, RFQS, approve_po, check_papers, desk_upload, desk_user, h, mail_stub, plain_user, send, set_desk_users, world,
)
from app.tests.p2p_po_helpers import PDF, make_ship_to, post_upload_po
from app.tests.test_p2p_requests import _sqlite_number_series  # noqa: F401 - autouse fixture


def _sent(client, db, tag, **kw):
    w = world(client, db, tag, **kw)
    with mail_stub():
        r = send(client, w)
    assert r.status_code == 200, r.text
    w["handoff_id"] = r.json()["handoffs"][0]["id"]
    return w


def _uploaded(client, db, tag, tally="TALLY-DK-1"):
    w = _sent(client, db, tag)
    r = desk_upload(client, db, w["handoff_id"], w["d1"], w, tally=tally)
    assert r.status_code == 200, r.text
    w["po"] = r.json()
    return w


# ── queue ─────────────────────────────────────────────────────────────────────

def test_queue_is_a_shared_list_with_counts_filters_and_rfq_order(client, db):
    w = _sent(client, db, "q1")
    # An Accounts user (Create on Purchase Orders) whose data scope is narrow still sees the whole queue: the tick decides, not the scope.
    narrow = desk_user(db, "q1.narrow@premnathrail.com", scope={"p2p": "own"})
    r = client.get(f"{DESK}/queue", headers=h(narrow))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 1 and body["counts"]["awaiting_po"] == 1 and body["counts"]["reopen_pending"] == 0
    row = body["rows"][0]
    assert row["handoff_id"] == w["handoff_id"] and row["state"] == "awaiting_po" and row["vendor_name"] == w["v1"].name
    assert row["line_count"] == 2 and row["awarded_value"] == round((10 * 100 + 4 * 50) * 1.18, 2)
    assert row["buyer_name"] and row["p2p_number"] and row["po_numbers"] == []
    assert client.get(f"{DESK}/queue?state=draft", headers=h(narrow)).json()["total"] == 0
    assert client.get(f"{DESK}/queue?state=awaiting_po", headers=h(narrow)).json()["total"] == 1
    assert client.get(f"{DESK}/queue?search=Alpha", headers=h(narrow)).json()["total"] == 1
    assert client.get(f"{DESK}/queue?search=zzz", headers=h(narrow)).json()["total"] == 0
    bad = client.get(f"{DESK}/queue?state=nonsense", headers=h(narrow))
    assert bad.status_code == 422 and "Unknown state" in bad.json()["detail"]


def test_queue_needs_view_on_purchase_orders_and_hides_prices_without_the_switch(client, db):
    _sent(client, db, "q2")
    outsider = plain_user(db, "q2.out@premnathrail.com", ["p2p:rfq:view"])
    r = client.get(f"{DESK}/queue", headers=h(outsider))
    assert r.status_code == 403 and "Purchase Orders" in r.json()["detail"] and "PO Desk" not in r.json()["detail"]
    # A role that names a Purchase Orders section without Prices has customised the tab: the Prices switch is then off.
    viewer = plain_user(db, "q2.view@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:create", "p2p:purchase_orders.documents:view"])
    row = client.get(f"{DESK}/queue", headers=h(viewer)).json()["rows"][0]
    assert row["awarded_value"] is None and row["vendor_name"]


# ── detail and shared files ───────────────────────────────────────────────────

def test_detail_carries_everything_the_desk_needs_and_the_files_open(client, db):
    w = world(client, db, "d1", gst="regular")
    with mail_stub():
        sent = send(client, w, docs=w["docs"])
        hid = sent.json()["handoffs"][0]["id"]
        d = client.get(f"{DESK}/handoffs/{hid}", headers=h(w["d1"]))
        assert d.status_code == 200, d.text
        body = d.json()
        assert body["rfq"]["payment_terms"] == "Net 45 days" and body["rfq"]["late_delivery_clause"] == "0.5% per week"
        assert body["rfq"]["buyer_id"] == w["buyer"].id and body["pr"]["id"] == w["pr_id"] and body["vendor"]["name"] == w["v1"].name
        assert body["vendor"]["is_new"] is True and body["state"] == "awaiting_po" and body["purchase_orders"] == []
        assert [ln["remaining_qty"] for ln in body["lines"]] == [10, 4] and all(ln["store_item_id"] for ln in body["lines"])
        assert sorted(x["doc_type"] for x in body["documents"]) == ["cancelled_cheque", "gst_certificate"]
        shared = body["documents"][0]
        f = client.get(f"{DESK}/handoffs/{hid}/documents/{shared['id']}/content", headers=h(w["d2"]))
        assert f.status_code == 200 and f.content == PDF and "inline" in f.headers["content-disposition"]
        # The RFQ's buyer reads the same file; a stranger, and a file of another entry, do not.
        assert client.get(f"{DESK}/handoffs/{hid}/documents/{shared['id']}/content", headers=h(w["buyer"])).status_code == 200
        stranger = plain_user(db, "d1.stranger@premnathrail.com", ["p2p:rfq:view"])
        stranger.data_access_scopes = {"p2p": "own"}
        db.commit()
        assert client.get(f"{DESK}/handoffs/{hid}/documents/{shared['id']}/content", headers=h(stranger)).status_code == 403
        assert client.get(f"{DESK}/handoffs/{hid}/documents/999999/content", headers=h(w["d1"])).status_code == 404
    assert client.get(f"{DESK}/handoffs/{hid}", headers=h(stranger)).status_code == 403
    assert client.get(f"{DESK}/handoffs/999999", headers=h(w["d1"])).status_code == 404


def test_the_desk_reads_the_requisition_and_the_rfq_read_only_once_a_vendor_was_sent(client, db):
    w = world(client, db, "d2")
    desk = desk_user(db, "d2.reader@premnathrail.com", extra=["p2p:purchase_requisitions:view"], scope={"p2p": "own"})
    set_desk_users(db, [desk])
    assert client.get(f"/api/v1/p2p/requests/{w['pr_id']}", headers=h(desk)).status_code == 403
    assert client.get(f"{RFQS}/{w['rfq_id']}", headers=h(desk)).status_code == 403
    with mail_stub():
        assert send(client, w).status_code == 200
    assert client.get(f"/api/v1/p2p/requests/{w['pr_id']}", headers=h(desk)).status_code == 200
    assert client.get(f"{RFQS}/{w['rfq_id']}", headers=h(desk)).status_code == 200
    # Read only: the desk does not close the requisition.
    assert client.post(f"/api/v1/p2p/requests/{w['pr_id']}/close", json={"reason": "no"}, headers=h(desk)).status_code == 403


# ── upload ────────────────────────────────────────────────────────────────────

def test_desk_upload_makes_the_po_for_the_handoffs_vendor_and_it_waits_for_the_buyers_terms_not_approval(client, db):
    """Owner, 2026-12-02: Accounts' upload no longer submits the PO. It is a draft that waits for its buyer
    (waiting_on = buyer_terms); no approval request exists yet and no approver is mailed."""
    from app.modules.organization.models.approval import ApprovalRequest

    w = _sent(client, db, "u1")
    r = desk_upload(client, db, w["handoff_id"], w["d1"], w, tally="PO/DESK/0001", vendor_quotation_id=w["q1"]["id"], terms=False)
    assert r.status_code == 200, r.text
    po = r.json()
    assert po["status"] == "draft" and po["waiting_on"] == "buyer_terms" and po["store_release_required"] is True and po["external_ref"] == "PO/DESK/0001"
    assert po["vendor_id"] == w["v1"].id and po["rfq_id"] == w["rfq_id"] and po["vendor_quotation_id"] == w["q1"]["id"]
    assert all(i["store_item_id"] for i in po["items"]) and po["total_value"] == round((1000 + 200) * 1.18, 2)
    assert db.query(ApprovalRequest).filter(ApprovalRequest.entity_id == po["id"], ApprovalRequest.workflow_key == "p2p.purchase_order").count() == 0
    db.expire_all()
    assert db.get(RFQ, w["rfq_id"]).stage == "po_uploaded"
    q = client.get(f"{DESK}/queue", headers=h(w["d2"])).json()
    assert q["rows"][0]["state"] == "buyer_terms" and q["rows"][0]["po_numbers"] == [po["po_number"]]
    assert q["counts"]["buyer_terms"] == 1 and q["counts"]["in_approval"] == 0
    # The buyer's Save sends it for approval.
    from app.tests.p2p_desk_helpers import submit_terms
    r = submit_terms(client, w, po["id"])
    assert r.status_code == 200, r.text
    q = client.get(f"{DESK}/queue", headers=h(w["d2"])).json()
    assert q["rows"][0]["state"] == "in_approval" and q["counts"]["buyer_terms"] == 0
    detail = client.get(f"{DESK}/handoffs/{w['handoff_id']}", headers=h(w["d2"])).json()
    item = detail["purchase_orders"][0]["items"][0]
    assert item["received_qty"] == 0 and detail["purchase_orders"][0]["approval"]["status"] == "pending"
    # The PO is visible to the desk through the PO scope even though another user uploaded it.
    assert client.get(f"/api/v1/p2p/purchase-orders/{po['id']}", headers=h(w["d2"])).status_code == 200


def test_desk_upload_tells_the_buyer_by_bell_email_and_teams_and_not_the_uploader(client, db):
    from app.core.notification_events import direct_spec

    w = _uploaded(client, db, "nb", tally="PO/DESK/0099")
    po = w["po"]
    got = db.query(Notification).filter_by(user_id=w["buyer"].id, notification_type="p2p_po_desk_uploaded").all()
    assert len(got) == 1
    assert got[0].entity_id == po["id"] and po["po_number"] in got[0].title
    assert "add the terms pages" in got[0].title and "PO/DESK/0099" in got[0].message and "Add terms pages" in got[0].message
    assert db.query(Notification).filter_by(user_id=w["d1"].id, notification_type="p2p_po_desk_uploaded").count() == 0
    _key, spec = direct_spec("p2p_po_desk_uploaded")
    assert set(spec["default_channels"]) == {"bell", "email", "teams"}


def test_vendor_cannot_be_picked_on_the_desk_and_another_quote_is_refused(client, db):
    w = _sent(client, db, "u2")
    r = desk_upload(client, db, w["handoff_id"], w["d1"], w, vendor_id=w["v1"].id)
    assert r.status_code == 422 and "don't pick another vendor" in r.json()["detail"]
    r = desk_upload(client, db, w["handoff_id"], w["d1"], w, vendor_tier="L2")
    assert r.status_code == 422
    r = desk_upload(client, db, w["handoff_id"], w["d1"], w, vendor_quotation_id=w["q1"]["id"] + 99)
    assert r.status_code == 422 and "another quote" in r.json()["detail"]
    assert db.query(P2PPurchaseOrder).count() == 0


def test_the_buyer_who_chose_the_vendor_may_upload_its_po_with_the_create_tick(client, db):
    w = _sent(client, db, "u3")
    view_only = plain_user(db, "u3.viewonly@premnathrail.com", ["p2p:purchase_orders:view"])
    r = desk_upload(client, db, w["handoff_id"], view_only, w)
    assert r.status_code == 403 and "Create" in r.json()["detail"] and "Purchase Orders" in r.json()["detail"]
    assert db.query(P2PPurchaseOrder).count() == 0
    # The tick decides (owner, 2026-12-01): the RFQ's own buyer, who chose and sent the vendor, uploads it.
    r = desk_upload(client, db, w["handoff_id"], w["buyer"], w)
    assert r.status_code == 200, r.text


def test_the_ticks_alone_decide_and_the_accounts_users_list_only_says_who_is_told(client, db):
    """Owner rule 2026-11-14: the tick decides. A user with Create on Purchase Orders who is NOT on the Accounts users list can still check
    papers and upload the PO; a user without Create is refused with the missing tick named."""
    w = _sent(client, db, "u6")
    other_buyer = plain_user(db, "u6.otherbuyer@premnathrail.com", [
        "p2p:purchase_orders:view", "p2p:purchase_orders:create", "p2p:purchase_orders:edit", "p2p:purchase_orders:submit",
        "p2p:purchase_orders.po_document:create"])
    no_create = plain_user(db, "u6.nocreate@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:edit"])
    r = desk_upload(client, db, w["handoff_id"], no_create, w, papers=False)
    assert r.status_code == 403 and "Create" in r.json()["detail"] and "Purchase Orders" in r.json()["detail"]
    assert db.query(P2PPurchaseOrder).count() == 0
    # Not on the list, but holds the ticks: allowed (the other Accounts user checks the papers, the upload is theirs).
    assert check_papers(client, w["handoff_id"], w["d1"]).status_code == 200
    up = desk_upload(client, db, w["handoff_id"], other_buyer, w, papers=False)
    assert up.status_code == 200, up.text


def test_the_accounts_ticks_on_purchase_orders_run_the_whole_flow_and_view_only_is_refused(client, db):
    """Accounts needs no PO Desk permission: Purchase Orders view + create + edit + submit and the PO document (create) do the papers
    check, Upload PO (it goes into approval, like the buyer's upload; final approval sends it to the store) and Close PO; a view-only user is refused each step
    with the tick that is missing."""
    w = world(client, db, "u7")
    ticks = ["p2p:purchase_orders:view", "p2p:purchase_orders:create", "p2p:purchase_orders:edit", "p2p:purchase_orders:submit",
             "p2p:purchase_orders.po_document:create"]
    maker = plain_user(db, "u7.maker@premnathrail.com", ticks)
    checker = plain_user(db, "u7.checker@premnathrail.com", ticks)
    viewer = plain_user(db, "u7.viewer@premnathrail.com", ["p2p:purchase_orders:view"])
    set_desk_users(db, [maker, checker])
    with mail_stub():
        sent = send(client, w)
    assert sent.status_code == 200, sent.text
    hid = sent.json()["handoffs"][0]["id"]
    assert client.get(f"{DESK}/queue", headers=h(maker)).json()["total"] == 1
    # View only: every action is refused with the missing tick named.
    for call in (lambda: client.post(f"{DESK}/handoffs/{hid}/papers-checked", json={}, headers=h(viewer)),
                 lambda: desk_upload(client, db, hid, viewer, w, papers=False)):
        denied = call()
        assert denied.status_code == 403 and "Create" in denied.json()["detail"] and "Purchase Orders" in denied.json()["detail"]
    assert check_papers(client, hid, checker).status_code == 200  # the checker confirms the new vendor's papers first
    r = desk_upload(client, db, hid, maker, w, tally="TALLY-U7", papers=False)
    assert r.status_code == 200, r.text
    pid = r.json()["id"]
    approve_po(client, w, pid)
    denied = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "vendor cannot supply"}, headers=h(viewer))
    assert denied.status_code == 403 and "Edit" in denied.json()["detail"] and "Purchase Orders" in denied.json()["detail"]
    # Final approval sent the PO to the store by itself (owner, 2026-12-09): nobody clicked, so no "released by" person.
    db.expire_all()
    po = db.get(P2PPurchaseOrder, pid)
    assert po.released_to_store_at is not None and po.released_to_store_by_id is None
    # The old Move to GRN fallback is still the purchaser's step (Accounts refused) and, for the purchaser, says it is already there.
    for who in (viewer, maker):
        refused = client.post(f"{DESK}/purchase-orders/{pid}/move-to-grn", json={}, headers=h(who))
        assert refused.status_code == 403 and "purchaser" in refused.json()["detail"]
    already = client.post(f"{DESK}/purchase-orders/{pid}/move-to-grn", json={}, headers=h(w["buyer"]))
    assert already.status_code == 409 and "already with the store" in already.json()["detail"]
    closed = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "vendor cannot supply the balance"}, headers=h(checker))
    assert closed.status_code == 200, closed.text


def test_upload_po_also_needs_submit_and_the_po_document_tick_like_the_buyers_upload(client, db):
    w = _sent(client, db, "u9")
    base = ["p2p:purchase_orders:view", "p2p:purchase_orders:create", "p2p:purchase_orders:edit"]
    no_submit = plain_user(db, "u9.nosubmit@premnathrail.com", [*base, "p2p:purchase_orders.po_document:create"])
    r = desk_upload(client, db, w["handoff_id"], no_submit, w, papers=False)
    assert r.status_code == 403 and "Submit" in r.json()["detail"] and "Purchase Orders" in r.json()["detail"]
    no_doc = plain_user(db, "u9.nodoc@premnathrail.com", [*base, "p2p:purchase_orders:submit", "p2p:purchase_orders.po_document:view"])
    r = desk_upload(client, db, w["handoff_id"], no_doc, w, papers=False)
    assert r.status_code == 403 and "PO document" in r.json()["detail"]
    assert db.query(P2PPurchaseOrder).count() == 0


def test_edit_without_create_cannot_move_or_close_another_users_accounts_po(client, db):
    """IDOR: an Accounts PO skips the data scope only for the people who make the PO (Create); Edit alone needs the PO in scope.
    Final approval has already sent the PO to the store (2026-12-09); the refused calls must not change it or close it."""
    w = _uploaded(client, db, "u10", tally="TALLY-U10")
    pid = w["po"]["id"]
    approve_po(client, w, pid)
    editor = plain_user(db, "u10.editor@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:edit"])
    editor.data_access_scopes = {"p2p": "own"}
    db.commit()
    r = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "not mine to close"}, headers=h(editor))
    assert r.status_code == 403 and "outside your data access" in r.json()["detail"]
    r = client.post(f"{DESK}/purchase-orders/{pid}/move-to-grn", json={}, headers=h(editor))
    assert r.status_code == 403 and "purchaser" in r.json()["detail"]  # only the PO's purchaser (owner, 2026-12-03)
    db.expire_all()
    po = db.get(P2PPurchaseOrder, pid)
    assert po.released_to_store_at is not None and po.released_to_store_by_id is None  # released by the approval, not by the editor
    assert po.closed_at is None


def test_the_buyer_who_chose_the_vendor_finds_its_po_already_with_the_store_after_final_approval(client, db):
    w = _uploaded(client, db, "u11", tally="TALLY-U11")
    pid = w["po"]["id"]
    approve_po(client, w, pid)
    db.expire_all()
    po = db.get(P2PPurchaseOrder, pid)
    assert po.released_to_store_at is not None and po.released_to_store_by_id is None
    # The fallback Move to GRN is refused with a clear reason (the buyer is allowed to use it, there is just nothing left to move).
    r = client.post(f"{DESK}/purchase-orders/{pid}/move-to-grn", json={}, headers=h(w["buyer"]))
    assert r.status_code == 409 and "already with the store" in r.json()["detail"]


def test_vendor_papers_need_the_explicit_documents_tick_not_just_view(client, db):
    w = world(client, db, "u12", gst="regular")
    with mail_stub():
        hid = send(client, w, docs=w["docs"]).json()["handoffs"][0]["id"]
    only_view = plain_user(db, "u12.view@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:create"])
    assert client.get(f"{DESK}/handoffs/{hid}", headers=h(only_view)).json()["documents"] == []  # an uncustomised role does not inherit it
    with_tick = plain_user(db, "u12.tick@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:create", "p2p:purchase_orders.documents:view"])
    assert len(client.get(f"{DESK}/handoffs/{hid}", headers=h(with_tick)).json()["documents"]) == 2
    assert len(client.get(f"{DESK}/handoffs/{hid}", headers=h(w["d1"])).json()["documents"]) == 2  # the Accounts role carries it


def test_the_accounts_preset_has_what_the_flow_needs():
    from app.modules.p2p.default_access import PO_DESK, PURCHASER
    for key in ("p2p:purchase_orders:create", "p2p:purchase_orders:edit", "p2p:purchase_orders:submit", "p2p:purchase_orders.documents:view",
                "p2p:purchase_orders.po_document:create", "store:grn:view"):
        assert key in PO_DESK, key
    assert not [k for k in PO_DESK if "po_desk" in k]
    for key in ("p2p:purchase_orders:create", "p2p:purchase_orders:edit", "p2p:purchase_orders:submit"):
        assert key not in PURCHASER, key  # buyers are view-only on Purchase Orders


def test_a_purchase_orders_viewer_without_create_cannot_read_a_handed_off_pr_it_could_not_see(client, db):
    """The read pass on a requisition / RFQ sent to Accounts goes to the people who make the PO (Create), not to every Purchase
    Orders viewer."""
    w = world(client, db, "u8")
    viewer = plain_user(db, "u8.viewer@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_requisitions:view", "p2p:rfq:view"])
    viewer.data_access_scopes = {"p2p": "own"}
    maker = plain_user(db, "u8.maker@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:create",
                                                          "p2p:purchase_requisitions:view", "p2p:rfq:view"])
    maker.data_access_scopes = {"p2p": "own"}
    set_desk_users(db, [maker])
    db.commit()
    with mail_stub():
        sent = send(client, w)
    assert sent.status_code == 200, sent.text
    hid = sent.json()["handoffs"][0]["id"]
    for who, ok in ((maker, True), (viewer, False)):
        assert (client.get(f"/api/v1/p2p/requests/{w['pr_id']}", headers=h(who)).status_code == 200) is ok
        assert (client.get(f"{RFQS}/{w['rfq_id']}", headers=h(who)).status_code == 200) is ok
        assert (client.get(f"{DESK}/handoffs/{hid}", headers=h(who)).status_code == 200) is ok
    # The viewer's own queue is narrowed to the requisitions inside their data scope (here: none).
    assert client.get(f"{DESK}/queue", headers=h(viewer)).json()["total"] == 0
    assert client.get(f"{DESK}/queue", headers=h(maker)).json()["total"] == 1
    # ... and the same viewer reads what is inside their scope: the requester sees the entry of their own requisition.
    own = plain_user(db, "u8.own@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_requisitions:view"])
    own.data_access_scopes = {"p2p": "own"}
    db.commit()
    assert client.get(f"{DESK}/handoffs/{hid}", headers=h(own)).status_code == 403
    w["requester"].granular_permissions = [*(w["requester"].granular_permissions or []), "p2p:purchase_orders:view"]
    db.commit()
    assert client.get(f"{DESK}/handoffs/{hid}", headers=h(w["requester"])).status_code == 200


def test_older_rfqs_keep_the_buyers_own_upload(client, db):
    # Acceptance 8: an RFQ with no stage (made before Send to Accounts) takes the buyer's upload as before.
    w = world(client, db, "u4")
    rfq = db.get(RFQ, w["rfq_id"])
    rfq.stage = None
    db.commit()
    po = post_upload_po(client, w["buyer"], w["rfq_id"], {
        "vendor_quotation_id": w["q1"]["id"], "ship_to_location_id": make_ship_to(db).id,
        "lines": [{"pr_item_id": w["l1"], "unit_price": 100, "tax_rate": 18}, {"pr_item_id": w["l2"], "unit_price": 50, "tax_rate": 18}]}, "T-OLD-1")
    assert po.status_code == 200, po.text
    assert po.json()["store_release_required"] is False


def test_po_draft_of_a_desk_po_is_changed_only_by_desk_users(client, db):
    w = _uploaded(client, db, "u5", tally="TALLY-U5")
    po = db.get(P2PPurchaseOrder, w["po"]["id"])
    po.status = "draft"  # as if the approvers returned it for changes
    db.commit()
    url = f"{RFQS}/{w['rfq_id']}/po-draft/{po.id}"
    # The RFQ's buyer without Create on Purchase Orders: the RFQ is theirs, but a PO Accounts uploaded is not.
    owner = plain_user(db, "u5.owner@premnathrail.com", ["p2p:rfq:view", "p2p:rfq:edit", "p2p:purchase_orders:view", "p2p:purchase_orders:edit"])
    db.get(RFQ, w["rfq_id"]).buyer_id = owner.id
    db.commit()
    r = client.patch(url, json={"delivery_terms": "30 days"}, headers=h(owner))
    assert r.status_code == 403 and "uploaded by Accounts" in r.json()["detail"] and w["d1"].name in r.json()["detail"]
    assert "PO desk" not in r.json()["detail"] and "PO Desk" not in r.json()["detail"]
    discard = client.post(f"{url}/discard", json={"reason": "buyer tries"}, headers=h(owner))
    assert discard.status_code == 403
    ok = client.patch(url, json={"delivery_terms": "30 days"}, headers=h(w["d2"]))
    assert ok.status_code == 200, ok.text
    assert ok.json()["delivery_terms"] == "30 days"
    gone = client.post(f"{url}/discard", json={"reason": "wrong rates in Tally"}, headers=h(w["d2"]))
    assert gone.status_code == 200 and gone.json()["status"] == "cancelled"
    db.expire_all()
    assert db.get(RFQ, w["rfq_id"]).stage == "sent_to_accounts"  # the vendor waits for a PO again
    assert client.get(f"{DESK}/queue", headers=h(w["d1"])).json()["rows"][0]["state"] == "awaiting_po"


# ── approval (sends to the store) -> Close PO ───────────────────────────────────────

def test_final_approval_sends_the_po_to_the_store_and_move_to_grn_afterwards_is_refused(client, db):
    w = _uploaded(client, db, "m1")
    pid = w["po"]["id"]
    # While approval is open nothing is with the store and the fallback Move to GRN waits for the approval.
    early = client.post(f"{DESK}/purchase-orders/{pid}/move-to-grn", json={}, headers=h(w["buyer"]))
    assert early.status_code == 409 and "still waiting for its approval" in early.json()["detail"] and "waiting on" in early.json()["detail"]
    db.expire_all()
    assert db.get(P2PPurchaseOrder, pid).released_to_store_at is None
    approve_po(client, w, pid)
    # The purchaser is told to send it to the vendor; Accounts are not told; no manual move is needed (owner, 2026-12-09).
    assert db.query(Notification).filter_by(user_id=w["d1"].id, notification_type="p2p_po_desk_po_ready").count() == 0
    assert db.query(Notification).filter_by(user_id=w["buyer"].id, notification_type="p2p_po_send_to_vendor").count() == 1
    db.expire_all()
    po = db.get(P2PPurchaseOrder, pid)
    assert po.released_to_store_at is not None and po.released_to_store_by_id is None  # the approval released it, nobody clicked
    assert client.get(f"{DESK}/queue", headers=h(w["d1"])).json()["rows"][0]["state"] == "released"
    assert db.get(RFQ, w["rfq_id"]).stage == "released"
    assert db.query(Notification).filter_by(user_id=w["requester"].id, notification_type="p2p_po_released_to_store").count() == 1
    assert db.query(AuditLog).filter_by(entity_type="p2p_request", entity_id=w["pr_id"], action="po_released_to_store").count() == 1
    assert db.query(AuditLog).filter_by(entity_type="rfq", entity_id=w["rfq_id"], action="po_released_to_store").count() == 1
    # The old Move to GRN endpoint: still permission-gated, and for the purchaser it now says it is already with the store.
    viewer = plain_user(db, "m1.viewer@premnathrail.com", ["p2p:purchase_orders:view"])
    for who in (viewer, w["d2"]):
        denied = client.post(f"{DESK}/purchase-orders/{pid}/move-to-grn", json={}, headers=h(who))
        assert denied.status_code == 403
    again = client.post(f"{DESK}/purchase-orders/{pid}/move-to-grn", json={"note": "Tally PO checked"}, headers=h(w["buyer"]))
    assert again.status_code == 409 and "already with the store" in again.json()["detail"]
    db.expire_all()
    assert db.get(P2PPurchaseOrder, pid).released_to_store_by_id is None


def test_a_rejected_desk_po_tells_the_desk_user_who_uploaded_it(client, db):
    w = _uploaded(client, db, "m2")
    r = client.post(f"/api/v1/p2p/requests/{w['pr_id']}/reject", json={"reason": "Rates differ from the quote", "po_id": w["po"]["id"]},
                    headers=h(w["approver"]))
    assert r.status_code == 200, r.text
    assert db.query(Notification).filter_by(user_id=w["d1"].id, notification_type="p2p_po_rejected").count() == 1
    db.expire_all()
    assert db.get(RFQ, w["rfq_id"]).stage == "sent_to_accounts"


def test_close_po_writes_off_the_balance_and_needs_a_reason(client, db):
    w = _uploaded(client, db, "c1")
    pid = w["po"]["id"]
    before = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "vendor cannot supply"}, headers=h(w["d1"]))
    assert before.status_code == 409 and "not approved yet" in before.json()["detail"]
    approve_po(client, w, pid)
    db.expire_all()
    assert db.get(P2PPurchaseOrder, pid).released_to_store_at is not None  # final approval already sent it to the store (2026-12-09)
    viewer = plain_user(db, "c1.viewer@premnathrail.com", ["p2p:purchase_orders:view"])
    assert client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "vendor cannot supply"}, headers=h(viewer)).status_code == 403
    nothing = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "x"}, headers=h(w["d1"]))
    assert nothing.status_code == 422 and "2 line(s)" in nothing.json()["detail"] and "not fully received" in nothing.json()["detail"]
    r = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "Vendor cannot supply the balance"}, headers=h(w["d1"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "fulfilled" and body["closed_at"] and body["close_reason"] == "Vendor cannot supply the balance"
    assert sorted(x["qty"] for x in body["written_off"]) == [4, 10]
    assert sorted(i["closed_short_qty"] for i in body["items"]) == [4, 10]
    db.expire_all()
    assert db.get(RFQ, w["rfq_id"]).stage == "closed"
    assert client.get(f"{DESK}/queue", headers=h(w["d1"])).json()["rows"][0]["state"] == "closed"
    row = db.get(P2PRequest, w["pr_id"])
    assert row.status != "approved"  # the requisition line is not reopened for ordering
    again = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "again please"}, headers=h(w["d1"]))
    assert again.status_code == 409 and "already closed" in again.json()["detail"]
    for uid in (w["buyer"].id, w["requester"].id):
        assert db.query(Notification).filter_by(user_id=uid, notification_type="p2p_po_closed").count() == 1


def test_a_po_that_is_not_the_desks_is_not_closed_by_a_desk_user_outside_its_scope(client, db):
    w = world(client, db, "c2")
    rfq = db.get(RFQ, w["rfq_id"])
    rfq.stage = None
    db.commit()
    po = post_upload_po(client, w["buyer"], w["rfq_id"], {
        "vendor_quotation_id": w["q1"]["id"], "ship_to_location_id": make_ship_to(db).id,
        "lines": [{"pr_item_id": w["l1"], "unit_price": 100, "tax_rate": 18}, {"pr_item_id": w["l2"], "unit_price": 50, "tax_rate": 18}]}, "T-C2").json()
    narrow = desk_user(db, "c2.narrow@premnathrail.com", scope={"p2p": "own"})
    r = client.post(f"{DESK}/purchase-orders/{po['id']}/close", json={"reason": "no longer needed"}, headers=h(narrow))
    assert r.status_code == 403 and "outside your data access" in r.json()["detail"]


def test_desk_po_expected_delivery_is_po_date_plus_the_buyers_days(client, db):
    """Owner, 2026-11-30: the buyer fills 'Delivery (days after PO)' at Send; the PO's expected delivery = PO date + those days,
    whatever the Accounts upload sends."""
    from datetime import date, timedelta
    w = _sent(client, db, "due2")
    buyer_date = (date.today() + timedelta(days=7)).isoformat()  # the send() helper's default: 7 days
    detail = client.get(f"{DESK}/handoffs/{w['handoff_id']}", headers=h(w["d1"])).json()
    assert detail["delivery_days"] == 7
    other = (date.today() + timedelta(days=40)).isoformat()
    r = desk_upload(client, db, w["handoff_id"], w["d1"], w, expected_delivery=other)
    assert r.status_code == 200, r.text
    assert str(r.json()["expected_delivery"])[:10] == buyer_date
