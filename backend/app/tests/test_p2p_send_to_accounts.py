"""Send to Accounts and Back to quotes (owner, 2026-11-26): the buyer hands each awarded vendor to Accounts' PO desk (preview ->
send with the vendor's files -> mail + bell/Teams to the desk), a NEW vendor must carry its papers, the buyer's own Upload PO is
closed for such RFQs, and before the hand-off the awards go back to the quotes with no approval. Spec acceptance 2, 3 (buyer side), 5."""
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.notification import Notification
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.tests.p2p_desk_helpers import RFQS, h, mail_stub, plain_user, send, set_desk_users, vendor_doc, world
from app.tests.p2p_po_helpers import post_upload_po
from app.tests.test_p2p_requests import _sqlite_number_series, make_user  # noqa: F401 - autouse fixture


def test_preview_lists_awarded_lines_files_and_the_papers_a_new_vendor_needs(client, db):
    w = world(client, db, "s1", gst="regular", seed_docs=True)
    r = client.get(f"{RFQS}/{w['rfq_id']}/send-to-accounts/preview", headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert sorted(u["id"] for u in body["po_desk_users"]) == sorted([w["d1"].id, w["d2"].id])
    v = body["vendors"][0]
    assert v["vendor_quotation_id"] == w["q1"]["id"] and v["is_new_vendor"] is True and v["already_sent"] is None
    assert v["required_doc_types"] == ["gst_certificate", "cancelled_cheque|bank_proof"]
    assert {d["doc_type"] for d in v["documents"]} == {"gst_certificate", "cancelled_cheque"}
    assert [(ln["awarded_qty"], ln["remaining_qty"], ln["unit_price"]) for ln in v["lines"]] == [(10, 10, 100), (4, 4, 50)]
    assert all(ln["store_item_id"] for ln in v["lines"])
    # Prices follow the Prices switch of R.F.Q: a viewer without it gets blanks.
    blind = plain_user(db, "s1.blind@premnathrail.com", ["p2p:rfq:view", "p2p:rfq.send_to_accounts:view"])
    w["rfq"] = db.get(RFQ, w["rfq_id"])
    w["rfq"].buyer_id = blind.id
    db.commit()
    masked = client.get(f"{RFQS}/{w['rfq_id']}/send-to-accounts/preview", headers=h(blind)).json()["vendors"][0]
    assert all(ln["unit_price"] is None for ln in masked["lines"])


def test_a_new_vendor_can_be_sent_without_papers_and_accounts_still_check_them(client, db):
    """Papers are optional at Send (owner, 2026-11-27); the new-vendor flag stays so Accounts must do 'Papers checked'."""
    w = world(client, db, "s2", gst="regular", seed_docs=True)
    with mail_stub():
        r = send(client, w, docs=[])
        assert r.status_code == 200, r.text
    h = db.query(RFQVendorHandoff).one()
    assert h.is_new_vendor is True and h.papers_checked_at is None and not h.shared_documents


def test_unregistered_new_vendor_needs_only_a_bank_proof(client, db):
    w = world(client, db, "s3", gst="unregistered", seed_docs=True)
    with mail_stub():
        r = send(client, w, docs=[w["docs"][1]])
    assert r.status_code == 200, r.text


def test_send_creates_the_handoff_mails_the_desk_with_files_and_moves_the_stage(client, db):
    w = world(client, db, "s4", gst="regular", seed_docs=True)
    with mail_stub() as calls:
        r = send(client, w, docs=w["docs"], note="Urgent for site")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["stage"] == "sent_to_accounts" and body["stage_label"] == "With Accounts"
    assert body["mail"]["status"] == "sent"
    hand = body["handoffs"][0]
    assert hand["vendor_name"] == w["v1"].name and hand["state"] == "awaiting_po" and hand["is_new_vendor"] is True
    assert hand["mail_status"] == "sent" and hand["reopen_pending"] is False
    # One mail per PO desk user from the buyer's own mailbox, replies to the buyer, with both files attached.
    assert sorted(m["to"] for m in calls.sent) == sorted([w["d1"].email, w["d2"].email])
    m = calls.sent[0]
    assert m["from"] == w["buyer"].email and m["reply_to"][0][0] == w["buyer"].email
    # The GST certificate is attached; the cancelled cheque (bank paper) is never attached - it is opened in Purchase Orders.
    assert [a["name"] for a in m["attachments"]] == ["gst.pdf"] and "cheque.pdf" in m["html"] and "never attached" in m["html"]
    assert "Urgent for site" in m["html"] and "0.5% per week" in m["html"] and "Net 45 days" in m["html"]
    assert "/dashboard/p2p/purchase-orders/sent/" in m["html"] and "po-desk" not in m["html"]
    # Bell for each desk user, both audit trails, one snapshot row per file.
    for u in (w["d1"], w["d2"]):
        assert db.query(Notification).filter_by(user_id=u.id, notification_type="p2p_po_desk_new").count() == 1
    assert db.query(AuditLog).filter_by(entity_type="rfq", entity_id=w["rfq_id"], action="sent_to_accounts").count() == 1
    assert db.query(AuditLog).filter_by(entity_type="p2p_request", entity_id=w["pr_id"], action="sent_to_accounts").count() == 1
    row = db.query(RFQVendorHandoff).one()
    assert sorted(d.doc_type for d in row.shared_documents) == ["cancelled_cheque", "gst_certificate"]


def test_files_over_three_mb_go_as_links_only(client, db):
    w = world(client, db, "s5", gst="unregistered")
    big = vendor_doc(db, w["v1"].id, "catalog", "catalog.pdf", size=4 * 1024 * 1024)
    with mail_stub() as calls:
        r = send(client, w, docs=[w["docs"][1], big])
    assert r.status_code == 200, r.text
    assert r.json()["mail"]["status"] == "links_only" and r.json()["handoffs"][0]["mail_status"] == "links_only"
    assert calls.downloads == [] and all(not m["attachments"] for m in calls.sent)
    assert "too large" in r.json()["mail"]["message"]


def test_a_mail_failure_never_rolls_the_handoff_back_and_can_be_resent(client, db):
    w = world(client, db, "s6")
    with mail_stub(fail_for=(w["d1"].email, w["d2"].email)):
        r = send(client, w)
    assert r.status_code == 200, r.text
    assert r.json()["mail"]["status"] == "failed" and r.json()["handoffs"][0]["mail_status"] == "failed"
    hid = r.json()["handoffs"][0]["id"]
    assert "mailbox unavailable" in r.json()["handoffs"][0]["mail_error"]
    with mail_stub() as calls:
        again = client.post(f"{RFQS}/{w['rfq_id']}/handoffs/{hid}/resend-mail", headers=h(w["buyer"]))
    assert again.status_code == 200 and again.json() == {"mail_status": "sent", "mail_error": None} and len(calls.sent) == 2


def test_guards_draft_second_send_unknown_quote_and_no_desk_users(client, db):
    w = world(client, db, "s7")
    other = client.post(f"{RFQS}/{w['rfq_id']}/send-to-accounts", json={"vendors": []}, headers=h(w["buyer"]))
    assert other.status_code == 422 and "Pick at least one vendor" in other.json()["detail"]
    bad = send(client, w, vendor_quotation_id=999999)
    assert bad.status_code == 422 and "not on RFQ" in bad.json()["detail"]
    set_desk_users(db, [])
    none = send(client, w)
    assert none.status_code == 409 and "Accounts: make the PO" in none.json()["detail"] and "Role & Permissions" in none.json()["detail"]
    assert "PO desk" not in none.json()["detail"] and "Purchase Orders" in none.json()["detail"]
    set_desk_users(db, [w["d1"]])
    with mail_stub():
        assert send(client, w).status_code == 200
        twice = send(client, w)
    assert twice.status_code == 409 and "already with Accounts" in twice.json()["detail"] and "Ask to reopen" in twice.json()["detail"]
    rfq = db.get(RFQ, w["rfq_id"])
    rfq.status = "draft"
    db.commit()
    again = send(client, w)
    assert again.status_code == 409


def test_a_draft_rfq_cannot_be_sent_and_a_legacy_rfq_is_finished_the_old_way(client, db):
    w = world(client, db, "s8")
    rfq = db.get(RFQ, w["rfq_id"])
    rfq.status = "draft"
    db.commit()
    r = send(client, w)
    assert r.status_code == 409 and "still a draft" in r.json()["detail"]
    rfq.status, rfq.stage = "locked", None
    db.commit()
    r = send(client, w)
    assert r.status_code == 409 and "before Send to Accounts existed" in r.json()["detail"]


def test_document_of_another_vendor_is_refused(client, db):
    w = world(client, db, "s9", gst="unregistered")
    from app.tests.p2p_desk_helpers import vendor
    stranger = vendor(db, "V-S9X", "Other vendor s9", gst="unregistered")
    foreign = vendor_doc(db, stranger.id, "bank_proof", "theirs.pdf")
    with mail_stub():
        r = send(client, w, docs=[foreign])
    assert r.status_code == 422 and "is not a file of" in r.json()["detail"]


def test_permissions_and_ownership_on_send(client, db):
    w = world(client, db, "s10")
    no_feature = plain_user(db, "s10.nofeature@premnathrail.com", ["p2p:rfq:view"])
    assert send(client, w, who=no_feature).status_code == 403
    other_buyer = make_user(db, "s10.other@premnathrail.com", assigned_apps=("purchase",))
    r = send(client, w, who=other_buyer)
    assert r.status_code == 403 and "belongs to" in r.json()["detail"]
    assert client.get(f"{RFQS}/{w['rfq_id']}/send-to-accounts/preview", headers=h(no_feature)).status_code == 403


def test_the_buyers_own_upload_po_is_closed_once_the_rfq_has_a_stage(client, db):
    w = world(client, db, "s11")
    r = post_upload_po(client, w["buyer"], w["rfq_id"], {"vendor_quotation_id": w["q1"]["id"], "ship_to_location_id": 1,
                                                         "lines": [{"pr_item_id": w["l1"], "unit_price": 10, "tax_rate": 18}]}, "T-S11")
    assert r.status_code == 409 and "Send to Accounts" in r.json()["detail"] and "PO desk" not in r.json()["detail"]


# ── Back to quotes (spec 2.4) ────────────────────────────────────────────────

def test_back_to_quotes_clears_awards_without_approval_and_tells_the_buyer(client, db):
    w = world(client, db, "b1")
    head = w["head"]
    r = client.post(f"{RFQS}/{w['rfq_id']}/back-to-quotes", json={"reason": "price changed", "vendor_quotation_ids": None}, headers=h(head))
    assert r.status_code == 200, r.text
    assert r.json()["awarded_line_count"] == 0 and r.json()["stage"] == "selection"
    assert db.query(AuditLog).filter_by(entity_type="rfq", entity_id=w["rfq_id"], action="awards_cleared").count() == 1
    assert db.query(AuditLog).filter_by(entity_type="p2p_request", entity_id=w["pr_id"], action="awards_cleared").count() == 1
    assert db.query(Notification).filter_by(user_id=w["buyer"].id, notification_type="p2p_rfq_awards_cleared").count() == 1
    again = client.post(f"{RFQS}/{w['rfq_id']}/back-to-quotes", json={"reason": "again please"}, headers=h(w["buyer"]))
    assert again.status_code == 409 and "Nothing is awarded" in again.json()["detail"]


def test_back_to_quotes_needs_a_reason_the_award_tick_and_the_owner(client, db):
    w = world(client, db, "b2")
    short = client.post(f"{RFQS}/{w['rfq_id']}/back-to-quotes", json={"reason": "no"}, headers=h(w["buyer"]))
    assert short.status_code == 422 and "at least 5 characters" in short.json()["detail"]
    nope = plain_user(db, "b2.noaward@premnathrail.com", ["p2p:rfq:view", "p2p:rfq:edit"])
    assert client.post(f"{RFQS}/{w['rfq_id']}/back-to-quotes", json={"reason": "long enough"}, headers=h(nope)).status_code == 403
    stranger = make_user(db, "b2.other@premnathrail.com", assigned_apps=("purchase",))
    assert client.post(f"{RFQS}/{w['rfq_id']}/back-to-quotes", json={"reason": "long enough"}, headers=h(stranger)).status_code == 403


def test_after_a_handoff_back_to_quotes_and_award_changes_are_refused_with_the_reopen_hint(client, db):
    w = world(client, db, "b3")
    with mail_stub():
        assert send(client, w).status_code == 200
    r = client.post(f"{RFQS}/{w['rfq_id']}/back-to-quotes", json={"reason": "change of mind"}, headers=h(w["buyer"]))
    assert r.status_code == 409 and "already with Accounts" in r.json()["detail"] and "Ask to reopen" in r.json()["detail"]
    q = w["q1"]
    qi = next(i["id"] for i in q["items"] if i["pr_item_id"] == w["l1"])
    aw = client.post(f"{RFQS}/{w['rfq_id']}/awards", json={"awards": [{"pr_item_id": w["l1"], "vendor_quotation_item_id": qi, "quantity": 0}]},
                     headers=h(w["buyer"]))
    assert aw.status_code == 409 and "already with Accounts" in aw.json()["detail"]
    quote = client.put(f"{RFQS}/{w['rfq_id']}/line-quotations/{q['id']}", headers=h(w["buyer"]),
                       json={"vendor_id": w["v1"].id, "items": [{"pr_item_id": w["l1"], "unit_price": 90, "gst_rate": 18}]})
    assert quote.status_code == 409 and "already with Accounts" in quote.json()["detail"]
    assert db.query(RFQVendorHandoff).filter(RFQVendorHandoff.withdrawn_at.is_(None)).count() == 1


# ── The buyer's expected delivery date (owner, 2026-11-30) ──────────────────

def test_send_takes_the_delivery_days_from_the_quote_record(client, db):
    """Owner, 2026-12-02: Send to Accounts asks no delivery days; the longest delivery days on the vendor's awarded
    quote lines are used, none when the quote recorded none, and a value the client still sends wins."""
    from app.modules.p2p.models.vendor_quotation import VendorQuotationItem

    w = world(client, db, "due1", seed_docs=True)
    for n, qi in enumerate(db.query(VendorQuotationItem).filter_by(vendor_quotation_id=w["q1"]["id"]).order_by(VendorQuotationItem.id)):
        qi.delivery_days = 12 if n == 0 else 20
    db.commit()
    r = send(client, w, delivery_days=None)
    assert r.status_code == 200, r.text
    assert r.json()["handoffs"][0]["delivery_days"] == 20

    w2 = world(client, db, "due2", seed_docs=True)
    r = send(client, w2, delivery_days=None)
    assert r.status_code == 200, r.text
    assert r.json()["handoffs"][0]["delivery_days"] is None

    w3 = world(client, db, "due3", seed_docs=True)
    r = send(client, w3, delivery_days=800)
    assert r.status_code == 422 and "between 0 and 730" in r.json()["detail"]
    r = send(client, w3, delivery_days=10)
    assert r.status_code == 200, r.text
    assert r.json()["handoffs"][0]["delivery_days"] == 10
