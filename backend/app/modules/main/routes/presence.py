import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.data_scope import in_scope
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user

router = APIRouter(prefix="/presence", tags=["Presence"])

# In-memory "who's viewing this" store: { "sr:42": { user_id: {name, email, last_seen} }, ... }
# Client heartbeats every 30s; entries older than _TTL are lazily purged on
# the next heartbeat/read for that key (no background sweep, no cross-worker sync).
_presence: dict[str, dict[int, dict]] = {}
_TTL = 45  # seconds


def _purge(key: str) -> None:
    cutoff = time.time() - _TTL
    live = {
        uid: info
        for uid, info in _presence.get(key, {}).items()
        if info["last_seen"] > cutoff
    }
    # Drop keys nobody is viewing any more, so the in-memory store can't grow
    # without bound from heartbeats on arbitrary ids.
    if live:
        _presence[key] = live
    else:
        _presence.pop(key, None)


def _record(db: Session, resource_type: str, resource_id: int):
    """The service request / machine behind a presence key, None when it doesn't exist (or isn't a known type)."""
    from app.modules.erp import access as _erp_access  # noqa: F401 — registers both models with the data scope
    from app.modules.erp.models.project import Project
    from app.modules.erp.models.service_request import ServiceRequest

    if resource_type == "sr":
        record = db.get(ServiceRequest, resource_id)
        return None if record is None or record.is_deleted else record
    if resource_type == "project":
        return db.get(Project, resource_id)
    return None


def _visible_record(db: Session, user: User, resource_type: str, resource_id: int) -> bool:
    """True when the record exists and the user may open it. Presence follows the record's data scope (deny by default):
    who is looking at a record is only shown to people who could look at it too (security review 2026-11-25, AZA-7)."""
    record = _record(db, resource_type, resource_id)
    if record is None:
        return False
    wanted = {"erp"} if resource_type == "sr" else {"erp", "projects"}
    if not wanted & set(user.get_apps()):
        raise HTTPException(status_code=403, detail="Viewer presence on service requests and machines needs the Service or Projects app. "
                                                    "Ask an admin to grant it in Users & Roles.")
    if not in_scope(db, user, record):
        raise HTTPException(status_code=403, detail=f"This {'service request' if resource_type == 'sr' else 'machine'} is outside your data access, "
                                                    "so who is viewing it is not shown. Ask an admin to widen your data access in "
                                                    "Organization › Role & Permissions if you need it.")
    return True


class HeartbeatPayload(BaseModel):
    # Only the record types the viewer badge exists for — any other string
    # would just be an unbounded key in the in-memory store.
    resource_type: Literal["sr", "project"]
    resource_id: int


@router.post("/heartbeat", status_code=204)
async def heartbeat(payload: HeartbeatPayload, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not _visible_record(db, user, payload.resource_type, payload.resource_id):
        return  # no such record: nothing to track (and no entry is created for an arbitrary id)
    key = f"{payload.resource_type}:{payload.resource_id}"
    _presence.setdefault(key, {})[user.id] = {
        "name": user.name,
        "email": user.email,
        "last_seen": time.time(),
    }
    _purge(key)


@router.get("/{resource_type}/{resource_id}")
async def get_viewers(resource_type: str, resource_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not _visible_record(db, user, resource_type, resource_id):
        return []
    key = f"{resource_type}:{resource_id}"
    _purge(key)
    return [
        {"name": info["name"], "email": info["email"]}
        for uid, info in _presence.get(key, {}).items()
        if uid != user.id
    ]
