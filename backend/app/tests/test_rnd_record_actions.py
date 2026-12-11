"""R&D edit / delete / cancel gaps (2026-12-10): project hold / cancel / resume + stage with the
Timeline entry, document details edit, admin delete of a released Technical Offer, admin reopen of
a request R&D closed without a response."""
import pytest

from app.modules.crm.models.rnd_request import CrmRndRequest
from app.modules.main.models.audit_log import AuditLog
from app.modules.rnd.models.document import RndDocument
from app.modules.rnd.models.technical_offer import RndTechnicalOffer
from app.tests.quote_lines import quote_product  # noqa: F401 — autouse fixture
from app.tests.test_cov_crm_quotations_rnd import ITEM, auth, make_user, tor_env  # noqa: F401 — fixture
from app.tests.test_crm_quotation_documents import sp  # noqa: F401 — fixture
from app.tests.test_rnd_intake import _accept, _close, _req, _revs
from app.tests.test_rnd_intake import _setup as intake_setup
from app.tests.test_rnd_projects import auth_header, create_project
from app.tests.test_rnd_projects import make_user as make_rnd_user
from app.tests.test_rnd_technical_offers import RND, _env, _upload, store  # noqa: F401 — fixture

BASE = "/api/v1/rnd"
CRM = "/api/v1/crm"
REASON = "Customer dropped the trial for this year"


# ── project status / stage ────────────────────────────────────────────────

def test_project_hold_cancel_resume_with_reason_on_timeline(client, db):
    lead = make_rnd_user(db, "ra.lead@premnathrail.com")
    h = auth_header(lead)
    p = create_project(client, h)
    url = f"{BASE}/projects/{p['id']}/status"

    r = client.post(url, json={"status": "on_hold", "reason": "short"}, headers=h)
    assert r.status_code == 422 and "at least 10 characters" in r.json()["detail"]
    r = client.post(url, json={"status": "on_hold", "reason": "Waiting for the bogie drawings"}, headers=h)
    assert r.status_code == 200 and r.json()["status"] == "on_hold"
    assert client.post(url, json={"status": "on_hold", "reason": "Waiting again for drawings"}, headers=h).status_code == 409
    assert client.post(url, json={"status": "active"}, headers=h).json()["status"] == "active"
    r = client.post(url, json={"status": "cancelled", "reason": REASON}, headers=h)
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert client.post(url, json={"status": "paused", "reason": REASON}, headers=h).status_code == 422

    timeline = client.get(f"{BASE}/projects/{p['id']}/history", headers=h).json()
    texts = [row["summary"] for row in timeline]
    assert any("cancelled" in t and REASON in t for t in texts)
    assert any("on hold" in t and "bogie drawings" in t for t in texts)


def test_project_status_permission_gates(client, db):
    owner = make_rnd_user(db, "ra.owner@premnathrail.com")
    p = create_project(client, auth_header(owner))
    url = f"{BASE}/projects/{p['id']}/status"
    viewer = make_rnd_user(db, "ra.viewer@premnathrail.com", granular_permissions=["rnd:projects:view"])
    assert client.post(url, json={"status": "on_hold", "reason": REASON}, headers=auth_header(viewer)).status_code == 403
    # Edit on the tab, but the role was customised to hold / resume only (no Cancel).
    editor = make_rnd_user(db, "ra.editor@premnathrail.com",
                           granular_permissions=["rnd:projects:view", "rnd:projects:edit", "rnd:projects.status:view", "rnd:projects.status:edit"])
    r = client.post(url, json={"status": "cancelled", "reason": REASON}, headers=auth_header(editor))
    assert r.status_code == 403, r.text
    assert client.post(url, json={"status": "on_hold", "reason": REASON}, headers=auth_header(editor)).status_code == 200


def test_stage_change_is_written_to_the_timeline(client, db):
    lead = make_rnd_user(db, "ra.stage@premnathrail.com")
    h = auth_header(lead)
    p = create_project(client, h)
    r = client.post(f"{BASE}/projects/{p['id']}/stage", json={"stage": "research"}, headers=h)
    assert r.status_code == 200 and r.json()["stage"] == "research"
    timeline = client.get(f"{BASE}/projects/{p['id']}/history", headers=h).json()
    assert any("from Initiation to Research" in row["summary"] for row in timeline)


# ── document details ──────────────────────────────────────────────────────

def _doc(db, project_id, uploader):
    d = RndDocument(project_id=project_id, doc_type="other", title="Old title", file_name="a.pdf",
                    uploaded_by_id=uploader.id, uploaded_by_name=uploader.name)
    db.add(d)
    db.commit()
    db.refresh(d)
    return d


def test_document_details_edit(client, db):
    lead = make_rnd_user(db, "ra.doc@premnathrail.com")
    p = create_project(client, auth_header(lead))
    doc = _doc(db, p["id"], lead)
    url = f"{BASE}/documents/{doc.id}"
    r = client.patch(url, json={"title": "  Load test report  ", "doc_type": "test_report", "version": "B"}, headers=auth_header(lead))
    assert r.status_code == 200, r.text
    assert (r.json()["title"], r.json()["doc_type"], r.json()["version"]) == ("Load test report", "test_report", "B")
    assert client.patch(url, json={"title": " "}, headers=auth_header(lead)).status_code == 422
    r = client.patch(url, json={"doc_type": "poster"}, headers=auth_header(lead))
    assert r.status_code == 422 and "Test Report" in r.json()["detail"]
    assert db.query(AuditLog).filter(AuditLog.entity_type == "rnd_document", AuditLog.action == "details_edited").count() == 1

    # Only Documents view: the 'Edit file details' feature (inherits Delete) is missing.
    viewer = make_rnd_user(db, "ra.docview@premnathrail.com", granular_permissions=["rnd:documents:view"])
    assert client.patch(url, json={"title": "X"}, headers=auth_header(viewer)).status_code == 403
    # Delete on Documents, but somebody else's file on a project they don't lead.
    other = make_rnd_user(db, "ra.docother@premnathrail.com",
                          granular_permissions=["rnd:documents:view", "rnd:documents:delete", "rnd:projects:view"])
    r = client.patch(url, json={"title": "X"}, headers=auth_header(other))
    assert r.status_code == 403 and "edit only the files you uploaded" in r.json()["detail"]


# ── Technical Offer: admin delete of a released offer ─────────────────────

@pytest.mark.usefixtures("tor_env", "store")
def test_admin_deletes_released_offer_and_previous_revision_is_released_again(client, db):
    bd, head, member, uploader, inq = _env(client, db)
    first = _upload(client, inq, uploader).json()
    assert client.post(f"{RND}/technical-offers/{first['id']}/release", headers=auth(head)).status_code == 200
    second = _upload(client, inq, uploader, revise_of_id=first["id"]).json()
    assert client.post(f"{RND}/technical-offers/{second['id']}/release", headers=auth(head)).status_code == 200
    url = f"{RND}/technical-offers/{second['id']}/admin-delete"

    r = client.post(url, json={"reason": REASON}, headers=auth(head))
    assert r.status_code == 403 and "Only a portal admin" in r.json()["detail"]
    admin = make_user(db, "ra.admin@premnathrail.com", role="admin", apps=("rnd", "crm"))
    r = client.post(url, json={"reason": "typo"}, headers=auth(admin))
    assert r.status_code == 422 and "Reason for admin override" in r.json()["detail"]

    listed = {o["id"]: o for o in client.get(f"{RND}/inquiry/{inq.id}/technical-offers", headers=auth(admin)).json()}
    assert listed[second["id"]]["can_admin_delete"] is True
    r = client.post(url, json={"reason": REASON}, headers=auth(admin))
    assert r.status_code == 200, r.text
    assert r.json()["released_again"] == first["offer_number"]
    db.expire_all()
    assert db.get(RndTechnicalOffer, second["id"]) is None
    assert db.get(RndTechnicalOffer, first["id"]).status == "released"
    assert db.query(AuditLog).filter(AuditLog.action == "admin_override_delete").count() == 1


@pytest.mark.usefixtures("tor_env", "store")
def test_admin_delete_refused_while_a_quotation_cites_the_offer(client, db):
    bd, head, member, uploader, inq = _env(client, db)
    offer = _upload(client, inq, uploader).json()
    client.post(f"{RND}/technical-offers/{offer['id']}/release", headers=auth(head))
    quot = client.post(f"{CRM}/inquiries/{inq.id}/quotations", json={"items": [ITEM], "technical_offer_id": offer["id"]}, headers=auth(bd))
    assert quot.status_code in (200, 201), quot.text
    admin = make_user(db, "ra.admin2@premnathrail.com", role="admin", apps=("rnd", "crm"))
    r = client.post(f"{RND}/technical-offers/{offer['id']}/admin-delete", json={"reason": REASON}, headers=auth(admin))
    assert r.status_code == 409 and quot.json()["quot_number"] in r.json()["detail"]
    assert db.get(RndTechnicalOffer, offer["id"]) is not None
    # A pending offer is not locked: the normal Delete applies.
    pending = _upload(client, inq, uploader).json()
    assert client.post(f"{RND}/technical-offers/{pending['id']}/admin-delete", json={"reason": REASON}, headers=auth(admin)).status_code == 409


# ── closed requirement: admin reopen ──────────────────────────────────────

@pytest.mark.usefixtures("tor_env")
def test_admin_reopens_a_request_closed_without_response(client, db):
    bd, head, member, inq = intake_setup(client, db)
    assert _accept(client, inq, head).status_code == 200
    req_id = db.query(CrmRndRequest).one().id
    assert _close(client, req_id, head).status_code == 200
    url = f"{BASE}/requirements/requests/{req_id}/reopen"

    r = client.post(url, json={"reason": REASON}, headers=auth(head))
    assert r.status_code == 403 and "send the requirement to R&D again" in r.json()["detail"]
    admin = make_user(db, "ra.admin3@premnathrail.com", role="admin", apps=("rnd", "crm"))
    assert client.post(url, json={"reason": ""}, headers=auth(admin)).status_code == 422
    r = client.post(url, json={"reason": REASON}, headers=auth(admin))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "open"
    rev = _revs(db, inq)[-1]
    assert rev.status == "accepted" and rev.responded_at is None and _req(db, inq).status == "accepted"
    assert db.query(AuditLog).filter(AuditLog.action == "admin_override_reopen").count() == 1
    # Open again: nothing to reopen.
    assert client.post(url, json={"reason": REASON}, headers=auth(admin)).status_code == 409
