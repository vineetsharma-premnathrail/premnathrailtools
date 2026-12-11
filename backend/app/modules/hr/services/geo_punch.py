"""Phone (GPS) check-in / check-out — My HR › Attendance (owner, 2026-12-04).

The browser reads the phone's location once, at the moment of the punch
(no tracking). The server re-checks it here:

- accuracy worse than MAX_ACCURACY_M → refused, the employee retries;
- within `radius_m` of an active punch location (HR › Masters › Punch
  Locations = hr_work_sites with latitude / longitude) → the punch is stored
  in hr_punches as source 'gps', status 'verified', and the day is evaluated
  from punches like a biometric punch (services/punches.derive_days);
- outside every location → the employee must give a reason; the punch is
  stored 'pending' and goes to the reporting manager through the HR approval
  engine (hr.geo_punch). It counts only once approved; rejected never counts.

Which locations count: every active punch location of the company. There is
no per-employee location list yet (an employee has one optional work site),
and staff move between the plant and customer sites, so any defined location
is accepted; anything else needs the manager.
"""
from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.masters import HrWorkSite
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import approvals as hr_approvals
from app.modules.hr.services.attendance import my_record
from app.modules.hr.services.calendar import IST
from app.modules.main.models.user import User

MAX_ACCURACY_M = 50
DEFAULT_RADIUS_M = 200
EARTH_RADIUS_M = 6_371_000
DIRECTION_LABELS = {"in": "Check-in", "out": "Check-out"}


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in metres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def map_url(lat: Any, lng: Any) -> str | None:
    if lat is None or lng is None:
        return None
    return f"https://www.google.com/maps?q={float(lat):.7f},{float(lng):.7f}"


def punch_locations(db: Session) -> list[HrWorkSite]:
    """Active sites that have a map position."""
    return (db.query(HrWorkSite)
            .filter(HrWorkSite.is_active.is_(True), HrWorkSite.latitude.isnot(None), HrWorkSite.longitude.isnot(None))
            .order_by(HrWorkSite.name).all())


# Which program sent the punch (security review 2026-12-07; owner 2026-12-05: phone or
# biometric machine only). The app sends X-Client; a browser is told apart by its
# User-Agent. Both can be faked by someone determined - the check stops ordinary
# laptop / desktop check-ins, and the client is stored on every punch (device_id)
# so HR sees where each punch came from.
_PHONE_UA = re.compile(r"Android|iPhone|iPad|Mobile", re.IGNORECASE)
_COMPUTER_UA = re.compile(r"Windows NT|Macintosh|X11|CrOS", re.IGNORECASE)
COMPUTER_CLIENTS = ("Windows app", "Computer browser")


def punch_client(request: Request | None) -> str:
    if request is None:
        return "Phone"
    sent = (request.headers.get("x-client") or "").strip().lower()
    if sent == "android-app":
        return "Android app"
    if sent == "windows-app":
        return "Windows app"
    ua = request.headers.get("user-agent") or ""
    if _PHONE_UA.search(ua):
        return "Phone browser"
    if _COMPUTER_UA.search(ua):
        return "Computer browser"
    return "Browser"


def ensure_phone(client: str, is_mocked: bool | None) -> None:
    """Refuse a punch from a computer, or from a phone whose fake-location app is on."""
    if client in COMPUTER_CLIENTS:
        raise HTTPException(
            status_code=422,
            detail="Check in and check out only from your phone (the Premnath app, or the portal in your phone's "
                   "browser) or at the biometric machine. A computer cannot give a reliable location, so it is not "
                   "accepted for attendance.",
        )
    if is_mocked:
        raise HTTPException(
            status_code=422,
            detail="Your phone says its location comes from a fake-location (mock location) app. Turn that app off, "
                   "and turn off Settings › Developer options › Select mock location app, then try again.",
        )


def validate_fix(latitude: float | None, longitude: float | None, accuracy_m: float | None) -> None:
    if latitude is None or longitude is None:
        raise HTTPException(
            status_code=422,
            detail="Your location was not sent. Check in and out from My HR › Attendance on your phone, allow location "
                   "for this site when the browser asks, and try again.",
        )
    if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
        raise HTTPException(status_code=422, detail="The location sent by your phone is not a valid map position. Turn location off and on, then try again.")
    if accuracy_m is None or accuracy_m <= 0:
        raise HTTPException(status_code=422, detail="Your phone did not say how accurate its location is. Turn on precise location (GPS) for the browser and try again.")
    if accuracy_m > MAX_ACCURACY_M:
        raise HTTPException(
            status_code=422,
            detail=f"Your location is only accurate to about {round(accuracy_m)} m; it must be {MAX_ACCURACY_M} m or better. "
                   "Turn on precise location (GPS), step outside or near a window, wait a few seconds and try again.",
        )


def check_position(db: Session, latitude: float, longitude: float) -> dict:
    """Where the position is against the punch locations."""
    best: tuple[float, HrWorkSite] | None = None
    inside: tuple[float, HrWorkSite] | None = None
    for s in punch_locations(db):
        dist = haversine_m(latitude, longitude, float(s.latitude), float(s.longitude))
        if best is None or dist < best[0]:
            best = (dist, s)
        if dist <= (s.radius_m or DEFAULT_RADIUS_M) and (inside is None or dist < inside[0]):
            inside = (dist, s)
    hit = inside or best
    return {
        "inside": inside is not None,
        "locations_defined": best is not None,
        "location_id": hit[1].id if hit else None,
        "location_name": hit[1].name if hit else None,
        "distance_m": int(round(hit[0])) if hit else None,
        "radius_m": (hit[1].radius_m or DEFAULT_RADIUS_M) if hit else None,
    }


def outside_message(chk: dict) -> str:
    if not chk["locations_defined"]:
        return ("HR has not set up any punch locations yet, so your manager has to approve this punch. "
                "Type the reason (e.g. client visit) and send it.")
    return (f"You are about {chk['distance_m']} m from {chk['location_name']} (allowed: {chk['radius_m']} m), outside every "
            "punch location. Type the reason (e.g. customer site visit) — your reporting manager approves the punch.")


def _as_dec(v: float | None, places: str) -> Decimal | None:
    return None if v is None else Decimal(str(v)).quantize(Decimal(places))


def day_of(p: HrPunch) -> date:
    t = p.punched_at
    return (t.replace(tzinfo=IST) if t.tzinfo is None else t.astimezone(IST)).date()


def record_punch(db: Session, user: User, direction: str, now: datetime, *, latitude: float | None, longitude: float | None,
                 accuracy_m: float | None, reason: str | None, client: str = "Phone",
                 is_mocked: bool | None = None) -> tuple[HrPunch, dict]:
    """Store the punch (verified or pending) and, when pending, send it for
    approval. Returns (punch, position check). A phone punch needs a portal login
    (the phone only knows the account); it is stored on the account's HR record."""
    ensure_phone(client, is_mocked)
    validate_fix(latitude, longitude, accuracy_m)
    profile = my_record(db, user)  # 404 with the fix when no HR record is attached to the account
    from app.modules.hr.services.exit_stop import ensure_attendance_open

    ensure_attendance_open(profile, now.astimezone(IST).date(), "You")
    chk = check_position(db, latitude, longitude)
    reason = (reason or "").strip() or None
    if not chk["inside"] and not reason:
        raise HTTPException(status_code=422, detail=outside_message(chk) + " The reason is required.")
    p = HrPunch(
        profile_id=profile.id, user_id=user.id, punched_at=now.replace(microsecond=0), direction=direction, source="gps",
        status="verified" if chk["inside"] else "pending", created_by_id=user.id,
        latitude=_as_dec(latitude, "0.0000001"), longitude=_as_dec(longitude, "0.0000001"),
        accuracy_m=_as_dec(accuracy_m, "0.1"), location_id=chk["location_id"], distance_m=chk["distance_m"],
        reason=reason[:1000] if reason else None,
        device_id=client[:50],
    )
    db.add(p)
    db.flush()
    if p.status == "pending":
        where = (f"{chk['distance_m']} m from {chk['location_name']}" if chk["locations_defined"] else "no punch locations set up")
        stamp = now.astimezone(IST).strftime("%d-%m-%Y %H:%M")
        hr_approvals.submit(
            db, hr_approvals.GEO_PUNCH_KEY, entity_id=p.id, requester=user,
            title=f"{DIRECTION_LABELS[direction]} outside punch locations — {user.name}, {stamp} ({where})",
            reference=f"Punch {stamp}", context={"direction": direction},
        )
    return p, chk


def apply_verified(db: Session, p: HrPunch, actor: User) -> None:
    """Put a verified punch into the day's attendance."""
    from app.modules.hr.services.punches import derive_days

    d = day_of(p)
    pid = p.profile_id
    row = db.query(HrAttendance).filter(HrAttendance.profile_id == pid, HrAttendance.attendance_date == d).first()
    if row is not None and row.source in ("leave", "self"):
        # Half-day leave row (status stays) or a check-in saved before phone
        # punches existed: record the time on the row itself.
        if p.direction == "in" and not row.check_in:
            row.check_in = p.punched_at
        elif p.direction == "out" and row.check_in and not row.check_out:
            row.check_out = p.punched_at
        db.flush()
        return
    # Any early-morning punch may be the previous day's last punch (overnight
    # work / night shift), whatever direction was tapped.
    derive_days(db, {(pid, d), (pid, d - timedelta(days=1))}, actor)


def day_punches(db: Session, profile_id: int, d: date) -> list[HrPunch]:
    """The HR record's punches of calendar day `d` (IST)."""
    start = datetime.combine(d, datetime.min.time()).replace(tzinfo=IST)
    return (db.query(HrPunch)
            .filter(HrPunch.profile_id == profile_id, HrPunch.punched_at >= start, HrPunch.punched_at < start + timedelta(days=1))
            .order_by(HrPunch.punched_at.asc()).all())


def punch_out(p: HrPunch, sites: dict[int, str]) -> dict:
    t = p.punched_at
    t = t.replace(tzinfo=IST) if t.tzinfo is None else t.astimezone(IST)
    return {
        "id": p.id, "punched_at": t, "time": t.strftime("%H:%M"), "direction": p.direction, "source": p.source,
        "status": p.status or "verified", "device_id": p.device_id,
        "latitude": float(p.latitude) if p.latitude is not None else None,
        "longitude": float(p.longitude) if p.longitude is not None else None,
        "accuracy_m": float(p.accuracy_m) if p.accuracy_m is not None else None,
        "location_id": p.location_id, "location_name": sites.get(p.location_id or 0), "distance_m": p.distance_m,
        "reason": p.reason, "map_url": map_url(p.latitude, p.longitude),
    }


def site_names(db: Session) -> dict[int, str]:
    return {i: n for i, n in db.query(HrWorkSite.id, HrWorkSite.name).all()}


def on_decided(db: Session, areq, outcome: str, actor: User) -> None:
    """Approval engine callback (hr.geo_punch)."""
    p = (db.query(HrPunch).filter(HrPunch.id == areq.entity_id).with_for_update().populate_existing().first())
    if p is None or p.status != "pending":
        return
    if outcome == "approved":
        p.status = "verified"
        db.flush()
        apply_verified(db, p, actor)
    elif outcome in ("rejected", "returned", "cancelled"):
        p.status = "rejected"
        db.flush()
