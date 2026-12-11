"""HR › Lifecycle updates (owner, 2026-12-10):
- cards count the events of the picked year, the list takes a year filter;
- Confirmation card counts the people on probation;
- a joining takes an explicit "probation applies?" choice (Yes needs the end date);
- HR marks the whole checklist done in one go;
- after an exit no attendance is recorded any more (punch import, manual mark, day evaluation)."""
from datetime import date

import pytest

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.lifecycle import HrLifecycleEvent
from app.modules.hr.services.exit_stop import attendance_stopped
from app.tests.test_cov_hr_support import (  # noqa: F401 — frozen_hr_clock is an autouse fixture
    HR, frozen_hr_clock, hdr, make_branch, make_dept, make_user,
)

LC = f"{HR}/lifecycle"


def _worker(db, code, name, **fields):
    p = HrEmployeeProfile(user_id=None, full_name=name, employee_code=code, worker_type=fields.pop("worker_type", "factory"),
                          employment_status=fields.pop("employment_status", "active"), **fields)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@pytest.fixture
def world(db):
    plant = make_branch(db, "P1")
    shop = make_dept(db, "SHOP1", "Workshop P1", branch_id=plant.id)
    hr = make_user(db, "hr.lifecycle@premnathrail.com")
    return dict(plant=plant, shop=shop, hr=hr)


def _joining(client, w, name="New Joiner", worker_type="factory", **extra):
    r = client.post(f"{LC}/events", headers=hdr(w["hr"]), json={
        "event_type": "joining", "candidate_name": name, "worker_type": worker_type, "status": "in_progress",
        "effective_date": "2026-10-01", "to_branch_id": w["plant"].id, "to_department_id": w["shop"].id, **extra})
    assert r.status_code == 200, r.text
    return r.json()


def test_hr_ticks_checklist_then_joining_with_probation_yes_needs_end_date(client, db, world):
    ev = _joining(client, world)
    for title in ("Collect documents", "ID card issued"):
        a = client.post(f"{LC}/events/{ev['id']}/items", headers=hdr(world["hr"]), json={"category": "hr", "title": title})
        assert a.status_code in (200, 201), a.text
    # No one-click "mark all": HR ticks each step (owner, 2026-12-10).
    assert client.post(f"{LC}/events/{ev['id']}/items/complete-all", headers=hdr(world["hr"])).status_code in (404, 405)
    items = client.get(f"{LC}/events/{ev['id']}", headers=hdr(world["hr"])).json()["items"]
    for it in items:
        r = client.patch(f"{LC}/items/{it['id']}", headers=hdr(world["hr"]), json={"status": "done"})
        assert r.status_code == 200, r.text
        assert r.json()["owner_user_id"] is None

    no_date = client.post(f"{LC}/events/{ev['id']}/complete", headers=hdr(world["hr"]), json={"employment_type": "permanent", "probation": True})
    assert no_date.status_code == 400 and "probation end date" in no_date.json()["detail"].lower()

    r = client.post(f"{LC}/events/{ev['id']}/complete", headers=hdr(world["hr"]),
                    json={"employment_type": "permanent", "probation": True, "probation_end_date": "2026-12-31"})
    assert r.status_code == 200, r.text
    db.expire_all()
    p = db.get(HrEmployeeProfile, r.json()["profile_id"])
    assert (p.probation_status, p.probation_end_date, p.employment_status) == ("on_probation", date(2026, 12, 31), "active")

    counts = client.get(f"{LC}/events/counts", params={"year": 2026}, headers=hdr(world["hr"])).json()
    assert counts["on_probation"] == 1 and counts["year_by_type"]["joining"] == 1 and 2026 in counts["years"]
    people = client.get(f"{LC}/events/probation", headers=hdr(world["hr"])).json()
    assert [x["name"] for x in people] == ["New Joiner"] and people[0]["has_login"] is False


def test_joining_probation_no_starts_confirmed_even_for_trainee(client, db, world):
    ev = _joining(client, world, name="Trainee No Probation", worker_type="housekeeping")
    for it in client.get(f"{LC}/events/{ev['id']}", headers=hdr(world["hr"])).json()["items"]:
        client.patch(f"{LC}/items/{it['id']}", headers=hdr(world["hr"]), json={"status": "done"})
    r = client.post(f"{LC}/events/{ev['id']}/complete", headers=hdr(world["hr"]),
                    json={"employment_type": "trainee", "probation": False, "probation_end_date": "2026-12-31"})
    assert r.status_code == 200, r.text
    db.expire_all()
    p = db.get(HrEmployeeProfile, r.json()["profile_id"])
    assert (p.probation_status, p.probation_end_date, p.worker_type) == ("not_applicable", None, "housekeeping")


def test_year_filter_on_list_and_counts(client, db, world):
    old = HrLifecycleEvent(event_no="LC-2025-0001", event_type="joining", status="completed", candidate_name="Old Joiner",
                           effective_date=date(2025, 3, 1))
    db.add(old)
    db.commit()
    now = _joining(client, world, name="This Year")
    ids = lambda y: {e["id"] for e in client.get(f"{LC}/events", params={"year": y}, headers=hdr(world["hr"])).json()}  # noqa: E731
    assert ids(2025) == {old.id} and ids(2026) == {now["id"]}
    c25 = client.get(f"{LC}/events/counts", params={"year": 2025}, headers=hdr(world["hr"])).json()
    assert c25["year_by_type"]["joining"] == 1 and c25["open_by_type"]["joining"] == 1  # open = today, not per year
    assert set(c25["years"]) >= {2025, 2026}
    bad = client.get(f"{LC}/events", params={"year": 1900}, headers=hdr(world["hr"]))
    assert bad.status_code == 400


def test_attendance_stops_after_exit(client, db, world):
    gone = _worker(db, "WX-1", "Left Worker", employment_status="exited", date_of_exit=date(2026, 10, 3),
                   branch_id=world["plant"].id, department_id=world["shop"].id)
    assert not attendance_stopped(gone, date(2026, 10, 3)) and attendance_stopped(gone, date(2026, 10, 4))

    csv_text = "employee_code,timestamp,direction\nWX-1,2026-10-03 09:00,in\nWX-1,2026-10-05 09:00,in\n"
    r = client.post(f"{HR}/punches/import", files={"file": ("p.csv", csv_text.encode(), "text/csv")}, headers=hdr(world["hr"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["inserted"] == 1  # the last working day is still taken
    assert len(body["errors"]) == 1 and "exited on 03-10-2026" in body["errors"][0]["message"]

    m = client.put(f"{HR}/attendance/entries", headers=hdr(world["hr"]),
                   json={"profile_id": gone.id, "attendance_date": "2026-10-05", "status": "present"})
    assert m.status_code == 409 and "exited on 03-10-2026" in m.json()["detail"]
    ok = client.put(f"{HR}/attendance/entries", headers=hdr(world["hr"]),
                    json={"profile_id": gone.id, "attendance_date": "2026-10-03", "status": "present"})
    assert ok.status_code == 200, ok.text
    assert db.query(HrAttendance).filter(HrAttendance.profile_id == gone.id, HrAttendance.attendance_date > date(2026, 10, 3)).count() == 0
