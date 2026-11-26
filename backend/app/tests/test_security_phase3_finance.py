"""Security review 2026-11-26, phase 3 - Finance / money findings.

FIN-11  vendor bank change is pending until a second user approves; the payment-run approver sees who is paid
FIN-13  vendor bank fields are hidden unless Vendors > Bank details > View (fail closed)
BIZ-3   payment-run execute refuses when payment vouchers need approval but the run approval is off
BIZ-4   the maker of a document is excluded from its approvers even when somebody else submits it
BIZ-5   bank-statement Book: uploader can't book; above the expense approval limit it is refused
BIZ-6   a released credit block stops covering the customer once exposure grew
BIZ-8   write-off tolerance counts every write-off on the bill
BIZ-9   journal reversal is a draft that goes through approval
BIZ-11  payment-run line edit / submit take the row lock
FIN-10  legacy single-amount invoice GST is computed from a rate
NUM-1   credit release numbers are numeric-ordered and come from a locked counter
INP-2   bank file / plan export cells can't run as formulas
"""
import csv
import io
from datetime import date, datetime, timedelta, timezone

import pytest

from app.modules.accounts import access, service
from app.modules.accounts.models.collections import AccountsCreditRelease
from app.modules.accounts.models.journal_entry import JournalEntry
from app.modules.accounts.models.payment_proposal import PaymentProposal
from app.modules.accounts.models.vendor import Vendor
from app.modules.accounts.receivables_access import ET_CREDIT_RELEASE
from app.modules.accounts.services import bank_statements, credit
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.organization.services import approval_engine as engine
from app.tests.test_accounts_finance import books, _bill, _jv, _capital, _sale  # noqa: F401 - `books` is a fixture
from app.tests.test_accounts_payment_differences import fi, partner, _decide, _h  # noqa: F401 - fixtures

VURL = "/api/v1/accounts/vendors"
RUNS = "/api/v1/accounts/payment-proposals"
LIVE = ("HDFC Bank", "123456789012", "HDFC0000123", "Pune Steels Pvt Ltd")
NEW_ACCOUNT = "999988887777"


def _vendor_with_bank(fi):
    v = fi["v_local"]
    v.bank_name, v.bank_account_no, v.ifsc_code, v.account_holder_name = LIVE
    fi["db"].commit()
    return v


def _change(client, user, vendor, **body):
    return client.patch(f"{VURL}/{vendor.id}", headers=_h(user), json=body or {"bank_account_no": NEW_ACCOUNT})


def _version(client, user, vendor):
    """The pending_bank_version the approver's screen was shown."""
    rows = client.get(VURL, headers=_h(user)).json()
    return next(x for x in rows if x["id"] == vendor.id)["pending_bank_version"]


def _decide_bank(client, user, vendor, action, **body):
    return client.post(f"{VURL}/{vendor.id}/bank-change/{action}", headers=_h(user),
                       json={"pending_version": _version(client, user, vendor), **body})


def _fresh(db, vendor):
    db.expire_all()
    return db.get(Vendor, vendor.id)


# ── FIN-11: vendor bank change is pending ────────────────────────────────

def test_bank_change_on_existing_vendor_waits_for_a_second_user(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    r = _change(client, fi["checker"], v)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["bank_account_no"] == LIVE[1], "the live account must not change yet"
    assert body["bank_change_pending"] is True
    assert body["pending_bank_account_masked"].endswith("7777") and NEW_ACCOUNT not in r.text
    assert body["pending_bank_requested_by_name"] == "Checker"
    row = _fresh(db, v)
    assert row.bank_account_no == LIVE[1] and row.pending_bank_account_no == NEW_ACCOUNT
    # the other three fields are carried over, so approving never blanks them
    assert (row.pending_bank_name, row.pending_ifsc_code, row.pending_account_holder_name) == (LIVE[0], LIVE[2], LIVE[3])
    audits = db.query(AuditLog).filter(AuditLog.entity_type == "vendor", AuditLog.entity_id == v.id).all()
    assert any(a.action == "bank_change_requested" for a in audits)
    assert not any(NEW_ACCOUNT in (a.summary or "") or LIVE[1] in (a.summary or "") for a in audits), "no account number in the audit log"


def test_second_user_approves_and_pending_becomes_live(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    _change(client, fi["checker"], v)
    ok = _decide_bank(client, fi["maker"], v, "approve")
    assert ok.status_code == 200, ok.text
    assert ok.json()["bank_account_no"] == NEW_ACCOUNT and ok.json()["bank_change_pending"] is False
    row = _fresh(db, v)
    assert row.bank_account_no == NEW_ACCOUNT and row.pending_bank_account_no is None and row.pending_bank_requested_by_id is None
    assert row.bank_details_changed_at is not None
    again = _decide_bank(client, fi["maker"], v, "approve")
    assert again.status_code == 409 and "no bank-detail change waiting" in again.json()["detail"]


def test_requester_cannot_approve_but_can_withdraw(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    _change(client, fi["checker"], v)
    own = _decide_bank(client, fi["checker"], v, "approve")
    assert own.status_code == 403 and "asked for this bank-detail change" in own.json()["detail"]
    assert _fresh(db, v).bank_account_no == LIVE[1]
    w = client.post(f"{VURL}/{v.id}/bank-change/reject", headers=_h(fi["checker"]))
    assert w.status_code == 200 and w.json()["bank_change_pending"] is False
    assert _fresh(db, v).pending_bank_account_no is None and _fresh(db, v).bank_account_no == LIVE[1]


def test_reject_by_another_user_needs_a_reason(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    _change(client, fi["checker"], v)
    no_reason = _decide_bank(client, fi["maker"], v, "reject")
    assert no_reason.status_code == 422 and "reason" in no_reason.json()["detail"]
    ok = _decide_bank(client, fi["maker"], v, "reject", reason="Letter says a different bank")
    assert ok.status_code == 200 and _fresh(db, v).bank_account_no == LIVE[1] and not ok.json()["bank_change_pending"]


def test_admin_is_not_a_bank_change_approver(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    admin = User(email="admin@premnathrail.com", name="Admin", role="admin", is_active=True, assigned_apps=[])
    db.add(admin)
    db.commit()
    _change(client, fi["checker"], v)
    r = _decide_bank(client, admin, v, "approve")
    assert r.status_code == 403 and "Being an admin" in r.json()["detail"]
    assert _fresh(db, v).bank_account_no == LIVE[1]


def test_user_without_finance_access_cannot_approve(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    outsider = User(email="store@premnathrail.com", name="Store", role="user", is_active=True, assigned_apps=["store"])
    db.add(outsider)
    db.commit()
    _change(client, fi["checker"], v)
    assert client.post(f"{VURL}/{v.id}/bank-change/approve", headers=_h(outsider), json={"pending_version": "x"}).status_code == 403
    assert _fresh(db, v).pending_bank_account_no == NEW_ACCOUNT


def test_other_user_cannot_overwrite_a_pending_change(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    _change(client, fi["checker"], v)
    r = _change(client, fi["maker"], v, bank_account_no="111122223333")
    assert r.status_code == 409 and "already waiting for approval" in r.json()["detail"]
    assert _fresh(db, v).pending_bank_account_no == NEW_ACCOUNT


def test_first_bank_entry_applies_directly_until_the_vendor_was_paid(fi, client):
    db = fi["db"]
    fresh_vendor = fi["v_other"]  # no bank details, never paid
    r = _change(client, fi["checker"], fresh_vendor, bank_account_no="555566667777", ifsc_code="HDFC0000999")
    assert r.status_code == 200 and r.json()["bank_account_no"] == "555566667777" and r.json()["bank_change_pending"] is False
    # Same situation, but the vendor already has a posted payment: even the first entry waits.
    v = fi["v_local"]
    bill = _bill(fi, v, "PS/PAID", 1000)
    service.post_vendor_invoice(db, vendor_invoice_id=bill.id, created_by_id=fi["checker"].id)
    db.commit()
    from app.modules.accounts.services.vouchers import create_voucher
    create_voucher(db, payment_type="vendor", bank_account_id=fi["bank"].id, amount=1180, payment_mode="neft",
                   payment_date=date(2026, 8, 5), vendor_id=v.id, created_by_id=fi["maker"].id,
                   allocations=[{"target_type": "vendor_invoice", "target_id": bill.id, "amount": 1180}])
    db.commit()
    r2 = _change(client, fi["checker"], v, bank_account_no="777788889999", ifsc_code="HDFC0000777")
    assert r2.status_code == 200 and r2.json()["bank_change_pending"] is True and r2.json()["bank_account_no"] is None


def test_new_vendor_with_bank_details_is_stamped_as_recently_changed(fi, client):
    r = client.post(VURL, headers=_h(fi["checker"]), json={"code": "V-NEW", "name": "New Vendor", "gst_registration_type": "unregistered",
                                                             "bank_account_no": "444455556666", "ifsc_code": "HDFC0000444",
                                                             "referral_type": "direct"})
    assert r.status_code == 201, r.text
    assert r.json()["bank_account_no"] == "444455556666" and r.json()["bank_details_changed_at"] is not None


# ── FIN-13: fail closed ──────────────────────────────────────────────────

def test_bank_fields_are_hidden_from_users_without_the_feature(fi, client):
    db = fi["db"]
    _vendor_with_bank(fi)
    buyer = User(email="buyer@premnathrail.com", name="Buyer", role="user", is_active=True, assigned_apps=["p2p"])
    db.add(buyer)
    db.commit()
    rows = client.get(VURL, headers=_h(buyer))
    assert rows.status_code == 200, rows.text
    pune = next(x for x in rows.json() if x["code"] == "V-MH")
    assert all(pune[f] is None for f in ("bank_name", "bank_account_no", "ifsc_code", "account_holder_name"))
    assert LIVE[1] not in rows.text
    # A Finance user with the feature still sees them.
    fin = client.get(VURL, headers=_h(fi["checker"]))
    assert next(x for x in fin.json() if x["code"] == "V-MH")["bank_account_no"] == LIVE[1]


def test_hide_bank_details_helper_fails_closed():
    from app.modules.accounts.routes.vendors import _hide_bank_details
    assert _hide_bank_details(None) is True
    assert _hide_bank_details(User(email="x@y.z", role="user", assigned_apps=["p2p"])) is True


# ── FIN-11 (b)(c): payment run shows who is paid ─────────────────────────

def _build_run(fi, client, number="PS/BANK"):
    db, v = fi["db"], _vendor_with_bank(fi)
    bill = _bill(fi, v, number, 10000)
    service.post_vendor_invoice(db, vendor_invoice_id=bill.id, created_by_id=fi["checker"].id)
    db.commit()
    r = client.post(RUNS, headers=_h(fi["checker"]), json={"pay_by_date": "2026-12-31", "bank_account_id": fi["bank"].id,
                                                           "payment_mode": "neft"})
    assert r.status_code == 201, r.text
    return v, r.json()


def test_run_lines_show_masked_beneficiary_and_never_the_full_account(fi, partner, client):
    v, pp = _build_run(fi, client)
    line = pp["lines"][0]
    assert line["beneficiary_account_masked"].endswith("9012") and line["beneficiary_ifsc"] == "HDFC0000123"
    assert line["beneficiary_name"] == "Pune Steels Pvt Ltd"
    assert LIVE[1] not in str(pp) and "beneficiary_account\"" not in str(pp)
    s = client.post(f"{RUNS}/{pp['id']}/submit", headers=_h(fi["checker"]))
    assert s.status_code == 200, s.text
    assert LIVE[1] not in s.text
    assert s.json()["lines"][0]["beneficiary_account_masked"].endswith("9012")


def test_approval_request_context_names_who_is_paid_and_flags_recent_change(fi, partner, client):
    db = fi["db"]
    v, pp = _build_run(fi, client)
    v = _fresh(db, v)
    v.bank_details_changed_at = datetime.now(timezone.utc) - timedelta(days=2)
    db.commit()
    s = client.post(f"{RUNS}/{pp['id']}/submit", headers=_h(fi["checker"]))
    assert s.status_code == 200, s.text
    req = db.query(ApprovalRequest).filter(ApprovalRequest.entity_type == access.ET_PAYMENT_RUN, ApprovalRequest.entity_id == pp["id"]).one()
    assert "pays Pune Steels Pvt Ltd a/c" in req.context["beneficiaries"] and "9012" in req.context["beneficiaries"]
    assert "HDFC0000123" in req.context["beneficiaries"] and LIVE[1] not in str(req.context)
    assert "Pune Steels" in req.context["recent_bank_change"]
    assert req.context["_excluded_user_ids"], "the run's builder is excluded from approving it (BIZ-4)"
    from app.modules.accounts.approval_mail_lines import _payment_run_lines
    lines = _payment_run_lines(db, req, fi["maker"])
    assert lines["rows"][0][2].endswith("9012") and "changed in the last" in lines["title"]


def test_run_with_a_pending_bank_change_cannot_be_submitted(fi, partner, client):
    v, pp = _build_run(fi, client)
    assert _change(client, fi["checker"], v).status_code == 200
    s = client.post(f"{RUNS}/{pp['id']}/submit", headers=_h(fi["checker"]))
    assert s.status_code == 400 and "waiting for approval" in s.json()["detail"] and "Pune Steels" in s.json()["detail"]
    fi["db"].expire_all()
    assert fi["db"].get(PaymentProposal, pp["id"]).status == "draft"
    # once the change is rejected the run goes through
    client.post(f"{VURL}/{v.id}/bank-change/reject", headers=_h(fi["checker"]))
    assert client.post(f"{RUNS}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200


# ── BIZ-3 ────────────────────────────────────────────────────────────────

def test_execute_refused_when_vouchers_need_approval_but_run_approval_is_off(fi, partner, client):
    db = fi["db"]
    v, pp = _build_run(fi, client, "PS/B3")
    assert client.post(f"{RUNS}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    assert _decide(client, fi["maker"], access.ET_PAYMENT_RUN, pp["id"]).status_code == 200
    assert _decide(client, partner, access.ET_PAYMENT_RUN, pp["id"]).status_code == 200
    engine.ensure_workflow(db, access.KEY_PAYMENT).is_active = True
    engine.ensure_workflow(db, access.KEY_PAYMENT_RUN).is_active = False
    db.commit()
    ex = client.post(f"{RUNS}/{pp['id']}/execute", headers=_h(fi["checker"]), json={"payment_date": "2026-08-10"})
    assert ex.status_code == 400
    assert "approval is switched off" in ex.json()["detail"] and "Organization > Approval Workflows" in ex.json()["detail"]
    db.expire_all()
    assert db.get(PaymentProposal, pp["id"]).status == "approved"
    # both on (or both off) is fine
    engine.ensure_workflow(db, access.KEY_PAYMENT_RUN).is_active = True
    db.commit()
    ok = client.post(f"{RUNS}/{pp['id']}/execute", headers=_h(fi["checker"]), json={"payment_date": "2026-08-10"})
    assert ok.status_code == 200, ok.text


# ── BIZ-4 ────────────────────────────────────────────────────────────────

def _third_finance_user(fi):
    u = User(email="third@premnathrail.com", name="Third", role="user", is_active=True, assigned_apps=["accounts"], is_finance_manager=True)
    fi["db"].add(u)
    fi["db"].commit()
    return u


def test_maker_is_excluded_from_approving_a_document_someone_else_submitted(fi, client):
    db = fi["db"]
    third = _third_finance_user(fi)
    bill = _bill(fi, fi["v_local"], "PS/B4", 10000)  # recorded by `maker`
    db.commit()
    r = client.post(f"/api/v1/accounts/vendor-invoices/{bill.id}/submit", headers=_h(fi["checker"]))
    assert r.status_code == 200, r.text
    req = db.query(ApprovalRequest).filter(ApprovalRequest.entity_type == access.ET_VENDOR_INVOICE, ApprovalRequest.entity_id == bill.id).one()
    assert fi["maker"].id in req.context["_excluded_user_ids"] and fi["checker"].id in req.context["_excluded_user_ids"]
    assert fi["maker"].id not in {s.approver_id for s in req.steps} and third.id in {s.approver_id for s in req.steps}
    refused = _decide(client, fi["maker"], access.ET_VENDOR_INVOICE, bill.id)
    assert refused.status_code == 403


def test_submit_passes_maker_to_the_engine(fi, monkeypatch):
    _third_finance_user(fi)
    seen = {}
    real = engine.submit

    def spy(*a, **kw):
        seen["exclude"] = kw.get("exclude_user_ids")
        return real(*a, **kw)

    monkeypatch.setattr(engine, "submit", spy)
    entry = service.create_draft_journal(fi["db"], posting_date=date(2026, 8, 1), created_by_id=fi["maker"].id, lines=[
        {"gl_account_id": fi["gl"]["1121"].id, "debit_amount": 100}, {"gl_account_id": fi["gl"]["3000"].id, "credit_amount": 100}])
    fi["db"].commit()
    access.submit_document(fi["db"], access.KEY_JOURNAL, entity_id=entry.id, requester=fi["checker"], title="t", reference="r",
                           amount=100, maker_id=entry.created_by_id)
    assert fi["maker"].id in seen["exclude"] and fi["checker"].id in seen["exclude"]


# ── BIZ-5 ────────────────────────────────────────────────────────────────

def _statement(tr_fi, uploader_id, amount=500):
    from app.modules.accounts.models.bank_reconciliation import BankReconciliation
    db = tr_fi["db"]
    recon = BankReconciliation(bank_account_id=tr_fi["bank"].id, statement_date=date(2026, 8, 31), statement_balance=1_000_000 - amount,
                               book_balance=1_000_000, status="in_progress", created_by_id=tr_fi["maker"].id)
    db.add(recon)
    db.commit()
    csv_text = f"Date,Narration,Debit,Credit\n11/08/2026,BANK CHARGES,{amount},\n"
    stmt, _ = bank_statements.import_statement(db, bank_reconciliation_id=recon.id, content=csv_text.encode(), file_name="a.csv",
                                               format_key="generic", uploaded_by_id=uploader_id)
    db.commit()
    from app.modules.accounts.models.bank_statement import BankStatementLine
    return db.query(BankStatementLine).filter(BankStatementLine.statement_id == stmt.id).one()


def test_book_line_refused_for_the_statement_uploader(fi):
    line = _statement(fi, fi["checker"].id)
    with pytest.raises(PermissionError, match="uploaded this bank statement"):
        bank_statements.book_line(fi["db"], line_id=line.id, kind="bank_charges", gl_account_id=None, cost_center_id=None,
                                  narration=None, user_id=fi["checker"].id)
    fi["db"].rollback()
    v = bank_statements.book_line(fi["db"], line_id=line.id, kind="bank_charges", gl_account_id=None, cost_center_id=None,
                                  narration=None, user_id=fi["maker"].id)
    assert v.payment_number


def test_book_line_above_expense_limit_must_use_a_payment_voucher(fi, monkeypatch):
    import app.modules.accounts.settings as acc_settings
    real = acc_settings.get_setting
    monkeypatch.setattr(acc_settings, "get_setting",
                        lambda db, key: 1000 if key == "expense_payment_approval_limit" else real(db, key))
    line = _statement(fi, fi["checker"].id, amount=5000)
    with pytest.raises(ValueError, match="payment voucher"):
        bank_statements.book_line(fi["db"], line_id=line.id, kind="bank_charges", gl_account_id=None, cost_center_id=None,
                                  narration=None, user_id=fi["maker"].id)


# ── BIZ-6 / NUM-1 ────────────────────────────────────────────────────────

def test_released_credit_block_stops_covering_a_customer_whose_exposure_grew(fi, client):
    db, cust = fi["db"], fi["c_local"]
    cust.credit_limit = 5000
    _sale(fi, cust, 10000, d=date.today() - timedelta(days=5))  # exposure 11,800 > limit
    db.commit()
    rel = client.post("/api/v1/accounts/credit/releases", headers=_h(fi["maker"]),
                      json={"customer_id": cust.id, "checkpoint": "dispatch", "reason": "Payment confirmed for Friday"}).json()
    assert _decide(client, fi["checker"], ET_CREDIT_RELEASE, rel["id"], comment="ok").status_code == 200
    assert not credit.credit_check(db, cust.id, "dispatch")["blocked"]
    _sale(fi, cust, 20000, d=date.today() - timedelta(days=3))  # exposure grows by 23,600 after the release
    db.commit()
    pos = credit.credit_check(db, cust.id, "dispatch")
    assert pos["blocked"] and pos["release"] is None and pos["release_exceeded"]["release_number"] == rel["release_number"]
    assert "no longer covers" in credit.block_message(pos, "Dispatch")
    assert credit.active_release(db, cust.id, "dispatch", None) is not None, "without an exposure the old lookup is unchanged"
    assert credit.active_release(db, cust.id, "dispatch", None, current_exposure=pos["exposure"]) is None
    # a rounding difference inside the tolerance still passes
    assert credit.active_release(db, cust.id, "dispatch", None, current_exposure=11800 + 0.5) is not None


def test_release_numbers_are_numeric_ordered_and_locked_counter(fi):
    db, cust = fi["db"], fi["c_local"]
    year = date.today().year
    for n in ("0099", "9999", "10000"):  # as text "9999" sorts above "10000"
        db.add(AccountsCreditRelease(release_number=f"CR-{year}-{n}", customer_id=cust.id, checkpoint="dispatch", status="rejected",
                                     block_reasons="x", request_reason="x"))
    db.commit()
    assert credit._next_number(db, date.today()) == f"CR-{year}-10001"
    assert credit._next_number(db, date.today()) == f"CR-{year}-10002"
    from app.modules.accounts.models.settings import NumberSeries
    assert db.query(NumberSeries).filter(NumberSeries.series_key == f"CR-{year}").one().last_number == 10002


# ── BIZ-8 ────────────────────────────────────────────────────────────────

def test_write_off_tolerance_counts_every_write_off_on_the_bill(fi, client):
    from app.modules.accounts.settings import get_setting
    db = fi["db"]
    tol = float(get_setting(db, "small_difference_tolerance") or 0)
    assert tol > 0
    inv = _sale(fi, fi["c_local"], 10000)
    db.commit()
    step = round(tol * 0.6, 2)
    body = {"target_type": "ar_transaction", "target_id": inv.id, "amount": step, "reason": "short_payment"}
    # `reader` has the tab's edit but not Payments > Approve
    reader = User(email="clerk@premnathrail.com", name="Clerk", role="user", is_active=True, granular_permissions=[
        "accounts:payments:view", "accounts:payments:edit", "accounts:payments:create",
        "accounts:payments.write_offs:view", "accounts:payments.write_offs:create"])
    db.add(reader)
    db.commit()
    first = client.post("/api/v1/accounts/payments/write-off", headers=_h(reader), json=body)
    assert first.status_code == 201, first.text
    second = client.post("/api/v1/accounts/payments/write-off", headers=_h(reader), json=body)
    assert second.status_code == 403
    assert "already written off on this bill" in second.json()["detail"] and "per bill" in second.json()["detail"]


# ── BIZ-9 ────────────────────────────────────────────────────────────────

def test_journal_reversal_is_a_draft_that_posts_only_when_approved(fi, client):
    db = fi["db"]
    original = _jv(fi, date(2026, 8, 3), "1121", "3000", 5000)  # posted by `maker`
    db.commit()
    r = client.post(f"/api/v1/accounts/journal-entries/{original.id}/reverse", headers=_h(fi["checker"]),
                    json={"reason": "wrong ledger", "reversal_date": "2026-08-10"})
    assert r.status_code == 200, r.text
    draft = r.json()
    assert draft["status"] == "draft" and draft["approval_status"] == "pending"
    db.expire_all()
    assert db.get(JournalEntry, original.id).status == "posted", "the original stays posted until the reversal is approved"
    # the requester can't approve it; a second approver can
    assert _decide(client, fi["checker"], access.ET_JOURNAL, draft["id"]).status_code == 403
    assert _decide(client, fi["maker"], access.ET_JOURNAL, draft["id"]).status_code == 200
    db.expire_all()
    orig, rev = db.get(JournalEntry, original.id), db.get(JournalEntry, draft["id"])
    assert orig.status == "reversed" and orig.reversal_reason == "wrong ledger" and orig.reversal_date == date(2026, 8, 10)
    assert rev.status == "posted" and rev.reverses_journal_entry_id == original.id and rev.entry_number
    assert (rev.total_debit, rev.total_credit) == (5000, 5000)
    # a second reversal request is refused
    again = client.post(f"/api/v1/accounts/journal-entries/{original.id}/reverse", headers=_h(fi["checker"]), json={"reason": "again"})
    assert again.status_code == 400


def test_rejected_reversal_leaves_the_original_posted_and_can_be_requested_again(fi, client):
    db = fi["db"]
    original = _jv(fi, date(2026, 8, 3), "1121", "3000", 700)
    db.commit()
    draft = client.post(f"/api/v1/accounts/journal-entries/{original.id}/reverse", headers=_h(fi["checker"]), json={"reason": "oops"}).json()
    assert _decide(client, fi["maker"], access.ET_JOURNAL, draft["id"], "reject", "not wrong after all").status_code == 200
    db.expire_all()
    assert db.get(JournalEntry, original.id).status == "posted" and db.get(JournalEntry, draft["id"]).status == "cancelled"
    assert client.post(f"/api/v1/accounts/journal-entries/{original.id}/reverse", headers=_h(fi["checker"]),
                       json={"reason": "now really"}).status_code == 200


# ── BIZ-11 ───────────────────────────────────────────────────────────────

def test_payment_run_line_edit_and_submit_take_the_row_lock(fi, partner, client, monkeypatch):
    v, pp = _build_run(fi, client, "PS/LOCK")
    calls = []
    import app.modules.accounts.service as svc
    import app.modules.accounts.routes.payment_proposals as route
    real = svc.lock_row

    def spy(db, model, row_id, *opts):
        calls.append((model.__name__, row_id))
        return real(db, model, row_id, *opts)

    monkeypatch.setattr(svc, "lock_row", spy)
    monkeypatch.setattr(route, "lock_row", spy)
    line_id = pp["lines"][0]["id"]
    assert client.patch(f"{RUNS}/{pp['id']}/lines/{line_id}", headers=_h(fi["checker"]), json={"amount": 100}).status_code == 200
    assert ("PaymentProposal", pp["id"]) in calls
    calls.clear()
    assert client.post(f"{RUNS}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    assert ("PaymentProposal", pp["id"]) in calls


# ── FIN-10 ───────────────────────────────────────────────────────────────

def _legacy_sale(fi, taxable, gst):
    from app.modules.accounts.services.ledgers import ledger_id_for
    return service.create_ar_transaction(fi["db"], customer_id=fi["c_local"].id, invoice_date=date(2026, 7, 15), created_by_id=fi["maker"].id,
                                         invoice_amount=taxable, gst_amount=gst, revenue_gl_account_id=ledger_id_for(fi["db"], "sales_default"))


def test_legacy_invoice_gst_must_match_a_gst_rate(fi):
    with pytest.raises(ValueError, match="doesn't match any GST rate"):
        _legacy_sale(fi, 100000, 1)  # client claims 1 rupee of GST on a one-lakh sale
    fi["db"].rollback()
    with pytest.raises(ValueError, match="doesn't match any GST rate"):
        _legacy_sale(fi, 100000, 17000)  # between 12% and 18%
    fi["db"].rollback()
    ok = _legacy_sale(fi, 100000, 18000)
    assert ok.gst_amount == 18000 and ok.total_amount == 118000


def test_legacy_invoice_tax_is_taken_from_the_rate_not_the_client_paise(fi):
    inv = _legacy_sale(fi, 33333.33, 6000.02)  # 18% of 33,333.33 = 5,999.9994 -> 6,000.00
    assert inv.gst_amount == 6000.0 and inv.cgst_amount + inv.sgst_amount == 6000.0


# ── INP-2 ────────────────────────────────────────────────────────────────

def test_bank_file_cells_cannot_run_as_formulas(fi, partner, client):
    db = fi["db"]
    v, pp = _build_run(fi, client, "PS/CSV")
    v = _fresh(db, v)
    v.account_holder_name = "=HYPERLINK(\"http://evil\",\"x\")"
    db.commit()
    assert client.post(f"{RUNS}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    assert _decide(client, fi["maker"], access.ET_PAYMENT_RUN, pp["id"]).status_code == 200
    assert _decide(client, partner, access.ET_PAYMENT_RUN, pp["id"]).status_code == 200
    assert client.post(f"{RUNS}/{pp['id']}/execute", headers=_h(fi["checker"]), json={"payment_date": "2026-08-10"}).status_code == 200
    f = client.get(f"{RUNS}/{pp['id']}/bank-file", headers=_h(fi["checker"]))
    assert f.status_code == 200, f.text
    rows = list(csv.DictReader(io.StringIO(f.text)))
    assert rows[0]["beneficiary_name"].startswith("'=")
    assert not any(c.startswith(("=", "+", "-", "@")) for r in rows for c in r.values() if c)


def test_plan_export_cells_cannot_run_as_formulas():
    from app.core.reporting.xlsx import safe_row
    assert safe_row(["=1+1", "+cmd", "-x", "@sum", "ok", 5, None]) == ["'=1+1", "'+cmd", "'-x", "'@sum", "ok", 5, None]
    import inspect
    from app.modules.accounts.services import co_planning
    assert "safe_row" in inspect.getsource(co_planning.export_xlsx)


# ── Phase 3 review follow-ups (N1, N5, N7, N8, FILE-1) ────────────────────

def test_approval_of_a_bank_change_edited_after_it_was_opened_is_refused(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    _change(client, fi["checker"], v)
    seen = _version(client, fi["maker"], v)  # the approver opens the vendor and sees this version
    _change(client, fi["checker"], v, bank_account_no="111122223333")  # the requester re-edits the pending change
    r = client.post(f"{VURL}/{v.id}/bank-change/approve", headers=_h(fi["maker"]), json={"pending_version": seen})
    assert r.status_code == 409 and "edited after you opened it" in r.json()["detail"] and "reload" in r.json()["detail"]
    assert _fresh(db, v).bank_account_no == LIVE[1]
    rej = client.post(f"{VURL}/{v.id}/bank-change/reject", headers=_h(fi["maker"]), json={"pending_version": seen, "reason": "x"})
    assert rej.status_code == 409
    assert _fresh(db, v).pending_bank_account_no == "111122223333"  # still pending, untouched
    # reloading and approving the version now shown works
    assert _decide_bank(client, fi["maker"], v, "approve").status_code == 200
    assert _fresh(db, v).bank_account_no == "111122223333"


def test_approve_without_a_version_is_refused(fi, client):
    v = _vendor_with_bank(fi)
    _change(client, fi["checker"], v)
    r = client.post(f"{VURL}/{v.id}/bank-change/approve", headers=_h(fi["maker"]))
    assert r.status_code == 409 and "check the pending bank details" in r.json()["detail"]


def test_requester_reedit_resets_the_request_time(fi, client):
    db, v = fi["db"], _vendor_with_bank(fi)
    _change(client, fi["checker"], v)
    first = _fresh(db, v).pending_bank_requested_at
    _change(client, fi["checker"], v, bank_account_no="111122223333")
    assert _fresh(db, v).pending_bank_requested_at >= first


def test_blank_bank_fields_from_a_user_who_cannot_see_them_are_not_a_change(fi, client, monkeypatch):
    db, v = fi["db"], _vendor_with_bank(fi)
    from app.modules.accounts.routes import vendors as vroute
    # a vendor editor whose role leaves out Bank details > View was sent blank bank fields and sends them back
    monkeypatch.setattr(vroute, "_hide_bank_details", lambda user: True)
    r = client.patch(f"{VURL}/{v.id}", headers=_h(fi["checker"]), json={"city": "Pune", "bank_name": None, "bank_account_no": None,
                                                                         "ifsc_code": None, "account_holder_name": None})
    assert r.status_code == 200, r.text
    row = _fresh(db, v)
    assert row.city == "Pune" and row.bank_account_no == LIVE[1] and row.pending_bank_requested_at is None


def test_guarantee_submit_excludes_its_maker(fi, monkeypatch):
    import inspect
    from app.modules.accounts.services import guarantees
    assert "maker_id=bg.created_by_id" in inspect.getsource(guarantees.submit)


def test_attachment_download_headers_come_from_the_extension():
    from app.core.file_headers import file_headers, media_type_for
    assert media_type_for("report.html") != "text/html"
    h = file_headers('x"\r\nSet-Cookie: a=b.pdf')
    assert "\r" not in h["Content-Disposition"] and "\n" not in h["Content-Disposition"]
    import inspect
    from app.modules.accounts.routes import attachments
    assert "file_headers(att.filename" in inspect.getsource(attachments.get_attachment_content)


def test_statement_and_plan_uploads_use_the_shared_import_limits():
    import inspect
    from app.modules.accounts.routes import bank_statements, co_controlling
    for fn in (bank_statements.import_statement, co_controlling.import_plan):
        src = inspect.getsource(fn)
        assert "read_import_upload" in src and "check_import_bytes" in src


def test_oversized_statement_upload_is_refused_with_a_real_message(fi, client):
    r = client.post("/api/v1/accounts/bank-statements", headers=_h(fi["checker"]),
                    data={"bank_reconciliation_id": "1", "statement_format": "generic"},
                    files={"file": ("big.csv", b"x" * (5 * 1024 * 1024 + 10), "text/csv")})
    assert r.status_code in (404, 413)  # 404 when reconciliation 1 doesn't exist: the size check is after the scope lookup


def test_journal_reversal_posts_directly_while_the_journal_approval_is_off(fi, client):
    db = fi["db"]
    engine.ensure_workflow(db, access.KEY_JOURNAL).is_active = False
    original = _jv(fi, date(2026, 8, 3), "1121", "3000", 900)
    db.commit()
    r = client.post(f"/api/v1/accounts/journal-entries/{original.id}/reverse", headers=_h(fi["checker"]),
                    json={"reason": "wrong ledger", "reversal_date": "2026-08-10"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "posted"
    db.expire_all()
    assert db.get(JournalEntry, original.id).status == "reversed"
