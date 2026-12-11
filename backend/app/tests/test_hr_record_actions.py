"""HR record actions (2026-12-10): edit / delete / cancel / set-default gaps and the admin override of HR locks.

Covers: document details edit, delete-when-unused of punch locations / leave types / biometric machines,
unlinking a machine User ID, the default shift, withdrawing an outside-location phone punch, and the
admin-only overrides (delete an HR record with a login / lifecycle events; cancel approved leave that started)."""
from datetime import date, datetime, timezone

from app.modules.hr.models.biometric import HrBiometricCode, HrBiometricDevice
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.leave import HrLeaveBalance, HrLeaveRequest, HrLeaveType
from app.modules.hr.models.lifecycle import HrLifecycleEvent
from app.modules.hr.models.masters import HrShift, HrWorkSite
from app.modules.hr.models.punch import HrPunch
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user_document import UserDocument
from app.tests.test_cov_hr_support import (  # noqa: F401  (frozen_hr_clock: autouse)
    HR, Decimal, frozen_hr_clock, hdr, make_balance, make_leave_type, make_profile, make_record, make_shift, make_user, pid,
)


def _mount_punch_actions():
    """routes/punch_actions.py is a new router; main.py mounts it after the Manager adds the line. Until then
    the test mounts it the same way (idempotent)."""
    from fastapi import Depends

    from app.main import app
    from app.modules.hr.routes import punch_actions
    from app.modules.hr.services.access import require_hr_module

    if not any(getattr(r, "path", "").startswith("/api/v1/hr/punch-actions") for r in app.routes):
        app.include_router(punch_actions.router, prefix="/api/v1", dependencies=[Depends(require_hr_module)])


def _role_user(db, email, permissions):
    """A user whose access is exactly `permissions` (granular grants, deny by default)."""
    return make_user(db, email, granular_permissions=list(permissions))


def _overrides(db, action):
    return db.query(AuditLog).filter(AuditLog.action == f"admin_override_{action}").count()


# ─────────────────────────────── admin delete of an HR record ───────────────────────────────

def test_admin_delete_record_with_login_and_lifecycle(client, db):
    admin = make_user(db, "rec.admin@premnathrail.com", role="admin")
    hr = _role_user(db, "rec.hr@premnathrail.com", ["hr:employees:view", "hr:employees:delete"])
    acc = make_user(db, "rec.person@premnathrail.com")
    rec = make_profile(db, acc, full_name="Twice Created", employee_code="T-1")
    ev = HrLifecycleEvent(event_no="LC-RA-1", profile_id=rec.id, event_type="joining", status="completed")
    db.add(ev)
    doc = UserDocument(user_id=acc.id, hr_profile_id=rec.id, document_type="ID Proof", document_name="PAN", filename="pan.pdf")
    db.add(doc)
    db.commit()
    url = f"{HR}/employees/workers/{rec.id}/admin-delete"

    # Normal HR user: refused, whatever the reason.
    r = client.post(url, json={"reason": "duplicate record from import"}, headers=hdr(hr))
    assert r.status_code == 403 and "Only a portal admin" in r.json()["detail"]
    # Admin without a real reason: refused with the lock named.
    r = client.post(url, json={"reason": "dup"}, headers=hdr(admin))
    assert r.status_code == 422 and "Reason for admin override" in r.json()["detail"]
    assert _overrides(db, "delete") == 0

    r = client.post(url, json={"reason": "duplicate record from the 05-12 import"}, headers=hdr(admin))
    assert r.status_code == 200, r.text
    assert r.json()["documents_kept_on_account"] == 1
    db.expire_all()
    assert db.get(HrEmployeeProfile, rec.id) is None
    assert db.get(HrLifecycleEvent, ev.id).profile_id is None        # history kept, link cleared
    kept = db.get(UserDocument, doc.id)
    assert kept is not None and kept.hr_profile_id is None and kept.user_id == acc.id
    assert _overrides(db, "delete") == 1


def test_admin_delete_refused_with_attendance_history(client, db):
    from app.modules.hr.models.attendance import HrAttendance

    admin = make_user(db, "rec2.admin@premnathrail.com", role="admin")
    rec = make_record(db, "Worked Here", "T-2")
    db.add(HrAttendance(profile_id=rec.id, attendance_date=date(2026, 10, 1), status="present", source="manual"))
    db.commit()
    r = client.post(f"{HR}/employees/workers/{rec.id}/admin-delete", json={"reason": "please remove this one"}, headers=hdr(admin))
    assert r.status_code == 409 and "not even by an admin" in r.json()["detail"] and "attendance day" in r.json()["detail"]
    db.expire_all()
    assert db.get(HrEmployeeProfile, rec.id) is not None
    assert _overrides(db, "delete") == 0


# ─────────────────────────────── document details edit ───────────────────────────────

def test_worker_document_details_edit(client, db):
    hr = _role_user(db, "doc.hr@premnathrail.com", ["hr:employees:view", "hr:employees:edit"])
    viewer = _role_user(db, "doc.viewer@premnathrail.com", ["hr:employees:view"])
    rec = make_record(db, "Doc Owner", "D-1")
    doc = UserDocument(hr_profile_id=rec.id, user_id=None, document_type="PAN Card", document_name="PAN", filename="pan.pdf",
                       checklist_key="pan", verification_status="verified", confidentiality="HR Only")
    db.add(doc)
    db.commit()
    url = f"{HR}/employees/workers/{rec.id}/documents/{doc.id}"

    assert client.patch(url, json={"document_name": "PAN card"}, headers=hdr(viewer)).status_code == 403

    r = client.patch(url, json={"document_name": "PAN card", "document_number": "ABCDE1234F"}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["document_name"] == "PAN card" and body["document_number"] == "ABCDE1234F"
    assert body["verification_status"] == "pending"                   # number changed: back to HR's check

    r = client.patch(url, json={"confidentiality": "Internal"}, headers=hdr(hr))
    assert r.status_code == 422 and "HR Only" in r.json()["detail"]
    r = client.patch(url, json={"document_type": "Passport"}, headers=hdr(hr))
    assert r.status_code == 422 and "joining document" in r.json()["detail"]
    r = client.patch(url, json={"issue_date": "2026-05-01", "expiry_date": "2026-01-01"}, headers=hdr(hr))
    assert r.status_code == 422 and "before the issue date" in r.json()["detail"]


def test_account_document_details_edit(client, db):
    hr = _role_user(db, "doc2.hr@premnathrail.com", ["hr:employees:view", "hr:employees:edit"])
    acc = make_user(db, "doc2.person@premnathrail.com")
    doc = UserDocument(user_id=acc.id, document_type="Offer Letter", document_name="Offer", filename="o.pdf")
    db.add(doc)
    db.commit()
    r = client.patch(f"{HR}/employees/{acc.id}/documents/{doc.id}", json={"remarks": "signed copy", "tags": ["2026"]}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    assert r.json()["remarks"] == "signed copy" and r.json()["tags"] == ["2026"]
    # HR never edits papers on their own record (four-eyes).
    own = UserDocument(user_id=hr.id, document_type="Offer Letter", document_name="Mine", filename="m.pdf")
    db.add(own)
    db.commit()
    r = client.patch(f"{HR}/employees/{hr.id}/documents/{own.id}", json={"remarks": "x"}, headers=hdr(hr))
    assert r.status_code == 403


# ─────────────────────────────── masters: delete when never used ───────────────────────────────

def test_punch_location_delete_only_when_unused(client, db):
    hr = _role_user(db, "loc.hr@premnathrail.com", ["hr:masters:view", "hr:masters:delete"])
    viewer = _role_user(db, "loc.viewer@premnathrail.com", ["hr:masters:view"])
    unused = HrWorkSite(name="Typo Gate", latitude=Decimal("19.1"), longitude=Decimal("72.8"), radius_m=100)
    used = HrWorkSite(name="Yard", latitude=Decimal("19.2"), longitude=Decimal("72.9"), radius_m=100)
    db.add_all([unused, used])
    db.commit()
    make_record(db, "At Yard", "L-1", work_site_id=used.id)
    assert client.delete(f"{HR}/masters/punch-locations/{unused.id}", headers=hdr(viewer)).status_code == 403
    assert client.delete(f"{HR}/masters/punch-locations/{unused.id}", headers=hdr(hr)).status_code == 200
    r = client.delete(f"{HR}/masters/punch-locations/{used.id}", headers=hdr(hr))
    assert r.status_code == 409 and "1 employee record" in r.json()["detail"] and "Deactivate" in r.json()["detail"]
    db.expire_all()
    assert db.get(HrWorkSite, unused.id) is None and db.get(HrWorkSite, used.id) is not None


def test_leave_type_delete_only_when_unused(client, db):
    hr = _role_user(db, "lt.hr@premnathrail.com", ["hr:masters:view", "hr:masters:delete"])
    unused = make_leave_type(db, "ZZ", "Typo Leave")
    used = make_leave_type(db, "EL", "Earned Leave")
    acc = make_user(db, "lt.person@premnathrail.com")
    make_profile(db, acc, full_name="LT Person")
    make_balance(db, acc, used)
    assert client.delete(f"{HR}/leave/types/{unused.id}", headers=hdr(hr)).status_code == 200
    r = client.delete(f"{HR}/leave/types/{used.id}", headers=hdr(hr))
    assert r.status_code == 409 and "leave balance" in r.json()["detail"]
    db.expire_all()
    assert db.get(HrLeaveType, unused.id) is None and db.get(HrLeaveType, used.id) is not None


def test_biometric_device_delete_and_code_unlink(client, db):
    hr = _role_user(db, "bio.hr@premnathrail.com", ["hr:attendance:view", "hr:attendance:import", "hr:attendance:delete"])
    importer = _role_user(db, "bio.imp@premnathrail.com", ["hr:attendance:view", "hr:attendance:import"])
    unused = HrBiometricDevice(serial_no="SN-UNUSED", name="Test unit")
    used = HrBiometricDevice(serial_no="SN-USED", name="Main gate")
    db.add_all([unused, used])
    db.commit()
    rec = make_record(db, "Punch Person", "B-1")
    db.add(HrPunch(profile_id=rec.id, punched_at=datetime(2026, 10, 6, 3, 30, tzinfo=timezone.utc), device_id="SN-USED", source="biometric"))
    db.add(HrBiometricCode(profile_id=rec.id, device_id=used.id, code="45"))
    db.commit()

    assert client.delete(f"{HR}/biometric/devices/{unused.id}", headers=hdr(importer)).status_code == 403
    assert client.delete(f"{HR}/biometric/devices/{unused.id}", headers=hdr(hr)).status_code == 200
    r = client.delete(f"{HR}/biometric/devices/{used.id}", headers=hdr(hr))
    assert r.status_code == 409 and "Switch it off" in r.json()["detail"]

    r = client.post(f"{HR}/biometric/codes/unlink", json={"device_id": used.id, "code": "45"}, headers=hdr(importer))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.query(HrBiometricCode).filter(HrBiometricCode.device_id == used.id).count() == 0
    assert db.query(HrPunch).filter(HrPunch.profile_id == rec.id).count() == 1   # punches already read stay
    r = client.post(f"{HR}/biometric/codes/unlink", json={"device_id": used.id, "code": "45"}, headers=hdr(importer))
    assert r.status_code == 404


# ─────────────────────────────── default shift ───────────────────────────────

def test_set_default_shift(client, db):
    hr = _role_user(db, "sh.hr@premnathrail.com", ["hr:masters:view", "hr:masters:edit"])
    viewer = _role_user(db, "sh.viewer@premnathrail.com", ["hr:masters:view"])
    gen = make_shift(db, "GEN")
    night = make_shift(db, "NGT")
    off = make_shift(db, "OLD")
    off.is_active = False
    db.commit()
    assert client.post(f"{HR}/masters/shifts/{gen.id}/default", headers=hdr(viewer)).status_code == 403
    r = client.post(f"{HR}/masters/shifts/{gen.id}/default", json={"is_default": True}, headers=hdr(hr))
    assert r.status_code == 200 and r.json()["is_default"] is True
    r = client.post(f"{HR}/masters/shifts/{night.id}/default", json={"is_default": True}, headers=hdr(hr))
    assert r.status_code == 200
    db.expire_all()
    assert db.get(HrShift, night.id).is_default and not db.get(HrShift, gen.id).is_default   # only one default
    r = client.post(f"{HR}/masters/shifts/{off.id}/default", json={"is_default": True}, headers=hdr(hr))
    assert r.status_code == 409 and "inactive" in r.json()["detail"]
    r = client.post(f"{HR}/masters/shifts/{night.id}/default", json={"is_default": False}, headers=hdr(hr))
    assert r.status_code == 200 and r.json()["is_default"] is False


# ─────────────────────────────── withdraw an outside-location phone punch ───────────────────────────────

def test_employee_withdraws_pending_geo_punch(client, db):
    _mount_punch_actions()
    emp = _role_user(db, "geo.emp@premnathrail.com", ["hr:me:view", "hr:me:edit"])
    other = _role_user(db, "geo.other@premnathrail.com", ["hr:me:view", "hr:me:edit"])
    make_profile(db, emp, full_name="Geo Emp")
    make_profile(db, other, full_name="Geo Other")
    p = HrPunch(user_id=emp.id, profile_id=pid(db, emp), punched_at=datetime(2026, 10, 7, 3, 40, tzinfo=timezone.utc),
                direction="in", source="gps", status="pending", reason="customer site")
    ok = HrPunch(user_id=emp.id, profile_id=pid(db, emp), punched_at=datetime(2026, 10, 6, 3, 40, tzinfo=timezone.utc),
                 direction="in", source="gps", status="verified")
    db.add_all([p, ok])
    db.commit()
    url = f"{HR}/punch-actions/geo/{p.id}/withdraw"
    today = client.get(f"{HR}/attendance/me/today", headers=hdr(emp))
    assert today.status_code == 200, today.text
    assert today.json()["can_check_in"] is False                      # the pending check-in uses up today's check-in
    assert client.post(url, headers=hdr(other)).status_code == 403
    r = client.post(url, headers=hdr(emp))
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    db.expire_all()
    assert db.get(HrPunch, p.id).reason.startswith("Withdrawn by the employee.")
    today = client.get(f"{HR}/attendance/me/today", headers=hdr(emp)).json()
    assert today["can_check_in"] is True and today["pending_punches"] == 0   # free to check in again
    r = client.post(url, headers=hdr(emp))
    assert r.status_code == 400 and "already withdrawn" in r.json()["detail"]
    r = client.post(f"{HR}/punch-actions/geo/{ok.id}/withdraw", headers=hdr(emp))
    assert r.status_code == 400 and "already approved" in r.json()["detail"]


# ─────────────────────────────── admin cancels approved leave that started ───────────────────────────────

def test_admin_cancels_started_approved_leave(client, db):
    admin = make_user(db, "lv.admin@premnathrail.com", role="admin")
    hr = _role_user(db, "lv.hr@premnathrail.com", ["hr:leave:view", "hr:leave:edit"])
    emp = make_user(db, "lv.emp@premnathrail.com")
    make_profile(db, emp, full_name="Leave Taker")
    cl = make_leave_type(db, "CL", "Casual Leave")
    bal = make_balance(db, emp, cl, used=2)
    req = HrLeaveRequest(request_no="LV-2026-0990", user_id=emp.id, profile_id=pid(db, emp), leave_type_id=cl.id,
                         from_date=date(2026, 10, 6), to_date=date(2026, 10, 7), days=Decimal("2"), status="approved")
    db.add(req)
    db.commit()
    url = f"{HR}/leave/requests/{req.id}/cancel"

    r = client.post(url, json={"remarks": "came back to work early"}, headers=hdr(hr))
    assert r.status_code == 400 and "no longer be cancelled" in r.json()["detail"]
    r = client.post(url, json={"remarks": "x"}, headers=hdr(admin))
    assert r.status_code == 422 and "Reason for admin override" in r.json()["detail"]
    r = client.post(url, json={"remarks": "employee came back on the first day"}, headers=hdr(admin))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(HrLeaveRequest, req.id).status == "cancelled"
    assert db.get(HrLeaveBalance, bal.id).used == Decimal("0")
    assert _overrides(db, "cancel") == 1



def test_document_number_is_masked_in_audit(client, db):
    hr = _role_user(db, "mask.hr@premnathrail.com", ["hr:employees:view", "hr:employees:edit"])
    rec = make_record(db, "Mask Owner", "M-1")
    doc = UserDocument(hr_profile_id=rec.id, user_id=None, document_type="PAN Card", document_name="PAN", filename="pan.pdf",
                       document_number="AAAPL1111A", checklist_key="pan", confidentiality="HR Only")
    db.add(doc)
    db.commit()
    r = client.patch(f"{HR}/employees/workers/{rec.id}/documents/{doc.id}", json={"document_number": "ABCDE1234F"}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    rows = db.query(AuditLog).all()
    dump = " ".join(f"{a.summary} {a.old_value} {a.new_value}" for a in rows)
    assert "ABCDE1234F" not in dump and "AAAPL1111A" not in dump
    assert "1234F" in dump or "234F" in dump          # the change is still visible (last 4)
