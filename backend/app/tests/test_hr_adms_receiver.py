"""HR biometric machines - ADMS push receiver, Phase 0 (owner, 2026-12-04); punches linked by
machine-wise Attendance ID, not Employee ID (owner, 2026-12-08).

eSSL MB20 machines push to /iclock/*. They cannot sign in; any machine that
has the portal's address is accepted from any network (no office-IP list), and
a new machine waits for HR's one-time approval. Until then nothing it sends is
stored and its punch uploads get no OK, so the machine keeps them and sends them
again after approval (security review 2026-12-07). Every upload of an approved
machine is stored as received and committed before the machine is told OK.
"""
from datetime import datetime, timezone

import pytest

from app.auth.jwt_handler import create_access_token
from app.modules.hr.models.biometric import HrAdmsRequest, HrBiometricDevice
from app.modules.main.models.user import User

SN = "MB20TEST001"
ATTLOG = "1001\t2026-12-04 09:15:00\t0\t15\t0\t0\n1002\t2026-12-04 09:16:05\t0\t1\t0\t0\n"


@pytest.fixture
def office_ip():
    """Kept as a no-op name: machines are accepted from any network now."""


@pytest.fixture
def approved(db):
    """The test machine, already approved by HR."""
    d = HrBiometricDevice(serial_no=SN, approved_at=datetime.now(timezone.utc))
    db.add(d)
    db.commit()
    return d


def _user(db, email, role="user"):
    u = User(email=email, name=email.split("@")[0].title(), role=role, is_active=True, granular_permissions=[])
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def test_any_network_accepted_new_machine_waits_for_approval(client, db):
    from app.modules.hr.models.punch import HrPunch

    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG&Stamp=9999", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert r.status_code == 403 and "waits for HR approval" in r.text  # no OK: the machine keeps the punches
    dev = db.query(HrBiometricDevice).filter_by(serial_no=SN).one()
    assert dev.approved_at is None and dev.last_seen_at is not None  # HR sees it trying
    assert dev.last_attlog_stamp is None  # next handshake still asks for every punch
    assert db.query(HrAdmsRequest).count() == 0  # nothing an unapproved machine sends is stored
    assert db.query(HrPunch).count() == 0


def test_unapproved_machine_requests_are_not_logged(client, db):
    client.get(f"/iclock/cdata?SN={SN}&options=all")
    client.get(f"/iclock/getrequest?SN={SN}&INFO=Ver%208.0,12,3,40,192.168.1.201")
    client.post(f"/iclock/cdata?SN={SN}&table=OPERLOG", content="USER PIN=1\tName=X\n",
                headers={"Content-Type": "text/plain"})
    assert db.query(HrAdmsRequest).count() == 0
    assert db.query(HrBiometricDevice).one().last_info.startswith("Ver 8.0")  # shown to HR on the machine row


def test_new_machines_capped_while_waiting_for_approval(client, db):
    from app.modules.hr.routes.adms import MAX_PENDING_MACHINES

    for i in range(MAX_PENDING_MACHINES):
        db.add(HrBiometricDevice(serial_no=f"FAKE{i:03d}"))
    db.commit()
    r = client.get(f"/iclock/cdata?SN={SN}&options=all")
    assert r.status_code == 429 and "wait for HR approval" in r.text
    assert db.query(HrBiometricDevice).filter_by(serial_no=SN).count() == 0


def test_handshake_registers_machine_and_sends_options(client, db, approved):
    r = client.get(f"/iclock/cdata?SN={SN}&options=all&pushver=2.4.1")
    assert r.status_code == 200
    assert r.text.startswith(f"GET OPTION FROM: {SN}\n")
    assert "ATTLOGStamp=None" in r.text  # first contact: send every stored punch
    assert "Realtime=1" in r.text
    dev = db.query(HrBiometricDevice).filter_by(serial_no=SN).one()
    assert dev.last_seen_at is not None and dev.last_ip == "testclient"
    log = db.query(HrAdmsRequest).one()
    assert (log.method, log.endpoint) == ("GET", "cdata") and "pushver=2.4.1" in log.query_string


def test_attlog_batch_stored_raw_and_acknowledged(client, db, approved):
    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG&Stamp=9999",
                    content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert r.status_code == 200 and r.text == "OK: 2"
    log = db.query(HrAdmsRequest).one()
    assert log.table_name == "ATTLOG" and log.body == ATTLOG and log.line_count == 2
    # next handshake continues from the machine's pointer instead of re-sending everything
    r2 = client.get(f"/iclock/cdata?SN={SN}&options=all")
    assert "ATTLOGStamp=9999" in r2.text


def test_aspx_paths_and_heartbeat(client, db, approved):
    assert client.get(f"/iclock/getrequest.aspx?SN={SN}").text == "OK"
    assert db.query(HrAdmsRequest).count() == 0  # plain heartbeat: last-seen only
    client.get(f"/iclock/getrequest?SN={SN}&INFO=Ver%208.0,12,3,40,192.168.1.201")
    client.get(f"/iclock/getrequest?SN={SN}&INFO=Ver%208.0,12,3,40,192.168.1.201")
    assert db.query(HrAdmsRequest).count() == 1  # INFO kept once, not on every heartbeat
    assert db.query(HrBiometricDevice).one().last_info.startswith("Ver 8.0")


def test_bad_serial_and_unknown_path(client, office_ip):
    r = client.get("/iclock/cdata?SN=bad%20sn")
    assert r.status_code == 400 and "serial number" in r.text
    assert client.get(f"/iclock/whatever?SN={SN}").status_code == 404


def test_switched_off_machine_refused(client, db, office_ip):
    db.add(HrBiometricDevice(serial_no=SN, is_active=False))
    db.commit()
    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert r.status_code == 403 and "switched off" in r.text


def test_hr_log_view_permission(client, db, approved):
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    admin = _user(db, "hradmin@example.com", role="admin")
    r = client.get("/api/v1/hr/biometric/adms-log", headers=_auth(admin))
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1 and body["items"][0]["body"] == ATTLOG
    devs = client.get("/api/v1/hr/biometric/devices", headers=_auth(admin)).json()
    assert [d["serial_no"] for d in devs] == [SN]

    plain = _user(db, "staff@example.com")
    assert client.get("/api/v1/hr/biometric/adms-log", headers=_auth(plain)).status_code == 403


# ---- Biometric code on the employee profile (owner, 2026-12-04) ----

def test_biometric_code_validation():
    from pydantic import ValidationError
    from app.modules.hr.schemas.employee_profile import HrEmployeeProfileUpdate

    assert HrEmployeeProfileUpdate(biometric_code=" 1001 ").biometric_code == "1001"
    assert HrEmployeeProfileUpdate(biometric_code="").biometric_code is None
    with pytest.raises(ValidationError, match="only letters and digits"):
        HrEmployeeProfileUpdate(biometric_code="10-01")


def test_biometric_code_unique_names_the_owner(db):
    from fastapi import HTTPException
    from app.modules.hr.models.employee_profile import HrEmployeeProfile
    from app.modules.hr.services.employees import check_biometric_code_unique

    p = HrEmployeeProfile(full_name="Ramesh Kumar", employee_code="PEW001", biometric_code="1001")
    db.add(p)
    db.commit()
    check_biometric_code_unique(db, "1001", p.id)  # own record: fine
    check_biometric_code_unique(db, "1002", None)
    with pytest.raises(HTTPException) as e:
        check_biometric_code_unique(db, "1001", None)
    assert e.value.status_code == 409 and "Ramesh Kumar (PEW001)" in e.value.detail


def _code(db, profile_id, code, serial=SN):
    """Attendance ID: the person's User ID on one machine (owner, 2026-12-08)."""
    from app.modules.hr.models.biometric import HrBiometricCode

    dev = db.query(HrBiometricDevice).filter_by(serial_no=serial).one()
    db.add(HrBiometricCode(profile_id=profile_id, device_id=dev.id, code=code))
    db.commit()


def test_codes_view_links_machine_ids_to_employees(client, db, approved):
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    p = HrEmployeeProfile(full_name="Ramesh Kumar", employee_code="PEW001")
    db.add(p)
    db.commit()
    _code(db, p.id, "1001")
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    client.post(f"/iclock/cdata?SN={SN}&table=OPERLOG", content="USER PIN=1002\tName=Suresh\tPri=0\tPasswd=\tCard=\tGrp=1\n",
                headers={"Content-Type": "text/plain"})
    admin = _user(db, "hradmin2@example.com", role="admin")
    r = client.get("/api/v1/hr/biometric/codes", headers=_auth(admin))
    assert r.status_code == 200
    body = r.json()
    assert [i["code"] for i in body["items"]] == ["1001", "1002"] and body["not_linked"] == 1
    first, second = body["items"]
    assert first["employee"]["name"] == "Ramesh Kumar" and first["punches"] == 1
    assert first["last_punch"] == "2026-12-04 09:15:00" and first["serial_no"] == SN and first["device_id"] == approved.id
    assert second["employee"] is None and second["machine_name"] == "Suresh"


def test_employee_id_alone_does_not_link_a_machine_code(client, db, approved):
    """The Employee ID is HR's own number, not the machine code (owner, 2026-12-08)."""
    from app.modules.hr.models.punch import HrPunch

    _employee(db, "1001", "notmachine@example.com", serial=None)  # Employee ID 1001, no Attendance ID
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert db.query(HrPunch).count() == 0


def test_same_code_on_two_machines_is_two_people(client, db, approved):
    from app.modules.hr.models.punch import HrPunch

    db.add(HrBiometricDevice(serial_no="MB20TEST002", approved_at=datetime.now(timezone.utc)))
    db.commit()
    a = _employee(db, "PEW010", "a@example.com", code="1001")
    b = _employee(db, "PEW011", "b@example.com", code="1001", serial="MB20TEST002")
    line = "1001\t2026-12-04 09:15:00\t0\t1\t0\t0\n"
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=line, headers={"Content-Type": "text/plain"})
    client.post("/iclock/cdata?SN=MB20TEST002&table=ATTLOG", content=line.replace("09:15", "09:20"),
                headers={"Content-Type": "text/plain"})
    got = sorted((p.user_id, p.device_id) for p in db.query(HrPunch).all())
    assert got == sorted([(a.id, SN), (b.id, "MB20TEST002")])


def test_link_from_machine_list_reads_earlier_punches(client, db, approved):
    from app.modules.hr.models.employee_profile import HrEmployeeProfile
    from app.modules.hr.models.punch import HrPunch

    u = _employee(db, "PEW020", "late@example.com", serial=None)
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert db.query(HrPunch).count() == 0
    pid = db.query(HrEmployeeProfile).filter_by(user_id=u.id).one().id
    admin = _user(db, "hradmin7@example.com", role="admin")
    r = client.post("/api/v1/hr/biometric/codes/link", json={"device_id": approved.id, "code": "1002", "profile_id": pid},
                    headers=_auth(admin))
    assert r.status_code == 200, r.text
    assert r.json()["added"] == 1 and db.query(HrPunch).filter_by(user_id=u.id).count() == 1
    # the same User ID on that machine cannot go to a second person
    other = _employee(db, "PEW021", "other@example.com", serial=None)
    opid = db.query(HrEmployeeProfile).filter_by(user_id=other.id).one().id
    r = client.post("/api/v1/hr/biometric/codes/link", json={"device_id": approved.id, "code": "1002", "profile_id": opid},
                    headers=_auth(admin))
    assert r.status_code == 409 and "already belongs to" in r.json()["detail"]
    plain = _user(db, "plain7@example.com")
    assert client.post("/api/v1/hr/biometric/codes/link", json={"device_id": approved.id, "code": "1001", "profile_id": opid},
                       headers=_auth(plain)).status_code == 403


# ---- Punches into attendance + connection check (owner, 2026-12-04) ----

def _employee(db, emp_id, email, code=None, serial=SN):
    """Employee with a login; Attendance ID `code` (default: same digits as emp_id) on machine `serial`."""
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    u = _user(db, email)
    p = HrEmployeeProfile(full_name=u.name, employee_code=emp_id, user_id=u.id)
    db.add(p)
    db.commit()
    if serial:
        _code(db, p.id, code or emp_id, serial)
    return u


def test_attlog_becomes_punches_and_unknown_ids_wait(client, db, office_ip):
    from app.modules.hr.models.punch import HrPunch

    admin = _user(db, "hradmin3@example.com", role="admin")
    client.get(f"/iclock/cdata?SN={SN}&options=all")
    u = _employee(db, "PEW001", "ramesh@example.com", code="1001")
    dev_id = client.get("/api/v1/hr/biometric/devices", headers=_auth(admin)).json()[0]["id"]
    assert client.post(f"/api/v1/hr/biometric/devices/{dev_id}/approve", headers=_auth(admin)).status_code == 200
    assert client.post(f"/api/v1/hr/biometric/devices/{dev_id}/approve", headers=_auth(admin)).status_code == 409
    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert r.text == "OK: 2"
    punches = db.query(HrPunch).all()
    assert [(p.user_id, p.device_id, p.source) for p in punches] == [(u.id, SN, "biometric")]
    # same batch again (machine retry) -> no duplicate
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert db.query(HrPunch).count() == 1
    # 1002 gets an Attendance ID later -> Re-read picks the stored punch up
    u2 = _employee(db, "PEW002", "suresh@example.com", code="1002")
    res = client.post("/api/v1/hr/biometric/reprocess", headers=_auth(admin)).json()
    assert res["added"] == 1 and res["unlinked_punches"] == 0
    assert db.query(HrPunch).filter_by(user_id=u2.id).count() == 1


def test_connection_check_round_trip(client, db, office_ip):
    client.get(f"/iclock/cdata?SN={SN}&options=all")
    admin = _user(db, "hradmin4@example.com", role="admin")
    st = client.get("/api/v1/hr/biometric/status", headers=_auth(admin)).json()
    assert st["devices"][0]["state"] == "online" and st["devices"][0]["approved"] is False
    dev_id = st["devices"][0]["id"]

    r = client.post(f"/api/v1/hr/biometric/devices/{dev_id}/test", headers=_auth(admin))
    assert r.status_code == 200 and r.json()["test"]["result"] == "waiting"
    cmd = client.get(f"/iclock/getrequest?SN={SN}").text
    assert cmd.startswith("C:") and cmd.strip().endswith(":INFO")
    cmd_id = cmd.split(":")[1]
    assert client.get(f"/iclock/getrequest?SN={SN}").text == "OK"  # sent once only
    # eSSL firmware 8.0.4.3 (pushver 2.4.1) sends command replies as application/octet-stream;
    # the request filter refused that with 415 on 2026-12-05, so the check never passed.
    r = client.post(f"/iclock/devicecmd.aspx?SN={SN}", content=f"ID={cmd_id}&Return=0&CMD=INFO\n",
                    headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 200 and r.text == "OK"
    devs = client.get("/api/v1/hr/biometric/devices", headers=_auth(admin)).json()
    assert devs[0]["test"]["result"] == "passed"


def test_day_punch_list_shows_linked_and_unlinked(client, db, approved):
    """HR › Attendance › Biometric punches › All machine punches: every punch of one day."""
    _employee(db, "PEW001", "ramesh@example.com", code="1001")
    other_day = "1001\t2026-12-03 18:00:00\t1\t1\t0\t0\n"
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG + other_day, headers={"Content-Type": "text/plain"})
    client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})  # resent
    client.post(f"/iclock/cdata?SN={SN}&table=OPERLOG", content="USER PIN=1002\tName=Suresh\tPri=0\n",
                headers={"Content-Type": "text/plain"})
    admin = _user(db, "hradmin5@example.com", role="admin")
    r = client.get("/api/v1/hr/biometric/punches?date=2026-12-04", headers=_auth(admin))
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2 and body["not_linked"] == 1  # resent batch counted once; 12-03 left out
    first, second = body["items"]
    assert (first["time"], first["code"], first["state"], first["verified_by"]) == ("09:15", "1001", "In", "Face")
    assert first["employee"]["employee_code"] == "PEW001" and first["machine_name"] == SN and first["counts"] is True
    assert second["employee"] is None and second["name_on_machine"] == "Suresh"
    plain = _user(db, "plain5@example.com")
    assert client.get("/api/v1/hr/biometric/punches?date=2026-12-04", headers=_auth(plain)).status_code == 403


def test_large_first_upload_passes_request_filter(client, db, approved):
    """A first upload holds every punch in the machine: above the 512 KB JSON cap,
    within the 2 MB batch limit. Refusing it would make the machine resend it forever."""
    line = "1001\t2026-12-04 09:15:00\t0\t15\t0\t0\n"
    body = line * (600 * 1024 // len(line) + 1)
    r = client.post(f"/iclock/cdata.aspx?SN={SN}&table=ATTLOG&Stamp=9999", content=body,
                    headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 200 and r.text.startswith("OK: ")
    too_big = line * (2 * 1024 * 1024 // len(line) + 1)
    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=too_big, headers={"Content-Type": "text/plain"})
    assert r.status_code == 413  # no OK: the machine keeps the batch, nothing is lost


def test_punches_refused_before_approval_arrive_after_it(client, db):
    from app.modules.hr.models.punch import HrPunch

    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert r.status_code == 403 and db.query(HrPunch).count() == 0
    u = _employee(db, "PEW001", "early@example.com", code="1001")
    admin = _user(db, "hradmin6@example.com", role="admin")
    dev_id = client.get("/api/v1/hr/biometric/devices", headers=_auth(admin)).json()[0]["id"]
    r = client.post(f"/api/v1/hr/biometric/devices/{dev_id}/approve", headers=_auth(admin))
    assert r.status_code == 200 and r.json()["reprocess"]["added"] == 0  # nothing was stored before
    # the machine retries the same batch: now it is stored and counted
    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert r.text == "OK: 2"
    assert db.query(HrPunch).filter_by(user_id=u.id).count() == 1


def test_device_settings_and_never_seen_state(client, db, office_ip):
    client.get(f"/iclock/cdata?SN={SN}&options=all")
    admin = _user(db, "hradmin5@example.com", role="admin")
    dev_id = client.get("/api/v1/hr/biometric/devices", headers=_auth(admin)).json()[0]["id"]
    r = client.patch(f"/api/v1/hr/biometric/devices/{dev_id}", json={"name": "Main gate", "direction": "in"},
                     headers=_auth(admin))
    assert r.status_code == 200 and r.json()["name"] == "Main gate" and r.json()["direction"] == "in"
    assert client.patch(f"/api/v1/hr/biometric/devices/{dev_id}", json={"direction": "sideways"},
                        headers=_auth(admin)).status_code == 400
    r = client.patch(f"/api/v1/hr/biometric/devices/{dev_id}", json={"is_active": False}, headers=_auth(admin))
    assert r.json()["state"] == "switched_off"
    assert client.post(f"/api/v1/hr/biometric/devices/{dev_id}/test", headers=_auth(admin)).status_code == 409


def test_attendance_ids_saved_from_the_employee_form(client, db, approved):
    """Section 1 of the employee form: one Attendance ID per approved machine."""
    from app.tests.test_cov_hr_support import hdr, make_user
    from app.tests.test_hr_family_aadhaar import WORKERS, _create

    hr = make_user(db, "hr.attid@premnathrail.com", apps=("hr",))
    lk = client.get("/api/v1/hr/masters/lookups", headers=hdr(hr)).json()
    assert [m["code"] for m in lk["biometric_devices"]] == [SN]
    r = _create(client, hr, full_name="Form Worker", employee_code="PEW050",
                attendance_codes=[{"device_id": approved.id, "code": " 45 "}])
    assert r.status_code == 201, r.text
    pid = r.json()["profile_id"]
    assert [(c["device_id"], c["code"]) for c in r.json()["attendance_codes"]] == [(approved.id, "45")]
    # the same code on that machine for another person is refused, naming the owner
    r2 = _create(client, hr, full_name="Second Worker", employee_code="PEW051",
                 attendance_codes=[{"device_id": approved.id, "code": "45"}])
    assert r2.status_code == 409 and "Form Worker (PEW050)" in r2.json()["detail"]
    r3 = _create(client, hr, full_name="Third Worker", attendance_codes=[{"device_id": approved.id, "code": "4-5"}])
    assert r3.status_code == 422 and "only letters and digits" in r3.text
    # blank removes it
    r = client.patch(f"{WORKERS}/{pid}", json={"attendance_codes": [{"device_id": approved.id, "code": ""}]}, headers=hdr(hr))
    assert r.status_code == 200 and r.json()["attendance_codes"] == []


def test_approving_a_new_machine_gives_it_every_employees_attendance_id(client, db, approved):
    """Owner, 2026-12-11: the same Attendance ID applies on all machines, so a newly approved machine
    gets each employee's ID automatically (only when the employee has one ID everywhere and it is free)."""
    from app.modules.hr.models.biometric import HrBiometricCode
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    admin = _user(db, "hradmin9@example.com", role="admin")
    second = HrBiometricDevice(serial_no="MB20TEST002")
    db.add(second)
    db.commit()
    one = HrEmployeeProfile(full_name="Abhay", employee_code="PW204")
    two = HrEmployeeProfile(full_name="Mixed", employee_code="PW205")
    db.add_all([one, two])
    db.commit()
    _code(db, one.id, "45")
    third = HrBiometricDevice(serial_no="MB20TEST003", approved_at=datetime.now(timezone.utc))
    db.add(third)
    db.commit()
    _code(db, two.id, "46")
    _code(db, two.id, "99", serial="MB20TEST003")  # different IDs on two machines -> not copied

    r = client.post(f"/api/v1/hr/biometric/devices/{second.id}/approve", headers=_auth(admin))
    assert r.status_code == 200, r.text
    on_new = {c.profile_id: c.code for c in db.query(HrBiometricCode).filter_by(device_id=second.id).all()}
    assert on_new == {one.id: "45"}
