"""eSSL / ZKTeco machines (ADMS push) — punches into attendance, connection state.

ATTLOG lines arrive tab-separated: "<User ID>\t<YYYY-MM-DD HH:MM:SS>\t<status>\t<verify>...".
The User ID is the person's Attendance ID on that machine (each machine has its
own codes, set on the employee record); the time is the machine clock (IST). A punch becomes an hr_punches row with
source 'biometric' and device_id = machine serial; the same employee + minute
already stored is a duplicate and skipped, so re-reading the raw log is safe.

Direction: the machine's direction set by HR (in / out) wins; a 'both' machine
gives no direction and the day's first punch / last punch become check-in /
check-out (services/punches.derive_day). The machine's own status key is not
trusted: staff rarely press the IN/OUT key before punching.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.modules.hr.models.biometric import HrAdmsRequest, HrBiometricDevice
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services.calendar import IST
from app.modules.hr.services.exit_stop import attendance_stopped
from app.modules.hr.services.punches import derive_days, parse_timestamp

_log = logging.getLogger(__name__)

# Heartbeats come every ~10 s (handshake Delay=10); 3 minutes of silence = offline.
ONLINE_WINDOW = timedelta(minutes=3)
# How long the portal waits for the machine to answer a connection test.
TEST_TIMEOUT = timedelta(seconds=90)


@dataclass
class IngestResult:
    lines: int = 0
    added: int = 0
    duplicates: int = 0
    unlinked: dict[str, int] = field(default_factory=dict)  # machine User ID -> punches (days hold (HR record id, date))
    bad_lines: int = 0
    after_exit: int = 0  # punches of people after their exit date: not stored
    days: set = field(default_factory=set)


def code_map(db: Session) -> dict[tuple[str, str], int]:
    """(machine serial, User ID upper-case) -> HR employee record id (with or without a portal login), from
    the Attendance IDs set per machine (services/biometric_codes.py). The Employee ID is not a machine code (owner, 2026-12-08)."""
    from app.modules.hr.services.biometric_codes import code_map as _codes

    return _codes(db)


def ingest_attlog(db: Session, device: HrBiometricDevice, body: str, codes: dict[tuple[str, str], int] | None = None,
                  seen: set | None = None) -> IngestResult:
    """Store an ATTLOG batch as punches (flush only; the caller commits)."""
    codes = code_map(db) if codes is None else codes
    seen = set() if seen is None else seen
    direction = device.direction if device.direction in ("in", "out") else None
    res = IngestResult()
    for line in body.splitlines():
        if not line.strip():
            continue
        res.lines += 1
        parts = line.split("\t")
        code = parts[0].strip()
        ts = parse_timestamp(parts[1].strip()) if len(parts) > 1 else None
        if not code or ts is None:
            res.bad_lines += 1
            continue
        pid = codes.get((device.serial_no, code.upper()))
        if pid is None:
            res.unlinked[code] = res.unlinked.get(code, 0) + 1
            continue
        ts = ts.replace(second=0, microsecond=0)
        key = (pid, ts)
        if key in seen or db.query(HrPunch.id).filter(HrPunch.profile_id == pid, HrPunch.punched_at == ts).first():
            res.duplicates += 1
            continue
        prof = db.get(HrEmployeeProfile, pid)
        if attendance_stopped(prof, ts.astimezone(IST).date()):
            res.after_exit += 1  # exited: the machine still knows the code, the portal no longer records it
            continue
        seen.add(key)
        db.add(HrPunch(profile_id=pid, user_id=prof.user_id if prof is not None else None, punched_at=ts,
                       direction=direction, device_id=device.serial_no,
                       source="biometric", import_batch=f"ADMS-{device.serial_no}"[:40]))
        res.added += 1
        res.days.add((pid, ts.date()))
        res.days.add((pid, ts.date() - timedelta(days=1)))  # may close a night shift begun the day before
    db.flush()
    return res


def evaluate(db: Session, days: set) -> int:
    """Re-build attendance for the touched (HR record id, date) days; returns days changed."""
    if not days:
        return 0
    return sum(1 for r in derive_days(db, days, None) if r.action in ("created", "updated"))


def reprocess_all(db: Session, serial_no: str | None = None) -> dict:
    """Read every stored machine punch batch again (e.g. after Employee IDs were fixed).
    Machines not yet approved by HR are skipped."""
    q = db.query(HrBiometricDevice).filter(HrBiometricDevice.approved_at.isnot(None))
    if serial_no:
        q = q.filter(HrBiometricDevice.serial_no == serial_no)
    devices = {d.serial_no: d for d in q.all()}
    codes, seen = code_map(db), set()
    total = IngestResult()
    rows = (db.query(HrAdmsRequest.serial_no, HrAdmsRequest.body)
            .filter(HrAdmsRequest.endpoint == "cdata", HrAdmsRequest.method == "POST",
                    HrAdmsRequest.table_name.ilike("ATTLOG"), HrAdmsRequest.body.isnot(None),
                    HrAdmsRequest.serial_no.in_(list(devices) or [""]))
            .order_by(HrAdmsRequest.id.asc()).all())
    for serial_no, body in rows:
        dev = devices.get(serial_no)
        if dev is None:
            continue
        r = ingest_attlog(db, dev, body, codes, seen)
        total.lines += r.lines
        total.added += r.added
        total.duplicates += r.duplicates
        total.bad_lines += r.bad_lines
        total.days |= r.days
        for c, n in r.unlinked.items():
            total.unlinked[c] = total.unlinked.get(c, 0) + n
    changed = evaluate(db, total.days)
    return {"lines": total.lines, "added": total.added, "duplicates": total.duplicates, "bad_lines": total.bad_lines,
            "unlinked_codes": sorted(total.unlinked), "unlinked_punches": sum(total.unlinked.values()), "days_evaluated": changed}


def _aware(v: datetime | None) -> datetime | None:
    return v.replace(tzinfo=timezone.utc) if v is not None and v.tzinfo is None else v


def connection_state(d: HrBiometricDevice, now: datetime | None = None) -> dict:
    """Plain status for one machine: online / offline / switched off, and the last test."""
    now = now or datetime.now(timezone.utc)
    seen = _aware(d.last_seen_at)
    asked, answered = _aware(d.test_requested_at), _aware(d.test_answered_at)
    if not d.is_active:
        state = "switched_off"
    elif seen is None:
        state = "never"
    elif now - seen <= ONLINE_WINDOW:
        state = "online"
    else:
        state = "offline"
    test = None
    if asked:
        if answered:
            secs = int((answered - asked).total_seconds())
            test = {"result": "passed", "seconds": max(secs, 0), "at": answered}
        elif now - asked > TEST_TIMEOUT:
            test = {"result": "failed", "at": d.test_requested_at,
                    "picked_up": d.test_sent_at is not None}
        else:
            test = {"result": "waiting", "at": d.test_requested_at, "picked_up": d.test_sent_at is not None}
    return {"state": state, "seconds_since_seen": int((now - seen).total_seconds()) if seen else None, "test": test}
