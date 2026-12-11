"""HR — employee actions on their own phone punches (2026-12-10).

- POST /hr/punch-actions/geo/{punch_id}/withdraw   the employee takes back an outside-location phone
                                                   punch while it still waits for their manager

Kept in its own router because routes/punches.py had another session's uncommitted changes when this
was built. A withdrawn punch is stored as status 'rejected' (every attendance filter already treats a
rejected punch as gone, so the employee can check in / out again) and its reason starts with
WITHDRAWN_NOTE, so screens can show it as withdrawn rather than rejected.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.db.session import get_db
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import approvals as hr_approvals
from app.modules.hr.services.access import ensure_self_or_hr
from app.modules.hr.services.calendar import profile_of_user
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user

router = APIRouter(prefix="/hr/punch-actions", tags=["HR"])

WITHDRAWN_NOTE = "Withdrawn by the employee."


@router.post("/geo/{punch_id}/withdraw")
async def withdraw_geo_punch(punch_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = db.query(HrPunch).filter(HrPunch.id == punch_id).with_for_update().populate_existing().first()
    if p is None:
        raise HTTPException(status_code=404, detail=f"Punch #{punch_id} doesn't exist. Refresh the page — it may have been removed.")
    mine = profile_of_user(db, user.id)
    own = (mine is not None and p.profile_id == mine.id) or (p.profile_id is None and p.user_id == user.id)
    if not own:
        raise HTTPException(status_code=403, detail="Only the employee who made this phone punch can withdraw it. "
                                                    "Their reporting manager decides it in HR › Approvals instead.")
    ensure_self_or_hr(user, user.id, "edit", "attendance", "edit")  # own punch: My HR › Edit
    if p.source != "gps":
        raise HTTPException(status_code=400, detail="Only a phone (location) punch can be withdrawn. Machine punches and HR "
                                                    "entries are corrected by HR with an attendance correction.")
    if p.status != "pending":
        withdrawn = p.status == "rejected" and (p.reason or "").startswith(WITHDRAWN_NOTE)
        state = "already withdrawn" if withdrawn else {"verified": "already approved and counts in your attendance",
                                                       "rejected": "already rejected"}.get(p.status, p.status)
        raise HTTPException(status_code=400, detail=f"This punch is {state}, so it can't be withdrawn. "
                                                    "If the day is wrong, raise an attendance correction instead.")
    hr_approvals.withdraw(db, hr_approvals.GEO_PUNCH_ENTITY, p.id, user)
    db.flush()
    p.status = "rejected"  # never counts; frees today's check-in / check-out (attendance filters drop rejected punches)
    p.reason = f"{WITHDRAWN_NOTE} {p.reason or ''}".strip()
    when = p.punched_at.strftime("%d-%m-%Y %H:%M") if p.punched_at else "?"
    record_audit(db, entity_type="hr_punch", entity_id=p.id, action="cancelled", module_key="hr",
                 summary=f"Outside-location {'check-out' if p.direction == 'out' else 'check-in'} of {when} withdrawn by {user.name}",
                 user_id=user.id)
    db.commit()
    return {"ok": True, "id": p.id, "status": p.status}
