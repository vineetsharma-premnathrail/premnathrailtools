"""Attendance import as a month sheet (owner, 2026-12-11): Employee ID in column A, then
check_in / check_out under every day; no email column. Each filled day goes through the
same checks as the day-wise import (night shift, leave, payroll lock, data access)."""
from datetime import time

import pytest

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.services.attendance import is_month_grid, month_grid_template, parse_month_grid
from app.tests.test_cov_hr_support import *  # noqa: F401,F403
from app.tests.test_hr_wave2_hcm import HR_ALL, _user

URL = "/api/v1/hr/attendance/import"


@pytest.fixture
def setup(db):
    p1 = make_branch(db, "P1", "Mon-Sat")  # noqa: F405
    gen = make_shift(db, "GEN", time(9, 0), time(17, 30))  # noqa: F405
    night = make_shift(db, "C", time(22, 0), time(6, 0), is_night=True)  # noqa: F405
    hr = _user(db, "mg.hr@premnathrail.com", HR_ALL, branch_id=p1.id)
    day = _user(db, "mg.day@premnathrail.com", branch_id=p1.id)
    make_profile(db, day, shift_id=gen.id, branch_id=p1.id, employee_code="PW900")  # noqa: F405
    nite = _user(db, "mg.night@premnathrail.com", branch_id=p1.id)
    make_profile(db, nite, shift_id=night.id, branch_id=p1.id, employee_code="PW901")  # noqa: F405
    return {"hr": hr, "day": day, "night": nite}


def _sheet(rows: list[list[str]], days: int = 30) -> str:
    head = ["employee_code"] + sum([[str(d), ""] for d in range(1, days + 1)], [])
    sub = [""] + ["check_in", "check_out"] * days
    out = [head, sub]
    for code, cells in rows:
        line = [code] + [""] * (2 * days)
        for d, (ci, co) in cells.items():
            line[2 * d - 1], line[2 * d] = ci, co
        out.append(line)
    return "\n".join(",".join(r) for r in out) + "\n"


def test_template_has_every_day_of_the_month_and_no_email():
    t = month_grid_template(2026, 2).splitlines()
    head, sub = t[0].split(","), t[1].split(",")
    assert head[0] == "Attendance ID" and "email" not in t[0]
    assert head[1] == "1" and head[-2] == "28" and len(head) == 1 + 2 * 28
    assert sub[1:3] == ["check_in", "check_out"]


def test_parser_turns_filled_days_into_present_rows_and_skips_empty_days():
    rows, errs = parse_month_grid(_sheet([["PW900", {1: ("09:05", "17:45"), 3: ("09:00", "")}]]).encode(), 2026, 9)
    assert errs == []
    assert [(r["date"], r["check_in"], r["check_out"], r["status"]) for r in rows] == [
        ("2026-09-01", "09:05", "17:45", "present"), ("2026-09-03", "09:00", "", "present")]


def test_attendance_id_heading_and_row_two_typed_from_column_a():
    # The owner's sheet (2026-12-11): 'Attendance ID' in A1 and row 2 starting at column A.
    sheet = "Attendance ID,1,,2,\ncheck_in,check_out,check_in,check_out\nPW189,09:05,17:45,21:00,06:00\n"
    assert is_month_grid(sheet.encode())
    rows, errs = parse_month_grid(sheet.encode(), 2026, 12)
    assert errs == []
    assert [(r["employee_code"], r["date"], r["check_in"], r["check_out"]) for r in rows] == [
        ("PW189", "2026-12-01", "09:05", "17:45"), ("PW189", "2026-12-02", "21:00", "06:00")]


def test_day_that_is_not_in_the_month_is_reported():
    _, errs = parse_month_grid(_sheet([], days=31).encode(), 2026, 9)
    assert any("Day 31 doesn't exist in Sep 2026" in e["message"] for e in errs)


def test_import_month_sheet_needs_the_month(client, setup):
    r = client.post(URL, files={"file": ("m.csv", _sheet([["PW900", {1: ("09:05", "17:45")}]]), "text/csv")},
                    headers=hdr(setup["hr"]))  # noqa: F405
    assert r.status_code == 400 and "Pick its month" in r.json()["detail"]


def test_import_month_sheet_saves_days_and_night_shift_crosses_midnight(client, db, setup):
    csv = _sheet([["PW900", {1: ("09:05", "17:45"), 2: ("09:10", "18:00")}],
                  ["PW901", {1: ("22:05", "06:10")}],
                  ["PW900", {}],  # empty row for an employee: nothing happens
                  ["PW999", {4: ("09:00", "17:00")}]])
    check = client.post(URL, params={"dry_run": True, "month": "2026-09"}, files={"file": ("m.csv", csv, "text/csv")},
                        headers=hdr(setup["hr"])).json()  # noqa: F405
    assert check["created"] == 3 and len(check["errors"]) == 1
    assert "PW999" in check["errors"][0]["message"] and check["errors"][0]["row"] == 6
    assert check["errors"][0]["identifier"] == "PW999 · day 4"
    assert db.query(HrAttendance).count() == 0
    done = client.post(URL, params={"month": "2026-09"}, files={"file": ("m.csv", csv, "text/csv")},
                       headers=hdr(setup["hr"])).json()  # noqa: F405
    assert done["created"] == 3
    night = db.query(HrAttendance).filter(HrAttendance.user_id == setup["night"].id).one()
    assert night.status == "present" and night.check_out > night.check_in


def test_day_shift_checkout_before_checkin_is_next_morning(client, db, setup):
    csv = _sheet([["PW900", {5: ("19:45", "04:25")}], ["PW900", {6: ("09:00", "09:00")}]])
    r = client.post(URL, params={"month": "2026-09"}, files={"file": ("m.csv", csv, "text/csv")},
                    headers=hdr(setup["hr"])).json()  # noqa: F405
    assert r["created"] == 1 and len(r["errors"]) == 1
    assert r["errors"][0]["identifier"] == "PW900 · day 6" and "same as check-in" in r["errors"][0]["message"]
    row = db.query(HrAttendance).filter(HrAttendance.user_id == setup["day"].id).one()
    assert (row.check_out - row.check_in).total_seconds() == (8 * 60 + 40) * 60


def test_old_day_wise_file_still_imports(client, setup):
    csv = "employee_code,date,status,check_in,check_out\nPW900,2026-09-07,present,09:00,17:30\n"
    r = client.post(URL, files={"file": ("d.csv", csv, "text/csv")}, headers=hdr(setup["hr"])).json()  # noqa: F405
    assert r["created"] == 1 and r["errors"] == []


def test_import_matches_the_machine_attendance_id(client, db, setup):
    """Owner 2026-12-11: column A may carry the User ID from the biometric machine; the Employee ID still wins,
    and a machine code used by two people on different machines is refused."""
    from app.modules.hr.models.biometric import HrBiometricCode, HrBiometricDevice
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    d1, d2 = HrBiometricDevice(serial_no="MG-A"), HrBiometricDevice(serial_no="MG-B")
    db.add_all([d1, d2])
    db.flush()
    day = db.query(HrEmployeeProfile).filter_by(employee_code="PW900").one()
    nite = db.query(HrEmployeeProfile).filter_by(employee_code="PW901").one()
    db.add_all([HrBiometricCode(profile_id=day.id, device_id=d1.id, code="1009"),
                HrBiometricCode(profile_id=day.id, device_id=d2.id, code="1009"),
                HrBiometricCode(profile_id=nite.id, device_id=d2.id, code="1077")])
    db.commit()
    # 1077 on machine B is nite; 3333 nobody; 1009 is PW900 on both machines (same person, not ambiguous)
    csv = _sheet([["1009", {1: ("09:05", "17:45")}], ["1077", {1: ("22:05", "06:10")}], ["3333", {2: ("09:00", "17:00")}]])
    res = client.post(URL, params={"dry_run": True, "month": "2026-09"}, files={"file": ("m.csv", csv, "text/csv")},
                      headers=hdr(setup["hr"])).json()  # noqa: F405
    assert res["created"] == 2
    assert len(res["errors"]) == 1 and "neither an Employee ID nor an Attendance ID" in res["errors"][0]["message"]

    # same machine code for two different people on different machines -> refused with both names
    d3 = HrBiometricDevice(serial_no="MG-C")
    db.add(d3)
    db.flush()
    db.add(HrBiometricCode(profile_id=day.id, device_id=d3.id, code="1077"))
    db.commit()
    res = client.post(URL, params={"dry_run": True, "month": "2026-09"},
                      files={"file": ("m.csv", _sheet([["1077", {1: ("09:00", "17:00")}]]), "text/csv")},
                      headers=hdr(setup["hr"])).json()  # noqa: F405
    assert res["created"] == 0 and "more than one employee" in res["errors"][0]["message"]
    assert "PW900" in res["errors"][0]["message"] and "PW901" in res["errors"][0]["message"]
