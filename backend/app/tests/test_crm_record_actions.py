"""CRM + Products record actions (2026-12-10 edit / delete gaps): set-as-default, document re-file,
BD offer correction, Knowledge Hub version delete, and the admin overrides (finalised quotation edit,
linked inquiry / organization delete, product delete outside development)."""
from datetime import date

from app.auth.jwt_handler import create_access_token
from app.modules.crm.models.document import CrmDocument
from app.modules.crm.models.document_category import CrmDocumentCategory
from app.modules.crm.models.inquiry import Inquiry, Quotation
from app.modules.crm.models.library import LibraryDocument, LibraryDocumentVersion, LibraryFolder
from app.modules.crm.models.organization import Organization
from app.modules.crm.models.payment_term import PaymentTerm
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.products.models.product import FinishedProduct
from app.modules.rnd.models.technical_offer import RndTechnicalOffer
from app.tests.quote_lines import LINE_REF, quote_product  # noqa: F401 — autouse fixture

API = "/api/v1"
REASON = "Customer asked to correct the record after sign-off"


def _user(db, email, role="user", apps=("crm",), grants=None):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, assigned_apps=list(apps),
             granular_permissions=grants or [])
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _inquiry(db, owner, uid="PRT-INQ-2026-0901"):
    org = Organization(name=f"Org {uid}", created_by_id=owner.id)
    db.add(org)
    db.flush()
    inq = Inquiry(universal_id=uid, org_id=org.id, created_by_id=owner.id)
    db.add(inq)
    db.commit()
    return inq


def _audits(db, action):
    db.expire_all()
    return db.query(AuditLog).filter(AuditLog.action == action).all()


# ── Set as default ──────────────────────────────────────────────────────
def test_payment_term_default_one_at_a_time(client, db):
    admin = _user(db, "rd_admin@premnathrail.com", role="admin")
    viewer = _user(db, "rd_viewer@premnathrail.com", apps=(), grants=["crm:settings:view"])
    a = PaymentTerm(label="30% advance")
    b = PaymentTerm(label="100% against delivery")
    db.add_all([a, b])
    db.commit()
    assert client.post(f"{API}/crm/payment-terms/{a.id}/default", headers=_auth(viewer)).status_code == 403
    assert client.post(f"{API}/crm/payment-terms/{a.id}/default", headers=_auth(admin)).json()["is_default"] is True
    assert client.post(f"{API}/crm/payment-terms/{b.id}/default", headers=_auth(admin)).status_code == 200
    db.expire_all()
    assert [t.label for t in db.query(PaymentTerm).filter(PaymentTerm.is_default == True).all()] == ["100% against delivery"]  # noqa: E712
    assert client.delete(f"{API}/crm/payment-terms/{b.id}/default", headers=_auth(admin)).json()["is_default"] is False
    assert _audits(db, "set_default")


def test_document_category_default(client, db):
    editor = _user(db, "rd_settings@premnathrail.com", apps=(), grants=["crm:settings:view", "crm:settings:edit"])
    c1, c2 = CrmDocumentCategory(label="RFQ"), CrmDocumentCategory(label="BOQ")
    db.add_all([c1, c2])
    db.commit()
    assert client.post(f"{API}/crm/document-categories/{c1.id}/default", headers=_auth(editor)).status_code == 200
    r = client.post(f"{API}/crm/document-categories/{c2.id}/default", headers=_auth(editor))
    assert r.status_code == 200 and r.json()["is_default"] is True
    rows = {c["label"]: c["is_default"] for c in client.get(f"{API}/crm/document-categories", headers=_auth(editor)).json()}
    assert rows == {"BOQ": True, "RFQ": False}


# ── Document re-file ────────────────────────────────────────────────────
def test_document_patch_refiles_and_audits(client, db):
    owner = _user(db, "rd_doc_owner@premnathrail.com")
    stranger = _user(db, "rd_doc_view@premnathrail.com", apps=(), grants=["crm:inquiries_tenders:view"])
    inq = _inquiry(db, owner, "PRT-INQ-2026-0902")
    doc = CrmDocument(related_module="inquiry", related_id=inq.id, folder_type="client", doc_category="Other",
                      file_name="boq.xlsx", file_path="x", created_by_id=owner.id)
    rnd_doc = CrmDocument(related_module="inquiry", related_id=inq.id, folder_type="rnd", doc_category="R&D",
                          file_name="offer.docx", file_path="y", related_sub_module="technical_offer")
    db.add_all([doc, rnd_doc])
    db.commit()
    assert client.patch(f"{API}/crm/documents/{doc.id}", json={"doc_category": "BOQ"}, headers=_auth(stranger)).status_code == 403
    r = client.patch(f"{API}/crm/documents/{doc.id}", json={"doc_category": "BOQ", "folder_type": "internal"}, headers=_auth(owner))
    assert r.status_code == 200, r.text
    assert (r.json()["doc_category"], r.json()["folder_type"]) == ("BOQ", "internal")
    assert _audits(db, "document_updated")
    assert client.patch(f"{API}/crm/documents/{rnd_doc.id}", json={"doc_category": "BOQ"}, headers=_auth(owner)).status_code == 409


# ── BD technical offer correction ───────────────────────────────────────
def test_bd_offer_patch(client, db):
    owner = _user(db, "rd_offer@premnathrail.com")
    viewer = _user(db, "rd_offer_view@premnathrail.com", apps=(), grants=["crm:inquiries_tenders:view"])
    inq = _inquiry(db, owner, "PRT-INQ-2026-0903")
    offer = RndTechnicalOffer(source="inquiry", record_id=inq.id, origin="bd", offer_number_base="BTO-1", revision=0,
                              offer_number="BTO-1", offer_date=date(2026, 12, 1), title="Old", status="released",
                              created_by_id=owner.id)
    db.add(offer)
    db.commit()
    assert client.patch(f"{API}/crm/technical-offers/{offer.id}", json={"title": "X"}, headers=_auth(viewer)).status_code == 403
    r = client.patch(f"{API}/crm/technical-offers/{offer.id}", json={"title": "Rail Grinder RGM-25", "offer_date": "2026-12-05"},
                     headers=_auth(owner))
    assert r.status_code == 200, r.text
    assert r.json()["title"] == "Rail Grinder RGM-25" and r.json()["offer_date"] == "2026-12-05"
    assert _audits(db, "technical_offer_updated")


# ── Quotation: admin edits a finalised quotation ────────────────────────
def test_finalised_quotation_edit_needs_admin_and_reason(client, db):
    owner = _user(db, "rd_q_owner@premnathrail.com")
    admin = _user(db, "rd_q_admin@premnathrail.com", role="admin")
    inq = _inquiry(db, owner, "PRT-INQ-2026-0904")
    item = {"description": "RRV", "quantity": 1, "unit_price": 1000, "gst_percent": 18, **LINE_REF}
    q = client.post(f"{API}/crm/inquiries/{inq.id}/quotations", json={"items": [item]}, headers=_auth(owner)).json()
    db.expire_all()
    db.get(Quotation, q["id"]).status = "sent"
    db.commit()
    url = f"{API}/crm/inquiries/{inq.id}/quotations/{q['id']}"
    assert client.patch(url, json={"notes": "changed"}, headers=_auth(owner)).status_code == 409
    assert client.patch(url, json={"notes": "changed", "override_reason": REASON}, headers=_auth(owner)).status_code == 403
    assert client.patch(url, json={"notes": "changed", "override_reason": "short"}, headers=_auth(admin)).status_code == 422
    r = client.patch(url, json={"notes": "changed", "override_reason": REASON}, headers=_auth(admin))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "draft" and r.json()["revision_number"] == 1
    assert _audits(db, "admin_override_edit")


def test_finalised_quotation_admin_edit_refused_on_closed_inquiry(client, db):
    owner = _user(db, "rd_qc_owner@premnathrail.com")
    admin = _user(db, "rd_qc_admin@premnathrail.com", role="admin")
    inq = _inquiry(db, owner, "PRT-INQ-2026-0909")
    item = {"description": "RRV", "quantity": 1, "unit_price": 1000, "gst_percent": 18, **LINE_REF}
    q = client.post(f"{API}/crm/inquiries/{inq.id}/quotations", json={"items": [item]}, headers=_auth(owner)).json()
    db.expire_all()
    db.get(Quotation, q["id"]).status = "accepted"
    db.get(Inquiry, inq.id).status = "Closed - Ordered"
    db.commit()
    r = client.patch(f"{API}/crm/inquiries/{inq.id}/quotations/{q['id']}", json={"notes": "x", "override_reason": REASON}, headers=_auth(admin))
    assert r.status_code == 409 and "is closed" in r.json()["detail"]
    db.expire_all()
    assert db.get(Quotation, q["id"]).status == "accepted"
    assert not _audits(db, "admin_override_edit")


def test_quotation_delete_admin_only(client, db):
    owner = _user(db, "rd_qd_owner@premnathrail.com")
    admin = _user(db, "rd_qd_admin@premnathrail.com", role="admin")
    inq = _inquiry(db, owner, "PRT-INQ-2026-0905")
    item = {"description": "RRV", "quantity": 1, "unit_price": 1000, "gst_percent": 18, **LINE_REF}
    q = client.post(f"{API}/crm/inquiries/{inq.id}/quotations", json={"items": [item]}, headers=_auth(owner)).json()
    url = f"{API}/crm/inquiries/{inq.id}/quotations/{q['id']}"
    assert client.delete(url, headers=_auth(owner)).status_code == 403
    assert client.delete(url, headers=_auth(admin)).status_code == 200


# ── Delete overrides ────────────────────────────────────────────────────
def test_inquiry_delete_override_only_for_retired_sales_links(client, db, monkeypatch):
    owner = _user(db, "rd_del_owner@premnathrail.com")
    admin = _user(db, "rd_del_admin@premnathrail.com", role="admin")
    inq = _inquiry(db, owner, "PRT-INQ-2026-0906")
    from app.modules.crm.services import stage_guard
    links = {"v": (["sales order SO-1"], [])}
    monkeypatch.setattr(stage_guard, "split_record_links", lambda db, **kw: links["v"])
    url = f"{API}/crm/inquiries/{inq.id}"
    assert client.request("DELETE", url, headers=_auth(admin)).status_code == 409
    assert client.request("DELETE", url, json={"override_reason": REASON}, headers=_auth(owner)).status_code == 403
    links["v"] = (["sales order SO-1"], ["project PEW-90"])
    r = client.request("DELETE", url, json={"override_reason": REASON}, headers=_auth(admin))
    assert r.status_code == 409 and "Even an admin" in r.json()["detail"]
    links["v"] = (["sales order SO-1"], [])
    assert client.request("DELETE", url, json={"override_reason": REASON}, headers=_auth(admin)).status_code == 204
    assert _audits(db, "admin_override_delete")


def test_org_with_inquiries_is_never_deleted(client, db):
    admin = _user(db, "rd_org_admin@premnathrail.com", role="admin")
    inq = _inquiry(db, admin, "PRT-INQ-2026-0907")
    r = client.request("DELETE", f"{API}/crm/organizations/{inq.org_id}", json={"override_reason": REASON}, headers=_auth(admin))
    assert r.status_code == 409 and "still has inquiries" in r.json()["detail"]


# ── Product delete outside development ──────────────────────────────────
def _product(db, code, status):
    p = FinishedProduct(code=code, name=f"Product {code}", product_type="vehicle", status=status)
    db.add(p)
    db.commit()
    return p


def test_product_delete_override(client, db):
    admin = _user(db, "rd_p_admin@premnathrail.com", role="admin")
    editor = _user(db, "rd_p_editor@premnathrail.com", apps=(), grants=["crm:products:view", "crm:products:delete"])
    p = _product(db, "RRV-90", "active")
    url = f"{API}/products/{p.id}"
    assert client.request("DELETE", url, headers=_auth(admin)).status_code == 409
    assert client.request("DELETE", url, json={"override_reason": REASON}, headers=_auth(editor)).status_code in (403,)
    assert client.request("DELETE", url, json={"override_reason": REASON}, headers=_auth(admin)).status_code == 200
    assert _audits(db, "admin_override_delete")


def test_product_delete_override_refused_when_quoted(client, db):
    admin = _user(db, "rd_p2_admin@premnathrail.com", role="admin")
    owner = _user(db, "rd_p2_owner@premnathrail.com")
    p = _product(db, "RRV-91", "active")
    inq = _inquiry(db, owner, "PRT-INQ-2026-0908")
    inq.product_id = p.id
    db.commit()
    r = client.request("DELETE", f"{API}/products/{p.id}", json={"override_reason": REASON}, headers=_auth(admin))
    assert r.status_code == 409 and "Even an admin" in r.json()["detail"]


# ── Knowledge Hub version delete ────────────────────────────────────────
def test_library_version_delete(client, db):
    admin = _user(db, "rd_lib_admin@premnathrail.com", role="admin")
    viewer = _user(db, "rd_lib_view@premnathrail.com", apps=(), grants=["crm:sales_library:view"])
    folder = LibraryFolder(name="Catalogues", created_by_id=admin.id)
    db.add(folder)
    db.flush()
    doc = LibraryDocument(folder_id=folder.id, title="Brochure", file_kind="pdf", tags=[], current_version_no=2, created_by_id=admin.id)
    db.add(doc)
    db.flush()
    db.add_all([LibraryDocumentVersion(document_id=doc.id, version_no=n, file_name=f"b{n}.pdf", sharepoint_path=f"p{n}") for n in (1, 2)])
    db.commit()
    base = f"{API}/crm/library/documents/{doc.id}/versions"
    assert client.delete(f"{base}/2", headers=_auth(viewer)).status_code == 403
    r = client.delete(f"{base}/2", headers=_auth(admin))
    assert r.status_code == 200, r.text
    assert r.json()["current_version_no"] == 1
    assert client.delete(f"{base}/1", headers=_auth(admin)).status_code == 409
    assert _audits(db, "version_deleted")
