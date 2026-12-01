"""Fix wave after the security / reviewer / compliance reviews of Send to Accounts and the PO desk (2026-11-26): KYC of a new vendor,
GSTIN at send, separation of duties, read-only desk scope, safe mail, close rules, advance payments, partners told, shared files kept."""
from datetime import date

from app.modules.accounts.models.payment_transaction import PaymentTransaction
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.notification import Notification
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.p2p import rfq_handoff
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.models.rfq_reopen_request import RFQReopenRequest
from app.tests.p2p_desk_helpers import (
    DESK, RFQS, approve_po, check_papers, desk_upload, desk_user, h, mail_stub, plain_user, send, set_desk_users, valid_gstin, vendor_doc, world,
)
from app.tests.p2p_po_helpers import make_ship_to
from app.tests.test_p2p_requests import _purchaser, _sqlite_number_series, make_user  # noqa: F401 - autouse fixture


def _sent(client, db, tag, **kw):
    w = world(client, db, tag, **kw)
    with mail_stub():
        r = send(client, w)
    assert r.status_code == 200, r.text
    w["hid"] = r.json()["handoffs"][0]["id"]
    return w


# ── KYC: a new vendor's papers are checked before its first PO (H3) ──────────

def test_a_new_vendors_po_waits_for_papers_checked_by_someone_who_did_not_choose_it(client, db, monkeypatch):
    # The mandatory check is switched off for now (2026-11-30); this keeps the rule tested for when it is switched on again.
    monkeypatch.setattr("app.modules.p2p.rfq_handoff.NEW_VENDOR_PAPERS_REQUIRED", True)
    w = _sent(client, db, "k1")
    refused = desk_upload(client, db, w["hid"], w["d1"], w, papers=False)
    assert refused.status_code == 409 and "Papers checked" in refused.json()["detail"] and "GST certificate and bank proof" in refused.json()["detail"]
    q = client.get(f"{DESK}/queue", headers=h(w["d1"])).json()["rows"][0]
    assert q["papers_checked"] is False and q["papers_checked_by_name"] is None
    # The buyer sent the vendor (and holds Create on Purchase Orders in this test world): they cannot check it.
    chooser = check_papers(client, w["hid"], w["buyer"])
    assert chooser.status_code == 403 and "separation of duties" in chooser.json()["detail"]
    viewer = plain_user(db, "k1.viewer@premnathrail.com", ["p2p:purchase_orders:view"])
    assert check_papers(client, w["hid"], viewer).status_code == 403
    ok = check_papers(client, w["hid"], w["d2"], note="GST certificate and cheque match the master")
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["papers_checked"] is True and body["papers_checked_by_name"] == w["d2"].name and "match the master" in body["papers_check_note"]
    again = check_papers(client, w["hid"], w["d1"])
    assert again.status_code == 409 and "already checked" in again.json()["detail"]
    assert db.query(AuditLog).filter_by(entity_type="rfq", entity_id=w["rfq_id"], action="vendor_papers_checked").count() == 1
    assert desk_upload(client, db, w["hid"], w["d1"], w, papers=False).status_code == 200
    q = client.get(f"{DESK}/queue", headers=h(w["d1"])).json()["rows"][0]
    assert q["papers_checked"] is True and q["papers_checked_by_name"] == w["d2"].name


def test_a_vendor_with_an_approved_po_is_not_new_but_a_draft_or_cancelled_one_does_not_count(client, db):
    w = world(client, db, "k2")
    vid = w["v1"].id
    assert rfq_handoff.is_new_vendor(db, vid) is True
    for status in ("draft", "cancelled"):
        db.add(P2PPurchaseOrder(po_number=f"PO-K2-{status}", vendor_id=vid, status=status, po_date=date.today()))
    db.commit()
    assert rfq_handoff.is_new_vendor(db, vid) is True
    db.add(P2PPurchaseOrder(po_number="PO-K2-issued", vendor_id=vid, status="issued", po_date=date.today()))
    db.commit()
    assert rfq_handoff.is_new_vendor(db, vid) is False


def test_a_registered_new_vendor_needs_a_valid_gstin_on_the_master_at_send(client, db):
    w = world(client, db, "k3", gst="regular")
    w["v1"].gstin = None
    db.commit()
    with mail_stub():
        none = send(client, w)
        assert none.status_code == 422 and "no GSTIN" in none.json()["detail"] and "Procurement > Vendors" in none.json()["detail"]
        w["v1"].gstin = "07AAAPL0001A1Z0"  # right shape, wrong check character
        db.commit()
        bad = send(client, w)
        assert bad.status_code == 422 and "check-digit" in bad.json()["detail"]
        w["v1"].gstin = valid_gstin(7)
        db.commit()
        assert send(client, w, docs=w["docs"]).status_code == 200  # a registered new vendor also shares its GST certificate


# ── separation of duties on the desk PO (SoD helper) ─────────────────────────

def test_the_buyer_holding_purchase_orders_create_cannot_change_prices_on_the_accounts_po(client, db):
    w = _sent(client, db, "s1")
    up = desk_upload(client, db, w["hid"], w["d1"], w)
    assert up.status_code == 200, up.text
    po = db.get(P2PPurchaseOrder, up.json()["id"])
    po.status = "draft"
    db.commit()
    url = f"{RFQS}/{w['rfq_id']}/po-draft/{po.id}"
    item = po.items[0]
    r = client.patch(url, json={"items": [{"id": item.id, "unit_price": 1, "tax_rate": 18}]}, headers=h(w["buyer"]))
    assert r.status_code == 403 and "separation of duties" in r.json()["detail"]
    assert client.post(f"{url}/submit", headers=h(w["buyer"])).status_code == 403
    ok = client.patch(url, json={"items": [{"id": item.id, "unit_price": 99, "tax_rate": 18}]}, headers=h(w["d2"]))
    assert ok.status_code == 200, ok.text
    # The one who awarded the vendor counts as having chosen it too (even when not the buyer on record).
    db.expire_all()
    awarder = desk_user(db, "s1.awarder@premnathrail.com")
    from app.modules.p2p.models.vendor_quotation import VendorQuotationItem
    db.query(VendorQuotationItem).filter_by(vendor_quotation_id=w["q1"]["id"]).update({"awarded_by_id": awarder.id})
    db.commit()
    assert client.patch(url, json={"delivery_terms": "x"}, headers=h(awarder)).status_code == 403


# ── the desk's PO visibility is read-only ────────────────────────────────────

def test_the_desk_reads_its_pos_but_cannot_write_them_through_the_purchase_order_routes(client, db):
    w = _sent(client, db, "r1")
    up = desk_upload(client, db, w["hid"], w["d1"], w)
    pid = up.json()["id"]
    narrow = desk_user(db, "r1.narrow@premnathrail.com", scope={"p2p": "assigned"})
    assert client.get(f"/api/v1/p2p/purchase-orders/{pid}", headers=h(narrow)).status_code == 200
    r = client.patch(f"/api/v1/p2p/purchase-orders/{pid}", json={"delivery_terms": "changed"}, headers=h(narrow))
    assert r.status_code == 403 and "outside your data access" in r.json()["detail"]
    item = db.get(P2PPurchaseOrder, pid).items[0]
    link = client.post(f"/api/v1/p2p/purchase-orders/{pid}/items/{item.id}/link-item", json={"store_item_id": item.store_item_id}, headers=h(narrow))
    assert link.status_code == 403


# ── shared files: permission before lookup; bank papers never attached; mail ──

def test_a_vendor_file_is_opened_only_after_the_permission_check_and_needs_the_vendor_documents_tick(client, db):
    w = _sent(client, db, "f1")
    nobody = plain_user(db, "f1.nobody@premnathrail.com")
    # A stranger gets 403 whether or not the entry / file exists: nothing is learned from a 404.
    assert client.get(f"{DESK}/handoffs/999999/documents/1/content", headers=h(nobody)).status_code == 403
    assert client.get(f"{DESK}/handoffs/{w['hid']}/documents/999999/content", headers=h(nobody)).status_code == 403
    # The RFQ's buyer without the Vendors > Documents tick is refused too; with it they open the file.
    owner = plain_user(db, "f1.owner@premnathrail.com", ["p2p:rfq:view"])
    db.get(RFQ, w["rfq_id"]).buyer_id = owner.id
    db.commit()
    shared_id = client.get(f"{DESK}/handoffs/{w['hid']}", headers=h(w["d1"])).json()["documents"][0]["id"]
    refused = client.get(f"{DESK}/handoffs/{w['hid']}/documents/{shared_id}/content", headers=h(owner))
    assert refused.status_code == 403 and "ocuments" in refused.json()["detail"]
    owner.granular_permissions = ["p2p:rfq:view", "p2p:vendors:view", "p2p:vendors.documents:view"]
    db.commit()
    with mail_stub():
        assert client.get(f"{DESK}/handoffs/{w['hid']}/documents/{shared_id}/content", headers=h(owner)).status_code == 200
        # The row must belong to THIS entry (IDOR) - a desk user asking another entry's file id gets a 404.
        assert client.get(f"{DESK}/handoffs/{w['hid']}/documents/999999/content", headers=h(w["d1"])).status_code == 404


def test_mail_rates_files_audit_and_error_are_safe(client, db):
    w = world(client, db, "m1")
    blind = plain_user(db, "m1.blind@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:create",
                                                         "p2p:purchase_orders.documents:view"])  # no Purchase Orders Prices switch
    set_desk_users(db, [w["d1"], blind])
    long_error = "Graph error 550: " + "x" * 900
    with mail_stub(fail_for=()) as calls:
        r = send(client, w, docs=[w["docs"][0], w["docs"][1]])
        assert r.status_code == 200, r.text
        mails = {m["to"]: m for m in calls.sent}
    priced, masked = mails[w["d1"].email]["html"], mails[blind.email]["html"]
    assert "100.00" in priced and "100.00" not in masked  # the rate column is blank for a recipient without prices
    for m in calls.sent:
        assert [a["name"] for a in m["attachments"]] == ["gst.pdf"]  # the cancelled cheque is never attached
        assert "cheque.pdf" in m["html"] and "Open in Purchase Orders" in m["html"] and "PO Desk" not in m["html"]
    audit = db.query(AuditLog).filter_by(entity_type="rfq", entity_id=w["rfq_id"], action="po_desk_mail").one()
    assert w["d1"].name in audit.summary and blind.name in audit.summary and "gst.pdf" in audit.summary and "only in Purchase Orders: cheque.pdf" in audit.summary
    # A failing mailbox: only a status code and a short readable message are kept (<= 300 characters), never the raw body.
    from app.modules.p2p.rfq_handoff import short_mail_error
    short = short_mail_error(long_error)
    assert short.startswith("Mail error 550:") and len(short) <= 300
    nested = short_mail_error('Graph error 404: {"error":{"code":"ErrorInvalidUser","message":"The requested user is invalid."}}')
    assert nested == "Mail error 404: The requested user is invalid."


# ── Close PO rules ───────────────────────────────────────────────────────────

def test_close_po_is_for_desk_pos_needs_ten_characters_and_audits_the_value(client, db):
    w = _sent(client, db, "c1")
    pid = desk_upload(client, db, w["hid"], w["d1"], w).json()["id"]
    approve_po(client, w, pid)
    assert client.post(f"{DESK}/purchase-orders/{pid}/move-to-grn", json={}, headers=h(w["d1"])).status_code == 200
    short = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "too short"}, headers=h(w["d1"]))
    assert short.status_code == 422 and "at least 10 characters" in short.json()["detail"]
    ok = client.post(f"{DESK}/purchase-orders/{pid}/close", json={"reason": "Vendor cannot supply the balance"}, headers=h(w["d1"]))
    assert ok.status_code == 200, ok.text
    for entity, eid in (("p2p_purchase_order", pid), ("p2p_request", w["pr_id"]), ("rfq", w["rfq_id"])):
        row = db.query(AuditLog).filter_by(entity_type=entity, entity_id=eid, action="po_closed").one()
        assert w["v1"].name in row.summary and "value 1,200.00 before GST" in row.summary and "Desk bolt c1 1 10" in row.summary
    # Goods can't be received on a closed PO: the message names who closed it, when and why.
    grn = client.post("/api/v1/p2p/goods-receipts", json={"purchase_order_id": pid, "items": []}, headers=h(w["buyer"]))
    assert grn.status_code == 409 and "was closed by" in grn.json()["detail"] and "Vendor cannot supply the balance" in grn.json()["detail"]
    assert "raise a new requisition" in grn.json()["detail"]


def test_a_po_that_is_not_the_desks_is_not_closed_on_the_desk(client, db):
    from app.tests.p2p_po_helpers import post_upload_po
    w = world(client, db, "c2")
    db.get(RFQ, w["rfq_id"]).stage = None
    db.commit()
    po = post_upload_po(client, w["buyer"], w["rfq_id"], {
        "vendor_quotation_id": w["q1"]["id"], "ship_to_location_id": make_ship_to(db).id,
        "lines": [{"pr_item_id": w["l1"], "unit_price": 100, "tax_rate": 18}, {"pr_item_id": w["l2"], "unit_price": 50, "tax_rate": 18}]}, "T-C2X").json()
    r = client.post(f"{DESK}/purchase-orders/{po['id']}/close", json={"reason": "No longer needed at all"}, headers=h(w["d1"]))
    assert r.status_code == 409 and "not uploaded by Accounts" in r.json()["detail"]


# ── approval risk flag: rate differs from the award (M3) ─────────────────────

def test_a_desk_rate_that_differs_from_the_award_is_flagged_for_the_approvers(client, db):
    w = _sent(client, db, "a1")
    r = desk_upload(client, db, w["hid"], w["d1"], w, tally="T-A1", )
    assert r.status_code == 200, r.text
    db.expire_all()
    req = db.query(ApprovalRequest).filter_by(entity_type="p2p_purchase_order", entity_id=r.json()["id"]).one()
    assert "rate differs from award" not in req.title and req.context["rate_differs_from_award"] is False  # same rates as awarded
    # A second vendor sent, uploaded at another rate.
    w2 = _sent(client, db, "a2")
    from app.tests.p2p_desk_helpers import desk_details
    import json as _json
    from app.tests.p2p_po_helpers import PDF, sharepoint_stub
    body = desk_details(db, w2)
    body["lines"][0]["unit_price"] = 120  # awarded at 100
    check_papers(client, w2["hid"], w2["d2"])
    with sharepoint_stub():
        up = client.post(f"{DESK}/handoffs/{w2['hid']}/upload-po", data={"tally_po_no": "T-A2", "details": _json.dumps(body)},
                         files={"file": ("tally.pdf", PDF, "application/pdf")}, headers=h(w2["d1"]))
    assert up.status_code == 200, up.text
    db.expire_all()
    req = db.query(ApprovalRequest).filter_by(entity_type="p2p_purchase_order", entity_id=up.json()["id"]).one()
    assert "rate differs from award on 1 line(s)" in req.title and req.context["rate_differs_from_award"] is True


# ── reopen: advance payments, buyer excluded from the desk stage, request id, partners ──

def test_an_advance_payment_on_the_po_blocks_taking_the_vendor_back(client, db):
    w = _sent(client, db, "o1")
    pid = desk_upload(client, db, w["hid"], w["d1"], w).json()["id"]
    db.add(PaymentTransaction(payment_number="PAY-O1-1", payment_type="vendor", payment_mode="neft", payment_date=date.today(), amount=500,
                              bank_account_id=1, vendor_id=w["v1"].id, purchase_order_id=pid, status="posted"))
    db.commit()
    r = client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests", json={"vendor_quotation_ids": [w["q1"]["id"]], "reason": "Wrong vendor was awarded"},
                    headers=h(w["buyer"]))
    assert r.status_code == 409 and "PAY-O1-1" in r.json()["detail"] and "ask Finance to reverse it" in r.json()["detail"]


def test_the_buyer_is_never_an_approver_of_the_desk_stage_and_the_request_keeps_its_engine_id(client, db):
    w = _sent(client, db, "o2")
    set_desk_users(db, [w["d1"], w["d2"], w["buyer"]])  # the buyer is also on the desk list
    asker = w["head"]  # the Purchase head asks (admin)
    r = client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests", json={"vendor_quotation_ids": [w["q1"]["id"]], "reason": "Vendor quoted again, price is lower now"},
                    headers=h(asker))
    assert r.status_code == 200, r.text
    db.expire_all()
    req = db.query(ApprovalRequest).filter_by(entity_type="p2p_rfq_reopen", entity_id=w["rfq_id"]).one()
    stage1 = sorted(s.approver.name for s in req.steps if s.sequence == 1 and s.status == "pending")
    assert stage1 == sorted([w["d1"].name, w["d2"].name])  # the buyer is not on the Accounts stage
    assert db.query(RFQReopenRequest).one().approval_request_id == req.id


def test_when_the_only_desk_user_is_the_buyer_nobody_independent_can_approve(client, db):
    w = _sent(client, db, "o3")
    set_desk_users(db, [w["buyer"]])
    r = client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests", json={"vendor_quotation_ids": [w["q1"]["id"]], "reason": "Vendor quoted again, price is lower now"},
                    headers=h(w["head"]))
    assert r.status_code == 409 and "can't approve both stages" in r.json()["detail"] and "add another Accounts user" in r.json()["detail"]


def test_partners_are_told_when_a_fully_approved_po_is_cancelled_by_a_reopen(client, db):
    w = _sent(client, db, "p1")
    partner = make_user(db, "p1.partner@premnathrail.com", assigned_apps=("p2p",), is_partner=True)
    pid = desk_upload(client, db, w["hid"], w["d1"], w, tally="T-P1").json()["id"]
    approve_po(client, w, pid)
    assert client.post(f"/api/v1/p2p/requests/{w['pr_id']}/approve-po", json={"comment": "x", "po_id": pid}, headers=h(partner)).status_code in (200, 409)
    assert client.post(f"{RFQS}/{w['rfq_id']}/reopen-requests", json={"vendor_quotation_ids": [w["q1"]["id"]], "reason": "Vendor quoted again, price is lower now"},
                       headers=h(w["buyer"])).status_code == 200
    req = db.query(ApprovalRequest).filter_by(entity_type="p2p_rfq_reopen", entity_id=w["rfq_id"], status="pending").one()
    done = client.post(f"/api/v1/approvals/requests/{req.id}/decide", json={"decision": "approve", "comment": "Checked"}, headers=h(w["d2"]))
    assert done.status_code == 200, done.text
    note = db.query(Notification).filter_by(user_id=partner.id, notification_type="p2p_po_cancelled_after_approval").one()
    assert "T-P1" not in note.title and w["v1"].name in note.message and "Cancel Tally PO T-P1" in note.message and "Vendor quoted again" in note.message


# ── PR line actions respect a vendor already with Accounts ───────────────────

def test_moving_or_short_closing_a_line_of_a_vendor_with_accounts_says_ask_to_reopen(client, db):
    w = _sent(client, db, "l1")
    new_buyer = _purchaser(db, "l1.newbuyer@premnathrail.com")
    r = client.post(f"/api/v1/p2p/requests/{w['pr_id']}/lines/{w['l1']}/reassign-buyer",
                    json={"buyer_id": new_buyer.id, "reason": "Workload balancing"}, headers=h(w["head"]))
    assert r.status_code == 409 and "already with Accounts" in r.json()["detail"] and "Ask to reopen" in r.json()["detail"], r.text
    sc = client.post(f"/api/v1/p2p/requests/{w['pr_id']}/lines/{w['l1']}/short-close",
                     json={"quantity": 5, "reason": "Not needed any more"}, headers=h(w["buyer"]))
    assert sc.status_code == 409 and "already with Accounts" in sc.json()["detail"]
    db.expire_all()
    assert db.query(RFQVendorHandoff).filter(RFQVendorHandoff.withdrawn_at.is_(None)).count() == 1


def test_short_closing_a_line_before_the_handoff_moves_the_rfq_back_to_selection(client, db):
    w = world(client, db, "l2")
    sc = client.post(f"/api/v1/p2p/requests/{w['pr_id']}/lines/{w['l1']}/short-close",
                     json={"quantity": 4, "reason": "Not needed any more"}, headers=h(w["buyer"]))
    assert sc.status_code == 200, sc.text
    db.expire_all()
    assert db.get(RFQ, w["rfq_id"]).stage == "selection"


# ── vendor documents: shared files are kept; at most 10 per upload ───────────

def test_a_file_shared_with_the_desk_is_not_deleted_and_an_upload_takes_at_most_ten_files(client, db):
    w = _sent(client, db, "v1")
    admin = w["head"]
    doc = w["docs"][1]
    r = client.delete(f"/api/v1/p2p/vendors/{w['v1'].id}/documents/{doc.id}", headers=h(admin))
    assert r.status_code == 409 and "shared with Accounts" in r.json()["detail"] and "Upload the corrected file" in r.json()["detail"]
    free = vendor_doc(db, w["v1"].id, "other", "spare.pdf")
    assert client.delete(f"/api/v1/p2p/vendors/{w['v1'].id}/documents/{free.id}", headers=h(admin)).status_code == 200
    files = [("files", (f"f{n}.pdf", b"%PDF-1.4\n", "application/pdf")) for n in range(11)]
    many = client.post(f"/api/v1/p2p/vendors/{w['v1'].id}/documents", data={"doc_type": "other"}, files=files, headers=h(admin))
    assert many.status_code == 422 and "at most 10" in many.json()["detail"]


# ── purchase tracking summary: formula-looking names stay text ───────────────

def test_summary_labels_are_neutralised_against_formula_injection():
    from openpyxl import Workbook
    from app.modules.p2p.reports.purchase_tracking import _summary_tables
    ws = Workbook().active
    _summary_tables(ws, 5, [("=SUM(A1)", 1)], [("=HYPERLINK(\"http://x\")", 2), ("Normal buyer", 1)])
    assert ws.cell(row=6, column=1).value == "'=SUM(A1)"
    assert ws.cell(row=6, column=4).value.startswith("'=HYPERLINK") and ws.cell(row=7, column=4).value == "Normal buyer"


def test_papers_checked_is_optional_for_now(client, db):
    """Owner, 2026-11-30: a new vendor's PO can be uploaded without 'Papers checked'; the button stays available."""
    w = _sent(client, db, "k1opt")
    detail = client.get(f"{DESK}/handoffs/{w['hid']}", headers=h(w["d1"])).json()
    assert detail["is_new_vendor"] is True and detail["papers_required"] is False
    r = desk_upload(client, db, w["hid"], w["d1"], w, papers=False)
    assert r.status_code == 200, r.text
