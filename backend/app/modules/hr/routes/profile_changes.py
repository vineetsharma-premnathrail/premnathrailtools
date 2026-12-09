"""Profile change requests (owner, 2026-12-09: "user apne profile edit nahi kar sakte, request kar sakte hain").

My HR no longer saves personal details straight onto the HR record. The employee sends the new values with a reason;
HR approves it (approval type hr.profile_change, default stage: holders of HR & Administration › Employees › Edit,
limited to employees inside their HR data access) and only then is the record changed. One open request at a time.

  POST /hr/profile-changes/me                 send a request (My HR › Edit)
  GET  /hr/profile-changes/me                 my requests, newest first
  POST /hr/profile-changes/me/{id}/cancel     withdraw my open request
  GET  /hr/profile-changes/pending-for-me     requests waiting for my decision (HR › Approvals)
  POST /hr/profile-changes/{id}/approve|reject
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.db.session import get_db
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.profile_change import HrProfileChangeRequest
from app.modules.hr.schemas.employee_profile import HrEmployeeSelfUpdate
from app.modules.hr.services import approvals as hr_approvals
from app.modules.hr.services import employees as svc
from app.modules.hr.services.access import require_me_edit, require_me_view
from app.modules.hr.services.calendar import person_name
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.organization.services import approval_engine as engine

router = APIRouter(prefix="/hr/profile-changes", tags=["HR"])

KEY = "hr.profile_change"
ENTITY = "hr_profile_change_request"

FIELD_LABELS = {
    "personal_email": "Personal email", "personal_phone": "Personal phone", "current_address": "Current address",
    "permanent_address": "Permanent address", "emergency_contact_name": "Emergency contact name",
    "emergency_contact_phone": "Emergency contact phone", "emergency_contact_relation": "Emergency contact relation",
    "blood_group": "Blood group", "marital_status": "Marital status",
}


class ProfileChangeCreate(BaseModel):
    changes: HrEmployeeSelfUpdate
    reason: str | None = Field(default=None, max_length=1000)


class ProfileChangeDecision(BaseModel):
    remarks: str | None = Field(default=None, max_length=1000)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _out(db: Session, r: HrProfileChangeRequest, viewer: User | None = None) -> dict:
    profile = db.get(HrEmployeeProfile, r.profile_id)
    acc = db.get(User, profile.user_id) if profile and profile.user_id else None
    decider = db.get(User, r.decided_by_id) if r.decided_by_id else None
    can_decide = False
    if viewer is not None and r.status == "pending":
        can_decide = hr_approvals.can_decide_engine(db, viewer, hr_approvals.open_request(db, ENTITY, r.id))
    return {
        "id": r.id, "status": r.status, "reason": r.reason, "created_at": r.created_at,
        "employee_name": person_name(profile, acc) if profile else None,
        "employee_code": profile.employee_code if profile else None,
        "changes": [{"field": k, "label": FIELD_LABELS.get(k, k.replace("_", " ").capitalize()),
                     "old": v.get("old"), "new": v.get("new")} for k, v in (r.changes or {}).items()],
        "decided_by_name": (decider.name or decider.email) if decider else None, "decided_at": r.decided_at,
        "decision_comment": r.decision_comment, "can_decide": can_decide,
    }


# ── The employee ────────────────────────────────────────────────────────

@router.post("/me")
async def request_profile_change(payload: ProfileChangeCreate, db: Session = Depends(get_db),
                                 user: User = Depends(require_me_edit)):
    profile = svc.get_profile(db, user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="You have no HR employee record yet, so there is nothing to change. HR creates it under HR › Employees; ask HR.")
    data = payload.changes.model_dump(exclude_unset=True)
    extra = set(data) - set(svc.SELF_EDITABLE_FIELDS)
    if extra:
        raise HTTPException(status_code=403, detail=(
            f"{', '.join(sorted(FIELD_LABELS.get(k, k) for k in extra))} can't be changed by a request from My HR. Ask HR to update it."))
    changes = {k: {"old": getattr(profile, k), "new": v} for k, v in data.items() if getattr(profile, k) != v}
    if not changes:
        raise HTTPException(status_code=422, detail="Nothing has changed - the values you sent are already on your record. Change a field, then send the request.")
    if db.query(HrProfileChangeRequest.id).filter(HrProfileChangeRequest.profile_id == profile.id,
                                                  HrProfileChangeRequest.status == "pending").first():
        raise HTTPException(status_code=409, detail=(
            "You already have a profile change waiting for HR. Wait for HR's decision, or cancel that request on My HR and send a new one."))
    r = HrProfileChangeRequest(profile_id=profile.id, requested_by_id=user.id, changes=changes,
                               reason=(payload.reason or "").strip() or None, status="pending")
    db.add(r)
    db.flush()
    what = ", ".join(FIELD_LABELS.get(k, k) for k in changes)
    hr_approvals.submit(db, KEY, entity_id=r.id, requester=user, title=f"Profile change: {person_name(profile, user)} - {what}"[:300],
                        reference=f"PCR-{r.id}")
    record_audit(db, entity_type="hr_employee_profile", entity_id=profile.id, action="change_requested", module_key="hr",
                 summary=f"{user.name or user.email} asked HR to change {what}", new_value={"request_id": r.id}, user_id=user.id)
    db.commit()
    db.refresh(r)
    return _out(db, r)


@router.get("/me")
async def my_profile_changes(db: Session = Depends(get_db), user: User = Depends(require_me_view)):
    profile = svc.get_profile(db, user.id)
    if profile is None:
        return []
    rows = (db.query(HrProfileChangeRequest).filter(HrProfileChangeRequest.profile_id == profile.id)
            .order_by(HrProfileChangeRequest.id.desc()).limit(20).all())
    return [_out(db, r) for r in rows]


@router.post("/me/{request_id}/cancel")
async def cancel_my_profile_change(request_id: int, db: Session = Depends(get_db), user: User = Depends(require_me_edit)):
    r = db.query(HrProfileChangeRequest).filter(HrProfileChangeRequest.id == request_id).with_for_update().first()
    profile = svc.get_profile(db, user.id)
    if r is None or profile is None or r.profile_id != profile.id:
        raise HTTPException(status_code=404, detail="That profile change request isn't yours or no longer exists. Refresh My HR.")
    if r.status != "pending":
        raise HTTPException(status_code=409, detail=f"This request is already {r.status}, so it can't be cancelled. Refresh My HR.")
    r.status = "cancelled"
    r.decided_at = _now()
    hr_approvals.withdraw(db, ENTITY, r.id, user, "Cancelled by the employee")
    db.commit()
    db.refresh(r)
    return _out(db, r)


# ── HR ──────────────────────────────────────────────────────────────────

@router.get("/pending-for-me")
async def profile_changes_pending_for_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = hr_approvals.inbox_ids(db, user, ENTITY)
    if not ids:
        return []
    rows = (db.query(HrProfileChangeRequest)
            .filter(HrProfileChangeRequest.id.in_(ids), HrProfileChangeRequest.status == "pending",
                    HrProfileChangeRequest.requested_by_id != user.id)
            .order_by(HrProfileChangeRequest.id.asc()).all())
    return [_out(db, r, user) for r in rows]


def _decide(db: Session, request_id: int, user: User, approve: bool, remarks: str | None) -> dict:
    r = db.query(HrProfileChangeRequest).filter(HrProfileChangeRequest.id == request_id).with_for_update().populate_existing().first()
    if r is None:
        raise HTTPException(status_code=404, detail=f"Profile change request #{request_id} doesn't exist. Refresh HR › Approvals.")
    if r.status != "pending":
        raise HTTPException(status_code=409, detail=f"This request is already {r.status}, so it can't be decided again. Refresh the page.")
    if not hr_approvals.decide(db, ENTITY, r.id, user, approve, remarks, what="profile change"):
        raise HTTPException(status_code=409, detail="This request has no open approval. Ask an admin to check it in Organization › My Approvals.")
    db.commit()
    db.refresh(r)
    return _out(db, r, user)


@router.post("/{request_id}/approve")
async def approve_profile_change(request_id: int, payload: ProfileChangeDecision, db: Session = Depends(get_db),
                                 user: User = Depends(get_current_user)):
    return _decide(db, request_id, user, True, (payload.remarks or "").strip() or None)


@router.post("/{request_id}/reject")
async def reject_profile_change(request_id: int, payload: ProfileChangeDecision, db: Session = Depends(get_db),
                                user: User = Depends(get_current_user)):
    remarks = (payload.remarks or "").strip()
    if not remarks:
        raise HTTPException(status_code=422, detail="Give a reason for rejecting, so the employee knows what to correct. Add remarks and try again.")
    return _decide(db, request_id, user, False, remarks)


# ── Approval engine ─────────────────────────────────────────────────────

def on_decided(db: Session, areq, outcome: str, actor: User) -> None:
    """Approved: the requested values are written on the HR record. Anything else changes nothing."""
    r = (db.query(HrProfileChangeRequest).filter(HrProfileChangeRequest.id == areq.entity_id)
         .with_for_update().populate_existing().first())
    if r is None or r.status != "pending":
        return
    r.decided_by_id = actor.id if actor else None
    r.decided_at = _now()
    r.decision_comment = hr_approvals.decision_comment(areq, actor) if actor else None
    if outcome != "approved":
        r.status = "cancelled" if outcome == "cancelled" else "rejected"
        return
    r.status = "approved"
    profile = db.get(HrEmployeeProfile, r.profile_id)
    if profile is None:
        return
    for k, v in (r.changes or {}).items():
        if k in svc.SELF_EDITABLE_FIELDS:
            setattr(profile, k, v.get("new"))
    profile.updated_by_id = actor.id if actor else profile.updated_by_id
    record_audit(db, entity_type="hr_employee_profile", entity_id=profile.id, action="change_approved", module_key="hr",
                 summary=f"Profile change PCR-{r.id} approved: " + ", ".join(FIELD_LABELS.get(k, k) for k in r.changes),
                 old_value={k: v.get("old") for k, v in r.changes.items()},
                 new_value={k: v.get("new") for k, v in r.changes.items()}, user_id=actor.id if actor else None)


def _check_scope(db: Session, req, step, user: User, decision: str) -> None:
    """HR decides only employees inside their HR data access."""
    r = db.get(HrProfileChangeRequest, req.entity_id)
    profile = db.get(HrEmployeeProfile, r.profile_id) if r else None
    if profile is not None:
        hr_approvals.ensure_record_in_scope(db, user, profile)


engine.register_transaction(engine.TransactionType(
    key=KEY, module_key="hr", subtab_key="employees", label="Employee profile change", entity_type=ENTITY,
    url="/dashboard/hr/approvals",
    description="An employee asks to change their personal details (contact, addresses, emergency contact, blood group, "
                "marital status) from My HR. The record changes only when this is approved.",
    default_stages=[engine.StageDef("HR", "permission", {"permission": "hr:employees:edit"})],
    on_decided=on_decided, require_permission=False, allow_self_approval=False, distinct_approvers=False,
    validate_decision=_check_scope,
))
