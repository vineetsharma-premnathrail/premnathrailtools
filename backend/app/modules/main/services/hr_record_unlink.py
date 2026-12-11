"""Admin-only: detach a portal account from the HR employee record it was linked to (2026-12-10).

Linking (hr/routes/employees.attach_account → hr/services/workforce_link.link) makes the HR
record that account's profile: its attendance, punches, leave, overtime, roster and lifecycle
rows get the account's user_id, and the record's documents too. Unlinking is the reverse for a
link made by mistake: the HR record keeps ALL of its rows (it is their owner since 2026-12-05)
and becomes a no-login record again; the account keeps no HR data.

Not a clean reversal of everything:
  * rows the account had BEFORE the link were moved onto the record at link time
    (claim_account_rows) and are not told apart afterwards - they stay with the record;
  * the department / plant copied onto the account at link time stay as they are.
Refused while the record has a pending leave / overtime / attendance-correction request (its
approval is addressed by the account), so no approval is left pointing at the wrong person."""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.admin_override import admin_override, is_admin
from app.modules.main.models.user import User
from app.modules.main.models.user_document import UserDocument


def _hr_models() -> list:
    from app.modules.hr.models.attendance import HrAttendance, HrAttendanceRegularization
    from app.modules.hr.models.leave import HrLeaveBalance, HrLeaveRequest
    from app.modules.hr.models.lifecycle import HrLifecycleEvent
    from app.modules.hr.models.overtime import HrOvertime
    from app.modules.hr.models.punch import HrPunch
    from app.modules.hr.models.roster import HrShiftRoster

    return [HrAttendance, HrAttendanceRegularization, HrLeaveBalance, HrLeaveRequest, HrLifecycleEvent, HrOvertime,
            HrPunch, HrShiftRoster]


def unlink_hr_record(db: Session, actor: User, account: User, reason: str | None) -> dict:
    """Detach `account` from its HR record (admin only, reason audited). Does not commit."""
    from app.modules.hr.models.attendance import HrAttendanceRegularization
    from app.modules.hr.models.employee_profile import HrEmployeeProfile
    from app.modules.hr.models.leave import HrLeaveRequest
    from app.modules.hr.models.overtime import HrOvertime

    lock = "An HR record linked to a portal account stays linked: its attendance, leave and My HR belong to that account."
    if not is_admin(actor):
        raise HTTPException(status_code=403, detail=f"{lock} Only a portal admin can unlink it, with a written reason.")
    profile = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == account.id).with_for_update().first()
    if profile is None:
        raise HTTPException(status_code=404, detail=f"{account.name or account.email} is not linked to an HR employee record. Reload the page.")
    name = profile.full_name or "the HR record"
    code = f" ({profile.employee_code})" if profile.employee_code else ""
    pending = []
    for model, what in ((HrLeaveRequest, "leave request"), (HrOvertime, "overtime request"),
                        (HrAttendanceRegularization, "attendance correction")):
        n = db.query(model).filter(model.profile_id == profile.id, model.status == "pending").count()
        if n:
            pending.append(f"{n} pending {what}{'s' if n != 1 else ''}")
    if pending:
        raise HTTPException(status_code=409, detail=(
            f"{name}{code} has {', '.join(pending)}. Their approvals are addressed by {account.email}, so the record "
            "can't be unlinked yet. Decide or cancel them in HR first, then unlink."))
    text = admin_override(
        db, actor, reason=reason,
        lock=lock,
        entity_type="user", entity_id=account.id, module_key="organization", action="hr_unlink",
        summary=f"HR record {name}{code} unlinked from portal account {account.email}",
        old_value={"hr_profile_id": profile.id, "user_id": account.id}, new_value={"hr_profile_id": profile.id, "user_id": None})
    moved: dict[str, int] = {}
    for model in _hr_models():
        n = (db.query(model).filter(model.profile_id == profile.id, model.user_id == account.id)
             .update({model.user_id: None}, synchronize_session=False))
        if n:
            moved[model.__tablename__] = n
    n = (db.query(UserDocument).filter(UserDocument.hr_profile_id == profile.id, UserDocument.user_id == account.id)
         .update({UserDocument.user_id: None}, synchronize_session=False))
    if n:
        moved[UserDocument.__tablename__] = n
    profile.user_id = None
    profile.portal_access = False
    db.flush()
    return {"profile_id": profile.id, "user_id": account.id, "rows_kept_on_record": moved, "reason": text}
