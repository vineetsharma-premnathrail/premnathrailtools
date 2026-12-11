"""Procurement edit / delete / cancel gaps (2026-12-10): discard a draft RFQ, cancel a sent RFQ (admin override past
the award lock, audited), delete a vendor quote and its files, resubmit a returned PO amendment, delete an unused item
rate, change a vendor document's type, remove the Project Head."""
import pytest

from app.core.audit import AuditLog
from app.modules.accounts.models.vendor_catalog_item import VendorCatalogItem
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.po_amendment import P2PPOAmendment
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_attachment import RFQAttachment
from app.modules.p2p.models.vendor_quotation import VendorQuotation, VendorQuotationItem
from app.tests.p2p_desk_helpers import RFQS, h, plain_user, vendor, vendor_doc, world
from app.tests.p2p_workflow_helpers import master_item
from app.tests.test_mm_po_split_amend_quotes import (  # noqa: F401 - `setup` is a fixture
    POS, _decide_all, _quoted_and_awarded, _upload_po, setup,
)
from app.tests.test_p2p_requests import (  # noqa: F401 - _sqlite_number_series is an autouse fixture
    _approve_pr, _create_pr, _purchaser, _requester, _sqlite_number_series, auth_header, make_user,
)

IR = "/api/v1/p2p/info-records"
VENDORS = "/api/v1/p2p/vendors"


def _clear_awards(client, w):
    aw = [{"pr_item_id": i["pr_item_id"], "vendor_quotation_item_id": i["id"], "quantity": 0} for i in w["q1"]["items"]]
    r = client.post(f"{RFQS}/{w['rfq_id']}/awards", json={"awards": aw}, headers=h(w["buyer"]))
    assert r.status_code == 200, r.text


def _draft(client, db, tag="d"):
    item = master_item(db, f"Draft bolt {tag}", code=f"DR{tag.upper()}1", uom="Nos")
    req = _requester(db, f"draft.req.{tag}@premnathrail.com")
    pr = _create_pr(client, req, items=[{"store_item_id": item.id, "quantity": 5, "project_inhouse": "Project"}])
    _approve_pr(client, pr)
    buyer = _purchaser(db, f"draft.buyer.{tag}@premnathrail.com")
    row = db.get(P2PRequest, pr["id"])
    for it in row.items:
        it.fulfillment_status, it.buyer_id = "sent_to_procurement", buyer.id
    db.commit()
    r = client.post(RFQS, json={"p2p_request_id": pr["id"]}, headers=h(buyer))
    assert r.status_code == 200, r.text
    return pr, buyer, r.json()


# ── Discard a draft RFQ ──────────────────────────────────────────────────

def test_discard_draft_rfq_frees_lines_and_needs_edit(client, db):
    pr, buyer, rfq = _draft(client, db)
    viewer = plain_user(db, "rfq.viewer@premnathrail.com", grants=["p2p:rfq:view"])
    assert client.delete(f"{RFQS}/{rfq['id']}", headers=h(viewer)).status_code == 403
    r = client.delete(f"{RFQS}/{rfq['id']}", headers=h(buyer))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(RFQ, rfq["id"]) is None
    assert db.query(AuditLog).filter_by(entity_type="p2p_request", entity_id=pr["id"], action="rfq_draft_discarded").count() == 1
    # The line is free: a new RFQ takes it again.
    again = client.post(RFQS, json={"p2p_request_id": pr["id"]}, headers=h(buyer))
    assert again.status_code == 200, again.text


def test_sent_rfq_cannot_be_discarded(client, db):
    w = world(client, db, tag="ds")
    r = client.delete(f"{RFQS}/{w['rfq_id']}", headers=h(w["buyer"]))
    assert r.status_code == 409 and "Cancel RFQ" in r.json()["detail"]


# ── Cancel a sent RFQ ────────────────────────────────────────────────────

def test_cancel_rfq_locked_by_awards_for_normal_user_admin_override_audited(client, db):
    w = world(client, db, tag="cx")
    body = {"reason": "Requirement changed by customer"}
    r = client.post(f"{RFQS}/{w['rfq_id']}/cancel", json=body, headers=h(w["buyer"]))
    assert r.status_code == 403 and "awards saved" in r.json()["detail"]
    # Admin (the head in world()) without an override reason: told to write one.
    r = client.post(f"{RFQS}/{w['rfq_id']}/cancel", json=body, headers=h(w["head"]))
    assert r.status_code == 422 and "Reason for admin override" in r.json()["detail"]
    r = client.post(f"{RFQS}/{w['rfq_id']}/cancel", json={**body, "override_reason": "Wrong requisition picked, emergency fix"},
                    headers=h(w["head"]))
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["status"] == "cancelled" and out["cancel_reason"] == body["reason"]
    db.expire_all()
    assert db.query(AuditLog).filter_by(entity_type="rfq", entity_id=w["rfq_id"], action="admin_override_cancel").count() == 1
    assert all(not qi.is_awarded and not qi.awarded_qty for qi in db.query(VendorQuotationItem).all())
    # Nothing more on a cancelled RFQ, and the lines are free for a new one.
    q = client.post(f"{RFQS}/{w['rfq_id']}/line-quotations", headers=h(w["buyer"]),
                    json={"vendor_id": w["v1"].id, "items": [{"pr_item_id": w["l1"], "unit_price": 1}]})
    assert q.status_code == 409
    assert client.post(RFQS, json={"p2p_request_id": w["pr_id"]}, headers=h(w["buyer"])).status_code == 200


def test_cancel_rfq_without_awards_by_purchaser(client, db):
    w = world(client, db, tag="cy")
    _clear_awards(client, w)
    r = client.post(f"{RFQS}/{w['rfq_id']}/cancel", json={"reason": "no"}, headers=h(w["buyer"]))
    assert r.status_code == 422
    r = client.post(f"{RFQS}/{w['rfq_id']}/cancel", json={"reason": "Vendors did not respond"}, headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "cancelled"
    viewer = plain_user(db, "rfq.viewer2@premnathrail.com", grants=["p2p:rfq:view"])
    assert client.post(f"{RFQS}/{w['rfq_id']}/cancel", json={"reason": "again please"}, headers=h(viewer)).status_code == 403


# ── Vendor quote + its files ─────────────────────────────────────────────

def test_delete_vendor_quote_before_awards_only(client, db):
    w = world(client, db, tag="qd")
    url = f"{RFQS}/{w['rfq_id']}/line-quotations/{w['q1']['id']}"
    r = client.delete(url, headers=h(w["buyer"]))
    assert r.status_code == 409 and "awarded" in r.json()["detail"]
    _clear_awards(client, w)
    viewer = plain_user(db, "rfq.viewer3@premnathrail.com", grants=["p2p:rfq:view"])
    assert client.delete(url, headers=h(viewer)).status_code == 403
    db.add(RFQAttachment(rfq_id=w["rfq_id"], vendor_tier="Q", vendor_name="x", vendor_quotation_id=w["q1"]["id"], filename="q.pdf",
                         sharepoint_path="p/q.pdf", created_by_id=w["buyer"].id))
    db.commit()
    r = client.delete(url, headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(VendorQuotation, w["q1"]["id"]) is None
    assert db.query(RFQAttachment).filter_by(rfq_id=w["rfq_id"]).count() == 0


def test_quote_file_removable_on_sent_rfq_until_awards(client, db):
    w = world(client, db, tag="qf")
    att = RFQAttachment(rfq_id=w["rfq_id"], vendor_tier="Q", vendor_name="x", vendor_quotation_id=w["q1"]["id"], filename="q.pdf",
                        sharepoint_path="p/q.pdf", created_by_id=w["buyer"].id)
    db.add(att)
    db.commit()
    url = f"{RFQS}/{w['rfq_id']}/attachments/{att.id}"
    r = client.delete(url, headers=h(w["buyer"]))
    assert r.status_code == 409 and "Back to quotes" in r.json()["detail"]
    _clear_awards(client, w)
    assert client.delete(url, headers=h(w["buyer"])).status_code == 200


# ── Returned PO amendment: correct and resubmit ──────────────────────────

def test_returned_amendment_resubmit(client, db, setup):  # noqa: F811 - the imported fixture
    s = setup
    _quoted_and_awarded(client, s)
    p_a, _loc = _upload_po(client, s, s["v2"])
    _decide_all(client, db, "p2p_purchase_order", p_a["id"], s["approvers"])
    line = next(i["id"] for i in p_a["items"] if i["pr_item_id"] == s["line_a"])
    r = client.post(f"{POS}/{p_a['id']}/amendments", json={"reason": "Vendor revised rate", "changes": [{"po_item_id": line, "unit_price": 85}]},
                    headers=auth_header(s["buyer"]))
    assert r.status_code == 200, r.text
    am_id = r.json()["id"]
    # Only a returned one is resubmitted.
    body = {"reason": "Vendor revised rate again", "changes": [{"po_item_id": line, "unit_price": 80}]}
    assert client.put(f"{POS}/{p_a['id']}/amendments/{am_id}", json=body, headers=auth_header(s["buyer"])).status_code == 409
    w = client.post(f"{POS}/{p_a['id']}/amendments/{am_id}/withdraw", json={"reason": "fix"}, headers=auth_header(s["buyer"]))
    assert w.status_code == 200 and w.json()["status"] == "withdrawn"
    db.get(P2PPOAmendment, am_id).status = "returned"
    db.commit()
    viewer = plain_user(db, "po.viewer@premnathrail.com", grants=["p2p:purchase_orders:view"])
    assert client.put(f"{POS}/{p_a['id']}/amendments/{am_id}", json=body, headers=auth_header(viewer)).status_code == 403
    r = client.put(f"{POS}/{p_a['id']}/amendments/{am_id}", json=body, headers=auth_header(s["buyer"]))
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["id"] == am_id and out["status"] == "pending_approval" and out["reason"] == body["reason"]
    assert {(c["field"], c["new"]) for c in out["changes"]} == {("unit_price", 80)}


# ── Item rate delete / vendor document type ──────────────────────────────

def test_info_record_delete_only_when_unused(client, db):
    admin = make_user(db, "ir.admin@premnathrail.com", role="admin")
    v = vendor(db, "V-IRD", "Rate Vendor")
    item = master_item(db, "Rate bolt", code="IRD1", uom="Nos")
    fresh = VendorCatalogItem(vendor_id=v.id, store_item_id=item.id, item_name=item.item_name, unit_price=10, is_active=True)
    used = VendorCatalogItem(vendor_id=v.id, store_item_id=None, item_name="Old", unit_price=5, is_active=True, last_po_number="PO-1")
    db.add_all([fresh, used])
    db.commit()
    viewer = plain_user(db, "ir.viewer@premnathrail.com", grants=["p2p:vendors:view"])
    assert client.delete(f"{IR}/{fresh.id}", headers=h(viewer)).status_code == 403
    r = client.delete(f"{IR}/{used.id}", headers=h(admin))
    assert r.status_code == 409 and "End contract" in r.json()["detail"]
    assert client.delete(f"{IR}/{fresh.id}", headers=h(admin)).status_code == 200
    db.expire_all()
    assert db.get(VendorCatalogItem, fresh.id) is None


def test_vendor_document_type_change(client, db):
    admin = make_user(db, "vd.admin@premnathrail.com", role="admin")
    v = vendor(db, "V-VDT", "Doc Vendor")
    d = vendor_doc(db, v.id, "other", "pan.pdf")
    viewer = plain_user(db, "vd.viewer@premnathrail.com", grants=["p2p:vendors:view"])
    url = f"{VENDORS}/{v.id}/documents/{d.id}"
    assert client.patch(url, json={"doc_type": "gst_certificate"}, headers=h(viewer)).status_code == 403
    assert client.patch(url, json={"doc_type": "nonsense"}, headers=h(admin)).status_code == 422
    r = client.patch(url, json={"doc_type": "gst_certificate"}, headers=h(admin))
    assert r.status_code == 200 and r.json()["doc_type"] == "gst_certificate"


# ── Project Head can be removed until they approved ──────────────────────

@pytest.mark.parametrize("approved", [False, True])
def test_project_head_clear(client, db, approved):
    req = _requester(db, f"ph.req.{int(approved)}@premnathrail.com")
    item = master_item(db, f"PH bolt {int(approved)}", code=f"PH{int(approved)}", uom="Nos")
    pr = _create_pr(client, req, items=[{"store_item_id": item.id, "quantity": 1, "project_inhouse": "Project"}])
    _approve_pr(client, pr)
    head = make_user(db, f"ph.head.{int(approved)}@premnathrail.com")
    row = db.get(P2PRequest, pr["id"])
    row.purpose = "stock"  # a purpose that carries a Project Head
    row.project_head_id, row.project_head_name = head.id, head.name
    if approved:
        from datetime import datetime, timezone
        row.project_head_approved_at = datetime.now(timezone.utc)
    db.commit()
    r = client.put(f"/api/v1/p2p/requests/{pr['id']}/project-head", json={"project_head_id": None}, headers=h(req))
    if approved:
        assert r.status_code == 409 and "already approved" in r.json()["detail"]
    else:
        assert r.status_code == 200, r.text
        db.expire_all()
        assert db.get(P2PRequest, pr["id"]).project_head_id is None


def test_cancelled_rfq_refuses_quotes_and_admin_edit(client, db):
    w = world(client, db, tag="cz")
    _clear_awards(client, w)
    assert client.post(f"{RFQS}/{w['rfq_id']}/cancel", json={"reason": "Vendors did not respond"}, headers=h(w["buyer"])).status_code == 200
    q = client.put(f"{RFQS}/{w['rfq_id']}/line-quotations/{w['q1']['id']}", headers=h(w["buyer"]),
                   json={"vendor_id": w["v1"].id, "items": [{"pr_item_id": w["l1"], "unit_price": 1}]})
    assert q.status_code == 409 and "was cancelled on" in q.json()["detail"] and "no quotes can be recorded" in q.json()["detail"]
    # An admin can't edit a cancelled RFQ either.
    e = client.patch(f"{RFQS}/{w['rfq_id']}", json={"comments": "late change"}, headers=h(w["head"]))
    assert e.status_code == 409 and "was cancelled" in e.json()["detail"] and "raise a new RFQ" in e.json()["detail"]
