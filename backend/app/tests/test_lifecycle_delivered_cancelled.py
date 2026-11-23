"""Owner, 2026-11-23: the last stage "Closed / Delivered" became Delivered -> Closed, plus Cancelled;
machine statuses Manufacturing Under Progress / Work in Progress were removed."""
from app.modules.erp.models.project import Project as Machine
from app.modules.erp.schemas.project import PROJECT_STATUSES
from app.modules.projects import lifecycle
from app.tests.test_pm_lifecycle_stage import API, auth, make_user


def test_stage_order_and_service_gate():
    assert lifecycle.LIFECYCLE_STAGES[-3:] == ("delivered", "closed", "cancelled")
    assert lifecycle.stage_label("delivered") == "Delivered" and lifecycle.stage_label("closed") == "Closed"
    assert lifecycle.is_serviceable("delivered") and lifecycle.is_serviceable("closed")
    assert not lifecycle.is_serviceable("cancelled")
    assert "manufacturing_under_progress" not in PROJECT_STATUSES and "work_in_progress" not in PROJECT_STATUSES


def test_machine_cancelled_needs_a_reason(client, db):
    admin = make_user(db, "lc.cancel@x.com", apps=("projects", "erp"), role="admin")
    m = Machine(serial_number="PEW-CAN-1", lifecycle_stage="design")
    db.add(m)
    db.commit()
    url = f"{API}/erp/projects/{m.id}/lifecycle-stage"
    r = client.patch(url, headers=auth(admin), json={"stage": "cancelled"})
    assert r.status_code == 422 and "reason" in r.json()["detail"], r.text
    r = client.patch(url, headers=auth(admin), json={"stage": "cancelled", "reason": "Order withdrawn"})
    assert r.status_code == 200, r.text
    assert r.json()["lifecycle_stage_label"] == "Cancelled" and r.json()["serviceable"] is False


def test_removed_status_is_refused(client, db):
    admin = make_user(db, "lc.status@x.com", apps=("erp",), role="admin")
    r = client.post(f"{API}/erp/projects", json={"serial_number": "PEW-ST-1", "status": "work_in_progress"}, headers=auth(admin))
    assert r.status_code == 422
