"""Penetration test PT-2026-12-08-1, operations modules (CRM, R&D, Design, Electrical,
Hydraulic, Quality, Production, Projects, Service, Maintenance).

Synthetic fixture users and records only, in-memory SQLite, no server, no network.
Tests marked xfail(strict=True) demonstrate an open finding (PT-OPS-nn); they flip to a
failure ("XPASS strict") once the finding is fixed and must then become normal tests.
The others pin controls that held during the test (regression guards)."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app.auth.jwt_handler import PURPOSE_SHARE, create_access_token, create_document_share_token, sign_token
from app.core.record_ref import encode_ref
from app.modules.crm.models.document import CrmDocument
from app.modules.crm.models.inquiry import Inquiry
from app.modules.crm.models.organization import Organization, OrgContact
from app.modules.crm.models.stage_log import CrmStageLog
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.quality.models.ncr import QualityNcr

API = "/api/v1"


def _user(db, email, *, apps=None, grants=None, scopes=None, role="user"):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True)
    if apps is not None:
        u.assigned_apps = list(apps)
    if grants is not None:
        u.granular_permissions = list(grants)
    if scopes is not None:
        u.data_access_scopes = dict(scopes)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _h(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _see_all_change_own(module):
    """Role › Data access: sees every record of the module, may change only their own."""
    return {module: "organization", f"{module}:edit": "own"}


# ── PT-OPS-01  Edit scope not enforced in Quality / Production / Maintenance ──────────

def _ncr(db, owner):
    n = QualityNcr(ncr_number="NCR-PT-0001", source="manual", severity="minor", status="open", item_name="Brake shoe",
                   description="Burr on edge", ncr_date=date.today(), raised_by_id=owner.id)
    db.add(n)
    db.commit()
    db.refresh(n)
    return n


def test_quality_ncr_edit_scope_control_holds_for_own_record(client, db):
    """Positive control: the owner (own record) can edit; the API accepts the call shape."""
    owner = _user(db, "pt.q.owner@premnathrail.com", grants=["quality:*:*"], scopes=_see_all_change_own("quality"))
    ncr = _ncr(db, owner)
    r = client.patch(f"{API}/quality/ncr/{ncr.id}", json={"remarks": "own edit"}, headers=_h(owner))
    assert r.status_code == 200, r.text


@pytest.mark.xfail(strict=True, reason="PT-OPS-01 Quality NCR PATCH ignores the role's Edit scope (quality:edit)")
def test_quality_ncr_peer_outside_edit_scope_cannot_edit(client, db):
    owner = _user(db, "pt.q.owner2@premnathrail.com", grants=["quality:*:*"], scopes=_see_all_change_own("quality"))
    peer = _user(db, "pt.q.peer2@premnathrail.com", grants=["quality:*:*"], scopes=_see_all_change_own("quality"))
    ncr = _ncr(db, owner)
    assert client.get(f"{API}/quality/ncr/{ncr.id}", headers=_h(peer)).status_code == 200  # may SEE it
    r = client.patch(f"{API}/quality/ncr/{ncr.id}", json={"description": "Changed by a colleague"}, headers=_h(peer))
    assert r.status_code == 403, (r.status_code, r.text[:200])


@pytest.mark.xfail(strict=True, reason="PT-OPS-01 Maintenance work order PATCH ignores the role's Edit scope (maintenance:edit)")
def test_maintenance_work_order_peer_outside_edit_scope_cannot_edit(client, db):
    from app.tests.test_maintenance import create_asset, setup_plant
    branch, *_ = setup_plant(db)
    owner = _user(db, "pt.m.owner@premnathrail.com", apps=("maintenance",), scopes=_see_all_change_own("maintenance"))
    peer = _user(db, "pt.m.peer@premnathrail.com", apps=("maintenance",), scopes=_see_all_change_own("maintenance"))
    asset = create_asset(client, _h(owner), branch)
    wo = client.post(f"{API}/maintenance/work-orders", json={"asset_id": asset["id"], "title": "Replace bearing"}, headers=_h(owner))
    assert wo.status_code == 200, wo.text
    wid = wo.json()["id"]
    assert client.get(f"{API}/maintenance/work-orders/{wid}", headers=_h(peer)).status_code == 200  # may SEE it
    r = client.patch(f"{API}/maintenance/work-orders/{wid}", json={"title": "Changed by a colleague"}, headers=_h(peer))
    assert r.status_code == 403, (r.status_code, r.text[:200])


@pytest.mark.xfail(strict=True, reason="PT-OPS-01 Production work order PATCH ignores the role's Edit scope (production:edit)")
def test_production_work_order_peer_outside_edit_scope_cannot_edit(client, db, monkeypatch):
    from itertools import count
    seq = count(1)
    monkeypatch.setattr("app.modules.production.service.generate_stock_reservation_number", lambda db: f"RES-PT-{next(seq):04d}")
    from app.modules.store.models.item import StoreItem
    owner = _user(db, "pt.p.owner@premnathrail.com", apps=("production", "quality"), scopes=_see_all_change_own("production"))
    peer = _user(db, "pt.p.peer@premnathrail.com", apps=("production", "quality"), scopes=_see_all_change_own("production"))
    product = StoreItem(item_code="FG-PT-01", item_name="PT assembly", item_type="finished_good", uom="NOS", status="active")
    part = StoreItem(item_code="RM-PT-01", item_name="PT plate", item_type="raw_material", uom="KG", standard_cost=10.0, status="active")
    db.add_all([product, part])
    db.commit()
    h = _h(owner)
    bom = client.post(f"{API}/production/boms", json={"product_item_id": product.id, "base_quantity": 1,
                                                      "items": [{"component_item_id": part.id, "quantity": 1}]}, headers=h)
    assert bom.status_code == 200, bom.text
    assert client.post(f"{API}/production/boms/{bom.json()['id']}/activate", headers=h).status_code == 200
    wo = client.post(f"{API}/production/work-orders", json={"bom_id": bom.json()["id"], "quantity_planned": 1}, headers=h)
    assert wo.status_code == 200, wo.text
    wid = wo.json()["id"]
    assert client.get(f"{API}/production/work-orders/{wid}", headers=_h(peer)).status_code == 200  # may SEE it
    r = client.patch(f"{API}/production/work-orders/{wid}", json={"priority": "urgent"}, headers=_h(peer))
    assert r.status_code == 403, (r.status_code, r.text[:200])


# ── PT-OPS-02  Unset Edit scope = organization in E/H/D/R&D, while the app says Own + assigned ──

@pytest.mark.xfail(strict=True, reason="PT-OPS-02 unset Electrical Edit scope acts as 'organization' although /auth/me reports 'assigned'")
def test_unset_edit_scope_matches_what_the_app_reports(client, db):
    owner = _user(db, "pt.el.owner@premnathrail.com", apps=("electrical",), scopes={"electrical": "organization"})
    peer = _user(db, "pt.el.peer@premnathrail.com", apps=("electrical",), scopes={"electrical": "organization"})
    made = client.post(f"{API}/electrical/jobs", json={"title": "Panel wiring"}, headers=_h(owner))
    assert made.status_code == 200, made.text
    me = client.get(f"{API}/auth/me", headers=_h(peer))
    assert me.status_code == 200, me.text
    reported = (me.json().get("data_scopes") or {}).get("electrical:edit")
    assert reported == "assigned", reported  # what the Role editor and the screens are told
    # A job the peer neither created nor is assigned to is outside "Own + assigned".
    r = client.patch(f"{API}/electrical/jobs/{made.json()['id']}", json={"title": "Changed by a colleague"}, headers=_h(peer))
    assert r.status_code == 403, (r.status_code, r.text[:200])


# ── PT-OPS-03  Inquiry stage moves back through a status change without a reason ──────

def _inquiry(db, owner, **extra):
    org = Organization(name="PT Org", org_type="Customer", created_by_id=owner.id)
    db.add(org)
    db.flush()
    contact = OrgContact(org_id=org.id, name="SSE PT", created_at=datetime.now(timezone.utc))
    db.add(contact)
    db.flush()
    inq = Inquiry(universal_id="INQ-PT-0001", org_id=org.id, org_contact_id=contact.id, created_by_id=owner.id,
                  lead_source="Direct", product="RRV", **extra)
    db.add(inq)
    db.commit()
    db.refresh(inq)
    return inq


def test_inquiry_direct_stage_back_needs_a_reason(client, db):
    """Control that holds: the explicit stage field refuses a backward move without a reason."""
    bd = _user(db, "pt.crm.bd@premnathrail.com", grants=["crm:*:*"])
    inq = _inquiry(db, bd, status="Quotation Sent", current_stage="Quotation Sent")
    r = client.patch(f"{API}/crm/inquiries/{inq.id}", json={"current_stage": "Requirement Received"}, headers=_h(bd))
    assert r.status_code == 422 and "needs a reason" in r.json()["detail"]


@pytest.mark.xfail(strict=True, reason="PT-OPS-03 a status change moves the inquiry stage back with no reason recorded")
def test_inquiry_status_change_cannot_move_the_stage_back_without_a_reason(client, db):
    bd = _user(db, "pt.crm.bd2@premnathrail.com", grants=["crm:*:*"])
    inq = _inquiry(db, bd, status="Quotation Sent", current_stage="Quotation Sent")
    r = client.patch(f"{API}/crm/inquiries/{inq.id}", json={"status": "Lead"}, headers=_h(bd))
    db.expire_all()
    stage = db.get(Inquiry, inq.id).current_stage
    log = db.query(CrmStageLog).filter(CrmStageLog.related_id == inq.id).order_by(CrmStageLog.id.desc()).first()
    # Expected: 422 "needs a reason" (same rule as the stage field), stage unchanged.
    assert r.status_code == 422, (r.status_code, stage, log.stage if log else None, log.notes if log else None)
    assert stage == "Quotation Sent"


# ── PT-OPS-04  Service-request audit trail shows charges to users without the charges switch ──

@pytest.mark.xfail(strict=True, reason="PT-OPS-04 SR audit trail returns charge values to a user without Charges, costs & billing amounts")
def test_sr_audit_trail_hides_charges_without_the_charges_feature(client, db):
    from app.modules.erp.models.service_request import ServiceRequest
    from app.tests.test_cov_erp_service_requests import make_project
    admin = _user(db, "pt.sr.admin@premnathrail.com", role="admin")
    viewer = _user(db, "pt.sr.viewer@premnathrail.com",
                   grants=["erp:service_requests:view", "erp:service_requests.audit_trail:view"])
    project = make_project(db, "PEW-PT-01", lifecycle_stage="dispatched")
    sr = ServiceRequest(request_number="SR-PT-0001", project_id=project.id, issue_title="Hydraulic leak",
                        service_type="repair_breakdown", status="open", created_by_id=admin.id, service_cost=0.0)
    db.add(sr)
    db.commit()
    # The row the SR edit route writes for a changed charge (service_requests.py update loop).
    db.add(AuditLog(entity_type="service_request", entity_id=sr.id, action="field_updated", field_name="Service cost",
                    old_value="0.0", new_value="48500.0", performed_by_id=admin.id,
                    summary="pt.sr.admin changed Service cost from '0.0' to '48500.0'."))
    db.commit()
    got = client.get(f"{API}/erp/service-requests/{sr.id}", headers=_h(viewer))
    assert got.status_code == 200, got.text
    assert got.json().get("service_cost") is None, "precondition: the viewer has no charges switch"
    audit = client.get(f"{API}/erp/service-requests/{sr.id}/audit", headers=_h(viewer))
    assert audit.status_code == 200, audit.text
    assert "48500" not in audit.text, audit.text[:400]


@pytest.mark.xfail(strict=True, reason="PT-OPS-04 SR edit writes charges into the audit trail and the trail returns them unmasked")
def test_sr_edit_of_a_charge_does_not_leak_through_the_audit_trail(client, db):
    from app.tests.test_cov_erp_service_requests import make_project, new_sr
    admin = _user(db, "pt.sr.admin2@premnathrail.com", role="admin")
    viewer = _user(db, "pt.sr.viewer2@premnathrail.com",
                   grants=["erp:service_requests:view", "erp:service_requests.audit_trail:view"])
    project = make_project(db, "PEW-PT-02", lifecycle_stage="dispatched")
    sr = new_sr(client, admin, project)
    r = client.patch(f"{API}/erp/service-requests/{sr['id']}", json={"service_cost": 48500}, headers=_h(admin))
    assert r.status_code == 200, r.text
    assert client.get(f"{API}/erp/service-requests/{sr['id']}", headers=_h(viewer)).json().get("service_cost") is None
    audit = client.get(f"{API}/erp/service-requests/{sr['id']}/audit", headers=_h(viewer))
    assert audit.status_code == 200, audit.text
    assert "48500" not in audit.text, audit.text[:400]


# ── A5  Signed links: CRM shared-content tokens and /refs ────────────────────────────

@pytest.fixture
def two_docs(db, monkeypatch):
    from app.core.config import settings
    from app.modules.crm.routes import documents as doc_routes
    owner = _user(db, "pt.share.owner@premnathrail.com", grants=["crm:*:*"])
    org = Organization(name="PT Share Org", created_by_id=owner.id)
    db.add(org)
    db.flush()
    a = CrmDocument(related_module="organization", related_id=org.id, folder_type="general", file_name="a.pdf",
                    file_path="x/a.pdf", sharepoint_path="x/a.pdf", org_id=org.id, created_by_id=owner.id)
    b = CrmDocument(related_module="organization", related_id=org.id, folder_type="general", file_name="b.pdf",
                    file_path="x/b.pdf", sharepoint_path="x/b.pdf", org_id=org.id, created_by_id=owner.id)
    db.add_all([a, b])
    db.commit()
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "pt-site")

    async def fake_download(site, path):
        return b"%PDF-1.4 synthetic " + path.encode(), "application/pdf"
    monkeypatch.setattr(doc_routes, "download_file_content", fake_download)
    return a, b


def test_share_link_opens_only_its_own_document(client, db, two_docs):
    a, b = two_docs
    tok = create_document_share_token("crm_document", a.id)
    ok = client.get(f"{API}/crm/documents/{a.id}/shared-content", params={"token": tok})
    assert ok.status_code == 200 and b"x/a.pdf" in ok.content
    # Same token, neighbouring id.
    assert client.get(f"{API}/crm/documents/{b.id}/shared-content", params={"token": tok}).status_code == 403


@pytest.mark.xfail(strict=True, reason="PT-OPS-05 middleware overwrites the share route's Referrer-Policy: no-referrer")
def test_share_link_response_keeps_no_referrer(client, db, two_docs):
    a, _b = two_docs
    tok = create_document_share_token("crm_document", a.id)
    ok = client.get(f"{API}/crm/documents/{a.id}/shared-content", params={"token": tok})
    assert ok.status_code == 200
    assert ok.headers.get("referrer-policy") == "no-referrer", ok.headers.get("referrer-policy")


def test_share_link_refuses_altered_expired_and_wrong_purpose_tokens(client, db, two_docs):
    a, _b = two_docs
    tok = create_document_share_token("crm_document", a.id)
    altered = tok[:-2] + ("AA" if not tok.endswith("AA") else "BB")
    expired = sign_token(PURPOSE_SHARE, {"purpose": "doc_share", "doc_type": "crm_document", "doc_id": a.id},
                         expires=timedelta(seconds=-5))
    other_type = create_document_share_token("rnd_document", a.id)
    session = create_access_token({"sub": "1", "email": "x@premnathrail.com", "role": "admin"})
    for bad in (altered, expired, other_type, session, "", "junk"):
        r = client.get(f"{API}/crm/documents/{a.id}/shared-content", params={"token": bad})
        assert r.status_code in (403, 422), (bad[:12], r.status_code)
        assert b"%PDF" not in r.content


def test_share_link_of_a_deleted_document_is_dead(client, db, two_docs):
    a, _b = two_docs
    tok = create_document_share_token("crm_document", a.id)
    a.is_deleted = True
    db.commit()
    assert client.get(f"{API}/crm/documents/{a.id}/shared-content", params={"token": tok}).status_code == 404


def test_record_refs_reject_tampering_and_need_a_session(client, db):
    u = _user(db, "pt.ref.user@premnathrail.com", grants=["crm:*:*"])
    ref = encode_ref(41)
    assert client.get(f"{API}/refs/{ref}").status_code in (401, 403)
    assert client.get(f"{API}/refs/{ref}", headers=_h(u)).json() == {"id": 41}
    flipped = ref[:-1] + ("A" if ref[-1] != "A" else "B")
    for bad in (flipped, ref[:-1], ref + "A", "1" * 19, "../../etc/passwd", "41"):
        r = client.get(f"{API}/refs/{bad}", headers=_h(u))
        assert r.status_code in (404, 422), (bad, r.status_code)


def test_a_valid_ref_is_not_authorization(client, db):
    """A signed ref to another user's inquiry resolves (refs are not access), but the record API
    still refuses a user whose CRM scope is Own."""
    owner = _user(db, "pt.ref.owner@premnathrail.com", grants=["crm:*:*"])
    outsider = _user(db, "pt.ref.out@premnathrail.com", grants=["crm:*:*"], scopes={"crm": "own"})
    inq = _inquiry(db, owner, status="Lead", current_stage="Requirement Received")
    rid = client.get(f"{API}/refs/{encode_ref(inq.id)}", headers=_h(outsider)).json()["id"]
    r = client.get(f"{API}/crm/inquiries/{rid}", headers=_h(outsider))
    assert r.status_code in (403, 404), r.status_code
    assert "INQ-PT-0001" not in r.text
    # Neighbouring / stale ids give no record data either.
    for probe in (rid + 1, rid + 1000):
        rr = client.get(f"{API}/crm/inquiries/{probe}", headers=_h(outsider))
        assert rr.status_code in (403, 404) and "INQ-PT" not in rr.text


# ── A4  Horizontal IDOR samples that held ────────────────────────────────────────────

def test_quality_ncr_own_scope_user_cannot_read_or_delete_a_colleagues_ncr(client, db):
    owner = _user(db, "pt.q.o3@premnathrail.com", grants=["quality:*:*"])
    narrow = _user(db, "pt.q.n3@premnathrail.com", grants=["quality:*:*"], scopes={"quality": "own"})
    ncr = _ncr(db, owner)
    for method, path in (("GET", f"/quality/ncr/{ncr.id}"), ("PATCH", f"/quality/ncr/{ncr.id}"),
                         ("DELETE", f"/quality/ncr/{ncr.id}"), ("GET", f"/quality/records/ncr/{ncr.id}/deviation-approval.pdf")):
        r = client.request(method, f"{API}{path}", json={"remarks": "x"} if method == "PATCH" else None, headers=_h(narrow))
        assert r.status_code in (403, 404), (method, path, r.status_code)
        assert "NCR-PT-0001" not in r.text or "outside" in r.text


def test_crm_inquiry_document_needs_scope_on_the_inquiry(client, db, two_docs):
    """Organization files are shared customer master (owner 2026-10-27: every CRM user sees them);
    an inquiry's file follows the inquiry's data scope."""
    owner = db.query(User).filter(User.email == "pt.share.owner@premnathrail.com").one()
    inq = _inquiry(db, owner, status="Lead", current_stage="Requirement Received")
    doc = CrmDocument(related_module="inquiry", related_id=inq.id, folder_type="quotation", file_name="q.pdf",
                      file_path="x/q.pdf", sharepoint_path="x/q.pdf", org_id=inq.org_id, created_by_id=owner.id)
    db.add(doc)
    db.commit()
    outsider = _user(db, "pt.share.out@premnathrail.com", grants=["crm:*:*"], scopes={"crm": "own"})
    no_crm = _user(db, "pt.share.nocrm@premnathrail.com", grants=["quality:ncr:view"])
    assert client.get(f"{API}/crm/documents/{doc.id}/content", headers=_h(owner)).status_code == 200
    for u in (outsider, no_crm):
        for path in (f"/crm/documents/{doc.id}/content", f"/crm/documents/{doc.id}/download-url"):
            r = client.get(f"{API}{path}", headers=_h(u))
            assert r.status_code in (403, 404), (u.email, path, r.status_code)
            assert b"%PDF" not in r.content
    assert client.delete(f"{API}/crm/documents/{doc.id}", headers=_h(outsider)).status_code in (403, 404)
    r = client.get(f"{API}/crm/documents", params={"related_module": "inquiry", "related_id": inq.id}, headers=_h(outsider))
    assert r.status_code in (403, 404) and "q.pdf" not in r.text
