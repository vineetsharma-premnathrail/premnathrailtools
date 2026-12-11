"""Finance record actions (2026-12-10): edit / delete / undo with Role & Permissions, and the admin override of
posted-document locks. Every undo and admin cancel must leave the trial balance balanced and the asset register in
step with the ledger — reversal + restore, never a silent edit of a posted amount."""
import pytest
from datetime import date

from sqlalchemy import func

from app.modules.accounts import service
from app.modules.accounts.models.asset_accounting import AssetRetirement
from app.modules.accounts.models.ar_transaction import ARTransaction
from app.modules.accounts.models.bank_reconciliation import BankReconciliation
from app.modules.accounts.models.collections import AccountsCollectionNote
from app.modules.accounts.models.fixed_asset import FixedAsset
from app.modules.accounts.models.fx import ExchangeRate
from app.modules.accounts.models.internal_order import InternalOrder
from app.modules.accounts.models.journal_entry import JE_LEDGER_STATUSES, JournalEntry, JournalEntryLine
from app.modules.accounts.models.payment_transaction import PaymentTransaction
from app.modules.accounts.models.vendor_invoice import VendorInvoice
from app.modules.accounts.services import asset_accounting, assets, vouchers
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.tests import test_accounts_asset_fx as _fx_tests
from app.tests.test_accounts_asset_fx import _asset_bill, _master
from app.tests import test_accounts_finance as _fin_tests
from app.tests.test_accounts_finance import _bill, _capital, _headers, _jv, _sale  # noqa: F401

# Shared fixtures re-used from the other Finance test modules.
af = _fx_tests.af
books = _fin_tests.books

API = "/api/v1/accounts"


def _balanced(db) -> None:
    d, c = (db.query(func.coalesce(func.sum(JournalEntryLine.debit_amount), 0), func.coalesce(func.sum(JournalEntryLine.credit_amount), 0))
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .filter(JournalEntry.status.in_(JE_LEDGER_STATUSES)).one())
    assert round(float(d) - float(c), 2) == 0, f"trial balance off: Dr {d} Cr {c}"


def _register_matches_ledger(db) -> None:
    rec = asset_accounting.reconciliation(db, as_of=date(2027, 3, 31))
    assert all(r["ok"] or r["awaiting_capitalisation"] == r["difference"] for r in rec["rows"]), rec["rows"]


def _admin(db) -> User:
    u = User(email="admin@premnathrail.com", name="Admin", role="admin", is_active=True, assigned_apps=["accounts"])
    db.add(u)
    db.commit()
    return u


def _nobody(db) -> User:
    u = User(email="viewer@premnathrail.com", name="Viewer", role="user", is_active=True, assigned_apps=[])
    db.add(u)
    db.commit()
    return u


# ── assets ───────────────────────────────────────────────────────────────

def test_undo_capital_order_settlement_reverses_journal_and_returns_order_to_queue(af, client):
    db = af["db"]
    io = InternalOrder(code="CAP-09", name="Paint booth", order_type="capital", status="in_progress")
    db.add(io)
    db.commit()
    _jv(af, date(2026, 6, 1), "1040", "1121", 90000, dr={"internal_order_id": io.id})
    db.commit()
    a = asset_accounting.settle_internal_order(db, internal_order_id=io.id, settlement_date=date(2026, 6, 30),
                                               data=_master("PB-1", asset_gl_account_id=af["gl"]["1010"].id), amount=None,
                                               user_id=af["maker"].id)
    db.commit()
    assert asset_accounting.capitalisation_queue(db)["capital_orders"] == []
    no = client.post(f"{API}/asset-accounting/assets/{a.id}/undo-capitalisation", headers=_headers(_nobody(db)), json={"reason": "wrong order"})
    assert no.status_code == 403
    r = client.post(f"{API}/asset-accounting/assets/{a.id}/undo-capitalisation", headers=_headers(af["maker"]), json={"reason": "Settled to the wrong order"})
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(FixedAsset, a.id) is None
    assert asset_accounting.capitalisation_queue(db)["capital_orders"][0]["spend_to_settle"] == 90000
    _balanced(db)


def test_undo_capitalisation_refused_once_depreciation_is_posted(af):
    db = af["db"]
    _asset_bill(af)
    line_id = asset_accounting.capitalisation_queue(db)["invoice_lines"][0]["vendor_invoice_line_id"]
    a = asset_accounting.create_asset_from_invoice_line(db, vendor_invoice_line_id=line_id, data=_master(), user_id=af["maker"].id)
    db.commit()
    assets.run_depreciation(db, accounting_period="2026-05", created_by_id=af["maker"].id)
    db.commit()
    from app.modules.accounts.services import record_actions
    try:
        record_actions.undo_capitalisation(db, asset_id=a.id, user=af["maker"], reason="test")
        raise AssertionError("should refuse")
    except ValueError as e:
        assert "Depreciation has been charged" in str(e)
    db.rollback()


def test_undo_partial_and_full_retirement_restore_the_asset_and_balance(af, client):
    db = af["db"]
    _asset_bill(af)
    line_id = asset_accounting.capitalisation_queue(db)["invoice_lines"][0]["vendor_invoice_line_id"]
    a = asset_accounting.create_asset_from_invoice_line(db, vendor_invoice_line_id=line_id, data=_master(quantity=4), user_id=af["maker"].id)
    db.commit()
    before = (a.cost, a.accumulated_depreciation, a.quantity, a.residual_value)
    r1 = asset_accounting.retire_asset(db, asset_id=a.id, retirement_date=date(2026, 9, 30), retirement_type="scrap",
                                       retire_quantity=1, reason="Damaged", user_id=af["maker"].id)
    db.commit()
    r2 = asset_accounting.retire_asset(db, asset_id=a.id, retirement_date=date(2026, 10, 15), retirement_type="scrap",
                                       reason="Obsolete", user_id=af["maker"].id)
    db.commit()
    assert db.get(FixedAsset, a.id).status == "disposed"
    # Out of order: the first one has a later retirement on top.
    early = client.post(f"{API}/asset-accounting/retirements/{r1.id}/undo", headers=_headers(af["maker"]), json={"reason": "Mistake"})
    assert early.status_code == 409 and "later retirement" in early.json()["detail"]
    for r in (r2, r1):
        res = client.post(f"{API}/asset-accounting/retirements/{r.id}/undo", headers=_headers(af["maker"]), json={"reason": "Recorded by mistake"})
        assert res.status_code == 200, res.text
        assert res.json()["status"] == "reversed"
    db.expire_all()
    a = db.get(FixedAsset, a.id)
    assert a.status == "active" and (a.cost, a.accumulated_depreciation, a.quantity, a.residual_value) == before
    assert a.depreciated_up_to is None and a.disposal_journal_entry_id is None
    _balanced(db)
    _register_matches_ledger(db)


def test_undo_disposal_restores_asset(af, client):
    db = af["db"]
    _asset_bill(af)
    line_id = asset_accounting.capitalisation_queue(db)["invoice_lines"][0]["vendor_invoice_line_id"]
    a = asset_accounting.create_asset_from_invoice_line(db, vendor_invoice_line_id=line_id, data=_master(), user_id=af["maker"].id)
    db.commit()
    assets.dispose_asset(db, asset_id=a.id, disposal_date=date(2026, 8, 31), proceeds=100000,
                         proceeds_gl_account_id=af["gl"]["1121"].id, user_id=af["maker"].id)
    db.commit()
    r = client.post(f"{API}/fixed-assets/{a.id}/undo-disposal", headers=_headers(af["maker"]), json={"reason": "Sale fell through"})
    assert r.status_code == 200, r.text
    db.expire_all()
    a = db.get(FixedAsset, a.id)
    assert a.status == "active" and a.accumulated_depreciation == 0 and a.depreciated_up_to is None
    _balanced(db)
    _register_matches_ledger(db)


# ── admin override of posted documents ──────────────────────────────────

def test_admin_cancel_posted_purchase_invoice_reverses_and_is_admin_only(books, client):
    db = books["db"]
    bill = _bill(books, books["v_local"], "PS/ADM/1", 10000)
    service.post_vendor_invoice(db, vendor_invoice_id=bill.id, created_by_id=books["checker"].id)
    db.commit()
    normal = client.post(f"{API}/vendor-invoices/{bill.id}/admin-cancel", headers=_headers(books["maker"]), json={"override_reason": "Duplicate bill entered"})
    assert normal.status_code == 403 and "debit note" in normal.json()["detail"]
    admin = _admin(db)
    short = client.post(f"{API}/vendor-invoices/{bill.id}/admin-cancel", headers=_headers(admin), json={"override_reason": "dup"})
    assert short.status_code == 422
    ok = client.post(f"{API}/vendor-invoices/{bill.id}/admin-cancel", headers=_headers(admin), json={"override_reason": "Duplicate bill entered twice"})
    assert ok.status_code == 200, ok.text
    db.expire_all()
    inv = db.get(VendorInvoice, bill.id)
    assert inv.status == "cancelled" and db.get(JournalEntry, inv.journal_entry_id).status == "reversed"
    assert db.query(AuditLog).filter(AuditLog.action == "admin_override_delete", AuditLog.entity_id == bill.id).count() == 1
    _balanced(db)


def test_admin_cancel_refused_while_a_payment_is_settled(books, client):
    db = books["db"]
    bill = _bill(books, books["v_local"], "PS/ADM/2", 10000)
    service.post_vendor_invoice(db, vendor_invoice_id=bill.id, created_by_id=books["checker"].id)
    db.commit()
    _capital(books)
    vouchers.create_voucher(db, payment_type="vendor", bank_account_id=books["bank"].id, amount=5000, payment_mode="neft",
                            payment_date=date(2026, 7, 20), vendor_id=books["v_local"].id, created_by_id=books["checker"].id,
                            allocations=[{"target_type": "vendor_invoice", "target_id": bill.id, "amount": 5000}])
    db.commit()
    r = client.post(f"{API}/vendor-invoices/{bill.id}/admin-cancel", headers=_headers(_admin(db)), json={"override_reason": "Duplicate bill entered twice"})
    assert r.status_code == 409 and "settled against" in r.json()["detail"]


def test_sales_invoice_with_irn_refused_even_for_admin(books, client):
    db = books["db"]
    inv = _sale(books, books["c_local"], 20000)
    admin_user = _admin(db)
    inv.irn = "a" * 64
    db.commit()
    r = client.post(f"{API}/ar-transactions/{inv.id}/admin-cancel", headers=_headers(admin_user), json={"override_reason": "Wrong customer billed"})
    assert r.status_code == 409 and "IRN" in r.json()["detail"]
    inv.irn = None
    db.commit()
    ok = client.post(f"{API}/ar-transactions/{inv.id}/admin-cancel", headers=_headers(admin_user),
                     json={"override_reason": "Wrong customer billed"})
    assert ok.status_code == 200, ok.text
    db.expire_all()
    assert db.get(ARTransaction, inv.id).status == "cancelled"
    _balanced(db)


# ── bank reconciliation ─────────────────────────────────────────────────

def test_cancel_and_reopen_reconciliation_unticks_vouchers(books, client):
    db = books["db"]
    _capital(books, 50000, date(2026, 7, 1))
    p = vouchers.create_voucher(db, payment_type="expense", bank_account_id=books["bank"].id, amount=1000, payment_mode="neft",
                                payment_date=date(2026, 7, 5), created_by_id=books["maker"].id,
                                lines=[{"gl_account_id": books["gl"]["5230"].id, "amount": 1000}])
    db.commit()
    recon = service.create_bank_reconciliation(db, bank_account_id=books["bank"].id, statement_date=date(2026, 7, 31),
                                               statement_balance=50000, created_by_id=books["maker"].id)
    db.commit()
    service.mark_payments_reconciled(db, bank_reconciliation_id=recon.id, payment_transaction_ids=[p.id])
    recon.status = "completed"
    db.commit()
    h = _headers(books["maker"])
    r = client.post(f"{API}/bank-reconciliations/{recon.id}/reopen", headers=h, json={"reason": "Ticked a wrong cheque"})
    assert r.status_code == 200 and r.json()["status"] == "in_progress", r.text
    r = client.post(f"{API}/bank-reconciliations/{recon.id}/cancel", headers=h, json={"reason": "Statement was the wrong month"})
    assert r.status_code == 200 and r.json()["status"] == "cancelled", r.text
    db.expire_all()
    assert db.get(PaymentTransaction, p.id).reconciliation_status == "pending"
    assert db.get(BankReconciliation, recon.id).status == "cancelled"
    _balanced(db)


# ── collection notes ────────────────────────────────────────────────────

def test_collection_note_own_same_day_edit_other_user_needs_admin(books, client):
    db = books["db"]
    n = AccountsCollectionNote(customer_id=books["c_local"].id, note_type="call", note_date=date.today(), remarks="Spoke to AO",
                               created_by_id=books["maker"].id)
    db.add(n)
    db.commit()
    own = client.patch(f"{API}/collections/notes/{n.id}", headers=_headers(books["maker"]), json={"remarks": "Spoke to the AO, pays Friday"})
    assert own.status_code == 200 and own.json()["remarks"] == "Spoke to the AO, pays Friday", own.text
    other = client.post(f"{API}/collections/notes/{n.id}/delete", headers=_headers(books["checker"]), json={})
    assert other.status_code == 403
    admin = client.post(f"{API}/collections/notes/{n.id}/delete", headers=_headers(_admin(db)), json={"override_reason": "Entered on the wrong customer"})
    assert admin.status_code == 200, admin.text
    db.expire_all()
    assert db.get(AccountsCollectionNote, n.id) is None


# ── masters ──────────────────────────────────────────────────────────────

def test_exchange_rate_delete_only_when_unused(af, client):
    db = af["db"]
    used = ExchangeRate(currency="USD", rate_date=date(2026, 5, 1), rate_type="bank", rate=83.5)
    free = ExchangeRate(currency="USD", rate_date=date(2026, 6, 1), rate_type="bank", rate=84.0)
    db.add_all([used, free])
    db.commit()
    bill = service.create_vendor_invoice(db, vendor_id=af["v_us"].id, invoice_number="OH/1", invoice_date=date(2026, 5, 10),
                                         created_by_id=af["maker"].id, currency="USD", exchange_rate=83.5,
                                         lines=[{"description": "Pump", "quantity": 1, "rate": 1000, "gst_rate": 0, "gl_account_id": af["gl"]["5001"].id}])
    db.commit()
    assert bill.exchange_rate == 83.5
    h = _headers(af["maker"])
    r = client.delete(f"{API}/fx/rates/{used.id}", headers=h)
    assert r.status_code == 409 and "OH/1" in r.json()["detail"]
    assert client.delete(f"{API}/fx/rates/{free.id}", headers=h).status_code == 200
    assert client.delete(f"{API}/fx/rates/{free.id}", headers=_headers(_nobody(db))).status_code == 403


def test_retirement_rows_keep_an_undo_snapshot(af):
    db = af["db"]
    _asset_bill(af)
    line_id = asset_accounting.capitalisation_queue(db)["invoice_lines"][0]["vendor_invoice_line_id"]
    a = asset_accounting.create_asset_from_invoice_line(db, vendor_invoice_line_id=line_id, data=_master(), user_id=af["maker"].id)
    db.commit()
    r = asset_accounting.retire_asset(db, asset_id=a.id, retirement_date=date(2026, 7, 31), retirement_type="scrap", reason="Burnt", user_id=af["maker"].id)
    db.commit()
    assert db.get(AssetRetirement, r.id).undo_snapshot["cost"] == 500000


def test_admin_cancel_releases_service_request_billing(books, client):
    """A service request billed on the cancelled invoice goes back to 'to bill' at once."""
    from app.modules.erp.models.project import Project
    from app.modules.erp.models.service_request import ServiceRequest
    db = books["db"]
    inv = _sale(books, books["c_local"], 12000)
    m = Project(serial_number="RA-SR-M-1", created_by_id=None)
    db.add(m)
    db.flush()
    sr = ServiceRequest(request_number="SR-RA-1", project_id=m.id, issue_title="Pump repair", is_chargeable=True,
                        ar_transaction_id=inv.id, invoice_number=inv.invoice_number, billing_status="invoiced")
    db.add(sr)
    db.commit()
    r = client.post(f"{API}/ar-transactions/{inv.id}/admin-cancel", headers=_headers(_admin(db)),
                    json={"override_reason": "Billed to the wrong customer"})
    assert r.status_code == 200, r.text
    db.expire_all()
    sr = db.get(ServiceRequest, sr.id)
    assert sr.ar_transaction_id is None and sr.invoice_number is None and sr.billing_status == "to_bill"
    _balanced(db)


def test_reversal_refused_when_bumped_date_is_closed(books):
    """_reverse checks the date it really posts on, not only the one it was given."""
    from app.modules.accounts.models.period_close import PeriodClose
    from app.modules.accounts.services import record_actions
    from app.modules.accounts.services import fiscal
    db = books["db"]
    je = _capital(books, 1000, date(2026, 8, 3))
    jid = je.id if hasattr(je, "id") else je
    jrow = db.get(record_actions.JournalEntry, jid)
    db.add(PeriodClose(accounting_period=fiscal.period_of(jrow.posting_date), status="closed"))
    db.flush()
    with pytest.raises(ValueError, match="isn't open for posting"):
        record_actions._reverse(db, jrow.id, reason="test", user_id=books["maker"].id, on=date(2026, 7, 1))
    db.rollback()


def test_note_same_day_uses_indian_calendar():
    """A note written at 00:30 IST (still the previous day in UTC) counts as written today."""
    from datetime import datetime, time, timedelta, timezone
    from types import SimpleNamespace
    from app.core.reporting.dates import today_ist
    from app.modules.accounts.services import record_actions
    ist = timezone(timedelta(hours=5, minutes=30))
    early = datetime.combine(today_ist(), time(0, 30), tzinfo=ist).astimezone(timezone.utc).replace(tzinfo=None)
    note = SimpleNamespace(note_type="call", dunning_letter_id=None, created_at=early, note_date=today_ist(), created_by_id=7)
    assert record_actions._note_lock(note, SimpleNamespace(id=7)) is None
    note.created_at = early - timedelta(hours=1)  # 23:30 IST yesterday
    assert "only on the day" in record_actions._note_lock(note, SimpleNamespace(id=7))
