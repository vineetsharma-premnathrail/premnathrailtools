"""HR expense claims (draft -> submit -> approve/reject -> paid) and the
visitor log (pre-register, reception check-in/out, cancel), plus the
self-service vs HR-team access split for both."""
from datetime import date

import pytest

from app.modules.hr.models.expense import HrExpenseClaim
from app.modules.hr.models.visitor import HrVisitor
from app.tests.test_cov_hr_support import *  # noqa: F401,F403

E = f"{HR}/expenses"
V = f"{HR}/visitors"

SELF_SERVICE_BUG = (
    "BUG: self-service gated by full-HR check — require_hr_module is applied router-wide in "
    "app/main.py (include_router(..., dependencies=[Depends(require_hr_module)])) so an employee "
    "without the 'hr' app gets 403 on My HR claims/visitor endpoints that use get_current_user"
)

PAST = "2025-01-10"


@pytest.fixture
def org(db):
    plant = make_branch(db, "P1")
    hr = make_user(db, "hr.accounts@premnathrail.com", branch_id=plant.id)
    mgr = make_user(db, "claims.manager@premnathrail.com", branch_id=plant.id)
    emp = make_user(db, "field.engineer@premnathrail.com", branch_id=plant.id, reporting_manager_id=mgr.id)
    return {"plant": plant, "hr": hr, "mgr": mgr, "emp": emp}


# ─────────────────────────── expense claims ───────────────────────────
# 2026-12-04 (owner): claims are no longer filed in the portal. Creating or
# submitting one is refused with 410; old rows stay in the database.

def test_claim_create_and_submit_are_retired(client, db, org):
    emp = org["emp"]
    r = client.post(E, json={"title": "Taxi", "items": [{"expense_date": PAST, "category": "local_conveyance",
                                                         "amount": "200"}]}, headers=hdr(emp))
    assert r.status_code == 410, r.text
    assert "no longer filed in the portal" in r.json()["detail"]
    assert db.query(HrExpenseClaim).count() == 0

    old = HrExpenseClaim(claim_no="EXP-2025-0001", user_id=emp.id, title="Old claim", claim_date=date(2025, 1, 10),
                         status="draft")
    db.add(old)
    db.commit()
    r = client.post(f"{E}/{old.id}/submit", headers=hdr(emp))
    assert r.status_code == 410, r.text
    db.refresh(old)
    assert old.status == "draft"


def test_claim_hr_screens_need_hr_app(client, db, org):
    outsider = make_user(db, "p2p.buyer@premnathrail.com", apps=("p2p",))
    assert client.get(E, headers=hdr(outsider)).status_code == 403
    assert client.post(f"{E}/1/mark-paid", json={"payment_reference": "X"}, headers=hdr(outsider)).status_code == 403


# ─────────────────────────── visitors ───────────────────────────

def test_employee_preregisters_and_reception_checks_in_out(client, db, org):
    emp, hr = org["emp"], org["hr"]
    r = client.post(V, json={"visitor_name": "Ravi Kumar", "visitor_company": "Acme Bearings",
                             "purpose": "Vendor audit", "id_proof_last4": "1234 5678 9012"}, headers=hdr(emp))
    assert r.status_code == 201, r.text
    v = r.json()
    assert v["status"] == "expected" and v["host_user_id"] == emp.id and v["branch_id"] == org["plant"].id
    assert v["id_proof_last4"] == "9012"
    assert v["visit_no"].startswith("VIS-")

    r = client.post(f"{V}/{v['id']}/check-in", json={"badge_no": "B-7", "check_in_at": "2026-10-07T09:00:00"}, headers=hdr(hr))
    assert r.status_code == 200 and r.json()["status"] == "checked_in" and r.json()["badge_no"] == "B-7"
    r = client.post(f"{V}/{v['id']}/check-in", json={}, headers=hdr(hr))
    assert r.status_code == 409

    r = client.post(f"{V}/{v['id']}/check-out", json={"check_out_at": "2026-10-07T08:00:00"}, headers=hdr(hr))
    assert r.status_code == 400 and "before the check-in" in r.json()["detail"]
    r = client.post(f"{V}/{v['id']}/check-out", json={"check_out_at": "2026-10-07T11:30:00", "remarks": "Left"}, headers=hdr(hr))
    assert r.status_code == 200 and r.json()["status"] == "checked_out"
    r = client.post(f"{V}/{v['id']}/cancel", json={}, headers=hdr(emp))
    assert r.status_code == 409

    mine = client.get(f"{V}/mine", headers=hdr(emp)).json()
    assert [x["id"] for x in mine] == [v["id"]]


def test_visitor_permissions(client, db, org):
    emp, hr, mgr = org["emp"], org["hr"], org["mgr"]
    # Only reception may register for another host or check in a walk-in.
    # (Every user in this fixture holds the hr app, so use a fresh non-HR user
    #  for the negative cases — they are refused either by the module gate or the rule.)
    outsider = make_user(db, "visiting.host@premnathrail.com", apps=("crm",))
    assert client.post(V, json={"visitor_name": "X", "host_user_id": mgr.id}, headers=hdr(outsider)).status_code == 403
    assert client.post(V, json={"visitor_name": "X", "check_in_now": True}, headers=hdr(outsider)).status_code == 403

    r = client.post(V, json={"visitor_name": "Walk In", "host_user_id": mgr.id, "check_in_now": True}, headers=hdr(hr))
    assert r.status_code == 201 and r.json()["status"] == "checked_in" and r.json()["host_user_id"] == mgr.id

    v = client.post(V, json={"visitor_name": "Planned"}, headers=hdr(emp)).json()
    assert client.get(f"{V}/{v['id']}", headers=hdr(outsider)).status_code == 403
    r = client.post(f"{V}/{v['id']}/cancel", json={"remarks": "Postponed"}, headers=hdr(emp))
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert db.get(HrVisitor, v["id"]).remarks == "Cancelled: Postponed"


def test_reception_board_and_list_need_hr_app(client, db, org):
    outsider = make_user(db, "rnd.scientist@premnathrail.com", apps=("rnd",))
    for url in (V, f"{V}/board"):
        assert client.get(url, headers=hdr(outsider)).status_code == 403
    v = client.post(V, json={"visitor_name": "Gate"}, headers=hdr(org["emp"])).json()
    assert client.post(f"{V}/{v['id']}/check-in", json={}, headers=hdr(outsider)).status_code == 403
    r = client.get(f"{V}/board", headers=hdr(org["hr"]))
    assert r.status_code == 200 and set(r.json()) >= {"expected", "inside", "checked_out"}


@pytest.mark.xfail(reason=SELF_SERVICE_BUG, strict=True)
def test_employee_without_hr_app_can_preregister_own_visitor(client, db, org):
    plain = make_user(db, "plain.host@premnathrail.com", apps=("production",), branch_id=org["plant"].id)
    r = client.post(V, json={"visitor_name": "Supplier rep"}, headers=hdr(plain))
    assert r.status_code == 201, r.text
    assert client.get(f"{V}/mine", headers=hdr(plain)).status_code == 200
