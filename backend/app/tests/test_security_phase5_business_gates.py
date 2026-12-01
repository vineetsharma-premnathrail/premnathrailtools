"""Security review 2026-11-25, Phase 5 (every gate locked) - business routes that only asked "is logged in".

Gaps closed here:
  * GET /accounts/receivables/meta     needs a receivables screen grant (Credit Management / Collections / Disputes / Store Issues)
  * GET /production/ecm/change-notices/{id}/affected-orders
                                        needs Design > Change Notices or Production > Work Orders 'View' (not just the module);
                                        Design callers see only ECNs in their data scope, Production-only callers only work
                                        orders in their Production scope
  * GET /p2p/vendor-duplicates         needs Procurement > Vendors 'View' (no longer the wide cross-module vendor lookup)
  * GET /p2p/requests/export           'PO Value' column is blank without the Prices switch

Plus a deny-by-default lock over every other target route: a signed-in user holding no grant is refused (403), and the
id-first routes (material return, ECN, source list entry) are refused with the gate reason before any data is read.
"""
from datetime import date
from io import BytesIO

import pytest
from openpyxl import load_workbook

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.modules.accounts.models.vendor import Vendor
from app.modules.design.models.change_notice import DesignChangeNotice
from app.modules.main.models.user import User
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.source_list import P2PSourceListEntry
from app.modules.store.models.item import StoreItem
from app.modules.store.models.location import StoreLocation
from app.modules.store.models.material_return import StoreMaterialReturn

API = "/api/v1"


def _hdr(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _user(db, email, grants=(), role="user"):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, granular_permissions=list(grants))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


# ── Gap 1: receivables meta ──────────────────────────────────────────────────

def test_receivables_meta_refuses_a_user_without_a_receivables_grant(client, db):
    nobody = _user(db, "p5.meta.none@premnathrail.com")
    r = client.get(f"{API}/accounts/receivables/meta", headers=_hdr(nobody))
    assert r.status_code == 403, r.text


@pytest.mark.parametrize("grant", ["accounts:disputes:view", "accounts:collections:view", "accounts:credit_management:view",
                                   "store:issues:view"])
def test_receivables_meta_opens_for_a_receivables_screen_viewer(client, db, grant):
    u = _user(db, f"p5.meta.{grant.replace(':', '.')}@premnathrail.com", [grant])
    r = client.get(f"{API}/accounts/receivables/meta", headers=_hdr(u))
    assert r.status_code == 200, r.text
    assert "dispute_reasons" in r.json()


def test_receivables_meta_opens_for_admin(client, db):
    admin = _user(db, "p5.meta.admin@premnathrail.com", role="admin")
    assert client.get(f"{API}/accounts/receivables/meta", headers=_hdr(admin)).status_code == 200


# ── Gap 2: ECN affected orders ───────────────────────────────────────────────

def _ecn(db, number="ECN-P5-1", created_by_id=None):
    e = DesignChangeNotice(ecn_number=number, title="Phase 5 ECN", status="approved", created_by_id=created_by_id)
    db.add(e)
    db.commit()
    db.refresh(e)
    return e


def test_ecn_affected_orders_refuses_module_holder_without_the_tab(client, db):
    ecn = _ecn(db)
    # Holds Design (another tab) but neither Change Notices nor Production > Work Orders.
    u = _user(db, "p5.ecn.nogrant@premnathrail.com", ["design:documents:view", "production:dashboard:view"])
    r = client.get(f"{API}/production/ecm/change-notices/{ecn.id}/affected-orders", headers=_hdr(u))
    assert r.status_code == 403 and "Change Notices" in r.json()["detail"], r.text


def test_ecn_affected_orders_follows_the_design_data_scope(client, db, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    mine = _user(db, "p5.ecn.owner@premnathrail.com", ["design:change_notices:view"])
    other = _user(db, "p5.ecn.other@premnathrail.com", ["design:change_notices:view"])
    ecn = _ecn(db, created_by_id=mine.id)
    ok = client.get(f"{API}/production/ecm/change-notices/{ecn.id}/affected-orders", headers=_hdr(mine))
    assert ok.status_code == 200 and ok.json()["ecn_number"] == "ECN-P5-1", ok.text
    denied = client.get(f"{API}/production/ecm/change-notices/{ecn.id}/affected-orders", headers=_hdr(other))
    assert denied.status_code == 403 and "outside your data access" in denied.json()["detail"], denied.text


def test_ecn_affected_orders_opens_for_a_production_work_order_viewer(client, db):
    ecn = _ecn(db, number="ECN-P5-2")
    u = _user(db, "p5.ecn.prod@premnathrail.com", ["production:work_orders:view"])
    r = client.get(f"{API}/production/ecm/change-notices/{ecn.id}/affected-orders", headers=_hdr(u))
    assert r.status_code == 200 and r.json()["orders"] == [], r.text


def test_ecn_affected_orders_unknown_ecn_is_a_404_with_reason(client, db):
    u = _user(db, "p5.ecn.404@premnathrail.com", ["production:work_orders:view"])
    r = client.get(f"{API}/production/ecm/change-notices/99999/affected-orders", headers=_hdr(u))
    assert r.status_code == 404 and "99999" in r.json()["detail"]


# ── Gap 3: vendor duplicates ─────────────────────────────────────────────────

def test_vendor_duplicates_needs_the_vendors_tab_not_just_the_purchase_desk(client, db):
    desk = _user(db, "p5.dup.desk@premnathrail.com", ["p2p:purchase_desk:view"])
    rfq_viewer = _user(db, "p5.dup.rfq@premnathrail.com", ["p2p:rfq:view"])
    for u in (desk, rfq_viewer):
        r = client.get(f"{API}/p2p/vendor-duplicates", headers=_hdr(u))
        assert r.status_code == 403 and "Vendors" in r.json()["detail"], r.text
    vendors = _user(db, "p5.dup.vendors@premnathrail.com", ["p2p:vendors:view"])
    assert client.get(f"{API}/p2p/vendor-duplicates", headers=_hdr(vendors)).status_code == 200


# ── Gap 4: PR export hides PO Value without the Prices switch ────────────────

def _pr_with_po_value(db, owner):
    db.add(P2PRequest(p2p_number="P2P-P5-0001", category_code="RAW", request_date=date.today(), status="po_created",
                      requested_by_id=owner.id, po_number="PO-P5-1", po_value=12345.0))
    db.commit()


def _export_po_values(client, user):
    r = client.get(f"{API}/p2p/requests/export", headers=_hdr(user))
    assert r.status_code == 200, r.text
    ws = load_workbook(BytesIO(r.content)).active
    header = [c.value for c in ws[1]]
    col = header.index("PO Value")
    return [row[col].value for row in ws.iter_rows(min_row=2)]


def test_pr_export_po_value_is_blank_without_the_prices_switch(client, db):
    base = ["p2p:purchase_requisitions:view", "p2p:purchase_requisitions:export", "p2p:purchase_requisitions.all_requisitions:view"]
    # A tab ticked without its feature ids follows the tab (inherit); `.*:none` customises the tab so Prices must be ticked itself.
    plain = _user(db, "p5.exp.plain@premnathrail.com", base)
    priced = _user(db, "p5.exp.priced@premnathrail.com", base + ["p2p:purchase_requisitions.prices:view"])
    _pr_with_po_value(db, plain)
    assert _export_po_values(client, plain) in ([""], [None])
    assert _export_po_values(client, priced) == [12345.0]


def test_pr_export_still_needs_the_export_action(client, db):
    viewer = _user(db, "p5.exp.viewonly@premnathrail.com", ["p2p:purchase_requisitions:view"])
    assert client.get(f"{API}/p2p/requests/export", headers=_hdr(viewer)).status_code == 403


# ── Deny-by-default lock over every target route (no grant = 403) ────────────

GATE_FIRST = [
    # accounts / receivables (the credit routes take Finance Credit Management or Store Issues)
    ("GET", "/accounts/credit/customers/1", None),
    ("GET", "/accounts/credit/releases", None),
    ("POST", "/accounts/credit/releases", {"customer_id": 1, "checkpoint": "so_confirmation", "reason": "x"}),
    ("POST", "/accounts/credit/releases/1/withdraw", {"reason": "x"}),
    # store
    ("GET", "/store/bin-stock", None),
    ("GET", "/store/bin-stock/moves", None),
    ("GET", "/store/stock-adjustments/approvers", None),
    # p2p info records (vendor / RFQ / PO lookup grant)
    ("GET", "/p2p/info-records", None),
    ("GET", "/p2p/info-records/default-price?vendor_id=1&store_item_id=1", None),
    ("GET", "/p2p/info-records/price-history?store_item_id=1", None),
    ("GET", "/p2p/info-records/for-item?store_item_id=1", None),
    ("GET", "/p2p/info-records/item-overview?store_item_id=1", None),
    ("GET", "/p2p/info-records/source-list", None),
    # p2p before-PO receipts
    ("GET", "/p2p/pre-po-receipts/pending", None),
    ("GET", "/p2p/pre-po-receipts/by-po/1", None),
    ("POST", "/p2p/pre-po-receipts/1/create-requisition", None),
    ("GET", "/p2p/pre-po-receipts/1/attachments/1/content", None),
    # p2p settings-type routes
    ("GET", "/p2p/purpose-rules", None),
    ("PUT", "/p2p/purpose-rules/stock", {}),
    ("POST", "/p2p/purpose-rules/stock/reset", None),
    ("GET", "/p2p/buyer-responsibility", None),
    ("PUT", "/p2p/buyer-responsibility", {}),
    ("GET", "/p2p/approval-flow", None),
    ("GET", "/p2p/vendor-duplicates", None),
    ("GET", "/p2p/tally-po-import/1/document/content", None),
    ("GET", "/p2p/requests/export", None),
    ("GET", "/p2p/requests/import/template", None),
    ("GET", "/p2p/my-lines", None),
    ("GET", "/production/ecm/change-notices/1/affected-orders", None),
    ("GET", "/accounts/receivables/meta", None),
]


@pytest.mark.parametrize("method,path,body", GATE_FIRST, ids=[f"{m} {p}" for m, p, _ in GATE_FIRST])
def test_user_with_no_grant_is_refused(client, db, method, path, body):
    nobody = _user(db, "p5.nobody@premnathrail.com")
    r = client.request(method, API + path, headers=_hdr(nobody), json=body)
    assert r.status_code == 403, f"{method} {path} -> {r.status_code} {r.text}"
    assert r.json()["detail"], "the refusal must say why"


def test_uom_list_is_the_only_open_lookup_and_returns_codes_only(client, db):
    """Unit codes feed PR lines for requesters who hold no Store grant - a master of code + label only."""
    nobody = _user(db, "p5.uom@premnathrail.com")
    r = client.get(f"{API}/store/uoms", headers=_hdr(nobody))
    assert r.status_code == 200
    assert all(set(row) == {"value", "label"} for row in r.json())
    # ... but changing the master needs its own grant.
    assert client.post(f"{API}/store/uoms", headers=_hdr(nobody), json={"code": "ZZZ", "label": "x"}).status_code == 403


def test_material_return_is_refused_to_a_stranger(client, db):
    loc = StoreLocation(name="P5 store", code="P5-LOC", address="x")
    db.add(loc)
    db.flush()
    ret = StoreMaterialReturn(return_number="MR-P5-1", location_id=loc.id, source_type="issue", return_date=date.today(),
                              status="pending_approval")
    db.add(ret)
    db.commit()
    stranger = _user(db, "p5.mr.stranger@premnathrail.com")
    r = client.get(f"{API}/store/material-returns/{ret.id}", headers=_hdr(stranger))
    assert r.status_code == 403, r.text
    # Deciding needs to be a named approver: being logged in (or even Store staff) is not enough.
    for verb, body in (("approve", {}), ("reject", {"reason": "no"})):
        d = client.post(f"{API}/store/material-returns/{ret.id}/{verb}", headers=_hdr(stranger), json=body)
        assert d.status_code == 403, f"{verb}: {d.status_code} {d.text}"
        assert "approver" in d.json()["detail"].lower()


def test_source_list_delete_needs_the_delete_grant(client, db):
    item = StoreItem(item_code="P5-ITM", item_name="P5 item", item_type="raw_material", uom="NOS", status="active")
    v = Vendor(code="V-P5", name="P5 Vendor", status="active", gst_registration_type="unregistered")
    db.add_all([item, v])
    db.flush()
    e = P2PSourceListEntry(store_item_id=item.id, vendor_id=v.id, created_by_id=None)
    db.add(e)
    db.commit()
    nobody = _user(db, "p5.src.nobody@premnathrail.com")
    r = client.delete(f"{API}/p2p/info-records/source-list/{e.id}", headers=_hdr(nobody))
    assert r.status_code == 403, r.text
    editor = _user(db, "p5.src.editor@premnathrail.com", ["p2p:vendors:view", "p2p:vendors:edit"])
    assert client.delete(f"{API}/p2p/info-records/source-list/{e.id}", headers=_hdr(editor)).status_code == 403
    assert db.get(P2PSourceListEntry, e.id) is not None


def test_info_record_rates_stay_blank_for_a_view_only_lookup_user(client, db):
    """Price masking on the lookup: RFQ 'View' without the Prices switch sees the rows but not the rate."""
    from app.modules.accounts.models.vendor_catalog_item import VendorCatalogItem
    item = StoreItem(item_code="P5-ITM2", item_name="P5 item 2", item_type="raw_material", uom="NOS", status="active")
    v = Vendor(code="V-P5B", name="P5 Vendor B", status="active", gst_registration_type="unregistered")
    db.add_all([item, v])
    db.flush()
    db.add(VendorCatalogItem(vendor_id=v.id, store_item_id=item.id, item_name=item.item_name, unit="NOS", unit_price=77.0,
                             currency="INR", is_active=True))
    db.commit()
    plain = _user(db, "p5.rates.plain@premnathrail.com", ["p2p:rfq:view", "p2p:rfq.*:none"])
    r = client.get(f"{API}/p2p/info-records/for-item?store_item_id={item.id}", headers=_hdr(plain))
    assert r.status_code == 200, r.text
    recs = r.json()["info_records"]
    assert recs and all(row["unit_price"] is None for row in recs)
    priced = _user(db, "p5.rates.priced@premnathrail.com", ["p2p:rfq:view", "p2p:rfq.prices:view"])
    r2 = client.get(f"{API}/p2p/info-records/for-item?store_item_id={item.id}", headers=_hdr(priced))
    assert [row["unit_price"] for row in r2.json()["info_records"]] == [77.0]
