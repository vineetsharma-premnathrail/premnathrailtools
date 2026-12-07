"""HR biometric machines - ADMS push receiver, Phase 0 (owner, 2026-12-04).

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


def test_codes_view_links_machine_ids_to_employees(client, db, approved):
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    db.add(HrEmployeeProfile(full_name="Ramesh Kumar", employee_code="1001"))  # Employee ID = machine User ID
    db.commit()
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
    assert first["last_punch"] == "2026-12-04 09:15:00" and first["machines"] == [SN]
    assert second["employee"] is None and second["machine_name"] == "Suresh"


# ---- Punches into attendance + connection check (owner, 2026-12-04) ----

def _employee(db, code, email):
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    u = _user(db, email)
    db.add(HrEmployeeProfile(full_name=u.name, employee_code=code, user_id=u.id))
    db.commit()
    return u


def test_attlog_becomes_punches_and_unknown_ids_wait(client, db, office_ip):
    from app.modules.hr.models.punch import HrPunch

    u = _employee(db, "1001", "ramesh@example.com")
    admin = _user(db, "hradmin3@example.com", role="admin")
    client.get(f"/iclock/cdata?SN={SN}&options=all")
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
    # 1002 gets an Employee ID later -> Re-read picks the stored punch up
    u2 = _employee(db, "1002", "suresh@example.com")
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
    _employee(db, "1001", "ramesh@example.com")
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
    assert first["employee"]["employee_code"] == "1001" and first["machine_name"] == SN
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

    u = _employee(db, "1001", "early@example.com")
    r = client.post(f"/iclock/cdata?SN={SN}&table=ATTLOG", content=ATTLOG, headers={"Content-Type": "text/plain"})
    assert r.status_code == 403 and db.query(HrPunch).count() == 0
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
