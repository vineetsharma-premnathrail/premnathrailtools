"""Director hierarchy (owner, 2026-12-04): Company Info › Directors › Set hierarchy stores which
Director reports to which in users.reporting_manager_id (so the HR org chart draws it); loops,
non-Directors and changing your own line (non-admin) are refused; every change is audited."""
from app.modules.main.models.user import User
from app.tests.test_cov_org_company import API, audit_rows, auth, make_user, setup_company


def _directors(db, client, admin, n=3):
    people = [make_user(db, f"dh_{i}@premnathrail.com") for i in range(n)]
    r = client.put(f"{API}/partners", json={"user_ids": [p.id for p in people]}, headers=auth(admin))
    assert r.status_code == 200, r.text
    return people


def test_two_directors_under_one_head(client, db):
    admin = make_user(db, "dh_admin@premnathrail.com", role="admin")
    setup_company(client, admin)
    head, a, b = _directors(db, client, admin)
    lines = [{"user_id": head.id, "reports_to_id": None}, {"user_id": a.id, "reports_to_id": head.id},
             {"user_id": b.id, "reports_to_id": head.id}]
    r = client.put(f"{API}/partners/hierarchy", json={"lines": lines}, headers=auth(admin))
    assert r.status_code == 200, r.text
    got = {p["id"]: p["reports_to_id"] for p in r.json()}
    assert got == {head.id: None, a.id: head.id, b.id: head.id}
    db.expire_all()
    assert db.get(User, a.id).reporting_manager_id == head.id
    assert len(audit_rows(db, "company", "director_hierarchy_updated")) == 1


def test_loop_and_non_director_refused(client, db):
    admin = make_user(db, "dh_admin2@premnathrail.com", role="admin")
    setup_company(client, admin)
    a, b, c = _directors(db, client, admin)
    outsider = make_user(db, "dh_out@premnathrail.com")
    h = auth(admin)
    r = client.put(f"{API}/partners/hierarchy", json={"lines": [
        {"user_id": a.id, "reports_to_id": b.id}, {"user_id": b.id, "reports_to_id": a.id}]}, headers=h)
    assert r.status_code == 422 and "circle" in r.json()["detail"]
    r = client.put(f"{API}/partners/hierarchy", json={"lines": [{"user_id": a.id, "reports_to_id": outsider.id}]}, headers=h)
    assert r.status_code == 422 and "another Director" in r.json()["detail"]
    r = client.put(f"{API}/partners/hierarchy", json={"lines": [{"user_id": a.id, "reports_to_id": a.id}]}, headers=h)
    assert r.status_code == 422
    db.expire_all()
    assert db.get(User, a.id).reporting_manager_id is None  # nothing saved
