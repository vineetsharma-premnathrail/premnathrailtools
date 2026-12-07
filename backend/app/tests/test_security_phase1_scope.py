"""Security review 2026-11-25, Phase 1 (backend half):

  AZB-1  PO open-items report, its Excel export and a PO's history follow the Procurement data scope
         (a buyer on own + assigned scope never sees another buyer's PO)
  AZA-3  the customer price book is readable only with CRM > Products > Pricing > View; amounts are blank
         without Prices & sales values > View; every create / edit / delete writes an audit row; /resolve answers only
         Pricing > View holders (Phase 2: quotation users no longer read any customer's price)
  INP-1  follow-up Observation / Action plan are cleaned of scripts and event handlers when saved
"""
from datetime import date

import pytest

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.modules.crm.models.organization import Organization
from app.modules.crm.schemas.activity import ActivityCreate, ActivityUpdate, clean_rich_text
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.products.models.price_condition import ProductPriceCondition
from app.modules.products.models.product import FinishedProduct

REPORTS = "/api/v1/p2p/po-reports"
PC = "/api/v1/products/price-conditions"


def _hdr(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _user(db, email, grants, role="user"):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, granular_permissions=list(grants))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


# ── AZB-1: PO reports follow the Procurement data scope ─────────────────────

@pytest.fixture
def two_buyers_pos(db, monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    grants = ["p2p:purchase_orders:view", "p2p:purchase_orders:export"]
    a = _user(db, "sec1.buyer.a@premnathrail.com", grants)
    b = _user(db, "sec1.buyer.b@premnathrail.com", grants)
    pos = {}
    for who, number in ((a, "PO-SEC-A"), (b, "PO-SEC-B")):
        po = P2PPurchaseOrder(po_number=number, po_date=date.today(), status="issued", source="tally", vendor_name=f"Vendor {number}",
                              created_by_id=who.id)
        db.add(po)
        db.flush()
        db.add(P2PPurchaseOrderItem(purchase_order_id=po.id, item_name=f"Item {number}", quantity=5, unit_price=10, unit="Nos"))
        pos[number] = po
    db.commit()
    return {"a": a, "b": b, "pos": pos}


def test_open_items_lists_only_the_buyers_own_pos(client, db, two_buyers_pos):
    t = two_buyers_pos
    rows = client.get(f"{REPORTS}/open-items", headers=_hdr(t["a"]))
    assert rows.status_code == 200, rows.text
    assert {r["po_number"] for r in rows.json()["rows"]} == {"PO-SEC-A"}
    assert {s["vendor_name"] for s in rows.json()["by_vendor"]} == {"Vendor PO-SEC-A"}
    assert {r["po_number"] for r in client.get(f"{REPORTS}/open-items", headers=_hdr(t["b"])).json()["rows"]} == {"PO-SEC-B"}


def test_open_items_export_carries_only_the_buyers_own_pos(client, db, two_buyers_pos):
    from io import BytesIO
    from openpyxl import load_workbook

    r = client.get(f"{REPORTS}/open-items/export", headers=_hdr(two_buyers_pos["a"]))
    assert r.status_code == 200, r.text
    sheet = load_workbook(BytesIO(r.content))["PO lines"]
    # Column A = Tally PO no. (empty before the Tally upload), column B = portal PO no.
    assert [row[1].value for row in sheet.iter_rows(min_row=2)] == ["PO-SEC-A"]
    assert "Vendor PO-SEC-B" not in {c.value for sh in load_workbook(BytesIO(r.content)).worksheets for row in sh.iter_rows() for c in row}


def test_po_history_of_another_buyers_po_is_refused_with_the_scope_reason(client, db, two_buyers_pos):
    t = two_buyers_pos
    other = client.get(f"{REPORTS}/{t['pos']['PO-SEC-B'].id}/history", headers=_hdr(t["a"]))
    assert other.status_code == 403
    assert "outside your data access" in other.json()["detail"] and "Role & Permissions" in other.json()["detail"]
    own = client.get(f"{REPORTS}/{t['pos']['PO-SEC-A'].id}/history", headers=_hdr(t["a"]))
    assert own.status_code == 200 and own.json()["po_number"] == "PO-SEC-A"


def test_a_user_with_organization_scope_still_sees_every_po_in_the_report(client, db, two_buyers_pos):
    admin = _user(db, "sec1.admin@premnathrail.com", [], role="admin")
    rows = client.get(f"{REPORTS}/open-items", headers=_hdr(admin)).json()["rows"]
    assert {r["po_number"] for r in rows} == {"PO-SEC-A", "PO-SEC-B"}
    assert client.get(f"{REPORTS}/{two_buyers_pos['pos']['PO-SEC-B'].id}/history", headers=_hdr(admin)).status_code == 200


# ── AZA-3: the price book ───────────────────────────────────────────────────

@pytest.fixture
def book(db):
    product = FinishedProduct(code="SEC-P1", name="Secure product", product_type="rail_bound_vehicle")
    org = Organization(name="Customer One", country="India")
    db.add_all([product, org])
    db.commit()
    c = ProductPriceCondition(condition_type="price", item_kind="product", product_id=product.id, amount=1234.5, min_price=1000.0,
                              currency="INR", valid_from=date(2020, 1, 1), is_active=True)
    db.add(c)
    db.commit()
    return {"product": product, "org": org, "cond": c}


def test_price_book_needs_the_pricing_feature(client, db, book):
    crm_only = _user(db, "sec3.crm@premnathrail.com", ["crm:organizations:view"])
    quoter = _user(db, "sec3.quoter@premnathrail.com", ["crm:inquiries_tenders.quotations:view"])
    erp_only = _user(db, "sec3.erp@premnathrail.com", ["erp:service_requests:view"])
    for u in (crm_only, quoter, erp_only):
        for url in (PC, f"{PC}/meta", f"{PC}/lookups/items"):
            r = client.get(url, headers=_hdr(u))
            assert r.status_code == 403, (u.email, url, r.text)
    r = client.get(PC, headers=_hdr(crm_only))
    assert "Pricing" in r.json()["detail"] and "Role & Permissions" in r.json()["detail"]


def test_pricing_view_without_prices_view_reads_blank_amounts(client, db, book):
    viewer = _user(db, "sec3.pv@premnathrail.com", ["crm:products.pricing:view"])
    rows = client.get(PC, headers=_hdr(viewer))
    assert rows.status_code == 200, rows.text
    row = rows.json()[0]
    assert row["item_kind"] == "product" and row["is_current"] is True
    assert (row["amount"], row["min_price"], row["percent"]) == (None, None, None)
    assert client.get(f"{PC}/meta", headers=_hdr(viewer)).status_code == 200


def test_pricing_view_with_prices_view_reads_the_amounts(client, db, book):
    viewer = _user(db, "sec3.pp@premnathrail.com", ["crm:products.pricing:view", "crm:products.prices:view"])
    row = client.get(PC, headers=_hdr(viewer)).json()[0]
    assert (row["amount"], row["min_price"]) == (1234.5, 1000.0)


def test_price_changes_write_audit_rows_with_field_names_only(client, db, book):
    editor = _user(db, "sec3.editor@premnathrail.com", [
        "crm:products.pricing:view", "crm:products.pricing:create", "crm:products.pricing:edit", "crm:products.pricing:delete",
        "crm:products.prices:view"])
    body = {"condition_type": "price", "item_kind": "product", "product_id": book["product"].id, "country": "Bangladesh",
            "amount": 777.0, "currency": "INR", "valid_from": "2021-01-01"}
    created = client.post(PC, json=body, headers=_hdr(editor))
    assert created.status_code == 201, created.text
    cid = created.json()["id"]
    assert client.patch(f"{PC}/{cid}", json={"amount": 888.0}, headers=_hdr(editor)).status_code == 200
    assert client.delete(f"{PC}/{cid}", headers=_hdr(editor)).status_code == 200
    rows = db.query(AuditLog).filter(AuditLog.entity_type == "product_price_condition", AuditLog.entity_id == cid).order_by(AuditLog.id).all()
    assert [r.action for r in rows] == ["create", "update", "delete"]
    assert all(r.performed_by_id == editor.id for r in rows)
    blob = " ".join(f"{r.summary} {r.old_value} {r.new_value}" for r in rows)
    assert "777" not in blob and "888" not in blob  # amounts never go into the log
    assert "amount" in rows[1].summary


def test_a_create_only_role_still_gets_a_masked_response(client, db, book):
    creator = _user(db, "sec3.creator@premnathrail.com", ["crm:products.pricing:create"])
    body = {"condition_type": "price", "item_kind": "product", "product_id": book["product"].id, "country": "Bangladesh",
            "amount": 500.0, "currency": "INR", "valid_from": "2022-01-01"}
    r = client.post(PC, json=body, headers=_hdr(creator))
    assert r.status_code == 201, r.text
    assert r.json()["amount"] is None


def test_resolve_gives_the_book_user_everything_and_a_masked_user_blanks(client, db, book):
    params = {"product_id": book["product"].id, "customer_id": book["org"].id}
    book_user = _user(db, "sec3.bk@premnathrail.com", ["crm:products.pricing:view", "crm:products.prices:view"])
    full = client.get(f"{PC}/resolve", params=params, headers=_hdr(book_user)).json()
    assert full["list_price"] == 1234.5 and full["min_price"] == 1000.0
    masked = _user(db, "sec3.mk@premnathrail.com", ["crm:products.pricing:view"])
    blank = client.get(f"{PC}/resolve", params=params, headers=_hdr(masked)).json()
    assert blank["price"] is None and blank["list_price"] is None and blank["min_price"] is None


def test_resolve_refuses_quotation_users_and_everyone_without_pricing_view(client, db, book):
    """AZA-3 follow-up: customers are a shared master, so a quotation user could read any customer's price."""
    params = {"product_id": book["product"].id, "customer_id": book["org"].id}
    quoter = _user(db, "sec3.q2@premnathrail.com", [
        "crm:inquiries_tenders.quotations:create", "crm:inquiries_tenders.quotations:edit", "crm:organizations:view"])
    nobody = _user(db, "sec3.no@premnathrail.com", ["crm:organizations:view"])
    for u in (quoter, nobody):
        r = client.get(f"{PC}/resolve", params=params, headers=_hdr(u))
        assert r.status_code == 403, (u.email, r.text)
        assert "Pricing" in r.json()["detail"] and "Role & Permissions" in r.json()["detail"]


# ── INP-1: follow-up rich text is cleaned on save ───────────────────────────

def test_script_and_event_handlers_are_removed_from_followup_text():
    assert clean_rich_text('<p>Hello</p><script>alert(1)</script>') == "<p>Hello</p>"
    out = clean_rich_text('<img src=x onerror="alert(1)">Visit <b onclick="x()">us</b>')
    assert "onerror" not in out and "<img" not in out and "onclick" not in out
    assert out == "Visit <b>us</b>"
    assert "javascript:" not in clean_rich_text('<a href="javascript:alert(1)">click</a>')
    assert "onmouseover" not in clean_rich_text('<span style="font-size:14px" onmouseover="x()">t</span>')
    assert 'style="font-size:14px"' in clean_rich_text('<span style="font-size:14px;background:url(x)">t</span>')
    assert "url(" not in clean_rich_text('<span style="font-size:14px;background:url(x)">t</span>')
    assert "<iframe" not in clean_rich_text('<iframe src="https://evil"></iframe>ok')
    assert clean_rich_text("a < b & c") == "a &lt; b &amp; c"


def test_followup_formatting_survives_the_cleaner():
    html = '<h2>Notes</h2><ul><li>One <b>bold</b></li><li><i>two</i><br>line</li></ul><ol><li>x</li></ol><p><u>u</u></p>'
    assert clean_rich_text(html) == html
    link = clean_rich_text('<a href="https://example.com/a?b=1&c=2" onclick="x()">site</a>')
    assert link.startswith('<a href="https://example.com/a?b=1&amp;c=2"') and "onclick" not in link and link.endswith(">site</a>")
    assert clean_rich_text(None) is None and clean_rich_text("") == ""


def test_activity_schemas_clean_remarks_and_action_plan_on_create_and_update():
    evil = '<p>ok</p><img src=x onerror=alert(1)><script>steal()</script>'
    created = ActivityCreate(subject="s", remarks=evil, action_plan=evil)
    assert created.remarks == "<p>ok</p>" and created.action_plan == "<p>ok</p>"
    updated = ActivityUpdate(remarks=evil)
    assert updated.remarks == "<p>ok</p>"
    assert "action_plan" not in updated.model_dump(exclude_unset=True)  # an untouched field stays untouched
