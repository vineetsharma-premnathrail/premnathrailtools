"""PT-2026-12-08-1 (white-hat engagement, money modules) - Finance: journal maker-checker, closed periods and
horizontal reads. Synthetic users and books only (in-memory SQLite, no server, no network)."""
from datetime import date

import pytest

from app.core.config import settings
from app.modules.accounts import access
from app.modules.accounts.models.journal_entry import JournalEntry
from app.modules.accounts.models.period_close import PeriodClose
from app.modules.main.models.user import User
from app.tests.test_accounts_finance import books, _bill  # noqa: F401 - `books` is a fixture
from app.tests.test_accounts_payment_differences import fi, _decide, _h  # noqa: F401 - fixtures

JV = "/api/v1/accounts/journal-entries"
APPR = "/api/v1/approvals"


def _draft(client, fi, who, d="2026-08-05", amount=4321):
    gl = fi["gl"]
    r = client.post(JV, headers=_h(who), json={"posting_date": d, "description": "PT probe journal", "lines": [
        {"gl_account_id": gl["5200"].id, "debit_amount": amount}, {"gl_account_id": gl["1121"].id, "credit_amount": amount}]})
    assert r.status_code == 201, r.text
    return r.json()


def _status(db, jid):
    db.expire_all()
    return db.get(JournalEntry, jid).status


def test_pt_fin_journal_maker_cannot_post_own_draft(fi, client):
    j = _draft(client, fi, fi["maker"])
    r = client.post(f"{JV}/{j['id']}/post", headers=_h(fi["maker"]))
    assert r.status_code == 403, r.text
    assert _status(fi["db"], j["id"]) == "draft"


def test_pt_fin_journal_maker_cannot_approve_through_the_central_route_and_second_approval_is_refused(fi, client):
    db = fi["db"]
    j = _draft(client, fi, fi["maker"])
    sub = client.post(f"{JV}/{j['id']}/submit", headers=_h(fi["maker"]))
    assert sub.status_code == 200, sub.text
    assert _decide(client, fi["maker"], access.ET_JOURNAL, j["id"]).status_code == 403
    assert _status(db, j["id"]) == "draft"
    assert _decide(client, fi["checker"], access.ET_JOURNAL, j["id"]).status_code == 200
    assert _status(db, j["id"]) == "posted"
    st = client.get(f"{APPR}/entity/{access.ET_JOURNAL}/{j['id']}", headers=_h(fi["checker"])).json()
    again = client.post(f"{APPR}/requests/{st['current']['id']}/decide", headers=_h(fi["checker"]),
                        json={"decision": "approve", "comment": "again"})
    assert again.status_code == 409, again.text


def test_pt_fin_journal_submit_is_refused_when_only_maker_and_submitter_could_approve(fi, client):
    j = _draft(client, fi, fi["maker"])
    sub = client.post(f"{JV}/{j['id']}/submit", headers=_h(fi["checker"]))
    assert sub.status_code == 422, sub.text
    assert "four-eyes" in sub.text
    assert _status(fi["db"], j["id"]) == "draft"


def test_pt_fin_journal_submitted_by_a_colleague_still_excludes_the_maker(fi, client):
    db = fi["db"]
    third = User(email="pt.fin.third@premnathrail.com", name="Third", role="user", is_active=True, assigned_apps=["accounts"],
                 is_finance_manager=True)
    db.add(third)
    db.commit()
    j = _draft(client, fi, fi["maker"])
    sub = client.post(f"{JV}/{j['id']}/submit", headers=_h(fi["checker"]))
    assert sub.status_code == 200, sub.text
    # Neither the maker nor the colleague who submitted may approve; a third finance user may.
    assert _decide(client, fi["maker"], access.ET_JOURNAL, j["id"]).status_code == 403
    assert _decide(client, fi["checker"], access.ET_JOURNAL, j["id"]).status_code == 403
    assert _status(db, j["id"]) == "draft"
    assert _decide(client, third, access.ET_JOURNAL, j["id"]).status_code == 200
    assert _status(db, j["id"]) == "posted"


def test_pt_fin_admin_is_not_a_journal_approver(fi, client):
    db = fi["db"]
    admin = User(email="pt.fin.admin@premnathrail.com", name="PT admin", role="admin", is_active=True, assigned_apps=["accounts"])
    db.add(admin)
    db.commit()
    j = _draft(client, fi, fi["maker"])
    client.post(f"{JV}/{j['id']}/submit", headers=_h(fi["maker"]))
    assert _decide(client, admin, access.ET_JOURNAL, j["id"]).status_code == 403
    assert _status(db, j["id"]) == "draft"


def test_pt_fin_journal_cannot_post_into_a_closed_period(fi, client):
    db = fi["db"]
    j = _draft(client, fi, fi["maker"], d="2026-08-05")
    db.add(PeriodClose(accounting_period="2026-08", status="closed"))
    db.commit()
    r = client.post(f"{JV}/{j['id']}/post", headers=_h(fi["checker"]))
    assert r.status_code in (400, 409), r.text
    assert "closed" in r.text.lower()
    assert _status(db, j["id"]) == "draft"


def test_pt_fin_journal_of_another_maker_is_out_of_an_own_scope_users_reach(fi, client, monkeypatch):
    j = _draft(client, fi, fi["maker"], amount=777777)
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    clerk = User(email="pt.fin.clerk@premnathrail.com", name="PT clerk", role="user", is_active=True, assigned_apps=[],
                 granular_permissions=["accounts:journal_vouchers:view", "accounts:journal_vouchers:approve"])
    fi["db"].add(clerk)
    fi["db"].commit()
    for method, url in (("GET", f"{JV}/{j['id']}"), ("POST", f"{JV}/{j['id']}/post")):
        r = client.request(method, url, headers=_h(clerk))
        assert r.status_code in (403, 404), (method, url, r.text)
        assert "777777" not in r.text and "777,777" not in r.text
    assert _status(fi["db"], j["id"]) == "draft"



# -- Guard rail (lead stop condition): 403/500 logging and Idempotency-Key records open their OWN session, which would use
# DATABASE_URL from .env (the developer's local PostgreSQL). Point them at this test's in-memory DB and make any use of the
# configured database fail loudly.
@pytest.fixture(autouse=True)
def _pt_money_no_real_db(monkeypatch, db):
    from sqlalchemy.orm import sessionmaker

    import app.db.session as real_session
    from app.middleware import idempotency
    from app.modules.main.services import basis_log

    factory = sessionmaker(bind=db.get_bind(), autoflush=False)
    monkeypatch.setattr(basis_log, "SESSION_FACTORY", factory)
    monkeypatch.setattr(idempotency, "session_factory", factory)

    def no_real_db(*_a, **_k):
        raise RuntimeError("PT tests must not open the configured (real) database")

    monkeypatch.setattr(real_session, "SessionLocal", no_real_db)
    yield
