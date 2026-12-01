"""Security review 2026-11-25, Phase 5 (every gate locked) - the nine Procurement KNOWN-GAP findings and the export header guard.

  RFQ invites list        each vendor's quoted_price is blank without the Prices switch (status stays visible to every RFQ reader)
  Quote files list        needs Procurement > R.F.Q > Vendor quotations 'View'
  Split proposal          unit_price / total_value blank without Purchase Orders > Prices & rates
  Issue from stock        the Store location must be inside the issuer's Store data scope
  Assign buyer / Send to procurement / Close requisition
                          need the requisition inside the caller's Procurement Edit scope (Purchase desk, own, or - for one line -
                          the line's buyer); an inactive user cannot be made buyer
  Vendors for-item / catalog
                          item rates are kept only for View + Prices on Vendors / RFQ / Purchase Orders (fail-closed for a lookup caller)
  xlsx export             a header cell that starts with = + - @ is stored as text, like the body cells
"""
from datetime import date
from io import BytesIO

import pytest
from openpyxl import load_workbook

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.core.permission_registry import PURCHASE_DESK_GRANT
from app.modules.accounts.models.vendor import Vendor
from app.modules.accounts.models.vendor_catalog_item import VendorCatalogItem
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.p2p_request_approval import P2PRequestApproval
from app.modules.p2p.models.p2p_request_item import P2PRequestItem
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_attachment import RFQAttachment
from app.modules.p2p.models.rfq_invite import RFQVendorInvite
from app.modules.p2p.models.rfq_item import RFQItem
from app.modules.p2p.models.vendor_quotation import VendorQuotation, VendorQuotationItem
from app.modules.store.models.item import StoreItem
from app.modules.store.models.location import StoreLocation

API = "/api/v1/p2p"


def _hdr(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _user(db, email, grants=(), role="user", **cols):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, granular_permissions=list(grants), **cols)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


# Procurement grants. A tab's Prices switch inherits its View until the role names another feature, so "without
# prices" is a role that names a different feature of the tab but not prices.
_PR_EDIT = ["p2p:purchase_requisitions:view", "p2p:purchase_requisitions:edit", "p2p:purchase_requisitions.buyer:edit",
            "p2p:purchase_requisitions.fulfilment:view", "p2p:purchase_requisitions.fulfilment:edit",
            "p2p:purchase_requisitions.fulfilment:create", "p2p:purchase_requisitions.close:edit"]
_DESK = _PR_EDIT + [PURCHASE_DESK_GRANT]


@pytest.fixture
def world(db, monkeypatch):
    monkeypatch.setattr("app.modules.p2p.service._lock_number_series", lambda db, prefix: None)
    item = StoreItem(item_code="P5G-01", item_name="Hydraulic hose", uom="Nos", item_type="raw_material")
    vendor = Vendor(code="V-P5G", name="Gap Vendor", status="active", contact_email="gap@vendor.test")
    requester = _user(db, "p5g.requester@premnathrail.com", ["p2p:purchase_requisitions:view"])
    buyer = _user(db, "p5g.buyer@premnathrail.com", _PR_EDIT)
    db.add_all([item, vendor])
    db.commit()
    pr = P2PRequest(p2p_number="P2P-2026-9001", category_code="RAW", request_date=date.today(), status="approved",
                    requested_by_id=requester.id, project_label="Phase 5")
    db.add(pr)
    db.flush()
    line = P2PRequestItem(p2p_request_id=pr.id, item_name=item.item_name, store_item_id=item.id, quantity=5, unit="Nos",
                          fulfillment_status="pending", buyer_id=buyer.id)
    db.add(line)
    db.flush()
    rfq = RFQ(rfq_number="RFQ-P5G-1", p2p_request_id=pr.id, status="locked")  # no owner: any holder of the tab grant may read it
    db.add(rfq)
    db.flush()
    db.add(RFQItem(rfq_id=rfq.id, pr_item_id=line.id, quantity=5))
    vq = VendorQuotation(rfq_id=rfq.id, p2p_request_id=pr.id, vendor_id=vendor.id, vendor_name=vendor.name, quoted_price=12345.0)
    db.add(vq)
    db.flush()
    db.add(VendorQuotationItem(vendor_quotation_id=vq.id, pr_item_id=line.id, store_item_id=item.id, quantity=5, unit_price=2469.0,
                               is_awarded=True, awarded_qty=5.0))
    db.add(RFQVendorInvite(rfq_id=rfq.id, vendor_id=vendor.id, vendor_name=vendor.name, email=vendor.contact_email, email_status="sent"))
    db.add(RFQAttachment(rfq_id=rfq.id, vendor_quotation_id=vq.id, vendor_tier="Q", vendor_name=vendor.name, vendor_id=vendor.id,
                         filename="quote.pdf"))
    db.add(P2PPurchaseOrder(po_number="PO-P5G-1", po_date=date.today(), status="draft", p2p_request_id=pr.id, rfq_id=rfq.id,
                            vendor_id=vendor.id, vendor_name=vendor.name, total_value=98765.0))
    db.add(VendorCatalogItem(vendor_id=vendor.id, item_name="Hydraulic hose", store_item_id=item.id, unit_price=777.0, is_active=True))
    db.commit()
    return {"item": item, "vendor": vendor, "pr": pr, "line": line, "rfq": rfq, "vq": vq, "requester": requester, "buyer": buyer}


# -- 1. RFQ invites list ------------------------------------------------------

_RFQ_NO_PRICES = ["p2p:rfq.vendor_quotes:view"]
_RFQ_PRICES = ["p2p:rfq.vendor_quotes:view", "p2p:rfq.prices:view"]


def test_invites_list_stays_open_to_an_rfq_viewer_without_vendor_quotations(client, db, world):
    """CC readers / RFQ viewers still see the invite status; only the quoted price is withheld."""
    u = _user(db, "p5g.inv.none@premnathrail.com", ["p2p:rfq.comparison:view"])
    r = client.get(f"{API}/rfqs/{world['rfq'].id}/invites", headers=_hdr(u))
    assert r.status_code == 200, r.text
    assert r.json()["invites"][0]["quote_status"] == "quoted" and r.json()["invites"][0]["quoted_price"] is None


def test_invites_list_blanks_quoted_price_without_the_prices_switch(client, db, world):
    u = _user(db, "p5g.inv.noprice@premnathrail.com", _RFQ_NO_PRICES)
    r = client.get(f"{API}/rfqs/{world['rfq'].id}/invites", headers=_hdr(u))
    assert r.status_code == 200, r.text
    rows = r.json()["invites"]
    assert len(rows) == 1 and rows[0]["quote_status"] == "quoted" and rows[0]["quoted_price"] is None
    assert "12345" not in r.text


def test_invites_list_shows_quoted_price_with_the_prices_switch(client, db, world):
    u = _user(db, "p5g.inv.price@premnathrail.com", _RFQ_PRICES)
    r = client.get(f"{API}/rfqs/{world['rfq'].id}/invites", headers=_hdr(u))
    assert r.status_code == 200, r.text
    assert r.json()["invites"][0]["quoted_price"] == 12345.0


# -- 7. Quote files list ------------------------------------------------------

def test_quote_files_list_needs_vendor_quotations_view(client, db, world):
    url = f"{API}/rfqs/{world['rfq'].id}/line-quotations/{world['vq'].id}/files"
    refused = _user(db, "p5g.files.none@premnathrail.com", ["p2p:rfq.comparison:view"])
    r = client.get(url, headers=_hdr(refused))
    assert r.status_code == 403 and "Vendor quotations" in r.json()["detail"], r.text
    allowed = _user(db, "p5g.files.ok@premnathrail.com", _RFQ_NO_PRICES)
    ok = client.get(url, headers=_hdr(allowed))
    assert ok.status_code == 200, ok.text
    assert [f["filename"] for f in ok.json()] == ["quote.pdf"]


# -- 2. Split proposal --------------------------------------------------------

_PO_NO_PRICES = ["p2p:purchase_orders.delivery_costs:view"]
_PO_PRICES = ["p2p:purchase_orders.delivery_costs:view", "p2p:purchase_orders.prices:view"]


def test_split_proposal_blanks_prices_without_the_po_prices_switch(client, db, world):
    u = _user(db, "p5g.split.noprice@premnathrail.com", _PO_NO_PRICES)
    r = client.get(f"{API}/rfqs/{world['rfq'].id}/split-proposal", headers=_hdr(u))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["groups"] and body["existing_pos"], body
    assert body["groups"][0]["lines"][0]["unit_price"] is None
    assert body["existing_pos"][0]["total_value"] is None
    assert "2469" not in r.text and "98765" not in r.text


def test_split_proposal_shows_prices_with_the_po_prices_switch(client, db, world):
    u = _user(db, "p5g.split.price@premnathrail.com", _PO_PRICES)
    r = client.get(f"{API}/rfqs/{world['rfq'].id}/split-proposal", headers=_hdr(u))
    assert r.status_code == 200, r.text
    assert r.json()["groups"][0]["lines"][0]["unit_price"] == 2469.0
    assert r.json()["existing_pos"][0]["total_value"] == 98765.0


def test_split_proposal_refused_without_po_view(client, db, world):
    u = _user(db, "p5g.split.none@premnathrail.com", ["p2p:rfq.vendor_quotes:view"])
    assert client.get(f"{API}/rfqs/{world['rfq'].id}/split-proposal", headers=_hdr(u)).status_code == 403


# -- 3. Issue from stock: store scope ----------------------------------------

def test_issue_from_stock_refuses_a_store_outside_the_issuers_plant(client, db, world, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "plant")
    own, other = Branch(name="Plant A", code="PA"), Branch(name="Plant B", code="PB")
    db.add_all([own, other])
    db.flush()
    here = StoreLocation(name="Main store A", code="SA", branch_id=own.id)
    there = StoreLocation(name="Main store B", code="SB", branch_id=other.id)
    db.add_all([here, there])
    mgr = _user(db, "p5g.store.mgr@premnathrail.com", ["p2p:purchase_requisitions:view", "p2p:purchase_requisitions.fulfilment:create"],
                branch_id=own.id)
    db.add(P2PRequestApproval(p2p_request_id=world["pr"].id, role="store_manager", approver_id=mgr.id))
    db.commit()
    url = f"{API}/requests/{world['pr'].id}/items/{world['line'].id}/issue-from-stock"
    body = {"location_id": there.id, "quantity": 1, "comment": "handed to the line"}
    r = client.post(url, json=body, headers=_hdr(mgr))
    assert r.status_code == 403, r.text
    assert "Main store B" in r.json()["detail"] and "Store" in r.json()["detail"]
    db.refresh(world["line"])
    assert world["line"].fulfillment_status == "pending"
    # A store of the issuer's own plant passes the scope check (the stock itself is then the only thing that can stop it).
    ok = client.post(url, json={**body, "location_id": here.id}, headers=_hdr(mgr))
    assert ok.status_code != 403, ok.text


# -- 4. Assign buyer ----------------------------------------------------------

def _assign(client, world, who, buyer_id):
    return client.post(f"{API}/requests/{world['pr'].id}/assign-buyer", json={"assigned_buyer_id": buyer_id}, headers=_hdr(who))


def test_assign_buyer_refused_outside_the_edit_scope(client, db, world):
    other = _user(db, "p5g.assign.out@premnathrail.com", _PR_EDIT)
    r = _assign(client, world, other, other.id)
    assert r.status_code == 403, r.text
    assert "Edit scope" in r.json()["detail"] and world["pr"].p2p_number in r.json()["detail"]
    db.refresh(world["pr"])
    assert world["pr"].assigned_buyer_id is None


def test_assign_buyer_works_for_the_purchase_desk(client, db, world):
    desk = _user(db, "p5g.assign.desk@premnathrail.com", _DESK)
    r = _assign(client, world, desk, world["buyer"].id)
    assert r.status_code == 200, r.text
    db.refresh(world["pr"])
    assert world["pr"].assigned_buyer_id == world["buyer"].id


def test_assign_buyer_refuses_an_inactive_user(client, db, world):
    desk = _user(db, "p5g.assign.desk2@premnathrail.com", _DESK)
    gone = _user(db, "p5g.assign.gone@premnathrail.com", _PR_EDIT)
    gone.is_active = False
    db.commit()
    r = _assign(client, world, desk, gone.id)
    assert r.status_code == 409, r.text
    assert "inactive" in r.json()["detail"] and "Pick an active user" in r.json()["detail"]
    db.refresh(world["pr"])
    assert world["pr"].assigned_buyer_id is None


# -- 5. Send to procurement ---------------------------------------------------

def test_send_to_procurement_refused_outside_scope_when_not_the_lines_buyer(client, db, world):
    other = _user(db, "p5g.send.out@premnathrail.com", _PR_EDIT)
    url = f"{API}/requests/{world['pr'].id}/items/{world['line'].id}/send-to-procurement"
    r = client.post(url, headers=_hdr(other))
    assert r.status_code == 403, r.text
    assert "Edit scope" in r.json()["detail"]
    db.refresh(world["line"])
    assert world["line"].fulfillment_status == "pending"


def test_send_to_procurement_works_for_the_lines_buyer_and_the_desk(client, db, world):
    url = f"{API}/requests/{world['pr'].id}/items/{world['line'].id}/send-to-procurement"
    r = client.post(url, headers=_hdr(world["buyer"]))  # the line's own buyer, no desk grant
    assert r.status_code == 200, r.text
    db.refresh(world["line"])
    assert world["line"].fulfillment_status == "sent_to_procurement"
    world["line"].fulfillment_status = "pending"
    world["line"].buyer_id = None
    db.commit()
    desk = _user(db, "p5g.send.desk@premnathrail.com", _DESK)
    assert client.post(url, headers=_hdr(desk)).status_code == 200


# -- 6. Close requisition -----------------------------------------------------

def test_close_refused_outside_the_edit_scope(client, db, world):
    world["pr"].status = "received"
    db.commit()
    other = _user(db, "p5g.close.out@premnathrail.com", _PR_EDIT)
    r = client.post(f"{API}/requests/{world['pr'].id}/close", headers=_hdr(other))
    assert r.status_code == 403, r.text
    assert "Edit scope" in r.json()["detail"]
    db.refresh(world["pr"])
    assert world["pr"].status == "received"


def test_close_passes_the_scope_check_for_the_purchase_desk(client, db, world):
    world["pr"].status = "received"
    db.commit()
    desk = _user(db, "p5g.close.desk@premnathrail.com", _DESK)
    r = client.post(f"{API}/requests/{world['pr'].id}/close", headers=_hdr(desk))
    assert r.status_code != 403, r.text  # any later refusal is about the PO / goods receipts, not the scope


# -- 8 + 9. Vendor lookups: fail-closed prices --------------------------------

def test_vendors_for_item_blanks_rates_for_a_caller_with_no_prices_switch(client, db, world):
    url = f"{API}/vendors/for-item"
    for email, grants in (("desk", [PURCHASE_DESK_GRANT]),  # reaches the lookup without any tab View
                          ("docs", ["p2p:vendors.documents:view"]),
                          ("rfq", _RFQ_NO_PRICES)):
        u = _user(db, f"p5g.fi.{email}@premnathrail.com", grants)
        r = client.get(url, params={"store_item_id": world["item"].id}, headers=_hdr(u))
        assert r.status_code == 200, (email, r.text)
        assert r.json() and r.json()[0]["vendor_name"] == "Gap Vendor"
        assert r.json()[0]["unit_price"] is None, (email, r.text)


@pytest.mark.parametrize("grants", [["p2p:vendors.documents:view", "p2p:vendors.prices:view"], _RFQ_PRICES, ["p2p:purchase_orders:view", "p2p:purchase_orders.prices:view"],
                                    ["p2p:rfq:view", "p2p:rfq:edit"]])
def test_vendors_for_item_keeps_rates_for_a_prices_holder_on_vendors_rfq_or_po(client, db, world, grants):
    u = _user(db, f"p5g.fi.ok.{abs(hash(tuple(grants)))}@premnathrail.com", grants)
    r = client.get(f"{API}/vendors/for-item", params={"store_item_id": world["item"].id}, headers=_hdr(u))
    assert r.status_code == 200, r.text
    assert r.json()[0]["unit_price"] == 777.0


def test_vendor_catalog_blanks_rates_without_a_prices_switch_and_keeps_them_with_one(client, db, world):
    url = f"{API}/vendors/{world['vendor'].id}/catalog"
    plain = _user(db, "p5g.cat.plain@premnathrail.com", ["p2p:vendors.catalog:view"])
    r = client.get(url, headers=_hdr(plain))
    assert r.status_code == 200, r.text
    assert r.json()[0]["item_name"] == "Hydraulic hose" and r.json()[0]["unit_price"] is None
    holder = _user(db, "p5g.cat.price@premnathrail.com", ["p2p:vendors.catalog:view", "p2p:vendors.prices:view"])
    assert client.get(url, headers=_hdr(holder)).json()[0]["unit_price"] == 777.0
    nobody = _user(db, "p5g.cat.none@premnathrail.com", ["crm:organizations:view"])
    assert client.get(url, headers=_hdr(nobody)).status_code == 403


# -- 10. xlsx export header row ----------------------------------------------

async def test_xlsx_export_stores_a_formula_looking_header_as_text():
    from app.modules.erp.importing import xlsx_response

    resp = xlsx_response("Comparison", ["Item", "=HYPERLINK(\"http://evil.invalid\",\"Vendor\")", "+Vendor 2", "@Vendor 3", "-Vendor 4"],
                         [["Hose", "=1+1", 10, 20, 30]], "t.xlsx")
    data = b"".join([chunk async for chunk in resp.body_iterator])
    wb = load_workbook(BytesIO(data))
    ws = wb.active
    for cell in ws[1]:
        assert cell.data_type != "f", f"header {cell.coordinate} is a formula: {cell.value}"
    assert ws["B1"].value.startswith("=HYPERLINK")
    assert ws["B2"].data_type != "f" and ws["A1"].value == "Item" and ws["C2"].value == 10
