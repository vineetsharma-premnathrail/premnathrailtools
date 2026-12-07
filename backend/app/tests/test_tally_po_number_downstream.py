"""Owner decision 2026-12-07 "Tally number everywhere": wherever Finance / Store / Projects / Maintenance
carry a purchase order's portal number they also carry its Tally PO number (None before Accounts upload it).
A customer's PO number is a different document and is never touched."""
from datetime import date

from app.modules.accounts.models.vendor_invoice import VendorInvoice
from app.modules.accounts.services import controlling
from app.modules.accounts.services.cash_position import po_label
from app.modules.main.models.user import User
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.tests.test_accounts_controlling import co  # noqa: F401  (fixture)
from app.tests.test_accounts_finance import books, _headers  # noqa: F401  (fixture)


def _po(db, io, number, tally):
    po = P2PPurchaseOrder(po_number=number, external_ref=tally, po_date=date(2026, 8, 2), status="issued",
                          vendor_name="Pune Steels", internal_order_id=io.id)
    db.add(po)
    db.flush()
    db.add(P2PPurchaseOrderItem(purchase_order_id=po.id, item_name="Sheet", quantity=4, unit_price=2500))
    db.commit()
    return po


def test_commitments_carry_tally_number_and_none_before_upload(co):
    db, io = co["db"], co["io"]
    _po(db, io, "PO-2026-0001", "TLY/77")
    _po(db, io, "PO-2026-0002", None)
    rows = controlling.internal_order_report(db, internal_order_id=io.id)["commitments"]
    got = {r["po_number"]: r["tally_po_number"] for r in rows}
    assert got == {"PO-2026-0001": "TLY/77", "PO-2026-0002": None}


def test_closing_an_order_names_open_pos_tally_first(client, co):
    db, io = co["db"], co["io"]
    _po(db, io, "PO-2026-0001", "TLY/77")
    h = _headers(co["maker"])
    base = f"/api/v1/accounts/internal-orders/{io.id}/status"
    for target in ("in_progress", "completed"):
        assert client.post(base, headers=h, json={"status": target}).status_code == 200
    r = client.post(base, headers=h, json={"status": "closed"})
    assert r.status_code == 409
    assert "TLY/77 (PO-2026-0001)" in r.json()["detail"]


def test_purchase_invoice_response_has_tally_po_number(client, co):
    db, io = co["db"], co["io"]
    po = _po(db, io, "PO-2026-0003", "TLY/88")
    plain = _po(db, io, "PO-2026-0004", None)
    for n, p in (("B-1", po), ("B-2", plain)):
        db.add(VendorInvoice(vendor_id=co["v_other"].id, invoice_number=n, invoice_date=date(2026, 8, 5),
                             purchase_order_id=p.id, invoice_amount=100, invoice_total=118))
    db.commit()
    h = _headers(co["maker"])
    rows = client.get("/api/v1/accounts/vendor-invoices", headers=h)
    assert rows.status_code == 200, rows.text
    got = {r["invoice_number"]: (r["po_number"], r["tally_po_number"]) for r in rows.json()}
    assert got == {"B-1": ("PO-2026-0003", "TLY/88"), "B-2": ("PO-2026-0004", None)}


def test_purchase_invoice_list_denied_without_accounts_access(client, co):
    db = co["db"]
    outsider = User(email="nobody@premnathrail.com", name="Nobody", role="user", is_active=True, assigned_apps=["store"])
    db.add(outsider)
    db.commit()
    r = client.get("/api/v1/accounts/vendor-invoices", headers=_headers(outsider))
    assert r.status_code in (401, 403)


def test_cash_forecast_label_is_tally_first():
    po = P2PPurchaseOrder(po_number="PO-2026-0005", external_ref="TLY/9")
    assert po_label(po) == "TLY/9 (PO-2026-0005)"
    assert po_label(P2PPurchaseOrder(po_number="PO-2026-0006")) == "PO-2026-0006"
