"""PO buyer-terms step, return reasons, company stamp + Director signature on every page (owner, 2026-12-02).

Accounts upload the Tally PO; it WAITS for its buyer (waiting_on = buyer_terms) who adds the two terms pages and saves - that sends it for
approval and locks the terms. An approver returns a PO with a reason: PO mistake (Accounts upload a corrected Tally PO, then the buyer, then
approval again) or PR mistake (same Tally PO, the buyer resubmits). After the final approval the company stamp and the approving Director's
signature are drawn as one block on every page of the Tally PO and of the terms pages.
"""
import io
from datetime import datetime, timezone

from PIL import Image
from pypdf import PdfReader
from reportlab.pdfgen import canvas

from app.modules.p2p.po_ref import po_phrase
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.notification import Notification
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest, ApprovalRequestStep
from app.modules.organization.models.company import Company
from app.modules.organization.models.company_stamp import CompanyStamp
from app.modules.organization.models.partner_signature import PartnerSignature
from app.modules.organization.services import approval_engine as engine
from app.modules.p2p import po_signature, po_terms
from app.modules.p2p.approvals import PO_ENTITY
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.models.vendor_quotation import VendorQuotation
from app.tests.p2p_desk_helpers import DESK, RFQS, TERMS, approve_po, desk_upload, desk_user, h, mail_stub, plain_user, send, submit_terms, world
from app.tests.p2p_po_helpers import PDF, sharepoint_stub
from app.tests.p2p_workflow_helpers import set_po_workflow
from app.tests.test_p2p_requests import _sqlite_number_series  # noqa: F401 - autouse fixture
from app.utils.pdf_signature import clean_signature, compose_signoff

DECIDE = "/api/v1/approvals/requests"


def _waiting(client, db, tag, tally="TALLY-BT-1", **kw):
    """A PO Accounts uploaded and that waits for its buyer's terms."""
    w = world(client, db, tag)
    with mail_stub():
        sent = send(client, w)
    assert sent.status_code == 200, sent.text
    w["handoff_id"] = sent.json()["handoffs"][0]["id"]
    r = desk_upload(client, db, w["handoff_id"], w["d1"], w, tally=tally, terms=False, **kw)
    assert r.status_code == 200, r.text
    w["po"] = r.json()
    w["po_id"] = r.json()["id"]
    return w


def _in_approval(client, db, tag, **kw):
    w = _waiting(client, db, tag, **kw)
    r = submit_terms(client, w, w["po_id"])
    assert r.status_code == 200, r.text
    return w


def _po(db, w) -> P2PPurchaseOrder:
    db.expire_all()
    return db.get(P2PPurchaseOrder, w["po_id"])


def _req(db, w) -> ApprovalRequest:
    db.expire_all()
    return engine.latest_request(db, PO_ENTITY, w["po_id"])


def _return(client, db, w, reason=None, who=None, comment="Please fix this"):
    body = {"decision": "return", "comment": comment}
    if reason is not None:
        body["reason_code"] = reason
    return client.post(f"{DECIDE}/{_req(db, w).id}/decide", json=body, headers=h(who or w["approver"]))


def _terms(client, w, who=None, po_id=None):
    return client.get(f"{TERMS}/{po_id or w['po_id']}/terms", headers=h(who or w["buyer"]))


def _bells(db, user, kind):
    return db.query(Notification).filter_by(user_id=user.id, notification_type=kind).all()


# ── the waiting step and the buyer's Save ────────────────────────────────────

def test_terms_prefill_payment_from_the_awarded_quote_and_delivery_from_the_buyers_days(client, db):
    w = _waiting(client, db, "pf")
    po = _po(db, w)
    vq = db.get(VendorQuotation, po.vendor_quotation_id)
    vq.payment_terms = "50% advance, balance in 30 days"  # the awarded quote's own terms beat the RFQ's "Net 45 days"
    db.commit()
    d = _terms(client, w).json()
    f = {x["key"]: x["value"] for x in d["fields"]}
    assert f["payment_terms"] == "50% advance, balance in 30 days"
    by = po.expected_delivery.strftime("%d/%m/%Y")
    assert f["delivery"] == f"Within 7 days of the PO date (by {by})"
    vq.payment_terms = None
    db.commit()
    assert {x["key"]: x["value"] for x in _terms(client, w).json()["fields"]}["payment_terms"] == "Net 45 days"  # the RFQ's, then blank


def test_terms_submit_by_buyer_starts_approval_and_freezes_terms(client, db):
    w = _waiting(client, db, "sb")
    d = _terms(client, w).json()
    assert d["waiting_on"] == "buyer_terms" and d["can_edit"] is True and d["can_submit"] is True and d["locked_reason"] is None
    assert d["stage"] == "buyer_terms" and d["stage_label"] == "Waiting for purchaser's terms"
    # No approval exists yet.
    assert engine.latest_request(db, PO_ENTITY, w["po_id"]) is None
    r = submit_terms(client, w, w["po_id"], fields={"freight": "Paid by vendor"}, sections={"acceptance": "Sign and return in 3 days."})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["stage"] == "in_approval" and body["can_edit"] is False and body["can_submit"] is False and body["waiting_on"] is None
    assert body["terms_submitted_by_name"] == w["buyer"].name and body["terms_submitted_at"]
    po = _po(db, w)
    assert po.status == "issued" and po.waiting_on is None and po.terms_submitted_by_id == w["buyer"].id
    # EVERY field and section is frozen into the PO, not only the ones the buyer touched.
    assert set(po.terms_pages["fields"]) == {k for k, *_ in po_terms.PAGE2_FIELDS}
    assert set(po.terms_pages["sections"]) == {k for k, *_ in po_terms.PAGE3_SECTIONS}
    assert po.terms_pages["fields"]["freight"] == "Paid by vendor" and po.terms_pages["sections"]["acceptance"] == "Sign and return in 3 days."
    assert len(po.terms_pages["tally_sha256"]) == 64
    req = _req(db, w)
    assert req.status == "pending" and req.requester_id == w["buyer"].id
    assert db.query(AuditLog).filter(AuditLog.action == "po_terms_submitted").count() == 1
    # A second Save is refused with the reason.
    again = submit_terms(client, w, w["po_id"])
    assert again.status_code == 409 and "locked" in again.json()["detail"] and "in approval" in again.json()["detail"]


def test_accounts_cannot_edit_or_submit_terms(client, db):
    w = _waiting(client, db, "ac")
    d = _terms(client, w, who=w["d1"])  # may open (read)
    assert d.status_code == 200, d.text
    assert d.json()["can_edit"] is False and d.json()["can_submit"] is False and "buyer" in d.json()["locked_reason"]
    r = client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "x"}}, headers=h(w["d1"]))
    assert r.status_code == 403 and "Only" in r.json()["detail"] and "Purchase head" in r.json()["detail"]
    r = submit_terms(client, w, w["po_id"], who=w["d1"])
    assert r.status_code == 403 and "Accounts upload the Tally PO" in r.json()["detail"]
    assert _po(db, w).waiting_on == "buyer_terms" and engine.latest_request(db, PO_ENTITY, w["po_id"]) is None
    # The Purchase head and an admin may step in for an absent buyer; an unrelated person may not even open it.
    assert submit_terms(client, w, w["po_id"], who=w["head"]).status_code == 200


def test_the_purchase_head_does_the_step_when_the_buyer_is_away_and_outsiders_are_refused(client, db):
    w = _waiting(client, db, "hd")
    outsider = plain_user(db, "hd.out@premnathrail.com", ["p2p:purchase_requisitions:view"])
    assert _terms(client, w, who=outsider).status_code == 403
    head = plain_user(db, "hd.head@premnathrail.com", ["p2p:purchase_orders:view", "p2p:rfq:edit", "p2p:purchase_requisitions.all_lines:edit"])
    head.data_access_scopes = {"p2p": "organization"}
    db.commit()
    d = _terms(client, w, who=head)
    assert d.status_code == 200 and d.json()["can_submit"] is True
    other_buyer = plain_user(db, "hd.other@premnathrail.com", ["p2p:purchase_orders:view"])
    assert _terms(client, w, who=other_buyer).status_code == 403


def test_accounts_with_a_narrow_data_scope_still_opens_the_terms_of_its_po(client, db):
    """The terms endpoint skips the requisition data scope for the Accounts people on a PO Accounts uploaded - the requisition tracker
    already offers them that PO, so a button that ends in a refusal is gone."""
    w = _waiting(client, db, "ns")
    narrow = desk_user(db, "ns.narrow@premnathrail.com", scope={"p2p": "own"})
    assert _terms(client, w, who=narrow).status_code == 200


def test_terms_locked_in_approval_and_after_and_not_editable_by_accounts_in_any_state(client, db):
    w = _in_approval(client, db, "lk")
    for who in (w["buyer"], w["head"]):
        r = client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "Changed"}}, headers=h(who))
        assert r.status_code == 409, r.text
        assert r.json()["detail"].startswith(f"Terms of {po_phrase(_po(db, w))} are locked - it is in approval.")
        assert "What the approvers approve is what goes to the vendor" in r.json()["detail"]
    approve_po(client, w, w["po_id"])
    r = client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "Changed"}}, headers=h(w["buyer"]))
    assert r.status_code == 409 and "locked" in r.json()["detail"]
    assert _terms(client, w).json()["can_edit"] is False
    assert _po(db, w).terms_pages["fields"]["freight"] != "Changed"


def test_submit_po_draft_refuses_a_po_accounts_uploaded(client, db):
    w = _waiting(client, db, "sd")
    r = client.post(f"{RFQS}/{w['rfq_id']}/po-draft/{w['po_id']}/submit", headers=h(w["d1"]))
    assert r.status_code == 409 and "Add terms pages" in r.json()["detail"] and "its purchaser sends it for approval" in r.json()["detail"]
    assert engine.latest_request(db, PO_ENTITY, w["po_id"]) is None


def test_send_to_vendor_is_refused_in_the_new_stages(client, db):
    w = _waiting(client, db, "sv")
    body = {"to": ["v@vendor.test"], "subject": "PO", "body": "Please find the PO"}
    for state in ("buyer_terms", "reupload"):
        po = _po(db, w)
        po.waiting_on = "buyer_terms" if state == "buyer_terms" else "accounts_reupload"
        db.commit()
        r = client.post(f"{TERMS}/{w['po_id']}/vendor-mail", json=body, headers=h(w["buyer"]))
        assert r.status_code == 409 and "after its final approval" in r.json()["detail"], (state, r.text)
        assert po_terms.is_approved(_terms(client, w).json()["stage"]) is False
    assert po_terms.is_approved("approved") and po_terms.is_approved("with_vendor")
    assert not any(po_terms.is_approved(s) for s in ("draft", "returned", "buyer_terms", "reupload", "in_approval", "rejected", "cancelled", "awaiting_po"))


def test_the_uploader_cannot_approve_the_po_they_uploaded(client, db):
    w = world(client, db, "up")
    # Accounts user d1 is also named as a PO approver: four-eyes keeps them out of the approval of a PO they uploaded.
    set_po_workflow(db, [w["approver"].id, w["d1"].id], w["head"])
    with mail_stub():
        sent = send(client, w)
    hid = sent.json()["handoffs"][0]["id"]
    r = desk_upload(client, db, hid, w["d1"], w, terms=False)
    assert r.status_code == 200, r.text
    w["po_id"] = r.json()["id"]
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    req = _req(db, w)
    assert w["d1"].id not in {s.approver_id for s in req.steps} and w["approver"].id in {s.approver_id for s in req.steps}


def test_buyer_of_an_accounts_po_is_never_its_uploader(client, db):
    w = _waiting(client, db, "by")
    po = _po(db, w)
    assert po.created_by_id == w["d1"].id and po_terms.po_buyer_id(db, po) == w["buyer"].id
    rfq = db.get(RFQ, w["rfq_id"])
    rfq.buyer_id = None  # no RFQ buyer: whoever sent the vendor to Accounts
    db.commit()
    assert po_terms.po_buyer_id(db, po) == db.query(RFQVendorHandoff).filter_by(rfq_id=rfq.id).first().sent_by_id
    h_row = db.query(RFQVendorHandoff).filter_by(rfq_id=rfq.id).first()
    h_row.sent_by_id = None
    rfq.created_by_id = None
    db.commit()
    assert po_terms.po_buyer_id(db, po) is None  # never the Accounts uploader


def test_the_buyer_is_asked_to_add_terms_and_the_purchase_head_only_when_there_is_no_buyer(client, db):
    w = _waiting(client, db, "nt")
    got = _bells(db, w["buyer"], "p2p_po_desk_uploaded")
    assert len(got) == 1 and got[0].title.endswith("add the terms pages and send it for approval") and got[0].entity_id == w["po_id"]
    assert _bells(db, w["d1"], "p2p_po_desk_uploaded") == []  # not the uploader
    assert db.query(Notification).filter_by(notification_type="p2p_po_terms_waiting_head").count() == 0

    w2 = world(client, db, "nh")
    head = plain_user(db, "nh.head@premnathrail.com", ["p2p:purchase_requisitions.all_lines:edit", "p2p:purchase_orders:view"])
    rfq = db.get(RFQ, w2["rfq_id"])
    with mail_stub():
        sent = send(client, w2)
    rfq.buyer_id = None
    rfq.created_by_id = None
    for hf in db.query(RFQVendorHandoff).filter_by(rfq_id=rfq.id):
        hf.sent_by_id = None
    db.commit()
    r = desk_upload(client, db, sent.json()["handoffs"][0]["id"], w2["d1"], w2, terms=False)
    assert r.status_code == 200, r.text
    assert len(_bells(db, head, "p2p_po_terms_waiting_head")) == 1
    assert _bells(db, w2["buyer"], "p2p_po_desk_uploaded") == []


# ── return reasons ───────────────────────────────────────────────────────────

def test_return_needs_a_reason_for_the_po_type_and_the_request_lists_the_choices(client, db):
    w = _in_approval(client, db, "rr")
    r = _return(client, db, w)
    assert r.status_code == 422 and "po_mistake" in r.json()["detail"] and "pr_mistake" in r.json()["detail"] and "reason_code" in r.json()["detail"]
    r = _return(client, db, w, reason="because")
    assert r.status_code == 422 and "po_mistake" in r.json()["detail"]
    assert _po(db, w).status == "issued"  # nothing changed
    status = client.get(f"/api/v1/approvals/entity/{PO_ENTITY}/{w['po_id']}", headers=h(w["approver"])).json()["current"]
    assert [c["key"] for c in status["return_reasons"]] == ["po_mistake", "pr_mistake"]
    assert status["return_reasons"][0]["label"].startswith("PO mistake") and status["return_reason"] is None
    # Approve / reject need no reason.
    ok = client.post(f"{DECIDE}/{_req(db, w).id}/decide", json={"decision": "approve", "comment": "ok"}, headers=h(w["approver"]))
    assert ok.status_code == 200, ok.text


def test_po_mistake_return_goes_to_accounts_then_buyer_then_approval_again(client, db):
    w = _in_approval(client, db, "pm")
    po = _po(db, w)
    number, first_file = po.po_number, po.document_sharepoint_path
    r = _return(client, db, w, reason="po_mistake")
    assert r.status_code == 200, r.text
    assert r.json()["return_reason"] == "po_mistake" and r.json()["return_reason_label"].startswith("PO mistake")
    po = _po(db, w)
    assert po.status == "draft" and po.waiting_on == "accounts_reupload" and po.terms_submitted_at is None
    d = _terms(client, w).json()
    assert d["stage"] == "reupload" and d["can_edit"] is False and "Accounts upload a corrected Tally PO" in d["locked_reason"]
    assert client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "x"}}, headers=h(w["buyer"])).status_code == 409
    assert submit_terms(client, w, w["po_id"]).status_code == 409
    # Accounts get the assignment, the buyer and the requester an info bell with the reason.
    for u in (w["d1"], w["d2"]):
        assert len(_bells(db, u, "p2p_po_desk_reupload")) == 1
    assert "PO mistake" in _bells(db, w["buyer"], "p2p_po_returned")[0].message
    assert _bells(db, w["requester"], "p2p_po_returned")
    assert db.get(RFQ, w["rfq_id"]).stage == "po_uploaded"
    q = client.get(f"{DESK}/queue", headers=h(w["d2"])).json()
    assert q["rows"][0]["state"] == "reupload" and q["counts"]["reupload"] == 1
    # Accounts upload the corrected Tally PO: same PO number, new Tally number + file, waiting for the buyer again.
    with sharepoint_stub():
        up = client.post(f"{RFQS}/{w['rfq_id']}/po-draft/{w['po_id']}/document", data={"tally_po_no": "TALLY-BT-FIXED"},
                         files={"file": ("fixed.pdf", PDF, "application/pdf")}, headers=h(w["d1"]))
    assert up.status_code == 200, up.text
    po = _po(db, w)
    assert po.po_number == number and po.external_ref == "TALLY-BT-FIXED" and po.document_sharepoint_path != first_file
    assert po.waiting_on == "buyer_terms" and po.status == "draft"
    assert len(_bells(db, w["buyer"], "p2p_po_desk_uploaded")) == 2  # asked again
    assert db.query(AuditLog).filter(AuditLog.action == "po_reuploaded").count() == 1
    # The buyer sends it again: a fresh approval (revision 2), the first stays as history.
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    reqs = db.query(ApprovalRequest).filter_by(entity_type=PO_ENTITY, entity_id=w["po_id"]).order_by(ApprovalRequest.id).all()
    assert [r_.status for r_ in reqs] == ["returned", "pending"] and reqs[1].revision == 2


def test_pr_mistake_return_goes_back_to_the_buyer_with_the_same_tally_po(client, db):
    w = _in_approval(client, db, "pr")
    first_file, ref = _po(db, w).document_sharepoint_path, _po(db, w).external_ref
    r = _return(client, db, w, reason="pr_mistake", comment="Project Head is missing")
    assert r.status_code == 200, r.text
    po = _po(db, w)
    assert po.status == "draft" and po.waiting_on == "buyer_terms" and po.document_sharepoint_path == first_file and po.external_ref == ref
    d = _terms(client, w).json()
    assert d["can_edit"] is True and d["can_submit"] is True and d["stage"] == "buyer_terms"
    assert db.query(Notification).filter_by(notification_type="p2p_po_desk_reupload").count() == 0  # Accounts are not asked to re-upload
    msg = _bells(db, w["buyer"], "p2p_po_returned")[0].message
    assert "PR mistake" in msg and "Project Head is missing" in msg and "Add terms pages" in msg
    assert _bells(db, w["requester"], "p2p_po_returned")
    # The buyer may adjust the terms and sends the same PO again.
    assert client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "Paid by vendor"}}, headers=h(w["buyer"])).status_code == 200
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    assert _po(db, w).status == "issued"


def test_withdraw_unlocks_terms_for_the_buyer(client, db):
    w = _in_approval(client, db, "wd")
    r = client.post(f"/api/v1/approvals/requests/{_req(db, w).id}/cancel", json={"reason": "wrong delivery"}, headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    po = _po(db, w)
    assert po.status == "draft" and po.waiting_on == "buyer_terms"
    assert _terms(client, w).json()["can_edit"] is True


def test_a_return_of_a_po_the_buyer_uploaded_himself_records_the_reason_only(client, db):
    from app.tests.test_p2p_pr_lines import _h, _po as make_po, _release, _rfq, _world, _line, _line_routers  # noqa: F401

    pw = _world(client, db)
    l1 = _line(db, pw, pw.mat)
    rfq = _rfq(db, pw, pw.a, {l1.id: 10}, "RFQ-BT-LEGACY")
    po = make_po(db, pw, pw.a, {l1.id: 10}, "PO/BT/LEGACY", vendor="Steel House", rfq=rfq)
    req = engine.latest_request(db, PO_ENTITY, po.id)
    r = client.post(f"{DECIDE}/{req.id}/decide", json={"decision": "return", "comment": "Check the rate", "reason_code": "pr_mistake"}, headers=_h(pw.po_appr))
    assert r.status_code == 200, r.text
    db.expire_all()
    po = db.get(P2PPurchaseOrder, po.id)
    assert po.status == "draft" and po.waiting_on is None  # no waiting state for an older PO: the buyer sends it again as before
    assert po.terms_submitted_at is None  # what was frozen at submission is no longer in force
    assert db.get(ApprovalRequest, req.id).return_reason == "pr_mistake"


def test_other_approval_types_still_return_without_a_reason(client, db):
    assert engine.get_type("p2p.purchase_requisition").return_reasons == {}
    assert list(engine.get_type("p2p.purchase_order").return_reasons) == ["po_mistake", "pr_mistake"]
    assert engine.return_reason_choices(engine.get_type("p2p.purchase_requisition")) == []


# ── company stamp + Director signature ──────────────────────────────────────

def _png(color=(0, 0, 160), size=(120, 120)) -> bytes:
    img = Image.new("RGB", (400, 300), "white")
    for x in range(60, 340):
        for y in range(40, 260):
            img.putpixel((x, y), color)
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def _pdf(pages=3, text="Page") -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for i in range(pages):
        c.drawString(72, 720, f"{text} {i + 1}")
        c.showPage()
    c.save()
    return buf.getvalue()


def _images(page) -> int:
    xo = (page.get("/Resources") or {}).get("/XObject") or {}
    return sum(1 for k in xo if xo[k].get_object().get("/Subtype") == "/Image")


def _director(db, email="dir@premnathrail.com", name="Madhav Arora"):
    u = User(email=email, name=name, role="user", is_active=True, is_partner=True, assigned_apps=["p2p"])
    db.add(u)
    db.commit()
    png, w_, h_ = clean_signature(_png((20, 20, 60)))
    db.add(PartnerSignature(user_id=u.id, image_png=png, width_px=w_, height_px=h_, uploaded_at=datetime.now(timezone.utc)))
    db.commit()
    return u


def _approved_by(db, po_id, director, status="approved"):
    now = datetime.now(timezone.utc)
    req = ApprovalRequest(workflow_key="p2p.purchase_order", module_key="p2p", entity_type=PO_ENTITY, entity_id=po_id, title="PO",
                          status=status, submitted_at=now)
    db.add(req)
    db.flush()
    db.add(ApprovalRequestStep(request_id=req.id, sequence=1, stage_name="Director", approver_id=director.id, status="approved",
                               decided_by_id=director.id, decided_at=now))
    db.commit()


def _stamp(db):
    company = db.query(Company).first() or Company(name="Premnath Rail", code="PRT")
    db.add(company)
    db.flush()
    png, w_, h_ = clean_signature(_png(), what="company stamp")
    db.add(CompanyStamp(company_id=company.id, image_png=png, width_px=w_, height_px=h_, uploaded_at=datetime.now(timezone.utc)))
    db.commit()


def test_compose_signoff_makes_one_picture_from_stamp_and_signature_and_survives_a_missing_one():
    stamp, _w, _h = clean_signature(_png(), what="company stamp")
    sig, _w2, _h2 = clean_signature(_png((20, 20, 60)))
    both, bw, bh = compose_signoff(stamp, sig)
    assert Image.open(io.BytesIO(both)).size == (bw, bh) and bw >= Image.open(io.BytesIO(stamp)).size[0]
    assert compose_signoff(stamp, None)[0] == stamp and compose_signoff(None, sig)[0] == sig and compose_signoff(None, None) is None


def test_stamp_block_on_every_tally_and_terms_page_only_after_approval(db):
    director = _director(db)
    _stamp(db)
    po = P2PPurchaseOrder(po_number="PO/ST/1", status="issued", po_date=datetime.now(timezone.utc).date())
    db.add(po)
    db.commit()
    tally, terms = _pdf(3, "Tally PO page"), _pdf(2, "Terms page")

    # Before the final approval: nothing is drawn, on either file.
    assert po_signature.sign(db, po, tally) == tally and po_signature.sign_terms(db, po, terms) == terms
    _approved_by(db, po.id, director, status="pending")
    assert po_signature.sign(db, po, tally) == tally

    _approved_by(db, po.id, director)
    t = PdfReader(io.BytesIO(po_signature.sign(db, po, tally)))
    assert [_images(p) for p in t.pages] == [1, 1, 1]  # one composed picture per page (stamp + signature together)
    assert all("Approved by Madhav Arora" in p.extract_text() for p in t.pages)
    pt = PdfReader(io.BytesIO(po_signature.sign_terms(db, po, terms)))
    assert [_images(p) for p in pt.pages] == [1, 1] and all("Approved by Madhav Arora" in p.extract_text() for p in pt.pages)
    assert po_signature.signature_status(db, po) == {"signed_by": "Madhav Arora", "note": None}
    # The block on the terms pages sits inside the band the Word file keeps free (above the footer, right side).
    spot = po_signature.terms_signoff_spot()
    assert spot["x_mm"] > 100 and spot["y_mm"] > 0 and spot["max_height_mm"] <= po_signature.SIGNOFF_BAND_MM
    # The caption is the Director's name and the approval date.
    assert datetime.now(timezone.utc).strftime("%d/%m/%Y") in t.pages[0].extract_text()


def test_a_missing_stamp_or_signature_prints_the_one_that_exists_and_says_so(db):
    director = _director(db, "dir2@premnathrail.com", "Tusshar Arora")
    po = P2PPurchaseOrder(po_number="PO/ST/2", status="issued", po_date=datetime.now(timezone.utc).date())
    db.add(po)
    db.commit()
    _approved_by(db, po.id, director)
    tally = _pdf(2)
    out = PdfReader(io.BytesIO(po_signature.sign(db, po, tally)))
    assert [_images(p) for p in out.pages] == [1, 1]  # signature only, no company stamp saved
    note = po_signature.signature_status(db, po)["note"]
    assert "No company stamp" in note and "Organization > Info" in note and "Partner" not in note
    db.query(PartnerSignature).delete()
    db.commit()
    assert po_signature.sign(db, po, tally) == tally  # neither: nothing is drawn
    assert "no signature saved" in po_signature.signature_status(db, po)["note"]


def _docx_text(po, terms, tally_pages=1, terms_pages=2):
    from docx import Document
    doc = Document(io.BytesIO(po_terms.build_docx(po, terms, tally_pages, terms_pages)))
    return doc, [p.text for p in doc.paragraphs]


def _po_for_docx(external_ref="TALLY/25-26/77"):
    return P2PPurchaseOrder(po_number="PO/ST/3", external_ref=external_ref, po_date=datetime(2026, 12, 2).date())


def _all_terms():
    return {"fields": {k: d for k, _l, d, _lg in po_terms.PAGE2_FIELDS} | {"payment_terms": "30 days", "delivery": "Within 7 days"},
            "sections": {k: d for k, _h, d in po_terms.PAGE3_SECTIONS}}


def test_terms_docx_is_the_companys_real_po_format_no_letterhead_a_box_a_free_band_and_page_x_of_y():
    from docx.shared import Mm

    doc, lines = _docx_text(_po_for_docx(), _all_terms(), tally_pages=1)
    sec = doc.sections[0]
    # No letterhead: nothing in the header / footer, no pictures; plain A4 with a thin black box (page border) on every page.
    assert not any(p.text for p in sec.header.paragraphs) and not doc.inline_shapes and not sec.footer.paragraphs[0].text
    xml = sec._sectPr.xml
    assert "w:pgBorders" in xml and 'w:val="single"' in xml and 'w:color="000000"' in xml
    # The bottom of the box keeps the sign-off band free (bottom margin = box inset + band + a little), so the pages never reflow.
    assert sec.bottom_margin >= Mm(po_signature.BOX_INSET_MM + po_signature.SIGNOFF_BAND_MM)
    # First line of each terms page: bold PO No (the Tally number), Date, right-aligned "Page X of Y" (Tally 1 page + 2 terms pages = 3).
    heads = [t for t in lines if t.startswith("PO No:")]
    assert heads == ["PO No: TALLY/25-26/77      Date: 02/12/2026\tPage 2 of 3", "PO No: TALLY/25-26/77      Date: 02/12/2026\tPage 3 of 3"]
    assert doc.paragraphs[0].runs[0].bold
    # Tally number missing -> the portal's PO number.
    assert _docx_text(_po_for_docx(external_ref=""), _all_terms())[1][0].startswith("PO No: PO/ST/3")
    # A longer Tally PO and a third terms page: Y counts them.
    assert "\tPage 4 of 6" in _docx_text(_po_for_docx(), _all_terms(), tally_pages=3, terms_pages=3)[1][0]


def test_terms_docx_prints_the_fields_as_label_value_lines_in_the_printed_order():
    doc, lines = _docx_text(_po_for_docx(), _all_terms())
    assert not doc.tables  # "Label: value" lines, not a grid
    expected = ["Commercial Terms and Conditions: -", "Taxes: As Applicable", "P&F Charges: Nil", "Freight: To Pay Basis", "Transit Insurance:",
                "Payment terms: 30 days", "Delivery period/terms: Within 7 days", "Mode of Desp: By Road"]
    at = lines.index(expected[0])
    assert lines[at:at + len(expected)] == expected
    order = ["Taxes:", "Guarantee/Warranty:", "Jurisdiction:", "", "Weighment Terms:", "LD Charges:", "Risk Purchase:",
             "Documents: following documents to be provided at the time of delivery.",
             "01.\tOriginal tax invoice.", "02.\tOriginal for Buyer copy.", "03.\tGuarantee/Warrantee Certificates (If Any)", "04.\tL/R Copy. (If Any)", "",
             "Test Certificate/Material Test Certificate/Inspection reports must be submitted along with consignment.", "01.\tPlease send 2 (two) copies",
             "04.\tPlease provide a signed copy of Performa invoice with mentioning HSN code.", "", "Force majeure: -", "Cancellation/termination:",
             "01.\tThe buyer reserves", "03.\tThe buyer has full liberty", "", "Acceptance of order:", "General Terms-", "01.\tTime is the essence"]
    pos = -1
    for want in order:
        nxt = next((i for i in range(pos + 1, len(lines)) if (lines[i] == want if want == "" else lines[i].startswith(want))), None)
        assert nxt is not None, f"'{want}' is missing or out of order after line {pos}"
        pos = nxt
    # Labels are bold + underlined, values are plain; numbered clauses hang (two-digit numbers, hanging indent).
    taxes = next(p for p in doc.paragraphs if p.text.startswith("Taxes:"))
    assert taxes.runs[0].bold and taxes.runs[0].underline and not taxes.runs[1].bold
    clause = next(p for p in doc.paragraphs if p.text.startswith("02.\tOriginal for Buyer"))
    assert clause.paragraph_format.first_line_indent < 0 and clause.paragraph_format.left_indent > 0
    # General terms: every stored clause is one numbered item (01. ... 18. by default), on its own page.
    general = [t for t in lines[lines.index("General Terms-"):] if t[:2].isdigit()]
    assert len(general) == len(po_terms._lines(po_terms._DEFAULTS["general_terms"])) and general[-1].startswith(f"{len(general):02d}.")
    # The "Force majeure" text stays a paragraph next to its label.
    fm = next(p for p in doc.paragraphs if p.text.startswith("Force majeure: -"))
    assert "force majeure conditions" in fm.text and fm.runs[0].bold and fm.runs[0].underline


def test_terms_keys_in_printed_order_and_old_saved_terms_still_work(db):
    assert [k for k, *_ in po_terms.PAGE2_FIELDS] == [
        "taxes", "pf_charges", "freight", "transit_insurance", "payment_terms", "delivery", "mode_of_despatch", "warranty", "quality", "inspection",
        "rejection", "jurisdiction", "weighment_terms", "ld_charges", "risk_purchase", "documents"]
    assert [k for k, *_ in po_terms.PAGE3_SECTIONS] == ["test_certificates", "force_majeure", "cancellation", "acceptance", "general_terms"]
    assert po_terms.SECTION_PAGE["general_terms"] == 3
    assert {po_terms.SECTION_PAGE[k] for k in ("test_certificates", "force_majeure", "cancellation", "acceptance")} == {2}
    # The test-certificate lines are their own section now, no longer inside Documents.
    assert "Performa invoice" in po_terms._DEFAULTS["test_certificates"] and "Performa" not in po_terms._DEFAULTS["documents"]
    # A PO saved before the new key existed prints it from its default; what was saved is kept.
    po = _po_for_docx()
    po.terms_pages = {"fields": {"freight": "Paid by vendor"}, "sections": {"acceptance": "Old text"}}
    t = po_terms.terms_for(db, po)
    assert t["fields"]["freight"] == "Paid by vendor" and t["sections"]["acceptance"] == "Old text"
    assert "Performa invoice" in t["sections"]["test_certificates"]


def test_the_terms_endpoint_lists_fields_and_sections_in_printed_order_with_their_page(client, db):
    w = _waiting(client, db, "ord")
    d = _terms(client, w).json()
    assert [f["key"] for f in d["fields"]] == [k for k, *_ in po_terms.PAGE2_FIELDS] and {f["page"] for f in d["fields"]} == {2}
    assert [(s["key"], s["page"]) for s in d["sections"]] == [
        ("test_certificates", 2), ("force_majeure", 2), ("cancellation", 2), ("acceptance", 2), ("general_terms", 3)]
    assert next(s for s in d["sections"] if s["key"] == "general_terms")["numbered"] is True


def test_final_pdf_is_the_one_builder_for_download_and_mail(client, db, monkeypatch):
    """The Tally PO + terms pages carry the block only after approval; the same bytes serve the document download and the vendor mail."""
    w = _in_approval(client, db, "fp")
    director = _director(db, "dir3@premnathrail.com")
    _stamp(db)
    tally, terms = _pdf(2, "Tally"), _pdf(2, "Terms")

    async def fake_terms(_db, _po, _user, tally_pages=None):
        return terms

    monkeypatch.setattr(po_terms, "terms_pdf", fake_terms)
    import asyncio
    po = _po(db, w)
    # In approval: plain Tally + terms, no images.
    before = asyncio.run(po_terms.final_pdf(db, po, w["buyer"], True, tally_bytes=tally))
    assert [_images(p) for p in PdfReader(io.BytesIO(before)).pages] == [0, 0, 0, 0]
    # Approved by a Director: the block is on all 4 pages (2 Tally + 2 terms).
    req = _req(db, w)
    req.status = "approved"
    db.add(ApprovalRequestStep(request_id=req.id, sequence=9, stage_name="Director", approver_id=director.id, status="approved",
                               decided_by_id=director.id, decided_at=datetime.now(timezone.utc)))
    db.commit()
    po = _po(db, w)
    po.terms_pages = {**po.terms_pages, "tally_sha256": po_terms.sha256_hex(tally)}  # the file the approvers saw
    db.commit()
    after = asyncio.run(po_terms.final_pdf(db, _po(db, w), w["buyer"], True, tally_bytes=tally))
    assert [_images(p) for p in PdfReader(io.BytesIO(after)).pages] == [1, 1, 1, 1]
    bare = asyncio.run(po_terms.final_pdf(db, _po(db, w), w["buyer"], False, tally_bytes=tally))
    assert len(PdfReader(io.BytesIO(bare)).pages) == 2 and all(_images(p) == 1 for p in PdfReader(io.BytesIO(bare)).pages)


# ── company stamp endpoints ──────────────────────────────────────────────────

COMPANY = "/api/v1/organization/company"


def test_company_stamp_upload_view_replace_delete_audit_and_permissions(client, db):
    from app.tests.test_cov_org_company import audit_rows, auth, make_user, setup_company

    admin = make_user(db, "stp_admin@premnathrail.com", role="admin")
    setup_company(client, admin)
    plain = make_user(db, "stp_plain@premnathrail.com")
    a = auth(admin)
    assert client.get(f"{COMPANY}/stamp/info", headers=a).json()["has_stamp"] is False
    miss = client.get(f"{COMPANY}/stamp", headers=a)
    assert miss.status_code == 404 and "Upload stamp" in miss.json()["detail"]

    up = client.put(f"{COMPANY}/stamp", files={"file": ("stamp.png", _png(), "image/png")}, headers=a)
    assert up.status_code == 200, up.text
    assert up.json()["has_stamp"] is True and up.json()["original_filename"] == "stamp.png" and up.json()["uploaded_by_name"]
    img = client.get(f"{COMPANY}/stamp", headers=a)
    assert img.status_code == 200 and img.headers["content-type"] == "image/png" and img.content.startswith(b"\x89PNG")
    assert client.put(f"{COMPANY}/stamp", files={"file": ("again.png", _png((160, 0, 0)), "image/png")}, headers=a).status_code == 200
    assert db.query(CompanyStamp).count() == 1  # one per company
    assert [r.action for r in audit_rows(db, "company") if r.action.startswith("company_stamp")] == ["company_stamp_added", "company_stamp_replaced"]

    bad = client.put(f"{COMPANY}/stamp", files={"file": ("x.png", b"junk", "image/png")}, headers=a)
    assert bad.status_code == 422 and "company stamp" in bad.json()["detail"] and "signature" not in bad.json()["detail"]
    blank = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(blank, format="PNG")
    assert "No company stamp was found" in client.put(f"{COMPANY}/stamp", files={"file": ("b.png", blank.getvalue(), "image/png")}, headers=a).json()["detail"]

    # The gate is the Directors permission: a plain user can neither see nor change the stamp.
    assert client.put(f"{COMPANY}/stamp", files={"file": ("s.png", _png(), "image/png")}, headers=auth(plain)).status_code == 403
    assert client.get(f"{COMPANY}/stamp", headers=auth(plain)).status_code == 403
    assert client.delete(f"{COMPANY}/stamp", headers=auth(plain)).status_code == 403

    gone = client.delete(f"{COMPANY}/stamp", headers=a)
    assert gone.status_code == 200 and gone.json()["has_stamp"] is False
    assert audit_rows(db, "company")[-1].action == "company_stamp_removed"


# ── fix wave (2026-12-02): security + review findings ───────────────────────────

def _approve_with_director(db, w, director):
    """The PO's request is finally approved by `director` at a Director stage (rows as the engine writes them)."""
    req = _req(db, w)
    req.status = "approved"
    db.add(ApprovalRequestStep(request_id=req.id, sequence=9, stage_name="Director", approver_id=director.id, status="approved",
                               decided_by_id=director.id, decided_at=datetime.now(timezone.utc)))
    db.commit()


def test_submit_freezes_the_tally_fingerprint_and_a_swapped_file_is_neither_stamped_nor_mailed(client, db, monkeypatch):
    import asyncio
    from fastapi import HTTPException
    import pytest

    w = _in_approval(client, db, "m3")
    po = _po(db, w)
    assert po.terms_pages["tally_sha256"] == po_terms.sha256_hex(PDF)  # the file the approvers saw
    director = _director(db, "dir_m3@premnathrail.com")
    _stamp(db)
    _approve_with_director(db, w, director)

    async def fake_terms(_db, _po, _user, tally_pages=None):
        return _pdf(2, "Terms")

    monkeypatch.setattr(po_terms, "terms_pdf", fake_terms)
    po = _po(db, w)
    tally = _pdf(2, "Tally")
    po.terms_pages = {**po.terms_pages, "tally_sha256": po_terms.sha256_hex(tally)}
    db.commit()
    ok = asyncio.run(po_terms.final_pdf(db, _po(db, w), w["buyer"], True, tally_bytes=tally, strict=True))
    assert [_images(p) for p in PdfReader(io.BytesIO(ok)).pages] == [1, 1, 1, 1]
    swapped = _pdf(2, "Another file")
    plain = asyncio.run(po_terms.final_pdf(db, _po(db, w), w["buyer"], True, tally_bytes=swapped))
    assert [_images(p) for p in PdfReader(io.BytesIO(plain)).pages] == [0, 0, 1, 1]  # Tally pages are NOT stamped
    with pytest.raises(HTTPException) as e:
        asyncio.run(po_terms.final_pdf(db, _po(db, w), w["buyer"], True, tally_bytes=swapped, strict=True))
    assert e.value.status_code == 409 and "Tally PDF changed after approval" in e.value.detail and _po(db, w).po_number in e.value.detail


def test_vendor_mail_is_refused_when_the_approved_po_has_no_stamp_or_no_director_signature(client, db, monkeypatch):
    w = _in_approval(client, db, "h2")
    po = _po(db, w)
    tally = _pdf(2, "Tally")
    po.terms_pages = {**po.terms_pages, "tally_sha256": po_terms.sha256_hex(tally)}
    db.commit()
    director = _director(db, "dir_h2@premnathrail.com", "Madhav Arora")
    _approve_with_director(db, w, director)

    async def fake_download(_site, _path):
        return tally, "application/pdf"

    async def fake_terms(_db, _po, _user, tally_pages=None):
        return _pdf(2, "Terms")

    sent = []

    async def fake_send(*a, **k):
        sent.append(a)

    monkeypatch.setattr("app.utils.sharepoint.download_file_content", fake_download)
    monkeypatch.setattr(po_terms, "terms_pdf", fake_terms)
    monkeypatch.setattr(po_terms, "send_mail", fake_send)
    from app.core.config import settings
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "site")
    body = {"to": ["v@vendor.test"], "subject": "PO", "body": "Please find the PO"}
    r = client.post(f"{TERMS}/{w['po_id']}/vendor-mail", json=body, headers=h(w["buyer"]))
    assert r.status_code == 409 and "No company stamp" in r.json()["detail"] and "Organization > Info > Company stamp" in r.json()["detail"]
    assert sent == [] and _po(db, w).sent_to_vendor_at is None
    _stamp(db)
    db.query(PartnerSignature).delete()
    db.commit()
    r = client.post(f"{TERMS}/{w['po_id']}/vendor-mail", json=body, headers=h(w["buyer"]))
    assert r.status_code == 409 and "Madhav Arora" in r.json()["detail"] and "Organization > Info > Directors" in r.json()["detail"]
    assert sent == [] and _po(db, w).sent_to_vendor_at is None
    # The plain download still works (unsigned where something is missing).
    assert client.get(f"{TERMS}/{w['po_id']}/terms/pdf", headers=h(w["buyer"])).status_code == 200
    # Complete sign-off: it is mailed.
    png, w_, h_ = clean_signature(_png((20, 20, 60)))
    db.add(PartnerSignature(user_id=director.id, image_png=png, width_px=w_, height_px=h_, uploaded_at=datetime.now(timezone.utc)))
    db.commit()
    r = client.post(f"{TERMS}/{w['po_id']}/vendor-mail", json=body, headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    assert len(sent) == 1 and _po(db, w).sent_to_vendor_at is not None


def test_sending_a_po_for_approval_needs_rfq_edit_or_po_submit(client, db):
    w = _waiting(client, db, "h1")
    rfq = db.get(RFQ, w["rfq_id"])
    weak = plain_user(db, "h1.weak@premnathrail.com", ["p2p:purchase_orders:view"])
    weak.data_access_scopes = {"p2p": "organization"}
    rfq.buyer_id = weak.id
    db.commit()
    d = _terms(client, w, who=weak).json()
    assert d["can_edit"] is True and d["can_submit"] is False and "Edit on Procurement > R.F.Q" in d["locked_reason"]
    r = submit_terms(client, w, w["po_id"], who=weak)
    assert r.status_code == 403 and "Edit on Procurement > R.F.Q" in r.json()["detail"] and "Submit on Purchase Orders" in r.json()["detail"]
    assert _po(db, w).waiting_on == "buyer_terms" and engine.latest_request(db, PO_ENTITY, w["po_id"]) is None
    for grant in ("p2p:rfq:edit", "p2p:purchase_orders:submit"):  # either tick is enough
        weak.granular_permissions = ["p2p:purchase_orders:view", grant]
        db.commit()
        assert _terms(client, w, who=weak).json()["can_submit"] is True


def test_a_tally_upload_that_lands_after_the_po_was_sent_for_approval_is_refused_and_discarded(client, db, monkeypatch):
    from app.modules.p2p.routes import rfq as rfq_routes

    w = _in_approval(client, db, "m2")
    po = _po(db, w)
    first = po.document_sharepoint_path
    # The PO is back as a draft waiting for a corrected Tally PO; while Accounts' upload is in flight the buyer's side submits it again.
    r = _return(client, db, w, reason="po_mistake")
    assert r.status_code == 200, r.text
    deleted = []

    async def slow_upload(user, folder_key, file):
        # "during the upload": the PO goes into approval again through another request
        row = db.get(P2PPurchaseOrder, w["po_id"])
        row.status, row.waiting_on = "issued", None
        db.commit()
        return {"name": "late.pdf", "size": 10, "path": "late/late.pdf", "webUrl": None}

    async def fake_delete(_site, path):
        deleted.append(path)

    monkeypatch.setattr(rfq_routes, "_upload_tally_pdf", slow_upload)
    monkeypatch.setattr(rfq_routes, "delete_file_from_sharepoint", fake_delete)
    from app.core.config import settings
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "site")
    up = client.post(f"{RFQS}/{w['rfq_id']}/po-draft/{w['po_id']}/document", data={"tally_po_no": "TALLY-LATE"},
                     files={"file": ("late.pdf", PDF, "application/pdf")}, headers=h(w["d1"]))
    assert up.status_code == 409, up.text
    assert "was sent for approval while your file was uploading" in up.json()["detail"] and "NOT attached" in up.json()["detail"]
    po = _po(db, w)
    assert po.document_sharepoint_path == first and po.external_ref != "TALLY-LATE" and deleted == ["late/late.pdf"]


def test_the_buyer_who_submits_cannot_approve_and_neither_can_the_uploader(client, db):
    w = world(client, db, "l3")
    set_po_workflow(db, [w["approver"].id, w["buyer"].id, w["d1"].id], w["head"])
    with mail_stub():
        sent = send(client, w)
    r = desk_upload(client, db, sent.json()["handoffs"][0]["id"], w["d1"], w, terms=False)
    assert r.status_code == 200, r.text
    w["po_id"] = r.json()["id"]
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    on = {s.approver_id for s in _req(db, w).steps}
    assert w["approver"].id in on and w["buyer"].id not in on and w["d1"].id not in on


def test_the_director_is_picked_by_the_stage_rule_not_by_todays_director_flag(db):
    from app.modules.organization.services import approval_engine as eng
    from app.tests.p2p_workflow_helpers import set_po_workflow as set_wf

    admin = User(email="l4.admin@premnathrail.com", name="Admin", role="admin", is_active=True, assigned_apps=["p2p"])
    level1 = User(email="l4.l1@premnathrail.com", name="Level One", role="user", is_active=True, is_partner=True, assigned_apps=["p2p"])  # flagged later
    director = User(email="l4.dir@premnathrail.com", name="Real Director", role="user", is_active=True, is_partner=False, assigned_apps=["p2p"])
    db.add_all([admin, level1, director])
    db.commit()
    set_wf(db, [level1.id], admin, partner=True)  # stage 1 "PO approvers" (specific users), stage 2 "Partner (final approval)" (partner rule)
    po = P2PPurchaseOrder(po_number="PO/L4/1", status="issued", po_date=datetime.now(timezone.utc).date())
    db.add(po)
    db.commit()
    now = datetime.now(timezone.utc)
    req = ApprovalRequest(workflow_key="p2p.purchase_order", module_key="p2p", entity_type=PO_ENTITY, entity_id=po.id, title="PO", status="pending",
                          submitted_at=now)
    db.add(req)
    db.flush()
    db.add(ApprovalRequestStep(request_id=req.id, sequence=1, stage_name="PO approvers", approver_id=level1.id, status="approved",
                               decided_by_id=level1.id, decided_at=now))
    db.commit()
    req.status = "approved"
    db.commit()
    assert po_signature.approving_partner(db, po) is None  # a flagged person at a non-Director stage does not sign
    db.add(ApprovalRequestStep(request_id=req.id, sequence=2, stage_name="Partner (final approval)", approver_id=director.id, status="approved",
                               decided_by_id=director.id, decided_at=now))
    db.commit()
    assert po_signature.approving_partner(db, po)[0].id == director.id  # not a flagged user today, but the Director stage's decider
    assert eng.get_type("p2p.purchase_order")


def test_only_directors_editors_fetch_the_stamp_image_and_a_huge_image_is_refused_early(client, db):
    from app.tests.test_cov_org_company import auth, make_user, setup_company

    admin = make_user(db, "l5_admin@premnathrail.com", role="admin")
    setup_company(client, admin)
    viewer = User(email="l5_view@premnathrail.com", name="Viewer", role="user", is_active=True, assigned_apps=[],
                  granular_permissions=["organization:info:view", "organization:info.partners:view"])
    db.add(viewer)
    db.commit()
    assert client.put(f"{COMPANY}/stamp", files={"file": ("s.png", _png(), "image/png")}, headers=auth(admin)).status_code == 200
    assert client.get(f"{COMPANY}/stamp/info", headers=auth(viewer)).json()["has_stamp"] is True  # info: view is enough
    r = client.get(f"{COMPANY}/stamp", headers=auth(viewer))
    assert r.status_code == 403
    assert client.get(f"{COMPANY}/stamp", headers=auth(admin)).status_code == 200
    # A small file that decodes to a huge picture is refused from its header, and Pillow's global limit is untouched.
    before = Image.MAX_IMAGE_PIXELS
    huge = io.BytesIO()
    Image.new("1", (6000, 6000)).save(huge, format="PNG")
    assert len(huge.getvalue()) < 100_000
    bad = client.put(f"{COMPANY}/stamp", files={"file": ("big.png", huge.getvalue(), "image/png")}, headers=auth(admin))
    assert bad.status_code == 422 and "36 megapixels" in bad.json()["detail"] and "limit is 25 megapixels" in bad.json()["detail"]
    assert Image.MAX_IMAGE_PIXELS == before


def test_an_approver_reads_the_terms_and_the_pdf_but_never_changes_them_and_the_mail_keeps_the_data_scope(client, db):
    w = _in_approval(client, db, "m7")
    d = _terms(client, w, who=w["approver"])
    assert d.status_code == 200 and d.json()["can_edit"] is False and d.json()["can_submit"] is False
    assert client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "x"}}, headers=h(w["approver"])).status_code == 403
    stranger = plain_user(db, "m7.stranger@premnathrail.com", ["p2p:purchase_orders:view"])
    assert _terms(client, w, who=stranger).status_code == 403
    # L1: the Accounts data-scope skip is for reading only - a narrow-scope Accounts user can not send the mail.
    narrow = desk_user(db, "l1.narrow@premnathrail.com", scope={"p2p": "own"})
    assert _terms(client, w, who=narrow).status_code == 200
    body = {"to": ["v@vendor.test"], "subject": "PO", "body": "Please find the PO"}
    assert client.post(f"{TERMS}/{w['po_id']}/vendor-mail", json=body, headers=h(narrow)).status_code == 403


def test_the_tracker_says_who_may_change_the_terms_and_send_the_po(client, db):
    w = _waiting(client, db, "m5")
    head = plain_user(db, "m5.head@premnathrail.com", ["p2p:purchase_desk:view", "p2p:purchase_orders:view", "p2p:rfq:edit", "p2p:purchase_requisitions:view",
                                                       "p2p:purchase_requisitions.all_lines:edit", "p2p:purchase_requisitions.all_lines:view"])
    head.data_access_scopes = {"p2p": "organization"}
    db.commit()
    acct = desk_user(db, "m5.acct@premnathrail.com", extra=["p2p:purchase_requisitions:view"], scope={"p2p": "organization"})
    for who, edit, submit in ((w["buyer"], True, True), (head, True, True), (acct, False, False)):
        r = client.get(f"/api/v1/p2p/requests/{w['pr_id']}/tracker", headers=h(who))
        assert r.status_code == 200, r.text
        pos = [p for ln in r.json()["lines"] for p in ln["pos"]]
        assert pos and all(p["can_edit_terms"] is edit and p["can_submit_terms"] is submit and p["waiting_on"] == "buyer_terms" for p in pos), (who.email, pos)
    # In approval: nobody changes the terms any more.
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    r = client.get(f"/api/v1/p2p/requests/{w['pr_id']}/tracker", headers=h(w["buyer"]))
    assert all(p["can_edit_terms"] is False and p["can_submit_terms"] is False for ln in r.json()["lines"] for p in ln["pos"])


def test_the_word_file_id_is_set_on_a_fresh_read_never_from_stale_terms(client, db, monkeypatch):
    """terms_pdf() uploads to storage (slow); the buyer's terms saved during that time are not overwritten by the stale copy."""
    import asyncio
    from app.core.config import settings
    from app.utils import sharepoint

    w = _waiting(client, db, "m1")
    po = _po(db, w)

    async def slow_upload(_site, _folder, _name, _ctype, _data):
        client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "Saved during the upload"}}, headers=h(w["buyer"]))
        return {"item_id": "ITEM-1"}

    async def fake_download(_site, _item, as_pdf=False):
        return _pdf(2, "Terms")

    monkeypatch.setattr(sharepoint, "upload_bytes_to_sharepoint", slow_upload)
    monkeypatch.setattr(sharepoint, "download_item", fake_download)
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "site")
    asyncio.run(po_terms.terms_pdf(db, po, w["buyer"], tally_pages=1))
    po = _po(db, w)
    assert po.terms_pages["docx_item_id"] == "ITEM-1" and po.terms_pages["fields"]["freight"] == "Saved during the upload"


def test_same_terms_render_once_and_changed_terms_render_again(client, db, monkeypatch):
    """The terms PDF is converted by SharePoint once per content: a preview, a download and the vendor mail of one PO reuse it;
    a change to the terms builds a new one. The Word file and the PDF work run off the request loop."""
    import asyncio
    from app.core.config import settings
    from app.utils import sharepoint

    w = _waiting(client, db, "cache1")
    calls = {"upload": 0, "render": 0}

    async def upload(_site, _folder, _name, _ctype, _data):
        calls["upload"] += 1
        return {"item_id": "ITEM-C"}

    async def replace(_site, _item, _data, _ctype):
        calls["upload"] += 1
        return {}

    async def render(_site, _item, as_pdf=False):
        calls["render"] += 1
        return _pdf(2, f"Terms {calls['render']}")

    monkeypatch.setattr(sharepoint, "upload_bytes_to_sharepoint", upload)
    monkeypatch.setattr(sharepoint, "replace_item_content", replace)
    monkeypatch.setattr(sharepoint, "download_item", render)
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "site")
    po_terms._TERMS_PDF_CACHE.clear()

    first = asyncio.run(po_terms.terms_pdf(db, _po(db, w), w["buyer"], tally_pages=1))
    again = asyncio.run(po_terms.terms_pdf(db, _po(db, w), w["buyer"], tally_pages=1))
    assert again == first and calls == {"upload": 1, "render": 1}

    client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "Changed after the first render"}}, headers=h(w["buyer"]))
    changed = asyncio.run(po_terms.terms_pdf(db, _po(db, w), w["buyer"], tally_pages=1))
    assert changed != first and calls == {"upload": 2, "render": 2}
    # A different Tally page count changes the 'Page X of Y' line, so it is a different file too.
    asyncio.run(po_terms.terms_pdf(db, _po(db, w), w["buyer"], tally_pages=3))
    assert calls == {"upload": 3, "render": 3}
