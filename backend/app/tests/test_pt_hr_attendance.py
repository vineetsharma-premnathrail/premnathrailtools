"""PT-2026-12-08-1 (white-hat, authorized): attendance punches and biometric machines.

Phone (GPS) check-in client checks, punching for someone else, own punches
through the HR import, the ADMS machine receiver (unapproved serials, replay),
and HR's biometric screens vs HR data access. Synthetic users, fake serial
numbers and made-up machine PINs only; in-memory SQLite.

xfail(strict=True) = open finding PT-HR-nn (see the engagement report)."""
from datetime import date, datetime, time, timezone
from decimal import Decimal as D

import pytest

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.biometric import HrAdmsRequest, HrBiometricCode, HrBiometricDevice
from app.modules.hr.models.masters import HrWorkSite
from app.modules.hr.models.punch import HrPunch
from app.tests.test_cov_hr_support import *  # noqa: F401,F403

A = f"{HR}/attendance"
INSIDE = {"latitude": 28.6139, "longitude": 77.2090, "accuracy_m": 10, "is_mocked": False}
SN = "PTFAKESN0001"
SN2 = "PTFAKESN0002"


@pytest.fixture
def site(db):
    plant = make_branch(db, "PA1", "Mon-Sat")
    shift = make_shift(db, "GEN", time(9, 0), time(17, 30), grace=10)
    db.add(HrWorkSite(name="PT gate", branch_id=plant.id, latitude=D("28.6139000"), longitude=D("77.2090000"), radius_m=200))
    db.commit()
    return {"plant": plant, "shift": shift}


def _emp(db, site, email, code):
    u = make_user(db, email, branch_id=site["plant"].id)
    p = make_profile(db, u, shift_id=site["shift"].id, branch_id=site["plant"].id, employee_code=code)
    return u, p


# ---------------------------------------------------------------- PT-HR-05

@pytest.mark.xfail(strict=True, reason="PT-HR-05: phone-only check is a deny-list - a client that names no phone and no "
                                       "computer (script, curl, unknown UA) is accepted and the punch counts at once")
@pytest.mark.parametrize("ua", ["curl/8.6.0", "python-requests/2.32", ""])
def test_pt_hr_05_unknown_client_with_spoofed_gate_position_is_accepted(client, db, site, ua):
    emp, _ = _emp(db, site, f"pt.att.ua{len(ua)}@premnathrail.com", f"PTA{len(ua)}")
    r = client.post(f"{A}/me/check-in", json=INSIDE, headers={**hdr(emp), "User-Agent": ua})
    # Expected: refused like a computer (422), since nothing identifies a phone.
    assert r.status_code == 422, (r.status_code, r.text[:200])


def test_pt_hr_computer_and_mock_location_refused(client, db, site):
    """Control (passes): Windows browser / Windows app / mock-location flag refused, nothing stored."""
    emp, _ = _emp(db, site, "pt.att.pc@premnathrail.com", "PTA90")
    pc = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0"}
    assert client.post(f"{A}/me/check-in", json=INSIDE, headers={**hdr(emp), **pc}).status_code == 422
    assert client.post(f"{A}/me/check-in", json=INSIDE, headers={**hdr(emp), "X-Client": "windows-app"}).status_code == 422
    r = client.post(f"{A}/me/check-in", json={**INSIDE, "is_mocked": True}, headers={**hdr(emp), "X-Client": "android-app"})
    assert r.status_code == 422
    assert db.query(HrPunch).count() == 0


def test_pt_hr_check_in_cannot_target_another_employee(client, db, site):
    """Mass assignment: user_id / employee fields in the body are ignored - the punch is the caller's."""
    emp, _ = _emp(db, site, "pt.att.a@premnathrail.com", "PTA1")
    victim, _ = _emp(db, site, "pt.att.b@premnathrail.com", "PTA2")
    body = {**INSIDE, "user_id": victim.id, "employee_id": victim.id, "profile_id": 999, "status": "verified"}
    r = client.post(f"{A}/me/check-in", json=body, headers={**hdr(emp), "X-Client": "android-app"})
    assert r.status_code in (200, 422), r.text
    assert db.query(HrPunch).filter(HrPunch.user_id == victim.id).count() == 0


# ---------------------------------------------------------------- PT-HR-06 (own punches via import)

@pytest.mark.xfail(strict=True, reason="PT-HR-06: an HR user's own punches imported from a file are stored as verified; the "
                                       "next evaluation by another HR user turns them into the importer's attendance")
def test_pt_hr_06_hr_user_fabricates_own_attendance_through_punch_import(client, db, site):
    hr_a, _ = _emp(db, site, "pt.att.hra@premnathrail.com", "PTH1")
    hr_b = make_user(db, "pt.att.hrb@premnathrail.com", branch_id=site["plant"].id)
    csv_body = ("employee_code,email,timestamp,direction,device_id\n"
                "PTH1,,2026-10-05 09:00,in,GATE-1\nPTH1,,2026-10-05 18:00,out,GATE-1\n")
    r = client.post(f"{HR}/punches/import", headers=hdr(hr_a),
                    files={"file": ("punches.csv", csv_body.encode(), "text/csv")})
    assert r.status_code == 200, r.text
    assert r.json()["note"]  # "your own punches were stored but not evaluated"
    # Routine month-end evaluation by a colleague.
    r = client.post(f"{HR}/punches/evaluate", headers=hdr(hr_b), json={"from_date": "2026-10-05", "to_date": "2026-10-05"})
    assert r.status_code == 200, r.text
    db.expire_all()
    row = db.query(HrAttendance).filter_by(user_id=hr_a.id, attendance_date=date(2026, 10, 5)).first()
    assert row is None, f"own imported punches became attendance: {row.status}"


def test_pt_hr_hr_user_cannot_mark_own_attendance_directly(client, db, site):
    hr_a, _ = _emp(db, site, "pt.att.hrc@premnathrail.com", "PTH3")
    r = client.put(f"{A}/entries", headers=hdr(hr_a), json={"user_id": hr_a.id, "attendance_date": "2026-10-05",
                                                             "status": "present"})
    assert r.status_code == 403


# ---------------------------------------------------------------- ADMS receiver

def _approved(db, serial=SN):
    d = HrBiometricDevice(serial_no=serial, approved_at=datetime.now(timezone.utc))
    db.add(d)
    db.commit()
    return d


def test_pt_hr_unapproved_machine_stores_nothing_on_any_endpoint(client, db):
    """Control (passes): an invented serial gets no stored request body and no punch on any ADMS path."""
    ct = {"Content-Type": "text/plain"}
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG&Stamp=1", content="1\t2026-10-05 09:00:00\t0\t1\n", headers=ct)
    client.post(f"/iclock/cdata?SN={SN}&table=OPERLOG", content="USER PIN=1\tName=X\tPasswd=0000\n", headers=ct)
    client.post(f"/iclock/registry.aspx?SN={SN}", content="DeviceType=att\n", headers=ct)
    client.post(f"/iclock/devicecmd?SN={SN}", content="ID=1&Return=0&CMD=INFO\n", headers=ct)
    client.get(f"/iclock/getrequest?SN={SN}")
    assert db.query(HrAdmsRequest).count() == 0
    assert db.query(HrPunch).count() == 0
    dev = db.query(HrBiometricDevice).filter_by(serial_no=SN).one()
    assert dev.approved_at is None and dev.last_attlog_stamp is None


def test_pt_hr_replayed_machine_batch_counts_once(client, db, site):
    dev = _approved(db)
    emp, prof = _emp(db, site, "pt.att.bio@premnathrail.com", "PTB1")
    db.add(HrBiometricCode(profile_id=prof.id, device_id=dev.id, code="77"))
    db.commit()
    batch = "77\t2026-10-05 09:01:10\t0\t1\t0\t0\n"
    for _ in range(3):
        r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG&Stamp=5", content=batch, headers={"Content-Type": "text/plain"})
        assert r.status_code == 200
    assert db.query(HrPunch).filter_by(user_id=emp.id).count() == 1


def test_pt_hr_code_from_another_machine_does_not_map(client, db, site):
    """Attendance ID 77 belongs to machine SN only; the same ID sent by machine SN2 is not linked."""
    dev = _approved(db)
    _approved(db, SN2)
    emp, prof = _emp(db, site, "pt.att.bio2@premnathrail.com", "PTB2")
    db.add(HrBiometricCode(profile_id=prof.id, device_id=dev.id, code="77"))
    db.commit()
    r = client.post(f"/iclock/cdata?SN={SN2}&table=ATTLOG&Stamp=5", content="77\t2026-10-05 09:01:10\t0\t1\n",
                    headers={"Content-Type": "text/plain"})
    assert r.status_code == 200
    assert db.query(HrPunch).filter_by(user_id=emp.id).count() == 0


# ---------------------------------------------------------------- PT-HR-07 (machine PINs in the raw log)

@pytest.mark.xfail(strict=True, reason="PT-HR-07: machine user records (PIN password, card number) are stored raw and "
                                       "returned by GET /hr/biometric/adms-log")
def test_pt_hr_07_adms_log_returns_machine_user_passwords(client, db, site):
    _approved(db)
    body = "USER PIN=77\tName=Pt Sample\tPri=0\tPasswd=4321\tCard=0009990001\tGrp=1\n"
    r = client.post(f"/iclock/cdata?SN={SN}&table=OPERLOG", content=body, headers={"Content-Type": "text/plain"})
    assert r.status_code == 200
    viewer = make_user(db, "pt.att.logviewer@premnathrail.com", branch_id=site["plant"].id)
    r = client.get(f"{HR}/biometric/adms-log", headers=hdr(viewer))
    assert r.status_code == 200, r.text
    assert "Passwd=4321" not in r.text and "0009990001" not in r.text


# ---------------------------------------------------------------- PT-HR-08 (biometric screens vs HR data access)

@pytest.fixture
def scoped(db, site):
    other_plant = make_branch(db, "PA2", "Mon-Sat")
    dev = _approved(db)
    far_emp, far_prof = _emp(db, site, "pt.att.far@premnathrail.com", "PTF1")  # plant PA1
    db.add(HrBiometricCode(profile_id=far_prof.id, device_id=dev.id, code="55"))
    db.commit()
    narrow_hr = make_user(db, "pt.att.narrow@premnathrail.com", branch_id=other_plant.id,
                          data_access_scopes={"hr": "plant"})  # HR of plant PA2 only
    return {"dev": dev, "far_emp": far_emp, "far_prof": far_prof, "narrow_hr": narrow_hr, "other_plant": other_plant}


def test_pt_hr_precondition_scope_blocks_normal_punch_list(client, db, scoped):
    """Control (passes): the ordinary punch list refuses the out-of-scope employee."""
    r = client.get(f"{HR}/punches", headers=hdr(scoped["narrow_hr"]),
                   params={"user_id": scoped["far_emp"].id, "from": "2026-10-01", "to": "2026-10-07"})
    assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"]


@pytest.mark.xfail(strict=True, reason="PT-HR-08: GET /hr/biometric/punches lists every plant's machine punches with "
                                       "employee names, ignoring the caller's HR data access")
def test_pt_hr_08_machine_punch_day_list_ignores_hr_scope(client, db, scoped):
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG&Stamp=5", content="55\t2026-10-05 09:02:00\t0\t1\n",
                headers={"Content-Type": "text/plain"})
    r = client.get(f"{HR}/biometric/punches", params={"date": "2026-10-05"}, headers=hdr(scoped["narrow_hr"]))
    assert r.status_code in (200, 403), r.text
    assert scoped["far_emp"].name not in r.text


@pytest.mark.xfail(strict=True, reason="PT-HR-08: POST /hr/biometric/codes/link gives a machine User ID to an employee "
                                       "outside the caller's HR data access (their punches then follow that ID)")
def test_pt_hr_08_link_code_to_out_of_scope_employee(client, db, scoped):
    # far_prof (plant PA1) is outside the narrow HR's plant PA2.
    r = client.post(f"{HR}/biometric/codes/link", headers=hdr(scoped["narrow_hr"]),
                    json={"device_id": scoped["dev"].id, "code": "66", "profile_id": scoped["far_prof"].id})
    assert r.status_code == 403, (r.status_code, r.text[:200])
