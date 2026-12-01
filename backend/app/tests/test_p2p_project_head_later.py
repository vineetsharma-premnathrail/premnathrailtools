"""Project Head added after the requisition was raised (2026-12-01).

Store requirement PRs may carry a Project Head; the requester (or Edit on Purchase Orders) can add
or change it later — e.g. a PO returned for the project manager's approval — but never while a PO
of the PR is waiting for approval, never to themselves / the requester, and not on other purposes."""
from datetime import date

from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.tests.test_idor_rnd_electrical import auth, make_user

URL = "/api/v1/p2p/requests/{}/project-head"


def _pr(db, requester, purpose="stock", status="po_raised", number="P2P-2026-9901"):
    pr = P2PRequest(p2p_number=number, category_code="ITM", request_date=date.today(), status=status, purpose=purpose,
                    requested_by_id=requester.id)
    db.add(pr)
    db.commit()
    return pr


def test_requester_adds_project_head_to_returned_po(client, db):
    req = make_user(db, "ph.req@premnathrail.com", apps=("p2p",), grants=["p2p:purchase_requisitions:view", "p2p:purchase_requisitions:create"])
    head = make_user(db, "ph.head@premnathrail.com", apps=("p2p",))
    pr = _pr(db, req)
    po = P2PPurchaseOrder(po_number="PO-PH-1", po_date=date.today(), status="issued", p2p_request_id=pr.id)
    db.add(po)
    db.commit()

    r = client.put(URL.format(pr.id), json={"project_head_id": head.id}, headers=auth(req))
    assert r.status_code == 409 and "waiting for approval" in r.json()["detail"]

    po.status = "draft"  # returned for changes
    db.commit()
    r = client.put(URL.format(pr.id), json={"project_head_id": req.id}, headers=auth(req))
    assert r.status_code == 422 and "can't be you" in r.json()["detail"]
    r = client.put(URL.format(pr.id), json={"project_head_id": head.id}, headers=auth(req))
    assert r.status_code == 200, r.text
    db.refresh(pr)
    assert pr.project_head_id == head.id and pr.project_head_name == head.name


def test_other_purpose_has_no_project_head(client, db):
    req = make_user(db, "ph2.req@premnathrail.com", apps=("p2p",), grants=["p2p:purchase_requisitions:view"])
    head = make_user(db, "ph2.head@premnathrail.com", apps=("p2p",))
    pr = _pr(db, req, purpose="department", number="P2P-2026-9902")
    r = client.put(URL.format(pr.id), json={"project_head_id": head.id}, headers=auth(req))
    assert r.status_code == 409 and "has no Project Head" in r.json()["detail"]
