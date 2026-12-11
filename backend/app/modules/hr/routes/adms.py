"""HR — eSSL / ZKTeco biometric machines (ADMS "PUSH" protocol), Phase 0: raw receiver.

Machine-facing (no sign-in possible). Any machine that has the portal's address
reaches it, from any network (owner, 2026-12-04: no office-IP list). A new serial
number waits for HR's one-time Approve (security review 2026-12-07):
- nothing it sends is stored: its punch uploads are refused without "OK", so the
  machine keeps them and sends them again after approval (the machine only drops
  punches it was told OK for); only the machine row (serial, last seen, address)
  is kept so HR can see and approve it;
- at most MAX_PENDING_MACHINES unapproved machines are listed at once, so a
  stranger inventing serial numbers cannot fill the list or the database.
The ADMS protocol has no password or token a machine could send, so the serial
number plus HR's approval is the check; a switched-off machine is refused.
- GET  /iclock/cdata?SN=..&options=all   handshake -> "GET OPTION FROM: <SN>" settings text
- POST /iclock/cdata?SN=..&table=ATTLOG   punch batch (one punch per line) -> "OK: <lines>"
- GET  /iclock/getrequest?SN=..           heartbeat / command poll -> "OK" (no commands yet)
- POST /iclock/devicecmd?SN=..            command results -> "OK"
- GET|POST /iclock/registry?SN=..         newer firmware registration -> "OK"
  (".aspx" variants of each path are accepted: some eSSL firmware calls those.)

HR-facing (signed in, Attendance › Biometric punches › import permission):
- GET   /api/v1/hr/biometric/status               machines with Connected / Not connected state
- GET   /api/v1/hr/biometric/devices              machines seen so far
- POST  /api/v1/hr/biometric/devices/{id}/approve accept a new machine (re-reads its punches)
- POST  /api/v1/hr/biometric/devices/{id}/test    connection check (INFO command round trip)
- PATCH /api/v1/hr/biometric/devices/{id}         name / direction / on-off
- POST  /api/v1/hr/biometric/reprocess            re-read every stored punch batch
- GET   /api/v1/hr/biometric/codes                every machine's User IDs and the employee each is linked to
- POST  /api/v1/hr/biometric/codes/link           give a machine User ID to an employee (Attendance ID)
- GET   /api/v1/hr/biometric/punches?date=        every machine punch of one day, linked or not
- GET   /api/v1/hr/biometric/adms-log             raw requests, newest first

Every request of an approved machine is saved and committed BEFORE the machine is told OK: the machine
only moves its upload pointer on OK, so a failed save makes it send the batch
again instead of losing it. Raw rows are never changed or deleted.

Note on "GET must not write": the machine protocol uses GET for its handshake
and heartbeat, so these two GET handlers record last-seen time / the handshake.
"""
from __future__ import annotations

import logging
import re
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.permissions import require_feature_action
from app.db.session import get_db
from app.middleware.owasp import _client_ip
from app.core.audit import record_audit
from app.modules.hr.models.biometric import DEVICE_DIRECTIONS, HrAdmsRequest, HrBiometricDevice
from app.modules.hr.services import biometric as bio
from app.modules.hr.services.calendar import login_active
from app.modules.main.models.user import User

logger = logging.getLogger(__name__)

device_router = APIRouter(tags=["HR biometric machines"], include_in_schema=False)
router = APIRouter(prefix="/hr/biometric", tags=["HR"])
# Same permission as the existing punch-log import (core/features/hr.py).
require_punch_import = require_feature_action("hr", "attendance", "punches", "import")

ENDPOINTS = {"cdata", "getrequest", "devicecmd", "registry"}
MAX_BODY = 2 * 1024 * 1024  # a punch batch is a few KB; anything this large is not a machine batch
MAX_PENDING_MACHINES = 20  # unapproved machines listed at once (see the module note)
SERIAL_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
_CMD_ID = re.compile(r"(?:^|[&\s])ID=(\d{1,9})")


def _text(body: str, status: int = 200) -> PlainTextResponse:
    return PlainTextResponse(body, status_code=status)


async def _read_capped(request: Request) -> bytes:
    """The body, read only up to one byte past MAX_BODY: a sender that leaves out
    Content-Length (chunked upload) cannot make the server hold an unlimited body."""
    buf = bytearray()
    async for chunk in request.stream():
        buf += chunk
        if len(buf) > MAX_BODY:
            break
    return bytes(buf)


def handshake_options(serial_no: str, stamp: str | None) -> str:
    """Settings returned on the machine's handshake.

    Stamp/ATTLOGStamp: where to continue punch uploads ("None" = send every
    punch stored in the machine; used on first contact). TransFlag asks for
    punches and user records (PIN + name, for mapping PINs to employees) - not
    fingerprint/face templates or photos. Realtime=1 sends each punch within seconds.
    """
    s = stamp or "None"
    return "\n".join([
        f"GET OPTION FROM: {serial_no}",
        f"Stamp={s}",
        f"ATTLOGStamp={s}",
        "OpStamp=9999",
        "OPERLOGStamp=9999",
        "ATTPHOTOStamp=None",
        "ErrorDelay=30",
        "Delay=10",
        "TransTimes=00:00;14:05",
        "TransInterval=1",
        "TransFlag=TransData AttLog OpLog EnrollUser ChgUser",
        "Realtime=1",
        "Encrypt=0",
    ]) + "\n"


@device_router.api_route("/iclock/{endpoint}", methods=["GET", "POST"])
async def adms_receiver(endpoint: str, request: Request, db: Session = Depends(get_db)):
    name = endpoint.lower().removesuffix(".aspx")
    if name not in ENDPOINTS:
        return _text(f"'/iclock/{endpoint[:40]}' is not a biometric machine address this portal answers.", 404)

    ip = _client_ip(request)
    serial_no = (request.query_params.get("SN") or "").strip()
    if not SERIAL_RE.match(serial_no):
        return _text("The machine did not send a valid serial number (SN=...). "
                     "Check the machine's ADMS settings and firmware.", 400)

    raw = await _read_capped(request) if request.method == "POST" else b""
    if len(raw) > MAX_BODY:
        # No OK: the machine keeps the data and retries; nothing is lost.
        logger.warning("[ADMS] body too large | sn=%s bytes>%d", serial_no, MAX_BODY)
        return _text(f"This upload is larger than the {MAX_BODY} byte limit for one batch. Lower the machine's "
                     "upload batch size, or ask the eSSL engineer to send its punches in parts.", 413)

    now = datetime.now(timezone.utc)
    device = db.query(HrBiometricDevice).filter(HrBiometricDevice.serial_no == serial_no).first()
    if device is None:
        pending = db.query(HrBiometricDevice).filter(HrBiometricDevice.approved_at.is_(None)).count()
        if pending >= MAX_PENDING_MACHINES:
            logger.warning("[ADMS] new machine sn=%s ip=%s refused: %d machines already wait for approval",
                           serial_no, ip, pending)
            return _text(f"{pending} new machines already wait for HR approval in the portal (HR › Masters › "
                         "Biometric Machines). HR must approve or remove them before another machine can register.", 429)
        device = HrBiometricDevice(serial_no=serial_no, first_seen_at=now)
        db.add(device)
        logger.info("[ADMS] new machine sn=%s ip=%s - waiting for HR approval", serial_no, ip)
    elif not device.is_active:
        return _text(f"Machine {serial_no} is switched off in the portal (HR › Masters › Biometric Machines). "
                     "Switch it on there to accept its punches.", 403)
    device.last_seen_at = now
    device.last_ip = ip

    table = (request.query_params.get("table") or "").strip()[:30] or None
    approved = device.approved_at is not None
    if name == "cdata" and request.method == "POST" and not approved:
        # Not stored and no OK: the machine keeps these punches and sends them again
        # every ErrorDelay seconds, so they arrive once HR approves the machine.
        db.commit()  # last-seen only, so HR sees the machine is trying
        return _text(f"Machine {serial_no} waits for HR approval in the portal (HR › Masters › Biometric Machines). "
                     "Its punches stay in the machine and are sent again once it is approved.", 403)
    body = raw.decode("utf-8", errors="replace")
    lines = [ln for ln in body.splitlines() if ln.strip()]
    log_it = True

    if name == "getrequest":
        info = request.query_params.get("INFO")
        if info and info[:2000] != device.last_info:
            device.last_info = info[:2000]  # firmware / counts changed: keep one row of it
        else:
            log_it = False  # plain heartbeat every few seconds: last-seen only
        reply = "OK"
        if device.test_requested_at and not device.test_sent_at and device.test_cmd_id:
            # HR asked "Check connection": hand the machine a harmless INFO command.
            reply = f"C:{device.test_cmd_id}:INFO\n"
            device.test_sent_at = now
            log_it = True
    elif name == "devicecmd":
        m = _CMD_ID.search(body)
        if m and device.test_cmd_id and int(m.group(1)) == device.test_cmd_id and not device.test_answered_at:
            device.test_answered_at = now
            device.test_reply = body[:2000]
        reply = "OK"
    elif name == "cdata" and request.method == "GET":
        reply = handshake_options(serial_no, device.last_attlog_stamp)
    elif name == "cdata":
        stamp = (request.query_params.get("Stamp") or "").strip()
        if table and table.upper() == "ATTLOG" and stamp and len(stamp) <= 40:
            device.last_attlog_stamp = stamp
        reply = f"OK: {len(lines)}"
    else:
        reply = "OK"

    if log_it and approved:  # an unapproved machine's requests are not stored (module note)
        db.add(HrAdmsRequest(
            serial_no=serial_no, method=request.method, endpoint=name, table_name=table,
            query_string=str(request.url.query)[:4000] or None, remote_ip=ip,
            content_type=(request.headers.get("content-type") or "")[:100] or None,
            body=body or None, body_bytes=len(raw), line_count=len(lines), reply=reply,
        ))
    db.commit()  # saved before the machine hears OK

    if (name == "cdata" and request.method == "POST" and (table or "").upper() == "ATTLOG" and lines
            and approved):
        # Raw batch is safe; now turn it into punches + attendance. A failure here never
        # loses data: "Re-read machine punches" runs the same step over the raw log.
        try:
            res = bio.ingest_attlog(db, device, body)
            bio.evaluate(db, res.days)
            db.commit()
            if res.unlinked:
                logger.info("[ADMS] sn=%s punches with unknown User IDs: %s", serial_no, sorted(res.unlinked)[:20])
        except Exception:  # noqa: BLE001 - the machine must still get its OK
            db.rollback()
            logger.exception("[ADMS] sn=%s punches stored raw but not converted", serial_no)
    return _text(reply)


def _device_out(db: Session, d: HrBiometricDevice, now: datetime) -> dict:
    last_batch = (db.query(HrAdmsRequest.received_at)
                  .filter(HrAdmsRequest.serial_no == d.serial_no, HrAdmsRequest.endpoint == "cdata",
                          HrAdmsRequest.method == "POST", HrAdmsRequest.table_name.ilike("ATTLOG"))
                  .order_by(HrAdmsRequest.id.desc()).first())
    return {
        "id": d.id, "serial_no": d.serial_no, "name": d.name, "direction": d.direction, "is_active": d.is_active,
        "first_seen_at": d.first_seen_at, "last_seen_at": d.last_seen_at, "last_ip": d.last_ip,
        "last_info": d.last_info, "last_attlog_stamp": d.last_attlog_stamp,
        "last_punch_upload_at": last_batch[0] if last_batch else None,
        "approved": d.approved_at is not None, "approved_at": d.approved_at,
        **bio.connection_state(d, now),
    }


@router.get("/devices")
def list_devices(db: Session = Depends(get_db), _user: User = Depends(require_punch_import)):
    now = datetime.now(timezone.utc)
    rows = db.query(HrBiometricDevice).order_by(HrBiometricDevice.serial_no.asc()).all()
    return [_device_out(db, d, now) for d in rows]


@router.get("/status")
def receiver_status(request: Request, db: Session = Depends(get_db), _user: User = Depends(require_punch_import)):
    """Set-up checklist + every machine's live state, for the Biometric machines panel."""
    now = datetime.now(timezone.utc)
    devices = [_device_out(db, d, now) for d in
               db.query(HrBiometricDevice).order_by(HrBiometricDevice.serial_no.asc()).all()]
    return {
        "server_address": request.headers.get("x-forwarded-host") or request.url.hostname,
        "online_window_seconds": int(bio.ONLINE_WINDOW.total_seconds()),
        "test_timeout_seconds": int(bio.TEST_TIMEOUT.total_seconds()),
        "devices": devices,
    }


def _get_device(db: Session, device_id: int) -> HrBiometricDevice:
    d = db.get(HrBiometricDevice, device_id)
    if d is None:
        raise HTTPException(status_code=404, detail=f"Biometric machine #{device_id} doesn't exist. Refresh the page.")
    return d


@router.post("/devices/{device_id}/test")
def test_connection(device_id: int, db: Session = Depends(get_db), user: User = Depends(require_punch_import)):
    """Queue a harmless INFO command; the machine answers on its next heartbeat (about 10 s)."""
    d = _get_device(db, device_id)
    if not d.is_active:
        raise HTTPException(status_code=409, detail=f"Machine {d.name or d.serial_no} is switched off in the portal. "
                                                    "Switch it on first, then check the connection.")
    now = datetime.now(timezone.utc)
    d.test_cmd_id = int(now.timestamp()) % 1_000_000_000
    d.test_requested_at, d.test_sent_at, d.test_answered_at, d.test_reply = now, None, None, None
    record_audit(db, entity_type="hr_biometric_device", entity_id=d.id, action="connection_test", module_key="hr",
                 summary=f"Connection check asked for biometric machine {d.name or d.serial_no}", user_id=user.id)
    db.commit()
    return _device_out(db, d, now)


@router.post("/devices/{device_id}/approve")
def approve_device(device_id: int, db: Session = Depends(get_db), user: User = Depends(require_punch_import)):
    """Accept a new machine once. Its punches were refused until now (kept in the machine), so it
    sends them on its next upload; anything stored before this rule existed is re-read here."""
    d = _get_device(db, device_id)
    if d.approved_at is not None:
        raise HTTPException(status_code=409, detail=f"Machine {d.name or d.serial_no} is already approved.")
    d.approved_at, d.approved_by_id = datetime.now(timezone.utc), user.id
    db.flush()
    from app.modules.hr.services.biometric_codes import copy_codes_to_device

    copied = copy_codes_to_device(db, d, user)  # employees' Attendance IDs apply to the new machine too
    res = bio.reprocess_all(db, serial_no=d.serial_no)
    record_audit(db, entity_type="hr_biometric_device", entity_id=d.id, action="approved", module_key="hr",
                 summary=(f"Biometric machine {d.serial_no} approved (last IP {d.last_ip or '-'}); "
                          f"{copied} employee Attendance ID(s) applied to it; "
                          f"{res['added']} stored punch(es) moved into attendance"), user_id=user.id)
    db.commit()
    return {**_device_out(db, d, datetime.now(timezone.utc)), "reprocess": res}


class DevicePatch(BaseModel):
    name: str | None = Field(None, max_length=100)
    direction: str | None = None
    is_active: bool | None = None


@router.patch("/devices/{device_id}")
def update_device(device_id: int, payload: DevicePatch, db: Session = Depends(get_db),
                  user: User = Depends(require_punch_import)):
    d = _get_device(db, device_id)
    changes = []
    data = payload.model_dump(exclude_unset=True)
    if "name" in data:
        new = (data["name"] or "").strip() or None
        if new != d.name:
            changes.append(f"name '{d.name or '-'}' → '{new or '-'}'")
            d.name = new
    if data.get("direction") is not None:
        if data["direction"] not in DEVICE_DIRECTIONS:
            raise HTTPException(status_code=400, detail="Direction must be In, Out or Both (in / out / both).")
        if data["direction"] != d.direction:
            changes.append(f"direction {d.direction} → {data['direction']}")
            d.direction = data["direction"]
    if data.get("is_active") is not None and data["is_active"] != d.is_active:
        changes.append("switched on" if data["is_active"] else "switched off")
        d.is_active = data["is_active"]
    if changes:
        record_audit(db, entity_type="hr_biometric_device", entity_id=d.id, action="updated", module_key="hr",
                     summary=f"Biometric machine {d.serial_no}: " + "; ".join(changes), user_id=user.id)
        db.commit()
    return _device_out(db, d, datetime.now(timezone.utc))


require_punch_delete = require_feature_action("hr", "attendance", "punches", "delete")


@router.delete("/devices/{device_id}")
def delete_device(device_id: int, db: Session = Depends(get_db), user: User = Depends(require_punch_import),
                  _d: User = Depends(require_punch_delete)):
    """Delete a machine that never sent a punch (wrong serial, test unit). A machine with punches is kept —
    switch it off instead, so the punches keep their machine. If a deleted machine connects again it shows
    up as a new machine waiting for approval."""
    from app.modules.hr.models.biometric import HrBiometricCode
    from app.modules.hr.models.punch import HrPunch

    d = _get_device(db, device_id)
    label = d.name or d.serial_no
    punches = db.query(HrPunch).filter(HrPunch.device_id == d.serial_no).count()
    uploads = (db.query(HrAdmsRequest.id).filter(HrAdmsRequest.serial_no == d.serial_no, HrAdmsRequest.endpoint == "cdata",
                                                 HrAdmsRequest.method == "POST", HrAdmsRequest.table_name == "ATTLOG").first())
    if punches or uploads is not None:
        what = f"{punches} punch{'' if punches == 1 else 'es'} came from it" if punches else "it has already sent punch uploads"
        raise HTTPException(status_code=409, detail=(
            f"Machine {label} can't be deleted because {what}. Switch it off instead (Active = No) so it is no longer "
            "read, while its punches keep their machine."))
    codes = db.query(HrBiometricCode).filter(HrBiometricCode.device_id == d.id).all()
    if codes:
        # Removing an Attendance ID link changes someone's record: only for records inside the caller's HR data access.
        from app.modules.hr.models.employee_profile import HrEmployeeProfile
        from app.modules.hr.services.approvals import worker_scope_filter

        scope = worker_scope_filter(db, user)
        if scope is not None:
            ids = {c.profile_id for c in codes}
            ok = {r[0] for r in db.query(HrEmployeeProfile.id).filter(HrEmployeeProfile.id.in_(ids), scope).all()}
            outside = ids - ok
            if outside:
                raise HTTPException(status_code=403, detail=(
                    f"Machine {label} can't be deleted by you: {len(outside)} employee record(s) outside your HR data access "
                    "have an Attendance ID on it. Ask HR with access to those records (or an admin) to delete it."))
    for c in codes:
        db.delete(c)
    record_audit(db, entity_type="hr_biometric_device", entity_id=d.id, action="delete", module_key="hr",
                 summary=f"Biometric machine {d.serial_no} ({label}) deleted (never sent a punch)"
                         + (f"; {len(codes)} Attendance ID link(s) removed" if codes else ""), user_id=user.id)
    db.delete(d)
    db.commit()
    return {"ok": True}


class CodeUnlink(BaseModel):
    device_id: int
    code: str = Field(..., min_length=1, max_length=20)


@router.post("/codes/unlink")
def unlink_machine_code(payload: CodeUnlink, db: Session = Depends(get_db), user: User = Depends(require_punch_import)):
    """Take a machine User ID away from the employee record it was given to (wrong person picked).
    Punches already read stay where they are; new punches with this User ID wait as 'not linked'
    until it is linked again."""
    from app.modules.hr.models.biometric import HrBiometricCode
    from app.modules.hr.models.employee_profile import HrEmployeeProfile
    from app.modules.hr.services.approvals import ensure_worker_in_scope
    from app.modules.hr.services.biometric_codes import clean_code

    d = _get_device(db, payload.device_id)
    code = clean_code(payload.code)
    row = db.query(HrBiometricCode).filter(HrBiometricCode.device_id == d.id, HrBiometricCode.code == code).first() if code else None
    if row is None:
        raise HTTPException(status_code=404, detail=(
            f"User ID {payload.code} on machine {d.name or d.serial_no} isn't linked to anyone. Refresh the list."))
    profile = db.get(HrEmployeeProfile, row.profile_id)
    if profile is not None:
        ensure_worker_in_scope(db, user, profile)
    who = (profile.full_name or profile.employee_code) if profile else f"record #{row.profile_id}"
    record_audit(db, entity_type="hr_biometric_code", entity_id=row.id, action="delete", module_key="hr",
                 summary=f"Attendance ID {row.code} on machine {d.name or d.serial_no} unlinked from {who}",
                 old_value={"profile_id": row.profile_id, "device_id": d.id, "code": row.code}, user_id=user.id)
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.post("/reprocess")
def reprocess(db: Session = Depends(get_db), user: User = Depends(require_punch_import)):
    """Read every stored machine punch again - after fixing Attendance IDs, or if a batch failed to convert."""
    res = bio.reprocess_all(db)
    record_audit(db, entity_type="hr_punch", entity_id=None, action="imported", module_key="hr",
                 summary=(f"Machine punches re-read: {res['added']} new punch(es), {res['duplicates']} already stored, "
                          f"{res['unlinked_punches']} with unknown User IDs; {res['days_evaluated']} day(s) evaluated"),
                 user_id=user.id)
    db.commit()
    return res


_USER_LINE = re.compile(r"(?:^|\s)PIN=([^\t\r\n]*)")
_NAME = re.compile(r"\tName=([^\t\r\n]*)")
CODE_SCAN_LIMIT = 5000  # newest raw uploads read for the code list (Phase 0 view)


def _sort_key(code: str):
    return (0, int(code), "") if code.isdigit() else (1, 0, code.upper())


def _emp(p, with_profile: bool = True, db: Session | None = None) -> dict:
    """The employee record a machine User ID belongs to (the record is the person; the account may be missing)."""
    name = p.full_name
    if p.user_id and db is not None:
        u = db.get(User, p.user_id)
        name = (u.name if u else None) or name
    acc = db.get(User, p.user_id) if p.user_id and db is not None else None
    return {"profile_id": p.id, "user_id": p.user_id, "has_login": p.user_id is not None, "login_active": login_active(acc),
            "name": name or p.employee_code or f"record #{p.id}", "employee_code": p.employee_code}


@router.get("/codes")
def machine_codes(db: Session = Depends(get_db), _user: User = Depends(require_punch_import)):
    """Every User ID each machine has sent (punches or user records, with the name stored on the
    machine) and the employee whose Attendance ID it is on that machine - or 'not linked'."""
    from app.modules.hr.services.biometric_codes import profile_map

    seen: dict[tuple[str, str], dict] = {}

    def entry(serial_no: str, code: str) -> dict:
        return seen.setdefault((serial_no, code.upper()), {
            "code": code, "serial_no": serial_no, "machine_name": None, "punches": 0, "last_punch": None})

    rows = (db.query(HrAdmsRequest.serial_no, HrAdmsRequest.table_name, HrAdmsRequest.body)
            .filter(HrAdmsRequest.endpoint == "cdata", HrAdmsRequest.method == "POST", HrAdmsRequest.body.isnot(None))
            .order_by(HrAdmsRequest.id.desc()).limit(CODE_SCAN_LIMIT).all())
    for serial_no, table, body in reversed(rows):  # oldest first, so "last punch" ends on the newest
        if not serial_no:
            continue
        is_attlog = (table or "").upper() == "ATTLOG"
        for line in body.splitlines():
            if is_attlog:
                parts = line.split("	")
                code = parts[0].strip()
                if not code or not code.isalnum():
                    continue
                e = entry(serial_no, code)
                e["punches"] += 1
                e["last_punch"] = parts[1].strip() if len(parts) > 1 else e["last_punch"]
            else:
                m = _USER_LINE.search(line)
                if not m or not m.group(1).strip().isalnum():
                    continue
                e = entry(serial_no, m.group(1).strip())
                n = _NAME.search(line)
                if n and n.group(1).strip():
                    e["machine_name"] = n.group(1).strip()

    devices = {d.serial_no: d for d in db.query(HrBiometricDevice).all()}
    linked = profile_map(db) if seen else {}
    out = []
    for key in sorted(seen, key=lambda k: (k[0], _sort_key(k[1]))):
        e = seen[key]
        dev = devices.get(e["serial_no"])
        p = linked.get(key)
        out.append({
            **e, "device_id": dev.id if dev else None,
            "device_name": (dev.name or dev.serial_no) if dev else e["serial_no"],
            "employee": _emp(p, db=db) if p else None,
        })
    return {"total": len(out), "not_linked": sum(1 for r in out if r["employee"] is None), "items": out}


class CodeLink(BaseModel):
    device_id: int
    code: str = Field(..., min_length=1, max_length=20)
    profile_id: int


@router.post("/codes/link")
def link_machine_code(payload: CodeLink, db: Session = Depends(get_db), user: User = Depends(require_punch_import)):
    """Give a machine User ID to an employee record as their Attendance ID on that machine,
    then re-read that machine's stored punches so they enter attendance."""
    from app.modules.hr.services import biometric_codes as bc

    profile = bc.link_code(db, payload.device_id, payload.code, payload.profile_id, user)
    device = db.get(HrBiometricDevice, payload.device_id)
    res = bc.reread(db, {device.serial_no})
    db.commit()
    return {"employee": _emp(profile, db=db), "added": res["added"], "days_evaluated": res["days_evaluated"],
            "has_login": profile.user_id is not None}


_PUNCH_STATE = {"0": "In", "1": "Out", "2": "Break out", "3": "Break in", "4": "Overtime in", "5": "Overtime out"}
_VERIFY = {"0": "Password", "1": "Finger", "2": "Card", "3": "Password", "4": "Card", "15": "Face", "25": "Palm"}
PUNCH_SCAN_LIMIT = 5000  # newest raw ATTLOG uploads read for the day list


@router.get("/punches")
def machine_punches(
    punch_date: date = Query(..., alias="date"),
    db: Session = Depends(get_db),
    _user: User = Depends(require_punch_import),
):
    """Every punch the machines sent for one day, read from the raw uploads - linked to an
    employee or not - so HR sees exactly what each machine recorded."""
    day = punch_date.isoformat()
    rows = (db.query(HrAdmsRequest.serial_no, HrAdmsRequest.table_name, HrAdmsRequest.body)
            .filter(HrAdmsRequest.endpoint == "cdata", HrAdmsRequest.method == "POST", HrAdmsRequest.body.isnot(None))
            .order_by(HrAdmsRequest.id.desc()).limit(PUNCH_SCAN_LIMIT).all())
    names: dict[tuple[str, str], str] = {}  # (machine, User ID) -> name stored on that machine
    found: dict[tuple[str, str, str], dict] = {}  # (machine, User ID, time) -> row; a resent batch shows once
    for serial_no, table, body in reversed(rows):
        if (table or "").upper() != "ATTLOG":
            for line in body.splitlines():
                m, n = _USER_LINE.search(line), _NAME.search(line)
                if m and n and m.group(1).strip() and n.group(1).strip():
                    names[(serial_no, m.group(1).strip())] = n.group(1).strip()
            continue
        for line in body.splitlines():
            parts = line.split("\t")
            if len(parts) < 2 or not parts[1].strip().startswith(day):
                continue
            code, at = parts[0].strip(), parts[1].strip()
            if not code:
                continue
            found[(serial_no, code, at)] = {
                "time": at[11:16], "punched_at": at, "code": code, "machine_serial": serial_no,
                "state": _PUNCH_STATE.get(parts[2].strip(), parts[2].strip()) if len(parts) > 2 else None,
                "verified_by": _VERIFY.get(parts[3].strip(), parts[3].strip()) if len(parts) > 3 else None,
            }

    from app.modules.hr.services.biometric_codes import profile_map

    linked = profile_map(db) if found else {}
    machine_names = {d.serial_no: d.name for d in db.query(HrBiometricDevice).all()}
    items = []
    for (serial_no, code, at), r in sorted(found.items(), key=lambda kv: (kv[0][2], _sort_key(kv[0][1]))):
        p = linked.get((serial_no, code.upper()))
        items.append({
            **r, "machine_name": machine_names.get(serial_no) or serial_no, "name_on_machine": names.get((serial_no, code)),
            "employee": _emp(p, with_profile=False, db=db) if p else None,
            # Every linked record counts, with or without a portal login (owner, 2026-12-08).
            "counts": p is not None,
        })
    return {"date": day, "total": len(items), "not_linked": sum(1 for i in items if i["employee"] is None), "items": items}


@router.get("/adms-log")
def adms_log(
    serial_no: str | None = Query(None, max_length=40),
    table: str | None = Query(None, max_length=30),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    _user: User = Depends(require_punch_import),
):
    q = db.query(HrAdmsRequest)
    if serial_no:
        q = q.filter(HrAdmsRequest.serial_no == serial_no)
    if table:
        q = q.filter(HrAdmsRequest.table_name == table)
    total = q.count()
    rows = q.order_by(HrAdmsRequest.id.desc()).offset(skip).limit(limit).all()  # a log: newest first
    return {"total": total, "items": [{
        "id": r.id, "received_at": r.received_at, "serial_no": r.serial_no, "method": r.method,
        "endpoint": r.endpoint, "table_name": r.table_name, "query_string": r.query_string,
        "remote_ip": r.remote_ip, "content_type": r.content_type, "body": r.body,
        "body_bytes": r.body_bytes, "line_count": r.line_count, "reply": r.reply,
    } for r in rows]}
