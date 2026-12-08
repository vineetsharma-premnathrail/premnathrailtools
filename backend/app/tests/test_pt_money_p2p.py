"""PT-2026-12-08-1 (white-hat engagement, money modules) - Procurement: approvals, business logic and horizontal access.

Synthetic users and records only (in-memory SQLite, no server, no network). A test that demonstrates an open finding is
marked xfail(strict=True) with the finding id, so it flips loudly once the application is fixed.
"""
from datetime import date, datetime, timezone

import pytest

from app.core.config import settings
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest, ApprovalRequestStep
from app.modules.organization.models.branch import Branch
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.p2p.po_amendments import AMEND_KEY
from app.modules.store.models.item import StoreItem
from app.modules.store.models.location import StoreLocation
from app.modules.store.models.stock_balance import StoreStockBalance
from app.tests.p2p_po_helpers import upload_po_for_pr, post_upload_po, rfq_for_pr, upload_po_details
from app.tests.p2p_workflow_helpers import link_items, set_po_workflow, set_pr_workflow
from app.tests.test_p2p_requests import (  # noqa: F401 - _sqlite_number_series is an autouse fixture re-export
    BASE, _approve_pr, _create_payload, _create_pr, _purchaser, _requester, _sqlite_number_series, auth_header, make_user,
)

APPROVALS = "/api/v1/approvals"
POS = "/api/v1/p2p/purchase-orders"
GRN = "/api/v1/p2p/goods-receipts"


def _plain(db, email, grants=(), **cols):
    """A roles-era user (deny by default): only the grants given."""
    u = User(email=email, name=email.split("@")[0], role="user", is_active=True, assigned_apps=[],
             granular_permissions=list(grants), **cols)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _po_in_approval(client, db, tag):
    """Requester -> approved PR -> buyer uploads the Tally PO -> the PO waits for `approver`."""
    requester = _requester(db, f"pt.req.{tag}@premnathrail.com")
    pr = _create_pr(client, requester)
    _approve_pr(client, pr)
    buyer = _purchaser(db, f"pt.buyer.{tag}@premnathrail.com")
    approver = make_user(db, f"pt.poapp.{tag}@premnathrail.com", assigned_apps=("p2p",))
    set_po_workflow(db, [approver.id], buyer)
    po = upload_po_for_pr(client, db, pr["id"], buyer, tally_po_no=f"TALLY-{tag.upper()}")
    req = db.query(ApprovalRequest).filter(ApprovalRequest.entity_type == "p2p_purchase_order",
                                           ApprovalRequest.entity_id == po["id"]).one()
    return {"requester": requester, "pr": pr, "buyer": buyer, "approver": approver, "po": po, "req": req}


# -- Retest: status jumps and locked fields (old S-03) ------------------------------------------------------------

@pytest.mark.parametrize("body", [{"status": "po_approved"}, {"status": "approved"}, {"approver_id": 1}, {"plant_head_id": 1}])
def test_pt_p2p_pr_patch_cannot_jump_status_or_swap_approvers(client, db, body):
    requester = _requester(db, "pt.patch.req@premnathrail.com")
    pr = _create_pr(client, requester)
    buyer = _purchaser(db, "pt.patch.buyer@premnathrail.com")
    r = client.patch(f"{BASE}/{pr['id']}", json=body, headers=auth_header(buyer))
    assert r.status_code == 400, r.text
    assert db.get(P2PRequest, pr["id"]).status == "submitted"


@pytest.mark.parametrize("body", [{"status": "acknowledged"}, {"total_value": 1}, {"unit_price": 1}, {"vendor_id": 99}])
def test_pt_p2p_po_patch_cannot_change_status_or_money(client, db, body):
    w = _po_in_approval(client, db, "popatch")
    r = client.patch(f"{POS}/{w['po']['id']}", json=body, headers=auth_header(w["buyer"]))
    assert r.status_code == 400, r.text
    db.expire_all()
    assert db.get(P2PPurchaseOrder, w["po"]["id"]).status == "issued"


# -- Retest: self-approval, double approval, decide after cancel (old S-02 / S-25 / S-26) -------------------------

def test_pt_p2p_requester_cannot_approve_own_pr_even_when_named(client, db):
    requester = _requester(db, "pt.self.req@premnathrail.com")
    other = _requester(db, "pt.self.other@premnathrail.com")
    set_pr_workflow(db, [requester.id, other.id], requester, mode="any")
    r = client.post(BASE, json=link_items(db, _create_payload()), headers=auth_header(requester))
    assert r.status_code == 200, r.text
    pr_id = r.json()["id"]
    own = client.post(f"{BASE}/{pr_id}/approve", json={"comment": "self"}, headers=auth_header(requester))
    assert own.status_code == 403, own.text
    assert db.get(P2PRequest, pr_id).status == "submitted"


def test_pt_p2p_pr_cannot_be_approved_twice_or_after_cancel(client, db):
    requester = _requester(db, "pt.twice.req@premnathrail.com")
    pr = _create_pr(client, requester)
    first = next(iter(pr["_approvers"].values()))
    ok = client.post(f"{BASE}/{pr['id']}/approve", json={"comment": "ok"}, headers=auth_header(first))
    assert ok.status_code == 200, ok.text
    again = client.post(f"{BASE}/{pr['id']}/approve", json={"comment": "ok"}, headers=auth_header(first))
    assert again.status_code in (403, 409), again.text
    cancel = client.post(f"{BASE}/{pr['id']}/cancel", json={"reason": "not needed"}, headers=auth_header(requester))
    assert cancel.status_code == 200, cancel.text
    later = list(pr["_approvers"].values())[1]
    r = client.post(f"{BASE}/{pr['id']}/approve", json={"comment": "late"}, headers=auth_header(later))
    assert r.status_code == 409, r.text
    db.expire_all()
    assert db.get(P2PRequest, pr["id"]).status == "cancelled"


def test_pt_p2p_po_uploader_cannot_approve_own_po_and_double_approval_is_refused(client, db):
    w = _po_in_approval(client, db, "poself")
    url = f"{BASE}/{w['pr']['id']}/approve-po"
    own = client.post(url, json={"comment": "mine", "po_id": w["po"]["id"]}, headers=auth_header(w["buyer"]))
    assert own.status_code == 403, own.text
    ok = client.post(url, json={"comment": "checked", "po_id": w["po"]["id"]}, headers=auth_header(w["approver"]))
    assert ok.status_code == 200, ok.text
    again = client.post(f"{APPROVALS}/requests/{w['req'].id}/decide", json={"decision": "approve", "comment": "again"},
                        headers=auth_header(w["approver"]))
    assert again.status_code == 409, again.text


def test_pt_p2p_admin_cannot_approve_a_po_by_being_admin(client, db):
    w = _po_in_approval(client, db, "poadmin")
    admin = make_user(db, "pt.poadmin.admin@premnathrail.com", role="admin")
    r = client.post(f"{APPROVALS}/requests/{w['req'].id}/decide", json={"decision": "approve", "comment": "admin"},
                    headers=auth_header(admin))
    assert r.status_code == 403, r.text


def test_pt_p2p_upload_po_needs_the_create_grant(client, db):
    requester = _requester(db, "pt.upl.req@premnathrail.com")
    pr = _create_pr(client, requester)
    _approve_pr(client, pr)
    buyer = _purchaser(db, "pt.upl.buyer@premnathrail.com")
    rfq = rfq_for_pr(db, pr["id"], buyer.id)
    viewer = _plain(db, "pt.upl.viewer@premnathrail.com", ["p2p:purchase_orders:view", "p2p:rfq:view", "p2p:purchase_requisitions:view"])
    r = post_upload_po(client, viewer, rfq.id, upload_po_details(db, pr["id"]), "TALLY-NOPE")
    assert r.status_code == 403, r.text
    assert db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.p2p_request_id == pr["id"]).count() == 0


# -- Retest: horizontal reads of another user's requisition --------------------------------------------------------

@pytest.mark.parametrize("suffix", ["", "/audit"])
def test_pt_p2p_other_requester_cannot_read_pr_or_its_history(client, db, suffix):
    owner = _requester(db, "pt.idor.owner@premnathrail.com")
    other = _requester(db, "pt.idor.other@premnathrail.com")
    pr = _create_pr(client, owner, project_label="Secret project")
    r = client.get(f"{BASE}/{pr['id']}{suffix}", headers=auth_header(other))
    assert r.status_code in (403, 404), r.text
    assert "Secret project" not in r.text


def test_pt_p2p_po_out_of_scope_is_refused_by_id_and_by_po_route(client, db, monkeypatch):
    w = _po_in_approval(client, db, "poidor")
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    stranger = _plain(db, "pt.poidor.stranger@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_requisitions:view"])
    r = client.get(f"{POS}/{w['po']['id']}", headers=auth_header(stranger))
    assert r.status_code in (403, 404), r.text
    r = client.get(f"{BASE}/by-po/{w['po']['id']}", headers=auth_header(stranger))
    assert r.status_code in (403, 404), r.text
    r = client.get(f"{APPROVALS}/entity/p2p_purchase_order/{w['po']['id']}", headers=auth_header(stranger))
    assert r.status_code in (403, 404), r.text


# -- PT-MNY-01: a purchase editor rewrites someone else's PR and approves it ---------------------------------------

@pytest.mark.xfail(strict=True, reason="PT-MNY-01 a Procurement editor who rewrites another user's requisition (lines / "
                                       "quantities) and re-submits it can approve it: the resubmission names the original "
                                       "requester, and the editor is not excluded from approval")
def test_pt_p2p_editor_of_a_pr_cannot_approve_the_version_they_wrote(client, db):
    requester = _requester(db, "pt.edit.req@premnathrail.com")
    pr = _create_pr(client, requester)
    _approve_pr(client, pr)  # approved, no RFQ yet: still editable by Purchase
    head = _purchaser(db, "pt.edit.head@premnathrail.com")  # Purchase head: edits requisitions AND approves them
    set_pr_workflow(db, [head.id], head)
    body = link_items(db, _create_payload(items=[{"item_name": "Hydraulic Cylinder", "quantity": 500, "project_inhouse": "Project"}]))
    body["items"][0]["id"] = pr["items"][0]["id"]
    r = client.put(f"{BASE}/{pr['id']}", json=body, headers=auth_header(head))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "submitted" and r.json()["items"][0]["quantity"] == 500
    # Expected: whoever changed what is being approved is refused (four-eyes), like the requester is.
    own = client.post(f"{BASE}/{pr['id']}/approve", json={"comment": "fine"}, headers=auth_header(head))
    assert own.status_code == 403, own.text
    db.expire_all()
    assert db.get(P2PRequest, pr["id"]).status == "submitted"


# -- PT-MNY-02: a plant-scoped store keeper receives another plant's PO --------------------------------------------

@pytest.fixture
def two_plants(db, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "plant")
    a, b = Branch(name="Plant A", code="PTA"), Branch(name="Plant B", code="PTB")
    db.add_all([a, b])
    db.flush()
    store_a = StoreLocation(name="Store A", code="PT-SA", branch_id=a.id)
    store_b = StoreLocation(name="Store B", code="PT-SB", branch_id=b.id)
    item = StoreItem(item_code="PT-GRN-1", item_name="Brake shoe", uom="Nos", item_type="raw_material", status="active")
    db.add_all([store_a, store_b, item])
    db.flush()
    # A Tally-approved PO (no portal approval to wait for) shipping to Plant B's store.
    po = P2PPurchaseOrder(po_number="PO-PT-B-1", po_date=date.today(), status="issued", source="tally", vendor_name="Vendor B",
                          ship_to_location_id=store_b.id, store_release_required=False, total_value=10000.0)
    db.add(po)
    db.flush()
    line = P2PPurchaseOrderItem(purchase_order_id=po.id, item_name=item.item_name, store_item_id=item.id, quantity=10,
                                unit_price=1000.0, unit="Nos")
    db.add(line)
    keeper_a = _plain(db, "pt.keeper.a@premnathrail.com", ["store:grn:view", "store:grn:create"], branch_id=a.id)
    db.commit()
    return {"a": a, "b": b, "store_a": store_a, "store_b": store_b, "item": item, "po": po, "line": line, "keeper_a": keeper_a}


def test_pt_p2p_grn_picker_hides_another_plants_po(client, db, two_plants):
    t = two_plants
    r = client.get(f"{GRN}/pending-purchase-orders", headers=auth_header(t["keeper_a"]))
    assert r.status_code == 200, r.text
    assert t["po"].id not in {row["id"] for row in r.json()}


@pytest.mark.xfail(strict=True, reason="PT-MNY-02 POST /p2p/goods-receipts checks only the receiving store against the "
                                       "keeper's plant, not the PO: a plant-A keeper receives plant-B's PO by id into a "
                                       "plant-A store (PO quantity consumed, stock and 3-way-match basis created)")
def test_pt_p2p_store_keeper_cannot_receive_another_plants_po(client, db, two_plants):
    t = two_plants
    r = client.post(GRN, json={"purchase_order_id": t["po"].id, "store_location_id": t["store_a"].id,
                               "items": [{"po_item_id": t["line"].id, "received_quantity": 10, "quality_check": False}]},
                    headers=auth_header(t["keeper_a"]))
    assert r.status_code in (403, 404), r.text
    db.expire_all()
    bal = db.query(StoreStockBalance).filter_by(item_id=t["item"].id, location_id=t["store_a"].id).first()
    assert bal is None or not bal.on_hand_qty


# -- PT-MNY-04: approval history of a PO amendment is open to any Procurement viewer -------------------------------

@pytest.mark.xfail(strict=True, reason="PT-MNY-04 GET /approvals/entity/p2p_po_amendment/{id}: the amendment entity type is "
                                       "not registered for data scope, so any holder of a Procurement view grant reads its "
                                       "title, amount and approver comments")
def test_pt_p2p_po_amendment_approval_history_is_not_open_to_everyone(client, db, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    buyer = _purchaser(db, "pt.amend.buyer@premnathrail.com")
    approver = _purchaser(db, "pt.amend.approver@premnathrail.com")
    req = ApprovalRequest(workflow_key=AMEND_KEY, module_key="p2p", entity_type="p2p_po_amendment", entity_id=4242,
                          title="TALLY-777 amendment 1 - Secret Vendor Pvt Ltd", reference="TALLY-777 amendment 1",
                          amount=987654.0, context={}, requester_id=buyer.id, status="pending", current_sequence=1,
                          submitted_at=datetime.now(timezone.utc))
    req.steps.append(ApprovalRequestStep(sequence=1, stage_name="PO approvers", approval_mode="any", approver_id=approver.id,
                                         status="pending"))
    db.add(req)
    db.commit()
    stranger = _plain(db, "pt.amend.stranger@premnathrail.com", ["p2p:purchase_requisitions:view"])
    r = client.get(f"{APPROVALS}/entity/p2p_po_amendment/4242", headers=auth_header(stranger))
    assert r.status_code in (403, 404), r.text
    assert "987654" not in r.text and "Secret Vendor" not in r.text


# -- PT-MNY-05: a tab "Cancel" holder withdraws any PO's approval, outside their data scope ------------------------

@pytest.mark.xfail(strict=True, reason="PT-MNY-05 POST /approvals/requests/{id}/cancel lets any holder of the tab's Cancel "
                                       "action withdraw any pending approval, with no data-scope check on the document")
def test_pt_p2p_cancel_holder_cannot_withdraw_a_po_approval_outside_scope(client, db, monkeypatch):
    w = _po_in_approval(client, db, "pocancel")
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    stranger = _plain(db, "pt.pocancel.stranger@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:cancel"])
    # Control: the stranger cannot even open the PO.
    assert client.get(f"{POS}/{w['po']['id']}", headers=auth_header(stranger)).status_code in (403, 404)
    r = client.post(f"{APPROVALS}/requests/{w['req'].id}/cancel", json={"reason": "pt probe"}, headers=auth_header(stranger))
    assert r.status_code in (403, 404), r.text
    db.expire_all()
    assert db.get(ApprovalRequest, w["req"].id).status == "pending"
    assert db.get(P2PPurchaseOrder, w["po"]["id"]).status == "issued"


# -- Retest: a Procurement vendor editor cannot change where money is paid -----------------------------------------

def test_pt_p2p_procurement_vendor_editor_cannot_change_bank_details(client, db):
    from app.modules.accounts.models.vendor import Vendor

    v = Vendor(code="PT-BANK-V", name="PT Bank Vendor", status="active", gst_registration_type="unregistered",
               bank_name="Test Bank", bank_account_no="000011112222", ifsc_code="TEST0000001", account_holder_name="PT Bank Vendor")
    db.add(v)
    db.commit()
    editor = _plain(db, "pt.vendor.editor@premnathrail.com", ["p2p:vendors:view", "p2p:vendors:edit"])
    r = client.patch(f"/api/v1/p2p/vendors/{v.id}", json={"bank_account_no": "999999999999", "ifsc_code": "EVIL0000001",
                                                           "account_holder_name": "Someone Else"}, headers=auth_header(editor))
    assert r.status_code in (200, 400, 403, 422), r.text
    db.expire_all()
    v = db.get(Vendor, v.id)
    assert (v.bank_account_no, v.ifsc_code, v.account_holder_name) == ("000011112222", "TEST0000001", "PT Bank Vendor")



# -- Guard rail (lead stop condition): 403/500 logging and Idempotency-Key records open their OWN session, which would use
# DATABASE_URL from .env (the developer's local PostgreSQL). Point them at this test's in-memory DB and make any use of the
# configured database fail loudly.
@pytest.fixture(autouse=True)
def _pt_money_no_real_db(monkeypatch, db):
    from sqlalchemy.orm import sessionmaker

    import app.db.session as real_session
    from app.middleware import idempotency
    from app.modules.main.services import basis_log

    factory = sessionmaker(bind=db.get_bind(), autoflush=False)
    monkeypatch.setattr(basis_log, "SESSION_FACTORY", factory)
    monkeypatch.setattr(idempotency, "session_factory", factory)

    def no_real_db(*_a, **_k):
        raise RuntimeError("PT tests must not open the configured (real) database")

    monkeypatch.setattr(real_session, "SessionLocal", no_real_db)
    yield
