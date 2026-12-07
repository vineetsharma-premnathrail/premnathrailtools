"""All POs billing view for Accounts (owner, 2026-12-07): every PO row carries bill_status / invoiced_qty / to_invoice_qty
(quantities only), the list filters by bill_status, and the PO detail item lines carry invoiced_qty / to_invoice_qty.

POs, GRNs and vendor invoices are written straight to the test database (what Upload PO, Goods Receipt and Vendor Invoice
would have made), reusing the line-side fixtures."""
from datetime import date

from app.modules.accounts.models.vendor import Vendor
from app.modules.accounts.models.vendor_invoice import VendorInvoice, VendorInvoiceLine
from app.tests.test_p2p_pr_lines import (  # noqa: F401 - the autouse fixtures come with the helpers
    _grn, _h, _line, _line_routers, _po, _release, _user, _world,
)
from app.tests.test_p2p_requests import _sqlite_number_series  # noqa: F401 - autouse fixture

TRACKING = "/api/v1/p2p/po-reports/tracking"
PO = "/api/v1/p2p/purchase-orders"
READER = ["p2p:purchase_orders:view", "p2p:purchase_orders.prices:view"]
READER_NO_PRICES = ["p2p:purchase_orders:view"]


def _invoice(db, po, qty, *, status="posted", number="B-1"):
    vendor = db.query(Vendor).filter(Vendor.code == "V-BILL").first()
    if vendor is None:
        vendor = Vendor(code="V-BILL", name="Bill Vendor")
        db.add(vendor)
        db.flush()
    inv = VendorInvoice(vendor_id=vendor.id, purchase_order_id=po.id, invoice_number=number, invoice_date=date.today(),
                        invoice_amount=100, invoice_total=118, status=status)
    db.add(inv)
    db.flush()
    db.add(VendorInvoiceLine(vendor_invoice_id=inv.id, po_item_id=po.items[0].id, quantity=qty, line_number=1,
                             description="line", gl_account_id=1))
    db.commit()


def _by_po(client, user, **params):
    r = client.get(TRACKING, params=params, headers=_h(user))
    assert r.status_code == 200, r.text
    return {x["po_number"]: x for x in r.json()["rows"] if x["kind"] == "po"}


def _scenario(client, db):
    w = _world(client, db)
    l1 = _line(db, w, w.mat)
    pos = {}
    pos["NB"] = _po(db, w, w.a, {l1.id: 6}, "PO-BILL-NB")        # released, nothing received, nothing billed
    pos["RNB"] = _po(db, w, w.a, {l1.id: 4}, "PO-BILL-RNB")      # received, nothing billed (a cancelled bill does not count)
    pos["PART"] = _po(db, w, w.a, {l1.id: 5}, "PO-BILL-PART")    # received 5, billed 2
    pos["DONE"] = _po(db, w, w.a, {l1.id: 3}, "PO-BILL-DONE")    # received 3, billed 3
    pos["MORE"] = _po(db, w, w.a, {l1.id: 10}, "PO-BILL-MORE")   # received 6 and billed 6, but 4 still to come
    pos["DRAFT"] = _po(db, w, w.a, {l1.id: 2}, "PO-BILL-DRAFT", submit=False)
    for k in ("NB", "RNB", "PART", "DONE", "MORE"):
        _release(db, w, pos[k])
    _grn(db, pos["RNB"], received=4, accepted=4, number="GRN-BILL-1")
    _invoice(db, pos["RNB"], 4, status="cancelled", number="B-X")
    _grn(db, pos["PART"], received=5, accepted=5, number="GRN-BILL-2")
    _invoice(db, pos["PART"], 2, number="B-2")
    _grn(db, pos["DONE"], received=3, accepted=3, number="GRN-BILL-3")
    _invoice(db, pos["DONE"], 3, number="B-3")
    _grn(db, pos["MORE"], received=6, accepted=6, number="GRN-BILL-4")
    _invoice(db, pos["MORE"], 6, number="B-4")
    return w, pos


def test_every_po_row_carries_bill_status_and_billing_quantities(client, db):
    w, _pos = _scenario(client, db)
    rows = _by_po(client, w.admin)
    got = {k: (v["bill_status"], v["invoiced_qty"], v["to_invoice_qty"]) for k, v in rows.items()}
    assert got == {
        "PO-BILL-NB": ("not_billed", 0, 0),
        "PO-BILL-RNB": ("received_not_billed", 0, 4),      # the cancelled bill is ignored
        "PO-BILL-PART": ("part_billed", 2, 3),
        "PO-BILL-DONE": ("billed", 3, 0),
        "PO-BILL-MORE": ("part_billed", 6, 0),             # billed up to date, but goods are still to come
        "PO-BILL-DRAFT": (None, 0, 0),                     # no final approval: no billing state
    }


def test_bill_status_filter_keeps_only_that_state_and_rejects_an_unknown_one(client, db):
    w, _pos = _scenario(client, db)
    for status, expected in (("not_billed", {"PO-BILL-NB"}), ("received_not_billed", {"PO-BILL-RNB"}),
                             ("part_billed", {"PO-BILL-PART", "PO-BILL-MORE"}), ("billed", {"PO-BILL-DONE"})):
        assert set(_by_po(client, w.admin, bill_status=status)) == expected, status
    r = client.get(TRACKING, params={"bill_status": "paid"}, headers=_h(w.admin))
    assert r.status_code == 422 and "not_billed" in r.json()["detail"] and "received_not_billed" in r.json()["detail"]


def test_billing_quantities_stay_visible_without_the_prices_switch_but_no_amounts(client, db):
    w, _pos = _scenario(client, db)
    reader = _user(db, READER_NO_PRICES, name="Quantity Reader")
    r = client.get(TRACKING, headers=_h(reader))
    assert r.status_code == 200, r.text
    rows = {x["po_number"]: x for x in r.json()["rows"] if x["kind"] == "po"}
    # Data scope may hide POs from this reader; whatever is visible carries quantities and no value.
    for row in rows.values():
        assert row["total_value"] is None and "bill_status" in row and "invoiced_qty" in row


def test_tracking_is_denied_without_the_purchase_orders_tab(client, db):
    w, _pos = _scenario(client, db)
    r = client.get(TRACKING, params={"bill_status": "billed"}, headers=_h(w.req))  # a requester: PR ticks only
    assert r.status_code == 403, r.text


def test_po_detail_item_lines_carry_invoiced_and_to_invoice_qty(client, db):
    w, pos = _scenario(client, db)
    for key, expected in (("PART", (2, 3)), ("DONE", (3, 0)), ("RNB", (0, 4)), ("NB", (0, 0))):
        r = client.get(f"{PO}/{pos[key].id}", headers=_h(w.admin))
        assert r.status_code == 200, r.text
        line = r.json()["items"][0]
        assert (line["invoiced_qty"], line["to_invoice_qty"]) == expected, key
    # The list carries them too, and a user outside the tab is refused.
    listed = client.get(PO, headers=_h(w.admin))
    assert listed.status_code == 200, listed.text
    by_no = {p["po_number"]: p for p in listed.json()}
    assert by_no["PO-BILL-PART"]["items"][0]["invoiced_qty"] == 2 and by_no["PO-BILL-PART"]["items"][0]["to_invoice_qty"] == 3
    assert client.get(f"{PO}/{pos['PART'].id}", headers=_h(w.req)).status_code == 403
