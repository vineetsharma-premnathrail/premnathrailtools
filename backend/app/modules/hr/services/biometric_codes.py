"""Attendance IDs: an employee's User ID / PIN on each biometric machine (owner, 2026-12-08).

The Employee ID is HR's own number and is not used to match punches. Every
machine numbers its users itself, so a punch is linked through
(machine serial, User ID on that machine) -> employee record (with or without a portal login).

- set on the employee form (section 1, next to Employee ID): one box per machine;
- or from HR › Attendance › Biometric punches, where every User ID the machines
  sent is listed with the name stored on the machine and can be linked there.
Saving a code re-reads that machine's stored punches, so punches that arrived
before the code was set enter attendance at once.
"""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.modules.hr.models.biometric import HrBiometricCode, HrBiometricDevice
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.main.models.user import User


def clean_code(raw: str | None) -> str | None:
    v = (raw or "").strip().upper()
    if not v:
        return None
    if len(v) > 20 or not v.isascii() or not v.isalnum():
        raise HTTPException(status_code=422, detail=(
            f"Attendance ID '{raw}' can have only letters and digits (at most 20) - type the User ID exactly "
            "as the biometric machine shows it (Menu › User Mgt., for example 45)."))
    return v


def device_label(d: HrBiometricDevice) -> str:
    return d.name or d.serial_no


def code_map(db: Session) -> dict[tuple[str, str], int]:
    """(machine serial, User ID upper-case) -> HR employee record id, for EVERY record -
    with or without a portal login (owner, 2026-12-08: attendance is kept on the record)."""
    rows = (db.query(HrBiometricDevice.serial_no, HrBiometricCode.code, HrBiometricCode.profile_id)
            .join(HrBiometricCode, HrBiometricCode.device_id == HrBiometricDevice.id).all())
    return {(serial, code.upper()): pid for serial, code, pid in rows}


def profile_map(db: Session) -> dict[tuple[str, str], HrEmployeeProfile]:
    """(machine serial, User ID upper-case) -> employee record (with or without a login)."""
    rows = (db.query(HrBiometricDevice.serial_no, HrBiometricCode.code, HrEmployeeProfile)
            .join(HrBiometricCode, HrBiometricCode.device_id == HrBiometricDevice.id)
            .join(HrEmployeeProfile, HrEmployeeProfile.id == HrBiometricCode.profile_id).all())
    return {(serial, code.upper()): p for serial, code, p in rows}


def codes_of(db: Session, profile_id: int | None) -> list[dict]:
    if not profile_id:
        return []
    rows = (db.query(HrBiometricCode, HrBiometricDevice)
            .join(HrBiometricDevice, HrBiometricDevice.id == HrBiometricCode.device_id)
            .filter(HrBiometricCode.profile_id == profile_id)
            .order_by(HrBiometricDevice.serial_no.asc()).all())
    return [{"device_id": d.id, "device_name": device_label(d), "serial_no": d.serial_no, "code": c.code} for c, d in rows]


def _who(db: Session, p: HrEmployeeProfile) -> str:
    name = (db.get(User, p.user_id).name if p.user_id and db.get(User, p.user_id) else None) or p.full_name or f"record #{p.id}"
    return f"{name} ({p.employee_code})" if p.employee_code else name


def _check_free(db: Session, device: HrBiometricDevice, code: str, profile_id: int) -> None:
    clash = (db.query(HrBiometricCode).filter(HrBiometricCode.device_id == device.id, HrBiometricCode.code == code,
                                              HrBiometricCode.profile_id != profile_id).first())
    if clash:
        owner = db.get(HrEmployeeProfile, clash.profile_id)
        who = _who(db, owner) if owner else f"record #{clash.profile_id}"
        raise HTTPException(status_code=409, detail=(
            f"Attendance ID {code} on machine {device_label(device)} already belongs to {who}. One User ID on a machine "
            f"is one person - check the User ID on the machine, or remove it from {who}'s record first."))


def save_codes(db: Session, profile: HrEmployeeProfile, items: list[dict], actor: User) -> set[str]:
    """Replace the record's Attendance IDs with `items` ({device_id, code}); a blank code removes
    that machine's code. Flushes; returns the serial numbers of machines whose code changed."""
    wanted: dict[int, str | None] = {}
    for it in items:
        dev_id = int(it.get("device_id") or 0)
        if dev_id in wanted:
            raise HTTPException(status_code=422, detail="The same biometric machine is listed twice. Keep one Attendance ID per machine.")
        wanted[dev_id] = clean_code(it.get("code"))
    current = {c.device_id: c for c in db.query(HrBiometricCode).filter(HrBiometricCode.profile_id == profile.id).all()}
    changed: set[str] = set()
    notes: list[str] = []
    for dev_id, code in wanted.items():
        row = current.get(dev_id)
        if (row.code if row else None) == code:
            continue
        device = db.get(HrBiometricDevice, dev_id)
        if device is None:
            raise HTTPException(status_code=422, detail=f"Biometric machine #{dev_id} doesn't exist any more. Reload the form and try again.")
        if code is None:
            db.delete(row)
            notes.append(f"{device_label(device)}: {row.code} removed")
        else:
            _check_free(db, device, code, profile.id)
            notes.append(f"{device_label(device)}: {row.code if row else '-'} → {code}")
            if row:
                row.code = code
            else:
                db.add(HrBiometricCode(profile_id=profile.id, device_id=dev_id, code=code, created_by_id=actor.id))
        changed.add(device.serial_no)
    if notes:
        db.flush()
        record_audit(db, entity_type="hr_employee_profile", entity_id=profile.id, action="updated", module_key="hr",
                     summary=f"Attendance ID changed for {_who(db, profile)} - " + "; ".join(notes), user_id=actor.id)
    return changed


def link_code(db: Session, device_id: int, code: str, profile_id: int, actor: User) -> HrEmployeeProfile:
    """HR › Attendance › Biometric punches: give a machine User ID to an employee record."""
    device = db.get(HrBiometricDevice, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail=f"Biometric machine #{device_id} doesn't exist. Refresh the page.")
    profile = db.get(HrEmployeeProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Employee record #{profile_id} doesn't exist. Refresh the page and pick the employee again.")
    value = clean_code(code)
    if value is None:
        raise HTTPException(status_code=422, detail="The machine User ID is empty. Pick a User ID from the list.")
    save_codes(db, profile, [{"device_id": device_id, "code": value}], actor)
    return profile


def copy_codes_to_device(db: Session, device: HrBiometricDevice, actor: User) -> int:
    """A newly approved machine gets every employee's Attendance ID automatically (owner, 2026-12-11:
    the same User ID is used on all machines). A record is copied only when all its codes on the other
    machines are one value, it has no code on this machine yet and the code is free here. Returns the count."""
    have: dict[int, set[str]] = {}
    for pid, code in db.query(HrBiometricCode.profile_id, HrBiometricCode.code).filter(HrBiometricCode.device_id != device.id).all():
        have.setdefault(pid, set()).add(code.upper())
    taken = {c for (c,) in db.query(HrBiometricCode.code).filter(HrBiometricCode.device_id == device.id).all()}
    already = {pid for (pid,) in db.query(HrBiometricCode.profile_id).filter(HrBiometricCode.device_id == device.id).all()}
    added = 0
    for pid, codes in have.items():
        if pid in already or len(codes) != 1:
            continue
        code = next(iter(codes))
        if code in taken:
            continue
        db.add(HrBiometricCode(profile_id=pid, device_id=device.id, code=code, created_by_id=actor.id))
        taken.add(code)
        added += 1
    if added:
        db.flush()
    return added


def reread(db: Session, serials: set[str]) -> dict:
    """Re-read the stored punches of the machines whose codes changed (approved machines only)."""
    from app.modules.hr.services.biometric import reprocess_all

    out = {"added": 0, "days_evaluated": 0}
    for serial in sorted(serials):
        r = reprocess_all(db, serial_no=serial)
        out["added"] += r["added"]
        out["days_evaluated"] += r["days_evaluated"]
    return out
