"""Attendance on the HR record, no portal login needed (owner, 2026-12-08).

The person is the HR record (`profile_id`). A machine punch of a record with no
login reaches attendance and the register; HR marks / imports days for such a
person; summary rows carry profile_id / user_id|null / has_login; a duplicate
(profile_id, date) is impossible; "Re-read machine punches" picks no-login
records up; a deactivated account keeps an employed record in the register;
a linked employee's My HR month still works.
"""
from datetime import date, datetime, time, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.biometric import HrAdmsRequest, HrBiometricCode, HrBiometricDevice
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import biometric as bio
from app.modules.hr.services.calendar import IST
from app.tests.test_cov_hr_support import *  # noqa: F401,F403

A = f"{HR}/attendance"
SN = "MB20REC001"
DAY = date(2026, 10, 5)  # a past Monday (TODAY is Wed 2026-10-07)


@pytest.fixture
def org(db):
    plant = make_branch(db, "P1", "Mon-Sat")
    shift = make_shift(db, "GEN", time(9, 0), time(17, 30), grace=10)
    hr = make_user(db, "rec.hr@premnathrail.com", branch_id=plant.id)
    emp = make_user(db, "rec.linked@premnathrail.com", branch_id=plant.id)
    make_profile(db, hr, branch_id=plant.id, employee_code="H1")
    make_profile(db, emp, branch_id=plant.id, shift_id=shift.id, employee_code="L1")
    worker = make_record(db, "Ram Worker", "W1", branch_id=plant.id, shift_id=shift.id)
    return {"plant": plant, "shift": shift, "hr": hr, "emp": emp, "worker": worker}


@pytest.fixture
def machine(db):
    d = HrBiometricDevice(serial_no=SN, approved_at=datetime.now(timezone.utc))
    db.add(d)
    db.commit()
    return d


def _code(db, dev, profile_id, code):
    db.add(HrBiometricCode(profile_id=profile_id, device_id=dev.id, code=code))
    db.commit()


def _push(client, lines):
    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content="".join(lines), headers={"Content-Type": "text/plain"})
    assert r.status_code == 200, r.text
    return r


def _line(code, when):
    return f"{code}\t{when}\t0\t1\t0\t0\n"


def test_ac28_machine_punch_of_no_login_record_reaches_register(client, db, org, machine):
    w = org["worker"]
    _code(db, machine, w.id, "501")
    _push(client, [_line("501", "2026-10-05 08:55:00"), _line("501", "2026-10-05 17:45:00")])
    punches = db.query(HrPunch).all()
    assert len(punches) == 2 and all(p.profile_id == w.id and p.user_id is None for p in punches)
    row = db.query(HrAttendance).filter_by(profile_id=w.id, attendance_date=DAY).one()
    assert row.user_id is None and row.status == "present" and row.check_in and row.check_out

    r = client.get(f"{A}/register", params={"date": DAY.isoformat()}, headers=hdr(org["hr"]))
    assert r.status_code == 200, r.text
    item = next(i for i in r.json()["items"] if i["profile_id"] == w.id)
    assert item["status"] == "present" and item["has_login"] is False and item["user_id"] is None
    assert item["user_name"] == "Ram Worker" and item["check_in_time"] and item["check_out_time"]


def test_ac30_unknown_user_id_stays_listed_as_not_linked(client, db, org, machine):
    _push(client, [_line("999", "2026-10-05 09:00:00")])
    assert db.query(HrPunch).count() == 0
    admin = make_user(db, "rec.admin@premnathrail.com", role="admin")
    r = client.get("/api/v1/hr/biometric/codes", headers=hdr(admin))
    assert r.status_code == 200
    body = r.json()
    assert body["not_linked"] == 1 and body["items"][0]["code"] == "999" and body["items"][0]["employee"] is None


def test_biometric_lists_show_record_with_profile_id(client, db, org, machine):
    w = org["worker"]
    _code(db, machine, w.id, "501")
    _push(client, [_line("501", "2026-10-05 09:00:00")])
    admin = make_user(db, "rec.admin2@premnathrail.com", role="admin")
    codes = client.get("/api/v1/hr/biometric/codes", headers=hdr(admin)).json()["items"]
    assert codes[0]["employee"]["profile_id"] == w.id and codes[0]["employee"]["has_login"] is False
    pun = client.get("/api/v1/hr/biometric/punches", params={"date": "2026-10-05"}, headers=hdr(admin)).json()["items"]
    assert pun[0]["employee"]["profile_id"] == w.id and pun[0]["counts"] is True


def test_ac32_hr_marks_and_imports_a_no_login_record(client, db, org):
    hr, w = org["hr"], org["worker"]
    r = client.put(f"{A}/entries", json={"profile_id": w.id, "attendance_date": "2026-10-05", "status": "present",
                                         "check_in": "09:05", "check_out": "17:40"}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    assert r.json()["profile_id"] == w.id and r.json()["user_id"] is None and r.json()["source"] == "manual"

    csv_text = ("employee_code,date,status,check_in,check_out\n"
                "W1,2026-10-06,present,09:00,17:30\n"
                "NOPE9,2026-10-06,present,09:00,17:30\n")
    r = client.post(f"{A}/import", files={"file": ("a.csv", csv_text.encode(), "text/csv")}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] == 1
    assert len(body["errors"]) == 1
    assert body["errors"][0]["message"].startswith("'NOPE9' is neither an Employee ID nor an Attendance ID (row 3)")
    assert db.query(HrAttendance).filter_by(profile_id=w.id).count() == 2


def test_mark_needs_an_employee_and_scope_is_enforced(client, db, org):
    hr = org["hr"]
    r = client.put(f"{A}/entries", json={"attendance_date": "2026-10-05", "status": "present"}, headers=hdr(hr))
    assert r.status_code == 422
    r = client.put(f"{A}/entries", json={"profile_id": 999999, "attendance_date": "2026-10-05", "status": "present"}, headers=hdr(hr))
    assert r.status_code == 404 and "doesn't exist" in r.json()["detail"]
    plain = make_user(db, "rec.plain@premnathrail.com", apps=())
    r = client.put(f"{A}/entries", json={"profile_id": org["worker"].id, "attendance_date": "2026-10-05", "status": "present"},
                   headers=hdr(plain))
    assert r.status_code == 403


def test_ac34_summary_and_lookups_include_no_login_row(client, db, org):
    hr, w = org["hr"], org["worker"]
    client.put(f"{A}/entries", json={"profile_id": w.id, "attendance_date": "2026-10-05", "status": "present"}, headers=hdr(hr))
    r = client.get(f"{A}/summary", params={"year": 2026, "month": 10}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    row = next(i for i in r.json()["items"] if i["profile_id"] == w.id)
    assert row["has_login"] is False and row["user_id"] is None and row["present"] == 1 and row["employee_code"] == "W1"
    linked = next(i for i in r.json()["items"] if i["profile_id"] == pid(db, org["emp"]))
    assert linked["has_login"] is True and linked["user_id"] == org["emp"].id
    looked = client.get(f"{A}/lookups", headers=hdr(hr)).json()
    assert w.id in {e["profile_id"] for e in looked["employees"]}
    exp = client.get(f"{A}/summary/export", params={"year": 2026, "month": 10}, headers=hdr(hr))
    assert exp.status_code == 200 and "Ram Worker" in exp.text


def test_employee_month_of_a_no_login_record(client, db, org):
    hr, w = org["hr"], org["worker"]
    client.put(f"{A}/entries", json={"profile_id": w.id, "attendance_date": "2026-10-05", "status": "present"}, headers=hdr(hr))
    r = client.get(f"{A}/month", params={"profile_id": w.id, "year": 2026, "month": 10}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    assert r.json()["has_login"] is False and r.json()["profile_id"] == w.id and r.json()["counts"]["present"] == 1
    assert client.get(f"{A}/month", params={"year": 2026, "month": 10}, headers=hdr(hr)).status_code == 400
    # a colleague with no HR tab and no reporting line may not read it
    plain = make_user(db, "rec.peer@premnathrail.com", apps=())
    assert client.get(f"{A}/month", params={"profile_id": w.id}, headers=hdr(plain)).status_code == 403


def test_bulk_mark_includes_no_login_record(client, db, org):
    r = client.put(f"{A}/register/bulk", json={"attendance_date": "2026-10-05", "profile_ids": [org["worker"].id], "status": "present"},
                   headers=hdr(org["hr"]))
    assert r.status_code == 200 and r.json()["created"] == 1
    row = db.query(HrAttendance).filter_by(profile_id=org["worker"].id, attendance_date=DAY).one()
    assert row.user_id is None


def test_delete_entry_of_a_no_login_record(client, db, org):
    hr, w = org["hr"], org["worker"]
    e = client.put(f"{A}/entries", json={"profile_id": w.id, "attendance_date": "2026-10-05", "status": "present"}, headers=hdr(hr)).json()
    r = client.delete(f"{A}/entries/{e['id']}", headers=hdr(hr))
    assert r.status_code == 200, r.text
    assert db.query(HrAttendance).filter_by(profile_id=w.id).count() == 0


def test_ac45_duplicate_profile_and_date_is_impossible(db, org):
    w = org["worker"]
    db.add(HrAttendance(profile_id=w.id, attendance_date=DAY, status="present", source="manual"))
    db.commit()
    db.add(HrAttendance(profile_id=w.id, attendance_date=DAY, status="absent", source="manual"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    # the service upserts instead of duplicating
    from app.modules.hr.services.attendance import upsert_attendance

    _, created = upsert_attendance(db, profile_id=w.id, attendance_date=DAY, status="half_day", source="manual", actor_id=None)
    db.commit()
    assert created is False and db.query(HrAttendance).filter_by(profile_id=w.id, attendance_date=DAY).count() == 1


def test_ac46_reread_machine_punches_picks_up_no_login_records(client, db, org, machine):
    w = org["worker"]
    _push(client, [_line("501", "2026-10-05 09:00:00"), _line("501", "2026-10-05 18:00:00")])  # code not set yet
    assert db.query(HrPunch).count() == 0
    _code(db, machine, w.id, "501")
    res = bio.reprocess_all(db)
    db.commit()
    assert res["added"] == 2 and res["unlinked_punches"] == 0
    assert db.query(HrPunch).filter_by(profile_id=w.id).count() == 2
    assert db.query(HrAttendance).filter_by(profile_id=w.id, attendance_date=DAY, status="present").count() == 1
    # reading again changes nothing
    again = bio.reprocess_all(db)
    assert again["added"] == 0 and again["duplicates"] == 2


def test_punch_import_and_list_and_evaluate_for_no_login_record(client, db, org):
    hr, w = org["hr"], org["worker"]
    csv_text = ("employee_code,timestamp,direction\nW1,2026-10-05 09:00,in\nW1,2026-10-05 17:40,out\nZZ,2026-10-05 09:00,in\n")
    r = client.post("/api/v1/hr/punches/import", files={"file": ("p.csv", csv_text.encode(), "text/csv")}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["inserted"] == 2 and len(body["errors"]) == 1 and "is not an HR record" in body["errors"][0]["message"]
    day = next(d for d in body["days"] if d["profile_id"] == w.id and d["date"] == "2026-10-05")
    assert day["has_login"] is False and day["user_id"] is None and day["user_name"] == "Ram Worker"
    r = client.get("/api/v1/hr/punches", params={"profile_id": w.id, "from": "2026-10-05", "to": "2026-10-05"}, headers=hdr(hr))
    assert r.status_code == 200 and len(r.json()) == 2
    r = client.post("/api/v1/hr/punches/evaluate", json={"from_date": "2026-10-05", "to_date": "2026-10-05", "profile_ids": [w.id]},
                    headers=hdr(hr))
    assert r.status_code == 200, r.text
    assert client.get("/api/v1/hr/punches", params={"from": "2026-10-05", "to": "2026-10-05"}, headers=hdr(hr)).status_code == 400


def test_d5_deactivated_account_stays_in_register_exited_leaves(client, db, org):
    emp = org["emp"]
    emp.is_active = False
    db.commit()
    other = make_record(db, "Gone Person", "X9", employment_status="exited")
    r = client.get(f"{A}/register", params={"date": DAY.isoformat()}, headers=hdr(org["hr"]))
    ids = {i["profile_id"] for i in r.json()["items"]}
    assert pid(db, emp) in ids and org["worker"].id in ids and other.id not in ids


def test_linked_employee_my_month_and_today_still_work(client, db, org):
    emp = org["emp"]
    r = client.get(f"{A}/me/month", params={"year": 2026, "month": 10}, headers=hdr(emp))
    assert r.status_code == 200, r.text
    assert r.json()["profile_id"] == pid(db, emp) and r.json()["user_id"] == emp.id and r.json()["has_login"] is True
    assert client.get(f"{A}/me/today", headers=hdr(emp)).status_code == 200


def test_me_endpoints_say_what_to_do_without_an_hr_record(client, db, org):
    lonely = make_user(db, "rec.lonely@premnathrail.com")
    for url in (f"{A}/me/today", f"{A}/me/month", f"{A}/me/day?date=2026-10-05", f"{A}/regularizations/me"):
        r = client.get(url, headers=hdr(lonely))
        assert r.status_code == 404, url
        assert r.json()["detail"].startswith("No HR employee record is attached to your account")
        assert "Link HR employee" in r.json()["detail"]
    r = client.post(f"{A}/me/check-in", json={"latitude": 28.6, "longitude": 77.2, "accuracy_m": 10}, headers=hdr(lonely))
    assert r.status_code == 404


def test_correction_request_is_stored_on_the_record(client, db, org):
    emp = org["emp"]
    mgr = make_user(db, "rec.mgr@premnathrail.com")
    emp.reporting_manager_id = mgr.id
    db.commit()
    r = client.post(f"{A}/regularizations", json={"attendance_date": "2026-10-05", "requested_status": "present",
                                                  "check_in": "09:05", "check_out": "17:40", "reason": "Forgot to punch"}, headers=hdr(emp))
    assert r.status_code == 200, r.text
    assert r.json()["profile_id"] == pid(db, emp) and r.json()["has_login"] is True
    assert r.json()["employee_name"] and r.json()["entered_by_name"] is None
    mine = client.get(f"{A}/regularizations/me", headers=hdr(emp)).json()
    assert [x["id"] for x in mine] == [r.json()["id"]]


# ---- review fixes 2026-12-08: lookups scope, login_active, four-eyes on the record ----

def _hr_without_own_account(db, org, email="rec.selfhr@premnathrail.com", **fields):
    """An HR user whose own HR record has NO account attached, only a Work Email equal to their e-mail."""
    me = make_user(db, email, branch_id=org["plant"].id, **fields)
    mine = make_record(db, "Self Hr", "S1", branch_id=org["plant"].id, work_email=email)
    return me, mine


def test_lookups_only_list_records_inside_hr_data_access(client, db, org):
    other_plant = make_branch(db, "P2", "Mon-Sat")
    near = make_record(db, "Near Worker", "N1", branch_id=other_plant.id)
    narrow = make_user(db, "rec.narrow@premnathrail.com", branch_id=other_plant.id, data_access_scopes={"hr": "plant"})
    ids = {e["profile_id"] for e in client.get(f"{A}/lookups", headers=hdr(narrow)).json()["employees"]}
    assert near.id in ids and org["worker"].id not in ids  # plant P1 record is out of scope
    wide = {e["profile_id"] for e in client.get(f"{A}/lookups", headers=hdr(org["hr"])).json()["employees"]}
    assert org["worker"].id in wide and near.id in wide    # organization-wide = all


def test_rows_carry_login_active_next_to_has_login(client, db, org):
    emp = org["emp"]
    emp.is_active = False
    db.commit()
    r = client.get(f"{A}/register", params={"date": DAY.isoformat()}, headers=hdr(org["hr"])).json()["items"]
    by = {i["profile_id"]: i for i in r}
    assert by[pid(db, emp)]["has_login"] is True and by[pid(db, emp)]["login_active"] is False
    assert by[org["worker"].id]["has_login"] is False and by[org["worker"].id]["login_active"] is False
    lk = {e["profile_id"]: e for e in client.get(f"{A}/lookups", headers=hdr(org["hr"])).json()["employees"]}
    assert lk[pid(db, emp)]["login_active"] is False
    m = client.get(f"{A}/month", params={"profile_id": org["worker"].id}, headers=hdr(org["hr"])).json()
    assert m["has_login"] is False and m["login_active"] is False
    s = client.get(f"{A}/summary", params={"year": 2026, "month": 10}, headers=hdr(org["hr"])).json()["items"]
    assert all("login_active" in i for i in s)


def test_own_record_without_account_is_refused_by_work_email(client, db, org):
    me, mine = _hr_without_own_account(db, org)
    r = client.put(f"{A}/entries", json={"profile_id": mine.id, "attendance_date": "2026-10-05", "status": "present"}, headers=hdr(me))
    assert r.status_code == 403 and "your own HR record" in r.json()["detail"]
    assert db.query(HrAttendance).filter_by(profile_id=mine.id).count() == 0
    # bulk: the own row is skipped with the reason, the other is marked
    r = client.put(f"{A}/register/bulk", json={"attendance_date": "2026-10-05", "profile_ids": [mine.id, org["worker"].id],
                                               "status": "present"}, headers=hdr(me))
    assert r.status_code == 200 and r.json()["created"] == 1
    assert [s["profile_id"] for s in r.json()["skipped"]] == [mine.id] and "your own HR record" in r.json()["skipped"][0]["reason"]
    # import: the own row is an error
    csv_text = "employee_code,date,status\nS1,2026-10-05,present\nW1,2026-10-06,present\n"
    r = client.post(f"{A}/import", files={"file": ("a.csv", csv_text.encode(), "text/csv")}, headers=hdr(me))
    assert r.status_code == 200 and r.json()["created"] == 1 and len(r.json()["errors"]) == 1
    assert "your own HR record" in r.json()["errors"][0]["message"]
    # delete: an entry on my own record (made by someone else) cannot be removed by me
    other = make_user(db, "rec.other.hr@premnathrail.com", branch_id=org["plant"].id)
    row = HrAttendance(profile_id=mine.id, attendance_date=DAY, status="present", source="manual", marked_by_id=other.id)
    db.add(row)
    db.commit()
    assert client.delete(f"{A}/entries/{row.id}", headers=hdr(me)).status_code == 403


def test_admin_is_exempt_from_the_own_record_block(client, db, org):
    me, mine = _hr_without_own_account(db, org, "rec.selfadmin@premnathrail.com", role="admin")
    r = client.put(f"{A}/entries", json={"profile_id": mine.id, "attendance_date": "2026-10-05", "status": "present"}, headers=hdr(me))
    assert r.status_code == 200, r.text


def test_punch_import_and_evaluate_skip_the_hr_users_own_record(client, db, org):
    me, mine = _hr_without_own_account(db, org, "rec.selfpunch@premnathrail.com")
    csv_text = "employee_code,timestamp,direction\nS1,2026-10-05 09:00,in\nS1,2026-10-05 17:40,out\nW1,2026-10-05 09:00,in\n"
    r = client.post("/api/v1/hr/punches/import", files={"file": ("p.csv", csv_text.encode(), "text/csv")}, headers=hdr(me))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["note"] and all(d["profile_id"] != mine.id for d in body["days"])
    assert db.query(HrAttendance).filter_by(profile_id=mine.id).count() == 0
    r = client.post("/api/v1/hr/punches/evaluate", json={"from_date": "2026-10-05", "to_date": "2026-10-05"}, headers=hdr(me))
    assert r.status_code == 200 and all(d["profile_id"] != mine.id for d in r.json()["days"])
    assert db.query(HrAttendance).filter_by(profile_id=mine.id).count() == 0
