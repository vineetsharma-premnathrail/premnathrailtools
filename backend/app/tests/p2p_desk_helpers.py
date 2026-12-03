"""Test helpers of the RFQ copy / Send to Accounts / PO desk / reopen tests (2026-11-26).

`world(...)` builds an approved requisition with two lines, a buyer, an RFQ made through the API (so it has a stage), one
vendor's quote on both lines, the awards, the PO desk users (setting + role ticks) and the PO approval workflow. The new routers
are included into the test app here when main.py does not include them yet (the guard keeps a later include from doubling)."""
import contextlib
import json
import types
from unittest import mock

from app.core.config import settings
from app.main import app
from app.modules.accounts.models.vendor import Vendor
from app.modules.accounts.models.vendor_document import VendorDocument
from app.modules.main.models.user import User
from app.modules.p2p import po_desk as po_desk_service
from app.modules.p2p import rfq_handoff as rfq_handoff_service
from app.modules.p2p.default_access import PO_DESK
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.routes import po_desk as po_desk_routes
from app.modules.p2p.routes import rfq_handoff as rfq_handoff_routes
from app.tests.p2p_po_helpers import PDF, make_ship_to, sharepoint_stub
from app.tests.p2p_workflow_helpers import master_item, set_po_workflow
from app.tests.test_p2p_requests import _approve_pr, _create_pr, _purchaser, _requester, auth_header, make_user

RFQS = "/api/v1/p2p/rfqs"
DESK = "/api/v1/p2p/po-desk"
TERMS = "/api/v1/p2p/purchase-orders"
EPS = 1e-6


def ensure_routers() -> None:
    paths = {getattr(r, "path", "") for r in app.routes}
    for module, probe in ((rfq_handoff_routes, "/api/v1/p2p/rfqs/{rfq_id}/back-to-quotes"), (po_desk_routes, "/api/v1/p2p/po-desk/queue")):
        if probe not in paths:
            app.include_router(module.router, prefix="/api/v1")


ensure_routers()


def h(user):
    return auth_header(user)


def desk_user(db, email, extra=(), scope=None):
    """A PO desk user: the ticks of the seeded 'PO Desk (Accounts)' role, real roles behaviour (no legacy apps)."""
    u = User(email=email, name=email.split("@")[0], role="user", is_active=True, assigned_apps=[],
             granular_permissions=[*PO_DESK, *extra])
    if scope:
        u.data_access_scopes = scope
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def plain_user(db, email, grants=()):
    u = User(email=email, name=email.split("@")[0], role="user", is_active=True, assigned_apps=[], granular_permissions=list(grants))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def set_desk_users(db, users):
    """Exactly these people are the Accounts users: the tick "Accounts: make the PO" (owner, 2026-12-03 - Role & Permissions,
    no longer a Procurement setting). Given here as a personal extra; taken off everyone else."""
    from app.modules.main.models.user import User
    from app.modules.p2p.rfq_handoff import ACCOUNTS_DESK_GRANT
    wanted = {u.id for u in users}
    for u in db.query(User).all():
        grants = list(u.granular_permissions or [])
        has = ACCOUNTS_DESK_GRANT in grants
        if u.id in wanted and not has:
            u.granular_permissions = grants + [ACCOUNTS_DESK_GRANT]
        elif u.id not in wanted and has:
            u.granular_permissions = [g for g in grants if g != ACCOUNTS_DESK_GRANT]
        else:
            continue
        if hasattr(u, "invalidate_permissions"):
            u.invalidate_permissions()
    db.commit()


_GST_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def valid_gstin(seed: int = 1) -> str:
    """A GSTIN that passes the format, state-code and check-digit tests (Delhi, PAN-shaped body)."""
    base = f"07AAAPL{seed % 10000:04d}A1Z"
    total = 0
    for i, ch in enumerate(base):
        product = _GST_CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return base + _GST_CHARS[(36 - total % 36) % 36]


def vendor(db, code, name, gst="regular", email="v@vendor.test"):
    v = Vendor(code=code, name=name, status="active", gst_registration_type=gst, gstin=None if gst != "regular" else valid_gstin(sum(map(ord, code))),
               contact_email=email)
    db.add(v)
    db.commit()
    return v


def vendor_doc(db, vendor_id, doc_type="gst_certificate", name="gst.pdf", size=1000):
    d = VendorDocument(vendor_id=vendor_id, doc_type=doc_type, file_name=name, sharepoint_path=f"vendors/{vendor_id}/{name}", file_size=size,
                       mime_type="application/pdf")
    db.add(d)
    db.commit()
    return d


@contextlib.contextmanager
def mail_stub(fail_for=()):
    """Mail to the PO desk answered in memory; `.sent` lists every call, `.downloads` every SharePoint read."""
    calls = types.SimpleNamespace(sent=[], downloads=[])

    async def fake_mail(sender, subject, html, to_email, to_name, extra_attachments=None, sender_name="", reply_to=None):
        calls.sent.append({"from": sender, "to": to_email, "subject": subject, "html": html, "attachments": extra_attachments, "reply_to": reply_to})
        return (False, "Graph error 550: mailbox unavailable") if to_email in fail_for else (True, "")

    async def fake_download(_site, path):
        calls.downloads.append(path)
        return PDF, "application/pdf"

    with contextlib.ExitStack() as stack:
        stack.enter_context(mock.patch.object(rfq_handoff_service, "_send_graph_mail", fake_mail))
        stack.enter_context(mock.patch.object(rfq_handoff_service, "download_file_content", fake_download))
        stack.enter_context(mock.patch.object(po_desk_routes, "download_file_content", fake_download))
        stack.enter_context(mock.patch.object(settings, "SHAREPOINT_SITE_ID", "site"))
        yield calls


def world(client, db, tag="a", gst="unregistered", seed_docs=True, two_vendors=False):
    """Requisition (2 lines) -> RFQ made through the API (stage 'selection', locked) -> vendor V1 quoted both lines and is awarded
    both. Desk users d1 / d2 are set and approve nothing; `approver` approves the PO. Returns a dict."""
    items = [master_item(db, f"Desk bolt {tag} {n}", code=f"DK{tag.upper()}{n}", uom="Nos") for n in (1, 2)]
    requester = _requester(db, f"desk.req.{tag}@premnathrail.com")
    pr = _create_pr(client, requester, items=[{"store_item_id": items[0].id, "quantity": 10, "project_inhouse": "Project"},
                                              {"store_item_id": items[1].id, "quantity": 4, "project_inhouse": "Project"}])
    _approve_pr(client, pr)
    buyer = _purchaser(db, f"desk.buyer.{tag}@premnathrail.com")
    head = make_user(db, f"desk.head.{tag}@premnathrail.com", role="admin")
    approver = make_user(db, f"desk.poapprover.{tag}@premnathrail.com", assigned_apps=("p2p",))
    set_po_workflow(db, [approver.id], head)
    row = db.get(P2PRequest, pr["id"])
    lines = sorted(row.items, key=lambda i: i.id)
    for it in lines:
        it.fulfillment_status = "sent_to_procurement"
        it.buyer_id = buyer.id
    db.commit()
    d1, d2 = desk_user(db, f"desk.one.{tag}@premnathrail.com"), desk_user(db, f"desk.two.{tag}@premnathrail.com")
    set_desk_users(db, [d1, d2])
    rfq = client.post(RFQS, json={"p2p_request_id": pr["id"]}, headers=h(buyer))
    assert rfq.status_code == 200, rfq.text
    rfq = rfq.json()
    assert rfq["stage"] == "selection" and rfq["stage_label"] == "Vendor selection"
    obj = db.get(RFQ, rfq["id"])
    obj.status = "locked"
    obj.payment_terms, obj.delivery_lead_time, obj.late_delivery_clause = "Net 45 days", "3 weeks", "0.5% per week"
    db.commit()
    v1 = vendor(db, f"V-DK{tag.upper()}1", f"Alpha Desk {tag}", gst=gst)
    quote = client.post(f"{RFQS}/{rfq['id']}/line-quotations", headers=h(buyer), json={"vendor_id": v1.id, "items": [
        {"pr_item_id": lines[0].id, "unit_price": 100, "gst_rate": 18}, {"pr_item_id": lines[1].id, "unit_price": 50, "gst_rate": 18}]})
    assert quote.status_code == 200, quote.text
    quote = quote.json()
    out = {"pr": pr, "pr_id": pr["id"], "rfq_id": rfq["id"], "buyer": buyer, "head": head, "approver": approver, "d1": d1, "d2": d2,
           "requester": requester, "v1": v1, "q1": quote, "l1": lines[0].id, "l2": lines[1].id}
    aw = [{"pr_item_id": lines[0].id, "vendor_quotation_item_id": next(i["id"] for i in quote["items"] if i["pr_item_id"] == lines[0].id)},
          {"pr_item_id": lines[1].id, "vendor_quotation_item_id": next(i["id"] for i in quote["items"] if i["pr_item_id"] == lines[1].id)}]
    r = client.post(f"{RFQS}/{rfq['id']}/awards", json={"awards": aw}, headers=h(buyer))
    assert r.status_code == 200, r.text
    if seed_docs:
        out["docs"] = [vendor_doc(db, v1.id, "gst_certificate", "gst.pdf"), vendor_doc(db, v1.id, "cancelled_cheque", "cheque.pdf")]
    return out


_DEFAULT_DUE = object()


def send(client, w, docs=None, vendor_quotation_id=None, who=None, note=None, delivery_days=_DEFAULT_DUE):
    """docs=None: the vendor's bank proof (what an unregistered new vendor needs); pass docs=[] for none.
    delivery_days: the buyer's "Delivery (days after PO)" (default 7; pass None to leave it out)."""
    if docs is None:
        docs = w["docs"][1:2] if w.get("docs") else []
    if delivery_days is _DEFAULT_DUE:
        delivery_days = 7
    vendor = {"vendor_quotation_id": vendor_quotation_id or w["q1"]["id"], "document_ids": [d.id for d in docs]}
    if delivery_days is not None:
        vendor["delivery_days"] = delivery_days
    body = {"vendors": [vendor], "note": note}
    return client.post(f"{RFQS}/{w['rfq_id']}/send-to-accounts", json=body, headers=h(who or w["buyer"]))


def desk_details(db, w, **extra):
    body = {"ship_to_location_id": make_ship_to(db).id,
            "lines": [{"pr_item_id": w["l1"], "unit_price": 100, "tax_rate": 18}, {"pr_item_id": w["l2"], "unit_price": 50, "tax_rate": 18}]}
    body.update(extra)
    return body


def check_papers(client, handoff_id, who, note=None):
    """A PO desk user confirms a new vendor's papers (KYC) - the desk upload is refused until this is done."""
    return client.post(f"{DESK}/handoffs/{handoff_id}/papers-checked", json={"note": note}, headers=h(who))


def submit_terms(client, w, po_id, who=None, fields=None, sections=None):
    """The buyer's 'Add terms pages' > Save (2026-12-02): stores the terms and sends the PO Accounts uploaded for approval."""
    body = {}
    if fields is not None:
        body["fields"] = fields
    if sections is not None:
        body["sections"] = sections

    async def fake_download(_site, _path):  # the Tally PDF is fingerprinted at Save
        return PDF, "application/pdf"

    from app.modules.p2p.routes import po_terms as po_terms_routes
    with mock.patch.object(po_terms_routes, "download_file_content", fake_download), mock.patch.object(settings, "SHAREPOINT_SITE_ID", "site"):
        return client.post(f"{TERMS}/{po_id}/terms/submit", json=body, headers=h(who or w["buyer"]))


def desk_upload(client, db, handoff_id, who, w, tally="TALLY-DK-1", papers=True, terms=True, **extra):
    """Upload the Tally PO as `who`. papers=True first records the 'Papers checked' step as the OTHER desk user (a new vendor needs it).
    Since 2026-12-02 the uploaded PO waits for its buyer; terms=True (default) then plays the buyer's 'Add terms pages' > Save so the PO is
    in approval as before (pass terms=False to test the waiting state). The returned response is the upload's."""
    if papers:
        checker = w["d2"] if who.id == w["d1"].id else w["d1"]
        check_papers(client, handoff_id, checker)  # 409 when already checked / not a new vendor: fine
    with sharepoint_stub() as calls:
        desk_upload.calls = calls
        r = client.post(f"{DESK}/handoffs/{handoff_id}/upload-po", data={"tally_po_no": tally, "details": json.dumps(desk_details(db, w, **extra))},
                        files={"file": ("tally.pdf", PDF, "application/pdf")}, headers=h(who))
    if terms and r.status_code == 200:
        t = submit_terms(client, w, r.json()["id"])
        assert t.status_code == 200, t.text
    return r


def approve_po(client, w, po_id):
    r = client.post(f"/api/v1/p2p/requests/{w['pr_id']}/approve-po", json={"comment": "ok", "po_id": po_id}, headers=h(w["approver"]))
    assert r.status_code == 200, r.text
    return r


__all__ = ["check_papers", "valid_gstin", "world", "send", "desk_upload", "submit_terms", "approve_po", "TERMS", "mail_stub", "desk_user", "plain_user", "vendor_doc", "set_desk_users",
           "RFQS", "DESK", "h", "po_desk_service", "json"]
