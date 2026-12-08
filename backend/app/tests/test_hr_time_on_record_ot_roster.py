"""2026-12-08 owner: time evaluation, overtime, shift roster, registers and the HR dashboard work on the
HR employee record (profile_id), so a person with NO portal login is evaluated, rostered and counted like
everyone else, and HR can enter overtime for them (saved approved at once, in the ADP export)."""
import csv
import io
from datetime import date, time, timedelta

import pytest

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.overtime import HrOvertime
from app.modules.hr.models.roster import HrShiftPattern, HrShiftRoster
from app.modules.hr.services.dashboard import build_dashboard
from app.modules.main.models.notification import Notification
from app.tests.test_cov_hr_support import *  # noqa: F401,F403
from app.tests.test_cov_hr_support import IST
from app.tests.test_hr_safety_time_eval import ME, HR_ATT, TE, _freeze_more, _punch, _user, org  # noqa: F401 — fixtures

DASH = ["hr:dashboard:view"]


def _row(db, prof, d, ci, co, status="present"):
    """An attendance row of an HR record with no login (as machine punches would create)."""
    from datetime import datetime

    r = HrAttendance(user_id=None, profile_id=prof.id, attendance_date=d, status=status, source="biometric",
                     check_in=datetime.combine(d, ci).replace(tzinfo=IST),
                     check_out=datetime.combine(d, co).replace(tzinfo=IST) if co else None)
    db.add(r)
    db.commit()
    return r


@pytest.fixture
def worker(db, org):
    """A no-login record at the same plant, with a supervisor account."""
    return make_record(db, "Ramesh Kumar", employee_code="W100", branch_id=org["plant"].id, shift_id=org["shift"].id,
                       reporting_manager_id=org["mgr"].id)


def test_month_evaluation_of_a_no_login_record_from_attendance_rows(client, db, org, worker):
    _row(db, worker, date(2026, 10, 5), time(8, 0), time(20, 0))   # 690 worked -> 150 OT
    r = client.get(f"{TE}/record/{worker.id}", params={"year": 2026, "month": 10}, headers=hdr(org["hr"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["employee"]["profile_id"] == worker.id and body["employee"]["has_login"] is False
    assert body["employee"]["user_id"] is None and body["employee"]["user_name"] == "Ramesh Kumar"
    day = next(d for d in body["days"] if d["date"] == "2026-10-05")
    assert day["worked_minutes"] == 690 and day["ot_minutes"] == 150
    # The month list carries the record with profile_id / has_login too.
    month = client.get(f"{TE}/month", params={"year": 2026, "month": 10}, headers=hdr(org["hr"])).json()
    item = next(i for i in month["items"] if i["profile_id"] == worker.id)
    assert item["has_login"] is False and item["user_id"] is None and item["ot_minutes"] == 150


def test_employee_route_by_account_still_resolves_to_the_record(client, db, org):
    _punch(db, org["emp"], date(2026, 10, 5), time(9, 0), time(17, 30))
    r = client.get(f"{TE}/employee/{org['emp'].id}", params={"year": 2026, "month": 10}, headers=hdr(org["hr"]))
    assert r.status_code == 200 and r.json()["employee"]["has_login"] is True
    no_rec = make_user(db, "te.norecord@premnathrail.com")
    r = client.get(f"{TE}/employee/{no_rec.id}", headers=hdr(org["hr"]))
    assert r.status_code == 404 and "no HR employee record" in r.json()["detail"]


def test_me_without_a_record_says_how_to_fix_it(client, db, org):
    lone = _user(db, "te.lone@premnathrail.com", ME)
    r = client.get(f"{TE}/me", headers=hdr(lone))
    assert r.status_code == 404 and "Link HR employee" in r.json()["detail"]
    assert client.get(f"{TE}/overtime/me", headers=hdr(lone)).status_code == 404


def test_hr_enters_overtime_for_a_no_login_record_approved_and_in_the_export(client, db, org, worker):
    hr = org["hr"]
    _row(db, worker, date(2026, 10, 5), time(8, 0), time(20, 0))   # 150 computed minutes
    r = client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json={
        "profile_id": worker.id, "work_date": "2026-10-05", "claimed_minutes": 120, "reason": "Dispatch rush"})
    assert r.status_code == 200, r.text
    ot = r.json()
    assert ot["status"] == "approved" and ot["approved_minutes"] == 120 and ot["claimed_minutes"] == 120
    assert ot["profile_id"] == worker.id and ot["user_id"] is None and ot["has_login"] is False
    assert ot["employee_name"] == "Ramesh Kumar" and ot["entered_by_name"] == hr.name
    row = db.query(HrOvertime).filter_by(request_no=ot["request_no"]).one()
    assert row.created_by_id == hr.id and row.decided_by_id == hr.id and row.user_id is None
    # The supervisor's account got a bell.
    db.expire_all()
    assert db.query(Notification).filter_by(user_id=org["mgr"].id, entity_id=row.id).count() == 1
    # The ADP export carries the no-login person's approved OT.
    x = client.get(f"{TE}/export", params={"year": 2026, "month": 10}, headers=hdr(hr))
    assert x.status_code == 200
    rows = list(csv.DictReader(io.StringIO(x.text)))
    mine = next(i for i in rows if i["Employee code"] == "W100")
    assert mine["Employee"] == "Ramesh Kumar" and mine["OT hours approved (pay at 2x)"] == "2.00"
    # Listed for HR; a second entry for the same day is refused.
    lst = client.get(f"{TE}/overtime", params={"profile_id": worker.id}, headers=hdr(hr)).json()
    assert [o["request_no"] for o in lst] == [ot["request_no"]]
    dup = client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json={
        "profile_id": worker.id, "work_date": "2026-10-05", "claimed_minutes": 60, "reason": "again"})
    assert dup.status_code == 409 and ot["request_no"] in dup.json()["detail"]
    # HR can take back a wrong entry; it leaves the export.
    c = client.post(f"{TE}/overtime/{ot['id']}/cancel", headers=hdr(hr))
    assert c.status_code == 200 and c.json()["status"] == "cancelled"


def test_overtime_for_a_linked_employee_is_refused_409(client, db, org):
    r = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json={
        "profile_id": pid(db, org["emp"]), "work_date": "2026-10-05", "claimed_minutes": 60, "reason": "Dispatch"})
    assert r.status_code == 409
    assert "has a portal login, so they claim overtime themselves from My HR > Attendance" in r.json()["detail"]
    assert db.query(HrOvertime).count() == 0


def test_overtime_for_employee_permission_scope_caps_and_lock(client, db, org, worker, monkeypatch):
    body = {"profile_id": worker.id, "work_date": "2026-10-05", "claimed_minutes": 60, "reason": "Dispatch"}
    # Permission: a plain employee (My HR only) cannot enter overtime for someone else.
    r = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["emp"]), json=body)
    assert r.status_code == 403
    assert client.post(f"{TE}/overtime/for-employee", headers=hdr(org["mgr"]), json=body).status_code == 403
    # Data scope: HR with 'own records' access cannot reach a record outside it.
    import app.modules.hr.services.approvals as ap
    from app.core import data_scope
    narrow = _user(db, "te.narrow@premnathrail.com", ME + HR_ATT, branch_id=org["plant"].id)
    with monkeypatch.context() as mp:
        mp.setattr(ap, "user_scope", lambda u, m: "own")
        mp.setattr(data_scope, "user_scope", lambda u, m: "own")
        r = client.post(f"{TE}/overtime/for-employee", headers=hdr(narrow), json={**body, "profile_id": worker.id})
    assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"]
    # Unknown record, future date, below the minimum, over the daily limit.
    assert client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json={**body, "profile_id": 999999}).status_code == 404
    f = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json={**body, "work_date": "2026-10-20"})
    assert f.status_code == 400 and "in the future" in f.json()["detail"]
    m = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json={**body, "claimed_minutes": 5})
    assert m.status_code == 400 and "below the minimum" in m.json()["detail"]
    # Not eligible for overtime.
    worker.ot_eligible = False
    db.commit()
    e = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json=body)
    assert e.status_code == 403 and "not eligible for overtime" in e.json()["detail"]
    worker.ot_eligible = None
    db.commit()
    # Quarterly limit blocks (the day has 150 computed minutes).
    _row(db, worker, date(2026, 10, 5), time(8, 0), time(20, 0))
    import app.modules.hr.settings as hs
    real = hs.get_setting
    with monkeypatch.context() as mp:
        mp.setattr(hs, "get_setting", lambda d, k: 100 if k == "ot_quarter_cap_minutes" else real(d, k))
        q = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json={**body, "claimed_minutes": 150})
    assert q.status_code == 400 and "quarterly limit" in q.json()["detail"]
    # A locked payroll month refuses it.
    lk = client.post(f"{HR}/attendance-periods/lock", json={"year": 2026, "month": 9}, headers=hdr(org["hr"]))
    assert lk.status_code == 200, lk.text
    p = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json={**body, "work_date": "2026-09-10"})
    assert p.status_code == 409 and "locked" in p.json()["detail"]


def test_generate_skips_no_login_and_own_record_and_lists_the_computed_overtime(client, db, org, worker):
    _row(db, worker, date(2026, 10, 5), time(8, 0), time(20, 0))
    _punch(db, org["emp"], date(2026, 10, 5), time(8, 0), time(20, 0))
    make_profile(db, org["hr"], branch_id=org["plant"].id)       # HR's own record: skipped (four-eyes)
    _punch(db, org["hr"], date(2026, 10, 5), time(8, 0), time(20, 0))
    r = client.post(f"{TE}/overtime/generate", json={"year": 2026, "month": 10}, headers=hdr(org["hr"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["raised"] == 1 and "entered_for_no_login" not in body and body["errors"] == []
    assert body["no_login"] == [{"profile_id": worker.id, "employee_name": "Ramesh Kumar", "employee_code": "W100",
                                 "work_date": "2026-10-05", "ot_minutes": 150}]
    assert db.query(HrOvertime).filter_by(profile_id=worker.id).count() == 0     # nothing auto-approved
    e = db.query(HrOvertime).filter_by(profile_id=pid(db, org["emp"])).one()
    assert e.status == "pending" and e.user_id == org["emp"].id   # a person with a login goes to their manager
    assert db.query(HrOvertime).filter_by(profile_id=pid(db, org["hr"])).count() == 0
    # HR enters the listed overtime one by one.
    ok = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json={
        "profile_id": worker.id, "work_date": "2026-10-05", "claimed_minutes": 150, "reason": "From time evaluation"})
    assert ok.status_code == 200 and ok.json()["status"] == "approved"
    again = client.post(f"{TE}/overtime/generate", json={"year": 2026, "month": 10}, headers=hdr(org["hr"])).json()
    assert again["raised"] == 0 and again["no_login"] == []
    # Needs Attendance > Edit.
    assert client.post(f"{TE}/overtime/generate", json={"year": 2026, "month": 10}, headers=hdr(org["emp"])).status_code == 403


def test_for_employee_is_bounded_by_the_days_attendance_and_computed_overtime(client, db, org, worker):
    hr = org["hr"]
    body = {"profile_id": worker.id, "work_date": "2026-10-05", "claimed_minutes": 60, "reason": "Dispatch"}
    r = client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json=body)
    assert r.status_code == 409
    assert r.json()["detail"] == ("No attendance on 05-10-2026 for Ramesh Kumar, so there is no overtime to enter. "
                                  "Mark the day first (HR > Attendance).")
    _row(db, worker, date(2026, 10, 5), time(8, 0), time(20, 0))      # 150 computed
    over = client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json={**body, "claimed_minutes": 151})
    assert over.status_code == 409 and "2.50 h (150 minutes) of overtime computed" in over.json()["detail"]
    assert client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json={**body, "claimed_minutes": 150}).status_code == 200
    # A day marked present without punches computes no overtime.
    _row(db, worker, date(2026, 10, 6), time(9, 0), None)
    n = client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json={**body, "work_date": "2026-10-06"})
    assert n.status_code == 409 and "0.00 h" in n.json()["detail"]


def test_for_employee_allows_a_deactivated_account_and_refuses_only_a_working_login(client, db, org):
    hr = org["hr"]
    gone = make_user(db, "te.gone@premnathrail.com", apps=(), is_active=False, branch_id=org["plant"].id)
    prof = make_profile(db, gone, employee_code="W200", branch_id=org["plant"].id, shift_id=org["shift"].id)
    _punch(db, gone, date(2026, 10, 5), time(8, 0), time(20, 0))
    r = client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json={
        "profile_id": prof.id, "work_date": "2026-10-05", "claimed_minutes": 100, "reason": "Dispatch"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "approved" and r.json()["has_login"] is True and r.json()["login_active"] is False
    assert r.json()["entered_by_name"] == hr.name
    # An active login is refused.
    act = client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json={
        "profile_id": pid(db, org["emp"]), "work_date": "2026-10-05", "claimed_minutes": 60, "reason": "Dispatch"})
    assert act.status_code == 409 and "has a portal login" in act.json()["detail"]


def test_for_employee_four_eyes_on_own_record_admin_exempt(client, db, org):
    from app.modules.hr.services.calendar import OWN_RECORD_MSG

    hr = org["hr"]
    mine = make_profile(db, hr, branch_id=org["plant"].id)
    body = {"profile_id": mine.id, "work_date": "2026-10-05", "claimed_minutes": 60, "reason": "Dispatch"}
    r = client.post(f"{TE}/overtime/for-employee", headers=hdr(hr), json=body)
    assert r.status_code == 403 and r.json()["detail"] == OWN_RECORD_MSG
    # An admin is not blocked by the four-eyes rule (the usual rules still apply: a working login claims for themself).
    admin = make_user(db, "te.admin@premnathrail.com", apps=(), role="admin", branch_id=org["plant"].id)
    own = make_profile(db, admin, branch_id=org["plant"].id)
    a = client.post(f"{TE}/overtime/for-employee", headers=hdr(admin), json={**body, "profile_id": own.id})
    assert a.status_code == 409 and "has a portal login" in a.json()["detail"]


def test_cancel_of_hr_entered_overtime_needs_attendance_edit(client, db, org, worker):
    _row(db, worker, date(2026, 10, 5), time(8, 0), time(20, 0))
    ot = client.post(f"{TE}/overtime/for-employee", headers=hdr(org["hr"]), json={
        "profile_id": worker.id, "work_date": "2026-10-05", "claimed_minutes": 60, "reason": "Dispatch"}).json()
    assert client.post(f"{TE}/overtime/{ot['id']}/cancel", headers=hdr(org["mgr"])).status_code == 403
    assert client.post(f"{TE}/overtime/{ot['id']}/cancel", headers=hdr(org["emp"])).status_code == 403
    assert client.post(f"{TE}/overtime/{ot['id']}/cancel", headers=hdr(org["hr"])).json()["status"] == "cancelled"


def test_rows_carry_login_active(client, db, org, worker):
    r = client.get(f"{TE}/record/{worker.id}", params={"year": 2026, "month": 10}, headers=hdr(org["hr"])).json()
    assert r["employee"]["has_login"] is False and r["employee"]["login_active"] is False
    month = client.get(f"{TE}/month", params={"year": 2026, "month": 10}, headers=hdr(org["hr"])).json()
    emp = next(i for i in month["items"] if i["profile_id"] == pid(db, org["emp"]))
    assert emp["has_login"] is True and emp["login_active"] is True


# ─────────────────────────── roster ───────────────────────────

def test_roster_lists_sets_and_generates_for_a_no_login_record(client, db, org, worker):
    hr, shift = org["hr"], org["shift"]
    q = {"from": "2026-10-12", "to": "2026-10-18"}
    grid = client.get(f"{HR}/roster", params=q, headers=hdr(hr)).json()
    row = next(i for i in grid["items"] if i["profile_id"] == worker.id)
    assert row["has_login"] is False and row["user_id"] is None and row["employee_code"] == "W100"
    r = client.put(f"{HR}/roster/cells", headers=hdr(hr), json={"cells": [
        {"profile_id": worker.id, "date": "2026-10-13", "is_weekly_off": True}]})
    assert r.status_code == 200 and r.json()["saved"] == 1, r.text
    saved = db.query(HrShiftRoster).filter_by(profile_id=worker.id, roster_date=date(2026, 10, 13)).one()
    assert saved.user_id is None and saved.is_weekly_off
    pat = HrShiftPattern(code="ROT", name="GEN, GEN, off", cycle_days=3, pattern=["GEN", "GEN", "off"], is_active=True)
    db.add(pat)
    db.commit()
    pat = {"id": pat.id}
    g = client.post(f"{HR}/roster/generate", headers=hdr(hr), json={
        "pattern_id": pat["id"], "profile_ids": [worker.id], "from_date": "2026-10-19", "to_date": "2026-10-24"})
    assert g.status_code == 200 and g.json()["created"] == 6, g.text
    # user_ids are still accepted (resolved to the account's record).
    g2 = client.post(f"{HR}/roster/generate", headers=hdr(hr), json={
        "pattern_id": pat["id"], "user_ids": [org["emp"].id], "from_date": "2026-10-19", "to_date": "2026-10-20"})
    assert g2.status_code == 200 and g2.json()["created"] == 2
    assert db.query(HrShiftRoster).filter_by(profile_id=pid(db, org["emp"])).count() == 2
    # CSV import identifies by Employee ID; an unknown one is named.
    hr.granular_permissions = list(hr.granular_permissions) + ["hr:attendance:import"]
    db.commit()
    csv_text = f"employee_code,email,date,shift,weekly_off\nW100,,26-10-2026,{shift.code},\nZ999,,26-10-2026,{shift.code},\n"
    imp = client.post(f"{HR}/roster/import", files={"file": ("r.csv", csv_text, "text/csv")}, headers=hdr(hr)).json()
    assert imp["saved"] == 1 and "Employee ID 'Z999' is not an HR record" in imp["errors"][0]["message"]


def test_roster_permission_and_scope(client, db, org, worker, monkeypatch):
    cell = {"cells": [{"profile_id": worker.id, "date": "2026-10-13", "is_weekly_off": True}]}
    assert client.put(f"{HR}/roster/cells", headers=hdr(org["emp"]), json=cell).status_code == 403
    from app.core import data_scope
    import app.modules.hr.services.approvals as ap
    narrow = _user(db, "te.rnarrow@premnathrail.com", ME + HR_ATT, branch_id=org["plant"].id)
    with monkeypatch.context() as mp:
        mp.setattr(ap, "user_scope", lambda u, m: "own")
        mp.setattr(data_scope, "user_scope", lambda u, m: "own")
        r = client.put(f"{HR}/roster/cells", headers=hdr(narrow), json=cell)
    assert r.status_code == 400 and "outside your HR data access" in r.json()["detail"]
    assert db.query(HrShiftRoster).filter_by(profile_id=worker.id).count() == 0
    # A cell with no person is refused with the fix.
    bad = client.put(f"{HR}/roster/cells", headers=hdr(org["hr"]), json={"cells": [{"date": "2026-10-13", "is_weekly_off": True}]})
    assert bad.status_code == 422


# ─────────────────────────── registers & dashboard ───────────────────────────

def test_muster_roll_and_form12_list_the_no_login_record(client, db, org, worker):
    _row(db, worker, date(2026, 10, 1), time(9, 0), time(17, 30))
    hr = _user(db, "te.reg@premnathrail.com", ME + HR_ATT + ["hr:reports:view", "hr:reports:print", "hr:reports:export"],
               branch_id=org["plant"].id)
    r = client.post(f"{HR}/registers", json={"register_type": "form25", "branch_id": org["plant"].id, "year": 2026, "month": 10},
                    headers=hdr(hr))
    assert r.status_code == 200, r.text
    spec = client.get(f"{HR}/registers/{r.json()['id']}/preview", headers=hdr(hr)).json()["spec"]
    mine = next(x for x in spec["sections"][0]["rows"] if "W100" in x[0])
    assert "Ramesh Kumar" in mine[0] and mine[1] == "P"
    f12 = client.post(f"{HR}/registers", json={"register_type": "form12", "branch_id": org["plant"].id, "year": 2026}, headers=hdr(hr)).json()
    s12 = client.get(f"{HR}/registers/{f12['id']}/preview", headers=hdr(hr)).json()["spec"]
    assert any("W100" in r[2] and "Ramesh Kumar" in r[1] for r in s12["sections"][0]["rows"])


def test_dashboard_counts_include_no_login_records(client, db, org, worker):
    exited = make_record(db, "Left Worker", employee_code="W101", employment_status="exited", branch_id=org["plant"].id)  # noqa: F841
    _row(db, worker, TODAY, time(9, 0), None)
    d = build_dashboard(db, today=TODAY)
    # linked: hr, mgr, emp (mgr/hr have no records) -> only emp has a record; plus the one active no-login record.
    linked = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id.isnot(None), HrEmployeeProfile.employment_status != "exited").count()
    assert d["headcount"]["total"] == linked + 1
    assert d["attendance_today"]["headcount"] == linked + 1 and d["attendance_today"]["present"] == 1
    assert d["attendance_today"]["not_marked"] == linked
    # Through the route, with the dashboard permission; and denied without it.
    ok = _user(db, "te.dash@premnathrail.com", DASH, branch_id=org["plant"].id)
    r = client.get(f"{HR}/dashboard", headers=hdr(ok))
    assert r.status_code == 200, r.text
    assert r.json()["headcount"]["total"] == linked + 1
    assert client.get(f"{HR}/dashboard", headers=hdr(org["emp"])).status_code == 403


def test_dashboard_on_leave_and_probation_rows_carry_profile_id_for_no_login(db, org, worker):
    from app.modules.hr.models.leave import HrLeaveRequest
    from decimal import Decimal

    lt = make_leave_type(db)
    db.add(HrLeaveRequest(request_no="LV-2026-7001", user_id=None, profile_id=worker.id, leave_type_id=lt.id, from_date=TODAY,
                          to_date=TODAY + timedelta(days=1), days=Decimal("2"), status="approved"))
    worker.probation_status = "on_probation"
    worker.probation_end_date = TODAY + timedelta(days=10)
    db.commit()
    d = build_dashboard(db, today=TODAY)
    lv = next(x for x in d["on_leave_today"] if x["profile_id"] == worker.id)
    assert lv["user_id"] is None and lv["has_login"] is False and lv["name"] == "Ramesh Kumar" and lv["employee_code"] == "W100"
    pr = next(x for x in d["probation"]["items"] if x["profile_id"] == worker.id)
    assert pr["user_id"] is None and pr["has_login"] is False


def test_dashboard_probation_keeps_a_record_whose_account_is_deactivated(db, org):
    gone = make_user(db, "te.dash.gone@premnathrail.com", apps=(), is_active=False, branch_id=org["plant"].id)
    p = make_profile(db, gone, employee_code="W300", branch_id=org["plant"].id, probation_status="on_probation",
                     probation_end_date=TODAY + timedelta(days=5))
    d = build_dashboard(db, today=TODAY)
    item = next(x for x in d["probation"]["items"] if x["profile_id"] == p.id)
    assert item["has_login"] is True and item["login_active"] is False
    assert d["headcount"]["total"] >= 1
