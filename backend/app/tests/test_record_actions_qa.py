"""QA cross-check of the 2026-12-10 edit / delete / cancel / reverse change set.

The builders' own tests (test_*_record_actions.py) prove each happy path. These add the risk paths they left out:
  * stock reversals that must NOT leave a negative or half-moved balance (transfer, return, quality reopen),
  * a reversal done twice,
  * an admin override a normal user (even a store manager / finance manager) must not reach,
  * finance undo / cancel that must leave the trial balance balanced and the invoice due amount restored,
  * a refused override that must leave no 'override done' audit row behind,
  * cancelling an RFQ after a PO was already made on it.
Only new tests live here; no shared fixture is changed."""
from datetime import date

from sqlalchemy import func

from app.modules.accounts import service
from app.modules.accounts.models.ar_transaction import ARTransaction
from app.modules.accounts.models.journal_entry import JE_LEDGER_STATUSES, JournalEntry, JournalEntryLine
from app.modules.accounts.models.vendor_invoice import VendorInvoice
from app.modules.accounts.services import notes
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.p2p.models.rfq import RFQ
from app.modules.store.models.stock_balance import StoreStockBalance
from app.modules.store.services.stock_ledger import post_stock_transaction
from app.tests import test_accounts_finance as _fin
from app.tests.test_accounts_finance import _bill, _capital, _headers, _sale  # noqa: F401
from app.tests.test_cov_controls_store import API as STORE, _h, _issue, _on_hand, _return as _issue_return, _seed_stock, _user, env  # noqa: F401 — env is a fixture
from app.tests.test_mm_po_split_amend_quotes import (  # noqa: F401 — `setup` is a fixture
    _quoted_and_awarded, _upload_po, setup,
)
from app.tests.test_p2p_requests import _sqlite_number_series, auth_header  # noqa: F401 — autouse fixture
from app.tests.test_quality_record_actions import _manual_lot, _record_and_submit, people  # noqa: F401 — `people` is a fixture
from app.tests.test_quality_phase1 import balance, hdr
from app.tests.test_quality_record_actions import L as QUALITY_LOTS
from app.tests.test_store_plant_access import API as STORE_API, setup as store_setup  # noqa: F401 — fixture
from app.tests.test_store_transfer_flow import _approve as _approve_transfer, _bal

books = _fin.books  # the Finance fixture (chart of accounts, maker / checker, vendors, customers)
ACC = "/api/v1/accounts"
RFQS = "/api/v1/p2p/rfqs"
RET = f"{STORE}/material-returns"
ADJ = f"{STORE}/stock-adjustments"


def _trial_balanced(db) -> None:
    d, c = (db.query(func.coalesce(func.sum(JournalEntryLine.debit_amount), 0), func.coalesce(func.sum(JournalEntryLine.credit_amount), 0))
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .filter(JournalEntry.status.in_(JE_LEDGER_STATUSES)).one())
    assert round(float(d) - float(c), 2) == 0, f"trial balance off: Dr {d} Cr {c}"


def _overrides(db, action: str, entity_id: int | None = None, entity_type: str | None = None) -> int:
    db.expire_all()
    q = db.query(AuditLog).filter(AuditLog.action == f"admin_override_{action}")
    if entity_id is not None:
        q = q.filter(AuditLog.entity_id == entity_id)
    if entity_type is not None:
        q = q.filter(AuditLog.entity_type == entity_type)
    return q.count()


def _finance_admin(db) -> User:
    u = User(email="qa.fin.admin@premnathrail.com", name="QA Admin", role="admin", is_active=True, assigned_apps=["accounts"])
    db.add(u)
    db.commit()
    return u


# ══════════════════════════ Store: transfers ══════════════════════════

def _dispatched_transfer(client, s, qty=4):
    t = client.post(f"{STORE_API}/stock-transfers", json={"from_location_id": s["s1"].id, "to_location_id": s["s2"].id, "reason": "Unit 2 shortage",
                                                        "items": [{"item_id": s["item"].id, "quantity": qty}]}, headers=s["admin"])
    assert t.status_code == 200, t.text
    tid = t.json()["id"]
    assert _approve_transfer(client, s["keeper"], tid).status_code == 200
    d = client.post(f"{STORE_API}/stock-transfers/{tid}/dispatch", json={}, headers=s["keeper"])
    assert d.status_code == 200, d.text
    return tid


def test_transfer_reverse_in_transit_is_admin_only_restores_sender_and_cannot_run_twice(client, db, store_setup):  # noqa: F811
    s = store_setup
    tid = _dispatched_transfer(client, s, 4)
    assert (_bal(db, s["item"].id, s["s1"].id), _bal(db, s["item"].id, s["s2"].id)) == (6, 10)
    url = f"{STORE_API}/stock-transfers/{tid}/reverse"
    # The sending store's manager (a normal Store user, not an admin) must not reach the override.
    no = client.post(url, json={"reason": "Dispatched to the wrong plant"}, headers=s["keeper"])
    assert no.status_code == 403 and "Only a portal admin" in no.json()["detail"]
    assert (_bal(db, s["item"].id, s["s1"].id), _bal(db, s["item"].id, s["s2"].id)) == (6, 10)
    assert client.post(url, json={"reason": "short"}, headers=s["admin"]).status_code == 422
    ok = client.post(url, json={"reason": "Dispatched to the wrong plant"}, headers=s["admin"])
    assert ok.status_code == 200 and ok.json()["status"] == "reversed", ok.text
    assert (_bal(db, s["item"].id, s["s1"].id), _bal(db, s["item"].id, s["s2"].id)) == (10, 10)
    # Second reverse: refused, stock not credited twice.
    again = client.post(url, json={"reason": "Dispatched to the wrong plant"}, headers=s["admin"])
    assert again.status_code == 409
    assert _bal(db, s["item"].id, s["s1"].id) == 10
    # A reversed transfer can't be received any more (it would invent 4 units at the destination).
    rc = client.post(f"{STORE_API}/stock-transfers/{tid}/receive", json={}, headers=s["keeper2"])
    assert rc.status_code == 409
    assert _bal(db, s["item"].id, s["s2"].id) == 10


def test_transfer_reverse_after_receipt_refused_when_destination_already_used_the_stock(client, db, store_setup):  # noqa: F811
    s = store_setup
    tid = _dispatched_transfer(client, s, 4)
    assert client.post(f"{STORE_API}/stock-transfers/{tid}/receive", json={}, headers=s["keeper2"]).status_code == 200
    assert _bal(db, s["item"].id, s["s2"].id) == 14
    used = client.post(f"{STORE_API}/material-issues", json={"location_id": s["s2"].id, "issue_type": "production",
                                                             "items": [{"item_id": s["item"].id, "quantity": 12}]}, headers=s["keeper2"])
    assert used.status_code == 200, used.text
    assert _bal(db, s["item"].id, s["s2"].id) == 2
    r = client.post(f"{STORE_API}/stock-transfers/{tid}/reverse", json={"reason": "Received on the wrong plant by mistake"}, headers=s["admin"])
    assert r.status_code == 409 and "Nothing was changed" in r.json()["detail"], r.text
    # Neither store moved, and the transfer is still 'received' (no half-reversal).
    assert (_bal(db, s["item"].id, s["s1"].id), _bal(db, s["item"].id, s["s2"].id)) == (6, 2)
    got = client.get(f"{STORE_API}/stock-transfers/{tid}", headers=s["admin"]).json()
    assert got["status"] == "received"
    assert _overrides(db, "reverse", tid) == 0, "a refused reversal must not leave an 'override done' audit row"


# ══════════════════════════ Store: material return ══════════════════════════

def _approved_return(client, env, issue_id, qty):  # noqa: F811
    r = _issue_return(client, env, issue_id, qty)
    assert r.status_code == 200, r.text
    ret = r.json()
    if ret["status"] == "pending_approval":
        ok = client.post(f"{RET}/{ret['id']}/approve", json={}, headers=_h(env["manager"]))
        assert ok.status_code == 200, ok.text
        ret = ok.json()
    return ret


def _store_admin(db, tag):
    a = _user(db, f"qa.{tag}.admin@premnathrail.com")
    a.role = "admin"
    db.commit()
    return a


def test_return_reversal_refused_when_returned_stock_was_issued_again_and_stock_never_goes_negative(client, db, env):  # noqa: F811
    _seed_stock(client, env, 10)
    issue = _issue(client, env, 8)                       # on hand 2
    ret = _approved_return(client, env, issue["id"], 3)  # on hand 5
    assert _on_hand(db, env) == 5
    _issue(client, env, 5)                               # the returned material is used again -> 0
    assert _on_hand(db, env) == 0
    r = client.post(f"{RET}/{ret['id']}/reverse", json={"reason": "Returned against the wrong issue"}, headers=_h(_store_admin(db, "rv")))
    assert r.status_code == 409 and "Nothing was changed" in r.json()["detail"], r.text
    assert _on_hand(db, env) == 0                        # not -3
    still = client.get(f"{RET}/{ret['id']}", headers=_h(env["manager"])).json()
    assert still["status"] == "approved"


def test_return_reversal_frees_the_issue_quantity_but_only_once(client, db, env):  # noqa: F811
    _seed_stock(client, env, 10)
    issue = _issue(client, env, 4)                       # on hand 6
    ret = _approved_return(client, env, issue["id"], 4)  # on hand 10, issue fully returned
    assert _on_hand(db, env) == 10
    over = _issue_return(client, env, issue["id"], 1)    # nothing left to return against this issue
    assert over.status_code in (400, 409, 422), over.text
    admin = _store_admin(db, "rf")
    body = {"reason": "Return was entered twice by mistake"}
    assert client.post(f"{RET}/{ret['id']}/reverse", json=body, headers=_h(env["manager"])).status_code == 403  # store manager, not admin
    assert client.post(f"{RET}/{ret['id']}/reverse", json=body, headers=_h(admin)).status_code == 200
    assert _on_hand(db, env) == 6
    assert client.post(f"{RET}/{ret['id']}/reverse", json=body, headers=_h(admin)).status_code == 409
    assert _on_hand(db, env) == 6                        # not 2: reversing twice must not take the stock out twice
    again = _issue_return(client, env, issue["id"], 4)   # the cap was released, a correct return can be made
    assert again.status_code == 200, again.text


# ══════════════════════════ Store: adjustment cancel ══════════════════════════

def test_adjustment_cancel_needs_creator_or_delete_tick(client, db, env):  # noqa: F811
    from app.tests.test_cov_controls_store import _adjust
    _seed_stock(client, env, 10)
    adj = _adjust(client, env, env["keeper"], env["manager"], qty=3).json()
    other = _user(db, "qa.adjother@premnathrail.com")
    other.granular_permissions = ["store:adjustments:view", "store:adjustments:edit"]  # no Delete tick
    db.commit()
    r = client.post(f"{ADJ}/{adj['id']}/cancel", json={"reason": "Not mine to cancel"}, headers=_h(other))
    assert r.status_code == 403 and "Store › Adjustments › Delete" in r.json()["detail"], r.text
    e = client.put(f"{ADJ}/{adj['id']}", json={"location_id": env["loc"].id, "approved_by_id": env["manager"].id, "reason": "x",
                                               "items": [{"item_id": env["item"].id, "actual_quantity": 9}]}, headers=_h(env["clerk"]))
    assert e.status_code in (403, 404), e.text  # someone else's pending document is not editable by a plain Store user
    assert client.get(f"{ADJ}/{adj['id']}", headers=_h(env["keeper"])).json()["status"] == "pending_approval"
    assert _on_hand(db, env) == 10


# ══════════════════════════ Quality: reopen after the stock moved on ══════════════════════════

def test_quality_reopen_refused_or_safe_when_accepted_stock_was_already_issued(client, db, people):  # noqa: F811
    lot, item, loc = _manual_lot(client, db, people)
    _record_and_submit(client, lot, people["insp"])
    assert client.post(f"{QUALITY_LOTS}/{lot['id']}/decision", json={"decision": "accept"}, headers=hdr(people["head"])).status_code == 200
    b = balance(db, item, loc)
    assert (b.quality_qty, b.on_hand_qty) == (0, 20)
    # 15 of the 20 units leave the store: only 5 are Free any more, the reopen would need 10 back in Quality.
    post_stock_transaction(db, item_id=item.id, location_id=loc.id, transaction_type="issue", quantity=15)
    db.commit()
    r = client.post(f"{QUALITY_LOTS}/{lot['id']}/admin-reopen", json={"override_reason": "Wrong lot was accepted by mistake"}, headers=hdr(people["admin"]))
    b = balance(db, item, loc)
    assert b.on_hand_qty >= 0 and b.quality_qty >= 0, f"negative stock after reopen: on_hand {b.on_hand_qty}, quality {b.quality_qty}"
    assert r.status_code in (409, 422), f"reopen should be refused while the accepted stock is gone, got {r.status_code}: {r.text}"
    assert (b.quality_qty, b.on_hand_qty) == (0, 5)
    assert client.get(f"{QUALITY_LOTS}/{lot['id']}", headers=hdr(people["admin"])).json()["status"] == "decision_made"


def test_quality_double_reopen_is_refused_and_stock_moves_once(client, db, people):  # noqa: F811
    lot, item, loc = _manual_lot(client, db, people)
    _record_and_submit(client, lot, people["insp"])
    assert client.post(f"{QUALITY_LOTS}/{lot['id']}/decision", json={"decision": "accept"}, headers=hdr(people["head"])).status_code == 200
    body = {"override_reason": "Wrong lot was accepted by mistake"}
    assert client.post(f"{QUALITY_LOTS}/{lot['id']}/admin-reopen", json=body, headers=hdr(people["admin"])).status_code == 200
    b = balance(db, item, loc)
    assert (b.quality_qty, b.on_hand_qty) == (10, 10)
    second = client.post(f"{QUALITY_LOTS}/{lot['id']}/admin-reopen", json=body, headers=hdr(people["admin"]))
    assert second.status_code == 409 and "no usage decision" in second.json()["detail"], second.text
    b = balance(db, item, loc)
    assert (b.quality_qty, b.on_hand_qty) == (10, 10)
    assert _overrides(db, "reopen", lot["id"]) == 1


# ══════════════════════════ Finance ══════════════════════════

def test_cancel_posted_credit_note_restores_invoice_due_balances_books_and_cannot_repeat(books, client):
    db = books["db"]
    inv = _sale(books, books["c_local"], 100000)
    cn = notes.create_party_note(db, note_type="credit_note", note_date=date(2026, 7, 20), ar_transaction_id=inv.id,
                                 lines=[{"description": "Return 1 unit", "quantity": 1, "rate": 20000, "gst_rate": 18}], created_by_id=books["maker"].id)
    notes.post_party_note(db, party_note_id=cn.id, posted_by_id=books["checker"].id)
    db.commit()
    db.refresh(inv)
    assert inv.amount_due == 118000 - 23600
    url = f"{ACC}/notes/{cn.id}/admin-cancel"
    # A finance manager who is not a portal admin can't override the lock.
    no = client.post(url, headers=_headers(books["maker"]), json={"override_reason": "Raised against the wrong invoice"})
    assert no.status_code == 403
    admin = _finance_admin(db)
    assert client.post(url, headers=_headers(admin), json={"override_reason": "short"}).status_code == 422
    ok = client.post(url, headers=_headers(admin), json={"override_reason": "Raised against the wrong invoice"})
    assert ok.status_code == 200, ok.text
    db.expire_all()
    assert db.get(ARTransaction, inv.id).amount_due == 118000, "the invoice must owe the full amount again once its credit note is cancelled"
    _trial_balanced(db)
    again = client.post(url, headers=_headers(admin), json={"override_reason": "Raised against the wrong invoice"})
    assert again.status_code == 409
    _trial_balanced(db)


def test_refused_admin_cancel_leaves_no_audit_row_and_double_cancel_reverses_once(books, client):
    db = books["db"]
    bill = _bill(books, books["v_local"], "PS/QA/1", 10000)
    service.post_vendor_invoice(db, vendor_invoice_id=bill.id, created_by_id=books["checker"].id)
    db.commit()
    dn = notes.create_party_note(db, note_type="debit_note", note_date=date(2026, 7, 20), vendor_invoice_id=bill.id,
                                 lines=[{"description": "Short supply", "quantity": 1, "rate": 1000, "gst_rate": 18}], created_by_id=books["maker"].id)
    notes.post_party_note(db, party_note_id=dn.id, posted_by_id=books["checker"].id)
    db.commit()
    admin = _finance_admin(db)
    url = f"{ACC}/vendor-invoices/{bill.id}/admin-cancel"
    body = {"override_reason": "Duplicate bill entered twice"}
    # A debit note (settled against the bill) blocks the cancel, even for an admin ...
    r = client.post(url, headers=_headers(admin), json=body)
    assert r.status_code == 409, r.text
    # ... and nothing was changed: still posted, journal still live, and no "override done" audit line.
    db.expire_all()
    inv = db.get(VendorInvoice, bill.id)
    assert inv.status == "posted" and db.get(JournalEntry, inv.journal_entry_id).status == "posted"
    assert _overrides(db, "delete", bill.id, "vendor_invoice") == 0
    _trial_balanced(db)
    # Remove the blocker (admin cancels the debit note), then cancel the bill - and a second cancel must not reverse again.
    assert client.post(f"{ACC}/notes/{dn.id}/admin-cancel", headers=_headers(admin), json=body).status_code == 200
    ok = client.post(url, headers=_headers(admin), json=body)
    assert ok.status_code == 200, ok.text
    reversals_after_first = db.query(JournalEntry).filter(JournalEntry.status == "reversed").count()
    second = client.post(url, headers=_headers(admin), json=body)
    assert second.status_code == 409
    db.expire_all()
    assert db.query(JournalEntry).filter(JournalEntry.status == "reversed").count() == reversals_after_first
    assert _overrides(db, "delete", bill.id, "vendor_invoice") == 1
    _trial_balanced(db)


def test_finance_admin_cancel_needs_the_delete_tick_even_for_a_finance_user_without_it(books, client):
    db = books["db"]
    bill = _bill(books, books["v_local"], "PS/QA/2", 5000)
    service.post_vendor_invoice(db, vendor_invoice_id=bill.id, created_by_id=books["checker"].id)
    db.commit()
    viewer = User(email="qa.fin.view@premnathrail.com", name="Viewer", role="user", is_active=True, assigned_apps=["accounts"],
                  granular_permissions=["accounts:purchase_invoices:view"])
    db.add(viewer)
    db.commit()
    r = client.post(f"{ACC}/vendor-invoices/{bill.id}/admin-cancel", headers=_headers(viewer), json={"override_reason": "Duplicate bill entered twice"})
    assert r.status_code == 403
    db.expire_all()
    assert db.get(VendorInvoice, bill.id).status == "posted"
    assert _overrides(db, "delete", bill.id, "vendor_invoice") == 0


# ══════════════════════════ Procurement: cancel after a PO exists ══════════════════════════

def test_rfq_cancel_refused_for_everyone_once_a_po_was_made_on_it(client, db, setup):  # noqa: F811
    s = setup
    _quoted_and_awarded(client, s)
    po, _loc = _upload_po(client, s, s["v2"])
    url = f"{RFQS}/{s['rfq'].id}/cancel"
    body = {"reason": "Requirement changed by customer", "override_reason": "Emergency fix requested by the owner"}
    for who in ("buyer", "admin"):
        r = client.post(url, json=body, headers=auth_header(s[who]))
        assert r.status_code == 409 and "already has PO" in r.json()["detail"], f"{who}: {r.status_code} {r.text}"
    db.expire_all()
    assert db.get(RFQ, s["rfq"].id).status != "cancelled"
    assert _overrides(db, "cancel", s["rfq"].id) == 0
