"""FIN-1: an approved payment run pays exactly the bank account that was approved.

Bank details are copied onto the run lines at submit; the bank file reads that
snapshot and refuses when the vendor's account was changed after approval.
"""
from app.modules.accounts import access, service
from app.modules.accounts.models.payment_proposal import PaymentProposal, PaymentProposalLine
from app.tests.test_accounts_finance import books, _bill  # noqa: F401 — `books` is a fixture
from app.tests.test_accounts_payment_differences import fi, partner, _decide, _h  # noqa: F401 — fixtures

URL = "/api/v1/accounts/payment-proposals"


def _build(fi, client, account="123456789", ifsc="HDFC0000123"):
    db = fi["db"]
    v = fi["v_local"]
    v.bank_account_no, v.ifsc_code, v.bank_name, v.account_holder_name = account, ifsc, "HDFC Bank", "Pune Steels Pvt Ltd"
    db.commit()
    b = _bill(fi, v, "PS/SNAP", 10000)
    service.post_vendor_invoice(db, vendor_invoice_id=b.id, created_by_id=fi["checker"].id)
    db.commit()
    r = client.post(URL, headers=_h(fi["checker"]), json={"pay_by_date": "2026-12-31", "bank_account_id": fi["bank"].id,
                                                            "payment_mode": "neft"})
    assert r.status_code == 201, r.text
    return v, r.json()


def _approve_and_execute(fi, partner, client, pid):
    assert _decide(client, fi["maker"], access.ET_PAYMENT_RUN, pid).status_code == 200
    assert _decide(client, partner, access.ET_PAYMENT_RUN, pid).status_code == 200
    ex = client.post(f"{URL}/{pid}/execute", headers=_h(fi["checker"]), json={"payment_date": "2026-08-10"})
    assert ex.status_code == 200, ex.text


def test_submit_snapshots_vendor_bank_details(fi, partner, client):
    v, pp = _build(fi, client)
    s = client.post(f"{URL}/{pp['id']}/submit", headers=_h(fi["checker"]))
    assert s.status_code == 200, s.text
    fi["db"].expire_all()
    lines = fi["db"].query(PaymentProposalLine).filter(PaymentProposalLine.proposal_id == pp["id"]).all()
    assert lines and all(l.beneficiary_account == "123456789" and l.beneficiary_ifsc == "HDFC0000123"
                         and l.beneficiary_name == "Pune Steels Pvt Ltd" and l.beneficiary_bank == "HDFC Bank"
                         and l.bank_snapshot_at is not None for l in lines)


def test_resubmit_after_rejection_takes_a_fresh_snapshot(fi, partner, client):
    v, pp = _build(fi, client)
    assert client.post(f"{URL}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    assert _decide(client, fi["maker"], access.ET_PAYMENT_RUN, pp["id"], "reject", "wrong bank").status_code == 200
    fi["db"].expire_all()
    assert fi["db"].get(PaymentProposal, pp["id"]).status == "rejected"
    v = fi["db"].get(type(v), v.id)
    v.bank_account_no = "999888777"
    fi["db"].commit()
    assert client.post(f"{URL}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    fi["db"].expire_all()
    lines = fi["db"].query(PaymentProposalLine).filter(PaymentProposalLine.proposal_id == pp["id"]).all()
    assert all(l.beneficiary_account == "999888777" for l in lines)


def test_bank_file_uses_snapshot(fi, partner, client):
    v, pp = _build(fi, client)
    assert client.post(f"{URL}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    _approve_and_execute(fi, partner, client, pp["id"])
    f = client.get(f"{URL}/{pp['id']}/bank-file", headers=_h(fi["checker"]))
    assert f.status_code == 200, f.text
    assert "123456789" in f.text and "HDFC0000123" in f.text and "Pune Steels Pvt Ltd" in f.text and "11800.00" in f.text


def test_bank_file_keeps_approved_account_after_vendor_edit(fi, partner, client):
    v, pp = _build(fi, client)
    assert client.post(f"{URL}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    _approve_and_execute(fi, partner, client, pp["id"])
    fi["db"].expire_all()
    v = fi["db"].get(type(v), v.id)
    v.bank_account_no = "555000111"
    fi["db"].commit()
    # Re-download after payment still works and still names the APPROVED account.
    f = client.get(f"{URL}/{pp['id']}/bank-file", headers=_h(fi["checker"]))
    assert f.status_code == 200, f.text
    assert "123456789" in f.text and "555000111" not in f.text


def test_bank_file_refused_when_snapshot_missing(fi, partner, client):
    v, pp = _build(fi, client)
    assert client.post(f"{URL}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    _approve_and_execute(fi, partner, client, pp["id"])
    for l in fi["db"].query(PaymentProposalLine).filter(PaymentProposalLine.proposal_id == pp["id"]).all():
        l.bank_snapshot_at = l.beneficiary_account = l.beneficiary_ifsc = None
    fi["db"].commit()
    f = client.get(f"{URL}/{pp['id']}/bank-file", headers=_h(fi["checker"]))
    assert f.status_code == 400 and "no approved bank details saved" in f.json()["detail"]


def test_submit_refused_when_vendor_has_no_bank_account(fi, client):
    v, pp = _build(fi, client)
    fi["db"].expire_all()
    v = fi["db"].get(type(v), v.id)
    v.bank_account_no = None  # removed after the run was built
    fi["db"].commit()
    s = client.post(f"{URL}/{pp['id']}/submit", headers=_h(fi["checker"]))
    assert s.status_code == 400
    assert "Pune Steels has no bank account number / IFSC in the vendor master" in s.json()["detail"]
    fi["db"].expire_all()
    assert fi["db"].get(PaymentProposal, pp["id"]).status == "draft"


def test_submit_and_bank_file_need_permissions(fi, client):
    from app.modules.main.models.user import User
    outsider = User(email="nobody@premnathrail.com", name="Nobody", role="user", is_active=True, assigned_apps=[])
    fi["db"].add(outsider)
    fi["db"].commit()
    v, pp = _build(fi, client)
    assert client.post(f"{URL}/{pp['id']}/submit", headers=_h(outsider)).status_code in (401, 403)
    assert client.get(f"{URL}/{pp['id']}/bank-file", headers=_h(outsider)).status_code in (401, 403)


def _approved(fi, partner, client):
    v, pp = _build(fi, client)
    assert client.post(f"{URL}/{pp['id']}/submit", headers=_h(fi["checker"])).status_code == 200
    assert _decide(client, fi["maker"], access.ET_PAYMENT_RUN, pp["id"]).status_code == 200
    assert _decide(client, partner, access.ET_PAYMENT_RUN, pp["id"]).status_code == 200
    return v, pp


def test_execute_refused_when_vendor_account_changed_after_approval(fi, partner, client):
    v, pp = _approved(fi, partner, client)
    fi["db"].expire_all()
    v = fi["db"].get(type(v), v.id)
    v.bank_account_no = "555000111"
    fi["db"].commit()
    ex = client.post(f"{URL}/{pp['id']}/execute", headers=_h(fi["checker"]), json={"payment_date": "2026-08-10"})
    assert ex.status_code == 400 and "changed after this payment run was approved" in ex.json()["detail"]
    fi["db"].expire_all()
    assert fi["db"].get(PaymentProposal, pp["id"]).status == "approved"  # nothing posted


def test_execute_refused_when_snapshot_missing(fi, partner, client):
    v, pp = _approved(fi, partner, client)
    for l in fi["db"].query(PaymentProposalLine).filter(PaymentProposalLine.proposal_id == pp["id"]).all():
        l.bank_snapshot_at = l.beneficiary_account = l.beneficiary_ifsc = None
    fi["db"].commit()
    ex = client.post(f"{URL}/{pp['id']}/execute", headers=_h(fi["checker"]), json={"payment_date": "2026-08-10"})
    assert ex.status_code == 400 and "no approved bank details saved" in ex.json()["detail"]
    fi["db"].expire_all()
    assert fi["db"].get(PaymentProposal, pp["id"]).status == "approved"
