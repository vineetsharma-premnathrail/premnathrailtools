"""Tally number everywhere (owner, 2026-12-07): once Accounts uploaded the Tally PO, its number (external_ref) is shown first and the
portal number (PO-YYYY-NNNN) beside it - in API responses, the vendor mail, the approval request and the notifications."""
from app.modules.accounts.models.vendor import Vendor
from app.modules.main.models.notification import Notification
from app.modules.organization.services import approval_engine as engine
from app.modules.p2p import approvals as p2p_approvals
from app.modules.p2p import po_terms
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.po_ref import po_label, po_phrase
from app.tests.test_p2p_pr_lines import _h, _line, _po, _release, _rfq, _seq, _world, _line_routers  # noqa: F401

API = "/api/v1/p2p/purchase-orders"


def _tally_po(client, db, *, tally="TLY/25-26/0042", submit=True, release=False):
    w = _world(client, db)
    v = Vendor(code=f"V-TLY-{next(_seq)}", name="Steel House", gst_registration_type="unregistered",
               contacts=[{"name": "Ravi", "designation": None, "phones": [], "emails": ["ravi@steel.example"]}],
               contact_name="Ravi", contact_email="ravi@steel.example")
    db.add(v)
    db.commit()
    l1 = _line(db, w, w.mat)
    rfq = _rfq(db, w, w.a, {l1.id: 10}, f"RFQ-TLY-{next(_seq)}")
    po = _po(db, w, w.a, {l1.id: 10}, f"PO-2026-{9000 + next(_seq)}", vendor="Steel House", rfq=rfq, submit=False)
    po = db.get(P2PPurchaseOrder, po.id)
    po.vendor_id = v.id
    po.document_sharepoint_path = "Procurement-media/po.pdf"
    po.document_filename = "po.pdf"
    if tally:
        po.external_ref = tally
    db.commit()
    if submit:
        pr = db.get(P2PRequest, po.p2p_request_id)
        p2p_approvals.submit_po(db, pr, po, w.a)
        db.commit()
        if release:
            _release(db, w, po)
    return w, db.get(P2PPurchaseOrder, po.id)


def test_po_detail_and_list_carry_tally_po_number_beside_po_number(client, db):
    w, po = _tally_po(client, db)
    d = client.get(f"{API}/{po.id}", headers=_h(w.admin)).json()
    assert d["po_number"] == po.po_number and d["tally_po_number"] == "TLY/25-26/0042"
    rows = client.get(API, headers=_h(w.admin)).json()
    mine = next(r for r in rows if r["id"] == po.id)
    assert mine["tally_po_number"] == "TLY/25-26/0042" and mine["po_number"] == po.po_number


def test_po_without_tally_upload_has_null_tally_number_and_search_matches_either_number(client, db):
    w, bare = _tally_po(client, db, tally=None, submit=False)
    assert client.get(f"{API}/{bare.id}", headers=_h(w.admin)).json()["tally_po_number"] is None
    w2, po = _tally_po(client, db, tally="TLY/ZZ-77")
    by_tally = client.get(API, params={"search": "ZZ-77"}, headers=_h(w2.admin)).json()
    assert [r["id"] for r in by_tally] == [po.id]
    by_portal = client.get(API, params={"search": po.po_number}, headers=_h(w2.admin)).json()
    assert po.id in [r["id"] for r in by_portal]


def test_po_list_is_denied_without_the_purchase_orders_tab_and_still_scoped(client, db):
    w, po = _tally_po(client, db)
    assert client.get(API, headers=_h(w.req)).status_code == 403  # requester has no Purchase Orders tab
    assert client.get(f"{API}/{po.id}", headers=_h(w.req)).status_code == 403


def test_approval_request_title_and_reference_use_the_tally_number(client, db):
    w, po = _tally_po(client, db)
    req = engine.latest_request(db, p2p_approvals.PO_ENTITY, po.id)
    assert req.title.startswith("Tally PO TLY/25-26/0042 (" + po.po_number + ")")
    assert req.reference == po_phrase(po) == f"Tally PO TLY/25-26/0042 ({po.po_number})"


def test_approval_request_before_tally_upload_keeps_the_portal_number_only(client, db):
    w, po = _tally_po(client, db, tally=None)
    req = engine.latest_request(db, p2p_approvals.PO_ENTITY, po.id)
    assert req.title.startswith(f"Purchase order {po.po_number}") and req.reference == po.po_number


def test_final_approval_notification_names_the_tally_po(client, db):
    w, po = _tally_po(client, db, release=True)
    texts = [f"{n.title} {n.message}" for n in db.query(Notification).filter(Notification.entity_id == po.id).all()]
    assert any("TLY/25-26/0042" in t and po.po_number in t for t in texts), texts


def test_vendor_mail_and_attachment_name_carry_the_tally_number(client, db, monkeypatch):
    sent = {}

    async def fake_pdf(_db, _po, _user, strict=False):
        return b"%PDF-1.4 merged"

    async def fake_send(sender, to, cc, subject, body, filename, pdf, extra_files=None):
        sent.update(subject=subject, filename=filename)

    monkeypatch.setattr(po_terms, "merged_pdf", fake_pdf)
    monkeypatch.setattr(po_terms, "send_mail", fake_send)
    w, po = _tally_po(client, db, release=True)
    d = client.get(f"{API}/{po.id}/vendor-mail", headers=_h(w.a)).json()
    assert "TLY/25-26/0042" in d["subject"] and "TLY/25-26/0042" in d["body"]
    assert d["attachment"] == "TLY-25-26-0042 with terms.pdf"
    r = client.post(f"{API}/{po.id}/vendor-mail", headers=_h(w.a),
                    json={"to": ["ravi@steel.example"], "cc": [], "subject": d["subject"], "body": d["body"]})
    assert r.status_code == 200, r.text
    assert sent["filename"] == "TLY-25-26-0042 with terms.pdf" and "/" not in sent["filename"]


def test_error_messages_naming_a_po_use_the_tally_number(client, db):
    w, po = _tally_po(client, db, release=True)
    r = client.put(f"{API}/{po.id}/terms", headers=_h(w.a), json={"fields": {"freight": "x"}})
    assert r.status_code == 409 and "Tally PO TLY/25-26/0042" in r.json()["detail"] and po.po_number in r.json()["detail"]


def test_po_label_helpers_contract():
    class P:  # a PO-shaped object
        po_number, external_ref = "PO-2026-0015", " 1234 "
    assert po_label(P) == "1234 (PO-2026-0015)" and po_phrase(P) == "Tally PO 1234 (PO-2026-0015)"


def test_to_send_to_vendor_rows_carry_the_tally_number(client, db):
    w, po = _tally_po(client, db, release=True)
    rows = client.get(f"{API}/to-send-to-vendor", headers=_h(w.a)).json()
    mine = next(r for r in rows if r["id"] == po.id)
    assert mine["po_number"] == po.po_number and mine["tally_po_number"] == "TLY/25-26/0042"


def test_pr_engine_approval_payload_names_the_po_and_its_tally_number(client, db):
    w, po = _tally_po(client, db)
    pr = db.get(P2PRequest, po.p2p_request_id)
    info = p2p_approvals.approval_info(db, pr, w.admin)
    assert info["po_id"] == po.id and info["po_number"] == po.po_number and info["tally_po_number"] == "TLY/25-26/0042"
