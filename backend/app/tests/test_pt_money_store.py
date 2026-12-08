"""PT-2026-12-08-1 (white-hat engagement, money modules) - Store approvals and stock-posting controls.

Synthetic users and records only (in-memory SQLite, no server, no network). A test that demonstrates an open finding is
marked xfail(strict=True) with the finding id, so it flips loudly once the application is fixed.
"""
import pytest

from app.modules.store.models.physical_count import StorePhysicalCount
from app.tests.test_cov_controls_store import API, _adjust, _h, _on_hand, _seed_stock, _user, env  # noqa: F401 - env is a fixture

PC = f"{API}/physical-counts"
ADJ = f"{API}/stock-adjustments"


# -- Retest: stock adjustment maker-checker (old S-09) ------------------------------------------------------------

def test_pt_store_adjustment_creator_cannot_name_self(client, db, env):
    r = _adjust(client, env, env["keeper"], env["keeper"])
    assert r.status_code == 400, r.text


def test_pt_store_adjustment_creator_cannot_approve_own_and_stock_is_unchanged(client, db, env):
    _seed_stock(client, env, 20)
    r = _adjust(client, env, env["keeper"], env["manager"], qty=4)
    assert r.status_code == 200, r.text
    adj_id = r.json()["id"]
    own = client.post(f"{ADJ}/{adj_id}/approve", headers=_h(env["keeper"]))
    assert own.status_code == 403, own.text
    assert _on_hand(db, env) == 20


def test_pt_store_adjustment_approved_twice_posts_once(client, db, env):
    _seed_stock(client, env, 20)
    adj_id = _adjust(client, env, env["keeper"], env["manager"], qty=4).json()["id"]
    first = client.post(f"{ADJ}/{adj_id}/approve", headers=_h(env["manager"]))
    assert first.status_code == 200, first.text
    again = client.post(f"{ADJ}/{adj_id}/approve", headers=_h(env["manager"]))
    assert again.status_code == 409, again.text
    assert _on_hand(db, env) == 4


def test_pt_store_adjustment_unnamed_store_user_cannot_approve(client, db, env):
    _seed_stock(client, env, 20)
    adj_id = _adjust(client, env, env["keeper"], env["manager"], qty=4).json()["id"]
    r = client.post(f"{ADJ}/{adj_id}/approve", headers=_h(env["clerk"]))
    assert r.status_code == 403, r.text
    assert _on_hand(db, env) == 20


def test_pt_store_adjustment_admin_is_not_an_approver(client, db, env):
    _seed_stock(client, env, 20)
    adj_id = _adjust(client, env, env["keeper"], env["manager"], qty=4).json()["id"]
    admin = _user(db, "pt.store.admin@premnathrail.com")
    admin.role = "admin"
    db.commit()
    r = client.post(f"{ADJ}/{adj_id}/approve", headers=_h(admin))
    assert r.status_code == 403, r.text
    assert _on_hand(db, env) == 20


def test_pt_store_adjustment_cannot_be_approved_after_rejection(client, db, env):
    _seed_stock(client, env, 20)
    adj_id = _adjust(client, env, env["keeper"], env["manager"], qty=4).json()["id"]
    rej = client.post(f"{ADJ}/{adj_id}/reject", json={"reason": "Recount rack B"}, headers=_h(env["manager"]))
    assert rej.status_code == 200, rej.text
    again = client.post(f"{ADJ}/{adj_id}/approve", headers=_h(env["manager"]))
    assert again.status_code == 409, again.text
    assert _on_hand(db, env) == 20


# -- PT-MNY-03: the person who counted approves the count differences --------------------------------------------

@pytest.mark.xfail(strict=True, reason="PT-MNY-03 physical count: the user who entered the counted quantities can approve "
                                       "the resulting stock adjustment when a colleague submits it (only the submitter is "
                                       "excluded from approval)")
def test_pt_store_counter_cannot_approve_the_differences_they_counted(client, db, env):
    _seed_stock(client, env, 20)
    counter, submitter = env["keeper"], env["clerk"]
    count = client.post(PC, json={"location_id": env["loc"].id}, headers=_h(counter))
    assert count.status_code == 201, count.text
    count = count.json()
    line = count["items"][0]
    # The counter records 2 on the shelf (book 20): an 18-unit write-off.
    r = client.put(f"{PC}/{count['id']}/counts", json={"lines": [{"line_id": line["id"], "counted_quantity": 2}]}, headers=_h(counter))
    assert r.status_code == 200, r.text
    # A colleague submits and names the counter as approver (allowed: the counter is not the submitter).
    sub = client.post(f"{PC}/{count['id']}/submit", json={"approver_id": counter.id}, headers=_h(submitter))
    assert sub.status_code == 200, sub.text
    adj_id = sub.json()["adjustment_id"]
    # Expected: the person whose count created the difference is refused (four-eyes on the count itself).
    r = client.post(f"{ADJ}/{adj_id}/approve", headers=_h(counter))
    assert r.status_code == 403, r.text
    assert _on_hand(db, env) == 20
    db.expire_all()
    assert db.get(StorePhysicalCount, count["id"]).status == "submitted"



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
