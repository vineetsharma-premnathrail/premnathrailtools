"""PO terms pages + Send to vendor (owner, 2026-12-01): the standard text (not a setting since 2026-12-02), per-PO edits by the PO's buyer,
who may open them, the merged PDF, and the vendor mail only after the PO's approval (draft shown first)."""
import io

from docx import Document

from app.modules.accounts.models.vendor import Vendor
from app.modules.main.models.audit_log import AuditLog
from app.modules.p2p import po_terms
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.tests.test_p2p_pr_lines import _h, _line, _po, _release, _rfq, _seq, _world, _line_routers  # noqa: F401

API = "/api/v1/p2p/purchase-orders"


def _setup(client, db, *, release=True, draft=False):
    """draft=True: the PO is still a draft the buyer works (terms editable); otherwise it is in approval, or released (release=True)."""
    w = _world(client, db)
    v = Vendor(code=f"V-POT-{next(_seq)}", name="Steel House", gst_registration_type="unregistered",
               contacts=[{"name": "Ravi", "designation": None, "phones": [], "emails": ["ravi@steel.example", "sales@steel.example"]}],
               contact_name="Ravi", contact_email="ravi@steel.example")
    db.add(v)
    db.commit()
    l1 = _line(db, w, w.mat)
    rfq = _rfq(db, w, w.a, {l1.id: 10}, f"RFQ-POT-{next(_seq)}")
    rfq.payment_terms = "30 days credit"
    db.commit()
    po = _po(db, w, w.a, {l1.id: 10}, f"PO/P1/25-26/{next(_seq)}", vendor="Steel House", rfq=rfq, submit=not draft)
    po = db.get(P2PPurchaseOrder, po.id)
    po.vendor_id = v.id
    po.document_sharepoint_path = "Procurement-media/po.pdf"
    po.document_filename = "po.pdf"
    db.commit()
    if release and not draft:
        _release(db, w, po)
    return w, db.get(P2PPurchaseOrder, po.id)


def test_terms_start_from_the_template_and_the_buyer_edits_them(client, db):
    w, po = _setup(client, db, draft=True)
    r = client.get(f"{API}/{po.id}/terms", headers=_h(w.a))
    assert r.status_code == 200, r.text
    f = {x["key"]: x["value"] for x in r.json()["fields"]}
    assert f["taxes"] == "As Applicable" and f["payment_terms"] == "30 days credit" and "Original tax invoice" in f["documents"]
    assert [s["key"] for s in r.json()["sections"]] == ["test_certificates", "force_majeure", "cancellation", "acceptance", "general_terms"]

    r = client.put(f"{API}/{po.id}/terms", headers=_h(w.a), json={"fields": {"freight": "Paid by vendor", "bogus": "x"},
                                                                  "sections": {"acceptance": "Sign and return in 3 days."}})
    assert r.status_code == 200, r.text
    f = {x["key"]: x["value"] for x in r.json()["fields"]}
    assert f["freight"] == "Paid by vendor" and f["taxes"] == "As Applicable" and r.json()["saved"] is True
    assert "bogus" not in (db.get(P2PPurchaseOrder, po.id).terms_pages or {}).get("fields", {})
    # The Word pages carry the PO's own values.
    db.expire_all()
    doc = Document(io.BytesIO(po_terms.build_docx(db.get(P2PPurchaseOrder, po.id), po_terms.terms_for(db, db.get(P2PPurchaseOrder, po.id)))))
    text = "\n".join(p.text for p in doc.paragraphs) + "\n".join(c.text for t in doc.tables for row in t.rows for c in row.cells)
    assert "Paid by vendor" in text and "Sign and return in 3 days." in text and po.po_number in text


def test_only_the_po_buyer_head_or_accounts_open_the_terms(client, db):
    w, po = _setup(client, db)
    r = client.get(f"{API}/{po.id}/terms", headers=_h(w.b))  # another buyer
    assert r.status_code == 403 and "Purchase head" in r.json()["detail"]
    assert client.get(f"{API}/{po.id}/terms", headers=_h(w.head)).status_code == 200
    assert client.get(f"{API}/{po.id}/terms", headers=_h(w.req)).status_code == 403


def test_vendor_mail_draft_then_send_after_approval(client, db, monkeypatch):
    sent = {}

    async def fake_pdf(_db, _po, _user, strict=False):
        return b"%PDF-1.4 merged"

    async def fake_send(sender, to, cc, subject, body, filename, pdf, extra_files=None):
        sent.update(to=to, cc=cc, subject=subject, body=body, filename=filename, pdf=pdf, sender=sender.email)

    monkeypatch.setattr(po_terms, "merged_pdf", fake_pdf)
    monkeypatch.setattr(po_terms, "send_mail", fake_send)
    w, po = _setup(client, db)
    d = client.get(f"{API}/{po.id}/vendor-mail", headers=_h(w.a)).json()
    assert d["to"] == ["ravi@steel.example", "sales@steel.example"] and d["cc"] == [w.a.email] and po.po_number in d["subject"]
    assert "Dear Ravi" in d["body"] and d["approved"] is True

    body = {"to": ["ravi@steel.example"], "cc": [], "subject": "Our PO", "body": "Changed text by the buyer"}
    r = client.post(f"{API}/{po.id}/vendor-mail", headers=_h(w.a), json=body)
    assert r.status_code == 200, r.text
    assert sent["to"] == ["ravi@steel.example"] and sent["body"] == "Changed text by the buyer" and sent["pdf"].startswith(b"%PDF")
    assert sent["sender"] == w.a.email and "/" not in sent["filename"]
    db.expire_all()
    assert db.get(P2PPurchaseOrder, po.id).sent_to_vendor_at is not None
    assert db.query(AuditLog).filter(AuditLog.action == "po_sent_to_vendor").count() >= 1

    r = client.post(f"{API}/{po.id}/vendor-mail", headers=_h(w.a), json={**body, "to": ["not-an-email"]})
    assert r.status_code == 422 and "not-an-email" in r.json()["detail"]


def test_vendor_mail_is_refused_before_approval(client, db, monkeypatch):
    async def fake_send(*_a, **_k):
        raise AssertionError("must not send")

    monkeypatch.setattr(po_terms, "send_mail", fake_send)
    w, po = _setup(client, db, release=False)
    r = client.post(f"{API}/{po.id}/vendor-mail", headers=_h(w.a), json={"to": ["ravi@steel.example"], "subject": "x", "body": "y"})
    assert r.status_code == 409 and "after its final approval" in r.json()["detail"]
